"""Tests for loading, unloading and removing the Parcels entries."""

from __future__ import annotations

import asyncio
import dataclasses
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_component import DATA_INSTANCES
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    get_scheduled_timer_handles,
)

from custom_components.parcels.const import (
    CONF_OWNER,
    DOMAIN,
    EVENT_DELIVERED,
    EVENT_ETA_CHANGED,
    EVENT_PARCEL_ADDED,
    EVENT_STATUS_CHANGED,
    PERSISTENT_NOTIFICATION_ID,
    REASON_ORDER_NEWS,
    REASON_UNKNOWN_FORMAT,
    SIGNAL_DATA_UPDATED,
    VERSION,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.convert import result_contributions
from custom_components.parcels.dedup import (
    ORDER_FOLD_KEY,
    REASON_RELAY,
    REASON_SAME_MERCHANT,
    REASON_SAME_ORDER,
    REPAIR_KEY,
    REPAIR_VERSION,
    TYPED_JOIN_KEY,
    Contribution,
    apply_contribution,
    archive_parcel,
)
from custom_components.parcels.engine import (
    RELEASE_KEY,
    RELIST_KEY,
    TOLD_KEY,
    UNIGNORE_REREAD_KEY,
    ParcelsEngine,
    get_engine,
)
from custom_components.parcels.mail.errors import MailServerError
from custom_components.parcels.models import (
    MessageRecord,
    MessageState,
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    ReviewItem,
    Source,
)
from custom_components.parcels.notifier import Notifier
from custom_components.parcels.parsers.base import (
    Eta,
    MailMessage,
    ParsedShipment,
    ParseResult,
)
from custom_components.parcels.store import ParcelsStore
from custom_components.parcels.summary import delivered_today

from .common import (
    OTHER_ADDRESS,
    OTHER_OWNER,
    OWNER,
    FakeMailClient,
    add_hub,
    add_mailbox,
    async_setup_parcels,
    async_wait_for_mail,
    async_wait_reprocess,
    load_message,
    patch_mail_clients,
)
from .factories import at, contribution

NOW = "2026-11-17 10:00:00+00:00"
CTT_MAIL = "carriers/ctt_in_transit_pt.eml"
SHOP_MAIL = "common/small_shop_ctt.eml"
SHOP = "loja-exemplo.example"
THIRD_OWNER = "person.kim"


@pytest.fixture(autouse=True)
async def lisbon(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Run the tests on 17 November 2026, in Lisbon."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Lisbon")


async def test_setup_reads_mail(hass: HomeAssistant) -> None:
    """A mailbox reads its mail once the hub is loaded."""
    client = FakeMailClient()
    client.add("carriers/ctt_in_transit_pt.eml")
    client.add("common/newsletter.eml")
    # The mailbox loads first and waits for the hub.
    mailbox = add_mailbox(hass)
    hub = add_hub(hass)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)

    assert hub.state is ConfigEntryState.LOADED
    assert mailbox.state is ConfigEntryState.LOADED
    assert mailbox.runtime_data.client is client
    assert engine.mailboxes == {mailbox.entry_id: mailbox.runtime_data}
    numbers = [p.state.tracking_number for p in engine.data.parcels.values()]
    assert numbers == ["RR482915732PT"]
    # The newsletter isn't downloaded.
    assert client.fetches == ["ctt_in_transit_pt.eml"]
    assert engine.is_synced(mailbox.entry_id)
    assert engine.data.cursors[mailbox.entry_id] == {"round": 1}
    assert hass.states.get("sensor.parcels_in_transit").state == "1"


async def test_mailbox_waits_for_hub(hass: HomeAssistant) -> None:
    """Without a hub, a mailbox retries; adding the hub loads it."""
    client = FakeMailClient()
    mailbox = add_mailbox(hass)

    with patch_mail_clients(client):
        assert await hass.config_entries.async_setup(mailbox.entry_id) is False
        assert mailbox.state is ConfigEntryState.SETUP_RETRY
        assert mailbox.error_reason_translation_key == "hub_not_loaded"

        hub = add_hub(hass)
        assert await hass.config_entries.async_setup(hub.entry_id)
        await async_wait_for_mail(hass)

    assert hub.state is ConfigEntryState.LOADED
    assert mailbox.state is ConfigEntryState.LOADED


async def test_mailbox_gives_up_waiting(hass: HomeAssistant) -> None:
    """A mailbox stops waiting for a slow hub, and loads once the hub does."""
    assert await async_setup_component(hass, DOMAIN, {})
    hub = add_hub(hass)
    mailbox = add_mailbox(hass)
    entered = asyncio.Event()
    release = asyncio.Event()
    start = ParcelsEngine.async_start

    async def slow_start(engine: ParcelsEngine) -> None:
        entered.set()
        await release.wait()
        await start(engine)

    with (
        patch_mail_clients(FakeMailClient()),
        patch.object(ParcelsEngine, "async_start", slow_start),
    ):
        hub_setup = hass.async_create_task(
            hass.config_entries.async_setup(hub.entry_id)
        )
        await entered.wait()
        with patch("custom_components.parcels.HUB_WAIT", 0):
            assert not await hass.config_entries.async_setup(mailbox.entry_id)
        assert mailbox.state is ConfigEntryState.SETUP_RETRY
        assert hub.state is ConfigEntryState.SETUP_IN_PROGRESS

        release.set()
        assert await hub_setup
        # The hub retries the waiting mailbox at once.
        await async_wait_for_mail(hass)

    assert hub.state is ConfigEntryState.LOADED
    assert mailbox.state is ConfigEntryState.LOADED


async def test_hub_reload_reloads_mailboxes(hass: HomeAssistant) -> None:
    """After a hub reload, the mailbox feeds the new engine."""
    client = FakeMailClient()
    hub = add_hub(hass)
    mailbox = add_mailbox(hass)

    with patch_mail_clients(client):
        old = await async_setup_parcels(hass)
        assert await hass.config_entries.async_reload(hub.entry_id)
        await async_wait_for_mail(hass)
        new = get_engine(hass)

        assert new is not None
        assert new is not old
        assert not old.started
        assert mailbox.state is ConfigEntryState.LOADED
        assert mailbox.runtime_data.coordinator.engine is new
        assert new.mailboxes == {mailbox.entry_id: mailbox.runtime_data}

        client.add("carriers/ctt_in_transit_pt.eml")
        await new.async_refresh()
        await hass.async_block_till_done()

    assert len(new.data.parcels) == 1


@pytest.mark.parametrize("fails", ["building", "starting"])
async def test_a_failed_hub_setup_stops_its_engine(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture, fails: str
) -> None:
    """A hub setup that fails once its engine started stops that engine.

    The entities it set up go too, so the next setup runs the only engine and
    its entities read that engine.
    """
    engines: list[ParcelsEngine] = []

    def new_engine(*args: Any) -> ParcelsEngine:
        engines.append(ParcelsEngine(*args))
        return engines[-1]

    def new_notifier(*args: Any) -> Notifier:
        if fails == "building" and len(engines) == 1:
            raise RuntimeError("made-up failure")
        return Notifier(*args)

    real_start = Notifier.async_start

    async def start(notifier: Notifier) -> None:
        if fails == "starting" and len(engines) == 1:
            raise RuntimeError("made-up failure")
        await real_start(notifier)

    hub = add_hub(hass)
    with (
        patch("custom_components.parcels.ParcelsEngine", side_effect=new_engine),
        patch("custom_components.parcels.Notifier", side_effect=new_notifier),
        patch.object(Notifier, "async_start", autospec=True, side_effect=start),
    ):
        await async_setup_component(hass, DOMAIN, {})
        await hass.async_block_till_done()
        assert hub.state is ConfigEntryState.SETUP_ERROR

        assert await hass.config_entries.async_reload(hub.entry_id)
        await hass.async_block_till_done()

    assert hub.state is ConfigEntryState.LOADED
    first, second = engines
    assert not first.started
    assert second.started
    assert get_engine(hass) is second
    midnight_jobs = [
        handle
        for handle in get_scheduled_timer_handles(hass.loop)
        if not handle.cancelled() and "ParcelsEngine._async_midnight" in repr(handle)
    ]
    assert len(midnight_jobs) == 1
    sensor = hass.data[DATA_INSTANCES]["sensor"].get_entity("sensor.parcels_in_transit")
    assert sensor.engine is second
    assert "has already been setup" not in caplog.text


async def test_hub_options_apply_without_reload(hass: HomeAssistant) -> None:
    """Changing the hub options keeps the same engine."""
    hub = add_hub(hass)
    engine = await async_setup_parcels(hass)

    hass.config_entries.async_update_entry(
        hub, options={**hub.options, "collapse_threshold": 5}
    )
    await hass.async_block_till_done()

    assert get_engine(hass) is engine
    assert engine.started
    assert engine.options["collapse_threshold"] == 5


async def test_unload_stops_and_saves(hass: HomeAssistant) -> None:
    """Unloading the hub stops the engine and saves the data."""
    client = FakeMailClient()
    client.add("carriers/ctt_in_transit_pt.eml")
    hub = add_hub(hass)
    mailbox = add_mailbox(hass)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        # The mailbox reloads and gives up waiting at once.
        with patch("custom_components.parcels.HUB_WAIT", 0):
            assert await hass.config_entries.async_unload(hub.entry_id)
            await hass.async_block_till_done()

    assert hub.state is ConfigEntryState.NOT_LOADED
    assert not engine.started
    assert get_engine(hass) is None
    # The mailbox reloaded and now waits for the hub.
    assert mailbox.state is ConfigEntryState.SETUP_RETRY
    stored = await ParcelsStore(hass).async_load()
    assert [p.state.tracking_number for p in stored.parcels.values()] == [
        "RR482915732PT"
    ]


async def test_remove_mailbox_forgets_its_state(hass: HomeAssistant) -> None:
    """Removing a mailbox drops its cursor and e-mail references."""
    client = FakeMailClient()
    client.add("carriers/ctt_in_transit_pt.eml")
    add_hub(hass)
    mailbox = add_mailbox(hass)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        assert mailbox.entry_id in engine.data.cursors
        assert engine.data.engine["owners"] == {mailbox.entry_id: OWNER}

        assert await hass.config_entries.async_remove(mailbox.entry_id)
        await hass.async_block_till_done()

    assert mailbox.entry_id not in engine.data.cursors
    assert engine.data.engine["owners"] == {}
    assert not engine.is_synced(mailbox.entry_id)
    assert engine.mailboxes == {}
    assert all(not record.refs for record in engine.data.messages.values())
    # The parcel stays.
    assert len(engine.data.parcels) == 1


async def test_daily_job_forgets_unknown_mailboxes(hass: HomeAssistant) -> None:
    """The daily job drops what Parcels kept of mailboxes removed meanwhile."""
    client = FakeMailClient()
    add_hub(hass)
    mailbox = add_mailbox(hass)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        engine.data.engine["owners"]["removed-mailbox"] = OTHER_OWNER
        engine._async_daily(datetime.now(UTC))

    assert engine.data.engine["owners"] == {mailbox.entry_id: OWNER}


async def _set_owner(
    hass: HomeAssistant, mailbox: MockConfigEntry, owner: str | None
) -> None:
    """Choose a mailbox's owner in its options, which reloads it."""
    result = await hass.config_entries.options.async_init(mailbox.entry_id)
    user_input = {k: v for k, v in mailbox.options.items() if k != CONF_OWNER}
    if owner:
        user_input[CONF_OWNER] = owner
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await async_wait_for_mail(hass)


def _review(
    item_id: str, message: str, mailbox: str | None, owner: str | None
) -> ReviewItem:
    return ReviewItem(
        id=item_id,
        created=datetime.now(UTC),
        message=message,
        received=None,
        sender="Loja Exemplo <envios@loja-exemplo.pt>",
        sender_domain="loja-exemplo.pt",
        subject="A sua encomenda foi enviada",
        mailbox=mailbox,
        owner=owner,
        reason=REASON_UNKNOWN_FORMAT,
        authenticated=True,
        source=Source.PARSER,
    )


async def test_mailbox_owner_chosen_later_gets_mail_read_before(
    hass: HomeAssistant,
) -> None:
    """An owner chosen after the first sync gets the e-mails read before.

    Their parcels are the owner's, and so are the e-mails under Needs review.
    """
    client = FakeMailClient()
    client.add(CTT_MAIL)
    client.add(SHOP_MAIL)
    add_hub(hass)
    mailbox = add_mailbox(hass, owner=None)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        (parcel,) = engine.data.parcels.values()
        (item,) = engine.data.review.values()
        assert parcel.state.owners == ()
        assert item.owner is None
        assert engine.data.engine["owners"] == {mailbox.entry_id: ""}

        updates: list[None] = []
        unsubscribe = async_dispatcher_connect(
            hass, SIGNAL_DATA_UPDATED, lambda: updates.append(None)
        )
        await _set_owner(hass, mailbox, OWNER)
        unsubscribe()

        # The page, the entities and the notifier hear of it.
        assert updates
        assert [record.owners for record in engine.data.messages.values()] == [
            (OWNER,),
            (OWNER,),
        ]
        assert parcel.state.owners == (OWNER,)
        assert item.owner == OWNER
        assert engine.data.engine["owners"] == {mailbox.entry_id: OWNER}


