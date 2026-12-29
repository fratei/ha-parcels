"""Tests for the SEUR, Correos Express, MRW, NACEX and Paack e-mail parsers."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from custom_components.parcels.ai.prompt import link_entries
from custom_components.parcels.const import MailKind
from custom_components.parcels.models import merchant_display
from custom_components.parcels.parsers import senders
from custom_components.parcels.parsers.base import (
    Link,
    MailMessage,
    ParseResult,
    SenderVerdict,
)
from custom_components.parcels.parsers.carriers import parse_carrier

from .test_carriers_common import (
    LISBON,
    Case,
    Loader,
    VerdictFor,
    _message,
    check_case,
    check_negative,
    eta,
)

CASES = (
    Case(
        "seur_predict_es",
        "seur",
        MailKind.OUT_FOR_DELIVERY,
        "0628174539",
        eta=eta("2026-11-17", "10:00", "14:00"),
        merchant="PcComponentes",
    ),
    Case(
        "seur_pickup_ready_es",
        "seur",
        MailKind.READY_FOR_PICKUP,
        "0628174547",
        eta=eta("2026-11-17", until="2026-11-27"),
        pickup_point="Punto Pickup Papelería Ejemplo, Calle Ejemplo 1, 28001 Madrid",
        pickup_code="482177",
        merchant="Druni",
    ),
    Case(
        "seur_delivered_pt",
        "seur",
        MailKind.DELIVERED,
        "0628174555",
        event="2026-11-17 12:47",
    ),
    Case(
        "correos_express_in_delivery_es",
        "correos_express",
        MailKind.OUT_FOR_DELIVERY,
        "3230004517823964",
        eta=eta("2026-11-17", "09:00", "14:00"),
        merchant="El Corte Inglés",
    ),
    Case(
        "correos_express_delivered_pt",
        "correos_express",
        MailKind.DELIVERED,
        "3230004517823972",
        event="2026-11-17 15:20",
    ),
    Case(
        "mrw_in_delivery_es",
        "mrw",
        MailKind.OUT_FOR_DELIVERY,
        "026500438217",
        eta=eta("2026-11-17", "09:00", "14:00"),
        merchant="MediaMarkt",
    ),
    Case(
        "mrw_delivered_pt",
        "mrw",
        MailKind.DELIVERED,
        "072100517364",
        event="2026-11-17 09:41",
    ),
    Case(
        "nacex_in_delivery_es",
        "nacex",
        MailKind.OUT_FOR_DELIVERY,
        "2834/71520946",
        eta=eta("2026-11-17", "15:00", "19:00"),
        merchant="Mango",
    ),
    Case(
        "nacex_shop_pt",
        "nacex",
        MailKind.READY_FOR_PICKUP,
        "2834/71520953",
        eta=eta("2026-11-17", until="2026-12-01"),
        pickup_point="NACEX.shop Papelaria Exemplo, Rua Exemplo 1, 4000-001 Porto",
        pickup_code="739214",
        merchant="Primark",
    ),
    # The text has no number: it comes from the tracking link.
    Case(
        "paack_today_es",
        "paack",
        MailKind.OUT_FOR_DELIVERY,
        "PK7311804926",
        eta=eta("2026-11-17", "14:00", "16:00"),
        merchant="Zara",
        notes=("number_from_link",),
    ),
    Case(
        "paack_delivered_pt",
        "paack",
        MailKind.DELIVERED,
        "PK7311805018",
        event="2026-11-17 15:12",
        merchant="Zara",
    ),
    # Paack's order ID, in the footer and the links, kept as written.
    Case(
        "paack_on_the_way_pt",
        "paack",
        MailKind.IN_TRANSIT,
        "Wx4Hn8Tz3_1",
        eta=eta("2026-11-25", "09:00", "13:00"),
        merchant="Casa Exemplo",
    ),
    # Sent on the delivery day; the shop is under an "Encomenda de" label.
    Case(
        "paack_out_for_delivery_pt",
        "paack",
        MailKind.OUT_FOR_DELIVERY,
        "Rb5Lq2Vm7_1",
        eta=eta("2026-11-25", "10:00", "12:00"),
        merchant="Amazon",
    ),
)
NEGATIVE = (
    "seur_marketing_es",
    "correos_express_marketing_es",
    "mrw_service_notice_es",
    "mrw_marketing_pt",
    "nacex_marketing_es",
    "paack_survey_es",
)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_parses_email(case: Case, load_eml: Loader, verdict_for: VerdictFor) -> None:
    """Each e-mail gives its kind, number, dates, pickup data and merchant."""
    check_case(case, load_eml, verdict_for)


@pytest.mark.parametrize("name", NEGATIVE)
def test_ignores_email_without_parcel_news(
    name: str, load_eml: Loader, verdict_for: VerdictFor
) -> None:
    """Promotions, surveys and service notices give no result."""
    check_negative(name, load_eml, verdict_for)


# --- Paack's order IDs ----------------------------------------------------------

PAACK = SenderVerdict(domain="paack.co", authenticated=True, known=True)
# A made-up order ID: nine letters and digits in mixed case, "_" and the
# package number.
PAACK_ID = "Wx4Hn8Tz3_1"
PREFERENCES_LINK = (
    "https://paack.co/shipments/preferences?email=alex%40example.com"
    f"&phone=%2B351910000000&postal_code=4099-321&tracking_number={PAACK_ID}"
)
SLOT_LINK = "https://paack.co/shipments/timeslot/direct/k7Qm2ZpX9vRt4LwN8sYb3HcF"
# Paack's window sentence and footer label in each of its languages.
PAACK_FOOTERS = {
    "en": "Will be delivered on 25 November between 09:00 and 13:00.\n\n"
    "Order number: {id}\n",
    "pt": "Será entregue em 25 de novembro entre as 09:00 e as 13:00.\n\n"
    "Número de pedido: {id}\n",
    "es": "Será entregado el 25 de noviembre entre las 09:00 y las 13:00.\n\n"
    "Número de pedido: {id}\n",
    "fr": "Sera livré le 25 novembre entre 09:00 et 13:00.\n\n"
    "Numéro de commande : {id}\n",
    "it": "Sarà consegnato il 25 novembre tra le 09:00 e le 13:00.\n\n"
    "Numero d'ordine: {id}\n",
}


def _paack(text: str, *links: str, subject: str = "Paack") -> ParseResult | None:
    """Parse a Paack e-mail with ``text`` as its body and ``links``."""
    message = MailMessage(
        message_id="<20261117093000.ef56@mail.example.com>",
        provider_id="test",
        provider="google",
        mailbox="alex@example.com",
        sender="no-reply@paack.co",
        sender_name="Paack",
        subject=subject,
        date=datetime(2026, 11, 17, 9, 30, tzinfo=UTC),
        text=text,
        links=tuple(Link(url) for url in links),
    )
    return parse_carrier(message, PAACK, LISBON, "paack")


@pytest.mark.parametrize("language", PAACK_FOOTERS)
def test_paack_reads_order_id_in_footer(language: str) -> None:
    """The ID after the footer's label is the number, as written.

    Its first part isn't an order number of the shop: orders are keyed
    without case, and the ID's case matters.
    """
    result = _paack(PAACK_FOOTERS[language].format(id=PAACK_ID))
    assert result is not None
    [shipment] = result.shipments
    assert (shipment.carrier, shipment.tracking_number) == ("paack", PAACK_ID)
    assert shipment.eta == eta("2026-11-25", "09:00", "13:00")
    assert result.order_numbers == shipment.order_numbers == ()


@pytest.mark.parametrize(
    "label",
    ["Código Paack: ", "Número de seguimento: ", "Tracking number: "],
)
def test_paack_label_reads_whole_order_id(label: str) -> None:
    """A tracking label gives the whole ID, not its first part uppercased."""
    result = _paack(f"Será entregue em breve.\n\n{label}{PAACK_ID}\n")
    assert result is not None
    assert [s.tracking_number for s in result.shipments] == [PAACK_ID]


@pytest.mark.parametrize(
    "text",
    [
        "We missed you.\n\nOrder number: {id}\n",
        "Não o encontrámos.\n\nNúmero de pedido: {id}\n",
        "No te hemos encontrado.\n\nNúmero de pedido: {id}\n",
        "Nous ne vous avons pas vu.\n\nNuméro de commande : {id}\n",
        "Non ti abbiamo trovato.\n\nNumero d'ordine: {id}\n",
    ],
)
def test_paack_missed_delivery(text: str) -> None:
    """Paack's "we missed you" notices are failed delivery attempts."""
    result = _paack(text.format(id=PAACK_ID))
    assert result is not None
    assert result.kind is MailKind.ATTEMPTED
    assert result.notes == ()


