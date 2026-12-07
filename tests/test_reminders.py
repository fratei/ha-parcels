"""Tests for the reminders to add a tracking number that a shop didn't send.

The shop's e-mail is ``common/ubiquiti_shipped_wrapped_link.eml``: sent on
Thursday 3 December 2026 at 02:50 in Lisbon, from an authenticated shop that
isn't in the sender list, so it waits under "Needs review" until accepted.
It says the order shipped, with no tracking number, and its order page link
is wrapped by Safe Links and a click tracker.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
import dataclasses
from dataclasses import dataclass
from datetime import datetime
import json
import logging
from typing import Any
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import Context, HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockConfigEntry, MockUser

from custom_components.parcels.awaiting import awaiting_number
from custom_components.parcels.const import (
    CONF_INTERVAL_MINUTES,
    CONF_NOTIFY_PERSONS,
    CONF_TEST_DEVICE,
    CONF_TEST_MODE,
)
from custom_components.parcels.diagnostics import async_get_config_entry_diagnostics
from custom_components.parcels.engine import ParcelsEngine, get_engine
from custom_components.parcels.models import Parcel
from custom_components.parcels.parsers.base import MailMessage
from custom_components.parcels.reminders import ACTION_EVENT, ACTION_PREFIX, STATE_KEY
from custom_components.parcels.views import Viewer, parcel_json

from .common import (
    OTHER_ADDRESS,
    FakeMailClient,
    add_hub,
    add_mailbox,
    async_setup_parcels,
    async_wait_for_mail,
    load_message,
    patch_mail_clients,
)
from .test_notifier import ALEX, SAM, Env, Phone

TZ = ZoneInfo("Europe/Lisbon")
UBIQUITI = "common/ubiquiti_shipped_wrapped_link.eml"
LINK = (
    "https://eu.store.ui.com/eu/en/order/00000000-0000-4000-8000-000000000001"
    "/status?customerId=00000000-0000-4000-8000-000000000002"
)
MESSAGE = (
    "Ubiquiti Store shipped order #EU1234567 without a tracking number. "
    "Open the order page to find it, then add it here."
)
NO_LINK_MESSAGE = (
    "Ubiquiti Store shipped order #EU1234567 without a tracking number. "
    "Find it on the shop's website, then add it here."
)
TITLE = "No tracking number"
NOT_ADDED = "Tracking number not added"
NUMBER = "RR482915732PT"
ALEX_IPHONE = "mobile_app_alex_iphone"
ALEX_PIXEL = "mobile_app_alex_pixel"
PHONE_SWITCH = "switch.parcels_live_activities"
# One check a day: the clock moves without new mail checks.
DAILY = {CONF_INTERVAL_MINUTES: 24 * 60}
NOTHING: list[list[dict[str, Any]]] = [[], [], []]


def lisbon(day: int, hour: int, minute: int = 0) -> datetime:
    """Return a moment in December 2026, Lisbon time."""
    return datetime(2026, 12, day, hour, minute, tzinfo=TZ)


def unauthenticated(message: MailMessage) -> MailMessage:
    """Return an e-mail without its Authentication-Results."""
    return dataclasses.replace(
        message,
        auth=None,
        auth_headers=(),
        auth_originals=0,
        headers={
            name: value
            for name, value in message.headers.items()
            if name != "authentication-results"
        },
    )


def reminder(
    kind: str,
    token: str,
    parcel_id: str,
    *,
    title: str = TITLE,
    message: str = MESSAGE,
    link: str | None = LINK,
) -> dict[str, Any]:
    """Return a reminder as a device's notify service gets it."""
    url = f"/dashboard-parcels/week?parcel={parcel_id}"
    actions: list[dict[str, Any]] = (
        [{"action": "URI", "title": "Open order page", "uri": link}] if link else []
    )
    actions.append(
        {
            "action": f"PARCELS_ADD_NUMBER_{token}",
            "title": "Add number",
            "behavior": "textInput",
            "textInputButtonTitle": "Add",
            "textInputPlaceholder": "Tracking number",
        }
    )
    data: dict[str, Any] = {"tag": f"parcels-number-{token}", "actions": actions}
    if kind == "android":
        data |= {
            "clickAction": url,
            "notification_icon": "mdi:package-variant-closed",
            "color": "#039BE5",
        }
    else:
        data["url"] = url
    return {"title": title, "message": message, "data": data}


