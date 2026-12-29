"""Tests for what arrives when, as Assist, the LLM tool and the action tell it."""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import replace
from datetime import UTC, date, datetime, time
from typing import Any

from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.assist import spoken_answer
from custom_components.parcels.const import ParcelStatus
from custom_components.parcels.deliveries import (
    DAY_TODAY,
    DAY_TOMORROW,
    DAY_UPCOMING,
    KIND_ATTEMPT,
    KIND_DELIVERED,
    KIND_EXPECTED,
    KIND_OUT,
    KIND_PICKUP,
    KIND_WAY,
    OUT_NOW,
    answer,
    answer_json,
)
from custom_components.parcels.models import (
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    Source,
)
from custom_components.parcels.parsers.base import Eta
from custom_components.parcels.views import SYSTEM_VIEWER, Viewer

from .test_riding import box, order

S = ParcelStatus
# Tuesday 17 November 2026, when Lisbon time is UTC.
TODAY = date(2026, 11, 17)
TOMORROW = date(2026, 11, 18)
NOW = datetime(2026, 11, 17, 10, 0, tzinfo=UTC)
CREATED = datetime(2026, 11, 10, 9, 0, tzinfo=UTC)
ALEX = "person.alex"
SAM = "person.sam"


@pytest.fixture(autouse=True)
def lisbon() -> Generator[None]:
    """Use the Lisbon time zone for local dates."""
    previous = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(dt_util.get_time_zone("Europe/Lisbon"))
    yield
    dt_util.set_default_time_zone(previous)


def nov(number: int, hour: int = 9, minute: int = 0) -> datetime:
    """Return a time in November 2026."""
    return datetime(2026, 11, number, hour, minute, tzinfo=UTC)


def parcel(
    parcel_id: str,
    status: ParcelStatus = S.IN_TRANSIT,
    eta: Eta | None = None,
    *,
    when: datetime | None = None,
    merchant: str | None = "Zalando",
    carrier: str | None = "dpd",
    number: str | None = None,
    private: bool = False,
    owners: tuple[str, ...] = (),
    next_attempt: date | None = None,
    collect_by: date | None = None,
    available_from: date | None = None,
    inferred: bool = False,
    **origin: Any,
) -> Parcel:
    """Return a parcel from one e-mail, with its status since ``when``."""
    result = Parcel(id=parcel_id, created=CREATED, updated=CREATED, private=private)
    result.origins["o1"] = Origin(
        id="o1",
        source=Source.PARSER,
        time=CREATED,
        merchant=merchant,
        carrier=carrier,
        tracking_number=number or f"TEST{parcel_id.upper()}",
        owners=owners,
        **origin,
    )
    result.events.append(
        ParcelEvent(
            time=when or nov(16),
            source=Source.PARSER,
            origin=None if inferred else "o1",
            status=status,
            eta=eta,
            next_attempt=next_attempt,
            collect_by=collect_by,
            available_from=available_from,
            inferred=inferred,
        )
    )
    return result


def on(day: date, start: int | None = None, end: int | None = None) -> Eta:
    """Return a one-day estimate, with a window from ``start`` to ``end``."""
    return Eta(
        day,
        day,
        time(start) if start is not None else None,
        time(end) if end is not None else None,
    )


def kinds(found: Any) -> list[tuple[str, str]]:
    """Return the named parcels by ID and kind."""
    return [(line.parcel.id, line.kind) for line in found.lines]


