"""Tests for the Parcels lock-screen notifier."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Callable
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from itertools import count
import json
import logging
import re
from typing import Any
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.persistent_notification.helpers import (
    _async_get_or_create_notifications,
)
from homeassistant.const import EVENT_CORE_CONFIG_UPDATE, MATCH_ALL
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util, slugify
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.parcels.const import (
    CONF_COLLAPSE_THRESHOLD,
    CONF_CUTOFF_TIME,
    CONF_DASHBOARD_PATH,
    CONF_EXCLUDED_DEVICES,
    CONF_ITEM_NAMES,
    CONF_MUTED_CARRIERS,
    CONF_MUTED_SHOPS,
    CONF_NOTIFY_PERSONS,
    CONF_PIN_ON_LOCK_SCREEN,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_START_TIME,
    CONF_TEST_DEVICE,
    CONF_TEST_MODE,
    DOMAIN,
    PERSISTENT_NOTIFICATION_ID,
    LeftAt,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.customer_returns import mark_return_picked_up
from custom_components.parcels.dedup import (
    archive_parcel,
    mark_delivered,
    merge_by_hand,
    merge_parcels,
    repair_store,
    split_parcel,
    unarchive_parcel,
    undo_auto_merge,
    undo_delivery,
    undo_hand_merge,
    update_parcel,
)
from custom_components.parcels.engine import AddedParcel, add_by_hand
from custom_components.parcels.models import (
    AutoMerge,
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    ParcelState,
    PickupRule,
    ReturnEntry,
    ReturnOrigin,
    Source,
)
from custom_components.parcels.notifier import (
    DEBOUNCE_COOLDOWN,
    QUIET_CHANNEL,
    STATE_KEY,
    DeviceKind,
    Notifier,
    classify_device,
    sounds,
)
from custom_components.parcels.parsers.base import CustomsDue, Eta

from .common import (
    FakeMailClient,
    add_hub,
    add_mailbox,
    async_setup_parcels,
    patch_mail_clients,
)

S = ParcelStatus
TZ = ZoneInfo("Europe/Lisbon")
# A Thursday in summer time (UTC+1), to catch UTC/local mix-ups.
DAY = date(2026, 6, 18)
NEXT_DAY = DAY + timedelta(days=1)
PATH = "/dashboard-parcels/week"
END = "clear_notification"
COMBINED = "parcels-today-20260618"
CART = "mdi:cart-outline"
TRUCK = "mdi:truck-fast"
OUT = "mdi:truck-delivery"
DONE = "mdi:package-check"
SHOP = "mdi:storefront"
ALERT = "mdi:alert-circle-outline"
BOX = "mdi:package-variant-closed"
RETURN = "mdi:package-up"
BLUE = "#039BE5"
ORANGE = "#FFA600"
GREEN = "#43A047"
PURPLE = "#926BC7"
RED = "#DB4437"
PINK = "#E91E63"
# The colour each icon goes with, so expected payloads needn't repeat it.
COLOURS = {
    CART: BLUE,
    TRUCK: BLUE,
    BOX: BLUE,
    OUT: ORANGE,
    DONE: GREEN,
    SHOP: PURPLE,
    ALERT: RED,
    RETURN: PINK,
}
DASH = "\u2013"
SEP = " \u00b7 "
CHECK = "\u2713"
ELLIPSIS = "\u2026"

# What the hub sends iPhones and iPads when its sensors change.
WIDGET_RELOAD = {"message": "update_widgets"}
ALEX = "person.alex_doe"
SAM = "person.sam_example"
JO = "person.jo_tester"
PERSONS = {ALEX: "user-alex", SAM: "user-sam", JO: "user-jo"}

APPLE = "io.robbie.HomeAssistant"
DEVICES: dict[str, dict[str, str]] = {
    "iphone": {"os_name": "iOS", "model": "iPhone17,1", "manufacturer": "Apple"},
    "ipad": {"os_name": "iPadOS", "model": "iPad16,3", "manufacturer": "Apple"},
    "android": {"os_name": "Android", "model": "Pixel 9", "manufacturer": "Google"},
    "mac": {"os_name": "macOS", "model": "MacBookPro18,3", "manufacturer": "Apple"},
}


# What makes news of a parcel out for delivery time-sensitive.
URGENT = {"interruption-level": "time-sensitive"}
URGENT_ANDROID = {"priority": "high"}


def quiet_keys(data: dict[str, Any]) -> set[str]:
    """Return what makes a notification quiet."""
    keys = {"silent", "alert_once"} & data.keys()
    if data.get("push") == {"interruption-level": "passive"}:
        keys.add("push")
    return keys


def replaced_quietly(data: dict[str, Any]) -> bool:
    """Return whether a notification replaces one silently: passive on iOS,
    on Android's quiet channel, so even when the user swiped it away."""
    if data.get("push") == {"interruption-level": "passive"}:
        return True
    return (data.get("channel"), data.get("importance"), data.get("alert_once")) == (
        QUIET_CHANNEL,
        "low",
        True,
    )


def at(hour: int, minute: int = 0, day: date = DAY) -> datetime:
    """Return a wall-clock time in Lisbon."""
    return datetime.combine(day, time(hour, minute), tzinfo=TZ)


def on(day: date = DAY) -> Eta:
    """Return an ETA of one day, without a time window."""
    return Eta(start=day, end=day)


def window(start: int, end: int, day: date = DAY) -> Eta:
    """Return an ETA with a time window, in whole hours."""
    return Eta(start=day, end=day, window_start=time(start), window_end=time(end))


def tag_of(parcel: Parcel, gen: int = 1) -> str:
    """Return the tag of a parcel's activity."""
    suffix = f"-{gen}" if gen > 1 else ""
    return f"parcel-{parcel.id.removeprefix('p_')}{suffix}"


def news_tag(parcel: Parcel) -> str:
    """Return the tag of an iPhone's notification of a parcel's news."""
    return f"{tag_of(parcel)}-news"


def link_of(parcel: Parcel) -> str:
    """Return the dashboard path that opens a parcel's details."""
    return f"{PATH}?parcel={parcel.id}"


def ret_tag(entry: ReturnEntry, gen: int = 1) -> str:
    """Return the tag of a return pickup's activity."""
    suffix = f"-{gen}" if gen > 1 else ""
    return f"return-{entry.id.removeprefix('ret_')}{suffix}"


def _link_of_tag(tag: str) -> str:
    """Return what tapping an activity with a tag opens."""
    if match := re.fullmatch(r"parcel-([0-9a-f]+)(?:-\d+)?", tag):
        return f"{PATH}?parcel=p_{match.group(1)}"
    if match := re.fullmatch(r"return-([0-9a-f]+)(?:-\d+)?", tag):
        return f"{PATH}?return=ret_{match.group(1)}"
    return PATH


def activity(
    tag: str,
    title: str,
    message: str,
    critical: str,
    progress: int,
    icon: str,
    relevance: float,
    *,
    progress_max: int = 4,
    when: datetime | None = None,
    silent: bool = False,
) -> dict[str, Any]:
    """Return the payload that starts or updates a Live Activity."""
    data: dict[str, Any] = {
        "tag": tag,
        "live_update": True,
        "critical_text": critical,
        "progress": progress,
        "progress_max": progress_max,
        "notification_icon": icon,
        "notification_icon_color": COLOURS[icon],
        "progress_bar_color": COLOURS[icon],
        "url": _link_of_tag(tag),
        "relevance_score": relevance,
    }
    if when is not None:
        data |= {"chronometer": True, "when": int(when.timestamp())}
    if silent:
        data["silent"] = True
    return {"title": title, "message": message, "data": data}


def logged(caplog: pytest.LogCaptureFixture) -> str:
    """Return what was logged, without asyncio's notes on slow tasks.

    Their names are numbers, which a PIN can match.
    """
    return "\n".join(
        caplog.handler.format(record)
        for record in caplog.records
        if record.name != "asyncio"
    )


def end(tag: str) -> dict[str, Any]:
    """Return the payload that ends a Live Activity."""
    return {"message": END, "data": {"tag": tag}}


def note(
    kind: str,
    tag: str,
    title: str,
    message: str,
    link: str,
    icon: str,
    *,
    quiet: bool = False,
    urgent: bool | None = None,
    replaced: bool = False,
) -> dict[str, Any]:
    """Return the payload of an iPad's or an Android phone's notification.

    News of a parcel out for delivery is time-sensitive unless it's quiet.
    One ``replaced`` as what the parcel holds changed goes, on Android, on
    the quiet channel.
    """
    data: dict[str, Any]
    urgent = (icon == OUT) if urgent is None else urgent
    if kind == "android":
        data = {
            "tag": tag,
            "clickAction": link,
            "notification_icon": icon,
            "color": COLOURS[icon],
        }
        if quiet or replaced:
            data["alert_once"] = True
            if replaced:
                data["channel"], data["importance"] = QUIET_CHANNEL, "low"
        elif urgent:
            data["priority"] = "high"
    else:
        data = {"tag": tag, "url": link}
        if quiet or replaced:
            data["push"] = {"interruption-level": "passive"}
        elif urgent:
            data["push"] = {"interruption-level": "time-sensitive"}
    return {"title": title, "message": message, "data": data}


def opening(payload: dict[str, Any], parcel: Parcel) -> dict[str, Any]:
    """Return an activity's payload that opens a parcel other than its tag's."""
    payload["data"]["url"] = link_of(parcel)
    return payload


