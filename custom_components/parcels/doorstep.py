"""What Home Assistant sees at the door, and the alert when nobody's home.

Both are options of the hub, off by default.

The door
    Doorbells: event entities of the doorbell device class; any event
    counts. Sensors: binary sensors, such as a mailbox sensor; turning on
    counts. Cameras: event entities whose event types include "package";
    only a package counts. With none chosen, nothing is watched, and
    Parcels' own entities never are. An event more than 2 minutes old when
    it shows, as one restored at a restart, doesn't count.
Which parcels
    Those still to come on the day of the ring, as the sensors and Live
    Activities count them: on the last day of their estimate, the day of a
    next attempt, or out for delivery since that day. A ring counts within
    30 minutes of a parcel's time window, from when it went out for
    delivery to the end of the day, and otherwise between the start time
    and the cut-off of Live Activities. Archived parcels don't count.
The note
    Each such parcel gets a note on its timeline, "Doorbell rang", "Package
    seen" or "Sensor triggered", with the time; rings within 10 minutes of a
    note, before or after it, make no other, and the note keeps the first
    ring's time, as one arriving late may be earlier. A note is never a
    status: it changes no expected day, attention, merge or Live Activity,
    and nothing about the door, the device or a camera's picture is kept.
The question
    For a parcel without carrier tracking, which no tracker or carrier
    e-mail follows, as Amazon's own drivers' or a shop's own transport's,
    the phones that get its notifications ask "Doorbell rang at 14:46" and
    "Did the Leroy Merlin parcel arrive?", with Delivered (marked delivered
    at the time of the ring, with Undo on the page) and Not yet (nothing
    changes). Once per parcel a day, one notification per parcel, grouped
    in one thread; never for a muted shop's or carrier's parcel. During
    quiet hours it waits for their end, while the parcel is still to come.
    Item names follow the option, on another line. The question leaves the
    phones once the parcel is no longer to come, as when someone answered
    Delivered, or once its shop or carrier is muted, and two days after the
    ring. It's asked, and kept, the same whoever is home: only its title
    says when nobody is.
One alert
    The doorstep's notifications come quietly to a phone that heard an
    alert from Parcels in the last 2 minutes, as the first question of a
    ring or a parcel's news (see "One alert at a time" in :mod:`.notifier`).
    What waited goes 10 seconds after quiet hours end, and alerts as
    parcels go out wait for the notifier to tell the phones of the parcels:
    they come after that news, quietly where it alerted.
Never
    A ring, a sensor or a camera marks a parcel delivered by itself.

Nobody home
    The people chosen, everyone by default, children included. Someone whose
    presence is unknown or unavailable may be home, so no alert; people
    removed since don't count. Once per parcel a day, the phones that get a
    parcel's notifications hear "Nobody's home" and "Your Amazon parcel is
    out for delivery with CTT Expresso.", with Manage delivery, else Open
    order, and Mute this shop: when a parcel still to come today is out for
    delivery while nobody's home, as it goes out or as everyone leaves, or
    when its time window starts while nobody's home. Outside quiet hours;
    at their end for what they held; never for a muted shop's or carrier's
    parcel. A window that started during quiet hours counts as they end.
    The alert leaves the phones once the parcel is no longer to come or is
    muted, and the next day. With the door watched, a ring while nobody's
    home asks its questions with "Doorbell rang at 14:46. Nobody's home."
    as their title, and says "Doorbell rang. Nobody's home." once per ring
    of the other parcels it counts for, those it asks nothing about,
    naming the first, with its link; that alert leaves a phone once the
    parcel it names there is no longer to come or is muted, and the next
    day. During quiet hours it doesn't go, and the questions wait as any
    do, without saying it.
Privacy
    Parcels keeps no location, and nothing it stores depends on whether
    anyone is home: it reads presence when it needs it, asks and keeps the
    doorbell's questions the same either way, and keeps the nobody-home
    and ring alerts it sent, and their buttons, in memory only (see
    :mod:`.buttons`). After a restart one may come again, in the earlier
    one's place, and one sent before it stays on the phones until replaced
    or dismissed.

The questions sent are kept with the engine data, by parcel and day, with
the phones they went to, and so is each time window that was looked at.
"""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
import json
import logging
from typing import TYPE_CHECKING, Any, Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    STATE_HOME,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    CoreState,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    TrackStates,
    async_track_point_in_utc_time,
    async_track_state_change_event,
    async_track_state_change_filtered,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .buttons import offers
from .const import (
    CONF_DOOR_SENSORS,
    CONF_DOORBELLS,
    CONF_NOBODY_HOME,
    CONF_NOBODY_HOME_PERSONS,
    CONF_PACKAGE_CAMERAS,
    DEFAULT_NOBODY_HOME,
    DOMAIN,
    SIGNAL_DATA_UPDATED,
    ParcelStatus,
)
from .interruptions import mark_time_sensitive, time_sensitive
from .models import (
    HOME_CAMERA,
    HOME_DOORBELL,
    HOME_KINDS,
    HOME_SENSOR,
    HomeEvent,
    Parcel,
    Source,
    dt_from_str,
    dt_to_str,
    home_events,
    is_carrier_mail,
    local_date,
    one_day,
    shown_items,
)
from .notifier import (
    CLEAR_NOTIFICATION,
    DEFAULT_COLOR,
    DeviceKind,
    describe_error,
    window_text,
)
from .parsers.base import Eta
from .summary import carrier_label, expected_day

