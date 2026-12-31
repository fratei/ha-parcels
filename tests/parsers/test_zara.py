"""Tests for the Zara parser (#56).

Zara sends one template for an order's news. Its own wording, in Portuguese
and English, is certain and applied by itself; anything else waits for the
local AI or the user, as before, and its adverts do nothing.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, date, datetime

import pytest

from custom_components.parcels.const import CONFIDENCE_APPLY, MailKind
from custom_components.parcels.convert import is_confident
from custom_components.parcels.parsers import is_refund, parse_message
from custom_components.parcels.parsers.base import (
    Eta,
    MailMessage,
    ParseResult,
    SenderVerdict,
)
from custom_components.parcels.parsers.zara import NOTE_ALL_READ

from .test_carriers_common import LISBON

ORDER = "50000000001"
SENT = datetime(2026, 12, 29, 10, 4, tzinfo=UTC)
HOME = "Envio normal ao domicílio"
RANGE = (
    "Receberá o seu envio:\nquarta-feira 30 de dezembro - segunda-feira 4 de janeiro"
)


def _zara(subject: str, text: str) -> ParseResult:
    """Parse an authenticated e-mail from Zara."""
    message = MailMessage(
        message_id="<20261229100400.za10@mail.example.com>",
        provider_id="test",
        provider="google",
        mailbox="alex@example.com",
        sender="noreply@zara.com",
        sender_name="ZARA",
        subject=subject,
        date=SENT,
        text=text,
    )
    verdict = SenderVerdict(
        domain="zara.com", authenticated=True, known=True, method="dmarc"
    )
    return parse_message(message, verdict, LISBON)


def _template(
    heading: str,
    number: str = f"ENCOMENDA N.º {ORDER}",
    more: str = "",
    method: str = HOME,
) -> str:
    """Return Zara's template: its heading, the order's number, the steps, the
    delivery method and the items' sizes and prices."""
    return (
        f"{heading}\n{number}\nCOMPRADO\nENVIADO\nENTREGUE\n{more}\n"
        f"Faça o seguimento aqui\n{method}\nRua do Exemplo, 1 , 1000-001 , Exemplo , "
        "LISBOA , Portugal\nTalão eletrónico\nAnexamos o ticket em formato "
        "eletrónico. Com ele poderá realizar trocas ou devoluções. Se for a uma "
        "loja para fazer uma devolução, pode mostrá-lo no ecrã do seu telemóvel.\n"
        "2 artigos\nS\n29,95 EUR\nM\n39,95 EUR\nAjuda\nCondições de compra\n"
    )


def _spanish(heading: str) -> str:
    """Return the template in Spanish, delivered to the home."""
    return (
        f"{heading}\nPEDIDO N.º {ORDER}\nCOMPRADO\nENVIADO\nENTREGADO\n"
        "¡Gracias de nuevo por tu compra!\nVer pedido\nEnvío estándar a domicilio\n"
        "Calle del Ejemplo, 1 , 28001 , Madrid , España\nTicket electrónico\nTe "
        "adjuntamos el ticket electrónico, con el que podrás realizar cambios y "
        "devoluciones en nuestras tiendas.\n2 artículos\nS\n29,95 EUR\nAyuda\n"
        "Condiciones de compra\n"
    )


def _german(heading: str) -> str:
    """Return the template in German, delivered to the home."""
    return (
        f"{heading}\nBESTELLNR. {ORDER}\nGEKAUFT\nVERSENDET\nGELIEFERT\n"
        "Vielen Dank für deinen Einkauf!\nBestellung ansehen\n"
        "Standardlieferung nach Hause\nBeispielstraße 1 , 10115 , Berlin , "
        "Deutschland\nE-Beleg\n2 Artikel\nS\n29,95 EUR\nHilfe\nKaufbedingungen\n"
    )


