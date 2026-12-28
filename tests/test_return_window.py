"""Tests for how long a delivered parcel can still be returned."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.parcels.const import MailKind, ParcelStatus
from custom_components.parcels.dedup import RETURN_REPAIR_KEY, repair_store
from custom_components.parcels.models import (
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    Source,
)
from custom_components.parcels.return_window import (
    REMINDERS_KEY,
    ReturnWindow,
    forget_reminders,
    has_return_reminder,
    open_return_window,
    reminder_since,
    return_window,
    set_return_reminder,
)
from custom_components.parcels.summary import return_deadline

S = ParcelStatus
NOW = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
DAY = date(2026, 12, 10)
OCTOBER = datetime(2026, 10, 10, 11, 0, tzinfo=UTC)


def delivered(
    merchant: str | None = "Zalando",
    carrier: str | None = "dpd",
    *,
    parcel_id: str = "p1",
    at: datetime = NOW,
    return_by: date | None = None,
    return_days: int | None = None,
    status: ParcelStatus = S.DELIVERED,
    inferred: bool = False,
    private: bool = False,
    ordered: datetime | None = None,
) -> Parcel:
    """Return a parcel from one e-mail, delivered at ``at``, maybe ordered before."""
    parcel = Parcel(id=parcel_id, created=at, updated=at, private=private)
    origin_id = f"{parcel_id}-o1"
    parcel.origins[origin_id] = Origin(
        id=origin_id,
        source=Source.PARSER,
        time=at - timedelta(days=2),
        merchant=merchant,
        carrier=carrier,
        tracking_number=f"TEST{parcel_id}" if carrier else None,
        return_by=return_by,
        return_days=return_days,
    )
    if ordered is not None:
        parcel.events.append(
            ParcelEvent(
                time=ordered, source=Source.PARSER, origin=origin_id, status=S.ORDERED
            )
        )
    parcel.events.append(
        ParcelEvent(
            time=at,
            source=Source.PARSER,
            origin=None if inferred else origin_id,
            status=status,
            kind=MailKind.DELIVERED if status is S.DELIVERED else None,
            inferred=inferred,
        )
    )
    return parcel


def entered(parcel: Parcel, at: datetime) -> Parcel:
    """Return a parcel with an entry the user made at ``at``."""
    parcel.origins["manual"] = Origin(id="manual", source=Source.MANUAL, time=at)
    return parcel


@pytest.mark.parametrize(
    ("parcel", "window"),
    [
        (delivered(), ReturnWindow(date(2026, 12, 24), True, False, DAY)),
        (
            delivered("Amazon.es", at=OCTOBER),
            ReturnWindow(date(2026, 11, 9), True, False, OCTOBER.date()),
        ),
        (
            delivered("Amazon.es", ordered=datetime(2026, 12, 1, 9, 0, tzinfo=UTC)),
            ReturnWindow(date(2027, 1, 31), True, False, DAY),
        ),
        (
            delivered("Amazon.es"),
            ReturnWindow(date(2027, 1, 9), True, False, DAY),
        ),
        (
            delivered("Amazon", at=datetime(2026, 11, 4, 11, 0, tzinfo=UTC)),
            ReturnWindow(date(2026, 12, 4), True, False, date(2026, 11, 4)),
        ),
        (
            delivered("Amazon.es", ordered=datetime(2026, 10, 31, 22, 0, tzinfo=UTC)),
            ReturnWindow(date(2027, 1, 9), True, False, DAY),
        ),
        (
            delivered(
                "Amazon",
                at=datetime(2027, 1, 12, 11, 0, tzinfo=UTC),
                ordered=datetime(2026, 12, 25, 9, 0, tzinfo=UTC),
            ),
            ReturnWindow(date(2027, 2, 11), True, False, date(2027, 1, 12)),
        ),
        (
            delivered(
                "Amazon",
                at=datetime(2026, 12, 29, 11, 0, tzinfo=UTC),
                ordered=datetime(2026, 12, 26, 9, 0, tzinfo=UTC),
            ),
            ReturnWindow(date(2027, 1, 28), True, False, date(2026, 12, 29)),
        ),
        (
            delivered("Leroy Merlin", ordered=datetime(2026, 12, 1, 9, 0, tzinfo=UTC)),
            ReturnWindow(date(2027, 3, 11), True, False, DAY),
        ),
        (
            delivered("Leroy Merlin"),
            ReturnWindow(date(2027, 3, 18), True, False, DAY),
        ),
        (
            entered(delivered("Leroy Merlin"), datetime(2026, 11, 1, 9, 0, tzinfo=UTC)),
            ReturnWindow(date(2027, 3, 18), True, False, DAY),
        ),
        (
            delivered("Leroy Merlin", ordered=datetime(2026, 6, 1, 9, 0, tzinfo=UTC)),
            ReturnWindow(date(2026, 12, 24), True, False, DAY),
        ),
        (
            delivered("Vinted"),
            ReturnWindow(date(2026, 12, 12), True, True, DAY, "Vinted"),
        ),
        (
            delivered(None, "vinted_go"),
            ReturnWindow(date(2026, 12, 12), True, True, DAY, "Vinted"),
        ),
        (
            delivered(return_by=date(2027, 1, 15)),
            ReturnWindow(date(2027, 1, 15), False, False, DAY),
        ),
        (
            delivered("Amazon", return_days=100),
            ReturnWindow(date(2027, 3, 20), False, False, DAY),
        ),
        (delivered(None), None),
        (delivered(status=S.IN_TRANSIT), None),
        (delivered(inferred=True), None),
    ],
    ids=[
        "typical",
        "amazon",
        "amazon-christmas",
        "amazon-christmas-needs-the-order",
        "amazon-first-seen-in-november",
        "amazon-ordered-before-november",
        "amazon-christmas-delivered-late",
        "amazon-ordered-after-christmas",
        "leroy-merlin",
        "leroy-merlin-no-order",
        "leroy-merlin-entered-by-hand",
        "leroy-merlin-eu-minimum",
        "vinted",
        "vinted-go",
        "e-mail-day",
        "e-mail-days",
        "no-shop",
        "on-its-way",
        "inferred",
    ],
)
def test_return_window(parcel: Parcel, window: ReturnWindow | None) -> None:
    """The shop's e-mail decides; else a typical window for the shop.

    Leroy Merlin's counts from the purchase: the order's day, else the
    earliest e-mail's, not the user's entries. Amazon's Christmas returns
    run until 31 January for what was ordered from 1 November to 25
    December, and only with the order's day: a parcel first seen on 2
    November may have been bought before. None ends before the EU's 14 days
    from the delivery.
    """
    assert return_window(parcel) == window


def test_a_window_shows_until_its_last_day() -> None:
    """Open on its last day, gone the day after."""
    parcel = delivered()
    assert open_return_window(parcel, date(2026, 12, 24)) is not None
    assert open_return_window(parcel, date(2026, 12, 25)) is None


def test_a_reminder_follows_the_parcels_e_mails() -> None:
    """Turned on for a parcel, it stays with its e-mails when they join another."""
    data = ParcelsData()
    first, second = delivered(), delivered("IKEA", parcel_id="p2")
    data.parcels = {first.id: first, second.id: second}
    set_return_reminder(data, first, True, NOW)
    assert has_return_reminder(data, first)
    assert not has_return_reminder(data, second)

    second.origins.update(first.origins)
    del data.parcels[first.id]
    assert reminder_since(data, second) == NOW
    set_return_reminder(data, second, True, NOW + timedelta(hours=1))
    assert reminder_since(data, second) == NOW

    forget_reminders(data, data.parcels.values())
    assert set(data.engine[REMINDERS_KEY]) == {"p1-o1", "p2-o1"}
    set_return_reminder(data, second, False, NOW)
    assert not has_return_reminder(data, second)
    assert REMINDERS_KEY not in data.engine


def test_forgotten_with_the_e_mails() -> None:
    """A reminder of an e-mail no parcel holds is forgotten."""
    data = ParcelsData()
    parcel = delivered()
    set_return_reminder(data, parcel, True, NOW)
    forget_reminders(data, [])
    assert REMINDERS_KEY not in data.engine


def test_a_parcel_not_for_this_home_has_no_return_window() -> None:
    """Archived as not for this home, it counts in no sensor and sends no reminder."""
    mine = delivered(parcel_id="p1")
    stranger = delivered("Other Shop", parcel_id="p2", at=NOW - timedelta(days=12))
    stranger.archived = NOW
    stranger.not_mine = True
    assert open_return_window(stranger, DAY) is None
    found = return_deadline([mine, stranger], DAY)
    assert found is not None
    assert found.parcel is mine
    assert found.count == 1


def test_return_deadline_is_the_soonest() -> None:
    """The window closing first counts; archived parcels too, private ones not."""
    soon = delivered(parcel_id="p1", at=NOW - timedelta(days=12))
    soon.archived = NOW - timedelta(days=1)
    later = delivered("Amazon", parcel_id="p2")
    hidden = delivered(
        "Secret", parcel_id="p3", at=NOW - timedelta(days=13), private=True
    )
    closed = delivered("Old", parcel_id="p4", at=NOW - timedelta(days=20))

    found = return_deadline([later, soon, hidden, closed], DAY)
    assert found is not None
    assert found.parcel is soon
    assert found.window.last_day == date(2026, 12, 12)
    assert found.count == 2
    assert found.text == "Zalando, returns until Sat 12 Dec (typical)"
    assert return_deadline([hidden, closed], DAY) is None

    vinted = delivered("Vinted", parcel_id="p5")
    found = return_deadline([vinted], DAY)
    assert found is not None
    assert found.text == "Vinted, report a problem by Sat 12 Dec"


def test_amazons_days_never_end_before_its_typical_window() -> None:
    """A number of days Amazon's e-mail names never ends the window before
    its typical one, Christmas returns included (#47)."""
    ordered = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
    legal = delivered("Amazon.es", return_days=14, ordered=ordered)
    assert return_window(legal) == ReturnWindow(date(2027, 1, 31), True, False, DAY)
    longer = delivered("Zalando", return_days=100)
    assert return_window(longer) == ReturnWindow(
        DAY + timedelta(days=100), False, False, DAY
    )


def test_packages_of_one_order_agree_on_christmas_returns() -> None:
    """A package whose own e-mails don't tell its order's day takes it from
    another package of the order, so both end on 31 January (#47)."""
    data = ParcelsData()
    order = "171-0000001-0000001"
    first = delivered(
        "Amazon.es", parcel_id="p1", ordered=datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
    )
    second = delivered("Amazon.es", parcel_id="p2")
    for parcel in (first, second):
        next(iter(parcel.origins.values())).order_numbers = (order,)
        parcel.touch(NOW)
        data.parcels[parcel.id] = parcel
    assert return_window(second) == ReturnWindow(date(2027, 1, 9), True, False, DAY)
    assert return_window(second, data) == ReturnWindow(
        date(2027, 1, 31), True, False, DAY
    )
    assert return_window(first, data) == return_window(second, data)


@pytest.mark.parametrize(
    ("label", "merchant", "last_day", "kept"),
    [
        ("amazon.es", "Amazon.es", date(2026, 12, 30), False),
        ("loja-exemplo.example", "Loja Exemplo", date(2026, 12, 22), False),
        ("loja-exemplo.example", "Loja Exemplo", date(2027, 1, 30), True),
    ],
    ids=["amazon", "fourteen-days-after-the-e-mail", "a-real-date"],
)
def test_the_repair_drops_a_last_day_a_number_of_days_gave(
    label: str, merchant: str, last_day: date, kept: bool
) -> None:
    """Repair 10 drops a last day to return read from a number of days and
    counted from the e-mail: Amazon's, and any other exactly 14 days after
    its e-mail (#47). A date the e-mail gave stays."""
    data = ParcelsData()
    parcel = delivered(merchant, return_by=last_day)
    origin = next(iter(parcel.origins.values()))
    origin.label, origin.message = label, "msg:1"
    data.parcels[parcel.id] = parcel

    repair_store(data, NOW, since=9)

    assert (origin.return_by == last_day) is kept
    assert data.engine[RETURN_REPAIR_KEY] == {"parcels": 0 if kept else 1}
