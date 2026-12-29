"""Tests for the generic fallback parser."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import UTC, date, datetime, time
from urllib.parse import quote
from zoneinfo import ZoneInfo

import pytest

from custom_components.parcels.const import CONFIDENCE_APPLY, MailKind
from custom_components.parcels.parsers.base import (
    Eta,
    Link,
    MailMessage,
    ParseResult,
    SenderVerdict,
)
from custom_components.parcels.parsers.generic import (
    clean_sender_name,
    detect_kind,
    find_order_numbers,
    order_completed,
    parse_generic,
    text_kinds,
)

REF = datetime(2026, 11, 17, 9, 12, tzinfo=UTC)
CTT_URL = (
    "https://www.ctt.pt/feapl_2/app/open/objectSearch/objectSearch.jspx"
    "?objects=RR123456785PT"
)


def _message(
    subject: str,
    text: str,
    *,
    sender: str = "orders@loja-exemplo.example",
    name: str = "Loja Exemplo",
    links: Sequence[Link] = (),
    sent: datetime = REF,
    language: str | None = None,
) -> MailMessage:
    return MailMessage(
        message_id="<synthetic-1@loja-exemplo.example>",
        provider_id="1",
        provider="google",
        mailbox="alex@example.com",
        sender=sender,
        sender_name=name,
        subject=subject,
        date=sent,
        text=text,
        links=tuple(links),
        language=language,
    )


def _parse(message: MailMessage, tz: ZoneInfo) -> ParseResult | None:
    verdict = SenderVerdict(
        domain=message.sender_domain,
        authenticated=True,
        known=False,
        method="dmarc",
        reason="unknown_sender",
    )
    return parse_generic(message, verdict, tz)


def test_small_shop_with_ctt_number(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A small Portuguese shop sends a CTT S10 number."""
    message = load_eml("common/small_shop_ctt.eml")
    result = parse_generic(message, verdict_for(message), tz)
    assert result is not None
    assert result.parser == "generic"
    assert result.kind is MailKind.SHIPPED
    assert result.merchant == "Loja Exemplo"
    assert result.order_numbers == ("1042",)
    assert result.language == "pt"
    assert result.confidence == 0.8
    [shipment] = result.shipments
    assert shipment.carrier == "ctt"
    assert shipment.tracking_number == "RR123456785PT"
    assert shipment.kind is MailKind.SHIPPED
    assert shipment.eta == Eta(date(2026, 11, 19), date(2026, 11, 19))
    assert shipment.order_numbers == ("1042",)
    assert shipment.tracking_url == CTT_URL


