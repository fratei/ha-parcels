"""News of the parcels for automations: Parcels' triggers (see trigger.py).

Home Assistant's purpose-specific triggers, generally available since
2026.7, are open to custom integrations (ha-triggers-blueprints.md, Part A:
the contributors' triggers-and-conditions page, and core PR #174450). The
engine tells them its news through one dispatcher signal, ``SIGNAL_NEWS``,
at the moments it fires its bus events and by the same rules: a status
reached once per news, never on a start, an inferred delivery or news older
than a day; a delivery once per report; a delivery day's change at most
once per ``ETA_EVENT_THROTTLE`` (see :meth:`.engine.ParcelsEngine._fire_events`).

A parcel that newly needs attention is told once per concern (see
:mod:`.attention`): a concern whose key automations weren't told yet, while
it's fresh, as the alerts are; the keys told are kept with the engine data,
so a restart tells only what arose meanwhile. A missed delivery, or a
problem other than a customs hold, needs attention as its status is reached
("problem"). A customs hold that starts asking for payment is told once per
request, as its notice is news.

The payload follows the bus events: no item names, PINs or codes, and a
private parcel carries neither its shop nor its tracking number. The
description, shown in traces and the logbook to every user, never names a
private parcel's shop.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .attention import (
    REASON_DELAYED,
    REASON_LATE,
    REASON_STUCK,
    REASON_WINDOW,
    Concern,
    WorkingDaysLike,
    concerns,
)
from .const import ParcelStatus
from .customs import asks_payment, pay_by
from .models import Parcel, ParcelState
from .pickups import last_day, waiting

S = ParcelStatus

SIGNAL_NEWS: Final = "parcels_news"

TRIGGER_OUT_FOR_DELIVERY: Final = "out_for_delivery"
TRIGGER_DELIVERED: Final = "delivered"
TRIGGER_READY_FOR_PICKUP: Final = "ready_for_pickup"
TRIGGER_DELIVERY_DAY_CHANGED: Final = "delivery_day_changed"
TRIGGER_NEEDS_ATTENTION: Final = "needs_attention"
TRIGGER_PAY_CUSTOMS: Final = "pay_customs"
TRIGGERS: Final = (
    TRIGGER_OUT_FOR_DELIVERY,
    TRIGGER_DELIVERED,
    TRIGGER_READY_FOR_PICKUP,
    TRIGGER_DELIVERY_DAY_CHANGED,
    TRIGGER_NEEDS_ATTENTION,
    TRIGGER_PAY_CUSTOMS,
)

# Why a parcel needs attention, as automations name it.
REASON_LATE_NAME: Final = "late"
REASON_WINDOW_NAME: Final = "window_missed"
REASON_NO_NEWS: Final = "no_news"
REASON_DELAYED_NAME: Final = "delayed"
REASON_PROBLEM: Final = "problem"
ATTENTION_REASONS: Final = (
    REASON_LATE_NAME,
    REASON_WINDOW_NAME,
    REASON_NO_NEWS,
    REASON_DELAYED_NAME,
    REASON_PROBLEM,
)
_REASON_NAMES: Final[dict[str, str]] = {
    REASON_LATE: REASON_LATE_NAME,
    REASON_WINDOW: REASON_WINDOW_NAME,
    REASON_STUCK: REASON_NO_NEWS,
    REASON_DELAYED: REASON_DELAYED_NAME,
}
_REASON_WORDS: Final[dict[str, str]] = {
    REASON_LATE_NAME: "late",
    REASON_WINDOW_NAME: "delivery window missed",
    REASON_NO_NEWS: "no news",
    REASON_DELAYED_NAME: "delayed",
    REASON_PROBLEM: "problem",
}

# The concern keys automations were told of, by parcel, in the engine data.
ATTENTION_KEY: Final = "attention_news"
MAX_NAME: Final = 40
MAX_POINT: Final = 60

# What traces and the logbook show, after "Triggered by the …": a parcel
# and its news, as one phrase.
_WHAT: Final[dict[str, str]] = {
    TRIGGER_OUT_FOR_DELIVERY: "{name} out for delivery",
    TRIGGER_DELIVERED: "{name} delivered",
    TRIGGER_READY_FOR_PICKUP: "{name} ready for pickup",
    TRIGGER_DELIVERY_DAY_CHANGED: "{name} with a new delivery day",
    TRIGGER_NEEDS_ATTENTION: "{name} needing attention ({reason})",
    TRIGGER_PAY_CUSTOMS: "{name} held at customs: payment asked",
}


@dataclass(frozen=True, slots=True)
class News:
    """News of a parcel for the triggers whose ``key`` it is.

    ``payload`` is what the trigger adds to ``trigger``; ``reason`` says why
    a parcel needs attention.
    """

    key: str
    parcel: Parcel
    payload: dict[str, Any]
    reason: str | None = None

    @property
    def description(self) -> str:
        """Return what traces and the logbook show: no private parcel's shop."""
        return _WHAT[self.key].format(
            name=described(self.parcel),
            reason=_REASON_WORDS.get(self.reason or "", self.reason),
        )


