"""Constants for the Parcels integration."""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum
from typing import Final

DOMAIN: Final = "parcels"
NAME: Final = "Parcels"
VERSION: Final = "0.7.3"

STORAGE_KEY: Final = "parcels"
STORAGE_VERSION: Final = 1
STORAGE_MINOR_VERSION: Final = 1

# Config entry data
CONF_ENTRY_TYPE: Final = "entry_type"
ENTRY_TYPE_HUB: Final = "hub"
ENTRY_TYPE_MAILBOX: Final = "mailbox"
HUB_UNIQUE_ID: Final = "hub"

CONF_PROVIDER: Final = "provider"
PROVIDER_MICROSOFT: Final = "microsoft"
PROVIDER_GOOGLE: Final = "google"
CONF_ADDRESS: Final = "address"

# Mailbox options
CONF_OWNER: Final = "owner"
CONF_FOLDERS: Final = "folders"
CONF_LOOKBACK_DAYS: Final = "lookback_days"
CONF_INTERVAL_MINUTES: Final = "interval_minutes"
DEFAULT_LOOKBACK_DAYS: Final = 30
DEFAULT_INTERVAL_MINUTES: Final = 5
MICROSOFT_FOLDERS: Final = ("inbox", "junkemail")
DEFAULT_MICROSOFT_FOLDERS: Final = ["inbox", "junkemail"]

# Hub options. Notified devices are the companion apps of the chosen people,
# found through each person's HA user, minus any excluded device.
CONF_NOTIFY_PERSONS: Final = "notify_persons"
CONF_EXCLUDED_DEVICES: Final = "excluded_devices"
CONF_START_TIME: Final = "start_time"
CONF_CUTOFF_TIME: Final = "cutoff_time"
CONF_COLLAPSE_THRESHOLD: Final = "collapse_threshold"
CONF_ITEM_NAMES: Final = "item_names_on_lock_screen"
CONF_PIN_ON_LOCK_SCREEN: Final = "pin_on_lock_screen"
CONF_SEVENTEENTRACK: Final = "seventeentrack"
CONF_TEST_MODE: Final = "test_mode"
CONF_TEST_DEVICE: Final = "test_device"
CONF_ARCHIVE_DAYS: Final = "archive_days"
CONF_PURGE_DAYS: Final = "purge_days"
CONF_AI_TASK: Final = "ai_task_entity"
CONF_AI_MODE: Final = "ai_mode"
# Trackers' texts in Home Assistant's language, by the AI task (see translate.py).
CONF_TRANSLATE_EVENTS: Final = "translate_events"
CONF_DASHBOARD_PATH: Final = "dashboard_path"
# The Parcel app (parcelapp.net): off while there's no API key.
CONF_PARCEL_APP_KEY: Final = "parcel_app_key"
CONF_PARCEL_APP_OWNER: Final = "parcel_app_owner"
CONF_PARCEL_APP_ADD: Final = "parcel_app_add"
CONF_PARCEL_APP_EVERYONE: Final = "parcel_app_everyone"
CONF_PARCEL_APP_DAILY: Final = "parcel_app_daily"
CONF_PARCEL_APP_POSTCODE: Final = "parcel_app_postcode"
CONF_PARCEL_APP_IMPORT: Final = "parcel_app_import"
# Phone alerts for parcels that need attention (see alerts.py): off by default.
CONF_ATTENTION_ALERTS: Final = "attention_alerts"
# Shops (names) and carriers (codes) whose parcels don't notify (see muting.py).
CONF_MUTED_SHOPS: Final = "muted_shops"
CONF_MUTED_CARRIERS: Final = "muted_carriers"
# A heads-up the evening before a delivery (see notices.py): off by default.
CONF_HEADS_UP: Final = "heads_up"
CONF_HEADS_UP_TIME: Final = "heads_up_time"
# Quiet hours for every notification but Live Activities (see
# interruptions.py): while unset, the cut-off to the start time.
CONF_QUIET_START: Final = "quiet_start"
CONF_QUIET_END: Final = "quiet_end"
# Statuses whose news doesn't notify (see muting.py).
CONF_MUTED_STATUSES: Final = "muted_statuses"
# What Home Assistant sees at the door, and the nobody-home alert (see
# doorstep.py): doorbell and camera event entities, binary sensors, and the
# people who count, everyone when none are chosen.
CONF_DOORBELLS: Final = "doorbells"
CONF_DOOR_SENSORS: Final = "door_sensors"
CONF_PACKAGE_CAMERAS: Final = "package_cameras"
CONF_NOBODY_HOME: Final = "nobody_home"
CONF_NOBODY_HOME_PERSONS: Final = "nobody_home_persons"
# Reminders of the last day to collect a parcel and to pay customs.
CONF_DEADLINE_REMINDERS: Final = "deadline_reminders"

