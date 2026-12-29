"""What arrives when, for Assist, the LLM tool and the get_deliveries action.

A parcel arrives on a day as the sensors count it: its expected day (the
last of a range) is that day, its next attempt after a missed delivery is,
or, today, it's out for delivery since today. Estimates (see
:mod:`.estimates`) and the day a parcel was handed over to another carrier
are no expected days, so they never count.

Who asks decides what's told: the parcels they may see on the Parcels page
(see :class:`.views.Viewer`). Private parcels are only counted, never named,
since an answer may be spoken aloud. Item names come only with the hub
option that also shows them on the lock screen (``CONF_ITEM_NAMES``); PINs
and pickup codes never.

An order riding along today with a carrier's package that may hold it (see
:mod:`.riding`) is told with that package, when the package answers too:
the package's line says how many orders it may hold, and their names where
item names are allowed (#46).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from typing import Any, Final

from .attention import window_missed
from .const import ACTIVE_STATUSES, TERMINAL_STATUSES, ParcelStatus
from .models import (
    Parcel,
    ParcelsData,
    ParcelState,
    dt_to_str,
    local_date,
    order_label,
    shown_items,
    time_to_str,
)
from .parsers.base import Eta
from .pickups import LastDay, WorkingDaysLike, collectable_from, last_day, waiting
from .riding import NO_RIDES, day_rides
from .summary import carrier_label, parcel_title
from .views import Viewer, shipment_groups

S = ParcelStatus

DAY_TODAY: Final = "today"
DAY_TOMORROW: Final = "tomorrow"
DAY_UPCOMING: Final = "upcoming"
# What the action and the LLM tool can ask for.
DAYS: Final = (DAY_TODAY, DAY_TOMORROW, DAY_UPCOMING)
# Assist only: what's out for delivery now.
OUT_NOW: Final = "out_now"

KIND_OUT: Final = "out_for_delivery"
KIND_EXPECTED: Final = "expected"
KIND_ATTEMPT: Final = "next_attempt"
KIND_DELIVERED: Final = "delivered"
KIND_PICKUP: Final = "ready_for_pickup"
# On its way, without a day yet.
KIND_WAY: Final = "on_its_way"
# The order answers list kinds in.
KIND_ORDER: Final = (
    KIND_OUT,
    KIND_EXPECTED,
    KIND_ATTEMPT,
    KIND_WAY,
    KIND_DELIVERED,
    KIND_PICKUP,
)


def _status_day(state: ParcelState) -> date | None:
    return local_date(state.status_time) if state.status_time is not None else None


def _clean(value: str | None) -> str | None:
    text = " ".join((value or "").split())
    return text or None


def spoken_name(parcel: Parcel) -> str | None:
    """Return what to call a parcel aloud: its shop, else its carrier.

    None when neither is known: a tracking number isn't read out.
    """
    state = parcel.state
    return _clean(state.merchant) or carrier_label(state)


@dataclass(frozen=True, slots=True)
class Arrival:
    """Why a parcel arrives on a day: its kind, and its estimate that day."""

    kind: str
    eta: Eta | None = None


def arrival(state: ParcelState, day: date, today: date) -> Arrival | None:
    """Return why a parcel arrives on ``day``, from ``today`` on, or None.

    Out for delivery since today, it arrives today. After a missed
    delivery, on its next attempt, unless a source gave a later day since.
    Else on the last day of its estimate. A parcel waiting at a pickup
    point doesn't arrive, also after a missed delivery (see
    :func:`.pickups.waiting`).
    """
    if state.status in TERMINAL_STATUSES or waiting(state):
        return None
    status_day = _status_day(state)
    eta = state.eta
    if state.status is S.OUT_FOR_DELIVERY and status_day == today:
        if day != today:
            return None
        return Arrival(KIND_OUT, eta if eta is not None and eta.end == today else None)
    attempt = state.next_attempt if state.status is S.ATTEMPTED else None
    if attempt is not None and (
        eta is None or status_day is None or eta.end <= status_day
    ):
        return Arrival(KIND_ATTEMPT) if attempt == day else None
    if eta is not None and eta.end == day:
        return Arrival(KIND_EXPECTED, eta)
    return None


def _window(
    state: ParcelState, found: Arrival, day: date, today: date, now: datetime
) -> tuple[time | None, time | None]:
    """Return the time window of a one-day estimate, unless it was missed."""
    eta = found.eta
    if (
        eta is None
        or eta.start != eta.end
        or (day == today and window_missed(state, now))
    ):
        return None, None
    return eta.window_start, eta.window_end


def _delivered_on(state: ParcelState, day: date) -> bool:
    """Return True for a delivery reported, not inferred, on ``day``."""
    if state.status is not S.DELIVERED or state.inferred:
        return False
    delivered = state.delivered_at or state.status_time
    return delivered is not None and local_date(delivered) == day


@dataclass(frozen=True, slots=True)
class Line:
    """A parcel named in an answer: why, and when."""

    parcel: Parcel
    kind: str
    # The day it's expected, or its next attempt.
    day: date | None = None
    window_start: time | None = None
    window_end: time | None = None
    # Packages of one shipment are named once (see views.shipment_groups).
    packages: int = 1
    # Those packages, the line's parcel first.
    members: tuple[Parcel, ...] = ()
    # Waiting for pickup: the later day it can be collected from, as a missed
    # delivery's notice may say (see pickups.collectable_from).
    available_from: date | None = None
    # The orders riding along today that its packages may hold (#46).
    riders: tuple[Parcel, ...] = ()


@dataclass(slots=True)
class Answer:
    """The parcels an answer names, and the private ones it counts by kind."""

    ask: str
    today: date
    lines: list[Line] = field(default_factory=list)
    private: Counter[str] = field(default_factory=Counter)
    # Private parcels waiting for pickup that can be collected only from a
    # later day; private[KIND_PICKUP] counts them too.
    private_pickups_later: int = 0

    def of(self, *kinds: str) -> list[Line]:
        """Return the named parcels of some kinds, in order."""
        return [line for line in self.lines if line.kind in kinds]

    def private_of(self, *kinds: str) -> int:
        """Return how many private parcels are of some kinds."""
        return sum(self.private[kind] for kind in kinds)

    @property
    def private_count(self) -> int:
        """Return how many private parcels are counted."""
        return sum(self.private.values())


def _pickup(parcel: Parcel, today: date) -> Line:
    """Return the line of a parcel waiting at a pickup point."""
    return Line(
        parcel, KIND_PICKUP, available_from=collectable_from(parcel.state, today)
    )


def _line(parcel: Parcel, ask: str, today: date, now: datetime) -> Line | None:
    """Return how a parcel answers a question, or None when it doesn't."""
    state = parcel.state
    if ask in (DAY_TODAY, DAY_TOMORROW):
        day = today if ask == DAY_TODAY else today + timedelta(days=1)
        if (found := arrival(state, day, today)) is not None:
            start, end = _window(state, found, day, today, now)
            return Line(parcel, found.kind, day, start, end)
        if ask == DAY_TODAY and _delivered_on(state, today):
            return Line(parcel, KIND_DELIVERED, today)
        if ask == DAY_TODAY and waiting(state):
            return _pickup(parcel, today)
        return None
    if ask == OUT_NOW:
        found = arrival(state, today, today)
        if found is None or found.kind != KIND_OUT:
            return None
        start, end = _window(state, found, today, today, now)
        return Line(parcel, KIND_OUT, today, start, end)
    # Upcoming: every parcel still to come, or waiting for pickup.
    if state.status not in ACTIVE_STATUSES:
        return None
    if waiting(state):
        return _pickup(parcel, today)
    for day in (today, today + timedelta(days=1)):
        if (found := arrival(state, day, today)) is not None:
            start, end = _window(state, found, day, today, now)
            return Line(parcel, found.kind, day, start, end)
    attempt = state.next_attempt if state.status is S.ATTEMPTED else None
    if attempt is not None and attempt > today:
        return Line(parcel, KIND_ATTEMPT, attempt)
    eta = state.eta
    if eta is not None:
        one_day = eta.start == eta.end
        return Line(
            parcel,
            KIND_EXPECTED,
            eta.end,
            eta.window_start if one_day else None,
            eta.window_end if one_day else None,
        )
    return Line(parcel, KIND_WAY)


