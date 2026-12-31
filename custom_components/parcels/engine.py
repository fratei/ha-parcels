"""The Parcels engine.

The engine owns the stored data and makes every change to it: e-mails from
the mailbox coordinators, results of the AI worker, review actions and the
services. After each change it fires the parcel events, saves the store,
tells entities and WebSocket subscribers, and lets the notifier re-evaluate.

E-mail bodies only exist in memory while an e-mail is processed. The store
keeps a hash of each e-mail and the provider IDs needed to download it again.
"""

from __future__ import annotations

import asyncio
from collections import Counter
from collections.abc import (
    AsyncIterator,
    Callable,
    Collection,
    Coroutine,
    Iterable,
    Iterator,
    Mapping,
    Sequence,
)
from contextlib import asynccontextmanager
import copy
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, time, timedelta, tzinfo
import hashlib
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, CoreState, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_track_point_in_utc_time,
    async_track_time_change,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .ai_worker import AIWorker, error_location
from .awaiting import clear_order_links, review_keeps_link
from .config_flow import HUB_DEFAULTS
from .const import (
    AI_FIRST_SYNC_DAYS,
    CARRIER_NAMES,
    CONF_ADDRESS,
    CONF_AI_MODE,
    CONF_AI_TASK,
    CONF_ARCHIVE_DAYS,
    CONF_ENTRY_TYPE,
    CONF_OWNER,
    CONF_PURGE_DAYS,
    CONF_START_TIME,
    CONFIDENCE_APPLY,
    DEFAULT_AI_MODE,
    DEFAULT_ARCHIVE_DAYS,
    DEFAULT_PURGE_DAYS,
    DEFAULT_START_TIME,
    DOMAIN,
    ENTRY_TYPE_HUB,
    EVENT_DELIVERED,
    EVENT_ETA_CHANGED,
    EVENT_PARCEL_ADDED,
    EVENT_STATUS_CHANGED,
    ISSUE_PARSER_OUTDATED,
    REASON_AI_FILL,
    REASON_AI_REJECTED,
    REASON_LOW_CONFIDENCE,
    REASON_ORDER_NEWS,
    REASON_PAYMENT_REQUEST,
    REASON_RESTORED,
    REASON_UNKNOWN_FORMAT,
    REASON_UNKNOWN_SENDER,
    SIGNAL_AI_UPDATED,
    SIGNAL_DATA_UPDATED,
    UNTRACKED_GRACE,
    VERSION,
    AIMode,
    MailKind,
    ParcelStatus,
)
from .convert import (
    fill_contribution,
    fill_fields,
    fill_gaps,
    is_confident,
    message_origin_id,
    result_contributions,
    suggestion_from_result,
    suggestion_result,
)
from .customer_returns import (
    apply_return,
    infer_return_deliveries,
    mark_return_picked_up,
    pickup_suggestion,
    remove_return,
    return_origin,
)
from .dedup import (
    AI_ORDER_REPAIR_KEY,
    AMAZON_LINKS_KEY,
    AMAZON_REPAIR_KEY,
    CARRIER_NUMBER_REPAIR_KEY,
    FRAGMENT_REPAIR_KEY,
    HELD_GUESSES,
    INFERRED_REPAIR_KEY,
    NUMBER_REPAIR_KEY,
    ORDER_FOLD_KEY,
    ORDER_NEWS_AS_READ,
    ORDER_NEWS_CLOSE,
    ORDER_NEWS_NOTE,
    ORDER_NEWS_OPEN,
    ORDER_NEWS_READ,
    ORDER_NEWS_REPAIR_KEY,
    ORDER_NEWS_WAITS,
    PLACEHOLDER_REPAIR_KEY,
    RELAY_LINKS_KEY,
    REPAIR_KEY,
    REPAIR_VERSION,
    RETURN_REPAIR_KEY,
    SIZE_REPAIR_KEY,
    TYPED_JOIN_KEY,
    Contribution,
    DedupError,
    JoinKey,
    MergeSuggestion,
    Reconciled,
    accept_suggestion,
    accepted_order_news,
    add_owner,
    add_owner_to,
    amazon_shipment_id_counts,
    apply_contribution,
    archive_parcel,
    box_question,
    contribution_shells,
    dismiss_suggestion,
    fill_shop,
    fold_known_orders,
    held_order_news,
    infer_deliveries,
    is_hand_part,
    join_keys,
    join_typed_parcels,
    known_order,
    manual_origin_id,
    mark_delivered,
    mark_not_mine,
    merge_by_hand,
    message_outputs,
    message_shells,
    number_key_text,
    order_came_origins,
    parcel_numbers,
    parcel_reference_keys,
    reconcile,
    relay_tie_count,
    remove_message,
    remove_origins,
    remove_owner_from,
    remove_parcel_origins,
    remove_return_origins,
    repair_store,
    restore_cancellations,
    restore_flag,
    restore_hand_merge,
    revive_shell,
    split_parcel,
    unarchive_parcel,
    undo_auto_merge,
    undo_delivery,
    undo_hand_merge,
    update_parcel,
    waiting_order_news,
)
from .mail.errors import MAILBOX_ERRORS, MailNotFound
from .models import (
    FILL_ORIGIN_SUFFIX,
    FINAL_ATTEMPTS,
    FilteredItem,
    MessageRecord,
    MessageState,
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    ParcelState,
    ReviewItem,
    SenderPrefs,
    Source,
    Suggestion,
    carrier_like,
    dt_from_str,
    dt_to_str,
    is_carrier_mail,
    local_date,
    new_id,
    one_day,
    order_news,
    point_key,
    time_to_str,
)
from .news import (
    TRIGGER_DELIVERED,
    TRIGGER_OUT_FOR_DELIVERY,
    TRIGGER_READY_FOR_PICKUP,
    News,
    asked_at,
    async_tell,
    customs_news,
    eta_news,
    event_payload,
    ready_news,
    status_news,
)
from .parcelapp.sync import (
    DATES_REPAIR_KEY,
    ORDERED_REPAIR_KEY,
    repair_ordered,
    repair_parcel_dates,
)
from .parsers import (
    HELD_NOTES,
    NOTE_KNOWN_SENDER_UNPARSED,
    NOTE_ORDER_COMPLETED,
    NOTE_PAYMENT_REQUEST,
    is_refund,
    parse_message,
)
from .parsers.auth import verify_sender
from .parsers.base import (
    Eta,
    Link,
    MailMessage,
    ParsedShipment,
    ParseResult,
    SenderVerdict,
    message_hash,
)
from .parsers.order_link import order_page_link
from .parsers.prefilter import is_candidate
from .parsers.senders import (
    is_free_mail,
    is_shop_domain,
    lookup,
    organizational_domain,
    sender_address,
    ships_with_many,
)
from .parsers.tracking import (
    MAX_NUMBER_CHARS,
    PAACK_ID_RE,
    detect_carrier,
    normalize_tracking_number,
    strip_separators,
)
from .pickups import waiting
from .quiet import infer_quiet_deliveries
from .recipients import (
    Person,
    async_people,
    names_a_person,
    outcome as recipient_outcome,
)
from .return_window import RETURN_REMINDER, set_return_reminder
from .riding import Rides, day_rides, shared
from .seventeentrack import (
    PICKUP_PLACES_KEY,
    PICKUPS_READ_KEY,
    PICKUPS_READ_VERSION,
    PICKUPS_REPAIR_KEY,
    PICKUPS_REREAD_KEY,
    TIMELESS_REPAIR_KEY,
    mark_timeless_news,
    repair_pickups,
    restore_pickup_places,
)
from .siblings import infer_shipment_deliveries
from .statistics import earliest_day, record_forgotten, stored_months
from .store import FORGOTTEN_KEY, ParcelsStore, apply_retention, forgotten_before
from .translate import Translator
from .workdays import WorkingDays

if TYPE_CHECKING:
    from .alerts import AttentionAlerts
    from .buttons import NotificationButtons
    from .coordinator import MailboxCoordinator
    from .deadlines import DeadlineReminders
    from .doorstep import Doorstep
    from .mail import MailClient, MessageMeta
    from .notices import ParcelNotices
    from .notifier import Notifier
    from .parcelapp.sync import ParcelAppSync
    from .reminders import NumberReminders
    from .seventeentrack import SeventeenTrackSync
    from .widgets import WidgetRefresh

_LOGGER = logging.getLogger(__name__)

# Called with the keys a parcel the user adds or edits can join others by;
# raises to refuse them.
type KeyCheck = Callable[[set[JoinKey]], None]

# Events are only fired for changes that happened recently, so the first
# sync of a mailbox doesn't replay a month of deliveries.
EVENT_MAX_AGE = timedelta(days=1)
# How long Parcels remembers the deliveries it told automations of, so one
# placed again isn't told again: until it can't be news any more, which for
# a delivery with only its day is a day after that day ends.
TOLD_FOR = EVENT_MAX_AGE + timedelta(days=2)
# A parcel's new expected date or window is told at most this often: the
# first change at once, the last one when this time is up.
ETA_EVENT_THROTTLE = timedelta(minutes=10)
# An e-mail that fails to download or parse is tried again after these
# delays, one per failed try. After FINAL_ATTEMPTS tries, almost four days,
# Parcels gives up on it: Needs review shows it until the user retries or
# dismisses it.
RETRY_DELAYS = (
    timedelta(minutes=5),
    timedelta(minutes=15),
    timedelta(hours=1),
    timedelta(hours=4),
    timedelta(hours=12),
    timedelta(days=1),
    timedelta(days=2),
)
# A try due this soon is made by the check at hand: checks run a little early.
RETRY_SLACK = timedelta(minutes=1)
# Each check tries at most this many failed e-mails, oldest first, and stops
# after this many failures when no download of the check worked.
RETRY_MAX = 20
RETRY_STOP = 3
# When most downloads of a check fail, Parcels downloads again up to
# PROBE_FETCHES e-mails it read before, newest first. When PROBE_FAILURES of
# them fail too, or all that were tried, the mail server has a problem: the
# check fails, and no e-mail's tries count.
PROBE_FETCHES = 6
PROBE_FAILURES = 3
# A known sender whose e-mails the parser can't read this often within the
# window raises a repair issue; failures are remembered for UNPARSED_KEEP.
UNPARSED_THRESHOLD = 2
UNPARSED_WINDOW = timedelta(days=7)
UNPARSED_KEEP = timedelta(days=30)
MIN_NUMBER_CHARS = 5
# The diagnostics show the sender checks of this many e-mails under review.
MAX_SENDER_CHECKS = 20
# "Check again" reads at most this many of a parcel's e-mails, newest first.
CHECK_AGAIN_MAX_EMAILS = 5
# Set once the first mailbox sync after the update checked what an earlier
# release stored: open parcels without a date or items, and e-mails refused
# for their mail server (0.1.3 didn't know Outlook.com's).
FILL_CHECK_KEY = "fill_check"
# How many refund e-mails were dropped: they're not parcel events.
REFUNDS_KEY = "refunds_dropped"
# Set when the store of an earlier release is loaded. Once the mailboxes were
# read, what that release read is checked again: it couldn't tell refunds and
# customer returns apart, and its filter skipped some return e-mails. Then it
# holds what the check found.
RETURNS_CHECK_KEY = "returns_check"
# The returns check downloads at most this many e-mails, newest first...
RETURNS_CHECK_MAX = 100
# ... and looks at e-mails set aside only if they arrived this recently.
RETURNS_CHECK_WINDOW = timedelta(days=30)
# What an earlier release set aside, and could have misread.
SET_ASIDE = frozenset(
    {
        MessageState.NOT_PARCEL,
        MessageState.IGNORED,
        MessageState.DISMISSED,
        MessageState.FAILED,
        MessageState.FILTERED,
        MessageState.REVIEW,
    }
)
# The diagnostics count the e-mails of this many recent days.
RECENT_DAYS = 14
REASON_UNTRUSTED_SERVER = "untrusted_authserv"
# Set once the first mailbox sync after the update read again the Paack
# e-mails under review whose AI reading was rejected: earlier releases
# couldn't read Paack's order IDs.
PAACK_CHECK_KEY = "paack_check"
# The same for Leroy Merlin's e-mails, which earlier releases had no parser for.
LEROYMERLIN_CHECK_KEY = "leroymerlin_check"
# Set when the store of an earlier release is loaded. Once the mailboxes were
# read, Paack's recent e-mails whose parcels name no shop are read again by
# the parsers: releases before 0.1.7 couldn't read the shop. Then it holds
# what the check found.
PAACK_SHOP_CHECK_KEY = "paack_shop_check"
# The check reads Paack's e-mails of this many recent days...
PAACK_SHOP_CHECK_WINDOW = timedelta(days=14)
# ... at most this many, newest first.
PAACK_SHOP_CHECK_MAX = 50
# Set when the store of an earlier release is loaded. Once the mailboxes were
# read, Amazon's recent e-mails that the local AI read, or that wait in
# review, are read again by the parsers: releases before 0.1.16 couldn't read
# Amazon's Portuguese order confirmations. Then it holds what the check found.
AMAZON_AI_CHECK_KEY = "amazon_ai_check"
# The check reads Amazon's e-mails of this many recent days...
AMAZON_AI_CHECK_WINDOW = timedelta(days=30)
# ... at most this many, newest first.
AMAZON_AI_CHECK_MAX = 100
# Set when the store of an earlier release is loaded. Once the mailboxes were
# read, Amazon's recent e-mails whose only reading is a local AI answer that
# the user accepted are read again by the parsers, within the same days and
# limit as above; then Amazon's cancellations taken for partial ones cancel
# their parcel where it hasn't shipped. Then it holds what the check found.
AMAZON_ACCEPTED_CHECK_KEY = "amazon_accepted_check"
# Set when the store of an earlier release is loaded. Once the mailboxes were
# read, Leroy Merlin's recent e-mails that releases before 0.1.25 took for
# newsletters or no parcel are read again by the parsers. Then it holds what
# the check found.
LEROYMERLIN_MAILING_CHECK_KEY = "leroymerlin_mailing_check"
# The check reads Leroy Merlin's e-mails of this many recent days...
LEROYMERLIN_MAILING_CHECK_WINDOW = timedelta(days=30)
# ... at most this many, newest first.
LEROYMERLIN_MAILING_CHECK_MAX = 50
# When the user stops ignoring a sender, its e-mails ignored in this many
# recent days are read again...
UNIGNORE_REREAD_WINDOW = timedelta(days=30)
# ... at most this many, newest first.
UNIGNORE_REREAD_MAX = 50
# The hashes of those e-mails still to read again, oldest first: kept in the
# store, so that a restart doesn't skip them.
UNIGNORE_REREAD_KEY = "unignore_reread"
# Set while every mailbox waits to list its lookback period again until none
# is being read: kept in the store, so that a restart doesn't skip it.
RELIST_KEY = "relist"
# Set once what releases before 0.1.26 counted towards the repair "Shipping
# e-mails from … aren't understood" was dropped, with those repairs: they
# counted every e-mail of a known sender no parser read, surveys and invoices
# too, and now only those that turn out to be about a parcel count.
UNPARSED_RULE_KEY = "unparsed_rule"
# Set when the store of an earlier release is loaded. Once the mailboxes were
# read, the e-mails waiting in review are read again by the parsers: releases
# before 0.1.27 took surveys, review requests, carriers' receipts and invoices
# for shipping news. Then it holds what the check found.
TOPIC_CHECK_KEY = "topic_check"
# The check reads at most this many e-mails, newest first.
TOPIC_CHECK_MAX = 50
# Set when the store of 0.1.27 is loaded, once its own check above read the
# e-mails waiting in review: it knew surveys by a fixed list of phrases. Once
# the mailboxes were read, those e-mails are read again, as by that check.
# Then it holds what the check found.
TOPIC_RECHECK_KEY = "topic_recheck"
# Set when the store of 0.1.27 is loaded, with when it started. Once the
# mailboxes were read, the e-mails it took for no parcel since then are read
# again by the parsers: it took deliveries whose subject also asked for a
# review for surveys. Then it holds what the check found.
SURVEY_CHECK_KEY = "survey_check"
# Set when the store of 0.1.28 is loaded, with when it started. Once the
# mailboxes were read, the e-mails it took for no parcel are read again by the
# parsers, as by the check above: it took deliveries whose text also asked for
# a rating for surveys. Then it holds what the check found.
SURVEY_RECHECK_KEY = "survey_recheck"
# The check reads the e-mails of this many recent days, as a mailbox's first
# read does...
SURVEY_CHECK_WINDOW = timedelta(days=30)
# ... at most this many, newest first.
SURVEY_CHECK_MAX = 50
# The release that last started, and how many parcels reconciling changed as
# it first started: what a new release's rules change then isn't news.
RELEASE_KEY = "release"
# The reports of the deliveries automations were told of lately, with when
# they happened: kept in the store, so that after a restart a delivery told
# isn't told again, and one that wasn't still can be.
TOLD_KEY = "told"
# The parcels automations were told are ready for pickup, while they wait,
# with the point each was told at: kept in the store, so that a restart
# tells one at most once (see ParcelsEngine._pickup_news).
PICKUPS_KEY = "pickups_told"
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def validation_error(key: str, **placeholders: str) -> ServiceValidationError:
    """Return a translated error for a bad request."""
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders=placeholders or None,
    )


def manual_carrier(value: str, carrier: str | None) -> str | None:
    """Return the carrier of a number the user typed: theirs, or Paack's.

    Only Paack's order IDs have their shape, so a typed one is Paack's.
    """
    if carrier:
        return carrier
    return "paack" if PAACK_ID_RE.fullmatch(normalize_tracking_number(value)) else None


def manual_number(value: str, carrier: str | None = None) -> str:
    """Return a tracking number the user typed, normalised, or raise.

    A Paack order ID keeps its case and its "_1" suffix, for Paack only.
    """
    number = normalize_tracking_number(value)
    if carrier == "paack" and PAACK_ID_RE.fullmatch(number):
        return number
    if (
        not MIN_NUMBER_CHARS <= len(number) <= MAX_NUMBER_CHARS
        or not number.replace("/", "").isalnum()
    ):
        raise validation_error("invalid_tracking_number")
    return number


def plausible_number(value: str) -> bool:
    """Return True when a free text the user typed can be a tracking number.

    For a reply to a reminder and the page's "Add tracking number" form
    (``numberProblem`` in ``frontend/src/forms.ts``), where words come too
    ("thanks", "já chegou"). Without spaces, dashes and dots it's ASCII
    letters and digits with at least one digit, or a Paack order ID. Edit and
    ``parcels.update`` keep ``manual_number``'s rule.
    """
    # Before uppercasing, which makes "ß" "SS".
    number = strip_separators(value)
    if not number.isascii():
        return False
    if PAACK_ID_RE.fullmatch(number):
        return True
    return (
        MIN_NUMBER_CHARS <= len(number) <= MAX_NUMBER_CHARS
        and number.isalnum()
        and any(char.isdigit() for char in number)
    )


def review_reason(verdict: SenderVerdict, result: ParseResult) -> str:
    """Return why an e-mail needs review."""
    if not verdict.authenticated:
        return verdict.reason or "no_auth_header"
    if not verdict.known:
        return REASON_UNKNOWN_SENDER
    if NOTE_PAYMENT_REQUEST in result.notes:
        return REASON_PAYMENT_REQUEST
    if result.is_parcel:
        return REASON_LOW_CONFIDENCE
    return REASON_UNKNOWN_FORMAT


def _paack_rejected(item: ReviewItem) -> bool:
    """Return True for an e-mail from or about Paack whose AI reading was rejected."""
    if item.reason != REASON_AI_REJECTED:
        return False
    info = lookup(item.sender_domain)
    return (info is not None and info.carrier == "paack") or (
        item.suggestion is not None and item.suggestion.carrier == "paack"
    )


def _leroymerlin_rejected(item: ReviewItem) -> bool:
    """Return True for Leroy Merlin's e-mail whose AI reading was rejected."""
    if item.reason != REASON_AI_REJECTED:
        return False
    info = lookup(item.sender_domain)
    return info is not None and info.parser == "leroymerlin"


def _aware(value: datetime) -> datetime:
    """Return ``value`` with a time zone; naive values are UTC."""
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _domain(address: str) -> str:
    """Return the lowercased domain of an address or a bare domain: of who
    sent it, behind Apple's private relay (see ``senders.sender_address``)."""
    return (
        sender_address(address.strip()).rpartition("@")[2].strip().lower().rstrip(">")
    )


def _unparsed_times(values: Any, now: datetime) -> dict[str, datetime]:
    """Return a sender's counted e-mails still kept: arrival time by key.

    Earlier releases stored a list of times: each counts as its own e-mail.
    """
    if isinstance(values, Mapping):
        pairs = [(str(key), value) for key, value in values.items()]
    elif isinstance(values, list):
        pairs = [(str(value), value) for value in values]
    else:
        return {}
    return {
        key: t
        for key, value in pairs
        if (t := dt_from_str(value)) is not None and now - t <= UNPARSED_KEEP
    }


# An e-mail whose headers failed to download is stored under this prefix and
# a hash of its mailbox and provider ID, until its headers are read.
UNREAD_PREFIX = "u:"


def unread_key(entry_id: str, provider_id: str) -> str:
    """Return the key of an e-mail of a mailbox whose headers aren't read."""
    digest = hashlib.sha256(f"{entry_id}|{provider_id}".encode()).hexdigest()
    return UNREAD_PREFIX + digest[:32]


def is_unread_key(key: str) -> bool:
    """Return True for the key of an e-mail whose headers aren't read."""
    return key.startswith(UNREAD_PREFIX)


@dataclass(slots=True)
class _Pickup:
    """What automations heard of a parcel waiting for pickup."""

    # Its point, as compared (see point_key).
    point: str
    # When it's told, for a day it can be collected from that's still to come.
    due: datetime | None = None
    # It was told ready for pickup at this point.
    told: bool = False


@dataclass(slots=True)
class MailboxRuntime:
    """A loaded mailbox entry: its API client and polling coordinator."""

    entry: ConfigEntry
    client: MailClient
    coordinator: MailboxCoordinator | None = None
    # The first sync, which runs in the background.
    first_sync: asyncio.Task[None] | None = None

    @property
    def entry_id(self) -> str:
        """Return the config entry ID."""
        return self.entry.entry_id

    @property
    def address(self) -> str:
        """Return the mailbox address."""
        return str(self.entry.data.get(CONF_ADDRESS) or self.entry.title)

    @property
    def owner(self) -> str | None:
        """Return the person entity that owns the mailbox, if set."""
        return self.entry.options.get(CONF_OWNER) or None


@dataclass(slots=True)
class MailCheck:
    """What one check of a mailbox downloaded, to tell outages apart.

    With ``retry_all``, as for a refresh the user asked for, failed e-mails
    are tried before their time; those tries (``early``) don't count.
    """

    retry_all: bool = False
    # The e-mails whose download failed in this check, with the error.
    failed: dict[str, Exception] = field(default_factory=dict)
    early: set[str] = field(default_factory=set)
    # The e-mails this check downloaded or tried.
    tried: set[str] = field(default_factory=set)
    # How many downloads worked.
    ok: int = 0


def _parse_with_recipient(
    message: MailMessage,
    verdict: SenderVerdict,
    tz: tzinfo,
    holidays: frozenset[date],
    people: Sequence[Person],
) -> ParseResult:
    """Parse an e-mail, and say what its recipient fields say of the people.

    A shop that is a person's full name is someone of the home, e.g. who
    sends a return: it names no shop (#42 round 1).
    """
    result = parse_message(message, verdict, tz, holidays)
    if result.is_parcel:
        result.recipient = recipient_outcome(message.own_text, people)
        if result.merchant and names_a_person(result.merchant, people):
            result.merchant = None
    return result


@dataclass(slots=True)
class Refetch:
    """The result of downloading a stored e-mail again."""

    message: MailMessage | None = None
    mailbox: MailboxRuntime | None = None
    # True when every mailbox reported the e-mail deleted.
    gone: bool = False


@dataclass(frozen=True, slots=True)
class AddedParcel:
    """The result of adding a parcel by hand."""

    parcel_id: str
    # The number was already a parcel's, which stays as it is (#33).
    already_tracked: bool = False


def _tracked_keys(parcel: Parcel) -> set[JoinKey]:
    """Return the keys of what a parcel is tracked by.

    Its tracking numbers, whatever their carrier, shipment references and
    Amazon shipments: not its orders, even one that may be a tracking
    number (see ``join_keys``).
    """
    keys: set[JoinKey] = {("number", key.number) for key in parcel_numbers(parcel)}
    keys.update(("reference", *key) for key in parcel_reference_keys(parcel))
    keys.update(("shipment", value) for value in parcel.state.amazon_shipment_ids)
    return keys


