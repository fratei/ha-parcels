"""Tests for the parser dispatcher."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime
import logging
from types import ModuleType
from zoneinfo import ZoneInfo

import pytest

from custom_components.parcels import parsers
from custom_components.parcels.const import CONFIDENCE_APPLY, MailKind
from custom_components.parcels.parsers import (
    NOTE_KNOWN_SENDER_UNPARSED,
    NOTE_RECEIPT,
    NOTE_SURVEY,
    SURVEY_CONFIDENCE,
    parse_message,
    senders,
)
from custom_components.parcels.parsers.base import (
    AuthResult,
    Eta,
    Link,
    MailMessage,
    ParsedShipment,
    ParseResult,
    SenderVerdict,
)
from custom_components.parcels.parsers.carriers._common import NOTE_KINDS_DIFFER
from custom_components.parcels.parsers.returns import (
    NOTE_PICKUP_NEXT_WORKING_DAY,
    NOTE_REFUND,
)

SECRET = "Body-Secret-4K7Q"
BODY = f"Hello Alex Doe, {SECRET}. Your parcel is on its way to Rua Exemplo 1."
SHIPPING_SUBJECT = "Your parcel is on its way"
OTHER_SUBJECT = "Update your account password"
UNPARSED_NOTES = (NOTE_KNOWN_SENDER_UNPARSED,)

type Calls = list[str]


def _message(
    sender: str = "orders@store.example",
    subject: str = SHIPPING_SUBJECT,
    *,
    headers: dict[str, str] | None = None,
    links: tuple[Link, ...] = (),
    auth: AuthResult | None = None,
    text: str = BODY,
) -> MailMessage:
    """Return a synthetic e-mail."""
    return MailMessage(
        message_id="<dispatch-test@example.com>",
        provider_id="dispatch-test",
        provider="google",
        mailbox="alex@example.com",
        sender=sender,
        sender_name="Example Store",
        subject=subject,
        date=datetime(2026, 11, 17, 9, 30, tzinfo=UTC),
        text=text,
        links=links,
        auth=auth,
        headers=headers or {},
    )


def _verdict(message: MailMessage, *, shopify: bool = False) -> SenderVerdict:
    """Return a verified verdict for the e-mail's sender."""
    return SenderVerdict(
        domain=message.sender_domain,
        authenticated=True,
        known=True,
        shopify=shopify,
        method="dmarc",
    )


def _stub(
    name: str, calls: Calls, result: ParseResult | None = None
) -> Callable[..., ParseResult | None]:
    """Return a parser stand-in that records its calls."""

    def parse(*args: object) -> ParseResult | None:
        calls.append(name)
        return result

    return parse


def _explode(message: MailMessage, *args: object) -> ParseResult:
    """Fail with the e-mail's content in the exception, as a buggy parser might."""
    raise ValueError(f"{message.subject} {message.text}")


def _assert_no_content_logged(caplog: pytest.LogCaptureFixture, expected: str) -> None:
    """Assert the failure was logged at debug level without e-mail content."""
    assert expected in [record.getMessage() for record in caplog.records]
    for record in caplog.records:
        logged = f"{record.getMessage()} {record.args!r} {record.exc_text or ''}"
        assert SECRET not in logged
        assert SHIPPING_SUBJECT not in logged
        assert record.exc_info is None
        if record.name.startswith(parsers.__name__):
            assert record.levelno == logging.DEBUG


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> Calls:
    """Replace every parser with a recording stand-in that returns None."""
    seen: Calls = []
    monkeypatch.setattr(parsers.amazon, "parse_amazon", _stub("amazon", seen))
    monkeypatch.setattr(parsers.shopify, "parse_shopify", _stub("shopify", seen))
    monkeypatch.setattr(parsers.shopify, "parse_shop", _stub("shop", seen))
    monkeypatch.setattr(
        parsers.leroymerlin, "parse_leroymerlin", _stub("leroymerlin", seen)
    )
    monkeypatch.setattr(parsers.carriers, "parse_carrier", _stub("carrier", seen))
    monkeypatch.setattr(parsers.carriers, "CARRIER_PARSERS", frozenset({"ctt"}))
    monkeypatch.setattr(parsers.generic, "parse_generic", _stub("generic", seen))
    return seen


@pytest.mark.parametrize(
    ("sender", "expected"),
    [
        ("ship-confirm@amazon.es", ["amazon"]),
        ("auto-confirm@amazon.co.uk", ["amazon"]),
        ("shipment-tracking@amazon.com", ["amazon"]),
        ("noreply@shop.app", ["shop"]),
        ("mailer@shopify.com", ["shopify"]),
        ("encomendas@leroymerlin.pt", ["leroymerlin"]),
        ("novidades@mailing.leroymerlin.pt", ["leroymerlin"]),
        ("info@ctt.pt", ["carrier"]),
        ("orders@store.example", ["generic"]),
    ],
)
def test_routes_by_sender(
    calls: Calls, tz: ZoneInfo, sender: str, expected: list[str]
) -> None:
    """Known senders go to their own parser, everyone else to the generic one."""
    message = _message(sender)
    parse_message(message, _verdict(message), tz)
    assert calls == expected


def test_carrier_parser_gets_the_carrier(
    monkeypatch: pytest.MonkeyPatch, calls: Calls, tz: ZoneInfo
) -> None:
    """A carrier's parser is called with its id and its result is returned."""
    expected = ParseResult(parser="ctt", kind=MailKind.SHIPPED, confidence=0.9)
    received: list[tuple[object, ...]] = []

    def parse_carrier(*args: object) -> ParseResult:
        received.append(args)
        return expected

    monkeypatch.setattr(parsers.carriers, "parse_carrier", parse_carrier)
    message = _message("info@ctt.pt")
    verdict = _verdict(message)
    assert parse_message(message, verdict, tz) is expected
    assert received == [(message, verdict, tz, "ctt")]


def test_shopify_signed_mail_uses_the_shopify_parser(
    calls: Calls, tz: ZoneInfo
) -> None:
    """A store's own domain signed by Shopify gets the Shopify parser."""
    auth = AuthResult(dkim_pass_domains=("store.example", "shopifyemail.com"))
    message = _message(auth=auth)
    result = parse_message(message, _verdict(message, shopify=True), tz)
    assert calls == ["shopify"]
    assert result == ParseResult(
        parser="shopify", kind=MailKind.UNKNOWN, confidence=0.0, notes=UNPARSED_NOTES
    )


@pytest.mark.parametrize(
    ("headers", "links", "shopify"),
    [
        ({"x-shopify-shop-id": "61234567890"}, (), False),
        ({}, (Link("https://cdn.shopify.com/s/files/1/0001/logo.png"),), False),
        ({}, (Link("https://example-store.myshopify.com/account"),), False),
        ({}, (), True),
    ],
)
def test_shopify_markers_fall_back_to_generic(
    calls: Calls,
    tz: ZoneInfo,
    headers: dict[str, str],
    links: tuple[Link, ...],
    shopify: bool,
) -> None:
    """Weak Shopify markers try the Shopify parser, then the generic one."""
    message = _message(headers=headers, links=links)
    result = parse_message(message, _verdict(message, shopify=shopify), tz)
    assert calls == ["shopify", "generic"]
    assert result == ParseResult(parser="none", kind=MailKind.UNKNOWN, confidence=0.0)


def test_shopify_marker_result_is_used(
    monkeypatch: pytest.MonkeyPatch, calls: Calls, tz: ZoneInfo
) -> None:
    """When the Shopify parser reads a marked e-mail, its result is returned."""
    expected = ParseResult(parser="shopify", kind=MailKind.ORDER, confidence=0.9)
    monkeypatch.setattr(
        parsers.shopify, "parse_shopify", _stub("shopify", calls, expected)
    )
    message = _message(headers={"X-Shopify-Shop-Id": "61234567890"})
    assert parse_message(message, _verdict(message), tz) is expected
    assert calls == ["shopify"]


def test_generic_result_is_used(
    monkeypatch: pytest.MonkeyPatch, calls: Calls, tz: ZoneInfo
) -> None:
    """Unknown senders get the generic parser's result."""
    expected = ParseResult(parser="generic", kind=MailKind.SHIPPED, confidence=0.6)
    monkeypatch.setattr(
        parsers.generic, "parse_generic", _stub("generic", calls, expected)
    )
    message = _message()
    assert parse_message(message, _verdict(message), tz) is expected


@pytest.mark.parametrize(
    ("subject", "expected"),
    [
        (
            SHIPPING_SUBJECT,
            ParseResult(
                parser="ctt",
                kind=MailKind.UNKNOWN,
                confidence=0.0,
                notes=UNPARSED_NOTES,
            ),
        ),
        (
            "Ihr Zustellcode",
            ParseResult(
                parser="ctt",
                kind=MailKind.UNKNOWN,
                confidence=0.0,
                notes=UNPARSED_NOTES,
            ),
        ),
        (
            OTHER_SUBJECT,
            ParseResult(parser="ctt", kind=MailKind.NOT_PARCEL, confidence=0.9),
        ),
    ],
)
def test_known_sender_unparsed(
    calls: Calls, tz: ZoneInfo, subject: str, expected: ParseResult
) -> None:
    """Unreadable shipping mail asks for an update; other mail is skipped."""
    message = _message("info@ctt.pt", subject)
    assert parse_message(message, _verdict(message), tz) == expected
    assert calls == ["carrier"]


@pytest.mark.parametrize(
    ("sender", "parser"),
    [("info@ctt.pt", "ctt"), ("ship-confirm@amazon.es", "amazon")],
)
@pytest.mark.parametrize(
    "subject",
    [
        "Como correu a sua encomenda #1912?",
        "Rate your delivery experience",
        "Fatura da encomenda #1912",
        "Wie zufrieden waren Sie mit uns?",
        "Horario especial de Navidad",
        "Neu: die Post & DHL App",
        "Your UPS invoice is ready",
    ],
)
def test_known_sender_mail_about_something_else(
    calls: Calls, tz: ZoneInfo, sender: str, parser: str, subject: str
) -> None:
    """Feedback, invoices and notices are skipped, though they name a parcel."""
    message = _message(sender, subject)
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser=parser, kind=MailKind.NOT_PARCEL, confidence=0.9
    )


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text"),
    [
        pytest.param(
            "info@ctt.pt",
            "ctt",
            "Tu opinión nos importa",
            "Hola Alex,\nTu pedido 1912345 fue entregado ayer. ¿Nos dejas tu opinión?\n",
            id="carrier",
        ),
        pytest.param(
            "mailer@shopify.com",
            "shopify",
            "Gostou das velas?",
            "Olá Alex,\nA sua encomenda #1912 foi entregue. Deixe a sua avaliação.\n",
            id="shopify",
        ),
        pytest.param(
            "opiniao@mailing.leroymerlin.pt",
            "leroymerlin",
            "Diga-nos o que achou",
            "Olá Alex,\nA sua encomenda 001234567890 foi entregue. Conte-nos tudo.\n",
            id="leroymerlin",
        ),
        pytest.param(
            "ship-confirm@amazon.es",
            "amazon",
            "Alex, comparte tu opinión",
            "Hola Alex,\nTu pedido 406-2958173-6604821 fue entregado.\n",
            id="amazon",
        ),
    ],
)
def test_feedback_about_a_delivered_order(
    calls: Calls, tz: ZoneInfo, sender: str, parser: str, subject: str, text: str
) -> None:
    """A request for feedback is skipped, though its body names the delivery."""
    message = _message(sender, subject, text=text)
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser=parser, kind=MailKind.NOT_PARCEL, confidence=0.9
    )


SELLER_MESSAGE_TEXT = (
    "Olá Alex,\nRecebeu uma mensagem do vendedor Loja Exemplo referente à "
    "encomenda nº ABC123-A.\nMensagem: a sua encomenda foi enviada hoje, com o "
    "número de seguimento RR123456785PT.\n"
)


@pytest.mark.parametrize(
    ("sender", "parser"),
    [
        ("ship-confirm@amazon.es", "amazon"),
        ("marketplace@mailing.leroymerlin.pt", "leroymerlin"),
        ("mailer@shopify.com", "shopify"),
    ],
)
@pytest.mark.parametrize(
    "subject",
    [
        "Recebeu uma mensagem referente à encomenda nº ABC123-A",
        "Abrir reclamação sobre o pedido 1234567890123-A",
        "You have a new message from the seller about order #1001",
    ],
)
def test_unreadable_seller_message(
    calls: Calls, tz: ZoneInfo, sender: str, parser: str, subject: str
) -> None:
    """A seller's message or a prompt to complain asks for no parser update."""
    message = _message(sender, subject, text=SELLER_MESSAGE_TEXT)
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser=parser, kind=MailKind.NOT_PARCEL, confidence=0.9
    )


@pytest.mark.parametrize(
    ("subject", "kind"),
    [
        ("Tens uma nova mensagem de alex123", MailKind.NOT_PARCEL),
        ("Nuevo mensaje de Tienda Ejemplo", MailKind.NOT_PARCEL),
        ("Tens uma nova mensagem do teu estafeta", MailKind.SHIPPED),
        ("Recebeu uma mensagem: a sua encomenda foi enviada", MailKind.SHIPPED),
    ],
)
def test_seller_message_from_an_unknown_sender(
    monkeypatch: pytest.MonkeyPatch,
    calls: Calls,
    tz: ZoneInfo,
    subject: str,
    kind: MailKind,
) -> None:
    """A marketplace's message is no news; a courier's or a status still is."""
    read = ParseResult(
        parser="generic",
        kind=MailKind.SHIPPED,
        shipments=[ParsedShipment(carrier="ctt", tracking_number="RR123456785PT")],
        confidence=0.6,
    )
    monkeypatch.setattr(parsers.generic, "parse_generic", _stub("generic", calls, read))
    message = _message("noreply@marketplace.example", subject, text=SELLER_MESSAGE_TEXT)
    verdict = replace(_verdict(message), known=False)
    assert parse_message(message, verdict, tz).kind is kind


def test_carrier_message_may_be_news(calls: Calls, tz: ZoneInfo) -> None:
    """A carrier's own message about a parcel still asks for a parser update."""
    message = _message(
        "info@ctt.pt",
        "Tem uma nova mensagem",
        text=(
            "Olá Alex,\nO objeto RR123456785PT está em distribuição. Indique "
            "onde o podemos deixar.\n"
        ),
    )
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser="ctt", kind=MailKind.UNKNOWN, confidence=0.0, notes=UNPARSED_NOTES
    )
    assert calls == ["carrier"]


@pytest.mark.parametrize(
    ("sender", "subject", "known", "kind"),
    [
        pytest.param(
            "loja@store.example",
            "Como correu a sua entrega?",
            False,
            MailKind.NOT_PARCEL,
            id="survey",
        ),
        pytest.param(
            "noreply@marketplace.example",
            "Tem uma nova mensagem do vendedor",
            False,
            MailKind.NOT_PARCEL,
            id="seller-message",
        ),
        pytest.param(
            "info@correos.es",
            "Tienes un nuevo mensaje",
            True,
            MailKind.UNKNOWN,
            id="carrier-message",
        ),
        pytest.param(
            "loja@store.example",
            "Atualização da sua encomenda",
            False,
            MailKind.UNKNOWN,
            id="other",
        ),
    ],
)
def test_nothing_read_from_a_survey_or_a_seller_message(
    calls: Calls, tz: ZoneInfo, sender: str, subject: str, known: bool, kind: MailKind
) -> None:
    """The local AI isn't asked about a survey or a seller's message either."""
    message = _message(
        sender, subject, text="Olá Alex,\n\nA sua encomenda foi entregue.\n"
    )
    verdict = replace(_verdict(message), known=known)
    result = parse_message(message, verdict, tz)
    assert (result.parser, result.kind) == ("none", kind)
    assert calls == ["generic"]


def test_account_mail_naming_an_order(calls: Calls, tz: ZoneInfo) -> None:
    """An order added to the shop's account, to follow there, isn't news."""
    message = _message(
        "conta@leroymerlin.pt",
        "A sua conta Leroy Merlin",
        text=(
            "Olá Alex,\nA encomenda 001234567890 foi associada à sua conta. "
            "Acompanhe a sua encomenda na área de cliente.\n"
        ),
    )
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser="leroymerlin", kind=MailKind.NOT_PARCEL, confidence=0.9
    )


PLAIN_SUBJECT = "Uma mensagem para si"


@pytest.mark.parametrize(
    ("sender", "parser"),
    [
        ("info@ctt.pt", "ctt"),
        ("ship-confirm@amazon.es", "amazon"),
        ("encomendas@leroymerlin.pt", "leroymerlin"),
        ("delivery@mailing.leroymerlin.pt", "leroymerlin"),
    ],
)
@pytest.mark.parametrize(
    "text",
    [
        pytest.param(
            "Olá Alex,\nA sua encomenda 001234567890 foi expedida do nosso armazém.\n",
            id="pt-order",
        ),
        pytest.param(
            "Hello Alex,\nYour order #10045 has been shipped.\n", id="en-order"
        ),
        pytest.param(
            "Hello Alex,\nYour parcel 1Z999AA10123456784 is out for delivery.\n",
            id="tracking-number",
        ),
        pytest.param(
            "Olá Alex,\nA sua encomenda 001234567890 foi expedida. "
            "Acompanhe a sua encomenda na área de cliente.\n",
            id="pt-order-account-link",
        ),
    ],
)
def test_body_names_a_shipped_order(
    calls: Calls, tz: ZoneInfo, sender: str, parser: str, text: str
) -> None:
    """A number and shipping words in the body ask for an update too."""
    message = _message(sender, PLAIN_SUBJECT, text=text)
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser=parser, kind=MailKind.UNKNOWN, confidence=0.0, notes=UNPARSED_NOTES
    )


def test_review_of_a_delivery_address_asks_for_an_update(
    calls: Calls, tz: ZoneInfo
) -> None:
    """A request to review the shipping address is no request for feedback."""
    message = _message(
        "info@ctt.pt",
        "Review and confirm your shipping address",
        text="Hello Alex,\nYour parcel is on its way. Tracking: 1Z999AA10123456784\n",
    )
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser="ctt", kind=MailKind.UNKNOWN, confidence=0.0, notes=UNPARSED_NOTES
    )


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(BODY, id="no-number"),
        pytest.param(
            "Olá Alex,\nSegue em anexo a fatura da encomenda n.º 001234567890.\n",
            id="no-shipping-words",
        ),
        # A number's label alone isn't news about the order.
        pytest.param(
            "Olá Alex,\nNúmero de encomenda: 001234567890\nSegue em anexo a fatura.\n",
            id="pt-label",
        ),
        pytest.param(
            "Hello Alex,\nOrder number: 10045. Your invoice is attached.\n",
            id="en-label",
        ),
    ],
)
def test_body_without_shipping_news(calls: Calls, tz: ZoneInfo, text: str) -> None:
    """Without both a number and shipping words, other mail is skipped."""
    message = _message("info@ctt.pt", PLAIN_SUBJECT, text=text)
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser="ctt", kind=MailKind.NOT_PARCEL, confidence=0.9
    )


def test_body_check_error_is_not_a_silent_skip(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    calls: Calls,
    tz: ZoneInfo,
) -> None:
    """If the body can't be checked, an unread e-mail goes to review."""

    def explode(*args: object, **kwargs: object) -> bool:
        raise RuntimeError(SECRET)

    monkeypatch.setattr(parsers.prefilter, "has_shipping_words", explode)
    caplog.set_level(logging.DEBUG)
    message = _message(
        "ship-confirm@amazon.es",
        OTHER_SUBJECT,
        text=f"Hello Alex, {SECRET}. Your order #10045.",
    )
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.UNKNOWN
    assert result.notes == UNPARSED_NOTES
    _assert_no_content_logged(caplog, "Body check failed: RuntimeError")