def test_today_names_out_expected_attempts_deliveries_and_pickups() -> None:
    """Today: out for delivery, expected (a range on its last day), a next
    attempt, a delivery and a parcel waiting for pickup, in that order.

    Tomorrow's parcels, an inferred delivery, yesterday's delivery, an
    archived parcel and one without a day aren't today's.
    """
    parcels = [
        parcel("ready", S.READY_FOR_PICKUP, when=nov(15)),
        parcel("done", S.DELIVERED, when=nov(17, 8)),
        parcel("range", eta=Eta(date(2026, 11, 16), TODAY)),
        parcel("out", S.OUT_FOR_DELIVERY, on(TODAY, 13, 14), when=nov(17, 7)),
        parcel("retry", S.ATTEMPTED, when=nov(16, 12), next_attempt=TODAY),
        parcel("later", eta=on(TOMORROW)),
        parcel("guess", S.DELIVERED, when=nov(17, 8), inferred=True),
        parcel("old", S.DELIVERED, when=nov(16, 8)),
        parcel("undated"),
    ]
    archived = parcel("archived", eta=on(TODAY))
    archived.archived = nov(17, 1)
    found = answer([*parcels, archived], SYSTEM_VIEWER, DAY_TODAY, NOW)
    assert kinds(found) == [
        ("out", KIND_OUT),
        ("range", KIND_EXPECTED),
        ("retry", KIND_ATTEMPT),
        ("done", KIND_DELIVERED),
        ("ready", KIND_PICKUP),
    ]
    out = found.lines[0]
    assert (out.day, out.window_start, out.window_end) == (TODAY, time(13), time(14))
    assert found.lines[1].window_start is None


def test_tomorrow_counts_real_days_and_next_attempts_only() -> None:
    """Tomorrow: a one-day estimate, a range ending tomorrow and a next
    attempt; not a parcel out for delivery today, nor one waiting.
    """
    parcels = [
        parcel("one", eta=on(TOMORROW, 9, 12)),
        parcel("range", eta=Eta(TODAY, TOMORROW)),
        parcel("retry", S.ATTEMPTED, when=nov(17, 9), next_attempt=TOMORROW),
        parcel("out", S.OUT_FOR_DELIVERY, on(TOMORROW), when=nov(17, 7)),
        parcel("ready", S.READY_FOR_PICKUP),
    ]
    found = answer(parcels, SYSTEM_VIEWER, DAY_TOMORROW, NOW)
    assert kinds(found) == [
        ("one", KIND_EXPECTED),
        ("range", KIND_EXPECTED),
        ("retry", KIND_ATTEMPT),
    ]
    assert (found.lines[0].window_start, found.lines[0].window_end) == (
        time(9),
        time(12),
    )


def test_a_later_day_beats_a_missed_attempt() -> None:
    """After a missed delivery, a day a source gave since wins."""
    missed = parcel("retry", S.ATTEMPTED, when=nov(16, 12), next_attempt=TODAY)
    missed.events.append(
        ParcelEvent(
            time=nov(16, 13), source=Source.PARSER, origin="o1", eta=on(TOMORROW)
        )
    )
    assert kinds(answer([missed], SYSTEM_VIEWER, DAY_TODAY, NOW)) == []
    assert kinds(answer([missed], SYSTEM_VIEWER, DAY_TOMORROW, NOW)) == [
        ("retry", KIND_EXPECTED)
    ]


def test_out_now_and_a_missed_window() -> None:
    """Out for delivery now: since today only. A window missed today isn't
    told any more.
    """
    parcels = [
        parcel("out", S.OUT_FOR_DELIVERY, on(TODAY, 8, 9), when=nov(17, 7)),
        parcel("stale", S.OUT_FOR_DELIVERY, on(date(2026, 11, 16)), when=nov(16, 7)),
        parcel("expected", eta=on(TODAY)),
    ]
    found = answer(parcels, SYSTEM_VIEWER, OUT_NOW, NOW)
    assert kinds(found) == [("out", KIND_OUT)]
    # 09:00 ended an hour ago: missed.
    assert (found.lines[0].window_start, found.lines[0].window_end) == (None, None)
    early = answer(parcels, SYSTEM_VIEWER, OUT_NOW, nov(17, 8, 30))
    assert early.lines[0].window_end == time(9)


