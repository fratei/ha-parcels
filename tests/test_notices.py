"""Tests for the heads-up the evening before a delivery."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass
from datetime import date, time, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest

from custom_components.parcels.const import (
    CONF_HEADS_UP,
    CONF_HEADS_UP_TIME,
    CONF_MUTED_CARRIERS,
    CONF_TEST_DEVICE,
    CONF_TEST_MODE,
    ParcelStatus,
)
from custom_components.parcels.dedup import merge_parcels, update_parcel
from custom_components.parcels.muting import Muting
from custom_components.parcels.notices import (
    RETURN_TAG_PREFIX,
    TAG,
    Delivery,
    ParcelNotices,
    deliveries_tomorrow,
    heads_up_message,
)
from custom_components.parcels.notifier import Notifier
from custom_components.parcels.parsers.base import Eta
from custom_components.parcels.return_window import set_return_reminder

from .test_buttons import ORDER_PAGE, add_buttons, amazon_parcel, titles
from .test_notifier import (
    ALEX,
    DAY,
    NEXT_DAY,
    PATH,
    SAM,
    Env,
    Phone,
    at,
    on,
    window,
)

S = ParcelStatus
DASH = "\u2013"


@dataclass
class World:
    """Alex's iPhone and Pixel, Sam's iPhone, the notifier and the notices."""

    env: Env
    notifier: Notifier
    notices: ParcelNotices
    alex: Phone
    pixel: Phone
    sam: Phone

    def take(self) -> list[list[str]]:
        """Return the heads-up texts each phone got."""
        return [
            [
                payload["message"]
                for payload in phone.take_all()
                if payload.get("data", {}).get("tag") == TAG
            ]
            for phone in (self.alex, self.pixel, self.sam)
        ]

    async def changed(self) -> None:
        """Tell the notices the parcels changed, and let the debouncer run."""
        self.notices.async_parcels_changed()
        await self.env.settle()


NOTHING: list[list[str]] = [[], [], []]


async def make_world(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, **options: Any
) -> World:
    """Start at 18:00 on Thursday 18 June 2026 in Lisbon, the heads-up on."""
    await hass.config.async_set_time_zone("Europe/Lisbon")
    freezer.move_to(at(18))
    env = Env(hass, freezer)
    env.hub(**{CONF_HEADS_UP: True, **options})
    alex = env.phone("Alex iPhone", ALEX)
    pixel = env.phone("Alex Pixel", ALEX, "android")
    sam = env.phone("Sam iPhone", SAM)
    notifier = await env.start()
    host: Any = env.host
    host.notifier = notifier
    assert env.entry is not None
    notices = ParcelNotices(hass, env.entry, host)
    await notices.async_start()
    await hass.async_block_till_done()
    return World(env, notifier, notices, alex, pixel, sam)


@pytest.fixture
async def world(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> AsyncGenerator[World]:
    """Return the world with the heads-up at the default time, 19:00."""
    found = await make_world(hass, freezer)
    yield found
    await found.notices.async_stop()
    await found.notifier.async_stop()


async def test_heads_up_lists_tomorrows_deliveries(world: World) -> None:
    """At 19:00 each phone hears of tomorrow's deliveries it may show.

    A range, an estimate-less parcel, a delivered one, an archived one and
    today's don't count; a private parcel counts on its owner's phones.
    """
    env = world.env
    env.parcel(eta=window(9, 12, NEXT_DAY), merchant="Zalando")
    env.parcel(eta=on(NEXT_DAY))
    env.parcel(eta=on(NEXT_DAY), carrier="ctt")
    env.parcel(eta=Eta(NEXT_DAY, NEXT_DAY + timedelta(days=1)), merchant="IKEA")
    env.parcel(merchant="Etsy")
    env.parcel(S.DELIVERED, eta=on(NEXT_DAY), merchant="Fnac")
    env.parcel(eta=on(DAY), merchant="Worten")
    archived = env.parcel(eta=on(NEXT_DAY), merchant="Decathlon")
    archived.archived = at(9)
    attempted = env.parcel(S.ATTEMPTED, merchant="Leroy Merlin")
    env.change(attempted, S.ATTEMPTED, next_attempt=NEXT_DAY)
    env.parcel(eta=on(NEXT_DAY), merchant="Secret Shop", private=True, owners=(SAM,))
    await world.changed()
    await env.goto(at(18, 59))
    assert world.take() == NOTHING

    await env.goto(at(19))
    shared = (
        f"Zalando 09:00{DASH}12:00, Amazon (2) and Leroy Merlin (next attempt)"
        " are expected tomorrow."
    )
    assert world.take() == [
        [shared],
        [shared],
        [
            f"Zalando 09:00{DASH}12:00, Amazon (2), Leroy Merlin (next attempt)"
            " and Secret Shop are expected tomorrow."
        ],
    ]


async def test_heads_up_payloads(world: World) -> None:
    """A tap opens the Parcels page; Android gets an icon and a colour."""
    world.env.parcel(eta=on(NEXT_DAY))
    await world.env.goto(at(19))

    [iphone] = world.alex.take_all()
    [android] = world.pixel.take_all()
    message = "Amazon is expected tomorrow."
    assert iphone == {
        "title": "Arriving tomorrow",
        "message": message,
        "data": {"tag": TAG, "url": PATH},
    }
    assert android == {
        "title": "Arriving tomorrow",
        "message": message,
        "data": {
            "tag": TAG,
            "clickAction": PATH,
            "notification_icon": "mdi:truck-delivery-outline",
            "color": "#039BE5",
        },
    }


async def test_heads_up_once_an_evening(world: World) -> None:
    """News after the heads-up doesn't send another; the next evening does."""
    world.env.parcel(eta=on(NEXT_DAY))
    await world.env.goto(at(19))
    assert world.take()[0] == ["Amazon is expected tomorrow."]

    await world.env.goto(at(20))
    world.env.parcel(eta=on(NEXT_DAY), merchant="Zalando")
    await world.changed()
    assert world.take() == NOTHING

    world.env.parcel(eta=on(NEXT_DAY + timedelta(days=1)), merchant="IKEA")
    await world.env.goto(at(19, day=NEXT_DAY))
    assert world.take()[0] == ["IKEA is expected tomorrow."]


