"""When and how Parcels' notifications interrupt.

Quiet hours
    One setting of the hub for every notification of Parcels but its Live
    Activities: status news on iPads, Android phones and iPhones without
    their activity, attention alerts, the heads-up, number and return
    reminders, and the replies to buttons. They run through midnight, from
    the cut-off to the start time of Live Activities unless set otherwise,
    as notifications waited before 0.4.0. What comes during them waits for
    their end, and goes then only if it still holds; a button's reply goes
    at once or not at all. In the first 2 minutes after they end, a device
    hears one alert for what they held (see "One alert at a time" in
    :mod:`.notifier`). Live Activities keep their own start time and
    cut-off, and the persistent notification in Home Assistant doesn't
    wait.
Time-sensitive
    News that matters today breaks through a Focus on iPhones and iPads,
    and wakes an Android phone with high priority: a parcel out for
    delivery, or one to collect by today (see :func:`time_sensitive`). Each
    person can turn time-sensitive notifications off for the companion app
    in iOS Settings.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any, Final

from homeassistant.util import dt as dt_util

from .const import (
    CONF_CUTOFF_TIME,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_START_TIME,
    DEFAULT_CUTOFF_TIME,
    DEFAULT_START_TIME,
    ParcelStatus,
)
from .models import ParcelState, local_date

MIDNIGHT: Final = time(0, 0)
# No quiet hours: the same time twice.
NO_QUIET_HOURS: Final = (MIDNIGHT, MIDNIGHT)
# Statuses whose last day to collect can make their news time-sensitive.
_COLLECT_STATUSES: Final = frozenset(
    {ParcelStatus.READY_FOR_PICKUP, ParcelStatus.ATTEMPTED}
)


def _time(value: Any) -> time | None:
    """Parse an ``HH:MM[:SS]`` option, or return None."""
    if isinstance(value, time):
        return value.replace(tzinfo=None)
    if isinstance(value, str) and (parsed := dt_util.parse_time(value.strip())):
        return parsed.replace(tzinfo=None)
    return None


def _local_at(day: date, value: time) -> datetime:
    """Return a wall-clock time in Home Assistant's time zone, as UTC."""
    local = datetime.combine(day, value, tzinfo=dt_util.get_default_time_zone())
    return dt_util.as_utc(local)


def valid_quiet_hours(start: time, end: time) -> bool:
    """Return True for quiet hours that run through midnight, or none.

    "22:00 to 07:00", "00:00 to 07:00" and "23:00 to 00:00" are quiet hours;
    the same time twice, as "00:00 to 00:00", is none.
    """
    return start in (end, MIDNIGHT) or start > end


@dataclass(frozen=True, slots=True)
class QuietHours:
    """When Parcels' notifications wait: from ``start`` to ``end``.

    They run through midnight; a ``start`` of 00:00 is midnight, and the
    same time twice means none.
    """

    start: time
    end: time

    @classmethod
    def from_options(cls, options: Mapping[str, Any]) -> QuietHours:
        """Read the hub options: unset, the cut-off to the start time."""
        cutoff = _time(options.get(CONF_CUTOFF_TIME)) or time.fromisoformat(
            DEFAULT_CUTOFF_TIME
        )
        start = _time(options.get(CONF_START_TIME)) or time.fromisoformat(
            DEFAULT_START_TIME
        )
        return cls(
            start=_time(options.get(CONF_QUIET_START)) or cutoff,
            end=_time(options.get(CONF_QUIET_END)) or start,
        )

    @property
    def none(self) -> bool:
        """Return True when there are no quiet hours."""
        return not valid_quiet_hours(self.start, self.end) or self.start == self.end

    def allows(self, at: time) -> bool:
        """Return True when a time of day is outside quiet hours."""
        if self.none:
            return True
        return self.end <= at and (self.start == MIDNIGHT or at < self.start)

    def window(self, day: date) -> tuple[datetime, datetime]:
        """Return when a day's notifications may go: from the end to the start.

        Without quiet hours, the whole day, so that each day's window ends
        where the next one's begins.
        """
        if self.none:
            return _local_at(day, MIDNIGHT), _local_at(
                day + timedelta(days=1), MIDNIGHT
            )
        end = (
            _local_at(day + timedelta(days=1), MIDNIGHT)
            if self.start == MIDNIGHT
            else _local_at(day, self.start)
        )
        return _local_at(day, self.end), end

    def quiet(self, now: datetime) -> bool:
        """Return True during quiet hours."""
        start, end = self.window(local_date(now))
        return not start <= now < end

    def next_end(self, now: datetime) -> datetime:
        """Return when the quiet hours now, or the next ones, end."""
        today = local_date(now)
        start = self.window(today)[0]
        return start if now < start else self.window(today + timedelta(days=1))[0]


def time_sensitive(state: ParcelState, today: date) -> bool:
    """Return True for news that matters today.

    A parcel out for delivery, or one ready for pickup, or missed, whose last
    day to collect is today.
    """
    if state.status is ParcelStatus.OUT_FOR_DELIVERY:
        return True
    return state.status in _COLLECT_STATUSES and state.collect_by == today


def mark_time_sensitive(data: dict[str, Any], *, android: bool) -> None:
    """Make a notification's ``data`` time-sensitive.

    On iPhones and iPads it breaks through a Focus (and may be announced);
    an Android phone gets it with high priority, which wakes it even after a
    long while asleep.
    """
    if android:
        # No ttl: a phone that's off or without a connection gets it when it's
        # back, as a late notification beats a lost one. (The companion app's
        # push relay forwards no ttl of 0 anyway.)
        data["priority"] = "high"
    else:
        data.setdefault("push", {})["interruption-level"] = "time-sensitive"


def marked_time_sensitive(data: Any) -> bool:
    """Return True for a notification's ``data`` made time-sensitive."""
    if not isinstance(data, Mapping):
        return False
    push = data.get("push")
    return data.get("priority") == "high" or (
        isinstance(push, Mapping) and push.get("interruption-level") == "time-sensitive"
    )
