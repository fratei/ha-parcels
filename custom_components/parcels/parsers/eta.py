"""Delivery dates, date ranges and time windows in seven languages.

Dates are always local dates in the given time zone. The reference date is
the e-mail's Date header converted to that zone: weekdays and relative days
count from it, and dates without a year get the year that puts them nearest
to it (from a week before it onwards).

Everything is matched on folded text (lowercase, no accents; see
``lang.fold_aligned``), which keeps positions aligned with the original.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
import contextlib
from contextvars import ContextVar
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta, tzinfo
import re

from .base import Eta
from .lang import (
    DAY_AFTER_TOMORROW,
    MONTHS,
    MONTHS_BY_LANG,
    TODAY,
    TOMORROW,
    WEEKDAY_ABBREVIATIONS,
    WEEKDAYS,
    fold_aligned,
)

MAX_PARSE_CHARS = 2000
MAX_FIND_CHARS = 100_000
MAX_CALENDAR_DAYS = 21
MAX_BUSINESS_DAYS = 20

# Phrases that introduce a delivery date. Strong anchors may be followed by
# a few words before the date; weak anchors only by very few.
STRONG_ANCHORS: tuple[str, ...] = (
    # English
    "arriving",
    "arrives",
    "arrive",
    "will arrive",
    "should arrive",
    "expected to arrive",
    "estimated to arrive",
    "estimated delivery",
    "estimated delivery date",
    "estimated arrival",
    "expected delivery",
    "expected delivery date",
    "expected arrival",
    "arrival date",
    "delivery date",
    "delivery estimate",
    "delivery expected",
    "delivery is expected",
    "delivery window",
    "delivery day",
    "scheduled delivery",
    "scheduled for delivery",
    "scheduled to be delivered",
    "planned delivery",
    "new delivery date",
    "will be delivered",
    "should be delivered",
    "to be delivered",
    "delivered on",
    "get it",
    "be with you",
    "eta",
    # Portuguese
    "entrega prevista",
    "entrega estimada",
    "entrega agendada",
    "entrega programada",
    "data de entrega",
    "data prevista",
    "data prevista de entrega",
    "data estimada",
    "data estimada de entrega",
    "previsao de entrega",
    "estimativa de entrega",
    "prazo de entrega",
    "chegada prevista",
    "chegada estimada",
    "chega",
    "chegara",
    "vai chegar",
    "deve chegar",
    "devera chegar",
    "sera entregue",
    "vai ser entregue",
    "entregue em",
    "prevista para",
    "previsto para",
    # Spanish
    "llegada",
    "llegada prevista",
    "llegada estimada",
    "llega",
    "llegara",
    "entrega estimada",
    "fecha de entrega",
    "fecha estimada",
    "fecha prevista",
    "fecha estimada de entrega",
    "fecha prevista de entrega",
    "plazo de entrega",
    "sera entregado",
    "sera entregada",
    "se entregara",
    "entregado el",
    "recibiras",
    "lo recibiras",
    # German
    "voraussichtliche zustellung",
    "voraussichtliche lieferung",
    "voraussichtliche ankunft",
    "voraussichtlicher liefertermin",
    "voraussichtlicher zustelltermin",
    "voraussichtliches lieferdatum",
    "voraussichtliches zustelldatum",
    "voraussichtlich",
    "lieferdatum",
    "liefertermin",
    "zustelltermin",
    "zustelldatum",
    "zustellfenster",
    "zustellung am",
    "lieferung am",
    "zugestellt am",
    "geplante zustellung",
    "erwartete lieferung",
    "erwartete zustellung",
    "wird zugestellt",
    "wird geliefert",
    "kommt",
    "ankunft",
    # French
    "livraison prevue",
    "livraison estimee",
    "livraison le",
    "date de livraison",
    "date de livraison prevue",
    "date de livraison estimee",
    "date estimee",
    "date prevue",
    "creneau de livraison",
    "arrivera",
    "sera livre",
    "sera livree",
    "seront livres",
    "livre le",
    "livree le",
    "prevue le",
    "prevu le",
    "chez vous",
    # Italian
    "consegna prevista",
    "consegna stimata",
    "consegna entro",
    "consegna il",
    "data di consegna",
    "data di consegna prevista",
    "data prevista di consegna",
    "arriva",
    "arrivera",
    "sara consegnato",
    "sara consegnata",
    "verra consegnato",
    "verra consegnata",
    "consegnato il",
    "consegnata il",
    "fascia oraria",
    # Dutch
    "verwachte bezorging",
    "verwachte levering",
    "verwachte bezorgdatum",
    "verwachte leverdatum",
    "verwachte aankomst",
    "bezorgdatum",
    "leverdatum",
    "bezorgmoment",
    "bezorgd op",
    "geleverd op",
    "bezorging op",
    "levering op",
    "verwacht op",
    "wordt bezorgd",
    "wordt geleverd",
    "komt aan",
    "tijdvak",
)
WEAK_ANCHORS: tuple[str, ...] = (
    "delivery",
    "delivered",
    "arrival",
    "expected",
    "entrega",
    "chegada",
    "entregue",
    "entregado",
    "lieferung",
    "zustellung",
    "geliefert",
    "zugestellt",
    "livraison",
    "consegna",
    "consegnato",
    "levering",
    "bezorging",
    "bezorgd",
    "geleverd",
    "verwacht",
    "komt",
    "bezorgen",
    "liefern",
)
# Phrases that introduce a changed delivery date. They win over the other
# anchors, so "Entrega prevista: 20/11 ... Nova data: 24/11" gives 24/11.
NEW_DATE_ANCHORS: tuple[str, ...] = (
    "new delivery date",
    "new delivery day",
    "new date",
    "rescheduled to",
    "rescheduled for",
    "postponed to",
    "postponed until",
    "delayed until",
    "nova data",
    "nova previsao",
    "adiada para",
    "adiado para",
    "reagendada para",
    "reagendado para",
    "remarcada para",
    "remarcado para",
    "nueva fecha",
    "aplazada al",
    "aplazado al",
    "aplazada para",
    "aplazado para",
    "aplazada hasta",
    "aplazado hasta",
    "reprogramada para",
    "reprogramado para",
    "neuer liefertermin",
    "neuer zustelltermin",
    "neuer termin",
    "neues lieferdatum",
    "neues zustelldatum",
    "neues datum",
    "verschoben auf",
    "verlegt auf",
    "nouvelle date",
    "reportee au",
    "reporte au",
    "decalee au",
    "decale au",
    "nuova data",
    "posticipata al",
    "posticipato al",
    "rinviata al",
    "rinviato al",
    "nieuwe datum",
    "nieuwe bezorgdatum",
    "nieuwe leverdatum",
    "uitgesteld naar",
    "uitgesteld tot",
    "verplaatst naar",
    "verschoven naar",
)
STRONG_MAX_GAP_WORDS = 8
WEAK_MAX_GAP_WORDS = 3
NEW_DATE_MAX_GAP_WORDS = 3
VERB_FINAL_AUXILIARIES: tuple[str, ...] = (
    "wird",
    "werden",
    "soll",
    "sollen",
    "wordt",
    "worden",
    "zal",
    "zullen",
)
VERB_FINAL_PARTICIPLES: tuple[str, ...] = (
    "zugestellt",
    "geliefert",
    "ausgeliefert",
    "bezorgd",
    "geleverd",
    "afgeleverd",
)

# Between an anchor and a date, these mean the date is about something else
# (when the order was placed or shipped, an offer, a return deadline).
OTHER_DATE_PHRASES: tuple[str, ...] = (
    "order date",
    "ordered on",
    "order placed",
    "placed on",
    "purchase date",
    "invoice date",
    "shipped on",
    "dispatched on",
    "sent on",
    "valid until",
    "return",
    "returns",
    "data da encomenda",
    "data do pedido",
    "encomenda efetuada",
    "encomenda feita",
    "pedido efetuado",
    "enviado em",
    "enviada em",
    "expedido em",
    "expedida em",
    "valido ate",
    "devolucao",
    "devolucoes",
    "fecha del pedido",
    "fecha de pedido",
    "pedido realizado",
    "realizado el",
    "enviado el",
    "enviada el",
    "valido hasta",
    "devolucion",
    "devoluciones",
    "bestellt am",
    "bestelldatum",
    "bestellung vom",
    "versandt am",
    "verschickt am",
    "rechnungsdatum",
    "gultig bis",
    "rucksendung",
    "retoure",
    "date de commande",
    "commande du",
    "commande passee",
    "passee le",
    "expedie le",
    "expediee le",
    "envoye le",
    "envoyee le",
    "valable jusqu",
    "retour",
    "retours",
    "data dell'ordine",
    "data ordine",
    "ordine del",
    "effettuato il",
    "spedito il",
    "spedita il",
    "valido fino",
    "reso",
    "resi",
    "besteldatum",
    "besteld op",
    "verzonden op",
    "verstuurd op",
    "geldig tot",
    "retourneren",
    # Deadlines: "the offer expires on 30/11".
    "expires",
    "expire",
    "expira",
    "caduca",
    "lauft ab",
    "ablauf",
    "scade",
    "vervalt",
    "vervallen",
    "verloopt",
    # Offers: "free delivery on orders until 30/11".
    "orders",
    "encomendas",
    "pedidos",
    "bestellungen",
    "commandes",
    "ordini",
    "bestellingen",
    "offer",
    "oferta",
    "angebot",
    "offre",
    "offerta",
    "aanbieding",
    "promo",
    "promocao",
    "promocion",
    "promozione",
    "aktion",
    "valid",
    "valida",
    "valido",
    "gultig",
    "valable",
    "geldig",
)
# Anchors next to these words advertise free delivery; they carry no ETA.
_FREE_WORDS = frozenset(
    {
        "free",
        "gratis",
        "gratuita",
        "gratuito",
        "gratuite",
        "gratuit",
        "kostenlos",
        "kostenlose",
        "kostenloser",
        "kostenlosen",
    }
)
# Anchors before these words name a place or who has the parcel, not when:
# "delivered to the local delivery depot today at 14:32", "arrived at the
# delivery station", "handed over to our local delivery partner today".
_NOUN_WORDS = frozenset(
    {
        "depot",
        "depots",
        "hub",
        "hubs",
        "station",
        "stations",
        "centre",
        "centres",
        "center",
        "centers",
        "office",
        "offices",
        "facility",
        "facilities",
        "base",
        "partner",
        "partners",
        "company",
        "companies",
        "provider",
        "providers",
        "agent",
        "agents",
    }
)
# A negation right before an anchor means the date is not the delivery date
# ("will not arrive today", "nao chega hoje", "n'arrivera pas demain").
_NEGATIONS = frozenset(
    {
        "not",
        "won't",
        "wont",
        "never",
        "nao",
        "nunca",
        "nicht",
        "nie",
        "niet",
        "nooit",
        "non",
        "n'",
        "jamais",
    }
)
# Spanish "no" is also Portuguese "in the", so it only counts right before.
_NEGATION_RIGHT_BEFORE = frozenset({"no"})
_NEGATION_SCOPE_RE = re.compile(r"[.!?;:\n]")
_NOON_RE = re.compile(
    r"(?<![a-z0-9:])(?<!apres-)(?<!apres )(?:12\s*)?"
    r"(?:noon|midday|meio[-\s]dia|mediodia|mittag|midi|mezzogiorno)(?![a-z])"
)


def _alternation(words: Iterable[str]) -> str:
    """Build a regex alternation, longest first; spaces match any whitespace."""
    patterns = {
        re.escape(word).replace(r"\ ", r"\s+").replace(r"\-", r"[-\s]?")
        for word in words
    }
    return "|".join(sorted(patterns, key=len, reverse=True))


_MONTH = _alternation(MONTHS)
_MONTH_EN = _alternation(MONTHS_BY_LANG["en"])
_WEEKDAY = _alternation(WEEKDAYS)
_WEEKDAY_ABBR = _alternation(WEEKDAY_ABBREVIATIONS)
_ORDINAL = r"(?:st|nd|rd|th|er|o)?"
_YEAR = r"(?P<y>(?:19|20)\d{2})(?![\d:])"
_SEP_WORDS = (
    "to|till|until|through|thru|and|a|ao|as|al|e|y|et|au|bis|und|zum|"
    r"tot\s+en\s+met|tot|en|t/m|or|ou|oder|o|of|ate|hasta|fino\s+al"
)
_ARTICLES = r"(?:the|le|el|il|o|a|dem|den|la|het)"

_DM_RE = re.compile(
    rf"(?<![a-z0-9])(?<!\d[.,:/])(?P<d>[0-3]?\d){_ORDINAL}\.?\s*(?:(?:de|of|del)\s+)?"
    rf"(?P<m>{_MONTH})(?![a-z])(?!\s*of(?![a-z]))\.?"
    rf"(?:\s*,?\s*(?:(?:de|del)\s+)?{_YEAR})?"
)
# A day with a comma before its month, as Zara writes it: "Quarta-feira 30,
# Dezembro". It counts only after a weekday's name, or when its line holds
# only the date or the range under a label (see _comma_date_counts): a
# list, a price or an address before a month's name isn't one.
_DM_COMMA_RE = re.compile(
    rf"(?<![a-z0-9])(?<!\d[.,:/])(?P<d>[0-3]?\d){_ORDINAL}\.?\s*,\s*"
    rf"(?P<m>{_MONTH})(?![a-z])(?!\s*of(?![a-z]))\.?"
    rf"(?:\s*,?\s*(?:(?:de|del)\s+)?{_YEAR})?"
)
_LINE_DATE = (
    rf"(?:(?:{_WEEKDAY})\s*,?\s*)?[0-3]?\d{_ORDINAL}\.?\s*,?\s*"
    rf"(?:(?:de|of|del)\s+)?(?:{_MONTH})\.?(?:\s*,?\s*(?:(?:de|del)\s+)?(?:19|20)\d{{2}})?"
)
_DATE_LINE_RE = re.compile(
    rf"{_LINE_DATE}(?:\s*(?:[-~]|(?<![a-z])(?:{_SEP_WORDS})(?![a-z]))\s*{_LINE_DATE})?"
)
_MD_RE = re.compile(
    rf"(?<![a-z0-9])(?P<m>{_MONTH_EN})(?![a-z])\.?\s*(?P<d>[0-3]?\d)"
    rf"(?:st|nd|rd|th)?(?!\d)(?![.:]\d)(?:\s*,?\s*{_YEAR})?"
)
_ISO_RE = re.compile(
    r"(?<![\d/.:-])(?P<y>(?:19|20)\d{2})-(?P<m>[01]?\d)-(?P<d>[0-3]?\d)(?!\d)"
)
_NUM_YEAR_RE = re.compile(
    r"(?<![\d/.,:-])(?P<d>[0-3]?\d)(?P<s>[/.-])(?P<m>[01]?\d)(?P=s)"
    r"(?P<y>(?:19|20)\d{2}|\d{2})(?!\d)(?![/.-]\d)"
)
_NUM_SLASH_RE = re.compile(r"(?<![\d/.,:-])(?P<d>[0-3]?\d)/(?P<m>[01]?\d)(?![\d/])")
_NUM_DOT_RE = re.compile(r"(?<![\d/.,:-])(?P<d>[0-3]?\d)\.(?P<m>[01]?\d)\.(?!\d)")
# A day range on a numeric date: "26-28/11", "26 a 28/11", "26.-28.11.".
_RANGE_FIRST_DAY = (
    r"(?<![\d/.,:-])(?P<a>[0-3]?\d)\.?\s*"
    rf"(?:-|(?<![a-z])(?:{_SEP_WORDS})(?![a-z]))\s*(?:{_ARTICLES}\s+)?"
)
_NUM_RANGE_RES = (
    re.compile(
        rf"{_RANGE_FIRST_DAY}(?P<d>[0-3]?\d)/(?P<m>[01]?\d)"
        r"(?:/(?P<y>(?:19|20)\d{2}|\d{2}))?(?![\d/])"
    ),
    re.compile(
        rf"{_RANGE_FIRST_DAY}(?P<d>[0-3]?\d)\.(?P<m>[01]?\d)\."
        r"(?:(?P<y>(?:19|20)\d{2}|\d{2})(?!\d))?(?!\d)"
    ),
)
_WEEKDAY_RE = re.compile(rf"(?<![a-z])(?P<wd>{_WEEKDAY})(?![a-z])")
_WEEKDAY_PREFIX_RE = re.compile(
    rf"(?<![a-z])(?:(?P<wd>{_WEEKDAY})|(?P<wda>{_WEEKDAY_ABBR})\.?)\s*,?\s*"
    r"(?:(?:den|the|le|el|il|dia)\s+)?\Z"
)

_RELATIVE: dict[str, int] = {
    **dict.fromkeys(TODAY, 0),
    **dict.fromkeys(TOMORROW, 1),
    **dict.fromkeys(DAY_AFTER_TOMORROW, 2),
}
_RELATIVE_KEYS: dict[str, int] = {" ".join(k.split()): v for k, v in _RELATIVE.items()}
_RELATIVE_RE = re.compile(rf"(?<![a-z])(?P<rel>{_alternation(_RELATIVE)})(?![a-z])")

_WITHIN_WORDS = (
    "within",
    "em ate",
    "ate",
    "no maximo em",
    "dentro de",
    "en un plazo de",
    "en un maximo de",
    "en menos de",
    "innerhalb von",
    "innerhalb",
    "binnen",
    "sous",
    "d'ici",
    "entro",
    "nel giro di",
    "in meno di",
)
_IN_WORDS = ("in", "em", "en", "dans", "tra", "fra", "over", "nach")
_BUSINESS_UNITS = (
    r"business\s+days?|working\s+days?|dias?\s+uteis|dia\s+util|"
    r"dias?\s+laborables?|dias?\s+habiles|dia\s+habil|werktagen?|arbeitstagen?|"
    r"jours?\s+ouvr(?:es|ables?|e)|giorni\s+lavorativi|giorno\s+lavorativo|"
    r"giorni\s+feriali|werkdagen|werkdag"
)
_CALENDAR_UNITS = r"days?|dias?|tagen?|jours?|giorni|giorno|dagen|dag"
_SPAN_RE = re.compile(
    rf"(?<![a-z0-9])(?:(?P<within>{_alternation(_WITHIN_WORDS)})\s+"
    rf"|(?P<inside>{_alternation(_IN_WORDS)})\s+)?"
    r"(?P<a>\d{1,2})(?:(?:\s*[-~]\s*|\s+(?:a|to|or|ou|o|e|y|et|bis|und|oder|tot|en"
    r"|of|al)\s+)(?P<b>\d{1,2}))?\s*"
    rf"(?:(?P<bd>{_BUSINESS_UNITS})|(?P<cd>{_CALENDAR_UNITS}))(?![a-z])"
)


# A number of hours led by "within" or "in", folded: "in 24 hours", "en 24-48
# horas", "innerhalb von 24 Stunden", "sous 48 h", "entro 24 ore", "binnen 24
# uur". Not a clock: "à 08h42", "em 08h00".
_HOURS_SPAN_RE = re.compile(
    rf"(?<![a-z0-9])(?:{_alternation((*_WITHIN_WORDS, *_IN_WORDS))})\s+"
    r"\d{1,3}(?:(?:\s*[-~]\s*|\s+(?:a|to|or|ou|o|e|y|et|bis|und|oder|tot|en|of|al)\s+)"
    r"\d{1,3})?\s*(?:horas?|hours?|hrs?|stunden|stunde|std|heures?|ore|ora|uur|uren|h)"
    r"(?![a-z0-9:])"
)


def says_duration(folded: str) -> bool:
    """Return True when folded text gives a time to come in days or hours.

    A number of days or hours led by "within" or "in": "within 2 days", "in
    4-5 business days", "em 2 a 3 dias úteis", "innerhalb von 2 Tagen",
    "sous 2 jours", "entro 2 giorni", "binnen 2 werkdagen", "en 24-48 horas",
    "in 24 hours", "sous 48 h". Not a bare one, as "2 days ago".
    """
    return _HOURS_SPAN_RE.search(folded) is not None or any(
        match.group("within") is not None or match.group("inside") is not None
        for match in _SPAN_RE.finditer(folded)
    )


_RANGE_SEP_RE = re.compile(
    rf"\s*(?:[-~]|(?<![a-z])(?:{_SEP_WORDS})(?![a-z]))\s*(?:{_ARTICLES}\s+)?"
)
_DAY_BEFORE_RE = re.compile(
    rf"(?<![a-z0-9.,:/])(?P<d>[0-3]?\d){_ORDINAL}\.?\s*"
    rf"(?:[-~]|(?<![a-z])(?:{_SEP_WORDS}))\s*(?:{_ARTICLES}\s+)?\Z"
)
_WEEKDAY_RANGE_SEP_RE = re.compile(
    rf"\s*,?\s*(?:-|(?<![a-z])(?:{_SEP_WORDS})(?![a-z]))\s*(?:{_ARTICLES}\s+)?"
)
_DAY_AFTER_RE = re.compile(
    r"\s*(?:[-~]|(?:to|till|until|through|thru|and)(?![a-z]))\s*(?:the\s+)?"
    rf"(?P<d>[0-3]?\d)(?:st|nd|rd|th)?(?![\d:./a-z])(?:\s*,?\s*{_YEAR})?"
)
_WEEKDAY_DAY_RE = re.compile(
    rf"\s*,?\s*(?:(?:dia|den|the|le|el|il)\s+)?(?P<d>[0-3]?\d){_ORDINAL}\.?"
    r"(?![\d:./])(?!\s*(?:h|uhr|am|pm|a\.m|p\.m)(?![a-z]))"
)

# Portuguese weekdays without "-feira" are also ordinary words
# ("segunda tentativa" is a second attempt, "Quinta do Lago" a place).
_PT_SHORT_WEEKDAYS = frozenset({"segunda", "terca", "quarta", "quinta", "sexta"})
_PT_NOT_WEEKDAY_BEFORE = frozenset(
    {"a", "da", "uma", "pela", "sua", "nossa", "vossa", "tua", "rua"}
)
_PT_NOT_WEEKDAY_AFTER = frozenset(
    {
        "tentativa",
        "vez",
        "via",
        "parte",
        "edicao",
        "geracao",
        "classe",
        "mao",
        "opcao",
        "entrega",
        "encomenda",
        "fase",
        "etapa",
        "linha",
        "chamada",
        "notificacao",
        "volta",
        "do",
        "da",
        "dos",
        "das",
        "de",
    }
)
# "manana" is also "morning" (la manana) and "morgen" is "morning" in
# "am Morgen", "heute Morgen", "de morgen".
_MORNING_BEFORE = frozenset(
    {
        "la",
        "esta",
        "cada",
        "toda",
        "una",
        "media",
        "am",
        "heute",
        "gestern",
        "guten",
        "jeden",
        "den",
        "diesen",
        "vom",
        "zum",
        "der",
        "des",
        "dem",
        "ein",
        "einen",
        "de",
        "deze",
        "goede",
        "elke",
        "van",
    }
)
_SENTENCE_START = frozenset(".!?:;-(\n\"'*•")
_FROM_TOMORROW_RE = re.compile(r"(?<![a-z])a partir de\s+\Z")

_PUNCTUATION = str.maketrans(
    dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d", "-")
    | dict.fromkeys("\u2018\u2019\u201b\u02bc\u2032", "'")
)
_URL_RE = re.compile(r"(?:https?://|www\.)\S+")
_WORD_RE = re.compile(r"[a-z0-9']+")

_STRONG_RE = re.compile(rf"(?<![a-z])(?:{_alternation(STRONG_ANCHORS)})(?![a-z])")
_WEAK_RE = re.compile(rf"(?<![a-z])(?:{_alternation(WEAK_ANCHORS)})(?![a-z])")
_NEW_DATE_RE = re.compile(rf"(?<![a-z])(?:{_alternation(NEW_DATE_ANCHORS)})(?![a-z])")
_OTHER_DATE_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(OTHER_DATE_PHRASES)})(?![a-z])"
)
# German and Dutch put the participle last ("wird morgen zugestellt", "wordt
# donderdag bezorgd"), so the auxiliary is the anchor when one follows.
_VERB_FINAL_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(VERB_FINAL_AUXILIARIES)})(?![a-z])"
    r"(?=(?:(?!(?<![a-z])(?:nicht|kein|keine|niet|geen)(?![a-z]))[^\n!?]){0,120}?"
    rf"(?<![a-z])(?:{_alternation(VERB_FINAL_PARTICIPLES)})(?![a-z]))"
)
# They also put a long subject or object before the date: "Die Zustellung
# Ihrer Sendung ... erfolgt am", "Wir stellen Ihr Paket ... am Mittwoch zu",
# "We bezorgen je pakket ... op woensdag". The date follows the anchor.
_NOT_AFTER = r"(?:(?!(?<![a-z])(?:nicht|kein|keine|niet|geen|nooit)(?![a-z]))[^\n!?])"
_SPLIT_VERB_RE = re.compile(
    r"(?<![a-z])(?:zustellung|lieferung|auslieferung|bezorging|levering)(?![a-z])"
    r"(?:[^\n!?.]|\.(?=\s?\d)){0,80}?"
    r"(?<![a-z])(?:erfolgt|erfolgen|findet|vindt)(?![a-z])"
    r"(?!\s+(?:nicht|kein|keine|niet|geen)(?![a-z]))"
    r"|(?<![a-z])(?:wir\s+stellen|stellen\s+wir)(?![a-z])"
    rf"(?={_NOT_AFTER}{{0,120}}?(?<![a-z])zu\s*(?:[.!,;\n]|\Z))"
    r"|(?<![a-z])(?:wir\s+liefern|liefern\s+wir)(?![a-z])"
    rf"(?={_NOT_AFTER}{{0,120}}?(?<![a-z])aus\s*(?:[.!,;\n]|\Z))"
    r"|(?<![a-z])(?:(?:we|wij)\s+(?:bezorgen|leveren)|(?:bezorgen|leveren)\s+(?:we|wij))"
    r"(?![a-z])(?![^\n!?.]{0,120}?(?<![a-z])(?:niet|geen|nooit)(?![a-z]))"
)


@dataclass(slots=True)
class _Atom:
    """One date expression found in folded text."""

    start: int
    end: int
    kind: str  # "date", "weekday", "relative" or "span"
    day: int = 0
    month: int = 0
    year: int | None = None
    weekday: int | None = None
    offset: int = 0
    low: int = 0
    high: int = 0
    business: bool = False
    # German "Werktage", Monday to Saturday, where business days are Monday
    # to Friday: a last day counts its Saturdays (see _expression).
    saturdays: bool = False
    within: bool = False
    # A number of days with no "in" or "within" before it: a duration.
    bare: bool = False
    month_first: bool = False
    named_month: bool = False
    # The first day of a range written on the date: 26 in "26-28/11".
    first_day: int = 0


def _reference_date(reference: datetime, tz: tzinfo) -> date:
    """Return the local date of the e-mail (naive datetimes are UTC)."""
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=UTC)
    return reference.astimezone(tz).date()


def _prepare(text: str) -> str:
    """Fold text, unify dashes and apostrophes and blank out URLs."""
    folded = fold_aligned(text).translate(_PUNCTUATION)
    return _URL_RE.sub(lambda m: " " * len(m.group(0)), folded)


def _previous_word(s: str, pos: int) -> str:
    words = _WORD_RE.findall(s[max(0, pos - 30) : pos])
    return words[-1] if words else ""


def _negated(s: str, pos: int) -> bool:
    """Return True when a negation precedes the anchor at ``pos``."""
    clause = _NEGATION_SCOPE_RE.split(s[max(0, pos - 40) : pos])[-1]
    words = _WORD_RE.findall(clause)[-2:]
    if not words:
        return False
    return words[-1] in _NEGATION_RIGHT_BEFORE or any(w in _NEGATIONS for w in words)


def _next_word(s: str, pos: int) -> str:
    match = _WORD_RE.search(s, pos, min(len(s), pos + 30))
    return match.group(0) if match else ""


def _year(value: str | None) -> int | None:
    if not value:
        return None
    year = int(value)
    return year + 2000 if year < 100 else year


def _with_weekday_prefix(s: str, atom: _Atom) -> _Atom:
    """Extend a date atom over a weekday in front of it ("Tue, 18 Nov")."""
    match = _WEEKDAY_PREFIX_RE.search(s, max(0, atom.start - 40), atom.start)
    if match:
        name = " ".join((match.group("wd") or match.group("wda")).split())
        name = name.replace(" ", "-") if name not in WEEKDAYS else name
        atom.weekday = WEEKDAYS.get(name, WEEKDAY_ABBREVIATIONS.get(name))
        if atom.weekday is None:
            atom.weekday = _weekday_index(match.group("wd") or match.group("wda"))
        atom.start = match.start()
    return atom


def _weekday_index(name: str) -> int | None:
    """Return the weekday of a folded name or abbreviation."""
    key = " ".join(name.split())
    for candidate in (key, key.replace(" ", "-"), key.replace("-", " ")):
        if candidate in WEEKDAYS:
            return WEEKDAYS[candidate]
        if candidate in WEEKDAY_ABBREVIATIONS:
            return WEEKDAY_ABBREVIATIONS[candidate]
    return None


def _comma_date_counts(s: str, match: re.Match[str]) -> bool:
    """Return True when a day with a comma before its month is a date.

    That is after a weekday's whole name ("Quarta-feira 30, Dezembro"), or
    when its line holds only the date or the range ("30, Dezembro - 04,
    Janeiro") under a label, a line ending in a colon. "Encomendas 3,
    Dezembro 2026" isn't one.
    """
    prefix = _WEEKDAY_PREFIX_RE.search(s, max(0, match.start() - 40), match.start())
    if prefix is not None and (name := prefix.group("wd")) is not None:
        short = " ".join(name.split())
        return not (
            short in _PT_SHORT_WEEKDAYS
            and _previous_word(s, prefix.start()) in _PT_NOT_WEEKDAY_BEFORE
        )
    line_start = s.rfind("\n", 0, match.start()) + 1
    line = s[line_start : _line_end(s, match.start())].strip(" \t*-•")
    if not _DATE_LINE_RE.fullmatch(line):
        return False
    above = s[:line_start].rstrip()
    return above.endswith(":")


def _on_its_weekday(atom: _Atom, ref: date) -> bool:
    """Return True unless the weekday before a date isn't the date's own.

    The date is the one read without the weekday, the nearest to the
    e-mail's: "quarta-feira 30, janeiro começa com saldos!" sent on 29
    December 2026 would be Saturday 30 January, so there the comma ends
    the date, and "quarta-feira 30" is 30 December (#53).
    """
    if atom.weekday is None:
        return True
    day = _resolve_date(replace(atom, weekday=None), ref)
    return day is not None and day.weekday() == atom.weekday


def _date_atom(
    match: re.Match[str], s: str, *, month_first: bool = False, named: bool = False
) -> _Atom | None:
    day = int(match.group("d"))
    month_text = match.group("m")
    month = MONTHS[month_text] if named else int(month_text)
    groups = match.groupdict()
    year = _year(groups.get("y"))
    if not named and month > 12 >= day and "s" in groups:
        # Month-first (US style) when day-first is impossible.
        day, month = month, day
    if not 1 <= month <= 12 or not 1 <= day <= 31:
        return None
    atom = _Atom(
        match.start(),
        match.end(),
        "date",
        day=day,
        month=month,
        year=year,
        month_first=month_first,
        named_month=named,
    )
    return _with_weekday_prefix(s, atom)


def _find_atoms(
    s: str, text: str, start: int, end: int, lang: str | None, *, ref: date
) -> list[_Atom]:
    """Find non-overlapping date expressions in ``s[start:end]``.

    ``ref`` is the e-mail's date.
    """
    found: list[_Atom] = []
    for match in _DM_RE.finditer(s, start, end):
        if atom := _date_atom(match, s, named=True):
            found.append(atom)
    for match in _DM_COMMA_RE.finditer(s, start, end):
        if (
            _comma_date_counts(s, match)
            and (atom := _date_atom(match, s, named=True))
            and _on_its_weekday(atom, ref)
        ):
            found.append(atom)
    for match in _MD_RE.finditer(s, start, end):
        if atom := _date_atom(match, s, month_first=True, named=True):
            found.append(atom)
    for regex in (_ISO_RE, _NUM_YEAR_RE, _NUM_SLASH_RE, _NUM_DOT_RE):
        for match in regex.finditer(s, start, end):
            if atom := _date_atom(match, s):
                found.append(atom)
    for regex in _NUM_RANGE_RES:
        for match in regex.finditer(s, start, end):
            if atom := _date_atom(match, s):
                # A weekday in front names the first day, not the last.
                atom.weekday = None
                atom.first_day = int(match.group("a"))
                found.append(atom)
    for match in _WEEKDAY_RE.finditer(s, start, end):
        name = " ".join(match.group("wd").split())
        if name in _PT_SHORT_WEEKDAYS and (
            _previous_word(s, match.start()) in _PT_NOT_WEEKDAY_BEFORE
            or _next_word(s, match.end()) in _PT_NOT_WEEKDAY_AFTER
        ):
            continue
        weekday = _weekday_index(name)
        if weekday is not None:
            found.append(_Atom(match.start(), match.end(), "weekday", weekday=weekday))
    for match in _RELATIVE_RE.finditer(s, start, end):
        key = " ".join(match.group("rel").split())
        if key in ("manana", "morgen") and not _is_tomorrow(s, text, match, lang):
            continue
        offset = _RELATIVE_KEYS.get(key)
        if offset is None:
            offset = _RELATIVE_KEYS.get(key.replace("-", " "), 0)
        found.append(_Atom(match.start(), match.end(), "relative", offset=offset))
    for match in _SPAN_RE.finditer(s, start, end):
        low = int(match.group("a"))
        high = int(match.group("b") or low)
        business = match.group("bd") is not None
        limit = MAX_BUSINESS_DAYS if business else MAX_CALENDAR_DAYS
        if low > high or high > limit:
            continue
        found.append(
            _Atom(
                match.start(),
                match.end(),
                "span",
                low=low,
                high=high,
                business=business,
                saturdays=business and match.group("bd").startswith("werktag"),
                within=match.group("within") is not None,
                bare=match.group("within") is None and match.group("inside") is None,
            )
        )
    found.sort(key=lambda atom: (atom.start, atom.start - atom.end))
    atoms: list[_Atom] = []
    last_end = -1
    for atom in found:
        if atom.start >= last_end:
            atoms.append(atom)
            last_end = atom.end
    return atoms


def _is_tomorrow(s: str, text: str, match: re.Match[str], lang: str | None) -> bool:
    """Tell "tomorrow" from "morning" for Spanish manana and German morgen.

    "A partir de mañana" is "from tomorrow".
    """
    if _previous_word(s, match.start()) in _MORNING_BEFORE and not (
        _FROM_TOMORROW_RE.search(s, max(0, match.start() - 20), match.start())
    ):
        return False
    if match.group("rel") == "morgen" and lang != "nl":
        original = text[match.start()] if match.start() < len(text) else ""
        if original == "M":
            before = text[: match.start()].rstrip(" \t")
            # A capitalised "Morgen" inside a sentence is the German noun.
            return not before or before[-1] in _SENTENCE_START
    return True


def _resolve_date(atom: _Atom, ref: date) -> date | None:
    """Return the date of a date atom, inferring the year when missing."""
    if atom.year is not None:
        try:
            return date(atom.year, atom.month, atom.day)
        except ValueError:
            return None
    candidates: list[date] = []
    for year in (ref.year - 1, ref.year, ref.year + 1):
        try:
            candidates.append(date(year, atom.month, atom.day))
        except ValueError:
            continue
    if not candidates:
        return None
    floor = ref - timedelta(days=7)
    pool = [c for c in candidates if c >= floor] or candidates
    if atom.weekday is not None:
        pool = [c for c in pool if c.weekday() == atom.weekday] or pool
    return min(pool, key=lambda c: abs((c - ref).days))


def _date_on_or_after(atom: _Atom, start: date) -> date | None:
    """Resolve a date atom without a year to the first such date >= start."""
    if atom.year is not None:
        return _resolve_date(atom, start)
    for year in (start.year, start.year + 1):
        try:
            candidate = date(year, atom.month, atom.day)
        except ValueError:
            continue
        if candidate >= start:
            return candidate
    return None


def _date_on_or_before(atom: _Atom, end: date) -> date | None:
    """Resolve a date atom without a year to the last such date <= end."""
    for year in (end.year, end.year - 1):
        try:
            candidate = date(year, atom.month, atom.day)
        except ValueError:
            continue
        if candidate <= end:
            return candidate
    return None


def _next_weekday(start: date, weekday: int) -> date:
    return start + timedelta(days=(weekday - start.weekday()) % 7)


# Public holidays that business days skip besides weekends: those of Home
# Assistant's country, as Parcels counts working days (see workdays.py),
# while days_off() holds them. Without them, Monday to Friday.
_DAYS_OFF: ContextVar[frozenset[date]] = ContextVar(
    "parcels_days_off", default=frozenset()
)


@contextlib.contextmanager
def days_off(days: frozenset[date]) -> Iterator[None]:
    """Count business days without these public holidays, within the block.

    "Durante 10 dias úteis" from an e-mail of 11 December 2026 ends on Monday
    28 December in Portugal, not on Christmas.
    """
    token = _DAYS_OFF.set(days)
    try:
        yield
    finally:
        _DAYS_OFF.reset(token)


def add_business_days(start: date, days: int, *, saturdays: bool = False) -> date:
    """Return the date ``days`` business days after start.

    Monday to Friday, or with ``saturdays`` to Saturday, without the public
    holidays of :func:`days_off`.
    """
    off = _DAYS_OFF.get()
    last = 5 if saturdays else 4
    current = start
    while days > 0:
        current += timedelta(days=1)
        if current.weekday() <= last and current not in off:
            days -= 1
    return current


def _resolve_point(atom: _Atom, ref: date, after: date | None = None) -> date | None:
    """Resolve a date, weekday or relative atom, optionally on or after a date."""
    if atom.kind == "date":
        return (
            _resolve_date(atom, ref)
            if after is None
            else _date_on_or_after(atom, after)
        )
    if atom.kind == "weekday" and atom.weekday is not None:
        return _next_weekday(after or ref, atom.weekday)
    if atom.kind == "relative":
        return ref + timedelta(days=atom.offset)
    return None


def _weekday_with_day(atom: _Atom, day: int, ref: date) -> date | None:
    """Find the date with this day of month and weekday near the reference."""
    current = ref - timedelta(days=7)
    for _ in range(70):
        if current.day == day and current.weekday() == atom.weekday:
            return current
        current += timedelta(days=1)
    return None


def _expression(
    atoms: list[_Atom], index: int, s: str, ref: date, *, deadline: bool = False
) -> tuple[date, date, int, int] | None:
    """Build (start, end, span start, span end) from the atom at ``index``.

    For a ``deadline``, German "Werktage" count Saturdays, as in German: the
    earlier day. A delivery's count Monday to Friday, as deliveries here go.
    """
    atom = atoms[index]
    span_start, span_end = atom.start, atom.end
    if atom.kind == "span":
        # "within 5 days" starts tomorrow; "within 3-5 days" on day 3.
        low = 1 if atom.within and atom.low == atom.high else atom.low
        if atom.business:
            saturdays = deadline and atom.saturdays
            first = add_business_days(ref, low, saturdays=saturdays)
            last = add_business_days(ref, atom.high, saturdays=saturdays)
        else:
            first = ref + timedelta(days=low)
            last = ref + timedelta(days=atom.high)
        return first, max(first, last), span_start, span_end

    start = _resolve_point(atom, ref)
    if start is None:
        return None
    end = start
    following = atoms[index + 1] if index + 1 < len(atoms) else None

    if (
        following is not None
        and following.kind in ("date", "weekday", "relative")
        and _RANGE_SEP_RE.fullmatch(s, atom.end, following.start)
    ):
        if atom.kind == "date" and following.kind == "date":
            if atom.year is None and following.year is not None:
                last = _resolve_date(following, ref)
                first = _date_on_or_before(atom, last) if last else None
                if first and last:
                    start, end = first, last
            else:
                end = _date_on_or_after(following, start) or start
        else:
            end = _resolve_point(following, ref, after=start) or start
        span_end = following.end
    elif atom.kind == "date" and atom.first_day:
        if first := _range_start(start, atom.first_day):
            start = first
    elif atom.kind == "date" and atom.named_month and not atom.month_first:
        before = _DAY_BEFORE_RE.search(s, max(0, atom.start - 40), atom.start)
        if (
            before
            and atom.weekday is None
            and (first := _range_start(start, int(before.group("d"))))
        ):
            start, span_start = first, before.start()
    elif atom.kind == "date" and atom.month_first:
        after = _DAY_AFTER_RE.match(s, atom.end)
        if after:
            last_day = int(after.group("d"))
            year = _year(after.group("y"))
            if year is not None and atom.year is None:
                try:
                    start = date(year, atom.month, atom.day)
                except ValueError:
                    return None
            try:
                if last_day >= start.day:
                    end = start.replace(day=last_day)
                else:
                    following_month = (
                        start.replace(day=28) + timedelta(days=4)
                    ).replace(day=1)
                    end = following_month.replace(day=last_day)
                span_end = after.end()
            except ValueError:
                end = start
    elif atom.kind == "weekday":
        after = _WEEKDAY_DAY_RE.match(s, atom.end)
        if after and (found := _weekday_with_day(atom, int(after.group("d")), ref)):
            start = end = found
            span_end = after.end()
            # "entre el jueves 26 y el sabado 28 de noviembre"
            if (
                following is not None
                and _WEEKDAY_RANGE_SEP_RE.fullmatch(s, span_end, following.start)
                and (last := _range_end(following, s, start))
            ):
                end, span_end = last
    if end < start:
        start, end = end, start
    return start, end, span_start, span_end


def _range_start(last: date, first_day: int) -> date | None:
    """Return the first date of a range that ends on ``last`` ("26-28 Nov")."""
    if 1 <= first_day < last.day:
        return last.replace(day=first_day)
    if first_day > last.day:
        # "30 - 2 December" starts in the previous month.
        previous = (last.replace(day=1) - timedelta(days=1)).replace(day=1)
        with contextlib.suppress(ValueError):
            first = previous.replace(day=first_day)
            if (last - first).days <= MAX_CALENDAR_DAYS:
                return first
    return None


def _range_end(atom: _Atom, s: str, start: date) -> tuple[date, int] | None:
    """Return the last date of a range that starts on ``start``, and its end.

    ``atom`` is the date or the weekday with a day that ends the range.
    """
    if atom.kind == "date" and not atom.first_day:
        last = _date_on_or_after(atom, start)
        end = atom.end
    elif atom.kind == "weekday" and (after := _WEEKDAY_DAY_RE.match(s, atom.end)):
        last = _weekday_with_day(atom, int(after.group("d")), start)
        end = after.end()
    else:
        return None
    if last is None or not 0 < (last - start).days <= MAX_CALENDAR_DAYS:
        return None
    return last, end


def _mask(s: str, spans: Iterable[tuple[int, int]], start: int, end: int) -> str:
    """Return ``s[start:end]`` with the given spans blanked out."""
    chars = list(s[start:end])
    for lo, hi in spans:
        for i in range(max(lo, start), min(hi, end)):
            chars[i - start] = " "
    return "".join(chars)


def _eta_from(
    atoms: list[_Atom], s: str, ref: date, start: int, end: int, max_gap: int | None
) -> Eta | None:
    """Return the first ETA among the atoms; with ``max_gap``, it must be near."""
    for index, atom in enumerate(atoms):
        expression = _expression(atoms, index, s, ref)
        if max_gap is not None:
            # A range starts before its date: "zwischen dem 26. und 28. November".
            gap = s[
                start : min(atom.start, expression[2]) if expression else atom.start
            ]
            if _OTHER_DATE_RE.search(gap) or len(_WORD_RE.findall(gap)) > max_gap:
                return None
        if expression is None:
            continue
        return _eta_of(atoms, expression, s, start, end)
    return None


def _eta_of(
    atoms: list[_Atom],
    expression: tuple[date, date, int, int],
    s: str,
    start: int,
    end: int,
) -> Eta:
    """Return an expression's ETA with the time window in ``s[start:end]``."""
    first, last, span_start, span_end = expression
    spans = [(a.start, a.end) for a in atoms] + [(span_start, span_end)]
    window = parse_time_window(_mask(s, spans, start, end))
    window_start, window_end = window or (None, None)
    return Eta(first, last, window_start, window_end)


def parse_eta(
    text: str, reference: datetime, tz: tzinfo, lang: str | None = None
) -> Eta | None:
    """Parse a snippet that describes a delivery date.

    Takes the first date, date range, weekday, relative day ("tomorrow") or
    business-day span, plus any time window in the snippet. ``reference``
    is the e-mail's date; ``lang`` is an optional hint.
    """
    text = text[:MAX_PARSE_CHARS]
    s = _prepare(text)
    ref = _reference_date(reference, tz)
    atoms = _find_atoms(s, text, 0, len(s), lang, ref=ref)
    return _eta_from(atoms, s, ref, 0, len(s), None)


def _line_end(s: str, pos: int) -> int:
    end = s.find("\n", pos)
    return len(s) if end < 0 else end


def _next_line(s: str, pos: int) -> tuple[int, int] | None:
    """Return the bounds of the first non-blank line after position ``pos``."""
    start = _line_end(s, pos)
    while start < len(s):
        end = _line_end(s, start + 1)
        if s[start + 1 : end].strip():
            return start + 1, end
        start = end
    return None


def _leading_window(s: str, pos: int) -> tuple[time | None, time | None] | None:
    """Return a time window that a line starting at ``pos`` begins with."""
    line = s[pos : _line_end(s, pos)].lstrip(" \t-*:")
    if any(regex.match(line) for regex in (_TIME_RANGE_RE, _UNTIL_RE, _FROM_RE)):
        return parse_time_window(line)
    return None


def find_eta(
    text: str, reference: datetime, tz: tzinfo, lang: str | None = None
) -> Eta | None:
    """Find a delivery date anchored on delivery keywords in a whole e-mail.

    Only dates that follow a delivery phrase ("Arriving", "Entrega
    prevista", "Voraussichtliche Zustellung", ...) on the same line or the
    next one are used, so order dates and footer dates are never taken.
    A time window may also stand alone on the line after the date.
    """
    text = text[:MAX_FIND_CHARS]
    s = _prepare(text)
    ref = _reference_date(reference, tz)
    for anchor_re, max_gap in (
        (_NEW_DATE_RE, NEW_DATE_MAX_GAP_WORDS),
        (_STRONG_RE, STRONG_MAX_GAP_WORDS),
        (_VERB_FINAL_RE, STRONG_MAX_GAP_WORDS),
        (_SPLIT_VERB_RE, STRONG_MAX_GAP_WORDS),
        (_WEAK_RE, WEAK_MAX_GAP_WORDS),
    ):
        for anchor in anchor_re.finditer(s):
            if (
                _previous_word(s, anchor.start()) in _FREE_WORDS
                or _next_word(s, anchor.end()) in _FREE_WORDS | _NOUN_WORDS
                or _negated(s, anchor.start())
            ):
                continue
            pos = anchor.end()
            end = _line_end(s, pos)
            if not _find_atoms(s, text, pos, end, lang, ref=ref) and (
                following := _next_line(s, pos)
            ):
                end = following[1]
            atoms = _find_atoms(s, text, pos, end, lang, ref=ref)
            if not atoms or not (eta := _eta_from(atoms, s, ref, pos, end, max_gap)):
                continue
            if eta.window_start is None and eta.window_end is None:
                following = _next_line(s, end)
                window = _leading_window(s, following[0]) if following else None
                if window is not None:
                    eta = Eta(eta.start, eta.end, window[0], window[1])
            return eta
    return None


@dataclass(frozen=True, slots=True)
class DateExpression:
    """A date or date range written in an e-mail."""

    start: date
    end: date
    # A date to collect, pay, return or be refunded by, or a hold period.
    deadline: bool = False
    # An order, shipping, offer or superseded delivery date.
    other: bool = False
    # Written with its day of the month ("30 de novembro", "30/11"), not
    # only as a weekday or a day counted from the e-mail ("on Thursday",
    # "today"), which are read as days to come, whatever the tense.
    named: bool = False
    # Written as a weekday alone ("on Friday"), with no day of the month.
    weekday: bool = False


# What a deadline is about. Stems match the start of a word; a stem only
# makes a deadline with a limit word ("until", "até", "bis zum", ...) right
# before the date, or before a number of days.
#
# Collect.
_COLLECT_STEMS = (
    "collect",
    "pick up",
    "pick it up",
    "pickup",
    "pick-up",
    "levant",
    "recolh",
    "recoge",
    "recogi",
    "recoj",
    "retir",
    "retrait",
    "ritir",
    "recuper",
    "abhol",
    "abzuhol",
    "ophal",
    "afhal",
    "op te halen",
)
# Hold.
_HOLD_STEMS = (
    "held",
    "kept",
    "stored",
    "guardad",
    "reservad",
    "conserv",
    "custodi",
    "giacenz",
    "aufbewahr",
    "gelagert",
    "bewaar",
    "bewaren",
)
# Pay.
_PAY_STEMS = (
    "pay",
    "paid",
    "paga",
    "pague",
    "paghi",
    "bezahl",
    "zahl",
    "begleich",
    "entricht",
    "paie",
    "paiement",
    "payer",
    "regler",
    "reglez",
    "reglement",
    "acquitt",
    "saldar",
    "abonar",
    "abone",
    "betal",
    "betaal",
    "voldoen",
    "settle",
)
# Duties and taxes.
_DUTY_STEMS = (
    "duty",
    "duties",
    "import fee",
    "import charge",
    "import tax",
    "direitos aduaneiros",
    "direitos de importacao",
    "taxas aduaneiras",
    "arancel",
    "derechos de aduana",
    "derechos de importacion",
    "impost",
    "impuest",
    "einfuhrabgab",
    "zollgebuhr",
    "zollabgab",
    "droits de douane",
    "droits d'importation",
    "dazi",
    "dazio",
    "diritti doganali",
    "invoerrecht",
    "inklaringskosten",
    "heffing",
)
# Available (at a pickup point).
_AVAILABLE_STEMS = (
    "availab",
    "dispon",
    "verfugbar",
    "beschikbaar",
)
# Ready, read as "available" for collect-by dates only: in delivery dates
# they'd hide the date ("ist bereit für den Versand und wird bis 23.06.
# geliefert").
_READY_STEMS = (
    "mis a disposition",
    "mise a disposition",
    "bereit",
    "klaar",
)
# Return.
_RETURN_STEMS = (
    "return",
    "send back",
    "send it back",
    "drop off",
    "devol",
    "zuruck",
    "rucksend",
    "ruckgabe",
    "retour",
    "renvo",
    "restitu",
    "rispedi",
    "terugstur",
    "terugzend",
    "inlever",
    "depos",
    "abgeb",
)
# Refund.
_REFUND_STEMS = (
    "refund",
    "reembols",
    "erstatt",
    "gutschrift",
    "gutgeschrieben",
    "rembours",
    "rimbors",
    "terugbetal",
    "terugstort",
)
# Cancel.
_CANCEL_STEMS = (
    "cancel",
    "annul",
    "anula",
    "storn",
)
# Expire.
_EXPIRE_STEMS = (
    "expir",
    "valid",
    "gultig",
    "ablauf",
    "verfall",
    "valabl",
    "scad",
    "caduc",
    "vence",
    "vencim",
    "verloop",
    "verval",
    "geldig",
)
_DEADLINE_STEMS = (
    *_COLLECT_STEMS,
    *_HOLD_STEMS,
    *_PAY_STEMS,
    *_DUTY_STEMS,
    *_AVAILABLE_STEMS,
    *_RETURN_STEMS,
    *_REFUND_STEMS,
    *_CANCEL_STEMS,
    *_EXPIRE_STEMS,
)
# Whole words, by the same groups.
_COLLECT_WORDS = ("hole", "holen", "haal", "garde", "gardee", "gardons", "garder")
_PAY_WORDS = ("pago",)
_RETURN_WORDS = ("reso", "resi")
_DEADLINE_WORDS = (*_COLLECT_WORDS, *_PAY_WORDS, *_RETURN_WORDS)
# These make a deadline on their own.
_DEADLINE_NOUNS = (
    "deadline",
    "last day",
    "limit",
    "limite",
    "data limite",
    "prazo limite",
    "ultimo dia",
    "fecha limite",
    "plazo limite",
    "frist",
    "fristen",
    "letzter tag",
    "date limite",
    "dernier jour",
    "termine ultimo",
    "ultimo giorno",
    "uiterste datum",
    "laatste dag",
)
_LIMIT_WORDS = (
    "until",
    "till",
    "by",
    "before",
    "no later than",
    "at the latest",
    "ate",
    "antes de",
    "antes do",
    "antes da",
    "o mais tardar",
    "hasta",
    "antes del",
    "a mas tardar",
    "bis",
    "bis spatestens",
    "spatestens",
    "vor",
    "jusqu'au",
    "jusqu'a",
    "avant",
    "au plus tard",
    "entro",
    "fino al",
    "fino a",
    "prima del",
    "prima di",
    "al piu tardi",
    "tot",
    "tot en met",
    "t/m",
    "voor",
    "uiterlijk",
)
# Before a number of days ("kept for 14 days", "reservada durante 7 dias").
_PERIOD_WORDS = (
    "for",
    "during",
    "up to",
    "durante",
    "por",
    "no prazo de",
    "num prazo de",
    "en el plazo de",
    "fur",
    "pendant",
    "dans un delai de",
    "per",
    "nel termine di",
    "gedurende",
    "binnen een termijn van",
)
# "fino al giorno 23/12 compreso": GLS Italy's last day to collect
# (research-071-gls, 6).
_LIMIT_FILLERS = (
    r"(?:the|o|a|ao|dia|giorno|el|la|le|il|lo|al|del|zum|zur|den|dem|de|het|on|op"
    r"|am|em)"
)
# Next to these, a date is when the order was placed or sent. Stems match
# the start of a word, words the whole word.
_SHIP_STEMS = (
    "enviad",
    "expedid",
    "despachad",
    "encomendad",
    "efetuad",
    "realizad",
    "comprad",
    "expedie",
    "envoye",
    "spedit",
    "inviat",
    "ordinat",
    "acquistat",
    "effettuat",
)
_SHIP_WORDS = (
    "shipped",
    "dispatched",
    "sent",
    "posted",
    "ordered",
    "placed",
    "purchased",
    "bought",
    "versandt",
    "verschickt",
    "versendet",
    "bestellt",
    "aufgegeben",
    "gekauft",
    "verzonden",
    "verstuurd",
    "besteld",
    "geplaatst",
    "gekocht",
)
# German and Dutch put these after the date ("ist am 15.11. versandt").
_SHIP_AFTER_WORDS = (
    "versandt",
    "verschickt",
    "versendet",
    "bestellt",
    "aufgegeben",
    "gekauft",
    "verzonden",
    "verstuurd",
    "besteld",
    "geplaatst",
    "gekocht",
)
# A delivery date that has been replaced. Stems match the start of a word.
_SUPERSEDED_STEMS = (
    "original",
    "originar",
    "previous",
    "initial",
    "inicial",
    "inizial",
    "anterior",
    "preced",
    "ursprungl",
    "bisher",
    "oorspronkelijk",
    "aanvankelijk",
    "auparavant",
)
_SUPERSEDED_BEFORE = (
    "was due",
    "were due",
    "was scheduled",
    "was expected",
    "was planned",
    "old delivery",
    "estava prevista",
    "estava previsto",
    "estava agendada",
    "estava agendado",
    "estava marcada",
    "estava marcado",
    "estava programada",
    "estava programado",
    "estaba prevista",
    "estaba previsto",
    "estaba programada",
    "estaba programado",
    "war fur",
    "war am",
    "alter liefertermin",
    "alten liefertermin",
    "etait prevue",
    "etait prevu",
    "ancienne date",
    "era prevista",
    "era previsto",
    "in origine",
    "stond gepland",
    "was gepland",
    "was verwacht",
)
# After a superseded word, these make the date the new one ("previously
# announced delivery has been moved to 24/11").
_CHANGED_STEMS = (
    "moved",
    "changed",
    "reschedul",
    "postpon",
    "delayed",
    "adiad",
    "reagendad",
    "remarcad",
    "alterad",
    "aplazad",
    "reprogramad",
    "retrasad",
    "cambiad",
    "verschoben",
    "verlegt",
    "geandert",
    "reporte",
    "decale",
    "modifi",
    "posticipat",
    "rinviat",
    "spostat",
    "uitgesteld",
    "verschoven",
    "gewijzigd",
    "verplaatst",
)
_NEW_WORDS = (
    "new",
    "now",
    "nova",
    "novo",
    "agora",
    "nueva",
    "nuevo",
    "ahora",
    "neu",
    "neue",
    "neuer",
    "neues",
    "neuen",
    "nun",
    "jetzt",
    "nouvelle",
    "nouveau",
    "maintenant",
    "desormais",
    "nuova",
    "nuovo",
    "ora",
    "adesso",
    "nieuw",
    "nieuwe",
    "nu",
)
_SUPERSEDED_AFTER = (
    "was delayed",
    "is delayed",
    "has been delayed",
    "was postponed",
    "has been postponed",
    "was rescheduled",
    "has been rescheduled",
    "was changed",
    "has changed",
    "has been changed",
    "was moved",
    "has been moved",
    "foi adiada",
    "foi adiado",
    "foi reagendada",
    "foi reagendado",
    "foi remarcada",
    "foi remarcado",
    "foi alterada",
    "foi alterado",
    "se ha retrasado",
    "se ha aplazado",
    "ha sido aplazada",
    "ha sido aplazado",
    "ha sido retrasada",
    "ha sido retrasado",
    "ha sido reprogramada",
    "ha sido reprogramado",
    "ha cambiado",
    "fue aplazada",
    "fue retrasada",
    "wurde verschoben",
    "wurde geandert",
    "hat sich verzogert",
    "verzogert sich",
    "verschiebt sich",
    "a ete reportee",
    "a ete reporte",
    "a ete decalee",
    "a ete decale",
    "est reportee",
    "est reporte",
    "a ete modifiee",
    "a ete modifie",
    "e stata posticipata",
    "e stato posticipato",
    "e stata rinviata",
    "e stato rinviato",
    "e stata spostata",
    "e stato spostato",
    "e stata modificata",
    "e slittata",
    "e slittato",
    "is uitgesteld",
    "is verschoven",
    "is gewijzigd",
    "is verplaatst",
)
_CLAUSE_BREAK_RE = re.compile(r"[!?;\n|\u2022]|\.\s+")
_AFTER_BREAK_RE = re.compile(r"[,.;:!?\n|()\u2022-]")
# A German date's own full stop ("am 20.11. zugestellt") ends no clause.
_DATE_DOT_RE = re.compile(r"\.[ \t]+(?=[^\W\d_])")
_DEADLINE_STEM_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_DEADLINE_STEMS)}"
    rf"|(?:{_alternation(_DEADLINE_WORDS)})(?![a-z]))"
)
_PURPOSE_STEM_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation((*_DEADLINE_STEMS, *_READY_STEMS))}"
    rf"|(?:{_alternation(_DEADLINE_WORDS)})(?![a-z]))"
)
_DEADLINE_NOUN_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_DEADLINE_NOUNS)})(?![a-z])"
)
_LIMIT_END_RE = re.compile(
    rf"(?<![a-z'/])(?:{_alternation(_LIMIT_WORDS)})"
    rf"(?:\s+{_LIMIT_FILLERS})*\s*[,:]?\s*\Z"
)
_PERIOD_END_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_PERIOD_WORDS)})(?:\s+{_LIMIT_FILLERS})?\s*\Z"
)
_SHIP_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_SHIP_STEMS)}"
    rf"|(?:{_alternation(_SHIP_WORDS)})(?![a-z]))"
)
_SHIP_AFTER_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_SHIP_AFTER_WORDS)})(?![a-z])"
)
_SUPERSEDED_BEFORE_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_SUPERSEDED_STEMS)}"
    rf"|(?:{_alternation(_SUPERSEDED_BEFORE)})(?![a-z]))"
)
_CHANGED_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_CHANGED_STEMS)}"
    rf"|(?:{_alternation(_NEW_WORDS)})(?![a-z]))"
)
_SUPERSEDED_AFTER_RE = re.compile(rf"\s*(?:{_alternation(_SUPERSEDED_AFTER)})(?![a-z])")
# "vom 20.11. auf den 24.11. verschoben", "van 20/11 naar 24/11 verplaatst":
# the first date is the replaced one.
_MOVED_FROM_RE = re.compile(r"(?<![a-z])(?:vom|van)\s*\Z")
_MOVED_TO_RE = re.compile(r"\s*(?:auf|naar)\s+(?:(?:den|dem|de|het)\s+)?\d")
# A date right after a past "was" is no pending delivery date: "Expected
# delivery was 20 November", "A entrega prevista era 20/11", "Der
# Liefertermin war der 20.11.".
_WAS_RE = re.compile(
    r"(?<![a-z])(?:was|were|era|estava|estaba|war|etait)\s+"
    r"(?:(?:the|on|o|a|dia|el|der|den|am|le|il|op|para|per|pour)\s+)?\Z"
)
_PARTICIPLE_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(VERB_FINAL_PARTICIPLES)})(?![a-z])"
)
_CONJUNCTION_RE = re.compile(
    r"(?<![a-z])(?:and|und|en|et|e|y|ed|or|oder|of|ou|o)(?![a-z])"
)
# A delivery word in a place ("ponto de entrega", "adresse de livraison",
# "delivery address") doesn't introduce a delivery date.
_PLACE_BEFORE_RE = re.compile(
    r"(?<![a-z])(?:pontos?|puntos?|points?|local|lugar|morada|endereco"
    r"|direccion|adresse|indirizzo|centro|centre|oficina|bureau|ufficio)"
    r"\s+(?:(?:de|di|du|da|do|del|della|de\s+la)\s+|d')?\Z"
)
_PLACE_AFTER_RE = re.compile(r"\s*(?:point|address|location|adres)(?![a-z])")
_SALE_DAY_RE = re.compile(r"(?<![a-z])(?:black|cyber)\s*\Z")
CLAUSE_MAX_CHARS = 160
DEADLINE_MAX_WORDS = 10
OTHER_MAX_WORDS = 5
SHIP_MAX_WORDS = 3
AFTER_MAX_WORDS = 4