def test_paack_reads_order_id_from_preferences_link() -> None:
    """The preferences link gives the ID when the text has none."""
    result = _paack("Será entregue em breve.\n", PREFERENCES_LINK)
    assert result is not None
    assert [s.tracking_number for s in result.shipments] == [PAACK_ID]
    assert result.notes == ("number_from_link",)


def test_paack_slot_link_gives_no_number() -> None:
    """The opaque token of a slot link isn't a number."""
    result = _paack("Será entregue em breve.\n", SLOT_LINK)
    assert result is None or not any(s.tracking_number for s in result.shipments)


def test_paack_keeps_no_postcode_email_or_phone(load_eml: Loader) -> None:
    """Paack's links also carry the postcode, the e-mail address, the phone
    and opaque tokens: only the order ID is read, for the parcel and for the
    model.
    """
    message = load_eml("carriers/paack_on_the_way_pt.eml")
    result = parse_carrier(message, PAACK, LISBON, "paack")
    assert result is not None
    assert link_entries(link.url for link in message.links) == [
        ("paack.co", ("Wx4Hn8Tz3_1",))
    ]
    text = repr(result)
    for private in ("4099", "postal", "alex%40", "351910000000", "k7Qm2Z", "0f6b2c1e"):
        assert private not in text


@pytest.mark.parametrize(
    ("text", "merchant"),
    [
        ("Encomenda de\nAmazon\n", "Amazon"),
        ("Encomenda de: Amazon\n", "Amazon"),
        ("Order from\nCasa Exemplo\n", "Casa Exemplo"),
        ("Pedido de:\nCasa Exemplo\n", "Casa Exemplo"),
        # The shop on the label's line, in Paack's languages.
        ("Pedido de Casa Exemplo\n", "Casa Exemplo"),
        ("Commande auprès de\nCasa Exemplo\n", "Casa Exemplo"),
        ("Commande auprès de Casa Exemplo\n", "Casa Exemplo"),
        ("Ordine di Casa Exemplo\n", "Casa Exemplo"),
        ("Order from Casa Exemplo\n", "Casa Exemplo"),
        # A sentence that starts like the label isn't a label.
        ("Order from Monday to Friday.\n", None),
        ("Pedido de devolução em curso.\n", None),
    ],
)
def test_paack_reads_shop_label(text: str, merchant: str | None) -> None:
    """Paack names the shop under an "Order from" label."""
    result = _paack(
        f"Será entregue em breve.\n\n{text}\nNúmero de pedido: {PAACK_ID}\n"
    )
    assert result is not None
    assert result.merchant == merchant


