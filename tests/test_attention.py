"""Tests for the rules of parcels that need attention."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, date, datetime, time, timedelta

from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.attention import (
    REASON_DELAYED,
    REASON_LATE,
    REASON_STUCK,
    REASON_WINDOW,
    Concern,
    concerns,
    next_change,
    quiet_days,
)
from custom_components.parcels.const import MailKind, ParcelStatus
from custom_components.parcels.models import Origin, Parcel, ParcelEvent, Source
from custom_components.parcels.parsers.base import CustomsDue, Eta

S = ParcelStatus
CREATED = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)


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


def day(number: int) -> date:
    """Return a day of November 2026: the 9th and the 16th are Mondays."""
    return date(2026, 11, number)


def nov(number: int, hour: int = 9, minute: int = 0) -> datetime:
    """Return a time in November 2026, when Lisbon time is UTC."""
    return datetime(2026, 11, number, hour, minute, tzinfo=UTC)


def step(
    status: ParcelStatus | None,
    when: datetime,
    eta: Eta | None = None,
    *,
    kind: MailKind | None = None,
    origin: str = "shop",
    source: Source = Source.PARSER,
) -> ParcelEvent:
    """Return a piece of news."""
    return ParcelEvent(
        time=when, source=source, origin=origin, status=status, kind=kind, eta=eta
    )


def build(
    *events: ParcelEvent,
    carrier: str | None = "dpd",
    tracked: bool = True,
    archived: datetime | None = None,
) -> Parcel:
    """Return a parcel from a shop's e-mail and, when tracked, 17TRACK's package."""
    origins = {
        "shop": Origin(
            id="shop",
            source=Source.PARSER,
            time=CREATED,
            label="shop.example",
            merchant="Shop",
            carrier=carrier,
            tracking_number="TEST00000001",
        )
    }
    if tracked:
        origins["17t"] = Origin(
            id="17t",
            source=Source.SEVENTEENTRACK,
            time=CREATED,
            carrier=carrier,
            tracking_number="TEST00000001",
        )
    return Parcel(
        id="p1",
        created=CREATED,
        updated=CREATED,
        origins=origins,
        events=list(events),
        archived=archived,
    )


def reasons(parcel: Parcel, now: datetime, workdays: Workdays = WEEKDAYS) -> list[str]:
    """Return the reasons a parcel needs attention, most important first."""
    return [concern.reason for concern in concerns(parcel, now, workdays)]


def only(parcel: Parcel, now: datetime, workdays: Workdays = WEEKDAYS) -> Concern:
    """Return the one concern of a parcel."""
    [concern] = concerns(parcel, now, workdays)
    return concern


TODAY_WINDOW = Eta(day(17), day(17), time(14, 0), time(16, 0))


@pytest.mark.parametrize("status", [S.SHIPPED, S.IN_TRANSIT, S.OUT_FOR_DELIVERY])
def test_window_missed_half_an_hour_after_it_ended(status: ParcelStatus) -> None:
    """A parcel expected today from 14:00 to 16:00 missed its window at 16:30."""
    parcel = build(step(status, nov(17, 7), TODAY_WINDOW))

    assert concerns(parcel, nov(17, 16, 29), WEEKDAYS) == []
    concern = only(parcel, nov(17, 16, 30))
    assert concern == Concern(
        REASON_WINDOW,
        "window:2026-11-17:14:00:00-16:00:00",
        fresh=True,
        window_start=time(14, 0),
        window_end=time(16, 0),
    )


def test_window_by_a_time_is_missed_too() -> None:
    """ "By 12:00" is missed at 12:30."""
    parcel = build(
        step(S.IN_TRANSIT, nov(17, 7), Eta(day(17), day(17), None, time(12)))
    )

    assert concerns(parcel, nov(17, 12, 29), WEEKDAYS) == []
    assert only(parcel, nov(17, 12, 30)).key == "window:2026-11-17:-12:00:00"


@pytest.mark.parametrize(
    "eta",
    [
        Eta(day(17), day(18), time(14, 0), time(16, 0)),
        Eta(day(17), day(17), time(14, 0), None),
        Eta(day(17), day(17)),
    ],
    ids=["range", "from", "day"],
)
def test_no_window_to_miss(eta: Eta) -> None:
    """Only a window that ends on a one-day estimate can be missed."""
    parcel = build(step(S.IN_TRANSIT, nov(17, 7), eta))

    assert concerns(parcel, nov(17, 23), WEEKDAYS) == []


@pytest.mark.parametrize(
    "status", [S.DELIVERED, S.READY_FOR_PICKUP, S.ATTEMPTED, S.RETURNED]
)
def test_window_of_a_parcel_no_longer_coming(status: ParcelStatus) -> None:
    """Once delivered, at a pickup point or missed, its window isn't."""
    parcel = build(
        step(S.IN_TRANSIT, nov(17, 7), TODAY_WINDOW), step(status, nov(17, 15))
    )

    assert REASON_WINDOW not in reasons(parcel, nov(17, 17))