async def test_heads_up_when_the_first_delivery_becomes_known(world: World) -> None:
    """With nothing for tomorrow at 19:00, the first one known later sends it.

    Not after the cut-off.
    """
    await world.env.goto(at(19))
    assert world.take() == NOTHING

    await world.env.goto(at(20))
    parcel = world.env.parcel()
    world.env.change(parcel, eta=on(NEXT_DAY))
    await world.changed()
    assert world.take()[0] == ["Amazon is expected tomorrow."]

    world.env.parcel(eta=on(NEXT_DAY + timedelta(days=1)), merchant="IKEA")
    await world.env.goto(at(22, day=NEXT_DAY) + timedelta(minutes=1))
    await world.changed()
    assert world.take() == NOTHING


async def test_heads_up_needs_the_option_and_phone_notifications(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Off by default; while phone notifications are off, nothing goes."""
    world = await make_world(hass, freezer, **{CONF_HEADS_UP: False})
    try:
        world.env.parcel(eta=on(NEXT_DAY))
        await world.env.goto(at(19))
        assert world.take() == NOTHING
        assert world.notices.diagnostics() == {
            "heads_up": False,
            "heads_up_sent_today": 0,
            "return_reminders_sent": 0,
        }

        assert world.env.entry is not None
        hass.config_entries.async_update_entry(
            world.env.entry,
            options={**world.env.entry.options, CONF_HEADS_UP: True},
        )
        await world.notifier.async_set_live_activities(False)
        await world.changed()
        assert world.take() == NOTHING

        await world.notifier.async_set_live_activities(True)
        await world.changed()
        assert world.take()[0] == ["Amazon is expected tomorrow."]
        assert world.notices.diagnostics()["heads_up_sent_today"] == 3
    finally:
        await world.notices.async_stop()
        await world.notifier.async_stop()


async def test_heads_up_time_test_mode_and_muting(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """At its own time, to the test device only, and without muted carriers."""
    world = await make_world(
        hass,
        freezer,
        **{CONF_HEADS_UP_TIME: "20:30:00", CONF_MUTED_CARRIERS: ["gls"]},
    )
    try:
        assert world.env.entry is not None
        hass.config_entries.async_update_entry(
            world.env.entry,
            options={
                **world.env.entry.options,
                CONF_TEST_MODE: True,
                CONF_TEST_DEVICE: world.sam.device_id,
            },
        )
        world.env.parcel(eta=on(NEXT_DAY), merchant="Zalando", carrier="gls")
        world.env.parcel(eta=on(NEXT_DAY))
        await world.env.goto(at(20, 29))
        assert world.take() == NOTHING

        await world.env.goto(at(20, 30))
        assert world.take() == [[], [], ["Amazon is expected tomorrow."]]
    finally:
        await world.notices.async_stop()
        await world.notifier.async_stop()


async def test_heads_up_isnt_sent_twice_after_a_restart(world: World) -> None:
    """What was sent is kept with the engine data."""
    world.env.parcel(eta=on(NEXT_DAY))
    await world.env.goto(at(19))
    assert world.take()[0] == ["Amazon is expected tomorrow."]

    await world.notices.async_stop()
    assert world.env.entry is not None
    world.notices = ParcelNotices(world.env.hass, world.env.entry, world.env.host)  # type: ignore[arg-type]
    await world.notices.async_start()
    await world.changed()
    assert world.take() == NOTHING


def test_heads_up_message_shortens_a_long_list() -> None:
    """Past four names, the rest are counted; one more is just named."""

    def delivery(name: str) -> Delivery:
        return Delivery(name, None, attempt=False, sort=time.max)

    five = [delivery(name) for name in ("A", "B", "C", "D", "E")]
    assert heads_up_message(five) == "A, B, C, D and E are expected tomorrow."
    six = [*five, delivery("F")]
    assert heads_up_message(six) == "A, B, C, D and 2 more are expected tomorrow."


def test_a_shipments_packages_count_once(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Two packages of one shipment, expected tomorrow, are one delivery."""
    env = Env(hass, freezer)
    env.hub()
    first = env.parcel(eta=on(NEXT_DAY), merchant="IKEA")
    second = env.parcel(eta=on(NEXT_DAY), merchant="IKEA")
    for parcel in (first, second):
        [origin] = parcel.origins.values()
        origin.order_numbers = ("1234567",)
    found = deliveries_tomorrow(
        env.host.data.parcels.values(), NEXT_DAY, frozenset({ALEX}), Muting()
    )
    assert [item.name for item in found] == ["IKEA"]


def returns(phone: Phone) -> list[dict[str, Any]]:
    """Return the return reminders a phone got."""
    return [
        payload
        for payload in phone.take_all()
        if str(payload.get("data", {}).get("tag", "")).startswith(RETURN_TAG_PREFIX)
    ]


async def test_return_reminder_two_days_before_the_window_closes(
    world: World,
) -> None:
    """At the start time two days before the last day, once, opening the parcel."""
    env = world.env
    parcel = env.parcel(S.DELIVERED, merchant="Zalando", when=at(10))
    set_return_reminder(env.host.data, parcel, True, at(18))
    await world.changed()

    await env.goto(at(7, 59, day=date(2026, 6, 30)))
    assert returns(world.alex) == []
    await env.goto(at(8, day=date(2026, 6, 30)))
    message = (
        "Zalando: the return window typically closes Thu 2 Jul, in 2 days;"
        " the shop's terms decide."
    )
    assert returns(world.alex) == [
        {
            "title": "Return window",
            "message": message,
            "data": {
                "tag": f"{RETURN_TAG_PREFIX}{parcel.id}",
                "url": f"{PATH}?parcel={parcel.id}",
            },
        }
    ]
    assert [payload["message"] for payload in returns(world.sam)] == [message]

    await env.goto(at(8, day=date(2026, 7, 1)))
    await world.changed()
    assert returns(world.alex) == returns(world.sam) == []


async def test_a_parcel_made_private_takes_its_return_reminder_off_other_phones(
    world: World,
) -> None:
    """Made private, a parcel's return reminder leaves the phones of people
    who aren't its owners, once; merged away, its reminder leaves every
    phone it went to (#33)."""
    env = world.env
    parcel = env.parcel(S.DELIVERED, merchant="Zalando", when=at(10), owners=(SAM,))
    other = env.parcel(S.DELIVERED, merchant="Worten", when=at(10), owners=(SAM,))
    for item in (parcel, other):
        set_return_reminder(env.host.data, item, True, at(18))
    await world.changed()
    await env.goto(at(8, day=date(2026, 6, 30)))
    assert len(returns(world.alex)) == len(returns(world.pixel)) == 2
    assert len(returns(world.sam)) == 2

    update_parcel(
        env.host.data, parcel.id, {"private": True}, at(9, day=date(2026, 6, 30))
    )
    await world.changed()
    cleared = {
        "message": "clear_notification",
        "data": {"tag": f"{RETURN_TAG_PREFIX}{parcel.id}"},
    }
    assert returns(world.alex) == returns(world.pixel) == [cleared]
    assert returns(world.sam) == []
    await world.changed()
    assert returns(world.alex) == returns(world.pixel) == returns(world.sam) == []

    merge_parcels(env.host.data, parcel.id, [other.id], at(10, day=date(2026, 6, 30)))
    await world.changed()
    gone = {
        "message": "clear_notification",
        "data": {"tag": f"{RETURN_TAG_PREFIX}{other.id}"},
    }
    assert returns(world.alex) == returns(world.pixel) == returns(world.sam) == [gone]


async def test_return_reminder_turned_on_late_comes_the_next_morning(
    world: World,
) -> None:
    """A Vinted item: the last day to report a problem, at the next start time."""
    env = world.env
    parcel = env.parcel(S.DELIVERED, merchant="Vinted", when=at(10))
    set_return_reminder(env.host.data, parcel, True, at(18))
    await world.changed()
    assert returns(world.alex) == []

    await env.goto(at(8, day=NEXT_DAY))
    assert [(item["title"], item["message"]) for item in returns(world.alex)] == [
        ("Report a problem", "Vinted: report any problem with the item by tomorrow.")
    ]


async def test_return_reminder_of_a_private_parcel_even_when_muted(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """To its owners' phones only; muting the shop doesn't stop what he asked for."""
    world = await make_world(hass, freezer, **{CONF_MUTED_CARRIERS: ["dpd"]})
    try:
        env = world.env
        parcel = env.parcel(
            S.DELIVERED, merchant="Zalando", when=at(10), private=True, owners=(SAM,)
        )
        set_return_reminder(env.host.data, parcel, True, at(18))
        await world.changed()
        await env.goto(at(8, day=date(2026, 6, 30)))

        assert returns(world.alex) == returns(world.pixel) == []
        assert len(returns(world.sam)) == 1
    finally:
        await world.notices.async_stop()
        await world.notifier.async_stop()


async def test_no_return_reminder_turned_on_on_the_last_day(world: World) -> None:
    """Turned on after the start time of the last day, it's too late for one."""
    env = world.env
    parcel = env.parcel(S.DELIVERED, merchant="Vinted", when=at(10))
    await env.goto(at(9, day=date(2026, 6, 20)))
    set_return_reminder(env.host.data, parcel, True, at(9, day=date(2026, 6, 20)))
    await world.changed()

    await env.goto(at(8, day=date(2026, 6, 21)))
    assert returns(world.alex) == []


async def test_buttons_of_a_heads_up_and_a_return_reminder(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A heads-up about one parcel has its buttons; about several, none.

    A return reminder opens the order, for administrators as the parcel has
    no owner.
    """
    world = await make_world(hass, freezer)
    buttons = await add_buttons(world.env)
    env = world.env
    try:
        amazon_parcel(env, eta=on(NEXT_DAY))
        await world.changed()
        await env.goto(at(19))
        heads_up = [
            payload
            for payload in world.alex.take_all()
            if payload["data"].get("tag") == TAG
        ]
        assert [titles(payload) for payload in heads_up] == [
            ["Manage delivery", "Open order", "Mute this shop"]
        ]
        [sams] = [
            payload
            for payload in world.sam.take_all()
            if payload["data"].get("tag") == TAG
        ]
        assert titles(sams) == ["Manage delivery"]

        amazon_parcel(
            env,
            eta=on(NEXT_DAY + timedelta(days=1)),
            number=1,
            order="405-7654321-7654321",
        )
        env.parcel(eta=on(NEXT_DAY + timedelta(days=1)), merchant="Zalando")
        await env.goto(at(19, day=NEXT_DAY))
        heads_up = [
            payload
            for payload in world.alex.take_all()
            if payload["data"].get("tag") == TAG
        ]
        assert [titles(payload) for payload in heads_up] == [[]]

        delivered = amazon_parcel(env, S.DELIVERED, when=at(10), number=1)
        set_return_reminder(env.host.data, delivered, True, at(18))
        await world.changed()
        await env.goto(at(8, day=date(2026, 7, 16)))
        [reminder] = returns(world.alex)
        assert reminder["data"]["actions"] == [
            {"action": "URI", "title": "Open order", "uri": ORDER_PAGE}
        ]
        assert "actions" not in returns(world.sam)[0]["data"]
    finally:
        await buttons.async_stop()
        await world.notices.async_stop()
        await world.notifier.async_stop()