def _clean(value: str | None) -> str:
    text = " ".join((value or "").split())
    if len(text) > MAX_NAME:
        text = text[: MAX_NAME - 1].rstrip() + "…"
    return text


def described(parcel: Parcel) -> str:
    """Return a parcel as a description names it, as "Amazon parcel".

    Its shop, else its carrier; a private parcel, or one without either,
    "parcel": Home Assistant writes "Triggered by the parcel out for
    delivery".
    """
    state = parcel.state
    if parcel.private:
        return "parcel"
    if shop := _clean(state.merchant):
        return f"{shop} parcel"
    if (carrier := _clean(state.carrier_name)) and state.carrier != "other":
        return f"{carrier} parcel"
    return "parcel"


def event_payload(parcel: Parcel) -> dict[str, Any]:
    """Return what Parcels' events and triggers tell of a parcel.

    No item names; a private parcel's shop and tracking number never.
    """
    state = parcel.state
    eta = state.eta
    payload: dict[str, Any] = {
        "parcel_id": parcel.id,
        "status": state.status.value,
        "carrier": state.carrier,
        "eta_start": eta.start.isoformat() if eta and eta.start else None,
        "eta_end": eta.end.isoformat() if eta and eta.end else None,
        "private": parcel.private,
        "owners": list(state.owners),
    }
    if not parcel.private:
        payload["merchant"] = state.merchant
        payload["tracking_number"] = state.tracking_number
    return payload


def trigger_payload(parcel: Parcel, **extra: Any) -> dict[str, Any]:
    """Return what a trigger adds: the events' payload and the carrier's name."""
    state = parcel.state
    carrier = state.carrier_name if state.carrier and state.carrier != "other" else None
    return {**event_payload(parcel), "carrier_name": carrier, **extra}


def is_problem(state: ParcelState) -> bool:
    """Return True for a missed delivery, or a problem other than a customs hold."""
    return state.status is S.ATTEMPTED or (
        state.status is S.EXCEPTION and state.customs is None
    )


def _point(value: str | None) -> str | None:
    """Return a pickup point's name without its address (codes are gone)."""
    text = " ".join((value or "").split()).split(",", 1)[0].strip()
    if len(text) > MAX_POINT:
        text = text[: MAX_POINT - 1].rstrip() + "…"
    return text or None


def pickup_payload(parcel: Parcel, workdays: WorkingDaysLike) -> dict[str, Any]:
    """Return where a parcel waits and its last day, as reminders give them.

    The point's name and the last day, the e-mail's or the typical one; for
    a private parcel, nothing.
    """
    if parcel.private:
        return {}
    state = parcel.state
    last = last_day(state, workdays)
    return {
        "pickup_point": _point(state.pickup_point),
        "collect_by": last.day.isoformat() if last is not None else None,
        "collect_by_typical": bool(last and last.typical),
    }


def status_news(
    parcel: Parcel, *, delivered: bool, workdays: WorkingDaysLike
) -> list[News]:
    """Return the news of a status a parcel reached, as its event fires.

    ``delivered``: its delivery is told (as ``parcels_delivered``). A missed
    delivery is a problem, and when the carrier took the parcel to a point
    it names, without a next attempt, the parcel is ready for pickup there
    too (see :func:`.pickups.waiting`): the engine tells that once per point,
    once the parcel can be collected (see :func:`ready_news`).
    """
    state = parcel.state
    status = state.status
    if status is S.OUT_FOR_DELIVERY:
        return [News(TRIGGER_OUT_FOR_DELIVERY, parcel, trigger_payload(parcel))]
    if status is S.READY_FOR_PICKUP:
        return [ready_news(parcel, workdays)]
    if status is S.DELIVERED and delivered:
        return [News(TRIGGER_DELIVERED, parcel, trigger_payload(parcel))]
    news: list[News] = []
    if is_problem(state):
        news.append(
            News(
                TRIGGER_NEEDS_ATTENTION,
                parcel,
                trigger_payload(parcel, reason=REASON_PROBLEM),
                REASON_PROBLEM,
            )
        )
    if status is S.ATTEMPTED and waiting(state):
        news.append(ready_news(parcel, workdays))
    return news


def ready_news(parcel: Parcel, workdays: WorkingDaysLike) -> News:
    """Return the news of a parcel waiting for pickup at its point.

    The engine tells it once per parcel and point, once it can be collected
    (see ``ParcelsEngine._pickup_news``).
    """
    payload = trigger_payload(parcel, **pickup_payload(parcel, workdays))
    return News(TRIGGER_READY_FOR_PICKUP, parcel, payload)