def taken_off(token: str) -> dict[str, Any]:
    """Return the call that takes a reminder off a device."""
    return {"message": "clear_notification", "data": {"tag": f"parcels-number-{token}"}}


@dataclass
class World:
    """Alex and Sam, their phones and mailboxes, and the clock."""

    hass: HomeAssistant
    env: Env
    alex: Phone
    pixel: Phone
    sam: Phone
    clients: tuple[FakeMailClient, FakeMailClient]
    hub: MockConfigEntry | None = None

    def take(self) -> list[list[dict[str, Any]]]:
        """Return what Alex's iPhone, Alex's Pixel and Sam's iPhone got."""
        return [self.alex.take(), self.pixel.take(), self.sam.take()]

    async def start(
        self,
        *messages: MailMessage | str,
        owner: str | None = ALEX,
        second: str | None = None,
        accept: bool = True,
        **options: Any,
    ) -> ParcelsEngine:
        """Read the e-mails into Parcels and accept those under review.

        ``second`` adds Sam's mailbox, owned by that person, with the same
        e-mails.
        """
        self.hub = add_hub(self.hass, **{CONF_NOTIFY_PERSONS: [ALEX, SAM], **options})
        add_mailbox(self.hass, owner=owner, **DAILY)
        if second is not None:
            add_mailbox(self.hass, address=OTHER_ADDRESS, owner=second, **DAILY)
        for message in messages or (UBIQUITI,):
            self.clients[0].add(message)
            if second is not None:
                self.clients[1].add(message)
        engine = await async_setup_parcels(self.hass)
        await self.env.settle()
        if accept:
            await self.accept(engine)
        return engine

    async def accept(self, engine: ParcelsEngine) -> None:
        """Accept every e-mail under review."""
        for item in list(engine.data.review.values()):
            engine.review_accept(item.id)
        await self.env.settle()

    async def switch(self, service: str) -> None:
        """Turn phone notifications on or off."""
        await self.hass.services.async_call(
            "switch", service, {ATTR_ENTITY_ID: PHONE_SWITCH}, blocking=True
        )
        await self.env.settle()

    async def reply(
        self, token: str, text: Any, *, user: str | None = "user-alex"
    ) -> None:
        """Answer a reminder's "Add number" from a phone signed in as a user."""
        self.hass.bus.async_fire(
            ACTION_EVENT,
            {"action": f"{ACTION_PREFIX}{token}", "reply_text": text},
            context=Context(user_id=user),
        )
        await self.hass.async_block_till_done()
        await self.env.settle()