def summary(payloads: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """Return the tag and the message of every payload."""
    return [(payload["data"]["tag"], payload["message"]) for payload in payloads]


def lines(*rows: str) -> str:
    """Join the lines of a Markdown message."""
    return "\n".join(rows)


def persistent(hass: HomeAssistant) -> str | None:
    """Return the message of the persistent notification, if shown."""
    notification = _async_get_or_create_notifications(hass).get(
        PERSISTENT_NOTIFICATION_ID
    )
    return notification["message"] if notification is not None else None


@dataclass
class Phone:
    """A mobile_app device and the calls its notify service received.

    Pushes that bypass the service, as those with a PIN do, have a target.
    """

    device_id: str
    calls: list[ServiceCall]
    service: str = ""
    webhook_id: str = ""
    error: Exception | None = None

    def take(self) -> list[dict[str, Any]]:
        """Return the payloads received so far and forget them.

        Requests to reload widgets (see test_widgets.py) are left out.
        """
        return [payload for payload in self.take_all() if payload != WIDGET_RELOAD]

    def take_all(self) -> list[dict[str, Any]]:
        """Return every payload received so far and forget them."""
        payloads = [dict(call.data) for call in self.calls]
        self.calls.clear()
        return payloads


@dataclass
class Gate:
    """Holds the next notify call until released, as a slow push relay does."""

    entered: asyncio.Event = field(default_factory=asyncio.Event)
    release: asyncio.Event = field(default_factory=asyncio.Event)

    async def wait_entered(self) -> None:
        """Let the loop run until a notify call is held."""
        for _ in range(100):
            if self.entered.is_set():
                return
            await asyncio.sleep(0)
        raise AssertionError("No notify call was made")


class FakePush:
    """mobile_app's notify service, as Parcels calls it directly."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Start without devices."""
        self.hass = hass
        self.phones: dict[str, Phone] = {}

    @property
    def registered_targets(self) -> dict[str, str]:
        """Return the webhook ID behind each notify service, like mobile_app."""
        return {phone.service: webhook for webhook, phone in self.phones.items()}

    async def async_send_message(self, message: str = "", **kwargs: Any) -> None:
        """Record a push to one device, or fail as its service would."""
        target = kwargs["target"]
        assert isinstance(target, list)
        assert len(target) == 1
        phone = self.phones[target[0]]
        if phone.error is not None:
            raise phone.error
        data = {"message": message, **kwargs}
        phone.calls.append(ServiceCall(self.hass, "notify", phone.service, data))


def pinned(payload: dict[str, Any], phone: Phone) -> dict[str, Any]:
    """Return a payload as pushed to a phone without its notify service."""
    return payload | {"target": [phone.webhook_id]}


class FakeHost:
    """The part of the engine the notifier uses."""

    def __init__(self) -> None:
        """Start with an empty store."""
        self.data = ParcelsData()
        self.saves = 0
        # What the start of a new release changed: parcel and status.
        self.placed: dict[str, str] = {}
        # The origins and state of each parcel as the engine started.
        self.started: dict[str, tuple[frozenset[str], ParcelState]] = {}
        # Mailboxes are being read: news waits for them.
        self.reading_mail = False
        self.looks_again = 0

    def look_again_after_mail(self) -> None:
        """Count the asks to look again once the mail is read."""
        self.looks_again += 1

    def visible_parcels(self) -> list[Parcel]:
        """Return the parcels that aren't archived."""
        return [p for p in self.data.parcels.values() if p.archived is None]

    def async_schedule_save(self) -> None:
        """Count the saves."""
        self.saves += 1

    def placed_again(self) -> dict[str, str]:
        """Return what the start of a new release changed, once."""
        placed, self.placed = self.placed, {}
        return placed

    def started_with(self) -> dict[str, tuple[frozenset[str], ParcelState]]:
        """Return the origins and state of each parcel as the engine started, once."""
        started, self.started = self.started, {}
        return started


class Env:
    """The world around one notifier: persons, phones, parcels and time."""

    def __init__(self, hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
        """Add the persons."""
        self.hass = hass
        self.freezer = freezer
        self.host = FakeHost()
        self.entry: MockConfigEntry | None = None
        self.notifier: Notifier | None = None
        self._numbers = count(1)
        for entity_id, user_id in PERSONS.items():
            hass.states.async_set(entity_id, "home", {"user_id": user_id})
        self.entries: dict[str, MockConfigEntry] = {}
        self.tokens: dict[str, dict[str, dict[str, Any]]] = {}
        # Whether iPhones report the token of each activity they start at once.
        self.auto_token = True
        # Holds the next call to a phone's notify service while set.
        self.gate: Gate | None = None
        self.push = FakePush(hass)
        hass.data["mobile_app"] = {
            "config_entries": self.entries,
            "notify": self.push,
            "live_activity_tokens": self.tokens,
            "push_channel": {},
        }

    def phone(
        self,
        name: str,
        person: str,
        kind: str = "iphone",
        *,
        service: bool = True,
        error: Exception | None = None,
    ) -> Phone:
        """Add a mobile_app device of a person, with its notify service."""
        slug = slugify(name)
        entry = MockConfigEntry(
            domain="mobile_app",
            title=name,
            data={
                "app_data": {},
                "app_id": APPLE
                if kind != "android"
                else "io.homeassistant.companion.android",
                "app_name": "Home Assistant",
                "app_version": "2026.11",
                "device_id": f"app-{slug}",
                "device_name": name,
                "os_version": "26.1",
                "supports_encryption": False,
                "user_id": PERSONS[person],
                "webhook_id": f"webhook-{slug}",
                **DEVICES[kind],
            },
        )
        entry.add_to_hass(self.hass)
        self.entries[f"webhook-{slug}"] = entry
        device = dr.async_get(self.hass).async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={("mobile_app", f"app-{slug}")},
            name=name,
        )
        calls: list[ServiceCall] = []
        phone = Phone(device.id, calls, f"mobile_app_{slug}", f"webhook-{slug}", error)
        if service:

            async def handle(call: ServiceCall) -> None:
                if (gate := self.gate) is not None and not gate.entered.is_set():
                    gate.entered.set()
                    await gate.release.wait()
                calls.append(call)
                if error is not None:
                    raise error
                if kind == "iphone":
                    self._activity_reported(phone, call)

            self.hass.services.async_register("notify", phone.service, handle)
            self.push.phones[phone.webhook_id] = phone
        return phone

    def _activity_reported(self, phone: Phone, call: ServiceCall) -> None:
        """Do what the iPhone app does: report a started activity's token.

        mobile_app starts an activity when it holds no valid token for the tag,
        and forgets the token when it ends one.
        """
        data = call.data.get("data") or {}
        tag = data.get("tag")
        if not isinstance(tag, str):
            return
        if call.data.get("message") == END:
            self.untoken(phone, tag)
            return
        if not data.get("live_update") or not self.auto_token:
            return
        stored = self.tokens.get(phone.webhook_id, {}).get(tag)
        if stored is None or stored["expires_at"] <= dt_util.utcnow().timestamp():
            self.token(phone, tag)

    def token(self, phone: Phone, tag: str, expires: datetime | None = None) -> None:
        """Store the push token an iPhone sent for one of its activities."""
        moment = expires or dt_util.utcnow() + timedelta(hours=12)
        self.tokens.setdefault(phone.webhook_id, {})[tag] = {
            "token": "made-up-token",
            "expires_at": moment.timestamp(),
        }

    def untoken(self, phone: Phone, tag: str) -> None:
        """Forget an activity's push token, as mobile_app does when it ends."""
        self.tokens.get(phone.webhook_id, {}).pop(tag, None)

    def hub(self, **options: Any) -> MockConfigEntry:
        """Add the hub entry; Alex and Sam are notified unless told otherwise."""
        self.entry = MockConfigEntry(
            domain=DOMAIN,
            title="Parcels",
            options={CONF_NOTIFY_PERSONS: [ALEX, SAM]} | options,
        )
        self.entry.add_to_hass(self.hass)
        return self.entry

    def parcel(
        self,
        status: ParcelStatus = S.IN_TRANSIT,
        eta: Eta | None = None,
        *,
        merchant: str | None = "Amazon",
        carrier: str | None = "dpd",
        items: tuple[str, ...] = (),
        owners: tuple[str, ...] = (),
        private: bool = False,
        pickup_point: str | None = None,
        pickup_code: str | None = None,
        when: datetime | None = None,
        name: str | None = None,
        order_numbers: tuple[str, ...] = (),
        next_attempt: date | None = None,
    ) -> Parcel:
        """Add a parcel whose only event is its current status."""
        number = next(self._numbers)
        moment = when or dt_util.utcnow()
        origin = Origin(
            id=f"origin-{number}",
            source=Source.PARSER,
            time=moment,
            carrier=carrier,
            tracking_number=f"TEST{number:08d}" if carrier else None,
            merchant=merchant,
            order_numbers=order_numbers,
            items=items,
            owners=owners,
            pickup_point=pickup_point,
            pickup_code=pickup_code,
            name=name,
        )
        parcel = Parcel(
            id=f"p_{number:012x}",
            created=moment,
            updated=moment,
            origins={origin.id: origin},
            events=[
                ParcelEvent(
                    time=moment,
                    source=Source.PARSER,
                    origin=origin.id,
                    status=status,
                    eta=eta,
                    force=True,
                    next_attempt=next_attempt,
                )
            ],
            private=private,
        )
        self.host.data.parcels[parcel.id] = parcel
        return parcel

    def change(
        self,
        parcel: Parcel,
        status: ParcelStatus | None = None,
        *,
        eta: Eta | None = None,
        when: datetime | None = None,
        undated: bool = False,
        timeless: bool = False,
        sent: datetime | None = None,
        pickup_point: str | None = None,
        pickup_code: str | None = None,
        collect_by: date | None = None,
        next_attempt: date | None = None,
        left_at: LeftAt | None = None,
        label: str = "",
        available_from: date | None = None,
    ) -> None:
        """Add an event to a parcel and tell the notifier.

        With ``sent``, the event comes from an e-mail sent then, which may
        name a pickup point and a code; an event at the time its e-mail was
        sent has only that time. ``label`` is the e-mail's sender domain.
        ``timeless`` gives the day without the time. As news does, it
        replaces a delivery Parcels only inferred.
        """
        moment = when or dt_util.utcnow()
        parcel.events = [event for event in parcel.events if not event.inferred]
        origin: str | None = None
        if sent is not None:
            origin = f"origin-{next(self._numbers)}"
            parcel.origins[origin] = Origin(
                id=origin,
                source=Source.PARSER,
                time=sent,
                label=label,
                pickup_point=pickup_point,
                pickup_code=pickup_code,
            )
        assert pickup_point is None or origin is not None
        assert pickup_code is None or origin is not None
        parcel.events.append(
            ParcelEvent(
                time=moment,
                source=Source.PARSER,
                origin=origin,
                status=status,
                eta=eta,
                force=True,
                undated=undated or timeless,
                timeless=timeless,
                by=moment if undated or timeless else None,
                collect_by=collect_by,
                next_attempt=next_attempt,
                left_at=left_at,
                available_from=available_from,
            )
        )
        parcel.touch(moment)
        self.changed()

    def infer(self, parcel: Parcel) -> None:
        """Deliver a parcel as another package of its shipment was, and tell."""
        moment = dt_util.utcnow()
        parcel.events.append(
            ParcelEvent(
                time=moment,
                source=Source.PARSER,
                status=S.DELIVERED,
                kind=MailKind.DELIVERED,
                label="shipment",
                inferred=True,
            )
        )
        parcel.touch(moment)
        self.changed()

    def uninfer(self, parcel: Parcel) -> None:
        """Take back an inferred delivery, as the user can, and tell."""
        parcel.events = [event for event in parcel.events if not event.inferred]
        parcel.delivery_rejected = True
        parcel.touch(dt_util.utcnow())
        self.changed()

    def ret(
        self,
        merchant: str | None = "Zalando",
        carrier: str | None = "ctt",
        pickup: date | None = DAY,
        *,
        items: tuple[str, ...] = (),
        owners: tuple[str, ...] = (),
        private: bool = False,
        order_numbers: tuple[str, ...] = (),
        received: bool = False,
        rule: PickupRule = PickupRule.EMAIL,
        sent: datetime | None = None,
    ) -> ReturnEntry:
        """Add a return whose one e-mail gives its pickup day.

        With ``sent``, the e-mail is older than the return.
        """
        number = next(self._numbers)
        moment = dt_util.utcnow()
        origin = ReturnOrigin(
            message=f"m-{number}",
            time=sent or moment,
            merchant=merchant,
            order_numbers=order_numbers,
            items=items,
            carrier=carrier,
            pickup=pickup,
            pickup_rule=rule if pickup is not None else None,
            received=received,
            owners=owners,
        )
        entry = ReturnEntry(
            id=f"ret_{number:012x}",
            created=moment,
            updated=moment,
            origins={origin.message: origin},
            private=private,
        )
        self.host.data.returns[entry.id] = entry
        return entry

    def picked_up(self, entry: ReturnEntry, picked_up: bool = True) -> None:
        """Mark a return picked up, or take that back, and tell the notifier."""
        mark_return_picked_up(self.host.data, entry.id, picked_up, dt_util.utcnow())
        self.changed()

    def changed(self) -> None:
        """Tell the notifier the data changed."""
        assert self.notifier is not None
        self.notifier.async_parcels_changed()

    async def start(self) -> Notifier:
        """Create and start the notifier."""
        entry = self.entry or self.hub()
        self.notifier = Notifier(self.hass, entry, self.host)
        await self.notifier.async_start()
        await self.hass.async_block_till_done()
        return self.notifier

    async def restart(self, starting: Callable[[], None] | None = None) -> Notifier:
        """Stop the notifier and start a new one from the stored state.

        As the engine starts, it notes what each parcel is made of; then
        ``starting`` changes the parcels, as the engine's start may, without
        telling the notifier.
        """
        assert self.notifier is not None
        await self.notifier.async_stop()
        self.host.data.engine = json.loads(json.dumps(self.host.data.engine))
        self.host.started = {
            parcel_id: (frozenset(parcel.origins), parcel.state)
            for parcel_id, parcel in self.host.data.parcels.items()
        }
        if starting is not None:
            starting()
        return await self.start()

    async def goto(self, moment: datetime) -> None:
        """Move the clock and run what is due."""
        self.freezer.move_to(moment)
        async_fire_time_changed(self.hass)
        await self.hass.async_block_till_done()

    async def settle(self) -> None:
        """Let the debouncer run."""
        self.freezer.tick(timedelta(seconds=DEBOUNCE_COOLDOWN + 1))
        async_fire_time_changed(self.hass)
        await self.hass.async_block_till_done()


@pytest.fixture
async def env(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> AsyncGenerator[Env]:
    """Return a world at 07:00 on a Thursday in Lisbon."""
    await hass.config.async_set_time_zone("Europe/Lisbon")
    freezer.move_to(at(7))
    world = Env(hass, freezer)
    yield world
    if world.notifier is not None:
        await world.notifier.async_stop()


@pytest.mark.parametrize(
    ("data", "kind"),
    [
        ({"os_name": "iOS", "model": "iPhone17,1"}, DeviceKind.IPHONE),
        ({"os_name": "iPadOS", "model": "iPad16,3"}, DeviceKind.IPAD),
        ({"os_name": "iOS", "model": "iPad13,4"}, DeviceKind.IPAD),
        ({"os_name": "Android", "model": "Pixel 9"}, DeviceKind.ANDROID),
        ({"app_id": "io.homeassistant.companion.android.minimal"}, DeviceKind.ANDROID),
        ({"os_name": "macOS", "model": "MacBookPro18,3"}, DeviceKind.OTHER),
        ({"os_name": "watchOS", "model": "Watch7,1"}, DeviceKind.OTHER),
        ({"os_name": "Linux"}, DeviceKind.OTHER),
        ({}, DeviceKind.OTHER),
    ],
)
def test_classify_device(data: dict[str, str], kind: DeviceKind) -> None:
    """Devices are told apart from their mobile_app registration."""
    assert classify_device(data) is kind


async def test_routing(env: Env, hass: HomeAssistant) -> None:
    """Only the chosen persons' devices are notified, each in its own way."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    mac = env.phone("Alex MacBook", ALEX, "mac")
    android = env.phone("Sam Pixel", SAM, "android")
    excluded = env.phone("Sam iPhone", SAM)
    stranger = env.phone("Jo iPhone", JO)
    everyone = async_mock_service(hass, "notify", "notify")
    env.hub(**{CONF_EXCLUDED_DEVICES: [excluded.device_id]})
    parcel = env.parcel(eta=window(13, 14))
    await env.start()
    await env.goto(at(8))
    assert iphone.take() == [
        activity(
            tag_of(parcel),
            "Amazon",
            f"Expected today 13:00{DASH}14:00{SEP}DPD",
            f"13{DASH}14h",
            2,
            TRUCK,
            0.5,
        )
    ]
    assert ipad.take() == android.take() == []

    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=window(13, 14))
    await env.settle()
    message = f"Out for delivery 13:00{DASH}14:00{SEP}DPD"
    assert iphone.take() == [
        activity(tag_of(parcel), "Amazon", message, f"13{DASH}14h", 3, OUT, 0.9)
    ]
    assert ipad.take() == [
        {
            "title": "Amazon",
            "message": message,
            "data": {
                "tag": tag_of(parcel),
                "url": link_of(parcel),
                "push": {"interruption-level": "time-sensitive"},
            },
        }
    ]
    assert android.take() == [
        {
            "title": "Amazon",
            "message": message,
            "data": {
                "tag": tag_of(parcel),
                "clickAction": link_of(parcel),
                "notification_icon": OUT,
                "color": ORANGE,
                "priority": "high",
            },
        }
    ]

    await env.goto(at(10, 42))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    delivered = [(tag_of(parcel), f"Delivered {CHECK} 10:42{SEP}DPD")]
    assert summary(iphone.take()) == delivered
    assert summary(ipad.take()) == delivered
    assert summary(android.take()) == delivered

    env.changed()
    await env.settle()
    assert iphone.take() == ipad.take() == android.take() == []
    assert mac.calls == excluded.calls == stranger.calls == everyone == []


async def test_muted_shops_and_carriers_notify_no_one(
    env: Env, hass: HomeAssistant
) -> None:
    """A muted shop's or carrier's parcels start and notify nothing.

    The persistent notification still lists them, unmuting them brings their
    activities back, and muting one that runs ends it.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    entry = env.hub(**{CONF_MUTED_SHOPS: ["Amazon.es"], CONF_MUTED_CARRIERS: ["gls"]})
    amazon = env.parcel(eta=on())
    gls = env.parcel(eta=on(), merchant="Zalando", carrier="gls")
    shown = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    await env.start()
    await env.goto(at(8))
    assert summary(iphone.take()) == [(tag_of(shown), f"Expected today{SEP}DPD")]

    await env.goto(at(9))
    env.change(amazon, S.OUT_FOR_DELIVERY, eta=on())
    env.change(gls, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    assert iphone.take() == ipad.take() == []
    assert persistent(hass) == lines(
        "**3 parcels today**",
        "",
        f"- Amazon{SEP}DPD{SEP}Out for delivery",
        f"- Zalando{SEP}GLS{SEP}Out for delivery",
        f"- Zalando{SEP}DPD{SEP}Expected today",
        "",
        f"[Open Parcels]({PATH})",
    )

    hass.config_entries.async_update_entry(
        entry, options={CONF_NOTIFY_PERSONS: [ALEX, SAM]}
    )
    env.changed()
    await env.settle()
    assert sorted(summary(iphone.take())) == sorted(
        [
            (tag_of(amazon), f"Out for delivery{SEP}DPD"),
            (tag_of(gls), f"Out for delivery{SEP}GLS"),
        ]
    )

    hass.config_entries.async_update_entry(
        entry, options={CONF_NOTIFY_PERSONS: [ALEX, SAM], CONF_MUTED_CARRIERS: ["gls"]}
    )
    env.changed()
    await env.settle()
    assert summary(iphone.take()) == [(tag_of(gls), END)]


async def test_muting_takes_a_parcels_notification_off(
    env: Env, hass: HomeAssistant
) -> None:
    """Muting a parcel takes its notification off iPads and Android phones too.

    Once unmuted, also after a restart, it comes back quietly: what it got
    while muted isn't news. Delivered meanwhile, it starts no activity on an
    iPhone, which gets the delivery quietly on its news tag.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Alex Pixel", ALEX, "android")
    entry = env.hub()
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="gls")
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    assert (
        summary(ipad.take())
        == summary(pixel.take())
        == [(tag_of(parcel), f"Out for delivery{SEP}GLS")]
    )

    iphone.take()

    muted = {**entry.options, CONF_MUTED_CARRIERS: ["gls"]}
    hass.config_entries.async_update_entry(entry, options=muted)
    env.changed()
    await env.settle()
    assert ipad.take() == pixel.take() == [end(tag_of(parcel))]
    assert [payload["message"] for payload in iphone.take()] == [END]

    await env.goto(at(10))
    env.change(parcel, S.DELIVERED, when=at(10))
    await env.settle()
    await env.restart()
    assert iphone.take() == ipad.take() == pixel.take() == []

    unmuted = {key: value for key, value in muted.items() if key != CONF_MUTED_CARRIERS}
    hass.config_entries.async_update_entry(entry, options=unmuted)
    env.changed()
    await env.settle()
    [restored] = ipad.take()
    [android] = pixel.take()
    [back] = iphone.take()
    assert (
        restored["message"] == android["message"] == f"Delivered \u2713 10:00{SEP}GLS"
    )
    assert summary([back]) == [(news_tag(parcel), restored["message"])]
    assert restored["data"]["push"] == {"interruption-level": "passive"}
    assert back["data"]["push"] == {"interruption-level": "passive"}
    assert android["data"]["alert_once"] is True


async def test_only_quiet_hours_hold_news_back(env: Env) -> None:
    """News goes outside quiet hours, also before the start and after the cut-off.

    Live Activities keep their own start time and cut-off: before the start
    time an iPhone gets the news with its activity, and after the cut-off as
    a notification on its news tag, until quiet hours start.
    """
    env.hub(
        **{
            CONF_START_TIME: "07:00:00",
            CONF_CUTOFF_TIME: "22:00:00",
            CONF_QUIET_START: "23:00:00",
            CONF_QUIET_END: "06:00:00",
        }
    )
    env.freezer.move_to(at(5, 30))
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    other = env.parcel(eta=on(), merchant="Fnac", carrier="ctt")
    await env.start()
    assert iphone.take() == ipad.take() == pixel.take() == []
    await env.goto(at(6, 30))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    out = [(tag_of(parcel), f"Out for delivery{SEP}DPD")]
    assert summary(ipad.take()) == summary(pixel.take()) == out
    assert iphone.take() == []

    await env.goto(at(7))
    started = {payload["data"]["tag"]: payload for payload in iphone.take()}
    assert started[tag_of(parcel)]["message"] == f"Out for delivery{SEP}DPD"
    await env.goto(at(22))
    iphone.take()

    await env.goto(at(22, 30))
    env.change(parcel, S.DELIVERED, when=at(22, 30))
    await env.settle()
    delivered = f"Delivered {CHECK} 22:30{SEP}DPD"
    assert (
        summary(ipad.take()) == summary(pixel.take()) == [(tag_of(parcel), delivered)]
    )
    assert summary(iphone.take()) == [(news_tag(parcel), delivered)]

    await env.goto(at(23, 30))
    env.change(other, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    assert iphone.take() == ipad.take() == pixel.take() == []


async def test_a_delivery_held_through_midnight_goes_when_quiet_hours_end(
    env: Env,
) -> None:
    """A delivery in the evening reaches every phone once quiet hours end.

    The parcel joins no later day, so its news waits through midnight, as
    news does within a day, and goes once: on the news tag of an iPhone,
    whose activity ended at the cut-off.
    """
    env.hub()
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    out = [(tag_of(parcel), f"Out for delivery{SEP}DPD")]
    assert summary(ipad.take()) == summary(pixel.take()) == out
    await env.goto(at(23, 20))
    iphone.take()
    env.change(parcel, S.DELIVERED, when=at(23, 20))
    await env.settle()
    await env.goto(at(7, 59, NEXT_DAY))
    assert iphone.take() == ipad.take() == pixel.take() == []

    await env.goto(at(8, 0, NEXT_DAY))
    delivered = f"Delivered {CHECK} yesterday 23:20{SEP}DPD"
    assert (
        summary(ipad.take()) == summary(pixel.take()) == [(tag_of(parcel), delivered)]
    )
    assert summary(iphone.take()) == [(news_tag(parcel), delivered)]
    await env.goto(at(12, 0, NEXT_DAY))
    assert iphone.take() == ipad.take() == pixel.take() == []


async def test_what_quiet_hours_held_alerts_each_device_once(env: Env) -> None:
    """As they end, a device's first notification alerts; the rest are quiet.

    Not time-sensitive either. On Android, quiet is on its own channel, of
    low importance. An iPhone's Live Activity starts first, as it can't start
    quietly. News after those first 2 minutes alerts again.
    """
    env.hub()
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    first = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    second = env.parcel(eta=on(), merchant="IKEA", carrier="ctt")
    third = env.parcel(eta=on(NEXT_DAY), merchant="Fnac", carrier="ctt")
    await env.start()
    await env.goto(at(9))
    await env.goto(at(23, 20))
    for parcel in (first, second):
        env.change(parcel, S.DELIVERED, when=at(23, 20))
    await env.settle()
    iphone.take()
    ipad.take()
    pixel.take()

    await env.goto(at(8, 0, NEXT_DAY))
    first_pushes = []
    for phone in (iphone, ipad, pixel):
        payloads = phone.take()
        news = [payload for payload in payloads if "live_update" not in payload["data"]]
        assert len(news) == 2
        assert [payload for payload in payloads if sounds(payload)] == [payloads[0]]
        assert quiet_keys(news[-1]["data"]) == {
            "alert_once" if phone is pixel else "push"
        }
        if phone is pixel:
            quiet = news[-1]["data"]
            assert (quiet["channel"], quiet["importance"]) == (QUIET_CHANNEL, "low")
            assert "priority" not in quiet
        first_pushes.append(payloads[0])
    assert ["live_update" in push["data"] for push in first_pushes] == [
        True,
        False,
        False,
    ]
    await env.goto(at(8, 2, NEXT_DAY))
    env.change(third, S.OUT_FOR_DELIVERY)
    await env.settle()
    [out] = ipad.take()
    assert out["data"]["push"] == URGENT


def part_alert(number: int) -> dict[str, Any]:
    """Return a notification as another part of Parcels sends one."""
    return {
        "title": f"Alert {number}",
        "message": "A parcel needs attention.",
        "data": {"tag": f"parcels-part-{number}"},
    }


def alerted(payloads: list[dict[str, Any]]) -> dict[str, bool]:
    """Return whether each notification alerted, by tag."""
    return {payload["data"]["tag"]: sounds(payload) for payload in payloads}


async def test_parts_sending_at_once_as_quiet_hours_end_alert_once(env: Env) -> None:
    """Several parts sending to a device at the same moment alert it once.

    The first push claims the device before it goes, even while a slow push
    relay holds it, and the others wait for it, then come quietly.
    """
    env.hub()
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    notifier = await env.start()
    await env.goto(at(9))
    await env.goto(at(8, 0, NEXT_DAY))
    assert ipad.take() == pixel.take() == []

    env.gate = gate = Gate()
    sends = [
        asyncio.create_task(
            notifier.async_notify(phone.service, kind, part_alert(number))
        )
        for phone, kind in ((ipad, DeviceKind.IPAD), (pixel, DeviceKind.ANDROID))
        for number in range(3)
    ]
    await gate.wait_entered()
    gate.release.set()
    assert await asyncio.gather(*sends) == [True] * 6
    for phone in (ipad, pixel):
        assert alerted(phone.take()) == {
            "parcels-part-0": True,
            "parcels-part-1": False,
            "parcels-part-2": False,
        }


async def test_an_alert_that_fails_gives_the_device_back(env: Env) -> None:
    """A push that fails gives back its claim on the device: the next alerts."""
    env.hub()
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    notifier = await env.start()
    await env.goto(at(9))
    await env.goto(at(8, 0, NEXT_DAY))
    received: list[dict[str, Any]] = []
    failures = [HomeAssistantError("The push relay is down")]

    async def handle(call: ServiceCall) -> None:
        await asyncio.sleep(0)
        if failures:
            raise failures.pop()
        received.append(dict(call.data))

    env.hass.services.async_register("notify", ipad.service, handle)
    sent = await asyncio.gather(
        *(
            notifier.async_notify(ipad.service, DeviceKind.IPAD, part_alert(number))
            for number in range(3)
        )
    )
    assert sent == [False, True, True]
    assert alerted(received) == {"parcels-part-1": True, "parcels-part-2": False}


async def test_a_gentle_notification_waits_for_an_alert_on_its_way(
    env: Env,
) -> None:
    """A gentle notification sent while an alert is on its way comes quietly."""
    env.hub()
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    notifier = await env.start()
    await env.goto(at(10))
    env.gate = gate = Gate()
    news = asyncio.create_task(
        notifier.async_notify(ipad.service, DeviceKind.IPAD, part_alert(1))
    )
    await gate.wait_entered()
    gentle = asyncio.create_task(
        notifier.async_notify(ipad.service, DeviceKind.IPAD, part_alert(2), gentle=True)
    )
    await asyncio.sleep(0)
    gate.release.set()
    assert await news
    assert await gentle
    assert alerted(ipad.take()) == {"parcels-part-1": True, "parcels-part-2": False}


async def test_as_quiet_hours_end_the_devices_own_news_goes_first(env: Env) -> None:
    """Another part's alert as quiet hours end waits for the devices' news.

    An iPhone's Live Activity starts first, and its start is the iPhone's one
    alert; the other part's alert then comes quietly.
    """
    env.hub()
    iphone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on(NEXT_DAY), merchant="Zalando", carrier="dpd")
    notifier = await env.start()
    await env.goto(at(9))
    iphone.take()

    # The other part's timer fires before the notifier's.
    env.freezer.move_to(at(8, 0, NEXT_DAY))
    assert await notifier.async_notify(iphone.service, DeviceKind.IPHONE, part_alert(1))
    start, alert = iphone.take()
    assert start["data"]["tag"] == tag_of(parcel)
    assert sounds(start)
    assert alert["data"]["tag"] == "parcels-part-1"
    assert alert["data"]["push"] == {"interruption-level": "passive"}
    await env.goto(at(8, 0, NEXT_DAY))
    assert iphone.take() == []


async def test_a_cancelled_alert_gives_the_device_back(env: Env) -> None:
    """An alert cancelled on its way gives back its claim: the next one alerts."""
    env.hub()
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    notifier = await env.start()
    await env.goto(at(10))
    env.gate = gate = Gate()
    first = asyncio.create_task(
        notifier.async_notify(ipad.service, DeviceKind.IPAD, part_alert(1))
    )
    await gate.wait_entered()
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    assert await notifier.async_notify(
        ipad.service, DeviceKind.IPAD, part_alert(2), gentle=True
    )
    assert alerted(ipad.take()) == {"parcels-part-2": True}


async def test_a_release_cancelled_on_its_way_is_done_again(env: Env) -> None:
    """As quiet hours end, a cancelled evaluation doesn't count as their release.

    The next part's alert waits for one that finishes: the iPhone's Live
    Activity starts first, and the alert comes quietly.
    """
    env.hub()
    iphone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on(NEXT_DAY), merchant="Zalando", carrier="dpd")
    notifier = await env.start()
    await env.goto(at(9))
    iphone.take()

    env.freezer.move_to(at(8, 0, NEXT_DAY))
    env.gate = gate = Gate()
    first = asyncio.create_task(
        notifier.async_notify(iphone.service, DeviceKind.IPHONE, part_alert(1))
    )
    await gate.wait_entered()
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    assert iphone.take() == []
    assert await notifier.async_notify(iphone.service, DeviceKind.IPHONE, part_alert(2))
    start, alert = iphone.take()
    assert start["data"]["tag"] == tag_of(parcel)
    assert sounds(start)
    assert alert["data"]["tag"] == "parcels-part-2"
    assert not sounds(alert)


async def test_news_read_while_a_push_waits_for_its_device_isnt_sent_stale(
    env: Env, hass: HomeAssistant
) -> None:
    """A round's push that waited for another alert to its device checks again.

    News read meanwhile starts the round over: the device hears what holds,
    not what no longer does.
    """
    env.hub()
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    notifier = await env.start()
    await env.goto(at(10))
    ipad.take()

    env.gate = gate = Gate()
    other = asyncio.create_task(
        notifier.async_notify(ipad.service, DeviceKind.IPAD, part_alert(1))
    )
    await gate.wait_entered()
    env.change(parcel, S.OUT_FOR_DELIVERY)
    env.freezer.tick(timedelta(seconds=DEBOUNCE_COOLDOWN + 1))
    async_fire_time_changed(hass)
    for _ in range(100):
        await asyncio.sleep(0)
    env.change(parcel, S.DELIVERED)
    gate.release.set()
    assert await other
    await hass.async_block_till_done()
    messages = [payload["message"] for payload in ipad.take()]
    assert messages[0] == "A parcel needs attention."
    assert [message.split(" ")[0] for message in messages[1:]] == ["Delivered"]


async def test_only_what_quiet_hours_held_comes_quietly(env: Env) -> None:
    """News after quiet hours end keeps its level, and so does time-sensitive news.

    Two parcels that went out for delivery during them both alert as they
    end. A minute later, a parcel going out for delivery is time-sensitive,
    and a delivery then alerts; a delivery during them, read only then,
    comes quietly.
    """
    env.hub()
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    early = env.parcel(eta=on(NEXT_DAY), merchant="Zalando", carrier="dpd")
    earlier = env.parcel(eta=on(NEXT_DAY), merchant="IKEA", carrier="ctt")
    going = env.parcel(eta=on(NEXT_DAY), merchant="Fnac", carrier="ctt")
    done = env.parcel(eta=on(NEXT_DAY), merchant="Worten", carrier="gls")
    read_late = env.parcel(eta=on(NEXT_DAY), merchant="Decathlon", carrier="seur")
    await env.start()
    await env.goto(at(9))
    await env.goto(at(7, 30, NEXT_DAY))
    env.change(early, S.OUT_FOR_DELIVERY)
    env.change(earlier, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert ipad.take() == pixel.take() == []

    await env.goto(at(8, 0, NEXT_DAY))
    for phone, (key, mark) in ((ipad, ("push", URGENT)), (pixel, ("priority", "high"))):
        payloads = phone.take()
        assert len(payloads) == 2
        assert all(sounds(payload) for payload in payloads)
        assert all(payload["data"][key] == mark for payload in payloads)

    await env.goto(at(8, 0, NEXT_DAY) + timedelta(seconds=46))
    env.change(going, S.OUT_FOR_DELIVERY)
    await env.settle()
    [out] = ipad.take()
    assert out["data"]["push"] == URGENT
    [out] = pixel.take()
    assert out["data"]["priority"] == "high"
    assert sounds(out)

    env.change(done, S.DELIVERED)
    await env.settle()
    for phone in (ipad, pixel):
        [news] = phone.take()
        assert sounds(news)

    env.change(read_late, S.DELIVERED, when=at(7, 40, NEXT_DAY))
    await env.settle()
    for phone in (ipad, pixel):
        [news] = phone.take()
        assert not sounds(news)


async def test_a_delivery_before_the_day_opens_goes_when_quiet_hours_end(
    env: Env,
) -> None:
    """A parcel of today delivered during quiet hours gets one notification.

    The day's board is built once the day opens, and a delivered parcel joins
    none: its delivery goes once quiet hours end, on the news tag of an
    iPhone, as no activity shows it.
    """
    env.hub()
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    await env.start()
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    await env.goto(at(7, 30))
    env.change(parcel, S.DELIVERED, when=at(7, 30))
    await env.settle()
    assert iphone.take() == ipad.take() == pixel.take() == []

    await env.goto(at(8))
    delivered = f"Delivered {CHECK} 07:30{SEP}DPD"
    assert (
        summary(ipad.take()) == summary(pixel.take()) == [(tag_of(parcel), delivered)]
    )
    assert summary(iphone.take()) == [(news_tag(parcel), delivered)]
    await env.goto(at(12))
    assert iphone.take() == ipad.take() == pixel.take() == []


async def test_a_delivery_before_the_start_time_reaches_an_iphone(env: Env) -> None:
    """Before the start time, an iPhone hears of a delivery as a notification.

    Its Live Activities bring the day's news as they start, but a delivered
    parcel starts none, so the delivery comes on its news tag, outside quiet
    hours, as iPads and Android phones hear of it.
    """
    env.hub(
        **{
            CONF_START_TIME: "07:00:00",
            CONF_CUTOFF_TIME: "22:00:00",
            CONF_QUIET_START: "23:00:00",
            CONF_QUIET_END: "05:00:00",
        }
    )
    env.freezer.move_to(at(5))
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    await env.start()
    await env.goto(at(5, 30))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    out = [(tag_of(parcel), f"Out for delivery{SEP}DPD")]
    assert summary(ipad.take()) == summary(pixel.take()) == out
    assert iphone.take() == []

    await env.goto(at(6))
    env.change(parcel, S.DELIVERED, when=at(6))
    await env.settle()
    delivered = f"Delivered {CHECK} 06:00{SEP}DPD"
    assert (
        summary(ipad.take()) == summary(pixel.take()) == [(tag_of(parcel), delivered)]
    )
    assert summary(iphone.take()) == [(news_tag(parcel), delivered)]
    await env.goto(at(12))
    assert iphone.take() == ipad.take() == pixel.take() == []


async def test_last_nights_delivery_taken_back_to_today_is_replaced(env: Env) -> None:
    """A delivery the morning round released, taken back to today, is replaced.

    iPads and Android phones get the parcel's news quietly in its place, as
    within a day; on an iPhone the parcel's Live Activity takes its place.
    """
    env.hub()
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    await env.start()
    await env.goto(at(15))
    env.change(parcel, S.IN_TRANSIT, eta=on(NEXT_DAY))
    await env.settle()
    await env.goto(at(23, 20))
    mark_delivered(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    await env.goto(at(8, 0, NEXT_DAY))
    for phone in (iphone, ipad, pixel):
        phone.take()

    await env.goto(at(9, 0, NEXT_DAY))
    undo_delivery(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    [back] = ipad.take()
    [android] = pixel.take()
    assert (
        summary([back])
        == summary([android])
        == [(tag_of(parcel), f"Expected today{SEP}DPD")]
    )
    assert back["data"]["push"] == {"interruption-level": "passive"}
    assert android["data"]["alert_once"] is True
    sent = iphone.take()
    assert summary(sent)[0] == (tag_of(parcel), f"Expected today{SEP}DPD")
    assert end(news_tag(parcel)) in sent


async def test_a_released_delivery_taken_back_leaves_no_iphone_notification(
    env: Env,
) -> None:
    """A delivery released as quiet hours end, undone that morning, leaves no trace.

    iPads replace it quietly; on an iPhone the parcel's Live Activity starts
    and its "Delivered" notification goes.
    """
    env.hub()
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    await env.start()
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    await env.goto(at(7, 30))
    mark_delivered(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    await env.goto(at(8))
    delivered = f"Delivered {CHECK} 07:30{SEP}DPD"
    assert summary(iphone.take()) == [(news_tag(parcel), delivered)]
    assert summary(ipad.take()) == [(tag_of(parcel), delivered)]

    await env.goto(at(9))
    undo_delivery(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    out = f"Out for delivery{SEP}DPD"
    sent = iphone.take()
    assert summary(sent)[0] == (tag_of(parcel), out)
    assert end(news_tag(parcel)) in sent
    [back] = ipad.take()
    assert summary([back]) == [(tag_of(parcel), out)]
    assert back["data"]["push"] == {"interruption-level": "passive"}


async def test_news_held_on_both_sides_of_midnight_goes_when_quiet_hours_end(
    env: Env,
) -> None:
    """Quiet hours through midnight release what they held before and after it.

    After the cut-off, news comes as notifications, on iPhones too, until
    quiet hours start. Deliveries during them, before or after midnight,
    replace that news once they end, before the start time too.
    """
    env.hub(
        **{
            CONF_START_TIME: "07:00:00",
            CONF_CUTOFF_TIME: "22:00:00",
            CONF_QUIET_START: "23:00:00",
            CONF_QUIET_END: "06:00:00",
        }
    )
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    first = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    second = env.parcel(eta=on(), merchant="Fnac", carrier="dpd")
    await env.start()
    await env.goto(at(22, 30))
    for phone in (iphone, ipad, pixel):
        phone.take()
    env.change(first, S.OUT_FOR_DELIVERY, eta=on())
    env.change(second, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    out = f"Out for delivery{SEP}DPD"
    assert sorted(summary(iphone.take())) == sorted(
        [(news_tag(first), out), (news_tag(second), out)]
    )
    assert (
        sorted(summary(ipad.take()))
        == sorted(summary(pixel.take()))
        == sorted([(tag_of(first), out), (tag_of(second), out)])
    )
    await env.goto(at(23, 40))
    env.change(first, S.DELIVERED, when=at(23, 40))
    await env.settle()
    await env.goto(at(0, 30, NEXT_DAY))
    env.change(second, S.DELIVERED, when=at(0, 30, NEXT_DAY))
    await env.settle()
    await env.goto(at(5, 59, NEXT_DAY))
    assert iphone.take() == ipad.take() == pixel.take() == []

    await env.goto(at(6, 0, NEXT_DAY))
    late = f"Delivered {CHECK} yesterday 23:40{SEP}DPD"
    later = f"Delivered {CHECK} 00:30{SEP}DPD"
    assert sorted(summary(iphone.take())) == sorted(
        [(news_tag(first), late), (news_tag(second), later)]
    )
    assert (
        sorted(summary(ipad.take()))
        == sorted(summary(pixel.take()))
        == sorted([(tag_of(first), late), (tag_of(second), later)])
    )
    await env.goto(at(9, 0, NEXT_DAY))
    assert iphone.take() == ipad.take() == pixel.take() == []


async def test_archiving_takes_a_parcels_notification_off(env: Env) -> None:
    """Archiving a parcel takes its notification off iPads and Android phones.

    Brought back, its news comes back quietly.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Alex Pixel", ALEX, "android")
    env.hub()
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="gls")
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    out = [(tag_of(parcel), f"Out for delivery{SEP}GLS")]
    assert summary(ipad.take()) == summary(pixel.take()) == out

    await env.goto(at(9, 30))
    archive_parcel(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    assert not parcel.not_mine
    assert ipad.take() == pixel.take() == [end(tag_of(parcel))]

    await env.goto(at(10))
    unarchive_parcel(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    [restored] = ipad.take()
    [android] = pixel.take()
    assert summary([restored]) == summary([android]) == out
    assert restored["data"]["push"] == {"interruption-level": "passive"}
    assert android["data"]["alert_once"] is True
    assert "priority" not in android["data"]


async def test_a_parcel_made_private_leaves_other_peoples_devices(env: Env) -> None:
    """Made private, a parcel leaves the devices of people who aren't its
    owners, once: its notification on iPads and Android phones, its activity
    on iPhones. Its owner's devices keep theirs, and only they hear of it
    after (#33)."""
    alex_iphone = env.phone("Alex iPhone", ALEX)
    alex_ipad = env.phone("Alex iPad", ALEX, "ipad")
    alex_pixel = env.phone("Alex Pixel", ALEX, "android")
    sam = env.phone("Sam iPhone", SAM)
    env.hub()
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="gls", owners=(SAM,))
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    for phone in (alex_iphone, alex_ipad, alex_pixel, sam):
        assert phone.take()

    await env.goto(at(9, 30))
    update_parcel(env.host.data, parcel.id, {"private": True}, dt_util.utcnow())
    env.changed()
    await env.settle()
    assert parcel.state.owners == (SAM,)
    assert alex_ipad.take() == alex_pixel.take() == [end(tag_of(parcel))]
    assert alex_iphone.take() == [end(tag_of(parcel))]
    assert sam.take() == []
    await env.goto(at(9, 45))
    env.changed()
    await env.settle()
    assert alex_iphone.take() == alex_ipad.take() == alex_pixel.take() == []

    await env.goto(at(10))
    env.change(parcel, S.DELIVERED, when=at(10))
    await env.settle()
    assert alex_iphone.take() == alex_ipad.take() == alex_pixel.take() == []
    assert sam.take()


async def test_a_parcel_joined_to_a_private_order_leaves_its_devices(
    env: Env,
) -> None:
    """Alex's parcel joins Sam's private order: it's Sam's alone, so it leaves
    Alex's iPad and Android phone, once; Sam's iPhone keeps its activity (#33)."""
    alex_ipad = env.phone("Alex iPad", ALEX, "ipad")
    alex_pixel = env.phone("Alex Pixel", ALEX, "android")
    sam = env.phone("Sam iPhone", SAM)
    env.hub()
    carrier_news = env.parcel(eta=on(), carrier="gls", owners=(ALEX,))
    gift = env.parcel(eta=on(), merchant="Etsy", owners=(SAM,), private=True)
    await env.start()
    await env.goto(at(9))
    env.change(carrier_news, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    assert summary(alex_ipad.take()) == summary(alex_pixel.take())
    sam.take()

    await env.goto(at(9, 30))
    merged = merge_parcels(env.host.data, carrier_news.id, [gift.id], dt_util.utcnow())
    env.changed()
    await env.settle()
    assert merged.private
    assert merged.state.owners == (SAM,)
    assert alex_ipad.take() == alex_pixel.take() == [end(tag_of(carrier_news))]
    await env.goto(at(9, 45))
    env.changed()
    await env.settle()
    assert alex_ipad.take() == alex_pixel.take() == []


@pytest.mark.parametrize("at_start", [False, True], ids=["merged", "at-start"])
async def test_a_shared_parcel_merged_into_a_private_one_leaves_other_devices(
    env: Env, at_start: bool
) -> None:
    """Alex's shared parcel merged into Sam's private one, by hand, by an
    automatic join of the newer into the older, or by repair 9 as the engine
    starts: it leaves Alex's iPad, Android phone and iPhone, once, its
    survivor found by its origins (#33)."""
    alex_iphone = env.phone("Alex iPhone", ALEX)
    alex_ipad = env.phone("Alex iPad", ALEX, "ipad")
    alex_pixel = env.phone("Alex Pixel", ALEX, "android")
    sam = env.phone("Sam iPhone", SAM)
    env.hub()
    gift = env.parcel(eta=on(), merchant="Etsy", owners=(SAM,), private=True)
    shared = env.parcel(eta=on(), carrier="gls", owners=(ALEX,))
    await env.start()
    await env.goto(at(9))
    env.change(shared, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    for phone in (alex_iphone, alex_ipad, alex_pixel, sam):
        assert phone.take()

    await env.goto(at(9, 30))

    def merge() -> None:
        merge_parcels(env.host.data, gift.id, [shared.id], dt_util.utcnow())

    if at_start:
        await env.restart(merge)
    else:
        merge()
        env.changed()
    await env.settle()
    assert env.host.data.parcels[gift.id].state.owners == (SAM,)
    assert alex_ipad.take() == alex_pixel.take() == [end(tag_of(shared))]
    assert alex_iphone.take() == [end(tag_of(shared))]
    await env.goto(at(9, 45))
    env.changed()
    await env.settle()
    assert alex_iphone.take() == alex_ipad.take() == alex_pixel.take() == []


async def test_a_parcel_shared_again_comes_back_quietly(env: Env) -> None:
    """Made shared again, a parcel's news comes back quietly to the devices it
    left: they had it, as after muting (#33)."""
    alex_ipad = env.phone("Alex iPad", ALEX, "ipad")
    alex_pixel = env.phone("Alex Pixel", ALEX, "android")
    env.phone("Sam iPhone", SAM)
    env.hub()
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="gls", owners=(SAM,))
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    out = summary(alex_ipad.take())
    assert summary(alex_pixel.take()) == out

    await env.goto(at(9, 30))
    update_parcel(env.host.data, parcel.id, {"private": True}, dt_util.utcnow())
    env.changed()
    await env.settle()
    assert alex_ipad.take() == alex_pixel.take() == [end(tag_of(parcel))]

    await env.goto(at(10))
    update_parcel(env.host.data, parcel.id, {"private": False}, dt_util.utcnow())
    env.changed()
    await env.settle()
    [restored] = alex_ipad.take()
    [android] = alex_pixel.take()
    assert summary([restored]) == summary([android]) == out
    assert restored["data"]["push"] == {"interruption-level": "passive"}
    assert android["data"]["alert_once"] is True
    assert "priority" not in android["data"]


async def test_someone_elses_number_added_as_private_leaves_its_devices_alone(
    env: Env,
) -> None:
    """Sam types the number of Alex's shared parcel with Private on: it joins
    the parcel, which stays shared, and Alex's devices hear nothing (#33)."""
    alex_iphone = env.phone("Alex iPhone", ALEX)
    alex_ipad = env.phone("Alex iPad", ALEX, "ipad")
    alex_pixel = env.phone("Alex Pixel", ALEX, "android")
    env.hub()
    shared = env.parcel(eta=on(), carrier="gls", owners=(ALEX,))
    await env.start()
    await env.goto(at(9))
    env.change(shared, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    for phone in (alex_iphone, alex_ipad, alex_pixel):
        assert phone.take()

    await env.goto(at(9, 30))
    now = dt_util.utcnow()
    origin = Origin(
        id="man:p_typed",
        source=Source.MANUAL,
        time=now,
        carrier="gls",
        tracking_number=shared.state.tracking_number,
        owners=(SAM,),
        confirmed=True,
    )
    event = ParcelEvent(
        time=now,
        source=Source.MANUAL,
        origin=origin.id,
        status=S.SHIPPED,
        kind=MailKind.SHIPPED,
    )
    added = add_by_hand(env.host.data, origin, event, True, None, now)
    env.changed()
    await env.settle()

    assert added == AddedParcel(shared.id, already_tracked=True)
    assert not shared.private
    assert shared.state.owners == (ALEX,)
    assert alex_iphone.take() == alex_ipad.take() == alex_pixel.take() == []


async def test_a_parcel_brought_back_delivered_reaches_iphones_quietly(
    env: Env,
) -> None:
    """A parcel delivered while archived comes back to an iPhone quietly.

    Its activity ended with the archive, and a delivered parcel starts
    none: the delivery comes once on the iPhone's news tag, quietly, as on
    iPads.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    env.hub()
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="gls")
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    iphone.take()
    ipad.take()

    await env.goto(at(9, 30))
    archive_parcel(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    assert [payload["message"] for payload in iphone.take()] == [END]
    assert ipad.take() == [end(tag_of(parcel))]
    await env.goto(at(9, 45))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert iphone.take() == ipad.take() == []

    await env.goto(at(10))
    unarchive_parcel(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    [back] = iphone.take()
    [restored] = ipad.take()
    delivered = f"Delivered {CHECK} 09:45{SEP}GLS"
    assert summary([back]) == [(news_tag(parcel), delivered)]
    assert summary([restored]) == [(tag_of(parcel), delivered)]
    assert back["data"]["push"] == restored["data"]["push"]
    assert back["data"]["push"] == {"interruption-level": "passive"}
    await env.goto(at(12))
    assert iphone.take() == ipad.take() == []


async def test_a_delay_without_a_day_drops_the_window(env: Env) -> None:
    """The time window that a delay put off no longer shows."""
    iphone = env.phone("Alex iPhone", ALEX)
    env.hub()
    parcel = env.parcel(eta=window(13, 14), merchant="Zalando", carrier="dpd")
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=window(13, 14), when=at(9))
    await env.settle()
    iphone.take()

    await env.goto(at(11))
    parcel.events.append(
        ParcelEvent(
            time=at(11),
            source=Source.PARSER,
            status=S.IN_TRANSIT,
            kind=MailKind.DELAYED,
        )
    )
    parcel.touch(at(11))
    env.changed()
    await env.settle()
    assert summary(iphone.take()) == [(tag_of(parcel), f"Expected today{SEP}DPD")]


async def test_phone_registered_again(env: Env, hass: HomeAssistant) -> None:
    """A phone registered again is notified, though its old device has the same ID."""
    old = env.phone("Alex iPhone", ALEX, service=False)
    dr.async_get(hass).async_update_device(
        old.device_id, disabled_by=dr.DeviceEntryDisabler.USER
    )
    phone = env.phone("Alex iPhone", ALEX)
    assert phone.device_id != old.device_id
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert summary(phone.take()) == [(tag_of(parcel), f"Expected today{SEP}DPD")]


async def test_test_mode(env: Env, hass: HomeAssistant) -> None:
    """In test mode only the test device gets anything, whoever owns it."""
    alex = env.phone("Alex iPhone", ALEX)
    jo = env.phone("Jo iPhone", JO)
    mac = env.phone("Jo MacBook", JO, "mac")
    entry = env.hub(**{CONF_TEST_MODE: True, CONF_TEST_DEVICE: jo.device_id})
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert summary(jo.take()) == [(tag_of(parcel), f"Expected today{SEP}DPD")]

    # A Mac mirrors its iPhone, so as the test device nothing gets anything.
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_TEST_DEVICE: mac.device_id}
    )
    env.changed()
    await env.settle()
    assert jo.take() == [end(tag_of(parcel))]
    assert alex.calls == mac.calls == []


async def test_start_time_and_joiners(env: Env, hass: HomeAssistant) -> None:
    """Today's parcels start at 08:00; one found later joins until the cut-off."""
    phone = env.phone("Alex iPhone", ALEX)
    today = env.parcel(eta=on(), items=("Blue scarf",))
    tomorrow = env.parcel(eta=on(NEXT_DAY), merchant="Zalando", carrier="ctt")
    await env.start()
    assert phone.take() == []
    assert persistent(hass) is None

    await env.goto(at(8))
    assert phone.take() == [
        activity(
            tag_of(today), "Amazon", f"Expected today{SEP}DPD", "Today", 2, TRUCK, 0.5
        )
    ]

    await env.goto(at(11))
    env.change(tomorrow, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert phone.take() == [
        activity(
            tag_of(tomorrow),
            "Zalando",
            f"Out for delivery{SEP}CTT",
            "Today",
            3,
            OUT,
            0.9,
        )
    ]

    # Expected today but found late: it joins too.
    await env.goto(at(12))
    late = env.parcel(eta=on(), merchant="Late Shop", carrier="gls")
    env.changed()
    await env.settle()
    assert phone.take() == [
        activity(
            tag_of(late), "Late Shop", f"Expected today{SEP}GLS", "Today", 2, TRUCK, 0.5
        )
    ]
    assert f"- Late Shop{SEP}GLS{SEP}Expected today" in (persistent(hass) or "")


async def test_due_today_after_the_start_joins(env: Env) -> None:
    """A parcel whose date becomes today after the start time joins, once a day.

    Moved to tomorrow and back, it doesn't start a second activity.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on(NEXT_DAY), merchant="Zalando", carrier="ctt")
    tag = tag_of(parcel)
    notifier = await env.start()
    await env.goto(at(8))
    assert phone.take() == []
    assert notifier.diagnostics()["today"]["parcels"] == 0

    await env.goto(at(8, 24))
    env.change(parcel, eta=on())
    await env.settle()
    assert phone.take() == [
        activity(tag, "Zalando", f"Expected today{SEP}CTT", "Today", 2, TRUCK, 0.5)
    ]
    assert notifier.diagnostics()["today"]["parcels"] == 1

    await env.goto(at(9))
    env.change(parcel, eta=on(NEXT_DAY))
    await env.settle()
    assert phone.take() == [
        activity(
            tag,
            "Zalando",
            f"Expected tomorrow{SEP}CTT",
            "Tomorrow",
            2,
            TRUCK,
            0.1,
            silent=True,
        )
    ]
    await env.goto(at(9, 31))
    assert phone.take() == [end(tag)]

    await env.goto(at(10))
    env.change(parcel, eta=on())
    await env.settle()
    assert phone.take() == []
    today = notifier.diagnostics()["today"]
    assert (today["parcels"], today["activity_starts"]) == (1, 1)


async def test_late_joiners_follow_the_morning_rules(env: Env) -> None:
    """After the start time, finished parcels and old pickups don't join either."""
    phone = env.phone("Alex iPhone", ALEX)
    waiting = env.parcel(
        S.READY_FOR_PICKUP,
        eta=on(NEXT_DAY),
        merchant="Decathlon",
        carrier="ctt",
        when=at(9, day=DAY - timedelta(days=1)),
    )
    notifier = await env.start()
    await env.goto(at(8))
    assert phone.take() == []

    await env.goto(at(10))
    env.parcel(S.DELIVERED, on(), carrier="ctt")
    env.parcel(S.CANCELLED, on(), merchant="Zalando", carrier="gls")
    env.parcel(S.RETURNED, on(), merchant="IKEA", carrier="seur")
    # Ready since yesterday: news only once it's ready, as in the morning.
    env.change(waiting, eta=on())
    await env.settle()
    assert phone.take() == []
    assert notifier.diagnostics()["today"]["parcels"] == 0


async def test_late_joiner_updates_the_combined_activity(env: Env) -> None:
    """On a device showing one activity, a parcel due today later updates it."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    env.parcel(eta=on())
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    late = env.parcel(eta=on(NEXT_DAY), merchant="Decathlon", carrier="gls")
    notifier = await env.start()
    await env.goto(at(8))
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            "0 of 2 delivered",
            "0/2",
            0,
            BOX,
            0.5,
            progress_max=2,
        )
    ]

    await env.goto(at(8, 24))
    env.change(late, eta=on())
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            "0 of 3 delivered",
            "0/3",
            0,
            BOX,
            0.5,
            progress_max=3,
        )
    ]
    assert notifier.diagnostics()["today"]["activity_starts"] == 1


async def test_cutoff(env: Env) -> None:
    """The cut-off ends every activity, and nothing starts after it."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    late = env.parcel(eta=on(NEXT_DAY), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert summary(phone.take()) == [(tag_of(parcel), f"Expected today{SEP}DPD")]

    await env.goto(at(22))
    assert phone.take() == [end(tag_of(parcel))]

    await env.goto(at(22, 30))
    env.change(late, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert phone.take() == []

    # Nor after a restart of Home Assistant.
    await env.restart()
    assert phone.take() == []


async def test_collapse_is_sticky(env: Env) -> None:
    """More than three parcels become one activity for the rest of the day."""
    phone = env.phone("Alex iPhone", ALEX)
    first = env.parcel(eta=window(15, 16))
    second = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    third = env.parcel(eta=on(), merchant="Decathlon", carrier="correos")
    fourth = env.parcel(eta=on(NEXT_DAY), merchant="IKEA", carrier="gls")
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in phone.take()] == [
        tag_of(first),
        tag_of(second),
        tag_of(third),
    ]

    await env.goto(at(9))
    env.change(fourth, S.OUT_FOR_DELIVERY, eta=window(13, 14))
    await env.settle()
    assert phone.take() == [
        end(tag_of(first)),
        end(tag_of(second)),
        end(tag_of(third)),
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 4 delivered{SEP}next: IKEA via GLS 13{DASH}14h",
            "0/4",
            0,
            OUT,
            0.9,
        ),
    ]

    await env.goto(at(10))
    env.change(fourth, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 4 delivered{SEP}next: Amazon via DPD 15{DASH}16h",
            "1/4",
            1,
            BOX,
            0.5,
        )
    ]

    # Back to three parcels, but it stays combined.
    await env.goto(at(10, 30))
    env.change(second, S.CANCELLED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 3 delivered{SEP}next: Amazon via DPD 15{DASH}16h",
            "1/3",
            1,
            BOX,
            0.5,
            progress_max=3,
        )
    ]


async def test_collapsed_from_the_start(env: Env) -> None:
    """Over the threshold at the start time, only the combined activity starts."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    env.parcel(eta=window(13, 14))
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 2 delivered{SEP}next: Amazon via DPD 13{DASH}14h",
            "0/2",
            0,
            BOX,
            0.5,
            progress_max=2,
        )
    ]


async def test_delivered(env: Env) -> None:
    """A window shows a timer; a delivered parcel ends 30 minutes later."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=window(10, 11))
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1

    await env.goto(at(9, 30))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=window(10, 11))
    await env.settle()
    out = f"Out for delivery 10:00{DASH}11:00{SEP}DPD"
    assert phone.take() == [
        activity(tag_of(parcel), "Amazon", out, f"10{DASH}11h", 3, OUT, 0.9)
    ]

    # The window starts: a quiet update adds the timer.
    await env.goto(at(10))
    assert phone.take() == [
        activity(
            tag_of(parcel),
            "Amazon",
            out,
            f"10{DASH}11h",
            3,
            OUT,
            1.0,
            when=at(11),
            silent=True,
        )
    ]

    await env.goto(at(10, 42))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            tag_of(parcel),
            "Amazon",
            f"Delivered {CHECK} 10:42{SEP}DPD",
            f"{CHECK} 10:42",
            4,
            DONE,
            0.2,
        )
    ]

    # The end of the window changes nothing any more.
    await env.goto(at(11, 5))
    assert phone.take() == []

    await env.goto(at(11, 13))
    assert phone.take() == [end(tag_of(parcel))]

    env.changed()
    await env.settle()
    assert phone.take() == []


