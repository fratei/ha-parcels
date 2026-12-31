"""Owner tools: test an e-mail, and make an anonymised sample of it.

For administrators, from the Parcels page: a parcel's e-mail, one under
review or a filtered one, downloaded again from its mailbox, or an .eml file
chosen on the page. Nothing changes: no parcel, review entry, "seen" mark,
AI totals, statistics, event or notification. The e-mail and the sample
stay in memory for the request and are never stored or logged; diagnostics
get counts only (see ``ParcelsEngine.owner_counts``).
"""

from __future__ import annotations

import base64
import binascii
from collections.abc import Iterable
import copy
from dataclasses import dataclass
from functools import partial
import logging
import re
import time
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from .ai.client import AIError, async_extract
from .const import CONFIDENCE_APPLY, REASON_UNKNOWN_SENDER, MailKind
from .convert import is_confident, result_contributions, suggestion_from_result
from .dedup import apply_contribution, message_outputs, remove_parcel_origins
from .engine import ParcelsEngine, review_reason, validation_error
from .mail import MAX_RAW_BYTES
from .mail.errors import MailNotFound
from .models import MessageRecord, Source, dt_to_str, time_to_str
from .parsers import HELD_NOTES, is_refund
from .parsers.auth import provider_of
from .parsers.base import MailMessage, ParseResult, SenderVerdict
from .parsers.codes import code_spans
from .parsers.normalize import message_from_bytes
from .parsers.senders import organizational_domain
from .sample import (
    KIND_CODE,
    KIND_ORDER,
    KIND_REFERENCE,
    KIND_TRACKING,
    SECRET_PARAMS,
    Known,
    make_sample,
    sample_filename,
)
from .summary import parcel_title
from .views import Viewer

_LOGGER = logging.getLogger(__name__)

# The largest .eml file the page may send.
MAX_EML_BYTES = 1024 * 1024
PERSON_DOMAIN = "person"
FILE_PROVIDER = "file"

# What Parcels would do with an e-mail now.
ACTION_APPLY = "apply"
ACTION_RETURN = "return"
ACTION_REVIEW = "review"
ACTION_AI = "ai"
ACTION_FILTERED = "filtered"
ACTION_IGNORE = "ignore"
ACTION_NOT_PARCEL = "not_parcel"
ACTION_REFUND = "refund"
REASON_IGNORED_SENDER = "ignored_sender"
REASON_NOT_AUTHENTICATED = "not_authenticated"
# A link's secret value in the text an owner tool shows (see SECRET_PARAMS).
_SECRET_VALUE_RE = re.compile(
    r"([?&](?:" + "|".join(sorted(SECRET_PARAMS)) + r")=)[^&#\s\]\)\"'<>]+",
    re.IGNORECASE,
)


@dataclass(slots=True)
class Picked:
    """The e-mail an owner tool reads, and where it came from.

    ``numbers`` are what Parcels noted of it, or the local AI read in it, as
    (value, kind): a sample replaces them, whichever reader reads it.
    """

    message: MailMessage
    record: MessageRecord | None = None
    raw: bytes | None = None
    numbers: tuple[tuple[str, str], ...] = ()


def _error(key: str) -> ServiceValidationError:
    return validation_error(key)


def _message_key(
    engine: ParcelsEngine,
    *,
    parcel_id: str | None,
    origin_id: str | None,
    review_id: str | None,
    filtered_id: str | None,
    viewer: Viewer | None = None,
) -> tuple[str, tuple[tuple[str, str], ...]]:
    """Return the hash of the e-mail an owner chose, and the numbers noted of it.

    A parcel's e-mail only of a parcel the user may see, as its details.
    """
    data = engine.data
    key: str | None = None
    numbers: list[tuple[str, str]] = []
    if review_id is not None:
        item = data.review.get(review_id)
        key = item.message if item else None
        if item is not None and (suggestion := item.suggestion) is not None:
            numbers += [(n, KIND_TRACKING) for n in suggestion.tracking_numbers]
            numbers += [(n, KIND_ORDER) for n in suggestion.order_numbers]
            numbers += [
                (value, kind)
                for value, kind in (
                    (suggestion.reference, KIND_REFERENCE),
                    (suggestion.pickup_code, KIND_CODE),
                )
                if value
            ]
    elif filtered_id is not None:
        key = entry.message if (entry := data.filtered.get(filtered_id)) else None
    elif parcel_id is not None and origin_id is not None:
        parcel = engine.parcel(parcel_id)
        if viewer is not None and not viewer.can_see(parcel):
            raise _error("not_allowed")
        origin = parcel.origins.get(origin_id)
        key = origin.message if origin is not None else None
        if origin is not None:
            numbers += [(n, KIND_ORDER) for n in origin.order_numbers]
            numbers += [
                (value, kind)
                for value, kind in (
                    (origin.tracking_number, KIND_TRACKING),
                    (origin.reference, KIND_REFERENCE),
                )
                if value
            ]
    if not key:
        raise _error("unknown_message")
    return key, tuple(numbers)


