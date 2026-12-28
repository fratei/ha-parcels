"""Shared rules for the sensors and the calendar.

The calendar places parcels like the week card
(``frontend/src/placement.ts``), so both show the same days, except that the
week card carries late parcels into today; the calendar keeps their days.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from .attention import delayed_without_day, window_missed
from .const import CARRIER_NAMES, TERMINAL_STATUSES, ParcelStatus
from .models import (
    Parcel,
    ParcelsData,
    ParcelState,
    ReturnEntry,
    local_date,
    time_to_str,
)
from .parsers.base import Eta
from .pickups import waiting
from .return_window import ReturnWindow, open_return_window

S = ParcelStatus

IN_TRANSIT_STATUSES = frozenset(
    {S.SHIPPED, S.IN_TRANSIT, S.OUT_FOR_DELIVERY, S.ATTEMPTED, S.EXCEPTION}
)

PRIVATE_TITLE = "Private parcel"
UNNAMED_TITLE = "Parcel"
STATUS_LABELS: dict[ParcelStatus, str] = {
    S.ORDERED: "Ordered",
    S.SHIPPED: "Shipped",
    S.IN_TRANSIT: "In transit",
    S.OUT_FOR_DELIVERY: "Out for delivery",
    S.DELIVERED: "Delivered",
    S.ATTEMPTED: "Delivery attempted",
    S.EXCEPTION: "Problem",
    S.READY_FOR_PICKUP: "Ready for pickup",
    S.RETURNED: "Returned to sender",
    S.CANCELLED: "Cancelled",
}

KIND_DELIVERED = "delivered"
KIND_RETURNED = "returned"
KIND_PICKUP = "pickup"
KIND_STATUS = "status"
KIND_ETA = "eta"


def _status_day(state: ParcelState) -> date | None:
    return local_date(state.status_time) if state.status_time is not None else None


def arriving_today(state: ParcelState, today: date) -> bool:
    """Return True for an undelivered parcel expected today.

    Like the notifier, a parcel is expected on the last day of its estimate;
    parcels out for delivery since today count too. Parcels waiting at a
    pickup point don't arrive anywhere, also after a missed delivery (see
    :func:`.pickups.waiting`).
    """
    if state.status in TERMINAL_STATUSES or waiting(state):
        return False
    if state.eta is not None and state.eta.end == today:
        return True
    return state.status is S.OUT_FOR_DELIVERY and _status_day(state) == today


def in_transit(state: ParcelState) -> bool:
    """Return True for a parcel on its way: not one waiting at a pickup point."""
    return state.status in IN_TRANSIT_STATUSES and not waiting(state)


def ready_for_pickup(state: ParcelState) -> bool:
    """Return True for a parcel waiting at a pickup point.

    Ready for pickup, or taken to a point after a missed delivery (see
    :func:`.pickups.waiting`).
    """
    return waiting(state)


def delivered_today(state: ParcelState, today: date) -> bool:
    """Return True for a parcel delivered today, in Home Assistant's time zone."""
    if state.status is not S.DELIVERED:
        return False
    delivered = state.delivered_at or state.status_time
    return delivered is not None and local_date(delivered) == today


def today() -> date:
    """Return today in Home Assistant's time zone."""
    return dt_util.now().date()


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = " ".join(value.split())
    return value or None


def carrier_label(state: ParcelState) -> str | None:
    """Return the carrier's name, or None when it's unknown."""
    if not state.carrier or state.carrier == "other":
        return None
    return _clean(state.carrier_name)


def parcel_name(parcel: Parcel, *, number: bool = True) -> str:
    """Return the name of a parcel, private or not: never item names.

    Its shop, else its carrier, else its tracking number unless ``number``
    is off, as for what leaves Home Assistant, else "Parcel".
    """
    state = parcel.state
    return (
        _clean(state.merchant)
        or carrier_label(state)
        or (_clean(state.tracking_number) if number else None)
        or UNNAMED_TITLE
    )


