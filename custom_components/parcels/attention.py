"""Parcels that need attention: outside their window, late, stuck or delayed.

The page's "Needs attention" filter and count and the alerts (see
:mod:`.alerts`) share these rules. They read a parcel's state, the time and
the working days, and change nothing.

window_missed
    Expected today in a delivery window that ended ``WINDOW_GRACE`` ago, and
    still on its way. Not alerted when the news giving the window came after
    it ended: that news told the phones, as the Live Activity of "out for
    delivery" does, and an alert would sound a second time.
late
    Its expected day (the last day of its estimate) passed, and it's still on
    its way. Or a missed delivery or a problem, without an expected day, is
    from an earlier day. Both are shown, but a missed delivery or a problem
    on or after the expected day, as after "out for delivery", isn't
    alerted as late: the phones were told of the problem itself (see
    :mod:`.notifier`). The week card carries both into today (see
    ``frontend/src/placement.ts``). A customs hold isn't a late delivery:
    it says what it asks, or that it's held (see :mod:`.customs`).
stuck
    Shipped or in transit, without an expected day, and no news for the
    carrier's number of working days (``STUCK_DAYS``). Only parcels that a
    carrier's e-mails, 17TRACK or the Parcel app follow: without them, no
    news is normal.
delayed
    Its newest news is a delay notice. Not alerted when the parcel was out
    for delivery that day: its Live Activity, or its notification, told of
    the step back.

Archived parcels, parcels waiting at a pickup point and parcels delivered
(also by inference), returned or cancelled need nothing.

Each concern has a key that changes when the situation does, such as a new
expected day or new news: the alerts go once per key. It's ``fresh`` while
an alert is still worth sending, so turning the alerts on, or a restart,
doesn't send old news.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Final, Protocol

from homeassistant.util import dt as dt_util

from .const import MailKind, ParcelStatus
from .models import Parcel, ParcelState, Source, is_carrier_mail, local_date
from .parsers.base import Eta
from .pickups import waiting

S = ParcelStatus

REASON_WINDOW: Final = "window_missed"
REASON_LATE: Final = "late"
REASON_STUCK: Final = "stuck"
REASON_DELAYED: Final = "delayed"
# By priority: a parcel's first concern is the one alerted and shown first.
REASONS: Final = (REASON_WINDOW, REASON_LATE, REASON_STUCK, REASON_DELAYED)

# A window counts as missed this long after it ended.
WINDOW_GRACE: Final = timedelta(minutes=30)
# Working days without news after which a parcel is stuck, by carrier: last
# mile carriers scan daily, cross-border consolidators go quiet for days.
STUCK_DAYS_DEFAULT: Final = 4
STUCK_DAYS: Final[dict[str, int]] = {
    "amazon": 3,
    "paack": 3,
    "asendia": 7,
    "cainiao": 7,
    "yunexpress": 7,
}
# Looking further back than this for a working day is pointless: stale
# parcels are archived after 30 days.
_MAX_QUIET_DAYS: Final = 60
# Alerts go at most this many days after the expected day, ...
LATE_FRESH_DAYS: Final = 2
# ... this long after a delay notice, ...
DELAY_FRESH: Final = timedelta(days=1)
# ... and this many working days after a parcel became stuck.
STUCK_FRESH_DAYS: Final = 1

# Statuses of a parcel still to arrive.
_ON_ITS_WAY: Final = frozenset(
    {S.ORDERED, S.SHIPPED, S.IN_TRANSIT, S.OUT_FOR_DELIVERY, S.ATTEMPTED, S.EXCEPTION}
)
_EN_ROUTE: Final = frozenset({S.ORDERED, S.SHIPPED, S.IN_TRANSIT, S.OUT_FOR_DELIVERY})
_PROBLEMS: Final = frozenset({S.ATTEMPTED, S.EXCEPTION})
_MOVING: Final = frozenset({S.SHIPPED, S.IN_TRANSIT})
_TRACKERS: Final = frozenset({Source.SEVENTEENTRACK, Source.PARCELAPP})


class WorkingDaysLike(Protocol):
    """Tells working days apart (see :class:`.workdays.WorkingDays`)."""

    def is_working_day(self, day: date) -> bool:
        """Return True on a working day."""


@dataclass(frozen=True, slots=True)
class Concern:
    """Why a parcel needs attention.

    ``alert`` is False for what the phones were already told of. ``expected``
    is a late parcel's expected day, or with ``since`` the day of its
    problem, or the day a delay notice gives, if it gives one; ``days`` and
    ``last_news`` say how long a stuck parcel has been quiet;
    ``window_start`` and ``window_end`` are the missed window; ``at`` is when
    a delay notice came.
    """

    reason: str
    key: str
    fresh: bool
    alert: bool = True
    expected: date | None = None
    since: bool = False
    days: int | None = None
    last_news: datetime | None = None
    window_start: time | None = None
    window_end: time | None = None
    at: datetime | None = None


def stuck_days(carrier: str | None) -> int:
    """Return the working days without news after which a carrier's parcel is stuck."""
    return STUCK_DAYS.get(carrier or "", STUCK_DAYS_DEFAULT)