async def test_probably_delivered(env: Env, hass: HomeAssistant) -> None:
    """An inferred delivery alerts no one, and shows no time it isn't sure of."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 1

    await env.goto(at(10, 42))
    env.infer(parcel)
    await env.settle()
    assert iphone.take() == [
        activity(
            tag_of(parcel),
            "Amazon",
            f"Probably delivered{SEP}DPD",
            "Probably",
            4,
            DONE,
            0.2,
            silent=True,
        )
    ]
    assert ipad.take() == android.take() == []
    assert persistent(hass) == lines(
        "**1 parcel today**",
        "",
        f"- Amazon{SEP}DPD{SEP}Probably delivered",
        "",
        f"[Open Parcels]({PATH})",
    )

    await env.goto(at(11, 13))
    assert iphone.take() == [end(tag_of(parcel))]
    assert ipad.take() == android.take() == []


async def test_probably_delivered_confirmed(env: Env) -> None:
    """The carrier's news that it was delivered alerts, as any delivery does."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 1

    await env.goto(at(10, 42))
    env.infer(parcel)
    await env.settle()
    assert len(iphone.take()) == 1
    assert ipad.take() == []

    await env.goto(at(10, 55))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert [
        (payload["message"], payload["data"].get("silent")) for payload in iphone.take()
    ] == [(f"Delivered {CHECK} 10:55{SEP}DPD", None)]
    assert [payload["message"] for payload in ipad.take()] == [
        f"Delivered {CHECK} 10:55{SEP}DPD"
    ]


async def test_probably_delivered_taken_back_once_ended(env: Env) -> None:
    """Taking back an inferred delivery once its activity ended starts it anew."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1

    await env.goto(at(10, 42))
    env.infer(parcel)
    await env.settle()
    assert len(phone.take()) == 1
    await env.goto(at(11, 13))
    assert phone.take() == [end(tag_of(parcel))]

    await env.goto(at(14))
    env.uninfer(parcel)
    await env.settle()
    assert phone.take() == [
        activity(
            tag_of(parcel, 2),
            "Amazon",
            f"Expected today{SEP}DPD",
            "Today",
            2,
            TRUCK,
            0.5,
        )
    ]


async def test_a_delivery_marked_by_hand_taken_back(env: Env) -> None:
    """Undoing a mark brings the activity back, with an alert, also once ended.

    Marking it delivered by mistake told everyone; so does taking it back, and
    marking it again, however soon: that's no flip to damp.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert len(phone.take()) == 1

    def hand(action: Any) -> None:
        action(env.host.data, parcel.id, dt_util.utcnow())
        env.changed()

    def shown() -> list[tuple[str, str, bool | None]]:
        return [
            (payload["data"]["tag"], payload["message"], payload["data"].get("silent"))
            for payload in phone.take()
        ]

    await env.goto(at(10, 42))
    hand(mark_delivered)
    await env.settle()
    assert shown() == [(tag_of(parcel), f"Delivered {CHECK} 10:42{SEP}DPD", None)]
    await env.goto(at(10, 50))
    hand(undo_delivery)
    await env.settle()
    assert shown() == [(tag_of(parcel), f"Out for delivery{SEP}DPD", None)]

    await env.goto(at(11))
    hand(mark_delivered)
    await env.settle()
    assert shown() == [(tag_of(parcel), f"Delivered {CHECK} 11:00{SEP}DPD", None)]
    await env.goto(at(11, 31))
    assert phone.take() == [end(tag_of(parcel))]
    await env.goto(at(14))
    hand(undo_delivery)
    await env.settle()
    assert shown() == [(tag_of(parcel, 2), f"Out for delivery{SEP}DPD", None)]


@pytest.mark.parametrize("kind", ["ipad", "android", "dismissed"])
async def test_undoing_a_delivery_replaces_its_notification_quietly(
    env: Env, kind: str
) -> None:
    """The earlier status replaces a delivery taken back, without an alert.

    So on iPads, Android phones and iPhones whose activity the user
    dismissed. The news after it alerts again, as does marking the parcel
    delivered again.
    """
    device = env.phone("Alex Device", ALEX, "iphone" if kind == "dismissed" else kind)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    if kind == "dismissed":
        (started,) = device.take()
        await env.goto(at(8, 10))
        env.untoken(device, started["data"]["tag"])
    tag = news_tag(parcel) if kind == "dismissed" else tag_of(parcel)
    quiet = "alert_once" if kind == "android" else "push"

    def heard() -> list[tuple[str, str, Any]]:
        return [
            (payload["data"]["tag"], payload["message"], payload["data"].get(quiet))
            for payload in device.take()
        ]

    def hand(action: Any) -> None:
        action(env.host.data, parcel.id, dt_util.utcnow())
        env.changed()

    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    urgent = None if kind == "android" else {"interruption-level": "time-sensitive"}
    assert heard() == [(tag, f"Out for delivery{SEP}DPD", urgent)]
    await env.goto(at(10, 42))
    hand(mark_delivered)
    await env.settle()
    assert heard() == [(tag, f"Delivered {CHECK} 10:42{SEP}DPD", None)]
    await env.goto(at(10, 50))
    hand(undo_delivery)
    await env.settle()
    passive = True if kind == "android" else {"interruption-level": "passive"}
    assert heard() == [(tag, f"Out for delivery{SEP}DPD", passive)]
    env.changed()
    await env.settle()
    assert heard() == []

    await env.goto(at(11, 30))
    env.change(parcel, S.ATTEMPTED)
    await env.settle()
    ((sent_tag, message, level),) = heard()
    assert (sent_tag, message.startswith("Missed"), level) == (tag, True, None)
    await env.goto(at(12))
    hand(mark_delivered)
    await env.settle()
    assert heard() == [(tag, f"Delivered {CHECK} 12:00{SEP}DPD", None)]


async def test_undoing_a_delivery_a_dismissed_activity_showed_is_quiet(
    env: Env,
) -> None:
    """News taking back a delivery that a dismissed activity showed is quiet.

    The iPhone heard of the delivery from its activity before the user
    dismissed it, so the earlier status comes as a passive notification.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    await env.goto(at(10, 42))
    mark_delivered(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    messages = [payload["message"] for payload in phone.take()]
    assert messages[-1] == f"Delivered {CHECK} 10:42{SEP}DPD"
    await env.goto(at(10, 45))
    env.untoken(phone, tag_of(parcel))

    await env.goto(at(10, 50))
    undo_delivery(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    assert phone.take() == [
        {
            "title": "Amazon",
            "message": f"Out for delivery{SEP}DPD",
            "data": {
                "tag": news_tag(parcel),
                "url": link_of(parcel),
                "push": {"interruption-level": "passive"},
            },
        }
    ]
    await env.goto(at(11, 30))
    env.change(parcel, S.ATTEMPTED)
    await env.settle()
    (missed,) = phone.take()
    assert missed["data"]["tag"] == news_tag(parcel)
    assert "push" not in missed["data"]


@pytest.mark.parametrize("kind", ["ipad", "android"])
async def test_undoing_a_delivery_back_to_transit_replaces_it_quietly(
    env: Env, kind: str
) -> None:
    """A delivery taken back to in transit is replaced too, without an alert.

    The notification saying the parcel was delivered no longer holds, so
    one saying what holds now replaces it, once.
    """
    device = env.phone("Alex Device", ALEX, kind)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert device.take() == []
    await env.goto(at(10, 42))
    mark_delivered(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    (delivered,) = device.take()
    assert delivered["message"] == f"Delivered {CHECK} 10:42{SEP}DPD"

    await env.goto(at(10, 50))
    undo_delivery(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    (back,) = device.take()
    assert back["data"]["tag"] == tag_of(parcel)
    assert back["message"] == f"Expected today{SEP}DPD"
    quiet = (
        ("alert_once", True)
        if kind == "android"
        else ("push", {"interruption-level": "passive"})
    )
    assert back["data"][quiet[0]] == quiet[1]
    env.changed()
    await env.settle()
    assert device.take() == []


def placed_again(env: Env, parcel: Parcel) -> None:
    """Take back a parcel's delivery as the first start of a new release may.

    Placing an earlier release's guess again, it changes the parcel without
    telling the notifier, and notes the status the parcel got then.
    """
    parcel.events = [event for event in parcel.events if event.status != S.DELIVERED]
    parcel.touch(dt_util.utcnow())
    env.host.placed = {parcel.id: parcel.state.news_status.value}


@pytest.mark.parametrize("kind", ["iphone", "ipad", "android"])
async def test_a_delivery_the_first_start_takes_back_is_replaced_quietly(
    env: Env, kind: str
) -> None:
    """The first start of a new release may take back a delivery that an
    earlier release's guess gave a package. That isn't news: what holds now
    replaces the delivery without an alert on every device, a running Live
    Activity included. The package's own delivery, read later, alerts."""
    device = env.phone("Alex Device", ALEX, kind)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    await env.goto(at(10, 42))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert [payload["message"] for payload in device.take()][-1] == (
        f"Delivered {CHECK} 10:42{SEP}DPD"
    )
    quiet = {
        "iphone": ("silent", True),
        "ipad": ("push", {"interruption-level": "passive"}),
        "android": ("alert_once", True),
    }[kind]

    await env.goto(at(10, 50))
    placed_again(env, parcel)
    await env.restart()
    (back,) = device.take()
    assert back["data"]["tag"] == tag_of(parcel)
    assert back["message"] == f"Out for delivery{SEP}DPD"
    assert back["data"][quiet[0]] == quiet[1]
    env.changed()
    await env.settle()
    assert device.take() == []

    await env.goto(at(11, 30))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    (delivered,) = device.take()
    assert delivered["message"] == f"Delivered {CHECK} 11:30{SEP}DPD"
    assert quiet[0] not in delivered["data"]


async def test_news_read_after_the_first_start_placed_a_parcel_alerts(
    env: Env,
) -> None:
    """News read between the first start and the notifier's first look
    alerts: the parcel then holds other than what the start placed."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    await env.goto(at(10, 42))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    phone.take()

    await env.goto(at(10, 50))
    placed_again(env, parcel)
    env.change(parcel, S.ATTEMPTED)
    await env.restart()
    (missed,) = phone.take()
    assert missed["data"]["tag"] == tag_of(parcel)
    assert missed["message"].startswith("Missed")
    assert "silent" not in missed["data"]


async def test_a_delivery_the_first_start_takes_back_updates_a_shared_activity_quietly(
    env: Env,
) -> None:
    """A shared activity counts a delivery the first start of a new release
    took back no more, without an alert. A delivery read later alerts."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    parcel = env.parcel(eta=on())
    env.parcel(eta=on(), merchant="Moda", carrier="ctt")
    env.parcel(eta=on(), merchant="Casa", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in phone.take()] == [COMBINED]
    await env.goto(at(10, 42))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    (delivered,) = phone.take()
    assert delivered["message"].startswith("1 of 3 delivered")

    await env.goto(at(10, 50))
    placed_again(env, parcel)
    await env.restart()
    (back,) = phone.take()
    assert back["data"]["tag"] == COMBINED
    assert back["message"].startswith("0 of 3 delivered")
    assert back["data"]["silent"] is True

    await env.goto(at(11, 30))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    (again,) = phone.take()
    assert again["message"].startswith("1 of 3 delivered")
    assert "silent" not in again["data"]


def relay_phones(env: Env) -> tuple[Phone, Phone, Phone]:
    """Add Alex's iPhone and iPad and Sam's Android phone."""
    return (
        env.phone("Alex iPhone", ALEX),
        env.phone("Alex iPad", ALEX, "ipad"),
        env.phone("Sam Pixel", SAM, "android"),
    )


def relay_join(env: Env, package: Parcel, shop: Parcel) -> None:
    """Merge a shop's parcel into the carrier's package, as a relay join does."""
    merge_parcels(env.host.data, package.id, [shop.id], dt_util.utcnow())
    env.changed()


def ctt_package(
    env: Env,
    when: datetime | None = None,
    *,
    status: ParcelStatus = S.OUT_FOR_DELIVERY,
    shop: str | None = None,
) -> Parcel:
    """Add a CTT Expresso package out for delivery, which names no shop.

    A package that names a shop doesn't carry another shop's order along.
    """
    return env.parcel(status, on(), merchant=shop, carrier="ctt_expresso", when=when)


@pytest.mark.parametrize("late", [False, True], ids=["soon", "late"])
async def test_a_relay_join_after_the_shops_delivery_is_quiet(
    env: Env, late: bool
) -> None:
    """A delivery told before its relay join isn't told again.

    The carrier's package, out for delivery apart until then, takes the
    shop's parcel. Each notification of the shop's delivery is replaced
    quietly by the joined parcel's, which opens it. An iPhone shows it
    silently in the shop's activity, and once that ended in the carrier's,
    which then names the shop.
    """
    iphone, ipad, android = relay_phones(env)
    phones = {"iphone": iphone, "ipad": ipad, "android": android}
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    await env.start()
    await env.goto(at(8))
    for phone in phones.values():
        assert summary(phone.take()) == [(tag_of(shop), "Out for delivery")]

    await env.goto(at(10))
    env.change(shop, S.DELIVERED)
    await env.settle()
    for phone in phones.values():
        [told] = phone.take()
        assert summary([told]) == [(tag_of(shop), f"Delivered {CHECK} 10:00")]
        assert not {"silent", "push", "alert_once"} & told["data"].keys()

    # Read before the join, the carrier's news shows apart for a while.
    await env.goto(at(10, 5))
    package = ctt_package(env, at(7, 45))
    env.changed()
    await env.settle()
    for phone in phones.values():
        assert summary(phone.take()) == [(tag_of(package), "Out for delivery")]

    await env.goto(at(11) if late else at(10, 10))
    if late:
        assert iphone.take() == [end(tag_of(shop))]
    env.change(package, S.DELIVERED, when=at(9, 55))
    relay_join(env, package, shop)
    await env.settle()
    message = f"Delivered {CHECK} 09:55{SEP}CTT Expresso"
    if late:
        assert iphone.take() == [
            activity(
                tag_of(package),
                "CTT Expresso",
                f"Delivered {CHECK} 09:55{SEP}Loja",
                f"{CHECK} 09:55",
                4,
                DONE,
                0.2,
                silent=True,
            )
        ]
    else:
        assert iphone.take() == [
            end(tag_of(package)),
            opening(
                activity(
                    tag_of(shop),
                    "Loja",
                    message,
                    f"{CHECK} 09:55",
                    4,
                    DONE,
                    0.2,
                    silent=True,
                ),
                package,
            ),
        ]
    for kind in ("ipad", "android"):
        assert phones[kind].take() == [
            end(tag_of(shop)),
            note(
                kind,
                tag_of(package),
                "Loja",
                message,
                link_of(package),
                DONE,
                quiet=True,
            ),
        ]

    env.changed()
    await env.settle()
    for phone in phones.values():
        assert phone.take() == []
    await env.goto(at(12))
    assert iphone.take() == [end(tag_of(package) if late else tag_of(shop))]
    assert ipad.take() == android.take() == []


async def test_a_relay_join_in_the_combined_activity(env: Env) -> None:
    """The combined activity counts a relay-joined parcel once, silently."""
    iphone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    await env.start()
    await env.goto(at(8))
    assert summary(iphone.take()) == [(tag_of(shop), "Out for delivery")]
    await env.goto(at(10))
    env.change(shop, S.DELIVERED)
    await env.settle()
    assert summary(iphone.take()) == [(tag_of(shop), f"Delivered {CHECK} 10:00")]

    await env.goto(at(10, 5))
    package = ctt_package(env, at(7, 45))
    env.changed()
    await env.settle()
    assert summary(iphone.take()) == [
        (tag_of(shop), END),
        (COMBINED, f"1 of 2 delivered{SEP}CTT Expresso out for delivery"),
    ]

    await env.goto(at(10, 10))
    env.change(package, S.DELIVERED, when=at(9, 55))
    relay_join(env, package, shop)
    await env.settle()
    assert iphone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 1 delivered {CHECK}",
            "1/1",
            1,
            DONE,
            0.2,
            progress_max=1,
            silent=True,
        )
    ]
    await env.goto(at(12))
    assert iphone.take() == [end(COMBINED)]


async def test_a_parcel_merged_in_keeps_its_notification(env: Env) -> None:
    """A parcel merged into one never notified takes over its notification.

    The survivor's news then replaces it, quietly when told before the merge,
    and alerting when new, also after a restart.
    """
    iphone, ipad, android = relay_phones(env)
    phones = {"iphone": iphone, "ipad": ipad, "android": android}
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    await env.start()
    await env.goto(at(8))
    for phone in phones.values():
        assert summary(phone.take()) == [(tag_of(shop), "Out for delivery")]

    await env.goto(at(9))
    package = ctt_package(env, at(8, 45))
    relay_join(env, package, shop)
    await env.settle()
    message = f"Out for delivery{SEP}CTT Expresso"
    assert iphone.take() == [
        opening(
            activity(tag_of(shop), "Loja", message, "Today", 3, OUT, 0.9, silent=True),
            package,
        )
    ]
    for kind in ("ipad", "android"):
        assert phones[kind].take() == [
            note(kind, tag_of(shop), "Loja", message, link_of(package), OUT, quiet=True)
        ]

    await env.restart()
    await env.goto(at(10))
    env.change(package, S.DELIVERED)
    await env.settle()
    message = f"Delivered {CHECK} 10:00{SEP}CTT Expresso"
    assert iphone.take() == [
        opening(
            activity(tag_of(shop), "Loja", message, f"{CHECK} 10:00", 4, DONE, 0.2),
            package,
        )
    ]
    for kind in ("ipad", "android"):
        assert phones[kind].take() == [
            note(kind, tag_of(shop), "Loja", message, link_of(package), DONE)
        ]


async def test_a_relay_join_in_one_check_after_the_shops_delivery(env: Env) -> None:
    """A join read with the carrier's news replaces the shop's delivery quietly."""
    iphone, ipad, android = relay_phones(env)
    phones = {"iphone": iphone, "ipad": ipad, "android": android}
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    await env.start()
    await env.goto(at(8))
    await env.goto(at(10))
    env.change(shop, S.DELIVERED)
    await env.settle()
    for phone in phones.values():
        assert len(phone.take()) == 2

    await env.goto(at(10, 10))
    package = ctt_package(env, at(7, 45))
    env.change(package, S.DELIVERED, when=at(9, 55))
    relay_join(env, package, shop)
    await env.settle()
    message = f"Delivered {CHECK} 09:55{SEP}CTT Expresso"
    assert iphone.take() == [
        opening(
            activity(
                tag_of(shop),
                "Loja",
                message,
                f"{CHECK} 09:55",
                4,
                DONE,
                0.2,
                silent=True,
            ),
            package,
        )
    ]
    for kind in ("ipad", "android"):
        assert phones[kind].take() == [
            note(
                kind, tag_of(shop), "Loja", message, link_of(package), DONE, quiet=True
            )
        ]


async def test_a_relay_join_tells_a_delivery_told_of_neither_parcel(
    env: Env,
) -> None:
    """A delivery no device was told of before its relay join alerts once."""
    iphone, ipad, android = relay_phones(env)
    phones = {"iphone": iphone, "ipad": ipad, "android": android}
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    await env.start()
    await env.goto(at(8))
    for phone in phones.values():
        assert len(phone.take()) == 1

    await env.goto(at(10, 10))
    package = ctt_package(env, at(7, 45))
    env.change(package, S.DELIVERED, when=at(9, 55))
    env.change(shop, S.DELIVERED, when=at(10))
    relay_join(env, package, shop)
    await env.settle()
    message = f"Delivered {CHECK} 09:55{SEP}CTT Expresso"
    assert iphone.take() == [
        opening(
            activity(tag_of(shop), "Loja", message, f"{CHECK} 09:55", 4, DONE, 0.2),
            package,
        )
    ]
    for kind in ("ipad", "android"):
        assert phones[kind].take() == [
            note(kind, tag_of(shop), "Loja", message, link_of(package), DONE)
        ]


async def test_a_relay_join_into_a_package_told_delivered(env: Env) -> None:
    """A shop's parcel riding in a delivered package only adds the shop's name."""
    iphone, ipad, android = relay_phones(env)
    phones = {"iphone": iphone, "ipad": ipad, "android": android}
    package = ctt_package(env)
    await env.start()
    await env.goto(at(8))
    for phone in phones.values():
        assert summary(phone.take()) == [(tag_of(package), "Out for delivery")]

    await env.goto(at(9))
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    env.changed()
    await env.settle()
    rides = f"{SEP}may hold 1 Loja order"
    assert summary(iphone.take()) == [(tag_of(package), f"Out for delivery{rides}")]
    assert ipad.take() == android.take() == []

    await env.goto(at(10))
    env.change(package, S.DELIVERED)
    await env.settle()
    for phone in phones.values():
        assert summary(phone.take()) == [
            (tag_of(package), f"Delivered {CHECK} 10:00{SEP}may have held 1 Loja order")
        ]

    await env.goto(at(10, 10))
    env.change(shop, S.DELIVERED)
    relay_join(env, package, shop)
    await env.settle()
    assert iphone.take() == [
        activity(
            tag_of(package),
            "CTT Expresso",
            f"Delivered {CHECK} 10:00{SEP}Loja",
            f"{CHECK} 10:00",
            4,
            DONE,
            0.2,
            silent=True,
        )
    ]
    assert ipad.take() == android.take() == []


def told_apart(env: Env) -> tuple[Parcel, Parcel]:
    """Add a shop's parcel and the carrier's package, which names its agent.

    Each is told apart: the package's notification has the agent's name.
    """
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    package = ctt_package(env, shop="ALFA TRADING")
    return shop, package


async def deliver_apart(env: Env, shop: Parcel, package: Parcel) -> None:
    """Deliver the package at 10:00, then the shop's parcel at 10:05."""
    await env.goto(at(10))
    env.change(package, S.DELIVERED)
    await env.settle()
    await env.goto(at(10, 5))
    env.change(shop, S.DELIVERED)
    await env.settle()


async def test_a_relay_join_carrier_first_names_the_shop(env: Env) -> None:
    """Carrier first, the joined parcel's notification takes the shop's name.

    The shop's parcel and the carrier's package, which names the agent, were
    each told delivered. The join clears the shop's notification and sends
    the package's again quietly, as the joined parcel: titled with the shop.
    """
    iphone, ipad, android = relay_phones(env)
    phones = {"iphone": iphone, "ipad": ipad, "android": android}
    shop, package = told_apart(env)
    await env.start()
    await deliver_apart(env, shop, package)
    for kind in ("ipad", "android"):
        assert [
            (payload["data"]["tag"], payload["title"], payload["message"])
            for payload in phones[kind].take()
        ][-2:] == [
            (
                tag_of(package),
                "ALFA TRADING",
                f"Delivered {CHECK} 10:00{SEP}CTT Expresso",
            ),
            (tag_of(shop), "Loja", f"Delivered {CHECK} 10:05"),
        ]
    iphone.take()

    await env.goto(at(10, 10))
    relay_join(env, package, shop)
    await env.settle()
    message = f"Delivered {CHECK} 10:00{SEP}CTT Expresso"
    assert iphone.take() == [
        end(tag_of(shop)),
        activity(
            tag_of(package),
            "ALFA TRADING",
            f"Delivered {CHECK} 10:00{SEP}Loja{SEP}CTT Expresso",
            f"{CHECK} 10:00",
            4,
            DONE,
            0.2,
            silent=True,
        ),
    ]
    for kind in ("ipad", "android"):
        assert phones[kind].take() == [
            end(tag_of(shop)),
            note(
                kind,
                tag_of(package),
                "Loja",
                message,
                link_of(package),
                DONE,
                quiet=True,
            ),
        ]
    env.changed()
    await env.settle()
    for phone in phones.values():
        assert phone.take() == []


@pytest.mark.parametrize("shared", [False, True], ids=["individual", "shared"])
async def test_a_relay_join_the_start_made_is_handed_over(
    env: Env, shared: bool
) -> None:
    """A join made as Parcels starts is handed over as one made while running.

    The start's reconcile, or a mail check before the notifier's first look,
    joined a pair each device was told of apart today. The shop's
    notification is cleared and the joined parcel's sent again quietly; a
    shared activity counts the parcel once, silently.
    """
    iphone, ipad, android = relay_phones(env)
    phones = {"iphone": iphone, "ipad": ipad, "android": android}
    if shared:
        env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    shop, package = told_apart(env)
    env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Casa", carrier="ctt")
    await env.start()
    await deliver_apart(env, shop, package)
    for phone in phones.values():
        phone.take()

    def join() -> None:
        merge_parcels(env.host.data, package.id, [shop.id], dt_util.utcnow())

    await env.goto(at(10, 10))
    await env.restart(join)
    if shared:
        assert iphone.take() == [
            activity(
                COMBINED,
                "Parcels today",
                f"1 of 2 delivered{SEP}Casa via CTT out for delivery",
                "1/2",
                1,
                OUT,
                0.9,
                progress_max=2,
                silent=True,
            )
        ]
    else:
        assert iphone.take() == [
            end(tag_of(shop)),
            activity(
                tag_of(package),
                "ALFA TRADING",
                f"Delivered {CHECK} 10:00{SEP}Loja{SEP}CTT Expresso",
                f"{CHECK} 10:00",
                4,
                DONE,
                0.2,
                silent=True,
            ),
        ]
    for kind in ("ipad", "android"):
        assert phones[kind].take() == [
            end(tag_of(shop)),
            note(
                kind,
                tag_of(package),
                "Loja",
                f"Delivered {CHECK} 10:00{SEP}CTT Expresso",
                link_of(package),
                DONE,
                quiet=True,
            ),
        ]
    env.changed()
    await env.settle()
    for phone in phones.values():
        assert phone.take() == []


async def test_a_join_the_start_made_keeping_the_title_only_clears(
    env: Env,
) -> None:
    """A merge made as Parcels starts that keeps the survivor's title only clears.

    Both parcels were the shop's, so the survivor's notification shows the
    merged parcel as it is, and isn't sent again.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja")
    package = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja")
    await env.start()
    await deliver_apart(env, shop, package)
    for phone in (ipad, android):
        assert len(phone.take()) == 4

    def join() -> None:
        merge_parcels(env.host.data, package.id, [shop.id], dt_util.utcnow())

    await env.goto(at(10, 10))
    await env.restart(join)
    for phone in (ipad, android):
        assert phone.take() == [end(tag_of(shop))]


async def test_two_packages_of_one_shop_and_carrier_are_told_apart(
    env: Env, hass: HomeAssistant
) -> None:
    """Two packages of one shop and carrier say the end of their numbers,
    on every device and in the persistent notification; one of another
    carrier doesn't (#51)."""
    phones = relay_phones(env)
    # Two boxes, not one shipment: their numbers are far apart.
    for number in ("3230007200000101", "3230007209900202"):
        box = env.parcel(S.OUT_FOR_DELIVERY, on(), carrier="correos_express")
        for origin in box.origins.values():
            origin.tracking_number = number
        box.touch(dt_util.utcnow())
    env.parcel(S.OUT_FOR_DELIVERY, on(), carrier="ctt")
    await env.start()
    await env.goto(at(8))

    for phone in phones:
        assert sorted(message for _, message in summary(phone.take())) == [
            f"Out for delivery{SEP}CTT",
            f"Out for delivery{SEP}Correos Express …00101",
            f"Out for delivery{SEP}Correos Express …00202",
        ]
    message = persistent(hass) or ""
    assert f"- Amazon{SEP}Correos Express …00101{SEP}Out for delivery" in message
    assert f"- Amazon{SEP}Correos Express …00202{SEP}Out for delivery" in message
    assert f"- Amazon{SEP}CTT{SEP}Out for delivery" in message
    assert "3230007200000101" not in message


async def test_a_merge_of_two_running_activities(env: Env) -> None:
    """Of two activities showing the same news, the merged-into parcel's stays.

    The merged parcel's activity ends, as does its notification.
    """
    iphone, ipad, android = relay_phones(env)
    phones = {"iphone": iphone, "ipad": ipad, "android": android}
    first = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja")
    second = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja")
    await env.start()
    await env.goto(at(8))
    for phone in phones.values():
        # They read alike: each says the end of its number (#51).
        assert summary(phone.take()) == [
            (tag_of(first), f"Out for delivery{SEP}DPD …00001"),
            (tag_of(second), f"Out for delivery{SEP}DPD …00002"),
        ]

    await env.goto(at(8, 10))
    relay_join(env, second, first)
    await env.settle()
    for kind, phone in phones.items():
        pushes = phone.take()
        assert pushes[0] == end(tag_of(first))
        # Alone again, the package's activity quietly drops the end of its
        # number; a notification stays as it is.
        assert summary(pushes[1:]) == (
            [(tag_of(second), f"Out for delivery{SEP}DPD")] if kind == "iphone" else []
        )
        assert all(quiet_keys(push["data"]) for push in pushes[1:])
    await env.goto(at(8, 20))
    for phone in phones.values():
        assert phone.take() == []


@pytest.mark.parametrize("restart", [False, True], ids=["running", "restarted"])
async def test_a_clear_that_fails_is_retried(
    env: Env, hass: HomeAssistant, restart: bool
) -> None:
    """A merged parcel's notification that can't be cleared is, 5 minutes later.

    Also after a restart.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    await env.start()
    await env.goto(at(10))
    env.change(shop, S.DELIVERED)
    await env.settle()
    await env.goto(at(10, 5))
    package = ctt_package(env, at(7, 45))
    env.changed()
    await env.settle()
    assert len(ipad.take()) == 3

    calls: list[ServiceCall] = []

    async def clear_fails(call: ServiceCall) -> None:
        calls.append(call)
        if call.data["message"] == END:
            raise HomeAssistantError("down")

    hass.services.async_register("notify", ipad.service, clear_fails)
    ipad.calls = calls
    await env.goto(at(10, 10))
    env.change(package, S.DELIVERED, when=at(9, 55))
    relay_join(env, package, shop)
    await env.settle()
    message = f"Delivered {CHECK} 09:55{SEP}CTT Expresso"
    joined = note(
        "ipad", tag_of(package), "Loja", message, link_of(package), DONE, quiet=True
    )
    assert ipad.take() == [end(tag_of(shop)), joined]

    ipad.calls = async_mock_service(hass, "notify", ipad.service)
    if restart:
        await env.restart()
    await env.goto(dt_util.utcnow() + timedelta(minutes=5))
    assert ipad.take() == [end(tag_of(shop))]
    await env.goto(dt_util.utcnow() + timedelta(minutes=5))
    assert ipad.take() == []


@pytest.mark.parametrize("combined", [False, True], ids=["apart", "combined"])
async def test_news_after_a_merge_alerts_again(env: Env, combined: bool) -> None:
    """News told before a merge is quiet only until the survivor shows it.

    The joined package's out for delivery replaces the shop's quietly. Once
    an exception took it back, too long ago to be a flip, out for delivery
    alerts again.
    """
    iphone, ipad, android = relay_phones(env)
    phones = (iphone, ipad, android)
    if combined:
        env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
        env.parcel(S.IN_TRANSIT, on())
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    await env.start()
    await env.goto(at(8))
    for phone in phones:
        assert len(phone.take()) == 1

    await env.goto(at(9))
    package = ctt_package(env, at(8, 45))
    relay_join(env, package, shop)
    await env.settle()
    for phone in phones:
        [payload] = phone.take()
        assert {"silent", "push", "alert_once"} & payload["data"].keys()

    for moment, status in ((at(9, 10), S.EXCEPTION), (at(9, 30), S.OUT_FOR_DELIVERY)):
        await env.goto(moment)
        env.change(package, status)
        await env.settle()
        for phone in phones:
            [payload] = phone.take()
            assert not quiet_keys(payload["data"])


async def test_two_parcels_merged_at_once_keep_one_notification(env: Env) -> None:
    """Of two parcels merged at once into a new one, the first's tag carries on.

    The other's notification is cleared.
    """
    android = env.phone("Sam Pixel", SAM, "android")
    first = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    second = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    await env.start()
    await env.goto(at(8))
    assert summary(android.take()) == [
        (tag_of(first), "Out for delivery"),
        (tag_of(second), "Out for delivery"),
    ]

    await env.goto(at(9))
    package = ctt_package(env, at(8, 45))
    merge_parcels(env.host.data, package.id, [first.id, second.id], dt_util.utcnow())
    env.changed()
    await env.settle()
    assert android.take() == [
        end(tag_of(second)),
        note(
            "android",
            tag_of(first),
            "Loja",
            f"Out for delivery{SEP}CTT Expresso",
            link_of(package),
            OUT,
            quiet=True,
        ),
    ]


async def test_a_merged_parcel_merged_again_clears_the_tag_it_took(env: Env) -> None:
    """A parcel showing another's notification, merged into a third, clears it.

    The merge titles the third with the shop, so its own notification is sent
    again, quietly.
    """
    android = env.phone("Sam Pixel", SAM, "android")
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    other = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Casa", carrier=None)
    await env.start()
    await env.goto(at(8))
    assert len(android.take()) == 2

    await env.goto(at(9))
    package = ctt_package(env, at(8, 45))
    relay_join(env, package, shop)
    await env.settle()
    assert summary(android.take()) == [
        (tag_of(shop), f"Out for delivery{SEP}CTT Expresso")
    ]

    await env.goto(at(9, 10))
    merge_parcels(env.host.data, other.id, [package.id], dt_util.utcnow())
    env.changed()
    await env.settle()
    assert android.take() == [
        end(tag_of(shop)),
        note(
            "android",
            tag_of(other),
            "Loja",
            f"Out for delivery{SEP}CTT Expresso",
            link_of(other),
            OUT,
            quiet=True,
            replaced=True,
        ),
    ]


async def test_a_merged_parcels_news_notification_is_cleared(env: Env) -> None:
    """An iPhone clears a merged parcel's notification under its news tag.

    That's the notification sent once the user dismissed its activity. The
    package's, which the join titles with the shop, is sent again quietly.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    package = ctt_package(env, shop="Casa")
    await env.start()
    await env.goto(at(8))
    started = iphone.take()
    assert len(started) == 2
    await env.goto(at(8, 10))
    for payload in started:
        env.untoken(iphone, payload["data"]["tag"])

    await env.goto(at(9))
    env.change(shop, S.DELIVERED)
    env.change(package, S.DELIVERED)
    await env.settle()
    assert summary(iphone.take()) == [
        (news_tag(shop), f"Delivered {CHECK} 09:00"),
        (news_tag(package), f"Delivered {CHECK} 09:00{SEP}CTT Expresso"),
    ]

    await env.goto(at(9, 10))
    relay_join(env, package, shop)
    await env.settle()
    assert iphone.take() == [
        end(news_tag(shop)),
        note(
            "iphone",
            news_tag(package),
            "Loja",
            f"Delivered {CHECK} 09:00{SEP}CTT Expresso",
            link_of(package),
            DONE,
            quiet=True,
        ),
    ]
    await env.goto(at(9, 20))
    assert iphone.take() == []


async def test_activities_that_catch_up_leave_a_merge_nothing_to_send_again(
    env: Env,
) -> None:
    """Activities that catch up take the place of their parcels' notifications.

    Each parcel's news reached the iPhone as a notification while the
    activities waited for their tokens. Once they catch up, those
    notifications go, so the join that follows has none to clear or to send
    again with the shop's title, also once the user dismisses the activity:
    it showed that news.
    """
    env.auto_token = False
    iphone = env.phone("Alex iPhone", ALEX)
    shop = env.parcel(eta=on(), merchant="Loja", carrier=None)
    package = env.parcel(eta=on(), merchant="Casa", carrier="ctt_expresso")
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 2

    await env.goto(at(8, 2))
    env.change(shop, S.OUT_FOR_DELIVERY)
    env.change(package, S.OUT_FOR_DELIVERY)
    await env.settle()
    await env.goto(at(8, 6))
    assert summary(iphone.take()) == [
        (news_tag(shop), "Out for delivery"),
        (news_tag(package), f"Out for delivery{SEP}CTT Expresso"),
    ]
    for parcel in (shop, package):
        env.token(iphone, tag_of(parcel))
    await env.goto(at(8, 15))
    assert [payload["data"]["tag"] for payload in iphone.take()] == [
        tag_of(shop),
        news_tag(shop),
        tag_of(package),
        news_tag(package),
    ]

    await env.goto(at(8, 20))
    relay_join(env, package, shop)
    await env.settle()
    assert [payload["data"]["tag"] for payload in iphone.take()] == [
        tag_of(shop),
        tag_of(package),
    ]

    await env.goto(at(8, 30))
    env.untoken(iphone, tag_of(package))
    env.change(package, S.OUT_FOR_DELIVERY, eta=window(14, 18))
    await env.settle()
    await env.goto(at(8, 40))
    assert iphone.take() == []


