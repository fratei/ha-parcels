"""Parser for Zara's own e-mails.

Zara sends one template for an order's news, in the shopper's language: a
heading that repeats the subject, the order's number on the next line
("ENCOMENDA N.º …", "Order No. …"), the steps bought, sent and delivered,
the days the order is due ("Receberá o seu envio:"), the delivery method
("Envio normal ao domicílio") and its address, and each item's size and
price, never its name. It names no carrier and no tracking number.

A reading is certain, so applied by itself, when the subject and the
heading both give one of the template's kinds: received, payment pending or
bought (an order), sent (shipped), on its way (in transit), or delivered,
and the order's number follows the heading. A delivery also needs the
delivery method to be the home, and nothing, the subject and the heading
included, to name a store or a pickup point: a delivery there isn't the
parcel coming home. Portuguese and English go by the template's own words.
The other languages go by the shared words, as far as they reach, never for
part of an order or a return. A certain reading holds all an e-mail of
Zara's gives: the local AI isn't asked to fill it in (``NOTE_ALL_READ``).

Everything else is read by the generic parser, below CONFIDENCE_APPLY, for
the local AI or the user: part of an order, a cancellation, a pickup, a
delay, a return, and any new wording. A return is the customer's, whatever
its news ("Your return was delivered"), and a refund is about no parcel
(see sort_returns()). An e-mail with the order's number under its heading
that nothing read, as an exchange, asks too. One without an order number
that isn't about an order or a return, such as an advert, a cart, a code or
an account e-mail, is about no parcel.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import tzinfo
import re
from typing import Final

from ..const import MailKind
from . import returns, tracking
from .base import MailMessage, ParsedShipment, ParseResult, SenderVerdict
from .carriers import phrase_regex
from .generic import (
    KIND_BODY_CHARS,
    MAX_SUBJECT_CHARS,
    NOTE_KIND_FROM_SUBJECT,
    SCAN_CHARS,
    detect_kind,
    is_bounce,
    message_eta,
    parse_generic,
    text_kinds,
)
from .lang import detect_language, fold

PARSER = "zara"
MERCHANT = "Zara"

CONFIDENCE = 0.9
# Below CONFIDENCE_APPLY: an e-mail that isn't certain waits for the local AI
# or the user.
UNSURE_CONFIDENCE = 0.6
NOT_PARCEL_CONFIDENCE = 0.9
# A certain reading holds all the e-mail gives: the local AI has nothing to
# fill in (see convert.fill_gaps()).
NOTE_ALL_READ = "all_read"

# The kinds of the template's e-mails.
_KINDS: Final = frozenset(
    {MailKind.ORDER, MailKind.SHIPPED, MailKind.IN_TRANSIT, MailKind.DELIVERED}
)
# The languages of the template's own words.
_OWN_LANGUAGES: Final = frozenset({"pt", "en"})
# The template's subjects and headings in Portuguese and English, folded and
# without the punctuation that ends them. The heading repeats the subject,
# in capitals or with "já".
_HEADINGS: Final[dict[str, MailKind]] = {
    "recebemos a sua encomenda": MailKind.ORDER,
    "recebemos o seu pedido": MailKind.ORDER,
    "a sua encomenda esta pendente de pagamento": MailKind.ORDER,
    "o seu pedido esta pendente de pagamento": MailKind.ORDER,
    "obrigado pela sua compra": MailKind.ORDER,
    "we have received your order": MailKind.ORDER,
    "we've received your order": MailKind.ORDER,
    "your order is pending payment": MailKind.ORDER,
    "thank you for your purchase": MailKind.ORDER,
    "o seu pedido foi enviado": MailKind.SHIPPED,
    "a sua encomenda foi enviada": MailKind.SHIPPED,
    "your order has been shipped": MailKind.SHIPPED,
    "a sua encomenda esta a caminho": MailKind.IN_TRANSIT,
    "a sua encomenda ja esta a caminho": MailKind.IN_TRANSIT,
    "o seu pedido esta a caminho": MailKind.IN_TRANSIT,
    "o seu pedido ja esta a caminho": MailKind.IN_TRANSIT,
    "your order is on its way": MailKind.IN_TRANSIT,
    "a sua encomenda foi entregue": MailKind.DELIVERED,
    "o seu pedido foi entregue": MailKind.DELIVERED,
    "your order was delivered": MailKind.DELIVERED,
    "your order has been delivered": MailKind.DELIVERED,
}
_END_PUNCTUATION = " .!:;"
# The line under the heading: the order's label and its number.
_NUMBER_LINE_RE = re.compile(r"(?P<label>[^\d\n]{3,30}?)\s*(?P<number>\d{6,14})")
_ORDER_LABEL_RE = re.compile(
    r"(?<![a-z])(?:encomenda|pedido|order|commande|ordine|bestellung|bestellnr"
    r"|bestellnummer|bestelling|bestelnr|bestelnummer)(?![a-z])"
)
# Part of an order, or one of its items, in the seven languages, folded: such
# news is never certain.
_PART_RE = phrase_regex(
    (
        "parte da sua encomenda",
        "parte do seu pedido",
        "parte de tu pedido",
        "parte de su pedido",
        "part of your order",
        "partie de votre commande",
        "parte del tuo ordine",
        "parte del suo ordine",
        "teil deiner bestellung",
        "teil ihrer bestellung",
        "deel van je bestelling",
        "deel van uw bestelling",
        "um artigo",
        "um dos artigos",
        "alguns artigos",
        "un articulo",
        "uno de los articulos",
        "algunos articulos",
        "an item",
        "one item",
        "one of the items",
        "some items",
        "some of the items",
        "un article",
        "un des articles",
        "certains articles",
        "un articolo",
        "uno degli articoli",
        "alcuni articoli",
        "ein artikel",
        "einer der artikel",
        "einige artikel",
        "een artikel",
        "een van de artikelen",
        "enkele artikelen",
        "parcial*",
        "partial*",
        "partiel*",
        "parzial*",
        "teilweise",
        "teillieferung",
        "gedeeltelijk*",
        "deellevering*",
    )
)
# A delivery method that is the home, and one that is somewhere else, folded.
_HOME_RE = phrase_regex(
    (
        "ao domicilio",
        "a domicilio",
        "home delivery",
        "a domicile",
        "nach hause",
        "hauszustellung",
        "thuisbezorging",
        "thuislevering",
        "aan huis",
    )
)
_ELSEWHERE_RE = phrase_regex(
    (
        "loja",
        "lojas",
        "store",
        "stores",
        "tienda",
        "tiendas",
        "magasin",
        "negozio",
        "filiale",
        "winkel",
        "ponto",
        "pontos",
        "point",
        "points",
        "punto",
        "punti",
        "punt",
        "pickup",
        "pick-up",
        "pick up",
        "recolha",
        "recogida",
        "retrait",
        "ritiro",
        "abholung",
        "afhaal*",
        "afhalen",
        "cacifo",
        "locker",
        "taquilla",
        "consigna",
        "relais",
        "packstation",
        "paketshop",
    )
)
# A delivery method's line is short: "Envio normal ao domicílio".
_METHOD_WORDS = 6


def parse_zara(
    message: MailMessage, verdict: SenderVerdict, tz: tzinfo
) -> ParseResult | None:
    """Read an e-mail from Zara.

    Returns the template's reading when it's certain, else the generic
    parser's below CONFIDENCE_APPLY, a return's as the customer's; an
    unknown reading that asks for an e-mail with the order's number under
    its heading that nothing read; ``NOT_PARCEL`` for bounces and for an
    e-mail without an order number that isn't about an order or a return;
    and None for the rest: the dispatcher then decides between asking and
    ``NOT_PARCEL``.
    """
    if is_bounce(message):
        return _not_parcel()
    subject = message.subject[:MAX_SUBJECT_CHARS]
    text = message.text[:SCAN_CHARS]
    language = message.language or detect_language(
        f"{subject}\n{text[:KIND_BODY_CHARS]}"
    )
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    heading = lines[0] if lines else ""
    number = _order_number(lines[1]) if len(lines) > 1 else None
    kind = _certain_kind(subject, heading, language)
    if kind is not None and number is not None and _comes_home(kind, subject, lines):
        return _certain(message, kind, number, language, tz)
    reading = parse_generic(message, verdict, tz)
    if reading is not None:
        if _customer_return(subject, heading):
            # A return is the customer's, whatever its news says: it never
            # tells that the order came (see sort_returns()).
            reading = replace(reading, kind=MailKind.RETURN)
        return replace(
            reading,
            parser=PARSER,
            merchant=MERCHANT,
            confidence=min(reading.confidence, UNSURE_CONFIDENCE),
        )
    if number is not None:
        # About the order, as its number says, but nothing read it: as an
        # exchange, it asks.
        return ParseResult(
            parser=PARSER,
            kind=MailKind.UNKNOWN,
            merchant=MERCHANT,
            order_numbers=(number,),
            confidence=0.0,
            language=language,
        )
    if not tracking.find_tracking_numbers(text) and not _about_an_order(
        subject, heading, language
    ):
        return _not_parcel()
    return None


def _certain(
    message: MailMessage, kind: MailKind, number: str, language: str | None, tz: tzinfo
) -> ParseResult:
    """Return the template's reading of an e-mail: all it gives."""
    order_numbers = (number,)
    shipment = ParsedShipment(
        kind=kind,
        eta=message_eta(message, kind, tz, language),
        order_numbers=order_numbers,
    )
    return ParseResult(
        parser=PARSER,
        kind=kind,
        merchant=MERCHANT,
        order_numbers=order_numbers,
        shipments=[shipment],
        confidence=CONFIDENCE,
        language=language,
        notes=(NOTE_KIND_FROM_SUBJECT, NOTE_ALL_READ),
    )


