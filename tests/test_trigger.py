"""Parcels' triggers and conditions in automations (trigger.py, condition.py)."""

from __future__ import annotations

import dataclasses
from datetime import date, timedelta
import json
from pathlib import Path
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, Event, HomeAssistant, ServiceCall, callback
from homeassistant.helpers import condition as condition_helper
from homeassistant.helpers.trigger import async_validate_trigger_config
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from homeassistant.util.yaml import load_yaml
import probatio as p
import pytest
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.parcels.const import (
    DOMAIN,
    EVENT_DELIVERED,
    EVENT_STATUS_CHANGED,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.dedup import apply_contribution
from custom_components.parcels.engine import ParcelsEngine, get_engine
from custom_components.parcels.models import Parcel, Source
from custom_components.parcels.news import ATTENTION_KEY
from custom_components.parcels.parsers.base import CustomsDue, Eta

from .common import add_hub, async_setup_parcels
from .factories import contribution

# Thursday 10 December 2026, 10:00 in Lisbon.
NOW = "2026-12-10 10:00:00+00:00"
TODAY = date(2026, 12, 10)
SHOP = "Loja Exemplo"
NUMBER = "RR482915732PT"
POINT = "Loja CTT Avenidas Novas"
OTHER = "RR123456785PT"
ALEX = "person.alex"
SAM = "person.sam"
PARCELS = Path(__file__).parents[1] / "custom_components" / "parcels"


@pytest.fixture
def hass_config_dir(hass_tmp_config_dir: str) -> str:
    """Use a temporary configuration folder: automations add blueprints to it."""
    return hass_tmp_config_dir


@pytest.fixture(autouse=True)
async def lisbon(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Run the tests on 10 December 2026, in Lisbon."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Lisbon")


@pytest.fixture
async def engine(hass: HomeAssistant) -> ParcelsEngine:
    """Return the engine of a loaded hub."""
    add_hub(hass)
    return await async_setup_parcels(hass)


async def automation(hass: HomeAssistant, *triggers: str | dict[str, Any]) -> None:
    """Add an automation per trigger, each recording its ``trigger``.

    A trigger is its key, or ``{"trigger": key, "options": ...}``.
    """
    configs = []
    for trigger in triggers:
        config = (
            {"trigger": f"parcels.{trigger}"}
            if isinstance(trigger, str)
            else {**trigger, "trigger": f"parcels.{trigger['trigger']}"}
        )
        configs.append(
            {
                "triggers": config,
                "actions": {
                    "action": "test.automation",
                    "data": {"trigger": "{{ trigger }}"},
                },
            }
        )
    assert await async_setup_component(hass, "automation", {"automation": configs})
    await hass.async_block_till_done()


def read(
    engine: ParcelsEngine,
    origin_id: str,
    hours: float,
    kind: MailKind = MailKind.SHIPPED,
    *,
    customs: CustomsDue | None = None,
    point: str | None = None,
    collect_by: date | None = None,
    available_from: date | None = None,
    **details: Any,
) -> Parcel:
    """Read an e-mail sent ``hours`` ago about a parcel; return the parcel."""
    now = dt_util.utcnow()
    details.setdefault("merchant", SHOP)
    details.setdefault("carrier", "ctt")
    details.setdefault("number", NUMBER)
    mail = contribution(
        origin_id, kind=kind, time=now - timedelta(hours=hours), **details
    )
    if customs is not None or collect_by is not None or available_from is not None:
        event = dataclasses.replace(
            mail.events[0], customs=customs, collect_by=collect_by
        )
        if available_from is not None:
            event = dataclasses.replace(event, available_from=available_from)
        mail = dataclasses.replace(mail, events=[event])
    if point is not None:
        mail = dataclasses.replace(
            mail, origin=dataclasses.replace(mail.origin, pickup_point=point)
        )
    apply_contribution(engine.data, mail, now)
    engine.async_changed()
    return next(p for p in engine.data.parcels.values() if origin_id in p.origins)


def runs(service_calls: list[ServiceCall]) -> list[dict[str, Any]]:
    """Return the trigger of each run of the automations."""
    return [call.data["trigger"] for call in service_calls]


async def test_out_for_delivery_runs_with_the_parcel(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """The trigger runs once per news, with the events' payload: no items."""
    await automation(hass, "out_for_delivery")
    read(engine, "msg:shipped#0", 5, items=["Lumen desk lamp"])
    parcel = read(engine, "msg:out#0", 1, MailKind.OUT_FOR_DELIVERY)
    read(engine, "msg:out-again#0", 0.5, MailKind.OUT_FOR_DELIVERY)
    await hass.async_block_till_done()

    [trigger] = runs(service_calls)
    assert trigger == {
        "id": "0",
        "idx": "0",
        "alias": None,
        "platform": "parcels.out_for_delivery",
        "description": "Loja Exemplo parcel out for delivery",
        "parcel_id": parcel.id,
        "status": "out_for_delivery",
        "carrier": "ctt",
        "carrier_name": "CTT",
        "eta_start": "2026-12-10",
        "eta_end": "2026-12-10",
        "private": False,
        "owners": ["person.one"],
        "merchant": SHOP,
        "tracking_number": NUMBER,
    }


@pytest.mark.parametrize(
    ("trigger", "kind", "status"),
    [
        ("delivered", MailKind.DELIVERED, "delivered"),
        ("ready_for_pickup", MailKind.READY_FOR_PICKUP, "ready_for_pickup"),
        ("needs_attention", MailKind.ATTEMPTED, "attempted"),
    ],
)
async def test_each_status_trigger_runs_on_its_news(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    trigger: str,
    kind: MailKind,
    status: str,
) -> None:
    """Delivered, ready for pickup, and a missed delivery needing attention."""
    await automation(hass, trigger)
    read(engine, "msg:shipped#0", 5)
    read(engine, "msg:news#0", 1, kind)
    await hass.async_block_till_done()

    [run] = runs(service_calls)
    assert run["platform"] == f"parcels.{trigger}"
    assert run["status"] == status
    if trigger == "needs_attention":
        assert run["reason"] == "problem"
        assert run["description"] == "Loja Exemplo parcel needing attention (problem)"


async def test_an_order_riding_along_runs_no_trigger_of_its_own(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """Out for delivery and delivered run for the day's package, not for the
    Amazon orders it may hold, so an announcement speaks once. The bus events
    still fire for each order, naming the packages it rides along with. A
    private order rides along with nothing for everyone, as before (#46).
    """
    await automation(hass, "out_for_delivery", "delivered")
    fired: list[tuple[str, str, list[str]]] = []

    @callback
    def record(event: Event) -> None:
        fired.append(
            (event.event_type, event.data["parcel_id"], event.data["rides_with"])
        )

    for event_type in (EVENT_STATUS_CHANGED, EVENT_DELIVERED):
        hass.bus.async_listen(event_type, record)
    amazon: dict[str, Any] = {
        "merchant": "Amazon",
        "carrier": None,
        "number": None,
        "eta": Eta(TODAY, TODAY),
    }
    names = ("lamp", "scarf", "gift")
    orders = {
        name: {"orders": [f"405-1234567-000000{n}"], "private": name == "gift"}
        for n, name in enumerate(names)
    }
    for name in names:
        read(engine, f"msg:{name}#0", 5, **orders[name], **amazon)
    package = read(
        engine,
        "msg:box#0",
        2,
        MailKind.OUT_FOR_DELIVERY,
        merchant="Amazon",
        carrier="correos_express",
        number="3012345678901234",
        eta=Eta(TODAY, TODAY),
    )
    ids = {
        name: read(
            engine,
            f"msg:{name}-out#0",
            1,
            MailKind.OUT_FOR_DELIVERY,
            **orders[name],
            **amazon,
        ).id
        for name in names
    }
    read(
        engine,
        "msg:box-done#0",
        0.5,
        MailKind.DELIVERED,
        carrier="correos_express",
        number="3012345678901234",
        merchant="Amazon",
    )
    for name in names:
        read(
            engine,
            f"msg:{name}-done#0",
            0.25,
            MailKind.DELIVERED,
            **orders[name],
            **amazon,
        )
    await hass.async_block_till_done()

    assert len(engine.data.parcels) == 4
    assert [(run["platform"], run["parcel_id"]) for run in runs(service_calls)] == [
        ("parcels.out_for_delivery", package.id),
        ("parcels.out_for_delivery", ids["gift"]),
        ("parcels.delivered", package.id),
        ("parcels.delivered", ids["gift"]),
    ]
    riding = [package.id]
    assert fired == [
        (EVENT_STATUS_CHANGED, ids["lamp"], riding),
        (EVENT_STATUS_CHANGED, ids["scarf"], riding),
        (EVENT_STATUS_CHANGED, ids["gift"], []),
        (EVENT_STATUS_CHANGED, package.id, []),
        (EVENT_DELIVERED, package.id, []),
        (EVENT_STATUS_CHANGED, ids["lamp"], riding),
        (EVENT_DELIVERED, ids["lamp"], riding),
        (EVENT_STATUS_CHANGED, ids["scarf"], riding),
        (EVENT_DELIVERED, ids["scarf"], riding),
        (EVENT_STATUS_CHANGED, ids["gift"], []),
        (EVENT_DELIVERED, ids["gift"], []),
    ]


async def test_ready_for_pickup_says_where_and_until_when(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """The point without its address, and its last day: the e-mail's, else
    the typical one. A private parcel's, neither.

    CTT keeps a parcel 6 working days at a counter: ready on Thursday 10,
    until Friday 18.
    """
    await automation(hass, "ready_for_pickup")
    read(engine, "msg:a#0", 5)
    read(
        engine,
        "msg:a-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        point="Loja CTT Exemplo, Rua Exemplo 1, 1000-001 Lisboa",
    )
    read(engine, "msg:b#0", 5, number=OTHER, merchant="Other Shop")
    read(
        engine,
        "msg:b-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        number=OTHER,
        merchant="Other Shop",
        point="Cacifo Locky Exemplo",
        collect_by=date(2026, 12, 15),
    )
    read(engine, "msg:c#0", 5, number="RR555555555PT", private=True, owner=ALEX)
    read(
        engine,
        "msg:c-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        number="RR555555555PT",
        private=True,
        owner=ALEX,
        point="Loja Secreta, Rua Exemplo 2",
    )
    await hass.async_block_till_done()

    found = {
        run["merchant"] if not run["private"] else None: run
        for run in runs(service_calls)
    }
    assert {
        key: (run["pickup_point"], run["collect_by"], run["collect_by_typical"])
        for key, run in found.items()
        if key
    } == {
        SHOP: ("Loja CTT Exemplo", "2026-12-18", True),
        "Other Shop": ("Cacifo Locky Exemplo", "2026-12-15", False),
    }
    assert not {"pickup_point", "collect_by", "collect_by_typical"} & found[None].keys()
    assert "Secreta" not in json.dumps(found[None])


async def test_old_news_and_a_start_run_nothing(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """News older than a day isn't news, as for the bus events."""
    await automation(hass, "delivered")
    read(engine, "msg:shipped#0", 60)
    read(engine, "msg:delivered#0", 30, MailKind.DELIVERED)
    await hass.async_block_till_done()

    assert runs(service_calls) == []


async def test_a_customs_hold_asks_once_per_request(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """pay_customs runs as the hold starts asking, with what's due.

    A hold that asks for nothing isn't a problem that needs attention; a
    reminder of the same request runs nothing; a new request after a
    receipt runs again.
    """
    await automation(hass, "pay_customs", "needs_attention")
    read(engine, "msg:shipped#0", 9)
    read(engine, "msg:held#0", 8, MailKind.CUSTOMS, customs=CustomsDue())
    request = CustomsDue(
        payment=True, amount="6.75", currency="EUR", pay_by=date(2026, 12, 18)
    )
    parcel = read(engine, "msg:ask#0", 7, MailKind.CUSTOMS, customs=request)
    read(engine, "msg:reminder#0", 6, MailKind.CUSTOMS, customs=request)
    read(engine, "msg:paid#0", 5, MailKind.CUSTOMS, customs=CustomsDue(settled=True))
    read(engine, "msg:again#0", 4, MailKind.CUSTOMS, customs=request)
    await hass.async_block_till_done()

    asked = [
        run for run in runs(service_calls) if run["platform"] == "parcels.pay_customs"
    ]
    assert len(asked) == 2
    assert asked[0]["parcel_id"] == parcel.id
    assert (
        asked[0]["description"] == "Loja Exemplo parcel held at customs: payment asked"
    )
    assert (asked[0]["amount"], asked[0]["currency"], asked[0]["pay_by"]) == (
        "6.75",
        "EUR",
        "2026-12-18",
    )
    assert [
        run
        for run in runs(service_calls)
        if run["platform"] == "parcels.needs_attention"
    ] == []


async def test_a_customs_request_asks_again_when_it_changes(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """Another amount or last day to pay is a new request: pay_customs runs
    again. A notice that repeats it, or says less, runs nothing.
    """
    await automation(hass, "pay_customs")
    read(engine, "msg:shipped#0", 9)
    first = CustomsDue(
        payment=True, amount="6.75", currency="EUR", pay_by=date(2026, 12, 18)
    )
    read(engine, "msg:ask#0", 8, MailKind.CUSTOMS, customs=first)
    corrected = dataclasses.replace(first, amount="8.20")
    read(engine, "msg:corrected#0", 7, MailKind.CUSTOMS, customs=corrected)
    read(engine, "msg:same#0", 6, MailKind.CUSTOMS, customs=corrected)
    read(engine, "msg:less#0", 5, MailKind.CUSTOMS, customs=CustomsDue(payment=True))
    later = dataclasses.replace(corrected, pay_by=date(2026, 12, 21))
    read(engine, "msg:later#0", 4, MailKind.CUSTOMS, customs=later)
    await hass.async_block_till_done()

    assert [(run["amount"], run["pay_by"]) for run in runs(service_calls)] == [
        ("6.75", "2026-12-18"),
        ("8.20", "2026-12-18"),
        ("8.20", "2026-12-21"),
    ]


async def test_delivery_day_changed_runs_with_the_days(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """A new expected day runs the trigger with the new and the earlier days."""
    await automation(hass, "delivery_day_changed")
    friday = date(2026, 12, 11)
    monday = date(2026, 12, 14)
    read(engine, "msg:shipped#0", 5, eta=Eta(friday, friday))
    read(engine, "msg:moved#0", 1, MailKind.IN_TRANSIT, eta=Eta(monday, monday))
    await hass.async_block_till_done()

    [run] = runs(service_calls)
    assert run["description"] == "Loja Exemplo parcel with a new delivery day"
    assert (run["eta_end"], run["previous_eta_end"]) == ("2026-12-14", "2026-12-11")
    assert run["carrier_name"] == "CTT"


async def test_no_new_delivery_day_for_its_own_news_or_the_users(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """A parcel out for delivery, ready for pickup or waiting at a point after
    a missed delivery has no new delivery day to tell: its own news tells
    it. Nor has a day the user set. A parcel still on its way does.
    """
    await automation(hass, "delivery_day_changed")
    tomorrow = Eta(TODAY + timedelta(days=1), TODAY + timedelta(days=1))
    read(engine, "msg:a#0", 5, eta=tomorrow)
    read(
        engine,
        "msg:a-out#0",
        1,
        MailKind.OUT_FOR_DELIVERY,
        eta=Eta(
            TODAY,
            TODAY,
            window_start=dt_util.parse_time("18:00"),
            window_end=dt_util.parse_time("19:00"),
        ),
    )
    read(engine, "msg:b#0", 5, number=OTHER, eta=tomorrow)
    read(
        engine,
        "msg:b-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        number=OTHER,
        point="Cacifo CTT Saldanha",
        eta=Eta(TODAY, date(2026, 12, 15)),
        collect_by=date(2026, 12, 15),
    )
    read(engine, "msg:c#0", 5, number="RR555555555PT", eta=Eta(TODAY, TODAY))
    read(
        engine,
        "msg:c-missed#0",
        1,
        MailKind.ATTEMPTED,
        number="RR555555555PT",
        point="Loja CTT Avenidas Novas, Rua Exemplo 1",
        eta=tomorrow,
    )
    mine = read(engine, "msg:d#0", 5, number="RR666666666PT", eta=tomorrow)
    await hass.async_block_till_done()
    engine.update(mine.id, {"eta_start": date(2026, 12, 14)})
    await hass.async_block_till_done()
    assert runs(service_calls) == []

    friday = read(
        engine,
        "msg:e#0",
        5,
        number="RR777777777PT",
        eta=Eta(TODAY + timedelta(days=1), TODAY + timedelta(days=1)),
    )
    read(
        engine,
        "msg:e-moved#0",
        1,
        MailKind.IN_TRANSIT,
        number="RR777777777PT",
        eta=Eta(date(2026, 12, 14), date(2026, 12, 14)),
    )
    await hass.async_block_till_done()
    assert [run["parcel_id"] for run in runs(service_calls)] == [friday.id]


async def test_a_missed_delivery_taken_to_a_point_is_ready_for_pickup(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """CTT's notice of a missed delivery, taken to a counter: a problem, and
    the parcel ready for pickup there, with its point and last day. It
    waits for pickup, and isn't expected today any more.
    """
    await automation(hass, "ready_for_pickup", "needs_attention")
    read(engine, "msg:a#0", 5, eta=Eta(TODAY, TODAY))
    parcel = read(
        engine,
        "msg:a-missed#0",
        1,
        MailKind.ATTEMPTED,
        point="Loja CTT Avenidas Novas, Rua Exemplo 1",
    )
    await hass.async_block_till_done()

    found = {run["platform"]: run for run in runs(service_calls)}
    assert found.keys() == {"parcels.ready_for_pickup", "parcels.needs_attention"}
    ready = found["parcels.ready_for_pickup"]
    assert (ready["parcel_id"], ready["status"]) == (parcel.id, "attempted")
    assert (
        ready["pickup_point"],
        ready["collect_by"],
        ready["collect_by_typical"],
    ) == ("Loja CTT Avenidas Novas", "2026-12-18", True)
    assert found["parcels.needs_attention"]["reason"] == "problem"
    assert await checked(hass, "waiting_for_pickup") is True
    assert await checked(hass, "waiting_for_pickup", carrier=["ctt"]) is True
    assert await checked(hass, "expected_today") is False


async def test_ready_for_pickup_once_per_point(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """A missed delivery taken to a counter, then the carrier's ready notice
    for it: ready for pickup once. Taken to another point, it's news again.
    """
    await automation(hass, "ready_for_pickup")
    read(engine, "msg:a#0", 6)
    parcel = read(
        engine,
        "msg:a-missed#0",
        4,
        MailKind.ATTEMPTED,
        point="Loja CTT Avenidas Novas, Rua Exemplo 1",
    )
    read(
        engine,
        "msg:a-ready#0",
        3,
        MailKind.READY_FOR_PICKUP,
        point="Loja CTT Avenidas Novas",
    )
    await hass.async_block_till_done()
    assert [run["status"] for run in runs(service_calls)] == ["attempted"]

    other = read(engine, "msg:b#0", 6, number=OTHER)
    read(
        engine,
        "msg:b-missed#0",
        4,
        MailKind.ATTEMPTED,
        number=OTHER,
        point="Loja CTT Avenidas Novas",
    )
    read(
        engine,
        "msg:b-ready#0",
        3,
        MailKind.READY_FOR_PICKUP,
        number=OTHER,
        point="Cacifo CTT Saldanha",
    )
    await hass.async_block_till_done()

    told = [(run["parcel_id"], run["pickup_point"]) for run in runs(service_calls)]
    assert told == [
        (parcel.id, "Loja CTT Avenidas Novas"),
        (other.id, "Loja CTT Avenidas Novas"),
        (other.id, "Cacifo CTT Saldanha"),
    ]


async def test_ready_for_pickup_waits_for_the_day_it_can_be_collected(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """CTT's missed delivery, collectable "a partir de amanhã": a problem
    now, ready for pickup tomorrow at the start time (08:00), once, also
    after a reload. The ready notice for the same point then isn't news
    again. The waiting for pickup condition holds from that day on.
    """
    await automation(hass, "ready_for_pickup", "needs_attention")
    read(engine, "msg:a#0", 5)
    parcel = read(
        engine,
        "msg:a-missed#0",
        1,
        MailKind.ATTEMPTED,
        point="Loja CTT Avenidas Novas",
        available_from=TODAY + timedelta(days=1),
    )
    await hass.async_block_till_done()
    assert parcel.state.available_from == TODAY + timedelta(days=1)
    assert [run["platform"] for run in runs(service_calls)] == [
        "parcels.needs_attention"
    ]
    assert await checked(hass, "waiting_for_pickup") is False
    freezer.move_to("2026-12-10 23:59:00+00:00")
    assert await checked(hass, "waiting_for_pickup") is False
    hub = hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_reload(hub.entry_id)
    await hass.async_block_till_done()
    engine = get_engine(hass)
    assert engine is not None

    freezer.move_to("2026-12-11 07:59:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(runs(service_calls)) == 1
    assert await checked(hass, "waiting_for_pickup") is True

    freezer.move_to("2026-12-11 08:00:01+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    ready = runs(service_calls)[1:]
    assert [(run["platform"], run["parcel_id"]) for run in ready] == [
        ("parcels.ready_for_pickup", parcel.id)
    ]
    assert ready[0]["pickup_point"] == "Loja CTT Avenidas Novas"

    read(
        engine,
        "msg:a-ready#0",
        0.5,
        MailKind.READY_FOR_PICKUP,
        point="Loja CTT Avenidas Novas",
    )
    await hass.async_block_till_done()
    assert len(runs(service_calls)) == 2

    freezer.move_to("2026-12-12 10:00:00+00:00")
    assert await checked(hass, "waiting_for_pickup") is True


async def test_a_missed_delivery_to_collect_later_waits_from_its_day(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """Waiting for pickup holds for a missed delivery from the day it can be
    collected, through the days after; without such a day, at once.
    """
    read(engine, "msg:a#0", 5)
    read(
        engine,
        "msg:a-missed#0",
        1,
        MailKind.ATTEMPTED,
        point="Loja CTT Avenidas Novas",
        available_from=TODAY + timedelta(days=2),
    )
    assert await checked(hass, "waiting_for_pickup") is False
    freezer.move_to("2026-12-11 10:00:00+00:00")
    assert await checked(hass, "waiting_for_pickup") is False
    freezer.move_to("2026-12-12 00:00:00+00:00")
    assert await checked(hass, "waiting_for_pickup") is True
    freezer.move_to("2026-12-13 10:00:00+00:00")
    assert await checked(hass, "waiting_for_pickup") is True

    read(engine, "msg:b#0", 5, merchant="Loja Dois", number="RR555555555PT")
    read(
        engine,
        "msg:b-missed#0",
        1,
        MailKind.ATTEMPTED,
        merchant="Loja Dois",
        number="RR555555555PT",
        point="Loja CTT Saldanha",
    )
    assert await checked(hass, "waiting_for_pickup", shop="Loja Dois") is True


async def test_a_second_missed_delivery_taken_to_a_point_is_ready_for_pickup(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """A first missed delivery not taken to a point, then a second taken to
    one: ready for pickup there, though the status stays a missed delivery.
    Once: the ready notice for that point doesn't fire it again.
    """
    await automation(hass, "ready_for_pickup")
    read(engine, "msg:a#0", 30)
    read(engine, "msg:a-missed#0", 26, MailKind.ATTEMPTED, eta=Eta(TODAY, TODAY))
    await hass.async_block_till_done()
    assert runs(service_calls) == []

    parcel = read(
        engine,
        "msg:a-missed-2#0",
        1,
        MailKind.ATTEMPTED,
        point="Loja CTT Avenidas Novas",
    )
    await hass.async_block_till_done()
    assert parcel.state.next_attempt is None
    assert [(run["parcel_id"], run["pickup_point"]) for run in runs(service_calls)] == [
        (parcel.id, "Loja CTT Avenidas Novas")
    ]

    read(
        engine,
        "msg:a-ready#0",
        0.5,
        MailKind.READY_FOR_PICKUP,
        point="Loja CTT Avenidas Novas",
    )
    await hass.async_block_till_done()
    assert len(runs(service_calls)) == 1

    # Read more than a day late, it isn't news.
    read(engine, "msg:b#0", 60, number=OTHER)
    read(engine, "msg:b-missed#0", 50, MailKind.ATTEMPTED, number=OTHER)
    read(
        engine,
        "msg:b-missed-2#0",
        30,
        MailKind.ATTEMPTED,
        number=OTHER,
        point="Loja CTT Saldanha",
    )
    await hass.async_block_till_done()
    assert len(runs(service_calls)) == 1


async def restart(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, down: str, up: str
) -> ParcelsEngine:
    """Stop Parcels at ``down`` and start it again at ``up``; return its engine."""
    hub = hass.config_entries.async_entries(DOMAIN)[0]
    freezer.move_to(down)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(hub.entry_id)
    await hass.async_block_till_done()
    freezer.move_to(up)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(hub.entry_id)
    await hass.async_block_till_done()
    engine = get_engine(hass)
    assert engine is not None
    return engine


def missed_until_tomorrow(engine: ParcelsEngine) -> Parcel:
    """Read CTT's missed delivery, collectable at its point from tomorrow."""
    read(engine, "msg:a#0", 5)
    return read(
        engine,
        "msg:a-missed#0",
        1,
        MailKind.ATTEMPTED,
        point=POINT,
        available_from=TODAY + timedelta(days=1),
    )


async def test_a_day_to_collect_from_that_came_while_down_is_told_at_the_start(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """Down at the start time it could be collected from, it's told as
    Home Assistant starts at 08:30, once: CTT's ready notice at 09:00 isn't
    news again, nor is a restart.
    """
    await automation(hass, "ready_for_pickup")
    parcel = missed_until_tomorrow(engine)
    await hass.async_block_till_done()
    assert runs(service_calls) == []

    engine = await restart(
        hass, freezer, "2026-12-11 07:00:00+00:00", "2026-12-11 08:30:00+00:00"
    )
    assert [(run["parcel_id"], run["pickup_point"]) for run in runs(service_calls)] == [
        (parcel.id, POINT)
    ]

    freezer.move_to("2026-12-11 09:00:00+00:00")
    read(engine, "msg:a-ready#0", 0, MailKind.READY_FOR_PICKUP, point=POINT)
    await hass.async_block_till_done()
    await restart(
        hass, freezer, "2026-12-11 09:10:00+00:00", "2026-12-11 09:20:00+00:00"
    )
    assert len(runs(service_calls)) == 1


async def test_a_day_to_collect_from_waits_for_home_assistant_to_run(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """Home Assistant itself starting at 08:30: told once it runs, when
    automations listen, not while it starts.
    """
    await automation(hass, "ready_for_pickup")
    missed_until_tomorrow(engine)
    hass.set_state(CoreState.starting)
    engine = await restart(
        hass, freezer, "2026-12-11 07:00:00+00:00", "2026-12-11 08:30:00+00:00"
    )
    engine.async_changed()
    await hass.async_block_till_done()
    assert runs(service_calls) == []

    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert len(runs(service_calls)) == 1


async def test_a_day_to_collect_from_told_isnt_told_again_after_a_restart(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """Told at 08:00 as it came, a restart at 08:30 doesn't tell it again."""
    await automation(hass, "ready_for_pickup")
    missed_until_tomorrow(engine)
    freezer.move_to("2026-12-11 08:00:01+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(runs(service_calls)) == 1

    await restart(
        hass, freezer, "2026-12-11 08:20:00+00:00", "2026-12-11 08:30:00+00:00"
    )
    assert len(runs(service_calls)) == 1


async def test_a_restart_before_the_day_tells_it_at_the_start_time(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """Down overnight, up at 07:00: told at 08:00, once."""
    await automation(hass, "ready_for_pickup")
    missed_until_tomorrow(engine)
    await restart(
        hass, freezer, "2026-12-10 22:00:00+00:00", "2026-12-11 07:00:00+00:00"
    )
    assert runs(service_calls) == []
    freezer.move_to("2026-12-11 08:00:01+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    freezer.move_to("2026-12-11 12:00:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(runs(service_calls)) == 1


async def test_a_day_to_collect_from_a_day_late_is_quiet_but_the_ready_notice_isnt(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """Up again more than a day after it could be collected from: not told,
    as news that old isn't; CTT's ready notice for the point then is.
    """
    await automation(hass, "ready_for_pickup")
    parcel = missed_until_tomorrow(engine)
    engine = await restart(
        hass, freezer, "2026-12-11 07:00:00+00:00", "2026-12-12 09:00:00+00:00"
    )
    assert runs(service_calls) == []

    read(engine, "msg:a-ready#0", 0, MailKind.READY_FOR_PICKUP, point=POINT)
    await hass.async_block_till_done()
    assert [(run["parcel_id"], run["status"]) for run in runs(service_calls)] == [
        (parcel.id, "ready_for_pickup")
    ]


async def test_the_ready_notice_comes_before_the_day(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """Collectable from tomorrow, but the carrier's ready notice comes first:
    ready for pickup then, and not again the next morning.
    """
    await automation(hass, "ready_for_pickup")
    read(engine, "msg:a#0", 5)
    parcel = read(
        engine,
        "msg:a-missed#0",
        2,
        MailKind.ATTEMPTED,
        point="Loja CTT Avenidas Novas",
        available_from=TODAY + timedelta(days=1),
    )
    await hass.async_block_till_done()
    assert runs(service_calls) == []

    read(
        engine,
        "msg:a-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        point="Loja CTT Avenidas Novas",
    )
    await hass.async_block_till_done()
    assert [(run["parcel_id"], run["status"]) for run in runs(service_calls)] == [
        (parcel.id, "ready_for_pickup")
    ]

    freezer.move_to("2026-12-11 08:00:01+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(runs(service_calls)) == 1


async def test_a_parcel_late_at_midnight_needs_attention_once(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """Expected today and not delivered, it's late after midnight: once.

    The keys told are kept, so a restart doesn't tell it again.
    """
    await automation(hass, "needs_attention")
    parcel = read(engine, "msg:shipped#0", 5, eta=Eta(TODAY, TODAY))
    await settle(hass, freezer)
    assert runs(service_calls) == []

    freezer.move_to("2026-12-11 00:00:06+00:00")
    async_fire_time_changed(hass)
    await settle(hass, freezer)
    [run] = runs(service_calls)
    assert (run["parcel_id"], run["reason"]) == (parcel.id, "late")
    assert run["description"] == "Loja Exemplo parcel needing attention (late)"
    assert engine.data.engine[ATTENTION_KEY] == {parcel.id: ["late:2026-12-10"]}

    engine.async_changed()
    await settle(hass, freezer)
    assert len(runs(service_calls)) == 1


async def test_a_missed_delivery_isnt_late_news_after_midnight(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """A delivery missed on its day is a problem, told at once. After
    midnight it's late, as its own notification told the phones: the
    alerts don't tell it again, and neither does the trigger.
    """
    await automation(hass, "needs_attention")
    read(engine, "msg:a#0", 5, eta=Eta(TODAY, TODAY))
    read(engine, "msg:a-missed#0", 1, MailKind.ATTEMPTED)
    await settle(hass, freezer)
    assert [run["reason"] for run in runs(service_calls)] == ["problem"]

    freezer.move_to("2026-12-11 00:00:06+00:00")
    async_fire_time_changed(hass)
    await settle(hass, freezer)
    assert [run["reason"] for run in runs(service_calls)] == ["problem"]


async def test_a_window_is_news_only_when_seen_before_it_ended(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """A window first seen once it had ended isn't news, as for the alerts:
    that parcel is late news after midnight. One seen before is news, once;
    after midnight its parcel isn't late news: the window told it.
    """
    await automation(hass, "needs_attention")
    first = read(
        engine,
        "msg:a#0",
        3,
        eta=Eta(
            TODAY,
            TODAY,
            window_start=dt_util.parse_time("08:00"),
            window_end=dt_util.parse_time("09:00"),
        ),
    )
    later = read(
        engine,
        "msg:b#0",
        1,
        number=OTHER,
        eta=Eta(
            TODAY,
            TODAY,
            window_start=dt_util.parse_time("12:00"),
            window_end=dt_util.parse_time("13:00"),
        ),
    )
    await settle(hass, freezer)
    assert runs(service_calls) == []

    freezer.move_to("2026-12-10 13:31:00+00:00")
    async_fire_time_changed(hass)
    await settle(hass, freezer)
    told = [(run["parcel_id"], run["reason"]) for run in runs(service_calls)]
    assert told == [(later.id, "window_missed")]

    freezer.move_to("2026-12-11 00:00:06+00:00")
    async_fire_time_changed(hass)
    await settle(hass, freezer)
    assert [(run["parcel_id"], run["reason"]) for run in runs(service_calls)] == [
        *told,
        (first.id, "late"),
    ]


async def test_an_update_tells_no_concern_that_was_there(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    service_calls: list[ServiceCall],
    freezer: FrozenDateTimeFactory,
) -> None:
    """On the first start of this release, the parcels late already are noted."""
    add_hub(hass)
    engine = await async_setup_parcels(hass)
    await automation(hass, "needs_attention")
    parcel = read(
        engine,
        "msg:shipped#0",
        30,
        eta=Eta(TODAY - timedelta(days=1), TODAY - timedelta(days=1)),
    )
    engine.data.engine.pop(ATTENTION_KEY, None)
    await settle(hass, freezer)

    assert runs(service_calls) == []
    assert engine.data.engine[ATTENTION_KEY] == {parcel.id: ["late:2026-12-09"]}


async def settle(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Let the attention's debouncer run (10 s)."""
    await hass.async_block_till_done()
    freezer.tick(timedelta(seconds=11))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


@pytest.mark.parametrize(
    ("options", "matched"),
    [
        ({}, ["ctt-shop", "dpd-other", "private-alex", "nobody"]),
        ({"person": [ALEX]}, ["ctt-shop", "private-alex", "nobody"]),
        ({"person": SAM}, ["dpd-other", "nobody"]),
        ({"shop": ["loja exemplo"]}, ["ctt-shop"]),
        ({"shop": "Lojá  EXEMPLO"}, ["ctt-shop"]),
        ({"shop": "Private Shop"}, []),
        ({"carrier": ["dpd"]}, ["dpd-other"]),
        ({"carrier": "ctt", "person": ALEX}, ["ctt-shop", "private-alex"]),
    ],
)
async def test_options_choose_the_parcels(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    options: dict[str, Any],
    matched: list[str],
) -> None:
    """Person: theirs or no one's, a private parcel only its owners'.

    Shop: by name, never a private parcel. Carrier: its carrier.
    """
    await automation(hass, {"trigger": "delivered", "options": options})
    names = {
        "ctt-shop": read(engine, "msg:a#0", 1, MailKind.DELIVERED, owner=ALEX),
        "dpd-other": read(
            engine,
            "msg:b#0",
            1,
            MailKind.DELIVERED,
            owner=SAM,
            carrier="dpd",
            number="05222222222222",
            merchant="Other Shop",
        ),
        "private-alex": read(
            engine,
            "msg:c#0",
            1,
            MailKind.DELIVERED,
            owner=ALEX,
            private=True,
            number=OTHER,
            merchant="Private Shop",
        ),
        "nobody": read(
            engine,
            "msg:d#0",
            1,
            MailKind.DELIVERED,
            owner=None,
            carrier="ups",
            number="1Z999AA10123456784",
            merchant="Shared Shop",
        ),
    }
    await hass.async_block_till_done()

    ids = {parcel.id: name for name, parcel in names.items()}
    assert sorted(ids[run["parcel_id"]] for run in runs(service_calls)) == sorted(
        matched
    )


async def test_a_shop_is_its_domain_or_a_marketplace_seller(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """As muting compares shops: "amazon.es" is Amazon, and a marketplace
    seller is the parcel's shop too.
    """
    await automation(
        hass,
        {"trigger": "delivered", "options": {"shop": ["amazon.es", "Loja Vendedora"]}},
    )
    amazon = read(engine, "msg:a#0", 1, MailKind.DELIVERED, merchant="Amazon")
    sold = read(
        engine,
        "msg:b#0",
        1,
        MailKind.DELIVERED,
        merchant="Marketplace Exemplo",
        seller="Loja Vendedora",
        number=OTHER,
    )
    read(
        engine,
        "msg:c#0",
        1,
        MailKind.DELIVERED,
        merchant="Other Shop",
        number="RR555555555PT",
    )
    await hass.async_block_till_done()

    assert sorted(run["parcel_id"] for run in runs(service_calls)) == sorted(
        [amazon.id, sold.id]
    )


async def test_a_private_parcel_says_neither_shop_nor_number(
    hass: HomeAssistant, engine: ParcelsEngine, service_calls: list[ServiceCall]
) -> None:
    """Its trigger names no shop, in the payload or the description."""
    await automation(hass, "out_for_delivery", "pay_customs")
    read(engine, "msg:a#0", 3, private=True, owner=ALEX)
    read(engine, "msg:b#0", 2, MailKind.OUT_FOR_DELIVERY, private=True, owner=ALEX)
    read(
        engine,
        "msg:c#0",
        1,
        MailKind.CUSTOMS,
        private=True,
        owner=ALEX,
        customs=CustomsDue(payment=True, amount="6.75", currency="EUR"),
    )
    await hass.async_block_till_done()

    out, asked = runs(service_calls)
    for run in (out, asked):
        assert run["private"] is True
        assert not {"merchant", "tracking_number", "amount"} & run.keys()
        assert SHOP not in json.dumps(run)
        assert NUMBER not in json.dumps(run)
    assert out["description"] == "parcel out for delivery"
    assert asked["description"] == "parcel held at customs: payment asked"


@pytest.mark.parametrize(
    ("reasons", "told"),
    [([], True), (["problem", "late"], True), (["late"], False), ("problem", True)],
)
async def test_needs_attention_for_the_reasons_chosen(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    service_calls: list[ServiceCall],
    reasons: Any,
    told: bool,
) -> None:
    """The reason option keeps the reasons chosen; none means any."""
    await automation(
        hass, {"trigger": "needs_attention", "options": {"reason": reasons}}
    )
    read(engine, "msg:shipped#0", 5)
    read(
        engine,
        "msg:problem#0",
        1,
        MailKind.IN_TRANSIT,
        status=ParcelStatus.EXCEPTION,
        source=Source.SEVENTEENTRACK,
    )
    await hass.async_block_till_done()

    assert len(runs(service_calls)) == int(told)


@pytest.mark.parametrize(
    ("trigger", "options"),
    [
        ("delivered", {"person": "light.kitchen"}),
        ("delivered", {"carrier": "pigeon"}),
        ("delivered", {"shop": ""}),
        ("delivered", {"shop": ["Loja Exemplo", "."]}),
        ("delivered", {"reason": "late"}),
        ("delivered", {"colour": "blue"}),
        ("needs_attention", {"reason": "bored"}),
        ("pay_customs", "ctt"),
    ],
)
async def test_bad_options_are_refused(
    hass: HomeAssistant, engine: ParcelsEngine, trigger: str, options: Any
) -> None:
    """Options that aren't Parcels' fail validation."""
    with pytest.raises(p.Invalid):
        await async_validate_trigger_config(
            hass, [{"platform": f"parcels.{trigger}", "options": options}]
        )


async def test_options_are_optional(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """Every trigger validates without options."""
    for trigger in (
        "out_for_delivery",
        "delivered",
        "ready_for_pickup",
        "delivery_day_changed",
        "needs_attention",
        "pay_customs",
    ):
        [config] = await async_validate_trigger_config(
            hass, [{"platform": f"parcels.{trigger}"}]
        )
        assert config["options"] == {}


async def checked(hass: HomeAssistant, condition: str, **options: Any) -> bool | None:
    """Return what a condition says now."""
    config = await condition_helper.async_validate_condition_config(
        hass, {"condition": f"parcels.{condition}", "options": options}
    )
    checker = await condition_helper.async_from_config(hass, config)
    try:
        return checker.async_check()
    finally:
        checker.async_unload()


async def test_conditions_hold_while_a_parcel_does(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """Expected today, waiting for pickup and customs to pay, with options."""
    assert not await checked(hass, "expected_today")
    read(engine, "msg:a#0", 2, eta=Eta(TODAY, TODAY), owner=ALEX)
    assert await checked(hass, "expected_today")
    assert await checked(hass, "expected_today", person=ALEX)
    assert not await checked(hass, "expected_today", person=SAM)
    assert await checked(hass, "expected_today", shop=SHOP)
    assert not await checked(hass, "expected_today", carrier="dpd")

    assert not await checked(hass, "waiting_for_pickup")
    read(
        engine,
        "msg:b#0",
        1,
        MailKind.READY_FOR_PICKUP,
        number=OTHER,
        merchant="Pickup Shop",
        private=True,
        owner=SAM,
    )
    assert await checked(hass, "waiting_for_pickup")
    assert await checked(hass, "waiting_for_pickup", person=SAM)
    assert not await checked(hass, "waiting_for_pickup", person=ALEX)
    assert not await checked(hass, "waiting_for_pickup", shop="Pickup Shop")

    assert not await checked(hass, "customs_to_pay")
    read(engine, "msg:c#0", 1, MailKind.CUSTOMS, customs=CustomsDue())
    assert not await checked(hass, "customs_to_pay")
    read(engine, "msg:d#0", 0.5, MailKind.CUSTOMS, customs=CustomsDue(payment=True))
    assert await checked(hass, "customs_to_pay")


async def test_conditions_without_the_hub_hold_nothing(hass: HomeAssistant) -> None:
    """Unloaded, no parcel holds."""
    entry = add_hub(hass)
    await async_setup_parcels(hass)
    config = await condition_helper.async_validate_condition_config(
        hass, {"condition": "parcels.expected_today"}
    )
    checker = await condition_helper.async_from_config(hass, config)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert checker.async_check() is False
    checker.async_unload()


def test_every_trigger_and_condition_is_named() -> None:
    """The editor shows names, descriptions and icons, never raw keys.

    Every trigger and condition in triggers.yaml and conditions.yaml, and
    each of their fields, has a name and a description in en.json, and an
    icon in icons.json; so do the reasons' options.
    """
    strings = json.loads((PARCELS / "translations" / "en.json").read_text())
    icons = json.loads((PARCELS / "icons.json").read_text())
    for kind, item in (("triggers", "trigger"), ("conditions", "condition")):
        described = load_yaml(PARCELS / f"{kind}.yaml")
        keys = [key for key in described if not key.startswith(".")]
        assert keys
        for key in keys:
            names = strings[kind][key]
            assert names["name"]
            assert names["description"]
            assert icons[kind][key][item].startswith("mdi:")
            for field in (described[key] or {}).get("fields", {}):
                assert names["fields"][field]["name"]
                assert names["fields"][field]["description"]
        assert set(strings[kind]) == set(keys)
    reasons = load_yaml(PARCELS / "triggers.yaml")["needs_attention"]["fields"][
        "reason"
    ]["selector"]["select"]["options"]
    assert set(strings["selector"]["attention_reason"]["options"]) == set(reasons)