def test_german_shop_with_dhl_link(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """The DHL number comes from the tracking link's query string."""
    message = load_eml("common/german_shop_dhl.eml")
    result = parse_generic(message, verdict_for(message), tz)
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert result.merchant == "Beispiel Shop"
    assert result.order_numbers == ("100234",)
    assert result.language == "de"
    assert result.confidence == 0.8
    [shipment] = result.shipments
    assert shipment.carrier == "dhl"
    assert shipment.tracking_number == "00340434161094015902"
    assert shipment.eta == Eta(date(2026, 11, 19), date(2026, 11, 19))
    assert shipment.tracking_url is not None
    assert shipment.tracking_url.startswith("https://")


def test_order_confirmation(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """An order confirmation gives one shipment without a number."""
    message = load_eml("common/order_confirmation.eml")
    result = parse_generic(message, verdict_for(message), tz)
    assert result is not None
    assert result.kind is MailKind.ORDER
    assert result.merchant == "Example Store"
    assert result.order_numbers == ("#1001",)
    assert result.confidence == 0.6
    [shipment] = result.shipments
    assert shipment.tracking_number is None
    assert shipment.kind is MailKind.ORDER
    assert shipment.order_numbers == ("#1001",)


def test_shop_shipped_with_wrapped_order_links(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """Links through Safe Links and SES click tracking to the shop give no number."""
    message = load_eml("common/ubiquiti_shipped_wrapped_link.eml")
    assert [link.text for link in message.links] == [
        "Download Invoice",
        "View Order",
        "View Your Order",
    ]
    result = parse_generic(message, verdict_for(message), tz)
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert result.merchant == "Ubiquiti Store"
    assert result.order_numbers == ("#EU1234567",)
    assert result.confidence < CONFIDENCE_APPLY
    [shipment] = result.shipments
    assert shipment.tracking_number is None
    assert shipment.carrier is None


def test_shop_shipped_with_number_in_wrapped_track_link(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A carrier link inside Safe Links and SES click tracking gives its number."""
    message = load_eml("common/ubiquiti_shipped_wrapped_link.eml")
    carrier_link = (
        "https://www.dhl.com/pt-en/home/tracking/tracking-express.html"
        "?submit=1&tracking-id=4818240420"
    )
    ses_link = (
        "https://a1b2c3.r.eu-west-1.awstrack.me/L0/"
        + quote(carrier_link, safe=":=")
        + "/2/0102019a1b2c3d4e-5f6a7b8c-9d0e-4f1a-8b2c-3d4e5f6a7b8c-000000"
        "/Xy3kQ9wPzL_-2mN8vB4cR1tY6uE=474"
    )
    safe_link = (
        "https://eur01.safelinks.protection.outlook.com/?url="
        + quote(ses_link, safe="")
        + "&reserved=0"
    )
    message = replace(message, links=(*message.links, Link(safe_link, "Track")))
    result = parse_generic(message, verdict_for(message), tz)
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert result.confidence >= CONFIDENCE_APPLY
    [shipment] = result.shipments
    assert (shipment.tracking_number, shipment.carrier) == ("4818240420", "dhl")


@pytest.mark.parametrize(
    "fixture", ["common/unknown_phone_only.eml", "common/newsletter.eml"]
)
def test_nothing_parcel_like(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
    fixture: str,
) -> None:
    """A phone number alone or a newsletter gives nothing."""
    message = load_eml(fixture)
    assert parse_generic(message, verdict_for(message), tz) is None


def test_ready_for_pickup_with_point_and_code(tz: ZoneInfo) -> None:
    """Pickup point and code are read from their labels."""
    message = _message(
        "A sua encomenda está disponível para levantamento",
        "Olá Alex,\nA sua encomenda RR123456785PT está disponível para"
        " levantamento.\nPonto de recolha: Papelaria Exemplo, Rua Exemplo 1\n"
        "Código de levantamento: 482913\nObrigado.",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP
    [shipment] = result.shipments
    assert shipment.pickup_point == "Papelaria Exemplo, Rua Exemplo 1"
    assert shipment.pickup_code == "482913"
    assert shipment.eta is None


def test_pickup_point_on_next_line(tz: ZoneInfo) -> None:
    """A pickup point label alone on a line names the point below it."""
    message = _message(
        "Your parcel is ready for pickup",
        "Hi Alex,\nYour parcel RR123456785PT is ready for pickup.\nPickup point\n"
        "Papelaria Exemplo\nRua Exemplo 1\nPickup code: 482913",
    )
    result = _parse(message, tz)
    assert result is not None
    [shipment] = result.shipments
    assert shipment.pickup_point == "Papelaria Exemplo"
    assert shipment.pickup_code == "482913"


@pytest.mark.parametrize(
    ("subject", "text"),
    [
        (
            "We missed you",
            "We tried to deliver your parcel RR123456785PT but nobody was home."
            "\nCollection point: Papelaria Exemplo, Rua Exemplo 1",
        ),
        (
            "Tentativa de entrega",
            "Tentámos entregar a sua encomenda RR123456785PT.\n"
            "Local de levantamento\nPapelaria Exemplo\nRua Exemplo 1",
        ),
        (
            "Zustellversuch",
            "Ihr Paket RR123456785PT konnte leider nicht zugestellt werden.\n"
            "Abholstelle: Papelaria Exemplo",
        ),
    ],
)
def test_missed_attempt_names_where_it_was_taken(
    subject: str, text: str, tz: ZoneInfo
) -> None:
    """A missed attempt's pickup point label names where the parcel went."""
    result = _parse(_message(subject, text), tz)
    assert result is not None
    assert result.kind is MailKind.ATTEMPTED
    [shipment] = result.shipments
    assert shipment.pickup_point is not None
    assert shipment.pickup_point.startswith("Papelaria Exemplo")


@pytest.mark.parametrize(
    "line",
    [
        "Shop: Loja Exemplo",
        "Loja: Loja Exemplo",
        "Ponto de entrega: Rua Exemplo 1",
        "Punto de entrega: Calle Ejemplo 1",
    ],
)
def test_missed_attempt_shop_or_address_is_no_place(line: str, tz: ZoneInfo) -> None:
    """On a missed attempt a shop row or the delivery address isn't a place."""
    message = _message(
        "We missed you",
        f"We tried to deliver your parcel RR123456785PT.\n{line}",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.kind is MailKind.ATTEMPTED
    [shipment] = result.shipments
    assert shipment.pickup_point is None


def test_carrier_sender_has_no_merchant(tz: ZoneInfo) -> None:
    """A carrier is not a merchant; a number without check digit caps at 0.5."""
    message = _message(
        "Your parcel is on its way",
        "Your DPD parcel 01234567890123 will be delivered on Thursday,"
        " 19 November between 13:00 and 14:00.",
        sender="notifications@dpd.de",
        name="DPD",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.merchant is None
    assert result.confidence == 0.5
    [shipment] = result.shipments
    assert shipment.carrier == "dpd"
    assert shipment.tracking_number == "01234567890123"
    assert shipment.eta == Eta(
        date(2026, 11, 19), date(2026, 11, 19), time(13, 0), time(14, 0)
    )


@pytest.mark.parametrize(
    ("subject", "text", "kind", "confidence", "note"),
    [
        (
            "Your order has shipped",
            "Tracking number: RR123456785PT",
            MailKind.SHIPPED,
            0.8,
            "kind_from_subject",
        ),
        (
            "Update on your purchase",
            "Hi Alex,\nYour order has shipped.\nTracking number: RR123456785PT",
            MailKind.SHIPPED,
            0.7,
            "kind_from_body",
        ),
        (
            "Information",
            "Hi Alex,\nTracking number: RR123456785PT",
            MailKind.SHIPPED,
            0.7,
            "kind_default",
        ),
        (
            "Your order has shipped",
            "Tracking number: ABC123456789",
            MailKind.SHIPPED,
            0.5,
            "kind_from_subject",
        ),
    ],
)
def test_confidence(
    tz: ZoneInfo,
    subject: str,
    text: str,
    kind: MailKind,
    confidence: float,
    note: str,
) -> None:
    """0.5 base, +0.2 for a check digit, +0.1 for a subject kind; capped."""
    result = _parse(_message(subject, text), tz)
    assert result is not None
    assert result.kind is kind
    assert result.confidence == confidence
    assert note in result.notes
    assert ("check_digit" in result.notes) is (confidence > 0.6)


def test_one_shipment_per_number_validated_first(tz: ZoneInfo) -> None:
    """Each distinct number is a shipment; check-digit numbers come first."""
    message = _message(
        "Your order has shipped",
        "Your order was sent in two parcels: 01234567890123 (DPD) and"
        " RR123456785PT.\nTracking: DPD 01234567890123",
    )
    result = _parse(message, tz)
    assert result is not None
    assert [(s.carrier, s.tracking_number) for s in result.shipments] == [
        ("ctt", "RR123456785PT"),
        ("dpd", "01234567890123"),
    ]


def test_carrier_from_link_host(tz: ZoneInfo) -> None:
    """A number without its own carrier takes the carrier of the only link."""
    message = _message(
        "Your order has shipped",
        "Tracking number: 12345678901",
        links=[Link("https://gls-group.com/track", "Track your parcel")],
    )
    result = _parse(message, tz)
    assert result is not None
    [shipment] = result.shipments
    assert shipment.carrier == "gls"
    assert shipment.tracking_url == "https://gls-group.com/track/12345678901"


def test_order_kind_kept_with_numbers(tz: ZoneInfo) -> None:
    """An order confirmation that already has a number stays an order."""
    message = _message(
        "Order confirmation",
        "Thanks for your order #1001.\nTracking number: RR123456785PT",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.kind is MailKind.ORDER
    assert result.order_numbers == ("#1001",)
    assert result.shipments[0].tracking_number == "RR123456785PT"


def test_out_for_delivery_without_date_is_today(tz: ZoneInfo) -> None:
    """Out for delivery means today, in local time."""
    message = _message(
        "Your parcel is out for delivery",
        "Tracking number: RR123456785PT",
        sent=datetime(2026, 7, 14, 23, 30, tzinfo=UTC),
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.shipments[0].eta == Eta(date(2026, 7, 15), date(2026, 7, 15))


def test_shop_says_when_the_customer_receives_it(tz: ZoneInfo) -> None:
    """A shop's e-mail that says when the customer receives the parcel, as
    Zara's range of days under "Receberá o seu envio:", gives them (#50)."""
    message = _message(
        "O seu pedido 51234567890 foi enviado",
        "Olá ALEX,\nO seu pedido 51234567890 já foi enviado.\nReceberá o seu envio:\n"
        "quarta-feira 30 de dezembro - segunda-feira 4 de janeiro\n"
        "Pode seguir o seu envio na secção A minha conta.",
        sender="noreply@zara.example",
        name="ZARA",
        sent=datetime(2026, 12, 28, 9, 0, tzinfo=UTC),
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert [shipment.eta for shipment in result.shipments] == [
        Eta(date(2026, 12, 30), date(2027, 1, 4))
    ]


def test_zaras_sent_email_gives_its_whole_range(tz: ZoneInfo) -> None:
    """Zara's "sent" e-mail writes a comma between each day and its month:
    the whole range counts, not only its first day (#53)."""
    message = _message(
        "O seu pedido foi enviado",
        "O seu pedido foi enviado.\nPedido Nº 51234567890\nReceberás a tua entrega:\n"
        "Quarta-feira 30, Dezembro - Segunda-feira 04, Janeiro\n"
        "Faça o seguimento aqui",
        sender="noreply@zara.example",
        name="ZARA",
        sent=datetime(2026, 12, 29, 10, 4, tzinfo=UTC),
    )
    result = _parse(message, tz)
    assert result is not None
    assert [shipment.eta for shipment in result.shipments] == [
        Eta(date(2026, 12, 30), date(2027, 1, 4))
    ]


def test_an_order_sent_in_two_packages_names_its_order_on_both(tz: ZoneInfo) -> None:
    """ "A encomenda 4521 foi enviada em 2 volumes: …" gives the order to both
    packages, without a marker before its number (#53)."""
    message = _message(
        "A sua encomenda foi enviada",
        "Olá Ana,\nA encomenda 4521 foi enviada em 2 volumes: RR123456785PT e "
        "RR111111115PT.\nObrigado,\nLoja Exemplo",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert [
        (shipment.tracking_number, shipment.order_numbers)
        for shipment in result.shipments
    ] == [("RR123456785PT", ("4521",)), ("RR111111115PT", ("4521",))]


def test_an_order_being_prepared_is_ordered(tz: ZoneInfo) -> None:
    """A Portuguese shop's "em preparação" is an order, with its number (#53)."""
    message = _message(
        "A sua encomenda",
        "Olá Ana,\nA sua encomenda #4521 está em preparação.\nObrigado,\nLoja Exemplo",
    )
    result = _parse(message, tz)
    assert result is not None
    assert (result.kind, result.order_numbers) == (MailKind.ORDER, ("#4521",))


@pytest.mark.parametrize(
    ("sender", "text"),
    [
        (
            "geral@desconhecido.example",
            "A sua encomenda 61000012310 foi entregue hoje às 10:12.",
        ),
        ("orders@loja-exemplo.example", "A sua encomenda 4521 foi enviada."),
        ("orders@loja-exemplo.example", "A sua encomenda 4521 está a ser preparada."),
    ],
)
def test_a_bare_order_needs_a_tracking_number(
    sender: str, text: str, tz: ZoneInfo
) -> None:
    """Without a tracking number, a number written bare after "encomenda",
    a stranger's or a carrier's as well, is no order, so its verb gives no
    status (#53)."""
    message = _message("A sua encomenda", f"Olá,\n{text}", sender=sender)
    assert _parse(message, tz) is None


def test_a_tracking_number_after_encomenda_stays_one(tz: ZoneInfo) -> None:
    """A tracking number the e-mail also writes bare after "a sua encomenda"
    is no order (#53)."""
    message = _message(
        "A sua encomenda foi enviada",
        "Olá,\nA sua encomenda 12345678901 foi enviada.\n"
        "Siga-a com o número de seguimento GLS 12345678901.",
    )
    result = _parse(message, tz)
    assert result is not None
    assert [
        (shipment.tracking_number, shipment.order_numbers)
        for shipment in result.shipments
    ] == [("12345678901", ())]


@pytest.mark.parametrize(
    "text",
    [
        # A number of volumes, a year or a sentence without a verb after it.
        "A encomenda 2 volumes foi enviada.",
        "Recebeu a encomenda 2026 dias depois.",
        "Veja a encomenda 4521 no site.",
    ],
)
def test_a_bare_number_after_encomenda_needs_its_verb(text: str) -> None:
    """Without a marker, only "a (sua) encomenda N" before a verb names the
    order (#53)."""
    assert find_order_numbers(text, bare=True) == []


@pytest.mark.parametrize(
    ("header", "first", "second"),
    [
        ("Produto Quantidade Preço", "T-shirt Exemplo - Azul, M", "Caneca Exemplo"),
        ("Producto Cantidad Precio", "Camiseta Ejemplo - Azul, M", "Taza Ejemplo"),
        ("Product Quantity Price", "Example T-shirt - Blue, M", "Example Mug"),
        ("Produkt Anzahl Preis", "Beispiel T-Shirt - Blau, M", "Beispiel Tasse"),
        ("Produit Quantité Prix", "T-shirt Exemple - Bleu, M", "Tasse Exemple"),
        ("Prodotto Quantità Prezzo", "Maglietta Esempio - Blu, M", "Tazza Esempio"),
        ("Product Aantal Prijs", "Voorbeeld T-shirt - Blauw, M", "Voorbeeld Mok"),
    ],
    ids=["pt", "es", "en", "de", "fr", "it", "nl"],
)
def test_shop_s_items_table(header: str, first: str, second: str, tz: ZoneInfo) -> None:
    """A shop's table of the order's items, as WooCommerce's in its
    languages, gives each row's name, size and colour included (#50)."""
    message = _message(
        "Encomenda #4521",
        f"[Encomenda #4521] (17 de Novembro de 2026)\n{header}\n{first} 1 19,90 €\n"
        f"{second} 2 29,90 €\nSubtotal: 49,80 €\nTotal: 53,79 €\n"
        "Número de seguimento: RR123456785PT",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.items == (first, second)


def test_shop_s_items_table_without_its_codes_or_recommendations(tz: ZoneInfo) -> None:
    """A code column's value isn't the item's name, and a table of
    recommended products holds no items (#50)."""
    message = _message(
        "A sua encomenda foi enviada",
        "Número de seguimento: RR123456785PT\nProduto Ref. Quantidade Preço\n"
        "T-shirt Exemplo TS-001 1 19,90 €\nTotal: 19,90 €\n\nRecomendados para si\n"
        "Produto Quantidade Preço\nCaneca Exemplo 1 9,90 €",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.items == ("T-shirt Exemplo",)


@pytest.mark.parametrize(
    "lines",
    [
        "Poster Exemplo 30 \u00d7 40, moldura preta.",
        "Portes de envio \u00d7 1 = 3,99 \u20ac\nDesconto de boas-vindas \u00d7 1 = -5,00 \u20ac\n"
        "Cupão \u00d7 1 = -2,00 \u20ac\nTotal \u00d7 1 = 53,79 \u20ac",
        "Produto Quantidade Preço\nPortes de envio 1 4,99 \u20ac\nDesconto 1 -5,00 \u20ac\n"
        "Total 1 53,79 \u20ac",
        "Produto Quantidade Preço\nRua Exemplo 12 1 2840",
        "Item Qty Valor\nEntidade 1 11249\nReferência 1 123 456 789\n"
        "Montante 1 53,79 \u20ac",
        "Também lhe pode interessar\nProduto Quantidade Preço\nCalças Exemplo 1 29,90 \u20ac\n"
        "Sapatos Exemplo \u00d7 1",
        # Dutch (#53).
        "Product Aantal Prijs\nKortingscode WELKOM10 1 -5,00 \u20ac",
        "Misschien vind je dit ook leuk\nProduct Aantal Prijs\nBroek Voorbeeld 1 29,90 \u20ac",
    ],
    ids=[
        "size",
        "fees-written",
        "fees-table",
        "address",
        "payment",
        "recommended",
        "discount-code-nl",
        "recommended-nl",
    ],
)
def test_no_items_from_sizes_fees_payments_or_recommendations(
    lines: str, tz: ZoneInfo
) -> None:
    """A size, a fee, a discount, a total, a payment's details, an address
    and what a shop recommends are no items (#50)."""
    message = _message(
        "A sua encomenda 4521 foi enviada",
        f"A sua encomenda 4521 foi enviada com CTT (RR123456785PT).\n{lines}",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.items == ()


def test_items_written_with_how_many(tz: ZoneInfo) -> None:
    """ "T-shirt Exemplo \u00d7 1" and "Caderno A5 \u00d7 1" name items; "30 \u00d7 40 cm"
    is a size (#50)."""
    message = _message(
        "A sua encomenda #4521 foi enviada (1 de 2)",
        "Olá Alex,\nParte da sua encomenda #4521 foi enviada: T-shirt Exemplo \u00d7 1.\n"
        "Caderno A5 \u00d7 1\nQuadro Exemplo 30 \u00d7 40 cm, a enviar em breve.\n"
        "Número de seguimento CTT: RR123456785PT",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.items == ("T-shirt Exemplo", "Caderno A5")


def test_a_line_naming_two_packages_gives_neither_its_items(tz: ZoneInfo) -> None:
    """ "07123456789025 sustituye al envío 07123456789012 (Gorra Ejemplo \u00d7 1)"
    tells neither package's items (#50)."""
    message = _message(
        "Tu pedido #4521 ha sido enviado",
        "Hola Alex,\nTu pedido #4521 ha sido enviado.\n"
        "Paquete 1: 07123456789012 (Camiseta Ejemplo \u00d7 1)\n"
        "Paquete 2: 07123456789025 (Taza Ejemplo \u00d7 2)\n"
        "Resumen: 07123456789025 sustituye al envío 07123456789012 (Gorra Ejemplo \u00d7 1)\n",
        language="es",
    )
    result = _parse(message, tz)
    assert result is not None
    assert [
        (shipment.tracking_number, shipment.items) for shipment in result.shipments
    ] == [
        ("07123456789012", ("Camiseta Ejemplo",)),
        ("07123456789025", ("Taza Ejemplo",)),
    ]


def test_each_package_s_items_on_its_own_line(tz: ZoneInfo) -> None:
    """Items written on a package's line are that package's: what tells the
    order's packages apart (#50)."""
    message = _message(
        "Tu pedido #4521 ha sido enviado",
        "Hola Alex,\nTu pedido #4521 ha sido enviado.\n"
        "Paquete 1: 07123456789012 (Camiseta Ejemplo \u00d7 1)\n"
        "Paquete 2: 07123456789025 (Taza Ejemplo \u00d7 2)\n",
        language="es",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.items == ("Camiseta Ejemplo", "Taza Ejemplo")
    assert [
        (shipment.tracking_number, shipment.items) for shipment in result.shipments
    ] == [
        ("07123456789012", ("Camiseta Ejemplo",)),
        ("07123456789025", ("Taza Ejemplo",)),
    ]


def test_no_eta_for_delivered_or_unanchored_dates(tz: ZoneInfo) -> None:
    """Delivered e-mails have no ETA; order and footer dates are not ETAs."""
    delivered = _message(
        "Your parcel has been delivered",
        "Tracking number: RR123456785PT\nEstimated delivery: 19 November",
    )
    footer = _message(
        "Your order has shipped",
        "Order date: 17/11/2026\nTracking number: RR123456785PT\n"
        "© 2026 Loja Exemplo, 20 November",
    )
    for message in (delivered, footer):
        result = _parse(message, tz)
        assert result is not None
        assert result.shipments[0].eta is None


def test_merchant_falls_back_to_domain(tz: ZoneInfo) -> None:
    """A display name with only noise words gives the sender's domain."""
    message = _message(
        "Your order has shipped",
        "Tracking number: RR123456785PT",
        sender="no-reply@mail.loja-exemplo.example",
        name="No-Reply",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.merchant == "loja-exemplo.example"


def test_carrier_brand_in_shop_sender_name(tz: ZoneInfo) -> None:
    """A shop that sends its carrier's notices names the carrier, not itself.

    The brand in the display name gives the carrier when the number has its
    format; the shop is then named by its domain.
    """
    message = _message(
        "A sua encomenda está a caminho",
        "Olá,\nA sua encomenda 61234567890123 será entregue amanhã.\n"
        "Número de envio: 61234567890123",
        sender="avisos@bricolage-exemplo.example",
        name="GLS PT Informa",
    )
    result = _parse(message, tz)
    assert result is not None
    assert result.merchant == "bricolage-exemplo.example"
    [shipment] = result.shipments
    assert shipment.carrier == "gls"
    assert shipment.tracking_number == "61234567890123"
    assert shipment.tracking_url is not None
    assert "gls" in shipment.tracking_url


def test_carrier_brand_needs_the_carrier_format(tz: ZoneInfo) -> None:
    """A number the named carrier can't have keeps its carrier unknown."""
    message = _message(
        "A sua encomenda está a caminho",
        "Número de envio: ABC123456789",
        sender="avisos@bricolage-exemplo.example",
        name="GLS PT Informa",
    )
    result = _parse(message, tz)
    assert result is not None
    [shipment] = result.shipments
    assert shipment.tracking_number == "ABC123456789"
    assert shipment.carrier is None


def test_shop_note_names_mrw_with_a_lettered_number(tz: ZoneInfo) -> None:
    """A shop's note gives MRW's number with a letter in the sixth place:
    the number keeps its carrier (#42)."""
    message = _message(
        "Anotação adicionada à sua encomenda de 16/11/2026 do Loja Exemplo",
        "A seguinte nota foi adicionada à sua encomenda:\nBoa tarde,\n"
        "Informo que a sua encomenda seguiu hoje pela transportadora MRW com "
        "o tracking Nº: 02650A123456.\n[Encomenda #4521] (16/11/2026)\n",
    )
    result = _parse(message, tz)
    assert result is not None
    [shipment] = result.shipments
    assert shipment.carrier == "mrw"
    assert shipment.tracking_number == "02650A123456"


# Out-for-delivery e-mails with a delivery PIN or one-time code: subject, body.
STATUS_WITH_CODE = {
    "pt": (
        "A sua encomenda está em distribuição",
        "Olá Alex,\nA sua encomenda RR123456785PT está em distribuição.\n"
        "Código de entrega: 4821\n",
    ),
    "es": (
        "Tu pedido está en reparto",
        "Hola Alex,\nTu pedido RR123456785PT está en reparto.\n"
        "Tu código de entrega es 4821.\n",
    ),
    "en": (
        "Your parcel is out for delivery",
        "Hi Alex,\nYour parcel RR123456785PT is out for delivery today.\n"
        "Your one-time password (OTP) is 4821.\n",
    ),
    "de": (
        "Ihr Paket ist in Zustellung",
        "Hallo Alex,\nIhr Paket RR123456785PT wird heute zugestellt.\n"
        "Ihr Zustellcode lautet: 4821\n",
    ),
    "fr": (
        "Votre colis est en cours de livraison",
        "Bonjour Alex,\nVotre colis RR123456785PT est en cours de livraison.\n"
        "Votre code de livraison est 4821.\n",
    ),
    "it": (
        "Il tuo pacco è in consegna",
        "Ciao Alex,\nIl tuo pacco RR123456785PT è in consegna oggi.\n"
        "Il codice di consegna è 4821.\n",
    ),
    "nl": (
        "Je pakket wordt vandaag bezorgd",
        "Hoi Alex,\nJe pakket RR123456785PT wordt vandaag bezorgd.\n"
        "Je bezorgcode is 4821.\n",
    ),
}


@pytest.mark.parametrize("lang", STATUS_WITH_CODE)
def test_status_email_with_a_code(tz: ZoneInfo, lang: str) -> None:
    """A delivery code next to a status is kept, and the status too."""
    subject, text = STATUS_WITH_CODE[lang]
    result = _parse(_message(subject, text), tz)
    assert result is not None
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.language == lang
    [shipment] = result.shipments
    assert shipment.kind is MailKind.OUT_FOR_DELIVERY
    assert shipment.tracking_number == "RR123456785PT"
    assert shipment.pickup_code == "4821"


# E-mails whose only news is a code: subject, body, tracking and order numbers.
CODE_ONLY = {
    "pt": (
        "Código de entrega da sua encomenda",
        "Olá Alex,\nO código de entrega da sua encomenda RR123456785PT é 4821.\n",
        "RR123456785PT",
        (),
    ),
    "es": (
        "Tu código de entrega",
        "Hola Alex,\nEl código de entrega de tu pedido RR123456785PT es 4821.\n",
        "RR123456785PT",
        (),
    ),
    "en": (
        "Your delivery code",
        "Hi Alex,\nYour delivery code for parcel RR123456785PT is 4821.\n",
        "RR123456785PT",
        (),
    ),
    "de": (
        "Ihr Zustellcode",
        "Hallo Alex,\nDer Zustellcode für Ihre Sendung RR123456785PT lautet 4821.\n",
        "RR123456785PT",
        (),
    ),
    "fr": (
        "Votre code de livraison",
        "Bonjour Alex,\nLe code de livraison de votre colis RR123456785PT est 4821.\n",
        "RR123456785PT",
        (),
    ),
    "it": (
        "Il tuo codice di consegna",
        "Ciao Alex,\nIl codice di consegna del pacco RR123456785PT è 4821.\n",
        "RR123456785PT",
        (),
    ),
    "nl": (
        "Je bezorgcode",
        "Hoi Alex,\nDe bezorgcode voor bestelnummer 77012 is 4821.\n",
        None,
        ("77012",),
    ),
}


@pytest.mark.parametrize("lang", CODE_ONLY)
def test_code_only_email(tz: ZoneInfo, lang: str) -> None:
    """An e-mail whose only news is a code for a parcel has the kind CODE."""
    subject, text, number, orders = CODE_ONLY[lang]
    result = _parse(_message(subject, text), tz)
    assert result is not None
    assert result.kind is MailKind.CODE
    assert result.language == lang
    assert result.confidence >= CONFIDENCE_APPLY
    assert "kind_from_code" in result.notes
    assert result.order_numbers == orders
    [shipment] = result.shipments
    assert shipment.kind is MailKind.CODE
    assert shipment.tracking_number == number
    assert shipment.pickup_code == "4821"
    assert shipment.eta is None


def test_code_only_email_needs_a_parcel(tz: ZoneInfo) -> None:
    """A code for an order is a CODE result; a code for nothing is none."""
    order = _message(
        "Your delivery code", "Hi Alex,\nYour delivery code for order #1001 is 4821.\n"
    )
    result = _parse(order, tz)
    assert result is not None
    assert result.kind is MailKind.CODE
    assert result.order_numbers == ("#1001",)
    assert [shipment.pickup_code for shipment in result.shipments] == ["4821"]
    nothing = _message("Your delivery code", "Hi Alex,\nYour delivery code is 4821.\n")
    assert _parse(nothing, tz) is None


# A code next to tracking or order numbers: subject, body, then the tracking
# number, the order numbers and the code the e-mail must give.
APART = {
    "code_is_no_tracking_number_pt": (
        "O seu pedido está em distribuição",
        "Olá Alex,\nO seu pedido n.º 1001 está em distribuição pela CTT.\n"
        "Código de entrega: 7391520486\n",
        None,
        ("1001",),
        "7391520486",
    ),
    "code_is_no_tracking_number_es": (
        "Tu pedido ha sido enviado",
        "Hola Alex,\nTu pedido n.º 1001 ha sido enviado con SEUR.\n"
        "Código de entrega: 73915204\n",
        None,
        ("1001",),
        "73915204",
    ),
    "code_is_no_order_number": (
        "A sua encomenda está em distribuição",
        "Olá Alex,\nA sua encomenda RR123456785PT está em distribuição.\n"
        "Código de entrega do pedido: 4821\n",
        "RR123456785PT",
        (),
        "4821",
    ),
    "order_number_is_no_code": (
        "A sua encomenda está disponível para levantamento",
        "Olá Alex,\nA sua encomenda RR123456785PT está disponível para"
        " levantamento.\nPedido n.º 48213\nCódigo de levantamento: 48213\n",
        "RR123456785PT",
        ("48213",),
        None,
    ),
    "tracking_number_is_no_code": (
        "Tu pedido está en reparto",
        "Hola Alex,\nTu pedido está en reparto con SEUR.\n"
        "Número de envío SEUR: 0628174539\nCódigo de entrega: 0628174539\n"
        "Código de entrega del envío 0628174539: 73915204\n",
        "0628174539",
        (),
        "73915204",
    ),
}


@pytest.mark.parametrize("case", APART)
def test_codes_and_numbers_stay_apart(tz: ZoneInfo, case: str) -> None:
    """A code is never a tracking or order number, nor the other way round."""
    subject, text, number, orders, code = APART[case]
    result = _parse(_message(subject, text), tz)
    assert result is not None
    assert result.order_numbers == orders
    [shipment] = result.shipments
    assert shipment.tracking_number == number
    assert shipment.pickup_code == code


@pytest.mark.parametrize(
    ("subject", "text", "sender"),
    [
        (
            "Delivery Status Notification (Failure)",
            "Your order has shipped\nTracking number: RR123456785PT",
            "mailer-daemon@googlemail.com",
        ),
        (
            "Undeliverable: Your order has shipped",
            "Tracking number: RR123456785PT",
            "postmaster@outlook.example",
        ),
        (
            "Your parcel has been delivered",
            "Hi Alex,\nyour parcel has been delivered. Thanks!",
            "orders@loja-exemplo.example",
        ),
        ("Hello", "", "orders@loja-exemplo.example"),
    ],
)
def test_returns_none(tz: ZoneInfo, subject: str, text: str, sender: str) -> None:
    """Bounces, and kinds without any number or order number, give None."""
    assert _parse(_message(subject, text, sender=sender), tz) is None


@pytest.mark.parametrize(
    ("subject", "kind"),
    [
        ("Your order #1001 has been confirmed", MailKind.ORDER),
        ("Order confirmation", MailKind.ORDER),
        ("Your order has shipped", MailKind.SHIPPED),
        ("Your package is on its way", MailKind.SHIPPED),
        ("Your parcel is in transit", MailKind.IN_TRANSIT),
        ("Out for delivery today", MailKind.OUT_FOR_DELIVERY),
        ("Your parcel will be delivered today", MailKind.OUT_FOR_DELIVERY),
        ("Your parcel has been delivered", MailKind.DELIVERED),
        ("We missed you - delivery attempt", MailKind.ATTEMPTED),
        ("Your parcel is ready for pickup", MailKind.READY_FOR_PICKUP),
        ("Your shipment is delayed", MailKind.DELAYED),
        ("Customs clearance required for your parcel", MailKind.CUSTOMS),
        ("Your return has been received", MailKind.RETURN),
        ("Your refund has been processed", MailKind.RETURN),
        ("Your order has been cancelled", MailKind.CANCELLED),
        ("Confirmação da encomenda n.º 1042", MailKind.ORDER),
        ("A sua encomenda foi enviada", MailKind.SHIPPED),
        ("A sua encomenda está em distribuição", MailKind.OUT_FOR_DELIVERY),
        ("A sua encomenda foi entregue", MailKind.DELIVERED),
        ("Encomenda disponível para levantamento", MailKind.READY_FOR_PICKUP),
        ("Pedido confirmado", MailKind.ORDER),
        ("Tu pedido ha sido enviado", MailKind.SHIPPED),
        ("Tu pedido está en reparto", MailKind.OUT_FOR_DELIVERY),
        ("Tu pedido ha sido entregado", MailKind.DELIVERED),
        ("Tu paquete está listo para recoger", MailKind.READY_FOR_PICKUP),
        ("Bestellbestätigung", MailKind.ORDER),
        ("Ihre Bestellung wurde versandt", MailKind.SHIPPED),
        ("Ihr Paket wird heute zugestellt", MailKind.OUT_FOR_DELIVERY),
        ("Ihr Paket wurde zugestellt", MailKind.DELIVERED),
        ("Ihre Sendung liegt zur Abholung bereit", MailKind.READY_FOR_PICKUP),
        ("Confirmation de commande", MailKind.ORDER),
        ("Votre commande a été expédiée", MailKind.SHIPPED),
        ("Votre colis est en cours de livraison", MailKind.OUT_FOR_DELIVERY),
        ("Votre colis a été livré", MailKind.DELIVERED),
        ("Conferma d'ordine", MailKind.ORDER),
        ("Il tuo ordine è stato spedito", MailKind.SHIPPED),
        ("Il tuo pacco è in consegna", MailKind.OUT_FOR_DELIVERY),
        ("Il tuo pacco è stato consegnato", MailKind.DELIVERED),
        ("Bedankt voor je bestelling", MailKind.ORDER),
        ("Je bestelling is verzonden", MailKind.SHIPPED),
        ("Je pakket wordt vandaag bezorgd", MailKind.OUT_FOR_DELIVERY),
        ("Je pakket is bezorgd", MailKind.DELIVERED),
    ],
)
def test_detect_kind_from_subject(subject: str, kind: MailKind) -> None:
    """Localised subjects in all seven languages."""
    assert detect_kind(subject) == (kind, "subject")


@pytest.mark.parametrize(
    ("subject", "kind"),
    [
        (
            "Your parcel was delivered to the DPD Pickup point",
            MailKind.READY_FOR_PICKUP,
        ),
        ("Your parcel was delivered to the carrier", MailKind.SHIPPED),
        ("Your parcel was delivered to our depot", MailKind.IN_TRANSIT),
    ],
)
def test_delivered_to_a_handover_point(subject: str, kind: MailKind) -> None:
    """Delivered to a pickup point, carrier or depot is not delivered home."""
    assert detect_kind(subject) == (kind, "subject")


@pytest.mark.parametrize(
    ("subject", "kind"),
    [
        ("Votre colis a été livré à notre partenaire local", MailKind.IN_TRANSIT),
        (
            "Il tuo pacco è stato consegnato al nostro partner locale",
            MailKind.IN_TRANSIT,
        ),
        ("Je pakket is bezorgd bij onze lokale partner", MailKind.IN_TRANSIT),
        ("Votre colis a été livré à votre conjoint", MailKind.DELIVERED),
        ("Il tuo pacco è stato consegnato al tuo partner", MailKind.DELIVERED),
        ("Je pakket is bezorgd bij je partner", MailKind.DELIVERED),
    ],
)
def test_local_partner_handover_is_not_spouse_delivery(
    subject: str, kind: MailKind
) -> None:
    """Local delivery partners are handovers; spouse terms still mean delivered."""
    assert detect_kind(subject) == (kind, "subject")


_DEC_4 = datetime(2026, 12, 4, 15, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        pytest.param(
            "La tua spedizione 123456789012 è stata consegnata al nostro partner"
            " locale, che te l'ha consegnata oggi alle 14:32.",
            MailKind.DELIVERED,
            id="it_delivered_on",
        ),
        pytest.param(
            "Je pakket 3SABCD1234567 is bezorgd bij onze lokale partner en vandaag"
            " om 14:32 aan je overhandigd.",
            MailKind.DELIVERED,
            id="nl_delivered_on",
        ),
        pytest.param(
            "La tua spedizione 123456789012 è stata consegnata al nostro partner"
            " locale, che la consegnerà a te.",
            MailKind.IN_TRANSIT,
            id="it_to_come",
        ),
        pytest.param(
            "Je pakket 3SABCD1234567 is bezorgd bij onze lokale partner, die het bij"
            " je aflevert.",
            MailKind.IN_TRANSIT,
            id="nl_to_come",
        ),
        pytest.param(
            "La tua spedizione 123456789012 è stata consegnata al nostro partner"
            " Tabacchi Sole, dove puoi ritirarla fino al 10/12.",
            MailKind.READY_FOR_PICKUP,
            id="it_collect",
        ),
        pytest.param(
            "Je pakket 3SABCD1234567 is bezorgd bij onze partner Tabak Zon, waar je"
            " het tot 10-12 kunt ophalen.",
            MailKind.READY_FOR_PICKUP,
            id="nl_collect",
        ),
    ],
)
def test_after_a_hand_over_to_a_partner(
    text: str, kind: MailKind, tz: ZoneInfo
) -> None:
    """What the partner did next decides: delivered today, to come or to collect."""
    result = _parse(_message("Update", text, sent=_DEC_4), tz)
    assert result is not None
    assert result.kind is kind


def test_detect_kind_from_body() -> None:
    """Without a kind in the subject, the start of the body is read."""
    assert detect_kind(
        "Hello", "Hi Alex,\nGood news: your order has shipped and is on its way."
    ) == (MailKind.SHIPPED, "body")
    assert detect_kind("Update", "Olá Alex,\nA sua encomenda foi entregue hoje.") == (
        MailKind.DELIVERED,
        "body",
    )


@pytest.mark.parametrize(
    ("text", "lang", "kind"),
    [
        ("A sua encomenda saiu do nosso armazém.", "pt", MailKind.SHIPPED),
        ("Tu pedido ha salido de nuestro almacén.", "es", MailKind.SHIPPED),
        ("Ihr Paket wurde an DHL übergeben.", "de", MailKind.SHIPPED),
        ("Il tuo pacco è partito.", "it", MailKind.SHIPPED),
        (
            "Il tuo pacco è partito dal centro di smistamento.",
            "it",
            MailKind.IN_TRANSIT,
        ),
        (
            "A sua encomenda está a caminho. Se não estiver em casa, fica "
            "disponível para levantamento num ponto de recolha.",
            "pt",
            MailKind.SHIPPED,
        ),
        ("Import VAT is due on your parcel.", "en", MailKind.CUSTOMS),
        (
            "É necessário pagar o IVA de importação da sua encomenda.",
            "pt",
            MailKind.CUSTOMS,
        ),
        ("Debes pagar los aranceles de tu paquete.", "es", MailKind.CUSTOMS),
        ("Für Ihr Paket sind noch Zollgebühren offen.", "de", MailKind.CUSTOMS),
        ("Des droits de douane sont à payer pour votre colis.", "fr", MailKind.CUSTOMS),
        ("Devi pagare i dazi doganali per il tuo pacco.", "it", MailKind.CUSTOMS),
        ("Je moet nog invoerrechten betalen voor je pakket.", "nl", MailKind.CUSTOMS),
        ("Departed from the sorting centre in Lyon.", "en", MailKind.IN_TRANSIT),
        ("Your parcel has left the hub in Porto.", "en", MailKind.IN_TRANSIT),
        ("Your parcel has left the DHL Leipzig hub.", "en", MailKind.IN_TRANSIT),
        ("Departed Facility in Leipzig - Germany", "en", MailKind.IN_TRANSIT),
        ("Departed FedEx location MEMPHIS, TN", "en", MailKind.IN_TRANSIT),
        ("Your parcel has left the country of origin.", "en", MailKind.IN_TRANSIT),
        (
            "O seu envio saiu do centro de distribuição de Lisboa.",
            "pt",
            MailKind.IN_TRANSIT,
        ),
        ("A encomenda saiu do país de origem.", "pt", MailKind.IN_TRANSIT),
        (
            "Tu envío ha salido del centro de clasificación de Madrid.",
            "es",
            MailKind.IN_TRANSIT,
        ),
        ("Salida de la delegación de Valencia.", "es", MailKind.IN_TRANSIT),
        (
            "Die Sendung hat das GLS-Paketzentrum in Leipzig verlassen.",
            "de",
            MailKind.IN_TRANSIT,
        ),
        ("Die Sendung hat das Ursprungsland verlassen.", "de", MailKind.IN_TRANSIT),
        ("Das Paket verließ das Verteilzentrum Hamburg.", "de", MailKind.IN_TRANSIT),
        ("Votre colis a quitté le centre de tri de Lyon.", "fr", MailKind.IN_TRANSIT),
        ("Votre colis est parti du dépôt.", "fr", MailKind.IN_TRANSIT),
        (
            "Il pacco ha lasciato il centro di smistamento di Bologna.",
            "it",
            MailKind.IN_TRANSIT,
        ),
        ("Il pacco ha lasciato il paese d'origine.", "it", MailKind.IN_TRANSIT),
        (
            "Je pakket is vertrokken uit het sorteercentrum in Utrecht.",
            "nl",
            MailKind.IN_TRANSIT,
        ),
        (
            "Je pakket heeft het land van herkomst verlaten.",
            "nl",
            MailKind.IN_TRANSIT,
        ),
        (
            "Je pakket heeft het PostNL sorteercentrum in Utrecht verlaten.",
            "nl",
            MailKind.IN_TRANSIT,
        ),
        ("Het pakket verliet het distributiecentrum.", "nl", MailKind.IN_TRANSIT),
        ("Your order has left our warehouse.", "en", MailKind.SHIPPED),
        ("Your parcel has left the Amazon fulfilment centre.", "en", MailKind.SHIPPED),
        ("Your order has left our logistics centre.", "en", MailKind.SHIPPED),
        ("Ihre Bestellung hat unser Lager verlassen.", "de", MailKind.SHIPPED),
        ("Votre commande a quitté notre entrepôt.", "fr", MailKind.SHIPPED),
        ("Il tuo ordine ha lasciato il nostro magazzino.", "it", MailKind.SHIPPED),
        ("Je bestelling heeft ons magazijn verlaten.", "nl", MailKind.SHIPPED),
    ],
)
def test_departure_and_customs_from_body(text: str, lang: str, kind: MailKind) -> None:
    """Departures, duties to pay and pickup only if absent, in the body.

    Leaving a carrier's facility, a hub or the country of origin is in
    transit; leaving the shop's own warehouse is shipped.
    """
    assert detect_kind("Update", text, lang=lang) == (kind, "body")


@pytest.mark.parametrize(
    "subject",
    [
        "Shipment update",
        "Shipping update for your parcel",
        "Dispatch update",
        "Atualização do envio",
        "Actualización del envío",
        "Sendungsupdate",
        "Update zu Ihrer Sendung",
        "Mise à jour de votre colis",
        "Aggiornamento sulla spedizione",
        "Update over je zending",
    ],
)
def test_update_subject_gives_no_kind(subject: str) -> None:
    """Carriers send a "shipment update" at every step: it says no kind."""
    assert detect_kind(subject) == (None, "")


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("Your order has left our logistics hub.", "en"),
        ("Your order has left the fulfilment hub.", "en"),
        ("A encomenda saiu da plataforma logística.", "pt"),
        ("El pedido ha salido de la plataforma logística.", "es"),
        ("Das Paket hat unser Logistikzentrum verlassen.", "de"),
        ("Votre commande a quitté la plateforme logistique.", "fr"),
        ("L'ordine ha lasciato il centro logistico.", "it"),
        ("L'ordine ha lasciato il polo logistico.", "it"),
        ("Il pacco è uscito dalla piattaforma logistica.", "it"),
        ("Your order has departed from our facility.", "en"),
        ("Your parcel has departed the Amazon warehouse facility.", "en"),
    ],
)
def test_leaving_a_logistics_centre_is_not_in_transit(text: str, lang: str) -> None:
    """A shop's own logistics or fulfilment centre isn't a carrier's facility."""
    assert MailKind.IN_TRANSIT not in text_kinds("Update", text, lang=lang)


def test_order_with_a_dutch_condition() -> None:
    """Dutch "indien" (if) makes the shipping phrase a condition, not a kind."""
    assert detect_kind(
        "Bestelling 12345",
        "Bedankt voor je bestelling. Indien je pakket is verzonden, sturen we "
        "je een bericht.",
        lang="nl",
    ) == (MailKind.ORDER, "body")


@pytest.mark.parametrize(
    ("subject", "lang"),
    [
        ("Your parcel is on its way", "en"),
        ("A sua encomenda está a caminho", "pt"),
        ("Tu pedido está en camino", "es"),
        ("Ihr Paket ist unterwegs", "de"),
        ("Votre colis est en route", "fr"),
        ("Il tuo pacco è in viaggio", "it"),
        ("Je pakket is onderweg", "nl"),
    ],
)
def test_on_its_way_can_be_left_out(subject: str, lang: str) -> None:
    """On its way is SHIPPED, unless the caller treats it as unclear."""
    assert detect_kind(subject, lang=lang) == (MailKind.SHIPPED, "subject")
    assert detect_kind(subject, lang=lang, on_the_way=False) == (None, "")


def test_text_kinds_lists_every_kind() -> None:
    """The text backs both the picked kind and a less specific one."""
    text = "Il tuo pacco è partito dal centro di smistamento."
    assert detect_kind("Update", text, lang="it") == (MailKind.IN_TRANSIT, "body")
    assert text_kinds("Update", text, lang="it") == {
        MailKind.IN_TRANSIT,
        MailKind.SHIPPED,
    }


@pytest.mark.parametrize(
    ("subject", "text", "lang", "kind"),
    [
        (
            "Information zu deiner Sendung",
            "Dein Paket liegt zur Abholung bereit. Nach Ablauf der Lagerfrist "
            "geht das Paket an den Absender zurück.",
            "de",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "Information zu deiner Sendung",
            "Dein Paket liegt in der Packstation bereit. Holst du es nicht "
            "innerhalb von 7 Tagen ab, schicken wir es an den Absender zurück.",
            "de",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "Informatie over je pakket",
            "Je pakket ligt klaar bij het afhaalpunt. Je kunt het 7 dagen "
            "ophalen. Daarna gaat het pakket terug naar de afzender.",
            "nl",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "Informatie over je pakket",
            "Je pakket ligt klaar bij het afhaalpunt. Haal je het niet op vóór "
            "25 november, dan sturen we het terug naar de afzender.",
            "nl",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "Informatie over je pakket",
            "We hebben je gemist. We konden je pakket niet bezorgen. Je kunt "
            "het 7 dagen ophalen bij het afhaalpunt. Daarna gaat het pakket "
            "terug naar de afzender.",
            "nl",
            MailKind.ATTEMPTED,
        ),
    ],
    ids=["de-lagerfrist", "de-packstation", "nl-daarna", "nl-dan", "nl-gemist"],
)
def test_return_warning_in_a_pickup_notice(
    subject: str, text: str, lang: str, kind: MailKind
) -> None:
    """Sending the parcel back if nobody collects it is a warning, not a return."""
    assert detect_kind(subject, text, lang=lang) == (kind, "body")
    assert MailKind.RETURN not in text_kinds(subject, text, lang=lang)


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        (
            "Dein Paket lag 7 Tage zur Abholung bereit und wurde nicht abgeholt. "
            "Es geht jetzt an den Absender zurück.",
            "de",
        ),
        (
            "Dein Paket lag zur Abholung bereit. Nach Ablauf der Lagerfrist "
            "wurde es an den Absender zurückgeschickt.",
            "de",
        ),
        (
            "Je pakket lag klaar bij het afhaalpunt en is niet opgehaald. "
            "Daarom gaat het terug naar de afzender.",
            "nl",
        ),
        (
            "Je pakket lag klaar bij het afhaalpunt. Daarna hebben we het "
            "terug naar de afzender gestuurd.",
            "nl",
        ),
    ],
    ids=["de-jetzt", "de-past", "nl-daarom", "nl-past"],
)
def test_return_after_a_pickup_period_stays_a_return(text: str, lang: str) -> None:
    """A parcel that went back after its pickup period is a return."""
    subject = "Informatie over je pakket" if lang == "nl" else "Information"
    assert detect_kind(subject, text, lang=lang) == (MailKind.RETURN, "body")


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        pytest.param(
            "A sua encomenda vai chegar mais tarde do que o previsto.",
            "pt",
            id="pt-vai-chegar",
        ),
        pytest.param("Tu envío lleva retraso.", "es", id="es-lleva"),
        pytest.param(
            "Your parcel will arrive later than expected.", "en", id="en-will-arrive"
        ),
        pytest.param(
            "Die Zustellung deiner Sendung verzögert sich.", "de", id="de-sich"
        ),
        pytest.param("Je pakket loopt een dag vertraging op.", "nl", id="nl-dag"),
        pytest.param("Votre colis aura du retard.", "fr", id="fr-aura"),
        pytest.param(
            "Je pakket loopt een dag vertraging op wegens een storing in het "
            "distributiecentrum.",
            "nl",
            id="nl-facility",
        ),
        pytest.param("Je pakket loopt vertraging op door drukte.", "nl", id="nl-loopt"),
        pytest.param("La tua spedizione è in ritardo.", "it", id="it-ritardo"),
    ],
)
def test_delay_wordings(text: str, lang: str) -> None:
    """A delay notice reads as delayed under a neutral subject."""
    assert detect_kind("Update on your parcel", text, lang=lang) == (
        MailKind.DELAYED,
        "body",
    )


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        pytest.param(
            "A sua encomenda não vai chegar mais tarde do que o previsto.",
            "pt",
            id="pt-nao",
        ),
        pytest.param(
            "Your parcel won't arrive later than expected.", "en", id="en-wont"
        ),
        pytest.param(
            "If your parcel will arrive later than expected, we'll tell you.",
            "en",
            id="en-if",
        ),
        pytest.param("Je pakket heeft geen vertraging.", "nl", id="nl-geen"),
    ],
)
def test_delay_wordings_guarded(text: str, lang: str) -> None:
    """A negated or conditional delay wording is not a delay."""
    assert MailKind.DELAYED not in text_kinds("Update on your parcel", text, lang=lang)


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        pytest.param(
            "A sua encomenda já está no nosso centro de distribuição.",
            "pt",
            id="pt-centro",
        ),
        pytest.param(
            "Tu paquete ya está en nuestro centro de reparto.", "es", id="es-centro"
        ),
        pytest.param(
            "Deine Sendung ist in unserem Depot angekommen.", "de", id="de-depot"
        ),
        pytest.param("Votre colis est arrivé dans notre agence.", "fr", id="fr-agence"),
        pytest.param(
            "La tua spedizione è arrivata nella nostra filiale.",
            "it",
            id="it-filiale",
        ),
        pytest.param("Je pakket is aangekomen in ons depot.", "nl", id="nl-depot"),
        pytest.param(
            "Your parcel has arrived at our local depot.", "en", id="en-depot"
        ),
        pytest.param(
            "Tu envío ha llegado a la delegación de tu zona.",
            "es",
            id="es-delegacion",
        ),
    ],
)
def test_depot_arrivals(text: str, lang: str) -> None:
    """An arrival at a depot or hub is in transit."""
    assert detect_kind("Update on your parcel", text, lang=lang) == (
        MailKind.IN_TRANSIT,
        "body",
    )


def test_depot_arrival_guarded() -> None:
    """A depot arrival in a condition is not in transit."""
    text = "Sobald deine Sendung in unserem Depot angekommen ist, melden wir uns."
    assert not text_kinds("Update on your parcel", text, lang="de")


@pytest.mark.parametrize(
    ("subject", "text", "lang"),
    [
        ("Your parcel will be delivered tomorrow", "", "en"),
        ("Your parcel has not been delivered", "", "en"),
        ("Big sale this weekend", "Order now and get free shipping!", "en"),
        ("Update", "Once your parcel has been delivered, rate us.", "en"),
        ("Update", "Se a sua encomenda foi entregue, avalie-nos.", "pt"),
        (
            "Update",
            "Sobald die Sendung zugestellt wurde, erhalten Sie eine E-Mail.",
            "de",
        ),
        ("Update", "U hoeft geen invoerrechten te betalen.", "nl"),
        ("Update", "Mogelijk moet je invoerrechten betalen.", "nl"),
        (
            "Update",
            "Als er invoerrechten betaald moeten worden, ontvang je een e-mail.",
            "nl",
        ),
        ("Update", "Als je pakket is bezorgd, laat ons dan een review achter.", "nl"),
        (
            "Update",
            "Indien je pakket is verzonden, sturen we je een bericht.",
            "nl",
        ),
        ("Update", "Your parcel has not yet left the hub.", "en"),
        ("Update", "We will tell you once it has left the sorting centre.", "en"),
        ("Update", "Your parcel was left at the depot.", "en"),
        ("Update", "A encomenda ainda não saiu do centro de distribuição.", "pt"),
        (
            "Update",
            "Tu pedido todavía no ha salido del centro de clasificación.",
            "es",
        ),
        ("Update", "Die Sendung hat das Paketzentrum noch nicht verlassen.", "de"),
        ("Update", "Votre colis n'a pas encore quitté le centre de tri.", "fr"),
        (
            "Update",
            "Il pacco non ha ancora lasciato il centro di smistamento.",
            "it",
        ),
        ("Update", "Het pakket heeft het sorteercentrum nog niet verlaten.", "nl"),
    ],
)
def test_detect_kind_guards(subject: str, text: str, lang: str) -> None:
    """Negated, future and conditional phrases are not a kind."""
    assert detect_kind(subject, text, lang=lang) == (None, "")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Order #1001", ["#1001"]),
        ("Order number: 112-1234567-1234567", ["112-1234567-1234567"]),
        ("Order No. 4711", ["4711"]),
        ("Order ID: AB-12345", ["AB-12345"]),
        ("Pedido n.º 123456", ["123456"]),
        ("Encomenda nº 1042", ["1042"]),
        ("Número de pedido: 98765", ["98765"]),
        ("Número da encomenda: PT-20261117", ["PT-20261117"]),
        ("Bestellnummer: 4711-0815", ["4711-0815"]),
        ("Bestellung Nr. 12345", ["12345"]),
        ("N° de commande : 123456789", ["123456789"]),
        ("Commande n° 778899", ["778899"]),
        ("Numero d'ordine: 3001234", ["3001234"]),
        ("Ordine n. 445566", ["445566"]),
        ("Bestelnummer: 2026-555", ["2026-555"]),
        ("Bestelling #9001", ["#9001"]),
        ("order #1001 and order #1002, plus Order #1001", ["#1001", "#1002"]),
        ("Order date: 17/11/2026", []),
        ("Order now and save 20%", []),
        ("Order total: 49.99", []),
        ("Bestellnummer 2026-11-17", []),
    ],
)
def test_find_order_numbers(text: str, expected: list[str]) -> None:
    """Order numbers after localised labels; dates and prices are skipped."""
    assert find_order_numbers(text) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("No-Reply | Example Shop", "Example Shop"),
        ("Example Shop Notifications", "Example Shop"),
        ("Customer Service - Example Store", "Example Store"),
        ("Não responder - Loja Exemplo", "Loja Exemplo"),
        ("Equipa Loja Exemplo", "Loja Exemplo"),
        ("Beispiel Shop (Versand)", "Beispiel Shop"),
        ('"Loja Exemplo"', "Loja Exemplo"),
        ("Example Shop <orders@example.com>", "Example Shop"),
        ("orders@example.com", None),
        ("no-reply", None),
        ("1234", None),
        ("", None),
    ],
)
def test_clean_sender_name(name: str, expected: str | None) -> None:
    """Noise words and addresses are dropped from display names."""
    assert clean_sender_name(name) == expected


# WooCommerce's "completed order" e-mail: its subject, first sentence and
# order line in our languages (#39).
COMPLETED = [
    (
        "A sua encomenda em Loja Exemplo está concluída",
        "A sua encomenda foi processada.",
        "[Encomenda #4521] (10 de Dezembro de 2026)",
    ),
    (
        "Tu pedido en Tienda Ejemplo ya está completo",
        "Hemos terminado de procesar tu pedido.",
        "[Pedido #4521] (10 de diciembre de 2026)",
    ),
    (
        "Your order from Example Store is complete!",
        "We have finished processing your order.",
        "[Order #4521] (December 10, 2026)",
    ),
    (
        "Deine Bestellung bei Beispiel Shop ist nun abgeschlossen",
        "wir haben deine Bestellung abgeschlossen.",
        "[Bestellung Nr. 4521] (10. Dezember 2026)",
    ),
    (
        "Votre commande sur Boutique Exemple est maintenant terminée",
        "Nous avons terminé de traiter votre commande.",
        "[Commande n°4521] (10 décembre 2026)",
    ),
    (
        "Il tuo ordine su Negozio Esempio è stato completato",
        "Abbiamo terminato l\u2019elaborazione dell\u2019ordine.",
        "[Ordine #4521] (10 dicembre 2026)",
    ),
    (
        "Je bestelling bij Winkel Voorbeeld is nu afgerond",
        "We zijn klaar met het verwerken van je bestelling.",
        "[Bestelling #4521] (10 december 2026)",
    ),
]


@pytest.mark.parametrize(
    ("subject", "sentence", "order_line"),
    COMPLETED,
    ids=["pt", "es", "en", "de", "fr", "it", "nl"],
)
@pytest.mark.parametrize("tracked", [False, True], ids=["no-number", "tracked"])
def test_a_completed_order_is_shipped_never_delivered(
    tz: ZoneInfo, subject: str, sentence: str, order_line: str, tracked: bool
) -> None:
    """A shop's "your order is complete" names its order and reads as
    shipped, never delivered. Without a tracking block, it isn't sure enough
    to apply alone: the engine applies it to an order it knows (#39)."""
    tracking = "\nCTT RR123456785PT 10/12/2026\n" if tracked else "\n"
    result = _parse(
        _message(
            subject,
            f"Olá Alex,\n{sentence}{tracking}{order_line}\nT-shirt Exemplo 1 19,90 €\n",
        ),
        tz,
    )
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert "order_completed" in result.notes
    assert [number.lstrip("#") for number in result.order_numbers] == ["4521"]
    assert all(shipment.kind is not MailKind.DELIVERED for shipment in result.shipments)
    if tracked:
        [shipment] = result.shipments
        assert shipment.tracking_number == "RR123456785PT"
        assert result.confidence >= CONFIDENCE_APPLY
    else:
        assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    "subject",
    [
        "Your Glovo order 8H3K2 has been delivered",
        "O seu pedido 8H3K2 foi entregue",
        "Your Uber Eats order 4F2A9 is on its way",
        "Your ticket order TK2026A is confirmed",
    ],
    ids=["glovo-en", "glovo-pt", "uber-eats", "tickets"],
)
def test_a_short_bare_order_name_is_no_parcel(tz: ZoneInfo, subject: str) -> None:
    """From a sender without a reader of its own, a bare order name in the
    subject is an order only with 8 characters and 4 digits or more: a meal
    or a ticket order is no parcel (#39 round 2)."""
    result = _parse(_message(subject, "Hi Alex,\nThanks for your order.\n"), tz)
    assert result is None or not result.order_numbers