if TYPE_CHECKING:
    from .engine import ParcelsEngine
    from .notifier import Notifier

_LOGGER = logging.getLogger(__name__)

S = ParcelStatus

STATE_KEY: Final = "doorstep"
# Rings this close to a note make no other, and the same alert.
CLUSTER: Final = timedelta(minutes=10)
# How far around a parcel's time window a ring counts.
WINDOW_MARGIN: Final = timedelta(minutes=30)
# An event further than this from now when it shows is an old one.
FRESH: Final = timedelta(minutes=2)
PACKAGE_EVENT: Final = "package"
QUESTION_TAG_PREFIX: Final = "parcels-doorbell-"
QUESTION_GROUP: Final = "parcels-doorbell"
AWAY_TAG_PREFIX: Final = "parcels-away-"
AWAY_RING_TAG: Final = "parcels-away-ring"
DOORBELL_ICON: Final = "mdi:doorbell"
AWAY_ICON: Final = "mdi:home-export-outline"
DEBOUNCE_COOLDOWN: Final = 10.0
# What waited goes this long after quiet hours end, and after the devices
# were told of the parcels: after their news, and quietly where that alerted.
SETTLE_WAIT: Final = timedelta(seconds=DEBOUNCE_COOLDOWN)
MAX_NAME: Final = 30
NOBODY_HOME: Final = "Nobody's home"
# What each kind of note says, and the question and the ring alert after it.
NOTE_TEXTS: Final[dict[str, str]] = {
    HOME_DOORBELL: "Doorbell rang",
    HOME_SENSOR: "Sensor triggered",
    HOME_CAMERA: "Package seen",
}
_TRACKERS: Final = frozenset({Source.SEVENTEENTRACK, Source.PARCELAPP})
_COMING: Final = frozenset(
    {S.ORDERED, S.SHIPPED, S.IN_TRANSIT, S.OUT_FOR_DELIVERY, S.ATTEMPTED, S.EXCEPTION}
)
_ABSENT: Final = frozenset({STATE_UNKNOWN, STATE_UNAVAILABLE})
_KINDS: Final = frozenset(kind.value for kind in DeviceKind)


def _ids(value: Any) -> list[str]:
    """Return the entity IDs of an option, each once."""
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(item for item in value if isinstance(item, str) and item))


def _clean(value: Any, limit: int = MAX_NAME) -> str:
    text = " ".join(str(value or "").split())
    return text[: limit - 1].rstrip() + "\u2026" if len(text) > limit else text


def _hm(moment: datetime) -> str:
    return dt_util.as_local(moment).strftime("%H:%M")


def _short(parcel_id: str) -> str:
    return parcel_id.removeprefix("p_")


def _kind(value: str) -> DeviceKind:
    try:
        return DeviceKind(value)
    except ValueError:
        return DeviceKind.OTHER


def _coming(parcel: Parcel | None) -> bool:
    """Return True for a parcel still to come: not put away, delivered or gone."""
    return (
        parcel is not None
        and parcel.archived is None
        and parcel.state.status in _COMING
    )


def carrier_tracked(parcel: Parcel) -> bool:
    """Return True when a tracker or the carrier's own e-mails follow a parcel."""
    return any(event.source in _TRACKERS for event in parcel.events) or any(
        origin.source in _TRACKERS or is_carrier_mail(origin)
        for origin in parcel.origins.values()
    )


def window_of(
    eta: Eta | None, day: date, start: datetime, cutoff: datetime
) -> tuple[datetime, datetime] | None:
    """Return a parcel's time window on a day, or None.

    Without its start, the window runs from the start time of Live
    Activities; without its end, to their cut-off.
    """
    if (
        eta is None
        or eta.end != day
        or (eta.window_start is None and eta.window_end is None)
    ):
        return None
    zone = dt_util.get_default_time_zone()
    low = (
        datetime.combine(day, eta.window_start, tzinfo=zone)
        if eta.window_start
        else start
    )
    high = (
        datetime.combine(day, eta.window_end, tzinfo=zone) if eta.window_end else cutoff
    )
    return (low, high) if high > low else None


def ring_counts(
    parcel: Parcel, at: datetime, start: datetime, cutoff: datetime
) -> bool:
    """Return True when a ring may be a parcel's delivery.

    ``start`` and ``cutoff`` are the times of Live Activities on the ring's
    day. See the module's docstring.
    """
    if parcel.archived is not None:
        return False
    day = local_date(at)
    state = parcel.state
    expected = expected_day(state, day)
    if expected is None or expected[0] != day:
        return False
    if state.status is S.OUT_FOR_DELIVERY:
        since = state.status_time
        if since is None or local_date(since) != day or at >= since:
            return True
    bounds = window_of(expected[1], day, start, cutoff)
    if bounds is not None:
        return bounds[0] - WINDOW_MARGIN <= at <= bounds[1] + WINDOW_MARGIN
    return start <= at < cutoff


