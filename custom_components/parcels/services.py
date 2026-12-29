"""Services of Parcels."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.entity_component import DATA_INSTANCES
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.util import dt as dt_util
from homeassistant.util.language import Dialect, matches
import probatio as p

from .assist import PHRASES, spoken_answer
from .const import CARRIER_NAMES, CONF_ITEM_NAMES, DOMAIN, ParcelStatus
from .customer_returns import linked_parcels, order_index
from .dedup import JoinKey, join_keys
from .deliveries import DAY_UPCOMING, DAYS, answer, answer_json
from .engine import KeyCheck, ParcelsEngine, get_engine, validation_error
from .export import SEPARATORS, ExportFilter, export_rows, to_csv
from .matching import ParcelFilter
from .models import Parcel
from .return_window import RETURN_REMINDER
from .statistics import statistics_json
from .views import NO_PRIVATE_VIEWER, SYSTEM_VIEWER, Viewer, async_viewer

ATTR_ARCHIVED = "archived"
ATTR_BY_HAND = "by_hand"
ATTR_CARRIER = "carrier"
ATTR_DAY = "day"
ATTR_DEVICE_ID = "device_id"
ATTR_DOMAIN = "domain"
ATTR_ALREADY_TRACKED = "already_tracked"
ATTR_FILTERED_ID = "filtered_id"
ATTR_FORMAT = "format"
ATTR_FROM_DATE = "from_date"
ATTR_LANGUAGE = "language"
ATTR_LIMIT = "limit"
ATTR_MERCHANT = "merchant"
ATTR_MONTHS = "months"
ATTR_OFFSET = "offset"
ATTR_ORIGINS = "origins"
ATTR_PARCEL_ID = "parcel_id"
ATTR_PARCEL_IDS = "parcel_ids"
ATTR_PERSON = "person"
ATTR_TTS_ENGINE = "tts_engine"
TTS_DOMAIN = "tts"
ATTR_PRIVATE = "private"
ATTR_RETURN_ID = "return_id"
ATTR_REVIEW_ID = "review_id"
ATTR_SEPARATOR = "separator"
ATTR_STATUS = "status"
ATTR_TO_DATE = "to_date"
ATTR_TRACKING_NUMBER = "tracking_number"
ATTR_USE_AI = "use_ai"

SERVICE_ADD = "add"
SERVICE_ARCHIVE = "archive"
SERVICE_EXPORT = "export"
SERVICE_GET_DELIVERIES = "get_deliveries"
SERVICE_GET_STATISTICS = "get_statistics"
SERVICE_IGNORE_SENDER = "ignore_sender"
SERVICE_MARK_DELIVERED = "mark_delivered"
SERVICE_MARK_RETURN_PICKED_UP = "mark_return_picked_up"
SERVICE_MERGE = "merge"
SERVICE_REFRESH = "refresh"
SERVICE_REPROCESS = "reprocess"
SERVICE_SPLIT = "split"
SERVICE_TEST_LIVE_ACTIVITY = "test_live_activity"
SERVICE_TRUST_SENDER = "trust_sender"
SERVICE_UNARCHIVE = "unarchive"
SERVICE_UNDO_DELIVERY = "undo_delivery"
SERVICE_UNDO_MERGE = "undo_merge"
SERVICE_UNDO_RETURN_PICKED_UP = "undo_return_picked_up"
SERVICE_UNIGNORE_SENDER = "unignore_sender"
SERVICE_UPDATE = "update"


def clearable(validator: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Accept a value, or None or an empty text to clear the field."""

    def validate(value: Any) -> Any:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        return validator(value)

    return validate


DOMAIN_PATTERN = r"^(?=.{3,253}$)[a-z0-9-]+(\.[a-z0-9-]+)+$"
# The limits of every text and list a user may send, here and on the page.
MAX_TEXT = 500
MAX_LIST = 50
TEXT = p.All(cv.string, p.Length(max=MAX_TEXT))
TEXT_LIST = p.All(cv.ensure_list, [TEXT], p.Length(max=MAX_LIST))
SENDER_DOMAIN = p.All(cv.string, p.Strip, p.Lower, p.Match(DOMAIN_PATTERN))
_CARRIER = p.All(cv.string, p.Lower, p.In(list(CARRIER_NAMES)))
_IDS = p.All(cv.ensure_list, [cv.string])

