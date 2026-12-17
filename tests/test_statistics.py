"""Tests for the delivery statistics (statistics.py)."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, date, datetime, time
from itertools import count
from typing import Any

from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.const import MailKind, ParcelStatus
from custom_components.parcels.models import (
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    Source,
)
from custom_components.parcels.parsers.base import Eta
from custom_components.parcels.statistics import (
    EARLY,
    LATE,
    MAX_DAYS,
    MIN_RATE,
    MIN_SLOWEST,
    ON_TIME,
    Bucket,
    contribution,
    earliest_day,
    figures,
    last_months,
    promise_kept,
    record_forgotten,
    statistics_json,
    stored_months,
)
from custom_components.parcels.store import apply_retention

S = ParcelStatus
_numbers = count(1)


class Workdays:
    """Monday to Friday, minus some holidays."""

    def __init__(self, *holidays: date) -> None:
        """Keep the holidays."""
        self.holidays = frozenset(holidays)

    def is_working_day(self, day: date) -> bool:
        """Return True on a weekday that isn't a holiday."""
        return day.weekday() < 5 and day not in self.holidays


WEEKDAYS = Workdays()


@pytest.fixture(autouse=True)
def lisbon() -> Generator[None]:
    """Use the Lisbon time zone."""
    previous = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(dt_util.get_time_zone("Europe/Lisbon"))
    yield
    dt_util.set_default_time_zone(previous)


def nov(day: int, hour: int = 10, minute: int = 0) -> datetime:
    """Return a time in November 2026, in Lisbon (UTC then): Monday is the 2nd."""
    return datetime(2026, 11, day, hour, minute, tzinfo=UTC)


# Shipped on Monday 2 November; delivered on Thursday 5 at 15:00.
SHIPPED = nov(2)
DELIVERED = nov(5, 15)


def eta(
    first: int, last: int | None = None, window: tuple[int, int] | None = None
) -> Eta:
    """Return a promise of days in November, with a window in hours."""
    return Eta(
        date(2026, 11, first),
        date(2026, 11, last or first),
        time(window[0]) if window else None,
        time(window[1]) if window else None,
    )


def parcel(
    *,
    shipped: datetime | None = SHIPPED,
    delivered: datetime | None = DELIVERED,
    promises: tuple[tuple[datetime, Eta, Source], ...] = (),
    merchant: str | None = "Loja Exemplo",
    carrier: str | None = "dhl",
    statuses: tuple[tuple[datetime, ParcelStatus], ...] = (),
    **kwargs: Any,
) -> Parcel:
    """Return a parcel from a carrier's e-mails: shipped, its promises, delivered."""
    number = next(_numbers)
    origin = Origin(
        id=f"o{number}",
        source=Source.PARSER,
        time=nov(1),
        merchant=merchant,
        carrier=carrier,
        tracking_number=f"TEST{number:08d}" if carrier else None,
    )
    events = [
        ParcelEvent(time=when, source=source, origin=origin.id, eta=promise)
        for when, promise, source in promises
    ]
    if shipped is not None:
        events.append(
            ParcelEvent(
                time=shipped, source=Source.PARSER, origin=origin.id, status=S.SHIPPED
            )
        )
    events.extend(
        ParcelEvent(time=when, source=Source.PARSER, origin=origin.id, status=status)
        for when, status in statuses
    )
    inferred = kwargs.pop("inferred", False)
    if delivered is not None:
        events.append(
            ParcelEvent(
                time=delivered,
                source=Source.PARSER,
                origin=None if inferred else origin.id,
                status=S.DELIVERED,
                kind=MailKind.DELIVERED,
                inferred=inferred,
                timeless=kwargs.pop("timeless", False),
            )
        )
    return Parcel(
        id=f"p{number}",
        created=nov(1),
        updated=nov(1),
        origins={origin.id: origin},
        events=events,
        **kwargs,
    )