def _sort_key(line: Line) -> tuple[int, date, time, str, str]:
    return (
        KIND_ORDER.index(line.kind),
        line.day or date.max,
        line.window_start or line.window_end or time.max,
        parcel_title(line.parcel).casefold(),
        line.parcel.id,
    )


def answer(
    parcels: Iterable[Parcel],
    viewer: Viewer,
    ask: str,
    now: datetime,
    *,
    data: ParcelsData | None = None,
) -> Answer:
    """Return the parcels that answer ``ask`` for a viewer, at ``now``.

    Archived parcels and those the viewer may not see are left out; the
    private ones the viewer may see are counted. Packages of one shipment
    count once. With the store, ``data``, an order riding along today with
    packages that answer too is told with them: in their lines' riders, as
    no line of its own (see :mod:`.riding`). A package only expected that
    may hold an order out for delivery, that rides with it alone, is told as
    out for delivery. Among
    what's still to come, an order expected today that may have been only in
    packages that came, and didn't say it came, is on its way, as the
    sensors count it (#46 review 3).
    """
    today = local_date(now)
    result = Answer(ask, today)
    visible = [
        parcel
        for parcel in parcels
        if parcel.archived is None and viewer.can_see(parcel)
    ]
    groups = shipment_groups(visible)
    found = {
        parcel.id: line
        for parcel in visible
        if (line := _line(parcel, ask, today, now)) is not None
    }
    rides = day_rides(data, visible, today) if data is not None else NO_RIDES
    riding = {
        parcel_id
        for parcel_id in found
        if any(box in found for box in rides.with_(parcel_id))
    }
    byid = {parcel.id: parcel for parcel in visible}
    if ask == DAY_UPCOMING:
        for parcel_id, line in list(found.items()):
            boxes = rides.with_(parcel_id)
            if (
                line.kind == KIND_EXPECTED
                and line.day == today
                and boxes
                and parcel_id not in riding
                and all(
                    (box := byid.get(box_id)) is not None
                    and box.state.status is S.DELIVERED
                    for box_id in boxes
                )
            ):
                found[parcel_id] = Line(line.parcel, KIND_WAY)
    named: dict[tuple[str, str], Line] = {}
    for parcel in visible:
        if (line := found.get(parcel.id)) is None or parcel.id in riding:
            continue
        if parcel.private:
            result.private[line.kind] += 1
            if line.available_from is not None:
                result.private_pickups_later += 1
            continue
        key = (groups.get(parcel.id, parcel.id), line.kind)
        if (first := named.get(key)) is None:
            named[key] = replace(line, members=(parcel,))
            continue
        earlier = min(first, line, key=_sort_key)
        members = (*first.members, parcel)
        named[key] = replace(
            earlier,
            packages=first.packages + 1,
            members=(
                earlier.parcel,
                *(member for member in members if member is not earlier.parcel),
            ),
        )
    if riding:
        for key, line in named.items():
            riders = {
                order_id: byid[order_id]
                for member in line.members
                for order_id in rides.holds(member.id)
                if order_id in riding
            }
            if riders:
                # In doubt, an order out for delivery has its package come
                # now: an announcement says "out for delivery" (#46 review),
                # when the order rides with that package alone (#46 review 3).
                out = line.kind in (KIND_EXPECTED, KIND_WAY) and any(
                    found[order_id].kind == KIND_OUT and len(rides.with_(order_id)) == 1
                    for order_id in riders
                )
                named[key] = replace(
                    line,
                    kind=KIND_OUT if out else line.kind,
                    riders=tuple(riders.values()),
                )
    result.lines = sorted(named.values(), key=_sort_key)
    return result


