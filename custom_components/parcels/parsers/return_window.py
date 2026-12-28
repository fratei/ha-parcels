"""How long a shop takes returns, read from its e-mails.

``find_return_window`` reads the 7 languages of the parsers:

- a last day: "Free returns until 30 December", "Pode devolver até
  30/12", "Rückgabe bis 30.12.2026", "Retour possible jusqu'au 30/12",
  "Reso gratuito entro il 30/12", "Restituisci: idoneo fino al 30/12",
  "Retourneren kan tot 30-12-2026", "can be returned until 30 December";
- or a number of days, counted from the delivery: "You have 30 days to
  return it", "30 dias para devolver", "30 Tage Rückgaberecht", "Retour
  sous 30 jours", "Reso entro 30 giorni", "30 dagen bedenktijd",
  "devolução no prazo de 30 dias", "devolución en un plazo de 30 días", or
  labelled: "Return period: 30 days", "Plazo de devolución: 30 días",
  "Rückgabefrist: 30 Tage", "Délai de retour : 30 jours". A number of days
  is never a last day (#47). Of several, the longest counts: the shop's
  own guarantee, not the legal minimum it also names.

A refund's or a pickup point's deadline isn't a return window ("Refunds
within 14 days", "returned to the sender if not collected by 30/12"), nor
is a parcel's return to its sender ("the courier will return it to the
sender by 20 December"), a returns label's validity ("Your return label
is valid until 20 December"), a duration ("Return shipping takes up to
10 days"), a pickup's ("If you don't pick it up within 7 days, we'll send
it back"), a refund of the money ("Devolvemos o valor em 14 dias") or a
delivery's deadline after the return word ("Free returns and delivery by
24 December"). Neither is a date before the e-mail's day or more than
``MAX_RETURN_DAYS`` after it, nor a number of days outside
``MIN_DAYS``..``MAX_DAYS``. Never raises.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, tzinfo
import logging
import re

from ..const import MailKind
from .base import MailMessage, ParseResult
from .eta import MAX_FIND_CHARS, located_date_expressions
from .lang import fold, fold_aligned

_LOGGER = logging.getLogger(__name__)

MAX_RETURN_DAYS = 120
MIN_DAYS = 7
MAX_DAYS = 365
# How far before a date its return words may stand, on its line.
BEFORE_CHARS = 80

# A return word, then within a few words what makes a last day of it.
_RETURN = (
    r"(?:return(?:s|ed|able)?|return it|send (?:it )?back|devol\w*|devolve-?\w*"
    r"|ruckgabe\w*|rucksend\w*|zurucksend\w*|zuruckgeb\w*|zuruck\w*"
    r"|retour\w*|retourner\w*|renvoy\w*|restitu\w*|reso|resi)"
)
_RETURN_BY_RE = re.compile(
    r"(?<![a-z])" + _RETURN + r"(?:\W+[\w'-]+){0,5}?\W+"
    r"(?:by|until|till|through|before|ate|hasta|antes de|bis|spatestens"
    r"|jusqu'?(?:au|a)?|avant(?: le)?|entro(?: il)?|fino (?:al|alle|a)|tot(?: en met)?"
    r"|uiterlijk"
    r"|deadline|prazo|plazo|frist|termijn|date limite|termine|closes|ends)"
    r"(?:\W+[\w'-]+){0,2}?\W*$"
)
# Other deadlines near a return word.
_NOT_RETURN_RE = re.compile(
    r"(?<![a-z])(?:refund\w*|reembols\w*|erstatt\w*|rembours\w*|rimbors\w*"
    r"|terugbetal\w*|returned to|devolvid[oa] ao|devuelto al|zuruckgesendet"
    r"|retourne a|restituito al|teruggestuurd|if not collected|se nao for levantad"
    r"|to (?:the )?sender|ao remetente|al remitente|an den absender"
    r"|a l\W?expediteur|al mittente|naar de afzender"
    r"|\w*(?:label|etiqueta|etikett|etiquette|etichetta)\w*(?:\W+[\w'-]+){0,4}?\W+"
    r"(?:valid|gultig|valable|geldig)\w*"
    r"|takes|taking|demora\w*|tarda\w*|dauer\w*|prend\w*|richied\w*|duur\w*"
    r"|pick(?:ed)? (?:it |them )?up|importe|dinero|dinheiro|montante|valor"
    r"|res[oa]\W+(?:disponibil\w*|not[oa]|possibil\w*)"
    r"|si no se recoge|nicht abgeholt|non retire|non ritirat|niet opgehaald"
    r"|collect|levant|recog|abhol|ritir|ophal|afhal"
    r"|process\w*|tratamos|procesa\w*|bearbeit\w*|traitons|elabor\w*|verwerk\w*)"
)
_DAYS = r"(\d{1,3})\s*-?\s*(?:days?|dias?|tage[ns]?|jours?|giorni|dagen)"
# A duration, which is never a last day: "14 dias", "in 30 days".
_DURATION_RE = re.compile(
    r"(?<![a-z])(?:days?|dias?|tage[ns]?|jours?|giorni|dagen|weeks?|semanas?"
    r"|wochen|semaines?|settimane|weken)(?![a-z])"
)
# A delivery or its shipping between a return word and its deadline: "Free
# returns and delivery by 24 December", "Rücksendung und Lieferung bis".
_SHIPPING_RE = re.compile(
    r"(?<![a-z])(?:deliver\w*|shipping|shipped|dispatch\w*|entrega\w*|envio\w*"
    r"|liefer\w*|zustell\w*|versand\w*|livraison\w*|livr\w*|consegn\w*|spedizion\w*"
    r"|levering\w*|bezorg\w*)"
)
_DAYS_RES = (
    # "30 days to return", "30 Tage Rückgaberecht", "30 dagen bedenktijd".
    re.compile(
        r"(?<![\d.,])"
        + _DAYS
        + r"(?:\W+[\w'-]+){0,3}?\W+(?:"
        + _RETURN
        + r"|bedenktijd|widerrufsrecht|rucktrittsrecht)"
    ),
    # "return it within 30 days", "Rückgabe innerhalb von 30 Tagen".
    re.compile(
        r"(?<![a-z])" + _RETURN + r"(?:\W+[\w'-]+){0,5}?\W+"
        r"(?:within|in|em|en|dentro de|durante|innerhalb(?: von)?|binnen|sous|entro"
        r"|nel giro di|up to|ate"
        r"|(?:no|num|en(?: un| el)?|dans(?: un| le)|nel|innerhalb(?: einer| der)"
        r"|binnen(?: een| de)|within a)\s+(?:prazo|plazo|delai|termine|frist"
        r"|termijn|period)\s+(?:de|di|du|von|van|of))\s+(?:de\s+)?" + _DAYS
    ),
    # A label: "Return period: 30 days", "Plazo de devolución: 30 días",
    # "Rückgabefrist: 30 Tage", "Délai de retour : 30 jours".
    re.compile(
        r"(?<![a-z])(?:(?:plazo|prazo|delai|termine|periodo|period|termijn)\s+"
        r"(?:de|di|du|da|del|van|for|of)\s+)?"
        + _RETURN
        + r"(?:\s+(?:period|window|policy))?\s*:\s*"
        + _DAYS
    ),
)


@dataclass(frozen=True, slots=True)
class ReturnWindow:
    """What an e-mail says of returns: a last day, or days from delivery."""

    until: date | None = None
    days: int | None = None


def find_return_window(
    text: str, reference: datetime, tz: tzinfo, lang: str | None = None
) -> ReturnWindow | None:
    """Return the return window an e-mail states, or None. Never raises."""
    try:
        return _find(text[:MAX_FIND_CHARS], reference, tz, lang)
    except Exception as exc:
        _LOGGER.debug("Return window check failed: %s", type(exc).__name__)
        return None


def _find(
    text: str, reference: datetime, tz: tzinfo, lang: str | None
) -> ReturnWindow | None:
    folded = fold_aligned(text)
    ref = reference.astimezone(tz).date()
    for found, start, end in located_date_expressions(text, reference, tz, lang):
        if not ref < found.end <= ref + timedelta(days=MAX_RETURN_DAYS):
            continue
        if _DURATION_RE.search(folded, start, end):
            # "no prazo de 14 dias" counts from the delivery, not the e-mail.
            continue
        line = folded[max(0, start - BEFORE_CHARS) : start].rsplit("\n", 1)[-1]
        sentence = re.split(r"[.!?;]\s", line)[-1]
        match = _RETURN_BY_RE.search(sentence)
        if (
            match is not None
            and not _NOT_RETURN_RE.search(sentence)
            and not _SHIPPING_RE.search(sentence, match.start())
        ):
            return ReturnWindow(until=found.end)
    plain = fold(text)
    found_days: list[int] = []
    for sentence in re.split(r"[.!?;\n]+", plain):
        if _NOT_RETURN_RE.search(sentence):
            continue
        for regex in _DAYS_RES:
            for match in regex.finditer(sentence):
                if _SHIPPING_RE.search(sentence, match.start(), match.end()):
                    continue
                if MIN_DAYS <= (days := int(match.group(1))) <= MAX_DAYS:
                    found_days.append(days)
    return ReturnWindow(days=max(found_days)) if found_days else None


# Kinds whose e-mails tell of a pickup point's deadline, not of returns.
_PICKUP_KINDS = frozenset({MailKind.READY_FOR_PICKUP, MailKind.ATTEMPTED})


def add_return_window(
    result: ParseResult, message: MailMessage, tz: tzinfo
) -> ParseResult:
    """Add the e-mail's return window to each shipment of a shop's result.

    A pickup notice's or a missed attempt's e-mail is left alone. Never
    raises.
    """
    if not result.is_parcel or not result.shipments:
        return result
    kinds = {shipment.kind or result.kind for shipment in result.shipments}
    if kinds & _PICKUP_KINDS:
        return result
    lang = result.language or message.language
    window = find_return_window(message.text, message.date, tz, lang)
    if window is None:
        return result
    return replace(
        result,
        shipments=[
            replace(shipment, return_by=window.until, return_days=window.days)
            for shipment in result.shipments
        ],
    )
