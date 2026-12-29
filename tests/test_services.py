"""Tests for the Parcels services: input, errors, permissions and responses."""

from __future__ import annotations

from collections.abc import AsyncIterator
import csv
import dataclasses
from datetime import date, datetime, time, timedelta
import io
import json
from typing import Any
from unittest.mock import AsyncMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.auth.models import User
from homeassistant.components.persistent_notification.helpers import (
    _async_get_or_create_notifications,
)
from homeassistant.core import Context, HomeAssistant, ServiceResponse
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
    UnknownUser,
)
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import probatio as p
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    MockUser,
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.parcels.const import (
    CONF_ITEM_NAMES,
    DOMAIN,
    EVENT_DELIVERED,
    EVENT_ETA_CHANGED,
    EVENT_PARCEL_ADDED,
    EVENT_STATUS_CHANGED,
    PERSISTENT_NOTIFICATION_ID,
    MailKind,
    ParcelStatus,
)
from custom_components.parcels.dedup import (
    REASON_SAME_MERCHANT_DAY,
    REASON_SAME_MERCHANT_ETA,
    Contribution,
    apply_contribution,
    kept_apart_from,
    manual_origin_id,
    merge_parcels,
)
from custom_components.parcels.engine import ParcelsEngine
from custom_components.parcels.export import BOM, FIELDS
from custom_components.parcels.models import (
    AutoMerge,
    Eta,
    MessageState,
    Origin,
    Parcel,
    ParcelEvent,
    PickupRule,
    ReturnEntry,
    ReturnOrigin,
    Source,
)
from custom_components.parcels.return_window import has_return_reminder
from custom_components.parcels.services import ADD_SCHEMA, UPDATE_SCHEMA
from custom_components.parcels.summary import delivered_today, today
from custom_components.parcels.views import SYSTEM_VIEWER, parcel_json, viewer_for

from .common import (
    BARE_VOICES,
    CLOUD_VOICES,
    OTHER_OWNER,
    OWNER,
    PIPER_VOICES,
    FakeMailClient,
    add_hub,
    add_mailbox,
    async_add_voice_engines,
    async_setup_parcels,
    async_wait_reprocess,
    load_message,
    patch_mail_clients,
)
from .factories import contribution

NOW = "2026-11-17 10:00:00+00:00"
CTT_NUMBER = "RR482915732PT"
DHL_NUMBER = "JJD0001234567"
# Long enough to match across carriers, which flags the merge for review.
LOOSE_NUMBER = "PARCEL1234567"
# A Paack order ID and a Paack label barcode, both made up.
PAACK_ID = "Qm7Rt2Kp9_2"
PAACK_BARCODE = "534000077712340056"
SHOP = "loja-exemplo.example"
FILTERED_SENDER = "servicos-exemplo.example"
CTT_MAIL = "carriers/ctt_in_transit_pt.eml"
SHOP_MAIL = "common/small_shop_ctt.eml"
FILTERED_MAIL = "common/unknown_phone_only.eml"

type Mail = tuple[ParcelsEngine, FakeMailClient]


@pytest.fixture(autouse=True)
async def lisbon(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Run the tests on 17 November 2026, in Lisbon."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Lisbon")


@pytest.fixture
async def sam(hass: HomeAssistant) -> User:
    """Return Sam, who is not an administrator."""
    return await hass.auth.async_create_user("Sam")


@pytest.fixture
async def persons(hass: HomeAssistant, hass_admin_user: MockUser, sam: User) -> None:
    """Link person.alex to the administrator and person.sam to Sam."""
    assert await async_setup_component(
        hass,
        "person",
        {
            "person": [
                {"id": "alex", "name": "Alex", "user_id": hass_admin_user.id},
                {"id": "sam", "name": "Sam", "user_id": sam.id},
            ]
        },
    )
    assert hass.states.get(OWNER).attributes["user_id"] == hass_admin_user.id
    assert hass.states.get(OTHER_OWNER).attributes["user_id"] == sam.id


@pytest.fixture
async def engine(hass: HomeAssistant, persons: None) -> ParcelsEngine:
    """Load the hub, without mailboxes."""
    add_hub(hass)
    return await async_setup_parcels(hass)


@pytest.fixture
async def mail(hass: HomeAssistant, persons: None) -> AsyncIterator[Mail]:
    """Load the hub and Alex's mailbox: a parcel, a review and a filtered e-mail."""
    client = FakeMailClient()
    for path in (CTT_MAIL, SHOP_MAIL, FILTERED_MAIL):
        client.add(path)
    add_hub(hass)
    add_mailbox(hass)
    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        assert len(engine.data.parcels) == len(engine.data.review) == 1
        assert len(engine.data.filtered) == 1
        yield engine, client


async def call(
    hass: HomeAssistant,
    service: str,
    data: dict[str, Any] | None = None,
    *,
    user: User | None = None,
    response: bool = False,
) -> ServiceResponse:
    """Call a Parcels service as ``user``, or like an automation without one."""
    return await hass.services.async_call(
        DOMAIN,
        service,
        data or {},
        blocking=True,
        context=Context(user_id=user.id if user else None),
        return_response=response,
    )


async def add(
    hass: HomeAssistant, number: str, *, user: User | None = None, **data: Any
) -> str:
    """Add a parcel by tracking number; return its ID."""
    result = await call(
        hass, "add", {"tracking_number": number, **data}, user=user, response=True
    )
    assert result is not None
    return str(result["parcel_id"])


async def refused(
    hass: HomeAssistant,
    service: str,
    data: dict[str, Any],
    key: str,
    *,
    user: User | None = None,
) -> ServiceValidationError:
    """Call a service that must fail with the translated user error ``key``."""
    with pytest.raises(ServiceValidationError) as err:
        await call(hass, service, data, user=user)
    assert err.value.translation_domain == DOMAIN
    assert err.value.translation_key == key
    return err.value


def origin_with(parcel: Parcel, number: str) -> str:
    """Return the ID of the parcel's origin with this tracking number."""
    (found,) = (
        origin_id
        for origin_id, origin in parcel.origins.items()
        if origin.tracking_number == number
    )
    return found


def add_phone(
    hass: HomeAssistant,
    name: str,
    user_id: str,
    *,
    os_name: str = "iOS",
    model: str = "iPhone17,1",
) -> str:
    """Add the Home Assistant app on a user's Apple device; return the device ID."""
    slug = name.lower().replace(" ", "_")
    entry = MockConfigEntry(
        domain="mobile_app",
        title=name,
        data={
            "app_data": {},
            "app_id": "io.robbie.HomeAssistant",
            "app_name": "Home Assistant",
            "app_version": "2026.11",
            "device_id": f"app-{slug}",
            "device_name": name,
            "os_name": os_name,
            "os_version": "26.1",
            "manufacturer": "Apple",
            "model": model,
            "supports_encryption": False,
            "user_id": user_id,
            "webhook_id": f"webhook-{slug}",
        },
    )
    entry.add_to_hass(hass)
    return (
        dr.async_get(hass)
        .async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={("mobile_app", f"app-{slug}")},
            name=name,
        )
        .id
    )


# -- Adding parcels -----------------------------------------------------------


async def test_add(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser
) -> None:
    """A parcel gets the normalised number, its carrier and the caller as owner."""
    parcel_id = await add(
        hass, "rr 482-915-732 pt", user=hass_admin_user, merchant="  Worten "
    )

    parcel = engine.data.parcels[parcel_id]
    state = parcel.state
    assert state.tracking_number == CTT_NUMBER
    assert state.carrier == "ctt"
    assert state.merchant == "Worten"
    assert state.status is ParcelStatus.SHIPPED
    assert state.source is Source.MANUAL
    assert state.owners == (OWNER,)
    assert not parcel.private
    # The same number again is the same parcel.
    assert await add(hass, CTT_NUMBER, user=hass_admin_user) == parcel_id
    assert list(engine.data.parcels) == [parcel_id]


async def test_add_carrier_and_private(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """The carrier ignores case; a private parcel from an automation has no owner."""
    parcel_id = await add(hass, DHL_NUMBER, carrier="DHL", private=True)
    detected = await add(hass, CTT_NUMBER, carrier="")

    parcel = engine.data.parcels[parcel_id]
    assert parcel.state.carrier == "dhl"
    assert parcel.private
    assert parcel.state.owners == ()
    # An empty carrier is found from the number.
    assert engine.data.parcels[detected].state.carrier == "ctt"


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"tracking_number": CTT_NUMBER, "carrier": "pigeon"},
        {"tracking_number": CTT_NUMBER, "private": "maybe"},
        {"tracking_number": CTT_NUMBER, "colour": "red"},
    ],
)
async def test_add_bad_input(
    hass: HomeAssistant, engine: ParcelsEngine, data: dict[str, Any]
) -> None:
    """Input the schema refuses adds nothing."""
    with pytest.raises(p.Invalid):
        await call(hass, "add", data)
    assert not engine.data.parcels


@pytest.mark.parametrize(
    ("action", "data"),
    [
        ("add", {"tracking_number": "RR123456785PT", "merchant": "A" * 501}),
        ("add", {"tracking_number": "A" * 501}),
        ("update", {"merchant": "A" * 501}),
        ("update", {"tracking_number": "A" * 501}),
        ("update", {"pickup_point": "A" * 501}),
        ("update", {"pickup_code": "A" * 501}),
    ],
)
async def test_action_texts_have_the_page_limits(
    hass: HomeAssistant, engine: ParcelsEngine, action: str, data: dict[str, Any]
) -> None:
    """The actions take texts of at most 500 characters, as the page does."""
    if action == "update":
        await call(hass, "add", {"tracking_number": "RR123456785PT"})
        (parcel,) = engine.data.parcels.values()
        data = {"parcel_id": parcel.id, **data}
    before = engine.data.as_dict()

    with pytest.raises(p.Invalid):
        await call(hass, action, data)
    assert engine.data.as_dict() == before

    schema = ADD_SCHEMA if action == "add" else UPDATE_SCHEMA
    schema({key: value[:500] for key, value in data.items()})


@pytest.mark.parametrize("number", ["1234", "A" * 41, "RR4829#5732PT"])
async def test_add_invalid_number(
    hass: HomeAssistant, engine: ParcelsEngine, number: str
) -> None:
    """A number that is too short, too long or has symbols is refused."""
    await refused(hass, "add", {"tracking_number": number}, "invalid_tracking_number")
    assert not engine.data.parcels