async def test_a_flip_back_stays_quiet_across_a_merge(env: Env) -> None:
    """A status the merged parcel left a moment ago comes back quietly."""
    android = env.phone("Sam Pixel", SAM, "android")
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    await env.start()
    await env.goto(at(8))
    assert len(android.take()) == 1

    quiet = {"push", "alert_once"}
    await env.goto(at(9))
    env.change(shop, S.EXCEPTION)
    await env.settle()
    [payload] = android.take()
    assert not quiet & payload["data"].keys()
    await env.goto(at(9, 5))
    env.change(shop, S.OUT_FOR_DELIVERY)
    await env.settle()
    [payload] = android.take()
    assert quiet & payload["data"].keys()

    await env.goto(at(9, 8))
    package = ctt_package(env, at(9, 7))
    relay_join(env, package, shop)
    await env.settle()
    [payload] = android.take()
    assert quiet & payload["data"].keys()
    await env.goto(at(9, 12))
    env.change(package, S.EXCEPTION)
    await env.settle()
    [payload] = android.take()
    assert payload["data"]["tag"] == tag_of(shop)
    assert quiet & payload["data"].keys()


@pytest.mark.parametrize("shape", ["new", "news", "kept"])
async def test_what_a_dismissed_activity_showed_isnt_sent_after_a_merge(
    env: Env, shape: str
) -> None:
    """News a dismissed activity showed isn't sent again once its parcel merges.

    The survivor keeps what showed its news: the merged parcel's, when the
    survivor showed nothing or other news (new, news), and its own when the
    merged parcel's showed other news (kept). The other activity just ends.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    shop = env.parcel(
        S.IN_TRANSIT if shape == "kept" else S.OUT_FOR_DELIVERY,
        on(),
        merchant="Loja",
        carrier=None,
    )
    package = (
        None
        if shape == "new"
        else ctt_package(
            env,
            status=S.IN_TRANSIT if shape == "news" else S.OUT_FOR_DELIVERY,
            shop="Casa",
        )
    )
    await env.start()
    await env.goto(at(8))
    started = iphone.take()
    await env.goto(at(8, 10))
    for payload in started:
        env.untoken(iphone, payload["data"]["tag"])

    await env.goto(at(9))
    if package is None:
        package = ctt_package(env, at(8, 45))
    elif shape == "news":
        env.change(package, S.OUT_FOR_DELIVERY)
    relay_join(env, package, shop)
    await env.settle()
    ended = {"new": [], "news": [end(tag_of(package))], "kept": [end(tag_of(shop))]}
    assert iphone.take() == ended[shape]


async def test_a_merge_restarts_an_activity_under_a_new_tag(env: Env) -> None:
    """An activity a parcel took over in a merge restarts under a tag neither had."""
    iphone = env.phone("Alex iPhone", ALEX)
    shop = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier=None)
    package = ctt_package(env, shop="Casa")
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 2

    await env.goto(at(8, 10))
    env.change(package, S.DELIVERED)
    await env.settle()
    await env.goto(at(8, 50))
    env.change(package, S.OUT_FOR_DELIVERY)
    await env.settle()
    await env.goto(at(9))
    env.change(package, S.DELIVERED)
    await env.settle()
    await env.goto(at(9, 40))
    assert [payload["data"]["tag"] for payload in iphone.take()] == [
        tag_of(package),
        tag_of(package),
        tag_of(package, 2),
        tag_of(package, 2),
        tag_of(package, 2),
    ]

    relay_join(env, package, shop)
    await env.settle()
    await env.goto(at(10, 20))
    assert summary(iphone.take()) == [
        (tag_of(shop), f"Delivered {CHECK} 08:10{SEP}CTT Expresso"),
        (tag_of(shop), END),
    ]
    env.change(package, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert summary(iphone.take()) == [
        (tag_of(package, 3), f"Out for delivery{SEP}CTT Expresso")
    ]


@pytest.mark.parametrize("pin", [True, False], ids=["pin", "moved"])
async def test_a_package_that_took_a_shops_name_says_so_in_each_update(
    env: Env, pin: bool
) -> None:
    """A running activity whose package took a shop's name in a join names it.

    The title stays the carrier's it started with, so the message names the
    shop: in the update that shows the PIN (pin), and in the one that says
    the package moved to a later day (moved).
    """
    iphone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    status = S.OUT_FOR_DELIVERY if pin else S.IN_TRANSIT
    package = env.parcel(
        status,
        window(13, 14) if pin else on(),
        merchant=None,
        carrier="ctt_expresso",
        pickup_code="4826" if pin else None,
    )
    tag = tag_of(package)
    await env.start()
    await env.goto(at(8))
    [started] = iphone.take()
    assert started["title"] == "CTT Expresso"
    env.token(iphone, tag)
    await env.goto(at(8) + timedelta(seconds=5))
    assert len(iphone.take()) == (1 if pin else 0)

    await env.goto(at(9))
    shop = env.parcel(status, on(), merchant="Loja", carrier=None)
    relay_join(env, package, shop)
    await env.settle()
    if pin:
        shown = f"Out for delivery\nPIN 4826{SEP}13:00{DASH}14:00{SEP}Loja"
        short = f"13{DASH}14h"
        assert iphone.take() == [
            pinned(
                activity(tag, "CTT Expresso", shown, short, 3, OUT, 0.9, silent=True),
                iphone,
            )
        ]
    else:
        assert summary(iphone.take()) == [(tag, f"Expected today{SEP}Loja")]
        await env.goto(at(9, 10))
        env.change(package, eta=on(NEXT_DAY))
        await env.settle()
        moved = f"Expected tomorrow{SEP}Loja"
        assert iphone.take() == [
            activity(tag, "CTT Expresso", moved, "Tomorrow", 2, TRUCK, 0.1, silent=True)
        ]


async def test_probably_delivered_in_the_combined_activity(env: Env) -> None:
    """An inferred delivery counts apart in the combined activity, quietly.

    Even when the parcel was out for delivery; taking it back is quiet too,
    and a real delivery alerts.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    parcel = env.parcel(eta=on())
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1

    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert [payload["data"].get("silent") for payload in phone.take()] == [None]

    await env.goto(at(10, 42))
    env.infer(parcel)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 2 delivered{SEP}1 probably",
            "0/2",
            0,
            BOX,
            0.5,
            progress_max=2,
            silent=True,
        )
    ]

    await env.goto(at(10, 50))
    env.uninfer(parcel)
    await env.settle()
    assert [
        (payload["message"], payload["data"].get("silent")) for payload in phone.take()
    ] == [(f"0 of 2 delivered{SEP}Amazon via DPD out for delivery", True)]

    await env.goto(at(11))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert [
        (payload["message"], payload["data"].get("silent")) for payload in phone.take()
    ] == [("1 of 2 delivered", None)]


async def test_probably_delivered_last_in_the_combined_activity(env: Env) -> None:
    """A day whose last package was only inferred delivered isn't done.

    The combined activity says the delivery is probable, without the check
    mark, and keeps showing; the carrier's confirmation alerts, and the
    activity ends 30 minutes after it.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    first = env.parcel(eta=on())
    last = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 1

    await env.goto(at(9))
    env.change(first, S.DELIVERED)
    await env.settle()
    assert [payload["message"] for payload in iphone.take()] == ["1 of 2 delivered"]
    assert len(ipad.take()) == 1

    await env.goto(at(10, 42))
    env.infer(last)
    await env.settle()
    assert iphone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 2 delivered{SEP}1 probably",
            "1/2",
            1,
            BOX,
            0.2,
            progress_max=2,
            silent=True,
        )
    ]
    assert ipad.take() == []
    await env.goto(at(14))
    assert iphone.take() == []

    env.change(last, S.DELIVERED)
    await env.settle()
    assert iphone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"2 of 2 delivered {CHECK}",
            "2/2",
            2,
            DONE,
            0.2,
            progress_max=2,
        )
    ]
    assert [payload["message"] for payload in ipad.take()] == [
        f"Delivered {CHECK} 14:00{SEP}CTT"
    ]
    await env.goto(at(14, 25))
    assert iphone.take() == []
    await env.goto(at(14, 31))
    assert iphone.take() == [end(COMBINED)]


async def test_probably_delivered_last_ends_instead_of_restarting(env: Env) -> None:
    """With only inferred deliveries left, the combined activity isn't restarted.

    A restart would alert with nothing new: after 7.5 hours it ends instead,
    and the carrier's later confirmation starts nothing.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    first = env.parcel(eta=on())
    last = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    await env.goto(at(9))
    env.change(first, S.DELIVERED)
    env.infer(last)
    await env.settle()
    assert [payload["message"] for payload in phone.take()] == [
        f"1 of 2 delivered{SEP}1 probably"
    ]

    await env.goto(at(15, 31))
    assert phone.take() == [end(COMBINED)]
    await env.goto(at(16))
    env.change(last, S.DELIVERED)
    await env.settle()
    assert phone.take() == []


async def test_probably_delivered_taken_back(env: Env) -> None:
    """Taking back an inferred delivery is quiet; a real delivery alerts."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    [started] = phone.take()

    await env.goto(at(10, 42))
    env.infer(parcel)
    await env.settle()
    assert len(phone.take()) == 1

    await env.goto(at(10, 50))
    env.uninfer(parcel)
    await env.settle()
    assert phone.take() == [{**started, "data": {**started["data"], "silent": True}}]

    await env.goto(at(11))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert [
        (payload["message"], payload["data"].get("silent")) for payload in phone.take()
    ] == [(f"Delivered {CHECK} 11:00{SEP}DPD", None)]


@pytest.mark.parametrize("undated", [False, True])
async def test_delivered_at_a_time_not_known(
    env: Env, hass: HomeAssistant, undated: bool
) -> None:
    """A delivery whose time a source didn't give shows no time."""
    env.hub()
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on(), merchant="Shop store", carrier="gls")
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1

    await env.goto(at(10, 42))
    env.change(parcel, S.DELIVERED, undated=undated)
    await env.settle()
    at_time = "" if undated else " 10:42"
    assert phone.take() == [
        activity(
            tag_of(parcel),
            "Shop store",
            f"Delivered {CHECK}{at_time}{SEP}GLS",
            f"{CHECK}{at_time}",
            4,
            DONE,
            0.2,
        )
    ]
    delivered = f"Delivered {CHECK}" if undated else f"Delivered 10:42 {CHECK}"
    assert persistent(hass) == lines(
        "**1 parcel today**",
        "",
        f"- Shop store{SEP}GLS{SEP}{delivered}",
        "",
        f"[Open Parcels]({PATH})",
    )


async def test_restart_before_apple_ends_it(env: Env) -> None:
    """After 7.5 hours an undelivered parcel's activity restarts as -2."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert summary(phone.take()) == [(tag_of(parcel), f"Expected today{SEP}DPD")]

    await env.goto(at(15, 30))
    assert phone.take() == [
        end(tag_of(parcel)),
        activity(
            tag_of(parcel, 2),
            "Amazon",
            f"Expected today{SEP}DPD",
            "Today",
            2,
            TRUCK,
            0.5,
        ),
    ]

    # It wouldn't reach eight hours before the cut-off, which ends it.
    await env.goto(at(22))
    assert phone.take() == [end(tag_of(parcel, 2))]


async def test_a_new_time_zone_moves_the_start(env: Env, hass: HomeAssistant) -> None:
    """The day's start follows a change of Home Assistant's time zone.

    At 07:00 in Lisbon the notifier waits for 08:00. Home Assistant moves to
    Dubai, where it's 10:00 already: today's parcel starts now, not when
    08:00 in Lisbon comes.
    """
    listeners = hass.bus.async_listeners().get(EVENT_CORE_CONFIG_UPDATE, 0)
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    notifier = await env.start()
    assert phone.take() == []

    await hass.config.async_update(time_zone="Asia/Dubai")
    await env.settle()
    assert summary(phone.take()) == [(tag_of(parcel), f"Expected today{SEP}DPD")]

    await notifier.async_stop()
    assert hass.bus.async_listeners().get(EVENT_CORE_CONFIG_UPDATE, 0) == listeners


async def test_a_new_time_zone_moves_the_cutoff(env: Env, hass: HomeAssistant) -> None:
    """Moving east past the cut-off ends the day's activities at once."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    for hour, minute in ((8, 0), (15, 30), (21, 30)):
        await env.goto(at(hour, minute))
    assert [tag for tag, _ in summary(phone.take())] == [
        tag_of(parcel),
        tag_of(parcel),
        tag_of(parcel, 2),
    ]

    # 22:30 in Berlin.
    await hass.config.async_update(time_zone="Europe/Berlin")
    await env.settle()
    assert phone.take() == [end(tag_of(parcel, 2))]

    # A change that keeps the zone changes nothing.
    await hass.config.async_update(time_zone="Europe/Berlin", location_name="Home")
    await env.settle()
    assert phone.take() == []


async def test_home_assistant_restart(env: Env) -> None:
    """Stopping ends nothing, and starting again duplicates nothing."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    assert env.host.saves

    await env.goto(at(9))
    await env.restart()
    assert phone.take() == []

    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert summary(phone.take()) == [(tag_of(parcel), f"Out for delivery{SEP}DPD")]

    # The 7.5-hour restart still counts from the first start.
    await env.goto(at(15, 30))
    assert summary(phone.take()) == [
        (tag_of(parcel), END),
        (tag_of(parcel, 2), f"Out for delivery{SEP}DPD"),
    ]


async def test_updates_are_debounced(env: Env) -> None:
    """A burst of changes is one update, and no change sends nothing."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1

    await env.goto(at(9))
    second = at(9) + timedelta(seconds=1)
    dpd = "dpd.pt"
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=window(13, 14), sent=at(9), label=dpd)
    env.change(parcel, eta=window(14, 15), when=second, sent=second, label=dpd)
    await env.hass.async_block_till_done()
    assert phone.calls == []
    await env.settle()
    assert summary(phone.take()) == [
        (tag_of(parcel), f"Out for delivery 14:00{DASH}15:00{SEP}DPD")
    ]

    env.change(parcel, S.OUT_FOR_DELIVERY, eta=window(14, 15))
    await env.settle()
    env.changed()
    await env.settle()
    assert phone.take() == []


async def test_moved_to_a_later_day(env: Env) -> None:
    """A parcel moved to tomorrow says so quietly, then ends 30 minutes later."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1

    await env.goto(at(9))
    env.change(parcel, eta=on(NEXT_DAY))
    await env.settle()
    assert phone.take() == [
        activity(
            tag_of(parcel),
            "Amazon",
            f"Expected tomorrow{SEP}DPD",
            "Tomorrow",
            2,
            TRUCK,
            0.1,
            silent=True,
        )
    ]

    await env.goto(at(9, 31))
    assert phone.take() == [end(tag_of(parcel))]


async def test_private_parcels_and_item_names(env: Env, hass: HomeAssistant) -> None:
    """Private parcels reach only their owners' devices, never with item names."""
    alex = env.phone("Alex iPhone", ALEX)
    sam = env.phone("Sam iPhone", SAM)
    env.hub(**{CONF_ITEM_NAMES: True})
    shared = env.parcel(
        eta=on(),
        merchant="Zalando",
        carrier="ctt",
        items=("Blue scarf", "Wool hat", "Red socks"),
    )
    gift = env.parcel(eta=on(), items=("Board game",), owners=(ALEX,), private=True)
    env.parcel(eta=on(), merchant="Etsy", carrier="gls", private=True)
    await env.start()
    await env.goto(at(8))
    shown = (tag_of(shared), f"Expected today{SEP}CTT{SEP}Blue scarf +2 more")
    assert summary(alex.take()) == [shown, (tag_of(gift), f"Expected today{SEP}DPD")]
    assert summary(sam.take()) == [shown]
    assert persistent(hass) == lines(
        "**3 parcels today**",
        "",
        f"- Zalando{SEP}CTT{SEP}Expected today",
        "- +2 private parcels",
        "",
        f"[Open Parcels]({PATH})",
    )


@pytest.mark.parametrize(
    ("item_names", "named", "plain"),
    [
        (
            True,
            f"Expected today{SEP}CTT{SEP}Winter coat",
            f"Expected today{SEP}DPD{SEP}Blue scarf",
        ),
        (False, f"Expected today{SEP}CTT", f"Expected today{SEP}DPD …00002"),
    ],
)
async def test_parcel_app_names_go_with_item_names(
    env: Env, item_names: bool, named: str, plain: str
) -> None:
    """A parcel's Parcel app name shows when it has no items, like item names.

    It's left out when it repeats the title, and for private parcels. Without
    item names, two packages that read alike say the end of their numbers.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_ITEM_NAMES: item_names, CONF_COLLAPSE_THRESHOLD: 9})
    coat = env.parcel(eta=on(), merchant="Zalando", carrier="ctt", name="Winter coat")
    scarf = env.parcel(eta=on(), items=("Blue scarf",), name="Scarf, gift wrap")
    same = env.parcel(eta=on(), merchant="Etsy", carrier="gls", name=" etsy ")
    gift = env.parcel(eta=on(), owners=(ALEX,), private=True, name="Board game")
    await env.start()
    await env.goto(at(8))
    assert summary(phone.take()) == [
        (tag_of(coat), named),
        (tag_of(scarf), plain),
        (tag_of(same), f"Expected today{SEP}GLS"),
        (tag_of(gift), f"Expected today{SEP}DPD" + ("" if item_names else " …00004")),
    ]


async def test_a_box_carrying_several_orders_shows_them(env: Env) -> None:
    """A package carrying several orders shows them all, not the last one
    joined, with item names on (#48)."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_ITEM_NAMES: True, CONF_COLLAPSE_THRESHOLD: 9})
    box = env.parcel(eta=on(), carrier="correos_express", name="Caderno A5")
    for index, name in enumerate(("Cabo USB-C 2 m", "Capa", "Caderno A5"), 1):
        origin = Origin(
            id=f"carried-{index}",
            source=Source.PARCELAPP,
            time=dt_util.utcnow(),
            order_numbers=(f"40{index}-1234567-1234567",),
            amazon_shipment_id=f"Sh{index}pment0",
            name=name,
        )
        box.origins[origin.id] = origin
    box.touch(dt_util.utcnow())
    await env.start()
    await env.goto(at(8))
    assert summary(phone.take()) == [
        (
            tag_of(box),
            f"Expected today{SEP}Correos Express{SEP}3 orders: Cabo USB-C 2 m; Capa; +1",
        )
    ]


async def test_orders_an_undo_took_out_of_a_box_were_told_with_it(env: Env) -> None:
    """Undo on the delivery day takes a box's orders out of it. Devices were
    told of them as part of the box: none starts an activity, alerts, or
    pushes the day into the shared activity, until it has news of its own
    (#38 round 2)."""
    phone = env.phone("Alex iPhone", ALEX)
    box = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant=None, carrier="correos_express")
    now = dt_util.utcnow()
    for index in range(1, 4):
        tracking = Origin(
            id=f"order-{index}",
            source=Source.PARCELAPP,
            time=now,
            order_numbers=(f"40{index}-1234567-1234567",),
            amazon_shipment_id=f"Sh{index}pment0",
        )
        box.origins[tracking.id] = tracking
        box.events.append(
            ParcelEvent(
                time=now,
                source=Source.PARCELAPP,
                origin=tracking.id,
                status=S.IN_TRANSIT,
                eta=on(),
            )
        )
    box.auto_merged = AutoMerge(
        origin="order-1",
        at=now,
        reason="amazon_tracking",
        origins=("order-2", "order-3"),
        groups=(("order-1",), ("order-2",), ("order-3",)),
    )
    box.touch(now)
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in phone.take()] == [tag_of(box)]

    await env.goto(at(11))
    assert undo_auto_merge(env.host.data, box.id, dt_util.utcnow()) is not None
    orders = [parcel for parcel in env.host.data.parcels.values() if parcel is not box]
    assert len(orders) == 3
    env.changed()
    await env.settle()
    assert all(
        payload["data"]["tag"] == tag_of(box) and payload["data"].get("silent")
        for payload in phone.take()
    )

    await env.goto(at(11, 30))
    env.change(orders[0], S.OUT_FOR_DELIVERY)
    await env.settle()
    started = phone.take()
    assert [payload["data"]["tag"] for payload in started] == [tag_of(orders[0])]
    assert not started[0]["data"].get("silent")


async def test_date_an_undo_gives_back_is_no_news(env: Env) -> None:
    """A box's e-mail gave a time window, so its orders have no date of
    their own. After an Undo the Parcel app gives each its date back: that
    isn't news, as devices were told of them with the box (#38 round 3)."""
    phone = env.phone("Alex iPhone", ALEX)
    box = env.parcel(
        S.OUT_FOR_DELIVERY, window(10, 13), merchant=None, carrier="correos_express"
    )
    now = dt_util.utcnow()
    for index in range(1, 4):
        tracking = Origin(
            id=f"order-{index}",
            source=Source.PARCELAPP,
            time=now,
            order_numbers=(f"40{index}-1234567-1234567",),
            amazon_shipment_id=f"Sh{index}pment0",
        )
        box.origins[tracking.id] = tracking
        box.events.append(
            ParcelEvent(
                time=now,
                source=Source.PARCELAPP,
                origin=tracking.id,
                status=S.IN_TRANSIT,
            )
        )
    box.auto_merged = AutoMerge(
        origin="order-1",
        at=now,
        reason="amazon_tracking",
        origins=("order-2", "order-3"),
        groups=(("order-1",), ("order-2",), ("order-3",)),
    )
    box.touch(now)
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in phone.take()] == [tag_of(box)]

    await env.goto(at(11))
    assert undo_auto_merge(env.host.data, box.id, dt_util.utcnow()) is not None
    orders = [parcel for parcel in env.host.data.parcels.values() if parcel is not box]
    assert all(order.state.eta is None for order in orders)
    env.changed()
    await env.settle()
    phone.take()

    await env.goto(at(11, 5))
    now = dt_util.utcnow()
    for order in orders:
        [oid] = order.origins
        order.events.append(
            ParcelEvent(time=now, source=Source.PARCELAPP, origin=oid, eta=on())
        )
        order.touch(now)
    env.changed()
    await env.settle()
    assert all(
        payload["data"]["tag"] == tag_of(box) and payload["data"].get("silent")
        for payload in phone.take()
    )


async def test_switches(env: Env, hass: HomeAssistant) -> None:
    """The switches stop and resume the phones and the persistent notification."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on())
    notifier = await env.start()
    assert notifier.live_activities_enabled
    assert notifier.daily_notification_enabled
    await env.goto(at(8))
    assert len(iphone.take()) == 1

    await notifier.async_set_live_activities(False)
    assert iphone.take() == [end(tag_of(parcel))]
    assert env.host.data.engine[STATE_KEY]["live_activities"] is False

    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    notifier = await env.restart()
    assert not notifier.live_activities_enabled
    assert iphone.take() == ipad.take() == []

    await notifier.async_set_live_activities(True)
    message = f"Out for delivery{SEP}DPD"
    assert iphone.take() == [
        activity(tag_of(parcel, 2), "Amazon", message, "Today", 3, OUT, 0.9)
    ]
    assert ipad.take() == [
        {
            "title": "Amazon",
            "message": message,
            "data": {"tag": tag_of(parcel), "url": link_of(parcel), "push": URGENT},
        }
    ]

    await notifier.async_set_daily_notification(False)
    assert persistent(hass) is None
    assert env.host.data.engine[STATE_KEY]["daily_notification"] is False
    env.changed()
    await env.settle()
    assert persistent(hass) is None

    await notifier.async_set_daily_notification(True)
    assert f"- Amazon{SEP}DPD{SEP}Out for delivery" in (persistent(hass) or "")


async def test_persistent_notification(env: Env, hass: HomeAssistant) -> None:
    """The day's list appears at the start time and is replaced the next morning."""
    env.hub()
    out = env.parcel(eta=window(13, 14))
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt", items=("Blue scarf",))
    shop = env.parcel(eta=on(), merchant="Shop store", carrier="gls")
    env.parcel(eta=on(NEXT_DAY), merchant="IKEA", carrier="correos")
    env.parcel(eta=on(), merchant="Etsy", carrier="ctt", private=True)
    await env.start()
    assert persistent(hass) is None

    await env.goto(at(8))
    assert persistent(hass) == lines(
        "**4 parcels today**",
        "",
        f"- Amazon{SEP}DPD{SEP}Expected today 13:00{DASH}14:00",
        f"- Shop store{SEP}GLS{SEP}Expected today",
        f"- Zalando{SEP}CTT{SEP}Expected today",
        "- +1 private parcel",
        "",
        f"[Open Parcels]({PATH})",
    )

    await env.goto(at(9))
    env.change(out, S.OUT_FOR_DELIVERY, eta=window(13, 14))
    await env.goto(at(10, 42))
    env.change(shop, S.DELIVERED)
    await env.settle()
    today = [
        f"- Amazon{SEP}DPD{SEP}Out for delivery 13:00{DASH}14:00",
        f"- Zalando{SEP}CTT{SEP}Expected today",
        f"- Shop store{SEP}GLS{SEP}Delivered 10:42 {CHECK}",
        "- +1 private parcel",
        "",
        f"[Open Parcels]({PATH})",
    ]
    assert persistent(hass) == lines("**4 parcels today**", "", *today)

    # Overnight it is still the list of the day before.
    await env.goto(at(0, 30, NEXT_DAY))
    today[1] = f"- Zalando{SEP}CTT{SEP}Expected yesterday"
    assert persistent(hass) == lines("**4 parcels yesterday**", "", *today)

    await env.goto(at(8, day=NEXT_DAY))
    assert persistent(hass) == lines(
        "**1 parcel today**",
        "",
        f"- IKEA{SEP}Correos{SEP}Expected today",
        "",
        f"[Open Parcels]({PATH})",
    )

    # Nothing is expected on the third day, and old days are forgotten.
    third_day = DAY + timedelta(days=2)
    await env.goto(at(8, day=third_day))
    assert persistent(hass) is None
    assert sorted(env.host.data.engine[STATE_KEY]["days"]) == [
        NEXT_DAY.isoformat(),
        third_day.isoformat(),
    ]


async def test_persistent_notification_lists_a_missed_delivery_waiting_at_a_point(
    env: Env, hass: HomeAssistant
) -> None:
    """A missed delivery the carrier took to a point is that day's problem,
    then a pickup as the page shows it, for a week from the miss, as a parcel
    ready for pickup: "from" while it can't be collected yet, gone once
    collected. One without a point is listed on its day only; a private one
    is counted.
    """
    env.hub()
    zalando = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    fnac = env.parcel(eta=on(), merchant="Fnac", carrier="ctt")
    decathlon = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    secret = env.parcel(eta=on(), merchant="Etsy", carrier="ctt", private=True)
    env.parcel(eta=on(NEXT_DAY), merchant="IKEA", carrier="ctt")
    await env.start()
    for parcel, minute, point, later in (
        (zalando, 9, "Loja CTT Avenidas Novas, Rua Exemplo 1", NEXT_DAY),
        (fnac, 20, "Cacifo CTT Saldanha", DAY + timedelta(days=2)),
        (decathlon, 30, None, None),
        (secret, 40, "Loja CTT Saldanha", None),
    ):
        await env.goto(at(14, minute))
        env.change(
            parcel,
            S.ATTEMPTED,
            sent=at(14, minute),
            pickup_point=point,
            collect_by=DAY + timedelta(days=10) if parcel is zalando else None,
            available_from=later,
            label="ctt.pt",
        )
    await env.settle()
    end_lines = ("- +1 private parcel", "", f"[Open Parcels]({PATH})")
    assert persistent(hass) == lines(
        "**4 parcels today**",
        "",
        f"- Zalando{SEP}CTT{SEP}Delivery attempted, reported 14:09, taken to Loja"
        " CTT Avenidas Novas, Rua Exemplo 1, from tomorrow, collect by Sun 28 Jun",
        f"- Fnac{SEP}CTT{SEP}Delivery attempted, reported 14:20, taken to Cacifo"
        " CTT Saldanha, from Sat 20 Jun",
        f"- Decathlon{SEP}CTT{SEP}Delivery attempted, reported 14:30",
        *end_lines,
    )

    await env.goto(at(8, 0, NEXT_DAY))
    waits = (
        f"- Zalando{SEP}CTT{SEP}Waiting for pickup at Loja CTT Avenidas Novas, Rua"
        " Exemplo 1, collect by Sun 28 Jun"
    )
    assert persistent(hass) == lines(
        "**4 parcels today**",
        "",
        waits,
        f"- Fnac{SEP}CTT{SEP}Waiting for pickup at Cacifo CTT Saldanha, from tomorrow",
        f"- IKEA{SEP}CTT{SEP}Expected today",
        *end_lines,
    )

    saturday = DAY + timedelta(days=2)
    await env.goto(at(10, 0, saturday))
    env.change(zalando, S.DELIVERED)
    await env.settle()
    fnac_waits = f"- Fnac{SEP}CTT{SEP}Waiting for pickup at Cacifo CTT Saldanha"
    assert persistent(hass) == lines(
        "**3 parcels today**",
        "",
        fnac_waits,
        f"- Zalando{SEP}CTT{SEP}Delivered 10:00 {CHECK}",
        *end_lines,
    )

    await env.goto(at(8, 0, saturday + timedelta(days=1)))
    assert persistent(hass) == lines("**2 parcels today**", "", fnac_waits, *end_lines)
    await env.goto(at(8, 0, DAY + timedelta(days=6)))
    assert persistent(hass) == lines("**2 parcels today**", "", fnac_waits, *end_lines)
    await env.goto(at(8, 0, DAY + timedelta(days=7)))
    assert persistent(hass) is None


async def test_persistent_notification_one_line_per_shipment(
    env: Env, hass: HomeAssistant
) -> None:
    """Packages of one shipment share a line per status; delivered ones don't."""
    env.hub()
    packages = [
        env.parcel(eta=on(), merchant="Loja Exemplo", carrier="gls") for _ in range(4)
    ]
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()

    await env.goto(at(8))
    assert persistent(hass) == lines(
        "**5 parcels today**",
        "",
        f"- Loja Exemplo{SEP}GLS{SEP}4 packages{SEP}Expected today",
        f"- Zalando{SEP}CTT{SEP}Expected today",
        "",
        f"[Open Parcels]({PATH})",
    )

    await env.goto(at(10, 42))
    env.change(packages[0], S.DELIVERED)
    await env.goto(at(11, 5))
    env.change(packages[2], S.DELIVERED)
    await env.settle()
    assert persistent(hass) == lines(
        "**5 parcels today**",
        "",
        f"- Loja Exemplo{SEP}GLS{SEP}2 packages{SEP}Expected today",
        f"- Zalando{SEP}CTT{SEP}Expected today",
        f"- Loja Exemplo{SEP}GLS{SEP}Delivered 10:42 {CHECK}",
        f"- Loja Exemplo{SEP}GLS{SEP}Delivered 11:05 {CHECK}",
        "",
        f"[Open Parcels]({PATH})",
    )


async def test_delivered_packages_of_a_shipment_that_read_alike_say_their_ends(
    env: Env, hass: HomeAssistant
) -> None:
    """Two packages of a shipment delivered the same minute keep a line each,
    told apart by the end of their numbers, as on the phones (#51 review)."""
    env.hub()
    packages = [
        env.parcel(eta=on(), merchant="Loja Exemplo", carrier="gls") for _ in range(3)
    ]
    await env.start()
    await env.goto(at(18, 22))
    env.change(packages[0], S.DELIVERED)
    env.change(packages[1], S.DELIVERED)
    await env.settle()
    assert persistent(hass) == lines(
        "**3 parcels today**",
        "",
        f"- Loja Exemplo{SEP}GLS{SEP}Expected today",
        f"- Loja Exemplo{SEP}GLS …00001{SEP}Delivered 18:22 {CHECK}",
        f"- Loja Exemplo{SEP}GLS …00002{SEP}Delivered 18:22 {CHECK}",
        "",
        f"[Open Parcels]({PATH})",
    )


async def test_persistent_notification_packages_probably_delivered(
    env: Env, hass: HomeAssistant
) -> None:
    """Packages only inferred delivered share a line, after those delivered.

    Their time is another package's: they come after those with a time.
    """
    env.hub()
    packages = [
        env.parcel(eta=on(), merchant="Loja Exemplo", carrier="gls") for _ in range(4)
    ]
    other = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))

    await env.goto(at(10, 42))
    env.infer(packages[1])
    env.infer(packages[2])
    env.change(packages[0], S.DELIVERED)
    await env.settle()
    assert persistent(hass) == lines(
        "**5 parcels today**",
        "",
        f"- Loja Exemplo{SEP}GLS{SEP}Expected today",
        f"- Zalando{SEP}CTT{SEP}Expected today",
        f"- Loja Exemplo{SEP}GLS{SEP}Delivered 10:42 {CHECK}",
        f"- Loja Exemplo{SEP}GLS{SEP}2 packages{SEP}Probably delivered",
        "",
        f"[Open Parcels]({PATH})",
    )

    await env.goto(at(11, 5))
    env.change(other, S.DELIVERED)
    await env.settle()
    assert persistent(hass) == lines(
        "**5 parcels today**",
        "",
        f"- Loja Exemplo{SEP}GLS{SEP}Expected today",
        f"- Loja Exemplo{SEP}GLS{SEP}Delivered 10:42 {CHECK}",
        f"- Zalando{SEP}CTT{SEP}Delivered 11:05 {CHECK}",
        f"- Loja Exemplo{SEP}GLS{SEP}2 packages{SEP}Probably delivered",
        "",
        f"[Open Parcels]({PATH})",
    )


