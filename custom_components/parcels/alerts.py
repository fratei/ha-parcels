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
from .dedup import boxes_of_day
from .models import (
    Parcel,
    ParcelStatus,
    dt_from_str,
    dt_to_str,
    local_date,
    merchant_key,
    one_day,
    order_label,
    shown_items,
)
from .muting import Muting
from .news import async_tell, attention_news, settle_attention
from .notifier import CLEAR_NOTIFICATION, ORANGE, DeviceKind, describe_error, quietly
from .summary import day_text
from .views import shipment_groups

if TYPE_CHECKING:
    from .engine import ParcelsEngine
    from .notifier import Notifier

_LOGGER = logging.getLogger(__name__)

STATE_KEY: Final = "attention_alerts"
# One alert for several late orders of a shop and day, or packages of one
# shipment, by group: its members and what each device was told (#46 review 3).
GROUPS_KEY: Final = "attention_groups"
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


def _package_of(day: date, today: date) -> str:
    """Return the package of a day as said after "in": "yesterday's package"."""
    text = day_text(day, today)
    if text in ("today", "yesterday"):
        return f"{text}'s package"
    return f"the package of {text}"


def alert_message(
    parcel: Parcel, concern: Concern, today: date, *, rode: bool = False
) -> tuple[str, str]:
    """Return the title and the text of a parcel's alert.

    A late order that rode along with a package that came may have come in
    it, and says so (#46 review 3).
    """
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
        text = f"{name} was expected {_on(concern.expected, today)} and hasn't arrived."
        if rode:
            text += f" It may have come in {_package_of(concern.expected, today)}."
        return title, text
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


def group_message(
    members: Sequence[tuple[Parcel, Concern]],
    today: date,
    *,
    rode: bool,
    item_names: bool,
) -> tuple[str, str]:
    """Return the title and the text of one alert for several late parcels
    of a shop and day: "7 Amazon orders late" (#46 review 3).

    The packages of one shipment are "packages". With item names, the first
    two public ones', and how many more. One alone reads as its own alert.
    """
    parcel, concern = members[0]
    if len(members) == 1:
        return alert_message(parcel, concern, today, rode=rode)
    assert concern.expected is not None
    count = len(members)
    noun = "packages" if parcel.state.tracking_number else "orders"
    title = f"{count} {_name(parcel)} {noun} late"
    text = (
        f"They were expected {_on(concern.expected, today)} and haven't been confirmed."
    )
    if rode:
        text += f" They may have come in {_package_of(concern.expected, today)}."
    if item_names:
        # What the activities name each order by: its items, else what the
        # Parcel app calls it, unless that only names the shop.
        names = [
            _clean(label, 30)
            for member, _concern in members
            if not member.private
            and (label := next(iter(shown_items(member)), None) or order_label(member))
        ][:2]
        if names:
            more = count - len(names)
            text = f"{', '.join(names)}{f' +{more}' if more else ''}. {text}"
    return title, text


def _group_key(
    parcel: Parcel, concern: Concern, shipments: Mapping[str, str]
) -> str | None:
    """Return the group a late parcel's alert goes with, or None alone: the
    orders of one shop and day, or the packages of one shipment."""
    if concern.reason != REASON_LATE or concern.expected is None:
        return None
    day = concern.expected.isoformat()
    if not parcel.state.tracking_number:
        shop = merchant_key(parcel.state.merchant)
        return f"shop:{shop}:{day}" if shop else None
    if (shipment := shipments.get(parcel.id)) is not None:
        return f"shipment:{shipment}:{day}"
    return None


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
        if isinstance(group := record.get("group"), str):
            result[parcel_id]["group"] = group
    return result