def add_note(parcel: Parcel, kind: str, at: datetime) -> bool:
    """Note a ring on a parcel; return True when its notes changed.

    A ring within 10 minutes of a note of its kind, before or after it, makes
    no other: the note keeps the earlier time, as a ring may arrive late.
    """
    notes = parcel.home_events
    near = next(
        (note for note in notes if note.kind == kind and abs(at - note.at) < CLUSTER),
        None,
    )
    if near is not None and near.at <= at:
        return False
    kept = [note for note in notes if note is not near]
    parcel.home_events = home_events(kept, [HomeEvent(at=at, kind=kind)])
    return True


def _items(parcel: Parcel, enabled: bool) -> str | None:
    """Return the items a notification names, as the option allows."""
    if not enabled or parcel.private or not (items := shown_items(parcel)):
        return None
    item, more = _clean(items[0]), len(items) - 1
    return f"{item} +{more} more" if more else item


def _name(parcel: Parcel) -> str:
    """Return a parcel's shop, else its carrier, else nothing."""
    state = parcel.state
    return _clean(state.merchant) or _clean(carrier_label(state))


def question_title(kind: str, at: datetime, today: date, away: bool = False) -> str:
    """Return the question's title: "Doorbell rang at 14:46".

    "Doorbell rang yesterday at 23:30" when quiet hours held it overnight;
    "Doorbell rang at 14:46. Nobody's home." when it goes at once while
    nobody's home.
    """
    when = "yesterday at" if local_date(at) < today else "at"
    text = f"{NOTE_TEXTS[kind]} {when} {_hm(at)}"
    return f"{text}. {NOBODY_HOME}." if away else text


def question_message(parcel: Parcel, items: str | None = None) -> str:
    """Return the question: "Did the Leroy Merlin parcel arrive?"."""
    name = _name(parcel)
    text = f"Did the {name} parcel arrive?" if name else "Did your parcel arrive?"
    return f"{text}\n{items}" if items else text


def _describe(parcel: Parcel, eta: Eta | None, day: date) -> tuple[str, str]:
    """Return how an alert names a parcel, and what it does today.

    As "your Amazon parcel" and "out for delivery with CTT Expresso", or
    "expected 10:00-12:00 with DPD".
    """
    state = parcel.state
    shop, carrier = _clean(state.merchant), _clean(carrier_label(state))
    name = shop or carrier
    subject = f"your {name} parcel" if name else "your parcel"
    if state.status is S.OUT_FOR_DELIVERY:
        doing = "out for delivery"
    elif eta is not None and eta.end == day and (window := window_text(eta)):
        doing = f"expected {window}"
    else:
        doing = "expected today"
    if shop and carrier and carrier.casefold() != shop.casefold():
        doing = f"{doing} with {carrier}"
    return subject, doing


def away_message(parcel: Parcel, eta: Eta | None, day: date) -> str:
    """Return the nobody-home alert: "Your Amazon parcel is out for delivery."."""
    subject, doing = _describe(parcel, eta, day)
    return f"{subject[0].upper()}{subject[1:]} is {doing}."


def ring_away_message(parcel: Parcel, eta: Eta | None, day: date, more: int = 0) -> str:
    """Return what a ring while nobody's home says of the parcels of the day."""
    subject, doing = _describe(parcel, eta, day)
    others = f" (+{more} more)" if more else ""
    return f"It may be {subject}, {doing}{others}."


def _payload(
    kind: DeviceKind,
    *,
    title: str,
    message: str,
    tag: str,
    url: str,
    icon: str,
    actions: Sequence[Mapping[str, Any]] = (),
    group: str | None = None,
    urgent: bool = False,
) -> dict[str, Any]:
    """Return a notification for a device: a tap opens the parcel's details."""
    data: dict[str, Any] = {"tag": tag}
    if group:
        data["group"] = group
    if actions:
        data["actions"] = [dict(action) for action in actions]
    if kind is DeviceKind.ANDROID:
        data["clickAction"] = url
        data["notification_icon"] = icon
        data["color"] = DEFAULT_COLOR
    else:
        data["url"] = url
    if urgent:
        mark_time_sensitive(data, android=kind is DeviceKind.ANDROID)
    return {"title": title, "message": message, "data": data}


def _day(value: Any) -> str | None:
    try:
        return date.fromisoformat(value).isoformat() if isinstance(value, str) else None
    except ValueError:
        return None


def _devices(value: Any) -> dict[str, str]:
    """Return the phones a notification went to: their notify services and kinds."""
    if not isinstance(value, Mapping):
        return {}
    return {
        service: kind
        for service, kind in value.items()
        if isinstance(service, str) and service and kind in _KINDS
    }


