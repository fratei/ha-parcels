"""The JSON that the Parcels page reads, and who may see what.

A private parcel is shown in full to its owners (the people whose mailboxes
it came from), or to administrators when it has no owner. Everyone else sees
when it arrives, but not what it is or where it comes from. A return is
private when it's marked so or its order's parcel is.

A delivery PIN or pickup code is sent with a parcel's details, and in the
list only to those who may see the parcel, while it's on its way. Entities,
events, logs, diagnostics, notifications and the persistent notification
never have it; iPhones' Live Activities show it only with the hub option on
(see :mod:`.notifier`).

The link to a shop's order page, kept for a parcel the shop shipped without
a tracking number (see :mod:`.awaiting`), is sent only to the parcel's
owners, or to administrators when it has none. Besides the page, only the
reminder on the owners' phones has it (see :mod:`.reminders`).

The link to an e-mail in its mailbox (see :func:`.links.email_url`) goes
only to the mailbox's owner, or to administrators when it has none, among
those who may see the parcel: no one else could open that account, and the
link names it. Parcels keeps no e-mail text.

An order riding along with a carrier's package that may hold it (see
:mod:`.riding`) names the packages, worked out on the parcels the viewer may
see in full: someone else's private order never rides along, so nothing
about it shows in a package's row (#46).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
import re
from typing import TYPE_CHECKING, Any

from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .attention import REASON_LATE, REASON_WINDOW, Concern, concerns
from .awaiting import awaiting_number, parcel_order_link
from .const import (
    CARRIER_NAMES,
    CONF_ADDRESS,
    CONF_DASHBOARD_PATH,
    CONF_OWNER,
    CONF_PROVIDER,
    CONF_SEVENTEENTRACK,
    DOMAIN,
)
from .customer_returns import linked_parcels, order_index
from .customs import pay_by
from .dedup import (
    MergeSuggestion,
    amazon_disagree,
    amazon_elsewhere,
    amazon_evidence,
    auto_parts,
    first_news,
    hand_delivery_events,
    hand_parts,
    is_shop_sender,
    items_differ,
    manual_origin_id,
    order_came_origins,
    order_parcels,
    ordered_at,
    origin_order_keys,
    parcel_order_keys,
    shipped_at,
    split_problem,
)
from .estimates import Estimate, Estimator
from .links import carrier_links, email_url, parcel_links
from .models import (
    FILL_ORIGIN_SUFFIX,
    FilteredItem,
    HomeEvent,
    InferredReason,
    Origin,
    Parcel,
    ParcelEvent,
    ReturnEntry,
    ReviewItem,
    Source,
    TimelineEntry,
    dt_from_str,
    dt_to_str,
    inference_reason,
    is_carrier_mail,
    local_date,
    merchant_key,
    one_day,
    order_label,
    plain_number,
    shown_items,
    time_to_str,
)
from .parsers.codes import strip_codes
from .parsers.senders import is_free_mail, lookup, organizational_domain
from .parsers.tracking import tracking_url
from .pickups import (
    LastDay,
    WorkingDaysLike,
    bring_id,
    last_day,
    map_url,
    waiting,
)
from .return_window import (
    ReturnWindow,
    has_return_reminder,
    open_return_window,
    return_window_json,
)
from .riding import week_rides

if TYPE_CHECKING:
    from .engine import ParcelsEngine
    from .translate import Translator

PERSON_DOMAIN = "person"
# How many senders the page names for the e-mails Parcels couldn't read.
UNREAD_SENDERS = 5
# What a viewer who may not see a parcel learns of what it needs: when it
# comes, as the week shows it, not what its tracking says.
_PUBLIC_REASONS = frozenset({REASON_WINDOW, REASON_LATE})
# How the parcel details name the source of an inferred delivery.
_INFERRED_SOURCES: dict[InferredReason, str] = {
    "shop": "inferred",
    "return": "inferred_return",
    "shipment": "inferred_shipment",
    "quiet": "quiet",
}


@dataclass(frozen=True, slots=True)
class Viewer:
    """The user a view is built for."""

    is_admin: bool
    persons: frozenset[str] = frozenset()

    def can_see(self, parcel: Parcel) -> bool:
        """Return True when the user may see a parcel's details.

        A private parcel shows to its owners only, not to who it's for: a gift
        stays hidden (see ``Parcel.people``).
        """
        if not parcel.private:
            return True
        people = parcel.people
        if people:
            return not self.persons.isdisjoint(people)
        return self.is_admin

    def owns(self, parcel: Parcel) -> bool:
        """Return True when the user may see what is only a parcel's people's.

        That's its owners and who it's for, or administrators when it has
        none, whether it's private or not; of a private parcel, its owners
        only (see ``Parcel.people``).
        """
        people = parcel.people
        if people:
            return not self.persons.isdisjoint(people)
        return self.is_admin

    def owns_private(self, parcel: Parcel) -> bool:
        """Return True when a parcel is private to the user, among others."""
        return parcel.private and not self.persons.isdisjoint(parcel.people)

    def may_answer(self, parcel: Parcel) -> bool:
        """Return True when the user may say who a parcel is for."""
        return self.can_see(parcel) and (self.is_admin or self.owns(parcel))

    def may_decide(self, first: Parcel, second: Parcel) -> bool:
        """Return True when the user may merge two parcels or keep them apart.

        Administrators decide about the parcels they see; the owners of a
        private parcel decide about it too.
        """
        return (
            self.can_see(first)
            and self.can_see(second)
            and (self.is_admin or self.owns_private(first) or self.owns_private(second))
        )

    def can_see_return(self, entry: ReturnEntry, linked: Iterable[Parcel]) -> bool:
        """Return True when the user may see a return's details.

        ``linked`` are the parcels of its orders. A private one makes the
        return private too, shown to the owners of both.
        """
        private = [parcel for parcel in linked if parcel.private]
        if not entry.private and not private:
            return True
        owners = {
            *entry.owners,
            *(o for parcel in private for o in parcel.state.owners),
        }
        if owners:
            return not self.persons.isdisjoint(owners)
        return self.is_admin


# Automations, scripts and other calls without a user.
SYSTEM_VIEWER = Viewer(is_admin=True)
# Who sees no private parcel at all, as the persistent notification: calls
# without a user that hand parcels out, as parcels.export. Not
# SYSTEM_VIEWER, which sees the private parcels no one owns
# (research-070-ai-stats-export.md, E).
NO_PRIVATE_VIEWER = Viewer(is_admin=False)


def viewer_for(hass: HomeAssistant, user: User | None) -> Viewer:
    """Return the viewer of a Home Assistant user; None means the system."""
    if user is None:
        return SYSTEM_VIEWER
    persons = frozenset(
        state.entity_id
        for state in hass.states.async_all(PERSON_DOMAIN)
        if state.attributes.get("user_id") == user.id
    )
    return Viewer(is_admin=user.is_admin, persons=persons)


async def async_viewer(hass: HomeAssistant, user_id: str | None) -> Viewer:
    """Return the viewer of a service call's user."""
    if user_id is None:
        return SYSTEM_VIEWER
    user = await hass.auth.async_get_user(user_id)
    if user is None:
        return Viewer(is_admin=False)
    return viewer_for(hass, user)


