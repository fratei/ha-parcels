"""Deduplication: every parcel appears once.

A parcel is assembled from *origins* (see models.py). A new origin joins every
parcel it shares a key with, and those parcels merge into one, which makes
this an incremental union-find where each parcel is one set. The keys are:

* the tracking number together with the carrier. Carriers that hand parcels
  over to each other under the same number count as one family, and a
  Correos Express label number counts as its shipment number;
* the tracking number alone for international postal (S10) numbers, because
  the carrier changes at the border;
* the Amazon shipment ID. Paack's order IDs for Amazon parcels are not
  Amazon's shipment IDs, so they don't join them;
* the origin ID. It holds the hash of the e-mail's Message-ID, so the same
  e-mail found in two mailboxes is applied once.

Weaker links are used only when no key matches, and they never merge two
existing parcels:

* the same tracking number when one side doesn't know the carrier;
* a shipment reference that isn't a tracking number: the part of Paack's
  order ID before "_", or a shop's own shipment number. An e-mail with only
  the reference joins the parcel that has it. When several do, it joins the
  one without a tracking number, or the only open one (flagged); otherwise
  it gets a parcel of its own. A shipment's e-mail with a tracking number
  absorbs the parcel of its reference unless another tracked parcel has it;
* an order: a shipment absorbs the parcel without a tracking number that an
  order e-mail of the same order created. When the order has several, the
  one with the shipment's items;
* heuristics, which flag the parcel "auto-merged" so the user can undo them:
  the same long tracking number from carriers of different families, the
  order's only open parcel with the same items (or, for a "delivered" e-mail
  without items, the order's only open parcel), the package that news of
  the same order (sub-order) sent out for delivery with the same carrier,
  for the local AI's "delivered" that lists other items, or the same
  merchant with overlapping delivery dates when only one parcel fits.

News without a number that closes a package (delivered or returned) but
lists other items than the order's only open package, which nothing else
takes, gets a parcel of its own and a merge suggestion with that package.

After a sync, :func:`reconcile` looks at whole parcels again, because e-mails
arrive in any order and a shop's e-mail rarely names the carrier's number:

* parcels of one order that are the same package join: the same items, or a
  "delivered" e-mail without items and the order's only other parcel;
* a shop's single parcel without a tracking number joins the tracked
  shipments that the same sender domain announces within a few days;
* a parcel known only by a shipment reference joins the only tracked parcel
  with that reference. With several, the user gets merge suggestions;
* an Amazon shipment that the Parcel app tracks joins the carrier's package
  whose own events have the same minutes as Amazon's tracking: delivered,
  and one more, such as arriving at the carrier. Only when exactly one
  package agrees, and flagged; several shipments may join one package. When
  more agree, the user gets merge suggestions;
* a parcel without a tracking number joins the tracked parcel of the same
  merchant delivered on its date, when they are the only two that fit. When
  more fit, the user gets merge suggestions instead. A package whose
  delivery time Amazon's tracking contradicts never fits;
* a shop's parcel without a tracking number, known only from the shop's
  e-mails, joins the carrier's package without a shop when the shop relays
  its news: out for delivery and delivered, up to 4 hours after the
  carrier's own, on the same day. Two relays that lag alike join them,
  flagged, when each is the only one of its kind for the other that day;
  one relay, or more parcels that could be them, gives merge suggestions.

Item titles never link different orders, and titles that unrelated orders
share (a shop's recommendations read as items) don't count at all, nor do
placeholders such as "item 1".

When the Parcel app switches an Amazon delivery to the carrier's number, its
sync joins the carrier's delivery to the order's parcel, flagged (see
:func:`join_switched` and :func:`flag_switch`).

A guess never puts a private parcel together with an e-mail or a parcel of
someone who isn't one of its owners, who would then see it. The flagged joins
above, the order's package picked by its items and the Parcel app's switch
hold such a pair back instead, and the people who may see both parcels get a
merge suggestion (see :func:`hold_guess`). Keys, and the links that leave no
choice, still join, and the other side's owners then share the parcel.

:func:`infer_deliveries` then closes parcels without a tracking number whose
date has passed when the same merchant delivered another parcel then. Shops
pack several orders in one carrier parcel, so these are marked as inferred,
not merged.

:func:`boxes_of_day` tells delivery day which of the day's orders without a
carrier's number a carrier's package of the day may hold, so it counts
packages rather than records; :mod:`.riding` makes everything else count
them so too (#46). That is a guess, never a merge. Amazon's tracking
narrows it before the link: a shipment goes with the packages repeating its
times, not with a delivered package that the Parcel app showed while still
showing the shipment on its way, and once it came, only with a package that
came within minutes of it.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import (
    Callable,
    Collection,
    Iterable,
    Iterator,
    Mapping,
    Sequence,
)
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from functools import partial
import hashlib
from itertools import combinations
import re
from typing import Any

from homeassistant.util import dt as dt_util

from .ai.validate import (
    NOTE_CARRIER_UNPROVEN,
    NOTE_ITEM_FRAGMENT,
    NOTE_ITEM_PLACEHOLDER,
    NOTE_ITEM_SIZE_OR_LABEL,
    domain_carrier,
)
from .const import MailKind, ParcelStatus
from .models import (
    CARRIER_FAMILIES,
    FILL_ORIGIN_SUFFIX,
    PARCELAPP_PREFIX,
    TYPED_ORDER_MARK,
    AutoMerge,
    HandMerge,
    MergeSide,
    Order,
    Origin,
    Parcel,
    ParcelEvent,
    ParcelsData,
    ParcelShell,
    ParcelState,
    Source,
    carrier_like,
    carrier_named_numbers,
    check_codes,
    date_from_str,
    day_known,
    derive_state,
    dt_from_str,
    dt_to_str,
    home_events,
    is_carrier_mail,
    is_carrier_name,
    known_merchant_name,
    local_date,
    merchant_key,
    new_id,
    one_day,
    order_key,
    order_news,
    order_news_held,
    order_shape,
    plain_number,
    time_from_str,
)
from .parsers.base import Eta, shipment_base
from .parsers.carriers import brand_carriers
from .parsers.carriers._common import fold_text, phrase_regex
from .parsers.carriers._phrases import KIND_PHRASES, TRACKER_OUT_FOR_DELIVERY
from .parsers.items import (
    drop_fragments,
    is_placeholder_item,
    is_size_or_label,
    item_key,
    loose_same_key,
    same_key,
)
from .parsers.lang import fold
from .parsers.senders import (
    is_free_mail,
    lookup,
    organizational_domain,
    relays_carrier_mail,
    ships_with_many,
    tells_order_came,
)
from .parsers.tracking import (
    CARRIER_PATTERNS,
    PAACK_STEM_RE,
    amazon_logistics_number,
    check_digit_ok,
    detect_carrier,
    is_s10,
    normalize_tracking_number,
    number_key_text,
    paack_stem,
    proves_tracking_number,
    tracking_url,
    ups_check_digit_ok,
    validate_tracking_number,
)

REASON_SAME_MERCHANT_ETA = "same_merchant_eta"
# A shop's order and the package whose carrier names the shop (#54).
REASON_SAME_MERCHANT = "same_merchant"
REASON_SAME_NUMBER = "same_number"
REASON_SAME_MERCHANT_DAY = "same_merchant_day"
REASON_SAME_MERCHANT_DOMAIN = "same_merchant_domain"
REASON_SAME_ORDER = "same_order"
REASON_SAME_REFERENCE = "same_reference"
REASON_AMAZON_TRACKING = "amazon_tracking"
REASON_PARCEL_SWITCH = "parcel_switch"
REASON_RELAY = "relay"
# One order of a box's question was merged into it; others may be in it too.
REASON_BOX_MORE = "box_more"

# How far back reconcile() looks, and how soon after a shop's order e-mails
# its tracked shipments must follow to absorb the order's parcel.
RECONCILE_WINDOW = timedelta(days=30)
DOMAIN_ABSORB_WINDOW = timedelta(days=7)
# At most this many times a reconcile weighs an order's e-mails again after
# moving them or merging the order's parcels.
PLACE_ROUNDS = 4
# A delivery this many days around a parcel's dates counts for inference.
INFER_MARGIN = timedelta(days=1)
# An order a day late is still on its way: a delivery is inferred only once
# this many days after its last expected day have ended (#52).
INFER_AFTER = timedelta(days=1)
# How far back the diagnostics count Amazon's shipment IDs, and the kinds of
# Amazon e-mails that never link a shipment.
RECENT_AMAZON = timedelta(days=30)
_ORDER_STAGE = frozenset(
    {MailKind.ORDER, MailKind.CANCELLED, MailKind.RETURN, MailKind.CUSTOMER_RETURN}
)
# A shop's parcel up to this many days late, or due this many days later,
# could still be the package a carrier delivers: shops deliver early too.
LATE_DAYS = timedelta(days=14)
EARLY_DAYS = timedelta(days=7)
# Shorter parts of a seller's name ("SA", "PT") don't name a shop.
SELLER_KEY_MIN_LENGTH = 4
# An order delivered this long before or after a package wasn't in it.
BOX_DELIVERY_SLACK = timedelta(hours=3)
# An order Amazon's tracking says came may be in a package of the day only
# when the package came this close to it: a package that came at another time
# held other orders, and one Parcels never hears of may hold it (#46).
RIDE_CAME_GAP = timedelta(minutes=10)
# A shop ships an order before its carrier scans the package: an order whose
# shop said it shipped this long after a package was first seen moving isn't
# in it (#46 review, review 4). For what a package may hold, its day's names,
# the shorter one: a wrong name is a mix-up (#46 review 3).
SHIPPED_AFTER_SCAN = timedelta(hours=24)
RIDE_SHIPPED_AFTER_SCAN = timedelta(hours=6)
# A shop's order without a tracking number and the package whose carrier
# names the shop (#54): the package may be the order's when it was first seen
# moving up to SHOP_PAIR_DAYS after the shop said the order shipped, or else
# after the order's first news. They join by a guess when the shop said it
# shipped no later than SHIPPED_AFTER_SCAN after the package was first seen
# moving, and that was no later than SHOP_JOIN_DAYS after the shop said so.
# Otherwise the package is asked about once Parcels has known it for
# SHOP_ASK_AFTER.
SHOP_PAIR_DAYS = timedelta(days=14)
SHOP_JOIN_DAYS = timedelta(days=3)
SHOP_ASK_AFTER = timedelta(hours=24)
# Amazon sends the "Shipped" e-mails of everything in one package within this
# long of each other, and those of different packages further apart (#46
# review 4).
SENT_TOGETHER = timedelta(minutes=5)
# Amazon's tracking of a shipment repeats the scans of the carrier's package
# that holds it, to the minute. One of the package's own events agrees with
# one of Amazon's this little before or after it: Amazon gives minutes, and
# a carrier's e-mail leaves some seconds after its scan.
AGREE_BEFORE = timedelta(minutes=1)
AGREE_AFTER = timedelta(minutes=2)
# A package delivered this long before or after Amazon's tracking says the
# shipment came, or marked delivered by hand this long before, didn't hold it.
CONTRADICTION_GAP = timedelta(hours=2)
# Amazon's tracking's news of a shipment this long after a package came takes
# back a guess by the shop and the day: it can stamp "out for delivery"
# minutes after the delivery (#38 round 3).
GUESS_NEWS_AFTER = timedelta(minutes=30)
# The shop's "out for delivery" on a later day than a package came, and this
# long after it, takes back a guess: a delivery late at night and an e-mail
# just after midnight are one day's news (#38 round 3).
OUT_LATER_AFTER = timedelta(hours=6)
# Amazon's tracking shows a carrier's scan within this long. A shipment still
# not delivered when the Parcel app had shown news this long after a package
# came wasn't in that package: see boxes_of_day().
AMAZON_CATCH_UP = timedelta(hours=1)
# A shop that relays its carrier's news sends it up to this long after the
# carrier's own, on the same day, and its relays lag by about the same time:
# within this of each other. See _pair_by_relay().
RELAY_LAG_MAX = timedelta(hours=4)
RELAY_LAG_AGREE = timedelta(minutes=20)
# What doesn't come to the door on a day, and the orders that need the user.
_NOT_COMING = frozenset(
    {ParcelStatus.READY_FOR_PICKUP, ParcelStatus.RETURNED, ParcelStatus.CANCELLED}
)
_PROBLEMS = frozenset({ParcelStatus.ATTEMPTED, ParcelStatus.EXCEPTION})

# Engine-state keys: pairs of origins the user keeps apart, the version of
# the one-time repair of stored parcels, what its fourth step changed, how
# Amazon shipments were linked to carriers' packages (counts only), how
# many parcels of orders' late e-mails were folded into their order's parcel
# once (see fold_known_orders()), how many parcels typed under an order's
# number were joined to the order's once (see join_typed_parcels()), the
# guesses not made because a parcel was private (see hold_guess()), and how
# many shops' relayed news joined the carrier's package (counts only, see
# _pair_by_relay()).
KEPT_APART = "kept_apart"
# Orders an Undo took out of a box: the box's and the order's origin IDs, as
# KEPT_APART, the order's parcel and what it showed then (#48, #38 round 2).
UNDONE_FROM_BOX = "undone_from_box"
HELD_GUESSES = "held_guesses"
REPAIR_KEY = "repair"
# 7 was an unreleased candidate's: stores it wrote must run 8's steps too.
REPAIR_VERSION = 10
AMAZON_REPAIR_KEY = "amazon_carrier_repaired"
PLACEHOLDER_REPAIR_KEY = "placeholder_items_repaired"
FRAGMENT_REPAIR_KEY = "fragment_items_repaired"
AMAZON_LINKS_KEY = "amazon_links"
NUMBER_REPAIR_KEY = "number_order_joined"
AI_ORDER_REPAIR_KEY = "ai_order_tracking_moved"
CARRIER_NUMBER_REPAIR_KEY = "carrier_numbers_joined"
INFERRED_REPAIR_KEY = "inferred_deliveries_taken_back"
RETURN_REPAIR_KEY = "return_dates_dropped"
ORDER_NEWS_REPAIR_KEY = "order_news_deliveries_kept"
# The boxes still asked about, after the user merged one of their orders
# into them: box ID -> {"candidates": [parcel IDs], "day": ISO date} (#45).
BOX_QUESTIONS_KEY = "box_questions"
SIZE_REPAIR_KEY = "ai_sizes_dropped"
ORDER_FOLD_KEY = "order_fold"
TYPED_JOIN_KEY = "typed_join"
RELAY_LINKS_KEY = "relay_links"
# Where a carrier is read from the parcel's or someone else's say-so: the
# local AI, the Parcel app and 17TRACK. Amazon is their carrier only with
# one of its numbers.
_SAID_SOURCES = frozenset({Source.AI, Source.PARCELAPP, Source.SEVENTEENTRACK})
# Before any stored news: the one-time repair looks at every parcel.
_EPOCH = datetime(2000, 1, 1, tzinfo=UTC)
# The id of a carrier's package an e-mail would make on its own, weighed
# before it is applied: new_id() never makes it.
_INCOMING = "incoming"

# Shorter numbers from carriers of different families are not linked.
LOOSE_MIN_LENGTH = 10

# Carriers that hand parcels over to each other under the same number.
_FAMILY: dict[str, str] = CARRIER_FAMILIES

UPDATABLE_FIELDS = (
    "merchant",
    "carrier",
    "tracking_number",
    "pickup_point",
    "pickup_code",
)
ETA_FIELDS = ("eta_start", "eta_end", "window_start", "window_end")


class DedupError(Exception):
    """A merge or split that can't be done; ``reason`` is a translation key."""

    def __init__(self, reason: str) -> None:
        """Store the reason."""
        super().__init__(reason)
        self.reason = reason


@dataclass(slots=True)
class Contribution:
    """What one source says about one parcel: an origin and its events."""

    origin: Origin
    events: list[ParcelEvent] = field(default_factory=list)
    private: bool = False
    order_placed: datetime | None = None
    # Only joins a parcel that exists, e.g. an e-mail with just a delivery code.
    attach_only: bool = False
    # Joins the parcel holding this origin ID, or nothing when no parcel does:
    # what the AI filled in for an e-mail goes with the e-mail's parser origin.
    # A Parcel app delivery joins the parcel its sync chose, and no other.
    anchor: str | None = None
    # An e-mail read again goes back to its parcel: ``parcel`` joins that
    # parcel, as if it held the origin; ``home`` is where it goes when no
    # number, shipment, order or reference tells otherwise.
    parcel: str | None = None
    home: str | None = None


@dataclass(frozen=True, slots=True)
class Applied:
    """Where a contribution ended up.

    ``parcel_id`` is None when nothing was recorded, e.g. a cancellation that
    names no order or shipment Parcels can tell.
    """

    parcel_id: str | None
    created: bool = False
    merged: tuple[str, ...] = ()
    auto_merged: str | None = None


@dataclass(frozen=True, slots=True)
class NumberKey:
    """A normalised tracking number with its carrier family (None if unknown)."""

    number: str
    family: str | None


def carrier_family(carrier: str | None) -> str | None:
    """Return the family of a carrier, or None when the carrier is unknown."""
    if not carrier or carrier == "other":
        return None
    return _FAMILY.get(carrier, carrier)


def manual_origin_id(parcel_id: str) -> str:
    """Return the ID of the origin that holds the user's edits of a parcel."""
    return f"man:{parcel_id}"


def origin_number(origin: Origin) -> NumberKey | None:
    """Return the tracking number of an origin with its carrier family."""
    if not origin.tracking_number:
        return None
    number = number_key_text(origin.tracking_number)
    if not number:
        return None
    return NumberKey(number, carrier_family(origin.carrier or detect_carrier(number)))


def _number_text(origin: Origin) -> str | None:
    """Return an origin's tracking number as compared, without its carrier."""
    key = origin_number(origin)
    return key.number if key is not None else None


def parcel_numbers(parcel: Parcel) -> set[NumberKey]:
    """Return every tracking number a parcel is known by.

    Besides the numbers of its origins this includes the current number with
    the current carrier, so a carrier the user corrected counts.
    """
    keys = {key for origin in parcel.origins.values() if (key := origin_number(origin))}
    state = parcel.state
    if state.tracking_number and (number := number_key_text(state.tracking_number)):
        keys.add(
            NumberKey(number, carrier_family(state.carrier or detect_carrier(number)))
        )
    return keys


def origin_order_keys(origin: Origin, fallback_merchant: str | None = None) -> set[str]:
    """Return the order keys of an origin."""
    merchant = origin.merchant or fallback_merchant
    return {
        key for number in origin.order_numbers if (key := order_key(merchant, number))
    }


def parcel_order_keys(parcel: Parcel) -> set[str]:
    """Return the keys of the orders a parcel belongs to."""
    merchant = parcel.state.merchant
    keys: set[str] = set()
    for origin in parcel.origins.values():
        keys |= origin_order_keys(origin, merchant)
    return keys


def order_parcels(
    data: ParcelsData, key: str, *, include_archived: bool = True, typed: bool = False
) -> list[Parcel]:
    """Return the parcels of an order.

    With ``typed``, also the ones whose number, typed by hand, may be the
    order's (see typed_order_key()).
    """
    return [
        parcel
        for parcel in data.parcels.values()
        if (include_archived or parcel.archived is None)
        and (
            key in parcel_order_keys(parcel)
            or (typed and typed_order_key(parcel) == key)
        )
    ]


def typed_order_key(parcel: Parcel) -> str | None:
    """Return the key of the order a number typed by hand may be, or None.

    See ParcelState.typed_number.
    """
    state = parcel.state
    if state.typed_number is None:
        return None
    return order_key(state.merchant, state.typed_number)


def shipment_parcels(data: ParcelsData, shipment: str) -> list[Parcel]:
    """Return the parcels of an Amazon shipment."""
    return [
        parcel
        for parcel in data.parcels.values()
        if shipment in parcel.state.amazon_shipment_ids
    ]


def box_parcels(data: ParcelsData, shipment: str) -> list[Parcel]:
    """Return the parcels of any box of an Amazon shipment (see shipment_key)."""
    return [
        parcel
        for parcel in data.parcels.values()
        if any(
            shipment_base(key) == shipment for key in parcel.state.amazon_shipment_ids
        )
    ]


def find_parcels_by_number(data: ParcelsData, number: str) -> list[Parcel]:
    """Return the parcels known by a tracking number, whatever the carrier."""
    wanted = number_key_text(number)
    return [
        parcel
        for parcel in data.parcels.values()
        if any(key.number == wanted for key in parcel_numbers(parcel))
    ]


def _paack_stem(origin: Origin) -> str | None:
    """Return the shipment a Paack e-mail names, as written.

    That's the part of its order ID before "_", or the reference it gives
    alone as the order number.
    """
    if carrier_family(origin.carrier) != "paack":
        return None
    if stem := paack_stem(origin.tracking_number):
        return stem
    reference = origin.reference
    return reference if reference and PAACK_STEM_RE.fullmatch(reference) else None


ReferenceKey = tuple[str, str]


def origin_reference_keys(
    origin: Origin, fallback_merchant: str | None = None
) -> set[ReferenceKey]:
    """Return the shipment references of an origin, each with its scope.

    Paack's references are Paack's; a shop's are the shop's, so an origin
    without a known merchant has none.
    """
    if stem := _paack_stem(origin):
        return {("paack", stem)}
    if not origin.reference:
        return set()
    scope = merchant_key(origin.merchant or fallback_merchant)
    return {(scope, origin.reference)} if scope else set()


def parcel_reference_keys(parcel: Parcel) -> set[ReferenceKey]:
    """Return the shipment references a parcel is known by."""
    state = parcel.state
    keys: set[ReferenceKey] = set()
    for origin in parcel.origins.values():
        keys |= origin_reference_keys(origin, state.merchant)
    if carrier_family(state.carrier) == "paack" and (
        stem := paack_stem(state.tracking_number)
    ):
        keys.add(("paack", stem))
    return keys


JoinKey = tuple[str, ...]


def join_keys(parcel: Parcel) -> set[JoinKey]:
    """Return the keys the deduplication can join a parcel to others by.

    Its tracking numbers, whatever the carrier, and what it gives as an order
    or a reference that another parcel may have as its tracking number (see
    :func:`orders_as_numbers`), shipment references, orders and Amazon
    shipments, and the order a number typed by hand may be.
    """
    keys: set[JoinKey] = {("number", key.number) for key in parcel_numbers(parcel)}
    keys.update(("number", number) for number in parcel_orders_as_numbers(parcel))
    keys.update(("reference", *key) for key in parcel_reference_keys(parcel))
    keys.update(("order", key) for key in parcel_order_keys(parcel))
    if typed := typed_order_key(parcel):
        keys.add(("order", typed))
    keys.update(("shipment", value) for value in parcel.state.amazon_shipment_ids)
    return keys


def _references_differ(first: set[ReferenceKey], second: set[ReferenceKey]) -> bool:
    """Return True when both sides have references in a scope and none match."""
    for scope in {key[0] for key in first} & {key[0] for key in second}:
        mine = {ref for key_scope, ref in first if key_scope == scope}
        if mine.isdisjoint(ref for key_scope, ref in second if key_scope == scope):
            return True
    return False


def _same_shipment(first: Origin, second: Origin) -> bool:
    """Return True when two origins are about the same box of an Amazon shipment.

    They give the same shipment key (case counts: the IDs are case-sensitive;
    see shipment_key), and not two tracking numbers: when e-mails don't tell
    a shipment's boxes apart, their numbers do.
    """
    if not (
        first.amazon_shipment_id
        and first.amazon_shipment_id == second.amazon_shipment_id
    ):
        return False
    key_a, key_b = origin_number(first), origin_number(second)
    return key_a is None or key_b is None or key_a.number == key_b.number


def _numbers_linked(first: Origin, second: Origin) -> bool:
    """Return True when two origins give the same tracking number, for one carrier."""
    key_a, key_b = origin_number(first), origin_number(second)
    if not key_a or not key_b or key_a.number != key_b.number:
        return False
    return (
        is_s10(key_a.number)
        or key_a.family is None
        or key_b.family is None
        or key_a.family == key_b.family
    )


def _origins_linked(first: Origin, second: Origin) -> bool:
    """Return True when two origins certainly describe the same parcel."""
    return _numbers_linked(first, second) or _same_shipment(first, second)


def _origins_numbers(origins: Iterable[Origin]) -> set[str]:
    return {key.number for origin in origins if (key := origin_number(origin))}


def _shipment_shared(moving: list[Origin], staying: list[Origin]) -> bool:
    """Return True when an e-mail about an Amazon shipment would join two sides.

    They share a shipment key, and their tracking numbers don't tell them
    apart: one side has none, or both have the same.
    """
    keys = {origin.amazon_shipment_id for origin in moving}
    if not any(
        origin.amazon_shipment_id and origin.amazon_shipment_id in keys
        for origin in staying
    ):
        return False
    mine, theirs = _origins_numbers(moving), _origins_numbers(staying)
    return not mine or not theirs or bool(mine & theirs)


def _shipment_targets(data: ParcelsData, origin: Origin, strong: set[str]) -> set[str]:
    """Return the parcels an origin joins by its Amazon shipment.

    Those with an origin about the same box (see _same_shipment). When the
    origin, or a parcel it joins anyway, gives a number, only the parcels
    with that number or none; otherwise all of them while they have at most
    one number between them, else only those without one: news about a
    shipment never makes two boxes one.
    """
    found = {
        pid: {key.number for key in parcel_numbers(parcel)}
        for pid, parcel in data.parcels.items()
        if any(_same_shipment(origin, other) for other in parcel.origins.values())
    }
    known = {
        key.number
        for pid in strong
        if pid in data.parcels
        for key in parcel_numbers(data.parcels[pid])
    }
    if own := origin_number(origin):
        known.add(own.number)
    if known:
        return {pid for pid, numbers in found.items() if not numbers or numbers & known}
    if len(set().union(*found.values())) <= 1:
        return set(found)
    return {pid for pid, numbers in found.items() if not numbers}


def _id_shape(value: str) -> str:
    """Describe an ID by its length and character classes, e.g. "len9:Aa0"."""
    classes = (
        ("A", str.isupper),
        ("a", str.islower),
        ("0", str.isdigit),
        ("-", lambda char: not char.isalnum()),
    )
    marks = "".join(mark for mark, test in classes if any(test(char) for char in value))
    return f"len{len(value)}:{marks}"


def amazon_shipment_id_counts(
    data: ParcelsData, now: datetime
) -> dict[str, dict[str, Any]]:
    """Count Amazon's e-mails of the last 30 days by whether they gave a shipment ID.

    Per Amazon site, each shipment of an e-mail counts once: "orders" for
    orders, cancellations and returns, which never link a shipment, else
    "with_id" or "without_id". "shapes" counts the IDs by length and
    character classes. The counts hold no ID.
    """
    since = now - RECENT_AMAZON
    kinds: defaultdict[str, set[MailKind]] = defaultdict(set)
    for parcel in data.parcels.values():
        for event in parcel.events:
            if event.origin and event.kind:
                kinds[event.origin].add(event.kind)
    counts: dict[str, dict[str, Any]] = {}
    for origin in _all_origins(data):
        info = lookup(origin.label)
        if info is None or info.parser != "amazon" or origin.time < since:
            continue
        site = counts.setdefault(
            organizational_domain(origin.label),
            {"orders": 0, "with_id": 0, "without_id": 0, "shapes": {}},
        )
        if shipment := origin.amazon_shipment_id:
            site["with_id"] += 1
            shape = _id_shape(shipment_base(shipment))
            site["shapes"][shape] = site["shapes"].get(shape, 0) + 1
        elif kinds[origin.id] and kinds[origin.id] <= _ORDER_STAGE:
            site["orders"] += 1
        else:
            site["without_id"] += 1
    return dict(sorted(counts.items()))


def _most_recent(data: ParcelsData, parcel_ids: Iterable[str]) -> str:
    return max(
        parcel_ids,
        key=lambda pid: (data.parcels[pid].updated, data.parcels[pid].created, pid),
    )


def _overlap(first: Eta, second: Eta) -> bool:
    return first.start <= second.end and second.start <= first.end


def _could_arrive(eta: Eta, start: date, end: date) -> bool:
    """Return True when a parcel due on ``eta`` could arrive in [start, end].

    It may be late, or early.
    """
    return start - LATE_DAYS <= eta.end and eta.start <= end + EARLY_DAYS


def _same_carrier(first: str | None, second: str | None) -> bool:
    """Return False only when both carriers are known and of other families."""
    one, two = carrier_family(first), carrier_family(second)
    return one is None or two is None or one == two


def _contribution_eta(events: Iterable[ParcelEvent]) -> Eta | None:
    events = list(events)
    dated = [event for event in events if event.eta is not None]
    if dated:
        return max(dated, key=lambda event: event.time).eta
    # A carrier's "out for delivery" or "delivered" e-mail dates the parcel.
    done = [
        event
        for event in events
        if event.status in (ParcelStatus.OUT_FOR_DELIVERY, ParcelStatus.DELIVERED)
    ]
    if not done:
        return None
    day = local_date(max(done, key=lambda event: event.time).time)
    return Eta(start=day, end=day)


def _untracked(parcel: Parcel) -> bool:
    """Return True for an open parcel known only from its order."""
    state = parcel.state
    return (
        parcel.archived is None
        and not state.terminal
        and not state.tracking_number
        and not state.amazon_shipment_ids
    )


def _typed_order_only(parcel: Parcel, key: str) -> bool:
    """Return True for an open parcel known only by a number typed as order ``key``.

    No e-mail has said yet whether the number is the order's.
    """
    state = parcel.state
    return (
        parcel.archived is None
        and not state.terminal
        and not state.typed_order
        and not state.amazon_shipment_ids
        and typed_order_key(parcel) == key
    )


def _finished(parcel: Parcel) -> bool:
    """Return True for a parcel that news or the user closed, not a guess."""
    state = parcel.state
    return state.terminal and not state.inferred


_SHIPPED_STATUSES = frozenset(
    {
        ParcelStatus.SHIPPED,
        ParcelStatus.IN_TRANSIT,
        ParcelStatus.EXCEPTION,
        ParcelStatus.ATTEMPTED,
        ParcelStatus.OUT_FOR_DELIVERY,
        ParcelStatus.READY_FOR_PICKUP,
        ParcelStatus.DELIVERED,
        ParcelStatus.RETURNED,
    }
)


def _first_message(parcel: Parcel) -> str | None:
    """Return the hash of the earliest e-mail about a parcel."""
    mails = [origin for origin in parcel.origins.values() if origin.message]
    if not mails:
        return None
    return min(mails, key=lambda origin: (origin.time, origin.id)).message


def _shipping_news(parcel: Parcel) -> bool:
    """Return True when news besides the order e-mail says the parcel shipped.

    That's a tracking number or an Amazon shipment, or a shipped-or-later
    status from an e-mail or a tracker. A delay notice isn't such news, nor
    is the local AI's reading of the parcel's first e-mail when it names no
    carrier: that's the order's e-mail, which the AI may take for a shipment.
    """
    if _tracked(parcel):
        return True
    first = _first_message(parcel)
    for event in parcel.events:
        if event.status not in _SHIPPED_STATUSES or event.kind is MailKind.DELAYED:
            continue
        origin = parcel.origins.get(event.origin or "")
        if (
            origin is None
            or origin.source is not Source.AI
            or origin.carrier
            or origin.message != first
        ):
            return True
    return False


def _takes_cancellation(parcel: Parcel) -> bool:
    """Return True for a parcel that its order's cancellation can cancel.

    That's one that hasn't shipped, as far as news besides the order e-mail
    tells.
    """
    state = parcel.state
    return state.status is ParcelStatus.ORDERED or (
        not state.terminal and not _shipping_news(parcel)
    )


def _item_keys(items: Iterable[str]) -> set[str]:
    return {key for item in items if (key := item_key(item))}


def _noise_items(parcels: Iterable[Parcel]) -> frozenset[str]:
    """Return the item titles that unrelated orders share.

    A shop's recommendations ("buy it again") read as items make the same
    titles turn up in orders that have nothing in common, and so does an item
    bought again. Such titles don't tell which parcel an e-mail is about.
    """
    orders: dict[str, list[frozenset[str]]] = defaultdict(list)
    for parcel in parcels:
        if keys := frozenset(parcel_order_keys(parcel)):
            for item in _item_keys(parcel.state.items):
                orders[item].append(keys)
    # A title cut short counts as the full title it starts with.
    titles = sorted(orders)
    group = {title: title for title in titles}
    for index, short in enumerate(titles):
        for full in titles[index + 1 :]:
            if not full.startswith(short):
                break
            if same_key(short, full):
                group[full] = group[short]
    shared: dict[str, list[frozenset[str]]] = defaultdict(list)
    for title, keys in orders.items():
        shared[group[title]].extend(keys)
    noisy = {
        name
        for name, keys in shared.items()
        if any(first.isdisjoint(second) for first, second in combinations(keys, 2))
    }
    return frozenset(title for title in titles if group[title] in noisy)


def _is_noise(key: str, noise: Collection[str]) -> bool:
    return key in noise or any(same_key(key, other) for other in noise)


def _same_items(
    first: Iterable[str], second: Iterable[str], noise: Collection[str]
) -> bool:
    """Return True when the item titles of one side are all on the other.

    Titles in ``noise`` don't count; with none left on a side, it's False.
    """
    one = [key for key in first if not _is_noise(key, noise)]
    two = [key for key in second if not _is_noise(key, noise)]
    if not one or not two:
        return False
    fewer, more = sorted((one, two), key=len)
    return all(any(same_key(key, other) for other in more) for key in fewer)


def _different_items(
    first: Iterable[str], second: Iterable[str], noise: Collection[str]
) -> bool:
    """Return True when both sides list items and they aren't the same ones."""
    one = [key for key in first if not _is_noise(key, noise)]
    two = [key for key in second if not _is_noise(key, noise)]
    return bool(one and two) and not _same_items(one, two, ())


def items_differ(
    first: Iterable[str], second: Iterable[str], parcels: Iterable[Parcel]
) -> bool:
    """Return True when both sides list items and they aren't the same ones.

    Titles that unrelated orders of ``parcels`` share don't count.
    """
    return _different_items(
        _item_keys(first), _item_keys(second), _noise_items(parcels)
    )


def _ai_items(parcel: Parcel) -> bool:
    """Return True when only the local AI named a parcel's items."""
    named = [origin for origin in parcel.origins.values() if _item_keys(origin.items)]
    return bool(named) and all(origin.source is Source.AI for origin in named)


def _misread_items(
    data: ParcelsData, origin: Origin, events: Iterable[ParcelEvent], parcel: Parcel
) -> bool:
    """Return True when other items don't keep news from its order's only parcel.

    That's when the local AI alone read the items of either side: it may
    take a shop's promotions or footer for items. Only for an open parcel,
    the only one of each of the news's orders that isn't cancelled, and news
    that doesn't say it was delivered, returned or cancelled: such news must
    still name its package. Callers ask it only of a parcel without a
    tracking number or shipment: news without a number may be another
    package than a tracked one.
    """
    if (
        parcel.state.terminal
        or not _item_keys(origin.items)
        or any(event.status in _CLOSED for event in events)
        or not (origin.source is Source.AI or _ai_items(parcel))
        or not (keys := origin_order_keys(origin))
    ):
        return False
    return all(
        [
            other.id
            for other in order_parcels(data, key, typed=True)
            if other.state.status is not ParcelStatus.CANCELLED
        ]
        == [parcel.id]
        for key in keys
    )


def _absorbable(
    data: ParcelsData,
    origin: Origin,
    exclude: set[str],
    events: Iterable[ParcelEvent] = (),
) -> tuple[set[str], set[str]]:
    """Return, per order of a shipment, the parcel without a number it absorbs.

    That's the order's only such parcel, unless it lists other items. Of
    several, it's the only one with the shipment's items: a guess, returned
    apart from the sure ones, which the user can undo. So is the order's
    only parcel when only the local AI read the items that differ (see
    :func:`_misread_items`). A parcel whose only number was typed as the
    order's counts as one without a number.
    """
    sure: set[str] = set()
    guessed: set[str] = set()
    items = _item_keys(origin.items)
    noise: frozenset[str] = frozenset()
    if items:
        noise = _noise_items(data.parcels.values())
    events = list(events)
    for key in origin_order_keys(origin):
        candidates = [
            parcel
            for parcel in order_parcels(data, key, include_archived=False, typed=True)
            if _untracked(parcel) or _typed_order_only(parcel, key)
        ]
        several = len(candidates) > 1
        if items:
            fitting = [
                parcel
                for parcel in candidates
                if not _different_items(items, _item_keys(parcel.state.items), noise)
            ]
            if len(fitting) > 1:
                fitting = [
                    parcel
                    for parcel in fitting
                    if _same_items(items, _item_keys(parcel.state.items), noise)
                ]
            if (
                not fitting
                and not several
                and candidates
                and candidates[0].id not in exclude
                and _misread_items(data, origin, events, candidates[0])
            ):
                guessed.add(candidates[0].id)
                continue
            candidates = fitting
        elif several:
            continue
        if len(candidates) != 1 or candidates[0].id in exclude:
            continue
        (guessed if several else sure).add(candidates[0].id)
    return sure, guessed


def _not_kept_apart(
    data: ParcelsData, found: Collection[str], targets: Collection[str]
) -> set[str]:
    """Return the parcels of ``found`` that may join ``targets``.

    Not one the user keeps apart from any of them, or from another found
    one taken first: what the user split stays split.
    """
    if not found:
        return set()
    apart = _apart_checker(data)
    joined = [data.parcels[pid] for pid in targets]
    kept: set[str] = set()
    for pid in sorted(found, key=lambda pid: (data.parcels[pid].created, pid)):
        parcel = data.parcels[pid]
        if not any(apart(parcel, other) for other in joined if other.id != pid):
            joined.append(parcel)
            kept.add(pid)
    return kept


def _same_order_target(
    data: ParcelsData, origin: Origin, events: list[ParcelEvent]
) -> str | None:
    """Return the open parcel of the order that a shipment's e-mail is about.

    The e-mail names a tracking number or shipment that no parcel has yet.
    It belongs to the order's only open parcel with its items. Without
    items, it belongs to the order's only open parcel when a carrier sent it
    or when it says the parcel was delivered or returned.
    """
    candidates: dict[str, Parcel] = {}
    for key in origin_order_keys(origin):
        for parcel in order_parcels(data, key, include_archived=False):
            if not _finished(parcel) and not _conflicts(parcel, origin):
                candidates[parcel.id] = parcel
    if not candidates:
        return None
    noise = _noise_items(data.parcels.values())
    items = [key for key in _item_keys(origin.items) if not _is_noise(key, noise)]
    if items:
        matches = [
            pid
            for pid, parcel in candidates.items()
            if _same_items(items, _item_keys(parcel.state.items), noise)
        ]
        return matches[0] if len(matches) == 1 else None
    closing = any(
        event.status in (ParcelStatus.DELIVERED, ParcelStatus.RETURNED)
        for event in events
    )
    if (closing or is_carrier_mail(origin)) and len(candidates) == 1:
        return next(iter(candidates))
    return None


def _typed_key(origin: Origin) -> str | None:
    """Return the key of the order a number typed by hand may be, or None.

    A number typed with a carrier ("Other" is none), or in a carrier's
    format, is a tracking number.
    """
    number = origin.tracking_number
    if (
        origin.source is not Source.MANUAL
        or not number
        or origin.carrier not in (None, "other")
        or detect_carrier(number)
    ):
        return None
    return order_key(origin.merchant, number)


def _typed_candidates(
    data: ParcelsData, key: str, typed: Parcel | None = None
) -> list[Parcel]:
    """Return the order's open parcels a number typed as its order may be.

    With or without a tracking number of their own; not one that ``typed``,
    the parcel with the number, can't be.
    """
    return [
        parcel
        for parcel in order_parcels(data, key, include_archived=False)
        if parcel is not typed
        and not parcel.state.terminal
        and (typed is None or not _parcels_conflict(typed, parcel, typed=True))
    ]


def _typed_for(parcel: Parcel, other: Parcel) -> bool:
    """Return True when a parcel is known only by a number typed as ``other``'s order.

    Its tracking number is then only that order's number, so it doesn't
    tell the two apart.
    """
    state = parcel.state
    if (
        state.typed_order
        or state.amazon_shipment_ids
        or (key := typed_order_key(parcel)) is None
        or key not in parcel_order_keys(other)
    ):
        return False
    typed = number_key_text(state.typed_number or "")
    return all(
        origin.source is Source.MANUAL
        or not origin.tracking_number
        or number_key_text(origin.tracking_number) == typed
        for origin in parcel.origins.values()
    )


def _order_only_target(
    data: ParcelsData,
    origin: Origin,
    events: list[ParcelEvent],
    *,
    include_archived: bool = False,
) -> str | None:
    """Pick the parcel that order-level news without a number belongs to.

    It's one of the order's parcels, archived ones only with
    ``include_archived``: see _order_pick(). A parcel whose number was typed
    as the order's is one of them.
    """
    if not (parcels := _order_candidates(data, origin, events, include_archived)):
        return None
    items = _item_keys(origin.items)
    if _cancels(events):
        fitting = _fitting(data, parcels, items)
        if not fitting:
            # Another package of the order, which no e-mail told of yet.
            return None
        ordered = [
            pid
            for pid, parcel in fitting.items()
            if parcel.state.status is ParcelStatus.ORDERED
        ]
        unshipped = [
            pid for pid, parcel in fitting.items() if _takes_cancellation(parcel)
        ]
        if pool := ordered or unshipped:
            return _pick_by_time({pid: fitting[pid] for pid in pool}, origin)
        # A cancellation only applies to parcels that haven't shipped yet;
        # once shipped it's at most a partial cancellation.
        for event in events:
            if event.status is ParcelStatus.CANCELLED:
                event.status = None
    return _order_pick(
        data, parcels, items, origin, _order_context(data, origin, events)
    )


def _order_context(
    data: ParcelsData, origin: Origin, events: Iterable[ParcelEvent]
) -> Callable[[], _Ordered] | None:
    """Return what tells news without a package from its order's other
    packages, for news that it was delivered or returned (see
    :func:`_loosely_fits`), or None for other news."""
    events = list(events)
    if not _order_closing(origin, events):
        return None
    leaving = {origin.id}
    if origin.message is not None:
        leaving.add(_fill_id(origin.message))
    return partial(
        _ordered,
        data,
        origin_order_keys(origin),
        leaving,
        _origin_news(origin, events),
    )


def _closing_note(
    data: ParcelsData,
    origin: Origin,
    events: list[ParcelEvent],
    at: str | None = None,
) -> tuple[bool, str | None]:
    """Return whether news without a number that an order's package was
    delivered or returned waits for the user, and the package it's a note
    on (#39).

    Such news never closes a package with a tracking number: its carrier
    tells, and a shop may send it while the order's other packages are still
    on their way (see models.order_news_held()). Of the order's parcels its
    items fit, if it names any: when one with a tracking number is closed,
    it's a note on it, the last closed by the time the news was sent, else
    the last closed; when some have tracking numbers and none is closed, the
    user says which it's about, and meanwhile it's a note on the one it's
    ``at``, if that's one of them, else on the one Parcels knew of when it
    was sent. Without any, it's read as before. An order number that is a
    package's tracking number names that package.
    """
    tracked, named = _tracked_order_packages(data, origin, events)
    if not tracked:
        return False, None
    if named is not None:
        # Its order number is the package's tracking number: it names it.
        return False, named.id
    closed = _closed_packages(tracked)
    if not closed:
        pool = {parcel.id: parcel for parcel in tracked if parcel.archived is None}
        return True, at if at in pool else _pick_by_time(pool, origin)

    def when(parcel: Parcel) -> datetime:
        state = parcel.state
        return state.delivered_at or state.status_time or parcel.updated

    before = [parcel for parcel in closed if when(parcel) <= origin.time]
    return False, max(before or closed, key=lambda parcel: (when(parcel), parcel.id)).id


def _tracked_order_packages(
    data: ParcelsData, origin: Origin, events: list[ParcelEvent]
) -> tuple[list[Parcel], Parcel | None]:
    """Return the order's packages with tracking numbers that a shop's news
    naming only its order may be about, and the one its order number names
    as its tracking number, if exactly one (see :func:`_closing_note`)."""
    parcels = _order_candidates(data, origin, events, include_archived=True)
    if items := _item_keys(origin.items):
        # Of the order's parcels, those its items fit: none is another one.
        parcels = _fitting(data, parcels, items, _order_context(data, origin, events))
    tracked = [parcel for parcel in parcels.values() if parcel.state.tracking_number]
    orders = {plain_number(order) for order in origin.order_numbers}
    named = [
        parcel
        for parcel in tracked
        if any(
            plain_number(other.tracking_number) in orders
            for other in parcel.origins.values()
            if other.tracking_number
        )
    ]
    return tracked, named[0] if len(named) == 1 else None


def _closed_packages(parcels: Iterable[Parcel]) -> list[Parcel]:
    """Return the packages delivered or returned."""
    return [
        parcel
        for parcel in parcels
        if parcel.state.status in (ParcelStatus.DELIVERED, ParcelStatus.RETURNED)
    ]


# How a shop's accepted news that its order came, or went back, applies
# (see accepted_order_news(), #39 round 1).
ORDER_NEWS_AS_READ = "as_read"
ORDER_NEWS_NOTE = "note"
ORDER_NEWS_CLOSE = "close"
ORDER_NEWS_OPEN = "open"


def accepted_order_news(
    data: ParcelsData, contribution: Contribution
) -> tuple[str, Parcel | None, int, int]:
    """Return how the user's acceptance of a shop's news that its order's
    package came, or went back, applies, naming no package (#39 round 1).

    As when it's read by itself: with a package of the order already closed,
    it's a note there and closes nothing (``ORDER_NEWS_NOTE``). With none
    closed and one package with a tracking number on its way, it closes
    that one, as the user confirmed (``ORDER_NEWS_CLOSE``, with it). With
    several on their way, or one and another put away before it came,
    Parcels doesn't guess (``ORDER_NEWS_OPEN``, with how many are on their
    way and how many were put away, #51): the user adds the number of the
    one that came (#39 round 2). Otherwise, when it names its package or the
    order has none with a tracking number, it applies as read
    (``ORDER_NEWS_AS_READ``).
    """
    origin = replace(contribution.origin, confirmed=False)
    _normalise(origin)
    _brand_carrier(origin)
    _name_merchant(data, origin)
    events = list(contribution.events)
    if not _order_closing(origin, events) or _number_targets(
        data, replace(contribution, origin=origin)
    ):
        return ORDER_NEWS_AS_READ, None, 0, 0
    tracked, named = _tracked_order_packages(data, origin, events)
    if not tracked or named is not None:
        return ORDER_NEWS_AS_READ, None, 0, 0
    if _closed_packages(tracked):
        return ORDER_NEWS_NOTE, None, 0, 0
    on_the_way = [
        parcel for parcel in tracked if parcel.archived is None and not parcel.not_mine
    ]
    if len(tracked) == 1 and on_the_way:
        return ORDER_NEWS_CLOSE, on_the_way[0], 1, 0
    if on_the_way:
        # None is closed: a package put away on its way may be the one.
        return ORDER_NEWS_OPEN, None, len(on_the_way), len(tracked) - len(on_the_way)
    return ORDER_NEWS_AS_READ, None, 0, 0


def _accept_order_news(data: ParcelsData, contribution: Contribution) -> None:
    """Apply a confirmed shop's news that its order came, or went back,
    naming no package, as :func:`accepted_order_news` says, whichever path
    applies it (#39 round 1): it names the one package of the order on its
    way, or it's read as the shop's news, a note or held, never closing a
    package that may still be on its way."""
    answer, package, _count, _away = accepted_order_news(data, contribution)
    origin = contribution.origin
    if answer == ORDER_NEWS_CLOSE and package is not None:
        origin.tracking_number = package.state.tracking_number
        origin.carrier = origin.carrier or package.state.carrier
    elif answer in (ORDER_NEWS_NOTE, ORDER_NEWS_OPEN):
        origin.confirmed = False


# What becomes of a shop's news waiting in review (see waiting_order_news()).
ORDER_NEWS_WAITS = "waits"
ORDER_NEWS_READ = "read"
ORDER_NEWS_GONE = "gone"


def waiting_order_news(data: ParcelsData, contribution: Contribution) -> str:
    """Return what becomes of a shop's news that its order's package came,
    or went back, waiting in review because all the order's packages with
    tracking numbers were on their way (#39 round 1).

    It waits (``ORDER_NEWS_WAITS``) while one of them is on its way and none
    closed. Once one closed, it's read as it would be then
    (``ORDER_NEWS_READ``): a note on the package that came. So it is once it
    closes the order's only package (see :func:`order_came_now`, #56). When
    the order has none on its way any more, deleted, put away or not this
    home's, it goes (``ORDER_NEWS_GONE``).
    """
    origin = replace(contribution.origin, confirmed=False)
    _normalise(origin)
    _brand_carrier(origin)
    _name_merchant(data, origin)
    events = list(contribution.events)
    if not _order_closing(origin, events) or _number_targets(
        data, replace(contribution, origin=origin)
    ):
        return ORDER_NEWS_READ
    tracked, named = _tracked_order_packages(data, origin, events)
    if (
        named is not None
        or _closed_packages(tracked)
        or order_came_now(data, origin, events)
    ):
        return ORDER_NEWS_READ
    if any(parcel.archived is None and not parcel.not_mine for parcel in tracked):
        return ORDER_NEWS_WAITS
    return ORDER_NEWS_GONE


def held_order_news(data: ParcelsData, contribution: Contribution) -> bool:
    """Return whether an e-mail's news that its order's package came, or
    went back, waits for the user: it names no package, and the order has
    packages with tracking numbers, none of them closed (see
    :func:`_closing_note`, #39), unless it closes the order's only package
    (see :func:`order_came_now`, #56). An order number that is a package's
    tracking number names it."""
    origin = replace(contribution.origin)
    _normalise(origin)
    _brand_carrier(origin)
    _name_merchant(data, origin)
    events = list(contribution.events)
    return (
        _order_closing(origin, events)
        and not _number_targets(data, replace(contribution, origin=origin))
        and _closing_note(data, origin, events)[0]
        and not order_came_now(data, origin, events)
    )


def order_came_now(
    data: ParcelsData, origin: Origin, events: Sequence[ParcelEvent]
) -> bool:
    """Return whether a shop's news that its order came closes the order's
    only package now (#56).

    Only the parsers' reading of a shop whose "delivered" tells it (see
    senders.tells_order_came()), naming no package: the order has one
    package with a tracking number, not put away, not marked Not mine and
    not one the user said hadn't come (``delivery_rejected``), and nothing
    else of it open; that package went out for delivery on the news' day,
    before it, and none of its own news since says that it hasn't come (see
    :func:`_says_not_come`); and the order wasn't split, as far as Parcels
    knew then (see :func:`_order_may_be_split`). Otherwise the news waits,
    as #39 has it. It's decided when the e-mail is read
    (``Origin.order_came``), and holds while what Parcels learns later
    still fits it (see :func:`_take_back_order_came`): read again with the
    package it closed, it would no longer hold.
    """
    events = list(events)
    if (
        origin.source is not Source.PARSER
        or origin.confirmed
        or not tells_order_came(origin.label)
        or not _order_closing(origin, events)
        or any(event.status is not ParcelStatus.DELIVERED for event in events)
    ):
        return False
    tracked, named = _tracked_order_packages(data, origin, events)
    if named is not None or len(tracked) != 1:
        return False
    [package] = tracked
    if package.archived is not None or package.not_mine or package.delivery_rejected:
        return False
    if any(
        other.id != package.id and not other.state.terminal
        for other in _order_candidates(data, origin, events).values()
    ):
        return False
    state = package.state
    out = state.status_time
    if (
        state.status is not ParcelStatus.OUT_FOR_DELIVERY
        or out is None
        or state.status_undated
        or any(
            event.time < out or local_date(event.time) != local_date(out)
            for event in events
        )
        or any(_says_not_come(package, event.time) for event in events)
    ):
        return False
    return not _order_may_be_split(data, origin, package)


# News of a package that a clock a little off could time after its
# delivery: a carrier's e-mail by up to 30 minutes, a tracker's by up to
# 90, as 17TRACK dates some carriers' news in the wrong time zone (#53).
# The rest says that it hasn't come however soon after it.
_BEFORE_COMING = frozenset(
    {
        ParcelStatus.ORDERED,
        ParcelStatus.SHIPPED,
        ParcelStatus.IN_TRANSIT,
        ParcelStatus.OUT_FOR_DELIVERY,
    }
)
_CLOCK_MARGIN = timedelta(minutes=30)
_TRACKER_MARGIN = timedelta(minutes=90)
_TRACKERS = frozenset({Source.SEVENTEENTRACK, Source.PARCELAPP})


def _margin(event: ParcelEvent) -> timedelta:
    """Return how long after a delivery a package's news may be timed and
    still be from before it (see :func:`_says_not_come`)."""
    if event.status not in _BEFORE_COMING:
        return timedelta()
    return _TRACKER_MARGIN if event.source in _TRACKERS else _CLOCK_MARGIN


def _says_not_come(package: Parcel, when: datetime) -> bool:
    """Return whether a package's own news timed after ``when``, past its
    clock's margin (see :func:`_margin`), says that it hasn't come: anything
    but its delivery. Inferred and undated news doesn't count, nor does a
    shop's news naming only its order, which isn't the package's."""
    return any(
        event.status not in (None, ParcelStatus.DELIVERED)
        and not event.inferred
        and not event.undated
        and event.time > when + _margin(event)
        and (
            event.origin is None
            or (origin := package.origins.get(event.origin)) is None
            or not order_news(origin)
        )
        for event in package.events
    )


def _order_came_stands(data: ParcelsData, parcel: Parcel, origin: Origin) -> bool:
    """Return whether what Parcels knows now still fits a shop's news that
    closed its package (see :func:`order_came_now`), leaving such news out:
    the package came anyway, by its carrier's news or the user's mark, or
    the news would close it now too."""
    rest = _side(
        parcel, {key for key, other in parcel.origins.items() if not other.order_came}
    )
    if rest.state.status is ParcelStatus.DELIVERED:
        return True
    events = [event for event in parcel.events if event.origin == origin.id]
    return order_came_now(
        replace(data, parcels={**data.parcels, parcel.id: rest}), origin, events
    )


def _take_back_order_came(
    data: ParcelsData, pool: list[Parcel], now: datetime, result: Reconciled
) -> None:
    """Open again a package a shop's news closed once what Parcels learns
    later doesn't fit it (see :func:`_order_came_stands`, #56): its own news
    says it hasn't come, or the order may have come in several packages.
    For good: the news is then a note of the order's, as #39 has it, and
    never closes the package again. Each package goes in
    :attr:`Reconciled.reopened`, with that news."""
    for parcel in pool:
        if (
            parcel.archived is not None
            or parcel.not_mine
            or not parcel.state.tracking_number
        ):
            continue
        for origin in parcel.origins.values():
            if origin.order_came and not _order_came_stands(data, parcel, origin):
                origin.order_came = False
                parcel.touch(now)
                result.changed.add(parcel.id)
                result.reopened.setdefault(parcel.id, set()).add(origin.id)


def _order_may_be_split(data: ParcelsData, origin: Origin, package: Parcel) -> bool:
    """Return whether an order may have come in several packages, as far as
    Parcels knew when its shop said it came: the shop had said it shipped in
    more than one e-mail, or another package naming the shop had come, or
    was out for delivery, by then on that day (#56). A second package sent
    after the news, or another order's package that comes later that day,
    isn't one."""
    keys = origin_order_keys(origin)
    told = {
        other.message
        for parcel in data.parcels.values()
        for event in parcel.events
        if event.status is ParcelStatus.SHIPPED
        and event.origin is not None
        and (other := parcel.origins.get(event.origin)) is not None
        and other.message is not None
        and other.label == origin.label
        and other.time <= origin.time
        and keys & origin_order_keys(other)
    }
    if len(told) > 1:
        return True
    day = local_date(origin.time)
    shop = _shop_keys(package) | _names_of_shop(origin.merchant, origin.seller)
    return any(
        other.id != package.id
        and not other.not_mine
        and other.state.tracking_number
        and _delivery_day(other) == day
        and any(
            event.status in (ParcelStatus.OUT_FOR_DELIVERY, ParcelStatus.DELIVERED)
            and not event.inferred
            and (event.undated or event.time <= origin.time)
            for event in other.events
        )
        and _shop_keys(other) & shop
        for other in data.parcels.values()
    )


def known_order(data: ParcelsData, contribution: Contribution) -> bool:
    """Return whether an e-mail's order is one Parcels knows: one of its
    parcels names it (#39)."""
    origin = replace(contribution.origin)
    _normalise(origin)
    _name_merchant(data, origin)
    return any(order_parcels(data, key) for key in origin_order_keys(origin))


def _order_candidates(
    data: ParcelsData,
    origin: Origin,
    events: list[ParcelEvent],
    include_archived: bool = False,
) -> dict[str, Parcel]:
    """Return the order's parcels that order-level news may be about.

    Not one that can't be the same parcel, nor one first heard of after
    news that the parcel was delivered or returned (see _heard_after()).
    """
    closed = _closed_at(events)
    parcels: dict[str, Parcel] = {}
    for key in origin_order_keys(origin):
        for parcel in order_parcels(
            data, key, include_archived=include_archived, typed=True
        ):
            if not _conflicts(parcel, origin) and not _heard_after(parcel, closed):
                parcels[parcel.id] = parcel
    return parcels


def _cancels(events: Iterable[ParcelEvent]) -> bool:
    return any(event.status is ParcelStatus.CANCELLED for event in events)


def _closed_at(events: Iterable[ParcelEvent]) -> datetime | None:
    """Return when news says the parcel was delivered or returned, if it does."""
    return max(
        (
            event.time
            for event in events
            if event.status in (ParcelStatus.DELIVERED, ParcelStatus.RETURNED)
        ),
        default=None,
    )


def _heard_after(parcel: Parcel, when: datetime | None) -> bool:
    """Return True when Parcels first heard of a parcel after ``when``.

    A delivery or return without a number isn't about a package first heard
    of after it: that's another package of the order.
    """
    if when is None:
        return False
    first = first_news(parcel)
    return first is not None and first > when


def _fitting(
    data: ParcelsData,
    parcels: Mapping[str, Parcel],
    items: set[str],
    ordered: Callable[[], _Ordered] | None = None,
) -> dict[str, Parcel]:
    """Return the parcels of an order that news about ``items`` may be about.

    That's the only parcel with the items, else those without other items: a
    parcel with other items is another package of the order. With none,
    and ``ordered`` for news that it was delivered or returned, those that
    may hold the items, named otherwise (see :func:`_loosely_fits`).
    """
    if not items:
        return dict(parcels)
    noise = _noise_items(data.parcels.values())
    held = {pid: _item_keys(parcel.state.items) for pid, parcel in parcels.items()}
    return {pid: parcels[pid] for pid in _fit(items, held, noise, ordered)}


def _fit(
    items: set[str],
    held: Mapping[str, set[str]],
    noise: Collection[str],
    ordered: Callable[[], _Ordered] | None = None,
) -> list[str]:
    """Return the parcels, by the items each ``held``, that fit ``items``.

    See :func:`_fitting`.
    """
    same = [pid for pid, keys in held.items() if _same_items(items, keys, noise)]
    if len(same) == 1:
        return same
    fitted = [
        pid for pid, keys in held.items() if not _different_items(items, keys, noise)
    ]
    if fitted or ordered is None:
        return fitted
    order = ordered()
    return [
        pid
        for pid, keys in held.items()
        if _loosely_fits(items, pid, keys, order, noise)
    ]


@dataclass(frozen=True, slots=True)
class _News:
    """Who told news without a package that it was delivered or returned,
    and when (see :func:`_ordered`)."""

    # The names its shop goes by (see _names_of_shop()).
    shops: frozenset[str]
    carrier: str | None
    when: datetime


def _origin_news(
    origin: Origin, events: Iterable[ParcelEvent], merchant: str | None = None
) -> _News | None:
    """Return who told an e-mail's news that a package was delivered or
    returned, and when, or None for other news.

    ``merchant`` is the shop's name when the e-mail gives none.
    """
    if (when := _closed_at(events)) is None:
        return None
    return _News(
        frozenset(_names_of_shop(origin.merchant or merchant, origin.seller)),
        origin.carrier,
        when,
    )


def _side_news(side: Parcel, when: datetime) -> _News:
    """Return who told the news that a parcel, or a side of one (see
    :func:`_side`), is, sent at ``when``."""
    return _News(frozenset(_shop_keys(side)), side.state.carrier, when)


def _all_order_keys(parcel: Parcel) -> set[str]:
    """Return a parcel's order keys, with the one a number typed by hand may
    be (see typed_order_key())."""
    keys = parcel_order_keys(parcel)
    if (typed := typed_order_key(parcel)) is not None:
        keys.add(typed)
    return keys


def _no_order_shops(parcel: Parcel) -> set[str]:
    """Return the names the shop of a tracked parcel of no order goes by,
    which news without a package may be about (see :func:`_ordered`): a
    carrier names the shop, not the order."""
    if not _tracked(parcel) or parcel_order_keys(parcel):
        return set()
    return _shop_keys(parcel)


class _Lookup:
    """Find an order's parcels (as order_parcels() with ``typed``), and the
    tracked parcels of no order that name a shop, without going through
    every parcel each time.

    Each index is built when first needed; :meth:`add` indexes a parcel
    again once it changed. What an index finds is checked again, so a
    parcel that changed since only drops out.
    """

    __slots__ = ("_data", "_orders", "_shops")

    def __init__(self, data: ParcelsData) -> None:
        self._data = data
        self._orders: defaultdict[str, set[str]] | None = None
        self._shops: defaultdict[str, set[str]] | None = None

    def add(self, parcel: Parcel) -> None:
        """Index a parcel again, once it changed."""
        if self._orders is not None:
            for key in _all_order_keys(parcel):
                self._orders[key].add(parcel.id)
        if self._shops is not None:
            for key in _no_order_shops(parcel):
                self._shops[key].add(parcel.id)

    def order(self, key: str) -> list[Parcel]:
        """Return the parcels of an order, archived ones too, by their ID."""
        if self._orders is None:
            self._orders = defaultdict(set)
            for parcel in self._data.parcels.values():
                for found in _all_order_keys(parcel):
                    self._orders[found].add(parcel.id)
        return [
            parcel
            for pid in sorted(self._orders.get(key, ()))
            if (parcel := self._data.parcels.get(pid)) is not None
            and key in _all_order_keys(parcel)
        ]

    def of_shop(self, keys: Collection[str]) -> list[Parcel]:
        """Return the tracked parcels of no order whose shop goes by one of
        ``keys``, by their ID."""
        if self._shops is None:
            self._shops = defaultdict(set)
            for parcel in self._data.parcels.values():
                for found in _no_order_shops(parcel):
                    self._shops[found].add(parcel.id)
        found_ids = {pid for key in keys for pid in self._shops.get(key, ())}
        return [
            parcel
            for pid in sorted(found_ids)
            if (parcel := self._data.parcels.get(pid)) is not None
            and not _no_order_shops(parcel).isdisjoint(keys)
        ]


# The statuses of a package on its last leg, which a shop's news that it was
# delivered may be about (see _ordered()).
_LAST_LEG = frozenset({ParcelStatus.OUT_FOR_DELIVERY})


def _status_then(parcel: Parcel, when: datetime) -> ParcelStatus | None:
    """Return the status a parcel's news had given it by ``when``.

    An inferred status doesn't count: Parcels infers one only once the news
    stopped, long after, and it mustn't change what earlier news was about.
    """
    status: ParcelStatus | None = None
    for entry in parcel.state.timeline:
        if entry.time > when:
            break
        if entry.accepted and not entry.inferred and entry.status is not None:
            status = entry.status
    return status


@dataclass(frozen=True, slots=True)
class _Ordered:
    """What an order's e-mails tell of its items, and the packages that
    news without a package may be about by when it was sent (see
    :func:`_loosely_fits`)."""

    # The items the order's e-mails about the order itself list.
    listed: frozenset[str]
    # By parcel, the items each of the order's parcels holds, but the news's.
    held: Mapping[str, frozenset[str]]
    # The order's parcels that their own news had closed when the news was
    # sent: delivered or returned.
    closed: frozenset[str] = frozenset()
    # The order's parcels known only from its e-mails about the order itself:
    # the order, not one of its packages.
    unshipped: frozenset[str] = frozenset()
    # The packages the news may be about by when it was sent, of its carrier,
    # of the order or of its shop (see _ordered()), with the items each holds.
    rivals: tuple[tuple[str, frozenset[str]], ...] = ()


def _ordered(
    data: ParcelsData,
    keys: Iterable[str],
    leaving: Collection[str] = (),
    news: _News | None = None,
    finder: _Lookup | None = None,
) -> _Ordered:
    """Return what the e-mails of the orders ``keys`` tell of their items.

    The origins ``leaving``, the news being placed, don't count. With
    ``news``, also the order's parcels closed when it was sent, and the
    packages it may be about, by its carrier, of the order, or of no order
    and its shop (a carrier names the shop, not the order): out for delivery
    when it was sent, whatever day they went out, unless archived by then;
    delivered or out for delivery that day; or delivered the day before, as
    a shop may tell a delivery late in the day the next morning. Parcels
    first heard of after it aren't (see :func:`_heard_after`).
    """
    if finder is None:
        finder = _Lookup(data)
    day = before = None
    if news is not None:
        day = local_date(news.when)
        before = day - timedelta(days=1)
    listed: set[str] = set()
    held: dict[str, frozenset[str]] = {}
    closed: set[str] = set()
    unshipped: set[str] = set()
    rivals: list[tuple[str, frozenset[str]]] = []

    def rival(parcel: Parcel, side: Parcel) -> bool:
        """Return True when the news may be about ``side``, a side of
        ``parcel`` or the parcel itself."""
        if (
            news is None
            or not _tracked(side)
            or not _same_carrier(news.carrier, side.state.carrier)
        ):
            return False
        delivered = _real_delivery(side)
        return (
            _delivery_day(side) == day
            or (delivered is not None and local_date(delivered) == before)
            or (
                (parcel.archived is None or parcel.archived > news.when)
                and _status_then(side, news.when) in _LAST_LEG
            )
        ) and not _heard_after(side, news.when)

    for key in sorted(keys):
        for parcel in finder.order(key):
            if parcel.id in held:
                continue
            kept = {oid for oid in parcel.origins if oid not in leaving}
            items = held[parcel.id] = frozenset(
                _fixed_items(parcel.origins[oid] for oid in kept)
            )
            about_order = 0
            for oid, origin in parcel.origins.items():
                if oid in leaving or not _names_only_order(origin, items=True):
                    continue
                events = [event for event in parcel.events if event.origin == oid]
                if events and all(event.kind is MailKind.ORDER for event in events):
                    listed |= _named_items(parcel, origin)
                    about_order += 1
            if news is None or not kept:
                continue
            if about_order == len(kept):
                unshipped.add(parcel.id)
            if not _open_then(parcel, kept, news.when):
                closed.add(parcel.id)
            side = parcel if len(kept) == len(parcel.origins) else _side(parcel, kept)
            if rival(parcel, side):
                rivals.append((parcel.id, items))
    if news is not None:
        rivals.extend(
            (parcel.id, frozenset(_fixed_items(parcel.origins.values())))
            for parcel in finder.of_shop(news.shops)
            if parcel.id not in held and rival(parcel, parcel)
        )
    return _Ordered(
        frozenset(listed),
        held,
        frozenset(closed),
        frozenset(unshipped),
        tuple(rivals),
    )


def _loosely_fits(
    items: Collection[str],
    pid: str,
    own: Collection[str],
    ordered: _Ordered,
    noise: Collection[str],
) -> bool:
    """Return True when news without a package that it was delivered or
    returned, naming ``items``, may be about the order's parcel ``pid``,
    which holds ``own``, though they aren't its items (see :func:`_fit`).

    A shop may name an item shorter than its order did ("Vela" for "Vela
    Exemplo - Azul"), and the local AI words it its own way ("Vela azul"):
    news whose items all may be the parcel's (see loose_same_key()). An
    item no e-mail of the parcel holds, by its name or its words, rules it
    out. So does one that the order's e-mails or another of its parcels
    name and the parcel doesn't hold: that's another package's. Unless the
    parcel's own news had closed it when the news was sent, or it's the
    order itself, known only from the order's e-mails, so does another
    package the news may be about by when it was sent, of its carrier, the
    order or its shop (see :func:`_ordered`), that may hold the items too:
    one whose items are unknown, or may be the news's.
    """
    news = [key for key in items if not _is_noise(key, noise)]
    mine = [key for key in own if not _is_noise(key, noise)]
    if (
        not news
        or not mine
        or _elsewhere(news, pid, mine, ordered, noise)
        or not all(_loosely_held(key, mine) for key in news)
    ):
        return False
    if pid in ordered.closed or pid in ordered.unshipped:
        return True
    for rival, keys in ordered.rivals:
        if rival == pid:
            continue
        theirs = [key for key in keys if not _is_noise(key, noise)]
        if not theirs or any(_loosely_held(key, theirs) for key in news):
            return False
    return True


def _loosely_held(key: str, keys: Collection[str]) -> bool:
    """Return True when an item may be one of ``keys`` (see loose_same_key())."""
    return any(loose_same_key(key, other) for other in keys)


def _elsewhere(
    items: Collection[str],
    pid: str,
    own: Collection[str],
    ordered: _Ordered,
    noise: Collection[str],
) -> bool:
    """Return True when one of the ``items`` news without a package names
    may be one that the order's e-mails or another of its parcels name, and
    that the parcel ``pid``, holding ``own``, doesn't: another package's
    (see :func:`_loosely_fits`)."""
    mine = [key for key in own if not _is_noise(key, noise)]
    known = {
        key
        for keys in (
            ordered.listed,
            *(ks for p, ks in ordered.held.items() if p != pid),
        )
        for key in keys
        if not _is_noise(key, noise) and not _loosely_held(key, mine)
    }
    return any(
        loose_same_key(new, key)
        for new in items
        if not _is_noise(new, noise)
        for key in known
    )


def _news_elsewhere(
    data: ParcelsData, parcel: Parcel, package: Parcel, noise: Collection[str]
) -> bool:
    """Return True when ``parcel`` is news without a package that it was
    delivered or returned, naming items that aren't the ones ``package``
    holds, and one of them may be another package's of the order (see
    :func:`_elsewhere`). That news isn't about the package.
    """
    if _tracked(parcel) or not (closing := _closing_ids(parcel)):
        return False
    items = _order_items(parcel)
    own = _item_keys(package.state.items)
    return _different_items(items, own, noise) and _elsewhere(
        items,
        package.id,
        own,
        _ordered(data, parcel_order_keys(parcel), closing),
        noise,
    )


def _order_pick(
    data: ParcelsData,
    parcels: Mapping[str, Parcel],
    items: set[str],
    origin: Origin,
    ordered: Callable[[], _Ordered] | None = None,
) -> str | None:
    """Pick, of an order's parcels, the one that news about ``items`` is about.

    That's the only parcel with the items, otherwise the one Parcels knew of
    when ``origin``'s news was sent (see :func:`_pick_by_time`). A parcel
    with other items is another package, so with only those, there's none.
    ``ordered`` is as for :func:`_fitting`.
    """
    if not (parcels := _fitting(data, parcels, items, ordered)):
        return None
    return _pick_by_time(parcels, origin)


_CLOSED = frozenset(
    {ParcelStatus.DELIVERED, ParcelStatus.RETURNED, ParcelStatus.CANCELLED}
)


def _names_only_order(origin: Origin, *, items: bool = False) -> bool:
    """Return True for an e-mail that names no package of its order.

    No number or reference, nor items unless ``items``: only its order, and
    when it was sent, tell which of the order's parcels it's about.
    """
    return (
        origin.message is not None
        and origin.source in (Source.PARSER, Source.AI)
        and not origin.id.endswith(FILL_ORIGIN_SUFFIX)
        and not origin.confirmed
        and bool(origin.order_numbers)
        and not origin.tracking_number
        and not origin.amazon_shipment_id
        and not origin.reference
        and (items or not _item_keys(origin.items))
    )


def _order_mail(origin: Origin, events: Iterable[ParcelEvent]) -> bool:
    """Return True for an order's e-mail that names no package of the order."""
    events = list(events)
    return (
        _names_only_order(origin)
        and bool(events)
        and all(event.kind is MailKind.ORDER for event in events)
    )


def _order_closing(origin: Origin, events: Iterable[ParcelEvent]) -> bool:
    """Return True for news that a package of an order, which it doesn't
    name by a number or reference, was delivered or returned.

    The items it lists, if any, tell the package only when they fit one of
    the order's parcels alone (see :func:`_fitting`).
    """
    events = list(events)
    return (
        _names_only_order(origin, items=True)
        and bool(events)
        and all(
            event.status in (ParcelStatus.DELIVERED, ParcelStatus.RETURNED)
            for event in events
        )
    )


def _delivered_unnamed(origin: Origin, events: Iterable[ParcelEvent]) -> bool:
    """Return True for news that an order was delivered that names no
    carrier's package, as Amazon's "Delivered" for a shipment whose
    "Shipped" came late. It never joins a package that hasn't come by the
    shop and the day: it waits as a parcel of its own, and pairs once the
    carrier says the package came (see :func:`_pair_by_day`, #51).
    """
    return (
        not origin.tracking_number
        and not origin.reference
        and any(event.status is ParcelStatus.DELIVERED for event in events)
    )


def _fill_id(message: str) -> str:
    """Return the ID of the local AI's fill of an e-mail (see convert)."""
    return f"msg:{message}{FILL_ORIGIN_SUFFIX}"


def _companions(parcel: Parcel, origin: Origin) -> set[str]:
    """Return an origin and the local AI's fill of its e-mail, in a parcel."""
    ids = {origin.id}
    if origin.message is not None:
        ids.add(_fill_id(origin.message))
    return ids & parcel.origins.keys()


def _closing_ids(parcel: Parcel, among: Collection[str] | None = None) -> set[str]:
    """Return a parcel's news without a package that it was delivered or
    returned (see :func:`_order_closing`), of the origins ``among`` when
    given, with the local AI's fills of those e-mails."""
    ids: set[str] = set()
    for oid, origin in parcel.origins.items():
        if (among is None or oid in among) and _order_closing(
            origin, (event for event in parcel.events if event.origin == oid)
        ):
            ids |= _companions(parcel, origin)
    return ids


def _movable(parcel: Parcel, oid: str, *, closing: bool = False) -> bool:
    """Return True for an order's e-mail that only its order put in a parcel.

    See :attr:`Origin.by_order`. With ``closing``, news that a package of
    the order was delivered or returned instead (see :func:`_order_closing`).
    Not when the local AI's fill of it names a number, or an order's e-mail
    whose fill names items: that's about a package. A closing's items fit
    packages (see :func:`_named_items`).
    """
    origin = parcel.origins[oid]
    names = _order_closing if closing else _order_mail
    if not origin.by_order or not names(
        origin, (event for event in parcel.events if event.origin == oid)
    ):
        return False
    fill = _fill_of(parcel, origin)
    return fill is None or (
        not fill.tracking_number and (closing or not _item_keys(fill.items))
    )


def _fill_of(parcel: Parcel, origin: Origin) -> Origin | None:
    """Return the local AI's fill of an e-mail in a parcel, if it's there."""
    if origin.message is None:
        return None
    return parcel.origins.get(_fill_id(origin.message))


def _named_items(parcel: Parcel, origin: Origin) -> set[str]:
    """Return the items an e-mail in a parcel names.

    What the parser found, else what the local AI's fill of it read.
    """
    if items := _item_keys(origin.items):
        return items
    fill = _fill_of(parcel, origin)
    return _item_keys(fill.items) if fill is not None else set()


def _order_items(parcel: Parcel, *, read: bool = True) -> set[str]:
    """Return the items that tell which of its order's packages a parcel is.

    For a parcel without a number or shipment, the items that its news
    without a package, that it was delivered or returned, names (see
    :func:`_order_closing`), when that names any: the order's e-mails list
    every package's items. Otherwise, the parcel's items. Without ``read``,
    only what a parser or the user found counts: the local AI may misread
    items.
    """
    if not read:
        found = {
            oid
            for oid, origin in parcel.origins.items()
            if origin.source is not Source.AI
        }
        return _order_items(_side(parcel, found)) if found else set()
    items = _item_keys(parcel.state.items)
    if _tracked(parcel):
        return items
    closing: set[str] = set()
    for oid, origin in parcel.origins.items():
        if _order_closing(origin, (e for e in parcel.events if e.origin == oid)):
            closing |= _named_items(parcel, origin)
    return closing or items


def _fixed_items(fixed: Iterable[Origin]) -> set[str]:
    """Return the items that ``fixed`` (see :func:`_fixed`) say a parcel holds.

    As the parcel's state tells them (see derive_state): a shipment's
    e-mails list what its package holds, and what a parser or the user
    found replaces what the AI read.
    """
    with_items = [origin for origin in fixed if origin.items]
    listed = [
        origin for origin in with_items if origin.source is not Source.AI
    ] or with_items
    shipped = [
        origin
        for origin in listed
        if origin.tracking_number or origin.amazon_shipment_id
    ]
    return _item_keys(item for origin in shipped or listed for item in origin.items)


def _fixed(parcel: Parcel, origin: Origin) -> list[Origin]:
    """Return what tells what a parcel was, to place an order's e-mail.

    That's its origins but the e-mail itself, and the order's e-mails sent
    after it that only their order put there: they weren't known when it
    was sent, and are placed after it.
    """
    leaving = _companions(parcel, origin)
    mark = (origin.time, origin.id)
    for oid, other in parcel.origins.items():
        if oid not in leaving and (other.time, oid) > mark and _movable(parcel, oid):
            leaving |= _companions(parcel, other)
    return [other for oid, other in parcel.origins.items() if oid not in leaving]


def _anchors(fixed: Sequence[Origin]) -> list[Origin]:
    """Return the origins that date a parcel: the user's only without others."""
    return [origin for origin in fixed if origin.source is not Source.MANUAL] or list(
        fixed
    )


def _fixed_keys(parcel: Parcel, fixed: Iterable[Origin]) -> set[str]:
    """Return the order keys of a parcel's fixed origins (see :func:`_fixed`)."""
    merchant = parcel.state.merchant
    keys = {key for origin in fixed for key in origin_order_keys(origin, merchant)}
    if (typed := typed_order_key(parcel)) is not None:
        keys.add(typed)
    return keys


def _open_then(parcel: Parcel, fixed: Collection[str], when: datetime) -> bool:
    """Return True when no news among ``fixed`` had closed a parcel by ``when``."""
    return (parcel.archived is None or parcel.archived > when) and not any(
        event.origin in fixed
        and not event.inferred
        and event.time <= when
        and event.status in _CLOSED
        for event in parcel.events
    )


def _untracked_then(
    parcel: Parcel, fixed: Iterable[Origin], when: datetime | None = None
) -> bool:
    """Return True when no origin among ``fixed`` had numbered a parcel by
    ``when``, or at all with None.

    A number typed as the order's isn't a tracking number.
    """
    state = parcel.state
    typed = plain_number(state.typed_number) if state.typed_order else None
    return not any(
        (when is None or origin.time <= when)
        and (
            bool(origin.amazon_shipment_id)
            or (
                bool(origin.tracking_number)
                and not (
                    origin.source is Source.MANUAL
                    and plain_number(origin.tracking_number) == typed
                )
            )
        )
        for origin in fixed
    )


def _open_when_sent(parcels: Mapping[str, Parcel], origin: Origin) -> list[str]:
    """Return the parcels Parcels knew of, still open, when ``origin`` was sent.

    Only what didn't join by its order counts (see :func:`_fixed`), so the
    answer doesn't depend on the order e-mails were read in.
    """
    found: list[str] = []
    for pid, parcel in parcels.items():
        fixed = _fixed(parcel, origin)
        if any(anchor.time <= origin.time for anchor in _anchors(fixed)) and _open_then(
            parcel, {other.id for other in fixed}, origin.time
        ):
            found.append(pid)
    return found


def _a_package(parcel: Parcel, fixed: Sequence[Origin]) -> bool:
    """Return True when ``fixed`` (see :func:`_fixed`) tells that a parcel is
    one of its order's packages, not only the order.

    That's a number or shipment, not a number typed as the order's, or news
    that it shipped. A delay notice isn't such news.
    """
    if not _untracked_then(parcel, fixed):
        return True
    ids = {origin.id for origin in fixed}
    return any(
        event.origin in ids
        and event.status in _SHIPPED_STATUSES
        and event.kind is not MailKind.DELAYED
        for event in parcel.events
    )


def _pick_by_time(parcels: Mapping[str, Parcel], origin: Origin) -> str | None:
    """Pick the parcel of an order that ``origin``, which names only the
    order, is about.

    That's what Parcels knew when it was sent: the parcel last heard of
    before it, open and without a number then if any was, else the first
    heard of after it. Only what didn't join by its order counts (see
    :func:`_fixed`), so the pick doesn't depend on the order e-mails were
    read in.
    """
    if not parcels:
        return None
    fixed = {pid: _fixed(parcel, origin) for pid, parcel in parcels.items()}
    if not any(fixed.values()):
        fixed = {
            pid: [o for oid, o in parcel.origins.items() if oid != origin.id]
            for pid, parcel in parcels.items()
        }
    anchors = {pid: _anchors(found) for pid, found in fixed.items() if found}
    if not anchors:
        return min(parcels, key=lambda pid: (parcels[pid].created, pid))
    when = origin.time
    known = {
        pid: before
        for pid, found in anchors.items()
        if (before := [anchor for anchor in found if anchor.time <= when])
    }
    if not known:
        return min(
            anchors,
            key=lambda pid: (min((a.time, a.id) for a in anchors[pid]), pid),
        )
    open_then = [
        pid
        for pid in known
        if _open_then(parcels[pid], {o.id for o in fixed[pid]}, when)
    ]
    pool = [
        pid for pid in open_then if _untracked_then(parcels[pid], fixed[pid], when)
    ] or (open_then or list(known))
    last = {pid: max(anchor.time for anchor in known[pid]) for pid in pool}
    newest = max(last.values())
    return min(
        (pid for pid in pool if last[pid] == newest),
        key=lambda pid: (
            min(anchor.id for anchor in known[pid] if anchor.time == newest),
            pid,
        ),
    )


def _order_package(
    data: ParcelsData, origin: Origin, events: list[ParcelEvent]
) -> tuple[str | None, str | None]:
    """Return the order's open package that news with other items may be about.

    It's for news without a number when no parcel of its order has its
    items (see :func:`_order_pick`). The local AI may misread items, so its
    "delivered" belongs to the package that the news of the same order
    (sub-order) said was out for delivery, with the same carrier: the first
    value, a guess to flag. So is the order's only parcel, for other news,
    when it has no tracking number or shipment and only the local AI read
    the items that differ (see :func:`_misread_items`): news without a
    number may be another package than a tracked one, which its carrier's
    delivery would then close too. Otherwise, news that closes a package
    (delivered or returned) may still be about the order's only open
    package: the second value, which the user decides on (see
    :func:`_live_held`).
    """
    keys = origin_order_keys(origin)
    closed = _closed_at(events)
    candidates: dict[str, Parcel] = {}
    for key in keys:
        for parcel in order_parcels(data, key, include_archived=False):
            if (
                not _finished(parcel)
                and not _conflicts(parcel, origin)
                and not _heard_after(parcel, closed)
            ):
                candidates[parcel.id] = parcel
    statuses = {event.status for event in events}
    if origin.source is Source.AI and ParcelStatus.DELIVERED in statuses:
        out = [
            pid
            for pid, parcel in candidates.items()
            if parcel.state.status is ParcelStatus.OUT_FOR_DELIVERY
            and _same_carrier(origin.carrier, parcel.state.carrier)
            and _out_for(parcel, keys)
        ]
        if len(out) == 1:
            return out[0], None
    if (
        len(candidates) == 1
        and _untracked(only := next(iter(candidates.values())))
        and _misread_items(data, origin, events, only)
    ):
        return only.id, None
    closing = bool(statuses & {ParcelStatus.DELIVERED, ParcelStatus.RETURNED})
    if closing and len(candidates) == 1:
        return None, next(iter(candidates))
    return None, None


def _out_for(parcel: Parcel, keys: Collection[str]) -> bool:
    """Return whether news that named one of the orders ``keys`` sent it out."""
    for event in parcel.events:
        if event.status is not ParcelStatus.OUT_FOR_DELIVERY:
            continue
        origin = parcel.origins.get(event.origin) if event.origin else None
        if origin is not None and not origin_order_keys(
            origin, parcel.state.merchant
        ).isdisjoint(keys):
            return True
    return False


def _order_shape(key: str) -> str:
    """Return how the number of an order key is written (see order_shape)."""
    return order_shape(key.rpartition(":")[2])


def _carrier_orders(origins: Iterable[Origin], merchant: str | None) -> set[str]:
    """Return the keys of the orders only a carrier's own e-mails give."""
    shop: set[str] = set()
    carrier: set[str] = set()
    for origin in origins:
        keys = origin_order_keys(origin, merchant)
        (carrier if is_carrier_mail(origin) else shop).update(keys)
    return carrier - shop


def _orders_differ(
    one: set[str], loose_one: set[str], two: set[str], loose_two: set[str]
) -> bool:
    """Return True when two sides name different orders.

    ``one`` and ``two`` are each side's order keys, and ``loose_one`` and
    ``loose_two`` those only a carrier's own e-mails give (see
    :func:`_carrier_orders`). Such a number may be the shop's reference for
    the carrier, as GLS's "pedido": it confirms a match and never rules one
    out, unless it's written like the other side's order numbers, the same
    letters and digits in the same places (#54).
    """
    if not one or not two or one & two:
        return False
    shapes_one = {_order_shape(key) for key in one}
    shapes_two = {_order_shape(key) for key in two}
    firm_one = any(k not in loose_one or _order_shape(k) in shapes_two for k in one)
    firm_two = any(k not in loose_two or _order_shape(k) in shapes_one for k in two)
    return firm_one and firm_two


def _conflicts(parcel: Parcel, origin: Origin) -> bool:
    """Return True when a parcel and an origin can't be the same parcel.

    Different orders tell them apart, though not an order number only a
    carrier's own e-mail gives (see :func:`_orders_differ`, #54).
    """
    state = parcel.state
    if origin.tracking_number and state.tracking_number:
        return True
    if (
        origin.amazon_shipment_id
        and state.amazon_shipment_ids
        and origin.amazon_shipment_id not in state.amazon_shipment_ids
    ):
        return True
    origin_orders = origin_order_keys(origin)
    parcel_orders = parcel_order_keys(parcel)
    if _orders_differ(
        origin_orders,
        _carrier_orders([origin], None),
        parcel_orders,
        _carrier_orders(parcel.origins.values(), state.merchant),
    ):
        return True
    references = origin_reference_keys(origin)
    return bool(references) and _references_differ(
        references, parcel_reference_keys(parcel)
    )


def _reference_holders(data: ParcelsData, origin: Origin) -> list[Parcel]:
    """Return the parcels known by a shipment reference of an origin."""
    if not (keys := origin_reference_keys(origin)):
        return []
    return [
        parcel
        for parcel in data.parcels.values()
        if not keys.isdisjoint(parcel_reference_keys(parcel))
    ]


def _tracked(parcel: Parcel) -> bool:
    state = parcel.state
    return bool(state.tracking_number or state.amazon_shipment_ids)


def _reference_absorbable(
    data: ParcelsData, origin: Origin, exclude: set[str]
) -> set[str]:
    """Return the parcel without a number that a shipment's reference names.

    An e-mail with only the reference created it. When another tracked
    parcel has the reference too, it's unclear which one that e-mail was
    about, and the user decides (see :func:`reconcile`).
    """
    found: list[Parcel] = []
    for parcel in _reference_holders(data, origin):
        if parcel.id in exclude:
            continue
        if _tracked(parcel):
            return set()
        if parcel.archived is None and not _conflicts(parcel, origin):
            found.append(parcel)
    return {found[0].id} if len(found) == 1 else set()


def _by_reference(parcel: Parcel) -> set[str]:
    """Return the origins only a shipment's reference put in a package.

    E-mails with the reference and no number of their own, see
    :func:`_pair_by_reference`.
    """
    return {
        oid
        for oid, origin in parcel.origins.items()
        if origin.by_reference
        and not origin.tracking_number
        and not origin.amazon_shipment_id
    }


def _keep_where_put(parcel: Parcel) -> None:
    """Keep the e-mails that only a reference or an order placed where the
    user put them."""
    for origin in parcel.origins.values():
        origin.by_reference = False
        origin.by_order = False


@dataclass(slots=True)
class _Holder:
    """A package with a shipment's reference and a tracking number.

    ``own`` are its origins besides those only the reference put there:
    whether it holds the reference, and whether it was on its way, is
    judged by them alone.
    """

    parcel: Parcel
    own: frozenset[str]
    _own_side: Parcel | None = None

    @property
    def side(self) -> Parcel:
        if self._own_side is None:
            self._own_side = _side(self.parcel, self.own)
        return self._own_side


@dataclass(slots=True)
class _References:
    """The packages known by each shipment reference, and when it was first used.

    ``first`` is when the first e-mail with only the reference was sent,
    whichever parcel has it now.
    """

    holders: dict[ReferenceKey, list[_Holder]] = field(default_factory=dict)
    first: dict[ReferenceKey, datetime] = field(default_factory=dict)

    def candidates(self, unit: Parcel, keys: Iterable[ReferenceKey]) -> list[_Holder]:
        """Return the packages that e-mails with only these references may be about."""
        found: dict[str, _Holder] = {}
        for key in keys:
            for holder in self.holders.get(key, ()):
                if holder.parcel.id not in found and not _parcels_conflict(
                    unit, holder.side
                ):
                    found[holder.parcel.id] = holder
        return list(found.values())

    def since(self, unit: Parcel, keys: Iterable[ReferenceKey]) -> datetime:
        """Return when the first e-mail with only one of these references was sent."""
        times = [self.first[key] for key in keys if key in self.first]
        return min(times) if times else min(o.time for o in unit.origins.values())


def _references(data: ParcelsData) -> _References:
    """Index the packages and the e-mails with only a shipment reference."""
    found = _References()

    def used(unit: Parcel, origins: Iterable[Origin]) -> None:
        for origin in origins:
            for key in origin_reference_keys(origin, unit.state.merchant):
                if key not in found.first or origin.time < found.first[key]:
                    found.first[key] = origin.time

    for parcel in data.parcels.values():
        if not parcel_reference_keys(parcel):
            continue
        if not _tracked(parcel):
            if parcel.archived is None:
                used(parcel, parcel.origins.values())
            continue
        marked = _by_reference(parcel)
        holder = _Holder(parcel, frozenset(parcel.origins.keys() - marked))
        if marked and parcel.archived is None:
            group = _side(parcel, marked)
            used(group, group.origins.values())
        side = holder.side if marked else parcel
        if side.state.tracking_number:
            for key in parcel_reference_keys(side):
                found.holders.setdefault(key, []).append(holder)
    return found


def _open_at(holder: _Holder, when: datetime) -> bool:
    """Return True when a package was on its way at that time, by its own news.

    A delivery Parcels only inferred doesn't count: news replaces it.
    """
    parcel = holder.parcel
    if parcel.archived is not None and parcel.archived <= when:
        return False
    side = holder.side
    events = [event for event in side.events if event.time <= when]
    if len(events) == len(side.events):
        return not side.state.terminal
    return not derive_state(replace(side, events=events, _state=None)).terminal


def _reference_choice(
    candidates: Sequence[_Holder], when: datetime
) -> tuple[_Holder | None, bool]:
    """Return the package e-mails with only its shipment's reference are about.

    The only one with the reference, which is certain; else the only one
    on its way when the first such e-mail was sent, a guess; else None.
    Returns the package and whether it's certain.
    """
    if len(candidates) == 1:
        return candidates[0], True
    if len(waiting := [h for h in candidates if _open_at(h, when)]) == 1:
        return waiting[0], False
    return None, False


def _reference_target(
    data: ParcelsData, origin: Origin
) -> tuple[str | None, str | None, bool, bool]:
    """Return the parcel that news with a shipment reference and no number is about.

    The only parcel without a number with the reference: the e-mails with
    only the reference stay together. Else the package of the shipment
    :func:`_reference_choice` picks, flagged so the user can undo it when
    it's a guess. Without one, the only parcel with the reference, else
    the only open one, flagged. Parcels that can't be the same as the
    e-mail's don't count. Returns the parcel, the reason when it's a
    guess, whether several parcels fit so that no other guess may pick one,
    and whether only the reference put it in a package.
    """
    if not (found := _reference_holders(data, origin)):
        return None, None, False, False
    holders = [parcel for parcel in found if not _conflicts(parcel, origin)]
    if (
        len(untracked := [p for p in holders if p.archived is None and not _tracked(p)])
        == 1
    ):
        return untracked[0].id, None, False, False
    keys = origin_reference_keys(origin)
    references = _references(data)
    packages = list(
        {
            holder.parcel.id: holder
            for key in keys
            for holder in references.holders.get(key, ())
            if not _conflicts(holder.side, origin)
        }.values()
    )
    if packages:
        since = min(
            [origin.time, *(references.first[k] for k in keys if k in references.first)]
        )
        choice, certain = _reference_choice(packages, since)
        if choice is None:
            return None, None, True, False
        return choice.parcel.id, None if certain else REASON_SAME_REFERENCE, False, True
    if not holders:
        return None, None, False, False
    if len(holders) == 1:
        return holders[0].id, None, False, False
    if (
        len(
            waiting := [
                p for p in holders if p.archived is None and not p.state.terminal
            ]
        )
        == 1
    ):
        return waiting[0].id, REASON_SAME_REFERENCE, False, False
    return None, None, True, False


def _heuristic_target(data: ParcelsData, contribution: Contribution) -> str | None:
    """Return the only open parcel of the same merchant the e-mail can be about.

    Its dates must overlap the e-mail's, and no other parcel of the merchant
    may be late, or due soon enough, to be the one instead. A parcel with
    other items, or another carrier, than the e-mail's isn't a candidate.
    Nor is an Amazon shipment the Parcel app follows for a carrier's e-mail
    about a package its tracking doesn't point to, when it points to some:
    see :func:`_points_away`. News that an order was delivered, naming no
    package, isn't weighed here: every candidate is still to come (see
    :func:`_delivered_unnamed`). Nor is a package first scanned over a day
    before the order shipped (see :func:`_shipped_too_late`). An open order
    of the shop without a day that could be in the package leaves the choice
    to the user (see :func:`_undated_rival`, #54).
    """
    origin = contribution.origin
    eta = _contribution_eta(contribution.events)
    wanted = merchant_key(origin.merchant)
    if not wanted or eta is None:
        return None
    incoming = _as_parcel(contribution)
    candidates = [
        parcel
        for parcel in data.parcels.values()
        if parcel.archived is None
        and not parcel.state.terminal
        and parcel.state.eta is not None
        and merchant_key(parcel.state.merchant) == wanted
        and _could_arrive(parcel.state.eta, eta.start, eta.end)
        and _same_carrier(parcel.state.carrier, origin.carrier)
        and not _conflicts(parcel, origin)
        and not _shipped_too_late(incoming, parcel)
        and not _shipped_too_late(parcel, incoming)
    ]
    if candidates and (items := _item_keys(origin.items)):
        noise = _noise_items(data.parcels.values())
        candidates = [
            parcel
            for parcel in candidates
            if not _different_items(items, _item_keys(parcel.state.items), noise)
        ]
    if len(candidates) != 1:
        return None
    only = candidates[0]
    if not (only.state.eta and _overlap(only.state.eta, eta)):
        return None
    package = incoming if origin.tracking_number else only
    if _undated_rival(data, package, {only.id}):
        return None
    return None if _points_away(data, only, contribution) else only.id


def _as_parcel(contribution: Contribution) -> Parcel:
    """Return the parcel an e-mail would make on its own."""
    origin = contribution.origin
    return Parcel(
        id=_INCOMING,
        created=origin.time,
        updated=origin.time,
        origins={origin.id: origin},
        events=list(contribution.events),
        private=contribution.private,
    )


def _points_away(
    data: ParcelsData, shipment: Parcel, contribution: Contribution
) -> bool:
    """Return whether a shipment's tracking points away from an e-mail's package.

    The e-mail is weighed as the carrier's package it would make on its
    own. Amazon's tracking of the shipment, which the Parcel app follows,
    points to some packages, see :func:`_pointed`, and not to that one.
    """
    if not _is_shipment(shipment):
        return False
    package = _as_parcel(contribution)
    if not _is_box(package):
        return False
    found = _pointed(shipment, [*_boxes(data), package], _apart_checker(data))
    return bool(found) and package.id not in found


# --- One number: a parcel's tracking number, another's order ---------------------

# What an origin gives as an order or a reference is compared with tracking
# numbers from this length: a shorter one is a shop's own number.
ORDER_NUMBER_MIN_LENGTH = 8


def tracking_format(number: str, carrier: str | None) -> bool:
    """Return True when a number is in a carrier's documented tracking format.

    The carrier's, or without one the carrier its format names (see
    detect_carrier), check digit included where the format has one (see
    validate_tracking_number). A carrier whose format Parcels doesn't know
    has none: any number would fit it.
    """
    number = normalize_tracking_number(number)
    if not carrier or carrier == "other":
        carrier = detect_carrier(number)
    if not carrier:
        return False
    if not (
        carrier in CARRIER_PATTERNS or is_s10(number) or ups_check_digit_ok(number)
    ):
        return False
    return validate_tracking_number(number, carrier)


def orders_as_numbers(origin: Origin) -> set[str]:
    """Return what an origin gives as its orders or its shipment's reference,
    as tracking numbers compare.

    A shop's e-mail, or the local AI's reading of a carrier's, may give the
    carrier's tracking number as an order number ("Encomenda 12345678901"):
    see :func:`_pair_by_number`. Only for an origin without a tracking
    number of its own, and never Paack's references: they name a shipment,
    which all its packages share. A carrier's own e-mail with a tracking
    number of its own gives the numbers it names the parcel by besides it,
    as GLS Portugal's "pedido" (see carrier_named_numbers, #37).
    """
    if _paack_stem(origin):
        return set()
    if origin.tracking_number:
        return set(carrier_named_numbers(origin))
    values = [*origin.order_numbers]
    if origin.reference:
        values.append(origin.reference)
    return {
        key
        for value in values
        if len(key := number_key_text(value)) >= ORDER_NUMBER_MIN_LENGTH
    }


def parcel_orders_as_numbers(parcel: Parcel) -> set[str]:
    """Return what a parcel's origins give as orders or references, as
    tracking numbers compare (see :func:`orders_as_numbers`)."""
    found: set[str] = set()
    for origin in parcel.origins.values():
        found |= orders_as_numbers(origin)
    return found


def _number_carriers(parcel: Parcel, number: str) -> set[str | None]:
    """Return the carriers a parcel gives a tracking number with.

    As its e-mails, trackers or the user said, also a carrier the user
    corrected: None for none, or "Other". Not the one its format names.
    """
    stated = {
        origin.carrier
        for origin in parcel.origins.values()
        if origin.carrier and origin.carrier != "other"
    }
    found: set[str | None] = {
        origin.carrier if origin.carrier in stated else None
        for origin in parcel.origins.values()
        if origin.tracking_number and number_key_text(origin.tracking_number) == number
    }
    state = parcel.state
    if (
        state.tracking_number
        and number_key_text(state.tracking_number) == number
        and state.carrier in stated
    ):
        found.add(state.carrier)
    return found


def _number_join(tracked: Parcel, ordered: Parcel, number: str) -> bool | None:
    """Return whether a number makes two parcels one.

    ``tracked`` has the number as its tracking number, ``ordered`` gives it
    as an order or a reference. True when their carriers agree, or one has
    none, and the number is in the carrier's documented format (see
    :func:`tracking_format`); when no side says whose number it is, as with
    "Other", in a format with a check digit (see check_digit_ok). False, for
    the user to say, when only the format is missing; when ``ordered`` gives
    another number of that carrier's that ``tracked`` doesn't have, as an
    order sent in two packages does ("Volumes: 620417393436 e 620417393016"):
    it may be either. A private parcel joins someone else's e-mail as any
    parcel does: its people stay its own (see :func:`joined_owners`, #33).
    None when their carriers differ, or anything else tells them apart, such
    as another tracking number or other orders. Not their shops: a
    marketplace's carrier names the seller
    ("Exemplo Bricolage" and "EXAMPLE SUPPLY (EXEMPLO)"). A number typed by
    hand that may be the order's is the typed order's to weigh (see
    :func:`typed_order_key`).
    """
    typed = tracked.state.typed_number
    if typed and number_key_text(typed) == number:
        return None
    named = detect_carrier(number)
    other = ordered.state.carrier if ordered.state.carrier != "other" else None
    family = carrier_family(other or named)
    agreeing = [
        carrier
        for carrier in _number_carriers(tracked, number)
        if family is None
        or carrier_family(carrier or named) is None
        or carrier_family(carrier or named) == family
    ]
    if not agreeing or _parcels_conflict(tracked, ordered, numbers=True, shared=number):
        return None

    def fits(value: str, carrier: str | None) -> bool:
        given = carrier or other
        return tracking_format(value, given) if given else check_digit_ok(value)

    formats = [carrier for carrier in agreeing if fits(number, carrier)]
    if not formats:
        return False
    held = {key.number for key in parcel_numbers(tracked)}
    return not any(
        fits(value, carrier)
        for value in parcel_orders_as_numbers(ordered) - held - {number}
        for carrier in formats
    )


def _shops_differ(parcels: Collection[Parcel]) -> bool:
    """Return True when two of the parcels name shops, and no name of one is in
    the other's: "Exemplo Bricolage" and "EXEMPLO BRICOLAGE PORTUGAL" are one
    shop, "Wook" and "Yoox" two."""
    named = [keys for parcel in parcels if (keys := _shop_keys(parcel))]
    return any(
        not any(a in b or b in a for a in one for b in two)
        for index, one in enumerate(named)
        for two in named[index + 1 :]
    )


def _number_held_apart(data: ParcelsData, number: str) -> bool:
    """Return True when the user keeps a parcel with a number as its tracking
    number apart from one with it as an order or a reference."""
    if not _kept_apart_pairs(data):
        return False
    apart = _apart_checker(data)
    holders = [
        parcel
        for parcel in data.parcels.values()
        if any(key.number == number for key in parcel_numbers(parcel))
    ]
    return any(
        apart(holder, parcel)
        for parcel in data.parcels.values()
        if number in parcel_orders_as_numbers(parcel)
        for holder in holders
    )


def _number_targets(data: ParcelsData, contribution: Contribution) -> set[str]:
    """Return the parcels an e-mail joins because one of them has as its
    tracking number what the other gives as an order or a reference.

    When the number makes them one (see :func:`_number_join`): as a key,
    in either order of arrival. Not a parcel the user keeps the e-mail
    apart from, nor when the user keeps a parcel with the number as its
    tracking number apart from one with it as an order.
    """
    origin = contribution.origin
    own = number_key_text(origin.tracking_number) if origin.tracking_number else ""
    given = orders_as_numbers(origin)
    if not own and not given:
        return set()
    incoming = _as_parcel(contribution)
    found: dict[str, str] = {}
    for pid, parcel in data.parcels.items():
        if (
            own
            and own in parcel_orders_as_numbers(parcel)
            and _number_join(incoming, parcel, own)
        ):
            found[pid] = own
        for number in given:
            if any(
                key.number == number for key in parcel_numbers(parcel)
            ) and _number_join(parcel, incoming, number):
                found[pid] = number
    if len(found) > 1:
        # Several parcels match: which one it is is the user's to say.
        return set()
    return {
        pid
        for pid, number in found.items()
        if not kept_apart_from(data, (origin.id,), data.parcels[pid])
        and not _number_held_apart(data, number)
    }


def _pair_by_number(
    data: ParcelsData,
    pool: Iterable[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
    *,
    suggest: bool = True,
) -> int:
    """Join parcels where one's tracking number is the other's order number.

    A shop's e-mail, or the local AI's reading of a carrier's, may give the
    carrier's tracking number as an order number or the shipment's
    reference. A parcel of the pool and another that has that number as its
    tracking number are one when the number makes them one (see
    :func:`_number_join`): joined as by a key, in either order of arrival,
    not as a guess. When only the carrier's format is missing, the user gets
    a suggestion, with ``suggest``. Pairs the user keeps apart stay apart.
    Returns how many parcels joined.
    """
    wanted = {parcel.id for parcel in pool}
    joined = 0
    while pair := _number_pair(data, wanted, apart, joinable=True):
        target, other = sorted(pair, key=lambda parcel: (parcel.created, parcel.id))
        _join_by_number(data, target, other, now, result)
        wanted.add(target.id)
        joined += 1
    if suggest:
        offered: set[frozenset[str]] = set()
        for tracked, ordered in _number_pairs(data, wanted, apart, joinable=False):
            if (
                ordered.archived is None
                and (pair_ids := frozenset((tracked.id, ordered.id))) not in offered
            ):
                offered.add(pair_ids)
                result.suggestions.append(
                    _suggestion(tracked, [ordered], None, REASON_SAME_NUMBER)
                )
    return joined


def _number_pairs(
    data: ParcelsData,
    wanted: Collection[str],
    apart: Callable[[Parcel, Parcel], bool],
    *,
    joinable: bool,
) -> Iterator[tuple[Parcel, Parcel]]:
    """Yield the pairs a number makes one (``joinable``), or that only the
    carrier's format keeps from it, with at least one parcel in ``wanted``:
    the parcel with the tracking number first. Not when the user keeps a
    parcel with the number as its tracking number apart from one with it as
    an order, as e-mails are joined (see :func:`_number_targets`)."""
    wanted_ids = set(wanted)
    tracked: dict[str, dict[str, Parcel]] = defaultdict(dict)
    givers: dict[str, set[str]] = defaultdict(set)
    for parcel in data.parcels.values():
        for key in parcel_numbers(parcel):
            tracked[key.number][parcel.id] = parcel
        for number in parcel_orders_as_numbers(parcel):
            givers[number].add(parcel.id)
    held: dict[str, bool] = {}
    for parcel in sorted(data.parcels.values(), key=lambda p: (p.created, p.id)):
        given = sorted(parcel_orders_as_numbers(parcel))
        named = {
            holder.id: holder
            for number in given
            for holder in tracked.get(number, {}).values()
            if holder.id != parcel.id
        }
        if len(named) > 1 and _shops_differ(named.values()):
            # Its numbers are packages whose carriers name different shops:
            # it is none of them for sure (#32).
            continue
        for number in given:
            holders = tracked.get(number, {})
            # Several parcels with the number, or giving it: the user says.
            several = len(holders) > 1 or len(givers[number] - holders.keys()) > 1
            for holder in holders.values():
                if (
                    holder.id == parcel.id
                    or not {holder.id, parcel.id} & wanted_ids
                    or apart(holder, parcel)
                ):
                    continue
                if number not in held:
                    held[number] = _number_held_apart(data, number)
                if held[number]:
                    continue
                how = _number_join(holder, parcel, number)
                if how and several:
                    how = False
                if how is joinable:
                    yield holder, parcel


def _number_pair(
    data: ParcelsData,
    wanted: Collection[str],
    apart: Callable[[Parcel, Parcel], bool],
    *,
    joinable: bool,
) -> tuple[Parcel, Parcel] | None:
    return next(_number_pairs(data, wanted, apart, joinable=joinable), None)


def _join_by_number(
    data: ParcelsData, target: Parcel, other: Parcel, now: datetime, result: Reconciled
) -> None:
    """Merge ``other`` into ``target``, which a shared number makes one.

    As a key joins them: no guess to undo, though the user may split them.
    The merged parcel stays archived only when it was and nothing open that
    isn't finished joined it.
    """
    joining_open = other.archived is None
    merge_parcels(data, target.id, (other.id,), now, keep_archived=True)
    if (
        target.archived is not None
        and joining_open
        and not target.state.terminal
        and not target.not_mine
    ):
        target.archived = None
    result.changed.add(target.id)
    result.removed.add(other.id)


def _normalise(origin: Origin) -> None:
    if origin.tracking_number:
        origin.tracking_number = normalize_tracking_number(origin.tracking_number)
    if origin.amazon_shipment_id:
        origin.amazon_shipment_id = origin.amazon_shipment_id.strip()
    if origin.reference:
        origin.reference = origin.reference.strip() or None
    if origin.source is not Source.MANUAL and origin.items:
        # "Item 1" names no item: it would make the parcel seem another one.
        origin.items = tuple(i for i in origin.items if not is_placeholder_item(i))


def _record_orders(
    data: ParcelsData,
    parcel: Parcel,
    now: datetime,
    origin_id: str | None = None,
    placed: datetime | None = None,
) -> None:
    """Make sure every order of a parcel has a record.

    A short order number only has a key once the merchant is known, which can
    come from a later e-mail or from the user, so every change that can set
    the merchant records the parcel's orders again. ``placed`` is the order
    date given by the e-mail of ``origin_id``.
    """
    fallback = parcel.state.merchant
    for origin in parcel.origins.values():
        merchant = origin.merchant or fallback
        when = placed if origin.id == origin_id else None
        for number in origin.order_numbers:
            if not (key := order_key(merchant, number)):
                continue
            if (order := data.orders.get(key)) is None:
                data.orders[key] = Order(
                    key=key,
                    number=number,
                    merchant=merchant,
                    placed_at=when,
                    created=now,
                )
                continue
            if when and (order.placed_at is None or when < order.placed_at):
                order.placed_at = when
            if merchant and not order.merchant:
                order.merchant = merchant


@one_day()
def apply_contribution(
    data: ParcelsData,
    contribution: Contribution,
    now: datetime,
    *,
    keep_closed: bool = False,
) -> Applied:
    """Add an origin and its events to the parcel it belongs to.

    Applying the same contribution again replaces the earlier one, so
    reprocessing an e-mail or a repeated 17TRACK sync is harmless. An
    order's e-mail, or one read again with ``keep_closed``, isn't news about
    the parcel: an archived or finished parcel stays as it is, with the
    delivery Parcels inferred.
    """
    origin = contribution.origin
    _normalise(origin)
    _brand_carrier(origin)
    _name_merchant(data, origin)
    _name_shop_elsewhere(data, origin, now)
    if origin.confirmed:
        _accept_order_news(data, contribution)
    elif _order_closing(origin, contribution.events) and not _number_targets(
        data, contribution
    ):
        # Decided when it's read: read again, the e-mail keeps what was
        # decided (see below), which only reconciling takes back.
        origin.order_came = order_came_now(data, origin, contribution.events)
    events = contribution.events
    for event in events:
        event.origin = origin.id

    strong = {
        pid for pid, parcel in data.parcels.items() if origin.id in parcel.origins
    }
    if contribution.parcel in data.parcels:
        strong.add(contribution.parcel)
    if contribution.anchor is not None and not strong:
        strong = {
            pid
            for pid, parcel in data.parcels.items()
            if contribution.anchor in parcel.origins
        }
        if not strong:
            return Applied(parcel_id=None)
    weak: set[str] = set()
    loose: set[str] = set()
    if number := origin_number(origin):
        for pid, parcel in data.parcels.items():
            for entry in parcel_numbers(parcel):
                if entry.number != number.number:
                    continue
                if is_s10(number.number) or (
                    number.family is not None and entry.family == number.family
                ):
                    strong.add(pid)
                elif number.family is None or entry.family is None:
                    weak.add(pid)
                else:
                    loose.add(pid)
    if origin.amazon_shipment_id:
        strong |= _shipment_targets(data, origin, strong)
    if contribution.anchor is None:
        strong |= _number_targets(data, contribution)

    targets = set(strong)
    reason: str | None = None
    ambiguous = False
    # The order's open package that news with other items may be about: the
    # user decides when nothing else takes it (see _order_package()).
    order_guess: str | None = None
    # Guesses not made because they would put a private parcel together with
    # someone else's: the user gets a suggestion instead (see hold_guess()).
    held: list[tuple[str, str]] = []
    refused: set[str] = set()

    def allowed(pid: str, why: str) -> bool:
        if _may_join(data, contribution, targets, pid):
            return True
        held.append((pid, why))
        refused.add(pid)
        return False

    if not targets and weak:
        targets = {_most_recent(data, weak)}
    if (
        not targets
        and loose
        and number is not None
        and len(number.number) >= LOOSE_MIN_LENGTH
    ):
        if allowed(pick := _most_recent(data, loose), REASON_SAME_NUMBER):
            targets = {pick}
            reason = REASON_SAME_NUMBER
        else:
            ambiguous = True
    placed = contribution.anchor is not None and origin.source is Source.PARCELAPP
    # The e-mails with only a shipment's reference that join a package of it
    # now: they don't say which package they were about, so reconciling may
    # move them to another (see _pair_by_reference()).
    stems: set[str] = set()
    marked = False
    # Only its order put the e-mail in the parcel (see _place_order_mail()).
    placed_by_order = False
    if (number or origin.amazon_shipment_id) and not placed:
        absorbed, guessed = _absorbable(data, origin, targets, events)
        absorbed = _not_kept_apart(data, absorbed, targets)
        guessed = _not_kept_apart(data, guessed, targets | absorbed)
        targets |= absorbed
        absorb_reason: str | None = None
        for pid in sorted(guessed - absorbed):
            if allowed(pid, REASON_SAME_ORDER):
                targets.add(pid)
                absorb_reason = REASON_SAME_ORDER
            else:
                ambiguous = True
        if guessed & absorbed:
            absorb_reason = REASON_SAME_ORDER
        referenced = _not_kept_apart(
            data, _reference_absorbable(data, origin, targets | refused), targets
        )
        targets |= referenced
        stems = {oid for pid in referenced for oid in data.parcels[pid].origins}
        if (
            not targets
            and not ambiguous
            and (same := _same_order_target(data, origin, events))
        ):
            if allowed(same, REASON_SAME_ORDER):
                targets = {same}
                absorb_reason = REASON_SAME_ORDER
            else:
                ambiguous = True
        if not targets and not ambiguous and (key := _typed_key(origin)):
            # A number typed as the order's: the order's only open parcel.
            # With several, the user says which (see _join_typed()).
            candidates = _typed_candidates(data, key)
            if len(candidates) == 1 and allowed(candidates[0].id, REASON_SAME_ORDER):
                targets = {candidates[0].id}
            elif candidates:
                ambiguous = True
        reason = reason or absorb_reason
    elif not targets:
        target, reason, ambiguous, marked = _reference_target(data, origin)
        if target is not None and reason is not None and not allowed(target, reason):
            target, reason, ambiguous, marked = None, None, True, False
        if target is None and not ambiguous and _order_closing(origin, events):
            # Which package it's about is the user's to say when it's held
            # back; meanwhile it's a note that closes nothing (#39).
            held_back, target = _closing_note(data, origin, events)
            if held_back and target is None:
                return Applied(parcel_id=None)
            placed_by_order = target is not None
        if (
            target is None
            and not ambiguous
            and _order_closing(origin, events)
            and len(
                _open_when_sent(
                    _fitting(
                        data,
                        _order_candidates(data, origin, events),
                        _item_keys(origin.items),
                        _order_context(data, origin, events),
                    ),
                    origin,
                )
            )
            > 1
        ):
            # Of several packages on their way that its items, if any, fit,
            # which one was delivered or returned: the user says (see
            # _merge_by_order()).
            ambiguous = True
        if target is None and not ambiguous:
            target = _order_only_target(data, origin, events)
            if target is None and (
                contribution.order_placed is not None or _cancels(events)
            ):
                # An order's e-mail, or its cancellation, about a parcel
                # already put away joins it: the order is known, so it isn't
                # a new parcel.
                target = _order_only_target(data, origin, events, include_archived=True)
            placed_by_order = target is not None
            if target is None:
                target, order_guess = _order_package(data, origin, events)
                if target is not None:
                    if allowed(target, REASON_SAME_ORDER):
                        reason = REASON_SAME_ORDER
                    else:
                        target, ambiguous = None, True
        if target is not None:
            targets = {target}
    if not targets and contribution.home in data.parcels:
        targets = {contribution.home}
    if (
        not targets
        and not ambiguous
        and not contribution.attach_only
        and not _delivered_unnamed(origin, events)
        and (heuristic := _heuristic_target(data, contribution))
        and allowed(heuristic, REASON_SAME_MERCHANT_ETA)
    ):
        targets = {heuristic}
        reason = REASON_SAME_MERCHANT_ETA
    if not targets and order_guess is not None:
        held.append((order_guess, REASON_SAME_ORDER))

    created = False
    merged: tuple[str, ...] = ()
    if targets:
        target_id = min(targets, key=lambda pid: (data.parcels[pid].created, pid))
        merged = tuple(sorted(targets - {target_id}))
        parcel = merge_parcels(data, target_id, merged, now) if merged else None
        parcel = parcel or data.parcels[target_id]
    else:
        if contribution.attach_only:
            # Nothing it belongs to.
            return Applied(parcel_id=None)
        has_number = bool(number or origin.amazon_shipment_id)
        statuses = {event.status for event in events if event.status}
        if (
            not has_number
            and statuses <= {ParcelStatus.CANCELLED}
            and statuses
            and not origin_order_keys(origin)
            and not origin_reference_keys(origin)
        ):
            # Nothing to cancel. A cancellation that names its order or
            # shipment is kept: their e-mails, read later, join it.
            return Applied(parcel_id=None)
        parcel = Parcel(id=new_id("p"), created=now, updated=now)
        data.parcels[parcel.id] = parcel
        created = True

    expected = parcel.state.eta
    keep = (keep_closed or contribution.order_placed is not None) and (
        parcel.archived is not None or parcel.state.terminal
    )
    if (existing := parcel.origins.get(origin.id)) is not None:
        origin.owners = tuple(sorted(set(existing.owners) | set(origin.owners)))
        origin.confirmed = origin.confirmed or existing.confirmed
        marked = marked or existing.by_reference
        origin.order_came = existing.order_came and not origin.confirmed
    origin.by_reference = marked
    # A delivery naming only its order, guessed onto the shop's only parcel
    # due then, is weighed again like one its order placed, once the order's
    # packages are known (see _place_order_mail()).
    guessed = reason == REASON_SAME_MERCHANT_ETA and _order_closing(origin, events)
    origin.by_order = (
        existing.by_order
        if existing is not None
        else placed_by_order or created or guessed
    ) and (_order_mail(origin, events) or _order_closing(origin, events))
    if contribution.private and not parcel.private:
        # Joined to a private order: its people's alone (#33).
        parcel.private_owners = tuple(sorted(set(origin.owners)))
    else:
        # News from someone else's mailbox joins it, not its people.
        fix_private_owners(parcel)
    parcel.origins[origin.id] = origin
    # News about the parcel replaces a delivery Parcels only inferred.
    parcel.events = [
        e for e in parcel.events if e.origin != origin.id and (keep or not e.inferred)
    ]
    if origin.message is not None:
        _place_undated(parcel, events, expected)
    parcel.events.extend(events)
    parcel.private = parcel.private or contribution.private
    if reason:
        parcel.auto_merged = (
            AutoMerge(origin=origin.id, at=now, reason=reason)
            if parcel.auto_merged is None
            else _grown(parcel.auto_merged, parcel, {origin.id})
        )
    parcel.touch(now)
    if stems and parcel.state.tracking_number:
        for oid in stems & parcel.origins.keys():
            parcel.origins[oid].by_reference = True
    if (
        parcel.archived is not None
        and not keep
        and not parcel.state.terminal
        and not parcel.not_mine
    ):
        # News about an archived parcel that isn't finished brings it back,
        # unless someone said it isn't for the home.
        parcel.archived = None
    _record_orders(data, parcel, now, origin.id, contribution.order_placed)
    for pid, why in held:
        if pid != parcel.id and (other := data.parcels.get(pid)) is not None:
            hold_guess(data, other.origins, (origin.id,), why)
    return Applied(
        parcel_id=parcel.id, created=created, merged=merged, auto_merged=reason
    )


def _may_share(
    private: bool,
    owners: Collection[str],
    other_private: bool,
    other_owners: Collection[str],
) -> bool:
    """Return True when a guess may put two sides in one parcel.

    A private side takes nothing of someone who isn't one of its owners:
    their e-mails and parcels would show it to them. What has no owner,
    such as a parcel added by hand, belongs to nobody else.
    """
    mine, theirs = set(owners), set(other_owners)
    if private and theirs - mine:
        return False
    return not (other_private and mine - theirs)


def _may_share_parcels(first: Parcel, second: Parcel) -> bool:
    """Return True when a guess may merge two parcels (see :func:`_may_share`).

    Never a private parcel and one that isn't: the merged parcel would be
    private, and the other's people would lose it (#38 round 1). Its
    owners are asked instead (see :func:`hold_guess`).
    """
    if first.private != second.private:
        return False
    return _may_share(
        first.private, first.state.owners, second.private, second.state.owners
    )


def may_guess_into(parcel: Parcel, owners: Collection[str]) -> bool:
    """Return True when a guess may add a public delivery of owners to a parcel.

    See :func:`_may_share`: a private parcel takes nobody else's.
    """
    return _may_share(False, owners, parcel.private, parcel.state.owners)


def _may_join(
    data: ParcelsData, contribution: Contribution, targets: Collection[str], pid: str
) -> bool:
    """Return True when a guess may add an e-mail to a parcel.

    The e-mail brings the parcels it surely belongs to, ``targets``, along.
    """
    private = contribution.private
    owners = set(contribution.origin.owners)
    shared = False
    for other_id in targets:
        if other_id != pid and (other := data.parcels.get(other_id)) is not None:
            private = private or other.private
            shared = shared or not other.private
            owners.update(other.state.owners)
    parcel = data.parcels[pid]
    if (private and not parcel.private) or (shared and parcel.private):
        # The merged parcel would be private: never by a guess (#38 round 1).
        return False
    return _may_share(private, owners, parcel.private, parcel.state.owners)


def _place_undated(
    parcel: Parcel, events: Iterable[ParcelEvent], expected: Eta | None
) -> None:
    """Date an e-mail's news that doesn't say when it happened.

    A survey after a delivery says it was delivered, not when. The news goes
    just after the parcel's latest dated news, or the start of its expected
    days, from no later than the e-mail: never later than it happened. With
    neither, its day isn't known either. News that gives only its day, such
    as "delivered on 4 November", stays on that day: just after the latest
    such time on it, else at its start.
    """
    pending = [
        event
        for event in events
        if event.undated
        and not event.dayless
        and event.by is not None
        and (event.timeless or event.time == event.by)
    ]
    if not pending:
        return
    known = [
        event.time
        for event in parcel.events
        if event.status is not None and not event.inferred and not event.undated
    ]
    if expected is not None:
        known.extend(
            dt_util.as_utc(dt_util.start_of_local_day(day))
            for day in (expected.start, expected.end)
        )
    for event in pending:
        if event.timeless:
            if before := [value for value in known if event.time <= value <= event.by]:
                event.time = min(max(before) + timedelta(microseconds=1), event.by)
        elif before := [value for value in known if value <= event.time]:
            event.time = max(before) + timedelta(microseconds=1)
        else:
            event.dayless = True


def fix_private_owners(parcel: Parcel) -> None:
    """Fix a private parcel's owners as they are, before news joins it (#33).

    One made private before 0.7.1 has none fixed: its owners are those its
    e-mails gave until then, and stay those.
    """
    if parcel.private and parcel.private_owners is None:
        parcel.private_owners = parcel.state.owners


def joined_owners(*parcels: Parcel) -> tuple[str, ...] | None:
    """Return the owners of parcels joined into one: only the private ones',
    whose people they are (#33); None when none is private."""
    private = [parcel for parcel in parcels if parcel.private]
    if not private:
        return None
    return tuple(sorted({owner for parcel in private for owner in parcel.state.owners}))


def merge_parcels(
    data: ParcelsData,
    target_id: str,
    other_ids: Iterable[str],
    now: datetime,
    *,
    keep_archived: bool = False,
    keep_inferred: bool = False,
) -> Parcel:
    """Merge parcels into ``target_id``; the others are deleted.

    The result is archived only when every parcel was, unless
    ``keep_archived`` keeps the target's own state, or when one of them isn't
    for the home. Inferred deliveries are dropped: they were guesses about
    one of the parcels. With ``keep_inferred``, only the others' are.
    """
    target = data.parcels[target_id]
    others = [data.parcels[pid] for pid in dict.fromkeys(other_ids) if pid != target_id]
    # A private parcel's people stay its own: the others' don't join them.
    private_owners = joined_owners(target, *others)
    # What the user merged into any of them can still be undone.
    target.hand_merged = HandMerge.join(
        target.hand_merged, *(other.hand_merged for other in others)
    )
    not_mine = [parcel for parcel in (target, *others) if parcel.not_mine]
    if not_mine:
        target.not_mine = True
        target.archived = target.archived or not_mine[0].archived or now
    elif not keep_archived and any(
        parcel.archived is None for parcel in (target, *others)
    ):
        target.archived = None
    for other in others:
        for origin_id, origin in other.origins.items():
            target.origins.setdefault(origin_id, origin)
        known = {event.id for event in target.events}
        target.events.extend(
            e
            for e in other.events
            if e.id not in known and not (keep_inferred and e.inferred)
        )
        target.private = target.private or other.private
        target.delivery_rejected = target.delivery_rejected or other.delivery_rejected
        target.home_events = home_events(target.home_events, other.home_events)
        # Who the user said each was for, or wasn't: a No stands.
        target.recipient_no = tuple(
            dict.fromkeys((*target.recipient_no, *other.recipient_no))
        )
        target.recipient_yes = target.recipient_yes or other.recipient_yes
        target.created = min(target.created, other.created)
        if target.auto_merged is None:
            target.auto_merged = other.auto_merged
        del data.parcels[other.id]
    if others and not keep_inferred:
        target.events = [event for event in target.events if not event.inferred]
    target.private_owners = private_owners
    target.touch(now)
    _record_orders(data, target, now)
    return target


def merge_by_hand(
    data: ParcelsData, target_id: str, other_ids: Iterable[str], now: datetime
) -> Parcel:
    """Merge parcels the user says are one, as :func:`merge_parcels` does.

    The e-mails that only a shipment's reference or their order placed stay
    where the user put them: reconciling no longer moves them to another
    package. Pairs the user kept apart that this merge joins are forgotten.
    What each parcel brought is noted, for Undo (see :func:`undo_hand_merge`),
    with each one's privacy and people.
    """
    groups = _origin_groups(data, (target_id, *other_ids))
    brought = _brought(data, target_id, other_ids)
    base = _hand_base(data.parcels[target_id])
    parcel = merge_parcels(data, target_id, other_ids, now)
    _note_hand_merge(parcel, brought, base, now)
    _keep_where_put(parcel)
    _forget_kept_apart(data, groups)
    return parcel


def _brought(
    data: ParcelsData, target_id: str, other_ids: Iterable[str]
) -> list[tuple[tuple[str, ...], MergeSide]]:
    """Return the origins each parcel merged into ``target_id`` brings itself,
    with its own privacy and people.

    What was merged into it by hand before is noted already, as its own; its
    own privacy and people are those before its first merge.
    """
    brought: list[tuple[tuple[str, ...], MergeSide]] = []
    for other_id in dict.fromkeys(other_ids):
        if other_id == target_id or (other := data.parcels.get(other_id)) is None:
            continue
        noted = other.hand_merged.all_origins if other.hand_merged else set()
        if own := tuple(sorted(oid for oid in other.origins if oid not in noted)):
            brought.append((own, _hand_base(other)[0]))
    return brought


def _hand_base(parcel: Parcel) -> tuple[MergeSide, tuple[str, ...]]:
    """Return a parcel's own privacy and people before its first merge by
    hand, with its own origins then (#49 review 5)."""
    record = parcel.hand_merged
    if record is not None and record.base is not None:
        return record.base, record.base_origins
    noted = record.all_origins if record is not None else set()
    return MergeSide.of(parcel), tuple(
        sorted(oid for oid in parcel.origins if oid not in noted)
    )


def _note_hand_merge(
    parcel: Parcel,
    brought: Sequence[tuple[tuple[str, ...], MergeSide]],
    base: tuple[MergeSide, tuple[str, ...]],
    now: datetime,
) -> None:
    """Note what a merge by hand put into a parcel, for Undo: each parcel's
    origins, privacy and people, the parcel's own before its first merge,
    and what it shows right after (#49 review 5)."""
    if not brought:
        return
    record = HandMerge.join(
        parcel.hand_merged,
        HandMerge(
            at=now,
            groups=tuple(origins for origins, _side in brought),
            sides=tuple(side for _origins, side in brought),
        ),
    )
    assert record is not None
    parcel.hand_merged = replace(
        record, base=base[0], base_origins=base[1], after=MergeSide.of(parcel)
    )


def undo_hand_merge(
    data: ParcelsData,
    parcel_id: str,
    now: datetime,
    origins: Collection[str] | None = None,
) -> Parcel | None:
    """Take apart what the user merged into a parcel by hand (#49).

    Each parcel merged in leaves as a parcel of its own, with the e-mails
    that share its tracking number or shipment, and those that came after
    the merge naming only its own keys (see :func:`_with_later_news`), and
    is kept apart from the rest, as an automatic merge's Undo does (see
    :func:`undo_auto_merge`). Each gets back its privacy and people, and so
    does the parcel that stays, unless the user changed them after the
    merge: that choice counts for both (#49 review 5), as Not mine said or
    taken back after it does. Else each gets back its own Not mine, with
    the archiving that came with it (#53). With ``origins``,
    only the parcels merged in that hold them leave, and the others can
    still be undone (#51). Returns the first parcel split off; None when
    nothing could leave.
    """
    parcel = data.parcels[parcel_id]
    record = parcel.hand_merged
    if record is None:
        return None
    pairs = _hand_pairs(parcel)
    parts = [part for part, _side in pairs]
    if origins is not None:
        chosen = _chosen(parts, origins)
        pairs = [pair for pair in pairs if any(pair[0] is part for part in chosen)]
        parts = chosen
        remaining = record.without(set().union(*parts))
    else:
        remaining = None
    now_side = MergeSide.of(parcel)
    after = record.after
    privacy = after is not None and now_side.privacy == after.privacy
    people = after is not None and now_side.people == after.people
    mine = after is not None and now_side.not_mine == after.not_mine
    parcel.hand_merged = remaining
    parcel.touch(now)
    sides = [side for _part, side in pairs]
    left: set[int] = set()

    def give_back(index: int, new: Parcel) -> None:
        left.add(index)
        if after is not None:
            side = sides[index]
            _give_side(new, side, now_side, privacy=privacy, people=people)
            own = side is not None and side.not_mine
            not_mine = own if mine else now_side.not_mine
            if not_mine:
                new.not_mine = True
                new.archived = new.archived or parcel.archived or now
            new.touch(now)

    first = _undo_split(data, parcel, parts, now, give_back)
    staying = [record.base]
    if remaining is not None:
        staying.extend(remaining.side(index) for index in range(len(remaining.groups)))
    # A part that couldn't leave, or a side not known, keeps what it has.
    if after is not None and len(left) == len(parts) and None not in staying:
        stays = MergeSide.joined(side for side in staying if side is not None)
        _give_side(parcel, stays, now_side, privacy=privacy, people=people)
        if mine and parcel.not_mine and not stays.not_mine:
            # Only a parcel that left wasn't for the home: this one is back
            # as it was.
            parcel.not_mine = False
            if not stays.archived:
                parcel.archived = None
        parcel.touch(now)
        if parcel.hand_merged is not None:
            parcel.hand_merged = replace(parcel.hand_merged, after=MergeSide.of(parcel))
    return first


def _give_side(
    parcel: Parcel,
    side: MergeSide | None,
    now_side: MergeSide,
    *,
    privacy: bool,
    people: bool,
) -> None:
    """Give a parcel back its privacy and people from before a merge by
    hand, or those the user chose for the merged parcel since (#49 review 5).

    Without ``privacy`` (``people``), the user changed them after the merge:
    the merged parcel's count for both sides. Unknown, a side keeps what it
    has.
    """
    privacy_side = side if privacy else now_side
    if privacy_side is not None:
        parcel.private = privacy_side.private
        parcel.private_owners = privacy_side.owners if privacy_side.private else None
    people_side = side if people else now_side
    if people_side is not None:
        parcel.recipient_yes = people_side.recipient_yes
        parcel.recipient_no = people_side.recipient_no


def auto_parts(parcel: Parcel) -> list[set[str]]:
    """Return the origins that leave a parcel when its guess is undone, one
    set per parcel that comes back (see :func:`undo_auto_merge`)."""
    return _undo_parts(parcel.auto_merged, parcel) if parcel.auto_merged else []


def is_hand_part(parcel: Parcel, origins: Collection[str]) -> bool:
    """Return whether origins are exactly what one merge by hand brought into
    a parcel, or the part its Undo takes (see :func:`hand_parts`)."""
    if (record := parcel.hand_merged) is None:
        return False
    moving = set(origins)
    return moving in [
        set(group) & parcel.origins.keys() for group in record.groups
    ] or moving in hand_parts(parcel)


def hand_parts(parcel: Parcel) -> list[set[str]]:
    """Return the origins that leave a parcel when the merges the user made
    are undone, one set per parcel merged in."""
    return [part for part, _side in _hand_pairs(parcel)]


def _hand_pairs(parcel: Parcel) -> list[tuple[set[str], MergeSide | None]]:
    """Return the origins each parcel merged in by hand takes when undone,
    with its privacy and people before the merge."""
    record = parcel.hand_merged
    if record is None:
        return []
    pairs = [
        (part, record.side(index))
        for index, group in enumerate(record.groups)
        if (part := set(group) & parcel.origins.keys())
    ]
    parts = [part for part, _side in pairs]
    _with_later_news(parcel, record, parts)
    _with_linked(parts, parcel)
    return pairs


def _with_later_news(parcel: Parcel, record: HandMerge, parts: list[set[str]]) -> None:
    """Add to each part the e-mails that came after the merge and name only
    its own order numbers, tracking numbers, shipments or references.

    One naming two sides, or none, stays with the parcel (#49 review 5); so
    do the user's edits, a delivery marked by hand included. Without the
    parcel's own origins before the merge, nothing is added.
    """
    if not record.base_origins:
        return
    before = set(record.base_origins) | record.all_origins
    edits = manual_origin_id(parcel.id)
    later = [oid for oid in parcel.origins if oid not in before and oid != edits]
    if not later:
        return
    keys = [_keys_of(parcel, part) for part in parts]
    staying = _keys_of(parcel, record.base_origins)
    for oid in later:
        named = _origin_keys(parcel.origins[oid])
        if not named or named & staying:
            continue
        sides = [index for index, part in enumerate(keys) if named & part]
        if len(sides) == 1:
            parts[sides[0]].add(oid)


def _keys_of(parcel: Parcel, origins: Iterable[str]) -> set[str]:
    """Return the keys a parcel's origins name (see :func:`_origin_keys`)."""
    keys: set[str] = set()
    for oid in origins:
        if (origin := parcel.origins.get(oid)) is not None:
            keys |= _origin_keys(origin)
    return keys


def _origin_keys(origin: Origin) -> set[str]:
    """Return what an origin names its parcel by: order numbers, a tracking
    number, an Amazon shipment and a reference."""
    keys = set(origin_order_keys(origin))
    if number := _number_text(origin):
        keys.add(f"num:{number}")
    if origin.amazon_shipment_id:
        keys.add(f"shp:{shipment_base(origin.amazon_shipment_id)}")
    if origin.reference and (
        reference := re.sub(r"[^0-9A-Z]", "", origin.reference.upper())
    ):
        keys.add(f"ref:{reference}")
    return keys


def named_keys(parcel: Parcel) -> frozenset[str]:
    """Return what a parcel's origins name it by (see :func:`_origin_keys`).

    An order or a package that joins or leaves the parcel changes them; news
    of what it holds already doesn't.
    """
    return frozenset(_keys_of(parcel, parcel.origins))


def _chosen(parts: list[set[str]], origins: Collection[str]) -> list[set[str]]:
    """Return the parts that hold some of ``origins``; raise when none does."""
    chosen = [part for part in parts if not part.isdisjoint(origins)]
    if not chosen:
        raise DedupError("unknown_origin")
    return chosen


def split_problem(parcel: Parcel, moving: Collection[str]) -> str | None:
    """Return why origins can't move out of a parcel, or None when they can.

    Nothing to move, an origin that isn't the parcel's (or is the user's
    edits), nothing left behind, or the two sides share a tracking number
    or an Amazon shipment their numbers don't tell apart (the next e-mail
    would merge them again).
    """
    edit_id = manual_origin_id(parcel.id)
    if not moving:
        return "no_origins"
    if not set(moving) <= parcel.origins.keys() or edit_id in moving:
        return "unknown_origin"
    staying = [o for oid, o in parcel.origins.items() if oid not in moving]
    if not [o for o in staying if o.id != edit_id]:
        return "nothing_left"
    leaving = [parcel.origins[oid] for oid in moving]
    if any(_numbers_linked(origin, other) for origin in leaving for other in staying):
        return "shared_number"
    if _shipment_shared(leaving, staying):
        return "shared_shipment"
    return None


def split_parcel(
    data: ParcelsData, parcel_id: str, origin_ids: Iterable[str], now: datetime
) -> Parcel:
    """Move origins and their events out of a parcel into a new one.

    The user's edits stay with the original parcel, and the two parcels are
    kept apart, so reconciling doesn't merge them again. Raises DedupError
    when the split is impossible (see :func:`split_problem`). Splitting
    exactly what one merge by hand brought, or the part its Undo takes, is
    that Undo: the part, and the parcel that stays, get back their privacy
    and people (#49 review 5).
    """
    parcel = data.parcels[parcel_id]
    moving = set(origin_ids)
    if (problem := split_problem(parcel, moving)) is not None:
        raise DedupError(problem)
    if (
        is_hand_part(parcel, moving)
        and (undone := undo_hand_merge(data, parcel_id, now, moving)) is not None
    ):
        return undone
    new = _split(data, parcel, moving, now)
    keep_apart(data, parcel, new)
    return new


def _split(
    data: ParcelsData, parcel: Parcel, moving: Collection[str], now: datetime
) -> Parcel:
    """Move origins and their events out of a parcel into a new one.

    A private parcel's part stays private, its people those of its e-mails
    (#33): the rest keeps its own.
    """
    fix_private_owners(parcel)
    new = Parcel(id=new_id("p"), created=now, updated=now, private=parcel.private)
    for oid in sorted(moving):
        new.origins[oid] = parcel.origins.pop(oid)
    _keep_where_put(new)
    new.events = [event for event in parcel.events if event.origin in moving]
    parcel.events = [event for event in parcel.events if event.origin not in moving]
    if parcel.auto_merged and parcel.auto_merged.all_origins & set(moving):
        parcel.auto_merged = None
    if parcel.hand_merged is not None:
        parcel.hand_merged = parcel.hand_merged.without(moving)
    data.parcels[new.id] = new
    parcel.touch(now)
    new.touch(now)
    fix_private_owners(new)
    _record_orders(data, parcel, now)
    _record_orders(data, new, now)
    return new


def undo_auto_merge(
    data: ParcelsData,
    parcel_id: str,
    now: datetime,
    origins: Collection[str] | None = None,
    *,
    box_stays: bool = False,
) -> Parcel | None:
    """Undo a heuristic merge, returning the parcel that was split off.

    The origins that were linked by the heuristic leave together with every
    origin that shares their tracking number or shipment. When the flag has
    groups, such as Amazon shipments linked one by one to the package that
    carried them, each group leaves as its own parcel, and the first is
    returned; with ``origins``, only the groups that hold them leave, and
    the others stay to check (#51). With ``box_stays``, as when Parcels takes
    its own guess apart, the carrier's package keeps the parcel (see
    :func:`_leaving`). A guess that put a shop's order in a package by the
    shop's name gives the order back with the shop's later e-mails that name
    only it (see :func:`_later_order_mail`), its "delivered" too, as when
    Parcels takes such a guess back (#56). When nothing would be left
    behind, only the flag is cleared and None is returned. The parcels are
    then kept apart, so they aren't merged again.
    """
    parcel = data.parcels[parcel_id]
    flag = parcel.auto_merged
    if flag is None:
        return None
    parts = _undo_parts(flag, parcel)
    if origins is not None:
        parts = _chosen(parts, origins)
    parcel.auto_merged = None
    parcel.touch(now)
    if box_stays and len(parts) == 1 and origins is None:
        parts = [_leaving(parcel, parts[0])]
    if flag.reason in _SHOP_GUESSES and len(parts) == 1 and origins is None:
        [part] = parts
        moved = _side(parcel, part)
        stays = _side(parcel, parcel.origins.keys() - part)
        if moved.state.tracking_number:
            parts = [part - _later_order_mail(stays, moved)]
        else:
            parts = [part | _later_order_mail(moved, stays)]
    first = _undo_split(data, parcel, parts, now)
    if origins is not None:
        _shrink_flag(parcel, flag)
    return first


def _leaving(parcel: Parcel, part: set[str]) -> set[str]:
    """Return what leaves a parcel when Parcels takes its guess apart: the
    carrier's package keeps the parcel's ID (#51).

    When the guess put the package into an order, the order leaves instead,
    so devices that were told of the package hear no news of it again, and
    it isn't a parcel added. The user's edits stay with the ID: a parcel
    with edits keeps the order there.
    """
    rest = set(parcel.origins) - part
    if (
        not rest
        or manual_origin_id(parcel.id) in parcel.origins
        or not _side(parcel, part).state.tracking_number
        or _side(parcel, rest).state.tracking_number
        or split_problem(parcel, rest) is not None
    ):
        return part
    return rest


def _undo_split(
    data: ParcelsData,
    parcel: Parcel,
    parts: Sequence[set[str]],
    now: datetime,
    made: Callable[[int, Parcel], None] | None = None,
) -> Parcel | None:
    """Split each part off a parcel and keep it apart; return the first.

    A part that can't leave stays. When the parcel is a carrier's box, an
    order that leaves it may still be in it (see :func:`_record_undone`).
    ``made`` is told of each part that left, by its index, and its parcel.
    """
    first: Parcel | None = None
    box = _is_box(parcel)
    staying = frozenset(parcel.origins).difference(*parts)
    for index, part in enumerate(parts):
        try:
            new = split_parcel(data, parcel.id, part, now)
        except DedupError:
            continue
        if made is not None:
            made(index, new)
        if box and staying and not new.state.tracking_number:
            _record_undone(data, staying, new, now)
        first = first or new
    return first


@dataclass(frozen=True, slots=True)
class _Undone:
    """An order an Undo took out of a box (see :func:`_record_undone`)."""

    box: frozenset[str]
    order: frozenset[str]
    parcel_id: str | None = None
    # What the order showed then, see _told_state(), and when.
    told: tuple[str | None, ...] | None = None
    at: datetime | None = None


def _undone_entries(data: ParcelsData) -> list[_Undone]:
    """Return the orders an Undo took out of a box."""
    raw = data.engine.get(UNDONE_FROM_BOX)
    entries: list[_Undone] = []
    if not isinstance(raw, list):
        return entries
    for entry in raw:
        if isinstance(entry, dict):
            sides = [entry.get("box"), entry.get("order")]
            parcel_id = entry.get("parcel")
            told = entry.get("told")
            at = dt_from_str(entry.get("at"))
        else:
            sides = list(entry) if isinstance(entry, list | tuple) else []
            parcel_id = told = at = None
        if len(sides) != 2 or not all(isinstance(side, list | tuple) for side in sides):
            continue
        box, order = (frozenset(str(item) for item in side if item) for side in sides)
        if box and order:
            entries.append(
                _Undone(
                    box,
                    order,
                    parcel_id if isinstance(parcel_id, str) else None,
                    tuple(told) if isinstance(told, list | tuple) else None,
                    at,
                )
            )
    return entries


def _store_undone(data: ParcelsData, entries: Iterable[_Undone]) -> None:
    stored = [
        {
            "box": sorted(entry.box),
            "order": sorted(entry.order),
            "parcel": entry.parcel_id,
            "told": list(entry.told) if entry.told is not None else None,
            "at": dt_to_str(entry.at),
        }
        for entry in entries
    ]
    if stored:
        data.engine[UNDONE_FROM_BOX] = stored
    else:
        data.engine.pop(UNDONE_FROM_BOX, None)


def _told_state(parcel: Parcel) -> tuple[str | None, ...]:
    """Return what a parcel shows devices: its statuses and when it's due."""
    state = parcel.state
    eta = state.eta
    return (
        state.status.value,
        state.news_status.value,
        eta.start.isoformat() if eta is not None else None,
        eta.end.isoformat() if eta is not None else None,
    )


def _record_undone(
    data: ParcelsData, box: frozenset[str], order: Parcel, now: datetime
) -> None:
    """Remember that an Undo took an order out of a box: Undo takes out all
    the orders that joined by themselves, so the order may still be in it,
    and isn't offered to another package of the day without evidence. What
    it shows then was told with the box (see :func:`told_with_their_box`)."""
    entries = _undone_entries(data)
    entries.append(
        _Undone(box, frozenset(order.origins), order.id, _told_state(order), now)
    )
    _store_undone(data, entries)


def _undone_checker(data: ParcelsData) -> Callable[[Parcel], bool]:
    """Return a test for an order an Undo took out of a box."""
    taken = frozenset().union(*(entry.order for entry in _undone_entries(data)))

    def undone(order: Parcel) -> bool:
        return not taken.isdisjoint(order.origins)

    return undone


def _still_told(parcel: Parcel, told: tuple[str | None, ...], day: date) -> bool:
    """Return whether an order shows what it did when an Undo on ``day`` took
    it out of its box: the same statuses, and a date that still includes
    that day. The box's e-mail with a time window had left out the order's
    own date, which the Parcel app gives back at its next read: no news
    (#38 round 3)."""
    shows = _told_state(parcel)
    if shows[:2] != tuple(told[:2]):
        return False
    if shows[2:] == tuple(told[2:]):
        return True
    eta = parcel.state.eta
    return eta is not None and eta.start <= day <= eta.end


def told_with_their_box(data: ParcelsData, day: date) -> frozenset[str]:
    """Return the orders an Undo took out of a box on ``day`` with no news of
    their own since (#38 round 2).

    Devices were told of them that day as part of the box: until a carrier,
    Amazon's tracking or the user changes what one shows, its status or its
    day, it starts no activity and sends no alert of its own. A date that
    still includes that day isn't news (see :func:`_still_told`). The next
    day starts afresh.
    """
    told: set[str] = set()
    for entry in _undone_entries(data):
        parcel = data.parcels.get(entry.parcel_id) if entry.parcel_id else None
        if (
            parcel is not None
            and entry.told is not None
            and entry.at is not None
            and local_date(entry.at) == day
            and not parcel.state.tracking_number
            and not entry.order.isdisjoint(parcel.origins)
            and _still_told(parcel, entry.told, day)
        ):
            told.add(parcel.id)
    return frozenset(told)


def _undo_parts(flag: AutoMerge, parcel: Parcel) -> list[set[str]]:
    """Return the origins that leave a parcel on undo, one set per parcel.

    Each group of the flag is one, and its other origins one more. Each
    takes the origins that share its tracking number or shipment, unless
    another took them first.
    """
    present = flag.all_origins & parcel.origins.keys()
    grouped = {oid for group in flag.groups for oid in group}
    parts = [set(group) & present for group in flag.groups]
    parts.append(present - grouped)
    return _with_linked([part for part in parts if part], parcel)


def _with_linked(parts: list[set[str]], parcel: Parcel) -> list[set[str]]:
    """Add to each part the origins that share its tracking number or
    shipment, unless another part took them first."""
    taken = set().union(*parts)
    for part in parts:
        pending = [parcel.origins[oid] for oid in part]
        while pending:
            current = pending.pop()
            for oid, other in parcel.origins.items():
                if oid not in taken and _origins_linked(current, other):
                    part.add(oid)
                    taken.add(oid)
                    pending.append(other)
    return parts


def _undo_guesses(data: ParcelsData, parcel: Parcel, now: datetime) -> list[Parcel]:
    """Take a parcel's guesses back, offering them as suggestions instead.

    Like :func:`undo_auto_merge`, but the parts aren't kept apart: each is
    held as a guess (see :func:`hold_guess`), so the user can still merge it.
    Returns the parcels split off.
    """
    flag = parcel.auto_merged
    parcel.auto_merged = None
    parcel.touch(now)
    if flag is None:
        return []
    split: list[Parcel] = []
    for part in _undo_parts(flag, parcel):
        if split_problem(parcel, part) is not None:
            continue
        new = _split(data, parcel, part, now)
        hold_guess(data, parcel.origins, new.origins, flag.reason)
        split.append(new)
    return split


def remove_message(data: ParcelsData, message_hash: str, now: datetime) -> set[str]:
    """Remove what an e-mail contributed, e.g. before reprocessing it.

    Returns the IDs of the parcels that changed; parcels and returns left
    without e-mails are deleted.
    """
    remove_return_origins(data, message_hash, now)
    return remove_parcel_origins(data, message_hash, now)


def _message_origins(parcel: Parcel, message_hash: str) -> set[str]:
    """Return the IDs of the origins that an e-mail added to a parcel."""
    prefix = f"msg:{message_hash}#"
    return {
        oid
        for oid, origin in parcel.origins.items()
        if origin.message == message_hash or oid.startswith(prefix)
    }


def message_outputs(data: ParcelsData, message_hash: str) -> bool:
    """Return True when an e-mail is part of a parcel or a return."""
    return any(
        _message_origins(parcel, message_hash) for parcel in data.parcels.values()
    ) or any(message_hash in entry.origins for entry in data.returns.values())


def message_shells(data: ParcelsData, message_hash: str) -> tuple[ParcelShell, ...]:
    """Return what the parcels of an e-mail are, before it's read again.

    One shell per parcel holding the e-mail's origins: see ParcelShell.
    """
    shells: list[ParcelShell] = []
    for parcel in data.parcels.values():
        if not (own := _message_origins(parcel, message_hash)):
            continue
        fix_private_owners(parcel)
        rest = [origin for oid, origin in parcel.origins.items() if oid not in own]
        lost = all(origin.source is Source.MANUAL for origin in rest)
        flag = parcel.auto_merged
        shells.append(
            ParcelShell(
                id=parcel.id,
                created=parcel.created,
                origins=tuple(sorted(own)),
                numbers=tuple(
                    sorted(
                        (oid, number)
                        for oid in own
                        if (number := _number_text(parcel.origins[oid]))
                    )
                ),
                status=parcel.state.news_status,
                private=parcel.private,
                private_owners=parcel.private_owners,
                archived=parcel.archived,
                delivery_rejected=parcel.delivery_rejected,
                not_mine=parcel.not_mine,
                recipient_yes=parcel.recipient_yes,
                recipient_no=parcel.recipient_no,
                auto_merged=replace(flag) if flag is not None else None,
                hand_merged=parcel.hand_merged,
                lost=lost,
                kept_origins=tuple(
                    Origin.from_dict(origin.as_dict()) for origin in rest
                )
                if lost
                else (),
                kept_events=tuple(
                    ParcelEvent.from_dict(event.as_dict())
                    for event in parcel.events
                    if event.origin not in own
                )
                if lost
                else (),
                home_events=tuple(parcel.home_events) if lost else (),
            )
        )
    return tuple(shells)


def contribution_shells(
    shells: Sequence[ParcelShell], contributions: Sequence[Contribution]
) -> list[ParcelShell | None]:
    """Return the shell that each contribution of an e-mail read again uses.

    A contribution goes back to the parcel that held its tracking number.
    Otherwise it goes back to the parcel that held its origin ID, which is
    its place in the e-mail's list. That place isn't followed when it held
    a number the new reading names for another contribution: the list
    changed, e.g. a parcel the e-mail named first is no longer read.
    """
    by_origin = {oid: shell for shell in shells for oid in shell.origins}
    by_number: dict[str, ParcelShell] = {}
    for shell in shells:
        for _, number in shell.numbers:
            by_number.setdefault(number, shell)
    numbers = [_number_text(contribution.origin) for contribution in contributions]
    named = {number for number in numbers if number}
    picked: list[ParcelShell | None] = []
    for contribution, number in zip(contributions, numbers, strict=True):
        shell = by_origin.get(contribution.origin.id)
        held = dict(shell.numbers).get(contribution.origin.id) if shell else None
        if number is not None and number != held and number in by_number:
            shell = by_number[number]
        elif held is not None and held != number and held in named:
            shell = None
        picked.append(shell)
    return picked


def revive_shell(
    data: ParcelsData, shell: ParcelShell, now: datetime
) -> tuple[str, bool]:
    """Return the parcel a lost shell stands for, bringing it back when gone.

    It comes back with its ID, the user's edits and what Parcels inferred,
    but none of the e-mail's news: reading the e-mail again adds that.
    Returns its ID and whether it came back.
    """
    if shell.id in data.parcels:
        return shell.id, False
    manual = manual_origin_id(shell.id)
    for parcel in data.parcels.values():
        if manual in parcel.origins:
            # Merged meanwhile, with the user's edits.
            return parcel.id, False
    parcel = Parcel(
        id=shell.id,
        created=shell.created,
        updated=now,
        origins={
            origin.id: Origin.from_dict(origin.as_dict())
            for origin in shell.kept_origins
        },
        events=[ParcelEvent.from_dict(event.as_dict()) for event in shell.kept_events],
        private=shell.private,
        private_owners=shell.private_owners,
        archived=shell.archived,
        delivery_rejected=shell.delivery_rejected,
        not_mine=shell.not_mine,
        home_events=list(shell.home_events),
        recipient_yes=shell.recipient_yes,
        recipient_no=shell.recipient_no,
    )
    data.parcels[parcel.id] = parcel
    return parcel.id, True


def restore_flag(parcel: Parcel, flag: AutoMerge | None) -> None:
    """Put back the merge to check that an e-mail read again took away.

    Only when the parcel holds the merged origin again, and only with the
    origins it still holds.
    """
    if flag is None or parcel.auto_merged is not None:
        return
    if flag.origin not in parcel.origins:
        return
    held = set(parcel.origins)
    parcel.auto_merged = replace(
        flag,
        origins=tuple(oid for oid in flag.origins if oid in held),
        groups=tuple(
            kept
            for group in flag.groups
            if (kept := tuple(oid for oid in group if oid in held))
        ),
    )


def restore_hand_merge(parcel: Parcel, record: HandMerge | None) -> None:
    """Put back what an e-mail read again took away of a parcel's merges by
    hand, with the origins the parcel holds again."""
    if record is None:
        return
    held = set(parcel.origins)
    current = parcel.hand_merged
    groups = [list(group) for group in current.groups] if current else []
    sides = [current.side(index) for index in range(len(groups))] if current else []
    known = {oid for group in groups for oid in group}
    for index, group in enumerate(record.groups):
        back = [oid for oid in group if oid in held and oid not in known]
        if not back:
            continue
        known.update(back)
        joined = next((mine for mine in groups if set(mine) & set(group)), None)
        if joined is not None:
            joined.extend(back)
        else:
            groups.append(back)
            sides.append(record.side(index))
    if groups:
        kept = current if current is not None and current.base is not None else record
        parcel.hand_merged = HandMerge(
            at=max(record.at, current.at) if current else record.at,
            groups=tuple(tuple(group) for group in groups),
            sides=tuple(sides) if any(sides) else (),
            base=kept.base,
            base_origins=kept.base_origins,
            after=current.after if current is not None else record.after,
        )


def remove_return_origins(data: ParcelsData, message_hash: str, now: datetime) -> bool:
    """Remove what an e-mail said about customer returns.

    Returns True when a return changed; returns left without e-mails are
    deleted.
    """
    changed = False
    for entry_id, entry in list(data.returns.items()):
        if entry.origins.pop(message_hash, None) is None:
            continue
        changed = True
        if entry.origins:
            entry.updated = now
        else:
            del data.returns[entry_id]
    return changed


def remove_parcel_origins(
    data: ParcelsData, message_hash: str, now: datetime
) -> set[str]:
    """Remove what an e-mail contributed to parcels.

    Returns the IDs of the parcels that changed; parcels left without origins
    are deleted.
    """
    affected: set[str] = set()
    for parcel in list(data.parcels.values()):
        if removed := _message_origins(parcel, message_hash):
            affected.add(parcel.id)
            remove_origins(data, parcel, removed, now)
    return affected


def remove_origins(
    data: ParcelsData, parcel: Parcel, removed: set[str], now: datetime
) -> None:
    """Remove some origins of a parcel and their events.

    A parcel left without origins is deleted.
    """
    for oid in removed:
        parcel.origins.pop(oid, None)
    parcel.events = [e for e in parcel.events if e.origin not in removed]
    if (flag := parcel.auto_merged) is not None:
        if flag.origin in removed:
            parcel.auto_merged = None
        elif set(flag.origins) & removed:
            parcel.auto_merged = replace(
                flag,
                origins=tuple(oid for oid in flag.origins if oid not in removed),
                groups=tuple(
                    kept
                    for group in flag.groups
                    if (kept := tuple(oid for oid in group if oid not in removed))
                ),
            )
    if parcel.hand_merged is not None:
        parcel.hand_merged = parcel.hand_merged.without(removed)
    if parcel.origins:
        parcel.touch(now)
        _record_orders(data, parcel, now)
    else:
        data.parcels.pop(parcel.id, None)


def add_owner(
    data: ParcelsData, message_hash: str, owner: str, now: datetime
) -> set[str]:
    """Record that an e-mail was also found in another person's mailbox.

    The e-mail makes them an owner of its parcel. A private parcel's guesses
    are taken back first, so they don't see what only a guess put there: the
    owners get a suggestion instead. Returns the IDs of the parcels that
    changed.
    """
    return add_owner_to(data, {message_hash}, owner, now)


def add_owner_to(
    data: ParcelsData, messages: Collection[str], owner: str, now: datetime
) -> set[str]:
    """Make a person an owner of what some e-mails added, as :func:`add_owner`.

    E.g. the owner chosen for a mailbox after its e-mails were read. Returns
    the IDs of the parcels that changed.
    """
    keys = set(messages)
    affected: set[str] = set()
    for parcel in list(data.parcels.values()):
        if (
            parcel.private
            and parcel.auto_merged is not None
            and owner not in parcel.state.owners
            and any(o.message in keys for o in parcel.origins.values())
        ):
            affected.add(parcel.id)
            affected.update(new.id for new in _undo_guesses(data, parcel, now))
    for parcel in data.parcels.values():
        fix_private_owners(parcel)
        changed = False
        for origin in parcel.origins.values():
            if origin.message in keys and owner not in origin.owners:
                origin.owners = tuple(sorted({*origin.owners, owner}))
                changed = True
        if changed:
            if parcel.private and all(
                owner in origin.owners for origin in parcel.origins.values()
            ):
                # Every e-mail that made it is theirs too: nothing in it is
                # news to them. Else its people stay its own (#33).
                parcel.private_owners = tuple(
                    sorted({*(parcel.private_owners or ()), owner})
                )
            parcel.touch(now)
            affected.add(parcel.id)
    for entry in data.returns.values():
        changed = False
        for key, found in entry.origins.items():
            if key in keys and owner not in found.owners:
                found.owners = tuple(sorted({*found.owners, owner}))
                changed = True
        if changed:
            entry.updated = now
    return affected


def remove_owner_from(
    data: ParcelsData, messages: Collection[str], owner: str, now: datetime
) -> set[str]:
    """Take a person off what some e-mails added, e.g. a mailbox's former owner.

    They stay an owner of a parcel through its other e-mails and additions.
    Returns the IDs of the parcels that changed.
    """
    keys = set(messages)
    affected: set[str] = set()
    for parcel in data.parcels.values():
        changed = False
        for origin in parcel.origins.values():
            if origin.message in keys and owner in origin.owners:
                origin.owners = tuple(o for o in origin.owners if o != owner)
                changed = True
        if changed:
            parcel.touch(now)
            affected.add(parcel.id)
    for entry in data.returns.values():
        changed = False
        for key, found in entry.origins.items():
            if key in keys and owner in found.owners:
                found.owners = tuple(o for o in found.owners if o != owner)
                changed = True
        if changed:
            entry.updated = now
    return affected


def fill_shop(
    data: ParcelsData, message_hash: str, merchant: str, now: datetime
) -> set[str]:
    """Name the shop where an e-mail's own readings name none, or the carrier.

    For e-mails an earlier release couldn't read the shop of. A filled-in
    gap of the local AI, or the user's edit, keeps what it says. Returns the
    IDs of the parcels that changed.
    """
    affected: set[str] = set()
    for parcel in data.parcels.values():
        changed = False
        for origin in parcel.origins.values():
            if (
                origin.message == message_hash
                and not origin.id.endswith(FILL_ORIGIN_SUFFIX)
                and (not origin.merchant or carrier_like(origin.merchant))
            ):
                origin.merchant = merchant
                changed = True
        if changed:
            parcel.touch(now)
            _record_orders(data, parcel, now)
            affected.add(parcel.id)
    return affected


_PICKUP_FIELDS = frozenset({"pickup_point", "pickup_code"})


def _edit_origin(parcel: Parcel, now: datetime) -> Origin:
    origin_id = manual_origin_id(parcel.id)
    if (origin := parcel.origins.get(origin_id)) is None:
        origin = parcel.origins[origin_id] = Origin(
            id=origin_id, source=Source.MANUAL, time=now
        )
    origin.time = now
    return origin


def update_parcel(
    data: ParcelsData,
    parcel_id: str,
    changes: Mapping[str, Any],
    now: datetime,
    marker: Collection[str] = (),
) -> Parcel:
    """Apply the user's edits to a parcel.

    A key that is present with the value None clears that field. Changing the
    tracking number to one another parcel already has merges the two, and
    a number typed as an order's joins the order's only open parcel, as
    when adding it. Besides the fields, ``confirm`` confirms what the local
    AI found, ``confirm_merge`` keeps an automatic merge and
    ``confirm_delivery`` keeps an inferred delivery. Made private, a parcel
    keeps the owners it has then, or ``marker``, the people of who marks it,
    when it has none (#33).
    """
    parcel = data.parcels[parcel_id]
    typed_order = parcel.state.typed_order
    owners = parcel.state.owners
    # Where the parcel was, for him: a pickup point or code he types is the
    # point's, the delivery's or ahead of the point (see derive_state).
    shown = parcel.state.news_status
    edits = {key: changes[key] for key in UPDATABLE_FIELDS if key in changes}
    if edits or any(key in changes for key in ETA_FIELDS):
        origin = _edit_origin(parcel, now)
        for key, value in edits.items():
            text = str(value).strip() if value is not None else ""
            if key == "tracking_number":
                text = normalize_tracking_number(text)
            setattr(origin, key, text)
            # A pickup code typed at a point belongs to that point.
            origin.typed_at[key] = now
            if key in _PICKUP_FIELDS:
                origin.typed_status[key] = shown
        if typed_order and "carrier" in edits and "tracking_number" not in edits:
            # The carrier is the order's, not its number's: see derive_state().
            origin.typed_at[TYPED_ORDER_MARK] = now
        if any(key in changes for key in ETA_FIELDS):
            parcel.events.append(_eta_event(parcel, changes, origin.id, now))
    if "private" in changes:
        private = bool(changes["private"])
        if private and not parcel.private:
            parcel.private_owners = owners or tuple(sorted(set(marker)))
        elif not private:
            parcel.private_owners = None
        parcel.private = private
    if changes.get("confirm"):
        for origin in parcel.origins.values():
            if origin.source is Source.AI:
                origin.confirmed = True
    if changes.get("confirm_merge"):
        parcel.auto_merged = None
        _keep_where_put(parcel)
    if changes.get("confirm_delivery"):
        origin = _edit_origin(parcel, now)
        for event in parcel.events:
            if event.inferred:
                event.inferred = False
                event.source = Source.MANUAL
                event.origin = origin.id
                event.noted = now
                # The reason's word isn't a label the details should show.
                event.label = None
    parcel.touch(now)

    if edits.get("tracking_number") and (
        number := origin_number(_edit_origin(parcel, now))
    ):
        same = {
            other.id
            for other in data.parcels.values()
            if other.id != parcel_id
            and any(
                entry.number == number.number
                and (
                    is_s10(number.number)
                    or entry.family is None
                    or number.family is None
                    or entry.family == number.family
                )
                for entry in parcel_numbers(other)
            )
        }
        if same:
            merge_by_hand(data, parcel_id, same, now)
    if (
        edits.keys() & {"tracking_number", "merchant", "carrier"}
        and (key := typed_order_key(parcel)) is not None
        and _typed_order_only(parcel, key)
    ):
        open_ = _typed_candidates(data, key, parcel)
        # With several, one kept apart, or one a guess may not join, see
        # _join_typed().
        if (
            len(open_) == 1
            and not _apart_checker(data)(parcel, open_[0])
            and _may_share_parcels(open_[0], parcel)
        ):
            merge_parcels(data, parcel_id, (open_[0].id,), now)
    _record_orders(data, parcel, now)
    return parcel


def _eta_event(
    parcel: Parcel, changes: Mapping[str, Any], origin_id: str, now: datetime
) -> ParcelEvent:
    current = parcel.state.eta

    def pick(key: str, fallback: Any) -> Any:
        return changes.get(key, fallback)

    start = date_from_str(pick("eta_start", current.start if current else None))
    if start is None:
        return ParcelEvent(
            time=now, source=Source.MANUAL, origin=origin_id, clears_eta=True
        )
    end = date_from_str(pick("eta_end", current.end if current else None)) or start
    window_start = time_from_str(
        pick("window_start", current.window_start if current else None)
    )
    window_end = time_from_str(
        pick("window_end", current.window_end if current else None)
    )
    if "eta_start" in changes and "eta_end" not in changes and end < start:
        end = start
    return ParcelEvent(
        time=now,
        source=Source.MANUAL,
        origin=origin_id,
        eta=Eta(
            start=start,
            end=max(start, end),
            window_start=window_start,
            window_end=window_end,
        ),
    )


def mark_delivered(
    data: ParcelsData, parcel_id: str, now: datetime, at: datetime | None = None
) -> Parcel:
    """Mark a parcel delivered, whatever its status: now, or ``at`` before it.

    As a doorbell's ring that the user said was the delivery.
    """
    parcel = data.parcels[parcel_id]
    origin = _edit_origin(parcel, now)
    parcel.events.append(
        ParcelEvent(
            time=min(at, now) if at is not None else now,
            source=Source.MANUAL,
            origin=origin.id,
            status=ParcelStatus.DELIVERED,
            kind=MailKind.DELIVERED,
            force=True,
            noted=now,
        )
    )
    parcel.touch(now)
    return parcel


def archive_parcel(data: ParcelsData, parcel_id: str, now: datetime) -> Parcel:
    """Archive a parcel: it leaves the lists but stays in past weeks.

    Its delivery codes go: nobody needs them any more.
    """
    parcel = data.parcels[parcel_id]
    if parcel.archived is None:
        parcel.archived = now
        parcel.updated = now
    parcel.drop_codes()
    return parcel


def mark_not_mine(data: ParcelsData, parcel_id: str, now: datetime) -> Parcel:
    """Archive a parcel that isn't for the home: news doesn't bring it back."""
    parcel = archive_parcel(data, parcel_id, now)
    if not parcel.not_mine:
        parcel.not_mine = True
        parcel.updated = now
    return parcel


def unarchive_parcel(data: ParcelsData, parcel_id: str, now: datetime) -> Parcel:
    """Bring back an archived parcel, also one said not to be for the home.

    Its delivery codes went with the archive.
    """
    parcel = data.parcels[parcel_id]
    if parcel.archived is None and not parcel.not_mine:
        raise DedupError("not_archived")
    parcel.archived = None
    parcel.not_mine = False
    parcel.touch(now)
    return parcel


# --- Parcels the user keeps apart ----------------------------------------------


def _kept_apart_pairs(
    data: ParcelsData,
) -> list[tuple[frozenset[str], frozenset[str]]]:
    """Return the pairs of origin sets that the user keeps apart."""
    return _origin_pairs(data, KEPT_APART)


def _origin_pairs(
    data: ParcelsData, key: str
) -> list[tuple[frozenset[str], frozenset[str]]]:
    """Return the pairs of origin sets stored under ``key``."""
    raw = data.engine.get(key)
    pairs: list[tuple[frozenset[str], frozenset[str]]] = []
    if not isinstance(raw, list):
        return pairs
    for entry in raw:
        if not isinstance(entry, list | tuple) or len(entry) != 2:
            continue
        sides = [
            frozenset(str(item) for item in side if item)
            for side in entry
            if isinstance(side, list | tuple)
        ]
        if len(sides) == 2 and all(sides):
            pairs.append((sides[0], sides[1]))
    return pairs


def keep_apart(data: ParcelsData, first: Parcel, second: Parcel) -> None:
    """Remember that two parcels differ, so they aren't merged again.

    The pair is stored by origin IDs, which survive merges with other parcels.
    """
    left, right = frozenset(first.origins), frozenset(second.origins)
    if not left or not right or left & right:
        return
    pairs = _kept_apart_pairs(data)
    if (left, right) in pairs or (right, left) in pairs:
        return
    pairs.append((left, right))
    data.engine[KEPT_APART] = [[sorted(a), sorted(b)] for a, b in pairs]


def prune_kept_apart(data: ParcelsData) -> None:
    """Forget pairs whose parcels are gone or were merged after all.

    A pair holds while an origin of each side is in another parcel: an e-mail
    or delivery moved across on its own doesn't undo the user's split. The
    orders an Undo took out of a box are pruned the same way.
    """
    owner = {
        origin_id: parcel.id
        for parcel in data.parcels.values()
        for origin_id in parcel.origins
    }
    kept: list[list[list[str]]] = []
    for pair in _origin_pairs(data, KEPT_APART):
        left, right = ({oid for oid in side if oid in owner} for side in pair)
        if any(owner[one] != owner[two] for one in left for two in right):
            kept.append([sorted(left), sorted(right)])
    if kept:
        data.engine[KEPT_APART] = kept
    else:
        data.engine.pop(KEPT_APART, None)
    undone: list[_Undone] = []
    for entry in _undone_entries(data):
        box = frozenset(oid for oid in entry.box if oid in owner)
        order = frozenset(oid for oid in entry.order if oid in owner)
        if any(owner[one] != owner[two] for one in box for two in order):
            undone.append(replace(entry, box=box, order=order))
    if undone or UNDONE_FROM_BOX in data.engine:
        _store_undone(data, undone)


def _origin_groups(
    data: ParcelsData, parcel_ids: Iterable[str]
) -> list[frozenset[str]]:
    """Return the origin IDs of each of the parcels, before they are merged."""
    return [
        frozenset(parcel.origins)
        for pid in dict.fromkeys(parcel_ids)
        if (parcel := data.parcels.get(pid)) is not None
    ]


def _forget_kept_apart(data: ParcelsData, groups: Sequence[frozenset[str]]) -> None:
    """Forget the pairs kept apart that a merge of the groups joined."""
    pairs = _kept_apart_pairs(data)
    kept = [
        (left, right)
        for left, right in pairs
        if not any(
            index != other and not left.isdisjoint(one) and not right.isdisjoint(two)
            for index, one in enumerate(groups)
            for other, two in enumerate(groups)
        )
    ]
    if len(kept) == len(pairs):
        return
    if kept:
        data.engine[KEPT_APART] = [[sorted(a), sorted(b)] for a, b in kept]
    else:
        data.engine.pop(KEPT_APART, None)


def _apart_checker(data: ParcelsData) -> Callable[[Parcel, Parcel], bool]:
    """Return a test for two parcels that the user keeps apart."""
    pairs = _kept_apart_pairs(data)

    def apart(first: Parcel, second: Parcel) -> bool:
        one, two = first.origins.keys(), second.origins.keys()
        return any(
            (not left.isdisjoint(one) and not right.isdisjoint(two))
            or (not left.isdisjoint(two) and not right.isdisjoint(one))
            for left, right in pairs
        )

    return apart


def kept_apart_from(
    data: ParcelsData, origin_ids: Collection[str], parcel: Parcel
) -> bool:
    """Return True when the user keeps origins apart from a parcel."""
    one, two = set(origin_ids), parcel.origins.keys()
    return any(
        (not left.isdisjoint(one) and not right.isdisjoint(two))
        or (not left.isdisjoint(two) and not right.isdisjoint(one))
        for left, right in _kept_apart_pairs(data)
    )


# --- Guesses held back for privacy ----------------------------------------------

_HELD_REASONS = frozenset(
    {
        REASON_SAME_MERCHANT_ETA,
        REASON_SAME_NUMBER,
        REASON_SAME_MERCHANT_DAY,
        REASON_SAME_MERCHANT_DOMAIN,
        REASON_SAME_ORDER,
        REASON_SAME_REFERENCE,
        REASON_AMAZON_TRACKING,
        REASON_PARCEL_SWITCH,
    }
)


# A guess held back: the origins of its two sides and the reason.
type _Held = tuple[frozenset[str], frozenset[str], str]


def _held_guesses(data: ParcelsData) -> list[_Held]:
    """Return the guesses held back."""
    raw = data.engine.get(HELD_GUESSES)
    held: list[_Held] = []
    if not isinstance(raw, list):
        return held
    for entry in raw:
        if not isinstance(entry, list | tuple) or len(entry) != 3:
            continue
        first, second, reason = entry
        if reason not in _HELD_REASONS or not all(
            isinstance(side, list | tuple) for side in (first, second)
        ):
            continue
        left = frozenset(str(item) for item in first if item)
        right = frozenset(str(item) for item in second if item)
        if left and right and not left & right:
            held.append((left, right, reason))
    return held


def _store_held(data: ParcelsData, held: list[_Held]) -> None:
    if held:
        data.engine[HELD_GUESSES] = [
            [sorted(left), sorted(right), reason] for left, right, reason in held
        ]
    else:
        data.engine.pop(HELD_GUESSES, None)


def hold_guess(
    data: ParcelsData,
    first_ids: Collection[str],
    second_ids: Collection[str],
    reason: str,
) -> None:
    """Remember a guess not made, for the user to decide on.

    A guess never puts a private parcel together with someone else's e-mail
    or parcel: they would see it. Nor is news with other items joined to
    the package it only may be about (see :func:`_order_package`). The two
    sides, stored by origin IDs, are offered as a merge suggestion instead,
    which only people who may see both get (see :func:`reconcile`).
    """
    left, right = frozenset(first_ids), frozenset(second_ids)
    if not left or not right or left & right:
        return
    held: list[_Held] = []
    for one, two, why in _held_guesses(data):
        if {one, two} == {left, right}:
            return
        if (one & left and two & right) or (one & right and two & left):
            continue
        held.append((one, two, why))
    held.append((left, right, reason))
    _store_held(data, held)


def _live_held(data: ParcelsData) -> list[tuple[_Held, frozenset[str]]]:
    """Return the guesses held back that can still be, with their two parcels.

    Each side must still be one parcel, both open and not the same one, and
    not kept apart. A guess of an order's package isn't, once news on one
    side names an item that may be another package's (see
    :func:`_news_elsewhere`), which the order's e-mails may tell only after
    the guess.
    """
    owner = {
        origin_id: parcel.id
        for parcel in data.parcels.values()
        for origin_id in parcel.origins
    }
    apart = _apart_checker(data)
    live: list[tuple[_Held, frozenset[str]]] = []
    pairs: set[frozenset[str]] = set()
    noise: frozenset[str] | None = None

    def elsewhere(first: Parcel, second: Parcel) -> bool:
        nonlocal noise
        if noise is None:
            noise = _noise_items(data.parcels.values())
        return _news_elsewhere(data, first, second, noise) or _news_elsewhere(
            data, second, first, noise
        )

    for left, right, reason in _held_guesses(data):
        ones = {owner[oid] for oid in left if oid in owner}
        twos = {owner[oid] for oid in right if oid in owner}
        if len(ones) != 1 or len(twos) != 1 or ones == twos:
            continue
        first, second = data.parcels[ones.pop()], data.parcels[twos.pop()]
        pair = frozenset((first.id, second.id))
        if (
            pair in pairs
            or first.archived is not None
            or second.archived is not None
            or apart(first, second)
            or _parcels_conflict(first, second, carried=True, numbers=True, typed=True)
            or (reason == REASON_SAME_ORDER and elsewhere(first, second))
        ):
            continue
        pairs.add(pair)
        held = (
            frozenset(oid for oid in left if oid in owner),
            frozenset(oid for oid in right if oid in owner),
            reason,
        )
        live.append((held, pair))
    return live


def prune_held_guesses(data: ParcelsData) -> None:
    """Forget guesses that were merged, kept apart, or can no longer be.

    See :func:`_live_held`.
    """
    if HELD_GUESSES not in data.engine:
        return
    _store_held(data, [held for held, _pair in _live_held(data)])


def _held_pairs(data: ParcelsData) -> set[frozenset[str]]:
    """Return the pairs of parcels that the guesses held back suggest."""
    if HELD_GUESSES not in data.engine:
        return set()
    return {pair for _held, pair in _live_held(data)}


def _suggest_held(data: ParcelsData, result: Reconciled) -> None:
    """Suggest the guesses held back, unless another suggestion has the pair.

    The parcel with a tracking number is the one the other joins, and the
    order's parcel the one a number typed as its order joins.
    """
    owner = {
        origin_id: parcel.id
        for parcel in data.parcels.values()
        for origin_id in parcel.origins
    }
    seen = {
        frozenset((suggestion.parcel_id, candidate))
        for suggestion in result.suggestions
        for candidate in suggestion.candidates
    }
    for left, right, reason in _held_guesses(data):
        first = data.parcels[owner[next(iter(left))]]
        second = data.parcels[owner[next(iter(right))]]
        if (pair := frozenset((first.id, second.id))) in seen:
            continue
        seen.add(pair)
        if _typed_for(first, second) or (
            not _typed_for(second, first) and _tracked(second) and not _tracked(first)
        ):
            first, second = second, first
        result.suggestions.append(_suggestion(first, [second], None, reason))


# --- Shops, carriers and their names -------------------------------------------


def _all_origins(data: ParcelsData) -> Iterator[Origin]:
    for parcel in data.parcels.values():
        yield from parcel.origins.values()


def is_shop(label: str) -> bool:
    """Return True for a sender domain of a shop Parcels doesn't know."""
    return bool(label) and lookup(label) is None and not is_free_mail(label)


def is_shop_sender(label: str) -> bool:
    """Return True for a sender domain whose e-mails speak for one shop.

    A shop Parcels doesn't know, or a known one that sends its carriers'
    notices from its own domain.
    """
    return is_shop(label) or relays_carrier_mail(label)


def _domain_like(merchant: str, label: str) -> bool:
    """Return True when a merchant name is just the sender's domain."""
    text = merchant.strip().casefold()
    if text == label.casefold():
        return True
    return "." in text and " " not in text and organizational_domain(text) == label


def _merchant_names(
    origins: Iterable[Origin], wanted: str | None = None
) -> dict[str, str]:
    """Return, per sender domain, the merchant name its e-mails agree on.

    Names that only add words agree: ``Casa Verde`` and ``Casa Verde
    Portugal`` give ``Casa Verde``. A domain with unrelated names, carrier
    brands or bare domains only has none.
    """
    found: dict[str, dict[str, tuple[datetime, str]]] = defaultdict(dict)
    for origin in origins:
        label = origin.label
        if origin.message is None or not label or (wanted and label != wanted):
            continue
        name = (origin.merchant or "").strip()
        if not name or _domain_like(name, label) or brand_carriers(name):
            continue
        if not (key := merchant_key(name)):
            continue
        names = found[label]
        if (seen := names.get(key)) is None or (origin.time, name) < seen:
            names[key] = (origin.time, name)
    agreed: dict[str, str] = {}
    for label, names in found.items():
        shortest = min(names, key=lambda key: (len(key), key))
        if all(key.startswith(shortest) for key in names):
            agreed[label] = names[shortest][1]
    return agreed


def known_merchant(data: ParcelsData, label: str) -> str | None:
    """Return the merchant name that e-mails from a sender domain gave."""
    if not label:
        return None
    return _merchant_names(_all_origins(data), label).get(label)


def _brand_carrier(origin: Origin) -> bool:
    """Take an e-mail's carrier from a carrier brand in its sender name.

    Shops forward their carrier's notices under the carrier's name, e.g.
    "GLS PT Informa" from the shop's own domain. The brand counts when the
    tracking number fits exactly one of its carriers. Returns True on change.
    """
    number = origin.tracking_number
    if origin.message is None or origin.carrier or not number or not origin.merchant:
        return False
    fits = [
        carrier
        for carrier in brand_carriers(origin.merchant)
        if validate_tracking_number(number, carrier)
    ]
    if len(fits) != 1:
        return False
    origin.carrier = fits[0]
    if not origin.tracking_url or origin.tracking_url == tracking_url(None, number):
        origin.tracking_url = tracking_url(origin.carrier, number)
    return True


def _name_merchant(
    data: ParcelsData, origin: Origin, names: Mapping[str, str] | None = None
) -> bool:
    """Name the merchant of a shop's e-mail after the shop, never its carrier.

    A carrier brand ("GLS PT Informa") or a bare domain is replaced by the
    name the shop's other e-mails give. Without one, a brand is replaced by
    the shop's domain. ``names`` caches :func:`_merchant_names`. Returns True
    on change.
    """
    label = origin.label
    if origin.message is None or not is_shop(label):
        return False
    merchant = (origin.merchant or "").strip()
    brand = bool(merchant) and bool(brand_carriers(merchant))
    if merchant and not brand and not _domain_like(merchant, label):
        return False
    known = names.get(label) if names is not None else known_merchant(data, label)
    if brand:
        # A domain of the carrier itself has no shop to name.
        name = known or (None if brand_carriers(label) else label)
    else:
        name = known or origin.merchant
    if name == origin.merchant:
        return False
    origin.merchant = name
    return True


def _name_shop_elsewhere(data: ParcelsData, origin: Origin, now: datetime) -> None:
    """Name a shop in its e-mails read before one of them named it.

    Their short order numbers and references only have keys with the shop's
    name (see order_key()), so the e-mail that names it finds them as the
    other e-mails, read after it, would find it.
    """
    label = origin.label
    name = (origin.merchant or "").strip()
    if (
        origin.message is None
        or not name
        or not is_shop(label)
        or _domain_like(name, label)
        or brand_carriers(name)
    ):
        return
    same = [
        (parcel, other)
        for parcel in data.parcels.values()
        for other in parcel.origins.values()
        if other.label == label and other.id != origin.id
    ]
    names = _merchant_names([origin, *(other for _, other in same)], label)
    renamed = {
        parcel.id: parcel
        for parcel, other in same
        if _name_merchant(data, other, names)
    }
    for parcel in renamed.values():
        parcel.touch(now)
        _record_orders(data, parcel, now)


# --- Reconciling whole parcels ---------------------------------------------------


@dataclass(frozen=True, slots=True)
class MergeSuggestion:
    """Parcels that are probably one, for the user to merge or keep apart.

    ``parcel_id`` is the parcel with the tracking number; ``candidates`` are
    the parcels without one that may belong to it.
    """

    id: str
    parcel_id: str
    candidates: tuple[str, ...]
    merchant: str | None
    day: date | None
    reason: str

    def as_dict(self) -> dict[str, Any]:
        """Serialise the suggestion."""
        return {
            "id": self.id,
            "parcel_id": self.parcel_id,
            "candidates": list(self.candidates),
            "merchant": self.merchant,
            "day": self.day.isoformat() if self.day else None,
            "reason": self.reason,
        }


@dataclass(slots=True)
class Reconciled:
    """What :func:`reconcile` did."""

    changed: set[str] = field(default_factory=set)
    removed: set[str] = field(default_factory=set)
    suggestions: list[MergeSuggestion] = field(default_factory=list)
    # The packages Amazon's tracking ties to a shipment without joining them,
    # asked about or not, as when either is put away (#38 round 3).
    tied: set[str] = field(default_factory=set)
    # A shop's order the shop's rule joined with a package, and the package
    # it went into (see :func:`_pair_by_shop`). A package automations weren't
    # told of goes on as the order they were: it isn't a new parcel (#54).
    joined: dict[str, str] = field(default_factory=dict)
    # What left a parcel when Parcels took back its guess of a shop's order,
    # and the parcel it left (see :func:`_contest_shop_guesses`): a parcel
    # automations were told of, so it isn't a new one (#54).
    taken_apart: dict[str, str] = field(default_factory=dict)
    # The packages a shop's news closed that later news opened again, with
    # the origins of that news (see :func:`_take_back_order_came`): the
    # status they go back to is news, and so is their delivery when it
    # comes (#56).
    reopened: dict[str, set[str]] = field(default_factory=dict)


def _news_times(parcel: Parcel) -> list[datetime]:
    return [
        origin.time
        for origin in parcel.origins.values()
        if origin.source is not Source.MANUAL
    ]


def first_news(parcel: Parcel) -> datetime | None:
    """Return when a mailbox, 17TRACK or Parcel first told about a parcel."""
    return min(_news_times(parcel), default=None)


def _news_before_delivery(parcel: Parcel) -> datetime | None:
    """Return when news other than reports of its delivery first told about
    a parcel: none for an order known only by its "Delivered" (#51)."""
    reports: dict[str, bool] = {}
    for event in parcel.events:
        if event.origin is not None:
            reports[event.origin] = reports.get(event.origin, True) and (
                event.status is ParcelStatus.DELIVERED
            )
    return min(
        (
            origin.time
            for oid, origin in parcel.origins.items()
            if origin.source is not Source.MANUAL and not reports.get(oid, False)
        ),
        default=None,
    )


_SENT = frozenset({ParcelStatus.SHIPPED, ParcelStatus.IN_TRANSIT})
_ORDERED = frozenset({ParcelStatus.ORDERED})


def _first_dated(parcel: Parcel, statuses: frozenset[ParcelStatus]) -> datetime | None:
    """Return the time of the first dated news with one of these statuses.

    The user's edits and inferred events don't count.
    """
    return min(
        (
            event.time
            for event in parcel.events
            if event.status in statuses
            and not event.undated
            and not event.inferred
            and event.source is not Source.MANUAL
        ),
        default=None,
    )


def ordered_at(parcel: Parcel) -> datetime | None:
    """Return when the first news said a parcel's order was placed."""
    return _first_dated(parcel, _ORDERED)


def shipped_at(parcel: Parcel) -> datetime | None:
    """Return when the first news said a parcel left: shipped or in transit."""
    return _first_dated(parcel, _SENT)


def _last_activity(parcel: Parcel) -> datetime | None:
    """Return the time of the latest news, not counting the user's edits."""
    times = _news_times(parcel)
    times.extend(
        event.time
        for event in parcel.events
        if not event.inferred and event.source is not Source.MANUAL
    )
    return max(times, default=None)


def _real_delivery(parcel: Parcel) -> datetime | None:
    """Return when a parcel was delivered, unless that was only inferred.

    A delivery reported without a date gives none unless its day is known:
    it's placed on the day the parcel was expected, which can't prove that
    it came that day.
    """
    state = parcel.state
    if state.status is not ParcelStatus.DELIVERED or state.inferred:
        return None
    delivered = state.delivered_at
    if (
        delivered is not None
        and state.delivered_undated
        and not any(
            event.time == delivered
            and event.status is ParcelStatus.DELIVERED
            and day_known(event)
            for event in parcel.events
        )
    ):
        return None
    return delivered


def reported_delivery_event(parcel: Parcel) -> ParcelEvent | None:
    """Return the news that a parcel was delivered, from an e-mail, 17TRACK or Parcel.

    A delivery the user marked or confirmed doesn't say which carrier's
    package it was, so it never pairs parcels or infers other deliveries.
    """
    if (delivered := _real_delivery(parcel)) is None:
        return None
    events = [
        event
        for event in parcel.events
        if event.time == delivered
        and event.status is ParcelStatus.DELIVERED
        and event.source is not Source.MANUAL
        and not event.inferred
    ]
    # The one that tells the day, when another at that time doesn't.
    return next((event for event in events if day_known(event)), None) or next(
        iter(events), None
    )


def _reported_delivery(parcel: Parcel) -> datetime | None:
    """Return when an e-mail, 17TRACK or Parcel said a parcel was delivered."""
    event = reported_delivery_event(parcel)
    return None if event is None else event.time


def _parcels_conflict(
    first: Parcel,
    second: Parcel,
    *,
    carried: bool = False,
    numbers: bool = False,
    typed: bool = False,
    shared: str | None = None,
    box: bool = False,
) -> bool:
    """Return True when two parcels can't be the same parcel.

    Different orders tell them apart, though not an order number only a
    carrier's own e-mail gives (see :func:`_orders_differ`, #54). With
    ``carried``, a carrier's package that carries Amazon shipments may
    take one more, of another order, or hold another order of the day; with
    ``box``, any package may, as the user merges the orders that came in it
    (see :func:`accept_suggestion`). With
    ``numbers``, two parcels with the same tracking number, read as two
    carriers' numbers, may be one. With ``typed``, a parcel known only by a
    number typed as the other's order may be it (see :func:`_typed_for`).
    ``shared`` is a number one has as its tracking number and the other as
    an order or a reference: as either, it tells them apart from nothing.
    When it's the first's only tracking number and the other's carrier's own
    e-mail names its parcel by it besides its own tracking number, their
    tracking numbers don't tell them apart either: the carrier gives one
    parcel both (see carrier_named_numbers, #37).
    """
    one, two = first.state, second.state
    if (
        one.tracking_number
        and two.tracking_number
        and not (
            numbers
            and number_key_text(one.tracking_number)
            == number_key_text(two.tracking_number)
        )
        and not (typed and (_typed_for(first, second) or _typed_for(second, first)))
        and not (
            shared is not None
            and (
                _named_by_carrier(first, second, shared)
                or _named_by_carrier(second, first, shared)
            )
        )
    ):
        return True
    holds = box or (
        carried
        and (
            (_is_box(first) and _carries(first))
            or (_is_box(second) and _carries(second))
        )
    )
    if not holds:
        if (
            one.amazon_shipment_ids
            and two.amazon_shipment_ids
            and not set(one.amazon_shipment_ids) & set(two.amazon_shipment_ids)
        ):
            return True
        orders_one, orders_two = parcel_order_keys(first), parcel_order_keys(second)
        if shared is not None:
            orders_one = _without_number(orders_one, shared)
            orders_two = _without_number(orders_two, shared)
        if _orders_differ(
            orders_one,
            _carrier_orders(first.origins.values(), one.merchant),
            orders_two,
            _carrier_orders(second.origins.values(), two.merchant),
        ):
            return True
    references = parcel_reference_keys(first), parcel_reference_keys(second)
    if shared is not None:
        references = tuple(
            {key for key in side if number_key_text(key[1]) != shared}
            for side in references
        )
    return _references_differ(*references)


def _named_by_carrier(tracked: Parcel, naming: Parcel, number: str) -> bool:
    """Return True when ``number`` is ``tracked``'s only tracking number and
    an e-mail of ``naming``'s carrier's own names its parcel by it besides
    its own tracking number (see carrier_named_numbers, #37)."""
    return {key.number for key in parcel_numbers(tracked)} == {number} and any(
        number in carrier_named_numbers(origin) for origin in naming.origins.values()
    )


def _without_number(keys: set[str], number: str) -> set[str]:
    """Return order keys without those of an order with this number."""
    written = re.sub(r"[^0-9A-Z]", "", number.upper())
    return {key for key in keys if key.rpartition(":")[2] != written}


def _keys_compatible(first: str, second: str) -> bool:
    return (
        not first or not second or first.startswith(second) or second.startswith(first)
    )


def _components(edges: Mapping[str, set[str]]) -> list[set[str]]:
    """Return the connected components of an undirected graph."""
    seen: set[str] = set()
    components: list[set[str]] = []
    for start in sorted(edges):
        if start in seen:
            continue
        component = {start}
        pending = [start]
        while pending:
            for other in edges[pending.pop()]:
                if other not in component:
                    component.add(other)
                    pending.append(other)
        seen |= component
        components.append(component)
    return components


def _suggestion(
    target: Parcel, candidates: Iterable[Parcel], day: date | None, reason: str
) -> MergeSuggestion:
    ordered = sorted(
        candidates,
        key=lambda parcel: (first_news(parcel) or parcel.created, parcel.id),
    )
    ids = tuple(parcel.id for parcel in ordered)
    digest = hashlib.sha1(
        "|".join((target.id, *sorted(ids))).encode(), usedforsecurity=False
    ).hexdigest()[:12]
    return MergeSuggestion(
        id=f"m{digest}",
        parcel_id=target.id,
        candidates=ids,
        merchant=target.state.merchant,
        day=day,
        reason=reason,
    )


def _auto_merge(
    data: ParcelsData,
    target: Parcel,
    other: Parcel,
    reason: str,
    now: datetime,
    result: Reconciled,
) -> None:
    """Merge ``other`` into ``target``, undoably.

    When ``target`` was already merged by a guess, that flag grows to cover
    the new origins too, so one undo takes back every guess. The merged
    parcel stays archived only when it was and nothing open joined it.
    """
    earlier = target.auto_merged
    joining_open = other.archived is None
    moving = sorted(other.origins.values(), key=lambda origin: (origin.time, origin.id))
    merge_parcels(data, target.id, (other.id,), now, keep_archived=True)
    if (
        target.archived is not None
        and joining_open
        and not target.state.terminal
        and not target.not_mine
    ):
        target.archived = None
    if earlier is not None:
        target.auto_merged = _grown(earlier, target, {origin.id for origin in moving})
    else:
        first = next(
            (origin for origin in moving if origin.source is not Source.MANUAL),
            moving[0],
        )
        target.auto_merged = AutoMerge(
            origin=first.id,
            at=now,
            reason=reason,
            origins=tuple(origin.id for origin in moving if origin.id != first.id),
        )
    result.changed.add(target.id)
    result.removed.add(other.id)


def _guessed(
    parcel: Parcel, guessed: Collection[str], reason: str, now: datetime
) -> AutoMerge:
    """Return a parcel's guess flag once ``guessed``, origins it holds, joined
    it by a guess: its own flag grown, or a new one, as :func:`_auto_merge`
    does."""
    if parcel.auto_merged is not None:
        return _grown(parcel.auto_merged, parcel, set(guessed))
    ordered = sorted(
        (parcel.origins[oid] for oid in guessed), key=lambda o: (o.time, o.id)
    )
    first = next((o for o in ordered if o.source is not Source.MANUAL), ordered[0])
    return AutoMerge(
        origin=first.id,
        at=now,
        reason=reason,
        origins=tuple(origin.id for origin in ordered if origin.id != first.id),
    )


def _grown(flag: AutoMerge, parcel: Parcel, guessed: set[str]) -> AutoMerge:
    """Return a parcel's guess flag grown to cover more guessed origins.

    One undo then takes back every guess.
    """
    linked = (flag.all_origins | guessed) & parcel.origins.keys()
    linked.discard(flag.origin)
    return AutoMerge(
        origin=flag.origin,
        at=flag.at,
        reason=flag.reason,
        origins=tuple(sorted(linked, key=lambda oid: (parcel.origins[oid].time, oid))),
        groups=flag.groups,
    )


def _may_auto_merge(target: Parcel, other: Parcel) -> bool:
    """Return True when a guessed merge of two parcels can still be undone.

    A parcel merged by an earlier guess gets suggestions instead, except a
    merge of the same order's e-mails, which leaves together on undo.
    """
    return target.auto_merged is None and (
        other.auto_merged is None or other.auto_merged.reason == REASON_SAME_ORDER
    )


def switch_target_open(parcel: Parcel) -> bool:
    """Return True when an order's parcel may take the carrier's number.

    An archived or finished parcel, or one with a number already, may not.
    """
    state = parcel.state
    return parcel.archived is None and not state.terminal and not state.tracking_number


def join_switched(
    data: ParcelsData, target_id: str, other_id: str, now: datetime
) -> bool:
    """Merge a carrier's parcel into the Amazon order's parcel it continues.

    The Parcel app may switch an Amazon delivery to the carrier's number,
    and the carrier's delivery became a parcel of its own. The merge is
    flagged, so the user can undo it. Not when the user keeps them apart,
    the order's parcel may not take the number (:func:`switch_target_open`),
    or they can't be one parcel: another order, shipment or shop. A private
    parcel and someone else's are only suggested (see :func:`hold_guess`).
    Returns True when merged.
    """
    target, other = data.parcels.get(target_id), data.parcels.get(other_id)
    if (
        target is None
        or other is None
        or target is other
        or other.archived is not None
        or not switch_target_open(target)
        or _parcels_conflict(target, other)
        or _apart_checker(data)(target, other)
    ):
        return False
    shops = {key for key in _shop_keys(other) if not is_carrier_name(key)}
    if shops and shops.isdisjoint(_shop_keys(target)):
        return False
    if not _may_share_parcels(target, other):
        hold_guess(data, target.origins, other.origins, REASON_PARCEL_SWITCH)
        return False
    _auto_merge(data, target, other, REASON_PARCEL_SWITCH, now, Reconciled())
    return True


def flag_switch(
    data: ParcelsData, parcel_id: str, origin_ids: Collection[str], now: datetime
) -> None:
    """Flag origins that joined a parcel because the Parcel app switched it.

    They leave on undo. A parcel already flagged by a guess has its flag
    grow, so one undo takes back both.
    """
    parcel = data.parcels[parcel_id]
    joined = sorted(
        set(origin_ids) & parcel.origins.keys(),
        key=lambda oid: (parcel.origins[oid].time, oid),
    )
    if not joined:
        return
    if parcel.auto_merged is not None:
        parcel.auto_merged = _grown(parcel.auto_merged, parcel, set(joined))
    else:
        parcel.auto_merged = AutoMerge(
            origin=joined[0],
            at=now,
            reason=REASON_PARCEL_SWITCH,
            origins=tuple(joined[1:]),
        )
    parcel.touch(now)


def _merge_by_order(
    data: ParcelsData,
    since: datetime | None,
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> None:
    """Merge the parcels of an order that are the same package, undoably.

    Two parcels of an order with the same items are one, unless their
    tracking numbers or shipments differ or both were already finished. A
    "delivered" or "returned" e-mail without a number belongs to the order's
    only other parcel, open or not, when Parcels heard of that one first and
    their items don't differ; with several, to the only one still open when
    it was sent, of those Parcels heard of before it, or of those the only
    one with its items. With several open then that it may be about, the
    user gets a suggestion for each, and it joins none by its items, also
    once kept apart from some of them. One naming other items than the
    order's only package open then, items none of the order's e-mails names
    elsewhere, gets a suggestion with that package, as when it's read after
    it (see :func:`_order_package`). An open parcel known only from its
    order belongs to the order's only other open parcel when that one has a
    tracking number or shipment and their items don't differ: read in time
    order, its e-mails would have joined it. Items only the local AI read
    still count here: the other parcel's number doesn't say that the open
    one is the same package. Orders without news since ``since`` are left
    alone; None looks at every order.
    """
    noise = _noise_items(data.parcels.values())
    several: list[tuple[Parcel, list[Parcel]]] = []
    while _merge_one_by_order(data, since, noise, apart, now, result, several):
        several.clear()
    seen = {
        frozenset((suggestion.parcel_id, candidate))
        for suggestion in result.suggestions
        for candidate in suggestion.candidates
    }
    for parcel, others in several:
        for other in others:
            if (pair := frozenset((other.id, parcel.id))) not in seen:
                seen.add(pair)
                result.suggestions.append(
                    _suggestion(other, [parcel], None, REASON_SAME_ORDER)
                )


def _merge_one_by_order(
    data: ParcelsData,
    since: datetime | None,
    noise: frozenset[str],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
    several: list[tuple[Parcel, list[Parcel]]],
) -> bool:
    """Do one merge of :func:`_merge_by_order`; returns False when none is left.

    News without a package left apart because several parcels were open
    when it was sent goes to ``several``, with those that fit it.
    """
    by_order: dict[str, list[Parcel]] = defaultdict(list)
    for parcel in sorted(data.parcels.values(), key=lambda p: p.id):
        if parcel.state.status is not ParcelStatus.CANCELLED:
            for key in parcel_order_keys(parcel):
                by_order[key].append(parcel)
    finder = _Lookup(data)

    def recent(*parcels: Parcel) -> bool:
        return since is None or any(
            time >= since for parcel in parcels for time in _news_times(parcel)
        )

    def mergeable(first: Parcel, second: Parcel) -> bool:
        return not _parcels_conflict(first, second) and not apart(first, second)

    def joinable(parcel: Parcel, other: Parcel, when: datetime | None) -> bool:
        return (
            when is not None
            and (first := first_news(other)) is not None
            and when >= first
            and recent(parcel, other)
            and mergeable(parcel, other)
        )

    # News left to the user here doesn't join a package by its items below
    # either, also once kept apart from some of the packages (as F32).
    undecided: set[str] = set()
    for parcel in sorted(data.parcels.values(), key=lambda p: p.id):
        state = parcel.state
        if (
            not _finished(parcel)
            or state.status not in (ParcelStatus.DELIVERED, ParcelStatus.RETURNED)
            or state.tracking_number
            or not (keys := parcel_order_keys(parcel))
        ):
            continue
        everyone = {
            other.id: other
            for key in keys
            for other in by_order[key]
            if other.id != parcel.id
        }
        others = everyone
        when = state.delivered_at or state.status_time
        if len(others) > 1 and when is not None:
            others = {
                pid: other
                for pid, other in others.items()
                if not _heard_after(other, when)
                and _open_then(other, other.origins.keys(), when)
            }
        items = _order_items(parcel)
        fitting = [
            other
            for other in others.values()
            if joinable(parcel, other, when)
            and not _different_items(items, _item_keys(other.state.items), noise)
        ]
        # The order's packages with the news's items, when it names any.
        alike = [
            other
            for other in everyone.values()
            if _same_items(items, _item_keys(other.state.items), noise)
        ]
        if (
            items
            and not fitting
            and not alike
            and any(joinable(parcel, other, when) for other in everyone.values())
        ):
            # Those that may hold them, named otherwise (see _loosely_fits()).
            ordered = _ordered(
                data,
                keys,
                _closing_ids(parcel),
                None if when is None else _side_news(parcel, when),
                finder,
            )
            alike = [
                other
                for other in everyone.values()
                if _loosely_fits(
                    items, other.id, _item_keys(other.state.items), ordered, noise
                )
            ]
            fitting = [
                other
                for other in alike
                if other.id in others and joinable(parcel, other, when)
            ]
        # The order's only package with the news's items, when it names any,
        # also once closed by then: its carrier told first.
        same = alike
        if (
            len(same) == 1
            and same[0].id not in others
            and joinable(parcel, same[0], when)
        ):
            fitting = same
        elif len(others) > 1:
            # Of several open then, the only one with its items, when it names
            # any (see _fit()); else the user says which.
            same = [other for other in alike if other.id in others]
            if len(same) != 1 or not any(other is same[0] for other in fitting):
                undecided.add(parcel.id)
                if fitting:
                    several.append((parcel, fitting))
                continue
            fitting = same
        if fitting:
            other = fitting[0]
            if not _may_share_parcels(other, parcel):
                hold_guess(data, other.origins, parcel.origins, REASON_SAME_ORDER)
                continue
            _auto_merge(data, other, parcel, REASON_SAME_ORDER, now, result)
            return True
        if items and not alike and len(others) == 1:
            # Other items than the order's only package then, which none of
            # the order's e-mails names elsewhere: the user decides, as when
            # it's read after the package (see _order_package()).
            only = next(iter(others.values()))
            if joinable(parcel, only, when) and not _elsewhere(
                items,
                only.id,
                _item_keys(only.state.items),
                _ordered(data, keys, _closing_ids(parcel), finder=finder),
                noise,
            ):
                undecided.add(parcel.id)
                several.append((parcel, [only]))

    partners: dict[str, set[str]] = defaultdict(set)
    for parcels in by_order.values():
        for first, second in combinations(parcels, 2):
            if (
                not (_finished(first) and _finished(second))
                and recent(first, second)
                and _same_items(_order_items(first), _order_items(second), noise)
                and mergeable(first, second)
            ):
                partners[first.id].add(second.id)
                partners[second.id].add(first.id)
    for pid in sorted(partners):
        if len(partners[pid]) != 1 or pid in undecided:
            continue
        other_id = next(iter(partners[pid]))
        if partners[other_id] != {pid} or other_id in undecided:
            continue
        target, other = sorted(
            (data.parcels[pid], data.parcels[other_id]),
            key=lambda parcel: (
                not parcel.state.tracking_number,
                not parcel.state.amazon_shipment_ids,
                first_news(parcel) or parcel.created,
                parcel.id,
            ),
        )
        if not _may_share_parcels(target, other):
            hold_guess(data, target.origins, other.origins, REASON_SAME_ORDER)
            continue
        _auto_merge(data, target, other, REASON_SAME_ORDER, now, result)
        return True

    for parcel in sorted(data.parcels.values(), key=lambda p: p.id):
        if not _untracked(parcel) or not (keys := parcel_order_keys(parcel)):
            continue
        others = {
            other.id: other
            for key in keys
            for other in by_order[key]
            if other.id != parcel.id
            and other.archived is None
            and other.state.status is not ParcelStatus.RETURNED
        }
        if len(others) != 1:
            continue
        other = next(iter(others.values()))
        if (
            _tracked(other)
            and not _different_items(
                _item_keys(parcel.state.items), _item_keys(other.state.items), noise
            )
            and recent(parcel, other)
            and mergeable(other, parcel)
        ):
            if not _may_share_parcels(other, parcel):
                hold_guess(data, other.origins, parcel.origins, REASON_SAME_ORDER)
                continue
            _auto_merge(data, other, parcel, REASON_SAME_ORDER, now, result)
            return True
    return False


def _join_typed(
    data: ParcelsData,
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> None:
    """Join a parcel typed under an order's number to the order's parcel.

    One typed before the order's parcel came, or before Parcels joined such
    numbers, joins the order's only open parcel, undoably. With several,
    also when the user kept it apart from some of them, or when a guess may
    not put them together (see :func:`_may_share`), the user gets a
    suggestion for each one it isn't kept apart from.
    """
    while True:
        found: list[tuple[Parcel, list[Parcel]]] = []
        for parcel in sorted(data.parcels.values(), key=lambda p: p.id):
            if (key := typed_order_key(parcel)) is None or not _typed_order_only(
                parcel, key
            ):
                continue
            open_ = _typed_candidates(data, key, parcel)
            candidates = [other for other in open_ if not apart(parcel, other)]
            if (
                len(open_) == 1
                and candidates
                and _may_share_parcels(candidates[0], parcel)
                and _may_auto_merge(candidates[0], parcel)
            ):
                _auto_merge(data, candidates[0], parcel, REASON_SAME_ORDER, now, result)
                break
            found.append((parcel, candidates))
        else:
            break
    seen = {
        frozenset((suggestion.parcel_id, candidate))
        for suggestion in result.suggestions
        for candidate in suggestion.candidates
    }
    for parcel, candidates in found:
        for other in candidates:
            if (pair := frozenset((other.id, parcel.id))) not in seen:
                seen.add(pair)
                result.suggestions.append(
                    _suggestion(other, [parcel], None, REASON_SAME_ORDER)
                )


def _reconcile_pool(data: ParcelsData, start: datetime) -> list[Parcel]:
    """Return the parcels with recent news that can still be reconciled."""
    return sorted(
        (
            parcel
            for parcel in data.parcels.values()
            if parcel.state.status
            not in (ParcelStatus.CANCELLED, ParcelStatus.RETURNED)
            and any(time >= start for time in _news_times(parcel))
        ),
        key=lambda parcel: (parcel.created, parcel.id),
    )


def _absorb_by_domain(
    data: ParcelsData,
    pool: list[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> None:
    """Let a shop's tracked shipments absorb its parcel without a number.

    A shop often sends an order's "shipped" e-mail without a tracking number
    and then forwards the carrier's notices from its own domain, without the
    order number. The parcel of the "shipped" e-mail joins the shipments that
    follow within a few days, when it's the only such parcel. With several,
    the user gets a suggestion.
    """
    untracked: dict[str, list[Parcel]] = defaultdict(list)
    tracked: dict[str, list[tuple[datetime, Parcel]]] = defaultdict(list)
    for parcel in pool:
        state = parcel.state
        shop_mail: dict[str, datetime] = {}
        for origin in parcel.origins.values():
            if origin.message is not None and is_shop_sender(origin.label):
                when = shop_mail.get(origin.label)
                shop_mail[origin.label] = min(when or origin.time, origin.time)
        for label, when in shop_mail.items():
            if state.tracking_number:
                tracked[label].append((when, parcel))
            elif not state.amazon_shipment_ids and not state.terminal:
                untracked[label].append(parcel)

    edges: dict[str, set[str]] = defaultdict(set)
    first_mail: dict[str, datetime] = {}
    for label, parcels in untracked.items():
        for parcel in parcels:
            first = first_news(parcel)
            last = _last_activity(parcel)
            if first is None or last is None:
                continue
            key = merchant_key(parcel.state.merchant)
            for when, other in tracked.get(label, ()):
                if (
                    first < when <= last + DOMAIN_ABSORB_WINDOW
                    and _keys_compatible(key, merchant_key(other.state.merchant))
                    and not _parcels_conflict(parcel, other)
                    and not apart(parcel, other)
                ):
                    edges[parcel.id].add(other.id)
                    edges[other.id].add(parcel.id)
                    first_mail[other.id] = min(first_mail.get(other.id, when), when)

    for component in _components(edges):
        targets = sorted(
            (pid for pid in component if pid in first_mail),
            key=lambda pid: (first_mail[pid], pid),
        )
        sources = sorted(pid for pid in component if pid not in first_mail)
        target = data.parcels[targets[0]]
        parcels = [data.parcels[pid] for pid in sources]
        if (
            len(parcels) == 1
            and _may_auto_merge(target, parcels[0])
            and _may_share_parcels(target, parcels[0])
        ):
            _auto_merge(
                data, target, parcels[0], REASON_SAME_MERCHANT_DOMAIN, now, result
            )
            continue
        if open_parcels := [parcel for parcel in parcels if parcel.archived is None]:
            result.suggestions.append(
                _suggestion(target, open_parcels, None, REASON_SAME_MERCHANT_DOMAIN)
            )


def _expected_days(parcel: Parcel) -> tuple[date, date] | None:
    """Return the days a parcel without a tracking number arrived or was due."""
    if (delivered := _reported_delivery(parcel)) is not None:
        day = local_date(delivered)
        return day, day
    if (eta := parcel.state.eta) is not None:
        return eta.start, eta.end
    return None


def _delivery_day(parcel: Parcel) -> date | None:
    """Return the day a tracked parcel was delivered or is out for delivery."""
    state = parcel.state
    if (delivered := _real_delivery(parcel)) is not None:
        return local_date(delivered)
    if state.status is ParcelStatus.OUT_FOR_DELIVERY:
        if state.eta is not None:
            return state.eta.end
        if state.status_time is not None and not state.status_undated:
            return local_date(state.status_time)
    return None


def _shop_keys(parcel: Parcel) -> set[str]:
    """Return the names a parcel's shop goes by: its merchant, and its seller.

    A marketplace's carrier names the seller rather than the marketplace,
    and "Loja Exemplo (Exemplo Lda)" may go by its brand or its company.
    """
    return _names_of_shop(parcel.state.merchant, parcel.state.seller)


def _names_of_shop(merchant: str | None, seller: str | None) -> set[str]:
    """Return the names a shop goes by, from its merchant and its seller.

    See :func:`_shop_keys`.
    """
    keys = {merchant_key(merchant)}
    if seller:
        brand, _, company = seller.partition("(")
        keys.update(
            key
            for name in (seller, brand, company.partition(")")[0])
            if len(key := merchant_key(name)) >= SELLER_KEY_MIN_LENGTH
        )
    return keys - {""}


# --- Amazon shipments and the carrier's package -----------------------------------

# A place from the Parcel app is a name, not a sentence: "Vila Exemplo".
PLACE_MAX_WORDS = 8
PLACE_MAX_LENGTH = 60
# A place's words, folded: letters only, of three or more.
_PLACE_WORD = re.compile(r"[a-z]+")
# A code in short brackets, as "(CO)", "(OFC )" or "(OLX)".
_PLACE_CODE = re.compile(r"\(\s*[^()]{0,5}\s*\)")
# German "ae", "oe" and "ue" for "\u00e4", "\u00f6" and "\u00fc": "Koeln" is
# "K\u00f6ln".
_PLACE_UMLAUT = re.compile(r"([aou])e")
# Words that tell no place by themselves: a facility's kind, a country, a
# carrier, or a short link word (#38 round 1).
_NOT_PLACE_WORDS = frozenset(
    {
        "centro",
        "center",
        "centre",
        "zentrum",
        "centrale",
        "central",
        "operacional",
        "operativo",
        "operativa",
        "operacion",
        "operations",
        "plataforma",
        "platform",
        "hub",
        "depot",
        "deposito",
        "station",
        "estacao",
        "estacion",
        "stazione",
        "ofc",
        "terminal",
        "gateway",
        "distribution",
        "distribuicao",
        "distribucion",
        "distribuzione",
        "verteilzentrum",
        "paketzentrum",
        "zustellbasis",
        "briefzentrum",
        "logistics",
        "logistica",
        "logistik",
        "sorting",
        "facility",
        "instalacao",
        "instalacion",
        "warehouse",
        "armazem",
        "almacen",
        "magazzino",
        "agence",
        "agencia",
        "agenzia",
        "filiale",
        "office",
        "posto",
        "postal",
        "post",
        "delegacion",
        "delegacao",
        "nave",
        "international",
        "internacional",
        "nacional",
        "national",
        "regional",
        "delivery",
        "entrega",
        "reparto",
        "consegna",
        "zustellung",
        "livraison",
        "bezorging",
        "sede",
        # French, Italian and Dutch facilities (#38 round 2).
        "tri",
        "plateforme",
        "messagerie",
        "colis",
        "acheminement",
        "entrepot",
        "bureau",
        "poste",
        "transit",
        "relais",
        "pic",
        "pfc",
        "ppdc",
        "smistamento",
        "polo",
        "logistico",
        "spedizioni",
        "transito",
        "corriere",
        "postale",
        "sorteercentrum",
        "sorteercenter",
        "sorteer",
        "sortering",
        "distributiecentrum",
        "pakketcentrum",
        "vestiging",
        "magazijn",
        "centrum",
        "overslag",
        "sortierzentrum",
        "base",
        "unidade",
        "unidad",
        "unit",
        "portugal",
        "espana",
        "spain",
        "germany",
        "deutschland",
        "alemanha",
        "alemania",
        "france",
        "franca",
        "francia",
        "frankreich",
        "italy",
        "italia",
        "italien",
        "netherlands",
        "nederland",
        "holanda",
        "belgium",
        "belgique",
        "belgie",
        "belgica",
        "luxembourg",
        "luxemburgo",
        "austria",
        "osterreich",
        "switzerland",
        "schweiz",
        "suisse",
        "suica",
        "suiza",
        "poland",
        "polska",
        "polonia",
        "ireland",
        "irlanda",
        "united",
        "kingdom",
        "china",
        "usa",
        "czechia",
        "czech",
        "denmark",
        "sweden",
        "ctt",
        "expresso",
        "dhl",
        "dpd",
        "gls",
        "ups",
        "fedex",
        "tnt",
        "seur",
        "mrw",
        "nacex",
        "paack",
        "correos",
        "express",
        "amazon",
        "inpost",
        "postnl",
        "bpost",
        "hermes",
        "evri",
        "colissimo",
        "chronopost",
        "the",
        "and",
        "for",
        "del",
        "des",
        "der",
        "die",
        "das",
        "dos",
        "von",
        "van",
        "per",
        "por",
        "para",
    }
)
# Amazon's tracking says "Entrega em curso" when the van leaves, which no
# e-mail of the carriers says.
_VAN_OUT_PHRASES = (
    *KIND_PHRASES[MailKind.OUT_FOR_DELIVERY],
    *TRACKER_OUT_FOR_DELIVERY,
    "em entrega",
)
# A carrier's first event, when the sender made the label: two packages of one
# sender can share its minute, so it tells no package apart (#38).
_INFO_RECEIVED_PHRASES = (
    "informacao recebida",
    "informacao do envio recebida",
    "information received",
    "shipment information received",
    "instruction data provided",
    "electronic information submitted",
    "label created",
    "shipping label created",
    "informacion recibida",
    "datos del envio recibidos",
    "sendungsdaten ubermittelt",
    "elektronisch angekundigt",
    "informations recues",
    "informazioni ricevute",
    "zending aangemeld",
)
# What carriers write when the sender made the label, before they have the
# package: no scan, so no time it was seen at. Only for the first real scan
# (see _real_scans); joins by scans use _INFO_RECEIVED_PHRASES (#46 review 3).
_LABEL_MADE_PHRASES = (
    "a informacao sobre o envio foi recebida",
    "aguarda entrada",
    "foram introduzidos no sistema",
    # GLS: "The parcel data was entered into the GLS IT system" (#53).
    "data was entered into the gls",
    "hemos recibido la informacion",
    "hemos recibido los datos",
    "instruction data for this shipment",
    "shipper created a label",
    "shipment information sent",
    "shipment has been registered",
    "order submitted",
    "auftragsdaten",
    "vom absender elektronisch",
    "is aangemeld",
)


@dataclass(frozen=True, slots=True)
class AmazonEvidence:
    """When and where Amazon's tracking says a shipment was delivered.

    With ``timeless``, Amazon gave the day but not the time.
    """

    delivered: datetime
    timeless: bool
    place: str | None


@dataclass(frozen=True, slots=True)
class _Mark:
    """A time a shipment or package was seen at, and where.

    A scan's time (Amazon's tracking, 17TRACK, the Parcel app) is the
    carrier's; an e-mail leaves some time after what it tells. ``info`` is
    the carrier's first event, when the sender made the label.
    """

    time: datetime
    place: str | None = None
    scan: bool = False
    info: bool = False
    # Any carrier's words for the label made, "information received"'s too.
    label: bool = False


def _info_received(event: ParcelEvent) -> bool:
    """Return whether an event is a carrier's "information received"."""
    return event.status in (ParcelStatus.ORDERED, ParcelStatus.SHIPPED) or (
        bool(event.label)
        and phrase_regex(_INFO_RECEIVED_PHRASES).search(fold_text(event.label or ""))
        is not None
    )


def label_made(event: ParcelEvent) -> bool:
    """Return whether an event only says the sender made the label."""
    return _info_received(event) or (
        bool(event.label)
        and phrase_regex(_LABEL_MADE_PHRASES).search(fold_text(event.label or ""))
        is not None
    )


# What the Parcel app's only event of an Amazon order it got no shipment
# news of says in its languages: "Ordered", "Pedido". With code 8, that
# order is ordered, not shipped (#40).
ORDERED_EVENT_RE = re.compile(
    r"(?:ordered|order placed|pedido(?: (?:realizado|efetuado|efectuado))?"
    r"|encomenda(?: efetuada)?|encomendado|bestellt|bestellung aufgegeben"
    r"|commande(?: passee)?|ordinato|ordine effettuato|besteld"
    r"|bestelling geplaatst)"
)


def ordered_event(info: str | None) -> bool:
    """Return whether a Parcel app event says only that the order was placed,
    wherever: "Pedido", "Ordered, Madrid"."""
    if not info:
        return False
    text = fold(info).split(",", 1)[0].strip(" .")
    return bool(ORDERED_EVENT_RE.fullmatch(text))


def _van_out(event: ParcelEvent) -> bool:
    """Return whether an event says the parcel left for delivery."""
    return (
        event.status is ParcelStatus.OUT_FOR_DELIVERY
        or event.kind is MailKind.OUT_FOR_DELIVERY
        or (
            bool(event.label)
            and phrase_regex(_VAN_OUT_PHRASES).search(fold_text(event.label or ""))
            is not None
        )
    )


def _amazon_tracking(origin: Origin) -> bool:
    """Return whether an origin is the Parcel app's tracking of an Amazon order."""
    return (
        origin.source is Source.PARCELAPP
        and bool(origin.order_numbers)
        and not origin.tracking_number
    )


def _carries(parcel: Parcel) -> bool:
    """Return whether a parcel holds the Parcel app's tracking of Amazon's."""
    return any(_amazon_tracking(origin) for origin in parcel.origins.values())


def _amazon_mail(origin: Origin) -> bool:
    """Return whether an origin is one of Amazon's e-mails."""
    return (
        origin.message is not None
        and (info := lookup(origin.label or "")) is not None
        and info.parser == "amazon"
    )


def _exact(event: ParcelEvent) -> bool:
    """Return whether an event tells a time it was really seen at."""
    return (
        not event.inferred
        and not event.undated
        and event.source is not Source.MANUAL
        and (event.status is not None or bool(event.label))
    )


def _is_shipment(parcel: Parcel) -> bool:
    """Return whether a parcel is an Amazon shipment the Parcel app follows.

    It has no carrier's number: the package that carried it is another
    parcel.
    """
    state = parcel.state
    return (
        not state.tracking_number
        and state.status not in (ParcelStatus.CANCELLED, ParcelStatus.RETURNED)
        and _carries(parcel)
    )


def _is_box(parcel: Parcel) -> bool:
    """Return whether a parcel is a carrier's package of no shop's order.

    The orders of the Amazon shipments it carries don't count: one package
    may carry several. Amazon's e-mail giving a shipment's carrier number
    tells one shipment it carries, not that it carries no other (#38).
    """
    state = parcel.state
    if not state.tracking_number:
        return False
    carried: set[str] = set()
    for origin in parcel.origins.values():
        keys = origin_order_keys(origin, state.merchant)
        if origin.tracking_number and keys:
            if not (origin.amazon_shipment_id and _amazon_mail(origin)):
                return False
            carried |= keys
        if _amazon_tracking(origin):
            carried |= keys
    return parcel_order_keys(parcel) <= carried


def _day_box(parcel: Parcel) -> bool:
    """Return whether a carrier's package may hold the day's orders, for
    showing and counting them (see :func:`boxes_of_day`, #46).

    It may while no shop's own e-mail names its number with an order: the
    orders that joined it, by a guess, a scan or by hand, don't change that,
    nor does Amazon's e-mail giving a shipment's number (#38). Unlike
    :func:`_is_box`, it decides no merge and asks no question.
    """
    state = parcel.state
    return bool(state.tracking_number) and not any(
        origin.tracking_number
        and origin_order_keys(origin, state.merchant)
        and not (origin.amazon_shipment_id and _amazon_mail(origin))
        for origin in parcel.origins.values()
    )


def _own_origin(origin: Origin) -> bool:
    """Return whether an origin tells about a package itself.

    Not the user's edits, nor Amazon's e-mails or tracking of the shipments
    it carries.
    """
    return (
        origin.source is not Source.MANUAL
        and origin.amazon_shipment_id is None
        and not (origin.order_numbers and not origin.tracking_number)
        and not _amazon_mail(origin)
    )


def _codes(part: str) -> bool:
    """Return whether a part of a label is only two-letter codes: "PT PT"."""
    words = part.split()
    return bool(words) and all(len(word) == 2 and word.isalpha() for word in words)


def _place(event: ParcelEvent) -> str | None:
    """Return the place a Parcel app event names, or None.

    The app writes an event as "<what>, <place>", maybe followed by the
    country's code, even twice: "Entregue, Vila Exemplo, PT PT". A carrier's
    event may add an empty or coded state and the country's name: "Arrived
    at Facility, Vila Exemplo, , Germany".
    """
    if event.source is not Source.PARCELAPP or not event.label:
        return None
    parts = [part.strip() for part in event.label.split(",")]
    while len(parts) > 1 and _codes(parts[-1]):
        parts.pop()
    if len(parts) < 2:
        return None
    place = parts[-1]
    if len(parts) >= 4 and (not parts[-2] or _codes(parts[-2])):
        place = parts[-3]
    if (
        not place
        or len(place) > PLACE_MAX_LENGTH
        or len(place.split()) > PLACE_MAX_WORDS
        or not any(char.isalpha() for char in place)
        or place.endswith((".", "!", "?", "…"))
    ):
        return None
    return place


def _telling_words(place: str | None) -> frozenset[str]:
    """Return the words that tell a place: letters only, three or more,
    without numbers, codes, countries, carriers or the words for a facility
    (see ``_NOT_PLACE_WORDS``), "ae", "oe" and "ue" read as umlauts and
    "\u00df" as "ss" (#38 rounds 1 and 2)."""
    if not place:
        return frozenset()
    text = _PLACE_CODE.sub(" ", fold_text(place).replace("\u00df", "ss"))
    words = (_PLACE_UMLAUT.sub(r"\1", word) for word in _PLACE_WORD.findall(text))
    return frozenset(
        word for word in words if len(word) >= 3 and word not in _NOT_PLACE_WORDS
    )


def _places_differ(first: str | None, second: str | None) -> bool:
    """Return True when two places share no telling word: they're other
    places (see :func:`_telling_words`)."""
    one, two = _telling_words(first), _telling_words(second)
    return bool(one) and bool(two) and one.isdisjoint(two)


def _agrees(amazon: _Mark, own: _Mark) -> bool:
    """Return whether a package's own news repeats one of Amazon's."""
    return (
        amazon.time - AGREE_BEFORE <= own.time <= amazon.time + AGREE_AFTER
        and not _places_differ(amazon.place, own.place)
    )


def _hand_marks(parcel: Parcel) -> list[datetime]:
    """Return when the user marked a parcel delivered."""
    return [
        event.time
        for event in parcel.events
        if event.source is Source.MANUAL
        and event.status is ParcelStatus.DELIVERED
        and not event.inferred
    ]


def _said_came_since(parcel: Parcel, since: datetime) -> bool:
    """Return whether the user said a parcel came since a time: marked it
    delivered by hand, or kept a delivery Parcels inferred (#54).

    When the user did so counts, not when it came. A mark saved before
    0.7.5 doesn't say when the user acted: it counts only when it came since
    then, as the user can only have acted later.
    """
    return any(
        event.source is Source.MANUAL
        and event.status is ParcelStatus.DELIVERED
        and not event.inferred
        and (event.noted or event.time) >= since
        for event in parcel.events
    )


def _by_hand(parcel: Parcel) -> bool:
    """Return whether a parcel's delivery time is when the user marked it.

    It had come by then, maybe hours before.
    """
    return _real_delivery(parcel) is not None and _reported_delivery(parcel) is None


def _came_together(
    first: datetime, first_by_hand: bool, second: datetime, second_by_hand: bool
) -> bool:
    """Return whether two deliveries may have been one.

    A delivery marked by hand had come by then: only a later one rules it
    out.
    """
    if first_by_hand and second_by_hand:
        return True
    if first_by_hand:
        return second <= first + BOX_DELIVERY_SLACK
    if second_by_hand:
        return first <= second + BOX_DELIVERY_SLACK
    return abs(first - second) <= BOX_DELIVERY_SLACK


def _amazon_marks(parcel: Parcel) -> tuple[_Mark | None, list[_Mark]]:
    """Return Amazon's delivery of a shipment, and its other news but the van.

    Several packages in one van leave and come together; only their other
    news tells them apart.
    """
    return _tracking_marks(parcel, _tracking_of(parcel))


def _tracking_of(parcel: Parcel) -> set[str]:
    """Return the origins of a parcel that are Amazon's tracking."""
    return {oid for oid, origin in parcel.origins.items() if _amazon_tracking(origin)}


def _tracking_marks(
    parcel: Parcel, tracking: Collection[str]
) -> tuple[_Mark | None, list[_Mark]]:
    """Return the delivery some of Amazon's tracking tells, and its other news.

    Its other news leaves out the van leaving, see :func:`_amazon_marks`.
    """
    events = [
        event for event in parcel.events if event.origin in tracking and _exact(event)
    ]
    done = [event for event in events if event.status is ParcelStatus.DELIVERED]
    delivered = None
    if done:
        last = max(done, key=lambda event: event.time)
        delivered = _Mark(last.time, _place(last), scan=True)
    further = [
        _Mark(event.time, _place(event), scan=True)
        for event in events
        if event.status is not ParcelStatus.DELIVERED and not _van_out(event)
    ]
    return delivered, further


def _box_evidence(box: Parcel) -> tuple[list[_Mark], list[_Mark]]:
    """Return a package's own deliveries, and its other news but the van.

    The other news are the scans 17TRACK and the Parcel app give, and the
    carrier's first e-mail, sent when the package reached it.
    """
    own = {oid: origin for oid, origin in box.origins.items() if _own_origin(origin)}
    delivered: list[_Mark] = []
    further: list[_Mark] = []
    for event in box.events:
        origin = own.get(event.origin or "")
        if origin is None or not _exact(event):
            continue
        scan = origin.message is None
        if event.status is ParcelStatus.DELIVERED:
            delivered.append(_Mark(event.time, _place(event), scan))
        elif scan and not _van_out(event):
            further.append(
                _Mark(
                    event.time,
                    _place(event),
                    scan=True,
                    info=_info_received(event),
                    label=label_made(event),
                )
            )
    mails = sorted(
        (origin for origin in own.values() if origin.message is not None),
        key=lambda origin: (origin.time, origin.id),
    )
    if mails and not any(
        event.origin == mails[0].id
        and (event.status is ParcelStatus.DELIVERED or _van_out(event))
        for event in box.events
    ):
        further.append(_Mark(mails[0].time))
    return delivered, further


def _contradicted(
    at: datetime, marks: Iterable[_Mark], bounds: Iterable[datetime]
) -> bool:
    """Return whether a package's delivery rules out one at ``at``.

    A scan gives the time, which must be within two hours. An e-mail or the
    user's mark says only that it had come by then: it rules out a delivery
    more than two hours later.
    """
    marks = list(marks)
    if scans := [mark.time for mark in marks if mark.scan]:
        return not any(abs(time - at) <= CONTRADICTION_GAP for time in scans)
    upper = [mark.time for mark in marks if not mark.scan] + list(bounds)
    return bool(upper) and min(upper) < at - CONTRADICTION_GAP


def amazon_contradicts(shipment: Parcel, box: Parcel) -> bool:
    """Return whether Amazon's tracking rules out that a package held a parcel.

    The parcel has no carrier's number and Amazon's tracking says when it
    was delivered; the package was delivered at another time.
    """
    if shipment.state.tracking_number or not box.state.tracking_number:
        return False
    mark, _further = _amazon_marks(shipment)
    if mark is None:
        return False
    delivered, _further = _box_evidence(box)
    return _contradicted(mark.time, delivered, _hand_marks(box))


def amazon_disagree(first: Parcel, second: Parcel) -> bool:
    """Return whether Amazon's tracking rules out that two parcels are one."""
    return amazon_contradicts(first, second) or amazon_contradicts(second, first)


def amazon_evidence(parcel: Parcel) -> AmazonEvidence | None:
    """Return when and where Amazon's tracking says a shipment was delivered."""
    if not _is_shipment(parcel):
        return None
    tracking = _tracking_of(parcel)
    found = [
        event
        for event in parcel.events
        if event.origin in tracking
        and event.status is ParcelStatus.DELIVERED
        and not event.inferred
        and event.source is not Source.MANUAL
        and day_known(event)
    ]
    if not found:
        return None
    event = max(found, key=lambda event: event.time)
    return AmazonEvidence(event.time, event.undated, _place(event))


def _may_carry(
    shipment: Parcel, box: Parcel, apart: Callable[[Parcel, Parcel], bool]
) -> bool:
    """Return whether a package may have carried an Amazon shipment.

    Not another carrier's, another shop's, a private package with a public
    shipment, or one the user keeps apart.
    """
    if box.private and not shipment.private:
        return False
    if not _same_carrier(shipment.state.carrier, box.state.carrier):
        return False
    keys, box_keys = _shop_keys(shipment), _shop_keys(box)
    if keys and box_keys and keys.isdisjoint(box_keys):
        return False
    return not apart(shipment, box) and not _parcels_conflict(
        shipment, box, carried=True
    )


def _carry(
    data: ParcelsData, box: Parcel, shipment: Parcel, now: datetime, result: Reconciled
) -> bool:
    """Merge an Amazon shipment into the package that carried it, undoably.

    Shipments linked one by one leave as their own parcels on undo. A
    package or shipment merged by another guess isn't merged again.
    """
    earlier = box.auto_merged
    if earlier is not None and earlier.reason != REASON_AMAZON_TRACKING:
        return False
    if (
        shipment.auto_merged is not None
        and shipment.auto_merged.reason != REASON_SAME_ORDER
    ):
        return False
    if earlier is None:
        _auto_merge(data, box, shipment, REASON_AMAZON_TRACKING, now, result)
        return True
    present = tuple(
        sorted(
            earlier.all_origins & box.origins.keys(),
            key=lambda oid: (box.origins[oid].time, oid),
        )
    )
    groups = earlier.groups or ((present,) if present else ())
    moving = tuple(
        sorted(shipment.origins, key=lambda oid: (shipment.origins[oid].time, oid))
    )
    _auto_merge(data, box, shipment, REASON_AMAZON_TRACKING, now, result)
    if (flag := box.auto_merged) is not None:
        box.auto_merged = replace(flag, groups=(*groups, moving))
    return True


def _linkable_packages(data: ParcelsData) -> Iterator[Parcel]:
    """Yield the carriers' packages an Amazon shipment may be linked to.

    Packages put away count too; cancelled and returned ones don't.
    """
    for parcel in data.parcels.values():
        if parcel.state.status not in (
            ParcelStatus.CANCELLED,
            ParcelStatus.RETURNED,
        ) and _is_box(parcel):
            yield parcel


def _side(parcel: Parcel, origins: Collection[str]) -> Parcel:
    """Return what a parcel would be with only some of its origins.

    Nothing changes: it only weighs what each side of a merge tells.
    """
    kept = set(origins)
    return Parcel(
        id=parcel.id,
        created=parcel.created,
        updated=parcel.updated,
        origins={oid: parcel.origins[oid] for oid in kept},
        events=[event for event in parcel.events if event.origin in kept],
        private=parcel.private,
        delivery_rejected=parcel.delivery_rejected,
        not_mine=parcel.not_mine,
    )


def _undo_amazon_guesses(
    data: ParcelsData,
    pool: list[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> int:
    """Undo the shop's guesses that later news proves wrong.

    A guess put an order and a carrier's package together because the shop
    and the day matched. It is undone, as Undo would, when the shop's own
    e-mails say the order went out for delivery on a later day than the
    package came, and at least 6 hours after it, with Amazon's tracking or
    without (see :func:`_out_later`, #38 round 3). For an Amazon shipment,
    also when Amazon's tracking rules the package out; when exactly one
    other package repeats the shipment's times as
    :func:`_link_amazon_shipments` asks and the merged one doesn't; when a
    package of any carrier repeats more of its scans to the minute than the
    merged one (see :func:`_repeated_more`); or when it has news more than
    half an hour after the package came (see :func:`_news_after`, #38 round
    3). It is undone too, before the shipment came or after, when the merged
    package repeats none of the shipment's times and its tracking points to
    other packages, see :func:`_pointed`: a package that held the shipment
    repeats at least one of them, the minute it reached the carrier or the
    one it came. The two are then kept apart, and the order is linked like
    any other. The e-mails its order put in the parcel after the guess,
    naming only that order, leave with it (see :func:`_later_order_mail`).
    Each side is weighed as Undo would leave it: the user's edits stay with
    the parcel, so a guess the user gave a tracking number stays. The user's
    merges, other links and parcels put away stay, and so does a shipment
    merged with another one's tracking, or with an e-mail naming no package.
    Returns how many guesses were undone.
    """
    index: defaultdict[int, list[tuple[Parcel, _Mark]]] | None = None
    undone = 0
    for parcel in pool:
        flag = parcel.auto_merged
        if (
            flag is None
            or flag.reason not in (REASON_SAME_MERCHANT_ETA, REASON_SAME_MERCHANT_DAY)
            or parcel.id in result.removed
            or parcel.archived is not None
        ):
            continue
        parts = _undo_parts(flag, parcel)
        if len(parts) != 1 or split_problem(parcel, parts[0]) is not None:
            continue
        staying = parcel.origins.keys() - parts[0]
        sides = [_side(parcel, parts[0]), _side(parcel, staying)]
        numbered = [side for side in sides if side.state.tracking_number]
        if len(numbered) != 1:
            continue
        [box] = numbered
        [order] = [side for side in sides if side is not box]
        later: set[str] = set()
        if box is sides[1] and not flag.groups:
            # The guess moved the order: its later e-mails stayed behind.
            later = _later_order_mail(order, box)
            if later:
                order = _side(parcel, order.origins.keys() | later)
                box = _side(parcel, box.origins.keys() - later)
        delivered, further = _box_evidence(box)
        came = min(
            [mark.time for mark in delivered] + _hand_marks(parcel), default=None
        )
        wrong = came is not None and _out_later(order, came)
        if not wrong and _is_shipment(order) and len(_tracking_of(order)) == 1:
            shipment = order
            marks = _amazon_marks(shipment)
            if marks[0] is not None:
                wrong = _contradicted(marks[0].time, delivered, _hand_marks(parcel))
                if not wrong and _agreement(marks, box) < 2:
                    agreeing = [
                        other
                        for other in _linkable_packages(data)
                        if other.id != parcel.id
                        and _agreement(marks, other) == 2
                        and _may_carry(shipment, other, apart)
                    ]
                    wrong = len(agreeing) == 1
            if not wrong and _agreement(marks, box) == 0:
                others = [other for other in _boxes(data) if other.id != parcel.id]
                wrong = bool(_pointed(shipment, others, apart))
            if not wrong and came is not None:
                wrong = _news_after(shipment, came, GUESS_NEWS_AFTER)
            if not wrong:
                if index is None:
                    index = _scan_index(data)
                wrong = _repeated_more(
                    parcel,
                    shipment,
                    [theirs for theirs in marks[1] if not _midnight(theirs.time)],
                    [
                        mark
                        for mark in further
                        if mark.scan and not mark.info and not _midnight(mark.time)
                    ],
                    index,
                    apart,
                )
        if not wrong:
            continue
        if later:
            parcel.auto_merged = _grown(flag, parcel, later)
        new = undo_auto_merge(data, parcel.id, now, box_stays=True)
        result.changed.add(parcel.id)
        if new is not None:
            result.changed.add(new.id)
            undone += 1
    return undone


def _later_order_mail(order: Parcel, box: Parcel) -> set[str]:
    """Return the e-mails on a package's side of a guess that name only the
    order the guess joined to it (#38 round 3).

    They name no package and no shipment, so the order put them in the
    parcel after the guess, and Undo would leave them with the package. One
    naming an order the package's own news names too stays.
    """
    keys = parcel_order_keys(order)
    if not keys:
        return set()
    merchant = order.state.merchant
    own: set[str] = set()
    mails: dict[str, set[str]] = {}
    for oid, origin in box.origins.items():
        found = origin_order_keys(origin, merchant)
        if (
            origin.message is not None
            and not origin.tracking_number
            and not origin.amazon_shipment_id
        ):
            mails[oid] = found
        else:
            own |= found
    return {
        oid
        for oid, found in mails.items()
        if found and found <= keys and not found & own
    }


def _out_later(order: Parcel, came: datetime) -> bool:
    """Return whether the shop's own e-mails say an order went out for
    delivery on a later local day than a package came, and at least
    OUT_LATER_AFTER after it: it wasn't in that package (#38 round 3)."""
    day = local_date(came)
    mails = {oid for oid, origin in order.origins.items() if origin.message is not None}
    return any(
        event.origin in mails
        and event.status is ParcelStatus.OUT_FOR_DELIVERY
        and not event.undated
        and not event.inferred
        and local_date(event.time) > day
        and event.time >= came + OUT_LATER_AFTER
        for event in order.events
    )


def _unlink_ruled_out(
    data: ParcelsData,
    pool: list[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> int:
    """Take back the shipments Amazon's tracking put in a package that later
    news rules out (#38).

    The package came over two hours before or after Amazon's tracking says
    the shipment came; the shipment has a scan that another of the
    carrier's packages repeats and this one doesn't; or a package of any
    carrier repeats more of its scans to the minute than this one. A join
    that rests on one scan is looked at again too: it's undone once a scan
    of the shipment made while the package was being scanned is missing
    from the package's, or the shipment has news after the package came; a
    join on two or more never is, for a missing scan alone (#38 round 1).
    Each such shipment leaves as its own parcel, as Undo leaves it, and the
    two are kept apart; the package keeps the others, and the shipment may
    join the right one in the same look. Packages put away stay as they
    are. Returns how many left.
    """
    index: defaultdict[int, list[tuple[Parcel, _Mark]]] | None = None
    undone = 0
    for parcel in pool:
        flag = parcel.auto_merged
        if (
            flag is None
            or flag.reason != REASON_AMAZON_TRACKING
            or parcel.id in result.removed
            or parcel.archived is not None
        ):
            continue
        box = _side(parcel, parcel.origins.keys() - flag.all_origins)
        if not box.state.tracking_number:
            continue
        delivered, further = _box_evidence(box)
        own = [m for m in further if m.scan and not m.info and not _midnight(m.time)]
        box_came = min(
            [mark.time for mark in delivered] + _hand_marks(parcel), default=None
        )
        for part in _undo_parts(flag, parcel):
            shipment = _side(parcel, part)
            if not _is_shipment(shipment):
                continue
            came, marks = _amazon_marks(shipment)
            wrong = came is not None and _contradicted(
                came.time, delivered, _hand_marks(parcel)
            )
            timed = [theirs for theirs in marks if not _midnight(theirs.time)]
            if not wrong and not _two_scans(
                {
                    (theirs.time, mine.time)
                    for theirs in timed
                    for mine in own
                    if _agrees(theirs, mine)
                }
            ):
                wrong = _missing_scan(timed, own) or (
                    box_came is not None and _news_after(shipment, box_came)
                )
            if not wrong:
                if index is None:
                    index = _scan_index(data)
                wrong = _repeated_more(parcel, shipment, timed, own, index, apart)
            for theirs in marks:
                if wrong:
                    break
                if _midnight(theirs.time) or any(_agrees(theirs, m) for m in own):
                    continue
                if index is None:
                    index = _scan_index(data)
                first = _minute(theirs.time - AGREE_BEFORE)
                wrong = any(
                    other.id != parcel.id
                    and _same_carrier(other.state.carrier, box.state.carrier)
                    and _agrees(theirs, mark)
                    for minute in range(first, _minute(theirs.time + AGREE_AFTER) + 1)
                    for other, mark in index.get(minute, ())
                )
            if not wrong:
                continue
            try:
                new = split_parcel(data, parcel.id, part, now)
            except DedupError:
                continue
            _shrink_flag(parcel, flag)
            flag = parcel.auto_merged
            result.changed.update((parcel.id, new.id))
            undone += 1
            if flag is None:
                break
    return undone


def _news_after(
    shipment: Parcel, came: datetime, after: timedelta = AGREE_AFTER
) -> bool:
    """Return whether Amazon's tracking of a shipment tells news more than
    ``after`` after a package came, other than its delivery: it wasn't in
    that package."""
    tracking = _tracking_of(shipment)
    return any(
        event.origin in tracking
        and _exact(event)
        and event.status is not ParcelStatus.DELIVERED
        and event.time > came + after
        for event in shipment.events
    )


def _repeated_more(
    parcel: Parcel,
    shipment: Parcel,
    marks: Collection[_Mark],
    own: Collection[_Mark],
    index: Mapping[int, list[tuple[Parcel, _Mark]]],
    apart: Callable[[Parcel, Parcel], bool],
) -> bool:
    """Return whether a package of any carrier that may have carried a
    shipment repeats more of its scans, to the minute, than the one it's in
    (#38 round 1)."""

    def same(theirs: _Mark, mark: _Mark) -> bool:
        return _minute(mark.time) == _minute(theirs.time) and _agrees(theirs, mark)

    mine = sum(1 for theirs in marks if any(same(theirs, mark) for mark in own))
    counts: Counter[str] = Counter()
    others: dict[str, Parcel] = {}
    for theirs in marks:
        repeating = {
            other.id: other
            for other, mark in index.get(_minute(theirs.time), ())
            if other.id != parcel.id and same(theirs, mark)
        }
        counts.update(repeating.keys())
        others.update(repeating)
    return any(
        count > mine and _may_carry(shipment, others[pid], apart)
        for pid, count in counts.items()
    )


def _scan_index(data: ParcelsData) -> defaultdict[int, list[tuple[Parcel, _Mark]]]:
    """Return the carriers' packages' own scans by minute, as
    :func:`_link_before_delivery` compares them."""
    index: defaultdict[int, list[tuple[Parcel, _Mark]]] = defaultdict(list)
    for box in _linkable_packages(data):
        _delivered, further = _box_evidence(box)
        for mark in further:
            if mark.scan and not mark.info and not _midnight(mark.time):
                index[_minute(mark.time)].append((box, mark))
    return index


def _shrink_flag(parcel: Parcel, flag: AutoMerge) -> None:
    """Keep a guess flag to the origins still in the parcel, or clear it."""
    left = sorted(
        flag.all_origins & parcel.origins.keys(),
        key=lambda oid: (parcel.origins[oid].time, oid),
    )
    if not left:
        parcel.auto_merged = None
        return
    groups = tuple(
        kept
        for group in flag.groups
        if (kept := tuple(oid for oid in group if oid in parcel.origins))
    )
    parcel.auto_merged = AutoMerge(
        origin=left[0],
        at=flag.at,
        reason=flag.reason,
        origins=tuple(left[1:]),
        groups=groups if len(groups) > 1 else (),
    )


def _link_amazon_shipments(
    data: ParcelsData,
    pool: list[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
    *,
    undone: int = 0,
) -> set[str]:
    """Link Amazon shipments to the carriers' packages that carried them.

    Amazon's tracking of a shipment, which the Parcel app follows, repeats
    the scans of the carrier's package to the minute. A package carried it
    when it was delivered that minute and one more of its news agrees: a
    scan, or its first e-mail, sent when the package reached the carrier.
    The van leaving doesn't count, since a van takes many packages. When
    exactly one package agrees, the shipment merges into it, undoably; when
    several do, each is suggested. A package delivered at another time is
    ruled out. A shipment still on its way is linked by its scans alone, see
    :func:`_link_before_delivery`. ``undone`` counts the guesses Amazon's
    tracking proved wrong this time. Returns the shipments that were linked
    or suggested. The packages it doesn't join, asked about or put away, are
    tied to it (see :attr:`Reconciled.tied`).
    """
    shipments = [
        parcel
        for parcel in pool
        if parcel.id not in result.removed and _is_shipment(parcel)
    ]
    previous = data.engine.get(AMAZON_LINKS_KEY)
    if not shipments and not isinstance(previous, Mapping) and not undone:
        return set()
    evidence: list[tuple[Parcel, list[_Mark], list[_Mark], list[datetime]]] = []
    for box in _linkable_packages(data):
        delivered, further = _box_evidence(box)
        evidence.append((box, delivered, further, _hand_marks(box)))
    boxes: list[tuple[Parcel, list[_Mark], list[_Mark], list[datetime], date | None]]
    boxes = []
    for box, delivered, further, hands in evidence:
        if delivered or hands:
            came = _real_delivery(box)
            boxes.append(
                (
                    box,
                    delivered,
                    further,
                    hands,
                    None if came is None else local_date(came),
                )
            )

    handled: set[str] = set()
    pending: list[Parcel] = []
    made = ambiguous = contradicted = 0
    for shipment in shipments:
        mark, extra = _amazon_marks(shipment)
        if mark is None:
            pending.append(shipment)
            continue
        day = local_date(mark.time)
        found: list[Parcel] = []
        for box, delivered, further, hands, came in boxes:
            if box.id in result.removed:
                continue
            if (
                any(_agrees(mark, own) for own in delivered)
                and any(_agrees(theirs, own) for theirs in extra for own in further)
                and _may_carry(shipment, box, apart)
            ):
                found.append(box)
            elif (
                came == day
                and _contradicted(mark.time, delivered, hands)
                and _may_carry(shipment, box, apart)
            ):
                contradicted += 1
        if not found:
            continue
        handled.add(shipment.id)
        if len(found) == 1:
            [box] = found
            if _may_share_parcels(box, shipment) and _carry(
                data, box, shipment, now, result
            ):
                made += 1
                continue
            result.tied.add(box.id)
            if box.archived is None and shipment.archived is None:
                result.suggestions.append(
                    _suggestion(box, [shipment], day, REASON_AMAZON_TRACKING)
                )
            continue
        ambiguous += 1
        result.tied.update(box.id for box in found)
        if shipment.archived is None:
            result.suggestions.extend(
                _suggestion(box, [shipment], day, REASON_AMAZON_TRACKING)
                for box in found
                if box.archived is None
            )
    if pending:
        early, linked, unsure = _link_before_delivery(
            data, pending, evidence, apart, now, result
        )
        handled |= early
        made += linked
        ambiguous += unsure

    earlier = previous.get("made") if isinstance(previous, Mapping) else None
    before = previous.get("undone") if isinstance(previous, Mapping) else None
    counts = {
        "made": (earlier if isinstance(earlier, int) else 0) + made,
        "ambiguous": ambiguous,
        "contradicted": contradicted,
        "undone": (before if isinstance(before, int) else 0) + undone,
    }
    if counts != previous:
        data.engine[AMAZON_LINKS_KEY] = counts
    return handled


def _minute(time: datetime) -> int:
    """Return the minute a time falls in, counted from 1970."""
    return int(time.timestamp() // 60)


def _midnight(time: datetime) -> bool:
    """Return whether a time is local midnight: a source gave only the day."""
    local = dt_util.as_local(time)
    return not (local.hour or local.minute or local.second or local.microsecond)


def _two_scans(pairs: Collection[tuple[datetime, datetime]]) -> bool:
    """Return whether some pairs of agreeing times hold four times, not three.

    Each pair is a time of a shipment's and one of a package's: a time that
    agrees with two of the other's is one coincidence, not two.
    """
    return any(
        one[0] != two[0] and one[1] != two[1] for one, two in combinations(pairs, 2)
    )


def _link_before_delivery(
    data: ParcelsData,
    pending: list[Parcel],
    evidence: list[tuple[Parcel, list[_Mark], list[_Mark], list[datetime]]],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> tuple[set[str], int, int]:
    """Link Amazon shipments on their way to the packages carrying them.

    Before Amazon's tracking tells a delivery, a package carries a shipment
    when its scans repeat the shipment's to the minute. The van leaving, the
    carrier's e-mails, times at midnight, which give only the day, and the
    carrier's "information received", which two packages of one sender can
    share, don't count. A package delivered over two hours before the
    shipment's latest news is ruled out.

    The shipment merges into the package, undoably, when no other package
    of the carrier repeats even one of its scans and neither is put away
    (#38): with two of its scans, also when the package carries other
    shipments, other shipments repeat its scans, or it came; with one, when
    both name the same place, or a shipment the package carries has that
    scan of Amazon's too, at the same place, and no other scan of the
    shipment's, made while the package was being scanned, is missing from
    the package's. Otherwise each package is suggested: several repeating
    two scans, one that another package shares a scan with, or one only one
    scan agrees with to the minute. One scan a minute off is no evidence;
    one where Amazon's tracking names no place waits for the package's day
    (see :func:`_unplaced_scan`). A private shipment never joins a package
    that isn't, nor the reverse: it's suggested (#38 round 1). The packages
    it doesn't join are tied to it (see :attr:`Reconciled.tied`).
    ``evidence`` holds each package with its deliveries, its other news and
    the user's marks, see :func:`_box_evidence`. Returns the shipments
    linked or suggested, how many merged and how many were ambiguous.
    """
    index: defaultdict[int, list[tuple[Parcel, _Mark]]] = defaultdict(list)
    scans: dict[str, list[_Mark]] = {}
    came: dict[str, datetime] = {}
    for box, delivered, further, hands in evidence:
        if box.id in result.removed:
            continue
        own_scans = [
            own
            for own in further
            if own.scan and not own.info and not _midnight(own.time)
        ]
        scans[box.id] = own_scans
        for own in own_scans:
            index[_minute(own.time)].append((box, own))
        if times := [mark.time for mark in delivered] + hands:
            came[box.id] = min(times)
    handled: set[str] = set()
    made = ambiguous = 0
    for shipment in pending:
        tracking = _tracking_of(shipment)
        latest = max(
            (
                event.time
                for event in shipment.events
                if event.origin in tracking and _exact(event)
            ),
            default=None,
        )
        _delivered, extra = _tracking_marks(shipment, tracking)
        marks = [theirs for theirs in extra if not _midnight(theirs.time)]
        pairs: defaultdict[str, set[tuple[_Mark, _Mark]]] = defaultdict(set)
        seen: dict[str, Parcel] = {}
        for theirs in marks:
            first = _minute(theirs.time - AGREE_BEFORE)
            for minute in range(first, _minute(theirs.time + AGREE_AFTER) + 1):
                for box, own in index.get(minute, ()):
                    if _agrees(theirs, own):
                        pairs[box.id].add((theirs, own))
                        seen[box.id] = box
        matched = sorted(
            (
                seen[pid]
                for pid in pairs
                if not (
                    pid in came
                    and latest is not None
                    and came[pid] < latest - CONTRADICTION_GAP
                )
                and _may_carry(shipment, seen[pid], apart)
            ),
            key=lambda box: box.id,
        )
        if not matched:
            continue
        times = {
            box.id: {(theirs.time, own.time) for theirs, own in pairs[box.id]}
            for box in matched
        }
        strong = [box for box in matched if _two_scans(times[box.id])]
        candidates = strong or (matched if len(matched) == 1 else [])
        if not candidates:
            continue
        if not strong and not _exact_pairs(pairs[candidates[0].id]):
            # One scan a minute off is no evidence to ask on: as without
            # Amazon's tracking (#38 round 1).
            continue
        last = max(theirs.time for box in candidates for theirs, _own in pairs[box.id])
        day = local_date(last)
        handled.add(shipment.id)
        if len(candidates) > 1:
            ambiguous += 1
            result.tied.update(box.id for box in candidates)
            if shipment.archived is None:
                result.suggestions.extend(
                    _suggestion(box, [shipment], day, REASON_AMAZON_TRACKING)
                    for box in candidates
                    if box.archived is None
                )
            continue
        [box] = candidates
        # A package kept apart from it, or taken back from it, can't be its.
        alone = not any(
            _same_carrier(shipment.state.carrier, other.state.carrier)
            for pid, other in seen.items()
            if pid != box.id and not apart(shipment, other)
        )
        exact = _exact_pairs(pairs[box.id])
        if not strong and all(theirs.place is None for theirs, _own in exact):
            # Amazon's scan names no place: wait for the package's day (#38).
            step = _unplaced_scan(
                box,
                exact,
                marks,
                scans.get(box.id, ()),
                came.get(box.id),
                latest,
                index,
                now,
            )
            if step == _WAIT:
                result.tied.add(box.id)
                continue
            sure = step == _JOIN
            alone = True
        else:
            sure = bool(strong) or _one_scan_sure(
                box, pairs[box.id], marks, scans.get(box.id, ())
            )
        if (
            alone
            and sure
            and box.archived is None
            and shipment.archived is None
            and _may_share_parcels(box, shipment)
            and _carry(data, box, shipment, now, result)
        ):
            made += 1
            continue
        result.tied.add(box.id)
        if box.archived is None and shipment.archived is None:
            result.suggestions.append(
                _suggestion(box, [shipment], day, REASON_AMAZON_TRACKING)
            )
    return handled, made, ambiguous


def _exact_pairs(
    agreed: Collection[tuple[_Mark, _Mark]],
) -> list[tuple[_Mark, _Mark]]:
    """Return the agreeing scans of the same minute."""
    return [
        (theirs, mine)
        for theirs, mine in agreed
        if _minute(theirs.time) == _minute(mine.time)
    ]


def _missing_scan(marks: Iterable[_Mark], own: Collection[_Mark]) -> bool:
    """Return whether a scan of a shipment, made while a package was being
    scanned, is missing from the package's own."""
    if not own:
        return False
    start = min(mark.time for mark in own) - AGREE_BEFORE
    end = max(mark.time for mark in own) + AGREE_AFTER
    return any(
        start <= theirs.time <= end and not any(_agrees(theirs, mark) for mark in own)
        for theirs in marks
    )


# What one scan without a place does (see _unplaced_scan()).
_WAIT = "wait"
_ASK = "ask"
_JOIN = "join"
# Another package's scan this close to the one a package repeats leaves it
# to the user (#38 round 1).
LONE_SCAN_GAP = timedelta(minutes=2)
# How long after a package came a shipment joins it on one scan without a
# place: Amazon's tracking can lag a day behind the carrier's (#38 round 2).
UNPLACED_JOIN_AFTER = timedelta(hours=24)


def _unplaced_scan(
    box: Parcel,
    exact: Collection[tuple[_Mark, _Mark]],
    marks: Collection[_Mark],
    own: Collection[_Mark],
    came: datetime | None,
    latest: datetime | None,
    index: Mapping[int, list[tuple[Parcel, _Mark]]],
    now: datetime,
) -> str:
    """Return what a package repeating one scan of a shipment to the minute,
    where Amazon's tracking names no place, does (#38 round 1).

    While the package is on its way, nothing (``_WAIT``): a second scan
    settles it within hours. From its delivery day on, the user is asked
    (``_ASK``). A day after it came (``UNPLACED_JOIN_AFTER``), the shipment
    joins it, undoably (``_JOIN``), when no other package of any carrier
    repeats that scan within two minutes, no scan of the shipment made while
    the package was being scanned is missing from it, and the shipment has
    no news after it came. Until then it keeps its own status, as Amazon's
    tracking can lag that long (#38 round 2); later news takes it out again
    (see :func:`_unlink_ruled_out`).
    """
    if came is None:
        due = _delivery_day(box) is not None or (
            (eta := box.state.eta) is not None and eta.start <= local_date(now)
        )
        return _ASK if due else _WAIT
    if now < came + UNPLACED_JOIN_AFTER:
        return _ASK
    lone = not any(
        other.id != box.id and abs(mark.time - theirs.time) <= LONE_SCAN_GAP
        for theirs, _mine in exact
        for minute in range(
            _minute(theirs.time - LONE_SCAN_GAP),
            _minute(theirs.time + LONE_SCAN_GAP) + 1,
        )
        for other, mark in index.get(minute, ())
    )
    after = latest is not None and latest > came + AGREE_AFTER
    return _JOIN if lone and not after and not _missing_scan(marks, own) else _ASK


def _one_scan_sure(
    box: Parcel,
    agreed: Collection[tuple[_Mark, _Mark]],
    marks: Collection[_Mark],
    own: Collection[_Mark],
) -> bool:
    """Return whether one scan a package repeats makes it the shipment's.

    The same minute: a shipment the package already carries has that scan
    of Amazon's too, at the same place, or Amazon's scan and the package's
    name the same place (see :func:`_same_place`); and none of the
    shipment's other scans, made while the package was being scanned, is
    missing from the package's (#38).
    """
    if _missing_scan(marks, own):
        return False
    for theirs, mine in agreed:
        if _minute(theirs.time) == _minute(mine.time) and _same_place(
            theirs.place, mine.place
        ):
            return True
    carried = _tracking_of(box)
    if not carried:
        return False
    _came, held = _tracking_marks(box, carried)
    return any(
        _minute(mark.time) == _minute(theirs.time)
        and _same_place(mark.place, theirs.place)
        for theirs, _mine in agreed
        for mark in held
    )


def _same_place(first: str | None, second: str | None) -> bool:
    """Return True when two places name the same place: all the telling
    words of one are in the other's, one being enough ("(CO) C.O. VILALFA"
    and "1234567 - (CO) C.O. VILALFA", "Betavila" and "(OFC ) C.O. BETAVILA
    J25", "Koeln-Muehle" and "K\u00f6ln-M\u00fchle"). A country, a code or a
    facility's kind alone is no place, and "Vilalfa Norte" and "Vilalfa Sul"
    are two (see :func:`_telling_words`, #38 round 1)."""
    one, two = _telling_words(first), _telling_words(second)
    return bool(one) and bool(two) and (one <= two or two <= one)


def _pair_by_day(
    data: ParcelsData,
    pool: list[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
    *,
    skip: Collection[str] = frozenset(),
    tied: Collection[str] = frozenset(),
) -> None:
    """Pair parcels without a tracking number with a carrier's delivery.

    A shop's e-mail rarely names the carrier's number, and the carrier's
    e-mail doesn't name the order, so the same package shows twice: once
    from the shop and once from the carrier, with the shop's name. When the
    carrier delivers (or is delivering) on the shop's date and they're the
    only two that could be the same package, they merge. An open parcel of
    the shop that is late, or due in the next days, could be it too, and so
    could an open order of the shop without a day (see :func:`_undated_rival`,
    #54); two carriers known to differ never pair, nor does a delivery made
    before the day the shop's package left. Otherwise the user gets a
    question about the carrier's box, which lists only the orders that have
    shipped and were expected on its day or before (#45). The Amazon
    shipments in ``skip`` were already linked by Amazon's tracking, and a
    package it rules out is never paired. A package it ties to a shipment
    without joining them (``tied``, see :attr:`Reconciled.tied`), asked
    about or put away, takes no other parcel by the day, nor is it asked
    about for one: it still counts as one that could be the parcel, so no
    guess picks another (#38 round 3).

    When a shipment's tracking repeats times of some packages, see
    :func:`_pointed`, it pairs only with those. Leaving the others out
    never makes a merge of what was a suggestion.

    News without a number that an order's package was delivered or
    returned never pairs by the day with a package of its order: the
    order's rules, see :func:`_merge_by_order`, decide which it's about,
    and leave it apart when several could be. Such a package still counts
    as one that could be the parcel, so no guess picks another; so does
    one Parcels heard of before the news that was on its way when it was
    sent, though no day is known for it (see :func:`_one_of_order`).

    An order whose shop said it shipped over a day after a package's first
    scan isn't in it, nor asked about (see :func:`_shipped_too_late`). A
    parcel news says came pairs only with a package that came: until the
    carrier says so, it waits as a parcel of its own, only asked about
    (#51). An order known only by its "Delivered", as when its "Shipped"
    came late, pairs with a package that came with it, though its news came
    after the package.
    """
    untracked: list[tuple[Parcel, set[str], date, date, datetime, date | None]] = []
    tracked: list[tuple[Parcel, set[str], date]] = []
    for parcel in pool:
        if parcel.id in skip:
            continue
        state = parcel.state
        if not (keys := _shop_keys(parcel)):
            continue
        if state.tracking_number:
            if (day := _delivery_day(parcel)) is not None:
                tracked.append((parcel, keys, day))
        elif (expected := _expected_days(parcel)) is not None and (
            first := first_news(parcel)
        ) is not None:
            shipped = shipped_at(parcel)
            untracked.append(
                (
                    parcel,
                    keys,
                    *expected,
                    first,
                    None if shipped is None else local_date(shipped),
                )
            )

    starts = {entry[0].id: entry[2] for entry in untracked}
    edges: dict[str, set[str]] = defaultdict(set)
    days: dict[str, date] = {}
    fits: set[frozenset[str]] = set()
    of_one_order: set[frozenset[str]] = set()
    narrowed: set[str] = set()
    boxes = _boxes(data)
    noise: frozenset[str] | None = None
    finder = _Lookup(data)
    for parcel, keys, start, end, first, sent in untracked:
        # A parcel may arrive late or early, unless news closed it (a
        # "probably delivered" guess doesn't); only a fit is sure.
        waiting = not _finished(parcel)
        closing = (
            parcel_order_keys(parcel)
            if not waiting
            and parcel.state.status in (ParcelStatus.DELIVERED, ParcelStatus.RETURNED)
            else set()
        )
        when = parcel.state.delivered_at or parcel.state.status_time
        came = not waiting and parcel.state.status is ParcelStatus.DELIVERED
        # Known only by its "Delivered": only a package that came with it.
        alone = came and _news_before_delivery(parcel) is None
        points = _pointed(parcel, boxes, apart)
        for other, other_keys, day in tracked:
            delivered = _real_delivery(other)
            fit = start <= day <= end
            # News that it came pairs only once the carrier's says the
            # package came; until then it's only asked about (#51).
            waits = came and delivered is None
            if (
                keys & other_keys
                and (
                    fit
                    or (waiting and _could_arrive(Eta(start=start, end=end), day, day))
                )
                and _same_carrier(parcel.state.carrier, other.state.carrier)
                and (
                    delivered is None
                    or (
                        when is not None
                        and _came_together(
                            when, _by_hand(parcel), delivered, _by_hand(other)
                        )
                        if alone
                        else first < delivered
                    )
                )
                and (sent is None or sent <= day)
                and not _shipped_too_late(parcel, other)
                and not _parcels_conflict(parcel, other)
                and not apart(parcel, other)
                and not amazon_contradicts(parcel, other)
            ):
                if points and other.id not in points:
                    narrowed.update((parcel.id, other.id))
                    continue
                edges[parcel.id].add(other.id)
                edges[other.id].add(parcel.id)
                days[other.id] = day
                pair = frozenset((parcel.id, other.id))
                if closing & parcel_order_keys(other):
                    of_one_order.add(pair)
                elif fit and not waits:
                    if closing and when is not None:
                        if noise is None:
                            noise = _noise_items(data.parcels.values())
                        if not _one_of_order(
                            data, parcel, parcel, other, closing, when, noise, finder
                        ):
                            # Another package of the order could be the one.
                            continue
                    fits.add(pair)

    for component in _components(edges):
        targets = sorted(pid for pid in component if pid in days)
        sources = sorted(pid for pid in component if pid not in days)
        if (
            len(targets) == 1
            and len(sources) == 1
            and frozenset((targets[0], sources[0])) in fits
            and not component & narrowed
            and targets[0] not in tied
        ):
            target = data.parcels[targets[0]]
            other = data.parcels[sources[0]]
            if (
                _may_auto_merge(target, other)
                and _may_share_parcels(target, other)
                and not _undated_rival(data, target, {other.id})
            ):
                _auto_merge(data, target, other, REASON_SAME_MERCHANT_DAY, now, result)
                continue
        for target_id in targets:
            target = data.parcels[target_id]
            if target.archived is not None or target_id in tied:
                continue
            candidates = [
                data.parcels[pid]
                for pid in sorted(edges[target_id])
                if data.parcels[pid].archived is None
                and frozenset((target_id, pid)) not in of_one_order
                and _asked_for_box(data.parcels[pid], starts[pid], days[target_id])
            ]
            if candidates:
                result.suggestions.append(
                    _suggestion(
                        target, candidates, days[target_id], REASON_SAME_MERCHANT_DAY
                    )
                )


def _undated_rival(data: ParcelsData, package: Parcel, mine: Collection[str]) -> bool:
    """Return whether another open order of the shop, without a day of its
    own, could be in a package: then no guess picks one of its orders (#54).

    The guesses by the expected day and by the delivery day see only the
    shop's orders with a day. Orders in ``mine`` are the guess's own. An
    order placed after the package was first seen moving, or whose first
    news came over SHIPPED_AFTER_SCAN after that when its placing isn't
    known (see :func:`_known_by`), or whose shop said it shipped that much
    later (see :func:`_shipped_too_late`), isn't in it. Not Amazon's.
    """
    if not (keys := _shop_keys(package) - {"amazon"}):
        return False
    moved = _first_move(package) or first_news(package)
    return any(
        other.id != package.id
        and other.id not in mine
        and other.archived is None
        and not other.not_mine
        and not _finished(other)
        and not other.state.tracking_number
        and not other.state.amazon_shipment_ids
        and other.state.eta is None
        and keys & _shop_keys(other)
        and (first := first_news(other)) is not None
        and (moved is None or _known_by(other, first) <= moved)
        and _same_carrier(other.state.carrier, package.state.carrier)
        and not _shipped_too_late(other, package)
        and not _parcels_conflict(other, package)
        for other in data.parcels.values()
    )


def _known_by(order: Parcel, first: datetime) -> datetime:
    """Return the earliest a package may have been first seen moving to hold
    an order: when the order was placed, or SHIPPED_AFTER_SCAN before its
    first news when that isn't known (#54). The margin is only for an order
    whose placing isn't known: one placed after the package moved isn't in
    it."""
    placed = ordered_at(order)
    if placed is not None and placed <= first:
        return placed
    return first - SHIPPED_AFTER_SCAN


def _open_shop_order(parcel: Parcel) -> bool:
    """Return whether a parcel is a shop's open order that may be in a
    package whose carrier names the shop (#54): without a tracking number or
    an Amazon shipment, not put away and not closed."""
    return (
        parcel.archived is None
        and not parcel.not_mine
        and not parcel.state.tracking_number
        and not parcel.state.amazon_shipment_ids
        and not _finished(parcel)
        and first_news(parcel) is not None
    )


def _shop_order_fits(
    order: Parcel,
    package: Parcel,
    moved: datetime,
    apart: Callable[[Parcel, Parcel], bool],
    *,
    day: date | None = None,
) -> bool:
    """Return whether a shop's open order may be in a package whose carrier
    names the shop, first seen moving at ``moved`` (#54).

    The package moved after the order was placed (see :func:`_known_by`),
    no more than SHOP_PAIR_DAYS after the shop said it shipped (else after
    its first news), and no more than twice SHIPPED_AFTER_SCAN before the
    shop said so; their days and carriers may be the same, and nothing tells
    them apart (see :func:`_parcels_conflict`, :func:`_shipped_too_late`).

    With ``day``, the day the package came or is out for delivery, the order
    is also one the day's rule pairs with it (see :func:`_pair_by_day`): its
    days may reach that day, its first news came before the package did, and
    its shop didn't say it shipped after that day.
    """
    if (first := first_news(order)) is None:
        return False
    sent = shipped_at(order)
    days, eta = order.state.eta, package.state.eta
    if day is not None:
        came = _real_delivery(package)
        if (
            (days is not None and not _could_arrive(days, day, day))
            or (came is not None and first >= came)
            or (sent is not None and local_date(sent) > day)
        ):
            return False
    return (
        _known_by(order, first) <= moved <= (sent or first) + SHOP_PAIR_DAYS
        and (sent is None or sent <= moved + 2 * SHIPPED_AFTER_SCAN)
        and (days is None or eta is None or _could_arrive(days, eta.start, eta.end))
        and _same_carrier(order.state.carrier, package.state.carrier)
        and not _shipped_too_late(order, package)
        and not _parcels_conflict(order, package)
        and not apart(order, package)
    )


def _shop_rival(
    pool: Iterable[Parcel],
    package: Parcel,
    mine: Collection[str],
    apart: Callable[[Parcel, Parcel], bool],
    *,
    day: date | None = None,
) -> bool:
    """Return whether another open order of the shop in the pool, with a day
    or without, could be in a package whose carrier names the shop (see
    :func:`_shop_order_fits`, #54). Orders in ``mine`` are the guess's own."""
    keys = _shop_keys(package) - {"amazon"}
    moved = _first_move(package) or first_news(package)
    return (
        bool(keys)
        and moved is not None
        and any(
            other.id not in mine
            and _open_shop_order(other)
            and keys & _shop_keys(other)
            and _shop_order_fits(other, package, moved, apart, day=day)
            for other in pool
        )
    )


def _shop_says_together(order: Parcel, package: Parcel) -> bool:
    """Return whether the shop's own news says an order came together with a
    package: within BOX_DELIVERY_SLACK of its delivery (#54)."""
    told = reported_delivery_event(order)
    came = _real_delivery(package)
    origin = order.origins.get(told.origin or "") if told is not None else None
    return (
        told is not None
        and came is not None
        and origin is not None
        and not is_carrier_mail(origin)
        and _came_together(told.time, False, came, _by_hand(package))
    )


# The guesses that put a shop's order in a package by the shop's name.
_SHOP_GUESSES = frozenset(
    {REASON_SAME_MERCHANT, REASON_SAME_MERCHANT_ETA, REASON_SAME_MERCHANT_DAY}
)


def _contest_shop_guesses(
    data: ParcelsData,
    pool: list[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> None:
    """Take back a guess that put a shop's order in a package, once another
    open order of the shop could be in it (see :func:`_shop_rival`, #54).

    The order leaves, with the e-mails that name only it (see
    :func:`_later_order_mail`), and the package keeps the parcel, as when
    Parcels takes its own guess apart (see :func:`_leaving`, #51). They
    aren't kept apart, so the rules after this one ask which order the
    package holds. Not Amazon's. The guess stays when something confirms
    it: the package's own e-mails name the order, the shop's own news says
    the order came together with the package, or closed it when it came
    (see :func:`order_came_now`, #56), the user said the parcel came since
    the guess (see :func:`_said_came_since`), or kept the other orders apart
    from it, as **Done** does. Each order taken back goes in
    :attr:`Reconciled.taken_apart`, with the parcel it left.

    The other order is one both rules that could join the order again would
    see: the shop's (see :func:`_pair_by_shop`), and, when the package came
    or is out for delivery and the order has days, the day's (see
    :func:`_pair_by_day`). So they ask, and never join it again.
    """
    for parcel in pool:
        flag = parcel.auto_merged
        if (
            flag is None
            or flag.reason not in _SHOP_GUESSES
            or parcel.archived is not None
            or "amazon" in _shop_keys(parcel)
            or _said_came_since(parcel, flag.at)
            or any(origin.order_came for origin in parcel.origins.values())
        ):
            continue
        parts = _undo_parts(flag, parcel)
        if len(parts) != 1:
            continue
        [part] = parts
        guessed = _side(parcel, part)
        if guessed.state.tracking_number:
            # The guess put the package into the order: the order leaves.
            leaving = set(_leaving(parcel, part))
        else:
            # The guess moved the order: its later e-mails stayed behind.
            rest = _side(parcel, parcel.origins.keys() - part)
            leaving = part | _later_order_mail(guessed, rest)
        leaving.discard(manual_origin_id(parcel.id))
        sides = _side(parcel, leaving), _side(parcel, parcel.origins.keys() - leaving)
        numbered = [side for side in sides if side.state.tracking_number]
        if len(numbered) != 1:
            continue
        [package] = numbered
        [order] = [side for side in sides if side is not package]
        day = _delivery_day(package) if _expected_days(order) is not None else None
        if (
            not _told_by_carrier(package)
            or parcel_order_keys(order) & parcel_order_keys(package)
            or _shop_says_together(order, package)
            or not _shop_rival(pool, package, {parcel.id}, apart, day=day)
            or split_problem(parcel, leaving) is not None
        ):
            continue
        new = _split(data, parcel, leaving, now)
        parcel.auto_merged = None
        result.changed.update((parcel.id, new.id))
        result.taken_apart[new.id] = parcel.id


def _pair_by_shop(
    data: ParcelsData,
    pool: list[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
    *,
    skip: Collection[str] = frozenset(),
) -> None:
    """Pair a shop's order without a tracking number with the package whose
    carrier names the shop (#54).

    The day's rule (see :func:`_pair_by_day`) pairs them only when the
    shop's e-mails gave days. Here a package is one only its carrier, the
    trackers or the user told about, and an order is one of the shop's, open,
    without a tracking number or an Amazon shipment; neither goes by Amazon's
    name. They may be one when the package was first seen moving after the
    order was placed, or SHIPPED_AFTER_SCAN before its first news when that
    isn't known, and no more than SHOP_PAIR_DAYS after the shop said it
    shipped (see :func:`_shop_order_fits`).

    The package takes the order by a guess, with Undo, when each is the only
    one the other may be, and the times fit closely: the shop said the order
    shipped no later than SHIPPED_AFTER_SCAN after the package was first
    seen moving, and that was no later than SHOP_JOIN_DAYS after the shop
    said so. The guess records the order in :attr:`Reconciled.joined`.
    Otherwise the package is asked about, once Parcels has known it for
    SHOP_ASK_AFTER or it's out for delivery or came: with the orders that
    shipped, else with those only placed. An order only placed is never
    joined. A parcel an earlier rule asked about in this pass, or offered in
    a question, still counts as one that may be either, but joins nothing,
    and a package asked about already isn't asked about again. The Amazon
    shipments in ``skip`` were linked by Amazon's tracking.
    """
    asked = {suggestion.parcel_id for suggestion in result.suggestions}
    named = asked | {
        candidate
        for suggestion in result.suggestions
        for candidate in suggestion.candidates
    }
    orders: list[tuple[Parcel, set[str], datetime | None]] = []
    packages: list[tuple[Parcel, set[str], datetime]] = []
    for parcel in pool:
        if (
            parcel.id in skip
            or parcel.archived is not None
            or parcel.not_mine
            or not (keys := _shop_keys(parcel) - {"amazon"})
            or (first := first_news(parcel)) is None
        ):
            continue
        if parcel.state.tracking_number:
            if _told_by_carrier(parcel):
                packages.append((parcel, keys, _first_move(parcel) or first))
        elif _open_shop_order(parcel):
            orders.append((parcel, keys, shipped_at(parcel)))
    edges: dict[str, set[str]] = defaultdict(set)
    shipped: set[str] = set()
    close: set[tuple[str, str]] = set()
    for order, keys, sent in orders:
        if sent is not None:
            shipped.add(order.id)
        for package, names, moved in packages:
            if keys & names and _shop_order_fits(order, package, moved, apart):
                edges[order.id].add(package.id)
                edges[package.id].add(order.id)
                if (
                    sent is not None
                    and sent <= moved + SHIPPED_AFTER_SCAN
                    and moved <= sent + SHOP_JOIN_DAYS
                ):
                    close.add((order.id, package.id))
    package_ids = {package.id for package, _keys, _moved in packages}
    for component in _components(edges):
        targets = sorted(component & package_ids)
        sources = sorted(component - package_ids)
        if len(targets) == 1 and len(sources) == 1 and not component & named:
            target, other = data.parcels[targets[0]], data.parcels[sources[0]]
            if (
                (other.id, target.id) in close
                and _may_auto_merge(target, other)
                and _may_share_parcels(target, other)
            ):
                _auto_merge(data, target, other, REASON_SAME_MERCHANT, now, result)
                result.joined[other.id] = target.id
                continue
        for target_id in targets:
            target = data.parcels[target_id]
            known = first_news(target)
            if (
                target_id in asked
                or known is None
                or (
                    now < known + SHOP_ASK_AFTER
                    and target.state.status is not ParcelStatus.OUT_FOR_DELIVERY
                    and not _finished(target)
                )
            ):
                continue
            candidates = [
                data.parcels[pid]
                for pid in sorted(edges[target_id])
                if pid in shipped or not edges[target_id] & shipped
            ]
            if candidates:
                result.suggestions.append(
                    _suggestion(target, candidates, None, REASON_SAME_MERCHANT)
                )


def _asked_for_box(parcel: Parcel, start: date, day: date) -> bool:
    """Return whether the question about a carrier's box lists a parcel (#45).

    Only an order that has shipped and was expected on the box's day or
    before: one only placed, or due days later, is in another box. Such
    orders still keep a box from joining an order by itself.
    """
    return (
        parcel.state.status not in (ParcelStatus.ORDERED, ParcelStatus.CANCELLED)
        and start <= day
    )


def ask_box_more(
    data: ParcelsData, box_id: str, candidates: Iterable[str], day: date | None
) -> None:
    """Keep asking which other orders a box holds, after the user merged
    one of its question's orders into it (#45)."""
    questions = data.engine.setdefault(BOX_QUESTIONS_KEY, {})
    left = [pid for pid in candidates if pid in data.parcels]
    if left and day is not None:
        questions[box_id] = {"candidates": left, "day": day.isoformat()}
    else:
        questions.pop(box_id, None)


def _box_questions(
    data: ParcelsData, apart: Callable[[Parcel, Parcel], bool], result: Reconciled
) -> None:
    """Ask again which orders a box holds, while some may still be in it.

    After the user merged one order of a box's question into it, the others
    stay asked about as "Merge another order into this box", until each is
    merged, kept apart (Done), or can't be in the box any more (#45). While
    the box is put away, its question waits: it's asked again once the box
    is back (#51).
    """
    questions = data.engine.get(BOX_QUESTIONS_KEY)
    if not isinstance(questions, dict):
        return
    for box_id, question in list(questions.items()):
        box = data.parcels.get(box_id)
        day = _question_day(question)
        if box is None or day is None or not box.state.tracking_number:
            del questions[box_id]
            continue
        if box.archived is not None:
            continue
        keys = _shop_keys(box)
        named = [*question.get("candidates", ())]
        named += [
            pid
            for suggestion in result.suggestions
            if suggestion.parcel_id == box_id
            for pid in suggestion.candidates
            if pid not in named
        ]
        left = [
            parcel
            for pid in named
            if (parcel := data.parcels.get(pid)) is not None
            and parcel.archived is None
            and not parcel.state.tracking_number
            and (expected := _expected_days(parcel)) is not None
            and _asked_for_box(parcel, expected[0], day)
            and keys & _shop_keys(parcel)
            and _same_carrier(parcel.state.carrier, box.state.carrier)
            and not apart(box, parcel)
            and not amazon_contradicts(parcel, box)
        ]
        if not left:
            del questions[box_id]
            continue
        question["candidates"] = [parcel.id for parcel in left]
        result.suggestions = [
            suggestion
            for suggestion in result.suggestions
            if suggestion.parcel_id != box_id
        ]
        result.suggestions.append(_suggestion(box, left, day, REASON_BOX_MORE))


def _question_day(question: object) -> date | None:
    """Return the day a stored box question is about, or None."""
    value = question.get("day") if isinstance(question, dict) else None
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _order_news_keys(side: Parcel) -> set[str]:
    """Return the orders a side tells delivered or returned without naming a
    package, or an empty set when it doesn't."""
    state = side.state
    if (
        _tracked(side)
        or not _finished(side)
        or state.status not in (ParcelStatus.DELIVERED, ParcelStatus.RETURNED)
    ):
        return set()
    return parcel_order_keys(side)


# The guesses that may have put an order's news on a package it isn't about
# (see _unguess_order_news()); by the order, only items tell.
_ORDER_NEWS_GUESSES = (
    REASON_SAME_MERCHANT_ETA,
    REASON_SAME_MERCHANT_DAY,
    REASON_SAME_ORDER,
)


def _unguess_order_news(
    data: ParcelsData, pool: list[Parcel], now: datetime, result: Reconciled
) -> int:
    """Take back the guesses that put an order's news on a package it isn't
    about.

    An e-mail that an order was delivered or returned, naming no package,
    may join one of the order's packages as a guess: by the shop and the
    day or the expected date, as :func:`_pair_by_day` still does while the
    package's e-mails don't name the order, and as releases before 0.1.29
    did though another package of the order was on its way when it was
    sent; or by the order, before the package's e-mails told what it holds.
    It leaves the package, as Undo would but without keeping them apart,
    when the package's e-mails list other items than it names (what the
    local AI read doesn't count), or, for a guess by the shop, when another
    package of the order was on its way when it was sent, also when the
    package's own e-mails name no order (so :func:`_pair_by_day` no longer
    makes such a guess). The order's rules (see :func:`_merge_by_order`)
    then place it: with several packages that could be the one, it stays
    apart, suggested for each. Its e-mails that only their order placed
    stay so, so those rules weigh them again once more of the order is
    known (see :func:`_place_order_mail`). The package keeps the parcel and the user's
    edits. A guess those rules make too stays: news naming the items of the
    package and of no other package open then, when it was open then or is
    the order's only one with them. Returns how many guesses were taken
    back.
    """
    undone = 0
    noise: frozenset[str] | None = None
    finder = _Lookup(data)
    for parcel in pool:
        flag = parcel.auto_merged
        if (
            flag is None
            or flag.reason not in _ORDER_NEWS_GUESSES
            or parcel.id in result.removed
            or parcel.archived is not None
        ):
            continue
        parts = _undo_parts(flag, parcel)
        if len(parts) != 1 or split_problem(parcel, parts[0]) is not None:
            continue
        guessed = parts[0]
        kept = parcel.origins.keys() - guessed
        by_shop = flag.reason != REASON_SAME_ORDER
        # The guess may have put the package's e-mails on the news, or the news
        # on the package.
        for news_ids, package_ids in ((guessed, kept), (kept, guessed)):
            news = _side(parcel, news_ids)
            keys = _order_news_keys(news)
            if (
                keys
                and _tracked(package := _side(parcel, package_ids))
                and (by_shop or parcel_order_keys(package) & keys)
            ):
                break
        else:
            continue
        when = news.state.delivered_at or news.state.status_time
        if when is None:
            continue
        if noise is None:
            noise = _noise_items(data.parcels.values())
        news_items = _order_items(news, read=False)
        package_items = _order_items(package, read=False)
        if (
            not _different_items(news_items, package_items, noise)
            or _loosely_fits(
                news_items,
                parcel.id,
                package_items,
                _ordered(
                    data,
                    keys,
                    _closing_ids(parcel, news_ids),
                    _side_news(news, when),
                    finder,
                ),
                noise,
            )
        ) and (
            flag.reason == REASON_SAME_ORDER
            or _one_of_order(data, parcel, news, package, keys, when, noise, finder)
        ):
            continue
        moving = news_ids - {manual_origin_id(parcel.id)}
        if split_problem(parcel, moving) is not None:
            continue
        placed = {oid for oid in moving if parcel.origins[oid].by_order}
        new = _split(data, parcel, moving, now)
        for oid in placed:
            new.origins[oid].by_order = True
        parcel.auto_merged = None
        finder.add(parcel)
        finder.add(new)
        result.changed.update((parcel.id, new.id))
        undone += 1
        noise = None
    return undone


def _one_of_order(
    data: ParcelsData,
    parcel: Parcel,
    news: Parcel,
    package: Parcel,
    keys: set[str],
    when: datetime,
    noise: frozenset[str],
    finder: _Lookup | None = None,
) -> bool:
    """Return True when the order's rules would put news without a package
    in the package it's in (see :func:`_unguess_order_news`).

    That's when no other package of the order was on its way when it was
    sent, of those Parcels heard of by then, or when it names the items of
    the package and no other then: the package was on its way too, or is
    the order's only one with them (see :func:`_merge_by_order`).
    """
    if finder is None:
        finder = _Lookup(data)
    found = {other.id: other for key in sorted(keys) for other in finder.order(key)}
    packages = [
        other
        for _pid, other in sorted(found.items())
        if other.id != parcel.id
        and other.state.status is not ParcelStatus.CANCELLED
        and _tracked(other)
        and parcel_order_keys(other) & keys
    ]
    others = [
        other
        for other in packages
        if not _heard_after(other, when)
        and _open_then(other, other.origins.keys(), when)
    ]
    if not others:
        return True
    items = _order_items(news)
    ordered: _Ordered | None = None

    def alike(side: Parcel) -> bool:
        held = _item_keys(side.state.items)
        if ordered is None:
            return _same_items(items, held, noise)
        return _loosely_fits(items, side.id, held, ordered, noise)

    if items and not any(alike(side) for side in (package, *packages)):
        # None by its items' names: those that may hold them, named
        # otherwise (see _loosely_fits()).
        ordered = _ordered(
            data,
            keys,
            _closing_ids(parcel, news.origins.keys()),
            _side_news(news, when),
            finder,
        )

    same = [side for side in (package, *others) if alike(side)]
    return (
        len(same) == 1
        and same[0] is package
        and not _heard_after(package, when)
        and (
            _open_then(package, package.origins.keys(), when)
            or not any(alike(other) for other in packages)
        )
    )


# --- A shop's relay of its carrier's news ---------------------------------------

# The carrier's news some shops tell again in their own e-mails.
_RELAYED = (ParcelStatus.OUT_FOR_DELIVERY, ParcelStatus.DELIVERED)

# When a parcel's news said it was out for delivery, and delivered.
type _RelayMarks = dict[ParcelStatus, list[datetime]]
# Per status, the day a shop told it, and how long after each time the
# carrier told it that day.
type _RelayLags = dict[ParcelStatus, tuple[date, tuple[timedelta, ...]]]


def _relay_marks(parcel: Parcel) -> _RelayMarks:
    """Return when a parcel's news said it was out for delivery, and delivered.

    Only news seen at a time counts, earliest first.
    """
    marks: _RelayMarks = defaultdict(list)
    for event in parcel.events:
        if event.status in _RELAYED and _exact(event):
            marks[event.status].append(event.time)
    return {status: sorted(times) for status, times in marks.items()}


def _relay_days(marks: _RelayMarks) -> set[date]:
    return {local_date(time) for times in marks.values() for time in times}


def _relay_people(parcel: Parcel) -> frozenset[str]:
    """Return the people whose e-mails tell of a parcel, or else its owners.

    The Parcel app's person follows every parcel there, whoever's it is:
    the e-mails tell whose it is.
    """
    people = frozenset(
        owner
        for origin in parcel.origins.values()
        if origin.message is not None
        for owner in origin.owners
    )
    return people or frozenset(parcel.state.owners)


def _told_by_shop(parcel: Parcel) -> bool:
    """Return whether only a shop's own e-mails tell of a parcel, with no number."""
    state = parcel.state
    if state.tracking_number or state.amazon_shipment_ids:
        return False
    told = [o for o in parcel.origins.values() if o.source is not Source.MANUAL]
    return bool(told) and all(
        origin.message is not None
        and not is_carrier_mail(origin)
        and is_shop_sender(origin.label)
        for origin in told
    )


def _told_by_carrier(parcel: Parcel) -> bool:
    """Return whether only the carrier, 17TRACK and the Parcel app tell of a package."""
    state = parcel.state
    if not state.tracking_number or state.amazon_shipment_ids or _carries(parcel):
        return False
    told = [o for o in parcel.origins.values() if o.source is not Source.MANUAL]
    return bool(told) and all(
        origin.source in (Source.SEVENTEENTRACK, Source.PARCELAPP)
        or is_carrier_mail(origin)
        for origin in told
    )


def _shopless(parcel: Parcel, shops: Collection[str]) -> bool:
    """Return whether a package names no shop.

    The carrier's e-mail may name who sent it: a shop's agent, which is no
    known merchant, nor a name a shop's own e-mails give (``shops``).
    """
    merchant = parcel.state.merchant
    return not merchant or (
        known_merchant_name(merchant) is None and merchant_key(merchant) not in shops
    )


def _relay_lags(shop: _RelayMarks, carrier: _RelayMarks) -> _RelayLags | None:
    """Return how long after the carrier a shop told the same news, per status.

    The shop's first news of a status follows the carrier's of that day by
    up to RELAY_LAG_MAX. The carrier may have told it more than once, e.g.
    by e-mail and in its tracking: each of those times is kept. A status
    only one of them told is left out. None when the shop told a status the
    carrier told only at other times: then it's about another package.
    """
    lags: _RelayLags = {}
    for status, times in shop.items():
        if not (theirs := carrier.get(status)):
            continue
        told = times[0]
        day = local_date(told)
        fitting = tuple(
            told - time
            for time in theirs
            if local_date(time) == day and timedelta(0) <= told - time <= RELAY_LAG_MAX
        )
        if not fitting:
            return None
        lags[status] = (day, fitting)
    return lags


def _relay_day(lags: _RelayLags) -> date:
    """Return the day a shop relayed the delivery, or else the van leaving."""
    day, _lag = lags.get(ParcelStatus.DELIVERED) or lags[ParcelStatus.OUT_FOR_DELIVERY]
    return day


def _relay_agrees(lags: _RelayLags) -> bool:
    """Return whether a shop relayed both news, as long after the carrier."""
    if len(lags) != len(_RELAYED):
        return False
    (_day, vans), (_other_day, deliveries) = (lags[status] for status in _RELAYED)
    return any(
        abs(van - delivery) <= RELAY_LAG_AGREE
        for van in vans
        for delivery in deliveries
    )


def _named_alike(first: Parcel, second: Parcel) -> bool:
    """Return whether two parcels both name a carrier, of the same family."""
    family = carrier_family(first.state.carrier)
    return family is not None and family == carrier_family(second.state.carrier)


def _order_known(data: ParcelsData, shops: Mapping[str, _RelayMarks]) -> set[str]:
    """Return the shop parcels whose news may be a package of their order's.

    That's when their order has a package with a number or a shipment,
    which Parcels heard of before the shop's news and which was still open
    up to RELAY_LAG_MAX before it: the order's rules (see
    :func:`_merge_by_order`) decide which package such news is about.
    """
    wanted: dict[str, list[tuple[str, datetime]]] = defaultdict(list)
    for pid, marks in shops.items():
        when = max(times[0] for times in marks.values())
        for key in parcel_order_keys(data.parcels[pid]):
            wanted[key].append((pid, when))
    if not wanted:
        return set()
    earliest = min(when for told in wanted.values() for _pid, when in told)
    known: set[str] = set()
    for parcel in data.parcels.values():
        if (
            parcel.archived is not None and parcel.archived <= earliest - RELAY_LAG_MAX
        ) or not _tracked(parcel):
            continue
        if parcel.state.status is ParcelStatus.CANCELLED:
            continue
        for key in parcel_order_keys(parcel) & wanted.keys():
            for pid, when in wanted[key]:
                if (
                    pid not in known
                    and not _heard_after(parcel, when)
                    and _open_then(parcel, parcel.origins.keys(), when - RELAY_LAG_MAX)
                ):
                    known.add(pid)
    return known


def _agent_of(origin: Origin, shops: Collection[str]) -> str:
    """Return the key of the agent a carrier's e-mail names as who sent it.

    A name that's no known merchant, no carrier's and no name a shop's own
    e-mails give (``shops``, see :func:`_shopless`); "" when there's none.
    """
    merchant = origin.merchant
    if origin.message is None or not merchant or not is_carrier_mail(origin):
        return ""
    if known_merchant_name(merchant) is not None or carrier_like(merchant):
        return ""
    key = merchant_key(merchant)
    return "" if key in shops else key


def _agents(parcel: Parcel, shops: Collection[str]) -> set[str]:
    """Return the agents the carrier's e-mails of a parcel name."""
    return {
        agent
        for origin in parcel.origins.values()
        if (agent := _agent_of(origin, shops))
    }


# What tells a shop: ("label", its own e-mails' domain) or ("name", its name).
type _ShopId = tuple[str, str]


def _shop_ids(parcel: Parcel) -> set[_ShopId]:
    """Return what tells the shop of a parcel: its own e-mails' domains and names."""
    found: set[_ShopId] = set()
    for origin in parcel.origins.values():
        if origin.message is None or not is_shop_sender(label := origin.label):
            continue
        found.add(("label", label))
        merchant = origin.merchant
        if merchant and not carrier_like(merchant) and (key := merchant_key(merchant)):
            found.add(("name", key))
    return found


def _relay_ties(data: ParcelsData, shops: Collection[str]) -> dict[str, set[_ShopId]]:
    """Return, per agent, the shops it sent packages for, as far as Parcels knows.

    A parcel holding a shop's own e-mails and the carrier's naming the
    agent (see :func:`_agent_of`) ties the two: an ordinary order whose
    e-mails gave the number, a relay join the user kept, a suggestion
    accepted or a merge by hand. A guess not kept yet ties nothing. A tie
    lasts as long as such a parcel does, until retention deletes it after
    its last activity (see :func:`.store.last_activity`).
    """
    # Per sender domain: whether it's a carrier's, and whether a shop's.
    kinds: dict[str, tuple[bool, bool]] = {}
    ties: dict[str, set[_ShopId]] = defaultdict(set)
    for parcel in data.parcels.values():
        if parcel.auto_merged is not None:
            continue
        carrier = shop = False
        for origin in parcel.origins.values():
            if origin.message is None or not (label := origin.label):
                continue
            if (kind := kinds.get(label)) is None:
                info = lookup(label)
                kind = kinds[label] = (
                    info is not None and info.kind == "carrier",
                    is_shop_sender(label),
                )
            carrier, shop = carrier or kind[0], shop or kind[1]
        if not (carrier and shop and parcel.state.tracking_number):
            continue
        if (agents := _agents(parcel, shops)) and (ids := _shop_ids(parcel)):
            for agent in agents:
                ties[agent] |= ids
    return dict(ties)


def relay_tie_count(data: ParcelsData) -> int:
    """Return how many agents are tied to a shop (see :func:`_relay_ties`)."""
    return len(_relay_ties(data, _shop_names(data)))


def _shop_names(data: ParcelsData) -> set[str]:
    """Return the keys of the names shops' own e-mails give."""
    return {
        merchant_key(name)
        for label, name in _merchant_names(_all_origins(data)).items()
        if is_shop_sender(label)
    }


def _told_apart(
    data: ParcelsData, parcel: Parcel, paired: Collection[frozenset[str]]
) -> bool:
    """Return whether a parcel is one of its order's that were told apart.

    The user keeps another open parcel of its order apart from it, or
    another rule suggested one for it (``paired``): its news may well be
    about the rest of its order.
    """
    if not (keys := parcel_order_keys(parcel)):
        return False
    mine = parcel.origins.keys()
    others: set[str] = set()
    for left, right in _kept_apart_pairs(data):
        if not left.isdisjoint(mine):
            others |= right
        if not right.isdisjoint(mine):
            others |= left
    suggested = {pid for pair in paired if parcel.id in pair for pid in pair}
    suggested.discard(parcel.id)
    if not others and not suggested:
        return False
    return any(
        other.id != parcel.id
        and other.archived is None
        and other.state.status is not ParcelStatus.CANCELLED
        and (other.id in suggested or not others.isdisjoint(other.origins.keys()))
        and bool(parcel_order_keys(other) & keys)
        for other in data.parcels.values()
    )


def _pair_by_relay(
    data: ParcelsData,
    pool: list[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
    *,
    skip: Collection[str] = frozenset(),
    tied: Collection[str] = frozenset(),
    held: Collection[frozenset[str]] = frozenset(),
) -> None:
    """Pair a shop's parcel with the carrier's package whose news it relays.

    Some shops tell their carrier's news in their own e-mails, without the
    carrier's number, a while after the carrier did. The carrier's e-mails,
    17TRACK and the Parcel app name neither the order nor the shop, at most
    the shop's agent, who sent it. So the package shows twice, with only
    the times to join them.

    A shop's parcel may be a package when they're of the same people, their
    carriers may be the same and the shop told the van leaving, or the
    delivery, up to RELAY_LAG_MAX after the carrier did, the same day: both,
    as long after the carrier, or else when both name a carrier of the same
    family and the shop's parcel isn't one of its order's that were told
    apart (see :func:`_told_apart`). A package whose agent sent only other
    shops' parcels (see :func:`_relay_ties`) may be this shop's only when
    the shop told both, as long after it, and neither has another that day,
    not even one the user kept apart from it.

    The package takes the shop's parcel, undoably, when the shop told both,
    as long after the carrier, the package's agent sent this shop's parcels
    before, and no other parcel could be either of them that day, not even
    one the user kept apart from either. Otherwise the package gets a
    suggestion. Archived parcels stay as they are. A shop's parcel whose
    order has a package its news may be about (see :func:`_order_known`) is
    left to the order's rules. The day's rule (see :func:`_pair_by_day`) goes
    first, and a parcel another rule suggested is only suggested, also by a
    guess held back (``held``, see :func:`_held_pairs`), which is suggested
    after this. A package Amazon's tracking ties to a shipment without
    joining them (``tied``) takes no shop's parcel and isn't suggested with
    one, though it still contests a pair (#38 round 3).
    """
    previous = data.engine.get(RELAY_LINKS_KEY)
    usable = [
        parcel
        for parcel in pool
        if parcel.id not in skip and parcel.id not in result.removed
    ]
    # The shops' parcels, archived ones too: those may contest a pair.
    shop_marks: dict[str, _RelayMarks] = {
        parcel.id: marks
        for parcel in usable
        if _told_by_shop(parcel) and (marks := _relay_marks(parcel))
    }
    if shop_marks:
        for pid in _order_known(data, shop_marks):
            del shop_marks[pid]
    # The ones a package may take: archived parcels stay as they are.
    shops = [pid for pid in shop_marks if data.parcels[pid].archived is None]
    # The packages with a number, which may be what a shop's parcel is.
    packages: dict[str, _RelayMarks] = {}
    if shops:
        packages = {
            parcel.id: marks
            for parcel in usable
            if parcel.state.tracking_number and (marks := _relay_marks(parcel))
        }
    names = _shop_names(data) if packages else set()
    # The carrier's packages that name no shop, and the ones that may take one.
    told = {
        pid
        for pid in packages
        if _told_by_carrier(data.parcels[pid]) and _shopless(data.parcels[pid], names)
    }
    carriers = {
        pid for pid in told if data.parcels[pid].archived is None and pid not in tied
    }
    if not carriers and not isinstance(previous, Mapping):
        return

    people: dict[str, frozenset[str]] = {}
    keys: dict[str, set[str]] = {}
    ids: dict[str, set[_ShopId]] = {}
    sent: dict[str, set[_ShopId]] = {}
    apart_in_order: dict[str, bool] = {}
    ties: dict[str, set[_ShopId]] | None = None
    seen = {
        frozenset((suggestion.parcel_id, candidate))
        for suggestion in result.suggestions
        for candidate in suggestion.candidates
    } | set(held)
    suggested_before = {pid for pair in seen for pid in pair}

    def whose(parcel: Parcel) -> frozenset[str]:
        if (found := people.get(parcel.id)) is None:
            found = people[parcel.id] = _relay_people(parcel)
        return found

    def shop_keys(parcel: Parcel) -> set[str]:
        if (found := keys.get(parcel.id)) is None:
            found = keys[parcel.id] = _shop_keys(parcel)
        return found

    def shop_ids(shop: Parcel) -> set[_ShopId]:
        if (found := ids.get(shop.id)) is None:
            found = ids[shop.id] = _shop_ids(shop)
        return found

    def sent_for(package: Parcel) -> set[_ShopId]:
        """Return the shops whose parcels the package's agents sent before."""
        nonlocal ties
        if (found := sent.get(package.id)) is None:
            found = set()
            if agents := _agents(package, names):
                if ties is None:
                    ties = _relay_ties(data, names)
                for agent in agents:
                    found |= ties.get(agent, set())
            sent[package.id] = found
        return found

    def tied(shop: Parcel, package: Parcel) -> bool:
        """Return True when the package's agent sent the shop's parcels before."""
        return bool(sent_for(package) & shop_ids(shop))

    def foreign(shop: Parcel, package: Parcel) -> bool:
        """Return True when the package's agent sends another shop's parcels."""
        return bool(sent_for(package)) and not tied(shop, package)

    def told_apart(shop: Parcel) -> bool:
        if (found := apart_in_order.get(shop.id)) is None:
            found = apart_in_order[shop.id] = _told_apart(data, shop, seen)
        return found

    def alike(shop: Parcel, package: Parcel) -> bool:
        """Return True when a package may be the one a shop's parcel is,
        whatever the user kept apart and whoever its agent sends for."""
        one, two = whose(shop), whose(package)
        return (
            (not one or not two or bool(one & two))
            and _same_carrier(shop.state.carrier, package.state.carrier)
            and not _parcels_conflict(shop, package)
        )

    def fits(shop: Parcel, package: Parcel) -> bool:
        """Return True when a package may be the one a shop's parcel is,
        whatever the user kept apart."""
        return alike(shop, package) and not foreign(shop, package)

    shop_days: dict[date, list[str]] = defaultdict(list)
    for pid, marks in shop_marks.items():
        for day in _relay_days(marks):
            shop_days[day].append(pid)
    package_days: dict[date, list[str]] = defaultdict(list)
    for pid, marks in packages.items():
        for day in _relay_days(marks):
            package_days[day].append(pid)

    def contested(shop: Parcel, package: Parcel, lags: _RelayLags) -> bool:
        """Return True when another parcel could be either of two that day.

        Another package with a number whose news the shop's could follow,
        unless it names another shop, or another shop's parcel whose news
        could follow the package's. One the user kept apart from either
        counts too: the day's times fitted a parcel that wasn't it.
        """
        if {shop.id, package.id} & suggested_before:
            return True
        marks = shop_marks[shop.id]
        for day in {day for day, _lag in lags.values()}:
            for pid in package_days.get(day, ()):
                other = data.parcels[pid]
                if (
                    pid != package.id
                    and (pid in told or shop_keys(shop) & shop_keys(other))
                    and _relay_lags(marks, packages[pid])
                    and fits(shop, other)
                ):
                    return True
            for pid in shop_days.get(day, ()):
                if (
                    pid != shop.id
                    and _relay_lags(shop_marks[pid], packages[package.id])
                    and fits(data.parcels[pid], package)
                ):
                    return True
        return False

    edges: dict[str, set[str]] = defaultdict(set)
    found: dict[frozenset[str], _RelayLags] = {}
    others: list[tuple[str, str]] = []
    # The days a parcel had a match the user kept apart from it.
    refused: dict[str, set[date]] = defaultdict(set)
    for shop_id in shops:
        marks = shop_marks[shop_id]
        shop = data.parcels[shop_id]
        firsts = {local_date(times[0]) for times in marks.values()}
        near = {pid for day in firsts for pid in package_days.get(day, ())}
        for package_id in sorted(near & carriers):
            package = data.parcels[package_id]
            if not (lags := _relay_lags(marks, packages[package_id])):
                continue
            if (
                _relay_agrees(lags)
                or (_named_alike(shop, package) and not told_apart(shop))
            ) and fits(shop, package):
                if apart(shop, package):
                    day = _relay_day(lags)
                    refused[shop_id].add(day)
                    refused[package_id].add(day)
                    continue
                edges[shop_id].add(package_id)
                edges[package_id].add(shop_id)
                found[frozenset((shop_id, package_id))] = lags
            elif (
                _relay_agrees(lags)
                and foreign(shop, package)
                and alike(shop, package)
                and not apart(shop, package)
            ):
                others.append((shop_id, package_id))
                found[frozenset((shop_id, package_id))] = lags
    # An agent may send several shops' parcels: one Parcels knows sends
    # others' is still suggested, when neither parcel has another candidate
    # that day, not even one the user kept apart from it. Never joined, as
    # the agent isn't tied to the shop.
    lone = [
        pair
        for pair in others
        if not edges.keys() & set(pair)
        and not any(
            _relay_day(found[frozenset(pair)]) in refused.get(pid, ()) for pid in pair
        )
    ]
    for shop_id, package_id in lone:
        edges[shop_id].add(package_id)
        edges[package_id].add(shop_id)

    joins: list[tuple[Parcel, Parcel]] = []
    suggested = 0
    for component in _components(edges):
        targets = sorted(component & carriers)
        sources = sorted(component - carriers)
        if len(targets) == 1 and len(sources) == 1:
            target, other = data.parcels[targets[0]], data.parcels[sources[0]]
            lags = found[frozenset(component)]
            if (
                _relay_agrees(lags)
                and whose(target) == whose(other)
                and tied(other, target)
                and not contested(other, target, lags)
                and _may_auto_merge(target, other)
                and _may_share_parcels(target, other)
            ):
                joins.append((target, other))
                continue
        for target_id in targets:
            target = data.parcels[target_id]
            candidates = [
                data.parcels[pid]
                for pid in sorted(edges[target_id])
                if frozenset((target_id, pid)) not in seen
            ]
            if candidates:
                day = max(
                    _relay_day(found[frozenset((target_id, candidate.id))])
                    for candidate in candidates
                )
                result.suggestions.append(
                    _suggestion(target, candidates, day, REASON_RELAY)
                )
                suggested += 1
    # Joined once every pair is weighed, so no join changes another's contest.
    for target, other in joins:
        _auto_merge(data, target, other, REASON_RELAY, now, result)

    earlier = previous.get("made") if isinstance(previous, Mapping) else None
    counts = {
        "made": (earlier if isinstance(earlier, int) else 0) + len(joins),
        "suggested": suggested,
    }
    if counts != previous:
        data.engine[RELAY_LINKS_KEY] = counts


# --- Packages of the day ---------------------------------------------------------


def _of_day(state: ParcelState, day: date) -> bool:
    """Return whether a parcel comes on a day: due then or late, or came then."""
    if state.status in _NOT_COMING:
        return False
    if state.status is ParcelStatus.DELIVERED:
        delivered = state.delivered_at or state.status_time
        return delivered is None or local_date(delivered) == day
    return state.eta is None or state.eta.end <= day


def _box_may_hold(
    order: Parcel,
    box: Parcel,
    apart: Callable[[Parcel, Parcel], bool],
    *,
    more: bool = False,
) -> bool:
    """Return whether a carrier's package may hold an order of the same day.

    Its shop must be the order's or unknown, its carrier the one the shop
    named, if any, and it can't hold a public order when it's private. A
    delivered order was in a package delivered within a few hours; one the
    user marked delivered had come by then. An order that had news after the
    package came, or none before, wasn't in it, nor was an Amazon shipment
    whose tracking says it came at another time. With ``more``, the orders
    and shipments the package carries don't rule out another (see
    :func:`_day_box`).
    """
    mine, theirs = order.state, box.state
    if box.private and not order.private:
        return False
    keys, box_keys = _shop_keys(order), _shop_keys(box)
    if box_keys and keys.isdisjoint(box_keys):
        return False
    if (
        not _same_carrier(mine.carrier, theirs.carrier)
        or _parcels_conflict(order, box, carried=True, box=more)
        or apart(order, box)
        or amazon_contradicts(order, box)
    ):
        return False
    delivered = _real_delivery(box)
    if (
        delivered is not None
        and (first := first_news(order)) is not None
        and first >= delivered
    ):
        return False
    if mine.status is ParcelStatus.DELIVERED:
        if theirs.status is not ParcelStatus.DELIVERED:
            return False
        came = None if mine.delivered_undated else mine.delivered_at
        if (
            came is not None
            and delivered is not None
            and not _came_together(came, _by_hand(order), delivered, _by_hand(box))
        ):
            return False
    elif (
        delivered is not None
        and mine.status_time is not None
        and not mine.status_undated
        and mine.status_time > delivered
    ):
        return False
    return True


def _box_rank(order: Parcel, box: Parcel) -> tuple[int, int]:
    """Rank the packages that may hold an order: its shop's, its carrier's."""
    family = carrier_family(order.state.carrier)
    return (
        0 if _shop_keys(order) & _shop_keys(box) else 1,
        0 if family is not None and family == carrier_family(box.state.carrier) else 1,
    )


def _agreement(marks: tuple[_Mark | None, list[_Mark]], box: Parcel) -> int:
    """Return how many of a shipment's kinds of time a package repeats.

    Its delivery, and its other news but the van leaving: a point each, as
    :func:`_link_amazon_shipments` asks both.
    """
    mark, extra = marks
    delivered, further = _box_evidence(box)
    return int(mark is not None and any(_agrees(mark, own) for own in delivered)) + int(
        any(_agrees(theirs, own) for theirs in extra for own in further)
    )


def _boxes(data: ParcelsData) -> list[Parcel]:
    """Return the carriers' packages still coming or come, see :func:`_is_box`.

    Not the archived ones, nor those cancelled or sent back.
    """
    return [
        parcel
        for parcel in data.parcels.values()
        if parcel.archived is None
        and parcel.state.status not in (ParcelStatus.CANCELLED, ParcelStatus.RETURNED)
        and _is_box(parcel)
    ]


def _pointed(
    shipment: Parcel, boxes: Iterable[Parcel], apart: Callable[[Parcel, Parcel], bool]
) -> frozenset[str]:
    """Return the packages an Amazon shipment's tracking points to, if any.

    Of the packages that may hold it, see :func:`_box_may_hold`, those
    repeating the most of its times but the van leaving, as in
    :func:`boxes_of_day`, whatever their day: a carrier's first e-mail and
    its scans come before its package does.
    """
    if not _is_shipment(shipment):
        return frozenset()
    marks = _amazon_marks(shipment)
    if marks[0] is None and not marks[1]:
        return frozenset()
    scores = {
        box.id: _agreement(marks, box)
        for box in boxes
        if _box_may_hold(shipment, box, apart)
    }
    top = max(scores.values(), default=0)
    return frozenset(pid for pid, score in scores.items() if top and score == top)


def amazon_elsewhere(
    data: ParcelsData,
    parcel: Parcel,
    visible: Callable[[Parcel], bool] = lambda _parcel: True,
) -> set[str]:
    """Return the ``visible`` parcels Amazon's tracking points away from.

    From a shipment whose tracking points to some packages, see
    :func:`_pointed`, the other packages; from a package, the shipments
    whose tracking points to others. A shipment counts only when one of the
    packages it points to is ``visible``: the marks never tell of a package
    the viewer may not see.
    """
    if parcel.archived is not None:
        return set()
    apart = _apart_checker(data)
    boxes = _boxes(data)

    def points(shipment: Parcel) -> frozenset[str]:
        found = _pointed(shipment, boxes, apart)
        if any(visible(data.parcels[pid]) for pid in found):
            return found
        return frozenset()

    if _is_shipment(parcel):
        if not (found := points(parcel)):
            return set()
        return {box.id for box in boxes if box.id not in found and visible(box)}
    if all(box.id != parcel.id for box in boxes):
        return set()
    return {
        shipment.id
        for shipment in data.parcels.values()
        if shipment.archived is None
        and visible(shipment)
        and (found := points(shipment))
        and parcel.id not in found
    }


@dataclass(frozen=True, slots=True)
class _Read:
    """What the Parcel app last showed of some of Amazon's tracking, and when."""

    at: datetime
    delivered: _Mark | None
    further: tuple[_Mark, ...]
    latest: datetime | None


def _read_at(data: ParcelsData, oid: str) -> datetime | None:
    """Return when Parcels last read a delivery in the Parcel app, if known."""
    records = data.parcelapp.get("records")
    if not oid.startswith(PARCELAPP_PREFIX) or not isinstance(records, Mapping):
        return None
    record = records.get(oid.removeprefix(PARCELAPP_PREFIX))
    return dt_from_str(record.get("seen")) if isinstance(record, Mapping) else None


def _shipment_read(data: ParcelsData, shipment: Parcel) -> datetime | None:
    """Return when Parcels last read Amazon's tracking of a shipment."""
    reads = [_read_at(data, oid) for oid in _tracking_of(shipment)]
    return max((at for at in reads if at is not None), default=None)


def _amazon_reads(data: ParcelsData) -> list[_Read]:
    """Return what the Parcel app last showed of each of Amazon's tracking."""
    reads: list[_Read] = []
    for parcel in data.parcels.values():
        for oid in _tracking_of(parcel):
            if (at := _read_at(data, oid)) is None:
                continue
            delivered, further = _tracking_marks(parcel, (oid,))
            latest = max(
                (
                    event.time
                    for event in parcel.events
                    if event.origin == oid and _exact(event) and event.time <= at
                ),
                default=None,
            )
            reads.append(_Read(at, delivered, tuple(further), latest))
    return reads


def _shown_elsewhere(box: Parcel, read: datetime, reads: list[_Read]) -> bool:
    """Return whether a read of the Parcel app would show a package's delivery.

    The Parcel app reads Amazon's tracking on the user's phone, when it can,
    so the time of a read proves nothing. Amazon's tracking read then or
    before does: a shipment delivered with the package, its times agreeing
    as :func:`_link_amazon_shipments` asks, or news at least
    ``AMAZON_CATCH_UP`` after the package came.
    """
    came = _real_delivery(box)
    if came is None:
        return False
    delivered, further = _box_evidence(box)
    for other in reads:
        if other.at > read:
            continue
        if other.latest is not None and other.latest >= came + AMAZON_CATCH_UP:
            return True
        if (
            other.delivered is not None
            and any(_agrees(other.delivered, own) for own in delivered)
            and any(_agrees(theirs, own) for theirs in other.further for own in further)
        ):
            return True
    return False


def boxes_of_day(
    data: ParcelsData, parcels: Iterable[Parcel], day: date
) -> dict[str, tuple[str, ...]]:
    """Return the packages that may hold each of a day's orders.

    An order here is a parcel of the day, delivered or not, of a known shop
    and without a carrier's number. A carrier's package that no shop's order
    names, apart from the Amazon shipments it carries, may hold it, see
    :func:`_box_may_hold`: shops pack orders together, so one package may
    hold several. Only the likeliest packages are kept, every one of them on
    a tie: the shop's, then the carrier's. An order that no package may
    hold, or with a problem, is left out.

    A package that carries orders, joined by a guess, a scan or by hand,
    may hold more of the day's, while no shop's own e-mail names its number
    with an order (see :func:`_day_box`). It doesn't hold an order its shop
    said it shipped over RIDE_SHIPPED_AFTER_SCAN after the package was first
    seen moving (see :func:`_first_move`), nor one whose tracking has a scan
    the package lacks and none in common (see :func:`_no_scan_in_common`).
    An order Amazon said shipped within SENT_TOGETHER of an order a package
    carries goes only with that package, once Amazon's tracking had its say
    (see :func:`_sent_together`): for naming only. An order out for delivery
    goes only with the packages out for delivery, when there is one.

    Amazon's tracking of a shipment, which the Parcel app follows, tells
    more before :func:`reconcile` links it. When packages repeat some of
    its times, but the van leaving, only those repeating the most may hold
    it, whatever their shop. Otherwise a delivered package may not while
    the shipment still isn't, once the Parcel app read with the shipment
    had shown that delivery: see :func:`_shown_elsewhere`. An order an Undo
    took out of a box may still be in it, so only a scan of the way in that
    tracking lets another package hold it: everything on a van comes the
    same minute (#48, #38 round 2). Once that tracking says the shipment
    came, only a package that came within RIDE_CAME_GAP of it may hold it,
    by the carrier's own news: one Parcels never hears of may (#46).
    """
    apart = _apart_checker(data)
    undone = _undone_checker(data)
    today = [parcel for parcel in parcels if _of_day(parcel.state, day)]
    boxes = [parcel for parcel in today if _day_box(parcel)]
    covered: dict[str, tuple[str, ...]] = {}
    if not boxes:
        return covered
    reads: list[_Read] | None = None
    for order in today:
        state = order.state
        if state.tracking_number or state.status in _PROBLEMS or not _shop_keys(order):
            continue
        fits = [
            box
            for box in boxes
            if _box_may_hold(order, box, apart, more=True)
            and not _shipped_too_late(order, box, RIDE_SHIPPED_AFTER_SCAN)
            and not _no_scan_in_common(order, box)
        ]
        if fits and _is_shipment(order):
            marks = _amazon_marks(order)
            if (came := marks[0]) is not None:
                fits = [box for box in fits if _came_with(came, box)]
            if undone(order):
                # Everything on a van comes the same minute: for an order an
                # Undo took out of a box, only a scan of the way tells.
                marks = (None, marks[1])
            scores = {box.id: _agreement(marks, box) for box in fits}
            if top := max(scores.values(), default=0):
                covered[order.id] = tuple(
                    box.id for box in fits if scores[box.id] == top
                )
                continue
            read = _shipment_read(data, order)
            if (
                read is not None
                and marks[0] is None
                and state.status is not ParcelStatus.DELIVERED
            ):
                if reads is None:
                    reads = _amazon_reads(data)
                fits = [box for box in fits if not _shown_elsewhere(box, read, reads)]
        if together := [box for box in fits if _sent_together(order, box)]:
            fits = together
        if state.status is ParcelStatus.OUT_FOR_DELIVERY and (
            out := [
                box for box in fits if box.state.status is ParcelStatus.OUT_FOR_DELIVERY
            ]
        ):
            fits = out
        if fits and not undone(order):
            best = min(_box_rank(order, box) for box in fits)
            covered[order.id] = tuple(
                box.id for box in fits if _box_rank(order, box) == best
            )
    return covered


def _came_with(came: _Mark, box: Parcel) -> bool:
    """Return whether a package came within RIDE_CAME_GAP of a shipment, by
    the carrier's own news of its delivery (#46)."""
    delivered, _further = _box_evidence(box)
    return any(abs(mark.time - came.time) <= RIDE_CAME_GAP for mark in delivered)


# The zone most carriers that give an entry only its day date it in: Spain's,
# as France's, Germany's, Italy's and the Netherlands' (#46 review 5).
_CARRIER_ZONE = dt_util.get_time_zone("Europe/Madrid")


def _day_only(time: datetime) -> bool:
    """Return whether a time gives only its day: local midnight, midnight in
    most carriers' zone (23:00 in Lisbon), or 23:59 as CTT's tracking dates
    an entry it gives no time for."""
    local = dt_util.as_local(time)
    theirs = time.astimezone(_CARRIER_ZONE) if _CARRIER_ZONE else local
    return (
        _midnight(time)
        or not (theirs.hour or theirs.minute or theirs.second or theirs.microsecond)
        or (local.hour, local.minute, local.second, local.microsecond) == (23, 59, 0, 0)
    )


def _real_scans(box: Parcel) -> list[_Mark]:
    """Return a package's own scans but those saying the label was made, in
    any carrier's words, and the entries that give only their day."""
    _delivered, further = _box_evidence(box)
    return [
        mark
        for mark in further
        if mark.scan and not mark.label and not _day_only(mark.time)
    ]


def _shipped_mail(parcel: Parcel) -> datetime | None:
    """Return when a shop's e-mail first said an order shipped; not an
    undated one, whose time isn't known."""
    return min(
        (
            event.time
            for event in parcel.events
            if event.status is ParcelStatus.SHIPPED
            and not event.undated
            and (origin := parcel.origins.get(event.origin or "")) is not None
            and origin.message is not None
        ),
        default=None,
    )


def _shipped_too_late(
    order: Parcel, box: Parcel, margin: timedelta = SHIPPED_AFTER_SCAN
) -> bool:
    """Return whether an order's shop said it shipped over ``margin`` after a
    package was first seen moving: it isn't in it (#46 review)."""
    if (sent := _shipped_mail(order)) is None:
        return False
    first = _first_move(box)
    return first is not None and sent > first + margin


def _first_move(box: Parcel) -> datetime | None:
    """Return when a package was first seen moving: its first real scan, or
    the first entry Amazon's tracking gives of an order it carries, which
    starts earlier. Not an entry that gives only its day, nor one that only
    says the order was placed (#46 review 4)."""
    tracking = _tracking_of(box)
    carried = [
        event.time
        for event in box.events
        if event.origin in tracking
        and _exact(event)
        and event.status not in (ParcelStatus.ORDERED, ParcelStatus.DELIVERED)
        and not ordered_event(event.label)
        and not _van_out(event)
        and not _day_only(event.time)
    ]
    return min([mark.time for mark in _real_scans(box)] + carried, default=None)


def _sent_times(parcel: Parcel) -> list[datetime]:
    """Return when Amazon's e-mails said a parcel's orders shipped; not an
    undated one, whose time isn't known."""
    return [
        event.time
        for event in parcel.events
        if event.status is ParcelStatus.SHIPPED
        and not event.undated
        and (origin := parcel.origins.get(event.origin or "")) is not None
        and origin.order_numbers
        and _amazon_mail(origin)
    ]


def _sent_together(order: Parcel, box: Parcel) -> bool:
    """Return whether Amazon said an order shipped within SENT_TOGETHER of an
    order a package carries: everything in one package is sent at once, so
    it's in it (#46 review 4)."""
    theirs = _sent_times(box)
    return any(
        abs(mine - other) <= SENT_TOGETHER
        for mine in _sent_times(order)
        for other in theirs
    )


def _no_scan_in_common(order: Parcel, box: Parcel) -> bool:
    """Return whether Amazon's tracking of an order has a scan, made while
    a package was being scanned, that the package lacks, and none that
    agrees with one of its own: it isn't in it (#46 review)."""
    if not _is_shipment(order):
        return False
    _came, extra = _amazon_marks(order)
    theirs = [mark for mark in extra if not _day_only(mark.time)]
    own = _real_scans(box)
    return (
        bool(theirs)
        and bool(own)
        and not any(_agrees(mark, mine) for mark in theirs for mine in own)
        and _missing_scan(theirs, own)
    )


def _recent(data: ParcelsData, start: datetime) -> list[Parcel]:
    """Return the parcels with news since ``start``, the oldest first."""
    return sorted(
        (
            parcel
            for parcel in data.parcels.values()
            if any(time >= start for time in _news_times(parcel))
        ),
        key=lambda parcel: (parcel.created, parcel.id),
    )


def _revisit_by_reference(
    data: ParcelsData,
    start: datetime,
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> list[Parcel]:
    """Weigh again the e-mails only a shipment's reference put in a package.

    See :attr:`Origin.by_reference`. They stay in the package
    :func:`_reference_choice` picks, flagged so the user can undo it when
    that's now a guess. Otherwise they leave it, together with the other
    e-mails with only the reference, as if they had been read last. This
    runs before the other rules, and again when the order's e-mails moved
    (see :func:`_settle`), so the result doesn't depend on the order the
    e-mails were read in. Returns the parcels they left to.
    """
    references = _references(data)
    moved_out: list[Parcel] = []
    for parcel in _recent(data, start):
        if (
            data.parcels.get(parcel.id) is not parcel
            or parcel.archived is not None
            or not _tracked(parcel)
            or not (marked := _by_reference(parcel))
        ):
            continue
        group = _side(parcel, marked)
        if not (keys := parcel_reference_keys(group)):
            continue
        candidates = references.candidates(group, keys)
        if parcel.id not in {holder.parcel.id for holder in candidates}:
            # It no longer has the reference itself: left where it is.
            continue
        choice, certain = _reference_choice(candidates, references.since(group, keys))
        if choice is not None and choice.parcel is parcel:
            flag = parcel.auto_merged
            if certain or (flag is not None and marked <= flag.all_origins):
                continue
            if _may_share_parcels(group, choice.side):
                parcel.auto_merged = (
                    _grown(flag, parcel, marked)
                    if flag is not None
                    else _flag_for(group, now, REASON_SAME_REFERENCE)
                )
                parcel.touch(now)
                result.changed.add(parcel.id)
                continue
        moved = _take_out(data, parcel, marked, now)
        result.changed.add(parcel.id)
        homes = [
            other
            for other in data.parcels.values()
            if other is not moved
            and other.archived is None
            and not _tracked(other)
            and not keys.isdisjoint(parcel_reference_keys(other))
            and not _parcels_conflict(other, moved)
            and not apart(other, moved)
            and _may_share_parcels(other, moved)
        ]
        if len(homes) == 1:
            # The other e-mails with only the reference: they stay together.
            [home] = homes
            merge_parcels(data, home.id, (moved.id,), now)
            moved = home
        moved_out.append(moved)
        result.changed.add(moved.id)
    return moved_out


def _place_order_mail(
    data: ParcelsData,
    start: datetime,
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> int:
    """Weigh again the order's e-mails that only their order put in a parcel.

    See :attr:`Origin.by_order`. Such an e-mail names no package of its
    order, so it's about the one Parcels knew of when it was sent (see
    :func:`_pick_by_time`). Read before the order's other e-mails, it went
    to what was there then; it moves where reading in time order puts it,
    the earliest first, so the result doesn't depend on the order the
    e-mails were read in. As in time order, that's no guess: nothing is
    flagged. The user's edits never stay behind alone.

    News without a package that it was delivered or returned moves only
    from a parcel its own news had closed by then, or that holds other
    items than it names: to the order's only other parcel still open then
    or, when several packages were open then, to a parcel of its own,
    suggested for each (see :func:`_closing_target`). When a guess by the
    shop and the day put it there, the e-mails that guess joined leave with
    it (see :func:`_with_guess`). Joining that package,
    read after the news, is a guess, as when the news had a parcel of its
    own (see :func:`_merge_by_order`): it's flagged, so the user can undo
    it. Returns how many e-mails moved.
    """
    pending = sorted(
        (parcel.origins[oid].time, oid, parcel.id)
        for parcel in _recent(data, start)
        if parcel.archived is None
        for oid in parcel.origins
        if _movable(parcel, oid) or _movable(parcel, oid, closing=True)
    )
    if not pending:
        return 0
    finder = _Lookup(data)
    noise: list[frozenset[str]] = []

    def noisy() -> frozenset[str]:
        if not noise:
            noise.append(_noise_items(data.parcels.values()))
        return noise[0]

    moves = 0
    for _time, oid, pid in pending:
        if (parcel := data.parcels.get(pid)) is None or oid not in parcel.origins:
            continue
        origin = parcel.origins[oid]
        fixed = _fixed(parcel, origin)
        keys = origin_order_keys(origin, parcel.state.merchant)
        # News that its order came, or went back, in a parcel of its own.
        alone = not fixed and _movable(parcel, oid, closing=True)
        if not alone and (
            all(other.id == manual_origin_id(parcel.id) for other in fixed)
            or not keys & _fixed_keys(parcel, fixed)
        ):
            continue
        candidates = {parcel.id: parcel}
        for key in sorted(keys):
            for other in finder.order(key):
                if (
                    other.id not in candidates
                    and other.archived is None
                    and other.state.status
                    not in (ParcelStatus.CANCELLED, ParcelStatus.RETURNED)
                    and not _conflicts(other, origin)
                    and keys & _fixed_keys(other, _fixed(other, origin))
                ):
                    candidates[other.id] = other
        closing = _movable(parcel, oid, closing=True)
        # A note on a package its carrier closed, see _closing_note() (#39).
        noting = False
        if closing:
            events = [event for event in parcel.events if event.origin == oid]
            # Held back, it waits for the user on the package it's likeliest
            # about, closing nothing.
            held, noted = _closing_note(data, origin, events, parcel.id)
            if noted is not None:
                if noted == parcel.id or noted not in candidates:
                    continue
                target_id, noting = noted, True
            elif held or alone:
                continue
            else:
                target_id = _closing_target(
                    candidates,
                    origin,
                    parcel.id,
                    noisy,
                    partial(
                        _ordered,
                        data,
                        keys,
                        _companions(parcel, origin),
                        _origin_news(origin, events, parcel.state.merchant),
                        finder,
                    ),
                )
        else:
            target_id = _pick_by_time(candidates, origin)
        if target_id == _TAKE_OUT:
            moving = _with_guess(parcel, _companions(parcel, origin))
            placed = {
                oid
                for oid in moving - _companions(parcel, origin)
                if parcel.origins[oid].by_order
            }
            moved = _take_out(data, parcel, moving, now)
            for oid in placed:
                moved.origins[oid].by_order = True
            moves += 1
            for changed in (parcel, moved):
                finder.add(changed)
                result.changed.add(changed.id)
            continue
        if target_id is None or target_id == parcel.id:
            continue
        target = candidates[target_id]
        moving = _companions(parcel, origin)
        side = _side(parcel, moving)
        if apart(side, target) or not _may_share_parcels(side, target):
            continue
        private_owners = joined_owners(target, parcel)
        fix_private_owners(parcel)
        for mover in sorted(moving):
            target.origins[mover] = parcel.origins.pop(mover)
        target.events.extend(e for e in parcel.events if e.origin in moving)
        parcel.events = [e for e in parcel.events if e.origin not in moving]
        target.private = target.private or parcel.private
        target.private_owners = private_owners
        parcel.auto_merged = _shrunk(parcel.auto_merged, parcel)
        if closing and not noting:
            target.auto_merged = _guessed(target, moving, REASON_SAME_ORDER, now)
        moves += 1
        if not parcel.origins:
            # Only the news made it.
            data.parcels.pop(parcel.id, None)
            result.removed.add(parcel.id)
        for changed in (parcel, target):
            changed.touch(now)
            _record_orders(data, changed, now)
            finder.add(changed)
            result.changed.add(changed.id)
    return moves


def _settle(
    data: ParcelsData,
    start: datetime,
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
    *,
    revisit: bool,
) -> list[Parcel]:
    """Place the order's e-mails, then merge the order's parcels, again
    while that changes the parcels they were placed among, so the next
    reconcile doesn't place them elsewhere (see :func:`_place_order_mail`).

    With ``revisit``, the e-mails only a reference put in a package are
    weighed again first each time (see :func:`_revisit_by_reference`).
    Returns the parcels those left to.
    """
    moved_out: list[Parcel] = []
    for _round in range(PLACE_ROUNDS):
        merged = len(result.removed)
        out = _revisit_by_reference(data, start, apart, now, result) if revisit else []
        moved_out += out
        moves = _place_order_mail(data, start, apart, now, result)
        _merge_by_order(data, start, apart, now, result)
        if not out and not moves and len(result.removed) == merged:
            break
    return moved_out


_TAKE_OUT = ""


def _closing_target(
    candidates: Mapping[str, Parcel],
    origin: Origin,
    home: str,
    noise: Callable[[], Collection[str]],
    ordered: Callable[[], _Ordered] | None = None,
) -> str | None:
    """Return the parcel that news without a package, that it was delivered
    or returned, is about, when it isn't the parcel ``home`` it's in.

    That's the order's only parcel that Parcels knew of and that was still
    open when the news was sent, of those its items fit when it names any
    (see :func:`_fit`; ``noise`` returns the titles that don't count, and
    ``ordered`` what the order's e-mails tell of its items). With
    several, the user says which, so it leaves (:data:`_TAKE_OUT`), unless
    ``home`` is one of them and only the order's: then it stays, so the
    order's e-mails don't stay behind alone, never shipping. With none, it
    stays where its items fit. Where they don't, it goes to the only parcel
    Parcels knew of that they fit, though closed by then (its carrier told
    first), or else leaves.

    A parcel's items are those its e-mails besides the news had told (see
    :func:`_fixed`), so the answer doesn't depend on where the news is.
    """
    stays = True
    if items := _named_items(candidates[home], origin):
        held = {
            pid: _fixed_items(_fixed(parcel, origin))
            for pid, parcel in candidates.items()
        }
        fitted = _fit(items, held, noise(), ordered)
        stays = home in fitted
        candidates = {pid: candidates[pid] for pid in fitted}
    found = _open_when_sent(candidates, origin)
    if home in found:
        if len(found) > 1 and _a_package(
            candidates[home], _fixed(candidates[home], origin)
        ):
            return _TAKE_OUT
        return None
    if len(found) == 1:
        return found[0]
    if found:
        return _TAKE_OUT
    if stays:
        return None
    known = [
        pid
        for pid, parcel in candidates.items()
        if any(
            anchor.time <= origin.time for anchor in _anchors(_fixed(parcel, origin))
        )
    ]
    return known[0] if len(known) == 1 else _TAKE_OUT


def _pair_by_reference(
    data: ParcelsData,
    start: datetime,
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
    moved_out: Iterable[Parcel] = (),
) -> None:
    """Pair parcels known only by a shipment reference with their package.

    Paack's e-mails may give only the part of its order ID before "_",
    which every package of the shipment shares. Such e-mails are about the
    only package with that reference. Of several, they're about the only
    one on its way when the first of them was sent, flagged so the user
    can undo it; otherwise the user gets a suggestion for each package.
    ``moved_out`` are the parcels :func:`_revisit_by_reference` moved such
    e-mails to.
    """
    references = _references(data)
    seen: set[str] = set()
    for unit in [*_recent(data, start), *moved_out]:
        if (
            unit.id in seen
            or data.parcels.get(unit.id) is not unit
            or unit.archived is not None
            or _tracked(unit)
            or not (keys := parcel_reference_keys(unit))
        ):
            continue
        seen.add(unit.id)
        candidates = [
            holder
            for holder in references.candidates(unit, keys)
            if data.parcels.get(holder.parcel.id) is holder.parcel
        ]
        choice, _certain = _reference_choice(candidates, references.since(unit, keys))
        if (
            choice is not None
            and not apart(unit, choice.parcel)
            and (
                unit.auto_merged is None or unit.auto_merged.reason == REASON_SAME_ORDER
            )
            and _may_share_parcels(choice.parcel, unit)
        ):
            target = choice.parcel
            moving = set(unit.origins)
            _auto_merge(data, target, unit, REASON_SAME_REFERENCE, now, result)
            for oid in moving & target.origins.keys():
                target.origins[oid].by_reference = True
            continue
        result.suggestions.extend(
            _suggestion(holder.parcel, [unit], None, REASON_SAME_REFERENCE)
            for holder in sorted(
                candidates, key=lambda h: (h.parcel.created, h.parcel.id)
            )
            if holder.parcel.archived is None and not apart(unit, holder.parcel)
        )


def _flag_for(group: Parcel, now: datetime, reason: str) -> AutoMerge:
    """Return a guess flag for the origins of one side of a parcel."""
    ordered = sorted(
        group.origins.values(), key=lambda origin: (origin.time, origin.id)
    )
    return AutoMerge(
        origin=ordered[0].id,
        at=now,
        reason=reason,
        origins=tuple(origin.id for origin in ordered[1:]),
    )


def _take_out(
    data: ParcelsData, parcel: Parcel, moving: Collection[str], now: datetime
) -> Parcel:
    """Move origins out of a parcel, as :func:`_split` does.

    The parcel's other guesses stay undoable.
    """
    flag, parcel.auto_merged = parcel.auto_merged, None
    moved = _split(data, parcel, moving, now)
    parcel.auto_merged = _shrunk(flag, parcel)
    return moved


def _with_guess(parcel: Parcel, news: set[str]) -> set[str]:
    """Return what leaves a parcel with news that the order's rules take
    out of it (see :func:`_place_order_mail`).

    When a guess by the shop and the day or the expected date put the news
    there, with the order's e-mails it had joined, they all leave: the
    guess rested on the news's day. Otherwise only the news.
    """
    flag = parcel.auto_merged
    if flag is None or flag.reason not in (
        REASON_SAME_MERCHANT_DAY,
        REASON_SAME_MERCHANT_ETA,
    ):
        return news
    for part in _undo_parts(flag, parcel):
        if news <= part:
            whole = part - {manual_origin_id(parcel.id)}
            if split_problem(parcel, whole) is None:
                return whole
            break
    return news


def _shrunk(flag: AutoMerge | None, parcel: Parcel) -> AutoMerge | None:
    """Return a parcel's guess flag without the origins that left it.

    When the origin the guess linked left, the earliest that stays takes
    its place, so the others can still be undone.
    """
    if flag is None or not (present := flag.all_origins & parcel.origins.keys()):
        return None
    origin = flag.origin
    if origin not in present:
        origin = min(present, key=lambda oid: (parcel.origins[oid].time, oid))
    return AutoMerge(
        origin=origin,
        at=flag.at,
        reason=flag.reason,
        origins=tuple(oid for oid in flag.origins if oid in present and oid != origin),
        groups=tuple(
            kept
            for group in flag.groups
            if (kept := tuple(oid for oid in group if oid in present))
        ),
    )


@one_day()
def reconcile(
    data: ParcelsData,
    now: datetime,
    *,
    since: datetime | None = None,
) -> Reconciled:
    """Look at whole parcels again after a sync and merge the same ones.

    Only parcels with news since ``since`` (default: the last 30 days) are
    looked at. Merges are flagged "auto-merged" so the user can undo them;
    pairs the user kept apart are left alone. Guesses that put an order's
    news on a package it isn't about, by later e-mails or by an earlier
    release's rules, are taken back first (see :func:`_unguess_order_news`),
    and so is a guess of a shop's order once another of its orders could be
    in the package (see :func:`_contest_shop_guesses`). A package a shop's
    news that its order came closed opens again once later news doesn't fit
    it (see :func:`_take_back_order_came`).
    """
    result = Reconciled()
    prune_kept_apart(data)
    apart = _apart_checker(data)
    start = since or now - RECONCILE_WINDOW

    names = _merchant_names(_all_origins(data))
    for parcel in _reconcile_pool(data, start):
        changed = False
        for origin in parcel.origins.values():
            changed |= _brand_carrier(origin)
            changed |= _name_merchant(data, origin, names)
        if changed:
            parcel.touch(now)
            _record_orders(data, parcel, now)
            result.changed.add(parcel.id)

    _unguess_order_news(data, _reconcile_pool(data, start), now, result)
    _pair_by_number(data, _reconcile_pool(data, start), apart, now, result)
    moved_out = _settle(data, start, apart, now, result, revisit=True)
    merged = len(result.removed)
    _join_typed(data, apart, now, result)
    _absorb_by_domain(data, _reconcile_pool(data, start), apart, now, result)
    _pair_by_reference(data, start, apart, now, result, moved_out)
    undone = _undo_amazon_guesses(
        data, _reconcile_pool(data, start), apart, now, result
    )
    undone += _unlink_ruled_out(data, _reconcile_pool(data, start), apart, now, result)
    if undone:
        apart = _apart_checker(data)
    handled = _link_amazon_shipments(
        data, _reconcile_pool(data, start), apart, now, result, undone=undone
    )
    _take_back_order_came(data, _reconcile_pool(data, start), now, result)
    _contest_shop_guesses(data, _reconcile_pool(data, start), apart, now, result)
    _pair_by_day(
        data,
        _reconcile_pool(data, start),
        apart,
        now,
        result,
        skip=handled,
        tied=result.tied,
    )
    _pair_by_shop(
        data,
        _reconcile_pool(data, start),
        apart,
        now,
        result,
        skip=handled,
    )
    _pair_by_relay(
        data,
        _reconcile_pool(data, start),
        apart,
        now,
        result,
        skip=handled,
        tied=result.tied,
        held=_held_pairs(data),
    )
    if len(result.removed) > merged:
        # An order with fewer parcels now may leave its e-mail one to join.
        _settle(data, start, apart, now, result, revisit=False)
    prune_held_guesses(data)
    _suggest_held(data, result)
    _box_questions(data, apart, result)
    result.changed -= result.removed
    # A question never names a parcel a later step merged (#54).
    result.suggestions = [
        suggestion
        for suggestion in result.suggestions
        if suggestion.parcel_id in data.parcels
        and all(candidate in data.parcels for candidate in suggestion.candidates)
    ]
    return result


def accept_suggestion(
    data: ParcelsData,
    parcel_id: str,
    candidate_id: str,
    now: datetime,
    box: MergeSuggestion | None = None,
) -> Parcel:
    """Merge a suggested parcel into the parcel with the tracking number.

    ``box`` is the question about a carrier's box the parcel was suggested
    in: the box may hold another order too, and the question stays for its
    other orders (see :func:`ask_box_more`, #45). A merge by hand: Undo
    takes it apart (see :func:`undo_hand_merge`).
    """
    if parcel_id == candidate_id:
        raise DedupError("merge_needs_two")
    target, candidate = data.parcels.get(parcel_id), data.parcels.get(candidate_id)
    if target is None or candidate is None:
        raise DedupError("unknown_parcel")
    if _parcels_conflict(
        target, candidate, carried=True, numbers=True, typed=True, box=box is not None
    ):
        raise DedupError("cannot_merge")
    groups = _origin_groups(data, (parcel_id, candidate_id))
    brought = _brought(data, parcel_id, (candidate_id,))
    base = _hand_base(target)
    parcel = merge_parcels(data, parcel_id, (candidate_id,), now, keep_archived=True)
    _note_hand_merge(parcel, brought, base, now)
    _keep_where_put(parcel)
    _forget_kept_apart(data, groups)
    if box is not None:
        others = (pid for pid in box.candidates if pid != candidate_id)
        ask_box_more(data, parcel.id, others, box.day)
    return parcel


def box_question(suggestion: MergeSuggestion) -> bool:
    """Return whether a suggestion asks which orders a carrier's box holds."""
    return suggestion.reason in (REASON_SAME_MERCHANT_DAY, REASON_BOX_MORE)


def dismiss_suggestion(
    data: ParcelsData, parcel_id: str, candidate_ids: Iterable[str]
) -> None:
    """Keep the suggested parcels apart from the parcel with the number."""
    if (target := data.parcels.get(parcel_id)) is None:
        raise DedupError("unknown_parcel")
    for candidate_id in candidate_ids:
        if (candidate := data.parcels.get(candidate_id)) is not None:
            keep_apart(data, target, candidate)


# --- Inferred deliveries ---------------------------------------------------------


def _may_hold(
    parcel: Parcel,
    delivery: Parcel,
    when: datetime,
    waiting: Iterable[Parcel],
    apart: Callable[[Parcel, Parcel], bool],
) -> bool:
    """Return True when a delivery may have held a parcel it doesn't name.

    Not when the delivery belongs to other orders (an order number only a
    carrier's own e-mail gives doesn't say so, see :func:`_orders_differ`)
    or came with another carrier, or when another open parcel of the shop
    that was late, or due days later, could have been the package instead.
    Never when both name Amazon shipments and share none, nor when both have
    tracking numbers and they differ: one order's other box isn't in the box
    that came (#44).
    """
    shipments = {shipment_base(key) for key in parcel.state.amazon_shipment_ids}
    delivered = {shipment_base(key) for key in delivery.state.amazon_shipment_ids}
    if shipments and delivered and shipments.isdisjoint(delivered):
        return False
    number, other_number = parcel.state.tracking_number, delivery.state.tracking_number
    if (
        number
        and other_number
        and number_key_text(number) != number_key_text(other_number)
    ):
        return False
    orders = parcel_order_keys(parcel)
    if _orders_differ(
        orders,
        _carrier_orders(parcel.origins.values(), parcel.state.merchant),
        parcel_order_keys(delivery),
        _carrier_orders(delivery.origins.values(), delivery.state.merchant),
    ):
        return False
    if not _same_carrier(parcel.state.carrier, delivery.state.carrier):
        return False
    day = local_date(when)
    for other in waiting:
        eta = other.state.eta
        first = first_news(other)
        if (
            other.id not in (parcel.id, delivery.id)
            and eta is not None
            and first is not None
            and first < when
            and not eta.start - INFER_MARGIN <= day <= eta.end + INFER_MARGIN
            and _could_arrive(eta, day, day)
            and _same_carrier(other.state.carrier, delivery.state.carrier)
            and not _parcels_conflict(other, delivery)
            and not apart(other, delivery)
        ):
            return False
    return True


@one_day()
def infer_deliveries(data: ParcelsData, now: datetime) -> set[str]:
    """Close parcels without a tracking number that were probably delivered.

    Shops pack several orders into one carrier parcel and only the carrier
    reports the delivery. A parcel without a carrier tracking number whose
    dates have passed, with no news since, counts as delivered when an
    e-mail or 17TRACK reported another parcel of the same merchant delivered
    within a day of its dates, unless that delivery may have been another
    package (see :func:`_may_hold`), or the parcel had news after it came.
    It only starts once the day after its last expected day has ended: an
    order a day late is still on its way, and its news that day keeps it so
    (#52). The parcels aren't merged, and the delivery is shown as inferred
    until the user keeps or undoes it. Returns the IDs of the changed
    parcels.
    """
    apart = _apart_checker(data)
    today = local_date(now)
    delivered, waiting = _deliveries_by_shop(data)

    changed: set[str] = set()
    for parcel in data.parcels.values():
        state = parcel.state
        eta = state.eta
        if (
            parcel.archived is not None
            or state.terminal
            or state.tracking_number
            or parcel.delivery_rejected
            or eta is None
            or today <= eta.end + INFER_AFTER
            or any(event.inferred for event in parcel.events)
        ):
            continue
        matches = _held_by(parcel, delivered, waiting, apart)
        if not matches:
            continue
        parcel.events.append(
            ParcelEvent(
                time=matches[0],
                source=Source.PARSER,
                status=ParcelStatus.DELIVERED,
                kind=MailKind.DELIVERED,
                inferred=True,
            )
        )
        parcel.touch(now)
        changed.add(parcel.id)
    return changed


def _deliveries_by_shop(
    data: ParcelsData,
) -> tuple[dict[str, list[tuple[datetime, Parcel]]], dict[str, list[Parcel]]]:
    """Return, by shop, the parcels reported delivered with when, and the
    open parcels without a tracking number that are expected."""
    delivered: dict[str, list[tuple[datetime, Parcel]]] = defaultdict(list)
    waiting: dict[str, list[Parcel]] = defaultdict(list)
    for parcel in data.parcels.values():
        state = parcel.state
        if not (key := merchant_key(state.merchant)):
            continue
        if (when := _reported_delivery(parcel)) is not None:
            delivered[key].append((when, parcel))
        if (
            parcel.archived is None
            and not state.terminal
            and not state.tracking_number
            and state.eta is not None
        ):
            waiting[key].append(parcel)
    return delivered, waiting


def _held_by(
    parcel: Parcel,
    delivered: Mapping[str, list[tuple[datetime, Parcel]]],
    waiting: Mapping[str, list[Parcel]],
    apart: Callable[[Parcel, Parcel], bool],
) -> list[datetime]:
    """Return, earliest first, when the shop's reported deliveries that may
    have held a parcel came (see :func:`_may_hold`)."""
    eta = parcel.state.eta
    key = merchant_key(parcel.state.merchant)
    if eta is None or not key:
        return []
    last = _last_activity(parcel)
    first_day, last_day = eta.start - INFER_MARGIN, eta.end + INFER_MARGIN
    return sorted(
        when
        for when, other in delivered.get(key, ())
        if other.id != parcel.id
        and first_day <= local_date(when) <= last_day
        and (last is None or last <= when)
        and not apart(parcel, other)
        and _may_hold(parcel, other, when, waiting.get(key, ()), apart)
    )


def _drop_duration_dates(data: ParcelsData, now: datetime) -> set[str]:
    """Drop the last days to return that a number of days gave (#47).

    Before 0.7.2, "no prazo de 14 dias" in an e-mail was read as 14 days
    after the e-mail, not after the delivery. Amazon's e-mails name its own
    guarantee and the legal minimum, so their last days go; any other e-mail
    whose last day is exactly 14 days after it goes too. The shop's typical
    window then applies. Returns the parcels that changed.
    """
    changed: set[str] = set()
    for parcel in data.parcels.values():
        for origin in parcel.origins.values():
            if origin.return_by is None or origin.message is None:
                continue
            if _amazon_mail(origin) or origin.return_by == local_date(
                origin.time
            ) + timedelta(days=14):
                origin.return_by = None
                changed.add(parcel.id)
        if parcel.id in changed:
            parcel.touch(now)
    return changed


def _drop_unheld_inferences(data: ParcelsData, now: datetime) -> set[str]:
    """Take back the deliveries Parcels inferred that it wouldn't infer now.

    As one of another Amazon shipment of the order, or of another tracking
    number (see :func:`_may_hold`, #44). Only on open parcels the user
    didn't mark or keep delivered. Returns the changed parcels.
    """
    apart = _apart_checker(data)
    delivered, waiting = _deliveries_by_shop(data)
    changed: set[str] = set()
    for parcel in data.parcels.values():
        if parcel.archived is not None or not any(
            event.inferred and event.status is ParcelStatus.DELIVERED
            for event in parcel.events
        ):
            continue
        if any(
            event.source is Source.MANUAL and event.status is ParcelStatus.DELIVERED
            for event in parcel.events
        ):
            continue
        kept = [
            event
            for event in parcel.events
            if not (event.inferred and event.status is ParcelStatus.DELIVERED)
        ]
        before = replace(parcel, events=kept, _state=None)
        if _held_by(before, delivered, waiting, apart):
            continue
        parcel.events = kept
        parcel.touch(now)
        changed.add(parcel.id)
    return changed


def hand_delivery_events(parcel: Parcel) -> list[ParcelEvent]:
    """Return the user's events that alone make the parcel delivered.

    Marking a parcel delivered adds one, and so does keeping a delivery
    Parcels inferred; after a merge, the parcel merged in brings its own.
    When the carrier, the shop or another source reported the delivery too,
    before or after, the parcel was delivered without them: the list is
    empty, as it is for a parcel that isn't delivered.
    """
    state = parcel.state
    if state.status is not ParcelStatus.DELIVERED or state.inferred:
        return []
    own = [
        event
        for event in parcel.events
        if event.source is Source.MANUAL and event.status is ParcelStatus.DELIVERED
    ]
    if not own:
        return []
    ids = {event.id for event in own}
    without = derive_state(
        replace(
            parcel,
            events=[event for event in parcel.events if event.id not in ids],
            _state=None,
        )
    )
    if without.status is ParcelStatus.DELIVERED and not without.inferred:
        return []
    return own


def order_came_origins(parcel: Parcel) -> list[Origin]:
    """Return the shop's news of its order that alone makes a package with a
    tracking number delivered (see :func:`order_came_now`, #56): none when
    it isn't delivered, or its carrier, the user or an inference says so
    too."""
    state = parcel.state
    told = [origin for origin in parcel.origins.values() if origin.order_came]
    if (
        not told
        or not state.tracking_number
        or state.status is not ParcelStatus.DELIVERED
        or state.inferred
    ):
        return []
    rest = _side(parcel, parcel.origins.keys() - {origin.id for origin in told})
    return [] if rest.state.status is ParcelStatus.DELIVERED else told


def undo_delivery(data: ParcelsData, parcel_id: str, now: datetime) -> Parcel:
    """Take back a delivery the user marked or kept, one only a shop's news
    of its order told (see :func:`order_came_origins`), or one Parcels
    inferred.

    Taking back the user's own brings back the news before it, which can be
    a delivery Parcels inferred: nothing stops a delivery from being marked,
    inferred or reported again. An inferred one taken back isn't inferred
    again, and a package the shop's news closed isn't closed by such news
    again (#56). A delivery that was reported otherwise can't be taken
    back. When the user's mark was all that was left of the parcel, e.g.
    after its e-mails were removed, the parcel goes with it, as a parcel
    left without origins always does.
    """
    parcel = data.parcels[parcel_id]
    if own := hand_delivery_events(parcel):
        ids = {event.id for event in own}
        parcel.events = [event for event in parcel.events if event.id not in ids]
        # Marking it made the row of the user's edits when there was none.
        edits = manual_origin_id(parcel.id)
        origin = parcel.origins.get(edits)
        if (
            origin is not None
            and all(getattr(origin, key) is None for key in UPDATABLE_FIELDS)
            and not any(event.origin == edits for event in parcel.events)
        ):
            remove_origins(data, parcel, {edits}, now)
    elif told := order_came_origins(parcel):
        # Before inferred news, which didn't close it: the shop's news did.
        for origin in told:
            origin.order_came = False
        parcel.delivery_rejected = True
    elif any(event.inferred for event in parcel.events):
        parcel.events = [event for event in parcel.events if not event.inferred]
        parcel.delivery_rejected = True
    else:
        raise DedupError("no_delivery_to_undo")
    parcel.touch(now)
    if (
        parcel.archived is not None
        and not parcel.state.terminal
        and not parcel.not_mine
    ):
        parcel.archived = None
    return parcel


# --- Repairing parcels stored by earlier versions ---------------------------------


RECOMMENDATIONS_MIN = 3


def _drop_recommendations(data: ParcelsData, now: datetime) -> set[str]:
    """Drop the shop's recommendations that earlier versions read as items.

    They're the titles at the end of an item list that also follow the
    first item in the lists of unrelated orders. At least three must end the
    list, and the first item always stays. Returns the changed parcel IDs.
    """
    listed = [
        (parcel, origin, frozenset(keys), [item_key(item) for item in origin.items])
        for parcel in data.parcels.values()
        for origin in parcel.origins.values()
        if origin.source in (Source.PARSER, Source.AI)
        and len(origin.items) > 1
        and (keys := origin_order_keys(origin))
    ]

    def elsewhere(key: str, orders: frozenset[str]) -> bool:
        return bool(key) and any(
            orders.isdisjoint(other_orders)
            and any(same_key(key, other) for other in other_keys[1:])
            for _, _, other_orders, other_keys in listed
        )

    tails: dict[str, int] = {}
    for _, origin, orders, keys in listed:
        size = 0
        while size < len(keys) - 1 and elsewhere(keys[-1 - size], orders):
            size += 1
        if size >= RECOMMENDATIONS_MIN:
            tails[origin.id] = size
    changed: set[str] = set()
    for parcel, origin, _, _ in listed:
        if size := tails.get(origin.id):
            origin.items = origin.items[:-size]
            parcel.touch(now)
            changed.add(parcel.id)
    return changed


def _drop_placeholder_items(data: ParcelsData, now: datetime) -> tuple[set[str], int]:
    """Drop the placeholders such as "item 1" that earlier versions kept as items.

    The local AI gave them for e-mails that list no items. What the user
    typed stays. Answers waiting in "Needs review" lose them too, with the
    note the checks now give; a fill that offered nothing else is dropped,
    as when the user dismisses it. Returns the changed parcel IDs and how
    many answers changed.
    """
    changed: set[str] = set()
    for parcel in data.parcels.values():
        for origin in parcel.origins.values():
            if origin.source is Source.MANUAL or not any(
                is_placeholder_item(item) for item in origin.items
            ):
                continue
            origin.items = tuple(i for i in origin.items if not is_placeholder_item(i))
            parcel.touch(now)
            changed.add(parcel.id)
    answers = 0
    for key, item in list(data.review.items()):
        suggestion = item.suggestion
        if suggestion is None or not any(
            is_placeholder_item(title) for title in suggestion.items
        ):
            continue
        answers += 1
        suggestion = replace(
            suggestion,
            items=tuple(i for i in suggestion.items if not is_placeholder_item(i)),
        )
        if item.fill and not (
            suggestion.eta_start
            or suggestion.items
            or suggestion.tracking_numbers
            or suggestion.carrier
        ):
            del data.review[key]
            continue
        item.suggestion = suggestion
        item.notes = check_codes((*item.notes, NOTE_ITEM_PLACEHOLDER))
    return changed, answers


def _drop_fragment_items(data: ParcelsData, now: datetime) -> tuple[set[str], int]:
    """Drop the pieces of promotions and footers the local AI gave as items.

    Earlier versions kept them ("Recomende", "e ganhe"; see
    :func:`drop_fragments`). See :func:`_drop_ai_items`.
    """
    return _drop_ai_items(
        data, now, lambda items: tuple(drop_fragments(items)), NOTE_ITEM_FRAGMENT
    )


def _drop_size_items(data: ParcelsData, now: datetime) -> tuple[set[str], int]:
    """Drop the sizes and the labels of a shop's item table the local AI gave
    as items before 0.7.2 ("S", "TAMANHO: Azul-M"; see
    :func:`is_size_or_label`, #41). See :func:`_drop_ai_items`.
    """
    return _drop_ai_items(
        data,
        now,
        lambda items: tuple(item for item in items if not is_size_or_label(item)),
        NOTE_ITEM_SIZE_OR_LABEL,
    )


def _drop_ai_items(
    data: ParcelsData,
    now: datetime,
    keep: Callable[[tuple[str, ...]], tuple[str, ...]],
    note: str,
) -> tuple[set[str], int]:
    """Keep only the local AI's items that ``keep`` keeps.

    Only the local AI's items change. Answers waiting in "Needs review"
    lose the others too, with ``note``, the note the checks now give; a
    fill that offered nothing else is dropped, as when the user dismisses
    it. Returns the changed parcel IDs and how many answers changed.
    """
    changed: set[str] = set()
    for parcel in data.parcels.values():
        for origin in parcel.origins.values():
            if origin.source is not Source.AI:
                continue
            kept = keep(origin.items)
            if kept == origin.items:
                continue
            origin.items = kept
            parcel.touch(now)
            changed.add(parcel.id)
    answers = 0
    for key, item in list(data.review.items()):
        suggestion = item.suggestion
        if item.source is not Source.AI or suggestion is None:
            continue
        kept = keep(suggestion.items)
        if kept == suggestion.items:
            continue
        answers += 1
        suggestion = replace(suggestion, items=kept)
        if item.fill and not (
            suggestion.eta_start
            or suggestion.items
            or suggestion.tracking_numbers
            or suggestion.carrier
        ):
            del data.review[key]
            continue
        item.suggestion = suggestion
        item.notes = check_codes((*item.notes, note))
    return changed, answers


def _forget_unproven_amazon_answers(data: ParcelsData) -> int:
    """Drop Amazon as the carrier of the local AI's answers under review.

    Amazon stays with one of its numbers. A kept answer gets the note the
    checks now give it, for administrators. A fill that offered nothing else
    is dropped, as when the user dismisses it. Returns how many answers
    changed.
    """
    changed = 0
    for key, item in list(data.review.items()):
        suggestion = item.suggestion
        if (
            item.source is not Source.AI
            or suggestion is None
            or suggestion.carrier != "amazon"
            or any(amazon_logistics_number(n) for n in suggestion.tracking_numbers)
        ):
            continue
        changed += 1
        suggestion = replace(suggestion, carrier=None)
        if item.fill and not (
            suggestion.eta_start or suggestion.items or suggestion.tracking_numbers
        ):
            del data.review[key]
            continue
        item.suggestion = suggestion
        item.notes = check_codes((*item.notes, NOTE_CARRIER_UNPROVEN))
    return changed


def _ai_order_number(
    carrier: str | None,
    tracking: Collection[str],
    orders: Collection[str],
    domain: str | None,
) -> str | None:
    """Return the one order number of a local AI reading that a check digit
    makes its carrier's tracking number (see proves_tracking_number).

    ``domain`` sent the e-mail: GLS's 12-digit number counts only from GLS's
    own. None when the reading has a tracking number of its own, or when
    none or several of its orders are: an order sent in two packages names
    both.
    """
    if tracking:
        return None
    own = carrier is not None and domain_carrier(domain) == carrier
    found = [
        order
        for order in orders
        if proves_tracking_number(order, carrier, from_carrier=own)
    ]
    return found[0] if len(found) == 1 else None


def _move_ai_orders(data: ParcelsData, now: datetime) -> tuple[set[str], int]:
    """Make tracking numbers of the local AI's order numbers that are its
    carrier's, as it reads them since 0.7.1 (#35).

    In the readings stored on parcels and in the answers waiting in "Needs
    review". Returns the changed parcels and how many answers changed.
    """
    changed: set[str] = set()
    for parcel in data.parcels.values():
        for origin in parcel.origins.values():
            if origin.source is not Source.AI:
                continue
            tracking = (origin.tracking_number,) if origin.tracking_number else ()
            order = _ai_order_number(
                origin.carrier, tracking, origin.order_numbers, origin.label
            )
            if order is None:
                continue
            origin.tracking_number = normalize_tracking_number(order)
            origin.order_numbers = tuple(o for o in origin.order_numbers if o != order)
            parcel.touch(now)
            changed.add(parcel.id)
    answers = 0
    for item in data.review.values():
        suggestion = item.suggestion
        if item.source is not Source.AI or suggestion is None:
            continue
        order = _ai_order_number(
            suggestion.carrier,
            suggestion.tracking_numbers,
            suggestion.order_numbers,
            item.sender_domain,
        )
        if order is None:
            continue
        item.suggestion = replace(
            suggestion,
            tracking_numbers=(normalize_tracking_number(order),),
            order_numbers=tuple(o for o in suggestion.order_numbers if o != order),
        )
        answers += 1
    return changed, answers


def _join_same_numbers(
    data: ParcelsData,
    wanted: Collection[str],
    apart: Callable[[Parcel, Parcel], bool],
    now: datetime,
    result: Reconciled,
) -> int:
    """Join a parcel of ``wanted`` and the one other parcel with its tracking
    number, as their numbers join an e-mail's parcel when it arrives.

    Repair 9 gives tracking numbers to parcels that had them only as orders:
    two such parcels made apart now have the same one. Not when several
    parcels have it, nor parcels the user keeps apart or that something
    tells apart (see :func:`_parcels_conflict`). A private parcel's people
    stay its own (see :func:`joined_owners`). Returns how many joined.
    """
    joined = 0
    for parcel_id in sorted(wanted):
        if (parcel := data.parcels.get(parcel_id)) is None:
            continue
        keys = parcel_numbers(parcel)
        others = [
            other
            for other in data.parcels.values()
            if other.id != parcel_id and keys & parcel_numbers(other)
        ]
        if len(others) != 1:
            continue
        (other,) = others
        if apart(parcel, other) or _parcels_conflict(parcel, other, numbers=True):
            continue
        target, joining = sorted((parcel, other), key=lambda p: (p.created, p.id))
        _join_by_number(data, target, joining, now, result)
        joined += 1
    return joined


def repair_store(data: ParcelsData, now: datetime, since: int = 0) -> set[str]:
    """Fix what earlier versions stored; returns the changed parcel IDs.

    ``since`` is the repair version the store already had: the steps marked
    with a version run only for a store repaired before it.

    * Carrier brands in sender names become carriers, never merchants.
    * A shop's bare domain is replaced by its name from other e-mails.
    * (3) Amazon e-mails without a tracking number no longer claim that
      Amazon delivers: the carrier is unknown until a carrier's e-mail
      names it.
    * (4) Amazon is no longer the carrier that the local AI, the Parcel app
      or 17TRACK gave without one of its numbers, nor the carrier learned
      for a sender or offered by an answer waiting in "Needs review". What
      a parser read ("Amazon Logistics") and the user's edits stay.
    * (5) Placeholders such as "item 1" that the local AI gave as items are
      dropped, here and in answers waiting in "Needs review"; a fill that
      offered only them goes.
    * (6) So are the pieces of promotions and footers that the local AI
      gave as items, such as "Recomende" and "e ganhe".
    * (8) Parcels where one's tracking number is what the other gives as an
      order number or a reference join, as :func:`_pair_by_number` joins
      them, however old they are.
    * (9) An order number the local AI read that a check digit makes its
      carrier's tracking number becomes the tracking number, as the AI's
      readings are checked since 0.7.1 (GLS's 12-digit numbers): on parcels
      and in answers waiting in "Needs review". The one other parcel with
      that tracking number, or that gives it as an order, then joins, as
      e-mails and step 8 join them.
    * (10) Parcels that a carrier's own e-mail names by two numbers join, as
      :func:`_pair_by_number` joins them since 0.7.2, however old they are
      (#37). A delivery Parcels inferred that it wouldn't infer now, as one
      of another Amazon shipment of the order, is taken back from open
      parcels the user didn't mark (#44). A last day to return that a number
      of days gave, counted from the e-mail instead of the delivery, is
      dropped: Amazon's, and any other exactly 14 days after its e-mail
      (#47). Sizes and the labels of a shop's item table the local AI gave
      as items are dropped (#41).
    * A shop's recommendations read as items are dropped.
    * Parcels of one order that are the same package are merged, undoably.
    * Orders are recorded again under the current order keys.
    * A carrier learned for a shop that ships with many carriers is forgotten.
    * A carrier's delivery and the shop's only parcel that could be it are
      merged, undoably, however old they are.

    The other steps can run again harmlessly. The fourth step's counts go to
    the engine state under ``AMAZON_REPAIR_KEY``, the fifth's under
    ``PLACEHOLDER_REPAIR_KEY``, the sixth's under ``FRAGMENT_REPAIR_KEY``,
    the eighth's under ``NUMBER_REPAIR_KEY`` and the ninth's under
    ``AI_ORDER_REPAIR_KEY``.
    """
    unproven = {"origins": 0, "senders": 0, "answers": 0}
    for domain, prefs in data.senders.items():
        if since < 4 and prefs.carrier == "amazon":
            prefs.carrier = None
            unproven["senders"] += 1
        elif prefs.carrier and ships_with_many(domain):
            prefs.carrier = None
    names = _merchant_names(_all_origins(data))
    changed: set[str] = set()
    for parcel in data.parcels.values():
        dirty = False
        for origin in parcel.origins.values():
            dirty |= _brand_carrier(origin)
            dirty |= _name_merchant(data, origin, names)
            if origin.carrier != "amazon":
                continue
            if (
                since < 3
                and origin.source in (Source.PARSER, Source.AI)
                and not origin.tracking_number
                and (info := lookup(origin.label)) is not None
                and info.parser == "amazon"
            ):
                origin.carrier = None
                dirty = True
            elif (
                since < 4
                and origin.source in _SAID_SOURCES
                and not amazon_logistics_number(origin.tracking_number)
            ):
                origin.carrier = None
                dirty = True
                unproven["origins"] += 1
        if dirty:
            parcel.touch(now)
            changed.add(parcel.id)
    if since < 4:
        unproven["answers"] = _forget_unproven_amazon_answers(data)
        data.engine[AMAZON_REPAIR_KEY] = unproven
    if since < 5:
        dropped, answers = _drop_placeholder_items(data, now)
        changed |= dropped
        data.engine[PLACEHOLDER_REPAIR_KEY] = {
            "parcels": len(dropped),
            "answers": answers,
        }
    if since < 6:
        dropped, answers = _drop_fragment_items(data, now)
        changed |= dropped
        data.engine[FRAGMENT_REPAIR_KEY] = {
            "parcels": len(dropped),
            "answers": answers,
        }
    changed |= _drop_recommendations(data, now)
    merged = Reconciled()
    apart = _apart_checker(data)
    if since < 8:
        data.engine[NUMBER_REPAIR_KEY] = {
            "parcels": _pair_by_number(
                data, list(data.parcels.values()), apart, now, merged, suggest=False
            )
        }
    if since < 9:
        moved, answers = _move_ai_orders(data, now)
        changed |= moved
        joined = _join_same_numbers(data, moved, apart, now, merged)
        joined += _pair_by_number(
            data,
            [data.parcels[pid] for pid in moved if pid in data.parcels],
            apart,
            now,
            merged,
            suggest=False,
        )
        data.engine[AI_ORDER_REPAIR_KEY] = {
            "parcels": len(moved),
            "answers": answers,
            "joined": joined,
        }
    if since < 10:
        joined = _pair_by_number(
            data, list(data.parcels.values()), apart, now, merged, suggest=False
        )
        add_repair_counts(data, CARRIER_NUMBER_REPAIR_KEY, {"parcels": joined})
        dropped = _drop_unheld_inferences(data, now)
        changed |= dropped
        add_repair_counts(data, INFERRED_REPAIR_KEY, {"parcels": len(dropped)})
        returns = _drop_duration_dates(data, now)
        changed |= returns
        add_repair_counts(data, RETURN_REPAIR_KEY, {"parcels": len(returns)})
        dropped, answers = _drop_size_items(data, now)
        changed |= dropped
        add_repair_counts(
            data, SIZE_REPAIR_KEY, {"parcels": len(dropped), "answers": answers}
        )
        kept, reopened = _keep_order_news_closings(data, now)
        changed |= kept
        add_repair_counts(
            data, ORDER_NEWS_REPAIR_KEY, {"kept": len(kept), "reopened": reopened}
        )
    _merge_by_order(data, None, apart, now, merged)
    _pair_by_day(data, _reconcile_pool(data, _EPOCH), apart, now, merged)
    changed |= merged.changed
    changed -= merged.removed
    for parcel in data.parcels.values():
        _record_orders(data, parcel, now)
    return changed


def _keep_order_news_closings(data: ParcelsData, now: datetime) -> tuple[set[str], int]:
    """Keep what a shop's news naming only its order closed in 0.7.1 (#39).

    0.7.2 holds such news on a package with a tracking number (see
    :func:`~.models.order_news_held`), so a package 0.7.1 showed delivered,
    or returned, by it alone would reopen without a word. On a package put
    away, or the order's only one with a tracking number, the news is about
    it: it names the package now, as when the user accepts it. A package
    with another of its order known reopens until its carrier tells.
    Returns the packages kept, and how many reopen.
    """
    kept: set[str] = set()
    reopened = 0
    closed = (ParcelStatus.DELIVERED, ParcelStatus.RETURNED)
    for parcel in data.parcels.values():
        state = parcel.state
        number = state.tracking_number
        held = order_news_held(parcel)
        if not number or not held or state.status in closed:
            continue
        sources = [
            parcel.origins[event.origin]
            for event in parcel.events
            if event.id in held and event.origin in parcel.origins
        ]
        orders = {plain_number(order) for o in sources for order in o.order_numbers}
        mine = plain_number(number)
        if parcel.archived is None and any(
            other.id != parcel.id
            and (theirs := other.state.tracking_number)
            and plain_number(theirs) != mine
            and any(
                orders.intersection(map(plain_number, origin.order_numbers))
                for origin in other.origins.values()
            )
            for other in data.parcels.values()
        ):
            reopened += 1
            continue
        for origin in sources:
            origin.tracking_number = number
            origin.carrier = origin.carrier or state.carrier
        parcel.touch(now)
        kept.add(parcel.id)
    return kept, reopened


def add_repair_counts(data: ParcelsData, key: str, counts: dict[str, int]) -> None:
    """Store what a repair step did, added to what it did before: 0.7.1
    writes its repair version back, so after a rollback the step runs again
    and finds only what's left, and the first run's counts stay."""
    before = data.engine.get(key)
    if isinstance(before, dict):
        counts = {
            name: count + (old if isinstance(old := before.get(name), int) else 0)
            for name, count in counts.items()
        }
    data.engine[key] = counts


def join_typed_parcels(data: ParcelsData, now: datetime) -> int:
    """Join the parcels typed under an order's number to the order's parcel.

    What :func:`reconcile` does, once as Parcels starts after the update:
    releases before 0.1.26 left such parcels apart, and their joins are no
    news. Returns how many were joined.
    """
    result = Reconciled()
    _join_typed(data, _apart_checker(data), now, result)
    return len(result.removed)


def fold_known_orders(data: ParcelsData, now: datetime) -> int:
    """Fold the parcels that late e-mails about known orders made.

    Releases before 0.1.16 made a parcel of an order's e-mail when the
    order's parcels were all archived. A parcel that only orders' e-mails
    made, and that the user left alone, joins the order's earlier parcel
    that such an e-mail joins now. That parcel stays as it was: archived,
    with the delivery Parcels inferred. Returns how many were folded.
    """
    apart = _apart_checker(data)
    folded = 0
    for parcel in sorted(data.parcels.values(), key=lambda p: (p.created, p.id)):
        if parcel.id not in data.parcels or not _order_mail_only(parcel):
            continue
        origins = list(parcel.origins.values())
        earlier = {
            other.id: other
            for key in parcel_order_keys(parcel)
            for other in order_parcels(data, key)
            if other.created < parcel.created
            and not apart(parcel, other)
            and (other.private or not parcel.private)
            and not any(_conflicts(other, origin) for origin in origins)
        }
        items = _item_keys(parcel.state.items)
        first = min(origins, key=lambda origin: (origin.time, origin.id))
        open_ = {pid: other for pid, other in earlier.items() if other.archived is None}
        target = _order_pick(data, open_, items, first) or _order_pick(
            data, earlier, items, first
        )
        if target is None:
            continue
        merge_parcels(
            data, target, [parcel.id], now, keep_archived=True, keep_inferred=True
        )
        folded += 1
    return folded


def restore_cancellations(
    data: ParcelsData, messages: Collection[str], now: datetime
) -> int:
    """Cancel the parcels whose cancellation was taken for a partial one.

    Releases before 0.1.18 judged whether an order had shipped by its
    parcel's status, which the local AI's reading of the order's own e-mail
    could give. A cancellation among the e-mails ``messages`` whose status
    was dropped cancels its parcel after all where it would now: see
    _takes_cancellation(). The e-mail stays on its parcel, and the order's
    other parcels stay as they are. Returns how many e-mails cancelled their
    parcel.
    """
    restored = 0
    for parcel in data.parcels.values():
        if parcel.archived is not None or not _takes_cancellation(parcel):
            continue
        dropped = [
            event
            for event in parcel.events
            if event.kind is MailKind.CANCELLED
            and event.status is None
            and (origin := parcel.origins.get(event.origin or "")) is not None
            and origin.message in messages
        ]
        if not dropped:
            continue
        for event in dropped:
            event.status = ParcelStatus.CANCELLED
        parcel.touch(now)
        restored += len({event.origin for event in dropped})
    return restored


def _order_mail_only(parcel: Parcel) -> bool:
    """Return True for a parcel that only orders' e-mails made.

    Not one that the user edited or confirmed, nor a guess Parcels flagged.
    """
    return (
        parcel.state.provisional
        and parcel.auto_merged is None
        and not parcel.delivery_rejected
        and bool(parcel.origins)
        and all(
            origin.message is not None
            and origin.source in (Source.PARSER, Source.AI)
            and not origin.confirmed
            for origin in parcel.origins.values()
        )
        and bool(parcel.events)
        and all(event.kind is MailKind.ORDER for event in parcel.events)
    )