def test_private_parcels_are_counted_for_who_may_see_them() -> None:
    """A private parcel is counted, never named, for its owners; others
    don't hear of it. One without owners counts for administrators.
    """
    parcels = [
        parcel("alex", eta=on(TODAY), private=True, owners=(ALEX,)),
        parcel("nobody", eta=on(TODAY), private=True),
        parcel("shared", eta=on(TODAY), merchant="IKEA"),
    ]
    alex = Viewer(is_admin=False, persons=frozenset({ALEX}))
    sam = Viewer(is_admin=False, persons=frozenset({SAM}))
    admin = Viewer(is_admin=True, persons=frozenset({SAM}))
    for viewer, private in ((alex, 1), (sam, 0), (admin, 1), (SYSTEM_VIEWER, 1)):
        found = answer(parcels, viewer, DAY_TODAY, NOW)
        assert kinds(found) == [("shared", KIND_EXPECTED)]
        assert found.private_of(KIND_EXPECTED) == private


def test_packages_of_one_shipment_are_named_once() -> None:
    """Two packages of one DPD shipment are one line, with two packages."""
    parcels = [
        parcel("p1", eta=on(TODAY), number="09981234567890"),
        parcel("p2", eta=on(TODAY), number="09981234567906"),
        parcel("other", eta=on(TODAY), merchant="Fnac", carrier="ctt"),
    ]
    found = answer(parcels, SYSTEM_VIEWER, DAY_TODAY, NOW)
    assert [(line.parcel.id, line.packages) for line in found.lines] == [
        ("other", 1),
        ("p1", 2),
    ]
    # The action lists every package's number.
    assert [
        item["tracking_numbers"] for item in answer_json(found, items=False)["parcels"]
    ] == [["TESTOTHER"], ["09981234567890", "09981234567906"]]


def test_a_parcel_without_a_shop_or_carrier_is_named_without_its_number() -> None:
    """What may leave Home Assistant calls it "Parcel"; the action, which
    keeps its numbers, names it by its number.
    """
    found = answer(
        [parcel("x", eta=on(TODAY), merchant=None, carrier="other", number="XNUM1234")],
        SYSTEM_VIEWER,
        DAY_TODAY,
        NOW,
    )
    assert answer_json(found, items=False, numbers=False)["parcels"][0]["name"] == (
        "Parcel"
    )
    assert "XNUM1234" not in str(answer_json(found, items=True, numbers=False))
    assert answer_json(found, items=False)["parcels"][0]["name"] == "XNUM1234"


def test_upcoming_lists_every_parcel_still_to_come() -> None:
    """Upcoming: what's on its way or waiting, with its day when it has one;
    delivered, returned and cancelled parcels aren't.
    """
    parcels = [
        parcel("way", S.SHIPPED),
        parcel("monday", eta=Eta(TOMORROW, date(2026, 11, 23))),
        parcel("tomorrow", eta=on(TOMORROW, 10, 12)),
        parcel("ready", S.READY_FOR_PICKUP),
        parcel("retry", S.ATTEMPTED, when=nov(17, 9), next_attempt=date(2026, 11, 20)),
        parcel("done", S.DELIVERED, when=nov(17, 8)),
        parcel("back", S.RETURNED),
        parcel("off", S.CANCELLED),
    ]
    found = answer(parcels, SYSTEM_VIEWER, DAY_UPCOMING, NOW)
    assert [(line.parcel.id, line.kind, line.day) for line in found.lines] == [
        ("tomorrow", KIND_EXPECTED, TOMORROW),
        ("monday", KIND_EXPECTED, date(2026, 11, 23)),
        ("retry", KIND_ATTEMPT, date(2026, 11, 20)),
        ("way", KIND_WAY, None),
        ("ready", KIND_PICKUP, None),
    ]