def splittable_origins(parcel: Parcel) -> list[str]:
    """Return the origins that can be split off, oldest first.

    The parcel's own edits always stay with it.
    """
    edits = manual_origin_id(parcel.id)
    return [
        origin.id
        for origin in sorted(parcel.origins.values(), key=lambda o: (o.time, o.id))
        if origin.id != edits
    ]


# --- Packages of one shipment ----------------------------------------------------

# The serial at the end of a tracking number; its last digit may be a check digit.
_SERIAL = re.compile(r"\d{6,}$")
SHIPMENT_MIN_LENGTH = 10
# How far apart the serials of one shipment's packages may be.
SHIPMENT_SPREAD = 50
# How far apart the first e-mails about them may be.
SHIPMENT_GAP = timedelta(hours=48)


@dataclass(frozen=True, slots=True)
class _Package:
    """What tells a package of a multi-package shipment apart."""

    parcel_id: str
    bucket: tuple[str, int, str]
    serial: int
    first: datetime
    orders: frozenset[str]
    shops: frozenset[str]
    merchant: str


def _package(parcel: Parcel) -> _Package | None:
    state = parcel.state
    number = state.tracking_number
    if not state.carrier or not number or len(number) < SHIPMENT_MIN_LENGTH:
        return None
    if (serial := _SERIAL.search(number)) is None:
        return None
    if (first := first_news(parcel)) is None:
        return None
    return _Package(
        parcel_id=parcel.id,
        bucket=(state.carrier, len(number), number[: serial.start()]),
        serial=int(serial.group()[:-1]),
        first=first,
        orders=frozenset(parcel_order_keys(parcel)),
        shops=frozenset(
            origin.label
            for origin in parcel.origins.values()
            if origin.message is not None and is_shop_sender(origin.label)
        ),
        merchant=merchant_key(state.merchant),
    )


def _one_shipment(first: _Package, second: _Package) -> bool:
    if abs(first.serial - second.serial) > SHIPMENT_SPREAD:
        return False
    if abs(first.first - second.first) > SHIPMENT_GAP:
        return False
    return bool(
        first.orders & second.orders
        or first.shops & second.shops
        or (first.merchant and first.merchant == second.merchant)
    )


def shipment_groups(parcels: Iterable[Parcel]) -> dict[str, str]:
    """Return the shipment of each parcel that is one package of several.

    A shop may send several packages at once, each with its own number. They
    have one carrier, numbers in a short run, and first e-mails within two
    days of each other from the same order, shop or merchant. The page shows
    them as one box per day; each stays a parcel of its own. A shipment is
    named after its smallest parcel ID.
    """
    buckets: dict[tuple[str, int, str], list[_Package]] = defaultdict(list)
    for parcel in parcels:
        if (package := _package(parcel)) is not None:
            buckets[package.bucket].append(package)
    parent: dict[str, str] = {}

    def root(parcel_id: str) -> str:
        while (up := parent.get(parcel_id, parcel_id)) != parcel_id:
            parcel_id = up
        return parcel_id

    for packages in buckets.values():
        # In order of serial, only the next few can be close enough.
        packages.sort(key=lambda package: package.serial)
        for index, first in enumerate(packages):
            for later in range(index + 1, len(packages)):
                second = packages[later]
                if second.serial - first.serial > SHIPMENT_SPREAD:
                    break
                if _one_shipment(first, second):
                    one, other = root(first.parcel_id), root(second.parcel_id)
                    # The smallest ID stays the root, so it names the shipment.
                    parent[max(one, other)] = min(one, other)
                    parent.setdefault(min(one, other), min(one, other))
    return {parcel_id: root(parcel_id) for parcel_id in parent}


def _amazon_tracking(parcel: Parcel) -> dict[str, Any] | None:
    """Return when and where Amazon's tracking says a shipment was delivered.

    With "timeless", Amazon gave the day but not the time.
    """
    evidence = amazon_evidence(parcel)
    if evidence is None:
        return None
    return {
        "delivered": dt_to_str(evidence.delivered),
        "timeless": evidence.timeless,
        "place": evidence.place,
    }


def _shop_said_came(parcel: Parcel) -> str | None:
    """Return the shop whose news of its order alone says the package came,
    as Zara's "delivered" can (see dedup.order_came_origins(), #56)."""
    told = order_came_origins(parcel)
    if not told:
        return None
    return (
        next((origin.merchant for origin in told if origin.merchant), None)
        or parcel.state.merchant
        or told[0].label
    )