# E-mails the parsers read as news, though they're about something else:
# surveys, review requests, a carrier's posting receipt, invoices, and a
# seller's messages and prompts to complain.
GATED = [
    pytest.param(
        "inqueritos@ctt.pt",
        "ctt",
        "Como correu a sua entrega?",
        "Olá Alex,\n\nO objeto RR123456785PT foi entregue a 4 de novembro. "
        "Responda a 3 perguntas sobre a entrega e ajude-nos a melhorar.\n",
        id="ctt-survey",
    ),
    pytest.param(
        "kundenservice@dhl.de",
        "dhl",
        "Wie zufrieden waren Sie mit uns?",
        "Hallo Alex,\n\nIhre Sendung 00340434618273591202 wurde am 4. November "
        "zugestellt.\nBitte nehmen Sie sich eine Minute Zeit für unsere Umfrage.\n",
        id="dhl-survey",
    ),
    pytest.param(
        "survey@ups.com",
        "ups",
        "How did we do?",
        "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered on Friday. "
        "Tell us how we did in 2 minutes.\n",
        id="ups-survey",
    ),
    pytest.param(
        "inquerito@inpost.pt",
        "inpost",
        "A sua opinião é importante",
        "Olá Alex,\n\nA sua encomenda 620417393912 foi entregue no Locker "
        "PT-LIS-01. Avalie a sua experiência em 1 minuto.\n",
        id="inpost-survey",
    ),
    pytest.param(
        "opiniao@leroymerlin.pt",
        "leroymerlin",
        "A sua opinião conta",
        "Olá Alex,\n\nA sua encomenda 009919100001 foi entregue. Avalie o "
        "Berbequim sem fios e ganhe pontos no cartão.\n",
        id="lm-review",
    ),
    pytest.param(
        "opiniao@mailing.leroymerlin.pt",
        "leroymerlin",
        "Diga-nos o que achou",
        "Olá Alex,\n\nA sua encomenda 009919100001 foi entregue. Avalie o "
        "Berbequim sem fios.\n",
        id="lm-review-mailing",
    ),
    pytest.param(
        "naoresponder@ctt.pt",
        "ctt",
        "Comprovativo do seu envio",
        "Olá Alex Doe,\n\nO seu envio RR123456785PT foi aceite na Loja CTT "
        "Exemplo a 12/11/2026.\nAcompanhe o seu envio em ctt.pt.\n\n"
        "Obrigado por escolher os CTT.\n",
        id="ctt-receipt",
    ),
    pytest.param(
        "naoresponder@ctt.pt",
        "ctt",
        "Recibo do seu envio",
        "Olá Alex,\n\nO seu envio RR123456785PT foi aceite na Loja CTT Exemplo "
        "a 25/11/2026. Obrigado.\n",
        id="ctt-receipt-recibo",
    ),
    pytest.param(
        "naoresponder@ctt.pt",
        "ctt",
        "O seu envio foi aceite",
        "Olá Alex,\n\nO seu envio RR123456785PT foi aceite na Loja CTT Exemplo "
        "a 25/11/2026. Obrigado.\n",
        id="ctt-receipt-aceite",
    ),
    pytest.param(
        "noreply@dhl.de",
        "dhl",
        "Ihre Einlieferungsbestätigung",
        "Hallo Alex,\n\nIhre Sendung 00340434618273591202 wurde am 25.11.2026 "
        "in der Filiale eingeliefert.\n",
        id="dhl-receipt",
    ),
    pytest.param(
        "billing@ups.com",
        "ups",
        "Your UPS shipment receipt",
        "Hello Alex,\n\nYour shipment 1Z999AA10123456784 was dropped off at a "
        "UPS Access Point on 25 November.\n",
        id="ups-receipt",
    ),
    pytest.param(
        "faturacao@ctt.pt",
        "ctt",
        "Fatura eletrónica FT 2026A/100001",
        "Exmo(a). Sr(a). Alex Doe,\n\nEnviamos a fatura n.º FT 2026A/100001 "
        "referente ao serviço de envio do objeto RR123456785PT, no valor de "
        "4,50 €.\n",
        id="ctt-invoice",
    ),
    pytest.param(
        "rechnung@dhl.de",
        "dhl",
        "Ihre Rechnung zur Online-Frankierung",
        "Hallo Alex,\n\nvielen Dank für Ihren Kauf. Rechnungsnummer "
        "7012345678.\nSendungsnummer: 00340434618273591202\nBetrag: 6,99 EUR\n",
        id="dhl-invoice",
    ),
    pytest.param(
        "billing@ups.com",
        "ups",
        "Your UPS invoice is ready",
        "Hello Alex,\n\nInvoice 0000A12B34 for shipment 1Z999AA10123456784. "
        "Amount due: 12.40 EUR by 10 January.\n",
        id="ups-invoice",
    ),
    *(
        pytest.param(
            "inqueritos@ctt.pt",
            "ctt",
            subject,
            "Olá Alex,\n\nO objeto RR123456785PT foi entregue a 4 de novembro. "
            "Responda a 3 perguntas sobre a entrega.\n",
            id=f"ctt-survey-{index}",
        )
        for index, subject in enumerate(
            (
                "Ajude-nos a melhorar",
                "Classifique a entrega do seu objeto",
                "A sua experiência com os CTT",
                "Já recebeu o seu objeto? Avalie a entrega",
            )
        )
    ),
    # Surveys whose subject asks for feedback, over a body naming an old
    # delivery.
    *(
        pytest.param(sender, parser, subject, text, id=f"survey-body-{name}")
        for name, sender, parser, subject, text in (
            (
                "ctt-minute",
                "inqueritos@ctt.pt",
                "ctt",
                "Tem um minuto?",
                "Olá Alex,\n\nO objeto RR123456785PT foi entregue a 4 de novembro. "
                "Responda a 3 perguntas sobre a entrega.\n",
            ),
            (
                "ups-hear",
                "survey@ups.com",
                "ups",
                "We'd love to hear from you",
                "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered on "
                "Friday. Tell us how we did in 2 minutes.\n",
            ),
        )
    ),
    # A survey's subject alone, over a body that only asks for a rating.
    pytest.param(
        "inqueritos@ctt.pt",
        "ctt",
        "Tem um minuto?",
        "Olá Alex,\n\nO objeto RR123456785PT foi entregue a 4 de novembro. "
        "Avalie a entrega.\n",
        id="survey-subject-minute",
    ),
    pytest.param(
        "survey@ups.com",
        "ups",
        "We'd love to hear from you",
        "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered on Friday. "
        "Rate your delivery.\n",
        id="survey-subject-hear",
    ),
    *(
        pytest.param(sender, "amazon", subject, text, id=f"amazon-review-{lang}")
        for lang, sender, subject, text in (
            (
                "pt",
                "avaliacoes@amazon.es",
                "Alex, como classificaria o Tapete Exemplo?",
                "Olá Alex,\n\nA sua encomenda 406-1234567-1234567 foi entregue. "
                "Como classificaria o Tapete Exemplo?\n",
            ),
            (
                "pt-2",
                "avaliacoes@amazon.es",
                "Alex, como avaliaria o Tapete Exemplo?",
                "Olá Alex,\n\nA sua encomenda 406-1234567-1234567 foi entregue. "
                "Escreva uma avaliação.\n",
            ),
            (
                "es",
                "opiniones@amazon.es",
                "Alex, ¿cómo valorarías Alfombra Ejemplo?",
                "Hola Alex,\n\nTu pedido 406-1234567-1234567 ha sido entregado. "
                "¿Cómo valorarías Alfombra Ejemplo?\n",
            ),
            (
                "en",
                "reviews@amazon.com",
                "Alex, how would you rate Ceramic Mug Example?",
                "Hello Alex,\n\nYour package for order 112-1234567-1234567 was "
                "delivered. How would you rate Ceramic Mug Example?\n",
            ),
            (
                "fr",
                "avis@amazon.fr",
                "Alex, comment évalueriez-vous Tasse Exemple ?",
                "Bonjour Alex,\n\nVotre colis pour la commande 405-1234567-1234567 "
                "a été livré. Donnez votre avis.\n",
            ),
            (
                "it",
                "recensioni@amazon.it",
                "Alex, come valuteresti Tazza Esempio?",
                "Ciao Alex,\n\nIl tuo ordine 405-1234567-1234567 è stato "
                "consegnato. Scrivi una recensione.\n",
            ),
            (
                "nl",
                "review@amazon.nl",
                "Alex, wat vind je van Mok Voorbeeld?",
                "Hallo Alex,\n\nJe bestelling 405-1234567-1234567 is bezorgd. "
                "Schrijf een review.\n",
            ),
        )
    ),
    *(
        pytest.param(sender, parser, subject, text, id=f"seller-message-{name}")
        for name, sender, parser, subject, text in (
            (
                "lm-shipped",
                "marketplace@mailing.leroymerlin.pt",
                "leroymerlin",
                "Recebeu uma mensagem referente à encomenda nº 1234567890123-A",
                "Olá Alex,\nRecebeu uma mensagem do vendedor Loja Exemplo "
                "referente à encomenda nº 1234567890123-A.\nMensagem: Olá, a sua "
                "encomenda foi enviada hoje pela transportadora.\nPara responder, "
                "aceda à sua área de cliente.\n",
            ),
            (
                "lm-delivered",
                "marketplace@mailing.leroymerlin.pt",
                "leroymerlin",
                "Recebeu uma mensagem referente à encomenda nº 1234567890123-A",
                "Olá Alex,\nRecebeu uma mensagem do vendedor Loja Exemplo "
                "referente à encomenda nº 1234567890123-A.\nMensagem: A encomenda "
                "foi entregue no dia 3. Obrigado.\nPara responder, aceda à sua "
                "área de cliente.\n",
            ),
            (
                "lm-complaint",
                "marketplace@mailing.leroymerlin.pt",
                "leroymerlin",
                "Leroy Merlin Marketplace - Abrir reclamação sobre o pedido "
                "1234567890123-A",
                "Olá Alex,\nPode abrir uma reclamação sobre o pedido "
                "1234567890123-A se a sua encomenda não foi entregue ou chegou "
                "danificada.\n",
            ),
            (
                "amazon",
                "vendedor@marketplace.amazon.es",
                "amazon",
                "Tem uma nova mensagem do vendedor",
                "Olá Alex,\nO vendedor Loja Exemplo enviou-lhe uma mensagem sobre "
                "a encomenda 406-1234567-1234567.\nMensagem: A sua encomenda foi "
                "enviada hoje.\n",
            ),
            (
                "vinted",
                "no-reply@vinted.pt",
                "vinted_go",
                "Tens uma nova mensagem de alex123",
                "Olá Alex,\nalex123 enviou-te uma mensagem: Já enviei a "
                "encomenda, o número de seguimento é RR123456785PT.\n",
            ),
        )
    ),
    # Asking whether you'd recommend the carrier, about a delivery it names.
    pytest.param(
        "survey@ups.com",
        "ups",
        "How likely are you to recommend UPS?",
        "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered today.\n"
        "On a scale of 0 to 10, how likely are you to recommend UPS to a friend?\n",
        id="nps-en",
    ),
    pytest.param(
        "inqueritos@ctt.pt",
        "ctt",
        "Recomendaria os CTT a um amigo?",
        "Olá Alex,\n\nO objeto RR123456785PT foi entregue a 4 de novembro.\n"
        "Numa escala de 0 a 10, qual a probabilidade de nos recomendar?\n",
        id="nps-pt",
    ),
]


# Surveys whose subject has neither a status nor a request for feedback: the
# body asks to answer questions about the old delivery it names. The parsers'
# reading waits in Needs review, kept from the local AI, as the survey may
# still be the only news of a delivery.
OLD_DELIVERY_SURVEYS = [
    pytest.param(sender, parser, subject, text, kind, id=name)
    for name, sender, parser, subject, text, kind in (
        (
            "ctt-date",
            "inqueritos@ctt.pt",
            "ctt",
            "A sua entrega de 4 de novembro",
            "Olá Alex,\n\nO objeto RR123456785PT foi entregue a 4 de novembro. "
            "Responda a 3 perguntas sobre a entrega.\n",
            MailKind.DELIVERED,
        ),
        (
            "ups-question",
            "survey@ups.com",
            "ups",
            "A quick question about your delivery",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered on "
            "Friday. Tell us how we did in 2 minutes.\n",
            MailKind.DELIVERED,
        ),
        (
            "dhl",
            "kundenservice@dhl.de",
            "dhl",
            "Ihre Sendung vom 4. November",
            "Hallo Alex,\n\nIhre Sendung 00340434618273591202 wurde am 4. "
            "November zugestellt. Bitte nehmen Sie an unserer Umfrage teil.\n",
            MailKind.DELIVERED,
        ),
        (
            "es",
            "survey@ups.com",
            "ups",
            "Tu entrega del 4 de noviembre",
            "Hola Alex,\n\nTu paquete 1Z999AA10123456784 fue entregado el "
            "viernes. Responde a 3 preguntas sobre la entrega.\n",
            MailKind.DELIVERED,
        ),
        (
            "fr",
            "survey@ups.com",
            "ups",
            "Votre livraison du 4 novembre",
            "Bonjour Alex,\n\nVotre colis 1Z999AA10123456784 a été livré "
            "vendredi. Répondez à notre enquête en 2 minutes.\n",
            MailKind.DELIVERED,
        ),
        (
            "it",
            "survey@ups.com",
            "ups",
            "La tua consegna del 4 novembre",
            "Ciao Alex,\n\nIl tuo pacco 1Z999AA10123456784 è stato consegnato "
            "venerdì. Rispondi a 3 domande sulla consegna.\n",
            MailKind.DELIVERED,
        ),
        (
            "nl",
            "survey@ups.com",
            "ups",
            "Je bezorging van 4 november",
            "Hallo Alex,\n\nJe pakket 1Z999AA10123456784 is vrijdag bezorgd. "
            "Vul onze korte enquête in.\n",
            MailKind.DELIVERED,
        ),
        (
            "locker",
            "inquerito@inpost.pt",
            "inpost",
            "A sua recolha de 4 de novembro",
            "Olá Alex,\n\nA sua encomenda 620417393912 foi entregue no Locker "
            "PT-LIS-02. Responda a 3 perguntas.\n",
            MailKind.READY_FOR_PICKUP,
        ),
        # A grade on a scale is a survey's question too.
        (
            "pt-grade",
            "inqueritos@ctt.pt",
            "ctt",
            "A sua entrega",
            "Olá Alex,\n\nO objeto RR123456785PT foi entregue a 4 de novembro. "
            "Que nota de 0 a 10 dá à entrega?\n",
            MailKind.DELIVERED,
        ),
        (
            "es-grade",
            "survey@ups.com",
            "ups",
            "Tu entrega",
            "Hola Alex,\n\nTu paquete 1Z999AA10123456784 fue entregado el 4 de "
            "noviembre. ¿Qué nota del 1 al 5 le das a la entrega?\n",
            MailKind.DELIVERED,
        ),
        (
            "en-grade",
            "survey@ups.com",
            "ups",
            "Your delivery",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered on 4 "
            "November. Score the delivery from 0 to 10.\n",
            MailKind.DELIVERED,
        ),
        (
            "en-grade-noun",
            "survey@ups.com",
            "ups",
            "Your delivery",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered on 4 "
            "November. Give it a score from 1 to 5.\n",
            MailKind.DELIVERED,
        ),
        (
            "de-grade",
            "kundenservice@dhl.de",
            "dhl",
            "Ihre Sendung",
            "Hallo Alex,\n\nIhre Sendung 00340434618273591202 wurde am 4. "
            "November zugestellt. Welche Note von 1 bis 5 geben Sie der "
            "Zustellung?\n",
            MailKind.DELIVERED,
        ),
        (
            "fr-grade",
            "survey@ups.com",
            "ups",
            "Votre livraison",
            "Bonjour Alex,\n\nVotre colis 1Z999AA10123456784 a été livré le 4 "
            "novembre. Quelle note de 0 à 10 donnez-vous à la livraison ?\n",
            MailKind.DELIVERED,
        ),
        (
            "it-grade",
            "survey@ups.com",
            "ups",
            "La tua consegna",
            "Ciao Alex,\n\nIl tuo pacco 1Z999AA10123456784 è stato consegnato il "
            "4 novembre. Che voto da 1 a 10 dai alla consegna?\n",
            MailKind.DELIVERED,
        ),
        (
            "nl-grade",
            "survey@ups.com",
            "ups",
            "Je bezorging",
            "Hallo Alex,\n\nJe pakket 1Z999AA10123456784 is op 4 november "
            "bezorgd. Welk cijfer van 1 tot 10 geef je de bezorging?\n",
            MailKind.DELIVERED,
        ),
    )
]


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text", "kind"), OLD_DELIVERY_SURVEYS
)
def test_old_delivery_survey_goes_to_review(
    tz: ZoneInfo, sender: str, parser: str, subject: str, text: str, kind: MailKind
) -> None:
    """A survey about an old delivery is neither news nor thrown away."""
    message = _message(sender, subject, text=text)
    result = parse_message(message, _verdict(message), tz)
    assert result.parser == parser
    assert result.kind is kind
    assert result.confidence == SURVEY_CONFIDENCE < CONFIDENCE_APPLY
    assert result.notes[-1] == NOTE_SURVEY
    # Only the day the e-mail gives, never the e-mail's own time.
    sent = message.date.astimezone(tz).date()
    assert all(
        shipment.event_time is None
        or (shipment.timeless and shipment.event_time.astimezone(tz).date() < sent)
        for shipment in result.shipments
    )


@pytest.mark.parametrize("hour", [15, 21])
@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text"),
    [
        pytest.param(
            "inqueritos@ctt.pt",
            "ctt",
            "A sua entrega",
            "O objeto RR123456785PT foi entregue ontem às 18:40. "
            "Responda a 3 perguntas sobre a entrega.",
            id="pt",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Tu entrega",
            "Tu paquete 1Z999AA10123456784 fue entregado ayer a las 18:40. "
            "Responde a 3 preguntas sobre la entrega.",
            id="es",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Your delivery",
            "Your package 1Z999AA10123456784 was delivered yesterday at 18:40. "
            "Tell us how we did in 2 minutes.",
            id="en",
        ),
        pytest.param(
            "kundenservice@dhl.de",
            "dhl",
            "Ihre Sendung",
            "Ihre Sendung 00340434618273591202 wurde gestern um 18:40 Uhr "
            "zugestellt. Bitte nehmen Sie an unserer Umfrage teil.",
            id="de",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Votre colis",
            "Votre colis 1Z999AA10123456784 a été livré hier à 18h40. "
            "Répondez à notre enquête en 2 minutes.",
            id="fr",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Il tuo pacco",
            "Il tuo pacco 1Z999AA10123456784 è stato consegnato ieri alle 18:40. "
            "Rispondi a 3 domande sulla consegna.",
            id="it",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Je pakket",
            "Je pakket 1Z999AA10123456784 is gisteren om 18:40 bezorgd. "
            "Vul onze korte enquête in.",
            id="nl",
        ),
        pytest.param(
            "inqueritos@ctt.pt",
            "ctt",
            "A sua entrega",
            "O objeto RR123456785PT foi entregue ontem à tarde, às 18:40. "
            "Responda a 3 perguntas sobre a entrega.",
            id="pt-afternoon",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Tu entrega",
            "Tu paquete 1Z999AA10123456784 fue entregado ayer por la tarde a las "
            "18:40. Responde a 3 preguntas sobre la entrega.",
            id="es-afternoon",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Your delivery",
            "Your package 1Z999AA10123456784 was delivered yesterday evening at "
            "6:40 pm. Tell us how we did in 2 minutes.",
            id="en-evening",
        ),
        pytest.param(
            "kundenservice@dhl.de",
            "dhl",
            "Ihre Sendung",
            "Ihre Sendung 00340434618273591202 wurde gestern Abend um 18:40 Uhr "
            "zugestellt. Bitte nehmen Sie an unserer Umfrage teil.",
            id="de-evening",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Votre colis",
            "Votre colis 1Z999AA10123456784 a été livré hier soir à 18h40. "
            "Répondez à notre enquête en 2 minutes.",
            id="fr-evening",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Il tuo pacco",
            "Il tuo pacco 1Z999AA10123456784 è stato consegnato ieri sera alle "
            "18:40. Rispondi a 3 domande sulla consegna.",
            id="it-evening",
        ),
        pytest.param(
            "survey@ups.com",
            "ups",
            "Je pakket",
            "Je pakket 1Z999AA10123456784 is gisteravond om 18:40 bezorgd. "
            "Vul onze korte enquête in.",
            id="nl-evening",
        ),
    ],
)
def test_survey_about_yesterdays_delivery_goes_to_review(
    tz: ZoneInfo, sender: str, parser: str, subject: str, text: str, hour: int
) -> None:
    """A survey about a delivery "yesterday at 18:40" is old news.

    Read after 18:40, its clock used to become today's, which made the
    survey fresh news of a delivery today.
    """
    message = replace(
        _message(sender, subject, text=f"Hello Alex,\n\n{text}\n"),
        date=datetime(2026, 11, 27, hour, 30, tzinfo=UTC),
    )
    result = parse_message(message, _verdict(message), tz)
    assert result.parser == parser
    assert result.kind is MailKind.DELIVERED
    assert result.confidence == SURVEY_CONFIDENCE
    assert result.notes[-1] == NOTE_SURVEY
    [shipment] = result.shipments
    assert shipment.event_time == datetime(2026, 11, 26, 18, 40, tzinfo=tz)