ADD_SCHEMA = p.Schema(
    {
        p.Required(ATTR_TRACKING_NUMBER): TEXT,
        p.Optional(ATTR_CARRIER): clearable(_CARRIER),
        p.Optional(ATTR_MERCHANT): clearable(TEXT),
        p.Optional(ATTR_PRIVATE, default=False): cv.boolean,
    }
)
UPDATE_SCHEMA = p.Schema(
    {
        p.Required(ATTR_PARCEL_ID): cv.string,
        p.Optional(ATTR_MERCHANT): clearable(TEXT),
        p.Optional(ATTR_CARRIER): clearable(_CARRIER),
        p.Optional(ATTR_TRACKING_NUMBER): clearable(TEXT),
        p.Optional("pickup_point"): clearable(TEXT),
        p.Optional("pickup_code"): clearable(TEXT),
        p.Optional("eta_start"): clearable(cv.date),
        p.Optional("eta_end"): clearable(cv.date),
        p.Optional("window_start"): clearable(cv.time),
        p.Optional("window_end"): clearable(cv.time),
        p.Optional(ATTR_PRIVATE): cv.boolean,
        p.Optional("confirm"): cv.boolean,
        p.Optional("confirm_merge"): cv.boolean,
        p.Optional("confirm_delivery"): cv.boolean,
        p.Optional(RETURN_REMINDER): cv.boolean,
    }
)
PARCEL_SCHEMA = p.Schema({p.Required(ATTR_PARCEL_ID): cv.string})
UNDO_MERGE_SCHEMA = PARCEL_SCHEMA.extend(
    {
        p.Optional(ATTR_BY_HAND): cv.boolean,
        p.Optional(ATTR_ORIGINS): p.All(_IDS, p.Length(min=1, max=MAX_LIST)),
    }
)
RETURN_SCHEMA = p.Schema({p.Required(ATTR_RETURN_ID): cv.string})
MERGE_SCHEMA = p.Schema({p.Required(ATTR_PARCEL_IDS): p.All(_IDS, p.Length(min=2))})
SPLIT_SCHEMA = p.Schema(
    {
        p.Required(ATTR_PARCEL_ID): cv.string,
        p.Required(ATTR_ORIGINS): p.All(_IDS, p.Length(min=1)),
    }
)
REFRESH_SCHEMA = p.Schema({})
REPROCESS_SCHEMA = p.Schema(
    p.All(
        {
            p.Optional(ATTR_PARCEL_ID): cv.string,
            p.Optional(ATTR_REVIEW_ID): cv.string,
            p.Optional(ATTR_FILTERED_ID): cv.string,
            p.Optional(ATTR_USE_AI, default=False): cv.boolean,
        },
        p.ExactlyOne(ATTR_PARCEL_ID, ATTR_REVIEW_ID, ATTR_FILTERED_ID),
    )
)
SENDER_SCHEMA = p.Schema(
    p.All(
        {
            p.Optional(ATTR_DOMAIN): SENDER_DOMAIN,
            p.Optional(ATTR_REVIEW_ID): cv.string,
        },
        p.ExactlyOne(ATTR_DOMAIN, ATTR_REVIEW_ID),
    )
)
UNIGNORE_SCHEMA = p.Schema({p.Required(ATTR_DOMAIN): SENDER_DOMAIN})
TEST_LIVE_ACTIVITY_SCHEMA = p.Schema({p.Optional(ATTR_DEVICE_ID): cv.string})
# The languages of the spoken answer (see assist.py).
SPEECH_LANGUAGES = tuple(PHRASES)


def _speech_language(value: Any) -> str:
    """Return a language of the spoken answer: "pt" for "pt" or "pt-BR"."""
    base = cv.string(value).strip().replace("_", "-").split("-")[0].lower()
    if base not in SPEECH_LANGUAGES:
        raise p.Invalid(f"expected one of {', '.join(SPEECH_LANGUAGES)}")
    return base


# An empty language or person, as a blueprint's empty input sends: none.
GET_DELIVERIES_SCHEMA = p.Schema(
    {
        p.Optional(ATTR_DAY, default=DAY_UPCOMING): p.In(list(DAYS)),
        p.Optional(ATTR_LANGUAGE): clearable(_speech_language),
        p.Optional(ATTR_PERSON): clearable(
            p.All(cv.ensure_list, [cv.entity_domain("person")], p.Length(max=MAX_LIST))
        ),
        p.Optional(ATTR_TTS_ENGINE): clearable(cv.entity_domain(TTS_DOMAIN)),
    }
)