def parcel_json(
    parcel: Parcel,
    viewer: Viewer,
    *,
    shipment: str | None = None,
    code: bool = False,
    attention: Iterable[Concern] = (),
    estimate: Estimate | None = None,
    return_window: ReturnWindow | None = None,
    return_reminder: bool = False,
    workdays: WorkingDaysLike | None = None,
    translated: int = 0,
    rides_with: Sequence[str] = (),
) -> dict[str, Any]:
    """Return a parcel as the page shows it.

    ``shipment`` is the parcel's group from :func:`shipment_groups`. The PIN
    or pickup code is only included with ``code``, and never for a viewer who
    may not see the parcel. Such a viewer sees when it comes, including the
    next attempt, but not where it waits or was left, nor from or until
    when it can be collected; of what it needs (``attention``, see
    :mod:`.attention`), only that it's late or missed its window, and no
    estimate (see :mod:`.estimates`), nor what customs hold it for. With ``workdays``, a parcel waiting at a point
    has its typical last day when no e-mail gave one (see :mod:`.pickups`).
    ``translated`` counts its trackers' texts the details show translated
    (see :mod:`.translate`), so that open details load again when it changes.
    ``rides_with`` are the packages it rides along with on its day, with
    what a package's row calls it (see :mod:`.riding`, #46).
    """
    state = parcel.state
    eta = state.eta
    restricted = not viewer.can_see(parcel)
    awaiting = awaiting_number(parcel)
    links = parcel_links(parcel, state)
    pickup = (
        last_day(state, workdays)
        if workdays is not None
        else LastDay(state.collect_by)
        if state.collect_by
        else None
    )
    due = pay_by(state)
    result: dict[str, Any] = {
        "id": parcel.id,
        "merchant": state.merchant,
        # The marketplace seller, when the shop sells for others.
        "seller": state.seller,
        "carrier": state.carrier,
        "carrier_name": state.carrier_name,
        "tracking_number": state.tracking_number,
        # The carrier's and the shop's pages (see links.py).
        "tracking_url": links.tracking,
        "manage_url": links.manage,
        "live_url": links.live,
        "order_links": [
            {"url": link.url, "order": link.order} for link in links.orders
        ],
        "status": state.status.value,
        "status_time": dt_to_str(state.status_time),
        "eta_start": eta.start.isoformat() if eta else None,
        "eta_end": eta.end.isoformat() if eta else None,
        "window_start": time_to_str(eta.window_start) if eta else None,
        "window_end": time_to_str(eta.window_end) if eta else None,
        "delivered_at": dt_to_str(state.delivered_at),
        # Without a date from its source: the time is the last known day's,
        # or None when no day is known. Timeless: the day is known, the time
        # isn't.
        "status_undated": state.status_undated,
        "status_timeless": state.status_timeless,
        "delivered_undated": state.delivered_undated,
        "delivered_timeless": state.delivered_timeless,
        # The status time is when an e-mail reported it, not when it happened.
        "status_reported": state.status_reported,
        "next_attempt": (
            state.next_attempt.isoformat() if state.next_attempt else None
        ),
        # It waits at a pickup point: ready for pickup, or taken to one after
        # a missed delivery (see pickups.waiting), and from which day it can
        # be collected when its notice said so (see pickups.collectable_from).
        "waiting": waiting(state),
        "available_from": (
            state.available_from.isoformat()
            if waiting(state) and state.available_from
            else None
        ),
        # The last day to collect it; typical when no e-mail gave it, and
        # "collect soon" when no carrier's time is known (see pickups.py).
        "collect_by": pickup.day.isoformat() if pickup else None,
        "collect_by_typical": bool(pickup and pickup.typical),
        "collect_soon": waiting(state) and pickup is None,
        # A map search for its point, when the e-mail gave its address, and
        # whether the point asks for an ID.
        "pickup_map_url": map_url(state.pickup_point),
        "bring_id": bring_id(state),
        # What customs hold it for, and where to pay (see customs.py).
        "customs": (
            {
                "payment": state.customs.payment,
                "amount": state.customs.amount,
                "currency": state.customs.currency,
                "pay_by": due.day.isoformat() if due else None,
                "pay_by_typical": bool(due and due.typical),
                # Its last notice says it was paid, or that nothing is due;
                # nothing_due when nothing was due from you.
                "settled": state.customs.settled,
                "nothing_due": state.customs.nothing_due,
                # When the notice that settled it came.
                "settled_at": dt_to_str(state.customs_settled),
            }
            if state.customs is not None
            else None
        ),
        "pay_url": links.pay,
        "left_at": state.left_at.value if state.left_at else None,
        "inferred": state.inferred,
        "inferred_reason": state.inferred_reason,
        # Marked delivered by hand, and nothing else says so: Undo is offered.
        "delivered_by_hand": bool(hand_delivery_events(parcel)),
        # The shop whose news of its order alone says it came: Undo is
        # offered too (#56).
        "delivered_by_shop": _shop_said_came(parcel),
        "pickup_point": state.pickup_point,
        "pickup_code": state.pickup_code if code else None,
        "has_code": bool(state.pickup_code),
        "order_numbers": list(state.order_numbers),
        "references": list(state.references),
        "items": shown_items(parcel),
        "private": parcel.private,
        "owners": list(state.owners),
        "source": state.source.value,
        "ai": state.ai,
        "ai_filled": state.ai_filled,
        "auto_merged": (
            {**parcel.auto_merged.as_dict(), "parts": _parts(auto_parts(parcel))}
            if parcel.auto_merged
            else None
        ),
        # What the user merged in by hand, for Undo (#49).
        "hand_merged": (
            {
                "at": dt_to_str(parcel.hand_merged.at),
                "parcels": len(parcel.hand_merged.groups),
                "parts": _parts(hand_parts(parcel)),
            }
            if parcel.hand_merged
            else None
        ),
        "provisional": state.provisional,
        "archived": parcel.archived is not None,
        # Archived with a notification's Not mine: Undo brings it back.
        "not_mine": parcel.not_mine,
        "origins": splittable_origins(parcel),
        "shipment_group": shipment,
        "name": state.name,
        # A box with several orders is named by them (#48).
        "carried_orders": state.carried_orders,
        # The packages it may be in, that day, and what their rows call it (#46).
        "rides_with": list(rides_with),
        "order_label": order_label(parcel) if rides_with else None,
        "eta_source": state.eta_source.value if state.eta_source else None,
        "senders": parcel_senders(parcel),
        "ordered_at": dt_to_str(ordered_at(parcel)),
        "shipped_at": dt_to_str(shipped_at(parcel)),
        "amazon_tracking": _amazon_tracking(parcel),
        # A shop shipped it without a tracking number. The link to the shop's
        # order page, to find the number on, is only for its owners.
        "awaiting_number": awaiting,
        "order_link": (
            parcel_order_link(parcel) if awaiting and viewer.owns(parcel) else None
        ),
        "attention": [
            concern_json(concern)
            for concern in attention
            if not restricted or concern.reason in _PUBLIC_REASONS
        ],
        "estimate": estimate_json(estimate) if estimate and not restricted else None,
        # How long it can still be returned (see return_window.py).
        "return_window": (
            return_window_json(return_window)
            if return_window and not restricted
            else None
        ),
        "return_reminder": return_reminder and not restricted,
        # When Home Assistant last noted something at the door for it (see
        # doorstep.py): its timeline has the notes.
        "home_event_at": (
            dt_to_str(parcel.home_events[-1].at)
            if parcel.home_events and not restricted
            else None
        ),
        "restricted": restricted,
    }
    if translated and not restricted:
        result["translated"] = translated
    # Who it's for, a person; and whom to ask about, to those who may answer.
    if state.recipient and not restricted:
        result["recipient"] = state.recipient
        result["recipient_automatic"] = state.recipient_automatic
        result["recipient_answerable"] = viewer.may_answer(parcel)
    if state.recipient_question and viewer.may_answer(parcel):
        result["recipient_question"] = state.recipient_question
    if restricted:
        result.update(
            merchant=None,
            seller=None,
            carrier=None,
            carrier_name=None,
            tracking_number=None,
            tracking_url=None,
            manage_url=None,
            live_url=None,
            order_links=[],
            not_mine=False,
            pickup_point=None,
            pickup_code=None,
            has_code=False,
            available_from=None,
            collect_by=None,
            collect_by_typical=False,
            collect_soon=False,
            pickup_map_url=None,
            bring_id=False,
            customs=None,
            pay_url=None,
            left_at=None,
            order_numbers=[],
            references=[],
            items=[],
            source="parser",
            ai=False,
            ai_filled=False,
            auto_merged=None,
            hand_merged=None,
            inferred=False,
            inferred_reason=None,
            delivered_by_hand=False,
            delivered_by_shop=None,
            origins=[],
            shipment_group=None,
            name=None,
            carried_orders=0,
            rides_with=[],
            order_label=None,
            eta_source=None,
            senders=[],
            ordered_at=None,
            shipped_at=None,
            amazon_tracking=None,
            awaiting_number=False,
            order_link=None,
        )
    return result


