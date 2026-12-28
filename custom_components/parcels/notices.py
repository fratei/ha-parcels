"""The heads-up the evening before a delivery, and return reminders.

An option of the hub, off by default (``heads_up``), at the heads-up time
(``heads_up_time``, 19:00 by default).

What counts
    A parcel on its way whose expected date is tomorrow, one day from its
    shop, its carrier, 17TRACK, the Parcel app or the user, and a missed
    delivery whose next attempt is tomorrow. Estimates aren't stored, so
    they never count, and a hand-over's own day isn't an expected date.
    Archived parcels and a muted shop's or carrier's (see :mod:`.muting`)
    don't count; the packages of a shipment count once.
When
    Once per device and evening: at the heads-up time, or later that evening
    when the first delivery for tomorrow becomes known, until the cut-off,
    while phone notifications are on. News after it doesn't send another.
    It goes quietly to a device that heard an alert from Parcels in the last
    2 minutes, as the pickup reminders of the same moment do (see
    :mod:`.deadlines`): one alert a device.
Who
    The devices that get phone notifications (the hub's notify persons; in
    test mode, the test device). A private parcel counts on its owners'
    devices only.
What
    "Arriving tomorrow" and the shops, else the carriers, with their time
    windows, as "Zalando 09:00-12:00, Amazon (2) and Leroy Merlin are
    expected tomorrow.", opening the Parcels page. Never item names.

Return reminders
    For a parcel whose return reminder the user turned on (see
    :mod:`.return_window`), while its return window is open: at the start
    time ``REMIND_DAYS`` before its last day, or of its delivery day when
    the window is shorter, and once per parcel and window, as "Zalando: the
    return window closes Fri 18 Dec, in 2 days.", opening the parcel's
    details. A typical window says so, and a Vinted item's last day to
    report a problem says that. Turned on later, it comes at the next start
    time, until the last day's cut-off. To the same devices as the
    heads-up, a private parcel's to its owners only. Muting doesn't stop
    it: the user asked for it.

The evenings each device was told of, and the reminders sent, are kept
with the engine data.
"""

from __future__ import annotations

import asyncio
from collections import Counter
from collections.abc import Coroutine, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
import json
import logging
import re
from typing import TYPE_CHECKING, Any, Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, CoreState, HomeAssistant, callback
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .buttons import offers
from .const import (
    CONF_HEADS_UP,
    CONF_HEADS_UP_TIME,
    DEFAULT_HEADS_UP,
    DEFAULT_HEADS_UP_TIME,
    ParcelStatus,
)
from .models import Parcel, local_date, one_day
from .notifier import (
    CLEAR_NOTIFICATION,
    DEFAULT_COLOR,
    DeviceKind,
    describe_error,
    window_text,
)
from .return_window import (
    REMINDERS_KEY,
    ReturnWindow,
    forget_reminders,
    open_return_window,
    reminder_since,
)
from .summary import day_text
from .views import shipment_groups

if TYPE_CHECKING:
    from .engine import ParcelsEngine
    from .muting import Muting
    from .notifier import Notifier

_LOGGER = logging.getLogger(__name__)

S = ParcelStatus

STATE_KEY: Final = "heads_up"
RETURNS_KEY: Final = "return_reminders_sent"
# The devices each return reminder went to, by the key of RETURNS_KEY.
RETURN_DEVICES_KEY: Final = "return_reminder_devices"
RETURN_TAG_PREFIX: Final = "parcels-return-"
RETURN_ICON: Final = "mdi:keyboard-return"
# Return reminders come this many days before the window's last day.
REMIND_DAYS: Final = 2
TAG: Final = "parcels-heads-up"
ICON: Final = "mdi:truck-delivery-outline"
TITLE: Final = "Arriving tomorrow"
DEBOUNCE_COOLDOWN: Final = 10.0
# How many names the heads-up lists before "and N more".
MAX_LISTED: Final = 4
MAX_NAME: Final = 30
# Evenings older than this are forgotten.
FORGET_AFTER: Final = timedelta(days=7)
_EN_ROUTE: Final = frozenset({S.ORDERED, S.SHIPPED, S.IN_TRANSIT, S.OUT_FOR_DELIVERY})
_SPACES = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class Delivery:
    """One delivery expected tomorrow, as the heads-up names it."""

    name: str
    window: str | None
    attempt: bool
    sort: time
    parcel_id: str = ""


def _clean(value: Any) -> str:
    text = _SPACES.sub(" ", str(value or "")).strip()
    if len(text) > MAX_NAME:
        text = text[: MAX_NAME - 1].rstrip() + "…"
    return text