# What parcels.export returns at most at once; offset gives the rest.
MAX_EXPORT_ROWS = 1000
EXPORT_FORMATS = ("json", "csv")
EXPORT_SCHEMA = p.Schema(
    {
        p.Optional(ATTR_FROM_DATE): clearable(cv.date),
        p.Optional(ATTR_TO_DATE): clearable(cv.date),
        p.Optional(ATTR_STATUS): clearable(
            p.All(cv.ensure_list, [p.In([status.value for status in ParcelStatus])])
        ),
        p.Optional(ATTR_ARCHIVED, default=True): cv.boolean,
        p.Optional(ATTR_FORMAT, default="json"): p.In(EXPORT_FORMATS),
        p.Optional(ATTR_SEPARATOR, default=","): p.In(SEPARATORS),
        p.Optional(ATTR_LIMIT, default=MAX_EXPORT_ROWS): p.All(
            p.Coerce(int), p.Range(min=1, max=MAX_EXPORT_ROWS)
        ),
        p.Optional(ATTR_OFFSET, default=0): p.All(p.Coerce(int), p.Range(min=0)),
    }
)


# The months parcels.get_statistics and the page may ask for, today's included.
MAX_STATISTICS_MONTHS = 24
STATISTICS_MONTHS = p.All(p.Coerce(int), p.Range(min=1, max=MAX_STATISTICS_MONTHS))
GET_STATISTICS_SCHEMA = p.Schema(
    {p.Optional(ATTR_MONTHS, default=12): STATISTICS_MONTHS}
)


def _engine(hass: HomeAssistant) -> ParcelsEngine:
    engine = get_engine(hass)
    if engine is None or not engine.started:
        raise validation_error("hub_not_loaded")
    return engine


async def _caller(call: ServiceCall) -> Viewer | None:
    """Return the viewer of the calling user; None for automations and scripts."""
    if call.context.user_id is None:
        return None
    return await async_viewer(call.hass, call.context.user_id)


def visible_parcel(
    engine: ParcelsEngine, viewer: Viewer | None, parcel_id: str
) -> Parcel:
    """Return a parcel the caller may change, or raise."""
    parcel = engine.parcel(parcel_id)
    if viewer is not None and not viewer.can_see(parcel):
        raise validation_error("not_allowed")
    return parcel


def key_check(engine: ParcelsEngine, viewer: Viewer | None) -> KeyCheck | None:
    """Return a check that refuses keys of private parcels the caller can't see.

    Parcels with the same tracking number, shipment reference, order or
    Amazon shipment join whoever owns them, so a user can't give a parcel one
    of these. Automations and scripts may.
    """
    if viewer is None:
        return None

    def check(keys: set[JoinKey]) -> None:
        for parcel in engine.data.parcels.values():
            if (
                parcel.private
                and not viewer.can_see(parcel)
                and not keys.isdisjoint(join_keys(parcel))
            ):
                raise validation_error("not_allowed")

    return check


async def _async_add(call: ServiceCall) -> ServiceResponse:
    engine = _engine(call.hass)
    viewer = await _caller(call)
    added = engine.add_by_number(
        call.data[ATTR_TRACKING_NUMBER],
        carrier=call.data.get(ATTR_CARRIER),
        merchant=call.data.get(ATTR_MERCHANT),
        private=call.data[ATTR_PRIVATE],
        owners=sorted(viewer.persons) if viewer is not None else (),
        check=key_check(engine, viewer),
    )
    return {
        ATTR_PARCEL_ID: added.parcel_id,
        ATTR_ALREADY_TRACKED: added.already_tracked,
    }


async def _async_update(call: ServiceCall) -> None:
    engine = _engine(call.hass)
    viewer = await _caller(call)
    parcel_id = call.data[ATTR_PARCEL_ID]
    visible_parcel(engine, viewer, parcel_id)
    changes = {key: value for key, value in call.data.items() if key != ATTR_PARCEL_ID}
    engine.update(
        parcel_id,
        changes,
        check=key_check(engine, viewer),
        marker=sorted(viewer.persons) if viewer is not None else (),
    )