@pytest.fixture
async def world(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> AsyncGenerator[World]:
    """Return the world at 03:00 on Thursday 3 December, before any mail."""
    await hass.config.async_set_time_zone("Europe/Lisbon")
    freezer.move_to(lisbon(3, 3))
    env = Env(hass, freezer)
    MockUser(id="user-alex", name="Alex").add_to_hass(hass)
    MockUser(id="user-sam", name="Sam").add_to_hass(hass)
    alex = env.phone("Alex iPhone", ALEX)
    pixel = env.phone("Alex Pixel", ALEX, "android")
    sam = env.phone("Sam iPhone", SAM)
    clients = (FakeMailClient(), FakeMailClient(address=OTHER_ADDRESS))
    with patch_mail_clients(*clients):
        yield World(hass, env, alex, pixel, sam, clients)


def only_parcel(engine: ParcelsEngine) -> Parcel:
    """Return the one parcel."""
    [parcel] = engine.data.parcels.values()
    return parcel


def records(engine: ParcelsEngine) -> dict[str, dict[str, Any]]:
    """Return the reminders sent, by origin."""
    return engine.data.engine.get(STATE_KEY, {})


def record_of(engine: ParcelsEngine, parcel: Parcel) -> dict[str, Any]:
    """Return the reminder sent for a parcel."""
    sent = records(engine)
    [origin_id] = [origin_id for origin_id in parcel.origins if origin_id in sent]
    return sent[origin_id]


async def test_reminder_once_to_the_owners_phones(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    """The morning after the shop's e-mail, the owner's phones get one reminder."""
    caplog.set_level(logging.DEBUG, logger="custom_components.parcels")
    engine = await world.start()
    parcel = only_parcel(engine)
    [origin] = parcel.origins.values()
    assert origin.order_link == LINK
    assert awaiting_number(parcel)
    assert parcel.state.owners == (ALEX,)

    for moment in (lisbon(3, 3, 1), lisbon(3, 7, 59)):
        await world.env.goto(moment)
        assert world.take() == NOTHING

    await world.env.goto(lisbon(3, 8))
    record = records(engine)[origin.id]
    token = record["token"]
    url = f"/dashboard-parcels/week?parcel={parcel.id}"
    actions = [
        {"action": "URI", "title": "Open order page", "uri": LINK},
        {
            "action": f"PARCELS_ADD_NUMBER_{token}",
            "title": "Add number",
            "behavior": "textInput",
            "textInputButtonTitle": "Add",
            "textInputPlaceholder": "Tracking number",
        },
    ]
    assert world.take() == [
        [
            {
                "title": "No tracking number",
                "message": MESSAGE,
                "data": {
                    "tag": f"parcels-number-{token}",
                    "actions": actions,
                    "url": url,
                },
            }
        ],
        [
            {
                "title": "No tracking number",
                "message": MESSAGE,
                "data": {
                    "tag": f"parcels-number-{token}",
                    "actions": actions,
                    "clickAction": url,
                    "notification_icon": "mdi:package-variant-closed",
                    "color": "#039BE5",
                },
            }
        ],
        [],
    ]
    assert record == {
        "at": record["at"],
        "token": token,
        "devices": {ALEX_IPHONE: "iphone", ALEX_PIXEL: "android"},
        "cleared": False,
    }
    assert dt_util.parse_datetime(record["at"]) == lisbon(3, 8)
    counts = {"awaiting_number": 1, "sent": 1, "cleared": 0}
    assert engine.reminders is not None
    assert engine.reminders.diagnostics() == counts
    assert world.hub is not None
    diagnostics = await async_get_config_entry_diagnostics(world.hass, world.hub)
    assert diagnostics["number_reminders"] == counts
    assert "ui.com" not in json.dumps(diagnostics, default=str)

    for moment in (lisbon(3, 21), lisbon(4, 8), lisbon(5, 8)):
        await world.env.goto(moment)
        assert world.take() == NOTHING
    assert "ui.com/eu" not in caplog.text


async def test_unauthenticated_mail_keeps_no_link(world: World) -> None:
    """Anyone can send an e-mail that fails the checks: its links aren't kept."""
    engine = await world.start(unauthenticated(load_message(UBIQUITI)), accept=False)
    [item] = engine.data.review.values()
    assert item.reason == "no_auth_header"
    assert item.order_link is None

    await world.accept(engine)
    parcel = only_parcel(engine)
    assert awaiting_number(parcel)
    assert [origin.order_link for origin in parcel.origins.values()] == [None]

    await world.env.goto(lisbon(3, 8))
    token = record_of(engine, parcel)["token"]
    assert world.take() == [
        [reminder("iphone", token, parcel.id, message=NO_LINK_MESSAGE, link=None)],
        [reminder("android", token, parcel.id, message=NO_LINK_MESSAGE, link=None)],
        [],
    ]


async def test_review_item_keeps_the_link_until_accepted(world: World) -> None:
    """An authenticated shop's e-mail under review keeps its order page."""
    engine = await world.start(accept=False)
    [item] = engine.data.review.values()
    assert item.reason == "unknown_sender"
    assert item.order_link == LINK
    assert engine.data.parcels == {}

    # Nothing is reminded while the e-mail waits for review.
    await world.env.goto(lisbon(3, 8))
    assert world.take() == NOTHING
    assert engine.reminders is not None
    assert engine.reminders.diagnostics() == {
        "awaiting_number": 0,
        "sent": 0,
        "cleared": 0,
    }

    # Accepted later that day, the reminder goes at once.
    await world.env.goto(lisbon(3, 11))
    await world.accept(engine)
    parcel = only_parcel(engine)
    token = record_of(engine, parcel)["token"]
    assert world.take() == [
        [reminder("iphone", token, parcel.id)],
        [reminder("android", token, parcel.id)],
        [],
    ]


async def test_shop_mail_with_a_number_keeps_no_link(world: World) -> None:
    """A shop's e-mail with a tracking number keeps no link and reminds nobody."""
    message = dataclasses.replace(
        load_message("shopify/shipped_en.eml"), date=lisbon(3, 2, 50)
    )
    engine = await world.start(message)
    parcel = only_parcel(engine)
    assert parcel.state.tracking_number == "1Z999AA10123456784"
    assert not awaiting_number(parcel)
    assert [origin.order_link for origin in parcel.origins.values()] == [None]

    await world.env.goto(lisbon(3, 8))
    assert world.take() == NOTHING
    assert records(engine) == {}


async def test_number_before_the_reminder(world: World) -> None:
    """A number added before the reminder is due means no reminder."""
    engine = await world.start()
    parcel = only_parcel(engine)

    await world.env.goto(lisbon(3, 7))
    engine.update(parcel.id, {"tracking_number": NUMBER})
    await world.env.settle()
    parcel = only_parcel(engine)
    assert parcel.state.tracking_number == NUMBER
    assert not awaiting_number(parcel)
    assert [origin.order_link for origin in parcel.origins.values()] == [None, None]

    for moment in (lisbon(3, 8), lisbon(4, 8)):
        await world.env.goto(moment)
        assert world.take() == NOTHING
    assert records(engine) == {}


@pytest.mark.parametrize(
    ("sent", "reminded"),
    [
        # 06:30 is less than 2 hours before the start time.
        (lisbon(3, 6, 30), lisbon(4, 8)),
        (lisbon(3, 6), lisbon(3, 8)),
        (lisbon(3, 14), lisbon(4, 8)),
        (lisbon(3, 21, 59), lisbon(4, 8)),
    ],
)
async def test_reminder_time(world: World, sent: datetime, reminded: datetime) -> None:
    """The reminder goes at the first start time at least 2 hours later."""
    world.env.freezer.move_to(sent)
    message = dataclasses.replace(load_message(UBIQUITI), date=sent)
    engine = await world.start(message)

    await world.env.goto(reminded.replace(hour=7, minute=59))
    assert world.take() == NOTHING
    await world.env.goto(reminded)
    parcel = only_parcel(engine)
    token = record_of(engine, parcel)["token"]
    assert world.take() == [
        [reminder("iphone", token, parcel.id)],
        [reminder("android", token, parcel.id)],
        [],
    ]


@pytest.mark.parametrize(
    ("now", "reminded"), [(lisbon(5, 21, 59), True), (lisbon(6, 8), False)]
)
async def test_no_reminder_for_old_mail(
    world: World, now: datetime, reminded: bool
) -> None:
    """A shop's e-mail more than 3 days old gets no reminder."""
    world.env.freezer.move_to(now)
    engine = await world.start()
    await world.env.goto(lisbon(7, 8))
    iphone, pixel, sam = world.take()
    assert (len(iphone), len(pixel), sam) == ((1, 1, []) if reminded else (0, 0, []))
    assert engine.reminders is not None
    assert engine.reminders.diagnostics() == {
        "awaiting_number": 1,
        "sent": int(reminded),
        "cleared": 0,
    }


async def test_reminder_waits_for_phone_notifications(world: World) -> None:
    """Nothing is sent while phone notifications are off."""
    engine = await world.start()
    await world.env.goto(lisbon(3, 7))
    await world.switch("turn_off")
    await world.env.goto(lisbon(3, 8))
    assert world.take() == NOTHING

    # Turned on after the cut-off: the next morning.
    await world.env.goto(lisbon(3, 22, 30))
    await world.switch("turn_on")
    assert world.take() == NOTHING
    await world.env.goto(lisbon(4, 8))
    parcel = only_parcel(engine)
    token = record_of(engine, parcel)["token"]
    assert world.take() == [
        [reminder("iphone", token, parcel.id)],
        [reminder("android", token, parcel.id)],
        [],
    ]


async def test_reminder_when_phone_notifications_come_back(world: World) -> None:
    """Turned back on during the day, the reminder due goes at once."""
    engine = await world.start()
    await world.switch("turn_off")
    await world.env.goto(lisbon(3, 8))
    assert world.take() == NOTHING

    await world.env.goto(lisbon(3, 12))
    await world.switch("turn_on")
    parcel = only_parcel(engine)
    token = record_of(engine, parcel)["token"]
    assert world.take() == [
        [reminder("iphone", token, parcel.id)],
        [reminder("android", token, parcel.id)],
        [],
    ]
    sent_at = dt_util.parse_datetime(record_of(engine, parcel)["at"])
    assert sent_at is not None
    assert lisbon(3, 12) <= sent_at < lisbon(3, 12, 1)


async def test_reminder_taken_off_when_a_number_comes(world: World) -> None:
    """Once the parcel has a number, the reminder leaves the devices."""
    engine = await world.start()
    await world.env.goto(lisbon(3, 8))
    parcel = only_parcel(engine)
    token = record_of(engine, parcel)["token"]
    world.take()

    await world.env.goto(lisbon(3, 9))
    engine.update(parcel.id, {"tracking_number": NUMBER})
    await world.env.settle()
    assert world.take() == [[taken_off(token)], [taken_off(token)], []]
    record = record_of(engine, only_parcel(engine))
    assert record["cleared"] is True
    assert engine.reminders is not None
    assert engine.reminders.diagnostics() == {
        "awaiting_number": 0,
        "sent": 1,
        "cleared": 1,
    }

    # Taken off once; not reminded again when the number goes.
    engine.update(parcel.id, {"tracking_number": None})
    await world.env.settle()
    await world.env.goto(lisbon(4, 8))
    assert world.take() == NOTHING


async def test_reply_adds_the_number(world: World) -> None:
    """A reply sets the number, as Edit does, and takes the reminder off."""
    engine = await world.start()
    await world.env.goto(lisbon(3, 8))
    parcel = only_parcel(engine)
    token = record_of(engine, parcel)["token"]
    world.take()

    await world.reply(token, "  rr 482 915\n732 pt ")
    parcel = only_parcel(engine)
    assert parcel.state.tracking_number == NUMBER
    assert parcel.state.carrier == "ctt"
    assert not awaiting_number(parcel)
    assert not any(origin.order_link for origin in parcel.origins.values())
    assert world.take() == [[taken_off(token)], [taken_off(token)], []]

    # A second reply with the same number changes nothing.
    await world.reply(token, NUMBER)
    assert only_parcel(engine).state.tracking_number == NUMBER
    assert world.take() == NOTHING


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            "NOT A NUMBER!",
            "\u201cNOT A NUMBER!\u201d isn't a tracking number Parcels can use. "
            "Check the order page and add it again.",
        ),
        (
            "   ",
            "No number came with the reply. Check the order page and add it again.",
        ),
        (
            None,
            "No number came with the reply. Check the order page and add it again.",
        ),
    ],
)
async def test_reply_without_a_valid_number(
    world: World, text: str | None, message: str
) -> None:
    """A reply that sets no number gets a short notification back."""
    engine = await world.start()
    await world.env.goto(lisbon(3, 8))
    parcel = only_parcel(engine)
    token = record_of(engine, parcel)["token"]
    world.take()

    await world.reply(token, text)
    parcel = only_parcel(engine)
    assert parcel.state.tracking_number is None
    assert awaiting_number(parcel)
    assert world.take() == [
        [reminder("iphone", token, parcel.id, title=NOT_ADDED, message=message)],
        [reminder("android", token, parcel.id, title=NOT_ADDED, message=message)],
        [],
    ]

    # The user may try again.
    await world.reply(token, NUMBER)
    assert only_parcel(engine).state.tracking_number == NUMBER


