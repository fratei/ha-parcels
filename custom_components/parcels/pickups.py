"""Pickup points: the last day to collect a parcel, what to bring and where.

A parcel waits at a pickup point when it's ready for pickup, or after a
missed delivery the carrier took it to a point (one it names, with no next
attempt). Its last day to collect it is the date the carrier's e-mail gives
(``ParcelState.collect_by``). Without one, it's the typical day: the
carrier's documented holding time for that kind of point, counted from the
day it became ready (the status time), or, when its news gave no day, the
day Parcels first read it. Where the carrier's own pages give
different times, the shortest counts, so that a reminder is never late; the
page shows it as typical. A carrier without a documented time gets no day
and no reminder, only "collect soon". Working days skip weekends and Home
Assistant's country's public holidays (see :mod:`.workdays`). N working days
end on the Nth working day after the notice, as CTT counts from the working
day after it; N calendar days, N days after it.

The holding times, and who asks for an ID, come from the carriers' own
pages, read in December 2026 and keyed as in that research:

- CTT1, CTT1b https://www.ctt.pt/ajuda/particulares/receber/levantar-correspondencia-ou-encomendas-/prazo-para-levantar
  (read): at a Loja or Ponto CTT, by product, 6 working days for registered
  mail up to 15 for international parcels, from the working day after the
  notice; a Locky locker "5 dias", 5 working days on the business page.
- CTT4 https://www.ctt.pt/ajuda/particulares/receber/problemas-na-entrega/entrega-nao-conseguida
  (read): CTT Expresso, 5 or 10 working days by product.
- CTT2 https://www.ctt.pt/ajuda/particulares/receber/levantar-correspondencia-ou-encomendas-/o-que-precisa-de-levar-consigo
  (read): the notice and an ID at a Loja or Ponto CTT.
- CTT5 https://www.ctt.pt/grupo-ctt/media/noticias/os-clientes-amazon-podem-agora-recolher-as-suas-encomendas-utilizando-toda-a-rede-dos-ctt-em-portugal
  (read) and AMZ1, AMZ2 (amazon.es help, snippets): Amazon's own times, 3
  days at a Hub Locker, 7 at a Hub Counter or a CTT counter, 5 at a CTT
  locker and 14 at other points, after its e-mail; an ID at a counter.
  An Amazon order at another carrier's point gets the carrier's own time
  when that's shorter: in doubt, the earlier day. With only Amazon's e-mail,
  the point's name says whose it is ("Citypaq …", "Cacifo InPost …"), and a
  locker of a network not known keeps it as an Amazon locker does.
- GLS-PT1, GLS-PT2, GLS-PT3, GLS-ES1, GLS-ES2 (read): 10 working days, or
  7 or 9 days, at a GLS point; a photo ID. GLS Portugal's lockers: none.
- DPD1, DPD2 https://www.dpd.com/pt/pt/faq/por-quanto-tempo-a-minha-encomenda-ficara-armazenada-no-ponto-pickup/
  (read): 7 or 10 working days at a Pickup point, 72 hours in a locker.
- COR1 https://www.correos.es/es/es/atencion-al-cliente/recibir/aviso-de-llegada
  (read): 15 days at an office, with a DNI; COR2 (read): 5 days in a
  Citypaq locker.
- CEX1 https://www.correosexpress.es/es/atencion-al-cliente/seguimiento-envio/recogida-en-punto-correos
  (read): 7 days at a Punto Correos.
- SEUR1 https://www.seur.com/es/puntos-pickup/lockers/ (read): up to 5 days
  in a locker; its shops: none.
- INP1 https://www.inpost.pt/recebe-a-tua-encomenda/como-recolher (read): 5
  or 8 days, in a locker or at a Ponto Pack.
- DHLEC1, DHLEC2 (dhl.com/pt-pt ecommerce help, snippets): 10 days at a DHL
  eCommerce ServicePoint, with an ID; DHL Express: none.
- DHLP1 https://www.dhl.de/de/privatkunden/pakete-empfangen/an-einem-abholort-empfangen/filiale-empfang.html
  (read): DHL Paket, Germany's, whose numbers start "JJD": 7 Werktage at a
  Postfiliale or Paketshop, with an official photo ID ("amtlichen
  Lichtbildausweis"); at a Packstation 7 calendar days, or 9 after a missed
  delivery. Werktage count Saturdays, so 7 calendar days are the earlier
  day. DHLP2 https://www.dhl.de/en/privatkunden/hilfe-kundenservice/packstation/empfangen.html
  (read): the Packstation's 7 days include the day it's placed there.
- UPS, FedEx, Paack, Vinted Go and the others: none documented for
  Portugal or Spain; FedEx says each notice gives its own time.

The map link searches the point's own words, and only when they hold an
address, as the carrier's e-mail gave it: Google Maps' documented search
URL (https://developers.google.com/maps/documentation/urls/get-started).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
import re
from typing import Final, Protocol
from urllib.parse import quote

from .const import ParcelStatus
from .models import ParcelState, local_date, merchant_key
from .parsers.lang import fold

S = ParcelStatus


class WorkingDaysLike(Protocol):
    """Tells working days apart (see :class:`.workdays.WorkingDays`)."""

    def is_working_day(self, day: date) -> bool:
        """Return True on a working day."""


class PointKind(StrEnum):
    """Where a parcel waits: a locker, or a counter of a shop or an office."""

    LOCKER = "locker"
    COUNTER = "counter"


@dataclass(frozen=True, slots=True)
class Holding:
    """How long a point keeps a parcel: ``days``, working or calendar."""

    days: int
    working: bool = False


@dataclass(frozen=True, slots=True)
class LastDay:
    """The last day to collect a parcel; ``typical`` when no e-mail gave it."""

    day: date
    typical: bool = False


# By carrier, the shortest documented time for each kind of point; a kind
# that's missing has none (see above).
HOLDING: Final[dict[str, dict[PointKind, Holding]]] = {
    "ctt": {
        PointKind.COUNTER: Holding(6, working=True),
        PointKind.LOCKER: Holding(5),
    },
    "ctt_expresso": {
        PointKind.COUNTER: Holding(5, working=True),
        PointKind.LOCKER: Holding(5),
    },
    "gls": {PointKind.COUNTER: Holding(7)},
    "dpd": {
        PointKind.COUNTER: Holding(7, working=True),
        PointKind.LOCKER: Holding(3),
    },
    "correos": {PointKind.COUNTER: Holding(15), PointKind.LOCKER: Holding(5)},
    "correos_express": {PointKind.COUNTER: Holding(7)},
    "seur": {PointKind.LOCKER: Holding(5)},
    "inpost": {PointKind.COUNTER: Holding(5), PointKind.LOCKER: Holding(5)},
    "dhl": {PointKind.COUNTER: Holding(10)},
    "dhl_paket": {PointKind.COUNTER: Holding(7), PointKind.LOCKER: Holding(6)},
}
# Amazon's own times for the points it ships to, as one picked at checkout.
_AMAZON_HUB_LOCKER: Final = Holding(3)
_AMAZON_COUNTER: Final = Holding(7)
_AMAZON_CTT_LOCKER: Final = Holding(5)
_AMAZON_OTHER: Final = Holding(14)

# Words that make a point a locker, folded. Any other point is a counter,
# which keeps a parcel longer: one named otherwise gets a later day.
_LOCKER_RE: Final = re.compile(
    r"(?<![a-z])(?:lockers?|cacifos?|locky|citypaq|packstation|paketstation"
    r"|poststation|pickup station|parcel station|paczkomaty?|taquillas?|casiers?"
    r"|consignes?|armadiett[oi]|pakketautoma(?:at|ten)|pakketkluis)(?![a-z])"
)
# Amazon's own points, as its e-mails name them: "Amazon Locker - …",
# "Amazon Hub Counter …".
_AMAZON_POINT_RE: Final = re.compile(
    r"(?<![a-z])(?:amazon|hub locker|hub counter)(?![a-z])"
)
_CTT_RE: Final = re.compile(r"(?<![a-z])ctt(?![a-z])")
# The network a point's name says it's of, for an Amazon order whose carrier
# isn't known, folded: "Citypaq …", "Cacifo InPost …", "GLS ParcelShop …".
# CTT's lockers are Locky (CTT1).
_NETWORKS: Final = (
    ("inpost", re.compile(r"(?<![a-z])(?:inpost|ponto pack)(?![a-z])")),
    ("correos", re.compile(r"(?<![a-z])(?:citypaq|correos)(?![a-z])")),
    ("seur", re.compile(r"(?<![a-z])seur(?![a-z])")),
    ("gls", re.compile(r"(?<![a-z])gls(?![a-z])")),
    ("dpd", re.compile(r"(?<![a-z])dpd(?![a-z])")),
    ("ctt", re.compile(r"(?<![a-z])(?:ctt|locky)(?![a-z])")),
    ("dhl", re.compile(r"(?<![a-z])dhl(?![a-z])")),
)
# Carriers that ask for an ID at their counters (see above).
_ID_CARRIERS: Final = frozenset({"ctt", "ctt_expresso", "gls", "dhl", "correos"})
# A DHL Express waybill: ten digits, the last the others modulo 7.
_DHL_EXPRESS_RE: Final = re.compile(r"[0-9]{10}")
# A DHL Paket (Germany) number: "JJD" and digits.
_DHL_PAKET_RE: Final = re.compile(r"JJD[0-9]{8,30}")
# An address: a postcode of Portugal; one of Spain, France, Italy or
# Germany, or of the Netherlands, before its town; a UK one, with its
# space; or a street with a number. A shop's or a locker's number isn't
# one ("Loja 12345", "Pickup PT12345", "Locker IS123AB").
_POSTCODE_RE: Final = re.compile(
    r"(?<![0-9A-Za-z])(?:[0-9]{4}-[0-9]{3}"
    r"|(?:[0-9]{5}|[0-9]{4} ?[A-Z]{2})(?=\s+[A-ZÀ-Ý])"
    r"|[A-Z]{1,2}[0-9][A-Z0-9]? [0-9][A-Z]{2})(?![0-9A-Za-z])"
)
_STREET_RE: Final = re.compile(
    r"(?<![a-z])(?:rua|r\.|av\.|avenida|travessa|tv\.|largo|praca|estrada|alameda"
    r"|calle|c/|avda\.?|plaza|paseo|carrer|strasse|str\.|weg|viale|piazza|rue"
    r"|avenue|boulevard|road|street|straat|laan)\s[^,]*?[0-9]"
)
# Italian "Via", only as a street's name: "via app" is a way.
_VIA_RE: Final = re.compile(r"(?<![A-Za-z])Via\s+[A-ZÀ-Ý][^,]*?[0-9]")
MAPS_SEARCH: Final = "https://www.google.com/maps/search/?api=1&query={query}"
MAX_QUERY_CHARS = 200


def waiting(state: ParcelState) -> bool:
    """Return True while a parcel waits at a pickup point.

    Ready for pickup; or after a missed delivery, taken to a point it names,
    with no next attempt.
    """
    if state.status is S.READY_FOR_PICKUP:
        return True
    return (
        state.status is S.ATTEMPTED
        and bool(state.pickup_point)
        and state.next_attempt is None
    )


def collectable_from(state: ParcelState, today: date) -> date | None:
    """Return the later day a waiting parcel can be collected from, or None.

    A missed delivery's notice may say it can be collected only from a later
    day, as CTT's "a partir de amanhã" (see ``ParcelState.available_from``):
    that day while it's later than ``today``. None once it can be collected,
    and for a parcel that doesn't wait.
    """
    day = state.available_from
    return day if waiting(state) and day is not None and day > today else None


def collectable(state: ParcelState, today: date) -> bool:
    """Return True for a parcel waiting at a pickup point, to collect today.

    It waits (see :func:`waiting`), from the day it can be collected.
    """
    return waiting(state) and collectable_from(state, today) is None


def point_kind(point: str | None) -> PointKind | None:
    """Return the kind of a pickup point from its name, or None without one."""
    if not point:
        return None
    return PointKind.LOCKER if _LOCKER_RE.search(fold(point)) else PointKind.COUNTER


def _amazon(state: ParcelState) -> bool:
    return (
        state.carrier == "amazon"
        or bool(state.amazon_shipment_ids)
        or merchant_key(state.merchant) == "amazon"
    )


def _amazon_holding(state: ParcelState) -> Holding:
    """Return Amazon's time for a point its order was sent to.

    By the point's kind: Amazon's own lockers 3 days and counters 7, CTT's
    lockers 5 and counters 7, other points 14, their network's own time
    counting too (see :func:`holdings`). Without the point's name, or at a
    locker of a network not known, the shortest: a Hub Locker's.
    """
    if not state.pickup_point:
        return _AMAZON_HUB_LOCKER
    folded = fold(state.pickup_point)
    locker = point_kind(state.pickup_point) is PointKind.LOCKER
    if _AMAZON_POINT_RE.search(folded):
        return _AMAZON_HUB_LOCKER if locker else _AMAZON_COUNTER
    if state.carrier in ("ctt", "ctt_expresso") or _CTT_RE.search(folded):
        return _AMAZON_CTT_LOCKER if locker else _AMAZON_COUNTER
    if locker and _network(state.pickup_point) is None:
        return _AMAZON_HUB_LOCKER
    return _AMAZON_OTHER


def _network(point: str | None) -> str | None:
    """Return the carrier whose network a point's name says it's of."""
    if not point:
        return None
    folded = fold(point)
    return next((name for name, regex in _NETWORKS if regex.search(folded)), None)


def _dhl_express(state: ParcelState) -> bool:
    return state.carrier == "dhl" and bool(
        _DHL_EXPRESS_RE.fullmatch(state.tracking_number or "")
    )


def _dhl_paket(state: ParcelState) -> bool:
    return state.carrier == "dhl" and bool(
        _DHL_PAKET_RE.fullmatch((state.tracking_number or "").upper())
    )


def _carrier_holdings(state: ParcelState, *, network: bool = False) -> list[Holding]:
    """Return the carrier's own times for a parcel's point.

    Without the point's name, each of the carrier's times, which must all be
    known. With ``network``, a point of another network than its carrier's,
    or of an unknown carrier's, gets that network's times (Amazon's orders).
    """
    if _dhl_express(state):
        # DHL Express documents no time; DHL eCommerce and DHL Paket do.
        return []
    carrier = "dhl_paket" if _dhl_paket(state) else state.carrier or ""
    if network and carrier in ("", "amazon"):
        carrier = _network(state.pickup_point) or carrier
    times = HOLDING.get(carrier, {})
    kind = point_kind(state.pickup_point)
    if kind is not None:
        return [times[kind]] if kind in times else []
    return list(times.values()) if len(times) == len(PointKind) else []


def holdings(state: ParcelState) -> list[Holding]:
    """Return how long a parcel's point may keep it; empty when not documented.

    For a parcel Amazon sent to a point, Amazon's time and the carrier's own;
    for a missed delivery taken to a point, the carrier's own. The earliest
    day they give counts.
    """
    if not waiting(state):
        return []
    if state.status is S.READY_FOR_PICKUP and _amazon(state):
        return [_amazon_holding(state), *_carrier_holdings(state, network=True)]
    return _carrier_holdings(state)


def _add(start: date, hold: Holding, workdays: WorkingDaysLike) -> date:
    if not hold.working:
        return start + timedelta(days=hold.days)
    day, left = start, hold.days
    while left:
        day += timedelta(days=1)
        if workdays.is_working_day(day):
            left -= 1
    return day


def last_day(state: ParcelState, workdays: WorkingDaysLike) -> LastDay | None:
    """Return the last day to collect a waiting parcel, or None when not known.

    The carrier's e-mail's date, else the typical day, from when the parcel
    became ready, or from when that news was first read when it gave no day
    (see :func:`holdings`). Undated news is counted from when it was read,
    not from the earlier news it's placed after.
    """
    if state.collect_by is not None:
        return LastDay(state.collect_by)
    times = holdings(state)
    if state.status_undated and not state.status_timeless and state.status_by:
        ready: datetime | None = state.status_by
    else:
        ready = state.status_time or state.status_by
    if not times or ready is None:
        return None
    start = local_date(ready)
    return LastDay(min(_add(start, hold, workdays) for hold in times), typical=True)


def bring_id(state: ParcelState) -> bool:
    """Return True when the point asks for an ID: a counter of CTT, GLS, DHL
    eCommerce, DHL Paket or Correos, named as one (see above); not a locker,
    nor a point whose name isn't known."""
    if not waiting(state) or state.carrier not in _ID_CARRIERS or _dhl_express(state):
        return False
    return point_kind(state.pickup_point) is PointKind.COUNTER


def has_address(point: str | None) -> bool:
    """Return True when a point's words hold an address: a postcode or a street."""
    if not point:
        return False
    return bool(
        _POSTCODE_RE.search(point)
        or _VIA_RE.search(point)
        or _STREET_RE.search(fold(point))
    )


def map_url(point: str | None) -> str | None:
    """Return a map search for a pickup point with an address, else None."""
    if not point or not has_address(point):
        return None
    query = " ".join(point.split())[:MAX_QUERY_CHARS]
    return MAPS_SEARCH.format(query=quote(query, safe=""))


def collect_soon(state: ParcelState, workdays: WorkingDaysLike) -> bool:
    """Return True for a waiting parcel without a last day: collect it soon."""
    return waiting(state) and last_day(state, workdays) is None