def test_answer_as_data() -> None:
    """As data: dates, windows, the pickup point and the last day to collect;
    item names only with the option, and never a PIN, also when a pickup
    point's stored name holds one.
    """
    parcels = [
        parcel(
            "out",
            S.OUT_FOR_DELIVERY,
            on(TODAY, 13, 14),
            when=nov(17, 7),
            items=("Wool hat",),
            pickup_code="4826",
        ),
        parcel(
            "ready",
            S.READY_FOR_PICKUP,
            merchant=None,
            carrier="ctt",
            pickup_point="Cacifo Saldanha (código 1234), Avenida Exemplo 1",
            pickup_code="1234",
            collect_by=date(2026, 11, 20),
        ),
        parcel("hidden", eta=on(TODAY), private=True),
    ]
    found = answer(parcels, SYSTEM_VIEWER, DAY_TODAY, NOW)
    data = answer_json(found, items=False)
    assert data == {
        "day": "today",
        "date": "2026-11-17",
        "today": "2026-11-17",
        "parcels": [
            {
                "id": "out",
                "name": "Zalando",
                "shop": "Zalando",
                "carrier": "DPD",
                "tracking_numbers": ["TESTOUT"],
                "status": "out_for_delivery",
                "kind": "out_for_delivery",
                "expected_day": "2026-11-17",
                "expected_from": None,
                "window_start": "13:00",
                "window_end": "14:00",
                "packages": 1,
                "may_hold_orders": 0,
                "may_hold_out_for_delivery": 0,
                "may_hold_not_confirmed": 0,
            },
            {
                "id": "ready",
                "name": "CTT",
                "shop": None,
                "carrier": "CTT",
                "tracking_numbers": ["TESTREADY"],
                "status": "ready_for_pickup",
                "kind": "ready_for_pickup",
                "expected_day": None,
                "expected_from": None,
                "window_start": None,
                "window_end": None,
                "packages": 1,
                "may_hold_orders": 0,
                "may_hold_out_for_delivery": 0,
                "may_hold_not_confirmed": 0,
                "pickup_point": "Cacifo Saldanha, Avenida Exemplo 1",
                "collect_by": "2026-11-20",
                "collect_by_typical": False,
                "available_from": None,
            },
        ],
        "private_parcels": 1,
        "private_by_kind": {"expected": 1},
        "private_pickups_later": 0,
    }
    with_items = answer_json(found, items=True)
    assert with_items["parcels"][0]["items"] == ["Wool hat"]
    assert with_items["parcels"][0]["may_hold"] == []
    assert "4826" not in str(with_items)
    assert "1234" not in str(with_items)
    without_numbers = answer_json(found, items=True, numbers=False)
    assert [sorted(item) for item in without_numbers["parcels"]] == [
        sorted(set(item) - {"tracking_numbers"}) for item in with_items["parcels"]
    ]
    tomorrow = answer_json(
        answer(parcels, SYSTEM_VIEWER, DAY_TOMORROW, NOW), items=False
    )
    assert (tomorrow["date"], tomorrow["parcels"]) == ("2026-11-18", [])


def test_orders_riding_along_are_told_with_their_package() -> None:
    """An order the day's package may hold is no line of its own: the
    package's line says how many orders it may hold, and with item names
    the public ones' names. A private one counts for its owners only, and is
    never named (#46).
    """
    data = ParcelsData()
    box(data, "box")
    order(data, "cable", items=("USB-C cable",), name="Cabo USB-C 2 m")
    order(data, "case", items=("Capa",))
    order(data, "gift", items=("Wool hat",), private=True)
    parcels = list(data.parcels.values())
    alex = Viewer(is_admin=False, persons=frozenset({ALEX}))
    sam = Viewer(is_admin=False, persons=frozenset({SAM}))

    found = answer(parcels, alex, DAY_TODAY, NOW, data=data)
    assert kinds(found) == [("box", KIND_OUT)]
    assert found.private_of(KIND_EXPECTED) == 0
    [line] = answer_json(found, items=True)["parcels"]
    assert (line["may_hold_orders"], line["may_hold"]) == (
        3,
        ["Cabo USB-C 2 m", "Capa"],
    )
    assert "may_hold" not in answer_json(found, items=False)["parcels"][0]
    assert "Wool hat" not in str(answer_json(found, items=True))

    # Sam doesn't hear of Alex's order, in the package's line or as a count.
    found = answer(parcels, sam, DAY_TODAY, NOW, data=data)
    assert kinds(found) == [("box", KIND_OUT)]
    assert found.private_of(KIND_EXPECTED) == 0
    assert answer_json(found, items=False)["parcels"][0]["may_hold_orders"] == 2

    # Without the store, as in 0.7.2: each order is a line.
    assert len(answer(parcels, alex, DAY_TODAY, NOW).lines) == 3