@pytest.mark.parametrize(
    ("subject", "order"),
    [
        (
            "Your order EX104063771596259001 has been successfully delivered",
            "EX104063771596259001",
        ),
        ("Your LEGO order T0028841177 is on its way", "T0028841177"),
        ("Tu pedido 41207719 ya está en camino", "41207719"),
        ("Tu pedido GSHN4X7Q1203 ha sido cancelado", "GSHN4X7Q1203"),
    ],
    ids=["spool-shop", "lego", "eight-digits", "letters-and-digits"],
)
def test_a_long_bare_order_name_is_the_order(
    tz: ZoneInfo, subject: str, order: str
) -> None:
    """A long bare order name with digits is the e-mail's order (#39 round 2)."""
    result = _parse(_message(subject, "Hi Alex,\nThanks for your order.\n"), tz)
    assert result is not None
    assert result.order_numbers == (order,)


@pytest.mark.parametrize(
    ("subject", "heading"),
    [
        (COMPLETED[0][0], "Obrigado por comprar na nossa loja"),
        (COMPLETED[1][0], "Gracias por tu compra"),
        (COMPLETED[2][0], "Thanks for shopping with us"),
        (COMPLETED[3][0], "Danke für deinen Einkauf"),
        (COMPLETED[4][0], "Merci pour vos achats"),
        (COMPLETED[5][0], "Grazie per il tuo acquisto"),
        (COMPLETED[6][0], "Bedankt voor je aankoop"),
    ],
    ids=["pt", "es", "en", "de", "fr", "it", "nl"],
)
def test_a_completed_order_s_thanks_is_no_order_confirmation(
    tz: ZoneInfo, subject: str, heading: str
) -> None:
    """WooCommerce's "completed" e-mail opens by thanking for the purchase,
    as an order confirmation does: its subject still reads it as shipped
    (#39 round 1)."""
    result = _parse(
        _message(
            subject,
            f"{heading}\nHola Alex,\n[Pedido #4521] (10 de diciembre de 2026)\n"
            "SEUR 07123456789012 10/12/2026\n",
        ),
        tz,
    )
    assert result is not None
    assert result.kind is MailKind.SHIPPED
    assert "order_completed" in result.notes