def test_a_delivery_counts_its_working_days_and_its_promise() -> None:
    """Shipped Monday, delivered Thursday: three working days, the day it
    left not counted; the shop promised Wednesday to Thursday: on time.
    """
    found = contribution(
        parcel(promises=((nov(2, 9), eta(4, 5), Source.PARSER),)), WEEKDAYS
    )
    assert found is not None
    assert (found.month, found.carrier, found.shop) == ("2026-11", "dhl", "lojaexemplo")
    assert found.shop_name == "Loja Exemplo"
    assert (found.days, found.first, found.latest) == (3, ON_TIME, ON_TIME)
    assert (found.private, found.inferred, found.missed, found.pickup) == (
        False,
        False,
        False,
        False,
    )


def test_a_holiday_isnt_a_working_day() -> None:
    """A holiday on the Wednesday leaves two working days."""
    found = contribution(parcel(), Workdays(date(2026, 11, 4)))
    assert found is not None
    assert found.days == 2


@pytest.mark.parametrize(
    ("promise", "delivered", "timeless", "kept"),
    [
        (eta(6), nov(5, 15), False, EARLY),
        (eta(5, window=(16, 18)), nov(5, 15), False, EARLY),
        (eta(5, window=(14, 18)), nov(5, 15), False, ON_TIME),
        (eta(4, 5), nov(5, 23, 30), False, ON_TIME),
        (eta(5, window=(9, 12)), nov(5, 15), False, LATE),
        (eta(5, window=(9, 12)), nov(5, 0), True, ON_TIME),
        (eta(3, 4), nov(5, 9), False, LATE),
    ],
)
def test_a_promise_is_kept_early_on_time_or_late(
    promise: Eta, delivered: datetime, timeless: bool, kept: str
) -> None:
    """Before the first day or the window is early; after the last day or
    the window is late; without its time, a delivery counts by its day.
    """
    assert promise_kept(promise, delivered, timeless=timeless) == kept


def test_the_first_and_the_latest_promise_count_apart() -> None:
    """The first promise Parcels saw was Tuesday: late; the latest, Thursday:
    on time. A date typed by hand, or given after the delivery, isn't one.
    """
    found = contribution(
        parcel(
            promises=(
                (nov(1, 9), eta(20), Source.MANUAL),
                (nov(2, 9), eta(3), Source.PARSER),
                (nov(4, 9), eta(5), Source.AI),
                (nov(6, 9), eta(9), Source.SEVENTEENTRACK),
            )
        ),
        WEEKDAYS,
    )
    assert found is not None
    assert (found.first, found.latest) == (LATE, ON_TIME)


def test_a_parcel_collected_at_a_point_counts_up_to_when_it_got_there() -> None:
    """Ready at the point on the promised Wednesday, collected a week later:
    on time, two working days. A missed delivery that took it to the point
    counts at the attempt; one tried again at the door, at the delivery (#21).
    """
    ready = parcel(
        promises=((nov(2, 9), eta(4), Source.PARSER),),
        statuses=((nov(4, 11), S.READY_FOR_PICKUP),),
        delivered=nov(11, 18),
    )
    missed = parcel(
        promises=((nov(2, 9), eta(4), Source.PARSER),),
        delivered=nov(10, 17),
    )
    missed.events.append(
        ParcelEvent(
            time=nov(4, 12),
            source=Source.PARSER,
            status=S.ATTEMPTED,
            collect_by=date(2026, 11, 14),
        )
    )
    again = parcel(promises=((nov(2, 9), eta(4), Source.PARSER),))
    again.events.append(
        ParcelEvent(
            time=nov(4, 12),
            source=Source.PARSER,
            status=S.ATTEMPTED,
            next_attempt=date(2026, 11, 5),
        )
    )
    for item in (missed, again):
        item.touch(nov(12))

    found = [contribution(item, WEEKDAYS) for item in (ready, missed, again)]

    assert [(f.days, f.first) for f in found if f] == [
        (2, ON_TIME),
        (2, ON_TIME),
        (3, LATE),
    ]
    assert [f.month for f in found if f] == ["2026-11"] * 3