def test_an_order_rides_along_only_with_a_package_that_answers_too() -> None:
    """Out for delivery now: Amazon says the order is, its package isn't yet.
    The order is told: no line holds it (#46). Asked about today, the
    package is told as out for delivery, which its order is (#46 review).
    """
    data = ParcelsData()
    box(data, "box", S.IN_TRANSIT, when=nov(16))
    order(data, "cable", S.OUT_FOR_DELIVERY, when=nov(17, 8))
    parcels = list(data.parcels.values())

    found = answer(parcels, SYSTEM_VIEWER, OUT_NOW, NOW, data=data)

    assert kinds(found) == [("cable", KIND_OUT)]
    # Today the package holds it, and in doubt it's coming now.
    today = answer(parcels, SYSTEM_VIEWER, DAY_TODAY, NOW, data=data)
    assert kinds(today) == [("box", KIND_OUT)]
    [line] = answer_json(today, items=False)["parcels"]
    assert (line["status"], line["may_hold_out_for_delivery"]) == ("in_transit", 1)

    # One order doesn't make two packages out for delivery (#46 review 3).
    other = box(data, "other", S.IN_TRANSIT, when=nov(16))
    # Not of the same shipment, which would be one line.
    mail = other.origins["other-mail"]
    other.origins[mail.id] = replace(mail, tracking_number="3239990000000001")
    other.touch(nov(16))
    parcels = list(data.parcels.values())
    today = answer(parcels, SYSTEM_VIEWER, DAY_TODAY, NOW, data=data)
    assert sorted(kinds(today)) == [("box", KIND_EXPECTED), ("other", KIND_EXPECTED)]
    assert all(
        line["may_hold_out_for_delivery"] == 1
        for line in answer_json(today, items=False)["parcels"]
    )


def test_an_order_its_package_may_have_held_is_on_its_way() -> None:
    """Once its package came, an order that didn't say it came is on its way
    among what's still to come, as the sensors count it, not expected today;
    today, the package's line holds it, not confirmed (#46 review 3)."""
    data = ParcelsData()
    box(data, "box", S.DELIVERED, when=nov(17, 9))
    order(data, "lamp", items=("Lanterna",))
    order(data, "bag", items=("Mochila",), when=nov(17, 9, 30))
    data.parcels["bag"].events[0] = replace(
        data.parcels["bag"].events[0], status=S.DELIVERED
    )
    data.parcels["bag"].touch(nov(17, 9, 30))
    parcels = list(data.parcels.values())

    upcoming = answer(parcels, SYSTEM_VIEWER, DAY_UPCOMING, NOW, data=data)
    assert [(line.parcel.id, line.kind, line.day) for line in upcoming.lines] == [
        ("lamp", KIND_WAY, None)
    ]
    today = answer(parcels, SYSTEM_VIEWER, DAY_TODAY, NOW, data=data)
    [line] = answer_json(today, items=False)["parcels"]
    assert (line["id"], line["kind"], line["may_hold_not_confirmed"]) == (
        "box",
        "delivered",
        1,
    )


class Weekdays:
    """Monday to Friday are working days."""

    def is_working_day(self, day: date) -> bool:
        """Return True from Monday to Friday."""
        return day.weekday() < 5