# A carrier's delivery e-mail under a subject without a status, and the
# request for a rating some put in their closing lines.
RATING_FOOTERS = [
    pytest.param(sender, parser, subject, text, footer, id=f"{lang}-{index}")
    for lang, sender, parser, subject, text, footers in (
        (
            "pt",
            "notificacoes@ctt.pt",
            "ctt",
            "Objeto RR123456785PT",
            "Olá Alex,\n\nO objeto RR123456785PT foi entregue hoje às 08:12.\n",
            (
                "Diga-nos como correu.",
                "Avalie a nossa entrega.",
                "Conte-nos a sua opinião.",
                "Dê-nos a sua opinião.",
            ),
        ),
        (
            "es",
            "notificaciones@seur.com",
            "seur",
            "Envío 12345678901234",
            "Hola Alex,\n\nTu envío 12345678901234 ha sido entregado.\n",
            ("Cuéntanos cómo lo hemos hecho.",),
        ),
        (
            "en",
            "noreply@dpd.co.uk",
            "dpd",
            "Your parcel 15501234567890",
            "Hi Alex,\n\nYour parcel 15501234567890 has been delivered.\n",
            (
                "Let us know how we did.",
                "Tell us how we're doing.",
                "Take our short survey.",
            ),
        ),
        (
            "de",
            "noreply@dhl.de",
            "dhl",
            "Ihre Sendung 00340434618273591202",
            "Hallo Alex,\n\nIhre Sendung 00340434618273591202 wurde heute um 08:12 "
            "Uhr zugestellt.\n",
            ("Bewerten Sie uns.",),
        ),
        (
            "fr",
            "noreply@gls-group.com",
            "gls",
            "Votre colis 12345678901",
            "Bonjour Alex,\n\nVotre colis 12345678901 a été livré aujourd'hui à "
            "08h12.\n",
            ("Donnez-nous votre avis.",),
        ),
        (
            "it",
            "noreply@gls-group.com",
            "gls",
            "Il tuo pacco 12345678901",
            "Ciao Alex,\n\nIl tuo pacco 12345678901 è stato consegnato oggi alle "
            "08:12.\n",
            ("Dicci com'è andata.",),
        ),
        (
            "nl",
            "noreply@dpd.nl",
            "dpd",
            "Zending 15501234567890",
            "Hallo Alex,\n\nJe pakket 15501234567890 is bezorgd.\n",
            ("Laat ons weten hoe we het deden.",),
        ),
    )
    for index, footer in enumerate(footers)
]


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text", "footer"), RATING_FOOTERS
)
def test_rating_footer_keeps_the_delivery(
    tz: ZoneInfo, sender: str, parser: str, subject: str, text: str, footer: str
) -> None:
    """A request for a rating in the closing lines changes nothing."""
    plain = _message(sender, subject, text=text)
    expected = parse_message(plain, _verdict(plain), tz)
    assert (expected.parser, expected.kind) == (parser, MailKind.DELIVERED)
    assert expected.confidence >= CONFIDENCE_APPLY
    message = _message(sender, subject, text=f"{text}{footer}\n")
    assert parse_message(message, _verdict(message), tz) == expected


# News that invites to a survey, or that a subject asking for feedback or
# naming a completed status heads: the news stands.
NEWS_WITH_SURVEYS = [
    pytest.param(sender, parser, subject, text, kind, id=name)
    for name, sender, parser, subject, text, kind in (
        (
            "ctt-inquerito",
            "notificacoes@ctt.pt",
            "ctt",
            "Objeto RR123456785PT",
            "Olá Alex,\n\nO objeto RR123456785PT foi entregue hoje às 08:12.\n"
            "Participe no nosso inquérito de satisfação.\n",
            MailKind.DELIVERED,
        ),
        (
            "ups-survey",
            "mcinfo@ups.com",
            "ups",
            "UPS Update",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered today at "
            "08:12.\nTake our 2-minute survey.\n",
            MailKind.DELIVERED,
        ),
        (
            "dpd-minutes",
            "noreply@dpd.co.uk",
            "dpd",
            "Your DPD parcel",
            "Hi Alex,\n\nYour parcel 15501234567890 has been delivered.\n"
            "Tell us how we did in 2 minutes.\n",
            MailKind.DELIVERED,
        ),
        (
            "seur-encuesta",
            "notificaciones@seur.com",
            "seur",
            "Información sobre su envío",
            "Hola Alex,\n\nSu envío 12345678901234 ha sido entregado hoy a las "
            "08:12.\nResponda a nuestra encuesta.\n",
            MailKind.DELIVERED,
        ),
        (
            "inpost-perguntas",
            "notificacoes@inpost.pt",
            "inpost",
            "InPost: a tua encomenda",
            "Olá Alex,\n\nA tua encomenda 620417393912 está pronta para levantamento "
            "no Locker PT-LIS-02 até 19/11. Código: 482913.\nResponde a 2 perguntas "
            "sobre a tua experiência.\n",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "ups-preferences",
            "mcinfo@ups.com",
            "ups",
            "Tell us about your delivery preferences",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 is scheduled for "
            "delivery tomorrow, 18/11/2026, between 10:00 and 14:00.\n",
            MailKind.IN_TRANSIT,
        ),
        (
            "ups-waiting",
            "mcinfo@ups.com",
            "ups",
            "Your parcel is waiting \u2013 got a minute?",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 is ready for pickup at "
            "the UPS Access Point Papelaria Exemplo until 24/11/2026.\n",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "ctt-levantada",
            "notificacoes@ctt.pt",
            "ctt",
            "Encomenda levantada: avalie a sua experiência",
            "Olá Alex,\n\nO objeto RR123456785PT foi levantado hoje às 08:12.\n",
            MailKind.DELIVERED,
        ),
        (
            "ctt-levantou",
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Olá Alex,\n\nO objeto RR123456785PT foi levantado hoje às 08:12.\n",
            MailKind.DELIVERED,
        ),
        (
            "gls-retire",
            "noreply@gls-group.com",
            "gls",
            "Vous avez retiré votre colis : donnez votre avis",
            "Bonjour Alex,\n\nVotre colis 620417392859 a été retiré aujourd'hui à "
            "08:12.\n",
            MailKind.DELIVERED,
        ),
        (
            "ctt-recolheu",
            "notificacoes@ctt.pt",
            "ctt",
            "Recolheu a sua encomenda \u2013 diga-nos o que achou",
            "Olá Alex,\n\nO objeto RR123456785PT foi levantado hoje às 08:12.\n",
            MailKind.DELIVERED,
        ),
        (
            "seur-recogiste",
            "notificaciones@seur.com",
            "seur",
            "Recogiste tu pedido \u2013 danos tu opinión",
            "Hola Alex,\n\nTu envío 12345678901234 fue recogido hoy a las 08:12.\n",
            MailKind.DELIVERED,
        ),
        (
            # The question starts at "¿": the pickup before it is said.
            "seur-retiraste",
            "notificaciones@seur.com",
            "seur",
            "Retiraste tu paquete: ¿qué tal fue?",
            "Hola Alex,\n\nTu envío 12345678901234 fue recogido hoy a las 08:12.\n",
            MailKind.DELIVERED,
        ),
        (
            "ups-picked-up",
            "mcinfo@ups.com",
            "ups",
            "Parcel picked up! Tell us how we did",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 was collected today at "
            "08:12.\n",
            MailKind.DELIVERED,
        ),
        (
            "ups-youve-collected",
            "mcinfo@ups.com",
            "ups",
            "You've collected your order \u2013 rate us",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 was collected today at "
            "08:12.\n",
            MailKind.DELIVERED,
        ),
        (
            "gls-bien-retire",
            "noreply@gls-group.com",
            "gls",
            "Votre colis a bien été retiré : donnez-nous votre avis",
            "Bonjour Alex,\n\nVotre colis 620417392859 a été retiré aujourd'hui à "
            "08:12.\n",
            MailKind.DELIVERED,
        ),
        (
            "dhl-abgeschlossen",
            "noreply@dhl.de",
            "dhl",
            "Zustellung abgeschlossen: bewerten Sie uns",
            "Hallo Alex,\n\nIhre Sendung 00340434618273591202 wurde heute um 08:12 "
            "Uhr zugestellt.\n",
            MailKind.DELIVERED,
        ),
        (
            "dhl-abgeholt",
            "noreply@dhl.de",
            "dhl",
            "Paket abgeholt: bewerten Sie uns",
            "Hallo Alex,\n\nIhre Sendung 00340434618273591202 wurde heute um 08:12 "
            "Uhr in der Packstation 123 abgeholt.\n",
            MailKind.DELIVERED,
        ),
        (
            "feedback-out-for-delivery",
            "notificacoes@ctt.pt",
            "ctt",
            "Avalie a sua experiência",
            "Olá Alex,\n\nO objeto RR123456785PT está em distribuição e será "
            "entregue hoje entre as 14:00 e as 16:00.\n",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "feedback-code",
            "notificacoes@inpost.pt",
            "inpost",
            "Ajude-nos a melhorar",
            "Olá Alex,\n\nA tua encomenda 620417393912 está pronta para levantamento "
            "no Locker PT-LIS-02. Código: 482913.\n",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "feedback-collect-by",
            "mcinfo@ups.com",
            "ups",
            "Help us improve",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 is ready for pickup at "
            "the UPS Access Point Papelaria Exemplo until 24/11/2026.\n",
            MailKind.READY_FOR_PICKUP,
        ),
    )
]


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text", "kind"), NEWS_WITH_SURVEYS
)
def test_news_with_a_survey_stands(
    tz: ZoneInfo, sender: str, parser: str, subject: str, text: str, kind: MailKind
) -> None:
    """News wins over an invitation to a survey or a request for feedback."""
    message = _message(sender, subject, text=text)
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, kind)
    assert result.confidence >= CONFIDENCE_APPLY
    assert NOTE_SURVEY not in result.notes
    assert [shipment.kind for shipment in result.shipments] == [kind]


@pytest.mark.parametrize(
    ("sender", "parser", "text", "kind"),
    [
        (
            "notificacoes@ctt.pt",
            "ctt",
            "O objeto RR123456785PT foi entregue hoje às 08:12. 2 minutos para "
            "nos avaliar?",
            MailKind.DELIVERED,
        ),
        (
            "notificacoes@ctt.pt",
            "ctt",
            "O objeto RR123456785PT foi entregue a 16/11. 1 minuto para nos "
            "dizer como correu?",
            MailKind.DELIVERED,
        ),
        (
            "notificacoes@ctt.pt",
            "ctt",
            "O objeto RR123456785PT foi entregue no Bloco B. 2 minutos para nos "
            "avaliar?",
            MailKind.DELIVERED,
        ),
        (
            "notificacoes@ctt.pt",
            "ctt",
            "O objeto RR123456785PT aguarda levantamento no Ponto CTT Papelaria "
            "Sol até 24/11. 2 minutos para nos avaliar?",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "notificacoes@ctt.pt",
            "ctt",
            "O objeto RR123456785PT está em trânsito e será entregue a 19 nov. "
            "2 minutos para nos avaliar?",
            MailKind.IN_TRANSIT,
        ),
        (
            "notificacoes@ctt.pt",
            "ctt",
            "Se ninguém atender, voltamos às 10. 2.ª tentativa: o objeto "
            "RR123456785PT foi entregue hoje.",
            MailKind.DELIVERED,
        ),
        (
            "mcinfo@ups.com",
            "ups",
            "Your package 1Z999AA10123456784 was delivered today at 8:12 a.m. "
            "5 stars for your driver?",
            MailKind.DELIVERED,
        ),
        (
            "mcinfo@ups.com",
            "ups",
            "Your package 1Z999AA10123456784 is out for delivery today between "
            "10:00 and 12:00. 2 minutes to rate us?",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "noreply@dhl.de",
            "dhl",
            "Ihre Sendung 00340434618273591202 wurde zugestellt, ca. 08:12. "
            "2 Minuten für eine Bewertung?",
            MailKind.DELIVERED,
        ),
    ],
)
def test_news_before_a_question_led_by_a_number_stands(
    tz: ZoneInfo, sender: str, parser: str, text: str, kind: MailKind
) -> None:
    """A clock's or a whole date's full stop ends the news before a question.

    A number after it starts the next sentence, so the question's "?" stays
    out of the news: "entregue hoje às 08:12. 2 minutos para nos avaliar?".
    """
    message = _message(sender, "Atualização", text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, kind)
    assert result.confidence >= CONFIDENCE_APPLY
    assert [shipment.kind for shipment in result.shipments] == [kind]


# A pickup in a subject under a condition ("If you've collected your
# parcel, rate us") is no pickup: (sender, parser, subject, a body saying
# the parcel waits until a day, a body asking for feedback only).
CONDITIONAL_PICKUPS = [
    pytest.param(*case, id=case[0].rsplit(".", 1)[1] + "-" + case[1])
    for case in (
        (
            "notificacoes@ctt.pt",
            "ctt",
            "Se já levantou a sua encomenda, diga-nos o que achou",
            "O objeto RR123456785PT aguarda levantamento no Ponto CTT Papelaria "
            "Sol até 24 de novembro.",
            "Objeto RR123456785PT\n\nComo avalia o serviço? Responda a 3 "
            "perguntas sobre a entrega.",
        ),
        (
            "notificaciones@seur.com",
            "seur",
            "Si ya has recogido tu pedido, danos tu opinión",
            "Tu paquete 12345678901234 te espera en la tienda Punto Pack Kiosco Sol "
            "hasta el 24 de noviembre.",
            "Envío 12345678901234\n\nResponde a 3 preguntas sobre la entrega.",
        ),
        (
            "mcinfo@ups.com",
            "ups",
            "If you picked up your parcel, rate us",
            "Your package 1Z999AA10123456784 is waiting for you at the UPS Access "
            "Point Kiosk Sol until 24 November.",
            "Package 1Z999AA10123456784\n\nAnswer 3 questions about the delivery.",
        ),
        (
            "noreply@dhl.de",
            "dhl",
            "Sollten Sie Ihr Paket bereits abgeholt haben, bewerten Sie uns",
            "Ihr Paket 00340434618273591202 liegt bis zum 24. November in der "
            "Packstation 123 zur Abholung bereit.",
            "Sendung 00340434618273591202\n\nBeantworten Sie 3 Fragen zur Zustellung.",
        ),
        (
            # "si vous" ends where the pickup "vous avez retiré" starts.
            "noreply@gls-group.com",
            "gls",
            "Si vous avez retiré votre colis, donnez votre avis",
            "Votre colis 620417392859 vous attend au Relais Colis Tabac du Centre "
            "jusqu'au 24 novembre.",
            "Colis 620417392859\n\nRépondez à 3 questions sur la livraison.",
        ),
        (
            "noreply@gls-italy.com",
            "gls",
            "Se hai già ritirato il tuo pacco, valutaci",
            "Il tuo pacco 12345678913 ti aspetta presso il GLS Point Edicola Sole "
            "fino al 24 novembre.",
            "Pacco 12345678913\n\nRispondi a 3 domande sulla consegna.",
        ),
        (
            "noreply@dhl.com",
            "dhl",
            "Als uw pakket is opgehaald, beoordeel ons",
            "Je pakket 00340434618273591202 ligt klaar bij het DHL ServicePoint "
            "Kiosk Zon. Je kunt het ophalen tot 24 november.",
            "Pakket 00340434618273591202\n\nBeantwoord 3 vragen over de bezorging.",
        ),
    )
]


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "waiting", "survey"), CONDITIONAL_PICKUPS
)
def test_conditional_pickup_subject_keeps_a_waiting_parcel(
    tz: ZoneInfo, sender: str, parser: str, subject: str, waiting: str, survey: str
) -> None:
    """A parcel still waiting beats "if you've collected it" in a subject."""
    message = _message(sender, subject, text=f"Hello,\n\n{waiting}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, MailKind.READY_FOR_PICKUP)
    assert result.confidence >= CONFIDENCE_APPLY
    assert [shipment.kind for shipment in result.shipments] == [
        MailKind.READY_FOR_PICKUP
    ]


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "waiting", "survey"), CONDITIONAL_PICKUPS
)
def test_conditional_pickup_subject_says_no_pickup(
    tz: ZoneInfo, sender: str, parser: str, subject: str, waiting: str, survey: str
) -> None:
    """A survey under "If you've collected it" isn't news of a pickup."""
    message = _message(sender, subject, text=f"Hello,\n\n{survey}\n")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is not MailKind.DELIVERED
    assert result.confidence < CONFIDENCE_APPLY
    assert MailKind.DELIVERED not in [shipment.kind for shipment in result.shipments]


_WAITING_DE = (
    "Ihr Paket 00340434618273591202 liegt bis zum 24. November in der "
    "Packstation 123 zur Abholung bereit."
)
_SURVEY_DE = "Sendung 00340434618273591202\n\nBeantworten Sie 3 Fragen zur Zustellung."
_WAITING_NL = (
    "Je pakket 00340434618273591202 ligt klaar bij het DHL ServicePoint Kiosk "
    "Zon. Je kunt het ophalen tot 24 november."
)
_SURVEY_NL = "Pakket 00340434618273591202\n\nBeantwoord 3 vragen over de bezorging."
_WAITING_EN = (
    "Your package 1Z999AA10123456784 is waiting for you at the UPS Access "
    "Point Kiosk Sol until 24 November."
)
_SURVEY_EN = "Package 1Z999AA10123456784\n\nAnswer 3 questions about the delivery."
_WAITING_FR = (
    "Votre colis 620417392859 vous attend au Relais Colis Tabac du Centre "
    "jusqu'au 24 novembre."
)
_SURVEY_FR = "Colis 620417392859\n\nRépondez à 3 questions sur la livraison."
_WAITING_ES = (
    "Tu paquete 12345678901234 te espera en la tienda Punto Pack Kiosco Sol "
    "hasta el 24 de noviembre."
)
_SURVEY_ES = "Envío 12345678901234\n\nResponde a 3 preguntas sobre la entrega."