def concern_json(concern: Concern) -> dict[str, Any]:
    """Return why a parcel needs attention, as the page shows it."""
    return {
        "reason": concern.reason,
        "expected": concern.expected.isoformat() if concern.expected else None,
        "since": concern.since,
        "days": concern.days,
        "last_news": dt_to_str(concern.last_news),
        "window_start": time_to_str(concern.window_start),
        "window_end": time_to_str(concern.window_end),
        "at": dt_to_str(concern.at),
    }


def estimate_json(estimate: Estimate) -> dict[str, Any]:
    """Return an estimated delivery and its reasons, as the page shows them."""
    return {
        "start": estimate.start.isoformat(),
        "end": estimate.end.isoformat(),
        "low": estimate.low,
        "high": estimate.high,
        "samples": estimate.samples,
        "basis": estimate.basis,
        "scope": estimate.scope,
    }


# How a parcel's list of senders names where its news came from.
_SENDER_SOURCES: dict[Source, str] = {
    Source.PARSER: "email",
    Source.AI: "email",
    Source.SEVENTEENTRACK: "seventeentrack",
    Source.PARCELAPP: "parcelapp",
}


def parcel_senders(parcel: Parcel) -> list[dict[str, Any]]:
    """Return who told about a parcel, in the order they first did.

    Each e-mail counts once, with or without the local AI's reading of it;
    the user's edits don't count. ``carrier`` is True for a carrier's own
    e-mails.
    """
    senders: dict[tuple[str, str], dict[str, Any]] = {}
    seen: dict[tuple[str, str], set[str]] = defaultdict(set)
    for origin in sorted(parcel.origins.values(), key=lambda o: (o.time, o.id)):
        source = _SENDER_SOURCES.get(origin.source)
        if source is None:
            continue
        known = lookup(origin.label) if source == "email" and origin.label else None
        name = known.name if known else origin.label
        group = (source, name)
        seen[group].add(origin.message or origin.id)
        senders.setdefault(
            group,
            {
                "name": name,
                "source": source,
                "carrier": known is not None and known.kind == "carrier",
            },
        )["count"] = len(seen[group])
    return list(senders.values())


