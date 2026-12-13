"""The community parcel contract, for the cards that read it (#18).

The ha-parcel-integrations organisation's parcel contract
(parcel-card-shape.md: ``.github:PARCEL_CONTRACT.md``, the public
``docs/contract.md`` and ``ha-carrier-template:tests/test_contract.py``):
sensors whose state is a count and whose ``parcels`` attribute lists the
parcels, each with the same 18 keys in the same order. HA Parcel Card
(``type: custom``), Package Tracker Card, Paket Card and HausPanel read it
without checking the integration.

The lists, by the sensors' translation keys:

- ``incoming_parcels``: every parcel on its way or waiting, in any status;
- ``delivered_parcels``: delivered in the last 7 days, newest first;
- ``awaiting_pickup``: waiting at a pickup point;
- ``en_route_to_pickup_point``: on its way to a pickup point.

Each sensor's state counts its parcels; its ``parcels`` attribute holds at
most ``MAX_LISTED`` of them, the soonest first, or the newest delivered.

Entity attributes are visible to every Home Assistant user, and can't follow
the page's per-person visibility: private parcels, archived ones, those
someone said weren't for the home and cancelled orders are left out. No PIN
or pickup code ever; item names only with the hub option that shows them on
the lock screen; only an allowlisted tracking link, never a payment link.

Parcels' statuses map onto the contract's 8:

- ordered: registered; shipped and in transit: in_transit;
- out for delivery: out_for_delivery;
- ready for pickup, or after a missed delivery taken to a point without a
  next attempt: at_pickup_point, as the page shows it waiting there;
- a missed delivery otherwise, a problem, a customs hold: problem; a hold
  whose notice says it was paid, or that nothing was due: in_transit, since
  only the carrier's next news moves it on;
- returned: returning, for 7 days, as a delivery stays in its list;
- delivered: delivered.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from typing import Any, Final

from homeassistant.util import dt as dt_util

from .const import ParcelStatus
from .customs import asks_payment, pay_by
from .links import allowed, carrier_links
from .models import Parcel, ParcelState, local_date, shown_items
from .notifier import amount_text, customs_state_text
from .pickups import WorkingDaysLike, last_day, waiting
from .summary import STATUS_LABELS, carrier_label, day_text

S = ParcelStatus

# Every key, always present, in the contract's order.
KEYS: Final = (
    "carrier",
    "barcode",
    "sender",
    "receiver",
    "contents",
    "status",
    "raw_status",
    "delivered",
    "delivered_at",
    "planned_from",
    "planned_to",
    "pickup",
    "pickup_point",
    "url",
    "weight",
    "dimensions",
    "history",
    "raw",
)

REGISTERED: Final = "registered"
IN_TRANSIT: Final = "in_transit"
OUT_FOR_DELIVERY: Final = "out_for_delivery"
AT_PICKUP_POINT: Final = "at_pickup_point"
DELIVERED: Final = "delivered"
RETURNING: Final = "returning"
PROBLEM: Final = "problem"
UNKNOWN: Final = "unknown"
STATUSES: Final = (
    REGISTERED,
    IN_TRANSIT,
    OUT_FOR_DELIVERY,
    AT_PICKUP_POINT,
    DELIVERED,
    RETURNING,
    PROBLEM,
    UNKNOWN,
)

INCOMING: Final = "incoming_parcels"
DELIVERED_LIST: Final = "delivered_parcels"
AWAITING_PICKUP: Final = "awaiting_pickup"
EN_ROUTE: Final = "en_route_to_pickup_point"
LISTS: Final = (INCOMING, DELIVERED_LIST, AWAITING_PICKUP, EN_ROUTE)
# How many parcels each list's attribute holds, the soonest or the newest
# first: every open dashboard gets the whole attribute on each change, and
# 150 parcels made 66 KB. The sensor's state counts them all.
MAX_LISTED: Final[dict[str, int]] = {
    INCOMING: 50,
    DELIVERED_LIST: 30,
    AWAITING_PICKUP: 50,
    EN_ROUTE: 50,
}

# The contract's default: a delivered parcel stays listed 7 days.
KEPT_DAYS: Final = 7
MAX_CONTENTS: Final = 120
SEP: Final = " \u00b7 "
_NO_WINDOW: Final = frozenset({AT_PICKUP_POINT, RETURNING, DELIVERED})
_DAY_START: Final = time(0, 0)
_DAY_END: Final = time(23, 59, 59)


def status(state: ParcelState) -> str:
    """Return a parcel's status as the contract names it."""
    current = state.status
    if current is S.DELIVERED:
        return DELIVERED
    if current is S.RETURNED:
        return RETURNING
    if waiting(state):
        return AT_PICKUP_POINT
    if current is S.OUT_FOR_DELIVERY:
        return OUT_FOR_DELIVERY
    if current in (S.SHIPPED, S.IN_TRANSIT):
        return IN_TRANSIT
    if current is S.ORDERED:
        return REGISTERED
    if current is S.EXCEPTION and state.customs is not None and state.customs.settled:
        return IN_TRANSIT
    if current in (S.ATTEMPTED, S.EXCEPTION):
        return PROBLEM
    return UNKNOWN


