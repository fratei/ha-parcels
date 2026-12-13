"""Tests for pickup points: last days, IDs and map links."""

from __future__ import annotations

import dataclasses
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.parcels.const import ParcelStatus
from custom_components.parcels.models import Origin, Parcel, ParcelEvent, Source
from custom_components.parcels.pickups import (
    LastDay,
    bring_id,
    collect_soon,
    has_address,
    last_day,
    map_url,
    waiting,
)
from custom_components.parcels.views import Viewer, parcel_json

S = ParcelStatus
LISBON = ZoneInfo("Europe/Lisbon")
# Friday 4 December 2026: the next Tuesday, 8 December, is a holiday.
FRIDAY = datetime(2026, 12, 4, 10, 30, tzinfo=LISBON)
HOLIDAYS = frozenset({date(2026, 12, 8)})


class Workdays:
    """Monday to Friday, without the holidays above."""

    def is_working_day(self, day: date) -> bool:
        return day.weekday() < 5 and day not in HOLIDAYS


WORKDAYS = Workdays()


def parcel(
    carrier: str | None,
    point: str | None,
    status: ParcelStatus = S.READY_FOR_PICKUP,
    *,
    number: str | None = "TEST00000001",
    merchant: str | None = "Loja Exemplo",
    collect_by: date | None = None,
    next_attempt: date | None = None,
    when: datetime = FRIDAY,
) -> Parcel:
    """Return a parcel waiting at a point since ``when``, from one e-mail."""
    found = Parcel(id="p_000000000001", created=when, updated=when)
    found.origins["o1"] = Origin(
        id="o1",
        source=Source.PARSER,
        time=when,
        carrier=carrier,
        tracking_number=number if carrier else None,
        merchant=merchant,
        pickup_point=point,
    )
    found.events.append(
        ParcelEvent(
            time=when,
            source=Source.PARSER,
            origin="o1",
            status=status,
            collect_by=collect_by,
            next_attempt=next_attempt,
        )
    )
    return found


def typical(day: date) -> LastDay:
    return LastDay(day, typical=True)


@pytest.mark.parametrize(
    ("carrier", "point", "status", "expected"),
    [
        # Six working days from Friday: Monday, then Wednesday (Tuesday is a
        # holiday) to the next Tuesday.
        ("ctt", "Loja CTT Avenidas Novas", S.ATTEMPTED, typical(date(2026, 12, 15))),
        (
            "ctt_expresso",
            "Ponto CTT Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 14)),
        ),
        ("ctt", "Cacifo CTT Saldanha", S.READY_FOR_PICKUP, typical(date(2026, 12, 9))),
        (
            "inpost",
            "Cacifo InPost LIS01M",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 9)),
        ),
        (
            "dpd",
            "DPD Pickup Locker Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 7)),
        ),
        (
            "dpd",
            "Ponto Pickup Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 16)),
        ),
        (
            "gls",
            "GLS ParcelShop Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 11)),
        ),
        (
            "correos",
            "Oficina de Correos Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 19)),
        ),
        ("correos", "Citypaq Exemplo", S.READY_FOR_PICKUP, typical(date(2026, 12, 9))),
        # Lockers by their other names keep a parcel as lockers do.
        (
            "dpd",
            "DPD Pickup Station Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 7)),
        ),
        (
            "dpd",
            "Pakketautomaten Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 7)),
        ),
        (
            "dpd",
            "Consigne Pickup Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 7)),
        ),
        ("dpd", "Pakketkluis Exemplo", S.READY_FOR_PICKUP, typical(date(2026, 12, 7))),
        (
            "dpd",
            "Casiers Pickup Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 7)),
        ),
        (
            "correos",
            "Taquillas Correos Exemplo",
            S.READY_FOR_PICKUP,
            typical(date(2026, 12, 9)),
        ),
        # Without the point's name, the earlier of CTT's counter and locker.
        ("ctt", None, S.READY_FOR_PICKUP, typical(date(2026, 12, 9))),
        # Not documented: GLS Portugal's lockers, UPS, Vinted Go, SEUR's shops.
        ("gls", "Cacifo GLS Exemplo", S.READY_FOR_PICKUP, None),
        ("ups", "UPS Access Point Exemplo", S.READY_FOR_PICKUP, None),
        ("vinted_go", "Cacifo Vinted Go Exemplo", S.READY_FOR_PICKUP, None),
        ("seur", "Tienda SEUR Pickup Exemplo", S.READY_FOR_PICKUP, None),
        # Some times differ by the point, unnamed.
        ("dpd", None, S.READY_FOR_PICKUP, typical(date(2026, 12, 7))),
        ("gls", None, S.READY_FOR_PICKUP, None),
    ],
)
def test_typical_last_day(
    carrier: str, point: str | None, status: ParcelStatus, expected: LastDay | None
) -> None:
    """The shortest documented time for the point, from the day it was ready."""
    state = parcel(carrier, point, status).state
    assert last_day(state, WORKDAYS) == expected
    assert collect_soon(state, WORKDAYS) is (expected is None)