@pytest.mark.parametrize(
    ("fixture", "kind", "eta"),
    [
        (
            "zara/bought_pt.eml",
            MailKind.ORDER,
            Eta(date(2026, 12, 30), date(2027, 1, 4)),
        ),
        (
            "zara/sent_pt.eml",
            MailKind.SHIPPED,
            Eta(date(2026, 12, 30), date(2027, 1, 4)),
        ),
        ("zara/delivered_en.eml", MailKind.DELIVERED, None),
    ],
)
def test_the_template_is_read_for_certain(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    fixture: str,
    kind: MailKind,
    eta: Eta | None,
) -> None:
    """Bought, sent and delivered, as Zara writes them: the order, its days,
    and no items, all the e-mail gives, so the local AI isn't asked."""
    message = load_eml(fixture)
    verdict = verdict_for(message)

    result = parse_message(message, verdict, LISBON)

    assert verdict.verified
    assert (result.parser, result.kind, result.merchant) == ("zara", kind, "Zara")
    assert result.order_numbers == (ORDER,)
    assert is_confident(result)
    assert NOTE_ALL_READ in result.notes
    [shipment] = result.shipments
    assert (shipment.eta, shipment.items, result.items) == (eta, (), ())
    assert (shipment.carrier, shipment.tracking_number) == (None, None)


@pytest.mark.parametrize(
    ("subject", "heading", "number", "kind"),
    [
        (
            "Recebemos a sua encomenda",
            "RECEBEMOS A SUA ENCOMENDA",
            f"ENCOMENDA N.º {ORDER}",
            MailKind.ORDER,
        ),
        # "Antes da mesma ser cancelada": an order, never cancelled.
        (
            "A sua encomenda está pendente de pagamento",
            "A SUA ENCOMENDA ESTÁ PENDENTE DE PAGAMENTO\nO seu pagamento não foi "
            "processado corretamente. Lembre-se que tem 24 horas para finalizar a "
            "encomenda antes da mesma ser cancelada. Obrigado.",
            None,
            MailKind.ORDER,
        ),
        (
            "A sua encomenda está a caminho",
            "A sua encomenda já está a caminho",
            f"Pedido Nº {ORDER}",
            MailKind.IN_TRANSIT,
        ),
        (
            "Your order has been shipped",
            "Your order has been shipped",
            f"ORDER NO. {ORDER}",
            MailKind.SHIPPED,
        ),
        # The other languages, by the shared words.
        (
            "Tu pedido ha sido entregado",
            _spanish("TU PEDIDO HA SIDO ENTREGADO"),
            "",
            MailKind.DELIVERED,
        ),
    ],
    ids=["received", "payment-pending", "on-its-way", "shipped-en", "delivered-es"],
)
def test_each_kind_of_the_template_is_certain(
    subject: str, heading: str, number: str | None, kind: MailKind
) -> None:
    """The subject and the heading give the same kind, and the order's number
    follows the heading."""
    if number == "":
        text = heading
    elif number is None:
        heading, rest = heading.split("\n", 1)
        text = _template(heading, more=rest)
    else:
        text = _template(heading, number)

    result = _zara(subject, text)

    assert (result.kind, result.order_numbers) == (kind, (ORDER,))
    assert is_confident(result)