# A pickup asked about without a question mark is no pickup either: the
# verb opens the question (sender, parser, subject, a body saying the
# parcel waits until a day, a body asking for feedback only).
ASKED_PICKUPS = [
    pytest.param(*case, id=f"{case[1]}-{index}")
    for index, case in enumerate(
        (
            (
                "noreply@dhl.de",
                "dhl",
                "Haben Sie Ihr Paket abgeholt, dann bewerten Sie uns",
                _WAITING_DE,
                _SURVEY_DE,
            ),
            (
                "noreply@dhl.de",
                "dhl",
                "Hast du dein Paket abgeholt, dann bewerte uns",
                _WAITING_DE,
                _SURVEY_DE,
            ),
            (
                "noreply@dhl.de",
                "dhl",
                "Ist Ihr Paket abgeholt, bewerten Sie uns",
                _WAITING_DE,
                _SURVEY_DE,
            ),
            (
                "noreply@dhl.de",
                "dhl",
                "Kurze Frage: Haben Sie Ihr Paket abgeholt, dann bewerten Sie uns",
                _WAITING_DE,
                _SURVEY_DE,
            ),
            (
                "noreply@dhl.com",
                "dhl",
                "Heeft u uw pakket opgehaald, beoordeel ons dan",
                _WAITING_NL,
                _SURVEY_NL,
            ),
            (
                "noreply@dhl.com",
                "dhl",
                "Heb je je pakket opgehaald, laat het ons weten",
                _WAITING_NL,
                _SURVEY_NL,
            ),
            (
                "mcinfo@ups.com",
                "ups",
                "Have you collected your parcel, then rate us",
                _WAITING_EN,
                _SURVEY_EN,
            ),
            (
                "noreply@gls-group.com",
                "gls",
                "Est-ce que vous avez retiré votre colis, notez-nous",
                _WAITING_FR,
                _SURVEY_FR,
            ),
            (
                # An opening "¿" asks even when its "?" is left out.
                "notificaciones@seur.com",
                "seur",
                "¿Ya recogiste tu pedido, danos tu opinión",
                _WAITING_ES,
                _SURVEY_ES,
            ),
        )
    )
]


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "waiting", "survey"), ASKED_PICKUPS
)
def test_asked_pickup_subject_keeps_a_waiting_parcel(
    tz: ZoneInfo, sender: str, parser: str, subject: str, waiting: str, survey: str
) -> None:
    """A parcel still waiting beats "Have you collected it, rate us"."""
    message = _message(sender, subject, text=f"Hello,\n\n{waiting}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, MailKind.READY_FOR_PICKUP)
    assert [shipment.kind for shipment in result.shipments] == [
        MailKind.READY_FOR_PICKUP
    ]


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "waiting", "survey"), ASKED_PICKUPS
)
def test_asked_pickup_subject_says_no_pickup(
    tz: ZoneInfo, sender: str, parser: str, subject: str, waiting: str, survey: str
) -> None:
    """A survey under "Haben Sie Ihr Paket abgeholt, dann …" isn't a pickup."""
    message = _message(sender, subject, text=f"Hello,\n\n{survey}\n")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is not MailKind.DELIVERED
    assert result.confidence < CONFIDENCE_APPLY
    assert MailKind.DELIVERED not in [shipment.kind for shipment in result.shipments]


@pytest.mark.parametrize(
    ("sender", "subject", "text"),
    [
        # The subject states the pickup: its subject comes first.
        (
            "noreply@dhl.de",
            "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns",
            _SURVEY_DE,
        ),
        (
            "noreply@dhl.com",
            "Je hebt je pakket opgehaald \u2013 beoordeel ons",
            _SURVEY_NL,
        ),
        # A wrapped line goes on with the sentence above it.
        (
            "noreply@dhl.de",
            "Ihre Sendung",
            "Am 16.11. um 14:25 Uhr\nwurde Ihre Sendung 00340434618273591202 "
            "zugestellt.",
        ),
    ],
)
def test_a_stated_pickup_isnt_asked(
    tz: ZoneInfo, sender: str, subject: str, text: str
) -> None:
    """A verb second, or a verb carried over from a line above, states."""
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == ("dhl", MailKind.DELIVERED)
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text", "kind"),
    [
        # A pickup the body states stands under a conditional subject.
        (
            "notificacoes@ctt.pt",
            "ctt",
            "Se já levantou a sua encomenda, diga-nos o que achou",
            "O objeto RR123456785PT foi levantado hoje às 08:12.",
            MailKind.DELIVERED,
        ),
        (
            "noreply@gls-group.com",
            "gls",
            "Si vous avez retiré votre colis, donnez votre avis",
            "Votre colis 620417392859 a été retiré aujourd'hui à 08:12.",
            MailKind.DELIVERED,
        ),
        # A parcel waiting until a day beats a pickup in the subject.
        (
            "notificacoes@ctt.pt",
            "ctt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "O objeto RR123456785PT aguarda levantamento no Ponto CTT Papelaria "
            "Sol até 24 de novembro.",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "noreply@gls-group.com",
            "gls",
            "Vous avez retiré votre colis : donnez votre avis",
            "Votre colis 620417392859 vous attend au Relais Colis Tabac du Centre "
            "jusqu'au 24 novembre.",
            MailKind.READY_FOR_PICKUP,
        ),
        # Without a day to collect it by too, and in a reminder that it still
        # waits: a pickup in the subject is often a survey's template.
        (
            "notificacoes@ctt.pt",
            "ctt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "O objeto RR123456785PT aguarda levantamento no Ponto CTT Papelaria Sol.",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "notificacoes@ctt.pt",
            "ctt",
            "Já levantou a sua encomenda \u2013 diga-nos o que achou",
            "Lembrete: o objeto RR123456785PT continua à sua espera no Ponto CTT "
            "Papelaria Sol.",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "noreply@gls-group.com",
            "gls",
            "Votre colis a bien été retiré \u2013 donnez votre avis",
            "Votre colis 620417392859 est disponible au Relais Colis Tabac du Centre.",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Reminder: your package 1Z999AA10123456784 is still waiting at the UPS "
            "Access Point Papelaria Exemplo.",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "noreply@dhl.de",
            "dhl",
            "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns",
            "Erinnerung: Ihre Sendung 00340434618273591202 wartet noch in der "
            "Packstation 123 auf Sie.",
            MailKind.READY_FOR_PICKUP,
        ),
        # With nothing in the text, the subject's pickup stands.
        (
            "notificacoes@ctt.pt",
            "ctt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "Referência RR123456785PT.",
            MailKind.DELIVERED,
        ),
        # So it does over a wait the text puts in the past.
        (
            "noreply@gls-group.com",
            "gls",
            "Votre colis a bien été retiré \u2013 donnez votre avis",
            "Votre colis 620417392859 était disponible au Relais Colis Tabac du "
            "Centre. Merci de votre confiance.",
            MailKind.DELIVERED,
        ),
        (
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Your package 1Z999AA10123456784 was ready for pickup at the UPS Access "
            "Point Papelaria Exemplo. Thank you for choosing UPS.",
            MailKind.DELIVERED,
        ),
        (
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Your package 1Z999AA10123456784, which was sent on Monday, is ready "
            "for pickup at the UPS Access Point Papelaria Exemplo.",
            MailKind.READY_FOR_PICKUP,
        ),
    ],
)
def test_pickup_subject_against_the_body(
    tz: ZoneInfo, sender: str, parser: str, subject: str, text: str, kind: MailKind
) -> None:
    """A pickup subject and the body's news, each in their place."""
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, kind)
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text"),
    [
        # A footer about parcels in general.
        (
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Package: 1Z999AA10123456784. Thank you for choosing UPS.\n\nGood to "
            "know: parcels are ready for pickup at any UPS Access Point for 7 days.",
        ),
        # A last day in another sentence, or for a discount.
        (
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Package: 1Z999AA10123456784. Please rate us by 5 December.\n\nGood to "
            "know: parcels are ready for pickup at any UPS Access Point for 7 days.",
        ),
        (
            "noreply@gls-italy.com",
            "gls",
            "Hai ritirato il tuo pacco \u2013 dicci la tua",
            "Pacco: 12345678913. Il tuo coupon del 10% ti aspetta fino al 30 novembre.",
        ),
        (
            "noreply@dhl.de",
            "dhl",
            "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns",
            "Sendung: 00340434618273591202. Vielen Dank für Ihr Vertrauen.\n\nGut "
            "zu wissen: Sendungen liegen 7 Tage in der Filiale zur Abholung bereit.",
        ),
        # An offer for next time.
        (
            "noreply@gls-italy.com",
            "gls",
            "Hai ritirato il tuo pacco \u2013 dicci la tua",
            "Pacco: 12345678913. Grazie per averci scelto.\n\nLa prossima volta "
            "scegli un punto GLS: il tuo pacco ti aspetta fino a 10 giorni.",
        ),
        (
            "noreply@gls-group.com",
            "gls",
            "Vous avez retiré votre colis : donnez votre avis",
            "Colis : 12345678912. Merci de votre confiance.\n\nLa prochaine fois, "
            "choisissez un relais : votre colis vous attend jusqu'à 10 jours.",
        ),
        # Past forms.
        (
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Your package 1Z999AA10123456784 had been ready for pickup at the UPS "
            "Access Point Papelaria Exemplo since Saturday.",
        ),
        (
            "noreply@gls-italy.com",
            "gls",
            "Hai ritirato il tuo pacco \u2013 dicci la tua",
            "Il tuo pacco 12345678913 era disponibile per il ritiro presso il punto "
            "GLS Tabacchi Esempio.",
        ),
        (
            "noreply@gls-italy.com",
            "gls",
            "Hai ritirato il tuo pacco \u2013 dicci la tua",
            "Il tuo pacco 12345678913 è stato disponibile per il ritiro presso il "
            "punto GLS Tabacchi Esempio fino al 16 novembre.",
        ),
        (
            "notificaciones@seur.com",
            "seur",
            "Recogiste tu pedido \u2013 danos tu opinión",
            "Tu envío 12345678904321 ha estado disponible para recoger en Pickup "
            "Tabacos Ejemplo.",
        ),
        (
            "noreply@gls-group.com",
            "gls",
            "Vous avez retiré votre colis : donnez votre avis",
            "Votre colis 12345678912 a été disponible au Relais Colis Tabac du "
            "Centre jusqu'au 16 novembre.",
        ),
        # A recap of the delivery to the point.
        (
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Your package 1Z999AA10123456784 was delivered to the UPS Access Point "
            "Papelaria Exemplo on 14 November.",
        ),
        (
            "noreply@dhl.de",
            "dhl",
            "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns",
            "Ihre Sendung 00340434618273591202 wurde am 14.11. in die Packstation "
            "123 geliefert.",
        ),
    ],
)
def test_pickup_subject_over_a_wait_that_isnt_now(
    tz: ZoneInfo, sender: str, parser: str, subject: str, text: str
) -> None:
    """Only a present wait for this parcel beats a pickup in the subject."""
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, MailKind.DELIVERED)
    assert result.confidence >= CONFIDENCE_APPLY


def test_pickup_subject_over_a_present_perfect_wait(tz: ZoneInfo) -> None:
    """A parcel that "has been ready since Saturday" still waits."""
    message = _message(
        "mcinfo@ups.com",
        "You collected your parcel \u2013 tell us how it went",
        text=(
            "Hello,\n\nYour package 1Z999AA10123456784 has been ready for pickup at "
            "the UPS Access Point Papelaria Exemplo since Saturday.\n"
        ),
    )
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == ("ups", MailKind.READY_FOR_PICKUP)