def test_a_pickup_says_its_typical_last_day() -> None:
    """Without the e-mail's date, the typical day from when it became ready.

    CTT keeps a parcel 6 working days at a counter: ready on Monday 16,
    until Tuesday 24. The private ones are counted by kind.
    """
    parcels = [
        parcel(
            "ready",
            S.READY_FOR_PICKUP,
            when=nov(16),
            merchant=None,
            carrier="ctt",
            pickup_point="Loja CTT Exemplo, Rua Exemplo 1",
        ),
        parcel("secret", S.READY_FOR_PICKUP, private=True),
        parcel("coming", eta=on(TOMORROW), private=True),
    ]
    found = answer(parcels, SYSTEM_VIEWER, DAY_UPCOMING, NOW)

    data = answer_json(found, items=False, workdays=Weekdays())
    [line] = data["parcels"]
    assert (line["collect_by"], line["collect_by_typical"]) == ("2026-11-24", True)
    assert data["private_by_kind"] == {"expected": 1, "ready_for_pickup": 1}
    [line] = answer_json(found, items=False)["parcels"]
    assert (line["collect_by"], line["collect_by_typical"]) == (None, False)


def test_a_missed_delivery_waiting_at_a_point_is_a_pickup() -> None:
    """CTT's notice of a missed delivery, taken to a counter without a next
    attempt: the parcel waits there, today and upcoming, with its point and
    typical last day, and Assist says so. It isn't expected today any more.
    A missed delivery with a next attempt is still to come.
    """
    missed = parcel(
        "missed",
        S.ATTEMPTED,
        when=nov(16),
        carrier="ctt",
        merchant="Loja Exemplo",
        pickup_point="Loja CTT Avenidas Novas, Rua Exemplo 1",
    )
    missed.events.insert(
        0,
        ParcelEvent(
            time=nov(15),
            source=Source.PARSER,
            origin="o1",
            status=S.IN_TRANSIT,
            eta=on(TODAY),
        ),
    )
    retry = parcel(
        "retry",
        S.ATTEMPTED,
        when=nov(16, 12),
        next_attempt=TODAY,
        pickup_point="Loja Exemplo",
    )
    today = answer([missed, retry], SYSTEM_VIEWER, DAY_TODAY, NOW)
    assert kinds(today) == [("retry", KIND_ATTEMPT), ("missed", KIND_PICKUP)]
    assert spoken_answer(answer([missed], SYSTEM_VIEWER, DAY_TODAY, NOW), "en") == (
        "Nothing is expected today. Waiting for pickup: Loja Exemplo at Loja CTT"
        " Avenidas Novas."
    )

    upcoming = answer([missed], SYSTEM_VIEWER, DAY_UPCOMING, NOW)
    [line] = answer_json(upcoming, items=False, workdays=Weekdays())["parcels"]
    assert (
        line["kind"],
        line["status"],
        line["pickup_point"],
        line["collect_by"],
        line["collect_by_typical"],
    ) == (
        "ready_for_pickup",
        "attempted",
        "Loja CTT Avenidas Novas, Rua Exemplo 1",
        "2026-11-24",
        True,
    )


def collect_later(day: date, *, private: bool = False) -> Parcel:
    """Return CTT's missed delivery, to collect at its point from ``day``."""
    return parcel(
        "secret" if private else "missed",
        S.ATTEMPTED,
        when=nov(17, 9),
        carrier="ctt",
        merchant="Loja Exemplo",
        pickup_point="Loja CTT Avenidas Novas, Rua Exemplo 1",
        available_from=day,
        private=private,
    )