@pytest.mark.parametrize(
    ("subject", "text"),
    [
        # Delivered to a store, or with no delivery method to tell.
        (
            "Your order was delivered",
            _template("YOUR ORDER WAS DELIVERED", method="Store pickup"),
        ),
        (
            "Your order was delivered",
            _template("YOUR ORDER WAS DELIVERED", method="Thanks again!"),
        ),
        # A pickup point in the subject or the heading, however long, with
        # the home as the delivery method.
        (
            "Deine Bestellung wurde an die Packstation zugestellt",
            _german("DEINE BESTELLUNG WURDE ZUGESTELLT"),
        ),
        (
            "Deine Bestellung wurde zugestellt",
            _german("DEINE BESTELLUNG WURDE AN DIE PACKSTATION ZUGESTELLT"),
        ),
        # Part of the order, also by the shared words.
        (
            "Part of your order was delivered",
            _template("PART OF YOUR ORDER WAS DELIVERED"),
        ),
        (
            "Parte de tu pedido ha sido entregado",
            _spanish("PARTE DE TU PEDIDO HA SIDO ENTREGADO"),
        ),
        # A cancellation, a pickup, new wording.
        (
            "Um artigo da sua encomenda foi cancelado",
            _template("UM ARTIGO DA SUA ENCOMENDA FOI CANCELADO"),
        ),
        (
            "A sua encomenda está pronta para levantamento",
            _template(
                "A SUA ENCOMENDA ESTÁ PRONTA PARA LEVANTAMENTO",
                method="Recolha em loja",
            ),
        ),
        ("A sua encomenda foi expedida", _template("A SUA ENCOMENDA FOI EXPEDIDA")),
        # The subject and the heading disagree, or no number under the heading.
        ("O seu pedido foi enviado", _template("A SUA ENCOMENDA FOI ENTREGUE")),
        (
            "O seu pedido foi enviado",
            _template(
                "O seu pedido foi enviado.",
                "Faça o seguimento aqui",
                f"Pedido Nº {ORDER}",
            ),
        ),
    ],
    ids=[
        "delivered-to-a-store",
        "delivered-no-method",
        "packstation-in-the-subject",
        "packstation-in-the-heading",
        "part-en",
        "part-es",
        "cancelled",
        "pickup",
        "new-wording",
        "disagree",
        "number-not-under-heading",
    ],
)
def test_what_isn_t_certain_waits(subject: str, text: str) -> None:
    """Anything else is read as before, below CONFIDENCE_APPLY: the local AI
    or the user reads it. Never a delivery by itself."""
    result = _zara(subject, text)

    assert result.is_parcel
    assert result.confidence < CONFIDENCE_APPLY
    assert NOTE_ALL_READ not in result.notes


@pytest.mark.parametrize(
    ("subject", "text"),
    [
        (
            "SALDOS | Zara",
            "Até 50% de desconto em artigos selecionados.\nEnvio grátis em encomendas superiores a 50 EUR.\nCOMPRAR",
        ),
        (
            "Your order is waiting",
            "You left items in your basket. Complete your purchase.\nSHOP NOW",
        ),
        ("Código de verificação", "O seu código é 123456."),
        (
            "Bem-vindo à Zara",
            "A sua conta foi criada. Já pode seguir as suas encomendas e devoluções.",
        ),
    ],
    ids=["advert", "cart", "code", "account"],
)
def test_what_names_no_order_does_nothing(subject: str, text: str) -> None:
    """Adverts, carts, codes and account e-mails are about no parcel: they
    don't ask."""
    result = _zara(subject, text)

    assert (result.kind, result.confidence) == (MailKind.NOT_PARCEL, 0.9)


@pytest.mark.parametrize(
    ("subject", "text"),
    [
        ("Recebemos a sua devolução", _template("RECEBEMOS A SUA DEVOLUÇÃO")),
        ("A sua devolução foi entregue", _template("A SUA DEVOLUÇÃO FOI ENTREGUE")),
        (
            "Your return was delivered",
            _template("YOUR RETURN WAS DELIVERED", f"ORDER NO. {ORDER}"),
        ),
        (
            "Tu devolución ha sido entregada",
            _spanish("TU DEVOLUCIÓN HA SIDO ENTREGADA"),
        ),
    ],
    ids=["received", "delivered-pt", "delivered-en", "delivered-es"],
)
def test_a_return_is_the_customer_s_and_waits(subject: str, text: str) -> None:
    """A return is the customer's, as with the other shops' own readers,
    and waits below CONFIDENCE_APPLY. Never news that the order came, not
    even when it "was delivered"."""
    result = _zara(subject, text)

    assert result.kind is MailKind.CUSTOMER_RETURN
    assert result.confidence < CONFIDENCE_APPLY


def test_what_names_its_order_asks() -> None:
    """An e-mail with the order's number under its heading that nothing
    reads, as an exchange, asks: the local AI or the user reads it. A refund
    is still about no parcel."""
    result = _zara("A sua troca foi registada", _template("A SUA TROCA FOI REGISTADA"))

    assert (result.kind, result.merchant, result.order_numbers) == (
        MailKind.UNKNOWN,
        "Zara",
        (ORDER,),
    )
    assert result.confidence < CONFIDENCE_APPLY
    refund = _zara(
        "O seu reembolso foi processado", _template("O SEU REEMBOLSO FOI PROCESSADO")
    )
    assert is_refund(refund)