async def test_long_reply_is_shortened(world: World) -> None:
    """The reply quoted back is shortened."""
    engine = await world.start()
    await world.env.goto(lisbon(3, 8))
    token = record_of(engine, only_parcel(engine))["token"]
    world.take()

    await world.reply(token, "where is my parcel " * 30)
    [[sent], _, _] = world.take()
    assert sent["message"] == (
        "\u201cwhere is my parcel where is my parcel w\u2026\u201d isn't a tracking "
        "number Parcels can use. Check the order page and add it again."
    )


@pytest.mark.parametrize(
    ("action", "user"),
    [
        ("PARCELS_ADD_NUMBER_{token}", None),
        ("PARCELS_ADD_NUMBER_0123456789abcdef", "user-alex"),
        ("PARCELS_ADD_NUMBER_", "user-alex"),
        ("OTHER_ACTION", "user-alex"),
    ],
    ids=["no_user", "unknown_token", "no_token", "other_action"],
)
async def test_replies_ignored(world: World, action: str, user: str | None) -> None:
    """Only a phone's reply to a reminder Parcels sent counts."""
    engine = await world.start()
    await world.env.goto(lisbon(3, 8))
    token = record_of(engine, only_parcel(engine))["token"]
    world.take()

    world.hass.bus.async_fire(
        ACTION_EVENT,
        {"action": action.format(token=token), "reply_text": NUMBER},
        context=Context(user_id=user),
    )
    await world.hass.async_block_till_done()
    await world.env.settle()
    assert only_parcel(engine).state.tracking_number is None
    assert world.take() == NOTHING