async def test_pickup(env: Env, hass: HomeAssistant) -> None:
    """Ready after the cut-off: on the lock screen the next day, then only listed."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(
        eta=on(), merchant="Decathlon", carrier="ctt", pickup_point="Locker 12"
    )
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1

    await env.goto(at(22, 30))
    assert phone.take() == [end(tag_of(parcel))]
    env.change(parcel, S.READY_FOR_PICKUP)
    await env.settle()
    assert phone.take() == []

    await env.goto(at(8, day=NEXT_DAY))
    assert phone.take() == [
        activity(
            tag_of(parcel),
            "Decathlon",
            f"Ready at Locker 12{SEP}CTT",
            "Pickup",
            3,
            SHOP,
            0.7,
        )
    ]

    await env.goto(at(22, day=NEXT_DAY))
    assert phone.take() == [end(tag_of(parcel))]

    await env.goto(at(8, day=DAY + timedelta(days=2)))
    assert phone.take() == []
    assert persistent(hass) == lines(
        "**1 parcel today**",
        "",
        f"- Decathlon{SEP}CTT{SEP}Ready for pickup at Locker 12",
        "",
        f"[Open Parcels]({PATH})",
    )


async def test_pickup_says_where_and_until_when(env: Env, hass: HomeAssistant) -> None:
    """A pickup names its point without the address, and the last day to collect."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 1

    await env.goto(at(10, 15))
    env.change(
        parcel,
        S.READY_FOR_PICKUP,
        sent=at(10, 15),
        pickup_point="Papelaria Exemplo do Bairro Alto, Rua Inventada 7, Lisboa",
    )
    await env.settle()
    ready = f"Ready at Papelaria Exemplo do Bairro{ELLIPSIS}"
    assert iphone.take() == [
        activity(
            tag_of(parcel), "Decathlon", f"{ready}{SEP}CTT", "Pickup", 3, SHOP, 0.7
        )
    ]
    assert (
        summary(ipad.take())
        == summary(android.take())
        == [(tag_of(parcel), f"{ready}{SEP}CTT")]
    )

    # A later e-mail gives the last day: a quiet update and no new notification.
    await env.goto(at(10, 50))
    env.change(
        parcel, S.READY_FOR_PICKUP, sent=at(10, 50), collect_by=date(2026, 6, 24)
    )
    await env.settle()
    assert iphone.take() == [
        activity(
            tag_of(parcel),
            "Decathlon",
            f"{ready}{SEP}collect by Wed 24{SEP}CTT",
            "Pickup",
            3,
            SHOP,
            0.7,
            silent=True,
        )
    ]
    assert ipad.take() == android.take() == []
    assert (
        f"- Decathlon{SEP}CTT{SEP}Ready for pickup at Papelaria Exemplo do Bairro "
        f"Alto, Rua I{ELLIPSIS}, collect by Wed 24 Jun"
    ) in str(persistent(hass)).splitlines()


@pytest.mark.parametrize("pins", [False, True], ids=["pins-off", "pins-on"])
async def test_a_code_in_a_pickup_points_name_stays_off_the_lock_screen(
    env: Env, hass: HomeAssistant, pins: bool
) -> None:
    """A code stored in a pickup point's name, as before 0.3.0, shows nowhere.

    Not on iPhones or Android phones, nor in the persistent notification.
    With PINs on, iPhones show the parcel's own code, once.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    android = env.phone("Sam Pixel", SAM, "android")
    if pins:
        env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    parcel = env.parcel(
        S.READY_FOR_PICKUP,
        merchant="Decathlon",
        carrier="gls",
        pickup_point="GLS ParcelShop Sol PIN 4829",
        pickup_code="4829",
    )
    await env.start()
    await env.goto(at(8))
    env.token(iphone, tag_of(parcel))
    await env.goto(at(8) + timedelta(seconds=5))
    text = str([*iphone.take(), *android.take(), persistent(hass)])
    assert "Ready at GLS ParcelShop Sol" in text
    assert "Sol PIN" not in text
    assert text.count("4829") == (1 if pins else 0)


def pending_return(entry: ReturnEntry, gen: int = 1, **kwargs: Any) -> dict[str, Any]:
    """Return the payload of a return pickup still to come, by CTT for Zalando."""
    return activity(
        ret_tag(entry, gen),
        "Zalando",
        f"Return pickup today{SEP}CTT",
        "Return",
        3,
        RETURN,
        0.6,
        **kwargs,
    )


async def test_return_pickup(env: Env, hass: HomeAssistant) -> None:
    """A return pickup has its own pink activity until it's marked picked up.

    Marking it is a quiet update, and the activity ends half an hour later,
    like a delivered parcel's. A pickup on another day waits for that day.
    """
    phone = env.phone("Alex iPhone", ALEX)
    entry = env.ret(items=("Winter coat",))
    later = env.ret("Decathlon", "dpd", NEXT_DAY)
    notifier = await env.start()
    await env.goto(at(8))
    assert phone.take() == [pending_return(entry)]
    listed = lines(
        "**1 return pickup today**",
        "",
        f"- Zalando{SEP}CTT{SEP}Return pickup today",
        "",
        f"[Open Parcels]({PATH})",
    )
    assert persistent(hass) == listed
    assert notifier.diagnostics()["today"]["return_pickups"] == 1

    env.changed()
    await env.settle()
    assert phone.take() == []

    await env.goto(at(10, 42))
    env.picked_up(entry)
    await env.settle()
    assert phone.take() == [
        activity(
            ret_tag(entry),
            "Zalando",
            f"Return picked up {CHECK} 10:42{SEP}CTT",
            f"{CHECK} 10:42",
            4,
            RETURN,
            0.2,
            silent=True,
        )
    ]
    done = lines(
        "**1 return pickup today**",
        "",
        f"- Zalando{SEP}CTT{SEP}Return picked up 10:42 {CHECK}",
        "",
        f"[Open Parcels]({PATH})",
    )
    assert persistent(hass) == done

    await env.goto(at(11, 5))
    assert phone.take() == []
    await env.goto(at(11, 13))
    assert phone.take() == [end(ret_tag(entry))]

    await env.goto(at(0, 30, NEXT_DAY))
    assert persistent(hass) == done.replace("today", "yesterday")

    await env.goto(at(8, day=NEXT_DAY))
    assert phone.take() == [
        activity(
            ret_tag(later),
            "Decathlon",
            f"Return pickup today{SEP}DPD",
            "Return",
            3,
            RETURN,
            0.6,
        )
    ]
    # Not marked picked up: like a parcel's, it starts again before Apple's
    # limit, and the cut-off ends it.
    await env.goto(at(15, 30, NEXT_DAY))
    assert summary(phone.take()) == [
        (ret_tag(later), END),
        (ret_tag(later, 2), f"Return pickup today{SEP}DPD"),
    ]
    await env.goto(at(22, day=NEXT_DAY))
    assert phone.take() == [end(ret_tag(later, 2))]


async def test_return_pickup_undo(env: Env) -> None:
    """Undo shows the return pickup again: quietly, or anew once it ended."""
    phone = env.phone("Alex iPhone", ALEX)
    entry = env.ret()
    await env.start()
    await env.goto(at(8))
    assert phone.take() == [pending_return(entry)]

    await env.goto(at(10, 42))
    env.picked_up(entry)
    await env.settle()
    assert summary(phone.take()) == [
        (ret_tag(entry), f"Return picked up {CHECK} 10:42{SEP}CTT")
    ]

    await env.goto(at(11, 5))
    env.picked_up(entry, False)
    await env.settle()
    assert phone.take() == [pending_return(entry, silent=True)]
    await env.goto(at(11, 13))
    assert phone.take() == []

    await env.goto(at(13, 40))
    env.picked_up(entry)
    await env.settle()
    assert summary(phone.take()) == [
        (ret_tag(entry), f"Return picked up {CHECK} 13:40{SEP}CTT")
    ]
    await env.goto(at(14, 11))
    assert phone.take() == [end(ret_tag(entry))]

    await env.goto(at(15))
    env.picked_up(entry, False)
    await env.settle()
    assert phone.take() == [pending_return(entry, 2)]


async def test_one_activity_per_return_pickup(env: Env) -> None:
    """A return pickup starts one activity, whatever else happens that day."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    entry = env.ret()
    notifier = await env.start()
    await env.goto(at(8))
    assert summary(phone.take()) == [
        (tag_of(parcel), f"Expected today{SEP}DPD"),
        (ret_tag(entry), f"Return pickup today{SEP}CTT"),
    ]

    env.changed()
    await env.settle()
    await env.goto(at(9))
    notifier = await env.restart()
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    await env.goto(at(10, 42))
    env.picked_up(entry)
    await env.settle()
    await env.goto(at(11, 5))
    env.picked_up(entry, False)
    await env.settle()
    await env.goto(at(13, 40))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert [
        payload["data"]["tag"]
        for payload in phone.take()
        if not payload["data"].get("silent")
    ] == [tag_of(parcel), tag_of(parcel)]
    assert notifier.diagnostics()["today"]["activity_starts"] == 2


async def test_return_pickup_joins_and_leaves(env: Env, hass: HomeAssistant) -> None:
    """A return whose pickup becomes today joins; one moved to another day leaves.

    One picked up before the start time starts nothing, until someone takes
    that back.
    """
    phone = env.phone("Alex iPhone", ALEX)
    early = env.ret()
    moved = env.ret("Decathlon", "dpd")
    await env.start()
    await env.goto(at(7, 30))
    env.picked_up(early)
    await env.settle()
    await env.goto(at(8))
    assert summary(phone.take()) == [(ret_tag(moved), f"Return pickup today{SEP}DPD")]
    assert (
        f"- Zalando{SEP}CTT{SEP}Return picked up 07:30 {CHECK}"
        in str(persistent(hass)).splitlines()
    )

    await env.goto(at(9))
    moved.origins["m-later"] = ReturnOrigin(
        message="m-later",
        time=dt_util.utcnow(),
        merchant="Decathlon",
        carrier="dpd",
        pickup=NEXT_DAY,
        pickup_rule=PickupRule.EMAIL,
    )
    env.changed()
    await env.settle()
    assert phone.take() == [end(ret_tag(moved))]

    await env.goto(at(11, 5))
    late = env.ret("IKEA", "gls")
    env.changed()
    await env.settle()
    assert phone.take() == [
        activity(
            ret_tag(late),
            "IKEA",
            f"Return pickup today{SEP}GLS",
            "Return",
            3,
            RETURN,
            0.6,
        )
    ]

    await env.goto(at(12))
    env.picked_up(early, False)
    await env.settle()
    assert phone.take() == [pending_return(early)]


async def test_return_pickups_in_the_combined_activity(env: Env) -> None:
    """Return pickups count toward the threshold but are listed apart."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 2})
    first = env.parcel(eta=window(13, 14))
    second = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    entry = env.ret()
    notifier = await env.start()
    await env.goto(at(8))
    next_up = f"next: Amazon via DPD 13{DASH}14h"
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 2 delivered{SEP}1 return pickup{SEP}{next_up}",
            "0/3",
            0,
            RETURN,
            0.6,
            progress_max=3,
        )
    ]

    await env.goto(at(10, 42))
    env.picked_up(entry)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 2 delivered{SEP}1 return picked up {CHECK}{SEP}{next_up}",
            "1/3",
            1,
            BOX,
            0.5,
            progress_max=3,
            silent=True,
        )
    ]

    await env.goto(at(11, 5))
    env.change(first, S.DELIVERED)
    env.change(second, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"2 of 2 delivered {CHECK}{SEP}1 return picked up {CHECK}",
            "3/3",
            3,
            DONE,
            0.2,
            progress_max=3,
        )
    ]
    await env.goto(at(11, 36))
    assert phone.take() == [end(COMBINED)]
    assert notifier.diagnostics()["today"]["activity_starts"] == 1


async def test_return_pickups_alone_can_be_combined(env: Env) -> None:
    """A second return pickup over the threshold combines them."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    entry = env.ret()
    await env.start()
    await env.goto(at(8))
    assert phone.take() == [pending_return(entry)]

    await env.goto(at(11, 5))
    env.ret("IKEA", "gls")
    env.changed()
    await env.settle()
    assert phone.take() == [
        end(ret_tag(entry)),
        activity(
            COMBINED,
            "Parcels today",
            "2 return pickups",
            "0/2",
            0,
            RETURN,
            0.6,
            progress_max=2,
        ),
    ]

    await env.goto(at(13, 40))
    env.picked_up(entry)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 return pickup{SEP}1 return picked up {CHECK}",
            "1/2",
            1,
            RETURN,
            0.6,
            progress_max=2,
            silent=True,
        )
    ]


async def test_private_return_pickups(env: Env, hass: HomeAssistant) -> None:
    """A private return, or one of a private parcel's order, reaches its owners only.

    Item names show only for shared returns.
    """
    alex = env.phone("Alex iPhone", ALEX)
    sam = env.phone("Sam iPhone", SAM)
    env.hub(**{CONF_ITEM_NAMES: True, CONF_COLLAPSE_THRESHOLD: 9})
    shared = env.ret(items=("Winter coat", "Wool hat"))
    mine = env.ret("Etsy", "gls", items=("Board game",), owners=(SAM,), private=True)
    gift = env.ret(
        "IKEA", "dpd", items=("Blue scarf",), order_numbers=("ZX2026061077",)
    )
    env.parcel(
        S.DELIVERED,
        merchant="IKEA",
        owners=(ALEX,),
        private=True,
        order_numbers=("ZX2026061077",),
        when=at(10, day=DAY - timedelta(days=4)),
    )
    await env.start()
    await env.goto(at(8))
    named = (ret_tag(shared), f"Return pickup today{SEP}CTT{SEP}Winter coat +1 more")
    assert summary(alex.take()) == [
        named,
        (ret_tag(gift), f"Return pickup today{SEP}DPD"),
    ]
    assert summary(sam.take()) == [
        named,
        (ret_tag(mine), f"Return pickup today{SEP}GLS"),
    ]
    listed = str(persistent(hass)).splitlines()
    assert f"- Zalando{SEP}CTT{SEP}Return pickup today" in listed
    assert "- +2 private return pickups" in listed
    assert not any("IKEA" in row or "Etsy" in row for row in listed)


async def test_persistent_notification_lists_return_pickups(
    env: Env, hass: HomeAssistant
) -> None:
    """The day's list names the return pickups after the parcels."""
    env.hub()
    env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    done = env.ret("IKEA", "gls")
    env.ret()
    env.ret("Etsy", "dpd")
    env.ret("Late Shop", "dpd", private=True, owners=(SAM,))
    env.ret("Shop store", None, NEXT_DAY)
    env.parcel(eta=on(), merchant="Loja Exemplo", carrier="gls", private=True)
    await env.start()
    await env.goto(at(10, 42))
    env.picked_up(done)
    await env.settle()
    rows = [
        f"- Decathlon{SEP}CTT{SEP}Expected today",
        f"- Etsy{SEP}DPD{SEP}Return pickup today",
        f"- Zalando{SEP}CTT{SEP}Return pickup today",
        f"- IKEA{SEP}GLS{SEP}Return picked up 10:42 {CHECK}",
        "- +1 private parcel",
        "- +1 private return pickup",
        "",
        f"[Open Parcels]({PATH})",
    ]
    assert persistent(hass) == lines(
        "**2 parcels and 4 return pickups today**", "", *rows
    )

    await env.goto(at(0, 30, NEXT_DAY))
    rows[0] = f"- Decathlon{SEP}CTT{SEP}Expected yesterday"
    rows[1] = f"- Etsy{SEP}DPD{SEP}Return pickup yesterday"
    rows[2] = f"- Zalando{SEP}CTT{SEP}Return pickup yesterday"
    assert persistent(hass) == lines(
        "**2 parcels and 4 return pickups yesterday**", "", *rows
    )

    await env.goto(at(8, day=NEXT_DAY))
    assert persistent(hass) == lines(
        "**1 return pickup today**",
        "",
        f"- Shop store{SEP}Return pickup today",
        "",
        f"[Open Parcels]({PATH})",
    )


async def test_return_pickup_on_ipads_and_android(env: Env) -> None:
    """iPads and Android phones get one notification per return pickup."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    entry = env.ret()
    await env.start()
    await env.goto(at(8))
    message = f"Return pickup today{SEP}CTT"
    link = f"{PATH}?return={entry.id}"
    assert ipad.take() == [
        {
            "title": "Zalando",
            "message": message,
            "data": {"tag": ret_tag(entry), "url": link},
        }
    ]
    assert android.take() == [
        {
            "title": "Zalando",
            "message": message,
            "data": {
                "tag": ret_tag(entry),
                "clickAction": link,
                "notification_icon": RETURN,
                "color": PINK,
            },
        }
    ]

    await env.goto(at(10, 42))
    env.picked_up(entry)
    await env.settle()
    env.picked_up(entry, False)
    await env.settle()
    await env.restart()
    assert ipad.take() == android.take() == []


@pytest.mark.parametrize("updated", [True, False], ids=["updated", "started late"])
async def test_return_pickups_set_before_the_start_wait(
    env: Env, hass: HomeAssistant, updated: bool
) -> None:
    """Started after the start time, returns set before it start nothing that day.

    Their carrier may have come hours ago: after an update from a release
    without return pickups, whose day has none, or when Home Assistant was
    down at the start time. The persistent notification still lists them.
    A return an e-mail sets for today afterwards joins; one from an older
    e-mail, read only now, doesn't. Taking back a "picked up" makes a waiting
    return join.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    waiting = env.ret()
    env.ret("Decathlon", "dpd")
    if updated:
        env.host.data.engine[STATE_KEY] = {
            "version": 1,
            "days": {
                DAY.isoformat(): {
                    "morning": True,
                    "board": [],
                    "combined": [],
                    "activities": {},
                    "notified": {},
                }
            },
        }
    env.freezer.move_to(at(15))
    notifier = await env.start()
    await env.settle()
    assert iphone.take() == ipad.take() == []
    assert notifier.diagnostics()["today"]["return_pickups"] == 0
    listed = str(persistent(hass)).splitlines()
    assert f"- Zalando{SEP}CTT{SEP}Return pickup today" in listed
    assert f"- Decathlon{SEP}DPD{SEP}Return pickup today" in listed

    await env.goto(at(15, 10))
    late = env.ret("IKEA", "gls")
    env.ret("Etsy", "dpd", sent=at(18, day=DAY - timedelta(days=1)))
    env.changed()
    await env.settle()
    joined = [(ret_tag(late), f"Return pickup today{SEP}GLS")]
    assert summary(iphone.take()) == summary(ipad.take()) == joined
    assert notifier.diagnostics()["today"]["return_pickups"] == 1

    await env.goto(at(15, 20))
    env.picked_up(waiting)
    await env.settle()
    assert iphone.take() == ipad.take() == []
    env.picked_up(waiting, False)
    await env.settle()
    joined = [(ret_tag(waiting), f"Return pickup today{SEP}CTT")]
    assert summary(iphone.take()) == summary(ipad.take()) == joined
    assert notifier.diagnostics()["today"]["return_pickups"] == 2


@pytest.mark.parametrize(("minute", "joins"), [(14, True), (15, False)])
async def test_return_pickups_join_within_15_minutes_of_the_start(
    env: Env, minute: int, joins: bool
) -> None:
    """Started shortly after the start time, the day's return pickups join."""
    phone = env.phone("Alex iPhone", ALEX)
    entry = env.ret()
    env.freezer.move_to(at(8, minute))
    await env.start()
    await env.settle()
    assert phone.take() == ([pending_return(entry)] if joins else [])


async def test_return_pickup_moved_to_today_after_the_start(env: Env) -> None:
    """After the start time, an e-mail that moves a pickup to today makes it join.

    One that repeats a pickup already today before the start doesn't.
    """
    phone = env.phone("Alex iPhone", ALEX)
    moved = env.ret(pickup=NEXT_DAY)
    repeated = env.ret("Decathlon", "dpd")
    env.freezer.move_to(at(15))
    await env.start()
    await env.settle()
    assert phone.take() == []

    await env.goto(at(15, 10))
    for entry in (moved, repeated):
        origin = next(iter(entry.origins.values()))
        later = replace(
            origin, message=f"{origin.message}-later", time=dt_util.utcnow(), pickup=DAY
        )
        entry.origins[later.message] = later
    env.changed()
    await env.settle()
    assert phone.take() == [pending_return(moved)]


@pytest.mark.parametrize(
    ("details", "message", "listed"),
    [
        # The carrier said when it tried.
        (
            {"when": at(11, 20), "sent": at(11, 50), "next_attempt": date(2026, 6, 22)},
            f"Missed 11:20{SEP}next attempt Mon 22",
            "Delivery attempted 11:20, next attempt Mon 22 Jun",
        ),
        # Only the e-mail's time is known: it doesn't pass for the attempt's.
        (
            {"when": at(11, 50), "sent": at(11, 50), "next_attempt": NEXT_DAY},
            f"Missed{SEP}reported 11:50{SEP}next attempt tomorrow",
            "Delivery attempted, reported 11:50, next attempt tomorrow",
        ),
        # The carrier took it to a pickup point.
        (
            {
                "when": at(11, 20),
                "sent": at(11, 50),
                "pickup_point": "Loja Exemplo, Avenida Inventada 3",
                "collect_by": date(2026, 6, 25),
            },
            f"Missed 11:20{SEP}taken to Loja Exemplo{SEP}collect by Thu 25",
            "Delivery attempted 11:20, taken to Loja Exemplo, Avenida Inventada 3, "
            "collect by Thu 25 Jun",
        ),
        (
            {"when": at(11, 20), "sent": at(11, 50), "collect_by": date(2026, 6, 25)},
            f"Missed 11:20{SEP}collect by Thu 25",
            "Delivery attempted 11:20, collect by Thu 25 Jun",
        ),
        # Only its day is known, and that's today.
        ({"timeless": True}, "Missed", "Delivery attempted"),
        (
            {"when": at(11, 20), "eta": on(NEXT_DAY)},
            f"Missed 11:20{SEP}Expected tomorrow",
            "Delivery attempted 11:20, expected tomorrow",
        ),
    ],
)
async def test_missed_attempt(
    env: Env, hass: HomeAssistant, details: dict[str, Any], message: str, listed: str
) -> None:
    """A missed attempt says when it happened and what comes next."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 1

    await env.goto(at(11, 50))
    env.change(parcel, S.ATTEMPTED, **details)
    await env.settle()
    shown = [(tag_of(parcel), f"{message}{SEP}DPD")]
    assert summary(iphone.take()) == summary(ipad.take()) == shown
    assert f"- Amazon{SEP}DPD{SEP}{listed}" in str(persistent(hass)).splitlines()


async def test_a_missed_delivery_that_is_first_news_joins_the_day(
    env: Env, hass: HomeAssistant
) -> None:
    """A missed delivery that is a parcel's first news, as a registered
    letter's notice, reaches the phones once, as any missed delivery does,
    when it happened since the last cut-off. One that happened before, read
    for the first time now, stays quiet, as old news does: the persistent
    notification lists it as waiting at its point, not as today's news.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    await env.start()
    await env.goto(at(8))
    old = env.parcel(
        S.ATTEMPTED,
        when=at(15, 0, DAY - timedelta(days=1)),
        merchant=None,
        carrier="ctt",
        pickup_point="Loja CTT Saldanha",
    )
    env.changed()
    await env.settle()
    assert iphone.take() == ipad.take() == []

    await env.goto(at(11, 50))
    missed = env.parcel(
        S.ATTEMPTED,
        when=at(11, 20),
        merchant=None,
        carrier="ctt",
        pickup_point="Loja CTT Avenidas Novas, Rua Exemplo 1",
    )
    env.changed()
    await env.settle()
    [started] = iphone.take()
    [told] = ipad.take()
    assert started["data"]["tag"] == told["data"]["tag"] == tag_of(missed)
    assert told["message"] == (
        f"Missed{SEP}reported 11:20{SEP}taken to Loja CTT Avenidas Novas"
    )
    listed = str(persistent(hass)).splitlines()
    assert f"- CTT{SEP}Waiting for pickup at Loja CTT Saldanha" in listed
    assert [line for line in listed if "Loja CTT Avenidas Novas" in line] == [
        f"- CTT{SEP}Delivery attempted, reported 11:20, taken to Loja CTT Avenidas"
        " Novas, Rua Exemplo 1"
    ]

    await env.goto(at(12))
    env.changed()
    await env.settle()
    assert iphone.take() == ipad.take() == []
    assert tag_of(old) not in str(env.notifier.diagnostics())


async def test_a_missed_delivery_to_collect_later_says_from_when(
    env: Env, hass: HomeAssistant
) -> None:
    """CTT's missed delivery that can be collected only from tomorrow says so,
    on the phones and in the persistent notification.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on(), merchant=None, carrier="ctt")
    await env.start()
    await env.goto(at(8))
    iphone.take()

    await env.goto(at(14, 9))
    env.change(
        parcel,
        S.ATTEMPTED,
        sent=at(14, 9),
        pickup_point="Loja CTT Avenidas Novas, Rua Exemplo 1",
        collect_by=DAY + timedelta(days=10),
        available_from=NEXT_DAY,
        label="ctt.pt",
    )
    await env.settle()
    missed = (
        f"Missed{SEP}reported 14:09{SEP}taken to Loja CTT Avenidas Novas"
        f"{SEP}from tomorrow{SEP}collect by Sun 28"
    )
    assert summary(ipad.take()) == [(tag_of(parcel), missed)]
    assert summary(iphone.take()) == [(tag_of(parcel), missed)]
    listed = str(persistent(hass))
    assert (
        "Delivery attempted, reported 14:09, taken to Loja CTT Avenidas Novas,"
        " Rua Exemplo 1, from tomorrow, collect by Sun 28 Jun"
    ) in listed


def as_on_an_ipad(told: dict[str, Any], parcel: Parcel) -> dict[str, Any]:
    """Return an iPad's notification of a parcel as an iPhone gets it."""
    return told | {"data": told["data"] | {"tag": news_tag(parcel)}}


@pytest.mark.parametrize("news", ["first news", "expected today"])
async def test_a_missed_delivery_moved_to_another_day_reaches_every_phone(
    env: Env, hass: HomeAssistant, news: str
) -> None:
    """A missed delivery that moves the parcel to another day reaches every phone.

    As a parcel's first news, with a next attempt tomorrow, or of one that
    was expected today and missed before the start time. An iPhone without
    an activity for it gets the notification iPads get, with the same text
    and sound, on the parcel's news tag; every phone once.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    if news == "first news":
        await env.start()
        await env.goto(at(14, 10))
        parcel = env.parcel(
            S.ATTEMPTED,
            on(NEXT_DAY),
            when=at(14, 7),
            merchant=None,
            carrier="ctt",
            next_attempt=NEXT_DAY,
        )
        env.changed()
        await env.settle()
        missed = f"Missed{SEP}reported 14:07{SEP}next attempt tomorrow"
    else:
        parcel = env.parcel(eta=on(), merchant=None, carrier="ctt")
        await env.start()
        env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
        await env.settle()
        await env.goto(at(7, 30))
        env.change(parcel, S.ATTEMPTED, eta=on(NEXT_DAY))
        await env.settle()
        assert iphone.take() == ipad.take() == pixel.take() == []
        await env.goto(at(8))
        missed = f"Missed 07:30{SEP}Expected tomorrow"
    [told] = ipad.take()
    [android] = pixel.take()
    assert summary([told]) == summary([android]) == [(tag_of(parcel), missed)]
    assert quiet_keys(told["data"]) == quiet_keys(android["data"]) == set()
    assert iphone.take() == [as_on_an_ipad(told, parcel)]
    assert "CTT" in str(persistent(hass))

    await env.goto(at(15))
    env.changed()
    await env.settle()
    assert iphone.take() == ipad.take() == pixel.take() == []


@pytest.mark.parametrize("day", ["tomorrow", "none"])
async def test_last_nights_delivery_corrected_to_a_missed_one(
    env: Env, day: str
) -> None:
    """A correction to a missed delivery replaces the delivery quietly.

    iPads, Android phones and an iPhone without an activity for the parcel,
    now expected tomorrow, get the same notification, quietly, in the
    delivery's place. Without a new day the parcel is today's again, and
    the iPhone starts its Live Activity, which iOS can't start quietly.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    await env.start()
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    await env.goto(at(23, 20))
    env.change(parcel, S.DELIVERED, when=at(23, 20))
    await env.settle()
    for phone in (iphone, ipad, pixel):
        phone.take()
    await env.goto(at(8, 0, NEXT_DAY))
    delivered = f"Delivered {CHECK} yesterday 23:20{SEP}DPD"
    assert summary(iphone.take()) == [(news_tag(parcel), delivered)]
    assert (
        summary(ipad.take()) == summary(pixel.take()) == [(tag_of(parcel), delivered)]
    )

    await env.goto(at(9, 0, NEXT_DAY))
    later = on(NEXT_DAY + timedelta(days=1)) if day == "tomorrow" else None
    env.change(parcel, S.ATTEMPTED, eta=later)
    await env.settle()
    missed = f"Missed 09:00{SEP}Expected tomorrow" if later else "Missed 09:00"
    [told] = ipad.take()
    [android] = pixel.take()
    assert (
        summary([told]) == summary([android]) == [(tag_of(parcel), f"{missed}{SEP}DPD")]
    )
    assert told["data"]["push"] == {"interruption-level": "passive"}
    assert android["data"]["alert_once"] is True
    if later:
        assert iphone.take() == [as_on_an_ipad(told, parcel)]
    else:
        assert iphone.take() == [
            activity(
                tag_of(parcel), "Zalando", f"{missed}{SEP}DPD", "Missed", 3, ALERT, 0.6
            ),
            end(news_tag(parcel)),
        ]


async def test_news_after_an_activity_ended_as_its_parcel_moved(env: Env) -> None:
    """Once a parcel's activity ended as it moved to tomorrow, news comes as on an iPad."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    await env.start()
    await env.goto(at(9))
    env.change(parcel, eta=on(NEXT_DAY))
    await env.settle()
    await env.goto(at(9, 31))
    assert iphone.take()[-1] == end(tag_of(parcel))
    assert ipad.take() == []

    await env.goto(at(12))
    env.change(parcel, S.EXCEPTION, eta=on(NEXT_DAY))
    await env.settle()
    [told] = ipad.take()
    assert summary([told]) == [
        (tag_of(parcel), f"Delivery problem{SEP}Expected tomorrow{SEP}DPD")
    ]
    assert iphone.take() == [as_on_an_ipad(told, parcel)]


async def test_a_parcel_moved_off_a_shared_activity_comes_as_on_an_ipad(
    env: Env,
) -> None:
    """A shared activity doesn't show a parcel moved to another day.

    Its missed delivery comes to the iPhone as on an iPad, and the shared
    activity loses it silently: one alert, as on the iPad.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    parcel = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in iphone.take()] == [COMBINED]

    await env.goto(at(12, 30))
    env.change(parcel, S.ATTEMPTED, eta=on(NEXT_DAY))
    await env.settle()
    [told] = ipad.take()
    assert summary([told]) == [
        (tag_of(parcel), f"Missed 12:30{SEP}Expected tomorrow{SEP}CTT")
    ]
    told_iphone, update = iphone.take()
    assert told_iphone == as_on_an_ipad(told, parcel)
    assert update["data"]["tag"] == COMBINED
    assert update["data"]["silent"] is True
    assert update["message"].startswith("0 of 1 delivered")

    env.changed()
    await env.settle()
    assert iphone.take() == ipad.take() == []


@pytest.mark.parametrize(
    ("details", "message", "listed"),
    [
        (
            {"left_at": LeftAt.NEIGHBOUR},
            f"Delivered {CHECK} 10:25{SEP}with a neighbour",
            f"Delivered 10:25 with a neighbour {CHECK}",
        ),
        # Only its day is known.
        (
            {"left_at": LeftAt.MAILBOX, "timeless": True},
            f"Delivered {CHECK}{SEP}in the mailbox",
            f"Delivered in the mailbox {CHECK}",
        ),
    ],
)
async def test_delivered_says_where_it_was_left(
    env: Env, hass: HomeAssistant, details: dict[str, Any], message: str, listed: str
) -> None:
    """The final state says where the parcel was left."""
    iphone = env.phone("Alex iPhone", ALEX)
    android = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 1

    await env.goto(at(10, 25))
    env.change(parcel, S.DELIVERED, **details)
    await env.settle()
    shown = [(tag_of(parcel), f"{message}{SEP}DPD")]
    assert summary(iphone.take()) == summary(android.take()) == shown
    assert f"- Amazon{SEP}DPD{SEP}{listed}" in str(persistent(hass)).splitlines()


def _amazon_said_it_delivers(order: Parcel, source: Source) -> None:
    """Add what 0.1.7 stored: Amazon as the carrier, without one of its numbers."""
    origin = Origin(
        id=f"said-{order.id}",
        source=source,
        time=at(7),
        carrier="amazon",
        merchant="Amazon",
    )
    order.origins[origin.id] = origin
    order.touch(at(7))


async def test_delivery_day_counts_packages(env: Env, hass: HomeAssistant) -> None:
    """Orders without a carrier number ride in the day's packages: 3 of 3."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 2})
    ctt = env.parcel(eta=on(), carrier="ctt_expresso")
    paack = [env.parcel(eta=on(), merchant=None, carrier="paack") for _ in range(2)]
    lamp = env.parcel(eta=on(), carrier=None, items=("Desk lamp",))
    gifts = env.parcel(
        eta=on(), carrier=None, items=("Blue scarf", "Wool hat", "Green gloves")
    )
    _amazon_said_it_delivers(lamp, Source.PARCELAPP)
    _amazon_said_it_delivers(gifts, Source.AI)
    assert lamp.state.carrier == gifts.state.carrier == "amazon"
    # The one-time repair forgets it.
    repair_store(env.host.data, at(7), since=3)
    assert len(env.host.data.parcels) == 5
    assert lamp.state.carrier is None
    assert gifts.state.carrier is None

    notifier = await env.start()
    await env.goto(at(8))
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 3 delivered{SEP}may hold 2 Amazon orders",
            "0/3",
            0,
            BOX,
            0.5,
            progress_max=3,
        )
    ]

    await env.goto(at(11, 10))
    env.change(ctt, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 3 delivered{SEP}may hold 2 Amazon orders",
            "1/3",
            1,
            BOX,
            0.5,
            progress_max=3,
        )
    ]

    await env.goto(at(14, 20))
    for box in paack:
        env.change(box, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"3 of 3 delivered {CHECK}{SEP}may have held 2 Amazon orders",
            "3/3",
            3,
            DONE,
            0.2,
            progress_max=3,
        )
    ]

    await env.goto(at(14, 51))
    assert phone.take() == [end(COMBINED)]

    # The Parcel app tells, without a date, that an order came: in a package.
    await env.goto(at(15, 2))
    env.change(lamp, S.DELIVERED, undated=True)
    await env.settle()
    assert phone.take() == []
    assert persistent(hass) == lines(
        "**3 parcels today**",
        "",
        f"- Amazon{SEP}CTT Expresso{SEP}Delivered 11:10 {CHECK}",
        f"- Paack …00002{SEP}Delivered 14:20 {CHECK}",
        f"- Paack …00003{SEP}Delivered 14:20 {CHECK}",
        f"- Amazon{SEP}2 orders{SEP}Possibly in a package from CTT Expresso",
        "",
        f"[Open Parcels]({PATH})",
    )
    assert notifier.diagnostics()["today"]["orders_in_a_box"] == 2


async def test_order_no_package_could_hold_counts_alone(env: Env) -> None:
    """An order that none of the day's packages could hold is its own entry."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    box = env.parcel(eta=on(), carrier="gls")
    alone = env.parcel(eta=on(), carrier=None)
    # The shop named CTT, which doesn't deliver the GLS package.
    alone.origins["named"] = Origin(
        id="named", source=Source.PARSER, time=at(7), carrier="ctt", merchant="Amazon"
    )
    alone.touch(at(7))
    env.parcel(eta=on(), carrier=None)
    await env.start()
    await env.goto(at(8))
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 2 delivered{SEP}may hold 1 Amazon order",
            "0/2",
            0,
            BOX,
            0.5,
            progress_max=2,
        )
    ]

    await env.goto(at(10))
    env.change(box, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 2 delivered{SEP}may hold 1 Amazon order",
            "1/2",
            1,
            BOX,
            0.5,
            progress_max=2,
        )
    ]
    await env.goto(at(10, 31))
    assert phone.take() == []