def return_json(
    entry: ReturnEntry, viewer: Viewer, linked: Iterable[Parcel]
) -> dict[str, Any]:
    """Return a customer return as the page shows it.

    ``linked`` are the parcels of its orders. Someone who may not see the
    return only gets its day and whether it's done. That depends on the day,
    so the page works it out: picked up once its day is over or when marked
    so (``picked_up``), or received.
    """
    parcels = list(linked)
    pickup = entry.pickup
    carrier, number = entry.carrier, entry.tracking_number
    restricted = not viewer.can_see_return(entry, parcels)
    origins = sorted(entry.origins.values(), key=lambda o: (o.time, o.message))
    result: dict[str, Any] = {
        "id": entry.id,
        "merchant": entry.merchant,
        "carrier": carrier,
        "carrier_name": CARRIER_NAMES.get(carrier, carrier) if carrier else None,
        "tracking_number": number,
        "tracking_url": (
            carrier_links(carrier, number, tracking_url(carrier, number)).tracking
            if number
            else None
        ),
        "day": entry.day.isoformat(),
        "pickup": pickup[0].isoformat() if pickup else None,
        "pickup_rule": pickup[1].value if pickup else None,
        "started": dt_to_str(entry.started),
        "received": entry.received,
        "picked_up": dt_to_str(entry.picked_up),
        "order_numbers": list(entry.order_numbers),
        "items": list(entry.items),
        "parcel_ids": [parcel.id for parcel in parcels if viewer.can_see(parcel)],
        "emails": [
            {
                "time": dt_to_str(origin.time),
                "label": origin.label,
                "source": origin.source.value,
            }
            for origin in origins
        ],
        "private": entry.private or any(parcel.private for parcel in parcels),
        "owners": list(entry.owners),
        "archived": entry.archived is not None,
        "restricted": restricted,
    }
    if restricted:
        result.update(
            merchant=None,
            carrier=None,
            carrier_name=None,
            tracking_number=None,
            tracking_url=None,
            order_numbers=[],
            items=[],
            parcel_ids=[],
            emails=[],
        )
    return result


def mailbox_owner(hass: HomeAssistant, item: ReviewItem) -> str | None:
    """Return whose mailbox an e-mail came from."""
    if item.owner and (state := hass.states.get(item.owner)) is not None:
        return state.name
    if item.mailbox and (entry := hass.config_entries.async_get_entry(item.mailbox)):
        return entry.title
    return None


def review_json(
    hass: HomeAssistant, item: ReviewItem, trusted: Collection[str] = ()
) -> dict[str, Any]:
    """Return an e-mail under "Needs review".

    ``trusted`` holds the trusted sender domains: an e-mail from one of them
    that failed the sender checks is marked, since trusting can't help it.
    """
    return {
        "id": item.id,
        "created": dt_to_str(item.created),
        "received": dt_to_str(item.received),
        "sender": item.sender,
        "sender_domain": item.sender_domain,
        "sender_org": organizational_domain(item.sender_domain),
        "subject": item.subject,
        "mailbox_owner": mailbox_owner(hass, item),
        "reason": item.reason,
        "authenticated": item.authenticated,
        "trusted_sender": not item.authenticated
        and organizational_domain(item.sender_domain) in trusted,
        "known_sender": item.known_sender,
        # Neither trusted nor ignored: anyone can write from there.
        "free_mail": is_free_mail(item.sender_domain),
        "checks": item.checks,
        "fill": item.fill,
        "errors": list(item.errors),
        "notes": list(item.notes),
        "source": "ai" if item.source.value == "ai" else "parser",
        "suggestion": item.suggestion.as_dict() if item.suggestion else None,
    }


def filtered_json(item: FilteredItem) -> dict[str, Any]:
    """Return an e-mail that was filtered as not about a parcel."""
    return {
        "id": item.id,
        "created": dt_to_str(item.created),
        "received": dt_to_str(item.received),
        "sender": item.sender,
        "sender_domain": item.sender_domain,
        "subject": item.subject,
        # Removed from Parcels by an administrator, rather than filtered.
        "removed": item.removed,
    }


def suggestion_json(
    engine: ParcelsEngine, item: MergeSuggestion, viewer: Viewer
) -> dict[str, Any] | None:
    """Return a merge suggestion with its parcels, or None to leave it out.

    The parcels are included because they may be archived. Only the
    candidates the user may decide about are, see ``Viewer.may_decide``.
    """
    parcels = engine.data.parcels
    target = parcels.get(item.parcel_id)
    if target is None or not viewer.can_see(target):
        return None
    candidates = [
        parcels[parcel_id]
        for parcel_id in item.candidates
        if parcel_id in parcels and viewer.may_decide(target, parcels[parcel_id])
    ]
    if not candidates:
        return None
    return {
        "id": item.id,
        "reason": item.reason,
        "merchant": item.merchant,
        "day": item.day.isoformat() if item.day else None,
        "parcel": parcel_json(target, viewer),
        "candidates": [parcel_json(parcel, viewer) for parcel in candidates],
    }


def settings_json(engine: ParcelsEngine, viewer: Viewer) -> dict[str, Any]:
    """Return the settings the page needs.

    Only administrators see the review lists, so only they get the AI queue.
    """
    options = engine.options
    ai_queue = engine.ai.queue_size if viewer.is_admin and engine.ai_active else 0
    return {
        "user_is_admin": viewer.is_admin,
        "ai_enabled": engine.ai_active,
        "ai_mode": engine.ai_mode.value,
        "ai_queue": ai_queue,
        "ai_queue_seconds": engine.ai.wait_seconds() if ai_queue else None,
        "dashboard_url": str(options.get(CONF_DASHBOARD_PATH) or ""),
        "seventeentrack": bool(
            options.get(CONF_SEVENTEENTRACK)
            and engine.tracker is not None
            and engine.tracker.available
        ),
        "time_zone": engine.hass.config.time_zone,
        "today": dt_util.now().date().isoformat(),
    }