DEFAULT_START_TIME: Final = "08:00:00"
DEFAULT_CUTOFF_TIME: Final = "22:00:00"
DEFAULT_COLLAPSE_THRESHOLD: Final = 3
DEFAULT_ARCHIVE_DAYS: Final = 14
DEFAULT_PURGE_DAYS: Final = 90
DEFAULT_DASHBOARD_PATH: Final = "/dashboard-parcels/week"
DEFAULT_SEVENTEENTRACK: Final = True
DEFAULT_ITEM_NAMES: Final = False
DEFAULT_PIN_ON_LOCK_SCREEN: Final = False
DEFAULT_ATTENTION_ALERTS: Final = False
DEFAULT_HEADS_UP: Final = False
DEFAULT_HEADS_UP_TIME: Final = "19:00:00"
DEFAULT_NOBODY_HOME: Final = False
DEFAULT_DEADLINE_REMINDERS: Final = True
DEFAULT_PARCEL_APP_ADD: Final = True
DEFAULT_PARCEL_APP_EVERYONE: Final = False
DEFAULT_PARCEL_APP_IMPORT: Final = True
# Parcel accepts 20 additions a day, failures included.
DEFAULT_PARCEL_APP_DAILY: Final = 10
MAX_PARCEL_APP_DAILY: Final = 20
MESSAGE_HASH_RETENTION: Final = timedelta(days=120)
FILTERED_RETENTION: Final = timedelta(days=14)
REVIEW_RETENTION: Final = timedelta(days=30)
# Parcels still open with no news for this long are archived as stale.
STALE_ARCHIVE: Final = timedelta(days=30)
# Parcels without a carrier tracking number are archived this long after
# their last expected day, when there's been no news since.
UNTRACKED_GRACE: Final = timedelta(days=7)


class AIMode(StrEnum):
    """How results of the local AI are used."""

    OFF = "off"
    SUGGEST = "suggest"
    AUTO = "auto"


DEFAULT_AI_MODE: Final = AIMode.SUGGEST

# AI limits
AI_TIMEOUT: Final = timedelta(minutes=5)
AI_RETRY_DELAY: Final = timedelta(minutes=30)
AI_DAILY_LIMIT: Final = 50
AI_FIRST_SYNC_DAYS: Final = 14
AI_SHADOW_DAILY_LIMIT: Final = 5
# Calls a day that fill in what a parser missed; "Check again" isn't counted.
AI_FILL_DAILY_LIMIT: Final = 20
AI_MAX_INPUT_CHARS: Final = 6000
# A batch of trackers' texts to translate: its own, shorter time limit, and
# at most this many batches a day (research-070-ai-stats-export.md, C).
TRANSLATE_TIMEOUT: Final = timedelta(seconds=120)
TRANSLATE_DAILY_LIMIT: Final = 30

# Confidence at or above which parser results are applied directly.
CONFIDENCE_APPLY: Final = 0.7


class ParcelStatus(StrEnum):
    """Canonical parcel statuses."""

    ORDERED = "ordered"
    SHIPPED = "shipped"
    IN_TRANSIT = "in_transit"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    ATTEMPTED = "attempted"
    EXCEPTION = "exception"
    READY_FOR_PICKUP = "ready_for_pickup"
    RETURNED = "returned"
    CANCELLED = "cancelled"


S = ParcelStatus

# Main progression; used for progress bars and for ordering.
STATUS_RANK: Final[dict[ParcelStatus, int]] = {
    S.ORDERED: 0,
    S.SHIPPED: 1,
    S.IN_TRANSIT: 2,
    S.EXCEPTION: 2,
    S.ATTEMPTED: 3,
    S.OUT_FOR_DELIVERY: 3,
    S.READY_FOR_PICKUP: 3,
    S.DELIVERED: 4,
    S.RETURNED: 4,
    S.CANCELLED: 4,
}

