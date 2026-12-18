"""Reminders of deadlines: the last day to collect a parcel, and to pay customs.

Pickups
    A parcel waiting at a pickup point whose last day is known, from the
    carrier's e-mail or typical (see :mod:`.pickups`), gets two reminders:
    the evening before, at the heads-up time, "Collect by tomorrow"; and on
    its last day at the start time, "Last day to collect", time-sensitive
    (see :mod:`.interruptions`). Both have Picked up, Open tracking and Not
    mine. A parcel whose carrier documents no time gets none: the page says
    to collect it soon.
Customs
    A parcel that customs hold until something is paid (see :mod:`.customs`)
    gets "Pay customs" as Parcels learns of the hold, within 2 days of the
    notice that asked, except on a device that its Live Activity or
    notification of the parcel told of the hold that day, which says so
    itself: not one told only of a problem before it, whose notification no
    news replaced, nor where a muted status held that news; and a reminder
    at the start time 2 days before its last day to pay, as CTT sends one.
    Pay customs opens CTT's portal, or the parcel's details, where the
    carrier's payment page from its notice is: its token stays off the
    phones (see :mod:`.buttons`). Without one, the message says to pay
    through the carrier's official site or app.
When
    Outside quiet hours: what they hold goes as they end, while it still
    holds, and a moment missed while Home Assistant was down goes when it's
    back, that day. The start time is the end of quiet hours when they end
    later. What's due waits for the devices' own news of the moment: it goes
    SETTLE_WAIT after its moment, once the notifier told the devices of the
    parcels as they are. Never for a muted shop's or carrier's parcel, an
    archived one, while phone notifications are off, or with the hub option
    off ("Remind of pickups and customs", on by default).
One alert
    A reminder goes quietly to a device that heard an alert from Parcels in
    the last 2 minutes, as from its parcel's own news, the heads-up or
    another reminder of the moment (see "One alert at a time" in
    :mod:`.notifier`). "Last day to collect" keeps its level unless its
    parcel's own notification or activity told the device that day, so
    that it otherwise breaks through a Focus.
Who
    The devices that get phone notifications; a private parcel's, its
    owners' only.
Once a day
    A parcel gets at most one reminder of each kind a day saying the same:
    a customs hold learned of on the day of its reminder, or after quiet
    hours that end before the start time, gets one "Pay customs".
Taken off
    A parcel's reminder replaces the one before it (one tag a parcel and
    kind), and leaves the phones once the parcel was collected, left its
    point, was paid for, muted, archived or removed. One whose point, last
    day or amount changed leaves at once, and its new one comes if its
    moment holds, also that day. Unmuted, a parcel's reminder of the day
    doesn't come back: its next one comes at its own moment.

What was sent, and where, is kept with the engine data, without names.
"""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine, Iterator, Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
import hashlib
import json
import logging
from typing import TYPE_CHECKING, Any, Final

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, CoreState, HomeAssistant, callback
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .buttons import offers
from .const import (
    CARRIER_NAMES,
    CONF_DEADLINE_REMINDERS,
    CONF_HEADS_UP_TIME,
    DEFAULT_DEADLINE_REMINDERS,
    DEFAULT_HEADS_UP_TIME,
)
from .customs import PayBy, asks_payment, pay_by
from .interruptions import mark_time_sensitive
from .links import customs_payment_url
from .models import Parcel, local_date, one_day
from .notifier import DEFAULT_COLOR, DeviceKind, amount_text, describe_error
from .pickups import LastDay, bring_id, last_day, waiting
from .summary import carrier_label, day_text

if TYPE_CHECKING:
    from .engine import ParcelsEngine
    from .notifier import Notifier

_LOGGER = logging.getLogger(__name__)

STATE_KEY: Final = "deadlines"
PICKUP_TAG: Final = "parcels-pickup-"
CUSTOMS_TAG: Final = "parcels-customs-"
PICKUP_ICON: Final = "mdi:package-variant-closed-check"
CUSTOMS_ICON: Final = "mdi:cash-clock"
DEBOUNCE_COOLDOWN = 10.0
# What's due goes this long after its moment, and after the devices were told
# of the parcels: after their own news, and quietly where that alerted.
SETTLE_WAIT: Final = timedelta(seconds=DEBOUNCE_COOLDOWN)
# A customs reminder this long before the last day to pay (CTT's).
CUSTOMS_REMIND_DAYS: Final = 2
# A hold learned of later than this gets no notice of its own, only its
# reminder.
CUSTOMS_NOTICE_DAYS: Final = 2
# What was sent is forgotten this long after its day.
FORGET_AFTER: Final = timedelta(days=7)
_KINDS: Final = frozenset(kind.value for kind in DeviceKind)


