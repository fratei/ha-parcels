"""Shared engine for the carrier e-mail parsers.

Carrier e-mails differ in layout but say the same things: a status ("out
for delivery", "entregue", "zugestellt"...), a tracking number next to a
label, a delivery day or a time window, and for pickups a point, a code and
a deadline. Each carrier module describes itself with a ``CarrierSpec`` and
``parse_with_spec`` reads an e-mail with it, driven by keywords and labels
so that small layout changes don't break it.

Everything works on the e-mail held in memory. Nothing here logs, stores or
raises e-mail text, and links are only read, never fetched.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from functools import lru_cache
import re
from urllib.parse import parse_qsl, urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ...const import MailKind
from ..base import (
    CustomsDue,
    Eta,
    MailMessage,
    ParsedShipment,
    ParseResult,
    SenderVerdict,
)
from ..codes import cut_at_code, find_code, has_code_label, mask_codes, strip_codes
from ..customs import (
    NO_ONLINE_PAYMENT,
    asks_to_pay,
    duties_paid,
    paid_for,
    read_customs,
)
from ..eta import (
    find_collect_by,
    find_eta,
    parse_eta,
    parse_time_window,
    says_duration,
)
from ..lang import (
    DAY_AFTER_TOMORROW,
    DAY_BEFORE_YESTERDAY,
    DAY_BEFORE_YESTERDAY_BY_LANG,
    MONTHS,
    MONTHS_BY_LANG,
    PARTS_OF_DAY,
    TODAY,
    TODAY_BY_LANG,
    TOMORROW,
    WEEKDAY_ABBREVIATIONS,
    WEEKDAYS,
    YESTERDAY,
    YESTERDAY_BY_LANG,
    detect_language,
    fold_aligned,
)
from ..senders import organizational_domain
from ..tracking import (
    CARRIER_WORDS,
    PAACK_ID_RE,
    detect_carrier,
    find_tracking_numbers,
    id_shaped,
    normalize_tracking_number,
    numbers_from_url,
    tracking_url,
    validate_tracking_number,
)
from ._phrases import (
    ADDRESS_LABELS,
    ADVERB_ABBREVIATIONS_DOT,
    AFTER_DELIVERY_PHRASES,
    AGENT_PARTICIPLES,
    ARRIVED_WORDS,
    AT_DELIVERY_PHRASES,
    AUX_CHECKED_KINDS,
    BEEN_PAIRS,
    CARRIER_COLLECTED_WORDS,
    CARRIER_RECIPIENT_WORDS,
    CARRIER_SIDE_WORDS,
    COLLECT_FACILITY_WORDS,
    COLLECT_IT,
    COLLECT_IT_IDIOMS,
    COLLECT_WORDS,
    COLLECTABLE_WORDS,
    COLLECTED_PHRASES,
    COLLECTION_PLACE_WORDS,
    COLLECTION_RULED_OUT_PHRASES,
    COMING_PHRASES,
    COMPANY_INITIALS,
    COMPARISON_ARTICLE_LEADS,
    COMPARISON_ARTICLES,
    COMPARISON_WORDS,
    CONDITIONAL_PHRASES,
    CONFIRM_WORDS,
    DEADLINE_WORDS,
    DEFINITE_ARTICLES,
    DELIVERED_THERE_PHRASES,
    DELIVERY_AGENT_WORDS,
    DELIVERY_DAY_LABELS,
    DELIVERY_PROOF_PHRASES,
    ELIDED_ARTICLES,
    ETA_LABELS,
    EVENT_LABELS,
    EXPECTATION_LABELS,
    EXPECTED_PARTICIPLES,
    EXPECTED_WORDS,
    FORECAST_WORDS,
    FORETOLD_PHRASES,
    FRENCH_ARRIVAL_WORDS,
    FRENCH_ETRE_WORDS,
    FRENCH_PASSIVE_COLLECTED,
    FUTURE_AUXILIARIES,
    FUTURE_WORDS,
    GAINSAYING_PHRASES,
    GUARDED_READY_PHRASES,
    HANDED_IN_WORDS,
    HANDOVER_CARRIER_WORDS,
    HANDOVER_COLLECT_PHRASES,
    HANDOVER_COUNTRY_TO_WORDS,
    HANDOVER_COUNTRY_WORDS,
    HANDOVER_DATIVE_WORDS,
    HANDOVER_DOUBT_WORDS,
    HANDOVER_FACILITY_LEADS,
    HANDOVER_FACILITY_PLACES,
    HANDOVER_FACILITY_WORDS,
    HANDOVER_FILLER_WORDS,
    HANDOVER_HINT_PHRASES,
    HANDOVER_NAMED_COUNTRIES,
    HANDOVER_OR_WORDS,
    HANDOVER_PARTNER_WORDS,
    HANDOVER_PLACE_WORDS,
    HANDOVER_ROLE_WORDS,
    HANDOVER_TO_WORDS,
    HANDOVER_WHERE_WORDS,
    HOUR_WORDS,
    KIND_EXCLUSIONS,
    KIND_PHRASES,
    LAST_LEG_DONE_PHRASES,
    LAST_LEG_PHRASES,
    LATER_DAY_PHRASES,
    MARKETING_WORDS,
    MERCHANT_LABELS,
    MESSAGE_WORDS,
    MONTH_ABBREVIATIONS_DOT,
    NEGATION_WORDS,
    NEIGHBOUR_OR_WORDS,
    NEIGHBOUR_PHRASES,
    NEIGHBOUR_WORDS,
    NEXT_STEP_LABELS,
    NEXT_TIME_PHRASES,
    NONE_WORDS,
    NOT_ETA_WORDS,
    NOT_EVENT_WORDS,
    NOT_MERCHANT_WORDS,
    NOT_TODAY_PHRASES,
    NOTE_THAT_WORDS,
    NOTE_WORDS,
    NUMBER_GAP_WORDS,
    NUMBER_LABELS,
    ONWARD_PHRASES,
    OPENING_HOURS_WORDS,
    OPTION_WORDS,
    ORDER_LABELS,
    OTHER_NEWS_WORDS,
    OTHER_ORDER_PHRASES,
    OTHER_PARCEL_AFTER,
    OTHER_PARCEL_PAIRS,
    OTHER_PARCEL_WORDS,
    OUT_DENIAL_WORDS,
    OWNED_REWARD_WORDS,
    PARCEL_COUNTS,
    PARCEL_NOUNS,
    PAST_TO_BE_WORDS,
    PAST_WEEKDAY_LEADS,
    PAST_WEEKDAY_TAILS,
    PAST_WORDS,
    PICKUP_CODE_LABELS,
    PICKUP_HINTS,
    PICKUP_NAME_LABELS,
    PICKUP_PLACES,
    PICKUP_POINT_LABELS,
    PICKUP_SUBJECT_WORDS,
    PLACE_WORDS,
    PLACED_WEEKDAY_TAILS,
    PLURAL_DETERMINERS,
    POINT_ABBREVIATIONS,
    POINT_COLLECTED_WORDS,
    POINT_HANDOVER_PHRASES,
    POINT_NAME_WORDS,
    POINT_UNIT_WORDS,
    PORTUGUESE_ACTIVE_COLLECTED,
    PORTUGUESE_CARRIER_COLLECTED,
    PORTUGUESE_USER_LEADS,
    POSSIBILITY_WORDS,
    PROMO_WORDS,
    PROOF_THERE_PHRASES,
    QUESTION_OPENERS,
    RETURN_STEMS,
    REWARD_OWNERS,
    REWARD_PAIRS,
    REWARD_WORDS,
    ROLE_LABELS,
    SALUTATION_NOUNS,
    SENDER_SIDE_WORDS,
    SHOULD_WORDS,
    STATUS_LABELS,
    STATUS_LEAD_WORDS,
    STEP_ADVERBS,
    STEP_AGENT_WORDS,
    STILL_WORDS,
    SURVEY_ASKS,
    SURVEY_WORDS,
    TAKEN_BY_PHRASES,
    THANKS_WORDS,
    THIS_PART_OF_DAY,
    TIME_LABELS,
    TRACK_ELSEWHERE_PHRASES,
    TRACKING_VERBS,
    TRANSIT_PLACE_WORDS,
    USER_COLLECTED_PHRASES,
    USER_COLLECTOR_PHRASES,
    WAITED_WORDS,
    WAITING_LEAD_WORDS,
    WAITING_PRONOUNS,
    WAITS_WORDS,
    WEEKDAY_ABBREVIATIONS_DOT,
    WINDOW_AFTER_WORDS,
    WINDOW_LABELS,
    WINDOW_NEXT_WORDS,
    WINDOW_WORDS,
    WITHDRAWN_FROM_WORDS,
    YOU_CAN_COLLECT,
)

# Only this much of an e-mail body is read.
MAX_TEXT_CHARS = 100_000
# Links looked at for a tracking number when the text has none.
MAX_LINKS = 200
# An ETA further away than this is not about this parcel.
MAX_ETA_DAYS = 60
# A pickup deadline further away than this is not a deadline.
MAX_DEADLINE_DAYS = 30
# Event times are accepted from this long before the e-mail ...
MAX_EVENT_AGE = timedelta(days=30)
# ... until this long after it (carriers write their own local time).
EVENT_TOLERANCE = timedelta(minutes=90)
# The zones in which carriers writing each language count their days: a
# Spanish carrier's "ayer" in an e-mail sent at 00:20, its time, is the day
# that Lisbon, at 23:20, still calls today. A relative day's word counts in
# its own language's zone, unless the sender's address is in one of the
# countries or national carriers below; an English word and the day of a
# clock said alone follow the e-mail's language, else Home Assistant's zone.
# Clock times themselves are read in Home Assistant's zone.
_SENDER_ZONE_KEYS = (
    ("pt", "Europe/Lisbon"),
    ("es", "Europe/Madrid"),
    ("fr", "Europe/Paris"),
    ("de", "Europe/Berlin"),
    ("it", "Europe/Rome"),
    ("nl", "Europe/Amsterdam"),
)
# A sender address in one of these countries, or of one of these national
# carriers, counts its days in the country's zone, whatever language the
# e-mail is in: dhl.de's "gestern" under a longer English footer is still
# Berlin's, and so is SEUR's "ontem" Madrid's.
_DOMAIN_ZONE_KEYS = (
    ("seur.com", "Europe/Madrid"),
    ("correosexpress.com", "Europe/Madrid"),
    ("nacex.com", "Europe/Madrid"),
    ("inpost-spain.com", "Europe/Madrid"),
    ("gls-italy.com", "Europe/Rome"),
    ("pt", "Europe/Lisbon"),
    ("es", "Europe/Madrid"),
    ("fr", "Europe/Paris"),
    ("be", "Europe/Brussels"),
    ("lu", "Europe/Luxembourg"),
    ("de", "Europe/Berlin"),
    ("at", "Europe/Vienna"),
    ("ch", "Europe/Zurich"),
    ("it", "Europe/Rome"),
    ("nl", "Europe/Amsterdam"),
)
MAX_POINT_CHARS = 120
# Lines that report the kind and are searched for the event time.
MAX_KIND_LINES = 4
# Confidence levels; the engine applies results from verified senders from
# const.CONFIDENCE_APPLY (0.7) up.
CONFIDENCE_SUBJECT = 0.9
CONFIDENCE_BODY = 0.86
CONFIDENCE_LINK = 0.85
CONFIDENCE_LINK_WEAK = 0.8
CONFIDENCE_NO_NUMBER = 0.7
CONFIDENCE_PARTIAL = 0.6
CONFIDENCE_PARTIAL_BODY = 0.55
CONFIDENCE_UNCLEAR = 0.6
# A number was found, but no wording for its status: in transit, by default.
NOTE_KIND_UNCLEAR = "kind_unclear"
# The e-mail says both that the parcel was collected and that one still
# waits: the pickup is read, below CONFIDENCE_APPLY, for the user to decide.
NOTE_KINDS_DIFFER = "kinds_differ"
# A carrier that never asks for payment online asked to pay (see
# parsers.customs): read as no kind and no day, it waits in Needs review,
# never as a customs notice, and the local AI isn't asked about it.
NOTE_PAYMENT_REQUEST = "payment_request"
NO_BRAND_PENALTY = 0.05
MAX_CONFIDENCE = 0.95

# Kinds by priority, for matches that start at the same place or share a
# line: the more specific (and rarer) news wins.
KIND_PRIORITY: tuple[MailKind, ...] = (
    MailKind.ATTEMPTED,
    MailKind.RETURN,
    MailKind.CANCELLED,
    MailKind.CUSTOMS,
    MailKind.READY_FOR_PICKUP,
    MailKind.DELIVERED,
    MailKind.OUT_FOR_DELIVERY,
    MailKind.DELAYED,
    MailKind.IN_TRANSIT,
    MailKind.SHIPPED,
)
_RANK = {kind: index for index, kind in enumerate(KIND_PRIORITY)}
WEAK_KINDS = frozenset({MailKind.SHIPPED, MailKind.IN_TRANSIT})
# Kinds whose e-mails say when something happened.
_EVENT_KINDS = frozenset(
    {
        MailKind.DELIVERED,
        MailKind.ATTEMPTED,
        MailKind.READY_FOR_PICKUP,
        MailKind.RETURN,
        MailKind.CUSTOMS,
    }
)

# One character per input character, so folded positions map back.
_PUNCT = str.maketrans(
    {
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u02bc": "'",
        "`": "'",
        "\u00a0": " ",
        "\u2007": " ",
        "\u202f": " ",
        "\t": " ",
        "\u00b0": "o",
    }
)
_WORD_GAP = r"[^\S\n]+"
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
# An address starts where a run of address characters starts, so a long run
# without an "@" is read once, not once per character.
_EMAIL_RE = re.compile(r"(?<![\w.+\-])[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
# Spanish opens a question or an exclamation with "¿" or "¡": the clause
# before it isn't asked ("Retiraste tu paquete: ¿qué tal fue?").
_BOUNDARY_RE = re.compile(r"[!?;\n\u00bf\u00a1]|\.(?!\d)")
# A tried delivery whose words stand apart, read only to gainsay a survey's
# pickup subject (``GAINSAYING_PHRASES``): "Wir haben versucht, Ihre Sendung
# zuzustellen", "We hebben geprobeerd je pakket te bezorgen".
_TRIED_APART_RE = re.compile(
    r"(?<![a-z0-9])(?:versucht|geprobeerd)(?![a-z0-9])[^.!?;:\n]{0,60}?"
    r"(?<![a-z0-9])(?:zuzustellen|te[^\S\n]+bezorgen|af[^\S\n]+te[^\S\n]+leveren)"
    r"(?![a-z0-9])"
)
# A clock's full stop ends its sentence: "entregue hoje às 14:25. 2 minutos
# para nos avaliar?".
_CLOCK_BEFORE_DOT_RE = re.compile(r"[0-9][:h][0-9]{2}$")
_DAY_BEFORE_DOT_RE = re.compile(r"(?<![0-9])[0-9]{1,2}$")
_GERMAN_MONTH_AFTER_DOT_RE = re.compile(
    r"\.[^\S\n]+(?:"
    + "|".join(sorted(MONTHS_BY_LANG["de"], key=len, reverse=True))
    + r")(?![a-z])"
)
_WORD_BEFORE_DOT_RE = re.compile(r"(?<![a-z0-9'])[a-z]{1,13}$")
_GAP_AFTER_DOT_RE = re.compile(r"\.[^\S\n]*")
# A day: "02.12", "2/12", "02-12", "2. Dez", "2 de dezembro", "1er décembre".
_DAY_DATE = (
    r"[0-9]{1,2}[./-][^\S\n]?[0-9]{1,2}(?![0-9])"
    r"|[0-9]{1,2}(?:\.|st|nd|rd|th|er|o|a)?[^\S\n]*(?:de[^\S\n]+)?(?:"
    + "|".join(sorted(MONTHS, key=len, reverse=True))
    + r")(?![a-z])"
)
_DAY_DATE_RE = re.compile(r"(?<![0-9])(?:" + _DAY_DATE + ")")
# The rest of a date that a full stop inside it runs into: a day, a clock or
# a year.
_DATE_AHEAD = (
    _DAY_DATE + r"|[0-9]{1,2}[:h][0-9]{2}(?![0-9])" r"|(?:19|20)[0-9]{2}(?![0-9])"
)
_DATE_AHEAD_RE = re.compile(_DATE_AHEAD)
# After a day's full stop, the month too: "am 2. 12. zugestellt", but not an
# ordinal: "voltamos às 10. 2.ª tentativa: …".
_AFTER_DAY_RE = re.compile(_DATE_AHEAD + r"|[0-9]{1,2}\.(?![0-9a-z])")
# After a month's, a day that ends the date: "on Wed., Dec. 2, between".
_AFTER_MONTH_RE = re.compile(
    _DATE_AHEAD + r"|[0-9]{1,2}(?:st|nd|rd|th)?(?![0-9])(?![^\S\n]*[a-z0-9])"
)
_TOKEN_RE = re.compile(r"[a-z0-9']+")
# A tracking number in a clause: a run with six digits or more, spaces
# inside it included ("1z 999 aa1 01 2345 6784"). A clock's hour isn't
# part of the run: "30/11/2026 10:00" holds no number.
_NUMBER_RUN_RE = re.compile(
    r"(?<![a-z0-9])[a-z0-9]*[0-9][a-z0-9]*(?:[ ][0-9]+(?![0-9]*[:h.][0-9]))*"
)


def _names_pattern(names: Iterable[str]) -> str:
    return "|".join(
        re.escape(name).replace(r"\ ", r"[^\S\n]+")
        for name in sorted(set(names), key=len, reverse=True)
    )


_STAMP_DATE = (
    _DATE_AHEAD
    + r"|(?:"
    + _names_pattern(MONTHS)
    + r")\.?[^\S\n]+[0-9]{1,2}(?:st|nd|rd|th)?(?![0-9])"
)
_STAMP_GAP = r"(?:[^\S\n]|[,;|./\-])*"
# A date or a clock that opens a line of a parcel's history: "30/11/2026
# 10:00 Ready for pickup", "Mo, 30.11.2026, 10:00 Uhr - Abholbereit", "Nov
# 30, 2026 10:00 AM". It's no subject of the line's status.
_STAMP_RE = re.compile(
    r"[^\S\n]*(?:(?:"
    + _names_pattern((*WEEKDAYS, *WEEKDAY_ABBREVIATIONS))
    + r")\.?,?[^\S\n]+)?(?:"
    + _STAMP_DATE
    + r")(?:"
    + _STAMP_GAP
    + r"(?:(?:de|of|at|um|a|as|alle|om|le|el)[^\S\n]+)?(?:"
    + _STAMP_DATE
    + r"|uhr|a\.?m\.?|p\.?m\.?)(?![a-z0-9]))*"
    + _STAMP_GAP
)
# A French pickup as a step of a parcel's history: "Retiré", "Récupéré". The
# prefilter reads it only with its parcel ("Colis retiré").
_FR_PICKUP_STEP_RE = re.compile(r"(?<![a-z0-9])(?:recupere|retire)e?s?(?![a-z0-9])")
# How many steps of a parcel's history are walked, each way, from a wait.
_HISTORY_REACH = 24
# A question may open after a colon, a bar, a bracket or a dash between
# spaces: "Kurze Frage: Haben Sie …", "DHL | Heeft u …". A clock's colon
# doesn't part a clause.
_PART_SEPARATOR_RE = re.compile(r":(?![0-9])|[|\]]|(?<!\S)-(?!\S)")
_COMMA_RE = re.compile(r",(?![0-9])")
# German and Dutch put "to be" after a pickup that's still to come:
# "bereit, abgeholt zu werden", "klaar om opgehaald te worden".
_TO_BE_AFTER_RE = re.compile(
    r"[^\S\n]+(?:(?:zu|te)[^\S\n]+)?(?:werden|worden)(?![a-z0-9])"
)
# French asks by joining the verb to its subject ("Votre colis a-t-il été
# retiré", "Avez-vous retiré …") or with "est-ce que".
_FRENCH_INVERSION_RE = re.compile(
    r"(?<![a-z0-9'])(?:avez|aviez|avais|avait|as|a|ont|avaient|etes|etiez|est"
    r"|es|sont|etait|etaient)-(?:t-)?(?:vous|tu|il|elle|on|ils|elles)(?![a-z0-9])"
    r"|(?<![a-z0-9'])est-ce[^\S\n]+qu"
)
_ALNUM3_RE = re.compile(r"[0-9A-Za-z]{3,}")
_WORDS_RE = re.compile(r"[a-z0-9']+")


def fold_text(text: str) -> str:
    """Fold text for matching: lowercase, no accents, plain punctuation.

    The result has exactly one character per input character.
    """
    return fold_aligned(text).translate(_PUNCT)


def _alternation(phrases: Iterable[str]) -> str:
    parts: list[str] = []
    for phrase in sorted(set(phrases), key=lambda p: (-len(p), p)):
        prefix = phrase.endswith("*")
        words = phrase.rstrip("*").split()
        if words:
            body = _WORD_GAP.join(re.escape(word) for word in words)
            parts.append(body + ("[a-z0-9]*" if prefix else ""))
    return "|".join(parts) or "(?!)"


@lru_cache(maxsize=256)
def phrase_regex(phrases: tuple[str, ...]) -> re.Pattern[str]:
    """Compile folded phrases into one whole-word regex, longest first.

    Words of a phrase are separated by spaces (never a line break); a
    trailing ``*`` matches any word that starts with the phrase.
    """
    return re.compile(rf"(?<![a-z0-9])(?:{_alternation(phrases)})(?![a-z0-9])")


@lru_cache(maxsize=64)
def _line_label_regex(labels: tuple[str, ...]) -> re.Pattern[str]:
    """Match a label at the start of a line, with an optional colon."""
    return re.compile(
        rf"[ \-*>\u2022\u00b7]*(?:{_alternation(labels)})(?![a-z0-9])"
        r"[ ]*(?:[:\-][ ]*)?"
    )


@lru_cache(maxsize=8)
def _conditional_regex() -> re.Pattern[str]:
    return re.compile(
        rf"(?<![a-z0-9\-'])(?:{_alternation(CONDITIONAL_PHRASES)})(?![a-z0-9])"
    )


def _blank(match: re.Match[str]) -> str:
    return " " * len(match.group(0))


def _blank_links(text: str) -> tuple[str, tuple[tuple[int, int], ...]]:
    """Return ``text`` with its links and e-mail addresses blanked, and
    where they were."""
    spans = [match.span() for match in _URL_RE.finditer(text)]
    text = _URL_RE.sub(_blank, text)
    spans += [match.span() for match in _EMAIL_RE.finditer(text)]
    return _EMAIL_RE.sub(_blank, text), tuple(sorted(spans))


@dataclass(frozen=True, slots=True)
class CarrierSpec:
    """How to read the e-mails of one carrier.

    ``brands`` are folded names that show the e-mail is about the carrier.
    ``strong`` regexes find numbers that need no label; ``validator`` adds a
    carrier-specific check to ``tracking.validate_tracking_number``.
    ``link_hosts`` and ``link_params`` let tracking links supply the number
    when the text has none; links with an unsubscribe word are skipped,
    except the words in ``link_words_ok``. ``labels``, ``phrases`` and
    ``collected`` extend the shared tables; ``reject`` phrases mark e-mails
    that aren't about a parcel the user receives. ``strip_slash`` drops "/"
    from numbers. ``resolve`` picks the carrier id from the folded subject
    and first lines. ``merchant_labels`` name the shop like the shared
    labels, but also start sentences, so they need a colon, a line of their
    own or nothing but the shop after them; ``default_merchant`` is used
    when the e-mail names no shop. ``decisive`` phrases are the carrier's
    status headlines: they decide the kind wherever they stand, over the
    other wording of the e-mail, unless they're negated or hypothetical.
    ``reference`` matches the carrier's own shipment reference when an
    order label gives it: it's the shipment's reference, never the shop's
    order number. ``label_formats`` pair the carrier's own labels (folded)
    with the shape of a number they give that its numbers standing alone
    don't have, as GLS Portugal's 10-digit "N.º de seguimento GLS".
    ``subject_number`` finds, in the folded subject, the number (group
    ``number``) of an e-mail whose text gives none, as GLS Portugal's
    countdown notice. ``shop_slots`` find, in the folded subject and text,
    the shop (group ``shop``) a carrier's template names between its own
    words, as GLS Portugal's "O seu pedido … de <loja> com o N.º de
    seguimento GLS": the whole name, up to the template's next words (see
    ``_slot_shop``). ``shop_phrases`` find, in the folded text, the shop
    (group ``shop``) a carrier's sentence names between its own words, as
    Paack's "Seu pedido <loja> chegará nos próximos dias": only a shop's
    name counts, else the e-mail's other ways name the shop (see
    ``_phrase_shop``). ``eta_slots`` find, in the folded text, where the day a
    carrier's template plans the delivery for starts (group ``day``), as
    GLS Portugal's countdown "Planeamos entregá-lo a <dia> na seguinte
    morada": read before any other date, as the day alone (see
    ``_slot_eta``). ``order_slots`` find, in the folded text, the number
    (group ``order``) a carrier's template gives as the parcel's order
    besides the tracking number one of its labels gives, as GLS Portugal's
    "A sua encomenda <encomenda> da <loja>, com o número de seguimento GLS
    <número>": an order then, never a tracking number; alone, it's the
    tracking number (see ``_slot_orders``). ``pickup_phrases`` are a pickup
    network's notices that a parcel waits at one of its points, as SEUR's
    "disponible en la tienda Pickup …": ready for pickup only with the
    point's name right after them, a number in their clause or a last day
    after them, never before an offer's words, "que elijas" or "más
    cercana" (see ``_pickup_named``, #50).
    """

    carrier: str
    brands: tuple[str, ...]
    strong: tuple[re.Pattern[str], ...] = ()
    validator: Callable[[str], bool] | None = None
    link_hosts: tuple[str, ...] = ()
    link_params: tuple[str, ...] = ()
    link_words_ok: tuple[str, ...] = ()
    labels: tuple[str, ...] = ()
    phrases: tuple[tuple[MailKind, str], ...] = ()
    pickup_phrases: tuple[str, ...] = ()
    collected: tuple[str, ...] = ()
    reject: tuple[str, ...] = ()
    strip_slash: bool = False
    resolve: Callable[[str], str] | None = None
    merchant_labels: tuple[str, ...] = ()
    # Whether a merchant label alone on its line names the shop on the next:
    # Paack's "Encomenda de", but not Correos Express's "De:", which heads
    # an address block (#42 round 1).
    merchant_next_line: bool = True
    default_merchant: str | None = None
    decisive: tuple[tuple[MailKind, str], ...] = ()
    reference: re.Pattern[str] | None = None
    label_formats: tuple[tuple[str, re.Pattern[str]], ...] = ()
    subject_number: re.Pattern[str] | None = None
    shop_slots: tuple[re.Pattern[str], ...] = ()
    shop_phrases: tuple[re.Pattern[str], ...] = ()
    eta_slots: tuple[re.Pattern[str], ...] = ()
    order_slots: tuple[re.Pattern[str], ...] = ()


@dataclass(slots=True)
class _Doc:
    """An e-mail prepared for matching: original and folded text."""

    text: str
    folded: str
    # Where the body's links and e-mail addresses were, blanked in ``text``.
    links: tuple[tuple[int, int], ...]
    subject: str
    fsubject: str
    starts: list[int]
    date: datetime
    tz: tzinfo
    # The e-mail's day in Home Assistant's zone, and in the zone of the
    # carrier that wrote it, which counts the relative days it names: its
    # address's country or national carrier, else its language's, else Home
    # Assistant's. ``sender_now`` is the e-mail's time in that zone.
    today: date
    sender_today: date
    sender_now: datetime
    language: str | None
    # The zone of the sender address's country or national carrier, when
    # it has one.
    domain_zone: tzinfo | None

    def line_index(self, pos: int) -> int:
        return bisect_right(self.starts, pos) - 1

    def line(self, index: int) -> tuple[int, int]:
        start = self.starts[index]
        end = (
            self.starts[index + 1] - 1
            if index + 1 < len(self.starts)
            else len(self.text)
        )
        return start, end

    def next_line(self, index: int) -> int | None:
        """Return the index of the next non-blank line."""
        for following in range(index + 1, min(index + 6, len(self.starts))):
            start, end = self.line(following)
            if self.text[start:end].strip():
                return following
        return None

    def previous_line(self, index: int) -> int | None:
        """Return the index of the previous non-blank line."""
        for preceding in range(index - 1, max(index - 6, -1), -1):
            start, end = self.line(preceding)
            if self.text[start:end].strip():
                return preceding
        return None

    def lines(self) -> Iterable[tuple[int, int, int]]:
        for index in range(len(self.starts)):
            start, end = self.line(index)
            yield index, start, end


def _sender_zones(keys: tuple[tuple[str, str], ...]) -> dict[str, tzinfo]:
    zones: dict[str, tzinfo] = {}
    for name, key in keys:
        try:
            zones[name] = ZoneInfo(key)
        except ZoneInfoNotFoundError, ValueError:
            continue
    return zones


# Loaded with the module, so parsing never reads the zone files.
_SENDER_ZONES = _sender_zones(_SENDER_ZONE_KEYS)
_DOMAIN_ZONES = _sender_zones(_DOMAIN_ZONE_KEYS)
# The language of each relative day's word, whose zone counts it.
_DAY_WORD_LANGUAGES = {
    word: language
    for table in (TODAY_BY_LANG, YESTERDAY_BY_LANG, DAY_BEFORE_YESTERDAY_BY_LANG)
    for language, words in table.items()
    for word in words
}


def _document(message: MailMessage, tz: tzinfo) -> _Doc:
    text, links = _blank_links(message.text[:MAX_TEXT_CHARS])
    subject = message.subject[:1000]
    local = message.date.astimezone(tz)
    starts = [0, *(match.end() for match in re.finditer("\n", text))]
    language = message.language or detect_language(f"{subject}\n{text[:5000]}")
    domain = organizational_domain(message.sender_domain)
    domain_zone = _DOMAIN_ZONES.get(domain) or _DOMAIN_ZONES.get(
        domain.rpartition(".")[2]
    )
    zone = domain_zone or _SENDER_ZONES.get(language or "", tz)
    sender_now = message.date.astimezone(zone)
    return _Doc(
        text=text,
        folded=fold_text(text),
        links=links,
        subject=subject,
        fsubject=fold_text(subject),
        starts=starts,
        date=message.date,
        tz=tz,
        today=local.date(),
        sender_today=sender_now.date(),
        sender_now=sender_now,
        language=language,
        domain_zone=domain_zone,
    )


# --- Kinds -----------------------------------------------------------------


@dataclass(slots=True)
class _KindMatch:
    kind: MailKind
    start: int
    end: int
    collected: bool = False
    decisive: bool = False
    # Delivered to a locker or a shop, where it waits for the user.
    left: bool = False
    # A ``GUARDED_READY_PHRASES`` wording, kept only about this parcel.
    guarded: bool = False
    # A delivery to a partner, a facility or a country: its day is the
    # hand-over's, not one the parcel is expected on.
    handover: bool = False
    # A collection read as where the journey starts: the carrier's, or a
    # step, a status label's value or a history's line, which may also be
    # the user's pickup. It never gives a status over a later stage the
    # text tells (see ``_choose_kind``).
    taken: bool = False
    # Such a collection at a pickup point the sentence names, in words that
    # are the carrier's ("A sua encomenda foi recolhida … no Cacifo CTT"):
    # the user's pickup or the carrier's, so a reading it gives waits for
    # the user.
    doubtful: bool = False


@lru_cache(maxsize=64)
def _kind_regexes(
    spec: CarrierSpec,
) -> tuple[tuple[MailKind, re.Pattern[str], bool, bool], ...]:
    """Return (kind, regex, decisive, guarded): the shared phrases with the
    carrier's, the guarded pickup phrases, then the carrier's decisive
    phrases.
    """
    extra: dict[MailKind, list[str]] = {}
    for kind, phrase in spec.phrases:
        extra.setdefault(kind, []).append(phrase)
    decisive: dict[MailKind, list[str]] = {}
    for kind, phrase in spec.decisive:
        decisive.setdefault(kind, []).append(phrase)
    kinds = (*KIND_PHRASES, *(kind for kind in extra if kind not in KIND_PHRASES))
    guarded = frozenset(GUARDED_READY_PHRASES)

    def shared(kind: MailKind) -> tuple[str, ...]:
        phrases = KIND_PHRASES.get(kind, ())
        if kind is MailKind.READY_FOR_PICKUP:
            phrases = tuple(phrase for phrase in phrases if phrase not in guarded)
        return (*phrases, *extra.get(kind, ()))

    return (
        *((kind, phrase_regex(shared(kind)), False, False) for kind in kinds),
        (MailKind.READY_FOR_PICKUP, phrase_regex(GUARDED_READY_PHRASES), False, True),
        *(
            (kind, phrase_regex(tuple(found)), True, False)
            for kind, found in decisive.items()
        ),
    )


def _goes_on(
    s: str,
    text: str,
    pos: int,
    *,
    ahead: bool,
    lang: str | None,
    digits: re.Pattern[str] | None = None,
) -> bool:
    """Return True when the sentence goes on after the full stop at ``pos``.

    A small letter, a comma or a question mark after it goes on, and so does
    a digit when ``digits`` is None or matches there: a date's full stop runs
    into the rest of the date ("wordt op wo. 2 dec. bezorgd"), but a sentence
    that ends with a date doesn't run into the next one ("entregue a 30/11.
    2 minutos para nos avaliar?"). German writes its nouns with a capital,
    so "am 02.12. Ihrem Nachbarn zugestellt" goes on too; but read forward
    from a match, a capital starts a new sentence: "zugestellt am 26.11.
    Haben Sie Fragen?".
    """
    end = _GAP_AFTER_DOT_RE.match(text, pos).end()
    if end >= len(text):
        return False
    char = text[end]
    if char.isdigit():
        return digits is None or digits.match(s, end) is not None
    if char.islower() or char in ",?":
        return True
    return char.isupper() and not ahead and lang == "de"


def _inner_dot(s: str, text: str, pos: int, *, ahead: bool, lang: str | None) -> bool:
    """Return True when the full stop at ``pos`` doesn't end the sentence.

    German writes the day as an ordinal ("am 30. November") and ends a
    numeric date with a full stop ("am 30.11. zugestellt"), and weekdays,
    months and adverbs are abbreviated ("am Mi., 2. Dez.", "vsl. morgen",
    "wordt op wo. 2 dec. bezorgd"): none of these full stops ends the
    sentence, so "wird" before them still governs the verb after them. A
    clock's full stop always ends it, and a date's runs into a number only
    when the number goes on with the date. ``ahead`` is True when reading
    forward from a match.
    """
    if s[pos] != "." or _CLOCK_BEFORE_DOT_RE.search(s, max(0, pos - 4), pos):
        return False
    if _DAY_BEFORE_DOT_RE.search(s, max(0, pos - 3), pos):
        if _GERMAN_MONTH_AFTER_DOT_RE.match(s, pos):
            return True
        return _goes_on(s, text, pos, ahead=ahead, lang=lang, digits=_AFTER_DAY_RE)
    found = _WORD_BEFORE_DOT_RE.search(s, max(0, pos - 13), pos)
    if found is None:
        return False
    word = found.group(0)
    if word in ADVERB_ABBREVIATIONS_DOT:
        digits = None
    elif word in MONTH_ABBREVIATIONS_DOT:
        digits = _AFTER_MONTH_RE
    elif len(word) == 1 or word in WEEKDAY_ABBREVIATIONS_DOT:
        digits = _DATE_AHEAD_RE
    else:
        return False
    return _goes_on(s, text, pos, ahead=ahead, lang=lang, digits=digits)


def _clause(
    s: str, text: str, start: int, end: int, lang: str | None = None
) -> tuple[int, int]:
    """Return the bounds of the clause around a match.

    ``text`` is the unfolded text ``s`` was folded from; its casing tells
    a date's full stop from a sentence's end. ``lang`` is the e-mail's
    language.
    """
    low = max(0, start - 100)
    clause_start = low
    for match in _BOUNDARY_RE.finditer(s, low, start):
        if not _inner_dot(s, text, match.start(), ahead=False, lang=lang):
            clause_start = match.end()
    limit = min(len(s), end + 200)
    for stop in _BOUNDARY_RE.finditer(s, end, limit):
        if not _inner_dot(s, text, stop.start(), ahead=True, lang=lang):
            return clause_start, stop.start()
    return clause_start, limit


def _asked(s: str, text: str, clause_start: int, start: int, *, opener: bool) -> bool:
    """Return True when the clause before ``start`` asks a question.

    A clause opened by "¿" asks. With ``opener`` (a subject's delivery or
    pickup), so does one that opens with a verb and its subject, without a
    question mark: "Haben Sie Ihr Paket abgeholt, dann bewerten Sie uns",
    "Heeft u uw pakket opgehaald", "Have you collected your parcel, rate
    us", "Votre colis a-t-il été retiré". The question opens the clause, or
    its part after a colon, a bar or a dash ("Kurze Frage: Haben Sie …"),
    and holds the status itself: after a comma, the status is told ("Haben
    Sie vielen Dank, Ihre Sendung wurde zugestellt", "Heeft u vragen, je
    pakket is bezorgd"). A statement puts its subject first ("Sie haben
    Ihr Paket abgeholt, …").
    """
    part = clause_start
    for separator in _PART_SEPARATOR_RE.finditer(s, clause_start, start):
        part = separator.end()
    after_line = False
    if part == clause_start and clause_start > 0:
        before = s[clause_start - 1]
        if before == "\u00bf":
            return True
        if not _BOUNDARY_RE.match(s, clause_start - 1):
            # The clause was cut at its length limit: where it opens is unknown.
            return False
        after_line = before == "\n"
    if not opener or _COMMA_RE.search(s, part, start):
        return False
    if _FRENCH_INVERSION_RE.search(s, part, start):
        return True
    tokens = _TOKEN_RE.finditer(s, part)
    first, second = next(tokens, None), next(tokens, None)
    if first is None or second is None or first.start() >= start:
        return False
    if after_line and not text[first.start()].isupper():
        # A wrapped line goes on with the sentence above it: "Am 26.11.
        # um 14:25 Uhr\nwurde Ihre Sendung zugestellt".
        return False
    verb, subject = first.group(0), second.group(0)
    return any(
        verb in verbs and subject in subjects for verbs, subjects in QUESTION_OPENERS
    )


def _tokens_before(s: str, clause_start: int, start: int) -> list[str]:
    return _TOKEN_RE.findall(s, clause_start, start)


def _negated(tokens: list[str], lang: str | None = None) -> bool:
    last = tokens[-3:]
    for index, token in enumerate(last):
        # French elides "ne" before a vowel: "n'est plus", "n'a pas".
        if token.startswith("n'") and len(token) > 2:
            return True
        if token not in NEGATION_WORDS:
            continue
        following = last[index + 1] if index + 1 < len(last) else ""
        # "nº 123" folds to "no 123": a number sign, not a negation. Given
        # the language, Portuguese "no" is "in the": "no seu local seguro".
        if token == "no" and (following[:1].isdigit() or lang == "pt"):
            continue
        return True
    return False


def _future(tokens: list[str]) -> bool:
    for token in reversed(tokens[-12:]):
        if token in FUTURE_WORDS:
            return True
        if token in PAST_WORDS:
            return False
    return False


_DELIVERY_AGENT_RE = re.compile(
    r"[ \t]*(?:" + "|".join(sorted(DELIVERY_AGENT_WORDS)) + r")\b"
)
_FIRST_CHAR_RE = re.compile(r"\S")
# How many lines above a sentence may hold its start, and how far.
_WRAPPED_LINES = 3
_WRAPPED_REACH = 200


def _wrapped_start(s: str, text: str, start: int) -> int:
    """Return where a sentence wrapped over lines starts, from its line at ``start``.

    A line that opens with a small letter goes on with the line above it,
    unless that one ends a sentence: "It is expected to arrive\nin 4-5
    business days\ndelivered by our local delivery partner".
    """
    low = max(0, start - _WRAPPED_REACH)
    for _ in range(_WRAPPED_LINES):
        if start <= low or s[start - 1] != "\n":
            break
        first = _FIRST_CHAR_RE.search(text, start)
        if first is None or not text[first.start()].islower():
            break
        above = s.rfind("\n", 0, start - 1) + 1
        line = s[above : start - 1].rstrip()
        if above < low or not line or line[-1] in ".!?:;":
            break
        start = above
    return start


# A clock that dates a delivery: "today at 14:32", "um 14:32 Uhr", "à 14h32".
_CLOCK_RE = re.compile(r"(?<![0-9])[0-9]{1,2}[:h][0-9]{2}(?![0-9])")
# Or its hour alone: "um 14 Uhr", "à 14h", "at 2pm", "om 14 uur".
_HOUR_RE = re.compile(
    r"(?<![0-9:.,])(?:[01]?[0-9]|2[0-3])[^\S\n]?(?:uhr|uur|h|[ap]\.?m\.?)(?![a-z0-9])"
)
# Or in words: "at 2 o'clock", "um vierzehn Uhr", "om twee uur", "às 14
# horas", "a las 14 horas", "à quatorze heures", "alle ore 14", "at noon".
# "Uur", "horas" and "heures" are hours too: "binnen twee uur", "daqui a 2
# horas" and "dans 2 heures" aren't times.
_HOUR_WORD = rf"(?:[01]?[0-9]|2[0-3]|{_alternation(HOUR_WORDS)})"
_HOUR_IN_WORDS_RE = re.compile(
    rf"(?<![a-z0-9])(?:{_HOUR_WORD}[^\S\n]?o'clock|{_HOUR_WORD}{_WORD_GAP}uhr"
    rf"|om{_WORD_GAP}{_HOUR_WORD}{_WORD_GAP}uur"
    rf"|(?:as|las){_WORD_GAP}{_HOUR_WORD}{_WORD_GAP}horas?"
    rf"|a{_WORD_GAP}{_HOUR_WORD}{_WORD_GAP}heures?"
    rf"|ore{_WORD_GAP}(?:[01]?[0-9]|2[0-3])(?![:.,]?[0-9])"
    r"|noon|midday|meio(?:-|[^\S\n])dia|mediodia|mittag|(?<!apres-)(?<!apres )midi"
    r"|mezzogiorno)(?![a-z0-9])"
)
_TOMORROW_WORDS = (*TOMORROW, *DAY_AFTER_TOMORROW)
# "heute Morgen", "am Morgen", "deze morgen", "esta mañana": a morning, not
# tomorrow.
_MORNING_LEADS: dict[str, frozenset[str]] = {
    "morgen": frozenset(
        {
            "heute",
            "gestern",
            "am",
            "diesen",
            "jeden",
            "deze",
            "dem",
            "den",
            "der",
            "vom",
            "zum",
            "beim",
            "fruhen",
            "fruhem",
            "fruher",
            "spaten",
            "ganzen",
            "guten",
        }
    ),
    "manana": frozenset({"esta", "la", "una", "cada", "media"}),
}
_PAST_DAYS = (*YESTERDAY, *DAY_BEFORE_YESTERDAY)
_PAST_DAYS_NOT_FRENCH = tuple(word for word in _PAST_DAYS if word != "hier")
# What parts a footer: "Shipped with Loja Exemplo · Delivered by DHL eCommerce".
_FOOTER_SEPARATOR_RE = re.compile(r"[|\u00b7\u2022]")


def _says_tomorrow(s: str, start: int, end: int) -> bool:
    for found in phrase_regex(_TOMORROW_WORDS).finditer(s, start, end):
        leads = _MORNING_LEADS.get(found.group(0))
        before = _TOKEN_RE.findall(s, max(0, found.start() - 12), found.start())
        if leads is None or not before or before[-1] not in leads:
            return True
    return False


_NUMERIC_DAY_RE = re.compile(r"([0-9]{1,2})[./-][^\S\n]?([0-9]{1,2})(?![0-9])")
_NAMED_DAY_RE = re.compile(
    r"([0-9]{1,2})(?:\.|st|nd|rd|th|er|o|a)?[^\S\n]*(?:de[^\S\n]+)?("
    + "|".join(sorted(MONTHS, key=len, reverse=True))
    + r")(?![a-z])"
)
_WEEKDAY_NAMES = tuple(WEEKDAYS)
# Portuguese ordinals that name a weekday only with "-feira": "na segunda
# tentativa" is the second try.
_ORDINAL_WEEKDAYS = frozenset({"segunda", "terca", "quarta", "quinta", "sexta"})
_LATER = "later"
_EARLIER = "earlier"
# A number written as a date that is a clock: after "at", "um", "om", "às",
# "alle", "a las" or "ore", or before "Uhr", "uur", "h", "am" or "pm":
# "heute um 11.05 Uhr", "today at 11.05am", "vandaag om 11.05 uur".
_CLOCK_LEAD_RE = re.compile(
    r"(?<![a-z0-9])(?:at|um|om|as|alle|las|ore|gegen|vers)[^\S\n]+\Z"
)
_CLOCK_TAIL_RE = re.compile(
    r"[^\S\n]?(?:uhr|uur|h)(?![a-z])|(?:am|pm)(?![a-z])|[^\S\n](?:am|pm)(?![^\S\n]*[a-z])"
)
# Auxiliaries that make a participle a past one: "was delivered", "has been
# delivered", "wurde zugestellt", "foi entregue", "fue entregado", "ha sido
# entregado", "è stata consegnata", "a été livré", "werd bezorgd". German
# and Dutch "ist" and "is" too: "ist zugestellt", "is bezorgd". Adverbs may
# come in between: "was successfully delivered".
_PAST_AUXILIARIES = frozenset(
    {
        "was",
        "were",
        "been",
        "wurde",
        "wurden",
        "war",
        "waren",
        "worden",
        "foi",
        "foram",
        "sido",
        "fue",
        "fueron",
        "stata",
        "stato",
        "stati",
        "state",
        "ete",
        "fut",
        "werd",
    }
)
_GERMANIC_PAST_AUXILIARIES = frozenset({"ist", "sind", "is", "zijn"})
_AUXILIARY_ADVERBS = frozenset(
    {
        "successfully",
        "already",
        "just",
        "erfolgreich",
        "bereits",
        "schon",
        "ja",
        "ya",
        "deja",
        "gia",
        "al",
    }
)


def _clock_number(s: str, found: re.Match[str]) -> bool:
    """Return True when a number written as a date is a clock: "um 11.05 Uhr"."""
    return bool(
        _CLOCK_LEAD_RE.search(s, max(0, found.start() - 8), found.start())
        or _CLOCK_TAIL_RE.match(s, found.end())
    )


def _after_past_auxiliary(tokens: list[str], lang: str | None) -> bool:
    """Return True when the words before a participle make it a past one."""
    for token in reversed(tokens[-3:]):
        if token in _PAST_AUXILIARIES or (
            lang in ("de", "nl") and token in _GERMANIC_PAST_AUXILIARIES
        ):
            return True
        if token not in _AUXILIARY_ADVERBS:
            return False
    return False


def _date_of(found: re.Match[str], today: date) -> date | None:
    """Return the day a date names, in the year nearest to ``today``."""
    day = int(found.group(1))
    month = int(found.group(2)) if found.group(2).isdigit() else MONTHS[found.group(2)]
    candidates = []
    for year in (today.year - 1, today.year, today.year + 1):
        try:
            candidates.append(date(year, month, day))
        except ValueError:
            continue
    return min(candidates, key=lambda d: abs(d - today), default=None)


def _last_weekday(s: str, found: re.Match[str]) -> bool:
    """Return True when the words next to a weekday place it in the past.

    "last Monday", "am vergangenen Montag", "el pasado lunes",
    "segunda-feira passada", "lundi dernier", "lunedì scorso", "afgelopen
    maandag" (see ``PAST_WEEKDAY_LEADS``). Not one placed in a month or
    before a day: "the last Monday before Christmas", "am letzten Montag
    des Monats" (see ``_placed_weekday``).
    """
    before = _TOKEN_RE.findall(s, max(0, found.start() - 24), found.start())
    after = _NEXT_WORD_RE.match(s, found.end())
    if after is not None and after.group(1) in PAST_WEEKDAY_TAILS:
        return True
    return bool(before and before[-1] in PAST_WEEKDAY_LEADS) and not _placed_after(
        s, found.end()
    )


def _placed_after(s: str, end: int) -> bool:
    """Return True when the words after a weekday place it in a month or before a day.

    "… Monday of the month", "… Monday before Christmas", "… Montag des
    Monats", "… Montag vor Weihnachten", "… Monday in December".
    """
    after = _NEXT_WORD_RE.match(s, end)
    if after is None:
        return False
    if after.group(1) in PLACED_WEEKDAY_TAILS:
        return True
    month = _NEXT_WORD_RE.match(s, after.end())
    return after.group(1) == "in" and month is not None and month.group(1) in MONTHS


def _placed_weekday(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]`` names a weekday placed in a month or before a day.

    "the last Monday before Christmas", "am letzten Montag des Monats": a
    day Parcels doesn't work out, so it gives none.
    """
    return any(
        (before := _TOKEN_RE.findall(s, max(0, found.start() - 24), found.start()))
        and before[-1] in PAST_WEEKDAY_LEADS
        and _placed_after(s, found.end())
        for found in phrase_regex(_WEEKDAY_NAMES).finditer(s, start, end)
    )


def _day_named(
    s: str,
    start: int,
    end: int,
    today: date | None,
    *,
    past: bool = False,
    coming: bool = False,
    today_ahead: bool = False,
) -> str | None:
    """Return whether ``s[start:end]`` names a day after the e-mail's, or not.

    ``_LATER`` for tomorrow, a date after ``today`` (the e-mail's day) or a
    weekday to come; ``_EARLIER`` for today or yesterday, whatever numbers
    follow, a date on or before ``today``, or the weekday of today or
    yesterday; None when it names no day. A clock written as a date isn't
    one: "heute um 11.05 Uhr", "today at 11.05am". A date beats a weekday:
    "on Saturday, 5 December". With ``past``, any weekday is the last one:
    the participle has a past auxiliary ("was delivered by our driver on
    Saturday") or someone took it ("… on Monday and signed for by Alex"),
    or a time and nothing tells the parcel is still to come ("Delivered by
    DPD on Monday at 14:32"). With ``coming``, any weekday is the coming
    one, today's included, and today is still to come, said or as its
    date: nothing dates a participle with its agent ("Delivered by DPD on
    Monday", "Delivered by DPD today", "Delivered by DPD on 4 December" in
    an e-mail of the 4th). With ``today_ahead``, only today is still to
    come, said, as its date or as its weekday: a label block without a time
    ("Delivery day: Thursday" in Thursday's e-mail, "Date: today"). A
    weekday the words next to it place in the past is the last one, as
    "last Monday" (see ``_last_weekday``). Without ``today``, only the
    words for today, yesterday and tomorrow count.
    """
    if _says_tomorrow(s, start, end):
        return _LATER
    if phrase_regex(_PAST_DAYS_NOT_FRENCH).search(s, start, end):
        return _EARLIER
    if phrase_regex(TODAY).search(s, start, end):
        return _LATER if coming or today_ahead else _EARLIER
    if today is None:
        return None
    if days := _dates_named(s, start, end, today):
        last = max(day for _, day in days)
        ahead = last > today or ((coming or today_ahead) and last == today)
        return _LATER if ahead else _EARLIER
    for found in phrase_regex(_WEEKDAY_NAMES).finditer(s, start, end):
        if found.group(0) in _ORDINAL_WEEKDAYS:
            continue
        if past or _last_weekday(s, found):
            return _EARLIER
        ahead = (WEEKDAYS[found.group(0)] - today.weekday()) % 7
        # Today and yesterday, unless still to come.
        if coming or ahead not in (0, 6) or (today_ahead and ahead == 0):
            return _LATER
        return _EARLIER
    return None


def _dates_named(
    s: str, start: int, end: int, today: date
) -> list[tuple[re.Match[str], date]]:
    """Return the dates in ``s[start:end]`` with the days they name, clocks aside."""
    days = []
    for regex in (_NAMED_DAY_RE, _NUMERIC_DAY_RE):
        for found in regex.finditer(s, start, end):
            if found.start() > 0 and s[found.start() - 1].isdigit():
                continue
            if regex is _NUMERIC_DAY_RE and _clock_number(s, found):
                continue
            if (day := _date_of(found, today)) is not None:
                days.append((found, day))
    return days


# What may come between a weekday and its date: "Monday 7 December", "lunes,
# 7 de diciembre", "Montag, den 7. Dezember".
_WEEKDAY_DATE_GAP_RE = re.compile(
    r"[^\S\n]*,?[^\S\n]*(?:(?:den|the|dia|el|le|il)[^\S\n]+)?"
)


def _dated_before(
    s: str, start: int, end: int, lang: str | None, today: date | None
) -> bool:
    """Return True when the first day ``s[start:end]`` names is before ``today``.

    The day right after a delivery's agent is its own: yesterday, a date
    before the e-mail's, with its weekday or not, or a weekday placed in
    the past. A time window then tells when it came: "Delivered by DPD
    yesterday between 10:49 and 11:49", "… on Monday 7 December between …",
    "… last Monday between …". A day named after another one is another
    event's: "… on Monday between 10:49 and 11:49 (shipped yesterday)", "…
    on Monday, 10:49-11:49 - order of 07/12/2026".
    """
    days = _PAST_DAYS if lang == "fr" else _PAST_DAYS_NOT_FRENCH
    named: list[tuple[int, int, bool | None]] = [
        (found.start(), found.end(), True)
        for found in phrase_regex(days).finditer(s, start, end)
    ]
    named += [
        (found.start(), found.end(), False)
        for found in phrase_regex((*TODAY, *_TOMORROW_WORDS)).finditer(s, start, end)
    ]
    dates: list[tuple[re.Match[str], bool]] = []
    if today is not None:
        dates = [
            (found, day < today) for found, day in _dates_named(s, start, end, today)
        ]
        named += [(found.start(), found.end(), before) for found, before in dates]
        named += [
            (found.start(), found.end(), _last_weekday(s, found) or None)
            for found in phrase_regex(_WEEKDAY_NAMES).finditer(s, start, end)
            if found.group(0) not in _ORDINAL_WEEKDAYS
        ]
    if not named:
        return False
    _, stop, first = min(named, key=lambda item: item[0])
    if first is not None:
        return first
    # A weekday that nothing places is its date's, if one follows it.
    gap = _WEEKDAY_DATE_GAP_RE.match(s, stop)
    return any(found.start() == gap.end() and before for found, before in dates)


def _guessed(s: str, start: int, clock: re.Match[str]) -> bool:
    """Return True when the words around a clock make it a window or a guess.

    Read from ``start``: "between 10:00 and 12:00", "ab 14:00 Uhr", "por
    volta das 14:00", "by 18:00", "über Mittag"; or right after it: "às 14
    horas aproximadamente", "at 2 o'clock or later".
    """
    last = _TOKEN_RE.findall(s, start, clock.start())[-3:]
    after = _NEXT_WORD_RE.match(s, clock.end())
    return (
        any(token in WINDOW_WORDS for token in last)
        or bool(last and last[-1] in WINDOW_NEXT_WORDS)
        or (after is not None and after.group(1) in WINDOW_AFTER_WORDS)
    )


def _delivery_time(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]`` gives a delivery's time.

    A clock that no window or guess brings: "at 14:32", "um 11.05 Uhr", "um
    14 Uhr", "às 14 horas", "at noon", not "ab 14:00 Uhr" or "by 18:00". A
    window's clocks would count: read windows first (see ``_window_near``).
    """
    clocks = [
        *_CLOCK_RE.finditer(s, start, end),
        *_HOUR_RE.finditer(s, start, end),
        *_HOUR_IN_WORDS_RE.finditer(s, start, end),
        *(
            found
            for found in _NUMERIC_DAY_RE.finditer(s, start, end)
            if not (found.start() > 0 and s[found.start() - 1].isdigit())
            and _clock_number(s, found)
        ),
    ]
    return any(not _guessed(s, start, clock) for clock in clocks)


def _delivered_at(
    s: str,
    match: _KindMatch,
    lead: int,
    end: int,
    lang: str | None,
    today: date | None = None,
    *,
    past: bool = False,
) -> bool:
    """Return True when the words after a delivery's participle date it.

    A yesterday; or today, or a date on or before the e-mail's day, with at
    most one clock that no window brings, and nothing to come: "delivered
    by our partner today at 14:32", "Delivered by DPD: today at 14:32",
    "zugestellt von DPD am 04.12. um 14:32 Uhr", "zugestellt von DPD am
    04.12." in an e-mail of the 4th. A day counts only when no future or
    tomorrow comes before the participle, from ``lead``. "Delivered by DPD
    between 14:00 and 16:00", "delivered by our partner tomorrow at 10:00",
    "zugestellt von DPD am 05.12." in an e-mail of the 4th and "expected
    to arrive tomorrow, delivered by our partner at 10:00" are forecasts.
    """
    start = match.end
    if _says_tomorrow(s, start, end):
        return False
    days = _PAST_DAYS if lang == "fr" else _PAST_DAYS_NOT_FRENCH
    if phrase_regex(days).search(s, start, end):
        return True
    clocks = list(_CLOCK_RE.finditer(s, start, end))
    if len(clocks) > 1:
        return False
    if clocks and _guessed(s, start, clocks[0]):
        return False
    if today is None:
        # Without the e-mail's day, a day needs its clock, as before.
        if not clocks or (
            phrase_regex(TODAY).search(s, start, end) is None
            and _DAY_DATE_RE.search(s, start, end) is None
        ):
            return False
    elif _day_named(s, start, end, today, past=past) != _EARLIER:
        return False
    return not _says_tomorrow(s, lead, match.start) and not any(
        token in FUTURE_WORDS for token in _TOKEN_RE.findall(s, lead, match.start)
    )


def _past_expectation(before: list[str]) -> bool:
    """Return True when the words before an expectation make it past.

    "was expected on Monday", "was expected to arrive on Monday".
    """
    if before and before[-1] in PAST_TO_BE_WORDS:
        return True
    return (
        len(before) >= 3
        and before[-1] == "to"
        and before[-2] in EXPECTED_WORDS
        and before[-3] in PAST_TO_BE_WORDS
    )


def _compared(before: list[str]) -> bool:
    """Return True when the words before an expectation compare with it.

    "earlier than expected", "wie erwartet", "antes de lo previsto", "mais
    cedo do que o previsto", "comme prévu": the delivery came.
    """
    if not before:
        return False
    if before[-1] in COMPARISON_WORDS:
        return True
    return (
        len(before) >= 2
        and before[-1] in COMPARISON_ARTICLES
        and before[-2] in COMPARISON_ARTICLE_LEADS
    )


def _forecast_cue(tokens: list[str]) -> bool | None:
    """Return whether the words before a delivery's agent forecast it.

    The nearest cue decides: True for a future or an expectation ("It is
    due to arrive in 4-5 business days, delivered by …", "Voraussichtliche
    Zustellung: 4-5 Werktage, zugestellt durch …", "Deve chegar dentro de
    4-5 dias úteis, entregue pelo …"), False for a past or an arrival ("was
    expected on Monday and delivered by …", "arrived as expected, delivered
    by …"), and None for neither. An arrival at a place on the way is
    neither: "Arrived at local depot \u2013 delivered by DPD on Monday" (see
    ``_arrived_on_way``).
    """
    first = max(0, len(tokens) - 12)
    for index in range(len(tokens) - 1, first - 1, -1):
        token, before = tokens[index], tokens[:index]
        if token in ARRIVED_WORDS or (
            token in FRENCH_ARRIVAL_WORDS and before and before[-1] in FRENCH_ETRE_WORDS
        ):
            if _arrived_on_way(tokens, index):
                continue
            return False
        if token in FUTURE_WORDS:
            return True
        if token in EXPECTED_WORDS or token in FORECAST_WORDS:
            if (
                _past_expectation(before)
                or (token in EXPECTED_PARTICIPLES and _compared(before))
                # "Estimado cliente": a greeting.
                or (index + 1 < len(tokens) and tokens[index + 1] in SALUTATION_NOUNS)
            ):
                continue
            return True
        if token in PAST_WORDS:
            return False
    return None


def _arrived_on_way(tokens: list[str], index: int) -> bool:
    """Return True when the arrival at ``tokens[index]`` is at a place on the way.

    "Arrived at local depot", "Chegou ao centro operacional", "Ha llegado a
    la delegación", "Im Depot angekommen", "Arrivato al deposito",
    "Aangekomen in het depot": a step of the parcel's journey (see
    ``TRANSIT_PLACE_WORDS``).
    """
    near = " ".join(
        (*tokens[max(0, index - 3) : index], *tokens[index + 1 : index + 5])
    )
    return phrase_regex(TRANSIT_PLACE_WORDS).search(near) is not None


def _told_done(tokens: list[str]) -> bool:
    """Return True when the nearest cue before a delivery's agent tells it came.

    An arrival, or an expectation made past or compared: "arrived as
    expected, delivered by …", "was expected on Monday and delivered by …".
    A form of "to be" tells nothing of it: "is on its way, delivered by …",
    nor does an arrival at a place on the way: "Arrived at local depot
    \u2013 delivered by DPD on Monday" (see ``_arrived_on_way``).
    """
    first = max(0, len(tokens) - 12)
    for index in range(len(tokens) - 1, first - 1, -1):
        token, before = tokens[index], tokens[:index]
        if token in ARRIVED_WORDS or (
            token in FRENCH_ARRIVAL_WORDS and before and before[-1] in FRENCH_ETRE_WORDS
        ):
            if _arrived_on_way(tokens, index):
                continue
            return True
        if token in FUTURE_WORDS or token in PAST_WORDS:
            return False
        if token in EXPECTED_WORDS or token in FORECAST_WORDS:
            return _past_expectation(before) or (
                token in EXPECTED_PARTICIPLES and _compared(before)
            )
    return False


# An order named with its number: "order #5502", "Bestellung Nr. 5502".
_NUMBERED_ORDER_RE = re.compile(
    r"(?<![a-z0-9])(?:order|bestellung|encomenda|pedido|commande|ordine|bestelling)"
    r"(?![a-z0-9])[^a-z0-9\n]{0,4}(?:(?:no|nr|n|nummer|number|numero|num)"
    r"[^a-z0-9\n]{0,3})?[0-9]{3,}"
)


def _other_news(s: str, start: int, end: int) -> bool:
    """Return True when the clause ``s[start:end]`` is news of something else.

    An invoice, a refund, a receipt, a credit or a returns label ("Your
    invoice will arrive by e-mail"), a voucher, a gift or points (see
    ``_rewards``), or an order named with its number that is still to come,
    as another parcel is: "Your order #5502 is still on its way".
    """
    if phrase_regex(OTHER_NEWS_WORDS).search(s, start, end) or _rewards(s, start, end):
        return True
    return _NUMBERED_ORDER_RE.search(s, start, end) is not None and any(
        token in STILL_WORDS for token in _TOKEN_RE.findall(s, start, end)
    )


def _told_coming(
    s: str,
    text: str,
    lang: str | None,
    *,
    day_labels: bool = True,
    futures: bool = False,
    expectations: bool = True,
) -> bool:
    """Return True when ``s`` tells its parcel is still to come.

    It was sent or is on its way ("Your order has been dispatched", "Your
    parcel is in transit"), it will arrive ("arrives on Monday", "llegará
    el lunes"), or it's expected ("Expected delivery: Tuesday", "was
    expected on Monday", "Previsão de entrega"). A sentence about the
    e-mail itself ("Diese E-Mail wurde automatisch versandt") or another
    parcel doesn't count, nor does news of something else (see
    ``_other_news``), a question, a condition or a negation ("Did it arrive
    safely?", "If it doesn't arrive, …"), a comparison ("as expected") or a
    greeting ("Estimado cliente"). Without ``day_labels``, a delivery day's
    label doesn't count either: table cells label the day it came with it
    ("Delivery day | Monday at 14:32"). With ``futures``, a delivery in the
    future does too: "We will deliver it today", "Lo entregaremos hoy",
    "Delivery tomorrow", "Zustellung morgen". Without ``expectations``,
    only that it was sent or is on its way counts.
    """
    labels = (
        EXPECTATION_LABELS if day_labels else EXPECTATION_LABELS - DELIVERY_DAY_LABELS
    )
    expected = phrase_regex(
        tuple(EXPECTED_WORDS | labels | (FORECAST_WORDS - SHOULD_WORDS))
    )
    future = phrase_regex(FUTURE_AUXILIARIES)
    tomorrow = phrase_regex(_TOMORROW_WORDS)
    regexes = [phrase_regex((*COMING_PHRASES, *ONWARD_PHRASES))]
    if expectations:
        regexes.append(expected)
    if futures:
        regexes += [future, _FUTURE_DELIVERY_RE, tomorrow]
    for regex in regexes:
        for found in regex.finditer(s):
            start, end = _clause(s, text, found.start(), found.end(), lang)
            before = _tokens_before(s, start, found.start())
            if (
                (end < len(s) and s[end] == "?")
                or _conditional_regex().search(s, start, found.start())
                or _negated(before)
                or phrase_regex(MESSAGE_WORDS).search(s, start, found.start())
                or _names_parcel(s, start, end) is False
                or phrase_regex(OTHER_ORDER_PHRASES).search(s, start, end)
                or _other_news(s, start, end)
            ):
                continue
            if regex is expected:
                after = _TOKEN_RE.findall(s, found.end(), end)[:1]
                if _compared(before) or (after and after[0] in SALUTATION_NOUNS):
                    continue
            if regex is future and not _DELIVERY_VERB_RE.search(s, start, end):
                continue
            if regex is tomorrow and not (
                _says_tomorrow(s, found.start(), found.end())
                and (
                    _DELIVERY_VERB_RE.search(s, start, end)
                    or _DELIVERY_NOUN_RE.search(s, start, end)
                )
            ):
                continue
            return True
    return False


def _forecast_above(
    s: str, text: str, clause_start: int, clause_end: int, lang: str | None
) -> bool:
    """Return True when the clause above a labelled delivery tells it's a forecast.

    "Estimated delivery: 4-5 business days\nDelivered by: our local delivery
    partner", "Your parcel will arrive on Monday. Delivered by DPD on
    Monday." A clause with a date ahead tells its own day.
    """
    if clause_start <= 0 or _DATE_AHEAD_RE.search(s, clause_start, clause_end):
        return False
    above = clause_start - 1
    while above > 0 and (s[above - 1].isspace() or _BOUNDARY_RE.match(s, above - 1)):
        above -= 1
    if above <= 0:
        return False
    above_start = _clause(s, text, above, above, lang)[0]
    return bool(_forecast_cue(_tokens_before(s, above_start, above)))


def _role_footer(s: str, match: _KindMatch) -> bool:
    """Return True for a delivery's agent named among a footer's roles.

    "Shipped with Loja Exemplo · Delivered by DHL eCommerce" names who
    delivers, not that it was delivered.
    """
    line_start = s.rfind("\n", 0, match.start) + 1
    line_end = s.find("\n", match.end)
    if line_end < 0:
        line_end = len(s)
    if _DATE_AHEAD_RE.search(s, line_start, line_end):
        return False
    parts = [line_start] + [
        separator.end()
        for separator in _FOOTER_SEPARATOR_RE.finditer(s, line_start, line_end)
    ]
    own = max(part for part in parts if part <= match.start)
    if s[own : match.start].strip(" -*>"):
        return False
    roles = phrase_regex(ROLE_LABELS)
    for part in parts:
        if part == own:
            continue
        while part < line_end and s[part] == " ":
            part += 1
        if roles.match(s, part):
            return True
    return False


# A day by which a delivery is due, not when it came: "Delivered by Monday",
# "get it delivered by tomorrow", "Zugestellt bis Montag", "Entregue até
# segunda-feira", "Livré d'ici lundi", "Consegnato entro lunedì".
_DEADLINE_RE = re.compile(
    r"[ \t]*(?:by|bis(?:[ \t]+spatestens)?|spatestens|ate|d'ici|avant|entro"
    r"|uiterlijk)[ \t]+"
)
_DEADLINE_DAY_RE = re.compile(
    r"[a-z]+(?:-feira)?|[0-9]{1,2}(?:[./-][0-9]{1,2}\.?"
    r"|(?:\.|st|nd|rd|th|er|o)?[^\S\n]*(?:de[^\S\n]+)?[a-z]+)"
)
# A participle's agent as a label: "Delivered by: DPD", "Livré par : GLS".
_AGENT_LABEL_RE = re.compile(r"[ \t]*:")
# How many words table cells may give after a participle and its agent, read
# as a label without its colon: "Delivered by | DPD" reads "Delivered by DPD".
_AGENT_CELL_WORDS = 4
# How many lines above and below such a label its block may have.
_LABEL_BLOCK_LINES = 4


def _agent_cell(s: str, match: _KindMatch, agent_end: int, clause_end: int) -> bool:
    """Return True for a participle and its agent laid out as a label in cells.

    An HTML table's cells read as one line, without a colon: "Delivered by
    DPD" for "Delivered by | DPD". The participle opens its line, and a few
    words end it, with no stop in between.
    """
    line_start = s.rfind("\n", 0, match.start) + 1
    line_end = s.find("\n", match.end)
    if line_end < 0:
        line_end = len(s)
    words = _WORDS_RE.findall(s, agent_end, line_end)
    return (
        not s[line_start : match.start].strip(" -*>\u2022\u00b7")
        and clause_end == line_end
        and 0 < len(words) <= _AGENT_CELL_WORDS
    )


def _block_lines(s: str, start: int) -> list[tuple[int, int]]:
    """Return the bounds of the line at ``start`` and its neighbours, up to blank lines."""
    first = s.rfind("\n", 0, start) + 1
    last = s.find("\n", start)
    lines = [(first, len(s) if last < 0 else last)]
    for _ in range(_LABEL_BLOCK_LINES):
        end = lines[0][0] - 1
        if end < 0:
            break
        begin = s.rfind("\n", 0, end) + 1
        if not s[begin:end].strip():
            break
        lines.insert(0, (begin, end))
    for _ in range(_LABEL_BLOCK_LINES):
        begin = lines[-1][1] + 1
        if begin > len(s):
            break
        end = s.find("\n", begin)
        end = len(s) if end < 0 else end
        if not s[begin:end].strip():
            break
        lines.append((begin, end))
    return lines


def _labelled_forecast(
    s: str, start: int, today: date | None, *, past: bool = False
) -> bool:
    """Return True when the labels around a "Delivered by:" label tell a forecast.

    A time window ("Time slot: 10:49 - 11:49"), or a day after the e-mail's
    ("Delivery day: Monday") with none on or before it. Without a time in
    the block, today's weekday counts as such a day ("Delivery day:
    Thursday" in Thursday's e-mail). A date on or before it ("Date:
    10.12.2026, 14:32"), a time ("Time: 14:32"), a recipient ("Signed by:
    Alex") or nothing more tell a delivery. With ``past``, a weekday with a
    time on its line is the last one, as in a sentence: table cells that
    nothing tells are still to come ("Delivered by | DPD" over "Delivery
    day | Monday at 14:32").
    """
    lines = _block_lines(s, start)
    for begin, end in lines:
        window = parse_time_window(s[begin:end])
        if window is not None and window[0] and window[1]:
            return True
    times = [_delivery_time(s, begin, end) for begin, end in lines]
    named = {
        _day_named(
            s, begin, end, today, past=past and timed, today_ahead=not any(times)
        )
        for (begin, end), timed in zip(lines, times, strict=True)
    }
    return _LATER in named and _EARLIER not in named


def _due_by(s: str, start: int, today: date | None) -> bool:
    """Return True when a deadline for a day to come follows ``start``."""
    lead = _DEADLINE_RE.match(s, start)
    if lead is None:
        return False
    day = _DEADLINE_DAY_RE.match(s, lead.end())
    return day is not None and _day_named(s, day.start(), day.end(), today) == _LATER


def _window_near(
    s: str,
    text: str,
    clause_start: int,
    clause_end: int,
    lang: str | None,
    *,
    timed: bool,
    own: tuple[int, int] | None = None,
) -> bool:
    """Return True when a time window comes with a participle and its agent.

    In its sentence ("Delivered by DPD on Thursday, your driver Sam arrives
    10:49-11:49") or, unless ``timed`` (that sentence gives a delivery
    time), in the next one ("Delivered by DPD. Your driver Sam arrives
    10:49-11:49."). Opening hours and a line of other dates don't count,
    unless the window is in ``own``, the participle's own part of its
    sentence, apart from those dates: "Delivered by DPD on Monday between
    10:49 and 11:49, ordered on 7 December".
    """
    spans = [(clause_start, clause_end)]
    if own is not None:
        spans.insert(0, own)
    if not timed and (following := _next_sentence(s, text, clause_end, lang)):
        spans.append(following)
    for start, end in spans:
        if _skip_eta_line(s[start:end]):
            continue
        window = parse_time_window(text[start:end])
        if window is not None and window[0] and window[1]:
            return True
    return False


_LINE_RE = re.compile(r"[^\n]+")


def _window_in(s: str, text: str) -> bool:
    """Return True when a time window comes on any line of ``s``.

    "Your slot: 10:49 - 11:49", "Delivery tomorrow between 10:49 and 11:49
    for your second parcel". Opening hours and a line of other dates don't
    count, as for ``_window_near``.
    """
    for line in _LINE_RE.finditer(s):
        if _skip_eta_line(line.group(0)):
            continue
        window = parse_time_window(text[line.start() : line.end()])
        if window is not None and window[0] and window[1]:
            return True
    return False


# Where a part of a sentence ends: "Delivered by DPD on Monday, …", "… (…)",
# "… - …".
_PART_END_RE = re.compile(r",(?![0-9])|:(?![0-9])|[()\[\]]|(?<!\S)-(?!\S)")
# "And" between a delivery and what came next, in its folded sentence.
_THEN_WORDS = frozenset({"and", "und", "sowie", "e", "ed", "y", "et", "en"})
# Words quoted, as a note or an instruction: "leave with the neighbour",
# „bei Ihrem Nachbarn abgeben“, «dejar a tu vecino». One left open runs to
# the end of its line; an apostrophe between letters opens or closes none.
_QUOTED_RE = re.compile(
    r'"[^"\n]*"?|\u201c[^\u201d\n]*\u201d?|\u201e[^\u201c\u201d\n]*[\u201c\u201d]?'
    r"|\u00ab[^\u00bb\n]*\u00bb?|\u2039[^\u203a\n]*\u203a?"
    r"|(?<![a-z0-9])'(?:[^'\n]|(?<=[a-z])'(?=[a-z]))*'(?![a-z0-9])"
)


def _handed_to_user(
    s: str,
    text: str,
    start: int,
    end: int,
    lang: str | None,
    *,
    hints: bool = False,
    neighbours: bool = True,
) -> bool:
    """Return True when the rest of a delivery's sentence tells who took it.

    ``s[start:end]`` follows its participle. Someone signed for it or
    received it, or it was left with them, told as what came next
    ("Delivered by DPD today and signed for by Alex", "…, left with your
    neighbour at no. 12"), or the user's neighbour got it, named in its
    first part ("Delivered by DPD today to your neighbour at no. 12",
    "Zugestellt von DPD heute bei Ihrem Nachbarn"). Not when the sentence,
    read past a house number's full stop, asks, sets a condition, offers a
    choice, tells the user's choice or a rule, or speaks of what's to come:
    "to you or your neighbour", "bei Abwesenheit an einen Nachbarn",
    "eventueel bij de buren", "auch an Nachbarn", "left with a neighbour if
    needed", "to your neighbour at no. 12 or to a parcel shop", "we'll
    leave it with your neighbour", "to the neighbour you chose", "beim
    Nachbarn Ihrer Wahl", "signed for by the recipient upon delivery",
    "signed for by an adult only". Nor in quoted words, a note's or an
    instruction's: 'with your note "leave with the neighbour at no. 5"'. A
    place it was left at may be a pickup point or a safe place to come, and
    a service's name is no one: "Royal Mail Signed For". Without
    ``neighbours``, a neighbour is no one either: "…, left with your
    neighbour", "signed for by your neighbour". With ``hints``, a signer who
    is a role, a safe place and a photo count too, as signs that it may have
    come: "signed for by Alex, the recipient", "Delivered by DPD today to
    your safe place" (see ``_handover_doubted``).
    """
    stop = end
    # "at no. 12 or …": a number after the full stop goes on with the sentence.
    while (
        stop < len(s)
        and s[stop] == "."
        and (number := _FIRST_CHAR_RE.search(s, stop + 1)) is not None
        and number.start() <= stop + 2
        and s[number.start()].isdigit()
    ):
        stop = _clause(s, text, number.start(), number.start(), lang)[1]
    if (
        (stop < len(s) and s[stop] == "?")
        or _conditional_regex().search(s, start, stop)
        or phrase_regex(AT_DELIVERY_PHRASES).search(s, start, stop)
        or any(
            token in FUTURE_WORDS
            or token in HANDOVER_DOUBT_WORDS
            or (token in HANDOVER_ROLE_WORDS and not hints)
            or token in OPTION_WORDS
            or token.endswith("'ll")
            for token in _TOKEN_RE.findall(s, start, stop)
        )
    ):
        return False
    quoted = [
        found.span()
        for found in _QUOTED_RE.finditer(s, s.rfind("\n", 0, start) + 1, stop)
    ]
    # A partner, a depot or a pickup point that took it makes it a hand-over.
    handover = phrase_regex(
        (*HANDOVER_PARTNER_WORDS, *HANDOVER_FACILITY_WORDS, *PICKUP_PLACES)
    )
    for found in phrase_regex(TAKEN_BY_PHRASES).finditer(s, start, end):
        before = _tokens_before(s, start, found.start())
        told_next = any(token in _THEN_WORDS for token in before) or bool(
            _COMMA_RE.search(s, start, found.start())
        )
        if (
            told_next
            and not _negated(before)
            and not handover.search(s, found.end(), stop)
            and not any(low <= found.start() < high for low, high in quoted)
            and (
                neighbours
                or not phrase_regex(NEIGHBOUR_WORDS).search(s, found.end(), stop)
            )
        ):
            return True
    part = _PART_END_RE.search(s, start, end)
    for found in phrase_regex(NEIGHBOUR_PHRASES).finditer(
        s, start, end if part is None else part.start()
    ):
        before = _tokens_before(s, start, found.start())
        after = _NEXT_WORD_RE.match(s, found.end())
        if neighbours and not (
            _negated(before)
            or any(token in HANDOVER_OR_WORDS for token in before[-2:])
            or (after is not None and after.group(1) in HANDOVER_OR_WORDS)
            or any(low <= found.start() < high for low, high in quoted)
        ):
            return True
    # A neighbour after an option is one to come: "a ti o a un vecino".
    return hints and any(
        not (
            _negated(before := _tokens_before(s, start, found.start()), lang)
            or any(
                token in NEIGHBOUR_OR_WORDS.get(found.group(0), ())
                for token in before[-3:]
            )
            or any(low <= found.start() < high for low, high in quoted)
        )
        for found in phrase_regex(HANDOVER_HINT_PHRASES).finditer(s, start, stop)
    )


# A proof of delivery said to be there now, folded: a verb of being, then
# within a few words one of being available ("Your photo proof of delivery
# is available in the app", "O comprovativo de entrega está disponível na
# app", "Ihr Zustellfoto ist in der App verfügbar").
_PROOF_NOW_RE = re.compile(
    r"(?<![a-z])(?:is|are|esta|estao|encontra-se|se encuentra|estan|ist|sind|steht"
    r"|stehen|est|sont|e|sono|zijn)(?: [a-z'-]+){0,4} (?:available|disponivel"
    r"|disponiveis|disponible|disponibles|verfugbar|zur verfugung|disponibile"
    r"|disponibili|beschikbaar)(?![a-z])"
)


def _any_clock(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]`` holds a clock, a window's or a guess's too."""
    return bool(
        _has_clock(s, start, end)
        or _HOUR_RE.search(s, start, end)
        or _HOUR_IN_WORDS_RE.search(s, start, end)
    )


def _done_above(s: str, text: str, clause_start: int, lang: str | None) -> bool:
    """Return True when the sentence before a clause tells the parcel came.

    An arrival, or an expectation made past or compared (see
    ``_told_done``): "Your parcel arrived today at 14:32, earlier than
    expected. Delivered by our local delivery partner."
    """
    above = clause_start
    while above > 0 and (s[above - 1].isspace() or _BOUNDARY_RE.match(s, above - 1)):
        above -= 1
    if above <= 0:
        return False
    above_start = _clause(s, text, above - 1, above - 1, lang)[0]
    return _told_done(_tokens_before(s, above_start, above))


def _taken_next(s: str, text: str, end: int, lang: str | None) -> bool:
    """Return True when the sentence after ``end`` opens with who took the parcel.

    "Delivered by DPD. Signed for by Alex.", "… Recebido por Alex.": told as
    done. Not asked, under a condition, to come, a role's, a rule's or an
    option's: "It must be signed for", "Signed for by the recipient upon
    delivery".
    """
    following = _next_sentence(s, text, end, lang)
    if following is None:
        return False
    start, stop = following
    first = _FIRST_CHAR_RE.search(s, start, stop)
    if first is None or phrase_regex(TAKEN_BY_PHRASES).match(s, first.start()) is None:
        return False
    return not (
        (stop < len(s) and s[stop] == "?")
        or _conditional_regex().search(s, start, stop)
        or phrase_regex(AT_DELIVERY_PHRASES).search(s, start, stop)
        or any(
            token in FUTURE_WORDS
            or token in HANDOVER_DOUBT_WORDS
            or token in HANDOVER_ROLE_WORDS
            or token in OPTION_WORDS
            for token in _TOKEN_RE.findall(s, start, stop)
        )
    )


def _proof_next(s: str, text: str, end: int, lang: str | None) -> bool:
    """Return True when the sentence after ``end`` names a proof of delivery.

    One told as there already, or said to be there now: "Delivered by DPD
    today. Photo proof of delivery attached.", "… Adjuntamos la foto de la
    entrega.", "… Das Zustellfoto finden Sie im Anhang.", "… Your photo
    proof of delivery is available in the app." Not one asked, under a
    condition, negated, to come or promised, a forecast's: "You'll receive
    photo proof of delivery", "Receberá o comprovativo de entrega por
    e-mail", "Sie erhalten ein Zustellfoto per E-Mail", "Photo proof of
    delivery available in the app after delivery".
    """
    start = end + 1
    if start >= len(s) or s[end] == "?":
        return False
    stop = _clause(s, text, start, start, lang)[1]
    if (
        (stop < len(s) and s[stop] == "?")
        or _conditional_regex().search(s, start, stop)
        or any(
            token in FUTURE_WORDS or token.endswith("'ll")
            for token in _TOKEN_RE.findall(s, start, stop)
        )
        or not (
            phrase_regex(PROOF_THERE_PHRASES).search(s, start, stop)
            or _PROOF_NOW_RE.search(s, start, stop)
        )
        or phrase_regex(AFTER_DELIVERY_PHRASES).search(s, start, stop)
    ):
        return False
    return any(
        not _negated(_tokens_before(s, start, found.start()), lang)
        for found in phrase_regex(DELIVERY_PROOF_PHRASES).finditer(s, start, stop)
    )


def _handover_doubted(doc: _Doc) -> bool:
    """Return True when a delivery today, told with who took it, reads as to come.

    A participle with its agent and today, without a time, read as a
    delivery to come (see ``_expected_delivery``), whose sentence says who
    took it, or names a safe place, a photo, any neighbour or a place it
    was left at (see ``_handed_to_user``), or whose next sentence names a
    proof of delivery: "Delivered by DPD today and signed for by Alex" in an
    e-mail that gives a time window or a delivery tomorrow, "Delivered by
    DPD today to your safe place", "Delivered by DPD today, left at the
    door", "Delivered by DPD today to your neighbour", "Delivered by DPD
    today. Photo proof of delivery attached." It may well have come: the
    reading waits for the user, neither a delivery nor a delivery under way
    that applies on its own.
    """
    s, text, lang = doc.folded, doc.text, doc.language
    for match, clause_start, clause_end in _agent_participles(s, text, lang):
        if (
            phrase_regex(TODAY).search(s, match.end, clause_end)
            and not _delivery_time(s, match.end, clause_end)
            and (
                _handed_to_user(s, text, match.end, clause_end, lang, hints=True)
                or _proof_next(s, text, clause_end, lang)
            )
            and _expected_delivery(
                s,
                text,
                match,
                clause_start,
                clause_end,
                lang,
                doc.sender_today,
                now=doc.sender_now,
                told=_subject_coming(doc),
            )
        ):
            return True
    return False


def _coming_besides(
    s: str,
    text: str,
    match: _KindMatch,
    lang: str | None,
    today: date | None,
    *,
    others: bool,
) -> bool:
    """Return True when the e-mail tells a delivery to come, besides ``match``.

    The parcel is on its way or will be delivered (see ``_told_coming``), a
    time window comes on any of its lines (see ``_window_in``), or, with
    ``others``, another participle with its agent is a delivery to come:
    "Parcel …: delivered by DPD on Monday, left with your neighbour at no.
    12. Parcel …: delivered by DPD on Monday."
    """
    if _told_coming(s, text, lang, futures=True) or _window_in(s, text):
        return True
    return others and any(
        other.end != match.end
        and _expected_delivery(s, text, other, low, high, lang, today, others=False)
        for other, low, high in _agent_participles(s, text, lang)
    )


def _expected_delivery(
    s: str,
    text: str,
    match: _KindMatch,
    clause_start: int,
    clause_end: int,
    lang: str | None = None,
    today: date | None = None,
    *,
    others: bool = True,
    now: datetime | None = None,
    told: bool = False,
) -> bool:
    """Return True for a delivery told as expected, with who will deliver it.

    A participle without an auxiliary, followed by its agent, is a future
    delivery after words that tell it's expected, even over wrapped lines:
    "It is expected to arrive\nin 4-5 business days\ndelivered by our
    local delivery partner", "Sie wird voraussichtlich\nin 4-5
    Werktagen\nzugestellt von unserem lokalen Zustellpartner". So is one
    labelled under a forecast ("Estimated delivery: 4-5 business
    days\nDelivered by: our local delivery partner") or in a footer of
    roles, and one whose agent comes with a day after ``today``, the
    e-mail's, whatever comes before: "was expected on Monday and delivered
    by our partner tomorrow at 14:32", "Delivered by DPD on 5 December" in
    an e-mail of the 4th. "Your parcel was delivered by our driver" and
    "was expected on Monday and delivered by our partner today at 14:32"
    were delivered. A deadline is a forecast too ("Delivered by Monday",
    "Zugestellt bis Montag"), and so is an agent given as a label among
    labels of a delivery to come (see ``_labelled_forecast``), in table
    cells too ("Delivered by | DPD", see ``_agent_cell``).

    In doubt, the delivery is still to come: the next news corrects a
    delivery to come, not a false delivery. Without a past auxiliary, an
    arrival or a past expectation before it, a time window in its sentence,
    or in the next one when it gives no time, makes it a forecast
    ("Delivered by DPD on Thursday, your driver Sam arrives 10:49-11:49"),
    unless the first day after its agent is before the e-mail's
    ("Delivered by DPD yesterday between 10:49 and 11:49", see
    ``_dated_before``), or in its own part of the sentence, apart from
    another event's date ("Delivered by DPD on Monday between 10:49 and
    11:49, ordered on 7 December"). So does a time to come in days, without
    a past auxiliary: "is delivered by DPD within 2 days", "é entregue pelos
    CTT em 2 a 3 dias úteis". Without a time either, a weekday is the
    coming one, today's included, and today is still to come, said, as a
    part of it or as its date: "Delivered by DPD on Monday.", "Entregue pela
    DPD na segunda-feira.", "Delivered by DPD today.", "Delivered by DPD
    this morning.", "Delivered by DPD on 4 December" in an e-mail of the
    4th. Without a day, it's to come in news that the parcel is on its way
    or was sent, in the e-mail's text or, with ``told``, its subject: "Your
    order has been dispatched. Delivered by DPD.", "Your parcel is on its
    way, delivered by our partner", unless a clock comes with it
    ("Delivered by 14:32"), the next sentence says who took it ("Delivered
    by DPD. Signed for by Alex.", see ``_taken_next``) or the one before
    that it came ("… arrived today at 14:32, earlier than expected.
    Delivered by our local delivery partner.", see ``_done_above``); a
    label is read with its block (see ``_labelled_forecast``). With a time,
    a weekday is the last one,
    unless something tells the parcel is still to come: "Delivered by DPD
    on Monday at 14:32". With ``now``, the e-mail's time, a time later than
    it on its day tells one to come: "Delivered by DPD on Monday at 14:32"
    in Monday's e-mail of 09:00 (see ``_later_today``). Yesterday, a date
    before the e-mail's, or on it with a time, and a weekday placed in the
    past ("last Monday", "lundi dernier", not "the last Monday before
    Christmas") tell a delivery. So does someone
    who took it, as a past auxiliary does, when nothing in the e-mail tells
    a delivery to come, a time window anywhere or, with ``others``, another
    delivery to come included (see ``_handed_to_user`` and
    ``_coming_besides``): "Delivered by DPD today and signed for by Alex",
    "Delivered by DPD on Monday, left with your neighbour". A neighbour
    doesn't, today: "Delivered by DPD today to your neighbour" may be one to
    come, and waits for the user (see ``_handover_doubted``). Without its
    agent, a participle dated only by a weekday reads as one to come too
    (see ``_weekday_ahead``): "Delivered on Monday.", "Zugestellt am
    Montag".
    """
    if _due_by(s, match.end, today):
        return True
    agent = _DELIVERY_AGENT_RE.match(s, match.end)
    if agent is None:
        return _weekday_ahead(s, text, match, clause_start, clause_end, lang, today)
    lead = _wrapped_start(s, text, clause_start)
    tokens = _tokens_before(s, lead, match.start)
    cue = _forecast_cue(tokens)
    # A label: the clause above tells whether it's a forecast.
    above = not tokens and _forecast_above(s, text, clause_start, clause_end, lang)
    # The phrase found may hold the auxiliary: "was delivered".
    auxiliary = _after_past_auxiliary(_tokens_before(s, lead, match.end)[:-1], lang)
    done = auxiliary or _told_done(tokens)
    part = _PART_END_RE.search(s, agent.end(), clause_end)
    own = (match.end, clause_end if part is None else part.start())
    if not auxiliary and says_duration(s[agent.end() : own[1]]):
        return True
    timed = _delivery_time(s, match.end, clause_end)
    dated = _dated_before(s, match.end, clause_end, lang, today)
    if not (done or dated) and _window_near(
        s, text, clause_start, clause_end, lang, timed=timed, own=own
    ):
        return True
    bare = not (done or timed)
    told_today = phrase_regex(TODAY).search(s, match.end, clause_end) is not None
    handed = (
        bare
        and not (cue or above)
        and _handed_to_user(
            s, text, match.end, clause_end, lang, neighbours=not told_today
        )
        and not _coming_besides(s, text, match, lang, today, others=others)
    )
    past = (
        auxiliary or handed or not (bare or cue or above or _told_coming(s, text, lang))
    )
    coming = bare and not handed
    named = _day_named(s, match.end, clause_end, today, past=past, coming=coming)
    if named == _LATER:
        return True
    if (
        now is not None
        and timed
        and not done
        and _later_today(s, match.end, clause_end, now)
    ):
        return True
    if _delivered_at(s, match, lead, clause_end, lang, today, past=past):
        return False
    colon = _AGENT_LABEL_RE.match(s, agent.end()) is not None
    cells = not (colon or tokens or done) and _agent_cell(
        s, match, agent.end(), clause_end
    )
    if (
        coming
        and named is None
        and not (colon or cells or _any_clock(s, match.end, clause_end))
        and (
            phrase_regex(THIS_PART_OF_DAY).search(s, match.end, clause_end)
            or told
            or _told_coming(s, text, lang, expectations=False)
        )
        and not _taken_next(s, text, clause_end, lang)
        and not _done_above(s, text, clause_start, lang)
    ):
        return True
    if cue is not None:
        return cue
    if above or (
        (colon or cells)
        and _labelled_forecast(
            s,
            match.start,
            today,
            past=cells and not _told_coming(s, text, lang, day_labels=False),
        )
    ):
        return True
    return _role_footer(s, match)


# How long after the e-mail a delivery's time may be, its clock running a
# little ahead of the sender's, in minutes.
_LATE_CLOCK_MARGIN = 15


def _clock_minutes(s: str, start: int, end: int) -> int | None:
    """Return the first delivery time in ``s[start:end]``, in minutes from midnight.

    A clock that no window or guess brings (see ``_delivery_time``): "at
    14:32", "um 11.05 Uhr", "um 14 Uhr", "at 2pm", "at noon".
    """
    found: list[tuple[int, int, int, re.Match[str]]] = []
    for clock in _CLOCK_RE.finditer(s, start, end):
        hour, minute = re.split(r"[:h]", clock.group(0))
        found.append((clock.start(), int(hour), int(minute), clock))
    for clock in _HOUR_RE.finditer(s, start, end):
        if (hour := re.match(r"[0-9]+", clock.group(0))) is not None:
            found.append((clock.start(), int(hour.group(0)), 0, clock))
    for clock in _NUMERIC_DAY_RE.finditer(s, start, end):
        if not (clock.start() > 0 and s[clock.start() - 1].isdigit()) and _clock_number(
            s, clock
        ):
            found.append(
                (clock.start(), int(clock.group(1)), int(clock.group(2)), clock)
            )
    for clock in _HOUR_IN_WORDS_RE.finditer(s, start, end):
        # Noon, said as such: "at noon", "um Mittag", "à midi".
        if _NOON_RE.fullmatch(clock.group(0)):
            found.append((clock.start(), 12, 0, clock))
    for _position, hour, minute, clock in sorted(found, key=lambda item: item[0]):
        if _guessed(s, start, clock) or hour > 23 or minute > 59:
            continue
        tail = _CLOCK_TAIL_RE.match(s, clock.end())
        meridiem = (tail.group(0) if tail is not None else clock.group(0)).strip()
        if meridiem.endswith(("pm", "p.m.", "p.m")) and hour < 12:
            hour += 12
        elif meridiem.endswith(("am", "a.m.", "a.m")) and hour == 12:
            hour = 0
        return hour * 60 + minute
    return None


_NOON_RE = re.compile(
    r"noon|midday|meio(?:-|[^\S\n])dia|mediodia|mittag|midi|mezzogiorno"
)


def _later_today(s: str, start: int, end: int, now: datetime) -> bool:
    """Return True when the words after a participle give a time later than ``now``.

    On ``now``'s day, said ("today at 14:32"), as its date or its weekday,
    or with no day, a time more than a quarter of an hour after the
    e-mail's tells a delivery to come: "Delivered by DPD on Monday at
    14:32" in Monday's e-mail of 09:00.
    """
    today = now.date()
    if _says_tomorrow(s, start, end) or phrase_regex(_PAST_DAYS).search(s, start, end):
        return False
    if phrase_regex(TODAY).search(s, start, end) is None:
        if days := _dates_named(s, start, end, today):
            if any(day != today for _, day in days):
                return False
        else:
            for found in phrase_regex(_WEEKDAY_NAMES).finditer(s, start, end):
                if found.group(0) in _ORDINAL_WEEKDAYS:
                    continue
                if (
                    _last_weekday(s, found)
                    or WEEKDAYS[found.group(0)] != today.weekday()
                ):
                    return False
                break
    clock = _clock_minutes(s, start, end)
    return clock is not None and clock > now.hour * 60 + now.minute + _LATE_CLOCK_MARGIN


# A delivery's participles, but plurals, which tell of parcels in general:
# "as encomendas também são entregues ao sábado".
_BARE_PARTICIPLES = frozenset(AGENT_PARTICIPLES) - {
    "entregues",
    "entregados",
    "entregadas",
    "livres",
    "livrees",
    "consegnati",
    "consegnate",
}


def _away_regex() -> re.Pattern[str]:
    """Return the places that other readings of a delivery read.

    A pickup point, a post office, a partner, a depot or a country (see
    ``_kind_matches``).
    """
    return phrase_regex(
        (
            *PICKUP_HINTS,
            *COLLECT_FACILITY_WORDS,
            *HANDOVER_PARTNER_WORDS,
            *HANDOVER_FACILITY_WORDS,
            *HANDOVER_COUNTRY_WORDS,
        )
    )


def _weekday_ahead(
    s: str,
    text: str,
    match: _KindMatch,
    clause_start: int,
    clause_end: int,
    lang: str | None,
    today: date | None,
) -> bool:
    """Return True for a participle without its agent, dated only by a weekday.

    "Delivered on Monday.", "Zugestellt am Montag", "Entregue na
    segunda-feira": a participle that opens its sentence, past a time stamp
    or a status label, and has no time, date, today or someone who took it
    after it, is dated by a weekday in its part of the sentence as the
    coming one, but for today's and yesterday's (see ``_day_named``).
    "Your parcel was delivered on Monday", "Delivered on Monday at 14:32",
    "Delivered last Monday", "Delivered to your neighbour on Monday",
    "Delivered today" and "Delivered on Thursday" in Thursday's or Friday's
    e-mail tell a delivery. A
    pickup point, a post office, a partner, a depot or a country in its
    sentence leaves it to the readings of those (see ``_away_regex``).
    """
    if today is None or s[match.start : match.end] not in _BARE_PARTICIPLES:
        return False
    lead = _wrapped_start(s, text, clause_start)
    # It opens its sentence, past a time stamp or a status label.
    if s[_lead_end(s, lead, match.start) : match.start].strip(" :-*>\u2022\u00b7"):
        return False
    part = _PART_END_RE.search(s, match.end, clause_end)
    own_end = clause_end if part is None else part.start()
    if (
        _delivery_time(s, match.end, clause_end)
        or phrase_regex(TODAY).search(s, match.end, own_end)
        or _dates_named(s, match.end, own_end, today)
        or _away_regex().search(s, clause_start, clause_end)
        or _handed_to_user(s, text, match.end, clause_end, lang)
    ):
        return False
    return _day_named(s, match.end, own_end, today) == _LATER


# How far a hand-over's partner or country may be from its participle, and
# how many words may come in between.
_HANDOVER_REACH = 60
_HANDOVER_WORDS = 5
_HANDOVER_WHERE = 3
_GAP_RE = re.compile(r"[a-z' ]*")
_LAST_WORDS_RE = re.compile(r"[a-z' ]*\Z")
_NEXT_WORD_RE = re.compile(r" *([a-z']+)")


def _handover_lead(
    words: list[str],
    leads: frozenset[str],
    *,
    dative: bool,
    fillers: frozenset[str] = HANDOVER_FILLER_WORDS,
) -> bool:
    """Return True when ``words`` end with a word in ``leads``, then fillers.

    With ``dative``, a dative word after an auxiliary leads too: "wurde dem
    Zustellpartner".
    """
    for index in range(len(words) - 1, -1, -1):
        word = words[index]
        if word in leads:
            return True
        if (
            dative
            and word in HANDOVER_DATIVE_WORDS
            and index > 0
            and words[index - 1] in PAST_WORDS
        ):
            return True
        if word not in fillers:
            return False
    return False


_NAMED_COUNTRIES = frozenset(HANDOVER_NAMED_COUNTRIES)
# A delivery verb, in any tense; "delivery" and "entrega" as nouns too.
_DELIVERY_VERB_RE = re.compile(
    r"(?<![a-z0-9])(?:deliver(?:s|ed)?|entreg\w*|zustell\w*|zugestellt|liefer\w*"
    r"|ausgeliefert|livr\w*|consegn\w*|recapit\w*|bezorg\w*|lever\w*|aflever\w*"
    r"|geleverd|afgeleverd)(?![a-z0-9])"
)
# "Delivery" and "deliveries", which ``_DELIVERY_VERB_RE`` doesn't match.
_DELIVERY_NOUN_RE = re.compile(r"(?<![a-z0-9])deliver(?:y|ies)(?![a-z0-9])")
# A delivery to come in one word: "lo entregará", "la consegnerà", "vous le
# livrera".
_FUTURE_DELIVERY_RE = re.compile(
    r"(?<![a-z0-9])(?:entregar(?:a|ao|an|ei|emos)|consegner(?:a|anno|emo|o)"
    r"|livrer(?:a|ont|ons|ai|ez))(?![a-z0-9])"
)
# What a partner did next, after the hand-over: "…, que te lo entregó hoy",
# "…, che te l'ha consegnata oggi", "… en vandaag om 14:32 aan je
# overhandigd", "…, who delivered it to you today".
_ONWARD_RE = re.compile(
    r"(?<![a-z0-9'])(?:that|which|who|and|then|que|e|y|qui|et|puis|che|ed|der"
    r"|die|das|und|dann|dat|en)(?![a-z0-9'])"
)
_ONWARD_REACH = 30
_PAST_DELIVERY_RE = re.compile(
    r"(?<![a-z0-9])(?:delivered|handed|entregou|entregue|entrego|entregaram"
    r"|entregado|entregada|consegnat[aoie]|consegno|recapitat[aoie]|bezorgd"
    r"|afgeleverd|overhandigd|geleverd|zugestellt|ubergeben|ausgeliefert"
    r"|livre|livree|livres|livrees|remis|remise)(?![a-z0-9])"
)


def _next_sentence(
    s: str, text: str, end: int, lang: str | None
) -> tuple[int, int] | None:
    """Return the bounds of the sentence after the one that ends at ``end``."""
    pos = end
    while pos < len(s) and (s[pos].isspace() or _BOUNDARY_RE.match(s, pos)):
        pos += 1
    if pos >= len(s) or pos - end > _WRAPPED_REACH:
        return None
    return _clause(s, text, pos, pos, lang)


def _will_deliver(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]`` tells a delivery still to come.

    "Our local delivery partner CTT will deliver it within 2 days", "O
    nosso parceiro vai entregá-la", "Nuestro socio lo entregará", "Unser
    Partner wird sie zustellen".
    """
    if _FUTURE_DELIVERY_RE.search(s, start, end):
        return True
    return _DELIVERY_VERB_RE.search(s, start, end) is not None and any(
        token in FUTURE_WORDS for token in _TOKEN_RE.findall(s, start, end)
    )


# How many sentences after a delivery to a country may tell it goes on, and
# how many words a heading between them may have ("What happens next?").
_FOLLOWING_SENTENCES = 2
_HEADING_WORDS = 6


def _heading(s: str, start: int, end: int) -> bool:
    """Return True for a short line that ends in "?" or ":": a heading."""
    line = s[start:end].rstrip()
    asked = end < len(s) and s[end] == "?"
    return (asked or line.endswith(":")) and len(line.split()) <= _HEADING_WORDS


def _tracked_elsewhere(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]`` sends the user to a carrier to follow it.

    "Track it on Correos' website with the same number".
    """
    return phrase_regex(TRACK_ELSEWHERE_PHRASES).search(s, start, end) is not None and (
        any(
            token.strip("'") in HANDOVER_CARRIER_WORDS
            for token in _TOKEN_RE.findall(s, start, end)
        )
        or phrase_regex(("local", "locale", "lokale", "post", "poste")).search(
            s, start, end
        )
        is not None
    )


_PART_RE = re.compile(r"[,;:]")
# "And" between two parts of a sentence, in the unfolded text, where "é" and
# "è" ("is") stay apart from "e" ("and"); Dutch "en" only in Dutch, as
# French "en" is "in".
_AND_RE = re.compile(r"(?<![^\W\d_])(?:and|und|sowie|e|ed|y|et)(?![^\W\d_])")
_AND_NL_RE = re.compile(r"(?<![^\W\d_])(?:and|en)(?![^\W\d_])")


def _goes_onward(
    s: str, start: int, end: int, text: str = "", lang: str | None = None
) -> bool:
    """Return True when ``s[start:end]`` tells the parcel goes on to the user.

    It's on its way ("It is now on its way to the local delivery depot"),
    or someone makes its last delivery ("A entrega final é feita pelos
    CTT"), unless that part of the sentence, up to a comma or an "and",
    tells it as done: "Our partner CTT handled the final delivery", "A
    entrega final foi feita pelos CTT", "La livraison finale a été assurée
    par CTT". ``text`` is the unfolded text, to find the "and"s.
    """
    if phrase_regex(ONWARD_PHRASES).search(s, start, end):
        return True
    cuts = [(part.start(), part.end()) for part in _PART_RE.finditer(s, start, end)]
    if text:
        ands = _AND_NL_RE if lang == "nl" else _AND_RE
        cuts += [(word.start(), word.end()) for word in ands.finditer(text, start, end)]
    done = phrase_regex(LAST_LEG_DONE_PHRASES)
    for found in phrase_regex(LAST_LEG_PHRASES).finditer(s, start, end):
        low = max(
            (cut_end for _, cut_end in cuts if cut_end <= found.start()), default=start
        )
        high = min((cut for cut, _ in cuts if cut >= found.end()), default=end)
        if done.search(s, low, high) is None:
            return True
    return False


def _following_sentences(
    s: str, text: str, end: int, lang: str | None
) -> Iterator[tuple[int, int]]:
    """Yield the next two sentences after the one that ends at ``end``, past headings.

    A sentence about another order or parcel, or news of something else
    (see ``_other_news``), is left out: "We will deliver your next order
    with the same care", "Your invoice will be delivered by e-mail".
    """
    position, read = end, 0
    for _ in range(2 * _FOLLOWING_SENTENCES + 2):
        if read >= _FOLLOWING_SENTENCES:
            return
        bounds = _next_sentence(s, text, position, lang)
        if bounds is None:
            return
        start, stop = bounds
        if stop <= position:
            return
        position = stop
        if _heading(s, start, stop):
            continue
        read += 1
        if (
            _names_parcel(s, start, stop) is False
            or phrase_regex(OTHER_ORDER_PHRASES).search(s, start, stop)
            or _other_news(s, start, stop)
        ):
            continue
        yield start, stop


def _foretold(
    s: str, start: int, stop: int, lang: str | None, today: date | None
) -> bool:
    """Return True when the sentence ``s[start:stop]`` foretells the delivery.

    It's expected, or a delivery window is given ("Expected delivery: 14
    December", "Delivery is expected on 14 December", "Entrega prevista:
    14/12", "Delivery window: 14-15 December"), or it tells of the delivery
    or an arrival on a day to come: tomorrow, a date after ``today``, the
    e-mail's day, or a weekday ahead in a sentence that isn't in the past
    ("Delivery on Monday", "Arriving Monday"; not "It left Germany on
    Monday"). Not in a question or a condition, and not a past or compared
    expectation ("was expected on Monday").
    """
    if (stop < len(s) and s[stop] == "?") or _conditional_regex().search(
        s, start, stop
    ):
        return False
    for found in phrase_regex(FORETOLD_PHRASES).finditer(s, start, stop):
        before = _tokens_before(s, start, found.start())
        after = _TOKEN_RE.findall(s, found.end(), stop)[:1]
        if not (
            _past_expectation(before)
            or _compared(before)
            or _negated(before)
            or (after and after[0] in SALUTATION_NOUNS)
        ):
            return True
    if today is None:
        return False
    tokens = _TOKEN_RE.findall(s, start, stop)
    if not (
        _DELIVERY_VERB_RE.search(s, start, stop)
        or any(
            token.startswith("deliver") or token in FORECAST_WORDS for token in tokens
        )
    ):
        return False
    past = any(token in _PAST_AUXILIARIES or token in ARRIVED_WORDS for token in tokens)
    return _day_named(s, start, stop, today, past=past) == _LATER


def _continues_after(
    s: str, text: str, end: int, lang: str | None, today: date | None = None
) -> bool:
    """Return True when the sentences after a delivery to a country tell it goes on.

    The next two, past a heading (see ``_following_sentences``): "Our local
    delivery partner CTT will deliver it within 2 days", "What happens
    next?\nOur partner CTT will deliver it…", "It is now on its way to the
    local delivery depot", "A entrega final é feita pelos CTT", "Track it on
    Correos' website", "Expected delivery: 14 December" (see
    ``_foretold``). A last delivery told as done says nothing ("Our partner
    CTT handled the final delivery").
    """
    return any(
        _will_deliver(s, start, stop)
        or _goes_onward(s, start, stop, text, lang)
        or _tracked_elsewhere(s, start, stop)
        or _foretold(s, start, stop, lang, today)
        for start, stop in _following_sentences(s, text, end, lang)
    )


def _has_clock(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]`` holds a clock: "14:32", "um 11.05 Uhr"."""
    if _CLOCK_RE.search(s, start, end):
        return True
    return any(
        _clock_number(s, found)
        for found in _NUMERIC_DAY_RE.finditer(s, start, end)
        if not (found.start() > 0 and s[found.start() - 1].isdigit())
    )


def _delivered_there(
    s: str,
    start: int,
    end: int,
    text: str = "",
    lang: str | None = None,
    today: date | None = None,
) -> bool:
    """Return True when ``s[start:end]``, after a delivery to a country, ends it.

    "Delivered to Spain today at 14:32", "delivered to Portugal and signed
    for by Alex": it reached the user there, whatever the next sentence
    says once someone signed for it or it was left somewhere. "… today at
    06:10 and will be handed over to CTT", "…, where our partner delivers
    it" and a next sentence that tells it goes on (see ``_continues_after``) don't.
    ``text`` is the unfolded text, to find the next sentences.
    """
    if any(token in FUTURE_WORDS for token in _TOKEN_RE.findall(s, start, end)):
        return False
    if phrase_regex(HANDOVER_PARTNER_WORDS).search(s, start, end):
        return False
    if phrase_regex(DELIVERED_THERE_PHRASES).search(s, start, end):
        return True
    if text and _continues_after(s, text, end, lang, today):
        return False
    return phrase_regex(TODAY).search(s, start, end) is not None and _has_clock(
        s, start, end
    )


# What says the user collects a parcel where it was left, or gives its
# code: "You can collect it until 12 December", "Pode levantá-la até
# 12/12", "Je kunt het tot 12-12 ophalen", "Your PIN is 4826". Not "sie
# liegt" or "es wartet", which may be idioms ("Es liegt an Ihnen").
_COLLECT_THERE = (
    *HANDOVER_COLLECT_PHRASES,
    *(phrase for phrase in COLLECT_IT if not phrase.endswith(("liegt", "wartet"))),
    *PICKUP_CODE_LABELS,
    "collect your",
    "pick up your",
    "can be collected",
    "can be picked up",
    "levantar",
    "recoger",
    "retirer",
    "ritirare",
    "ophalen",
    "afhalen",
)


def _left_to_collect(
    s: str,
    text: str,
    match: _KindMatch,
    clause_start: int,
    clause_end: int,
    lang: str | None,
) -> bool:
    """Return True for a delivery to a post office or a parcel station to collect it from.

    "Your parcel … was delivered to the post office. You can collect it
    until …", "… delivered to the parcel station … Your PIN is …", "foi
    entregue na estação de correios … Pode levantá-la até …": the same
    sentence or the next says the user collects it there, or gives a
    pickup code. "Delivered to the post office" alone, or to a post office
    box, stays a delivery.
    """
    low = max(clause_start, match.start - 40)
    high = min(clause_end, match.end + 60)
    if not any(
        (after := _TOKEN_RE.search(s, found.end())) is None
        or after.group(0) not in ("box", "boxes")
        for found in phrase_regex(COLLECT_FACILITY_WORDS).finditer(s, low, high)
    ):
        return False
    collect = phrase_regex(_COLLECT_THERE)
    if collect.search(s, clause_start, clause_end):
        return True
    following = _next_sentence(s, text, clause_end, lang)
    return following is not None and collect.search(s, *following) is not None


def _handed_to_point(
    s: str,
    text: str,
    match: _KindMatch,
    clause_start: int,
    clause_end: int,
    lang: str | None,
) -> bool:
    """Return True for a hand-over to a pickup point that the user collects it from.

    "Ihr Paket wurde an unseren Partner Paketshop Exemplo übergeben.
    Abholbar bis 24.12.", "Your parcel was handed over to the DPD Pickup
    parcelshop Papelaria Sol. Collect it by 24 December.": a pickup point
    next to the hand-over (see ``POINT_HANDOVER_PHRASES``), and the rest of
    its sentence or the next says the user collects it there, or until
    when. "Ihre Sendung wurde an DHL übergeben" and a hand-over to a point
    alone stay a dispatch.
    """
    if s[match.start : match.end] not in POINT_HANDOVER_PHRASES:
        return False
    low = max(clause_start, match.start - 40)
    high = min(clause_end, match.end + 60)
    if phrase_regex(PICKUP_HINTS).search(s, low, high) is None:
        return False
    collect = phrase_regex((*_COLLECT_THERE, *COLLECTABLE_WORDS))
    if collect.search(s, match.end, clause_end):
        return True
    following = _next_sentence(s, text, clause_end, lang)
    return following is not None and collect.search(s, *following) is not None


def collected_from_partner(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]``, after a hand-over, says the user collects it there.

    "…, donde puedes recogerlo hasta el 10/12", "…, waar je het tot 10-12
    kunt ophalen": the partner keeps it for the user.
    """
    return phrase_regex(HANDOVER_COLLECT_PHRASES).search(s, start, end) is not None


def _part(
    s: str,
    text: str,
    lang: str | None,
    start: int,
    end: int,
    clause_start: int,
    clause_end: int,
) -> tuple[int, int]:
    """Return the bounds of the part of a clause around ``s[start:end]``.

    The part runs between commas, semicolons, colons and "and"s: "Your
    parcel was delivered to the parcel locker | and collected at 08:40".
    """
    ands = _AND_NL_RE if lang == "nl" else _AND_RE
    cuts = [m.span() for m in _PART_RE.finditer(s, clause_start, clause_end)]
    cuts += [m.span() for m in ands.finditer(text, clause_start, clause_end)]
    low = max(
        (cut_end for _, cut_end in cuts if cut_end <= start), default=clause_start
    )
    high = min((cut for cut, _ in cuts if cut >= end), default=clause_end)
    return low, high


# Words that bring who did something, before a carrier's name: "picked up by
# UPS", "recolhida pelos CTT", "abgeholt von DHL".
_AGENT_BY_WORDS = frozenset(
    {"by", "pelo", "pela", "pelos", "por", "par", "da", "dal", "door", "von", "vom"}
)
# How many words before a collection's participle may name who collected it.
_COLLECTOR_REACH = 4


def _carrier_collected(s: str, start: int, end: int, part: tuple[int, int]) -> bool:
    """Return True when the part of a collection at ``s[start:end]`` makes it the carrier's.

    The sender, the courier, the carrier or the journey's start names who
    collected it, or what it went back to: "collected from the sender",
    "recolhida pelo nosso estafeta", "recogido en origen", "UPS picked up
    your package", "beim Absender abgeholt", "picked up by DPD", "picked it
    up for return".
    """
    before = [t.split("'")[0] for t in _TOKEN_RE.findall(s, part[0], start)][
        -_COLLECTOR_REACH:
    ]
    after = [t.split("'")[0] for t in _TOKEN_RE.findall(s, end, part[1])]
    sides = (*SENDER_SIDE_WORDS, *CARRIER_SIDE_WORDS)
    if any(token in sides for token in (*before, *after)):
        return True
    if any(token in HANDOVER_CARRIER_WORDS for token in before):
        return True
    for index, token in enumerate(after):
        if token.startswith(RETURN_STEMS):
            return True
        if token in HANDOVER_CARRIER_WORDS and _AGENT_BY_WORDS.intersection(
            after[max(0, index - 2) : index]
        ):
            return True
    return False


# A noun's words before "recogida" or "retirada": "punto de recogida", "para
# su recogida", "fecha de retirada".
_COLLECTION_NOUN_LEADS = frozenset(
    {
        "une",
        "votre",
        "cette",
        "sa",
        "ta",
        "de",
        "del",
        "la",
        "su",
        "tu",
        "una",
        "para",
        "en",
        "a",
        "por",
        "sin",
        "con",
        "da",
        "do",
        "na",
        "no",
        "pela",
        "pelo",
        "uma",
        "sua",
        "tua",
    }
)
_COLLECTION_NOUNS = frozenset(
    {"recogida", "recogidas", "retirada", "retiradas", "collecte", "collectee"}
)
# Auxiliaries before a French participle: "Vous avez retiré votre colis" is
# a collection told, not an imperative.
_FRENCH_AUXILIARIES = frozenset(
    {"avez", "avons", "ont", "a", "as", "ai", "ete", "est", "sont", "etes"}
)
# French participles that are also a verb's present or imperative ("Retire
# ton colis", "Récupère-le"), told apart by the object that follows.
_FRENCH_COLLECTED = frozenset(
    {
        "retire",
        "retiree",
        "retires",
        "retirees",
        "recupere",
        "recuperee",
        "recuperes",
        "recuperees",
    }
)
_FRENCH_OBJECTS = frozenset(
    {"ton", "ta", "tes", "votre", "vos", "son", "sa", "ses", "ce", "cet", "cette"}
)
_FRENCH_PRONOUNS = frozenset({"le", "la", "les", "l"})
_COLLECTED_ADJECTIVE_NOUNS = frozenset(
    {"parcels", "packages", "items", "orders", "shipments", "goods"}
)
# What makes a German or Dutch participle one still to come, right after it:
# "abgeholt werden", "abgeholt wird", "opgehaald worden", "opgehaald kan
# worden". German "abgeholt worden" is done: "ist abgeholt worden".
_COLLECTED_LATER = (
    ("abgeholt", frozenset({"werden", "wird", "zu"})),
    (
        "opgehaald",
        frozenset({"worden", "wordt", "te", "kan", "moet", "zal", "kunnen", "moeten"}),
    ),
    (
        "afgehaald",
        frozenset({"worden", "wordt", "te", "kan", "moet", "zal", "kunnen", "moeten"}),
    ),
)


def _collected_later(s: str, start: int, end: int, clause_end: int) -> bool:
    """Return True when a collection's participle is one still to come.

    "Sie kann bis 24.12. abgeholt werden", "Sie muss bis 24.12. abgeholt
    werden", "Je pakket kan tot 24-12 opgehaald worden".
    """
    word = s[start:end].rsplit(" ", 1)[-1]
    following = _TOKEN_RE.search(s, end, clause_end)
    return following is not None and any(
        word == participle and following.group(0) in later
        for participle, later in _COLLECTED_LATER
    )


def _collection_as_told(s: str, start: int, end: int, clause_end: int) -> bool:
    """Return False when a collection's word is no participle of a collection.

    A noun ("punto de recogida", "para su recogida"), a French verb with
    its object ("Retire ton colis", "Récupère-le", but "Retiré le 17/12"),
    an adjective ("Collected parcels are kept…"), or a negation in an
    English contraction ("It hasn't been collected yet").
    """
    word_start = start + s[start:end].rfind(" ") + 1
    word = s[word_start:end]
    before = _TOKEN_RE.findall(s, max(0, word_start - 40), word_start)[-3:]
    if any(token.endswith("n't") or token == "cannot" for token in before):
        return False
    after = _TOKEN_RE.findall(s, end, clause_end)[:2]
    if word in _COLLECTION_NOUNS and before and before[-1] in _COLLECTION_NOUN_LEADS:
        return False
    if (
        word in _FRENCH_COLLECTED
        and after
        and not (before and before[-1] in _FRENCH_AUXILIARIES)
    ):
        if after[0] in _FRENCH_OBJECTS:
            return False
        if after[0] in _FRENCH_PRONOUNS and not (
            len(after) > 1 and (after[1][:1].isdigit() or after[1] in WEEKDAYS)
        ):
            return False
    return not (
        word == "collected" and after and after[0] in _COLLECTED_ADJECTIVE_NOUNS
    )


# How many kinds a line's matches name to make it a list of steps (see
# ``_progress_lines``), and how many words make a line a sentence (see
# ``_sentence_line``).
_LIST_KINDS = 3
_SENTENCE_WORDS = 4


def _statement_line(s: str, start: int, lists: dict[int, set[MailKind]]) -> bool:
    """Return True when the line at ``start`` tells something as a sentence.

    Not a status label's value ("Status: Collected", "Estado: Levantada"),
    a step of a progress bar or of a list ("Abgeholt", "Sendungsverlauf:
    Abgeholt > Unterwegs > In Zustellung"), nor a line of a dated history
    ("17.12. 08:40 Abgeholt"). ``lists`` gives the kinds of each line's
    matches, by the position of the line break before it.
    """
    before = s.rfind("\n", 0, start)
    if len(lists.get(before, ())) >= _LIST_KINDS:
        return False
    line_start = before + 1
    line_end = s.find("\n", start)
    line = s[line_start : len(s) if line_end < 0 else line_end]
    if _STAMP_RE.match(s, line_start, start):
        return False
    label = _line_label_regex(STATUS_LABELS).match(s, line_start, start)
    if label is not None and label.end() == start:
        return False
    words = len(_WORDS_RE.findall(line))
    if _BAR_STEP_RE.fullmatch(line.strip()) and words <= _BAR_STEP_WORDS:
        return False
    return words >= _SENTENCE_WORDS


def _collections(
    s: str,
    text: str,
    spec: CarrierSpec,
    lang: str | None,
    lists: dict[int, set[MailKind]],
    exclusions: list[tuple[int, int]],
    *,
    subject: bool,
    today: date | None,
    lead_ins: bool,
    now: datetime | None,
    told: bool,
) -> list[tuple[int, int]]:
    """Return the spans of the text's statements that a parcel was collected.

    In a sentence ("… and collected at 08:40", "Collected today at 08:40.",
    "… e levantada hoje às 08:40", "… und heute um 08:40 Uhr abgeholt", "…
    et retiré aujourd'hui"), not a status label's value ("Status:
    Collected", which never confirms a delivery's subject), a step of a bar
    or a list, and not asked, negated, possible or
    still to come ("can be collected until…", "Sie muss bis 24.12. abgeholt
    werden", "It hasn't been collected yet"). The sender, a courier or a
    carrier collecting it doesn't count (see ``_carrier_collected``).
    ``lists`` gives the kinds of each line's matches (see
    ``_statement_line``); the rest goes to ``_match_ok``.
    """
    found = []
    words = phrase_regex((*COLLECTED_PHRASES, *spec.collected, *POINT_COLLECTED_WORDS))
    for hit in words.finditer(s):
        start, end = hit.span()
        if not _statement_line(s, start, lists):
            continue
        clause_start, clause_end = _clause(s, text, start, end, lang)
        if not _collection_as_told(s, start, end, clause_end) or _collection_ruled_out(
            s, clause_start, clause_end
        ):
            continue
        match = _KindMatch(MailKind.DELIVERED, start, end, collected=True)
        if not _match_ok(
            s,
            text,
            match,
            exclusions,
            lang,
            subject=subject,
            today=today,
            lead_ins=lead_ins,
            now=now,
            told=told,
        ):
            continue
        part = _part(s, text, lang, start, end, clause_start, clause_end)
        if _carrier_collected(s, start, end, part) or (
            _portuguese_carrier_word(s, lang, start, end)
            and not _portuguese_users(s, start, end, part)
        ):
            continue
        found.append((start, end))
    return found


def _clause_numbers(s: str, start: int, end: int) -> set[str]:
    """Return the numbers of six digits or more in ``s[start:end]``, compacted."""
    return {
        run.group(0).replace(" ", "")
        for run in _NUMBER_RUN_RE.finditer(s, start, end)
        if sum(c.isdigit() for c in run.group(0)) >= 6
    }


def _collected_there(
    s: str,
    text: str,
    lang: str | None,
    match: _KindMatch,
    collections: list[tuple[int, int]],
) -> tuple[int, int] | None:
    """Return the span of a collection that tells the parcel was collected after ``match``.

    ``match`` tells the parcel was left at a pickup point, and one of
    ``collections`` after it, about the same parcel, that the user then
    collected it there: "… delivered to the parcel locker and collected at
    08:40", "… delivered to the parcel locker. Collected today at 08:40.",
    "… delivered to the pickup point. / Status: Collected". A collection
    in a sentence about another parcel, or that gives another number,
    doesn't count. None when no collection tells it.
    """
    own = _clause_numbers(s, *_clause(s, text, match.start, match.end, lang))
    for start, end in collections:
        if start < match.end:
            continue
        bounds = _clause(s, text, start, end, lang)
        if _names_parcel(s, *bounds) is False:
            continue
        numbers = _clause_numbers(s, *bounds)
        if own and numbers and own.isdisjoint(numbers):
            continue
        return start, end
    return None


# Cues that the user collected a parcel, in its sentence: who did it ("Sie
# haben", "por si", "vous avez"), or a word only the user's collection has,
# but not a French passive (see ``FRENCH_PASSIVE_COLLECTED``).
_USER_CUES = (
    *USER_COLLECTOR_PHRASES,
    *(p for p in USER_COLLECTED_PHRASES if p not in FRENCH_PASSIVE_COLLECTED),
)
_POINT_WORDS = (
    *PICKUP_HINTS,
    *PICKUP_PLACES,
    *COLLECT_FACILITY_WORDS,
    *COLLECTION_PLACE_WORDS,
    "servicepoint*",
)
# How many words may stand between "du", "aus der"... and the point's word.
_WITHDRAWN_REACH = 3


def _withdrawn(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]`` tells a parcel was taken out of a pickup point.

    "retiré du point relais", "retirada do cacifo", "ritirata dal punto di
    ritiro", "aus der Packstation", "uit het pakketpunt".
    """
    points = phrase_regex(_POINT_WORDS)
    for found in phrase_regex(WITHDRAWN_FROM_WORDS).finditer(s, start, end):
        for token in list(_TOKEN_RE.finditer(s, found.end(), end))[:_WITHDRAWN_REACH]:
            if points.match(s, token.start(), end):
                return True
    return False


def _collection_ruled_out(s: str, clause_start: int, clause_end: int) -> bool:
    """Return True when a collection's sentence rules it out as the user's (#36).

    It names a return, an expiry or a holding period, the way back to the
    sender, a parcel the user sent or the parcel going on (see
    ``COLLECTION_RULED_OUT_PHRASES``), or a withdrawal from a pickup point
    without a cue that the user took it ("Votre colis a été retiré du point
    relais", but "Vous avez retiré votre colis du casier").
    """
    if phrase_regex(COLLECTION_RULED_OUT_PHRASES).search(s, clause_start, clause_end):
        return True
    return (
        _withdrawn(s, clause_start, clause_end)
        and phrase_regex(_USER_CUES).search(s, clause_start, clause_end) is None
    )


def _portuguese_carrier_word(s: str, lang: str | None, start: int, end: int) -> bool:
    """Return True for "recolhida", "retirada"…: the carrier's words in Portuguese."""
    return (
        lang != "es"
        and phrase_regex(PORTUGUESE_CARRIER_COLLECTED).fullmatch(s, start, end)
        is not None
    )


def _portuguese_users(s: str, start: int, end: int, part: tuple[int, int]) -> bool:
    """Return True when a Portuguese carrier's word of a collection is the user's.

    With a cue of who did it in its part ("… foi recolhida por si",
    "… pelo destinatário"), or the active "recolheu" or "retirou" with the
    user as its subject: nothing before it but words such as "já" or "você"
    ("Recolheu a sua encomenda …"), not "O estafeta recolheu …" (#36).
    """
    if phrase_regex(USER_COLLECTOR_PHRASES).search(s, *part):
        return True
    if not phrase_regex(PORTUGUESE_ACTIVE_COLLECTED).fullmatch(s, start, end):
        return False
    lead = _lead_end(s, part[0], start)
    return all(
        token in PORTUGUESE_USER_LEADS for token in _TOKEN_RE.findall(s, lead, start)
    )


def _user_collected(
    s: str,
    text: str,
    lang: str | None,
    start: int,
    end: int,
    lists: dict[int, set[MailKind]],
) -> bool:
    """Return True when the collection at ``s[start:end]`` is the user's (see
    ``_user_collection``), as a line of ``s`` whose matches' kinds per line
    are ``lists`` tells it."""
    if not _statement_line(s, start, lists):
        return False
    clause_start, clause_end = _clause(s, text, start, end, lang)
    if _collection_ruled_out(s, clause_start, clause_end):
        return False
    part = _part(s, text, lang, start, end, clause_start, clause_end)
    if _carrier_collected(s, start, end, part):
        return False
    if phrase_regex(USER_COLLECTED_PHRASES).fullmatch(s, start, end):
        return True
    if phrase_regex(USER_COLLECTOR_PHRASES).search(s, *part):
        return True
    if _portuguese_carrier_word(s, lang, start, end):
        return _portuguese_users(s, start, end, part)
    return _names_a_place(s, clause_start, clause_end)


def _names_a_place(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]`` names a place where a user collects parcels."""
    places = (
        *PICKUP_HINTS,
        *PICKUP_PLACES,
        *COLLECT_FACILITY_WORDS,
        *COLLECTION_PLACE_WORDS,
    )
    return phrase_regex(places).search(s, start, end) is not None


def _collection_step(
    s: str, match: _KindMatch, clause_start: int, clause_end: int
) -> bool:
    """Return True when a bare collection word tells this parcel's collection.

    Its clause names the parcel or its number ("A sua encomenda … foi
    recolhida no remetente"), or it's a status label's value, a bar's step
    or a history's ("Estado: Recolhida", "09/12 18:00 Recogido"), not a
    word of something else ("Personal data collected …").
    """
    if _names_parcel(s, clause_start, clause_end) or _has_number(
        s, clause_start, clause_end
    ):
        return True
    line_start = s.rfind("\n", 0, match.start) + 1
    line_end = s.find("\n", match.end)
    line = s[line_start : len(s) if line_end < 0 else line_end].strip()
    label = _line_label_regex(STATUS_LABELS).match(s, line_start, match.start)
    return (
        (label is not None and label.end() == match.start)
        or _STAMP_RE.match(s, line_start, match.start) is not None
        or (
            _BAR_STEP_RE.fullmatch(line) is not None
            and len(_WORDS_RE.findall(line)) <= _BAR_STEP_WORDS
        )
    )


def _user_collection(doc: _Doc, match: _KindMatch, progress: set[int]) -> bool:
    """Return True when a collection the body tells is the user's.

    In a sentence, the user collected the parcel ("Sie haben Ihre Sendung …
    in der Filiale abgeholt", "You collected your shipment …", "A sua
    encomenda … foi levantada …", "… recogido por ti"), or it was collected
    at a pickup point the sentence names ("… was collected from the parcel
    locker today"). A step of a bar or a list ("Abgeholt > Unterwegs > In
    Zustellung"), and a collection by the sender, a courier or a carrier
    ("wurde gestern beim Absender abgeholt", "recolhida pelo nosso
    estafeta"), or with no one and nowhere ("Ihre Sendung wurde abgeholt und
    ist unterwegs zu Ihnen"), aren't.
    """
    if doc.line_index(match.start) in progress:
        return False
    return _user_collected(
        doc.folded, doc.text, doc.language, match.start, match.end, {}
    )


def _collect_day(
    s: str,
    text: str,
    lang: str | None,
    start: int,
    end: int,
    today: date | None,
    now: datetime | None,
) -> bool:
    """Return True when ``s[start:end]`` gives a day to collect the parcel by.

    "Sie können sie dort bis zum 22.12. abholen", "Abholung bis 22.12.",
    "Bitte holen Sie sie bis 22.12. ab", "Sie kann dort bis 22.12. abgeholt
    werden", "Collect it by 22 December" (see ``find_collect_by``).
    """
    if start >= end or phrase_regex(COLLECT_WORDS).search(s, start, end) is None:
        return False
    if now is not None:
        reference, zone = now, now.tzinfo or UTC
    elif today is not None:
        reference, zone = datetime.combine(today, time(12), tzinfo=UTC), UTC
    else:
        return False
    # With the sentence's own stop: "Abholung bis 22.12." is a date.
    found = find_collect_by(text[start : end + 1], reference, zone, lang, pickup=True)
    return found is not None


def _collect_day_after(
    s: str,
    text: str,
    lang: str | None,
    end: int,
    clause_end: int,
    today: date | None,
    now: datetime | None,
) -> bool:
    """Return True when the rest of a sentence, or the next, gives a day to collect it by."""
    if _collect_day(s, text, lang, end, clause_end, today, now):
        return True
    following = _next_sentence(s, text, clause_end, lang)
    return following is not None and _collect_day(s, text, lang, *following, today, now)


_NAME_WORD = r"[A-Z0-9\u00c0-\u00de][\w'&\-]*"
# A partner's name right after its word, in the unfolded text: "Partner
# Kiosk Sonne", "partner Papelaria Sol", "Partner Tabakladen Mond".
_PARTNER_NAME_RE = re.compile(
    rf"[^\S\n]+({_NAME_WORD}(?:[^\S\n]+(?:(?:de|da|do|du|del|la|le|van|von|am|im)"
    rf"[^\S\n]+)?{_NAME_WORD}){{0,4}})"
)


def _partner_name(s: str, text: str, end: int) -> tuple[int, int] | None:
    """Return the span of the name after a partner's word that ends at ``end``.

    A carrier or a country isn't a partner the user collects from: "our
    partner CTT", "unseren Partner in Portugal".
    """
    found = _PARTNER_NAME_RE.match(text, end)
    if found is None:
        return None
    words = _TOKEN_RE.findall(s, *found.span(1))
    if all(
        word in HANDOVER_CARRIER_WORDS or word in HANDOVER_COUNTRY_WORDS
        for word in words
    ):
        return None
    return found.span(1)


# How many words may come between a delivery and a partner it names after
# it: "delivered to our partner Papelaria Sol".
_PARTNER_GAP_WORDS = 3


def _named_partner(
    s: str, text: str, match: _KindMatch, clause_start: int, clause_end: int
) -> tuple[int, int] | None:
    """Return the span of the partner's name a delivery or hand-over goes to.

    Before a German participle ("an unseren Partner Kiosk Sonne
    zugestellt"), or after the others' ("delivered to our partner Papelaria
    Sol", "handed over to our partner Papelaria Sol").
    """
    partners = phrase_regex(HANDOVER_PARTNER_WORDS)
    for found in partners.finditer(s, max(clause_start, match.start - 80), match.start):
        name = _partner_name(s, text, found.end())
        if name is not None and not s[name[1] : match.start].strip():
            return name
    found = partners.search(s, match.end, min(clause_end, match.end + 40))
    if found is None:
        return None
    gap = _TOKEN_RE.findall(s, match.end, found.start())
    if len(gap) > _PARTNER_GAP_WORDS or not all(
        word in HANDOVER_TO_WORDS or word in HANDOVER_FILLER_WORDS for word in gap
    ):
        return None
    return _partner_name(s, text, found.end())


def _waits_with_partner(
    s: str,
    text: str,
    match: _KindMatch,
    clause_start: int,
    clause_end: int,
    lang: str | None,
    today: date | None,
    now: datetime | None,
) -> bool:
    """Return True for a delivery or a hand-over to a partner who keeps it for the user.

    The partner is named ("an unseren Partner Kiosk Sonne zugestellt",
    "delivered to our partner Papelaria Sol", "an unseren Partner Kiosk
    Sonne übergeben"), and the rest of the sentence, or the next, gives a
    day to collect it by: "Sie können sie dort bis zum 22.12. abholen",
    "Abholung bis 22.12.", "Collect it by 22 December". A partner that
    goes on to deliver it ("our partner CTT") or no such day leaves a
    hand-over.
    """
    if match.kind is MailKind.SHIPPED and (
        s[match.start : match.end] not in POINT_HANDOVER_PHRASES
    ):
        return False
    name = _named_partner(s, text, match, clause_start, clause_end)
    if name is None:
        return False
    return _collect_day_after(
        s, text, lang, max(match.end, name[1]), clause_end, today, now
    )


def _handed_in_at_points(
    s: str, text: str, lang: str | None, today: date | None, now: datetime | None
) -> list[tuple[int, int]]:
    """Return the spans of hand-ins at a pickup point the user collects from.

    "Ihre Sendung wurde heute in die Packstation 123 eingeliefert. Bitte
    holen Sie sie bis 26.12.2026 ab.": the point comes before the
    participle, and the rest of the sentence, or the next, gives a day to
    collect it by. Without that day, the sender may have handed it in to
    send it: "Ihre Sendung wurde in der Filiale eingeliefert".
    """
    found = []
    points = phrase_regex((*PICKUP_HINTS, *PICKUP_PLACES))
    for match in phrase_regex(HANDED_IN_WORDS).finditer(s):
        clause_start, clause_end = _clause(s, text, match.start(), match.end(), lang)
        low = max(clause_start, match.start() - 60)
        if points.search(s, low, match.start()) is None:
            continue
        if _collect_day_after(s, text, lang, match.end(), clause_end, today, now):
            found.append(match.span())
    return found


def delivered_onward(s: str, start: int, end: int) -> bool:
    """Return True when a partner's delivery to the user follows a hand-over.

    ``s[start:end]`` follows the partner: "…, que te lo entregó hoy a las
    14:32", "…, che te l'ha consegnata oggi alle 14:32", "… en vandaag om
    14:32 aan je overhandigd". A delivery still to come ("…, que lo
    entregará", "… e arriverà in 2 giorni") or without a day isn't one.
    """
    onward = _ONWARD_RE.search(s, start, min(end, start + _ONWARD_REACH))
    if onward is None:
        return False
    rest = onward.end()
    if any(token in FUTURE_WORDS for token in _TOKEN_RE.findall(s, rest, end)):
        return False
    if _FUTURE_DELIVERY_RE.search(s, rest, end) or not _PAST_DELIVERY_RE.search(
        s, rest, end
    ):
        return False
    return bool(
        phrase_regex(TODAY).search(s, rest, end)
        or phrase_regex(_PAST_DAYS_NOT_FRENCH).search(s, rest, end)
    )


# How a hand-over's target leads: a partner or a facility (a delivery from it
# to the user ends it), a country the parcel went to, or one it was
# delivered in (a hand-over only when someone still brings it).
_PARTNER = "partner"
_TO_COUNTRY = "to"
_IN_COUNTRY = "in"
# Where a delivery in a country leads: "entregue em Portugal", "im Zielland
# Portugal zugestellt", "livré au Portugal".
_HANDOVER_IN_WORDS = HANDOVER_WHERE_WORDS | {"au", "aux"}


def _handed_on(
    s: str,
    start: int,
    end: int,
    text: str,
    lang: str | None,
    today: date | None = None,
) -> bool:
    """Return True when, after a delivery in a country, someone still brings it.

    The rest of the sentence, from ``start``, says so, or the next ones (see
    ``_continues_after``): "foi entregue em Portugal hoje às 14:32 e será
    entregue pelos CTT em 2 dias", "… im Zielland Portugal zugestellt. Sie
    wird in 2 Tagen bei Ihnen sein". "In Portugal zugestellt" alone, or
    signed for there, was delivered there.
    """
    if phrase_regex(DELIVERED_THERE_PHRASES).search(s, start, end):
        return False
    if _will_deliver(s, start, end) or _goes_onward(s, start, end, text, lang):
        return True
    return bool(text) and _continues_after(s, text, end, lang, today)


# Days and clocks that may come between a delivery's participle and whom it
# went to: "entregues hoje às 08:42 ao estafeta", "entregados a SEUR".
_HANDED_DAY_WORDS = frozenset(
    {
        "hoje",
        "hoy",
        "today",
        "aujourd'hui",
        "oggi",
        "heute",
        "vandaag",
        "ontem",
        "ayer",
        "yesterday",
        "hier",
        "ieri",
        "gestern",
        "gisteren",
        "uhr",
    }
)
_CLOCK_LEAD_WORDS = frozenset({"as", "a", "las", "la", "alle", "at", "um", "om", "ore"})
_CLOCK_TOKEN_RE = re.compile(r"[0-9]{1,2}(?:h[0-9]{0,2})?")
# How many words of a delivery's part may come before whom it went to.
_HANDED_REACH = 12


# A carrier's point, after the carrier's name: "DPD Pickup", "DHL
# ServicePoint", "UPS Access Point", "GLS ParcelShop", "CTT Cacifo".
_CARRIER_POINT_RE = phrase_regex(
    (
        *PICKUP_HINTS,
        *PICKUP_PLACES,
        *COLLECTION_PLACE_WORDS,
        *HANDOVER_PLACE_WORDS,
        "servicepoint*",
        "shop",
        "store",
    )
)


def _handed_to_carrier(s: str, start: int, end: int) -> bool:
    """Return True when a delivery's participle, ending at ``start``, went to the carrier's side.

    Past a day or a time, "to" and its fillers, the receiver is a carrier,
    a courier, an agency or a partner: "foram entregues hoje à
    transportadora", "… às 08:42 ao estafeta", "fueron entregados a SEUR a
    las 08:42", "ont été livrés aujourd'hui au transporteur", "sono stati
    consegnati oggi al corriere", "… ao nosso parceiro logístico". It was
    handed over, not delivered. A carrier's point is a place, not the
    carrier: "delivered to the DPD Pickup shop", "bezorgd bij het DHL
    ServicePoint", "à la tienda SEUR". A partner that then delivered it to
    the user ends the hand-over: "entregado a nuestro socio local, que te
    lo entregó hoy a las 14:32".
    """
    found = list(_TOKEN_RE.finditer(s, start, end))[:_HANDED_REACH]
    tokens = [token.group(0) for token in found]

    def clock_at(index: int) -> bool:
        # "às 08:42", "a las 08:42", "à 08h42", but not "a la agencia".
        while index < len(tokens) and tokens[index] in _CLOCK_LEAD_WORDS:
            index += 1
        return index < len(tokens) and tokens[index][:1].isdigit()

    index = 0
    while index < len(tokens):
        token = tokens[index]
        if (
            token in _HANDED_DAY_WORDS
            or _CLOCK_TOKEN_RE.fullmatch(token)
            or (token in _CLOCK_LEAD_WORDS and clock_at(index))
        ):
            index += 1
            continue
        break
    if index >= len(tokens) or tokens[index] not in HANDOVER_TO_WORDS:
        return False
    index += 1
    fillers = 0
    while (
        index < len(tokens)
        and tokens[index] in HANDOVER_FILLER_WORDS
        and fillers < _HANDOVER_WORDS
    ):
        index += 1
        fillers += 1
    if index >= len(tokens):
        return False
    receiver = tokens[index]
    after = tokens[index + 1] if index + 1 < len(tokens) else ""
    if (
        receiver in HANDOVER_CARRIER_WORDS
        and index + 1 < len(found)
        and _CARRIER_POINT_RE.match(s, found[index + 1].start())
    ):
        return False
    return (
        (
            receiver in CARRIER_RECIPIENT_WORDS
            or receiver in HANDOVER_PARTNER_WORDS
            or receiver in HANDOVER_CARRIER_WORDS
        )
        and after not in HANDOVER_PLACE_WORDS
        and not delivered_onward(s, found[index].end(), end)
    )


def _handed_over(
    s: str,
    match: _KindMatch,
    clause_start: int,
    clause_end: int,
    text: str = "",
    lang: str | None = None,
    today: date | None = None,
) -> bool:
    """Return True for a delivery to a partner, a facility or a country: a hand-over.

    "Delivered to our delivery partner in Portugal", "an unseren
    Zustellpartner in Portugal zugestellt", "dem Zustellpartner im Zielland
    zugestellt", "nach Portugal zugestellt", "delivered to the destination
    country", "delivered to the GLS depot in Lisbon", "an die Post in
    Portugal zugestellt" and "entregue ao operador postal de destino" tell
    the parcel went on to its last carrier, and so does a delivery in a
    country that someone still brings: "entregue em Portugal hoje às 14:32.
    A entrega final é feita pelos CTT". "Delivered by our partner", "von
    unserem Partner zugestellt", "in Portugal zugestellt", "delivered to our
    partner shop", "delivered to the post office", "delivered to Spain
    today at 14:32" and "entregado a nuestro socio local, que te lo entregó
    hoy" don't. A partner named before a German participle, where the user
    collects it, is one too, which ``collected_from_partner`` makes a wait
    there: "an unseren Partner Kiosk Sonne zugestellt, wo Sie sie bis 10.12.
    abholen können".
    """
    countries = phrase_regex(HANDOVER_COUNTRY_WORDS)
    partners = phrase_regex(HANDOVER_PARTNER_WORDS)
    targets = (
        (
            partners,
            HANDOVER_TO_WORDS,
            _PARTNER,
            HANDOVER_FILLER_WORDS,
            HANDOVER_PLACE_WORDS,
        ),
        (
            phrase_regex(HANDOVER_FACILITY_WORDS),
            HANDOVER_FACILITY_LEADS,
            _PARTNER,
            HANDOVER_FILLER_WORDS | HANDOVER_CARRIER_WORDS,
            HANDOVER_PLACE_WORDS | HANDOVER_FACILITY_PLACES,
        ),
        (
            countries,
            HANDOVER_COUNTRY_TO_WORDS,
            _TO_COUNTRY,
            HANDOVER_FILLER_WORDS,
            HANDOVER_PLACE_WORDS,
        ),
        (
            countries,
            _HANDOVER_IN_WORDS,
            _IN_COUNTRY,
            HANDOVER_FILLER_WORDS,
            HANDOVER_PLACE_WORDS,
        ),
    )

    def ended(how: str, found: str, rest: int, *, after: bool) -> bool:
        """Return True when what follows the target makes it no hand-over."""
        if how == _PARTNER:
            return after and delivered_onward(s, rest, clause_end)
        if how == _IN_COUNTRY:
            return not _handed_on(s, rest, clause_end, text, lang, today)
        return found in _NAMED_COUNTRIES and _delivered_there(
            s, rest, clause_end, text, lang, today
        )

    after = s[match.end : min(clause_end, match.end + _HANDOVER_REACH)]
    before = s[max(clause_start, match.start - _HANDOVER_REACH) : match.start]
    for regex, leads, how, fillers, places in targets:
        target = regex.search(after)
        if target is not None:
            gap = after[: target.start()]
            words = gap.split()
            place = _NEXT_WORD_RE.match(after, target.end())
            if (
                _GAP_RE.fullmatch(gap)
                and 0 < len(words) <= _HANDOVER_WORDS
                and words[0] in leads
                and all(word in fillers for word in words[1:])
                and (place is None or place.group(1) not in places)
                and not ended(
                    how, target.group(0), match.end + target.end(), after=True
                )
            ):
                return True
        # German puts the participle last: "an unseren Zustellpartner in
        # Portugal zugestellt", "nach Portugal zugestellt".
        for target in reversed(list(regex.finditer(before))):
            gap = countries.sub(" ", before[target.end() :])
            words = gap.split()
            # Or its town: "an die Zustellbasis in Lissabon zugestellt".
            town = (
                how == _PARTNER
                and len(words) == 2
                and words[0] in HANDOVER_WHERE_WORDS
                and words[1] not in HANDOVER_WHERE_WORDS
            )
            # Or the partner's name, when the user collects it there: "an
            # unseren Partner Kiosk Sonne zugestellt, wo Sie sie bis 10.12.
            # abholen können".
            named = (
                regex is partners
                and bool(words)
                and collected_from_partner(s, match.end, clause_end)
            )
            if not (
                _GAP_RE.fullmatch(gap)
                and len(words) <= _HANDOVER_WHERE
                and (
                    named
                    or (
                        (not words or words[0] in HANDOVER_WHERE_WORDS)
                        and (
                            town
                            or all(
                                word in HANDOVER_WHERE_WORDS
                                or word in HANDOVER_FILLER_WORDS
                                for word in words
                            )
                        )
                    )
                )
            ):
                continue
            head = _LAST_WORDS_RE.search(before, 0, target.start())
            lead = head.group(0).split() if head is not None else []
            if _handover_lead(
                lead, leads, dative=how == _PARTNER, fillers=fillers
            ) and not ended(how, target.group(0), match.end, after=False):
                return True
    return False


# A hold until the duties are paid, said outright: a customs phrase in its
# sentence stays a hold, whatever else the sentence says was paid ("Your
# prepaid shipment is held at customs", "…, enviada com portes pagos pelo
# vendedor, aguarda o pagamento de taxas aduaneiras"), folded.
_HOLD_RE = re.compile(
    r"(?<![a-z])(?:"
    r"(?:held|detained|retained|stopped) (?:at|by|in) customs|on hold (?:at|in) customs"
    r"|(?:awaiting|pending|requires?|needs?) (?:the |your )?payment of"
    r"|(?:duties|duty|taxes|tax|charges|fees|vat)(?: and (?:taxes|duties))?"
    r" (?:are|is) (?:now |still )?(?:due|outstanding|payable|unpaid|pending|owed)"
    r"|(?:not|never) (?:yet )?(?:been )?paid|unpaid"
    r"|retid[oa]s? (?:na|pela|em) alfandega"
    r"|(?:aguarda|aguardam|a aguardar|aguardando|pendentes? de) (?:o |a )?pagamento"
    r"|(?:taxas|direitos|impostos|encargos)(?: aduaneir[oa]s)? (?:por pagar|pendentes"
    r"|em divida)|nao (?:foram |foi |estao |esta )?pag[oa]s?"
    r"|retenid[oa]s? en (?:la )?aduanas?|pendientes? de pago"
    r"|(?:aranceles|impuestos|tasas|derechos) pendientes|en espera de(?:l)? pago"
    r"|no (?:han sido |ha sido |estan |esta )?pagad[oa]s?"
    r"|(?:vom|beim|im) zoll (?:zuruckgehalten|festgehalten|einbehalten|angehalten)"
    r"|(?:zuruckgehalten|festgehalten) (?:vom|beim) zoll"
    r"|wartet auf (?:die )?(?:zahlung|bezahlung)|zahlung (?:ist )?ausstehend"
    r"|noch nicht (?:bezahlt|beglichen|entrichtet)"
    r"|retenue?s? (?:en|a la|par la) douane|bloquee?s? (?:en|a la) douane"
    r"|en attente (?:du|de) (?:paiement|reglement)|non (?:encore )?(?:payee?s?"
    r"|reglee?s?)|impayee?s?"
    r"|trattenut[oaie] (?:in|alla|dalla) dogana|bloccat[oaie] (?:in|alla) dogana"
    r"|ferm[oaie] (?:in|alla) dogana|in attesa (?:del|di) pagamento"
    r"|non (?:ancora )?pagat[oaie]"
    r"|(?:door|bij) de douane (?:vastgehouden|tegengehouden)"
    r"|(?:vastgehouden|tegengehouden) (?:door|bij) de douane"
    r"|wacht op (?:de )?betaling|(?:nog )?niet (?:betaald|voldaan)"
    r")(?![a-z])"
)
# No duties at all ("There are no import charges for this package"), folded.
_NO_DUTIES_RE = re.compile(
    r"(?<![a-z])no (?:import )?(?:charges|duties|taxes|fees)(?![a-z])"
)
# Duties included, in a sentence without an amount ("Duties and taxes are
# included", "Aranceles incluidos"): a line of what's due names its amount
# ("Direitos e IVA incluídos: 6,75 €"), folded.
_DUTIES_INCLUDED_RE = re.compile(
    r"(?<![a-z])(?:(?:are|is) included|included in|: included|incluid[oa]s?"
    r"|inklusive|inbegriffen|enthalten|inclus|compris|inclus[oaie]|inbegrepen"
    r"|inclusief)(?![a-z])"
)
# Still to be paid, as a hold says: "released once the duties have been
# paid", folded.
_DUTIES_PENDING_RE = re.compile(
    r"(?<![a-z])(?:once|until|as soon as|when|sobald|bis|wenn|assim que|ate que"
    r"|quando|logo que|una vez|hasta que|cuando|une fois|jusqu'a ce que|des que"
    r"|quand|finche|appena|zodra|totdat|wanneer)(?![a-z])"
)
# Paying them first, then other news: "Após o pagamento das taxas
# aduaneiras, a sua encomenda está disponível para levantamento", folded.
_AFTER_PAYING_DUTIES_RE = re.compile(
    r"(?<![a-z])(?:(?:after|following|upon) (?:the )?payment of|apos o pagamento d"
    r"|depois do pagamento d|tras el pago d|despues del pago d"
    r"|nach (?:der )?(?:zahlung|bezahlung) d|apres (?:le )?(?:paiement|reglement) d"
    r"|dopo il pagamento d|na (?:de )?betaling van)"
)
_SENTENCE_END_RE = re.compile(r"[.!?;](?=\s|\Z)|\n")


# A delivery within a time, which is to come ("é entregue no prazo de 2
# dias úteis"), folded.
_WITHIN_RE = re.compile(
    r"(?<![a-z])(?:within|no prazo de|em ate|en un plazo de|en el plazo de"
    r"|innerhalb|dans un delai de|sous|entro|binnen)(?![a-z])"
)


def _duties_settled(s: str, start: int, end: int, lang: str | None) -> bool:
    """Return True when a customs phrase's sentence says its duties are settled.

    See _sentence_settled; worked out once per sentence and language.
    """
    begin = max((m.end() for m in _SENTENCE_END_RE.finditer(s, 0, start)), default=0)
    stop = _SENTENCE_END_RE.search(s, end)
    return _sentence_settled(s[begin : stop.start() if stop else len(s)], lang)


@lru_cache(maxsize=256)
def _sentence_settled(sentence: str, lang: str | None) -> bool:
    """Return True when a folded sentence says its customs duties are settled.

    The duties themselves were paid, prepaid or included, or there are
    none, unless still to be paid ("once the duties have been paid"); or
    they were paid before news of the parcel told as it is now ("Após o
    pagamento das taxas, a sua encomenda está disponível"), not as it will
    be ("After payment of the duties, your shipment will be delivered
    within 2 days"). A hold said outright stays one, and so does a request
    to pay: paying for the shipping, the order or the parcel settles
    nothing.
    """
    if _HOLD_RE.search(sentence):
        return False
    paying = _AFTER_PAYING_DUTIES_RE.search(sentence)
    rest = (
        f"{sentence[: paying.start()]} {sentence[paying.end() :]}"
        if paying is not None
        else sentence
    )
    if asks_to_pay(rest, lang):
        return False
    news = phrase_regex(
        (
            *KIND_PHRASES[MailKind.READY_FOR_PICKUP],
            *KIND_PHRASES[MailKind.DELIVERED],
            *KIND_PHRASES[MailKind.OUT_FOR_DELIVERY],
        )
    )
    if paying is not None and (told := news.search(sentence, paying.end())):
        return not (
            _future(_TOKEN_RE.findall(sentence, paying.end(), told.start()))
            or _WITHIN_RE.search(sentence, told.end())
        )
    included = any(
        paid_for(sentence, match.start(), match.end()) == "duties"
        for match in _DUTIES_INCLUDED_RE.finditer(sentence)
    ) and not re.search(r"[0-9]", sentence)
    settled = (
        duties_paid(sentence, lang) or bool(_NO_DUTIES_RE.search(sentence)) or included
    )
    return settled and not _DUTIES_PENDING_RE.search(sentence)


# "Delivered" said of parcels in general, folded: an adjective on a plural
# noun, maybe with another noun, then a modal or a general verb, or a colon
# and words ("Delivered parcels can be rated in the app", "As encomendas
# entregues podem ser avaliadas", "Zugestellte Pakete können …", "Les colis
# livrés peuvent …", "Delivered goods can be returned within 30 days",
# "Delivered parcels and returns can be tracked in the app", "Delivered
# parcels: rate them in the app"). No parcel's delivery.
_GENERAL_NOUNS_EN_DE_NL = (
    r"parcels|packages|orders|shipments|items|deliveries|goods|products"
    r"|articles|purchases|pakete|packchen|sendungen|bestellungen|lieferungen|waren"
    r"|artikel|produkte|pakketten|pakjes|zendingen|bestellingen|artikelen"
    r"|producten|goederen"
)
_GENERAL_NOUNS_ROMANCE = (
    r"encomendas|envios|pedidos|paquetes|objetos|artigos|produtos|articulos"
    r"|productos|colis|commandes|envois|articles|produits|marchandises|pacchi"
    r"|spedizioni|ordini|articoli|prodotti|merci"
)
_GENERAL_DELIVERED_RE = re.compile(
    r"(?<![a-z0-9])(?:(?:delivered|zugestellten?|gelieferten?|ausgelieferten?"
    rf"|bezorgde|afgeleverde|geleverde)\s+(?:{_GENERAL_NOUNS_EN_DE_NL})"
    rf"|(?:{_GENERAL_NOUNS_ROMANCE})\s+(?:entregues|entregad[oa]s|livree?s"
    r"|consegnat[ei]))(?:\s+(?:and|e|y|und|et|ed|en|or|ou|o|oder)\s+[a-z]+)?"
    r"(?:\s+(?:(?:se|si)\s+)?(?:can|cannot|could|may|might|must"
    r"|should|will|are|podem|poderao|devem|sao|ficam|pueden|podran|deben|son"
    r"|quedan|konnen|lassen|werden|sind|peuvent|pourront|doivent|sont|restent"
    r"|possono|potranno|devono|sono|restano|kunnen|kun|kan|worden|zijn|blijven"
    r"|mogen)(?![a-z0-9])|[^\S\n]*:[^\S\n]*[a-z]+(?![a-z0-9]))"
)


# Idioms that open with a condition's word, folded: "Anders dan verwacht
# is je pakket vandaag al in bezorging", "En cuanto a tu pedido, …",
# "Once again, …", and lead-ins about what the reader knows, with or
# without a comma: "In case you missed it your parcel is out for delivery
# today", "When you read this…", "Caso ainda não saiba…", "Por si no lo
# sabías…", "Falls Sie es noch nicht wussten…".
_NOT_CONDITION_RE = re.compile(
    r"(?:anders dan|en cuanto al?|once (?:again|more)"
    r"|in case you (?:missed it|were wondering|did not know|didn't know)"
    r"|when you read (?:this|it)|if you were waiting for it"
    r"|caso (?:ainda )?nao (?:saiba|sabia|tenha visto)"
    r"|quando ler (?:esta|este)|si no lo (?:sabias|has visto)"
    r"|cuando leas (?:este|esta|esto)|falls sie es (?:noch )?nicht wussten"
    r"|wenn sie (?:dies|das|diese) lesen|au cas ou vous l'auriez manque"
    r"|si vous ne le saviez pas|quand vous lirez|nel caso te lo fossi perso"
    r"|se non lo sapevi|quando leggerai|mocht je het gemist hebben"
    r"|als je het nog niet wist|als je dit leest|wanneer je dit leest)(?![a-z0-9])"
)


def _condition_before(
    s: str, clause_start: int, clause_end: int, start: int, *, lead_ins: bool = False
) -> bool:
    """Return True when a condition before ``start`` in its clause holds it.

    A condition may share its last word with the match: "si vous" in "si
    vous avez retiré", "if you" in "if you picked up". With ``lead_ins``,
    only one in the match's own part counts: one before a comma, a colon, a
    bracket or a dash opens an earlier part ("In case you missed it: your
    parcel is out for delivery today", "Caso ainda não saiba, a sua
    encomenda saiu hoje para entrega"), and an idiom or a lead-in about what
    the reader knows is none ("Anders dan verwacht …", "In case you missed
    it your parcel…"), unlike one in its part ("We'll let you know when
    it's out for delivery").
    """
    regex = _conditional_regex()
    if not lead_ins:
        found = regex.search(s, clause_start, clause_end)
        return found is not None and found.start() < start
    part_start = clause_start
    for end in _PART_END_RE.finditer(s, clause_start, start):
        part_start = end.end()
    return any(
        found.start() < start and not _NOT_CONDITION_RE.match(s, found.start())
        for found in regex.finditer(s, part_start, clause_end)
    )


def _match_ok(
    s: str,
    text: str,
    match: _KindMatch,
    exclusions: list[tuple[int, int]],
    lang: str | None = None,
    *,
    subject: bool = False,
    today: date | None = None,
    lead_ins: bool = False,
    now: datetime | None = None,
    told: bool = False,
) -> bool:
    """Return True when ``match`` tells its status, as the e-mail's news.

    Not inside an exclusion, asked, under a condition before it in its
    clause (with ``lead_ins``, in its own part: see ``_condition_before``),
    about none of the parcels ("None of your parcels have been delivered
    yet", see ``_none_of_them``) or otherwise hypothetical. ``now`` is the
    e-mail's time, and ``told``
    says its subject tells the parcel is still to come (see
    ``_expected_delivery``).
    """
    if any(a <= match.start and match.end <= b for a, b in exclusions):
        return False
    if match.kind is MailKind.CUSTOMS and _duties_settled(
        s, match.start, match.end, lang
    ):
        return False
    clause_start, clause_end = _clause(s, text, match.start, match.end, lang)
    if clause_end < len(s) and s[clause_end] == "?":
        return False
    if _asked(
        s,
        text,
        clause_start,
        match.start,
        opener=subject and match.kind is MailKind.DELIVERED,
    ):
        return False
    if _condition_before(s, clause_start, clause_end, match.start, lead_ins=lead_ins):
        return False
    own = _statement_start(s, clause_start, match.start)
    if _none_of_them(
        _tokens_before(s, _after_and(s, text, lang, own, match.start), match.start)
    ):
        # "Nenhuma das suas encomendas foi entregue hoje": no status.
        return False
    tokens = _tokens_before(s, clause_start, match.start)
    if match.collected and _collected_later(s, match.start, match.end, clause_end):
        # "Sie muss bis 24.12. abgeholt werden": a collection still to come.
        return False
    if match.kind is MailKind.SHIPPED and phrase_regex(MESSAGE_WORDS).search(
        s, clause_start, match.start
    ):
        return False
    if match.decisive:
        # A headline states the status itself: only a negation undoes it.
        if _negated(tokens):
            return False
    elif (
        (match.kind in AUX_CHECKED_KINDS or match.collected)
        and (_negated(tokens) or _future(tokens))
    ) or (
        match.kind is MailKind.DELIVERED
        and not match.collected
        and _expected_delivery(
            s,
            text,
            match,
            clause_start,
            clause_end,
            lang,
            today,
            now=now,
            told=told,
        )
    ):
        return False
    return not (
        match.kind is MailKind.READY_FOR_PICKUP
        and not match.collected
        and any(token in OPTION_WORDS for token in tokens)
    )


def _kind_matches(
    s: str,
    text: str,
    spec: CarrierSpec,
    lang: str | None = None,
    *,
    subject: bool = False,
    aside: list[_KindMatch] | None = None,
    today: date | None = None,
    lead_ins: bool = False,
    now: datetime | None = None,
    told: bool = False,
    picked: bool = False,
) -> list[_KindMatch]:
    """Find the status phrases in folded text, minus hypothetical ones.

    ``text`` is the unfolded text ``s`` was folded from, and ``lang`` its
    language. ``subject`` tells an e-mail's subject from its body. A given
    ``aside`` list receives the guarded wordings left out because they name
    neither this parcel nor a point, or because they share a delivery's
    line, when they're statements. With ``lead_ins``, a condition that
    opens an earlier part of a phrase's sentence doesn't leave it out ("In
    case you missed it: your parcel is out for delivery today"). ``now`` and
    ``told`` go to ``_match_ok``. In a body, a collection counts as a
    delivery when it's the user's (see ``_user_collected``). With
    ``picked``, the subject tells or asks about the user's pickup ("You
    collected your parcel: rate us"), so the body's collections that
    earlier releases read are that pickup, read as they were; the others
    count only as the user's.
    """
    found: list[_KindMatch] = []
    strays: list[_KindMatch] = []
    for kind, regex, decisive, guarded in _kind_regexes(spec):
        for match in regex.finditer(s):
            if guarded and not _about_this_parcel(
                s, *_clause(s, text, match.start(), match.end(), lang), points=True
            ):
                if aside is not None:
                    strays.append(
                        _KindMatch(kind, match.start(), match.end(), guarded=True)
                    )
                continue
            found.append(
                _KindMatch(
                    kind, match.start(), match.end(), decisive=decisive, guarded=guarded
                )
            )
    if spec.pickup_phrases:
        found += [
            _KindMatch(MailKind.READY_FOR_PICKUP, match.start(), match.end())
            for match in phrase_regex(spec.pickup_phrases).finditer(s)
            if _pickup_named(
                s,
                text,
                match.start(),
                match.end(),
                lang,
                carrier=spec.carrier,
                now=now,
            )
        ]
    collected = phrase_regex(
        (*COLLECTED_PHRASES, *spec.collected)
        if subject
        else (
            *COLLECTED_PHRASES,
            *spec.collected,
            *POINT_COLLECTED_WORDS,
            *CARRIER_COLLECTED_WORDS,
        )
    )
    found += [
        _KindMatch(MailKind.DELIVERED, match.start(), match.end(), collected=True)
        for match in collected.finditer(s)
    ]
    found += [
        _KindMatch(MailKind.DELIVERED, start, end)
        for start, end in _plural_deliveries(s, text, lang)
    ]
    found += [
        _KindMatch(MailKind.READY_FOR_PICKUP, start, end, left=True)
        for start, end in _handed_in_at_points(s, text, lang, today, now)
    ]
    found.sort(key=lambda m: (m.start, m.start - m.end, not m.decisive))
    kept: list[_KindMatch] = []
    far_end, far_start = -1, -1
    for match in found[:500]:
        inside = far_end > match.end or (
            far_end == match.end and far_start < match.start
        )
        # A longer phrase hides the phrases inside it, but not a headline.
        if inside and not match.decisive:
            continue
        kept.append(match)
        if match.end > far_end:
            far_end, far_start = match.end, match.start
    exclusions = {
        kind: [m.span() for m in phrase_regex(phrases).finditer(s)]
        for kind, phrases in KIND_EXCLUSIONS.items()
    }
    exclusions[MailKind.DELIVERED] = [
        *exclusions.get(MailKind.DELIVERED, []),
        *(m.span() for m in _GENERAL_DELIVERED_RE.finditer(s)),
    ]
    if aside is not None:
        aside += [
            m
            for m in strays
            if not any(k.start < m.end and m.start < k.end for k in kept)
            and _match_ok(
                s,
                text,
                m,
                exclusions.get(m.kind, []),
                lang,
                subject=subject,
                today=today,
                lead_ins=lead_ins,
                now=now,
                told=told,
            )
        ]
    result: list[_KindMatch] = []
    # The text's collections, read once a match is left at a pickup point,
    # and those that tell the user collected a parcel left at one.
    collections: list[tuple[int, int]] | None = None
    picked_there: set[tuple[int, int]] = set()
    lists: dict[int, set[MailKind]] = {}
    for match in kept:
        lists.setdefault(s.rfind("\n", 0, match.start), set()).add(match.kind)
    for match in kept:
        if not _match_ok(
            s,
            text,
            match,
            exclusions.get(match.kind, []),
            lang,
            subject=subject,
            today=today,
            lead_ins=lead_ins,
            now=now,
            told=told,
        ):
            continue
        if match.decisive:
            result.append(match)
            continue
        clause_start, clause_end = _clause(s, text, match.start, match.end, lang)
        told_before = (
            match.collected
            and phrase_regex((*COLLECTED_PHRASES, *spec.collected)).fullmatch(
                s, match.start, match.end
            )
            is not None
        )
        if (
            match.collected
            and not subject
            and (match.start, match.end) not in picked_there
        ):
            if not _collection_as_told(s, match.start, match.end, clause_end):
                continue
            ruled_out = _collection_ruled_out(s, clause_start, clause_end)
            if picked and told_before and not ruled_out:
                # The user's pickup the subject tells, read as earlier
                # releases read it: "Picked up from the shipper" starts the
                # journey.
                if phrase_regex(SENDER_SIDE_WORDS).search(s, clause_start, clause_end):
                    match = _KindMatch(MailKind.SHIPPED, match.start, match.end)
            elif (
                not ruled_out
                and phrase_regex(USER_COLLECTED_PHRASES).fullmatch(
                    s, match.start, match.end
                )
                and (told_before or _statement_line(s, match.start, lists))
            ):
                # Only the user collects with these words, also as a step or
                # a label earlier releases read ("Estado: Levantada"), unless
                # the carrier's side does ("retiré chez l'expéditeur").
                part = _part(
                    s, text, lang, match.start, match.end, clause_start, clause_end
                )
                if _carrier_collected(s, match.start, match.end, part):
                    continue
            elif (
                ruled_out
                or phrase_regex(CARRIER_COLLECTED_WORDS).fullmatch(
                    s, match.start, match.end
                )
                or not _user_collected(s, text, lang, match.start, match.end, lists)
            ):
                if (picked and not ruled_out) or not (
                    told_before or _collection_step(s, match, clause_start, clause_end)
                ):
                    continue
                # Collected by the carrier, from the sender, at origin, or a
                # step of a bar, a status or a history; returned, withdrawn
                # or going on: the journey starts.
                doubtful = (
                    not ruled_out
                    and _portuguese_carrier_word(s, lang, match.start, match.end)
                    and _names_a_place(s, clause_start, clause_end)
                )
                match = _KindMatch(
                    MailKind.SHIPPED,
                    match.start,
                    match.end,
                    taken=True,
                    doubtful=doubtful,
                )
        elif match.collected and phrase_regex(SENDER_SIDE_WORDS).search(
            s, clause_start, clause_end
        ):
            # "Picked up from the shipper" starts the journey.
            match = _KindMatch(MailKind.SHIPPED, match.start, match.end)
        elif (
            match.kind is MailKind.DELIVERED
            and not match.collected
            and phrase_regex(PICKUP_HINTS).search(
                s, max(clause_start, match.start - 40), min(clause_end, match.end + 60)
            )
        ):
            # Delivered to a locker or a shop: it waits there for the user.
            match = _KindMatch(
                MailKind.READY_FOR_PICKUP, match.start, match.end, left=True
            )
            if not _match_ok(
                s,
                text,
                match,
                exclusions.get(match.kind, []),
                lang,
                subject=subject,
                lead_ins=lead_ins,
            ):
                continue
        elif (
            match.kind is MailKind.DELIVERED
            and not match.collected
            and _left_to_collect(s, text, match, clause_start, clause_end, lang)
        ):
            # Delivered to a post office the user collects it from: it waits there.
            match = _KindMatch(
                MailKind.READY_FOR_PICKUP, match.start, match.end, left=True
            )
            if not _match_ok(
                s,
                text,
                match,
                exclusions.get(match.kind, []),
                lang,
                subject=subject,
                today=today,
                lead_ins=lead_ins,
                now=now,
                told=told,
            ):
                continue
        elif match.kind is MailKind.SHIPPED and _handed_to_point(
            s, text, match, clause_start, clause_end, lang
        ):
            # Handed over to a pickup point the user collects it from: it waits there.
            match = _KindMatch(
                MailKind.READY_FOR_PICKUP, match.start, match.end, left=True
            )
            if not _match_ok(
                s,
                text,
                match,
                exclusions.get(match.kind, []),
                lang,
                subject=subject,
                today=today,
                lead_ins=lead_ins,
            ):
                continue
        elif (
            match.kind in (MailKind.DELIVERED, MailKind.SHIPPED)
            and not match.collected
            and _waits_with_partner(
                s, text, match, clause_start, clause_end, lang, today, now
            )
        ):
            # Left with a partner who keeps it for the user until a day: it waits there.
            match = _KindMatch(
                MailKind.READY_FOR_PICKUP, match.start, match.end, left=True
            )
            if not _match_ok(
                s,
                text,
                match,
                exclusions.get(match.kind, []),
                lang,
                subject=subject,
                today=today,
                lead_ins=lead_ins,
                now=now,
                told=told,
            ):
                continue
        elif (
            match.kind is MailKind.DELIVERED
            and not match.collected
            and _handed_over(s, match, clause_start, clause_end, text, lang, today)
        ):
            if collected_from_partner(s, match.end, clause_end):
                # Left with a partner the user collects it from: it waits there.
                match = _KindMatch(
                    MailKind.READY_FOR_PICKUP, match.start, match.end, left=True
                )
                if not _match_ok(
                    s,
                    text,
                    match,
                    exclusions.get(match.kind, []),
                    lang,
                    subject=subject,
                    today=today,
                    lead_ins=lead_ins,
                    now=now,
                    told=told,
                ):
                    continue
            else:
                # Delivered to a partner or a country: it goes on with them.
                match = _KindMatch(
                    MailKind.IN_TRANSIT, match.start, match.end, handover=True
                )
        elif (
            match.kind is MailKind.DELIVERED
            and not match.collected
            and _handed_to_carrier(s, match.end, clause_end)
        ):
            # Delivered to the carrier, a courier or an agency: handed over.
            match = _KindMatch(
                MailKind.IN_TRANSIT, match.start, match.end, handover=True
            )
        if match.left:
            if collections is None:
                collections = _collections(
                    s,
                    text,
                    spec,
                    lang,
                    lists,
                    exclusions.get(MailKind.DELIVERED, []),
                    subject=subject,
                    today=today,
                    lead_ins=lead_ins,
                    now=now,
                    told=told,
                )
            if (
                there := _collected_there(s, text, lang, match, collections)
            ) is not None:
                # Left at a pickup point and then collected there: delivered.
                picked_there.add(there)
                match = _KindMatch(MailKind.DELIVERED, match.start, match.end)
        result.append(match)
    # A guarded wording next to a delivery is another parcel's, or an offer:
    # "Your package was delivered. Another one is still waiting for you".
    delivered = {
        s.rfind("\n", 0, m.start) for m in result if m.kind is MailKind.DELIVERED
    }
    if aside is not None:
        aside += [
            m for m in result if m.guarded and s.rfind("\n", 0, m.start) in delivered
        ]
    return [
        m for m in result if not (m.guarded and s.rfind("\n", 0, m.start) in delivered)
    ]


# Several of the e-mail's parcels delivered, in Portuguese, Spanish, French
# and Italian, whose participles agree in number: an article or a
# possessive, maybe a count, the parcels, a past auxiliary and the
# participle ("As suas 2 encomendas foram entregues", "Tus envíos fueron
# entregados", "Vos 2 colis ont été livrés", "Le tue spedizioni sono state
# consegnate"), folded.
_PLURAL_DELIVERED_RE = re.compile(
    r"(?<![a-z0-9'])"
    r"(?:(?:as suas|os seus|as|os|tus|sus|los|las|vos|les|le tue|i tuoi|le|i)"
    r"[^\S\n]+)?"
    r"(?:(?:[0-9]{1,2}|dois|duas|tres|dos|deux|trois|due|tre)[^\S\n]+)?"
    r"(?:encomendas|envios|pedidos|paquetes|colis|spedizioni|pacchi|ordini|objetos)"
    r"[^\S\n]+(?:foram|han sido|fueron|ont ete|sono state|sono stati)"
    r"[^\S\n]+(?:entregues|entregados|entregadas|livres|livrees|consegnate"
    r"|consegnati)(?![a-z])"
)
# Or counted on a label line: "Encomendas entregues: 2", "Colis livrés : 2".
_PLURAL_DELIVERED_LABEL_RE = re.compile(
    r"^[^\S\n]*(?:encomendas|envios|pedidos|paquetes|colis|spedizioni|pacchi)"
    r"[^\S\n]+(?:entregues|entregados|entregadas|livres|livrees|consegnate"
    r"|consegnati)[^\S\n]*:[^\S\n]*[0-9]{1,3}[^\S\n]*$",
    re.MULTILINE,
)


def _plural_deliveries(s: str, text: str, lang: str | None) -> list[tuple[int, int]]:
    """Return the spans of statements that several of the e-mail's parcels came.

    The statement opens its sentence, past a lead-in, and gives a fact of
    the e-mail's own: today or a time ("As suas 2 encomendas foram
    entregues hoje às 14:32", "Tus envíos fueron entregados hoy a las
    14:32"), or it's a count on a label line ("Colis livrés : 2"). A
    relative clause, a statistic, a rule and a footer don't open with them,
    or give no such fact: "As encomendas que foram entregues podem ser
    devolvidas…", "Em 2025 foram entregues mais de 100 milhões…", "As
    encomendas entregues em Cacifo ficam disponíveis…", "As suas encomendas
    foram entregues à transportadora e chegam amanhã". Nor does a
    percentage ("… entregues hoje em 98% dos casos no prazo"), or a
    hand-over to the carrier's side (see ``_handed_to_carrier``): "As suas
    encomendas foram entregues hoje à transportadora", "Tus envíos fueron
    entregados a SEUR a las 08:42". Pickup points are then read as with one
    parcel (see ``_kind_matches``).
    """
    found = [match.span() for match in _PLURAL_DELIVERED_LABEL_RE.finditer(s)]
    for match in _PLURAL_DELIVERED_RE.finditer(s):
        clause_start, clause_end = _clause(s, text, match.start(), match.end(), lang)
        own = _statement_start(s, clause_start, match.start())
        if s[own : match.start()].strip():
            continue
        if "%" in s[match.end() : clause_end] or _handed_to_carrier(
            s, match.end(), clause_end
        ):
            continue
        if phrase_regex(TODAY).search(s, match.end(), clause_end) or _any_clock(
            s, match.end(), clause_end
        ):
            found.append(match.span())
    return found


# What follows a pickup network's name in an offer: "na tienda Pickup que
# elijas", "más cercana", "à sua escolha", "mais próximo", folded.
_PICKUP_OFFER_WORDS = frozenset(
    {
        *("que", "mas", "mais", "a", "de", "da", "do", "del", "cercana", "cercano"),
        *("proximo", "proxima", "perto", "escolha", "eleccion", "elegida"),
        *("preferida", "preferido", "favorita", "favorito", "your", "nearest"),
    }
)
_NEXT_WORD_RE = re.compile(r"[^\S\n]*([a-z]+)")
# A pickup network's name as a label, its point's name on the next line:
# "en la tienda Pickup:" then "Estanco Sol" (#53).
_NAME_ON_NEXT_LINE_RE = re.compile(r"[^\S\n]*:[^\S\n]*\n\s*([^\W_])")
_DEADLINE_DAY_RE = re.compile(
    rf"(?<![a-z0-9])(?:{_alternation(DEADLINE_WORDS)})(?![a-z0-9])[^\n]{{0,24}}?\d"
)
# How far after a pickup notice its last day may be: its sentence and the next.
PICKUP_DAY_CHARS = 200


def _pickup_named(
    s: str,
    text: str,
    start: int,
    end: int,
    lang: str | None,
    *,
    carrier: str | None = None,
    now: datetime | None = None,
) -> bool:
    """Return whether a pickup network's notice is about a parcel at a point.

    The point's name follows ("en la tienda Pickup Estanco Sol"), also on
    the next line after a colon when the notice gives a tracking number or
    a last day (#53), its clause gives a number, or a last day follows
    ("Tienes hasta el 17/12"); never when an offer's words follow ("en la
    tienda Pickup que elijas", #50). ``now`` is the e-mail's time.
    """
    if (word := _NEXT_WORD_RE.match(s, end)) and word.group(1) in _PICKUP_OFFER_WORDS:
        return False
    after = text[end : end + 3].lstrip(" ")
    if after[:1].isupper() or after[:1].isdigit():
        return True
    if (
        (line := _NAME_ON_NEXT_LINE_RE.match(text, end))
        and (line.group(1).isupper() or line.group(1).isdigit())
        and _gives_parcel(text, lang, carrier, now)
    ):
        return True
    if _has_number(s, *_clause(s, text, start, end, lang)):
        return True
    return bool(_DEADLINE_DAY_RE.search(s, end, end + PICKUP_DAY_CHARS))


def _gives_parcel(
    text: str, lang: str | None, carrier: str | None, now: datetime | None
) -> bool:
    """Return whether a pickup notice gives a tracking number, or a last day
    to collect when ``now``, the e-mail's time, is known: "Disponível no DPD
    Pickup:" over "Consulte os pontos no mapa" is an advert (#53)."""
    if find_tracking_numbers(text, carrier):
        return True
    return now is not None and (
        find_collect_by(text, now, now.tzinfo or UTC, lang, pickup=True) is not None
    )


def _about_this_parcel(s: str, start: int, end: int, *, points: bool) -> bool:
    """Return True when the clause ``s[start:end]`` is about the e-mail's parcel.

    It names one parcel ("o objeto", "your package", "Ihre Sendung") or a
    tracking number or, with ``points``, a pickup point. A clause about a
    discount, a voucher or another parcel ("Another package is still
    waiting for you", "Eine weitere Sendung wartet noch") never is.
    """
    named = _names_parcel(s, start, end)
    if named is not None:
        return named
    if _has_number(s, start, end):
        return True
    return points and bool(phrase_regex(PICKUP_HINTS).search(s, start, end))


def _has_number(s: str, start: int, end: int) -> bool:
    """Return True when the clause ``s[start:end]`` holds a tracking number."""
    numbers = _NUMBER_RUN_RE.finditer(s, start, end)
    return any(sum(c.isdigit() for c in run.group(0)) >= 6 for run in numbers)


def _names_parcel(s: str, start: int, end: int, *, places: bool = False) -> bool | None:
    """Return whether the clause ``s[start:end]`` names the e-mail's parcel.

    True when it names one parcel, False when it's about a discount, a
    voucher or another parcel, and None when it names neither. With
    ``places``, a point's name ("Relais Colis", "parcel locker") names no
    parcel either.
    """
    words = list(_TOKEN_RE.finditer(s, start, end))
    if any(word.group(0) in PROMO_WORDS for word in words):
        return False
    hints = [
        match.span()
        for phrases in ((PICKUP_HINTS, PICKUP_PLACES) if places else (PICKUP_HINTS,))
        for match in phrase_regex(phrases).finditer(s, start, end)
    ]
    named = False
    for index, word in enumerate(words):
        token = word.group(0)
        if token not in PARCEL_NOUNS or any(a <= word.start() < b for a, b in hints):
            continue
        before = tuple(
            "#" if w.group(0).isdigit() else w.group(0)
            for w in words[max(0, index - 2) : index]
        )
        if before in OTHER_PARCEL_PAIRS or any(t in OTHER_PARCEL_WORDS for t in before):
            return False
        after = words[index + 1].group(0) if index + 1 < len(words) else ""
        if after in OTHER_PARCEL_AFTER and before and before[-1] in PARCEL_COUNTS:
            return False
        if token == "colis" and before and before[-1] in PLURAL_DETERMINERS:
            continue
        named = True
    return True if named else None


def _best(matches: list[_KindMatch]) -> _KindMatch:
    return min(matches, key=lambda m: (_RANK[m.kind], m.start))


@dataclass(slots=True)
class _Decision:
    kind: MailKind | None = None
    source: str = ""
    line: int | None = None
    # The e-mail gainsays itself: the reading waits for the user.
    unclear: bool = False
    # The numbers that the sentences of a reading held so give: another
    # number the e-mail names is another parcel's, which the reading
    # leaves out. Empty: all of the e-mail's.
    numbers: frozenset[str] = frozenset()
    # The kind is a carrier's status label's ("Estado: Em trânsito"), not a
    # decisive headline's, as Paack's "Informação recebida" (see
    # ``_weak_label_holds``).
    labelled: bool = False


def _progress_lines(doc: _Doc, matches: list[_KindMatch]) -> set[int]:
    """Lines that list several statuses, such as a progress bar."""
    kinds: dict[int, set[MailKind]] = {}
    for match in matches:
        kinds.setdefault(doc.line_index(match.start), set()).add(match.kind)
    found = {line for line, named in kinds.items() if len(named) >= _LIST_KINDS}
    return found | _bar_lines(doc, kinds)


# A step of a progress bar laid out one per line: a label of a few words,
# maybe ticked ("In Transport ✓"), with no digit and no stop.
_BAR_STEP_RE = re.compile(r"[^0-9.,!?:;]+")
_BAR_STEP_WORDS = 4
_BAR_STEPS = 3


def _bar_step(doc: _Doc, start: int, end: int) -> bool:
    line = doc.folded[start:end].strip()
    return (
        _BAR_STEP_RE.fullmatch(line) is not None
        and 1 <= len(_WORDS_RE.findall(line)) <= _BAR_STEP_WORDS
    )


def _bar_lines(doc: _Doc, kinds: dict[int, set[MailKind]]) -> set[int]:
    """Return the lines of progress bars laid out one step per line.

    "Shipment information received / In transit / Out for delivery /
    Delivered": three labels or more in a row, with no blank line, that
    name two statuses or more and end with the delivery. A bar lists every
    step, done or still to come, so none of them is the parcel's status.
    """
    found: set[int] = set()
    run: list[int] = []
    for index, start, end in [*doc.lines(), (-1, 0, 0)]:
        if index >= 0 and _bar_step(doc, start, end):
            run.append(index)
            continue
        named = [kinds[line] for line in run if line in kinds]
        if (
            len(run) >= _BAR_STEPS
            and len(named) >= 2
            and len(set().union(*named)) >= 2
            and MailKind.DELIVERED in named[-1]
        ):
            found.update(run)
        run = []
    return found


def _sentence_line(doc: _Doc, index: int) -> bool:
    start, end = doc.line(index)
    return len(_WORDS_RE.findall(doc.folded, start, end)) >= _SENTENCE_WORDS


def _short_sentence(doc: _Doc, index: int | None) -> bool:
    """Return True for a line too short for a sentence that ends as one."""
    if index is None or _sentence_line(doc, index):
        return False
    start, end = doc.line(index)
    return doc.folded[start:end].rstrip().endswith(".")


def _short_waits(
    doc: _Doc, matches: list[_KindMatch], progress: set[int]
) -> list[_KindMatch]:
    """Return the waits on lines too short for a sentence that end as one.

    "Il vous attend.", "Ti aspetta.", "Sigue esperándote.": under a subject
    that says the parcel was collected, such a line gainsays it as a longer
    one does. So does a wait that a status label opens ("Estado: Aguarda
    levantamento", "Status: Abholbereit"), which gives the status now. A
    wait with no full stop and no label ("Ready for pickup") doesn't, nor
    does a step in a list of such lines ("Shipped. / Ready for pickup. /
    Collected."), which may tell what came after it in words the parsers
    don't read.
    """
    found: list[_KindMatch] = []
    for match in matches:
        index = doc.line_index(match.start)
        if (
            match.kind is not MailKind.READY_FOR_PICKUP
            or index in progress
            or not _lone_line(doc, match)
        ):
            continue
        found.append(match)
    return found


def _lone_line(doc: _Doc, match: _KindMatch) -> bool:
    """Return True for a match a status label opens, or alone on a short line.

    "Estado: Aguarda levantamento", or "Il vous attend." between lines that
    don't end as short sentences.
    """
    index = doc.line_index(match.start)
    return _labelled(doc, match) or (
        _short_sentence(doc, index)
        and not _short_sentence(doc, doc.previous_line(index))
        and not _short_sentence(doc, doc.next_line(index))
    )


def _labelled(doc: _Doc, match: _KindMatch) -> bool:
    """Return True when a status label opens the match's line, right before it.

    "Estado: Aguarda levantamento", "30/11/2026 Status: Ready for pickup".
    """
    s = doc.folded
    start, _end = doc.line(doc.line_index(match.start))
    stamp = _STAMP_RE.match(s, start, match.start)
    lead = stamp.end() if stamp else start
    label = _line_label_regex(STATUS_LABELS).match(s, lead, match.start)
    return label is not None and label.end() == match.start


def _lead_end(s: str, start: int, end: int) -> int:
    """Return where the words of ``s[start:end]`` begin, past what opens a line.

    A date or a clock, as in a parcel's history ("30/11/2026 10:00 Ready
    for pickup"), then a status label ("Estado: Aguarda levantamento"):
    neither is a subject of the line's status.
    """
    stamp = _STAMP_RE.match(s, start, end)
    lead = stamp.end() if stamp else start
    label = _line_label_regex(STATUS_LABELS).match(s, lead, end)
    return label.end() if label else lead


def _first_line_best(
    doc: _Doc, matches: list[_KindMatch], strong_only: bool
) -> _KindMatch | None:
    by_line: dict[int, list[_KindMatch]] = {}
    for match in matches:
        if strong_only and match.kind in WEAK_KINDS:
            continue
        by_line.setdefault(doc.line_index(match.start), []).append(match)
    if not by_line:
        return None
    return _best(by_line[min(by_line)])


def _status_match(doc: _Doc, matches: list[_KindMatch]) -> _KindMatch | None:
    """Return the status given after a label such as "Estado:" or "Status"."""
    regex = _line_label_regex(STATUS_LABELS)
    for index, start, end in doc.lines():
        label = regex.match(doc.folded, start, end)
        if not label:
            continue
        value_start, value_end = label.end(), end
        if not doc.folded[value_start:value_end].strip(" :-"):
            following = doc.next_line(index)
            if following is None:
                continue
            value_start, value_end = doc.line(following)
        found = [m for m in matches if value_start <= m.start and m.end <= value_end]
        if found:
            return _best(found)
    return None


def _still_waiting(
    doc: _Doc, body: list[_KindMatch], sentences: list[_KindMatch]
) -> _KindMatch | None:
    """Return the body's "still waits" sentence under a "collected" subject.

    "Vous avez retiré votre colis : donnez votre avis" over "Votre colis
    vous attend au Relais Colis …": the body says where the parcel waits,
    and nothing of a collection. A subject is often a survey's template, or
    a question that lost its mark ("Já levantou a sua encomenda"), so the
    body's own news wins, when it's a present statement about this parcel
    or gives its own last day to collect.
    """
    if any(m.kind is MailKind.DELIVERED for m in body):
        return None
    return next((m for m in sentences if _waits_now(doc, m)), None)


def _waits_now(doc: _Doc, match: _KindMatch) -> bool:
    """Return True when a pickup sentence says that this parcel waits now.

    A recap of the delivery to the point ("was delivered to the UPS Access
    Point"), a wait in the past ("was ready", "a été disponible en relais"),
    a rule for all parcels ("parcels are ready for pickup for 7 days") and
    an offer for next time ("Next time, choose an Access Point: your
    package waits for you there") leave the subject's pickup standing. So
    does a wait with no subject of its own or only a pronoun, whose parcel
    noun is a point's, though it gives a last day ("Continua à sua espera
    até 05/12 no Cacifo CTT …", "Il vous attend toujours jusqu'au 5
    décembre"): it may stand for another parcel, or a voucher, and
    ``_bare_wait`` holds the e-mail for the user.
    """
    if not _plain_wait(doc, match):
        return False
    s = doc.folded
    clause_start, clause_end = _clause(
        s, doc.text, match.start, match.end, doc.language
    )
    return not _bare_clause(doc, match, clause_start, clause_end) and (
        _about_this_parcel(s, clause_start, clause_end, points=False)
        or _waits_until(doc, clause_start, clause_end)
    )


def _plain_wait(doc: _Doc, match: _KindMatch) -> bool:
    """Return True for a pickup wording that says a parcel waits now.

    Not a recap of the delivery to the point, a wait in the past or an
    offer for next time.
    """
    if match.kind is not MailKind.READY_FOR_PICKUP or match.left or _waited(doc, match):
        return False
    s = doc.folded
    line_start = s.rfind("\n", 0, match.start) + 1
    return not phrase_regex(NEXT_TIME_PHRASES).search(s, line_start, match.start)


def _waits_until(doc: _Doc, start: int, end: int) -> bool:
    """Return True when a clause gives its own last day to collect.

    A clause about a discount, a voucher or another parcel never does, nor
    one that follows a sentence about a voucher, a gift or points ("Ganhou
    um brinde. Aguarda levantamento …").
    """
    return (
        _names_parcel(doc.folded, start, end) is not False
        and _deadline(doc, start, end) is not None
        and not _reward_before(doc, start)
    )


def _waited(doc: _Doc, match: _KindMatch) -> bool:
    """Return True when a past form of "to be" or "to wait" leads to the match."""
    clause_start, _end = _clause(
        doc.folded, doc.text, match.start, match.end, doc.language
    )
    tokens = _tokens_before(doc.folded, clause_start, match.start)[-8:]
    for index in range(len(tokens) - 1, -1, -1):
        token = tokens[index]
        if index and (tokens[index - 1], token) in BEEN_PAIRS:
            return True
        if token in WAITS_WORDS:
            return False
        if token in WAITED_WORDS:
            return True
    return False


def _subject_coming(doc: _Doc) -> bool:
    """Return True when the e-mail's subject tells its parcel is still to come.

    "Your order has been dispatched", "Ihr Paket ist unterwegs" (see
    ``_told_coming``).
    """
    return _told_coming(doc.fsubject, doc.subject, doc.language, expectations=False)


def _decide_kind(
    doc: _Doc, spec: CarrierSpec, carrier: str | None = None
) -> tuple[_Decision, list[_KindMatch]]:
    """Pick the e-mail's kind from the subject, a status label or the body.

    A reading the e-mail itself gainsays is held for the user, marked
    ``unclear``. Under a subject about a pickup, that's a body that
    confirms one parcel's pickup and names another, by its number, as
    still waiting (``_other_waits``), held as that parcel waiting at its
    point; a body whose only pickup sentence has no subject of its own or
    only a pronoun (``_bare_wait``), held the same way; and a body that
    gives another parcel, by its number, another status when only the
    subject tells the pickup, or, under a pickup subject that asks for
    feedback, one that confirms one parcel's pickup and names another by a
    number no sentence of its status gives (``_untold``), held as it reads.
    When none of these holds it, a body that says, without a number, that a
    parcel still waits while it or the subject tells a pickup is held as
    all the e-mail's parcels waiting, under a pickup subject that asks for
    feedback (``_waits_unnamed``). So is a body that tells of no pickup
    and gives this parcel, or a point, a last day to collect, under a
    subject that says the parcel was collected and asks for feedback
    (``_kept_until``). An e-mail with no kind of its own, under a subject
    that says the parcel was collected in words the parsers don't read, is
    held the same way by such a wait or last day (``_unread_pickup``); one
    whose wait was read, by such a wait (``_unread_wait``). A wait that is
    a step of a parcel's history that its pickup follows ("Shipped. Ready
    for pickup. Collected.") holds none of these (``_history_step``).
    The body's "still waits", read under a subject that opens with a
    pickup, is held too when the body tells another parcel's pickup by its
    number (``_waits_apart``). Under a subject that says the parcel was
    collected and asks for feedback, a body that tells of no delivery and
    gives this parcel another status, such as on its way, is held as that
    status (``_gainsaid``), unless that status is a step of a history that
    a wait and then the pickup end (``_settled_step``). Under any subject
    that says the parcel was delivered, a body that tells of no delivery
    and gives the parcel an earlier stage is held as that stage, but one
    that only tells it waits at a pickup point waits there
    (``_earlier_stages``). A held reading
    keeps the numbers its own sentences give. Accepted, it can't move a
    parcel that was already delivered back. A delivery keeps the numbers
    its own sentences give too when a sentence of another number gives it
    another status or a day (``_delivered_apart``). ``carrier`` is the
    e-mail's carrier, to read its numbers.
    """
    subject_matches = _kind_matches(
        doc.fsubject,
        doc.subject,
        spec,
        doc.language,
        subject=True,
        today=doc.sender_today,
        now=doc.sender_now,
    )
    aside: list[_KindMatch] = []
    matches = _kind_matches(
        doc.folded,
        doc.text,
        spec,
        doc.language,
        aside=aside,
        today=doc.sender_today,
        now=doc.sender_now,
        told=_subject_coming(doc),
        picked=_pickup_subject(doc, spec, subject_matches),
    )
    progress = _progress_lines(doc, matches)
    body = [m for m in matches if doc.line_index(m.start) not in progress]
    steps = [*matches, *aside]
    sentences = [m for m in body if _sentence_line(doc, doc.line_index(m.start))]
    decision = _choose_kind(doc, subject_matches, body, sentences)
    waiting: list[_KindMatch] = []
    for match in (*sentences, *aside):
        index = doc.line_index(match.start)
        if (
            match.kind is MailKind.READY_FOR_PICKUP
            and index not in progress
            and _sentence_line(doc, index)
        ):
            waiting.append(match)
    waiting.sort(key=lambda m: m.start)
    lone = sorted(
        [*waiting, *_short_waits(doc, [*body, *aside], progress)],
        key=lambda m: m.start,
    )
    if decision.kind is None:
        if unread := _unread_pickup(doc, lone, steps):
            return _held(doc, body, unread, frozenset())
        return decision, body
    carrier = carrier or spec.carrier
    if decision.kind is MailKind.READY_FOR_PICKUP and decision.source == "body":
        waits = _waits_apart(doc, spec, carrier, sentences, waiting)
        if waits is not None:
            decision.unclear = True
            decision.numbers = waits
            return decision, body
        if bare := _unread_wait(doc, subject_matches, body, sentences, lone, steps):
            return _held(doc, body, bare, frozenset())
    if decision.kind is MailKind.DELIVERED:
        found = _other_waits(doc, spec, carrier, sentences, waiting)
        if found is None and (
            bare := _bare_wait(doc, decision, subject_matches, body, lone, steps)
        ):
            found = (bare, frozenset())
        if found is not None:
            return _held(doc, body, *found)
    own = _untold(doc, spec, carrier, sentences, decision.kind)
    if own is not None:
        decision.unclear = True
        decision.numbers = own
    elif decision.kind is MailKind.DELIVERED and (
        unnamed := _waits_unnamed(doc, spec, carrier, sentences, waiting)
        or _kept_until(doc, decision, subject_matches, body)
    ):
        return _held(doc, body, unnamed, frozenset())
    elif decision.kind is MailKind.DELIVERED and (
        status := _gainsaid(doc, decision, subject_matches, body, steps)
    ):
        line = doc.line_index(status.start)
        return _Decision(status.kind, "body", line, unclear=True), body
    elif decision.kind is MailKind.DELIVERED and (
        stages := _earlier_stages(doc, spec, decision, subject_matches, matches)
    ):
        stage = _best(stages)
        line = doc.line_index(stage.start)
        # A collection the text tells, that doesn't confirm the delivery, may
        # still be the user's: "Estado: Levantada" under "Encomenda
        # entregue", over "… foi entregue no Cacifo CTT …".
        held = any(m.kind is not MailKind.READY_FOR_PICKUP for m in stages) or any(
            m.kind is MailKind.DELIVERED and m.collected for m in matches
        )
        return _Decision(stage.kind, "body", line, unclear=held), body
    elif decision.kind is MailKind.DELIVERED and (
        apart := _delivered_apart(doc, spec, carrier, sentences)
    ):
        decision.numbers = apart
    return decision, body


# Stages before a delivery, which a body may give under a subject that says
# the parcel was delivered.
_EARLIER_KINDS = frozenset(
    {
        MailKind.SHIPPED,
        MailKind.IN_TRANSIT,
        MailKind.OUT_FOR_DELIVERY,
        MailKind.DELAYED,
        MailKind.ATTEMPTED,
        MailKind.READY_FOR_PICKUP,
    }
)


def _pickup_subject(
    doc: _Doc, spec: CarrierSpec, subject_matches: list[_KindMatch]
) -> bool:
    """Return True when the subject tells or asks about the user's pickup.

    "You collected your parcel: rate us", "¿Ya recogiste tu paquete?",
    "Parcel picked up! Tell us how we did": the body's collection is that
    pickup.
    """
    return any(m.collected for m in subject_matches) or bool(
        phrase_regex(
            (*COLLECTED_PHRASES, *spec.collected, *PICKUP_SUBJECT_WORDS)
        ).search(doc.fsubject)
    )


def _earlier_stages(
    doc: _Doc,
    spec: CarrierSpec,
    decision: _Decision,
    subject_matches: list[_KindMatch],
    matches: list[_KindMatch],
) -> list[_KindMatch]:
    """Return the body's earlier stages of a parcel whose subject says it was delivered.

    "Sendungsstatus: Zugestellt" over a tracking bar that stops at "In
    Zustellung", "Your parcel has been delivered" over "Your parcel … is out
    for delivery today", "Ihr Paket wurde zugestellt" over "… an unseren
    Partner Kiosk Sonne zugestellt, wo Sie sie bis 10.12. abholen können":
    the subject may be a template's, and the text tells no delivery to the
    user. In doubt, the reading waits for the user as the latest of those
    stages (see ``_best``), unless the text only tells the parcel waits at
    a pickup point, the subject's delivery being to that point: "Your
    parcel was delivered to the parcel locker", "Ihre Sendung wurde in die
    Packstation zugestellt". A wait counts only at a pickup point: a wait at
    the neighbour's or at a reception ("It is waiting for you at number
    12", "Ela está à sua espera na portaria") is the delivery's. A body
    that tells a delivery too, or a progress bar that ends with one, leaves
    the subject's delivery standing. A sentence counts when it names this
    parcel or gives its number, not when it's about parcels in general
    ("Segui le tue spedizioni in arrivo nell'app"), a footer of roles
    ("Shipped with Example Shop \u00b7 Delivered by DPD"), another parcel or
    order, or news of something else. A progress bar counts by its last
    step, which a step in words the parsers don't read ends too ("Livré
    ✓"), and a dated history by its newest step ("09/12 18:00 Collected /
    10/12 07:30 Out for delivery"), only when the parsers read it: it may
    be such a step ("04.12. 08:10 Erledigt"). ``matches`` are all the
    body's readings, bars included. A subject
    about a pickup ("You collected your parcel") has its own readings (see
    ``_decide_kind``).
    """
    if decision.source != "subject" or _pickup_subject(doc, spec, subject_matches):
        return []
    progress = _progress_lines(doc, matches)
    if any(
        m.kind is MailKind.DELIVERED
        and (not m.collected or _user_collection(doc, m, progress))
        for m in matches
    ):
        return []
    s, text, lang = doc.folded, doc.text, doc.language
    points = phrase_regex((*PICKUP_HINTS, *PICKUP_PLACES))
    newest = _newest_steps(doc)
    found = []
    for match in matches:
        if match.kind not in _EARLIER_KINDS:
            continue
        start, end = _clause(s, text, match.start, match.end, lang)
        if (
            match.kind is MailKind.READY_FOR_PICKUP
            and not match.left
            and points.search(s, start, end) is None
        ):
            continue
        # A sentence names this parcel or its number; a status label's
        # value, a progress bar's last step and a dated history's newest
        # step count as they are.
        index = doc.line_index(match.start)
        if not (
            _labelled(doc, match)
            or _bar_last_step(doc, index)
            or index in newest
            or (
                _sentence_line(doc, index)
                and (_names_parcel(s, start, end) or _has_number(s, start, end))
            )
        ):
            continue
        if (
            _names_parcel(s, start, end) is False
            or phrase_regex(OTHER_ORDER_PHRASES).search(s, start, end)
            or _other_news(s, start, end)
        ):
            continue
        found.append(match)
    return found


def _bar_last_step(doc: _Doc, index: int) -> bool:
    """Return True when line ``index`` is the last step of a progress bar.

    As ``_bar_end`` tells it; a line long enough for a sentence ("En cours
    de livraison") only after a step of the bar ("En transit"), as one
    line alone may be a sentence of its own.
    """
    if not _bar_end(doc, index):
        return False
    if not _sentence_line(doc, index):
        return True
    before = doc.previous_line(index)
    return before == index - 1 and _bar_step(doc, *doc.line(before))


# A day and a month, maybe with a year, then maybe a clock, in the date
# that opens a step of a parcel's history: "09/12 18:00", "09.12. 18:00",
# "09-12 18:00", "09/12 18h00", "30.11.2026, 10:00 Uhr", "2026-12-09 18:00".
_STAMP_ISO_RE = re.compile(r"(?<![0-9])([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})(?![0-9])")
_STAMP_DAY_RE = re.compile(
    r"(?<![0-9])([0-9]{1,2})[./-]([0-9]{1,2})(?:[./-]([0-9]{4}|[0-9]{2}))?(?![0-9])"
)
_STAMP_CLOCK_RE = re.compile(r"(?<![0-9])([0-9]{1,2})[:h]([0-9]{2})(?![0-9])")
# How many dated steps in a row make a parcel's history.
_HISTORY_STEPS = 2


def _stamp_key(doc: _Doc, start: int, end: int) -> tuple[date, int] | None:
    """Return the date and minute of the day that open a step of a history.

    The minute is -1 with no clock. A day and month with no year falls on
    or before the day after the e-mail's. None when the line opens with no
    date in figures, day first ("Nov 30, 2026 10:00 AM" isn't read).
    """
    s = doc.folded
    stamp = _STAMP_RE.match(s, start, end)
    if stamp is None:
        return None
    written: str | None = None
    if iso := _STAMP_ISO_RE.search(s, start, stamp.end()):
        year, month, day = (int(iso.group(i)) for i in (1, 2, 3))
        written = iso.group(1)
        rest = iso.end()
    elif found := _STAMP_DAY_RE.search(s, start, stamp.end()):
        day, month = int(found.group(1)), int(found.group(2))
        written = found.group(3)
        year = (
            int(written) + (2000 if len(written) == 2 else 0)
            if written
            else doc.today.year
        )
        rest = found.end()
    else:
        return None
    try:
        when = date(year, month, day)
        if written is None and when > doc.today + timedelta(days=1):
            when = date(year - 1, month, day)
    except ValueError:
        return None
    clock = _STAMP_CLOCK_RE.search(s, rest, stamp.end())
    minute = int(clock.group(1)) * 60 + int(clock.group(2)) if clock else -1
    return when, minute


def _newest_steps(doc: _Doc) -> set[int]:
    """Return the lines that are the newest steps of dated histories.

    Lines in a row that each open with a date ("09/12 18:00 Recolhida /
    10/12 07:30 Em distribuição"), oldest or newest first: the line with
    the latest date and clock, when the dates of all of them are read and
    no other line has the same.
    """
    found: set[int] = set()
    run: list[tuple[int, tuple[date, int] | None]] = []
    for index, start, end in [*doc.lines(), (-1, 0, 0)]:
        if index >= 0 and not doc.folded[start:end].strip():
            continue
        if index >= 0 and _STAMP_RE.match(doc.folded, start, end):
            words = _TOKEN_RE.search(
                doc.folded, _STAMP_RE.match(doc.folded, start, end).end(), end
            )
            if words is not None:
                run.append((index, _stamp_key(doc, start, end)))
                continue
        keys = [key for _index, key in run]
        if len(run) >= _HISTORY_STEPS and None not in keys:
            latest = max(key for key in keys if key is not None)
            newest = [line for line, key in run if key == latest]
            if len(newest) == 1:
                found.add(newest[0])
        run = []
    return found


def _bar_end(doc: _Doc, index: int) -> bool:
    """Return True when line ``index`` is the last step of a progress bar.

    A step of a bar laid out one per line (see ``_bar_step``) that no step
    follows: "In Zustellung" after "Unterwegs ✓".
    """
    start, end = doc.line(index)
    if not _bar_step(doc, start, end):
        return False
    if index + 1 >= len(doc.starts):
        return True
    after_start, after_end = doc.line(index + 1)
    return not doc.folded[after_start:after_end].strip() or not _bar_step(
        doc, after_start, after_end
    )


def _held(
    doc: _Doc, body: list[_KindMatch], match: _KindMatch, numbers: frozenset[str]
) -> tuple[_Decision, list[_KindMatch]]:
    """Hold the e-mail for the user as ``numbers`` waiting at their point.

    No ``numbers`` stands for all the e-mail's.
    """
    held = _Decision(
        MailKind.READY_FOR_PICKUP,
        "body",
        doc.line_index(match.start),
        unclear=True,
        numbers=numbers,
    )
    if match not in body:
        body = sorted([*body, match], key=lambda m: m.start)
    return held, body


def _choose_kind(
    doc: _Doc,
    subject_matches: list[_KindMatch],
    body: list[_KindMatch],
    sentences: list[_KindMatch],
) -> _Decision:
    """Pick the kind from the subject's, a status label's or the body's matches.

    ``sentences`` are the body's matches on lines that read as sentences.
    """

    def decided(match: _KindMatch, source: str, *, labelled: bool = False) -> _Decision:
        line = doc.line_index(match.start) if source != "subject" else None
        return _Decision(
            match.kind, source, line, labelled=labelled, unclear=match.doubtful
        )

    if headlines := [m for m in subject_matches if m.decisive]:
        first = min(headlines, key=lambda m: (m.start, _RANK[m.kind]))
        return _with_line(doc, _Decision(first.kind, "subject"), body)
    if headlines := [m for m in body if m.decisive]:
        return decided(_best(headlines), "status")
    subject_kind: MailKind | None = None
    if subject_matches:
        first = min(subject_matches, key=lambda m: (m.start, _RANK[m.kind]))
        subject_kind = first.kind
        if first.collected and (waiting := _still_waiting(doc, body, sentences)):
            return decided(waiting, "body")
        if subject_kind not in WEAK_KINDS:
            return _with_line(doc, _Decision(subject_kind, "subject"), body)
    if status := _status_match(doc, [m for m in body if not m.taken]):
        return decided(status, "status", labelled=True)
    if subject_kind is not None:
        if found := _first_line_best(doc, sentences, strong_only=True):
            return decided(found, "body")
        return _with_line(doc, _Decision(subject_kind, "subject"), body)
    for pool, strong_only in (
        (sentences, True),
        (sentences, False),
        (body, True),
        (body, False),
    ):
        if found := _first_line_best(doc, pool, strong_only):
            return decided(found, "body")
    return _Decision()


def _pickup_told(
    doc: _Doc, spec: CarrierSpec, carrier: str, sentences: list[_KindMatch]
) -> tuple[set[str], list[str]] | None:
    """Return the e-mail's numbers and its pickup sentences, compacted.

    None unless the subject is about a pickup ("Levantou a sua encomenda",
    "You collected your parcel"), a question's too. The pickup sentences
    are the body's ("O objeto RR…1PT foi levantado"), none when it tells
    none.
    """
    subject = phrase_regex((*COLLECTED_PHRASES, *spec.collected, *PICKUP_SUBJECT_WORDS))
    if not subject.search(doc.fsubject):
        return None
    done = _clauses(doc, sentences, lambda kind: kind is MailKind.DELIVERED)
    return _named_numbers(doc, spec, carrier), done


def _named_numbers(doc: _Doc, spec: CarrierSpec, carrier: str) -> set[str]:
    """Return the e-mail's labelled and strong numbers, else its others, compacted."""
    plain = _without_codes(doc, True)
    strong = _strong_numbers(plain, spec, carrier)
    found = [
        *_label_numbers(plain, spec, carrier),
        *(n for n in strong if n.source == "strong"),
    ] or [n for n in strong if n.source == "text"]
    return {_compact(n.number) for n in found} - {""}


def _delivered_apart(
    doc: _Doc, spec: CarrierSpec, carrier: str, sentences: list[_KindMatch]
) -> frozenset[str] | None:
    """Return the numbers a delivery's sentences give, when another's is apart.

    "Parcel …890 was delivered today at 14:32. Parcel …883: delivered by DPD
    on Monday." One status can't tell both: a number of the same format
    that no sentence of the delivery gives is another parcel's when a
    sentence of its own gives it another status or a day ("…883 is on its
    way", "…883: delivery tomorrow"), and the delivery leaves it out. A
    list of the shipment's numbers ("Volumes: …890, …883") gives each the
    delivery, as before. None when the e-mail doesn't read so.
    """
    done = _clauses(doc, sentences, lambda kind: kind is MailKind.DELIVERED)
    numbers = _named_numbers(doc, spec, carrier) if done else set()
    own = {n for n in numbers if any(n in clause for clause in done)}
    shapes = {_shape(n) for n in own}
    rest = {n for n in numbers - own if _shape(n) in shapes}
    if not rest:
        return None
    s, text, lang = doc.folded, doc.text, doc.language
    for start, stop in _sentence_spans(s, text, lang):
        if not any(n in _compact(text[start:stop]) for n in rest):
            continue
        if any(
            start <= m.start < stop and m.kind is not MailKind.DELIVERED
            for m in sentences
        ) or (parse_eta(text[start:stop], doc.date, doc.tz, lang) is not None):
            return frozenset(own)
    return None


def _sentence_spans(s: str, text: str, lang: str | None) -> Iterator[tuple[int, int]]:
    """Yield the bounds of the sentences of ``s``, in order."""
    position = 0
    while position < len(s):
        start, stop = _clause(s, text, position, position, lang)
        yield max(start, position), stop
        position = stop + 1


def _clauses(
    doc: _Doc, sentences: list[_KindMatch], kinds: Callable[[MailKind], bool]
) -> list[str]:
    """Return the clauses, compacted, of the sentences of the given kinds."""
    s = doc.folded
    return [
        _compact(doc.text[low:high])
        for low, high in (
            _clause(s, doc.text, m.start, m.end, doc.language)
            for m in sentences
            if kinds(m.kind)
        )
    ]


def _other_waits(
    doc: _Doc,
    spec: CarrierSpec,
    carrier: str,
    sentences: list[_KindMatch],
    waiting: list[_KindMatch],
) -> tuple[_KindMatch, frozenset[str]] | None:
    """Return the sentence that says another of the e-mail's parcels waits.

    Under a subject about a pickup, a question's too, the body confirms
    that one parcel was collected ("O objeto RR…1PT foi levantado") and
    says that another, named by a number its pickup sentences don't give,
    still waits ("O objeto RR…2PT continua à sua espera", "A outra
    encomenda, RR…2PT, continua à sua espera"). One status can't tell
    both. A sentence about a discount or a voucher, or about another
    parcel without its number ("Tem outra encomenda à sua espera"), isn't
    one. Returned with the numbers it gives that the pickup sentences
    don't.
    """
    s = doc.folded
    candidates: list[tuple[_KindMatch, str]] = []
    for match in waiting:
        if not _plain_wait(doc, match):
            continue
        clause_start, clause_end = _clause(
            s, doc.text, match.start, match.end, doc.language
        )
        if any(
            word in PROMO_WORDS
            for word in _TOKEN_RE.findall(s, clause_start, clause_end)
        ):
            continue
        candidates.append((match, _compact(doc.text[clause_start:clause_end])))
    if not candidates:
        return None
    told = _pickup_told(doc, spec, carrier, sentences)
    if told is None or not told[1]:
        return None
    numbers, done = told
    for match, clause in candidates:
        others = frozenset(
            number
            for number in numbers
            if number in clause and not any(number in other for other in done)
        )
        if others:
            return match, others
    return None


def _waits_apart(
    doc: _Doc,
    spec: CarrierSpec,
    carrier: str,
    sentences: list[_KindMatch],
    waiting: list[_KindMatch],
) -> frozenset[str] | None:
    """Return the numbers of the parcels that wait, when another's pickup is told.

    The body's "still waits" was read ("O objeto RR…2PT continua à sua
    espera"), under a subject that opens with a pickup ("Levantou a sua
    encomenda", "Recogiste tu pedido, otro está disponible para recoger").
    When the body also tells, by a number of the same format, that another
    parcel was delivered or collected ("O objeto RR…1PT foi levantado",
    "Tu envío … fue recogido en Pickup …"), one status can't tell both, as
    with ``_other_waits``. A pickup word counts with its auxiliary, as a
    statement: not "punto de recogida", "no ha sido recogido", "puede ser
    recogido" or "Si … ya fue recogido", nor a pickup from the sender.
    None when the e-mail doesn't read so.
    """
    told = _pickup_told(doc, spec, carrier, sentences)
    if told is None:
        return None
    numbers, done = told
    s = doc.folded
    own: set[str] = set()
    for match in waiting:
        if not _plain_wait(doc, match):
            continue
        start, end = _clause(s, doc.text, match.start, match.end, doc.language)
        if any(word in PROMO_WORDS for word in _TOKEN_RE.findall(s, start, end)):
            continue
        clause = _compact(doc.text[start:end])
        own.update(n for n in numbers if n in clause)
    if not own:
        return None
    pickups = list(done)
    sender = phrase_regex(SENDER_SIDE_WORDS)
    exclusions = [
        found.span()
        for found in phrase_regex(KIND_EXCLUSIONS[MailKind.DELIVERED]).finditer(s)
    ]
    for found in phrase_regex(PICKUP_SUBJECT_WORDS).finditer(s):
        start, end = _clause(s, doc.text, found.start(), found.end(), doc.language)
        match = _KindMatch(
            MailKind.DELIVERED, found.start(), found.end(), collected=True
        )
        before = _tokens_before(s, start, found.start())
        # Told with its auxiliary, not a noun's: "fue recogido", not "punto
        # de recogida"; nor negated ("hasn't been collected"), conditional
        # or still to come.
        if (
            not sender.search(s, start, end)
            and any(token in PAST_WORDS for token in before[-2:])
            and not any(token.endswith("n't") for token in before[-3:])
            and _match_ok(s, doc.text, match, exclusions, doc.language)
        ):
            pickups.append(_compact(doc.text[start:end]))
    shapes = {_shape(n) for n in own}
    if any(
        _shape(n) in shapes and any(n in clause for clause in pickups)
        for n in numbers - own
    ):
        return frozenset(own)
    return None


def _untold(
    doc: _Doc,
    spec: CarrierSpec,
    carrier: str,
    sentences: list[_KindMatch],
    kind: MailKind,
) -> frozenset[str] | None:
    """Return the numbers ``kind``'s sentences give, when another is untold.

    Under a subject about a pickup, a question's too, when only the subject
    tells the pickup ("Recogiste tu pedido" over "Tu envío … fue recogido
    en Pickup …"), a number that a sentence of another status gives ("Tu
    envío … está en tránsito") gainsays it, and the pickup keeps the
    numbers of that format no such sentence gives. Under one that asks for
    feedback ("Levantou a sua encomenda: diga-nos o que achou"), the body
    may also confirm one parcel's pickup by its number ("O objeto RR…1PT
    foi levantado") and name another by a number of the same format that
    no sentence of the e-mail's status gives: on its way, out for delivery,
    returned, waiting earlier or under a condition, or on a line of its own
    ("O objeto RR…2PT está em distribuição", "Outra encomenda: RR…2PT").
    One status can't tell both. Until 0.1.30 such subjects were surveys,
    read for no parcel; under a subject that only tells the pickup ("A sua
    encomenda foi levantada"), a body that tells it too is read as before,
    for every number. A number of another format may be the same parcel's
    (a GLS Track ID, a DHL JJD number next to its SSCC), so it doesn't
    count. None when the e-mail doesn't read so.
    """
    told = _pickup_told(doc, spec, carrier, sentences)
    if told is None:
        return None
    numbers, done = told
    if not done:
        if kind is not MailKind.DELIVERED:
            return None
        other = _clauses(doc, sentences, lambda k: k is not MailKind.DELIVERED)
        gainsaid = {n for n in numbers if any(n in clause for clause in other)}
        shapes = {_shape(n) for n in gainsaid}
        rest = {n for n in numbers - gainsaid if _shape(n) in shapes}
        return frozenset(rest) if rest else None
    # Imported here: the prefilter imports the parsers, this module too.
    from .. import prefilter

    if not prefilter.asks_feedback(doc.subject):
        return None
    picked = {n for n in numbers if any(n in clause for clause in done)}
    shapes = {_shape(n) for n in picked}
    others = {n for n in numbers - picked if _shape(n) in shapes}
    if not others:
        return None
    if kind is MailKind.DELIVERED:
        return frozenset(picked)
    own = _clauses(doc, sentences, lambda k: k is kind)
    return frozenset(n for n in others if any(n in clause for clause in own))


def _bare_wait(
    doc: _Doc,
    decision: _Decision,
    subject_matches: list[_KindMatch],
    body: list[_KindMatch],
    waiting: list[_KindMatch],
    steps: list[_KindMatch],
) -> _KindMatch | None:
    """Return a pickup sentence with no subject of its own, or only a pronoun.

    Under a subject saying that the parcel was collected ("Encomenda
    levantada", "You collected your parcel") and a body that tells of no
    delivery, "Continua à sua espera", "Sie wartet noch in der Packstation
    123 auf Sie" or "It is still waiting at the UPS Access Point" may be
    about that same parcel. A sentence about all parcels ("Os objetos ficam
    disponíveis …"), another parcel or a discount, a wait in the past, an
    offer for next time and a "you can collect" line with no last day of
    its own ("Pode levantar as suas encomendas em qualquer Loja CTT")
    aren't, nor a step of a parcel's history that its pickup follows, as
    for ``_bare_in``.
    """
    if (
        decision.source != "subject"
        or not subject_matches
        or any(m.decisive for m in subject_matches)
        or any(m.kind is MailKind.DELIVERED for m in body)
    ):
        return None
    first = min(subject_matches, key=lambda m: (m.start, _RANK[m.kind]))
    if not first.collected:
        return None
    return _bare_in(doc, waiting, steps)


def _unread_pickup(
    doc: _Doc, waiting: list[_KindMatch], steps: list[_KindMatch]
) -> _KindMatch | None:
    """Return a wait that gainsays a pickup subject the parsers don't read.

    CTT's "Levantou a sua encomenda: diga-nos o que achou" says that the
    parcel was collected in words the parsers' wording doesn't read
    (``_says_collected`` does), so the e-mail has no kind of its own. A
    wait with no subject of its own or only a pronoun ("Continua à sua
    espera"), as for ``_bare_wait``, or, when the subject asks for feedback
    too, this parcel's last day to collect ("Levante-a até 05/12"), as for
    ``_kept_until``, gainsays it.
    """
    # Imported here: the prefilter imports the parsers, this module too.
    from .. import prefilter

    if not _says_collected(doc):
        return None
    if found := _bare_in(doc, waiting, steps):
        return found
    if prefilter.asks_feedback(doc.subject):
        return _kept_line(doc)
    return None


def _unread_wait(
    doc: _Doc,
    subject_matches: list[_KindMatch],
    body: list[_KindMatch],
    sentences: list[_KindMatch],
    waiting: list[_KindMatch],
    steps: list[_KindMatch],
) -> _KindMatch | None:
    """Return the body's wait with no subject of its own, under an unread pickup.

    The body's wait was read ("Continua à sua espera no Cacifo CTT …",
    "Ainda está à sua espera"), but the subject says that the parcel was
    collected in words the parsers' wording doesn't read ("Levantou a sua
    encomenda: diga-nos o que achou"), as for ``_unread_pickup``. A wait
    with no subject of its own or only a pronoun gainsays it, as for
    ``_bare_wait``; a present sentence that says that this parcel waits
    ("A sua encomenda continua à sua espera …") or gives its last day wins
    over the subject, as for ``_still_waiting``.
    """
    if subject_matches or _still_waiting(doc, body, sentences) is not None:
        return None
    if not _says_collected(doc):
        return None
    return _bare_in(doc, waiting, steps)


def _says_collected(doc: _Doc) -> bool:
    """Return True when the subject tells that the parcel was collected.

    The prefilter's ``SUBJECT_PICKUPS`` find it where the parsers' wording
    may not ("Levantou a sua encomenda: diga-nos o que achou", "Paket
    abgeholt"). It counts as a statement, as the parsers read one: not a
    question ("Já levantou a sua encomenda?", "Haben Sie Ihr Paket
    abgeholt, dann bewerten Sie uns"), a negation ("Ainda não foi
    levantada"), a pickup still to come ("Encomenda disponível para ser
    levantada", "Ready to be collected", "Klaar om opgehaald te worden")
    or a pickup from the sender.
    """
    # Imported here: the prefilter imports the parsers, this module too.
    from .. import prefilter

    s = doc.fsubject
    exclusions = [
        found.span()
        for found in phrase_regex(KIND_EXCLUSIONS[MailKind.DELIVERED]).finditer(s)
    ]
    sender = phrase_regex(SENDER_SIDE_WORDS)
    for start, end in prefilter.pickup_spans(doc.subject):
        match = _KindMatch(MailKind.DELIVERED, start, end, collected=True)
        clause_start, clause_end = _clause(s, doc.subject, start, end, doc.language)
        if (
            _match_ok(s, doc.subject, match, exclusions, doc.language, subject=True)
            and not _TO_BE_AFTER_RE.match(s, end)
            and not sender.search(s, clause_start, clause_end)
        ):
            return True
    return False


def _bare_in(
    doc: _Doc, waiting: list[_KindMatch], steps: list[_KindMatch]
) -> _KindMatch | None:
    """Return the first wait with no subject of its own, or only a pronoun.

    Not one that follows a sentence about a voucher, a gift or points
    ("Tem um vale de desconto. Continua à sua espera"), which it's about,
    nor a step of a parcel's history that its pickup follows ("Shipped.
    Ready for pickup. Collected.", ``_history_step``). ``steps`` are all the
    body's readings, to tell the history's other steps.
    """
    s = doc.folded
    for match in waiting:
        if not _plain_wait(doc, match):
            continue
        start, end = _clause(s, doc.text, match.start, match.end, doc.language)
        if (
            _bare_clause(doc, match, start, end)
            and not _reward_before(doc, start)
            and not _history_step(doc, match, start, end, steps)
        ):
            return match
    return None


def _bare_clause(doc: _Doc, match: _KindMatch, start: int, end: int) -> bool:
    """Return True when a wait's clause has no subject of its own, or a pronoun.

    "Continua à sua espera", "Il vous attend toujours au Relais Colis …":
    it names no parcel, but in a point's name, and no number. A date or a
    clock that opens the clause, as in a parcel's history ("30/11/2026
    10:00 Ready for pickup"), isn't a subject, nor is a status label
    ("Estado: Aguarda levantamento"). Not an offer with no last day of its
    own ("Pode levantar em qualquer Loja CTT").
    """
    s = doc.folded
    return (
        not _offered(doc, match, start, end)
        and _names_parcel(s, start, end, places=True) is None
        and not _has_number(s, start, end)
        and _bare_tokens(
            _tokens_before(s, _lead_end(s, start, match.start), match.start)
        )
    )


def _reward_before(doc: _Doc, start: int) -> bool:
    """Return True when the sentence before a clause is about a voucher or a gift.

    "Tem um vale de desconto. Continua à sua espera até 05/12", "Votre bon
    d'achat vous attend. Retirez-le avant le 5 décembre", "Je punten wachten
    op je. Haal ze op …": the missing subject, or the pronoun, stands for
    the voucher, the gift or the points, not for a parcel. Only the one
    sentence right before counts, and not when it names a parcel.
    """
    s = doc.folded
    pos = start - 1
    if pos < 0 or not _BOUNDARY_RE.match(s, pos):
        # The clause was cut at its length limit: what it follows is unknown.
        return False
    while pos >= 0 and (s[pos].isspace() or _BOUNDARY_RE.match(s, pos)):
        pos -= 1
    if pos < 0:
        return False
    before_start, before_end = _clause(s, doc.text, pos, pos + 1, doc.language)
    if _names_parcel(s, before_start, before_end, places=True):
        return False
    return _rewards(s, before_start, before_end)


def _rewards(s: str, start: int, end: int) -> bool:
    """Return True when the clause ``s[start:end]`` names a voucher, a gift or points.

    "Tem um vale de desconto", "Vous avez un bon d'achat", "Il tuo buono",
    "Je punten"; not "in buono stato" or "vos points relais".
    """
    words = list(_TOKEN_RE.finditer(s, start, end))
    places = [
        match.span()
        for phrases in (PICKUP_HINTS, PICKUP_PLACES)
        for match in phrase_regex(phrases).finditer(s, start, end)
    ]
    for index, word in enumerate(words):
        token = word.group(0)
        if token in PROMO_WORDS or token in REWARD_WORDS:
            return True
        after = words[index + 1].group(0) if index + 1 < len(words) else ""
        if (token, after) in REWARD_PAIRS:
            return True
        if (
            token in OWNED_REWARD_WORDS
            and index
            and words[index - 1].group(0) in REWARD_OWNERS
            and after not in POINT_NAME_WORDS
            and not any(a <= word.start() < b for a, b in places)
        ):
            return True
    return False


def _history_step(
    doc: _Doc, match: _KindMatch, start: int, end: int, steps: list[_KindMatch]
) -> bool:
    """Return True when a wait is a step of a parcel's history before its pickup.

    "Shipped. Ready for pickup. Collected.", newest first too, each step on
    its own line, with or without its date and place ("30/11/2026 10:00
    Ready for pickup Lisboa"): the history tells the pickup as its latest
    step, as the subject does, so its wait doesn't gainsay the subject.
    Not when the history goes on past the pickup ("Collected. In transit.
    Ready for pickup."), when no other step gives the history its order
    ("Ready for pickup. Collected.": the carrier collects parcels from
    senders too), or when the pickup step asks, denies or says who took
    the parcel ("Collected?", "Not collected yet", "Collected by courier").
    ``start`` and ``end`` bound the wait's clause.
    """
    if not _step_alone(doc, match, start, end):
        return False
    before, others_before = _walk(doc, start, end, steps, back=True)
    after, others_after = _walk(doc, start, end, steps, back=False)
    if others_before and others_after:
        return False
    if others_before:
        return after == "pickup"
    if others_after:
        return before == "pickup"
    return False


def _step_alone(doc: _Doc, match: _KindMatch, start: int, end: int) -> bool:
    """Return True when a status's clause could be a step of a parcel's history.

    Nothing before it but its date and clock; after it, at most an adverb
    or, when dated, its place ("30/11/2026 10:00 Ready for pickup Lisboa");
    no number. ``start`` and ``end`` bound the clause.
    """
    s = doc.folded
    stamp = _STAMP_RE.match(s, start, match.start)
    if _tokens_before(s, stamp.end() if stamp else start, match.start):
        return False
    tail = list(_TOKEN_RE.finditer(s, match.end, end))
    return bool(
        (len(tail) <= 1 and all(word.group(0) in STEP_ADVERBS for word in tail))
        or (stamp and _places(doc, tail))
    ) and not _has_number(s, start, end)


def _settled_step(
    doc: _Doc, match: _KindMatch, start: int, end: int, steps: list[_KindMatch]
) -> bool:
    """Return True when a status is a step of a history that ends with its pickup.

    "Shipped. Ready for pickup. Collected.", newest first too, each step on
    its own line, with or without its date and place: past the status, a
    wait and then the pickup, which the wait orders, so the history tells
    the pickup as its latest step, as the subject does. Not "Shipped.
    Collected." (the carrier collects parcels from senders too), nor a
    step past the pickup ("Collected. In transit."). ``start`` and ``end``
    bound the status's clause; ``steps`` are all the body's readings.
    """
    return _step_alone(doc, match, start, end) and any(
        _waits_then_picks(doc, start, end, steps, back=back) for back in (True, False)
    )


def _waits_then_picks(
    doc: _Doc, start: int, end: int, steps: list[_KindMatch], *, back: bool
) -> bool:
    """Return True when a history's steps from ``s[start:end]`` reach a wait, then a pickup.

    Walking back or ahead past lines that hold only a date and steps that
    tell another status, as ``_walk`` does.
    """
    waited = False
    for _ in range(_HISTORY_REACH):
        unit = _unit_before(doc, start) if back else _unit_after(doc, end)
        if unit is None:
            return False
        start, end = unit
        kind = _step_kind(doc, start, end, steps)
        if kind == "pickup":
            return waited
        if kind is None:
            if not _wait_step(doc, start, end, steps):
                return False
            waited = True
    return False


def _wait_step(doc: _Doc, start: int, end: int, steps: list[_KindMatch]) -> bool:
    """Return True for a short step of a parcel's history that tells a wait.

    "Ready for pickup", "30/11/2026 10:00 Disponible en point relais": no
    number and no question, as ``_step_kind``'s other steps.
    """
    s = doc.folded
    stamp = _STAMP_RE.match(s, start, end)
    words = list(_TOKEN_RE.finditer(s, stamp.end() if stamp else start, end))
    return (
        len(words) <= 6
        and "?" not in s[start : end + 1]
        and not _has_number(s, start, end)
        and any(
            start <= m.start < end and m.kind is MailKind.READY_FOR_PICKUP
            for m in steps
        )
    )


def _walk(
    doc: _Doc, start: int, end: int, steps: list[_KindMatch], *, back: bool
) -> tuple[str | None, bool]:
    """Walk a parcel's history from the step ``s[start:end]``, back or ahead.

    Return the nearest step's kind, as ``_step_kind`` gives it, past lines
    that hold only a date, and whether the steps the walk crosses, up to a
    line that isn't a step, hold one that isn't a pickup.
    """
    nearest: str | None = None
    seen = False
    others = False
    for _ in range(_HISTORY_REACH):
        unit = _unit_before(doc, start) if back else _unit_after(doc, end)
        if unit is None:
            break
        start, end = unit
        kind = _step_kind(doc, start, end, steps)
        if kind == "date":
            continue
        if not seen:
            nearest, seen = kind, True
        if kind is None:
            break
        others = others or kind == "other"
    return nearest, others


def _unit_before(doc: _Doc, start: int) -> tuple[int, int] | None:
    """Return the bounds of the clause right before the one at ``start``.

    None when the clause at ``start`` was cut at its length limit, or the
    one before was, or the text starts there.
    """
    s = doc.folded
    pos = start - 1
    if pos < 0 or not _BOUNDARY_RE.match(s, pos):
        return None
    while pos >= 0 and (s[pos].isspace() or _BOUNDARY_RE.match(s, pos)):
        pos -= 1
    if pos < 0:
        return None
    low, high = _clause(s, doc.text, pos, pos + 1, doc.language)
    if high >= start or (low and not _BOUNDARY_RE.match(s, low - 1)):
        return None
    return low, high


def _unit_after(doc: _Doc, end: int) -> tuple[int, int] | None:
    """Return the bounds of the clause right after the one that ends at ``end``.

    None when the clause that ends at ``end`` was cut at its length limit,
    or the one after was, or the text ends there.
    """
    s = doc.folded
    if end >= len(s) or not _BOUNDARY_RE.match(s, end):
        return None
    pos = end
    while pos < len(s) and (s[pos].isspace() or _BOUNDARY_RE.match(s, pos)):
        pos += 1
    if pos >= len(s):
        return None
    low, high = _clause(s, doc.text, pos, pos + 1, doc.language)
    if low <= end or (high < len(s) and not _BOUNDARY_RE.match(s, high)):
        return None
    return low, high


def _step_kind(doc: _Doc, start: int, end: int, steps: list[_KindMatch]) -> str | None:
    """Return the kind of a step of a parcel's history in ``s[start:end]``.

    "date" for a line that holds only a date or a clock, or no word;
    "pickup" for a pickup with nothing after it but its place, when dated
    ("Collected", "01/12/2026 14:25 Abgeholt Berlin"); "other" for a short
    line, with no number, that tells another status ("Shipped", "Em
    trânsito"). None for any other line.
    """
    # Imported here: the prefilter imports the parsers, this module too.
    from .. import prefilter

    s = doc.folded
    stamp = _STAMP_RE.match(s, start, end)
    words = list(_TOKEN_RE.finditer(s, stamp.end() if stamp else start, end))
    if not words:
        return "date"
    if _has_number(s, start, end):
        return None
    first = words[0].start()
    picked = prefilter.pickup_at(s, first, end)
    if picked is None and (french := _FR_PICKUP_STEP_RE.match(s, first, end)):
        picked = french.end()
    if picked is not None:
        tail = [word for word in words if word.start() >= picked]
        if (
            (not tail or (stamp and _places(doc, tail)))
            and "?" not in s[start : end + 1]
            and not phrase_regex(SENDER_SIDE_WORDS).search(s, start, end)
        ):
            return "pickup"
        return None
    if len(words) <= 6 and any(
        start <= m.start < end and m.kind is not MailKind.READY_FOR_PICKUP
        for m in steps
    ):
        return "other"
    return None


def _places(doc: _Doc, words: list[re.Match[str]]) -> bool:
    """Return True when the words after a dated step name its place.

    "01/12/2026 14:25 Collected Lisboa", "Abholbereit Berlin Mitte": up to
    four capitalised words with no digit, not who took the parcel
    ("Collected By Courier").
    """
    return len(words) <= 4 and all(
        doc.text[word.start()].isupper()
        and not any(c.isdigit() for c in word.group(0))
        and word.group(0) not in STEP_AGENT_WORDS
        for word in words
    )


def _offered(doc: _Doc, match: _KindMatch, start: int, end: int) -> bool:
    """Return True for a "you can collect" line with no last day of its own.

    "Pode levantar as suas encomendas em qualquer Loja CTT", "Puoi ritirare
    i tuoi pacchi in qualsiasi GLS Point": the reader is the subject, and
    the line offers a service. "Já pode levantar no Cacifo … até 05/12"
    tells of a parcel's wait.
    """
    phrase = " ".join(doc.folded[match.start : match.end].split())
    return phrase in YOU_CAN_COLLECT and _deadline(doc, start, end) is None


def _bare_tokens(tokens: list[str]) -> bool:
    """Return True when the words before a wait give it no subject, or a pronoun.

    "Continua à sua espera", "It is still waiting …", "Sie wartet noch …".
    """
    return all(token in WAITING_LEAD_WORDS for token in tokens) or (
        len(tokens) >= 2 and tokens[0] in WAITING_PRONOUNS and tokens[1] in WAITS_WORDS
    )


def _placed(tokens: list[str]) -> bool:
    """Return True when the words before a wait name a parcel by its place.

    "O segundo …", "O segundo objeto …", "The other one is …", "Die andere
    …", "L'autre …": a definite article and a place word, then only a
    parcel noun or words of the wait.
    """
    if not tokens:
        return False
    article, _, place = tokens[0].partition("'")
    if place:
        rest = tokens[1:]
        if article not in ELIDED_ARTICLES:
            return False
    elif len(tokens) >= 2 and article in DEFINITE_ARTICLES:
        place, rest = tokens[1], tokens[2:]
    else:
        return False
    return place in PLACE_WORDS and all(
        token in PARCEL_NOUNS
        or token in WAITING_LEAD_WORDS
        or token in WAITS_WORDS
        or token == "one"
        for token in rest
    )


def _waits_unnamed(
    doc: _Doc,
    spec: CarrierSpec,
    carrier: str,
    sentences: list[_KindMatch],
    waiting: list[_KindMatch],
) -> _KindMatch | None:
    """Return the sentence that says, without a number, that a parcel waits.

    Under a pickup subject that asks for feedback ("Levantou a sua
    encomenda: diga-nos o que achou"), the body confirms a pickup ("A sua
    encomenda foi levantada") and says that a parcel still waits with no
    subject of its own or only a pronoun ("Continua à sua espera"). Or,
    when the e-mail gives two numbers of one format, it says so in the
    pickup's own clause ("o primeiro foi levantado, o segundo continua à
    sua espera"), names one by its place ("O segundo continua à sua
    espera", "The other one is still waiting …"), the subject's pickup
    too, or says that another parcel waits when the body's pickup is of
    one parcel, by no number ("Ihre Sendung wurde heute abgeholt. Eine
    weitere Sendung wartet noch …"). One status can't tell both. Until
    0.1.30 such subjects were surveys, read for no parcel. A sentence
    about a discount, about all parcels or, with one number or a pickup of
    all, about another parcel ("Tem outra encomenda à sua espera") isn't
    one, nor is a "you can collect" line with no last day of its own ("Pode
    levantar as suas encomendas em qualquer Loja CTT"). None when the
    e-mail doesn't read so.
    """
    told = _pickup_told(doc, spec, carrier, sentences)
    if told is None:
        return None
    # Imported here: the prefilter imports the parsers, this module too.
    from .. import prefilter

    if not prefilter.asks_feedback(doc.subject):
        return None
    numbers, told_done = told
    several = len({_shape(n) for n in numbers}) < len(numbers)
    done = [m for m in sentences if m.kind is MailKind.DELIVERED]
    s = doc.folded
    for match in waiting:
        if not _plain_wait(doc, match):
            continue
        start, end = _clause(s, doc.text, match.start, match.end, doc.language)
        if any(word in PROMO_WORDS for word in _TOKEN_RE.findall(s, start, end)):
            continue
        tokens = _tokens_before(s, start, match.start)
        named = _names_parcel(s, start, end, places=True)
        if (
            told_done
            and named is None
            and _bare_tokens(tokens)
            and not _offered(doc, match, start, end)
            and not _reward_before(doc, start)
        ):
            return match
        if not several:
            continue
        if any(start <= m.start and m.end <= end for m in done):
            return match
        if any(n in _compact(doc.text[start:end]) for n in numbers):
            continue
        if _placed(tokens) or (named is False and _one_told(doc, done, numbers)):
            return match
    return None


def _one_told(doc: _Doc, done: list[_KindMatch], numbers: set[str]) -> bool:
    """Return True when the pickup sentences are about one parcel, by no number.

    "Ihre Sendung wurde heute abgeholt", "Your package was collected"; not
    "Vos colis ont été retirés" or "O objeto RR…1PT foi levantado".
    """
    s = doc.folded
    for match in done:
        start, end = _clause(s, doc.text, match.start, match.end, doc.language)
        if _names_parcel(s, start, end, places=True) is not True or any(
            n in _compact(doc.text[start:end]) for n in numbers
        ):
            return False
    return bool(done)


def _kept_until(
    doc: _Doc,
    decision: _Decision,
    subject_matches: list[_KindMatch],
    body: list[_KindMatch],
) -> _KindMatch | None:
    """Return a last day to collect, given under a survey's pickup subject.

    Under a subject that says the parcel was collected and asks for
    feedback ("Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns"), a body
    that tells of no delivery and gives this parcel, its number or a point
    a last day to collect, after the e-mail's day ("Sie liegt bis 05.12. in
    der Packstation 123 für Sie bereit", "Retirez-le au Relais Colis …
    avant le 5 décembre"), gainsays the subject, though it may use no
    wording read as a wait. Until 0.1.29 such subjects were surveys, read
    for no parcel. A day to pay or return by, a line about a discount, a
    voucher or another parcel, a survey's own day ("Responda até 05/12",
    "Laat ons voor 5 december weten hoe het ophalen ging"), a thank-you,
    an offer for next time, a wait that is over ("que te esperaba … hasta
    el 5 de diciembre"), and a condition, question, negation, future or
    option ("If you don't collect it by …") don't count. The match
    returned is the last day's word, read as a wait.
    """
    if not _pickup_survey(doc, decision, subject_matches, body):
        return None
    return _kept_line(doc)


def _pickup_survey(
    doc: _Doc,
    decision: _Decision,
    subject_matches: list[_KindMatch],
    body: list[_KindMatch],
) -> bool:
    """Return True for a survey's pickup subject over a body with no delivery.

    The reading comes from a subject that says the parcel was collected and
    asks for feedback ("Sie haben Ihr Paket abgeholt \u2013 bewerten Sie
    uns"), and the body tells of no delivery.
    """
    if (
        decision.source != "subject"
        or not subject_matches
        or any(m.decisive for m in subject_matches)
        or any(m.kind is MailKind.DELIVERED for m in body)
    ):
        return False
    first = min(subject_matches, key=lambda m: (m.start, _RANK[m.kind]))
    if not first.collected:
        return False
    # Imported here: the prefilter imports the parsers, this module too.
    from .. import prefilter

    return prefilter.asks_feedback(doc.subject)


# The statuses that gainsay a survey's pickup subject (``_gainsaid``): a
# wait is left to the holds for one.
_GAINSAYING_KINDS = frozenset(KIND_PRIORITY) - {
    MailKind.DELIVERED,
    MailKind.READY_FOR_PICKUP,
}


def _gainsaid(
    doc: _Doc,
    decision: _Decision,
    subject_matches: list[_KindMatch],
    body: list[_KindMatch],
    steps: list[_KindMatch],
) -> _KindMatch | None:
    """Return this parcel's status that gainsays a survey's pickup subject.

    Under a subject that says the parcel was collected and asks for
    feedback ("Your parcel was collected \u2013 rate us"), a body that tells
    of no delivery and gives this parcel another status ("Your package is
    on its way", "Ihre Sendung wurde an den Absender zurückgeschickt", "A
    sua encomenda foi expedida a 25/11"), or gives it with no subject of
    its own or only a pronoun ("Está a caminho.", "It was returned to the
    sender", "Sie wurde am 25.11. versandt"), gainsays it, though that
    status may be older than the pickup. Until 0.1.29 such subjects were
    surveys, read for no parcel. A tried delivery or a return counts in
    more wordings here than elsewhere (``_gainsaying_words``: "O estafeta
    tentou entregar a sua encomenda"). The status is told in a sentence, or
    alone on a short line as a longer one does. A sentence about another
    parcel, a discount or a voucher ("Your next package is on its way"),
    an offer to track the parcel ("Track your parcel on its way with the
    app"), an offer for next time, a thank-you and a survey's own sentence
    don't count, nor a condition, question, negation, future or option,
    which give no status, nor a step of a history that ends with the
    pickup ("Shipped. Ready for pickup. Collected.", ``_settled_step``).
    ``steps`` are all the body's readings, to tell the history's steps.
    """
    if not _pickup_survey(doc, decision, subject_matches, body):
        return None
    # Imported here: the prefilter imports the parsers, this module too.
    from .. import prefilter

    s = doc.folded
    found: list[_KindMatch] = []
    for match in [*body, *_gainsaying_words(doc)]:
        index = doc.line_index(match.start)
        if match.kind not in _GAINSAYING_KINDS or not (
            _sentence_line(doc, index) or _lone_line(doc, match)
        ):
            continue
        if phrase_regex(NEXT_TIME_PHRASES).search(s, doc.line(index)[0], match.start):
            continue
        start, end = _clause(s, doc.text, match.start, match.end, doc.language)
        if _settled_step(doc, match, start, end, steps):
            continue
        tokens = _tokens_before(s, _lead_end(s, start, match.start), match.start)
        if tokens and tokens[0] in TRACKING_VERBS:
            continue
        named = _names_parcel(s, start, end)
        if named is False:
            continue
        if (
            not named
            and not _has_number(s, start, end)
            and (
                not _bare_status(tokens)
                or _rewards(s, start, end)
                or _reward_before(doc, start)
            )
        ):
            continue
        if (
            not phrase_regex(THANKS_WORDS).search(s, start, match.start)
            and not _asks_survey(s, start, end)
            and not prefilter.survey_sentence(doc.text[start:end])
        ):
            found.append(match)
    return _best(found) if found else None


def _gainsaying_words(doc: _Doc) -> list[_KindMatch]:
    """Return the body's statuses that only gainsay a survey's pickup subject.

    The wordings of ``GAINSAYING_PHRASES`` and ``_TRIED_APART_RE``, minus
    hypothetical ones, as ``_kind_matches`` leaves them out.
    """
    s = doc.folded
    found = [
        _KindMatch(kind, match.start(), match.end())
        for kind, phrases in GAINSAYING_PHRASES.items()
        for match in phrase_regex(phrases).finditer(s)
    ]
    found += [
        _KindMatch(MailKind.ATTEMPTED, match.start(), match.end())
        for match in _TRIED_APART_RE.finditer(s)
    ]
    exclusions = {
        kind: [m.span() for m in phrase_regex(KIND_EXCLUSIONS[kind]).finditer(s)]
        for kind in GAINSAYING_PHRASES
        if kind in KIND_EXCLUSIONS
    }
    return [
        match
        for match in found
        if _match_ok(
            s,
            doc.text,
            match,
            exclusions.get(match.kind, []),
            doc.language,
            today=doc.sender_today,
        )
    ]


def _bare_status(tokens: list[str]) -> bool:
    """Return True when the words before a status give it no subject, or a pronoun.

    As before a wait (``_bare_tokens``), and past or perfect auxiliaries
    with a numeric date: "It was returned to the sender", "È stato spedito
    il 25 novembre", "Sie wurde am 25.11. versandt".
    """
    return _bare_tokens(tokens) or all(
        token in STATUS_LEAD_WORDS or token.isdigit() for token in tokens
    )


def _kept_line(doc: _Doc) -> _KindMatch | None:
    """Return the word of this parcel's last day to collect, read as a wait.

    What counts is told in ``_kept_until``.
    """
    # Imported here: the prefilter imports the parsers, this module too.
    from .. import prefilter

    s = doc.folded
    for word in phrase_regex(DEADLINE_WORDS).finditer(s):
        index = doc.line_index(word.start())
        line_start = doc.line(index)[0]
        if not _sentence_line(doc, index) or phrase_regex(NEXT_TIME_PHRASES).search(
            s, line_start, word.start()
        ):
            continue
        start, end = _clause(s, doc.text, word.start(), word.end(), doc.language)
        text = doc.text[start:end]
        day = find_collect_by(text, doc.date, doc.tz, doc.language)
        wait = _KindMatch(MailKind.READY_FOR_PICKUP, word.start(), word.end())
        if (
            day is not None
            and day > doc.today
            and _collects_it(doc, start, end)
            and _match_ok(s, doc.text, wait, [], doc.language)
            and not _waited(doc, wait)
            and not phrase_regex(THANKS_WORDS).search(s, start, word.start())
            and not _asks_survey(s, start, end)
            and not prefilter.survey_sentence(text)
        ):
            return wait
    return None


def _collects_it(doc: _Doc, start: int, end: int) -> bool:
    """Return True when a clause gives this parcel to collect.

    It names this parcel ("Ihr Paket"), its number, or a pronoun standing
    for it as the object of a collect verb or the subject of a wait
    ("Collect it", "Retirez-le", "Recógelo", "Sie liegt … bereit"), but
    not in an idiom ("Collect it all", "Es liegt an Ihnen"). A point's name
    isn't enough, though it holds a parcel's noun ("Relais Colis"): a survey
    may name one ("Rate your pickup at the UPS Access Point by 5 December").
    A clause about a discount, a voucher, a gift or another parcel never
    counts, nor a pronoun that follows a sentence about a voucher, a gift
    or points ("Votre bon d'achat vous attend. Retirez-le …").
    """
    s = doc.folded
    named = _names_parcel(s, start, end, places=True)
    if named is not None:
        return named
    if _rewards(s, start, end):
        return False
    if _has_number(s, start, end):
        return True
    if _reward_before(doc, start):
        return False
    idioms = phrase_regex(COLLECT_IT_IDIOMS)
    for match in phrase_regex(COLLECT_IT).finditer(s, start, end):
        after = _TOKEN_RE.search(s, match.end(), end)
        if after is None or not idioms.match(s, after.start(), end):
            return True
    return False


def _asks_survey(s: str, start: int, end: int) -> bool:
    """Return True when the clause ``s[start:end]`` asks for feedback or a rating.

    French "notez" and "noter" ask for none when they mean "note" ("Notez
    que vous pouvez le retirer …", "Veuillez noter qu'il …").
    """
    for match in phrase_regex(SURVEY_ASKS).finditer(s, start, end):
        if match.group(0) in NOTE_WORDS:
            after = _TOKEN_RE.search(s, match.end(), end)
            if after is not None and (
                ":" in s[match.end() : after.start()]
                or after.group(0).split("'")[0] in NOTE_THAT_WORDS
            ):
                continue
        return True
    return False


_NOT_ALNUM_RE = re.compile(r"[^0-9A-Z]")


def _compact(value: str) -> str:
    """Return ``value`` in capitals, without spaces or punctuation."""
    return _NOT_ALNUM_RE.sub("", value.upper())


_LETTER_RE = re.compile(r"[A-Z]")
_DIGIT_RE = re.compile(r"[0-9]")


def _shape(number: str) -> str:
    """Return a compacted number's format: its letters as A, digits as 9.

    A UPS number keeps only "1Z" and its length, since its shipper's part
    mixes letters and digits.
    """
    if number.startswith("1Z"):
        return f"1Z{len(number)}"
    return _DIGIT_RE.sub("9", _LETTER_RE.sub("A", number))


def _with_line(doc: _Doc, decision: _Decision, body: list[_KindMatch]) -> _Decision:
    """Point a subject decision at the first body line with the same kind."""
    for match in body:
        if match.kind is decision.kind:
            decision.line = doc.line_index(match.start)
            break
    return decision


# --- Tracking numbers --------------------------------------------------------


@dataclass(slots=True)
class _Number:
    number: str
    carrier: str
    source: str


_NUMBER_TOKEN_RE = re.compile(r"[0-9A-Za-z]+(?:[/\-.][0-9A-Za-z]+)*")
_GROUP_RE = re.compile(r"[ \u00a0]([0-9A-Z]{1,6})(?![0-9A-Za-z])")
_FIRST_GROUP_RE = re.compile(r"[0-9A-Z]{1,8}")
# The "_1" that ends Paack's order IDs, where a token stops.
_ID_SUFFIX_RE = re.compile(r"_\d{1,2}(?![0-9A-Za-z_])")
_DATE_LIKE_RE = re.compile(r"\d{1,4}[./-]\d{1,2}(?:[./-]\d{1,4})?")
_UNSUBSCRIBE_WORDS = (
    "unsubscribe",
    "optout",
    "opt-out",
    "newsletter",
    "preference",
    "privacy",
    "baja",
    "abmelden",
    "desinscri",
    "desabonn",
    "disiscri",
    "afmeld",
    "cancelar-subscricao",
)


def _clean_number(raw: str, spec: CarrierSpec) -> str:
    number = normalize_tracking_number(raw)
    return number.replace("/", "") if spec.strip_slash else number


def _carrier_for(number: str, spec: CarrierSpec, carrier: str) -> str | None:
    """Return the carrier a number is valid for, preferring ``carrier``."""
    if not number:
        return None
    if validate_tracking_number(number, carrier) and (
        carrier != spec.carrier or spec.validator is None or spec.validator(number)
    ):
        return carrier
    detected = detect_carrier(number)
    if detected and validate_tracking_number(number, detected):
        return detected
    return None


def _number_in_window(
    doc: _Doc,
    spec: CarrierSpec,
    carrier: str,
    start: int,
    end: int,
    shape: re.Pattern[str] | None = None,
) -> _Number | None:
    """Return the number a label gives; also one in ``shape``, its own label's."""
    gap_words = phrase_regex(NUMBER_GAP_WORDS)
    text = doc.text
    skip_until = -1
    for token in _NUMBER_TOKEN_RE.finditer(text, start, end):
        if gap_words.search(doc.folded, start, token.start()):
            return None
        value = token.group(0)
        if token.start() < skip_until:
            continue
        if token.start() and text[token.start() - 1] == "+":
            # A phone number such as "+351 210 000 000": skip all its groups.
            skip_until = token.end()
            while group := _GROUP_RE.match(text, skip_until):
                skip_until = group.end()
            continue
        if _DATE_LIKE_RE.fullmatch(value):
            continue
        variants = [value]
        suffix = _ID_SUFFIX_RE.match(text, token.end())
        if suffix and PAACK_ID_RE.fullmatch(value + suffix.group(0)):
            variants.append(value + suffix.group(0))
        elif _FIRST_GROUP_RE.fullmatch(value):
            pos = token.end()
            for _ in range(6):
                group = _GROUP_RE.match(text, pos)
                if not group or group.end() > end + 24:
                    break
                variants.append(variants[-1] + group.group(1))
                pos = group.end()
        for variant in reversed(variants):
            number = _clean_number(variant, spec)
            if found := _carrier_for(number, spec, carrier):
                return _Number(number, found, "label")
            if shape is not None and shape.fullmatch(number):
                return _Number(number, carrier, "label")
    return None


def _label_windows(doc: _Doc, regex: re.Pattern[str]) -> Iterator[tuple[str, int, int]]:
    """Yield each label and where its value is: the rest of its line, at most
    60 characters, or the next line when nothing follows it."""
    for label in regex.finditer(doc.folded):
        end = label.end()
        if re.match(r"-[a-z]", doc.folded[end : end + 2]):
            continue
        index = doc.line_index(end)
        line_end = doc.line(index)[1]
        window_end = min(line_end, end + 60)
        start = end
        if not _ALNUM3_RE.search(doc.text, start, window_end):
            following = doc.next_line(index)
            if following is None:
                continue
            start, line_end = doc.line(following)
            window_end = min(line_end, start + 60)
        yield label.group(0), start, window_end


def _stem_in(doc: _Doc, spec: CarrierSpec, start: int, end: int) -> str | None:
    """Return the carrier's reference that a label's value is, as written.

    Paack's stem alone ("Wx4Hn8Tz3"), not its whole ID ("Wx4Hn8Tz3_1"):
    the shipment's reference, never a tracking number (#55).
    """
    if spec.reference is None:
        return None
    token = _NUMBER_TOKEN_RE.search(doc.text, start, end)
    if token is None:
        return None
    value = token.group(0)
    if (
        spec.reference.fullmatch(value)
        and id_shaped(value)
        and doc.text[token.end() : token.end() + 1] != "_"
    ):
        return value
    return None


def _label_numbers(doc: _Doc, spec: CarrierSpec, carrier: str) -> list[_Number]:
    shapes = dict(spec.label_formats)
    regex = phrase_regex((*NUMBER_LABELS, *spec.labels, *shapes))
    found: list[_Number] = []
    for label, start, window_end in _label_windows(doc, regex):
        if _stem_in(doc, spec, start, window_end):
            continue
        shape = shapes.get(" ".join(label.split()))
        if number := _number_in_window(doc, spec, carrier, start, window_end, shape):
            found.append(number)
    return found


def _subject_numbers(doc: _Doc, spec: CarrierSpec, carrier: str) -> list[_Number]:
    """Return the number the subject gives in the carrier's subject shape."""
    if spec.subject_number is None:
        return []
    found = spec.subject_number.search(doc.fsubject)
    if found is None:
        return []
    number = _clean_number(found.group("number"), spec)
    if result := _carrier_for(number, spec, carrier):
        return [_Number(number, result, "subject")]
    return []


def _strong_numbers(doc: _Doc, spec: CarrierSpec, carrier: str) -> list[_Number]:
    found: list[_Number] = []
    for regex in spec.strong:
        for match in regex.finditer(doc.text):
            number = _clean_number(match.group(0), spec)
            if result := _carrier_for(number, spec, carrier):
                found.append(_Number(number, result, "strong"))
    for match in find_tracking_numbers(doc.text, carrier):
        number = _clean_number(match.number, spec)
        if result := _carrier_for(number, spec, carrier):
            found.append(
                _Number(number, result, "strong" if match.validated else "text")
            )
    return found


_PUBLIC_SUFFIX_RE = re.compile(r"[a-z]{2,3}|(?:co|com|org)\.[a-z]{2}")


def _host_ok(host: str, hosts: tuple[str, ...]) -> bool:
    """Tell whether a host is one of ``hosts`` or a subdomain of one.

    ``"name.*"`` stands for the name under any country or generic TLD.
    """
    labels = host.split(".")
    for wanted in hosts:
        if wanted.endswith(".*"):
            name = wanted[:-2]
            if any(
                label == name and _PUBLIC_SUFFIX_RE.fullmatch(".".join(labels[i + 1 :]))
                for i, label in enumerate(labels[:-1])
            ):
                return True
        elif host == wanted or host.endswith("." + wanted):
            return True
    return False


def _link_numbers(
    message: MailMessage, spec: CarrierSpec, carrier: str
) -> list[_Number]:
    found: list[_Number] = []
    params = frozenset(spec.link_params)
    skip_words = [w for w in _UNSUBSCRIBE_WORDS if w not in spec.link_words_ok]
    for link in message.links[:MAX_LINKS]:
        url = link.url
        if len(url) > 4096:
            continue
        try:
            parts = urlsplit(url)
            host = (parts.hostname or "").lower()
        except ValueError:
            continue
        lowered = url.lower()
        if not _host_ok(host, spec.link_hosts) or any(
            word in lowered for word in skip_words
        ):
            continue
        candidates = [match.number for match in numbers_from_url(url)]
        fragment_query = parts.fragment.partition("?")[2] or parts.fragment
        for query in (parts.query, fragment_query):
            for key, value in parse_qsl(query):
                if key.strip().lower() in params:
                    candidates.extend(re.split(r"[,;|+\s]+", value))
        for candidate in candidates:
            number = _clean_number(candidate, spec)
            if len(number) <= 40 and (result := _carrier_for(number, spec, carrier)):
                found.append(_Number(number, result, "link"))
    return found


def _numbers(
    doc: _Doc, message: MailMessage, spec: CarrierSpec, carrier: str
) -> list[_Number]:
    """Return the e-mail's tracking numbers, each once, best sources first."""
    found = _label_numbers(doc, spec, carrier)
    strong = _strong_numbers(doc, spec, carrier)
    found += [n for n in strong if n.source == "strong"]
    if not found:
        found = [n for n in strong if n.source == "text"]
    if not found:
        found = _link_numbers(message, spec, carrier)
    unique: dict[str, _Number] = {}
    for number in found:
        unique.setdefault(number.number, number)
    return list(unique.values())


# --- Delivery dates ------------------------------------------------------------


def _skip_eta_line(folded_line: str) -> bool:
    return bool(
        phrase_regex(NOT_ETA_WORDS).search(folded_line)
        or phrase_regex(OPENING_HOURS_WORDS).search(folded_line)
    )


def _label_only(doc: _Doc, start: int, end: int) -> bool:
    return not doc.folded[start:end].strip(" :-.")


def _subject_matches(doc: _Doc, *, lead_ins: bool = False) -> list[_KindMatch]:
    """Return the status phrases of the e-mail's subject, on its own.

    With ``lead_ins``, also those after a lead-in with a condition's word
    (see ``_kind_matches``).
    """
    return _kind_matches(
        doc.fsubject,
        doc.subject,
        CarrierSpec("", ()),
        doc.language,
        subject=True,
        today=doc.sender_today,
        lead_ins=lead_ins,
        now=doc.sender_now,
    )


def _without_handovers(text: str, matches: list[_KindMatch]) -> str:
    """Blank the participles of ``text``'s hand-overs.

    A hand-over's day is when it was handed over, not one the parcel is
    expected on: "delivered to the GLS depot in Lisbon today at 14:32".
    """
    for match in matches:
        if match.handover:
            text = f"{text[: match.start]}{' ' * (match.end - match.start)}{text[match.end :]}"
    return text


def _onward_eta(doc: _Doc, match: _KindMatch) -> Eta | None:
    """Return the day a hand-over's next sentences give its delivery.

    "… was delivered to Portugal today at 14:32. CTT will deliver it on
    Monday."
    """
    s, text, lang = doc.folded, doc.text, doc.language
    end = _clause(s, text, match.start, match.end, lang)[1]
    for start, stop in _following_sentences(s, text, end, lang):
        if _will_deliver(s, start, stop) or _foretold(
            s, start, stop, lang, doc.sender_today
        ):
            eta = parse_eta(text[start:stop], doc.date, doc.tz, doc.language)
            if eta is not None:
                return eta
    return None


def _agent_participles(
    s: str, text: str, lang: str | None
) -> Iterator[tuple[_KindMatch, int, int]]:
    """Yield the participles followed by their agent, with their clauses.

    Not one asked, under a condition, negated or to come: "Delivered by our
    partner on Sunday", "Zugestellt durch unseren Partner am Dienstag".
    """
    excluded = [
        found.span()
        for found in phrase_regex(KIND_EXCLUSIONS[MailKind.DELIVERED]).finditer(s)
    ]
    for found in phrase_regex(AGENT_PARTICIPLES).finditer(s):
        start, end = found.span()
        if _DELIVERY_AGENT_RE.match(s, end) is None or any(
            low <= start and end <= high for low, high in excluded
        ):
            continue
        clause_start, clause_end = _clause(s, text, start, end, lang)
        tokens = _tokens_before(s, clause_start, start)
        if (
            (clause_end < len(s) and s[clause_end] == "?")
            or _conditional_regex().search(s, clause_start, start)
            or _negated(tokens)
            or _future(tokens)
        ):
            continue
        yield _KindMatch(MailKind.DELIVERED, start, end), clause_start, clause_end


def _participle_eta(doc: _Doc) -> Eta | None:
    """Return the day a participle with its agent gives a delivery to come.

    The words after the agent date it, further from the participle than
    ``find_eta`` reads, or after a participle it doesn't anchor on:
    "Delivered by our partner on Sunday", "Zugestellt durch unseren Partner
    am Dienstag", "Livré par GLS lundi" (see ``_expected_delivery``). A
    part of today gives today ("Delivered by DPD this morning"), and a
    weekday placed in a month or before a day none ("on the last Monday
    before Christmas", see ``_placed_weekday``). So does a participle
    without its agent, dated only by a weekday: "Delivered on Monday." (see
    ``_weekday_ahead``).
    """
    s, text, lang = doc.folded, doc.text, doc.language
    told = _subject_coming(doc)
    for match, clause_start, clause_end in _agent_participles(s, text, lang):
        if not _expected_delivery(
            s,
            text,
            match,
            clause_start,
            clause_end,
            lang,
            doc.sender_today,
            now=doc.sender_now,
            told=told,
        ):
            continue
        if _placed_weekday(s, match.end, clause_end):
            continue
        eta = parse_eta(text[match.end : clause_end], doc.date, doc.tz, lang)
        if eta is None and phrase_regex(THIS_PART_OF_DAY).search(
            s, match.end, clause_end
        ):
            eta = Eta(doc.today, doc.today)
        if eta is not None:
            return eta
    for match, clause_start, clause_end in _bare_participles(s, text, lang):
        if _weekday_ahead(
            s, text, match, clause_start, clause_end, lang, doc.sender_today
        ) and not _placed_weekday(s, match.end, clause_end):
            part = _PART_END_RE.search(s, match.end, clause_end)
            stop = clause_end if part is None else part.start()
            eta = parse_eta(text[match.end : stop], doc.date, doc.tz, lang)
            if eta is not None:
                return eta
    return None


def _bare_participles(
    s: str, text: str, lang: str | None
) -> Iterator[tuple[_KindMatch, int, int]]:
    """Yield the participles without their agent, with their clauses.

    Not one asked, under a condition, negated or to come, as for
    ``_agent_participles``: "Delivered on Monday.", "Zugestellt am Montag".
    """
    excluded = [
        found.span()
        for found in phrase_regex(KIND_EXCLUSIONS[MailKind.DELIVERED]).finditer(s)
    ]
    for found in phrase_regex(AGENT_PARTICIPLES).finditer(s):
        start, end = found.span()
        if _DELIVERY_AGENT_RE.match(s, end) is not None or any(
            low <= start and end <= high for low, high in excluded
        ):
            continue
        clause_start, clause_end = _clause(s, text, start, end, lang)
        tokens = _tokens_before(s, clause_start, start)
        if (
            (clause_end < len(s) and s[clause_end] == "?")
            or _conditional_regex().search(s, clause_start, start)
            or _negated(tokens)
            or _future(tokens)
        ):
            continue
        yield _KindMatch(MailKind.DELIVERED, start, end), clause_start, clause_end


def _anchor_eta(
    doc: _Doc, matches: list[_KindMatch], subject: list[_KindMatch]
) -> Eta | None:
    """Find a date after a delivery phrase or an ETA label.

    ``subject`` holds the subject's status phrases. A hand-over's isn't
    one: its day is when it was handed over, but its next sentences may
    give a day (see ``_onward_eta``).
    """
    # A status in a hand-over's own sentence tells the hand-over's day too:
    # "foi entregue no centro de distribuição local hoje às 14:32".
    handed = [
        _clause(doc.folded, doc.text, m.start, m.end, doc.language)
        for m in matches
        if m.handover
    ]
    anchors = [
        (m.start, m.end)
        for m in matches
        if m.kind in (MailKind.OUT_FOR_DELIVERY, MailKind.IN_TRANSIT, MailKind.DELAYED)
        and not m.handover
        and not any(start <= m.start < end for start, end in handed)
    ]
    anchors += [m.span() for m in phrase_regex(ETA_LABELS).finditer(doc.folded)]
    foreign = _foreign_sentences(doc, 0, len(doc.folded))
    anchors = [
        (start, end)
        for start, end in anchors
        if not any(a <= start < b for a, b in foreign)
    ]
    for start, end in sorted(anchors):
        index = doc.line_index(start)
        line_start, line_end = doc.line(index)
        if _skip_eta_line(doc.folded[line_start:line_end]):
            continue
        stop = _own_words_end(doc, end, line_end)
        eta = parse_eta(doc.text[start:stop], doc.date, doc.tz, doc.language)
        if eta is None and _label_only(doc, end, line_end):
            following = doc.next_line(index)
            if following is not None:
                next_start, next_end = doc.line(following)
                if not _skip_eta_line(doc.folded[next_start:next_end]):
                    eta = parse_eta(
                        doc.text[next_start:next_end], doc.date, doc.tz, doc.language
                    )
        if eta is not None:
            return eta
    for match in matches:
        if match.handover and (eta := _onward_eta(doc, match)) is not None:
            return eta
    for match in subject:
        if (
            match.kind in (MailKind.OUT_FOR_DELIVERY, MailKind.IN_TRANSIT)
            and not match.handover
        ):
            eta = parse_eta(doc.subject[match.start :], doc.date, doc.tz, doc.language)
            if eta is not None:
                return eta
    return None


# A later sentence on the same line, folded: its mark and the spaces after.
_LATER_SENTENCE_RE = re.compile(r"[.!?][^\S\n]+(?=\S)")
# "From" and its day opening a sentence, folded: it tells something of its
# own from that day ("A partir de mañana, nuestro horario de atención
# cambia").
_FROM_OPENING_RE = re.compile(
    r"(?:a partir d[eoa]s?|desde|from|starting(?: from| on)?|as of"
    r"|ab|des|a compter d[eu]|a partire d(?:a|al|alla)|da|dal|dalla|vanaf"
    r"|met ingang van)[^\S\n]+"
)
# How far after "from" its day is looked for.
_FROM_DAY_CHARS = 30
# A delivery said in a "from" sentence itself, folded: its day is the
# parcel's ("From tomorrow, it will be delivered to your address", "Ab
# morgen 10 Uhr wird sie zugestellt", "A partir de mañana lo recibirás",
# "Dès demain, il arrivera chez vous", "Vanaf morgen komt het bij je aan").
# Delivered, or to be, arriving or received; not a noun, as "delivery",
# "entregas", "Zustellung" or "arrival" in "From tomorrow, our delivery
# hours change".
_FROM_DELIVERY_RE = re.compile(
    r"(?<![a-z0-9])(?:deliver(?:s|ed)?|entregues?|entregad[oa]s?|entregar\w*"
    r"|zugestellt|zustellen|geliefert|ausgeliefert|liefern|livree?s?|livrer\w*"
    r"|consegnat[oaie]|consegner\w*|bezorgd|bezorgen|geleverd|leveren"
    r"|arrives?|arriving|arriver\w*|arriva|arrivano|cheg(?:a|am|ara|arao)"
    r"|lleg(?:a|an|ara|aran)|ankomm\w*|aankom\w*|arriveert"
    r"|komm(?:t|en)[^\S\n]+(?:\S+[^\S\n]+){0,4}?an(?=[^\S\n]*(?:[.!,;]|$))"
    r"|kom(?:t|en)[^\S\n]+(?:\S+[^\S\n]+){0,4}?aan(?=[^\S\n]*(?:[.!,;]|$))"
    r"|(?:lo|la|le|o|a) (?:recib|receb|recev|ricev)\w*|receb\w*-l[ao]s?"
    r"|(?:receiv|recib|receb|recev|ricev|erhalt|ontvang)\w*[^\S\n]+(?:\S+"
    r"[^\S\n]+){0,2}?(?:parcels?|packages?|orders?|shipments?|encomendas?"
    r"|envios?|pedidos?|paquetes?|colis|commandes?|pacc(?:o|hi)|spedizion[ei]"
    r"|ordin[ei]|pakete?|sendung(?:en)?|bestellung(?:en)?|pakket(?:ten)?"
    r"|zending(?:en)?|bestelling(?:en)?)"
    r"|receive (?:it|them)|(?:sie|ihn|es) erhalten|(?:het|hem) ontvangen)"
    r"(?![a-z0-9])"
)


# Words that make a sentence about the carrier's service rather than the
# parcel, folded (#31): "too" or "also" with a weekday, the weekend or a
# place parcels go to ("From tomorrow, we deliver on Saturdays too", "Ab
# morgen wird auch samstags zugestellt", "A partir de mañana, puedes recibir
# tus pedidos también en Lockers"), and weekdays said as a habit ("los
# sábados", "samstags", "aos sábados").
_ALSO_WORDS_RE = re.compile(
    r"(?<![a-z0-9])(?:too|also|as well|tambem|tambien|auch|aussi|egalement|anche"
    r"|pure|ook)(?![a-z0-9])"
)
_SERVICE_DAYS_RE = re.compile(
    r"(?<![a-z0-9])(?:(?:mon|tues|wednes|thurs|fri|satur|sun)days?|weekends?"
    r"|(?:segunda|terca|quarta|quinta|sexta)-feiras?|sabados?|domingos?"
    r"|fins? de semana|lunes|martes|miercoles|jueves|viernes|fines? de semana"
    r"|(?:mon|diens|donners|frei|sams|sonn)tags?|mittwochs?|wochenenden?"
    r"|(?:lun|mar|mercre|jeu|vendre|same)dis?|dimanches?|week-ends?"
    r"|(?:lune|marte|mercole|giove|vener)di|sabat[oi]|domenic(?:a|he)"
    r"|fine settimana|(?:maan|dins|woens|donder|vrij|zater|zon)dag(?:en|s)?)"
    r"(?![a-z0-9])"
)
_SERVICE_PLACES_RE = re.compile(
    r"(?<![a-z0-9])(?:lockers?|depots?|pick-?up (?:points?|shops?|stores?)"
    r"|parcel ?shops?|service points?|post offices?|cacifos?"
    r"|pontos? (?:de recolha|pickup)|taquillas?|puntos? de recogida|packstation(?:en)?"
    r"|paketshops?|filialen?|points? relais|consignes?|bureaux? de poste"
    r"|punti? di ritiro|fermopoint|pakketautomaten?|afhaalpunten?|servicepunten?)"
    r"(?![a-z0-9])"
)
_HABIT_DAYS_RE = re.compile(
    r"(?<![a-z0-9])(?:on (?:satur|sun)days|on weekends|at weekends"
    r"|aos? (?:sabados?|domingos?)|aos? fins? de semana|los (?:sabados|domingos)"
    r"|los fines de semana|samstags|sonntags|am wochenende|les (?:samedis|dimanches)"
    r"|le week-?end|il sabato|la domenica|nel fine settimana|'s (?:zater|zon)dags"
    r"|op (?:zater|zon)dagen|in het weekend)(?![a-z0-9])"
)
# Parcels in general in a sentence that opens with "from" and its day,
# folded: "From tomorrow, parcels arrive at our new Exemplo depot", "A
# partir de amanhã, as encomendas chegam ao novo centro", "Dès demain, vous
# pourrez recevoir vos colis en point relais". French "colis" is plural only
# after a plural word.
_PARCELS_IN_GENERAL_RE = re.compile(
    r"(?<![a-z0-9])(?:parcels|packages|orders|shipments|deliveries|encomendas"
    r"|entregas|envios|pedidos|paquetes|pakete|packchen|sendungen|lieferungen"
    r"|zustellungen|bestellungen|(?:les|vos|des|nos|tes) colis|livraisons"
    r"|commandes|envois|pacchi|spedizioni|consegne|ordini|pakketten|pakjes"
    r"|zendingen|bestellingen|leveringen|bezorgingen)(?![a-z0-9])"
)
# Words before parcels that make them the e-mail's own, folded: a count
# ("Your 2 parcels", "Both parcels", "As duas encomendas").
_COUNT_WORDS = frozenset(
    {
        "both",
        "two",
        "three",
        "ambas",
        "ambos",
        "duas",
        "dois",
        "tres",
        "dos",
        "beide",
        "zwei",
        "drei",
        "deux",
        "trois",
        "entrambi",
        "entrambe",
        "due",
        "tre",
        "allebei",
        "twee",
        "drie",
    }
)


# Who gives the service as a sentence's subject, folded: the carrier ("we
# deliver", "our deliveries", "entregamos", "wir liefern", "nous livrons",
# "consegniamo", "wij bezorgen"), or nobody, as an impersonal passive says
# ("Ab morgen wird auch samstags zugestellt", "Vanaf morgen wordt er ook op
# zaterdag bezorgd"). Parcels in general count too (``_general_parcels``).
_SERVICE_SUBJECT_RE = re.compile(
    r"(?<![a-z0-9'])(?:we|we'll|we're|our|entregamos|entregaremos|distribuimos"
    r"|(?:passamos|comecamos|voltamos|continuamos|pasamos|empezamos|comenzamos"
    r"|volvemos|seguimos) a|vamos|nossas?|nossos?|repartimos|repartiremos"
    r"|nuestr[oa]s|wir|unsere?n?|es wird"
    r"|wird (?:auch|ab|jetzt|nun|zusatzlich|ebenfalls|dann|kunftig)|nous"
    r"|nos (?:livraisons|livreurs|points relais|casiers)|on livre|consegniamo"
    r"|consegneremo|(?:iniziamo|cominciamo|passiamo|continuiamo) a|nostr[aeio]|wij"
    r"|onze (?:bezorgers|bezorging|bezorgingen"
    r"|chauffeurs|pakketpunten|dienst)|wordt er|er wordt)(?![a-z0-9'])"
)
# This parcel as a sentence's subject, or a verb whose subject it is,
# folded: "it will also arrive on Saturday", "chega no sábado", "llegará el
# lunes", "Sie wird auch am Samstag zugestellt". Then the sentence is the
# parcel's, whatever else it says of the service.
_PARCEL_SUBJECT_RE = re.compile(
    r"(?<![a-z0-9'])(?:it (?:will|arrives|gets|comes|should)|it'll"
    r"|it(?:'s| is) (?:arriving|coming|due|expected|scheduled|being)"
    r"|(?:your|this) (?:parcel|package|order|shipment)"
    r"|(?:sua|seu|tua|teu) (?:encomenda|objeto|envio|remessa)"
    r"|chega|chegara|vai chegar|sera entregue|sera distribuid[ao]"
    r"|(?:tu|su) (?:envio|pedido|paquete)|llega|llegara|va a llegar"
    r"|sera entregad[oa]|sera repartid[oa]"
    r"|sie wird|wird sie|er wird|wird er|sie kommt|kommt sie"
    r"|(?:ihre?|deine?) (?:sendung|paket|bestellung|lieferung)|das paket|die sendung"
    r"|(?:il|elle) (?:sera livree?|arrive|arrivera)|(?:votre|ton) (?:colis|envoi"
    r"|commande)"
    r"|(?:tua|tuo|sua|suo) (?:spedizione|pacco|ordine)|arriva|arrivera"
    r"|sara consegnat[oa]"
    r"|(?:je|jouw|uw|het) (?:pakket|zending|bestelling)|(?:het|hij) (?:wordt|komt"
    r"|zal)|(?:wordt|komt) (?:het|hij))(?![a-z0-9'])"
)


def _general_parcels(s: str, start: int, end: int) -> bool:
    """Return True when ``s[start:end]`` speaks of parcels in general.

    Not counted: "Your 2 parcels", "Both parcels", "As duas encomendas".
    """
    for found in _PARCELS_IN_GENERAL_RE.finditer(s, start, end):
        before = _TOKEN_RE.findall(s, max(start, found.start() - 30), found.start())
        if not any(word in _COUNT_WORDS or word.isdigit() for word in before[-2:]):
            return True
    return False


def _service(s: str, start: int, end: int, *, parcels: bool = False) -> bool:
    """Return True when ``s[start:end]`` speaks of the service, not the parcel.

    Its subject gives the service, the parcel isn't one, and it says "too"
    or "also" with a weekday, the weekend or a place parcels go to, or a
    habitual weekday ("From tomorrow, we deliver on Saturdays too", "Our
    deliveries will be made from tomorrow on Saturdays too"). With
    ``parcels``, also parcels in general, unless counted ("From tomorrow,
    parcels arrive at our new Exemplo depot"). Not "It will also arrive on
    Saturday, 12 December" or "Também entregamos ao sábado: chega no
    sábado, 12 de dezembro", which date the parcel.
    """
    if _PARCEL_SUBJECT_RE.search(s, start, end):
        return False
    general = _general_parcels(s, start, end)
    if parcels and general:
        return True
    if not general and not _SERVICE_SUBJECT_RE.search(s, start, end):
        return False
    return bool(
        _HABIT_DAYS_RE.search(s, start, end)
        or (
            _ALSO_WORDS_RE.search(s, start, end)
            and (
                _SERVICE_DAYS_RE.search(s, start, end)
                or _SERVICE_PLACES_RE.search(s, start, end)
            )
        )
    )


def _foreign(doc: _Doc, begin: int, stop: int, line_end: int) -> bool:
    """Return True when the sentence ``doc.folded[begin:stop]`` dates no parcel.

    A sentence that opens with "from" and a day ("Tu envío está en camino. A
    partir de mañana, nuestro horario de atención cambia."), unless it tells
    the delivery itself ("Your parcel is on its way. From tomorrow, it will
    be delivered to your address."), not of parcels in general ("From
    tomorrow, delivered parcels can be returned at any DPD Pickup shop.") or
    of the service ("From tomorrow, we deliver on Saturdays too."); any
    other sentence with a day that speaks of the service ("Our deliveries
    will be made from tomorrow on Saturdays too.").
    """
    s = doc.folded
    opening = _FROM_OPENING_RE.match(s, begin)
    if opening is not None:
        words = doc.text[opening.end() : min(line_end, opening.end() + _FROM_DAY_CHARS)]
        if parse_eta(words, doc.date, doc.tz, doc.language) is not None:
            if _service(s, begin, stop, parcels=True):
                return True
            general = [
                m.span() for m in _GENERAL_DELIVERED_RE.finditer(s, opening.end(), stop)
            ]
            return not any(
                not any(a <= verb.start() and verb.end() <= b for a, b in general)
                for verb in _FROM_DELIVERY_RE.finditer(s, opening.end(), stop)
            )
    return (
        _service(s, begin, stop)
        and parse_eta(doc.text[begin:stop], doc.date, doc.tz, doc.language) is not None
    )


def _foreign_sentences(doc: _Doc, start: int, end: int) -> list[tuple[int, int]]:
    """Return the later sentences in ``start``..``end`` that date no parcel.

    Each one after a sentence's mark on the same line: see ``_foreign``.
    """
    s = doc.folded
    spans: list[tuple[int, int]] = []
    for found in _LATER_SENTENCE_RE.finditer(s, start, end):
        begin = found.end()
        line_end = doc.line(doc.line_index(begin))[1]
        stop = _BOUNDARY_RE.search(s, begin, line_end)
        stop_at = stop.start() if stop else line_end
        if _foreign(doc, begin, stop_at, line_end):
            spans.append((found.start() + 1, stop_at))
    return spans


def _without_foreign(doc: _Doc, text: str) -> str:
    """Blank the sentences of ``text`` that date no parcel (``_foreign``)."""
    for begin, stop in _foreign_sentences(doc, 0, len(doc.folded)):
        text = f"{text[:begin]}{' ' * (stop - begin)}{text[stop:]}"
    return text


def _own_words_end(doc: _Doc, start: int, end: int) -> int:
    """Return where the words after a delivery phrase that may date it end.

    At ``end``, its line's end, or before a later sentence that dates no
    parcel (see ``_foreign``).
    """
    spans = _foreign_sentences(doc, start, end)
    return spans[0][0] if spans else end


def _window(doc: _Doc) -> tuple[time | None, time | None] | None:
    """Find a delivery time window after a window label."""
    for label in phrase_regex(WINDOW_LABELS).finditer(doc.folded):
        index = doc.line_index(label.start())
        line_start, line_end = doc.line(index)
        if _skip_eta_line(doc.folded[line_start:line_end]):
            continue
        window = parse_time_window(doc.text[label.start() : line_end])
        if window is None and _label_only(doc, label.end(), line_end):
            following = doc.next_line(index)
            if following is not None:
                next_start, next_end = doc.line(following)
                if not _skip_eta_line(doc.folded[next_start:next_end]):
                    window = parse_time_window(doc.text[next_start:next_end])
        if window is not None and (window[0] or window[1]):
            return window
    return None


def _deadline(doc: _Doc, start: int = 0, end: int | None = None) -> date | None:
    """Find the last day to collect a parcel ("até 24/11", "bis 24.11.").

    With ``start`` and ``end``, only a deadline's word between them counts.
    """
    latest = doc.today + timedelta(days=MAX_DEADLINE_DAYS)
    stop = len(doc.folded) if end is None else end
    for word in phrase_regex(DEADLINE_WORDS).finditer(doc.folded, start, stop):
        index = doc.line_index(word.start())
        line_end = doc.line(index)[1]
        eta = parse_eta(doc.text[word.end() : line_end], doc.date, doc.tz, doc.language)
        if eta is None and _label_only(doc, word.end(), line_end):
            following = doc.next_line(index)
            if following is not None:
                next_start, next_end = doc.line(following)
                eta = parse_eta(
                    doc.text[next_start:next_end], doc.date, doc.tz, doc.language
                )
        if eta is not None and doc.today <= eta.end <= latest:
            return eta.end
    return None


# A day written with spaced or other slashes, as a template may write it:
# "18 / 12 / 2026", or with a fraction or division slash.
_SLOT_DAY_SLASH_RE = re.compile(r"(?<=\d)[^\S\n]*[/\u2044\u2215\uff0f][^\S\n]*(?=\d)")
# How far from where a template's day starts it's read.
_SLOT_DAY_CHARS = 40


def _slot_eta(doc: _Doc, spec: CarrierSpec) -> Eta | None:
    """Return the day a carrier's template plans the delivery for.

    Read where the template's words put it (see ``CarrierSpec.eta_slots``),
    as GLS Portugal's countdown "Planeamos entregá-lo a 18/12/2026 na
    seguinte morada": the day alone, never a time window, as the times such
    an e-mail lists are its pickup points' opening hours ("De 09:00:00 a
    12:30:00 y de 14:00:00 a 18:00:00").
    """
    for regex in spec.eta_slots:
        for found in regex.finditer(doc.folded):
            start = found.start("day")
            end = min(doc.line(doc.line_index(start))[1], start + _SLOT_DAY_CHARS)
            snippet = _SLOT_DAY_SLASH_RE.sub("/", doc.text[start:end])
            eta = parse_eta(snippet, doc.date, doc.tz, doc.language)
            if eta is not None:
                return Eta(eta.start, eta.end)
    return None


def _eta_in_range(doc: _Doc, eta: Eta) -> bool:
    """Return whether an expected delivery is neither past nor too far off."""
    return doc.today <= eta.end and eta.start <= doc.today + timedelta(
        days=MAX_ETA_DAYS
    )


def _eta(
    doc: _Doc, spec: CarrierSpec, kind: MailKind, matches: list[_KindMatch]
) -> Eta | None:
    """Return the expected delivery (or, for pickups, the collection) days."""
    if kind in (MailKind.DELIVERED, MailKind.RETURN, MailKind.CANCELLED):
        return None
    if kind is MailKind.READY_FOR_PICKUP:
        return Eta(doc.today, _deadline(doc) or doc.today)
    # The day the carrier's template plans: no other date in the e-mail
    # takes its place.
    if (planned := _slot_eta(doc, spec)) is not None:
        return planned if _eta_in_range(doc, planned) else None
    subject = _subject_matches(doc)
    eta = (
        find_eta(
            _without_foreign(doc, _without_handovers(doc.text, matches)),
            doc.date,
            doc.tz,
            doc.language,
        )
        or find_eta(
            _without_handovers(doc.subject, subject), doc.date, doc.tz, doc.language
        )
        or _anchor_eta(doc, matches, subject)
        or _participle_eta(doc)
    )
    if (
        eta is not None
        and eta.start == eta.end
        and eta.window_start is None
        and eta.window_end is None
        and (window := _window(doc))
    ):
        eta = Eta(eta.start, eta.end, window[0], window[1])
    if eta is None and kind is MailKind.OUT_FOR_DELIVERY and (window := _window(doc)):
        eta = Eta(doc.today, doc.today, window[0], window[1])
    if eta is not None and not _eta_in_range(doc, eta):
        return None
    return eta


# --- Event time -----------------------------------------------------------------


def _month_alternation() -> str:
    names = sorted((m for m in MONTHS if len(m) >= 3), key=len, reverse=True)
    return "|".join(re.escape(name) for name in names)


_MONTH_ALT = _month_alternation()
_TODAY_ALT = _alternation(TODAY)
_YESTERDAY_ALT = _alternation(YESTERDAY)
_DAY_BEFORE_ALT = _alternation(DAY_BEFORE_YESTERDAY)
_G = _WORD_GAP
_EVENT_DATE_RE = re.compile(
    r"(?<![0-9a-z/.:])(?:"
    r"(?P<iy>20\d{2})-(?P<im>[01]?\d)-(?P<id>[0-3]?\d)"
    r"|(?P<d>[0-3]?\d)[./-](?P<m>[01]?\d)(?:[./-](?P<y>(?:20)?\d{2}))?\.?"
    rf"|(?P<nd>[0-3]?\d)(?:\.|o)?{_G}(?:de{_G})?(?P<nm>{_MONTH_ALT})\.?"
    rf"(?:,?{_G}(?:de{_G})?(?P<ny>20\d{{2}}))?"
    rf"|(?P<em>{_MONTH_ALT})\.?{_G}(?P<ed>[0-3]?\d)(?:st|nd|rd|th)?,?"
    rf"(?:{_G}(?P<ey>20\d{{2}}))?"
    rf"|(?P<today>{_TODAY_ALT})"
    rf"|(?P<before>{_DAY_BEFORE_ALT})"
    rf"|(?P<yesterday>{_YESTERDAY_ALT})"
    r")(?![0-9a-z])"
)
_CLAUSE_START_RE = re.compile(r"[^\S\n]*")
_TODAY_RE = re.compile(rf"(?<![0-9a-z])(?:{_TODAY_ALT})(?![0-9a-z])")
# A clock's day said right after it: "at 6:40 PM yesterday", "às 18:40 de
# ontem", "alle 18:40 di ieri".
_DAY_AFTER_CLOCK_RE = re.compile(
    r"[^\S\n]*(?:(?:uhr|uur|h)(?![a-z])[^\S\n]*)?,?[^\S\n]*"
    r"(?:(?:de|di)[^\S\n]+)?"
    rf"(?=(?:{_DAY_BEFORE_ALT}|{_YESTERDAY_ALT})(?![0-9a-z]))"
)
_EVENT_TIME_RE = re.compile(
    r"(?<![0-9:.,/])(?:"
    r"(?P<h>[01]?\d|2[0-3])(?::(?P<mi>[0-5]\d)(?::[0-5]\d)?"
    r"|h(?:(?P<hm>[0-5]\d)|(?![a-z]))"
    r"|\.(?P<dm>[0-5]\d)(?=[^\S\n]*(?:uhr|h|uur)(?![a-z])))"
    r"(?:[^\S\n]*(?P<ap>[ap])\.?[^\S\n]?m\.?(?![a-z]))?"
    r"|(?P<h2>1[0-2]|0?[1-9])[^\S\n]*(?P<ap2>[ap])\.?[^\S\n]?m\.?(?![a-z])"
    r")(?![0-9])"
)
_RANGE_AFTER_RE = re.compile(
    r"[^\S\n]*(?:-|~|to|till|until|a|as|ate|bis|and|e|y|et|und|tot|en|al|alle)"
    r"[^\S\n]*\d"
)
_TIME_PREFIX_WORDS = (
    rf"at|as|a|um|a{_G}las|a{_G}la|alle|alle{_G}ore|om|pelas|pela|vers|gegen|kl\.?|ore"
)
_TIME_PREFIX_RE = re.compile(rf"(?<![a-z])(?:{_TIME_PREFIX_WORDS}){_G}$")
# A part of the day said after "yesterday": "ontem à tarde", "gestern Abend".
_PART_OF_DAY = rf"[^\S\n]*(?:(?:{_alternation(PARTS_OF_DAY)})(?![a-z]))?[^\S\n]*"
_ABOUT_WORDS = (
    r"around|about|circa|ca\.?|etwa|ungefahr|rond|omstreeks|ongeveer"
    rf"|por{_G}volta{_G}das|cerca{_G}das|hacia{_G}las|sobre{_G}las"
    rf"|intorno{_G}alle|verso{_G}le"
)
# What may stand between "yesterday" and its clock: "ontem, pelas 18:40",
# "ayer por la tarde a las 18:40", "gisteren rond 18:40", "ontem ao fim do
# dia (18:40)".
_DAY_WORD_GAP_RE = re.compile(
    rf"{_PART_OF_DAY}[,(]?[^\S\n]*(?:(?:{_TIME_PREFIX_WORDS}){_G})?"
    rf"(?:(?:{_ABOUT_WORDS})(?![a-z]){_G})?"
)
# How far after "yesterday" its clock may start.
_DAY_WORD_REACH = 45


def _day_word_today(doc: _Doc, word: str) -> date:
    """Return the e-mail's day on the calendar that counts the day ``word``.

    A carrier's word counts in its language's zone, whatever language the
    rest of the e-mail is in: SEUR's "ayer" over a longer English footer is
    Madrid's. The sender address's country, when known, decides first.
    """
    if doc.domain_zone is None and (
        zone := _SENDER_ZONES.get(_DAY_WORD_LANGUAGES.get(" ".join(word.split()), ""))
    ):
        return doc.date.astimezone(zone).date()
    return doc.sender_today


def _event_date(doc: _Doc, match: re.Match[str]) -> date | None:
    groups = match.groupdict()
    if word := groups["today"]:
        return _day_word_today(doc, word)
    if word := groups["before"]:
        return _day_word_today(doc, word) - timedelta(days=2)
    if word := groups["yesterday"]:
        # In German and Dutch, "hier" means "here".
        if word == "hier" and doc.language != "fr":
            return None
        return _day_word_today(doc, word) - timedelta(days=1)
    if groups["iy"]:
        day, month, year = int(groups["id"]), int(groups["im"]), int(groups["iy"])
    elif groups["d"]:
        day, month = int(groups["d"]), int(groups["m"])
        year = int(groups["y"]) if groups["y"] else 0
    elif groups["nd"]:
        day, month = int(groups["nd"]), MONTHS[groups["nm"]]
        year = int(groups["ny"]) if groups["ny"] else 0
    else:
        day, month = int(groups["ed"]), MONTHS[groups["em"]]
        year = int(groups["ey"]) if groups["ey"] else 0
    if month > 12 >= day:
        day, month = month, day
    if 0 < year < 100:
        year += 2000
    try:
        if year:
            return date(year, month, day)
        found = date(doc.today.year, month, day)
        if found > doc.today + timedelta(days=1):
            found = date(doc.today.year - 1, month, day)
    except ValueError:
        return None
    return found


def _event_clock(match: re.Match[str]) -> time | None:
    groups = match.groupdict()
    if groups["h2"]:
        hour, minute, ampm = int(groups["h2"]), 0, groups["ap2"]
    else:
        hour = int(groups["h"])
        minute = int(groups["mi"] or groups["hm"] or groups["dm"] or 0)
        ampm = groups["ap"]
    if ampm:
        if hour > 12:
            return None
        hour = hour % 12 + (12 if ampm == "p" else 0)
    return time(hour, minute) if hour < 24 else None


def _not_event(doc: _Doc, start: int, end: int) -> bool:
    return bool(phrase_regex(NOT_EVENT_WORDS).search(doc.folded, max(0, start), end))


def _in_range(doc: _Doc, value: datetime) -> bool:
    return doc.date - MAX_EVENT_AGE <= value <= doc.date + EVENT_TOLERANCE


def _before_midnight(doc: _Doc, day: date, clock: time) -> datetime | None:
    """Return ``clock`` on Home Assistant's day, when the sender's is later.

    Sent just after the sender's midnight, a clock on its new day hasn't come
    yet: SEUR's "today at 12:47" at 00:20 in Madrid is the day before's.
    """
    if day <= doc.today:
        return None
    value = datetime.combine(doc.today, clock, tzinfo=doc.tz)
    return value if _in_range(doc, value) else None


def _time_after(
    doc: _Doc, pos: int, line_end: int, *, tight: bool = False
) -> time | None:
    """Return a time that follows ``pos`` closely on the same line.

    A time after another day, such as "yesterday, today at 14:00", is
    that day's. With ``tight``, only a part of the day, a comma or a
    preposition may come between: "ontem às 18:40", "gestern Abend um
    18:40", but not "shipped yesterday, delivered at 14:00".
    """
    reach = _DAY_WORD_REACH if tight else 25
    found = _EVENT_TIME_RE.search(doc.folded, pos, min(line_end, pos + reach))
    if found is None or any(c.isdigit() for c in doc.folded[pos : found.start()]):
        return None
    if tight and not _DAY_WORD_GAP_RE.fullmatch(doc.folded, pos, found.start()):
        return None
    if any(
        _event_date(doc, between) is not None
        for between in _EVENT_DATE_RE.finditer(doc.folded, pos, found.start())
    ):
        return None
    if _not_event(doc, pos, found.start()) or _RANGE_AFTER_RE.match(
        doc.folded, found.end()
    ):
        return None
    return _event_clock(found)


_Spans = list[tuple[int, int]]


def _within(spans: _Spans, pos: int) -> bool:
    return any(low <= pos < high for low, high in spans)


def _own_clauses(doc: _Doc, decision: _Decision, matches: list[_KindMatch]) -> _Spans:
    """Return the clauses of the matches that report the e-mail's kind."""
    return [
        _clause(doc.folded, doc.text, match.start, match.end, doc.language)
        for match in matches
        if match.kind is decision.kind
    ]


def _datetime_in_line(
    doc: _Doc, start: int, end: int, own: _Spans | None = None
) -> datetime | None:
    """Return a day and its clock said on the line ``start:end``.

    With ``own``, the clauses that report the e-mail's kind, "yesterday" and
    "the day before yesterday" count only inside them: "Tentámos ontem às
    18:40. O objeto foi entregue hoje" is today's delivery.
    """
    for found in _EVENT_DATE_RE.finditer(doc.folded, start, end):
        if _not_event(doc, max(start, found.start() - 30), found.start()):
            continue
        relative = bool(found["before"] or found["yesterday"])
        if relative and own is not None and not _within(own, found.start()):
            continue
        day = _event_date(doc, found)
        clock = _time_after(doc, found.end(), end, tight=relative)
        if day is None or clock is None:
            continue
        value = datetime.combine(day, clock, tzinfo=doc.tz)
        if _in_range(doc, value):
            return value
        if found["today"] and (earlier := _before_midnight(doc, day, clock)):
            return earlier
    return None


def _date_only_in_line(doc: _Doc, start: int, end: int) -> date | None:
    for found in _EVENT_DATE_RE.finditer(doc.folded, start, end):
        if not _not_event(doc, max(start, found.start() - 30), found.start()):
            return _event_date(doc, found)
    return None


def _clock_day(doc: _Doc, start: int, end: int, *, own: bool = True) -> date | None:
    """Return the day of a clock said without a date, at ``start:end``.

    Today, unless the clock's clause starts with yesterday or says it right
    after the clock, and doesn't say today: "Yesterday, your parcel was
    delivered at 18:40", "delivered at 6:40 PM yesterday". Days are the
    sender's, see ``_Doc.sender_today``. Unless ``own``, the clock is
    outside the clauses that report the e-mail's kind; when its clause says
    yesterday, it's another event's, and None is returned: "We tried
    yesterday at 18:40. Your package was delivered today."
    """
    low, high = _clause(doc.folded, doc.text, start, end, doc.language)
    if found := _TODAY_RE.search(doc.folded, low, high):
        return _day_word_today(doc, found[0])
    if not own and any(
        (found["before"] or found["yesterday"]) and _event_date(doc, found)
        for found in _EVENT_DATE_RE.finditer(doc.folded, low, high)
    ):
        return None
    places = [_CLAUSE_START_RE.match(doc.folded, low).end()]
    if after := _DAY_AFTER_CLOCK_RE.match(doc.folded, end, high):
        places.append(after.end())
    for pos in places:
        found = _EVENT_DATE_RE.match(doc.folded, pos, high)
        if (
            found
            and (found["before"] or found["yesterday"])
            and (day := _event_date(doc, found)) is not None
        ):
            return day
    return doc.sender_today


def _time_only_in_line(doc: _Doc, start: int, end: int, own: _Spans) -> datetime | None:
    window = parse_time_window(doc.text[start:end])
    if window is not None and window[0] and window[1]:
        return None
    for found in _EVENT_TIME_RE.finditer(doc.folded, start, end):
        if not _TIME_PREFIX_RE.search(
            doc.folded, max(start, found.start() - 12), found.start()
        ):
            continue
        if _not_event(doc, max(start, found.start() - 30), found.start()):
            continue
        if _RANGE_AFTER_RE.match(doc.folded, found.end()):
            continue
        clock = _event_clock(found)
        if clock is not None:
            day = _clock_day(
                doc, found.start(), found.end(), own=_within(own, found.start())
            )
            if day is None:
                continue
            value = datetime.combine(day, clock, tzinfo=doc.tz)
            if _in_range(doc, value):
                return value
            if earlier := _before_midnight(doc, day, clock):
                return earlier
    return None


def _kind_lines(doc: _Doc, decision: _Decision, matches: list[_KindMatch]) -> list[int]:
    """Return the decision's line, then the other lines with the same kind."""
    lines = [] if decision.line is None else [decision.line]
    for match in matches:
        index = doc.line_index(match.start)
        if match.kind is decision.kind and index not in lines:
            lines.append(index)
    return lines[:MAX_KIND_LINES]


def _event_time(
    doc: _Doc, kind: MailKind, lines: list[int], own: _Spans
) -> datetime | None:
    """Return when the reported event happened, when the e-mail says so.

    ``lines`` are the lines that report the e-mail's kind, best first, and
    ``own`` the clauses that report it: an earlier day said elsewhere on
    those lines is another event's. A labelled line ("Data de entrega:")
    is the event's own.
    """
    nearby: list[int] = []
    for index in lines:
        for found in (index, doc.next_line(index)):
            if found is not None and found not in nearby:
                nearby.append(found)
    labels = _line_label_regex(EVENT_LABELS)
    time_labels = _line_label_regex(TIME_LABELS)
    labelled = [
        index
        for index, start, end in doc.lines()
        if labels.match(doc.folded, start, end)
    ]
    for index in [*nearby, *labelled]:
        start, end = doc.line(index)
        if value := _datetime_in_line(
            doc, start, end, None if index in labelled else own
        ):
            return value
    for index in labelled:
        start, end = doc.line(index)
        day = _date_only_in_line(doc, start, end)
        if day is None:
            continue
        following = index
        for _ in range(2):
            following = doc.next_line(following)
            if following is None:
                break
            next_start, next_end = doc.line(following)
            label = time_labels.match(doc.folded, next_start, next_end)
            if not label:
                continue
            found = _EVENT_TIME_RE.search(doc.folded, label.end(), next_end)
            clock = _event_clock(found) if found else None
            if clock is not None:
                value = datetime.combine(day, clock, tzinfo=doc.tz)
                if _in_range(doc, value):
                    return value
    if kind in _EVENT_KINDS:
        for index in lines:
            start, end = doc.line(index)
            if value := _time_only_in_line(doc, start, end, own):
                return value
    return None


# A weekday before a day, maybe abbreviated: "Friday, 4 November", "Mo.,
# 30.11.", "Montag, den 30. November".
_WEEKDAY_BEFORE_DAY = (
    rf"(?:(?:{_alternation(WEEKDAYS)}|{_alternation(WEEKDAY_ABBREVIATIONS)})"
    rf"\.?,?{_G})?(?:den{_G})?"
)
# What may stand between a delivery's phrase and the day said after it: "foi
# entregue a 4 de novembro", "was delivered on Friday, 4 November".
_DAY_AFTER_PHRASE_RE = re.compile(
    rf"[^\S\n]*,?[^\S\n]*(?:(?:no{_G}dia|a|em|na|no|el|on|le|il|am|op){_G})?"
    rf"{_WEEKDAY_BEFORE_DAY}"
)
_PART_OF_DAY_RE = re.compile(_PART_OF_DAY)
# How far before a delivery's phrase its day may start: "am 4. November ".
_DAY_BEFORE_PHRASE_CHARS = 40
# What says that the day before a delivery's phrase is its day, as German
# and Dutch put it: "am 4. November zugestellt", "am Mo., 30.11.
# zugestellt", "op ma. 30 nov. bezorgd". Not "A encomenda de 2 de novembro
# foi entregue": that's the order's day.
_ON_DAY_RE = re.compile(rf"(?<![0-9a-z])(?:am|op){_G}{_WEEKDAY_BEFORE_DAY}\Z")


def _event_day(doc: _Doc, lines: list[int], matches: list[_KindMatch]) -> date | None:
    """Return the earlier day a delivery happened, when said without a time.

    The day must touch a delivery's phrase: right after it ("foi entregue a
    4 de novembro", "was delivered yesterday"), right before it, as German
    and Dutch say it ("am 4. November zugestellt", "is gisteren bezorgd"),
    or open its clause ("Gestern wurde Ihr Paket zugestellt"). ``lines`` are
    the lines that report the delivery, best first. Only a day before the
    e-mail's, on the sender's calendar, and no older than ``MAX_EVENT_AGE``,
    counts: a delivery on the day of the e-mail keeps the e-mail's time.
    """
    oldest = doc.sender_today - timedelta(days=MAX_EVENT_AGE.days)
    for index in lines:
        start, end = doc.line(index)
        for match in matches:
            if match.kind is not MailKind.DELIVERED or not start <= match.start < end:
                continue
            for day in _days_by_phrase(doc, match, start, end):
                if day is not None and oldest <= day < doc.sender_today:
                    return day
    return None


def _days_by_phrase(
    doc: _Doc, match: _KindMatch, start: int, end: int
) -> Iterator[date | None]:
    """Yield the days said next to a phrase on the line ``start:end``."""
    gap = _DAY_AFTER_PHRASE_RE.match(doc.folded, match.end, end)
    if gap and (found := _EVENT_DATE_RE.match(doc.folded, gap.end(), end)):
        yield _event_date(doc, found)
    # Before the phrase, a capital after the day starts another sentence:
    # "Bestellt am 2. November. Zugestellt". A part of the day may follow
    # the day: "wurde gestern Abend zugestellt", "is op 23 november 's
    # avonds bezorgd".
    if doc.text[match.start : match.start + 1].islower():
        low = max(start, match.start - _DAY_BEFORE_PHRASE_CHARS)
        before = list(_EVENT_DATE_RE.finditer(doc.folded, low, match.start))
        if (
            before
            and _PART_OF_DAY_RE.fullmatch(
                doc.folded, (last := before[-1]).end(), match.start
            )
            and (
                last["yesterday"]
                or last["before"]
                or _ON_DAY_RE.search(doc.folded, low, last.start())
            )
            and not _not_event(doc, max(start, last.start() - 30), last.start())
        ):
            yield _event_date(doc, last)
    yield _clock_day(doc, match.start, match.end)


# --- Pickup point and code --------------------------------------------------------

_POINT_WORD_RE = re.compile(
    r"[ ]*(?:[A-Z0-9\u00c0-\u00de][\w'&.\-/\u00ae\u2122]*"
    r"|(?:de|do|da|dos|das|del|la|las|los|el|y|e|und|am|an|der|die|di|du|des"
    r"|van|het|of|the)(?![\w])|[,\-\u00b7|][ ]*(?=[A-Z0-9\u00c0-\u00de]))"
)
_CONNECTOR_END_RE = re.compile(
    r"(?:[ ,\-\u00b7|]+|[ ]+(?:de|do|da|dos|das|del|la|las|los|el|y|e|und|am|an"
    r"|der|die|di|du|des|van|het|of|the))+$"
)
_POINT_PREP_RE = re.compile(
    rf"(?<![a-z])(?:na|no|em|at|en|el|in{_G}der|in{_G}die|im|in|au|al|bij|presso"
    rf"|nella|nel|alla|op|para|to|a)"
    rf"{_G}(?:(?:the|la|le|el|de|het|der|die|o|a|uma|um|une|un|your|sua|seu|tu|su)"
    rf"{_G})?$"
)

_ROW_GAP_RE = re.compile(r"[ ]*(?:[:\-][ ]*)?")
# The shop a pickup network's point is, before its name: "tienda Pickup".
_STORE_WORDS = frozenset({"tienda", "loja"})
_NAME_ABBREVIATIONS = frozenset(POINT_ABBREVIATIONS)
_COMPANY_SUFFIXES = frozenset(COMPANY_INITIALS)
_UNIT_WORDS = frozenset(POINT_UNIT_WORDS)
_INITIALS_RE = re.compile(r"(?:[^\W\d_]\.)*[^\W\d_]")


def _ends_sentence(word: str, previous: str = "") -> bool:
    """Tell whether a point's word ends its sentence with a full stop.

    A number or a word before a full stop ends it, as in "Cacifo CTT Sol." A
    name goes on after an initial, as in "J. Silva" or "C.C. Colombo", and
    after an abbreviation such as "Av." or "Sta.", but a company's "S.A."
    ends it, and so does a letter after the ``previous`` word naming a part
    of a building, as in "Bloco B." (see ``_unit_letter``).
    """
    word = word.strip()
    if not word.endswith("."):
        return False
    stem = fold_text(word[:-1])
    if stem[-1:].isdigit():
        return True
    if _INITIALS_RE.fullmatch(stem):
        return stem in _COMPANY_SUFFIXES or _unit_letter(word, previous)
    return stem not in _NAME_ABBREVIATIONS


def _unit_letter(word: str, previous: str) -> bool:
    """Tell whether ``word`` is a letter naming a part of a building, as "B."."""
    stem = fold_text(word.strip()[:-1])
    return (
        len(stem) == 1
        and stem.isalpha()
        and fold_text(previous.strip(" ,")) in _UNIT_WORDS
    )


def _name_follows(doc: _Doc, pos: int, end: int) -> bool:
    """Tell whether a point's name goes on at ``pos``, after a building's letter.

    It does when a name's words without digits follow, up to a full stop or
    the line's end, as in "Papelaria Torre A. Silva." Another sentence stops
    it, as in "Bloco B. Levante-o até…", and so does a number, as in "Bloco
    B. PIN 4829."
    """
    previous = ""
    while (word := _POINT_WORD_RE.match(doc.text, pos, end)) and word.end() > pos:
        if any(char.isdigit() for char in word.group()):
            return False
        pos = word.end()
        if _ends_sentence(word.group(), previous):
            return True
        previous = word.group()
    return not doc.text[pos:end].strip()


def _clean_point(value: str) -> str | None:
    value = re.sub(r"\s+", " ", strip_codes(value) or "").strip(" :-,.;")
    value = _CONNECTOR_END_RE.sub("", value).strip(" :-,.;")
    if len(re.findall(r"[^\W\d_]", value)) < 3:
        return None
    return value[:MAX_POINT_CHARS]


def _address_line(doc: _Doc, index: int) -> str | None:
    following = doc.next_line(index)
    if following is None:
        return None
    start, end = doc.line(following)
    # A table row reads "Address Rua Exemplo 1, ..." once flattened to text.
    if label := _line_label_regex(ADDRESS_LABELS).match(doc.folded, start, end):
        start = label.end()
    line = doc.text[start:end].strip()
    folded = doc.folded[start:end]
    if (
        len(line) > 80
        or not re.search(r"\d|,", line)
        or len(line.split()) > 10
        or re.match(r"[^:]{1,25}:", line)
        or phrase_regex(
            (*DEADLINE_WORDS, *OPENING_HOURS_WORDS, *PICKUP_CODE_LABELS)
        ).search(folded)
        or _ALNUM3_RE.search(line) is None
    ):
        return None
    return line


def _with_address(doc: _Doc, index: int, value: str | None) -> str | None:
    if value is None:
        return None
    if address := _address_line(doc, index):
        value = f"{value}, {address}"
    return value[:MAX_POINT_CHARS]


def _point_words(doc: _Doc, start: int, end: int) -> str:
    pos = start
    previous = ""
    while pos < end:
        word = _POINT_WORD_RE.match(doc.text, pos, end)
        if not word or word.end() == pos:
            break
        pos = word.end()
        if _ends_sentence(word.group(), previous) and not (
            _unit_letter(word.group(), previous) and _name_follows(doc, pos, end)
        ):
            break
        previous = word.group()
    # "at GLS ParcelShop Sol PIN 4829 until…": the name stops at its code.
    return cut_at_code(doc.text[start:pos])


def _short_value(doc: _Doc, start: int, end: int) -> bool:
    """Tell whether a line part reads like a name or address, not a sentence."""
    value = doc.text[start:end].strip()
    return len(value) <= 80 and len(value.split()) <= 12 and not value.endswith(".")


def _pickup_point(doc: _Doc, kind: MailKind, carrier: str | None = None) -> str | None:
    """Return the pickup point named after a label or in a pickup sentence."""
    if kind is MailKind.DELIVERED:
        return None
    labels = _line_label_regex(PICKUP_POINT_LABELS)
    for index, start, end in doc.lines():
        label = labels.match(doc.folded, start, end)
        if not label:
            continue
        if _label_only(doc, label.end(), end):
            following = doc.next_line(index)
            if following is None:
                continue
            next_start, next_end = doc.line(following)
            if _short_value(doc, next_start, next_end):
                value = _clean_point(doc.text[next_start:next_end])
                return _with_address(doc, following, value)
        elif _short_value(doc, label.end(), end):
            return _with_address(doc, index, _clean_point(doc.text[label.end() : end]))
    if kind not in (MailKind.READY_FOR_PICKUP, MailKind.ATTEMPTED):
        return None
    names = phrase_regex(PICKUP_NAME_LABELS)
    for index, start, end in doc.lines():
        offset = len(doc.folded[start:end]) - len(doc.folded[start:end].lstrip(" -*>"))
        name = names.match(doc.folded, start + offset, end)
        if not name or not _short_value(doc, start, end):
            continue
        if _label_only(doc, name.end(), end):
            following = doc.next_line(index)
            if following is not None:
                next_start, next_end = doc.line(following)
                if _short_value(doc, next_start, next_end):
                    value = _clean_point(
                        f"{doc.text[name.start() : name.end()]} "
                        f"{doc.text[next_start:next_end]}"
                    )
                    return _with_address(doc, following, value)
            continue
        # A row label repeated by its value: "Packstation Packstation 123".
        rest = _ROW_GAP_RE.match(doc.folded, name.end(), end)
        if rest and names.match(doc.folded, rest.end(), end):
            start = rest.end()
        return _with_address(doc, index, _clean_point(doc.text[start:end]))
    for name in names.finditer(doc.folded):
        before = doc.folded[max(0, name.start() - 30) : name.start()]
        if not _POINT_PREP_RE.search(before):
            continue
        index = doc.line_index(name.start())
        line_end = doc.line(index)[1]
        if doc.folded[name.end() : line_end].strip() == ":":
            # "en la tienda Pickup:" names the point on the next line, when
            # the notice is about a parcel (#53).
            following = doc.next_line(index)
            if following is not None and _gives_parcel(
                f"{doc.subject}\n{doc.text}", doc.language, carrier, doc.sender_now
            ):
                next_start, next_end = doc.line(following)
                if _short_value(doc, next_start, next_end) and (
                    value := _clean_point(doc.text[next_start:next_end])
                ):
                    return value
            continue
        words = _point_words(doc, name.end(), line_end)
        start = name.start()
        # "en la tienda Pickup Estanco Sol" names "Pickup Estanco Sol" (#50).
        label = name.group(0).split()
        if label[0] in _STORE_WORDS and label[-1] == "pickup":
            start = name.end() - len("pickup")
        if value := _clean_point(doc.text[start : name.end()] + words):
            return value
    return _partner_point(doc)


def _partner_point(doc: _Doc) -> str | None:
    """Return the name of a partner who keeps the parcel for the user to collect.

    "an unseren Partner Kiosk Sonne zugestellt. Sie können sie dort bis zum
    22.12. abholen" gives "Kiosk Sonne", "delivered to our partner
    Papelaria Sol. Collect it by 22 December" "Papelaria Sol" (see
    ``_waits_with_partner``).
    """
    s, text, lang = doc.folded, doc.text, doc.language
    for found in phrase_regex(HANDOVER_PARTNER_WORDS).finditer(s):
        name = _partner_name(s, text, found.end())
        if name is None:
            continue
        clause_end = _clause(s, text, *name, lang)[1]
        if collected_from_partner(s, name[1], clause_end) or _collect_day_after(
            s, text, lang, name[1], clause_end, doc.sender_today, doc.sender_now
        ):
            return _clean_point(text[name[0] : name[1]])
    return None


# Kinds whose e-mails may give a locker or counter code with a bare label.
_LOCKER_KINDS = frozenset({MailKind.READY_FOR_PICKUP, MailKind.ATTEMPTED})


def _without_codes(doc: _Doc, locker: bool) -> _Doc:
    """Return ``doc`` with the values written as a code blanked out.

    Tracking and order numbers are read from it, so a PIN is never one.
    """
    text = mask_codes(doc.text, locker=locker)
    if text == doc.text:
        return doc
    return replace(doc, text=text, folded=fold_text(text))


def _code(doc: _Doc, exclude: list[str], locker: bool) -> str | None:
    """Return the delivery PIN or pickup code; never one of ``exclude``."""
    return find_code(doc.text, exclude=exclude, locker=locker) or find_code(
        doc.subject, exclude=exclude, locker=locker
    )


# --- Merchant and order numbers -------------------------------------------------------

# "Tu envío 0628174547 de Druni": a tracking number may sit before "de", or
# the shop's reference: "O seu pedido PT-458213 de …", "#100234",
# "ORD-2026-4521".
_NUMBER_SLOT = (
    rf"(?:{_G}(?:n\.?o\.?{_G})?#?"
    rf"(?:[0-9][0-9a-z/\-]{{5,30}}|[a-z]{{1,4}}-?[0-9][0-9a-z/\-]{{3,30}}))?"
)
# "O seu envio da loja Decathlon": the shop is Decathlon. A capitalised
# noun is the shop's name's: "de Loja Exemplo Online" (``_merchant_phrase``).
_SHOP_SLOT = rf"(?:{_G}(?:(?:a|la){_G})?(?P<shop_noun>loja|tienda))?"
_MERCHANT_PHRASE_RE = re.compile(
    rf"(?<![a-z])(?:"
    rf"(?:(?:a{_G})?(?:sua|tua){_G})?encomenda{_NUMBER_SLOT}{_G}(?:de|da|do)"
    rf"|(?:o{_G})?(?:seu|teu){_G}(?:envio|pedido){_NUMBER_SLOT}{_G}(?:de|da|do)"
    rf"|(?:o{_G})?(?:seu|teu){_G}pedido{_G}a"
    rf"|(?:tu|su){_G}(?:pedido|paquete|envio|compra){_NUMBER_SLOT}{_G}(?:de|en)"
    rf"|your{_G}(?:parcel|package|order|shipment|delivery){_G}from"
    rf"|(?:ihr|ihre|dein|deine){_G}(?:paket|sendung|bestellung|lieferung){_G}(?:von|bei)"
    rf"|(?:votre|ton){_G}(?:colis|commande){_G}"
    rf"(?:de{_G}|d'|(?:passee{_G})?chez{_G}|aupres{_G}de{_G})"
    rf"|(?:il{_G}tuo|il{_G}suo){_G}(?:pacco|ordine){_G}(?:di|da)"
    rf"|(?:je|uw){_G}(?:pakket|bestelling|zending){_G}(?:van|bij)"
    # CTT: "O seu objeto RR…, enviado por Loja Exemplo, está em trânsito",
    # "Your item RR…, sent by Loja Exemplo, is in transit" (#50).
    rf"|(?<=,){_G}(?:enviad[oa]|sent){_G}(?:por|by)"
    rf"){_SHOP_SLOT}(?:{_G})?"
)
_SHOP_WORD = (
    r"(?:[A-Z0-9\u00c0-\u00de][\w'&.+\-]*|&|(?:de|del|la|y|e|und|and|of)"
    r"(?=[^\S\n]+[A-Z0-9\u00c0-\u00de]))"
)
_MERCHANT_WORD_RE = re.compile(rf"(?:[^\S\n]+|(?<=[^\S\n])|(?<=')|^){_SHOP_WORD}")
# After a shop's own noun, Portuguese connectors join its name too: "Loja do
# Gato", "Loja das Flores".
_NOUN_SHOP_WORD_RE = re.compile(
    r"(?:[^\S\n]+|(?<=[^\S\n])|(?<=')|^)"
    r"(?:[A-Z0-9\u00c0-\u00de][\w'&.+\-]*|&|(?:de|del|la|y|e|und|and|of|do|da|dos|das)"
    r"(?=[^\S\n]+[A-Z0-9\u00c0-\u00de]))"
)
_TRAILING_CONNECTORS_RE = re.compile(
    r"(?:[^\S\n]+(?:de|del|la|y|e|und|and|of|do|da|dos|das))+$"
)
# "Your Casa Exemplo order was delivered".
_YOUR_SHOP_ORDER_RE = re.compile(
    rf"(?<![A-Za-z])(?:[Yy]our|YOUR)[^\S\n]+"
    rf"(?P<shop>{_SHOP_WORD}(?:[^\S\n]+{_SHOP_WORD}){{0,4}}?)"
    r"[^\S\n]+(?:order|Order|ORDER)(?![A-Za-z])"
)
_MERCHANT_STOP = frozenset(
    {*NOT_MERCHANT_WORDS, *WEEKDAYS, *MONTHS, *TODAY, *TOMORROW, *CARRIER_WORDS}
)


def _valid_merchant(value: str, spec: CarrierSpec) -> str | None:
    value = re.sub(r"\s+", " ", value).strip(" :-,.;!?\"'()")
    folded = fold_text(value)
    if (
        not 2 <= len(value) <= 60
        or not (value[0].isupper() or value[0].isdigit())
        or len(value.split()) > 6
        or not re.search(r"[^\W\d_]", value)
        or "@" in value
        or "http" in folded
        or "www" in folded
        or folded in _MERCHANT_STOP
        or phrase_regex(spec.brands).search(folded)
        or phrase_regex(tuple(CARRIER_WORDS)).fullmatch(folded)
    ):
        return None
    return value


def _merchant_after(
    text: str, start: int, end: int, regex: re.Pattern[str] = _MERCHANT_WORD_RE
) -> str:
    pos, words = start, 0
    while pos < end and words < 5:
        word = regex.match(text, pos, end)
        if not word or word.end() == pos:
            break
        pos, words = word.end(), words + 1
        # "… de Casa Exemplo. Entre em contacto": the sentence ends there.
        if text[pos - 1] == "." and text[pos : pos + 1].isspace():
            break
    return text[start:pos]


def _merchant_phrase(
    doc: _Doc, spec: CarrierSpec, text: str, folded: str
) -> str | None:
    found: list[tuple[int, str]] = []
    for phrase in _MERCHANT_PHRASE_RE.finditer(folded):
        end = folded.find("\n", phrase.end())
        end = len(folded) if end < 0 else end
        noun = phrase.start("shop_noun")
        if noun >= 0 and text[noun].isupper():
            # "de Loja do Gato": the noun is the name's, whole or not at all.
            value = _merchant_after(
                text, noun, min(end, phrase.end() + 80), _NOUN_SHOP_WORD_RE
            )
            value = _TRAILING_CONNECTORS_RE.sub("", value.strip())
            if len(value.split()) < 2:
                continue
        else:
            value = _merchant_after(text, phrase.end(), min(end, phrase.end() + 80))
        found.append((phrase.start(), value))
    found += [(m.start(), m.group("shop")) for m in _YOUR_SHOP_ORDER_RE.finditer(text)]
    for _, value in sorted(found):
        if value := _valid_merchant(value, spec):
            return value
    return None


def _labelled_merchant(
    doc: _Doc, spec: CarrierSpec, labels: tuple[str, ...], strict: bool
) -> str | None:
    """Return the shop named after a label at the start of a line.

    A ``strict`` label needs a colon, a line of its own or nothing but the
    shop after it: "Pedido de" is also how a sentence starts. The shop's legal
    form isn't its name ("Remetente: LOJA EXEMPLO, LDA", #42).

    Only a shop (#42 round 1): never a street ("CALLE EJEMPLO 1", "28001
    MADRID"); after a ``strict`` label, never a name with an e-mail address,
    a forwarded e-mail's sender, nor the next line after it alone, unless
    the carrier names its shop there (``CarrierSpec.merchant_next_line``).
    After another label, a shop's address ends its name.
    """
    regex = _line_label_regex(labels)
    for index, start, end in doc.lines():
        label = regex.match(doc.folded, start, end)
        if not label:
            continue
        value_start, value_end = label.end(), end
        if _label_only(doc, value_start, value_end):
            following = (
                doc.next_line(index) if not strict or spec.merchant_next_line else None
            )
            if following is None:
                continue
            value_start, value_end = doc.line(following)
        elif strict and ":" not in label.group(0):
            # "Pedido de Casa Exemplo", not "Pedido de devolução em curso".
            rest = doc.text[value_start:value_end].strip(" .!;,")
            shop = _merchant_after(doc.text, value_start, value_end)
            if shop.strip(" .!;,") != rest:
                continue
        if address := [at for at, _ in doc.links if value_start <= at < value_end]:
            if strict:
                continue
            value_end = min(address)
        value = _SLOT_TAIL_RE.sub("", doc.text[value_start:value_end])
        if _is_street(value):
            continue
        if value := _valid_merchant(value[:60], spec):
            named = _LEGAL_FORM_RE.sub("", value).strip(" ,;:")
            return (
                named if named and not _LEGAL_FORM_ONLY_RE.fullmatch(named) else value
            )
    return None


# An address line: a street's word and a house number ("CALLE EJEMPLO 1",
# "Rua Exemplo, 12", "Musterstraße 5"), or a postcode ("28001 MADRID").
_STREET_WORD_RE = re.compile(
    r"^(?:c/|calle|avda|avenida|av|paseo|plaza|carrer|camino|carretera|ronda"
    r"|travesia|rua|r|estrada|largo|praca|alameda|urbanizacion|poligono|pol"
    r"|rue|boulevard|bd|chemin|via|viale|piazza|corso|vicolo|strasse|str"
    r"|street|st|road|rd|avenue|ave|lane|ln)\b\.?"
    r"|\w(?:strasse|str|weg|gasse|allee|platz|straat|laan|plein|steeg)\b",
    re.IGNORECASE,
)
_HOUSE_NUMBER_RE = re.compile(r"(?<![\w-])\d{1,4}[a-z]?(?![\w-])", re.IGNORECASE)


def _is_street(value: str) -> bool:
    """Return whether a labelled line is an address, not a shop."""
    folded = fold_text(value.strip())
    return bool(_POSTCODE_RE.search(value)) or (
        any(_STREET_WORD_RE.search(word) for word in folded.split()[:2])
        and bool(_HOUSE_NUMBER_RE.search(folded))
    )


# A company's legal form after its name: "TECNO-EXEMPLO, LDA", "Exemplo e
# Filhos, Lda.", "Ejemplo, S.L.". Alone, it names no shop ("de Lda.").
_LEGAL_FORMS = (
    r"(?:lda|limitada|unipessoal(?:[^\S\n]+lda)?|s\.?[^\S\n]?a|s\.?[^\S\n]?l"
    r"(?:\.?[^\S\n]?u)?|s\.?r\.?l|s\.?p\.?a|gmbh|b\.?v|sarl|sas)\.?"
)
_LEGAL_FORM_RE = re.compile(rf",?[^\S\n]+{_LEGAL_FORMS}$", re.IGNORECASE)
_LEGAL_FORM_ONLY_RE = re.compile(_LEGAL_FORMS, re.IGNORECASE)
# What an address or link after a template's shop leaves before it: "Loja
# Exemplo <vendas@loja-exemplo.pt>", "Loja Exemplo (www.loja-exemplo.pt)".
_SLOT_TAIL_RE = re.compile(
    r"[\s<(\[{\"'\u00ab\u2039\u201c\u201e\-\u2013\u2014|:,;/\u00b7\u2022]+$"
)
_SLOT_GAP_RE = re.compile(r"\s*")
# A lowercase shop noun before a template's shop: "de la tienda Ejemplo".
_SLOT_NOUN_RE = re.compile(r"(?:(?:a|la)[^\S\n]+)?(?:loja|tienda)[^\S\n]+")
_SLOT_SHOP_CHARS = 60
_POSTCODE_RE = re.compile(r"(?<!\d)(?:\d{4}-\d{3}|\d{5})(?!\d)")


def _slot_shop(doc: _Doc, spec: CarrierSpec) -> tuple[bool, str | None]:
    """Return whether a carrier's template names a shop, and the shop.

    The whole name between the template's words (see
    ``CarrierSpec.shop_slots``), connectors such as "do" or "dos" included
    ("Casa do Gato", "Mundo dos Brinquedos", "Pão de Açúcar"), without its
    legal form ("TECNO-EXEMPLO, LDA"), of 60 characters at most, with no
    link, e-mail address or postcode. An address or link after the name
    ends it, with the brackets before it ("Loja Exemplo
    <vendas@loja-exemplo.pt>"). A lowercase "loja" or "la tienda" before it
    isn't its ("de la tienda Ejemplo"); a shop noun or a legal form alone
    names none ("de Loja", "de Lda.").
    """
    matched = False
    sources = (
        (doc.fsubject, doc.subject, _blank_links(doc.subject)[1]),
        (doc.folded, doc.text, doc.links),
    )
    for folded, text, links in sources:
        for regex in spec.shop_slots:
            for found in regex.finditer(folded):
                matched = True
                start, end = found.span("shop")
                if noun := _SLOT_NOUN_RE.match(text, start, end):
                    start = noun.end()
                # A link blanked in the body can also sit in the gap after.
                gap_end = _SLOT_GAP_RE.match(text, end).end()
                cut = next((at for at, _ in links if start <= at < gap_end), None)
                value = (
                    text[start:end]
                    if cut is None
                    else _SLOT_TAIL_RE.sub("", text[start : min(cut, end)])
                )
                value = _LEGAL_FORM_RE.sub("", value.strip()).strip(" ,;:")
                lowered = fold_text(value)
                if (
                    0 < len(value) <= _SLOT_SHOP_CHARS
                    and (value[0].isupper() or value[0].isdigit())
                    and re.search(r"[^\W\d_]", value)
                    and not any(
                        mark in lowered for mark in ("http", "www.", "://", "@")
                    )
                    and not _POSTCODE_RE.search(value)
                    and not _LEGAL_FORM_ONLY_RE.fullmatch(value)
                    and lowered not in ("loja", "tienda")
                    and lowered not in _MERCHANT_STOP
                    and not phrase_regex(spec.brands).search(lowered)
                    and not phrase_regex(tuple(CARRIER_WORDS)).fullmatch(lowered)
                ):
                    return True, value
    return matched, None


def _phrase_shop(doc: _Doc, spec: CarrierSpec) -> str | None:
    """Return the shop a carrier's sentence names between its own words (see
    ``CarrierSpec.shop_phrases``): the first that is a shop's name."""
    for regex in spec.shop_phrases:
        for found in regex.finditer(doc.folded):
            start, end = found.span("shop")
            if value := _valid_merchant(doc.text[start:end], spec):
                return value
    return None


def _merchant(doc: _Doc, spec: CarrierSpec) -> str | None:
    """Return the shop that sent the parcel, when the e-mail names it."""
    if spec.shop_slots:
        matched, value = _slot_shop(doc, spec)
        if matched:
            return value
    if value := _merchant_phrase(doc, spec, doc.subject, doc.fsubject):
        return value
    if value := _labelled_merchant(doc, spec, MERCHANT_LABELS, strict=False):
        return value
    if spec.merchant_labels and (
        value := _labelled_merchant(doc, spec, spec.merchant_labels, strict=True)
    ):
        return value
    return (
        _phrase_shop(doc, spec)
        or _merchant_phrase(doc, spec, doc.text, doc.folded)
        or spec.default_merchant
    )


_ORDER_VALUE_RE = re.compile(
    r"[ ]*(?:[:#][ ]*)?"
    r"(?:(?:number|numero|nummer|num|nr|n\.o|no|n|id)(?![a-z])\.?[ ]*[:#.]?[ ]*)?"
    # Paack's order ID whole, so that its first part isn't taken for one.
    r"#?(?P<v>[0-9A-Za-z]{9}_\d{1,2}(?![0-9A-Za-z])"
    r"|[0-9A-Za-z][0-9A-Za-z\-/]{2,29})(?![0-9A-Za-z])"
)


_DATE_PARTS_RE = re.compile(r"(\d{1,4})[./-](\d{1,2})(?:[./-]\d{1,4})?")


def _order_like_date(value: str) -> bool:
    """Return True when an order label's value may be a date.

    A year and a month ("2026-12"), or a day and a month either way ("12.05",
    "31/12/2026"); not "4521-77", whose parts can't be a date's.
    """
    match = _DATE_PARTS_RE.fullmatch(value)
    if match is None:
        return False
    first, second = int(match.group(1)), int(match.group(2))
    if len(match.group(1)) > 2:
        return 1900 <= first <= 2099 and 1 <= second <= 12
    return 1 <= first <= 31 and 1 <= second <= 31 and min(first, second) <= 12


def _order_numbers(doc: _Doc, numbers: set[str]) -> tuple[str, ...]:
    """Return order numbers given after an order label."""
    found: list[str] = []
    for label in phrase_regex(ORDER_LABELS).finditer(doc.folded):
        match = _ORDER_VALUE_RE.match(doc.folded, label.end())
        if not match:
            continue
        value = doc.text[match.start("v") : match.end("v")]
        if (
            sum(c.isdigit() for c in value) >= 3
            and not _order_like_date(value)
            and normalize_tracking_number(value) not in numbers
            and value not in found
        ):
            found.append(value)
        if len(found) >= 3:
            break
    return tuple(found)


def _slot_orders(doc: _Doc, spec: CarrierSpec) -> list[str]:
    """Return the numbers a carrier's template gives as the parcel's order.

    In text order, as written, each once (see ``CarrierSpec.order_slots``).
    """
    found: list[str] = []
    for regex in spec.order_slots:
        for match in regex.finditer(doc.folded):
            value = doc.text[match.start("order") : match.end("order")]
            if value not in found:
                found.append(value)
    return found


def _references(doc: _Doc, spec: CarrierSpec) -> tuple[str, ...]:
    """Return the carrier's shipment references given after an order label.

    The label must name a number ("order number", not "order"), or a colon,
    "#" or a number word must come first, and the value must look like an
    ID, not a word: a digit, or a capital past its first letter. A number
    label's value is one too when it's the reference alone, as Paack's stem
    under its footer's "NUM. DO PEDIDO" (see ``_stem_in``, #55).
    """
    if spec.reference is None:
        return ()
    found: list[str] = []
    labels = phrase_regex((*NUMBER_LABELS, *spec.labels))
    for _label, start, end in _label_windows(doc, labels):
        if (value := _stem_in(doc, spec, start, end)) and value not in found:
            found.append(value)
    for label in phrase_regex(ORDER_LABELS).finditer(doc.folded):
        match = _ORDER_VALUE_RE.match(doc.folded, label.end())
        if not match:
            continue
        value = doc.text[match.start("v") : match.end("v")]
        named = (
            len(label.group().split()) > 1
            or label.group().endswith("nummer")
            or bool(doc.folded[label.end() : match.start("v")].strip())
        )
        if (
            named
            and spec.reference.fullmatch(value)
            and id_shaped(value)
            and doc.text[match.end("v") : match.end("v") + 1] != "_"
            and value not in found
        ):
            found.append(value)
    return tuple(found)


# --- Result ---------------------------------------------------------------------------


def _confidence(
    decision: _Decision,
    kind: MailKind,
    numbers: list[_Number],
    has_details: bool,
    has_date: bool,
    has_reference: bool = False,
) -> float | None:
    clear = decision.source in ("subject", "status")
    if has_reference or any(n.source != "link" for n in numbers):
        return CONFIDENCE_SUBJECT if clear else CONFIDENCE_BODY
    if numbers:
        return CONFIDENCE_LINK if kind not in WEAK_KINDS else CONFIDENCE_LINK_WEAK
    if clear and has_details and has_date:
        return CONFIDENCE_NO_NUMBER
    if has_date or has_details:
        return CONFIDENCE_PARTIAL if clear else CONFIDENCE_PARTIAL_BODY
    return None


def _weak_label_holds(
    doc: _Doc,
    decision: _Decision,
    spec: CarrierSpec,
    body: list[_KindMatch],
    eta: Eta,
) -> bool:
    """Return True when a carrier's status label keeps its weak kind for today.

    "Estado: Em trânsito" with "Data prevista de entrega" on the e-mail's
    own day is on its way, expected today. Only when nothing else in the
    e-mail says it's out for delivery: no time window today, and no phrase
    of it in the subject or the body, as a sentence ("…saiu hoje para
    entrega"), also after a lead-in with a condition's word ("In case you
    missed it: your parcel is out for delivery today"), or another status
    label (a history's newer "Out for delivery"), unless negated or only
    possible (see ``_stated``).
    A decisive headline, as Paack's "Informação recebida", isn't a status
    label. In doubt, out for delivery: a Live Activity that comes early is
    better than one missed.
    """
    if not decision.labelled:
        return False
    if eta.window_start is not None or eta.window_end is not None:
        return False
    if _says_out(doc, body):
        return False
    if _says_out(doc, _subject_matches(doc, lead_ins=True), subject=True):
        return False
    matches = _kind_matches(
        doc.folded,
        doc.text,
        spec,
        doc.language,
        today=doc.sender_today,
        lead_ins=True,
    )
    progress = _progress_lines(doc, matches)
    return not _says_out(
        doc, [m for m in matches if doc.line_index(m.start) not in progress]
    )


def _says_out(doc: _Doc, matches: list[_KindMatch], *, subject: bool = False) -> bool:
    """Return True when one of ``matches`` states it's out for delivery."""
    return any(
        match.kind is MailKind.OUT_FOR_DELIVERY
        and _stated(doc, match.start, match.end, subject=subject)
        for match in matches
    )


def _stated(doc: _Doc, start: int, end: int, *, subject: bool = False) -> bool:
    """Return True when the words at ``start:end`` aren't taken back before them.

    In the subject with ``subject``, else in the body. Not negated ("Your
    parcel is not out for delivery yet", "can't be", "Tu envío tampoco
    está hoy en reparto", a statement that opens with "none": "Nenhuma
    encomenda está hoje em distribuição") and not a possibility right
    before them ("Your parcel can be out for delivery today if you confirm
    your address"), unless it's to confirm them ("Good news, we can
    confirm: out for delivery today"). A lead-in's words don't count: "No
    worries: out for delivery today!", "You can relax: …" (see
    ``_statement_start``), unless they only deny or doubt it ("Not yet: out
    for delivery.", see ``_only_doubt``). Nor is a next step ("Next: Out for
    delivery"), a
    statement for another day than the e-mail's ("Out for delivery:
    tomorrow.", "Not today, but out for delivery tomorrow.", "Ihre Sendung
    geht erst nächste Woche in Zustellung", see ``_later_than_today``), or
    one whose today is taken back after it ("Out for delivery - not
    today").
    """
    s, text = (doc.fsubject, doc.subject) if subject else (doc.folded, doc.text)
    clause_start, clause_end = _clause(s, text, start, end, doc.language)
    own = _statement_start(s, clause_start, start)
    before = _tokens_before(s, own, start)[-3:]
    if _negated(before, doc.language) or not OUT_DENIAL_WORDS.isdisjoint(before):
        return False
    if _none_of_them(
        _tokens_before(s, _after_and(s, text, doc.language, own, start), start)
    ) or _only_doubt(_tokens_before(s, clause_start, own)):
        return False
    if any(
        token in POSSIBILITY_WORDS and CONFIRM_WORDS.isdisjoint(before[index + 1 :])
        for index, token in enumerate(before)
    ):
        return False
    line_start = s.rfind("\n", 0, start) + 1
    if _NEXT_STEP_RE.fullmatch(s, line_start, start):
        return False
    # "Out for delivery - not today": past the dash.
    tail = _NOT_TODAY_TAIL_RE.match(s, end, clause_end)
    if tail and phrase_regex(NOT_TODAY_PHRASES).match(s, tail.end()):
        return False
    return not _later_than_today(doc, s, text, own, start, end, clause_end)


# A label's colon or a dash before a statement's value: "Out for delivery:
# tomorrow", "Out for delivery - tomorrow". A comma ends the statement.
_LABEL_VALUE_RE = re.compile(r"[^\S\n]*(?:[:\u2013\u2014-][^\S\n]*)?")
_NOT_TODAY_TAIL_RE = re.compile(r"[^\S\n]*(?:[:,\u2013\u2014-][^\S\n]*)?")


# A next step's label right before a status: "Next: Out for delivery".
_NEXT_STEP_RE = re.compile(
    r"[^\S\n]*(?:"
    + "|".join(sorted(NEXT_STEP_LABELS, key=len, reverse=True))
    + r")[^\S\n]*:[^\S\n]*"
)


# A lead-in's words that only take back or doubt the statement after it:
# "Not yet: out for delivery.", "Noch nicht: in Zustellung.", "Talvez hoje:
# em distribuição.", "Maybe today, maybe tomorrow: out for delivery."
_DOUBT_WORDS = frozenset(
    {
        "maybe",
        "perhaps",
        "possibly",
        "talvez",
        "tal",
        "vez",
        "quizas",
        "quiza",
        "vielleicht",
        "eventuell",
        "peut",
        "etre",
        "forse",
        "misschien",
    }
)
_LEAD_IN_FILLERS = frozenset(
    {"yet", "still", "ainda", "todavia", "aun", "noch", "encore", "ancora", "nog"}
)


def _only_doubt(tokens: list[str]) -> bool:
    """Return True when a lead-in only denies or doubts the statement after it.

    Its words are negations or guesses, with "yet" and the days they're
    about: "Not yet: out for delivery.", "Ainda não: em distribuição.",
    "Noch nicht: in Zustellung.", "Vielleicht heute: in Zustellung.". "No
    worries: out for delivery today!" says more than that, and a negation
    of tomorrow alone affirms today: "Today, not tomorrow: …", "Hoy, no
    mañana: …".
    """
    if not tokens or not any(
        token in NEGATION_WORDS or token in _DOUBT_WORDS for token in tokens
    ):
        return False
    later = {word for phrase in _TOMORROW_WORDS for word in phrase.split()}
    if not any(token in _DOUBT_WORDS for token in tokens) and not later.isdisjoint(
        tokens
    ):
        # "Today, not tomorrow:", "Hoy, no mañana:": tomorrow is denied.
        return False
    days = {word for phrase in (*TODAY, *_TOMORROW_WORDS) for word in phrase.split()}
    return all(
        token in NEGATION_WORDS
        or token in _DOUBT_WORDS
        or token in _LEAD_IN_FILLERS
        or token in days
        for token in tokens
    )


# Words that open a part's own subject after an "and": "Nenhuma encomenda
# fica para trás e a sua está hoje em distribuição".
_SUBJECT_LEADS = frozenset(
    {
        "a",
        "o",
        "as",
        "os",
        "sua",
        "seu",
        "suas",
        "seus",
        "tua",
        "teu",
        "la",
        "el",
        "los",
        "las",
        "tu",
        "tus",
        "su",
        "sus",
        "il",
        "lo",
        "le",
        "i",
        "gli",
        "les",
        "votre",
        "vos",
        "ton",
        "ta",
        "the",
        "your",
        "my",
        "ihre",
        "ihr",
        "die",
        "der",
        "das",
        "je",
        "uw",
        "het",
    }
)


def _after_and(s: str, text: str, lang: str | None, start: int, end: int) -> int:
    """Return where the last part of ``s[start:end]`` with a subject of its own starts.

    After an "and" that opens a new subject: "Nenhuma encomenda fica para
    trás e a sua está hoje em distribuição" (see ``_none_of_them``). An
    "and" inside a subject ("Nenhuma das encomendas e devoluções…") doesn't
    part it.
    """
    ands = _AND_NL_RE if lang == "nl" else _AND_RE
    own = start
    for found in ands.finditer(text, start, end):
        following = _TOKEN_RE.search(s, found.end(), end)
        if following is not None and following.group(0) in _SUBJECT_LEADS:
            own = found.end()
    return own


def _none_of_them(tokens: list[str]) -> bool:
    """Return True when a statement opens with "none" of the parcels.

    "Nenhuma encomenda está hoje…", "Ninguno de tus envíos…", "No parcel is
    out for delivery today": the word for "none", then a parcel within a
    few words. "Keine Sorge, Ihre Sendung…" is no worry, not no parcel.
    """
    if not tokens or tokens[0] not in NONE_WORDS:
        return False
    for token in tokens[1:5]:
        if any(
            token == noun or token.startswith(noun[: max(4, len(noun) - 2)])
            for noun in PARCEL_NOUNS
        ):
            return True
        if token not in _NONE_OF_WORDS:
            return False
    return False


# What may come between "none" and the parcels: "of", articles and
# possessives ("none of your parcels", "ninguno de tus envíos", "nessuna
# delle tue spedizioni").
_NONE_OF_WORDS = frozenset(
    {
        "of",
        "your",
        "the",
        "das",
        "dos",
        "suas",
        "seus",
        "de",
        "tus",
        "los",
        "las",
        "vos",
        "des",
        "delle",
        "dei",
        "degli",
        "tue",
        "tuoi",
        "ihrer",
        "ihre",
        "van",
        "je",
        "uw",
    }
)


def _later_than_today(
    doc: _Doc, s: str, text: str, own: int, start: int, end: int, clause_end: int
) -> bool:
    """Return True when an out-for-delivery statement is for a day after the e-mail's.

    Its own words say so, with no today among them: tomorrow or a later day
    right before it ("Heute nicht - morgen in Zustellung", "Ihre Sendung
    geht erst nächste Woche in Zustellung"), or a later day after it, in its
    part of the sentence or as a label's value ("Out for delivery:
    tomorrow.", "Your parcel will be out for delivery on the 14th", "La
    spedizione andrà in consegna solo domani"). A past verb's day before it
    isn't its own: "The parcel you ordered on Monday is out for delivery",
    nor is what follows an "and": "Tu envío está en reparto y llegará a
    media mañana".
    """
    value = _LABEL_VALUE_RE.match(s, end, clause_end)
    after = value.end() if value else end
    part = _PART_END_RE.search(s, after, clause_end)
    part_end = clause_end if part is None else part.start()
    ands = _AND_NL_RE if doc.language == "nl" else _AND_RE
    if joined := ands.search(text, after, part_end):
        part_end = joined.start()
    if phrase_regex(TODAY).search(s, own, part_end):
        return False
    lead = max(own, start - 24)
    if _says_tomorrow(s, lead, start) or phrase_regex(LATER_DAY_PHRASES).search(
        s, lead, start
    ):
        return True
    if _says_tomorrow(s, after, part_end) or phrase_regex(LATER_DAY_PHRASES).search(
        s, after, part_end
    ):
        return True
    day = _DAY_OF_MONTH_RE.search(s, after, part_end)
    if day is not None and int(day.group(1)) != doc.today.day:
        return True
    eta = parse_eta(text[after:part_end], doc.date, doc.tz, doc.language)
    return eta is not None and eta.start > doc.today


# A day of the month without its month, as a statement's own day, folded:
# "on the 14th", "no dia 14", "el día 14", "am 14.", "le 14", "il 14",
# "op de 14e".
_DAY_OF_MONTH_RE = re.compile(
    r"(?<![a-z])(?:on the|no dia|el dia|am|le|il|op de)[^\S\n]+"
    r"([0-9]{1,2})(?:st|nd|rd|th|e|o|a|\.)?(?![0-9:./a-z])"
)


# Where a statement's own words start, folded: after a lead-in's comma,
# colon, semicolon, bracket or dash ("No worries: out for delivery today!").
_STATEMENT_START_RE = re.compile(r",(?![0-9])|:(?![0-9])|;|[()\[\]]|(?<!\S)-(?!\S)")


def _statement_start(s: str, clause_start: int, start: int) -> int:
    """Return where the statement whose words start at ``start`` starts.

    After a lead-in's mark ("No worries: out for delivery today!", "You can
    relax: …"), or after a lead-in about what the reader knows, also without
    a comma ("Caso ainda não saiba a sua encomenda saiu hoje para entrega").
    """
    own = clause_start
    for mark in _STATEMENT_START_RE.finditer(s, clause_start, start):
        own = mark.end()
    for found in _conditional_regex().finditer(s, clause_start, start):
        if (
            idiom := _NOT_CONDITION_RE.match(s, found.start())
        ) and idiom.end() <= start:
            own = max(own, idiom.end())
    return own


def _code_confidence(doc: _Doc, numbers: list[_Number]) -> float:
    """Return the confidence of an e-mail that only gives a code."""
    if any(n.source != "link" for n in numbers):
        return CONFIDENCE_SUBJECT if has_code_label(doc.subject) else CONFIDENCE_BODY
    return CONFIDENCE_LINK if numbers else CONFIDENCE_NO_NUMBER


def parse_with_spec(
    message: MailMessage,
    verdict: SenderVerdict,
    tz: tzinfo,
    spec: CarrierSpec,
    parser: str,
) -> ParseResult | None:
    """Read a carrier e-mail with ``spec``; None when it isn't about a parcel.

    ``parser`` is the parser id reported in the result. ``verdict`` is not
    needed to read the e-mail: the parcel engine decides from it whether the
    result may be applied. An e-mail whose only news is a delivery PIN or a
    pickup code for a parcel it identifies gets the kind ``CODE``.
    """
    doc = _document(message, tz)
    whole = f"{doc.fsubject}\n{doc.folded}"
    if spec.reject and phrase_regex(spec.reject).search(whole):
        return None
    head = f"{doc.fsubject}\n{doc.folded[:1500]}"
    carrier = spec.resolve(head) if spec.resolve else spec.carrier
    decision, matches = _decide_kind(doc, spec, carrier)
    locker = decision.kind in _LOCKER_KINDS
    plain = _without_codes(doc, locker)
    numbers = _numbers(plain, message, spec, carrier) or _subject_numbers(
        doc, spec, carrier
    )
    # The template's order is no tracking number while another number is
    # the e-mail's: GLS Portugal's "encomenda" beside "número de seguimento".
    slot_orders = _slot_orders(plain, spec)
    slot_keys = {normalize_tracking_number(value) for value in slot_orders}
    if any(n.number not in slot_keys for n in numbers):
        numbers = [n for n in numbers if n.number not in slot_keys]
    else:
        slot_orders = []
    number_set = {n.number for n in numbers}
    references = _references(plain, spec)
    orders = tuple(o for o in _order_numbers(plain, number_set) if o not in references)
    orders += tuple(o for o in slot_orders if o not in orders and o not in references)
    reference = references[0] if references else None
    pickup_code = _code(doc, [*number_set, *orders, *references], locker)
    only_code = decision.kind is None and bool(
        pickup_code and (numbers or orders or reference)
    )
    # Survey wording, often a footer's, only counts when no status was read.
    blocked = phrase_regex(MARKETING_WORDS).search(whole) is not None or (
        decision.kind is None and phrase_regex(SURVEY_WORDS).search(whole) is not None
    )
    if (
        blocked
        and not only_code
        and (not (numbers or reference) or decision.kind is None)
    ):
        return None
    notes: list[str] = []
    kind = decision.kind
    if only_code:
        kind = MailKind.CODE
    elif kind is None:
        if not numbers:
            return None
        kind = MailKind.IN_TRANSIT
        notes.append(NOTE_KIND_UNCLEAR)
    eta: Eta | None = None
    event_time: datetime | None = None
    pickup_point: str | None = None
    if kind is not MailKind.CODE:
        eta = _eta(doc, spec, kind, matches)
        # On its way and expected today is out for delivery, unless only the
        # carrier's status label says what it is ("Estado: Em trânsito").
        if (
            kind in WEAK_KINDS
            and eta is not None
            and eta.start == eta.end == doc.today
            and not _weak_label_holds(doc, decision, spec, matches, eta)
        ):
            kind = MailKind.OUT_FOR_DELIVERY
        event_time = _event_time(
            doc,
            kind,
            _kind_lines(doc, decision, matches),
            _own_clauses(doc, decision, matches),
        )
        pickup_point = _pickup_point(doc, kind, carrier)
    merchant = _merchant(doc, spec)
    if kind is MailKind.CODE:
        confidence: float | None = _code_confidence(doc, numbers)
    else:
        confidence = _confidence(
            decision,
            kind,
            numbers,
            has_details=bool(merchant or pickup_code),
            has_date=bool(eta or event_time),
            has_reference=reference is not None,
        )
    if confidence is None:
        return None
    # A delivery on an earlier day, said without its time ("foi entregue a 4
    # de novembro"), is dated to that day's start; the confidence above
    # stays as it was without it.
    timeless = False
    if (
        kind is MailKind.DELIVERED
        and event_time is None
        and (day := _event_day(doc, _kind_lines(doc, decision, matches), matches))
        is not None
    ):
        event_time = datetime.combine(day, time(0), tzinfo=doc.tz)
        timeless = True
    if NOTE_KIND_UNCLEAR in notes:
        confidence = min(confidence, CONFIDENCE_UNCLEAR)
    if decision.unclear:
        notes.append(NOTE_KINDS_DIFFER)
        confidence = min(confidence, CONFIDENCE_UNCLEAR)
    if kind is not MailKind.DELIVERED and _handover_doubted(doc):
        confidence = min(confidence, CONFIDENCE_UNCLEAR)
    customs: CustomsDue | None = None
    if kind is MailKind.CUSTOMS:
        customs = read_customs(
            message.text,
            message.subject,
            message.links[:MAX_LINKS],
            message.date,
            doc.tz,
            doc.language,
            carrier,
        )
        if customs is not None and customs.payment and carrier in NO_ONLINE_PAYMENT:
            # Only who sent it and the number count: accepted in Needs
            # review, it changes no status.
            notes.append(NOTE_PAYMENT_REQUEST)
            confidence = min(confidence, CONFIDENCE_UNCLEAR)
            customs = None
            kind = MailKind.UNKNOWN
            eta = event_time = None
            timeless = False
    if decision.numbers:
        numbers = [
            n for n in numbers if _compact(n.number) in decision.numbers
        ] or numbers
    brands = phrase_regex(spec.brands)
    if not (brands.search(whole) or brands.search(fold_text(message.sender_name))):
        confidence -= NO_BRAND_PENALTY
    if not numbers:
        notes.append("no_tracking_number")
    elif all(n.source == "link" for n in numbers):
        notes.append("number_from_link")
    shipments = [
        ParsedShipment(
            carrier=number.carrier,
            tracking_number=number.number,
            kind=kind,
            eta=eta,
            event_time=event_time,
            timeless=timeless,
            pickup_point=pickup_point,
            pickup_code=pickup_code,
            order_numbers=orders,
            tracking_url=tracking_url(number.carrier, number.number),
            reference=reference,
            customs=customs,
        )
        for number in numbers
    ] or [
        ParsedShipment(
            carrier=carrier,
            kind=kind,
            eta=eta,
            event_time=event_time,
            timeless=timeless,
            pickup_point=pickup_point,
            pickup_code=pickup_code,
            order_numbers=orders,
            reference=reference,
            customs=customs,
        )
    ]
    return ParseResult(
        parser=parser,
        kind=kind,
        merchant=merchant,
        order_numbers=orders,
        shipments=shipments,
        confidence=round(min(confidence, MAX_CONFIDENCE), 2),
        language=doc.language,
        notes=tuple(notes),
    )


def resolve_by_name(names: dict[str, str], default: str) -> Callable[[str], str]:
    """Return a resolver that maps the first carrier name found to its id.

    ``names`` maps folded names to carrier ids; the earliest name in the
    folded head of the e-mail wins, longer names first at the same place.
    """
    regex = phrase_regex(tuple(names))

    def resolve(head: str) -> str:
        found = regex.search(head)
        if found is None:
            return default
        return names.get(re.sub(r"\s+", " ", found.group(0)), default)

    return resolve