def customs_news(parcel: Parcel) -> News:
    """Return the news of a customs hold that started asking for payment."""
    state = parcel.state
    extra: dict[str, Any] = {}
    if not parcel.private and (customs := state.customs) is not None:
        due = pay_by(state)
        extra = {
            "amount": customs.amount,
            "currency": customs.currency,
            "pay_by": due.day.isoformat() if due is not None else None,
            "pay_by_typical": bool(due and due.typical),
        }
    return News(TRIGGER_PAY_CUSTOMS, parcel, trigger_payload(parcel, **extra))


def asked_at(state: ParcelState) -> datetime | None:
    """Return when a parcel's customs request began, or last really changed.

    Another amount, currency or last day to pay is a new request; a notice
    that repeats it isn't (see ``ParcelState.customs_changed``).
    """
    if not asks_payment(state):
        return None
    return state.customs_changed or state.customs_asked


def eta_news(parcel: Parcel, payload: dict[str, Any]) -> News:
    """Return the news of a parcel's changed delivery day; ``payload`` is its event's."""
    state = parcel.state
    carrier = state.carrier_name if state.carrier and state.carrier != "other" else None
    return News(
        TRIGGER_DELIVERY_DAY_CHANGED, parcel, {**payload, "carrier_name": carrier}
    )


@callback
def async_tell(hass: HomeAssistant, news: Iterable[News]) -> None:
    """Tell the triggers of some news."""
    for item in news:
        async_dispatcher_send(hass, SIGNAL_NEWS, item)


def _told_keys(raw: Any) -> dict[str, list[str]]:
    """Return the concern keys told, by parcel, without damaged records."""
    if not isinstance(raw, Mapping):
        return {}
    return {
        parcel_id: [key for key in keys if isinstance(key, str)]
        for parcel_id, keys in raw.items()
        if isinstance(parcel_id, str) and isinstance(keys, list)
    }


def _window_told(concern: Concern, known: set[str]) -> bool:
    """Return True for a late parcel whose missed window that day was told.

    "Was expected today between 14:00 and 16:00" told it the evening
    before, as the alerts count it (see :func:`.alerts._told`).
    """
    if concern.reason != REASON_LATE or concern.expected is None:
        return False
    prefix = f"window:{concern.expected.isoformat()}:"
    return any(key.startswith(prefix) for key in known)


def attention_news(
    engine_data: dict[str, Any],
    parcels: Iterable[Parcel],
    now: datetime,
    workdays: WorkingDaysLike,
    *,
    seen_late: Callable[[str, Concern], bool] | None = None,
) -> tuple[list[News], bool]:
    """Return the parcels that newly need attention, and whether that changed.

    A concern whose key wasn't told, while it's fresh; the keys of each
    parcel's concerns are kept in ``engine_data``. The first time, on an
    update to this release, the concerns there are only noted. What's news
    is what an alert would tell, whether alerts are on or not: not what the
    phones were told of already (``Concern.alert``), as a missed delivery's
    notification tells it's late; not a window ``seen_late``, first seen
    once it had ended; and not a parcel late on the day of a missed window
    that was told.
    """
    first = ATTENTION_KEY not in engine_data
    told = _told_keys(engine_data.get(ATTENTION_KEY))
    current: dict[str, list[Concern]] = {}
    found: dict[str, Parcel] = {}
    for parcel in parcels:
        if parcel.archived is not None:
            continue
        worthy = [
            concern
            for concern in concerns(parcel, now, workdays)
            if concern.alert
            and not (seen_late is not None and seen_late(parcel.id, concern))
        ]
        if worthy:
            current[parcel.id] = worthy
            found[parcel.id] = parcel
    news: list[News] = []
    for parcel_id, items in current.items():
        known = set(told.get(parcel_id, ()))
        parcel = found[parcel_id]
        for concern in items:
            if (
                first
                or concern.key in known
                or not concern.fresh
                or _window_told(concern, known)
            ):
                continue
            reason = _REASON_NAMES[concern.reason]
            news.append(
                News(
                    TRIGGER_NEEDS_ATTENTION,
                    parcel,
                    trigger_payload(parcel, reason=reason),
                    reason,
                )
            )
    keys = {
        parcel_id: [concern.key for concern in items]
        for parcel_id, items in current.items()
    }
    changed = first or keys != told
    engine_data[ATTENTION_KEY] = keys
    return news, changed


def settle_attention(
    engine_data: dict[str, Any],
    parcels: Iterable[Parcel],
    now: datetime,
    workdays: WorkingDaysLike,
) -> None:
    """Take the concerns of parcels as told: a merge by hand, or its Undo,
    isn't news (#49)."""
    if ATTENTION_KEY not in engine_data:
        return
    told = _told_keys(engine_data.get(ATTENTION_KEY))
    for parcel in parcels:
        keys = [
            concern.key for concern in concerns(parcel, now, workdays) if concern.alert
        ]
        if keys:
            told[parcel.id] = list(dict.fromkeys([*told.get(parcel.id, ()), *keys]))
    engine_data[ATTENTION_KEY] = told
