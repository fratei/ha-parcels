"""Tests for the reminders of the last day to collect a parcel and to pay customs."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import json
import logging
from types import SimpleNamespace
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import async_capture_events

from custom_components.parcels.assist import spoken_answer
from custom_components.parcels.const import (
    CONF_DEADLINE_REMINDERS,
    CONF_HEADS_UP,
    CONF_MUTED_SHOPS,
    CONF_MUTED_STATUSES,
    CONF_QUIET_END,
    CONF_QUIET_START,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.deadlines import (
    CUSTOMS_TAG,
    PICKUP_TAG,
    SETTLE_WAIT,
    STATE_KEY,
    DeadlineReminders,
)
from custom_components.parcels.dedup import update_parcel
from custom_components.parcels.deliveries import DAY_UPCOMING, answer, answer_json
from custom_components.parcels.feed import calendar_text
from custom_components.parcels.interruptions import marked_time_sensitive
from custom_components.parcels.links import CTT_CUSTOMS_PORTAL
from custom_components.parcels.models import Parcel, ParcelEvent, Source
from custom_components.parcels.notices import ParcelNotices
from custom_components.parcels.notifier import Notifier, sounds
from custom_components.parcels.parsers.base import CustomsDue
from custom_components.parcels.views import SYSTEM_VIEWER, parcel_json

from .test_buttons import add_buttons, button, titles
from .test_notifier import (
    ALEX,
    DAY,
    SAM,
    URGENT,
    URGENT_ANDROID,
    Env,
    Phone,
    at,
    logged,
    on,
    tag_of,
)

S = ParcelStatus
LOCKER = "Cacifo InPost LIS01M, Rua Exemplo 1, 1000-001 Lisboa"
COUNTER = "Loja CTT Exemplo, Rua Exemplo 2, 1000-002 Lisboa"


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
        """Tell the notifier and the reminders the parcels changed, and wait.

        The reminders go after the devices' own news of the change.
        """
        self.env.changed()
        self.reminders.async_parcels_changed()
        await self.env.settle()
        await self.env.settle()

    async def goto(self, moment: datetime) -> None:
        """Move the clock, and past the wait for the devices' own news."""
        await self.env.goto(moment)
        await self.env.goto(moment + SETTLE_WAIT)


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