def _window_end(state: ParcelState, today: date) -> datetime | None:
    """Return when today's delivery window of a one-day estimate ends, or None."""
    eta = state.eta
    if (
        eta is None
        or eta.start != today
        or eta.end != today
        or eta.window_end is None
        or (eta.window_start is not None and eta.window_end <= eta.window_start)
    ):
        return None
    return datetime.combine(
        today, eta.window_end, tzinfo=dt_util.get_default_time_zone()
    )


def _window_came_late(parcel: Parcel, eta: Eta, today: date, end: datetime) -> bool:
    """Return True when the first news giving today's window came after it ended.

    News comes when its e-mail was sent, or later when it tells of a later
    time, as a tracker's does.
    """
    came = [
        max(entry.time, origin.time)
        if (origin := parcel.origins.get(entry.origin or "")) is not None
        else entry.time
        for entry in parcel.state.timeline
        if not entry.inferred
        and (given := entry.eta) is not None
        and given.start <= today <= given.end
        and given.window_start == eta.window_start
        and given.window_end == eta.window_end
    ]
    return bool(came) and min(came) >= end


def _window_missed(
    state: ParcelState, now: datetime, today: date, parcel: Parcel | None = None
) -> Concern | None:
    if state.status not in _EN_ROUTE:
        return None
    end = _window_end(state, today)
    if end is None or now < end + WINDOW_GRACE:
        return None
    eta = state.eta
    assert eta is not None
    start = eta.window_start
    key = f"window:{today.isoformat()}:{start or ''}-{eta.window_end}"
    return Concern(
        REASON_WINDOW,
        key,
        fresh=True,
        alert=parcel is None or not _window_came_late(parcel, eta, today, end),
        window_start=start,
        window_end=eta.window_end,
    )


def todays_window(state: ParcelState, today: date) -> tuple[str, datetime] | None:
    """Return the key and the end of a parcel's delivery window today, if any.

    The key is the one of its missed-window concern (see ``window_missed``).
    """
    if state.status not in _EN_ROUTE or (end := _window_end(state, today)) is None:
        return None
    eta = state.eta
    assert eta is not None
    return f"window:{today.isoformat()}:{eta.window_start or ''}-{eta.window_end}", end


def arose(concern: Concern, today: date) -> datetime | None:
    """Return when a concern arose, when that's a moment of the day.

    A missed window as its grace ends, a delay as its notice came. A late or
    stuck parcel's comes with the day.
    """
    if concern.reason == REASON_WINDOW and concern.window_end is not None:
        end = datetime.combine(
            today, concern.window_end, tzinfo=dt_util.get_default_time_zone()
        )
        return end + WINDOW_GRACE
    if concern.reason == REASON_DELAYED:
        return concern.at
    return None


def window_missed(state: ParcelState, now: datetime) -> bool:
    """Return True when a parcel on its way missed today's delivery window.

    The next-delivery sensor no longer counts it, as for a late parcel.
    """
    return _window_missed(state, now, local_date(now)) is not None


def delayed_without_day(state: ParcelState) -> bool:
    """Return True when a parcel's newest news is a delay notice without a new day.

    The day it was expected is the one the delay put off: the next-delivery
    sensor no longer counts it, as for a late parcel.
    """
    entries = [
        entry for entry in state.timeline if entry.accepted and not entry.inferred
    ]
    newest = max(entries, key=lambda entry: entry.time, default=None)
    return newest is not None and newest.kind is MailKind.DELAYED and newest.eta is None


