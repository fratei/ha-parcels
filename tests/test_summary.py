"""Tests for the rules the sensors and the calendar share."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, date, datetime, time, timedelta, timezone
from typing import Any

from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.const import MailKind, ParcelStatus
from custom_components.parcels.models import (
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    PickupRule,
    ReturnEntry,
    ReturnOrigin,
    Source,
)
from custom_components.parcels.parsers.base import Eta
from custom_components.parcels.summary import (
    KIND_DELIVERED,
    KIND_ETA,
    KIND_PICKUP,
    KIND_RETURNED,
    KIND_STATUS,
    Placement,
    arriving_today,
    count,
    delivered_today,
    in_transit,
    next_delivery,
    parcel_attributes,
    parcel_title,
    pickup_deadline,
    placement,
    ready_for_pickup,
    return_attributes,
    returns_waiting,
    window_bounds,
)

S = ParcelStatus
# Tuesday 17 November 2026: Lisbon is on UTC+0 in November and UTC+1 in July.
TODAY = date(2026, 11, 17)
CREATED = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def lisbon() -> Generator[None]:
    """Use the Lisbon time zone for local dates."""
    previous = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(dt_util.get_time_zone("Europe/Lisbon"))
    yield
    dt_util.set_default_time_zone(previous)


def day(number: int) -> date:
    """Return a day of November 2026."""
    return date(2026, 11, number)


def nov(number: int, hour: int = 9, minute: int = 0) -> datetime:
    """Return a time in November 2026, when Lisbon time is UTC."""
    return datetime(2026, 11, number, hour, minute, tzinfo=UTC)


def step(status: ParcelStatus, when: datetime, eta: Eta | None = None) -> ParcelEvent:
    """Return a status change read from an e-mail."""
    return ParcelEvent(
        time=when, source=Source.PARSER, origin="o1", status=status, eta=eta
    )


def build(
    *events: ParcelEvent,
    parcel_id: str = "p1",
    private: bool = False,
    **origin: Any,
) -> Parcel:
    """Return a parcel made of one e-mail and its status changes."""
    return Parcel(
        id=parcel_id,
        created=CREATED,
        updated=CREATED,
        origins={"o1": Origin(id="o1", source=Source.PARSER, time=CREATED, **origin)},
        events=list(events),
        private=private,
    )


@pytest.mark.parametrize(
    ("today", "expected"), [(day(16), False), (day(17), False), (day(18), True)]
)
def test_arriving_on_the_last_day_of_the_estimate(today: date, expected: bool) -> None:
    """A parcel expected from the 16th to the 18th arrives on the 18th."""
    parcel = build(step(S.IN_TRANSIT, nov(15), Eta(day(16), day(18))))

    assert arriving_today(parcel.state, today) is expected


@pytest.mark.parametrize(
    "status", [S.DELIVERED, S.RETURNED, S.CANCELLED, S.READY_FOR_PICKUP]
)
def test_finished_or_waiting_parcels_are_not_arriving(status: ParcelStatus) -> None:
    """Delivered, returned, cancelled and pickup parcels never arrive."""
    parcel = build(step(S.SHIPPED, nov(16), Eta(TODAY, TODAY)), step(status, nov(17)))

    assert parcel.state.eta == Eta(TODAY, TODAY)
    assert not arriving_today(parcel.state, TODAY)


def test_a_missed_delivery_waiting_at_a_point_waits() -> None:
    """Taken to a point after a missed delivery, without a next attempt, a
    parcel waits for pickup there, as one ready for pickup does: not in
    transit, arriving or expected, and in the calendar from its day to
    today. With a next attempt, it's still on its way.
    """
    missed = build(
        step(S.IN_TRANSIT, nov(15), Eta(TODAY, TODAY)),
        step(S.ATTEMPTED, nov(17, 10)),
        merchant="Loja Exemplo",
        carrier="ctt",
        pickup_point="Loja CTT Avenidas Novas, Rua Exemplo 1",
    )
    state = missed.state
    assert ready_for_pickup(state)
    assert not in_transit(state)
    assert not arriving_today(state, TODAY)
    assert next_delivery([missed], TODAY) is None
    assert placement(missed, day(19)) == Placement(KIND_PICKUP, TODAY, day(19))

    retry = build(
        step(S.IN_TRANSIT, nov(15), Eta(TODAY, TODAY)),
        ParcelEvent(
            time=nov(17, 10),
            source=Source.PARSER,
            origin="o1",
            status=S.ATTEMPTED,
            next_attempt=day(18),
        ),
        pickup_point="Loja CTT Avenidas Novas",
    )
    assert in_transit(retry.state)
    assert not ready_for_pickup(retry.state)


def test_out_for_delivery_since_today_is_arriving() -> None:
    """A parcel out for delivery since today arrives today despite a longer ETA."""
    parcel = build(step(S.OUT_FOR_DELIVERY, nov(17, 7), Eta(TODAY, day(19))))

    assert arriving_today(parcel.state, TODAY)
    assert not arriving_today(parcel.state, day(18))
    assert arriving_today(parcel.state, day(19))


def test_out_for_delivery_since_yesterday_is_not_arriving() -> None:
    """A parcel still out for delivery from yesterday isn't expected today."""
    parcel = build(step(S.OUT_FOR_DELIVERY, nov(16, 7)))

    assert parcel.state.eta == Eta(day(16), day(16))
    assert arriving_today(parcel.state, day(16))
    assert not arriving_today(parcel.state, TODAY)