def parcel_title(parcel: Parcel, *, number: bool = True) -> str:
    """Return the name of a parcel: never item names, nothing for private ones."""
    if parcel.private:
        return PRIVATE_TITLE
    return parcel_name(parcel, number=number)


def parcel_attributes(parcel: Parcel) -> dict[str, Any]:
    """Return what a sensor attribute shows of a parcel: no item names."""
    state = parcel.state
    eta = state.eta
    data: dict[str, Any] = {
        "id": parcel.id,
        "status": state.status.value,
        "eta_start": eta.start.isoformat() if eta else None,
        "eta_end": eta.end.isoformat() if eta else None,
        "window_start": time_to_str(eta.window_start) if eta else None,
        "window_end": time_to_str(eta.window_end) if eta else None,
    }
    if parcel.private:
        data["private"] = True
    else:
        data["merchant"] = state.merchant
        data["carrier"] = carrier_label(state)
        data["tracking_number"] = state.tracking_number
    return data


@dataclass(frozen=True, slots=True)
class Placement:
    """The inclusive range of local days on which a parcel shows."""

    kind: str
    first: date
    last: date


def placement(parcel: Parcel, today: date) -> Placement | None:
    """Return the days a parcel covers in the calendar, or None.

    - delivered: the local day of the delivery;
    - returned: its status day;
    - cancelled: hidden;
    - waiting at a pickup point, also after a missed delivery: from its
      status day to today;
    - anything else with an estimate: the estimate;
    - attempted or exception without an estimate: its status day;
    - no estimate: not in the calendar.
    """
    state = parcel.state
    status_day = _status_day(state)
    status = state.status
    if status is S.CANCELLED:
        return None
    if status is S.DELIVERED:
        delivered = state.delivered_at or state.status_time
        day = local_date(delivered) if delivered is not None else None
        return Placement(KIND_DELIVERED, day, day) if day else None
    if status is S.RETURNED:
        return Placement(KIND_RETURNED, status_day, status_day) if status_day else None
    if waiting(state):
        first = status_day or today
        return Placement(KIND_PICKUP, first, max(first, today))
    if state.eta is not None:
        return Placement(KIND_ETA, state.eta.start, max(state.eta.start, state.eta.end))
    if status in (S.ATTEMPTED, S.EXCEPTION) and status_day:
        return Placement(KIND_STATUS, status_day, status_day)
    return None


def count(parcels: Iterable[Parcel], rule: Any, *args: Any) -> list[Parcel]:
    """Return the parcels whose state matches a rule, newest change first."""
    matched = [parcel for parcel in parcels if rule(parcel.state, *args)]
    matched.sort(
        key=lambda p: p.state.status_time or datetime.min.replace(tzinfo=dt_util.UTC),
        reverse=True,
    )
    return matched


def window_bounds(parcel: Parcel, place: Placement) -> tuple[datetime, datetime] | None:
    """Return the local delivery window of a one-day estimate, or None."""
    eta = parcel.state.eta
    if (
        place.kind != KIND_ETA
        or eta is None
        or place.first != place.last
        or eta.window_start is None
        or eta.window_end is None
        or eta.window_end <= eta.window_start
    ):
        return None
    tz = dt_util.get_default_time_zone()
    return (
        datetime.combine(place.first, eta.window_start, tzinfo=tz),
        datetime.combine(place.first, eta.window_end, tzinfo=tz),
    )


def day_after(day: date) -> date:
    """Return the next day (all-day calendar events end exclusively)."""
    return day + timedelta(days=1)


# -- The next delivery, the soonest pickup deadline and the returns waiting --

_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)
_DASH = "\u2013"
# Statuses of a parcel still to arrive at the user's door.
_COMING = frozenset(
    {S.ORDERED, S.SHIPPED, S.IN_TRANSIT, S.OUT_FOR_DELIVERY, S.ATTEMPTED, S.EXCEPTION}
)