def unread_emails_json(engine: ParcelsEngine, viewer: Viewer) -> dict[str, Any]:
    """Return how many e-mails Parcels gave up on reading, and from whom.

    The senders are registrable domains, newest first. `unnamed` counts the
    e-mails whose sender isn't known, as their headers never downloaded.
    Only administrators see the review lists, so only they get them.
    """
    records = engine.gave_up_emails() if viewer.is_admin else []
    senders: list[str] = []
    unnamed = 0
    for record in records:
        domain = organizational_domain(record.sender_domain)
        if not domain:
            unnamed += 1
        elif domain not in senders:
            senders.append(domain)
    newest = records[0] if records else None
    return {
        "count": len(records),
        "senders": senders[:UNREAD_SENDERS],
        "unnamed": unnamed,
        "newest": dt_to_str(newest.received or newest.seen) if newest else None,
    }


def _newest_first[T: (ReviewItem, FilteredItem)](items: list[T]) -> list[T]:
    return sorted(
        items, key=lambda item: (item.received or item.created, item.id), reverse=True
    )


@one_day()
def snapshot(engine: ParcelsEngine, viewer: Viewer) -> dict[str, Any]:
    """Return everything the page shows."""
    data = engine.data
    hass = engine.hass
    review: list[dict[str, Any]] = []
    filtered: list[dict[str, Any]] = []
    ignored: list[dict[str, Any]] = []
    suggestions = [
        found
        for item in engine.suggestions
        if (found := suggestion_json(engine, item, viewer)) is not None
    ]
    if viewer.is_admin:
        ignored = [
            {"domain": prefs.domain, "updated": dt_to_str(prefs.updated)}
            for prefs in sorted(data.senders.values(), key=lambda p: p.domain)
            if prefs.ignored
        ]
        trusted = frozenset(data.trusted_domains())
        review = [
            review_json(hass, item, trusted)
            for item in _newest_first(list(data.review.values()))
        ]
        filtered = [
            filtered_json(item) for item in _newest_first(list(data.filtered.values()))
        ]
    visible = [parcel for parcel in data.parcels.values() if viewer.can_see(parcel)]
    groups = shipment_groups(visible)
    index = order_index(data)
    now = dt_util.utcnow()
    today = local_date(now)
    estimator = Estimator(data.parcels.values(), engine.workdays)
    rides = week_rides(data, visible, today)
    return {
        "parcels": [
            parcel_json(
                parcel,
                viewer,
                shipment=groups.get(parcel.id),
                code=not parcel.state.terminal,
                attention=concerns(parcel, now, engine.workdays),
                estimate=estimator.estimate(parcel, today),
                return_window=open_return_window(parcel, today, data),
                return_reminder=has_return_reminder(data, parcel),
                workdays=engine.workdays,
                translated=engine.translator.translated(parcel),
                rides_with=rides.with_(parcel.id),
            )
            for parcel in data.parcels.values()
        ],
        "returns": [
            return_json(entry, viewer, linked_parcels(entry, index))
            for entry in data.returns.values()
        ],
        "review": review,
        "merge_suggestions": suggestions,
        "filtered": filtered,
        "ignored_senders": ignored,
        "unread_emails": unread_emails_json(engine, viewer),
        "settings": settings_json(engine, viewer),
    }


def _timeline_source(entry: TimelineEntry) -> str:
    """Return where a timeline entry comes from, as the page names it.

    An inferred delivery comes from another delivery ("inferred"), from a
    return of the parcel's order ("inferred_return"), from another package
    of its shipment ("inferred_shipment"), or from three weeks without news
    ("quiet").
    """
    if not entry.inferred:
        return entry.source.value
    return _INFERRED_SOURCES[inference_reason(entry.kind, entry.label)]


# 17TRACK and the Parcel app, each following a number of the shipment.
_TRACKERS = frozenset({Source.SEVENTEENTRACK, Source.PARCELAPP})


def _timeline_rows(
    entries: Iterable[TimelineEntry], translator: Translator | None = None
) -> list[dict[str, Any]]:
    """Return a parcel's accepted timeline entries as the page shows them.

    A tracker's text the AI translated comes as "translated" too, the
    original staying "label" (see :mod:`.translate`). Each row shows once. After a merge, the trackers' origins of one
    shipment, such as one for each of its numbers, give every scan twice: a
    row with the same time, status and label as an earlier one, from the
    same source or both from 17TRACK or the Parcel app, is left out.
    """
    rows: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()
    for entry in entries:
        if not entry.accepted:
            continue
        row = {
            "time": dt_to_str(entry.time),
            "status": (
                entry.status.value
                if entry.status is not None
                else entry.kind.value
                if entry.kind is not None
                else "updated"
            ),
            "source": _timeline_source(entry),
            "label": "" if entry.inferred else entry.label or "",
            "undated": entry.undated,
            "timeless": entry.timeless,
        }
        tracker = not entry.inferred and entry.source in _TRACKERS
        key = (
            entry.time,
            row["status"],
            row["label"].strip(),
            entry.undated,
            entry.timeless,
            "tracker" if tracker else row["source"],
        )
        if key not in seen:
            seen.add(key)
            if (
                tracker
                and translator is not None
                and (text := translator.translation(row["label"]))
            ):
                row["translated"] = text
            rows.append(row)
    return rows


def _home_row(event: HomeEvent) -> dict[str, Any]:
    """Return a note of what Home Assistant saw at the door, as a timeline row."""
    return {
        "time": dt_to_str(event.at),
        "status": "home",
        "home": event.kind,
        "source": "home",
        "label": "",
        "undated": False,
        "timeless": False,
    }


def _with_home_rows(
    rows: list[dict[str, Any]], notes: Iterable[HomeEvent]
) -> list[dict[str, Any]]:
    """Return the timeline rows with the parcel's notes among them, by time.

    A note comes before the news of its own time, as a ring before the
    delivery it was.
    """
    pending = sorted(notes, key=lambda note: note.at)
    merged: list[dict[str, Any]] = []
    for row in rows:
        moment = dt_from_str(row["time"])
        while pending and moment is not None and pending[0].at <= moment:
            merged.append(_home_row(pending.pop(0)))
        merged.append(row)
    merged.extend(_home_row(note) for note in pending)
    return merged


