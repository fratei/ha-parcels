"""Tests for the buttons on Parcels' notifications, quiet hours and muted statuses."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import timedelta
import re
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import Context, HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockUser

from custom_components.parcels.buttons import (
    ACTION_EVENT,
    NotificationButtons,
)
from custom_components.parcels.const import (
    CONF_MUTED_SHOPS,
    CONF_MUTED_STATUSES,
    CONF_QUIET_END,
    CONF_QUIET_START,
    ParcelStatus,
)
from custom_components.parcels.dedup import (
    mark_delivered,
    mark_not_mine,
    unarchive_parcel,
)
from custom_components.parcels.models import Parcel
from custom_components.parcels.notifier import Notifier

from .test_notifier import (
    ALEX,
    DAY,
    END,
    NEXT_DAY,
    SAM,
    URGENT,
    URGENT_ANDROID,
    Env,
    FakeHost,
    at,
    link_of,
    news_tag,
    on,
    tag_of,
)

S = ParcelStatus
TOKEN = re.compile(r"PARCELS_BTN_[0-9a-f]{20}")
PASSIVE = {"interruption-level": "passive"}
DPD_NUMBERS = ("01234567890128", "09876543210986")
ORDER = "302-1234567-1234567"
ORDER_PAGE = f"https://www.amazon.es/your-orders/order-details?orderID={ORDER}"
MYDPD = "https://www.dpdgroup.com/pt/mydpd/"


class Host(FakeHost):
    """The engine as the notifier and the buttons use it."""

    def __init__(self) -> None:
        """Start without a notifier or buttons."""
        super().__init__()
        self.notifier: Notifier | None = None
        self.buttons: NotificationButtons | None = None

    def _changed(self) -> None:
        if self.notifier is not None:
            self.notifier.async_parcels_changed()

    def mark_delivered(self, parcel_id: str) -> None:
        """Mark a parcel delivered, as the page does."""
        mark_delivered(self.data, parcel_id, dt_util.utcnow())
        self._changed()

    def not_mine(self, parcel_id: str) -> None:
        """Archive a parcel that isn't for the home."""
        mark_not_mine(self.data, parcel_id, dt_util.utcnow())
        self._changed()