def _sanitize(raw: Any) -> dict[str, Any]:
    """Return the stored questions and windows, without damaged ones."""
    state: dict[str, Any] = {"questions": {}, "windows": {}}
    if not isinstance(raw, Mapping):
        return state
    questions = raw.get("questions")
    for parcel_id, record in (
        questions.items() if isinstance(questions, Mapping) else ()
    ):
        if not isinstance(parcel_id, str) or not isinstance(record, Mapping):
            continue
        day = _day(record.get("day"))
        at = dt_from_str(record.get("at"))
        if day is None or at is None or record.get("kind") not in HOME_KINDS:
            continue
        state["questions"][parcel_id] = {
            "day": day,
            "at": dt_to_str(at),
            "kind": record["kind"],
            "sent": record.get("sent") is True,
            "devices": _devices(record.get("devices")),
            "cleared": record.get("cleared") is True,
        }
    windows = raw.get("windows")
    for parcel_id, value in windows.items() if isinstance(windows, Mapping) else ():
        if isinstance(parcel_id, str) and isinstance(value, str) and value:
            state["windows"][parcel_id] = value
    return state


@dataclass(slots=True)
class _Alert:
    """A nobody-home alert sent, kept in memory only."""

    day: str
    devices: dict[str, str] = field(default_factory=dict)
    cleared: bool = False


@dataclass(frozen=True, slots=True)
class _Ring:
    """A ring alert on a device, kept in memory only: the parcel it names."""

    day: str
    parcel: str
    kind: str