def test_out_for_delivery_counts_on_the_local_day() -> None:
    """Out for delivery at 00:30 in Lisbon summer time counts for that day."""
    when = datetime(2026, 7, 14, 23, 30, tzinfo=UTC)
    parcel = build(
        step(S.OUT_FOR_DELIVERY, when, Eta(date(2026, 7, 15), date(2026, 7, 17)))
    )

    assert arriving_today(parcel.state, date(2026, 7, 15))
    assert not arriving_today(parcel.state, date(2026, 7, 14))


def test_parcel_without_estimate_is_not_arriving() -> None:
    """A shipped parcel without an estimate isn't expected on any day."""
    parcel = build(step(S.SHIPPED, nov(17)))

    assert not arriving_today(parcel.state, TODAY)


PARIS_HALF_PAST_MIDNIGHT = datetime(
    2026, 11, 17, 0, 30, tzinfo=timezone(timedelta(hours=1))
)
JULY_HALF_PAST_ELEVEN_UTC = datetime(2026, 7, 14, 23, 30, tzinfo=UTC)


@pytest.mark.parametrize(
    ("delivered", "today", "expected"),
    [
        # 00:30 in Paris is still 23:30 on the 16th in Lisbon.
        (PARIS_HALF_PAST_MIDNIGHT, day(16), True),
        (PARIS_HALF_PAST_MIDNIGHT, day(17), False),
        # 23:30 UTC in July is already 00:30 on the 15th in Lisbon.
        (JULY_HALF_PAST_ELEVEN_UTC, date(2026, 7, 15), True),
        (JULY_HALF_PAST_ELEVEN_UTC, date(2026, 7, 14), False),
    ],
)
def test_delivered_today_uses_the_local_day(
    delivered: datetime, today: date, expected: bool
) -> None:
    """The delivery day is the day in Home Assistant's time zone."""
    parcel = build(
        step(S.SHIPPED, delivered - timedelta(days=2)), step(S.DELIVERED, delivered)
    )

    assert delivered_today(parcel.state, today) is expected


def test_delivered_today_keeps_the_first_delivery() -> None:
    """A second delivery e-mail the next morning doesn't move the delivery day."""
    parcel = build(
        step(S.SHIPPED, nov(15)),
        step(S.DELIVERED, nov(16, 18)),
        step(S.DELIVERED, nov(17, 8)),
    )

    assert delivered_today(parcel.state, day(16))
    assert not delivered_today(parcel.state, TODAY)


def test_undelivered_parcel_is_not_delivered_today() -> None:
    """Only delivered parcels count as delivered today."""
    parcel = build(step(S.OUT_FOR_DELIVERY, nov(17)))

    assert not delivered_today(parcel.state, TODAY)