def _sanitize_groups(raw: Any) -> dict[str, dict[str, Any]]:
    """Return the stored grouped alerts, without damaged ones."""
    if not isinstance(raw, Mapping):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for group_id, record in raw.items():
        if not isinstance(group_id, str) or not isinstance(record, Mapping):
            continue
        token, at = record.get("token"), record.get("at")
        members, devices = record.get("members"), record.get("devices")
        if (
            not isinstance(token, str)
            or not _TOKEN.fullmatch(token)
            or not isinstance(at, str)
            or dt_from_str(at) is None
            or not isinstance(members, list)
        ):
            continue
        result[group_id] = {
            "at": at,
            "token": token,
            "members": [member for member in members if isinstance(member, str)],
            "devices": {
                service: [entry[0], entry[1]]
                for service, entry in devices.items()
                if isinstance(service, str)
                and isinstance(entry, list)
                and len(entry) == 2
                and isinstance(entry[0], str)
                and isinstance(entry[1], int)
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
        self._group_state: dict[str, dict[str, Any]] = {}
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
    def _groups(self) -> dict[str, dict[str, Any]]:
        """Return the grouped alerts sent, kept in the engine data."""
        engine = self._engine.data.engine
        if engine.get(GROUPS_KEY) is not self._group_state:
            self._group_state = _sanitize_groups(engine.get(GROUPS_KEY))
            engine[GROUPS_KEY] = self._group_state
        return self._group_state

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

    def settle(self, parcel_ids: Iterable[str]) -> None:
        """Take what parcels need now as told, without an alert.

        What the user merged by hand, or took apart, isn't news (#49): an
        alert of the parcel on the devices stays as it is, and a new concern
        is noted as if alerted, on no device.
        """
        now = dt_util.utcnow()
        parcels = self._engine.data.parcels
        found = [
            parcel for pid in parcel_ids if (parcel := parcels.get(pid)) is not None
        ]
        records = self._data
        with one_day():
            for parcel in found:
                concern = next(
                    (
                        concern
                        for concern in concerns(parcel, now, self._engine.workdays)
                        if concern.alert and not self._seen_late(parcel.id, concern)
                    ),
                    None,
                )
                record = records.get(parcel.id)
                if concern is None or _told(record, concern):
                    continue
                if record is None:
                    records[parcel.id] = {
                        "at": dt_to_str(now),
                        "key": concern.key,
                        "reason": concern.reason,
                        "token": secrets.token_hex(8),
                        "devices": {},
                        "cleared": True,
                    }
                else:
                    record["key"], record["reason"] = concern.key, concern.reason
            settle_attention(
                self._engine.data.engine, found, now, self._engine.workdays
            )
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
        await self._async_update_groups(current, today)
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
        singles, grouped = self._grouped(due, parcels)
        rode = self._rode({concern.expected for _pid, concern in due}, parcels)
        for parcel_id, concern in singles:
            if (parcel := parcels.get(parcel_id)) is not None:
                await self._async_alert(
                    parcel, concern, today, phones, rode=parcel_id in rode
                )
        for group_id, members in grouped.items():
            await self._async_group_alert(group_id, members, today, phones, rode)
        return wake

    def _grouped(
        self, due: Sequence[tuple[str, Concern]], parcels: Mapping[str, Parcel]
    ) -> tuple[list[tuple[str, Concern]], dict[str, list[tuple[str, Concern]]]]:
        """Split the alerts due into those that go alone and the groups.

        Two or more late orders of one shop and day, without a carrier's
        number, or packages of one shipment, go as one alert; so do new ones
        of a group already told (#46 review 3).
        """
        shipments = shipment_groups(
            parcel for parcel in parcels.values() if parcel.archived is None
        )
        groups = self._groups
        keyed: dict[str, list[tuple[str, Concern]]] = {}
        singles: list[tuple[str, Concern]] = []
        for parcel_id, concern in due:
            parcel = parcels.get(parcel_id)
            key = _group_key(parcel, concern, shipments) if parcel else None
            if key is None:
                singles.append((parcel_id, concern))
            else:
                keyed.setdefault(key, []).append((parcel_id, concern))
        grouped: dict[str, list[tuple[str, Concern]]] = {}
        for key, members in keyed.items():
            if len(members) > 1 or (key in groups and not groups[key]["cleared"]):
                grouped[key] = members
            else:
                singles.extend(members)
        return singles, grouped

    def _rode(
        self, days: Iterable[date | None], parcels: Mapping[str, Parcel]
    ) -> set[str]:
        """Return the orders that rode along, on the day they were expected,
        with a package that came: they may have come in it."""
        visible = [parcel for parcel in parcels.values() if parcel.archived is None]
        rode: set[str] = set()
        for day in {day for day in days if day is not None}:
            for order_id, boxes in boxes_of_day(
                self._engine.data, visible, day
            ).items():
                if any(
                    (box := parcels.get(box_id)) is not None
                    and box.state.status is ParcelStatus.DELIVERED
                    for box_id in boxes
                ):
                    rode.add(order_id)
        return rode

    def _group_payload(
        self,
        members: Sequence[tuple[Parcel, Concern]],
        token: str,
        today: date,
        device: Any,
        rode: set[str],
    ) -> dict[str, Any]:
        """Return a grouped alert as a device shows it: tapping it opens the
        page, and it has no buttons."""
        notifier = self._notifier
        assert notifier is not None
        title, message = group_message(
            members,
            today,
            rode=any(parcel.id in rode for parcel, _concern in members),
            item_names=notifier.item_names(),
        )
        return alert_payload(
            device.kind, token, title=title, message=message, url=notifier.page_url()
        )

    def _visible(
        self, members: Sequence[tuple[Parcel, Concern]], device: Any
    ) -> list[tuple[Parcel, Concern]]:
        """Return the members a device may show: a private one to its owners."""
        return [
            (parcel, concern)
            for parcel, concern in members
            if not parcel.private
            or not device.persons.isdisjoint(frozenset(parcel.state.owners))
        ]

    async def _async_group_alert(
        self,
        group_id: str,
        due: Sequence[tuple[str, Concern]],
        today: date,
        phones: Iterable[Any],
        rode: set[str],
    ) -> None:
        """Send one alert for a group's late parcels, with those it told
        before that still are (#46 review 3)."""
        notifier = self._notifier
        if notifier is None:
            return
        parcels = self._engine.data.parcels
        records = self._data
        record = self._groups.get(group_id)
        token = record["token"] if record is not None else secrets.token_hex(8)
        told = [
            pid
            for pid in (record["members"] if record and not record["cleared"] else ())
            if (member := records.get(pid)) is not None
            and member.get("group") == group_id
            and not member["cleared"]
        ]
        concerns_of: dict[str, Concern | None] = dict(due)
        for pid in told:
            if pid not in concerns_of and (member := records.get(pid)) is not None:
                concerns_of[pid] = self._told_concern(pid, member)
        members = [
            (parcel, concern)
            for pid, concern in concerns_of.items()
            if concern is not None and (parcel := parcels.get(pid)) is not None
        ]
        members.sort(key=lambda member: (member[0].created, member[0].id))
        now = dt_util.utcnow()
        sent: dict[str, list[Any]] = {}
        for device in phones:
            visible = self._visible(members, device)
            if not visible:
                continue
            payload = self._group_payload(visible, token, today, device, rode)
            if await notifier.async_notify(device.service, device.kind, payload):
                sent[device.service] = [device.kind.value, len(visible)]
        self._groups[group_id] = {
            "at": dt_to_str(now),
            "token": token,
            "members": [parcel.id for parcel, _concern in members],
            "devices": sent,
            "cleared": False,
        }
        for parcel, concern in members:
            records[parcel.id] = {
                "at": dt_to_str(now),
                "key": concern.key,
                "reason": concern.reason,
                "token": token,
                "devices": {},
                "cleared": False,
                "group": group_id,
            }

    def _told_concern(
        self, parcel_id: str, record: Mapping[str, Any]
    ) -> Concern | None:
        """Return a group member's concern as told, if it still needs it."""
        parcel = self._engine.data.parcels.get(parcel_id)
        if parcel is None:
            return None
        return next(
            (
                concern
                for concern in concerns(parcel, dt_util.utcnow(), self._engine.workdays)
                if concern.key == record["key"]
            ),
            None,
        )

    async def _async_update_groups(
        self, current: Mapping[str, Concern], today: date
    ) -> None:
        """Keep each grouped alert to its members that still need it: fewer
        is a silent change, which still says they may have come in a package
        when they may (#46 review 4), and none takes it off (#46 review 3)."""
        notifier = self._notifier
        records = self._data
        parcels = self._engine.data.parcels
        for group_id, group in list(self._groups.items()):
            if group["cleared"]:
                continue
            members = [
                (parcels[pid], current[pid])
                for pid in group["members"]
                if pid in current
                and pid in parcels
                and (record := records.get(pid)) is not None
                and record.get("group") == group_id
                and record["key"] == current[pid].key
            ]
            if notifier is None:
                continue
            phones = {device.service: device for device in notifier.phone_recipients()}
            devices: dict[str, list[Any]] = group["devices"]
            rode: set[str] | None = None
            for service, (kind, shown) in list(devices.items()):
                device = phones.get(service)
                visible = self._visible(members, device) if device is not None else []
                if not visible:
                    payload = {
                        "message": CLEAR_NOTIFICATION,
                        "data": {"tag": f"{TAG_PREFIX}{group['token']}"},
                    }
                    if await notifier.async_notify(service, _kind(kind), payload):
                        del devices[service]
                    continue
                if len(visible) != shown:
                    if rode is None:
                        rode = self._rode(
                            {concern.expected for _parcel, concern in members}, parcels
                        )
                    payload = quietly(
                        self._group_payload(
                            visible, group["token"], today, device, rode
                        ),
                        _kind(kind),
                    )
                    if await notifier.async_notify(service, _kind(kind), payload):
                        devices[service] = [kind, len(visible)]
            group["members"] = [parcel.id for parcel, _concern in members]
            if not members:
                group["cleared"] = True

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
        self,
        parcel: Parcel,
        concern: Concern,
        today: date,
        phones: Iterable[Any],
        *,
        rode: bool = False,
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
        title, message = alert_message(parcel, concern, today, rode=rode)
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
        for group_id, group in list(self._groups.items()):
            at = dt_from_str(group["at"])
            if group["cleared"] and (
                not any(pid in parcels for pid in group["members"])
                or at is None
                or now - at > FORGET_AFTER
            ):
                del self._groups[group_id]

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
        snapshot = json.dumps([self._data, self._seen, self._groups], sort_keys=True)
        if snapshot != self._saved:
            self._saved = snapshot
            self._engine.async_schedule_save()
