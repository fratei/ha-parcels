"""The WebSocket commands the Parcels page uses."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
import json
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util
import probatio as p

from .const import DOMAIN, SIGNAL_AI_UPDATED, SIGNAL_DATA_UPDATED
from .engine import ParcelsEngine, get_engine, validation_error
from .export import SEPARATORS, ExportFilter, export_rows, to_csv
from .feed import create_feed, delete_feed, feed_json, feed_of, item_names
from .owner_tools import MAX_EML_BYTES, async_pick, async_sample, async_test_email
from .services import (
    EXPORT_FORMATS,
    SENDER_DOMAIN,
    STATISTICS_MONTHS,
    TEXT,
    TEXT_LIST,
    check_return,
    clearable,
)
from .statistics import statistics_json
from .views import NO_PRIVATE_VIEWER, details, snapshot, viewer_for

# Changes that come in bursts are sent to the page once.
UPDATE_DELAY = 0.5

OVERRIDES_SCHEMA = p.Schema(
    {
        p.Optional("kind"): TEXT,
        p.Optional("merchant"): clearable(TEXT),
        p.Optional("carrier"): clearable(TEXT),
        p.Optional("tracking_numbers"): TEXT_LIST,
        p.Optional("order_numbers"): TEXT_LIST,
        p.Optional("eta_start"): clearable(cv.date),
        p.Optional("eta_end"): clearable(cv.date),
        p.Optional("window_start"): clearable(cv.time),
        p.Optional("window_end"): clearable(cv.time),
        p.Optional("pickup_point"): clearable(TEXT),
        p.Optional("pickup_code"): clearable(TEXT),
        p.Optional("items"): TEXT_LIST,
        p.Optional("amazon_shipment_id"): clearable(TEXT),
        p.Optional("reference"): clearable(TEXT),
    }
)


type Handler = Callable[
    [HomeAssistant, websocket_api.ActiveConnection, dict[str, Any]], None
]


def _send_validation_error(
    connection: websocket_api.ActiveConnection,
    msg_id: int,
    err: HomeAssistantError,
) -> None:
    connection.send_error(
        msg_id,
        websocket_api.ERR_HOME_ASSISTANT_ERROR,
        str(err),
        translation_key=err.translation_key,
        translation_domain=err.translation_domain,
        translation_placeholders=err.translation_placeholders,
    )


def _expected_errors(func: Handler) -> Handler:
    """Answer a bad request with its error, without logging it as a failure."""

    @wraps(func)
    def handle(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        try:
            func(hass, connection, msg)
        except ServiceValidationError as err:
            _send_validation_error(connection, msg["id"], err)

    return handle


def _engine(hass: HomeAssistant) -> ParcelsEngine:
    engine = get_engine(hass)
    if engine is None or not engine.started:
        raise validation_error("hub_not_loaded")
    return engine


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    """Register the WebSocket commands."""
    for command in (
        ws_list,
        ws_subscribe,
        ws_get,
        ws_review_accept,
        ws_review_dismiss,
        ws_review_trust_sender,
        ws_review_ignore_sender,
        ws_sender_unignore,
        ws_review_restore,
        ws_origin_remove,
        ws_filtered_clear,
        ws_filtered_clear_all,
        ws_return_remove,
        ws_recipient,
        ws_suggestion_accept,
        ws_suggestion_dismiss,
        ws_parcel_check_again,
        ws_mail_retry_failed,
        ws_mail_dismiss_failed,
        ws_calendar_feed,
        ws_calendar_feed_create,
        ws_calendar_feed_reset,
        ws_calendar_feed_delete,
        ws_export,
        ws_statistics,
        ws_test_email,
        ws_test_email_sample,
    ):
        websocket_api.async_register_command(hass, command)


@websocket_api.websocket_command({p.Required("type"): f"{DOMAIN}/list"})
@_expected_errors
@callback
def ws_list(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the parcels, the review list and the settings."""
    engine = _engine(hass)
    connection.send_result(
        msg["id"], snapshot(engine, viewer_for(hass, connection.user))
    )