@pytest.mark.parametrize(
    ("owner", "shared", "owners"),
    [
        (OTHER_OWNER, False, (OTHER_OWNER,)),
        (None, False, ()),
        # Another mailbox with the e-mail is still the former owner's.
        (OTHER_OWNER, True, (OWNER, OTHER_OWNER)),
        (None, True, (OWNER,)),
    ],
)
async def test_mailbox_owner_change_replaces_the_former_owner(
    hass: HomeAssistant, owner: str | None, shared: bool, owners: tuple[str, ...]
) -> None:
    """A mailbox's former owner leaves the e-mails it read, and their parcels.

    They stay where another mailbox with the same e-mail is still theirs.
    """
    clients = [FakeMailClient()]
    add_hub(hass)
    mailbox = add_mailbox(hass)
    if shared:
        clients.append(FakeMailClient(address=OTHER_ADDRESS))
        add_mailbox(hass, address=OTHER_ADDRESS)
    for client in clients:
        client.add(CTT_MAIL)

    with patch_mail_clients(*clients):
        engine = await async_setup_parcels(hass)
        (record,) = engine.data.messages.values()
        (parcel,) = engine.data.parcels.values()
        assert record.owners == (OWNER,)
        assert parcel.state.owners == (OWNER,)

        await _set_owner(hass, mailbox, owner)

    assert record.owners == owners
    assert parcel.state.owners == tuple(sorted(owners))
    assert engine.data.engine["owners"][mailbox.entry_id] == (owner or "")


async def test_mailbox_owner_change_keeps_the_owners_order(
    hass: HomeAssistant,
) -> None:
    """A mailbox's new owner takes the former owner's place on its e-mails."""
    first, second = FakeMailClient(), FakeMailClient(address=OTHER_ADDRESS)
    for client in (first, second):
        client.add(CTT_MAIL)
    add_hub(hass)
    mailbox = add_mailbox(hass)

    with patch_mail_clients(first, second):
        engine = await async_setup_parcels(hass)
        other = add_mailbox(hass, address=OTHER_ADDRESS, owner=OTHER_OWNER)
        assert await hass.config_entries.async_setup(other.entry_id)
        await async_wait_for_mail(hass)
        (record,) = engine.data.messages.values()
        assert record.owners == (OWNER, OTHER_OWNER)

        await _set_owner(hass, mailbox, THIRD_OWNER)
        assert record.owners == (THIRD_OWNER, OTHER_OWNER)

        await _set_owner(hass, other, None)
        assert record.owners == (THIRD_OWNER,)

    (parcel,) = engine.data.parcels.values()
    assert parcel.state.owners == (THIRD_OWNER,)


async def test_mailbox_owners_changed_while_the_hub_was_off(
    hass: HomeAssistant,
) -> None:
    """Owners chosen while the hub was off apply once it's back.

    Two mailboxes had the e-mail and the same owner: the first to apply its
    new owner takes the former one off, and the second finds it gone.
    """
    first, second = FakeMailClient(), FakeMailClient(address=OTHER_ADDRESS)
    for client in (first, second):
        client.add(CTT_MAIL)
    hub = add_hub(hass)
    mailbox = add_mailbox(hass)
    other = add_mailbox(hass, address=OTHER_ADDRESS)

    with patch_mail_clients(first, second):
        engine = await async_setup_parcels(hass)
        (record,) = engine.data.messages.values()
        assert record.owners == (OWNER,)
        with patch("custom_components.parcels.HUB_WAIT", 0):
            assert await hass.config_entries.async_unload(hub.entry_id)
            await hass.async_block_till_done()
            await _set_owner(hass, mailbox, THIRD_OWNER)
            await _set_owner(hass, other, OTHER_OWNER)
        assert other.state is ConfigEntryState.SETUP_RETRY

        assert await hass.config_entries.async_setup(hub.entry_id)
        await async_wait_for_mail(hass)
        engine = get_engine(hass)

    assert engine is not None
    assert mailbox.state is ConfigEntryState.LOADED
    assert other.state is ConfigEntryState.LOADED
    (record,) = engine.data.messages.values()
    assert sorted(record.owners) == [THIRD_OWNER, OTHER_OWNER]
    (parcel,) = engine.data.parcels.values()
    assert parcel.state.owners == (THIRD_OWNER, OTHER_OWNER)


async def test_mailbox_owner_change_reaches_its_reviews(
    hass: HomeAssistant,
) -> None:
    """Reviews of a mailbox and of its e-mails get their owner again.

    As when they were made: the e-mail's first owner, else the owner of the
    review's mailbox. Reviews of other e-mails stay as they are.
    """
    first, second = FakeMailClient(), FakeMailClient(address=OTHER_ADDRESS)
    add_hub(hass)
    mailbox = add_mailbox(hass)
    other = add_mailbox(hass, address=OTHER_ADDRESS, owner=OTHER_OWNER)
    mine, theirs, removed = mailbox.entry_id, other.entry_id, "removed-mailbox"

    with patch_mail_clients(first, second):
        engine = await async_setup_parcels(hass)
        data = engine.data
        for key, refs, owners in (
            # Also an owner through a mailbox removed since.
            ("m-first", (mine,), (OTHER_OWNER, OWNER)),
            ("m-both", (mine, theirs), (OWNER, OTHER_OWNER)),
            ("m-mine", (mine,), (OWNER,)),
            # Read by the other mailbox before it had an owner, and gone from
            # it since.
            ("m-gone", (mine,), (OWNER,)),
        ):
            data.messages[key] = MessageRecord(
                hash=key,
                seen=datetime.now(UTC),
                state=MessageState.REVIEW,
                refs=dict.fromkeys(refs, f"id-{key}"),
                owners=owners,
            )
        reviews = {
            "first": _review("first", "m-first", mine, OTHER_OWNER),
            "theirs": _review("theirs", "m-both", theirs, OWNER),
            "unknown": _review("unknown", "m-unknown", mine, OWNER),
            "removed": _review("removed", "m-mine", removed, OWNER),
            "gone": _review("gone", "m-gone", theirs, OWNER),
            "elsewhere": _review("elsewhere", "m-elsewhere", removed, OTHER_OWNER),
        }
        data.review.update(reviews)

        await _set_owner(hass, mailbox, THIRD_OWNER)
        assert {key: item.owner for key, item in reviews.items()} == {
            "first": OTHER_OWNER,
            "theirs": THIRD_OWNER,
            "unknown": THIRD_OWNER,
            "removed": THIRD_OWNER,
            "gone": THIRD_OWNER,
            "elsewhere": OTHER_OWNER,
        }

        await _set_owner(hass, mailbox, None)

    assert {key: item.owner for key, item in reviews.items()} == {
        "first": OTHER_OWNER,
        "theirs": OTHER_OWNER,
        "unknown": None,
        "removed": None,
        "gone": OTHER_OWNER,
        "elsewhere": OTHER_OWNER,
    }


async def test_mailbox_owner_gets_mail_that_failed_to_download(
    hass: HomeAssistant,
) -> None:
    """An e-mail that failed to download is the new owner's once it's read."""
    client = FakeMailClient()
    client.add(CTT_MAIL, provider_id="bad")
    client.add(SHOP_MAIL)
    client.fetch_errors["bad"] = MailServerError("HTTP 500")
    add_hub(hass)
    mailbox = add_mailbox(hass, owner=None)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        (record,) = (
            record
            for record in engine.data.messages.values()
            if record.state is MessageState.FAILED
        )
        assert not engine.data.parcels

        await _set_owner(hass, mailbox, OWNER)
        assert record.owners == (OWNER,)

        del client.fetch_errors["bad"]
        await engine.async_refresh()
        await hass.async_block_till_done()

    assert record.state is MessageState.APPLIED
    assert [p.state.owners for p in engine.data.parcels.values()] == [(OWNER,)]


async def test_upgrade_gives_mailbox_owner_the_mail_read_before(
    hass: HomeAssistant,
) -> None:
    """After an upgrade, a mailbox's owner gets the e-mails it read before.

    Earlier releases didn't keep which owner a mailbox gave its e-mails, so
    nobody is removed.
    """
    client = FakeMailClient()
    client.add(CTT_MAIL)
    add_hub(hass)
    mailbox = add_mailbox(hass)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        (record,) = engine.data.messages.values()
        (parcel,) = engine.data.parcels.values()
        # As earlier releases left an owner changed after the first sync.
        del engine.data.engine["owners"]
        record.owners = (OTHER_OWNER,)
        for origin in parcel.origins.values():
            origin.owners = (OTHER_OWNER,)
        parcel.touch(datetime.now(UTC))

        assert await hass.config_entries.async_reload(mailbox.entry_id)
        await async_wait_for_mail(hass)

    assert record.owners == (OTHER_OWNER, OWNER)
    assert parcel.state.owners == (OWNER, OTHER_OWNER)
    assert engine.data.engine["owners"] == {mailbox.entry_id: OWNER}


async def test_reload_without_owner_change_changes_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Reloading a mailbox or the hub leaves the owners and parcels alone.

    An owner that isn't the mailbox's doing stays too.
    """
    client = FakeMailClient()
    client.add(CTT_MAIL)
    hub = add_hub(hass)
    mailbox = add_mailbox(hass)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        (record,) = engine.data.messages.values()
        (parcel,) = engine.data.parcels.values()
        # E.g. from a mailbox removed since.
        record.owners = (OTHER_OWNER, OWNER)
        item = _review("kept", record.hash, mailbox.entry_id, OWNER)
        engine.data.review[item.id] = item
        updated = parcel.updated
        freezer.tick(timedelta(hours=1))

        assert await hass.config_entries.async_reload(mailbox.entry_id)
        await async_wait_for_mail(hass)
        assert record.owners == (OTHER_OWNER, OWNER)
        assert parcel.updated == updated
        assert item.owner == OWNER

        assert await hass.config_entries.async_reload(hub.entry_id)
        await async_wait_for_mail(hass)
        engine = get_engine(hass)

    assert engine is not None
    (record,) = engine.data.messages.values()
    (parcel,) = engine.data.parcels.values()
    assert record.owners == (OTHER_OWNER, OWNER)
    assert parcel.updated == updated
    assert engine.data.review["kept"].owner == OWNER


async def test_upgrade_without_mailbox_owner_changes_nothing(
    hass: HomeAssistant,
) -> None:
    """After an upgrade, a mailbox without owner leaves the owners alone."""
    client = FakeMailClient()
    client.add(CTT_MAIL)
    add_hub(hass)
    mailbox = add_mailbox(hass, owner=None)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        (record,) = engine.data.messages.values()
        (parcel,) = engine.data.parcels.values()
        item = _review("kept", "m-unknown", mailbox.entry_id, OTHER_OWNER)
        engine.data.review[item.id] = item
        # As earlier releases left an owner removed after the first sync.
        del engine.data.engine["owners"]
        record.owners = (OTHER_OWNER,)
        for origin in parcel.origins.values():
            origin.owners = (OTHER_OWNER,)
        parcel.touch(datetime.now(UTC))

        assert await hass.config_entries.async_reload(mailbox.entry_id)
        await async_wait_for_mail(hass)

    assert record.owners == (OTHER_OWNER,)
    assert parcel.state.owners == (OTHER_OWNER,)
    assert item.owner == OTHER_OWNER
    assert engine.data.engine["owners"] == {mailbox.entry_id: ""}


async def test_remove_hub_deletes_data(hass: HomeAssistant) -> None:
    """Removing the hub deletes the stored data, issues and notification."""
    client = FakeMailClient()
    client.add("carriers/ctt_in_transit_pt.eml")
    hub = add_hub(hass)
    mailbox = add_mailbox(hass)

    with patch_mail_clients(client):
        await async_setup_parcels(hass)
        ir.async_create_issue(
            hass,
            DOMAIN,
            "ai_unavailable",
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="ai_unavailable",
        )
        persistent_notification.async_create(
            hass, "Deliveries today", notification_id=PERSISTENT_NOTIFICATION_ID
        )

        assert await hass.config_entries.async_remove(hub.entry_id)
        await hass.async_block_till_done()

    # The mailbox stops waiting as soon as the hub is gone.
    assert mailbox.state is ConfigEntryState.SETUP_RETRY
    assert ir.async_get(hass).async_get_issue(DOMAIN, "ai_unavailable") is None
    assert (
        PERSISTENT_NOTIFICATION_ID
        not in persistent_notification._async_get_or_create_notifications(hass)
    )
    stored = await ParcelsStore(hass).async_load()
    assert stored.parcels == {}


def _damaged_notifier_state(day: str) -> dict[str, Any]:
    """The notifier's stored state with a well-formed but impossible time."""
    return {
        "version": 1,
        "days": {
            day: {
                "board": [],
                "activities": {
                    "device-1": {
                        "p_1": {"tag": "parcel-1", "started": f"{day[:5]}13-02T08:00"}
                    }
                },
            }
        },
    }


