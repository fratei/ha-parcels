"""Tests for the reminders of the last day to collect a parcel and to pay customs."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.const import (
    CONF_DEADLINE_REMINDERS,
    CONF_MUTED_SHOPS,
    CONF_QUIET_END,
    CONF_QUIET_START,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.deadlines import (
    CUSTOMS_TAG,
    PICKUP_TAG,
    STATE_KEY,
    DeadlineReminders,
)
from custom_components.parcels.links import CTT_CUSTOMS_PORTAL
from custom_components.parcels.models import Parcel, ParcelEvent, Source
from custom_components.parcels.notifier import Notifier
from custom_components.parcels.parsers.base import CustomsDue

from .test_buttons import add_buttons, button, titles
from .test_notifier import ALEX, DAY, SAM, URGENT, URGENT_ANDROID, Env, Phone, at

S = ParcelStatus
LOCKER = "Cacifo InPost LIS01M, Rua Exemplo 1, 1000-001 Lisboa"


class Workdays:
    """Monday to Friday."""

    def is_working_day(self, day: date) -> bool:
        return day.weekday() < 5


@dataclass
class World:
    """Alex's iPhone and Pixel, Sam's iPhone, the notifier and the reminders."""

    env: Env
    notifier: Notifier
    reminders: DeadlineReminders
    alex: Phone
    pixel: Phone
    sam: Phone

    def take(self) -> list[list[dict[str, Any]]]:
        """Return the reminders each phone got: not the Live Activities."""
        return [
            [
                payload
                for payload in phone.take_all()
                if str(payload.get("data", {}).get("tag", "")).startswith(
                    (PICKUP_TAG, CUSTOMS_TAG)
                )
            ]
            for phone in (self.alex, self.pixel, self.sam)
        ]

    async def changed(self) -> None:
        """Tell the notifier and the reminders the parcels changed, and wait."""
        self.env.changed()
        self.reminders.async_parcels_changed()
        await self.env.settle()

    async def goto(self, moment: datetime) -> None:
        await self.env.goto(moment)


NOTHING: list[list[dict[str, Any]]] = [[], [], []]


async def make_world(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, **options: Any
) -> World:
    """Start at 07:00 on Thursday 18 June 2026 in Lisbon."""
    await hass.config.async_set_time_zone("Europe/Lisbon")
    freezer.move_to(at(7))
    env = Env(hass, freezer)
    env.hub(**options)
    alex = env.phone("Alex iPhone", ALEX)
    pixel = env.phone("Alex Pixel", ALEX, "android")
    sam = env.phone("Sam iPhone", SAM)
    await add_buttons(env)
    notifier = await env.start()
    host: Any = env.host
    host.notifier = notifier
    host.workdays = Workdays()
    assert env.entry is not None
    reminders = DeadlineReminders(hass, env.entry, host)
    await reminders.async_start()
    await hass.async_block_till_done()
    return World(env, notifier, reminders, alex, pixel, sam)


@pytest.fixture
async def world(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> AsyncGenerator[World]:
    """Return the world with the reminders on, as they are by default."""
    found = await make_world(hass, freezer)
    yield found
    await found.reminders.async_stop()
    await found.notifier.async_stop()


def hold(world: World, parcel: Parcel, customs: CustomsDue, when: datetime) -> None:
    """Add a carrier's customs notice to a parcel."""
    [origin] = parcel.origins
    parcel.events.append(
        ParcelEvent(
            time=when,
            source=Source.PARSER,
            origin=origin,
            status=S.EXCEPTION,
            kind=MailKind.CUSTOMS,
            customs=customs,
        )
    )
    parcel.touch(when)


def tag(prefix: str, parcel: Parcel) -> str:
    return f"{prefix}{parcel.id.removeprefix('p_')}"