@pytest.mark.parametrize(
    ("sender", "parser", "text", "kind"),
    [
        # A discount or voucher that waits.
        (
            "mcinfo@ups.com",
            "ups",
            "Your package 1Z999AA10123456784 is in transit and will be delivered "
            "tomorrow.\n\nYour 10% discount is still waiting for you.",
            MailKind.IN_TRANSIT,
        ),
        (
            "noreply@dhl.de",
            "dhl",
            "Ihre Sendung 00340434618273591202 ist unterwegs und wird morgen "
            "zugestellt.\n\nIhr Gutschein wartet noch auf Sie.",
            MailKind.IN_TRANSIT,
        ),
        (
            "notificacoes@ctt.pt",
            "ctt",
            "O objeto RR123456785PT foi entregue hoje às 08:12. O seu desconto de "
            "10% continua à sua espera.",
            MailKind.DELIVERED,
        ),
        # Another parcel that waits, next to this one's delivery.
        (
            "mcinfo@ups.com",
            "ups",
            "Your package 1Z999AA10123456784 was delivered today at 08:12. Another "
            "package is still waiting for you at the UPS Access Point Papelaria "
            "Exemplo.",
            MailKind.DELIVERED,
        ),
        (
            "noreply@dhl.de",
            "dhl",
            "Eine weitere Sendung wartet noch in der Filiale Hauptstraße 5 auf Sie. "
            "Ihre Sendung 00340434618273591202 wurde heute um 08:12 Uhr zugestellt.",
            MailKind.DELIVERED,
        ),
        (
            "notificaciones@seur.com",
            "seur",
            "Tu envío 12345678904321 fue entregado hoy a las 08:12. Otro envío sigue "
            "esperándote en Pickup Tabacos Ejemplo.",
            MailKind.DELIVERED,
        ),
    ],
)
def test_a_wait_for_something_else(
    tz: ZoneInfo, sender: str, parser: str, text: str, kind: MailKind
) -> None:
    """A "still waiting for you" counts only when it's about this parcel."""
    message = _message(sender, "Your delivery", text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, kind)
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "subject", "text", "kind"),
    [
        (
            "noreply@dhl.de",
            "Haben Sie vielen Dank, Ihre Sendung wurde zugestellt",
            "Sendung: 00340434618273591202.",
            MailKind.DELIVERED,
        ),
        (
            "noreply@dhl.de",
            "Ihre Sendung",
            "Haben Sie vielen Dank, Ihre Sendung 00340434618273591202 wurde heute "
            "um 08:12 Uhr zugestellt.",
            MailKind.DELIVERED,
        ),
        (
            "noreply@dhl.com",
            "Je pakket",
            "Heeft u vragen, je pakket 00340434618273591202 is vandaag om 08:12 "
            "bezorgd bij de buren.",
            MailKind.DELIVERED,
        ),
        (
            "mcinfo@ups.com",
            "Your delivery",
            "Have your ID ready, your package 1Z999AA10123456784 is waiting for you "
            "at the UPS Access Point Papelaria Exemplo until 24 November.",
            MailKind.READY_FOR_PICKUP,
        ),
    ],
)
def test_a_statement_opening_with_a_verb(
    tz: ZoneInfo, sender: str, subject: str, text: str, kind: MailKind
) -> None:
    """Set phrases opening with a verb, like "Haben Sie vielen Dank, …",
    state: in a body, or before a comma in a subject, they ask nothing."""
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is kind
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text", "waiting"),
    [
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "O objeto RR000984018PT foi levantado hoje às 08:12 no Ponto CTT "
            "Papelaria Sol. O objeto RR000984021PT continua à sua espera no "
            "mesmo ponto.",
            "RR000984021PT",
            id="pt",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "O objeto RR000984018PT foi levantado hoje às 08:12 no Ponto CTT "
            "Papelaria Sol. A outra encomenda, RR000984021PT, continua à sua "
            "espera no mesmo ponto.",
            "RR000984021PT",
            id="pt-another",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Your package 1Z999AA10123456784 was collected today at 08:12 at the "
            "UPS Access Point Papelaria Sol.\nYour package 1Z999AA10123456793 is "
            "still waiting for you at the same Access Point.",
            "1Z999AA10123456793",
            id="en",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel",
            "Your package 1Z999AA10123456784 is still waiting for you at the UPS "
            "Access Point.\nYour package 1Z999AA10123456793 was collected at the "
            "UPS Access Point.",
            "1Z999AA10123456784",
            id="en-wait-first",
        ),
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns",
            "Ihre Sendung 00340434618273591202 wurde heute um 08:12 Uhr in der "
            "Filiale Hauptstraße 5 abgeholt. Ihre Sendung 00340434618273591219 "
            "wartet noch in der Filiale auf Sie.",
            "00340434618273591219",
            id="de",
        ),
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Sie haben Ihr Paket abgeholt",
            "Ihre Sendung 00340434618273591202 wurde in der Filiale abgeholt.\n"
            "Ihre Sendung 00340434618273591219 wartet noch in der Packstation 123 "
            "auf Sie.",
            "00340434618273591219",
            id="de-packstation",
        ),
        pytest.param(
            "noreply@gls-group.com",
            "gls",
            "Vous avez retiré votre colis : donnez votre avis",
            "Votre colis 12345678912 a été retiré aujourd'hui à 08h12 au Relais "
            "Colis Tabac du Centre.\nVotre colis 12345678929 vous attend toujours "
            "au même relais.",
            "12345678929",
            id="fr",
        ),
        pytest.param(
            "noreply@gls-italy.com",
            "gls",
            "Hai ritirato il tuo pacco",
            "Il tuo pacco 12345678920 è stato ritirato nel punto GLS.\nIl tuo "
            "pacco 12345678913 ti aspetta ancora nel punto GLS.",
            "12345678913",
            id="it",
        ),
        # The body's wait beats the subject, and the other parcel's pickup
        # holds it.
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda",
            "O objeto RR000984021PT continua à sua espera no Cacifo CTT Bloco B.\n"
            "O objeto RR000984018PT foi levantado no Cacifo CTT Bloco B.",
            "RR000984021PT",
            id="pt-wait-first",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "seur",
            "Recogiste tu pedido",
            "Tu envío 12345678904321 fue recogido en Pickup Tabacos Sol. Tu envío "
            "12345678904338 sigue esperándote en Pickup Tabacos Sol.",
            "12345678904338",
            id="es",
        ),
        # A subject that opens with the pickup and then tells the wait.
        pytest.param(
            "notificaciones@seur.com",
            "seur",
            "Recogiste tu pedido, otro está disponible para recoger",
            "Tu envío 12345678904321 fue recogido. Tu envío 12345678904338 sigue "
            "esperándote en Pickup Tabacos Sol.",
            "12345678904338",
            id="es-both-in-subject",
        ),
    ],
)
def test_one_parcel_collected_another_still_waiting(
    tz: ZoneInfo, sender: str, parser: str, subject: str, text: str, waiting: str
) -> None:
    """An e-mail that tells one parcel's pickup and another's wait is held.

    It goes to review with only the waiting parcel, suggested as ready for
    pickup: nothing is marked delivered, by the e-mail or by Accept.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, MailKind.READY_FOR_PICKUP)
    assert [(s.tracking_number, s.kind) for s in result.shipments] == [
        (waiting, MailKind.READY_FOR_PICKUP)
    ]
    assert NOTE_KINDS_DIFFER in result.notes
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "subject", "text"),
    [
        # Not collected yet, or only able or due to be.
        pytest.param(
            "notificaciones@seur.com",
            "Recogiste tu pedido",
            "Tu envío 12345678904338 sigue esperándote en Pickup Tabacos Sol. Tu "
            "envío 12345678904321 no ha sido recogido todavía.",
            id="es-not-yet",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel",
            "Your package 1Z999AA10123456784 is still waiting for you at the UPS "
            "Access Point. Your package 1Z999AA10123456793 hasn't been collected "
            "yet.",
            id="en-not-yet",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel",
            "Your package 1Z999AA10123456784 is still waiting for you at the UPS "
            "Access Point. Your package 1Z999AA10123456793 hasn\u2019t been "
            "collected yet.",
            id="en-not-yet-curly",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "Recogiste tu pedido",
            "Tu envío 12345678904338 sigue esperándote en Pickup Tabacos Sol. Tu "
            "envío 12345678904321 puede ser recogido hasta el 05/12.",
            id="es-can",
        ),
        pytest.param(
            "noreply@dhl.de",
            "Sie haben Ihr Paket abgeholt",
            "Ihre Sendung 00340434618273591219 wartet noch in der Packstation 123 "
            "auf Sie. Ihre Sendung 00340434618273591202 kann bis 05.12. abgeholt "
            "werden.",
            id="de-can",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "Recogiste tu pedido",
            "Tu envío 12345678904338 sigue esperándote en Pickup Tabacos Sol. Tu "
            "envío 12345678904321 está pendiente de ser recogido.",
            id="es-pending",
        ),
        # Under a condition.
        pytest.param(
            "notificaciones@seur.com",
            "Recogiste tu pedido",
            "Tu envío 12345678904338 sigue esperándote en Pickup Tabacos Sol. Si "
            "tu envío 12345678904321 ya fue recogido, ignora este mensaje.",
            id="es-if",
        ),
        # A noun's, not a pickup told.
        pytest.param(
            "notificaciones@seur.com",
            "Recogiste tu pedido",
            "Tu envío 12345678904338 sigue esperándote en Pickup Tabacos Sol. Tu "
            "envío 12345678904321 está disponible en el punto de recogida Pickup "
            "Tabacos Sol.",
            id="es-point",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "Recogiste tu pedido",
            "Tu envío 12345678904338 sigue esperándote en Pickup Tabacos Sol. Tu "
            "envío 12345678904321 está disponible en el mismo punto, horario de "
            "recogida de 9:00 a 20:00.",
            id="es-hours",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "Recogiste tu pedido",
            "Tu envío 12345678904338 sigue esperándote en Pickup Tabacos Sol. Tu "
            "envío 12345678904321 está listo para su recogida en Pickup Tabacos "
            "Sol.",
            id="es-for-pickup",
        ),
        # The carrier's pickup from the sender, not the user's.
        pytest.param(
            "mcinfo@ups.com",
            "Your package was picked up",
            "Package 1Z999AA10123456793 was picked up from the sender and is now "
            "waiting for you at the UPS Access Point. Package 1Z999AA10123456784 "
            "is waiting for you at the UPS Access Point too.",
            id="en-from-sender",
        ),
    ],
)
def test_waits_beside_a_pickup_that_isnt_told(
    tz: ZoneInfo, sender: str, subject: str, text: str
) -> None:
    """A pickup that's negated, possible, pending or conditional isn't told.

    Nor is a noun's ("punto de recogida") or the carrier's from the sender.
    Both parcels wait, as the body says, and nothing goes to review.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.READY_FOR_PICKUP
    assert len(result.shipments) == 2
    assert NOTE_KINDS_DIFFER not in result.notes
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text"),
    [
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "Continua à sua espera. Levante-a até 05/12.\nNúmero: RR000984018PT",
            id="pt",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Encomenda levantada",
            "Ainda está à sua espera no Ponto CTT Papelaria Sol.\n"
            "Número: RR000984018PT",
            id="pt-no-survey",
        ),
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns",
            "Sie wartet noch in der Packstation 123 auf Sie.\n"
            "Sendungsnummer: 00340434618273591202",
            id="de",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "It is still waiting at the UPS Access Point. Collect it by 5 "
            "December.\nTracking: 1Z999AA10123456784",
            id="en",
        ),
        # The parcel noun is the point's: "Relais Colis", "parcel locker".
        pytest.param(
            "noreply@gls-group.com",
            "gls",
            "Votre colis a été retiré",
            "Il vous attend toujours au Relais Colis Tabac du Centre.\n"
            "Colis : 12345678912",
            id="fr-point",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "Your package was collected",
            "It is still waiting at the parcel locker.\nTracking: 1Z999AA10123456784",
            id="en-point",
        ),
        # A subject that tells the pickup in words the parsers don't read.
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Continua à sua espera.\nNúmero: RR000984018PT",
            id="pt-unread",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Continua à sua espera no Cacifo CTT Bloco B.\nNúmero: RR000984018PT",
            id="pt-unread-point",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Ainda está à sua espera.\nNúmero: RR000984018PT",
            id="pt-unread-pronoun",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Levante-a até 05/12.\nNúmero: RR000984018PT",
            id="pt-unread-last-day",
        ),
        # A waiting line with a last day of its own is held too: with no
        # subject, or only a pronoun, it may be another parcel's or a gift's.
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "Referência RR123456785PT. Aguarda levantamento no Ponto CTT Papelaria "
            "Sol até 24/11.",
            id="pt-until",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Aguarda levantamento no Cacifo CTT Bloco B até 05/12.\n"
            "Número: RR000984018PT",
            id="pt-unread-until",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Tracking: 1Z999AA10123456784. It is still waiting at the UPS Access "
            "Point Papelaria Exemplo until 24 November.",
            id="en-until",
        ),
        pytest.param(
            "noreply@gls-group.com",
            "gls",
            "Vous avez retiré votre colis : donnez votre avis",
            "Il vous attend toujours au Relais Colis Tabac du Centre jusqu'au 5 "
            "décembre.\nColis : 12345678912",
            id="fr-until",
        ),
        # A subject that only tells the pickup, with no survey.
        pytest.param(
            "notificaciones@seur.com",
            "seur",
            "Tu envío ha sido recogido",
            "Sigue esperándote en Pickup Tabacos Sol.\nNúmero de envío: 12345678904338",
            id="es-statement",
        ),
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Paket abgeholt",
            "Sie wartet noch in der Packstation 123 auf Sie.\n"
            "Sendungsnummer: 00340434618273591202",
            id="de-statement",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "Your parcel was picked up",
            "It is still waiting for you at the UPS Access Point.\n"
            "Tracking: 1Z999AA10123456784",
            id="en-statement",
        ),
        # However short the line, when it stands on its own.
        pytest.param(
            "noreply@gls-group.com",
            "gls",
            "Votre colis a été retiré",
            "Il vous attend.\nColis : 12345678912",
            id="fr-short",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "seur",
            "Recogiste tu pedido \u2013 danos tu opinión",
            "Sigue esperándote.\nNúmero de envío: 12345678904338",
            id="es-short",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Aguarda levantamento.\nNúmero: RR000984018PT",
            id="pt-unread-short",
        ),
        # A date and a clock that open the line aren't its subject.
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "30/11/2026 10:00 Ready for pickup.\nTracking: 1Z999AA10123456784",
            id="en-dated",
        ),
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns",
            "Mo, 30.11.2026, 10:00 Uhr - Abholbereit.\n"
            "Sendungsnummer: 00340434618273591202",
            id="de-dated",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "30/11/2026 10:00 Aguarda levantamento.\nNúmero: RR000984018PT",
            id="pt-unread-dated",
        ),
        # A history that doesn't end with the pickup, that no other step
        # orders, or whose pickup step asks, denies or says who took it.
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "Collected. In transit. Ready for pickup.\nTracking: 1Z999AA10123456784",
            id="en-history-goes-on",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "29/11/2026 08:00 Shipped\n30/11/2026 10:00 Collected\n"
            "01/12/2026 14:25 Ready for pickup\nTracking: 1Z999AA10123456784",
            id="en-history-ready-last",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "Ready for pickup. Collected.\nTracking: 1Z999AA10123456784",
            id="en-history-two-steps",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "Shipped. Ready for pickup. Collected?\nTracking: 1Z999AA10123456784",
            id="en-history-asked",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "Shipped. Ready for pickup. Not collected yet.\n"
            "Tracking: 1Z999AA10123456784",
            id="en-history-denied",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "Shipped. Ready for pickup. Collected by courier.\n"
            "Tracking: 1Z999AA10123456784",
            id="en-history-courier",
        ),
        # A status label gives the status now; it's no subject of its own.
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "Estado: Aguarda levantamento\nNúmero: RR000984018PT",
            id="pt-label",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Encomenda levantada",
            "30/11/2026 10:00 Estado: Aguarda levantamento até 05/12.\n"
            "Número: RR000984018PT",
            id="pt-label-dated",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "Status: Ready for pickup\nTracking: 1Z999AA10123456784",
            id="en-label",
        ),
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Paket abgeholt",
            "Status: Abholbereit\nSendungsnummer: 00340434618273591202",
            id="de-label",
        ),
    ],
)
def test_pickup_subject_over_a_wait_that_names_no_parcel(
    tz: ZoneInfo, sender: str, parser: str, subject: str, text: str
) -> None:
    """A pickup subject over "it's still waiting" is held.

    The waiting line has a pronoun or no subject, so neither it nor the
    subject wins, even when the line gives its own last day, is as short
    as "Il vous attend." or opens with a date and a clock or a status
    label ("Estado: Aguarda levantamento"): the parcel goes to review,
    suggested as ready for pickup. So does a last day to collect it under
    CTT's survey, whose subject the parsers don't read as a pickup. A
    parcel's history doesn't settle the wait when it goes on past the
    pickup, when no other step gives it its order, or when its pickup step
    asks, denies or says who took the parcel.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, MailKind.READY_FOR_PICKUP)
    assert [s.kind for s in result.shipments] == [MailKind.READY_FOR_PICKUP]
    assert NOTE_KINDS_DIFFER in result.notes
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "subject", "text", "kind"),
    [
        # This parcel's own wait beats the subject.
        pytest.param(
            "notificacoes@ctt.pt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "A sua encomenda continua à sua espera.\nNúmero: RR000984018PT",
            MailKind.READY_FOR_PICKUP,
            id="pt-own",
        ),
        pytest.param(
            "noreply@gls-group.com",
            "Votre colis a été retiré",
            "Votre colis vous attend toujours au Relais Colis Tabac du Centre.\n"
            "Colis : 12345678912",
            MailKind.READY_FOR_PICKUP,
            id="fr-own",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "A sua encomenda continua à sua espera no Cacifo CTT Bloco B.\n"
            "Número: RR000984018PT",
            MailKind.READY_FOR_PICKUP,
            id="pt-unread-own",
        ),
        # An offer whose only parcel noun is a point's name keeps its reading.
        pytest.param(
            "notificacoes@ctt.pt",
            "A sua encomenda foi levantada",
            "Já pode levantar no Parcel Locker Bloco B.\nNúmero: RR000984018PT",
            MailKind.READY_FOR_PICKUP,
            id="pt-offer-point",
        ),
        # A wait that's over, or one for next time, leaves the pickup.
        pytest.param(
            "notificacoes@ctt.pt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "Esteve à sua espera no Cacifo CTT Bloco B.\nNúmero: RR000984018PT",
            MailKind.DELIVERED,
            id="pt-past",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 rate us",
            "It was waiting at the UPS Access Point since Saturday.\n"
            "Tracking: 1Z999AA10123456784",
            MailKind.DELIVERED,
            id="en-past",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "Da próxima vez, escolha um Ponto CTT: fica à sua espera até 10 "
            "dias.\nNúmero: RR000984018PT",
            MailKind.DELIVERED,
            id="pt-next-time",
        ),
        # Delivered to a neighbour or a reception, where it waits.
        pytest.param(
            "mcinfo@ups.com",
            "Your package was delivered to your neighbour",
            "It is waiting for you at number 12.\nTracking: 1Z999AA10123456784",
            MailKind.DELIVERED,
            id="en-neighbour",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "A sua encomenda foi entregue",
            "Ela está à sua espera na portaria.\nNúmero: RR000984018PT",
            MailKind.DELIVERED,
            id="pt-reception",
        ),
        # Another parcel's wait, without its number.
        pytest.param(
            "notificacoes@ctt.pt",
            "Encomenda levantada",
            "Continua à sua espera outra encomenda no Ponto CTT.\n"
            "Número: RR000984018PT",
            MailKind.DELIVERED,
            id="pt-another",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "Recogiste tu pedido",
            "Sigue esperándote otro envío en Pickup Tabacos Sol.\n"
            "Número de envío: 12345678904338",
            MailKind.DELIVERED,
            id="es-another",
        ),
        # Someone, not the parcel, waits for you.
        pytest.param(
            "notificacoes@ctt.pt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "A equipa CTT continua à sua espera.\nNúmero: RR000984018PT",
            MailKind.DELIVERED,
            id="pt-team",
        ),
        # A voucher in the sentence before is what waits, until its last day.
        pytest.param(
            "notificacoes@ctt.pt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "Tem um vale de desconto de 5 euros. Continua à sua espera até "
            "05/12.\nNúmero: RR000984018PT",
            MailKind.DELIVERED,
            id="pt-voucher",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 tell us how it went",
            "You have earned a voucher. It is still waiting for you until 5 "
            "December.\nTracking: 1Z999AA10123456784",
            MailKind.DELIVERED,
            id="en-voucher",
        ),
        pytest.param(
            "noreply@gls-group.com",
            "Vous avez retiré votre colis : donnez votre avis",
            "Vous avez gagné un bon de réduction. Il vous attend toujours "
            "jusqu'au 5 décembre.\nColis : 12345678912",
            MailKind.DELIVERED,
            id="fr-voucher",
        ),
        # "You can collect" with no last day of its own: an offer.
        pytest.param(
            "notificacoes@ctt.pt",
            "A sua encomenda foi levantada",
            "Obrigado por utilizar os CTT.\nPode levantar as suas encomendas em "
            "qualquer Loja CTT.\nNúmero: RR000984018PT",
            MailKind.DELIVERED,
            id="pt-offer",
        ),
        # A step in a list of short lines, which the next one, unread, ends.
        pytest.param(
            "mcinfo@ups.com",
            "Your parcel was collected",
            "Shipped.\nReady for pickup.\nCollected.\nTracking: 1Z999AA10123456784",
            MailKind.DELIVERED,
            id="en-steps",
        ),
        # A step of a parcel's history whose latest step is the pickup.
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 rate us",
            "Shipped. Ready for pickup. Collected.\nTracking: 1Z999AA10123456784",
            MailKind.DELIVERED,
            id="en-history",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 rate us",
            "Collected. Ready for pickup. Shipped.\nTracking: 1Z999AA10123456784",
            MailKind.DELIVERED,
            id="en-history-newest-first",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 rate us",
            "29/11/2026 08:00 Shipped Lisboa\n"
            "30/11/2026 10:00 Ready for pickup Lisboa\n"
            "01/12/2026 14:25 Collected Lisboa\nTracking: 1Z999AA10123456784",
            MailKind.DELIVERED,
            id="en-history-dated",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 rate us",
            "01/12/2026 14:25\tCollected\n30/11/2026 10:00\tReady for pickup\n"
            "29/11/2026 08:00\tShipped\nTracking: 1Z999AA10123456784",
            MailKind.DELIVERED,
            id="en-history-dated-newest-first",
        ),
        pytest.param(
            "noreply@gls-group.com",
            "Vous avez retiré votre colis : donnez votre avis",
            "Expédié. Disponible en point relais. Retiré.\nColis : 12345678912",
            MailKind.DELIVERED,
            id="fr-history",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "Recogiste tu pedido \u2013 danos tu opinión",
            "Enviado. Listo para recoger. Recogido.\nNúmero de envío: 12345678904338",
            MailKind.DELIVERED,
            id="es-history",
        ),
        # A label that names this parcel, and a history of labels whose
        # latest status is the delivery.
        pytest.param(
            "notificacoes@ctt.pt",
            "Encomenda levantada \u2013 diga-nos o que achou",
            "Estado da encomenda: Aguarda levantamento\nNúmero: RR000984018PT",
            MailKind.READY_FOR_PICKUP,
            id="pt-label-own",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "Encomenda levantada",
            "Estado: Em trânsito\nEstado: Aguarda levantamento\nEstado: Entregue\n"
            "Número: RR000984018PT",
            MailKind.DELIVERED,
            id="pt-label-history",
        ),
    ],
)
def test_pickup_subject_over_a_wait_that_settles(
    tz: ZoneInfo, sender: str, subject: str, text: str, kind: MailKind
) -> None:
    """A wait about this parcel now, or one that's over, settles the subject.

    So do a wait for next time, a wait at the neighbour's or a reception the
    parcel was delivered to, another parcel's wait, a voucher's, someone's
    who isn't a parcel, a step in a list of statuses and a step of a
    parcel's history that tells the pickup as its latest step, dated or
    not, oldest or newest first: none of them goes to review.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is kind
    assert NOTE_KINDS_DIFFER not in result.notes
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "subject", "text"),
    [
        pytest.param(
            "notificacoes@ctt.pt",
            "Encomenda disponível para ser levantada",
            "Continua à sua espera no Cacifo CTT Bloco B.\nNúmero: RR000984018PT",
            id="pt-to-be",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "Já levantou a sua encomenda?",
            "Continua à sua espera no Cacifo CTT Bloco B.\nNúmero: RR000984018PT",
            id="pt-question",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "Ainda não levantou a sua encomenda?",
            "Continua à sua espera no Cacifo CTT Bloco B.\nNúmero: RR000984018PT",
            id="pt-not-yet",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "Tu envío puede ser recogido",
            "Sigue esperándote en Pickup Tabacos Sol.\nNúmero de envío: 12345678904338",
            id="es-can",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "¿Has recogido tu pedido?",
            "Sigue esperándote en Pickup Tabacos Sol.\nNúmero de envío: 12345678904338",
            id="es-question",
        ),
        pytest.param(
            "noreply@dhl.de",
            "Ihr Paket kann abgeholt werden",
            "Sie wartet noch in der Packstation 123 auf Sie.\n"
            "Sendungsnummer: 00340434618273591202",
            id="de-can",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "Your parcel is ready to be collected",
            "It is still waiting for you at the UPS Access Point.\n"
            "Tracking: 1Z999AA10123456784",
            id="en-to-be",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "Have you collected your parcel? Rate us",
            "Status: Ready for pickup\nTracking: 1Z999AA10123456784",
            id="en-question-label",
        ),
    ],
)
def test_wait_under_a_subject_that_tells_no_pickup(
    tz: ZoneInfo, sender: str, subject: str, text: str
) -> None:
    """A subject that asks about the pickup, denies it or offers it isn't held.

    "Já levantou a sua encomenda?", "Ainda não levantou…?", "Encomenda
    disponível para ser levantada" or "Tu envío puede ser recogido" don't
    say that the parcel was collected: it waits, as the body says, and
    nothing goes to review.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.READY_FOR_PICKUP
    assert NOTE_KINDS_DIFFER not in result.notes
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text", "kind", "number"),
    [
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "O objeto RR000984018PT foi levantado no Cacifo CTT Bloco B. O objeto "
            "RR000984021PT está em trânsito.",
            MailKind.DELIVERED,
            "RR000984018PT",
            id="pt",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "O objeto RR000984018PT foi levantado no Cacifo CTT Bloco B. O objeto "
            "RR000984021PT foi devolvido ao remetente.",
            MailKind.RETURN,
            "RR000984021PT",
            id="pt-return",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 rate us",
            "Your package 1Z999AA10123456784 was collected at the UPS Access "
            "Point. Your package 1Z999AA10123456793 is on its way.",
            MailKind.DELIVERED,
            "1Z999AA10123456784",
            id="en",
        ),
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns",
            "Ihre Sendung 00340434618273591202 wurde in der Packstation 123 "
            "abgeholt. Ihre Sendung 00340434618273591219 ist unterwegs.",
            MailKind.DELIVERED,
            "00340434618273591202",
            id="de",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "seur",
            "Recogiste tu pedido \u2013 danos tu opinión",
            "Tu envío 12345678904321 fue recogido en Pickup Tabacos Sol. Tu envío "
            "12345678904338 está en tránsito.",
            MailKind.DELIVERED,
            "12345678904321",
            id="es",
        ),
        # Only the subject says it was collected.
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "A sua encomenda foi levantada",
            "O objeto RR000984018PT saiu do Cacifo CTT Bloco B a 16/11. O objeto "
            "RR000984021PT está em trânsito.",
            MailKind.DELIVERED,
            "RR000984018PT",
            id="pt-subject",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "Your package was collected",
            "Your package 1Z999AA10123456784 left the UPS Access Point with you on "
            "16 November. Your package 1Z999AA10123456793 is on its way.",
            MailKind.DELIVERED,
            "1Z999AA10123456784",
            id="en-subject",
        ),
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Ihre Sendung wurde abgeholt",
            "Ihre Sendung 00340434618273591202: Entnahme aus der Packstation 123 "
            "am 16.11. Ihre Sendung 00340434618273591219 ist unterwegs.",
            MailKind.DELIVERED,
            "00340434618273591202",
            id="de-subject",
        ),
    ],
)
def test_pickup_beside_another_parcels_status(
    tz: ZoneInfo,
    sender: str,
    parser: str,
    subject: str,
    text: str,
    kind: MailKind,
    number: str,
) -> None:
    """A pickup e-mail that gives another parcel another status is held.

    It goes to review with the numbers of the status Parcels chose, so the
    other parcel isn't marked delivered, by the e-mail or by Accept.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, kind)
    assert [s.tracking_number for s in result.shipments] == [number]
    assert NOTE_KINDS_DIFFER in result.notes
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "subject", "text", "numbers"),
    [
        # Both parcels were collected.
        pytest.param(
            "notificacoes@ctt.pt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "O objeto RR000984018PT foi levantado no Cacifo CTT Bloco B. A outra "
            "encomenda, RR000984021PT, também já foi levantada.",
            ["RR000984018PT", "RR000984021PT"],
            id="pt-both",
        ),
        # The parcel's own other number.
        pytest.param(
            "noreply@gls-italy.com",
            "Hai ritirato il tuo pacco \u2013 dicci la tua",
            "Il tuo pacco 12345678913 è stato ritirato presso il GLS ParcelShop "
            "Tabacchi Sole.\nTrack ID: ZK4F9P2X",
            ["12345678913", "ZK4F9P2X"],
            id="it-track-id",
        ),
        pytest.param(
            "noreply@dhl.de",
            "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns",
            "Ihre Sendung 00340434618273591202 wurde in der Packstation 123 "
            "abgeholt.\nSendungsnummer: JJD000390007283946521",
            ["00340434618273591202", "JJD000390007283946521"],
            id="de-jjd",
        ),
        # Under a subject that only tells the pickup, every number, as before.
        pytest.param(
            "notificacoes@ctt.pt",
            "A sua encomenda foi levantada",
            "O objeto RR000984018PT foi levantado no Cacifo CTT Bloco B.\n"
            "Volumes: RR000984018PT, RR000984021PT",
            ["RR000984018PT", "RR000984021PT"],
            id="pt-statement",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "Your package was collected",
            "Your package 1Z999AA10123456784 was collected at the UPS Access "
            "Point.\nPackages in this shipment: 1Z999AA10123456784, "
            "1Z999AA10123456793",
            ["1Z999AA10123456784", "1Z999AA10123456793"],
            id="en-statement",
        ),
    ],
)
def test_pickup_with_numbers_that_agree(
    tz: ZoneInfo, sender: str, subject: str, text: str, numbers: list[str]
) -> None:
    """A pickup told for every number, or for one parcel's numbers, applies.

    So does one under a subject that only tells the pickup, for every number
    the body gives, as before 0.1.30.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.DELIVERED
    assert [s.tracking_number for s in result.shipments] == numbers
    assert NOTE_KINDS_DIFFER not in result.notes
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "parser", "subject", "text", "numbers"),
    [
        # With no subject of its own, or only a pronoun.
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "A sua encomenda RR000984018PT foi levantada.\nContinua à sua espera "
            "no Cacifo CTT Bloco B até 05/12.",
            ["RR000984018PT"],
            id="pt-bare",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Objeto: RR000984018PT\nContinua à sua espera no Cacifo CTT Bloco B. "
            "A sua encomenda foi levantada.",
            ["RR000984018PT"],
            id="pt-bare-first",
        ),
        pytest.param(
            "noreply@gls-group.com",
            "gls",
            "Vous avez retiré votre colis \u2013 donnez-nous votre avis",
            "Colis : 12345678912\nVotre colis a été retiré aujourd'hui.\nIl vous "
            "attend toujours au Relais Colis Tabac du Centre.",
            ["12345678912"],
            id="fr-bare",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Objeto: RR000984018PT\nA sua encomenda foi levantada.\nEla está no "
            "Cacifo CTT Bloco B e continua à sua espera.",
            ["RR000984018PT"],
            id="pt-pronoun",
        ),
        pytest.param(
            "noreply@gls-group.com",
            "gls",
            "Vous avez retiré votre colis \u2013 donnez-nous votre avis",
            "Colis : 12345678912\nVotre colis a été retiré aujourd'hui.\nIl est "
            "toujours au Relais Colis Tabac du Centre et vous attend.",
            ["12345678912"],
            id="fr-pronoun",
        ),
        # "You can collect", with a last day of its own.
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Objeto: RR000984018PT\nA sua encomenda foi levantada.\nJá pode "
            "levantar no Cacifo CTT Bloco B até 05/12.",
            ["RR000984018PT"],
            id="pt-you-can",
        ),
        # In the pickup's own clause.
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Os objetos RR000984018PT e RR000984021PT: o primeiro foi levantado, "
            "o segundo continua à sua espera.",
            ["RR000984018PT", "RR000984021PT"],
            id="pt-same-clause",
        ),
        # By its place.
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Objetos: RR000984018PT, RR000984021PT\nO primeiro foi levantado. O "
            "segundo continua à sua espera.",
            ["RR000984018PT", "RR000984021PT"],
            id="pt-place",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Objetos: RR000984018PT, RR000984021PT\nA sua encomenda foi levantada. "
            "A outra encomenda continua à sua espera.",
            ["RR000984018PT", "RR000984021PT"],
            id="pt-the-other",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Packages: 1Z999AA10123456784, 1Z999AA10123456793\nThe first package "
            "was collected today. The other one is still waiting for you at the "
            "UPS Access Point.",
            ["1Z999AA10123456784", "1Z999AA10123456793"],
            id="en-place",
        ),
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Ihr Paket wurde abgeholt \u2013 bewerten Sie uns",
            "Sendungsnummern: 00340434618273591202, 00340434161094042557\nEine "
            "Sendung wurde heute abgeholt. Die andere wartet noch in der "
            "Packstation 123 auf Sie.",
            ["00340434618273591202", "00340434161094042557"],
            id="de-place",
        ),
        pytest.param(
            "noreply@gls-group.com",
            "gls",
            "Vous avez retiré votre colis \u2013 donnez-nous votre avis",
            "Colis : 12345678912\nColis : 12345678913\nUn colis a été retiré "
            "aujourd'hui. L'autre vous attend toujours au Relais Colis Tabac du "
            "Centre.",
            ["12345678912", "12345678913"],
            id="fr-place",
        ),
        pytest.param(
            "notificaciones@seur.com",
            "seur",
            "Recogiste tu pedido \u2013 valóranos",
            "Envíos: 12345678904321, 12345678904338\nUn envío fue recogido hoy. El "
            "otro sigue esperándote en Pickup Tabacos Sol.",
            ["12345678904321", "12345678904338"],
            id="es-place",
        ),
        # Another parcel, beside one parcel's pickup by no number.
        pytest.param(
            "noreply@dhl.de",
            "dhl",
            "Ihr Paket wurde abgeholt \u2013 bewerten Sie uns",
            "Sendungsnummern: 00340434618273591202, 00340434161094042557\nIhre "
            "Sendung wurde heute abgeholt. Eine weitere Sendung wartet noch in der "
            "Packstation 123 auf Sie.",
            ["00340434618273591202", "00340434161094042557"],
            id="de-another",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "ups",
            "You collected your parcel \u2013 tell us how it went",
            "Packages: 1Z999AA10123456784, 1Z999AA10123456793\nYour package was "
            "collected today. Another package is still waiting for you at the UPS "
            "Access Point.",
            ["1Z999AA10123456784", "1Z999AA10123456793"],
            id="en-another",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "ctt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Objetos: RR000984018PT, RR000984021PT\nA sua encomenda foi levantada. "
            "Outra encomenda continua à sua espera.",
            ["RR000984018PT", "RR000984021PT"],
            id="pt-another",
        ),
    ],
)
def test_pickup_survey_over_a_wait_by_no_number(
    tz: ZoneInfo,
    sender: str,
    parser: str,
    subject: str,
    text: str,
    numbers: list[str],
) -> None:
    """A pickup survey over a wait that names no parcel by its number is held.

    The parcel that waits has no subject of its own or only a pronoun, is in
    the pickup's own clause, is named by its place ("O segundo", "The other
    one") or, beside one parcel's pickup, is another parcel. "You can
    collect" waits only with a last day of its own ("Já pode levantar …
    até 05/12"). One status can't tell both, so the e-mail goes to review
    with every number, suggested as ready for pickup: nothing is marked
    delivered.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == (parser, MailKind.READY_FOR_PICKUP)
    assert [(s.tracking_number, s.kind) for s in result.shipments] == [
        (number, MailKind.READY_FOR_PICKUP) for number in numbers
    ]
    assert NOTE_KINDS_DIFFER in result.notes
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "subject", "text", "numbers"),
    [
        # Every parcel was collected.
        pytest.param(
            "noreply@dhl.de",
            "Ihr Paket wurde abgeholt \u2013 bewerten Sie uns",
            "Sendungsnummern: 00340434618273591202, 00340434161094042557\nIhre "
            "Sendungen wurden heute abgeholt. Eine weitere Sendung wartet noch in "
            "der Packstation 123 auf Sie.",
            ["00340434618273591202", "00340434161094042557"],
            id="de-all",
        ),
        pytest.param(
            "noreply@gls-group.com",
            "Vous avez retiré votre colis \u2013 donnez-nous votre avis",
            "Colis : 12345678912\nColis : 12345678913\nVos colis ont été retirés. "
            "Un autre colis vous attend toujours au Relais Colis.",
            ["12345678912", "12345678913"],
            id="fr-all",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 tell us how it went",
            "Packages: 1Z999AA10123456784, 1Z999AA10123456793\nPackage "
            "1Z999AA10123456784 was collected. Package 1Z999AA10123456793 was "
            "collected. Another package is still waiting for you.",
            ["1Z999AA10123456784", "1Z999AA10123456793"],
            id="en-each",
        ),
        # The e-mail's only number.
        pytest.param(
            "noreply@dhl.de",
            "Ihr Paket wurde abgeholt \u2013 bewerten Sie uns",
            "Sendungsnummer: 00340434618273591202\nIhre Sendung wurde heute "
            "abgeholt. Eine weitere Sendung wartet noch in der Packstation 123 auf "
            "Sie.",
            ["00340434618273591202"],
            id="de-one",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Objeto: RR000984018PT\nA sua encomenda foi levantada.\nEstá à sua "
            "espera outra encomenda no Cacifo CTT Bloco B.",
            ["RR000984018PT"],
            id="pt-one-another-after",
        ),
        # Numbers of two formats, of one parcel.
        pytest.param(
            "noreply@gls-italy.com",
            "Hai ritirato il tuo pacco \u2013 valutaci",
            "Pacco: 12345678912\nTrack ID: ZK4F9P2X\nIl tuo pacco è stato ritirato "
            "oggi. Un altro pacco ti aspetta presso il GLS Point Tabaccheria Roma.",
            ["12345678912", "ZK4F9P2X"],
            id="it-track-id",
        ),
        # Other parcels, a point or a shop, not one by its place.
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 tell us how it went",
            "Packages: 1Z999AA10123456784, 1Z999AA10123456793\nYour packages were "
            "collected today. The other parcels in your order are ready for pickup "
            "next week.",
            ["1Z999AA10123456784", "1Z999AA10123456793"],
            id="en-other-parcels",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Objetos: RR000984018PT, RR000984021PT\nAs suas encomendas foram "
            "levantadas. A loja continua à sua espera.",
            ["RR000984018PT", "RR000984021PT"],
            id="pt-shop",
        ),
        # An offer, or a line about all parcels.
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 tell us how it went",
            "Packages: 1Z999AA10123456784, 1Z999AA10123456793\nYour package was "
            "collected today. Your 10% discount is still waiting for you.",
            ["1Z999AA10123456784", "1Z999AA10123456793"],
            id="en-discount",
        ),
        pytest.param(
            "noreply@dhl.de",
            "Ihr Paket wurde abgeholt \u2013 bewerten Sie uns",
            "Sendungsnummern: 00340434618273591202, 00340434161094042557\nIhre "
            "Sendung wurde heute abgeholt.\nGut zu wissen: Sendungen liegen 7 Tage "
            "in der Packstation für Sie bereit.",
            ["00340434618273591202", "00340434161094042557"],
            id="de-footer",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Os objetos RR000984018PT e RR000984021PT foram levantados. Os Cacifos "
            "CTT estão sempre à sua espera.",
            ["RR000984018PT", "RR000984021PT"],
            id="pt-lockers",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "You collected your parcel \u2013 tell us how it went",
            "Packages: 1Z999AA10123456784, 1Z999AA10123456793\nYour package was "
            "collected today.\nParcels are ready for pickup at any UPS Access Point "
            "for 7 days.",
            ["1Z999AA10123456784", "1Z999AA10123456793"],
            id="en-footer",
        ),
        # "You can collect" with no last day of its own: an offer.
        pytest.param(
            "notificacoes@ctt.pt",
            "Levantou a sua encomenda \u2013 diga-nos o que achou",
            "Objeto: RR000984018PT\nA sua encomenda foi levantada.\nPode levantar "
            "as suas encomendas em qualquer Loja CTT.",
            ["RR000984018PT"],
            id="pt-offer",
        ),
        pytest.param(
            "noreply@gls-italy.com",
            "Hai ritirato il tuo pacco \u2013 valutaci",
            "Pacco: 12345678912\nIl tuo pacco è stato ritirato oggi.\nPuoi ritirare "
            "i tuoi pacchi in qualsiasi GLS Point.",
            ["12345678912"],
            id="it-offer",
        ),
    ],
)
def test_pickup_survey_beside_a_wait_of_no_parcel_given(
    tz: ZoneInfo, sender: str, subject: str, text: str, numbers: list[str]
) -> None:
    """A pickup survey beside a wait for no parcel the e-mail gives applies.

    Beside a pickup of every parcel or of the e-mail's only parcel, another
    parcel's wait is about one the e-mail doesn't give, even with numbers of
    two formats; other parcels, a point or a shop that wait aren't one of
    them. An offer ("Pode levantar … em qualquer Loja CTT", with no last
    day) and a line about all parcels aren't about one. The pickup applies
    to every number.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.DELIVERED
    assert [s.tracking_number for s in result.shipments] == numbers
    assert NOTE_KINDS_DIFFER not in result.notes
    assert result.confidence >= CONFIDENCE_APPLY


_SURVEY_SUBJECTS = {
    "de": ("noreply@dhl.de", "Sie haben Ihr Paket abgeholt \u2013 bewerten Sie uns"),
    "fr": ("noreply@gls-group.com", "Vous avez retiré votre colis : donnez votre avis"),
    "es": ("notificaciones@seur.com", "Recogiste tu pedido \u2013 danos tu opinión"),
    "en": ("mcinfo@ups.com", "You collected your parcel \u2013 tell us how it went"),
    "nl": (
        "noreply@dhl.com",
        "Je hebt je pakket opgehaald \u2013 laat ons weten hoe het ging",
    ),
}
_SURVEY_NUMBERS = {
    "de": "Sendungsnummer: 00340434618273591202",
    "fr": "Colis : 12345678912",
    "es": "Envío: 12345678904338",
    "en": "Tracking: 1Z999AA10123456784",
    "nl": "Zending: 00340434618273591202",
}


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        pytest.param(
            "de",
            "Sie liegt bis 24.11. in der Packstation 123 für Sie bereit.",
            id="de-point",
        ),
        pytest.param(
            "fr",
            "Retirez-le au Relais Colis Tabac du Centre avant le 24 novembre.",
            id="fr-point",
        ),
        pytest.param(
            "es", "Recógelo en Pickup Tabacos Sol hasta el 24/11.", id="es-point"
        ),
        pytest.param(
            "en", "Collect it at the UPS Access Point by 24 November.", id="en-point"
        ),
        pytest.param(
            "nl",
            "Haal het op bij het DHL ServicePoint Bloemenwinkel voor 24 november.",
            id="nl-place",
        ),
        pytest.param(
            "de",
            "Bitte holen Sie Ihr Paket bis zum 24.11. ab.",
            id="de-parcel",
        ),
        pytest.param(
            "en", "Please collect 1Z999AA10123456784 by 24 November.", id="en-number"
        ),
        pytest.param(
            "en", "Pick it up at the UPS Access Point by 24 November.", id="en-pick-it"
        ),
        pytest.param(
            "es", "Retíralo en Pickup Tabacos Sol antes del 24/11.", id="es-retiralo"
        ),
        pytest.param(
            "fr",
            "Notez qu'il faut le retirer au Relais Colis Tabac du Centre avant le 24 "
            "novembre.",
            id="fr-notez-que",
        ),
        pytest.param(
            "fr",
            "Veuillez noter : retirez-le au Relais Colis Tabac du Centre avant le 24 "
            "novembre.",
            id="fr-noter-colon",
        ),
        pytest.param(
            "de",
            "Sie liegt an der Packstation 123 bis 24.11. für Sie bereit.",
            id="de-an-der",
        ),
        pytest.param(
            "nl",
            "Haal het op tijd op bij het DHL ServicePoint, uiterlijk 24 november.",
            id="nl-op-tijd-op",
        ),
    ],
)
def test_pickup_survey_over_a_last_day_to_collect(
    tz: ZoneInfo, lang: str, line: str
) -> None:
    """A pickup survey over a last day to collect goes to review.

    The subject says the parcel was collected and asks for feedback; the
    body gives this parcel, its number or "it" with a collect verb a last
    day to collect, after the e-mail's day, in wording not read as a wait.
    One of them is wrong, so the e-mail is suggested as ready for pickup,
    not applied. French "notez que" and "noter :" ask for no rating.
    """
    sender, subject = _SURVEY_SUBJECTS[lang]
    text = f"Hello,\n\n{line}\n{_SURVEY_NUMBERS[lang]}\n"
    message = _message(sender, subject, text=text)
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.READY_FOR_PICKUP
    assert NOTE_KINDS_DIFFER in result.notes
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        pytest.param(
            "en",
            "If you don't collect it by 24 November, we'll return it to the sender.",
            id="en-condition",
        ),
        pytest.param(
            "en",
            "Can you collect it at the UPS Access Point by 24 November?",
            id="en-question",
        ),
        pytest.param(
            "de",
            "Sie müssen Ihr Paket nicht bis 24.11. in der Packstation abholen.",
            id="de-negation",
        ),
        pytest.param(
            "en",
            "Alternatively, collect your parcel at the UPS Access Point by 24 "
            "November.",
            id="en-option",
        ),
        pytest.param(
            "nl",
            "Bedankt voor het ophalen van je pakket voor 24 november.",
            id="nl-thanks",
        ),
        pytest.param(
            "en",
            "Collect double points on your next order until 24 November.",
            id="en-points",
        ),
        pytest.param(
            "de",
            "Holen Sie Ihren Gutschein bis 24.11. in der Filiale ab.",
            id="de-voucher",
        ),
        pytest.param(
            "de",
            "Eine weitere Sendung liegt bis 24.11. in der Packstation 123 für Sie "
            "bereit.",
            id="de-another",
        ),
        pytest.param(
            "en",
            "Next time, collect your parcel at a UPS Access Point by 24 November "
            "and save.",
            id="en-next-time",
        ),
        pytest.param(
            "de",
            "Bewerten Sie uns bis zum 24.11. und gewinnen Sie einen Gutschein.",
            id="de-survey",
        ),
        pytest.param(
            "en", "Collect it at the UPS Access Point by today.", id="en-today"
        ),
        pytest.param(
            "de",
            "Sie lag bis 16.11. in der Packstation 123 für Sie bereit.",
            id="de-past",
        ),
        pytest.param(
            "en",
            "You collected your parcel at the UPS Access Point on 16 November, "
            "well before the last day to collect it, 24 November.",
            id="en-collected",
        ),
        pytest.param(
            "en",
            "Rate by 24 November how easy it was to collect it at the UPS Access "
            "Point.",
            id="en-rate",
        ),
        pytest.param(
            "fr",
            "Notez avant le 24 novembre la facilité pour le retirer au Relais Colis.",
            id="fr-notez",
        ),
        pytest.param(
            "en",
            "Collect it all: double points for every pickup at a UPS Access Point "
            "until 24 November.",
            id="en-idiom",
        ),
        pytest.param(
            "de",
            "Es liegt an Ihnen: Abholung bis 24.11. in der Packstation 123 möglich.",
            id="de-idiom",
        ),
        pytest.param(
            "nl",
            "Haal het op tijd: tot 24 november dubbele punten bij elke afhaling bij "
            "een DHL ServicePoint.",
            id="nl-idiom",
        ),
        pytest.param(
            "nl",
            "Haal het meeste uit het ophalen bij een DHL ServicePoint: tot 24 "
            "november dubbele punten.",
            id="nl-haal-het-meeste",
        ),
        pytest.param(
            "en",
            "Collect them all: double points for every pickup at a UPS Access Point "
            "until 24 November.",
            id="en-plural",
        ),
        pytest.param(
            "fr",
            "Vos points fidélité : pensez à les récupérer au Relais Colis avant le "
            "24 novembre.",
            id="fr-point-name",
        ),
        pytest.param(
            "en",
            "Your gift is waiting: collect it at the UPS Access Point until 24 "
            "November.",
            id="en-gift",
        ),
        pytest.param(
            "es",
            "Valora la recogida de tu pedido en Pickup Tabacos Sol antes del 24/11.",
            id="es-survey",
        ),
        pytest.param(
            "es",
            "Tu envío 12345678904338, que te esperaba en Pickup Tabacos Sol "
            "hasta el 24 de noviembre, fue recogido hoy a las 14:25.",
            id="es-waited",
        ),
    ],
)
def test_pickup_survey_over_a_day_that_isnt_a_last_day(
    tz: ZoneInfo, lang: str, line: str
) -> None:
    """A pickup survey over a day that isn't this parcel's last day applies.

    A condition, a question, a negation, an option, a thank-you, a line
    about points, a voucher, a gift or another parcel, an offer for next
    time, a survey's own day, a rating request, today and a past day give
    no last day to collect; nor does a body that confirms the collection.
    An idiom ("Collect it all", "Es liegt an Ihnen"), a plural pronoun and
    a point's name alone ("Relais Colis") don't stand for this parcel, and
    a wait that is over ("que te esperaba … hasta") gives no last day.
    """
    sender, subject = _SURVEY_SUBJECTS[lang]
    text = f"Hello,\n\n{line}\n{_SURVEY_NUMBERS[lang]}\n"
    message = _message(sender, subject, text=text)
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.DELIVERED
    assert NOTE_KINDS_DIFFER not in result.notes
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "subject", "text"),
    [
        pytest.param(
            "mcinfo@ups.com",
            "Your parcel was delivered \u2013 tell us how it went",
            "Collect it at the UPS Access Point by 24 November.\n"
            "Tracking: 1Z999AA10123456784",
            id="en-delivered-survey",
        ),
        pytest.param(
            "noreply@dhl.de",
            "Sie haben Ihr Paket abgeholt",
            "Sie liegt bis 24.11. in der Packstation 123 für Sie bereit.\n"
            "Sendungsnummer: 00340434618273591202",
            id="de-no-survey",
        ),
    ],
)
def test_last_day_to_collect_only_against_a_pickup_survey(
    tz: ZoneInfo, sender: str, subject: str, text: str
) -> None:
    """Only a survey's "you collected it" subject is held against a last day.

    A delivered survey and a bare "collected" subject keep their reading,
    as in 0.1.27.
    """
    message = _message(sender, subject, text=f"Hello,\n\n{text}\n")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.DELIVERED
    assert NOTE_KINDS_DIFFER not in result.notes


_COLLECTED_SURVEYS = {
    "pt": (
        "notificacoes@ctt.pt",
        "A sua encomenda foi levantada \u2013 diga-nos o que achou",
        "Objeto RR123456785PT",
    ),
    "en": (
        "mcinfo@ups.com",
        "Your parcel was collected \u2013 rate us",
        _SURVEY_NUMBERS["en"],
    ),
    "de": (
        "noreply@dhl.de",
        "Ihr Paket wurde abgeholt \u2013 bewerten Sie uns",
        _SURVEY_NUMBERS["de"],
    ),
    "fr": (
        "noreply@gls-group.com",
        "Votre colis a été retiré \u2013 donnez-nous votre avis",
        _SURVEY_NUMBERS["fr"],
    ),
    "es": (*_SURVEY_SUBJECTS["es"], _SURVEY_NUMBERS["es"]),
    "it": (
        "noreply@gls-italy.com",
        "Il tuo pacco è stato ritirato \u2013 valutaci",
        "Pacco: 12345678913",
    ),
    "nl": (
        "noreply@dhl.com",
        "Je pakket is opgehaald \u2013 beoordeel ons",
        _SURVEY_NUMBERS["nl"],
    ),
}


def _collected_survey(tz: ZoneInfo, lang: str, line: str) -> ParseResult:
    """Read a "you collected it, rate us" survey whose text says ``line``."""
    sender, subject, number = _COLLECTED_SURVEYS[lang]
    message = _message(sender, subject, text=f"Hello,\n\n{line}\n{number}\n")
    return parse_message(message, _verdict(message), tz)


@pytest.mark.parametrize(
    ("lang", "line", "kind"),
    [
        ("en", "It is on its way to you.", MailKind.IN_TRANSIT),
        ("en", "It is out for delivery today.", MailKind.OUT_FOR_DELIVERY),
        ("en", "Your package is held at customs.", MailKind.CUSTOMS),
        ("en", "Your package is delayed.", MailKind.DELAYED),
        (
            "en",
            "We tried to deliver your package today but no one was home.",
            MailKind.ATTEMPTED,
        ),
        ("en", "It was returned to the sender.", MailKind.RETURN),
        ("en", "Status: In transit", MailKind.IN_TRANSIT),
        ("en", "Shipped. Collected.", MailKind.SHIPPED),
        ("de", "Sie wurde am 25.11. versandt.", MailKind.SHIPPED),
        ("de", "Sie ist unterwegs zu Ihnen.", MailKind.IN_TRANSIT),
        ("pt", "Está a caminho.", MailKind.IN_TRANSIT),
        ("pt", "Está em distribuição.", MailKind.OUT_FOR_DELIVERY),
        ("fr", "Il a été expédié le 25 novembre.", MailKind.SHIPPED),
        ("es", "Tu envío fue devuelto al remitente.", MailKind.RETURN),
        ("it", "È in viaggio.", MailKind.IN_TRANSIT),
        ("nl", "Het is onderweg.", MailKind.IN_TRANSIT),
        ("nl", "Je pakket kon niet worden bezorgd.", MailKind.ATTEMPTED),
        # Wordings read only against a pickup survey.
        ("pt", "O estafeta tentou entregar a sua encomenda hoje.", MailKind.ATTEMPTED),
        (
            "es",
            "Intentamos entregar tu pedido, pero no había nadie.",
            MailKind.ATTEMPTED,
        ),
        (
            "de",
            "Wir haben versucht, Ihre Sendung zuzustellen, aber niemand war da.",
            MailKind.ATTEMPTED,
        ),
        ("en", "Your package was sent back to the sender.", MailKind.RETURN),
    ],
)
def test_pickup_survey_gainsaid_by_another_status(
    tz: ZoneInfo, lang: str, line: str, kind: MailKind
) -> None:
    """A pickup survey whose text gives the parcel another status waits in review.

    Since 0.1.29 a "you collected it, rate us" subject is read as delivered;
    a text that says the parcel is on its way, delayed, back with its sender
    or only shipped, by name, by pronoun, with no subject or labelled,
    contradicts it. The user decides, with the text's status suggested.
    """
    result = _collected_survey(tz, lang, line)
    assert result.kind is kind
    assert NOTE_KINDS_DIFFER in result.notes
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        pytest.param("en", "We hope you enjoy it.", id="en-no-status"),
        pytest.param(
            "en",
            "We'll let you know when your next parcel is on its way.",
            id="en-next-parcel",
        ),
        pytest.param(
            "de", "Ihre nächste Sendung ist bereits unterwegs.", id="de-next-parcel"
        ),
        pytest.param("en", "Your 10% discount is on its way.", id="en-discount"),
        pytest.param(
            "en", "Track your parcel on its way with the UPS app.", id="en-tracking-ad"
        ),
        pytest.param(
            "pt", "Acompanhe a sua encomenda a caminho na app CTT.", id="pt-tracking-ad"
        ),
        pytest.param(
            "en", "If it is delayed, we will let you know.", id="en-condition"
        ),
        pytest.param(
            "en", "Shipped. Ready for pickup. Collected.", id="en-settled-history"
        ),
        pytest.param(
            "pt",
            "Se o estafeta tentou entregar a sua encomenda enquanto estava fora, "
            "diga-nos como correu.",
            id="pt-tried-condition",
        ),
        pytest.param(
            "de",
            "Hat unser Zusteller zuerst versucht, Ihr Paket zuzustellen?",
            id="de-tried-question",
        ),
        pytest.param(
            "en", "We tried to deliver your other package today.", id="en-tried-other"
        ),
    ],
)
def test_pickup_survey_over_no_other_status(tz: ZoneInfo, lang: str, line: str) -> None:
    """A pickup survey keeps its delivery when its text gives no other status.

    A line about another parcel or a discount, an offer to track parcels, a
    condition, a question and a history that a wait and the pickup end don't
    gainsay it.
    """
    result = _collected_survey(tz, lang, line)
    assert result.kind is MailKind.DELIVERED
    assert NOTE_KINDS_DIFFER not in result.notes
    assert result.confidence >= CONFIDENCE_APPLY


def test_already_delivered_under_a_condition(tz: ZoneInfo) -> None:
    """Nothing was delivered in "if already delivered, ignore this"."""
    message = _message(
        "mcinfo@ups.com",
        "Your UPS package",
        text=(
            "Hello,\n\nIf already delivered, ignore this. Your package "
            "1Z999AA10123456784 is in transit.\n"
        ),
    )
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == ("ups", MailKind.IN_TRANSIT)


def test_survey_keeps_the_locker_and_its_code(tz: ZoneInfo) -> None:
    """A pickup notice inviting to a survey keeps its point, code and deadline."""
    message = _message(
        "notificacoes@inpost.pt",
        "InPost: a tua encomenda",
        text=(
            "Olá Alex,\n\nA tua encomenda 620417393912 está pronta para "
            "levantamento no Locker PT-LIS-02 até 19/11. Código: 482913.\n"
            "Responde a 2 perguntas sobre a tua experiência.\n"
        ),
    )
    (shipment,) = parse_message(message, _verdict(message), tz).shipments
    assert (shipment.pickup_point, shipment.pickup_code, shipment.collect_by) == (
        "Locker PT-LIS-02",
        "482913",
        date(2026, 11, 19),
    )


@pytest.mark.parametrize(
    ("text", "survey"),
    [
        # The e-mail is dated Tuesday: "on Tuesday" is a week ago.
        (
            "Your package 1Z999AA10123456784 was delivered on Tuesday.\nHow would "
            "you rate it? Choose 1 to 5 stars.\n",
            True,
        ),
        (
            "Your package 1Z999AA10123456784 was delivered today at 08:12.\nHow "
            "would you rate it? Choose 1 to 5 stars.\n",
            False,
        ),
        ("Your package 1Z999AA10123456784 was delivered on Tuesday.\n", False),
    ],
)
def test_survey_of_a_delivery_on_the_same_weekday(
    tz: ZoneInfo, text: str, survey: bool
) -> None:
    """A survey's weekday alone names an old delivery, not today's."""
    message = _message("survey@ups.com", "Your delivery", text=f"Hello Alex,\n\n{text}")
    result = parse_message(message, _verdict(message), tz)
    assert (result.parser, result.kind) == ("ups", MailKind.DELIVERED)
    assert (NOTE_SURVEY in result.notes) is survey
    assert (result.confidence < CONFIDENCE_APPLY) is survey


def test_shopify_store_review_request(tz: ZoneInfo) -> None:
    """A store's request to review what it delivered is no parcel."""
    message = _message(
        "loja@store.example",
        "Deixe a sua avaliação",
        auth=AuthResult(dkim_pass_domains=("store.example", "shopifyemail.com")),
        text=(
            "Olá Alex,\n\nA sua encomenda #1001 foi entregue. Diga-nos o que "
            "achou: avalie os artigos que comprou.\n"
        ),
    )
    assert parse_message(message, _verdict(message, shopify=True), tz) == (
        ParseResult(parser="shopify", kind=MailKind.NOT_PARCEL, confidence=0.9)
    )


