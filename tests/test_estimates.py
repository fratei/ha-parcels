"""Tests for the estimated dates of parcels without one."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, date, datetime, timedelta
from itertools import count

from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.const import MailKind, ParcelStatus
from custom_components.parcels.estimates import (
    BASIS_ORDERED,
    BASIS_SHIPPED,
    MAX_SAMPLES,
    SCOPE_CARRIER,
    SCOPE_SHOP,
    SCOPE_SHOP_CARRIER,
    Estimate,
    Estimator,
    add_working_days,
    working_days_after,
)
from custom_components.parcels.models import Origin, Parcel, ParcelEvent, Source
from custom_components.parcels.parsers.base import Eta

S = ParcelStatus
CREATED = datetime(2026, 10, 1, 9, 0, tzinfo=UTC)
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
    """Use the Lisbon time zone, on UTC in November."""
    previous = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(dt_util.get_time_zone("Europe/Lisbon"))
    yield
    dt_util.set_default_time_zone(previous)


def nov(number: int, hour: int = 10) -> datetime:
    """Return a time in November 2026: the 2nd, 9th, 16th and 23rd are Mondays."""
    return datetime(2026, 11, 1, hour, tzinfo=UTC) + timedelta(days=number - 1)


def parcel(
    *,
    shipped: datetime | None = None,
    ordered: datetime | None = None,
    delivered: datetime | None = None,
    merchant: str | None = "Loja Exemplo",
    carrier: str | None = "dhl",
    eta: Eta | None = None,
    private: bool = False,
    inferred: bool = False,
    undated: bool = False,
    status: ParcelStatus | None = None,
) -> Parcel:
    """Return a parcel from a shop's e-mails: ordered, shipped, delivered."""
    number = next(_numbers)
    origin = Origin(
        id=f"o{number}",
        source=Source.PARSER,
        time=CREATED,
        merchant=merchant,
        carrier=carrier,
        tracking_number=f"TEST{number:08d}" if carrier else None,
    )
    events = []
    if ordered is not None:
        events.append(
            ParcelEvent(
                time=ordered, source=Source.PARSER, origin=origin.id, status=S.ORDERED
            )
        )
    if shipped is not None:
        events.append(
            ParcelEvent(
                time=shipped,
                source=Source.PARSER,
                origin=origin.id,
                status=S.SHIPPED,
                eta=eta,
            )
        )
    if delivered is not None:
        events.append(
            ParcelEvent(
                time=delivered,
                source=Source.PARSER,
                origin=None if inferred else origin.id,
                status=S.DELIVERED,
                kind=MailKind.DELIVERED,
                inferred=inferred,
                undated=undated,
                dayless=undated,
            )
        )
    if status is not None:
        events.append(
            ParcelEvent(
                time=nov(30), source=Source.PARSER, origin=origin.id, status=status
            )
        )
    return Parcel(
        id=f"p{number}",
        created=CREATED,
        updated=CREATED,
        origins={origin.id: origin},
        events=events,
        private=private,
    )


def took(*days: int, **kwargs: object) -> list[Parcel]:
    """Return parcels shipped on Monday 2nd that took these working days."""
    return [
        parcel(
            shipped=nov(2),
            delivered=datetime.combine(
                add_working_days(date(2026, 11, 2), number, WEEKDAYS),
                datetime.min.time(),
                tzinfo=UTC,
            )
            + timedelta(hours=15),
            **kwargs,  # type: ignore[arg-type]
        )
        for number in days
    ]


def test_working_days_skip_weekends_and_holidays() -> None:
    """Friday to Monday is one working day; a holiday Monday makes it Tuesday."""
    friday = date(2026, 11, 6)
    assert working_days_after(friday, date(2026, 11, 9), WEEKDAYS) == 1
    assert working_days_after(friday, date(2026, 11, 7), WEEKDAYS) == 1
    assert working_days_after(friday, friday, WEEKDAYS) == 0
    assert add_working_days(friday, 1, WEEKDAYS) == date(2026, 11, 9)
    assert add_working_days(friday, 1, Workdays(date(2026, 11, 9))) == date(
        2026, 11, 10
    )
    assert add_working_days(friday, 0, WEEKDAYS) == friday


def test_estimate_from_the_shops_parcels_by_the_same_carrier() -> None:
    """Three deliveries in 1, 2 and 3 working days: Tuesday to Thursday."""
    history = took(1, 2, 3)
    waiting = parcel(shipped=nov(16))

    estimate = Estimator([*history, waiting], WEEKDAYS).estimate(
        waiting, date(2026, 11, 16)
    )

    assert estimate == Estimate(
        date(2026, 11, 17),
        date(2026, 11, 19),
        low=1,
        high=3,
        samples=3,
        basis=BASIS_SHIPPED,
        scope=SCOPE_SHOP_CARRIER,
    )


def test_the_middle_half_of_the_deliveries() -> None:
    """The 25th and 75th percentiles leave the slowest and the fastest out."""
    history = took(1, 1, 2, 2, 2, 3, 3, 9)
    waiting = parcel(shipped=nov(16))

    estimate = Estimator(history, WEEKDAYS).estimate(waiting, date(2026, 11, 16))

    assert estimate is not None
    assert (estimate.low, estimate.high, estimate.samples) == (1, 3, 8)