async def test_add_paack_order_id(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """A Paack order ID keeps its case; typed alone, its shape means Paack."""
    parcel_id = await add(hass, f" {PAACK_ID} ", carrier="paack")
    automatic = await add(hass, PAACK_ID)
    other_case = await add(hass, PAACK_ID.lower(), carrier="paack")

    state = engine.data.parcels[parcel_id].state
    assert (state.tracking_number, state.carrier) == (PAACK_ID, "paack")
    assert automatic == parcel_id
    # Paack's IDs are case-sensitive: in another case, it's another order.
    assert other_case != parcel_id
    assert engine.data.parcels[other_case].state.tracking_number == PAACK_ID.lower()


async def test_add_paack_order_id_for_another_carrier(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """Only Paack's order IDs may have an underscore."""
    data = {"tracking_number": PAACK_ID, "carrier": "ctt"}
    await refused(hass, "add", data, "invalid_tracking_number")
    assert not engine.data.parcels


async def test_update_to_paack_order_id(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """A Paack order ID can replace the number of a parcel that Paack delivers."""
    paack = await add(hass, PAACK_BARCODE)
    ctt = await add(hass, CTT_NUMBER)
    unknown = await add(hass, LOOSE_NUMBER)
    other_id = "Wx4Hn8Tz3_1"

    freezer.tick()
    await call(hass, "update", {"parcel_id": paack, "tracking_number": PAACK_ID})
    data = {"parcel_id": ctt, "tracking_number": other_id}
    await refused(hass, "update", data, "invalid_tracking_number")
    await call(hass, "update", {**data, "carrier": "paack"})
    # Without a carrier, the ID's shape says Paack.
    await call(hass, "update", {"parcel_id": unknown, "tracking_number": "Hj6Np3Ws8_1"})

    state = engine.data.parcels[paack].state
    assert (state.tracking_number, state.carrier) == (PAACK_ID, "paack")
    state = engine.data.parcels[ctt].state
    assert (state.tracking_number, state.carrier) == (other_id, "paack")
    state = engine.data.parcels[unknown].state
    assert (state.tracking_number, state.carrier) == ("Hj6Np3Ws8_1", "paack")


async def test_hub_not_loaded(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """Without the hub, the services explain that it isn't loaded."""
    assert await hass.config_entries.async_unload(engine.entry.entry_id)

    await refused(hass, "add", {"tracking_number": CTT_NUMBER}, "hub_not_loaded")
    await refused(hass, "refresh", {}, "hub_not_loaded")
    await refused(hass, "trust_sender", {"domain": SHOP}, "hub_not_loaded")
    await refused(hass, "unignore_sender", {"domain": SHOP}, "hub_not_loaded")


# -- Editing parcels ----------------------------------------------------------


async def test_update(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """A later edit overrides what was added, and an empty value clears it."""
    parcel_id = await add(hass, CTT_NUMBER, merchant="Worten")

    freezer.tick()
    await call(
        hass,
        "update",
        {
            "parcel_id": parcel_id,
            "merchant": "Fnac",
            "carrier": "CTT",
            "pickup_point": "Locker 12",
            "pickup_code": "4711",
            "eta_start": "2026-11-19",
            "eta_end": "2026-11-20",
            "window_start": "13:00",
            "window_end": "14:00",
        },
    )
    state = engine.data.parcels[parcel_id].state
    assert (state.merchant, state.carrier) == ("Fnac", "ctt")
    assert (state.pickup_point, state.pickup_code) == ("Locker 12", "4711")
    assert state.eta == Eta(
        start=date(2026, 11, 19),
        end=date(2026, 11, 20),
        window_start=time(13),
        window_end=time(14),
    )

    freezer.tick()
    await call(
        hass,
        "update",
        {"parcel_id": parcel_id, "merchant": " ", "pickup_code": None},
    )
    state = engine.data.parcels[parcel_id].state
    assert state.merchant is None
    assert (state.pickup_point, state.pickup_code) == ("Locker 12", None)


async def test_update_return_reminder(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """The reminder turns on and off, alone or with other edits."""
    parcel_id = await add(hass, CTT_NUMBER, merchant="Worten")
    parcel = engine.data.parcels[parcel_id]

    await call(hass, "update", {"parcel_id": parcel_id, "return_reminder": True})
    assert has_return_reminder(engine.data, parcel)

    freezer.tick()
    await call(
        hass,
        "update",
        {"parcel_id": parcel_id, "return_reminder": False, "merchant": "Fnac"},
    )
    parcel = engine.data.parcels[parcel_id]
    assert not has_return_reminder(engine.data, parcel)
    assert parcel.state.merchant == "Fnac"


async def test_get_deliveries(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    hass_admin_user: MockUser,
    sam: User,
) -> None:
    """What arrives, as the caller may see it on the page: Sam's private
    parcel is only counted, for Sam; automations see what administrators do.
    """
    shared = await add(hass, CTT_NUMBER, merchant="Worten")
    secret = await add(hass, DHL_NUMBER, carrier="DHL", private=True, user=sam)
    eta = {"eta_start": "2026-11-17", "window_start": "13:00", "window_end": "14:00"}
    freezer.tick()
    await call(hass, "update", {"parcel_id": shared, **eta})
    freezer.tick()
    await call(hass, "update", {"parcel_id": secret, **eta}, user=sam)

    for user, private in ((sam, 1), (hass_admin_user, 0), (None, 0)):
        result = await call(
            hass, "get_deliveries", {"day": "today"}, user=user, response=True
        )
        assert result is not None
        assert [
            (item["name"], item["kind"], item["window_start"])
            for item in result["parcels"]
        ] == [("Worten", "expected", "13:00")]
        assert result["private_parcels"] == private
        assert "items" not in result["parcels"][0]
        # Unlike the LLM tool's, the action's answer stays in Home Assistant.
        assert result["parcels"][0]["tracking_numbers"]

    result = await call(hass, "get_deliveries", {"day": "tomorrow"}, response=True)
    assert result == {
        "day": "tomorrow",
        "date": "2026-11-18",
        "today": "2026-11-17",
        "parcels": [],
        "private_parcels": 0,
        "private_by_kind": {},
        "private_pickups_later": 0,
        "language": "en",
        "speech": "Nothing is expected tomorrow.",
        "voice_language": None,
    }
    result = await call(hass, "get_deliveries", user=sam, response=True)
    assert result is not None
    assert result["day"] == "upcoming"
    assert [item["id"] for item in result["parcels"]] == [shared]


@pytest.mark.parametrize(
    ("language", "speech"),
    [
        ("en", "Expected today: Worten (13:00 to 14:00)."),
        ("pt", "Previstas para hoje: Worten (das 13:00 às 14:00)."),
        ("es", "Previstos para hoy: Worten (de 13:00 a 14:00)."),
        ("de", "Heute erwartet: Worten (13:00 bis 14:00 Uhr)."),
        ("fr", "Attendus aujourd'hui : Worten (de 13:00 à 14:00)."),
        ("it", "Previsti per oggi: Worten (dalle 13:00 alle 14:00)."),
        ("nl", "Vandaag verwacht: Worten (13:00 tot 14:00)."),
    ],
)
async def test_get_deliveries_says_it_in_seven_languages(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    language: str,
    speech: str,
) -> None:
    """The answer's sentence, as Assist says it, in the language asked."""
    shared = await add(hass, CTT_NUMBER, merchant="Worten")
    freezer.tick()
    await call(
        hass,
        "update",
        {
            "parcel_id": shared,
            "eta_start": "2026-11-17",
            "window_start": "13:00",
            "window_end": "14:00",
        },
    )

    result = await call(
        hass,
        "get_deliveries",
        {"day": "today", "language": language},
        response=True,
    )
    assert result is not None
    assert (result["language"], result["speech"]) == (language, speech)


@pytest.mark.parametrize(
    ("configured", "spoken"), [("pt", "pt"), ("pt-BR", "pt"), ("ja", "en")]
)
async def test_get_deliveries_speaks_home_assistants_language(
    hass: HomeAssistant, engine: ParcelsEngine, configured: str, spoken: str
) -> None:
    """Without a language, or an empty one, Home Assistant's, else English."""
    hass.config.language = configured
    for data in ({"day": "today"}, {"day": "today", "language": ""}):
        result = await call(hass, "get_deliveries", data, response=True)
        assert result is not None
        assert result["language"] == spoken
    result = await call(
        hass, "get_deliveries", {"language": "DE-at", "person": ""}, response=True
    )
    assert result is not None
    assert result["language"] == "de"


@pytest.mark.parametrize(
    ("language", "cloud", "piper", "bare"),
    [
        ("pt", "pt-PT", "pt_PT", "pt"),
        ("en", "en-US", "en_US", "en"),
        ("es", "es-ES", "es_ES", "es"),
        ("de", "de-DE", "de_DE", "de"),
        ("fr", "fr-FR", "fr_FR", "fr"),
        ("it", "it-IT", "it_IT", "it"),
        ("nl", "nl-NL", "nl_NL", "nl"),
    ],
)
async def test_get_deliveries_gives_the_engines_own_code_for_its_language(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    language: str,
    cloud: str,
    piper: str,
    bare: str,
) -> None:
    """tts.speak needs the code the engine lists: Home Assistant Cloud's
    "pt-PT", Piper's "pt_PT", Google Translate's "pt". In Portugal, a
    language without a Portuguese region gets its usual one ("en-US").
    """
    hass.config.country = "PT"
    await async_add_voice_engines(
        hass,
        {
            "tts.cloud": CLOUD_VOICES,
            "tts.piper": PIPER_VOICES,
            "tts.bare": BARE_VOICES,
            "tts.english": ["en_US"],
        },
    )
    found = {}
    for tts_engine in ("tts.cloud", "tts.piper", "tts.bare", "tts.english"):
        result = await call(
            hass,
            "get_deliveries",
            {"language": language, "tts_engine": tts_engine},
            response=True,
        )
        assert result is not None
        assert result["language"] == language
        found[tts_engine] = result["voice_language"]
    assert found == {
        "tts.cloud": cloud,
        "tts.piper": piper,
        "tts.bare": bare,
        "tts.english": "en_US" if language == "en" else None,
    }


async def test_get_deliveries_has_no_voice_without_an_engine(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """None asked, an empty one as a blueprint sends, or one not there."""
    for data in ({}, {"tts_engine": ""}, {"tts_engine": "tts.gone"}):
        result = await call(hass, "get_deliveries", data, response=True)
        assert result is not None
        assert result["voice_language"] is None
    with pytest.raises(p.Invalid):
        await call(
            hass,
            "get_deliveries",
            {"tts_engine": "media_player.kitchen"},
            response=True,
        )


async def test_get_deliveries_for_people_says_no_name_or_number(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    hass_admin_user: MockUser,
    sam: User,
) -> None:
    """With people, their parcels and no one's: their private ones counted.

    The sentence never says item names or tracking numbers, even with item
    names shown elsewhere.
    """
    hass.config_entries.async_update_entry(
        engine.entry, options={**engine.entry.options, CONF_ITEM_NAMES: True}
    )
    shared = await add(hass, CTT_NUMBER, merchant="Worten")
    secret = await add(hass, DHL_NUMBER, carrier="DHL", private=True, user=sam)
    alexs = await add(hass, "1Z999AA10123456784", merchant="Fnac", user=hass_admin_user)
    eta = {"eta_start": "2026-11-17"}
    freezer.tick()
    await call(hass, "update", {"parcel_id": shared, **eta})
    freezer.tick()
    await call(hass, "update", {"parcel_id": secret, **eta}, user=sam)
    freezer.tick()
    await call(hass, "update", {"parcel_id": alexs, **eta})
    engine.data.parcels[shared].origins[
        next(iter(engine.data.parcels[shared].origins))
    ].items = ("Lumen desk lamp",)
    engine.data.parcels[shared].touch(dt_util.utcnow())

    result = await call(
        hass, "get_deliveries", {"day": "today", "person": OTHER_OWNER}, response=True
    )
    assert result is not None
    assert result["private_parcels"] == 1
    assert result["speech"] == "Expected today: Worten and 1 private parcel."
    result = await call(hass, "get_deliveries", {"day": "today"}, response=True)
    assert result is not None
    assert result["speech"] == "Expected today: Fnac and Worten."
    worten = next(item for item in result["parcels"] if item["name"] == "Worten")
    assert worten["items"] == ["Lumen desk lamp"]
    for text in (CTT_NUMBER, DHL_NUMBER, "Lumen"):
        assert text not in result["speech"]

    with pytest.raises(p.Invalid):
        await call(hass, "get_deliveries", {"language": "ja"}, response=True)
    with pytest.raises(p.Invalid):
        await call(hass, "get_deliveries", {"person": "light.kitchen"}, response=True)


# -- Export ---------------------------------------------------------------------


async def export(
    hass: HomeAssistant, data: dict[str, Any] | None = None, *, user: User | None = None
) -> dict[str, Any]:
    """Call parcels.export; return its response."""
    result = await call(hass, "export", data, user=user, response=True)
    assert result is not None
    return dict(result)


async def test_export_gives_each_caller_the_parcels_they_may_see(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, sam: User
) -> None:
    """Your private parcels are in it, someone else's aren't. Run by an
    automation, no private parcel is: not even one that no one owns, which
    administrators see on the page.
    """
    shared = await add(hass, CTT_NUMBER, merchant="Worten")
    secret = await add(hass, DHL_NUMBER, carrier="DHL", private=True, user=sam)
    unowned = await add(hass, "1Z999AA10123456784", private=True)

    for user, expected in (
        (sam, {shared, secret}),
        (hass_admin_user, {shared, unowned}),
        (None, {shared}),
    ):
        result = await export(hass, user=user)
        assert {row["id"] for row in result["parcels"]} == expected
        assert result["total"] == result["count"] == len(expected)


async def test_export_rows(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """One row per parcel, with its days in local time: never a PIN, a
    pickup code, its point or a link.
    """
    parcel_id = await add(hass, CTT_NUMBER, merchant="Worten")
    freezer.tick()
    await call(
        hass,
        "update",
        {
            "parcel_id": parcel_id,
            "eta_start": "2026-11-18",
            "eta_end": "2026-11-19",
            "pickup_point": "Cacifo Exemplo 12",
            "pickup_code": "4711",
        },
    )

    result = await export(hass)

    [row] = result["parcels"]
    assert row == {
        "id": parcel_id,
        "shop": "Worten",
        "carrier": "CTT",
        "tracking_numbers": [CTT_NUMBER],
        "order_numbers": [],
        "status": "shipped",
        "ordered": None,
        "shipped": None,
        "expected_start": "2026-11-18",
        "expected_end": "2026-11-19",
        "delivered": None,
        "items": [],
        "private": False,
        "archived": False,
        "not_mine": False,
    }
    assert list(row) == list(FIELDS)
    text = json.dumps(result)
    assert "4711" not in text
    assert "Cacifo" not in text
    assert "http" not in text

    # 23:30 in Lisbon on the 17th is the 17th, not the 18th's UTC day.
    freezer.move_to("2026-11-17 23:30:00+00:00")
    await call(hass, "mark_delivered", {"parcel_id": parcel_id})
    [row] = (await export(hass))["parcels"]
    assert (row["status"], row["delivered"]) == ("delivered", "2026-11-17")


async def test_export_filters_and_pages(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """From and to bound the parcel's day: delivered, else expected. Rows
    come newest day first, a page at a time; total counts them all.
    """
    coming = await add(hass, CTT_NUMBER, merchant="Worten")
    delivered = await add(hass, DHL_NUMBER, carrier="DHL", merchant="Fnac")
    freezer.tick()
    await call(hass, "update", {"parcel_id": coming, "eta_start": "2026-11-20"})
    await call(hass, "update", {"parcel_id": delivered, "eta_start": "2026-11-25"})
    await call(hass, "mark_delivered", {"parcel_id": delivered})

    async def ids(**data: Any) -> list[str]:
        return [row["id"] for row in (await export(hass, data))["parcels"]]

    assert await ids() == [coming, delivered]
    assert await ids(from_date="2026-11-18") == [coming]
    assert await ids(to_date="2026-11-17") == [delivered]
    assert await ids(from_date="2026-11-18", to_date="2026-11-19") == []
    assert await ids(status=["delivered"]) == [delivered]
    assert await ids(status=["in_transit", "shipped", "ordered"]) == [coming]

    first = await export(hass, {"limit": 1})
    assert (first["total"], first["offset"], first["count"]) == (2, 0, 1)
    assert [row["id"] for row in first["parcels"]] == [coming]
    second = await export(hass, {"limit": 1, "offset": 1})
    assert [row["id"] for row in second["parcels"]] == [delivered]
    assert (await export(hass, {"offset": 5}))["parcels"] == []

    await call(hass, "archive", {"parcel_id": delivered})
    assert await ids() == [coming, delivered]
    assert await ids(archived=False) == [coming]


async def test_export_csv(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """As CSV text for spreadsheets, with the separator asked for and no byte
    order mark: the page's download adds it.
    """
    parcel_id = await add(hass, CTT_NUMBER, merchant="=Loja; Exemplo")

    result = await export(hass, {"format": "csv", "separator": ";"})

    assert set(result) == {"total", "offset", "count", "csv"}
    assert not result["csv"].startswith(BOM)
    header, row = csv.reader(io.StringIO(result["csv"], newline=""), delimiter=";")
    assert header == list(FIELDS)
    values = dict(zip(FIELDS, row, strict=True))
    assert values["id"] == parcel_id
    assert values["shop"] == "'=Loja; Exemplo"


@pytest.mark.parametrize(
    "data",
    [
        {"limit": 0},
        {"limit": 1001},
        {"offset": -1},
        {"status": ["lost"]},
        {"separator": "|"},
        {"format": "xml"},
        {"from_date": "17/11/2026"},
    ],
)
async def test_export_bad_input(
    hass: HomeAssistant, engine: ParcelsEngine, data: dict[str, Any]
) -> None:
    """Out-of-range pages, unknown statuses, separators or formats."""
    with pytest.raises(p.Invalid):
        await export(hass, data)


# -- Statistics -----------------------------------------------------------------


async def statistics(hass: HomeAssistant, **data: Any) -> dict[str, Any]:
    """Call parcels.get_statistics; return its response."""
    result = await call(hass, "get_statistics", data, response=True)
    assert result is not None
    return dict(result)


async def test_statistics_follow_undo_merge_and_split(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    freezer: FrozenDateTimeFactory,
    sam: User,
) -> None:
    """Deliveries marked by hand count; undoing one, merging and splitting
    change the totals as they change the parcels, so none counts twice.
    A private parcel is only counted.
    """
    first = await add(hass, CTT_NUMBER, merchant="Worten")
    second = await add(hass, DHL_NUMBER, carrier="DHL", merchant="Worten")
    secret = await add(hass, "1Z999AA10123456784", private=True, user=sam)
    freezer.tick()
    for parcel_id in (first, second):
        await call(hass, "mark_delivered", {"parcel_id": parcel_id})
    await call(hass, "mark_delivered", {"parcel_id": secret}, user=sam)

    result = await statistics(hass, months=3)
    assert (result["from"], result["to"]) == ("2026-09", "2026-11")
    assert result["total"]["delivered"] == 2
    assert result["private_not_counted"] == 1
    assert [(row["name"], row["delivered"]) for row in result["shops"]] == [
        ("Worten", 2)
    ]
    assert {row["carrier"] for row in result["carriers"]} == {"ctt", "dhl"}

    await call(hass, "undo_delivery", {"parcel_id": first})
    assert (await statistics(hass))["total"]["delivered"] == 1
    await call(hass, "mark_delivered", {"parcel_id": first})
    merged = await call(hass, "merge", {"parcel_ids": [first, second]}, response=True)
    assert merged is not None
    kept = str(merged["parcel_id"])
    assert (await statistics(hass))["total"]["delivered"] == 1
    origin = origin_with(engine.data.parcels[kept], DHL_NUMBER)
    await call(hass, "split", {"parcel_id": kept, "origins": [origin]}, response=True)
    # The package split off leaves the marks by hand on the merged parcel.
    (split_off,) = set(engine.data.parcels) - {kept, secret}
    assert engine.data.parcels[split_off].state.status is ParcelStatus.SHIPPED
    assert (await statistics(hass))["total"]["delivered"] == 1
    await call(hass, "mark_delivered", {"parcel_id": split_off})
    assert (await statistics(hass))["total"]["delivered"] == 2


@pytest.mark.parametrize("months", [0, 25, "x"])
async def test_statistics_bad_months(
    hass: HomeAssistant, engine: ParcelsEngine, months: object
) -> None:
    """From 1 to 24 months."""
    with pytest.raises(p.Invalid):
        await statistics(hass, months=months)


async def test_update_eta(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """A later start date moves the end along; no start date clears the ETA."""
    parcel_id = await add(hass, CTT_NUMBER)
    await call(
        hass,
        "update",
        {"parcel_id": parcel_id, "eta_start": "2026-11-19", "eta_end": "2026-11-20"},
    )

    freezer.tick()
    await call(hass, "update", {"parcel_id": parcel_id, "eta_start": "2026-11-23"})
    eta = engine.data.parcels[parcel_id].state.eta
    assert eta is not None
    assert (eta.start, eta.end) == (date(2026, 11, 23), date(2026, 11, 23))

    freezer.tick()
    await call(hass, "update", {"parcel_id": parcel_id, "eta_start": None})
    assert engine.data.parcels[parcel_id].state.eta is None


async def test_update_number_merges(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """Typing another parcel's number merges it into the edited, now private one."""
    other = await add(hass, CTT_NUMBER)
    parcel_id = await add(hass, DHL_NUMBER, carrier="dhl")

    freezer.tick()
    await call(
        hass,
        "update",
        {"parcel_id": parcel_id, "tracking_number": "rr482915732pt", "private": True},
    )

    assert other not in engine.data.parcels
    parcel = engine.data.parcels[parcel_id]
    assert parcel.private
    assert parcel.state.tracking_number == CTT_NUMBER
    assert len(parcel.origins) == 3


@pytest.mark.parametrize(
    ("data", "key"),
    [
        ({"parcel_id": "p_missing", "merchant": "Fnac"}, "unknown_parcel"),
        ({"tracking_number": "12"}, "invalid_tracking_number"),
    ],
)
async def test_update_refused(
    hass: HomeAssistant, engine: ParcelsEngine, data: dict[str, Any], key: str
) -> None:
    """An unknown parcel or an invalid number is a user error."""
    parcel_id = await add(hass, CTT_NUMBER)

    await refused(hass, "update", {"parcel_id": parcel_id, **data}, key)
    assert engine.data.parcels[parcel_id].state.tracking_number == CTT_NUMBER


@pytest.mark.parametrize(
    "data",
    [
        {"merchant": "Fnac"},
        {"parcel_id": "p_1", "carrier": "pigeon"},
        {"parcel_id": "p_1", "eta_start": "19/11/2026"},
        {"parcel_id": "p_1", "window_end": "25:00"},
        {"parcel_id": "p_1", "private": "maybe"},
    ],
)
async def test_update_bad_input(
    hass: HomeAssistant, engine: ParcelsEngine, data: dict[str, Any]
) -> None:
    """The schema refuses a missing parcel, an unknown carrier and bad dates."""
    with pytest.raises(p.Invalid):
        await call(hass, "update", data)


async def test_mark_delivered_and_archive(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """A parcel can be marked delivered now, archived, and brought back.

    Bringing back one archived as not the home's lets news reopen it again.
    """
    parcel_id = await add(hass, CTT_NUMBER)

    await call(hass, "mark_delivered", {"parcel_id": parcel_id})
    parcel = engine.data.parcels[parcel_id]
    assert parcel.state.status is ParcelStatus.DELIVERED
    assert parcel.state.delivered_at == dt_util.utcnow()

    await call(hass, "archive", {"parcel_id": parcel_id})
    assert parcel.archived == dt_util.utcnow()
    await call(hass, "unarchive", {"parcel_id": parcel_id})
    assert parcel.archived is None
    await refused(hass, "unarchive", {"parcel_id": parcel_id}, "not_archived")
    engine.not_mine(parcel_id)
    assert parcel.not_mine
    await call(hass, "unarchive", {"parcel_id": parcel_id})
    assert parcel.archived is None
    assert not parcel.not_mine
    await refused(hass, "archive", {"parcel_id": "p_missing"}, "unknown_parcel")
    await refused(hass, "mark_delivered", {"parcel_id": "p_missing"}, "unknown_parcel")


async def test_undo_a_delivery_marked_by_hand(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """Undo takes a mark back; automations told of the delivery hear it.

    However old the news it goes back to: here the parcel was added two days
    before it was marked delivered.
    """
    parcel_id = await add(hass, CTT_NUMBER)
    freezer.tick(timedelta(days=2))
    await call(hass, "mark_delivered", {"parcel_id": parcel_id})
    parcel = engine.data.parcels[parcel_id]
    assert parcel_json(parcel, SYSTEM_VIEWER)["delivered_by_hand"]
    added, changed, delivered = (
        async_capture_events(hass, event)
        for event in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED)
    )

    await call(hass, "undo_delivery", {"parcel_id": parcel_id})
    await hass.async_block_till_done()

    assert parcel.state.status is ParcelStatus.SHIPPED
    assert parcel.state.tracking_number == CTT_NUMBER
    assert not parcel_json(parcel, SYSTEM_VIEWER)["delivered_by_hand"]
    assert added == delivered == []
    assert [
        (event.data["parcel_id"], event.data["status"], event.data["previous_status"])
        for event in changed
    ] == [(parcel_id, "shipped", "delivered")]
    await refused(
        hass, "undo_delivery", {"parcel_id": parcel_id}, "no_delivery_to_undo"
    )


async def test_undoing_the_mark_of_a_parcel_without_emails_deletes_it(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """A mark that was all that was left of a parcel goes with the parcel."""
    parcel_id = apply_contribution(
        engine.data,
        contribution("msg:a#0", carrier="ctt", number=CTT_NUMBER, owner=None),
        dt_util.utcnow(),
    ).parcel_id
    engine.async_changed()
    await call(hass, "mark_delivered", {"parcel_id": parcel_id})
    # Read again, its only e-mail turned out not to be about a parcel.
    engine.clear_outputs("a", dt_util.utcnow())
    assert set(engine.data.parcels[parcel_id].origins) == {manual_origin_id(parcel_id)}

    await call(hass, "undo_delivery", {"parcel_id": parcel_id})
    await hass.async_block_till_done()

    assert parcel_id not in engine.data.parcels


async def test_a_reported_delivery_isnt_by_hand(
    hass: HomeAssistant, engine: ParcelsEngine, sam: User
) -> None:
    """Only a mark alone shows Undo, and only to who may see the parcel."""
    parcel_id = await add(hass, CTT_NUMBER, private=True)
    await call(hass, "mark_delivered", {"parcel_id": parcel_id})
    parcel = engine.data.parcels[parcel_id]
    assert parcel_json(parcel, SYSTEM_VIEWER)["delivered_by_hand"]
    assert not parcel_json(parcel, viewer_for(hass, sam))["delivered_by_hand"]

    apply_contribution(
        engine.data,
        contribution(
            "msg:carrier#0",
            kind=MailKind.DELIVERED,
            time=dt_util.utcnow(),
            carrier="ctt",
            number=CTT_NUMBER,
            owner=None,
        ),
        dt_util.utcnow(),
    )
    parcel.touch(dt_util.utcnow())

    view = parcel_json(parcel, SYSTEM_VIEWER)
    assert (view["status"], view["restricted"]) == ("delivered", False)
    assert not view["delivered_by_hand"]


async def test_after_an_undo_old_news_is_old_again(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """Only the undo itself makes old news worth telling.

    E-mails read days late after it, saying the parcel was delivered and then
    returned, tell nobody.
    """
    added = dt_util.utcnow()
    parcel_id = await add(hass, CTT_NUMBER)
    freezer.tick(timedelta(days=3))
    await call(hass, "mark_delivered", {"parcel_id": parcel_id})
    await call(hass, "undo_delivery", {"parcel_id": parcel_id})
    events = [
        async_capture_events(hass, event)
        for event in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED)
    ]

    for origin_id, kind, hours in (
        ("msg:delivered#0", MailKind.DELIVERED, 24),
        ("msg:returned#0", MailKind.RETURN, 30),
    ):
        apply_contribution(
            engine.data,
            contribution(
                origin_id,
                kind=kind,
                time=added + timedelta(hours=hours),
                carrier="ctt",
                number=CTT_NUMBER,
            ),
            dt_util.utcnow(),
        )
        engine.async_changed()
    await hass.async_block_till_done()

    assert engine.data.parcels[parcel_id].state.status is ParcelStatus.RETURNED
    assert events == [[], [], []]


# -- Customer returns ---------------------------------------------------------


def add_return(
    engine: ParcelsEngine, *, owners: tuple[str, ...] = (OWNER,), private: bool = False
) -> ReturnEntry:
    """Add a return to Loja Exemplo, picked up today."""
    now = dt_util.utcnow()
    entry = ReturnEntry(id="ret_1", created=now, updated=now, private=private)
    entry.origins["m1"] = ReturnOrigin(
        message="m1",
        time=now,
        label=SHOP,
        merchant="Loja Exemplo",
        pickup=dt_util.now().date(),
        pickup_rule=PickupRule.EMAIL,
        owners=owners,
    )
    engine.data.returns[entry.id] = entry
    return entry


async def test_return_picked_up(
    hass: HomeAssistant, engine: ParcelsEngine, sam: User
) -> None:
    """Anyone who sees a return may mark it picked up, and undo that."""
    entry = add_return(engine)
    data = {"return_id": entry.id}

    await call(hass, "mark_return_picked_up", data, user=sam)
    assert entry.picked_up == dt_util.utcnow()
    assert entry.done(dt_util.now().date())
    await call(hass, "undo_return_picked_up", data, user=sam)
    assert entry.picked_up is None
    assert not entry.done(dt_util.now().date())
    # An automation may too.
    await call(hass, "mark_return_picked_up", data)
    assert entry.picked_up == dt_util.utcnow()
    for service in ("mark_return_picked_up", "undo_return_picked_up"):
        await refused(hass, service, {"return_id": "ret_missing"}, "unknown_return")


async def test_private_return_refused(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, sam: User
) -> None:
    """Only its owners may mark a private return, administrators included."""
    entry = add_return(engine, owners=(OTHER_OWNER,), private=True)
    data = {"return_id": entry.id}

    for service in ("mark_return_picked_up", "undo_return_picked_up"):
        await refused(hass, service, data, "not_allowed", user=hass_admin_user)
    assert entry.picked_up is None
    await call(hass, "mark_return_picked_up", data, user=sam)
    assert entry.picked_up == dt_util.utcnow()


# -- Merging and splitting ----------------------------------------------------


async def test_merge(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """Merging keeps the first parcel, which gets the others' origins."""
    first = await add(hass, CTT_NUMBER)
    second = await add(hass, DHL_NUMBER, carrier="dhl")

    await refused(hass, "merge", {"parcel_ids": [first, first]}, "merge_needs_two")
    await refused(hass, "merge", {"parcel_ids": [first, "p_missing"]}, "unknown_parcel")
    with pytest.raises(p.Invalid):
        await call(hass, "merge", {"parcel_ids": [first]})
    assert len(engine.data.parcels) == 2

    result = await call(hass, "merge", {"parcel_ids": [second, first]}, response=True)
    assert result == {"parcel_id": second}
    assert list(engine.data.parcels) == [second]
    assert len(engine.data.parcels[second].origins) == 2


async def test_undo_a_merge_by_hand(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """Undo takes out what each merge by hand put in, and keeps it apart (#49).

    An e-mail that joined later with a merged parcel's number leaves with
    it; the user's edits stay. Undo for an automatic merge has nothing to do.
    """
    first = await add(hass, CTT_NUMBER)
    second = await add(hass, DHL_NUMBER, carrier="dhl")
    third = await add(hass, LOOSE_NUMBER, carrier="gls")
    await call(hass, "merge", {"parcel_ids": [first, second]})
    await call(hass, "merge", {"parcel_ids": [first, third]})
    await call(hass, "update", {"parcel_id": first, "merchant": "Worten"})
    later = contribution(
        "msg:dhl#0", carrier="dhl", number=DHL_NUMBER, time=dt_util.utcnow()
    )
    assert apply_contribution(engine.data, later, dt_util.utcnow()).parcel_id == first
    engine.async_changed()
    parcel = engine.data.parcels[first]
    second_origins = sorted(
        oid
        for oid, origin in parcel.origins.items()
        if origin.tracking_number == DHL_NUMBER
    )
    assert parcel_json(parcel, SYSTEM_VIEWER)["hand_merged"] == {
        "at": dt_util.utcnow().isoformat(),
        "parcels": 2,
        "parts": [second_origins, [origin_with(parcel, LOOSE_NUMBER)]],
    }

    await refused(
        hass, "undo_merge", {"parcel_id": first, "by_hand": False}, "nothing_to_undo"
    )
    await call(hass, "undo_merge", {"parcel_id": first})

    assert parcel_json(parcel, SYSTEM_VIEWER)["hand_merged"] is None
    assert set(parcel.origins) == {
        origin_with(parcel, CTT_NUMBER),
        manual_origin_id(first),
    }
    assert parcel.state.merchant == "Worten"
    others = {
        other.state.tracking_number: other
        for other in engine.data.parcels.values()
        if other.id != first
    }
    assert set(others) == {DHL_NUMBER, LOOSE_NUMBER}
    assert "msg:dhl#0" in others[DHL_NUMBER].origins
    for other in others.values():
        assert kept_apart_from(engine.data, other.origins, parcel)
    await refused(hass, "undo_merge", {"parcel_id": first}, "nothing_to_undo")


async def test_undo_merge_chooses_the_automatic_one_first(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """Without ``by_hand``, Undo takes the automatic merge; then the hand's."""
    parcel_id = await add(hass, LOOSE_NUMBER, carrier="dhl")
    email = contribution("msg:gls#0", carrier="gls", number=LOOSE_NUMBER)
    apply_contribution(engine.data, email, dt_util.utcnow())
    other = await add(hass, CTT_NUMBER)
    await call(hass, "merge", {"parcel_ids": [parcel_id, other]})
    parcel = engine.data.parcels[parcel_id]
    assert parcel.auto_merged is not None
    assert parcel.hand_merged is not None

    await call(hass, "undo_merge", {"parcel_id": parcel_id})
    assert parcel.auto_merged is None
    assert parcel.hand_merged is not None
    assert origin_with(parcel, CTT_NUMBER)

    await call(hass, "undo_merge", {"parcel_id": parcel_id, "by_hand": True})
    assert parcel.hand_merged is None
    assert len(engine.data.parcels) == 3


async def test_undo_one_order_of_a_box(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """Undo of one order takes only it out of a box; the others stay to
    check, and Undo then takes them out too (#51). The same for parcels
    merged in by hand."""
    now = dt_util.utcnow()
    box = await add(hass, CTT_NUMBER)
    orders = [
        apply_contribution(
            engine.data,
            contribution(
                f"msg:order{index}#0",
                time=now - timedelta(days=1, hours=index),
                merchant="Amazon",
                orders=[f"405-000000{index}-000000{index}"],
                label="amazon.es",
            ),
            now,
        ).parcel_id
        for index in (1, 2, 3)
    ]
    assert None not in orders
    merge_parcels(engine.data, box, [pid for pid in orders if pid], now)
    parcel = engine.data.parcels[box]
    groups = tuple((f"msg:order{index}#0",) for index in (1, 2, 3))
    parcel.auto_merged = AutoMerge(
        groups[0][0],
        now,
        REASON_SAME_MERCHANT_DAY,
        origins=(groups[1][0], groups[2][0]),
        groups=groups,
    )
    assert parcel_json(parcel, SYSTEM_VIEWER)["auto_merged"]["parts"] == [
        list(group) for group in groups
    ]

    await refused(
        hass,
        "undo_merge",
        {"parcel_id": box, "origins": ["msg:other#0"]},
        "unknown_origin",
    )
    await call(hass, "undo_merge", {"parcel_id": box, "origins": ["msg:order2#0"]})

    assert "msg:order2#0" not in parcel.origins
    assert parcel.auto_merged is not None
    assert parcel.auto_merged.all_origins == {"msg:order1#0", "msg:order3#0"}
    assert len(engine.data.parcels) == 2
    await call(hass, "undo_merge", {"parcel_id": box})
    assert parcel.auto_merged is None
    assert len(engine.data.parcels) == 4

    first, second = (
        apply_contribution(engine.data, item, now).parcel_id
        for item in (
            contribution("msg:dhl#0", carrier="dhl", number=DHL_NUMBER, time=now),
            contribution("msg:gls#0", carrier="gls", number=LOOSE_NUMBER, time=now),
        )
    )
    await call(hass, "merge", {"parcel_ids": [box, first, second]})
    await call(
        hass,
        "undo_merge",
        {"parcel_id": box, "by_hand": True, "origins": ["msg:gls#0"]},
    )
    assert parcel.hand_merged is not None
    assert parcel.hand_merged.groups == (("msg:dhl#0",),)
    assert "msg:gls#0" not in parcel.origins


async def test_a_merge_by_hand_is_not_news(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """A merge by hand and its Undo fire no events; news after it does (#49).

    The parcel merged in is out for delivery today: the merged parcel takes
    its status and day quietly, and gives them back quietly. The parcel
    taken out has a new ID: that's a parcel added.
    """
    now = dt_util.utcnow()
    today, tomorrow = date(2026, 11, 17), date(2026, 11, 18)
    shop, carrier = (
        apply_contribution(engine.data, item, now).parcel_id
        for item in (
            contribution(
                "msg:shop#0",
                carrier="ctt",
                number=CTT_NUMBER,
                time=now - timedelta(hours=2),
                eta=Eta(start=tomorrow, end=tomorrow),
            ),
            contribution(
                "msg:out#0",
                kind=MailKind.OUT_FOR_DELIVERY,
                carrier="dhl",
                number=DHL_NUMBER,
                time=now - timedelta(minutes=30),
                eta=Eta(start=today, end=today),
            ),
        )
    )
    assert shop is not None
    assert carrier is not None
    engine.async_changed()
    events = {
        name: async_capture_events(hass, name)
        for name in (
            EVENT_PARCEL_ADDED,
            EVENT_STATUS_CHANGED,
            EVENT_ETA_CHANGED,
            EVENT_DELIVERED,
        )
    }

    await call(hass, "merge", {"parcel_ids": [shop, carrier]})
    state = engine.data.parcels[shop].state
    assert (state.status, state.eta) == (
        ParcelStatus.OUT_FOR_DELIVERY,
        Eta(start=today, end=today),
    )
    await call(hass, "undo_merge", {"parcel_id": shop})
    await hass.async_block_till_done()
    assert {name: len(fired) for name, fired in events.items()} == {
        EVENT_PARCEL_ADDED: 1,
        EVENT_STATUS_CHANGED: 0,
        EVENT_ETA_CHANGED: 0,
        EVENT_DELIVERED: 0,
    }
    (back,) = (pid for pid in engine.data.parcels if pid not in (shop, carrier))
    assert events[EVENT_PARCEL_ADDED][0].data["parcel_id"] == back

    await call(hass, "merge", {"parcel_ids": [shop, back]})
    delivered = contribution(
        "msg:delivered#0",
        kind=MailKind.DELIVERED,
        carrier="dhl",
        number=DHL_NUMBER,
        time=dt_util.utcnow(),
    )
    assert (
        apply_contribution(engine.data, delivered, dt_util.utcnow()).parcel_id == shop
    )
    engine.async_changed()
    await hass.async_block_till_done()
    assert [event.data["parcel_id"] for event in events[EVENT_STATUS_CHANGED]] == [shop]
    assert [event.data["parcel_id"] for event in events[EVENT_DELIVERED]] == [shop]


async def test_a_delivery_time_the_carriers_email_corrects_is_not_news(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """17TRACK dates a delivery an hour early; the carrier's own e-mail,
    read later, states the time: the parcel takes it, and that isn't news
    (#53)."""
    now = dt_util.utcnow()
    tracked, stated = now - timedelta(minutes=80), now - timedelta(minutes=20)
    parcel_id = apply_contribution(
        engine.data,
        contribution(
            "msg:shipped#0",
            carrier="dhl",
            number=DHL_NUMBER,
            time=now - timedelta(days=1),
            label="dhl.com",
        ),
        now,
    ).parcel_id
    assert parcel_id is not None
    tracker = Contribution(
        origin=Origin(
            id="17t:dhl",
            source=Source.SEVENTEENTRACK,
            time=tracked,
            carrier="dhl",
            tracking_number=DHL_NUMBER,
        ),
        events=[
            ParcelEvent(
                time=tracked,
                source=Source.SEVENTEENTRACK,
                status=ParcelStatus.DELIVERED,
                kind=MailKind.DELIVERED,
            )
        ],
    )
    assert apply_contribution(engine.data, tracker, now).parcel_id == parcel_id
    engine.async_changed()
    await hass.async_block_till_done()
    assert engine.data.parcels[parcel_id].state.delivered_at == tracked
    events = {
        name: async_capture_events(hass, name)
        for name in (EVENT_STATUS_CHANGED, EVENT_DELIVERED, EVENT_ETA_CHANGED)
    }

    mail = contribution(
        "msg:delivered#0",
        kind=MailKind.DELIVERED,
        carrier="dhl",
        number=DHL_NUMBER,
        time=now - timedelta(minutes=15),
        label="dhl.com",
    )
    mail.events[0].time = stated
    assert apply_contribution(engine.data, mail, now).parcel_id == parcel_id
    engine.async_changed()
    await hass.async_block_till_done()

    state = engine.data.parcels[parcel_id].state
    assert (state.delivered_at, state.status_time) == (stated, stated)
    assert {name: len(fired) for name, fired in events.items()} == {
        EVENT_STATUS_CHANGED: 0,
        EVENT_DELIVERED: 0,
        EVENT_ETA_CHANGED: 0,
    }


async def test_splitting_what_a_merge_by_hand_brought_is_not_news(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """Split of exactly what a merge by hand brought is that merge's Undo:
    it fires only the parcel added for what leaves, and the merge record is
    gone (#49 review 5)."""
    now = dt_util.utcnow()
    today, tomorrow = date(2026, 11, 17), date(2026, 11, 18)
    shop, carrier = (
        apply_contribution(engine.data, item, now).parcel_id
        for item in (
            contribution(
                "msg:shop#0",
                carrier="ctt",
                number=CTT_NUMBER,
                time=now - timedelta(hours=2),
                eta=Eta(start=tomorrow, end=tomorrow),
            ),
            contribution(
                "msg:out#0",
                kind=MailKind.OUT_FOR_DELIVERY,
                carrier="dhl",
                number=DHL_NUMBER,
                time=now - timedelta(minutes=30),
                eta=Eta(start=today, end=today),
            ),
        )
    )
    assert shop is not None
    assert carrier is not None
    engine.async_changed()
    await call(hass, "merge", {"parcel_ids": [shop, carrier]})
    await hass.async_block_till_done()
    events = {
        name: async_capture_events(hass, name)
        for name in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_ETA_CHANGED)
    }

    await call(hass, "split", {"parcel_id": shop, "origins": ["msg:out#0"]})
    await hass.async_block_till_done()

    assert {name: len(fired) for name, fired in events.items()} == {
        EVENT_PARCEL_ADDED: 1,
        EVENT_STATUS_CHANGED: 0,
        EVENT_ETA_CHANGED: 0,
    }
    assert engine.data.parcels[shop].hand_merged is None
    assert engine.data.parcels[shop].state.status is ParcelStatus.SHIPPED


async def test_an_order_an_undo_gives_back_takes_its_first_date_quietly(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """An order taken out of a box by Undo of a merge by hand may come back
    without a date for a moment: its first date isn't news, as a new
    parcel's isn't, but its next change is (#49 review). An order that was
    never merged still tells its first date."""
    now = dt_util.utcnow()
    today, tomorrow = date(2026, 11, 17), date(2026, 11, 18)
    later = tomorrow + timedelta(days=1)
    box, order, other = (
        apply_contribution(engine.data, item, now).parcel_id
        for item in (
            contribution(
                "msg:out#0",
                kind=MailKind.OUT_FOR_DELIVERY,
                carrier="dhl",
                number=DHL_NUMBER,
                time=now - timedelta(minutes=30),
                eta=Eta(start=today, end=today),
            ),
            contribution(
                "msg:order#0",
                kind=MailKind.ORDER,
                merchant="Loja Exemplo",
                orders=("A-1001",),
                time=now - timedelta(hours=1),
            ),
            contribution(
                "msg:other#0",
                kind=MailKind.ORDER,
                merchant="Loja Exemplo",
                orders=("A-1002",),
                time=now - timedelta(hours=1),
            ),
        )
    )
    assert box is not None
    assert order is not None
    assert other is not None
    engine.async_changed()
    await hass.async_block_till_done()
    fired = async_capture_events(hass, EVENT_ETA_CHANGED)

    await call(hass, "merge", {"parcel_ids": [box, order]})
    await call(hass, "undo_merge", {"parcel_id": box, "by_hand": True})
    await hass.async_block_till_done()
    (back,) = (pid for pid in engine.data.parcels if pid not in (box, other))
    assert engine.data.parcels[back].state.eta is None

    def dated(origin_id: str, number: str, day: date, minutes_ago: int) -> None:
        item = contribution(
            origin_id,
            merchant="Loja Exemplo",
            orders=(number,),
            time=dt_util.utcnow() - timedelta(minutes=minutes_ago),
            eta=Eta(start=day, end=day),
        )
        apply_contribution(engine.data, item, dt_util.utcnow())

    dated("msg:dated#0", "A-1001", tomorrow, 20)
    dated("msg:other2#0", "A-1002", tomorrow, 20)
    engine.async_changed()
    await hass.async_block_till_done()
    assert [event.data["parcel_id"] for event in fired] == [other]

    dated("msg:moved#0", "A-1001", later, 10)
    engine.async_changed()
    await hass.async_block_till_done()
    assert [event.data["parcel_id"] for event in fired] == [other, back]


async def test_a_merge_by_hand_moves_no_parcel_in_the_daily_notification(
    hass: HomeAssistant, engine: ParcelsEngine, freezer: FrozenDateTimeFactory
) -> None:
    """Merged with tomorrow's parcel, today's leaves the day: no "Moved to" (#49).

    A delay that a carrier's e-mail tells is still told as one.
    """
    now = dt_util.utcnow()
    today, tomorrow = date(2026, 11, 17), date(2026, 11, 18)

    async def settle() -> str | None:
        freezer.tick(timedelta(seconds=15))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
        notification = _async_get_or_create_notifications(hass).get(
            PERSISTENT_NOTIFICATION_ID
        )
        return notification["message"] if notification is not None else None

    shop, carrier, delayed = (
        apply_contribution(engine.data, item, now).parcel_id
        for item in (
            contribution(
                "msg:shop#0",
                carrier="ctt",
                number=CTT_NUMBER,
                merchant="Loja Exemplo",
                time=now - timedelta(hours=2),
                eta=Eta(start=today, end=today),
            ),
            contribution(
                "msg:dpd#0",
                carrier="dpd",
                number="09981122334455",
                merchant="Loja Exemplo",
                time=now - timedelta(hours=1),
                eta=Eta(start=tomorrow, end=tomorrow),
            ),
            contribution(
                "msg:zara#0",
                carrier="dhl",
                number=DHL_NUMBER,
                merchant="Zara",
                time=now - timedelta(hours=2),
                eta=Eta(start=today, end=today),
            ),
        )
    )
    engine.async_changed()
    message = await settle()
    assert message is not None
    assert "Loja Exemplo" in message
    assert "Zara" in message

    await call(hass, "merge", {"parcel_ids": [shop, carrier]})
    assert engine.data.parcels[shop].state.eta == Eta(start=tomorrow, end=tomorrow)
    message = await settle()
    assert message is not None
    assert "Loja Exemplo" not in message
    assert "Moved to" not in message

    late = contribution(
        "msg:zara#1",
        carrier="dhl",
        number=DHL_NUMBER,
        time=dt_util.utcnow(),
        eta=Eta(start=tomorrow, end=tomorrow),
    )
    assert apply_contribution(engine.data, late, dt_util.utcnow()).parcel_id == delayed
    engine.async_changed()
    message = await settle()
    assert message is not None
    assert "Zara" in message
    assert "Moved to tomorrow" in message


async def test_split(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """An origin can move to a new parcel when something stays behind."""
    parcel_id = await add(hass, CTT_NUMBER)
    other = await add(hass, DHL_NUMBER, carrier="dhl")
    await call(hass, "merge", {"parcel_ids": [parcel_id, other]})
    await call(hass, "update", {"parcel_id": parcel_id, "merchant": "Worten"})
    parcel = engine.data.parcels[parcel_id]
    edit = f"man:{parcel_id}"
    ctt_origin = origin_with(parcel, CTT_NUMBER)
    dhl_origin = origin_with(parcel, DHL_NUMBER)
    assert set(parcel.origins) == {edit, ctt_origin, dhl_origin}

    for origins, key in (
        ([edit], "unknown_origin"),
        (["man:p_missing"], "unknown_origin"),
        ([ctt_origin, dhl_origin], "nothing_left"),
    ):
        await refused(hass, "split", {"parcel_id": parcel_id, "origins": origins}, key)
    with pytest.raises(p.Invalid):
        await call(hass, "split", {"parcel_id": parcel_id, "origins": []})

    result = await call(
        hass,
        "split",
        {"parcel_id": parcel_id, "origins": [dhl_origin]},
        response=True,
    )
    assert result is not None
    new = engine.data.parcels[result["parcel_id"]]
    assert list(new.origins) == [dhl_origin]
    assert new.state.tracking_number == DHL_NUMBER
    assert set(parcel.origins) == {edit, ctt_origin}


async def test_split_shared_number(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """Origins with the same number stay together."""
    parcel_id = await add(hass, CTT_NUMBER)
    now = dt_util.utcnow()
    email = contribution("msg:ctt#0", carrier="ctt", number=CTT_NUMBER)
    assert apply_contribution(engine.data, email, now).parcel_id == parcel_id
    engine.async_changed()
    _, second = engine.data.parcels[parcel_id].origins

    await refused(
        hass,
        "split",
        {"parcel_id": parcel_id, "origins": [second]},
        "shared_number",
    )


async def test_split_shared_shipment(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """Amazon's e-mail without a number stays with its shipment's package."""
    now = dt_util.utcnow()
    shipment = {
        "label": "amazon.es",
        "merchant": "Amazon.es",
        "orders": ["406-7654321-7654321"],
        "shipment_id": "Hq4Wn7Pz2",
    }
    applied = [
        apply_contribution(
            engine.data,
            contribution(
                origin_id, time=now - timedelta(hours=hours), **shipment, **number
            ),
            now,
        )
        for origin_id, hours, number in (
            ("msg:box#0", 2, {}),
            ("msg:numbered#0", 1, {"carrier": "ctt", "number": "RR102030405PT"}),
        )
    ]
    parcel_id = applied[0].parcel_id
    assert parcel_id is not None
    assert applied[1].parcel_id == parcel_id
    engine.async_changed()

    await refused(
        hass,
        "split",
        {"parcel_id": parcel_id, "origins": ["msg:box#0"]},
        "shared_shipment",
    )


async def test_undo_merge(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """An automatic merge can be undone once."""
    parcel_id = await add(hass, LOOSE_NUMBER, carrier="dhl")
    email = contribution("msg:gls#0", carrier="gls", number=LOOSE_NUMBER)
    assert apply_contribution(engine.data, email, dt_util.utcnow()).parcel_id == (
        parcel_id
    )
    engine.async_changed()
    parcel = engine.data.parcels[parcel_id]
    assert parcel.auto_merged is not None
    merged = parcel.auto_merged.origin

    await call(hass, "undo_merge", {"parcel_id": parcel_id})

    assert parcel.auto_merged is None
    assert merged not in parcel.origins
    (restored,) = (p for pid, p in engine.data.parcels.items() if pid != parcel_id)
    assert list(restored.origins) == [merged]
    assert restored.state.carrier == "gls"
    await refused(hass, "undo_merge", {"parcel_id": parcel_id}, "nothing_to_undo")


async def test_confirm_merge(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """Confirming an automatic merge keeps the parcels together."""
    parcel_id = await add(hass, LOOSE_NUMBER, carrier="dhl")
    email = contribution("msg:gls#0", carrier="gls", number=LOOSE_NUMBER)
    apply_contribution(engine.data, email, dt_util.utcnow())
    engine.async_changed()

    await call(hass, "update", {"parcel_id": parcel_id, "confirm_merge": True})

    parcel = engine.data.parcels[parcel_id]
    assert parcel.auto_merged is None
    assert len(parcel.origins) == 2
    await refused(hass, "undo_merge", {"parcel_id": parcel_id}, "nothing_to_undo")


async def test_inferred_delivery(hass: HomeAssistant, engine: ParcelsEngine) -> None:
    """An inferred delivery can be kept, or undone once and not inferred again.

    Two Amazon orders were due on 12 November and the carrier delivered an
    Amazon parcel on the 13th, so both count as delivered, without merging.
    Undoing a kept delivery brings back the inferred one. Taking an inferred
    one back tells nobody: nobody was told of it.
    """
    data = engine.data
    now = dt_util.utcnow()
    delivered = dt_util.parse_datetime("2026-11-13 10:40:00+00:00")
    assert delivered is not None
    apply_contribution(
        data,
        contribution(
            "msg:carrier#0",
            kind=MailKind.DELIVERED,
            time=delivered,
            carrier="ctt_expresso",
            number="EX123456789012",
            merchant="Amazon",
            label="cttexpresso.pt",
        ),
        now,
    )
    kept, undone = (
        apply_contribution(
            data,
            contribution(
                f"msg:order{n}#0",
                time=delivered - timedelta(days=2, hours=n),
                merchant="Amazon.es",
                orders=[f"171-000000{n}-000000{n}"],
                eta=Eta(start=date(2026, 11, 12), end=date(2026, 11, 12)),
                label="amazon.es",
            ),
            now,
        ).parcel_id
        for n in (1, 2)
    )
    assert kept != undone

    engine.async_changed()

    assert len(data.parcels) == 3
    for parcel_id in (kept, undone):
        state = data.parcels[parcel_id].state
        assert state.status is ParcelStatus.DELIVERED
        assert state.inferred

    await call(hass, "update", {"parcel_id": kept, "confirm_delivery": True})
    state = data.parcels[kept].state
    assert state.status is ParcelStatus.DELIVERED
    assert not state.inferred
    await call(hass, "undo_delivery", {"parcel_id": kept})
    state = data.parcels[kept].state
    assert state.status is ParcelStatus.DELIVERED
    assert state.inferred

    events = [
        async_capture_events(hass, event)
        for event in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED)
    ]
    await call(hass, "undo_delivery", {"parcel_id": undone})
    await hass.async_block_till_done()
    parcel = data.parcels[undone]
    assert parcel.state.status is ParcelStatus.SHIPPED
    assert parcel.delivery_rejected
    assert events == [[], [], []]
    engine.async_changed()
    assert parcel.state.status is ParcelStatus.SHIPPED
    await refused(hass, "undo_delivery", {"parcel_id": undone}, "no_delivery_to_undo")


# -- E-mails ------------------------------------------------------------------


async def test_refresh(hass: HomeAssistant, mail: Mail) -> None:
    """Refresh reads new mail now."""
    engine, client = mail
    client.add("common/german_shop_dhl.eml")
    syncs = len(client.syncs)

    await call(hass, "refresh")
    await hass.async_block_till_done()

    assert len(client.syncs) == syncs + 1
    assert "german_shop_dhl.eml" in client.fetches
    assert len(engine.data.review) == 2


async def test_reprocess(hass: HomeAssistant, mail: Mail) -> None:
    """Reprocessing downloads the e-mails again and decides anew."""
    engine, client = mail
    (parcel,) = engine.data.parcels.values()
    (review,) = engine.data.review.values()
    (filtered,) = engine.data.filtered.values()
    client.fetches.clear()

    await call(hass, "reprocess", {"parcel_id": parcel.id})
    await call(hass, "reprocess", {"review_id": review.id})
    await call(hass, "reprocess", {"filtered_id": filtered.id, "use_ai": False})

    assert client.fetches == [
        "ctt_in_transit_pt.eml",
        "small_shop_ctt.eml",
        "unknown_phone_only.eml",
    ]
    data = engine.data
    assert [p.state.tracking_number for p in data.parcels.values()] == [CTT_NUMBER]
    assert [item.sender_domain for item in data.review.values()] == [SHOP]
    assert [item.sender_domain for item in data.filtered.values()] == [FILTERED_SENDER]


async def test_reprocess_refused(hass: HomeAssistant, mail: Mail) -> None:
    """Reprocessing needs a known item with an e-mail, and the AI to use it."""
    engine, client = mail
    (parcel,) = engine.data.parcels.values()
    manual = await add(hass, DHL_NUMBER, carrier="dhl")
    fetches = list(client.fetches)

    for data, key in (
        ({"parcel_id": manual}, "no_messages"),
        ({"parcel_id": parcel.id, "use_ai": True}, "ai_not_configured"),
        ({"parcel_id": "p_missing"}, "unknown_parcel"),
        ({"review_id": "r_missing"}, "unknown_review"),
        ({"filtered_id": "f_missing"}, "unknown_filtered"),
    ):
        await refused(hass, "reprocess", data, key)
    for data in ({}, {"parcel_id": parcel.id, "review_id": "r_1"}):
        with pytest.raises(p.Invalid):
            await call(hass, "reprocess", data)
    assert client.fetches == fetches


async def test_reprocess_deleted_mail(hass: HomeAssistant, mail: Mail) -> None:
    """When the e-mail is gone, the error says so and the parcel stays."""
    engine, client = mail
    (parcel,) = engine.data.parcels.values()
    client.delete("ctt_in_transit_pt.eml")

    with pytest.raises(HomeAssistantError) as err:
        await call(hass, "reprocess", {"parcel_id": parcel.id})

    assert not isinstance(err.value, ServiceValidationError)
    assert err.value.translation_key == "message_gone"
    assert list(engine.data.parcels) == [parcel.id]


async def test_reprocess_mail_the_parsers_fail_on(
    hass: HomeAssistant, mail: Mail, caplog: pytest.LogCaptureFixture
) -> None:
    """When the parsers fail on the e-mail, the error says so and the parcel stays."""
    engine, _ = mail
    (parcel,) = engine.data.parcels.values()
    origins = dict(parcel.origins)
    fail = AsyncMock(side_effect=ValueError("Rua Secreta 99"))

    with (
        patch.object(ParcelsEngine, "async_parse", fail),
        pytest.raises(HomeAssistantError) as err,
    ):
        await call(hass, "reprocess", {"parcel_id": parcel.id})

    assert not isinstance(err.value, ServiceValidationError)
    assert err.value.translation_key == "message_unreadable"
    assert list(engine.data.parcels) == [parcel.id]
    assert engine.data.parcels[parcel.id].origins == origins
    assert "Rua Secreta" not in caplog.text


async def test_reprocess_reads_the_email_into_its_parcel(
    hass: HomeAssistant, mail: Mail, hass_admin_user: MockUser, sam: User
) -> None:
    """Reading an e-mail again keeps its parcel: the ID, privacy and flags."""
    engine, _ = mail
    (parcel,) = engine.data.parcels.values()
    (origin_id,) = parcel.origins
    await call(
        hass, "update", {"parcel_id": parcel.id, "private": True}, user=hass_admin_user
    )
    await call(hass, "archive", {"parcel_id": parcel.id}, user=hass_admin_user)
    parcel.delivery_rejected = True
    flag = AutoMerge(origin_id, dt_util.utcnow(), REASON_SAME_MERCHANT_ETA)
    parcel.auto_merged = flag
    archived = parcel.archived
    assert archived is not None
    events = [
        async_capture_events(hass, event)
        for event in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED)
    ]

    await call(hass, "reprocess", {"parcel_id": parcel.id}, user=hass_admin_user)
    await hass.async_block_till_done()

    (again,) = engine.data.parcels.values()
    assert again.id == parcel.id
    assert list(again.origins) == [origin_id]
    assert (again.private, again.archived, again.delivery_rejected) == (
        True,
        archived,
        True,
    )
    assert again.auto_merged == flag
    assert not viewer_for(hass, sam).can_see(again)
    assert events == [[], [], []]
    assert not engine.data.messages[again.origins[origin_id].message].shells


async def test_reprocess_keeps_the_rest_of_the_parcel(
    hass: HomeAssistant, mail: Mail, hass_admin_user: MockUser, sam: User
) -> None:
    """An e-mail read again goes back to the parcel it shares with others."""
    engine, _ = mail
    (parcel,) = engine.data.parcels.values()
    (origin_id,) = parcel.origins
    now = dt_util.utcnow()
    linked = apply_contribution(
        engine.data,
        contribution(
            "msg:order#0",
            kind=MailKind.ORDER,
            time=now - timedelta(days=1),
            merchant="Loja Exemplo",
            orders=("#1001",),
            owner=OWNER,
        ),
        now,
    )
    assert linked.parcel_id is not None
    merge_parcels(engine.data, parcel.id, [linked.parcel_id], now)
    flag = AutoMerge("msg:order#0", now, REASON_SAME_MERCHANT_ETA)
    parcel.auto_merged = flag
    await call(
        hass, "update", {"parcel_id": parcel.id, "private": True}, user=hass_admin_user
    )

    await call(hass, "reprocess", {"parcel_id": parcel.id}, user=hass_admin_user)

    (again,) = engine.data.parcels.values()
    assert again.id == parcel.id
    assert set(again.origins) == {origin_id, "msg:order#0"}
    assert again.state.tracking_number == CTT_NUMBER
    assert again.private
    assert again.auto_merged == flag
    assert not viewer_for(hass, sam).can_see(again)


async def test_reprocess_keeps_a_merge_by_hand(
    hass: HomeAssistant, mail: Mail, hass_admin_user: MockUser
) -> None:
    """An e-mail merged in by hand and read again can still be taken out (#49)."""
    engine, _ = mail
    (parcel,) = engine.data.parcels.values()
    (origin_id,) = parcel.origins
    other = await add(hass, DHL_NUMBER, carrier="dhl")
    await call(hass, "merge", {"parcel_ids": [other, parcel.id]})

    await call(hass, "reprocess", {"parcel_id": other}, user=hass_admin_user)

    merged = engine.data.parcels[other]
    assert merged.hand_merged is not None
    assert merged.hand_merged.groups == ((origin_id,),)
    await call(hass, "undo_merge", {"parcel_id": other})
    assert origin_id not in merged.origins
    assert len(engine.data.parcels) == 2


async def test_reprocess_keeps_the_edits(
    hass: HomeAssistant, mail: Mail, hass_admin_user: MockUser
) -> None:
    """A parcel the user edited is read again with the edits, not beside them."""
    engine, _ = mail
    (parcel,) = engine.data.parcels.values()
    await call(
        hass,
        "update",
        {"parcel_id": parcel.id, "pickup_point": "Locker 12"},
        user=hass_admin_user,
    )

    await call(hass, "reprocess", {"parcel_id": parcel.id}, user=hass_admin_user)

    (again,) = engine.data.parcels.values()
    assert again.id == parcel.id
    assert (again.state.tracking_number, again.state.pickup_point) == (
        CTT_NUMBER,
        "Locker 12",
    )


async def test_reprocess_of_a_delivered_parcel_tells_nobody_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mail: Mail
) -> None:
    """Automations hear of the delivery once, not again when it is read again."""
    engine, client = mail
    freezer.move_to("2026-11-17 12:00:00+00:00")
    client.add("carriers/ctt_delivered_pt.eml")
    delivered = async_capture_events(hass, EVENT_DELIVERED)
    await call(hass, "refresh")
    await hass.async_block_till_done()
    (parcel,) = (
        parcel
        for parcel in engine.data.parcels.values()
        if parcel.state.status is ParcelStatus.DELIVERED
    )
    assert len(delivered) == 1
    events = [
        async_capture_events(hass, event)
        for event in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED)
    ]

    await call(hass, "reprocess", {"parcel_id": parcel.id})
    await hass.async_block_till_done()

    assert engine.data.parcels[parcel.id].state.status is ParcelStatus.DELIVERED
    assert events == [[], [], []]


@pytest.mark.parametrize("how", ["reprocess", "accept", "check_again"])
async def test_a_delivery_read_again_as_on_its_way_is_news(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, persons: None, how: str
) -> None:
    """A carrier's e-mail read as delivered by mistake, then read right
    days later, takes the delivery back: automations told of it hear of the
    status it goes back to, however old that news is. Reading it again, under
    review or checking the parcel again, and not the delivery again."""
    client = FakeMailClient()
    add_hub(hass)
    add_mailbox(hass)
    parse = ParcelsEngine.async_parse

    async def misread(engine: ParcelsEngine, *args: Any) -> Any:
        result = await parse(engine, *args)
        shipments = [
            dataclasses.replace(shipment, kind=MailKind.DELIVERED, eta=None)
            for shipment in result.shipments
        ]
        return dataclasses.replace(result, kind=MailKind.DELIVERED, shipments=shipments)

    async def unsure(engine: ParcelsEngine, *args: Any) -> Any:
        return dataclasses.replace(await parse(engine, *args), confidence=0.5)

    freezer.move_to("2026-11-17 08:30:00+00:00")
    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        client.add(CTT_MAIL)
        with patch.object(ParcelsEngine, "async_parse", misread):
            await call(hass, "refresh")
            await hass.async_block_till_done()
        (parcel_id,) = engine.data.parcels
        assert engine.data.parcels[parcel_id].state.status is ParcelStatus.DELIVERED
        events = [
            async_capture_events(hass, event)
            for event in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED)
        ]
        freezer.move_to("2026-11-19 12:00:00+00:00")

        if how == "check_again":
            await engine.async_check_again(parcel_id)
        elif how == "accept":
            with patch.object(ParcelsEngine, "async_parse", unsure):
                await call(hass, "reprocess", {"parcel_id": parcel_id})
            await hass.async_block_till_done()
            parcel = engine.data.parcels[parcel_id]
            assert parcel.state.status is ParcelStatus.DELIVERED
            (review,) = engine.data.review.values()
            engine.review_accept(review.id)
        else:
            await call(hass, "reprocess", {"parcel_id": parcel_id})
        await hass.async_block_till_done()

    added, changed, delivered = events
    assert engine.data.parcels[parcel_id].state.status is ParcelStatus.IN_TRANSIT
    assert (added, delivered) == ([], [])
    assert [
        (event.data["parcel_id"], event.data["status"], event.data["previous_status"])
        for event in changed
    ] == [(parcel_id, "in_transit", "delivered")]


# CTT's e-mail about two parcels in one locker, read before as two deliveries.
TWO_PARCELS = (
    f"O objeto {CTT_NUMBER} foi levantado no Cacifo CTT Bloco B. O objeto "
    "RR000984021PT continua à sua espera no mesmo cacifo."
)


@pytest.mark.parametrize("how", ["accept", "reordered"])
async def test_an_email_read_again_takes_each_parcel_back_to_its_own(
    hass: HomeAssistant, persons: None, how: str
) -> None:
    """An e-mail about two parcels goes back to each one's parcel by its
    number, whatever its place in the new reading. Here, accepted under
    review, it names only the parcel still waiting: the other goes back to
    what its carrier said. Or it names both in the other order."""
    client = FakeMailClient()
    add_hub(hass)
    add_mailbox(hass)
    parse = ParcelsEngine.async_parse
    message = dataclasses.replace(
        load_message(CTT_MAIL),
        subject=(
            "A sua encomenda foi levantada"
            if how == "accept"
            else "Informação sobre a sua encomenda"
        ),
        text=f"Olá Alex,\n\n{TWO_PARCELS}\n",
        links=(),
        message_id="<pickup@mail.example.com>",
        provider_id="pickup",
        date=datetime(2026, 11, 17, 9, 0, tzinfo=dt_util.UTC),
        received=datetime(2026, 11, 17, 9, 1, tzinfo=dt_util.UTC),
    )

    async def read_before(engine: ParcelsEngine, read: Any, *args: Any) -> Any:
        if read.provider_id != message.provider_id:
            return await parse(engine, read, *args)
        if how == "accept":
            return await parse(
                engine,
                dataclasses.replace(read, subject="Informação sobre a sua encomenda"),
                *args,
            )
        result = await parse(engine, read, *args)
        return dataclasses.replace(result, shipments=result.shipments[::-1])

    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        client.add(CTT_MAIL)
        client.add(message)
        with patch.object(ParcelsEngine, "async_parse", read_before):
            await call(hass, "refresh")
            await hass.async_block_till_done()
        parcels = {p.state.tracking_number: p.id for p in engine.data.parcels.values()}
        assert {
            p.state.tracking_number: p.state.status
            for p in engine.data.parcels.values()
        } == {
            CTT_NUMBER: ParcelStatus.DELIVERED,
            "RR000984021PT": ParcelStatus.DELIVERED,
        }
        events = [
            async_capture_events(hass, event)
            for event in (EVENT_PARCEL_ADDED, EVENT_STATUS_CHANGED, EVENT_DELIVERED)
        ]

        await call(hass, "reprocess", {"parcel_id": parcels[CTT_NUMBER]})
        await hass.async_block_till_done()
        if how == "accept":
            (review,) = engine.data.review.values()
            engine.review_accept(review.id)
            await hass.async_block_till_done()

    statuses = (
        {CTT_NUMBER: "in_transit", "RR000984021PT": "ready_for_pickup"}
        if how == "accept"
        else {}
    )
    assert {
        p.id: (p.state.tracking_number, p.state.status.value)
        for p in engine.data.parcels.values()
    } == {
        pid: (number, statuses.get(number, "delivered"))
        for number, pid in parcels.items()
    }
    added, changed, delivered = events
    assert (added, delivered) == ([], [])
    assert {
        (event.data["parcel_id"], event.data["status"], event.data["previous_status"])
        for event in changed
    } == {(parcels[number], status, "delivered") for number, status in statuses.items()}


async def test_a_pickup_survey_gainsaid_by_its_text_waits_in_review(
    hass: HomeAssistant, persons: None, freezer: FrozenDateTimeFactory
) -> None:
    """A "you collected it, rate us" survey whose text says the parcel is
    on its way waits in review, suggesting what the text says. The parcel
    keeps its status and nothing is told as delivered."""
    client = FakeMailClient()
    add_hub(hass)
    add_mailbox(hass)
    survey = dataclasses.replace(
        load_message(CTT_MAIL),
        subject="A sua encomenda foi levantada \u2013 diga-nos o que achou",
        text=f"Olá Alex,\n\nEstá a caminho.\nObjeto {CTT_NUMBER}\n",
        links=(),
        message_id="<survey@mail.example.com>",
        provider_id="survey",
        date=datetime(2026, 11, 17, 9, 0, tzinfo=dt_util.UTC),
        received=datetime(2026, 11, 17, 9, 1, tzinfo=dt_util.UTC),
    )
    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        client.add(CTT_MAIL)
        await call(hass, "refresh")
        await hass.async_block_till_done()
        (parcel,) = engine.data.parcels.values()
        assert parcel.state.status is ParcelStatus.IN_TRANSIT
        events = [
            async_capture_events(hass, event)
            for event in (EVENT_STATUS_CHANGED, EVENT_DELIVERED)
        ]
        client.add(survey)
        freezer.tick(timedelta(minutes=1))
        async_fire_time_changed(hass)
        await call(hass, "refresh")
        await hass.async_block_till_done()

    assert parcel.state.status is ParcelStatus.IN_TRANSIT
    (review,) = engine.data.review.values()
    assert review.suggestion is not None
    assert (review.suggestion.kind, review.suggestion.tracking_numbers) == (
        MailKind.IN_TRANSIT,
        (CTT_NUMBER,),
    )
    assert events == [[], []]


# CTT's surveys about a delivery on an earlier day, which they name.
SURVEYS = {
    "day": "O objeto RR123456785PT foi entregue a 4 de novembro. "
    "Que nota de 0 a 10 dá à entrega?",
    "yesterday": "O objeto RR123456785PT foi entregue ontem às 18:40. "
    "Responda a 3 perguntas sobre a entrega.",
}
# When CTT_MAIL was sent.
CTT_SENT = datetime.fromisoformat("2026-11-17T08:05:00+00:00")


@pytest.mark.parametrize(
    ("survey", "overrides", "status", "when", "news"),
    [
        ("day", None, ParcelStatus.DELIVERED, date(2026, 11, 4), False),
        (
            "day",
            {"kind": "delivered", "carrier": "ctt"},
            ParcelStatus.DELIVERED,
            date(2026, 11, 4),
            False,
        ),
        (
            "yesterday",
            None,
            ParcelStatus.DELIVERED,
            datetime.fromisoformat("2026-11-16T18:40:00+00:00"),
            True,
        ),
        ("day", {"kind": "in_transit"}, ParcelStatus.IN_TRANSIT, CTT_SENT, True),
    ],
    ids=["day", "kind_kept", "yesterday", "kind_changed"],
)
async def test_an_accepted_survey_keeps_the_day_it_names(
    hass: HomeAssistant,
    persons: None,
    survey: str,
    overrides: dict[str, Any] | None,
    status: ParcelStatus,
    when: date | datetime,
    news: bool,
) -> None:
    """A survey about a delivery on an earlier day waits in review; accepted,
    the delivery is placed on the day the e-mail names, as when such news is
    read without review, not when the e-mail came. Automations hear of it
    only if it's recent. Changed to other news, that's placed when the e-mail
    was sent."""
    client = FakeMailClient()
    add_hub(hass)
    add_mailbox(hass)
    message = dataclasses.replace(
        load_message(CTT_MAIL),
        subject="A sua entrega",
        text=f"Olá Alex,\n\n{SURVEYS[survey]}\n",
        links=(),
    )
    with patch_mail_clients(client):
        engine = await async_setup_parcels(hass)
        client.add(message)
        await call(hass, "refresh")
        await hass.async_block_till_done()
        assert not engine.data.parcels
        (review,) = engine.data.review.values()
        events = [
            async_capture_events(hass, event)
            for event in (EVENT_PARCEL_ADDED, EVENT_DELIVERED)
        ]
        (parcel_id,) = engine.review_accept(review.id, overrides)
        await hass.async_block_till_done()

    state = engine.data.parcels[parcel_id].state
    assert state.status is status
    assert state.status_time is not None
    if isinstance(when, datetime):
        assert (state.status_time, state.status_timeless) == (when, False)
    else:
        assert dt_util.as_local(state.status_time).date() == when
        assert state.status_timeless
    assert not delivered_today(state, today())
    added, delivered = events
    assert [event.data["parcel_id"] for event in added] == [parcel_id] * news
    assert [event.data["parcel_id"] for event in delivered] == (
        [parcel_id] * (news and status is ParcelStatus.DELIVERED)
    )
    assert engine.data.senders["ctt.pt"].corrections == (
        overrides is not None and "in_transit" in overrides.values()
    )


async def test_reprocess_of_an_unverified_email_keeps_its_parcel(
    hass: HomeAssistant, mail: Mail, hass_admin_user: MockUser, sam: User
) -> None:
    """An accepted e-mail from an unknown shop, read again, waits under review.

    Its parcel stays meanwhile; accepting the e-mail again updates that
    parcel, still private.
    """
    engine, _ = mail
    (review,) = engine.data.review.values()
    record = engine.data.messages[review.message]
    (parcel_id,) = (
        touched
        for touched in engine.review_accept(review.id)
        if engine.data.parcels[touched].state.tracking_number == "RR123456785PT"
    )
    await call(
        hass, "update", {"parcel_id": parcel_id, "private": True}, user=hass_admin_user
    )

    await call(hass, "reprocess", {"parcel_id": parcel_id}, user=hass_admin_user)

    assert record.state is MessageState.REVIEW
    (again,) = engine.data.review.values()
    assert parcel_id in engine.data.parcels
    assert not viewer_for(hass, sam).can_see(engine.data.parcels[parcel_id])

    assert engine.review_accept(again.id) == [parcel_id]

    parcel = engine.data.parcels[parcel_id]
    assert parcel.state.tracking_number == "RR123456785PT"
    assert parcel.private
    assert record.state is MessageState.APPLIED
    assert not record.shells


# -- Senders ------------------------------------------------------------------


async def test_trust_sender(hass: HomeAssistant, mail: Mail) -> None:
    """Trusting the sender of an e-mail under review adds what it says."""
    engine, _ = mail
    (review,) = engine.data.review.values()

    result = await call(hass, "trust_sender", {"review_id": review.id}, response=True)
    await async_wait_reprocess(hass)

    assert result == {"domain": SHOP, "added": 0, "rechecking": 1, "kept": 0}
    assert engine.data.senders[SHOP].trusted
    assert not engine.data.review
    numbers = {p.state.tracking_number for p in engine.data.parcels.values()}
    assert numbers == {CTT_NUMBER, "RR123456785PT"}


async def test_ignore_sender(hass: HomeAssistant, mail: Mail) -> None:
    """Ignoring a sender drops its e-mails from review and the filtered list."""
    engine, _ = mail
    (review,) = engine.data.review.values()
    (filtered,) = engine.data.filtered.values()

    by_review = await call(
        hass, "ignore_sender", {"review_id": review.id}, response=True
    )
    by_domain = await call(
        hass, "ignore_sender", {"domain": f" {FILTERED_SENDER.upper()} "}, response=True
    )

    assert by_review == {"domain": SHOP}
    assert by_domain == {"domain": FILTERED_SENDER}
    assert not engine.data.review
    assert not engine.data.filtered
    for item in (review, filtered):
        assert engine.data.messages[item.message].state is MessageState.IGNORED
    assert engine.data.senders[SHOP].ignored
    assert engine.data.senders[FILTERED_SENDER].ignored


async def test_trust_then_ignore_domain(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """A domain can be trusted and ignored without any e-mail from it."""
    trusted = await call(
        hass, "trust_sender", {"domain": "Example-Store.example"}, response=True
    )
    assert trusted == {"domain": "example-store.example"}
    assert engine.data.senders["example-store.example"].trusted

    await call(hass, "ignore_sender", {"domain": "example-store.example"})
    prefs = engine.data.senders["example-store.example"]
    assert prefs.ignored
    assert not prefs.trusted


async def test_unignore_sender(hass: HomeAssistant, mail: Mail) -> None:
    """A sender ignored by mistake is read again, with its recent e-mails."""
    engine, _ = mail
    (review,) = engine.data.review.values()
    await call(hass, "ignore_sender", {"review_id": review.id})

    result = await call(
        hass, "unignore_sender", {"domain": f" {SHOP.upper()} "}, response=True
    )
    await async_wait_reprocess(hass)

    assert result == {"domain": SHOP, "rechecking": 1}
    assert not engine.data.senders[SHOP].ignored
    (again,) = engine.data.review.values()
    assert again.message == review.message
    assert engine.data.messages[review.message].state is MessageState.REVIEW
    err = await refused(hass, "unignore_sender", {"domain": SHOP}, "not_ignored")
    assert err.translation_placeholders == {"domain": SHOP}


async def test_trust_ignored_sender(hass: HomeAssistant, mail: Mail) -> None:
    """Trusting an ignored sender reads its ignored e-mails again, as trusted.

    Every mailbox also looks over its lookback period again, as when the
    sender is no longer ignored.
    """
    engine, client = mail
    (review,) = engine.data.review.values()
    await call(hass, "ignore_sender", {"review_id": review.id})
    client.relist = True

    result = await call(hass, "trust_sender", {"domain": SHOP}, response=True)
    await async_wait_reprocess(hass)

    assert result == {"domain": SHOP}
    prefs = engine.data.senders[SHOP]
    assert prefs.trusted
    assert not prefs.ignored
    assert engine.data.messages[review.message].state is MessageState.APPLIED
    numbers = {p.state.tracking_number for p in engine.data.parcels.values()}
    assert numbers == {CTT_NUMBER, "RR123456785PT"}
    (mailbox,) = engine.mailboxes.values()
    assert mailbox.coordinator is not None
    await mailbox.coordinator.async_refresh()
    assert client.syncs[-1] is None


@pytest.mark.parametrize("service", ["trust_sender", "ignore_sender"])
async def test_known_sender(hass: HomeAssistant, mail: Mail, service: str) -> None:
    """A sender Parcels knows is trusted or ignored only by its domain.

    Ignoring it from one e-mail it couldn't read would stop them all.
    """
    engine, _ = mail
    (review,) = engine.data.review.values()
    # As if a carrier had sent it.
    review.sender_domain = "email.ups.com"

    err = await refused(hass, service, {"review_id": review.id}, "known_sender")

    assert err.translation_placeholders == {"domain": "ups.com"}
    assert review.id in engine.data.review
    assert not engine.data.senders
    assert await call(hass, service, {"domain": "ups.com"}, response=True) == {
        "domain": "ups.com"
    }


@pytest.mark.parametrize(
    ("service", "key"),
    [
        ("trust_sender", "cannot_trust_free_mail"),
        ("ignore_sender", "cannot_ignore_free_mail"),
    ],
)
async def test_free_mail_sender(
    hass: HomeAssistant, engine: ParcelsEngine, service: str, key: str
) -> None:
    """Free mail providers can't be trusted or ignored as a whole."""
    err = await refused(hass, service, {"domain": "gmail.com"}, key)

    assert err.translation_placeholders == {"domain": "gmail.com"}
    assert "gmail.com" not in engine.data.senders
    await refused(hass, service, {"review_id": "r_missing"}, "unknown_review")


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"domain": "localhost"},
        {"domain": "shop .example"},
        {"domain": "-"},
        {"domain": SHOP, "review_id": "r_1"},
    ],
)
@pytest.mark.parametrize(
    "service", ["trust_sender", "ignore_sender", "unignore_sender"]
)
async def test_sender_bad_input(
    hass: HomeAssistant, engine: ParcelsEngine, service: str, data: dict[str, Any]
) -> None:
    """A sender is one domain or one e-mail under review."""
    with pytest.raises(p.Invalid):
        await call(hass, service, data)
    assert not engine.data.senders


# -- Permissions --------------------------------------------------------------


@pytest.mark.parametrize(
    ("service", "data"),
    [
        ("update", {"merchant": "Fnac"}),
        ("update", {"private": False}),
        ("mark_delivered", {}),
        ("archive", {}),
        ("unarchive", {}),
        ("undo_merge", {}),
        ("undo_delivery", {}),
        ("split", {"origins": ["man:p_1"]}),
    ],
)
async def test_private_parcel_refused(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_admin_user: MockUser,
    sam: User,
    service: str,
    data: dict[str, Any],
) -> None:
    """Only the owners may change a private parcel, administrators included."""
    alex_parcel = await add(hass, CTT_NUMBER, user=hass_admin_user, private=True)
    sam_parcel = await add(hass, DHL_NUMBER, user=sam, carrier="dhl", private=True)
    assert engine.data.parcels[alex_parcel].state.owners == (OWNER,)
    assert engine.data.parcels[sam_parcel].state.owners == (OTHER_OWNER,)

    await refused(
        hass, service, {"parcel_id": alex_parcel, **data}, "not_allowed", user=sam
    )
    await refused(
        hass,
        service,
        {"parcel_id": sam_parcel, **data},
        "not_allowed",
        user=hass_admin_user,
    )
    for parcel in engine.data.parcels.values():
        assert parcel.private
        assert parcel.archived is None
        assert parcel.state.status is ParcelStatus.SHIPPED
        assert parcel.state.merchant is None


async def test_private_number_refused(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, sam: User
) -> None:
    """Nobody reaches a private parcel through its number or a merge.

    Added by hand, its number leaves it as it is: it stays private to its
    owner, and "Private parcel" to the adder (#33).
    """
    private = await add(hass, CTT_NUMBER, user=hass_admin_user, private=True)
    mine = await add(hass, DHL_NUMBER, user=sam, carrier="dhl")

    await refused(
        hass, "merge", {"parcel_ids": [mine, private]}, "not_allowed", user=sam
    )
    await refused(
        hass,
        "update",
        {"parcel_id": mine, "tracking_number": CTT_NUMBER},
        "not_allowed",
        user=sam,
    )
    assert set(engine.data.parcels) == {private, mine}
    assert len(engine.data.parcels[private].origins) == 1

    data = {"tracking_number": "rr482915732pt", "merchant": "Worten", "private": True}
    result = await call(hass, "add", data, user=sam, response=True)

    assert result == {"parcel_id": private, "already_tracked": True}
    assert set(engine.data.parcels) == {private, mine}
    parcel = engine.data.parcels[private]
    assert len(parcel.origins) == 1
    assert parcel.private
    assert parcel.state.owners == (OWNER,)
    assert parcel.state.merchant is None
    assert not viewer_for(hass, sam).can_see(parcel)
    # An automation may add to it.
    assert await add(hass, CTT_NUMBER) == private


@pytest.mark.parametrize(
    ("adder", "private"),
    [
        pytest.param("sam", True, id="someone-elses-private"),
        pytest.param("sam", False, id="shared"),
        pytest.param("alex", False, id="own"),
        pytest.param("alex", True, id="own-private"),
    ],
)
async def test_a_number_already_tracked_stays_as_it_is(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_admin_user: MockUser,
    sam: User,
    adder: str,
    private: bool,
) -> None:
    """A hand add of a number already tracked changes nothing on its parcel (#33).

    Someone else's private parcel, a shared one and the adder's own: the
    carrier, shop and Private typed with it don't apply, for anyone, the
    parcel's owners included, who edit it to change it. Nothing joins it,
    so nothing is saved.
    """
    alexs = await add(
        hass, CTT_NUMBER, user=hass_admin_user, merchant="Worten", private=private
    )
    before = engine.data.parcels[alexs].as_dict()
    data = {
        "tracking_number": CTT_NUMBER.lower(),
        "carrier": "dpd",
        "merchant": "Loja do Sam",
        "private": not private,
    }
    user = sam if adder == "sam" else hass_admin_user

    with patch.object(engine, "async_changed", wraps=engine.async_changed) as changed:
        result = await call(hass, "add", data, user=user, response=True)

    changed.assert_not_called()
    assert result == {"parcel_id": alexs, "already_tracked": True}
    assert set(engine.data.parcels) == {alexs}
    parcel = engine.data.parcels[alexs]
    assert parcel.as_dict() == before
    assert (parcel.state.carrier, parcel.state.merchant) == ("ctt", "Worten")
    assert parcel.private is private
    assert parcel.state.owners == (OWNER,)
    assert viewer_for(hass, sam).can_see(parcel) is not private


async def test_a_package_s_own_number_wins_over_its_shipment(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser
) -> None:
    """Of a shipment's packages, a number typed by hand is its own package's (#33).

    Paack's packages share their shipment's reference ("…_1", "…_2", "…_3"):
    the one with the typed number comes back, not a sibling.
    """
    stem = PAACK_ID.split("_")[0]
    now = dt_util.utcnow()
    packages = [
        apply_contribution(
            engine.data,
            contribution(f"msg:paack{i}#0", carrier="paack", number=f"{stem}_{i}"),
            now,
        ).parcel_id
        for i in (1, 2, 3)
    ]
    assert len(set(packages)) == 3
    engine.async_changed()

    result = await call(
        hass,
        "add",
        {"tracking_number": f"{stem}_2"},
        user=hass_admin_user,
        response=True,
    )

    assert result == {"parcel_id": packages[1], "already_tracked": True}


async def test_a_number_tracked_with_another_carrier_stays_as_it_is(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser
) -> None:
    """The same number typed with another carrier is tracked too: its parcel stays."""
    gls = await add(hass, "12345678901", user=hass_admin_user, carrier="gls")
    before = engine.data.parcels[gls].as_dict()

    result = await call(
        hass,
        "add",
        {"tracking_number": "12345678901", "carrier": "dpd"},
        user=hass_admin_user,
        response=True,
    )

    assert result == {"parcel_id": gls, "already_tracked": True}
    assert engine.data.parcels[gls].as_dict() == before


async def test_private_reference_refused(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, sam: User
) -> None:
    """Nobody reaches a private parcel through the Paack shipment it names.

    Added by hand, the shipment joins it as it is (#33).
    """
    private = apply_contribution(
        engine.data,
        contribution(
            "msg:alexmail#0",
            kind=MailKind.OUT_FOR_DELIVERY,
            carrier="paack",
            reference=PAACK_ID.split("_")[0],
            merchant="Loja Exemplo",
            owner=OWNER,
            private=True,
        ),
        dt_util.utcnow(),
    ).parcel_id
    mine = await add(hass, DHL_NUMBER, user=sam, carrier="dhl")

    data = {"parcel_id": mine, "tracking_number": PAACK_ID, "carrier": "paack"}
    await refused(hass, "update", data, "not_allowed", user=sam)

    assert set(engine.data.parcels) == {private, mine}
    assert list(engine.data.parcels[private].origins) == ["msg:alexmail#0"]
    assert engine.data.parcels[mine].state.tracking_number == DHL_NUMBER
    # Added by hand, it joins the parcel as it is (#33).
    result = await call(
        hass, "add", {"tracking_number": PAACK_ID}, user=sam, response=True
    )
    assert result == {"parcel_id": private, "already_tracked": True}
    parcel = engine.data.parcels[private]
    assert parcel.private
    assert parcel.state.owners == (OWNER,)
    assert not viewer_for(hass, sam).can_see(parcel)
    # Its owner may add the order ID: it goes to the parcel.
    assert await add(hass, PAACK_ID, user=hass_admin_user) == private


async def test_private_order_refused(
    hass: HomeAssistant, engine: ParcelsEngine, sam: User
) -> None:
    """An edit can't give a parcel the order of someone else's private parcel.

    Only what the edit adds counts: a parcel that already shares an order
    with it can still be edited.
    """
    now = dt_util.utcnow()
    shop = "Loja Exemplo"
    private = apply_contribution(
        engine.data,
        contribution(
            "msg:alexmail#0",
            carrier="dhl",
            number=DHL_NUMBER,
            merchant=shop,
            orders=("1001",),
            owner=OWNER,
            private=True,
        ),
        now,
    ).parcel_id
    mine = apply_contribution(
        engine.data,
        contribution(
            "msg:sammail#0",
            carrier="ctt",
            number=CTT_NUMBER,
            orders=("1001",),
            owner=OTHER_OWNER,
        ),
        now,
    ).parcel_id
    sharing = apply_contribution(
        engine.data,
        contribution(
            "msg:sammail#1",
            carrier="ups",
            number="1Z999AA10123456784",
            merchant=shop,
            orders=("1001",),
            owner=OTHER_OWNER,
        ),
        now,
    ).parcel_id
    assert len({private, mine, sharing}) == 3

    data = {"parcel_id": mine, "merchant": shop}
    await refused(hass, "update", data, "not_allowed", user=sam)
    assert engine.data.parcels[mine].state.merchant is None

    await call(
        hass, "update", {"parcel_id": sharing, "pickup_point": "Cacifo"}, user=sam
    )
    # Another shop's order 1001 is another order.
    await call(hass, "update", {**data, "merchant": "Example Shop"}, user=sam)
    assert engine.data.parcels[sharing].state.pickup_point == "Cacifo"
    assert engine.data.parcels[mine].state.merchant == "Example Shop"
    # An automation may.
    await call(hass, "update", data)
    assert engine.data.parcels[mine].state.merchant == shop


async def test_number_typed_as_a_private_order_s_refused(
    hass: HomeAssistant, engine: ParcelsEngine, sam: User
) -> None:
    """A number typed as the order of someone else's private parcel is refused.

    The parcel would join it. An automation may add it.
    """
    order = "001234567890"
    private = apply_contribution(
        engine.data,
        contribution(
            "msg:alexmail#0",
            merchant="Loja Exemplo",
            orders=(order,),
            owner=OWNER,
            private=True,
        ),
        dt_util.utcnow(),
    ).parcel_id

    data = {"tracking_number": order, "merchant": "Loja Exemplo"}
    await refused(hass, "add", data, "not_allowed", user=sam)
    assert list(engine.data.parcels) == [private]

    assert await add(hass, order, merchant="Loja Exemplo") == private
    assert list(engine.data.parcels) == [private]


async def test_tracking_number_given_as_a_private_parcel_s_order_refused(
    hass: HomeAssistant, engine: ParcelsEngine, sam: User
) -> None:
    """A tracking number someone else's private parcel has as its order is
    refused: the parcel would join it (#32). An automation may add it."""
    number = "12345678901"
    private = apply_contribution(
        engine.data,
        contribution(
            "msg:alexmail#0",
            carrier="gls",
            merchant="Loja Exemplo",
            orders=(number,),
            owner=OWNER,
            private=True,
        ),
        dt_util.utcnow(),
    ).parcel_id

    data = {"tracking_number": number, "carrier": "gls"}
    await refused(hass, "add", data, "not_allowed", user=sam)
    assert list(engine.data.parcels) == [private]

    assert await add(hass, number, carrier="gls") == private
    assert list(engine.data.parcels) == [private]


async def test_shared_and_own_parcels_allowed(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, sam: User
) -> None:
    """Anyone may change a shared parcel, and owners their private ones.

    A shared parcel merged into a private one is the private one's people's
    alone: its own people see "Private parcel" (#33).
    """
    shared = await add(hass, CTT_NUMBER, user=hass_admin_user)
    private = await add(hass, DHL_NUMBER, user=sam, carrier="dhl", private=True)

    await call(hass, "update", {"parcel_id": shared, "merchant": "Worten"}, user=sam)
    await call(hass, "mark_delivered", {"parcel_id": private}, user=sam)
    result = await call(
        hass, "merge", {"parcel_ids": [private, shared]}, user=sam, response=True
    )

    assert result == {"parcel_id": private}
    parcel = engine.data.parcels[private]
    assert parcel.private
    assert parcel.state.merchant == "Worten"
    assert parcel.state.owners == (OTHER_OWNER,)
    await refused(
        hass, "archive", {"parcel_id": private}, "not_allowed", user=hass_admin_user
    )
    await call(hass, "archive", {"parcel_id": private}, user=sam)
    assert parcel.archived is not None


async def test_private_parcel_without_owner(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser, sam: User
) -> None:
    """A private parcel without owners is for administrators and automations."""
    parcel_id = await add(hass, CTT_NUMBER, private=True)

    await refused(
        hass,
        "update",
        {"parcel_id": parcel_id, "merchant": "Fnac"},
        "not_allowed",
        user=sam,
    )
    await call(
        hass,
        "update",
        {"parcel_id": parcel_id, "merchant": "Fnac"},
        user=hass_admin_user,
    )
    await call(hass, "update", {"parcel_id": parcel_id, "pickup_code": "4711"})

    state = engine.data.parcels[parcel_id].state
    assert (state.merchant, state.pickup_code) == ("Fnac", "4711")


async def test_marked_private_without_owners_it_is_its_markers(
    hass: HomeAssistant, engine: ParcelsEngine, sam: User
) -> None:
    """A parcel no one's mailbox gave, marked private, is its marker's (#33)."""
    parcel_id = await add(hass, CTT_NUMBER)
    assert engine.data.parcels[parcel_id].state.owners == ()

    await call(hass, "update", {"parcel_id": parcel_id, "private": True}, user=sam)

    assert engine.data.parcels[parcel_id].state.owners == (OTHER_OWNER,)


async def test_unknown_user(
    hass: HomeAssistant, engine: ParcelsEngine, hass_admin_user: MockUser
) -> None:
    """A user that no longer exists has no rights and owns nothing."""
    private = await add(hass, CTT_NUMBER, user=hass_admin_user, private=True)
    context = Context(user_id="deleted-user")

    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN, "archive", {"parcel_id": private}, blocking=True, context=context
        )
    assert err.value.translation_key == "not_allowed"
    result = await hass.services.async_call(
        DOMAIN,
        "add",
        {"tracking_number": DHL_NUMBER, "carrier": "dhl"},
        blocking=True,
        context=context,
        return_response=True,
    )
    assert result is not None
    assert engine.data.parcels[str(result["parcel_id"])].state.owners == ()


@pytest.mark.parametrize(
    ("service", "data"),
    [
        ("reprocess", {"parcel_id": "p_1"}),
        ("trust_sender", {"domain": SHOP}),
        ("ignore_sender", {"domain": SHOP}),
        ("unignore_sender", {"domain": SHOP}),
        ("test_live_activity", {}),
    ],
)
async def test_admin_services(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    sam: User,
    service: str,
    data: dict[str, Any],
) -> None:
    """Only administrators may reprocess, judge senders and test notifications."""
    with pytest.raises(Unauthorized):
        await call(hass, service, data, user=sam)
    with pytest.raises(UnknownUser):
        await hass.services.async_call(
            DOMAIN, service, data, blocking=True, context=Context(user_id="gone")
        )
    assert not engine.data.senders


# -- Live Activity test -------------------------------------------------------


async def test_test_live_activity(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_admin_user: MockUser,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The demo Live Activity goes to the chosen iPhone and ends a minute later."""
    iphone = add_phone(hass, "Alex iPhone", hass_admin_user.id)
    ipad = add_phone(
        hass, "Alex iPad", hass_admin_user.id, os_name="iPadOS", model="iPad16,3"
    )
    sent = async_mock_service(hass, "notify", "mobile_app_alex_iphone")

    await call(hass, "test_live_activity", {"device_id": iphone}, user=hass_admin_user)
    assert [(c.data["title"], c.data["data"]["tag"]) for c in sent] == [
        ("Parcels", "parcels-test")
    ]

    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert sent[-1].data == {
        "message": "clear_notification",
        "data": {"tag": "parcels-test"},
    }

    await refused(
        hass,
        "test_live_activity",
        {"device_id": ipad},
        "test_not_iphone",
        user=hass_admin_user,
    )
    assert len(sent) == 2


async def test_test_live_activity_without_notifier(
    hass: HomeAssistant, engine: ParcelsEngine
) -> None:
    """Without its notifier, the hub can't send the demo."""
    notifier, engine.notifier = engine.notifier, None
    try:
        await refused(hass, "test_live_activity", {}, "hub_not_loaded")
    finally:
        engine.notifier = notifier