def test_next_change_is_the_next_missed_window() -> None:
    """The page and the alerts look again when a window is missed."""
    parcel = build(step(S.IN_TRANSIT, nov(17, 7), TODAY_WINDOW))

    assert next_change([parcel], nov(17, 9)) == nov(17, 16, 30)
    assert next_change([parcel], nov(17, 16, 30)) is None
    assert next_change([parcel], nov(16, 9)) is None


def test_late_after_the_last_expected_day() -> None:
    """A parcel expected by the 16th is late on the 17th, worth an alert for two days."""
    parcel = build(step(S.IN_TRANSIT, nov(14), Eta(day(15), day(16))))

    assert concerns(parcel, nov(16, 23, 59), WEEKDAYS) == []
    concern = only(parcel, nov(17, 0, 1))
    assert concern == Concern(
        REASON_LATE, "late:2026-11-16", fresh=True, expected=day(16)
    )
    assert only(parcel, nov(18)).fresh
    assert not only(parcel, nov(19)).fresh


def test_late_since_a_problem_is_shown_not_alerted() -> None:
    """A missed delivery without a new day is late the next day, without an alert."""
    parcel = build(step(S.ATTEMPTED, nov(16, 11)))

    assert parcel.state.eta is None
    assert concerns(parcel, nov(16, 20), WEEKDAYS) == []
    assert only(parcel, nov(17)) == Concern(
        REASON_LATE,
        "late-since:2026-11-16",
        fresh=False,
        alert=False,
        expected=day(16),
        since=True,
    )


@pytest.mark.parametrize("problem", [S.ATTEMPTED, S.EXCEPTION])
def test_late_after_a_problem_on_its_day_is_not_alerted(problem: ParcelStatus) -> None:
    """Out for delivery, then missed, keeps that day: late, without an alert.

    The missed delivery's own notification told it. A new day after the
    problem makes a new lateness, worth an alert.
    """
    missed = build(
        step(S.OUT_FOR_DELIVERY, nov(16, 7), Eta(day(16), day(16))),
        step(problem, nov(16, 11)),
    )

    assert missed.state.eta == Eta(day(16), day(16))
    concern = only(missed, nov(17, 9))
    assert (concern.reason, concern.key, concern.alert) == (
        REASON_LATE,
        "late:2026-11-16",
        False,
    )
    again = build(
        step(S.OUT_FOR_DELIVERY, nov(16, 7), Eta(day(16), day(16))),
        step(problem, nov(16, 11), Eta(day(18), day(18))),
    )
    assert only(again, nov(19, 9)).alert


def test_a_customs_hold_is_never_late() -> None:
    """Held at customs since yesterday, or past its expected day: it says
    what it asks, not that it's late. A problem other than customs is.
    """
    held = ParcelEvent(
        time=nov(16, 11),
        source=Source.PARSER,
        origin="shop",
        status=S.EXCEPTION,
        kind=MailKind.CUSTOMS,
        customs=CustomsDue(payment=True, amount="6.75", currency="EUR"),
    )
    since_yesterday = build(held)
    assert since_yesterday.state.customs is not None
    assert concerns(since_yesterday, nov(17, 9), WEEKDAYS) == []
    past_its_day = build(step(S.IN_TRANSIT, nov(13), Eta(day(16), day(16))), held)
    assert concerns(past_its_day, nov(18, 9), WEEKDAYS) == []
    problem = build(step(S.EXCEPTION, nov(16, 11)))
    assert only(problem, nov(17, 9)).reason == REASON_LATE


def test_archived_or_waiting_parcels_need_nothing() -> None:
    """An archived parcel, and one at a pickup point, are never late: also
    after a missed delivery, taken to a point without a next attempt.
    """
    late = Eta(day(10), day(10))
    archived = build(step(S.IN_TRANSIT, nov(9), late), archived=nov(16))
    waiting = build(step(S.IN_TRANSIT, nov(9), late), step(S.READY_FOR_PICKUP, nov(10)))
    missed = build(step(S.IN_TRANSIT, nov(9), late), step(S.ATTEMPTED, nov(10)))
    missed.origins["shop"].pickup_point = "Loja CTT Avenidas Novas"

    assert concerns(archived, nov(17), WEEKDAYS) == []
    assert concerns(waiting, nov(17), WEEKDAYS) == []
    assert concerns(missed, nov(17), WEEKDAYS) == []