@pytest.mark.parametrize(("sender", "parser", "subject", "text"), GATED)
def test_parsed_mail_about_something_else(
    tz: ZoneInfo, sender: str, parser: str, subject: str, text: str
) -> None:
    """What the parsers read from it sets no status, nor adds a parcel."""
    message = _message(sender, subject, text=text)
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser=parser, kind=MailKind.NOT_PARCEL, confidence=0.9
    )


def test_shop_survey_from_an_unknown_sender(tz: ZoneInfo) -> None:
    """A shop's survey naming its delivery is no news either."""
    message = _message(
        "loja@store.example",
        "Como correu a sua entrega?",
        text=(
            "Olá Alex,\n\nA sua encomenda #1001 foi entregue pelos CTT. Número "
            "de seguimento: RR123456785PT. Avalie a entrega.\n"
        ),
    )
    verdict = replace(_verdict(message), known=False)
    assert parse_message(message, verdict, tz) == ParseResult(
        parser="generic", kind=MailKind.NOT_PARCEL, confidence=0.9
    )


@pytest.mark.parametrize(
    ("sender", "subject", "text", "kind"),
    [
        pytest.param(
            "info@ctt.pt",
            "Fatura de desalfandegamento",
            "Olá Alex,\n\nO objeto RR123456785PT aguarda o pagamento dos "
            "direitos aduaneiros.\n",
            MailKind.CUSTOMS,
            id="customs-invoice",
        ),
        pytest.param(
            "info@ctt.pt",
            "A sua encomenda foi entregue: avalie a entrega",
            "Olá Alex,\n\nO objeto RR123456785PT foi entregue.\n",
            MailKind.DELIVERED,
            id="status-and-feedback",
        ),
        pytest.param(
            "info@ctt.pt",
            "Entregue: tem um minuto para avaliar?",
            "Olá Alex,\n\nO objeto RR123456785PT foi entregue. Responda a 3 "
            "perguntas sobre a entrega.\n",
            MailKind.DELIVERED,
            id="status-and-survey",
        ),
        # Only a request for a rating under the news: no survey.
        pytest.param(
            "info@ctt.pt",
            "Informação sobre o seu objeto",
            "Olá Alex,\n\nO objeto RR123456785PT foi entregue. Avalie a entrega.\n",
            MailKind.DELIVERED,
            id="rating-footer",
        ),
        pytest.param(
            "mcinfo@ups.com",
            "UPS Update",
            "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered. How "
            "did we do? Rate your delivery.\n",
            MailKind.DELIVERED,
            id="rating-footer-en",
        ),
        # A survey under news that doesn't close a delivery.
        pytest.param(
            "info@ctt.pt",
            "Informação sobre o seu envio",
            "Olá Alex,\n\nO objeto RR123456785PT está a caminho. Responda a 3 "
            "perguntas sobre o nosso serviço.\n",
            MailKind.IN_TRANSIT,
            id="news-and-survey",
        ),
        *(
            pytest.param(
                sender, subject, text, MailKind.DELIVERED, id=f"arrived-{lang}"
            )
            for lang, sender, subject, text in (
                (
                    "pt",
                    "info@ctt.pt",
                    "Entrega concluída: avalie o nosso serviço",
                    "Olá Alex,\n\nO objeto RR123456785PT foi entregue.\n",
                ),
                (
                    "pt-2",
                    "info@ctt.pt",
                    "Entregámos o seu objeto. Como correu?",
                    "Olá Alex,\n\nO objeto RR123456785PT foi entregue.\n",
                ),
                (
                    "en",
                    "mcinfo@ups.com",
                    "Delivery complete \u2013 how did we do?",
                    "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered.\n",
                ),
                (
                    "en-2",
                    "mcinfo@ups.com",
                    "Your parcel is here! Rate your delivery",
                    "Hello Alex,\n\nYour package 1Z999AA10123456784 was delivered.\n",
                ),
                (
                    "es",
                    "mcinfo@ups.com",
                    "Tu paquete ha llegado: valora la entrega",
                    "Hola Alex,\n\nTu paquete 1Z999AA10123456784 ha sido entregado.\n",
                ),
                (
                    "de",
                    "noreply@dhl.de",
                    "Ihr Paket ist da: wie zufrieden waren Sie?",
                    "Hallo Alex,\n\nIhre Sendung 00340434618273591202 wurde "
                    "zugestellt.\n",
                ),
                (
                    "fr",
                    "mcinfo@ups.com",
                    "Votre colis est arrivé : donnez votre avis",
                    "Bonjour Alex,\n\nVotre colis 1Z999AA10123456784 a été livré.\n",
                ),
                (
                    "it",
                    "mcinfo@ups.com",
                    "Il tuo pacco è arrivato: com'è andata?",
                    "Ciao Alex,\n\nIl tuo pacco 1Z999AA10123456784 è stato "
                    "consegnato.\n",
                ),
                (
                    "nl",
                    "mcinfo@ups.com",
                    "Je pakket is er: hoe was je bezorging?",
                    "Hallo Alex,\n\nJe pakket 1Z999AA10123456784 is bezorgd.\n",
                ),
            )
        ),
        pytest.param(
            "auto-confirm@amazon.com",
            'Ordered: "Customer Feedback Board" and 1 more item',
            "Hello Alex,\nThank you for your order. We'll send a confirmation "
            "when your items ship.\nOrder #112-1234567-1234567\n"
            "Arriving Friday, November 20\n",
            MailKind.ORDER,
            id="product-named-feedback",
        ),
        pytest.param(
            "auto-confirm@amazon.com",
            'Ordered: "Customer Feedback Board Deluxe Edition wit...',
            "Hello Alex,\nThank you for your order. We'll send a confirmation "
            "when your items ship.\nOrder #112-1234567-1234567\n"
            "Arriving Friday, November 20\n",
            MailKind.ORDER,
            id="product-name-cut",
        ),
        pytest.param(
            "auto-confirm@amazon.de",
            "Bestellt: „Bewertungsbogen A4“",
            "Hallo Alex,\nVielen Dank für Ihre Bestellung.\n"
            "Bestellnr. 302-1234567-1234567\nZustellung: Freitag, 20. November\n",
            MailKind.ORDER,
            id="product-named-review",
        ),
    ],
)
def test_parsed_news_stays(
    tz: ZoneInfo, sender: str, subject: str, text: str, kind: MailKind
) -> None:
    """Customs invoices, a status in the subject and product names stay news."""
    message = _message(sender, subject, text=text)
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is kind
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "subject", "text"),
    [
        pytest.param(
            "encomendas@leroymerlin.pt",
            "Comprovativo de envio da encomenda 001234567890",
            "Olá Alex,\n\nA sua encomenda 001234567890 foi expedida do nosso "
            "armazém.\n",
            id="shop",
        ),
        pytest.param(
            "loja@store.example",
            "Comprovativo de envio da encomenda #1001",
            "Olá Alex,\n\nA sua encomenda #1001 foi enviada pelos CTT. Número "
            "de seguimento: RR123456785PT.\n",
            id="unknown-shop",
        ),
    ],
)
def test_shop_proof_of_shipping_is_news(
    tz: ZoneInfo, sender: str, subject: str, text: str
) -> None:
    """Only a carrier's posting receipt is about a parcel the user sends."""
    message = _message(sender, subject, text=text)
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.SHIPPED