def details(engine: ParcelsEngine, parcel: Parcel, viewer: Viewer) -> dict[str, Any]:
    """Return a parcel with its timeline, orders and origins.

    "merged_items_differ" says that the e-mails an automatic merge joined
    list other items than the rest of the parcel's e-mails.
    "contradicted" lists the parcels the viewer may see that Amazon's
    tracking rules out as the same package: one is an Amazon shipment and
    the other a carrier's package delivered at another time. "elsewhere"
    lists the others its tracking points away from: the packages that don't
    repeat a shipment's times when some do, or the shipments whose times
    some other package repeats. Callers check ``viewer.can_see`` first.
    """
    data = engine.data
    timeline = _with_home_rows(
        _timeline_rows(parcel.state.timeline, engine.translator), parcel.home_events
    )
    # A carrier's number given as the order is a reference (#54).
    references = {plain_number(number) for number in parcel.state.order_references}
    orders = []
    for key in sorted(parcel_order_keys(parcel)):
        if (order := data.orders.get(key)) is None or plain_number(
            order.number
        ) in references:
            continue
        orders.append(
            {
                "id": key,
                "merchant": order.merchant,
                "number": order.number,
                "placed_at": dt_to_str(order.placed_at),
                "parcel_ids": [
                    other.id
                    for other in order_parcels(data, key)
                    if viewer.can_see(other)
                ],
            }
        )
    visible = [other for other in data.parcels.values() if viewer.can_see(other)]
    groups = shipment_groups(visible)
    contradicted = sorted(
        other.id
        for other in data.parcels.values()
        if other.id != parcel.id
        and viewer.can_see(other)
        and amazon_disagree(parcel, other)
    )
    now = dt_util.utcnow()
    return {
        "parcel": parcel_json(
            parcel,
            viewer,
            shipment=groups.get(parcel.id),
            code=True,
            attention=concerns(parcel, now, engine.workdays),
            estimate=Estimator(data.parcels.values(), engine.workdays).estimate(
                parcel, local_date(now)
            ),
            return_window=open_return_window(parcel, local_date(now), data),
            return_reminder=has_return_reminder(data, parcel),
            workdays=engine.workdays,
            rides_with=week_rides(data, visible, local_date(now)).with_(parcel.id),
        ),
        "timeline": timeline,
        "orders": orders,
        "origins": origin_rows(engine, parcel, viewer),
        "merged_items_differ": _merged_items_differ(engine, parcel),
        "contradicted": contradicted,
        "elsewhere": sorted(
            amazon_elsewhere(data, parcel, viewer.can_see).difference(
                contradicted, (parcel.id,)
            )
        ),
    }


def _parts(parts: Iterable[set[str]]) -> list[list[str]]:
    """Return what each Undo of one part takes out, as origin IDs (#51)."""
    return [sorted(part) for part in parts]


def _merged_items_differ(engine: ParcelsEngine, parcel: Parcel) -> bool:
    """Return True when an automatic merge's e-mails list other items.

    What the local AI filled in for an e-mail goes with that e-mail. Only
    what the automatic merge joined counts: not the parcels the user merged
    in by hand, unless it joined one of those (#49 review 5).
    """
    if (flag := parcel.auto_merged) is None:
        return False
    merged = flag.all_origins
    parts = _email_parts(parcel)
    by_hand = hand_parts(parcel)
    # The parcel merged in by hand that the automatic merge joined, if any.
    within = next((part for part in by_hand if part & merged), None)
    joined: list[str] = []
    rest: list[str] = []
    for origin_id, origin in parcel.origins.items():
        ids = {origin_id, parts.get(origin_id, origin_id)}
        if ids & merged:
            joined.extend(origin.items)
        elif within is not None:
            if ids & within:
                rest.extend(origin.items)
        elif not any(ids & part for part in by_hand):
            rest.extend(origin.items)
    return items_differ(joined, rest, engine.data.parcels.values())


def _origin_news(
    parcel: Parcel, origin_id: str
) -> tuple[ParcelEvent | None, ParcelEvent | None]:
    """Return an origin's latest news and its latest delivery estimate.

    Inferred events aren't the origin's news. Of events at the same time,
    the later one in the list counts.
    """
    said = estimate = None
    events = (e for e in parcel.events if e.origin == origin_id and not e.inferred)
    for event in sorted(events, key=lambda e: e.time):
        if event.status is not None or event.kind is not None:
            said = event
        if event.eta is not None or event.clears_eta:
            estimate = event
    return said, estimate


def _shipment_numbers(
    engine: ParcelsEngine, parcel: Parcel, viewer: Viewer
) -> dict[str, list[int]]:
    """Number the Amazon shipments of each of a parcel's orders: [1, 2], [2, 2]…

    An order sent in several shipments numbers them by when each was first
    seen, across the parcel and the other parcels of the order the viewer
    may see. An order sent in one isn't numbered, and neither are the
    shipments of different orders, as a carrier's box holds (#49). A
    shipment whose e-mails name no order belongs to its parcel's, when it
    has only one.
    """
    keys = parcel_order_keys(parcel)
    parcels = {parcel.id: parcel}
    for key in keys:
        parcels |= {
            other.id: other
            for other in order_parcels(engine.data, key)
            if viewer.can_see(other)
        }
    first: dict[str, datetime] = {}
    orders: dict[str, set[str]] = defaultdict(set)
    for each in parcels.values():
        own = parcel_order_keys(each)
        for origin in each.origins.values():
            shipment = origin.amazon_shipment_id
            if not shipment:
                continue
            if shipment not in first or origin.time < first[shipment]:
                first[shipment] = origin.time
            named = origin_order_keys(origin, each.state.merchant)
            orders[shipment] |= named or (own if len(own) == 1 else set())
    numbers: dict[str, list[int]] = {}
    for key in sorted(keys):
        ordered = sorted(
            (shipment for shipment in first if key in orders[shipment]),
            key=lambda shipment: (first[shipment], shipment),
        )
        if len(ordered) < 2:
            continue
        for number, shipment in enumerate(ordered, start=1):
            numbers.setdefault(shipment, [number, len(ordered)])
    return numbers