def _clause_start(s: str, text: str, pos: int) -> int:
    """Return where the clause that ends at ``pos`` starts.

    A clause ends at a line break, at ``!?;|`` or at a full stop followed
    by a capital letter in the original text.
    """
    start = max(0, pos - CLAUSE_MAX_CHARS)
    for match in _CLAUSE_BREAK_RE.finditer(s, start, pos):
        end = match.end()
        if match.group(0)[0] != "." or (end < len(text) and text[end].isupper()):
            start = end
    return start


def _last_words(s: str, count: int) -> str:
    """Return the end of ``s`` that holds its last ``count`` words."""
    words = list(_WORD_RE.finditer(s))
    return s[words[-count].start() :] if len(words) > count else s


def _first_words(s: str, count: int) -> str:
    """Return the start of ``s`` that holds its first ``count`` words."""
    words = list(_WORD_RE.finditer(s))[:count]
    return s[: words[-1].end()] if words else ""


def _after_anchor(s: str, *, paid_for: bool = False) -> str:
    """Return the text after the last delivery phrase in ``s``.

    A delivery word in a place ("ponto de entrega") is no delivery phrase;
    with ``paid_for``, nor is one that's paid for ("Pay the import duties
    for your delivery by").
    """
    end = 0
    for regex in (_STRONG_RE, _WEAK_RE):
        for match in regex.finditer(s):
            if _PLACE_BEFORE_RE.search(
                s, max(0, match.start() - 30), match.start()
            ) or _PLACE_AFTER_RE.match(s, match.end()):
                continue
            if paid_for and _paid_for(s, match.start()):
                continue
            end = max(end, match.end())
    return s[end:]