ALLOWED_TRANSITIONS: Final[dict[ParcelStatus, frozenset[ParcelStatus]]] = {
    S.ORDERED: frozenset(set(S) - {S.ORDERED}),
    S.SHIPPED: frozenset(
        {
            S.IN_TRANSIT,
            S.OUT_FOR_DELIVERY,
            S.DELIVERED,
            S.ATTEMPTED,
            S.EXCEPTION,
            S.READY_FOR_PICKUP,
            S.RETURNED,
            S.CANCELLED,
        }
    ),
    S.IN_TRANSIT: frozenset(
        {
            S.OUT_FOR_DELIVERY,
            S.DELIVERED,
            S.ATTEMPTED,
            S.EXCEPTION,
            S.READY_FOR_PICKUP,
            S.RETURNED,
            S.CANCELLED,
        }
    ),
    # Out for delivery and at a pickup point a parcel can still go back to
    # transit, or on to a new attempt: models.py lets only newer news do it.
    S.OUT_FOR_DELIVERY: frozenset(
        {
            S.DELIVERED,
            S.ATTEMPTED,
            S.EXCEPTION,
            S.READY_FOR_PICKUP,
            S.RETURNED,
            S.IN_TRANSIT,
        }
    ),
    S.ATTEMPTED: frozenset(
        {
            S.OUT_FOR_DELIVERY,
            S.IN_TRANSIT,
            S.DELIVERED,
            S.EXCEPTION,
            S.READY_FOR_PICKUP,
            S.RETURNED,
        }
    ),
    S.EXCEPTION: frozenset(
        {
            S.IN_TRANSIT,
            S.OUT_FOR_DELIVERY,
            S.DELIVERED,
            S.ATTEMPTED,
            S.READY_FOR_PICKUP,
            S.RETURNED,
            S.CANCELLED,
        }
    ),
    S.READY_FOR_PICKUP: frozenset(
        {
            S.DELIVERED,
            S.RETURNED,
            S.EXCEPTION,
            S.IN_TRANSIT,
            S.OUT_FOR_DELIVERY,
            S.ATTEMPTED,
        }
    ),
    S.DELIVERED: frozenset({S.RETURNED}),
    S.RETURNED: frozenset(),
    S.CANCELLED: frozenset(),
}

TERMINAL_STATUSES: Final = frozenset({S.DELIVERED, S.RETURNED, S.CANCELLED})
ACTIVE_STATUSES: Final = frozenset(set(S) - TERMINAL_STATUSES)


class MailKind(StrEnum):
    """What an e-mail is about, as classified by a parser or the AI."""

    ORDER = "order"
    SHIPPED = "shipped"
    IN_TRANSIT = "in_transit"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    ATTEMPTED = "attempted"
    READY_FOR_PICKUP = "ready_for_pickup"
    DELAYED = "delayed"
    CUSTOMS = "customs"
    RETURN = "return"
    CANCELLED = "cancelled"
    # Only a delivery PIN or pickup code for a parcel known by its number or
    # order: it's added to that parcel and never creates one.
    CODE = "code"
    # The buyer sends an item back (a carrier picks it up): it becomes a
    # return entry, never a parcel status. RETURN is a parcel going back to
    # its sender undelivered. Only the return classifier gives this kind.
    CUSTOMER_RETURN = "customer_return"
    NOT_PARCEL = "not_parcel"
    UNKNOWN = "unknown"


class LeftAt(StrEnum):
    """Where a delivered parcel was left: fixed categories, never details."""

    NEIGHBOUR = "neighbour"
    MAILBOX = "mailbox"
    DOOR = "door"
    RECEPTION = "reception"
    GARAGE = "garage"
    LOCKER = "locker"


