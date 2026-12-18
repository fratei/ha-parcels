"""Tests for the alerts of parcels that need attention."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass
from datetime import timedelta
import json
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
import pytest

from custom_components.parcels.alerts import STATE_KEY, TAG_PREFIX, AttentionAlerts
from custom_components.parcels.attention import concerns
from custom_components.parcels.const import (
    CONF_ATTENTION_ALERTS,
    CONF_MUTED_SHOPS,
    SIGNAL_DATA_UPDATED,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.dedup import update_parcel
from custom_components.parcels.models import Parcel, ParcelEvent, Source
from custom_components.parcels.notifier import Notifier, sounds
from custom_components.parcels.workdays import WorkingDays

from .test_buttons import add_buttons, amazon_parcel, titles
from .test_notifier import ALEX, DAY, SAM, Env, Phone, at, on, window

S = ParcelStatus
YESTERDAY = DAY - timedelta(days=1)


@dataclass
class World:
    """Alex's iPhone and Pixel, Sam's iPhone, the notifier and the alerts."""

    env: Env
    notifier: Notifier
    alerts: AttentionAlerts
    alex: Phone
    pixel: Phone
    sam: Phone
    updates: list[None]

    def take(self) -> list[list[dict[str, Any]]]:
        """Return the alerts each phone got: not the Live Activities."""
        return [
            [
                payload
                for payload in phone.take_all()
                if str(payload.get("data", {}).get("tag", "")).startswith(TAG_PREFIX)
            ]
            for phone in (self.alex, self.pixel, self.sam)
        ]

    def token(self, parcel: Parcel) -> str:
        """Return the token of a parcel's alert."""
        return self.env.host.data.engine[STATE_KEY][parcel.id]["token"]

    async def changed(self) -> None:
        """Tell the alerts the parcels changed, and let the debouncer run."""
        self.alerts.async_parcels_changed()
        await self.env.settle()


NOTHING: list[list[dict[str, Any]]] = [[], [], []]


def alert(
    world: World, parcel: Parcel, title: str, message: str, kind: str = "iphone"
) -> dict[str, Any]:
    """Return an alert as a device's notify service gets it."""
    url = f"/dashboard-parcels/week?parcel={parcel.id}"
    data: dict[str, Any] = {"tag": f"{TAG_PREFIX}{world.token(parcel)}"}
    if kind == "android":
        data |= {
            "clickAction": url,
            "notification_icon": "mdi:truck-alert-outline",
            "color": "#FFA600",
        }
    else:
        data["url"] = url
    return {"title": title, "message": message, "data": data}


def taken_off(world: World, parcel: Parcel) -> dict[str, Any]:
    """Return the call that takes a parcel's alert off a device."""
    return {
        "message": "clear_notification",
        "data": {"tag": f"{TAG_PREFIX}{world.token(parcel)}"},
    }


async def make_world(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, **options: Any
) -> World:
    """Start at 07:00 on Thursday 18 June 2026 in Lisbon."""
    await hass.config.async_set_time_zone("Europe/Lisbon")
    freezer.move_to(at(7))
    env = Env(hass, freezer)
    env.hub(**{CONF_ATTENTION_ALERTS: True, **options})
    alex = env.phone("Alex iPhone", ALEX)
    pixel = env.phone("Alex Pixel", ALEX, "android")
    sam = env.phone("Sam iPhone", SAM)
    notifier = await env.start()
    host: Any = env.host
    host.notifier = notifier
    host.workdays = WorkingDays(hass)
    assert env.entry is not None
    alerts = AttentionAlerts(hass, env.entry, host)
    updates: list[None] = []

    @callback
    def updated() -> None:
        updates.append(None)

    async_dispatcher_connect(hass, SIGNAL_DATA_UPDATED, updated)
    await alerts.async_start()
    await hass.async_block_till_done()
    return World(env, notifier, alerts, alex, pixel, sam, updates)