class Doorstep:
    """Watch the door and who's home, for the parcels of the day."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, engine: ParcelsEngine
    ) -> None:
        """Initialise the doorstep of the hub entry."""
        self.hass = hass
        self.entry = entry
        self._engine = engine
        self._state: dict[str, Any] = {}
        self._saved: str | None = None
        self._lock = asyncio.Lock()
        self._debouncer: Debouncer[Coroutine[Any, Any, None]] | None = None
        self._unsub_timer: CALLBACK_TYPE | None = None
        self._unsub_started: CALLBACK_TYPE | None = None
        self._unsub_doors: CALLBACK_TYPE | None = None
        self._unsub_people: CALLBACK_TYPE | None = None
        self._watched: tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]] = (
            (),
            (),
            (),
        )
        # The nobody-home alerts sent, by parcel, and the ring alerts, by
        # notify service: never stored, as they'd tell when nobody was home.
        self._away: dict[str, _Alert] = {}
        self._rings: dict[str, _Ring] = {}
        # When the last rings began: a ring while nobody's home says so once.
        self._cluster: datetime | None = None
        self._ready = False
        self._stopped = False

    @property
    def _data(self) -> dict[str, Any]:
        """Return the questions and windows, kept in the engine data."""
        engine = self._engine.data.engine
        if engine.get(STATE_KEY) is not self._state:
            self._state = _sanitize(engine.get(STATE_KEY))
            engine[STATE_KEY] = self._state
            if self._saved is None:
                self._saved = json.dumps(self._state, sort_keys=True)
        return self._state

    @property
    def _notifier(self) -> Notifier | None:
        return self._engine.notifier

    @property
    def nobody_home_enabled(self) -> bool:
        """Return True when the hub option asks for the nobody-home alert."""
        return self.entry.options.get(CONF_NOBODY_HOME, DEFAULT_NOBODY_HOME) is True

    def _doors(self) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
        """Return the doorbells, sensors and cameras chosen.

        Parcels' own entities never count: they'd note its own deliveries.
        """
        options = self.entry.options
        registry = er.async_get(self.hass)

        def chosen(key: str) -> tuple[str, ...]:
            return tuple(
                entity
                for entity in _ids(options.get(key))
                if (found := registry.async_get(entity)) is None
                or found.platform != DOMAIN
            )

        return (
            chosen(CONF_DOORBELLS),
            chosen(CONF_DOOR_SENSORS),
            chosen(CONF_PACKAGE_CAMERAS),
        )

    async def async_start(self) -> None:
        """Start watching, now or as soon as Home Assistant has started."""
        if self._debouncer is not None:
            return
        self._stopped = False
        self._debouncer = Debouncer(
            self.hass,
            _LOGGER,
            cooldown=DEBOUNCE_COOLDOWN,
            immediate=False,
            function=self._async_evaluate,
        )
        self._subscribe()
        if self.hass.state is CoreState.running:
            await self._async_evaluate()
        else:
            self._unsub_started = async_at_started(self.hass, self._async_hass_started)

    async def _async_hass_started(self, _hass: HomeAssistant) -> None:
        self._unsub_started = None
        await self._async_evaluate()

    async def async_stop(self) -> None:
        """Stop watching; what was sent stays on the devices."""
        self._stopped = True
        if self._unsub_started is not None:
            self._unsub_started()
            self._unsub_started = None
        self._unsubscribe()
        self._cancel_timer()
        if self._debouncer is not None:
            self._debouncer.async_shutdown()
            self._debouncer = None
        async with self._lock:
            self._cancel_timer()
            self._save_if_changed()

    @callback
    def async_parcels_changed(self) -> None:
        """Look again shortly after the parcels or the options changed."""
        if self._stopped or self._debouncer is None:
            return
        self._subscribe()
        if self._ready:
            self._debouncer.async_schedule_call()

    def diagnostics(self) -> dict[str, Any]:
        """Return counts for the diagnostics: no names, people or presence."""
        doorbells, sensors, cameras = self._doors()
        today = local_date(dt_util.utcnow()).isoformat()
        questions = self._data["questions"].values()
        return {
            "doorbells": len(doorbells),
            "sensors": len(sensors),
            "cameras": len(cameras),
            "nobody_home": self.nobody_home_enabled,
            "people_chosen": len(
                _ids(self.entry.options.get(CONF_NOBODY_HOME_PERSONS))
            ),
            "notes": sum(
                len(parcel.home_events) for parcel in self._engine.data.parcels.values()
            ),
            "questions_today": sum(1 for record in questions if record["day"] == today),
            "questions_waiting": sum(1 for record in questions if not record["sent"]),
        }

    # -- Watching -----------------------------------------------------------

    @callback
    def _subscribe(self) -> None:
        """Watch the entities chosen, and the people for the nobody-home alert."""
        doors = self._doors()
        if doors != self._watched:
            if self._unsub_doors is not None:
                self._unsub_doors()
                self._unsub_doors = None
            self._watched = doors
            if entity_ids := sorted({entity for kind in doors for entity in kind}):
                self._unsub_doors = async_track_state_change_event(
                    self.hass, entity_ids, self._async_door_changed
                )
        if self.nobody_home_enabled and self._unsub_people is None:
            self._unsub_people = async_track_state_change_filtered(
                self.hass, TrackStates(False, set(), {"person"}), self._async_person
            ).async_remove
        elif not self.nobody_home_enabled and self._unsub_people is not None:
            self._unsub_people()
            self._unsub_people = None

    @callback
    def _unsubscribe(self) -> None:
        for unsub in (self._unsub_doors, self._unsub_people):
            if unsub is not None:
                unsub()
        self._unsub_doors = self._unsub_people = None
        self._watched = ((), (), ())

    @callback
    def _async_person(self, event: Event[EventStateChangedData]) -> None:
        """Look again shortly after someone came or left; not on each GPS fix."""
        old, new = event.data["old_state"], event.data["new_state"]
        if old is not None and new is not None and old.state == new.state:
            return
        if not self._stopped and self._ready and self._debouncer is not None:
            self._debouncer.async_schedule_call()

    @callback
    def _async_door_changed(self, event: Event[EventStateChangedData]) -> None:
        """Note a ring, a sensor or a camera's package near today's deliveries."""
        ring = self._ring(
            event.data["entity_id"], event.data["old_state"], event.data["new_state"]
        )
        if ring is not None and not self._stopped:
            self.hass.async_create_task(self._async_ring(*ring), eager_start=True)

    def _ring(
        self, entity_id: str, old: State | None, new: State | None
    ) -> tuple[str, datetime] | None:
        """Return the kind and the time of what a state change at the door was."""
        if old is None or new is None:
            return None
        doorbells, sensors, cameras = self._watched
        if entity_id in sensors:
            if old.state == STATE_OFF and new.state == STATE_ON:
                return HOME_SENSOR, new.last_changed
            return None
        if new.state in _ABSENT or new.state == old.state:
            return None
        at = dt_util.parse_datetime(new.state)
        if at is None or at.tzinfo is None or abs(dt_util.utcnow() - at) > FRESH:
            return None
        if entity_id in cameras and new.attributes.get("event_type") == PACKAGE_EVENT:
            return HOME_CAMERA, at
        if entity_id in doorbells:
            return HOME_DOORBELL, at
        return None

    def _nobody_home(self) -> bool:
        """Return True when every person who counts is known to be away.

        Read now, never kept: anyone unknown or unavailable may be home.
        """
        chosen = _ids(self.entry.options.get(CONF_NOBODY_HOME_PERSONS))
        people = chosen or self.hass.states.async_entity_ids("person")
        states = [
            state
            for person in people
            if (state := self.hass.states.get(person)) is not None
        ]
        return bool(states) and all(
            state.state != STATE_HOME and state.state not in _ABSENT for state in states
        )

    # -- A ring -------------------------------------------------------------

    async def _async_ring(self, kind: str, at: datetime) -> None:
        async with self._lock:
            if self._stopped:
                return
            try:
                await self._async_ring_locked(kind, at)
            except Exception as err:
                _LOGGER.error(
                    "Noting a ring at the door failed: %s", describe_error(err)
                )
            finally:
                self._save_if_changed()

    async def _async_ring_locked(self, kind: str, at: datetime) -> None:
        notifier = self._notifier
        if notifier is None:
            return
        day = local_date(at)
        start, cutoff = notifier.activity_window(day)
        with one_day():
            counted = [
                parcel
                for parcel in self._engine.data.parcels.values()
                if ring_counts(parcel, at, start, cutoff)
            ]
            noted = [parcel for parcel in counted if add_note(parcel, kind, at)]
            muting = notifier.muting()
            candidates = [
                parcel for parcel in counted if not muting.mutes(parcel.state)
            ]
            untracked = [parcel for parcel in candidates if not carrier_tracked(parcel)]
            etas = {
                parcel.id: (
                    found[1] if (found := expected_day(parcel.state, day)) else None
                )
                for parcel in candidates
            }
        if noted:
            self._engine.async_schedule_save()
            async_dispatcher_send(self.hass, SIGNAL_DATA_UPDATED)
        # Rings within 10 minutes of the first, before or after it, are one.
        new_cluster = self._cluster is None or abs(at - self._cluster) >= CLUSTER
        if new_cluster or (self._cluster is not None and at < self._cluster):
            self._cluster = at
        if not candidates or not notifier.live_activities_enabled:
            return
        # Read now, never kept: it changes what the phones are told, never
        # what's stored.
        away = self.nobody_home_enabled and self._nobody_home()
        asked: set[str] = set()
        for parcel in untracked:
            if await self._async_ask(parcel, kind, at, day, away=away):
                asked.add(parcel.id)
        others = [parcel for parcel in candidates if parcel.id not in asked]
        if away and others and new_cluster and not notifier.quiet_now():
            await self._async_ring_away(kind, others, etas, day)

    async def _async_ask(
        self, parcel: Parcel, kind: str, at: datetime, day: date, *, away: bool
    ) -> bool:
        """Ask once a day whether a parcel without carrier tracking came.

        Return True when it's asked now, or once quiet hours end. ``away``
        changes only the title of a question that goes now.
        """
        questions = self._data["questions"]
        record = questions.get(parcel.id)
        if record is not None and record["day"] == day.isoformat():
            return False
        if record is not None:
            # Yesterday's question gives way to today's, in its place.
            await self._async_take_off(parcel.id, record)
        record = questions[parcel.id] = {
            "day": day.isoformat(),
            "at": dt_to_str(at),
            "kind": kind,
            "sent": False,
            "devices": {},
            "cleared": False,
        }
        notifier = self._notifier
        if notifier is None:
            return True
        if notifier.quiet_now():
            # It waits for the end of quiet hours.
            if self._debouncer is not None:
                self._debouncer.async_schedule_call()
            return True
        await self._async_send_question(parcel, record, away=away)
        return True

    async def _async_send_question(
        self, parcel: Parcel, record: dict[str, Any], *, away: bool = False
    ) -> None:
        notifier = self._notifier
        at = dt_from_str(record["at"])
        record["sent"] = True
        if notifier is None or at is None:
            return
        tag = f"{QUESTION_TAG_PREFIX}{_short(parcel.id)}"
        title = question_title(
            record["kind"], at, local_date(dt_util.utcnow()), away=away
        )
        message = question_message(parcel, _items(parcel, notifier.item_names()))
        offer = offers("doorbell", [parcel], tag, notifier.muting(), at=at)
        sent: dict[str, str] = {}
        for device in self._routed_devices(parcel, notifier):
            actions = notifier.buttons(offer, device)
            payload = _payload(
                device.kind,
                title=title,
                message=message,
                tag=tag,
                url=notifier.parcel_url(parcel.id),
                icon=DOORBELL_ICON,
                actions=actions,
                group=QUESTION_GROUP,
            )
            if await notifier.async_notify(
                device.service, device.kind, payload, gentle=True
            ):
                sent[device.service] = device.kind.value
            else:
                notifier.forget_buttons(actions)
        record["devices"] = sent
        record["cleared"] = False

    async def _async_ring_away(
        self,
        kind: str,
        parcels: Sequence[Parcel],
        etas: Mapping[str, Eta | None],
        day: date,
    ) -> None:
        """Say that someone's at the door while nobody's home, once per ring."""
        notifier = self._notifier
        if notifier is None:
            return

        def first(parcel: Parcel) -> tuple[bool, time, str]:
            eta = etas.get(parcel.id)
            start = eta.window_start if eta is not None and eta.window_start else None
            return (
                parcel.state.status is not S.OUT_FOR_DELIVERY,
                start or time.max,
                _name(parcel).casefold(),
            )

        ordered = sorted(parcels, key=first)
        title = f"{NOTE_TEXTS[kind]}. {NOBODY_HOME}."
        for device in notifier.phone_recipients():
            shown = [parcel for parcel in ordered if _routed(parcel, device)]
            if not shown:
                continue
            parcel = shown[0]
            offer = offers(
                "doorbell_away",
                [parcel],
                AWAY_RING_TAG,
                notifier.muting(),
                stored=False,
            )
            actions = notifier.buttons(offer, device)
            payload = _payload(
                device.kind,
                title=title,
                message=ring_away_message(
                    parcel, etas.get(parcel.id), day, len(shown) - 1
                ),
                tag=AWAY_RING_TAG,
                url=notifier.parcel_url(parcel.id),
                icon=AWAY_ICON,
                actions=actions,
                urgent=time_sensitive(parcel.state, day),
            )
            if await notifier.async_notify(
                device.service, device.kind, payload, gentle=True
            ):
                self._rings[device.service] = _Ring(
                    day=day.isoformat(), parcel=parcel.id, kind=device.kind.value
                )
            else:
                notifier.forget_buttons(actions)

    def _routed_devices(self, parcel: Parcel, notifier: Notifier) -> list[Any]:
        """Return the devices that get a parcel's notifications."""
        return [
            device for device in notifier.phone_recipients() if _routed(parcel, device)
        ]

    # -- Evaluation ---------------------------------------------------------

    async def _async_evaluate(self) -> None:
        """Send what waited, look for nobody home, and set the timer."""
        async with self._lock:
            if self._stopped:
                return
            self._ready = True
            self._cancel_timer()
            wake: datetime | None = None
            try:
                wake = await self._async_evaluate_locked(dt_util.utcnow())
            except Exception as err:
                _LOGGER.error("Updating the doorstep failed: %s", describe_error(err))
            finally:
                self._save_if_changed()
                if wake is not None and not self._stopped:
                    self._unsub_timer = async_track_point_in_utc_time(
                        self.hass, self._async_timer_fired, wake
                    )

    async def _async_evaluate_locked(self, now: datetime) -> datetime | None:
        """Return when to look again: at the latest, as tomorrow's notifications may go."""
        today = local_date(now)
        await self._async_tidy(today)
        notifier = self._notifier
        if notifier is None:
            return None
        start, end = notifier.notification_window(today)
        wakes = [
            start
            if now < start
            else notifier.notification_window(today + timedelta(days=1))[0]
        ]
        if start <= now < end and notifier.live_activities_enabled:
            if now < start + SETTLE_WAIT or not notifier.settled:
                # What waited, and alerts as parcels go out, wait for the
                # devices to be told of the parcels, also as quiet hours end:
                # they come after that news, quietly where it alerted.
                wakes.append(max(now, start) + SETTLE_WAIT)
            else:
                await self._async_waiting_questions()
                if self.nobody_home_enabled:
                    await self._async_nobody_home(now, today)
        if self.nobody_home_enabled:
            wakes.extend(self._window_starts(now, today))
        return min(wakes)

    async def _async_waiting_questions(self) -> None:
        """Ask what quiet hours held, while the parcel is still to come."""
        notifier = self._notifier
        if notifier is None:
            return
        parcels = self._engine.data.parcels
        muting = notifier.muting()
        for parcel_id, record in list(self._data["questions"].items()):
            if record["sent"]:
                continue
            parcel = parcels.get(parcel_id)
            if (
                parcel is None
                or not _coming(parcel)
                or muting.mutes(parcel.state)
                or carrier_tracked(parcel)
            ):
                record["sent"] = True
                continue
            await self._async_send_question(parcel, record)

    async def _async_nobody_home(self, now: datetime, today: date) -> None:
        """Alert once a day for each parcel coming today while nobody's home."""
        notifier = self._notifier
        if notifier is None:
            return
        away = self._nobody_home()
        windows = self._data["windows"]
        muting = notifier.muting()
        start, cutoff = notifier.activity_window(today)
        due: list[tuple[Parcel, Eta | None]] = []
        with one_day():
            for parcel in self._engine.data.parcels.values():
                alert = self._away.get(parcel.id)
                if parcel.archived is not None or (
                    alert is not None and alert.day == today.isoformat()
                ):
                    continue
                state = parcel.state
                expected = expected_day(state, today)
                if expected is None or expected[0] != today or muting.mutes(state):
                    continue
                if state.status is S.OUT_FOR_DELIVERY:
                    if away:
                        due.append((parcel, expected[1]))
                    continue
                bounds = window_of(expected[1], today, start, cutoff)
                if bounds is None or not bounds[0] <= now < bounds[1]:
                    continue
                # Each window counts once, as it starts or as Parcels learns it.
                key = f"{bounds[0].isoformat()}/{bounds[1].isoformat()}"
                if windows.get(parcel.id) == key:
                    continue
                windows[parcel.id] = key
                if away:
                    due.append((parcel, expected[1]))
        for parcel, eta in due:
            await self._async_away(parcel, eta, today)

    async def _async_away(self, parcel: Parcel, eta: Eta | None, today: date) -> None:
        notifier = self._notifier
        if notifier is None:
            return
        tag = f"{AWAY_TAG_PREFIX}{_short(parcel.id)}"
        # Its buttons stay in memory: stored, they'd tell when nobody was home.
        offer = offers("nobody_home", [parcel], tag, notifier.muting(), stored=False)
        message = away_message(parcel, eta, today)
        urgent = time_sensitive(parcel.state, today)
        sent: dict[str, str] = {}
        for device in self._routed_devices(parcel, notifier):
            actions = notifier.buttons(offer, device)
            payload = _payload(
                device.kind,
                title=NOBODY_HOME,
                message=message,
                tag=tag,
                url=notifier.parcel_url(parcel.id),
                icon=AWAY_ICON,
                actions=actions,
                urgent=urgent,
            )
            if await notifier.async_notify(
                device.service, device.kind, payload, gentle=True
            ):
                sent[device.service] = device.kind.value
            else:
                notifier.forget_buttons(actions)
        self._away[parcel.id] = _Alert(day=today.isoformat(), devices=sent)

    def _window_starts(self, now: datetime, today: date) -> list[datetime]:
        """Return when the time windows of today's parcels start, after now."""
        notifier = self._notifier
        if notifier is None:
            return []
        start, cutoff = notifier.activity_window(today)
        moments: list[datetime] = []
        with one_day():
            for parcel in self._engine.data.parcels.values():
                if parcel.archived is not None:
                    continue
                expected = expected_day(parcel.state, today)
                if expected is None or expected[0] != today:
                    continue
                bounds = window_of(expected[1], today, start, cutoff)
                if bounds is not None and bounds[0] > now:
                    moments.append(dt_util.as_utc(bounds[0]))
        return moments

    async def _async_tidy(self, today: date) -> None:
        """Take off the phones what no longer holds, and forget old records.

        A question once its parcel is no longer to come or its shop or
        carrier is muted, or two days after the ring; a nobody-home alert
        once its parcel is no longer to come or muted, or the next day; a
        ring alert once the parcel it names is, or the next day. The time
        windows of other days are forgotten.
        """
        parcels = self._engine.data.parcels
        data = self._data
        notifier = self._notifier
        muting = notifier.muting() if notifier is not None else None

        def gone(parcel_id: str) -> bool:
            parcel = parcels.get(parcel_id)
            return (
                parcel is None
                or not _coming(parcel)
                or (muting is not None and muting.mutes(parcel.state))
            )

        key = today.isoformat()
        yesterday = (today - timedelta(days=1)).isoformat()
        for parcel_id, record in list(data["questions"].items()):
            old = record["day"] < yesterday
            if old or gone(parcel_id):
                await self._async_take_off(parcel_id, record)
            if old:
                del data["questions"][parcel_id]
        for parcel_id, alert in list(self._away.items()):
            other_day = alert.day != key
            if (other_day or gone(parcel_id)) and not alert.cleared:
                await self._async_clear(
                    f"{AWAY_TAG_PREFIX}{_short(parcel_id)}", alert.devices
                )
                alert.cleared = True
            if other_day:
                del self._away[parcel_id]
        for service, ring in list(self._rings.items()):
            if ring.day != key or gone(ring.parcel):
                del self._rings[service]
                await self._async_clear(AWAY_RING_TAG, {service: ring.kind})
        if notifier is not None:
            await self._async_take_off_private(notifier)
        zone = dt_util.get_default_time_zone()
        for parcel_id, key in list(data["windows"].items()):
            first = dt_from_str(key.split("/")[0])
            if first is None or first.astimezone(zone).date() != today:
                del data["windows"][parcel_id]

    async def _async_take_off_private(self, notifier: Notifier) -> None:
        """Take a private parcel's questions and alerts off the phones of people
        who aren't its owners, once (#33).

        A ring alert goes too when the parcel it names is such a parcel.
        """
        parcels = self._engine.data.parcels
        sent = [
            (f"{QUESTION_TAG_PREFIX}{_short(parcel_id)}", parcel_id, record["devices"])
            for parcel_id, record in self._data["questions"].items()
            if not record["cleared"]
        ] + [
            (f"{AWAY_TAG_PREFIX}{_short(parcel_id)}", parcel_id, alert.devices)
            for parcel_id, alert in self._away.items()
            if not alert.cleared
        ]
        for tag, parcel_id, devices in sent:
            parcel = parcels.get(parcel_id)
            if parcel is None or not parcel.private:
                continue
            for service, kind in list(devices.items()):
                if not notifier.may_show(service, parcel):
                    del devices[service]
                    await self._async_clear(tag, {service: kind})
        for service, ring in list(self._rings.items()):
            parcel = parcels.get(ring.parcel)
            if parcel is not None and not notifier.may_show(service, parcel):
                del self._rings[service]
                await self._async_clear(AWAY_RING_TAG, {service: ring.kind})

    async def _async_take_off(self, parcel_id: str, record: dict[str, Any]) -> None:
        """Take a question off the phones it went to, once."""
        if record["cleared"]:
            return
        record["cleared"] = True
        await self._async_clear(
            f"{QUESTION_TAG_PREFIX}{_short(parcel_id)}", record["devices"]
        )

    async def _async_clear(self, tag: str, devices: Mapping[str, str]) -> None:
        notifier = self._notifier
        if notifier is None:
            return
        payload = {"message": CLEAR_NOTIFICATION, "data": {"tag": tag}}
        for service, kind in devices.items():
            await notifier.async_notify(service, _kind(kind), payload)

    # -- Helpers ------------------------------------------------------------

    def _cancel_timer(self) -> None:
        if self._unsub_timer is not None:
            self._unsub_timer()
            self._unsub_timer = None

    async def _async_timer_fired(self, _now: datetime) -> None:
        self._unsub_timer = None
        await self._async_evaluate()

    def _save_if_changed(self) -> None:
        """Ask the engine to save when the questions or windows changed."""
        snapshot = json.dumps(self._data, sort_keys=True)
        if snapshot != self._saved:
            self._saved = snapshot
            self._engine.async_schedule_save()


def _routed(parcel: Parcel, device: Any) -> bool:
    """Return True when a device gets a parcel's notifications.

    A private parcel's go to its owners' devices only, and to nobody when it
    has none.
    """
    return not parcel.private or not device.persons.isdisjoint(parcel.state.owners)
