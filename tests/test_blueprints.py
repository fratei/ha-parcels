"""Parcels' blueprints (blueprints/automation/parcels), run as automations.

Each validates against Home Assistant's blueprint schema; an automation
made from it, with test inputs, speaks on the speakers and writes to the
phones what its news says, and never what's private: item names, tracking
numbers, codes, or a private parcel's shop or point.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
import dataclasses
from datetime import date, timedelta
from pathlib import Path
import shutil
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint.models import Blueprint
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from homeassistant.util.yaml import load_yaml
import pytest
from pytest_homeassistant.common import async_fire_time_changed, async_mock_service

from custom_components.parcels.const import MailKind
from custom_components.parcels.dedup import apply_contribution
from custom_components.parcels.engine import ParcelsEngine, get_engine
from custom_components.parcels.models import Parcel
from custom_components.parcels.parsers.base import Eta

from .common import (
    BARE_VOICES,
    CLOUD_VOICES,
    PIPER_VOICES,
    add_hub,
    async_add_voice_engines,
    async_setup_parcels,
)
from .factories import contribution

BLUEPRINTS = Path(__file__).parents[1] / "blueprints" / "automation" / "parcels"
NAMES = (
    "announce_deliveries",
    "away_pickup_reminder",
    "morning_digest",
    "pickup_and_delivery_day",
)
# Thursday 10 December 2026, 10:00 in Lisbon.
NOW = "2026-12-10 10:00:00+00:00"
TODAY = date(2026, 12, 10)
SHOP = "Loja Exemplo"
SECRET_SHOP = "Loja Secreta"
NUMBER = "RR482915732PT"
SECRET_NUMBER = "RR123456785PT"
ITEM = "Lumen desk lamp"
ALEX = "person.alex"
SAM = "person.sam"
ENGINE = "tts.piper"
SPEAKERS = ["media_player.kitchen", "media_player.living_room"]
PHONE = "notify.alex_phone"
COUNTER = "Loja CTT Exemplo, Rua Exemplo 1, 1000-001 Lisboa"


@pytest.fixture
def hass_config_dir(hass_tmp_config_dir: str) -> str:
    """Use a temporary configuration folder, to put the blueprints in."""
    return hass_tmp_config_dir


@pytest.fixture(autouse=True)
def blueprints(hass_config_dir: str) -> None:
    """Put Parcels' blueprints where Home Assistant reads them."""
    target = Path(hass_config_dir, "blueprints", "automation", "parcels")
    target.mkdir(parents=True, exist_ok=True)
    for path in BLUEPRINTS.glob("*.yaml"):
        shutil.copy(path, target)


@pytest.fixture(autouse=True)
async def lisbon(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Run the tests on 10 December 2026, in Lisbon, with someone home."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Lisbon")
    hass.states.async_set("zone.home", "1")


@pytest.fixture(autouse=True)
async def stop_automations(hass: HomeAssistant) -> AsyncIterator[None]:
    """Turn the automations off at the end: a time trigger keeps a timer."""
    yield
    if hass.services.has_service("automation", "turn_off"):
        await hass.services.async_call(
            "automation", "turn_off", {"entity_id": "all"}, blocking=True
        )


@pytest.fixture
async def engine(hass: HomeAssistant) -> ParcelsEngine:
    """Return the engine of a loaded hub."""
    add_hub(hass)
    return await async_setup_parcels(hass)


@pytest.fixture
def spoken(hass: HomeAssistant) -> list[ServiceCall]:
    """Return the tts.speak calls."""
    return async_mock_service(hass, "tts", "speak")


@pytest.fixture
def written(hass: HomeAssistant) -> list[ServiceCall]:
    """Return the notify.send_message calls."""
    return async_mock_service(hass, "notify", "send_message")


async def use(hass: HomeAssistant, *automations: tuple[str, dict[str, Any]]) -> None:
    """Add an automation per blueprint and its inputs."""
    configs = [
        {"use_blueprint": {"path": f"parcels/{name}.yaml", "input": inputs}}
        for name, inputs in automations
    ]
    assert await async_setup_component(hass, "automation", {"automation": configs})
    await hass.async_block_till_done()
    assert len(hass.states.async_entity_ids("automation")) == len(configs)
    for entity_id in hass.states.async_entity_ids("automation"):
        assert hass.states.get(entity_id).state == "on", entity_id