@pytest.mark.parametrize(
    ("subject", "text", "complete"),
    [
        ("[Loja Exemplo] A sua encomenda em Loja Exemplo está concluída", "", True),
        ("A sua encomenda no Mercado Exemplo está concluída", "", True),
        ("A sua encomenda não está concluída", "", False),
        ("A sua encomenda ainda não está concluída", "", False),
        ("A sua encomenda quase está concluída", "", False),
        ("Tu pedido todavía no está completo", "", False),
        ("Tu pedido no está completo", "", False),
        ("Il tuo ordine non è stato completato", "", False),
        ("Pedido #4521", "Olá Alex,\nA sua encomenda ainda não está concluída.", False),
        (
            "Encomenda #4521",
            "Olá Alex,\nConcluímos o processamento da sua encomenda.",
            True,
        ),
        ("Pedido #4521", "Hola Alex:\nHemos terminado de procesar tu pedido.", True),
        (
            "Order #4521",
            "Thanks for shopping with us\nHi Alex,\nWe have finished processing your order.",
            True,
        ),
        (
            "Bestellung #4521",
            "Hallo Alex,\nWir haben deine Bestellung abgeschlossen.",
            True,
        ),
        (
            "Commande n° 4521",
            "Bonjour Alex,\nNous avons terminé de traiter votre commande.",
            True,
        ),
        (
            "Ordine #4521",
            "Ciao Alex,\nAbbiamo terminato l\u2019elaborazione del tuo ordine.",
            True,
        ),
        ("Bestelling #4521", "Hoi Alex,\nWe hebben je bestelling afgerond.", True),
        ("Your order #4521 is complete?", "", False),
        ("Your refund for order #4521 is complete", "", False),
        (
            "Order #4521",
            "Hi Alex,\nWe'll e-mail you once your order is complete.",
            False,
        ),
        (
            "Order #4521",
            "Hi Alex,\nWhen your order is complete, we'll send its tracking number.",
            False,
        ),
        ("Order #4521", "Hi Alex,\nThe return of your order #4521 is complete.", False),
        ("A sua encomenda está quase concluída", "", False),
        (
            "Encomenda #4521",
            "Olá Alex,\nAvisamos assim que a sua encomenda está concluída.",
            False,
        ),
        ("¿Tu pedido ya está completo?", "", False),
        (
            "Pedido #4521",
            "Hola Alex:\nTe avisaremos cuando tu pedido esté completo.",
            False,
        ),
        ("Deine Bestellung ist noch nicht abgeschlossen", "", False),
        (
            "Bestellung #4521",
            "Hallo Alex,\nSobald deine Bestellung abgeschlossen ist, erhältst du eine E-Mail.",
            False,
        ),
        ("Votre commande n'est pas encore terminée", "", False),
        (
            "Commande n° 4521",
            "Bonjour Alex,\nDès que votre commande est terminée, vous recevrez un e-mail.",
            False,
        ),
        ("Il tuo ordine è quasi completo", "", False),
        (
            "Ordine #4521",
            "Ciao Alex,\nQuando il tuo ordine è stato completato, riceverai un'e-mail.",
            False,
        ),
        ("Je bestelling is nog niet afgerond", "", False),
        (
            "Bestelling #4521",
            "Hoi Alex,\nZodra je bestelling is afgerond, ontvang je een e-mail.",
            False,
        ),
    ],
)
def test_order_complete_only_as_the_e_mails_own_news(
    subject: str, text: str, complete: bool
) -> None:
    """ "Your order is complete" counts only as a whole statement of the
    subject or the body's first statement: never after "once", "when" and
    their translations, negated, "almost", in a question, or about a refund
    or a return (#39 round 1)."""
    assert order_completed(subject, text) is complete


