"""Ask iPhones and iPads to reload their Home Assistant widgets.

The companion app's widgets show entity states, and iOS reloads them on its
own schedule. The notification command ``update_widgets`` asks the app to
reload them now; iOS decides whether it may, and allows about 40 to 70
reloads a day. Parcels sends it to the iPhones and iPads that get its phone
notifications (see :mod:`.notifier`) when what its sensors show changes:
the counts, the next delivery, the soonest pickup deadline and the returns
waiting. At most once every ``MIN_INTERVAL`` (the newest change goes when
that time is up), at most ``DAILY_LIMIT`` times a day, never as Parcels
starts, and not while phone notifications are off. The last reload and the
day's count are kept with the engine data, so a restart doesn't start them
over. Android has no such command: its widgets follow the states themselves.
"""

from __future__ import annotations

from collections.abc import Coroutine
from datetime import date, datetime, timedelta
import json
import logging
from typing import TYPE_CHECKING, Any, Final, Protocol

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.util import dt as dt_util

from . import summary
from .const import SIGNAL_DATA_UPDATED
from .models import (
    Parcel,
    ParcelsData,
    date_from_str,
    dt_from_str,
    dt_to_str,
    local_date,
)
from .notifier import DeviceKind, describe_error

if TYPE_CHECKING:
    from .notifier import Notifier

_LOGGER = logging.getLogger(__name__)

COMMAND: Final = "update_widgets"
STATE_KEY: Final = "widget_reloads"
MIN_INTERVAL: Final = timedelta(minutes=15)
DAILY_LIMIT: Final = 24
DEBOUNCE_COOLDOWN: Final = 10.0
_APPLE: Final = frozenset({DeviceKind.IPHONE, DeviceKind.IPAD})


class WidgetHost(Protocol):
    """What the widget refresh needs from the engine."""

    data: ParcelsData
    notifier: Notifier | None

    def visible_parcels(self) -> list[Parcel]:
        """Return the parcels that aren't archived."""

    def async_schedule_save(self) -> None:
        """Save the engine data soon."""


def fingerprint(host: WidgetHost, now: datetime) -> str:
    """Return what the sensors show at ``now``, as a key that changes when they do."""
    today = local_date(now)
    parcels = host.visible_parcels()
    found = summary.next_delivery(parcels, today, now)
    deadline = summary.pickup_deadline(parcels, today)
    returns = summary.return_deadline(host.data.parcels.values(), today, host.data)
    return json.dumps(
        [
            len(summary.count(parcels, summary.arriving_today, today)),
            len(summary.count(parcels, summary.in_transit)),
            len(summary.count(parcels, summary.ready_for_pickup)),
            len(summary.count(parcels, summary.delivered_today, today)),
            found.at.isoformat() if found else None,
            found.text if found else None,
            deadline.day.isoformat() if deadline else None,
            deadline.text if deadline else None,
            len(summary.returns_waiting(host.data, today)),
            returns.window.last_day.isoformat() if returns else None,
            returns.text if returns else None,
        ]
    )


class WidgetRefresh:
    """Send ``update_widgets`` when what the sensors show changed."""

    def __init__(self, hass: HomeAssistant, host: WidgetHost) -> None:
        """Initialise the refresh of the hub entry's widgets."""
        self.hass = hass
        self._host = host
        self._shown: str | None = None
        self._last: datetime | None = None
        self._day: date | None = None
        self._sent_today = 0
        self._debouncer: Debouncer[Coroutine[Any, Any, None]] | None = None
        self._unsub_signal: CALLBACK_TYPE | None = None
        self._unsub_timer: CALLBACK_TYPE | None = None

    async def async_start(self) -> None:
        """Note what the sensors show now, then follow the parcels."""
        if self._debouncer is not None:
            return
        now = dt_util.utcnow()
        self._shown = fingerprint(self._host, now)
        saved = self._host.data.engine.get(STATE_KEY)
        # A reload later than now, from a clock that ran ahead, would hold
        # the reloads back until then: it and its count are forgotten.
        if isinstance(saved, dict) and (
            (last := dt_from_str(saved.get("last"))) is not None and last <= now
        ):
            self._last = last
            self._day = date_from_str(saved.get("day"))
            sent = saved.get("sent")
            self._sent_today = sent if isinstance(sent, int) and sent > 0 else 0
        self._debouncer = Debouncer(
            self.hass,
            _LOGGER,
            cooldown=DEBOUNCE_COOLDOWN,
            immediate=False,
            function=self._async_check,
        )
        self._unsub_signal = async_dispatcher_connect(
            self.hass, SIGNAL_DATA_UPDATED, self._schedule
        )

    async def async_stop(self) -> None:
        """Stop following the parcels."""
        if self._unsub_signal is not None:
            self._unsub_signal()
            self._unsub_signal = None
        self._cancel_timer()
        if self._debouncer is not None:
            self._debouncer.async_shutdown()
            self._debouncer = None

    def diagnostics(self) -> dict[str, Any]:
        """Return when widgets were last asked to reload, and how often today."""
        return {
            "last": self._last.isoformat() if self._last else None,
            "sent_today": self._sent_today,
        }

    @callback
    def _schedule(self) -> None:
        if self._debouncer is not None:
            self._debouncer.async_schedule_call()

    async def _async_check(self) -> None:
        """Ask the widgets to reload when what they show changed, when allowed."""
        notifier = self._host.notifier
        if notifier is None or not notifier.live_activities_enabled:
            return
        now = dt_util.utcnow()
        today = local_date(now)
        shown = fingerprint(self._host, now)
        if shown == self._shown:
            return
        if self._last is not None and now - self._last < MIN_INTERVAL:
            if self._unsub_timer is None:
                self._unsub_timer = async_track_point_in_utc_time(
                    self.hass, self._async_timer_fired, self._last + MIN_INTERVAL
                )
            return
        if self._day != today:
            self._day, self._sent_today = today, 0
        if self._sent_today >= DAILY_LIMIT:
            return
        self._shown, self._last = shown, now
        self._sent_today += 1
        self._host.data.engine[STATE_KEY] = {
            "last": dt_to_str(now),
            "day": today.isoformat(),
            "sent": self._sent_today,
        }
        self._host.async_schedule_save()
        for device in notifier.phone_recipients():
            if device.kind not in _APPLE:
                continue
            try:
                await notifier.async_notify(
                    device.service, device.kind, {"message": COMMAND}
                )
            except Exception as err:  # A widget reload is never worth an error.
                _LOGGER.debug(
                    "Asking widgets to reload failed: %s", describe_error(err)
                )

    async def _async_timer_fired(self, _now: datetime) -> None:
        self._unsub_timer = None
        await self._async_check()

    def _cancel_timer(self) -> None:
        if self._unsub_timer is not None:
            self._unsub_timer()
            self._unsub_timer = None