def _paid_for(s: str, start: int) -> bool:
    """Return True when the words before ``start`` pay for what follows.

    A pay word, then a preposition right before it: "Pague as taxas da sua
    entrega", "Bezahlen Sie die Gebühren für die Zustellung".
    """
    return bool(_FOR_BEFORE_RE.search(s, 0, start)) and any(
        _PAY_PURPOSE_RE.fullmatch(" ".join(match.group(0).split()))
        for match in _PURPOSE_STEM_RE.finditer(s, 0, start)
    )


def _date_dot(text: str, pos: int) -> bool:
    """Return True when a full stop at ``pos`` belongs to a German date."""
    match = _DATE_DOT_RE.match(text, pos)
    return bool(match and text[match.end()].islower())


def _is_deadline(
    before: str,
    after: str,
    atom: _Atom,
    *,
    ready: bool = False,
    paid_for: bool = False,
) -> bool:
    """Return True when the words around a date make it a deadline.

    ``ready`` also counts the words for a ready parcel, as collect-by dates
    do; ``paid_for`` reads a delivery that's paid for as no delivery phrase
    (see :func:`_after_anchor`).
    """
    stems = _PURPOSE_STEM_RE if ready else _DEADLINE_STEM_RE
    tail = _last_words(_after_anchor(before, paid_for=paid_for), DEADLINE_MAX_WORDS)
    if _DEADLINE_NOUN_RE.search(tail):
        return True
    limited = bool(_LIMIT_END_RE.search(before))
    if atom.kind == "span":
        limited = (
            limited or atom.within or atom.bare or bool(_PERIOD_END_RE.search(before))
        )
    if not limited:
        return False
    if stems.search(tail):
        return True
    # "hasta el 28/11 para recogerlo", "until 30 November to collect it".
    following = _first_words(after, AFTER_MAX_WORDS)
    return bool(
        stems.search(following)
        and not _STRONG_RE.search(following)
        and not _WEAK_RE.search(following)
    )