async def async_pick(
    engine: ParcelsEngine,
    *,
    parcel_id: str | None = None,
    origin_id: str | None = None,
    review_id: str | None = None,
    filtered_id: str | None = None,
    eml: str | None = None,
    raw: bool = False,
    viewer: Viewer | None = None,
) -> Picked:
    """Return the e-mail an owner chose: from its mailbox, or the file sent.

    Downloaded as Parcels reads it, and as it was sent with ``raw``. Unlike
    reading it again, nothing is noted when a mailbox no longer has it. A
    file's sender is checked as the mailbox whose server wrote its topmost
    Authentication-Results header would check it, if Gmail or Outlook.com.
    A parcel's e-mail only for a ``viewer`` who may see the parcel.
    """
    hass = engine.hass
    if eml is not None:
        try:
            data = base64.b64decode(eml, validate=True)
        except binascii.Error, ValueError:
            raise _error("file_unreadable") from None
        if len(data) > MAX_EML_BYTES:
            raise _error("file_too_large")
        try:
            message = await hass.async_add_executor_job(
                partial(
                    message_from_bytes,
                    data,
                    mailbox="",
                    provider_id=FILE_PROVIDER,
                    provider=FILE_PROVIDER,
                )
            )
        except Exception:
            raise _error("file_unreadable") from None
        message.provider = provider_of(message) or FILE_PROVIDER
        return Picked(message, None, data)
    key, numbers = _message_key(
        engine,
        parcel_id=parcel_id,
        origin_id=origin_id,
        review_id=review_id,
        filtered_id=filtered_id,
        viewer=viewer,
    )
    record = engine.data.messages.get(key)
    if record is None:
        raise _error("unknown_message")
    gone = True
    for entry_id, provider_id in list(record.refs.items()):
        if (mailbox := engine.mailboxes.get(entry_id)) is None:
            gone = False
            continue
        try:
            message = await mailbox.client.async_fetch(provider_id)
            sent = await mailbox.client.async_fetch_raw(provider_id) if raw else None
        except MailNotFound:
            continue
        except Exception as err:
            # Only its type: a message could quote the e-mail.
            _LOGGER.debug("Owner tool download failed (%s)", type(err).__name__)
            gone = False
            continue
        return Picked(message, record, sent, numbers)
    raise _error("message_gone" if gone else "message_unavailable")


def reading_json(result: ParseResult) -> dict[str, Any]:
    """Return a reading as the page shows it; a code's presence, not the code."""
    return {
        "reader": result.parser,
        "kind": result.kind.value,
        "confidence": round(result.confidence, 2),
        "merchant": result.merchant,
        "order_numbers": list(result.order_numbers),
        "items": list(result.items),
        "language": result.language,
        # What its recipient fields say: how, never who (see recipients.py).
        "recipient": result.recipient.split(":", 1)[0] if result.recipient else None,
        "shipments": [
            {
                "carrier": shipment.carrier,
                "tracking_number": shipment.tracking_number,
                "kind": shipment.kind.value if shipment.kind else None,
                "eta_start": shipment.eta.start.isoformat() if shipment.eta else None,
                "eta_end": shipment.eta.end.isoformat() if shipment.eta else None,
                "window_start": (
                    time_to_str(shipment.eta.window_start) if shipment.eta else None
                ),
                "window_end": (
                    time_to_str(shipment.eta.window_end) if shipment.eta else None
                ),
                "event_time": dt_to_str(shipment.event_time),
                "pickup_point": shipment.pickup_point,
                "has_code": bool(shipment.pickup_code),
                "reference": shipment.reference,
                "order_numbers": list(shipment.order_numbers),
                "items": list(shipment.items),
                "collect_by": (
                    shipment.collect_by.isoformat() if shipment.collect_by else None
                ),
                "next_attempt": (
                    shipment.next_attempt.isoformat() if shipment.next_attempt else None
                ),
            }
            for shipment in result.shipments
        ],
    }