# Status that a mail kind moves a parcel to. Delayed keeps the parcel in
# transit with a new ETA; customs holds are exceptions. A code doesn't change
# the status.
KIND_TO_STATUS: Final[dict[MailKind, ParcelStatus]] = {
    MailKind.ORDER: S.ORDERED,
    MailKind.SHIPPED: S.SHIPPED,
    MailKind.IN_TRANSIT: S.IN_TRANSIT,
    MailKind.OUT_FOR_DELIVERY: S.OUT_FOR_DELIVERY,
    MailKind.DELIVERED: S.DELIVERED,
    MailKind.ATTEMPTED: S.ATTEMPTED,
    MailKind.READY_FOR_PICKUP: S.READY_FOR_PICKUP,
    MailKind.DELAYED: S.IN_TRANSIT,
    MailKind.CUSTOMS: S.EXCEPTION,
    MailKind.RETURN: S.RETURNED,
    MailKind.CANCELLED: S.CANCELLED,
}

# Canonical carrier IDs and display names. The AI must answer with one of
# these IDs; anything else is rejected.
CARRIER_NAMES: Final[dict[str, str]] = {
    "amazon": "Amazon Logistics",
    "asendia": "Asendia",
    "bpost": "bpost",
    "brt": "BRT",
    "cainiao": "Cainiao",
    "chronopost": "Chronopost",
    "colissimo": "Colissimo",
    "correos": "Correos",
    "correos_express": "Correos Express",
    "ctt": "CTT",
    "ctt_expresso": "CTT Expresso",
    "deutsche_post": "Deutsche Post",
    "dhl": "DHL",
    "dpd": "DPD",
    "evri": "Evri",
    "fedex": "FedEx",
    "gls": "GLS",
    "hermes": "Hermes",
    "inpost": "InPost",
    "la_poste": "La Poste",
    "mondial_relay": "Mondial Relay",
    "mrw": "MRW",
    "nacex": "Nacex",
    "paack": "Paack",
    "postnl": "PostNL",
    "poste_italiane": "Poste Italiane",
    "royal_mail": "Royal Mail",
    "sda": "SDA",
    "seur": "SEUR",
    "tnt": "TNT",
    "ups": "UPS",
    "usps": "USPS",
    "vinted_go": "Vinted Go",
    "yunexpress": "YunExpress",
    "other": "Other",
}

# Events
EVENT_PARCEL_ADDED: Final = "parcels_parcel_added"
EVENT_STATUS_CHANGED: Final = "parcels_status_changed"
EVENT_DELIVERED: Final = "parcels_delivered"
EVENT_ETA_CHANGED: Final = "parcels_eta_changed"

# Dispatcher signals
SIGNAL_DATA_UPDATED: Final = "parcels_data_updated"
SIGNAL_MAILBOX_UPDATED: Final = "parcels_mailbox_updated_{}"
SIGNAL_AI_UPDATED: Final = "parcels_ai_updated"

# Persistent notification
PERSISTENT_NOTIFICATION_ID: Final = "parcels_today"

# Frontend
FRONTEND_URL_PATH: Final = "/parcels_static"
FRONTEND_SCRIPT: Final = "parcels-cards.js"

# Repairs issue IDs
ISSUE_AI_UNAVAILABLE: Final = "ai_unavailable"
ISSUE_AI_REFUSED: Final = "ai_task_refused"
ISSUE_PARSER_OUTDATED: Final = "parser_outdated_{}"
ISSUE_PARCEL_APP_KEY: Final = "parcel_app_key_refused"

# Why an e-mail is under "Needs review". Sender checks add their own reasons
# (not_aligned, no_auth_header, untrusted_authserv, multiple_auth_results).
REASON_UNKNOWN_SENDER: Final = "unknown_sender"
REASON_LOW_CONFIDENCE: Final = "low_confidence"
REASON_UNKNOWN_FORMAT: Final = "unknown_format"
REASON_RESTORED: Final = "restored"
REASON_AI_SUGGESTION: Final = "ai_suggestion"
REASON_AI_UNAVAILABLE: Final = "ai_unavailable"
REASON_AI_TIMEOUT: Final = "ai_timeout"
REASON_AI_REJECTED: Final = "ai_rejected"
# The local AI found details a parser missed in an e-mail it read.
REASON_AI_FILL: Final = "ai_fill"
# A carrier that says it never asks for payment online asked to pay (GLS):
# it may be a scam.
REASON_PAYMENT_REQUEST: Final = "payment_request"
# A shop's news that its order came, or went back, names no package while
# the order's packages with tracking numbers are all on their way: the user
# says which it's about (#39).
REASON_ORDER_NEWS: Final = "order_news"