def _not_parcel() -> ParseResult:
    return ParseResult(
        parser=PARSER, kind=MailKind.NOT_PARCEL, confidence=NOT_PARCEL_CONFIDENCE
    )


def _heading_key(line: str) -> str:
    """Return a subject or heading folded, as the template's are written."""
    return " ".join(fold(line).replace("\u2019", "'").split()).rstrip(_END_PUNCTUATION)


def _certain_kind(subject: str, heading: str, language: str | None) -> MailKind | None:
    """Return the kind the subject and the heading both give, when certain.

    In Portuguese and English, by the template's own words. In the other
    languages, by the shared words: one kind each, never part of an order or
    a return.
    """
    own = _HEADINGS.get(_heading_key(subject))
    if own is not None or language in _OWN_LANGUAGES or language is None:
        return own if own is _HEADINGS.get(_heading_key(heading)) else None
    if any(_PART_RE.search(fold(line)) for line in (subject, heading)):
        return None
    if returns.classify(subject, heading) is not None:
        return None
    kinds = [_shared_kind(line, language) for line in (subject, heading)]
    return kinds[0] if kinds[0] in _KINDS and kinds[0] is kinds[1] else None


def _shared_kind(line: str, language: str | None) -> MailKind | None:
    """Return the one kind a subject or a heading gives by the shared words."""
    kinds = text_kinds(line, lang=language)
    return next(iter(kinds)) if len(kinds) == 1 else None