@pytest.mark.parametrize(
    ("origin", "title"),
    [
        pytest.param(
            {"merchant": " Fnac \n Portugal ", "carrier": "ctt"},
            "Fnac Portugal",
            id="merchant",
        ),
        pytest.param(
            {"merchant": "   ", "carrier": "ctt", "tracking_number": "ZX1234567"},
            "CTT",
            id="carrier",
        ),
        pytest.param(
            {"carrier": "other", "tracking_number": "ZX1234567"},
            "ZX1234567",
            id="other-carrier",
        ),
        pytest.param({"tracking_number": "ZX1234567"}, "ZX1234567", id="number"),
        pytest.param({"items": ("Merino Wool Beanie",)}, "Parcel", id="unnamed"),
    ],
)
def test_parcel_title(origin: dict[str, Any], title: str) -> None:
    """The title is the shop, the carrier or the number, never an item."""
    parcel = build(step(S.SHIPPED, nov(16)), **origin)

    assert parcel_title(parcel) == title


def test_parcel_attributes() -> None:
    """Attributes show the estimate, shop, carrier and number, never items."""
    parcel = build(
        step(S.IN_TRANSIT, nov(16), Eta(day(18), day(20))),
        merchant="Zalando",
        carrier="dpd",
        tracking_number="ZX1234567",
        items=("Merino Wool Beanie",),
    )

    assert parcel_attributes(parcel) == {
        "id": "p1",
        "status": "in_transit",
        "eta_start": "2026-11-18",
        "eta_end": "2026-11-20",
        "window_start": None,
        "window_end": None,
        "merchant": "Zalando",
        "carrier": "DPD",
        "tracking_number": "ZX1234567",
    }


def test_private_parcel_shows_no_details() -> None:
    """A private parcel is titled "Private parcel" and hides shop and number."""
    parcel = build(
        step(S.OUT_FOR_DELIVERY, nov(17, 8), Eta(TODAY, TODAY, time(13), time(14))),
        private=True,
        merchant="Zalando",
        carrier="dpd",
        tracking_number="ZX1234567",
        items=("Merino Wool Beanie",),
    )

    assert parcel_title(parcel) == "Private parcel"
    assert parcel_attributes(parcel) == {
        "id": "p1",
        "status": "out_for_delivery",
        "eta_start": "2026-11-17",
        "eta_end": "2026-11-17",
        "window_start": "13:00",
        "window_end": "14:00",
        "private": True,
    }


@pytest.mark.parametrize(
    ("events", "expected"),
    [
        pytest.param(
            [step(S.SHIPPED, nov(15)), step(S.CANCELLED, nov(16))], None, id="cancelled"
        ),
        pytest.param(
            [
                step(S.SHIPPED, nov(15), Eta(day(19), day(19))),
                step(S.DELIVERED, nov(17, 10)),
            ],
            Placement(KIND_DELIVERED, day(17), day(17)),
            id="delivered-before-estimate",
        ),
        pytest.param(
            [
                step(S.SHIPPED, nov(10)),
                step(S.DELIVERED, nov(12)),
                step(S.RETURNED, nov(15)),
            ],
            Placement(KIND_RETURNED, day(15), day(15)),
            id="returned",
        ),
        pytest.param(
            [step(S.READY_FOR_PICKUP, nov(15), Eta(day(15), day(22)))],
            Placement(KIND_PICKUP, day(15), TODAY),
            id="waiting-since-the-15th",
        ),
        pytest.param(
            [step(S.IN_TRANSIT, nov(15), Eta(day(18), day(20)))],
            Placement(KIND_ETA, day(18), day(20)),
            id="estimate",
        ),
        pytest.param(
            [step(S.ATTEMPTED, nov(16), Eta(day(18), day(18)))],
            Placement(KIND_ETA, day(18), day(18)),
            id="attempted-with-estimate",
        ),
        pytest.param(
            [step(S.ATTEMPTED, nov(16))],
            Placement(KIND_STATUS, day(16), day(16)),
            id="attempted",
        ),
        pytest.param(
            [step(S.EXCEPTION, nov(16))],
            Placement(KIND_STATUS, day(16), day(16)),
            id="exception",
        ),
        pytest.param([step(S.SHIPPED, nov(16))], None, id="no-estimate"),
    ],
)
def test_placement(events: list[ParcelEvent], expected: Placement | None) -> None:
    """Each status covers its own days in the calendar."""
    assert placement(build(*events), TODAY) == expected


