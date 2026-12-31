"""Persisted data model of the Parcels integration.

Parcels are event-sourced. Every e-mail, 17TRACK update or manual edit adds an
*origin*, which holds the facts it carried (carrier, tracking number, merchant,
order numbers...), and *events*, which hold status changes with their time and
an optional delivery estimate. The current state of a parcel is derived from
both. That way records can be merged and split again without losing anything,
and an e-mail that arrives late can't move a parcel backwards: event times
decide, not arrival order.

Nothing here holds e-mail bodies. Sender addresses and subjects are kept only
for items in the "Needs review" and "Filtered" lists, which expire.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from enum import StrEnum
from functools import lru_cache
from itertools import combinations
import logging
import re
import secrets
from typing import Any, Final, Literal
import unicodedata

from homeassistant.util import dt as dt_util

from .const import (
    ALLOWED_TRANSITIONS,
    CARRIER_NAMES,
    STATUS_RANK,
    TERMINAL_STATUSES,
    LeftAt,
    MailKind,
    ParcelStatus,
)
from .parsers.base import CustomsDue, Eta
from .parsers.carriers import brand_carriers
from .parsers.codes import strip_codes
from .parsers.items import item_key, loose_same_key, same_key, unique_items
from .parsers.return_window import (
    MAX_DAYS as MAX_RETURN_WINDOW_DAYS,
    MAX_RETURN_DAYS,
    MIN_DAYS as MIN_RETURN_WINDOW_DAYS,
)
from .parsers.senders import (
    KNOWN_SENDERS,
    lookup,
    organizational_domain,
    relays_carrier_mail,
)
from .parsers.tracking import (
    CARRIER_PATTERNS,
    detect_carrier,
    normalize_tracking_number,
    number_key_text,
    paack_stem,
    tracking_url,
    validate_tracking_number,
)
from .recipients import resolve as resolve_recipient

_LOGGER = logging.getLogger(__name__)

MAX_ITEMS = 20
# Ends the ID of the origin that holds what the local AI filled in for an
# e-mail a parser read: the parser's origins end in "#0", "#1"…
FILL_ORIGIN_SUFFIX = "#ai"
# Marks, in Origin.typed_at, a carrier typed while the number was the order's.
TYPED_ORDER_MARK = "typed_order"


class Source(StrEnum):
    """Where a piece of information came from."""

    PARSER = "parser"
    AI = "ai"
    MANUAL = "manual"
    SEVENTEENTRACK = "seventeentrack"
    PARCELAPP = "parcelapp"


# Lower wins when origins disagree.
SOURCE_PRIORITY: dict[Source, int] = {
    Source.MANUAL: 0,
    Source.PARSER: 1,
    Source.SEVENTEENTRACK: 2,
    Source.PARCELAPP: 2,
    Source.AI: 3,
}

# Starts the ID of the origin that holds the Parcel app's news about a number.
# Releases before 0.1.6 skip a whole parcel with a source they don't know, so
# the Parcel app's origins and events are stored as 17TRACK's and told apart
# by this prefix when read back.
PARCELAPP_PREFIX = "pa:"


def _stored_source(source: Source) -> str:
    return Source.SEVENTEENTRACK.value if source is Source.PARCELAPP else source.value


def _loaded_source(value: Any, origin_id: Any) -> Source:
    source = _source(value)
    if (
        source is Source.SEVENTEENTRACK
        and isinstance(origin_id, str)
        and origin_id.startswith(PARCELAPP_PREFIX)
    ):
        return Source.PARCELAPP
    return source


def _source(value: Any) -> Source:
    """Read a stored source; one from a newer release reads as a parser's."""
    try:
        return Source(value or Source.PARSER)
    except ValueError:
        return Source.PARSER


class MessageState(StrEnum):
    """What happened to a processed e-mail."""

    APPLIED = "applied"
    REVIEW = "review"
    FILTERED = "filtered"
    QUEUED = "queued"
    IGNORED = "ignored"
    NOT_PARCEL = "not_parcel"
    DISMISSED = "dismissed"
    FAILED = "failed"


def new_id(prefix: str) -> str:
    """Return a short random identifier such as ``p_1a2b3c4d5e6f``."""
    return f"{prefix}_{secrets.token_hex(6)}"


# --- Serialisation helpers ---------------------------------------------------


def dt_to_str(value: datetime | None) -> str | None:
    """Serialise an aware datetime."""
    return value.isoformat() if value else None


def dt_from_str(value: Any) -> datetime | None:
    """Parse a serialised datetime; naive values are taken as UTC.

    A damaged value (see ``stored_dt``) gives None, as a missing one does.
    """
    try:
        return stored_dt(value)
    except ValueError:
        return None


def stored_dt(value: Any) -> datetime | None:
    """Parse a stored datetime as ``dt_from_str`` does, refusing a damaged one.

    Raises ValueError for a well-formed but impossible time ("month 13"). The
    stored entries' ``from_dict`` use this, so that an entry holding such a
    time is skipped rather than read with the time missing.
    """
    if not value:
        return None
    if isinstance(value, datetime):
        parsed: datetime | None = value
    else:
        try:
            parsed = dt_util.parse_datetime(str(value))
        except OverflowError as err:
            raise ValueError("impossible time") from err
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.UTC)
    return parsed


def date_from_str(value: Any) -> date | None:
    """Parse a ``YYYY-MM-DD`` date."""
    if not value:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def time_to_str(value: time | None) -> str | None:
    """Serialise a wall-clock time as ``HH:MM``."""
    return value.strftime("%H:%M") if value else None


def time_from_str(value: Any) -> time | None:
    """Parse ``HH:MM`` or ``HH:MM:SS``."""
    if not value:
        return None
    if isinstance(value, time):
        return value.replace(second=0, microsecond=0, tzinfo=None)
    try:
        parsed = time.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed.replace(second=0, microsecond=0, tzinfo=None)


def date_to_str(value: date | None) -> str | None:
    """Serialise a date as ``YYYY-MM-DD``."""
    return value.isoformat() if value else None


def left_at_from_str(value: Any) -> LeftAt | None:
    """Parse where a parcel was left; None for anything else."""
    try:
        return LeftAt(value) if value else None
    except ValueError:
        return None


def eta_to_dict(eta: Eta | None) -> dict[str, str | None] | None:
    """Serialise a delivery estimate."""
    if eta is None:
        return None
    return {
        "start": eta.start.isoformat(),
        "end": eta.end.isoformat(),
        "window_start": time_to_str(eta.window_start),
        "window_end": time_to_str(eta.window_end),
    }


def customs_to_dict(customs: CustomsDue | None) -> dict[str, Any] | None:
    """Serialise what a customs notice says is due."""
    if customs is None:
        return None
    return {
        "payment": customs.payment,
        "amount": customs.amount,
        "currency": customs.currency,
        "pay_by": date_to_str(customs.pay_by),
        "url": customs.url,
        "settled": customs.settled,
        "nothing_due": customs.nothing_due,
    }


_AMOUNT_RE = re.compile(r"[0-9]{1,7}(?:\.[0-9]{1,2})?")
_CURRENCY_RE = re.compile(r"[A-Z]{3}")


def customs_from_dict(data: Any) -> CustomsDue | None:
    """Parse what a customs notice said is due; damaged values are left out."""
    if not isinstance(data, Mapping):
        return None
    amount = data.get("amount")
    currency = data.get("currency")
    url = data.get("url")
    return CustomsDue(
        payment=data.get("payment") is True,
        amount=amount
        if isinstance(amount, str) and _AMOUNT_RE.fullmatch(amount)
        else None,
        currency=currency
        if isinstance(currency, str) and _CURRENCY_RE.fullmatch(currency)
        else None,
        pay_by=date_from_str(data.get("pay_by")),
        url=url if isinstance(url, str) and url.startswith("https://") else None,
        settled=data.get("settled") is True,
        nothing_due=data.get("settled") is True and data.get("nothing_due") is True,
    )


def merge_customs(old: CustomsDue | None, new: CustomsDue) -> CustomsDue:
    """Return a customs notice with what a later one of the same hold adds.

    What the later one says wins; what it leaves out stays. A later one
    that says it was paid, or that nothing is due from you, ends the
    request.
    """
    if old is None or new.settled:
        return new
    amount, currency = (
        (new.amount, new.currency) if new.amount else (old.amount, old.currency)
    )
    payment = old.payment or new.payment
    return CustomsDue(
        payment=payment,
        amount=amount,
        currency=currency,
        pay_by=new.pay_by or old.pay_by,
        url=new.url or old.url,
        settled=old.settled and not payment,
        nothing_due=old.nothing_due and not payment,
    )


def eta_from_dict(data: Any) -> Eta | None:
    """Parse a serialised delivery estimate."""
    if not isinstance(data, Mapping):
        return None
    start = date_from_str(data.get("start"))
    if start is None:
        return None
    end = date_from_str(data.get("end")) or start
    return Eta(
        start=start,
        end=max(start, end),
        window_start=time_from_str(data.get("window_start")),
        window_end=time_from_str(data.get("window_end")),
    )


def local_date(value: datetime) -> date:
    """Return the date of an aware datetime in HA's time zone."""
    return dt_util.as_local(value).date()


# The day every parcel's state is read for during a pass, see one_day().
_pass_day: date | None = None


@contextmanager
def one_day() -> Iterator[None]:
    """Read every parcel's state for the day this started, until it ends.

    A state checks the day on each read (a new day can change the expected
    date), and a pass over thousands of parcels reads them so often that
    reading the clock each time took longer than the rest of it. Midnight
    within the block counts after it; a block within it keeps its day. Only
    for code that doesn't await, so that no other task reads with that day.
    Also a decorator.
    """
    global _pass_day
    if _pass_day is not None:
        yield
        return
    _pass_day = local_date(dt_util.utcnow())
    try:
        yield
    finally:
        _pass_day = None


def _tuple(value: Any) -> tuple[str, ...]:
    if not value:
        return ()
    return tuple(str(item) for item in value)


def _compact(
    data: dict[str, Any], keep: frozenset[str] = frozenset()
) -> dict[str, Any]:
    """Drop keys whose value is None, empty or False, to keep the file small.

    The keys in ``keep`` stay when empty: only None drops them.
    """
    return {
        k: v
        for k, v in data.items()
        if (v is not None if k in keep else v not in (None, (), [], {}, False))
    }


# A private parcel's owners stay stored when there are none: no one owns it,
# which a restart mustn't read as owners still to fix (#33).
_KEEP_EMPTY = frozenset({"private_owners"})


# Words that start the legal part of a company name, e.g. "Amazon EU S.à r.l."
_LEGAL_WORDS = frozenset(
    {
        "ag",
        "branch",
        "bv",
        "gmbh",
        "inc",
        "kg",
        "lda",
        "limited",
        "llc",
        "ltd",
        "niederlassung",
        "nv",
        "plc",
        "sa",
        "sarl",
        "sas",
        "sl",
        "slu",
        "spa",
        "srl",
        "succursale",
        "sucursal",
        "unipessoal",
    }
)
_REGION_WORDS = frozenset({"eu", "europe"})
# Words a shop's or carrier's name may end with: "DHL Express", "Amazon Spain".
_NAME_TAIL_WORDS = frozenset(
    {
        "be",
        "belgium",
        "de",
        "delivery",
        "deutschland",
        "es",
        "espana",
        "eu",
        "europe",
        "express",
        "fr",
        "france",
        "international",
        "it",
        "italia",
        "logistics",
        "marketplace",
        "nederland",
        "nl",
        "online",
        "parcel",
        "portugal",
        "pt",
        "shipping",
        "shop",
        "spain",
        "store",
    }
)


def _name_tokens(name: str, *, scripts: bool = False) -> list[str]:
    """Split a merchant name into folded words; ``S.à r.l.`` becomes ``sarl``.

    Only Latin letters and digits count, or with ``scripts`` the letters of
    any script too ("Озон" is ``озон``).
    """
    folded = unicodedata.normalize("NFKD", name.casefold())
    folded = "".join(c for c in folded if not unicodedata.combining(c)).strip()
    folded = re.sub(r"\.(com|net|org|shop|store|co)?(\.?[a-z]{2})?$", "", folded)
    tokens: list[str] = []
    letters = ""
    for token in re.findall(r"[^\W_]+" if scripts else r"[0-9a-z]+", folded):
        if len(token) == 1 and token.isalpha():
            letters += token
            continue
        if letters:
            tokens.append(letters)
            letters = ""
        tokens.append(token)
    if letters:
        tokens.append(letters)
    return tokens


# Merchants with a sender entry, by their words: their legal entities and
# marketplaces ("Amazon.es", "AMAZON EU SARL") show under one name.
_KNOWN_MERCHANTS: dict[tuple[str, ...], str] = {
    tuple(_name_tokens(info.name)): info.name
    for info in KNOWN_SENDERS.values()
    if info.kind == "merchant"
}


def _merchant_tokens(name: str, *, scripts: bool = False) -> list[str]:
    """Return a merchant name's words without its legal suffix."""
    tokens = _name_tokens(name, scripts=scripts)
    for index, token in enumerate(tokens):
        if index and token in _LEGAL_WORDS:
            tokens = tokens[:index]
            while len(tokens) > 1 and tokens[-1] in _REGION_WORDS:
                tokens.pop()
            break
    return tokens


@lru_cache(maxsize=4096)
def merchant_key(name: str | None) -> str:
    """Normalise a merchant name for comparisons: ``Amazon.es`` -> ``amazon``.

    Legal suffixes don't count: ``AMAZON EU SARL SUCURSAL EN`` -> ``amazon``.
    Neither do a website's ending, spaces and punctuation ("Exemplostore.com"
    and "Exemplo Store" are ``exemplostore``), nor "www." or the rest of its
    address ("https://www.zara.com/pt/" is ``zara``), as :func:`shop_key`
    compares shops. The whole name counts: "Exemplo" and "Exemplo Store" differ.
    """
    if not name:
        return ""
    tokens = _merchant_tokens(_site_name(name))
    for words in _KNOWN_MERCHANTS:
        if tuple(tokens[: len(words)]) == words:
            return "".join(words)
    return "".join(tokens)


# A website's address: its host, without "www." ("https://www.zara.com/pt/").
_URL_HOST_RE = re.compile(r"\Ahttps?://([^/?#\s]+)", re.IGNORECASE)
_WWW_RE = re.compile(r"\Awww\.", re.IGNORECASE)


def _site_name(name: str) -> str:
    """Return a name without a website address's scheme, "www." and path."""
    text = name.strip()
    if host := _URL_HOST_RE.match(text):
        text = host.group(1)
    return _WWW_RE.sub("", text)


# Words of an address that name no shop: "https://" or "www" alone.
_ADDRESS_WORDS = frozenset({"http", "https", "www"})


@lru_cache(maxsize=1024)
def shop_key(name: str | None) -> str:
    """Return a shop's name as the options of muting, triggers and conditions
    compare it.

    As :func:`merchant_key`, also without "www." or the rest of a website's
    address ("www.amazon.es" and "https://www.amazon.es/" are ``amazon``); a
    name with letters of other scripts keeps them, casefolded ("Озон" is
    ``озон``). Empty for a name without letters or digits, or with only an
    address's words ("https://", "www").
    """
    if not name:
        return ""
    text = _site_name(name)
    tokens = _merchant_tokens(text, scripts=True)
    if all(token in _ADDRESS_WORDS for token in tokens):
        return ""
    if all(token.isascii() for token in tokens):
        return merchant_key(text)
    return "".join(tokens)


def shop_keys(*names: str | None) -> set[str]:
    """Return the keys a parcel's shop names match options by.

    Each name's :func:`shop_key`, and its :func:`merchant_key`: a name with
    words of other scripts is also its Latin words, as before ("Zara
    Ελλάδα" is Zara's too).
    """
    keys = {key for name in names for key in (shop_key(name), merchant_key(name))}
    keys.discard("")
    return keys


def _named(tokens: list[str], keys: Iterable[str]) -> bool:
    """Return True when words are one of keys, then only a name's tail words."""
    keys = set(keys) - {""}
    return any(
        "".join(tokens[:end]) in keys
        and all(token in _NAME_TAIL_WORDS for token in tokens[end:])
        for end in range(1, len(tokens) + 1)
    )


def is_merchant_name(text: str | None, names: Iterable[str | None] = ()) -> bool:
    """Return True when a text is only a shop's name: a known one, or one of names.

    Unlike :func:`known_merchant_name`, an item named after its shop isn't:
    ``Amazon.es`` and ``Amazon Spain`` are, ``Amazon Basics cable`` isn't.
    """
    if not text or not (tokens := _merchant_tokens(text)):
        return False
    return _named(
        tokens,
        (
            *("".join(words) for words in _KNOWN_MERCHANTS),
            *(merchant_key(name) for name in names if name),
        ),
    )


def is_one_word(text: str | None) -> bool:
    """Return True when a text is at most one word, besides a name's tail words.

    Like a shop's name Parcels may not know: ``SHEIN``, ``Temu Store``.
    An item's title rarely is.
    """
    tokens = _merchant_tokens(text) if text else []
    while len(tokens) > 1 and tokens[-1] in _NAME_TAIL_WORDS:
        tokens.pop()
    return len(tokens) <= 1