def test_stuck_after_four_working_days_without_news() -> None:
    """News on Monday 9th: stuck once Tuesday to Friday passed without news."""
    parcel = build(step(S.IN_TRANSIT, nov(9, 18)))

    assert concerns(parcel, nov(13, 23), WEEKDAYS) == []
    concern = only(parcel, nov(14, 8))
    assert concern == Concern(
        REASON_STUCK,
        f"stuck:{nov(9, 18).isoformat()}",
        fresh=True,
        days=4,
        last_news=nov(9, 18),
    )
    assert only(parcel, nov(16)) == concern
    assert only(parcel, nov(17)).fresh
    assert not only(parcel, nov(18)).fresh


def test_stuck_counts_working_days() -> None:
    """A public holiday isn't a day without news."""
    parcel = build(step(S.IN_TRANSIT, nov(9, 18)))

    assert concerns(parcel, nov(14), Workdays(day(11))) == []
    assert only(parcel, nov(17), Workdays(day(11))).days == 4


@pytest.mark.parametrize(
    ("carrier", "stuck_on"), [("paack", 13), ("cainiao", 19), (None, 14)]
)
def test_stuck_days_by_carrier(carrier: str | None, stuck_on: int) -> None:
    """Last mile carriers are stuck sooner, cross-border consolidators later."""
    parcel = build(step(S.IN_TRANSIT, nov(9, 18)), carrier=carrier)

    assert REASON_STUCK not in reasons(parcel, nov(stuck_on - 1, 23))
    assert reasons(parcel, nov(stuck_on, 8)) == [REASON_STUCK]


def test_news_ends_being_stuck() -> None:
    """A scan on Friday starts the count again."""
    parcel = build(
        step(S.SHIPPED, nov(9, 18)),
        step(S.IN_TRANSIT, nov(13, 7), source=Source.SEVENTEENTRACK, origin="17t"),
    )

    assert concerns(parcel, nov(16), WEEKDAYS) == []


@pytest.mark.parametrize(
    ("tracked", "eta", "status"),
    [
        (False, None, S.IN_TRANSIT),
        (True, Eta(day(20), day(20)), S.IN_TRANSIT),
        (True, None, S.ORDERED),
        (True, None, S.EXCEPTION),
    ],
    ids=["untracked", "expected", "ordered", "problem"],
)
def test_not_stuck(tracked: bool, eta: Eta | None, status: ParcelStatus) -> None:
    """Untracked, expected later, not shipped, or with a problem: not stuck."""
    parcel = build(step(status, nov(9, 18), eta), tracked=tracked)

    assert REASON_STUCK not in reasons(parcel, nov(16))


def test_carrier_mail_follows_a_parcel() -> None:
    """A carrier's own e-mails report its scans, as 17TRACK does."""
    parcel = build(step(S.IN_TRANSIT, nov(9, 18)), tracked=False)
    parcel.origins["ctt"] = Origin(
        id="ctt", source=Source.PARSER, time=CREATED, label="ctt.pt"
    )

    assert reasons(parcel, nov(16)) == [REASON_STUCK]


def test_the_users_edits_are_not_news() -> None:
    """Editing a parcel doesn't make it move."""
    parcel = build(
        step(S.IN_TRANSIT, nov(9, 18)),
        step(None, nov(13), source=Source.MANUAL, origin="manual"),
    )

    assert reasons(parcel, nov(16)) == [REASON_STUCK]


def test_delay_notice_until_the_next_news() -> None:
    """A delay notice needs attention until newer news, worth an alert for a day."""
    delay = step(S.IN_TRANSIT, nov(16, 10), kind=MailKind.DELAYED)
    parcel = build(step(S.IN_TRANSIT, nov(15)), delay)

    concern = only(parcel, nov(16, 12))
    assert concern == Concern(
        REASON_DELAYED, f"delayed:{nov(16, 10).isoformat()}", fresh=True, at=nov(16, 10)
    )
    assert not only(parcel, nov(17, 10, 1)).fresh
    parcel.events.append(step(S.IN_TRANSIT, nov(17, 8), origin="17t"))
    parcel.touch(nov(17, 8))
    assert concerns(parcel, nov(17, 9), WEEKDAYS) == []


def test_most_important_first() -> None:
    """A delayed parcel whose window passed: the window comes first."""
    parcel = build(step(S.IN_TRANSIT, nov(17, 7), TODAY_WINDOW, kind=MailKind.DELAYED))

    assert reasons(parcel, nov(17, 17)) == [REASON_WINDOW, REASON_DELAYED]


def test_quiet_days_are_strictly_between() -> None:
    """News yesterday, or today, leaves no quiet day."""
    assert quiet_days(day(16), day(17), WEEKDAYS) == 0
    assert quiet_days(day(17), day(17), WEEKDAYS) == 0
    assert quiet_days(day(13), day(17), WEEKDAYS) == 1
    # Only the last 60 days are counted.
    assert quiet_days(day(1) - timedelta(days=365), day(17), WEEKDAYS) == quiet_days(
        day(17) - timedelta(days=61), day(17), WEEKDAYS
    )