@pytest.mark.parametrize(
    ("when", "offset"),
    [
        (datetime(2026, 7, 15, 7, 0, tzinfo=UTC), "+01:00"),
        (datetime(2026, 11, 17, 7, 0, tzinfo=UTC), "+00:00"),
    ],
)
def test_window_bounds_are_local_times(when: datetime, offset: str) -> None:
    """A one-day window becomes times in Home Assistant's time zone."""
    on = when.date()
    parcel = build(step(S.OUT_FOR_DELIVERY, when, Eta(on, on, time(13), time(14, 30))))

    bounds = window_bounds(parcel, placement(parcel, on))

    assert bounds is not None
    assert [bound.isoformat() for bound in bounds] == [
        f"{on}T13:00:00{offset}",
        f"{on}T14:30:00{offset}",
    ]


@pytest.mark.parametrize(
    "events",
    [
        pytest.param(
            [step(S.IN_TRANSIT, nov(16), Eta(day(18), day(19), time(9), time(12)))],
            id="several-days",
        ),
        pytest.param(
            [step(S.IN_TRANSIT, nov(16), Eta(day(18), day(18), time(14), time(13)))],
            id="inverted",
        ),
        pytest.param(
            [step(S.IN_TRANSIT, nov(16), Eta(day(18), day(18), time(9)))],
            id="open-ended",
        ),
        pytest.param(
            [step(S.IN_TRANSIT, nov(16), Eta(day(18), day(18)))], id="no-window"
        ),
        pytest.param(
            [
                step(
                    S.OUT_FOR_DELIVERY,
                    nov(17, 8),
                    Eta(TODAY, TODAY, time(13), time(14)),
                ),
                step(S.DELIVERED, nov(17, 13, 20)),
            ],
            id="delivered",
        ),
    ],
)
def test_window_bounds_need_a_one_day_window(events: list[ParcelEvent]) -> None:
    """Only an undelivered one-day estimate with a proper window gets times."""
    parcel = build(*events)
    place = placement(parcel, TODAY)

    assert place is not None
    assert window_bounds(parcel, place) is None


def test_count_lists_matches_newest_first() -> None:
    """count keeps the parcels matching a rule, latest status change first."""
    older = build(step(S.IN_TRANSIT, nov(15)), parcel_id="older")
    newer = build(step(S.OUT_FOR_DELIVERY, nov(17, 8)), parcel_id="newer")
    delivered = build(step(S.DELIVERED, nov(17, 9)), parcel_id="delivered")
    parcels = [older, delivered, newer]

    assert [p.id for p in count(parcels, in_transit)] == ["newer", "older"]
    assert [p.id for p in count(parcels, arriving_today, TODAY)] == ["newer"]


def expected(
    parcel_id: str,
    eta: Eta | None,
    *,
    status: ParcelStatus = S.IN_TRANSIT,
    **origin: Any,
) -> Parcel:
    """Return a parcel on its way, expected as ``eta`` says."""
    return build(
        step(status, nov(16, 8), eta),
        parcel_id=parcel_id,
        **{"merchant": parcel_id.title(), "carrier": "dpd", **origin},
    )


def test_next_delivery_is_the_soonest_expected_day() -> None:
    """The window's start when there is one; the day's start otherwise."""
    parcels = [
        expected("later", Eta(day(19), day(19))),
        expected("window", Eta(TODAY, TODAY, time(13), time(14))),
        expected("today", Eta(TODAY, TODAY), merchant="Zalando"),
        expected("late", Eta(day(15), day(16))),
    ]

    found = next_delivery(parcels, TODAY)

    assert found is not None
    assert found.parcel.id == "today"
    assert found.at == datetime(2026, 11, 17, 0, 0, tzinfo=UTC)
    assert found.count == 2
    assert found.text == "Zalando, today"
    found = next_delivery(parcels[:2], TODAY)
    assert found is not None
    assert found.parcel.id == "window"
    assert found.at == datetime(2026, 11, 17, 13, 0, tzinfo=UTC)
    assert (found.window_start, found.window_end) == (time(13), time(14))
    assert found.text == "Window, today 13:00\u201314:00"