@pytest.mark.parametrize(
    ("subject", "kind"),
    [
        ("Your order #4521 has been received", MailKind.ORDER),
        ("Your order #4521 has been cancelled", MailKind.CANCELLED),
        ("Your order #4521 is out for delivery", MailKind.OUT_FOR_DELIVERY),
        ("Your order #4521 is ready for pickup", MailKind.READY_FOR_PICKUP),
        ("Your order #4521 has been delivered", MailKind.DELIVERED),
    ],
)
def test_order_complete_never_over_another_kind(
    tz: ZoneInfo, subject: str, kind: MailKind
) -> None:
    """An e-mail whose own news is another kind keeps it, also when its body
    says the order is complete (#39 round 1)."""
    result = _parse(
        _message(subject, "Hi Alex,\nYour order is complete.\nOrder #4521\n"), tz
    )
    assert result is not None
    assert result.kind is kind
    assert "order_completed" not in result.notes


@pytest.mark.parametrize(
    ("subject", "sentence", "kind"),
    [
        (
            "[Loja Exemplo] A sua encomenda foi enviada",
            "A sua encomenda com a referência KHWLILZLL foi enviada.",
            MailKind.SHIPPED,
        ),
        (
            "[Loja Exemplo] Encomenda cancelada",
            "A sua encomenda com a referência KHWLILZLL da Loja Exemplo foi cancelada.",
            MailKind.CANCELLED,
        ),
        (
            "[Tienda Ejemplo] Tu pedido ha sido enviado",
            "Tu pedido con la referencia KHWLILZLL ha sido enviado.",
            MailKind.SHIPPED,
        ),
        (
            "[Example Store] Package in transit",
            "Your order with the reference KHWLILZLL is currently in transit.",
            MailKind.IN_TRANSIT,
        ),
    ],
    ids=["pt-shipped", "pt-cancelled", "es-shipped", "en-in-transit"],
)
def test_a_prestashop_reference_is_the_order(
    tz: ZoneInfo, subject: str, sentence: str, kind: MailKind
) -> None:
    """PrestaShop's nine capital letters after "reference" are the order,
    also without a tracking number (#39)."""
    result = _parse(_message(subject, f"Olá Alex Exemplo,\n{sentence}\n"), tz)
    assert result is not None
    assert result.kind is kind
    assert result.order_numbers == ("KHWLILZLL",)
    assert all(shipment.tracking_number is None for shipment in result.shipments)


@pytest.mark.parametrize(
    "text",
    [
        "Referência: 123 456 789",
        "Reference: ABCDEFGH",
        "Referência Produto Preço unitário",
        "the reference KHWLILZLLX here",
        "Referência ENCOMENDA",
        "Referencia PRODUCTOS",
        "Référence LIVRAISON",
        "Referenz LIEFERUNG",
        "Referência ABRASIVOS\nDiscos abrasivos para madeira",
    ],
    ids=[
        "multibanco",
        "eight-letters",
        "table-header",
        "ten-letters",
        "pt-word",
        "es-word",
        "fr-word",
        "de-word",
        "written-small",
    ],
)
def test_a_reference_is_nine_capital_letters(text: str) -> None:
    """Only nine capital letters after "reference" are PrestaShop's order."""
    assert find_order_numbers(text) == []