async def test_reply_joins_the_parcel_with_that_number(world: World) -> None:
    """A number another parcel has joins the two, as Edit does."""
    engine = await world.start()
    other_id = engine.add_parcel(NUMBER, owners=[ALEX])
    await world.env.goto(lisbon(3, 8))
    shop = next(p for p in engine.data.parcels.values() if p.id != other_id)
    token = record_of(engine, shop)["token"]
    world.take()

    await world.reply(token, NUMBER)
    parcel = only_parcel(engine)
    assert parcel.state.tracking_number == NUMBER
    assert parcel.state.merchant == "Ubiquiti Store"
    assert any(origin.id.startswith("msg:") for origin in parcel.origins.values())
    assert sum(origin.id.startswith("man:") for origin in parcel.origins.values()) >= 1
    assert world.take() == [[taken_off(token)], [taken_off(token)], []]


async def test_reply_cannot_reach_a_private_parcel(world: World) -> None:
    """A number of someone else's private parcel is refused, as Edit does."""
    engine = await world.start()
    private_id = engine.add_parcel(NUMBER, private=True, owners=[SAM])
    await world.env.goto(lisbon(3, 8))
    shop = next(p for p in engine.data.parcels.values() if p.id != private_id)
    token = record_of(engine, shop)["token"]
    world.take()

    await world.reply(token, NUMBER)
    assert len(engine.data.parcels) == 2
    shop = engine.data.parcels[shop.id]
    assert shop.state.tracking_number is None
    assert awaiting_number(shop)
    message = (
        f"\u201c{NUMBER}\u201d isn't a tracking number Parcels can use. "
        "Check the order page and add it again."
    )
    assert world.take() == [
        [reminder("iphone", token, shop.id, title=NOT_ADDED, message=message)],
        [reminder("android", token, shop.id, title=NOT_ADDED, message=message)],
        [],
    ]