@pytest.fixture
async def world(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> AsyncGenerator[World]:
    """Return the world with alerts on."""
    found = await make_world(hass, freezer)
    yield found
    await found.alerts.async_stop()
    await found.notifier.async_stop()


async def test_late_parcel_alert_once_from_the_start_time(world: World) -> None:
    """A parcel expected yesterday: one alert at 08:00 on every phone."""
    parcel = world.env.parcel(eta=on(YESTERDAY), when=at(9, day=YESTERDAY))
    await world.changed()
    assert world.take() == NOTHING

    await world.env.goto(at(8))
    message = "Amazon was expected yesterday and hasn't arrived."
    assert world.take() == [
        [alert(world, parcel, "Parcel late", message)],
        [alert(world, parcel, "Parcel late", message, "android")],
        [alert(world, parcel, "Parcel late", message)],
    ]

    await world.changed()
    await world.env.goto(at(12))
    assert world.take() == NOTHING


async def test_alert_taken_off_once_the_parcel_needs_nothing(world: World) -> None:
    """Delivered, the late parcel's alert leaves the phones."""
    parcel = world.env.parcel(eta=on(YESTERDAY), when=at(9, day=YESTERDAY))
    await world.changed()
    await world.env.goto(at(8))
    world.take()

    world.env.change(parcel, S.DELIVERED)
    await world.changed()

    off = taken_off(world, parcel)
    assert world.take() == [[off], [off], [off]]
    assert world.env.host.data.engine[STATE_KEY][parcel.id]["cleared"] is True


async def test_missed_window_alert_and_page_update(world: World) -> None:
    """Half an hour after its window ends, the page hears of it, then the phones.

    At midnight the parcel is late for that day: nothing new to tell.
    """
    parcel = world.env.parcel(eta=window(13, 14), when=at(7))
    await world.changed()
    await world.env.goto(at(14, 29))
    world.take()
    updates = len(world.updates)

    await world.env.goto(at(14, 30))

    assert len(world.updates) == updates + 1
    message = "Amazon was expected today between 13:00 and 14:00 and hasn't arrived."
    assert world.take()[0] == [alert(world, parcel, "Delivery window missed", message)]

    await world.env.goto(at(8, day=DAY + timedelta(days=1)))
    await world.changed()
    assert world.take() == NOTHING


@pytest.mark.parametrize("when", [15, 8], ids=["sent-then", "out-since-08"])
async def test_no_alert_for_a_window_that_ended_before_its_news(
    world: World, when: int
) -> None:
    """An e-mail sent at 15:00 says the parcel is out for delivery from 13:00 to 14:00.

    It starts the Live Activity: an alert would sound a second time. The
    page still shows the window as missed; the next day, the parcel is late.
    """
    parcel = world.env.parcel(when=at(9, day=YESTERDAY))
    await world.changed()
    await world.env.goto(at(14, 59))
    world.take()

    world.env.change(
        parcel, S.OUT_FOR_DELIVERY, eta=window(13, 14), when=at(when), sent=at(15)
    )
    await world.changed()
    await world.env.goto(at(16))

    assert world.take() == NOTHING
    found = concerns(parcel, at(16), world.env.host.workdays)
    assert [(concern.reason, concern.alert) for concern in found] == [
        ("window_missed", False)
    ]

    await world.env.goto(at(8, day=DAY + timedelta(days=1)))
    await world.changed()
    message = "Amazon was expected yesterday and hasn't arrived."
    assert world.take()[0] == [alert(world, parcel, "Parcel late", message)]


async def test_a_muted_shop_alerts_no_one(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A muted shop's late parcel isn't alerted; the page still counts it."""
    world = await make_world(hass, freezer, **{CONF_MUTED_SHOPS: ["Amazon"]})
    try:
        world.env.parcel(eta=on(YESTERDAY), when=at(9, day=YESTERDAY))
        await world.changed()
        await world.env.goto(at(8))
        await world.changed()

        assert world.take() == NOTHING
        assert world.alerts.diagnostics()["needing_attention"]["late"] == 1
    finally:
        await world.alerts.async_stop()
        await world.notifier.async_stop()


async def test_private_parcel_alerts_its_owners_only(world: World) -> None:
    """Alex's private parcel alerts Alex's phones, not Sam's."""
    parcel = world.env.parcel(
        eta=on(YESTERDAY), when=at(9, day=YESTERDAY), private=True, owners=(ALEX,)
    )
    await world.changed()
    await world.env.goto(at(8))

    message = "Amazon was expected yesterday and hasn't arrived."
    assert world.take() == [
        [alert(world, parcel, "Parcel late", message)],
        [alert(world, parcel, "Parcel late", message, "android")],
        [],
    ]


async def test_a_parcel_made_private_takes_its_alert_off_other_phones(
    world: World,
) -> None:
    """Made private, a late parcel's alert leaves the phones of people who
    aren't its owners, once; its owner's keep it (#33)."""
    parcel = world.env.parcel(
        eta=on(YESTERDAY), when=at(9, day=YESTERDAY), owners=(ALEX,)
    )
    await world.changed()
    await world.env.goto(at(8))
    message = "Amazon was expected yesterday and hasn't arrived."
    assert world.take() == [
        [alert(world, parcel, "Parcel late", message)],
        [alert(world, parcel, "Parcel late", message, "android")],
        [alert(world, parcel, "Parcel late", message)],
    ]

    update_parcel(world.env.host.data, parcel.id, {"private": True}, at(8, 30))
    await world.changed()
    assert world.take() == [[], [], [taken_off(world, parcel)]]
    await world.changed()
    assert world.take() == NOTHING


async def test_delay_notice_alert(world: World) -> None:
    """A delay notice with a new date says when it's now expected."""
    await world.env.goto(at(9))
    parcel = world.env.parcel(when=at(8))
    parcel.events.append(
        ParcelEvent(
            time=at(9),
            source=Source.PARSER,
            status=S.IN_TRANSIT,
            kind=MailKind.DELAYED,
            eta=on(DAY + timedelta(days=1)),
        )
    )
    parcel.touch(at(9))
    await world.changed()

    assert world.take()[0] == [
        alert(
            world,
            parcel,
            "Parcel delayed",
            "Amazon is delayed. It's now expected tomorrow.",
        )
    ]


async def test_a_delay_after_quiet_hours_end_keeps_its_sound(world: World) -> None:
    """As quiet hours end, only what they held comes quietly after an alert.

    A delay notice that came after they ended alerts; one that came during
    them, read only then, comes quietly.
    """
    world.env.parcel(eta=on(YESTERDAY), when=at(9, day=YESTERDAY))
    fresh = world.env.parcel(merchant="Zalando", when=at(7))
    held = world.env.parcel(merchant="IKEA", when=at(7))
    await world.changed()
    await world.env.goto(at(8))
    assert [len(alerts) for alerts in world.take()] == [1, 1, 1]

    await world.env.goto(at(8) + timedelta(seconds=40))
    for parcel, moment in ((fresh, at(8) + timedelta(seconds=40)), (held, at(7, 50))):
        parcel.events.append(
            ParcelEvent(
                time=moment,
                source=Source.PARSER,
                status=S.IN_TRANSIT,
                kind=MailKind.DELAYED,
            )
        )
        parcel.touch(moment)
    await world.changed()
    for alerts in world.take():
        assert {alert["message"]: sounds(alert) for alert in alerts} == {
            "Zalando is delayed.": True,
            "IKEA is delayed.": False,
        }


async def test_delay_notice_without_a_date_alert(world: World) -> None:
    """A delay notice without a new date says no day: the one before is put off."""
    await world.env.goto(at(9))
    parcel = world.env.parcel(eta=on(DAY + timedelta(days=1)), when=at(8))
    parcel.events.append(
        ParcelEvent(
            time=at(9), source=Source.PARSER, status=S.IN_TRANSIT, kind=MailKind.DELAYED
        )
    )
    parcel.touch(at(9))
    await world.changed()

    assert parcel.state.eta == on(DAY + timedelta(days=1))
    assert world.take()[0] == [
        alert(world, parcel, "Parcel delayed", "Amazon is delayed.")
    ]


async def test_no_delay_alert_for_a_parcel_out_for_delivery_that_day(
    world: World,
) -> None:
    """Out for delivery, the step back told of the delay: no second sound.

    The delay without a new date puts off the time window.
    """
    await world.env.goto(at(9))
    parcel = world.env.parcel(S.OUT_FOR_DELIVERY, eta=window(13, 14), when=at(9))
    await world.changed()
    await world.env.goto(at(11))
    parcel.events.append(
        ParcelEvent(
            time=at(11),
            source=Source.PARSER,
            status=S.IN_TRANSIT,
            kind=MailKind.DELAYED,
        )
    )
    parcel.touch(at(11))
    await world.changed()

    assert parcel.state.status is S.IN_TRANSIT
    assert parcel.state.eta == on()
    assert world.take() == NOTHING
    found = concerns(parcel, at(11, 1), world.env.host.workdays)
    assert [(concern.reason, concern.alert) for concern in found] == [
        ("delayed", False)
    ]


async def test_no_alert_for_a_window_first_seen_once_it_had_ended(
    world: World,
) -> None:
    """An e-mail sent at 09:00 but read at 15:00, as when Home Assistant was off.

    Its Live Activity starts as it's read: the alert would sound a second time.
    """
    await world.env.goto(at(15))
    parcel = world.env.parcel(S.OUT_FOR_DELIVERY, eta=window(13, 14), when=at(9))
    await world.changed()
    await world.env.goto(at(16))

    assert world.take() == NOTHING
    found = concerns(parcel, at(16), world.env.host.workdays)
    assert [(concern.reason, concern.alert) for concern in found] == [
        ("window_missed", True)
    ]


async def test_a_window_seen_before_it_ended_is_alerted_after_a_restart(
    world: World,
) -> None:
    """Home Assistant was off as the window ended: the alert comes as it starts."""
    parcel = world.env.parcel(eta=window(13, 14), when=at(7))
    await world.changed()
    await world.env.goto(at(13, 30))
    await world.alerts.async_stop()
    world.env.host.data.engine = json.loads(json.dumps(world.env.host.data.engine))

    await world.env.goto(at(15))
    assert world.env.entry is not None
    world.alerts = AttentionAlerts(world.env.hass, world.env.entry, world.env.host)  # type: ignore[arg-type]
    await world.alerts.async_start()
    await world.env.hass.async_block_till_done()

    message = "Amazon was expected today between 13:00 and 14:00 and hasn't arrived."
    assert world.take()[0] == [alert(world, parcel, "Delivery window missed", message)]


async def test_stuck_parcel_alert(world: World) -> None:
    """No news from DPD's tracking for four working days."""
    parcel = world.env.parcel(when=at(18, day=DAY - timedelta(days=7)))
    [origin] = parcel.origins.values()
    origin.label = "dpd.pt"
    parcel.touch(at(7))
    await world.changed()
    await world.env.goto(at(8))

    message = "No news from DPD about Amazon for 4 working days."
    assert world.take()[0] == [alert(world, parcel, "No news of a parcel", message)]


async def test_old_news_isnt_alerted(world: World) -> None:
    """A parcel late for a week was news long ago."""
    world.env.parcel(
        eta=on(DAY - timedelta(days=7)), when=at(9, day=DAY - timedelta(days=8))
    )
    await world.changed()
    await world.env.goto(at(8))

    assert world.take() == NOTHING


async def test_nothing_while_phone_notifications_are_off(world: World) -> None:
    """With phone notifications off, alerts wait until they're on again."""
    await world.notifier.async_set_live_activities(False)
    parcel = world.env.parcel(eta=on(YESTERDAY), when=at(9, day=YESTERDAY))
    await world.env.goto(at(8))
    await world.changed()
    assert world.take() == NOTHING

    await world.notifier.async_set_live_activities(True)
    await world.changed()
    assert world.take()[0] == [
        alert(
            world,
            parcel,
            "Parcel late",
            "Amazon was expected yesterday and hasn't arrived.",
        )
    ]


async def test_alerts_off_by_default(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Without the option, no alert; the page still hears of a missed window."""
    found = await make_world(hass, freezer, **{CONF_ATTENTION_ALERTS: False})
    try:
        found.env.parcel(eta=on(YESTERDAY), when=at(9, day=YESTERDAY))
        found.env.parcel(eta=window(13, 14), when=at(7))
        await found.changed()
        updates = len(found.updates)

        await found.env.goto(at(14, 30))

        assert found.take() == NOTHING
        assert len(found.updates) == updates + 1
        assert found.alerts.diagnostics() == {
            "enabled": False,
            "needing_attention": {
                "window_missed": 1,
                "late": 1,
                "stuck": 0,
                "delayed": 0,
            },
            "sent": 0,
            "cleared": 0,
        }
    finally:
        await found.alerts.async_stop()
        await found.notifier.async_stop()


async def test_alerts_have_buttons(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A late parcel's alert offers to mark it delivered, manage it or open
    its order; a delay's, to manage it, open its order or say it isn't
    for the home.

    Open order goes to administrators only, as the parcel has no owner.
    """
    world = await make_world(hass, freezer)
    buttons = await add_buttons(world.env)
    try:
        amazon_parcel(world.env, eta=on(YESTERDAY), when=at(9, day=YESTERDAY))
        await world.changed()
        await world.env.goto(at(8))
        [[alex], [pixel], [sam]] = world.take()
        assert (
            titles(alex)
            == titles(pixel)
            == [
                "Mark delivered",
                "Manage delivery",
                "Open order",
            ]
        )
        assert titles(sam) == ["Mark delivered", "Manage delivery"]

        await world.env.goto(at(9))
        delayed = amazon_parcel(
            world.env, when=at(8), number=1, order="405-7654321-7654321"
        )
        delayed.events.append(
            ParcelEvent(
                time=at(9),
                source=Source.PARSER,
                status=S.IN_TRANSIT,
                kind=MailKind.DELAYED,
                eta=on(DAY + timedelta(days=1)),
            )
        )
        delayed.touch(at(9))
        await world.changed()
        [[alex], _, _] = world.take()
        assert alex["title"] == "Parcel delayed"
        assert titles(alex) == ["Manage delivery", "Open order", "Not mine"]
    finally:
        await buttons.async_stop()
        await world.alerts.async_stop()
        await world.notifier.async_stop()
