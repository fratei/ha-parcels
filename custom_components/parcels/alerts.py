"""Alerts for parcels that need attention: outside their window, late, stuck
or delayed (see :mod:`.attention`).

An option of the hub, off by default (``attention_alerts``).

When
    Once per change of what a parcel needs: its most important concern's
    key (a new expected day, new news, another window) makes a new alert.
    Only between the start time and the cut-off, while phone notifications
    are on; a concern found outside them waits for the next start time, as
    long as it's still fresh. A missed delivery or a problem that the phones
    were told of isn't alerted again as late, nor a window that had already
    ended when the news giving it came, or when Parcels first saw it, as an
    e-mail read once Home Assistant was back: the Live Activity it starts
    tells it.
Who
    The devices that get the notifier's phone notifications (the hub's
    notify persons; in test mode, the test device). A private parcel's
    alerts go to its owners' devices only, and to nobody when it has none;
    a muted shop's or carrier's go to nobody (see :mod:`.muting`).
What
    A title and a short text, as "Parcel late" and "Zalando was expected
    yesterday and hasn't arrived.", opening the parcel's details. A
    parcel's newer alert takes the place of its earlier one, and once the
    parcel needs nothing, its alert is taken off the devices.

The alerts sent are kept with the engine data, by parcel, and so is when
each of today's delivery windows was first seen. Whether alerts are on or
not, the page and the sensors are told when a delivery window is missed
(``SIGNAL_DATA_UPDATED``): nothing else reports that moment. So are
automations, of the parcels that newly need attention (see :mod:`.news`),
once no mailbox is being read.
"""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine, Iterable, Mapping, Sequence
from datetime import date, datetime, time, timedelta
import json
import logging
import re
import secrets
from typing import TYPE_CHECKING, Any, Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, CoreState, HomeAssistant, callback
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .attention import (
    REASON_DELAYED,
    REASON_LATE,
    REASON_STUCK,
    REASON_WINDOW,
    REASONS,
    Concern,
    arose,
    concerns,
    next_change,
    todays_window,
)
from .buttons import offers
from .const import CONF_ATTENTION_ALERTS, DEFAULT_ATTENTION_ALERTS, SIGNAL_DATA_UPDATED
from .models import Parcel, dt_from_str, dt_to_str, local_date, one_day
from .muting import Muting
from .news import async_tell, attention_news
from .notifier import CLEAR_NOTIFICATION, ORANGE, DeviceKind, describe_error
from .summary import day_text

if TYPE_CHECKING:
    from .engine import ParcelsEngine
    from .notifier import Notifier

_LOGGER = logging.getLogger(__name__)

STATE_KEY: Final = "attention_alerts"
# When each parcel's delivery window today was first seen.
WINDOWS_KEY: Final = "attention_windows"
TAG_PREFIX: Final = "parcels-attention-"
ICON: Final = "mdi:truck-alert-outline"
DEBOUNCE_COOLDOWN: Final = 10.0
# Alerts of parcels that are gone, or long taken off, are forgotten.
FORGET_AFTER: Final = timedelta(days=30)
MAX_NAME: Final = 40
_TOKEN = re.compile(r"[0-9a-f]{16}")
_SPACES = re.compile(r"\s+")

TITLES: Final[dict[str, str]] = {
    REASON_WINDOW: "Delivery window missed",
    REASON_LATE: "Parcel late",
    REASON_STUCK: "No news of a parcel",
    REASON_DELAYED: "Parcel delayed",
}


def _clean(value: Any, limit: int = MAX_NAME) -> str:
    """Collapse whitespace and shorten a text for a notification."""
    text = _SPACES.sub(" ", str(value or "")).strip()
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def _hm(value: time) -> str:
    return f"{value.hour:02d}:{value.minute:02d}"


def _name(parcel: Parcel) -> str:
    """Return the shop's name, else the carrier's: the devices are the owners'."""
    state = parcel.state
    return _clean(state.merchant) or _clean(state.carrier_name) or "Your parcel"


def _on(day: date, today: date) -> str:
    """Return a past or coming day as said after "expected"."""
    text = day_text(day, today)
    return text if text in ("today", "tomorrow", "yesterday") else f"on {text}"