def _parcel_service(
    action: Callable[[ParcelsEngine, str], Any],
) -> Callable[[ServiceCall], Any]:
    async def handle(call: ServiceCall) -> None:
        engine = _engine(call.hass)
        viewer = await _caller(call)
        parcel_id = call.data[ATTR_PARCEL_ID]
        visible_parcel(engine, viewer, parcel_id)
        action(engine, parcel_id)

    return handle


def check_return(engine: ParcelsEngine, viewer: Viewer | None, return_id: str) -> None:
    """Raise unless the return exists and the caller may see it."""
    entry = engine.data.returns.get(return_id)
    if entry is None:
        raise validation_error("unknown_return")
    linked = linked_parcels(entry, order_index(engine.data))
    if viewer is not None and not viewer.can_see_return(entry, linked):
        raise validation_error("not_allowed")


def _return_picked_up(picked_up: bool) -> Callable[[ServiceCall], Any]:
    """Mark a return picked up, or undo that, for anyone who may see it."""

    async def handle(call: ServiceCall) -> None:
        engine = _engine(call.hass)
        return_id = call.data[ATTR_RETURN_ID]
        check_return(engine, await _caller(call), return_id)
        engine.mark_return_picked_up(return_id, picked_up)

    return handle


async def _async_merge(call: ServiceCall) -> ServiceResponse:
    engine = _engine(call.hass)
    viewer = await _caller(call)
    parcel_ids = call.data[ATTR_PARCEL_IDS]
    for parcel_id in parcel_ids:
        visible_parcel(engine, viewer, parcel_id)
    return {ATTR_PARCEL_ID: engine.merge(parcel_ids)}


async def _async_undo_merge(call: ServiceCall) -> None:
    engine = _engine(call.hass)
    viewer = await _caller(call)
    parcel_id = call.data[ATTR_PARCEL_ID]
    visible_parcel(engine, viewer, parcel_id)
    engine.undo_merge(
        parcel_id,
        by_hand=call.data.get(ATTR_BY_HAND),
        origins=call.data.get(ATTR_ORIGINS),
    )


async def _async_split(call: ServiceCall) -> ServiceResponse:
    engine = _engine(call.hass)
    viewer = await _caller(call)
    parcel_id = call.data[ATTR_PARCEL_ID]
    visible_parcel(engine, viewer, parcel_id)
    return {ATTR_PARCEL_ID: engine.split(parcel_id, call.data[ATTR_ORIGINS])}


async def _async_refresh(call: ServiceCall) -> None:
    await _engine(call.hass).async_refresh()


async def _async_reprocess(call: ServiceCall) -> None:
    engine = _engine(call.hass)
    hashes = engine.message_hashes(
        review_id=call.data.get(ATTR_REVIEW_ID),
        filtered_id=call.data.get(ATTR_FILTERED_ID),
        parcel_id=call.data.get(ATTR_PARCEL_ID),
    )
    if not hashes:
        raise validation_error("no_messages")
    for key in hashes:
        await engine.async_reprocess(key, use_ai=call.data[ATTR_USE_AI])


def _sender_service(
    by_domain: Callable[[ParcelsEngine, str], ServiceResponse],
    by_review: Callable[[ParcelsEngine, str], ServiceResponse],
) -> Callable[[ServiceCall], Any]:
    async def handle(call: ServiceCall) -> ServiceResponse:
        engine = _engine(call.hass)
        if review_id := call.data.get(ATTR_REVIEW_ID):
            return by_review(engine, review_id)
        return by_domain(engine, call.data[ATTR_DOMAIN])

    return handle


async def _async_unignore_sender(call: ServiceCall) -> ServiceResponse:
    return _engine(call.hass).unignore_domain(call.data[ATTR_DOMAIN])


def speech_language(hass: HomeAssistant, language: str | None) -> str:
    """Return the language to speak: the one asked, else Home Assistant's.

    One of the 7 languages of Parcels' answers, else English.
    """
    found = (language or hass.config.language or "en").split("-")[0].lower()
    return found if found in SPEECH_LANGUAGES else "en"