def raw_status(state: ParcelState, today: date, workdays: WorkingDaysLike) -> str:
    """Return Parcels' own words for a parcel's status.

    "Pay customs by Fri 1 Jan (typical) · €6.75", "Customs paid", "Ready
    for pickup · collect by tomorrow"; a typical day says so.
    """
    customs = state.customs
    if asks_payment(state):
        text = "Pay customs"
        if (due := pay_by(state)) is not None:
            text += f" by {day_text(due.day, today)}"
            if due.typical:
                text += " (typical)"
        if customs is not None and (
            amount := amount_text(customs.amount, customs.currency)
        ):
            text += f"{SEP}{amount}"
        return text
    if state.status is S.EXCEPTION and customs is not None:
        return customs_state_text(customs)
    text = STATUS_LABELS[state.status]
    if waiting(state) and (last := last_day(state, workdays)) is not None:
        text += f"{SEP}collect by {day_text(last.day, today)}"
        if last.typical:
            text += " (typical)"
    return text


def _clean(value: str | None) -> str | None:
    text = " ".join((value or "").split())
    return text or None


def _point(value: str | None) -> str | None:
    """Return a pickup point's name, without its address (codes are gone)."""
    return _clean((value or "").split(",", 1)[0])


def _at(day: date, moment: time) -> datetime:
    return datetime.combine(day, moment, tzinfo=dt_util.get_default_time_zone())


def planned(
    state: ParcelState, current: str
) -> tuple[datetime | None, datetime | None]:
    """Return when a parcel is expected, as the contract's window.

    A window on its day; a day, from its start to 23:59:59; days, from the
    first's start to the last's end; a next attempt, its day. None once it
    waits at a point, goes back or was delivered.
    """
    if current in _NO_WINDOW:
        return None, None
    if state.status is S.ATTEMPTED and state.next_attempt is not None:
        return _at(state.next_attempt, _DAY_START), _at(state.next_attempt, _DAY_END)
    eta = state.eta
    if eta is None:
        return None, None
    if eta.start != eta.end:
        return _at(eta.start, _DAY_START), _at(eta.end, _DAY_END)
    start = _at(eta.start, eta.window_start or _DAY_START)
    end = _at(eta.end, eta.window_end or _DAY_END)
    if end < start:
        end = _at(eta.end, _DAY_END)
    return start, end


def _pickup(state: ParcelState) -> bool:
    """Return True when its route ends at a pickup point, also once collected."""
    if state.status is S.ATTEMPTED:
        return waiting(state)
    return state.status is S.READY_FOR_PICKUP or bool(state.pickup_point)