def alert_message(parcel: Parcel, concern: Concern, today: date) -> tuple[str, str]:
    """Return the title and the text of a parcel's alert."""
    name = _name(parcel)
    title = TITLES[concern.reason]
    if concern.reason == REASON_WINDOW:
        end = concern.window_end
        assert end is not None
        start = concern.window_start
        window = f"between {_hm(start)} and {_hm(end)}" if start else f"by {_hm(end)}"
        return title, f"{name} was expected today {window} and hasn't arrived."
    if concern.reason == REASON_LATE:
        assert concern.expected is not None
        return (
            title,
            f"{name} was expected {_on(concern.expected, today)} and hasn't arrived.",
        )
    if concern.reason == REASON_STUCK:
        carrier = _clean(parcel.state.carrier_name)
        source = f" from {carrier}" if carrier else ""
        return title, f"No news{source} about {name} for {concern.days} working days."
    # Only the day the delay notice gives: an earlier one is what it put off.
    later = (
        f" It's now expected {_on(concern.expected, today)}."
        if concern.expected is not None and concern.expected >= today
        else ""
    )
    return title, f"{name} is delayed.{later}"


def alert_payload(
    kind: DeviceKind,
    token: str,
    *,
    title: str,
    message: str,
    url: str,
    actions: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Return an alert for a device: a tap opens the parcel's details.

    ``actions`` are its buttons (see :mod:`.buttons`).
    """
    data: dict[str, Any] = {"tag": f"{TAG_PREFIX}{token}"}
    if actions:
        data["actions"] = [dict(action) for action in actions]
    if kind is DeviceKind.ANDROID:
        data["clickAction"] = url
        data["notification_icon"] = ICON
        data["color"] = ORANGE
    else:
        data["url"] = url
    return {"title": title, "message": message, "data": data}


def _sanitize(raw: Any) -> dict[str, dict[str, Any]]:
    """Return the stored alerts, without damaged ones."""
    if not isinstance(raw, Mapping):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for parcel_id, record in raw.items():
        if not isinstance(parcel_id, str) or not isinstance(record, Mapping):
            continue
        at = (
            dt_from_str(record.get("at")) if isinstance(record.get("at"), str) else None
        )
        token, key = record.get("token"), record.get("key")
        if (
            at is None
            or not isinstance(token, str)
            or not _TOKEN.fullmatch(token)
            or not isinstance(key, str)
        ):
            continue
        devices = record.get("devices")
        reason = record.get("reason")
        result[parcel_id] = {
            "at": dt_to_str(dt_util.as_utc(at)),
            "key": key,
            "reason": reason if reason in REASONS else REASON_LATE,
            "token": token,
            "devices": {
                service: kind
                for service, kind in devices.items()
                if isinstance(service, str) and isinstance(kind, str)
            }
            if isinstance(devices, Mapping)
            else {},
            "cleared": record.get("cleared") is True,
        }
    return result


def _sanitize_windows(raw: Any) -> dict[str, dict[str, Any]]:
    """Return when windows were first seen, without damaged records."""
    if not isinstance(raw, Mapping):
        return {}
    return {
        parcel_id: {"key": record["key"], "late": record.get("late") is True}
        for parcel_id, record in raw.items()
        if isinstance(parcel_id, str)
        and isinstance(record, Mapping)
        and isinstance(record.get("key"), str)
    }


def _told(record: Mapping[str, Any] | None, concern: Concern) -> bool:
    """Return True when a parcel's alert already told what a concern tells.

    The same key; or a window missed on the day the parcel is now late for:
    "was expected today between 14:00 and 16:00" told it the evening before.
    """
    if record is None:
        return False
    if record["key"] == concern.key:
        return True
    return (
        concern.reason == REASON_LATE
        and concern.expected is not None
        and record["reason"] == REASON_WINDOW
        and not record["cleared"]
        and record["key"].startswith(f"window:{concern.expected.isoformat()}:")
    )


def _kind(value: str) -> DeviceKind:
    try:
        return DeviceKind(value)
    except ValueError:
        return DeviceKind.OTHER


class AttentionAlerts:
    """Alert the phones once per change of what a parcel needs."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, engine: ParcelsEngine
    ) -> None:
        """Initialise the alerts of the hub entry."""
        self.hass = hass
        self.entry = entry
        self._engine = engine
        self._state: dict[str, dict[str, Any]] = {}
        self._windows: dict[str, dict[str, Any]] = {}
        self._saved: str | None = None
        self._lock = asyncio.Lock()
        self._debouncer: Debouncer[Coroutine[Any, Any, None]] | None = None
        self._unsub_timer: CALLBACK_TYPE | None = None
        self._unsub_started: CALLBACK_TYPE | None = None
        self._ready = False
        self._stopped = False

    @property
    def _data(self) -> dict[str, dict[str, Any]]:
        """Return the alerts sent, kept JSON-safe in the engine data."""
        engine = self._engine.data.engine
        if engine.get(STATE_KEY) is not self._state:
            self._state = _sanitize(engine.get(STATE_KEY))
            engine[STATE_KEY] = self._state
            if self._saved is None:
                self._saved = json.dumps([self._state, self._seen], sort_keys=True)
        return self._state

    @property
    def _seen(self) -> dict[str, dict[str, Any]]:
        """Return when today's windows were first seen, kept in the engine data.

        By parcel: the window's key, and whether it had ended by then.
        """
        engine = self._engine.data.engine
        if engine.get(WINDOWS_KEY) is not self._windows:
            self._windows = _sanitize_windows(engine.get(WINDOWS_KEY))
            engine[WINDOWS_KEY] = self._windows
        return self._windows

    @property
    def enabled(self) -> bool:
        """Return True when the hub option asks for alerts."""
        return (
            self.entry.options.get(CONF_ATTENTION_ALERTS, DEFAULT_ATTENTION_ALERTS)
            is True
        )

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
        """Stop looking; the alerts sent stay on the devices."""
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
        """Return counts for the diagnostics: no names, numbers or IDs."""
        now = dt_util.utcnow()
        needing: dict[str, int] = dict.fromkeys(REASONS, 0)
        with one_day():
            for parcel in self._engine.data.parcels.values():
                found = concerns(parcel, now, self._engine.workdays)
                if found:
                    needing[found[0].reason] += 1
        records = self._data.values()
        return {
            "enabled": self.enabled,
            "needing_attention": needing,
            "sent": len(records),
            "cleared": sum(1 for record in records if record["cleared"]),
        }

    # -- Evaluation -------------------------------------------------------

    async def _async_evaluate(self) -> None:
        """Send the alerts due, take off those no longer true, set the timer."""
        async with self._lock:
            if self._stopped:
                return
            self._ready = True
            self._cancel_timer()
            wake: datetime | None = None
            try:
                wake = await self._async_evaluate_locked(dt_util.utcnow())
            except Exception as err:
                _LOGGER.error(
                    "Updating the attention alerts failed: %s", describe_error(err)
                )
            finally:
                self._save_if_changed()
                if wake is not None and not self._stopped:
                    self._unsub_timer = async_track_point_in_utc_time(
                        self.hass, self._async_timer_fired, wake
                    )

    async def _async_evaluate_locked(self, now: datetime) -> datetime | None:
        """Return when to look again, if anything waits for a time."""
        records = self._data
        parcels = self._engine.data.parcels
        today = local_date(now)
        current: dict[str, Concern] = {}
        muting = Muting.from_options(self.entry.options)
        with one_day():
            self._see_windows(parcels, now, today)
            for parcel in parcels.values():
                if muting.mutes(parcel.state):
                    continue
                found = [
                    concern
                    for concern in concerns(parcel, now, self._engine.workdays)
                    if concern.alert and not self._seen_late(parcel.id, concern)
                ]
                if found:
                    current[parcel.id] = found[0]
            wake = next_change(parcels.values(), now)
        self._tell_automations(now)
        for parcel_id, record in list(records.items()):
            if not record["cleared"] and parcel_id not in current:
                await self._async_take_off(parcel_id)
            elif not record["cleared"] and (parcel := parcels.get(parcel_id)):
                await self._async_take_off_private(parcel, record)
        self._forget(now, parcels)
        notifier = self._notifier
        if notifier is None or not self.enabled:
            return wake
        due: list[tuple[str, Concern]] = []
        for parcel_id, concern in current.items():
            record = records.get(parcel_id)
            if _told(record, concern):
                if record is not None and record["key"] != concern.key:
                    record["key"], record["reason"] = concern.key, concern.reason
            elif concern.fresh:
                due.append((parcel_id, concern))
        if not due:
            return wake
        start, cutoff = notifier.notification_window(today)
        if not (start <= now < cutoff and notifier.live_activities_enabled):
            later = (
                start
                if now < start
                else notifier.notification_window(today + timedelta(days=1))[0]
            )
            return later if wake is None else min(wake, later)
        phones = notifier.phone_recipients()
        for parcel_id, concern in due:
            if (parcel := parcels.get(parcel_id)) is not None:
                await self._async_alert(parcel, concern, today, phones)
        return wake

    def _tell_automations(self, now: datetime) -> None:
        """Tell automations of the parcels that newly need attention.

        Whether alerts are on or not. Not while mailboxes are read: the news
        read may answer it, and the engine looks again once they're done.
        """
        engine = self._engine
        if engine.reading_mail:
            engine.look_again_after_mail()
            return
        with one_day():
            news, changed = attention_news(
                engine.data.engine,
                engine.data.parcels.values(),
                now,
                engine.workdays,
                seen_late=self._seen_late,
            )
        if changed:
            engine.async_schedule_save()
        async_tell(self.hass, news)

    def _see_windows(
        self, parcels: Mapping[str, Parcel], now: datetime, today: date
    ) -> None:
        """Note when each delivery window of today was first seen.

        Windows of other days, and of parcels gone or archived, are forgotten.
        """
        seen = self._seen
        windows = {
            parcel.id: window
            for parcel in parcels.values()
            if parcel.archived is None
            and (window := todays_window(parcel.state, today)) is not None
        }
        for parcel_id in [key for key in seen if key not in windows]:
            del seen[parcel_id]
        for parcel_id, (key, end) in windows.items():
            record = seen.get(parcel_id)
            if record is None or record["key"] != key:
                seen[parcel_id] = {"key": key, "late": now >= end}

    def _seen_late(self, parcel_id: str, concern: Concern) -> bool:
        """Return True for a missed window first seen once it had ended."""
        record = self._seen.get(parcel_id)
        return (
            concern.reason == REASON_WINDOW
            and record is not None
            and record["key"] == concern.key
            and record["late"]
        )

    async def _async_alert(
        self, parcel: Parcel, concern: Concern, today: date, phones: Iterable[Any]
    ) -> None:
        """Send a parcel's alert to the devices that may show it."""
        notifier = self._notifier
        if notifier is None:
            return
        owners = frozenset(parcel.state.owners)
        devices = [
            phone
            for phone in phones
            if not parcel.private or not phone.persons.isdisjoint(owners)
        ]
        record = self._data.get(parcel.id)
        token = record["token"] if record is not None else secrets.token_hex(8)
        title, message = alert_message(parcel, concern, today)
        url = notifier.parcel_url(parcel.id)
        offer = offers(
            concern.reason, [parcel], f"{TAG_PREFIX}{token}", notifier.muting()
        )
        since = arose(concern, today)
        sent: dict[str, str] = {}
        for device in devices:
            actions = notifier.buttons(offer, device)
            payload = alert_payload(
                device.kind,
                token,
                title=title,
                message=message,
                url=url,
                actions=actions,
            )
            if await notifier.async_notify(
                device.service, device.kind, payload, since=since
            ):
                sent[device.service] = device.kind.value
            else:
                notifier.forget_buttons(actions)
        self._data[parcel.id] = {
            "at": dt_to_str(dt_util.utcnow()),
            "key": concern.key,
            "reason": concern.reason,
            "token": token,
            "devices": sent,
            "cleared": False,
        }

    async def _async_take_off(self, parcel_id: str) -> None:
        """Take an alert off the devices it went to."""
        notifier = self._notifier
        record = self._data.get(parcel_id)
        if record is None:
            return
        if notifier is not None:
            payload = {
                "message": CLEAR_NOTIFICATION,
                "data": {"tag": f"{TAG_PREFIX}{record['token']}"},
            }
            for service, kind in record["devices"].items():
                await notifier.async_notify(service, _kind(kind), payload)
        record["cleared"] = True

    async def _async_take_off_private(
        self, parcel: Parcel, record: dict[str, Any]
    ) -> None:
        """Take a private parcel's alert off the devices of people who aren't
        its owners, once (#33)."""
        notifier = self._notifier
        if notifier is None or not parcel.private:
            return
        payload = {
            "message": CLEAR_NOTIFICATION,
            "data": {"tag": f"{TAG_PREFIX}{record['token']}"},
        }
        devices: dict[str, str] = record["devices"]
        for service, kind in list(devices.items()):
            if not notifier.may_show(service, parcel) and await notifier.async_notify(
                service, _kind(kind), payload
            ):
                del devices[service]

    def _forget(self, now: datetime, parcels: Mapping[str, Parcel]) -> None:
        """Forget the alerts of parcels that are gone, and old ones taken off."""
        for parcel_id, record in list(self._data.items()):
            at = dt_from_str(record["at"])
            if (record["cleared"] and parcel_id not in parcels) or (
                record["cleared"] and (at is None or now - at > FORGET_AFTER)
            ):
                del self._data[parcel_id]

    # -- Helpers ----------------------------------------------------------

    def _cancel_timer(self) -> None:
        if self._unsub_timer is not None:
            self._unsub_timer()
            self._unsub_timer = None

    async def _async_timer_fired(self, _now: datetime) -> None:
        """Tell the page and the sensors, then look again."""
        self._unsub_timer = None
        async_dispatcher_send(self.hass, SIGNAL_DATA_UPDATED)
        await self._async_evaluate()

    def _save_if_changed(self) -> None:
        """Ask the engine to save when the alerts changed."""
        snapshot = json.dumps([self._data, self._seen], sort_keys=True)
        if snapshot != self._saved:
            self._saved = snapshot
            self._engine.async_schedule_save()
