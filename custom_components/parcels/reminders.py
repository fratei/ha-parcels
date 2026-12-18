"""Reminders to add a tracking number that a shop didn't send.

Some shops ship without a tracking number in their e-mails: it's only on
their order page, behind the user's sign-in (see :mod:`.awaiting`). Parcels
never signs in to a shop. Instead, the owners' phones are reminded once per
parcel, with the order page to find the number on and a field to add it.

When
    At the notification start time of the morning after the shop's first
    e-mail saying the parcel is on its way, at least ``REMIND_AFTER`` after
    it (at that morning's start time when the e-mail came earlier at night),
    and only between the start time and the cut-off. A number that comes
    first, from any source, means no reminder. Nothing is sent while phone
    notifications are off, nor for e-mails more than ``STALE_AFTER`` old.

Who
    The devices that get the notifier's phone notifications (the hub's notify
    persons; in test mode, the test device), of the parcel's owners only: the
    order page is theirs. A parcel without owners gets no reminder, and
    neither does a muted shop's or carrier's (see :mod:`.muting`).

What
    "<Shop> shipped order <n> without a tracking number. Open the order page
    to find it, then add it here.", opening the parcel's details, with the
    actions "Open order page" (only with a link on a host Parcels' links
    allow, see :func:`.links.allowed`; else "Find it on the shop's website")
    and "Add number" (a text field). The reply sets the parcel's tracking number as Edit does, with
    the rights of the user whose phone it came from; a reply from a user
    who can't see the parcel is ignored, silently. Only a reply that can be
    a number counts (``plausible_number``: no words such as "thanks"); one
    that can't be used gets a short notification back, with the same
    actions. A reply that comes once the parcel no longer awaits a number
    sets nothing, also when the parcel got its number elsewhere: a short
    notification without actions says so. Once the parcel no longer awaits
    a number, the reminder is taken off the devices. Neither the link nor
    the number is ever logged.

The reminders sent are kept with the engine data, by the ID of the e-mail
(the origin) they were for: a parcel that has one is reminded, also after it
joined others.
"""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine, Iterable, Mapping
from datetime import datetime, timedelta
import json
import logging
import re
import secrets
from typing import TYPE_CHECKING, Any, Final, Protocol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, CoreState, Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .awaiting import awaiting_number, parcel_order_link, reminder_anchor
from .engine import plausible_number
from .links import allowed
from .models import Origin, Parcel, dt_from_str, dt_to_str, local_date, one_day
from .muting import Muting
from .notifier import (
    CLEAR_NOTIFICATION,
    DEFAULT_COLOR,
    DEFAULT_ICON,
    DeviceKind,
    describe_error,
)
from .parsers.tracking import normalize_tracking_number
from .services import key_check
from .views import async_viewer

if TYPE_CHECKING:
    from .engine import ParcelsEngine
    from .notifier import Notifier

_LOGGER = logging.getLogger(__name__)

STATE_KEY: Final = "number_reminders"
# The fired event of a notification action, and the actions of a reminder.
ACTION_EVENT: Final = "mobile_app_notification_action"
ACTION_PREFIX: Final = "PARCELS_ADD_NUMBER_"
TAG_PREFIX: Final = "parcels-number-"
REMIND_AFTER: Final = timedelta(hours=2)
STALE_AFTER: Final = timedelta(days=3)
# Kept this long after it was sent; by then it's long stale.
FORGET_AFTER: Final = timedelta(days=120)
DEBOUNCE_COOLDOWN: Final = 10.0
MAX_REPLY: Final = 500
MAX_NAME: Final = 40
_TOKEN = re.compile(r"[0-9a-f]{16}")
_SPACES = re.compile(r"\s+")

TITLE: Final = "No tracking number"
NOT_ADDED_TITLE: Final = "Tracking number not added"


class Phone(Protocol):
    """A device that gets phone notifications (the notifier's)."""

    @property
    def service(self) -> str:
        """Return the device's notify service."""

    @property
    def kind(self) -> DeviceKind:
        """Return the kind of device."""

    @property
    def persons(self) -> frozenset[str]:
        """Return the persons the device belongs to."""