def why_json(
    message: MailMessage, verdict: SenderVerdict, result: ParseResult
) -> dict[str, Any]:
    """Return why: the sender check and the reading's notes, as diagnostics-safe codes."""
    return {
        "sender": {
            "domain": organizational_domain(message.sender_domain),
            "authenticated": verdict.authenticated,
            "known": verdict.known,
            "verified": verdict.verified,
            "shopify": verdict.shopify,
            "method": verdict.method,
            "reason": verdict.reason or None,
        },
        "notes": list(result.notes),
    }


def _joins(
    engine: ParcelsEngine,
    picked: Picked,
    result: ParseResult,
    viewer: Viewer,
) -> list[dict[str, Any]]:
    """Return which parcels the reading would join, applied to a copy of the data.

    Per shipment: the kept parcels whose e-mails it would share a parcel
    with, or none for a parcel of its own (new, or the one it has).
    """
    now = dt_util.utcnow()
    key = picked.record.hash if picked.record else picked.message.hash
    owners = picked.record.owners if picked.record else ()
    data = copy.deepcopy(engine.data)
    remove_parcel_origins(data, key, now)
    found: list[dict[str, Any]] = []
    for contribution in result_contributions(
        result,
        message_hash=key,
        time=min(picked.message.date, now),
        source=Source.PARSER,
        label=organizational_domain(picked.message.sender_domain),
        owner=owners[0] if owners else None,
        links=picked.message.links,
    ):
        applied = apply_contribution(data, contribution, now)
        parcel = data.parcels.get(applied.parcel_id) if applied.parcel_id else None
        others = (
            {o.id for o in parcel.origins.values() if o.message != key}
            if parcel is not None
            else set()
        )
        joined = [
            kept
            for kept in engine.data.parcels.values()
            if others.intersection(kept.origins)
        ]
        found.append(
            {
                "tracking_number": contribution.origin.tracking_number,
                "parcels": [
                    {
                        "id": kept.id,
                        "title": parcel_title(kept) if viewer.can_see(kept) else None,
                    }
                    for kept in sorted(joined, key=lambda p: p.created)
                ],
            }
        )
    return found


def would_do(
    engine: ParcelsEngine,
    picked: Picked,
    verdict: SenderVerdict,
    result: ParseResult,
    viewer: Viewer,
) -> dict[str, Any]:
    """Return what Parcels would do with the e-mail now, as _decide would, and why."""
    message = picked.message
    if engine.is_ignored(message.sender_domain):
        return {"action": ACTION_IGNORE, "reason": REASON_IGNORED_SENDER}
    if result.kind is MailKind.NOT_PARCEL and result.confidence >= CONFIDENCE_APPLY:
        return {"action": ACTION_REFUND if is_refund(result) else ACTION_NOT_PARCEL}
    if result.kind is MailKind.CUSTOMER_RETURN:
        if verdict.verified and is_confident(result):
            return {"action": ACTION_RETURN}
        return {"action": ACTION_REVIEW, "reason": review_reason(verdict, result)}
    if is_confident(result):
        if verdict.verified:
            return {
                "action": ACTION_APPLY,
                "shipments": _joins(engine, picked, result, viewer),
            }
        return {
            "action": ACTION_REVIEW,
            "reason": verdict.reason or REASON_UNKNOWN_SENDER,
        }
    if (
        engine.ai_active
        and verdict.authenticated
        and HELD_NOTES.isdisjoint(result.notes)
    ):
        return {"action": ACTION_AI, "reason": review_reason(verdict, result)}
    stored = picked.record is not None and message_outputs(
        engine.data, picked.record.hash
    )
    if suggestion_from_result(result) is None and not result.is_parcel and not stored:
        if not verdict.authenticated:
            return {"action": ACTION_IGNORE, "reason": REASON_NOT_AUTHENTICATED}
        if not verdict.known:
            return {"action": ACTION_FILTERED}
    return {"action": ACTION_REVIEW, "reason": review_reason(verdict, result)}


async def async_ai_reading(
    engine: ParcelsEngine, message: MailMessage
) -> dict[str, Any]:
    """Ask the local AI to read the e-mail, timed; its totals don't count it."""
    entity_id = engine.ai_entity
    if not entity_id:
        return {"error": "not_configured", "seconds": None}
    start = time.monotonic()
    try:
        validation = await async_extract(engine.hass, entity_id, message, engine.tz)
    except AIError as err:
        return {
            "error": type(err).__name__,
            "seconds": round(time.monotonic() - start, 1),
        }
    seconds = round(time.monotonic() - start, 1)
    result = validation.result
    return {
        "error": None,
        "seconds": seconds,
        "reading": reading_json(result) if result is not None else None,
        "notes": list(validation.notes),
    }


