"""Tests for what Home Assistant sees at the door, and the nobody-home alert."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import datetime
import json
import re
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockUser

from custom_components.parcels.buttons import NotificationButtons
from custom_components.parcels.const import (
    CONF_DOOR_SENSORS,
    CONF_DOORBELLS,
    CONF_ITEM_NAMES,
    CONF_MUTED_SHOPS,
    CONF_NOBODY_HOME,
    CONF_NOBODY_HOME_PERSONS,
    CONF_PACKAGE_CAMERAS,
    CONF_QUIET_START,
    ParcelStatus,
)
from custom_components.parcels.dedup import (
    hand_delivery_events,
    mark_delivered,
    mark_not_mine,
    merge_parcels,
)
from custom_components.parcels.doorstep import Doorstep, ring_counts
from custom_components.parcels.models import (
    MAX_HOME_EVENTS,
    HomeEvent,
    Origin,
    Parcel,
    ParcelsData,
    Source,
    home_events,
)
from custom_components.parcels.views import SYSTEM_VIEWER, details, parcel_json

from .common import add_hub, async_setup_parcels
from .test_buttons import amazon_parcel, button, tap, titles
from .test_notifier import (
    ALEX,
    DAY,
    END,
    JO,
    NEXT_DAY,
    SAM,
    URGENT,
    URGENT_ANDROID,
    Env,
    FakeHost,
    at,
    link_of,
    on,
    window,
)

S = ParcelStatus
DOORBELL = "event.front_door_doorbell"
CAMERA = "event.porch_camera"
MAILBOX = "binary_sensor.mailbox_flap"
# The doorbell's questions, the ring alert, and the nobody-home alerts' random tags.
DOOR_TAG = re.compile(r"parcels-(?:doorbell-.+|away-ring|[0-9a-f]{16})")


class Host(FakeHost):
    """The engine as the notifier, the buttons and the doorstep use it."""

    def __init__(self) -> None:
        """Start without services."""
        super().__init__()
        self.notifier: Any = None
        self.buttons: NotificationButtons | None = None
        self.doorstep: Doorstep | None = None

    def _changed(self) -> None:
        for service in (self.notifier, self.doorstep):
            if service is not None:
                service.async_parcels_changed()

    def mark_delivered(self, parcel_id: str, at: datetime | None = None) -> None:
        """Mark a parcel delivered, as the page or the doorbell's question does."""
        mark_delivered(self.data, parcel_id, dt_util.utcnow(), at)
        self._changed()

    def not_mine(self, parcel_id: str) -> None:
        """Archive a parcel that isn't for the home."""
        mark_not_mine(self.data, parcel_id, dt_util.utcnow())
        self._changed()


class World(Env):
    """The notifier's world, with a door and people who come and go."""

    host: Host

    def changed(self) -> None:
        """Tell the notifier and the doorstep the data changed."""
        super().changed()
        if (doorstep := self.host.doorstep) is not None:
            doorstep.async_parcels_changed()

    async def start_doorstep(self, **options: Any) -> Doorstep:
        """Start the buttons, the notifier and the doorstep; the doorbell is chosen."""
        entry = self.hub(**{CONF_DOORBELLS: [DOORBELL], **options})
        host = self.host
        host.buttons = NotificationButtons(self.hass, entry, host)
        await host.buttons.async_start()
        host.notifier = await self.start()
        host.doorstep = Doorstep(self.hass, entry, host)
        await host.doorstep.async_start()
        await self.hass.async_block_till_done()
        return host.doorstep

    async def ring(
        self,
        entity: str = DOORBELL,
        event_type: str = "ring",
        when: datetime | None = None,
    ) -> None:
        """Fire an event entity, as a doorbell or a camera does; now unless told."""
        moment = dt_util.as_utc(when or dt_util.utcnow())
        self.hass.states.async_set(
            entity,
            moment.isoformat(timespec="milliseconds"),
            {"event_type": event_type},
        )
        await self.hass.async_block_till_done()

    async def turn(self, state: str, entity: str = MAILBOX) -> None:
        """Set a sensor's state."""
        self.hass.states.async_set(entity, state)
        await self.hass.async_block_till_done()

    def presence(self, state: str, *persons: str) -> None:
        """Set where people are, as their person entities say."""
        for person in persons:
            found = self.hass.states.get(person)
            assert found is not None
            self.hass.states.async_set(person, state, found.attributes)

    async def everyone(self, state: str) -> None:
        """Set where everyone is, and let the doorstep look."""
        self.presence(state, ALEX, SAM, JO)
        await self.settle()