def _delivered_after(after: str) -> bool:
    """Return True when a delivery participle follows the date in its clause.

    "versandt und am 20.11. zugestellt": the date is the delivery's.
    """
    following = _first_words(after, AFTER_MAX_WORDS)
    match = _PARTICIPLE_RE.search(following)
    return bool(match and not _CONJUNCTION_RE.search(following, 0, match.start()))


def _is_other(before: str, after: str, atom: _Atom) -> bool:
    """Return True when the words around a date make it a non-delivery date."""
    tail = _after_anchor(before)
    if _OTHER_DATE_RE.search(_last_words(tail, OTHER_MAX_WORDS)):
        return True
    near = tail.rsplit(",", 1)[-1]
    if not _delivered_after(after) and (
        _SHIP_RE.search(_last_words(near, SHIP_MAX_WORDS))
        or _SHIP_AFTER_RE.search(_first_words(after, SHIP_MAX_WORDS))
    ):
        return True
    recent = _last_words(before, DEADLINE_MAX_WORDS)
    superseded = [match.end() for match in _SUPERSEDED_BEFORE_RE.finditer(recent)]
    if superseded and not _CHANGED_RE.search(recent, superseded[-1]):
        return True
    if _SUPERSEDED_AFTER_RE.match(after):
        return True
    if _MOVED_FROM_RE.search(before) and _MOVED_TO_RE.match(after):
        return True
    if _WAS_RE.search(before):
        return True
    return atom.kind == "weekday" and bool(_SALE_DAY_RE.search(before))


# WooCommerce prints the order date in parentheses after the order number:
# "[Order #10001] (18 November 2026)", "Encomenda #10001 (18/11/2026)",
# "Pedido n.º 10001 (...)", "Bestellnummer 10001 (...)", in its own words
# for the 7 languages and pt-BR, folded ("nº" reads "no").
_ORDER_HEADING_BEFORE_RE = re.compile(
    r"(?<![a-z0-9])"
    r"(?:(?:order|encomenda|pedido|commande|bestellung|ordine|bestelling)"
    r"\s*(?:#|n\.?\s*[°o]\.?|nr\.?)|bestellnummer|bestelnummer)"
    r"\s*#?\s*(?=[a-z_-]*\d)[a-z0-9][a-z0-9_-]*\s*\]?\s*\(\s*\Z"
)
# Inside the parentheses only a time may follow the date.
_ORDER_HEADING_AFTER_RE = re.compile(
    r"\.?(?:,?\s*(?:a las|alle|at|as|um|om|a|@|-)?\s*"
    r"\d{1,2}(?:[:.h]\d{2}){0,2}(?:\s?(?:[ap]\.?\s?m\.?|uhr|h|u))?)?\s*\)"
)
ORDER_HEADING_MAX_CHARS = 60


def _in_order_heading(s: str, start: int, end: int) -> bool:
    """Return True when a date is all a pair of parentheses holds, right
    after an order number."""
    return bool(
        _ORDER_HEADING_AFTER_RE.match(s, end)
        and _ORDER_HEADING_BEFORE_RE.search(
            s, max(0, start - ORDER_HEADING_MAX_CHARS), start
        )
    )


_SENTENCE_GAP_RE = re.compile(r"\s+")
# A German date's own dot ("bis zum 05.12."), which may end no sentence.
_DAY_MONTH_DOT_RE = re.compile(r"(?<![0-9])[0-9]{1,2}\.[0-9]{1,2}\.\Z")
CELL_LABEL_WORDS = 6


def _ends_sentence(text: str, start: int, end: int) -> bool:
    """Return True when a date's span took the full stop that ends its sentence.

    "until 12 December. Pay the duties by …": a full stop, then a line
    break, the end of the text, or a capital letter, as for clauses (see
    _clause_start). A German day and month keep their own dot, as a noun
    may follow it ("bis zum 05.12. Zollgebühren bezahlen").
    """
    if end <= 0 or text[end - 1] != "." or _DAY_MONTH_DOT_RE.search(text, start, end):
        return False
    gap = _SENTENCE_GAP_RE.match(text, end)
    if gap is None:
        return end >= len(text)
    return gap.end() >= len(text) or "\n" in gap.group(0) or text[gap.end()].isupper()


def _cell_above(s: str, start: int) -> str:
    """Return the line above a date alone at the start of its line, if a label.

    A label is a few words without digits, as a table's heading cell.
    """
    line_start = s.rfind("\n", 0, start) + 1
    if line_start <= 0 or s[line_start:start].strip():
        return ""
    previous = s.rfind("\n", 0, line_start - 1) + 1
    label = s[previous : line_start - 1].strip()
    if (
        not label
        or any(char.isdigit() for char in label)
        or len(_WORD_RE.findall(label)) > CELL_LABEL_WORDS
    ):
        return ""
    return label


@dataclass(frozen=True, slots=True)
class _Located:
    """A date expression with the words around it, in folded text."""

    start: date
    end: date
    atom: _Atom
    span_start: int
    span_end: int
    # The clause's words before the date, from the previous date on.
    before: str
    # The words after the date, up to the next break.
    after: str
    # The clause's words before the date, earlier dates included.
    clause: str
    # The date is the order date after an order number (see _in_order_heading).
    order_heading: bool
    # Its span took the full stop that ends its sentence: what follows it is
    # the next sentence's (see _ends_sentence).
    ends_sentence: bool = False
    # Alone at the start of its line, a table's cell: the line above, its
    # heading ("Data limite de pagamento\n18/12/2026"), folded.
    cell: str = ""


def _located(
    text: str,
    reference: datetime,
    tz: tzinfo,
    lang: str | None,
    *,
    deadline: bool = False,
) -> Iterator[_Located]:
    """Yield the date expressions in ``text`` with the words around each.

    ``deadline``: they're read for a last day (see _expression).
    """
    text = text[:MAX_FIND_CHARS]
    s = _prepare(text)
    ref = _reference_date(reference, tz)
    atoms = _find_atoms(s, text, 0, len(s), lang, ref=ref)
    previous_end = 0
    for index, atom in enumerate(atoms):
        if atom.start < previous_end:
            continue
        expression = _expression(atoms, index, s, ref, deadline=deadline)
        if expression is None:
            continue
        first, last, span_start, span_end = expression
        clause_start = _clause_start(s, text, span_start)
        rest = s[span_end : span_end + CLAUSE_MAX_CHARS]
        if _date_dot(text, span_end):
            rest = " " + rest[1:]
        yield _Located(
            first,
            last,
            atom,
            span_start,
            span_end,
            before=s[max(previous_end, clause_start) : span_start],
            after=_AFTER_BREAK_RE.split(rest)[0],
            clause=s[clause_start:span_start],
            order_heading=_in_order_heading(s, span_start, span_end),
            ends_sentence=_ends_sentence(text, span_start, span_end),
            cell=_cell_above(s, span_start),
        )
        previous_end = span_end