async def test_two_owners(world: World) -> None:
    """The same e-mail in both mailboxes reminds both owners."""
    engine = await world.start(second=SAM)
    parcel = only_parcel(engine)
    assert set(parcel.state.owners) == {ALEX, SAM}

    await world.env.goto(lisbon(3, 8))
    token = record_of(engine, parcel)["token"]
    assert world.take() == [
        [reminder("iphone", token, parcel.id)],
        [reminder("android", token, parcel.id)],
        [reminder("iphone", token, parcel.id)],
    ]

    # Sam's reply that set nothing is answered on Sam's phone only.
    await world.reply(token, "nope", user="user-sam")
    message = (
        "\u201cnope\u201d isn't a tracking number Parcels can use. "
        "Check the order page and add it again."
    )
    assert world.take() == [
        [],
        [],
        [reminder("iphone", token, parcel.id, title=NOT_ADDED, message=message)],
    ]

    # Sam's number counts for both.
    await world.reply(token, NUMBER, user="user-sam")
    assert only_parcel(engine).state.tracking_number == NUMBER
    assert world.take() == [[taken_off(token)], [taken_off(token)], [taken_off(token)]]


async def test_no_owner_no_reminder(world: World) -> None:
    """A parcel without owners reminds nobody; administrators see its link."""
    engine = await world.start(owner=None)
    parcel = only_parcel(engine)
    assert parcel.state.owners == ()
    assert awaiting_number(parcel)

    await world.env.goto(lisbon(3, 8))
    assert world.take() == NOTHING
    assert records(engine) == {}
    assert engine.reminders is not None
    assert engine.reminders.diagnostics() == {
        "awaiting_number": 1,
        "sent": 0,
        "cleared": 0,
    }
    assert parcel_json(parcel, Viewer(is_admin=True))["order_link"] == LINK
    assert (
        parcel_json(parcel, Viewer(is_admin=False, persons=frozenset({ALEX})))[
            "order_link"
        ]
        is None
    )