def test_news_without_a_day_counts_from_when_it_was_read() -> None:
    """A ready status that gave no day, as a Parcel app event can, counts
    from when Parcels first read it: CTT's 6 working days from Friday,
    with Tuesday 8 a holiday. Not "collect soon".
    """
    found = parcel("ctt", "Loja CTT Avenidas Novas")
    found.events[0] = dataclasses.replace(
        found.events[0],
        time=FRIDAY - timedelta(days=3),
        undated=True,
        dayless=True,
        by=FRIDAY,
    )
    state = found.state
    assert state.status_time is None
    assert last_day(state, WORKDAYS) == typical(date(2026, 12, 15))
    assert not collect_soon(state, WORKDAYS)


def test_undated_news_counts_from_when_it_was_read_not_older_news() -> None:
    """Undated news placed after older news, as a Parcel app event after a
    shipped e-mail three weeks before, counts from when Parcels read it,
    not from the older news: CTT's 6 working days from Friday, not a day
    already past.
    """
    found = parcel("ctt", "Loja CTT Avenidas Novas")
    found.events[0] = dataclasses.replace(
        found.events[0],
        time=FRIDAY - timedelta(days=21),
        undated=True,
        by=FRIDAY,
    )
    state = found.state
    assert state.status_undated
    assert not state.status_timeless
    assert last_day(state, WORKDAYS) == typical(date(2026, 12, 15))


def test_the_emails_day_wins() -> None:
    """A day the e-mail gives is the last day, not a typical one."""
    state = parcel("gls", "Cacifo GLS Exemplo", collect_by=date(2026, 12, 20)).state
    assert last_day(state, WORKDAYS) == LastDay(date(2026, 12, 20))
    assert not collect_soon(state, WORKDAYS)