def _located_expressions(
    text: str, reference: datetime, tz: tzinfo, lang: str | None
) -> list[tuple[DateExpression, int, int]]:
    """Return the date expressions in ``text`` with where each one is."""
    return [
        (
            DateExpression(
                found.start,
                found.end,
                deadline=_is_deadline(found.before, found.after, found.atom),
                other=found.order_heading
                or _is_other(found.before, found.after, found.atom),
                named=found.atom.kind == "date",
                weekday=found.atom.kind == "weekday"
                and found.span_end == found.atom.end,
            ),
            found.span_start,
            found.span_end,
        )
        for found in _located(text, reference, tz, lang)
    ]


def date_expressions(
    text: str, reference: datetime, tz: tzinfo, lang: str | None = None
) -> list[DateExpression]:
    """Return the dates and date ranges written in an e-mail, in order.

    Each one says whether its words make it a deadline (a date to collect,
    pay, return or be refunded by, or the end of a hold period) or another
    date that isn't a delivery date (an order, shipping, offer or
    superseded date, or the date a shop prints in parentheses after the
    order number). Words before a date belong to it only when no other
    date comes between them.
    """
    return [found for found, _, _ in _located_expressions(text, reference, tz, lang)]


def located_date_expressions(
    text: str, reference: datetime, tz: tzinfo, lang: str | None = None
) -> list[tuple[DateExpression, int, int]]:
    """Return ``date_expressions`` with the start and end offset of each.

    The offsets are those of ``text``: folding keeps one character per
    character.
    """
    return _located_expressions(text, reference, tz, lang)


# A sentence saying the customer receives the parcel on a day ("You'll
# receive your order today", "Recebe hoje a sua encomenda", "Sie werden Ihr
# Paket morgen erhalten") gives a delivery date too. The verb must be the
# customer's (the shop receiving the order is no delivery), what is received
# must be the parcel or the order, not an e-mail, a code or a tracking
# number, and the date must stand right next to them. Questions, negations,
# conditions ("if you order by 2 pm", "only if you are home"), offers
# ("Encomende hoje e receberá...", see find_delivery_eta) and imperatives
# ("Ontvang je pakket vandaag") state nothing.
RECEIVE_MAX_GAP_WORDS = 4
# Words between the verb and a date that comes before what is received.
RECEIVE_NEAR_WORDS = 2


@dataclass(frozen=True, slots=True)
class _ReceiveForm:
    """A verb form in which the customer receives something."""

    regex: re.Pattern[str]
    # The bare verb also takes a third person ("o vendedor recebe").
    third: bool = False
    # The verb comes before its subject ("Heute erhalten Sie"); with nothing
    # before it in the sentence it is a question or an imperative.
    inverted: bool = False
    # The infinitive that closes a split verb ("Sie werden ... erhalten").
    final: re.Pattern[str] | None = None


def _receive_verb(pattern: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![a-z'-])(?:{pattern})(?![a-z-])")


_DE_RECEIVE_FINAL = re.compile(
    r"(?<![a-z])(?:erhalten|bekommen)(?![a-z])(?!\s+(?:haben|hast|hat))"
)
_NL_RECEIVE_FINAL = re.compile(r"(?<![a-z])(?:ontvangen|krijgen)(?![a-z])(?!\s+hebben)")
_RECEIVE_FORMS = (
    _ReceiveForm(
        _receive_verb(
            r"(?:voce\s+)?(?:recebera|receberas|receberao|recebereis"
            r"|recebes|recebem|recebe)"
        ),
        third=True,
    ),
    _ReceiveForm(
        _receive_verb(
            r"(?:vai|vais|vao|ira|iras|irao|deve|deves|devem|devera|deveras"
            r"|deverao)\s+(?:receber|recebe-(?P<pro>lo|la|los|las))"
        ),
        third=True,
    ),
    _ReceiveForm(
        _receive_verb(
            r"(?:usted\s+)?(?:(?P<pro>lo|la|los|las)\s+)?(?:recibira|recibiras"
            r"|recibiran|recibireis|recibes|reciben|recibe)"
        ),
        third=True,
    ),
    _ReceiveForm(
        _receive_verb(r"(?:va|vas|van|vais)\s+a\s+recibir(?P<pro>lo|la|los|las)?"),
        third=True,
    ),
    _ReceiveForm(
        _receive_verb(
            r"(?:debe|debes|deben|deberia|deberias|deberian)\s+recibir"
            r"(?P<pro>lo|la|los|las)?"
        ),
        third=True,
    ),
    _ReceiveForm(
        _receive_verb(r"vous\s+(?:(?P<pro>le|la|les)\s+)?(?:recevrez|recevez)")
    ),
    _ReceiveForm(_receive_verb(r"tu\s+(?:(?P<pro>le|la|les)\s+)?(?:recevras|recois)")),
    _ReceiveForm(
        _receive_verb(
            r"vous\s+(?:allez|devriez|devrez|pourrez)\s+"
            r"(?:(?P<pro>le|la|les)\s+)?recevoir"
        )
    ),
    _ReceiveForm(
        _receive_verb(
            r"tu\s+(?:vas|devrais|devras|pourras)\s+(?:(?P<pro>le|la|les)\s+)?recevoir"
        )
    ),
    _ReceiveForm(
        _receive_verb(
            r"(?:(?P<pro>lo|la|li|le)\s+)?(?:riceverai|ricevera|riceverete|riceve)"
        ),
        third=True,
    ),
    _ReceiveForm(
        _receive_verb(r"(?:stai|sta|state)\s+per\s+ricever(?:e|(?P<pro>lo|la|li|le))"),
        third=True,
    ),
    _ReceiveForm(
        _receive_verb(
            r"(?:dovresti|dovrebbe|dovreste)\s+ricever(?:e|(?P<pro>lo|la|li|le))"
        ),
        third=True,
    ),
    _ReceiveForm(
        _receive_verb(r"(?:sie|du)\s+(?:erhalten|erhaltst|bekommen|bekommst)")
    ),
    _ReceiveForm(
        _receive_verb(r"erhalten\s+sie|erhaltst\s+du|bekommen\s+sie|bekommst\s+du"),
        inverted=True,
    ),
    _ReceiveForm(
        _receive_verb(r"(?:sie|du)\s+(?:werden|wirst|sollten|solltest)"),
        final=_DE_RECEIVE_FINAL,
    ),
    _ReceiveForm(
        _receive_verb(r"werden\s+sie|wirst\s+du|sollten\s+sie|solltest\s+du"),
        inverted=True,
        final=_DE_RECEIVE_FINAL,
    ),
    _ReceiveForm(_receive_verb(r"(?:je|jij|u)\s+(?:ontvangt|krijgt)")),
    _ReceiveForm(
        _receive_verb(r"(?:ontvang|krijg)\s+(?:je|jij)|(?:ontvangt|krijgt)\s+u"),
        inverted=True,
    ),
    _ReceiveForm(
        _receive_verb(r"(?:je|jij|u)\s+(?:zult|zal|gaat|zou|zoudt)"),
        final=_NL_RECEIVE_FINAL,
    ),
    _ReceiveForm(
        _receive_verb(r"(?:zul|zal|ga|zou)\s+(?:je|jij)|(?:zult|gaat|zoudt)\s+u"),
        inverted=True,
        final=_NL_RECEIVE_FINAL,
    ),
    _ReceiveForm(
        _receive_verb(
            r"you(?:'ll|\s+will|\s+should|\s+shall)\s+"
            r"(?:receive|get|be\s+(?:receiving|getting))"
        )
    ),
    _ReceiveForm(
        _receive_verb(
            r"you(?:'re|\s+are)\s+(?:going\s+to\s+(?:receive|get)|receiving|getting)"
        )
    ),
)
_RECEIVE_NOUNS = (
    *("order", "orders", "parcel", "parcels", "package", "packages", "shipment"),
    *("shipments", "item", "items", "purchase", "purchases", "goods", "delivery"),
    "deliveries",
    *("encomenda", "encomendas", "pedido", "pedidos", "compra", "compras"),
    *("pacote", "pacotes", "artigo", "artigos", "produto", "produtos", "envio"),
    *("envios", "entrega", "entregas"),
    *("paquete", "paquetes", "articulo", "articulos", "producto", "productos"),
    *("colis", "commande", "commandes", "paquet", "paquets", "article"),
    *("articles", "achat", "achats"),
    *("paket", "pakete", "packchen", "sendung", "sendungen", "bestellung"),
    *("bestellungen", "lieferung", "lieferungen", "ware", "waren", "artikel"),
    *("ordine", "ordini", "pacco", "pacchi", "spedizione", "spedizioni"),
    *("articolo", "articoli", "acquisto", "acquisti", "prodotto", "prodotti"),
    *("collo", "colli"),
    *("pakket", "pakketten", "pakje", "pakjes", "bestelling", "bestellingen"),
    *("zending", "zendingen", "artikelen"),
)
_RECEIVE_DETERMINERS = (
    *("your", "the", "this", "these", "a", "an", "all your"),
    *("a sua", "o seu", "as suas", "os seus", "a tua", "o teu", "as tuas"),
    *("os teus", "a vossa", "o vosso", "as vossas", "os vossos", "o", "as"),
    *("os", "uma", "um", "esta", "este", "estas", "estes", "sua", "seu"),
    *("suas", "seus", "tua", "teu", "tuas", "teus"),
    *("su", "sus", "tu", "tus", "el", "la", "los", "las", "un", "una"),
    *("estos", "vuestro", "vuestra", "vuestros", "vuestras"),
    *("votre", "vos", "ton", "ta", "tes", "le", "les", "une", "ce", "cet"),
    *("cette", "ces"),
    *("ihr", "ihre", "ihren", "dein", "deine", "deinen", "das", "die", "den"),
    *("ein", "eine", "einen", "diese", "dieses", "diesen"),
    *("il tuo", "la tua", "i tuoi", "le tue", "il suo", "la sua", "i suoi"),
    *("le sue", "il vostro", "la vostra", "i vostri", "le vostre", "il", "lo"),
    *("i", "gli", "uno", "questo", "questa", "questi", "queste"),
    *("je", "jouw", "uw", "het", "de", "een", "dit", "deze", "jullie"),
)
# What is received, right after the verb or the date: "your order", "a sua
# nova encomenda", "l'article".
_RECEIVE_OBJECT_RE = re.compile(
    rf"[\s,]*(?:(?:{_alternation(_RECEIVE_DETERMINERS)})\s+|l')"
    rf"(?:[a-z]+\s+)?(?:{_alternation(_RECEIVE_NOUNS)})(?![a-z])"
)
# "your order number", "the parcel's tracking link", "the order-status page".
_RECEIVE_NOT_PARCEL_RE = re.compile(
    r"'s(?![a-z])|-(?=[a-z])|\s+(?:number|numbers|confirmation|confirmations"
    r"|tracking|details|detail|update|updates|status|code|codes|receipt|receipts"
    r"|invoice|invoices|email|emails|e-mail|mail|sms|text|notification"
    r"|notifications|link|links|id|reference|info|information|summary|history"
    r"|label|labels|date|dates|time|times|window|slot|estimate|notice|reminder"
    r"|survey|review|feedback|refund)(?![a-z])"
)
_RECEIVE_NOUN_RE = re.compile(rf"(?<![a-z])(?:{_alternation(_RECEIVE_NOUNS)})(?![a-z])")
# Things a pronoun may stand for that aren't the parcel.
_RECEIVE_OTHER_THINGS = (
    *("e-mail", "mail", "sms", "code", "codigo", "codice", "number", "numero"),
    *("link", "notification", "notificacao", "notificacion", "mensagem"),
    *("mensaje", "message", "messaggio", "bericht", "confirmation"),
    *("confirmacao", "confirmacion", "conferma", "bevestiging", "invoice"),
    *("fatura", "factura", "facture", "fattura", "factuur", "receipt"),
    *("recibo", "tracking", "update", "refund", "reembolso", "voucher"),
)
_RECEIVE_OTHER_THING_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_RECEIVE_OTHER_THINGS)})(?![a-z])"
    # German compounds: Versandbestatigung, Textnachricht, Sendungsnummer.
    r"|bestatigung|nachricht|nummer|rechnung"
)
_RECEIVE_IT_RE = re.compile(r"\s+(?:it|them)(?![a-z'])")
_RECEIVE_CONDITION_RE = re.compile(
    r"(?<![a-z])(?:if|when|whenever|once|unless|quando|caso|cuando|quand"
    r"|lorsque|lorsqu|des\s+que|appena|wenn|sobald|falls|sofern|nachdem|zodra"
    r"|wanneer|indien|mits|nadat)(?![a-z])"
    r"|(?:\A|,)\s*(?:se|si)(?![a-z])"
)
# "Order by 2 pm and you'll get it tomorrow": an offer, not a delivery date.
_RECEIVE_ORDER_BY_RE = re.compile(
    r"(?<![a-z])(?:ate|antes\s+d[aeo]s?|before|by|until|hasta|entro|bis|vor"
    r"|voor|avant)\s+(?:(?:as|a|las|la|le|ore|o|den|de)\s+)?\d{1,2}"
    r"(?:[:h.]\d{2}\s*(?:uhr|uur|h|am|pm|u)?|\s*(?:uhr|uur|h|am|pm|u))(?![a-z\d])"
)
_IF_AFTER_RE = re.compile(
    r"[\s,]*(?:if|unless|provided|se|si(?!\s+prega)|caso|wenn|falls|sofern"
    r"|indien|mits|als|sauf|salvo|tranne)(?![a-z])"
)
# "only if you are home", "mas apenas se", "nur, wenn".
_ONLY_IF_AFTER_RE = re.compile(
    r"[\s,-]*(?:(?:but|mas|pero|mais|aber|ma|maar)[\s,]+)?"
    r"(?:only[\s,]+(?:if|when|once|provided)"
    r"|(?:apenas|so|somente|unicamente)[\s,]+(?:se|caso|quando)"
    r"|(?:solo|solamente|soltanto|unicamente)[\s,]+(?:si|cuando|se|quando)"
    r"|(?:seulement|uniquement)[\s,]+(?:si|quand|lorsque|lorsqu(?='))"
    r"|nur[\s,]+(?:wenn|falls|sofern)"
    r"|(?:alleen|enkel|slechts)[\s,]+(?:als|indien|wanneer|zodra))(?![a-z])"
)
_RECEIVE_NEGATION_RE = re.compile(
    r"(?<![a-z])(?:not|nicht|kein|keine|keinen|keiner|niet|geen|nie|niemals"
    r"|nooit)(?![a-z])"
)
# A bare verb's own subject right before it: "o vendedor recebe", "la
# tienda recibe", "l'ufficio riceve".
_SUBJECT_DETERMINERS = frozenset(
    {
        *("o", "a", "os", "as", "um", "uma", "el", "la", "los", "las", "un"),
        *("una", "il", "lo", "i", "gli", "le", "seu", "sua", "seus", "suas"),
        *("su", "sus", "suo", "tuo", "teu", "tua", "nosso", "nossa", "nuestro"),
        *("nuestra", "nostro", "nostra"),
    }
)
# "Recebe a tua encomenda hoje" is an imperative; "Recebe a sua" isn't.
_IMPERATIVE_VERBS = frozenset({"recebe", "recibe"})
_INFORMAL_WORDS = frozenset({"tua", "teu", "tuas", "teus", "tu", "tus"})
# "am 20. November": a German day's own full stop ends no sentence.
_MONTH_AFTER_DOT_RE = re.compile(rf"\.\s+(?:{_MONTH})(?![a-z])")
# The only words that may stand around a date opening the sentence: "E
# hoje, vai receber", "Already tomorrow morning you'll get", "Am Freitag
# erhalten Sie". So "Envio hoje, receberá a sua encomenda" or "Order today
# and you'll get your parcel" give no date.
_OPENING_WORDS = frozenset(
    {
        # Connectives.
        *("and", "but", "so", "then", "e", "mas", "entao", "y", "pero"),
        *("luego", "et", "mais", "alors", "puis", "und", "aber", "dann", "en"),
        *("maar", "dan", "ed", "ma", "poi", "quindi"),
        # Before a day.
        *("on", "the", "from", "no", "na", "em", "dia", "a", "o", "ao", "el"),
        *("al", "le", "au", "am", "ab", "den", "der", "il", "op", "de", "het"),
        *("vanaf", "in"),
        # Adverbs.
        *("already", "also", "ja", "tambem", "ya", "tambien", "deja", "aussi"),
        *("schon", "bereits", "auch", "gia", "anche", "ook"),
        # Times of day.
        *("morning", "afternoon", "evening", "manha", "tarde", "noite"),
        *("manana", "noche", "por", "la", "matin", "apres", "midi", "soir"),
        *("fruh", "vormittag", "nachmittag", "abend", "mattina", "pomeriggio"),
        *("sera", "ochtend", "middag", "avond"),
    }
)


def _breaks_clause(s: str, text: str, match: re.Match[str]) -> bool:
    """Return True when a clause break ends the sentence."""
    if match.group(0)[0] != ".":
        return True
    end = match.end()
    if "\n" in match.group(0) or end >= len(text):
        return True
    if not text[end].isupper():
        return False
    return not (
        match.start() > 0
        and s[match.start() - 1].isdigit()
        and _MONTH_AFTER_DOT_RE.match(s, match.start())
    )


def _receive_clause(s: str, text: str, pos: int) -> tuple[int, int]:
    """Return the bounds of the sentence around ``pos``."""
    start = max(0, pos - CLAUSE_MAX_CHARS)
    for match in _CLAUSE_BREAK_RE.finditer(s, start, pos):
        if _breaks_clause(s, text, match):
            start = match.end()
    end = min(len(s), pos + CLAUSE_MAX_CHARS)
    for match in _CLAUSE_BREAK_RE.finditer(s, pos, end):
        if _breaks_clause(s, text, match):
            return start, match.start()
    return start, end