def day_text(day: date, today: date) -> str:
    """Return a day as "today", "tomorrow", "yesterday" or "Thu 19 Nov"."""
    if day == today:
        return "today"
    if day == today + timedelta(days=1):
        return "tomorrow"
    if day == today - timedelta(days=1):
        return "yesterday"
    return f"{_WEEKDAYS[day.weekday()]} {day.day} {_MONTHS[day.month - 1]}"


def _hm(value: time) -> str:
    return f"{value.hour:02d}:{value.minute:02d}"


@dataclass(frozen=True, slots=True)
class NextDelivery:
    """The parcel expected soonest: its day, and the window when one is known.

    ``at`` is the start of the window, else the start of the day. ``count``
    is how many parcels are expected that day.
    """

    parcel: Parcel
    day: date
    at: datetime
    window_start: time | None
    window_end: time | None
    count: int
    text: str


def expected_day(state: ParcelState, today: date) -> tuple[date, Eta | None] | None:
    """Return the day a parcel still to come is expected, and its estimate.

    As for "Arriving today", the last day of its estimate; out for delivery
    since today, today; after a missed attempt, the next one, unless the
    parcel was given a later day since: out for delivery keeps that day as
    its estimate. The estimate is None when the day isn't its. A parcel
    waiting at a pickup point isn't expected.
    """
    if state.status not in _COMING or waiting(state):
        return None
    eta = state.eta
    attempt = state.next_attempt if state.status is S.ATTEMPTED else None
    missed = _status_day(state)
    if attempt is not None and (eta is None or missed is None or eta.end <= missed):
        return (attempt, None) if attempt >= today else None
    if eta is not None:
        return (eta.end, eta) if eta.end >= today else None
    if state.status is S.OUT_FOR_DELIVERY and missed == today:
        return today, None
    return None


def next_delivery(
    parcels: Iterable[Parcel], today: date, now: datetime | None = None
) -> NextDelivery | None:
    """Return the parcel expected soonest, from today on.

    Private parcels aren't named anywhere, so they don't count. Neither do
    late parcels nor estimates (see :mod:`.estimates`): only a day a source
    gave. At ``now``, a parcel that missed today's delivery window is like a
    late one (see :func:`.attention.window_missed`), and so is one delayed
    without a new day (see :func:`.attention.delayed_without_day`).
    """
    found: list[tuple[date, time, str, str, Parcel, Eta | None]] = []
    for parcel in parcels:
        if (
            parcel.private
            or delayed_without_day(parcel.state)
            or (now is not None and window_missed(parcel.state, now))
        ):
            continue
        expected = expected_day(parcel.state, today)
        if expected is None:
            continue
        day, eta = expected
        one_day = eta is not None and eta.start == eta.end
        start = eta.window_start if one_day and eta is not None else None
        found.append(
            (
                day,
                start or time.min,
                parcel_title(parcel).casefold(),
                parcel.id,
                parcel,
                eta,
            )
        )
    if not found:
        return None
    day, start, _, _, parcel, eta = min(found, key=lambda row: row[:4])
    one_day = eta is not None and eta.start == eta.end
    window_start = eta.window_start if one_day and eta is not None else None
    window_end = eta.window_end if one_day and eta is not None else None
    when = day_text(day, today)
    if eta is not None and eta.start < eta.end:
        when = (
            f"{day_text(eta.start, today)} {_DASH} {when}"
            if eta.start > today
            else f"by {when}"
        )
    if window_start and window_end and window_end > window_start:
        when = f"{when} {_hm(window_start)}{_DASH}{_hm(window_end)}"
    elif window_end:
        when = f"{when} by {_hm(window_end)}"
    elif window_start:
        when = f"{when} from {_hm(window_start)}"
    tz = dt_util.get_default_time_zone()
    return NextDelivery(
        parcel=parcel,
        day=day,
        at=datetime.combine(day, window_start or time.min, tzinfo=tz),
        window_start=window_start,
        window_end=window_end,
        count=sum(1 for row in found if row[0] == day),
        text=f"{parcel_title(parcel)}, {when}",
    )