def read(
    engine: ParcelsEngine,
    origin_id: str,
    hours: float,
    kind: MailKind = MailKind.SHIPPED,
    *,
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
    details.setdefault("items", [ITEM])
    details.setdefault("owner", ALEX)
    mail = contribution(
        origin_id, kind=kind, time=now - timedelta(hours=hours), **details
    )
    if collect_by is not None or available_from is not None:
        event = dataclasses.replace(
            mail.events[0], collect_by=collect_by, available_from=available_from
        )
        mail = dataclasses.replace(mail, events=[event])
    if point is not None:
        mail = dataclasses.replace(
            mail, origin=dataclasses.replace(mail.origin, pickup_point=point)
        )
    apply_contribution(engine.data, mail, now)
    engine.async_changed()
    return next(p for p in engine.data.parcels.values() if origin_id in p.origins)


def secret(
    engine: ParcelsEngine, origin_id: str, hours: float, *args: Any, **details: Any
) -> Parcel:
    """Read an e-mail about Alex's private parcel."""
    return read(
        engine,
        origin_id,
        hours,
        *args,
        merchant=SECRET_SHOP,
        number=SECRET_NUMBER,
        private=True,
        **details,
    )


def said(calls: list[ServiceCall]) -> list[str]:
    """Return the messages of some calls."""
    return [call.data["message"] for call in calls]


def assert_nothing_private(*calls: list[ServiceCall]) -> None:
    """Assert no call says an item, a number, a code or a private shop."""
    text = repr([call.data for group in calls for call in group])
    for word in (ITEM, NUMBER, SECRET_NUMBER, SECRET_SHOP, "Secreta", "1234"):
        assert word not in text


def test_the_four_blueprints_ship() -> None:
    """The README's import links point at these four, and no other."""
    assert sorted(path.stem for path in BLUEPRINTS.glob("*.yaml")) == sorted(NAMES)


@pytest.mark.parametrize("name", NAMES)
async def test_each_blueprint_is_valid(hass: HomeAssistant, name: str) -> None:
    """Home Assistant's blueprint schema takes it: sections, inputs, version.

    No source_url: Home Assistant sets it to the address it's imported from.
    """
    path = BLUEPRINTS / f"{name}.yaml"
    data = await hass.async_add_executor_job(load_yaml, str(path))
    blueprint = Blueprint(
        data,
        path=path.name,
        expected_domain="automation",
        schema=AUTOMATION_BLUEPRINT_SCHEMA,
    )
    assert blueprint.validate() is None
    metadata = blueprint.metadata
    assert metadata["homeassistant"] == {"min_version": "2026.11.0"}
    assert "source_url" not in metadata
    assert metadata["name"].startswith("Parcels: ")
    for key, value in blueprint.inputs.items():
        assert value.get("name"), key


async def test_the_digest_says_todays_parcels(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    spoken: list[ServiceCall],
    written: list[ServiceCall],
) -> None:
    """At its time, today's deliveries in the language chosen, on the
    speakers, in the engine's own code for it, and the phones: names only,
    the private parcel only counted for its owner.
    """
    await async_add_voice_engines(hass, {ENGINE: PIPER_VOICES})
    read(engine, "msg:a#0", 5, eta=Eta(TODAY, TODAY))
    secret(engine, "msg:b#0", 5, eta=Eta(TODAY, TODAY))
    read(
        engine,
        "msg:c#0",
        5,
        merchant="Other Shop",
        number="RR555555555PT",
        eta=Eta(TODAY + timedelta(days=1), TODAY + timedelta(days=1)),
    )
    await use(
        hass,
        (
            "morning_digest",
            {
                "time": "10:30:00",
                "language": "pt",
                "tts_engine": ENGINE,
                "speakers": SPEAKERS,
                "phones": [PHONE],
            },
        ),
        (
            "morning_digest",
            {"time": "10:45:00", "people": [ALEX], "phones": [PHONE]},
        ),
    )

    freezer.move_to("2026-12-10 10:30:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    [speak] = spoken
    assert speak.data == {
        "entity_id": [ENGINE],
        "media_player_entity_id": SPEAKERS,
        "message": "Previstas para hoje: Loja Exemplo.",
        "language": "pt_PT",
    }
    [write] = written
    assert write.data == {
        "entity_id": [PHONE],
        "title": "Parcels",
        "message": "Previstas para hoje: Loja Exemplo.",
    }

    freezer.move_to("2026-12-10 10:45:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert len(spoken) == 1
    assert said(written)[1] == "Expected today: Loja Exemplo and 1 private parcel."
    assert_nothing_private(spoken, written)


@pytest.mark.parametrize(
    ("languages", "chosen", "voice"),
    [
        (CLOUD_VOICES, "pt", "pt-PT"),
        (CLOUD_VOICES, "en", "en-US"),
        (CLOUD_VOICES, "", "en-US"),
        (PIPER_VOICES, "de", "de_DE"),
        (BARE_VOICES, "pt", "pt"),
        (["en_US"], "pt", None),
    ],
)
async def test_the_digest_speaks_with_the_engines_code_or_its_default_voice(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    spoken: list[ServiceCall],
    languages: list[str],
    chosen: str,
    voice: str | None,
) -> None:
    """Home Assistant Cloud and Piper list their languages with regions,
    which tts.speak needs: the digest passes the engine's own code for its
    language, Home Assistant's without a choice, or none when the engine
    doesn't speak it, which then speaks in its default voice.
    """
    hass.config.country = "PT"
    await async_add_voice_engines(hass, {ENGINE: languages})
    read(engine, "msg:a#0", 5, eta=Eta(TODAY, TODAY))
    await use(
        hass,
        (
            "morning_digest",
            {
                "time": "10:30:00",
                "language": chosen,
                "tts_engine": ENGINE,
                "speakers": SPEAKERS,
            },
        ),
    )
    freezer.move_to("2026-12-10 10:30:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    [speak] = spoken
    assert speak.data.get("language") == voice
    assert speak.data["message"]


async def test_the_digest_waits_for_a_parcel_and_someone_home(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    spoken: list[ServiceCall],
    written: list[ServiceCall],
) -> None:
    """Only another's private parcel expected today: it isn't said, so
    nothing is. With no one home, the phones only.
    """
    secret(engine, "msg:b#0", 5, eta=Eta(TODAY, TODAY), owner=SAM)
    inputs = {"tts_engine": ENGINE, "speakers": SPEAKERS, "phones": [PHONE]}
    await use(
        hass,
        ("morning_digest", {**inputs, "time": "10:30:00"}),
        ("morning_digest", {**inputs, "time": "10:45:00"}),
    )
    freezer.move_to("2026-12-10 10:30:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert (spoken, written) == ([], [])

    read(engine, "msg:a#0", 5, eta=Eta(TODAY, TODAY))
    hass.states.async_set("zone.home", "0")
    freezer.move_to("2026-12-10 10:45:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert spoken == []
    assert said(written) == ["Expected today: Loja Exemplo."]


async def test_the_announcement_names_the_shop(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    spoken: list[ServiceCall],
) -> None:
    """Out for delivery, then delivered: the shop, else the carrier.

    A private parcel is left out by default; when chosen, it's "a private
    parcel". Item names, numbers and its shop are never said.
    """
    inputs = {"tts_engine": ENGINE, "speakers": SPEAKERS}
    await use(
        hass,
        ("announce_deliveries", inputs),
        (
            "announce_deliveries",
            {
                **inputs,
                "private_parcels": True,
                "delivered": False,
                "out_message": "A caminho: {{ parcel }}.",
            },
        ),
    )
    read(engine, "msg:a#0", 5)
    read(engine, "msg:a-out#0", 1, MailKind.OUT_FOR_DELIVERY)
    read(engine, "msg:a-done#0", 0.5, MailKind.DELIVERED)
    read(engine, "msg:c#0", 5, merchant=None, carrier="dpd", number="05222222222222")
    read(
        engine,
        "msg:c-out#0",
        1,
        MailKind.OUT_FOR_DELIVERY,
        merchant=None,
        carrier="dpd",
        number="05222222222222",
    )
    secret(engine, "msg:b#0", 5)
    secret(engine, "msg:b-out#0", 1, MailKind.OUT_FOR_DELIVERY)
    await hass.async_block_till_done()

    assert sorted(said(spoken)) == sorted(
        [
            "Out for delivery: Loja Exemplo.",
            "A caminho: Loja Exemplo.",
            "Delivered: Loja Exemplo.",
            "Out for delivery: DPD.",
            "A caminho: DPD.",
            "A caminho: a private parcel.",
        ]
    )
    assert {tuple(call.data["media_player_entity_id"]) for call in spoken} == {
        tuple(SPEAKERS)
    }
    assert_nothing_private(spoken)


@pytest.mark.parametrize(
    ("now", "home"),
    [
        ("2026-12-10 21:30:00+00:00", "1"),
        ("2026-12-10 07:30:00+00:00", "2"),
        (NOW, "0"),
    ],
)
async def test_the_announcement_keeps_its_hours_and_waits_for_someone(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    spoken: list[ServiceCall],
    now: str,
    home: str,
) -> None:
    """From 08:00 to 21:00, and only with someone home."""
    await use(
        hass, ("announce_deliveries", {"tts_engine": ENGINE, "speakers": SPEAKERS})
    )
    freezer.move_to(now)
    hass.states.async_set("zone.home", home)
    read(engine, "msg:a#0", 5)
    read(engine, "msg:a-out#0", 1, MailKind.OUT_FOR_DELIVERY)
    await hass.async_block_till_done()

    assert spoken == []


async def test_a_pickup_says_where_and_until_when(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    spoken: list[ServiceCall],
    written: list[ServiceCall],
) -> None:
    """Ready for pickup: the point and its last day, typical or the e-mail's;
    a new delivery day with its window. On speakers and phones.
    """
    await use(
        hass,
        (
            "pickup_and_delivery_day",
            {
                "tts_engine": ENGINE,
                "speakers": SPEAKERS,
                "phones": [PHONE],
                "private_parcels": True,
            },
        ),
    )
    read(engine, "msg:a#0", 5)
    read(engine, "msg:a-ready#0", 1, MailKind.READY_FOR_PICKUP, point=COUNTER)
    read(engine, "msg:c#0", 5, merchant="Other Shop", number="RR555555555PT")
    read(
        engine,
        "msg:c-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        merchant="Other Shop",
        number="RR555555555PT",
        point="Cacifo Locky Exemplo",
        collect_by=TODAY + timedelta(days=1),
    )
    secret(engine, "msg:b#0", 5)
    secret(
        engine,
        "msg:b-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        point="Loja Secreta, Rua 2",
    )
    monday = date(2026, 12, 14)
    read(
        engine,
        "msg:d#0",
        5,
        merchant="Fnac",
        number="RR666666666PT",
        eta=Eta(TODAY + timedelta(days=1), TODAY + timedelta(days=1)),
    )
    read(
        engine,
        "msg:d-moved#0",
        1,
        MailKind.IN_TRANSIT,
        merchant="Fnac",
        number="RR666666666PT",
        eta=Eta(
            monday,
            monday,
            window_start=dt_util.parse_time("14:00"),
            window_end=dt_util.parse_time("18:00"),
        ),
    )
    await hass.async_block_till_done()

    expected = [
        "Ready for pickup: Loja Exemplo at Loja CTT Exemplo, until Friday 18 December (typical).",
        "Ready for pickup: Other Shop at Cacifo Locky Exemplo, until tomorrow.",
        "Ready for pickup: a private parcel.",
        "Now expected Monday 14 December: Fnac (14:00 to 18:00).",
    ]
    assert sorted(said(spoken)) == sorted(expected)
    assert sorted(said(written)) == sorted(expected)
    assert {call.data["title"] for call in written} == {"Parcels"}
    assert_nothing_private(spoken, written)


async def test_a_new_day_is_said_only_for_a_parcel_on_its_way(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    spoken: list[ServiceCall],
    written: list[ServiceCall],
) -> None:
    """A parcel that reaches a pickup point, also after a missed delivery, or
    goes out for delivery with a window, has no new day to say: only that
    it's ready for pickup, where and until when.
    """
    await use(
        hass,
        (
            "pickup_and_delivery_day",
            {"tts_engine": ENGINE, "speakers": SPEAKERS, "phones": [PHONE]},
        ),
    )
    tomorrow = Eta(TODAY + timedelta(days=1), TODAY + timedelta(days=1))
    read(engine, "msg:a#0", 5, eta=tomorrow)
    read(
        engine,
        "msg:a-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        point="Cacifo CTT Saldanha",
        eta=Eta(TODAY, date(2026, 12, 15)),
        collect_by=date(2026, 12, 15),
    )
    read(
        engine, "msg:b#0", 5, merchant="Loja Oito", number="RR555555555PT", eta=tomorrow
    )
    read(
        engine,
        "msg:b-out#0",
        1,
        MailKind.OUT_FOR_DELIVERY,
        merchant="Loja Oito",
        number="RR555555555PT",
        eta=Eta(
            TODAY,
            TODAY,
            window_start=dt_util.parse_time("18:00"),
            window_end=dt_util.parse_time("19:00"),
        ),
    )
    read(
        engine,
        "msg:c#0",
        5,
        merchant="Loja Aviso",
        number="RR666666666PT",
        eta=Eta(TODAY, TODAY),
    )
    read(
        engine,
        "msg:c-missed#0",
        1,
        MailKind.ATTEMPTED,
        merchant="Loja Aviso",
        number="RR666666666PT",
        point="Loja CTT Avenidas Novas, Rua Exemplo 1",
    )
    await hass.async_block_till_done()

    expected = [
        "Ready for pickup: Loja Exemplo at Cacifo CTT Saldanha, until Tuesday 15 December.",
        "Ready for pickup: Loja Aviso at Loja CTT Avenidas Novas, until Friday 18 December (typical).",
    ]
    assert sorted(said(written)) == sorted(expected)
    assert sorted(said(spoken)) == sorted(expected)


async def test_a_speaker_that_fails_keeps_nothing_from_the_phones(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    written: list[ServiceCall],
) -> None:
    """The phones hear first: a speaker that can't be reached, as an
    unreachable Sonos, stops nothing.
    """
    failed = async_mock_service(
        hass, "tts", "speak", raise_exception=HomeAssistantError("unreachable")
    )
    inputs = {"tts_engine": ENGINE, "speakers": SPEAKERS, "phones": [PHONE]}
    await use(
        hass,
        ("morning_digest", {**inputs, "time": "10:30:00"}),
        ("pickup_and_delivery_day", inputs),
    )
    read(engine, "msg:a#0", 5, eta=Eta(TODAY, TODAY))
    read(engine, "msg:c#0", 5, merchant="Other Shop", number="RR555555555PT")
    read(
        engine,
        "msg:c-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        merchant="Other Shop",
        number="RR555555555PT",
        point=COUNTER,
    )
    await hass.async_block_till_done()
    freezer.move_to("2026-12-10 10:30:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert len(failed) == 2
    assert sorted(said(written)) == [
        "Expected today: Loja Exemplo. Waiting for pickup: Other Shop at Loja CTT"
        " Exemplo.",
        "Ready for pickup: Other Shop at Loja CTT Exemplo, until Friday 18 December"
        " (typical).",
    ]


async def test_a_pickup_out_of_hours_goes_to_phones_only(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    spoken: list[ServiceCall],
    written: list[ServiceCall],
) -> None:
    """Speakers keep their hours; phones always hear. Private parcels are
    left out by default."""
    await use(
        hass,
        (
            "pickup_and_delivery_day",
            {"tts_engine": ENGINE, "speakers": SPEAKERS, "phones": [PHONE]},
        ),
    )
    freezer.move_to("2026-12-10 22:00:00+00:00")
    read(engine, "msg:a#0", 5)
    read(engine, "msg:a-ready#0", 1, MailKind.READY_FOR_PICKUP, point=COUNTER)
    secret(engine, "msg:b#0", 5)
    secret(engine, "msg:b-ready#0", 1, MailKind.READY_FOR_PICKUP, point=COUNTER)
    await hass.async_block_till_done()

    assert spoken == []
    assert said(written) == [
        "Ready for pickup: Loja Exemplo at Loja CTT Exemplo, until Friday 18 December (typical)."
    ]


async def test_leaving_home_reminds_of_what_waits(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    written: list[ServiceCall],
) -> None:
    """Their parcels waiting, with points and last days; their private one
    counted; another's parcel left out. Arriving home reminds of nothing.
    """
    hass.states.async_set(ALEX, "home")
    await use(hass, ("away_pickup_reminder", {"person": ALEX, "phones": [PHONE]}))
    read(engine, "msg:a#0", 5)
    read(engine, "msg:a-ready#0", 1, MailKind.READY_FOR_PICKUP, point=COUNTER)
    secret(engine, "msg:b#0", 5)
    secret(
        engine,
        "msg:b-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        point="Loja Secreta, Rua 2",
    )
    read(engine, "msg:c#0", 5, merchant="Other Shop", number="RR555555555PT", owner=SAM)
    read(
        engine,
        "msg:c-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        merchant="Other Shop",
        number="RR555555555PT",
        owner=SAM,
        point="Cacifo Locky Exemplo",
    )
    await hass.async_block_till_done()
    assert written == []

    hass.states.async_set(ALEX, "not_home")
    await hass.async_block_till_done()
    [write] = written
    assert write.data == {
        "entity_id": [PHONE],
        "title": "Parcels",
        "message": (
            "Waiting for pickup: Loja Exemplo at Loja CTT Exemplo, until Fri 18 Dec"
            " (typical); 1 private parcel."
        ),
    }

    hass.states.async_set(ALEX, "home")
    await hass.async_block_till_done()
    hass.states.async_set(ALEX, "unavailable")
    await hass.async_block_till_done()
    assert len(written) == 1
    assert_nothing_private(written)


async def test_leaving_home_reminds_of_a_missed_delivery_at_a_counter(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    written: list[ServiceCall],
) -> None:
    """A missed delivery the carrier took to a counter waits there too: the
    commonest pickup in Portugal, CTT's notice of a missed delivery.
    """
    hass.states.async_set(ALEX, "home")
    await use(hass, ("away_pickup_reminder", {"person": ALEX, "phones": [PHONE]}))
    read(engine, "msg:a#0", 5, eta=Eta(TODAY, TODAY))
    read(
        engine,
        "msg:a-missed#0",
        1,
        MailKind.ATTEMPTED,
        point="Loja CTT Avenidas Novas, Rua Exemplo 1",
    )
    await hass.async_block_till_done()

    hass.states.async_set(ALEX, "not_home")
    await hass.async_block_till_done()
    assert said(written) == [
        "Waiting for pickup: Loja Exemplo at Loja CTT Avenidas Novas, until Fri 18"
        " Dec (typical)."
    ]


async def test_leaving_home_with_nothing_waiting_says_nothing(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    written: list[ServiceCall],
) -> None:
    """Only another's parcel waits: no reminder."""
    hass.states.async_set(ALEX, "home")
    await use(hass, ("away_pickup_reminder", {"person": ALEX, "phones": [PHONE]}))
    read(engine, "msg:c#0", 5, owner=SAM)
    read(
        engine, "msg:c-ready#0", 1, MailKind.READY_FOR_PICKUP, owner=SAM, point=COUNTER
    )
    await hass.async_block_till_done()

    hass.states.async_set(ALEX, "Work")
    await hass.async_block_till_done()
    assert written == []


async def test_leaving_home_waits_for_the_day_it_can_be_collected(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    written: list[ServiceCall],
) -> None:
    """CTT's missed delivery can be collected only from tomorrow ("a partir
    de amanhã"): leaving home on the day of the miss reminds of nothing, nor
    counts a private one like it next to a parcel that waits; the next day,
    both are reminded.
    """
    hass.states.async_set(ALEX, "home")
    await use(hass, ("away_pickup_reminder", {"person": ALEX, "phones": [PHONE]}))
    tomorrow = TODAY + timedelta(days=1)
    read(engine, "msg:a#0", 5, eta=Eta(TODAY, TODAY))
    read(
        engine,
        "msg:a-missed#0",
        1,
        MailKind.ATTEMPTED,
        point="Loja CTT Avenidas Novas, Rua Exemplo 1",
        available_from=tomorrow,
    )
    await hass.async_block_till_done()

    hass.states.async_set(ALEX, "not_home")
    await hass.async_block_till_done()
    assert written == []

    hass.states.async_set(ALEX, "home")
    secret(engine, "msg:b#0", 5)
    secret(
        engine,
        "msg:b-missed#0",
        1,
        MailKind.ATTEMPTED,
        point="Loja CTT Saldanha",
        available_from=tomorrow,
    )
    read(engine, "msg:c#0", 5, merchant="Other Shop", number="RR555555555PT")
    read(
        engine,
        "msg:c-ready#0",
        1,
        MailKind.READY_FOR_PICKUP,
        merchant="Other Shop",
        number="RR555555555PT",
        point="Cacifo Locky Exemplo",
        collect_by=TODAY + timedelta(days=3),
    )
    await hass.async_block_till_done()
    hass.states.async_set(ALEX, "not_home")
    await hass.async_block_till_done()
    assert said(written) == [
        "Waiting for pickup: Other Shop at Cacifo Locky Exemplo, until Sun 13 Dec."
    ]

    freezer.move_to("2026-12-11 09:30:00+00:00")
    hass.states.async_set(ALEX, "home")
    await hass.async_block_till_done()
    hass.states.async_set(ALEX, "not_home")
    await hass.async_block_till_done()
    assert said(written)[1:] == [
        "Waiting for pickup: Loja Exemplo at Loja CTT Avenidas Novas, until Fri 18"
        " Dec (typical); Other Shop at Cacifo Locky Exemplo, until Sun 13 Dec;"
        " 1 private parcel."
    ]
    assert_nothing_private(written)


async def test_a_day_to_collect_from_passed_while_down_is_said_at_the_start(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    spoken: list[ServiceCall],
    written: list[ServiceCall],
) -> None:
    """Home Assistant was down at the start time of the day CTT's missed
    delivery could be collected from: the pickup blueprint says it's ready
    as Parcels starts again at 08:30, once, and not again with CTT's ready
    notice for the point.
    """
    await use(
        hass,
        (
            "pickup_and_delivery_day",
            {"tts_engine": ENGINE, "speakers": SPEAKERS, "phones": [PHONE]},
        ),
    )
    read(engine, "msg:a#0", 5)
    read(
        engine,
        "msg:a-missed#0",
        1,
        MailKind.ATTEMPTED,
        point="Loja CTT Avenidas Novas, Rua Exemplo 1",
        available_from=TODAY + timedelta(days=1),
    )
    await hass.async_block_till_done()
    assert written == spoken == []

    hub = hass.config_entries.async_entries("parcels")[0]
    freezer.move_to("2026-12-11 07:00:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(hub.entry_id)
    await hass.async_block_till_done()
    freezer.move_to("2026-12-11 08:30:00+00:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(hub.entry_id)
    await hass.async_block_till_done()
    ready = [
        "Ready for pickup: Loja Exemplo at Loja CTT Avenidas Novas, until Friday"
        " 18 December (typical)."
    ]
    assert said(written) == said(spoken) == ready

    freezer.move_to("2026-12-11 09:00:00+00:00")
    engine = get_engine(hass)
    assert engine is not None
    read(
        engine,
        "msg:a-ready#0",
        0,
        MailKind.READY_FOR_PICKUP,
        point="Loja CTT Avenidas Novas, Rua Exemplo 1",
    )
    await hass.async_block_till_done()
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert said(written) == ready