def test_invoice_with_news_is_checked(tz: ZoneInfo) -> None:
    """An invoice that also brings news is read, but not applied unchecked."""
    message = _message(
        "billing@ups.com",
        "Your UPS invoice is ready",
        text=(
            "Hello Alex,\n\nInvoice 0000A12B34 for shipment 1Z999AA10123456784. "
            "Your package is out for delivery today.\n"
        ),
    )
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert [shipment.tracking_number for shipment in result.shipments] == [
        "1Z999AA10123456784"
    ]
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("sender", "subject", "text", "parser"),
    [
        pytest.param(
            "noreply@dpd.pt",
            "Fatura e envio da encomenda n.º 123456",
            "Olá Alex,\n\nA sua encomenda n.º 123456 foi enviada. Segue em anexo "
            "a fatura.\n",
            "dpd",
            id="shipped",
        ),
        pytest.param(
            "noreply@dpd.pt",
            "Fatura e envio da encomenda n.º 44550123",
            "A sua encomenda n.º 44550123 foi enviada hoje. Segue a fatura em anexo.",
            "dpd",
            id="shipped-today",
        ),
        pytest.param(
            "noreply@dhl.de",
            "Ihre Rechnung 4711",
            "Hallo Alex,\nIhre Bestellung Nr. 44550123 wird beim Zoll festgehalten. "
            "Anbei die Rechnung.\n",
            "dhl",
            id="held-at-customs-de",
        ),
        pytest.param(
            "noreply@dhl.de",
            "Ihre Rechnung 4711",
            "Hallo Alex,\nFür Ihre Bestellung Nr. 44550123 ist die "
            "Einfuhrumsatzsteuer offen. Anbei die Rechnung.\n",
            "dhl",
            id="import-vat-de",
        ),
        pytest.param(
            "noreply@dpd.fr",
            "Votre facture 4711",
            "Bonjour Alex,\nVotre commande n° 44550123 est retenue en douane. "
            "Votre facture est jointe.\n",
            "dpd",
            id="held-at-customs-fr",
        ),
    ],
)
def test_unread_invoice_with_news_asks_for_an_update(
    sender: str, subject: str, text: str, parser: str, tz: ZoneInfo
) -> None:
    """An invoice and shipping e-mail in one, unread, goes to the AI or review."""
    message = _message(sender, subject, text=text)
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser=parser, kind=MailKind.UNKNOWN, confidence=0.0, notes=UNPARSED_NOTES
    )