def tracked_by_hand(data: ParcelsData, origin: Origin) -> str | None:
    """Return the parcel a number typed by hand already tracks, if any.

    ``origin`` is the hand add's. The same number counts whatever carrier
    was typed with it. Of several parcels, one with that very number comes
    first, not a package that only shares its shipment's reference (Paack's
    "…_1", "…_2"), then one of who adds it, then a shared one.
    """
    added = Parcel(
        id=origin.id,
        created=origin.time,
        updated=origin.time,
        origins={origin.id: origin},
    )
    keys = _tracked_keys(added)
    tracked = [
        p for p in data.parcels.values() if not keys.isdisjoint(_tracked_keys(p))
    ]
    if not tracked:
        return None
    owners = set(origin.owners)
    numbers = {key for key in keys if key[0] == "number"}
    return min(
        tracked,
        key=lambda p: (
            numbers.isdisjoint(_tracked_keys(p)),
            owners.isdisjoint(p.state.owners),
            p.private,
        ),
    ).id


@callback
def get_engine(hass: HomeAssistant) -> ParcelsEngine | None:
    """Return the engine of the loaded hub entry."""
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_HUB:
            engine = getattr(entry, "runtime_data", None)
            if isinstance(engine, ParcelsEngine):
                return engine
    return None


def _latest_news(parcel: Parcel, status: ParcelStatus) -> datetime | None:
    """Return when the newest dated news of a parcel's status came.

    Not an inferred event's, nor one whose day isn't known.
    """
    return max(
        (
            event.time
            for event in parcel.events
            if event.status is status
            and not (event.inferred or event.undated or event.dayless)
        ),
        default=None,
    )


def _held(parcel: Parcel) -> tuple[Any, ...]:
    """Return what a parcel shows devices: its statuses and when it's due."""
    state = parcel.state
    return (state.status, state.news_status, state.eta)


def add_by_hand(
    data: ParcelsData,
    origin: Origin,
    event: ParcelEvent,
    private: bool,
    check: KeyCheck | None,
    now: datetime,
) -> AddedParcel:
    """Add the parcel of a number typed by hand: ``origin`` and its ``event``.

    A number or shipment reference that's already a parcel's leaves that
    parcel as it is, for everyone, its owners included (#33): nothing
    joins it, so the carrier, shop and Private typed with it don't apply,
    and its owners edit it to change it (see ``tracked_by_hand``).
    Otherwise ``check`` gets the keys the parcel can join others by, such
    as the order a typed number may be (see ``typed_order_key``), and
    raises to refuse them.
    """
    if (tracked := tracked_by_hand(data, origin)) is not None:
        return AddedParcel(tracked, already_tracked=True)
    added = Parcel(
        id=origin.id,
        created=now,
        updated=now,
        origins={origin.id: origin},
        events=[event],
    )
    if check is not None:
        check(join_keys(added))
    applied = apply_contribution(
        data, Contribution(origin=origin, events=[event], private=private), now
    )
    return AddedParcel(str(applied.parcel_id))