async def test_pickup_reminders_the_evening_before_and_on_the_last_day(
    world: World,
) -> None:
    """An InPost locker keeps a parcel 5 days: Tuesday is its typical last day.

    "Collect by tomorrow" goes on Monday at the heads-up time, and "Last day
    to collect" on Tuesday at the start time, time-sensitive, with Picked
    up, Open tracking and Not mine. Collected, it leaves the phones.
    """
    parcel = world.env.parcel(
        S.READY_FOR_PICKUP, merchant="Zalando", carrier="inpost", pickup_point=LOCKER
    )
    await world.changed()
    assert world.take() == NOTHING

    monday = DAY + timedelta(days=4)
    await world.goto(at(18, 59, monday))
    assert world.take() == NOTHING
    await world.goto(at(19, 0, monday))
    message = (
        "Your Zalando parcel waits at Cacifo InPost LIS01M until tomorrow (typical)."
    )
    evening = world.take()
    for payloads in evening:
        [payload] = payloads
        assert payload["title"] == "Collect by tomorrow"
        assert payload["message"] == message
        assert payload["data"]["tag"] == tag(PICKUP_TAG, parcel)
        assert titles(payload)[0] == "Picked up"
        assert titles(payload)[-1] == "Not mine"
        assert "push" not in payload["data"]
        assert "priority" not in payload["data"]

    await world.goto(at(8, 0, monday + timedelta(days=1)))
    alex, pixel, sam = world.take()
    for payloads in (alex, sam):
        [payload] = payloads
        assert payload["title"] == "Last day to collect"
        assert payload["message"] == message.replace("tomorrow", "today")
        assert payload["data"]["push"] == URGENT
    [payload] = pixel
    assert payload["data"]["priority"] == URGENT_ANDROID["priority"]

    world.env.change(parcel, S.DELIVERED)
    world.reminders.async_parcels_changed()
    await world.env.settle()
    for payloads in world.take():
        assert payloads == [
            {
                "message": "clear_notification",
                "data": {"tag": tag(PICKUP_TAG, parcel)},
            }
        ]
    assert world.env.host.data.engine[STATE_KEY]["shown"] == {}


async def test_no_pickup_reminder_without_a_documented_time(world: World) -> None:
    """UPS documents no time: no last day, no reminder."""
    world.env.parcel(
        S.READY_FOR_PICKUP, carrier="ups", pickup_point="UPS Access Point Exemplo"
    )
    await world.changed()
    for day in range(1, 10):
        await world.goto(at(8, 0, DAY + timedelta(days=day)))
        await world.goto(at(19, 0, DAY + timedelta(days=day)))
    assert world.take() == NOTHING


async def test_the_emails_last_day_and_who_gets_it(world: World) -> None:
    """The e-mail's last day counts; a private parcel reminds its owner only.

    A muted shop's parcel reminds no one.
    """
    private = world.env.parcel(
        S.READY_FOR_PICKUP,
        merchant="Zalando",
        carrier="gls",
        pickup_point="Cacifo GLS Exemplo",
        owners=(SAM,),
        private=True,
    )
    private.events[0].collect_by = DAY + timedelta(days=1)
    private.touch(dt_util.utcnow())
    muted = world.env.parcel(
        S.READY_FOR_PICKUP, merchant="IKEA", carrier="inpost", pickup_point=LOCKER
    )
    muted.events[0].collect_by = DAY + timedelta(days=1)
    muted.touch(dt_util.utcnow())
    assert world.env.entry is not None
    world.env.hass.config_entries.async_update_entry(
        world.env.entry,
        options={**world.env.entry.options, CONF_MUTED_SHOPS: ["IKEA"]},
    )
    await world.changed()
    await world.goto(at(19, 0))
    alex, pixel, sam = world.take()
    assert alex == pixel == []
    [payload] = sam
    assert payload["message"] == (
        "Your Zalando parcel waits at Cacifo GLS Exemplo until tomorrow."
    )


async def test_customs_notice_reminder_and_payment(world: World) -> None:
    """CTT holds a parcel until €6.75 is paid: "Pay customs" goes at once.

    Its typical last day is 20 days on, and a reminder goes 2 days before;
    Pay customs opens CTT's portal. Paid, the parcel moves on and the
    notification leaves the phones.
    """
    parcel = world.env.parcel(merchant="AliExpress", carrier="ctt")
    await world.changed()
    world.take()
    hold(
        world,
        parcel,
        CustomsDue(payment=True, amount="6.75", currency="EUR"),
        at(10),
    )
    await world.goto(at(10))
    await world.changed()
    message = (
        "Your AliExpress parcel waits at customs: €6.75 to pay by Wed 8 Jul (typical)."
    )
    for payloads in world.take():
        [payload] = payloads
        assert payload["title"] == "Pay customs"
        assert payload["message"] == message
        assert payload["data"]["tag"] == tag(CUSTOMS_TAG, parcel)
        assert button(payload, "Pay customs")["uri"] == CTT_CUSTOMS_PORTAL
    await world.goto(at(9, 0, DAY + timedelta(days=17)))
    assert world.take() == NOTHING
    await world.goto(at(8, 0, DAY + timedelta(days=18)))
    for payloads in world.take():
        [payload] = payloads
        assert payload["title"] == "Pay customs"
        assert payload["message"] == message

    world.env.change(parcel, S.IN_TRANSIT)
    world.reminders.async_parcels_changed()
    await world.env.settle()
    for payloads in world.take():
        assert [payload["message"] for payload in payloads] == ["clear_notification"]