async def test_orders_wait_for_their_package(env: Env) -> None:
    """Until the package that may hold them comes, its orders are pending."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    amazon = env.parcel(eta=on(), carrier="ctt")
    zalando = env.parcel(eta=on(), merchant="Zalando", carrier="gls")
    env.parcel(eta=on(), carrier=None)
    await env.start()
    await env.goto(at(8))
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 2 delivered{SEP}may hold 1 Amazon order",
            "0/2",
            0,
            BOX,
            0.5,
            progress_max=2,
        )
    ]

    await env.goto(at(10))
    env.change(zalando, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 2 delivered{SEP}may hold 1 Amazon order",
            "1/2",
            1,
            BOX,
            0.5,
            progress_max=2,
        )
    ]
    await env.goto(at(10, 31))
    assert phone.take() == []

    await env.goto(at(12))
    env.change(amazon, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"2 of 2 delivered {CHECK}{SEP}may have held 1 Amazon order",
            "2/2",
            2,
            DONE,
            0.2,
            progress_max=2,
        )
    ]
    await env.goto(at(12, 31))
    assert phone.take() == [end(COMBINED)]


async def test_order_of_another_shop_counts_alone(env: Env) -> None:
    """A package from one shop never holds another shop's order."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    boxes = [
        env.parcel(eta=on(), carrier="ctt"),
        env.parcel(eta=on(), merchant="Zalando", carrier="gls"),
    ]
    env.parcel(eta=on(), carrier=None)
    env.parcel(eta=on(), merchant="Decathlon", carrier=None)
    await env.start()
    await env.goto(at(8))
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 3 delivered{SEP}may hold 1 Amazon order",
            "0/3",
            0,
            BOX,
            0.5,
            progress_max=3,
        )
    ]

    await env.goto(at(10))
    for box in boxes:
        env.change(box, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"2 of 3 delivered{SEP}may hold 1 Amazon order",
            "2/3",
            2,
            BOX,
            0.5,
            progress_max=3,
        )
    ]
    await env.goto(at(10, 31))
    assert phone.take() == []


async def test_package_shows_the_orders_it_may_hold(
    env: Env, hass: HomeAssistant
) -> None:
    """A package's activity names, as uncertain, the orders it may hold."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    env.hub(**{CONF_ITEM_NAMES: True, CONF_COLLAPSE_THRESHOLD: 9})
    box = env.parcel(eta=on(), carrier="ctt")
    lamp = env.parcel(eta=on(), carrier=None, items=("Desk lamp",))
    env.parcel(eta=on(), carrier=None, items=("Blue scarf", "Wool hat"))
    env.parcel(
        eta=on(), carrier=None, items=("Secret gift",), owners=(ALEX,), private=True
    )
    await env.start()
    await env.goto(at(8))
    # The private order is Alex's: his devices count it, without its items.
    possibly = f"CTT{SEP}Possibly: Desk lamp (+2){SEP}may hold 3 Amazon orders"
    assert iphone.take() == [
        activity(
            tag_of(box),
            "Amazon",
            f"Expected today{SEP}{possibly}",
            "Today",
            2,
            TRUCK,
            0.5,
        )
    ]
    assert ipad.take() == []

    await env.goto(at(10, 42))
    env.change(box, S.DELIVERED)
    await env.settle()
    # Once it came, it may have held them, as the page says.
    held = possibly.replace("may hold", "may have held")
    delivered = f"Delivered {CHECK} 10:42{SEP}{held}"
    assert iphone.take() == [
        activity(tag_of(box), "Amazon", delivered, f"{CHECK} 10:42", 4, DONE, 0.2)
    ]
    assert ipad.take() == [
        {
            "title": "Amazon",
            "message": delivered,
            "data": {"tag": tag_of(box), "url": link_of(box)},
        }
    ]

    await env.goto(at(10, 50))
    env.change(lamp, S.DELIVERED, undated=True)
    await env.settle()
    assert iphone.take() == ipad.take() == []
    await env.goto(at(11, 13))
    assert iphone.take() == [end(tag_of(box))]
    assert ipad.take() == []
    # Everyone sees it: the private order counts on its own, as the sensors
    # count it, and nothing ties it to the package (#46).
    assert persistent(hass) == lines(
        "**2 parcels today**",
        "",
        f"- Amazon{SEP}CTT{SEP}Delivered 10:42 {CHECK}",
        f"- Amazon{SEP}2 orders{SEP}Possibly in a package from CTT",
        "- +1 private parcel",
        "",
        f"[Open Parcels]({PATH})",
    )


async def test_orders_still_ride_along_after_one_is_merged_into_their_package(
    env: Env,
) -> None:
    """The user merges one of the day's orders into the package that may
    hold them, as answering its question does: the others still ride along
    with it, so none starts an activity or alerts, and the package isn't
    told again (#46 review)."""
    phone = env.phone("Alex iPhone", ALEX)
    box = env.parcel(S.OUT_FOR_DELIVERY, on(), carrier="correos_express")
    orders = [
        env.parcel(eta=on(), carrier=None, order_numbers=(f"40{n}-1234567-1234567",))
        for n in range(1, 4)
    ]
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in phone.take()] == [tag_of(box)]

    await env.goto(at(11))
    merge_parcels(env.host.data, box.id, (orders[0].id,), dt_util.utcnow())
    env.changed()
    await env.settle()

    assert all(
        payload["data"]["tag"] == tag_of(box) and payload["data"].get("silent")
        for payload in phone.take()
    )


async def test_an_order_moving_between_boxes_replaces_their_notifications(
    env: Env,
) -> None:
    """An order taken out of a box it was guessed to be in, and found in
    another, moves on the iPad and Android notifications too: both are
    replaced quietly, as the iPhone's activities are updated (#51 review)."""
    iphone, ipad, android = relay_phones(env)
    env.hub(**{CONF_ITEM_NAMES: True, CONF_COLLAPSE_THRESHOLD: 9})
    first = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant=None, carrier="seur")
    second = ctt_package(env)
    lamp = env.parcel(
        eta=on(), carrier=None, items=("Desk lamp",), order_numbers=("402-1-1",)
    )
    merge_parcels(env.host.data, first.id, [lamp.id], dt_util.utcnow())
    await env.start()
    await env.goto(at(8))
    for phone in (ipad, android):
        assert summary(phone.take()) == [
            (tag_of(first), f"Out for delivery{SEP}SEUR{SEP}Desk lamp"),
            (tag_of(second), "Out for delivery"),
        ]
    iphone.take()

    await env.goto(at(10))
    order = split_parcel(env.host.data, first.id, set(lamp.origins), dt_util.utcnow())
    merge_parcels(env.host.data, second.id, [order.id], dt_util.utcnow())
    env.changed()
    await env.settle()
    for phone in (ipad, android):
        pushes = phone.take()
        assert [
            (push["title"], push["data"]["tag"], push["message"]) for push in pushes
        ] == [
            ("SEUR", tag_of(first), "Out for delivery"),
            (
                "Amazon",
                tag_of(second),
                f"Out for delivery{SEP}CTT Expresso{SEP}Desk lamp",
            ),
        ]
        assert all(replaced_quietly(push["data"]) for push in pushes)
    assert all(push["data"].get("silent") for push in iphone.take())

    await env.goto(at(10, 30))
    for phone in (iphone, ipad, android):
        assert phone.take() == []


@pytest.mark.parametrize("how", ["merge", "undo"])
async def test_an_order_joining_or_leaving_a_box_by_hand_replaces_it(
    env: Env, how: str
) -> None:
    """An order merged into a box by hand, or taken out by its Undo, changes
    what the box's notification names: it's replaced quietly (#49 review)."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    env.hub(**{CONF_ITEM_NAMES: True, CONF_COLLAPSE_THRESHOLD: 9})
    box = env.parcel(S.OUT_FOR_DELIVERY, on(), carrier="ctt")
    case, socks = (
        env.parcel(eta=on(), carrier=None, name=name, order_numbers=(number,))
        for name, number in (("Phone case", "403-1-1"), ("Wool socks", "403-1-2"))
    )
    if how == "undo":
        merge_by_hand(env.host.data, box.id, [case.id], dt_util.utcnow())
    await env.start()
    await env.goto(at(8))
    for phone in (ipad, android):
        assert len(phone.take()) == 1

    await env.goto(at(11))
    if how == "merge":
        merge_by_hand(env.host.data, box.id, [case.id], dt_util.utcnow())
        expected = (
            f"Out for delivery{SEP}CTT{SEP}Phone case{SEP}may hold 1 Amazon order"
        )
    else:
        undo_hand_merge(env.host.data, box.id, dt_util.utcnow())
        expected = f"Out for delivery{SEP}CTT{SEP}may hold 1 Amazon order"
    env.changed()
    await env.settle()
    for phone in (ipad, android):
        (push,) = phone.take()
        assert (push["data"]["tag"], push["message"]) == (tag_of(box), expected)
        assert replaced_quietly(push["data"])
    assert socks.id in env.host.data.parcels


async def test_what_a_box_may_hold_doesnt_replace_its_notification(env: Env) -> None:
    """How many orders a package may hold changes its notification with its
    next news only, and so does an order that joins it unseen: only what the
    notification reads matters."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    box = env.parcel(S.OUT_FOR_DELIVERY, on(), carrier="ctt")
    env.parcel(eta=on(), carrier=None)
    later = env.parcel(eta=on(NEXT_DAY), carrier=None, order_numbers=("404-1-1",))
    tomorrow = env.parcel(eta=on(NEXT_DAY), carrier=None, order_numbers=("404-1-2",))
    await env.start()
    await env.goto(at(8))
    assert summary(ipad.take()) == [
        (tag_of(box), f"Out for delivery{SEP}CTT{SEP}may hold 1 Amazon order")
    ]

    await env.goto(at(9))
    env.change(later, eta=on())
    await env.settle()
    await env.goto(at(10))
    merge_parcels(env.host.data, box.id, [tomorrow.id], dt_util.utcnow())
    env.changed()
    await env.settle()
    assert ipad.take() == []

    await env.goto(at(11))
    env.change(box, S.DELIVERED)
    await env.settle()
    assert summary(ipad.take()) == [
        (
            tag_of(box),
            f"Delivered {CHECK} 11:00{SEP}CTT{SEP}may have held 2 Amazon orders",
        )
    ]


async def test_a_corrected_delivery_time_alerts_no_one(
    env: Env, hass: HomeAssistant
) -> None:
    """17TRACK says delivered at 13:10, an hour early; the carrier's e-mail,
    read later, says 14:10. Devices told of the delivery hear nothing more
    with a sound, and the persistent notification takes the time (#53)."""
    iphone, ipad, android = relay_phones(env)
    parcel = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant="Loja", carrier="dhl")
    await env.start()
    await env.goto(at(8))
    for phone in (iphone, ipad, android):
        phone.take()

    await env.goto(at(13, 15))
    parcel.origins["t1"] = Origin(
        id="t1", source=Source.SEVENTEENTRACK, time=at(13, 10)
    )
    parcel.events.append(
        ParcelEvent(
            time=at(13, 10),
            source=Source.SEVENTEENTRACK,
            origin="t1",
            status=S.DELIVERED,
        )
    )
    parcel.touch(dt_util.utcnow())
    env.changed()
    await env.settle()
    for phone in (iphone, ipad, android):
        assert any(
            f"Delivered {CHECK} 13:10" in push["message"] for push in phone.take()
        )

    await env.goto(at(14, 20))
    env.change(parcel, S.DELIVERED, when=at(14, 10), sent=at(14, 12), label="ctt.pt")
    await env.settle()
    assert parcel.state.delivered_at == at(14, 10)
    for phone in (iphone, ipad, android):
        assert not any(sounds(push) for push in phone.take())
    assert f"Delivered 14:10 {CHECK}" in (persistent(hass) or "")


async def test_a_twins_tail_replaces_the_first_boxs_notification(env: Env) -> None:
    """A second box of the same shop and carrier makes both say the end of
    their numbers: the first box's notification is replaced quietly (#51)."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    boxes = []
    for number in ("3230007200000101", "3230007209900202"):
        box = env.parcel(eta=on(), carrier="correos_express")
        for origin in box.origins.values():
            origin.tracking_number = number
        box.touch(dt_util.utcnow())
        boxes.append(box)
    await env.start()
    await env.goto(at(9))
    env.change(boxes[0], S.OUT_FOR_DELIVERY)
    await env.settle()
    for phone in (ipad, android):
        assert summary(phone.take()) == [
            (tag_of(boxes[0]), f"Out for delivery{SEP}Correos Express")
        ]

    await env.goto(at(10))
    env.change(boxes[1], S.OUT_FOR_DELIVERY)
    await env.settle()
    for phone in (ipad, android):
        pushes = phone.take()
        assert summary(pushes) == [
            (tag_of(boxes[0]), f"Out for delivery{SEP}Correos Express …00101"),
            (tag_of(boxes[1]), f"Out for delivery{SEP}Correos Express …00202"),
        ]
        assert [replaced_quietly(push["data"]) for push in pushes] == [True, False]

    # Alone again, the first box's notification stays as it is.
    await env.goto(at(11))
    env.change(boxes[1], S.DELIVERED)
    await env.settle()
    for phone in (ipad, android):
        assert [tag for tag, _ in summary(phone.take())] == [tag_of(boxes[1])]


async def test_one_package_may_hold_the_days_orders(env: Env) -> None:
    """The day's orders ride in the package that comes: 0 of 1, may hold 8.

    The package still counts once; its text says what it may hold.
    """
    phone = env.phone("Alex iPhone", ALEX)
    for _ in range(8):
        env.parcel(eta=on(), carrier=None)
    notifier = await env.start()
    await env.goto(at(8))
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            "0 of 8 delivered",
            "0/8",
            0,
            BOX,
            0.5,
            progress_max=8,
        )
    ]

    # A package of no known shop goes out for delivery: it may hold them all.
    await env.goto(at(11, 15))
    box = env.parcel(S.OUT_FOR_DELIVERY, on(), merchant=None, carrier="paack")
    env.changed()
    await env.settle()
    holds = "may hold 8 Amazon orders"
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 1 delivered{SEP}Paack out for delivery{SEP}{holds}",
            "0/1",
            0,
            OUT,
            0.9,
            progress_max=1,
        )
    ]
    today = notifier.diagnostics()["today"]
    assert (today["parcels"], today["orders_in_a_box"]) == (9, 8)

    await env.goto(at(14, 20))
    env.change(box, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 1 delivered {CHECK}{SEP}may have held 8 Amazon orders",
            "1/1",
            1,
            DONE,
            0.2,
            progress_max=1,
        )
    ]
    await env.goto(at(14, 55))
    assert phone.take() == [end(COMBINED)]


async def test_orders_several_packages_may_hold_count_once(env: Env) -> None:
    """Each package names the orders it may hold; the day counts each once."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 2})
    paack = env.parcel(eta=on(), merchant=None, carrier="paack")
    seur = env.parcel(eta=on(), merchant=None, carrier="seur")
    for _ in range(2):
        env.parcel(eta=on(), carrier=None)
    gls = env.parcel(eta=on(NEXT_DAY), merchant="Zalando", carrier="gls")
    await env.start()
    await env.goto(at(8))
    holds = "may hold 2 Amazon orders"
    assert phone.take() == [
        activity(
            tag_of(paack),
            "Paack",
            f"Expected today{SEP}{holds}",
            "Today",
            2,
            TRUCK,
            0.5,
        ),
        activity(
            tag_of(seur), "SEUR", f"Expected today{SEP}{holds}", "Today", 2, TRUCK, 0.5
        ),
    ]

    # The mention comes last, after what's next.
    await env.goto(at(9))
    env.change(gls, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    assert phone.take() == [
        end(tag_of(paack)),
        end(tag_of(seur)),
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 3 delivered{SEP}Zalando via GLS out for delivery{SEP}{holds}",
            "0/3",
            0,
            OUT,
            0.9,
            progress_max=3,
        ),
    ]


async def test_private_order_counts_only_for_its_owner(env: Env) -> None:
    """Another person's device neither counts a private order nor names its shop."""
    alex = env.phone("Alex iPhone", ALEX)
    sam = env.phone("Sam iPhone", SAM)
    box = env.parcel(eta=on(), merchant=None, carrier="paack")
    env.parcel(eta=on(), carrier=None)
    env.parcel(eta=on(), merchant="Zalando", carrier=None, owners=(ALEX,), private=True)
    await env.start()
    await env.goto(at(8))
    assert alex.take() == [
        activity(
            tag_of(box),
            "Paack",
            f"Expected today{SEP}may hold 2 orders",
            "Today",
            2,
            TRUCK,
            0.5,
        )
    ]
    assert sam.take() == [
        activity(
            tag_of(box),
            "Paack",
            f"Expected today{SEP}may hold 1 Amazon order",
            "Today",
            2,
            TRUCK,
            0.5,
        )
    ]


async def test_pin_leads_what_a_package_may_hold(env: Env) -> None:
    """With a PIN, what a package may hold still comes last, never critical.

    iPads and Android phones show it too, without the PIN.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    box = env.parcel(S.OUT_FOR_DELIVERY, eta=window(13, 14), pickup_code="4826")
    for _ in range(2):
        env.parcel(eta=on(), carrier=None)
    tag = tag_of(box)
    await env.start()
    await env.goto(at(8))
    holds = "may hold 2 Amazon orders"
    plain = f"Out for delivery 13:00{DASH}14:00{SEP}DPD{SEP}{holds}"
    short = f"13{DASH}14h"
    assert iphone.take() == [activity(tag, "Amazon", plain, short, 3, OUT, 0.9)]
    env.token(iphone, tag)
    await env.goto(at(8) + timedelta(seconds=5))
    shown = f"Out for delivery\nPIN 4826{SEP}13:00{DASH}14:00{SEP}DPD{SEP}{holds}"
    assert iphone.take() == [
        pinned(activity(tag, "Amazon", shown, short, 3, OUT, 0.9, silent=True), iphone)
    ]
    assert ipad.take() == [
        {
            "title": "Amazon",
            "message": plain,
            "data": {"tag": tag, "url": link_of(box), "push": URGENT},
        }
    ]
    assert android.take() == [
        {
            "title": "Amazon",
            "message": plain,
            "data": {
                "tag": tag,
                "clickAction": link_of(box),
                "notification_icon": OUT,
                "color": ORANGE,
                **URGENT_ANDROID,
            },
        }
    ]


async def test_combined_pin_leads_what_packages_may_hold(env: Env) -> None:
    """The combined activity puts what packages may hold last, also with a PIN."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1, CONF_PIN_ON_LOCK_SCREEN: True})
    env.parcel(
        S.OUT_FOR_DELIVERY,
        eta=window(13, 15),
        merchant="Zalando",
        carrier="ctt",
        pickup_code="4826",
    )
    pickup = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    env.parcel(eta=on())
    for _ in range(2):
        env.parcel(eta=on(), carrier=None)
    await env.start()
    await env.goto(at(8))
    next_up = f"next: Zalando via CTT 13{DASH}15h"
    holds = "may hold 2 Amazon orders"
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 3 delivered{SEP}{next_up}{SEP}{holds}",
            "0/3",
            0,
            OUT,
            0.9,
            progress_max=3,
        )
    ]
    env.token(phone, COMBINED)
    await env.goto(at(8) + timedelta(seconds=5))
    assert phone.take() == [
        pinned(
            activity(
                COMBINED,
                "Parcels today",
                f"0 of 3 delivered\nPIN 4826{SEP}{next_up}{SEP}{holds}",
                "0/3",
                0,
                OUT,
                0.9,
                progress_max=3,
                silent=True,
            ),
            phone,
        )
    ]

    await env.goto(at(10))
    env.change(
        pickup,
        S.READY_FOR_PICKUP,
        sent=at(10),
        pickup_point="Locker 12",
        pickup_code="59031",
    )
    await env.settle()
    assert summary(phone.take()) == [
        (COMBINED, f"0 of 3 delivered{SEP}1 ready for pickup{SEP}{next_up}{SEP}{holds}")
    ]
    await env.goto(at(10, 1))
    assert phone.take() == [
        pinned(
            activity(
                COMBINED,
                "Parcels today",
                f"0 of 3 delivered\nPIN 4826{SEP}{next_up}{SEP}1 ready for pickup"
                f"{SEP}{holds}",
                "0/3",
                0,
                OUT,
                0.9,
                progress_max=3,
                silent=True,
            ),
            phone,
        )
    ]


async def test_what_a_package_may_hold_changes_quietly(env: Env) -> None:
    """A change in how many orders a package may hold alone is a quiet update.

    An order whose date becomes today rides along without an activity of its
    own, and the mention goes once no order rides along.
    """
    phone = env.phone("Alex iPhone", ALEX)
    box = env.parcel(eta=on(), carrier="ctt")
    first = env.parcel(eta=on(), carrier=None)
    second = env.parcel(eta=on(NEXT_DAY), carrier=None)
    tag = tag_of(box)
    notifier = await env.start()
    await env.goto(at(8))
    one = f"Expected today{SEP}CTT{SEP}may hold 1 Amazon order"
    assert phone.take() == [activity(tag, "Amazon", one, "Today", 2, TRUCK, 0.5)]

    await env.goto(at(9))
    env.change(second, eta=on())
    await env.settle()
    two = f"Expected today{SEP}CTT{SEP}may hold 2 Amazon orders"
    assert phone.take() == [
        activity(tag, "Amazon", two, "Today", 2, TRUCK, 0.5, silent=True)
    ]

    await env.goto(at(10))
    env.change(first, eta=on(NEXT_DAY))
    await env.settle()
    assert phone.take() == [
        activity(tag, "Amazon", one, "Today", 2, TRUCK, 0.5, silent=True)
    ]

    await env.goto(at(11))
    env.change(second, eta=on(NEXT_DAY))
    await env.settle()
    assert phone.take() == [
        activity(
            tag,
            "Amazon",
            f"Expected today{SEP}CTT",
            "Today",
            2,
            TRUCK,
            0.5,
            silent=True,
        )
    ]
    assert notifier.diagnostics()["today"]["activity_starts"] == 1


@pytest.mark.parametrize(
    ("status", "icon", "colour"),
    [
        (S.ORDERED, CART, BLUE),
        (S.SHIPPED, TRUCK, BLUE),
        (S.IN_TRANSIT, TRUCK, BLUE),
        (S.OUT_FOR_DELIVERY, OUT, ORANGE),
        (S.READY_FOR_PICKUP, SHOP, PURPLE),
        (S.ATTEMPTED, ALERT, RED),
        (S.EXCEPTION, ALERT, RED),
    ],
)
async def test_colour_follows_the_status(
    env: Env, status: ParcelStatus, icon: str, colour: str
) -> None:
    """The icon and the progress bar take the status colour; the card stays dark."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(status, eta=on())
    await env.start()
    await env.goto(at(8))
    looks = (
        "notification_icon",
        "notification_icon_color",
        "progress_bar_color",
        "background_color",
        "text_color",
    )
    [started] = iphone.take()
    assert [started["data"].get(key) for key in looks] == [
        icon,
        colour,
        colour,
        None,
        None,
    ]
    key = status in {S.OUT_FOR_DELIVERY, S.READY_FOR_PICKUP, S.ATTEMPTED, S.EXCEPTION}
    out = status is S.OUT_FOR_DELIVERY
    assert [payload["data"] for payload in android.take()] == (
        [
            {
                "tag": tag_of(parcel),
                "clickAction": link_of(parcel),
                "notification_icon": icon,
                "color": colour,
                **(URGENT_ANDROID if out else {}),
            }
        ]
        if key
        else []
    )
    # An iPad notification has no colour.
    assert [payload["data"] for payload in ipad.take()] == (
        [
            {
                "tag": tag_of(parcel),
                "url": link_of(parcel),
                **({"push": URGENT} if out else {}),
            }
        ]
        if key
        else []
    )

    await env.goto(at(10))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    [delivered] = iphone.take()
    assert [delivered["data"].get(key) for key in looks] == [
        DONE,
        GREEN,
        GREEN,
        None,
        None,
    ]
    assert [payload["data"] for payload in android.take()] == [
        {
            "tag": tag_of(parcel),
            "clickAction": link_of(parcel),
            "notification_icon": DONE,
            "color": GREEN,
        }
    ]
    assert [payload["data"] for payload in ipad.take()] == [
        {"tag": tag_of(parcel), "url": link_of(parcel)}
    ]


async def test_combined_takes_the_most_urgent_colour(env: Env) -> None:
    """Out for delivery leads, then a problem, then a pickup; all done is green."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    moving = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    ready = env.parcel(S.READY_FOR_PICKUP, merchant="Decathlon", carrier="gls")
    missed = env.parcel(S.ATTEMPTED, eta=on(), merchant="IKEA", carrier="correos")
    await env.start()
    await env.goto(at(8))
    counts = f"0 of 3 delivered{SEP}1 ready for pickup{SEP}1 problem"
    assert phone.take() == [
        activity(
            COMBINED, "Parcels today", counts, "0/3", 0, ALERT, 0.7, progress_max=3
        )
    ]

    await env.goto(at(9))
    env.change(moving, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"{counts}{SEP}Zalando via CTT out for delivery",
            "0/3",
            0,
            OUT,
            0.9,
            progress_max=3,
        )
    ]

    await env.goto(at(10))
    for parcel in (moving, ready, missed):
        env.change(parcel, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"3 of 3 delivered {CHECK}",
            "3/3",
            3,
            DONE,
            0.2,
            progress_max=3,
        )
    ]


async def test_tapping_opens_the_parcel(env: Env, hass: HomeAssistant) -> None:
    """A tap opens the parcel's details; the combined activity opens the week."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    path = "/parcels-test/week?kiosk"
    env.hub(**{CONF_DASHBOARD_PATH: path, CONF_COLLAPSE_THRESHOLD: 1})
    first = env.parcel(S.OUT_FOR_DELIVERY, eta=on())
    second = env.parcel(eta=on(NEXT_DAY), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    link = f"{path}&parcel={first.id}"
    assert [payload["data"]["url"] for payload in iphone.take()] == [link]
    assert [payload["data"] for payload in ipad.take()] == [
        {"tag": tag_of(first), "url": link, "push": URGENT}
    ]
    assert [payload["data"] for payload in android.take()] == [
        {
            "tag": tag_of(first),
            "clickAction": link,
            "notification_icon": OUT,
            "color": ORANGE,
            **URGENT_ANDROID,
        }
    ]
    assert (persistent(hass) or "").endswith(f"[Open Parcels]({path})")

    await env.goto(at(9))
    env.change(second, S.OUT_FOR_DELIVERY, eta=on())
    await env.settle()
    assert [
        (payload["data"]["tag"], payload["data"].get("url"))
        for payload in iphone.take()
    ] == [(tag_of(first), None), (COMBINED, path)]
    assert [payload["data"]["clickAction"] for payload in android.take()] == [
        f"{path}&parcel={second.id}"
    ]
    assert (persistent(hass) or "").endswith(f"[Open Parcels]({path})")


@pytest.mark.parametrize(
    ("eta", "countdown", "ends", "shown", "short"),
    [
        (window(9, 12), at(11), at(12), f"09:00{DASH}12:00", f"9{DASH}12h"),
        (
            Eta(start=DAY, end=DAY, window_start=time(13), window_end=time(13, 45)),
            at(13),
            at(13, 45),
            f"13:00{DASH}13:45",
            f"13{DASH}13:45",
        ),
    ],
)
async def test_countdown_in_the_last_hour(
    env: Env, eta: Eta, countdown: datetime, ends: datetime, shown: str, short: str
) -> None:
    """The timer runs in the last hour of the window; until then the text shows."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(S.OUT_FOR_DELIVERY, eta=eta)
    notifier = await env.start()
    await env.goto(at(8))
    message = f"Out for delivery {shown}{SEP}DPD"
    assert phone.take() == [
        activity(tag_of(parcel), "Amazon", message, short, 3, OUT, 0.9)
    ]

    await env.goto(countdown - timedelta(minutes=1))
    assert phone.take() == []

    # One quiet update starts the timer.
    await env.goto(countdown)
    assert phone.take() == [
        activity(
            tag_of(parcel),
            "Amazon",
            message,
            short,
            3,
            OUT,
            1.0,
            when=ends,
            silent=True,
        )
    ]

    await env.goto(ends)
    assert phone.take() == [
        activity(tag_of(parcel), "Amazon", message, short, 3, OUT, 0.9, silent=True)
    ]
    assert notifier.diagnostics()["today"]["activity_starts"] == 1


@pytest.mark.parametrize("problem", [S.ATTEMPTED, S.EXCEPTION])
@pytest.mark.parametrize("combined", [True, False])
async def test_problem_stops_the_combined_countdown(
    env: Env, problem: ParcelStatus, combined: bool
) -> None:
    """While a parcel has a problem, the combined activity says so, not a timer.

    Its text keeps the window, and the timer runs again once no parcel has a
    problem. A parcel's own activity keeps its timer.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1 if combined else 9})
    moving = env.parcel(
        S.OUT_FOR_DELIVERY, eta=window(13, 15), merchant="Zalando", carrier="ctt"
    )
    other = env.parcel(eta=on(), merchant="IKEA", carrier="correos")
    await env.start()
    await env.goto(at(8))
    phone.take()
    await env.goto(at(14))
    timers = {
        payload["data"]["tag"]: payload["data"].get("when") for payload in phone.take()
    }
    assert timers == {COMBINED if combined else tag_of(moving): int(at(15).timestamp())}

    await env.goto(at(14, 10))
    env.change(other, problem)
    await env.settle()
    sent = phone.take()

    if not combined:
        assert [payload["data"]["tag"] for payload in sent] == [tag_of(other)]
        return
    next_up = f"next: Zalando via CTT 13{DASH}15h"
    assert sent == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 2 delivered{SEP}1 problem{SEP}{next_up}",
            "0/2",
            0,
            OUT,
            1.0,
            progress_max=2,
        )
    ]

    await env.goto(at(14, 20))
    env.change(other, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 2 delivered{SEP}{next_up}",
            "1/2",
            1,
            OUT,
            1.0,
            progress_max=2,
            when=at(15),
        )
    ]


@pytest.mark.parametrize(
    ("merchant", "carrier", "label"),
    [
        ("Amazon", "paack", "Amazon via Paack"),
        (None, "paack", "Paack"),
        ("Loja Exemplo", None, "Loja Exemplo"),
        ("DPD", "dpd", "DPD"),
        (
            "A very long shop name that goes on",
            "gls",
            f"A very long shop na{ELLIPSIS} via GLS",
        ),
    ],
)
async def test_combined_next_names_shop_and_carrier(
    env: Env, merchant: str | None, carrier: str | None, label: str
) -> None:
    """The next delivery of the combined activity names its shop and carrier."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    env.parcel(eta=window(13, 15), merchant=merchant, carrier=carrier)
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert [payload["message"] for payload in phone.take()] == [
        f"0 of 2 delivered{SEP}next: {label} 13{DASH}15h"
    ]


async def test_test_live_activity(env: Env, hass: HomeAssistant) -> None:
    """The demo activity goes to one iPhone and ends a minute later."""
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    offline = env.phone("Sam iPhone", SAM, service=False)
    entry = env.hub()
    notifier = await env.start()
    await notifier.async_test_live_activity()
    assert iphone.take() == [
        activity(
            "parcels-test",
            "Parcels",
            f"Test{SEP}Out for delivery 13:00{DASH}14:00",
            "Test",
            3,
            OUT,
            0.5,
            when=at(7, 1),
        )
    ]
    await env.goto(at(7, 1))
    assert iphone.take() == [end("parcels-test")]

    with pytest.raises(ServiceValidationError) as err:
        await notifier.async_test_live_activity(ipad.device_id)
    assert err.value.translation_key == "test_not_iphone"
    with pytest.raises(HomeAssistantError) as err:
        await notifier.async_test_live_activity(offline.device_id)
    assert not isinstance(err.value, ServiceValidationError)
    assert err.value.translation_key == "test_app_unregistered"
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_NOTIFY_PERSONS: [JO]}
    )
    with pytest.raises(ServiceValidationError) as err:
        await notifier.async_test_live_activity()
    assert err.value.translation_key == "test_no_iphone"
    hass.config_entries.async_update_entry(
        entry,
        options={
            **entry.options,
            CONF_TEST_MODE: True,
            CONF_TEST_DEVICE: ipad.device_id,
        },
    )
    with pytest.raises(ServiceValidationError) as err:
        await notifier.async_test_live_activity()
    assert err.value.translation_key == "test_mode_not_iphone"
    assert iphone.calls == ipad.calls == []


async def test_diagnostics(env: Env) -> None:
    """Diagnostics hold counts only: no names and no IDs."""
    iphone = env.phone("Alex iPhone", ALEX)
    android = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on())
    notifier = await env.start()
    await env.goto(at(8))
    diagnostics = notifier.diagnostics()
    assert diagnostics["recipients"] == {"iphone": 1, "android": 1}
    assert diagnostics["pin_on_lock_screen"] is False
    assert diagnostics["today"] == {
        "parcels": 1,
        "morning_done": True,
        "combined_devices": 0,
        "activities": 1,
        "activity_starts": 1,
        "running": 1,
        "showing_pin": 0,
        "dismissed": 0,
        "waiting_for_token": 0,
        "notifications_sent": 0,
        "orders_in_a_box": 0,
        "return_pickups": 0,
    }
    dumped = json.dumps(diagnostics).casefold()
    for secret in (iphone.device_id, android.device_id, parcel.id, "Amazon", "Alex"):
        assert secret.casefold() not in dumped


@pytest.mark.parametrize("dismissed", [False, True])
async def test_pin_option_changes_running_activities_quietly(
    env: Env, hass: HomeAssistant, dismissed: bool
) -> None:
    """Turning the PIN option on or off updates running activities quietly.

    Hubs set up before the option show no PIN. Taking a PIN away doesn't
    start again an activity the user dismissed.
    """
    phone = env.phone("Alex iPhone", ALEX)
    entry = env.hub()
    parcel = env.parcel(S.OUT_FOR_DELIVERY, eta=window(13, 14), pickup_code="4826")
    tag = tag_of(parcel)
    notifier = await env.start()
    await env.goto(at(8))
    plain = f"Out for delivery 13:00{DASH}14:00{SEP}DPD"
    short = f"13{DASH}14h"
    assert phone.take() == [activity(tag, "Amazon", plain, short, 3, OUT, 0.9)]
    env.token(phone, tag)
    await env.goto(at(8, 10))
    assert phone.take() == []

    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_PIN_ON_LOCK_SCREEN: True}
    )
    env.changed()
    await env.settle()
    shown = f"Out for delivery\nPIN 4826{SEP}13:00{DASH}14:00{SEP}DPD"
    assert phone.take() == [
        pinned(activity(tag, "Amazon", shown, short, 3, OUT, 0.9, silent=True), phone)
    ]

    if dismissed:
        env.untoken(phone, tag)
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_PIN_ON_LOCK_SCREEN: False}
    )
    env.changed()
    await env.settle()
    assert phone.take() == (
        []
        if dismissed
        else [activity(tag, "Amazon", plain, short, 3, OUT, 0.9, silent=True)]
    )
    await env.goto(at(9))
    assert phone.take() == []
    assert notifier.diagnostics()["today"]["activity_starts"] == 1