def test_fewer_like_it_then_the_carrier_then_the_shop() -> None:
    """Too few of the shop's DHL parcels: the carrier's; then the shop's."""
    others = took(2, 2, 2, merchant="Outra Loja")
    by_ctt = took(4, 4, 4, carrier="ctt")
    waiting_dhl = parcel(shipped=nov(16))
    waiting_gls = parcel(shipped=nov(16), carrier="gls")
    estimator = Estimator([*others, *by_ctt, *took(1)], WEEKDAYS)

    dhl = estimator.estimate(waiting_dhl, date(2026, 11, 16))
    gls = estimator.estimate(waiting_gls, date(2026, 11, 16))

    assert dhl is not None
    assert (dhl.scope, dhl.samples, dhl.low) == (SCOPE_CARRIER, 4, 1)
    assert gls is not None
    assert (gls.scope, gls.samples, gls.low) == (SCOPE_SHOP, 4, 1)


def test_an_order_from_the_shops_orders() -> None:
    """An ordered parcel counts from its order, among the shop's orders."""
    history = [
        parcel(ordered=nov(2), shipped=nov(3), delivered=nov(day, 15))
        for day in (4, 5, 6)
    ]
    waiting = parcel(ordered=nov(16))

    estimate = Estimator(history, WEEKDAYS).estimate(waiting, date(2026, 11, 16))

    assert estimate == Estimate(
        date(2026, 11, 18),
        date(2026, 11, 20),
        low=2,
        high=4,
        samples=3,
        basis=BASIS_ORDERED,
        scope=SCOPE_SHOP,
    )


def test_shipped_without_deliveries_like_it_counts_from_the_order() -> None:
    """A shop whose e-mails never said shipped: its orders tell how long it takes."""
    history = [parcel(ordered=nov(2), delivered=nov(day, 15)) for day in (4, 5, 6)]
    waiting = parcel(ordered=nov(16), shipped=nov(17))

    estimate = Estimator(history, WEEKDAYS).estimate(waiting, date(2026, 11, 17))

    assert estimate is not None
    assert (estimate.basis, estimate.scope) == (BASIS_ORDERED, SCOPE_SHOP)
    assert (estimate.start, estimate.end) == (date(2026, 11, 18), date(2026, 11, 20))


@pytest.mark.parametrize(
    "kwargs",
    [{"private": True}, {"inferred": True}, {"undated": True}],
    ids=["private", "inferred", "undated"],
)
def test_deliveries_that_dont_count(kwargs: dict[str, bool]) -> None:
    """Private parcels, inferred deliveries and those without a day count for nothing."""
    history = [*took(1, 2), *took(3, **kwargs)]
    waiting = parcel(shipped=nov(16))

    assert Estimator(history, WEEKDAYS).estimate(waiting, date(2026, 11, 16)) is None


def test_only_the_newest_deliveries() -> None:
    """Old slow deliveries drop out once enough new ones came."""
    old = [parcel(shipped=nov(2), delivered=nov(13, 15)) for _ in range(5)]
    new = [parcel(shipped=nov(16), delivered=nov(17, 15)) for _ in range(MAX_SAMPLES)]
    waiting = parcel(shipped=nov(23))

    estimate = Estimator([*old, *new], WEEKDAYS).estimate(waiting, date(2026, 11, 23))

    assert estimate is not None
    assert (estimate.samples, estimate.high) == (MAX_SAMPLES, 1)


def test_a_past_estimate_is_none_and_a_late_start_is_today() -> None:
    """Past its latest day there's no estimate; inside it, it starts today."""
    history = took(1, 2, 3)
    waiting = parcel(shipped=nov(16))
    estimator = Estimator(history, WEEKDAYS)

    assert estimator.estimate(waiting, date(2026, 11, 20)) is None
    estimate = estimator.estimate(waiting, date(2026, 11, 18))
    assert estimate is not None
    assert (estimate.start, estimate.end) == (date(2026, 11, 18), date(2026, 11, 19))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"eta": Eta(date(2026, 11, 18), date(2026, 11, 18))},
        {"status": S.ATTEMPTED},
        {"status": S.READY_FOR_PICKUP},
        {"delivered": datetime(2026, 11, 17, 15, tzinfo=UTC)},
        {"merchant": None, "carrier": None},
    ],
    ids=["expected", "attempted", "pickup", "delivered", "unknown"],
)
def test_no_estimate(kwargs: dict[str, object]) -> None:
    """Parcels with a date, a problem, at a pickup point, delivered or unknown."""
    history = took(1, 2, 3)
    waiting = parcel(shipped=nov(16), **kwargs)  # type: ignore[arg-type]

    assert Estimator(history, WEEKDAYS).estimate(waiting, date(2026, 11, 16)) is None


def test_archived_parcels_count_but_get_none() -> None:
    """Archived deliveries still tell how long parcels take."""
    history = took(1, 2, 3)
    for old in history:
        old.archived = nov(20)
    waiting = parcel(shipped=nov(23))
    estimator = Estimator(history, WEEKDAYS)

    assert estimator.estimate(waiting, date(2026, 11, 23)) is not None
    waiting.archived = nov(23)
    assert estimator.estimate(waiting, date(2026, 11, 23)) is None