# Words a description may add to a shop's name without naming an item:
# "Amazon.es order", "Encomenda da Amazon", "Commande Amazon".
_GENERIC_TITLE_WORDS = frozenset(
    {
        # en
        "a",
        "an",
        "delivery",
        "from",
        "my",
        "of",
        "order",
        "package",
        "parcel",
        "shipment",
        "the",
        # pt
        "da",
        "de",
        "do",
        "encomenda",
        "entrega",
        "envio",
        "meu",
        "minha",
        "pacote",
        "pedido",
        # es
        "del",
        "mi",
        "paquete",
        # fr
        "colis",
        "commande",
        "du",
        "la",
        "le",
        "livraison",
        "ma",
        "mon",
        # de
        "bestellung",
        "lieferung",
        "mein",
        "meine",
        "paket",
        "sendung",
        "von",
        # it
        "consegna",
        "di",
        "il",
        "mio",
        "ordine",
        "pacco",
        "spedizione",
        # nl
        "bestelling",
        "levering",
        "mijn",
        "pakket",
        "van",
        "zending",
    }
)


def is_generic_title(text: str | None, names: Iterable[str | None] = ()) -> bool:
    """Return True when a description names no item, only who sends it.

    One word, or a shop's or carrier's name, also with words like ``order``:
    ``SHEIN``, ``Correos Express``, ``Amazon.es order``, ``Encomenda da
    Amazon``; names adds shops Parcels doesn't know.
    """
    core = " ".join(
        token
        for token in (_name_tokens(text) if text else [])
        if token not in _GENERIC_TITLE_WORDS
    )
    return is_one_word(core) or is_carrier_name(core) or is_merchant_name(core, names)


_KNOWN_MERCHANT_NAMES: dict[str, str] = {
    "".join(words): name for words, name in _KNOWN_MERCHANTS.items()
}


def known_merchant_name(text: str | None) -> str | None:
    """Return the known merchant free text starts with: ``Amazon.es order``."""
    return _KNOWN_MERCHANT_NAMES.get(merchant_key(text)) if text else None


def merchant_display(name: str | None) -> str | None:
    """Return the name to show for a merchant: ``Amazon.es`` -> ``Amazon``."""
    if not name:
        return name
    return _KNOWN_MERCHANT_NAMES.get(merchant_key(name), name)


def order_key(merchant: str | None, number: str) -> str | None:
    """Return the key of an order number.

    Long order numbers (Amazon's ``405-1234567-1234567``) are unique on their
    own. Short ones (a shop's ``#1001``) only together with the merchant.
    """
    normalised = re.sub(r"[^0-9A-Z]", "", number.upper())
    if not normalised:
        return None
    if len(normalised) >= 8:
        return f"ord:{normalised}"
    if not (merchant_part := merchant_key(merchant)):
        return None
    return f"ord:{merchant_part}:{normalised}"


# --- Parcels -----------------------------------------------------------------

_CLEARABLE = ("carrier", "tracking_number", "merchant", "pickup_point", "pickup_code")