def _contents(parcel: Parcel) -> str | None:
    """Return the items, "A; B", cut at 120 characters."""
    text = _clean("; ".join(shown_items(parcel)))
    return text[:MAX_CONTENTS].rstrip() if text else None


def _iso(moment: datetime | None) -> str | None:
    return dt_util.as_local(moment).isoformat() if moment is not None else None


def parcel_dict(
    parcel: Parcel, *, items: bool, today: date, workdays: WorkingDaysLike
) -> dict[str, Any]:
    """Return a parcel in the contract's shape: its 18 keys, in order."""
    state = parcel.state
    current = status(state)
    delivered = current == DELIVERED
    start, end = planned(state, current)
    pickup = _pickup(state)
    url = carrier_links(
        state.carrier, state.tracking_number, state.tracking_url
    ).tracking
    return {
        "carrier": carrier_label(state),
        "barcode": state.tracking_number
        or next(iter(state.order_numbers), None)
        or parcel.id,
        "sender": _clean(state.merchant),
        "receiver": None,
        "contents": _contents(parcel) if items else None,
        "status": current,
        "raw_status": raw_status(state, today, workdays),
        "delivered": delivered,
        "delivered_at": _iso(state.delivered_at or state.status_time)
        if delivered
        else None,
        "planned_from": _iso(start),
        "planned_to": _iso(end),
        "pickup": pickup,
        "pickup_point": _point(state.pickup_point) if pickup else None,
        "url": url if allowed(url) else None,
        "weight": None,
        "dimensions": None,
        "history": None,
        "raw": {},
    }


def _shown(parcel: Parcel, today: date) -> bool:
    """Return True for a parcel the lists may show (see the module)."""
    state = parcel.state
    if parcel.private or parcel.archived is not None or parcel.not_mine:
        return False
    if state.status is S.DELIVERED:
        when = state.delivered_at or state.status_time
    elif state.status is S.RETURNED:
        when = state.status_time
    else:
        return state.status is not S.CANCELLED
    return when is not None and local_date(when) > today - timedelta(days=KEPT_DAYS)


def _when(data: dict[str, Any], key: str) -> datetime | None:
    value = data[key]
    return dt_util.parse_datetime(value) if value else None


def lists(
    parcels: Iterable[Parcel],
    *,
    items: bool,
    now: datetime,
    workdays: WorkingDaysLike,
) -> dict[str, list[dict[str, Any]]]:
    """Return the four lists, by sensor (see the module).

    Parcels on their way by when they're expected, those without a day
    last; deliveries newest first.
    """
    today = local_date(now)
    found: dict[str, list[tuple[Parcel, dict[str, Any]]]] = {key: [] for key in LISTS}
    for parcel in parcels:
        if not _shown(parcel, today):
            continue
        data = parcel_dict(parcel, items=items, today=today, workdays=workdays)
        if data["delivered"]:
            found[DELIVERED_LIST].append((parcel, data))
            continue
        found[INCOMING].append((parcel, data))
        if data["status"] == AT_PICKUP_POINT:
            found[AWAITING_PICKUP].append((parcel, data))
        elif data["pickup"] and data["status"] != RETURNING:
            found[EN_ROUTE].append((parcel, data))

    def coming(entry: tuple[Parcel, dict[str, Any]]) -> tuple[bool, datetime, str]:
        parcel, data = entry
        when = _when(data, "planned_from")
        return when is None, when or datetime.max.replace(tzinfo=dt_util.UTC), parcel.id

    def delivered(entry: tuple[Parcel, dict[str, Any]]) -> tuple[bool, float, str]:
        parcel, data = entry
        when = _when(data, "delivered_at")
        return when is None, -(when.timestamp() if when else 0.0), parcel.id

    result: dict[str, list[dict[str, Any]]] = {}
    for key, entries in found.items():
        entries.sort(key=delivered if key == DELIVERED_LIST else coming)
        result[key] = [data for _parcel, data in entries]
    return result
