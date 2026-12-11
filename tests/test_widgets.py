"""Tests for asking iPhones and iPads to reload their Home Assistant widgets."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass
from datetime import timedelta
import json

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_send
import pytest

from custom_components.parcels import widgets
from custom_components.parcels.const import (
    SIGNAL_DATA_UPDATED,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.models import ParcelEvent, Source
from custom_components.parcels.notifier import Notifier
from custom_components.parcels.widgets import MIN_INTERVAL, WidgetRefresh

from .test_notifier import ALEX, DAY, Env, Phone, at, on, window

RELOAD = [{"message": "update_widgets"}]


@dataclass
class World:
    """Alex's iPhone, iPad and Pixel, the notifier and the widget refresh."""

    env: Env
    notifier: Notifier
    refresh: WidgetRefresh
    iphone: Phone
    ipad: Phone
    pixel: Phone

    def take(self) -> list[list[dict[str, object]]]:
        """Return the reloads the iPhone, the iPad and the Pixel were asked for.

        From 08:00 the notifier sends them Live Activities too.
        """
        return [
            [payload for payload in phone.take_all() if payload in RELOAD]
            for phone in (self.iphone, self.ipad, self.pixel)
        ]

    async def changed(self) -> None:
        """Tell the entities the parcels changed, and let the debouncer run."""
        async_dispatcher_send(self.env.hass, SIGNAL_DATA_UPDATED)
        await self.env.settle()


@pytest.fixture
async def world(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> AsyncGenerator[World]:
    """Start at 07:00 on a Thursday in Lisbon, with no parcels."""
    await hass.config.async_set_time_zone("Europe/Lisbon")
    freezer.move_to(at(7))
    env = Env(hass, freezer)
    iphone = env.phone("Alex iPhone", ALEX)
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Alex Pixel", ALEX, "android")
    notifier = await env.start()
    env.host.notifier = notifier  # type: ignore[attr-defined]
    refresh = WidgetRefresh(hass, env.host)  # type: ignore[arg-type]
    await refresh.async_start()
    found = World(env, notifier, refresh, iphone, ipad, pixel)
    yield found
    await found.refresh.async_stop()
    await notifier.async_stop()


async def test_widgets_reload_when_the_sensors_change(world: World) -> None:
    """A parcel expected today asks iPhones and iPads, never at the start."""
    assert world.take() == [[], [], []]

    world.env.parcel(eta=on())
    await world.changed()

    assert world.take() == [RELOAD, RELOAD, []]


async def test_what_the_sensors_dont_show_changes_nothing(world: World) -> None:
    """A parcel only ordered, without a date, shows in no sensor."""
    world.env.parcel(ParcelStatus.ORDERED, carrier=None)
    await world.changed()

    assert world.take() == [[], [], []]


async def test_a_delay_without_a_day_and_a_return_window_change_it(
    world: World,
) -> None:
    """As the sensors show them, the next delivery drops a parcel delayed
    without a new day, and the soonest return window counts.
    """
    host = world.env.host
    parcel = world.env.parcel(eta=window(13, 14))
    assert json.loads(widgets.fingerprint(host, at(9)))[4:6] == [  # type: ignore[arg-type]
        "2026-06-18T13:00:00+01:00",
        "Amazon, today 13:00\u201314:00",
    ]
    parcel.events.append(
        ParcelEvent(
            time=at(9),
            source=Source.PARSER,
            status=ParcelStatus.IN_TRANSIT,
            kind=MailKind.DELAYED,
        )
    )
    parcel.touch(at(9))
    assert json.loads(widgets.fingerprint(host, at(9, 1)))[4:6] == [None, None]  # type: ignore[arg-type]

    world.env.parcel(ParcelStatus.DELIVERED, eta=on(), when=at(8))
    assert json.loads(widgets.fingerprint(host, at(9, 2)))[-2:] == [  # type: ignore[arg-type]
        "2026-07-18",
        "Amazon, returns until Sat 18 Jul (typical)",
    ]


async def test_at_most_every_fifteen_minutes(world: World) -> None:
    """A change soon after a reload waits; the newest goes when the time is up."""
    world.env.parcel(eta=on())
    await world.changed()
    assert world.take() == [RELOAD, RELOAD, []]

    world.env.parcel(eta=on(DAY + timedelta(days=1)))
    await world.changed()
    world.env.parcel(ParcelStatus.READY_FOR_PICKUP)
    await world.changed()
    assert world.take() == [[], [], []]

    await world.env.goto(at(7) + MIN_INTERVAL + timedelta(seconds=11))
    assert world.take() == [RELOAD, RELOAD, []]
    await world.env.goto(at(8))
    assert world.take() == [[], [], []]


async def test_not_while_phone_notifications_are_off(world: World) -> None:
    """Turning phone notifications off stops the reloads too."""
    await world.notifier.async_set_live_activities(False)
    world.take()

    world.env.parcel(eta=on())
    await world.changed()

    assert world.take() == [[], [], []]


async def test_a_daily_limit(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    """Past the day's reloads, the next change waits for the next day."""
    monkeypatch.setattr(widgets, "DAILY_LIMIT", 2)
    for hour in (7, 8, 9):
        await world.env.goto(at(hour))
        world.env.parcel(ParcelStatus.IN_TRANSIT)
        await world.changed()
    assert [len(phone) for phone in world.take()] == [2, 2, 0]

    await world.env.goto(at(0, 30, DAY + timedelta(days=1)))
    world.env.parcel(ParcelStatus.IN_TRANSIT)
    await world.changed()
    assert world.take() == [RELOAD, RELOAD, []]


async def test_a_restart_keeps_the_last_reload_and_the_count(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """After a restart, a change still waits its turn and the day's limit holds."""
    monkeypatch.setattr(widgets, "DAILY_LIMIT", 2)

    async def restart() -> None:
        await world.refresh.async_stop()
        world.refresh = WidgetRefresh(world.env.hass, world.env.host)  # type: ignore[arg-type]
        await world.refresh.async_start()

    world.env.parcel(eta=on())
    await world.changed()
    assert world.take() == [RELOAD, RELOAD, []]
    assert world.env.host.saves

    await restart()
    await world.env.goto(at(7, 5))
    world.env.parcel(ParcelStatus.READY_FOR_PICKUP)
    await world.changed()
    assert world.take() == [[], [], []]
    await world.env.goto(at(7) + MIN_INTERVAL + timedelta(seconds=11))
    assert world.take() == [RELOAD, RELOAD, []]

    await restart()
    await world.env.goto(at(9))
    world.env.parcel(ParcelStatus.IN_TRANSIT)
    await world.changed()
    assert world.take() == [[], [], []]


async def test_a_reload_later_than_now_is_forgotten(world: World) -> None:
    """After a clock that ran ahead, the reloads don't wait for that time."""
    await world.refresh.async_stop()
    world.env.host.data.engine[widgets.STATE_KEY] = {
        "last": "2027-06-01T09:00:00+00:00",
        "day": "2027-06-01",
        "sent": 24,
    }
    world.refresh = WidgetRefresh(world.env.hass, world.env.host)  # type: ignore[arg-type]
    await world.refresh.async_start()

    world.env.parcel(eta=on())
    await world.changed()

    assert world.take() == [RELOAD, RELOAD, []]
