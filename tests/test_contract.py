"""The community cards' parcel contract (contract.py) and its sensors.

Modelled on ha-carrier-template's tests/test_contract.py (see
parcel-card-shape.md): every key in order with its type, the 8 statuses,
the delivered and window rules, the pickup rules, and which list holds each
parcel in which order. Then what never shows: private, archived, Not mine
and cancelled parcels, item names without the option, codes, and links
other than an allowlisted tracking page.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
import json
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.recorder.db_schema import StateAttributes
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels import contract
from custom_components.parcels.const import DOMAIN, MailKind, ParcelStatus
from custom_components.parcels.dedup import apply_contribution
from custom_components.parcels.engine import ParcelsEngine
from custom_components.parcels.links import allowed
from custom_components.parcels.models import Origin, Parcel, ParcelEvent, Source
from custom_components.parcels.parsers.base import CustomsDue, Eta

from .common import add_hub, async_setup_parcels
from .factories import contribution

S = ParcelStatus
# Thursday 10 December 2026, 15:00 in Lisbon.
NOW = datetime(2026, 12, 10, 15, 0, tzinfo=UTC)
CREATED = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
TODAY = date(2026, 12, 10)
CODE = "4826"
SENSORS = {
    key: f"sensor.parcels_{key}"
    for key in (
        "incoming_parcels",
        "delivered_parcels",
        "awaiting_pickup",
        "en_route_to_pickup_point",
    )
}


class Weekdays:
    """Monday to Friday are working days."""

    def is_working_day(self, day: date) -> bool:
        """Return True from Monday to Friday."""
        return day.weekday() < 5


@pytest.fixture(autouse=True)
def lisbon() -> Any:
    """Use the Lisbon time zone for local dates."""
    previous = dt_util.get_default_time_zone()
    dt_util.set_default_time_zone(dt_util.get_time_zone("Europe/Lisbon"))
    yield
    dt_util.set_default_time_zone(previous)


def dec(day: int, hour: int = 9) -> datetime:
    """Return a time in December 2026."""
    return datetime(2026, 12, day, hour, 0, tzinfo=UTC)


def parcel(
    parcel_id: str,
    status: ParcelStatus = S.IN_TRANSIT,
    eta: Eta | None = None,
    *,
    when: datetime | None = None,
    merchant: str | None = "Zalando",
    carrier: str | None = "ctt",
    number: str | None = "",
    orders: tuple[str, ...] = (),
    items: tuple[str, ...] = (),
    point: str | None = None,
    collect_by: date | None = None,
    next_attempt: date | None = None,
    customs: CustomsDue | None = None,
    url: str | None = None,
    private: bool = False,
    archived: datetime | None = None,
    not_mine: bool = False,
) -> Parcel:
    """Return a parcel from one e-mail, with its status since ``when``."""
    result = Parcel(
        id=parcel_id,
        created=CREATED,
        updated=CREATED,
        private=private,
        archived=archived,
        not_mine=not_mine,
    )
    result.origins["o1"] = Origin(
        id="o1",
        source=Source.PARSER,
        time=CREATED,
        merchant=merchant,
        carrier=carrier,
        tracking_number=f"TEST{parcel_id.upper()}" if number == "" else number,
        order_numbers=orders,
        items=items,
        pickup_point=point,
        pickup_code=CODE if point else None,
        tracking_url=url,
        owners=("person.alex",),
    )
    result.events.append(
        ParcelEvent(
            time=when or dec(9),
            source=Source.PARSER,
            origin="o1",
            status=status,
            kind=MailKind.CUSTOMS if customs is not None else None,
            eta=eta,
            collect_by=collect_by,
            next_attempt=next_attempt,
            customs=customs,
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


def week() -> list[Parcel]:
    """Return a week of parcels, one of each kind the contract tells apart."""
    return [
        parcel("out", S.OUT_FOR_DELIVERY, on(TODAY, 13, 14), when=dec(10, 7)),
        parcel("range", eta=Eta(date(2026, 12, 11), date(2026, 12, 14))),
        parcel("day", S.SHIPPED, on(date(2026, 12, 12))),
        parcel("from", eta=on(date(2026, 12, 11), 13)),
        parcel("by", eta=on(date(2026, 12, 11), None, 12)),
        parcel("ordered", S.ORDERED, number=None, orders=("ORD-1",)),
        parcel(
            "locker",
            eta=on(date(2026, 12, 15)),
            point=f"Cacifo Saldanha (código {CODE}), Avenida Exemplo 1",
        ),
        parcel(
            "ready",
            S.READY_FOR_PICKUP,
            when=dec(10, 8),
            point="Loja CTT Exemplo, Rua Exemplo 1, 1000-001 Lisboa",
        ),
        parcel("missed", S.ATTEMPTED, when=dec(9, 11), point="Loja CTT Areeiro"),
        parcel("retry", S.ATTEMPTED, when=dec(9, 11), next_attempt=date(2026, 12, 11)),
        parcel(
            "customs",
            S.EXCEPTION,
            customs=CustomsDue(
                payment=True,
                amount="6.75",
                currency="EUR",
                pay_by=date(2026, 12, 18),
                url="https://del.dhl.com/pay?token=SECRET",
            ),
        ),
        parcel("paid", S.EXCEPTION, customs=CustomsDue(settled=True)),
        parcel("back", S.RETURNED, when=dec(8)),
        parcel("done", S.DELIVERED, when=dec(9, 18)),
        parcel("done-today", S.DELIVERED, when=dec(10, 9)),
        parcel("collected", S.DELIVERED, when=dec(8, 17), point="Loja CTT Areeiro"),
        # Never listed.
        parcel("back-old", S.RETURNED, when=dec(2)),
        parcel("done-old", S.DELIVERED, when=dec(3)),
        parcel("private", private=True, eta=on(TODAY)),
        parcel("archived", archived=dec(9), eta=on(TODAY)),
        parcel("not-mine", not_mine=True, archived=dec(9), eta=on(TODAY)),
        parcel("cancelled", S.CANCELLED),
    ]


def lists(
    parcels: list[Parcel], *, items: bool = False
) -> dict[str, list[dict[str, Any]]]:
    """Return the four lists at NOW."""
    return contract.lists(parcels, items=items, now=NOW, workdays=Weekdays())


def by_id(found: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, Any]]:
    """Return every listed parcel by its test ID."""
    result: dict[str, dict[str, Any]] = {}
    for parcels in found.values():
        for data in parcels:
            key = data["barcode"].removeprefix("TEST").lower()
            result[{"ord-1": "ordered"}.get(key, key)] = data
    return result


def barcodes(parcels: list[dict[str, Any]]) -> list[str]:
    """Return the barcodes of a list, in order."""
    return [data["barcode"] for data in parcels]


def test_every_parcel_keeps_the_contract() -> None:
    """Keys and order, types, the enum, the delivered, window and pickup
    rules; unknown is None, never "" or 0.
    """
    for data in by_id(lists(week())).values():
        assert tuple(data) == contract.KEYS
        assert data["status"] in contract.STATUSES
        assert isinstance(data["barcode"], str)
        assert data["barcode"]
        for key in ("carrier", "sender", "contents", "raw_status", "pickup_point"):
            assert data[key] is None or (isinstance(data[key], str) and data[key])
        assert data["receiver"] is None
        assert (data["weight"], data["dimensions"], data["history"]) == (None,) * 3
        assert data["raw"] == {}
        assert data["delivered"] is (data["status"] == "delivered")
        assert (data["delivered_at"] is not None) is data["delivered"]
        assert isinstance(data["pickup"], bool)
        if not data["pickup"]:
            assert data["pickup_point"] is None
        start, end = data["planned_from"], data["planned_to"]
        if end is not None:
            assert start is not None
            assert datetime.fromisoformat(start) <= datetime.fromisoformat(end)
        if data["status"] in ("at_pickup_point", "returning", "delivered"):
            assert (start, end) == (None, None)
        for key in ("delivered_at", "planned_from", "planned_to"):
            if data[key] is not None:
                assert datetime.fromisoformat(data[key]).utcoffset() is not None


def test_statuses_windows_and_words() -> None:
    """Parcels' statuses as the contract's, its windows, and its own words."""
    found = by_id(lists(week()))
    shown = {
        key: (
            data["status"],
            data["planned_from"],
            data["planned_to"],
            data["raw_status"],
        )
        for key, data in found.items()
    }
    assert shown == {
        "out": (
            "out_for_delivery",
            "2026-12-10T13:00:00+00:00",
            "2026-12-10T14:00:00+00:00",
            "Out for delivery",
        ),
        "range": (
            "in_transit",
            "2026-12-11T00:00:00+00:00",
            "2026-12-14T23:59:59+00:00",
            "In transit",
        ),
        "day": (
            "in_transit",
            "2026-12-12T00:00:00+00:00",
            "2026-12-12T23:59:59+00:00",
            "Shipped",
        ),
        "from": (
            "in_transit",
            "2026-12-11T13:00:00+00:00",
            "2026-12-11T23:59:59+00:00",
            "In transit",
        ),
        "by": (
            "in_transit",
            "2026-12-11T00:00:00+00:00",
            "2026-12-11T12:00:00+00:00",
            "In transit",
        ),
        "ordered": ("registered", None, None, "Ordered"),
        "locker": (
            "in_transit",
            "2026-12-15T00:00:00+00:00",
            "2026-12-15T23:59:59+00:00",
            "In transit",
        ),
        "ready": (
            "at_pickup_point",
            None,
            None,
            "Ready for pickup \u00b7 collect by Fri 18 Dec (typical)",
        ),
        "missed": (
            "at_pickup_point",
            None,
            None,
            "Delivery attempted \u00b7 collect by Thu 17 Dec (typical)",
        ),
        "retry": (
            "problem",
            "2026-12-11T00:00:00+00:00",
            "2026-12-11T23:59:59+00:00",
            "Delivery attempted",
        ),
        "customs": (
            "problem",
            None,
            None,
            "Pay customs by Fri 18 Dec \u00b7 \u20ac6.75",
        ),
        "paid": ("in_transit", None, None, "Customs paid"),
        "back": ("returning", None, None, "Returned to sender"),
        "done": ("delivered", None, None, "Delivered"),
        "done-today": ("delivered", None, None, "Delivered"),
        "collected": ("delivered", None, None, "Delivered"),
    }
    assert found["done"]["delivered_at"] == "2026-12-09T18:00:00+00:00"
    assert found["ordered"]["barcode"] == "ORD-1"
    assert found["out"]["carrier"] == "CTT"
    assert found["out"]["sender"] == "Zalando"


def test_pickups() -> None:
    """A point's name without its address or code; pickup stays true once
    collected; a missed delivery with a next attempt isn't a pickup.
    """
    found = by_id(lists(week()))
    assert {
        key: (data["pickup"], data["pickup_point"])
        for key, data in found.items()
        if data["pickup"] or key == "retry"
    } == {
        "locker": (True, "Cacifo Saldanha"),
        "ready": (True, "Loja CTT Exemplo"),
        "missed": (True, "Loja CTT Areeiro"),
        "retry": (False, None),
        "collected": (True, "Loja CTT Areeiro"),
    }


def test_the_lists_hold_and_sort() -> None:
    """Incoming: on their way or waiting, by when expected, the undated last.
    Delivered: the last 7 days, newest first. Awaiting pickup: waiting at a
    point. En route: going to one. None lists a private, archived, Not mine
    or cancelled parcel, or one returned or delivered more than 7 days ago.
    """
    found = lists(week())
    assert {key: barcodes(found[key]) for key in contract.LISTS} == {
        "incoming_parcels": [
            "TESTOUT",
            "TESTBY",
            "TESTRANGE",
            "TESTRETRY",
            "TESTFROM",
            "TESTDAY",
            "TESTLOCKER",
            "TESTBACK",
            "TESTCUSTOMS",
            "TESTMISSED",
            "ORD-1",
            "TESTPAID",
            "TESTREADY",
        ],
        "delivered_parcels": ["TESTDONE-TODAY", "TESTDONE", "TESTCOLLECTED"],
        "awaiting_pickup": ["TESTMISSED", "TESTREADY"],
        "en_route_to_pickup_point": ["TESTLOCKER"],
    }


def test_nothing_private_shows() -> None:
    """No code, no payment link, no link off the allowlist; items only with
    the option, "A; B" cut at 120 characters.
    """
    parcels = [
        *week(),
        parcel("odd", url="https://track.example/TESTODD", carrier=None),
        parcel("items", items=("Wool hat", "Lumen desk lamp " * 10)),
    ]
    found = lists(parcels)
    text = json.dumps(found)
    for secret in (CODE, "SECRET", "del.dhl.com", "track.example", "TESTPRIVATE"):
        assert secret not in text
    assert "Wool hat" not in text
    for data in by_id(found).values():
        assert data["url"] is None or allowed(data["url"])
    assert by_id(found)["out"]["url"] is not None

    contents = by_id(lists(parcels, items=True))["items"]["contents"]
    assert contents is not None
    assert contents.startswith("Wool hat; Lumen desk lamp Lumen")
    assert len(contents) == contract.MAX_CONTENTS


@pytest.fixture
async def engine(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> ParcelsEngine:
    """Return the engine of a loaded hub, on Thursday 10 December in Lisbon."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Lisbon")
    add_hub(hass)
    return await async_setup_parcels(hass)