def _order_number(line: str) -> str | None:
    """Return the order's number on the line under the heading."""
    match = _NUMBER_LINE_RE.fullmatch(line)
    if match is None or not _ORDER_LABEL_RE.search(fold(match["label"])):
        return None
    return match["number"]


def _comes_home(kind: MailKind, subject: str, lines: list[str]) -> bool:
    """Return whether the delivery method is the home, for a delivery.

    One of the e-mail's short lines names the home ("Envio normal ao
    domicílio", "Standard home delivery"), and none of them, nor the
    subject or the heading however long, names a store or a pickup point
    ("Recolha em loja", "an die Packstation zugestellt").
    """
    if kind is not MailKind.DELIVERED:
        return True
    methods = [fold(line) for line in lines if len(line.split()) <= _METHOD_WORDS]
    said = [fold(subject), *(fold(line) for line in lines[:1])]
    return any(_HOME_RE.search(line) for line in methods) and not any(
        _ELSEWHERE_RE.search(line) for line in (*said, *methods)
    )


def _customer_return(subject: str, heading: str) -> bool:
    """Return whether the subject or the heading is about a return of the
    customer's ("Your return was delivered"), refunds and parcels sent back
    aside."""
    found = returns.classify(subject, heading)
    return found is not None and found.kind in (
        returns.ReturnClass.CUSTOMER,
        returns.ReturnClass.PICKUP,
    )


def _about_an_order(subject: str, heading: str, language: str | None) -> bool:
    """Return whether an e-mail's subject or heading is about an order or a
    return, by the template's words or the shared ones."""
    return (
        any(
            _HEADINGS.get(_heading_key(line)) is not None
            or detect_kind(line, lang=language)[0] is not None
            for line in (subject, heading)
        )
        or returns.classify(subject, heading) is not None
    )