def _engine_languages(hass: HomeAssistant, engine: str) -> list[str]:
    """Return the languages a text-to-speech engine speaks; none without it.

    Its entity is found as Home Assistant's ``async_update_entity`` finds
    one, through its domain's entity component: Parcels doesn't load
    text-to-speech, whose package may lack its requirements.
    """
    component = hass.data.get(DATA_INSTANCES, {}).get(TTS_DOMAIN)
    entity = component.get_entity(engine) if component is not None else None
    languages = getattr(entity, "supported_languages", None)
    return [code for code in languages or () if isinstance(code, str)]


def voice_language(hass: HomeAssistant, engine: str, language: str) -> str | None:
    """Return the engine's own code for a language, to speak it; None without one.

    As Home Assistant matches languages for Assist ("pt" is "pt-PT" on Home
    Assistant Cloud, "pt_PT" on Piper, "pt" on an engine with bare codes):
    the region of Home Assistant's country when the engine has it, else the
    language's usual one ("en-US", "es-ES"), else its first.
    """
    supported = _engine_languages(hass, engine)
    if country := hass.config.country:
        found = matches(language, supported, country)
        if found and Dialect.parse(found[0]).region == country.upper():
            return found[0]
    found = matches(language, supported)
    return found[0] if found else None


async def _async_get_deliveries(call: ServiceCall) -> ServiceResponse:
    """Return what arrives today or tomorrow, or everything still to come.

    As the caller may see it on the Parcels page. Automations and scripts
    run by no one see what an administrator who owns no parcel does:
    parcels private to someone are left out; with ``person``, what those
    people own or no one does, as their private parcels count for them.
    Private parcels are only counted. ``speech`` says the answer as Assist
    does, in ``language``: no item names or numbers. With ``tts_engine``,
    ``voice_language`` is that engine's code for the language, which
    ``tts.speak`` needs, or None when it doesn't speak it.
    """
    engine = _engine(call.hass)
    persons = frozenset(call.data.get(ATTR_PERSON) or ())
    viewer = await _caller(call) or (
        Viewer(is_admin=True, persons=persons) if persons else SYSTEM_VIEWER
    )
    parcels = engine.data.parcels.values()
    if persons:
        chosen = ParcelFilter(persons=persons)
        parcels = [parcel for parcel in parcels if chosen.matches(parcel)]
    found = answer(
        parcels, viewer, call.data[ATTR_DAY], dt_util.now(), data=engine.data
    )
    language = speech_language(call.hass, call.data.get(ATTR_LANGUAGE))
    return {
        **answer_json(
            found,
            items=bool(engine.options.get(CONF_ITEM_NAMES)),
            workdays=engine.workdays,
        ),
        "language": language,
        "speech": spoken_answer(found, language),
        "voice_language": (
            voice_language(call.hass, tts_engine, language)
            if (tts_engine := call.data.get(ATTR_TTS_ENGINE))
            else None
        ),
    }


async def _async_export(call: ServiceCall) -> ServiceResponse:
    """Return the parcels as rows, as the page's Export does.

    The caller's parcels as the Parcels page shows them, someone else's
    private ones left out. Run by an automation or a script, every private
    parcel is left out: the leniency of the helpers above for calls without
    a user doesn't apply here (research-070-ai-stats-export.md, E). At most
    ``limit`` rows from ``offset``, newest day first; ``total`` counts them
    all. With ``format`` csv, the rows as CSV text instead.
    """
    engine = _engine(call.hass)
    viewer = await _caller(call)
    if viewer is None:
        viewer = NO_PRIVATE_VIEWER
    chosen = ExportFilter(
        start=call.data.get(ATTR_FROM_DATE),
        end=call.data.get(ATTR_TO_DATE),
        statuses=frozenset(ParcelStatus(s) for s in call.data.get(ATTR_STATUS) or ()),
        archived=call.data[ATTR_ARCHIVED],
    )
    rows = export_rows(engine.data.parcels.values(), viewer, chosen)
    offset, limit = call.data[ATTR_OFFSET], call.data[ATTR_LIMIT]
    page = rows[offset : offset + limit]
    result: dict[str, Any] = {
        "total": len(rows),
        "offset": offset,
        "count": len(page),
    }
    if call.data[ATTR_FORMAT] == "csv":
        result["csv"] = to_csv(page, call.data[ATTR_SEPARATOR], bom=False)
    else:
        result["parcels"] = page
    return result