def line_json(
    line: Line,
    *,
    items: bool,
    number: bool = True,
    workdays: WorkingDaysLike | None = None,
) -> dict[str, Any]:
    """Return a named parcel as data: no PIN, items only with ``items`` and
    the tracking numbers of its packages only with ``number``.

    A parcel waiting for pickup has its point and its last day: the
    e-mail's, or with ``workdays`` the typical one (see :mod:`.pickups`);
    and the day it can be collected from, while that's later than today.
    Its packages say how many orders riding along today they may hold, how
    many of those are out for delivery and, once they came, how many didn't
    say they came, and with ``items`` the names of those that aren't private
    (#46).
    """
    state = line.parcel.state
    eta = state.eta
    data: dict[str, Any] = {
        "id": line.parcel.id,
        "name": parcel_title(line.parcel, number=number),
        "shop": _clean(state.merchant),
        "carrier": carrier_label(state),
    }
    if number:
        numbers: list[str] = []
        for member in line.members or (line.parcel,):
            if (found := member.state.tracking_number) and found not in numbers:
                numbers.append(found)
        data["tracking_numbers"] = numbers
    data |= {
        "status": state.status.value,
        "kind": line.kind,
        "expected_day": line.day.isoformat() if line.day else None,
        "expected_from": (
            eta.start.isoformat()
            if eta is not None and line.day == eta.end and eta.start < eta.end
            else None
        ),
        "window_start": time_to_str(line.window_start),
        "window_end": time_to_str(line.window_end),
        "packages": line.packages,
        "may_hold_orders": len(line.riders),
        "may_hold_out_for_delivery": sum(
            rider.state.status is ParcelStatus.OUT_FOR_DELIVERY for rider in line.riders
        ),
        "may_hold_not_confirmed": sum(
            rider.state.status is not ParcelStatus.DELIVERED for rider in line.riders
        )
        if state.status is ParcelStatus.DELIVERED
        else 0,
    }
    if line.kind == KIND_PICKUP:
        last = (
            last_day(state, workdays)
            if workdays is not None
            else LastDay(state.collect_by)
            if state.collect_by is not None
            else None
        )
        data["pickup_point"] = _clean(state.pickup_point)
        data["collect_by"] = last.day.isoformat() if last is not None else None
        data["collect_by_typical"] = bool(last and last.typical)
        data["available_from"] = (
            line.available_from.isoformat() if line.available_from else None
        )
    if line.kind == KIND_DELIVERED:
        data["delivered_at"] = dt_to_str(state.delivered_at or state.status_time)
    if items:
        data["items"] = shown_items(line.parcel)
        data["may_hold"] = [
            label
            for rider in line.riders
            if not rider.private and (label := order_label(rider)) is not None
        ]
    return data


def answer_json(
    found: Answer,
    *,
    items: bool,
    numbers: bool = True,
    workdays: WorkingDaysLike | None = None,
) -> dict[str, Any]:
    """Return an answer as data, for the action and the LLM tool.

    The private parcels are counted, in all and by kind, and apart those
    waiting for pickup that can be collected only from a later day.
    """
    day: date | None = None
    if found.ask == DAY_TODAY:
        day = found.today
    elif found.ask == DAY_TOMORROW:
        day = found.today + timedelta(days=1)
    return {
        "day": found.ask,
        "date": day.isoformat() if day else None,
        "today": found.today.isoformat(),
        "parcels": [
            line_json(line, items=items, number=numbers, workdays=workdays)
            for line in found.lines
        ],
        "private_parcels": found.private_count,
        "private_by_kind": {
            kind: found.private[kind] for kind in KIND_ORDER if found.private[kind]
        },
        "private_pickups_later": found.private_pickups_later,
    }