@pytest.mark.parametrize(
    ("carrier", "point", "status", "expected"),
    [
        (
            "amazon",
            "Amazon Hub Locker - Exemplo",
            S.READY_FOR_PICKUP,
            date(2026, 12, 7),
        ),
        (
            "amazon",
            "Amazon Hub Counter Exemplo",
            S.READY_FOR_PICKUP,
            date(2026, 12, 11),
        ),
        ("ctt", "Cacifo CTT Saldanha", S.READY_FOR_PICKUP, date(2026, 12, 9)),
        ("ctt", "Loja CTT Avenidas Novas", S.READY_FOR_PICKUP, date(2026, 12, 11)),
        ("amazon", "Papelaria Exemplo", S.READY_FOR_PICKUP, date(2026, 12, 18)),
        ("amazon", None, S.READY_FOR_PICKUP, date(2026, 12, 7)),
        # Amazon's own points by their kind, as its e-mails name them.
        ("amazon", "Amazon Locker - Exemplo", S.READY_FOR_PICKUP, date(2026, 12, 7)),
        (
            "amazon",
            "Amazon Counter \u2013 Example Store",
            S.READY_FOR_PICKUP,
            date(2026, 12, 11),
        ),
        # Another carrier's point keeps it for the carrier's time, if shorter.
        ("correos", "Citypaq Mercado Exemplo", S.READY_FOR_PICKUP, date(2026, 12, 9)),
        ("inpost", "Cacifo InPost LIS01M", S.READY_FOR_PICKUP, date(2026, 12, 9)),
        ("gls", "GLS ParcelShop Exemplo", S.READY_FOR_PICKUP, date(2026, 12, 11)),
        # Only Amazon's e-mail, or Amazon as the carrier: the point's name
        # says whose it is, and a locker of a network not known keeps it as
        # an Amazon locker does, the earlier day.
        (None, "Citypaq Mercado Exemplo", S.READY_FOR_PICKUP, date(2026, 12, 9)),
        ("amazon", "Cacifo InPost LIS01M", S.READY_FOR_PICKUP, date(2026, 12, 9)),
        (None, "Locker SEUR Exemplo", S.READY_FOR_PICKUP, date(2026, 12, 9)),
        (None, "GLS ParcelShop Exemplo", S.READY_FOR_PICKUP, date(2026, 12, 11)),
        (None, "Pickup Station Exemplo", S.READY_FOR_PICKUP, date(2026, 12, 7)),
        # A missed delivery taken to a CTT shop follows CTT's own time.
        ("ctt", "Loja CTT Avenidas Novas", S.ATTEMPTED, date(2026, 12, 15)),
    ],
)
def test_amazons_own_times(
    carrier: str | None, point: str | None, status: ParcelStatus, expected: date
) -> None:
    """Amazon's times count for a point Amazon sent its order to."""
    state = parcel(carrier, point, status, merchant="Amazon.es").state
    assert last_day(state, WORKDAYS) == typical(expected)


def test_dhl_express_documents_no_time() -> None:
    """DHL eCommerce's ServicePoints keep a parcel 10 days; DHL Express's: unknown.

    DHL Paket's ("JJD…"), 7 days at a Postfiliale, with an ID, and 7 in a
    Packstation, the day it's placed there included.
    """
    ecommerce = parcel("dhl", "DHL ServicePoint Exemplo", number="CO402173968DE").state
    assert last_day(ecommerce, WORKDAYS) == typical(date(2026, 12, 14))
    assert bring_id(ecommerce)
    express = parcel("dhl", "DHL ServicePoint Exemplo", number="5830271941").state
    assert last_day(express, WORKDAYS) is None
    assert not bring_id(express)
    paket = "JJD000390007294718"
    branch = parcel("dhl", "Postfiliale 512 Exemplo", number=paket).state
    assert last_day(branch, WORKDAYS) == typical(date(2026, 12, 11))
    assert bring_id(branch)
    locker = parcel("dhl", "Packstation 101", number=paket).state
    assert last_day(locker, WORKDAYS) == typical(date(2026, 12, 10))
    assert not bring_id(locker)
    unnamed = parcel("dhl", None, number=paket).state
    assert last_day(unnamed, WORKDAYS) == typical(date(2026, 12, 10))
    assert not bring_id(unnamed)


def test_only_a_parcel_at_a_point_waits() -> None:
    """A missed delivery waits at a point it names, without a next attempt."""
    assert waiting(parcel("ctt", "Loja CTT Avenidas Novas", S.ATTEMPTED).state)
    assert not waiting(parcel("ctt", None, S.ATTEMPTED).state)
    retried = parcel(
        "ctt",
        "Loja CTT Avenidas Novas",
        S.ATTEMPTED,
        next_attempt=FRIDAY.date() + timedelta(days=3),
    ).state
    assert not waiting(retried)
    assert last_day(retried, WORKDAYS) is None
    assert not collect_soon(retried, WORKDAYS)
    assert (
        last_day(parcel("ctt", "Loja CTT Avenidas Novas", S.IN_TRANSIT).state, WORKDAYS)
        is None
    )