def test_a_missed_delivery_to_collect_later_says_from_when() -> None:
    """It waits for pickup, with the day it can be collected from while
    that's later than today; the private ones are counted apart. On that
    day, it's a pickup as any other.
    """
    found = answer(
        [collect_later(TOMORROW), collect_later(TOMORROW, private=True)],
        SYSTEM_VIEWER,
        DAY_UPCOMING,
        NOW,
    )
    data = answer_json(found, items=False)
    [line] = data["parcels"]
    assert (line["kind"], line["available_from"]) == ("ready_for_pickup", "2026-11-18")
    assert data["private_by_kind"] == {"ready_for_pickup": 1}
    assert data["private_pickups_later"] == 1

    tomorrow = datetime(2026, 11, 18, 10, 0, tzinfo=UTC)
    found = answer(
        [collect_later(TOMORROW), collect_later(TOMORROW, private=True)],
        SYSTEM_VIEWER,
        DAY_UPCOMING,
        tomorrow,
    )
    data = answer_json(found, items=False)
    assert data["parcels"][0]["available_from"] is None
    assert data["private_pickups_later"] == 0
    assert spoken_answer(found, "en") == (
        "Waiting for pickup: Loja Exemplo at Loja CTT Avenidas Novas and 1 private"
        " parcel."
    )


@pytest.mark.parametrize(
    ("lang", "said"),
    [
        (
            "en",
            "Waiting for pickup: Loja Exemplo at Loja CTT Avenidas Novas"
            " (from tomorrow).",
        ),
        (
            "pt",
            "À espera de levantamento: Loja Exemplo em Loja CTT Avenidas Novas"
            " (a partir de amanhã).",
        ),
        (
            "es",
            "Pendientes de recoger: Loja Exemplo en Loja CTT Avenidas Novas"
            " (a partir de mañana).",
        ),
        (
            "de",
            "Zur Abholung bereit: Loja Exemplo bei Loja CTT Avenidas Novas"
            " (ab morgen).",
        ),
        (
            "fr",
            "À retirer : Loja Exemplo à Loja CTT Avenidas Novas (à partir de demain).",
        ),
        (
            "it",
            "Da ritirare: Loja Exemplo presso Loja CTT Avenidas Novas (da domani).",
        ),
        (
            "nl",
            "Klaar om op te halen: Loja Exemplo bij Loja CTT Avenidas Novas"
            " (vanaf morgen).",
        ),
    ],
)
def test_speech_says_from_when_a_pickup_can_be_collected(lang: str, said: str) -> None:
    """Assist and the digest say "from tomorrow", in the 7 languages."""
    found = answer([collect_later(TOMORROW)], SYSTEM_VIEWER, DAY_UPCOMING, NOW)
    assert spoken_answer(found, lang) == said
    today = answer([collect_later(TOMORROW)], SYSTEM_VIEWER, DAY_TODAY, NOW)
    assert spoken_answer(today, lang).endswith(said)


@pytest.mark.parametrize(
    ("day", "lang", "said"),
    [
        (date(2026, 11, 19), "en", "from Thursday"),
        (date(2026, 11, 19), "pt", "a partir de quinta-feira"),
        (date(2026, 11, 19), "es", "a partir del jueves"),
        (date(2026, 11, 19), "de", "ab Donnerstag"),
        (date(2026, 11, 19), "fr", "à partir de jeudi"),
        (date(2026, 11, 19), "it", "da giovedì"),
        (date(2026, 11, 19), "nl", "vanaf donderdag"),
        (date(2026, 11, 25), "en", "from Wednesday 25"),
        (date(2026, 11, 25), "pt", "a partir de quarta-feira, dia 25"),
        (date(2026, 11, 25), "de", "ab Mittwoch, dem 25."),
    ],
)
def test_speech_names_a_later_day_to_collect_from(
    day: date, lang: str, said: str
) -> None:
    """A later day than tomorrow is its weekday, within a week; else with
    its day of the month.
    """
    found = answer([collect_later(day)], SYSTEM_VIEWER, DAY_UPCOMING, NOW)
    assert f"({said})." in spoken_answer(found, lang)