def _name(parcel: Parcel) -> str:
    state = parcel.state
    return _clean(state.merchant) or _clean(state.carrier_name) or "A parcel"


def delivery_tomorrow(parcel: Parcel, tomorrow: date) -> Delivery | None:
    """Return a parcel's delivery tomorrow, or None.

    A parcel on its way expected tomorrow, one day, or a missed delivery
    whose next attempt is tomorrow.
    """
    if parcel.archived is not None:
        return None
    state = parcel.state
    eta = state.eta
    if (
        state.status in _EN_ROUTE
        and eta is not None
        and eta.start == eta.end == tomorrow
    ):
        window = window_text(eta)
        start = eta.window_start or eta.window_end or time.max
        return Delivery(
            _name(parcel), window, attempt=False, sort=start, parcel_id=parcel.id
        )
    if state.status is S.ATTEMPTED and state.next_attempt == tomorrow:
        return Delivery(
            _name(parcel), None, attempt=True, sort=time.max, parcel_id=parcel.id
        )
    return None


def deliveries_tomorrow(
    parcels: Iterable[Parcel], tomorrow: date, persons: frozenset[str], muting: Muting
) -> list[Delivery]:
    """Return tomorrow's deliveries a device's persons may see, earliest first.

    The packages of a shipment count once; a private parcel only for its
    owners.
    """
    parcels = list(parcels)
    groups = shipment_groups(parcels)
    found: dict[str, Delivery] = {}
    for parcel in parcels:
        if (parcel.private and persons.isdisjoint(parcel.state.owners)) or muting.mutes(
            parcel.state
        ):
            continue
        if (delivery := delivery_tomorrow(parcel, tomorrow)) is None:
            continue
        key = groups.get(parcel.id, parcel.id)
        if key not in found or delivery.sort < found[key].sort:
            found[key] = delivery
    return sorted(found.values(), key=lambda item: (item.sort, item.name.casefold()))


def _label(delivery: Delivery, count: int) -> str:
    label = delivery.name
    if delivery.window:
        label = f"{label} {delivery.window}"
    if count > 1:
        label = f"{label} ({count})"
    if delivery.attempt:
        label = f"{label} (next attempt)"
    return label


def heads_up_message(deliveries: list[Delivery]) -> str:
    """Return the heads-up's text: the deliveries, by shop, as one sentence."""
    counts = Counter((item.name, item.window, item.attempt) for item in deliveries)
    labels: list[str] = []
    seen: set[tuple[str, str | None, bool]] = set()
    for item in deliveries:
        key = (item.name, item.window, item.attempt)
        if key not in seen:
            seen.add(key)
            labels.append(_label(item, counts[key]))
    more = len(labels) - MAX_LISTED
    # "and 1 more" would take the room of the name it stands for.
    listed = [*labels[:MAX_LISTED], f"{more} more"] if more > 1 else labels
    text = (
        listed[0] if len(listed) == 1 else f"{', '.join(listed[:-1])} and {listed[-1]}"
    )
    verb = "is" if len(deliveries) == 1 else "are"
    return f"{text} {verb} expected tomorrow."