def _receive_object(s: str, pos: int) -> re.Match[str] | None:
    """Return the parcel or order received, when it starts at ``pos``."""
    found = _RECEIVE_OBJECT_RE.match(s, pos)
    if (
        found is None
        or _RECEIVE_NOT_PARCEL_RE.match(s, found.end())
        or any(word in _FREE_WORDS for word in _WORD_RE.findall(found.group(0)))
    ):
        return None
    return found


def _names_parcel(s: str, pos: int) -> bool:
    """Return True when a pronoun at ``pos`` stands for a parcel or an order.

    That is the last thing named before it in the paragraph.
    """
    start = max(0, pos - CLAUSE_MAX_CHARS)
    paragraph = s.rfind("\n\n", start, pos)
    if paragraph >= 0:
        start = paragraph + 2
    nouns = list(_RECEIVE_NOUN_RE.finditer(s, start, pos))
    return bool(nouns) and not _RECEIVE_OTHER_THING_RE.search(s, nouns[-1].end(), pos)


def _has_subject(words: list[str]) -> bool:
    """Return True when the words before a bare verb end in another subject."""
    if not words:
        return False
    if words[-1].startswith("l'"):
        return True
    return (
        len(words) >= 2
        and words[-2] in _SUBJECT_DETERMINERS
        and not any(char.isdigit() for char in words[-1])
    )


def _date_after(
    atoms: list[_Atom], s: str, ref: date, pos: int, end: int, max_gap: int
) -> tuple[Eta, int] | None:
    """Return the date within ``max_gap`` words after ``pos``, and its end."""
    later = [atom for atom in atoms if atom.start >= pos]
    if not later or (expression := _expression(later, 0, s, ref)) is None:
        return None
    gap = s[pos : min(later[0].start, expression[2])]
    if _OTHER_DATE_RE.search(gap) or len(_WORD_RE.findall(gap)) > max_gap:
        return None
    return _eta_of(later, expression, s, pos, end), expression[3]


def _date_before(
    atoms: list[_Atom], s: str, ref: date, start: int, pos: int, end: int
) -> Eta | None:
    """Return a date that opens the sentence right before the verb at ``pos``.

    "Hoje, vai receber a sua encomenda", "Heute erhalten Sie Ihr Paket".
    """
    found = None
    covered = -1
    for index, atom in enumerate(atoms):
        if atom.start >= pos:
            break
        if atom.start < covered:
            continue
        expression = _expression(atoms, index, s, ref)
        if expression is None:
            continue
        covered = expression[3]
        if expression[3] <= pos:
            found = expression
    if found is None:
        return None
    around = (
        _WORD_RE.findall(s[start : found[2]]),
        _WORD_RE.findall(s[found[3] : pos]),
    )
    if any(
        len(words) > RECEIVE_NEAR_WORDS or not _OPENING_WORDS.issuperset(words)
        for words in around
    ):
        return None
    return _eta_of(atoms, found, s, found[2], end)


def _words_end(s: str, pos: int, count: int, limit: int) -> int:
    """Return where the ``count`` words after ``pos`` end, at most ``limit``."""
    end = pos
    for match in _WORD_RE.finditer(s, pos, limit):
        end = match.end()
        count -= 1
        if not count:
            break
    return end


def _date_next_to(
    atoms: list[_Atom],
    s: str,
    ref: date,
    bounds: tuple[int, int],
    verb_start: int,
    pos: int,
) -> tuple[Eta, int] | None:
    """Return the date after what is received, or one opening the sentence.

    ``pos`` is where what is received ends; ``bounds`` are the sentence's.
    Also returns where the phrase ends.
    """
    start, end = bounds
    if after := _date_after(atoms, s, ref, pos, end, RECEIVE_MAX_GAP_WORDS):
        return after
    if eta := _date_before(atoms, s, ref, start, verb_start, end):
        return eta, pos
    return None


def _received_on(
    s: str,
    text: str,
    ref: date,
    verb: re.Match[str],
    form: _ReceiveForm,
    lang: str | None,
) -> Eta | None:
    """Return the day a receive verb says the customer receives the parcel.

    A sentence that ends in a colon, as a label, has its date on the next
    line ("Receberá o seu envio:\nquarta-feira 30 de dezembro - segunda-feira
    4 de janeiro").
    """
    start, end = _receive_clause(s, text, verb.start())
    if (
        s.startswith("\n", end)
        and s[start:end].rstrip().endswith(":")
        and (following := _next_line(s, end))
    ):
        end = following[1]
    before = s[start : verb.start()]
    words = _WORD_RE.findall(before)
    if (
        s.startswith("?", end)
        or _negated(s, verb.start())
        or _RECEIVE_CONDITION_RE.search(before)
        or _RECEIVE_ORDER_BY_RE.search(before)
        or (form.inverted and not words)
        or (form.third and _has_subject(words))
    ):
        return None
    atoms = _find_atoms(s, text, start, end, lang, ref=ref)
    if not atoms:
        return None
    received = None
    it = _RECEIVE_IT_RE.match(s, verb.end())
    if verb.groupdict().get("pro") or it:
        if not _names_parcel(s, verb.start()):
            return None
        pos = it.end() if it else verb.end()
        found = _date_next_to(atoms, s, ref, (start, end), verb.start(), pos)
    elif received := _receive_object(s, verb.end()):
        found = _date_next_to(atoms, s, ref, (start, end), verb.start(), received.end())
    else:
        # The date comes first: "Recebe hoje a sua encomenda".
        after = _date_after(atoms, s, ref, verb.end(), end, RECEIVE_NEAR_WORDS)
        received = _receive_object(s, after[1]) if after else None
        found = (after[0], received.end()) if after and received else None
    if found is None:
        return None
    eta, phrase_end = found
    if received is not None and (
        _WORD_RE.findall(verb.group(0))[-1] in _IMPERATIVE_VERBS
        and _INFORMAL_WORDS.intersection(_WORD_RE.findall(received.group(0)))
    ):
        return None
    if form.final is not None:
        comma = s.find(",", phrase_end, end)
        final = form.final.search(s, verb.end(), comma if comma >= 0 else end)
        if final is None:
            return None
        phrase_end = max(phrase_end, final.end())
    tail = _words_end(s, phrase_end, 2, end)
    if (
        _RECEIVE_NEGATION_RE.search(s, verb.end(), tail)
        or _IF_AFTER_RE.match(s, phrase_end)
        or _only_if_at(s, phrase_end, lang, end)
    ):
        return None
    return eta


def _only_if_at(s: str, pos: int, lang: str | None, endpos: int) -> bool:
    """Return True when "only if" or one of its forms starts at ``pos``
    and ends by ``endpos``.

    Spanish "solo se" is reflexive ("Llega hoy, solo se necesita su firma"),
    not "only if".
    """
    found = _ONLY_IF_AFTER_RE.match(s, pos, endpos)
    return found is not None and not (lang == "es" and found.group(0).endswith("se"))


def _receive_eta(
    text: str, reference: datetime, tz: tzinfo, lang: str | None = None
) -> Eta | None:
    """Return the first day a sentence says the customer receives the parcel."""
    text = text[:MAX_FIND_CHARS]
    s = _prepare(text)
    ref = _reference_date(reference, tz)
    verbs = sorted(
        ((verb, form) for form in _RECEIVE_FORMS for verb in form.regex.finditer(s)),
        key=lambda found: found[0].start(),
    )
    for verb, form in verbs:
        if eta := _received_on(s, text, ref, verb, form, lang):
            return eta
    return None


# An offer promises a day to whoever orders now ("Encomende hoje e receberá
# a sua encomenda amanhã", "Prime members: order today, you'll receive your
# order tomorrow", "Si compras hoy, tu pedido llega mañana"). It says
# nothing about a parcel already ordered, so its sentence is skipped from
# the order verb, or the "if" before it, on; a date before still counts
# ("Arriving tomorrow - order more today!") unless the offer is its
# condition ("Get it tomorrow if you order within 3 hrs").
_OFFER_VERBS = (
    *("encomende", "encomendem", "compre", "comprem", "voce encomenda"),
    *("voce compra", "tu encomendas", "tu compras"),
    *("pida", "pidan", "pides"),
    *("commandez", "achetez", "tu commandes", "tu achetes"),
    *("bestelle", "bestellst", "kaufe", "kaufst", "bestellen sie"),
    *("kaufen sie", "sie bestellen", "sie kaufen"),
    *("ordina", "acquista", "compri", "tu ordini", "tu acquisti"),
    *("bestel", "bestelt", "koopt"),
)
_OFFER_VERB_RE = re.compile(
    rf"(?<![a-z'-])(?P<offer>{_alternation(_OFFER_VERBS)}"
    r"|(?<!thank\s)you\s+(?:order|buy|shop|purchase)"
    r"|(?:jetzt|heute|gleich|sofort)\s+(?:bestellen|kaufen)"
    r"|(?:vandaag|nu|meteen|direct)\s+(?:bestellen|kopen)"
    r"|place\s+(?:(?:your|an|a\s+new)\s+)?orders?"
    r"|(?:faca|efetue|efectue)\s+(?:ja\s+)?(?:(?:a\s+sua|o\s+seu|a\s+tua"
    r"|o\s+teu|uma|um|sua|seu)\s+)?(?:encomenda|pedido)"
    r"|(?:haz|haga|realiza|realice)\s+(?:(?:tu|su|un)\s+)?pedido"
    r"|passez\s+(?:(?:votre|une|ta)\s+)?commande"
    r"|(?:effettua|effettui)\s+(?:l'|(?:il\s+tuo|il\s+suo|un)\s+)?ordine"
    r"|plaats\s+(?:(?:je|uw|een)\s+)?bestelling)(?![a-z-])"
)
# These are nouns too ("Encomenda enviada", "Purchase confirmed"), so they
# make an offer only first in the sentence, or after a colon, a comma or a
# dash, and followed by a word such as "today", "now" or "by".
_OFFER_NOUN_VERBS = (
    *("order", "shop", "buy", "purchase", "encomenda", "compra", "peca"),
    *("pide", "commande", "achete", "kauf", "bestell", "ordini", "acquisti"),
    "koop",
)
_OFFER_WORDS = (
    *("today", "now", "tonight", "within", "by", "before", "until", "again"),
    *("yours", "it", "them", "more", "hoje", "agora", "ate", "antes"),
    *("dentro", "novamente", "hoy", "ahora", "hasta", "nuevamente"),
    *("aujourd'hui", "maintenant", "avant", "d'ici", "jusqu'a", "jusqu'au"),
    *("heute", "jetzt", "gleich", "bis", "innerhalb", "oggi", "ora"),
    *("adesso", "subito", "entro", "prima", "vandaag", "nu", "meteen"),
    *("voor", "binnen", "direct", "opnieuw"),
)
_OFFER_CONNECTIVES = (
    *("so", "just", "simply", "then", "and", "or", "e", "y", "et", "und"),
    *("en", "ed"),
)
# A status after them makes it no offer: "Order now on its way",
# "Encomenda agora a caminho".
_OFFER_STATUS_WORDS = (
    *("on its way", "on the way", "on their way", "in transit", "out", "is"),
    *("has", "was", "will", "shipped", "dispatched", "sent", "ready"),
    *("available", "delivered", "arriving", "complete", "completed"),
    *("confirmed", "processed", "processing", "packed", "received", "placed"),
    *("cancelled", "canceled", "a caminho", "em transito", "foi", "enviada"),
    *("enviado", "expedida", "expedido", "pronta", "pronto", "disponivel"),
    *("entregue", "confirmada", "confirmado", "recebida", "recebido"),
    *("cancelada", "cancelado", "en camino", "en transito", "fue", "listo"),
    *("lista", "disponible", "entregado", "entregada", "recibido"),
    *("recibida", "en route", "en cours", "est", "expediee", "expedie"),
    *("prete", "livree", "confirmee", "recue", "annulee", "unterwegs", "ist"),
    *("wurde", "versandt", "verschickt", "bereit", "zugestellt", "bestatigt"),
    *("storniert", "in viaggio", "in consegna", "in transito", "spedito"),
    *("spedita", "consegnato", "consegnata", "confermato", "confermata"),
    *("annullato", "onderweg", "wordt", "werd", "verzonden", "klaar"),
    *("bezorgd", "afgeleverd", "bevestigd", "geannuleerd"),
)
_OFFER_IMPERATIVE_RE = re.compile(
    r"(?:\A[^a-z0-9]*|[:,(-]\s*)"
    rf"(?:(?:{_alternation(_OFFER_CONNECTIVES)})\s+)?"
    rf"(?P<offer>(?:{_alternation(_OFFER_NOUN_VERBS)})\s+"
    rf"(?:{_alternation(_OFFER_WORDS)})(?![a-z])"
    rf"(?!\s+(?:{_alternation(_OFFER_STATUS_WORDS)})(?![a-z]))"
    r"|(?:peca|pide)\s+(?:ja|ya)(?![a-z]))"
)
# "if you order" is an offer too: "Se encomendar hoje, a sua encomenda
# chega amanhã", "Wenn Sie bis 14 Uhr bestellen, ...". It starts at "if",
# since German and Dutch put the date before the verb ("als je vandaag
# bestelt").
_OFFER_IF_RES = tuple(
    re.compile(
        rf"(?<![a-z])(?P<offer>(?:{conditions})\s+{between}(?:{verbs}))(?![a-z-])"
    )
    for conditions, between, verbs in (
        ("se|caso|quando", r"(?:voce\s+)?", "encomendar|comprar|pedir"),
        (
            "si|cuando",
            "",
            r"compras|compra|pides|pide|haces\s+tu\s+pedido"
            r"|realizas\s+tu\s+pedido",
        ),
        ("se|quando", "", "ordini|acquisti|compri|ordina|acquista|compra"),
        (
            "wenn|falls|sobald",
            r"(?:sie|du)\s+(?:[a-z0-9:.']+\s+){0,4}?",
            "bestellen|bestellst|kaufen|kaufst",
        ),
        (
            "als|indien|wanneer|zodra",
            r"(?:je|jij|u)\s+(?:[a-z0-9:.']+\s+){0,4}?",
            "bestelt|koopt",
        ),
    )
)
_OFFER_RES = (_OFFER_VERB_RE, _OFFER_IMPERATIVE_RE, *_OFFER_IF_RES)
# How far after "if" its order verb may start ("if you order", "wenn Sie
# bis 14 Uhr bestellen").
_OFFER_IF_GAP = 40
# A date's condition: "only if", or "if" or "when" with an order verb.
_OFFER_CONDITION_RE = re.compile(
    r"[\s,]*(?:if|when|once|se|caso|quando|si|cuando|quand|lorsque|lorsqu"
    r"|wenn|falls|sofern|sobald|als|indien|wanneer|zodra)(?![a-z])"
)
# Up to three words may come between: "komt morgen aan als je vandaag
# bestelt", "arrives tomorrow morning if you order now". A conjunction
# starts another clause ("arrives tomorrow and, if you order more today,
# ...").
_CONDITION_GAP_WORDS = 3
_CONDITION_CONJUNCTIONS = (
    *("and", "or", "but", "then", "so", "e", "ed", "ou", "mas", "y", "o"),
    *("u", "pero", "et", "mais", "und", "oder", "aber", "sowie", "ma"),
    *("oppure", "en", "of", "maar"),
)
_CONDITION_GAP_RE = re.compile(
    rf"\s+(?!(?:{_alternation(_CONDITION_CONJUNCTIONS)})(?![a-z]))[a-z0-9:'-]+"
)


def _offer_spans(s: str, text: str) -> list[tuple[int, int]]:
    """Return where offers run in ``text`` (prepared as ``s``): from the
    order verb, or the "if" before it, to the end of its sentence."""
    bounds = [
        (match.start(), match.end())
        for match in _CLAUSE_BREAK_RE.finditer(s)
        if _breaks_clause(s, text, match)
    ]
    spans = []
    start = 0
    for end, after in [*bounds, (len(s), len(s))]:
        clause = s[start:end]
        offers = [
            found.start("offer")
            for regex in _OFFER_RES
            if (found := regex.search(clause))
        ]
        if offers:
            offer = start + min(offers)
            spans.append((offer, min(end, offer + CLAUSE_MAX_CHARS)))
        start = after
    return spans


def _conditional(
    s: str, text: str, end: int, offers: list[tuple[int, int]], lang: str | None
) -> bool:
    """Return True when a condition follows the date that ends at ``end``:
    "only if" ("Llega hoy solo si estás en casa"), or "if" with an order
    verb ("Get it tomorrow if you order within 3 hrs")."""
    stop = _receive_clause(s, text, end)[1]
    pos = end
    for _ in range(_CONDITION_GAP_WORDS + 1):
        if _only_if_at(s, pos, lang, stop):
            return True
        if found := _OFFER_CONDITION_RE.match(s, pos, stop):
            return any(
                found.start() <= start <= found.end() + _OFFER_IF_GAP
                for start, _ in offers
            )
        if (word := _CONDITION_GAP_RE.match(s, pos, stop)) is None:
            return False
        pos = word.end()
    return False


def find_delivery_eta(
    text: str, reference: datetime, tz: tzinfo, lang: str | None = None
) -> Eta | None:
    """Find a delivery date like :func:`find_eta`, skipping other dates.

    Deadlines and order, shipping, offer or superseded dates are blanked
    out first, so a delivery phrase never takes them ("Entrega prevista
    para 20/11 foi adiada. Nova data: 24/11" gives 24/11). So are dates
    with a condition after them ("today only if you are home", "tomorrow
    if you order today") and offers, from the order verb to the end of the
    sentence ("Order today and you'll get it tomorrow"). A sentence saying
    the customer receives the parcel on a day gives a delivery date too
    ("Receberá a sua encomenda hoje", "You'll get your parcel today").
    """
    text = text[:MAX_FIND_CHARS]
    s = _prepare(text)
    offers = _offer_spans(s, text)
    chars = list(text)
    for found, start, end in _located_expressions(text, reference, tz, lang):
        if found.deadline or found.other or _conditional(s, text, end, offers, lang):
            chars[start:end] = " " * (end - start)
    for start, end in offers:
        chars[start:end] = " " * (end - start)
    blanked = "".join(chars)
    return find_eta(blanked, reference, tz, lang) or _receive_eta(
        blanked, reference, tz, lang
    )