async def test_customs_without_a_payment_page_and_during_quiet_hours(
    world: World,
) -> None:
    """UPS documents no payment page: the notice says where to pay.

    Learned during quiet hours, it goes as they end.
    """
    parcel = world.env.parcel(merchant="Loja Exemplo", carrier="ups")
    hold(
        world,
        parcel,
        CustomsDue(payment=True, pay_by=DAY + timedelta(days=10)),
        at(23, 30),
    )
    await world.goto(at(23, 30))
    await world.changed()
    assert world.take() == NOTHING
    await world.goto(at(8, 0, DAY + timedelta(days=1)))
    for payloads in world.take():
        [payload] = payloads
        assert payload["message"] == (
            "Your Loja Exemplo parcel waits at customs until its charges are paid"
            " by Sun 28 Jun. Pay through UPS's official site or app."
        )
        assert "Pay customs" not in titles(payload)


async def test_one_pay_customs_a_day(world: World) -> None:
    """A hold learned of on the day of its reminder gets one "Pay customs".

    DHL asks for €12.40 by Saturday: its reminder is due on Thursday, the
    day the notice comes.
    """
    parcel = world.env.parcel(merchant="Loja Exemplo", carrier="dhl")
    hold(
        world,
        parcel,
        CustomsDue(
            payment=True,
            amount="12.40",
            currency="EUR",
            pay_by=DAY + timedelta(days=2),
            url="https://del.dhl.com/PT/payment/0000",
        ),
        at(10),
    )
    await world.goto(at(10))
    await world.changed()
    for payloads in world.take():
        assert [payload["title"] for payload in payloads] == ["Pay customs"]
    for hour in (19, 23):
        await world.goto(at(hour))
    await world.goto(at(8, 0, DAY + timedelta(days=1)))
    assert world.take() == NOTHING


async def test_one_pay_customs_when_quiet_hours_end_before_the_start_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Quiet hours end at 07:00, an hour before the start time.

    A hold learned of during them, due by Sunday, says so at 07:00 on
    Friday, the day of its reminder: the reminder at 08:00 says nothing
    new, so it doesn't go.
    """
    world = await make_world(
        hass,
        freezer,
        **{CONF_QUIET_START: "22:00:00", CONF_QUIET_END: "07:00:00"},
    )
    try:
        parcel = world.env.parcel(merchant="Loja Exemplo", carrier="ups")
        hold(
            world,
            parcel,
            CustomsDue(payment=True, pay_by=DAY + timedelta(days=3)),
            at(23, 30),
        )
        await world.goto(at(23, 30))
        await world.changed()
        assert world.take() == NOTHING
        friday = DAY + timedelta(days=1)
        await world.goto(at(7, 0, friday))
        for payloads in world.take():
            assert [payload["title"] for payload in payloads] == ["Pay customs"]
        await world.goto(at(8, 0, friday))
        await world.goto(at(12, 0, friday))
        assert world.take() == NOTHING
    finally:
        await world.reminders.async_stop()
        await world.notifier.async_stop()


async def test_damaged_stored_reminders_are_left_out(world: World) -> None:
    """What was sent and where, damaged in storage, is dropped, not fatal."""
    engine = world.env.host.data.engine
    for damaged in (
        "damaged",
        {"sent": ["damaged"], "shown": ["damaged"]},
        {
            "sent": {"pickup:p_1:2026-06-19:evening": 7, "customs:p_1": "soon"},
            "shown": {"parcels-pickup-1": {"notify": ["iphone"]}, "x": "y"},
        },
    ):
        engine[STATE_KEY] = damaged
        assert world.reminders.diagnostics() == {
            "enabled": True,
            "pickup_reminders_sent": 0,
            "customs_sent": 0,
            "showing": 0,
        }
        assert engine[STATE_KEY] == {"sent": {}, "shown": {}}
        await world.changed()
    engine[STATE_KEY] = {
        "sent": {"customs:p_1:2026-06-18T10:00:00+00:00:notice": "2026-06-18"},
        "shown": {"parcels-customs-1": {"mobile_app_alex_iphone": "iphone"}},
    }
    assert world.reminders.diagnostics()["customs_sent"] == 1
    assert world.reminders.diagnostics()["showing"] == 1


async def test_nothing_with_the_option_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """With the hub option off, no reminder goes."""
    world = await make_world(hass, freezer, **{CONF_DEADLINE_REMINDERS: False})
    try:
        world.env.parcel(
            S.READY_FOR_PICKUP,
            merchant="Zalando",
            carrier="inpost",
            pickup_point=LOCKER,
        )
        parcel = world.env.parcel(merchant="AliExpress", carrier="ctt")
        hold(world, parcel, CustomsDue(payment=True), at(10))
        await world.goto(at(10))
        await world.changed()
        for day in range(1, 7):
            await world.goto(at(8, 0, DAY + timedelta(days=day)))
            await world.goto(at(19, 0, DAY + timedelta(days=day)))
        assert world.take() == NOTHING
        assert world.reminders.diagnostics()["enabled"] is False
    finally:
        await world.reminders.async_stop()
        await world.notifier.async_stop()