def _sender_name(origin: Origin) -> str | None:
    """Return the name of an e-mail's sender, when Parcels knows it."""
    if origin.message is None or not origin.label:
        return None
    sender = lookup(origin.label)
    return sender.name if sender else None


def _email_parts(parcel: Parcel) -> dict[str, str]:
    """Map each AI fill of a parcel to its e-mail's parser origin, if here.

    Both come from one e-mail, so they're shown and moved together.
    """
    parsed: dict[str, str] = {}
    for origin_id in sorted(parcel.origins):
        origin = parcel.origins[origin_id]
        if origin.message is not None and not origin_id.endswith(FILL_ORIGIN_SUFFIX):
            parsed.setdefault(origin.message, origin_id)
    return {
        origin_id: parsed[origin.message]
        for origin_id, origin in parcel.origins.items()
        if origin_id.endswith(FILL_ORIGIN_SUFFIX)
        and origin.message is not None
        and origin.message in parsed
    }


def _email_url(engine: ParcelsEngine, origin: Origin, viewer: Viewer) -> str | None:
    """Return a link to an origin's e-mail in a mailbox the viewer owns, or None.

    A mailbox without an owner is the administrators' (see the module's
    description).
    """
    if origin.message is None:
        return None
    record = engine.data.messages.get(origin.message)
    if record is None:
        return None
    for entry_id, message_id in sorted(record.refs.items()):
        entry = engine.hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN:
            continue
        owner = entry.options.get(CONF_OWNER)
        if not (owner in viewer.persons if owner else viewer.is_admin):
            continue
        address = entry.data.get(CONF_ADDRESS) or entry.unique_id
        if url := email_url(entry.data.get(CONF_PROVIDER), address, message_id):
            return url
    return None


def origin_rows(
    engine: ParcelsEngine, parcel: Parcel, viewer: Viewer
) -> list[dict[str, Any]]:
    """Return what each e-mail and source of a parcel said and added.

    Oldest first, the user's edits included. Only what's stored is shown:
    never a subject, a body, a pickup code or an Amazon shipment ID. A row
    tells whether it can be moved to a new parcel ("split_blocked" says why
    not) and whether it's an e-mail, which can be removed from Parcels.
    What the local AI filled in for an e-mail is "part_of" that e-mail's
    row: the two move together. A carrier's e-mail naming who sent the
    package, when that isn't the parcel's shop (the shop's agent), says
    it's "sent_by" them. A number a carrier's e-mail gives as the order that
    the parcel shows as a reference is the row's reference (#54).
    """
    edits = manual_origin_id(parcel.id)
    shipments = _shipment_numbers(engine, parcel, viewer)
    # A carrier's number given as the order is a reference (#54).
    moved = {plain_number(number) for number in parcel.state.order_references}
    parts = _email_parts(parcel)
    shop = merchant_key(parcel.state.merchant)
    groups: dict[str, set[str]] = defaultdict(set)
    for origin_id in parcel.origins:
        lead = parts.get(origin_id, origin_id)
        groups[lead].add(origin_id)
    rows = []
    for origin in sorted(parcel.origins.values(), key=lambda o: (o.time, o.id)):
        lead = parts.get(origin.id, origin.id)
        said, estimate = _origin_news(parcel, origin.id)
        eta = estimate.eta if estimate else None
        carrier = origin.carrier or None
        shipment = origin.amazon_shipment_id
        orders = [n for n in origin.order_numbers if plain_number(n) not in moved]
        reference = origin.reference or next(
            (n for n in origin.order_numbers if plain_number(n) in moved), None
        )
        rows.append(
            {
                "id": origin.id,
                "source": origin.source.value,
                "label": origin.label,
                "sender_name": _sender_name(origin),
                "name": origin.name or None,
                "time": dt_to_str(origin.time),
                "status": said.status.value if said and said.status else None,
                "kind": said.kind.value if said and said.kind else None,
                "event_time": dt_to_str(said.time) if said else None,
                "undated": said.undated if said else False,
                "timeless": said.timeless if said else False,
                "dayless": said.dayless if said else False,
                "eta_start": eta.start.isoformat() if eta else None,
                "eta_end": eta.end.isoformat() if eta else None,
                "window_start": time_to_str(eta.window_start) if eta else None,
                "window_end": time_to_str(eta.window_end) if eta else None,
                "carrier": carrier,
                "carrier_name": CARRIER_NAMES.get(carrier, carrier)
                if carrier
                else None,
                "tracking_number": origin.tracking_number or None,
                "reference": reference or None,
                "merchant": origin.merchant or None,
                "sent_by": origin.merchant
                if origin.merchant
                and is_carrier_mail(origin)
                and merchant_key(origin.merchant) != shop
                else None,
                "seller": origin.seller or None,
                "order_numbers": orders,
                "items": list(origin.items),
                "pickup_point": strip_codes(origin.pickup_point),
                "shipment": shipments.get(shipment) if shipment else None,
                "email": origin.message is not None,
                # The e-mail in its mailbox, for the mailbox's owner.
                "email_url": _email_url(engine, origin, viewer),
                "edits": origin.id == edits,
                "part_of": parts.get(origin.id),
                "split_blocked": (
                    None if origin.id == edits else split_problem(parcel, groups[lead])
                ),
            }
        )
    return rows