def _clean(value: Any, limit: int = MAX_NAME) -> str:
    """Collapse whitespace and shorten a text for a notification."""
    text = _SPACES.sub(" ", str(value or "")).strip()
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def _sanitize(raw: Any) -> dict[str, dict[str, Any]]:
    """Return the stored reminders, without damaged ones."""
    if not isinstance(raw, Mapping):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for origin_id, record in raw.items():
        if not isinstance(origin_id, str) or not isinstance(record, Mapping):
            continue
        at = (
            dt_from_str(record.get("at")) if isinstance(record.get("at"), str) else None
        )
        token = record.get("token")
        if at is None or not isinstance(token, str) or not _TOKEN.fullmatch(token):
            continue
        devices = record.get("devices")
        result[origin_id] = {
            "at": dt_to_str(dt_util.as_utc(at)),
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


def _kind(value: str) -> DeviceKind:
    try:
        return DeviceKind(value)
    except ValueError:
        return DeviceKind.OTHER


def _shop(parcel: Parcel, label: str) -> str:
    """Return the shop's name for a reminder."""
    return _clean(parcel.state.merchant) or _clean(label) or "The shop"


def reminder_link(parcel: Parcel) -> str | None:
    """Return the shop's order page a reminder may open: only on an allowed host.

    The page shows the shop's link to who may see the parcel; a phone gets
    it only on a host Parcels' links allow (see :func:`.links.allowed`).
    """
    link = parcel_order_link(parcel)
    return link if allowed(link) else None


def reminder_message(parcel: Parcel, label: str, link: str | None) -> str:
    """Return the text of a parcel's reminder."""
    orders = parcel.state.order_numbers
    order = f"order {_clean(orders[0])}" if orders else "your order"
    where = (
        "Open the order page to find it" if link else "Find it on the shop's website"
    )
    return (
        f"{_shop(parcel, label)} shipped {order} without a tracking number. "
        f"{where}, then add it here."
    )


def not_added_message(text: str) -> str:
    """Return the text sent back for a reply that set no number."""
    if not text:
        return "No number came with the reply. Check the order page and add it again."
    return (
        f"“{_clean(text)}” isn't a tracking number Parcels can use. "
        "Check the order page and add it again."
    )


def late_message(parcel: Parcel, origin: Origin | None, text: str) -> str:
    """Return the text sent back for a reply once no number is awaited.

    The shop is named after the e-mail the reminder was for, which the user
    saw.
    """
    shop = (_clean(origin.merchant) or _clean(origin.label)) if origin else ""
    shop = shop or "The shop"
    number = parcel.state.tracking_number
    if number and normalize_tracking_number(text) == number:
        return f"{shop}'s order already has this tracking number."
    if number or parcel.state.amazon_shipment_ids:
        return f"{shop}'s order already has a tracking number."
    return f"{shop}'s order no longer needs a tracking number."


def reminder_payload(
    kind: DeviceKind,
    token: str,
    *,
    title: str,
    message: str,
    url: str,
    link: str | None,
    actions: bool = True,
) -> dict[str, Any]:
    """Return a reminder for a device: a tap opens the parcel's details.

    Without ``actions`` it's only a notice, in the reminder's place.
    """
    data: dict[str, Any] = {"tag": f"{TAG_PREFIX}{token}"}
    if actions:
        buttons: list[dict[str, Any]] = []
        if link:
            buttons.append({"action": "URI", "title": "Open order page", "uri": link})
        buttons.append(
            {
                "action": f"{ACTION_PREFIX}{token}",
                "title": "Add number",
                "behavior": "textInput",
                "textInputButtonTitle": "Add",
                "textInputPlaceholder": "Tracking number",
            }
        )
        data["actions"] = buttons
    if kind is DeviceKind.ANDROID:
        data["clickAction"] = url
        data["notification_icon"] = DEFAULT_ICON
        data["color"] = DEFAULT_COLOR
    else:
        data["url"] = url
    return {"title": title, "message": message, "data": data}


class NumberReminders:
    """Remind the owners once to add a number a shop didn't send."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, engine: ParcelsEngine
    ) -> None:
        """Initialise the reminders of the hub entry."""
        self.hass = hass
        self.entry = entry
        self._engine = engine
        self._state: dict[str, dict[str, Any]] = {}
        self._saved: str | None = None
        self._lock = asyncio.Lock()
        self._debouncer: Debouncer[Coroutine[Any, Any, None]] | None = None
        self._unsub_timer: CALLBACK_TYPE | None = None
        self._unsub_started: CALLBACK_TYPE | None = None
        self._unsub_action: CALLBACK_TYPE | None = None
        self._ready = False
        self._stopped = False

    @property
    def _data(self) -> dict[str, dict[str, Any]]:
        """Return the reminders sent, kept JSON-safe in the engine data."""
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
        self._unsub_action = self.hass.bus.async_listen(
            ACTION_EVENT, self._async_action, event_filter=_is_reply
        )
        if self.hass.state is CoreState.running:
            await self._async_evaluate()
        else:
            self._unsub_started = async_at_started(self.hass, self._async_hass_started)

    async def _async_hass_started(self, _hass: HomeAssistant) -> None:
        self._unsub_started = None
        await self._async_evaluate()

    async def async_stop(self) -> None:
        """Stop listening; the reminders sent stay on the devices."""
        self._stopped = True
        for unsub in (self._unsub_started, self._unsub_action):
            if unsub is not None:
                unsub()
        self._unsub_started = self._unsub_action = None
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
        """Return counts for the diagnostics: no links, numbers or IDs."""
        records = self._data.values()
        with one_day():
            awaiting = sum(
                1
                for parcel in self._engine.data.parcels.values()
                if awaiting_number(parcel)
            )
        return {
            "awaiting_number": awaiting,
            "sent": len(records),
            "cleared": sum(1 for record in records if record["cleared"]),
        }

    # -- Evaluation -------------------------------------------------------

    async def _async_evaluate(self) -> None:
        """Send the reminders due, take off those no longer true, set the timer."""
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
                    "Updating the tracking number reminders failed: %s",
                    describe_error(err),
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
        records = self._data
        parcels = self._engine.data.parcels
        today = local_date(now)
        start, cutoff = notifier.notification_window(today)
        in_window = start <= now < cutoff and notifier.live_activities_enabled
        next_start = (
            start
            if now < start
            else notifier.notification_window(today + timedelta(1))[0]
        )
        wake: datetime | None = None
        due: list[tuple[str, str]] = []
        with one_day():
            index = {
                origin_id: parcel
                for parcel in parcels.values()
                for origin_id in parcel.origins
            }
            done = [
                origin_id
                for origin_id, record in records.items()
                if not record["cleared"]
                and (
                    (parcel := index.get(origin_id)) is None
                    or not awaiting_number(parcel)
                )
            ]
            muting = Muting.from_options(self.entry.options)
            for parcel in parcels.values():
                if (
                    not awaiting_number(parcel)
                    or not records.keys().isdisjoint(parcel.origins)
                    or muting.mutes(parcel.state)
                ):
                    continue
                anchor = reminder_anchor(parcel)
                if anchor is None or now - anchor.time > STALE_AFTER:
                    continue
                due_at = self._first_start(anchor.time + REMIND_AFTER)
                if due_at > now:
                    wake = due_at if wake is None else min(wake, due_at)
                elif not in_window:
                    wake = next_start if wake is None else min(wake, next_start)
                else:
                    due.append((parcel.id, anchor.id))
        for origin_id in done:
            await self._async_take_off(origin_id)
        for origin_id, record in records.items():
            parcel = index.get(origin_id)
            if not record["cleared"] and parcel is not None and parcel.private:
                await self._async_take_off_private(parcel, record)
        self._forget(now, index)
        if due:
            phones = notifier.phone_recipients()
            for parcel_id, anchor_id in due:
                if (parcel := parcels.get(parcel_id)) is not None:
                    await self._async_remind(parcel, anchor_id, phones)
        return wake

    def _first_start(self, earliest: datetime) -> datetime:
        """Return the first start time of a day at or after a moment."""
        notifier = self._notifier
        assert notifier is not None
        day = local_date(earliest)
        start = notifier.notification_window(day)[0]
        if start >= earliest:
            return start
        return notifier.notification_window(day + timedelta(1))[0]

    async def _async_remind(
        self, parcel: Parcel, anchor_id: str, phones: Iterable[Phone]
    ) -> None:
        """Send a parcel's reminder to its owners' devices."""
        notifier = self._notifier
        anchor = parcel.origins.get(anchor_id)
        owners = frozenset(parcel.state.owners)
        devices = [phone for phone in phones if not phone.persons.isdisjoint(owners)]
        if notifier is None or anchor is None or not devices:
            return
        token = secrets.token_hex(8)
        link = reminder_link(parcel)
        message = reminder_message(parcel, anchor.label, link)
        url = notifier.parcel_url(parcel.id)
        sent: dict[str, str] = {}
        for device in devices:
            payload = reminder_payload(
                device.kind, token, title=TITLE, message=message, url=url, link=link
            )
            if await notifier.async_notify(device.service, device.kind, payload):
                sent[device.service] = device.kind.value
        self._data[anchor_id] = {
            "at": dt_to_str(dt_util.utcnow()),
            "token": token,
            "devices": sent,
            "cleared": False,
        }

    async def _async_take_off(self, origin_id: str) -> None:
        """Take a reminder off the devices it went to."""
        notifier = self._notifier
        record = self._data.get(origin_id)
        if notifier is None or record is None:
            return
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
        """Take a private parcel's reminder off the devices of people who aren't
        its owners, as when it joined someone else's private parcel (#33)."""
        notifier = self._notifier
        if notifier is None:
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

    def _forget(self, now: datetime, index: Mapping[str, Parcel]) -> None:
        """Forget reminders taken off for parcels that are gone, and old ones."""
        records = self._data
        for origin_id, record in list(records.items()):
            at = dt_from_str(record["at"])
            if (record["cleared"] and origin_id not in index) or (
                at is None or now - at > FORGET_AFTER
            ):
                del records[origin_id]

    # -- Replies ----------------------------------------------------------

    async def _async_action(self, event: Event) -> None:
        """Set the number a reply gave, as the user whose phone sent it.

        Only a phone's reply counts: mobile_app fires it as the user the
        phone signed in as. Anything else that fires the event has no user,
        and is ignored.
        """
        if event.context.user_id is None:
            _LOGGER.debug("A reply came without a user; it was ignored")
            return
        action = event.data.get("action")
        token = action[len(ACTION_PREFIX) :] if isinstance(action, str) else ""
        reply = event.data.get("reply_text")
        text = (
            _SPACES.sub(" ", reply).strip()[:MAX_REPLY]
            if isinstance(reply, str)
            else ""
        )
        async with self._lock:
            if self._stopped:
                return
            found = next(
                (
                    (origin_id, record)
                    for origin_id, record in self._data.items()
                    if record["token"] == token
                ),
                None,
            )
            engine = self._engine
            parcel = (
                next(
                    (p for p in engine.data.parcels.values() if found[0] in p.origins),
                    None,
                )
                if found is not None
                else None
            )
            if found is None or parcel is None:
                _LOGGER.debug("A reply came for a parcel Parcels no longer has")
                return
            viewer = await async_viewer(self.hass, event.context.user_id)
            if not viewer.can_see(parcel):
                # Only a leaked token gets here: nobody hears of it.
                _LOGGER.debug("A reply came from a user who can't see the parcel")
                return
            if not awaiting_number(parcel):
                # Late: the parcel got its number elsewhere, or no longer
                # needs one. The reply mustn't replace a carrier's number.
                _LOGGER.debug("A reply came once the parcel awaited no number")
                message = late_message(parcel, parcel.origins.get(found[0]), text)
                await self._async_not_added(
                    found[1], parcel, viewer.persons, message=message, actions=False
                )
                return
            if text and plausible_number(text):
                try:
                    engine.update(
                        parcel.id,
                        {"tracking_number": text},
                        check=key_check(engine, viewer),
                    )
                except HomeAssistantError:
                    pass
                except Exception as err:
                    _LOGGER.error(
                        "Adding a tracking number from a reply failed: %s",
                        describe_error(err),
                    )
                    return
                else:
                    _LOGGER.debug("A reply added a tracking number")
                    return
            await self._async_not_added(
                found[1], parcel, viewer.persons, message=not_added_message(text)
            )

    async def _async_not_added(
        self,
        record: Mapping[str, Any],
        parcel: Parcel,
        persons: frozenset[str],
        *,
        message: str,
        actions: bool = True,
    ) -> None:
        """Tell the user who replied that no number was set.

        It replaces the reminder on that user's devices it went to, or on all
        of them when none is that user's. With ``actions`` he may try again.
        """
        notifier = self._notifier
        if notifier is None:
            return
        services: Mapping[str, str] = record["devices"]
        mine = {
            phone.service
            for phone in notifier.phone_recipients()
            if phone.service in services and not phone.persons.isdisjoint(persons)
        }
        link = reminder_link(parcel) if actions and awaiting_number(parcel) else None
        url = notifier.parcel_url(parcel.id)
        for service, value in services.items():
            if mine and service not in mine:
                continue
            kind = _kind(value)
            payload = reminder_payload(
                kind,
                record["token"],
                title=NOT_ADDED_TITLE,
                message=message,
                url=url,
                link=link,
                actions=actions,
            )
            await notifier.async_notify(service, kind, payload, answer=True)

    # -- Helpers ----------------------------------------------------------

    def _cancel_timer(self) -> None:
        if self._unsub_timer is not None:
            self._unsub_timer()
            self._unsub_timer = None

    async def _async_timer_fired(self, _now: datetime) -> None:
        self._unsub_timer = None
        await self._async_evaluate()

    def _save_if_changed(self) -> None:
        """Ask the engine to save when the reminders changed."""
        snapshot = json.dumps(self._data, sort_keys=True)
        if snapshot != self._saved:
            self._saved = snapshot
            self._engine.async_schedule_save()


@callback
def _is_reply(event_data: Mapping[str, Any]) -> bool:
    """Return True for the actions of Parcels' reminders."""
    action = event_data.get("action")
    return isinstance(action, str) and action.startswith(ACTION_PREFIX)