class _Subscription:
    """Sends the page a new snapshot whenever the parcels change."""

    def __init__(
        self,
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg_id: int,
    ) -> None:
        self.hass = hass
        self.connection = connection
        self.msg_id = msg_id
        self._timer: CALLBACK_TYPE | None = None
        self._unsubs = [
            async_dispatcher_connect(hass, SIGNAL_DATA_UPDATED, self._schedule),
            async_dispatcher_connect(hass, SIGNAL_AI_UPDATED, self._schedule),
        ]

    @callback
    def _schedule(self, *_: Any) -> None:
        if self._timer is None:
            self._timer = async_call_later(self.hass, UPDATE_DELAY, self._send_later)

    @callback
    def _send_later(self, _now: Any) -> None:
        self._timer = None
        self.send()

    @callback
    def send(self) -> None:
        """Send the snapshot, computed for the user as they are now."""
        engine = get_engine(self.hass)
        if engine is None or not engine.started:
            return
        viewer = viewer_for(self.hass, self.connection.user)
        self.connection.send_event(self.msg_id, snapshot(engine, viewer))

    @callback
    def close(self) -> None:
        """Stop sending."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._timer is not None:
            self._timer()
            self._timer = None


@websocket_api.websocket_command({p.Required("type"): f"{DOMAIN}/subscribe"})
@_expected_errors
@callback
def ws_subscribe(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send a snapshot now and after every change."""
    _engine(hass)
    subscription = _Subscription(hass, connection, msg["id"])
    connection.subscriptions[msg["id"]] = subscription.close
    connection.send_result(msg["id"])
    subscription.send()


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/export",
        p.Optional("format", default="csv"): p.In(EXPORT_FORMATS),
        p.Optional("separator", default=","): p.In(SEPARATORS),
        p.Optional("archived", default=True): cv.boolean,
    }
)
@_expected_errors
@callback
def ws_export(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the parcels the user may see as a file to download.

    The rows of parcels.export (see export.py). The CSV starts with the byte
    order mark Excel needs to read UTF-8; the file is named after today.
    """
    engine = _engine(hass)
    user = connection.user
    viewer = viewer_for(hass, user) if user is not None else NO_PRIVATE_VIEWER
    rows = export_rows(
        engine.data.parcels.values(), viewer, ExportFilter(archived=msg["archived"])
    )
    kind = msg["format"]
    if kind == "csv":
        content = to_csv(rows, msg["separator"], bom=True)
        mime = "text/csv"
    else:
        content = json.dumps({"parcels": rows}, ensure_ascii=False, indent=2) + "\n"
        mime = "application/json"
    connection.send_result(
        msg["id"],
        {
            "filename": f"parcels-{dt_util.now().date().isoformat()}.{kind}",
            "mime": mime,
            "content": content,
            "count": len(rows),
        },
    )


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/statistics",
        p.Optional("months", default=12): STATISTICS_MONTHS,
    }
)
@_expected_errors
@callback
def ws_statistics(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the delivery statistics of the last months, as the action does."""
    engine = _engine(hass)
    connection.send_result(
        msg["id"],
        statistics_json(
            engine.data, engine.workdays, dt_util.now().date(), msg["months"]
        ),
    )


# An e-mail an owner tool reads: a parcel's (its origin), one under review, a
# filtered one, or an .eml file (base64, at most MAX_EML_BYTES).
_PICK = {
    p.Optional("parcel_id"): cv.string,
    p.Optional("origin_id"): cv.string,
    p.Optional("review_id"): cv.string,
    p.Optional("filtered_id"): cv.string,
    p.Optional("eml"): p.All(cv.string, p.Length(max=MAX_EML_BYTES * 4 // 3 + 4)),
}


def _picked(msg: dict[str, Any]) -> dict[str, Any]:
    """Return the one e-mail a command names, or raise."""
    chosen = {
        key: msg[key]
        for key in ("parcel_id", "review_id", "filtered_id", "eml")
        if key in msg
    }
    if len(chosen) != 1 or ("parcel_id" in chosen) != ("origin_id" in msg):
        raise validation_error("choose_one_email")
    if "origin_id" in msg:
        chosen["origin_id"] = msg["origin_id"]
    return chosen


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/test_email",
        **_PICK,
        p.Optional("use_ai", default=False): cv.boolean,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_test_email(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Read an e-mail as Parcels would and say what it would do: nothing changes."""
    try:
        engine = _engine(hass)
        viewer = viewer_for(hass, connection.user)
        picked = await async_pick(engine, **_picked(msg), viewer=viewer)
        result = await async_test_email(engine, picked, viewer, use_ai=msg["use_ai"])
    except ServiceValidationError as err:
        _send_validation_error(connection, msg["id"], err)
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/test_email/sample",
        **_PICK,
        # The numbers the local AI read in the test, to replace too.
        p.Optional("numbers", default=[]): p.All(
            [p.All(cv.string, p.Length(max=64))], p.Length(max=50)
        ),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_test_email_sample(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Make an anonymised sample of an e-mail for review: nothing is kept."""
    try:
        engine = _engine(hass)
        picked = await async_pick(
            engine, **_picked(msg), raw=True, viewer=viewer_for(hass, connection.user)
        )
        result = await async_sample(engine, picked, msg["numbers"])
    except ServiceValidationError as err:
        _send_validation_error(connection, msg["id"], err)
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {p.Required("type"): f"{DOMAIN}/get", p.Required("parcel_id"): cv.string}
)
@_expected_errors
@callback
def ws_get(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return a parcel with its timeline, orders and origins."""
    engine = _engine(hass)
    viewer = viewer_for(hass, connection.user)
    parcel = engine.parcel(msg["parcel_id"])
    if not viewer.can_see(parcel):
        raise validation_error("not_allowed")
    connection.send_result(msg["id"], details(engine, parcel, viewer))


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/review/accept",
        p.Required("review_id"): cv.string,
        p.Optional("overrides"): p.Maybe(OVERRIDES_SCHEMA),
    }
)
@websocket_api.require_admin
@_expected_errors
@callback
def ws_review_accept(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Add what an e-mail under review says, with the user's corrections."""
    parcel_ids = _engine(hass).review_accept(msg["review_id"], msg.get("overrides"))
    connection.send_result(msg["id"], {"parcel_ids": parcel_ids})


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/review/dismiss",
        p.Required("review_id"): cv.string,
    }
)
@websocket_api.require_admin
@_expected_errors
@callback
def ws_review_dismiss(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Drop an e-mail from the review list."""
    _engine(hass).review_dismiss(msg["review_id"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/review/trust_sender",
        p.Required("review_id"): cv.string,
    }
)
@websocket_api.require_admin
@_expected_errors
@callback
def ws_review_trust_sender(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Trust the sender of an e-mail under review."""
    connection.send_result(
        msg["id"], _engine(hass).review_trust_sender(msg["review_id"])
    )


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/review/ignore_sender",
        p.Required("review_id"): cv.string,
    }
)
@websocket_api.require_admin
@_expected_errors
@callback
def ws_review_ignore_sender(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Ignore the sender of an e-mail under review."""
    domain = _engine(hass).review_ignore_sender(msg["review_id"])
    connection.send_result(msg["id"], {"domain": domain})


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/sender/unignore",
        p.Required("domain"): SENDER_DOMAIN,
    }
)
@websocket_api.require_admin
@_expected_errors
@callback
def ws_sender_unignore(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Stop ignoring a sender, and read its recent e-mails again."""
    connection.send_result(msg["id"], _engine(hass).unignore_domain(msg["domain"]))


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/review/restore",
        p.Required("filtered_id"): cv.string,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_review_restore(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Restore a filtered e-mail.

    One that was filtered out moves to the review list; one the user removed
    from Parcels is read again, and its review ID is None. "parcel_ids" are
    the parcels the user may see that hold the e-mail now.
    """
    engine = _engine(hass)
    entry = engine.data.filtered.get(msg["filtered_id"])
    message = entry.message if entry else None
    try:
        review_id = await engine.async_filtered_restore(msg["filtered_id"])
    except HomeAssistantError as err:
        _send_validation_error(connection, msg["id"], err)
        return
    viewer = viewer_for(hass, connection.user)
    parcel_ids = sorted(
        parcel.id
        for parcel in engine.data.parcels.values()
        if message is not None
        and viewer.can_see(parcel)
        and any(origin.message == message for origin in parcel.origins.values())
    )
    connection.send_result(
        msg["id"], {"review_id": review_id, "parcel_ids": parcel_ids}
    )


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/origin/remove",
        p.Required("parcel_id"): cv.string,
        p.Required("origin_id"): cv.string,
    }
)
@websocket_api.require_admin
@_expected_errors
@callback
def ws_origin_remove(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Remove an e-mail from Parcels, with everything it added.

    The answer's parcel_id is None when the parcel went with the e-mail.
    """
    engine = _engine(hass)
    parcel = engine.parcel(msg["parcel_id"])
    if not viewer_for(hass, connection.user).can_see(parcel):
        raise validation_error("not_allowed")
    filtered_id = engine.remove_email(parcel.id, msg["origin_id"])
    kept = parcel.id if parcel.id in engine.data.parcels else None
    connection.send_result(msg["id"], {"filtered_id": filtered_id, "parcel_id": kept})


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/filtered/clear",
        p.Required("filtered_id"): cv.string,
    }
)
@websocket_api.require_admin
@_expected_errors
@callback
def ws_filtered_clear(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Drop an e-mail that was filtered out; it isn't read again."""
    _engine(hass).filtered_clear(msg["filtered_id"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command({p.Required("type"): f"{DOMAIN}/filtered/clear_all"})
@websocket_api.require_admin
@_expected_errors
@callback
def ws_filtered_clear_all(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Drop every e-mail that was filtered out; none of them is read again."""
    cleared = _engine(hass).filtered_clear_all()
    connection.send_result(msg["id"], {"cleared": cleared})


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/return/remove",
        p.Required("return_id"): cv.string,
    }
)
@websocket_api.require_admin
@_expected_errors
@callback
def ws_return_remove(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Remove a customer return; its e-mails aren't read again."""
    engine = _engine(hass)
    check_return(engine, viewer_for(hass, connection.user), msg["return_id"])
    engine.remove_return(msg["return_id"])
    connection.send_result(msg["id"])


def _decided_candidates(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    engine: ParcelsEngine,
    suggestion_id: str,
    parcel_id: str | None,
) -> tuple[str, ...]:
    """Return the candidates of a suggestion the user decides about.

    That's ``parcel_id``, or without it the candidates the user may decide
    about (see ``Viewer.may_decide``); others decide about the rest.
    """
    viewer = viewer_for(hass, connection.user)
    item = next(
        (found for found in engine.suggestions if found.id == suggestion_id), None
    )
    if item is None:
        raise validation_error("unknown_suggestion")
    target = engine.parcel(item.parcel_id)
    if parcel_id is not None:
        wanted = [engine.parcel(parcel_id)]
    else:
        parcels = engine.data.parcels
        wanted = [parcels[found] for found in item.candidates if found in parcels]
    chosen = tuple(parcel.id for parcel in wanted if viewer.may_decide(target, parcel))
    if not chosen:
        if viewer.is_admin:
            raise validation_error("not_allowed")
        raise Unauthorized
    return chosen


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/recipient",
        p.Required("parcel_id"): cv.string,
        p.Required("person_id"): cv.entity_id,
        p.Required("answer"): p.In(("yes", "no")),
    }
)
@_expected_errors
@callback
def ws_recipient(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Say whether a parcel is for the person Parcels asks about, or isn't for
    the one it's for."""
    engine = _engine(hass)
    parcel = engine.parcel(msg["parcel_id"])
    viewer = viewer_for(hass, connection.user)
    if not viewer.can_see(parcel):
        raise validation_error("not_allowed")
    if not viewer.may_answer(parcel):
        raise validation_error("not_answerable")
    engine.answer_recipient(
        msg["parcel_id"], msg["person_id"], yes=msg["answer"] == "yes"
    )
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/suggestion/accept",
        p.Required("suggestion_id"): cv.string,
        p.Required("parcel_id"): cv.string,
    }
)
@_expected_errors
@callback
def ws_suggestion_accept(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Merge a suggested parcel into the parcel it was suggested for."""
    engine = _engine(hass)
    _decided_candidates(
        hass, connection, engine, msg["suggestion_id"], msg["parcel_id"]
    )
    parcel_id = engine.accept_suggestion(msg["suggestion_id"], msg["parcel_id"])
    connection.send_result(msg["id"], {"parcel_id": parcel_id})


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/suggestion/dismiss",
        p.Required("suggestion_id"): cv.string,
        p.Optional("parcel_id"): cv.string,
    }
)
@_expected_errors
@callback
def ws_suggestion_dismiss(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Keep a suggested parcel, or the suggestion's parcels the user decides
    about, apart."""
    engine = _engine(hass)
    candidates = _decided_candidates(
        hass, connection, engine, msg["suggestion_id"], msg.get("parcel_id")
    )
    engine.dismiss_suggestion(msg["suggestion_id"], candidates)
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        p.Required("type"): f"{DOMAIN}/parcel/check_again",
        p.Required("parcel_id"): cv.string,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_parcel_check_again(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Read a parcel's e-mails again, and ask the local AI what's missing."""
    try:
        engine = _engine(hass)
        parcel = engine.parcel(msg["parcel_id"])
        if not viewer_for(hass, connection.user).can_see(parcel):
            raise validation_error("not_allowed")
        result = await engine.async_check_again(parcel.id)
    except ServiceValidationError as err:
        _send_validation_error(connection, msg["id"], err)
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({p.Required("type"): f"{DOMAIN}/mail/retry_failed"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_mail_retry_failed(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Try once more to read the e-mails Parcels gave up on.

    The answer counts those read, those that failed again and those deleted
    from the mailbox meanwhile.
    """
    try:
        engine = _engine(hass)
    except ServiceValidationError as err:
        _send_validation_error(connection, msg["id"], err)
        return
    connection.send_result(msg["id"], await engine.async_retry_gave_up())


@websocket_api.websocket_command({p.Required("type"): f"{DOMAIN}/mail/dismiss_failed"})
@websocket_api.require_admin
@_expected_errors
@callback
def ws_mail_dismiss_failed(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Leave the e-mails Parcels gave up on unread, and stop listing them."""
    dismissed = _engine(hass).dismiss_gave_up()
    connection.send_result(msg["id"], {"dismissed": dismissed})


# -- The calendar feed: each user's own ----------------------------------------


@websocket_api.websocket_command({p.Required("type"): f"{DOMAIN}/calendar_feed"})
@_expected_errors
@callback
def ws_calendar_feed(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the user's calendar feed: its path and URL, or none."""
    engine = _engine(hass)
    feed = feed_of(engine.data, connection.user.id)
    connection.send_result(msg["id"], feed_json(hass, feed, items=item_names(engine)))


@websocket_api.websocket_command({p.Required("type"): f"{DOMAIN}/calendar_feed/create"})
@_expected_errors
@callback
def ws_calendar_feed_create(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Make the user's calendar feed, unless they have one; return it."""
    engine = _engine(hass)
    feed = create_feed(engine.data, connection.user.id, dt_util.utcnow())
    engine.async_schedule_save()
    connection.send_result(msg["id"], feed_json(hass, feed, items=item_names(engine)))


@websocket_api.websocket_command({p.Required("type"): f"{DOMAIN}/calendar_feed/reset"})
@_expected_errors
@callback
def ws_calendar_feed_reset(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Give the user's calendar feed a new link; the old one stops working."""
    engine = _engine(hass)
    feed = create_feed(engine.data, connection.user.id, dt_util.utcnow(), renew=True)
    engine.async_schedule_save()
    connection.send_result(msg["id"], feed_json(hass, feed, items=item_names(engine)))


@websocket_api.websocket_command({p.Required("type"): f"{DOMAIN}/calendar_feed/delete"})
@_expected_errors
@callback
def ws_calendar_feed_delete(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Turn the user's calendar feed off: its link stops working."""
    engine = _engine(hass)
    if delete_feed(engine.data, connection.user.id):
        engine.async_schedule_save()
    connection.send_result(msg["id"], feed_json(hass, None, items=item_names(engine)))