def reminders_in(payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return a device's reminders among all it got."""
    return [
        payload
        for payload in payloads
        if str(payload.get("data", {}).get("tag", "")).startswith(
            (PICKUP_TAG, CUSTOMS_TAG)
        )
    ]


def alerts(payloads: list[dict[str, Any]]) -> int:
    """Return how many of a device's pushes alerted it."""
    return sum(sounds(payload) for payload in payloads)


def waiting_since(world: World, merchant: str, last: date) -> Parcel:
    """Add a parcel ready at the InPost locker 3 days ago, until ``last``."""
    parcel = world.env.parcel(
        S.READY_FOR_PICKUP,
        merchant=merchant,
        carrier="inpost",
        pickup_point=LOCKER,
        when=at(10, 0, DAY - timedelta(days=3)),
    )
    parcel.events[0].collect_by = last
    parcel.touch(dt_util.utcnow())
    return parcel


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


async def test_a_parcel_made_private_takes_its_customs_notice_off_other_phones(
    world: World,
) -> None:
    """Made private, a parcel's "Pay customs", which names its shop and the
    amount, leaves the phones of people who aren't its owners, once (#33)."""
    parcel = world.env.parcel(merchant="AliExpress", carrier="ctt", owners=(ALEX,))
    await world.changed()
    world.take()
    hold(world, parcel, CustomsDue(payment=True, amount="6.75", currency="EUR"), at(10))
    await world.goto(at(10))
    await world.changed()
    for payloads in world.take():
        assert [payload["title"] for payload in payloads] == ["Pay customs"]

    update_parcel(world.env.host.data, parcel.id, {"private": True}, at(10, 30))
    await world.changed()
    cleared = {
        "message": "clear_notification",
        "data": {"tag": tag(CUSTOMS_TAG, parcel)},
    }
    assert world.take() == [[], [], [cleared]]
    await world.changed()
    assert world.take() == NOTHING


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
    day the notice comes. Its payment page carries the notice's token, so
    Pay customs opens the parcel's details, where the page is: the token
    stays off the phones.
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
        [payload] = payloads
        assert button(payload, "Pay customs")["uri"] == world.notifier.parcel_url(
            parcel.id
        )
        assert "del.dhl.com" not in json.dumps(payload)
    for hour in (19, 23):
        await world.goto(at(hour))
    await world.goto(at(8, 0, DAY + timedelta(days=1)))
    assert world.take() == NOTHING


async def test_a_payment_token_stays_on_the_page(
    world: World, hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """DHL's payment page carries its notice's token, which may change the delivery.

    Like a PIN, it's stored only with the parcel, for its details on the
    Parcels page: never in the pushes, the logs, the reminders' and the
    notifier's state, the diagnostics, get_deliveries, Assist, the LLM tool
    or the calendar feed.
    """
    caplog.set_level(logging.DEBUG)
    events = async_capture_events(hass, MATCH_ALL)
    token = "TEST7731"
    url = f"https://del.dhl.com/PT/p/5830271941?token={token}"
    parcel = world.env.parcel(merchant="Loja Exemplo", carrier="dhl")
    due = CustomsDue(
        payment=True,
        amount="23.85",
        currency="EUR",
        pay_by=DAY + timedelta(days=4),
        url=url,
    )
    hold(world, parcel, due, at(10))
    await world.goto(at(10))
    await world.changed()
    # As the hold is learned of, and at the start time 2 days before the last day.
    for moment in (at(10, 1), at(8, 0, DAY + timedelta(days=2))):
        await world.goto(moment)
        sent = [payload for payloads in world.take() for payload in payloads]
        assert len(sent) == 3
        for payload in sent:
            assert button(payload, "Pay customs")["uri"] == world.notifier.parcel_url(
                parcel.id
            )
    assert parcel_json(parcel, SYSTEM_VIEWER)["pay_url"] == url

    assert events
    for event in events:
        assert token not in json.dumps(event.as_dict(), default=str)
    assert token not in logged(caplog)
    assert token not in json.dumps(world.env.host.data.engine, default=str)
    for part in (world.notifier, world.reminders):
        assert token not in json.dumps(part.diagnostics(), default=str)
    found = answer([parcel], SYSTEM_VIEWER, DAY_UPCOMING, dt_util.now())
    assert found.lines
    assert token not in json.dumps(answer_json(found, items=True), default=str)
    assert token not in spoken_answer(found, "en")
    engine: Any = SimpleNamespace(
        hass=hass, data=world.env.host.data, notifier=world.notifier, options={}
    )
    assert token not in calendar_text(
        engine, SYSTEM_VIEWER, dt_util.now(), "https://ha.example.com"
    )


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
        {"sent": ["damaged"], "shown": ["damaged"], "said": ["damaged"]},
        {
            "sent": {
                "pickup:p_1:2026-06-19:evening": 7,
                "customs:p_1": "soon",
                # A day after today can't have been: it would stay for ever.
                "customs:p_1:2099-01-01:0a1b2c3d:reminder": "2099-01-01",
            },
            "shown": {"parcels-pickup-1": {"notify": ["iphone"]}, "x": "y"},
            "said": {"parcels-pickup-1": 7, "parcels-customs-1": "much too long"},
        },
    ):
        engine[STATE_KEY] = damaged
        assert world.reminders.diagnostics() == {
            "enabled": True,
            "pickup_reminders_sent": 0,
            "customs_sent": 0,
            "showing": 0,
        }
        assert engine[STATE_KEY] == {"sent": {}, "shown": {}, "said": {}}
        await world.changed()
    engine[STATE_KEY] = {
        "sent": {"customs:p_1:2026-06-18T10:00:00+00:00:notice": "2026-06-18"},
        "shown": {"parcels-customs-1": {"mobile_app_alex_iphone": "iphone"}},
    }
    assert world.reminders.diagnostics()["customs_sent"] == 1
    assert world.reminders.diagnostics()["showing"] == 1


async def test_no_pay_customs_the_next_day_for_a_hold_the_day_told(
    world: World,
) -> None:
    """A parcel expected today is held at customs: today's news says so.

    "Pay customs" doesn't come the next morning either; its reminder, 2
    days before the last day to pay, still does.
    """
    parcel = world.env.parcel(
        eta=on(), merchant="Loja Exemplo", carrier="ups", when=at(9)
    )
    await world.goto(at(9))
    await world.changed()
    world.take()
    hold(
        world,
        parcel,
        CustomsDue(
            payment=True, amount="18.40", currency="EUR", pay_by=DAY + timedelta(days=5)
        ),
        at(11),
    )
    await world.goto(at(11))
    await world.changed()
    assert world.take() == NOTHING
    await world.goto(at(8, 0, DAY + timedelta(days=1)))
    await world.goto(at(12, 0, DAY + timedelta(days=1)))
    assert world.take() == NOTHING
    await world.goto(at(8, 0, DAY + timedelta(days=3)))
    for payloads in world.take():
        assert [payload["title"] for payload in payloads] == ["Pay customs"]


async def test_a_parcel_moved_to_another_point_has_its_reminder_replaced(
    world: World,
) -> None:
    """A parcel ready at a CTT shop until Tuesday moves to a locker until Thursday.

    The evening's reminder named the shop: it leaves the phones at once, and
    Wednesday evening's names the locker.
    """
    parcel = world.env.parcel(
        S.READY_FOR_PICKUP,
        merchant="Zalando",
        carrier="ctt",
        pickup_point="Loja CTT Areeiro",
    )
    parcel.events[0].collect_by = DAY + timedelta(days=5)
    parcel.touch(dt_util.utcnow())
    await world.changed()
    monday = DAY + timedelta(days=4)
    await world.goto(at(19, 0, monday))
    for payloads in world.take():
        [payload] = payloads
        assert "Loja CTT Areeiro" in payload["message"]

    await world.goto(at(20, 0, monday))
    [origin] = parcel.origins
    parcel.events.append(
        ParcelEvent(
            time=at(20, 0, monday),
            source=Source.PARSER,
            origin=origin,
            status=S.READY_FOR_PICKUP,
            kind=MailKind.READY_FOR_PICKUP,
            collect_by=DAY + timedelta(days=7),
        )
    )
    parcel.origins[origin].pickup_point = LOCKER
    parcel.touch(at(20, 0, monday))
    await world.changed()
    for payloads in world.take():
        assert payloads == [
            {"message": "clear_notification", "data": {"tag": tag(PICKUP_TAG, parcel)}}
        ]
    await world.goto(at(19, 0, monday + timedelta(days=2)))
    for payloads in world.take():
        [payload] = payloads
        assert payload["message"] == (
            "Your Zalando parcel waits at Cacifo InPost LIS01M until tomorrow."
        )


async def test_a_reminder_comes_quietly_after_its_parcels_own_news(
    world: World,
) -> None:
    """A parcel ready on its last day alerts each device once.

    Its news, time-sensitive, or on an iPhone its activity's start, alerts;
    "Last day to collect" then comes quietly, still saying to bring an ID.
    Another parcel's last day, which nothing told the devices of that day,
    stays time-sensitive next to an activity's start, to break through a
    Focus.
    """
    waiting_since(world, "IKEA", DAY)
    world.env.parcel(eta=on(), merchant="Decathlon")
    parcel = world.env.parcel(merchant="Zalando", carrier="ctt")
    await world.changed()
    await world.goto(at(8))
    for phone in (world.alex, world.pixel, world.sam):
        [reminder] = reminders_in(phone.take_all())
        assert reminder["title"] == "Last day to collect"
        assert sounds(reminder)
        assert marked_time_sensitive(reminder["data"])

    await world.goto(at(10))
    world.env.change(
        parcel,
        S.READY_FOR_PICKUP,
        sent=dt_util.utcnow(),
        pickup_point=COUNTER,
        collect_by=DAY,
    )
    await world.changed()
    for phone in (world.alex, world.pixel, world.sam):
        payloads = phone.take_all()
        [reminder] = reminders_in(payloads)
        assert reminder["title"] == "Last day to collect"
        assert reminder["message"] == (
            "Your Zalando parcel waits at Loja CTT Exemplo until today. Bring an ID."
        )
        assert not sounds(reminder)
        assert alerts(payloads) == 1


async def test_a_parcel_ready_after_the_heads_up_time_alerts_once(
    world: World,
) -> None:
    """Ready at 20:00, the evening before its last day: its news alerts.

    "Collect by tomorrow" comes after it, quietly.
    """
    parcel = world.env.parcel(merchant="Zalando", carrier="ctt")
    await world.changed()
    await world.goto(at(20))
    for phone in (world.alex, world.pixel, world.sam):
        phone.take_all()
    world.env.change(
        parcel,
        S.READY_FOR_PICKUP,
        sent=dt_util.utcnow(),
        pickup_point=COUNTER,
        collect_by=DAY + timedelta(days=1),
    )
    await world.changed()
    for phone in (world.alex, world.pixel, world.sam):
        payloads = phone.take_all()
        [reminder] = reminders_in(payloads)
        assert reminder["title"] == "Collect by tomorrow"
        assert not sounds(reminder)
        assert alerts(payloads) == 1


async def test_one_alert_at_the_heads_up_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The heads-up and two "Collect by tomorrow" go at 19:00: one alerts.

    The rest come quietly, on every device.
    """
    world = await make_world(hass, freezer, **{CONF_HEADS_UP: True})
    assert world.env.entry is not None
    notices = ParcelNotices(hass, world.env.entry, world.env.host)
    await notices.async_start()
    try:
        for merchant in ("Zalando", "IKEA"):
            waiting_since(world, merchant, DAY + timedelta(days=1))
        world.env.parcel(eta=on(DAY + timedelta(days=1)), merchant="Decathlon")
        await world.changed()
        await world.goto(at(18, 59))
        for phone in (world.alex, world.pixel, world.sam):
            phone.take_all()
        await world.goto(at(19))
        for phone in (world.alex, world.pixel, world.sam):
            payloads = phone.take_all()
            assert sorted(payload["title"] for payload in payloads) == [
                "Arriving tomorrow",
                "Collect by tomorrow",
                "Collect by tomorrow",
            ]
            assert alerts(payloads) == 1
    finally:
        await notices.async_stop()
        await world.reminders.async_stop()
        await world.notifier.async_stop()


async def test_pay_customs_reaches_where_a_muted_status_held_the_news(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """With "problem" muted, a hold on today's board still says Pay customs.

    The iPhones' activities show the hold, so they get nothing more; the
    Android phone, from which the muted status held the news, gets it.
    """
    world = await make_world(
        hass, freezer, **{CONF_MUTED_STATUSES: [S.EXCEPTION.value]}
    )
    try:
        parcel = world.env.parcel(eta=on(), merchant="Temu", carrier="ctt")
        await world.changed()
        await world.goto(at(8))
        for phone in (world.alex, world.sam):
            world.env.token(phone, tag_of(parcel))
        for phone in (world.alex, world.pixel, world.sam):
            phone.take_all()
        hold(
            world,
            parcel,
            CustomsDue(payment=True, amount="6.75", currency="EUR"),
            at(10),
        )
        await world.goto(at(10))
        await world.changed()
        alex, pixel, sam = (
            phone.take_all() for phone in (world.alex, world.pixel, world.sam)
        )
        for payloads in (alex, sam):
            assert reminders_in(payloads) == []
            [update] = payloads
            assert "Pay customs" in update["message"]
        [notice] = reminders_in(pixel)
        assert notice["title"] == "Pay customs"
        assert pixel == [notice]
    finally:
        await world.reminders.async_stop()
        await world.notifier.async_stop()


async def test_a_hold_after_a_problem_says_pay_customs_where_it_wasnt_told(
    world: World,
) -> None:
    """A problem at 09:00, then CTT's customs notice at 11:00, the same day.

    The problem's news told the Android phone of the problem, and the hold
    brings no news of its own: "Pay customs" goes to it, and nothing else
    does. The iPhones' activities show the hold, so they get nothing more.
    """
    parcel = world.env.parcel(eta=on(), merchant="Temu", carrier="ctt")
    await world.changed()
    await world.goto(at(8))
    for phone in (world.alex, world.sam):
        world.env.token(phone, tag_of(parcel))
    await world.goto(at(9))
    world.env.change(parcel, S.EXCEPTION)
    await world.changed()
    [news] = world.pixel.take_all()
    assert "Pay customs" not in news["message"]
    for phone in (world.alex, world.sam):
        phone.take_all()

    hold(
        world,
        parcel,
        CustomsDue(payment=True, amount="6.75", currency="EUR"),
        at(11),
    )
    await world.goto(at(11))
    await world.changed()
    [notice] = world.pixel.take_all()
    assert notice["title"] == "Pay customs"
    for phone in (world.alex, world.sam):
        [update] = phone.take_all()
        assert "Pay customs" in update["message"]


async def test_a_hold_on_an_older_problem_still_gets_its_notice(world: World) -> None:
    """A problem 3 days ago, then the customs notice today: it counts from that.

    Every phone gets "Pay customs" as Parcels learns of the hold.
    """
    parcel = world.env.parcel(
        S.EXCEPTION,
        merchant="Temu",
        carrier="ctt",
        when=at(10, 0, DAY - timedelta(days=3)),
    )
    hold(
        world,
        parcel,
        CustomsDue(payment=True, amount="6.75", currency="EUR"),
        at(10),
    )
    await world.goto(at(10))
    await world.changed()
    for payloads in world.take():
        assert [payload["title"] for payload in payloads] == ["Pay customs"]


@pytest.mark.parametrize(("carrier", "amount"), [("ctt", "6.75"), ("ups", "18.40")])
async def test_a_request_after_held_at_customs_says_pay_customs(
    world: World, carrier: str, amount: str
) -> None:
    """Held at customs at 10:00, asked to pay at 11:00, the same day.

    The Android phone heard only that it's held, which asks for nothing:
    "Pay customs" goes to it as the request comes, also for UPS, which
    gives no last day to pay and so no reminder. The iPhones' activities
    show the request.
    """
    parcel = world.env.parcel(eta=on(), merchant="Temu", carrier=carrier)
    await world.changed()
    await world.goto(at(8))
    for phone in (world.alex, world.sam):
        world.env.token(phone, tag_of(parcel))
    hold(world, parcel, CustomsDue(), at(10))
    await world.goto(at(10))
    await world.changed()
    [news] = world.pixel.take_all()
    assert "Held at customs" in news["message"]
    for phone in (world.alex, world.sam):
        phone.take_all()

    hold(
        world,
        parcel,
        CustomsDue(payment=True, amount=amount, currency="EUR"),
        at(11),
    )
    await world.goto(at(11))
    await world.changed()
    [notice] = world.pixel.take_all()
    assert notice["title"] == "Pay customs"
    for phone in (world.alex, world.sam):
        [update] = phone.take_all()
        assert "Pay customs" in update["message"]


async def test_an_amount_changed_back_is_on_the_phones_again(world: World) -> None:
    """€23.85, then €25.10, then €23.85 again the same day.

    Each change takes the request off the phones and sends the one that
    holds, also the first again.
    """
    parcel = world.env.parcel(merchant="Loja Exemplo", carrier="dhl")
    for hour, amount in ((10, "23.85"), (11, "25.10"), (12, "23.85")):
        hold(
            world,
            parcel,
            CustomsDue(payment=True, amount=amount, currency="EUR"),
            at(hour),
        )
        await world.goto(at(hour))
        await world.changed()
        for payloads in world.take():
            *cleared, notice = payloads
            assert [payload["message"] for payload in cleared] == (
                ["clear_notification"] if hour > 10 else []
            )
            assert notice["title"] == "Pay customs"
            assert f"€{amount}" in notice["message"]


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
