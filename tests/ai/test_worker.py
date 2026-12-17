"""Tests for the local AI queue worker.

The worker's loop is replaced by an idle stand-in, so each test runs the
steps itself with ``engine.ai._async_step()``; the loop has its own tests at
the end. The e-mails are the synthetic CTT fixture with its body replaced by
text that no parser reads, so the engine queues them for the AI.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Iterator
import dataclasses
from datetime import UTC, date, datetime, timedelta
import logging
import types
from typing import Any
from unittest.mock import AsyncMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.ai.client import DATA_LOG_FILTER, LOGGER_NAMES
from custom_components.parcels.ai_worker import (
    STATUS_BUSY,
    STATUS_IDLE,
    STATUS_LIMIT,
    STATUS_OFF,
    STATUS_PAUSED,
    AIWorker,
    error_location,
)
from custom_components.parcels.const import (
    AI_DAILY_LIMIT,
    AI_FILL_DAILY_LIMIT,
    AI_SHADOW_DAILY_LIMIT,
    CONF_AI_MODE,
    CONF_ENTRY_TYPE,
    CONF_OWNER,
    DOMAIN,
    ENTRY_TYPE_MAILBOX,
    ISSUE_AI_REFUSED,
    ISSUE_AI_UNAVAILABLE,
    ISSUE_PARSER_OUTDATED,
    REASON_AI_FILL,
    REASON_AI_REJECTED,
    REASON_AI_SUGGESTION,
    REASON_AI_TIMEOUT,
    REASON_AI_UNAVAILABLE,
    REASON_PAYMENT_REQUEST,
    REASON_UNKNOWN_FORMAT,
    REASON_UNKNOWN_SENDER,
    SIGNAL_AI_UPDATED,
    TRANSLATE_DAILY_LIMIT,
    MailKind,
)
from custom_components.parcels.convert import fill_origin_id, message_origin_id
from custom_components.parcels.dedup import Contribution, apply_contribution
from custom_components.parcels.engine import (
    FILL_CHECK_KEY,
    LEROYMERLIN_CHECK_KEY,
    PAACK_CHECK_KEY,
    ParcelsEngine,
    get_engine,
)
from custom_components.parcels.mail.errors import MailError
from custom_components.parcels.models import (
    MessageState,
    Origin,
    ParcelEvent,
    ParcelStatus,
    ReviewItem,
    Source,
    Suggestion,
)
from custom_components.parcels.parsers.base import (
    MailMessage,
    ParseResult,
    SenderVerdict,
)
from custom_components.parcels.translate import (
    BEGIN_MARKER as TEXTS_BEGIN,
    END_MARKER as TEXTS_END,
    RETRY_AFTER,
)
from custom_components.parcels.views import (
    SYSTEM_VIEWER,
    Viewer,
    details,
    settings_json,
    snapshot,
)

from ..common import (
    OTHER_OWNER,
    OWNER,
    FakeMailClient,
    add_hub,
    add_mailbox,
    async_setup_parcels,
    async_wait_for_mail,
    load_message,
    patch_mail_clients,
)
from .common import LOCAL_MODEL, add_ai_task, answer
from .conftest import FakeResult

NOW = "2026-11-17 10:00:00+00:00"
RECEIVED = datetime(2026, 11, 17, 9, 0, tzinfo=UTC)
IN_30_MINUTES = "2026-11-17T10:30:00+00:00"
CTT = "carriers/ctt_in_transit_pt.eml"
# The CTT fixture's subject holds this number, so the AI's checks find it.
TRACKING = "RR482915732PT"
UNREADABLE = "Olá, temos novidades. Consulte em breve."
# An unknown shop's return: picked up the working day after, Wednesday 18 Nov.
SHOP_RETURN = (
    "Devolução da encomenda #1001",
    "Recebemos o seu pedido de devolução da encomenda #1001.\n"
    "Data de recolha: Dia útil seguinte",
)
PICKUP_DAY = date(2026, 11, 18)
CLOUD_MODEL = "gpt-oss:120b-cloud"
SECRET = "Rua Secreta 99"
REAL_RUN = AIWorker._async_run
PARSER_OUTDATED = ISSUE_PARSER_OUTDATED.format("ctt.pt")


@pytest.fixture(autouse=True)
async def lisbon(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Run the tests on 17 November 2026, in Lisbon."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Lisbon")


@pytest.fixture(autouse=True)
def remove_log_filter(hass: HomeAssistant) -> Iterator[None]:
    """Take the AI log filter off the global loggers after each test."""
    yield
    install = hass.data.pop(DATA_LOG_FILTER, None)
    if install is not None:
        for name in LOGGER_NAMES:
            logging.getLogger(name).removeFilter(install.log_filter)


@pytest.fixture(autouse=True)
def no_loop() -> Iterator[None]:
    """Replace the worker's loop by one that returns at once."""

    async def idle(self: AIWorker) -> None:
        return None

    with patch.object(AIWorker, "_async_run", idle):
        yield


@pytest.fixture(autouse=True)
def generate(fake_ai_task: types.ModuleType) -> AsyncMock:
    """Return the AI task's ``async_generate_data`` stand-in."""
    return fake_ai_task.async_generate_data


@pytest.fixture
async def client(hass: HomeAssistant) -> AsyncIterator[FakeMailClient]:
    """Return the mailbox, patched in for the whole test.

    The mailbox unloads before the hub at the end: a hub that unloads first
    reloads it, and the reloaded mailbox would wait for the hub on a frozen
    clock.
    """
    client = FakeMailClient()
    with patch_mail_clients(client):
        yield client
        for entry in hass.config_entries.async_loaded_entries(DOMAIN):
            if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_MAILBOX:
                await hass.config_entries.async_unload(entry.entry_id)


def ctt_message(
    text: str | None = UNREADABLE,
    *,
    number: int = 1,
    received: datetime = RECEIVED,
    subject: str | None = None,
) -> MailMessage:
    """Return the CTT e-mail with its own Message-ID and ``text`` as its body.

    ``text=None`` keeps the fixture's body, which the CTT parser reads.
    """
    changes: dict[str, Any] = {}
    if text is not None:
        changes.update(text=text, links=())
    if subject is not None:
        changes["subject"] = subject
    return dataclasses.replace(
        load_message(CTT),
        message_id=f"<ai-worker-{number}@mail.example.com>",
        provider_id=f"ctt-{number}",
        date=received,
        received=received,
        **changes,
    )


def shop_message(subject: str, text: str) -> MailMessage:
    """Return the example shop's e-mail with its subject and body replaced."""
    return dataclasses.replace(
        load_message("common/order_confirmation.eml"),
        subject=subject,
        text=text,
        links=(),
        date=RECEIVED,
        received=RECEIVED,
    )


def result(*, data: Any = None, **values: Any) -> FakeResult:
    """Return an AI task result: ``data``, or an answer with ``values``."""
    return FakeResult("conversation-1", answer(**values) if data is None else data)


async def async_setup(
    hass: HomeAssistant,
    client: FakeMailClient,
    *messages: MailMessage,
    mode: str = "suggest",
    model: str = LOCAL_MODEL,
    **options: Any,
) -> ParcelsEngine:
    """Load the hub with a local AI task and a mailbox holding ``messages``."""
    for message in messages:
        client.add(message)
    entity_id = add_ai_task(hass, model=model)
    hass.config.components.add("ai_task")
    hass.states.async_set(entity_id, "2026-11-17T09:00:00+00:00")
    add_hub(hass, ai_task_entity=entity_id, ai_mode=mode, **options)
    add_mailbox(hass)
    return await async_setup_parcels(hass)


def issue(hass: HomeAssistant, issue_id: str) -> ir.IssueEntry | None:
    """Return a repair issue of Parcels."""
    return ir.async_get(hass).async_get_issue(DOMAIN, issue_id)


# -- Answers ------------------------------------------------------------------