@dataclass(frozen=True, slots=True)
class _Due:
    """A reminder a parcel has: when it may go, and when it no longer goes."""

    key: str
    # The parcel and kind, "customs:p_…": its keys start with it.
    group: str
    day: date
    tag: str
    offer: str
    at: datetime
    until: datetime
    title: str
    message: str
    # What it says, as a digest: a change replaces it (see _signature).
    said: str
    urgent: bool = False
    # It tells of a customs hold as Parcels learns of it: a device that the
    # parcel's own notification or activity told of the hold that day doesn't
    # get it; one told only of a problem before it does.
    news: bool = False


def _signature(*parts: object) -> str:
    """Return a short digest of what a reminder tells, to see it change."""
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:8]


def _name(parcel: Parcel) -> str:
    """Return a parcel's shop, else its carrier, as "Your Zalando parcel"."""
    state = parcel.state
    name = " ".join((state.merchant or carrier_label(state) or "").split())
    return f"Your {name} parcel" if name else "Your parcel"


def _place(point: str | None) -> str | None:
    """Return a pickup point's name, without its address."""
    text = " ".join((point or "").split())
    return text.split(",", 1)[0].strip() or None


def _typical(typical: bool) -> str:
    return " (typical)" if typical else ""


def pickup_message(parcel: Parcel, last: LastDay, today: date) -> str:
    """Return "Your Zalando parcel waits at Loja CTT Areeiro until tomorrow …"."""
    state = parcel.state
    where = f" at {place}" if (place := _place(state.pickup_point)) else ""
    text = (
        f"{_name(parcel)} waits{where} until "
        f"{day_text(last.day, today)}{_typical(last.typical)}."
    )
    if bring_id(state):
        text += " Bring an ID."
    return text


def customs_message(parcel: Parcel, due: PayBy | None, today: date) -> str:
    """Return "Your AliExpress parcel waits at customs: €6.75 to pay by …"."""
    state = parcel.state
    customs = state.customs
    amount = amount_text(customs.amount, customs.currency) if customs else None
    by = f" by {day_text(due.day, today)}{_typical(due.typical)}" if due else ""
    if amount:
        text = f"{_name(parcel)} waits at customs: {amount} to pay{by}."
    else:
        text = f"{_name(parcel)} waits at customs until its charges are paid{by}."
    if customs_payment_url(state) is None:
        carrier = carrier_label(state) or CARRIER_NAMES.get(state.carrier or "")
        text += (
            f" Pay through {carrier}'s official site or app."
            if carrier
            else " Pay through the carrier's official site or app."
        )
    return text


def _payload(
    kind: DeviceKind,
    *,
    title: str,
    message: str,
    tag: str,
    url: str,
    icon: str,
    actions: list[dict[str, Any]],
    urgent: bool,
) -> dict[str, Any]:
    """Return a reminder for a device: a tap opens the parcel's details."""
    data: dict[str, Any] = {"tag": tag}
    if actions:
        data["actions"] = actions
    if kind is DeviceKind.ANDROID:
        data["clickAction"] = url
        data["notification_icon"] = icon
        data["color"] = DEFAULT_COLOR
    else:
        data["url"] = url
    if urgent:
        mark_time_sensitive(data, android=kind is DeviceKind.ANDROID)
    return {"title": title, "message": message, "data": data}


