"""How long a delivered parcel can still be returned (see issue #2).

The last day to return a parcel counts from its delivery day:

- the shop's own e-mail decides when it says so: a last day ("Free
  returns until 30 December") or a number of days ("You have 30 days to
  return it"), read by :mod:`.parsers.return_window`;
- else a typical window for the shop, marked typical: 30 days at Amazon,
  14 days elsewhere, the EU's minimum for buying online. Leroy Merlin's
  counts from the purchase: 100 days, from the order's day, else from the
  day of the parcel's earliest e-mail or tracker news. Amazon's Christmas
  returns take what was ordered from 1 November to 25 December until 31
  January, or its 30 days when they end later; they need the order's day,
  as a later day standing for it could bring an older purchase into them:
  the parcel's own news, else what another package's e-mail told of the
  order, so the packages of one order agree (#47). No window ends before
  the EU's 14 days from the delivery. The shop's own terms win, but a
  number of days Amazon's e-mail names never ends its window before its
  typical one: its e-mails name the legal minimum too (#47). Parcels shows
  typical values, not advice;
- a Vinted purchase has no return window but a last day to report a
  problem with the item: 2 days after its delivery.

Only parcels delivered on a known day count, not deliveries Parcels only
inferred, and only those with a shop: a parcel known only by its carrier
may be no purchase. A window shows while it's open, until its last day.

A return reminder, which the user turns on for a parcel, is kept with the
engine data by the IDs of the parcel's e-mails (its origins), with when it
was turned on, so it stays with the parcel when it joins others.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Final

from .const import ParcelStatus
from .dedup import order_parcels, ordered_at, parcel_order_keys
from .models import (
    Parcel,
    ParcelsData,
    Source,
    dt_from_str,
    dt_to_str,
    local_date,
    merchant_key,
)

S = ParcelStatus

TYPICAL_DAYS: Final = 14
TYPICAL_DAYS_BY_SHOP: Final[dict[str, int]] = {"amazon": 30}
# Shops whose typical window counts from the purchase, not the delivery:
# Leroy Merlin takes returns "até 100 dias após a sua compra".
TYPICAL_DAYS_FROM_PURCHASE: Final[dict[str, int]] = {"leroymerlin": 100}
# Amazon's Christmas returns: bought from 1 November to 25 December, an item
# can be returned until 31 January, or for its usual days after its delivery
# when they end later. Some Amazon stores give longer in some years
# (Amazon.es in 2026: bought until 6 January, returned until 6 February),
# so the 31st, which they all give, is used for every store.
HOLIDAY_SHOPS: Final = frozenset({"amazon"})
HOLIDAY_FIRST: Final = (11, 1)
HOLIDAY_LAST: Final = (12, 25)
HOLIDAY_RETURN_BY: Final = (1, 31)
# A marketplace's days to report a problem with an item, from its delivery,
# and its name. Vinted is no parcel's shop (see derive_state): its e-mails,
# its sender or its own carrier tell the parcel was bought there.
REPORT_DAYS_BY_SHOP: Final[dict[str, int]] = {"vinted": 2}
MARKETPLACE_NAMES: Final[dict[str, str]] = {"vinted": "Vinted"}
REPORT_CARRIERS: Final[dict[str, str]] = {"vinted_go": "vinted"}
REMINDERS_KEY: Final = "return_reminders"
# The field of the update action that turns a parcel's reminder on or off.
RETURN_REMINDER: Final = "return_reminder"


@dataclass(frozen=True, slots=True)
class ReturnWindow:
    """The last day to return a delivered parcel, or to report a problem."""

    last_day: date
    # Not from the shop's e-mail: a typical window for the shop.
    typical: bool
    # A marketplace's last day to report a problem, not to return it.
    report: bool
    delivered: date
    # The marketplace's name, for a last day to report a problem.
    marketplace: str | None = None


def return_window(
    parcel: Parcel, data: ParcelsData | None = None
) -> ReturnWindow | None:
    """Return a delivered parcel's return window, open or not, or None.

    ``data`` tells the day of the parcel's order its own news don't.
    """
    state = parcel.state
    if (
        state.status is not S.DELIVERED
        or state.inferred
        or state.delivered_at is None
        or state.delivered_undated
    ):
        return None
    day = local_date(state.delivered_at)
    origins = sorted(parcel.origins.values(), key=lambda origin: origin.time)
    if until := next((o.return_by for o in reversed(origins) if o.return_by), None):
        return ReturnWindow(until, typical=False, report=False, delivered=day)
    shop = merchant_key(state.merchant) or _marketplace(parcel)
    if days := next((o.return_days for o in reversed(origins) if o.return_days), None):
        last = day + timedelta(days=days)
        if (
            shop in TYPICAL_DAYS_BY_SHOP
            and (typical := _typical_last_day(parcel, shop, day, data)) > last
        ):
            return ReturnWindow(typical, typical=True, report=False, delivered=day)
        return ReturnWindow(last, typical=False, report=False, delivered=day)
    if not shop:
        return None
    if (report := REPORT_DAYS_BY_SHOP.get(shop)) is not None:
        return ReturnWindow(
            day + timedelta(days=report),
            typical=True,
            report=True,
            delivered=day,
            marketplace=MARKETPLACE_NAMES.get(shop),
        )
    return ReturnWindow(
        _typical_last_day(parcel, shop, day, data),
        typical=True,
        report=False,
        delivered=day,
    )


def _order_day(parcel: Parcel, data: ParcelsData | None) -> datetime | None:
    """Return when a parcel's order was placed: its own news, else what the
    stored order or another package's news of the order tell (#47)."""
    if (ordered := ordered_at(parcel)) is not None or data is None:
        return ordered
    keys = parcel_order_keys(parcel)
    found = [
        order.placed_at
        for key in keys
        if (order := data.orders.get(key)) is not None and order.placed_at
    ]
    found.extend(
        when
        for key in keys
        for other in order_parcels(data, key)
        if other.id != parcel.id and (when := ordered_at(other)) is not None
    )
    return min(found, default=None)