def test_only_the_months_that_can_be_shown_are_kept() -> None:
    """A month older than the 24 the statistics show is dropped when a parcel
    is forgotten (#21)."""
    data = ParcelsData()
    record_forgotten(data, parcel(), WEEKDAYS, date(2026, 11, 30))
    data.statistics["months"]["2024-10"] = {"private": 1}
    data.statistics["months"]["2024-12"] = {"private": 1}

    record_forgotten(data, parcel(), WEEKDAYS, date(2026, 11, 30))
    assert list(stored_months(data)) == ["2024-12", "2026-11"]

    record_forgotten(data, parcel(), WEEKDAYS, date(2028, 12, 1))
    assert list(stored_months(data)) == []


def test_missed_deliveries_and_pickups() -> None:
    """A missed delivery, then the parcel collected at a point."""
    found = contribution(
        parcel(statuses=((nov(3, 12), S.ATTEMPTED), (nov(4, 9), S.READY_FOR_PICKUP))),
        WEEKDAYS,
    )
    assert found is not None
    assert found.missed
    assert found.pickup


def test_an_inferred_delivery_counts_only_as_delivered() -> None:
    """No days and no promise for a delivery Parcels inferred."""
    found = contribution(
        parcel(promises=((nov(2, 9), eta(4), Source.PARSER),), inferred=True),
        WEEKDAYS,
    )
    assert found is not None
    assert found.inferred
    assert (found.days, found.first, found.latest) == (None, None, None)


@pytest.mark.parametrize(
    "made",
    [
        lambda: parcel(not_mine=True),
        lambda: parcel(delivered=None),
        lambda: parcel(delivered=None, statuses=((nov(4), S.CANCELLED),)),
        lambda: parcel(delivered=None, statuses=((nov(4), S.RETURNED),)),
    ],
    ids=["not mine", "in transit", "cancelled", "returned"],
)
def test_parcels_that_dont_count(made: Any) -> None:
    """Not mine, not delivered, cancelled and returned parcels count for nothing."""
    assert contribution(made(), WEEKDAYS) is None


def test_the_histogram_holds_more_than_thirty_days_in_its_last_bucket() -> None:
    """Shipped in September: 31 or more working days."""
    found = contribution(parcel(shipped=datetime(2026, 9, 1, 9, tzinfo=UTC)), WEEKDAYS)
    assert found is not None
    assert found.days == MAX_DAYS


def _bucket(days: list[int], promised: int = 0, on_time: int = 0) -> Bucket:
    bucket = Bucket()
    bucket.counts["delivered"] = len(days)
    for value in days:
        bucket.days[value] += 1
    bucket.counts["promised"] = promised
    bucket.counts["on_time"] = on_time
    bucket.counts["late"] = promised - on_time
    return bucket


def test_figures_show_rates_and_the_slowest_only_from_their_minimums() -> None:
    """Counts always; the percentage from 20 promised, the slowest from 30."""
    few = figures(_bucket([1, 2, 2, 3, 9], promised=MIN_RATE - 1, on_time=15))
    assert few["typical_days"] == 2
    assert few["slowest_days"] is None
    assert (few["on_time"], few["promised"], few["on_time_percent"]) == (15, 19, None)
    many = figures(_bucket([1] * 20 + [2] * 6 + [5] * 4, promised=MIN_RATE, on_time=15))
    assert many["timed"] == MIN_SLOWEST
    assert (many["typical_days"], many["slowest_days"]) == (1, 5)
    assert many["on_time_percent"] == 75