@pytest.fixture
async def env(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> AsyncGenerator[Env]:
    """Return a world at 07:00 on a Thursday in Lisbon; Alex is an administrator."""
    await hass.config.async_set_time_zone("Europe/Lisbon")
    freezer.move_to(at(7))
    world = Env(hass, freezer)
    world.host = Host()
    MockUser(id="user-alex", name="Alex", is_owner=True).add_to_hass(hass)
    MockUser(id="user-sam", name="Sam").add_to_hass(hass)
    yield world
    if world.notifier is not None:
        await world.notifier.async_stop()
    if (buttons := world.host.buttons) is not None:
        await buttons.async_stop()


async def add_buttons(env: Env) -> NotificationButtons:
    """Give a world's engine its buttons; Alex is an administrator, Sam isn't."""
    hass = env.hass
    if await hass.auth.async_get_user("user-alex") is None:
        MockUser(id="user-alex", name="Alex", is_owner=True).add_to_hass(hass)
        MockUser(id="user-sam", name="Sam").add_to_hass(hass)
    assert env.entry is not None
    host: Any = env.host
    host.buttons = NotificationButtons(hass, env.entry, host)
    await host.buttons.async_start()
    return host.buttons


async def start(env: Env) -> NotificationButtons:
    """Start the buttons, then the notifier."""
    entry = env.entry or env.hub()
    host = env.host
    assert isinstance(host, Host)
    host.buttons = NotificationButtons(env.hass, entry, host)
    await host.buttons.async_start()
    host.notifier = await env.start()
    return host.buttons


def amazon_parcel(
    env: Env, *args: Any, number: int = 0, order: str = ORDER, **kwargs: Any
) -> Parcel:
    """Add an Amazon parcel that DPD delivers, with its order."""
    parcel = env.parcel(*args, order_numbers=(order,), **kwargs)
    [origin] = parcel.origins.values()
    origin.tracking_number = DPD_NUMBERS[number]
    origin.label = "amazon.es"
    parcel.touch(dt_util.utcnow())
    return parcel


def titles(payload: dict[str, Any]) -> list[str]:
    """Return the titles of a notification's buttons."""
    return [action["title"] for action in payload["data"].get("actions", [])]


def button(payload: dict[str, Any], title: str) -> dict[str, Any]:
    """Return a notification's button by its title."""
    [found] = [a for a in payload["data"]["actions"] if a["title"] == title]
    return found


async def tap(env: Env, action: dict[str, Any], user: str | None = "user-alex") -> None:
    """Tap a button on a phone signed in as a user."""
    env.hass.bus.async_fire(
        ACTION_EVENT, {"action": action["action"]}, context=Context(user_id=user)
    )
    await env.hass.async_block_till_done()
    await env.settle()


def reply(parcel: Parcel, message: str, tag: str | None = None) -> dict[str, Any]:
    """Return what an iPad shows after a tap."""
    return {
        "title": "Amazon",
        "message": message,
        "data": {
            "tag": tag or tag_of(parcel),
            "url": link_of(parcel),
            "push": PASSIVE,
        },
    }


async def test_news_has_buttons_by_status(env: Env) -> None:
    """Each status's news has its buttons, three at most, in the same order.

    The ones that change something carry an opaque token, need the phone
    unlocked, and Not mine shows red on iPads. Open order and Mute this shop
    go to an administrator only, as the parcel has no owner.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = amazon_parcel(env, eta=on())
    await start(env)
    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    [news] = ipad.take()
    [sams] = pixel.take()
    assert titles(news) == titles(sams) == ["Mark delivered", "Track live", "Not mine"]
    mark, live, mine = news["data"]["actions"]
    assert TOKEN.fullmatch(mark["action"])
    assert TOKEN.fullmatch(mine["action"])
    assert mark["authenticationRequired"] is mine["authenticationRequired"] is True
    assert mine["destructive"] is True
    assert "destructive" not in sams["data"]["actions"][2]
    assert live == {"action": "URI", "title": "Track live", "uri": MYDPD}
    assert news["data"]["push"] == URGENT
    tokens = {a["action"] for p in (news, sams) for a in p["data"]["actions"]}
    assert len(tokens) == 5
    for token in tokens:
        assert parcel.id.removeprefix("p_") not in token
        assert DPD_NUMBERS[0] not in token

    await env.goto(at(10))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    [news] = ipad.take()
    [sams] = pixel.take()
    assert titles(news) == ["Not mine", "Open order", "Mute this shop"]
    assert button(news, "Open order")["uri"] == ORDER_PAGE
    assert titles(sams) == ["Not mine"]


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (S.READY_FOR_PICKUP, ["Picked up", "Open tracking", "Not mine"]),
        (S.ATTEMPTED, ["Manage delivery", "Mark delivered", "Not mine"]),
        (S.EXCEPTION, ["Manage delivery", "Open order", "Not mine"]),
    ],
)
async def test_buttons_of_other_news(
    env: Env, status: ParcelStatus, expected: list[str]
) -> None:
    """A pickup is marked picked up; a missed or troubled delivery is managed."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = amazon_parcel(env, eta=on())
    await start(env)
    await env.goto(at(9))
    env.change(parcel, status)
    await env.settle()
    [news] = ipad.take()
    assert titles(news) == expected
    if "Manage delivery" in expected:
        assert button(news, "Manage delivery")["uri"] == MYDPD


async def test_mark_delivered_from_a_notification(env: Env) -> None:
    """The tap marks it delivered: the phone that tapped hears of it quietly.

    Other phones hear the news as usual. The same tap sent again soon, as a
    phone can, says nothing; a second tap later says it's done.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = amazon_parcel(env, S.OUT_FOR_DELIVERY, on())
    await start(env)
    await env.goto(at(9))
    [news] = ipad.take()
    pixel.take()

    await env.goto(at(9, 30))
    await tap(env, button(news, "Mark delivered"))
    assert parcel.state.status is S.DELIVERED
    [delivered] = ipad.take()
    assert delivered["message"].startswith("Delivered")
    assert delivered["data"]["push"] == PASSIVE
    [sams] = pixel.take()
    assert sams["message"].startswith("Delivered")
    assert "alert_once" not in sams["data"]

    await tap(env, button(news, "Mark delivered"))
    assert ipad.take() == []
    await env.goto(at(9, 33))
    await tap(env, button(news, "Mark delivered"))
    assert ipad.take() == [reply(parcel, "Already done.")]


async def test_a_tap_once_the_status_changed_changes_nothing(env: Env) -> None:
    """It says so in the notification's place."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = amazon_parcel(env, S.OUT_FOR_DELIVERY, on())
    await start(env)
    await env.goto(at(9))
    [news] = ipad.take()
    await env.goto(at(9, 10))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    ipad.take()
    events = len(parcel.events)

    await tap(env, button(news, "Not mine"))
    assert ipad.take() == [reply(parcel, "Already delivered. Nothing changed.")]
    assert parcel.archived is None
    assert len(parcel.events) == events

    await env.goto(at(9, 20))
    env.change(parcel, S.EXCEPTION)
    await env.settle()
    [problem] = ipad.take()
    await env.goto(at(9, 30))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    ipad.take()
    await tap(env, button(problem, "Not mine"))
    assert ipad.take() == [
        reply(parcel, "Its status changed, so nothing changed. See the Parcels page.")
    ]


async def test_a_button_expires_after_a_day(env: Env) -> None:
    """A day later the tap changes nothing, and says so."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = amazon_parcel(env, S.OUT_FOR_DELIVERY, on())
    await start(env)
    await env.goto(at(9))
    [news] = ipad.take()

    await env.goto(at(9, 1, NEXT_DAY))
    ipad.take()
    await tap(env, button(news, "Not mine"))
    assert ipad.take() == [
        reply(parcel, "This button has expired. Open the parcel on the Parcels page.")
    ]
    assert parcel.archived is None


async def test_taps_without_a_user_or_the_right_do_nothing(
    env: Env, hass: HomeAssistant
) -> None:
    """No user, another user's phone, an inactive user: nothing, silently."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = amazon_parcel(env, S.OUT_FOR_DELIVERY, on())
    await start(env)
    await env.goto(at(9))
    [news] = ipad.take()
    mark = button(news, "Mark delivered")

    await tap(env, mark, user=None)
    await tap(env, mark, user="user-sam")
    await tap(env, {"action": "PARCELS_BTN_" + "0" * 20})
    assert parcel.state.status is S.OUT_FOR_DELIVERY
    assert ipad.take() == []

    user = await hass.auth.async_get_user("user-alex")
    assert user is not None
    user.is_active = False
    await tap(env, mark)
    assert parcel.state.status is S.OUT_FOR_DELIVERY
    assert ipad.take() == []


async def test_not_mine_archives_the_parcel(env: Env) -> None:
    """Not mine archives it for good, and its notification leaves every phone.

    Brought back, its news comes back quietly.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = amazon_parcel(env, S.OUT_FOR_DELIVERY, on())
    await start(env)
    await env.goto(at(9))
    [news] = ipad.take()
    pixel.take()

    await tap(env, button(news, "Not mine"))
    assert parcel.archived is not None
    assert parcel.not_mine
    taken_off = {"message": END, "data": {"tag": tag_of(parcel)}}
    assert ipad.take() == pixel.take() == [taken_off]

    unarchive_parcel(env.host.data, parcel.id, dt_util.utcnow())
    env.changed()
    await env.settle()
    [back] = ipad.take()
    assert back["message"].startswith("Out for delivery")
    assert back["data"]["push"] == PASSIVE


async def test_mute_this_shop(env: Env) -> None:
    """An administrator mutes the parcel's shop; a private parcel offers none."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = amazon_parcel(env, eta=on())
    secret = amazon_parcel(
        env,
        eta=on(),
        number=1,
        order="405-7654321-7654321",
        merchant="Loja",
        private=True,
        owners=(ALEX,),
    )
    entry = env.hub()
    await start(env)
    await env.goto(at(9))
    env.change(parcel, S.DELIVERED)
    env.change(secret, S.DELIVERED)
    await env.settle()
    news = {payload["data"]["tag"]: payload for payload in ipad.take()}
    assert "Mute this shop" in titles(news[tag_of(parcel)])
    assert "Mute this shop" not in titles(news[tag_of(secret)])

    await tap(env, button(news[tag_of(parcel)], "Mute this shop"))
    assert entry.options[CONF_MUTED_SHOPS] == ["Amazon"]
    # As the hub's options listener does.
    env.changed()
    await env.settle()
    assert ipad.take() == [{"message": END, "data": {"tag": tag_of(parcel)}}]

    await tap(env, button(news[tag_of(parcel)], "Mute this shop"))
    assert ipad.take() == []
    await env.goto(at(9, 3))
    await tap(env, button(news[tag_of(parcel)], "Mute this shop"))
    assert ipad.take() == [reply(parcel, "Already done.")]


async def test_quiet_hours_hold_news_until_they_end(env: Env) -> None:
    """Status news waits for the end of quiet hours, and only what holds goes.

    Live Activities keep their own start time, and a tap during quiet hours
    acts without a reply.
    """
    env.hub(**{CONF_QUIET_START: "21:00:00", CONF_QUIET_END: "09:30:00"})
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    first = amazon_parcel(env, eta=on())
    second = amazon_parcel(
        env, eta=on(), number=1, order="405-7654321-7654321", merchant="Zalando"
    )
    await start(env)
    await env.goto(at(8))
    assert len(iphone.take()) == 2
    await env.goto(at(8, 30))
    env.change(first, S.OUT_FOR_DELIVERY)
    env.change(second, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert [p["message"] for p in iphone.take()] == ["Out for delivery · DPD"] * 2
    assert ipad.take() == []
    await env.goto(at(9))
    env.change(second, S.DELIVERED)
    await env.settle()
    iphone.take()
    assert ipad.take() == []

    await env.goto(at(9, 30))
    news = {payload["data"]["tag"]: payload for payload in ipad.take()}
    assert news[tag_of(first)]["message"].startswith("Out for delivery")
    assert news[tag_of(first)]["data"]["push"] == URGENT
    assert news[tag_of(second)]["message"].startswith("Delivered")
    assert len(news) == 2

    await env.goto(at(21, 30))
    await tap(env, button(news[tag_of(first)], "Mark delivered"))
    assert first.state.status is S.DELIVERED
    assert ipad.take() == []


async def test_only_quiet_hours_hold_news(env: Env) -> None:
    """News goes outside quiet hours, also before the start and after the cut-off.

    Live Activities keep their own start time and cut-off: before the start
    time an iPhone gets the news with its activity, and after the cut-off as
    a notification, until quiet hours start.
    """
    env.hub(**{CONF_QUIET_START: "23:00:00", CONF_QUIET_END: "07:00:00"})
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = amazon_parcel(env, eta=on())
    later = amazon_parcel(
        env, eta=on(), number=1, order="405-7654321-7654321", merchant="Zalando"
    )
    await start(env)
    await env.goto(at(7, 30))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    for phone in (ipad, pixel):
        [news] = phone.take()
        assert news["message"].startswith("Out for delivery")
        assert news["data"]["tag"] == tag_of(parcel)
    assert iphone.take() == []

    await env.goto(at(8))
    started = {payload["data"]["tag"]: payload for payload in iphone.take()}
    assert started[tag_of(parcel)]["message"].startswith("Out for delivery")
    await env.goto(at(22))
    iphone.take()

    await env.goto(at(22, 30))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    for phone, tag in ((ipad, tag_of(parcel)), (pixel, tag_of(parcel))):
        [news] = phone.take()
        assert news["message"].startswith("Delivered")
        assert news["data"]["tag"] == tag
    [news] = iphone.take()
    assert news["message"].startswith("Delivered")
    assert news["data"]["tag"] == news_tag(parcel)

    await env.goto(at(23, 30))
    env.change(later, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert iphone.take() == ipad.take() == pixel.take() == []


async def test_a_muted_status_sends_no_news(env: Env, hass: HomeAssistant) -> None:
    """Its news doesn't go, and what the device was told before goes away.

    Live Activities still show it, the next status alerts, and once unmuted
    the held news comes quietly.
    """
    entry = env.hub(**{CONF_MUTED_STATUSES: ["out_for_delivery"]})
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = amazon_parcel(env, eta=on())
    await start(env)
    await env.goto(at(9))
    env.change(parcel, S.ATTEMPTED)
    await env.settle()
    iphone.take()
    assert ipad.take()[0]["message"].startswith("Missed")
    pixel.take()

    await env.goto(at(10))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    [update] = iphone.take()
    assert update["message"].startswith("Out for delivery")
    assert ipad.take() == [{"message": END, "data": {"tag": tag_of(parcel)}}]
    assert pixel.take() == [{"message": END, "data": {"tag": tag_of(parcel)}}]

    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_MUTED_STATUSES: []}
    )
    env.changed()
    await env.settle()
    [restored] = ipad.take()
    assert restored["message"].startswith("Out for delivery")
    assert restored["data"]["push"] == PASSIVE
    [restored] = pixel.take()
    assert restored["data"]["alert_once"] is True

    await env.goto(at(11))
    env.change(parcel, S.DELIVERED)
    await env.settle()
    [delivered] = ipad.take()
    assert delivered["message"].startswith("Delivered")
    assert "push" not in delivered["data"]


async def test_a_pickup_to_collect_today_is_time_sensitive(env: Env) -> None:
    """News of a pickup is time-sensitive on its last day only."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    today = amazon_parcel(env, eta=on())
    later = amazon_parcel(
        env, eta=on(), number=1, order="405-7654321-7654321", merchant="Zalando"
    )
    await start(env)
    await env.goto(at(9))
    env.change(today, S.READY_FOR_PICKUP, collect_by=DAY)
    env.change(later, S.READY_FOR_PICKUP, collect_by=DAY + timedelta(days=3))
    await env.settle()
    news = {payload["data"]["tag"]: payload for payload in ipad.take()}
    assert news[tag_of(today)]["data"]["push"] == URGENT
    assert "push" not in news[tag_of(later)]["data"]
    news = {payload["data"]["tag"]: payload for payload in pixel.take()}
    assert URGENT_ANDROID.items() <= news[tag_of(today)]["data"].items()
    assert "ttl" not in news[tag_of(today)]["data"]
    assert "priority" not in news[tag_of(later)]["data"]


async def test_news_instead_of_a_dismissed_activity_has_buttons(env: Env) -> None:
    """An iPhone whose activity was dismissed gets the buttons with its news."""
    iphone = env.phone("Alex iPhone", ALEX)
    parcel = amazon_parcel(env, eta=on())
    await start(env)
    await env.goto(at(8))
    [started] = iphone.take()
    await env.goto(at(8, 10))
    env.untoken(iphone, started["data"]["tag"])
    env.changed()
    await env.settle()
    iphone.take()

    await env.goto(at(9))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    [news] = iphone.take()
    assert news["data"]["tag"] == news_tag(parcel)
    assert titles(news) == ["Mark delivered", "Track live", "Not mine"]
    await tap(env, button(news, "Mark delivered"))
    [delivered] = iphone.take()
    assert delivered["data"]["tag"] == news_tag(parcel)
    assert delivered["data"]["push"] == PASSIVE

    await tap(env, button(news, "Not mine"))
    assert iphone.take() == [
        reply(parcel, "Already delivered. Nothing changed.", news_tag(parcel))
    ]