def test_unread_posting_receipt_is_skipped(calls: Calls, tz: ZoneInfo) -> None:
    """A carrier's posting receipt its parser can't read isn't asked about."""
    message = _message(
        "info@ctt.pt",
        "Comprovativo de envio RR123456785PT",
        text="Olá Alex,\nO seu envio RR123456785PT foi aceite. Acompanhe o seu envio.\n",
    )
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser="ctt", kind=MailKind.NOT_PARCEL, confidence=0.9
    )


_CTT_RECEIPT = (
    "Olá Alex,\n\nO seu envio RR123456785PT foi aceite na Loja CTT Exemplo a "
    "17/11/2026. Obrigado.\n"
)
_UPS_RECEIPT = (
    "Hello Alex,\n\nYour shipment 1Z999AA10123456784 was dropped off at a UPS "
    "Access Point on 17 November.\n"
)


@pytest.mark.parametrize(
    ("sender", "subject", "text", "parser", "number"),
    [
        pytest.param(
            "naoresponder@ctt.pt",
            "Recibo do seu envio \u2013 em trânsito",
            _CTT_RECEIPT,
            "ctt",
            "RR123456785PT",
            id="ctt-in-transit",
        ),
        pytest.param(
            "naoresponder@ctt.pt",
            "Recibo do seu envio \u2013 encomenda expedida",
            _CTT_RECEIPT,
            "ctt",
            "RR123456785PT",
            id="ctt-shipped",
        ),
        pytest.param(
            "billing@ups.com",
            "Your shipment receipt \u2013 in transit",
            _UPS_RECEIPT,
            "ups",
            "1Z999AA10123456784",
            id="ups-in-transit",
        ),
        pytest.param(
            "billing@ups.com",
            "Shipment receipt: your parcel has been shipped",
            _UPS_RECEIPT,
            "ups",
            "1Z999AA10123456784",
            id="ups-shipped",
        ),
        pytest.param(
            "noreply@dhl.de",
            "Ihre Einlieferungsbestätigung \u2013 Sendung unterwegs",
            "Hallo Alex,\n\nIhre Sendung 00340434618273591202 wurde am "
            "17.11.2026 in der Filiale eingeliefert.\n",
            "dhl",
            "00340434618273591202",
            id="dhl-in-transit",
        ),
    ],
)
def test_posting_receipt_with_a_status_waits_in_review(
    tz: ZoneInfo, sender: str, subject: str, text: str, parser: str, number: str
) -> None:
    """A posting receipt whose subject gives a status is held for Needs review.

    It's still about a parcel the user sends: neither dropped, nor added as
    one the user waits for, nor asked of the local AI.
    """
    message = _message(sender, subject, text=text)
    result = parse_message(message, _verdict(message), tz)
    assert result.parser == parser
    assert result.is_parcel
    assert [shipment.tracking_number for shipment in result.shipments] == [number]
    assert result.confidence == SURVEY_CONFIDENCE < CONFIDENCE_APPLY
    assert result.notes[-1] == NOTE_RECEIPT


def test_unread_posting_receipt_with_a_status_waits_in_review(
    calls: Calls, tz: ZoneInfo
) -> None:
    """Unread, a posting receipt with a status in its subject isn't for the AI."""
    message = _message(
        "info@ctt.pt",
        "Recibo do seu envio \u2013 em trânsito",
        text="Olá Alex,\nO seu envio RR123456785PT foi aceite. Acompanhe o seu envio.\n",
    )
    assert parse_message(message, _verdict(message), tz) == ParseResult(
        parser="ctt",
        kind=MailKind.UNKNOWN,
        confidence=0.0,
        notes=(NOTE_KNOWN_SENDER_UNPARSED, NOTE_RECEIPT),
    )


def test_customs_receipt_is_news(tz: ZoneInfo) -> None:
    """A receipt for customs charges paid isn't one for a parcel handed in."""
    message = _message(
        "notificacoes@ctt.pt",
        "Recibo do pagamento de encargos",
        text=(
            "Olá Alex,\n\nRecebemos o pagamento dos encargos do objeto "
            "LZ731940285CN. O objeto segue para entrega.\n"
        ),
    )
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.IN_TRANSIT
    assert [shipment.tracking_number for shipment in result.shipments] == [
        "LZ731940285CN"
    ]


def test_gate_error_keeps_the_reading(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, tz: ZoneInfo
) -> None:
    """If the topic can't be checked, the parsers' reading stands."""

    def explode(*args: object, **kwargs: object) -> bool:
        raise RuntimeError(SECRET)

    monkeypatch.setattr(parsers.prefilter, "feedback_topic", explode)
    caplog.set_level(logging.DEBUG)
    subject = "Como correu a sua entrega?"
    message = _message(
        "inqueritos@ctt.pt",
        subject,
        text=f"Olá Alex, {SECRET}.\nO objeto RR123456785PT foi entregue.\n",
    )
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.DELIVERED
    assert "Topic gate failed: RuntimeError" in [
        record.getMessage() for record in caplog.records
    ]
    for record in caplog.records:
        logged = f"{record.getMessage()} {record.args!r} {record.exc_text or ''}"
        assert SECRET not in logged
        assert subject not in logged
        assert "RR123456785PT" not in logged


@pytest.mark.parametrize(
    ("sender", "module", "function", "parser"),
    [
        ("ship-confirm@amazon.es", parsers.amazon, "parse_amazon", "amazon"),
        ("noreply@shop.app", parsers.shopify, "parse_shop", "shop"),
        ("mailer@shopify.com", parsers.shopify, "parse_shopify", "shopify"),
        ("info@ctt.pt", parsers.carriers, "parse_carrier", "ctt"),
    ],
)
def test_failing_parser_falls_back(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    calls: Calls,
    tz: ZoneInfo,
    sender: str,
    module: ModuleType,
    function: str,
    parser: str,
) -> None:
    """A parser error gives the unparsed result and logs no e-mail content."""
    monkeypatch.setattr(module, function, _explode)
    caplog.set_level(logging.DEBUG)
    message = _message(sender)
    result = parse_message(message, _verdict(message), tz)
    assert result == ParseResult(
        parser=parser, kind=MailKind.UNKNOWN, confidence=0.0, notes=UNPARSED_NOTES
    )
    _assert_no_content_logged(caplog, f"Parser {parser} failed: ValueError")


def test_failing_generic_parser(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    calls: Calls,
    tz: ZoneInfo,
) -> None:
    """A generic parser error gives the empty result."""
    monkeypatch.setattr(parsers.generic, "parse_generic", _explode)
    caplog.set_level(logging.DEBUG)
    message = _message()
    result = parse_message(message, _verdict(message), tz)
    assert result == ParseResult(parser="none", kind=MailKind.UNKNOWN, confidence=0.0)
    _assert_no_content_logged(caplog, "Parser generic failed: ValueError")


def test_invalid_parser_return_is_ignored(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    calls: Calls,
    tz: ZoneInfo,
) -> None:
    """A parser returning something other than a ParseResult counts as unread."""
    monkeypatch.setattr(
        parsers.amazon, "parse_amazon", lambda *args: {"kind": "shipped"}
    )
    caplog.set_level(logging.DEBUG)
    message = _message("ship-confirm@amazon.es")
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.UNKNOWN
    assert result.notes == UNPARSED_NOTES
    _assert_no_content_logged(caplog, "Parser amazon returned dict")


def test_helper_errors_never_escape(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    calls: Calls,
    tz: ZoneInfo,
) -> None:
    """Even a failing helper module gives a result instead of an exception."""

    def explode(*args: object) -> str:
        raise RuntimeError(SECRET)

    monkeypatch.setattr(parsers.senders, "organizational_domain", explode)
    caplog.set_level(logging.DEBUG)
    message = _message(auth=AuthResult(dkim_pass_domains=("shopifyemail.com",)))
    result = parse_message(message, _verdict(message, shopify=True), tz)
    assert result == ParseResult(parser="none", kind=MailKind.UNKNOWN, confidence=0.0)
    _assert_no_content_logged(caplog, "Parser dispatch failed: RuntimeError")


@pytest.mark.parametrize(
    "names",
    [
        ("known_sender_subject",),
        ("not_shipping_topic",),
        ("known_sender_subject", "not_shipping_topic"),
    ],
)
def test_prefilter_error_is_not_a_silent_skip(
    monkeypatch: pytest.MonkeyPatch,
    calls: Calls,
    tz: ZoneInfo,
    caplog: pytest.LogCaptureFixture,
    names: tuple[str, ...],
) -> None:
    """If the subject can't be checked, an unread e-mail goes to review."""

    def explode(*args: object, **kwargs: object) -> bool:
        raise RuntimeError(SECRET)

    for name in names:
        monkeypatch.setattr(parsers.prefilter, name, explode)
    message = _message("ship-confirm@amazon.es", OTHER_SUBJECT)
    with caplog.at_level(logging.DEBUG, logger=parsers.__name__):
        result = parse_message(message, _verdict(message), tz)
    assert result.kind is MailKind.UNKNOWN
    assert result.notes == UNPARSED_NOTES
    assert SECRET not in caplog.text


@pytest.mark.parametrize(
    ("path", "parser", "kind"),
    [
        ("amazon/shipped_de", "amazon", MailKind.SHIPPED),
        ("amazon/order_es", "amazon", MailKind.ORDER),
        ("shopify/shipped_pt", "shopify", MailKind.SHIPPED),
        ("shop/on_the_way_en", "shop", MailKind.IN_TRANSIT),
        ("amazon/delivery_code_es", "amazon", MailKind.CODE),
        ("carriers/dpd_delivery_code_pt", "dpd", MailKind.CODE),
    ],
)
def test_fixture_routing(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
    path: str,
    parser: str,
    kind: MailKind,
) -> None:
    """Real-looking e-mails reach their parser and are read."""
    message = load_eml(f"{path}.eml")
    result = parse_message(message, verdict_for(message), tz)
    assert result.parser == parser
    assert result.kind is kind
    assert result.is_parcel
    assert result.confidence >= 0.85
    assert not result.notes


def test_shopify_store_found_by_dkim(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """Shopify stores send from their own domains; Shopify's DKIM marks them."""
    message = load_eml("shopify/order_de.eml")
    verdict = verdict_for(message)
    assert senders.lookup(message.sender_domain) is None
    assert verdict.shopify
    result = parse_message(message, verdict, tz)
    assert result.parser == "shopify"
    assert result.kind is MailKind.ORDER


@pytest.mark.parametrize(
    ("path", "kind", "confidence", "notes"),
    [
        ("amazon/marketing_es", MailKind.NOT_PARCEL, 0.9, ()),
        ("shopify/marketing_pt", MailKind.NOT_PARCEL, 0.9, ()),
        ("amazon/changed_layout_pt", MailKind.UNKNOWN, 0.0, UNPARSED_NOTES),
    ],
)
def test_fixture_not_parsed(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
    path: str,
    kind: MailKind,
    confidence: float,
    notes: tuple[str, ...],
) -> None:
    """Marketing is skipped; a changed layout asks for a parser update."""
    message = load_eml(f"{path}.eml")
    result = parse_message(message, verdict_for(message), tz)
    assert result.parser == path.split("/", 1)[0]
    assert result.kind is kind
    assert result.confidence == confidence
    assert result.notes == notes
    assert not result.shipments


def test_carrier_changed_layout_asks_for_an_update(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A carrier's shipping e-mail it can't read asks for a parser update."""
    message = load_eml("carriers/ups_changed_layout_en.eml")
    result = parse_message(message, verdict_for(message), tz)
    assert result.parser == "ups"
    assert result.kind is MailKind.UNKNOWN
    assert result.confidence == 0.0
    assert result.notes == UNPARSED_NOTES
    assert not result.shipments


@pytest.mark.parametrize(
    "path",
    [
        "carriers/correos_express_marketing_es",
        "carriers/dhl_marketing_de",
        "carriers/gls_marketing_it",
        "carriers/inpost_marketing_pt",
        "carriers/mrw_service_notice_es",
        "carriers/nacex_marketing_es",
        "carriers/paack_survey_es",
        "carriers/ups_marketing_en",
    ],
)
def test_carrier_fixtures_about_something_else(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
    path: str,
) -> None:
    """A carrier's newsletters, surveys and notices are skipped, not reviewed."""
    message = load_eml(f"{path}.eml")
    result = parse_message(message, verdict_for(message), tz)
    assert result.kind is MailKind.NOT_PARCEL
    assert result.confidence == 0.9
    assert not result.notes
    assert not result.shipments


@pytest.mark.parametrize("path", ["amazon/refund_de", "amazon/refund_es"])
def test_refund_fixtures_are_marked(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
    path: str,
) -> None:
    """A refund is no parcel event: it's marked for the engine to drop."""
    message = load_eml(f"{path}.eml")
    result = parse_message(message, verdict_for(message), tz)
    assert result.parser == "amazon"
    assert result.kind is MailKind.NOT_PARCEL
    assert result.confidence == 1.0
    assert result.notes == (NOTE_REFUND,)
    assert not result.shipments
    assert not result.order_numbers


@pytest.mark.parametrize(
    ("path", "confidence", "orders", "eta", "notes"),
    [
        (
            "amazon/return_pickup_pt",
            0.9,
            ("404-5528193-7720416",),
            None,
            (NOTE_PICKUP_NEXT_WORKING_DAY,),
        ),
        (
            "amazon/return_pickup_no_order_pt",
            0.8,
            (),
            None,
            (NOTE_PICKUP_NEXT_WORKING_DAY,),
        ),
        (
            "amazon/return_pickup_es",
            0.9,
            ("402-6619027-3348175",),
            Eta(date(2026, 11, 13), date(2026, 11, 13)),
            (),
        ),
    ],
)
def test_customer_return_fixtures(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
    path: str,
    confidence: float,
    orders: tuple[str, ...],
    eta: Eta | None,
    notes: tuple[str, ...],
) -> None:
    """An Amazon return is a customer return with its pickup day.

    "Next working day" stays a note: the working days are the engine's.
    An e-mail without an order number or a return subject still counts.
    """
    message = load_eml(f"{path}.eml")
    result = parse_message(message, verdict_for(message), tz)
    assert result.parser == "amazon"
    assert result.kind is MailKind.CUSTOMER_RETURN
    assert result.confidence == confidence
    assert result.notes == notes
    assert result.order_numbers == orders
    assert len(result.items) == 1
    [shipment] = result.shipments
    assert shipment.eta == eta
    assert shipment.order_numbers == orders
    assert shipment.items == result.items


RETURN_SUBJECT = "Informação sobre o seu artigo"


@pytest.mark.parametrize(
    ("sender", "body", "kind", "notes"),
    [
        (
            "devolucoes@amazon.es",
            "Olá Alex Doe, a sua devolução foi registada.",
            MailKind.UNKNOWN,
            UNPARSED_NOTES,
        ),
        (
            "noreply@shop.app",
            "Hi Alex Doe, we've received your return.",
            MailKind.UNKNOWN,
            UNPARSED_NOTES,
        ),
        (
            "devolucoes@amazon.es",
            "A sua devolução foi registada.\nData de recolha: Dia útil seguinte",
            MailKind.CUSTOMER_RETURN,
            (NOTE_PICKUP_NEXT_WORKING_DAY,),
        ),
        (
            "devolucoes@amazon.es",
            "Olá Alex Doe, emitimos o seu reembolso de 12,99 €.",
            MailKind.NOT_PARCEL,
            (NOTE_REFUND,),
        ),
        # A body that only opens with an amount refunded is a refund: dropped.
        (
            "devolucoes@amazon.es",
            "Reembolso: 12,99 €.",
            MailKind.NOT_PARCEL,
            (NOTE_REFUND,),
        ),
        (
            "info@ctt.pt",
            "Olá Alex Doe, a sua devolução foi registada.",
            MailKind.NOT_PARCEL,
            (),
        ),
    ],
)
def test_unread_shop_return_is_not_skipped(
    calls: Calls,
    tz: ZoneInfo,
    sender: str,
    body: str,
    kind: MailKind,
    notes: tuple[str, ...],
) -> None:
    """A shop's return e-mail its parser can't read isn't silently skipped.

    The subject has no shipping words, but the body's return wording or
    pickup label says it's about a parcel; a refund is still dropped.
    Carriers' unread e-mails are judged by their subject, as before.
    """
    message = replace(_message(sender, RETURN_SUBJECT), text=body)
    result = parse_message(message, _verdict(message), tz)
    assert result.kind is kind
    assert result.notes == notes


@pytest.mark.parametrize(
    ("subject", "body", "kind", "notes"),
    [
        # Only a refund line says it's about a return.
        (
            "Devoluções",
            "Olá Alex Doe.\nReembolso de 12,99 € para o artigo Desk lamp, white.",
            MailKind.NOT_PARCEL,
            (),
        ),
        # A parcel going back to its sender is no customer return.
        (
            "A sua encomenda foi devolvida",
            "Olá Alex Doe.\nNão foi possível entregar a sua encomenda e foi "
            "devolvida ao remetente.",
            MailKind.UNKNOWN,
            UNPARSED_NOTES,
        ),
    ],
)
def test_orderless_amazon_mail_is_no_customer_return(
    tz: ZoneInfo, subject: str, body: str, kind: MailKind, notes: tuple[str, ...]
) -> None:
    """An Amazon e-mail without its order number needs customer-return words."""
    message = replace(_message("devolucoes@amazon.es", subject), text=body)
    result = parse_message(message, _verdict(message), tz)
    assert result.parser == "amazon"
    assert result.kind is kind
    assert result.notes == notes


@pytest.mark.parametrize(
    "extra", ["A sua devolução foi registada.", "Emitimos o seu reembolso."]
)
def test_shipping_mail_naming_a_return_keeps_its_shipment(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
    extra: str,
) -> None:
    """A shipping e-mail that also confirms a return or a refund still ships.

    An exchange does both; the body's own status comes first.
    """
    message = load_eml("amazon/shipped_ctt_pt.eml")
    message = replace(
        message,
        subject="Informação sobre a sua encomenda",
        text=f"{message.text}\n{extra}",
    )
    result = parse_message(message, verdict_for(message), tz)
    assert result.kind is MailKind.SHIPPED
    assert result.order_numbers == ("406-1928374-5647382",)


def test_carrier_return_is_left_alone(
    monkeypatch: pytest.MonkeyPatch, calls: Calls, tz: ZoneInfo
) -> None:
    """A carrier's return is a parcel going back: shops' wording doesn't apply."""
    expected = ParseResult(parser="ctt", kind=MailKind.RETURN, confidence=0.9)
    monkeypatch.setattr(parsers.carriers, "parse_carrier", lambda *args: expected)
    message = replace(
        _message("info@ctt.pt", RETURN_SUBJECT), text="A sua devolução foi registada."
    )
    assert parse_message(message, _verdict(message), tz) is expected


def test_no_parsers_pickup_point_holds_a_code() -> None:
    """Whichever parser read a pickup point, its name leaves without a code."""
    result = ParseResult(
        parser="amazon",
        kind=MailKind.READY_FOR_PICKUP,
        shipments=[
            ParsedShipment(
                pickup_point="Amazon Locker Sol PIN 4829", pickup_code="4829"
            ),
            ParsedShipment(pickup_point="PIN 4829"),
            ParsedShipment(),
        ],
    )
    cleaned = parsers._points_without_codes(result)
    assert [(s.pickup_point, s.pickup_code) for s in cleaned.shipments] == [
        ("Amazon Locker Sol", "4829"),
        (None, None),
        (None, None),
    ]
    assert result.shipments[0].pickup_point == "Amazon Locker Sol PIN 4829"