def _typical_last_day(
    parcel: Parcel, shop: str, delivered: date, data: ParcelsData | None = None
) -> date:
    """Return the last day of a shop's typical window for a delivered parcel."""
    last = delivered + timedelta(days=TYPICAL_DAYS_BY_SHOP.get(shop, TYPICAL_DAYS))
    if (days := TYPICAL_DAYS_FROM_PURCHASE.get(shop)) is not None:
        last = max(_purchase_day(parcel, delivered, data) + timedelta(days=days), last)
    elif shop in HOLIDAY_SHOPS and (ordered := _order_day(parcel, data)) is not None:
        bought = min(local_date(ordered), delivered)
        if (
            date(bought.year, *HOLIDAY_FIRST)
            <= bought
            <= date(bought.year, *HOLIDAY_LAST)
        ):
            last = max(date(bought.year + 1, *HOLIDAY_RETURN_BY), last)
    return last


def _purchase_day(
    parcel: Parcel, delivered: date, data: ParcelsData | None = None
) -> date:
    """Return the day a delivered parcel was bought, as near as Parcels knows.

    Its order's day (see :func:`_order_day`); else the day of its earliest
    e-mail or tracker news, which can't come before the purchase; never
    after its delivery. The user's own entries don't count.
    """
    bought = _order_day(parcel, data) or min(
        (
            origin.time
            for origin in parcel.origins.values()
            if origin.source is not Source.MANUAL
        ),
        default=None,
    )
    return delivered if bought is None else min(local_date(bought), delivered)


def _marketplace(parcel: Parcel) -> str:
    """Return the marketplace a parcel without a shop was bought on, or ""."""
    if found := REPORT_CARRIERS.get(parcel.state.carrier or ""):
        return found
    for origin in parcel.origins.values():
        for name in (origin.merchant, origin.label):
            if (key := merchant_key(name)) in REPORT_DAYS_BY_SHOP:
                return key
    return ""


def open_return_window(
    parcel: Parcel, today: date, data: ParcelsData | None = None
) -> ReturnWindow | None:
    """Return a parcel's return window while it's open, until its last day.

    A parcel not for this home has none: it isn't the home's to return, so
    it counts in no sensor, sends no reminder and shows no window. ``data``
    tells the day of its order (see :func:`return_window`).
    """
    if parcel.not_mine:
        return None
    window = return_window(parcel, data)
    return window if window is not None and window.last_day >= today else None


def return_window_json(window: ReturnWindow) -> dict[str, Any]:
    """Return a return window as the page shows it."""
    return {
        "last_day": window.last_day.isoformat(),
        "typical": window.typical,
        "report": window.report,
    }


def _reminded(data: ParcelsData) -> dict[str, datetime]:
    """Return when each e-mail's return reminder was turned on."""
    stored = data.engine.get(REMINDERS_KEY)
    if not isinstance(stored, dict):
        return {}
    return {
        origin_id: when
        for origin_id, value in stored.items()
        if isinstance(origin_id, str) and (when := dt_from_str(value)) is not None
    }


def reminder_since(data: ParcelsData, parcel: Parcel) -> datetime | None:
    """Return when a parcel's return reminder was turned on, or None when off."""
    reminded = _reminded(data)
    return min(
        (reminded[origin_id] for origin_id in parcel.origins if origin_id in reminded),
        default=None,
    )


def has_return_reminder(data: ParcelsData, parcel: Parcel) -> bool:
    """Return True when the user asked to be reminded of a parcel's window."""
    return reminder_since(data, parcel) is not None


def set_return_reminder(
    data: ParcelsData, parcel: Parcel, remind: bool, now: datetime
) -> None:
    """Turn a parcel's return reminder on or off."""
    reminded = _reminded(data)
    if remind:
        since = reminder_since(data, parcel) or now
        reminded.update(dict.fromkeys(parcel.origins, since))
    else:
        for origin_id in parcel.origins:
            reminded.pop(origin_id, None)
    _store(data, reminded)


def forget_reminders(data: ParcelsData, parcels: Iterable[Parcel]) -> None:
    """Forget the reminders of e-mails no parcel holds any more."""
    reminded = _reminded(data)
    if not reminded:
        return
    held = {origin_id for parcel in parcels for origin_id in parcel.origins}
    if any(origin_id not in held for origin_id in reminded):
        _store(data, {key: value for key, value in reminded.items() if key in held})


def _store(data: ParcelsData, reminded: dict[str, datetime]) -> None:
    if reminded:
        data.engine[REMINDERS_KEY] = {
            origin_id: dt_to_str(when) for origin_id, when in sorted(reminded.items())
        }
    else:
        data.engine.pop(REMINDERS_KEY, None)