# Collect-by dates (see find_collect_by). A stem's group says what a
# deadline is for; expiry stems ("valid until") say nothing.
_COLLECT_PURPOSE_RE = re.compile(
    rf"{_alternation((*_COLLECT_STEMS, *_HOLD_STEMS))}"
    rf"|{_alternation(_COLLECT_WORDS)}"
)
_AVAILABLE_PURPOSE_RE = re.compile(_alternation((*_AVAILABLE_STEMS, *_READY_STEMS)))
_EXPIRE_PURPOSE_RE = re.compile(_alternation(_EXPIRE_STEMS))
# With "by" rather than "until", an available parcel's date is when it
# arrives ("will be available for collection by Tuesday", "sarà
# disponibile per il ritiro entro il 23/06"), not the last day to collect.
_BY_WORDS = (
    "by",
    "before",
    "no later than",
    "at the latest",
    "antes de",
    "antes do",
    "antes da",
    "o mais tardar",
    "antes del",
    "a mas tardar",
    "spatestens",
    "bis spatestens",
    "vor",
    "avant",
    "au plus tard",
    "entro",
    "prima del",
    "prima di",
    "al piu tardi",
    "voor",
    "uiterlijk",
)
_BY_END_RE = re.compile(
    rf"(?<![a-z'/])(?:{_alternation(_BY_WORDS)})"
    rf"(?:\s+{_LIMIT_FILLERS})*\s*[,:]?\s*\Z"
)
# These name a collect deadline on their own.
_COLLECT_NOUNS = (
    "prazo de levantamento",
    "prazo para levantamento",
    "prazo para levantar",
    "prazo de recolha",
    "plazo de recogida",
    "plazo para recoger",
    "collection deadline",
    "pickup deadline",
    "pick-up deadline",
    "abholfrist",
    "lagerfrist",
    "aufbewahrungsfrist",
    "delai de retrait",
    "termine per il ritiro",
    "termine di giacenza",
    "ophaaltermijn",
    "bewaartermijn",
    "uiterste ophaaldatum",
)
_COLLECT_NOUN_RE = re.compile(rf"(?<![a-z])(?:{_alternation(_COLLECT_NOUNS)})(?![a-z])")
# "Available until" is a collect deadline only for a parcel or at a
# pickup point, never for an offer.
_PICKUP_CONTEXT = (
    "encomenda",
    "encomendas",
    "pacote",
    "objeto",
    "envio",
    "paquete",
    "parcel",
    "package",
    "shipment",
    "paket",
    "sendung",
    "colis",
    "pacco",
    "spedizione",
    "pakket",
    "zending",
    "locker",
    "cacifo",
    "taquilla",
    "packstation",
    "paketshop",
    "parcelshop",
    "point relais",
    "armadietto",
    "pakketpunt",
    "servicepunt",
    "access point",
)
_PICKUP_CONTEXT_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_PICKUP_CONTEXT)})(?![a-z])"
    rf"|(?<![a-z])(?:{_COLLECT_PURPOSE_RE.pattern})"
)
_PROMO_RE = re.compile(
    r"%|(?<![a-z])(?:desconto|descuento|discount|rabatt|remise|reduction|sconto"
    r"|korting|cupao|cupom|cupon|coupon|gutschein|voucher|saldos|promo[a-z]*"
    r"|oferta|offer|angebot|offre|offerta|aanbieding)(?![a-z])"
)
_WORD_END_RE = re.compile(r"[a-z0-9']*")
# A pickup point keeps a parcel for days or weeks, never months.
MAX_COLLECT_DAYS = 30


def _purpose(word: str) -> str | None:
    """Return what a deadline stem is for: collect, available or other."""
    if _COLLECT_PURPOSE_RE.fullmatch(word):
        return "collect"
    if _AVAILABLE_PURPOSE_RE.fullmatch(word):
        return "available"
    if _EXPIRE_PURPOSE_RE.fullmatch(word):
        return None
    return "other"


def _purposes(s: str) -> list[tuple[int, int, str]]:
    """Return (word start, word end, purpose) for each deadline stem in ``s``."""
    found = []
    for match in _PURPOSE_STEM_RE.finditer(s):
        purpose = _purpose(" ".join(match.group(0).split()))
        if purpose is not None:
            end = _WORD_END_RE.match(s, match.end())
            found.append((match.start(), end.end() if end else match.end(), purpose))
    return found


def _nearest_purpose(tail: str, following: str) -> str | None:
    """Return the purpose of the deadline stem a date belongs to.

    ``tail`` ends at the date and ``following`` starts after it. The last
    stem in the date's own words, after the clause's last comma, is its
    purpose ("Collect it by 9 December and pay the duties by 5 December":
    collect for the 9th, pay for the 5th); else the nearest, a tie going
    to the words before the date.
    """
    if own := _purposes(tail.rsplit(",", 1)[-1]):
        return own[-1][2]
    before = _purposes(tail)
    after = _purposes(following)
    if not before and not after:
        return None
    if not after:
        return before[-1][2]
    if not before:
        return after[0][2]
    before_gap = len(_WORD_RE.findall(tail[before[-1][1] :]))
    after_gap = len(_WORD_RE.findall(following[: after[0][0]]))
    return before[-1][2] if before_gap <= after_gap else after[0][2]


def _collect_purpose(purpose: str | None, context: str, pickup: bool) -> bool | None:
    """Return True for a collect deadline, False for another, None if unsure."""
    if purpose is None:
        return None
    if purpose == "available":
        return pickup or bool(_PICKUP_CONTEXT_RE.search(context))
    return purpose == "collect"


def _limited(found: _Located) -> bool:
    """Return True when a limit word or a number of days makes an end date."""
    if _LIMIT_END_RE.search(found.before):
        return True
    atom = found.atom
    return atom.kind == "span" and (
        atom.within or atom.bare or bool(_PERIOD_END_RE.search(found.before))
    )


def _arrives_by(found: _Located) -> bool:
    """Return True when a date says by when an available parcel arrives."""
    if not _BY_END_RE.search(found.before):
        return False
    near = _after_anchor(found.clause).rsplit(",", 1)[-1]
    following = found.after.split(",", 1)[0]
    return any(
        purpose == "available"
        for _, _, purpose in (*_purposes(near), *_purposes(following))
    )


def _collect_cell(cell: str) -> bool:
    """Return True for a table's heading of the last day to collect.

    "Prazo de levantamento", "Collect by", "Fecha límite de recogida".
    """
    if not cell:
        return False
    if _COLLECT_NOUN_RE.search(cell):
        return True
    own = _purposes(cell)
    return bool(
        own
        and own[-1][2] == "collect"
        and (_LIMIT_END_RE.search(cell) or _DEADLINE_NOUN_RE.search(cell))
    )


def _collects(found: _Located, pickup: bool) -> bool:
    """Return True when the words around a date make it a collect-by date."""
    context = f"{found.clause} {found.after}"
    if _PROMO_RE.search(context):
        return False
    tail = _last_words(_after_anchor(found.before), DEADLINE_MAX_WORDS)
    if _COLLECT_NOUN_RE.search(tail) or _collect_cell(found.cell):
        return True
    if _arrives_by(found):
        return False
    following = (
        "" if found.ends_sentence else _first_words(found.after, AFTER_MAX_WORDS)
    )
    own = _purposes(tail.rsplit(",", 1)[-1])
    # "Abholbar vom 12.12. bis 22.12.": a range for collecting ends on its
    # last day; so does one with the word after it ("Vom 12.12. bis 22.12.
    # abholbar").
    if found.start != found.end and own and own[-1][2] == "collect":
        return True
    if (
        found.start != found.end
        and not own
        and (later := _purposes(following))
        and later[0][2] == "collect"
        and not (
            _STRONG_RE.search(following, 0, later[0][0])
            or _WEAK_RE.search(following, 0, later[0][0])
        )
    ):
        return True
    if _is_deadline(found.before, found.after, found.atom, ready=True):
        purpose = _nearest_purpose(tail, following)
        verdict = _collect_purpose(purpose, context, pickup)
        if verdict is not None:
            return verdict
        # A pickup notice's only deadline ("Data limite: 30/06") is its own.
        if pickup:
            return True
    if not _limited(found) or _purposes(tail) or _purposes(following):
        return False
    # "disponível para levantamento a partir de amanhã, 18/06, durante 10
    # dias úteis": the clause's last stem says what the period is for, or
    # else its first one after the date ("ligt tot 26 juni klaar om op te
    # halen") unless a delivery phrase comes first.
    stems = _purposes(_after_anchor(found.clause))
    if stems:
        return bool(_collect_purpose(stems[-1][2], context, pickup))
    later = _purposes(found.after)
    if not later:
        # A pickup notice's own period, said with no word for it ("A
        # encomenda fica no cacifo durante 3 dias"); not a delivery's.
        return pickup and not any(
            regex.search(text)
            for regex in (_STRONG_RE, _WEAK_RE, _DELIVERS_RE)
            for text in (found.clause, found.after)
        )
    if _STRONG_RE.search(found.after, 0, later[0][0]) or _WEAK_RE.search(
        found.after, 0, later[0][0]
    ):
        return False
    return bool(_collect_purpose(later[0][2], context, pickup))


def find_collect_by(
    text: str,
    reference: datetime,
    tz: tzinfo,
    lang: str | None = None,
    *,
    pickup: bool = False,
) -> date | None:
    """Return the last day to collect a parcel from a pickup point.

    Reads the deadline of a pickup notice in any of the 7 languages
    ("Levante até 24/06", "Collect by Friday", "Abholfrist: 26.06.",
    "à retirer avant le 27/06", "disponível durante 10 dias úteis"). Pay,
    return, refund and cancel deadlines, offers and other dates don't
    count; nor does a date more than 30 days after the e-mail. With
    ``pickup`` (the text says the parcel waits at a pickup point), a bare
    "available until" or deadline is the collect-by date too.
    """
    ref = _reference_date(reference, tz)
    for found in _located(text, reference, tz, lang, deadline=True):
        if not ref <= found.end <= ref + timedelta(days=MAX_COLLECT_DAYS):
            continue
        if _is_other(found.before, found.after, found.atom):
            continue
        if _collects(found, pickup):
            return found.end
    return None


# Pay-by dates of customs notices (see find_pay_by): CTT gives 20 days from
# the parcel's arrival in Portugal (CTT-C4 in the pickup and customs
# sources).
MAX_PAY_DAYS = 60
_PAY_PURPOSE_RE = re.compile(
    rf"{_alternation((*_PAY_STEMS, *_DUTY_STEMS))}|{_alternation(_PAY_WORDS)}"
)


_HOLD_PURPOSE_RE = re.compile(_alternation(_HOLD_STEMS))
# Labels of the last day to pay, at the end of the words before a date or
# in a table's heading cell above it, folded.
_PAY_LABEL_RE = re.compile(
    r"(?<![a-z])(?:"
    r"(?:prazo|data limite|dia limite|data-limite)(?: de| para o| do)? pagamento"
    r"|(?:pagar|pague|pagamento) ate"
    r"|payment (?:due date|deadline|due)|(?:payment )?due date"
    r"|pay (?:by|before|no later than)"
    r"|(?:fecha limite|fecha de vencimiento|plazo|vencimiento)(?: de| del| para el)? pago"
    r"|(?:pagar|pague|paga) (?:antes del?|hasta el)"
    r"|zahlungsfrist|zahlbar bis|zahlen bis|zahlung bis|fallig am"
    r"|(?:date limite|echeance)(?: de)? (?:paiement|reglement)|echeance"
    r"|(?:a )?payer avant(?: le)?"
    r"|scadenza(?: del)? pagamento|(?:da )?pagare entro(?: il)?|pagamento entro(?: il)?"
    r"|uiterste betaaldatum|betaaldatum|vervaldatum"
    r"|(?:te )?betalen (?:voor|tot)|betaal (?:voor|uiterlijk)"
    r"|(?:pagamento|pago)(?: [a-z]+){0,3} (?:efetuad|efectuad|realizad|feit|hech)[oa]"
    r" (?:ate(?: ao| a| o)?|antes d[eo]|hasta(?: el)?|antes del?)"
    r"|pagamento (?:va|deve essere|dovra essere) effettuat[oa] (?:entro(?: il)?|prima del)"
    r"|payment (?:must|should|has to|needs to) be (?:made|completed|received)"
    r" (?:by|before|no later than|not later than)"
    r"|(?:which|payment|amount|duties|taxes|charges|fees|it) (?:is|are) due"
    r" (?:by|before|on)|payable (?:by|before|until)"
    r"|zahlung (?:muss|sollte|ist)(?: [a-z]+)? (?:bis(?: zum| spatestens)?|spatestens)"
    r"|paiement (?:doit etre |sera )?effectue (?:avant(?: le)?|au plus tard(?: le)?)"
    r"|betaling (?:moet|dient)(?: [a-z]+)? (?:uiterlijk|voor|tot)"
    r")\s*[:\-\u2013]?\s*\Z"
)
# A limit word alone after a comma ("Pague os direitos aduaneiros, até 18 de
# dezembro"): the words before the comma say what the date is for, folded.
_LIMIT_ONLY_RE = re.compile(
    r"\A\s*(?:ate|ate ao|ate a|by|before|until|no later than|not later than|hasta(?: el)?"
    r"|antes del?|bis(?: zum| spatestens)?|spatestens(?: bis)?(?: zum)?|avant(?: le)?"
    r"|jusqu'(?:au|a)|au plus tard(?: le)?|entro(?: il)?|non oltre(?: il)?|uiterlijk"
    r"|voor|tot)\s*\Z"
)
# A preposition and its article right before a word make it the object of
# what comes before ("Pay the import duties for your delivery by 18
# December"), folded.
_FOR_BEFORE_RE = re.compile(
    r"(?<![a-z])(?:for|of|da|das|do|dos|de|del|della|dello|delle|fur|pour|per|voor|van)"
    r"(?:\s+(?:the|your|a|o|as|os|sua|seu|suas|seus|la|el|su|tu|die|der|das|den|ihre"
    r"|ihr|votre|vos|le|les|il|lo|tua|uw|je|het))?\s*\Z"
)
# A delivery verb between a date and its purpose makes it the delivery's
# day ("Pay now and we'll deliver by 14 December"), folded.
_DELIVERS_RE = re.compile(
    r"(?<![a-z])(?:deliver[a-z]*|entreg[a-z]*|liefer[a-z]*|zustell[a-z]*"
    r"|livr[a-z]*|consegn[a-z]*|bezorg[a-z]*)"
)
# Words right before paying that make it a condition, not a purpose
# ("after payment", "assim que o pagamento", "nach Zahlungseingang").
_AFTER_PAYING_RE = re.compile(
    r"(?<![a-z])(?:after|once|upon|apos|assim que|depois d[aeo]s?|tras|despues de"
    r"|una vez|nach|sobald|apres|des que|dopo|una volta|na|zodra)"
    r"(?:\s+(?:the|your|o|a|os|as|seu|sua|el|la|su|der|die|das|le|la|votre|il|lo"
    r"|het|de|uw))?\s*\Z"
)


def _pay_purpose(own: str) -> tuple[bool | None, int]:
    """Return whether the last deadline stem of a date's own words is to pay.

    None without one; with where the words after that stem start. Expiry
    and hold stems ("valid until", "held until … to pay") say nothing,
    paying after which something happens is a condition, not what the date
    is for, and a word after paying and its preposition is what's paid for
    ("Pay the import duties for your delivery by 18 December").
    """
    last: tuple[bool | None, int] = (None, 0)
    for match in _PURPOSE_STEM_RE.finditer(own):
        word = " ".join(match.group(0).split())
        if _EXPIRE_PURPOSE_RE.fullmatch(word) or _HOLD_PURPOSE_RE.fullmatch(word):
            continue
        paying = bool(_PAY_PURPOSE_RE.fullmatch(word))
        if paying and _AFTER_PAYING_RE.search(own, 0, match.start()):
            continue
        if not paying and last[0] and _FOR_BEFORE_RE.search(own, 0, match.start()):
            continue
        end = _WORD_END_RE.match(own, match.end())
        last = (paying, end.end() if end else match.end())
    return last


def _delivers(own: str, start: int) -> bool:
    """Return True when a delivery verb follows ``start`` in a date's words.

    Not a delivery noun after a preposition ("for your delivery").
    """
    return any(
        not _FOR_BEFORE_RE.search(own, 0, match.start())
        for match in _DELIVERS_RE.finditer(own, start)
    )


def find_pay_by(
    text: str, reference: datetime, tz: tzinfo, lang: str | None = None
) -> date | None:
    """Return the last day to pay what a carrier's customs notice says is due.

    Reads a deadline to pay in any of the 7 languages ("Pague até
    07/12/2026", "Pay by 7 December", "Fecha límite de pago: 07/12/2026",
    "Zahlungsfrist: 07.12.2026", "à payer avant le 07/12/2026", "da pagare
    entro il 07/12/2026", "betaal uiterlijk 7 december"), also as a
    table's cell under its heading; a bare deadline of the notice ("Data
    limite: 07/12/2026") is its own. Each date goes with the last deadline
    word in its own words, after the clause's last comma: in "Levante até
    22 de dezembro e pague até 18 de dezembro" the 18th is the one to pay
    by. Without one, the words right after it say, unless its sentence
    ended. A deadline to collect, return or cancel doesn't count, nor does a
    day of delivery ("Pay now and we'll deliver by 14 December", "after
    payment we deliver within 2 days"), a date before the e-mail or one
    more than 60 days after it.
    """
    text = text[:MAX_FIND_CHARS]
    ref = _reference_date(reference, tz)
    for found in _located(text, reference, tz, lang, deadline=True):
        if not ref <= found.end <= ref + timedelta(days=MAX_PAY_DAYS):
            continue
        words = _after_anchor(found.before, paid_for=True)
        tail = _last_words(words, DEADLINE_MAX_WORDS)
        # A label of the last day to pay is never another date's ("O
        # pagamento deve ser efetuado até 18/12/2026").
        if _PAY_LABEL_RE.search(tail) or _PAY_LABEL_RE.search(found.cell):
            return found.end
        if _is_other(found.before, found.after, found.atom):
            continue
        own = tail.rsplit(",", 1)[-1]
        if _LIMIT_ONLY_RE.match(own) and "," in tail:
            own = tail.rsplit(",", 2)[-2] + own
        paying, after = _pay_purpose(own)
        if paying is False or _delivers(own, after):
            continue
        if paying:
            if found.start != found.end or _is_deadline(
                found.before, found.after, found.atom, paid_for=True
            ):
                return found.end
            continue
        # No purpose of its own: a delivery phrase before it makes it the
        # delivery's day.
        if len(words) < len(found.before) or not _is_deadline(
            found.before, found.after, found.atom, paid_for=True
        ):
            continue
        following = (
            "" if found.ends_sentence else _first_words(found.after, AFTER_MAX_WORDS)
        )
        purposes = [
            match
            for match in _PURPOSE_STEM_RE.finditer(following)
            if not _AFTER_PAYING_RE.search(following, 0, match.start())
        ]
        if purposes:
            first = purposes[0]
            if not _DELIVERS_RE.search(
                following, 0, first.start()
            ) and _PAY_PURPOSE_RE.fullmatch(" ".join(first.group(0).split())):
                return found.end
            continue
        if _DEADLINE_NOUN_RE.search(tail):
            return found.end
    return None