class ParcelsEngine:
    """Owns the Parcels data and every change to it."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialise the engine of the hub entry."""
        self.hass = hass
        self.entry = entry
        self.store = ParcelsStore(hass)
        self.notifier: Notifier | None = None
        self.tracker: SeventeenTrackSync | None = None
        self.parcelapp: ParcelAppSync | None = None
        self.reminders: NumberReminders | None = None
        self.widgets: WidgetRefresh | None = None
        self.alerts: AttentionAlerts | None = None
        self.notices: ParcelNotices | None = None
        self.buttons: NotificationButtons | None = None
        self.doorstep: Doorstep | None = None
        self.deadlines: DeadlineReminders | None = None
        self.ai = AIWorker(self)
        self.translator = Translator(self)
        self.workdays = WorkingDays(hass)
        self.mailboxes: dict[str, MailboxRuntime] = {}
        # What the owner tools did since the start, counted only.
        self.owner_counts: Counter[str] = Counter()
        self._statuses: dict[str, ParcelStatus] = {}
        self._inflight: dict[str, asyncio.Event] = {}
        # Old e-mails listed again after Parcels forgot them, since the start.
        self._old_skipped = 0
        self._unsubs: list[CALLBACK_TYPE] = []
        self._started = False
        # Mailboxes being read, and mailboxes with more e-mails to read soon.
        # Parcels are reconciled once all of them are done.
        self._syncing: set[str] = set()
        self._more: set[str] = set()
        # E-mails of senders no longer ignored are being read again.
        self._rereading = False
        self._reconciling = False
        # How reconciling failed since the start, for diagnostics.
        self._reconcile_failed: dict[str, Any] | None = None
        self._suggestions: dict[str, MergeSuggestion] = {}
        # Parcels whose delivery the user took back since events were fired.
        self._taken_back: set[str] = set()
        # The reports of the deliveries automations were told of lately: when
        # each happened, and the parcel it was told with (see _delivery_keys()).
        self._told: dict[str, tuple[datetime, str]] = {}
        # Changes wait for the mailboxes being read, as reconciling does.
        self._events_waiting = False
        # The parcels the start changed, as a release repairs or places e-mails
        # again, with the status each was left with (see placed_again()).
        self._placed_again: dict[str, str] = {}
        # What each parcel was made of as the engine started (see started_with()).
        self._started_with: dict[str, tuple[frozenset[str], ParcelState]] = {}
        # The expected date and window automations last heard of, by parcel,
        # when they last heard of a change, and the timer for a change that
        # waits for ETA_EVENT_THROTTLE.
        self._etas: dict[str, _EtaKey] = {}
        self._eta_told: dict[str, datetime] = {}
        self._eta_timer: CALLBACK_TYPE | None = None
        # The parcels an Undo of a merge by hand gave back without a date:
        # their first date isn't news (#49).
        self._undone_dateless: set[str] = set()
        # When each parcel's customs hold began asking for payment, as
        # automations last heard of it (see news.py).
        self._asked: dict[str, datetime | None] = {}
        # What automations heard of each parcel waiting for pickup, and the
        # timer for the next day one can be collected from (see
        # _pickup_news()).
        self._pickups: dict[str, _Pickup] = {}
        self._pickup_timer: CALLBACK_TYPE | None = None
        self._pickup_at: datetime | None = None

    # -- Properties -------------------------------------------------------

    @property
    def started(self) -> bool:
        """Return True between async_start and async_stop."""
        return self._started

    @property
    def reading_mail(self) -> bool:
        """Return True while mailboxes are read: news waits for them."""
        return bool(self._syncing or self._more)

    @callback
    def look_again_after_mail(self) -> None:
        """Tell what changed once the mailboxes being read are done."""
        if self.reading_mail:
            self._events_waiting = True

    @property
    def data(self) -> ParcelsData:
        """Return the stored data."""
        return self.store.data

    @property
    def options(self) -> dict[str, Any]:
        """Return the hub options, with defaults for missing ones."""
        return {**HUB_DEFAULTS, **self.entry.options}

    @property
    def tz(self) -> tzinfo:
        """Return Home Assistant's time zone."""
        return dt_util.get_default_time_zone()

    @property
    def ai_entity(self) -> str | None:
        """Return the AI task entity, if one is configured."""
        return self.entry.options.get(CONF_AI_TASK) or None

    @property
    def ai_mode(self) -> AIMode:
        """Return the configured AI mode."""
        try:
            return AIMode(self.entry.options.get(CONF_AI_MODE, DEFAULT_AI_MODE))
        except ValueError:
            return DEFAULT_AI_MODE

    @property
    def ai_active(self) -> bool:
        """Return True when e-mails may be sent to the AI."""
        return bool(self.ai_entity) and self.ai_mode is not AIMode.OFF

    # -- NotifierHost -----------------------------------------------------

    def visible_parcels(self) -> list[Parcel]:
        """Return the parcels that aren't archived."""
        return [p for p in self.data.parcels.values() if p.archived is None]

    @callback
    def async_schedule_save(self) -> None:
        """Save the store soon; a stopped engine never saves again.

        After a reload of the hub, a new engine owns the stored data.
        """
        if self._started:
            self.store.async_schedule_save()

    def placed_again(self) -> dict[str, str]:
        """Return, once, the parcels the start changed and the status each got.

        That is what a new release repairs, or the e-mails it places in other
        parcels than an earlier release did: not news, so it fires no events,
        and devices get it quietly.
        """
        placed, self._placed_again = self._placed_again, {}
        return placed

    def started_with(self) -> dict[str, tuple[frozenset[str], ParcelState]]:
        """Return, once, the origins and state of each parcel as the engine started.

        The start's repairs and reconcile, and mail checks before the
        notifier's first look, may merge parcels devices were told of today:
        the notifier finds them by their origins, and sees by their states
        whether what the devices show of them changed.
        """
        started, self._started_with = self._started_with, {}
        return started

    # -- Lifecycle --------------------------------------------------------

    async def async_start(self) -> None:
        """Load the store and start the scheduled jobs and the AI worker."""
        await self.store.async_load()
        await self.workdays.async_load(
            dt_util.now(self.tz).date(), earliest_day(self.data.parcels.values())
        )
        data = self.data
        data.engine.setdefault("synced", {})
        now = dt_util.utcnow()
        before = {pid: _held(parcel) for pid, parcel in data.parcels.items()}
        self._started_with = {
            pid: (frozenset(parcel.origins), parcel.state)
            for pid, parcel in data.parcels.items()
        }
        if int(data.engine.get(REPAIR_KEY) or 0) < REPAIR_VERSION:
            self._repair(now)
        if DATES_REPAIR_KEY not in data.engine:
            # Before the Parcel app source starts: without a key, it forgets
            # its deliveries.
            fixed = repair_parcel_dates(data, now, self.tz)
            data.engine[DATES_REPAIR_KEY] = fixed
            if fixed:
                _LOGGER.info("Parcels placed Parcel app events on %d parcels", fixed)
            self.store.async_schedule_save()
        if PICKUPS_REPAIR_KEY not in data.engine:
            data.engine[PICKUPS_REPAIR_KEY] = repair_pickups(data, now, self.tz)
            self.store.async_schedule_save()
        if PICKUP_PLACES_KEY not in data.engine:
            data.engine[PICKUP_PLACES_KEY] = restore_pickup_places(data, now, self.tz)
            self.store.async_schedule_save()
        if int(data.engine.get(PICKUPS_READ_KEY) or 0) < PICKUPS_READ_VERSION:
            data.engine[PICKUPS_REREAD_KEY] = repair_pickups(data, now, self.tz)
            data.engine[PICKUPS_READ_KEY] = PICKUPS_READ_VERSION
            self.store.async_schedule_save()
        if TIMELESS_REPAIR_KEY not in data.engine:
            data.engine[TIMELESS_REPAIR_KEY] = mark_timeless_news(data, now)
            self.store.async_schedule_save()
        if ORDER_FOLD_KEY not in data.engine:
            data.engine[ORDER_FOLD_KEY] = fold_known_orders(data, now)
            self.store.async_schedule_save()
        if TYPED_JOIN_KEY not in data.engine:
            data.engine[TYPED_JOIN_KEY] = join_typed_parcels(data, now)
            self.store.async_schedule_save()
        if UNPARSED_RULE_KEY not in data.engine:
            self._drop_unparsed_counts()
            data.engine[UNPARSED_RULE_KEY] = {"done": dt_to_str(now)}
            self.store.async_schedule_save()
        if data.engine.pop(RELIST_KEY, None):
            # No mailbox is being read yet.
            self._relist()
            self.store.async_schedule_save()
        if not (data.parcels or data.review):
            # Nothing stored by an earlier release to check after the update.
            data.engine.setdefault(FILL_CHECK_KEY, True)
        # What 0.1.27 stored of its own check, before it's planned below.
        topic_check = data.engine.get(TOPIC_CHECK_KEY)
        for key in (
            RETURNS_CHECK_KEY,
            PAACK_SHOP_CHECK_KEY,
            AMAZON_AI_CHECK_KEY,
            AMAZON_ACCEPTED_CHECK_KEY,
            LEROYMERLIN_MAILING_CHECK_KEY,
            TOPIC_CHECK_KEY,
        ):
            data.engine.setdefault(
                key,
                {"before": dt_to_str(now)}
                if data.messages
                else {"done": dt_to_str(now)},
            )
        if not {TOPIC_RECHECK_KEY, SURVEY_CHECK_KEY} <= data.engine.keys():
            self._plan_topic_recheck(topic_check, now)
            self.store.async_schedule_save()
        if SURVEY_RECHECK_KEY not in data.engine:
            # Before the release that started last is noted.
            self._plan_survey_recheck(now)
            self.store.async_schedule_save()
        self._reconcile_new_release(now)
        self._placed_again = {
            pid: parcel.state.news_status.value
            for pid, parcel in data.parcels.items()
            if before.get(pid) != _held(parcel)
        }
        self._statuses = {pid: p.state.news_status for pid, p in data.parcels.items()}
        self._etas = {pid: _eta_key(p.state.eta) for pid, p in data.parcels.items()}
        self._asked = {pid: asked_at(p.state) for pid, p in data.parcels.items()}
        self._pickups = self._load_pickups(now)
        self._load_told(now)
        if clear_order_links(data):
            self.store.async_schedule_save()
        self._started = True
        self._plan_pickup_timer()
        # What came while Home Assistant was down, once automations listen.
        self._unsubs.append(async_at_started(self.hass, self._async_pickups_started))
        self._run_retention(now)
        self._unsubs.append(
            async_track_time_change(
                self.hass, self._async_daily, hour=3, minute=15, second=0
            )
        )
        self._unsubs.append(
            async_track_time_change(
                self.hass, self._async_midnight, hour=0, minute=0, second=5
            )
        )
        self.ai.async_start()

    async def async_stop(self) -> None:
        """Stop the jobs and the AI worker, and save.

        Changes waiting for a mail check to end are told first: after the
        next start, they aren't news.
        """
        while self._unsubs:
            self._unsubs.pop()()
        self._cancel_eta_timer()
        await self.ai.async_stop()
        if self._started and self._events_waiting:
            with one_day():
                self._fire_events(dt_util.utcnow())
        self._started = False
        # After the last events: they may plan it again.
        self._cancel_pickup_timer()
        await self.store.async_save()

    @callback
    def async_create_task(
        self, coro: Coroutine[Any, Any, Any], name: str
    ) -> asyncio.Task[Any]:
        """Run ``coro`` in the background until the hub entry unloads."""
        return self.entry.async_create_background_task(self.hass, coro, name)

    @callback
    def _async_daily(self, _now: datetime) -> None:
        """Apply retention and drop data of removed mailboxes."""
        self._drop_unknown_mailboxes()
        self._run_retention(dt_util.utcnow())

    @callback
    def _async_midnight(self, _now: datetime) -> None:
        """Refresh what depends on the date, e.g. inferred deliveries."""
        self.async_create_task(
            self.workdays.async_load(
                dt_util.now(self.tz).date(), earliest_day(self.data.parcels.values())
            ),
            "parcels_workdays",
        )
        self.async_changed()
        self.ai.wake()

    @callback
    def _repair(self, now: datetime) -> None:
        """Fix what earlier releases stored, once per repair version.

        The steps of the versions the store already had are skipped. Parcels
        are reconciled right after, as on every start.
        """
        data = self.data
        since = int(data.engine.get(REPAIR_KEY) or 0)
        changed = repair_store(data, now, since=since)
        if since < 10:
            # The Parcel app's "Ordered" of an Amazon order wasn't shipped (#40);
            # after a rollback, added to the first run's count.
            before = data.engine.get(ORDERED_REPAIR_KEY)
            data.engine[ORDERED_REPAIR_KEY] = repair_ordered(data, now) + (
                before if isinstance(before, int) else 0
            )
        data.engine[REPAIR_KEY] = REPAIR_VERSION
        if changed:
            _LOGGER.info("Parcels updated %d stored parcels", len(changed))
        self.async_schedule_save()

    @callback
    def _reconcile_new_release(self, now: datetime) -> None:
        """Reconcile once as a release first starts, before statuses are noted.

        Its rules may put e-mails in other parcels than an earlier release
        did, and take back its guesses they don't make: that isn't news, so
        it fires no events. A new store has nothing to reconcile.

        A failure doesn't keep the hub from starting. It's noted for the
        diagnostics, the next reconcile tries again, and so does the next
        start.
        """
        data = self.data
        release = data.engine.get(RELEASE_KEY)
        if (
            isinstance(release, dict)
            and release.get("version") == VERSION
            and "error" not in release
        ):
            return
        changed = 0
        if data.parcels:
            try:
                result = reconcile(data, now)
            except Exception as err:
                location = self._reconcile_failure(err, now)
                data.engine[RELEASE_KEY] = {"version": VERSION, "error": location}
                self.store.async_schedule_save()
                return
            changed = len(result.changed | result.removed)
            if changed:
                _LOGGER.info("Parcels placed again the e-mails of %d parcels", changed)
        data.engine[RELEASE_KEY] = {"version": VERSION, "changed": changed}
        self.store.async_schedule_save()

    # -- Reconciling ------------------------------------------------------

    @callback
    def begin_sync(self, entry_id: str) -> None:
        """Note that a mailbox is being read."""
        self._syncing.add(entry_id)

    @callback
    def end_sync(self, entry_id: str, *, more: bool, ok: bool = True) -> None:
        """Note that a mailbox was read; ``more`` when it continues soon.

        Once no mailbox is being read, parcels are reconciled, and then
        automations are told what changed meanwhile. After the first sync
        that worked, what an earlier release stored is checked once.
        """
        self._syncing.discard(entry_id)
        if more:
            self._more.add(entry_id)
        else:
            self._more.discard(entry_id)
        if self._reconcile(dt_util.utcnow()) or self._events_due():
            self.async_changed(reconcile=False)
        if self.data.engine.get(RELIST_KEY) and not self._syncing:
            # After the sync stores its cursor and notes the mailbox as read.
            self.hass.loop.call_soon(self._relist_when_idle)
        if ok and self._started and not (self._syncing or self._more):
            self._reread_unignored()
            self._start_checks()

    def _plan_topic_recheck(self, topic_check: Any, now: datetime) -> None:
        """Plan the checks of what 0.1.27 read, once after the update.

        ``topic_check`` is what 0.1.27 stored of its own check. Once that
        check read the e-mails waiting in review, they're read again; until
        then, it reads those waiting now. The e-mails it took for no parcel
        since it started are read again too. A store of an earlier release
        has nothing of 0.1.27 to check: its own check reads every e-mail in
        review.
        """
        engine = self.data.engine
        done = {"done": dt_to_str(now)}
        if not isinstance(topic_check, dict) or not self.data.messages:
            engine.setdefault(TOPIC_RECHECK_KEY, done)
            engine.setdefault(SURVEY_CHECK_KEY, dict(done))
            return
        since = topic_check.get("before") or topic_check.get("done")
        engine.setdefault(
            SURVEY_CHECK_KEY,
            {"before": dt_to_str(now), "since": since} if since else dict(done),
        )
        if {"started", "done"} & topic_check.keys():
            engine.setdefault(TOPIC_RECHECK_KEY, {"before": dt_to_str(now)})
        else:
            topic_check["before"] = dt_to_str(now)
            engine.setdefault(TOPIC_RECHECK_KEY, done)

    def _plan_survey_recheck(self, now: datetime) -> None:
        """Plan reading again what 0.1.28 took for no parcel, once after the update.

        Its store is known by the release it noted. The e-mails it first read
        are read again, from when it first started, and so are those its own
        check read again, from when 0.1.27 started. When that check didn't
        start yet, it reads them itself. Any other store has nothing of 0.1.28
        to read again.
        """
        engine = self.data.engine
        release = engine.get(RELEASE_KEY)
        if not (
            isinstance(release, dict)
            and release.get("version") == "0.1.28"
            and self.data.messages
        ):
            engine[SURVEY_RECHECK_KEY] = {"done": dt_to_str(now)}
            return
        survey = engine.get(SURVEY_CHECK_KEY)
        since = None
        if isinstance(survey, dict):
            since = survey.get("before") or survey.get("done")
            if "before" in survey and {"started", "done"} & survey.keys():
                since = survey.get("since") or since
        engine[SURVEY_RECHECK_KEY] = {
            "before": dt_to_str(now),
            "since": since or dt_to_str(_EPOCH),
        }

    @callback
    def _start_checks(self) -> None:
        """Start the one-time checks of what an earlier release stored.

        Every mailbox lists its lookback period again on its next sync, as on
        its first: what the filter of an earlier release skipped is read then.
        """
        engine = self.data.engine
        check = engine.get(RETURNS_CHECK_KEY)
        before = None
        if isinstance(check, dict) and not {"started", "done"} & check.keys():
            before = dt_from_str(check.get("before"))
        shop_check = engine.get(PAACK_SHOP_CHECK_KEY)
        shops = None
        if isinstance(shop_check, dict) and not {"started", "done"} & shop_check.keys():
            shops = dt_from_str(shop_check.get("before"))
        amazon_check = engine.get(AMAZON_AI_CHECK_KEY)
        amazon_ai = None
        if (
            isinstance(amazon_check, dict)
            and not {"started", "done"} & amazon_check.keys()
        ):
            amazon_ai = dt_from_str(amazon_check.get("before"))
        accepted_check = engine.get(AMAZON_ACCEPTED_CHECK_KEY)
        accepted = None
        if (
            isinstance(accepted_check, dict)
            and not {"started", "done"} & accepted_check.keys()
        ):
            accepted = dt_from_str(accepted_check.get("before"))
        mailing_check = engine.get(LEROYMERLIN_MAILING_CHECK_KEY)
        mailing = None
        if (
            isinstance(mailing_check, dict)
            and not {"started", "done"} & mailing_check.keys()
        ):
            mailing = dt_from_str(mailing_check.get("before"))
        topic_check = engine.get(TOPIC_CHECK_KEY)
        topics = None
        if (
            isinstance(topic_check, dict)
            and not {"started", "done"} & topic_check.keys()
        ):
            topics = dt_from_str(topic_check.get("before"))
        recheck_check = engine.get(TOPIC_RECHECK_KEY)
        recheck = None
        if (
            isinstance(recheck_check, dict)
            and not {"started", "done"} & recheck_check.keys()
        ):
            recheck = dt_from_str(recheck_check.get("before"))
        survey_check = engine.get(SURVEY_CHECK_KEY)
        survey = None
        if (
            isinstance(survey_check, dict)
            and not {"started", "done"} & survey_check.keys()
            and (survey_before := dt_from_str(survey_check.get("before")))
        ):
            # Without a start it can read, the check reads nothing.
            survey = (
                dt_from_str(survey_check.get("since")) or survey_before,
                survey_before,
            )
        survey_recheck_check = engine.get(SURVEY_RECHECK_KEY)
        survey_recheck = None
        if (
            isinstance(survey_recheck_check, dict)
            and not {"started", "done"} & survey_recheck_check.keys()
            and (recheck_before := dt_from_str(survey_recheck_check.get("before")))
        ):
            survey_recheck = (
                dt_from_str(survey_recheck_check.get("since")) or recheck_before,
                recheck_before,
            )
        fill = not engine.get(FILL_CHECK_KEY)
        paack = not engine.get(PAACK_CHECK_KEY)
        leroymerlin = not engine.get(LEROYMERLIN_CHECK_KEY)
        if (
            before is None
            and shops is None
            and amazon_ai is None
            and accepted is None
            and mailing is None
            and topics is None
            and recheck is None
            and survey is None
            and survey_recheck is None
            and not (fill or paack or leroymerlin)
        ):
            return
        if before is not None:
            check["started"] = dt_to_str(dt_util.utcnow())
            check["relisted"] = self._relist()
        if shops is not None:
            shop_check["started"] = dt_to_str(dt_util.utcnow())
        if amazon_ai is not None:
            amazon_check["started"] = dt_to_str(dt_util.utcnow())
        if accepted is not None:
            accepted_check["started"] = dt_to_str(dt_util.utcnow())
        if mailing is not None:
            mailing_check["started"] = dt_to_str(dt_util.utcnow())
        if topics is not None:
            topic_check["started"] = dt_to_str(dt_util.utcnow())
        if recheck is not None:
            recheck_check["started"] = dt_to_str(dt_util.utcnow())
        if survey is not None:
            survey_check["started"] = dt_to_str(dt_util.utcnow())
        if survey_recheck is not None:
            survey_recheck_check["started"] = dt_to_str(dt_util.utcnow())
        engine[FILL_CHECK_KEY] = True
        engine[PAACK_CHECK_KEY] = True
        engine[LEROYMERLIN_CHECK_KEY] = True
        self.async_schedule_save()
        self.async_create_task(
            self._async_checks(
                before,
                shops=shops,
                amazon_ai=amazon_ai,
                accepted=accepted,
                fill=fill,
                paack=paack,
                leroymerlin=leroymerlin,
                leroymerlin_mailing=mailing,
                topics=topics,
                topic_recheck=recheck,
                survey=survey,
                survey_recheck=survey_recheck,
            ),
            "parcels checks",
        )

    @callback
    def _relist_when_idle(self) -> None:
        """Have every mailbox read its lookback period again on its next sync.

        A mailbox being read would store its cursor afterwards: then every
        mailbox does so once none is being read, even after a restart.
        """
        engine = self.data.engine
        if self._syncing:
            engine[RELIST_KEY] = True
        else:
            engine.pop(RELIST_KEY, None)
            self._relist()
        self.async_schedule_save()

    @callback
    def _relist(self) -> int:
        """Have every mailbox read its lookback period again; return how many.

        E-mails read before are skipped as always.
        """
        data = self.data
        synced = data.engine.setdefault("synced", {})
        entry_ids = {*data.cursors, *synced}
        for entry_id in entry_ids:
            data.cursors.pop(entry_id, None)
            synced.pop(entry_id, None)
        return len(entry_ids)

    @callback
    def _reconcile(self, now: datetime) -> bool:
        """Merge parcels that turned out to be one, and infer deliveries.

        Waits while mailboxes are read, so that a first sync, which can arrive
        in any order, is looked at as a whole. Returns True when parcels
        changed, or may have: a failure is noted for the diagnostics, and the
        next reconcile tries again.
        """
        if not self._started or self._reconciling or self._syncing or self._more:
            return False
        self._reconciling = True
        released = False
        try:
            data = self.data
            result = reconcile(data, now)
            self._go_on_as_told(result)
            # A return is stronger evidence than another package of the
            # shipment, which is stronger than another parcel of the shop, and
            # all are stronger than three weeks without news.
            inferred = infer_return_deliveries(data, now)
            inferred |= infer_shipment_deliveries(data, now)
            inferred |= infer_deliveries(data, now)
            inferred |= infer_quiet_deliveries(data, now)
            released, touched = self._release_order_news(now)
            if touched:
                # Its note may join, or leave, a parcel: look again.
                result = reconcile(data, now)
                self._go_on_as_told(result)
                inferred |= touched
        except Exception as err:
            # What it changed before it failed still counts.
            self._reconcile_failure(err, now)
            return True
        finally:
            self._reconciling = False
        self._suggestions = {item.id: item for item in result.suggestions}
        if released:
            return True
        if result.removed or result.changed or inferred:
            _LOGGER.debug(
                "Reconciling merged %d parcels and inferred %d deliveries",
                len(result.removed),
                len(inferred),
            )
            return True
        return False

    def _go_on_as_told(self, result: Reconciled) -> None:
        """Let a package the shop's rule joined with an order go on as the
        order, when automations weren't told of the package: it isn't a new
        parcel, and the join isn't news. Its status, if another, is (#54).

        Neither is taking such a guess back: what left a parcel automations
        were told of isn't a new parcel, and gets its own status quietly.

        A package a shop's news closed that later news opened again wasn't
        delivered: the status it goes back to is news, however old, and so
        is its delivery when it comes (#56).
        """
        for parcel_id, left_id in result.taken_apart.items():
            if (
                (parcel := self.data.parcels.get(parcel_id)) is not None
                and parcel_id not in self._statuses
                and left_id in self._statuses
            ):
                self._statuses[parcel_id] = parcel.state.news_status
        for parcel_id, origins in result.reopened.items():
            self._taken_back.add(parcel_id)
            self._forget_told(origins)
        for order_id, package_id in result.joined.items():
            if (
                package_id in self.data.parcels
                and package_id not in self._statuses
                and (told := self._statuses.get(order_id)) is not None
            ):
                self._statuses[package_id] = told

    def _release_order_news(self, now: datetime) -> tuple[bool, set[str]]:
        """Let a shop's news that its order came, or went back, leave review
        once it no longer waits (#39 round 1).

        Once one of the order's packages closed (its carrier's news, a mark
        by hand, a merge), the e-mail becomes the note it would be if read
        then, quietly, as reading it would. When the order has no package on
        its way any more, it goes. Only news waiting for that reason, from
        the parsers or the local AI. Returns whether any left, and the
        parcels they touched.
        """
        data = self.data
        released = False
        touched: set[str] = set()
        for key, item in list(data.review.items()):
            if item.reason != REASON_ORDER_NEWS or item.fill or item.suggestion is None:
                continue
            record = data.messages.get(item.message)
            time = min(item.received or now, now)
            label = organizational_domain(item.sender_domain)
            result = suggestion_result(item.suggestion, item.source)
            states = {
                waiting_order_news(data, contribution)
                for contribution in result_contributions(
                    result,
                    message_hash=item.message,
                    time=time,
                    source=item.source,
                    label=label,
                    owner=item.owner,
                )
            }
            if not states or ORDER_NEWS_WAITS in states:
                continue
            released = True
            del data.review[key]
            self.ai.drop(item.message)
            if record is None:
                continue
            if ORDER_NEWS_READ in states:
                touched |= self.apply_result(
                    result,
                    record,
                    source=item.source,
                    time=time,
                    label=label,
                    now=now,
                    order_link=item.order_link,
                )
            else:
                record.state = (
                    MessageState.APPLIED
                    if message_outputs(data, item.message)
                    else MessageState.DISMISSED
                )
                record.shells = ()
        return released, touched

    def _reconcile_failure(self, err: Exception, now: datetime) -> str:
        """Note that reconciling failed; return where, without the message.

        Only where it failed is logged, as an error the first time and again
        when that changes: its message could name a parcel.
        """
        location = error_location(err)
        failed = self._reconcile_failed
        if failed is None or failed["error"] != location:
            _LOGGER.error(
                "Parcels couldn't reconcile its parcels (%s); the next "
                "reconcile tries again",
                location,
            )
        else:
            _LOGGER.debug("Reconciling failed again (%s)", location)
        self._reconcile_failed = {
            "error": location,
            "at": dt_to_str(now),
            "count": (failed or {}).get("count", 0) + 1,
        }
        return location

    @callback
    def _run_retention(self, now: datetime) -> None:
        # Infer deliveries first, so overdue parcels close rather than archive.
        if self._reconcile(now):
            self.async_changed(reconcile=False)
        options = self.options
        result = apply_retention(
            self.data,
            now,
            archive_days=int(options.get(CONF_ARCHIVE_DAYS) or DEFAULT_ARCHIVE_DAYS),
            purge_days=int(options.get(CONF_PURGE_DAYS) or DEFAULT_PURGE_DAYS),
            # What a forgotten parcel counted for stays in the statistics.
            forget=lambda parcel: record_forgotten(
                self.data, parcel, self.workdays, local_date(now)
            ),
        )
        pruned = self._prune_unparsed(now)
        # Translations no page used for as long as parcels are kept go.
        if self.translator.prune(
            now, int(options.get(CONF_PURGE_DAYS) or DEFAULT_PURGE_DAYS)
        ):
            self.async_schedule_save()
        if result.changed or pruned:
            _LOGGER.debug(
                "Retention archived %d and purged %d parcels, archived %d and "
                "purged %d returns",
                len(result.archived),
                len(result.purged),
                len(result.returns_archived),
                len(result.returns_purged),
            )
            self.async_changed()

    # -- Change tracking --------------------------------------------------

    @callback
    def async_changed(self, *, reconcile: bool = True) -> None:
        """Fire events, save, and tell entities, subscribers and the notifier.

        Parcels are reconciled first, unless the caller just did. While
        mailboxes are read, events wait with reconciling: a package read
        before the parcel it joins isn't news of its own.
        """
        with one_day():
            if self._started:
                now = dt_util.utcnow()
                if reconcile:
                    self._reconcile(now)
                if self._syncing or self._more:
                    self._events_waiting = True
                else:
                    self._fire_events(now)
            clear_order_links(self.data)
            self.async_schedule_save()
            async_dispatcher_send(self.hass, SIGNAL_DATA_UPDATED)
            if self.notifier is not None:
                self.notifier.async_parcels_changed()
            if self.reminders is not None:
                self.reminders.async_parcels_changed()
            if self.alerts is not None:
                self.alerts.async_parcels_changed()
            if self.notices is not None:
                self.notices.async_parcels_changed()
            if self.doorstep is not None:
                self.doorstep.async_parcels_changed()
            if self.deadlines is not None:
                self.deadlines.async_parcels_changed()
            if self.translator.enabled:
                # New trackers' texts to translate, if any.
                self.ai.wake()

    def _events_due(self) -> bool:
        """Return whether events wait for mailboxes no longer being read."""
        return (
            self._started and self._events_waiting and not (self._syncing or self._more)
        )

    @callback
    def _fire_events(self, now: datetime) -> None:
        """Fire the events of the parcels whose status changed, and tell the
        triggers.

        Each event says which packages the parcel rides along with today, as
        everyone may see (see :mod:`.riding`): the "out for delivery" and
        "delivered" triggers of an order riding along don't fire, as its
        package's own do (#46).
        """
        statuses: dict[str, ParcelStatus] = {}
        told: list[Parcel] = []
        news: list[News] = []
        # The parcels whose status didn't change: see _pickup_news().
        steady: set[str] = set()
        rides: Rides | None = None
        for parcel in self.data.parcels.values():
            state = parcel.state
            previous = self._statuses.get(parcel.id)
            # An inferred delivery isn't news: nothing reported it. Neither
            # is taking it back, and a delivery reported later is. News read
            # with it waits for one of them, told from the last status told.
            if state.inferred:
                if previous is not None:
                    statuses[parcel.id] = previous
                continue
            statuses[parcel.id] = state.status
            if previous == state.status or parcel.archived is not None:
                if previous == state.status and parcel.archived is None:
                    steady.add(parcel.id)
                continue
            # A delivery taken back was news: so is what it goes back to.
            taken_back = (
                parcel.id in self._taken_back and previous is ParcelStatus.DELIVERED
            )
            happened = state.status_time
            if happened is not None and state.status_timeless:
                # Only its day is known: it can have happened until that day ended.
                happened = dt_util.start_of_local_day(
                    dt_util.as_local(happened).date() + timedelta(days=1)
                )
            old = not taken_back and (
                happened is None or now - happened > EVENT_MAX_AGE
            )
            if state.status_undated and old:
                # When it happened isn't known: a dated report may tell later,
                # and then it's news.
                if previous is None:
                    del statuses[parcel.id]
                else:
                    statuses[parcel.id] = previous
                continue
            if state.status_time is not None and old:
                continue
            if rides is None:
                rides = day_rides(
                    self.data, shared(self.visible_parcels()), local_date(now)
                )
            riding = rides.with_(parcel.id)
            payload = {**event_payload(parcel), "rides_with": list(riding)}
            if previous is None:
                self.hass.bus.async_fire(EVENT_PARCEL_ADDED, payload)
            else:
                self.hass.bus.async_fire(
                    EVENT_STATUS_CHANGED,
                    {**payload, "previous_status": previous.value},
                )
            delivered = False
            if state.status is ParcelStatus.DELIVERED:
                if not self._told_before(parcel):
                    self.hass.bus.async_fire(EVENT_DELIVERED, payload)
                    delivered = True
                told.append(parcel)
            news.extend(
                item
                for item in status_news(
                    parcel, delivered=delivered, workdays=self.workdays
                )
                if not riding
                or item.key not in (TRIGGER_OUT_FOR_DELIVERY, TRIGGER_DELIVERED)
            )
        news.extend(self._customs_news(now))
        news = self._pickup_news(news, now, steady)
        self._statuses = statuses
        self._events_waiting = False
        self._taken_back.clear()
        self._note_told(told, now)
        async_tell(self.hass, news)
        self._fire_eta_events(now)

    def _pickup_moment(self, state: ParcelState) -> datetime | None:
        """Return when a missed delivery waiting at a point can be collected.

        The day its notice gave, at the hub's start time; None without one.
        """
        if state.status is not ParcelStatus.ATTEMPTED or state.available_from is None:
            return None
        try:
            start = time.fromisoformat(
                str(self.options.get(CONF_START_TIME) or DEFAULT_START_TIME)
            )
        except ValueError:
            start = time.fromisoformat(DEFAULT_START_TIME)
        return dt_util.as_utc(
            datetime.combine(
                state.available_from, start, tzinfo=dt_util.get_default_time_zone()
            )
        )

    def _pickup_due(self, state: ParcelState, now: datetime) -> datetime | None:
        """Return when a missed delivery waiting at a point is told, if later."""
        moment = self._pickup_moment(state)
        return moment if moment is not None and moment > now else None

    def _load_pickups(self, now: datetime) -> dict[str, _Pickup]:
        """Return what automations heard of the parcels waiting as the engine starts.

        A parcel told before keeps its point. Of the others, news from before
        the start isn't news, but a day to collect from (see _pickup_moment)
        is told at its time, or at once when it came while Home Assistant was
        down, less than EVENT_MAX_AGE ago; an older one isn't, and a later
        ready notice for its point is told.
        """
        stored = self.data.engine.get(PICKUPS_KEY)
        before = stored if isinstance(stored, dict) else {}
        found: dict[str, _Pickup] = {}
        for pid, parcel in self.data.parcels.items():
            state = parcel.state
            if parcel.archived is not None or not waiting(state):
                continue
            point = point_key(state.pickup_point)
            told = before.get(pid)
            if isinstance(told, str) and (not told or not point or told == point):
                found[pid] = _Pickup(point or told, told=True)
            elif (moment := self._pickup_moment(state)) is None:
                found[pid] = _Pickup(point, told=True)
            elif now - moment > EVENT_MAX_AGE:
                found[pid] = _Pickup(point)
            else:
                found[pid] = _Pickup(point, moment)
        return found

    def _pickup_news(
        self, news: list[News], now: datetime, steady: Iterable[str] = ()
    ) -> list[News]:
        """Tell a parcel ready for pickup once per point, once it can be collected.

        A missed delivery the carrier took to a point is ready for pickup
        there, and its ready notice for that point isn't news again; another
        point is. When the missed delivery's notice said the parcel can be
        collected only from a later day, it's told that day at the start
        time, or with the ready notice if that comes first. A point not
        named is any point. A ``steady`` parcel, whose status didn't change,
        that starts to wait is news too while what it waits by is fresh, as
        a second missed delivery the carrier took to a point after one with
        a next attempt; a steady parcel's point that changes isn't, as
        carriers and trackers name a point in different words. What wasn't
        told, as news too old, never keeps a later ready notice from being
        told; what was is kept in the store (see PICKUPS_KEY).
        """
        parcels = self.data.parcels
        pickups = {
            pid: pickup
            for pid, pickup in self._pickups.items()
            if (parcel := parcels.get(pid)) is not None
            and parcel.archived is None
            and (waiting(parcel.state) or parcel.state.inferred)
        }
        kept: list[News] = []
        for item in news:
            if item.key != TRIGGER_READY_FOR_PICKUP:
                kept.append(item)
                continue
            pid = item.parcel.id
            state = item.parcel.state
            point = point_key(state.pickup_point)
            known = pickups.get(pid)
            if known is not None and (
                not known.point or not point or known.point == point
            ):
                point = point or known.point
                if known.told:
                    continue
                if (
                    known.due is not None
                    and state.status is not ParcelStatus.READY_FOR_PICKUP
                ):
                    # It waits for its day: the ready notice tells it before.
                    continue
            if (due := self._pickup_due(state, now)) is not None:
                pickups[pid] = _Pickup(point, due)
                continue
            pickups[pid] = _Pickup(point, told=True)
            kept.append(item)
        for pid in steady:
            parcel = parcels.get(pid)
            if (
                parcel is None
                or pid in pickups
                or parcel.archived is not None
                or parcel.state.inferred
                or not waiting(parcel.state)
            ):
                continue
            state = parcel.state
            point = point_key(state.pickup_point)
            since = _latest_news(parcel, state.status)
            if since is None or now - since > EVENT_MAX_AGE:
                pickups[pid] = _Pickup(point)
            elif (due := self._pickup_due(state, now)) is not None:
                pickups[pid] = _Pickup(point, due)
            else:
                pickups[pid] = _Pickup(point, told=True)
                kept.append(ready_news(parcel, self.workdays))
        # Automations listen once Home Assistant runs: a day to collect from
        # that came while it was down waits for that.
        running = self.hass.state is CoreState.running
        for pid, pickup in pickups.items():
            if pickup.due is None or pickup.due > now or not running:
                continue
            parcel = parcels[pid]
            fresh = waiting(parcel.state) and now - pickup.due <= EVENT_MAX_AGE
            point = point_key(parcel.state.pickup_point) or pickup.point
            pickups[pid] = _Pickup(point, told=fresh)
            if fresh:
                kept.append(ready_news(parcel, self.workdays))
        self._pickups = pickups
        told = {pid: pickup.point for pid, pickup in pickups.items() if pickup.told}
        if self.data.engine.get(PICKUPS_KEY) != told:
            self.data.engine[PICKUPS_KEY] = told
            self.store.async_schedule_save()
        self._plan_pickup_timer()
        return kept

    def _plan_pickup_timer(self) -> None:
        """Wake up for the next day a parcel waiting for it can be collected.

        One that came already, while Home Assistant was down, is told as it
        runs (see _async_pickups_started).
        """
        now = dt_util.utcnow()
        due = min(
            (
                pickup.due
                for pickup in self._pickups.values()
                if pickup.due and pickup.due > now
            ),
            default=None,
        )
        if due == self._pickup_at and (due is None or self._pickup_timer):
            return
        self._cancel_pickup_timer()
        if due is not None and self._started:
            self._pickup_at = due
            self._pickup_timer = async_track_point_in_utc_time(
                self.hass, self._async_pickup_due, due
            )

    def _cancel_pickup_timer(self) -> None:
        if self._pickup_timer is not None:
            self._pickup_timer()
            self._pickup_timer = None
        self._pickup_at = None

    @callback
    def _async_pickups_started(self, _hass: HomeAssistant) -> None:
        """Tell what came while Home Assistant was down, once it runs."""
        if any(
            pickup.due is not None and pickup.due <= dt_util.utcnow()
            for pickup in self._pickups.values()
        ):
            self._async_pickup_due(dt_util.utcnow())

    @callback
    def _async_pickup_due(self, _now: datetime) -> None:
        """Tell the parcels whose day to be collected came, after any mail check."""
        self._pickup_timer = None
        self._pickup_at = None
        if not self._started:
            return
        if self.reading_mail:
            self._events_waiting = True
            return
        with one_day():
            async_tell(self.hass, self._pickup_news([], dt_util.utcnow()))

    def _customs_news(self, now: datetime) -> list[News]:
        """Return the customs holds that started asking for payment.

        Once per request, as its notice is news, and again when a notice
        changes what it asks (see ``asked_at``): not on a start, nor for an
        archived parcel or a notice older than EVENT_MAX_AGE.
        """
        news: list[News] = []
        asked: dict[str, datetime | None] = {}
        for parcel in self.data.parcels.values():
            when = asked[parcel.id] = asked_at(parcel.state)
            if (
                when is not None
                and when != self._asked.get(parcel.id)
                and parcel.archived is None
                and now - when <= EVENT_MAX_AGE
            ):
                news.append(customs_news(parcel))
        self._asked = asked
        return news

    @callback
    def _fire_eta_events(self, now: datetime) -> None:
        """Tell automations of the parcels whose expected date or window changed.

        Only news counts: a parcel on its way, not archived, whose newest
        news is at most EVENT_MAX_AGE old; other changes are taken quietly,
        as a new parcel's first date is (``parcels_parcel_added`` tells it).
        So are the days of a parcel out for delivery, which its own news
        tells, or waiting at a pickup point, which has no delivery day (see
        pickups.waiting); a window that changed on the day the parcel was out
        for delivery; a day the user set; and the first date of a parcel an
        Undo of a merge by hand gave back without one, as its e-mails had
        given the box's (#49). A parcel's changes are told at most once per
        ETA_EVENT_THROTTLE: the first at once, then the newest when that time
        is up, from the date last told.
        """
        etas: dict[str, _EtaKey] = {}
        wake: datetime | None = None
        for parcel in self.data.parcels.values():
            state = parcel.state
            key = _eta_key(state.eta)
            etas[parcel.id] = key
            if parcel.id not in self._etas or (told := self._etas[parcel.id]) == key:
                continue
            if parcel.id in self._undone_dateless:
                self._undone_dateless.discard(parcel.id)
                if told is None:
                    continue
            if (
                parcel.archived is not None
                or state.terminal
                or waiting(state)
                or state.status is ParcelStatus.OUT_FOR_DELIVERY
                or state.eta_source is Source.MANUAL
                or _window_on_its_day(state, told, key)
                or state.last_event is None
                or now - state.last_event > EVENT_MAX_AGE
            ):
                continue
            last = self._eta_told.get(parcel.id)
            if last is not None and now - last < ETA_EVENT_THROTTLE:
                etas[parcel.id] = told
                due = last + ETA_EVENT_THROTTLE
                wake = due if wake is None else min(wake, due)
                continue
            payload = _eta_payload(parcel, told)
            self.hass.bus.async_fire(EVENT_ETA_CHANGED, payload)
            async_tell(self.hass, [eta_news(parcel, payload)])
            self._eta_told[parcel.id] = now
        self._etas = etas
        self._undone_dateless &= etas.keys()
        self._eta_told = {
            parcel_id: when
            for parcel_id, when in self._eta_told.items()
            if parcel_id in etas and now - when < ETA_EVENT_THROTTLE
        }
        self._cancel_eta_timer()
        if wake is not None and self._started:
            self._eta_timer = async_track_point_in_utc_time(
                self.hass, self._async_eta_due, wake
            )

    @callback
    def _cancel_eta_timer(self) -> None:
        if self._eta_timer is not None:
            self._eta_timer()
            self._eta_timer = None

    @callback
    def _async_eta_due(self, _now: datetime) -> None:
        """Tell the changes that waited, unless mailboxes are being read."""
        self._eta_timer = None
        if not self._started:
            return
        if self._syncing or self._more:
            self._events_waiting = True
            return
        with one_day():
            self._fire_eta_events(dt_util.utcnow())

    def _told_before(self, parcel: Parcel) -> bool:
        """Return whether automations were told of a parcel's delivery.

        As when Parcels placed its report again, from another parcel or with
        another parcel's: then the parcels' new statuses are news, but the
        delivery isn't. A report told with a parcel that stays delivered
        without it tells another delivery, though: as the order's delivery,
        told with its first package's own, moves to the order's other package.
        Not when the user moved it: see :meth:`_keep_told`.
        """
        parcels = self.data.parcels
        for key, _when in _delivery_keys(parcel):
            if (told := self._told.get(key)) is None:
                continue
            holder = parcels.get(told[1])
            if (
                holder is None
                or holder is parcel
                or holder.state.status is not ParcelStatus.DELIVERED
                or holder.state.inferred
            ):
                return True
        return False

    def _note_told(self, parcels: Iterable[Parcel], now: datetime) -> None:
        """Remember the reports of the deliveries automations were told of.

        Those of the parcels just told delivered, with the parcel: not a report
        that joins a parcel told delivered before, which is news should it
        deliver another parcel. Older deliveries can't be news again, and are
        forgotten.
        """
        since = now - TOLD_FOR
        told = {key: value for key, value in self._told.items() if value[0] >= since}
        for parcel in parcels:
            state = parcel.state
            if (
                state.status is not ParcelStatus.DELIVERED
                or state.inferred
                or state.status_time is None
                or state.status_time < since
            ):
                continue
            for key, when in _delivery_keys(parcel):
                before = told.get(key)
                told[key] = (max(when, before[0]) if before else when, parcel.id)
        self._save_told(told)

    def _told_holders(self) -> dict[str, tuple[str, bool]]:
        """Return the parcel of each delivery's report, and whether it's told.

        It is if automations were told of it, or of the delivery of the parcel
        it joined.
        """
        holders: dict[str, tuple[str, bool]] = {}
        for parcel in self.data.parcels.values():
            delivered = self._statuses.get(parcel.id) is ParcelStatus.DELIVERED
            for key, _when in _delivery_keys(parcel):
                holders[key] = (parcel.id, delivered or key in self._told)
        return holders

    def _keep_told(
        self, holders: Mapping[str, tuple[str, bool]], now: datetime
    ) -> None:
        """Keep told the deliveries whose reports the user's action moved.

        A merge, a split or an undone guess places news again: that isn't
        news of a delivery, even when the parcel a report was told with stays
        delivered without it. Parcels placing a report again on its own can
        be, as when the order's other package turns up.
        """
        since = now - TOLD_FOR
        told = dict(self._told)
        for parcel in self.data.parcels.values():
            for key, when in _delivery_keys(parcel):
                held = holders.get(key)
                if held is None or held[0] == parcel.id or not held[1] or when < since:
                    continue
                before = told.get(key)
                told[key] = (max(when, before[0]) if before else when, parcel.id)
        self._save_told(told)

    def _save_told(self, told: dict[str, tuple[datetime, str]]) -> None:
        engine = self.data.engine
        if told != self._told or TOLD_KEY not in engine:
            engine[TOLD_KEY] = {
                key: [dt_to_str(when), parcel_id]
                for key, (when, parcel_id) in told.items()
            }
        self._told = told

    def _forget_told(self, origin_ids: Iterable[str]) -> None:
        """Forget the deliveries a shop's news of its order told, once taken
        back: when the package comes, its delivery is news (#56)."""
        gone = {f"origin:{origin_id}" for origin_id in origin_ids}
        if gone & self._told.keys():
            self._save_told(
                {key: value for key, value in self._told.items() if key not in gone}
            )

    @callback
    def _load_told(self, now: datetime) -> None:
        """Load the deliveries automations were told of before the start.

        The store of a release before 0.1.30 doesn't hold them: then every
        recent delivery counts as told with its parcel, as those releases
        counted them.
        """
        data = self.data
        stored = data.engine.get(TOLD_KEY)
        self._told = {}
        if isinstance(stored, dict):
            for key, value in stored.items():
                if (
                    isinstance(key, str)
                    and isinstance(value, list)
                    and len(value) == 2
                    and isinstance(value[1], str)
                    and (when := dt_from_str(value[0])) is not None
                ):
                    self._told[key] = (when, value[1])
            self._note_told((), now)
            return
        self._note_told(
            (
                parcel
                for parcel in data.parcels.values()
                if self._statuses.get(parcel.id) is ParcelStatus.DELIVERED
            ),
            now,
        )
        self.store.async_schedule_save()

    # -- Mailboxes --------------------------------------------------------

    @callback
    def async_add_mailbox(self, mailbox: MailboxRuntime) -> CALLBACK_TYPE:
        """Register a loaded mailbox; returns a callback that removes it."""
        self.mailboxes[mailbox.entry_id] = mailbox
        self._apply_owner(mailbox)
        self.ai.wake()

        @callback
        def remove() -> None:
            if self.mailboxes.get(mailbox.entry_id) is mailbox:
                del self.mailboxes[mailbox.entry_id]
                self._syncing.discard(mailbox.entry_id)
                self._more.discard(mailbox.entry_id)
                if self._events_due():
                    self.hass.loop.call_soon(self._tell_waiting)

        return remove

    @callback
    def _tell_waiting(self) -> None:
        """Reconcile and tell what waited for a mailbox that was removed."""
        if self._events_due():
            self.async_changed()

    @callback
    def _apply_owner(self, mailbox: MailboxRuntime) -> None:
        """Make a mailbox's owner the owner of the e-mails it read before.

        The owner can be chosen, or changed, after the mailbox was read. The
        former owner is taken off its e-mails, unless another mailbox that has
        them is theirs too. Reviews of the mailbox and of those e-mails get
        their owner again, as when they were made. A mailbox of an earlier
        release, which didn't keep the owner it applied, only gets its owner
        added.
        """
        data = self.data
        entry_id = mailbox.entry_id
        new = mailbox.owner
        applied: dict[str, str] = data.engine.setdefault("owners", {})
        known = entry_id in applied
        old = applied.get(entry_id) or None
        if known and old == new:
            return
        applied[entry_id] = new or ""
        if new is None and not known:
            self.async_schedule_save()
            return
        now = dt_util.utcnow()
        entries = self.hass.config_entries

        def configured(ref: str | None) -> str | None:
            other = entries.async_get_entry(ref) if ref else None
            return (other.options.get(CONF_OWNER) or None) if other else None

        dropped: set[str] = set()
        added: set[str] = set()
        for key, record in data.messages.items():
            if entry_id not in record.refs:
                continue
            owners = list(record.owners)
            at = len(owners)
            if (
                old is not None
                and old in owners
                and not any(configured(ref) == old for ref in record.refs)
            ):
                at = owners.index(old)
                owners.remove(old)
                dropped.add(key)
            if new is not None and new not in owners:
                owners.insert(at, new)
                added.add(key)
            record.owners = tuple(owners)
        if old is not None and dropped:
            remove_owner_from(data, dropped, old, now)
        if new is not None and added:
            add_owner_to(data, added, new, now)
        changed = dropped | added

        def owner_of(
            message: str | None, ref: str | None, current: str | None
        ) -> str | None:
            # As when the review was made: its e-mail's first owner, else the
            # owner of its mailbox. A removed mailbox has none.
            if ref != entry_id and message not in changed:
                return current
            record = data.messages.get(message) if message else None
            if record is not None and record.owners:
                return record.owners[0]
            return configured(ref)

        touched = False
        for item in data.review.values():
            owner = owner_of(item.message, item.mailbox, item.owner)
            if owner != item.owner:
                item.owner = owner
                touched = True
        queued = False
        for entry in self.ai.queue:
            review = entry["review"]
            owner = owner_of(
                entry.get("hash"), review.get("mailbox"), review.get("owner")
            )
            if owner != review.get("owner"):
                review["owner"] = owner
                queued = True
        if queued:
            async_dispatcher_send(self.hass, SIGNAL_AI_UPDATED)
        if changed or touched:
            self.async_changed()
        else:
            self.async_schedule_save()

    @callback
    def async_forget_mailbox(self, entry_id: str) -> None:
        """Drop the sync state and e-mail references of a removed mailbox."""
        data = self.data
        data.cursors.pop(entry_id, None)
        data.engine.get("synced", {}).pop(entry_id, None)
        data.engine.get("owners", {}).pop(entry_id, None)
        for key, record in list(data.messages.items()):
            record.refs.pop(entry_id, None)
            if record.state is MessageState.FAILED and not record.refs:
                # Never read, and no mailbox left to read it from.
                del data.messages[key]
        self.async_schedule_save()

    @callback
    def _drop_unknown_mailboxes(self) -> None:
        known = {e.entry_id for e in self.hass.config_entries.async_entries(DOMAIN)}
        data = self.data
        stale = {
            *(key for key in data.cursors if key not in known),
            *(key for key in data.engine.get("synced", {}) if key not in known),
            *(key for key in data.engine.get("owners", {}) if key not in known),
        }
        for record in data.messages.values():
            stale.update(key for key in record.refs if key not in known)
        for entry_id in stale:
            self.async_forget_mailbox(entry_id)

    def is_synced(self, entry_id: str) -> bool:
        """Return True once a mailbox finished its first full sync."""
        return bool(self.data.engine.get("synced", {}).get(entry_id))

    @callback
    def mark_synced(self, entry_id: str) -> None:
        """Remember that a mailbox finished its first full sync."""
        synced = self.data.engine.setdefault("synced", {})
        if not synced.get(entry_id):
            synced[entry_id] = dt_to_str(dt_util.utcnow())
            self.async_schedule_save()

    async def async_refresh(self) -> None:
        """Check every mailbox, 17TRACK and the Parcel app now.

        The mailboxes try the e-mails that failed at once, without counting
        the tries. The Parcel app is read only when its last read is ten
        minutes old.
        """
        for mailbox in list(self.mailboxes.values()):
            if (coordinator := mailbox.coordinator) is not None:
                coordinator.retry_now = True
                await coordinator.async_request_refresh()
        if self.tracker is not None:
            await self.tracker.async_refresh()
        if self.parcelapp is not None:
            await self.parcelapp.async_refresh()

    # -- E-mail intake ----------------------------------------------------

    async def async_process_mail(
        self,
        mailbox: MailboxRuntime,
        metas: Sequence[MessageMeta],
        *,
        first_sync: bool,
        check: MailCheck | None = None,
        unread: Mapping[str, Exception] | None = None,
    ) -> None:
        """Process new e-mails of a mailbox.

        Raises the mailbox's own errors (auth, rate limit, cursor, no
        mailbox). An e-mail that fails to download or parse is stored as
        failed and tried again later; ``check`` collects the downloads for
        async_finish_check. ``unread`` holds the e-mails listed whose headers
        failed to download, by provider ID: each is stored as failed, with
        no sender yet, and its headers are read again later.
        """
        check = MailCheck() if check is None else check
        changed = False
        # Oldest first: an e-mail never undoes what a newer one said, and
        # mail APIs list changes in any order.
        ordered = sorted(
            metas, key=lambda meta: (_aware(meta.received), meta.provider_id)
        )
        try:
            for meta in ordered:
                key = unread_key(mailbox.entry_id, meta.provider_id)
                if key in self.data.messages:
                    async with self._hold(key):
                        if (record := self.data.messages.get(key)) is not None:
                            if not self._retrying(record):
                                # Given up on, or dismissed: it stays unread.
                                continue
                            # Its headers downloaded at last.
                            self._drop_ref(record, mailbox.entry_id)
                            changed = True
                key = message_hash(
                    meta.message_id, meta.sender, meta.subject, meta.sent
                )
                # The same e-mail can arrive from two mailboxes at once.
                async with self._hold(key):
                    if await self._async_intake(
                        mailbox, meta, key, check, first_sync=first_sync
                    ):
                        changed = True
            if unread and await self._async_note_unread(mailbox, unread, check):
                changed = True
        finally:
            if changed:
                self.async_changed()

    async def _async_note_unread(
        self,
        mailbox: MailboxRuntime,
        unread: Mapping[str, Exception],
        check: MailCheck,
    ) -> bool:
        """Store the e-mails whose headers failed to download; True on changes.

        A new one counts as this check's failed try. One listed again before
        its next try counts only as an early try, as a refresh makes, and
        not at all in a check of its own. An e-mail the mailbox read before
        is left alone.
        """
        data = self.data
        entry_id = mailbox.entry_id
        known = {
            provider_id
            for record in data.messages.values()
            if not is_unread_key(record.hash)
            and (provider_id := record.refs.get(entry_id)) is not None
        }
        changed = False
        for provider_id, err in unread.items():
            if provider_id in known:
                continue
            key = unread_key(entry_id, provider_id)
            async with self._hold(key):
                now = dt_util.utcnow()
                if (record := data.messages.get(key)) is None:
                    check.tried.add(key)
                    check.failed[key] = err
                    data.messages[key] = MessageRecord(
                        hash=key,
                        seen=now,
                        state=MessageState.FAILED,
                        refs={entry_id: provider_id},
                        owners=_owners(mailbox.owner),
                        retry_at=now + RETRY_DELAYS[0],
                    )
                    changed = True
                    continue
                if not self._retrying(record) or key in check.tried:
                    continue
                check.tried.add(key)
                if record.retry_at <= now + RETRY_SLACK:  # type: ignore[operator]
                    check.failed[key] = err
                    # Not again before the check counts it.
                    record.retry_at = now + RETRY_DELAYS[0]
                elif check.retry_all:
                    check.failed[key] = err
                    check.early.add(key)
        return changed

    @asynccontextmanager
    async def _hold(self, key: str) -> AsyncIterator[None]:
        """Read an e-mail only once at a time."""
        while (pending := self._inflight.get(key)) is not None:
            await pending.wait()
        done = self._inflight[key] = asyncio.Event()
        try:
            yield
        finally:
            del self._inflight[key]
            done.set()

    async def _async_intake(
        self,
        mailbox: MailboxRuntime,
        meta: MessageMeta,
        key: str,
        check: MailCheck,
        *,
        first_sync: bool,
    ) -> bool:
        data = self.data
        now = dt_util.utcnow()
        if (record := data.messages.get(key)) is not None:
            return self._add_ref(record, mailbox, meta.provider_id, now)
        forgotten = forgotten_before(data)
        if forgotten is not None and _aware(meta.received) <= forgotten:
            # Read and forgotten: reading it again would bring back what
            # retention removed.
            self._old_skipped += 1
            return False
        domain = _domain(meta.sender)
        trusted = data.trusted_domains()
        if self.is_ignored(domain) or not is_candidate(
            meta.sender, meta.subject, meta.preview, trusted=trusted
        ):
            return False
        check.tried.add(key)
        try:
            message = await mailbox.client.async_fetch(meta.provider_id)
        except MailNotFound:
            return False
        except MAILBOX_ERRORS:
            raise
        except Exception as err:
            # Counted once the check knows whether the mail server failed.
            check.failed[key] = err
            data.messages[key] = MessageRecord(
                hash=key,
                seen=now,
                state=MessageState.FAILED,
                refs={mailbox.entry_id: meta.provider_id},
                received=_aware(meta.received),
                sender_domain=domain,
                owners=_owners(mailbox.owner),
                retry_at=now + RETRY_DELAYS[0],
            )
            return True
        check.ok += 1
        alias = message.hash
        if alias != key and (existing := data.messages.get(alias)) is not None:
            return self._add_ref(existing, mailbox, meta.provider_id, now)
        record = MessageRecord(
            hash=key,
            seen=now,
            state=MessageState.IGNORED,
            refs={mailbox.entry_id: meta.provider_id},
            received=_aware(message.received or meta.received),
            sender_domain=message.sender_domain,
            owners=_owners(mailbox.owner),
        )
        data.messages[key] = record
        try:
            verdict = self.verify(message)
            result = await self.async_parse(message, verdict)
        except Exception as err:
            record.state = MessageState.FAILED
            self._count_failure(record, err, now)
            return True
        self._decide(
            message,
            verdict,
            result,
            record,
            mailbox=mailbox.entry_id,
            owner=mailbox.owner,
            first_sync=first_sync,
            now=now,
        )
        return True

    # -- E-mails that failed ----------------------------------------------

    def _retrying(self, record: MessageRecord) -> bool:
        """Return True for a failed e-mail Parcels still tries."""
        return (
            record.state is MessageState.FAILED
            and record.retry_at is not None
            and not self.is_ignored(record.sender_domain)
        )

    def gave_up(self, record: MessageRecord) -> bool:
        """Return True for a failed e-mail Parcels no longer tries."""
        return (
            record.state is MessageState.FAILED
            and record.retry_at is None
            and not self.is_ignored(record.sender_domain)
        )

    def gave_up_emails(self) -> list[MessageRecord]:
        """Return the e-mails Parcels gave up on, newest first."""
        return sorted(
            (record for record in self.data.messages.values() if self.gave_up(record)),
            key=lambda record: (record.received or record.seen, record.hash),
            reverse=True,
        )

    def _count_failure(
        self, record: MessageRecord, err: Exception, now: datetime
    ) -> bool:
        """Count a failed try of an e-mail; True when Parcels gives up on it."""
        record.attempts += 1
        # Only where it failed: an error's message could quote the e-mail.
        location = error_location(err)
        if record.attempts >= FINAL_ATTEMPTS:
            record.retry_at = None
            if record.sender_domain:
                _LOGGER.warning(
                    "Couldn't read an e-mail from %s after %d tries (%s)",
                    record.sender_domain,
                    record.attempts,
                    location,
                )
            else:
                # Its headers never downloaded: the sender isn't known.
                _LOGGER.warning(
                    "Couldn't read an e-mail after %d tries (%s)",
                    record.attempts,
                    location,
                )
            return True
        record.retry_at = now + RETRY_DELAYS[record.attempts - 1]
        if record.sender_domain:
            _LOGGER.debug(
                "Couldn't read an e-mail from %s, try %d (%s)",
                record.sender_domain,
                record.attempts,
                location,
            )
        else:
            _LOGGER.debug(
                "Couldn't read an e-mail, try %d (%s)", record.attempts, location
            )
        return False

    async def async_finish_check(
        self, mailbox: MailboxRuntime, check: MailCheck
    ) -> Exception | None:
        """Try the mailbox's failed e-mails that are due, then count failures.

        When most downloads of the check failed, e-mails read before are
        downloaded again. When those fail too, the mail server has a
        problem: its error is returned, and no failure counts against an
        e-mail. Each is tried again with the next check.
        """
        changed = await self._async_retry_failed(mailbox, check)
        outage = None
        if len(check.failed) > check.ok:
            outage = await self._async_probe(mailbox, check)
        now = dt_util.utcnow()
        counted = False
        for key, err in check.failed.items():
            record = self.data.messages.get(key)
            if record is None or not self._retrying(record) or key in check.early:
                continue
            counted = True
            if outage is not None:
                record.retry_at = now + RETRY_DELAYS[0]
            elif self._count_failure(record, err, now):
                changed = True
        if changed:
            self.async_changed()
        elif counted:
            self.async_schedule_save()
        return outage

    async def _async_retry_failed(
        self, mailbox: MailboxRuntime, check: MailCheck
    ) -> bool:
        """Try the failed e-mails of a mailbox that are due; True on changes.

        Oldest first, at most RETRY_MAX. The tries stop after RETRY_STOP
        failures while no download of the check worked.
        """
        data = self.data
        entry_id = mailbox.entry_id
        now = dt_util.utcnow()
        due = now + RETRY_SLACK

        def wanted(record: MessageRecord) -> bool:
            return (
                self._retrying(record)
                and record.hash not in check.tried
                and entry_id in record.refs
                and (check.retry_all or record.retry_at <= due)  # type: ignore[operator]
            )

        candidates = sorted(
            (record for record in data.messages.values() if wanted(record)),
            key=lambda record: (record.received or record.seen, record.hash),
        )
        changed = False
        failures = 0
        for record in candidates[:RETRY_MAX]:
            if failures >= RETRY_STOP and not check.ok:
                break
            key = record.hash
            async with self._hold(key):
                if data.messages.get(key) is not record or not wanted(record):
                    continue
                check.tried.add(key)
                early = record.retry_at > due  # type: ignore[operator]
                if early:
                    check.early.add(key)
                if is_unread_key(key):
                    try:
                        await self._async_read_unread(record, mailbox, check)
                    except MAILBOX_ERRORS:
                        raise
                    except Exception as err:
                        check.failed[key] = err
                        failures += 1
                        if not early:
                            record.retry_at = now + RETRY_DELAYS[0]
                    else:
                        changed = True
                    continue
                try:
                    message = await mailbox.client.async_fetch(record.refs[entry_id])
                except MailNotFound:
                    self._drop_ref(record, entry_id)
                    changed = True
                    continue
                except MAILBOX_ERRORS:
                    raise
                except Exception as err:
                    check.failed[key] = err
                    failures += 1
                    if not early:
                        # Not again before the check counts it.
                        record.retry_at = now + RETRY_DELAYS[0]
                    continue
                check.ok += 1
                await self._async_read_failed(
                    record, message, mailbox, now, early=early
                )
                changed = True
        return changed

    def _drop_ref(self, record: MessageRecord, entry_id: str) -> None:
        """Forget a deleted copy of a failed e-mail, and the e-mail with the last."""
        record.refs.pop(entry_id, None)
        if not record.refs and self.data.messages.get(record.hash) is record:
            del self.data.messages[record.hash]

    async def _async_read_unread(
        self, record: MessageRecord, mailbox: MailboxRuntime, check: MailCheck
    ) -> str | None:
        """Read the headers of an e-mail that failed to, then the e-mail.

        Raises when the headers fail again, or the mailbox does. Otherwise
        the e-mail is read as a new one, and its key returned; the record
        of its headers is forgotten, as is a deleted e-mail's, for which
        None is returned. Only an e-mail about a parcel is downloaded.
        """
        entry_id = mailbox.entry_id
        try:
            meta = await mailbox.client.async_fetch_meta(record.refs[entry_id])
        except MailNotFound:
            meta = None
        if meta is None:
            self._drop_ref(record, entry_id)
            return None
        check.ok += 1
        key = message_hash(meta.message_id, meta.sender, meta.subject, meta.sent)
        async with self._hold(key):
            await self._async_intake(mailbox, meta, key, check, first_sync=True)
        self._drop_ref(record, entry_id)
        return key

    async def _async_read_failed(
        self,
        record: MessageRecord,
        message: MailMessage,
        mailbox: MailboxRuntime,
        now: datetime,
        *,
        early: bool,
    ) -> bool:
        """Read a failed e-mail that downloaded at last; True when it was.

        It's decided as on a first sync. Failing to parse it counts as a try,
        unless the try was early.
        """
        data = self.data
        key = record.hash
        alias = message.hash
        if alias != key and (existing := data.messages.get(alias)) is not None:
            # Read before under its other key.
            del data.messages[key]
            for entry_id, provider_id in record.refs.items():
                existing.refs.setdefault(entry_id, provider_id)
            for owner in record.owners:
                if owner not in existing.owners:
                    existing.owners = (*existing.owners, owner)
                    add_owner(data, alias, owner, now)
            return True
        record.received = _aware(message.received or record.received or now)
        record.sender_domain = message.sender_domain or record.sender_domain
        try:
            verdict = self.verify(message)
            result = await self.async_parse(message, verdict)
        except Exception as err:
            if not early and self._retrying(record):
                self._count_failure(record, err, now)
            return False
        if data.messages.get(key) is not record or record.state is not (
            MessageState.FAILED
        ):
            return False
        record.state = MessageState.IGNORED
        record.attempts = 0
        record.retry_at = None
        self._decide(
            message,
            verdict,
            result,
            record,
            mailbox=mailbox.entry_id,
            owner=record.owners[0] if record.owners else mailbox.owner,
            first_sync=True,
            now=now,
        )
        return True

    async def _async_probe(
        self, mailbox: MailboxRuntime, check: MailCheck
    ) -> Exception | None:
        """Download e-mails read before; return the error when they fail too.

        Newest first, until one downloads or PROBE_FAILURES fail. Without
        such e-mails, the failures count against the e-mails.
        """
        entry_id = mailbox.entry_id
        candidates = sorted(
            (
                record
                for record in self.data.messages.values()
                if record.state is not MessageState.FAILED
                and record.attempts == 0
                and entry_id in record.refs
                and record.hash not in check.tried
            ),
            key=lambda record: (record.received or record.seen, record.hash),
            reverse=True,
        )
        failure: Exception | None = None
        failures = 0
        for record in candidates[:PROBE_FETCHES]:
            if (provider_id := record.refs.get(entry_id)) is None:
                continue
            try:
                await mailbox.client.async_fetch(provider_id)
            except MailNotFound:
                continue
            except MAILBOX_ERRORS:
                raise
            except Exception as err:
                failure = err
                failures += 1
                if failures >= PROBE_FAILURES:
                    break
            else:
                return None
        return failure

    async def async_retry_gave_up(self) -> dict[str, int]:
        """Try once more the e-mails Parcels gave up on, oldest first.

        From any mailbox that has them; one that fails stays given up.
        """
        data = self.data
        counts = dict.fromkeys(("read", "failed", "gone"), 0)
        changed = False
        for record in reversed(self.gave_up_emails()):
            key = record.hash
            async with self._hold(key):
                if data.messages.get(key) is not record or not self.gave_up(record):
                    continue
                if is_unread_key(key):
                    outcome = await self._async_retry_unread(record)
                    counts[outcome] += 1
                    changed = changed or data.messages.get(key) is not record
                    continue
                fetched = await self.async_refetch(record)
                if data.messages.get(key) is not record or not self.gave_up(record):
                    continue
                if fetched.message is None or fetched.mailbox is None:
                    if fetched.gone:
                        del data.messages[key]
                        counts["gone"] += 1
                        changed = True
                    else:
                        counts["failed"] += 1
                    continue
                if await self._async_read_failed(
                    record,
                    fetched.message,
                    fetched.mailbox,
                    dt_util.utcnow(),
                    early=True,
                ):
                    counts["read"] += 1
                    changed = True
                else:
                    counts["failed"] += 1
        if changed:
            self.async_changed()
        return counts

    async def _async_retry_unread(self, record: MessageRecord) -> str:
        """Try again an e-mail given up on whose headers never downloaded.

        Returns "read", "gone", or "failed" when it stays given up: also
        when its headers download but the e-mail doesn't, or can't be read.
        Its sender is then known.
        """
        data = self.data
        mailbox = next(
            (
                mailbox
                for entry_id in record.refs
                if (mailbox := self.mailboxes.get(entry_id)) is not None
            ),
            None,
        )
        if mailbox is None:
            return "failed"
        check = MailCheck()
        try:
            key = await self._async_read_unread(record, mailbox, check)
        except Exception as err:
            # Only where it failed: an error's message could quote the e-mail.
            _LOGGER.debug("Download failed (%s)", error_location(err))
            return "failed"
        if key is None:
            return "gone"
        if key not in check.tried:
            # Read before, not about a parcel, or from an ignored sender.
            return "read"
        if (read := data.messages.get(key)) is None:
            # Read before under another key, or deleted meanwhile: only its
            # headers downloaded.
            return "read" if check.ok > 1 else "gone"
        if read.state is MessageState.FAILED:
            # It stays given up, now with its sender.
            read.attempts = max(read.attempts, record.attempts)
            read.retry_at = None
            return "failed"
        return "read"

    @callback
    def dismiss_gave_up(self) -> int:
        """Leave the e-mails Parcels gave up on unread; return how many."""
        records = self.gave_up_emails()
        for record in records:
            record.state = MessageState.DISMISSED
        if records:
            self.async_changed()
        return len(records)

    def _add_ref(
        self,
        record: MessageRecord,
        mailbox: MailboxRuntime,
        provider_id: str,
        now: datetime,
    ) -> bool:
        changed = False
        if record.refs.get(mailbox.entry_id) != provider_id:
            record.refs[mailbox.entry_id] = provider_id
            changed = True
        owner = mailbox.owner
        if owner and owner not in record.owners:
            record.owners = (*record.owners, owner)
            add_owner(self.data, record.hash, owner, now)
            changed = True
        return changed

    def is_ignored(self, domain: str) -> bool:
        """Return True when the user ignores a domain or its organisation."""
        if not domain:
            return False
        data = self.data
        return data.is_ignored(domain) or data.is_ignored(organizational_domain(domain))

    def verify(self, message: MailMessage) -> SenderVerdict:
        """Check the sender of an e-mail, counting the trusted domains."""
        return verify_sender(message, self.data.trusted_domains())

    async def async_parse(
        self, message: MailMessage, verdict: SenderVerdict
    ) -> ParseResult:
        """Parse an e-mail in an executor thread, with the working days' holidays.

        The result also says what its recipient fields say of Home
        Assistant's people, as a code: the name stays in this call.
        """
        people = await async_people(self.hass)
        return await self.hass.async_add_executor_job(
            _parse_with_recipient,
            message,
            verdict,
            self.tz,
            self.workdays.holidays,
            people,
        )

    async def async_recipient(self, message: MailMessage) -> str | None:
        """Return what an e-mail's recipient fields say, as a code."""
        people = await async_people(self.hass)
        return await self.hass.async_add_executor_job(
            recipient_outcome, message.own_text, people
        )

    async def async_read(
        self, message: MailMessage
    ) -> tuple[SenderVerdict, ParseResult] | None:
        """Check and parse an e-mail read again; None when that fails.

        Where e-mails are read again, one that the parsers fail on counts as
        not read, and the others are still read.
        """
        try:
            verdict = self.verify(message)
            return verdict, await self.async_parse(message, verdict)
        except Exception as err:
            # Only where it failed: an error's message could quote the e-mail.
            _LOGGER.warning(
                "Couldn't read an e-mail from %s again (%s)",
                message.sender_domain,
                error_location(err),
            )
            return None

    @staticmethod
    def message_time(message: MailMessage, now: datetime) -> datetime:
        """Return when an e-mail was sent, never in the future."""
        return min(_aware(message.date), now)

    def _decide(
        self,
        message: MailMessage,
        verdict: SenderVerdict,
        result: ParseResult,
        record: MessageRecord,
        *,
        mailbox: str | None,
        owner: str | None,
        first_sync: bool,
        now: datetime,
        reread: bool = False,
        use_ai: bool = True,
        keep_closed: bool = False,
    ) -> None:
        """Apply, queue, review, filter or ignore a parsed e-mail.

        An e-mail read again (``reread``) keeps its parcels until a new
        reading replaces them: under review, or while the local AI reads it,
        they stay as they were. ``use_ai`` False keeps the local AI out: it
        doesn't read the e-mail or fill in or check what the parsers read;
        what they can't read goes to review. A reading held back
        (``HELD_NOTES``: a survey's, a carrier's receipt whose subject
        gives a status, or a carrier's e-mail whose subject and body
        disagree) goes to review too. With ``keep_closed``, a parcel
        put away or closed stays so.
        """
        org = organizational_domain(message.sender_domain)
        if reread:
            self._clear_lists(record.hash)
        if result.kind is MailKind.NOT_PARCEL and result.confidence >= CONFIDENCE_APPLY:
            if reread:
                self.clear_outputs(record.hash, now)
            if is_refund(result):
                self.drop_refund(record)
            else:
                record.state = MessageState.NOT_PARCEL
            return
        if result.kind is MailKind.CUSTOMER_RETURN:
            self.decide_return(
                message,
                verdict,
                result,
                record,
                mailbox=mailbox,
                owner=owner,
                now=now,
                reread=reread,
            )
            return
        if (
            NOTE_ORDER_COMPLETED in result.notes
            and verdict.verified
            and result.order_numbers
            and not is_confident(result)
            and self.knows_order(
                result, record, time=self.message_time(message, now), label=org
            )
        ):
            # A shop's "your order is complete" for an order Parcels knows:
            # it shipped. Of another order, the local AI reads it (#39).
            result = replace(result, confidence=CONFIDENCE_APPLY)
        raw = suggestion_from_result(result)
        if is_confident(result):
            if verdict.verified and self.holds_order_news(
                result,
                record,
                source=Source.PARSER,
                time=self.message_time(message, now),
                label=org,
            ):
                self.add_review(
                    self.review_item(
                        message,
                        record,
                        verdict,
                        reason=REASON_ORDER_NEWS,
                        source=Source.PARSER,
                        suggestion=self.prefill(raw, message.sender_domain),
                        mailbox=mailbox,
                        owner=owner,
                        now=now,
                    ),
                    record,
                )
                return
            if verdict.verified:
                if reread:
                    self.clear_outputs(record.hash, now)
                self.apply_result(
                    result,
                    record,
                    source=Source.PARSER,
                    time=self.message_time(message, now),
                    label=org,
                    now=now,
                    keep_closed=keep_closed,
                    links=message.links,
                )
                received = record.received or now
                if use_ai and not (
                    (
                        not first_sync
                        or now - received <= timedelta(days=AI_FIRST_SYNC_DAYS)
                    )
                    and self.queue_fill(
                        message,
                        verdict,
                        result,
                        record,
                        mailbox=mailbox,
                        owner=owner,
                        now=now,
                    )
                ):
                    self.ai.add_shadow_candidate(record.hash)
                self._clear_unparsed(org)
                return
            self.add_review(
                self.review_item(
                    message,
                    record,
                    verdict,
                    reason=verdict.reason or REASON_UNKNOWN_SENDER,
                    source=Source.PARSER,
                    suggestion=self.prefill(raw, message.sender_domain),
                    mailbox=mailbox,
                    owner=owner,
                    now=now,
                ),
                record,
            )
            return
        item = self.review_item(
            message,
            record,
            verdict,
            reason=review_reason(verdict, result),
            source=Source.PARSER,
            suggestion=self.prefill(raw, message.sender_domain),
            mailbox=mailbox,
            owner=owner,
            now=now,
            unparsed=verdict.verified and NOTE_KNOWN_SENDER_UNPARSED in result.notes,
        )
        received = record.received or now
        if (
            use_ai
            and self.ai_active
            and verdict.authenticated
            and HELD_NOTES.isdisjoint(result.notes)
            and (not first_sync or now - received <= timedelta(days=AI_FIRST_SYNC_DAYS))
        ):
            self.ai.enqueue(
                record.hash, received=received, review=item, known=verdict.known
            )
            record.state = MessageState.QUEUED
            return
        if (
            raw is None
            and not result.is_parcel
            and not (reread and message_outputs(self.data, record.hash))
        ):
            # Junk guard: e-mails that matched a keyword but hold nothing
            # parcel-like stay out of the review list. One that is part of a
            # parcel goes there: the parcel stays until the user decides.
            if not verdict.authenticated:
                record.state = MessageState.IGNORED
                return
            if not verdict.known:
                self.add_filtered(item, record)
                return
        self.add_review(item, record)

    def decide_return(
        self,
        message: MailMessage,
        verdict: SenderVerdict,
        result: ParseResult,
        record: MessageRecord,
        *,
        mailbox: str | None,
        owner: str | None,
        now: datetime,
        reread: bool = False,
    ) -> None:
        """Add a customer return, or send it to "Needs review".

        The local AI doesn't read returns, and a return has nothing for it
        to fill in. Under review, the pickup day stays in the suggestion, and
        an e-mail read again (``reread``) stays part of its parcels.
        """
        org = organizational_domain(message.sender_domain)
        if verdict.verified and is_confident(result):
            if reread:
                self.clear_outputs(record.hash, now)
            self.apply_result(
                result,
                record,
                source=Source.PARSER,
                time=self.message_time(message, now),
                label=org,
                now=now,
            )
            self._clear_unparsed(org)
            return
        self.add_review(
            self.review_item(
                message,
                record,
                verdict,
                reason=review_reason(verdict, result),
                source=Source.PARSER,
                suggestion=self.suggestion_for(result, message, now),
                mailbox=mailbox,
                owner=owner,
                now=now,
            ),
            record,
        )

    def suggestion_for(
        self, result: ParseResult, message: MailMessage, now: datetime
    ) -> Suggestion | None:
        """Return the "Needs review" suggestion for a reading of an e-mail.

        A return's "next working day" pickup becomes a date: a suggestion
        only holds dates, and accepting it would otherwise lose the day.
        """
        return pickup_suggestion(
            self.prefill(suggestion_from_result(result), message.sender_domain),
            result,
            time=self.message_time(message, now),
            next_working_day=self.workdays.next_working_day,
        )

    def drop_refund(self, record: MessageRecord) -> None:
        """Drop a refund e-mail, counting it once: it isn't a parcel event.

        It never reaches a parcel, review or the filtered list.
        """
        if record.state is not MessageState.NOT_PARCEL:
            engine = self.data.engine
            engine[REFUNDS_KEY] = int(engine.get(REFUNDS_KEY) or 0) + 1
        record.state = MessageState.NOT_PARCEL

    def apply_result(
        self,
        result: ParseResult,
        record: MessageRecord,
        *,
        source: Source,
        time: datetime,
        label: str,
        now: datetime,
        confirmed: bool = False,
        keep_closed: bool = False,
        links: Sequence[Link] = (),
        order_link: str | None = None,
    ) -> set[str]:
        """Add a parse result to the parcels; returns the touched parcel IDs.

        A customer return goes to the returns instead. Whatever the e-mail
        said before (as a parcel or as a return) gives way to the result.
        With ``keep_closed``, a parcel put away or closed stays so: the
        e-mail was read before, so it isn't news. An e-mail read again goes
        back to the parcels it was part of (its record's shells), which keep
        their IDs, privacy and flags and stay closed. ``links`` are the
        e-mail's, for the link to a shop's order page, or ``order_link`` that
        link (see result_contributions()).
        """
        owners = record.owners
        shells, record.shells = record.shells, ()
        if result.kind is MailKind.CUSTOMER_RETURN:
            moved = remove_parcel_origins(self.data, record.hash, now)
            apply_return(
                self.data,
                return_origin(
                    result,
                    message_hash=record.hash,
                    time=time,
                    source=source,
                    label=label,
                    owners=owners,
                    next_working_day=self.workdays.next_working_day,
                ),
                now,
            )
            record.state = MessageState.APPLIED
            return moved
        remove_return_origins(self.data, record.hash, now)
        contributions = result_contributions(
            result,
            message_hash=record.hash,
            time=time,
            source=source,
            label=label,
            owner=owners[0] if owners else None,
            confirmed=confirmed,
            links=links,
            order_link=order_link,
        )
        touched: set[str] = set()
        for contribution, shell in zip(
            contributions, contribution_shells(shells, contributions), strict=True
        ):
            # Every mailbox's owner at once: a guess must not show a private
            # parcel to any of them (see dedup.hold_guess()).
            contribution.origin.owners = tuple(
                sorted({*contribution.origin.owners, *owners})
            )
            if shell is not None:
                if shell.lost:
                    pid, back = revive_shell(self.data, shell, now)
                    if back and shell.status is not None:
                        # The same parcel, back: not a new one.
                        self._statuses.setdefault(pid, shell.status)
                    contribution.parcel = pid
                else:
                    contribution.home = shell.id
                contribution.private = contribution.private or shell.private
            applied = apply_contribution(
                self.data,
                contribution,
                now,
                keep_closed=keep_closed or shell is not None,
            )
            if applied.parcel_id is not None:
                touched.add(applied.parcel_id)
        for owner in owners[1:]:
            touched |= add_owner(self.data, record.hash, owner, now)
        for shell in shells:
            if (flag := shell.auto_merged) is not None:
                holder = next(
                    (
                        parcel
                        for parcel in self.data.parcels.values()
                        if flag.origin in parcel.origins
                    ),
                    None,
                )
                if holder is not None:
                    restore_flag(holder, flag)
            if shell.hand_merged is not None:
                holder = self.data.parcels.get(shell.id) or next(
                    (
                        parcel
                        for parcel in self.data.parcels.values()
                        if not parcel.origins.keys().isdisjoint(shell.origins)
                    ),
                    None,
                )
                if holder is not None:
                    restore_hand_merge(holder, shell.hand_merged)
        record.state = MessageState.APPLIED
        return touched

    def knows_order(
        self,
        result: ParseResult,
        record: MessageRecord,
        *,
        time: datetime,
        label: str,
    ) -> bool:
        """Return whether Parcels knows a reading's order (see
        dedup.known_order())."""
        return any(
            known_order(self.data, contribution)
            for contribution in result_contributions(
                result,
                message_hash=record.hash,
                time=time,
                source=Source.PARSER,
                label=label,
                owner=record.owners[0] if record.owners else None,
            )
        )

    def holds_order_news(
        self,
        result: ParseResult,
        record: MessageRecord,
        *,
        source: Source,
        time: datetime,
        label: str,
    ) -> bool:
        """Return whether a reading's news that its order's package came, or
        went back, waits under review: it names no package, and the order's
        packages with tracking numbers are all on their way (#39, see
        dedup.held_order_news())."""
        if result.kind is MailKind.CUSTOMER_RETURN:
            return False
        return any(
            held_order_news(self.data, contribution)
            for contribution in result_contributions(
                result,
                message_hash=record.hash,
                time=time,
                source=source,
                label=label,
                owner=record.owners[0] if record.owners else None,
            )
        )

    def fill_item(self, message_hash: str) -> ReviewItem | None:
        """Return the pending fill of the local AI for an e-mail."""
        return next(
            (
                item
                for item in self.data.review.values()
                if item.fill and item.message == message_hash
            ),
            None,
        )

    def fill_gaps_for(self, message_hash: str, result: ParseResult) -> set[str]:
        """Return what the local AI may still fill in for a parsed e-mail.

        Fields that a pending fill already offers aren't asked again.
        """
        anchor = message_origin_id(message_hash, 0)
        parcel = next(
            (p for p in self.data.parcels.values() if anchor in p.origins), None
        )
        if parcel is None:
            return set()
        gaps = fill_gaps(
            result, parcel.state, carrier_mail=is_carrier_mail(parcel.origins[anchor])
        )
        if (item := self.fill_item(message_hash)) is not None and item.suggestion:
            gaps -= fill_fields(item.suggestion)
        return gaps

    def queue_fill(
        self,
        message: MailMessage,
        verdict: SenderVerdict,
        result: ParseResult,
        record: MessageRecord,
        *,
        mailbox: str | None,
        owner: str | None,
        now: datetime,
        forced: bool = False,
    ) -> bool:
        """Queue a parsed e-mail for the local AI to fill in what's missing."""
        if not self.ai_active or not self.fill_gaps_for(record.hash, result):
            return False
        self.ai.enqueue(
            record.hash,
            received=record.received or now,
            review=self.review_item(
                message,
                record,
                verdict,
                reason=REASON_AI_FILL,
                source=Source.AI,
                suggestion=None,
                mailbox=mailbox,
                owner=owner,
                now=now,
                keep_link=False,
            ),
            known=verdict.known,
            forced=forced,
            fill=True,
        )
        return True

    def apply_fill(
        self,
        suggestion: Suggestion,
        record: MessageRecord,
        *,
        time: datetime,
        label: str,
        now: datetime,
        confirmed: bool = False,
    ) -> str | None:
        """Add what the local AI filled in to the parcel of the parsed e-mail.

        Returns the parcel's ID, or None when that parcel is gone.
        """
        owners = record.owners
        contribution = fill_contribution(
            suggestion,
            message_hash=record.hash,
            time=time,
            label=label,
            owner=owners[0] if owners else None,
            confirmed=confirmed,
        )
        if contribution is None:
            return None
        contribution.origin.owners = tuple(
            sorted({*contribution.origin.owners, *owners})
        )
        return apply_contribution(self.data, contribution, now).parcel_id

    def prefill(self, suggestion: Suggestion | None, domain: str) -> Suggestion | None:
        """Fill in the carrier the user chose before, or the sender's carrier."""
        prefs = self.data.senders.get(organizational_domain(domain))
        info = lookup(domain)
        carrier = (prefs.carrier if prefs else None) or (
            info.carrier if info is not None and not ships_with_many(domain) else None
        )
        if not carrier:
            return suggestion
        if suggestion is None:
            return Suggestion(kind=MailKind.UNKNOWN, carrier=carrier)
        if suggestion.carrier:
            return suggestion
        return replace(suggestion, carrier=carrier)

    def review_item(
        self,
        message: MailMessage,
        record: MessageRecord,
        verdict: SenderVerdict,
        *,
        reason: str,
        source: Source,
        suggestion: Suggestion | None,
        mailbox: str | None,
        owner: str | None,
        now: datetime,
        unparsed: bool = False,
        keep_link: bool = True,
    ) -> ReviewItem:
        """Return a review item for an e-mail.

        An authenticated shop's e-mail that may say the order shipped without
        a tracking number keeps the link to the shop's order page, unless
        ``keep_link`` is False: accepting it keeps the link on the parcel.
        """
        order_link = (
            order_page_link(message.links)
            if keep_link
            and verdict.authenticated
            and review_keeps_link(suggestion)
            and is_shop_domain(organizational_domain(message.sender_domain))
            else None
        )
        return ReviewItem(
            id=new_id("r"),
            created=now,
            message=record.hash,
            received=record.received,
            sender=message.original_sender,
            sender_domain=message.sender_domain,
            subject=message.subject,
            mailbox=mailbox,
            owner=owner,
            reason=reason,
            authenticated=verdict.authenticated,
            source=source,
            suggestion=suggestion,
            checks=verdict.check.as_dict() if verdict.check is not None else None,
            unparsed=unparsed,
            shopify_store=verdict.shopify_signed,
            order_link=order_link,
        )

    def add_review(self, item: ReviewItem, record: MessageRecord | None) -> None:
        """Put an e-mail in the review list, replacing an older item.

        A fill of the local AI replaces only an older fill: the e-mail stays
        added.
        """
        review = self.data.review
        for key in [
            k
            for k, r in review.items()
            if r.message == item.message and (r.fill or not item.fill)
        ]:
            del review[key]
        review[item.id] = item
        if record is not None and not item.fill:
            record.state = MessageState.REVIEW

    def add_filtered(self, item: ReviewItem, record: MessageRecord | None) -> None:
        """Put an e-mail in the filtered list."""
        filtered = self.data.filtered
        for key in [k for k, f in filtered.items() if f.message == item.message]:
            del filtered[key]
        entry = FilteredItem(
            id=new_id("f"),
            created=item.created,
            message=item.message,
            received=item.received,
            sender=item.sender,
            sender_domain=item.sender_domain,
            subject=item.subject,
            mailbox=item.mailbox,
        )
        filtered[entry.id] = entry
        if record is not None:
            record.state = MessageState.FILTERED

    async def async_refetch(self, record: MessageRecord) -> Refetch:
        """Download a stored e-mail again from any mailbox that has it.

        Not one whose headers never downloaded: what it is isn't known.
        """
        if is_unread_key(record.hash):
            return Refetch()
        unavailable = False
        for entry_id, provider_id in list(record.refs.items()):
            if (mailbox := self.mailboxes.get(entry_id)) is None:
                unavailable = True
                continue
            try:
                message = await mailbox.client.async_fetch(provider_id)
            except MailNotFound:
                del record.refs[entry_id]
            except Exception as err:
                # Only where it failed: an error's message could quote the
                # e-mail.
                _LOGGER.debug("Download failed (%s)", error_location(err))
                unavailable = True
            else:
                return Refetch(message, mailbox)
        return Refetch(gone=not unavailable)

    # -- Parser health ----------------------------------------------------

    def note_unparsed_read(self, item: ReviewItem, now: datetime) -> None:
        """Count an e-mail no parser read, once it turned out about a parcel.

        Only a known sender's (``item.unparsed``), once, by the time it
        arrived: two of them within the window raise the repair. A survey or
        an invoice the user dismissed, or the local AI found isn't about a
        parcel, never counts.
        """
        if item.unparsed and (org := organizational_domain(item.sender_domain)):
            when = min(item.received or now, now)
            self._track_unparsed(org, item.message, when, now)

    def _track_unparsed(
        self, org: str, key: str, when: datetime, now: datetime
    ) -> None:
        unparsed = self.data.engine.setdefault("unparsed", {})
        counted = _unparsed_times(unparsed.get(org), now)
        if now - when <= UNPARSED_KEEP:
            counted[key] = when
        kept = sorted(counted.items(), key=lambda pair: pair[1])[-10:]
        if not kept:
            unparsed.pop(org, None)
            return
        unparsed[org] = {k: dt_to_str(t) for k, t in kept}
        recent = [t for _, t in kept if now - t <= UNPARSED_WINDOW]
        if len(recent) >= UNPARSED_THRESHOLD:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                ISSUE_PARSER_OUTDATED.format(org),
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="parser_outdated",
                translation_placeholders={"sender": org},
            )

    def _clear_unparsed(self, org: str) -> None:
        if self.data.engine.get("unparsed", {}).pop(org, None) is not None:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_PARSER_OUTDATED.format(org))

    def _drop_unparsed_counts(self) -> None:
        """Drop every sender's count and repair, as an update to 0.1.26 does."""
        self.data.engine.pop("unparsed", None)
        prefix = ISSUE_PARSER_OUTDATED.format("")
        registry = ir.async_get(self.hass)
        for domain, issue_id in list(registry.issues):
            if domain == DOMAIN and issue_id.startswith(prefix):
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    def _prune_unparsed(self, now: datetime) -> bool:
        unparsed = self.data.engine.get("unparsed", {})
        changed = False
        for org, values in list(unparsed.items()):
            kept = _unparsed_times(values, now)
            if isinstance(values, Mapping) and len(kept) == len(values):
                continue
            changed = True
            if kept:
                unparsed[org] = {k: dt_to_str(t) for k, t in kept.items()}
            else:
                del unparsed[org]
                ir.async_delete_issue(
                    self.hass, DOMAIN, ISSUE_PARSER_OUTDATED.format(org)
                )
        return changed

    # -- Review -----------------------------------------------------------

    def _review(self, review_id: str) -> ReviewItem:
        if (item := self.data.review.get(review_id)) is None:
            raise validation_error("unknown_review")
        return item

    def review_accept(
        self, review_id: str, overrides: Mapping[str, Any] | None = None
    ) -> list[str]:
        """Add a reviewed e-mail, with the user's corrections."""
        data = self.data
        item = self._review(review_id)
        suggestion = item.suggestion
        if overrides:
            base = (
                suggestion.as_dict()
                if suggestion is not None
                else {"kind": MailKind.UNKNOWN.value}
            )
            suggestion = Suggestion.from_dict({**base, **overrides})
            if item.suggestion is not None and suggestion.kind is not (
                item.suggestion.kind
            ):
                # When the e-mail said it happened, for the kind read: the
                # user's kind happened by the time of the e-mail.
                suggestion = replace(suggestion, event_time=None, timeless=False)
        if item.fill:
            return self._accept_fill(review_id, item, suggestion)
        if suggestion is None or not (
            suggestion.kind is MailKind.CUSTOMER_RETURN
            or suggestion.tracking_numbers
            or suggestion.order_numbers
            or suggestion.amazon_shipment_id
            or suggestion.reference
        ):
            raise validation_error("nothing_to_add")
        if suggestion.carrier and suggestion.carrier not in CARRIER_NAMES:
            raise validation_error("unknown_carrier")
        now = dt_util.utcnow()
        org = organizational_domain(item.sender_domain)
        edited = suggestion
        answer, package, count, away = self._accepted_order_news(
            suggestion_result(suggestion, item.source),
            item,
            time=min(item.received or now, now),
            label=org,
        )
        if answer == ORDER_NEWS_OPEN:
            # Which of the order's packages came is the user's to say (#39).
            # Those put away count apart (#51).
            if not away:
                raise validation_error("order_news_open", count=str(count))
            if count == 1:
                raise validation_error("order_news_open_one_away", away=str(away))
            raise validation_error(
                "order_news_open_away", count=str(count), away=str(away)
            )
        if answer == ORDER_NEWS_CLOSE and package is not None:
            # The order's one package on its way came, as the user confirmed.
            suggestion = replace(
                suggestion,
                tracking_numbers=(package.state.tracking_number or "",),
                carrier=package.state.carrier,
            )
        record = data.messages.get(item.message)
        if record is None:
            record = data.messages[item.message] = MessageRecord(
                hash=item.message,
                seen=now,
                state=MessageState.APPLIED,
                received=item.received,
                sender_domain=item.sender_domain,
                owners=_owners(item.owner),
            )
        self._note_rereading(item.message)
        self._keep_shells(item.message)
        remove_message(data, item.message, now)
        touched = self.apply_result(
            suggestion_result(suggestion, item.source),
            record,
            source=item.source,
            time=min(item.received or now, now),
            label=org,
            now=now,
            # A package of the order already closed: the news is a note on
            # it, closing nothing, as when read by itself (#39).
            confirmed=answer != ORDER_NEWS_NOTE,
            order_link=item.order_link,
        )
        self.note_unparsed_read(item, now)
        data.review.pop(review_id, None)
        self.ai.drop(item.message)
        if org and not is_free_mail(org):
            prefs = data.sender(org)
            prefs.accepted += 1
            if item.suggestion is not None and edited != item.suggestion:
                prefs.corrections += 1
            if edited.carrier and not ships_with_many(org):
                prefs.carrier = edited.carrier
            prefs.updated = now
        self.async_changed()
        return sorted(touched)

    def _accepted_order_news(
        self,
        result: ParseResult,
        item: ReviewItem,
        *,
        time: datetime,
        label: str,
    ) -> tuple[str, Parcel | None, int, int]:
        """Return how accepting a shop's news that its order's package came,
        or went back, applies (see dedup.accepted_order_news())."""
        if result.kind is MailKind.CUSTOMER_RETURN:
            return ORDER_NEWS_AS_READ, None, 0, 0
        for contribution in result_contributions(
            result,
            message_hash=item.message,
            time=time,
            source=item.source,
            label=label,
            owner=item.owner,
        ):
            answer = accepted_order_news(self.data, contribution)
            if answer[0] != ORDER_NEWS_AS_READ:
                return answer
        return ORDER_NEWS_AS_READ, None, 0, 0

    def _accept_fill(
        self, review_id: str, item: ReviewItem, suggestion: Suggestion | None
    ) -> list[str]:
        """Add what the local AI filled in, as the user confirmed it."""
        data = self.data
        if suggestion is not None and (
            suggestion.carrier and suggestion.carrier not in CARRIER_NAMES
        ):
            raise validation_error("unknown_carrier")
        record = data.messages.get(item.message)
        now = dt_util.utcnow()
        parcel_id = (
            self.apply_fill(
                suggestion,
                record,
                time=min(item.received or now, now),
                label=organizational_domain(item.sender_domain),
                now=now,
                confirmed=True,
            )
            if suggestion is not None and record is not None
            else None
        )
        if parcel_id is None:
            del data.review[review_id]
            self.async_changed()
            raise validation_error("unknown_parcel")
        data.review.pop(review_id, None)
        self.async_changed()
        return [parcel_id]

    def review_dismiss(self, review_id: str) -> None:
        """Drop an e-mail from the review list.

        An e-mail read again that is still part of a parcel stays so.
        """
        item = self._review(review_id)
        del self.data.review[review_id]
        if (
            not item.fill
            and (record := self.data.messages.get(item.message)) is not None
        ):
            record.state = (
                MessageState.APPLIED
                if message_outputs(self.data, item.message)
                else MessageState.DISMISSED
            )
            record.shells = ()
        self.async_changed()

    def review_trust_sender(self, review_id: str) -> dict[str, Any]:
        """Trust the sender of a reviewed e-mail and settle its e-mails under review.

        The user has seen them and confirmed the risk, so the e-mails that
        failed the sender checks are added as they are, when they hold
        something to add. The others are read again, now that the sender is
        trusted. Returns the trusted domain and how many e-mails were added,
        are being read again and still need review.
        """
        org, rereading = self._trust(self._sender_to_judge(review_id))
        data = self.data
        added = kept = 0
        hashes: list[str] = []
        for key, item in list(data.review.items()):
            if item.fill or organizational_domain(item.sender_domain) != org:
                continue
            if item.authenticated:
                hashes.append(item.message)
                continue
            try:
                self.review_accept(key)
            except ServiceValidationError:
                kept += 1
            else:
                added += 1
        self._async_reprocess_later(hashes)
        return {
            "domain": org,
            "added": added,
            "rechecking": len(hashes) + rereading,
            "kept": kept,
        }

    def review_ignore_sender(self, review_id: str) -> str:
        """Ignore the sender of a reviewed e-mail; returns its domain."""
        return self.ignore_domain(self._sender_to_judge(review_id))

    def _sender_to_judge(self, review_id: str) -> str:
        """Return the sender of a reviewed e-mail, to trust or ignore it.

        Never a sender Parcels knows, Shopify stores included: its e-mails
        are read already, and ignoring it for one e-mail Parcels couldn't read
        would stop them all. Only its domain can be trusted or ignored, on
        purpose.
        """
        item = self._review(review_id)
        if item.known_sender:
            raise validation_error(
                "known_sender", domain=organizational_domain(item.sender_domain)
            )
        return item.sender_domain

    def trust_domain(self, domain: str) -> str:
        """Trust a sender organisation and re-read its e-mails under review.

        One that was ignored also has its recent ignored e-mails read again,
        as when it is no longer ignored. Returns the organisational domain
        that is now trusted.
        """
        org, _rereading = self._trust(domain)
        self._async_reprocess_later(
            [
                item.message
                for item in self.data.review.values()
                if not item.fill and organizational_domain(item.sender_domain) == org
            ]
        )
        return org

    def _trust(self, domain: str) -> tuple[str, int]:
        """Trust a sender organisation, ignored or not.

        Returns it, and how many of its ignored e-mails are read again.
        """
        org = organizational_domain(domain)
        if is_free_mail(org):
            raise validation_error("cannot_trust_free_mail", domain=org)
        now = dt_util.utcnow()
        ignored = [prefs for prefs in self._sender_prefs(org) if prefs.ignored]
        for prefs in ignored:
            prefs.ignored = False
            prefs.updated = now
        prefs = self.data.sender(org)
        prefs.trusted = True
        prefs.ignored = False
        prefs.updated = now
        rereading = self._reread_ignored(org, now) if ignored else 0
        self.async_changed()
        return org, rereading

    def _sender_prefs(self, org: str) -> list[SenderPrefs]:
        """Return the choices stored for a sender organisation's domains."""
        return [
            prefs
            for key, prefs in self.data.senders.items()
            if organizational_domain(key) == org
        ]

    def _async_reprocess_later(self, hashes: list[str]) -> None:
        if hashes:
            self.async_create_task(
                self._async_reprocess_many(hashes), "parcels reprocess trusted sender"
            )

    def ignore_domain(self, domain: str) -> str:
        """Ignore a sender organisation and drop its pending e-mails.

        Returns the organisational domain that is now ignored.
        """
        org = organizational_domain(domain)
        if is_free_mail(org):
            raise validation_error("cannot_ignore_free_mail", domain=org)
        data = self.data
        now = dt_util.utcnow()
        prefs = data.sender(org)
        prefs.ignored = True
        prefs.trusted = False
        prefs.updated = now
        hashes: set[str] = set()
        for key, item in list(data.review.items()):
            if organizational_domain(item.sender_domain) == org:
                del data.review[key]
                if not item.fill:
                    # A fill's e-mail stays added, as the parser read it.
                    hashes.add(item.message)
        for key, entry in list(data.filtered.items()):
            if organizational_domain(entry.sender_domain) == org:
                del data.filtered[key]
                hashes.add(entry.message)
        hashes.update(self.ai.drop_domain(org))
        for key in hashes:
            if (record := data.messages.get(key)) is not None:
                # One read again that is still part of a parcel stays so, like
                # the sender's other e-mails already added.
                record.state = (
                    MessageState.APPLIED
                    if message_outputs(data, key)
                    else MessageState.IGNORED
                )
                record.shells = ()
        self.async_changed()
        return org

    def unignore_domain(self, domain: str) -> dict[str, Any]:
        """Stop ignoring a sender organisation; read its recent e-mails again.

        Its e-mails ignored in the last days are read again at once, and
        every mailbox lists its lookback period again on its next sync, for
        those skipped meanwhile. The sender isn't trusted again. Returns the
        domain and how many e-mails are being read again.
        """
        org = organizational_domain(domain)
        found = [prefs for prefs in self._sender_prefs(org) if prefs.ignored]
        if not found:
            raise validation_error("not_ignored", domain=org)
        now = dt_util.utcnow()
        for prefs in found:
            prefs.ignored = False
            prefs.updated = now
        rechecking = self._reread_ignored(org, now)
        self.async_changed()
        return {"domain": org, "rechecking": rechecking}

    def _reread_ignored(self, org: str, now: datetime) -> int:
        """Read again the recent ignored e-mails of a sender no longer ignored.

        The newest, oldest first, after any still waiting. Every mailbox also
        lists its lookback period again, for those skipped meanwhile. Returns
        how many e-mails are read again.
        """
        data = self.data
        since = now - UNIGNORE_REREAD_WINDOW

        def received(key: str) -> datetime:
            record = data.messages[key]
            return record.received or record.seen

        keys = sorted(
            (
                key
                for key, record in data.messages.items()
                if record.state is MessageState.IGNORED
                and organizational_domain(record.sender_domain) == org
                and received(key) >= since
            ),
            key=received,
            reverse=True,
        )[:UNIGNORE_REREAD_MAX]
        if keys:
            pending = data.engine.setdefault(UNIGNORE_REREAD_KEY, [])
            queued = set(pending)
            pending.extend(key for key in reversed(keys) if key not in queued)
        self._relist_when_idle()
        self._reread_unignored()
        return len(keys)

    @callback
    def _reread_unignored(self) -> None:
        """Read again the e-mails waiting since their sender was ignored."""
        if self._rereading or not self.data.engine.get(UNIGNORE_REREAD_KEY):
            return
        self._rereading = True
        self.async_create_task(
            self._async_reread_ignored(), "parcels reprocess unignored sender"
        )

    async def _async_reread_ignored(self) -> None:
        """Read again, in turn, the e-mails waiting since their sender was ignored.

        Each is tried once. One being read when Home Assistant stops, and
        those after it, are read after the next sync that works.
        """
        data = self.data
        decided = False
        try:
            while self._started and (pending := data.engine.get(UNIGNORE_REREAD_KEY)):
                key = pending[0]
                if await self._async_reread_ignored_one(key):
                    decided = True
                pending = data.engine.get(UNIGNORE_REREAD_KEY) or []
                if key in pending:
                    pending.remove(key)
                if not pending:
                    data.engine.pop(UNIGNORE_REREAD_KEY, None)
                self.async_schedule_save()
        finally:
            self._rereading = False
        if decided and self._started:
            self.async_changed()

    async def _async_reread_ignored_one(self, key: str) -> bool:
        """Read again an e-mail whose sender was ignored; True when decided.

        Nothing changes for an e-mail that changed state meanwhile, or whose
        sender is ignored again. A parcel put away stays so.
        """
        data = self.data
        record = data.messages.get(key)
        if record is None or record.state is not MessageState.IGNORED:
            return False
        fetched = await self.async_refetch(record)
        message, mailbox = fetched.message, fetched.mailbox
        if message is None or mailbox is None:
            return False
        if (read := await self.async_read(message)) is None:
            return False
        if (
            data.messages.get(key) is not record
            or record.state is not MessageState.IGNORED
            or self.is_ignored(record.sender_domain)
        ):
            return False
        verdict, result = read
        self._decide(
            message,
            verdict,
            result,
            record,
            mailbox=mailbox.entry_id,
            owner=record.owners[0] if record.owners else mailbox.owner,
            first_sync=True,
            now=dt_util.utcnow(),
            reread=True,
            keep_closed=True,
        )
        return True

    def filtered_restore(self, filtered_id: str) -> str:
        """Move a filtered e-mail to the review list; returns the review ID."""
        data = self.data
        if (entry := data.filtered.pop(filtered_id, None)) is None:
            raise validation_error("unknown_filtered")
        record = data.messages.get(entry.message)
        item = ReviewItem(
            id=new_id("r"),
            created=dt_util.utcnow(),
            message=entry.message,
            received=entry.received,
            sender=entry.sender,
            sender_domain=entry.sender_domain,
            subject=entry.subject,
            mailbox=entry.mailbox,
            owner=record.owners[0] if record and record.owners else None,
            reason=REASON_RESTORED,
            authenticated=True,
            source=Source.PARSER,
            suggestion=self.prefill(None, entry.sender_domain),
        )
        self.add_review(item, record)
        self.async_changed()
        return item.id

    async def async_filtered_restore(self, filtered_id: str) -> str | None:
        """Restore a filtered e-mail; returns the review ID, if it waits there.

        An e-mail the user removed from Parcels is read again, as if it were
        new. When it's gone from the mailboxes, it waits for review instead;
        while no mailbox can give it, it stays removed.
        """
        data = self.data
        if (entry := data.filtered.get(filtered_id)) is None:
            raise validation_error("unknown_filtered")
        if not entry.removed or entry.message not in data.messages:
            return self.filtered_restore(filtered_id)
        try:
            await self.async_reprocess(entry.message)
        except HomeAssistantError as err:
            if err.translation_key != "message_gone":
                raise
            return self.filtered_restore(filtered_id)
        return None

    def remove_email(self, parcel_id: str, origin_id: str) -> str:
        """Remove an e-mail from Parcels, with everything it added.

        The e-mail leaves every parcel and return it was part of, and isn't
        read again; it waits under Filtered, from where it can be restored.
        A parcel left with only the user's edits is deleted. Returns the ID
        of the filtered entry.
        """
        data = self.data
        parcel = self.parcel(parcel_id)
        if (origin := parcel.origins.get(origin_id)) is None:
            raise validation_error("unknown_origin")
        if (key := origin.message) is None:
            raise validation_error("not_an_email")
        now = dt_util.utcnow()
        if (record := data.messages.get(key)) is None:
            record = data.messages[key] = MessageRecord(
                hash=key, seen=now, state=MessageState.FILTERED
            )
        for affected in self.clear_outputs(key, now):
            if (left := data.parcels.get(affected)) is not None and set(
                left.origins
            ) <= {manual_origin_id(left.id)}:
                remove_origins(data, left, set(left.origins), now)
        domain = record.sender_domain or origin.label
        known = lookup(domain) if domain else None
        entry = FilteredItem(
            id=new_id("f"),
            created=now,
            message=key,
            received=record.received,
            sender=known.name if known is not None else "",
            sender_domain=domain,
            subject="",
            mailbox=next(iter(record.refs), None),
            removed=True,
        )
        data.filtered[entry.id] = entry
        record.state = MessageState.FILTERED
        self.async_changed()
        return entry.id

    def filtered_clear(self, filtered_id: str) -> None:
        """Drop a filtered e-mail; its hash stays, so it's never read again."""
        data = self.data
        if (entry := data.filtered.pop(filtered_id, None)) is None:
            raise validation_error("unknown_filtered")
        self._dismiss_message(entry.message)
        self.async_changed()

    def filtered_clear_all(self) -> int:
        """Drop every filtered e-mail; returns how many there were."""
        data = self.data
        entries = list(data.filtered.values())
        data.filtered.clear()
        for entry in entries:
            self._dismiss_message(entry.message)
        if entries:
            self.async_changed()
        return len(entries)

    def _dismiss_message(self, key: str) -> None:
        if (record := self.data.messages.get(key)) is not None:
            record.state = MessageState.DISMISSED
            record.shells = ()

    def message_hashes(
        self,
        *,
        review_id: str | None = None,
        filtered_id: str | None = None,
        parcel_id: str | None = None,
    ) -> list[str]:
        """Return the e-mails behind a review item, filtered item or parcel."""
        data = self.data
        if review_id is not None:
            return [self._review(review_id).message]
        if filtered_id is not None:
            if (entry := data.filtered.get(filtered_id)) is None:
                raise validation_error("unknown_filtered")
            return [entry.message]
        if parcel_id is not None:
            parcel = self.parcel(parcel_id)
            hashes = {o.message for o in parcel.origins.values() if o.message}
            return sorted(h for h in hashes if h in data.messages)
        return []

    async def async_reprocess(self, key: str, *, use_ai: bool = False) -> None:
        """Download an e-mail again and decide anew, or send it to the AI.

        Its parcels stay until a new reading replaces them, and then keep
        their IDs: see ``apply_result``.
        """
        if use_ai and not self.ai_entity:
            raise validation_error("ai_not_configured")
        data = self.data
        if (record := data.messages.get(key)) is None:
            raise validation_error("unknown_message")
        fetched = await self.async_refetch(record)
        if fetched.message is None or fetched.mailbox is None:
            self.async_schedule_save()
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="message_gone"
                if fetched.gone
                else "message_unavailable",
            )
        message, mailbox = fetched.message, fetched.mailbox
        if (read := await self.async_read(message)) is None:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="message_unreadable"
            )
        verdict, result = read
        now = dt_util.utcnow()
        owner = record.owners[0] if record.owners else mailbox.owner
        # A refund is dropped as it is, and a return decided as it is: the AI
        # isn't asked about either.
        if (
            use_ai
            and not is_refund(result)
            and result.kind is not MailKind.CUSTOMER_RETURN
        ):
            item = self.review_item(
                message,
                record,
                verdict,
                reason=review_reason(verdict, result),
                source=Source.PARSER,
                suggestion=self.prefill(
                    suggestion_from_result(result), message.sender_domain
                ),
                mailbox=mailbox.entry_id,
                owner=owner,
                now=now,
                unparsed=verdict.verified
                and NOTE_KNOWN_SENDER_UNPARSED in result.notes,
            )
            self._clear_lists(key)
            self.ai.enqueue(
                key,
                received=record.received or now,
                review=item,
                known=verdict.known,
                forced=True,
            )
            record.state = MessageState.QUEUED
        else:
            self._decide(
                message,
                verdict,
                result,
                record,
                mailbox=mailbox.entry_id,
                owner=owner,
                first_sync=False,
                now=now,
                reread=True,
            )
        self.async_changed()

    async def _async_reprocess_many(self, hashes: Iterable[str]) -> None:
        for key in hashes:
            try:
                await self.async_reprocess(key)
            except HomeAssistantError as err:
                _LOGGER.debug("Reprocessing skipped an e-mail: %s", err)

    async def async_check_again(
        self, parcel_id: str, *, forced: bool = True
    ) -> dict[str, int]:
        """Read a parcel's e-mails again and ask the local AI what's missing.

        Unlike reprocessing, the parcel stays on the page: an e-mail a parser
        reads is added again in place, unless the user confirmed it under
        review. Returns how many e-mails were read, queued for the AI, gone
        from the mailboxes, or not downloaded or read.
        """
        parcel = self.parcel(parcel_id)
        messages = self.data.messages
        records = [
            record
            for key in {o.message for o in parcel.origins.values() if o.message}
            if (record := messages.get(key)) is not None
            and record.state is MessageState.APPLIED
        ]
        records.sort(key=lambda r: r.received or _EPOCH, reverse=True)
        counts = {"read": 0, "queued": 0, "gone": 0, "failed": 0}
        for record in records[:CHECK_AGAIN_MAX_EMAILS]:
            fetched = await self.async_refetch(record)
            if fetched.message is None or fetched.mailbox is None:
                counts["gone" if fetched.gone else "failed"] += 1
                continue
            message, mailbox = fetched.message, fetched.mailbox
            if (read := await self.async_read(message)) is None:
                counts["failed"] += 1
                continue
            verdict, result = read
            counts["read"] += 1
            if not (verdict.verified and is_confident(result)):
                continue
            now = dt_util.utcnow()
            if self._parser_only(record.hash):
                self._note_rereading(record.hash)
                self.apply_result(
                    result,
                    record,
                    source=Source.PARSER,
                    time=self.message_time(message, now),
                    label=organizational_domain(message.sender_domain),
                    now=now,
                    links=message.links,
                )
            if self.queue_fill(
                message,
                verdict,
                result,
                record,
                mailbox=mailbox.entry_id,
                owner=record.owners[0] if record.owners else mailbox.owner,
                now=now,
                forced=forced,
            ):
                counts["queued"] += 1
        self.async_changed()
        return counts

    def _parser_only(self, message_hash: str) -> bool:
        """Return True when only a parser added an e-mail, and nobody confirmed it.

        What the local AI filled in has its own origin and doesn't count.
        """
        found = False
        for parcel in self.data.parcels.values():
            for origin in parcel.origins.values():
                if origin.message != message_hash or origin.id.endswith(
                    FILL_ORIGIN_SUFFIX
                ):
                    continue
                if origin.source is not Source.PARSER or origin.confirmed:
                    return False
                found = True
        return found

    def _ai_only(self, message_hash: str) -> bool:
        """Return True when only the local AI added an e-mail, and nobody confirmed it."""
        found = False
        for parcel in self.data.parcels.values():
            for origin in parcel.origins.values():
                if origin.message != message_hash or origin.id.endswith(
                    FILL_ORIGIN_SUFFIX
                ):
                    continue
                if origin.source is not Source.AI or origin.confirmed:
                    return False
                found = True
        return found

    def _ai_accepted(self, message_hash: str) -> bool:
        """Return True when only the local AI added an e-mail, and the user confirmed it.

        What the AI filled in for the parsers doesn't count.
        """
        found = confirmed = False
        for parcel in self.data.parcels.values():
            for origin in parcel.origins.values():
                if origin.message != message_hash or origin.id.endswith(
                    FILL_ORIGIN_SUFFIX
                ):
                    continue
                if origin.source is not Source.AI:
                    return False
                found = True
                confirmed = confirmed or origin.confirmed
        return found and confirmed

    async def _async_fill_check(self) -> None:
        """Check once, after the update, what an earlier release stored.

        E-mails refused for their mail server are read again first, then the
        open parcels without a date or items are checked again, within the
        daily limit of the local AI.
        """
        data = self.data
        refused = [
            item.message
            for item in data.review.values()
            if item.reason == REASON_UNTRUSTED_SERVER and not item.fill
        ]
        await self._async_reprocess_many(refused)
        lacking = [
            parcel.id
            for parcel in data.parcels.values()
            if parcel.archived is None
            and not parcel.state.terminal
            and (parcel.state.eta is None or not parcel.state.items)
        ]
        checked = 0
        for parcel_id in lacking:
            if parcel_id not in data.parcels:
                continue
            try:
                await self.async_check_again(parcel_id, forced=False)
            except HomeAssistantError as err:
                _LOGGER.debug("Checking a parcel again failed: %s", err)
                continue
            checked += 1
        _LOGGER.debug(
            "Read %d refused e-mails and checked %d parcels again",
            len(refused),
            checked,
        )

    async def _async_checks(
        self,
        before: datetime | None,
        *,
        shops: datetime | None,
        amazon_ai: datetime | None,
        accepted: datetime | None,
        fill: bool,
        paack: bool,
        leroymerlin: bool,
        leroymerlin_mailing: datetime | None = None,
        topics: datetime | None = None,
        topic_recheck: datetime | None = None,
        survey: tuple[datetime, datetime] | None = None,
        survey_recheck: tuple[datetime, datetime] | None = None,
    ) -> None:
        """Run the one-time checks in turn.

        Returns first, as they can remove parcels. Paack's, Leroy Merlin's
        (both checks), the e-mails 0.1.27 and 0.1.28 took for surveys, and then Amazon's
        e-mails last, so that what the parsers read then isn't filled in by
        the local AI: first those only the AI read, then those whose AI
        answer the user accepted, so that Amazon's cancellations are judged
        on the parsers' reading. Then the other e-mails waiting in review:
        those the checks before sent there are new, so each e-mail is read
        once. The shops of Paack's parcels at the very end, once the e-mails
        under review were read.
        """
        if before is not None:
            await self._async_returns_check(before)
        if fill:
            await self._async_fill_check()
        if paack:
            await self._async_rejected_check(_paack_rejected, "Paack")
        if leroymerlin:
            await self._async_rejected_check(_leroymerlin_rejected, "Leroy Merlin")
        if leroymerlin_mailing is not None:
            await self._async_leroymerlin_mailing_check(leroymerlin_mailing)
        if survey is not None:
            await self._async_survey_check(*survey)
        if survey_recheck is not None:
            await self._async_survey_check(*survey_recheck, SURVEY_RECHECK_KEY)
        if amazon_ai is not None:
            await self._async_amazon_ai_check(amazon_ai)
        if accepted is not None:
            await self._async_amazon_accepted_check(accepted)
        if topics is not None:
            await self._async_topic_check(topics)
        if topic_recheck is not None:
            await self._async_topic_check(topic_recheck, TOPIC_RECHECK_KEY)
        if shops is not None:
            await self._async_paack_shop_check(shops)

    def _paack_shop_check_keys(self, before: datetime, now: datetime) -> list[str]:
        """Return Paack's e-mails whose parcels name no shop, newest first.

        Those of the last 14 days that an earlier release, before ``before``,
        added to parcels, where none of the e-mail's own readings names the
        shop: no name, or the carrier's. Senders the user ignores never count.
        """
        data = self.data
        named: dict[str, bool] = {}
        for parcel in data.parcels.values():
            for origin in parcel.origins.values():
                if not origin.message or origin.id.endswith(FILL_ORIGIN_SUFFIX):
                    continue
                shop = bool(origin.merchant) and not carrier_like(origin.merchant)
                named[origin.message] = named.get(origin.message, False) or shop
        since = now - PAACK_SHOP_CHECK_WINDOW

        def received(key: str) -> datetime:
            record = data.messages[key]
            return record.received or record.seen

        keys = [
            key
            for key, record in data.messages.items()
            if record.state is MessageState.APPLIED
            and named.get(key) is False
            and record.seen < before
            and received(key) >= since
            and (info := lookup(record.sender_domain)) is not None
            and info.carrier == "paack"
            and not self.is_ignored(record.sender_domain)
        ]
        return sorted(keys, key=received, reverse=True)

    async def _async_paack_shop_check(self, before: datetime) -> None:
        """Name the shop of Paack's parcels, once after the update.

        Releases before 0.1.7 couldn't read the shop Paack's e-mails name.
        Each e-mail is downloaded and read again by the parsers, never the
        AI, and only the shop is filled in, where the e-mail's own reading
        named none: what the user set, merged or split stays as it is.
        Nothing changes when the e-mail changed state while it was read.
        """
        data = self.data
        keys = self._paack_shop_check_keys(before, dt_util.utcnow())
        counts = dict.fromkeys(("read", "filled", "kept", "gone", "failed"), 0)
        counts["skipped"] = max(0, len(keys) - PAACK_SHOP_CHECK_MAX)
        for key in keys[:PAACK_SHOP_CHECK_MAX]:
            if (record := data.messages.get(key)) is None:
                continue
            fetched = await self.async_refetch(record)
            if fetched.message is None or fetched.mailbox is None:
                counts["gone" if fetched.gone else "failed"] += 1
                continue
            if (read := await self.async_read(fetched.message)) is None:
                counts["failed"] += 1
                continue
            counts["read"] += 1
            verdict, result = read
            shop = result.merchant
            if (
                data.messages.get(key) is record
                and record.state is MessageState.APPLIED
                and verdict.verified
                and is_confident(result)
                and shop
                and not carrier_like(shop)
                and fill_shop(data, key, shop, dt_util.utcnow())
            ):
                counts["filled"] += 1
            else:
                counts["kept"] += 1
        check = data.engine.setdefault(PAACK_SHOP_CHECK_KEY, {})
        check["done"] = dt_to_str(dt_util.utcnow())
        check["counts"] = counts
        if counts["filled"]:
            self.async_changed()
        else:
            self.async_schedule_save()

    def _leroymerlin_mailing_keys(self, before: datetime, now: datetime) -> list[str]:
        """Return Leroy Merlin's e-mails taken for no parcel, newest first.

        Those of the last 30 days that an earlier release, before ``before``,
        took for a newsletter or no parcel. Senders the user ignores never
        count.
        """
        data = self.data
        since = now - LEROYMERLIN_MAILING_CHECK_WINDOW

        def received(key: str) -> datetime:
            record = data.messages[key]
            return record.received or record.seen

        keys = [
            key
            for key, record in data.messages.items()
            if record.state is MessageState.NOT_PARCEL
            and record.seen < before
            and received(key) >= since
            and (info := lookup(record.sender_domain)) is not None
            and info.parser == "leroymerlin"
            and not self.is_ignored(record.sender_domain)
        ]
        return sorted(keys, key=received, reverse=True)

    def _makes_parcel(
        self, result: ParseResult, record: MessageRecord, now: datetime
    ) -> bool:
        """Return True when an e-mail read late may add a parcel of its own.

        Only current news does: an expected day not yet past or, without one,
        an e-mail of the last days. Older news only joins its parcel, so that
        a parcel delivered long ago doesn't come back as late.
        """
        etas = [shipment.eta for shipment in result.shipments if shipment.eta]
        if etas:
            today = dt_util.now(self.tz).date()
            return any(eta.end >= today for eta in etas)
        return now - (record.received or record.seen) <= UNTRACKED_GRACE

    async def _async_leroymerlin_mailing_check(self, before: datetime) -> None:
        """Read Leroy Merlin's e-mails taken for no parcel again, once.

        Releases before 0.1.25 took every e-mail from mailing.leroymerlin.pt
        for a newsletter, orders and deliveries too.
        """
        keys = self._leroymerlin_mailing_keys(before, dt_util.utcnow())
        counts = await self._async_reread_not_parcel(
            keys, LEROYMERLIN_MAILING_CHECK_MAX, LEROYMERLIN_MAILING_CHECK_KEY
        )
        _LOGGER.debug("Leroy Merlin's e-mails read again: %s", counts)

    def _survey_check_keys(
        self, since: datetime, before: datetime, now: datetime
    ) -> list[str]:
        """Return the e-mails an earlier release took for no parcel, newest first.

        Those of the last 30 days that it first read, from ``since``, when it
        started, until ``before``, when it was updated. Senders the user
        ignores never count.
        """
        data = self.data
        window = now - SURVEY_CHECK_WINDOW

        def received(key: str) -> tuple[datetime, str]:
            record = data.messages[key]
            return record.received or record.seen, key

        keys = [
            key
            for key, record in data.messages.items()
            if record.state is MessageState.NOT_PARCEL
            and since <= record.seen < before
            and (record.received or record.seen) >= window
            and not is_unread_key(key)
            and not self.is_ignored(record.sender_domain)
        ]
        return sorted(keys, key=received, reverse=True)

    async def _async_survey_check(
        self, since: datetime, before: datetime, check_key: str = SURVEY_CHECK_KEY
    ) -> None:
        """Read the e-mails an earlier release took for no parcel again, once.

        0.1.27 knew surveys and review requests by a fixed list of subject
        phrases, so it also dropped deliveries whose subject asks for a
        review. 0.1.28 took deliveries whose text also asked for a rating for
        surveys: what it took for no parcel is read again under
        ``SURVEY_RECHECK_KEY``.
        """
        keys = self._survey_check_keys(since, before, dt_util.utcnow())
        counts = await self._async_reread_not_parcel(keys, SURVEY_CHECK_MAX, check_key)
        _LOGGER.debug(
            "E-mails taken for surveys read again (%s): %s", check_key, counts
        )

    async def _async_reread_not_parcel(
        self, keys: list[str], limit: int, check_key: str
    ) -> dict[str, int]:
        """Read e-mails taken for no parcel again; record what was found.

        At most ``limit`` of ``keys``, newest first. Each e-mail is downloaded
        and read again by the parsers, never the AI: what they can't read
        goes to review. Current news adds its parcel and older news only
        joins the parcel it's about, without reopening a parcel that was put
        away. Nothing changes when the e-mail changed state while it was
        read. The counts are stored under ``check_key``, and returned.
        """
        data = self.data
        counts = dict.fromkeys(
            ("read", "applied", "review", "old", "kept", "gone", "failed"), 0
        )
        counts["skipped"] = max(0, len(keys) - limit)
        readings: list[
            tuple[
                MessageRecord, MailMessage, MailboxRuntime, SenderVerdict, ParseResult
            ]
        ] = []
        for key in keys[:limit]:
            if (record := data.messages.get(key)) is None:
                continue
            fetched = await self.async_refetch(record)
            message, mailbox = fetched.message, fetched.mailbox
            if message is None or mailbox is None:
                counts["gone" if fetched.gone else "failed"] += 1
                continue
            if (read := await self.async_read(message)) is None:
                counts["failed"] += 1
                continue
            counts["read"] += 1
            readings.append((record, message, mailbox, *read))
        now = dt_util.utcnow()
        # Current news first, so that older news finds the parcel it's about;
        # each in the order the e-mails came.
        decisions = sorted(
            (
                (self._makes_parcel(reading[4], reading[0], now), reading)
                for reading in readings
            ),
            key=lambda decision: (
                not decision[0],
                decision[1][0].received or decision[1][0].seen,
                decision[1][0].hash,
            ),
        )
        for current, (record, message, mailbox, verdict, result) in decisions:
            key = record.hash
            if (
                data.messages.get(key) is not record
                or record.state is not MessageState.NOT_PARCEL
            ):
                counts["kept"] += 1
                continue
            if not current and is_confident(result):
                result = replace(
                    result,
                    shipments=[
                        replace(shipment, attach_only=True)
                        for shipment in result.shipments
                    ]
                    or [ParsedShipment(attach_only=True)],
                )
            self._decide(
                message,
                verdict,
                result,
                record,
                mailbox=mailbox.entry_id,
                owner=record.owners[0] if record.owners else mailbox.owner,
                first_sync=False,
                now=dt_util.utcnow(),
                reread=True,
                use_ai=False,
                keep_closed=True,
            )
            if record.state is MessageState.APPLIED:
                counts["applied" if message_outputs(data, key) else "old"] += 1
            elif record.state is MessageState.REVIEW:
                counts["review"] += 1
            else:
                counts["kept"] += 1
        check = data.engine.setdefault(check_key, {})
        check["done"] = dt_to_str(dt_util.utcnow())
        check["counts"] = counts
        if counts["applied"] or counts["review"] or counts["old"]:
            self.async_changed()
        else:
            self.async_schedule_save()
        return counts

    def _topic_check_keys(self, before: datetime) -> list[str]:
        """Return the e-mails waiting in review since before ``before``.

        Newest first, and only those that added nothing yet: what an earlier
        release applied stays as it was.
        """
        data = self.data
        keys = {
            item.message
            for item in data.review.values()
            if item.created < before
            and not is_unread_key(item.message)
            and (record := data.messages.get(item.message)) is not None
            and record.state is MessageState.REVIEW
        }

        def received(key: str) -> tuple[datetime, str]:
            record = data.messages[key]
            return record.received or record.seen, key

        return sorted(keys, key=received, reverse=True)

    async def _async_topic_check(
        self, before: datetime, check_key: str = TOPIC_CHECK_KEY
    ) -> None:
        """Read the e-mails waiting in review again, once.

        Releases before 0.1.27 took surveys, review requests, carriers'
        receipts and invoices for shipping news, and 0.1.27 knew surveys by a
        fixed list of subject phrases: once its own check read them, they're
        read again under ``TOPIC_RECHECK_KEY``. Each e-mail is downloaded and
        read again by the parsers, never the AI: those they now know as no
        parcel news leave the list. The others wait there as they were, and
        nothing changes when the e-mail changed state while it was read. A
        Shopify store's e-mails are marked as a store's: earlier releases
        didn't keep it.
        """
        data = self.data
        keys = self._topic_check_keys(before)
        counts = dict.fromkeys(("read", "settled", "kept", "gone", "failed"), 0)
        counts["skipped"] = max(0, len(keys) - TOPIC_CHECK_MAX)
        marked = False
        for key in keys[:TOPIC_CHECK_MAX]:
            if (record := data.messages.get(key)) is None:
                continue
            fetched = await self.async_refetch(record)
            message, mailbox = fetched.message, fetched.mailbox
            if message is None or mailbox is None:
                counts["gone" if fetched.gone else "failed"] += 1
                continue
            if (read := await self.async_read(message)) is None:
                counts["failed"] += 1
                continue
            counts["read"] += 1
            verdict, result = read
            if verdict.shopify_signed:
                for item in data.review.values():
                    if item.message == key and not item.shopify_store:
                        item.shopify_store = marked = True
            if (
                data.messages.get(key) is not record
                or record.state is not MessageState.REVIEW
                or result.kind is not MailKind.NOT_PARCEL
                or result.confidence < CONFIDENCE_APPLY
            ):
                counts["kept"] += 1
                continue
            self._decide(
                message,
                verdict,
                result,
                record,
                mailbox=mailbox.entry_id,
                owner=record.owners[0] if record.owners else mailbox.owner,
                first_sync=False,
                now=dt_util.utcnow(),
                reread=True,
                use_ai=False,
            )
            counts["settled"] += 1
        check = data.engine.setdefault(check_key, {})
        check["done"] = dt_to_str(dt_util.utcnow())
        check["counts"] = counts
        if counts["settled"] or marked:
            self.async_changed()
        else:
            self.async_schedule_save()
        _LOGGER.debug("E-mails in review read again (%s): %s", check_key, counts)

    def _amazon_check_messages(self, before: datetime, now: datetime) -> list[str]:
        """Return Amazon's e-mails of the last 30 days read before ``before``.

        Newest first. Senders the user ignores never count.
        """
        data = self.data
        since = now - AMAZON_AI_CHECK_WINDOW

        def received(key: str) -> datetime:
            record = data.messages[key]
            return record.received or record.seen

        keys = [
            key
            for key, record in data.messages.items()
            if record.seen < before
            and received(key) >= since
            and (info := lookup(record.sender_domain)) is not None
            and info.parser == "amazon"
            and not self.is_ignored(record.sender_domain)
        ]
        return sorted(keys, key=received, reverse=True)

    def _amazon_ai_reading(self, record: MessageRecord) -> str | None:
        """Return how the local AI left an e-mail, or None if it didn't.

        "applied" when only the AI added it to parcels, unconfirmed; "review"
        when it waits in review; "filtered" when the AI took it for no
        parcel; "queued" when it waits for the AI. None as well when the user
        asked the AI to read it, or removed it from Parcels.
        """
        data = self.data
        key = record.hash
        queued = [entry for entry in self.ai.queue if entry.get("hash") == key]
        if any(entry.get("forced") for entry in queued):
            return None
        if record.state is MessageState.APPLIED:
            return "applied" if self._ai_only(key) else None
        if record.state is MessageState.REVIEW:
            waiting = any(item.message == key for item in data.review.values())
            return "review" if waiting else None
        if record.state is MessageState.FILTERED:
            rejected = any(
                entry.message == key and not entry.removed
                for entry in data.filtered.values()
            )
            return "filtered" if rejected else None
        if record.state is MessageState.QUEUED:
            return "queued" if queued else None
        return None

    def _amazon_ai_check_keys(self, before: datetime, now: datetime) -> list[str]:
        """Return Amazon's e-mails that the local AI read, newest first.

        Those of the last 30 days that an earlier release, before ``before``,
        left to the AI or to review. Senders the user ignores never count.
        """
        messages = self.data.messages
        return [
            key
            for key in self._amazon_check_messages(before, now)
            if self._amazon_ai_reading(messages[key]) is not None
        ]

    async def _async_amazon_ai_check(self, before: datetime) -> None:
        """Read Amazon's e-mails that the local AI read again, once after the update.

        Releases before 0.1.16 couldn't read Amazon's Portuguese order
        confirmations, so the local AI read them, or they waited in review.
        Each e-mail is downloaded and read again by the parsers, never the
        AI. Where they read it with confidence, their reading replaces the
        AI's, without reopening a parcel that was put away; what the user
        set, merged or split stays, and so does a parcel only the AI saw
        once the user edited it. Nothing changes when the e-mail changed
        state while it was read.
        """
        data = self.data
        keys = self._amazon_ai_check_keys(before, dt_util.utcnow())
        counts = dict.fromkeys(("read", "applied", "kept", "gone", "failed"), 0)
        counts["skipped"] = max(0, len(keys) - AMAZON_AI_CHECK_MAX)
        for key in keys[:AMAZON_AI_CHECK_MAX]:
            if (record := data.messages.get(key)) is None:
                continue
            fetched = await self.async_refetch(record)
            if (message := fetched.message) is None or fetched.mailbox is None:
                counts["gone" if fetched.gone else "failed"] += 1
                continue
            if (read := await self.async_read(message)) is None:
                counts["failed"] += 1
                continue
            counts["read"] += 1
            verdict, result = read
            reading = (
                self._amazon_ai_reading(record)
                if data.messages.get(key) is record
                else None
            )
            if reading is None or not verdict.verified or not is_confident(result):
                counts["kept"] += 1
                continue
            now = dt_util.utcnow()
            org = organizational_domain(message.sender_domain)
            if reading != "applied":
                self.clear_outputs(key, now)
            self.apply_result(
                result,
                record,
                source=Source.PARSER,
                time=self.message_time(message, now),
                label=org,
                now=now,
                keep_closed=True,
                links=message.links,
            )
            # What only the AI read in the e-mail goes, but not a parcel that
            # the user edited.
            for parcel in list(data.parcels.values()):
                stale = {
                    origin.id
                    for origin in parcel.origins.values()
                    if origin.message == key
                    and origin.source is Source.AI
                    and not origin.id.endswith(FILL_ORIGIN_SUFFIX)
                }
                if stale and set(parcel.origins) - stale != {
                    manual_origin_id(parcel.id)
                }:
                    remove_origins(data, parcel, stale, now)
            self.ai.drop(key)
            self._clear_unparsed(org)
            counts["applied"] += 1
        check = data.engine.setdefault(AMAZON_AI_CHECK_KEY, {})
        check["done"] = dt_to_str(dt_util.utcnow())
        check["counts"] = counts
        if counts["applied"]:
            self.async_changed()
        else:
            self.async_schedule_save()

    def _amazon_accepted(self, record: MessageRecord) -> bool:
        """Return True when only a local AI answer the user accepted added an e-mail.

        Not when the user asked the AI to read the e-mail again.
        """
        key = record.hash
        return (
            record.state is MessageState.APPLIED
            and not any(
                entry.get("forced")
                for entry in self.ai.queue
                if entry.get("hash") == key
            )
            and self._ai_accepted(key)
        )

    async def _async_amazon_accepted_check(self, before: datetime) -> None:
        """Read again Amazon's e-mails whose AI answer the user accepted, once.

        Releases before 0.1.16 couldn't read Amazon's Portuguese order
        confirmations, so the local AI read them, and where it only suggested,
        the user accepted its answers in review: on its way, for an order.
        Accepting meant that the e-mail was about the user's parcel, not that
        it shipped. Each such e-mail is downloaded and read again by the
        parsers, never the AI. Where they read an order with confidence, their
        reading replaces the AI's and stays confirmed, without reopening a
        parcel that was put away; what the user set, merged or split stays.
        Not where what the e-mail added names a tracking number or a
        shipment, which the parsers don't read in an order's e-mail. Nothing
        changes when the e-mail changed state while it was read.

        Then Amazon's cancellations that were taken for partial ones cancel
        their parcel, where nothing but the order's e-mail says it shipped:
        see restore_cancellations().
        """
        data = self.data
        messages = self._amazon_check_messages(before, dt_util.utcnow())
        keys = [key for key in messages if self._amazon_accepted(data.messages[key])]
        counts = dict.fromkeys(("read", "applied", "kept", "gone", "failed"), 0)
        counts["skipped"] = max(0, len(keys) - AMAZON_AI_CHECK_MAX)
        for key in keys[:AMAZON_AI_CHECK_MAX]:
            if (record := data.messages.get(key)) is None:
                continue
            fetched = await self.async_refetch(record)
            if (message := fetched.message) is None or fetched.mailbox is None:
                counts["gone" if fetched.gone else "failed"] += 1
                continue
            if (read := await self.async_read(message)) is None:
                counts["failed"] += 1
                continue
            counts["read"] += 1
            verdict, result = read
            if (
                data.messages.get(key) is not record
                or not self._amazon_accepted(record)
                or not verdict.verified
                or not is_confident(result)
                or result.kind is not MailKind.ORDER
                or any(
                    origin.tracking_number or origin.amazon_shipment_id
                    for parcel in data.parcels.values()
                    for origin in parcel.origins.values()
                    if origin.message == key
                )
            ):
                counts["kept"] += 1
                continue
            now = dt_util.utcnow()
            org = organizational_domain(message.sender_domain)
            # Without a tracking number the answer added a single origin, and
            # the parsers' reading replaces it where it is: merges and splits
            # stay.
            self.apply_result(
                result,
                record,
                source=Source.PARSER,
                time=self.message_time(message, now),
                label=org,
                now=now,
                confirmed=True,
                keep_closed=True,
                links=message.links,
            )
            self.ai.drop(key)
            self._clear_unparsed(org)
            counts["applied"] += 1
        now = dt_util.utcnow()
        cancellations = restore_cancellations(
            data, set(self._amazon_check_messages(before, now)), now
        )
        check = data.engine.setdefault(AMAZON_ACCEPTED_CHECK_KEY, {})
        check["done"] = dt_to_str(now)
        check["counts"] = counts
        check["cancellations"] = cancellations
        if counts["applied"] or cancellations:
            self.async_changed()
        else:
            self.async_schedule_save()

    def _returns_check_keys(self, before: datetime, now: datetime) -> list[str]:
        """Return the e-mails for the returns check, in the order to read them.

        First those an earlier release added to parcels as sent back; then,
        from known or trusted senders and of the last 30 days, those it set
        aside. E-mails that failed to download count from any sender; senders
        the user ignores never count. Newest first; only e-mails read before
        ``before``.
        """
        data = self.data
        messages = data.messages
        returned: set[str] = set()
        for parcel in data.parcels.values():
            returned.update(
                origin.message
                for event in parcel.events
                if (
                    event.kind is MailKind.RETURN
                    or event.status is ParcelStatus.RETURNED
                )
                and event.origin is not None
                and (origin := parcel.origins.get(event.origin)) is not None
                and origin.message
            )
        trusted = {organizational_domain(d) for d in data.trusted_domains()}
        since = now - RETURNS_CHECK_WINDOW

        def received(key: str) -> datetime:
            record = messages[key]
            return record.received or record.seen

        first = [
            key
            for key in returned
            if (record := messages.get(key)) is not None
            and record.seen < before
            and not self.is_ignored(record.sender_domain)
        ]
        second = [
            key
            for key, record in messages.items()
            if key not in returned
            and record.state in SET_ASIDE
            and record.seen < before
            and (record.received or record.seen) >= since
            and not self.is_ignored(record.sender_domain)
            and (
                record.state is MessageState.FAILED
                or lookup(record.sender_domain) is not None
                or organizational_domain(record.sender_domain) in trusted
            )
        ]
        return [
            *sorted(first, key=received, reverse=True),
            *sorted(second, key=received, reverse=True),
        ]

    async def _async_returns_check(self, before: datetime) -> None:
        """Check once, after the update, what an earlier release read.

        An earlier release couldn't tell refunds and customer returns apart
        from parcels sent back, and set some return e-mails aside. Each
        e-mail is downloaded and read again by the parsers, never the AI: a
        refund is dropped wherever it went, and a customer return from a
        verified sender becomes a return. Anything else stays as it was, even
        if the user cleared it: those are only read again here, once. E-mails
        that failed to download are decided as new ones.
        """
        data = self.data
        keys = self._returns_check_keys(before, dt_util.utcnow())
        counts = dict.fromkeys(
            ("read", "refunds", "returns", "decided", "gone", "failed"), 0
        )
        counts["skipped"] = max(0, len(keys) - RETURNS_CHECK_MAX)
        for key in keys[:RETURNS_CHECK_MAX]:
            if (record := data.messages.get(key)) is None:
                continue
            state = record.state
            fetched = await self.async_refetch(record)
            if fetched.message is None or fetched.mailbox is None:
                counts["gone" if fetched.gone else "failed"] += 1
                continue
            if (read := await self.async_read(fetched.message)) is None:
                counts["failed"] += 1
                continue
            counts["read"] += 1
            outcome = self._recheck(
                record, state, fetched.message, fetched.mailbox, *read
            )
            if outcome is not None:
                counts[outcome] += 1
        check = data.engine.setdefault(RETURNS_CHECK_KEY, {})
        check["done"] = dt_to_str(dt_util.utcnow())
        check["counts"] = counts
        self.async_changed()
        _LOGGER.info(
            "Parcels read %d e-mails again: %d refunds dropped, %d returns found",
            counts["read"],
            counts["refunds"],
            counts["returns"],
        )

    def _recheck(
        self,
        record: MessageRecord,
        state: MessageState,
        message: MailMessage,
        mailbox: MailboxRuntime,
        verdict: SenderVerdict,
        result: ParseResult,
    ) -> str | None:
        """Decide anew on an e-mail for the returns check; return what changed.

        Nothing changes when the e-mail changed state while it was read.
        """
        key = record.hash
        if self.data.messages.get(key) is not record or record.state is not state:
            return None
        now = dt_util.utcnow()
        if state is MessageState.FAILED:
            # Never read: decided as a new e-mail, for everyone who has it,
            # with the AI only for recent ones, as on a first sync.
            record.state = MessageState.IGNORED
            record.attempts = 0
            record.retry_at = None
            self._decide(
                message,
                verdict,
                result,
                record,
                mailbox=mailbox.entry_id,
                owner=mailbox.owner,
                first_sync=True,
                now=now,
            )
            return "decided"
        if is_refund(result) and result.confidence >= CONFIDENCE_APPLY:
            if state is MessageState.NOT_PARCEL:
                return None
            self.clear_outputs(key, now)
            self.drop_refund(record)
            return "refunds"
        if (
            result.kind is MailKind.CUSTOMER_RETURN
            and verdict.verified
            and is_confident(result)
        ):
            self.clear_outputs(key, now)
            self.apply_result(
                result,
                record,
                source=Source.PARSER,
                time=self.message_time(message, now),
                label=organizational_domain(message.sender_domain),
                now=now,
            )
            return "returns"
        return None

    async def _async_rejected_check(
        self, rejected: Callable[[ReviewItem], bool], sender: str
    ) -> None:
        """Read e-mails rejected under review again, once after the update.

        ``rejected`` picks the e-mails a new parser reads. An e-mail the
        parsers now read is decided anew, without the local AI; the others
        stay under review as they were.
        """
        data = self.data
        items = [item for item in data.review.values() if rejected(item)]
        counts = {"read": 0, "kept": 0, "gone": 0, "failed": 0}
        for item in items:
            if (record := data.messages.get(item.message)) is None:
                continue
            fetched = await self.async_refetch(record)
            if fetched.message is None or fetched.mailbox is None:
                counts["gone" if fetched.gone else "failed"] += 1
                continue
            message, mailbox = fetched.message, fetched.mailbox
            if (read := await self.async_read(message)) is None:
                counts["failed"] += 1
                continue
            verdict, result = read
            if not is_confident(result):
                counts["kept"] += 1
                continue
            if data.review.get(item.id) is not item:
                # The user settled it meanwhile.
                continue
            now = dt_util.utcnow()
            self._decide(
                message,
                verdict,
                result,
                record,
                mailbox=mailbox.entry_id,
                owner=record.owners[0] if record.owners else mailbox.owner,
                first_sync=False,
                now=now,
                reread=True,
            )
            # What the parsers read isn't filled in or shadow-checked by the AI.
            self.ai.drop(record.hash)
            counts["read"] += 1
        if counts["read"]:
            self.async_changed()
        else:
            self.async_schedule_save()
        _LOGGER.debug("%s's rejected e-mails read again: %s", sender, counts)

    def clear_outputs(self, key: str, now: datetime) -> set[str]:
        """Undo everything an e-mail added: parcels, review and queue.

        What its parcels were stays on its record (see ParcelShell), so that
        a new reading goes back to them. Returns the IDs of the parcels that
        changed.
        """
        self._note_rereading(key)
        self._keep_shells(key)
        affected = remove_message(self.data, key, now)
        self._clear_lists(key)
        return affected

    def _note_rereading(self, key: str) -> None:
        """Note the deliveries that an e-mail's new reading may take back.

        As for ``undo_delivery``, taking one back is news however old the
        status the parcel goes back to: automations told of the delivery
        hear of it. A parcel that stays delivered fires nothing.
        """
        for parcel in self.data.parcels.values():
            if self._statuses.get(parcel.id) is ParcelStatus.DELIVERED and any(
                origin.message == key for origin in parcel.origins.values()
            ):
                self._taken_back.add(parcel.id)

    def _keep_shells(self, key: str) -> None:
        """Note what an e-mail's parcels are, before its news leaves them.

        When it's part of none, the shells noted before stay: they still say
        where it was, e.g. for a removed e-mail that is restored.
        """
        record = self.data.messages.get(key)
        if record is not None and (shells := message_shells(self.data, key)):
            record.shells = shells

    def _clear_lists(self, key: str) -> None:
        """Take an e-mail out of "Needs review", Filtered and the AI queue."""
        data = self.data
        for review_id in [k for k, r in data.review.items() if r.message == key]:
            del data.review[review_id]
        for filtered_id in [k for k, f in data.filtered.items() if f.message == key]:
            del data.filtered[filtered_id]
        self.ai.drop(key)

    # -- Parcel services --------------------------------------------------

    def parcel(self, parcel_id: str) -> Parcel:
        """Return a parcel, or raise a translated error."""
        if (parcel := self.data.parcels.get(parcel_id)) is None:
            raise validation_error("unknown_parcel")
        return parcel

    def _run[T](
        self,
        func: Callable[..., T],
        *args: Any,
        settle: Callable[[T], Iterable[str]] | None = None,
    ) -> T:
        """Run a change of the user's, then tell everyone of it.

        ``settle`` returns the parcels whose change isn't news (see
        :meth:`_settle`).
        """
        holders = self._told_holders()
        try:
            result = func(self.data, *args)
        except DedupError as err:
            raise validation_error(err.reason) from err
        except KeyError as err:
            raise validation_error("unknown_parcel") from err
        self._keep_told(holders, dt_util.utcnow())
        if settle is not None:
            self._settle(settle(result))
        self.async_changed()
        return result

    def _settle(self, parcel_ids: Iterable[str]) -> None:
        """Take what a merge by hand, or its Undo, made of parcels as told.

        A merge isn't news (#49): it fires no event or trigger, sends no
        alert, and devices get it quietly (see :meth:`placed_again`), as a
        new release's placements are.
        """
        settled: list[str] = []
        for pid in dict.fromkeys(parcel_ids):
            if (parcel := self.data.parcels.get(pid)) is None:
                continue
            state = parcel.state
            if not state.inferred:
                self._statuses[pid] = state.status
            self._etas[pid] = _eta_key(state.eta)
            self._asked[pid] = asked_at(state)
            if waiting(state):
                self._pickups[pid] = _Pickup(point_key(state.pickup_point), told=True)
            self._placed_again[pid] = state.news_status.value
            settled.append(pid)
        if self.alerts is not None and settled:
            self.alerts.settle(settled)

    def add_parcel(
        self,
        tracking_number: str,
        *,
        carrier: str | None = None,
        merchant: str | None = None,
        private: bool = False,
        owners: Sequence[str] = (),
        check: KeyCheck | None = None,
    ) -> str:
        """Add a parcel by tracking number; returns its ID (see ``add_by_number``)."""
        return self.add_by_number(
            tracking_number,
            carrier=carrier,
            merchant=merchant,
            private=private,
            owners=owners,
            check=check,
        ).parcel_id

    def add_by_number(
        self,
        tracking_number: str,
        *,
        carrier: str | None = None,
        merchant: str | None = None,
        private: bool = False,
        owners: Sequence[str] = (),
        check: KeyCheck | None = None,
    ) -> AddedParcel:
        """Add a parcel by tracking number (see ``add_by_hand``).

        ``owners`` are the people of who adds it, and ``check`` may refuse
        the keys it can join others by.
        """
        carrier = manual_carrier(tracking_number, carrier)
        number = manual_number(tracking_number, carrier)
        carrier = carrier or detect_carrier(number)
        if carrier is not None and carrier not in CARRIER_NAMES:
            raise validation_error("unknown_carrier")
        now = dt_util.utcnow()
        origin = Origin(
            id=f"man:{new_id('p')}",
            source=Source.MANUAL,
            time=now,
            carrier=carrier,
            tracking_number=number,
            merchant=(merchant or "").strip() or None,
            owners=tuple(owners),
            confirmed=True,
        )
        if (tracked := tracked_by_hand(self.data, origin)) is not None:
            # Nothing changes, so nothing is saved or told.
            return AddedParcel(tracked, already_tracked=True)
        event = ParcelEvent(
            time=now,
            source=Source.MANUAL,
            origin=origin.id,
            status=ParcelStatus.SHIPPED,
            kind=MailKind.SHIPPED,
        )
        return self._run(add_by_hand, origin, event, private, check, now)

    def update(
        self,
        parcel_id: str,
        changes: Mapping[str, Any],
        *,
        check: KeyCheck | None = None,
        marker: Iterable[str] = (),
    ) -> None:
        """Edit a parcel.

        ``check`` gets the keys the edit gives the parcel, and raises to refuse
        them. A tracking number the edit sets counts even if the parcel had it:
        any parcel with it joins. ``marker`` are the people of who edits it:
        made private without owners, it's theirs (#33).
        """
        parcel = self.parcel(parcel_id)
        remind = changes.get(RETURN_REMINDER)
        changes = {
            key: value for key, value in changes.items() if key != RETURN_REMINDER
        }
        carrier = changes.get("carrier")
        if carrier and carrier not in CARRIER_NAMES:
            raise validation_error("unknown_carrier")
        if changes.get("tracking_number"):
            value = str(changes["tracking_number"])
            given = carrier if "carrier" in changes else parcel.state.carrier
            carrier = manual_carrier(value, given)
            changes = {**changes, "tracking_number": manual_number(value, carrier)}
            if carrier and not given:
                changes["carrier"] = carrier
        now = dt_util.utcnow()
        if check is not None:
            check(self._edited_keys(parcel, changes, now))
        if remind is not None:
            set_return_reminder(self.data, parcel, bool(remind), now)
            if not changes:
                self.async_changed(reconcile=False)
                return
        self._run(update_parcel, parcel_id, dict(changes), now, tuple(marker))

    @staticmethod
    def _edited_keys(
        parcel: Parcel, changes: Mapping[str, Any], now: datetime
    ) -> set[JoinKey]:
        """Return the keys an edit gives a parcel, trying it on a copy."""
        edited = copy.deepcopy(parcel)
        try:
            update_parcel(
                ParcelsData(parcels={edited.id: edited}), edited.id, dict(changes), now
            )
        except DedupError as err:
            raise validation_error(err.reason) from err
        keys = join_keys(edited) - join_keys(parcel)
        if number := changes.get("tracking_number"):
            keys.add(("number", number_key_text(str(number))))
        return keys

    def merge(self, parcel_ids: Sequence[str]) -> str:
        """Merge parcels into the first one; returns its ID."""
        ids = list(dict.fromkeys(parcel_ids))
        if len(ids) < 2:
            raise validation_error("merge_needs_two")
        for parcel_id in ids:
            self.parcel(parcel_id)
        return self._run(
            merge_by_hand,
            ids[0],
            ids[1:],
            dt_util.utcnow(),
            settle=lambda parcel: (parcel.id,),
        ).id

    def split(self, parcel_id: str, origin_ids: Sequence[str]) -> str:
        """Move origins of a parcel to a new parcel; returns its ID.

        Exactly what one merge by hand brought leaves as that merge's Undo
        takes it out, quietly (#49 review 5).
        """
        parcel = self.parcel(parcel_id)
        if (
            is_hand_part(parcel, origin_ids)
            and (back := self.undo_merge(parcel_id, by_hand=True, origins=origin_ids))
            is not None
        ):
            return back
        return self._run(split_parcel, parcel_id, list(origin_ids), dt_util.utcnow()).id

    def undo_merge(
        self,
        parcel_id: str,
        *,
        by_hand: bool | None = None,
        origins: Sequence[str] | None = None,
    ) -> str | None:
        """Undo an automatic merge, or the merges made by hand (#49).

        Without ``by_hand``, the automatic merge if there's one, else those
        made by hand. With ``origins``, only the parcels merged in that hold
        them (#51). Returns the ID of the first parcel split off.
        """
        parcel = self.parcel(parcel_id)
        if by_hand is None:
            by_hand = parcel.auto_merged is None
        chosen = list(origins) if origins is not None else None
        if by_hand:
            if parcel.hand_merged is None:
                raise validation_error("nothing_to_undo")
            before = set(self.data.parcels)
            restored = self._run(
                undo_hand_merge,
                parcel_id,
                dt_util.utcnow(),
                chosen,
                settle=lambda _parcel: (parcel_id,),
            )
            self._undone_dateless.update(
                pid
                for pid, back in self.data.parcels.items()
                if pid not in before and back.state.eta is None
            )
        else:
            if parcel.auto_merged is None:
                raise validation_error("nothing_to_undo")
            restored = self._run(undo_auto_merge, parcel_id, dt_util.utcnow(), chosen)
        return restored.id if restored is not None else None

    def mark_delivered(self, parcel_id: str, at: datetime | None = None) -> None:
        """Mark a parcel delivered: now, or ``at``, as a doorbell's ring."""
        self.parcel(parcel_id)
        self._run(mark_delivered, parcel_id, dt_util.utcnow(), at)

    def undo_delivery(self, parcel_id: str) -> None:
        """Take back a delivery marked by hand, kept, inferred, or told only
        by a shop's news of its order.

        An inferred one isn't inferred again, and the shop's news doesn't
        close the package again. Automations told of the delivery hear of
        the status it goes back to, however old its news, and of the
        package's delivery when it comes (#56).
        """
        parcel = self.parcel(parcel_id)
        shop_said = [origin.id for origin in order_came_origins(parcel)]
        self._taken_back.add(parcel_id)
        try:
            self._run(undo_delivery, parcel_id, dt_util.utcnow())
        except Exception:
            self._taken_back.discard(parcel_id)
            raise
        self._forget_told(shop_said)

    # -- Merge suggestions ------------------------------------------------

    @property
    def suggestions(self) -> list[MergeSuggestion]:
        """Return the merge suggestions whose parcels are still there."""
        parcels = self.data.parcels
        return [
            item
            for item in self._suggestions.values()
            if item.parcel_id in parcels
            and any(candidate in parcels for candidate in item.candidates)
        ]

    def _suggestion(
        self, suggestion_id: str, candidate_id: str | None
    ) -> MergeSuggestion:
        item = self._suggestions.get(suggestion_id)
        if (
            item is None
            or item.parcel_id not in self.data.parcels
            or (candidate_id is not None and candidate_id not in item.candidates)
        ):
            raise validation_error("unknown_suggestion")
        return item

    def _drop_candidates(self, item: MergeSuggestion, candidates: set[str]) -> None:
        """Update a suggestion the user acted on, until the next reconcile."""
        left = tuple(c for c in item.candidates if c not in candidates)
        if left:
            self._suggestions[item.id] = replace(item, candidates=left)
        else:
            self._suggestions.pop(item.id, None)

    def accept_suggestion(self, suggestion_id: str, candidate_id: str) -> str:
        """Merge a suggested parcel; returns the merged parcel's ID."""
        item = self._suggestion(suggestion_id, candidate_id)
        merged = self._run(
            accept_suggestion,
            item.parcel_id,
            candidate_id,
            dt_util.utcnow(),
            item if box_question(item) else None,
            settle=lambda parcel: (parcel.id,),
        )
        if suggestion_id in self._suggestions:
            self._suggestions.pop(suggestion_id)
        return merged.id

    def dismiss_suggestion(
        self, suggestion_id: str, candidates: Collection[str] = ()
    ) -> None:
        """Keep some suggested parcels, or all of them, apart."""
        item = self._suggestion(suggestion_id, None)
        if not set(candidates) <= set(item.candidates):
            raise validation_error("unknown_suggestion")
        chosen = tuple(candidates) or item.candidates
        self._drop_candidates(item, set(chosen))
        self._run(dismiss_suggestion, item.parcel_id, chosen)

    def archive(self, parcel_id: str) -> None:
        """Archive a parcel."""
        self.parcel(parcel_id)
        self._run(archive_parcel, parcel_id, dt_util.utcnow())

    def answer_recipient(self, parcel_id: str, person_id: str, *, yes: bool) -> None:
        """Say whether a parcel is for a person (see recipients.py).

        Yes only for the person Parcels asks about; No for that person or
        the one it's for. A No is remembered, also against later e-mails.
        """
        parcel = self.parcel(parcel_id)
        state = parcel.state
        allowed = {state.recipient_question} | (set() if yes else {state.recipient})
        if person_id not in allowed - {None}:
            raise validation_error("not_asked")
        if yes:
            parcel.recipient_yes = person_id
            parcel.recipient_no = tuple(
                p for p in parcel.recipient_no if p != person_id
            )
        else:
            if parcel.recipient_yes == person_id:
                parcel.recipient_yes = None
            if person_id not in parcel.recipient_no:
                parcel.recipient_no = (*parcel.recipient_no, person_id)
        parcel.touch(dt_util.utcnow())
        self.async_changed()

    def recipient_counts(self) -> dict[str, int]:
        """Return how many parcels' recipients are known and how: counts only."""
        counts = dict.fromkeys(("automatic", "asked", "confirmed", "declined"), 0)
        for parcel in self.data.parcels.values():
            state = parcel.state
            if state.recipient is not None:
                counts["automatic" if state.recipient_automatic else "confirmed"] += 1
            if state.recipient_question is not None:
                counts["asked"] += 1
            if parcel.recipient_no:
                counts["declined"] += 1
        return counts

    def not_mine(self, parcel_id: str) -> None:
        """Archive a parcel that isn't for the home; news doesn't bring it back."""
        self.parcel(parcel_id)
        self._run(mark_not_mine, parcel_id, dt_util.utcnow())

    def unarchive(self, parcel_id: str) -> None:
        """Bring back an archived parcel, also one said not to be for the home."""
        self.parcel(parcel_id)
        self._run(unarchive_parcel, parcel_id, dt_util.utcnow())

    def remove_return(self, return_id: str) -> None:
        """Remove a customer return; its e-mails aren't read again.

        A delivery that only the return inferred goes with it.
        """
        if return_id not in self.data.returns:
            raise validation_error("unknown_return")
        entry = remove_return(self.data, return_id, dt_util.utcnow())
        for key in entry.origins:
            self._dismiss_message(key)
        self.async_changed()

    def mark_return_picked_up(self, return_id: str, picked_up: bool) -> None:
        """Mark a customer return picked up now, or take that back.

        Its Live Activity ends; taken back, it shows again on its day.
        """
        if return_id not in self.data.returns:
            raise validation_error("unknown_return")
        mark_return_picked_up(self.data, return_id, picked_up, dt_util.utcnow())
        self.async_changed()

    # -- Diagnostics ------------------------------------------------------

    def diagnostics(self) -> dict[str, Any]:
        """Return counts and states, without personal data."""
        data = self.data
        statuses: dict[str, int] = {}
        for parcel in data.parcels.values():
            key = "archived" if parcel.archived else parcel.state.status.value
            statuses[key] = statuses.get(key, 0) + 1
        messages: dict[str, int] = {}
        for record in data.messages.values():
            messages[record.state.value] = messages.get(record.state.value, 0) + 1
        return {
            "parcels": statuses,
            "orders": len(data.orders),
            "messages": messages,
            "review": len(data.review),
            "filtered": len(data.filtered),
            # What the last load skipped, or couldn't read, by section.
            "damaged": dict(sorted(data.damaged.items())),
            "senders": {
                "trusted": sum(1 for p in data.senders.values() if p.trusted),
                "ignored": sum(1 for p in data.senders.values() if p.ignored),
            },
            "mailboxes": {
                entry_id: {
                    "provider": mailbox.client.provider,
                    "synced": self.is_synced(entry_id),
                    "has_cursor": entry_id in data.cursors,
                }
                for entry_id, mailbox in self.mailboxes.items()
            },
            "unparsed_senders": sorted(data.engine.get("unparsed", {})),
            "merge_suggestions": len(self.suggestions),
            "inferred_deliveries": sum(
                1 for parcel in data.parcels.values() if parcel.state.inferred
            ),
            "auto_merged": sum(
                1 for parcel in data.parcels.values() if parcel.auto_merged
            ),
            "kept_apart": len(data.engine.get("kept_apart") or ()),
            "held_guesses": len(data.engine.get(HELD_GUESSES) or ()),
            "forgotten_before": data.engine.get(FORGOTTEN_KEY),
            "old_emails_skipped": self._old_skipped,
            "failed_emails": self._failed_emails(),
            "refunds_dropped": int(data.engine.get(REFUNDS_KEY) or 0),
            "returns_check": data.engine.get(RETURNS_CHECK_KEY),
            "paack_shop_check": data.engine.get(PAACK_SHOP_CHECK_KEY),
            "amazon_ai_check": data.engine.get(AMAZON_AI_CHECK_KEY),
            "amazon_accepted_check": data.engine.get(AMAZON_ACCEPTED_CHECK_KEY),
            "leroymerlin_mailing_check": data.engine.get(LEROYMERLIN_MAILING_CHECK_KEY),
            "topic_check": data.engine.get(TOPIC_CHECK_KEY),
            "topic_recheck": data.engine.get(TOPIC_RECHECK_KEY),
            "survey_check": data.engine.get(SURVEY_CHECK_KEY),
            "survey_recheck": data.engine.get(SURVEY_RECHECK_KEY),
            "recent_emails": self._recent_emails(dt_util.utcnow()),
            "working_days": self.workdays.source,
            "amazon_shipment_ids": amazon_shipment_id_counts(data, dt_util.utcnow()),
            "amazon_links": data.engine.get(AMAZON_LINKS_KEY),
            "order_fold": data.engine.get(ORDER_FOLD_KEY),
            "typed_join": data.engine.get(TYPED_JOIN_KEY),
            "relay_links": data.engine.get(RELAY_LINKS_KEY),
            "relay_ties": relay_tie_count(data),
            "release": data.engine.get(RELEASE_KEY),
            # Where reconciling last failed since the start, and how often.
            "reconcile_failed": self._reconcile_failed,
            "repair": data.engine.get(REPAIR_KEY),
            "amazon_carrier_repaired": data.engine.get(AMAZON_REPAIR_KEY),
            "placeholder_items_repaired": data.engine.get(PLACEHOLDER_REPAIR_KEY),
            "fragment_items_repaired": data.engine.get(FRAGMENT_REPAIR_KEY),
            "number_order_joined": data.engine.get(NUMBER_REPAIR_KEY),
            "ai_order_tracking_moved": data.engine.get(AI_ORDER_REPAIR_KEY),
            "carrier_numbers_joined": data.engine.get(CARRIER_NUMBER_REPAIR_KEY),
            "inferred_deliveries_taken_back": data.engine.get(INFERRED_REPAIR_KEY),
            "return_dates_dropped": data.engine.get(RETURN_REPAIR_KEY),
            "ai_sizes_dropped": data.engine.get(SIZE_REPAIR_KEY),
            "order_news_deliveries_kept": data.engine.get(ORDER_NEWS_REPAIR_KEY),
            "parcel_app_ordered_repaired": data.engine.get(ORDERED_REPAIR_KEY),
            # The months whose totals hold parcels retention forgot.
            "statistics_months": len(stored_months(data)),
            "owner_tools": dict(self.owner_counts),
            # Who parcels are for: counts only, never a name or a person.
            "recipients": self.recipient_counts(),
            "parcel_app_dates_repaired": data.engine.get(DATES_REPAIR_KEY),
            "seventeentrack_pickups_repaired": data.engine.get(PICKUPS_REPAIR_KEY),
            "seventeentrack_pickups_restored": data.engine.get(PICKUP_PLACES_KEY),
            "seventeentrack_pickups_reread": data.engine.get(PICKUPS_REREAD_KEY),
            "seventeentrack_timeless_repaired": data.engine.get(TIMELESS_REPAIR_KEY),
            "reconcile_waiting": len(self._syncing | self._more),
            "deliveries_told": len(self._told),
            # How the sender checks went for the newest e-mails under review:
            # the shop's domain and the servers that wrote the headers only.
            "sender_checks": [
                {
                    "sender": organizational_domain(item.sender_domain),
                    "reason": item.reason,
                    "checks": item.checks,
                }
                for item in sorted(
                    data.review.values(), key=lambda item: item.created, reverse=True
                )
                if item.checks is not None
            ][:MAX_SENDER_CHECKS],
            "ai": self.ai.diagnostics(),
        }

    def _failed_emails(self) -> dict[str, Any]:
        """Count the e-mails that failed: still tried, and given up on."""
        retrying = [
            record.retry_at
            for record in self.data.messages.values()
            if self._retrying(record) and record.retry_at is not None
        ]
        return {
            "retrying": len(retrying),
            "gave_up": len(self.gave_up_emails()),
            "next_retry": min(retrying).isoformat() if retrying else None,
        }

    def _recent_emails(self, now: datetime) -> dict[str, dict[str, dict[str, int]]]:
        """Count the e-mails of the last days by day, sender and state.

        Known senders and the domains the user trusts are named by their
        organisation; every other sender counts as "other". Newest day first.
        """
        data = self.data
        trusted = {organizational_domain(d) for d in data.trusted_domains()}
        since = now - timedelta(days=RECENT_DAYS)
        days: dict[str, dict[str, dict[str, int]]] = {}
        for record in data.messages.values():
            received = record.received or record.seen
            if received < since:
                continue
            org = organizational_domain(record.sender_domain)
            sender = (
                org if org and (lookup(org) is not None or org in trusted) else "other"
            )
            day = received.astimezone(self.tz).date().isoformat()
            states = days.setdefault(day, {}).setdefault(sender, {})
            states[record.state.value] = states.get(record.state.value, 0) + 1
        return {
            day: {sender: days[day][sender] for sender in sorted(days[day])}
            for day in sorted(days, reverse=True)
        }