def shown_text(text: str) -> str:
    """Return the text Parcels read of an e-mail, as the owner tools show it.

    Codes are blanked out, as its reading only says that one was found, and
    so are links' secrets, such as GLS's Flex link key: only a parcel's own
    page may open such a link.
    """
    spans = sorted({*code_spans(text), *code_spans(text, locker=True)})
    parts: list[str] = []
    pos = 0
    for start, end in spans:
        if start < pos:
            continue
        parts.extend((text[pos:start], "\u2022" * (end - start)))
        pos = end
    parts.append(text[pos:])
    return _SECRET_VALUE_RE.sub("\\1\u2022\u2022\u2022", "".join(parts))


async def async_test_email(
    engine: ParcelsEngine, picked: Picked, viewer: Viewer, *, use_ai: bool
) -> dict[str, Any]:
    """Return how Parcels reads an e-mail, why, and what it would do now."""
    message = picked.message
    verdict = engine.verify(message)
    result = await engine.async_parse(message, verdict)
    engine.owner_counts["tested"] += 1
    from_file = picked.record is None
    return {
        "source": "file" if from_file else "mailbox",
        # A file's checks, read as written: as Gmail's or Outlook.com's, or none.
        "checked_as": (
            None
            if not from_file or message.provider == FILE_PROVIDER
            else message.provider
        ),
        "subject": message.subject,
        "sender": message.original_sender,
        "received": dt_to_str(message.received or message.date),
        # What the readers get of it: for administrators, in memory only.
        "text": shown_text(message.text),
        "reading": reading_json(result),
        "why": why_json(message, verdict, result),
        "would": would_do(engine, picked, verdict, result, viewer),
        "ai": await async_ai_reading(engine, message) if use_ai else None,
    }


def _people(hass: HomeAssistant) -> list[str]:
    """Return the names of Home Assistant's people."""
    return [
        str(state.attributes.get("friendly_name") or state.name)
        for state in hass.states.async_all(PERSON_DOMAIN)
    ]


async def async_known(engine: ParcelsEngine) -> Known:
    """Return the names and mailboxes a sample may never hold."""
    hass = engine.hass
    users = await hass.auth.async_get_users()
    names = [
        *_people(hass),
        *(u.name for u in users if u.name and not u.system_generated),
    ]
    addresses = [mailbox.address for mailbox in engine.mailboxes.values()]
    return Known(names=_unique(names), addresses=_unique(addresses))


def _unique(values: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(v.strip() for v in values if v and v.strip()))


async def async_sample(
    engine: ParcelsEngine, picked: Picked, ai_numbers: Iterable[str] = ()
) -> dict[str, Any]:
    """Make an anonymised sample of the e-mail, or say why there's none.

    The original's text and the sample's are returned for the review, side
    by side; what was replaced only by kind and count, numbers by format.
    ``ai_numbers`` are the numbers the local AI read in it, when the test
    asked it: replaced too. An e-mail from a mailbox whose text as it was
    sent is empty, or much shorter than what Parcels read of it there, gets
    none: an outline of its parts says why.
    """
    raw = picked.raw
    if raw is None:
        raise _error("message_unavailable")
    if len(raw) > MAX_RAW_BYTES:
        raise _error("file_too_large")
    known = await async_known(engine)
    sample = await engine.hass.async_add_executor_job(
        partial(
            make_sample,
            raw,
            engine.data.trusted_domains(),
            known,
            engine.tz,
            engine.workdays.holidays,
            provider=picked.message.provider,
            numbers=(*picked.numbers, *((n, KIND_TRACKING) for n in ai_numbers)),
            fetched_text=picked.message.text if picked.record is not None else None,
        )
    )
    engine.owner_counts[
        "sample_made" if sample.ok else f"sample_refused_{sample.reason}"
    ] += 1
    return {
        "ok": sample.ok,
        "reason": sample.reason,
        "filename": sample_filename(dt_util.now()) if sample.ok else None,
        "eml": sample.eml.decode("ascii", "replace") if sample.eml else None,
        "original_text": sample.original_text,
        "sample_text": sample.sample_text,
        "replaced": [
            {"kind": entry.kind, "count": entry.count, "formats": entry.formats}
            for entry in sample.replaced
        ],
        "parts": sample.parts,
    }