@dataclass(frozen=True, slots=True)
class PickupDeadline:
    """The parcel to collect soonest, and the last day to collect it."""

    parcel: Parcel
    day: date
    count: int
    text: str


def pickup_deadline(parcels: Iterable[Parcel], today: date) -> PickupDeadline | None:
    """Return the parcel whose last day to collect it comes first, from today on.

    Private parcels don't count, as for :func:`next_delivery`.
    """
    found = sorted(
        (
            (state.collect_by, parcel_title(parcel).casefold(), parcel.id, parcel)
            for parcel in parcels
            if not parcel.private
            and waiting(state := parcel.state)
            and state.collect_by is not None
            and state.collect_by >= today
        ),
        key=lambda row: row[:3],
    )
    if not found:
        return None
    day, _, _, parcel = found[0]
    place = _clean(parcel.state.pickup_point)
    where = f" at {place.split(',', 1)[0].strip()}" if place else ""
    return PickupDeadline(
        parcel=parcel,
        day=day,
        count=len(found),
        text=f"{parcel_title(parcel)}{where}, until {day_text(day, today)}",
    )


@dataclass(frozen=True, slots=True)
class ReturnDeadline:
    """The delivered parcel whose return window closes first."""

    parcel: Parcel
    window: ReturnWindow
    count: int
    text: str


def return_deadline(
    parcels: Iterable[Parcel], today: date, data: ParcelsData | None = None
) -> ReturnDeadline | None:
    """Return the parcel whose return window closes first, from today on.

    Archived parcels count too: a window outlasts the days before a
    delivered parcel is archived, but not one archived as not for this home.
    Private parcels don't count, as for :func:`next_delivery`. See
    :mod:`.return_window`; ``data`` tells the day of a parcel's order.
    """
    found = sorted(
        (
            (
                window.last_day,
                parcel_title(parcel).casefold(),
                parcel.id,
                parcel,
                window,
            )
            for parcel in parcels
            if not parcel.private
            and (window := open_return_window(parcel, today, data)) is not None
        ),
        key=lambda row: row[:3],
    )
    if not found:
        return None
    day, _, _, parcel, window = found[0]
    name = window.marketplace or parcel_title(parcel)
    if window.report:
        text = f"{name}, report a problem by {day_text(day, today)}"
    else:
        typical = " (typical)" if window.typical else ""
        text = f"{name}, returns until {day_text(day, today)}{typical}"
    return ReturnDeadline(parcel=parcel, window=window, count=len(found), text=text)


def returns_waiting(data: ParcelsData, today: date) -> list[ReturnEntry]:
    """Return the customer returns still to be picked up, soonest first."""
    return sorted(
        (
            entry
            for entry in data.returns.values()
            if entry.archived is None and not entry.done(today)
        ),
        key=lambda entry: (entry.day, entry.id),
    )


def return_attributes(entry: ReturnEntry, linked: Iterable[Parcel]) -> dict[str, Any]:
    """Return what a sensor attribute shows of a customer return: no item names.

    ``linked`` are the parcels of its orders: a private one makes the return
    private too, as in the calendar.
    """
    data: dict[str, Any] = {
        "id": entry.id,
        "day": entry.day.isoformat(),
        "pickup_day_known": entry.pickup is not None,
    }
    if entry.private or any(parcel.private for parcel in linked):
        data["private"] = True
        return data
    carrier = entry.carrier
    data["merchant"] = entry.merchant
    data["carrier"] = (
        CARRIER_NAMES.get(carrier, carrier) if carrier and carrier != "other" else None
    )
    data["tracking_number"] = entry.tracking_number
    return data