@pytest.mark.parametrize("day", ["2026-11-02", "2026-11-17"])
async def test_hub_starts_with_damaged_stored_data(
    hass: HomeAssistant, hass_storage: dict[str, Any], day: str
) -> None:
    """A damaged entry or time is skipped and counted; the hub still starts."""
    data = ParcelsData()
    parcel_id = apply_contribution(
        data, contribution("msg:a#0", carrier="dpd", number="05212345678901"), at()
    ).parcel_id
    stored = data.as_dict()
    stored["parcels"].append(None)
    stored["engine"] = {"notifier": _damaged_notifier_state(day)}
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": stored,
    }
    hub = add_hub(hass)

    engine = await async_setup_parcels(hass)

    assert hub.state is ConfigEntryState.LOADED
    assert list(engine.data.parcels) == [parcel_id]
    assert engine.diagnostics()["damaged"] == {"engine": 1, "parcels": 1}


async def test_start_repairs_stored_parcels_once(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """Parcels an earlier release stored are fixed once, without reading mail."""
    data = ParcelsData()
    when = datetime(2026, 11, 16, 9, tzinfo=UTC)
    # What 0.1.0 stored for Amazon's e-mail without a carrier number.
    parcel_id = apply_contribution(
        data,
        contribution(
            "msg:amazon#0",
            time=when,
            carrier="amazon",
            merchant="Amazon.es",
            orders=["171-0000001-0000001"],
            eta=Eta(start=date(2026, 11, 19), end=date(2026, 11, 19)),
            label="amazon.es",
        ),
        when,
    ).parcel_id
    assert parcel_id is not None
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    hub = add_hub(hass)

    engine = await async_setup_parcels(hass)

    parcel = engine.data.parcels[parcel_id]
    assert parcel.state.carrier is None
    assert parcel.state.merchant == "Amazon"
    assert engine.data.engine[REPAIR_KEY] == REPAIR_VERSION

    with patch("custom_components.parcels.engine.repair_store") as repair:
        assert await hass.config_entries.async_reload(hub.entry_id)
        await hass.async_block_till_done()

    repair.assert_not_called()
    engine = get_engine(hass)
    assert engine is not None
    assert engine.data.parcels[parcel_id].state.carrier is None


async def test_start_repairs_again_for_newer_rules(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """A store an earlier repair fixed is repaired again when rules were added."""
    data = ParcelsData()
    # What 0.1.1's repair left.
    data.engine[REPAIR_KEY] = 1
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    add_hub(hass)

    with patch(
        "custom_components.parcels.engine.repair_store", return_value=set()
    ) as repair:
        engine = await async_setup_parcels(hass)

    repair.assert_called_once()
    # Only the rules added since run again.
    assert repair.call_args.kwargs["since"] == 1
    assert engine.data.engine[REPAIR_KEY] == REPAIR_VERSION


async def test_start_forgets_an_unproven_amazon_carrier(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """A store 0.1.7 repaired loses the carriers Amazon never proved.

    The local AI and the Parcel app named Amazon without one of its numbers;
    what a parser read stays.
    """
    data = ParcelsData()
    data.engine[REPAIR_KEY] = 3
    when = datetime(2026, 11, 16, 9, tzinfo=UTC)
    parcels: dict[Source, str] = {}
    for day, source, origin_id, label in (
        (19, Source.AI, "msg:ai#0", "amazon.es"),
        (20, Source.PARCELAPP, "pa:171-0000020-0000001", "Parcel app"),
        (21, Source.PARSER, "msg:parser#0", "amazon.es"),
    ):
        parcel_id = apply_contribution(
            data,
            contribution(
                origin_id,
                time=when,
                carrier="amazon",
                merchant="Amazon.es",
                orders=[f"171-00000{day}-0000001"],
                eta=Eta(start=date(2026, 11, day), end=date(2026, 11, day)),
                source=source,
                label=label,
            ),
            when,
        ).parcel_id
        assert parcel_id is not None
        parcels[source] = parcel_id
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    add_hub(hass)

    engine = await async_setup_parcels(hass)

    carriers = {
        source: engine.data.parcels[parcel_id].state.carrier
        for source, parcel_id in parcels.items()
    }
    assert carriers == {
        Source.AI: None,
        Source.PARCELAPP: None,
        Source.PARSER: "amazon",
    }
    assert engine.data.engine[REPAIR_KEY] == REPAIR_VERSION
    assert engine.diagnostics()["amazon_carrier_repaired"] == {
        "origins": 2,
        "senders": 0,
        "answers": 0,
    }
    assert engine.diagnostics()["placeholder_items_repaired"] == {
        "parcels": 0,
        "answers": 0,
    }
    assert engine.diagnostics()["fragment_items_repaired"] == {
        "parcels": 0,
        "answers": 0,
    }


async def test_start_folds_late_order_mail_once(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """The parcel an order's late e-mail made joins the order's parcel, once."""
    data = ParcelsData()
    order = "405-7777777-0000001"
    parcels = []
    for origin, kind, when in (
        ("msg:o#0", MailKind.ORDER, at()),
        ("msg:d#0", MailKind.DELIVERED, at(days=3)),
    ):
        parcels.append(
            apply_contribution(
                data,
                dataclasses.replace(
                    contribution(
                        origin,
                        kind=kind,
                        time=when,
                        merchant="Amazon.es",
                        orders=[order],
                        carrier="ctt" if kind is MailKind.DELIVERED else None,
                        number="RR123456785PT" if kind is MailKind.DELIVERED else None,
                    ),
                    order_placed=when if kind is MailKind.ORDER else None,
                ),
                when,
            ).parcel_id
        )
    parcel_id = parcels[0]
    assert parcel_id is not None
    assert parcels == [parcel_id, parcel_id]
    archive_parcel(data, parcel_id, at(days=10))
    # What 0.1.15 made of the order's e-mail a few days later.
    late = at(days=13)
    alone = ParcelsData()
    stray = apply_contribution(
        alone,
        dataclasses.replace(
            contribution(
                "msg:late#0",
                kind=MailKind.ORDER,
                time=late,
                merchant="Amazon.es",
                orders=[order],
            ),
            order_placed=late,
        ),
        late,
    ).parcel_id
    assert stray is not None
    data.parcels[stray] = alone.parcels[stray]
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    hub = add_hub(hass)

    engine = await async_setup_parcels(hass)

    assert set(engine.data.parcels) == {parcel_id}
    parcel = engine.data.parcels[parcel_id]
    assert "msg:late#0" in parcel.origins
    assert parcel.archived == at(days=10)
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert engine.data.engine[ORDER_FOLD_KEY] == 1
    assert engine.diagnostics()["order_fold"] == 1

    with patch("custom_components.parcels.engine.fold_known_orders") as fold:
        assert await hass.config_entries.async_reload(hub.entry_id)
        await hass.async_block_till_done()

    fold.assert_not_called()


async def test_start_joins_a_typed_parcel_left_apart_quietly(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """A parcel an earlier release left apart joins the order's as it starts.

    It's a change made once after the update: it fires no events, though the
    status it gives the order's parcel is less than a day old.
    """
    now = datetime.fromisoformat(NOW)
    order, shop = "001234567890", "Loja Exemplo"
    data = ParcelsData()
    data.engine[REPAIR_KEY] = REPAIR_VERSION
    ordered = now - timedelta(hours=3)
    parcel_id = apply_contribution(
        data,
        dataclasses.replace(
            contribution(
                "msg:shop#0",
                kind=MailKind.ORDER,
                time=ordered,
                merchant=shop,
                orders=[order],
            ),
            order_placed=ordered,
        ),
        ordered,
    ).parcel_id
    assert parcel_id is not None
    # What releases before 0.1.26 made of the number typed an hour ago.
    typed_at = now - timedelta(hours=1)
    origin = Origin(
        id="man:p_typed",
        source=Source.MANUAL,
        time=typed_at,
        tracking_number=order,
        merchant=shop,
        owners=(OWNER,),
        confirmed=True,
    )
    alone = ParcelsData()
    typed_id = apply_contribution(
        alone,
        Contribution(
            origin=origin,
            events=[
                ParcelEvent(
                    time=typed_at,
                    source=Source.MANUAL,
                    origin=origin.id,
                    status=ParcelStatus.SHIPPED,
                    kind=MailKind.SHIPPED,
                )
            ],
        ),
        typed_at,
    ).parcel_id
    assert typed_id is not None
    data.parcels[typed_id] = alone.parcels[typed_id]
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    hub = add_hub(hass)
    fired: list[str] = []
    for event_type in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED):
        hass.bus.async_listen(event_type, lambda event: fired.append(event.event_type))

    engine = await async_setup_parcels(hass)
    await hass.async_block_till_done()

    assert list(engine.data.parcels) == [parcel_id]
    parcel = engine.data.parcels[parcel_id]
    assert parcel.state.status is ParcelStatus.SHIPPED
    assert parcel.auto_merged is not None
    assert fired == []
    assert engine.data.engine[TYPED_JOIN_KEY] == 1
    assert engine.diagnostics()["typed_join"] == 1

    with patch("custom_components.parcels.engine.join_typed_parcels") as join:
        assert await hass.config_entries.async_reload(hub.entry_id)
        await hass.async_block_till_done()

    join.assert_not_called()


@pytest.mark.parametrize(
    ("repaired", "joined"),
    [(4, True), (REPAIR_VERSION, False)],
    ids=["0.1.23", "0.1.24"],
)
async def test_start_joins_an_old_delivery_to_the_package_open_then(
    hass: HomeAssistant, hass_storage: dict[str, Any], repaired: int, joined: bool
) -> None:
    """The repair of a 0.1.23 store joins a delivery it left apart, quietly.

    The order's first package was already delivered when the shop's
    "delivered" e-mail, which names only the order, came: it's the second
    package's, which it doesn't close (#39). Reconciling looks at the last 30
    days only; the repair looks at every order, once, so a store 0.1.24
    repaired keeps it apart.
    """
    now = datetime.fromisoformat(NOW)
    order, shop = "001234567890", "Loja Exemplo"
    data = ParcelsData()
    data.engine[REPAIR_KEY] = repaired
    mails = [
        contribution(
            "msg:one#0",
            time=now - timedelta(days=45),
            carrier="ctt",
            number="RR482915732PT",
            merchant=shop,
            orders=[order],
        ),
        contribution(
            "msg:one-done#0",
            kind=MailKind.DELIVERED,
            time=now - timedelta(days=43),
            carrier="ctt",
            number="RR482915732PT",
            merchant=shop,
            orders=[order],
        ),
        contribution(
            "msg:two#0",
            time=now - timedelta(days=42),
            carrier="ctt",
            number="RR123456785PT",
            merchant=shop,
            orders=[order],
        ),
    ]
    ids = [apply_contribution(data, mail, mail.origin.time).parcel_id for mail in mails]
    first, second = ids[0], ids[2]
    assert ids[1] == first
    assert second not in (None, first)
    # What 0.1.23 made of the shop's "delivered" e-mail.
    delivered = now - timedelta(days=40)
    alone = ParcelsData()
    apart = apply_contribution(
        alone,
        contribution(
            "msg:done#0",
            kind=MailKind.DELIVERED,
            time=delivered,
            merchant=shop,
            orders=[order],
        ),
        delivered,
    ).parcel_id
    assert apart is not None
    data.parcels[apart] = alone.parcels[apart]
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    add_hub(hass)
    fired: list[str] = []
    for event_type in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED):
        hass.bus.async_listen(event_type, lambda event: fired.append(event.event_type))

    engine = await async_setup_parcels(hass)
    await hass.async_block_till_done()

    parcels = engine.data.parcels
    assert parcels[first].state.status is ParcelStatus.DELIVERED
    assert "msg:done#0" not in parcels[first].origins
    if joined:
        assert apart not in parcels
        parcel = parcels[second]
        assert "msg:done#0" in parcel.origins
        assert parcel.auto_merged is not None
        assert parcel.auto_merged.reason == REASON_SAME_ORDER
    else:
        assert set(parcels) == {first, second, apart}
    # Only three weeks without news say it was delivered.
    assert parcels[second].state.inferred_reason == "quiet"
    assert fired == []
    assert engine.data.engine[REPAIR_KEY] == REPAIR_VERSION


@pytest.mark.parametrize(
    "release", [None, {"version": VERSION}], ids=["after-an-update", "same-release"]
)
async def test_start_reconciles_quietly_once_after_an_update(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    release: dict[str, Any] | None,
) -> None:
    """A new release reconciles once as it starts, before it tells statuses
    apart: what its rules change then fires no events, and devices hear of
    it quietly. The next start changes nothing.

    0.7.1 gave the shop's "delivered" e-mail, which names only the order, a
    parcel of its own, suggested for each of the order's two packages on
    their way. Now it's a note on one of them that closes neither (#39).
    """
    now = datetime.fromisoformat(NOW)
    order, shop = "001234567890", "Loja Exemplo"
    data = ParcelsData()
    data.engine[REPAIR_KEY] = REPAIR_VERSION
    if release is not None:
        data.engine[RELEASE_KEY] = release
    mails = [
        contribution(
            "msg:one#0",
            time=now - timedelta(hours=5),
            carrier="ctt",
            number="RR482915732PT",
            merchant=shop,
            orders=[order],
        ),
        contribution(
            "msg:two#0",
            time=now - timedelta(hours=4),
            carrier="ctt",
            number="RR123456785PT",
            merchant=shop,
            orders=[order],
        ),
    ]
    first, second = (
        apply_contribution(data, mail, mail.origin.time).parcel_id for mail in mails
    )
    alone = ParcelsData()
    delivered = now - timedelta(hours=1)
    apart = apply_contribution(
        alone,
        contribution(
            "msg:done#0",
            kind=MailKind.DELIVERED,
            time=delivered,
            merchant=shop,
            orders=[order],
        ),
        delivered,
    ).parcel_id
    assert apart is not None
    data.parcels[apart] = alone.parcels[apart]
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    hub = add_hub(hass)
    fired: list[str] = []
    for event_type in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED):
        hass.bus.async_listen(event_type, lambda event: fired.append(event.event_type))
    # What each start placed again, as the notifier gets it.
    told: list[dict[str, str]] = []
    placed_again = ParcelsEngine.placed_again

    def spy(engine: ParcelsEngine) -> dict[str, str]:
        if result := placed_again(engine):
            told.append(result)
        return result

    with patch.object(ParcelsEngine, "placed_again", spy):
        engine = await async_setup_parcels(hass)
        await hass.async_block_till_done()
        engine.placed_again()

        parcels = engine.data.parcels
        assert set(parcels) == {first, second}
        assert "msg:done#0" in parcels[first].origins | parcels[second].origins
        assert parcels[first].state.status is ParcelStatus.SHIPPED
        assert parcels[second].state.status is ParcelStatus.SHIPPED
        assert not engine.suggestions
        assert fired == []
        assert engine.data.engine[RELEASE_KEY]["version"] == VERSION
        assert engine.diagnostics()["release"]["version"] == VERSION
        assert told == []

        engine = await _restart(hass, hub, upgrade=False)
        engine.placed_again()
        assert told == []


async def test_start_survives_a_failing_reconcile(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Reconciling that fails as a new release starts doesn't keep the hub
    from starting. Only where it failed is logged, once, and shown in the
    diagnostics; the next reconcile tries again, and so does the next start.
    """
    now = datetime.fromisoformat(NOW)
    data = ParcelsData()
    data.engine[REPAIR_KEY] = REPAIR_VERSION
    data.engine[RELEASE_KEY] = {"version": "0.1.27", "changed": 0}
    mail = contribution(
        "msg:one#0",
        time=now - timedelta(hours=5),
        carrier="ctt",
        number="RR482915732PT",
    )
    parcel_id = apply_contribution(data, mail, mail.origin.time).parcel_id
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    hub = add_hub(hass)

    with patch(
        "custom_components.parcels.engine.reconcile",
        side_effect=KeyError(parcel_id),
    ) as failing:
        engine = await async_setup_parcels(hass)
        await hass.async_block_till_done()
        assert failing.call_count >= 2
        calls = failing.call_count
        # Reconciling after a change fails the same way, quietly.
        engine.async_changed()

    assert hub.state is ConfigEntryState.LOADED
    assert get_engine(hass) is engine
    assert set(engine.data.parcels) == {parcel_id}
    release = engine.data.engine[RELEASE_KEY]
    assert release == {"version": VERSION, "error": release["error"]}
    assert release["error"].startswith("KeyError in ")
    failed = engine.diagnostics()["reconcile_failed"]
    assert failed is not None
    assert failed["error"] == release["error"]
    assert failed["count"] == calls + 1
    assert parcel_id not in caplog.text
    assert caplog.text.count("couldn't reconcile") == 1

    # The next reconcile works again.
    engine.async_changed()
    assert engine.diagnostics()["reconcile_failed"]["count"] == calls + 1
    # The next start places the e-mails again quietly, and notes the release.
    engine = await _restart(hass, hub, upgrade=False)
    assert engine.data.engine[RELEASE_KEY] == {"version": VERSION, "changed": 0}
    assert engine.diagnostics()["reconcile_failed"] is None


# What automations hear: an event's type, parcel and status.
Fired = list[tuple[str, str, str]]


def _listen(hass: HomeAssistant) -> Fired:
    """Record the events Parcels fires, in order."""
    fired: Fired = []

    @callback
    def record(event: Event) -> None:
        fired.append((event.event_type, event.data["parcel_id"], event.data["status"]))

    for event_type in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED):
        hass.bus.async_listen(event_type, record)
    return fired


def _read(
    engine: ParcelsEngine,
    origin_id: str,
    hours: float,
    kind: MailKind = MailKind.SHIPPED,
    **details: Any,
) -> None:
    """Read an e-mail about Loja Exemplo's order, sent ``hours`` ago."""
    now = datetime.fromisoformat(NOW)
    details.setdefault("merchant", "Loja Exemplo")
    details.setdefault("orders", ["001234567890"])
    apply_contribution(
        engine.data,
        contribution(
            origin_id, kind=kind, time=now - timedelta(hours=hours), **details
        ),
        now,
    )
    engine.async_changed()


def _holder(engine: ParcelsEngine, origin_id: str) -> Parcel:
    """Return the parcel an e-mail is in."""
    return next(p for p in engine.data.parcels.values() if origin_id in p.origins)


async def test_a_delivery_placed_again_is_told_once(hass: HomeAssistant) -> None:
    """parcels_delivered fires once per delivery, however often Parcels
    places its e-mail again.

    The shop's "delivered" e-mail, which names only the order, doesn't
    deliver its package on its way (#39): it's a note on it. The order's
    other package, read later, was on its way too. Its own delivery is news,
    and the shop's note goes with it, told then.
    """
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen(hass)

    _read(engine, "msg:one#0", 5, carrier="ctt", number="RR482915732PT")
    _read(engine, "msg:done#0", 1, MailKind.DELIVERED)
    first = _holder(engine, "msg:one#0").id
    assert _holder(engine, "msg:done#0").id == first
    _read(engine, "msg:two#0", 4, carrier="ctt", number="RR123456785PT")
    second = _holder(engine, "msg:two#0").id
    assert _holder(engine, "msg:done#0").id == first
    _read(
        engine,
        "msg:arrived#0",
        0.5,
        MailKind.DELIVERED,
        carrier="ctt",
        number="RR123456785PT",
        merchant=None,
        orders=[],
    )
    await hass.async_block_till_done()

    assert _holder(engine, "msg:arrived#0").id == second
    assert _holder(engine, "msg:done#0").id == second
    assert sorted(fired) == sorted(
        [
            (EVENT_PARCEL_ADDED, first, "shipped"),
            (EVENT_PARCEL_ADDED, second, "shipped"),
            (EVENT_STATUS_CHANGED, second, "delivered"),
            (EVENT_DELIVERED, second, "delivered"),
        ]
    )


async def test_a_delivery_read_before_its_package_is_told_once(
    hass: HomeAssistant,
) -> None:
    """The shop's delivery, read before the e-mail of the package on its way
    when it was sent, gets a parcel of its own, delivered. Once that package
    is read, the shop's delivery is a note on it that closes nothing (#39):
    the package is news on its way, and the delivery isn't told again."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen(hass)

    # Sent after the delivery: not the package it's about.
    _read(engine, "msg:two#0", 2, carrier="ctt", number="RR123456785PT")
    later = _holder(engine, "msg:two#0").id
    _read(engine, "msg:done#0", 3, MailKind.DELIVERED)
    alone = _holder(engine, "msg:done#0").id
    _read(engine, "msg:one#0", 5, carrier="ctt", number="RR482915732PT")
    await hass.async_block_till_done()

    package = _holder(engine, "msg:one#0")
    assert "msg:done#0" in package.origins
    assert package.state.status is ParcelStatus.SHIPPED
    assert alone not in engine.data.parcels
    assert fired == [
        (EVENT_PARCEL_ADDED, later, "shipped"),
        (EVENT_PARCEL_ADDED, alone, "delivered"),
        (EVENT_DELIVERED, alone, "delivered"),
        (EVENT_PARCEL_ADDED, package.id, "shipped"),
    ]


@pytest.mark.parametrize("carrier_first", [False, True])
@pytest.mark.parametrize("action", ["undo", "split"])
async def test_a_delivery_taken_off_a_package_still_delivered_is_not_told_again(
    hass: HomeAssistant, action: str, carrier_first: bool
) -> None:
    """The shop's delivery, which names only the order, joins its only
    package, which its carrier says it delivered too: a guess by the shop
    and the day when only the carrier's e-mails name the package. The user
    undoes the guess, or moves the shop's e-mail to a parcel of its own: that
    parcel is news, delivered, but automations heard of the delivery
    already, and the package stays delivered on its own news."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    number = "RR482915732PT"
    first = (
        (
            "msg:one#0",
            5,
            MailKind.OUT_FOR_DELIVERY,
            {"carrier": "ctt", "number": number, "orders": []},
        )
        if action == "undo"
        else ("msg:one#0", 5, MailKind.SHIPPED, {"carrier": "ctt", "number": number})
    )
    mails = [
        first,
        ("msg:done#0", 1, MailKind.DELIVERED, {}),
        (
            "msg:arrived#0",
            0.5,
            MailKind.DELIVERED,
            {"carrier": "ctt", "number": number, "merchant": None, "orders": []},
        ),
    ]
    if carrier_first:
        mails[1:] = reversed(mails[1:])
    for origin_id, hours, kind, details in mails:
        _read(engine, origin_id, hours, kind, **details)
    await hass.async_block_till_done()
    package = _holder(engine, "msg:one#0")
    assert "msg:done#0" in package.origins
    fired = _listen(hass)

    if action == "undo":
        assert package.auto_merged is not None
        shop = engine.undo_merge(package.id)
    else:
        shop = engine.split(package.id, ["msg:done#0"])
    await hass.async_block_till_done()
    _check(engine)
    await hass.async_block_till_done()

    assert _holder(engine, "msg:done#0").id == shop
    assert package.state.status is ParcelStatus.DELIVERED
    assert fired == [(EVENT_PARCEL_ADDED, shop, "delivered")]


async def test_a_delivery_beside_two_packages_is_told_once(
    hass: HomeAssistant,
) -> None:
    """The shop's delivery is a note on one of the order's two packages on
    their way that closes neither (#39), also when one of them goes out for
    delivery: no delivery is told."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen(hass)

    _read(engine, "msg:order#0", 5, MailKind.ORDER)
    _read(engine, "msg:one#0", 4.6, carrier="ctt", number="RR482915732PT")
    _read(engine, "msg:two#0", 4.5, carrier="ctt", number="RR123456785PT")
    _read(engine, "msg:done#0", 1, MailKind.DELIVERED)
    _read(
        engine,
        "msg:out#0",
        0.1,
        MailKind.OUT_FOR_DELIVERY,
        carrier="ctt",
        number="RR482915732PT",
        orders=[],
    )
    _read(engine, "msg:other#0", 0, carrier="ctt", number="RR000000017PT", orders=[])
    await hass.async_block_till_done()

    package = _holder(engine, "msg:one#0")
    other = _holder(engine, "msg:two#0")
    assert package.state.status is ParcelStatus.OUT_FOR_DELIVERY
    assert other.state.status is ParcelStatus.SHIPPED
    assert _holder(engine, "msg:done#0") in (package, other)
    assert [event for event in fired if event[0] == EVENT_DELIVERED] == []


async def test_marking_again_after_an_undo_is_news(hass: HomeAssistant) -> None:
    """Each mark by hand is a delivery of its own."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    _read(engine, "msg:one#0", 5, carrier="ctt", number="RR482915732PT")
    parcel = _holder(engine, "msg:one#0").id
    fired = _listen(hass)

    engine.mark_delivered(parcel)
    engine.undo_delivery(parcel)
    engine.mark_delivered(parcel)
    await hass.async_block_till_done()

    told = [
        (EVENT_STATUS_CHANGED, parcel, "delivered"),
        (EVENT_DELIVERED, parcel, "delivered"),
    ]
    assert fired == [*told, (EVENT_STATUS_CHANGED, parcel, "shipped"), *told]


def _check(engine: ParcelsEngine, *reads: tuple[Any, ...], **details: Any) -> None:
    """Read e-mails in one mail check, as a mailbox does."""
    engine.begin_sync("mbx")
    for read in reads:
        _read(engine, *read, **details)
    engine.end_sync("mbx", more=False)


async def _restart(
    hass: HomeAssistant, hub: MockConfigEntry, *, upgrade: bool
) -> ParcelsEngine:
    """Restart Home Assistant: as after an upgrade from 0.1.29, whose store
    doesn't hold the deliveries told, or not."""
    if upgrade:
        engine = get_engine(hass)
        assert engine is not None
        del engine.data.engine[TOLD_KEY]
    assert await hass.config_entries.async_reload(hub.entry_id)
    await hass.async_block_till_done()
    engine = get_engine(hass)
    assert engine is not None
    return engine


@pytest.mark.parametrize(
    "how", ["read", "in-a-check", "after-a-restart", "after-an-upgrade"]
)
async def test_a_delivery_told_of_nothing_is_news_for_its_package(
    hass: HomeAssistant, how: str
) -> None:
    """The shop's delivery, which names only the order, is a note on the
    order's only package, delivered the day before: nothing is told. The
    order's other package, read later, isn't closed by it (#39), and its
    news of two days ago is told of no more than any, whether Home Assistant
    restarted meanwhile or not."""
    hub = add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen(hass)
    one = {"carrier": "ctt", "number": "RR482915732PT"}
    _read(engine, "msg:one#0", 72, **one)
    _read(engine, "msg:one-done#0", 26, MailKind.DELIVERED, **one)
    _read(engine, "msg:done#0", 1, MailKind.DELIVERED)
    first = _holder(engine, "msg:one#0").id
    assert _holder(engine, "msg:done#0").id == first
    assert fired == []
    if how in ("after-a-restart", "after-an-upgrade"):
        engine = await _restart(hass, hub, upgrade=how == "after-an-upgrade")

    two = ("msg:two#0", 48)
    if how == "in-a-check":
        _check(engine, two, carrier="ctt", number="RR123456785PT")
    else:
        _read(engine, *two, carrier="ctt", number="RR123456785PT")
    await hass.async_block_till_done()

    second = _holder(engine, "msg:two#0")
    assert _holder(engine, "msg:done#0").id == first
    assert second.state.status is ParcelStatus.SHIPPED
    assert fired == []


@pytest.mark.parametrize("how", ["read", "after-a-restart", "after-an-upgrade"])
async def test_a_delivery_told_with_another_is_news_for_its_package(
    hass: HomeAssistant, how: str
) -> None:
    """The order's only package, its delivery and the shop's delivery, which
    names only the order, are read in one mail check: automations hear the
    package was delivered. The order's other package, read later, isn't
    closed by the shop's delivery, which stays a note on the first (#39):
    nothing more is told."""
    hub = add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen(hass)
    one = {"carrier": "ctt", "number": "RR482915732PT"}
    engine.begin_sync("mbx")
    _read(engine, "msg:one#0", 72, **one)
    _read(engine, "msg:one-done#0", 3, MailKind.DELIVERED, **one)
    _read(engine, "msg:done#0", 1, MailKind.DELIVERED)
    engine.end_sync("mbx", more=False)
    await hass.async_block_till_done()
    first = _holder(engine, "msg:one#0").id
    assert _holder(engine, "msg:done#0").id == first
    assert fired == [
        (EVENT_PARCEL_ADDED, first, "delivered"),
        (EVENT_DELIVERED, first, "delivered"),
    ]
    if how != "read":
        engine = await _restart(hass, hub, upgrade=how == "after-an-upgrade")

    _read(engine, "msg:two#0", 48, carrier="ctt", number="RR123456785PT")
    await hass.async_block_till_done()

    second = _holder(engine, "msg:two#0")
    assert _holder(engine, "msg:done#0").id == first
    assert _holder(engine, "msg:one-done#0").id == first
    assert second.state.status is ParcelStatus.SHIPPED
    assert fired[2:] == []


async def test_a_delivery_placed_again_after_an_upgrade_is_told_once(
    hass: HomeAssistant,
) -> None:
    """After an upgrade from 0.1.29, the shop's delivery naming only the
    order is a note on its package on its way that closes nothing (#39), and
    the order's other package, read later, is news on its own."""
    hub = add_hub(hass)
    engine = await async_setup_parcels(hass)
    _read(engine, "msg:one#0", 5, carrier="ctt", number="RR482915732PT")
    _read(engine, "msg:done#0", 1, MailKind.DELIVERED)
    first = _holder(engine, "msg:one#0")
    assert _holder(engine, "msg:done#0") is first
    assert first.state.status is ParcelStatus.SHIPPED
    engine = await _restart(hass, hub, upgrade=True)
    fired = _listen(hass)

    _read(engine, "msg:two#0", 4, carrier="ctt", number="RR123456785PT")
    await hass.async_block_till_done()

    second = _holder(engine, "msg:two#0").id
    assert _holder(engine, "msg:done#0").id == first.id
    assert fired == [(EVENT_PARCEL_ADDED, second, "shipped")]


async def test_a_relayed_delivery_read_in_one_check_is_told_once(
    hass: HomeAssistant,
) -> None:
    """The shop's delivery was told. The carrier's e-mails, read later in one
    mail check, make a package that the shop's parcel joins as its relay:
    automations hear of the package, but not of the delivery again."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    tie = await _tie_agent(hass, engine)
    fired = _listen(hass)
    for origin_id in ("msg:s1#0", "msg:s2#0", "msg:s3#0"):
        hours, kind = RELAY_MAILS[origin_id]
        _read(engine, origin_id, hours, kind, **_relay_details(origin_id))
    shop = _holder(engine, "msg:s1#0").id

    engine.begin_sync("mbx")
    for origin_id in ("msg:c1#0", "msg:c2#0"):
        hours, kind = RELAY_MAILS[origin_id]
        _read(engine, origin_id, hours, kind, **_relay_details(origin_id))
    assert len(fired) == 4
    engine.end_sync("mbx", more=False)
    await hass.async_block_till_done()

    [parcel] = _besides(engine, tie)
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_RELAY
    assert parcel.id != shop
    assert fired == [
        (EVENT_PARCEL_ADDED, shop, "shipped"),
        (EVENT_STATUS_CHANGED, shop, "out_for_delivery"),
        (EVENT_STATUS_CHANGED, shop, "delivered"),
        (EVENT_DELIVERED, shop, "delivered"),
        (EVENT_PARCEL_ADDED, parcel.id, "delivered"),
    ]


@pytest.mark.parametrize("shop_first", [True, False], ids=["shop-first", "gls-first"])
async def test_a_package_joined_by_the_shops_rule_is_no_new_parcel(
    hass: HomeAssistant, shop_first: bool
) -> None:
    """The shop's order and GLS's package naming the shop join by the shop's
    rule in the check that read the later one. The package isn't told as a
    new parcel, its status is news of the order; the order joining a package
    told before is no news (#54)."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen(hass)
    shop = {
        "label": "modaexemplo.example",
        "merchant": "Moda Exemplo",
        "orders": ["50000000001"],
    }
    gls = {
        "carrier": "gls",
        "number": "1405000001",
        "label": "gls-portugal.com",
        "merchant": "MODA EXEMPLO",
        "orders": ["460000000001"],
    }
    mails = [
        ("msg:s1#0", MailKind.SHIPPED, shop),
        ("msg:g1#0", MailKind.IN_TRANSIT, gls),
    ]
    if not shop_first:
        mails.reverse()

    _read(engine, mails[0][0], 10, mails[0][1], **mails[0][2])
    await hass.async_block_till_done()
    first = _holder(engine, mails[0][0]).id
    engine.begin_sync("mbx")
    _read(engine, mails[1][0], 6, mails[1][1], **mails[1][2])
    engine.end_sync("mbx", more=False)
    await hass.async_block_till_done()

    [parcel] = engine.data.parcels.values()
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_SAME_MERCHANT
    assert fired == (
        [
            (EVENT_PARCEL_ADDED, first, "shipped"),
            (EVENT_STATUS_CHANGED, parcel.id, "in_transit"),
        ]
        if shop_first
        else [(EVENT_PARCEL_ADDED, parcel.id, "in_transit")]
    )


@pytest.mark.parametrize(
    "kind", [MailKind.IN_TRANSIT, MailKind.OUT_FOR_DELIVERY], ids=["moving", "out"]
)
async def test_a_shops_guess_taken_back_is_no_news(
    hass: HomeAssistant, kind: MailKind
) -> None:
    """The shop's other order turns up, and Parcels takes back its guess of
    the first: GLS's package keeps its parcel and status, and the order that
    left isn't a new parcel. Only the other order is news (#54)."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen(hass)
    shop = {"label": "modaexemplo.example", "merchant": "Moda Exemplo"}
    gls = {
        "carrier": "gls",
        "number": "1405000001",
        "label": "gls-portugal.com",
        "merchant": "MODA EXEMPLO",
        "orders": ["460000000001"],
    }
    _read(engine, "msg:s1#0", 10, orders=["50000000001"], **shop)
    await hass.async_block_till_done()
    first = _holder(engine, "msg:s1#0").id
    _read(engine, "msg:g1#0", 9.9, kind, **gls)
    await hass.async_block_till_done()
    package = _holder(engine, "msg:g1#0").id
    assert _holder(engine, "msg:s1#0").id == package

    _read(engine, "msg:s2#0", 10.1, orders=["50000000002"], **shop)
    await hass.async_block_till_done()

    order = _holder(engine, "msg:s1#0").id
    other = _holder(engine, "msg:s2#0").id
    assert _holder(engine, "msg:g1#0").id == package
    assert order not in (package, other)
    assert fired == [
        (EVENT_PARCEL_ADDED, first, "shipped"),
        (EVENT_STATUS_CHANGED, package, kind.value),
        (EVENT_PARCEL_ADDED, other, "shipped"),
    ]


async def test_an_undo_during_a_check_is_told_after_it(hass: HomeAssistant) -> None:
    """Events wait while a mailbox is read. What an Undo of a delivery goes
    back to is told once it's read, however old that news is."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    _read(engine, "msg:one#0", 50, carrier="ctt", number="RR482915732PT")
    parcel = _holder(engine, "msg:one#0").id
    engine.mark_delivered(parcel)
    fired = _listen(hass)

    engine.begin_sync("mbx")
    engine.undo_delivery(parcel)
    assert fired == []
    engine.end_sync("mbx", more=False)
    await hass.async_block_till_done()

    assert fired == [(EVENT_STATUS_CHANGED, parcel, "shipped")]


async def test_news_read_when_stopping_is_told(hass: HomeAssistant) -> None:
    """News read in a mail check that stops with Home Assistant is told as
    Parcels stops: it isn't news after the start."""
    hub = add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen(hass)

    engine.begin_sync("mbx")
    _read(engine, "msg:one#0", 1, carrier="ctt", number="RR482915732PT")
    parcel = _holder(engine, "msg:one#0").id
    assert fired == []
    assert await hass.config_entries.async_unload(hub.entry_id)
    await hass.async_block_till_done()

    assert fired == [(EVENT_PARCEL_ADDED, parcel, "shipped")]


@pytest.mark.parametrize(
    ("day", "news"),
    [(date(2026, 11, 4), False), (date(2026, 11, 16), True)],
    ids=["earlier", "yesterday"],
)
async def test_a_delivery_on_an_earlier_day_is_news_until_that_day_is_old(
    hass: HomeAssistant, day: date, news: bool
) -> None:
    """A carrier's "delivered on 4 November", read on the 17th, is old news.

    Its time isn't known: "delivered yesterday" may have been late yesterday,
    which is news. Neither delivered today.
    """
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen(hass)
    now = datetime.fromisoformat(NOW)
    result = ParseResult(
        parser="test",
        kind=MailKind.DELIVERED,
        shipments=[
            ParsedShipment(
                tracking_number="RR123456785PT",
                event_time=datetime.combine(
                    day, time(0), dt_util.get_default_time_zone()
                ),
                timeless=True,
            )
        ],
        confidence=0.9,
    )
    for item in result_contributions(
        result,
        message_hash="day",
        time=now - timedelta(hours=1),
        source=Source.PARSER,
        owner=OWNER,
    ):
        apply_contribution(engine.data, item, now)
    engine.async_changed()
    await hass.async_block_till_done()

    parcel = _holder(engine, "msg:day#0")
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.state.delivered_timeless
    assert not delivered_today(parcel.state, now.date())
    expected = [
        (EVENT_PARCEL_ADDED, parcel.id, "delivered"),
        (EVENT_DELIVERED, parcel.id, "delivered"),
    ]
    assert fired == (expected if news else [])


# The shop's own e-mails tell its carrier's news two hours after the carrier,
# without its number; the carrier's name only the shop's agent. By the hours
# ago each was sent.
RELAY_MAILS = {
    "msg:s1#0": (20, MailKind.SHIPPED),
    "msg:c1#0": (6, MailKind.OUT_FOR_DELIVERY),
    "msg:s2#0": (4, MailKind.OUT_FOR_DELIVERY),
    "msg:c2#0": (3, MailKind.DELIVERED),
    "msg:s3#0": (1, MailKind.DELIVERED),
}


def _relay_details(origin_id: str) -> dict[str, Any]:
    """Return what the shop's or the carrier's e-mail says besides its news."""
    if origin_id.startswith("msg:s"):
        return {"label": "lojaexemplo.example", "source": Source.AI, "carrier": "ctt"}
    return {
        "carrier": "ctt_expresso",
        "number": "DS314159268PT",
        "merchant": "Envios Exemplo",
        "label": "cttexpress.com",
        "orders": (),
    }


# An earlier package of the shop's, whose number its e-mail gave, and whose
# carrier's e-mail names the agent: the agent sends the shop's parcels.
RELAY_TIE = {
    "msg:t1#0": (
        15 * 24,
        MailKind.SHIPPED,
        {
            "label": "lojaexemplo.example",
            "carrier": "ctt_expresso",
            "number": "DS100000003PT",
            "orders": ["000000000001"],
        },
    ),
    "msg:t2#0": (
        13 * 24,
        MailKind.DELIVERED,
        {
            "carrier": "ctt_expresso",
            "number": "DS100000003PT",
            "merchant": "Envios Exemplo",
            "label": "cttexpress.com",
            "orders": (),
        },
    ),
}


def _tie_contributions() -> list[Contribution]:
    """Return :data:`RELAY_TIE`'s e-mails."""
    now = datetime.fromisoformat(NOW)
    mails = []
    for origin_id, (hours, kind, details) in RELAY_TIE.items():
        details = {"merchant": "Loja Exemplo", **details}
        when = now - timedelta(hours=hours)
        mails.append(contribution(origin_id, kind=kind, time=when, **details))
    return mails


async def _tie_agent(hass: HomeAssistant, engine: ParcelsEngine) -> str:
    """Read :data:`RELAY_TIE`'s e-mails, and return their parcel's id."""
    for origin_id, (hours, kind, details) in RELAY_TIE.items():
        _read(engine, origin_id, hours, kind, **details)
    await hass.async_block_till_done()
    tie = _holder(engine, "msg:t1#0")
    assert tie.origins.keys() == RELAY_TIE.keys()
    return tie.id


def _besides(engine: ParcelsEngine, tie: str) -> list[Parcel]:
    """Return the parcels other than the one :func:`_tie_agent` added."""
    return [parcel for parcel in engine.data.parcels.values() if parcel.id != tie]


@pytest.mark.parametrize(
    ("order", "expected"),
    [
        pytest.param(
            ["msg:s1#0", "msg:c1#0", "msg:s2#0", "msg:c2#0", "msg:s3#0"],
            [
                (EVENT_PARCEL_ADDED, "shop", "shipped"),
                (EVENT_PARCEL_ADDED, "package", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "shop", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "package", "delivered"),
                (EVENT_DELIVERED, "package", "delivered"),
            ],
            id="as-sent",
        ),
        pytest.param(
            ["msg:s1#0", "msg:s2#0", "msg:s3#0", "msg:c1#0", "msg:c2#0"],
            [
                (EVENT_PARCEL_ADDED, "shop", "shipped"),
                (EVENT_STATUS_CHANGED, "shop", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "shop", "delivered"),
                (EVENT_DELIVERED, "shop", "delivered"),
                (EVENT_PARCEL_ADDED, "package", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "package", "delivered"),
            ],
            id="shop-first",
        ),
    ],
)
async def test_a_relayed_delivery_is_told_once(
    hass: HomeAssistant, order: list[str], expected: Fired
) -> None:
    """The shop's parcel joins the carrier's package whose news it told
    again, and automations hear of the delivery once, whichever mailbox is
    read first. The package keeps the carrier's number and delivery time,
    with the shop's name."""
    now = datetime.fromisoformat(NOW)
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    tie = await _tie_agent(hass, engine)
    fired = _listen(hass)
    ids: dict[str, str] = {}

    for origin_id in order:
        hours, kind = RELAY_MAILS[origin_id]
        _read(engine, origin_id, hours, kind, **_relay_details(origin_id))
        side = "shop" if origin_id.startswith("msg:s") else "package"
        ids.setdefault(side, _holder(engine, origin_id).id)
    await hass.async_block_till_done()

    [parcel] = _besides(engine, tie)
    assert parcel.id == ids["package"]
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_RELAY
    state = parcel.state
    assert (state.merchant, state.carrier, state.tracking_number) == (
        "Loja Exemplo",
        "ctt_expresso",
        "DS314159268PT",
    )
    assert state.status is ParcelStatus.DELIVERED
    assert state.status_time == now - timedelta(hours=3)
    names = {pid: side for side, pid in ids.items()}
    assert [(event, names[pid], status) for event, pid, status in fired] == expected


@pytest.mark.parametrize(
    "order",
    [
        pytest.param(
            ["msg:s1#0", "msg:c1#0", "msg:s2#0", "msg:c2#0", "msg:s3#0"], id="as-sent"
        ),
        pytest.param(
            ["msg:s1#0", "msg:s2#0", "msg:s3#0", "msg:c1#0", "msg:c2#0"],
            id="shop-first",
        ),
    ],
)
@pytest.mark.parametrize("action", ["undo", "split"])
async def test_a_relayed_delivery_taken_apart_is_not_told_again(
    hass: HomeAssistant, order: list[str], action: str
) -> None:
    """The user undoes the shop's parcel's join with the carrier's package,
    or moves the shop's e-mails to a parcel of their own. The shop's parcel
    is news again, delivered, while the package stays delivered, but
    automations heard of the delivery already: the user's action isn't
    another one, neither then nor at the next mail check."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    tie = await _tie_agent(hass, engine)
    for origin_id in order:
        hours, kind = RELAY_MAILS[origin_id]
        _read(engine, origin_id, hours, kind, **_relay_details(origin_id))
    await hass.async_block_till_done()
    [package] = _besides(engine, tie)
    assert package.auto_merged is not None
    fired = _listen(hass)

    if action == "undo":
        shop = engine.undo_merge(package.id)
    else:
        mails = [origin_id for origin_id in RELAY_MAILS if origin_id[4] == "s"]
        shop = engine.split(package.id, mails)
    await hass.async_block_till_done()
    _check(engine)
    await hass.async_block_till_done()

    assert _holder(engine, "msg:s3#0").id == shop
    assert package.state.status is ParcelStatus.DELIVERED
    assert fired == [(EVENT_PARCEL_ADDED, shop, "delivered")]


# The package's delivery, told once, when no check ends between the shop's
# news and the carrier's.
PACKAGE_DELIVERED = [
    (EVENT_PARCEL_ADDED, "package", "delivered"),
    (EVENT_DELIVERED, "package", "delivered"),
]
# Each side's delivery read in a check of its own before the second
# out-for-delivery: in between, one status matches, and the two parcels are
# only suggested, so each delivery is told. The join tells nothing more.
SHOP_THEN_PACKAGE = [
    (EVENT_PARCEL_ADDED, "shop", "shipped"),
    (EVENT_STATUS_CHANGED, "shop", "out_for_delivery"),
    (EVENT_STATUS_CHANGED, "shop", "delivered"),
    (EVENT_DELIVERED, "shop", "delivered"),
    (EVENT_PARCEL_ADDED, "package", "delivered"),
    (EVENT_DELIVERED, "package", "delivered"),
]


@pytest.mark.parametrize(
    ("checks", "expected"),
    [
        pytest.param("s1 c1 s2 c2 s3", PACKAGE_DELIVERED, id="one-check"),
        pytest.param("c1 c2 s1 s2 s3", PACKAGE_DELIVERED, id="one-check-carrier-first"),
        pytest.param("s1 s2 s3 c1 c2", PACKAGE_DELIVERED, id="one-check-shop-first"),
        pytest.param("c1 c2 | s1 s2 s3", PACKAGE_DELIVERED, id="carrier-check-first"),
        pytest.param(
            "s1 s2 s3 | c1 c2",
            [
                (EVENT_PARCEL_ADDED, "shop", "delivered"),
                (EVENT_DELIVERED, "shop", "delivered"),
                (EVENT_PARCEL_ADDED, "package", "delivered"),
            ],
            id="shop-check-first",
        ),
        pytest.param("c1 c2 & s1 s2 s3", PACKAGE_DELIVERED, id="two-mailboxes"),
        pytest.param(
            "s1 s2 s3 & c1 c2", PACKAGE_DELIVERED, id="two-mailboxes-shop-first"
        ),
        pytest.param(
            "s1 | c1 | s2 | c2 | s3",
            [
                (EVENT_PARCEL_ADDED, "shop", "shipped"),
                (EVENT_PARCEL_ADDED, "package", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "shop", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "package", "delivered"),
                (EVENT_DELIVERED, "package", "delivered"),
            ],
            id="a-check-each",
        ),
        pytest.param(
            "c1 | c2 | s1 | s2 | s3",
            [
                (EVENT_PARCEL_ADDED, "package", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "package", "delivered"),
                (EVENT_DELIVERED, "package", "delivered"),
                (EVENT_PARCEL_ADDED, "shop", "shipped"),
                (EVENT_STATUS_CHANGED, "shop", "out_for_delivery"),
            ],
            id="a-check-each-carrier-first",
        ),
        pytest.param(
            "s1 | s2 | s3 | c1 | c2",
            [
                (EVENT_PARCEL_ADDED, "shop", "shipped"),
                (EVENT_STATUS_CHANGED, "shop", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "shop", "delivered"),
                (EVENT_DELIVERED, "shop", "delivered"),
                (EVENT_PARCEL_ADDED, "package", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "package", "delivered"),
            ],
            id="a-check-each-shop-first",
        ),
        pytest.param(
            "s1 | c1 | s2 | s3 | c2",
            [
                (EVENT_PARCEL_ADDED, "shop", "shipped"),
                (EVENT_PARCEL_ADDED, "package", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "shop", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "shop", "delivered"),
                (EVENT_DELIVERED, "shop", "delivered"),
                (EVENT_STATUS_CHANGED, "package", "delivered"),
            ],
            id="a-check-each-interleaved",
        ),
        pytest.param("s1 c1 c2 s3 s2", PACKAGE_DELIVERED, id="one-check-ofd-last"),
        pytest.param(
            "s1 | c1 | c2 | s3 | s2",
            [
                (EVENT_PARCEL_ADDED, "shop", "shipped"),
                (EVENT_PARCEL_ADDED, "package", "out_for_delivery"),
                (EVENT_STATUS_CHANGED, "package", "delivered"),
                (EVENT_DELIVERED, "package", "delivered"),
                (EVENT_STATUS_CHANGED, "shop", "delivered"),
                (EVENT_DELIVERED, "shop", "delivered"),
            ],
            id="a-check-each-shop-ofd-last",
        ),
        pytest.param(
            "s1 | s2 | s3 | c2 | c1",
            SHOP_THEN_PACKAGE,
            id="a-check-each-carrier-ofd-last",
        ),
    ],
)
async def test_a_relayed_delivery_read_in_checks(
    hass: HomeAssistant, checks: str, expected: Fired
) -> None:
    """Mailboxes read the shop's e-mails and the carrier's in any order, in
    one mail check or several, or at once. Automations hear of the
    delivery once whenever the parcels join before a check ends with both
    deliveries read: the shop's parcel joins the package as the check ends,
    before what changed in it is told. Only a delivery read while the two
    are still apart, in a check of its own, is told on its own parcel.

    In ``checks``, ``|`` separates mail checks, and ``&`` mailboxes read
    at once, the first to end first.
    """
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    tie = await _tie_agent(hass, engine)
    fired = _listen(hass)
    ids: dict[str, str] = {}

    for check in checks.split("|"):
        mailboxes = [f"mbx{n}" for n, _ in enumerate(check.split("&"))]
        for mailbox in mailboxes:
            engine.begin_sync(mailbox)
        for mailbox, names in zip(mailboxes, check.split("&"), strict=True):
            for name in names.split():
                origin_id = f"msg:{name}#0"
                hours, kind = RELAY_MAILS[origin_id]
                _read(engine, origin_id, hours, kind, **_relay_details(origin_id))
                side = "shop" if name.startswith("s") else "package"
                ids.setdefault(side, _holder(engine, origin_id).id)
            engine.end_sync(mailbox, more=False)
        await hass.async_block_till_done()

    [parcel] = _besides(engine, tie)
    assert parcel.id == ids["package"]
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_RELAY
    names = {pid: side for side, pid in ids.items()}
    assert [(event, names[pid], status) for event, pid, status in fired] == expected


async def test_start_joins_a_relayed_parcel_quietly(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """The first start after the update joins a shop's parcel to the
    carrier's package whose news it told again, which no earlier release
    did. It fires no events, and diagnostics count it."""
    now = datetime.fromisoformat(NOW)
    data = ParcelsData()
    data.engine[REPAIR_KEY] = REPAIR_VERSION
    data.engine[RELEASE_KEY] = {"version": "0.1.28", "changed": 0}
    for origin_id, (hours, kind) in RELAY_MAILS.items():
        details = {"merchant": "Loja Exemplo", "orders": ["001234567890"]}
        details |= _relay_details(origin_id)
        when = now - timedelta(hours=hours)
        apply_contribution(
            data, contribution(origin_id, kind=kind, time=when, **details), when
        )
    for mail in _tie_contributions():
        apply_contribution(data, mail, mail.origin.time)
    tie = next(p.id for p in data.parcels.values() if "msg:t1#0" in p.origins)
    assert len(data.parcels) == 3
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    add_hub(hass)
    fired = _listen(hass)

    engine = await async_setup_parcels(hass)
    await hass.async_block_till_done()

    [parcel] = _besides(engine, tie)
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_RELAY
    assert fired == []
    assert engine.diagnostics()["relay_links"] == {"made": 1, "suggested": 0}
    assert engine.diagnostics()["relay_ties"] == 1


# Casa Exemplo's parcel and package, the day of RELAY_MAILS' and half an hour
# on: either shop's news follows either package as well.
CASA_MAILS = {
    "msg:s4#0": (19, MailKind.SHIPPED),
    "msg:c4#0": (5.5, MailKind.OUT_FOR_DELIVERY),
    "msg:s5#0": (3.5, MailKind.OUT_FOR_DELIVERY),
    "msg:c5#0": (2.5, MailKind.DELIVERED),
    "msg:s6#0": (0.5, MailKind.DELIVERED),
}
CASA_SHOP = {"merchant": "Casa Exemplo", "label": "casaexemplo.example"}

# What an e-mail says besides its news, and when it was sent, by origin.
Mails = dict[str, tuple[float, MailKind, dict[str, Any]]]


def _two_shops(agent: str = "Envios Exemplo", owner: str = "person.one") -> Mails:
    """Return Loja Exemplo's e-mails and Casa Exemplo's, each shop's after an
    earlier package its agent sent. Casa Exemplo's are ``owner``'s, and its
    agent is ``agent``."""
    loja = {"merchant": "Loja Exemplo", "orders": ["001234567890"]}
    casa = {"owner": owner, "number": "DS271828189PT", "merchant": agent}
    tie = {"owner": owner, "number": "DS200000006PT"}
    mails: Mails = {
        origin_id: (hours, kind, {**loja, **details})
        for origin_id, (hours, kind, details) in RELAY_TIE.items()
    }
    for origin_id, (hours, kind) in RELAY_MAILS.items():
        mails[origin_id] = (hours, kind, loja | _relay_details(origin_id))
    shop = {**_relay_details("msg:s1#0"), **CASA_SHOP, "owner": owner}
    carrier = _relay_details("msg:c1#0")
    mails["msg:t3#0"] = (
        14 * 24,
        MailKind.SHIPPED,
        {**CASA_SHOP, **tie, "carrier": "ctt_expresso", "orders": ["000000000002"]},
    )
    mails["msg:t4#0"] = (
        12 * 24,
        MailKind.DELIVERED,
        {**carrier, **tie, "merchant": agent},
    )
    for origin_id, (hours, kind) in CASA_MAILS.items():
        details = shop | {"orders": ["000000000777"]}
        if origin_id.startswith("msg:c"):
            details = carrier | casa
        mails[origin_id] = (hours, kind, details)
    return mails


def _joined(engine: ParcelsEngine, shop: str, package: str) -> Parcel:
    """Return the package that a shop's parcel joined as its relay."""
    parcel = _holder(engine, package)
    assert shop in parcel.origins
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.reason == REASON_RELAY
    return parcel


async def test_start_joins_two_peoples_relayed_parcels(
    hass: HomeAssistant, hass_storage: dict[str, Any]
) -> None:
    """The first start after the update from 0.1.27 joins two people's
    parcels of the same day to their packages. Either shop's news follows
    either package, but each package is of other people than one of them:
    each joins its own, quietly, and the hub starts."""
    now = datetime.fromisoformat(NOW)
    data = ParcelsData()
    data.engine[REPAIR_KEY] = REPAIR_VERSION
    data.engine[RELEASE_KEY] = {"version": "0.1.27", "changed": 0}
    for origin_id, (hours, kind, details) in _two_shops(owner="person.two").items():
        when = now - timedelta(hours=hours)
        apply_contribution(
            data, contribution(origin_id, kind=kind, time=when, **details), when
        )
    assert len(data.parcels) == 6
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    hub = add_hub(hass)
    fired = _listen(hass)

    engine = await async_setup_parcels(hass)
    await hass.async_block_till_done()

    assert hub.state is ConfigEntryState.LOADED
    _joined(engine, "msg:s1#0", "msg:c1#0")
    _joined(engine, "msg:s4#0", "msg:c4#0")
    assert len(engine.data.parcels) == 4
    assert fired == []
    diagnostics = engine.diagnostics()
    assert diagnostics["reconcile_failed"] is None
    assert diagnostics["relay_links"] == {"made": 2, "suggested": 0}
    assert diagnostics["relay_ties"] == 1


async def test_a_check_after_a_restart_joins_two_peoples_relayed_parcels(
    hass: HomeAssistant,
) -> None:
    """Two people's shops tell their deliveries while Home Assistant is
    stopped. The first mail check after the start joins each shop's parcel
    to its own package, and automations aren't told of either delivery
    again."""
    hub = add_hub(hass)
    engine = await async_setup_parcels(hass)
    mails = _two_shops(owner="person.two")
    later = ("msg:s3#0", "msg:s6#0")
    fired = _listen(hass)
    for origin_id, (hours, kind, details) in mails.items():
        if origin_id not in later:
            _read(engine, origin_id, hours, kind, **details)
    await hass.async_block_till_done()
    packages = [_holder(engine, origin_id).id for origin_id in ("msg:c1#0", "msg:c4#0")]
    assert [pid for event, pid, _ in fired if event == EVENT_DELIVERED] == packages
    engine = await _restart(hass, hub, upgrade=False)
    fired.clear()

    engine.begin_sync("mbx")
    for origin_id in later:
        hours, kind, details = mails[origin_id]
        _read(engine, origin_id, hours, kind, **details)
    engine.end_sync("mbx", more=False)
    await hass.async_block_till_done()

    assert _joined(engine, "msg:s1#0", "msg:c1#0").id == packages[0]
    assert _joined(engine, "msg:s4#0", "msg:c4#0").id == packages[1]
    assert fired == []
    assert engine.diagnostics()["reconcile_failed"] is None


@pytest.mark.parametrize(
    ("agent", "crossed"), [("Agente Exemplo", False), ("Envios Exemplo", True)]
)
async def test_relay_joins_undone_apart_swap_nothing(
    hass: HomeAssistant, agent: str, crossed: bool
) -> None:
    """Two shops' parcels joined their packages the same day, and either
    shop's news follows either package. The user undoes one join, Home
    Assistant restarts, and the user undoes the other. Neither shop's
    parcel joins the other's package then, or in the next mail check: the
    day's times fitted a package that wasn't the shop's. When one agent
    sends both shops', each is suggested with the other's package. When
    each shop has its agent, neither is: a package whose agent is tied only
    to another shop is suggested only for a parcel that had no match that
    day, not even one the user undid."""
    hub = add_hub(hass)
    engine = await async_setup_parcels(hass)
    for origin_id, (hours, kind, details) in _two_shops(agent).items():
        _read(engine, origin_id, hours, kind, **details)
    await hass.async_block_till_done()
    loja = _joined(engine, "msg:s1#0", "msg:c1#0").id
    casa = _joined(engine, "msg:s4#0", "msg:c4#0").id

    assert engine.undo_merge(loja) is not None
    assert engine.suggestions == []
    engine = await _restart(hass, hub, upgrade=False)
    assert engine.undo_merge(casa) is not None
    await hass.async_block_till_done()
    fired = _listen(hass)
    _check(engine)
    await hass.async_block_till_done()

    assert engine.diagnostics()["reconcile_failed"] is None
    assert fired == []
    assert not any(parcel.auto_merged for parcel in engine.data.parcels.values())
    loja_shop, casa_shop = _holder(engine, "msg:s1#0"), _holder(engine, "msg:s4#0")
    assert {loja_shop.id, casa_shop.id}.isdisjoint({loja, casa})
    offers = sorted((item.parcel_id, item.candidates) for item in engine.suggestions)
    swapped = [(casa, (loja_shop.id,)), (loja, (casa_shop.id,))]
    assert offers == (sorted(swapped) if crossed else [])


async def test_stop_ignoring_survives_a_restart(hass: HomeAssistant) -> None:
    """E-mails still to read again when Home Assistant stops are read after.

    Stop ignoring reads the sender's ignored e-mails again one by one. Those
    it hadn't finished are read once the mailboxes were checked again.
    """
    client = FakeMailClient()
    client.add(CTT_MAIL)
    shop = client.add(SHOP_MAIL)
    hub = add_hub(hass)
    add_mailbox(hass)
    fetch = client.async_fetch
    stalled = asyncio.Event()

    async def stall(provider_id: str) -> MailMessage:
        if provider_id == shop.provider_id and not stalled.is_set():
            stalled.set()
            await asyncio.Event().wait()
        return await fetch(provider_id)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        (item,) = engine.data.review.values()
        engine.ignore_domain(SHOP)
        client.relist = True
        with patch.object(client, "async_fetch", stall):
            assert engine.unignore_domain(SHOP) == {"domain": SHOP, "rechecking": 1}
            await stalled.wait()
            assert engine.data.engine[UNIGNORE_REREAD_KEY] == [item.message]

            assert await hass.config_entries.async_reload(hub.entry_id)
            await async_wait_for_mail(hass)
            await async_wait_reprocess(hass)
        engine = get_engine(hass)

    assert engine is not None
    assert engine.data.messages[item.message].state is MessageState.REVIEW
    assert [r.message for r in engine.data.review.values()] == [item.message]
    assert UNIGNORE_REREAD_KEY not in engine.data.engine
    assert client.syncs[-1] is None


async def test_relist_survives_a_restart(hass: HomeAssistant) -> None:
    """A mailbox being read when a sender stopped being ignored lists again.

    It would have looked over its lookback period again once read, for the
    e-mails skipped meanwhile: Home Assistant stopping first changes nothing.
    """
    client = FakeMailClient()
    client.add(CTT_MAIL)
    hub = add_hub(hass)
    mailbox = add_mailbox(hass)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        engine.ignore_domain(SHOP)
        engine.begin_sync(mailbox.entry_id)
        engine.unignore_domain(SHOP)
        client.relist = True

        assert await hass.config_entries.async_reload(hub.entry_id)
        await async_wait_for_mail(hass)
        engine = get_engine(hass)

    assert engine is not None
    assert client.syncs == [None, None]
    assert RELIST_KEY not in engine.data.engine
    assert len(engine.data.parcels) == 1


def _listen_eta(hass: HomeAssistant) -> list[dict[str, Any]]:
    """Record the parcels_eta_changed events, in order."""
    fired: list[dict[str, Any]] = []

    @callback
    def record(event: Event) -> None:
        fired.append(dict(event.data))

    hass.bus.async_listen(EVENT_ETA_CHANGED, record)
    return fired


def _days(
    start: int, end: int | None = None, window: tuple[int, int] | None = None
) -> Eta:
    """Return an expected date in November 2026, with a window in hours."""
    first, last = date(2026, 11, start), date(2026, 11, end or start)
    if window is None:
        return Eta(first, last)
    return Eta(first, last, time(window[0]), time(window[1]))


ETA_KEYS = (
    "eta_start",
    "eta_end",
    "window_start",
    "window_end",
    "previous_eta_start",
    "previous_eta_end",
    "previous_window_start",
    "previous_window_end",
)


def _etas(fired: list[dict[str, Any]]) -> list[tuple[Any, ...]]:
    return [tuple(event[key] for key in ETA_KEYS) for event in fired]


async def test_a_new_expected_date_is_told(hass: HomeAssistant) -> None:
    """A parcel's first date isn't a change; a new date or window is."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen_eta(hass)
    number = {"carrier": "ctt", "number": "RR482915732PT"}

    _read(engine, "msg:one#0", 5, eta=_days(18), **number)
    await hass.async_block_till_done()
    assert fired == []

    _read(
        engine,
        "msg:two#0",
        1,
        MailKind.IN_TRANSIT,
        eta=_days(19, window=(9, 12)),
        **number,
    )
    await hass.async_block_till_done()

    parcel = _holder(engine, "msg:two#0")
    [event] = fired
    assert {
        key: event[key] for key in ("parcel_id", "status", "merchant", "carrier")
    } == {
        "parcel_id": parcel.id,
        "status": "in_transit",
        "merchant": "Loja Exemplo",
        "carrier": "ctt",
    }
    assert _etas(fired) == [
        (
            "2026-11-19",
            "2026-11-19",
            "09:00",
            "12:00",
            "2026-11-18",
            "2026-11-18",
            None,
            None,
        )
    ]


async def test_expected_date_changes_are_throttled(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Changes within ten minutes of a told one are told once, when they're up."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen_eta(hass)
    number = {"carrier": "ctt", "number": "RR482915732PT"}
    _read(engine, "msg:one#0", 5, eta=_days(18), **number)
    _read(engine, "msg:two#0", 1, eta=_days(19), **number)
    await hass.async_block_till_done()
    assert len(fired) == 1

    freezer.tick(timedelta(minutes=2))
    _read(engine, "msg:three#0", 0.5, eta=_days(20), **number)
    freezer.tick(timedelta(minutes=3))
    _read(engine, "msg:four#0", 0.25, eta=_days(21, window=(14, 16)), **number)
    await hass.async_block_till_done()
    assert len(fired) == 1

    freezer.tick(timedelta(minutes=5, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert _etas(fired)[1:] == [
        (
            "2026-11-21",
            "2026-11-21",
            "14:00",
            "16:00",
            "2026-11-19",
            "2026-11-19",
            None,
            None,
        )
    ]
    freezer.tick(timedelta(minutes=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(fired) == 2


async def test_old_news_changes_no_date_out_loud(hass: HomeAssistant) -> None:
    """A date from news over a day old, or of a delivered parcel, isn't told."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    fired = _listen_eta(hass)
    number = {"carrier": "ctt", "number": "RR482915732PT"}

    _read(engine, "msg:old#0", 50, eta=_days(15), **number)
    _read(engine, "msg:older#0", 30, eta=_days(16), **number)
    _read(engine, "msg:done#0", 1, MailKind.DELIVERED, **number)
    await hass.async_block_till_done()

    assert fired == []


async def test_a_private_parcels_new_date_names_nothing(hass: HomeAssistant) -> None:
    """As the other events, a private parcel's tells no shop or number."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    number = {"carrier": "ctt", "number": "RR482915732PT"}
    _read(engine, "msg:one#0", 5, eta=_days(18), **number)
    engine.update(_holder(engine, "msg:one#0").id, {"private": True})
    await hass.async_block_till_done()
    fired = _listen_eta(hass)

    _read(engine, "msg:two#0", 1, eta=_days(19), **number)
    await hass.async_block_till_done()

    [event] = fired
    assert event["private"] is True
    assert "merchant" not in event
    assert "tracking_number" not in event


def _store_mail(name: str, hours: float, subject: str, text: str) -> MailMessage:
    """Return a Shopify store's notification about order EX1001, sent
    ``hours`` ago."""
    message = load_message("shopify/shipped_en.eml")
    sent = datetime.fromisoformat(NOW) - timedelta(hours=hours)
    return dataclasses.replace(
        message,
        message_id=f"<{name}@example-outfitters.example>",
        provider_id=name,
        subject=subject,
        text=text,
        links=(),
        date=sent,
        received=sent,
    )


def _store_shipped(name: str, hours: float, number: str) -> MailMessage:
    return _store_mail(
        name,
        hours,
        "A shipment from order EX1001 is on the way",
        f"EX1001\nYour order is on the way.\nDHL tracking number: {number}\n",
    )


STORE_DELIVERED = (
    "Your order EX1001 has been delivered",
    "EX1001\nYour order EX1001 has been successfully delivered, according to "
    "the carrier's tracking information!\n",
)


@pytest.mark.parametrize("one_came", [False, True], ids=["on-their-way", "one-came"])
async def test_a_shops_order_delivery_waits_while_its_packages_are_on_their_way(
    hass: HomeAssistant, one_came: bool
) -> None:
    """A shop's "delivered" e-mail naming only its order, read while the
    order's packages with tracking numbers are all on their way, waits under
    Needs review and closes none of them (#39). Once one of them came, it's
    a note on that one: nothing waits."""
    client = FakeMailClient()
    client.add(_store_shipped("one", 30, "CE123456785DE"))
    client.add(_store_shipped("two", 29, "CE876543216DE"))
    if one_came:
        client.add(
            _store_mail(
                "one-came",
                3,
                "A shipment from order EX1001 has been delivered",
                "EX1001\nYour order has been delivered.\n"
                "DHL tracking number: CE123456785DE\n",
            )
        )
    client.add(_store_mail("done", 1, *STORE_DELIVERED))
    add_hub(hass)
    add_mailbox(hass)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)

    statuses = {
        parcel.state.tracking_number: parcel.state.status
        for parcel in engine.data.parcels.values()
    }
    assert statuses == {
        "CE123456785DE": (ParcelStatus.DELIVERED if one_came else ParcelStatus.SHIPPED),
        "CE876543216DE": ParcelStatus.SHIPPED,
    }
    done = client.messages["done"].hash
    waiting = [item for item in engine.data.review.values() if item.message == done]
    if one_came:
        assert not waiting
        [holder] = [
            parcel
            for parcel in engine.data.parcels.values()
            if any(origin.message == done for origin in parcel.origins.values())
        ]
        assert holder.state.tracking_number == "CE123456785DE"
    else:
        [item] = waiting
        assert item.reason == REASON_ORDER_NEWS
        assert item.suggestion is not None
        assert item.suggestion.kind is MailKind.DELIVERED
        assert not any(
            origin.message == done
            for parcel in engine.data.parcels.values()
            for origin in parcel.origins.values()
        )


async def _store_order_news(
    hass: HomeAssistant, packages: int = 2
) -> tuple[ParcelsEngine, ReviewItem]:
    """Read a store's order shipped in ``packages`` packages with DHL, and
    its "delivered" e-mail naming only the order, waiting under review."""
    client = FakeMailClient()
    numbers = ("CE123456785DE", "CE876543216DE", "CE111222332DE")
    for index, number in enumerate(numbers[:packages]):
        client.add(_store_shipped(f"package-{index}", 30 - index, number))
    client.add(_store_mail("done", 1, *STORE_DELIVERED))
    add_hub(hass)
    add_mailbox(hass)
    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
    done = client.messages["done"].hash
    [item] = [item for item in engine.data.review.values() if item.message == done]
    assert item.reason == REASON_ORDER_NEWS
    return engine, item


def _carrier_delivered(engine: ParcelsEngine, number: str) -> None:
    """Read DHL's e-mail that a package was delivered, an hour ago."""
    apply_contribution(
        engine.data,
        contribution(
            f"msg:dhl-{number}#0",
            kind=MailKind.DELIVERED,
            time=datetime.fromisoformat(NOW) - timedelta(minutes=30),
            carrier="dhl",
            number=number,
            label="dhl.de",
        ),
        datetime.fromisoformat(NOW),
    )
    engine.async_changed()


def _statuses(engine: ParcelsEngine) -> dict[str | None, ParcelStatus]:
    return {
        parcel.state.tracking_number: parcel.state.status
        for parcel in engine.data.parcels.values()
    }


def _note_holder(engine: ParcelsEngine, item: ReviewItem) -> str | None:
    """Return the tracking number of the parcel a review item's e-mail is
    in, if any."""
    return next(
        (
            parcel.state.tracking_number
            for parcel in engine.data.parcels.values()
            if any(origin.message == item.message for origin in parcel.origins.values())
        ),
        None,
    )


async def test_order_news_waiting_leaves_review_once_a_package_came(
    hass: HomeAssistant,
) -> None:
    """Once one of the order's packages came, the shop's "delivered" e-mail
    waiting under review leaves it, quietly, and is the note it would be if
    read then: on the package that came, closing nothing (#39 round 1)."""
    engine, item = await _store_order_news(hass)
    delivered: list[Event] = []
    hass.bus.async_listen(EVENT_DELIVERED, delivered.append)

    _carrier_delivered(engine, "CE123456785DE")
    await hass.async_block_till_done()

    assert item.id not in engine.data.review
    assert _note_holder(engine, item) == "CE123456785DE"
    assert _statuses(engine) == {
        "CE123456785DE": ParcelStatus.DELIVERED,
        "CE876543216DE": ParcelStatus.SHIPPED,
    }
    assert len(delivered) == 1


@pytest.mark.parametrize("why", ["archived", "unknown-sender"])
async def test_order_news_waiting_goes_or_stays_for_its_own_reason(
    hass: HomeAssistant, why: str
) -> None:
    """News whose order has no package on its way any more goes; news
    waiting for another reason, as an unknown sender, stays (#39 round 1)."""
    engine, item = await _store_order_news(hass)
    if why == "archived":
        for parcel_id in list(engine.data.parcels):
            archive_parcel(engine.data, parcel_id, dt_util.utcnow())
        engine.async_changed()
        assert item.id not in engine.data.review
        assert _note_holder(engine, item) is None
        return
    record = engine.data.messages[item.message]
    other = dataclasses.replace(item, reason=REASON_UNKNOWN_FORMAT)
    engine.add_review(other, record)
    _carrier_delivered(engine, "CE123456785DE")
    assert engine.data.review[other.id].reason == REASON_UNKNOWN_FORMAT


async def test_accepting_order_news_never_guesses_the_package(
    hass: HomeAssistant,
) -> None:
    """Accepted as it is while two of the order's packages are on their way,
    a shop's "delivered" e-mail is refused, and waits; with the number of
    the one that came, it closes that one (#39 round 1)."""
    engine, item = await _store_order_news(hass)

    with pytest.raises(ServiceValidationError) as refused:
        engine.review_accept(item.id)

    assert refused.value.translation_key == "order_news_open"
    assert refused.value.translation_placeholders == {"count": "2"}
    assert item.id in engine.data.review
    assert set(_statuses(engine).values()) == {ParcelStatus.SHIPPED}

    engine.review_accept(item.id, {"tracking_numbers": ["CE876543216DE"]})

    assert _statuses(engine) == {
        "CE123456785DE": ParcelStatus.SHIPPED,
        "CE876543216DE": ParcelStatus.DELIVERED,
    }


async def test_accepting_order_news_never_guesses_beside_a_package_put_away(
    hass: HomeAssistant,
) -> None:
    """Accepted while one of the order's packages is on its way and the user
    put the other away before it came, a shop's "delivered" e-mail is
    refused too: the one put away may be the one that came (#39 round 2).
    The refusal counts the one put away apart (#51)."""
    engine, item = await _store_order_news(hass)
    [put_away] = [
        parcel.id
        for parcel in engine.data.parcels.values()
        if parcel.state.tracking_number == "CE876543216DE"
    ]
    archive_parcel(engine.data, put_away, dt_util.utcnow())
    engine.async_changed()
    assert item.id in engine.data.review

    with pytest.raises(ServiceValidationError) as refused:
        engine.review_accept(item.id)

    assert refused.value.translation_key == "order_news_open_one_away"
    assert refused.value.translation_placeholders == {"away": "1"}
    assert str(refused.value).startswith(
        "One package of this order is on its way, and you put away 1 more. "
        "Select Edit and add the tracking number of the one that came"
    )
    assert set(_statuses(engine).values()) == {ParcelStatus.SHIPPED}


async def test_a_refusal_counts_the_packages_put_away_apart(
    hass: HomeAssistant,
) -> None:
    """With two packages on their way and one put away, the refusal says
    two are on their way and one was put away (#51)."""
    engine, item = await _store_order_news(hass, packages=3)
    [put_away] = [
        parcel.id
        for parcel in engine.data.parcels.values()
        if parcel.state.tracking_number == "CE111222332DE"
    ]
    archive_parcel(engine.data, put_away, dt_util.utcnow())
    engine.async_changed()

    with pytest.raises(ServiceValidationError) as refused:
        engine.review_accept(item.id)

    assert refused.value.translation_key == "order_news_open_away"
    assert refused.value.translation_placeholders == {"count": "2", "away": "1"}


async def test_accepting_order_news_closes_the_one_package_on_its_way(
    hass: HomeAssistant,
) -> None:
    """With one package of the order on its way, accepting the shop's
    "delivered" e-mail closes it, as the user confirmed (#39 round 1)."""
    engine, item = await _store_order_news(hass, packages=1)

    engine.review_accept(item.id)

    assert _statuses(engine) == {"CE123456785DE": ParcelStatus.DELIVERED}
    assert _note_holder(engine, item) == "CE123456785DE"


async def test_accepting_order_news_after_a_package_came_is_a_note(
    hass: HomeAssistant,
) -> None:
    """Accepted once one of the order's packages came, the shop's
    "delivered" e-mail waiting for another reason is a note on that one and
    closes nothing (#39 round 1)."""
    engine, item = await _store_order_news(hass)
    record = engine.data.messages[item.message]
    other = dataclasses.replace(item, reason=REASON_UNKNOWN_FORMAT)
    engine.add_review(other, record)
    _carrier_delivered(engine, "CE123456785DE")

    engine.review_accept(other.id)

    assert _note_holder(engine, other) == "CE123456785DE"
    assert _statuses(engine) == {
        "CE123456785DE": ParcelStatus.DELIVERED,
        "CE876543216DE": ParcelStatus.SHIPPED,
    }


@pytest.mark.parametrize("known", [True, False], ids=["known-order", "other-order"])
async def test_a_completed_order_is_shipped_when_parcels_knows_it(
    hass: HomeAssistant, hass_storage: dict[str, Any], known: bool
) -> None:
    """A trusted shop's "your order is complete" without a tracking number
    ships an order Parcels knows; another order's waits under Needs review,
    as it did before (#39). It never says the order was delivered."""
    now = datetime.fromisoformat(NOW)
    data = ParcelsData()
    data.engine[REPAIR_KEY] = REPAIR_VERSION
    data.sender("loja-exemplo.example").trusted = True
    order = "#4521" if known else "#7777"
    placed = apply_contribution(
        data,
        contribution(
            "msg:placed#0",
            kind=MailKind.ORDER,
            time=now - timedelta(days=2),
            label="loja-exemplo.example",
            merchant="Loja Exemplo",
            orders=[order],
        ),
        now - timedelta(days=2),
    ).parcel_id
    hass_storage["parcels"] = {
        "version": 1,
        "minor_version": 1,
        "key": "parcels",
        "data": data.as_dict(),
    }
    sent = now - timedelta(hours=1)
    completed = dataclasses.replace(
        load_message(SHOP_MAIL),
        message_id="<completed-4521@loja-exemplo.example>",
        provider_id="completed",
        subject="A sua encomenda em Loja Exemplo está concluída",
        text="Olá Alex,\nA sua encomenda foi processada.\n"
        "[Encomenda #4521] (16 de Novembro de 2026)\n",
        links=(),
        date=sent,
        received=sent,
    )
    client = FakeMailClient()
    client.add(completed)
    add_hub(hass)
    add_mailbox(hass)

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)

    record = engine.data.messages[completed.hash]
    parcel = engine.data.parcels[placed]
    applied = any(o.message == completed.hash for o in parcel.origins.values())
    assert applied is known
    assert parcel.state.status is (
        ParcelStatus.SHIPPED if known else ParcelStatus.ORDERED
    )
    assert all(
        p.state.status is not ParcelStatus.DELIVERED
        for p in engine.data.parcels.values()
    )
    assert (record.state is MessageState.REVIEW) is not known