@pytest.mark.parametrize(
    ("sender", "line", "shop"),
    [
        (
            "notificaciones@correosexpress.com",
            "De: TIENDA EJEMPLO S.L.",
            "TIENDA EJEMPLO",
        ),
        (
            "notificacoes@correosexpress.pt",
            "Remetente: LOJA EXEMPLO, LDA",
            "LOJA EXEMPLO",
        ),
        (
            "notificaciones@correosexpress.com",
            "De: AMAZON EU SARL SUCURSAL EN ESPAÑA",
            "Amazon",
        ),
    ],
    ids=["es-de", "pt-remetente", "amazon"],
)
def test_correos_express_names_the_sender(sender: str, line: str, shop: str) -> None:
    """Correos Express names the shop on its sender line, without the legal
    form, and its Portuguese domain is the carrier's, never a shop (#42)."""
    message = _message(
        "Hola,\nTu envío 3230009955071001 está en reparto y lo recibirás hoy, "
        f"entre las 10:00 y las 14:00.\n{line}\nReferencia: 4521\n",
        "Tu envío está en reparto",
        sender=sender,
        sender_name="Correos Express",
    )
    domain = sender.rpartition("@")[2]
    assert senders.lookup(domain) is not None
    verdict = SenderVerdict(domain=domain, authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "correos_express")
    assert result is not None
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert merchant_display(result.merchant) == shop


def test_seur_pickup_shop_says_where_and_until_when() -> None:
    """SEUR's notice that a parcel waits at a Pickup shop is ready for
    pickup, with the shop, its address and the last day (#50)."""
    message = _message(
        "Hola Alex,\nTu envío 07123456789012 de Tienda Ejemplo ya está disponible en "
        "la tienda Pickup Estanco Sol, Calle Ejemplo 1, 28001 Madrid. Tienes hasta el "
        "24/11/2026 para recogerlo.\n",
        "Tu envío está disponible en un Pickup",
        sender="notificaciones@seur.com",
        sender_name="SEUR",
    )
    verdict = SenderVerdict(domain="seur.com", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "seur")
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP
    [shipment] = result.shipments
    assert shipment.eta is not None
    assert (shipment.tracking_number, shipment.pickup_point, shipment.eta.end) == (
        "07123456789012",
        "Pickup Estanco Sol, Calle Ejemplo 1, 28001 Madrid",
        date(2026, 11, 24),
    )


_SEUR_NUMBER_AND_DAY = (
    "Envío 07123456789012. Tienes hasta el 24/11/2026 para recogerlo.\n"
)


