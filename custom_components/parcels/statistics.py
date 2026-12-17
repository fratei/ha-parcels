"""Delivery statistics: how long deliveries took, and whether they came when promised.

Totals per month, by the day of the delivery in Home Assistant's time zone,
per carrier and per shop. A parcel Parcels keeps counts from what it is now,
worked out when the figures are asked for: undoing a delivery, a merge or a
split changes the totals exactly as it changed the parcel, and the first
start of a release counts the parcels it keeps as live updates would. When
retention forgets a parcel, what it counted for stays in the stored totals
(research-070-ai-stats-export.md, D). Not Home Assistant's long-term
statistics: their hourly means can't give a median or a percentile.

- **Days:** working days from the first news that it left (shipped or in
  transit) to its delivery, as estimates.py counts them: the day it left
  doesn't count, and a later day counts as at least one, even Friday to
  Saturday. Kept as a histogram of 0 to 30 days, and more.
- **On time:** delivered by the end of the first day or window that a carrier
  or a shop gave and Parcels saw (the "first promise Parcels saw": the shop
  may have promised before Parcels saw the parcel), early included; early
  and late are counted apart. Never Parcels' own estimate, nor a date typed
  by hand. The latest promise before the delivery is counted apart.
- **What counts:** a delivery a carrier or shop told, or one marked by hand.
  One Parcels inferred counts as a delivery, but not for days or on time.
  Parcels marked Not mine, and cancelled or returned ones, don't count.
  Private parcels are only counted, apart from every carrier and shop.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
import math
from typing import Any, Final

from homeassistant.util import dt as dt_util

from .const import CARRIER_NAMES, ParcelStatus
from .dedup import shipped_at
from .estimates import working_days_after
from .models import Eta, Parcel, ParcelEvent, ParcelsData, Source, local_date, shop_key
from .pickups import WorkingDaysLike

# Where the totals of forgotten parcels are kept, in .storage/parcels.
STATISTICS_KEY: Final = "statistics"
# The histogram's last bucket holds this many working days or more.
MAX_DAYS: Final = 31
# The months kept of forgotten parcels: as many as can be shown, today's too.
KEPT_MONTHS: Final = 24
# Below these counts, only the counts show (research-070-ai-stats-export.md, D).
MIN_RATE: Final = 20
MIN_SLOWEST: Final = 30
# A carrier or a shop that isn't known.
UNKNOWN: Final = "unknown"

EARLY: Final = "early"
ON_TIME: Final = "on_time"
LATE: Final = "late"

# The counts a bucket keeps; "days" is apart, a histogram.
_COUNTS: Final = (
    "delivered",
    "inferred",
    "promised",
    "early",
    "on_time",
    "late",
    "latest_promised",
    "latest_early",
    "latest_on_time",
    "latest_late",
    "missed",
    "pickups",
)


@dataclass(frozen=True, slots=True)
class Contribution:
    """What one delivered parcel counts for."""

    month: str
    private: bool
    carrier: str
    carrier_name: str | None
    shop: str
    shop_name: str | None
    inferred: bool
    # Working days from shipped to delivered, at most MAX_DAYS; None unknown.
    days: int | None
    # How the delivery kept the first and the latest promise; None without one.
    first: str | None
    latest: str | None
    missed: bool
    pickup: bool


def _promises(parcel: Parcel, delivered: datetime) -> list[ParcelEvent]:
    """Return the days a carrier or a shop gave before the delivery, oldest first."""
    return sorted(
        (
            event
            for event in parcel.events
            if event.eta is not None
            and event.source is not Source.MANUAL
            and not event.inferred
            and not event.dayless
            and event.time < delivered
        ),
        key=lambda event: event.time,
    )


def _arrival(parcel: Parcel, delivered: datetime) -> ParcelEvent | None:
    """Return the news that a parcel collected at a point reached it.

    The missed delivery that took it there, when one did ("Not at home: you
    can collect it from tomorrow"), else when it was ready there; None for a
    parcel brought to the door. The carrier's days and promise end there, not
    when it was collected (#21).
    """
    told = sorted(
        (
            event
            for event in parcel.events
            if not event.inferred
            and event.time < delivered
            and event.status in (ParcelStatus.ATTEMPTED, ParcelStatus.READY_FOR_PICKUP)
        ),
        key=lambda event: event.time,
    )
    ready = next((e for e in told if e.status is ParcelStatus.READY_FOR_PICKUP), None)
    for event in told:
        if event.status is ParcelStatus.ATTEMPTED and (
            event.collect_by is not None
            or event.available_from is not None
            or (ready is not None and event.time <= ready.time)
        ):
            return event
    return ready


def promise_kept(eta: Eta, delivered: datetime, *, timeless: bool) -> str:
    """Return whether a delivery came early, on time or late for a promise.

    Before its first day, or its window on that day, is early; after its last
    day, or its window on that day, is late. A delivery without a time is
    compared by its day.
    """
    local = dt_util.as_local(delivered)
    day = local.date()
    if day < eta.start:
        return EARLY
    if day > eta.end:
        return LATE
    if not timeless:
        clock = local.time().replace(tzinfo=None)
        if day == eta.start and eta.window_start and clock < eta.window_start:
            return EARLY
        if day == eta.end and eta.window_end and clock > eta.window_end:
            return LATE
    return ON_TIME


def _shop(parcel: Parcel) -> tuple[str, str | None]:
    name = " ".join((parcel.state.merchant or "").split()) or None
    key = shop_key(name) if name else ""
    return (key or UNKNOWN), name


def _carrier(parcel: Parcel) -> tuple[str, str | None]:
    state = parcel.state
    code = (state.carrier or "").lower()
    if not code or code == "other":
        return UNKNOWN, None
    return code, state.carrier_name or CARRIER_NAMES.get(code)


def contribution(parcel: Parcel, workdays: WorkingDaysLike) -> Contribution | None:
    """Return what a parcel counts for now; None when it doesn't count."""
    state = parcel.state
    if parcel.not_mine or state.status is not ParcelStatus.DELIVERED:
        return None
    delivered = state.delivered_at or state.status_time
    if delivered is None:
        return None
    day = local_date(delivered)
    timed = not state.inferred and not state.delivered_undated
    days: int | None = None
    first: str | None = None
    latest: str | None = None
    if timed and state.delivered_at is not None:
        # Collected at a point: up to when it got there (see _arrival).
        arrival = _arrival(parcel, state.delivered_at)
        reached = arrival.time if arrival is not None else state.delivered_at
        timeless = arrival.timeless if arrival is not None else state.delivered_timeless
        if (sent := shipped_at(parcel)) is not None and sent <= reached:
            days = min(
                MAX_DAYS,
                working_days_after(local_date(sent), local_date(reached), workdays),
            )
        etas = [
            event.eta for event in _promises(parcel, reached) if event.eta is not None
        ]
        if etas:
            first = promise_kept(etas[0], reached, timeless=timeless)
            latest = promise_kept(etas[-1], reached, timeless=timeless)
    told = [event for event in parcel.events if not event.inferred]
    carrier, carrier_name = _carrier(parcel)
    shop, shop_name = _shop(parcel)
    return Contribution(
        month=f"{day.year:04d}-{day.month:02d}",
        private=parcel.private,
        carrier=carrier,
        carrier_name=carrier_name,
        shop=shop,
        shop_name=shop_name,
        inferred=state.inferred,
        days=days,
        first=first,
        latest=latest,
        missed=any(event.status is ParcelStatus.ATTEMPTED for event in told),
        pickup=any(event.status is ParcelStatus.READY_FOR_PICKUP for event in told),
    )


class Bucket:
    """The counts of some deliveries, and their days as a histogram."""

    __slots__ = ("counts", "days", "name")

    def __init__(self, name: str | None = None) -> None:
        self.name = name
        self.counts: Counter[str] = Counter()
        self.days: Counter[int] = Counter()

    def add(self, found: Contribution, name: str | None) -> None:
        """Count a parcel."""
        if name:
            self.name = name
        counts = self.counts
        counts["delivered"] += 1
        if found.inferred:
            counts["inferred"] += 1
        if found.days is not None:
            self.days[found.days] += 1
        if found.first is not None:
            counts["promised"] += 1
            counts[found.first] += 1
        if found.latest is not None:
            counts["latest_promised"] += 1
            counts[f"latest_{found.latest}"] += 1
        if found.missed:
            counts["missed"] += 1
        if found.pickup:
            counts["pickups"] += 1

    def merge(self, other: Bucket) -> None:
        """Add another bucket's counts; its name, when it has one, is the newer."""
        if other.name:
            self.name = other.name
        self.counts.update(other.counts)
        self.days.update(other.days)

    def as_dict(self) -> dict[str, Any]:
        """Serialise the bucket, without its zeros."""
        data: dict[str, Any] = {key: n for key, n in self.counts.items() if n}
        if self.days:
            data["days"] = {str(days): n for days, n in sorted(self.days.items()) if n}
        if self.name:
            data["name"] = self.name
        return data

    @classmethod
    def from_dict(cls, data: Any) -> Bucket:
        """Read a stored bucket; anything unreadable counts as nothing."""
        bucket = cls()
        if not isinstance(data, Mapping):
            return bucket
        if isinstance(name := data.get("name"), str) and name:
            bucket.name = name
        for key in _COUNTS:
            value = data.get(key)
            if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                bucket.counts[key] = value
        days = data.get("days")
        if isinstance(days, Mapping):
            for key, value in days.items():
                try:
                    count = int(key)
                except TypeError, ValueError:
                    continue
                if (
                    0 <= count <= MAX_DAYS
                    and isinstance(value, int)
                    and not isinstance(value, bool)
                    and value > 0
                ):
                    bucket.days[count] = value
        return bucket


class Month:
    """A month's deliveries: per carrier and per shop, and the private ones."""

    __slots__ = ("carriers", "private", "shops")

    def __init__(self) -> None:
        self.private = 0
        self.carriers: dict[str, Bucket] = {}
        self.shops: dict[str, Bucket] = {}

    def add(self, found: Contribution) -> None:
        """Count a parcel: a private one only as one."""
        if found.private:
            self.private += 1
            return
        self.carriers.setdefault(found.carrier, Bucket()).add(found, found.carrier_name)
        self.shops.setdefault(found.shop, Bucket()).add(found, found.shop_name)

    def merge(self, other: Month) -> None:
        """Add another month's counts."""
        self.private += other.private
        for mine, theirs in (
            (self.carriers, other.carriers),
            (self.shops, other.shops),
        ):
            for key, bucket in theirs.items():
                mine.setdefault(key, Bucket()).merge(bucket)

    def as_dict(self) -> dict[str, Any]:
        """Serialise the month."""
        data: dict[str, Any] = {}
        if self.private:
            data["private"] = self.private
        if self.carriers:
            data["carriers"] = {
                k: b.as_dict() for k, b in sorted(self.carriers.items())
            }
        if self.shops:
            data["shops"] = {k: b.as_dict() for k, b in sorted(self.shops.items())}
        return data

    @classmethod
    def from_dict(cls, data: Any) -> Month:
        """Read a stored month; anything unreadable counts as nothing."""
        month = cls()
        if not isinstance(data, Mapping):
            return month
        private = data.get("private")
        if isinstance(private, int) and not isinstance(private, bool) and private > 0:
            month.private = private
        for name, target in (("carriers", month.carriers), ("shops", month.shops)):
            section = data.get(name)
            if isinstance(section, Mapping):
                for key, value in section.items():
                    if isinstance(key, str) and key:
                        target[key] = Bucket.from_dict(value)
        return month


def _month_key(value: Any) -> str | None:
    if not isinstance(value, str) or len(value) != 7 or value[4] != "-":
        return None
    try:
        year, month = int(value[:4]), int(value[5:])
    except ValueError:
        return None
    return value if 1 <= month <= 12 and 2000 <= year <= 9999 else None


def stored_months(data: ParcelsData) -> dict[str, Month]:
    """Return the totals of forgotten parcels, by month ("YYYY-MM")."""
    section = data.statistics.get("months")
    if not isinstance(section, Mapping):
        return {}
    return {
        key: Month.from_dict(value)
        for raw, value in section.items()
        if (key := _month_key(raw)) is not None
    }


def record_forgotten(
    data: ParcelsData, parcel: Parcel, workdays: WorkingDaysLike, today: date
) -> bool:
    """Keep what a parcel retention forgets counted for; True when it counted.

    Only the last ``KEPT_MONTHS`` months up to ``today`` are kept: no more can
    be shown.
    """
    found = contribution(parcel, workdays)
    if found is None:
        return False
    oldest = last_months(today, KEPT_MONTHS)[0]
    months = stored_months(data)
    if found.month >= oldest:
        months.setdefault(found.month, Month()).add(found)
    data.statistics["months"] = {
        key: month.as_dict() for key, month in sorted(months.items()) if key >= oldest
    }
    return True


def last_months(today: date, count: int) -> list[str]:
    """Return the ``count`` months up to today's, oldest first: "2026-10"…"""
    year, month = today.year, today.month
    keys: list[str] = []
    for _ in range(count):
        keys.append(f"{year:04d}-{month:02d}")
        year, month = (year, month - 1) if month > 1 else (year - 1, 12)
    return keys[::-1]


def months_of(
    data: ParcelsData, workdays: WorkingDaysLike, keys: Iterable[str]
) -> Month:
    """Return the totals of these months: forgotten parcels and those kept."""
    wanted = set(keys)
    total = Month()
    for key, month in stored_months(data).items():
        if key in wanted:
            total.merge(month)
    for parcel in data.parcels.values():
        found = contribution(parcel, workdays)
        if found is not None and found.month in wanted:
            total.add(found)
    return total


def _percentile(days: Counter[int], share: float) -> int | None:
    """Return the nearest-rank percentile of a histogram; None when empty."""
    count = sum(days.values())
    if not count:
        return None
    rank = max(1, math.ceil(share * count))
    seen = 0
    for value in sorted(days):
        seen += days[value]
        if seen >= rank:
            return value
    return max(days)


def figures(bucket: Bucket) -> dict[str, Any]:
    """Return what a bucket says, with the minimums of research note D.

    ``on_time`` counts early ones too. The percentage only from MIN_RATE
    parcels with a promise, the slowest (90th percentile, approximate) only
    from MIN_SLOWEST with their days; below, counts only. 31 days means 31
    or more.
    """
    counts = bucket.counts
    timed = sum(bucket.days.values())
    promised = counts["promised"]
    on_time = counts["early"] + counts["on_time"]
    latest = counts["latest_promised"]
    latest_on_time = counts["latest_early"] + counts["latest_on_time"]
    return {
        "delivered": counts["delivered"],
        "inferred": counts["inferred"],
        "timed": timed,
        "typical_days": _percentile(bucket.days, 0.5),
        "slowest_days": (
            _percentile(bucket.days, 0.9) if timed >= MIN_SLOWEST else None
        ),
        "promised": promised,
        "on_time": on_time,
        "early": counts["early"],
        "late": counts["late"],
        "on_time_percent": (
            round(100 * on_time / promised) if promised >= MIN_RATE else None
        ),
        "latest_promised": latest,
        "latest_on_time": latest_on_time,
        "latest_late": counts["latest_late"],
        "latest_on_time_percent": (
            round(100 * latest_on_time / latest) if latest >= MIN_RATE else None
        ),
        "missed": counts["missed"],
        "pickups": counts["pickups"],
    }


def _rows(buckets: Mapping[str, Bucket], key_name: str) -> list[dict[str, Any]]:
    rows = [
        {key_name: key, "name": bucket.name, **figures(bucket)}
        for key, bucket in buckets.items()
    ]
    rows.sort(key=lambda row: (-row["delivered"], (row["name"] or "").casefold()))
    return rows


def statistics_json(
    data: ParcelsData, workdays: WorkingDaysLike, today: date, months: int
) -> dict[str, Any]:
    """Return the statistics of the last ``months`` months, today's included.

    The same for every user: private parcels are only counted.
    """
    keys = last_months(today, months)
    total = months_of(data, workdays, keys)
    everything = Bucket()
    for bucket in total.carriers.values():
        everything.merge(bucket)
    everything.name = None
    return {
        "from": keys[0],
        "to": keys[-1],
        "months": months,
        "private_not_counted": total.private,
        "total": figures(everything),
        "carriers": _rows(total.carriers, "carrier"),
        "shops": _rows(total.shops, "shop"),
    }


def earliest_day(parcels: Iterable[Parcel]) -> date | None:
    """Return the first day any kept parcel's news tells of, for the holidays."""
    days = [
        local_date(moment)
        for parcel in parcels
        for moment in (parcel.created, *(event.time for event in parcel.events))
    ]
    return min(days, default=None)