@pytest.mark.parametrize("device", ["alex", "sam"])
async def test_test_mode(world: World, device: str) -> None:
    """In test mode, only the test device gets it, if an owner's."""
    phone: Phone = getattr(world, device)
    engine = await world.start(
        **{CONF_TEST_MODE: True, CONF_TEST_DEVICE: phone.device_id}
    )
    await world.env.goto(lisbon(3, 8))
    parcel = only_parcel(engine)
    if device == "sam":
        assert world.take() == NOTHING
        assert records(engine) == {}
        return
    token = record_of(engine, parcel)["token"]
    assert world.take() == [[reminder("iphone", token, parcel.id)], [], []]


async def test_reminder_survives_a_reload(world: World) -> None:
    """After a reload, the reminder isn't sent again and its reply still works."""
    engine = await world.start()
    await world.env.goto(lisbon(3, 8))
    parcel = only_parcel(engine)
    token = record_of(engine, parcel)["token"]
    world.take()

    assert world.hub is not None
    assert await world.hass.config_entries.async_reload(world.hub.entry_id)
    await async_wait_for_mail(world.hass)
    engine = get_engine(world.hass)
    assert engine is not None
    await world.env.settle()
    await world.env.goto(lisbon(3, 9))
    assert world.take() == NOTHING
    assert record_of(engine, only_parcel(engine))["token"] == token

    await world.reply(token, NUMBER)
    assert only_parcel(engine).state.tracking_number == NUMBER
    assert world.take() == [[taken_off(token)], [taken_off(token)], []]


async def test_order_link_for_owners_only(world: World) -> None:
    """Only the parcel's owners see its order page."""
    engine = await world.start()
    parcel = only_parcel(engine)

    def shown(viewer: Viewer) -> tuple[bool, str | None]:
        data = parcel_json(engine.data.parcels[parcel.id], viewer)
        return data["awaiting_number"], data["order_link"]

    alex = Viewer(is_admin=False, persons=frozenset({ALEX}))
    sam = Viewer(is_admin=False, persons=frozenset({SAM}))
    assert shown(alex) == (True, LINK)
    assert shown(sam) == (True, None)
    assert shown(Viewer(is_admin=True)) == (True, None)

    engine.update(parcel.id, {"private": True})
    assert shown(alex) == (True, LINK)
    assert shown(sam) == (False, None)

    engine.update(parcel.id, {"tracking_number": NUMBER})
    assert shown(alex) == (False, None)