def _sanitize(raw: Any, today: date) -> dict[str, Any]:
    """Return the stored reminders, without damaged ones.

    A day sent after today can't be: it's dropped, as it would never be
    forgotten.
    """
    sent: dict[str, str] = {}
    shown: dict[str, dict[str, str]] = {}
    said: dict[str, str] = {}
    if not isinstance(raw, Mapping):
        return {"sent": sent, "shown": shown, "said": said}
    stored_sent = raw.get("sent")
    if isinstance(stored_sent, Mapping):
        for key, day in stored_sent.items():
            if isinstance(key, str) and isinstance(day, str):
                try:
                    when = date.fromisoformat(day)
                except ValueError:
                    continue
                if when <= today:
                    sent[key] = when.isoformat()
    stored_shown = raw.get("shown")
    if isinstance(stored_shown, Mapping):
        for tag, devices in stored_shown.items():
            if isinstance(tag, str) and isinstance(devices, Mapping):
                kept = {
                    service: kind
                    for service, kind in devices.items()
                    if isinstance(service, str)
                    and isinstance(kind, str)
                    and kind in _KINDS
                }
                if kept:
                    shown[tag] = kept
    stored_said = raw.get("said")
    if isinstance(stored_said, Mapping):
        said = {
            tag: digest
            for tag, digest in stored_said.items()
            if isinstance(tag, str) and isinstance(digest, str) and len(digest) == 8
        }
    return {"sent": sent, "shown": shown, "said": said}


def _short(parcel_id: str) -> str:
    return parcel_id.removeprefix("p_")