async def _async_get_statistics(call: ServiceCall) -> ServiceResponse:
    """Return the delivery statistics of the last months, today's included.

    The same for everyone: private parcels are only counted (see
    statistics.py).
    """
    engine = _engine(call.hass)
    return statistics_json(
        engine.data, engine.workdays, dt_util.now().date(), call.data[ATTR_MONTHS]
    )


async def _async_test_live_activity(call: ServiceCall) -> None:
    engine = _engine(call.hass)
    if engine.notifier is None:
        raise validation_error("hub_not_loaded")
    await engine.notifier.async_test_live_activity(call.data.get(ATTR_DEVICE_ID))


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the services of Parcels."""
    register = hass.services.async_register
    register(DOMAIN, SERVICE_ADD, _async_add, ADD_SCHEMA, SupportsResponse.OPTIONAL)
    register(DOMAIN, SERVICE_UPDATE, _async_update, UPDATE_SCHEMA)
    register(
        DOMAIN,
        SERVICE_MARK_DELIVERED,
        _parcel_service(lambda engine, pid: engine.mark_delivered(pid)),
        PARCEL_SCHEMA,
    )
    register(
        DOMAIN,
        SERVICE_ARCHIVE,
        _parcel_service(lambda engine, pid: engine.archive(pid)),
        PARCEL_SCHEMA,
    )
    register(
        DOMAIN,
        SERVICE_UNARCHIVE,
        _parcel_service(lambda engine, pid: engine.unarchive(pid)),
        PARCEL_SCHEMA,
    )
    register(
        DOMAIN,
        SERVICE_UNDO_MERGE,
        _async_undo_merge,
        UNDO_MERGE_SCHEMA,
    )
    register(
        DOMAIN,
        SERVICE_UNDO_DELIVERY,
        _parcel_service(lambda engine, pid: engine.undo_delivery(pid)),
        PARCEL_SCHEMA,
    )
    register(
        DOMAIN, SERVICE_MARK_RETURN_PICKED_UP, _return_picked_up(True), RETURN_SCHEMA
    )
    register(
        DOMAIN, SERVICE_UNDO_RETURN_PICKED_UP, _return_picked_up(False), RETURN_SCHEMA
    )
    register(
        DOMAIN, SERVICE_MERGE, _async_merge, MERGE_SCHEMA, SupportsResponse.OPTIONAL
    )
    register(
        DOMAIN, SERVICE_SPLIT, _async_split, SPLIT_SCHEMA, SupportsResponse.OPTIONAL
    )
    register(DOMAIN, SERVICE_REFRESH, _async_refresh, REFRESH_SCHEMA)
    register(
        DOMAIN,
        SERVICE_GET_DELIVERIES,
        _async_get_deliveries,
        GET_DELIVERIES_SCHEMA,
        SupportsResponse.ONLY,
    )
    register(
        DOMAIN, SERVICE_EXPORT, _async_export, EXPORT_SCHEMA, SupportsResponse.ONLY
    )
    register(
        DOMAIN,
        SERVICE_GET_STATISTICS,
        _async_get_statistics,
        GET_STATISTICS_SCHEMA,
        SupportsResponse.ONLY,
    )
    async_register_admin_service(
        hass, DOMAIN, SERVICE_REPROCESS, _async_reprocess, REPROCESS_SCHEMA
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_TRUST_SENDER,
        _sender_service(
            lambda engine, domain: {ATTR_DOMAIN: engine.trust_domain(domain)},
            lambda engine, review_id: engine.review_trust_sender(review_id),
        ),
        SENDER_SCHEMA,
        SupportsResponse.OPTIONAL,
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_IGNORE_SENDER,
        _sender_service(
            lambda engine, domain: {ATTR_DOMAIN: engine.ignore_domain(domain)},
            lambda engine, review_id: {
                ATTR_DOMAIN: engine.review_ignore_sender(review_id)
            },
        ),
        SENDER_SCHEMA,
        SupportsResponse.OPTIONAL,
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_UNIGNORE_SENDER,
        _async_unignore_sender,
        UNIGNORE_SCHEMA,
        SupportsResponse.OPTIONAL,
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_TEST_LIVE_ACTIVITY,
        _async_test_live_activity,
        TEST_LIVE_ACTIVITY_SCHEMA,
    )
