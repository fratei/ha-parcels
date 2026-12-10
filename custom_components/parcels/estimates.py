"""Estimated delivery dates for parcels that have none, from earlier deliveries.

A parcel on its way that no source gave a date gets an estimate from the
deliveries Parcels saw: how many working days each took.

- Shipped or in transit: from the first news that it left (see
  :func:`.dedup.shipped_at`) to its delivery, among the parcels of the same
  shop and carrier; with too few, of the carrier; then of the shop.
- Ordered: from its order (see :func:`.dedup.ordered_at`) to its delivery,
  among the shop's parcels.

It takes at least ``MIN_SAMPLES`` deliveries, the newest ``MAX_SAMPLES``,
and gives their middle half: from the 25th to the 75th percentile, counted
in working days (see :mod:`.workdays`). Only deliveries a source reported
with their day count, of parcels that aren't private: not inferred ones,
and not those that took over ``MAX_WORKING_DAYS``.

An estimate is shown on the page only, labelled as one, with its reasons.
It never starts a Live Activity, the morning notification or an alert,
never counts as today in the sensors or the calendar, and isn't stored.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from math import ceil
from typing import Final, Protocol

from .const import ParcelStatus
from .dedup import ordered_at, shipped_at
from .models import Parcel, ParcelState, local_date, merchant_key

S = ParcelStatus

MIN_SAMPLES: Final = 3
MAX_SAMPLES: Final = 20
# A delivery that took longer went back and forth: it tells nothing.
MAX_WORKING_DAYS: Final = 30
# Looking further for a working day is pointless (see workdays.py).
_MAX_DAYS_OFF: Final = 14

BASIS_SHIPPED: Final = "shipped"
BASIS_ORDERED: Final = "ordered"
SCOPE_SHOP_CARRIER: Final = "shop_carrier"
SCOPE_CARRIER: Final = "carrier"
SCOPE_SHOP: Final = "shop"

_SENT: Final = frozenset({S.SHIPPED, S.IN_TRANSIT})


class WorkingDaysLike(Protocol):
    """Tells working days apart (see :class:`.workdays.WorkingDays`)."""

    def is_working_day(self, day: date) -> bool:
        """Return True on a working day."""


@dataclass(frozen=True, slots=True)
class Estimate:
    """An estimated delivery: the days, and why.

    ``low`` and ``high`` are the working days after ``basis`` (shipping or
    the order) that the ``samples`` deliveries of ``scope`` took.
    """

    start: date
    end: date
    low: int
    high: int
    samples: int
    basis: str
    scope: str


def working_days_after(first: date, last: date, workdays: WorkingDaysLike) -> int:
    """Return the working days after ``first`` up to ``last``.

    A later day counts as at least one: a parcel shipped on a Friday and
    delivered on the Saturday took a day.
    """
    if last <= first:
        return 0
    count = sum(
        1
        for offset in range(1, (last - first).days + 1)
        if workdays.is_working_day(first + timedelta(days=offset))
    )
    return max(1, count)


def add_working_days(day: date, count: int, workdays: WorkingDaysLike) -> date:
    """Return the ``count``-th working day after ``day``; ``day`` for 0."""
    for _ in range(count):
        day += timedelta(days=1)
        for _ in range(_MAX_DAYS_OFF):
            if workdays.is_working_day(day):
                break
            day += timedelta(days=1)
    return day


def _rank(values: list[int], percent: int) -> int:
    """Return the nearest-rank percentile of sorted values."""
    return values[max(1, ceil(percent / 100 * len(values))) - 1]


def _shop(state: ParcelState) -> str | None:
    return merchant_key(state.merchant) or None


def _carrier(state: ParcelState) -> str | None:
    carrier = state.carrier
    return carrier if carrier and carrier != "other" else None


def _delivered(parcel: Parcel) -> datetime | None:
    """Return when a source reported a parcel delivered, with its day."""
    state = parcel.state
    if (
        state.status is not S.DELIVERED
        or state.inferred
        or state.delivered_undated
        or state.delivered_at is None
    ):
        return None
    return state.delivered_at


type _Key = tuple[str, str | None, str | None]


def _keys(basis: str, shop: str | None, carrier: str | None) -> list[tuple[_Key, str]]:
    """Return the groups a parcel's deliveries count in, most alike first."""
    if basis == BASIS_ORDERED:
        return [((basis, shop, None), SCOPE_SHOP)] if shop else []
    keys: list[tuple[_Key, str]] = []
    if shop and carrier:
        keys.append(((basis, shop, carrier), SCOPE_SHOP_CARRIER))
    if carrier:
        keys.append(((basis, None, carrier), SCOPE_CARRIER))
    if shop:
        keys.append(((basis, shop, None), SCOPE_SHOP))
    return keys


class Estimator:
    """Estimates from the deliveries among ``parcels``, archived ones included."""

    def __init__(self, parcels: Iterable[Parcel], workdays: WorkingDaysLike) -> None:
        """Gather how long each delivery took, by shop and carrier."""
        self._workdays = workdays
        found: dict[_Key, list[tuple[datetime, int]]] = defaultdict(list)
        for parcel in parcels:
            if parcel.private or (delivered := _delivered(parcel)) is None:
                continue
            day = local_date(delivered)
            state = parcel.state
            shop, carrier = _shop(state), _carrier(state)
            for basis, anchor in (
                (BASIS_SHIPPED, shipped_at(parcel)),
                (BASIS_ORDERED, ordered_at(parcel)),
            ):
                if anchor is None or anchor > delivered:
                    continue
                days = working_days_after(local_date(anchor), day, workdays)
                if days > MAX_WORKING_DAYS:
                    continue
                for key, _scope in _keys(basis, shop, carrier):
                    found[key].append((delivered, days))
        # The newest deliveries of each group.
        self._samples: dict[_Key, list[int]] = {
            key: sorted(days for _, days in sorted(rows, reverse=True)[:MAX_SAMPLES])
            for key, rows in found.items()
        }

    def estimate(self, parcel: Parcel, today: date) -> Estimate | None:
        """Return a parcel's estimate, or None.

        Only for a parcel on its way, not archived, without an expected date,
        when the deliveries like it are enough and it isn't already past
        their latest day. A shipped parcel without dated news of its
        shipping, or with too few deliveries like it, is counted from its
        order instead.
        """
        state = parcel.state
        if parcel.archived is not None or state.eta is not None:
            return None
        if state.status in _SENT:
            bases = (BASIS_SHIPPED, BASIS_ORDERED)
        elif state.status is S.ORDERED:
            bases = (BASIS_ORDERED,)
        else:
            return None
        shop, carrier = _shop(state), _carrier(state)
        for basis in bases:
            anchor = (
                shipped_at(parcel) if basis == BASIS_SHIPPED else ordered_at(parcel)
            )
            if anchor is None:
                continue
            for key, scope in _keys(basis, shop, carrier):
                samples = self._samples.get(key, [])
                if len(samples) < MIN_SAMPLES:
                    continue
                first = local_date(anchor)
                low, high = _rank(samples, 25), _rank(samples, 75)
                end = add_working_days(first, high, self._workdays)
                if end < today:
                    return None
                start = max(add_working_days(first, low, self._workdays), today)
                return Estimate(start, end, low, high, len(samples), basis, scope)
        return None