class DeadlineReminders:
    """Remind of the last day to collect a parcel and to pay its customs."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, engine: ParcelsEngine
    ) -> None:
        """Initialise the reminders of the hub entry."""
        self.hass = hass
        self.entry = entry
        self._engine = engine
        self._state: dict[str, Any] = {"sent": {}, "shown": {}, "said": {}}
        self._saved: str | None = None
        self._lock = asyncio.Lock()
        self._debouncer: Debouncer[Coroutine[Any, Any, None]] | None = None
        self._unsub_timer: CALLBACK_TYPE | None = None
        self._unsub_started: CALLBACK_TYPE | None = None
        self._ready = False
        self._stopped = False

    @property
    def _data(self) -> dict[str, Any]:
        """Return what was sent and where, kept JSON-safe in the engine data."""
        engine = self._engine.data.engine
        if engine.get(STATE_KEY) is not self._state:
            self._state = _sanitize(engine.get(STATE_KEY), dt_util.now().date())
            engine[STATE_KEY] = self._state
            if self._saved is None:
                self._saved = json.dumps(self._state, sort_keys=True)
        return self._state

    @property
    def enabled(self) -> bool:
        """Return True when the hub option asks for these reminders."""
        return (
            self.entry.options.get(CONF_DEADLINE_REMINDERS, DEFAULT_DEADLINE_REMINDERS)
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
        data = self._data
        sent = list(data["sent"])
        return {
            "enabled": self.enabled,
            "pickup_reminders_sent": sum(
                1 for key in sent if key.startswith("pickup:")
            ),
            "customs_sent": sum(1 for key in sent if key.startswith("customs:")),
            "showing": len(data["shown"]),
        }

    # -- Evaluation -------------------------------------------------------

    async def _async_evaluate(self) -> None:
        """Send what's due, take off what no longer holds, set the timer."""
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
                    "Updating the deadline reminders failed: %s", describe_error(err)
                )
            finally:
                self._save_if_changed()
                if wake is not None and not self._stopped:
                    self._unsub_timer = async_track_point_in_utc_time(
                        self.hass, self._async_timer_fired, wake
                    )

    async def _async_evaluate_locked(self, now: datetime) -> datetime | None:
        """Return when to look again, if anything waits for a time."""
        notifier = self._notifier
        if notifier is None:
            return None
        data = self._data
        today = local_date(now)
        self._forget(today)
        muting = notifier.muting()
        wanted: dict[str, str] = {}
        items: list[tuple[Parcel, _Due]] = []
        due: list[tuple[Parcel, _Due]] = []
        wakes: list[datetime] = []
        day = today.isoformat()
        with one_day():
            for parcel in self._engine.data.parcels.values():
                if parcel.archived is not None or muting.mutes(parcel.state):
                    continue
                for item in self._items(parcel, today, notifier):
                    wanted[item.tag] = item.said
                    items.append((parcel, item))
        # A shown reminder whose words changed is taken off below, and the one
        # that holds now goes, also when it went earlier that day: an amount
        # changed and changed back.
        stale = {
            tag
            for tag in data["shown"]
            if tag in wanted and data["said"].get(tag, wanted[tag]) != wanted[tag]
        }
        for parcel, item in items:
            if item.tag in stale and data["sent"].get(item.key) == day:
                del data["sent"][item.key]
            if item.key in data["sent"] or now >= item.until:
                continue
            if now < item.at:
                wakes.append(item.at)
            else:
                due.append((parcel, item))
        for tag in list(data["shown"]):
            if tag not in wanted or data["said"].get(tag, wanted[tag]) != wanted[tag]:
                await self._async_take_off(tag)
        for parcel, item in items:
            if parcel.private and item.tag in data["shown"]:
                await self._async_take_off_private(parcel, item.tag)
        for tag in [tag for tag in data["said"] if tag not in wanted]:
            del data["said"][tag]
        if due and self.enabled and notifier.live_activities_enabled:
            # The devices hear their own news of the moment first.
            waits = [
                item.at + SETTLE_WAIT for _, item in due if now < item.at + SETTLE_WAIT
            ]
            if not notifier.settled:
                waits.append(now + SETTLE_WAIT)
            if notifier.quiet_now():
                wakes.append(notifier.notification_window(today)[0])
                if wakes[-1] <= now:
                    wakes[-1] = notifier.notification_window(today + timedelta(1))[0]
            elif waits:
                wakes.append(max(waits))
            else:
                phones = notifier.phone_recipients()
                for parcel, item in due:
                    if data["said"].get(item.tag) == item.said and any(
                        key.startswith(f"{item.group}:") and sent == day
                        for key, sent in data["sent"].items()
                    ):
                        # This parcel's phones heard the same today.
                        data["sent"][item.key] = day
                        continue
                    if await self._async_send(parcel, item, phones, today):
                        data["said"][item.tag] = item.said
        future = [moment for moment in wakes if moment > now]
        # A new day brings new moments.
        future.append(
            dt_util.as_utc(
                datetime.combine(
                    today + timedelta(days=1),
                    time(0, 0),
                    tzinfo=dt_util.get_default_time_zone(),
                )
            )
        )
        return min(future)

    def _morning(self, notifier: Notifier, day: date) -> tuple[datetime, datetime]:
        """Return when a day's morning reminder goes, and until when it may."""
        start = notifier.activity_window(day)[0]
        opens, closes = notifier.notification_window(day)
        return max(start, opens), closes

    def _evening(self, notifier: Notifier, day: date) -> tuple[datetime, datetime]:
        """Return when a day's evening reminder goes, at the heads-up time."""
        value = self.entry.options.get(CONF_HEADS_UP_TIME) or DEFAULT_HEADS_UP_TIME
        try:
            moment = time.fromisoformat(str(value))
        except ValueError:
            moment = time.fromisoformat(DEFAULT_HEADS_UP_TIME)
        at = dt_util.as_utc(
            datetime.combine(day, moment, tzinfo=dt_util.get_default_time_zone())
        )
        return at, notifier.notification_window(day)[1]

    def _items(self, parcel: Parcel, today: date, notifier: Notifier) -> Iterator[_Due]:
        """Yield the reminders a parcel has, today or later."""
        state = parcel.state
        engine = self._engine
        if waiting(state) and (last := last_day(state, engine.workdays)) is not None:
            tag = f"{PICKUP_TAG}{_short(parcel.id)}"
            group = f"pickup:{parcel.id}"
            message = pickup_message(parcel, last, today)
            said = _signature(
                last.day.isoformat(), _place(state.pickup_point), bring_id(state)
            )
            evening = last.day - timedelta(days=1)
            if evening >= today:
                at, until = self._evening(notifier, evening)
                yield _Due(
                    f"{group}:{last.day.isoformat()}:{said}:evening",
                    group,
                    evening,
                    tag,
                    "pickup",
                    at,
                    until,
                    "Collect by tomorrow",
                    message,
                    said,
                )
            if last.day >= today:
                at, until = self._morning(notifier, last.day)
                yield _Due(
                    f"{group}:{last.day.isoformat()}:{said}:morning",
                    group,
                    last.day,
                    tag,
                    "pickup",
                    at,
                    until,
                    "Last day to collect",
                    message,
                    said,
                    urgent=True,
                )
        if asks_payment(state):
            tag = f"{CUSTOMS_TAG}{_short(parcel.id)}"
            group = f"customs:{parcel.id}"
            due = pay_by(state)
            message = customs_message(parcel, due, today)
            customs = state.customs
            said = _signature(
                due.day.isoformat() if due else None,
                customs.amount if customs else None,
                customs.currency if customs else None,
                customs_payment_url(state) is not None,
            )
            # Counted from the notice that asked, also on a parcel that had a
            # problem before it.
            began = state.customs_asked or state.status_time
            if began is not None:
                yield _Due(
                    f"{group}:{began.isoformat()}:{said}:notice",
                    group,
                    local_date(began),
                    tag,
                    "customs",
                    began,
                    began + timedelta(days=CUSTOMS_NOTICE_DAYS),
                    "Pay customs",
                    message,
                    said,
                    # A device that its own activity or notification told of
                    # the hold that day has heard it.
                    news=True,
                )
            if due is not None:
                day = due.day - timedelta(days=CUSTOMS_REMIND_DAYS)
                if day >= today:
                    at, until = self._morning(notifier, day)
                    yield _Due(
                        f"{group}:{due.day.isoformat()}:{said}:reminder",
                        group,
                        day,
                        tag,
                        "customs",
                        at,
                        until,
                        "Pay customs",
                        message,
                        said,
                    )

    async def _async_send(
        self, parcel: Parcel, item: _Due, phones: list[Any], today: date
    ) -> bool:
        """Send a parcel's reminder to the devices that may show it.

        Return True when it's done: a device got it, or the parcel's own news
        told every device of a notice. It goes quietly to a device that heard
        an alert from Parcels a moment ago; a time-sensitive one only where
        its parcel's own notification or activity told the device that day,
        so that it otherwise still breaks through a Focus.
        """
        notifier = self._notifier
        if notifier is None:
            return False
        state = parcel.state
        owners = frozenset(state.owners)
        offer = offers(item.offer, [parcel], item.tag, notifier.muting())
        url = notifier.parcel_url(parcel.id)
        icon = PICKUP_ICON if item.offer == "pickup" else CUSTOMS_ICON
        data = self._data
        shown = data["shown"].setdefault(item.tag, {})
        sent = told = False
        for device in phones:
            if parcel.private and device.persons.isdisjoint(owners):
                continue
            if item.news and notifier.told_of_hold(device.device_id, parcel):
                told = True
                continue
            heard = notifier.told_of(device.device_id, parcel)
            actions = notifier.buttons(offer, device)
            payload = _payload(
                device.kind,
                title=item.title,
                message=item.message,
                tag=item.tag,
                url=url,
                icon=icon,
                actions=actions,
                urgent=item.urgent,
            )
            if await notifier.async_notify(
                device.service,
                device.kind,
                payload,
                gentle=not item.urgent or heard,
            ):
                shown[device.service] = device.kind.value
                sent = True
            else:
                notifier.forget_buttons(actions)
        if not shown:
            del data["shown"][item.tag]
        if sent or told:
            data["sent"][item.key] = today.isoformat()
        return sent or told

    async def _async_take_off(self, tag: str) -> None:
        """Take a parcel's reminder off the devices it went to.

        What it said stays known while the parcel still has reminders, so
        that its new one, saying something else, may come that day.
        """
        notifier = self._notifier
        devices = self._data["shown"].pop(tag, {})
        if notifier is None:
            return
        payload = {"message": "clear_notification", "data": {"tag": tag}}
        for service, kind in devices.items():
            await notifier.async_notify(service, DeviceKind(kind), payload)

    async def _async_take_off_private(self, parcel: Parcel, tag: str) -> None:
        """Take a private parcel's reminder off the devices of people who aren't
        its owners, once (#33)."""
        notifier = self._notifier
        if notifier is None:
            return
        devices: dict[str, str] = self._data["shown"][tag]
        payload = {"message": "clear_notification", "data": {"tag": tag}}
        for service, kind in list(devices.items()):
            if not notifier.may_show(service, parcel) and await notifier.async_notify(
                service, DeviceKind(kind), payload
            ):
                del devices[service]
        if not devices:
            del self._data["shown"][tag]

    def _forget(self, today: date) -> None:
        """Forget reminders of days long past."""
        sent = self._data["sent"]
        oldest = today - FORGET_AFTER
        for key, day in list(sent.items()):
            if date.fromisoformat(day) < oldest:
                del sent[key]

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
        snapshot = json.dumps(self._data, sort_keys=True)
        if snapshot != self._saved:
            self._saved = snapshot
            self._engine.async_schedule_save()