async def test_pin_while_out_for_delivery(env: Env, hass: HomeAssistant) -> None:
    """With the option on, the iPhone's activity shows the delivery PIN.

    It comes quietly once the activity can be updated, never in an alert. No
    timer hides it, and it goes with the delivery. iPads, Android phones and
    the persistent notification never show it.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    parcel = env.parcel(S.OUT_FOR_DELIVERY, eta=window(13, 14), pickup_code="4826")
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    plain = f"Out for delivery 13:00{DASH}14:00{SEP}DPD"
    short = f"13{DASH}14h"
    assert iphone.take() == [activity(tag, "Amazon", plain, short, 3, OUT, 0.9)]
    env.token(iphone, tag)
    await env.goto(at(8) + timedelta(seconds=5))
    shown = f"Out for delivery\nPIN 4826{SEP}13:00{DASH}14:00{SEP}DPD"
    assert iphone.take() == [
        pinned(activity(tag, "Amazon", shown, short, 3, OUT, 0.9, silent=True), iphone)
    ]

    # The last hour's timer would replace the text, PIN included.
    await env.goto(at(13))
    assert iphone.take() == [
        pinned(activity(tag, "Amazon", shown, short, 3, OUT, 1.0, silent=True), iphone)
    ]

    await env.goto(at(13, 40))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    delivered = f"Delivered {CHECK} 13:40{SEP}DPD"
    assert iphone.take() == [
        activity(tag, "Amazon", delivered, f"{CHECK} 13:40", 4, DONE, 0.2)
    ]
    await env.goto(at(14, 15))
    assert iphone.take() == [end(tag)]
    assert (
        summary(ipad.take())
        == summary(android.take())
        == [(tag, plain), (tag, delivered)]
    )
    assert "Amazon" in str(persistent(hass))
    assert "4826" not in str(persistent(hass))


async def test_pickup_code_follows_the_alert(env: Env) -> None:
    """A pickup code comes in a quiet update after the alert of the new status.

    A private parcel's code shows only on its owner's iPhone.
    """
    alex = env.phone("Alex iPhone", ALEX)
    sam = env.phone("Sam iPhone", SAM)
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    parcel = env.parcel(
        eta=on(), merchant="Decathlon", carrier="ctt", owners=(ALEX,), private=True
    )
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert alex.take() == [
        activity(tag, "Decathlon", f"Expected today{SEP}CTT", "Today", 2, TRUCK, 0.5)
    ]
    env.token(alex, tag)

    await env.goto(at(10, 15))
    env.change(
        parcel,
        S.READY_FOR_PICKUP,
        sent=at(10, 15),
        pickup_point="Locker 12, Rua Inventada 7",
        pickup_code="59031",
        collect_by=date(2026, 6, 24),
    )
    await env.settle()
    ready = f"Ready at Locker 12{SEP}collect by Wed 24{SEP}CTT"
    assert alex.take() == [activity(tag, "Decathlon", ready, "Pickup", 3, SHOP, 0.7)]

    await env.goto(at(10, 16))
    shown = f"Ready for pickup\nPIN 59031{SEP}Locker 12{SEP}collect by Wed 24{SEP}CTT"
    assert alex.take() == [
        pinned(
            activity(tag, "Decathlon", shown, "Pickup", 3, SHOP, 0.7, silent=True),
            alex,
        )
    ]
    assert sam.calls == []


async def test_pickup_code_stays_at_the_pickup_point(
    env: Env, hass: HomeAssistant
) -> None:
    """Taken from its locker back to delivery, a parcel shows no locker code.

    The locker's code would read as the PIN of the new delivery.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    parcel = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 1
    assert ipad.take() == []
    env.token(iphone, tag)

    await env.goto(at(10, 15))
    env.change(
        parcel,
        S.READY_FOR_PICKUP,
        sent=at(10, 15),
        pickup_point="Locker 12, Rua Inventada 7",
        pickup_code="731905",
        collect_by=date(2026, 6, 24),
    )
    await env.settle()
    await env.goto(at(10, 16))
    assert [payload["message"] for payload in iphone.take()] == [
        f"Ready at Locker 12{SEP}collect by Wed 24{SEP}CTT",
        f"Ready for pickup\nPIN 731905{SEP}Locker 12{SEP}collect by Wed 24{SEP}CTT",
    ]
    assert len(ipad.take()) == 1

    await env.goto(at(11))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(11), eta=window(16, 19), label="ctt.pt"
    )
    await env.settle()
    out = f"Out for delivery 16:00{DASH}19:00{SEP}CTT"
    short = f"16{DASH}19h"
    assert iphone.take() == [activity(tag, "Decathlon", out, short, 3, OUT, 0.9)]
    assert summary(ipad.take()) == [(tag, out)]
    await env.goto(at(11, 5))
    assert iphone.take() == []
    shown = str(persistent(hass))
    assert f"- Decathlon{SEP}CTT{SEP}Out for delivery 16:00{DASH}19:00" in shown
    assert "Locker 12" not in shown
    assert "731905" not in shown


@pytest.mark.parametrize("status", [S.OUT_FOR_DELIVERY, S.READY_FOR_PICKUP])
async def test_a_parcel_taken_back_replaces_its_notification(
    env: Env, status: ParcelStatus
) -> None:
    """Taken back to transit, a parcel's notification says when it's expected.

    iPads and Android phones were told it was out for delivery, or ready for
    pickup; the carrier's newer news replaces that, with an alert as the
    iPhone's activity gives, and only once. Its next key news comes again.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=window(14, 18), merchant="Decathlon", carrier="ctt")
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 1
    env.token(iphone, tag)

    await env.goto(at(9))
    if status is S.OUT_FOR_DELIVERY:
        env.change(parcel, status, sent=at(9), eta=window(14, 18), label="ctt.pt")
        told = f"Out for delivery 14:00{DASH}18:00{SEP}CTT"
    else:
        env.change(
            parcel, status, sent=at(9), pickup_point="Locker 12, Rua Inventada 7"
        )
        told = f"Ready at Locker 12{SEP}CTT"
    await env.settle()
    assert summary(ipad.take()) == summary(android.take()) == [(tag, told)]
    assert len(iphone.take()) == 1

    await env.goto(at(11))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, S.IN_TRANSIT, sent=at(11), eta=tomorrow, label="ctt.pt")
    await env.settle()
    back = f"Expected tomorrow{SEP}CTT"
    assert summary(iphone.take()) == [(tag, back)]
    assert ipad.take() == [
        {
            "title": "Decathlon",
            "message": back,
            "data": {"tag": tag, "url": link_of(parcel)},
        }
    ]
    assert android.take() == [
        {
            "title": "Decathlon",
            "message": back,
            "data": {
                "tag": tag,
                "clickAction": link_of(parcel),
                "notification_icon": TRUCK,
                "color": BLUE,
            },
        }
    ]
    env.changed()
    await env.goto(at(11, 10))
    assert ipad.take() == android.take() == []

    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(11, 10), eta=window(15, 19), label="ctt.pt"
    )
    await env.settle()
    again = [(tag, f"Out for delivery 15:00{DASH}19:00{SEP}CTT")]
    assert summary(ipad.take()) == summary(android.take()) == again


async def test_a_step_back_reversed_soon_after_is_quiet(env: Env) -> None:
    """A parcel flipping between two statuses alerts only for the first change.

    News that brings back, within 15 minutes, the status the parcel had just
    left updates the activity silently, and replaces the notifications of
    iPads and Android phones quietly. Later news alerts again.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=window(14, 18), merchant="Decathlon", carrier="ctt")
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert len(iphone.take()) == 1

    await env.goto(at(9))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(9), eta=window(14, 18), label="ctt.pt"
    )
    await env.settle()
    out = f"Out for delivery 14:00{DASH}18:00{SEP}CTT"
    assert summary(ipad.take()) == summary(android.take()) == [(tag, out)]
    (update,) = iphone.take()
    assert "silent" not in update["data"]

    await env.goto(at(11))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, S.IN_TRANSIT, sent=at(11), eta=tomorrow, label="ctt.pt")
    await env.settle()
    back = f"Expected tomorrow{SEP}CTT"
    (update,) = iphone.take()
    assert summary([update]) == [(tag, back)]
    assert "silent" not in update["data"]
    assert ipad.take() == [
        {
            "title": "Decathlon",
            "message": back,
            "data": {"tag": tag, "url": link_of(parcel)},
        }
    ]
    assert android.take() == [
        {
            "title": "Decathlon",
            "message": back,
            "data": {
                "tag": tag,
                "clickAction": link_of(parcel),
                "notification_icon": TRUCK,
                "color": BLUE,
            },
        }
    ]

    await env.goto(at(11, 1))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(11, 1), eta=window(15, 19), label="ctt.pt"
    )
    await env.settle()
    out = f"Out for delivery 15:00{DASH}19:00{SEP}CTT"
    (update,) = iphone.take()
    assert summary([update]) == [(tag, out)]
    assert update["data"]["silent"] is True
    (notification,) = ipad.take()
    assert notification["message"] == out
    assert notification["data"]["push"] == {"interruption-level": "passive"}
    (notification,) = android.take()
    assert notification["message"] == out
    assert notification["data"]["alert_once"] is True

    await env.goto(at(11, 2))
    env.change(parcel, S.IN_TRANSIT, sent=at(11, 2), eta=tomorrow, label="ctt.pt")
    await env.settle()
    (update,) = iphone.take()
    assert summary([update]) == [(tag, back)]
    assert update["data"]["silent"] is True
    assert ipad.take() == [
        {
            "title": "Decathlon",
            "message": back,
            "data": {
                "tag": tag,
                "url": link_of(parcel),
                "push": {"interruption-level": "passive"},
            },
        }
    ]
    assert android.take() == [
        {
            "title": "Decathlon",
            "message": back,
            "data": {
                "tag": tag,
                "clickAction": link_of(parcel),
                "notification_icon": TRUCK,
                "color": BLUE,
                "alert_once": True,
            },
        }
    ]

    await env.goto(at(11, 20))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(11, 20), eta=window(16, 19), label="ctt.pt"
    )
    await env.settle()
    out = f"Out for delivery 16:00{DASH}19:00{SEP}CTT"
    (update,) = iphone.take()
    assert summary([update]) == [(tag, out)]
    assert "silent" not in update["data"]
    assert ipad.take() == [
        {
            "title": "Decathlon",
            "message": out,
            "data": {"tag": tag, "url": link_of(parcel), "push": URGENT},
        }
    ]
    (notification,) = android.take()
    assert notification["message"] == out
    assert "alert_once" not in notification["data"]


async def test_a_step_back_reversed_soon_after_is_quiet_when_shared(
    env: Env,
) -> None:
    """A shared activity changes silently for a parcel flipping back.

    It alerts when another parcel has news at the same time.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    parcel = env.parcel(eta=window(14, 18), merchant="Decathlon", carrier="ctt")
    other = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in phone.take()] == [COMBINED]

    await env.goto(at(9))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(9), eta=window(14, 18), label="ctt.pt"
    )
    await env.settle()
    (update,) = phone.take()
    assert "silent" not in update["data"]

    await env.goto(at(11))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, S.IN_TRANSIT, sent=at(11), eta=tomorrow, label="ctt.pt")
    await env.settle()
    (update,) = phone.take()
    assert "silent" not in update["data"]
    assert update["message"].startswith("0 of 1 delivered")

    await env.goto(at(11, 1))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(11, 1), eta=window(15, 19), label="ctt.pt"
    )
    await env.settle()
    (update,) = phone.take()
    assert update["message"].startswith("0 of 2 delivered")
    assert update["data"]["silent"] is True

    await env.goto(at(11, 5))
    env.change(parcel, S.IN_TRANSIT, sent=at(11, 5), eta=tomorrow, label="ctt.pt")
    env.change(
        other, S.OUT_FOR_DELIVERY, sent=at(11, 5), eta=window(12, 14), label="ctt.pt"
    )
    await env.settle()
    (update,) = phone.take()
    assert update["message"].startswith("0 of 1 delivered")
    assert "silent" not in update["data"]


@pytest.mark.parametrize("kind", ["ipad", "android"])
async def test_a_devices_first_news_of_a_parcel_alerts_though_it_flips_back(
    env: Env, hass: HomeAssistant, kind: str
) -> None:
    """A device's first notification about a parcel alerts, even mid-flip.

    The flip is quiet for the devices told of the change it takes back. One
    that becomes a recipient later wasn't, so its first news alerts; the
    next flip comes quietly to it too.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    other = env.phone("Sam Tablet", SAM, kind)
    entry = env.hub(**{CONF_NOTIFY_PERSONS: [ALEX]})
    parcel = env.parcel(eta=window(14, 18), merchant="Decathlon", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    await env.goto(at(9))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(9), eta=window(14, 18), label="ctt.pt"
    )
    await env.settle()
    assert len(ipad.take()) == 1
    await env.goto(at(11))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, S.IN_TRANSIT, sent=at(11), eta=tomorrow, label="ctt.pt")
    await env.settle()
    assert len(ipad.take()) == 1
    await env.goto(at(11, 1))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(11, 1), eta=window(15, 19), label="ctt.pt"
    )
    await env.settle()
    (notification,) = ipad.take()
    assert notification["data"]["push"] == {"interruption-level": "passive"}
    assert other.take() == []

    await env.goto(at(11, 5))
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_NOTIFY_PERSONS: [ALEX, SAM]}
    )
    env.changed()
    await env.settle()
    assert ipad.take() == []
    (notification,) = other.take()
    assert notification["message"] == f"Out for delivery 15:00{DASH}19:00{SEP}CTT"
    assert not quiet_keys(notification["data"])

    await env.goto(at(11, 10))
    env.change(parcel, S.IN_TRANSIT, sent=at(11, 10), eta=tomorrow, label="ctt.pt")
    await env.settle()
    back = f"Expected tomorrow{SEP}CTT"
    (notification,) = ipad.take()
    assert notification["message"] == back
    assert notification["data"]["push"] == {"interruption-level": "passive"}
    (notification,) = other.take()
    assert notification["message"] == back
    if kind == "ipad":
        assert notification["data"]["push"] == {"interruption-level": "passive"}
    else:
        assert notification["data"]["alert_once"] is True


async def test_news_read_during_a_slow_evaluation_reaches_every_device(
    env: Env, hass: HomeAssistant
) -> None:
    """News read while an evaluation still sends gets a round of its own.

    Sending one parcel's news can take longer than the debouncer's cooldown.
    A parcel that flips back meanwhile is quiet on every device, and no
    device waits for a later evaluation to hear of it.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    android = env.phone("Sam Pixel", SAM, "android")
    phones = {"iphone": iphone, "ipad": ipad, "android": android}
    parcel = env.parcel(eta=window(14, 18), merchant="Decathlon", carrier="ctt")
    other = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    await env.goto(at(9))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(9), eta=window(14, 18), label="ctt.pt"
    )
    await env.settle()
    await env.goto(at(11))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, S.IN_TRANSIT, sent=at(11), eta=tomorrow, label="ctt.pt")
    await env.settle()
    for phone in phones.values():
        phone.take()

    await env.goto(at(11, 2))
    env.gate = gate = Gate()
    env.change(other, S.DELIVERED, sent=at(11, 2), label="ctt.pt")
    env.freezer.tick(timedelta(seconds=DEBOUNCE_COOLDOWN + 1))
    async_fire_time_changed(hass)
    await gate.wait_entered()
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(11, 2), eta=window(15, 19), label="ctt.pt"
    )
    env.freezer.tick(timedelta(seconds=DEBOUNCE_COOLDOWN + 1))
    async_fire_time_changed(hass)
    gate.release.set()
    await hass.async_block_till_done()
    out = f"Out for delivery 15:00{DASH}19:00{SEP}CTT"
    delivered = f"Delivered {CHECK} 11:02{SEP}CTT"
    quiet = {
        "iphone": ("silent", True),
        "ipad": ("push", {"interruption-level": "passive"}),
        "android": ("alert_once", True),
    }
    for name, phone in phones.items():
        payloads = phone.take()
        tags = sorted(payload["data"]["tag"] for payload in payloads)
        assert tags == sorted([tag_of(parcel), tag_of(other)]), name
        by_tag = {payload["data"]["tag"]: payload for payload in payloads}
        flip, news = by_tag[tag_of(parcel)], by_tag[tag_of(other)]
        key, value = quiet[name]
        assert (flip["message"], flip["data"].get(key)) == (out, value), name
        assert (news["message"], key in news["data"]) == (delivered, False), name

    await env.settle()
    assert [phone.take() for phone in phones.values()] == [[], [], []]


async def test_news_read_during_the_last_round_is_evaluated_soon_after(
    env: Env, hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """News read during an evaluation's last round gets one of its own.

    The debouncer drops the call made while it still runs, so the notifier
    follows up by itself.
    """
    monkeypatch.setattr("custom_components.parcels.notifier.EVALUATION_ROUNDS", 1)
    phones = [
        env.phone("Alex iPad", ALEX, "ipad"),
        env.phone("Sam Pixel", SAM, "android"),
    ]
    other = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(11))
    env.gate = gate = Gate()
    env.change(other, S.DELIVERED, sent=at(11), label="ctt.pt")
    env.freezer.tick(timedelta(seconds=DEBOUNCE_COOLDOWN + 1))
    async_fire_time_changed(hass)
    await gate.wait_entered()
    parcel = env.parcel(
        S.OUT_FOR_DELIVERY, window(15, 19), merchant="Decathlon", carrier="ctt"
    )
    env.changed()
    env.freezer.tick(timedelta(seconds=DEBOUNCE_COOLDOWN + 1))
    async_fire_time_changed(hass)
    gate.release.set()
    await hass.async_block_till_done()
    tags = [[payload["data"]["tag"] for payload in phone.take()] for phone in phones]
    assert tags == [[tag_of(other)], [tag_of(other)]]

    await env.settle()
    tags = [[payload["data"]["tag"] for payload in phone.take()] for phone in phones]
    assert tags == [[tag_of(parcel)], [tag_of(parcel)]]


async def test_a_flip_read_during_the_last_round_is_quiet_on_every_device(
    env: Env, hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """News read during an evaluation's last round waits for the next one.

    The round sends today's parcels as they were when it began, so the
    devices after the news don't get a flip back as an alert: every device
    gets it quietly from the evaluation soon after.
    """
    monkeypatch.setattr("custom_components.parcels.notifier.EVALUATION_ROUNDS", 1)
    phones = {
        "iphone": env.phone("Alex iPhone", ALEX),
        "ipad": env.phone("Alex iPad", ALEX, "ipad"),
        "android": env.phone("Sam Pixel", SAM, "android"),
    }
    parcel = env.parcel(eta=window(14, 18), merchant="Decathlon", carrier="ctt")
    other = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    await env.goto(at(9))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(9), eta=window(14, 18), label="ctt.pt"
    )
    await env.settle()
    await env.goto(at(11))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, S.IN_TRANSIT, sent=at(11), eta=tomorrow, label="ctt.pt")
    await env.settle()
    for phone in phones.values():
        phone.take()

    await env.goto(at(11, 2))
    env.gate = gate = Gate()
    env.change(other, S.DELIVERED, sent=at(11, 2), label="ctt.pt")
    env.freezer.tick(timedelta(seconds=DEBOUNCE_COOLDOWN + 1))
    async_fire_time_changed(hass)
    await gate.wait_entered()
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(11, 2), eta=window(15, 19), label="ctt.pt"
    )
    env.freezer.tick(timedelta(seconds=DEBOUNCE_COOLDOWN + 1))
    async_fire_time_changed(hass)
    gate.release.set()
    await hass.async_block_till_done()
    delivered = f"Delivered {CHECK} 11:02{SEP}CTT"
    for name, phone in phones.items():
        sent = [(item["data"]["tag"], item["message"]) for item in phone.take()]
        assert sent == [(tag_of(other), delivered)], name

    await env.settle()
    out = f"Out for delivery 15:00{DASH}19:00{SEP}CTT"
    quiet = {
        "iphone": ("silent", True),
        "ipad": ("push", {"interruption-level": "passive"}),
        "android": ("alert_once", True),
    }
    for name, phone in phones.items():
        (flip,) = phone.take()
        key, value = quiet[name]
        assert (flip["data"]["tag"], flip["message"]) == (tag_of(parcel), out), name
        assert flip["data"].get(key) == value, name


async def test_a_flipping_parcel_new_to_a_shared_activity_alerts(env: Env) -> None:
    """A parcel joining a shared activity alerts, though it flips back.

    That iPhone wasn't told of it before: it was someone else's private
    parcel until then.
    """
    alex = env.phone("Alex iPhone", ALEX)
    sam = env.phone("Sam iPhone", SAM)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    parcel = env.parcel(
        eta=window(14, 18),
        merchant="Decathlon",
        carrier="ctt",
        owners=(ALEX,),
        private=True,
    )
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    env.parcel(eta=on(), merchant="Fnac", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in alex.take()] == [COMBINED]
    assert [payload["data"]["tag"] for payload in sam.take()] == [COMBINED]

    await env.goto(at(9))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(9), eta=window(14, 18), label="ctt.pt"
    )
    await env.settle()
    assert len(alex.take()) == 1
    await env.goto(at(11))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, S.IN_TRANSIT, sent=at(11), eta=tomorrow, label="ctt.pt")
    await env.settle()
    assert len(alex.take()) == 1
    await env.goto(at(11, 1))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(11, 1), eta=window(15, 19), label="ctt.pt"
    )
    await env.settle()
    (update,) = alex.take()
    assert update["data"]["silent"] is True
    assert sam.take() == []

    await env.goto(at(11, 5))
    parcel.private = False
    env.changed()
    await env.settle()
    assert alex.take() == []
    (update,) = sam.take()
    assert update["message"].startswith("0 of 3 delivered")
    assert "silent" not in update["data"]


async def test_pin_waits_until_the_activity_can_be_updated(env: Env) -> None:
    """A PIN waits for the token of the running activity, and starts none.

    Without a token, or with one about to expire, the push would start an
    activity with an alert that shows the PIN. Restarts before Apple's 8
    hours run out are plain too.
    """
    env.auto_token = False
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    parcel = env.parcel(S.OUT_FOR_DELIVERY, eta=on(), pickup_code="4826")
    await env.start()
    await env.goto(at(8))
    plain = f"Out for delivery{SEP}DPD"
    assert phone.take() == [
        activity(tag_of(parcel), "Amazon", plain, "Today", 3, OUT, 0.9)
    ]

    # Asked again after 5 s, 20 s and 80 s.
    await env.goto(at(8) + timedelta(seconds=5))
    env.token(phone, tag_of(parcel), expires=at(8, 1) + timedelta(seconds=10))
    await env.goto(at(8) + timedelta(seconds=20))
    assert phone.take() == []
    env.token(phone, tag_of(parcel))
    await env.goto(at(8, 1) + timedelta(seconds=20))
    shown = f"Out for delivery\nPIN 4826{SEP}DPD"
    assert phone.take() == [
        pinned(
            activity(
                tag_of(parcel), "Amazon", shown, "Today", 3, OUT, 0.9, silent=True
            ),
            phone,
        )
    ]

    await env.goto(at(15, 30))
    assert phone.take() == [
        end(tag_of(parcel)),
        activity(tag_of(parcel, 2), "Amazon", plain, "Today", 3, OUT, 0.9),
    ]
    env.token(phone, tag_of(parcel, 2))
    await env.goto(at(15, 30) + timedelta(seconds=5))
    assert phone.take() == [
        pinned(
            activity(
                tag_of(parcel, 2), "Amazon", shown, "Today", 3, OUT, 0.9, silent=True
            ),
            phone,
        )
    ]


@pytest.mark.parametrize("started", [False, True])
async def test_a_new_pin_wait_starts_the_cadence_again(env: Env, started: bool) -> None:
    """Each PIN that starts waiting is asked again after 5 s.

    An iPhone that never sends its activity's token is asked only every 5
    minutes after a while. Another delivery's PIN doesn't wait as long,
    whether its activity starts now or turns out for delivery.
    """
    env.auto_token = False
    alex = env.phone("Alex iPhone", ALEX)
    sam = env.phone("Sam iPhone", SAM)
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    env.parcel(
        S.OUT_FOR_DELIVERY, eta=on(), pickup_code="4826", owners=(ALEX,), private=True
    )
    parcel = env.parcel(
        eta=on() if started else None,
        merchant="Zalando",
        owners=(SAM,),
        private=True,
    )
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert len(alex.take()) == 1
    assert len(sam.take()) == int(started)
    if started:
        env.token(sam, tag)
    for seconds in (5, 20, 80, 380, 680):
        await env.goto(at(8) + timedelta(seconds=seconds))
    assert alex.take() == []

    await env.goto(at(8, 15))
    env.change(parcel, S.OUT_FOR_DELIVERY, sent=at(8, 15), pickup_code="59031")
    await env.settle()
    assert summary(sam.take()) == [(tag, f"Out for delivery{SEP}DPD")]
    env.token(sam, tag)
    await env.goto(dt_util.utcnow() + timedelta(seconds=5))
    assert summary(sam.take()) == [(tag, f"Out for delivery\nPIN 59031{SEP}DPD")]
    assert alex.take() == []


async def test_a_failing_alert_is_tried_less_often(
    env: Env, hass: HomeAssistant
) -> None:
    """An alert that keeps failing isn't tried every few seconds.

    The PIN that waits for it follows soon after it goes through.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    parcel = env.parcel(eta=on())
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    env.token(phone, tag)

    phone.calls = async_mock_service(
        hass, "notify", phone.service, raise_exception=HomeAssistantError("down")
    )
    env.change(parcel, S.OUT_FOR_DELIVERY, sent=at(8), pickup_code="4826")
    await env.settle()
    first = dt_util.utcnow()
    for seconds in range(5, 125, 5):
        await env.goto(first + timedelta(seconds=seconds))
    # Tried at once, then after 5, 20 and 80 seconds.
    assert len(phone.take()) == 4

    phone.calls = async_mock_service(hass, "notify", phone.service)
    await env.goto(first + timedelta(minutes=7))
    assert summary(phone.take()) == [(tag, f"Out for delivery{SEP}DPD")]
    await env.goto(dt_util.utcnow() + timedelta(seconds=5))
    assert summary(phone.take()) == [(tag, f"Out for delivery\nPIN 4826{SEP}DPD")]


async def test_a_dismissed_activity_stays_ended(env: Env) -> None:
    """An activity the user dismissed isn't started again that day.

    Its token is gone, so the restart before Apple's 8 hours run out would
    start it again, with an alert.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    tag = tag_of(parcel)
    notifier = await env.start()
    await env.goto(at(8))
    assert summary(phone.take()) == [(tag, f"Expected today{SEP}DPD")]
    await env.goto(at(8, 10))
    env.untoken(phone, tag)

    await env.goto(at(15, 30))
    assert phone.take() == []
    await env.goto(at(22))
    assert phone.take() == []
    today = notifier.diagnostics()["today"]
    assert today["dismissed"] == 1
    assert today["activity_starts"] == 1


async def test_updates_wait_for_the_token_of_a_new_activity(env: Env) -> None:
    """Updates right after a start wait for the iPhone to send its token.

    Sent before it, each would start a second activity with the same tag.
    They go as one quiet update once the token is there.
    """
    env.auto_token = False
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    tag = tag_of(parcel)
    notifier = await env.start()
    await env.goto(at(8))
    assert summary(phone.take()) == [(tag, f"Expected today{SEP}DPD")]

    env.change(parcel, eta=window(13, 14))
    await env.settle()
    env.change(parcel, eta=window(14, 15))
    await env.settle()
    assert phone.take() == []
    assert notifier.diagnostics()["today"]["waiting_for_token"] == 1

    env.token(phone, tag)
    await env.goto(at(8, 10))
    assert phone.take() == [
        activity(
            tag,
            "Amazon",
            f"Expected today 14:00{DASH}15:00{SEP}DPD",
            f"14{DASH}15h",
            2,
            TRUCK,
            0.5,
            silent=True,
        )
    ]
    assert notifier.diagnostics()["today"]["waiting_for_token"] == 0


@pytest.mark.parametrize("threshold", [1, 9])
async def test_news_after_a_dismissal_comes_as_notifications(
    env: Env, threshold: int
) -> None:
    """After the user dismisses an activity, key news comes as notifications.

    As on an iPad, each key status comes once, and other changes, an
    inferred delivery included, send nothing. Combined activities too.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: threshold})
    parcel = env.parcel(eta=on())
    other = env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    notifier = await env.start()
    await env.goto(at(8))
    started = phone.take()
    assert len(started) == (1 if threshold == 1 else 2)
    await env.goto(at(8, 10))
    for payload in started:
        env.untoken(phone, payload["data"]["tag"])

    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert phone.take() == [
        {
            "title": "Amazon",
            "message": f"Out for delivery{SEP}DPD",
            "data": {"tag": news_tag(parcel), "url": link_of(parcel), "push": URGENT},
        }
    ]

    env.change(other, eta=window(15, 16))
    env.infer(other)
    await env.settle()
    assert phone.take() == []

    await env.goto(at(13, 40))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        {
            "title": "Amazon",
            "message": f"Delivered {CHECK} 13:40{SEP}DPD",
            "data": {"tag": news_tag(parcel), "url": link_of(parcel)},
        }
    ]
    env.changed()
    await env.settle()
    assert phone.take() == []
    today = notifier.diagnostics()["today"]
    assert today["activity_starts"] == len(started)
    assert today["running"] == 0


@pytest.mark.parametrize("when", ["today", "tomorrow"])
@pytest.mark.parametrize("threshold", [1, 9])
async def test_news_notification_replaced_when_taken_back(
    env: Env, threshold: int, when: str
) -> None:
    """After a dismissal, a parcel taken back from out for delivery says so.

    The notification that said it was out for delivery is replaced once, also
    when the parcel moved to tomorrow, as on an iPad.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: threshold})
    parcel = env.parcel(eta=window(14, 18), merchant="Decathlon", carrier="ctt")
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    notifier = await env.start()
    await env.goto(at(8))
    started = phone.take()
    assert len(started) == (1 if threshold == 1 else 2)
    await env.goto(at(8, 10))
    for payload in started:
        env.untoken(phone, payload["data"]["tag"])

    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(8, 10), eta=window(14, 18), label="ctt.pt"
    )
    await env.settle()
    out = f"Out for delivery 14:00{DASH}18:00{SEP}CTT"
    assert summary(phone.take()) == [(news_tag(parcel), out)]

    await env.goto(at(11))
    if when == "today":
        eta, back = window(15, 17), f"Expected today 15:00{DASH}17:00{SEP}CTT"
    else:
        eta, back = on(DAY + timedelta(days=1)), f"Expected tomorrow{SEP}CTT"
    env.change(parcel, S.IN_TRANSIT, sent=at(11), eta=eta, label="ctt.pt")
    await env.settle()
    assert phone.take() == [
        {
            "title": "Decathlon",
            "message": back,
            "data": {"tag": news_tag(parcel), "url": link_of(parcel)},
        }
    ]
    env.changed()
    await env.goto(at(11, 10))
    assert phone.take() == []
    assert notifier.diagnostics()["today"]["activity_starts"] == len(started)


@pytest.mark.parametrize("threshold", [1, 9])
async def test_news_of_a_parcel_moved_after_a_dismissal(
    env: Env, threshold: int
) -> None:
    """A missed parcel moved to tomorrow still comes as a notification.

    After the user dismissed its activity, as on an iPad.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: threshold})
    parcel = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    started = phone.take()
    await env.goto(at(8, 10))
    for payload in started:
        env.untoken(phone, payload["data"]["tag"])

    await env.goto(at(12, 30))
    env.change(parcel, S.ATTEMPTED, eta=on(DAY + timedelta(days=1)))
    await env.settle()
    assert summary(phone.take()) == [
        (news_tag(parcel), f"Missed 12:30{SEP}Expected tomorrow{SEP}CTT")
    ]
    env.changed()
    await env.settle()
    assert phone.take() == []


async def test_shown_news_of_a_moved_parcel_is_not_sent_after_a_dismissal(
    env: Env,
) -> None:
    """A dismissed shared activity's news isn't sent again for a moved parcel.

    The activity showed the missed delivery; moving the parcel to tomorrow
    took it off, and the move alone isn't news.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    parcel = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in phone.take()] == [COMBINED]

    await env.goto(at(12, 30))
    env.change(parcel, S.ATTEMPTED, sent=at(12, 30), label="ctt.pt")
    await env.settle()
    shown = phone.take()
    assert len(shown) == 1
    assert "1 problem" in shown[0]["message"]

    await env.goto(at(12, 40))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, eta=tomorrow, sent=at(12, 40), label="ctt.pt")
    await env.settle()
    assert "problem" not in phone.take()[-1]["message"]

    await env.goto(at(13))
    env.untoken(phone, COMBINED)
    env.changed()
    await env.settle()
    assert phone.take() == []

    await env.goto(at(15))
    env.change(parcel, S.OUT_FOR_DELIVERY, sent=at(15), label="ctt.pt")
    await env.settle()
    assert summary(phone.take()) == [(news_tag(parcel), f"Out for delivery{SEP}CTT")]


@pytest.mark.parametrize("minute", [40, 50])
@pytest.mark.parametrize("threshold", [1, 9])
async def test_news_a_dismissed_activity_showed_comes_once_the_status_changed(
    env: Env, threshold: int, minute: int
) -> None:
    """News a dismissed activity showed comes again once the status changed.

    The activity showed the parcel out for delivery before the user dismissed
    it. After a missed delivery, going out for delivery again comes as a
    notification, quiet within 15 minutes, as on an iPad.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: threshold})
    parcel = env.parcel(eta=window(14, 18), merchant="Decathlon", carrier="ctt")
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    started = phone.take()
    assert len(started) == (1 if threshold == 1 else 2)

    await env.goto(at(9))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(9), eta=window(14, 18), label="ctt.pt"
    )
    await env.settle()
    assert phone.take()
    await env.goto(at(9, 10))
    for payload in started:
        env.untoken(phone, payload["data"]["tag"])
    env.changed()
    await env.settle()
    assert phone.take() == []

    await env.goto(at(12, 30))
    env.change(parcel, S.ATTEMPTED, sent=at(12, 30), label="ctt.pt")
    await env.settle()
    (missed,) = phone.take()
    assert missed["data"]["tag"] == news_tag(parcel)
    assert missed["message"].startswith("Missed")

    await env.goto(at(12, minute))
    env.change(
        parcel,
        S.OUT_FOR_DELIVERY,
        sent=at(12, minute),
        eta=window(14, 18),
        label="ctt.pt",
    )
    await env.settle()
    data = {"tag": news_tag(parcel), "url": link_of(parcel)}
    data["push"] = {"interruption-level": "passive"} if minute < 45 else URGENT
    assert phone.take() == [
        {
            "title": "Decathlon",
            "message": f"Out for delivery 14:00{DASH}18:00{SEP}CTT",
            "data": data,
        }
    ]
    env.changed()
    await env.settle()
    assert phone.take() == []