@pytest.mark.parametrize(
    ("eta", "text"),
    [
        (Eta(day(19), day(21)), "Shop, Thu 19 Nov \u2013 Sat 21 Nov"),
        (Eta(day(16), day(18)), "Shop, by tomorrow"),
        (Eta(day(18), day(18), None, time(12)), "Shop, tomorrow by 12:00"),
        (Eta(day(18), day(18), time(9)), "Shop, tomorrow from 09:00"),
    ],
)
def test_next_delivery_text(eta: Eta, text: str) -> None:
    """A range, a window's end or its start, as a person would say it."""
    found = next_delivery([expected("shop", eta)], TODAY)

    assert found is not None
    assert found.text == text
    assert found.day == eta.end


def test_next_delivery_without_a_date() -> None:
    """Out for delivery since today counts today; after a missed attempt, the next."""
    out = build(step(S.OUT_FOR_DELIVERY, nov(17, 8)), parcel_id="out", carrier="dpd")
    missed = build(
        ParcelEvent(
            time=nov(17, 11),
            source=Source.PARSER,
            origin="o1",
            status=S.ATTEMPTED,
            next_attempt=day(18),
        ),
        parcel_id="missed",
        carrier="ctt",
        merchant="Loja Exemplo",
    )

    found = next_delivery([missed], TODAY)
    assert found is not None
    assert (found.day, found.text) == (day(18), "Loja Exemplo, tomorrow")
    found = next_delivery([missed, out], TODAY)
    assert found is not None
    assert found.parcel.id == "out"


def test_next_delivery_after_a_missed_delivery_out_for_delivery() -> None:
    """Out for delivery, then missed: the next attempt, without the missed window.

    A later day the carrier gives after the attempt wins over it.
    """
    out = step(S.OUT_FOR_DELIVERY, nov(17, 7), Eta(TODAY, TODAY, time(13), time(14)))

    def missed(eta: Eta | None = None) -> Parcel:
        return build(
            out,
            ParcelEvent(
                time=nov(17, 14),
                source=Source.PARSER,
                origin="o1",
                status=S.ATTEMPTED,
                next_attempt=day(18),
                eta=eta,
            ),
            parcel_id="missed",
            carrier="ctt",
            merchant="Loja Exemplo",
        )

    assert missed().state.eta == Eta(TODAY, TODAY, time(13), time(14))
    for today in (TODAY, day(18)):
        found = next_delivery([missed()], today)
        assert found is not None
        assert (found.day, found.window_start, found.window_end) == (
            day(18),
            None,
            None,
        )
    found = next_delivery([missed()], TODAY)
    assert found is not None
    assert found.text == "Loja Exemplo, tomorrow"
    assert next_delivery([missed()], day(19)) is None
    later = next_delivery([missed(Eta(day(19), day(19)))], TODAY)
    assert later is not None
    assert later.day == day(19)


def test_next_delivery_leaves_a_missed_window_out() -> None:
    """Half an hour after its window ended, a parcel is like a late one."""
    missed = expected("missed", Eta(TODAY, TODAY, time(13), time(14)))
    later = expected("later", Eta(day(18), day(18)))

    found = next_delivery([missed, later], TODAY, nov(17, 14, 29))
    assert found is not None
    assert found.parcel.id == "missed"
    found = next_delivery([missed, later], TODAY, nov(17, 14, 30))
    assert found is not None
    assert (found.parcel.id, found.text) == ("later", "Later, tomorrow")


def test_next_delivery_leaves_a_parcel_delayed_without_a_day_out() -> None:
    """A delay without a new day puts off the day it was expected: like late.

    One that gives a new day counts on that day.
    """

    def delayed(eta: Eta | None) -> Parcel:
        parcel = expected("delayed", Eta(TODAY, TODAY, time(13), time(14)))
        parcel.events.append(
            ParcelEvent(
                time=nov(17, 9),
                source=Source.PARSER,
                origin="o1",
                status=S.IN_TRANSIT,
                kind=MailKind.DELAYED,
                eta=eta,
            )
        )
        return parcel

    later = expected("later", Eta(day(18), day(18)))
    found = next_delivery([delayed(None), later], TODAY, nov(17, 10))
    assert found is not None
    assert found.parcel.id == "later"
    assert next_delivery([delayed(None)], TODAY) is None
    found = next_delivery([delayed(Eta(day(19), day(19))), later], TODAY)
    assert found is not None
    assert found.parcel.id == "later"
    found = next_delivery([delayed(Eta(TODAY, TODAY))], TODAY)
    assert found is not None
    assert found.parcel.id == "delayed"