def test_private_parcels_are_only_counted(freezer: Any) -> None:
    """Not in any carrier's or shop's row, nor in the total."""
    freezer.move_to("2026-11-20 10:00:00+00:00")
    data = ParcelsData()
    for item in (
        parcel(),
        parcel(private=True),
        parcel(carrier="dpd", merchant="Loja B"),
    ):
        data.parcels[item.id] = item

    result = statistics_json(data, WEEKDAYS, date(2026, 11, 20), 3)

    assert (result["from"], result["to"], result["months"]) == ("2026-09", "2026-11", 3)
    assert result["private_not_counted"] == 1
    assert result["total"]["delivered"] == 2
    assert [
        (row["carrier"], row["name"], row["delivered"]) for row in result["carriers"]
    ] == [
        ("dhl", "DHL", 1),
        ("dpd", "DPD", 1),
    ]
    assert [(row["shop"], row["name"]) for row in result["shops"]] == [
        ("lojab", "Loja B"),
        ("lojaexemplo", "Loja Exemplo"),
    ]
    later = statistics_json(data, WEEKDAYS, date(2027, 3, 1), 3)
    assert later["total"]["delivered"] == 0


def test_forgotten_parcels_stay_counted(freezer: Any) -> None:
    """Retention forgets a delivered parcel: its totals stay as they were,
    and a parcel that didn't count leaves nothing.
    """
    freezer.move_to("2026-11-30 10:00:00+00:00")
    data = ParcelsData()
    kept = parcel(
        promises=((nov(2, 9), eta(4, 5), Source.PARSER),),
        statuses=((nov(3), S.ATTEMPTED),),
    )
    gone = parcel(delivered=None)
    for item in (kept, gone):
        item.archived = nov(6)
        data.parcels[item.id] = item
    before = statistics_json(data, WEEKDAYS, date(2026, 11, 30), 12)

    def forget(item: Parcel) -> None:
        record_forgotten(data, item, WEEKDAYS, date(2027, 3, 1))

    result = apply_retention(
        data, datetime(2027, 3, 1, tzinfo=UTC), purge_days=90, forget=forget
    )

    assert sorted(result.purged) == sorted([kept.id, gone.id])
    assert not data.parcels
    assert list(stored_months(data)) == ["2026-11"]
    assert statistics_json(data, WEEKDAYS, date(2026, 11, 30), 12) == before
    assert before["total"]["delivered"] == 1
    assert before["total"]["missed"] == 1


def test_stored_totals_load_and_survive_a_damaged_store() -> None:
    """Totals round-trip through the store; what can't be read counts as
    nothing; a store from 0.6.0 has none.
    """
    data = ParcelsData()
    record_forgotten(data, parcel(), WEEKDAYS, date(2026, 11, 30))
    loaded = ParcelsData.from_dict(data.as_dict())
    assert loaded.statistics == data.statistics
    assert ParcelsData.from_dict({"parcels": []}).statistics == {}
    damaged = ParcelsData.from_dict(
        {
            "statistics": {
                "months": {
                    "2026-13": {"private": 1},
                    "nonsense": 3,
                    "2026-11": {
                        "private": "x",
                        "carriers": {
                            "dhl": {"delivered": -1, "days": {"x": 1, "3": 2}}
                        },
                        "shops": [],
                    },
                }
            }
        }
    )
    months = stored_months(damaged)
    assert list(months) == ["2026-11"]
    month = months["2026-11"]
    assert month.private == 0
    assert dict(month.carriers["dhl"].days) == {3: 2}
    assert month.carriers["dhl"].counts["delivered"] == 0


def test_a_release_that_doesnt_know_the_totals_loads_the_store() -> None:
    """As 0.6.0 does: a section it doesn't know is left out, nothing else."""
    data = ParcelsData()
    item = parcel()
    data.parcels[item.id] = item
    record_forgotten(data, parcel(), WEEKDAYS, date(2026, 11, 30))
    stored = data.as_dict()
    stored["a_later_section"] = {"x": 1}
    loaded = ParcelsData.from_dict(stored)
    assert list(loaded.parcels) == [item.id]
    assert "a_later_section" not in loaded.as_dict()


def test_months_and_the_earliest_day() -> None:
    """The last months, today's included; the first day the parcels tell of."""
    assert last_months(date(2027, 2, 10), 3) == ["2026-12", "2027-01", "2027-02"]
    assert earliest_day(
        [parcel(shipped=datetime(2025, 12, 30, 9, tzinfo=UTC))]
    ) == date(2025, 12, 30)
    assert earliest_day([]) is None