@pytest.mark.parametrize(
    ("carrier", "point", "expected"),
    [
        ("ctt", "Loja CTT Avenidas Novas", True),
        ("ctt", "Cacifo CTT Saldanha", False),
        ("gls", "GLS ParcelShop Exemplo", True),
        ("correos", "Oficina de Correos Exemplo", True),
        ("correos", "Citypaq Exemplo", False),
        ("inpost", "Ponto Pack Exemplo", False),
        ("ups", "UPS Access Point Exemplo", False),
        # A point whose name isn't known may be a locker.
        ("ctt", None, False),
        ("ctt_expresso", None, False),
        ("gls", None, False),
        ("dhl", None, False),
        ("correos", None, False),
    ],
)
def test_bring_id(carrier: str, point: str | None, expected: bool) -> None:
    """Counters of CTT, GLS, DHL eCommerce and Correos, named as such, ask
    for an ID."""
    assert bring_id(parcel(carrier, point).state) is expected


@pytest.mark.parametrize(
    ("point", "expected"),
    [
        (
            "Loja CTT Avenidas Novas, Rua Exemplo 1, 1050-001 Lisboa",
            "https://www.google.com/maps/search/?api=1&query="
            "Loja%20CTT%20Avenidas%20Novas%2C%20Rua%20Exemplo%201%2C%201050-001%20Lisboa",
        ),
        (
            "Locker InPost MAD05M, Calle Ejemplo 1, 28001 Madrid",
            "https://www.google.com/maps/search/?api=1&query="
            "Locker%20InPost%20MAD05M%2C%20Calle%20Ejemplo%201%2C%2028001%20Madrid",
        ),
        (
            "Papelaria Exemplo, Rua Exemplo 12",
            "https://www.google.com/maps/search/?api=1&query=Papelaria%20Exemplo%2C%20Rua%20Exemplo%2012",
        ),
        (
            "Punto DHL Exemplo, Via Roma 10, 00184 Roma",
            "https://www.google.com/maps/search/?api=1&query="
            "Punto%20DHL%20Exemplo%2C%20Via%20Roma%2010%2C%2000184%20Roma",
        ),
        (
            "DPD Pickup Shop Exemplo, SW1A 1AA London",
            "https://www.google.com/maps/search/?api=1&query="
            "DPD%20Pickup%20Shop%20Exemplo%2C%20SW1A%201AA%20London",
        ),
        # A name alone isn't an address, nor is a shop's or a locker's number.
        ("Cacifo InPost LIS01M", None),
        ("Loja CTT Avenidas Novas", None),
        ("Loja 12345", None),
        ("Pickup PT12345", None),
        ("Recolha via app 24h", None),
        ("Locker IS123AB", None),
        (None, None),
    ],
)
def test_map_link_only_with_an_address(point: str | None, expected: str | None) -> None:
    """A map search for the point's words, when they hold an address."""
    assert has_address(point) is (expected is not None)
    assert map_url(point) == expected


def test_page_shows_the_pickup_to_who_may_see_it() -> None:
    """The typical last day, the map and the ID; someone who may not see the
    parcel gets none of them.
    """
    point = "Loja CTT Avenidas Novas, Rua Exemplo 1, 1050-001 Lisboa"
    found = parcel("ctt", point, S.ATTEMPTED)
    shown = parcel_json(found, Viewer(is_admin=True), workdays=WORKDAYS)
    assert shown["waiting"] is True
    assert (shown["collect_by"], shown["collect_by_typical"]) == ("2026-12-15", True)
    assert shown["collect_soon"] is False
    assert shown["pickup_map_url"] == map_url(point)
    assert shown["bring_id"] is True
    # Without working days, only the e-mail's day: none here.
    assert parcel_json(found, Viewer(is_admin=True))["collect_by"] is None

    ups = parcel("ups", "UPS Access Point Exemplo")
    shown = parcel_json(ups, Viewer(is_admin=True), workdays=WORKDAYS)
    assert (shown["collect_by"], shown["collect_soon"]) == (None, True)

    found.private = True
    found.origins["o1"].owners = ("person.sam_example",)
    found.touch(FRIDAY)
    hidden = parcel_json(found, Viewer(is_admin=True), workdays=WORKDAYS)
    assert hidden["collect_by"] is hidden["pickup_map_url"] is None
    assert hidden["collect_by_typical"] is hidden["collect_soon"] is False
    assert hidden["bring_id"] is False