@pytest.mark.parametrize(
    ("line", "tail"),
    [
        ("Tu envío ya está disponible en la tienda Pickup:", _SEUR_NUMBER_AND_DAY),
        ("O seu envio já está disponível na loja Pickup:", _SEUR_NUMBER_AND_DAY),
        # Only a tracking number, or only a last day to collect, far below.
        ("Tu envío ya está disponible en la tienda Pickup:", "Envío 07123456789012.\n"),
        (
            "Tu envío ya está disponible en la tienda Pickup:",
            "Horario: de lunes a viernes de 9:00 a 14:00 y de 17:00 a 20:30, sábados "
            "de 10:00 a 14:00, domingos y festivos cerrado. Consulta las condiciones "
            "en nuestra web.\nTienes hasta el 24/11/2026 para recogerlo.\n",
        ),
    ],
    ids=["es", "pt", "number", "last-day"],
)
def test_seur_pickup_shop_named_on_the_next_line(line: str, tail: str) -> None:
    """SEUR's notice may name the Pickup shop on the next line, its address
    on the one after: the shop's name is the point, not "Pickup", when the
    notice gives a tracking number or a last day to collect (#53)."""
    message = _message(
        f"Hola Alex,\n{line}\nEstanco Sol\nCalle Ejemplo 1\n28001 Madrid\n{tail}",
        "Tu envío está disponible en un Pickup",
        sender="notificaciones@seur.com",
        sender_name="SEUR",
    )
    verdict = SenderVerdict(domain="seur.com", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "seur")
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP
    [shipment] = result.shipments
    assert shipment.pickup_point == "Estanco Sol"


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        (
            "Más de 3.000 puntos: tu próximo envío, disponible en la tienda Pickup "
            "que elijas. ¡Descúbrelas!",
            None,
        ),
        ("Tu envío, disponible en la tienda Pickup.", None),
        (
            "Tu envío 07123456789012 ha sido entregado hoy a las 10:12.\n"
            "Servicio disponible en la tienda Pickup más cercana.",
            MailKind.DELIVERED,
        ),
        (
            "Tu envío ya está disponible en la tienda Pickup.\n"
            "Tienes hasta el 24/11/2026 para recogerlo.",
            MailKind.READY_FOR_PICKUP,
        ),
    ],
    ids=["advert", "no-point", "footer", "last-day"],
)
def test_seur_pickup_needs_a_point_a_number_or_a_last_day(
    text: str, kind: MailKind | None
) -> None:
    """SEUR's "disponible en la tienda Pickup" is a pickup only with the
    point's name after it, a number in its sentence or a last day; an
    advert's "que elijas" and a footer's "más cercana" never are (#50)."""
    message = _message(
        f"Hola Alex,\n{text}\n",
        "SEUR",
        sender="notificaciones@seur.com",
        sender_name="SEUR",
    )
    verdict = SenderVerdict(domain="seur.com", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "seur")
    assert (result.kind if result else None) in (
        (kind,) if kind else (None, MailKind.NOT_PARCEL, MailKind.UNKNOWN)
    )


@pytest.mark.parametrize(
    ("lines", "shop"),
    [
        ("De:\nCALLE EJEMPLO 1\n28001 MADRID", None),
        ("De: Alex Exemplo <alex@example.com>", None),
        ("De: CALLE EJEMPLO 1, 28001 MADRID", None),
        ("Remitente:\nCALLE EJEMPLO 1\n28001 MADRID", None),
        (
            "Remitente: TIENDA EJEMPLO S.L.\nCALLE INDUSTRIA 5\n28001 MADRID",
            "TIENDA EJEMPLO",
        ),
        ("Remitente: Tienda Ejemplo <ventas@tienda-ejemplo.example>", "Tienda Ejemplo"),
    ],
    ids=[
        "empty-de",
        "forwarded-de",
        "street-de",
        "street-remitente",
        "remitente-address-after",
        "remitente-shop-address",
    ],
)
def test_correos_express_sender_is_only_a_shop(lines: str, shop: str | None) -> None:
    """The sender line names a shop only: never an e-mail address, a street,
    nor the lines after an empty "De:" (#42 round 1)."""
    message = _message(
        "Hola,\nTu envío 3230009955071001 está en reparto y lo recibirás hoy.\n"
        f"{lines}\n",
        "Tu envío está en reparto",
        sender="notificaciones@correosexpress.com",
        sender_name="Correos Express",
    )
    verdict = SenderVerdict(domain="correosexpress.com", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "correos_express")
    assert result is not None
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert merchant_display(result.merchant) == shop