async def test_suggest_mode_offers_the_answer(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """In suggest mode the AI's reading waits under "Needs review"."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    record = engine.data.messages[message.hash]
    assert record.state is MessageState.QUEUED
    assert engine.ai.queue_size == 1
    generate.return_value = result(kind="in_transit")

    assert await engine.ai._async_step() == 0

    generate.assert_awaited_once()
    assert generate.await_args.kwargs["entity_id"] == engine.ai_entity
    assert record.state is MessageState.REVIEW
    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_SUGGESTION
    assert item.source is Source.AI
    assert item.suggestion is not None
    assert item.suggestion.kind is MailKind.IN_TRANSIT
    assert item.suggestion.tracking_numbers == (TRACKING,)
    # The answer passed; the checks only noted what they added.
    assert item.errors == ()
    assert item.notes == ("tracking_added_by_detector",)
    assert engine.ai.queue_size == 0
    assert not engine.data.parcels
    assert engine.ai.today()["calls"] == 1
    assert engine.ai.today()["suggested"] == 1
    assert engine.ai.status == STATUS_IDLE


async def test_queued_mail_gets_the_mailbox_owner_chosen_later(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An e-mail waiting for the AI is the mailbox's new owner's."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    (mailbox,) = (
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_MAILBOX
    )
    (entry,) = engine.ai.queue
    assert entry["review"]["owner"] == OWNER
    updates: list[None] = []
    async_dispatcher_connect(hass, SIGNAL_AI_UPDATED, lambda: updates.append(None))

    hass.config_entries.async_update_entry(
        mailbox, options={**mailbox.options, CONF_OWNER: OTHER_OWNER}
    )
    assert await hass.config_entries.async_reload(mailbox.entry_id)
    await hass.async_block_till_done()

    assert entry["review"]["owner"] == OTHER_OWNER
    assert updates
    generate.return_value = result(kind="in_transit")
    await engine.ai._async_step()
    (item,) = engine.data.review.values()
    assert item.owner == OTHER_OWNER
    assert engine.data.messages[message.hash].owners == (OTHER_OWNER,)


async def test_auto_mode_applies_a_trusted_answer(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """In auto mode a confident reading of a verified sender's e-mail is applied."""
    message = ctt_message()
    engine = await async_setup(hass, client, message, mode="auto")
    generate.return_value = result(kind="shipped")

    await engine.ai._async_step()

    assert engine.data.messages[message.hash].state is MessageState.APPLIED
    assert not engine.data.review
    (parcel,) = engine.data.parcels.values()
    origins = list(parcel.origins.values())
    assert [origin.source for origin in origins] == [Source.AI]
    assert [origin.tracking_number for origin in origins] == [TRACKING]
    assert engine.ai.today()["applied"] == 1


async def test_auto_mode_only_suggests_for_unverified_senders(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A shop that isn't on the allow-list only gets a suggestion, even in auto mode."""
    message = dataclasses.replace(
        load_message("common/order_confirmation.eml"), date=RECEIVED, received=RECEIVED
    )
    engine = await async_setup(hass, client, message, mode="auto")
    assert engine.ai.queue_size == 1
    generate.return_value = result(kind="order", order_numbers=["1001"])

    await engine.ai._async_step()

    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_SUGGESTION
    assert item.suggestion is not None
    assert item.suggestion.order_numbers == ("1001",)
    assert not engine.data.parcels
    assert engine.ai.today()["applied"] == 0


async def test_added_answers_raise_the_parser_repair(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Two e-mails of a week a known sender's parser missed raise its repair.

    In auto mode, once the AI's readings were added: they were about a parcel.
    """
    messages = [ctt_message(number=number) for number in (1, 2)]
    engine = await async_setup(hass, client, *messages, mode="auto")
    generate.return_value = result(kind="shipped")

    await engine.ai._async_step()
    assert issue(hass, PARSER_OUTDATED) is None
    await engine.ai._async_step()

    assert engine.ai.today()["applied"] == 2
    assert issue(hass, PARSER_OUTDATED) is not None


async def test_accepted_suggestions_raise_the_parser_repair(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """In suggest mode the AI's readings count once the user accepts them."""
    messages = [ctt_message(number=number) for number in (1, 2)]
    engine = await async_setup(hass, client, *messages)
    generate.return_value = result(kind="in_transit")
    for _ in messages:
        await engine.ai._async_step()
    assert len(engine.data.review) == 2
    assert issue(hass, PARSER_OUTDATED) is None

    for item in list(engine.data.review.values()):
        engine.review_accept(item.id)

    assert issue(hass, PARSER_OUTDATED) is not None


async def test_not_parcel_answers_dont_raise_the_parser_repair(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """E-mails the AI finds aren't about a parcel don't count."""
    messages = [
        ctt_message(
            "Temos novidades sobre a sua entrega. Consulte em breve.",
            number=number,
            subject="Informação sobre a entrega",
        )
        for number in (1, 2)
    ]
    engine = await async_setup(hass, client, *messages, mode="auto")
    generate.return_value = result(kind="not_parcel")
    for _ in messages:
        await engine.ai._async_step()

    assert len(engine.data.filtered) == 2
    assert issue(hass, PARSER_OUTDATED) is None
    assert not engine.data.engine.get("unparsed")


async def test_not_parcel_answer_is_filtered(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A confident "not about a parcel" moves the e-mail to the filtered list."""
    message = ctt_message(
        "Temos novidades sobre a sua entrega. Consulte em breve.",
        subject="Informação sobre a entrega",
    )
    engine = await async_setup(hass, client, message)
    assert engine.ai.queue_size == 1
    generate.return_value = result(kind="not_parcel")

    await engine.ai._async_step()

    assert engine.data.messages[message.hash].state is MessageState.FILTERED
    assert len(engine.data.filtered) == 1
    assert not engine.data.review
    assert engine.ai.today()["filtered"] == 1


async def test_not_parcel_answer_with_a_tracking_number_is_rejected(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """ "Not about a parcel" for an e-mail with a tracking number goes to review."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    generate.return_value = result(kind="not_parcel")

    await engine.ai._async_step()

    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_REJECTED
    assert item.source is Source.PARSER
    assert item.errors == ("not_parcel_has_tracking",)
    assert item.notes == ()
    assert not engine.data.filtered
    assert engine.ai.today()["rejected"] == 1


async def test_refund_answer_is_dropped_silently(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An e-mail the AI reads as a return, but that is about a refund, is dropped.

    It goes neither to review nor to the filtered list; it's only counted.
    """
    message = shop_message(
        "An update on order #1001",
        "Your refund will follow once the item arrives at our warehouse.",
    )
    engine = await async_setup(hass, client, message)
    assert engine.ai.queue_size == 1
    generate.return_value = result(kind="return", order_numbers=["1001"])

    await engine.ai._async_step()

    generate.assert_awaited_once()
    assert engine.data.messages[message.hash].state is MessageState.NOT_PARCEL
    assert not engine.data.parcels
    assert not engine.data.review
    assert not engine.data.filtered
    assert engine.ai.queue_size == 0
    assert engine.diagnostics()["refunds_dropped"] == 1


async def test_not_parcel_answer_about_a_refund_is_dropped_silently(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A refund the AI reads as "not about a parcel" isn't filtered, only counted."""
    message = shop_message(
        "An update on order #1001",
        "Your refund will follow once the item arrives at our warehouse.",
    )
    engine = await async_setup(hass, client, message)
    assert engine.ai.queue_size == 1
    generate.return_value = result(kind="not_parcel")

    await engine.ai._async_step()

    assert engine.data.messages[message.hash].state is MessageState.NOT_PARCEL
    assert not engine.data.filtered
    assert not engine.data.review
    assert engine.ai.today()["filtered"] == 0
    assert engine.diagnostics()["refunds_dropped"] == 1


async def test_queued_refund_is_dropped_without_the_ai(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A refund an earlier release queued is dropped when its turn comes."""
    message = shop_message(
        "Your refund for order #1001",
        "We have issued a refund of 19.99 EUR for order #1001.",
    )
    unread = ParseResult(parser="none", kind=MailKind.UNKNOWN, confidence=0.0)
    with patch("custom_components.parcels.engine.parse_message", return_value=unread):
        engine = await async_setup(hass, client, message)
    assert engine.ai.queue_size == 1

    await engine.ai._async_step()

    generate.assert_not_awaited()
    assert engine.data.messages[message.hash].state is MessageState.NOT_PARCEL
    assert not engine.data.review
    assert not engine.data.filtered
    assert engine.ai.queue_size == 0
    assert engine.diagnostics()["refunds_dropped"] == 1


async def test_reading_a_refund_with_the_ai_drops_it_once(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Asking the AI to read a refund again drops it, without counting it twice."""
    message = shop_message(
        "Your refund for order #1001",
        "We have issued a refund of 19.99 EUR for order #1001.",
    )
    engine = await async_setup(hass, client, message)
    record = engine.data.messages[message.hash]
    assert record.state is MessageState.NOT_PARCEL
    assert engine.diagnostics()["refunds_dropped"] == 1

    await engine.async_reprocess(message.hash, use_ai=True)

    assert engine.ai.queue_size == 0
    assert record.state is MessageState.NOT_PARCEL
    assert engine.diagnostics()["refunds_dropped"] == 1
    generate.assert_not_awaited()


async def test_shop_return_waits_under_review_without_the_ai(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """The AI doesn't read returns, not even when asked to read one again.

    An unknown shop's return waits under review with its pickup day.
    """
    message = shop_message(*SHOP_RETURN)
    engine = await async_setup(hass, client, message)
    assert engine.ai.queue_size == 0
    (first,) = engine.data.review.values()

    await engine.async_reprocess(message.hash, use_ai=True)

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 0
    assert engine.data.messages[message.hash].state is MessageState.REVIEW
    (item,) = engine.data.review.values()
    assert item.id != first.id
    assert item.reason == REASON_UNKNOWN_SENDER
    assert item.suggestion is not None
    assert item.suggestion.kind is MailKind.CUSTOMER_RETURN
    assert (item.suggestion.eta_start, item.suggestion.eta_end) == (PICKUP_DAY,) * 2
    assert not engine.data.parcels
    assert not engine.data.returns


async def test_queued_return_is_decided_without_the_ai(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A return an earlier release queued is decided by its parser's reading."""
    message = shop_message(*SHOP_RETURN)
    unread = ParseResult(parser="none", kind=MailKind.UNKNOWN, confidence=0.0)
    with patch("custom_components.parcels.engine.parse_message", return_value=unread):
        engine = await async_setup(hass, client, message)
    (entry,) = engine.ai.queue
    queued = ReviewItem.from_dict(entry["review"])

    await engine.ai._async_step()

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 0
    assert engine.data.messages[message.hash].state is MessageState.REVIEW
    (item,) = engine.data.review.values()
    assert item.reason == REASON_UNKNOWN_SENDER
    assert item.source is Source.PARSER
    assert (item.mailbox, item.owner) == (queued.mailbox, queued.owner)
    assert item.suggestion is not None
    assert item.suggestion.kind is MailKind.CUSTOMER_RETURN
    assert (item.suggestion.eta_start, item.suggestion.eta_end) == (PICKUP_DAY,) * 2
    assert not engine.data.returns


async def test_return_answer_keeps_the_pickup_day(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A return the AI reads waits under review with the e-mail's pickup day."""
    message = shop_message(
        "Atualização da encomenda #1001",
        "Devolução.\nData de recolha: Dia útil seguinte",
    )
    engine = await async_setup(hass, client, message)
    assert engine.ai.queue_size == 1
    generate.return_value = result(kind="return", order_numbers=["1001"])

    await engine.ai._async_step()

    generate.assert_awaited_once()
    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_SUGGESTION
    assert item.suggestion is not None
    assert item.suggestion.kind is MailKind.CUSTOMER_RETURN
    assert (item.suggestion.eta_start, item.suggestion.eta_end) == (PICKUP_DAY,) * 2
    assert not engine.data.returns


@pytest.mark.parametrize("mode", ["suggest", "auto"])
async def test_answer_gets_the_emails_details(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock, mode: str
) -> None:
    """An answer gets what the e-mail says besides the status, as parsers do."""
    message = ctt_message(
        "Olá, não o encontrámos. Nova tentativa amanhã.",
        subject=f"Não foi possível entregar o seu objeto {TRACKING}",
    )
    engine = await async_setup(hass, client, message, mode=mode)
    assert engine.ai.queue_size == 1
    generate.return_value = result(kind="attempted")

    await engine.ai._async_step()

    next_day = date(2026, 11, 18)
    if mode == "suggest":
        (item,) = engine.data.review.values()
        assert item.suggestion is not None
        assert item.suggestion.next_attempt == next_day
    else:
        (parcel,) = engine.data.parcels.values()
        assert parcel.state.status is ParcelStatus.ATTEMPTED
        assert parcel.state.next_attempt == next_day


async def test_unknown_answer_goes_to_review(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """When the AI can't tell either, the e-mail goes to review as unknown."""
    engine = await async_setup(hass, client, ctt_message())
    generate.return_value = result(kind="unknown")

    await engine.ai._async_step()

    (item,) = engine.data.review.values()
    assert item.reason == REASON_UNKNOWN_FORMAT
    assert engine.ai.today()["calls"] == 1


@pytest.mark.parametrize("mode", ["suggest", "auto"])
async def test_answer_failing_checks_is_offered_as_rejected(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock, mode: str
) -> None:
    """An answer that fails a check goes to review, with the values that passed."""
    engine = await async_setup(hass, client, ctt_message(), mode=mode)
    # A valid S10 number that isn't in the e-mail.
    generate.return_value = result(
        kind="in_transit", tracking_numbers=["RR123456785PT"]
    )

    await engine.ai._async_step()

    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_REJECTED
    assert item.source is Source.AI
    assert item.suggestion is not None
    assert item.suggestion.kind is MailKind.IN_TRANSIT
    assert "RR123456785PT" not in item.suggestion.tracking_numbers
    # Which checks failed, without the values; notes aren't failures.
    assert item.errors == ("tracking_not_in_email",)
    assert item.notes == ("tracking_added_by_detector",)
    assert not engine.data.parcels
    assert engine.ai.today()["rejected"] == 1
    assert engine.ai.today()["suggested"] == 0


async def test_unusable_answer_is_rejected(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An answer that isn't a mapping counts as a call and goes to review."""
    engine = await async_setup(hass, client, ctt_message())
    generate.return_value = result(data="not JSON")

    await engine.ai._async_step()

    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_REJECTED
    assert item.source is Source.PARSER
    assert item.errors == ("not_a_mapping",)
    assert engine.ai.today()["calls"] == 1
    assert engine.ai.today()["rejected"] == 1
    assert engine.ai.diagnostics()["last_error"] == "bad_output"


async def test_email_dropped_during_the_call_is_left_alone(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An e-mail dismissed while the AI reads it isn't put back."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    statuses: list[str] = []

    async def dismiss(*args: Any, **kwargs: Any) -> FakeResult:
        statuses.append(engine.ai.status)
        engine.ai.drop(message.hash)
        return result(kind="shipped")

    generate.side_effect = dismiss

    await engine.ai._async_step()

    assert statuses == [STATUS_BUSY]
    assert not engine.data.review
    assert engine.ai.queue_size == 0
    assert engine.ai.today()["calls"] == 1
    assert engine.ai.today()["suggested"] == 0


# -- Failures and limits ------------------------------------------------------


async def test_refused_ai_task_pauses_the_queue(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An AI task that may not read e-mail raises a repair and pauses the queue."""
    engine = await async_setup(hass, client, ctt_message(), model=CLOUD_MODEL)

    await engine.ai._async_step()

    generate.assert_not_awaited()
    refused = issue(hass, ISSUE_AI_REFUSED)
    assert refused is not None
    assert refused.translation_placeholders == {"reason": "cloud_model"}
    assert engine.data.ai["paused_until"] == IN_30_MINUTES
    assert engine.ai.status == STATUS_PAUSED
    assert engine.ai.queue_size == 1
    assert engine.ai.today()["calls"] == 0
    assert engine.ai.diagnostics()["last_error"] == "refused:cloud_model"
    assert await engine.ai._async_step() == 1800


async def test_unavailable_ai_task_pauses_without_a_call(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """While the AI task is unavailable the queue pauses; nothing is counted."""
    engine = await async_setup(hass, client, ctt_message())
    entity_id = engine.ai_entity
    assert entity_id is not None
    hass.states.async_set(entity_id, STATE_UNAVAILABLE)

    await engine.ai._async_step()

    generate.assert_not_awaited()
    assert issue(hass, ISSUE_AI_UNAVAILABLE) is not None
    assert engine.ai.status == STATUS_PAUSED
    (entry,) = engine.ai.queue
    assert entry["attempts"] == 0
    assert engine.ai.today()["calls"] == 0

    hass.states.async_set(entity_id, "2026-11-17T10:20:00+00:00")
    generate.return_value = result(kind="shipped")
    freezer.tick(timedelta(minutes=30))

    await engine.ai._async_step()

    assert issue(hass, ISSUE_AI_UNAVAILABLE) is None
    assert "paused_until" not in engine.data.ai
    assert engine.ai.queue_size == 0
    assert engine.ai.today()["suggested"] == 1


async def test_failed_call_is_retried_once(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A call that fails is tried again after 30 minutes, then goes to review."""
    engine = await async_setup(hass, client, ctt_message())
    generate.side_effect = RuntimeError(SECRET)

    await engine.ai._async_step()

    (entry,) = engine.ai.queue
    assert entry["attempts"] == 1
    assert entry["not_before"] == IN_30_MINUTES
    assert engine.ai.status == STATUS_PAUSED
    assert engine.ai.diagnostics()["queue_retrying"] == 1
    assert engine.ai.today()["calls"] == 1
    assert engine.ai.today()["failed"] == 1
    assert await engine.ai._async_step() == 1800

    freezer.tick(timedelta(minutes=30))
    await engine.ai._async_step()

    assert engine.ai.queue_size == 0
    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_UNAVAILABLE
    assert engine.ai.today()["calls"] == 2
    assert engine.ai.today()["failed"] == 2


async def test_timed_out_call_is_retried_without_a_pause(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A call that takes too long is tried again later; the queue keeps going.

    When the last try takes too long as well, the review item says so: the
    AI was there, but too slow for this e-mail.
    """
    engine = await async_setup(hass, client, ctt_message())
    generate.side_effect = TimeoutError

    await engine.ai._async_step()

    (entry,) = engine.ai.queue
    assert entry["attempts"] == 1
    assert entry["not_before"] == IN_30_MINUTES
    assert engine.ai.status == STATUS_IDLE
    assert issue(hass, ISSUE_AI_UNAVAILABLE) is None
    assert engine.ai.diagnostics()["last_error"] == "AITimeout"
    # Nothing is due before the retry.
    assert await engine.ai._async_step() == 1800

    freezer.tick(timedelta(minutes=30))
    await engine.ai._async_step()

    assert engine.ai.queue_size == 0
    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_TIMEOUT
    assert engine.ai.today()["failed"] == 2


async def test_daily_limit_stops_the_calls_until_midnight(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """After the daily limit nothing is sent until the next day."""
    engine = await async_setup(hass, client, ctt_message())
    engine.ai.today()["calls"] = AI_DAILY_LIMIT
    assert engine.ai.status == STATUS_LIMIT

    assert await engine.ai._async_step() == 3600

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 1

    freezer.move_to("2026-11-18 00:01:00+00:00")
    generate.return_value = result(kind="shipped")
    await engine.ai._async_step()

    generate.assert_awaited_once()
    assert engine.ai.today()["calls"] == 1
    assert set(engine.data.ai["stats"]) == {"2026-11-17", "2026-11-18"}


async def test_waiting_too_long_sends_the_email_to_review(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """An e-mail still queued after a day goes to review."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    freezer.tick(timedelta(days=1, minutes=1))

    assert await engine.ai._async_step() == 3600

    generate.assert_not_awaited()
    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_UNAVAILABLE
    assert engine.data.messages[message.hash].state is MessageState.REVIEW


async def test_turning_the_ai_off_releases_the_queue(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """With the AI off, queued e-mails go to review as the parser left them."""
    engine = await async_setup(hass, client, ctt_message())
    entity_id = engine.ai_entity
    assert entity_id is not None
    hass.states.async_set(entity_id, STATE_UNAVAILABLE)
    await engine.ai._async_step()
    assert issue(hass, ISSUE_AI_UNAVAILABLE) is not None
    (entry,) = engine.ai.queue
    reason = entry["review"]["reason"]

    hass.config_entries.async_update_entry(
        engine.entry, options={**engine.entry.options, CONF_AI_MODE: "off"}
    )
    await hass.async_block_till_done()
    assert engine.ai.status == STATUS_OFF

    assert await engine.ai._async_step() == 3600

    generate.assert_not_awaited()
    (item,) = engine.data.review.values()
    assert item.reason == reason
    assert item.source is Source.PARSER
    assert engine.ai.queue_size == 0
    assert issue(hass, ISSUE_AI_UNAVAILABLE) is None


# -- Queue order and downloads ------------------------------------------------


async def test_newest_email_goes_first(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """The queue sends the most recently received e-mail first."""
    older = ctt_message(number=1, received=RECEIVED - timedelta(hours=2))
    newer = ctt_message(number=2)
    engine = await async_setup(hass, client, older, newer)
    assert engine.ai.queue_size == 2
    generate.return_value = result(kind="shipped")

    await engine.ai._async_step()

    assert engine.data.messages[newer.hash].state is MessageState.REVIEW
    assert engine.data.messages[older.hash].state is MessageState.QUEUED


async def test_email_without_mailboxes_is_ignored(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An e-mail whose mailboxes were all removed leaves the queue."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    record = engine.data.messages[message.hash]
    record.refs.clear()

    assert await engine.ai._async_step() == 3600

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 0
    assert record.state is MessageState.IGNORED


async def test_email_handled_elsewhere_leaves_the_queue(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An e-mail that is no longer queued is dropped from the queue."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    record = engine.data.messages[message.hash]
    record.state = MessageState.DISMISSED

    assert await engine.ai._async_step() == 3600

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 0
    assert record.state is MessageState.DISMISSED


async def test_email_of_an_unloaded_mailbox_waits(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An e-mail waits while none of its mailboxes is loaded."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    record = engine.data.messages[message.hash]
    record.refs = {"unloaded_entry": message.provider_id}

    assert await engine.ai._async_step() == 3600

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 1
    assert record.state is MessageState.QUEUED


async def test_deleted_email_leaves_the_queue(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An e-mail deleted from the mailbox is dropped and ignored."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    client.delete(message.provider_id)

    assert await engine.ai._async_step() == 0

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 0
    assert engine.data.messages[message.hash].state is MessageState.IGNORED


async def test_download_error_retries_later(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A failed download is tried again after 30 minutes, without a call."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    client.fetch_errors[message.provider_id] = MailError("server busy")

    await engine.ai._async_step()

    generate.assert_not_awaited()
    (entry,) = engine.ai.queue
    assert entry["not_before"] == IN_30_MINUTES
    assert entry["attempts"] == 0
    assert await engine.ai._async_step() == 1800


async def test_email_the_parsers_fail_on_retries_later(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An e-mail the parsers fail on is tried again later; the queue goes on."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)

    with patch.object(
        ParcelsEngine, "async_parse", AsyncMock(side_effect=ValueError(SECRET))
    ):
        assert await engine.ai._async_step() == 0

    generate.assert_not_awaited()
    (entry,) = engine.ai.queue
    assert entry["not_before"] == IN_30_MINUTES
    assert entry["attempts"] == 0
    assert await engine.ai._async_step() == 1800
    assert "Couldn't read an e-mail from" in caplog.text
    assert SECRET not in caplog.text


async def test_email_a_parser_now_reads_skips_the_ai(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A queued e-mail that a parser now reads with confidence is applied."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    # The download now returns a body the CTT parser reads.
    client.add(dataclasses.replace(ctt_message(text=None), subject=message.subject))

    await engine.ai._async_step()

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 0
    assert engine.data.messages[message.hash].state is MessageState.APPLIED
    (parcel,) = engine.data.parcels.values()
    assert [o.source for o in parcel.origins.values()] == [Source.PARSER]


async def test_email_now_known_as_no_parcel_skips_the_ai(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A queued e-mail the parsers now know is no parcel news is left out."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    # The download is a survey naming a delivered parcel.
    client.add(
        ctt_message(
            f"Olá Alex,\nO objeto {TRACKING} foi entregue a 4 de novembro. "
            "Responda a 3 perguntas sobre a entrega.\n",
            subject="Como correu a sua entrega?",
        )
    )

    await engine.ai._async_step()

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 0
    assert engine.data.messages[message.hash].state is MessageState.NOT_PARCEL
    assert engine.data.parcels == {}
    assert engine.data.review == {}


async def test_survey_of_an_old_delivery_waits_in_review_not_for_the_ai(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A survey whose body names an old delivery is held back for review.

    The subject says no status; the body asks to answer questions about a
    delivery a week ago. The parsers' reading waits under "Needs review",
    and the local AI isn't asked: it would read the same delivery.
    """
    message = ctt_message(
        f"Olá Alex,\nO objeto {TRACKING} foi entregue a 10 de novembro. "
        "Responda a 3 perguntas sobre a entrega.\n",
        subject=f"Objeto {TRACKING}",
    )
    engine = await async_setup(hass, client, message)

    assert engine.ai.queue_size == 0
    generate.assert_not_awaited()
    assert engine.data.messages[message.hash].state is MessageState.REVIEW
    (item,) = engine.data.review.values()
    assert item.source is Source.PARSER
    assert item.suggestion is not None
    assert item.suggestion.kind is MailKind.DELIVERED
    assert item.suggestion.tracking_numbers == (TRACKING,)
    assert engine.data.parcels == {}


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(
            f"Olá Alex,\nO seu envio {TRACKING} foi aceite na Loja CTT Exemplo "
            "a 17/11/2026.\n",
            id="read",
        ),
        pytest.param(UNREADABLE, id="unread"),
    ],
)
async def test_receipt_with_a_status_waits_in_review_not_for_the_ai(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock, text: str
) -> None:
    """A posting receipt whose subject gives a status is held back for review.

    The receipt is for a parcel the user sends. What the parsers read, or
    nothing, waits under "Needs review", and the local AI isn't asked: it
    would add the parcel as one the user waits for.
    """
    message = ctt_message(text, subject="Recibo do seu envio \u2013 em trânsito")
    engine = await async_setup(hass, client, message)

    assert engine.ai.queue_size == 0
    generate.assert_not_awaited()
    assert engine.data.messages[message.hash].state is MessageState.REVIEW
    (item,) = engine.data.review.values()
    assert item.source is Source.PARSER
    assert engine.data.parcels == {}


async def test_pickup_that_gainsays_itself_waits_in_review_not_for_the_ai(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A pickup e-mail that says another parcel still waits is held for review.

    The subject says the parcel was collected; the body says one was and
    another still waits. Nothing is marked delivered: the waiting parcel is
    suggested as ready for pickup, and the local AI isn't asked, as it would
    read the same contradiction.
    """
    message = ctt_message(
        "Olá Alex,\nO objeto RR000984018PT foi levantado hoje às 08:12 no Ponto "
        f"CTT Papelaria Exemplo. O objeto {TRACKING} continua à sua espera no "
        "mesmo ponto.\n",
        subject="Levantou a sua encomenda \u2013 diga-nos o que achou",
    )
    engine = await async_setup(hass, client, message)

    assert engine.ai.queue_size == 0
    generate.assert_not_awaited()
    assert engine.data.messages[message.hash].state is MessageState.REVIEW
    (item,) = engine.data.review.values()
    assert item.source is Source.PARSER
    assert item.suggestion is not None
    assert item.suggestion.kind is MailKind.READY_FOR_PICKUP
    assert item.suggestion.tracking_numbers == (TRACKING,)
    assert engine.data.parcels == {}


async def test_gls_request_to_pay_waits_in_review_as_a_possible_scam(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """GLS says it never asks for payment online: such a request may be a scam.

    It waits under "Needs review" with its own reason, and the local AI
    isn't asked. Nothing in it holds the parcel at customs: accepted, it
    leaves the parcel in transit, as GLS's earlier e-mail said.
    """
    customs = load_message("carriers/gls_customs_pt.eml")
    number = "620853017469"
    on_its_way = dataclasses.replace(
        customs,
        message_id="<gls-transit@mail.example.com>",
        provider_id="gls-transit",
        subject=f"A sua encomenda GLS {number} está em trânsito",
        text=f"Olá,\nA sua encomenda {number} está em trânsito.\n",
        links=(),
        date=RECEIVED - timedelta(days=1),
        received=RECEIVED - timedelta(days=1),
    )
    request = dataclasses.replace(customs, date=RECEIVED, received=RECEIVED)
    engine = await async_setup(hass, client, on_its_way, request)

    (item,) = engine.data.review.values()
    assert item.message not in [entry["hash"] for entry in engine.ai.queue]
    generate.assert_not_awaited()
    assert item.reason == REASON_PAYMENT_REQUEST
    assert item.suggestion is not None
    assert item.suggestion.kind is MailKind.UNKNOWN
    assert item.suggestion.tracking_numbers == (number,)
    (parcel,) = engine.data.parcels.values()
    assert parcel.state.status is ParcelStatus.IN_TRANSIT

    (touched,) = engine.review_accept(item.id)

    state = engine.data.parcels[touched].state
    assert state.status is ParcelStatus.IN_TRANSIT
    assert state.customs is None


async def test_email_kept_for_a_retry_over_an_update_skips_the_ai(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """An e-mail kept for a retry is left out if the update knows it as no news.

    The AI failed before the update, so the e-mail waits 30 minutes in the
    stored queue. After the restart, the parsers read it as a survey, and the
    retry leaves it out without asking the AI.
    """
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    generate.side_effect = RuntimeError(SECRET)
    await engine.ai._async_step()
    (entry,) = engine.ai.queue
    assert entry["not_before"] == IN_30_MINUTES

    assert await hass.config_entries.async_reload(engine.entry.entry_id)
    await async_wait_for_mail(hass)
    engine = get_engine(hass)
    assert engine is not None
    (entry,) = engine.ai.queue
    assert entry["not_before"] == IN_30_MINUTES
    assert engine.data.messages[message.hash].state is MessageState.QUEUED
    # The update's parsers read the download as a survey.
    client.add(
        ctt_message(
            f"Olá Alex,\nO objeto {TRACKING} foi entregue a 4 de novembro. "
            "Responda a 3 perguntas sobre a entrega.\n",
            subject="Como correu a sua entrega?",
        )
    )
    assert await engine.ai._async_step() == 1800

    freezer.tick(timedelta(minutes=30))
    await engine.ai._async_step()

    assert generate.await_count == 1
    assert engine.ai.queue_size == 0
    assert engine.data.messages[message.hash].state is MessageState.NOT_PARCEL
    assert engine.data.parcels == {}
    assert engine.data.review == {}
    assert engine.ai.today()["calls"] == 1


async def test_reprocess_with_the_ai_reads_a_parsed_email(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Reprocessing with the AI sends an e-mail even when a parser reads it."""
    message = ctt_message(text=None)
    engine = await async_setup(hass, client, message)
    assert engine.data.messages[message.hash].state is MessageState.APPLIED

    await engine.async_reprocess(message.hash, use_ai=True)

    (entry,) = engine.ai.queue
    assert entry["forced"] is True
    assert engine.ai.diagnostics()["queue_forced"] == 1
    generate.return_value = result(kind="in_transit", tracking_numbers=[TRACKING])

    await engine.ai._async_step()

    generate.assert_awaited_once()
    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_SUGGESTION
    assert item.suggestion is not None
    assert item.suggestion.kind is MailKind.IN_TRANSIT


async def test_a_parcel_stays_while_the_ai_reads_its_email_again(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Asking the AI to read an e-mail again keeps its parcel meanwhile.

    In auto mode, the AI's reading updates the same parcel: it stays private.
    """
    message = ctt_message(text=None)
    engine = await async_setup(hass, client, message, mode="auto")
    ((parcel_id, parcel),) = engine.data.parcels.items()
    parcel.private = True

    await engine.async_reprocess(message.hash, use_ai=True)

    record = engine.data.messages[message.hash]
    assert record.state is MessageState.QUEUED
    assert list(engine.data.parcels) == [parcel_id]
    assert engine.data.parcels[parcel_id].state.tracking_number == TRACKING
    generate.return_value = result(kind="in_transit", tracking_numbers=[TRACKING])

    await engine.ai._async_step()

    generate.assert_awaited_once()
    assert record.state is MessageState.APPLIED
    (parcel,) = engine.data.parcels.values()
    assert parcel.id == parcel_id
    assert [o.source for o in parcel.origins.values()] == [Source.AI]
    assert parcel.private
    assert not record.shells


async def test_a_parcel_stays_when_the_ai_gives_up_on_its_email(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A parcel stays when the AI can't read its e-mail again.

    The e-mail waits under review; dismissing it keeps the parcel as well.
    """
    message = ctt_message(text=None)
    engine = await async_setup(hass, client, message)
    (parcel_id,) = engine.data.parcels
    await engine.async_reprocess(message.hash, use_ai=True)
    generate.side_effect = RuntimeError(SECRET)

    await engine.ai._async_step()
    freezer.tick(timedelta(minutes=30))
    await engine.ai._async_step()

    record = engine.data.messages[message.hash]
    assert record.state is MessageState.REVIEW
    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_UNAVAILABLE
    assert list(engine.data.parcels) == [parcel_id]

    engine.review_dismiss(item.id)

    assert record.state is MessageState.APPLIED
    assert list(engine.data.parcels) == [parcel_id]
    assert not record.shells


async def test_a_parcel_stays_while_its_email_read_again_waits_for_the_ai(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An e-mail read again that the parsers no longer read keeps its parcel.

    It waits for the AI; accepting the AI's suggestion updates that parcel.
    """
    message = ctt_message(text=None)
    engine = await async_setup(hass, client, message)
    (parcel_id,) = engine.data.parcels
    # The download now returns a body no parser reads.
    client.add(ctt_message())

    await engine.async_reprocess(message.hash)

    record = engine.data.messages[message.hash]
    assert record.state is MessageState.QUEUED
    assert list(engine.data.parcels) == [parcel_id]
    generate.return_value = result(kind="in_transit", tracking_numbers=[TRACKING])

    await engine.ai._async_step()

    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_SUGGESTION
    assert list(engine.data.parcels) == [parcel_id]
    assert engine.review_accept(item.id) == [parcel_id]
    assert list(engine.data.parcels) == [parcel_id]
    assert record.state is MessageState.APPLIED


async def test_ignoring_a_sender_drops_its_emails(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Ignoring a sender empties its queued e-mails and shadow candidates."""
    queued = ctt_message(number=1)
    parsed = ctt_message(text=None, number=2)
    engine = await async_setup(hass, client, queued, parsed)
    assert engine.ai.queue_size == 1
    assert engine.data.ai["shadow"] == [parsed.hash]

    assert engine.ignore_domain("notificacoes.ctt.pt") == "ctt.pt"

    assert engine.ai.queue_size == 0
    assert engine.data.ai["shadow"] == []
    assert engine.data.messages[queued.hash].state is MessageState.IGNORED
    assert await engine.ai._async_step() == 3600
    generate.assert_not_awaited()


# -- Shadow check -------------------------------------------------------------


@pytest.mark.parametrize(
    ("data", "counter"),
    [
        (
            answer(
                kind="in_transit",
                tracking_numbers=[TRACKING],
                eta_start="19/11/2026",
                eta_end="19/11/2026",
            ),
            "agree",
        ),
        (answer(kind="not_parcel"), "disagree"),
        ("not JSON", "disagree"),
    ],
)
async def test_shadow_check_compares_with_the_parser(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    data: Any,
    counter: str,
) -> None:
    """In suggest mode the AI also reads parsed e-mails; only agreement is kept."""
    message = ctt_message(text=None)
    engine = await async_setup(hass, client, message)
    assert engine.data.ai["shadow"] == [message.hash]
    generate.return_value = result(data=data)

    assert await engine.ai._async_step() == 0

    generate.assert_awaited_once()
    today = engine.ai.today()
    assert today[counter] == 1
    assert today["agree"] + today["disagree"] == 1
    assert today["shadow"] == 1
    assert today["calls"] == 1
    assert engine.data.ai["shadow"] == []
    assert engine.data.messages[message.hash].state is MessageState.APPLIED
    assert not engine.data.review
    (parcel,) = engine.data.parcels.values()
    assert [o.source for o in parcel.origins.values()] == [Source.PARSER]
    assert engine.ai.diagnostics()["agreement_rate"] == (
        1.0 if counter == "agree" else 0.0
    )


@pytest.mark.parametrize(
    ("model", "state", "repair"),
    [
        (CLOUD_MODEL, "2026-11-17T09:00:00+00:00", ISSUE_AI_REFUSED),
        (LOCAL_MODEL, STATE_UNAVAILABLE, ISSUE_AI_UNAVAILABLE),
    ],
)
async def test_shadow_check_pauses_when_the_ai_task_cant_be_used(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    model: str,
    state: str,
    repair: str,
) -> None:
    """A refused or unavailable AI task pauses the shadow check too."""
    engine = await async_setup(hass, client, ctt_message(text=None), model=model)
    entity_id = engine.ai_entity
    assert entity_id is not None
    hass.states.async_set(entity_id, state)

    await engine.ai._async_step()

    generate.assert_not_awaited()
    assert issue(hass, repair) is not None
    assert engine.ai.status == STATUS_PAUSED
    assert engine.ai.today()["shadow"] == 0


async def test_shadow_check_timeout_counts_no_result(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A shadow call that times out counts as a call, not as a disagreement."""
    engine = await async_setup(hass, client, ctt_message(text=None))
    generate.side_effect = TimeoutError

    await engine.ai._async_step()

    today = engine.ai.today()
    assert today["shadow"] == 1
    assert today["agree"] == today["disagree"] == 0
    assert engine.ai.diagnostics()["last_error"] == "AITimeout"
    assert engine.ai.status == STATUS_IDLE


async def test_shadow_check_skips_emails_it_cant_compare(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Deleted e-mails and e-mails that are no longer applied aren't compared."""
    deleted = ctt_message(text=None, number=1)
    dismissed = ctt_message(text=None, number=2)
    engine = await async_setup(hass, client, deleted, dismissed)
    assert engine.data.ai["shadow"] == [deleted.hash, dismissed.hash]
    client.delete(deleted.provider_id)
    engine.data.messages[dismissed.hash].state = MessageState.DISMISSED

    assert await engine.ai._async_step() == 0
    assert await engine.ai._async_step() == 0
    assert await engine.ai._async_step() == 3600

    generate.assert_not_awaited()
    assert engine.data.ai["shadow"] == []
    assert engine.ai.today()["shadow"] == 0


async def test_shadow_check_daily_limit(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """After the daily shadow limit the candidates wait for the next day."""
    message = ctt_message(text=None)
    engine = await async_setup(hass, client, message)
    engine.ai.today()["shadow"] = AI_SHADOW_DAILY_LIMIT

    assert await engine.ai._async_step() == 3600

    generate.assert_not_awaited()
    assert engine.data.ai["shadow"] == [message.hash]


async def test_shadow_candidates_only_in_suggest_mode(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """In auto mode parsed e-mails aren't offered for the shadow check."""
    engine = await async_setup(hass, client, ctt_message(text=None), mode="auto")

    assert not engine.data.ai.get("shadow")
    assert await engine.ai._async_step() == 3600
    generate.assert_not_awaited()


async def test_shadow_candidates_keep_the_latest_twenty(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """The shadow check keeps the 20 most recent candidates, without repeats."""
    engine = await async_setup(hass, client)

    for number in range(25):
        engine.ai.add_shadow_candidate(f"hash{number}")
    engine.ai.add_shadow_candidate("hash10")

    shadow = engine.data.ai["shadow"]
    assert len(shadow) == 20
    assert shadow[0] == "hash5"
    assert shadow[-1] == "hash10"
    assert shadow.count("hash10") == 1


# -- Filling in gaps ----------------------------------------------------------

# The CTT parser reads this e-mail, but not its date, which the AI may find.
NO_DATE = (
    "O seu objeto RR482915732PT, enviado por Exemplo Loja, já está em trânsito "
    "na rede CTT.\nN.º do objeto RR482915732PT\nEstado Em trânsito\n"
    "Será entregue, previsivelmente, a 20 do corrente mês."
)
FILLED = date(2026, 11, 20)


def dated(**values: Any) -> FakeResult:
    """Return the AI's answer for the e-mail without a date, with its date."""
    return result(
        kind="in_transit",
        tracking_numbers=[TRACKING],
        eta_start="2026-11-20",
        **values,
    )


async def test_fill_suggests_what_the_parser_missed(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """In suggest mode the date the AI found waits under review; Accept adds it."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    (parcel,) = engine.data.parcels.values()
    assert parcel.state.eta is None
    assert engine.data.messages[message.hash].state is MessageState.APPLIED
    assert engine.ai.queue_size == 1
    assert not engine.data.ai.get("shadow")
    generate.return_value = dated()

    await engine.ai._async_step()

    (item,) = engine.data.review.values()
    assert item.reason == REASON_AI_FILL
    assert item.fill
    assert item.source is Source.AI
    assert item.suggestion is not None
    assert item.suggestion.eta_start == FILLED
    assert item.suggestion.tracking_numbers == ()
    assert engine.data.messages[message.hash].state is MessageState.APPLIED
    assert engine.data.parcels[parcel.id].state.eta is None
    assert engine.ai.queue_size == 0
    today = engine.ai.today()
    assert today["fills"] == today["filled"] == today["calls"] == 1

    engine.review_accept(item.id)

    parcel = engine.data.parcels[parcel.id]
    eta = parcel.state.eta
    assert eta is not None
    assert eta.start == FILLED
    assert not parcel.state.ai_filled
    assert parcel.origins[fill_origin_id(message.hash)].confirmed
    assert not engine.data.review
    assert engine.data.messages[message.hash].state is MessageState.APPLIED


async def test_fill_lists_the_notes_on_the_answer(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A fill lists what the checks changed in the answer, with an older fill's.

    A newer fill of an e-mail replaces the older one and keeps what it found,
    so it keeps its notes too.
    """
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    (entry,) = engine.ai.queue
    older = dataclasses.replace(
        ReviewItem.from_dict(entry["review"]),
        id="r_older",
        reason=REASON_AI_FILL,
        source=Source.AI,
        suggestion=Suggestion(MailKind.IN_TRANSIT, items=("Caneca azul",)),
        fill=True,
        notes=("item_recommended",),
    )
    engine.data.review[older.id] = older
    # No tracking number: the checks add the e-mail's own.
    generate.return_value = result(kind="in_transit", eta_start="2026-11-20")

    await engine.ai._async_step()

    (item,) = engine.data.review.values()
    assert item.fill
    assert item.suggestion is not None
    assert item.suggestion.eta_start == FILLED
    assert item.suggestion.items == ("Caneca azul",)
    assert item.errors == ()
    assert item.notes == ("item_recommended", "tracking_added_by_detector")


async def test_fill_is_added_in_auto_mode(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """In auto mode the date is added at once, marked as the AI's."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message, mode="auto")
    generate.return_value = dated()

    await engine.ai._async_step()

    assert not engine.data.review
    (parcel,) = engine.data.parcels.values()
    state = parcel.state
    assert state.eta is not None
    assert state.eta.start == FILLED
    assert state.status is ParcelStatus.IN_TRANSIT
    assert state.ai_filled
    assert not state.ai
    assert parcel.origins[message_origin_id(message.hash, 0)].source is Source.PARSER
    assert engine.ai.today()["filled"] == 1
    assert engine.data.messages[message.hash].state is MessageState.APPLIED


async def test_dismissing_a_fill_keeps_the_email(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Dismissing what the AI found leaves the parsed e-mail as it was."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    generate.return_value = dated()
    await engine.ai._async_step()
    (item,) = engine.data.review.values()

    engine.review_dismiss(item.id)

    assert not engine.data.review
    assert engine.data.messages[message.hash].state is MessageState.APPLIED
    (parcel,) = engine.data.parcels.values()
    assert parcel.state.eta is None


async def test_trusting_the_sender_keeps_a_fill(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Trusting a sender doesn't read again an e-mail it already added.

    A sender Parcels knows is trusted by its domain, never from an e-mail.
    """
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    generate.return_value = dated()
    await engine.ai._async_step()
    (item,) = engine.data.review.values()

    engine.trust_domain(message.sender_domain)
    await hass.async_block_till_done()
    with pytest.raises(ServiceValidationError) as err:
        engine.review_trust_sender(item.id)

    assert err.value.translation_key == "known_sender"
    assert list(engine.data.review.values()) == [item]
    assert engine.ai.queue_size == 0
    assert engine.data.messages[message.hash].state is MessageState.APPLIED


async def test_ignoring_the_sender_drops_a_fill(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Ignoring a sender drops what the AI found, not the parcel it added."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    generate.return_value = dated()
    await engine.ai._async_step()

    engine.ignore_domain(message.sender_domain)

    assert not engine.data.review
    assert engine.data.messages[message.hash].state is MessageState.APPLIED
    assert len(engine.data.parcels) == 1


@pytest.mark.parametrize(
    "data",
    [
        "not JSON",
        answer(kind="not_parcel"),
        answer(kind="in_transit", tracking_numbers=[TRACKING]),
    ],
)
async def test_fill_without_an_answer_is_dropped(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock, data: Any
) -> None:
    """An answer that fills nothing leaves the parsed e-mail as it was."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    generate.return_value = result(data=data)

    await engine.ai._async_step()

    assert not engine.data.review
    assert engine.ai.queue_size == 0
    assert engine.ai.today()["filled"] == 0
    assert engine.data.messages[message.hash].state is MessageState.APPLIED


async def test_failed_fill_is_dropped_after_the_retry(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A fill that fails twice is dropped without a review item."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    generate.side_effect = RuntimeError(SECRET)

    await engine.ai._async_step()
    (entry,) = engine.ai.queue
    assert entry["attempts"] == 1
    freezer.tick(timedelta(minutes=30))
    await engine.ai._async_step()

    assert engine.ai.today()["fills"] == 2
    assert engine.ai.queue_size == 0
    assert not engine.data.review
    assert engine.data.messages[message.hash].state is MessageState.APPLIED


async def test_fill_of_an_email_now_known_as_no_parcel_drops_its_reading(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A fill whose e-mail the parsers now know is no parcel news undoes it.

    An earlier release read it, e.g. a survey, as news: its parcel goes.
    """
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    assert engine.data.parcels
    (entry,) = engine.ai.queue
    assert entry["fill"]
    client.add(
        ctt_message(
            f"Olá Alex,\nO objeto {TRACKING} foi entregue a 4 de novembro. "
            "Responda a 3 perguntas sobre a entrega.\n",
            subject="Como correu a sua entrega?",
        )
    )

    await engine.ai._async_step()

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 0
    assert engine.ai.today()["fills"] == 0
    assert engine.data.messages[message.hash].state is MessageState.NOT_PARCEL
    assert engine.data.parcels == {}
    assert engine.data.review == {}


async def test_fill_waits_for_unread_emails(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """E-mails no parser read go first, even when older."""
    unread = ctt_message(number=1, received=RECEIVED - timedelta(hours=1))
    engine = await async_setup(hass, client, unread, ctt_message(NO_DATE, number=2))
    assert engine.ai.queue_size == 2
    generate.return_value = result(kind="not_parcel")

    await engine.ai._async_step()

    (entry,) = engine.ai.queue
    assert entry["fill"]
    assert engine.ai.today()["fills"] == 0


async def test_fill_daily_limit(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """After the daily fill limit, fills wait for the next day."""
    engine = await async_setup(hass, client, ctt_message(NO_DATE))
    engine.ai.today()["fills"] = AI_FILL_DAILY_LIMIT

    assert await engine.ai._async_step() == 3600

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 1


async def test_turning_the_ai_off_drops_fills(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """With the AI off, queued fills go away without a review item."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    assert engine.ai.queue_size == 1

    hass.config_entries.async_update_entry(
        engine.entry, options={**engine.entry.options, CONF_AI_MODE: "off"}
    )
    await hass.async_block_till_done()
    await engine.ai._async_step()

    generate.assert_not_awaited()
    assert engine.ai.queue_size == 0
    assert not engine.data.review
    assert engine.data.messages[message.hash].state is MessageState.APPLIED


# -- Check again --------------------------------------------------------------

PARSED_DATE = (
    "O seu objeto RR482915732PT está em trânsito.\nEntrega prevista: 20-11-2026"
)


async def test_check_again_asks_the_ai_and_keeps_the_parcel(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Check again reads the e-mails again and asks the AI, past the daily
    fill limit; the parcel stays on the page meanwhile."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    (parcel,) = engine.data.parcels.values()
    engine.ai.drop(message.hash)
    engine.ai.today()["fills"] = AI_FILL_DAILY_LIMIT

    result = await engine.async_check_again(parcel.id)

    assert result == {"read": 1, "queued": 1, "gone": 0, "failed": 0}
    assert list(engine.data.parcels) == [parcel.id]
    (entry,) = engine.ai.queue
    assert entry["fill"]
    assert entry["forced"]
    generate.return_value = dated()

    await engine.ai._async_step()

    (item,) = engine.data.review.values()
    assert item.fill
    assert item.suggestion is not None
    assert item.suggestion.eta_start == FILLED
    assert engine.data.parcels[parcel.id].state.eta is None


async def test_check_again_takes_what_the_parser_now_reads(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """A date the parser now reads updates the same parcel."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    (parcel,) = engine.data.parcels.values()
    client.add(ctt_message(PARSED_DATE))

    result = await engine.async_check_again(parcel.id)

    assert result == {"read": 1, "queued": 0, "gone": 0, "failed": 0}
    assert list(engine.data.parcels) == [parcel.id]
    eta = engine.data.parcels[parcel.id].state.eta
    assert eta is not None
    assert eta.start == FILLED


async def test_check_again_keeps_what_the_user_confirmed(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """An e-mail accepted under review isn't read again over the user's choices."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    (parcel,) = engine.data.parcels.values()
    anchor = message_origin_id(message.hash, 0)
    parcel.origins[anchor] = dataclasses.replace(parcel.origins[anchor], confirmed=True)
    client.add(ctt_message(PARSED_DATE))

    result = await engine.async_check_again(parcel.id)

    assert result["read"] == 1
    assert engine.data.parcels[parcel.id].origins[anchor].confirmed
    assert engine.data.parcels[parcel.id].state.eta is None


@pytest.mark.parametrize("failure", ["deleted", "offline", "crash", "unreadable"])
async def test_check_again_counts_emails_it_cant_download(
    hass: HomeAssistant,
    client: FakeMailClient,
    caplog: pytest.LogCaptureFixture,
    failure: str,
) -> None:
    """E-mails deleted from the mailbox, or not downloaded or read, are counted."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    (parcel,) = engine.data.parcels.values()
    parse = ParcelsEngine.async_parse
    if failure == "deleted":
        client.delete(message.provider_id)
    elif failure == "offline":
        client.fetch_errors[message.provider_id] = MailError("offline")
    elif failure == "crash":
        client.fetch_errors[message.provider_id] = ValueError(SECRET)
    else:
        parse = AsyncMock(side_effect=ValueError(SECRET))

    with patch.object(ParcelsEngine, "async_parse", parse):
        result = await engine.async_check_again(parcel.id)

    assert result == {
        "read": 0,
        "queued": 0,
        "gone": int(failure == "deleted"),
        "failed": int(failure != "deleted"),
    }
    assert list(engine.data.parcels) == [parcel.id]
    assert SECRET not in caplog.text


async def test_check_again_unknown_parcel(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """A parcel that doesn't exist is a translated error."""
    engine = await async_setup(hass, client)

    with pytest.raises(ServiceValidationError):
        await engine.async_check_again("p_missing")


async def async_sync_again(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """Read the mailbox again and wait for what runs after it."""
    (mailbox,) = engine.mailboxes.values()
    assert mailbox.coordinator is not None
    await mailbox.coordinator.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_update_checks_open_parcels_once(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """After the update, the first mailbox sync checks open parcels without a
    date once, within the daily fill limit."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    # As an earlier release left it: nothing asked of the AI, nothing checked.
    engine.ai.drop(message.hash)
    del engine.data.engine[FILL_CHECK_KEY]

    await async_sync_again(hass, engine)

    (entry,) = engine.ai.queue
    assert entry["fill"]
    assert not entry["forced"]
    assert engine.data.engine[FILL_CHECK_KEY]
    engine.ai.drop(message.hash)

    await async_sync_again(hass, engine)

    assert not engine.ai.queue


async def test_update_check_waits_for_a_sync_that_works(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """While the mailbox can't be read, the check waits for the next sync."""
    message = ctt_message(NO_DATE)
    engine = await async_setup(hass, client, message)
    engine.ai.drop(message.hash)
    del engine.data.engine[FILL_CHECK_KEY]
    client.sync_error = MailError("offline")

    await async_sync_again(hass, engine)

    assert FILL_CHECK_KEY not in engine.data.engine
    assert not engine.ai.queue
    client.sync_error = None

    await async_sync_again(hass, engine)

    assert engine.data.engine[FILL_CHECK_KEY]
    (entry,) = engine.ai.queue
    assert entry["fill"]


async def test_update_reads_refused_emails_again(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """E-mails an earlier release refused for their mail server are read once
    more after the update."""
    refused = SenderVerdict(
        domain="ctt.pt", authenticated=False, known=True, reason="untrusted_authserv"
    )
    with patch("custom_components.parcels.engine.verify_sender", return_value=refused):
        engine = await async_setup(hass, client, ctt_message(None))
    (item,) = engine.data.review.values()
    assert item.reason == "untrusted_authserv"
    del engine.data.engine[FILL_CHECK_KEY]

    await async_sync_again(hass, engine)

    assert not engine.data.review
    (parcel,) = engine.data.parcels.values()
    assert parcel.state.tracking_number == TRACKING


async def test_new_install_has_nothing_to_check(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """A new install reads its e-mails once, without checking them again."""
    with patch.object(ParcelsEngine, "async_check_again") as check:
        engine = await async_setup(hass, client, ctt_message(NO_DATE))
        await hass.async_block_till_done(wait_background_tasks=True)

    check.assert_not_called()
    assert engine.data.engine[FILL_CHECK_KEY]


PAACK = "carriers/paack_on_the_way_pt.eml"
# The order ID in the Paack fixture.
PAACK_ID = "Wx4Hn8Tz3_1"


def paack_message(n: int = 1) -> MailMessage:
    """Return a Paack e-mail with its own Message-ID, received before NOW."""
    return dataclasses.replace(
        load_message(PAACK),
        message_id=f"<paack-{n}@mail.example.com>",
        provider_id=f"paack-{n}",
        date=RECEIVED,
        received=RECEIVED,
    )


async def async_rejected(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    message: MailMessage,
    *,
    reason: str = REASON_AI_REJECTED,
    carrier: str | None = "paack",
    checked: bool = False,
) -> ReviewItem:
    """Put an e-mail under review as an earlier release left it.

    Earlier releases couldn't read Paack's order IDs, so they failed the
    checks of the AI's reading, and the e-mail waited under review. Unless
    ``checked``, the check after the update hasn't run yet.
    """
    await hass.async_block_till_done(wait_background_tasks=True)
    now = dt_util.utcnow()
    engine.clear_outputs(message.hash, now)
    record = engine.data.messages[message.hash]
    record.shells = ()
    (mailbox,) = engine.mailboxes.values()
    item = engine.review_item(
        message,
        record,
        engine.verify(message),
        reason=reason,
        source=Source.AI,
        suggestion=Suggestion(kind=MailKind.IN_TRANSIT, carrier=carrier),
        mailbox=mailbox.entry_id,
        owner=None,
        now=now,
    )
    engine.add_review(item, record)
    if not checked:
        engine.data.engine.pop(PAACK_CHECK_KEY, None)
        engine.data.engine.pop(LEROYMERLIN_CHECK_KEY, None)
    return item


@pytest.mark.parametrize("carrier", ["paack", None])
async def test_update_reads_rejected_paack_emails_again(
    hass: HomeAssistant, client: FakeMailClient, carrier: str | None
) -> None:
    """After the update, Paack's e-mails whose AI reading was rejected are read
    once more, and what the parsers read now stays away from the AI."""
    message = paack_message()
    engine = await async_setup(hass, client, message)
    await async_rejected(hass, engine, message, carrier=carrier)

    await async_sync_again(hass, engine)

    assert not engine.data.review
    (parcel,) = engine.data.parcels.values()
    assert parcel.state.tracking_number == PAACK_ID
    assert parcel.state.carrier == "paack"
    assert engine.data.messages[message.hash].state is MessageState.APPLIED
    assert not engine.ai.queue
    assert not engine.data.ai.get("shadow")
    assert engine.data.engine[PAACK_CHECK_KEY]

    # Once only: an e-mail rejected again later stays under review.
    item = await async_rejected(hass, engine, message, carrier=carrier, checked=True)

    await async_sync_again(hass, engine)

    assert list(engine.data.review.values()) == [item]
    assert not engine.data.parcels


async def test_paack_check_waits_for_a_sync_that_works(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """While the mailbox can't be read, the check waits for the next sync."""
    message = paack_message()
    engine = await async_setup(hass, client, message)
    item = await async_rejected(hass, engine, message)
    client.sync_error = MailError("offline")

    await async_sync_again(hass, engine)

    assert PAACK_CHECK_KEY not in engine.data.engine
    assert list(engine.data.review.values()) == [item]
    client.sync_error = None

    await async_sync_again(hass, engine)

    assert engine.data.engine[PAACK_CHECK_KEY]
    assert not engine.data.review
    (parcel,) = engine.data.parcels.values()
    assert parcel.state.tracking_number == PAACK_ID


@pytest.mark.parametrize(("carrier", "read"), [("paack", True), ("ctt", False)])
async def test_paack_check_reads_only_paack_emails(
    hass: HomeAssistant, client: FakeMailClient, carrier: str, read: bool
) -> None:
    """Other carriers' e-mails aren't read again, and one offered as Paack's
    that the parsers still can't read stays under review as it was."""
    message = ctt_message()
    engine = await async_setup(hass, client, message)
    item = await async_rejected(hass, engine, message, carrier=carrier)
    client.fetches.clear()

    await async_sync_again(hass, engine)

    assert (message.provider_id in client.fetches) is read
    assert list(engine.data.review.values()) == [item]
    assert engine.data.messages[message.hash].state is MessageState.REVIEW
    assert not engine.ai.queue
    assert engine.data.engine[PAACK_CHECK_KEY]


async def test_paack_check_leaves_other_reviews(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """A Paack e-mail under review for another reason stays as it is."""
    message = paack_message()
    engine = await async_setup(hass, client, message)
    item = await async_rejected(hass, engine, message, reason=REASON_AI_SUGGESTION)
    client.fetches.clear()

    await async_sync_again(hass, engine)

    assert message.provider_id not in client.fetches
    assert list(engine.data.review.values()) == [item]
    assert engine.data.engine[PAACK_CHECK_KEY]


@pytest.mark.parametrize("deleted", [True, False])
async def test_paack_check_keeps_emails_it_cant_download(
    hass: HomeAssistant, client: FakeMailClient, deleted: bool
) -> None:
    """A Paack e-mail that's gone or can't be downloaded stays under review,
    and the check goes on with the next one."""
    missing, other = paack_message(1), paack_message(2)
    engine = await async_setup(hass, client, missing, other)
    item = await async_rejected(hass, engine, missing)
    await async_rejected(hass, engine, other)
    if deleted:
        client.delete(missing.provider_id)
    else:
        client.fetch_errors[missing.provider_id] = MailError("offline")

    await async_sync_again(hass, engine)

    assert list(engine.data.review.values()) == [item]
    (parcel,) = engine.data.parcels.values()
    assert parcel.state.tracking_number == PAACK_ID
    assert engine.data.engine[PAACK_CHECK_KEY]


async def test_paack_check_leaves_what_the_user_settled(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """An e-mail the user dismisses while the check reads it stays dismissed."""
    message = paack_message()
    engine = await async_setup(hass, client, message)
    item = await async_rejected(hass, engine, message)
    parse = engine.async_parse

    async def dismiss_meanwhile(*args: Any) -> Any:
        engine.review_dismiss(item.id)
        return await parse(*args)

    with patch.object(engine, "async_parse", dismiss_meanwhile):
        await async_sync_again(hass, engine)

    assert not engine.data.review
    assert not engine.data.parcels
    assert engine.data.messages[message.hash].state is MessageState.DISMISSED


async def test_paack_check_runs_after_the_fill_check(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """Updating from before both checks: the parcel the Paack check reads
    isn't sent to the local AI by the fill check."""
    message = paack_message()
    window = "Será entregue em 25 de novembro entre as 09:00 e as 13:00."
    assert window in message.text
    message = dataclasses.replace(message, text=message.text.replace(window, ""))
    engine = await async_setup(hass, client, message)
    await async_rejected(hass, engine, message)
    del engine.data.engine[FILL_CHECK_KEY]

    await async_sync_again(hass, engine)

    (parcel,) = engine.data.parcels.values()
    assert parcel.state.tracking_number == PAACK_ID
    assert parcel.state.eta is None
    assert not engine.ai.queue
    assert engine.data.engine[FILL_CHECK_KEY]
    assert engine.data.engine[PAACK_CHECK_KEY]


def leroy_merlin_message() -> MailMessage:
    """Return Leroy Merlin's e-mail about a parcel out for delivery."""
    return dataclasses.replace(
        load_message("leroymerlin/out_for_delivery_pt.eml"),
        date=RECEIVED,
        received=RECEIVED,
    )


async def test_update_reads_rejected_leroy_merlin_emails_again(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """After the update, Leroy Merlin's e-mails whose AI reading was rejected
    are read once more by its parser."""
    message = leroy_merlin_message()
    engine = await async_setup(hass, client, message)
    await async_rejected(hass, engine, message, carrier="gls")

    await async_sync_again(hass, engine)

    assert not engine.data.review
    (parcel,) = engine.data.parcels.values()
    assert parcel.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert (parcel.state.merchant, parcel.state.carrier) == ("Leroy Merlin", "gls")
    assert parcel.state.order_numbers == ("51800012",)
    assert parcel.state.seller == "Loja Exemplo (Exemplo Lda)"
    assert engine.data.messages[message.hash].state is MessageState.APPLIED
    assert not engine.ai.queue
    assert engine.data.engine[LEROYMERLIN_CHECK_KEY]


# -- Translations -------------------------------------------------------------

PT_ACCEPTED = "Objeto RR123456785PT aceite em LISBOA às 14:35"
PT_DELIVERED = "Objeto entregue ao destinatário"
EN_ARRIVED = "Arrived at the sorting center"
# What the stand-in model makes of each text it gets; others come back as sent.
TRANSLATIONS = {
    "Objeto {1} aceite em LISBOA às {2}": "Item {1} accepted in LISBOA at {2}",
    "Objeto entregue ao destinatário": "Item delivered to the recipient",
}


def tracked(engine: ParcelsEngine, *labels: str) -> str:
    """Add a parcel 17TRACK follows, its news in ``labels``; return its id."""
    now = dt_util.utcnow()
    origin = Origin(
        id="17track:RR123456785PT",
        source=Source.SEVENTEENTRACK,
        time=now - timedelta(hours=6),
        carrier="ctt",
        tracking_number="RR123456785PT",
    )
    events = [
        ParcelEvent(
            time=now - timedelta(hours=len(labels) - index),
            source=Source.SEVENTEENTRACK,
            status=ParcelStatus.IN_TRANSIT,
            label=label,
        )
        for index, label in enumerate(labels)
    ]
    applied = apply_contribution(
        engine.data, Contribution(origin=origin, events=events), now
    )
    engine.async_changed()
    assert applied.parcel_id is not None
    return applied.parcel_id


async def translating(_hass: HomeAssistant, **kwargs: Any) -> FakeResult:
    """Answer a batch as a model would: one translation per numbered text."""
    instructions = kwargs["instructions"]
    if TEXTS_BEGIN not in instructions:
        return result(kind="in_transit")
    body = instructions.split(TEXTS_BEGIN)[1].split(TEXTS_END)[0]
    data = {}
    for line in body.strip().splitlines():
        name, text = line.split(": ", 1)
        data[name] = TRANSLATIONS.get(text, text)
    return FakeResult("conversation-1", data)


def shown(engine: ParcelsEngine, parcel_id: str) -> dict[str, str | None]:
    """Return the trackers' texts the details show, with their translations."""
    rows = details(engine, engine.data.parcels[parcel_id], SYSTEM_VIEWER)["timeline"]
    return {row["label"]: row.get("translated") for row in rows if row["label"]}


async def test_trackers_news_is_translated_for_the_page(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Numbers and codes never reach the AI; the page shows the translation."""
    engine = await async_setup(hass, client, translate_events=True)
    parcel_id = tracked(engine, PT_ACCEPTED, PT_DELIVERED, EN_ARRIVED)
    generate.side_effect = translating

    assert await engine.ai._async_step() == 0

    generate.assert_awaited_once()
    call = generate.call_args.kwargs
    prompt = call["instructions"]
    assert prompt.splitlines()[0].endswith("into English.")
    assert "RR123456785PT" not in prompt
    assert "14:35" not in prompt
    # Already in English: not sent.
    assert EN_ARRIVED not in prompt
    assert call["structure"]({"t1": "a", "t2": "b"})
    assert shown(engine, parcel_id) == {
        PT_ACCEPTED: "Item RR123456785PT accepted in LISBOA at 14:35",
        PT_DELIVERED: "Item delivered to the recipient",
        EN_ARRIVED: None,
    }
    (parcel,) = snapshot(engine, SYSTEM_VIEWER)["parcels"]
    assert parcel["translated"] == 2
    # Entities, events and Assist keep the original.
    labels = {event.label for event in engine.data.parcels[parcel_id].events}
    assert {PT_ACCEPTED, PT_DELIVERED} <= labels

    # Nothing is left to translate.
    assert await engine.ai._async_step() > 0
    generate.assert_awaited_once()
    translations = engine.ai.diagnostics()["translations"]
    assert translations["cached"] == 2
    assert translations["totals"] == {
        "batches": 1,
        "translated": 2,
        "kept": 0,
        "rejected": 0,
        "failed": 0,
        "yielded": 0,
    }


async def test_translations_wait_for_emails(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """An e-mail due for the AI goes first; translations come after."""
    engine = await async_setup(hass, client, ctt_message(), translate_events=True)
    tracked(engine, PT_DELIVERED)
    generate.side_effect = translating

    assert await engine.ai._async_step() == 0
    assert engine.ai.queue_size == 0
    assert TEXTS_BEGIN not in generate.call_args.kwargs["instructions"]

    assert await engine.ai._async_step() == 0
    assert TEXTS_BEGIN in generate.call_args.kwargs["instructions"]
    assert generate.await_count == 2


async def test_an_email_doesnt_wait_for_a_running_translation(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """A batch is translating when an e-mail only the AI can read comes: the
    batch gives way at once, the e-mail goes first, and the batch comes again
    later, as if it hadn't run (#24)."""
    engine = await async_setup(hass, client, translate_events=True)
    parcel_id = tracked(engine, PT_DELIVERED)
    started = asyncio.Event()
    batches = 0

    async def answer(hass_: HomeAssistant, **kwargs: Any) -> FakeResult:
        nonlocal batches
        if TEXTS_BEGIN in kwargs["instructions"]:
            batches += 1
            if batches == 1:
                started.set()
                # A slow model: until the batch gives way.
                await asyncio.Event().wait()
        return await translating(hass_, **kwargs)

    generate.side_effect = answer
    step = hass.async_create_task(engine.ai._async_step())
    await started.wait()

    client.add(ctt_message())
    await async_sync_again(hass, engine)

    assert step.done()
    assert step.result() == 0
    assert engine.ai.queue_size == 1
    assert shown(engine, parcel_id) == {PT_DELIVERED: None}
    today = engine.ai.translate_today()
    assert (today["batches"], today["yielded"], today["failed"]) == (0, 1, 0)

    assert await engine.ai._async_step() == 0
    assert engine.ai.queue_size == 0
    assert await engine.ai._async_step() == 0
    assert shown(engine, parcel_id) == {PT_DELIVERED: "Item delivered to the recipient"}
    assert engine.ai.translate_today()["batches"] == 1


async def test_the_translation_cache_is_forgotten(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """Entries no page used for longer than parcels are kept go, and all of
    them once translations are turned off (#24)."""
    engine = await async_setup(hass, client, translate_events=True)
    parcel_id = tracked(engine, PT_DELIVERED)
    generate.side_effect = translating
    assert await engine.ai._async_step() == 0
    entries = engine.translator.entries
    assert len(entries) == 1
    entries["old"] = ["Antigo", "2026-07-01"]
    entries["legacy"] = "Texto de antes"
    now = dt_util.utcnow()

    assert engine.translator.prune(now, 90)

    assert set(entries) == {next(iter(engine.translator.entries)), "legacy"}
    assert "old" not in entries
    assert shown(engine, parcel_id) == {PT_DELIVERED: "Item delivered to the recipient"}
    hass.config_entries.async_update_entry(
        engine.entry, options={**engine.entry.options, "translate_events": False}
    )
    await hass.async_block_till_done()
    assert engine.data.translations == {}
    assert not engine.translator.prune(now, 90)
    assert engine.ai.diagnostics()["translations"]["paused"] is False


async def test_no_translation_unless_turned_on(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    engine = await async_setup(hass, client, mode="off", translate_events=False)
    parcel_id = tracked(engine, PT_DELIVERED)

    assert await engine.ai._async_step() > 0

    generate.assert_not_awaited()
    assert shown(engine, parcel_id) == {PT_DELIVERED: None}
    assert "translated" not in snapshot(engine, SYSTEM_VIEWER)["parcels"][0]


async def test_translating_doesnt_need_ai_reading_of_emails(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    """With the AI mode off, the AI task still translates when asked to."""
    engine = await async_setup(hass, client, mode="off", translate_events=True)
    parcel_id = tracked(engine, PT_DELIVERED)
    generate.side_effect = translating

    assert await engine.ai._async_step() == 0

    assert shown(engine, parcel_id) == {PT_DELIVERED: "Item delivered to the recipient"}


async def test_an_answer_that_fails_the_checks_keeps_the_original(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """And the text waits before it's tried again."""
    engine = await async_setup(hass, client, translate_events=True)
    parcel_id = tracked(engine, PT_DELIVERED)
    generate.return_value = result(data={"t1": "<b>Item delivered</b>"})

    assert await engine.ai._async_step() == 0
    assert shown(engine, parcel_id) == {PT_DELIVERED: None}
    assert await engine.ai._async_step() > 0
    generate.assert_awaited_once()

    freezer.tick(RETRY_AFTER + timedelta(minutes=1))
    generate.side_effect = translating
    assert await engine.ai._async_step() == 0
    assert shown(engine, parcel_id) == {PT_DELIVERED: "Item delivered to the recipient"}
    assert engine.ai.diagnostics()["translations"]["totals"]["rejected"] == 1


async def test_a_failing_or_refused_ai_task_pauses_translations(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    engine = await async_setup(hass, client, translate_events=True)
    tracked(engine, PT_DELIVERED)
    generate.side_effect = ServiceValidationError("down")

    assert await engine.ai._async_step() == 0
    assert await engine.ai._async_step() > 0
    generate.assert_awaited_once()
    assert engine.ai.diagnostics()["translations"]["paused"] is True
    assert engine.ai.diagnostics()["translations"]["totals"]["failed"] == 1


async def test_a_cloud_model_never_gets_a_text(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    engine = await async_setup(hass, client, model=CLOUD_MODEL, translate_events=True)
    tracked(engine, PT_DELIVERED)

    await engine.ai._async_step()
    await engine.ai._async_step()

    generate.assert_not_awaited()
    assert engine.ai.diagnostics()["translations"]["totals"]["failed"] == 1


async def test_translations_have_a_daily_limit(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    engine = await async_setup(hass, client, translate_events=True)
    tracked(engine, PT_DELIVERED)
    engine.ai.translate_today()["batches"] = TRANSLATE_DAILY_LIMIT

    assert await engine.ai._async_step() > 0

    generate.assert_not_awaited()


async def test_translations_follow_home_assistants_language(
    hass: HomeAssistant, client: FakeMailClient, generate: AsyncMock
) -> None:
    engine = await async_setup(hass, client, translate_events=True)
    hass.config.language = "de"
    tracked(engine, PT_DELIVERED, EN_ARRIVED)
    generate.side_effect = translating

    assert await engine.ai._async_step() == 0

    prompt = generate.call_args.kwargs["instructions"]
    assert prompt.splitlines()[0].endswith("into German.")
    assert "zugestellt" in prompt
    # English isn't German: sent too.
    assert EN_ARRIVED in prompt


# -- Diagnostics and counters -------------------------------------------------


async def test_diagnostics_report_timing_and_totals(
    hass: HomeAssistant,
    client: FakeMailClient,
    generate: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Diagnostics give the average call time and the totals, without e-mails."""
    engine = await async_setup(hass, client, ctt_message())

    async def slow(*args: Any, **kwargs: Any) -> FakeResult:
        freezer.tick(7)
        return result(kind="shipped")

    generate.side_effect = slow

    await engine.ai._async_step()

    diagnostics = engine.ai.diagnostics()
    assert diagnostics["average_seconds"] == 7.0
    assert diagnostics["totals"]["calls"] == 1
    assert diagnostics["totals"]["suggested"] == 1
    assert diagnostics["configured"] is True
    assert diagnostics["mode"] == "suggest"
    assert diagnostics["status"] == STATUS_IDLE
    assert diagnostics["queue"] == 0
    assert diagnostics["agreement_rate"] is None
    assert diagnostics["last_error"] is None
    assert SECRET not in str(diagnostics)
    assert "Consulte" not in str(diagnostics)


async def test_counters_keep_two_weeks(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """Counters older than 14 days are dropped and left out of the totals."""
    engine = await async_setup(hass, client)
    engine.data.ai["stats"] = {
        "2026-11-02": {"calls": 3, "agree": 3},
        "2026-11-03": {"calls": 4, "agree": 1, "disagree": 1},
    }
    engine.data.ai["timing"] = {
        "2026-11-02": {"calls": 3, "seconds": 90.0},
        "2026-11-03": {"calls": 4, "seconds": 20.0},
    }

    diagnostics = engine.ai.diagnostics()

    assert diagnostics["totals"]["calls"] == 4
    assert diagnostics["shadow_agree"] == 1
    assert diagnostics["shadow_disagree"] == 1
    assert diagnostics["agreement_rate"] == 0.5
    assert diagnostics["average_seconds"] == 5.0
    engine.ai.today()
    assert set(engine.data.ai["stats"]) == {"2026-11-03", "2026-11-17"}


async def test_page_shows_the_wait_for_the_ai(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """Administrators see how many e-mails wait for the AI, and about how long."""
    engine = await async_setup(
        hass, client, *(ctt_message(number=number) for number in (1, 2, 3))
    )
    assert engine.ai.queue_size == 3
    # No call has been timed yet.
    settings = settings_json(engine, SYSTEM_VIEWER)
    assert (settings["ai_queue"], settings["ai_queue_seconds"]) == (3, None)

    engine.data.ai["timing"] = {"2026-11-17": {"calls": 2, "seconds": 106.0}}
    settings = settings_json(engine, SYSTEM_VIEWER)
    assert (settings["ai_queue"], settings["ai_queue_seconds"]) == (3, 159)
    # The others don't see the review lists, so they don't see the queue either.
    settings = settings_json(engine, Viewer(is_admin=False))
    assert (settings["ai_queue"], settings["ai_queue_seconds"]) == (0, None)

    # While the AI is paused, nobody can tell how long it takes.
    engine.data.ai["paused_until"] = IN_30_MINUTES
    assert engine.ai.status == STATUS_PAUSED
    settings = settings_json(engine, SYSTEM_VIEWER)
    assert (settings["ai_queue"], settings["ai_queue_seconds"]) == (3, None)


async def test_damaged_stored_data_is_reset(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """Stored AI data of the wrong type is replaced by empty data."""
    engine = await async_setup(hass, client)
    engine.data.ai.update(queue="queue", shadow={}, stats=[], timing=None)

    diagnostics = engine.ai.diagnostics()

    assert diagnostics["queue"] == 0
    assert diagnostics["shadow_candidates"] == 0
    assert diagnostics["totals"]["calls"] == 0
    assert diagnostics["average_seconds"] is None
    assert engine.ai.today()["calls"] == 0
    assert isinstance(engine.data.ai["stats"], dict)


# -- Loop ---------------------------------------------------------------------


def test_error_location() -> None:
    """Errors are described by type and place only, never by their message."""

    def fail() -> None:
        raise RuntimeError(SECRET)

    with pytest.raises(RuntimeError) as raised:
        fail()

    assert error_location(raised.value).startswith("RuntimeError in fail:")
    assert SECRET not in error_location(raised.value)
    assert error_location(RuntimeError(SECRET)) == "RuntimeError"


async def test_start_drops_damaged_queue_entries(
    hass: HomeAssistant, client: FakeMailClient
) -> None:
    """Queue entries without a hash or review item are dropped at start."""
    engine = await async_setup(hass, client)
    valid = {"hash": "abc", "review": {}}
    engine.data.ai["queue"] = [valid, {"hash": 1, "review": {}}, {"hash": "x"}, "x"]

    engine.ai.async_start()
    await hass.async_block_till_done()

    assert engine.ai.queue == [valid]


async def test_loop_logs_failures_and_waits_for_a_wake(
    hass: HomeAssistant, client: FakeMailClient, caplog: pytest.LogCaptureFixture
) -> None:
    """A failing step is logged without details; the loop goes on when woken."""
    delays = [0.0, 3600.0]
    steps: list[float] = []

    async def step(self: AIWorker) -> float:
        if not steps:
            steps.append(-1.0)
            raise RuntimeError(SECRET)
        delay = delays.pop(0) if delays else 3600.0
        steps.append(delay)
        return delay

    async def settle() -> None:
        for _ in range(10):
            await asyncio.sleep(0)

    with (
        patch.object(AIWorker, "_async_run", REAL_RUN),
        patch.object(AIWorker, "_async_step", step),
    ):
        engine = await async_setup(hass, client)
        await settle()
        task = engine.ai._task
        assert task is not None
        assert not task.done()
        assert "The AI queue failed (RuntimeError in step:" in caplog.text
        assert SECRET not in caplog.text
        assert engine.ai.diagnostics()["running"] is True
        engine.ai.async_start()
        assert engine.ai._task is task

        engine.ai.wake()
        await settle()

        # A step that returns 0 runs the next one at once.
        assert steps[:3] == [-1.0, 0.0, 3600.0]
        count = len(steps)

        engine.ai.wake()
        await settle()

        # A step that returns an hour waits for the next wake.
        assert steps[count:] == [3600.0]
        assert DATA_LOG_FILTER in hass.data

        await engine.ai.async_stop()

    assert task.cancelled()
    assert engine.ai.diagnostics()["running"] is False
    # Stopping also takes the log filter off.
    assert DATA_LOG_FILTER not in hass.data