# Next delivery attempts (see find_next_attempt).
_NEXT_ATTEMPT_PHRASES = (
    "nova tentativa",
    "proxima tentativa",
    "segunda tentativa",
    "voltaremos a tentar",
    "voltaremos a passar",
    "tentaremos novamente",
    "tentaremos de novo",
    "nova entrega",
    # pt and es.
    "proxima entrega",
    "nova data de entrega",
    "nuevo intento",
    "proximo intento",
    "segundo intento",
    "volveremos a intentar",
    "volveremos a intentarlo",
    "volvera a intentar",
    "volvera a intentarlo",
    "volveremos a pasar",
    "volvera a pasar",
    "intentaremos de nuevo",
    "intentaremos nuevamente",
    "nueva entrega",
    "nueva fecha de entrega",
    "nuevo reparto",
    "proximo reparto",
    "new attempt",
    "next attempt",
    "another attempt",
    "second attempt",
    "further attempt",
    "new delivery attempt",
    "next delivery attempt",
    "another delivery attempt",
    "second delivery attempt",
    "try again",
    "attempt again",
    "attempt delivery again",
    "redeliver",
    "re-deliver",
    "redelivery",
    "re-delivery",
    "next delivery",
    "new delivery date",
    "nachste zustellversuch",
    "nachster zustellversuch",
    "nachsten zustellversuch",
    "neue zustellversuch",
    "neuer zustellversuch",
    "neuen zustellversuch",
    "erneute zustellversuch",
    "erneuter zustellversuch",
    "erneuten zustellversuch",
    "zweite zustellversuch",
    "zweiter zustellversuch",
    "zweiten zustellversuch",
    "weitere zustellversuch",
    "weiterer zustellversuch",
    "weiteren zustellversuch",
    "erneut zustellen",
    "erneute zustellung",
    "neue zustellung",
    "nachste zustellung",
    "neuer zustelltermin",
    "neuen zustelltermin",
    "nachster zustelltermin",
    "nachsten zustelltermin",
    "neuer liefertermin",
    "neuen liefertermin",
    "versuchen es",
    "nouvelle tentative",
    "prochaine tentative",
    "deuxieme tentative",
    "nouvelle presentation",
    "nouvelle livraison",
    "prochaine livraison",
    "nouvelle date de livraison",
    "nouveau passage",
    "prochain passage",
    "reessaierons",
    "repasserons",
    "repassera",
    "nuovo tentativo",
    "prossimo tentativo",
    "secondo tentativo",
    "nuova consegna",
    "prossima consegna",
    "nuova data di consegna",
    "nuovo passaggio",
    "prossimo passaggio",
    "riproveremo",
    "ripasseremo",
    "ripassera",
    "ritenteremo",
    "sara ritentata",
    "verra ritentata",
    "proberen het",
    "nieuwe poging",
    "volgende poging",
    "tweede poging",
    "nieuwe bezorgpoging",
    "volgende bezorgpoging",
    "nieuwe bezorging",
    "volgende bezorging",
    "nieuwe bezorgdatum",
    "nieuwe bezorgdag",
    "volgende bezorgdag",
    "nieuwe leverdatum",
    "opnieuw bezorgen",
    "opnieuw aanbieden",
)
_NEXT_ATTEMPT_RE = re.compile(
    rf"(?<![a-z])(?:{_alternation(_NEXT_ATTEMPT_PHRASES)})(?![a-z])"
)
# Before or right after the phrase: "não haverá nova tentativa", "no
# further attempt", "ein weiterer Zustellversuch erfolgt nicht".
_ATTEMPT_NEGATIONS = frozenset(
    {
        "no",
        "not",
        "never",
        "won't",
        "wont",
        "cannot",
        "can't",
        "nao",
        "sem",
        "nenhuma",
        "nenhum",
        "nunca",
        "sin",
        "ninguna",
        "ningun",
        "kein",
        "keine",
        "keinen",
        "keiner",
        "nicht",
        "nie",
        "aucune",
        "aucun",
        "pas",
        "plus",
        "jamais",
        "non",
        "nessun",
        "nessuna",
        "nessuno",
        "geen",
        "niet",
        "nooit",
    }
)
# Before the phrase anywhere in its part of the sentence: "if you would
# like a new attempt".
_ATTEMPT_CONDITIONALS = frozenset(
    {"if", "should", "caso", "si", "wenn", "falls", "indien"}
)
# A request or an offer to book one is no planned attempt.
_ATTEMPT_REQUESTS = frozenset(
    {
        "please",
        "would",
        "want",
        "wish",
        "prefer",
        "can",
        "could",
        "may",
        "request",
        "schedule",
        "arrange",
        "book",
        "choose",
        "select",
        "pode",
        "solicite",
        "solicitar",
        "agende",
        "agendar",
        "reagende",
        "reagendar",
        "marque",
        "marcar",
        "pedir",
        "escolha",
        "peca",
        "deseja",
        "pretende",
        "prefere",
        "quer",
        "puede",
        "solicita",
        "pide",
        "pida",
        "programa",
        "programar",
        "reprograma",
        "reprogramar",
        "elige",
        "desea",
        "deseas",
        "quieres",
        "prefieres",
        "kann",
        "konnen",
        "beantragen",
        "anfordern",
        "buchen",
        "wahlen",
        "vereinbaren",
        "mochten",
        "wunschen",
        "peut",
        "pouvez",
        "demander",
        "demandez",
        "programmer",
        "programmez",
        "reprogrammer",
        "reprogrammez",
        "planifiez",
        "choisir",
        "choisissez",
        "souhaitez",
        "voulez",
        "preferez",
        "puo",
        "puoi",
        "richiedi",
        "richiedere",
        "chiedi",
        "chiedere",
        "prenota",
        "prenotare",
        "programmare",
        "riprogramma",
        "scegli",
        "desideri",
        "vuoi",
        "preferisci",
        "kan",
        "kunt",
        "aanvragen",
        "vraag",
        "plannen",
        "inplannen",
        "kies",
        "kiezen",
        "wilt",
        "wil",
    }
)
_ATTEMPT_SCOPE_RE = re.compile(r"[,.;:!?\n|()\u2022]")
ATTEMPT_WORDS_BEFORE = 4
ATTEMPT_WORDS_AFTER = 3
ATTEMPT_LABEL_WORDS = 10
# A next attempt is days away, never weeks.
MAX_ATTEMPT_DAYS = 14


def _planned_attempts(s: str) -> list[re.Match[str]]:
    """Return the next-attempt phrases in ``s`` that state a planned attempt."""
    found = []
    for match in _NEXT_ATTEMPT_RE.finditer(s):
        before = _ATTEMPT_SCOPE_RE.split(s[max(0, match.start() - 80) : match.start()])
        after = _ATTEMPT_SCOPE_RE.split(s[match.end() : match.end() + 60])
        scope = _WORD_RE.findall(before[-1])
        if any(w in _ATTEMPT_CONDITIONALS for w in scope):
            continue
        words = scope[-ATTEMPT_WORDS_BEFORE:]
        if any(w in _ATTEMPT_NEGATIONS or w in _ATTEMPT_REQUESTS for w in words):
            continue
        following = _WORD_RE.findall(after[0])[:ATTEMPT_WORDS_AFTER]
        if any(w in _ATTEMPT_NEGATIONS for w in following):
            continue
        found.append(match)
    return found


def _label_before(found: _Located, s: str) -> str:
    """Return the words that introduce a date: its clause, or the line above.

    "Next attempt:\\nMonday 22 June" puts the label on the line above.
    """
    words = _last_words(found.clause, ATTEMPT_LABEL_WORDS)
    if _WORD_RE.search(words):
        return words
    line_start = s.rfind("\n", 0, found.span_start)
    if line_start <= 0:
        return ""
    previous = s.rfind("\n", 0, line_start)
    return _last_words(s[previous + 1 : line_start], ATTEMPT_LABEL_WORDS)


def find_next_attempt(
    text: str,
    reference: datetime,
    tz: tzinfo,
    lang: str | None = None,
    eta_start: date | None = None,
) -> date | None:
    """Return the day of the next delivery attempt after a missed one.

    A date right after a new-attempt phrase in any of the 7 languages
    ("Nova tentativa: segunda-feira", "We'll try again on Monday",
    "Nouvelle livraison : lundi") gives it. A phrase with no date of its
    own takes ``eta_start``, the delivery date read from the e-mail.
    Negated phrases ("no further attempt") and offers to book one
    ("request a redelivery") don't count, nor do days before the e-mail or
    more than 14 days after it.
    """
    text = text[:MAX_FIND_CHARS]
    s = _prepare(text)
    planned = _planned_attempts(s)
    if not planned:
        return None
    ref = _reference_date(reference, tz)
    last = ref + timedelta(days=MAX_ATTEMPT_DAYS)
    for found in _located(text, reference, tz, lang):
        if not ref <= found.start <= last:
            continue
        if _is_other(found.before, found.after, found.atom):
            continue
        if _planned_attempts(_label_before(found, s)):
            return found.start
    if eta_start is not None and ref <= eta_start <= last:
        return eta_start
    return None


# Words right before a date that make it the first day a missed delivery's
# parcel can be collected at its point ("disponível para levantamento a partir
# de amanhã", "ab morgen abholbereit", "vanaf morgen af te halen"), folded;
# "da" only in Italian, where it isn't "of the".
_FROM_DAY_RE = re.compile(
    r"(?<![a-z])(?:a partir d[eoa]|a partire d(?:a|al|alla|ai)|desde(?: el)?|from"
    r"|as of|starting(?: from| on)?|ab(?: dem| der)?|des(?: le)?|a compter d[eu]"
    r"|vanaf|met ingang van)\s*[:,]?\s*\Z"
)
_FROM_DAY_IT_RE = re.compile(r"(?<![a-z])(?:da|dal|dalla)\s*\Z")
# A parcel waits to be collected from at most this many days after the e-mail.
MAX_AVAILABLE_DAYS = 7


def find_available_from(
    text: str, reference: datetime, tz: tzinfo, lang: str | None = None
) -> date | None:
    """Return the day a missed delivery's parcel can be collected from, if later.

    "O objeto vai ficar disponível para levantamento a partir de amanhã",
    "You can collect it from tomorrow", "Ab morgen liegt es zur Abholung
    bereit": a date right after a word for "from", with words in its clause
    or the few words after it that say the parcel can be collected then
    (see :func:`_collectable`). Not the e-mail's day or before, when it can
    be collected at once, nor more than a week after it.
    """
    ref = _reference_date(reference, tz)
    last = ref + timedelta(days=MAX_AVAILABLE_DAYS)
    for found in _located(text, reference, tz, lang):
        if found.atom.kind == "span" or not ref < found.start <= last:
            continue
        if not (
            _FROM_DAY_RE.search(found.before)
            or (lang == "it" and _FROM_DAY_IT_RE.search(found.before))
        ):
            continue
        following = (
            "" if found.ends_sentence else _first_words(found.after, DEADLINE_MAX_WORDS)
        )
        if _collectable(_after_anchor(found.clause), following):
            return found.start
    return None


# Nouns of availability, folded: they say when something can be looked up,
# not that the parcel can be collected ("consultar a disponibilidade da
# encomenda").
_AVAILABILITY_NOUN_RE = re.compile(
    r"(?:disponibilidad|disponibilit|availabilit|verfugbarkeit|beschikbaarheid)"
)


def _collectable(*parts: str) -> bool:
    """Return True when folded words say the parcel can be collected.

    A word of collecting it ("levantar", "recoger", "abholen", "retirer",
    "ritirare", "ophalen", "collect"), or of its being available with the
    parcel or a pickup point named ("Votre colis sera disponible en point
    relais"). Not a noun of availability ("A partir de amanhã poderá
    consultar a disponibilidade da encomenda"), nor something else
    available ("Ab morgen ist unser Kundenservice auch samstags verfügbar").
    """
    available = False
    for part in parts:
        for start, _end, purpose in _purposes(part):
            if purpose == "collect":
                return True
            if purpose == "available" and not _AVAILABILITY_NOUN_RE.match(part, start):
                available = True
    return available and any(_PICKUP_CONTEXT_RE.search(part) for part in parts)


_TIME = (
    r"(?P<{p}h>2[0-4]|[01]?\d)"
    r"(?:(?P<{p}sep>[:.h])(?P<{p}mi>[0-5]\d)|(?P<{p}hh>h)(?![a-z0-9]))?"
    r"(?:\s?(?P<{p}ap>[ap])\.?\s?m\.?(?![a-z]))?"
    r"(?:\s?(?P<{p}u>uhr|uur|hrs|hr|h|u)(?![a-z]))?"
)
_NOT_TIME_AFTER = (
    r"(?![\d:])(?![.,]\d)(?!\s*(?:€|eur|euro|usd|\$|£|gbp|chf|%|kg|cm|mm|km|min|minutes"
    r"|minutos|minuten|minuti|dias?|days?|tage|jours|giorni|dagen)(?![a-z]))"
)
_HOUR_ARTICLES = frozenset({"as", "las", "les", "le", "ore", "om"})
_TIME_RANGE_RE = re.compile(
    r"(?<![a-z0-9:.,/€$£])"
    r"(?:(?P<pre>between|entre|zwischen|tra|fra|tussen|from|dalle|das|de|von|van|du"
    r"|dal|desde)\s+)?"
    r"(?:(?P<art>the|as|las|les|le|ore|om|dem|den)\s+)?(?:ore\s+)?"
    + _TIME.format(p="a")
    + r"(?:\s*[-~]\s*|\s+(?:to|till|until|and|a|as|ao|e|y|et|und|bis|en|tot|al|alle"
    r"|hasta)\s+)(?:(?:as|las|les|le|ore|om|het)\s+)?(?:ore\s+)?"
    + _TIME.format(p="b")
    + _NOT_TIME_AFTER
)
_UNTIL_RE = re.compile(
    r"(?<![a-z])(?P<kw>no\s+later\s+than|by|before|until|till|ate|antes\s+das"
    r"|antes\s+de|antes|hasta|bis\s+spatestens|spatestens\s+um|spatestens|bis|vor"
    r"|avant|jusqu'a"
    r"|jusqu\s+a|au\s+plus\s+tard\s+a|entro|prima\s+delle|voor|uiterlijk\s+om"
    r"|uiterlijk|tot)\s+(?:(?P<art>as|las|la|les|le|ore|om|het)\s+)?(?:ore\s+)?"
    + _TIME.format(p="b")
    + _NOT_TIME_AFTER
)
_FROM_RE = re.compile(
    r"(?<![a-z])(?P<kw>from|after|a\s+partir\s+das|a\s+partir\s+de\s+las"
    r"|a\s+partir\s+de|a\s+partir\s+del|desde|ab|nach|des|apres|vanaf|dalle|dopo"
    r"\s+le|dopo)\s+(?:(?P<art>as|las|les|le|ore|om|het)\s+)?(?:ore\s+)?"
    + _TIME.format(p="a")
    + _NOT_TIME_AFTER
)


def _explicit(match: re.Match[str], prefix: str) -> bool:
    """Return True when a time has minutes, "h", "Uhr" or am/pm."""
    return any(match.group(prefix + name) for name in ("mi", "hh", "ap", "u"))


def _to_time(hour: str, minute: str | None, ampm: str | None) -> time | None:
    h, m = int(hour), int(minute or 0)
    if ampm:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if ampm == "p" else 0)
    if h == 24 and m == 0:
        return time(23, 59)
    if h > 23 or m > 59:
        return None
    return time(h, m)


def parse_time_window(text: str) -> tuple[time | None, time | None] | None:
    """Find a delivery time window such as ``13:00-14:00``.

    Returns (start, end); open-ended windows such as "by 9pm" or
    "bis 21 Uhr" return (None, end), and "from 9:00" returns (start, None).
    Returns None when there is no window.
    """
    s = fold_aligned(text[:MAX_PARSE_CHARS]).translate(_PUNCTUATION)
    s = _NOON_RE.sub("12:00", s)
    for match in _TIME_RANGE_RE.finditer(s):
        hour_words = (match.group("art") or "") in _HOUR_ARTICLES or (
            match.group("pre") in ("dalle", "das")
        )
        if not (_explicit(match, "a") or _explicit(match, "b") or hour_words):
            continue
        end = _to_time(match.group("bh"), match.group("bmi"), match.group("bap"))
        ampm = match.group("aap") or match.group("bap")
        start = _to_time(match.group("ah"), match.group("ami"), ampm)
        if match.group("aap") is None and start and end and start > end:
            start = _to_time(match.group("ah"), match.group("ami"), None)
        if start and end:
            return start, end
    for regex, prefix in ((_UNTIL_RE, "b"), (_FROM_RE, "a")):
        for match in regex.finditer(s):
            if not (
                _explicit(match, prefix) or (match.group("art") or "") in _HOUR_ARTICLES
            ):
                continue
            value = _to_time(
                match.group(prefix + "h"),
                match.group(prefix + "mi"),
                match.group(prefix + "ap"),
            )
            if value is not None:
                return (None, value) if prefix == "b" else (value, None)
    return None