def test_next_delivery_leaves_private_parcels_out() -> None:
    """A private parcel is never named: the next delivery is another one, or none."""
    secret = expected("secret", Eta(TODAY, TODAY))
    secret.private = True
    public = expected("public", Eta(day(18), day(18)))

    found = next_delivery([secret, public], TODAY)
    assert found is not None
    assert (found.parcel.id, found.count) == ("public", 1)
    assert next_delivery([secret], TODAY) is None


def waiting(parcel_id: str, collect_by: date, **origin: Any) -> Parcel:
    """Return a parcel waiting at a pickup point until a day."""
    return build(
        step(S.IN_TRANSIT, nov(15)),
        ParcelEvent(
            time=nov(16, 10),
            source=Source.PARSER,
            origin="o1",
            status=S.READY_FOR_PICKUP,
            collect_by=collect_by,
        ),
        parcel_id=parcel_id,
        **{"merchant": parcel_id.title(), "carrier": "ctt", **origin},
    )


def test_pickup_deadline_is_the_soonest_day_to_collect() -> None:
    """The first day to collect from today on; private parcels left out."""
    soon = waiting("soon", day(18), pickup_point="Papelaria Exemplo, Rua Um 1")
    later = waiting("later", day(24))
    past = waiting("past", day(16))
    secret = waiting("secret", TODAY)
    secret.private = True

    found = pickup_deadline([later, past, secret, soon], TODAY)

    assert found is not None
    assert (found.parcel.id, found.day, found.count) == ("soon", day(18), 2)
    assert found.text == "Soon at Papelaria Exemplo, until tomorrow"
    assert pickup_deadline([past, secret], TODAY) is None


def customer_return(
    entry_id: str,
    pickup: date,
    *,
    private: bool = False,
    received: bool = False,
    picked_up: datetime | None = None,
    order_numbers: tuple[str, ...] = (),
) -> ReturnEntry:
    """Return a customer return whose e-mail gives its pickup day."""
    origin = ReturnOrigin(
        message=f"m-{entry_id}",
        time=nov(15),
        merchant="Zalando",
        carrier="ctt",
        tracking_number="RR123456785PT",
        pickup=pickup,
        pickup_rule=PickupRule.EMAIL,
        received=received,
        order_numbers=order_numbers,
    )
    return ReturnEntry(
        id=entry_id,
        created=nov(15),
        updated=nov(15),
        origins={origin.message: origin},
        private=private,
        picked_up=picked_up,
    )


def test_returns_waiting_until_picked_up() -> None:
    """Returns whose pickup is to come, soonest first; done or archived ones aren't."""
    data = ParcelsData()
    for entry in (
        customer_return("ret_later", day(20)),
        customer_return("ret_today", TODAY),
        customer_return("ret_past", day(16)),
        customer_return("ret_marked", day(18), picked_up=nov(17)),
        customer_return("ret_received", day(18), received=True),
    ):
        data.returns[entry.id] = entry
    data.returns["ret_archived"] = customer_return("ret_archived", day(19))
    data.returns["ret_archived"].archived = nov(17)

    assert [entry.id for entry in returns_waiting(data, TODAY)] == [
        "ret_today",
        "ret_later",
    ]


def test_return_attributes_hide_private_returns() -> None:
    """A private return, or one of a private parcel's order, says only when."""
    public = customer_return("ret_1", TODAY)
    assert return_attributes(public, []) == {
        "id": "ret_1",
        "day": "2026-11-17",
        "pickup_day_known": True,
        "merchant": "Zalando",
        "carrier": "CTT",
        "tracking_number": "RR123456785PT",
    }
    secret = expected("secret", None)
    secret.private = True
    private = {
        "id": "ret_1",
        "day": "2026-11-17",
        "pickup_day_known": True,
        "private": True,
    }
    assert return_attributes(public, [secret]) == private
    assert (
        return_attributes(customer_return("ret_1", TODAY, private=True), []) == private
    )