def _late(state: ParcelState, today: date) -> Concern | None:
    if state.status is S.EXCEPTION and state.customs is not None:
        return None
    eta = state.eta
    if eta is not None:
        if eta.end >= today:
            return None
        # A missed delivery or a problem on or after the expected day, as
        # after "out for delivery", was told by its own notification.
        told = (
            state.status in _PROBLEMS
            and state.status_time is not None
            and local_date(state.status_time) >= eta.end
        )
        return Concern(
            REASON_LATE,
            f"late:{eta.end.isoformat()}",
            fresh=(today - eta.end).days <= LATE_FRESH_DAYS,
            alert=not told,
            expected=eta.end,
        )
    if state.status not in _PROBLEMS or state.status_time is None:
        return None
    day = local_date(state.status_time)
    if day >= today:
        return None
    return Concern(
        REASON_LATE,
        f"late-since:{day.isoformat()}",
        fresh=False,
        alert=False,
        expected=day,
        since=True,
    )


def last_news(parcel: Parcel) -> datetime | None:
    """Return the time of a parcel's newest news: not the user's, nor inferred.

    News whose day isn't known doesn't count.
    """
    return max(
        (
            event.time
            for event in parcel.events
            if not event.inferred
            and not event.dayless
            and event.source is not Source.MANUAL
        ),
        default=None,
    )


def followed(parcel: Parcel) -> bool:
    """Return True when a carrier's e-mails, 17TRACK or the Parcel app follow a parcel."""
    return any(
        origin.source in _TRACKERS or is_carrier_mail(origin)
        for origin in parcel.origins.values()
    )


def quiet_days(since: date, today: date, workdays: WorkingDaysLike) -> int:
    """Return the working days strictly between a day and today."""
    first = max(since + timedelta(days=1), today - timedelta(days=_MAX_QUIET_DAYS))
    return sum(
        1
        for offset in range((today - first).days)
        if workdays.is_working_day(first + timedelta(days=offset))
    )


def _stuck(parcel: Parcel, today: date, workdays: WorkingDaysLike) -> Concern | None:
    state = parcel.state
    if state.status not in _MOVING or state.eta is not None or not followed(parcel):
        return None
    news = last_news(parcel)
    if news is None:
        return None
    days = quiet_days(local_date(news), today, workdays)
    threshold = stuck_days(state.carrier)
    if days < threshold:
        return None
    return Concern(
        REASON_STUCK,
        f"stuck:{news.isoformat()}",
        fresh=days <= threshold + STUCK_FRESH_DAYS,
        days=days,
        last_news=news,
    )


def _delayed(state: ParcelState, now: datetime) -> Concern | None:
    entries = [
        entry for entry in state.timeline if entry.accepted and not entry.inferred
    ]
    if not entries:
        return None
    newest = max(entries, key=lambda entry: entry.time)
    if newest.kind is not MailKind.DELAYED:
        return None
    day = local_date(newest.time)
    told = any(
        entry.status is S.OUT_FOR_DELIVERY
        and entry.time <= newest.time
        and local_date(entry.time) == day
        for entry in entries
    )
    return Concern(
        REASON_DELAYED,
        f"delayed:{newest.time.isoformat()}",
        fresh=now - newest.time <= DELAY_FRESH,
        alert=not told,
        expected=newest.eta.end if newest.eta is not None else None,
        at=newest.time,
    )


def concerns(parcel: Parcel, now: datetime, workdays: WorkingDaysLike) -> list[Concern]:
    """Return why a parcel needs attention, most important first.

    None for a parcel waiting at a pickup point, also after a missed
    delivery (see :func:`.pickups.waiting`).
    """
    state = parcel.state
    if parcel.archived is not None or state.status not in _ON_ITS_WAY or waiting(state):
        return []
    today = local_date(now)
    found = (
        _window_missed(state, now, today, parcel),
        _late(state, today),
        _stuck(parcel, today, workdays),
        _delayed(state, now),
    )
    return [concern for concern in found if concern is not None]


def next_change(parcels: Iterable[Parcel], now: datetime) -> datetime | None:
    """Return when a delivery window of today is next missed, if one will be.

    A new day changes the rest: the engine looks again after midnight.
    """
    today = local_date(now)
    moments = [
        end + WINDOW_GRACE
        for parcel in parcels
        if parcel.archived is None
        and parcel.state.status in _EN_ROUTE
        and (end := _window_end(parcel.state, today)) is not None
        and end + WINDOW_GRACE > now
    ]
    return min(moments, default=None)