@dataclass(slots=True)
class Origin:
    """One source record of a parcel: an e-mail shipment, a 17TRACK package or
    a manual edit.

    In a manual origin, ``None`` means "not set" and an empty string means
    "cleared by the user".
    """

    id: str
    source: Source
    time: datetime
    label: str = ""
    carrier: str | None = None
    tracking_number: str | None = None
    amazon_shipment_id: str | None = None
    # A shipment number other than the tracking number: the part of Paack's
    # order ID before "_", or a shop's own shipment number, which may be the
    # carrier's tracking number too.
    reference: str | None = None
    merchant: str | None = None
    order_numbers: tuple[str, ...] = ()
    items: tuple[str, ...] = ()
    pickup_point: str | None = None
    pickup_code: str | None = None
    tracking_url: str | None = None
    message: str | None = None
    owners: tuple[str, ...] = ()
    confirmed: bool = False
    # What the user calls the parcel in the Parcel app.
    name: str | None = None
    # The marketplace seller that a shop's e-mail names, besides the shop.
    seller: str | None = None
    # When the user last typed or cleared each field of a manual origin, so
    # that a pickup point or code he typed belongs to where the parcel was,
    # and TYPED_ORDER_MARK (see derive_state).
    typed_at: dict[str, datetime] = field(default_factory=dict)
    # The status Parcels showed when he typed a pickup point or code: at the
    # point, out for delivery, or ahead of the point (see derive_state).
    typed_status: dict[str, ParcelStatus] = field(default_factory=dict)
    # Only the shipment's reference put it in this package of the shipment:
    # reconciling may move it to another package (see dedup._pair_by_reference).
    by_reference: bool = False
    # Only its order put it in this package of the order: reconciling may
    # move it to another (see dedup._place_order_mail).
    by_order: bool = False
    # A shop's news that its order came, which closes the order's only
    # package: decided when the e-mail was read (see dedup.order_came_now()),
    # and taken back for good once later news doesn't fit it (see
    # dedup._take_back_order_came()) or the user says it didn't come.
    order_came: bool = False
    # The shop's order page, from an e-mail that said the order shipped
    # without a tracking number; kept only while the parcel awaits one (see
    # reminders.py).
    order_link: str | None = None
    # What the shop's e-mail says of returns (see parsers.return_window): the
    # last day to return the order, or the days from its delivery.
    return_by: date | None = None
    return_days: int | None = None
    # What the e-mail's recipient fields said, as a code: never the name
    # (see recipients.py).
    recipient: str | None = None

    @property
    def added_by_hand(self) -> bool:
        """Return True for the origin of a parcel the user added himself.

        His edits are manual origins too, but never confirmed.
        """
        return self.source is Source.MANUAL and self.confirmed

    def as_dict(self) -> dict[str, Any]:
        """Serialise the origin."""
        return _compact(
            {
                "id": self.id,
                "source": _stored_source(self.source),
                "time": dt_to_str(self.time),
                "label": self.label,
                "carrier": self.carrier,
                "tracking_number": self.tracking_number,
                "amazon_shipment_id": self.amazon_shipment_id,
                "reference": self.reference,
                "merchant": self.merchant,
                "order_numbers": list(self.order_numbers),
                "items": list(self.items),
                "pickup_point": self.pickup_point,
                "pickup_code": self.pickup_code,
                "tracking_url": self.tracking_url,
                "message": self.message,
                "owners": list(self.owners),
                "confirmed": self.confirmed,
                "name": self.name,
                "seller": self.seller,
                "typed_at": {
                    key: dt_to_str(value) for key, value in self.typed_at.items()
                },
                "typed_status": {
                    key: value.value for key, value in self.typed_status.items()
                },
                "by_reference": self.by_reference,
                "by_order": self.by_order,
                "order_came": self.order_came,
                "order_link": self.order_link,
                "return_by": self.return_by.isoformat() if self.return_by else None,
                "return_days": self.return_days,
                "recipient": self.recipient,
            }
        ) | {
            # Keep explicit clears of manual origins.
            key: ""
            for key in _CLEARABLE
            if getattr(self, key) == ""
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Origin:
        """Parse a serialised origin."""
        sent = stored_dt(data.get("time")) or dt_util.utcnow()
        return cls(
            id=str(data["id"]),
            source=_loaded_source(data.get("source"), data["id"]),
            time=sent,
            label=str(data.get("label", "")),
            carrier=data.get("carrier"),
            tracking_number=data.get("tracking_number"),
            amazon_shipment_id=data.get("amazon_shipment_id"),
            reference=data.get("reference") or None,
            merchant=data.get("merchant"),
            order_numbers=_tuple(data.get("order_numbers")),
            items=_tuple(data.get("items")),
            pickup_point=data.get("pickup_point"),
            pickup_code=data.get("pickup_code"),
            tracking_url=data.get("tracking_url"),
            message=data.get("message"),
            owners=_tuple(data.get("owners")),
            confirmed=bool(data.get("confirmed", False)),
            name=data.get("name") or None,
            seller=data.get("seller") or None,
            typed_at=_typed_at(data.get("typed_at")),
            typed_status=_typed_status(data.get("typed_status")),
            by_reference=bool(data.get("by_reference", False)),
            by_order=bool(data.get("by_order", False)),
            order_came=bool(data.get("order_came", False)),
            order_link=link
            if isinstance(link := data.get("order_link"), str) and link
            else None,
            return_by=_return_by(data.get("return_by"), sent),
            return_days=_return_days(data.get("return_days")),
            recipient=_text(data.get("recipient")),
        )


def _text(value: Any) -> str | None:
    """Return a stored text, or None for anything else or an empty one."""
    return value if isinstance(value, str) and value else None


def _return_by(value: Any, sent: datetime) -> date | None:
    """Read a stored last day to return, within what an e-mail sent then can give."""
    day = date_from_str(value)
    first = local_date(sent)
    if day is None or not first < day <= first + timedelta(days=MAX_RETURN_DAYS):
        return None
    return day


def _return_days(value: Any) -> int | None:
    """Read a stored number of days to return, within what an e-mail can give."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if MIN_RETURN_WINDOW_DAYS <= value <= MAX_RETURN_WINDOW_DAYS else None


def _typed_at(value: Any) -> dict[str, datetime]:
    """Read the stored times of a manual origin's edits, skipping bad ones."""
    if not isinstance(value, Mapping):
        return {}
    typed: dict[str, datetime] = {}
    for key, stored in value.items():
        try:
            when = stored_dt(stored)
        except ValueError, TypeError:
            continue
        if when is not None:
            typed[str(key)] = when
    return typed


def _typed_status(value: Any) -> dict[str, ParcelStatus]:
    """Read the stored statuses of a manual origin's edits, skipping bad ones."""
    if not isinstance(value, Mapping):
        return {}
    typed: dict[str, ParcelStatus] = {}
    for key, stored in value.items():
        try:
            typed[str(key)] = ParcelStatus(stored)
        except ValueError, TypeError:
            continue
    return typed


# Why a delivery was only inferred: another parcel of the shop was delivered
# around its dates, a return of its order was started, another package of its
# shipment was delivered, or it had no news for three weeks.
type InferredReason = Literal["shop", "return", "shipment", "quiet"]
# The label of a delivery inferred from a return of the parcel's order.
INFERRED_RETURN = "return"
# The label of a delivery inferred from another package of its shipment.
INFERRED_SHIPMENT = "shipment"


def inference_reason(kind: MailKind | None, label: str | None) -> InferredReason:
    """Return why an inferred event concluded a delivery."""
    if label == INFERRED_RETURN:
        return "return"
    if label == INFERRED_SHIPMENT:
        return "shipment"
    return "quiet" if kind is None else "shop"


@dataclass(slots=True)
class ParcelEvent:
    """A status change or a new delivery estimate."""

    time: datetime
    source: Source
    origin: str | None = None
    status: ParcelStatus | None = None
    kind: MailKind | None = None
    eta: Eta | None = None
    clears_eta: bool = False
    label: str | None = None
    force: bool = False
    # A delivery concluded from another parcel of the same merchant (kind
    # "delivered"), from a return of the parcel's order (``label`` is then
    # "return"), from another package of its shipment (``label`` is then
    # "shipment"), or from three weeks without news (no kind).
    inferred: bool = False
    # The source gave no date it could read: ``time`` only places the event
    # after the last thing known to have come before it, on that day. With
    # ``dayless``, nothing did: the day isn't known either. With
    # ``timeless``, the source gave the day but not the time: ``time`` is on
    # that day. It had happened ``by`` then, when it was first seen.
    undated: bool = False
    dayless: bool = False
    by: datetime | None = None
    timeless: bool = False
    # What the source said besides the status: the last day to collect the
    # parcel at its pickup point, the day of the next attempt after a missed
    # one, where a delivered parcel was left, and the later day a missed
    # delivery's parcel can be collected from.
    collect_by: date | None = None
    next_attempt: date | None = None
    left_at: LeftAt | None = None
    available_from: date | None = None
    # What a carrier's customs notice says is due (kind "customs").
    customs: CustomsDue | None = None
    # When the user said the parcel came, marking it delivered by hand or
    # keeping a delivery Parcels inferred: ``time`` is when it came, which
    # can be a doorbell's ring from before (#54).
    noted: datetime | None = None
    id: str = field(default_factory=lambda: secrets.token_hex(6))

    def as_dict(self) -> dict[str, Any]:
        """Serialise the event."""
        return _compact(
            {
                "id": self.id,
                "time": dt_to_str(self.time),
                "source": _stored_source(self.source),
                "origin": self.origin,
                "status": self.status.value if self.status else None,
                "kind": self.kind.value if self.kind else None,
                "eta": eta_to_dict(self.eta),
                "clears_eta": self.clears_eta,
                "label": self.label,
                "force": self.force,
                "inferred": self.inferred,
                "undated": self.undated,
                "dayless": self.dayless,
                "by": dt_to_str(self.by),
                "timeless": self.timeless,
                "collect_by": date_to_str(self.collect_by),
                "next_attempt": date_to_str(self.next_attempt),
                "left_at": self.left_at.value if self.left_at else None,
                "available_from": date_to_str(self.available_from),
                "customs": customs_to_dict(self.customs),
                "noted": dt_to_str(self.noted),
            }
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ParcelEvent:
        """Parse a serialised event."""
        return cls(
            id=str(data.get("id") or secrets.token_hex(6)),
            time=stored_dt(data.get("time")) or dt_util.utcnow(),
            source=_loaded_source(data.get("source"), data.get("origin")),
            origin=data.get("origin"),
            status=ParcelStatus(data["status"]) if data.get("status") else None,
            kind=MailKind(data["kind"]) if data.get("kind") else None,
            eta=eta_from_dict(data.get("eta")),
            clears_eta=bool(data.get("clears_eta", False)),
            label=data.get("label"),
            force=bool(data.get("force", False)),
            inferred=bool(data.get("inferred", False)),
            undated=bool(data.get("undated", False)),
            dayless=bool(data.get("dayless", False)),
            by=stored_dt(data.get("by")),
            timeless=bool(data.get("timeless", False)),
            collect_by=date_from_str(data.get("collect_by")),
            next_attempt=date_from_str(data.get("next_attempt")),
            left_at=left_at_from_str(data.get("left_at")),
            available_from=date_from_str(data.get("available_from")),
            customs=customs_from_dict(data.get("customs")),
            noted=stored_dt(data.get("noted")),
        )


# What Home Assistant saw at the door (see :mod:`.doorstep`).
HOME_DOORBELL: Final = "doorbell"
HOME_SENSOR: Final = "sensor"
HOME_CAMERA: Final = "camera"
HOME_KINDS: Final = (HOME_DOORBELL, HOME_SENSOR, HOME_CAMERA)
# The most notes a parcel keeps: the newest.
MAX_HOME_EVENTS: Final = 20


@dataclass(frozen=True, slots=True)
class HomeEvent:
    """A doorbell's ring, a sensor or a camera's package near a parcel's delivery.

    A note on the parcel's timeline with its time and kind only: never a
    status, and nothing else about the door, the device or who was home.
    """

    at: datetime
    kind: str

    def as_dict(self) -> dict[str, Any]:
        """Serialise the note."""
        return {"at": dt_to_str(self.at), "kind": self.kind}

    @classmethod
    def from_dict(cls, data: Any) -> HomeEvent | None:
        """Parse a serialised note; None for a damaged one."""
        if not isinstance(data, Mapping) or data.get("kind") not in HOME_KINDS:
            return None
        at = dt_from_str(data.get("at"))
        return cls(at=at, kind=str(data["kind"])) if at is not None else None


def home_events(*lists: Iterable[HomeEvent]) -> list[HomeEvent]:
    """Return notes together, each once, oldest first: the newest MAX_HOME_EVENTS."""
    unique = {(event.at, event.kind): event for notes in lists for event in notes}
    return sorted(unique.values(), key=lambda event: (event.at, event.kind))[
        -MAX_HOME_EVENTS:
    ]


@dataclass(slots=True)
class AutoMerge:
    """A heuristic merge that the user should check, with the origins to undo.

    ``origin`` is the origin the heuristic linked; ``origins`` lists more
    origins that leave with it, when a whole parcel was merged. ``groups``
    is set when several merges share the flag, such as Amazon shipments
    linked one by one to the package that carried them: on undo, each group
    leaves as its own parcel.
    """

    origin: str
    at: datetime
    reason: str
    origins: tuple[str, ...] = ()
    groups: tuple[tuple[str, ...], ...] = ()

    @property
    def all_origins(self) -> set[str]:
        """Return every origin that leaves on undo."""
        return {self.origin, *self.origins}

    def as_dict(self) -> dict[str, Any]:
        """Serialise the flag."""
        data: dict[str, Any] = {
            "origin": self.origin,
            "at": dt_to_str(self.at),
            "reason": self.reason,
        }
        if self.origins:
            data["origins"] = list(self.origins)
        if self.groups:
            data["groups"] = [list(group) for group in self.groups]
        return data

    @classmethod
    def from_dict(cls, data: Any) -> AutoMerge | None:
        """Parse a serialised flag."""
        if not isinstance(data, Mapping) or not data.get("origin"):
            return None
        groups = data.get("groups")
        return cls(
            origin=str(data["origin"]),
            at=stored_dt(data.get("at")) or dt_util.utcnow(),
            reason=str(data.get("reason", "")),
            origins=_tuple(data.get("origins")),
            groups=tuple(
                group
                for value in (groups if isinstance(groups, list) else ())
                if isinstance(value, list) and (group := _tuple(value))
            ),
        )


@dataclass(frozen=True, slots=True)
class MergeSide:
    """A parcel's privacy and people as a merge by hand found them, which its
    Undo gives back (#49 review 5): whether it was private, its owners then,
    and who the user said it is for, or isn't; and whether he said it isn't
    for the home, which Undo gives both sides when said after it, and else
    each its own, and whether it was archived then (#53)."""

    private: bool = False
    owners: tuple[str, ...] = ()
    recipient_yes: str | None = None
    recipient_no: tuple[str, ...] = ()
    not_mine: bool = False
    archived: bool = False

    @classmethod
    def of(cls, parcel: Parcel) -> MergeSide:
        """Return a parcel's privacy and people as they are."""
        return cls(
            private=parcel.private,
            owners=tuple(parcel.state.owners) if parcel.private else (),
            recipient_yes=parcel.recipient_yes,
            recipient_no=tuple(parcel.recipient_no),
            not_mine=parcel.not_mine,
            archived=parcel.archived is not None,
        )

    @staticmethod
    def joined(sides: Iterable[MergeSide]) -> MergeSide:
        """Return the sides of a merge as one, as merging joins them: private
        when one is, with the private ones' owners alone (#33)."""
        found = list(sides)
        private = [side for side in found if side.private]
        return MergeSide(
            private=bool(private),
            owners=tuple(sorted({owner for side in private for owner in side.owners})),
            recipient_yes=next(
                (side.recipient_yes for side in found if side.recipient_yes), None
            ),
            recipient_no=tuple(
                dict.fromkeys(name for side in found for name in side.recipient_no)
            ),
            not_mine=any(side.not_mine for side in found),
            archived=bool(found) and all(side.archived for side in found),
        )

    @property
    def privacy(self) -> tuple[bool, tuple[str, ...]]:
        """Return whether it's private, and whose."""
        return self.private, self.owners

    @property
    def people(self) -> tuple[str | None, tuple[str, ...]]:
        """Return who the user said it is for, and isn't."""
        return self.recipient_yes, self.recipient_no

    def as_dict(self) -> dict[str, Any]:
        """Serialise the side."""
        return _compact(
            {
                "private": self.private,
                "owners": list(self.owners),
                "recipient_yes": self.recipient_yes,
                "recipient_no": list(self.recipient_no),
                "not_mine": self.not_mine,
                "archived": self.archived,
            }
        )

    @classmethod
    def from_dict(cls, data: Any) -> MergeSide | None:
        """Parse a serialised side; None for anything else. An empty mapping
        is a shared parcel without people."""
        if not isinstance(data, Mapping):
            return None
        private = data.get("private") is True
        return cls(
            private=private,
            owners=_texts(data.get("owners")) if private else (),
            recipient_yes=_text(data.get("recipient_yes")),
            recipient_no=_texts(data.get("recipient_no")),
            not_mine=data.get("not_mine") is True,
            archived=data.get("archived") is True,
        )


@dataclass(frozen=True, slots=True)
class HandMerge:
    """The merges a user made into a parcel, which Undo takes apart (#49).

    ``groups`` holds the origins of each parcel merged in, in the order they
    came; on undo, each leaves as a parcel of its own. ``at`` is when the
    last one came. ``sides`` holds each one's privacy and people before the
    merge, ``base`` the parcel's own before its first merge, with its own
    origins then (``base_origins``), and ``after`` its privacy and people
    right after the last one: Undo gives each back, unless the user changed
    them since (#49 review 5). Each is None when not known.
    """

    at: datetime
    groups: tuple[tuple[str, ...], ...]
    sides: tuple[MergeSide | None, ...] = ()
    base: MergeSide | None = None
    base_origins: tuple[str, ...] = ()
    after: MergeSide | None = None

    @property
    def all_origins(self) -> set[str]:
        """Return every origin that leaves on undo."""
        return {origin for group in self.groups for origin in group}

    def side(self, index: int) -> MergeSide | None:
        """Return the privacy and people of a group's parcel, when known."""
        return self.sides[index] if index < len(self.sides) else None

    def without(self, origins: Iterable[str]) -> HandMerge | None:
        """Return the record without some origins; None once nothing is left."""
        gone = set(origins)
        kept = [
            (group, self.side(index))
            for index, old in enumerate(self.groups)
            if (group := tuple(origin for origin in old if origin not in gone))
        ]
        if not kept:
            return None
        return replace(
            self,
            groups=tuple(group for group, _side in kept),
            sides=tuple(side for _group, side in kept),
        )

    @staticmethod
    def join(*records: HandMerge | None) -> HandMerge | None:
        """Return one record of several parcels' merges, or None without any.

        The first is the record of the parcel that stays: its own privacy and
        people before its first merge are the merged parcel's. What it was
        right after is no longer known.
        """
        found = [record for record in records if record is not None]
        if not found:
            return None
        first = records[0] if records else None
        return HandMerge(
            at=max(record.at for record in found),
            groups=tuple(group for record in found for group in record.groups),
            sides=tuple(
                record.side(index)
                for record in found
                for index in range(len(record.groups))
            ),
            base=first.base if first is not None else None,
            base_origins=first.base_origins if first is not None else (),
        )

    def as_dict(self) -> dict[str, Any]:
        """Serialise the record.

        A side that is known stays, also a shared one without people, whose
        mapping is empty: only an unknown one is left out (#49 review 5).
        """
        return _compact(
            {
                "at": dt_to_str(self.at),
                "groups": [list(group) for group in self.groups],
                "sides": (
                    [
                        side.as_dict()
                        if (side := self.side(index)) is not None
                        else None
                        for index in range(len(self.groups))
                    ]
                    if any(side is not None for side in self.sides)
                    else None
                ),
                "base": self.base.as_dict() if self.base is not None else None,
                "base_origins": list(self.base_origins),
                "after": self.after.as_dict() if self.after is not None else None,
            },
            keep=frozenset({"groups", "base", "after"}),
        )

    @classmethod
    def from_dict(cls, data: Any) -> HandMerge | None:
        """Parse a serialised record."""
        if not isinstance(data, Mapping):
            return None
        groups = data.get("groups")
        sides = data.get("sides")
        stored = sides if isinstance(sides, list) else []
        found = [
            (group, MergeSide.from_dict(stored[index]) if index < len(stored) else None)
            for index, value in enumerate(groups if isinstance(groups, list) else ())
            if isinstance(value, list) and (group := _tuple(value))
        ]
        if not found:
            return None
        return cls(
            at=stored_dt(data.get("at")) or dt_util.utcnow(),
            groups=tuple(group for group, _side in found),
            sides=(
                tuple(side for _group, side in found)
                if any(side is not None for _group, side in found)
                else ()
            ),
            base=MergeSide.from_dict(data.get("base")),
            base_origins=_texts(data.get("base_origins")),
            after=MergeSide.from_dict(data.get("after")),
        )


@dataclass(frozen=True, slots=True)
class TimelineEntry:
    """One event as shown in the parcel details."""

    time: datetime
    status: ParcelStatus | None
    kind: MailKind | None
    source: Source
    origin: str | None
    label: str | None
    accepted: bool
    eta: Eta | None
    inferred: bool = False
    # When it happened isn't known, see ParcelEvent.undated, or only its day
    # is, see ParcelEvent.timeless.
    undated: bool = False
    timeless: bool = False


@dataclass(frozen=True, slots=True)
class ParcelState:
    """The current state of a parcel, derived from its origins and events."""

    status: ParcelStatus
    status_time: datetime | None
    delivered_at: datetime | None
    eta: Eta | None
    carrier: str | None
    tracking_number: str | None
    tracking_url: str | None
    amazon_shipment_ids: tuple[str, ...]
    merchant: str | None
    order_numbers: tuple[str, ...]
    items: tuple[str, ...]
    pickup_point: str | None
    pickup_code: str | None
    owners: tuple[str, ...]
    source: Source
    ai: bool
    provisional: bool
    last_event: datetime | None
    timeline: tuple[TimelineEntry, ...]
    # Delivered by inference only: from another parcel of the same merchant,
    # from a return of the parcel's order, from another package of its
    # shipment, or after three weeks without news.
    inferred: bool = False
    # Why the delivery was inferred, see :func:`inference_reason`.
    inferred_reason: InferredReason | None = None
    # The status the news gave before the inferred delivery, while inferred.
    inferred_over: ParcelStatus | None = None
    # Some details were filled in by the local AI and aren't confirmed yet.
    ai_filled: bool = False
    # What the user calls the parcel in the Parcel app; for a box carrying
    # several orders, its orders (see _orders_name()).
    name: str | None = None
    # How many orders a box carries, when it's more than one (#48).
    carried_orders: int = 0
    # Which source gave the expected date: the newest event that did.
    eta_source: Source | None = None
    # Shipment numbers, see Origin.reference, other than the tracking numbers.
    references: tuple[str, ...] = ()
    # Of the references, the numbers only a carrier's own e-mails give as the
    # order, once the shop's own are known (see carrier_order_references).
    order_references: tuple[str, ...] = ()
    # The status, or the delivery, came without a date: its time is only the
    # last known day (see ParcelEvent.undated), or None when no day is known.
    status_undated: bool = False
    # When an undated status was first seen: it had happened by then.
    status_by: datetime | None = None
    delivered_undated: bool = False
    # It came with its day but not its time: the time is only on that day.
    status_timeless: bool = False
    delivered_timeless: bool = False
    # The marketplace seller, see Origin.seller.
    seller: str | None = None
    # The last day to collect the parcel at its pickup point: while it's
    # ready for pickup, or after a missed attempt.
    collect_by: date | None = None
    # The day of the next attempt, after a missed one.
    next_attempt: date | None = None
    # After a missed attempt, the later day the parcel can be collected from
    # at its pickup point, when the carrier said so ("a partir de amanhã").
    available_from: date | None = None
    # Where the parcel was left, once delivered.
    left_at: LeftAt | None = None
    # What the carrier's customs notice says is due, while customs hold it.
    customs: CustomsDue | None = None
    # When the hold began asking for payment: the time of the notice that
    # asked, also when the parcel already had a problem before it.
    customs_asked: datetime | None = None
    # When what the hold asks last changed: the time of the notice that
    # began asking, or that gave another amount, currency or last day to pay.
    customs_changed: datetime | None = None
    # When the hold was settled: the time of the notice that said it was
    # paid, or that nothing was due.
    customs_settled: datetime | None = None
    # The status's time is when an e-mail reported it, not when it happened:
    # the e-mail didn't say.
    status_reported: bool = False
    # A number the user typed that may be the shop's order number: no
    # carrier was given ("Other" is none), its format is no carrier's, and no
    # e-mail has it as a tracking number. ``typed_order``: an e-mail names it
    # as the order's, so it's no longer the tracking number, even once he
    # types the carrier; a number he typed for the order's parcel before
    # adding it again under the order's number stays its tracking number.
    typed_number: str | None = None
    typed_order: bool = False
    # The IDs of the e-mail deliveries that the carrier's tracking took back,
    # and of a shop's news of its order that a tracked package doesn't take:
    # see _held_deliveries() and order_news_held().
    held_deliveries: frozenset[str] = frozenset()
    # Who the parcel is for, a person, when its e-mails or the user say so;
    # else whom to ask about (see recipients.py).
    recipient: str | None = None
    recipient_automatic: bool = False
    recipient_question: str | None = None

    @property
    def people(self) -> tuple[str, ...]:
        """Return the parcel's people: its owners and who it's for.

        Triggers', conditions' and get_deliveries' person options find it;
        notifications go by the owners only. Of a private parcel, only its
        owners: see ``Parcel.people``.
        """
        if self.recipient is None or self.recipient in self.owners:
            return self.owners
        return tuple(sorted((*self.owners, self.recipient)))

    @property
    def carrier_name(self) -> str | None:
        """Return the carrier's display name."""
        if not self.carrier:
            return None
        return CARRIER_NAMES.get(self.carrier, self.carrier)

    @property
    def terminal(self) -> bool:
        """Return True for delivered, returned and cancelled parcels."""
        return self.status in TERMINAL_STATUSES

    @property
    def news_status(self) -> ParcelStatus:
        """Return the status the news gave: an inferred delivery isn't news.

        So inferring a delivery, or undoing one, tells nobody, and a reported
        delivery confirming it is news.
        """
        return self.inferred_over or self.status


@dataclass(slots=True)
class Parcel:
    """A parcel, possibly assembled from several e-mails and sources."""

    id: str
    created: datetime
    updated: datetime
    origins: dict[str, Origin] = field(default_factory=dict)
    events: list[ParcelEvent] = field(default_factory=list)
    private: bool = False
    # A private parcel's owners, fixed when it became private: its owners
    # then, or who marked it when it had none. E-mails from other people's
    # mailboxes join it without making them owners (#33). None while it
    # isn't private, and for one made private before 0.7.1 until news joins
    # it (see dedup.fix_private_owners).
    private_owners: tuple[str, ...] | None = None
    archived: datetime | None = None
    auto_merged: AutoMerge | None = None
    # The parcels the user merged into this one, for Undo (#49).
    hand_merged: HandMerge | None = None
    # The user undid an inferred delivery: don't infer one again.
    delivery_rejected: bool = False
    # A user said the parcel isn't for the home: it stays archived, whatever
    # news comes, until someone brings it back.
    not_mine: bool = False
    # What Home Assistant saw at the door near its delivery: notes only.
    home_events: list[HomeEvent] = field(default_factory=list)
    # The user's answers about who the parcel is for: the person he said it
    # is for, and those he said it isn't (see recipients.py).
    recipient_yes: str | None = None
    recipient_no: tuple[str, ...] = ()
    _state: ParcelState | None = field(default=None, repr=False, compare=False)
    _state_day: date | None = field(default=None, repr=False, compare=False)

    @property
    def state(self) -> ParcelState:
        """Return the derived state, computed on first use after a change.

        And again on a new day, which can change the expected date. During a
        pass, the pass's day (see one_day()).
        """
        today = _pass_day or local_date(dt_util.utcnow())
        if self._state is None or self._state_day != today:
            self._state = derive_state(self, today)
            self._state_day = today
        return self._state

    @property
    def people(self) -> tuple[str, ...]:
        """Return the parcel's people: its owners, and who it's for unless private.

        A private parcel is its owners' alone, as a gift is: who it's for shows
        to them and they answer about it, but that person doesn't see it, and
        triggers, conditions and get_deliveries don't find it for them (#25).
        """
        state = self.state
        return state.owners if self.private else state.people

    def snapshot(self) -> Parcel:
        """Return a copy that keeps the derived state and privacy of now.

        Changes to the parcel then leave the copy as it was. It shares the
        parcel's origins and events, so on a new day it derives its state
        again from them as they are then.
        """
        return replace(self, _state=self.state)

    def touch(self, now: datetime) -> None:
        """Record a change: forget the derived state and set ``updated``."""
        self._state = None
        self.updated = now

    def drop_codes(self) -> int:
        """Forget the delivery codes; return how many there were."""
        codes = [origin for origin in self.origins.values() if origin.pickup_code]
        for origin in codes:
            origin.pickup_code = None
        if codes:
            self._state = None
        return len(codes)

    def as_dict(self) -> dict[str, Any]:
        """Serialise the parcel."""
        return _compact(
            {
                "id": self.id,
                "created": dt_to_str(self.created),
                "updated": dt_to_str(self.updated),
                "origins": [origin.as_dict() for origin in self.origins.values()],
                "events": [event.as_dict() for event in self.events],
                "private": self.private,
                "private_owners": (
                    list(self.private_owners)
                    if self.private and self.private_owners is not None
                    else None
                ),
                "archived": dt_to_str(self.archived),
                "auto_merged": self.auto_merged.as_dict() if self.auto_merged else None,
                "hand_merged": self.hand_merged.as_dict() if self.hand_merged else None,
                "delivery_rejected": self.delivery_rejected,
                "not_mine": self.not_mine,
                "home_events": [event.as_dict() for event in self.home_events],
                "recipient_yes": self.recipient_yes,
                "recipient_no": list(self.recipient_no),
            },
            keep=_KEEP_EMPTY,
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Parcel:
        """Parse a serialised parcel."""
        created = stored_dt(data.get("created")) or dt_util.utcnow()
        origins = [Origin.from_dict(item) for item in data.get("origins", ())]
        return cls(
            id=str(data["id"]),
            created=created,
            updated=stored_dt(data.get("updated")) or created,
            origins={origin.id: origin for origin in origins},
            events=[ParcelEvent.from_dict(item) for item in data.get("events", ())],
            private=bool(data.get("private", False)),
            private_owners=(
                _texts(data["private_owners"])
                if data.get("private") and isinstance(data.get("private_owners"), list)
                else None
            ),
            archived=stored_dt(data.get("archived")),
            auto_merged=AutoMerge.from_dict(data.get("auto_merged")),
            hand_merged=HandMerge.from_dict(data.get("hand_merged")),
            delivery_rejected=bool(data.get("delivery_rejected", False)),
            not_mine=data.get("not_mine") is True,
            home_events=_home_events(data.get("home_events")),
            recipient_yes=_text(data.get("recipient_yes")),
            recipient_no=_texts(data.get("recipient_no")),
        )


def _texts(value: Any) -> tuple[str, ...]:
    """Return stored texts, without anything else or empty ones."""
    if not isinstance(value, list):
        return ()
    return tuple(
        dict.fromkeys(item for item in value if isinstance(item, str) and item)
    )


def _home_events(value: Any) -> list[HomeEvent]:
    """Read a parcel's stored notes, without damaged ones."""
    if not isinstance(value, list):
        return []
    return home_events(
        event for item in value if (event := HomeEvent.from_dict(item)) is not None
    )


def is_carrier_mail(origin: Origin) -> bool:
    """Return True for an origin from an e-mail of a carrier's own domain."""
    return (info := lookup(origin.label)) is not None and info.kind == "carrier"


# Carriers that hand parcels over to each other under the same number.
CARRIER_FAMILIES: Final[dict[str, str]] = {
    "ctt_expresso": "ctt",
    "correos_express": "correos",
    "deutsche_post": "dhl",
    "seur": "dpd",
    "evri": "hermes",
    "colissimo": "la_poste",
    "tnt": "fedex",
    "vinted_go": "inpost",
}


def _family(carrier: str | None) -> str | None:
    if not carrier or carrier == "other":
        return None
    return CARRIER_FAMILIES.get(carrier, carrier)


def carrier_named_numbers(origin: Origin) -> frozenset[str]:
    """Return the numbers a carrier's own e-mail names a parcel by besides
    its tracking number, as tracking numbers compare.

    GLS Portugal's notices give the parcel's number after "N.º de seguimento
    GLS" and, as its "pedido" or "encomenda", the number the shop and GLS
    abroad know it by: one parcel (#37). From an e-mail of the carrier's own
    domain with a tracking number of its own, its orders and reference in
    that carrier's tracking format.
    """
    if (
        not origin.tracking_number
        or not (origin.order_numbers or origin.reference)
        or origin.source not in (Source.PARSER, Source.AI)
        or (carrier := _family(origin.carrier)) is None
        or (info := lookup(origin.label)) is None
        or info.kind != "carrier"
        or _family(info.carrier) != carrier
        or origin.carrier not in CARRIER_PATTERNS
    ):
        return frozenset()
    own = number_key_text(origin.tracking_number)
    return frozenset(
        key
        for value in (*origin.order_numbers, origin.reference)
        if value
        and (key := number_key_text(value)) != own
        and validate_tracking_number(value, origin.carrier)
    )


_BARE_DOMAIN = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", re.IGNORECASE)

# Carriers by their names' keys; a known merchant (Amazon) is never a carrier.
_CARRIER_KEYS: frozenset[str] = frozenset(
    key
    for key in (
        *(
            merchant_key(name)
            for code, name in CARRIER_NAMES.items()
            if code != "other"
        ),
        *(
            merchant_key(info.name)
            for info in KNOWN_SENDERS.values()
            if info.kind == "carrier"
        ),
    )
    if key and key not in _KNOWN_MERCHANT_NAMES
)


def _bare_domain(name: str) -> bool:
    """Return True for a merchant that is only a domain: ``shop.example``."""
    return merchant_display(name) == name and bool(_BARE_DOMAIN.fullmatch(name.strip()))


def carrier_like(name: str | None) -> bool:
    """Return True when a merchant name is a carrier's: "CTT Expresso"."""
    key = merchant_key(name)
    if not key or key in _KNOWN_MERCHANT_NAMES:
        return False
    return key in _CARRIER_KEYS or bool(brand_carriers(name))


def is_carrier_name(text: str | None) -> bool:
    """Return True when a text is only a carrier's name: "Correos Express".

    Unlike :func:`carrier_like`, an item named after a carrier isn't:
    ``UPS battery backup`` names a UPS but isn't the carrier.
    """
    if not text:
        return False
    return merchant_key(text) in _CARRIER_KEYS or _named(
        _merchant_tokens(text), _CARRIER_KEYS
    )


def _own_mail(origin: Origin) -> bool:
    """Return True when an e-mail's merchant is its sender's own name.

    ``Lumenhaus`` from ``lumenhaus.example`` is; a name from a relay or a
    status service's domain isn't.
    """
    key = merchant_key(origin.merchant)
    first = re.sub(
        r"[^0-9a-z]", "", organizational_domain(origin.label).partition(".")[0]
    )
    if not key or not first:
        return False
    short, long = sorted((key, first), key=len)
    return short == long or (len(short) >= 4 and short in long)


def _best_carrier(ranked: list[Origin], number: str | None) -> str | None:
    """Return a parcel's carrier from its origins, best first.

    The carrier's own e-mails name it best, then the other e-mails about the
    tracking number, then the number's format. A merchant's e-mail without
    the number only counts when nothing else names a carrier.
    """
    if number:
        about = [o for o in ranked if o.tracking_number == number and o.carrier]
        if found := (
            next((o.carrier for o in about if is_carrier_mail(o)), None)
            or next((o.carrier for o in about), None)
            or detect_carrier(number)
        ):
            return found
    named = [o for o in ranked if o.carrier]
    return next((o.carrier for o in named if is_carrier_mail(o)), None) or next(
        (o.carrier for o in named), None
    )


def plain_number(number: str | None) -> str:
    """Return a number's letters and digits, as order keys compare them."""
    return re.sub(r"[^0-9A-Z]", "", (number or "").upper())


def order_shape(number: str) -> str:
    """Return how an order number is written: "A" for each letter and "9"
    for each digit of its letters and digits ("#AB-1234" is "AA9999")."""
    return re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", plain_number(number)))


def unique_orders(numbers: Iterable[str]) -> list[str]:
    """Return order numbers once each: "#5501" and "5501" are one order, which
    shows as the shop writes it, with its "#".
    """
    kept: list[str] = []
    for number in numbers:
        plain = plain_number(number)
        at = next((i for i, n in enumerate(kept) if plain_number(n) == plain), None)
        if at is None:
            kept.append(number)
        elif number.startswith("#") and not kept[at].startswith("#"):
            kept[at] = number
    return kept


def carrier_order_references(
    origins: Iterable[Origin], orders: Sequence[str]
) -> list[str]:
    """Return those of a parcel's ``orders`` that only a carrier's own e-mails
    give, once the shop's own order numbers are known: the shop's reference
    for the carrier, as GLS's "pedido", not an order (#54). Not one written
    like the shop's order numbers, the same letters and digits in the same
    places: that's another order. Without the shop's own, the carrier's
    stays the order.
    """
    given = {plain_number(order) for order in orders}
    own = {
        plain
        for origin in origins
        if not is_carrier_mail(origin)
        for order in origin.order_numbers
        if (plain := plain_number(order)) in given
    }
    if not own:
        return []
    shapes = {order_shape(order) for order in own}
    return [
        order
        for order in orders
        if plain_number(order) not in own and order_shape(order) not in shapes
    ]


def _may_be_order_number(
    number: str, carrier: str | None, ranked: list[Origin]
) -> bool:
    """Return whether a number typed with ``carrier`` may be an order number.

    Only 17TRACK, which Parcels gives the numbers to, may have it.
    """
    plain = plain_number(number)
    return (
        carrier in (None, "other")
        and not detect_carrier(number)
        and not any(
            o.source is not Source.SEVENTEENTRACK
            and plain_number(o.tracking_number) == plain
            for o in ranked
        )
    )


def _carrier_for_order(carrier: Origin | None, number: Origin | None) -> bool:
    """Return whether the user typed the carrier while the number was the order's.

    ``carrier`` and ``number`` are the manual origins that set them. The
    carrier is then the order's, so the number stays the order's until
    it's typed again.
    """
    if carrier is None or number is None:
        return False
    mark = carrier.typed_at.get(TYPED_ORDER_MARK)
    return (
        mark is not None
        and mark == carrier.typed_at.get("carrier")
        and mark > number.typed_at.get("tracking_number", number.time)
    )


def _carrier_typed_with(carrier: Origin | None, number: Origin | None) -> bool:
    """Return whether the carrier the user typed may be the typed number's.

    A carrier he typed for the order's parcel before adding the parcel
    again under the order's number is the parcel's, not that number's.
    """
    if (
        carrier is None
        or number is None
        or carrier is number
        or not number.added_by_hand
        or plain_number(carrier.tracking_number) == plain_number(number.tracking_number)
    ):
        return True
    return carrier.typed_at.get("carrier", carrier.time) >= number.time


def _number_typed_before(
    older: list[Origin], typed: str, ordered: set[str]
) -> tuple[bool, str | None]:
    """Return a tracking number the user typed before adding the parcel again.

    Adding a parcel under its order's number, he may add the order's parcel,
    which has the number he typed for it before. ``older`` are the manual
    origins older than the one added, newest first; ``ordered`` the plain
    numbers of the parcel's orders. A number cleared since doesn't count.
    """
    for origin in older:
        if origin.tracking_number is None:
            continue
        if not origin.tracking_number:
            break
        plain = plain_number(origin.tracking_number)
        if plain != plain_number(typed) and plain not in ordered:
            return True, origin.tracking_number
    return False, None


type _EventKey = tuple[datetime, int, str]


def _event_sort_key(event: ParcelEvent) -> _EventKey:
    rank = STATUS_RANK.get(event.status, -1) if event.status else -1
    return (event.time, rank, event.id)


# Where an e-mail without news, or an edit, falls among the events of its
# time: after them.
_AFTER_EVENTS = 99


def day_known(event: ParcelEvent) -> bool:
    """Return whether an event's day is known.

    An undated event's is when its source gave the day, or when the times
    it's placed between share a day.
    """
    if not event.undated or event.timeless:
        return True
    return (
        not event.dayless
        and event.by is not None
        and local_date(event.by) == local_date(event.time)
    )


def _accepts(
    current: ParcelStatus | None, event: ParcelEvent
) -> tuple[bool, ParcelStatus | None]:
    """Return whether an event's status applies, and the resulting status."""
    new = event.status
    if new is None:
        return False, current
    if current is None or event.force or new in ALLOWED_TRANSITIONS[current]:
        return True, new
    if new is current:
        return True, current
    return False, current


# The steps back that only news surely newer than the status takes: a parcel
# out for delivery or at a pickup point can go back to transit, out again or
# to a new attempt. Only the carrier's news takes them (see ``_may_step_back``).
_NEWS_ONLY_STEPS = frozenset(
    {
        (ParcelStatus.OUT_FOR_DELIVERY, ParcelStatus.IN_TRANSIT),
        (ParcelStatus.READY_FOR_PICKUP, ParcelStatus.IN_TRANSIT),
        (ParcelStatus.READY_FOR_PICKUP, ParcelStatus.OUT_FOR_DELIVERY),
        (ParcelStatus.READY_FOR_PICKUP, ParcelStatus.ATTEMPTED),
    }
)


def _carrier_news(
    parcel: Parcel,
    event: ParcelEvent,
    carrier: str | None,
    shop_carrier: bool = False,
) -> bool:
    """Return True for news from the parcel's carrier.

    17TRACK and the Parcel app follow the carrier. An e-mail is the carrier's
    when it comes from the carrier's own domain, from a shop that sends its
    carriers' notices from its own (Leroy Merlin), or from a shop or platform
    whose own service delivers the parcel (Amazon, Vinted Go). Other shops
    pass on the carrier's news when they get round to it, in e-mails timed
    when they were sent. See :func:`_carrier_origin` for ``shop_carrier``.
    """
    if event.source in (Source.SEVENTEENTRACK, Source.PARCELAPP):
        return True
    origin = parcel.origins.get(event.origin) if event.origin else None
    if event.source not in _MAIL_SOURCES or origin is None:
        return False
    return _carrier_mail(origin, carrier, shop_carrier)


def _carrier_origin(origin: Origin, carrier: str | None, shop_carrier: bool) -> bool:
    """Return True for an origin with the carrier's news: see _carrier_news.

    With ``shop_carrier``, while no carrier is known and no carrier has sent
    news, a shop or platform with its own delivery service counts as the
    carrier: Amazon's e-mails in Europe don't name Amazon Logistics.
    """
    if origin.source in (Source.SEVENTEENTRACK, Source.PARCELAPP):
        return True
    return origin.source in _MAIL_SOURCES and _carrier_mail(
        origin, carrier, shop_carrier
    )


def _carrier_mail(origin: Origin, carrier: str | None, shop_carrier: bool) -> bool:
    if is_carrier_mail(origin) or relays_carrier_mail(origin.label):
        return True
    info = lookup(origin.label)
    return (
        info is not None
        and info.carrier is not None
        and (shop_carrier or info.carrier == carrier)
    )


def _may_step_back(
    parcel: Parcel,
    event: ParcelEvent,
    current: ParcelStatus | None,
    carrier: str | None,
    shop_carrier: bool = False,
) -> bool:
    """Return whether an event may take one of the news-only steps back.

    The carrier's news may. So may a delay notice from anyone, for a parcel
    out for delivery: it comes with the parcel's new date.
    """
    return _carrier_news(parcel, event, carrier, shop_carrier) or (
        event.kind is MailKind.DELAYED and current is ParcelStatus.OUT_FOR_DELIVERY
    )


def _after_status(
    event: ParcelEvent,
    status_time: datetime | None,
    status_undated: bool,
    status_by: datetime | None,
    status_origin: str | None,
) -> bool:
    """Return whether an event surely happened after the current status began.

    A dated one did: events fold in time order. A guessed time did when the
    same source listed the event after the status, or when it falls on a later
    day than the last the status can have begun on.
    """
    if not event.undated:
        return True
    if event.origin is not None and event.origin == status_origin:
        if status_undated:
            return True
        if event.by is not None and status_time is not None and event.by > status_time:
            return True
    latest = status_by if status_undated and status_by is not None else status_time
    return (
        latest is not None
        and day_known(event)
        and local_date(event.time) > local_date(latest)
    )


def shown_items(parcel: Parcel) -> list[str]:
    """Return the parcel's items as shown: an item that its e-mails name in
    other words, as a shop's shorter title or the local AI's ("Vela azul"
    for "Vela Exemplo - Azul"), shows once, by its longest title. Titles
    that one e-mail lists together stay apart.
    """
    items = list(parcel.state.items)
    if len(items) < 2:
        return items
    keys = [item_key(item) for item in items]
    lists = [
        [key for key in map(item_key, origin.items) if key]
        for origin in parcel.origins.values()
        if len(origin.items) > 1
    ]

    def together(first: str, second: str) -> bool:
        return any(
            any(same_key(first, key) for key in listed)
            and any(same_key(second, key) for key in listed)
            for listed in lists
        )

    kept: list[int] = []
    for index, key in enumerate(keys):
        for at, other in enumerate(kept):
            if loose_same_key(key, keys[other]) and not together(key, keys[other]):
                if len(key) > len(keys[other]):
                    kept[at] = index
                break
        else:
            kept.append(index)
    return [items[index] for index in kept]


# The trackers that follow a parcel by its tracking number.
_TRACKER_SOURCES = frozenset({Source.SEVENTEENTRACK, Source.PARCELAPP})
# How long after an e-mail a tracker's earlier stage must be timed to take
# back the delivery it told: a carrier's clock or zone may be a little off.
_CONTRADICTION_MARGIN = timedelta(minutes=30)


# How far apart a tracker's time of a delivery and the time the carrier's own
# e-mail states for it may be, for the e-mail's to win: 17TRACK dates some
# carriers' deliveries in the wrong zone, an hour early (#53).
_MAIL_TIME_WINS = timedelta(hours=2)


def _mail_delivery_time(
    parcel: Parcel,
    tracked: datetime,
    carrier: str | None,
    shop_carrier: bool,
    held: frozenset[str],
) -> datetime | None:
    """Return when the carrier's own e-mail says a delivery came that a
    tracker timed ``tracked``, or None.

    That is the time its text states, read from it, not when the e-mail
    came, when it's at most _MAIL_TIME_WINS from the tracker's: an e-mail
    stating none never moves it. Deliveries ``held`` back by the carrier's
    tracking don't count.
    """
    for event in sorted(parcel.events, key=_event_sort_key):
        if (
            event.status is not ParcelStatus.DELIVERED
            or event.source not in _MAIL_SOURCES
            or event.inferred
            or event.undated
            or event.id in held
            or event.origin is None
            or (origin := parcel.origins.get(event.origin)) is None
            or not _carrier_mail(origin, carrier, shop_carrier)
        ):
            continue
        # Its time is the one its text states, never after it was sent.
        if event.time < origin.time and abs(event.time - tracked) <= _MAIL_TIME_WINS:
            return event.time
    return None


def _held_deliveries(parcel: Parcel) -> frozenset[str]:
    """Return the IDs of the e-mail deliveries the carrier's tracking took back.

    An e-mail may tell a delivery that hasn't happened, such as a hand-over to
    a partner worded as one. When a tracker following the e-mail's own number
    later had the parcel at an earlier stage, timed well after the e-mail was
    sent and before the tracker told a delivery itself, the e-mail's delivery
    doesn't count. A scan timed before the e-mail is only late news. A reading
    the user accepted in Needs review stands, as does a delivery he marked.
    """
    mail = [
        event
        for event in parcel.events
        if event.status is ParcelStatus.DELIVERED
        and event.source in _MAIL_SOURCES
        and not event.inferred
        and not event.force
        and event.origin is not None
    ]
    if not mail:
        return frozenset()
    scans: dict[str, list[tuple[datetime, ParcelStatus]]] = {}
    for event in parcel.events:
        if (
            event.source not in _TRACKER_SOURCES
            or event.status is None
            or event.inferred
            or event.undated
            or event.origin is None
            or (origin := parcel.origins.get(event.origin)) is None
            or not origin.tracking_number
        ):
            continue
        number = number_key_text(origin.tracking_number)
        scans.setdefault(number, []).append((event.time, event.status))
    # For each number, the last time the tracker had the parcel on its way,
    # up to its own delivery: what follows that is a return or an aside.
    on_way: dict[str, datetime] = {}
    rank = STATUS_RANK[ParcelStatus.DELIVERED]
    for number, times in scans.items():
        delivered = min(
            (at for at, status in times if status is ParcelStatus.DELIVERED),
            default=None,
        )
        if last := max(
            (
                at
                for at, status in times
                if STATUS_RANK[status] < rank and (delivered is None or at < delivered)
            ),
            default=None,
        ):
            on_way[number] = last
    if not on_way:
        return frozenset()
    held: set[str] = set()
    for event in mail:
        origin = parcel.origins.get(event.origin) if event.origin else None
        if origin is None or origin.confirmed or not origin.tracking_number:
            continue
        last = on_way.get(number_key_text(origin.tracking_number))
        if last is not None and last > origin.time + _CONTRADICTION_MARGIN:
            held.add(event.id)
    return frozenset(held)


def order_news(origin: Origin) -> bool:
    """Return whether an origin is a shop's e-mail that names only its order.

    No tracking number, shipment or reference tells which of the order's
    packages it's about. A reading the user accepted names its package.
    """
    return (
        origin.message is not None
        and origin.source in _MAIL_SOURCES
        and not origin.confirmed
        and bool(origin.order_numbers)
        and not origin.tracking_number
        and not origin.amazon_shipment_id
        and not origin.reference
    )


def order_news_held(parcel: Parcel) -> frozenset[str]:
    """Return the IDs of a shop's news that its order came, or went back,
    on a package with a tracking number (#39).

    Such news, naming no package (see :func:`order_news`), never changes a
    tracked package's status: its carrier tells, and a shop may send it
    while the order's other packages are still on their way. It stays on
    the package, changing nothing. An order number that is the package's
    tracking number names it, and so does news that closed the order's only
    package when it was read, while it holds (``Origin.order_came``, #56).
    """
    numbers = {
        plain_number(origin.tracking_number)
        for origin in parcel.origins.values()
        if origin.tracking_number
    }
    return frozenset(
        event.id
        for event in parcel.events
        if event.status in (ParcelStatus.DELIVERED, ParcelStatus.RETURNED)
        and not event.inferred
        and not event.force
        and event.origin is not None
        and (origin := parcel.origins.get(event.origin)) is not None
        and order_news(origin)
        and not origin.order_came
        and numbers.isdisjoint(plain_number(order) for order in origin.order_numbers)
    )


def _carried_orders(origins: Sequence[Origin]) -> list[list[Origin]]:
    """Return the orders whose Amazon shipments a package carries (#38): each
    order's origins naming a shipment, first joined first."""
    orders: dict[str, list[Origin]] = {}
    for origin in origins:
        if not origin.amazon_shipment_id:
            continue
        for order in origin.order_numbers:
            orders.setdefault(plain_number(order), []).append(origin)
    return list(orders.values())


def _description(group: Sequence[Origin], merchant: str | None) -> str | None:
    """Return what the Parcel app calls an order's shipment, unless it only
    names the shop or a carrier ("Encomenda da Amazon")."""
    name = next((o.name for o in reversed(group) if o.name), None)
    if name is None:
        return None
    core = " ".join(
        token for token in _name_tokens(name) if token not in _GENERIC_TITLE_WORDS
    )
    if not core or is_carrier_name(core) or is_merchant_name(core, [merchant]):
        return None
    return name


ORDERS_SEP = "; "
_ORDERS_SHOWN = 2
_CUT_MARK = "\u2026"
_CUT_TRAILING = ",;:·-\u2013\u2014 "
# Words a shortened description doesn't end on ("Escova de…"), in the 7 languages.
_CUT_STOP_WORDS = frozenset(
    [
        "a",
        "and",
        "com",
        "con",
        "da",
        "das",
        "de",
        "del",
        "der",
        "des",
        "di",
        "die",
        "do",
        "dos",
        "du",
        "e",
        "een",
        "el",
        "em",
        "en",
        "et",
        "für",
        "het",
        "il",
        "la",
        "las",
        "le",
        "les",
        "lo",
        "los",
        "met",
        "mit",
        "o",
        "of",
        "para",
        "per",
        "por",
        "pour",
        "sem",
        "sin",
        "the",
        "und",
        "van",
        "von",
        "voor",
        "with",
        "y",
    ]
)


def _whole_words(label: str, room: int, least: int) -> str | None:
    """Return ``label`` in at most ``room`` characters, cut after a whole
    word and marked "…", keeping at least ``least`` words; None if it can't."""
    label = " ".join(label.split())
    if len(label) <= room:
        return label
    words = label.split(" ")
    for count in range(len(words) - 1, 0, -1):
        kept = words[:count]
        while (
            len(kept) > 1
            and kept[-1].strip(_CUT_TRAILING).casefold() in _CUT_STOP_WORDS
        ):
            kept.pop()
        cut = " ".join(kept).rstrip(_CUT_TRAILING) + _CUT_MARK
        if len(kept) >= min(least, len(words)) and len(cut) <= room:
            return cut
    return None


def _fit_labels(labels: Sequence[str], room: int, least: int) -> list[str] | None:
    """Return the labels, shortest first given an equal share of ``room``
    and the rest left to the others, joined by ORDERS_SEP; None if one can't
    keep ``least`` words."""
    room -= len(ORDERS_SEP) * (len(labels) - 1)
    fitted: list[str] = list(labels)
    order = sorted(range(len(labels)), key=lambda index: len(labels[index]))
    for done, index in enumerate(order):
        share = room // (len(order) - done)
        if (cut := _whole_words(labels[index], share, least)) is None:
            return None
        fitted[index] = cut
        room -= len(cut)
    return fitted


def _orders_name(
    carried: Sequence[Sequence[Origin]],
    merchant: str | None,
    limit: int | None = None,
) -> str:
    """Return a box's name by the orders it carries: "7 orders: Cabo USB-C
    2 m; Capa; +5" (#48). An order is named by the Parcel app's description
    of it, unless that only names the shop, else the first item its e-mails
    list. Orders are separated by semicolons, as items have commas.

    Within a ``limit``, the name is built to fit: descriptions cut after a
    whole word, or fewer of them, and the "+N" of the others always there.
    """
    labels: list[str] = []
    for group in carried:
        if label := _description(group, merchant) or next(
            (item for o in group for item in o.items), None
        ):
            labels.append(" ".join(label.split()))
    head = f"{len(carried)} orders"
    if limit is None:
        shown = labels[:_ORDERS_SHOWN]
        rest = len(carried) - len(shown)
        tail = f"{ORDERS_SEP}+{rest}" if shown and rest else ""
        return f"{head}: " + ORDERS_SEP.join(shown) + tail if shown else head
    for least in (2, 1):
        for shown in range(min(_ORDERS_SHOWN, len(labels)), 0, -1):
            rest = len(carried) - shown
            tail = f"{ORDERS_SEP}+{rest}" if rest else ""
            room = limit - len(head) - len(": ") - len(tail)
            # The first orders whose descriptions fit, first joined first.
            for chosen in combinations(labels, shown):
                if names := _fit_labels(chosen, room, least):
                    return f"{head}: " + ORDERS_SEP.join(names) + tail
    return head


def orders_name(parcel: Parcel, limit: int | None = None) -> str | None:
    """Return the name of a box carrying several orders, built to fit
    ``limit`` characters (see :func:`_orders_name`); None for one order."""
    origins = sorted(parcel.origins.values(), key=lambda o: (o.time, o.id))
    carried = _carried_orders(origins)
    if len(carried) < 2 or (
        limit is not None and limit < len(f"{len(carried)} orders")
    ):
        return None
    return _orders_name(carried, parcel.state.merchant, limit)


def order_label(parcel: Parcel) -> str | None:
    """Return what a package's name calls an order that may ride in it (#46),
    as :func:`_orders_name` names the orders a box carries: the Parcel app's
    description of it, unless that only names the shop, else the first item
    its e-mails list. None when neither is known."""
    origins = sorted(parcel.origins.values(), key=lambda o: (o.time, o.id))
    label = _description(origins, parcel.state.merchant) or next(
        (item for o in origins for item in o.items), None
    )
    if label is None:
        return None
    return " ".join(label.split()) or None


def derive_state(parcel: Parcel, today: date | None = None) -> ParcelState:
    """Compute the current state of a parcel from its origins and events.

    ``today``, by default the current date, decides whether the carrier's
    expected date has passed.
    """
    origins = sorted(parcel.origins.values(), key=lambda o: (o.time, o.id))
    recipient = resolve_recipient(
        (o.recipient for o in origins), parcel.recipient_yes, parcel.recipient_no
    )
    manual = [o for o in reversed(origins) if o.source is Source.MANUAL]
    ranked = sorted(
        (o for o in origins if o.source is not Source.MANUAL),
        key=lambda o: (SOURCE_PRIORITY[o.source], -o.time.timestamp(), o.id),
    )

    def manual_origin(attr: str) -> Origin | None:
        return next((o for o in manual if getattr(o, attr) is not None), None)

    def manual_value(attr: str) -> tuple[bool, str | None]:
        if (origin := manual_origin(attr)) is None:
            return False, None
        return True, getattr(origin, attr) or None

    # Tracking number and carrier: a manual edit wins, then the best source,
    # latest first (an international number changes carrier at the border).
    # A number typed as the shop's order number isn't the tracking number,
    # nor is the guess 17TRACK made from it.
    number_set, number = manual_value("tracking_number")
    carrier_set, carrier = manual_value("carrier")
    ordered = {plain_number(order) for o in origins for order in o.order_numbers}
    own_carrier = _carrier_typed_with(
        manual_origin("carrier"), manual_origin("tracking_number")
    )
    typed_number = (
        number
        if number_set
        and number
        and (
            _may_be_order_number(number, carrier if own_carrier else None, ranked)
            or (
                plain_number(number) in ordered
                and _may_be_order_number(number, None, ranked)
                and _carrier_for_order(
                    manual_origin("carrier"), manual_origin("tracking_number")
                )
            )
        )
        else None
    )
    typed_order = typed_number is not None and plain_number(typed_number) in ordered
    numbered = ranked
    if typed_order:
        number_set = False
        numbered = [
            o
            for o in ranked
            if plain_number(o.tracking_number) != plain_number(typed_number)
        ]
        if (added := manual_origin("tracking_number")) and added.added_by_hand:
            number_set, number = _number_typed_before(
                manual[manual.index(added) + 1 :], typed_number or "", ordered
            )
    # A number a carrier's own e-mail names the parcel by besides its tracking
    # number shows as an order: the carrier's tracking number shows (#37).
    named = {plain_number(key) for o in origins for key in carrier_named_numbers(o)}
    if not number_set:
        number = next(
            (
                o.tracking_number
                for o in numbered
                if o.tracking_number and plain_number(o.tracking_number) not in named
            ),
            None,
        ) or next((o.tracking_number for o in numbered if o.tracking_number), None)
    if not carrier_set or (typed_order and carrier == "other"):
        carrier = _best_carrier(numbered, number) or carrier

    # The shop's own e-mails name it best; a bare domain only counts when no
    # e-mail gives a name, and a carrier is never the seller.
    merchant_set, merchant = manual_value("merchant")
    if not merchant_set:
        merchant = merchant_display(
            next(
                (
                    o.merchant
                    for o in sorted(
                        (o for o in origins if o.merchant),
                        key=lambda o: (
                            _bare_domain(o.merchant or ""),
                            not _own_mail(o),
                            is_carrier_mail(o),
                            SOURCE_PRIORITY[o.source],
                            o.time,
                            o.id,
                        ),
                    )
                    if not carrier_like(o.merchant)
                ),
                None,
            )
        )

    # A shipment's e-mails list what the package holds; an order's e-mails
    # list the order's items, which may come in several packages. What a parser
    # or the user found replaces what the AI read. Among the AI's readings, a
    # carrier's e-mail counts only when no other origin has items: the model
    # takes its shipper's name for one ("Envios Exemplo").
    with_items = [o for o in origins if o.items]
    listed = (
        [o for o in with_items if o.source is not Source.AI]
        or [o for o in with_items if not is_carrier_mail(o)]
        or with_items
    )
    shipped = [o for o in listed if o.tracking_number or o.amazon_shipment_id]
    items = unique_items(item for o in shipped or listed for item in o.items)
    tracking_keys = {
        plain_number(value)
        for value in (number, *(o.tracking_number for o in numbered))
        if value and (value == number or plain_number(value) not in named)
    }
    order_numbers = unique_orders(
        order
        for o in origins
        for order in o.order_numbers
        if plain_number(order) not in tracking_keys
    )
    order_references = carrier_order_references(origins, order_numbers)
    if order_references:
        order_numbers = [n for n in order_numbers if n not in order_references]
    shipment_ids: set[str] = set()
    references: list[str] = []
    # A shop's shipment number that's the tracking number too shows once.
    numbers = {n.upper() for n in (number, *(o.tracking_number for o in origins)) if n}
    owners: set[str] = set()
    for origin in origins:
        if origin.amazon_shipment_id:
            shipment_ids.add(origin.amazon_shipment_id)
        for reference in (origin_paack_stem(origin), origin.reference):
            if (
                reference
                and reference not in references
                and reference.upper() not in numbers
            ):
                references.append(reference)
        owners.update(origin.owners)
    shown = {plain_number(reference) for reference in references}
    references += [n for n in order_references if plain_number(n) not in shown]

    url: str | None = None
    if number:
        url = next(
            (
                o.tracking_url
                for o in ranked
                if o.tracking_number == number and _is_https(o.tracking_url)
            ),
            None,
        ) or tracking_url(carrier, number)
    else:
        url = next((o.tracking_url for o in ranked if _is_https(o.tracking_url)), None)

    # Status: fold the events in time order through the allowed transitions.
    status: ParcelStatus | None = None
    status_time: datetime | None = None
    # When an undated status had happened by.
    status_by: datetime | None = None
    # The source whose news set the status.
    status_origin: str | None = None
    status_undated = False
    status_timeless = False
    status_inferred = False
    inferred_by: InferredReason | None = None
    inferred_over: ParcelStatus | None = None
    delivered_at: datetime | None = None
    # The news that gave the delivery its time.
    delivered_event: ParcelEvent | None = None
    delivered_found = False
    delivered_undated = False
    delivered_timeless = False
    eta: Eta | None = None
    eta_source: Source | None = None
    # Whether the expected date is the carrier's or the user's, which a shop's
    # doesn't replace, and whether it came while the parcel was at a pickup
    # point: then it's the days to collect it, not when it's expected.
    eta_strong = False
    eta_pickup = False
    # Whether it's a shop's "out for delivery" standing in for the carrier's,
    # which a newer one replaces.
    eta_relayed = False
    # A shop's newer estimate the carrier's or the user's date held back, for
    # once that date has passed, and its source.
    held: tuple[Eta, Source] | None = None
    status_reported = False
    collect_by: date | None = None
    next_attempt: date | None = None
    available_from: date | None = None
    left_at: LeftAt | None = None
    customs: CustomsDue | None = None
    customs_asked: datetime | None = None
    customs_changed: datetime | None = None
    customs_settled: datetime | None = None
    # While no carrier is known and none has sent news, a shop or platform
    # with its own delivery service is the carrier.
    shop_carrier = carrier is None and not any(
        _carrier_news(parcel, event, None) for event in parcel.events
    )
    # The sources with news that couldn't take the step back it gave: their
    # pickup details aren't the parcel's either.
    refused: set[str] = set()
    # Whether the parcel is at a pickup point. When it got to each point it
    # went to, and whether it came back to the one it had left without going
    # out; when it left each, with the date to collect it by there and its
    # days to collect it; and whether it went out for delivery or to an
    # attempt since it last left one.
    at_pickup = False
    visits: list[tuple[_EventKey, bool]] = []
    leaves: list[
        tuple[_EventKey, date | None, tuple[Eta, Source | None, bool] | None]
    ] = []
    went_out = False
    # The days to collect it that came back with it, while they show.
    restored: Eta | None = None
    timeline: list[TimelineEntry] = []
    taken_back = _held_deliveries(parcel)
    if number:
        taken_back |= order_news_held(parcel)
    for event in sorted(parcel.events, key=_event_sort_key):
        key = _event_sort_key(event)
        accepted, new_status = _accepts(status, event)
        if event.id in taken_back:
            accepted, new_status = False, status
        refusal = (
            accepted
            and (status, new_status) in _NEWS_ONLY_STEPS
            and not (
                _may_step_back(parcel, event, status, carrier, shop_carrier)
                and _after_status(
                    event, status_time, status_undated, status_by, status_origin
                )
            )
        )
        if refusal:
            accepted, new_status = False, status
            source_origin = parcel.origins.get(event.origin) if event.origin else None
            if source_origin is not None and source_origin.source is not Source.MANUAL:
                refused.add(source_origin.id)
        leaving = to_pickup = back = False
        if accepted and new_status is not status:
            if event.inferred:
                inferred_over = status or ParcelStatus.ORDERED
            if new_status is ParcelStatus.READY_FOR_PICKUP:
                to_pickup = True
                if not at_pickup:
                    back = bool(leaves) and not went_out
                    visits.append((key, back))
                    at_pickup = True
            elif new_status in _LEAVING_PICKUP and at_pickup:
                # A failed attempt or a problem there doesn't take it away.
                days = (eta, eta_source, eta_strong) if eta and eta_pickup else None
                leaves.append((key, collect_by, days))
                at_pickup, leaving = False, True
                went_out = new_status is ParcelStatus.OUT_FOR_DELIVERY
            elif new_status in _GOING_OUT:
                went_out = True
            status = new_status
            status_time = None if event.dayless else event.time
            status_undated = event.undated
            status_timeless = event.undated and event.timeless
            status_by = event.by if event.undated else None
            status_origin = event.origin
            status_reported = _reported(parcel, event)
            # Each status has its own details: a new attempt, pickup,
            # delivery or customs hold starts afresh.
            if new_status not in _COLLECT_STATUSES:
                collect_by = None
            customs = customs_asked = customs_changed = customs_settled = None
            next_attempt = (
                event.next_attempt if new_status is ParcelStatus.ATTEMPTED else None
            )
            available_from = (
                event.available_from if new_status is ParcelStatus.ATTEMPTED else None
            )
            left_at = None
            status_inferred = event.inferred
            inferred_by = (
                inference_reason(event.kind, event.label) if event.inferred else None
            )
            if new_status is ParcelStatus.DELIVERED and not delivered_found:
                delivered_found = True
                delivered_at = status_time
                delivered_event = event
                delivered_undated = event.undated
                delivered_timeless = status_timeless
        elif accepted and not event.inferred:
            # A real e-mail confirming an inferred status makes it a fact.
            if status_inferred:
                # With its own time: the inferred one was only a guess.
                status_time = None if event.dayless else event.time
                status_undated = event.undated
                status_timeless = event.undated and event.timeless
                status_by = event.by if event.undated else None
                status_origin = event.origin
                status_reported = _reported(parcel, event)
                delivered_at = status_time
                delivered_event = event
                delivered_undated = event.undated
                delivered_timeless = status_timeless
            status_inferred = False
            if (
                status_undated
                and not event.undated
                and status_by is not None
                and local_date(event.time) <= local_date(status_by)
            ):
                # A dated report of an undated status, from no later than the
                # day it had happened by: the best time known.
                replaced = status_time
                status_time, status_undated = event.time, False
                status_timeless = False
                status_reported = _reported(parcel, event)
                if (
                    status is ParcelStatus.DELIVERED
                    and delivered_undated
                    and delivered_at == replaced
                ):
                    delivered_at, delivered_undated = event.time, False
                    delivered_event = event
                    delivered_timeless = False
        if accepted:
            collect_by, next_attempt, left_at = _details(
                status, event, collect_by, next_attempt, left_at
            )
            if status is ParcelStatus.ATTEMPTED and event.available_from is not None:
                available_from = event.available_from
            if status is ParcelStatus.EXCEPTION and event.kind is MailKind.CUSTOMS:
                asked = customs is not None and customs.payment
                was_settled = customs is not None and customs.settled
                before = customs
                customs = merge_customs(customs, event.customs or CustomsDue())
                when = None if event.dayless else event.time
                if customs.payment and not asked:
                    customs_asked = customs_changed = when
                elif (
                    customs.payment
                    and before is not None
                    and (customs.amount, customs.currency, customs.pay_by)
                    != (before.amount, before.currency, before.pay_by)
                ):
                    customs_changed = when
                if not customs.settled:
                    customs_settled = None
                elif not was_settled:
                    customs_settled = when
        # The expected date. The user's is exact and the carrier's replaces
        # any; a shop's fills in only for none, or for one that has passed,
        # by now (see below). News that couldn't take its step back doesn't
        # date the parcel.
        if event.clears_eta:
            eta, eta_source, eta_strong, eta_pickup = None, None, False, False
            eta_relayed, held = False, None
        elif not refusal:
            if leaving and event.eta is None and eta_pickup:
                # The days to collect it at the point it left.
                eta, eta_source, eta_strong, eta_pickup = None, None, False, False
                eta_relayed = False
            if (
                event.kind is MailKind.DELAYED
                and event.eta is None
                and eta is not None
                and (eta.window_start is not None or eta.window_end is not None)
            ):
                # A delay without a new date puts off the time window.
                eta = Eta(start=eta.start, end=eta.end)
            event_eta = event.eta
            if (
                event_eta is None
                and accepted
                and event.status is ParcelStatus.OUT_FOR_DELIVERY
                and day_known(event)
            ):
                # Out for delivery means today, even when the e-mail gives no
                # date.
                sent_on = local_date(event.time)
                event_eta = Eta(start=sent_on, end=sent_on)
            if event_eta is not None:
                strong = (
                    _carrier_news(parcel, event, carrier, shop_carrier)
                    or to_pickup
                    or (event.kind is MailKind.DELAYED and not at_pickup)
                )
                apply = relayed = False
                if event.source is Source.MANUAL:
                    apply = strong = True
                elif eta is not None and _same_day(eta, event_eta):
                    # The day expected again, without a window: a window stays,
                    # and without one, the newest news gave the day.
                    eta_strong = eta_strong or strong
                    held = None
                    if eta.window_start is None and eta.window_end is None:
                        eta_source = event.source
                        eta_relayed = eta_relayed and not strong
                elif strong:
                    apply = True
                elif accepted and event.status is ParcelStatus.OUT_FOR_DELIVERY:
                    # A shop's "out for delivery" picks its day from the
                    # carrier's days, and keeps the carrier's window.
                    day = local_date(event.time)
                    if (
                        eta is not None
                        and eta_strong
                        and not eta_relayed
                        and day_known(event)
                        and eta.start <= day <= eta.end
                    ):
                        eta = Eta(
                            start=day,
                            end=day,
                            window_start=eta.window_start,
                            window_end=eta.window_end,
                        )
                        held = None
                    else:
                        apply = strong = relayed = True
                elif not at_pickup and (
                    eta is None or not eta_strong or eta.end < local_date(event.time)
                ):
                    apply = True
                elif not at_pickup and status is not ParcelStatus.OUT_FOR_DELIVERY:
                    held = (event_eta, event.source)
                if apply:
                    eta, eta_source, eta_strong = event_eta, event.source, strong
                    eta_relayed, eta_pickup, held = relayed, at_pickup, None
            if leaving:
                eta_pickup, held = False, None
            if to_pickup:
                if back and eta is None and leaves[-1][2] is not None:
                    # Back at the point it left: its days to collect it there,
                    # unless it's a new point after all (see below).
                    eta, eta_source, eta_strong = leaves[-1][2]
                    eta_relayed, restored = False, eta
                eta_pickup, held = True, None
        timeline.append(
            TimelineEntry(
                time=event.time,
                status=event.status,
                kind=event.kind,
                source=event.source,
                origin=event.origin,
                label=event.label,
                accepted=accepted,
                eta=event.eta,
                inferred=event.inferred,
                undated=event.undated,
                timeless=event.undated and event.timeless,
            )
        )
    if status is None:
        status = ParcelStatus.ORDERED
    if (
        status is ParcelStatus.DELIVERED
        and not status_inferred
        and delivered_event is not None
        and delivered_event.source in _TRACKER_SOURCES
        and delivered_at is not None
        and not delivered_undated
        and (
            told := _mail_delivery_time(
                parcel, delivered_at, carrier, shop_carrier, taken_back
            )
        )
        is not None
    ):
        # The carrier's own e-mail times the delivery a tracker told (#53).
        if status_time == delivered_at:
            status_time = told
        delivered_at = told
    if (
        held is not None
        and eta is not None
        and not at_pickup
        and status is not ParcelStatus.OUT_FOR_DELIVERY
        and status not in TERMINAL_STATUSES
        and eta.end < (today or local_date(dt_util.utcnow()))
        and held[0].end > eta.end
    ):
        # The carrier's date passed: the shop's newer estimate is the best,
        # unless it came while the parcel was out for delivery.
        (eta, eta_source), eta_strong, eta_relayed = held, False, False

    # The pickup point and its code. Only news since the parcel left the last
    # point counts, so a point's code never reads as a delivery PIN; at a
    # point it came back to without going out, so does the news from its
    # first time there. The code comes from the news that named the point or,
    # at the point, the news that it got there, or later news. A manual edit
    # wins from when it was typed; then the carrier's news, then the best
    # source, latest first. News that couldn't take its step back doesn't
    # count. An e-mail with news counts from its latest, one without from
    # when it was sent. What he typed while Parcels showed the parcel at its
    # point counts only there, and what he typed while it was out for
    # delivery only away from a point, though the news came in late; what he
    # typed ahead of the point, after the sources' news.
    last_news: dict[str, _EventKey] = {}
    for event in parcel.events:
        if event.origin:
            key = _event_sort_key(event)
            if event.origin not in last_news or key > last_news[event.origin]:
                last_news[event.origin] = key

    def position(origin: Origin, attr: str) -> _EventKey:
        if origin.source is Source.MANUAL:
            return (origin.typed_at.get(attr) or origin.time, _AFTER_EVENTS, "")
        return last_news.get(origin.id) or (origin.time, _AFTER_EVENTS, "")

    left = len(leaves)
    first = left
    visit_start: _EventKey | None = None
    if at_pickup:
        while first and visits[first][1]:
            first -= 1
        start = leaves[first - 1][0] if first else None
        visit_start = visits[first][0]
    else:
        start = leaves[-1][0] if leaves else None
    usable = [o for o in ranked if o.id not in refused]
    sources = [
        *(o for o in usable if _carrier_origin(o, carrier, shop_carrier)),
        *(o for o in usable if not _carrier_origin(o, carrier, shop_carrier)),
    ]

    def standing(origin: Origin, attr: str, since: _EventKey | None) -> int | None:
        """Return 0 if his value counts first, 1 after the sources', or None."""
        where = position(origin, attr)
        shown = origin.typed_status.get(attr)
        if shown is ParcelStatus.READY_FOR_PICKUP:
            return 0 if visit_start is not None and where >= visit_start else None
        if shown is ParcelStatus.OUT_FOR_DELIVERY and at_pickup:
            return None
        if since is None or where >= since:
            return 0
        if (
            shown is not None
            and shown is not ParcelStatus.OUT_FOR_DELIVERY
            and (start is None or where >= start)
        ):
            return 1
        return None

    def pick(attr: str, since: _EventKey | None) -> str | None:
        ahead: str | None = None
        for origin in sorted(manual, key=lambda o: position(o, attr), reverse=True):
            value = getattr(origin, attr)
            if value is None:
                continue
            rank = standing(origin, attr, since)
            if rank == 0:
                return value or None
            if rank == 1 and ahead is None:
                ahead = value
        return next(
            (
                getattr(o, attr)
                for o in sources
                if getattr(o, attr) and (since is None or position(o, attr) >= since)
            ),
            ahead or None,
        )

    pickup_point = pick("pickup_point", start)
    if pickup_point and all(o.pickup_point != pickup_point for o in manual):
        # A later e-mail may name the point without the address an earlier one
        # gave: the fuller name stays.
        pickup_point = max(
            (
                o.pickup_point
                for o in sources
                if o.pickup_point
                and (start is None or position(o, "pickup_point") >= start)
                and _extends_place(o.pickup_point, pickup_point)
            ),
            key=len,
            default=pickup_point,
        )
    anchor: _EventKey | None = None
    if pickup_point:
        named = _place_key(pickup_point)
        anchor = min(
            (
                position(o, "pickup_point")
                for o in usable
                if o.pickup_point
                and _place_key(o.pickup_point) == named
                and (start is None or position(o, "pickup_point") >= start)
            ),
            default=None,
        )
    since = anchor
    if since is None:
        since = visit_start if at_pickup else start
    if at_pickup:
        # The news that it got there gives its code too, though a later
        # e-mail may be the first to name the point, or name it in other words.
        here = visits[-1][0]
        since = here if since is None else min(since, here)
    pickup_code = pick("pickup_code", since)
    if status in TERMINAL_STATUSES and not status_inferred:
        # A delivery code is no use once the parcel arrived or went back.
        pickup_code = None
    if (
        at_pickup
        and first < left
        and collect_by is None
        and (anchor is None or anchor < leaves[-1][0])
    ):
        # Back at the point it left, without news naming it again: the date
        # to collect it by there still holds.
        collect_by = next(
            (by for _, by, _ in reversed(leaves[first:]) if by is not None), None
        )
    if (
        at_pickup
        and restored is not None
        and eta is restored
        and anchor is not None
        and anchor >= leaves[-1][0]
    ):
        # Moved to a new point: the last one's days to collect aren't its.
        eta = eta_source = None

    if origins:
        source = min((o.source for o in origins), key=lambda s: SOURCE_PRIORITY[s])
    else:
        source = Source.MANUAL
    # Edits don't count as a review: only confirming removes the AI mark.
    found_by = min(
        (o.source for o in origins if o.source is not Source.MANUAL),
        key=lambda s: SOURCE_PRIORITY[s],
        default=None,
    )
    ai = found_by is Source.AI and not any(o.confirmed for o in origins)
    # The AI filled in details of a parcel a parser found.
    ai_filled = not ai and any(
        o.source is Source.AI and o.id.endswith(FILL_ORIGIN_SUFFIX) and not o.confirmed
        for o in origins
    )
    provisional = not number and not shipment_ids and status is ParcelStatus.ORDERED
    inferred = status_inferred and status is ParcelStatus.DELIVERED
    name = next((o.name for o in reversed(origins) if o.name), None)
    carried = _carried_orders(origins)
    if len(carried) > 1:
        # A box carrying several orders shows them all (#48).
        name = _orders_name(carried, merchant)
        items = unique_items(
            [
                *items,
                *(
                    description
                    for group in carried
                    if not any(o.items for o in group)
                    and (description := _description(group, merchant))
                ),
            ]
        )
    return ParcelState(
        status=status,
        status_time=status_time,
        delivered_at=delivered_at,
        eta=eta,
        carrier=carrier,
        tracking_number=number,
        tracking_url=url,
        amazon_shipment_ids=tuple(sorted(shipment_ids)),
        merchant=merchant,
        order_numbers=tuple(order_numbers),
        items=tuple(items[:MAX_ITEMS]),
        # Names stored before 0.3.0 may hold a code: "Sol PIN 4829".
        pickup_point=strip_codes(pickup_point),
        pickup_code=pickup_code,
        owners=(
            parcel.private_owners
            if parcel.private and parcel.private_owners is not None
            else tuple(sorted(owners))
        ),
        source=source,
        ai=ai,
        provisional=provisional,
        last_event=max((e.time for e in parcel.events), default=None),
        timeline=tuple(timeline),
        inferred=inferred,
        inferred_reason=inferred_by if inferred else None,
        inferred_over=inferred_over if inferred else None,
        ai_filled=ai_filled,
        name=name,
        carried_orders=len(carried) if len(carried) > 1 else 0,
        eta_source=eta_source,
        references=tuple(references),
        order_references=tuple(order_references),
        status_undated=status_undated,
        status_by=status_by if status_undated else None,
        delivered_undated=delivered_undated,
        status_timeless=status_timeless,
        delivered_timeless=delivered_timeless,
        seller=next((o.seller for o in reversed(origins) if o.seller), None),
        collect_by=collect_by if status in _COLLECT_STATUSES else None,
        next_attempt=next_attempt if status is ParcelStatus.ATTEMPTED else None,
        available_from=(available_from if status is ParcelStatus.ATTEMPTED else None),
        left_at=left_at if status is ParcelStatus.DELIVERED else None,
        customs=customs if status is ParcelStatus.EXCEPTION else None,
        customs_asked=(
            customs_asked
            if status is ParcelStatus.EXCEPTION
            and customs is not None
            and customs.payment
            else None
        ),
        customs_changed=(
            customs_changed
            if status is ParcelStatus.EXCEPTION
            and customs is not None
            and customs.payment
            else None
        ),
        customs_settled=(
            customs_settled
            if status is ParcelStatus.EXCEPTION
            and customs is not None
            and customs.settled
            else None
        ),
        status_reported=status_reported and status_time is not None,
        typed_number=typed_number,
        typed_order=typed_order,
        held_deliveries=taken_back,
        recipient=recipient.person,
        recipient_automatic=recipient.automatic,
        recipient_question=recipient.question,
    )


# The statuses a collect-by date belongs to: a parcel the carrier holds.
_COLLECT_STATUSES = frozenset({ParcelStatus.READY_FOR_PICKUP, ParcelStatus.ATTEMPTED})
# The statuses that take a parcel from its pickup point to a new delivery.
_LEAVING_PICKUP = frozenset({ParcelStatus.IN_TRANSIT, ParcelStatus.OUT_FOR_DELIVERY})
# The statuses of a delivery attempt: a point the parcel goes to after one is
# a new one.
_GOING_OUT = frozenset({ParcelStatus.OUT_FOR_DELIVERY, ParcelStatus.ATTEMPTED})
# Sources whose event times are an e-mail's when it didn't say when.
_MAIL_SOURCES = frozenset({Source.PARSER, Source.AI})


def _same_day(eta: Eta, new: Eta) -> bool:
    """Return True when an estimate is only the single day already expected."""
    return (
        new.window_start is None
        and new.window_end is None
        and new.start == new.end == eta.start == eta.end
    )


def _place_key(name: str) -> str:
    """Return a pickup point's name, compared without case or spacing."""
    return " ".join(name.split()).casefold()


_PLACE_DETAILS_RE = re.compile(r" ?[,;(|\u00b7]| [\u2013\u2014-] ")


def point_key(name: str | None) -> str:
    """Return a pickup point's name as compared, without its address or other
    details, case or spacing: "Loja CTT Exemplo, Rua Exemplo 1" is
    ``loja ctt exemplo``. Empty when no point is named.
    """
    key = _place_key(name or "")
    if (details := _PLACE_DETAILS_RE.search(key)) is not None:
        key = key[: details.start()]
    return key.strip()


def _extends_place(name: str, short: str) -> bool:
    """Return whether ``name`` is ``short`` followed by its address or other
    details: "Cacifo CTT Exemplo, Avenida Exemplo 1" for "Cacifo CTT Exemplo",
    though not "Locker 12" for "Locker 1".
    """
    key, start = _place_key(name), _place_key(short)
    return (
        len(key) > len(start)
        and key.startswith(start)
        and _PLACE_DETAILS_RE.match(key, len(start)) is not None
    )


def _reported(parcel: Parcel, event: ParcelEvent) -> bool:
    """Return True when an event's time is only when its e-mail was sent."""
    if event.source not in _MAIL_SOURCES or event.undated or event.origin is None:
        return False
    origin = parcel.origins.get(event.origin)
    return origin is not None and origin.time == event.time


def _details(
    status: ParcelStatus | None,
    event: ParcelEvent,
    collect_by: date | None,
    next_attempt: date | None,
    left_at: LeftAt | None,
) -> tuple[date | None, date | None, LeftAt | None]:
    """Fold an accepted event's details into the parcel's.

    A later report of the same status adds what it says; one that says
    nothing keeps what an earlier one did. A next attempt is over once
    news comes from its day or later.
    """
    if status in _COLLECT_STATUSES and event.collect_by is not None:
        collect_by = event.collect_by
    if status is ParcelStatus.ATTEMPTED:
        if event.next_attempt is not None:
            next_attempt = event.next_attempt
        elif (
            next_attempt is not None
            and day_known(event)
            and local_date(event.time) >= next_attempt
        ):
            next_attempt = None
    if status is ParcelStatus.DELIVERED and event.left_at is not None:
        left_at = event.left_at
    return collect_by, next_attempt, left_at


def origin_paack_stem(origin: Origin) -> str | None:
    """Return the shipment that Paack's order ID of an origin names, as written."""
    if origin.carrier != "paack":
        return None
    return paack_stem(origin.tracking_number)


def _is_https(url: str | None) -> bool:
    return bool(url) and str(url).lower().startswith("https://")


# --- Orders, e-mails, review --------------------------------------------------


@dataclass(slots=True)
class Order:
    """An order; one order can have several parcels and the reverse."""

    key: str
    number: str
    merchant: str | None
    placed_at: datetime | None
    created: datetime

    def as_dict(self) -> dict[str, Any]:
        """Serialise the order."""
        return _compact(
            {
                "key": self.key,
                "number": self.number,
                "merchant": self.merchant,
                "placed_at": dt_to_str(self.placed_at),
                "created": dt_to_str(self.created),
            }
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Order:
        """Parse a serialised order."""
        return cls(
            key=str(data["key"]),
            number=str(data.get("number", "")),
            merchant=data.get("merchant"),
            placed_at=stored_dt(data.get("placed_at")),
            created=stored_dt(data.get("created")) or dt_util.utcnow(),
        )


@dataclass(frozen=True, slots=True)
class ParcelShell:
    """What a parcel was while one of its e-mails is read again.

    Reading an e-mail again takes its origins out of their parcels, then adds
    the new reading. The shell takes the new reading back to the same parcel,
    with its ID, privacy and flags, instead of a new one. ``origins`` are the
    e-mail's origins that the parcel held, and ``numbers`` their tracking
    numbers by origin ID, as deduplication compares them: a new reading that
    names the e-mail's parcels in another order, or only some of them, takes
    each one back to its own parcel.

    ``lost`` is set when nothing else, or only the user's edits, held the
    parcel: it went with the e-mail's origins, and comes back with the edits
    (``kept_origins``) and its inferred events (``kept_events``).
    """

    id: str
    created: datetime
    origins: tuple[str, ...]
    status: ParcelStatus | None = None
    private: bool = False
    private_owners: tuple[str, ...] | None = None
    archived: datetime | None = None
    delivery_rejected: bool = False
    not_mine: bool = False
    auto_merged: AutoMerge | None = None
    hand_merged: HandMerge | None = None
    lost: bool = False
    kept_origins: tuple[Origin, ...] = ()
    kept_events: tuple[ParcelEvent, ...] = ()
    numbers: tuple[tuple[str, str], ...] = ()
    home_events: tuple[HomeEvent, ...] = ()
    recipient_yes: str | None = None
    recipient_no: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        """Serialise the shell."""
        return _compact(
            {
                "id": self.id,
                "created": dt_to_str(self.created),
                "origins": list(self.origins),
                "numbers": dict(self.numbers),
                "status": self.status.value if self.status else None,
                "private": self.private,
                "private_owners": (
                    list(self.private_owners)
                    if self.private and self.private_owners is not None
                    else None
                ),
                "archived": dt_to_str(self.archived),
                "delivery_rejected": self.delivery_rejected,
                "not_mine": self.not_mine,
                "auto_merged": self.auto_merged.as_dict() if self.auto_merged else None,
                "hand_merged": self.hand_merged.as_dict() if self.hand_merged else None,
                "lost": self.lost,
                "kept_origins": [origin.as_dict() for origin in self.kept_origins],
                "kept_events": [event.as_dict() for event in self.kept_events],
                "home_events": [event.as_dict() for event in self.home_events],
                "recipient_yes": self.recipient_yes,
                "recipient_no": list(self.recipient_no),
            },
            keep=_KEEP_EMPTY,
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ParcelShell:
        """Parse a serialised shell; raises ValueError for a damaged one."""
        created = stored_dt(data.get("created"))
        if not data.get("id") or created is None:
            raise ValueError("incomplete shell")
        return cls(
            id=str(data["id"]),
            created=created,
            origins=_tuple(data.get("origins")),
            status=ParcelStatus(data["status"]) if data.get("status") else None,
            private=bool(data.get("private", False)),
            private_owners=(
                _texts(data["private_owners"])
                if data.get("private") and isinstance(data.get("private_owners"), list)
                else None
            ),
            archived=stored_dt(data.get("archived")),
            delivery_rejected=bool(data.get("delivery_rejected", False)),
            not_mine=data.get("not_mine") is True,
            auto_merged=AutoMerge.from_dict(data.get("auto_merged")),
            hand_merged=HandMerge.from_dict(data.get("hand_merged")),
            lost=bool(data.get("lost", False)),
            kept_origins=tuple(
                Origin.from_dict(item) for item in data.get("kept_origins", ())
            ),
            kept_events=tuple(
                ParcelEvent.from_dict(item) for item in data.get("kept_events", ())
            ),
            numbers=_shell_numbers(data.get("numbers")),
            home_events=tuple(_home_events(data.get("home_events"))),
            recipient_yes=_text(data.get("recipient_yes")),
            recipient_no=_texts(data.get("recipient_no")),
        )


def _shell_numbers(value: Any) -> tuple[tuple[str, str], ...]:
    """Read a shell's numbers by origin ID; older shells have none."""
    if not isinstance(value, Mapping):
        return ()
    return tuple(sorted((str(oid), str(number)) for oid, number in value.items()))


def _shells(value: Any) -> tuple[ParcelShell, ...]:
    """Read a record's shells, skipping damaged ones: they only help."""
    shells: list[ParcelShell] = []
    for item in value if isinstance(value, list) else ():
        if not isinstance(item, Mapping):
            continue
        try:
            shells.append(ParcelShell.from_dict(item))
        except AttributeError, KeyError, TypeError, ValueError:
            continue
    return tuple(shells)


# Parcels gives up on an e-mail that failed to download or parse this many
# times: it waits under Needs review for the user to retry or dismiss it.
FINAL_ATTEMPTS = 8


@dataclass(slots=True)
class MessageRecord:
    """A processed e-mail, identified by a hash of its Message-ID.

    ``refs`` maps a mailbox config entry to the provider's message ID, so the
    e-mail can be fetched again (for the AI queue or reprocessing). No content
    is kept. ``shells`` hold what the e-mail's parcels were while it is read
    again.

    An e-mail that failed to download or parse counts its failed ``attempts``
    and is tried again at ``retry_at``; without one, Parcels gave up on it.
    """

    hash: str
    seen: datetime
    state: MessageState
    refs: dict[str, str] = field(default_factory=dict)
    received: datetime | None = None
    sender_domain: str = ""
    owners: tuple[str, ...] = ()
    shells: tuple[ParcelShell, ...] = ()
    attempts: int = 0
    retry_at: datetime | None = None

    def as_dict(self) -> dict[str, Any]:
        """Serialise the record."""
        return _compact(
            {
                "hash": self.hash,
                "seen": dt_to_str(self.seen),
                "state": self.state.value,
                "refs": dict(self.refs),
                "received": dt_to_str(self.received),
                "sender_domain": self.sender_domain,
                "owners": list(self.owners),
                "shells": [shell.as_dict() for shell in self.shells],
                "attempts": self.attempts or None,
                "retry_at": dt_to_str(self.retry_at),
            }
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> MessageRecord:
        """Parse a serialised record."""
        seen = stored_dt(data.get("seen")) or dt_util.utcnow()
        state = MessageState(data.get("state", MessageState.APPLIED))
        attempts = int(data.get("attempts") or 0)
        retry_at = stored_dt(data.get("retry_at"))
        if (
            state is MessageState.FAILED
            and retry_at is None
            and attempts < FINAL_ATTEMPTS
        ):
            # Earlier releases gave up after three failures in a row, within
            # minutes: such an e-mail is tried again.
            retry_at = seen
        return cls(
            hash=str(data["hash"]),
            seen=seen,
            state=state,
            refs={str(k): str(v) for k, v in dict(data.get("refs", {})).items()},
            received=stored_dt(data.get("received")),
            sender_domain=str(data.get("sender_domain", "")),
            owners=_tuple(data.get("owners")),
            shells=_shells(data.get("shells")),
            attempts=attempts,
            retry_at=retry_at,
        )


@dataclass(slots=True)
class Suggestion:
    """What a parser or the AI read from an e-mail, as shown for review."""

    kind: MailKind
    merchant: str | None = None
    carrier: str | None = None
    tracking_numbers: tuple[str, ...] = ()
    order_numbers: tuple[str, ...] = ()
    eta_start: date | None = None
    eta_end: date | None = None
    window_start: time | None = None
    window_end: time | None = None
    pickup_point: str | None = None
    pickup_code: str | None = None
    items: tuple[str, ...] = ()
    amazon_shipment_id: str | None = None
    reference: str | None = None
    # The details the e-mail gave besides the status, see ParcelEvent. Not
    # edited in review: kept for the kind they belong to.
    collect_by: date | None = None
    next_attempt: date | None = None
    left_at: LeftAt | None = None
    # When the e-mail says it happened, see ParsedShipment.event_time and
    # timeless. Not edited in review either: kept while the kind is kept.
    event_time: datetime | None = None
    timeless: bool = False

    def as_dict(self) -> dict[str, Any]:
        """Serialise the suggestion in the WebSocket format."""
        return {
            "kind": self.kind.value,
            "merchant": self.merchant,
            "carrier": self.carrier,
            "tracking_numbers": list(self.tracking_numbers),
            "order_numbers": list(self.order_numbers),
            "eta_start": self.eta_start.isoformat() if self.eta_start else None,
            "eta_end": self.eta_end.isoformat() if self.eta_end else None,
            "window_start": time_to_str(self.window_start),
            "window_end": time_to_str(self.window_end),
            "pickup_point": self.pickup_point,
            "pickup_code": self.pickup_code,
            "items": list(self.items),
            "amazon_shipment_id": self.amazon_shipment_id,
            "reference": self.reference,
            "collect_by": date_to_str(self.collect_by),
            "next_attempt": date_to_str(self.next_attempt),
            "left_at": self.left_at.value if self.left_at else None,
            "event_time": dt_to_str(self.event_time),
            "timeless": self.timeless,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Suggestion:
        """Parse a serialised suggestion."""
        try:
            kind = MailKind(data.get("kind", MailKind.UNKNOWN))
        except ValueError:
            kind = MailKind.UNKNOWN
        numbers = tuple(
            normalize_tracking_number(n)
            for n in data.get("tracking_numbers") or ()
            if n and normalize_tracking_number(str(n))
        )
        event_time = dt_from_str(data.get("event_time"))
        return cls(
            kind=kind,
            merchant=data.get("merchant") or None,
            carrier=data.get("carrier") or None,
            tracking_numbers=numbers,
            order_numbers=_tuple(data.get("order_numbers")),
            eta_start=date_from_str(data.get("eta_start")),
            eta_end=date_from_str(data.get("eta_end")),
            window_start=time_from_str(data.get("window_start")),
            window_end=time_from_str(data.get("window_end")),
            pickup_point=data.get("pickup_point") or None,
            pickup_code=data.get("pickup_code") or None,
            items=_tuple(data.get("items")),
            amazon_shipment_id=data.get("amazon_shipment_id") or None,
            reference=data.get("reference") or None,
            collect_by=date_from_str(data.get("collect_by")),
            next_attempt=date_from_str(data.get("next_attempt")),
            left_at=left_at_from_str(data.get("left_at")),
            event_time=event_time,
            timeless=bool(data.get("timeless")) and event_time is not None,
        )


@dataclass(slots=True)
class ReviewItem:
    """An e-mail waiting for the user's decision under "Needs review"."""

    id: str
    created: datetime
    message: str
    received: datetime | None
    sender: str
    sender_domain: str
    subject: str
    mailbox: str | None
    owner: str | None
    reason: str
    authenticated: bool
    source: Source
    suggestion: Suggestion | None = None
    # The sender checks, without addresses: see parsers.base.AuthCheck.
    checks: dict[str, Any] | None = None
    # Details the local AI found that a parser missed in an e-mail it read;
    # accepting adds them to the parcel of that e-mail.
    fill: bool = False
    # The checks a rejected AI answer failed, as codes without values.
    errors: tuple[str, ...] = ()
    # What the checks changed in an AI answer, as codes: not failures.
    notes: tuple[str, ...] = ()
    # A known sender's e-mail no parser read: once it turns out to be about a
    # parcel, it counts towards the repair saying the parser is outdated.
    unparsed: bool = False
    # Signed by Shopify: the sender is a Shopify store, which Parcels knows.
    shopify_store: bool = False
    # The shop's order page, from an authenticated shop's e-mail that may say
    # the order shipped without a tracking number: accepting it keeps the
    # link on the parcel (see awaiting.py).
    order_link: str | None = None

    @property
    def known_sender(self) -> bool:
        """Return True when Parcels knows the sender and reads its e-mails.

        Such a sender is never trusted or ignored for one e-mail: ignoring it
        would stop them all.
        """
        return self.shopify_store or lookup(self.sender_domain) is not None

    def as_dict(self) -> dict[str, Any]:
        """Serialise the item."""
        data = {
            "id": self.id,
            "created": dt_to_str(self.created),
            "message": self.message,
            "received": dt_to_str(self.received),
            "sender": self.sender,
            "sender_domain": self.sender_domain,
            "subject": self.subject,
            "mailbox": self.mailbox,
            "owner": self.owner,
            "reason": self.reason,
            "authenticated": self.authenticated,
            "source": self.source.value,
            "suggestion": self.suggestion.as_dict() if self.suggestion else None,
            "checks": self.checks,
            "fill": self.fill,
        }
        if self.errors:
            data["errors"] = list(self.errors)
        if self.notes:
            data["notes"] = list(self.notes)
        if self.unparsed:
            data["unparsed"] = True
        if self.shopify_store:
            data["shopify_store"] = True
        if self.order_link:
            data["order_link"] = self.order_link
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ReviewItem:
        """Parse a serialised item."""
        suggestion = data.get("suggestion")
        checks = data.get("checks")
        return cls(
            id=str(data["id"]),
            created=stored_dt(data.get("created")) or dt_util.utcnow(),
            message=str(data.get("message", "")),
            received=stored_dt(data.get("received")),
            sender=str(data.get("sender", "")),
            sender_domain=str(data.get("sender_domain", "")),
            subject=str(data.get("subject", "")),
            mailbox=data.get("mailbox"),
            owner=data.get("owner"),
            reason=str(data.get("reason", "")),
            authenticated=bool(data.get("authenticated", False)),
            source=_source(data.get("source")),
            suggestion=Suggestion.from_dict(suggestion)
            if isinstance(suggestion, Mapping)
            else None,
            checks=dict(checks) if isinstance(checks, Mapping) else None,
            fill=bool(data.get("fill", False)),
            errors=check_codes(data.get("errors")),
            notes=check_codes(data.get("notes")),
            unparsed=data.get("unparsed") is True,
            shopify_store=data.get("shopify_store") is True,
            order_link=link
            if isinstance(link := data.get("order_link"), str) and link
            else None,
        )


_CHECK_CODE = re.compile(r"[a-z0-9_]{1,40}")


def check_codes(value: Any) -> tuple[str, ...]:
    """Return the check codes or notes in a value; anything else is dropped."""
    if not isinstance(value, list | tuple):
        return ()
    return tuple(
        dict.fromkeys(
            code
            for code in value
            if isinstance(code, str) and _CHECK_CODE.fullmatch(code)
        )
    )


@dataclass(slots=True)
class FilteredItem:
    """An e-mail the AI classed as not about a parcel, kept so it can be undone.

    ``removed`` marks an e-mail an administrator removed from Parcels after
    it was read into a parcel. Its subject is empty: Parcels doesn't keep
    the subjects of e-mails it reads into parcels.
    """

    id: str
    created: datetime
    message: str
    received: datetime | None
    sender: str
    sender_domain: str
    subject: str
    mailbox: str | None
    removed: bool = False

    def as_dict(self) -> dict[str, Any]:
        """Serialise the item."""
        return {
            "id": self.id,
            "created": dt_to_str(self.created),
            "message": self.message,
            "received": dt_to_str(self.received),
            "sender": self.sender,
            "sender_domain": self.sender_domain,
            "subject": self.subject,
            "mailbox": self.mailbox,
            "removed": self.removed,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> FilteredItem:
        """Parse a serialised item."""
        return cls(
            id=str(data["id"]),
            created=stored_dt(data.get("created")) or dt_util.utcnow(),
            message=str(data.get("message", "")),
            received=stored_dt(data.get("received")),
            sender=str(data.get("sender", "")),
            sender_domain=str(data.get("sender_domain", "")),
            subject=str(data.get("subject", "")),
            mailbox=data.get("mailbox"),
            removed=bool(data.get("removed", False)),
        )


@dataclass(slots=True)
class SenderPrefs:
    """What the user decided about a sender domain, and what was learned."""

    domain: str
    trusted: bool = False
    ignored: bool = False
    carrier: str | None = None
    accepted: int = 0
    corrections: int = 0
    updated: datetime | None = None

    def as_dict(self) -> dict[str, Any]:
        """Serialise the preferences."""
        return _compact(
            {
                "domain": self.domain,
                "trusted": self.trusted,
                "ignored": self.ignored,
                "carrier": self.carrier,
                "accepted": self.accepted,
                "corrections": self.corrections,
                "updated": dt_to_str(self.updated),
            }
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SenderPrefs:
        """Parse serialised preferences."""
        return cls(
            domain=str(data["domain"]),
            trusted=bool(data.get("trusted", False)),
            ignored=bool(data.get("ignored", False)),
            carrier=data.get("carrier"),
            accepted=int(data.get("accepted", 0)),
            corrections=int(data.get("corrections", 0)),
            updated=stored_dt(data.get("updated")),
        )


# --- Customer returns ----------------------------------------------------------


class PickupRule(StrEnum):
    """Where a return's pickup day comes from."""

    # The e-mail gives the date.
    EMAIL = "email"
    # The e-mail says "next working day".
    NEXT_WORKING_DAY = "next_working_day"
    # Not in the e-mail: the shop's carrier usually comes the next working day.
    ASSUMED = "assumed"


# Higher wins when e-mails disagree about the pickup day.
PICKUP_RANK: dict[PickupRule, int] = {
    PickupRule.ASSUMED: 0,
    PickupRule.NEXT_WORKING_DAY: 1,
    PickupRule.EMAIL: 2,
}


def _pickup_key(origin: ReturnOrigin) -> tuple[int, datetime]:
    """Return how strongly an e-mail's pickup day counts: by rule, then newest."""
    return PICKUP_RANK[origin.pickup_rule or PickupRule.ASSUMED], origin.time


@dataclass(slots=True)
class ReturnOrigin:
    """What one e-mail said about a customer return.

    ``message`` is the e-mail's hash; ``label`` its sender's organisation.
    ``received`` is set when the shop said the return arrived.
    """

    message: str
    time: datetime
    source: Source = Source.PARSER
    label: str = ""
    merchant: str | None = None
    order_numbers: tuple[str, ...] = ()
    items: tuple[str, ...] = ()
    carrier: str | None = None
    tracking_number: str | None = None
    pickup: date | None = None
    pickup_rule: PickupRule | None = None
    received: bool = False
    owners: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        """Serialise the origin."""
        return _compact(
            {
                "message": self.message,
                "time": dt_to_str(self.time),
                "source": self.source.value,
                "label": self.label,
                "merchant": self.merchant,
                "order_numbers": list(self.order_numbers),
                "items": list(self.items),
                "carrier": self.carrier,
                "tracking_number": self.tracking_number,
                "pickup": self.pickup.isoformat() if self.pickup else None,
                "pickup_rule": self.pickup_rule.value if self.pickup_rule else None,
                "received": self.received,
                "owners": list(self.owners),
            }
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ReturnOrigin:
        """Parse a serialised origin; a rule from a newer release is dropped."""
        pickup = date_from_str(data.get("pickup"))
        try:
            rule = PickupRule(data["pickup_rule"]) if data.get("pickup_rule") else None
        except ValueError:
            rule = None
        return cls(
            message=str(data["message"]),
            time=stored_dt(data.get("time")) or dt_util.utcnow(),
            source=_source(data.get("source")),
            label=str(data.get("label", "")),
            merchant=data.get("merchant") or None,
            order_numbers=_tuple(data.get("order_numbers")),
            items=_tuple(data.get("items")),
            carrier=data.get("carrier") or None,
            tracking_number=data.get("tracking_number") or None,
            pickup=pickup if rule else None,
            pickup_rule=rule if pickup else None,
            received=bool(data.get("received", False)),
            owners=_tuple(data.get("owners")),
        )


@dataclass(slots=True)
class ReturnEntry:
    """A parcel the user sends back to a shop, from the shop's e-mails.

    Kept apart from parcels: it never changes the state of the order's own
    parcels, and it isn't tracked or sent to 17TRACK. On its pickup day the
    notifier shows it until someone marks it picked up (``picked_up``);
    ``reopened`` is when someone last took that back. ``origins`` are keyed
    by the e-mail's hash.
    """

    id: str
    created: datetime
    updated: datetime
    origins: dict[str, ReturnOrigin] = field(default_factory=dict)
    private: bool = False
    archived: datetime | None = None
    picked_up: datetime | None = None
    reopened: datetime | None = None

    def _oldest_first(self) -> list[ReturnOrigin]:
        return sorted(self.origins.values(), key=lambda o: (o.time, o.message))

    def _newest(self, attr: str) -> Any:
        return next(
            (
                value
                for origin in reversed(self._oldest_first())
                if (value := getattr(origin, attr))
            ),
            None,
        )

    @property
    def merchant(self) -> str | None:
        """Return the shop's name, from the newest e-mail that gives it.

        Without one, the sender's domain names it: ``amazon.es`` -> ``Amazon``.
        """
        return merchant_display(self._newest("merchant") or self._newest("label"))

    @property
    def carrier(self) -> str | None:
        """Return the carrier that picks the parcel up, when an e-mail says."""
        return self._newest("carrier")

    @property
    def tracking_number(self) -> str | None:
        """Return the return's tracking number, when an e-mail gives one."""
        return self._newest("tracking_number")

    @property
    def order_numbers(self) -> tuple[str, ...]:
        """Return the order numbers, oldest e-mail first."""
        return tuple(
            unique_orders(
                n for origin in self._oldest_first() for n in origin.order_numbers
            )
        )

    @property
    def items(self) -> tuple[str, ...]:
        """Return the items sent back."""
        found = unique_items(i for o in self._oldest_first() for i in o.items)
        return tuple(found[:MAX_ITEMS])

    @property
    def owners(self) -> tuple[str, ...]:
        """Return the people whose mailboxes the e-mails came from."""
        return tuple(sorted({p for o in self.origins.values() for p in o.owners}))

    @property
    def started(self) -> datetime:
        """Return the time of the first e-mail."""
        return min((o.time for o in self.origins.values()), default=self.created)

    @property
    def last_news(self) -> datetime:
        """Return the time of the newest e-mail."""
        return max((o.time for o in self.origins.values()), default=self.created)

    def _pickup_origin(self) -> tuple[ReturnOrigin | None, datetime | None]:
        """Return the e-mail whose pickup day counts, and when the day was set.

        The e-mails are replayed oldest first. The day was set by the last
        one that changed it; one giving the same day, like a reminder,
        doesn't change it.
        """
        best: ReturnOrigin | None = None
        since: datetime | None = None
        for origin in self._oldest_first():
            if origin.pickup is None or origin.pickup_rule is None:
                continue
            if best is not None and _pickup_key(origin) <= _pickup_key(best):
                continue
            if best is None or origin.pickup != best.pickup:
                since = origin.time
            best = origin
        return best, since

    @property
    def pickup(self) -> tuple[date, PickupRule] | None:
        """Return the pickup day and where it comes from.

        A date in an e-mail beats "next working day", which beats the day
        assumed for the shop; among equals the newest e-mail wins.
        """
        best, _ = self._pickup_origin()
        if best is None or best.pickup is None or best.pickup_rule is None:
            return None
        return best.pickup, best.pickup_rule

    @property
    def pickup_set(self) -> datetime | None:
        """Return the time of the e-mail that set the pickup day, if there is one."""
        return self._pickup_origin()[1]

    @property
    def received(self) -> bool:
        """Return True when the shop said the return arrived."""
        return any(origin.received for origin in self.origins.values())

    @property
    def day(self) -> date:
        """Return the day shown in the calendar: the pickup, or the first e-mail."""
        pickup = self.pickup
        return pickup[0] if pickup else local_date(self.started)

    def done(self, today: date) -> bool:
        """Return True once the parcel was picked up, or the shop has it.

        Picked up means marked so, or its day is over.
        """
        return self.received or self.picked_up is not None or self.day < today

    def as_dict(self) -> dict[str, Any]:
        """Serialise the return."""
        return _compact(
            {
                "id": self.id,
                "created": dt_to_str(self.created),
                "updated": dt_to_str(self.updated),
                "origins": [origin.as_dict() for origin in self._oldest_first()],
                "private": self.private,
                "archived": dt_to_str(self.archived),
                "picked_up": dt_to_str(self.picked_up),
                "reopened": dt_to_str(self.reopened),
            }
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ReturnEntry:
        """Parse a serialised return."""
        created = stored_dt(data.get("created")) or dt_util.utcnow()
        origins = [ReturnOrigin.from_dict(item) for item in data.get("origins", ())]
        return cls(
            id=str(data["id"]),
            created=created,
            updated=stored_dt(data.get("updated")) or created,
            origins={origin.message: origin for origin in origins},
            private=bool(data.get("private", False)),
            archived=stored_dt(data.get("archived")),
            picked_up=stored_dt(data.get("picked_up")),
            reopened=stored_dt(data.get("reopened")),
        )


# --- The whole store -----------------------------------------------------------

SECTIONS: tuple[str, ...] = (
    "parcels",
    "returns",
    "orders",
    "messages",
    "review",
    "filtered",
    "senders",
    "engine",
    "ai",
    "seventeentrack",
    "parcelapp",
    "cursors",
)


def _load_list[T](
    data: Mapping[str, Any],
    key: str,
    parse: Callable[[Mapping[str, Any]], T],
    what: str,
    damaged: dict[str, int],
) -> list[T]:
    """Read a stored list, skipping and counting the entries that can't be read.

    The log names the kind of error only: its text could quote stored data.
    """
    raw = data.get(key)
    items: list[T] = []
    if raw is None:
        return items
    if not isinstance(raw, Iterable) or isinstance(raw, (str, bytes, Mapping)):
        _LOGGER.warning("Skipping the unreadable stored %s list", what)
        damaged[key] = damaged.get(key, 0) + 1
        return items
    for entry in raw:
        try:
            if not isinstance(entry, Mapping):
                raise TypeError("not an object")
            items.append(parse(entry))
        except Exception as err:
            # One damaged entry never stops the load.
            _LOGGER.warning(
                "Skipping an unreadable stored %s (%s)", what, type(err).__name__
            )
            damaged[key] = damaged.get(key, 0) + 1
    return items


# A time in the ISO form Parcels stores: such a string that can't be read is
# damaged ("month 13"). Free-form sections keep it; their readers ignore it.
_STORED_TIME = re.compile(
    r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?"
)
_FREE_FORM_SECTIONS = (
    "engine",
    "ai",
    "seventeentrack",
    "parcelapp",
    "cursors",
    "statistics",
    "translations",
)


def _unreadable_times(value: Any, depth: int = 0) -> int:
    """Count the stored times in a free-form section that can't be read."""
    if isinstance(value, str):
        return int(
            _STORED_TIME.fullmatch(value) is not None and dt_from_str(value) is None
        )
    if depth >= 32:
        return 0
    if isinstance(value, Mapping):
        return sum(_unreadable_times(item, depth + 1) for item in value.values())
    if isinstance(value, list):
        return sum(_unreadable_times(item, depth + 1) for item in value)
    return 0


@dataclass(slots=True)
class ParcelsData:
    """Everything Parcels stores in ``.storage/parcels``."""

    parcels: dict[str, Parcel] = field(default_factory=dict)
    returns: dict[str, ReturnEntry] = field(default_factory=dict)
    orders: dict[str, Order] = field(default_factory=dict)
    messages: dict[str, MessageRecord] = field(default_factory=dict)
    review: dict[str, ReviewItem] = field(default_factory=dict)
    filtered: dict[str, FilteredItem] = field(default_factory=dict)
    senders: dict[str, SenderPrefs] = field(default_factory=dict)
    # Free-form sections owned by other modules.
    engine: dict[str, Any] = field(default_factory=dict)
    ai: dict[str, Any] = field(default_factory=dict)
    seventeentrack: dict[str, Any] = field(default_factory=dict)
    parcelapp: dict[str, Any] = field(default_factory=dict)
    cursors: dict[str, Any] = field(default_factory=dict)
    # The delivery totals of parcels retention forgot (see statistics.py).
    # Releases before 0.7.0 drop it.
    statistics: dict[str, Any] = field(default_factory=dict)
    # Trackers' texts the AI translated (see translate.py). Releases before
    # 0.7.0 drop it.
    translations: dict[str, Any] = field(default_factory=dict)
    # What the last load found damaged, by section: the entries it skipped, or
    # in a free-form section the times no reader can use. Not stored.
    damaged: dict[str, int] = field(default_factory=dict, compare=False, repr=False)

    def as_dict(self) -> dict[str, Any]:
        """Serialise everything."""
        return {
            "parcels": [parcel.as_dict() for parcel in self.parcels.values()],
            "returns": [entry.as_dict() for entry in self.returns.values()],
            "orders": [order.as_dict() for order in self.orders.values()],
            "messages": [record.as_dict() for record in self.messages.values()],
            "review": [item.as_dict() for item in self.review.values()],
            "filtered": [item.as_dict() for item in self.filtered.values()],
            "senders": [prefs.as_dict() for prefs in self.senders.values()],
            "engine": self.engine,
            "ai": self.ai,
            "seventeentrack": self.seventeentrack,
            "parcelapp": self.parcelapp,
            "cursors": self.cursors,
            "statistics": self.statistics,
            "translations": self.translations,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> ParcelsData:
        """Parse stored data, skipping and counting unreadable entries."""
        if not isinstance(data, Mapping):
            data = {}
        damaged: dict[str, int] = {}

        def section(name: str) -> dict[str, Any]:
            value = data.get(name)
            if not isinstance(value, Mapping):
                return {}
            value = dict(value)
            if count := _unreadable_times(value):
                _LOGGER.warning(
                    "Ignoring %d unreadable stored times in %s", count, name
                )
                damaged[name] = count
            return value

        parcels = _load_list(data, "parcels", Parcel.from_dict, "parcel", damaged)
        returns = _load_list(data, "returns", ReturnEntry.from_dict, "return", damaged)
        orders = _load_list(data, "orders", Order.from_dict, "order", damaged)
        messages = _load_list(
            data, "messages", MessageRecord.from_dict, "e-mail", damaged
        )
        review = _load_list(
            data, "review", ReviewItem.from_dict, "review item", damaged
        )
        filtered = _load_list(
            data, "filtered", FilteredItem.from_dict, "filtered item", damaged
        )
        senders = _load_list(data, "senders", SenderPrefs.from_dict, "sender", damaged)
        free_form = {name: section(name) for name in _FREE_FORM_SECTIONS}
        return cls(
            parcels={parcel.id: parcel for parcel in parcels},
            returns={entry.id: entry for entry in returns},
            orders={order.key: order for order in orders},
            messages={record.hash: record for record in messages},
            review={item.id: item for item in review},
            filtered={item.id: item for item in filtered},
            senders={prefs.domain: prefs for prefs in senders},
            **free_form,
            damaged=damaged,
        )

    def sender(self, domain: str) -> SenderPrefs:
        """Return the preferences of a sender domain, creating them if needed."""
        domain = domain.lower()
        if (prefs := self.senders.get(domain)) is None:
            prefs = self.senders[domain] = SenderPrefs(domain=domain)
        return prefs

    def trusted_domains(self) -> tuple[str, ...]:
        """Return the domains the user chose to trust."""
        return tuple(sorted(d for d, p in self.senders.items() if p.trusted))

    def is_ignored(self, domain: str) -> bool:
        """Return True when the user chose to ignore a sender domain."""
        prefs = self.senders.get(domain.lower())
        return bool(prefs and prefs.ignored)
