"""Orders that ride along with a carrier's package of the day (#46).

Shops pack orders together and carriers' e-mails don't name them, so an
order Parcels can't tie to a package may still be in one that comes the same
day. :func:`.dedup.boxes_of_day` says which of a day's packages may hold
which of its orders, as the notifications count them. Everything else that
counts or lists a day's deliveries goes through :func:`day_rides`, so that
the page, the sensors, Assist, the triggers, the calendar and the
notifications agree:

- an order riding along keeps its own status: nothing here marks it
  delivered or merges it;
- it rides only on its day: today's orders today, and on the page a
  delivered one on the day it came; an order that didn't come is on its own
  the next day, late;
- an order several packages may hold rides with each of them, and counts as
  no delivery of its own;
- it's worked out on what someone may see in full (see
  :class:`.views.Viewer`): a private order rides with a package for its
  owners only, and stays as it was for everyone else, so nothing tells of
  it in the package's row, a count or an event. What everyone sees, as the
  sensors and the events, is worked out on the parcels that aren't private
  (see :func:`shared`).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date

from .const import ParcelStatus
from .dedup import boxes_of_day
from .models import Parcel, ParcelsData, ParcelState, local_date

S = ParcelStatus

# A package or an order with news of these since a day is among its parcels.
_NEWS = frozenset({S.OUT_FOR_DELIVERY, S.READY_FOR_PICKUP, S.ATTEMPTED, S.EXCEPTION})


def on_day(state: ParcelState, day: date) -> bool:
    """Return whether a parcel is among a day's, as the notifications count
    them: delivered that day, expected that day, or out for delivery, ready
    for pickup or with a problem since that day. A late parcel without news
    that day isn't, nor is one without a date: neither is in the day's
    rows, so an order riding along with it would be in none."""
    status = state.status
    if status is S.DELIVERED:
        delivered = state.delivered_at or state.status_time
        return delivered is not None and local_date(delivered) == day
    if state.terminal:
        return False
    if state.eta is not None and state.eta.end == day:
        return True
    return (
        status in _NEWS
        and state.status_time is not None
        and local_date(state.status_time) == day
    )


def shared(parcels: Iterable[Parcel]) -> list[Parcel]:
    """Return the parcels everyone may see in full: none of the private ones."""
    return [parcel for parcel in parcels if not parcel.private]


@dataclass(frozen=True, slots=True)
class Rides:
    """The orders riding along with packages: the packages each rides with,
    and the orders each package may hold."""

    packages: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    orders: Mapping[str, tuple[str, ...]] = field(default_factory=dict)

    def rides(self, parcel_id: str) -> bool:
        """Return whether a parcel rides along with a package."""
        return parcel_id in self.packages

    def with_(self, parcel_id: str) -> tuple[str, ...]:
        """Return the packages a parcel rides along with; none for most."""
        return self.packages.get(parcel_id, ())

    def holds(self, parcel_id: str) -> tuple[str, ...]:
        """Return the orders riding along with a package; none for most."""
        return self.orders.get(parcel_id, ())


NO_RIDES = Rides()


def _rides(covered: Mapping[str, tuple[str, ...]]) -> Rides:
    orders: dict[str, list[str]] = {}
    for order_id, boxes in covered.items():
        for box_id in boxes:
            orders.setdefault(box_id, []).append(order_id)
    return Rides(
        packages=dict(covered),
        orders={box_id: tuple(sorted(ids)) for box_id, ids in orders.items()},
    )


def day_rides(data: ParcelsData, parcels: Iterable[Parcel], day: date) -> Rides:
    """Return which of a day's orders ride along with which of its packages.

    ``parcels`` are what someone may see in full; those put away, or not
    for the home, are no day's.
    """
    pool = [
        parcel
        for parcel in parcels
        if parcel.archived is None and not parcel.not_mine and on_day(parcel.state, day)
    ]
    if len(pool) < 2:
        return NO_RIDES
    return _rides(boxes_of_day(data, pool, day))


def week_rides(data: ParcelsData, parcels: Iterable[Parcel], today: date) -> Rides:
    """Return the orders riding along today, and those delivered on an
    earlier day with a package that came that day, as the page's week shows
    them."""
    visible = [
        parcel for parcel in parcels if parcel.archived is None and not parcel.not_mine
    ]
    covered = dict(day_rides(data, visible, today).packages)
    earlier: dict[date, list[Parcel]] = {}
    for parcel in visible:
        state = parcel.state
        if state.status is not S.DELIVERED:
            continue
        delivered = state.delivered_at or state.status_time
        if delivered is not None and (day := local_date(delivered)) < today:
            earlier.setdefault(day, []).append(parcel)
    for day, delivered in earlier.items():
        covered |= day_rides(data, delivered, day).packages
    return _rides(covered)