def _owners(owner: str | None) -> tuple[str, ...]:
    return (owner,) if owner else ()


def _delivery_keys(parcel: Parcel) -> Iterator[tuple[str, datetime]]:
    """Yield the keys of the reports of a parcel's delivery, with their times.

    A report keeps its origin, and its event, wherever Parcels places it, and
    an e-mail or a carrier's record read again reports the same delivery.
    Each mark by hand is a delivery of its own: marking a parcel delivered
    again after taking it back is news. An e-mail's delivery the carrier's
    tracking took back reports none: the carrier's delivery is news. A
    shop's news of its order on a delivered package, which closed nothing
    (#39), reports that package's delivery: moved off it, it isn't news
    again.
    """
    held = parcel.state.held_deliveries
    delivered = parcel.state.status is ParcelStatus.DELIVERED
    for event in parcel.events:
        if event.status is not ParcelStatus.DELIVERED or event.inferred:
            continue
        origin = parcel.origins.get(event.origin) if event.origin else None
        if event.id in held and not (
            delivered and origin is not None and order_news(origin)
        ):
            continue
        if origin is not None and origin.source is not Source.MANUAL:
            yield f"origin:{origin.id}", event.time
        else:
            yield f"event:{event.id}", event.time


type _EtaKey = tuple[date, date, time | None, time | None] | None