@pytest.fixture
async def env(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> AsyncGenerator[World]:
    """Return a world at 09:00 on a Thursday in Lisbon; Alex is an administrator."""
    await hass.config.async_set_time_zone("Europe/Lisbon")
    freezer.move_to(at(9))
    world = World(hass, freezer)
    world.host = Host()
    MockUser(id="user-alex", name="Alex", is_owner=True).add_to_hass(hass)
    MockUser(id="user-sam", name="Sam").add_to_hass(hass)
    hass.states.async_set(DOORBELL, STATE_UNKNOWN, {"device_class": "doorbell"})
    hass.states.async_set(CAMERA, STATE_UNKNOWN, {"event_types": ["person", "package"]})
    hass.states.async_set(MAILBOX, "off")
    yield world
    host = world.host
    for service in (host.doorstep, host.notifier, host.buttons):
        if service is not None:
            await service.async_stop()


def heard(phone: Any) -> list[dict[str, Any]]:
    """Return the doorstep's notifications a phone got, and forget all it got."""
    return [
        payload
        for payload in phone.take()
        if DOOR_TAG.fullmatch(str(payload.get("data", {}).get("tag", "")))
    ]


def question_tag(parcel: Parcel) -> str:
    """Return the tag of the doorbell's question about a parcel."""
    return f"parcels-doorbell-{parcel.id.removeprefix('p_')}"


def away_tag(payload: dict[str, Any]) -> str:
    """Return a nobody-home alert's tag: random, naming no parcel or reason."""
    tag = payload["data"]["tag"]
    assert re.fullmatch(r"parcels-[0-9a-f]{16}", tag)
    return tag


def cleared(tag: str) -> dict[str, Any]:
    """Return the payload that takes a notification off a phone."""
    return {"message": END, "data": {"tag": tag}}


def track(parcel: Parcel) -> Parcel:
    """Have 17TRACK follow a parcel."""
    parcel.origins["17track"] = Origin(
        id="17track", source=Source.SEVENTEENTRACK, time=dt_util.utcnow()
    )
    parcel.touch(dt_util.utcnow())
    return parcel


def notes(parcel: Parcel) -> list[tuple[datetime, str]]:
    """Return a parcel's notes of the door: their times and kinds."""
    return [(note.at, note.kind) for note in parcel.home_events]


# -- The door ---------------------------------------------------------------


async def test_which_parcels_a_ring_counts_for(env: World) -> None:
    """Near a parcel's window, while it's out, else from the start to the cut-off.

    Only on the day it's expected; a delivered or archived parcel never.
    """
    env.freezer.move_to(at(12))
    today = env.parcel(eta=on())
    timed = env.parcel(eta=window(14, 16))
    out = env.parcel(S.OUT_FOR_DELIVERY, when=at(10))
    out_timed = env.parcel(S.OUT_FOR_DELIVERY, window(14, 16), when=at(10))
    tomorrow = env.parcel(eta=on(NEXT_DAY))
    delivered = env.parcel(S.DELIVERED, eta=on())
    archived = env.parcel(eta=on())
    archived.archived = at(11)

    def counts(parcel: Parcel, *times: tuple[int, int]) -> list[bool]:
        return [ring_counts(parcel, at(*moment), at(8), at(22)) for moment in times]

    assert counts(today, (7, 59), (8, 0), (21, 59), (22, 0)) == [
        False,
        True,
        True,
        False,
    ]
    assert counts(timed, (13, 29), (13, 30), (16, 30), (16, 31)) == [
        False,
        True,
        True,
        False,
    ]
    # Out since 10:00: until the day ends; before, as any parcel of the day.
    assert counts(out, (7, 0), (9, 30), (10, 0), (23, 30)) == [False, True, True, True]
    assert counts(out_timed, (9, 0), (11, 0)) == [False, True]
    for parcel in (tomorrow, delivered, archived):
        assert counts(parcel, (12, 0)) == [False]
    assert counts(today, (12, 0)) == [True]
    assert ring_counts(today, at(12, day=NEXT_DAY), at(8), at(22)) is False


async def test_a_ring_notes_the_parcels_of_the_day(env: World) -> None:
    """Each parcel it counts for gets a note: never a status, an ETA or news."""
    coming = env.parcel(eta=window(14, 16), merchant="Leroy Merlin", carrier=None)
    later = env.parcel(eta=on(NEXT_DAY), merchant="IKEA", carrier=None)
    await env.start_doorstep()
    await env.goto(at(14, 46))
    status, eta, updated, events = (
        coming.state.status,
        coming.state.eta,
        coming.updated,
        list(coming.events),
    )

    await env.ring()

    assert coming.home_events == [HomeEvent(at=at(14, 46), kind="doorbell")]
    assert later.home_events == []
    assert coming.state.status is status
    assert coming.state.eta == eta
    assert coming.updated == updated
    assert coming.events == events


async def test_rings_close_together_make_one_note(env: World) -> None:
    """Rings within 10 minutes of a note make no other; each kind has its own."""
    parcel = env.parcel(eta=on(), merchant="Leroy Merlin", carrier=None)
    await env.start_doorstep(
        **{CONF_PACKAGE_CAMERAS: [CAMERA], CONF_DOOR_SENSORS: [MAILBOX]}
    )
    await env.goto(at(14, 46))
    await env.ring()
    await env.goto(at(14, 47))
    await env.ring(CAMERA, "package")
    for minute in (50, 55):
        await env.goto(at(14, minute))
        await env.ring()
    await env.goto(at(14, 56))
    await env.turn("on")
    await env.goto(at(14, 57))
    await env.ring()

    assert notes(parcel) == [
        (at(14, 46), "doorbell"),
        (at(14, 47), "camera"),
        (at(14, 56), "sensor"),
        (at(14, 57), "doorbell"),
    ]


async def test_old_events_dont_count(env: World, hass: HomeAssistant) -> None:
    """An event more than 2 minutes old, as one restored at a restart, isn't a ring."""
    parcel = env.parcel(eta=on(), carrier=None)
    await env.start_doorstep()
    await env.goto(at(12))

    await env.ring(when=at(11, 55))
    hass.states.async_set(DOORBELL, STATE_UNAVAILABLE)
    await env.ring(when=at(11, 50))
    assert parcel.home_events == []

    await env.ring()
    assert notes(parcel) == [(at(12), "doorbell")]


async def test_a_camera_counts_packages_and_a_sensor_turning_on(env: World) -> None:
    """A camera's other events don't count, nor a sensor back from unavailable."""
    parcel = env.parcel(eta=on(), carrier=None)
    await env.start_doorstep(
        **{
            CONF_DOORBELLS: [],
            CONF_PACKAGE_CAMERAS: [CAMERA],
            CONF_DOOR_SENSORS: [MAILBOX],
        }
    )
    await env.goto(at(12))
    await env.ring(CAMERA, "person")
    await env.turn(STATE_UNAVAILABLE)
    await env.turn("on")
    await env.turn("off")
    assert parcel.home_events == []

    await env.goto(at(12, 5))
    await env.ring(CAMERA, "package")
    await env.goto(at(12, 6))
    await env.turn("on")
    assert notes(parcel) == [(at(12, 5), "camera"), (at(12, 6), "sensor")]


async def test_nothing_is_watched_until_chosen(env: World) -> None:
    """Without a door chosen nothing counts; choosing one applies at once."""
    parcel = env.parcel(eta=on(), carrier=None)
    doorstep = await env.start_doorstep(**{CONF_DOORBELLS: []})
    await env.goto(at(12))
    await env.ring()
    assert parcel.home_events == []

    assert env.entry is not None
    env.hass.config_entries.async_update_entry(
        env.entry, options={**env.entry.options, CONF_DOORBELLS: [DOORBELL]}
    )
    doorstep.async_parcels_changed()
    await env.goto(at(12, 5))
    await env.ring()
    assert notes(parcel) == [(at(12, 5), "doorbell")]


# -- The question -------------------------------------------------------------


async def test_the_doorbell_asks_about_a_parcel_without_tracking(env: World) -> None:
    """The phones that get its notifications ask, with Delivered and Not yet.

    One notification per parcel, in one thread, and not time-sensitive.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on(), merchant="Leroy Merlin", carrier=None)
    await env.start_doorstep()
    await env.goto(at(14, 46))

    await env.ring()

    [question] = heard(ipad)
    [sams] = heard(pixel)
    assert titles(question) == titles(sams) == ["Delivered", "Not yet"]
    delivered, not_yet = question["data"].pop("actions")
    assert delivered["authenticationRequired"] is True
    assert not_yet["authenticationRequired"] is False
    sams["data"].pop("actions")
    assert question == {
        "title": "Doorbell rang at 14:46",
        "message": "Did the Leroy Merlin parcel arrive?",
        "data": {
            "tag": question_tag(parcel),
            "group": "parcels-doorbell",
            "url": link_of(parcel),
        },
    }
    assert sams == {
        "title": "Doorbell rang at 14:46",
        "message": "Did the Leroy Merlin parcel arrive?",
        "data": {
            "tag": question_tag(parcel),
            "group": "parcels-doorbell",
            "clickAction": link_of(parcel),
            "notification_icon": "mdi:doorbell",
            "color": "#039BE5",
        },
    }
    assert parcel.state.status is S.IN_TRANSIT


async def test_delivered_marks_it_delivered_when_the_doorbell_rang(env: World) -> None:
    """With Undo on the page; the question then leaves every phone."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = env.parcel(eta=on(), merchant="Leroy Merlin", carrier=None)
    await env.start_doorstep()
    await env.goto(at(14, 46))
    await env.ring()
    [question] = heard(ipad)
    heard(pixel)

    await env.goto(at(15, 10))
    await tap(env, button(question, "Delivered"))

    assert parcel.state.status is S.DELIVERED
    assert parcel.state.delivered_at == at(14, 46)
    assert hand_delivery_events(parcel)
    assert heard(ipad) == heard(pixel) == [cleared(question_tag(parcel))]


async def test_not_yet_changes_nothing_and_it_asks_once_a_day(env: World) -> None:
    """Not yet needs no unlocked phone and says nothing; the next day it asks again."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on(), merchant="Leroy Merlin", carrier=None)
    await env.start_doorstep()
    await env.goto(at(14, 46))
    await env.ring()
    [question] = heard(ipad)
    events = list(parcel.events)

    await tap(env, button(question, "Not yet"))
    await env.goto(at(16))
    await env.ring()

    assert parcel.events == events
    assert parcel.state.status is S.IN_TRANSIT
    assert heard(ipad) == []
    assert len(parcel.home_events) == 2

    env.change(parcel, eta=on(NEXT_DAY))
    await env.settle()
    await env.goto(at(10, day=NEXT_DAY))
    await env.ring()
    gone, again = heard(ipad)
    assert gone == cleared(question_tag(parcel))
    assert (again["title"], again["message"]) == (
        "Doorbell rang at 10:00",
        "Did the Leroy Merlin parcel arrive?",
    )


async def test_no_question_for_a_parcel_its_carrier_tracks(env: World) -> None:
    """17TRACK, the Parcel app or the carrier's own e-mails: only a note."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    followed = track(env.parcel(eta=on(), merchant="Zalando"))
    mailed = env.parcel(eta=on(), merchant="Worten")
    [origin] = mailed.origins.values()
    origin.label = "dpd.pt"
    mailed.touch(dt_util.utcnow())
    await env.start_doorstep()
    await env.goto(at(12))

    await env.ring()

    assert heard(ipad) == []
    assert len(followed.home_events) == len(mailed.home_events) == 1


async def test_the_question_follows_muting_privacy_and_item_names(env: World) -> None:
    """A muted shop's parcel isn't asked about; a private one only its owners."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    muted = env.parcel(eta=on(), merchant="Fnac", carrier=None)
    env.parcel(
        eta=on(),
        merchant="Secret Shop",
        carrier=None,
        items=("Gift",),
        private=True,
        owners=(SAM,),
    )
    env.parcel(
        eta=on(),
        merchant="Leroy Merlin",
        carrier=None,
        items=("Cordless drill", "Drill bits"),
    )
    await env.start_doorstep(**{CONF_MUTED_SHOPS: ["Fnac"], CONF_ITEM_NAMES: True})
    await env.goto(at(12))

    await env.ring()

    shared = "Did the Leroy Merlin parcel arrive?\nCordless drill +1 more"
    assert [payload["message"] for payload in heard(ipad)] == [shared]
    assert sorted(payload["message"] for payload in heard(pixel)) == [
        shared,
        "Did the Secret Shop parcel arrive?",
    ]
    assert len(muted.home_events) == 1


async def test_quiet_hours_hold_the_question(env: World) -> None:
    """It goes as they end, while the parcel is still to come."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    env.parcel(eta=on(), merchant="Leroy Merlin", carrier=None)
    came = env.parcel(eta=on(), merchant="IKEA", carrier=None)
    await env.start_doorstep(**{CONF_QUIET_START: "21:00:00"})
    await env.goto(at(21, 30))
    await env.ring()
    assert heard(ipad) == []

    await env.goto(at(23))
    env.change(came, S.DELIVERED)
    await env.settle()
    await env.goto(at(7, 59, day=NEXT_DAY))
    assert heard(ipad) == []

    await env.goto(at(8, day=NEXT_DAY))
    [question] = heard(ipad)
    assert (question["title"], question["message"]) == (
        "Doorbell rang yesterday at 21:30",
        "Did the Leroy Merlin parcel arrive?",
    )


async def test_no_question_while_phone_notifications_are_off(env: World) -> None:
    """The note stays."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    parcel = env.parcel(eta=on(), merchant="Leroy Merlin", carrier=None)
    await env.start_doorstep()
    await env.host.notifier.async_set_live_activities(False)
    await env.goto(at(12))

    await env.ring()

    assert heard(ipad) == []
    assert len(parcel.home_events) == 1


# -- Nobody home --------------------------------------------------------------


async def test_nobody_home_as_a_parcel_goes_out(env: World) -> None:
    """Once per parcel a day, with Manage delivery and Mute this shop.

    The alert leaves the phones once the parcel is delivered.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    pixel = env.phone("Sam Pixel", SAM, "android")
    parcel = amazon_parcel(env, eta=on())
    await env.start_doorstep(**{CONF_DOORBELLS: [], CONF_NOBODY_HOME: True})
    await env.goto(at(9, 30))
    await env.everyone("not_home")
    assert heard(ipad) == []

    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()

    [alert] = heard(ipad)
    [sams] = heard(pixel)
    assert titles(alert) == ["Manage delivery", "Mute this shop"]
    assert titles(sams) == ["Manage delivery"]
    alert["data"].pop("actions")
    sams["data"].pop("actions")
    tag = away_tag(alert)
    message = "Your Amazon parcel is out for delivery with DPD."
    assert alert == {
        "title": "Nobody's home",
        "message": message,
        "data": {"tag": tag, "url": link_of(parcel), "push": URGENT},
    }
    assert sams == {
        "title": "Nobody's home",
        "message": message,
        "data": {
            "tag": tag,
            "clickAction": link_of(parcel),
            "notification_icon": "mdi:home-export-outline",
            "color": "#039BE5",
            **URGENT_ANDROID,
        },
    }

    await env.goto(at(10))
    env.change(parcel, S.OUT_FOR_DELIVERY, eta=window(12, 14))
    await env.settle()
    assert heard(ipad) == []

    env.change(parcel, S.DELIVERED)
    await env.settle()
    assert heard(ipad) == heard(pixel) == [cleared(tag)]


async def test_unknown_presence_counts_as_maybe_home(env: World) -> None:
    """Someone unknown or unavailable may be home; everyone leaving alerts."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    amazon_parcel(env, S.OUT_FOR_DELIVERY, on())
    await env.start_doorstep(**{CONF_DOORBELLS: [], CONF_NOBODY_HOME: True})
    await env.goto(at(10))
    env.presence("not_home", ALEX)
    env.presence("Work", SAM)
    env.presence(STATE_UNKNOWN, JO)
    await env.settle()
    assert heard(ipad) == []
    env.presence(STATE_UNAVAILABLE, JO)
    await env.settle()
    assert heard(ipad) == []

    env.presence("School", JO)
    await env.settle()
    [alert] = heard(ipad)
    assert alert["message"] == "Your Amazon parcel is out for delivery with DPD."


async def test_only_the_people_chosen_count(env: World) -> None:
    """Jo, at home, isn't one of them."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    amazon_parcel(env, S.OUT_FOR_DELIVERY, on())
    await env.start_doorstep(
        **{
            CONF_DOORBELLS: [],
            CONF_NOBODY_HOME: True,
            CONF_NOBODY_HOME_PERSONS: [ALEX, SAM],
        }
    )
    await env.goto(at(10))
    env.presence("not_home", ALEX, SAM)
    await env.settle()
    assert [payload["title"] for payload in heard(ipad)] == ["Nobody's home"]


async def test_nobody_home_as_a_time_window_starts(env: World) -> None:
    """Leaving during a window doesn't alert; going out while nobody's home does."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    first = amazon_parcel(env, eta=window(14, 16))
    second = amazon_parcel(env, eta=window(15, 17), number=1)
    await env.start_doorstep(**{CONF_DOORBELLS: [], CONF_NOBODY_HOME: True})
    await env.goto(at(10))
    await env.everyone("not_home")
    assert heard(ipad) == []

    await env.goto(at(14))
    [alert] = heard(ipad)
    assert alert["data"]["url"] == link_of(first)
    assert (
        alert["message"] == "Your Amazon parcel is expected 14:00\u201316:00 with DPD."
    )
    assert "push" not in alert["data"]

    await env.goto(at(14, 30))
    env.presence("home", ALEX)
    await env.settle()
    await env.goto(at(15))
    await env.goto(at(15, 30))
    env.presence("not_home", ALEX)
    await env.settle()
    assert heard(ipad) == []

    await env.goto(at(15, 40))
    env.change(second, S.OUT_FOR_DELIVERY, eta=window(15, 17))
    await env.settle()
    [out] = heard(ipad)
    assert away_tag(out) != away_tag(alert)
    assert (out["data"]["url"], out["message"]) == (
        link_of(second),
        "Your Amazon parcel is out for delivery with DPD.",
    )


async def test_nobody_home_waits_for_the_end_of_quiet_hours(env: World) -> None:
    """What they held goes as they end."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    env.freezer.move_to(at(7))
    parcel = amazon_parcel(env, eta=on())
    await env.start_doorstep(**{CONF_DOORBELLS: [], CONF_NOBODY_HOME: True})
    await env.everyone("not_home")
    await env.goto(at(7, 30))
    env.change(parcel, S.OUT_FOR_DELIVERY)
    await env.settle()
    assert heard(ipad) == []

    await env.goto(at(8))
    assert [payload["title"] for payload in heard(ipad)] == ["Nobody's home"]


async def test_a_ring_while_nobody_is_home(env: World) -> None:
    """It says so once per ring, naming the parcel, and asks nothing.

    Not during quiet hours.
    """
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    out = track(amazon_parcel(env, S.OUT_FOR_DELIVERY, on()))
    env.parcel(eta=on(), merchant="Leroy Merlin", carrier=None)
    await env.start_doorstep(**{CONF_NOBODY_HOME: True})
    await env.goto(at(9, 30))
    await env.everyone("not_home")
    heard(ipad)

    await env.goto(at(14, 46))
    await env.ring()
    [ring] = heard(ipad)
    assert titles(ring) == ["Manage delivery"]
    ring["data"].pop("actions")
    assert ring == {
        "title": "Doorbell rang. Nobody's home.",
        "message": "It may be your Amazon parcel, out for delivery with DPD (+1 more).",
        "data": {"tag": "parcels-away-ring", "url": link_of(out), "push": URGENT},
    }

    await env.goto(at(14, 50))
    await env.ring()
    assert heard(ipad) == []
    await env.goto(at(15))
    await env.ring()
    assert [payload["title"] for payload in heard(ipad)] == [
        "Doorbell rang. Nobody's home."
    ]

    env.presence("home", ALEX)
    await env.settle()
    await env.goto(at(15, 20))
    await env.ring()
    assert [payload["message"] for payload in heard(ipad)] == [
        "Did the Leroy Merlin parcel arrive?"
    ]

    env.presence("not_home", ALEX)
    await env.settle()
    await env.goto(at(22, 30))
    await env.ring()
    assert heard(ipad) == []
    assert len(out.home_events) == 4


async def test_nothing_says_whether_anyone_was_home(env: World) -> None:
    """Neither what's stored nor the diagnostics."""
    ipad = env.phone("Alex iPad", ALEX, "ipad")
    amazon_parcel(env, S.OUT_FOR_DELIVERY, on())
    amazon_parcel(env, eta=window(14, 16), number=1)
    doorstep = await env.start_doorstep(**{CONF_NOBODY_HOME: True})
    await env.goto(at(10))
    await env.everyone("not_home")
    await env.goto(at(14))
    await env.goto(at(14, 46))
    await env.ring()
    assert [payload["title"] for payload in heard(ipad)] == [
        "Nobody's home",
        "Nobody's home",
        "Doorbell rang. Nobody's home.",
    ]

    stored = env.host.data.engine["doorstep"]
    assert set(stored) == {"questions", "windows"}
    assert stored["questions"] == {}
    text = json.dumps(
        [env.host.data.engine, [p.as_dict() for p in env.host.data.parcels.values()]]
    )
    for word in ("not_home", "away", ALEX, SAM, JO):
        assert word not in text
    diagnostics = doorstep.diagnostics()
    assert diagnostics["doorbells"] == 1
    assert diagnostics["notes"] == 2
    assert "away" not in json.dumps(diagnostics)


# -- Kept with the parcel -------------------------------------------------------


def test_notes_are_kept_and_merged() -> None:
    """Each once, the newest 20, through a save; damaged ones are dropped."""
    data = ParcelsData()
    moments = [at(10, minute) for minute in range(25)]
    first = Parcel(id="p_1", created=at(9), updated=at(9))
    first.home_events = home_events(
        [HomeEvent(at=moment, kind="doorbell") for moment in moments]
    )
    second = Parcel(id="p_2", created=at(9), updated=at(9))
    second.home_events = [
        HomeEvent(at=moments[-1], kind="doorbell"),
        HomeEvent(at=at(11), kind="camera"),
    ]
    data.parcels = {first.id: first, second.id: second}
    assert len(first.home_events) == MAX_HOME_EVENTS
    assert first.home_events[0].at == moments[5]

    stored = first.as_dict()
    stored["home_events"] += [
        {"at": "not a time", "kind": "doorbell"},
        {"at": at(12).isoformat(), "kind": "drone"},
        "ring",
    ]
    assert Parcel.from_dict(stored).home_events == first.home_events
    assert "home_events" not in Parcel(id="p_3", created=at(9), updated=at(9)).as_dict()

    merge_parcels(data, first.id, [second.id], at(12))
    assert [note.kind for note in first.home_events][-2:] == ["doorbell", "camera"]
    assert len(first.home_events) == MAX_HOME_EVENTS
    assert first.home_events[-1] == HomeEvent(at=at(11), kind="camera")


async def test_a_ring_in_home_assistant(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Chosen in the options, a ring shows on the parcel's timeline.

    Before the delivery it was, when the user says so.
    """
    await hass.config.async_set_time_zone("Europe/Lisbon")
    freezer.move_to(at(14, 40))
    hass.states.async_set(DOORBELL, STATE_UNKNOWN, {"device_class": "doorbell"})
    hub = add_hub(hass)
    engine = await async_setup_parcels(hass)
    parcel_id = engine.add_parcel("PX1234567890", merchant="Leroy Merlin")
    engine.update(parcel_id, {"eta_start": DAY.isoformat()})
    hass.config_entries.async_update_entry(
        hub, options={**hub.options, CONF_DOORBELLS: [DOORBELL]}
    )
    await hass.async_block_till_done()
    freezer.move_to(at(14, 46))
    hass.states.async_set(
        DOORBELL, dt_util.utcnow().isoformat(), {"event_type": "ring"}
    )
    await hass.async_block_till_done()

    parcel = engine.data.parcels[parcel_id]
    shown = parcel_json(parcel, SYSTEM_VIEWER)
    assert dt_util.parse_datetime(shown["home_event_at"]) == at(14, 46)
    rows = details(engine, parcel, SYSTEM_VIEWER)["timeline"]
    assert rows[-1] == {
        "time": dt_util.as_utc(at(14, 46)).isoformat(),
        "status": "home",
        "home": "doorbell",
        "source": "home",
        "label": "",
        "undated": False,
        "timeless": False,
    }

    freezer.move_to(at(15, 10))
    engine.mark_delivered(parcel_id, at(14, 46))
    await hass.async_block_till_done()
    rows = details(engine, parcel, SYSTEM_VIEWER)["timeline"]
    assert [(row["status"], row["source"]) for row in rows][-2:] == [
        ("home", "home"),
        ("delivered", "manual"),
    ]
    assert parcel.state.delivered_at == at(14, 46)
    [stored] = [
        item for item in engine.data.as_dict()["parcels"] if item["id"] == parcel_id
    ]
    assert stored["home_events"] == [
        {"at": dt_util.as_utc(at(14, 46)).isoformat(), "kind": "doorbell"}
    ]