@pytest.mark.parametrize("how", ["restart", "upgrade"])
async def test_a_flip_after_a_dismissal_is_quiet_when_the_activity_showed_it(
    env: Env, how: str
) -> None:
    """The activity the user dismissed had told the iPhone of the parcel.

    So news that flips the parcel back comes quietly, also after a restart,
    and on the day of the update from a version that didn't keep this.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=window(14, 18), merchant="Decathlon", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    await env.goto(at(9))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(9), eta=window(14, 18), label="ctt.pt"
    )
    await env.settle()
    assert len(phone.take()) == 1
    await env.goto(at(9, 5))
    env.untoken(phone, tag_of(parcel))
    env.changed()
    await env.settle()
    assert phone.take() == []

    assert env.notifier is not None
    await env.notifier.async_stop()
    if how == "upgrade":
        for day in env.host.data.engine[STATE_KEY]["days"].values():
            del day["told"]
    env.host.data.engine = json.loads(json.dumps(env.host.data.engine))
    await env.start()
    assert phone.take() == []

    await env.goto(at(9, 10))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, S.IN_TRANSIT, sent=at(9, 10), eta=tomorrow, label="ctt.pt")
    await env.settle()
    assert phone.take() == []
    await env.goto(at(9, 12))
    env.change(
        parcel, S.OUT_FOR_DELIVERY, sent=at(9, 12), eta=window(15, 19), label="ctt.pt"
    )
    await env.settle()
    assert phone.take() == [
        {
            "title": "Decathlon",
            "message": f"Out for delivery 15:00{DASH}19:00{SEP}CTT",
            "data": {
                "tag": news_tag(parcel),
                "url": link_of(parcel),
                "push": {"interruption-level": "passive"},
            },
        }
    ]


async def test_news_shown_before_a_collapse_is_not_sent_after_a_dismissal(
    env: Env,
) -> None:
    """News a parcel's own activity showed isn't sent once a later one is dismissed.

    The parcel's activity showed the missed delivery and ended when the
    parcel moved to tomorrow; then the iPhone's activities collapsed into
    the shared one, which the user dismissed.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 2})
    parcel = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 2

    await env.goto(at(12, 30))
    env.change(parcel, S.ATTEMPTED, sent=at(12, 30), label="ctt.pt")
    await env.settle()
    assert summary(phone.take()) == [
        (tag_of(parcel), f"Missed{SEP}reported 12:30{SEP}CTT")
    ]

    await env.goto(at(12, 40))
    tomorrow = on(DAY + timedelta(days=1))
    env.change(parcel, eta=tomorrow, sent=at(12, 40), label="ctt.pt")
    await env.settle()
    await env.goto(at(13, 11))
    assert phone.take()[-1] == end(tag_of(parcel))

    await env.goto(at(13, 20))
    env.parcel(eta=on(), merchant="IKEA", carrier="ctt")
    env.parcel(eta=on(), merchant="Etsy", carrier="ctt")
    env.changed()
    await env.settle()
    assert [payload["data"]["tag"] for payload in phone.take()][-1] == COMBINED

    await env.goto(at(13, 30))
    env.untoken(phone, COMBINED)
    env.changed()
    await env.settle()
    assert phone.take() == []


@pytest.mark.parametrize("how", ["switch", "recipient"])
async def test_a_dismissed_activity_comes_back_when_turned_on_again(
    env: Env, hass: HomeAssistant, how: str
) -> None:
    """Turning Live Activities back on, or notifying the iPhone again, starts it.

    Until then, updates don't start the activity the user dismissed.
    """
    phone = env.phone("Alex iPhone", ALEX)
    entry = env.hub()
    parcel = env.parcel(eta=on())
    notifier = await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    await env.goto(at(8, 10))
    env.untoken(phone, tag_of(parcel))
    env.change(parcel, eta=window(13, 14))
    await env.settle()
    assert phone.take() == []

    if how == "switch":
        await notifier.async_set_live_activities(False)
        assert phone.take() == []
        await notifier.async_set_live_activities(True)
    else:
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, CONF_NOTIFY_PERSONS: [SAM]}
        )
        env.changed()
        await env.settle()
        assert phone.take() == []
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, CONF_NOTIFY_PERSONS: [ALEX, SAM]}
        )
        env.changed()
        await env.settle()
    assert phone.take() == [
        activity(
            tag_of(parcel, 2),
            "Amazon",
            f"Expected today 13:00{DASH}14:00{SEP}DPD",
            f"13{DASH}14h",
            2,
            TRUCK,
            0.5,
        )
    ]


async def test_updates_go_on_when_tokens_cant_be_read(
    env: Env, hass: HomeAssistant
) -> None:
    """When what mobile_app keeps can't be read, activities update as before."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    hass.data["mobile_app"]["live_activity_tokens"] = []

    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    out = f"Out for delivery{SEP}DPD"
    assert phone.take() == [
        activity(tag_of(parcel), "Amazon", out, "Today", 3, OUT, 0.9)
    ]
    await env.goto(at(15, 30))
    assert phone.take() == [
        end(tag_of(parcel)),
        activity(tag_of(parcel, 2), "Amazon", out, "Today", 3, OUT, 0.9),
    ]


async def test_news_reaches_an_iphone_that_sends_no_token(env: Env) -> None:
    """Without the activity's token, key news comes as a notification.

    Updates wait for the token; 5 minutes after the start, news an iPad
    would get comes as a notification. Once the token comes, the activity
    catches up quietly and takes the notification's place.
    """
    env.auto_token = False
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert summary(phone.take()) == [(tag, f"Expected today{SEP}DPD")]

    await env.goto(at(8, 2))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert phone.take() == []
    await env.goto(at(8, 4))
    assert phone.take() == []

    await env.goto(at(8, 6))
    out = f"Out for delivery{SEP}DPD"
    assert phone.take() == [
        {
            "title": "Amazon",
            "message": out,
            "data": {"tag": news_tag(parcel), "url": link_of(parcel), "push": URGENT},
        }
    ]

    env.token(phone, tag)
    await env.goto(at(8, 15))
    assert phone.take() == [
        activity(tag, "Amazon", out, "Today", 3, OUT, 0.9, silent=True),
        end(news_tag(parcel)),
    ]


@pytest.mark.parametrize("threshold", [1, 9])
async def test_news_of_a_moved_parcel_reaches_an_iphone_that_sends_no_token(
    env: Env, threshold: int
) -> None:
    """Without the activity's token, a parcel missed and moved to tomorrow says so.

    As for a parcel still expected today, once its own activity's token
    didn't come. A shared activity doesn't show a parcel moved to another
    day, so its news comes at once, as on an iPad.
    """
    env.auto_token = False
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: threshold})
    parcel = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == (1 if threshold == 1 else 2)

    await env.goto(at(8, 2))
    env.change(parcel, S.ATTEMPTED, eta=on(DAY + timedelta(days=1)))
    await env.settle()
    missed = [(news_tag(parcel), f"Missed 08:02{SEP}Expected tomorrow{SEP}CTT")]
    if threshold == 1:
        assert summary(phone.take()) == missed
    else:
        assert phone.take() == []
        await env.goto(at(8, 6))
        assert summary(phone.take()) == missed
    await env.goto(at(8, 10))
    assert phone.take() == []


async def test_activity_dismissed_before_an_upgrade(env: Env) -> None:
    """An activity stored by an older version, since dismissed, stays ended.

    It had shown a PIN, so its token had come: now it is gone. What it
    showed isn't notified again; later news is.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(S.OUT_FOR_DELIVERY, eta=on())
    await env.goto(at(9))
    record = {
        "tag": tag_of(parcel),
        "gen": 1,
        "title": "Amazon",
        "started": dt_util.as_utc(at(8)).isoformat(),
        "running": True,
        "end_reason": None,
        "end_at": None,
        "linger": None,
        "fp": "made-up",
        "status": "out_for_delivery",
        "service": phone.service,
        "pin": True,
        "plain": "made-up-plain",
    }
    env.host.data.engine[STATE_KEY] = {
        "version": 1,
        "live_activities": True,
        "daily_notification": True,
        "days": {
            DAY.isoformat(): {
                "morning": True,
                "board": [parcel.id],
                "returns": [],
                "combined": [],
                "activities": {phone.device_id: {parcel.id: record}},
                "notified": {},
            }
        },
    }
    notifier = await env.start()
    assert phone.take() == []
    assert notifier.diagnostics()["today"]["dismissed"] == 1

    await env.goto(at(13, 40))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        {
            "title": "Amazon",
            "message": f"Delivered {CHECK} 13:40{SEP}DPD",
            "data": {"tag": news_tag(parcel), "url": link_of(parcel)},
        }
    ]


async def test_an_activity_dismissed_right_after_its_start_stays_ended(
    env: Env,
) -> None:
    """An activity the user dismissed before any update stays ended.

    Its token came with the start, so its going is the user's doing.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    tag = tag_of(parcel)
    notifier = await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    env.untoken(phone, tag)
    assert notifier.diagnostics()["today"]["waiting_for_token"] == 0

    await env.goto(at(15, 30))
    assert phone.take() == []
    assert notifier.diagnostics()["today"]["dismissed"] == 1


async def test_a_token_that_comes_after_the_start_then_goes_is_a_dismissal(
    env: Env,
) -> None:
    """A token the iPhone sends seconds after the start, then forgets, ends it.

    Parcels looks for the token soon after the start; from then on, its
    going means the user dismissed the activity.
    """
    env.auto_token = False
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    tag = tag_of(parcel)
    notifier = await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    env.token(phone, tag)
    await env.goto(at(8) + timedelta(seconds=5))
    assert phone.take() == []

    env.untoken(phone, tag)
    assert notifier.diagnostics()["today"]["waiting_for_token"] == 0
    await env.goto(at(15, 30))
    assert phone.take() == []
    today = notifier.diagnostics()["today"]
    assert today["dismissed"] == 1
    assert today["activity_starts"] == 1


async def test_news_an_update_showed_isnt_notified_after_a_dismissal(
    env: Env,
) -> None:
    """News the activity already showed isn't notified once it is dismissed."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert summary(phone.take()) == [(tag, f"Out for delivery{SEP}DPD")]

    env.untoken(phone, tag)
    env.changed()
    await env.settle()
    assert phone.take() == []


@pytest.mark.parametrize("threshold", [1, 9])
async def test_a_guessed_delivery_is_notified_once_confirmed(
    env: Env, threshold: int
) -> None:
    """A delivery the activity showed only as a guess is news after a dismissal.

    Inferred from another package of the shipment, it showed quietly; once
    the user has dismissed the activity, the carrier's word comes as a
    notification.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: threshold})
    parcel = env.parcel(S.OUT_FOR_DELIVERY, eta=on())
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    started = phone.take()
    assert len(started) == (1 if threshold == 1 else 2)

    await env.goto(at(13))
    env.infer(parcel)
    await env.settle()
    assert [payload["data"].get("silent") for payload in phone.take()] == [True]
    for payload in started:
        env.untoken(phone, payload["data"]["tag"])

    await env.goto(at(13, 10))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert phone.take() == [
        {
            "title": "Amazon",
            "message": f"Delivered {CHECK} 13:10{SEP}DPD",
            "data": {"tag": news_tag(parcel), "url": link_of(parcel)},
        }
    ]


@pytest.mark.parametrize("restart", [False, True])
async def test_a_combined_activity_remembers_what_it_showed(
    env: Env, restart: bool
) -> None:
    """News the day's activity showed isn't notified once it is dismissed.

    What it showed is kept across a restart of Home Assistant.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    env.parcel(S.OUT_FOR_DELIVERY, eta=on())
    env.parcel(eta=on(), merchant="Zalando", carrier="ctt")
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in phone.take()] == [COMBINED]
    if restart:
        await env.restart()
        assert phone.take() == []

    env.untoken(phone, COMBINED)
    env.changed()
    await env.settle()
    assert phone.take() == []


async def test_news_after_a_dismissal_names_what_a_package_may_hold(
    env: Env,
) -> None:
    """News of a package of the day's activity names the orders it may hold.

    Once the user has dismissed the day's activity, as the package's own
    activity would.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_ITEM_NAMES: True, CONF_COLLAPSE_THRESHOLD: 1})
    box = env.parcel(eta=on(), carrier="ctt")
    env.parcel(eta=on(), carrier=None, items=("Desk lamp",))
    env.parcel(eta=on(), carrier=None, items=("Blue scarf", "Wool hat"))
    env.parcel(eta=on(), merchant="Zalando", carrier="gls")
    await env.start()
    await env.goto(at(8))
    assert [payload["data"]["tag"] for payload in phone.take()] == [COMBINED]
    await env.goto(at(8, 10))
    env.untoken(phone, COMBINED)

    await env.goto(at(10, 42))
    env.change(box, S.DELIVERED)
    await env.settle()
    possibly = f"CTT{SEP}Possibly: Desk lamp (+2){SEP}may have held 2 Amazon orders"
    assert phone.take() == [
        {
            "title": "Amazon",
            "message": f"Delivered {CHECK} 10:42{SEP}{possibly}",
            "data": {"tag": news_tag(box), "url": link_of(box)},
        }
    ]


async def test_an_activity_whose_token_never_came_is_restarted(env: Env) -> None:
    """An activity the iPhone sent no token for is restarted before 8 hours.

    Nothing says the user dismissed it.
    """
    env.auto_token = False
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1

    await env.goto(at(15, 30))
    assert phone.take() == [
        end(tag_of(parcel)),
        activity(
            tag_of(parcel, 2),
            "Amazon",
            f"Expected today{SEP}DPD",
            "Today",
            2,
            TRUCK,
            0.5,
        ),
    ]


async def test_a_token_gone_after_apples_limit_isnt_a_dismissal(env: Env) -> None:
    """After Apple's 8 hours, a gone token doesn't mean the user dismissed it.

    Apple ended the activity. When Home Assistant was down at its restart
    time, it starts again once Home Assistant is back.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    tag = tag_of(parcel)
    notifier = await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    await notifier.async_stop()

    env.freezer.move_to(at(16, 10))
    env.untoken(phone, tag)
    env.host.data.engine = json.loads(json.dumps(env.host.data.engine))
    await env.start()
    assert phone.take() == [
        end(tag),
        activity(
            tag_of(parcel, 2),
            "Amazon",
            f"Expected today{SEP}DPD",
            "Today",
            2,
            TRUCK,
            0.5,
        ),
    ]


async def test_turning_live_activities_on_again_revives_only_dismissed_ones(
    env: Env,
) -> None:
    """Turning Live Activities off and on doesn't bring back other ended ones.

    An activity that ended as its parcel moved to another day stays ended
    when the parcel comes back to today, as it would without the switch.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    notifier = await env.start()
    await env.goto(at(8))
    env.change(parcel, eta=on(NEXT_DAY))
    await env.settle()
    await env.goto(at(9))
    assert phone.take()[-1] == end(tag_of(parcel))

    await notifier.async_set_live_activities(False)
    await notifier.async_set_live_activities(True)
    assert phone.take() == []
    env.change(parcel, eta=window(13, 14))
    await env.settle()
    assert phone.take() == []


async def test_news_as_an_activity_restarts_shows_on_the_new_one(env: Env) -> None:
    """News that comes as the activity restarts shows on the new activity.

    It isn't notified as well: only a dismissed activity's news is.
    """
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1

    env.freezer.move_to(at(15, 30))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    out = f"Out for delivery{SEP}DPD"
    assert phone.take() == [
        end(tag_of(parcel)),
        activity(tag_of(parcel, 2), "Amazon", out, "Today", 3, OUT, 0.9),
    ]


async def test_unreadable_tokens_bring_no_notifications(
    env: Env, hass: HomeAssistant
) -> None:
    """When tokens can't be read, news comes only on the activity.

    Not as a notification too, even when its update fails: it is tried again.
    """
    hass.data["mobile_app"]["live_activity_tokens"] = []
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    await env.goto(at(8, 10))
    assert phone.take() == []

    phone.calls = async_mock_service(
        hass, "notify", phone.service, raise_exception=HomeAssistantError("down")
    )
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    out = f"Out for delivery{SEP}DPD"
    assert summary(phone.take()) == [(tag, out)]

    phone.calls = async_mock_service(hass, "notify", phone.service)
    await env.goto(dt_util.utcnow() + timedelta(minutes=5))
    assert summary(phone.take()) == [(tag, out)]


async def test_news_that_cant_be_notified_after_a_dismissal_is_retried(
    env: Env, hass: HomeAssistant
) -> None:
    """News that can't be notified is tried again 5 minutes later."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    await env.goto(at(8, 10))
    env.untoken(phone, tag_of(parcel))
    env.changed()
    await env.settle()
    assert phone.take() == []

    phone.calls = async_mock_service(
        hass, "notify", phone.service, raise_exception=HomeAssistantError("down")
    )
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert len(phone.take()) == 1

    phone.calls = async_mock_service(hass, "notify", phone.service)
    await env.goto(dt_util.utcnow() + timedelta(minutes=5))
    assert phone.take() == [
        {
            "title": "Amazon",
            "message": f"Out for delivery{SEP}DPD",
            "data": {"tag": news_tag(parcel), "url": link_of(parcel), "push": URGENT},
        }
    ]


async def test_pin_leaves_no_trace(
    env: Env, hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """A PIN goes straight to the iPhone's push and is kept nowhere.

    A notify service call would put it in an event, which the recorder and
    the logbook keep. Logs, the stored state and the diagnostics don't have
    it either.
    """
    caplog.set_level(logging.DEBUG)
    events = async_capture_events(hass, MATCH_ALL)
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    parcel = env.parcel(S.OUT_FOR_DELIVERY, eta=on(), pickup_code="4826")
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    env.token(phone, tag_of(parcel))
    await env.goto(at(8, 1))
    assert summary(phone.take()) == [
        (tag_of(parcel), f"Out for delivery\nPIN 4826{SEP}DPD")
    ]
    notifier = await env.restart()
    await env.goto(at(8, 30))
    assert phone.take() == []

    assert events
    for event in events:
        assert "4826" not in json.dumps(event.as_dict(), default=str)
    assert "4826" not in logged(caplog)
    # Fingerprints are keyed hashes, which can't be checked against guesses.
    stored = json.dumps(env.host.data.engine)
    assert "4826" not in re.sub(r'"[0-9a-f]{16}"', '""', stored)
    diagnostics = notifier.diagnostics()
    assert diagnostics["pin_on_lock_screen"] is True
    assert diagnostics["today"]["showing_pin"] == 1
    assert "4826" not in json.dumps(diagnostics)


@pytest.mark.parametrize(
    "fault", ["no mobile_app", "no push target", "no app entry", "no expiry", "error"]
)
async def test_pin_fails_closed(
    env: Env, hass: HomeAssistant, caplog: pytest.LogCaptureFixture, fault: str
) -> None:
    """Without proof that the activity can be updated, no PIN is pushed.

    A failed push is retried later, and its error isn't logged.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    parcel = env.parcel(S.OUT_FOR_DELIVERY, eta=on(), pickup_code="4826")
    tag = tag_of(parcel)
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    env.token(phone, tag)
    mobile_app = hass.data["mobile_app"]
    app_entry = env.entries[phone.webhook_id]
    if fault == "no mobile_app":
        del hass.data["mobile_app"]
    elif fault == "no push target":
        del env.push.phones[phone.webhook_id]
    elif fault == "no app entry":
        del env.entries[phone.webhook_id]
    elif fault == "no expiry":
        del env.tokens[phone.webhook_id][tag]["expires_at"]
    else:
        phone.error = HomeAssistantError("PIN 4826")
    await env.goto(at(8, 10))
    assert phone.take() == []
    assert "4826" not in logged(caplog)
    if fault == "error":
        assert "Notifying a device (iphone) failed: HomeAssistantError" in caplog.text

    hass.data["mobile_app"] = mobile_app
    env.push.phones[phone.webhook_id] = phone
    env.entries[phone.webhook_id] = app_entry
    env.token(phone, tag)
    phone.error = None
    await env.goto(at(8, 20))
    assert summary(phone.take()) == [(tag, f"Out for delivery\nPIN 4826{SEP}DPD")]


async def test_combined_activity_shows_the_next_pin(env: Env) -> None:
    """The combined activity shows the PIN of the delivery it names next.

    Without one, the code of its one parcel ready for pickup, with the place.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1, CONF_PIN_ON_LOCK_SCREEN: True})
    moving = env.parcel(
        S.OUT_FOR_DELIVERY,
        eta=window(13, 15),
        merchant="Zalando",
        carrier="ctt",
        pickup_code="4826",
    )
    pickup = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    env.parcel(eta=window(16, 18), merchant="IKEA", carrier="dpd")
    await env.start()
    await env.goto(at(8))
    next_up = f"next: Zalando via CTT 13{DASH}15h"
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 3 delivered{SEP}{next_up}",
            "0/3",
            0,
            OUT,
            0.9,
            progress_max=3,
        )
    ]
    env.token(phone, COMBINED)
    await env.goto(at(8) + timedelta(seconds=5))
    assert phone.take() == [
        pinned(
            activity(
                COMBINED,
                "Parcels today",
                f"0 of 3 delivered\nPIN 4826{SEP}{next_up}",
                "0/3",
                0,
                OUT,
                0.9,
                progress_max=3,
                silent=True,
            ),
            phone,
        )
    ]

    await env.goto(at(10))
    env.change(
        pickup,
        S.READY_FOR_PICKUP,
        sent=at(10),
        pickup_point="Locker 12",
        pickup_code="59031",
    )
    await env.settle()
    assert summary(phone.take()) == [
        (COMBINED, f"0 of 3 delivered{SEP}1 ready for pickup{SEP}{next_up}")
    ]
    await env.goto(at(10, 1))
    assert phone.take() == [
        pinned(
            activity(
                COMBINED,
                "Parcels today",
                f"0 of 3 delivered\nPIN 4826{SEP}{next_up}{SEP}1 ready for pickup",
                "0/3",
                0,
                OUT,
                0.9,
                progress_max=3,
                silent=True,
            ),
            phone,
        )
    ]

    # The next delivery has no PIN, so the one pickup code shows.
    await env.goto(at(11))
    env.change(moving, S.DELIVERED)
    await env.settle()
    await env.goto(at(11, 10))
    after = f"next: IKEA via DPD 16{DASH}18h"
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"1 of 3 delivered{SEP}1 ready for pickup{SEP}{after}",
            "1/3",
            1,
            SHOP,
            0.7,
            progress_max=3,
        ),
        pinned(
            activity(
                COMBINED,
                "Parcels today",
                f"1 of 3 delivered\nPIN 59031{SEP}Locker 12{SEP}{after}"
                f"{SEP}1 ready for pickup",
                "1/3",
                1,
                SHOP,
                0.7,
                progress_max=3,
                silent=True,
            ),
            phone,
        ),
    ]


async def test_combined_activity_shows_one_pickup_code(env: Env) -> None:
    """A pickup code shows only while one parcel of the day waits for pickup.

    With two waiting, neither code shows, even when only one has a code.
    """
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1, CONF_PIN_ON_LOCK_SCREEN: True})
    env.parcel(
        S.OUT_FOR_DELIVERY, eta=window(13, 15), merchant="Zalando", carrier="ctt"
    )
    first = env.parcel(eta=on(), merchant="Decathlon", carrier="ctt")
    second = env.parcel(eta=on(), merchant="IKEA", carrier="dpd")
    await env.start()
    await env.goto(at(8))
    phone.take()
    env.token(phone, COMBINED)
    next_up = f"next: Zalando via CTT 13{DASH}15h"

    await env.goto(at(9))
    env.change(
        first,
        S.READY_FOR_PICKUP,
        sent=at(9),
        pickup_point="Locker 12, Rua Inventada 7",
        pickup_code="59031",
    )
    await env.settle()
    await env.goto(at(9, 1))
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 3 delivered{SEP}1 ready for pickup{SEP}{next_up}",
            "0/3",
            0,
            OUT,
            0.9,
            progress_max=3,
        ),
        pinned(
            activity(
                COMBINED,
                "Parcels today",
                f"0 of 3 delivered\nPIN 59031{SEP}Locker 12{SEP}{next_up}"
                f"{SEP}1 ready for pickup",
                "0/3",
                0,
                OUT,
                0.9,
                progress_max=3,
                silent=True,
            ),
            phone,
        ),
    ]

    await env.goto(at(10))
    env.change(second, S.READY_FOR_PICKUP, sent=at(10), pickup_point="Shop 7")
    await env.settle()
    await env.goto(at(10, 1))
    assert phone.take() == [
        activity(
            COMBINED,
            "Parcels today",
            f"0 of 3 delivered{SEP}2 ready for pickup{SEP}{next_up}",
            "0/3",
            0,
            OUT,
            0.9,
            progress_max=3,
        )
    ]


async def test_test_live_activity_shows_a_made_up_pin(env: Env) -> None:
    """With the option on, the demo shows a made-up PIN, for two minutes."""
    phone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_PIN_ON_LOCK_SCREEN: True})
    notifier = await env.start()
    await notifier.async_test_live_activity()
    assert phone.take() == [
        activity(
            "parcels-test",
            "Parcels",
            f"Test{SEP}Out for delivery 13:00{DASH}14:00",
            "Test",
            3,
            OUT,
            0.5,
            when=at(7, 2),
        )
    ]
    env.token(phone, "parcels-test")
    await env.goto(at(7) + timedelta(seconds=5))
    assert phone.take() == [
        pinned(
            activity(
                "parcels-test",
                "Parcels",
                f"Test{SEP}Out for delivery\nPIN 4826{SEP}13:00{DASH}14:00",
                "Test",
                3,
                OUT,
                0.5,
                silent=True,
            ),
            phone,
        )
    ]
    await env.goto(at(7, 2))
    assert phone.take() == [end("parcels-test")]


async def test_failures_are_retried_without_content_in_the_log(
    env: Env, hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """A failed call logs no content and is retried five minutes later."""
    phone = env.phone("Alex iPhone", ALEX, error=HomeAssistantError("Amazon parcel"))
    env.hub(**{CONF_ITEM_NAMES: True})
    parcel = env.parcel(eta=on(), items=("Blue scarf",))
    await env.start()
    await env.goto(at(8))
    assert len(phone.take()) == 1
    logged = "\n".join(
        record.getMessage()
        for record in caplog.records
        if record.name.startswith("custom_components.parcels")
    )
    assert "Notifying a device (iphone) failed: HomeAssistantError" in logged
    assert "Amazon" not in logged
    assert "Blue scarf" not in logged

    calls = async_mock_service(hass, "notify", "mobile_app_alex_iphone")
    await env.goto(at(8, 5))
    assert summary([dict(call.data) for call in calls]) == [
        (tag_of(parcel), f"Expected today{SEP}DPD{SEP}Blue scarf")
    ]


async def test_damaged_state_is_dropped(env: Env) -> None:
    """A damaged stored state is dropped instead of breaking the notifier."""
    phone = env.phone("Alex iPhone", ALEX)
    parcel = env.parcel(eta=on())
    env.host.data.engine[STATE_KEY] = {
        "live_activities": "yes",
        "days": {
            "someday": {},
            DAY.isoformat(): {
                "board": "p_1",
                "activities": {"x": {"tag": 1}},
                "returns": 5,
                "alias": {"x": 5, "y": {"p_1": 7}},
                "clear": {"x": "p_1", "y": [3]},
            },
        },
        "test": {"device": 5},
    }
    notifier = await env.start()
    assert notifier.live_activities_enabled
    assert "test" not in env.host.data.engine[STATE_KEY]
    day = env.host.data.engine[STATE_KEY]["days"][DAY.isoformat()]
    assert day["alias"] == day["clear"] == {}
    await env.goto(at(8))
    assert summary(phone.take()) == [(tag_of(parcel), f"Expected today{SEP}DPD")]


async def test_no_deprecated_api(
    env: Env, hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """Setting up the hub and notifying a delivery day use no deprecated API."""
    # The day of the e-mail: DPD delivers today from 13:00 to 14:00.
    await env.goto(datetime(2026, 11, 17, 8, 30, tzinfo=TZ))
    phone = env.phone("Alex iPhone", ALEX)
    add_hub(hass, **{CONF_NOTIFY_PERSONS: [ALEX]})
    add_mailbox(hass, owner=ALEX)
    client = FakeMailClient()
    client.add("carriers/dpd_predict_pt.eml")
    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        await env.settle()

    [parcel] = engine.data.parcels.values()
    assert phone.take() == [
        activity(
            tag_of(parcel),
            "Zalando",
            f"Out for delivery 13:00{DASH}14:00{SEP}DPD",
            f"13{DASH}14h",
            3,
            OUT,
            0.9,
        )
    ]
    assert "Zalando" in (persistent(hass) or "")
    # How Home Assistant reports deprecated usage: frame.report_usage, and the
    # deprecation helpers for constants, functions, classes and entity members.
    marks = (
        "Detected that custom integration",
        "Detected code that",
        "The deprecated ",
        " provides the deprecated ",
        " is deprecated. Please rename ",
    )
    messages = [record.getMessage() for record in caplog.records]
    assert [m for m in messages if any(mark in m for mark in marks)] == []


async def test_a_customs_hold_says_what_to_pay(env: Env) -> None:
    """Customs hold a parcel of today until €6.75 is paid: its news says so.

    Its activity reads "Pay customs by …" with the amount; a hold without
    anything to pay reads "Held at customs".
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on(), merchant="AliExpress", carrier="ctt")
    await env.start()
    await env.goto(at(9))
    iphone.take()
    ipad.take()
    [origin] = parcel.origins

    def hold(moment: datetime, customs: CustomsDue) -> None:
        parcel.events.append(
            ParcelEvent(
                time=moment,
                source=Source.PARSER,
                origin=origin,
                status=S.EXCEPTION,
                kind=MailKind.CUSTOMS,
                customs=customs,
            )
        )
        parcel.touch(moment)
        env.changed()

    await env.goto(at(9, 10))
    hold(
        at(9, 10),
        CustomsDue(
            payment=True, amount="6.75", currency="EUR", pay_by=DAY + timedelta(days=3)
        ),
    )
    await env.settle()
    text = "Pay customs by Sun 21 \u00b7 \u20ac6.75 \u00b7 CTT"
    [update] = iphone.take()
    assert (update["message"], update["data"]["critical_text"]) == (text, "Customs")
    assert summary(ipad.take()) == [(tag_of(parcel), text)]

    other = env.parcel(eta=on(), merchant="Loja Exemplo", carrier="dhl")
    await env.settle()
    iphone.take()
    ipad.take()
    [origin] = other.origins
    await env.goto(at(9, 20))
    other.events.append(
        ParcelEvent(
            time=at(9, 20),
            source=Source.PARSER,
            origin=origin,
            status=S.EXCEPTION,
            kind=MailKind.CUSTOMS,
            customs=CustomsDue(),
        )
    )
    other.touch(at(9, 20))
    env.changed()
    await env.settle()
    assert summary(ipad.take()) == [(tag_of(other), "Held at customs \u00b7 DHL")]


async def test_the_combined_activity_counts_customs_apart(env: Env) -> None:
    """With several parcels today, a customs hold isn't counted as a problem."""
    iphone = env.phone("Alex iPhone", ALEX)
    env.hub(**{CONF_COLLAPSE_THRESHOLD: 1})
    held = env.parcel(eta=on(), merchant="AliExpress", carrier="ctt")
    env.parcel(eta=on(), merchant="Zalando", carrier="dpd")
    await env.start()
    await env.goto(at(9))
    env.token(iphone, COMBINED)
    iphone.take()
    [origin] = held.origins
    held.events.append(
        ParcelEvent(
            time=at(9, 10),
            source=Source.PARSER,
            origin=origin,
            status=S.EXCEPTION,
            kind=MailKind.CUSTOMS,
            customs=CustomsDue(payment=True, amount="6.75", currency="EUR"),
        )
    )
    held.touch(at(9, 10))
    await env.goto(at(9, 10))
    env.changed()
    await env.settle()
    [update] = iphone.take()
    assert "1 to pay customs" in update["message"]
    assert "problem" not in update["message"]


async def test_a_paid_hold_says_so(env: Env, hass: HomeAssistant) -> None:
    """After CTT's receipt, the parcel's activity says its customs are paid.

    So do the persistent notification and, quietly, an iPad's notification
    of the request, until the carrier's next news.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Alex Pixel", ALEX, "android")
    parcel = env.parcel(eta=on(), merchant="AliExpress", carrier="ctt")
    await env.start()
    await env.goto(at(9))
    env.token(iphone, tag_of(parcel))
    [origin] = parcel.origins
    for minute, customs in (
        (10, CustomsDue(payment=True, amount="6.75", currency="EUR")),
        (20, CustomsDue(settled=True)),
    ):
        parcel.events.append(
            ParcelEvent(
                time=at(9, minute),
                source=Source.PARSER,
                origin=origin,
                status=S.EXCEPTION,
                kind=MailKind.CUSTOMS,
                customs=customs,
            )
        )
        parcel.touch(at(9, minute))
        iphone.take()
        ipad.take()
        pixel.take()
        await env.goto(at(9, minute))
        env.changed()
        await env.settle()
    [update] = iphone.take()
    assert update["message"] == "Customs paid \u00b7 CTT"
    assert "Customs paid" in (persistent(hass) or "")
    # An iPad's notification of the request is replaced, quietly.
    [news] = ipad.take()
    assert news["message"] == "Customs paid \u00b7 CTT"
    assert news["data"]["tag"] == tag_of(parcel)
    assert not sounds(news)
    # An Android phone's, on the quiet channel: silent even if the one it
    # replaces was swiped away.
    [news] = pixel.take()
    assert news["message"] == "Customs paid \u00b7 CTT"
    assert (news["data"]["channel"], news["data"]["importance"]) == (
        QUIET_CHANNEL,
        "low",
    )
    assert not sounds(news)


@pytest.mark.parametrize(
    "first",
    [CustomsDue(payment=True), CustomsDue()],
    ids=["after a request", "after a hold that asked nothing"],
)
async def test_a_hold_with_nothing_due_from_you_says_so(
    env: Env, hass: HomeAssistant, first: CustomsDue
) -> None:
    """A later notice that the sender paid (DDP) says nothing is due, not "paid".

    On the parcel's activity, the persistent notification and, quietly, an
    iPad's notification of the hold, whether it asked to pay or not.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on(), merchant="AliExpress", carrier="ctt")
    await env.start()
    await env.goto(at(9))
    env.token(iphone, tag_of(parcel))
    [origin] = parcel.origins
    for minute, customs in (
        (10, first),
        (20, CustomsDue(settled=True, nothing_due=True)),
    ):
        parcel.events.append(
            ParcelEvent(
                time=at(9, minute),
                source=Source.PARSER,
                origin=origin,
                status=S.EXCEPTION,
                kind=MailKind.CUSTOMS,
                customs=customs,
            )
        )
        parcel.touch(at(9, minute))
        iphone.take()
        ipad.take()
        await env.goto(at(9, minute))
        env.changed()
        await env.settle()
    [update] = iphone.take()
    assert update["message"] == "No customs to pay \u00b7 CTT"
    shown = persistent(hass) or ""
    assert "No customs to pay" in shown
    assert "Customs paid" not in shown
    [news] = ipad.take()
    assert news["message"] == "No customs to pay \u00b7 CTT"
    assert news["data"]["tag"] == tag_of(parcel)
    assert not sounds(news)


async def test_a_typical_last_day_to_pay_says_so(env: Env, hass: HomeAssistant) -> None:
    """CTT's notice gave no day: its typical one, 20 days on, is marked.

    In the activity, the notifications and the persistent notification.
    """
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on(), merchant="AliExpress", carrier="ctt")
    await env.start()
    await env.goto(at(9, 10))
    iphone.take()
    ipad.take()
    [origin] = parcel.origins
    parcel.events.append(
        ParcelEvent(
            time=at(9, 10),
            source=Source.PARSER,
            origin=origin,
            status=S.EXCEPTION,
            kind=MailKind.CUSTOMS,
            customs=CustomsDue(payment=True, amount="6.75", currency="EUR"),
        )
    )
    parcel.touch(at(9, 10))
    env.changed()
    await env.settle()
    text = "Pay customs by Wed 8 Jul (typical) \u00b7 \u20ac6.75 \u00b7 CTT"
    [update] = iphone.take()
    assert update["message"] == text
    assert summary(ipad.take()) == [(tag_of(parcel), text)]
    assert "Pay customs by Wed 8 Jul (typical) \u00b7 \u20ac6.75" in (
        persistent(hass) or ""
    )