def read(engine: ParcelsEngine, origin_id: str, kind: MailKind, **details: Any) -> None:
    """Read an e-mail about a parcel."""
    now = dt_util.utcnow()
    details.setdefault("carrier", "ctt")
    details.setdefault("number", "RR482915732PT")
    details.setdefault("merchant", "Loja Exemplo")
    apply_contribution(
        engine.data, contribution(origin_id, kind=kind, time=now, **details), now
    )
    engine.async_changed()


async def test_the_sensors_are_off_until_turned_on(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """The four sensors are on the hub's device, turned off."""
    registry = er.async_get(hass)
    for key, entity_id in SENSORS.items():
        entry = registry.async_get(entity_id)
        assert entry is not None, entity_id
        assert entry.translation_key == key
        assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        assert entry.unique_id == f"{engine.entry.entry_id}_{key}"
        assert hass.states.get(entity_id) is None


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_the_sensors_count_and_list(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """Turned on: the count, its unit, the list, never recorded. No sensor
    of Parcels has a "deliveries" attribute, which a card takes for another
    integration's.
    """
    read(engine, "msg:a#0", MailKind.SHIPPED, eta=on(TODAY))
    read(
        engine,
        "msg:b#0",
        MailKind.READY_FOR_PICKUP,
        number="RR123456785PT",
        merchant="Other Shop",
    )
    read(
        engine,
        "msg:c#0",
        MailKind.DELIVERED,
        number="RR555555555PT",
        merchant="Third Shop",
    )
    await hass.async_block_till_done()

    counts = {}
    for key, entity_id in SENSORS.items():
        state = hass.states.get(entity_id)
        assert state is not None, entity_id
        assert state.attributes["unit_of_measurement"] == "parcels"
        assert state.attributes["state_class"] == "measurement"
        assert int(state.state) == len(state.attributes["parcels"])
        counts[key] = [data["sender"] for data in state.attributes["parcels"]]
        event = Event(
            EVENT_STATE_CHANGED,
            {"entity_id": entity_id, "old_state": None, "new_state": state},
        )
        recorded = json.loads(
            StateAttributes.shared_attrs_bytes_from_event(event, None)
        )
        assert "parcels" not in recorded
    assert counts == {
        "incoming_parcels": ["Loja Exemplo", "Other Shop"],
        "delivered_parcels": ["Third Shop"],
        "awaiting_pickup": ["Other Shop"],
        "en_route_to_pickup_point": [],
    }
    for entity in er.async_entries_for_config_entry(
        er.async_get(hass), engine.entry.entry_id
    ):
        if (state := hass.states.get(entity.entity_id)) is not None:
            assert "deliveries" not in state.attributes, entity.entity_id
    assert {
        entity.entity_id
        for entity in er.async_get(hass).entities.values()
        if entity.platform == DOMAIN and entity.domain == "sensor"
    } >= set(SENSORS.values())


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_the_lists_are_capped_and_counted(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """Each list's attribute keeps the soonest 50 parcels, or the newest 30
    delivered, as every open dashboard gets it on each change; the state
    counts them all.
    """
    for number in range(55):
        read(
            engine,
            f"msg:in{number}#0",
            MailKind.SHIPPED,
            number=f"TESTIN{number:06d}",
            merchant=f"Loja {number}",
            eta=on(TODAY + timedelta(days=1 + number % 5)),
        )
    for number in range(33):
        read(
            engine,
            f"msg:out{number}#0",
            MailKind.DELIVERED,
            number=f"TESTDE{number:06d}",
            merchant=f"Entregue {number}",
        )
    await hass.async_block_till_done()

    incoming = hass.states.get(SENSORS["incoming_parcels"])
    assert incoming is not None
    assert (int(incoming.state), len(incoming.attributes["parcels"])) == (55, 50)
    days = [data["planned_from"] for data in incoming.attributes["parcels"]]
    assert days == sorted(days)
    delivered = hass.states.get(SENSORS["delivered_parcels"])
    assert delivered is not None
    assert (int(delivered.state), len(delivered.attributes["parcels"])) == (33, 30)
