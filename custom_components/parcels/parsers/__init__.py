"""E-mail parsers and the dispatcher that picks one for each e-mail.

``parse_message`` routes an e-mail by its sender: Amazon marketplaces go to
the Amazon parser, shop.app to the Shop app parser, Leroy Merlin and Zara to
their parsers, e-mails sent through Shopify to the Shopify parser, carriers
with a dedicated parser to that parser, and everything else to the generic
parser. Shopify stores send from their own domains, so Shopify is
recognised by its DKIM signature and its markers rather than by the sender.
Parsers run for every sender, authenticated or not; the engine applies the
trust rules afterwards.

When a dedicated parser can't read an e-mail whose subject looks like
shipping mail, whose body names an order or a parcel number in shipping
words ("A sua encomenda 001234567890 foi expedida"), or a shop's e-mail
whose body is about a return (a pickup label, "your return"), the result
is ``UNKNOWN`` with the ``known_sender_unparsed`` note, so the engine asks
the AI and reports that the parser needs an update; the sender's other
e-mails (marketing, account e-mails) become ``NOT_PARCEL``, and so do
e-mails whose subject asks for feedback, or is an invoice or a service
notice (``prefilter.not_shipping_topic``), even when they name an order,
a carrier's receipt for a parcel handed in, and a notice of a seller's
message or a prompt to complain (``prefilter.message_topic``) from anyone
but a carrier. An invoice whose body
brings news ("A sua encomenda n.º 123456 foi enviada") still asks for an
update. Parser errors never escape: only the parser's name and the
exception type are logged, at debug level, never anything from the e-mail.

Every result but a carrier's then goes through ``sort_returns``: a refund
becomes ``NOT_PARCEL`` with the ``refund`` note (the engine drops it), and
a customer return becomes ``CUSTOMER_RETURN``, apart from parcels going
back to their sender.

Then ``_gate`` checks the topic of what a parser read. A survey or a
review request is known by its subject, which asks for feedback or a
rating ("How likely are you to recommend us?" too). It becomes
``NOT_PARCEL`` only when its body brings no news beyond naming the
delivery it rates (``survey.news``): a status still to come, a pickup
code or a last day to collect keep the reading, and a day to come only
sends it to Needs review. A subject with a status of its own ("Encomenda
levantada", "Zustellung abgeschlossen") is no survey. Under any other
subject, a delivery whose body asks to answer a survey
(``prefilter.survey_request``) keeps its reading, unless it is an old
one (``survey.old_delivery``), which goes to Needs review. Rating
requests in footers and closing lines change nothing. A reading held for
review carries the ``survey`` note (``NOTE_SURVEY``), so the local AI
isn't asked about it. A carrier's receipt for a parcel handed in and a
marketplace's notices of a seller's message or prompts to complain bring
no news, so they become ``NOT_PARCEL``; carriers' own messages are left
to their parsers. A receipt whose subject also gives a status ("Recibo
do seu envio: em trânsito") waits in Needs review with the ``receipt``
note (``NOTE_RECEIPT``), which keeps the local AI out too. An invoice
whose body brings news keeps its reading, at a confidence too low to
apply unchecked. A survey or a seller's message that no parser could
read becomes ``NOT_PARCEL`` too, so the local AI isn't asked about it.
A carrier's e-mail that gainsays itself, such as a subject saying that a
parcel was collected over a body saying that it, or another parcel the
e-mail names by its number, still waits at its point, or, under such a
subject that asks for feedback, that the parcel has another status, as
on its way or sent back, comes from its parser as that wait or status,
below ``CONFIDENCE_APPLY``, with the ``kinds_differ`` note
(``NOTE_KINDS_DIFFER``): it waits in Needs review, and the local AI is
kept out too. So does a payment request from a carrier that never asks
for payment online, GLS, read as no kind (``NOTE_PAYMENT_REQUEST``).

Last, ``add_details`` (``parsers.details``) adds what the e-mail says
besides the status: the last day to collect a parcel at its pickup point,
the day of the next attempt after a missed one, and where a delivered
parcel was left.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import date, tzinfo
import logging
import re

from ..const import MailKind
from . import (
    amazon,
    auth,
    carriers,
    generic,
    leroymerlin,
    prefilter,
    returns,
    senders,
    shopify,
    survey,
    tracking,
    zara,
)
from .base import MailMessage, ParseResult, SenderVerdict
from .carriers._common import NOTE_KINDS_DIFFER, NOTE_PAYMENT_REQUEST
from .codes import strip_codes
from .details import add_details
from .eta import days_off
from .lang import fold
from .return_window import add_return_window

_LOGGER = logging.getLogger(__name__)

NOTE_KNOWN_SENDER_UNPARSED = "known_sender_unparsed"
# A shop's "your order is complete", read as shipped (see generic).
NOTE_ORDER_COMPLETED = generic.NOTE_ORDER_COMPLETED
# A reading held for Needs review, which the local AI isn't asked about: a
# survey's, a carrier's receipt whose subject also gives a status, a
# carrier's e-mail that gainsays itself (NOTE_KINDS_DIFFER), or a payment
# request from a carrier that never asks for one online
# (NOTE_PAYMENT_REQUEST).
NOTE_SURVEY = "survey"
NOTE_RECEIPT = "receipt"
HELD_NOTES = frozenset(
    {NOTE_SURVEY, NOTE_RECEIPT, NOTE_KINDS_DIFFER, NOTE_PAYMENT_REQUEST}
)
NOT_PARCEL_CONFIDENCE = 0.9
# Below CONFIDENCE_APPLY: an invoice's news goes to the AI or Needs review.
INVOICE_CONFIDENCE = 0.6
# Below CONFIDENCE_APPLY too: a survey that may bring news, or an old
# delivery whose body asks to answer a survey, waits in Needs review.
SURVEY_CONFIDENCE = 0.6
# What a survey's body names: a delivery done, or a parcel at its point.
_CLOSING_KINDS = frozenset({MailKind.DELIVERED, MailKind.READY_FOR_PICKUP})

PARSER_AMAZON = "amazon"
PARSER_SHOP = "shop"
PARSER_SHOPIFY = "shopify"
PARSER_LEROYMERLIN = leroymerlin.PARSER
PARSER_ZARA = zara.PARSER
PARSER_GENERIC = "generic"
PARSER_NONE = "none"
# The shops' own parsers: their "return" e-mails are about customer returns.
_MERCHANT_PARSERS = frozenset(
    {PARSER_AMAZON, PARSER_SHOP, PARSER_SHOPIFY, PARSER_LEROYMERLIN, PARSER_ZARA}
)

_SHOPIFY_MAILER = "mailer@shopify.com"
_SHOPIFY_LINK_RE = re.compile(
    r"^https?://(?:[a-z0-9-]+\.)*(?:cdn\.shopify\.com|myshopify\.com)(?:[:/?#]|$)",
    re.IGNORECASE,
)
# "A sua encomenda 001234567890 foi expedida": a number without a label.
_BARE_NUMBER_RE = re.compile(
    r"(?<![a-z0-9])(?:order|pedido|encomenda|bestellung|auftrag|commande|ordine"
    r"|bestelling|envio|shipment|sendung|colis|spedizione|zending)\s+\d{6,}"
    r"(?![0-9a-z])"
)


def parse_message(
    message: MailMessage,
    verdict: SenderVerdict,
    tz: tzinfo,
    holidays: frozenset[date] = frozenset(),
) -> ParseResult:
    """Parse an e-mail with the best matching parser. Never raises.

    Returns the dedicated parser's result for known senders (or
    ``NOT_PARCEL`` / ``UNKNOWN`` with the ``known_sender_unparsed`` note
    when it can't read the e-mail), the generic parser's result for other
    senders, and an empty ``UNKNOWN`` result when no parser applies.
    Business days ("durante 10 dias úteis") skip ``holidays`` too.
    """
    with days_off(holidays):
        try:
            result = _dispatch(message, verdict, tz)
        except Exception as exc:
            _LOGGER.debug("Parser dispatch failed: %s", type(exc).__name__)
            return ParseResult(
                parser=PARSER_NONE, kind=MailKind.UNKNOWN, confidence=0.0
            )
        result = _points_without_codes(
            add_details(
                _gate(sort_returns(result, message, tz), message, tz), message, tz
            )
        )
        if result.parser in carriers.CARRIER_PARSERS:
            return result
        return add_return_window(result, message, tz)


def _points_without_codes(result: ParseResult) -> ParseResult:
    """Keep codes out of pickup points' names, whichever parser read them.

    "GLS ParcelShop Sol PIN 4829" is "GLS ParcelShop Sol": a point's name
    shows where its code must not, such as on the lock screen, and the code
    is read on its own.
    """
    if not any(shipment.pickup_point for shipment in result.shipments):
        return result
    return replace(
        result,
        shipments=[
            replace(shipment, pickup_point=strip_codes(shipment.pickup_point))
            for shipment in result.shipments
        ],
    )


def sort_returns(
    result: ParseResult,
    message: MailMessage,
    tz: tzinfo,
    *,
    parser: str | None = None,
) -> ParseResult:
    """Tell refunds and customer returns apart from parcels sent back.

    ``parser`` names the parser that recognised the sender, for a result
    read elsewhere (the local AI's). Carriers' e-mails are left alone: when
    a carrier says "returned", the parcel is going back to its sender.
    Never raises.
    """
    name = parser or result.parser
    if name in carriers.CARRIER_PARSERS:
        return result
    try:
        return returns.reclassify(
            result, message, tz, merchant=name in _MERCHANT_PARSERS
        )
    except Exception as exc:
        _LOGGER.debug("Return check failed: %s", type(exc).__name__)
        return result


def is_refund(result: ParseResult) -> bool:
    """Return True for a refund e-mail: never a parcel event."""
    return result.kind is MailKind.NOT_PARCEL and returns.NOTE_REFUND in result.notes


def _gate(result: ParseResult, message: MailMessage, tz: tzinfo) -> ParseResult:
    """Keep surveys, a carrier's posting receipts and invoices from counting.

    A survey names a delivery and its last status ("O objeto ... foi
    entregue. Ajude-nos a melhorar"), but brings no news about it. It is
    known by its subject, which asks for feedback or a rating
    (``prefilter.feedback_topic``, "How likely are you to recommend us?"
    too), and becomes ``NOT_PARCEL`` when its body only names the delivery
    (``survey.news``). Parcel news in it wins: a status still to come, a
    pickup code or a last day to collect keep the reading; a day to come
    only ("will be delivered on 30 November") sends it to Needs review
    (``_to_review``). A subject with a status of its own ("Entrega
    concluída: avalie a entrega", "Paket abgeholt") is no survey. Under any
    other subject, a delivery whose body asks to answer a survey
    (``_survey``) keeps its reading; only an old one (``survey.old_delivery``)
    goes to Needs review, so it can't mark a parcel delivered unchecked. A
    rating request in a footer changes nothing.

    A carrier's receipt for a parcel handed in, and a marketplace's notices
    of a seller's message or prompts to complain ("Recebeu uma mensagem
    referente à encomenda nº ..."), except a carrier's, become
    ``NOT_PARCEL``: what a seller writes isn't the carrier's news. A
    receipt whose subject also gives a status ("Recibo do seu envio: em
    trânsito") is still about a parcel the user sends: its reading waits in
    Needs review (``_to_review``, ``NOTE_RECEIPT``), so it can't add one
    the user waits for. An invoice whose body brings news keeps its
    reading, capped below ``CONFIDENCE_APPLY``. A parser's undated,
    attach-only confirmation, such as Leroy Merlin's survey after a
    delivery, stands. When nothing was read, a seller's message, or a
    survey without news, becomes ``NOT_PARCEL`` too, so the local AI isn't
    asked about it. Never raises: when the check fails, the reading stands.
    """
    if result.kind is MailKind.NOT_PARCEL:
        return result
    try:
        subject = message.subject
        if not (result.is_parcel or result.shipments or result.order_numbers):
            if _seller_message(message) or (
                prefilter.feedback_topic(subject)
                and survey.news(result, message, tz) is None
            ):
                return _not_parcel(result.parser)
            return result
        if result.shipments and all(
            shipment.attach_only and shipment.undated for shipment in result.shipments
        ):
            return result
        if result.parser in carriers.CARRIER_PARSERS and prefilter.receipt_topic(
            subject
        ):
            if prefilter.sent_receipt(subject):
                return _not_parcel(result.parser)
            return _to_review(result, NOTE_RECEIPT)
        if _seller_message(message):
            return _not_parcel(result.parser)
        if prefilter.feedback_topic(subject):
            found = survey.news(result, message, tz)
            if found is None:
                return _not_parcel(result.parser)
            if found == survey.NEWS_DATE:
                return _to_review(result)
            return result
        if _survey(result, message) and survey.old_delivery(result, message, tz):
            return _to_review(result)
        if prefilter.invoice_topic(subject):
            if not prefilter.has_news_words(message.text[: generic.SCAN_CHARS]):
                return _not_parcel(result.parser)
            return replace(
                result, confidence=min(result.confidence, INVOICE_CONFIDENCE)
            )
    except Exception as exc:
        _LOGGER.debug("Topic gate failed: %s", type(exc).__name__)
    return result


def _survey(result: ParseResult, message: MailMessage) -> bool:
    """Return True for a delivery whose body asks to answer a survey.

    The subject has no status ("A sua entrega de 4 de novembro", "We'd
    love to hear from you"), every shipment read is delivered or waiting
    at its point ("foi entregue no Locker ..."), and the body asks to
    answer questions or a survey about it, or to rate it on a scale
    ("Responda a 3 perguntas sobre a entrega", "Tell us how we did in 2
    minutes", "Choose 1 to 5 stars"). A request for a rating alone
    ("Avalie a entrega", "Tell us how we did") isn't one.
    """
    kinds = {s.kind or result.kind for s in result.shipments} or {result.kind}
    return kinds <= _CLOSING_KINDS and prefilter.survey_request(
        message.subject, message.text[: generic.SCAN_CHARS]
    )


def _to_review(result: ParseResult, note: str = NOTE_SURVEY) -> ParseResult:
    """Hold a reading for Needs review, below ``CONFIDENCE_APPLY``.

    ``note`` (``HELD_NOTES``) keeps the local AI out: the parsers read all
    there is, and the AI would take the delivery a survey names, or a
    parcel the user sends, for news.
    """
    return replace(
        result,
        confidence=min(result.confidence, SURVEY_CONFIDENCE),
        notes=(*result.notes, note),
    )


def _not_parcel(name: str) -> ParseResult:
    """Result for an e-mail that isn't about a parcel."""
    return ParseResult(
        parser=name, kind=MailKind.NOT_PARCEL, confidence=NOT_PARCEL_CONFIDENCE
    )


def _dispatch(message: MailMessage, verdict: SenderVerdict, tz: tzinfo) -> ParseResult:
    """Route the e-mail to its parser and apply the fallbacks."""
    hint = _parser_hint(message)
    if hint == PARSER_AMAZON:
        return _dedicated(PARSER_AMAZON, amazon.parse_amazon, message, verdict, tz)
    if hint == PARSER_SHOP:
        return _dedicated(PARSER_SHOP, shopify.parse_shop, message, verdict, tz)
    if hint == PARSER_LEROYMERLIN:
        return _dedicated(
            PARSER_LEROYMERLIN, leroymerlin.parse_leroymerlin, message, verdict, tz
        )
    if hint == PARSER_ZARA:
        return _dedicated(PARSER_ZARA, zara.parse_zara, message, verdict, tz)
    if hint is not None and hint in carriers.CARRIER_PARSERS:
        result = _run(hint, carriers.parse_carrier, message, verdict, tz, hint)
        return result if result is not None else _unparsed(hint, message)
    if hint == PARSER_SHOPIFY or _shopify_signed(message, verdict):
        return _dedicated(PARSER_SHOPIFY, shopify.parse_shopify, message, verdict, tz)
    if _shopify_marked(message, verdict):
        # Weak markers (a Shopify image or link) don't identify the sender:
        # an e-mail the Shopify parser can't read goes to the generic parser.
        result = _run(PARSER_SHOPIFY, shopify.parse_shopify, message, verdict, tz)
        if result is not None:
            return result
    result = _run(PARSER_GENERIC, generic.parse_generic, message, verdict, tz)
    if result is not None:
        return result
    return ParseResult(parser=PARSER_NONE, kind=MailKind.UNKNOWN, confidence=0.0)


def _parser_hint(message: MailMessage) -> str | None:
    """Return the dedicated parser of the sender's domain, if any."""
    try:
        info = senders.lookup(message.sender_domain)
    except Exception as exc:
        _LOGGER.debug("Sender lookup failed: %s", type(exc).__name__)
        return None
    return info.parser if info is not None else None


def _shopify_signed(message: MailMessage, verdict: SenderVerdict) -> bool:
    """Return True when Shopify's DKIM signature passed for the e-mail."""
    if not verdict.shopify:
        return False
    result = message.auth
    if result is None and (raw := message.headers.get("authentication-results")):
        try:
            result = auth.parse_authentication_results(raw)
        except Exception as exc:
            _LOGGER.debug("Authentication-Results failed: %s", type(exc).__name__)
            return False
    return result is not None and any(
        senders.organizational_domain(domain) in auth.SHOPIFY_DKIM_DOMAINS
        for domain in result.dkim_pass_domains
    )


def _shopify_marked(message: MailMessage, verdict: SenderVerdict) -> bool:
    """Return True for weak signs that the e-mail came through Shopify, or
    uses its shipping templates through another service (#39 round 1)."""
    return (
        verdict.shopify
        or message.original_sender.lower() == _SHOPIFY_MAILER
        or any(name.lower().startswith("x-shopify-") for name in message.headers)
        or any(_SHOPIFY_LINK_RE.match(link.url) for link in message.links)
        or shopify.template_marked(message)
    )


def _run(
    name: str, parser: Callable[..., ParseResult | None], *args: object
) -> ParseResult | None:
    """Call a parser; return None when it fails, logging no e-mail content."""
    try:
        result = parser(*args)
    except Exception as exc:
        _LOGGER.debug("Parser %s failed: %s", name, type(exc).__name__)
        return None
    if result is not None and not isinstance(result, ParseResult):
        _LOGGER.debug("Parser %s returned %s", name, type(result).__name__)
        return None
    return result


def _dedicated(
    name: str,
    parser: Callable[[MailMessage, SenderVerdict, tzinfo], ParseResult | None],
    message: MailMessage,
    verdict: SenderVerdict,
    tz: tzinfo,
) -> ParseResult:
    """Run a known sender's parser, falling back to an unparsed result."""
    result = _run(name, parser, message, verdict, tz)
    return result if result is not None else _unparsed(name, message)


def _unparsed(name: str, message: MailMessage) -> ParseResult:
    """Result for a known sender's e-mail that its parser couldn't read."""
    subject = message.subject
    if _other_topic(subject):
        if _invoice(subject) and _numbered_shipping(message, news_only=True):
            return _asks_for_update(name)
        return _not_parcel(name)
    if _seller_message(message):
        return _not_parcel(name)
    if name in carriers.CARRIER_PARSERS and _receipt_topic(subject):
        if _sent_receipt(subject):
            return _not_parcel(name)
        # A status in the receipt's subject: Needs review, without the AI.
        result = _asks_for_update(name)
        return replace(result, notes=(*result.notes, NOTE_RECEIPT))
    if (
        _looks_like_shipping(subject)
        or _numbered_shipping(message)
        or (name in _MERCHANT_PARSERS and _about_a_return(message))
    ):
        return _asks_for_update(name)
    return _not_parcel(name)


def _asks_for_update(name: str) -> ParseResult:
    """Result for a shipping e-mail that a known sender's parser can't read."""
    return ParseResult(
        parser=name,
        kind=MailKind.UNKNOWN,
        confidence=0.0,
        notes=(NOTE_KNOWN_SENDER_UNPARSED,),
    )


def _numbered_shipping(message: MailMessage, *, news_only: bool = False) -> bool:
    """Return True when the body names an order or a parcel in shipping words.

    The subject can be plain ("Uma mensagem para si") while the body says
    "A sua encomenda 001234567890 foi expedida". With ``news_only``, the
    words any invoice has (tracking-number labels, thanks for the order)
    don't count.
    """
    try:
        text = message.text[: generic.SCAN_CHARS]
        words = prefilter.has_news_words if news_only else prefilter.has_shipping_words
        if not words(text):
            return False
        return bool(
            _BARE_NUMBER_RE.search(fold(text))
            or generic.find_order_numbers(text)
            or tracking.find_tracking_numbers(text)
        )
    except Exception as exc:
        _LOGGER.debug("Body check failed: %s", type(exc).__name__)
        return True


def _about_a_return(message: MailMessage) -> bool:
    """Return True when the body is about a return, refunds aside.

    A return's subject can lack shipping words ("About your item's
    pickup"), while its pickup label or return wording says it's a parcel.
    """
    try:
        found = returns.classify(message.subject, message.text)
    except Exception as exc:
        _LOGGER.debug("Return check failed: %s", type(exc).__name__)
        return True
    return found is not None and found.kind is not returns.ReturnClass.REFUND


def _looks_like_shipping(subject: str) -> bool:
    """Return True when the subject has shipping words, carrier names aside."""
    try:
        return prefilter.known_sender_subject(subject)
    except Exception as exc:
        _LOGGER.debug("Prefilter failed: %s", type(exc).__name__)
        return True


def _other_topic(subject: str) -> bool:
    """Return True when the subject asks for feedback, or is an invoice or a notice."""
    try:
        return prefilter.not_shipping_topic(subject)
    except Exception as exc:
        _LOGGER.debug("Topic check failed: %s", type(exc).__name__)
        return False


def _invoice(subject: str) -> bool:
    """Return True when the subject is an invoice."""
    try:
        return prefilter.invoice_topic(subject)
    except Exception as exc:
        _LOGGER.debug("Topic check failed: %s", type(exc).__name__)
        return False


def _seller_message(message: MailMessage) -> bool:
    """Return True for a seller's message or a prompt to complain, not a carrier's.

    A carrier's own message may be news, so carriers' e-mails are left to
    their parsers; so are messages from whoever brings the parcel
    (``prefilter.message_topic``).
    """
    try:
        if not prefilter.message_topic(message.subject):
            return False
        info = senders.lookup(message.sender_domain)
    except Exception as exc:
        _LOGGER.debug("Topic check failed: %s", type(exc).__name__)
        return False
    return info is None or info.kind != "carrier"


def _receipt_topic(subject: str) -> bool:
    """Return True when the subject names a receipt, with a status or not."""
    try:
        return prefilter.receipt_topic(subject)
    except Exception as exc:
        _LOGGER.debug("Topic check failed: %s", type(exc).__name__)
        return False


def _sent_receipt(subject: str) -> bool:
    """Return True when the subject is a receipt for a parcel handed in."""
    try:
        return prefilter.sent_receipt(subject)
    except Exception as exc:
        _LOGGER.debug("Topic check failed: %s", type(exc).__name__)
        return False