def _eta_key(eta: Eta | None) -> _EtaKey:
    """Return what automations hear of an expected date and window."""
    if eta is None:
        return None
    return (eta.start, eta.end, eta.window_start, eta.window_end)


def _window_on_its_day(state: ParcelState, told: _EtaKey, key: _EtaKey) -> bool:
    """Return True when only the window changed, on a day the parcel was out
    for delivery: that news told the day, and its window.
    """
    if told is None or key is None or told[:2] != key[:2]:
        return False
    day = key[1]
    return any(
        entry.accepted
        and not entry.inferred
        and entry.status is ParcelStatus.OUT_FOR_DELIVERY
        and local_date(entry.time) == day
        for entry in state.timeline
    )


def _eta_payload(parcel: Parcel, previous: _EtaKey) -> dict[str, Any]:
    """Return a parcel's new expected date and window, and the ones told before."""
    eta = parcel.state.eta
    before = previous or (None, None, None, None)
    return {
        **event_payload(parcel),
        "window_start": time_to_str(eta.window_start) if eta else None,
        "window_end": time_to_str(eta.window_end) if eta else None,
        "previous_eta_start": before[0].isoformat() if before[0] else None,
        "previous_eta_end": before[1].isoformat() if before[1] else None,
        "previous_window_start": time_to_str(before[2]),
        "previous_window_end": time_to_str(before[3]),
    }