def heads_up_payload(
    kind: DeviceKind,
    message: str,
    url: str,
    actions: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Return the heads-up for a device: a tap opens the Parcels page.

    ``actions`` are its buttons, about a single parcel (see :mod:`.buttons`).
    """
    data: dict[str, Any] = {"tag": TAG}
    if actions:
        data["actions"] = [dict(action) for action in actions]
    if kind is DeviceKind.ANDROID:
        data["clickAction"] = url
        data["notification_icon"] = ICON
        data["color"] = DEFAULT_COLOR
    else:
        data["url"] = url
    return {"title": TITLE, "message": message, "data": data}


def return_message(
    parcel: Parcel, window: ReturnWindow, today: date
) -> tuple[str, str]:
    """Return the title and the text of a parcel's return reminder."""
    name = window.marketplace or _name(parcel)
    day = day_text(window.last_day, today)
    left = (window.last_day - today).days
    when = day if left <= 1 else f"{day}, in {left} days"
    if window.report:
        return (
            "Report a problem",
            f"{name}: report any problem with the item by {when}.",
        )
    if window.typical:
        return (
            "Return window",
            f"{name}: the return window typically closes {when}; the shop's"
            " terms decide.",
        )
    return "Return window", f"{name}: the return window closes {when}."


def return_payload(
    kind: DeviceKind,
    parcel_id: str,
    title: str,
    message: str,
    url: str,
    actions: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Return a return reminder for a device: a tap opens the parcel's details.

    ``actions`` are its buttons (see :mod:`.buttons`).
    """
    data: dict[str, Any] = {"tag": f"{RETURN_TAG_PREFIX}{parcel_id}"}
    if actions:
        data["actions"] = [dict(action) for action in actions]
    if kind is DeviceKind.ANDROID:
        data["clickAction"] = url
        data["notification_icon"] = RETURN_ICON
        data["color"] = DEFAULT_COLOR
    else:
        data["url"] = url
    return {"title": title, "message": message, "data": data}


def _sanitize(raw: Any) -> dict[str, str]:
    """Return the evenings each device was told of: service -> ISO date."""
    if not isinstance(raw, Mapping):
        return {}
    sent = raw.get("sent")
    if not isinstance(sent, Mapping):
        return {}
    result: dict[str, str] = {}
    for service, day in sent.items():
        if not isinstance(service, str) or not isinstance(day, str):
            continue
        try:
            result[service] = date.fromisoformat(day).isoformat()
        except ValueError:
            continue
    return result


def _parse_time(value: Any) -> time:
    if isinstance(value, str):
        try:
            return time.fromisoformat(value)
        except ValueError:
            pass
    return time.fromisoformat(DEFAULT_HEADS_UP_TIME)


class ParcelNotices:
    """Send the heads-up the evening before a delivery."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, engine: ParcelsEngine
    ) -> None:
        """Initialise the notices of the hub entry."""
        self.hass = hass
        self.entry = entry
        self._engine = engine
        self._sent: dict[str, str] = {}
        self._returns: dict[str, str] = {}
        self._return_devices: dict[str, dict[str, str]] = {}
        self._saved: str | None = None
        self._lock = asyncio.Lock()
        self._debouncer: Debouncer[Coroutine[Any, Any, None]] | None = None
        self._unsub_timer: CALLBACK_TYPE | None = None
        self._unsub_started: CALLBACK_TYPE | None = None
        self._ready = False
        self._stopped = False

    @property
    def _data(self) -> dict[str, str]:
        """Return the evenings each device was told of, kept in the engine data."""
        engine = self._engine.data.engine
        stored = engine.get(STATE_KEY)
        if not isinstance(stored, dict) or stored.get("sent") is not self._sent:
            self._sent = _sanitize(stored)
            engine[STATE_KEY] = {"sent": self._sent}
            if self._saved is None:
                self._saved = json.dumps([self._sent, self._returned], sort_keys=True)
        return self._sent

    @property
    def _returned(self) -> dict[str, str]:
        """Return the return reminders sent: "<parcel>:<last day>" -> sent at."""
        engine = self._engine.data.engine
        stored = engine.get(RETURNS_KEY)
        if stored is not self._returns:
            self._returns = (
                {
                    key: value
                    for key, value in stored.items()
                    if isinstance(key, str) and isinstance(value, str)
                }
                if isinstance(stored, Mapping)
                else {}
            )
            engine[RETURNS_KEY] = self._returns
        return self._returns

    @property
    def _returned_to(self) -> dict[str, dict[str, str]]:
        """Return the devices each return reminder went to: service -> kind."""
        engine = self._engine.data.engine
        stored = engine.get(RETURN_DEVICES_KEY)
        if stored is not self._return_devices:
            self._return_devices = (
                {
                    key: {
                        service: kind
                        for service, kind in devices.items()
                        if isinstance(service, str) and isinstance(kind, str)
                    }
                    for key, devices in stored.items()
                    if isinstance(key, str) and isinstance(devices, Mapping)
                }
                if isinstance(stored, Mapping)
                else {}
            )
            engine[RETURN_DEVICES_KEY] = self._return_devices
        return self._return_devices

    @property
    def heads_up_enabled(self) -> bool:
        """Return True when the hub option asks for the heads-up."""
        return self.entry.options.get(CONF_HEADS_UP, DEFAULT_HEADS_UP) is True

    @property
    def _notifier(self) -> Notifier | None:
        return self._engine.notifier

    async def async_start(self) -> None:
        """Start: look now, or as soon as Home Assistant has started."""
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
        if self.hass.state is CoreState.running:
            await self._async_evaluate()
        else:
            self._unsub_started = async_at_started(self.hass, self._async_hass_started)

    async def _async_hass_started(self, _hass: HomeAssistant) -> None:
        self._unsub_started = None
        await self._async_evaluate()

    async def async_stop(self) -> None:
        """Stop looking; what was sent stays on the devices."""
        self._stopped = True
        if self._unsub_started is not None:
            self._unsub_started()
            self._unsub_started = None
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
        if self._stopped or not self._ready or self._debouncer is None:
            return
        self._debouncer.async_schedule_call()

    def diagnostics(self) -> dict[str, Any]:
        """Return counts for the diagnostics: no names or devices."""
        today = local_date(dt_util.utcnow()).isoformat()
        return {
            "heads_up": self.heads_up_enabled,
            "heads_up_sent_today": sum(
                1 for day in self._data.values() if day == today
            ),
            "return_reminders_sent": len(self._returned),
        }

    # -- Evaluation -------------------------------------------------------

    async def _async_evaluate(self) -> None:
        """Send what's due, then set the timer."""
        async with self._lock:
            if self._stopped:
                return
            self._ready = True
            self._cancel_timer()
            wake: datetime | None = None
            try:
                wake = await self._async_evaluate_locked(dt_util.utcnow())
            except Exception as err:
                _LOGGER.error("Updating the heads-up failed: %s", describe_error(err))
            finally:
                self._save_if_changed()
                if wake is not None and not self._stopped:
                    self._unsub_timer = async_track_point_in_utc_time(
                        self.hass, self._async_timer_fired, wake
                    )

    def _heads_up_at(self, day: date) -> datetime:
        """Return a day's heads-up time, as UTC."""
        moment = _parse_time(self.entry.options.get(CONF_HEADS_UP_TIME))
        local = datetime.combine(day, moment, tzinfo=dt_util.get_default_time_zone())
        return dt_util.as_utc(local)

    async def _async_evaluate_locked(self, now: datetime) -> datetime | None:
        """Return when to look again."""
        heads_up = await self._async_heads_up(now)
        returns = await self._async_return_reminders(now)
        moments = [moment for moment in (heads_up, returns) if moment is not None]
        return min(moments, default=None)

    async def _async_heads_up(self, now: datetime) -> datetime | None:
        """Send the evening's heads-up when it's due; return when to look again."""
        notifier = self._notifier
        sent = self._data
        today = local_date(now)
        self._forget(today)
        if notifier is None or not self.heads_up_enabled:
            return None
        start = self._heads_up_at(today)
        cutoff = notifier.notification_window(today)[1]
        tomorrow_start = self._heads_up_at(today + timedelta(days=1))
        if now < start:
            return start
        if now >= cutoff or start >= cutoff:
            return tomorrow_start
        if not notifier.live_activities_enabled:
            return tomorrow_start
        devices = [
            device
            for device in notifier.phone_recipients()
            if sent.get(device.service) != today.isoformat()
        ]
        if not devices:
            return tomorrow_start
        muting = notifier.muting()
        tomorrow = today + timedelta(days=1)
        with one_day():
            parcels = list(self._engine.data.parcels.values())
            due = [
                (device, found)
                for device in devices
                if (
                    found := deliveries_tomorrow(
                        parcels, tomorrow, device.persons, muting
                    )
                )
            ]
        url = notifier.page_url()
        by_id = {parcel.id: parcel for parcel in parcels}
        for device, found in due:
            alone = (
                [parcel]
                if len(found) == 1 and (parcel := by_id.get(found[0].parcel_id))
                else []
            )
            actions = notifier.buttons(offers("heads_up", alone, TAG, muting), device)
            payload = heads_up_payload(
                device.kind, heads_up_message(found), url, actions
            )
            if await notifier.async_notify(
                device.service, device.kind, payload, gentle=True
            ):
                sent[device.service] = today.isoformat()
            else:
                notifier.forget_buttons(actions)
        return tomorrow_start

    async def _async_return_reminders(self, now: datetime) -> datetime | None:
        """Send the return reminders due; return when the next one is."""
        notifier = self._notifier
        sent = self._returned
        today = local_date(now)
        data = self._engine.data
        with one_day():
            parcels = list(data.parcels.values())
            forget_reminders(data, parcels)
            windows = {
                parcel.id: (parcel, window, since)
                for parcel in parcels
                if (since := reminder_since(data, parcel)) is not None
                and (window := open_return_window(parcel, today, data)) is not None
            }
        keys = {f"{pid}:{w.last_day.isoformat()}" for pid, (_, w, _) in windows.items()}
        devices = self._returned_to
        for key in [key for key in sent if key not in keys]:
            del sent[key]
            told = devices.pop(key, {})
            parcel_id = key.rpartition(":")[0]
            if notifier is not None and told and parcel_id not in data.parcels:
                # Merged into another parcel: that one reminds its own people.
                await self._async_take_off_return(parcel_id, told, None)
        for key in [key for key in devices if key not in sent]:
            del devices[key]
        if notifier is None:
            return None
        for key, told in devices.items():
            parcel = data.parcels.get(key.rpartition(":")[0])
            if parcel is not None and parcel.private:
                await self._async_take_off_return(parcel.id, told, parcel)
        start, cutoff = notifier.notification_window(today)
        # The next start time, and its day.
        later, later_day = start, today
        if now >= start:
            later_day = today + timedelta(days=1)
            later = notifier.notification_window(later_day)[0]
        in_window = start <= now < cutoff and notifier.live_activities_enabled
        wake: datetime | None = None
        due: list[tuple[Parcel, ReturnWindow]] = []
        for parcel_id, (parcel, window, since) in windows.items():
            if f"{parcel_id}:{window.last_day.isoformat()}" in sent:
                continue
            remind_on = max(
                window.last_day - timedelta(days=REMIND_DAYS), window.delivered
            )
            at = notifier.notification_window(remind_on)[0]
            if since > at:
                # Turned on later: at the next start time.
                day = local_date(since)
                at = notifier.notification_window(day)[0]
                if since > at:
                    at = notifier.notification_window(day + timedelta(days=1))[0]
            if local_date(at) > window.last_day:
                continue
            if now < at:
                wake = at if wake is None else min(wake, at)
            elif not in_window:
                if later_day <= window.last_day:
                    wake = later if wake is None else min(wake, later)
            else:
                due.append((parcel, window))
        if due:
            phones = notifier.phone_recipients()
            for parcel, window in due:
                await self._async_remind_return(parcel, window, today, phones)
        return wake

    async def _async_remind_return(
        self,
        parcel: Parcel,
        window: ReturnWindow,
        today: date,
        phones: Iterable[Any],
    ) -> None:
        """Send a parcel's return reminder to the devices that may show it."""
        notifier = self._notifier
        if notifier is None:
            return
        owners = frozenset(parcel.state.owners)
        title, message = return_message(parcel, window, today)
        url = notifier.parcel_url(parcel.id)
        offer = offers(
            "return", [parcel], f"{RETURN_TAG_PREFIX}{parcel.id}", notifier.muting()
        )
        sent: dict[str, str] = {}
        for device in phones:
            if parcel.private and device.persons.isdisjoint(owners):
                continue
            actions = notifier.buttons(offer, device)
            payload = return_payload(
                device.kind, parcel.id, title, message, url, actions
            )
            if await notifier.async_notify(device.service, device.kind, payload):
                sent[device.service] = device.kind.value
            else:
                notifier.forget_buttons(actions)
        if sent:
            key = f"{parcel.id}:{window.last_day.isoformat()}"
            self._returned[key] = dt_util.utcnow().isoformat()
            self._returned_to[key] = sent

    async def _async_take_off_return(
        self, parcel_id: str, devices: dict[str, str], parcel: Parcel | None
    ) -> None:
        """Take a parcel's return reminder off the devices it went to, once.

        Of a ``parcel`` that is private, off the devices of people who aren't
        its owners (#33); without one, off all.
        """
        notifier = self._notifier
        if notifier is None:
            return
        payload = {
            "message": CLEAR_NOTIFICATION,
            "data": {"tag": f"{RETURN_TAG_PREFIX}{parcel_id}"},
        }
        for service, kind in list(devices.items()):
            if parcel is not None and notifier.may_show(service, parcel):
                continue
            if await notifier.async_notify(service, DeviceKind(kind), payload):
                del devices[service]

    def _forget(self, today: date) -> None:
        """Forget the evenings older than ``FORGET_AFTER``."""
        oldest = today - FORGET_AFTER
        for service, day in list(self._data.items()):
            if date.fromisoformat(day) < oldest:
                del self._data[service]

    # -- Helpers ----------------------------------------------------------

    def _cancel_timer(self) -> None:
        if self._unsub_timer is not None:
            self._unsub_timer()
            self._unsub_timer = None

    async def _async_timer_fired(self, _now: datetime) -> None:
        self._unsub_timer = None
        await self._async_evaluate()

    def _save_if_changed(self) -> None:
        """Ask the engine to save when what was sent changed."""
        snapshot = json.dumps(
            [
                self._data,
                self._returned,
                self._returned_to,
                self._engine.data.engine.get(REMINDERS_KEY),
            ],
            sort_keys=True,
        )
        if snapshot != self._saved:
            self._saved = snapshot
            self._engine.async_schedule_save()
