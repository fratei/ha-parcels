"""Tests for the DPD, GLS, UPS and DHL e-mail parsers."""

from __future__ import annotations

from datetime import UTC, date, datetime, time

import pytest

from custom_components.parcels.const import CONFIDENCE_APPLY, MailKind
from custom_components.parcels.models import merge_customs
from custom_components.parcels.parsers import parse_message
from custom_components.parcels.parsers.base import (
    CustomsDue,
    Eta,
    Link,
    MailMessage,
    ParseResult,
    SenderVerdict,
)
from custom_components.parcels.parsers.carriers import parse_carrier
from custom_components.parcels.parsers.carriers._common import NOTE_KINDS_DIFFER
from custom_components.parcels.parsers.customs import read_customs
from custom_components.parcels.parsers.normalize import (
    html_to_text,
    message_from_bytes,
)

from .test_carriers_common import (
    FIXTURES,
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
        "dpd_predict_pt",
        "dpd",
        MailKind.OUT_FOR_DELIVERY,
        "05346718290412",
        eta=eta("2026-11-17", "13:00", "14:00"),
        merchant="Zalando",
    ),
    # Its only news is the delivery PIN of a parcel it names.
    Case(
        "dpd_delivery_code_pt",
        "dpd",
        MailKind.CODE,
        "09381726450517",
        pickup_code="4821",
    ),
    Case(
        "dpd_predict_en",
        "dpd",
        MailKind.IN_TRANSIT,
        "15502468013579",
        eta=eta("2026-11-18", "10:24", "11:24"),
        merchant="ASOS",
    ),
    Case(
        "dpd_delivered_de",
        "dpd",
        MailKind.DELIVERED,
        "01906123456789",
        event="2026-11-17 13:24",
        merchant="Otto",
    ),
    Case(
        "dpd_pickup_ready_fr",
        "dpd",
        MailKind.READY_FOR_PICKUP,
        "25018364729105",
        eta=eta("2026-11-17", until="2026-11-27"),
        pickup_point="Relais Pickup Tabac Presse Exemple, 1 Rue Exemple, 75011 Paris",
        pickup_code="735915",
        merchant="Fnac",
    ),
    Case(
        "dpd_predict_nl",
        "dpd",
        MailKind.OUT_FOR_DELIVERY,
        "05743829165047",
        eta=eta("2026-11-17", "15:15", "16:15"),
        merchant="Coolblue",
    ),
    Case(
        "gls_flex_de",
        "gls",
        MailKind.OUT_FOR_DELIVERY,
        "620417392859",
        eta=eta("2026-11-17", "11:10", "13:10"),
        merchant="Tchibo",
    ),
    Case(
        "gls_tomorrow_it",
        "gls",
        MailKind.IN_TRANSIT,
        "620417393016",
        eta=eta("2026-11-18", "09:00", "12:00"),
        merchant="Yoox",
    ),
    Case(
        "gls_parcelshop_nl",
        "gls",
        MailKind.READY_FOR_PICKUP,
        "620417393191",
        eta=eta("2026-11-17", until="2026-11-26"),
        pickup_point=(
            "ParcelShop Tabakszaak Voorbeeld, Voorbeeldstraat 1, 1011 AB Amsterdam"
        ),
        merchant="Wehkamp",
    ),
    Case(
        "gls_delivered_en",
        "gls",
        MailKind.DELIVERED,
        "620417393276",
        event="2026-11-17 12:31",
        merchant="Boots",
    ),
    Case(
        "gls_out_for_delivery_es",
        "gls",
        MailKind.OUT_FOR_DELIVERY,
        "620417393351",
        eta=eta("2026-11-17", "16:00", "18:00"),
        merchant="Pull&Bear",
    ),
    Case(
        "gls_flex_pt",
        "gls",
        MailKind.OUT_FOR_DELIVERY,
        "620417393436",
        eta=eta("2026-11-17", "10:00", "12:00"),
        merchant="Wook",
    ),
    Case(
        "ups_scheduled_today_en",
        "ups",
        MailKind.OUT_FOR_DELIVERY,
        "1ZX4V2690345127862",
        eta=eta("2026-11-17", "14:00", "18:00"),
        merchant="Apple",
    ),
    Case(
        "ups_delivered_pt",
        "ups",
        MailKind.DELIVERED,
        "1ZE7F1426803941570",
        event="2026-11-17 11:58",
        merchant="Nike",
    ),
    Case(
        "ups_access_point_fr",
        "ups",
        MailKind.READY_FOR_PICKUP,
        "1Z9W8R371125836041",
        eta=eta("2026-11-17", until="2026-11-24"),
        pickup_point="UPS Access Point Librairie Exemple, 1 Rue Exemple, 69001 Lyon",
        merchant="Sephora",
    ),
    Case(
        "ups_delayed_de",
        "ups",
        MailKind.DELAYED,
        "1ZA5Y0610477203153",
        eta=eta("2026-11-19"),
        merchant="Zalando",
    ),
    Case(
        "ups_out_for_delivery_es",
        "ups",
        MailKind.OUT_FOR_DELIVERY,
        "1Z6R3E520483719262",
        eta=eta("2026-11-17", "12:00", "15:30"),
        merchant="LEGO",
    ),
    # UPS My Choice: a scheduled delivery date, with or without a window.
    Case(
        "ups_mychoice_scheduled_en",
        "ups",
        MailKind.IN_TRANSIT,
        "1ZSFNGNR9304975047",
        eta=eta("2026-11-19", "10:30", "14:30"),
        merchant="Patagonia",
    ),
    Case(
        "ups_mychoice_scheduled_pt",
        "ups",
        MailKind.IN_TRANSIT,
        "1ZK1MM5P4097854882",
        eta=eta("2026-11-19", "10:30", "14:30"),
        merchant="Worten",
    ),
    Case(
        "ups_mychoice_scheduled_es",
        "ups",
        MailKind.IN_TRANSIT,
        "1Z61077F0256002853",
        eta=eta("2026-11-19"),
        merchant="PcComponentes",
    ),
    Case(
        "ups_mychoice_scheduled_de",
        "ups",
        MailKind.IN_TRANSIT,
        "1Z66JV826793840931",
        eta=eta("2026-11-19", "10:30", "14:30"),
        merchant="Zalando",
    ),
    Case(
        "ups_mychoice_scheduled_fr",
        "ups",
        MailKind.IN_TRANSIT,
        "1ZB02X3E2660794190",
        eta=eta("2026-11-19", "10:30", "14:30"),
        merchant="Fnac",
    ),
    Case(
        "ups_mychoice_scheduled_it",
        "ups",
        MailKind.IN_TRANSIT,
        "1Z7KT5MY7763672703",
        eta=eta("2026-11-19"),
        merchant="Yoox",
    ),
    Case(
        "ups_mychoice_scheduled_nl",
        "ups",
        MailKind.IN_TRANSIT,
        "1ZA2PF4N8724908966",
        eta=eta("2026-11-19", "10:30", "14:30"),
        merchant="Bol",
    ),
    Case(
        "dhl_today_de",
        "dhl",
        MailKind.OUT_FOR_DELIVERY,
        "00340434618273591202",
        eta=eta("2026-11-17", "10:30", "13:30"),
        merchant="Zalando",
    ),
    Case(
        "dhl_packstation_de",
        "dhl",
        MailKind.READY_FOR_PICKUP,
        "JJD000390007283946521",
        eta=eta("2026-11-17", until="2026-11-24"),
        pickup_point="Packstation 123, Musterstraße 1, 10115 Berlin",
        pickup_code="519384",
        merchant="Thalia",
    ),
    # Offering delivery to a Service Point doesn't make the parcel wait there.
    Case(
        "dhl_express_en",
        "dhl",
        MailKind.IN_TRANSIT,
        "4716382591",
        eta=eta("2026-11-18", "09:00", "12:00"),
        merchant="Apple",
    ),
    Case(
        "dhl_window_nl",
        "dhl",
        MailKind.OUT_FOR_DELIVERY,
        "JVGL0626380815294716",
        eta=eta("2026-11-17", "17:30", "20:30"),
        merchant="HEMA",
    ),
    Case(
        "dhl_express_delivered_it",
        "dhl",
        MailKind.DELIVERED,
        "5829173641",
        event="2026-11-17 10:42",
        merchant="Yoox",
    ),
    Case(
        "dhl_express_pt",
        "dhl",
        MailKind.OUT_FOR_DELIVERY,
        "5830164723",
        eta=eta("2026-11-17", "09:00", "13:00"),
        merchant="Farfetch",
    ),
    Case(
        "dhl_servicepoint_es",
        "dhl",
        MailKind.READY_FOR_PICKUP,
        "6402951833",
        eta=eta("2026-11-17", until="2026-11-24"),
        pickup_point="DHL ServicePoint Estanco Ejemplo, Calle Ejemplo 1, 28001 Madrid",
        merchant="Massimo Dutti",
    ),
    # "Expected to arrive … delivered by our local delivery partner" is a
    # delivery ahead, not a done one.
    Case(
        "dhl_international_en",
        "dhl",
        MailKind.IN_TRANSIT,
        "CO402173968DE",
        eta=eta("2026-12-10", until="2026-12-11"),
    ),
    # DHL's payment page is on del.dhl.com: its link is kept, not its help's.
    Case(
        "dhl_customs_en",
        "dhl",
        MailKind.CUSTOMS,
        "5830271941",
        merchant="Loja Exemplo",
        customs=CustomsDue(
            payment=True,
            amount="23.85",
            currency="EUR",
            pay_by=date(2026, 12, 4),
            url="https://del.dhl.com/PT/p/5830271941?token=TEST0000",
        ),
    ),
    # No payment page is documented for UPS: its link isn't kept.
    Case(
        "ups_customs_pt",
        "ups",
        MailKind.CUSTOMS,
        "1ZR7X4056829304612",
        customs=CustomsDue(
            payment=True, amount="18.40", currency="EUR", pay_by=date(2026, 12, 1)
        ),
    ),
)
NEGATIVE = (
    "dpd_marketing_en",
    "gls_marketing_it",
    "ups_marketing_en",
    "ups_changed_layout_en",
    "dhl_marketing_de",
)
# Checked by a test of its own (see test_a_gls_request_to_pay_is_no_customs_notice).
CHECKED_ALONE = ("gls_customs_pt",)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_parses_email(case: Case, load_eml: Loader, verdict_for: VerdictFor) -> None:
    """Each e-mail gives its kind, number, dates, pickup data and merchant."""
    check_case(case, load_eml, verdict_for)


@pytest.mark.parametrize("name", NEGATIVE)
def test_ignores_email_without_parcel_news(
    name: str, load_eml: Loader, verdict_for: VerdictFor
) -> None:
    """Newsletters, promotions and layouts without a number give no result."""
    check_negative(name, load_eml, verdict_for)


def test_a_gls_request_to_pay_is_no_customs_notice(
    load_eml: Loader, verdict_for: VerdictFor
) -> None:
    """GLS never asks for payment online: its request waits in Needs review.

    Only who sent it and the number count: no kind, day or customs.
    """
    message = load_eml("carriers/gls_customs_pt.eml")
    result = parse_carrier(message, verdict_for(message), LISBON, "gls")
    assert result is not None
    assert result.kind is MailKind.UNKNOWN
    assert "payment_request" in result.notes
    assert result.confidence < CONFIDENCE_APPLY
    [shipment] = result.shipments
    assert (shipment.carrier, shipment.tracking_number) == ("gls", "620853017469")
    assert shipment.kind is MailKind.UNKNOWN
    assert (shipment.eta, shipment.event_time, shipment.customs) == (None, None, None)


SENT = datetime(2026, 11, 17, 10, 0, tzinfo=UTC)


# A notice that says nothing was due from you, not that you paid.
NOTHING_DUE = CustomsDue(settled=True, nothing_due=True)
# A receipt.
PAID = CustomsDue(settled=True)


def _customs(
    text: str, carrier: str, *links: Link, lang: str | None = None
) -> CustomsDue | None:
    return read_customs(text, "Customs", links, SENT, LISBON, lang, carrier)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Held, with nothing to pay.
        (
            "O seu objeto está em processo de desalfandegamento. Não é "
            "necessário qualquer pagamento.",
            NOTHING_DUE,
        ),
        ("Your parcel is in customs clearance.", CustomsDue()),
        # Asked to pay, without an amount.
        ("Duties and taxes must be paid before delivery.", CustomsDue(payment=True)),
        # Several amounts and no total: none is the one due.
        (
            "IVA: 4,60 €. Taxa de serviço: 2,15 €. Pague no portal.",
            CustomsDue(payment=True),
        ),
        # The goods' value isn't what's due.
        (
            "Valor declarado: 45,00 €\nDireitos a pagar\n12,30 €",
            CustomsDue(payment=True, amount="12.30", currency="EUR"),
        ),
        # What's due comes first after its label: not the VAT in it, nor the
        # goods' value.
        (
            "Total a pagar: 6,75 € (IVA incluído 1,26 €)",
            CustomsDue(payment=True, amount="6.75", currency="EUR"),
        ),
        (
            "Amount due: EUR 9.60 (shipment value EUR 45.00)",
            CustomsDue(payment=True, amount="9.60", currency="EUR"),
        ),
        (
            "Total due: 23.85 EUR. Of which import VAT: 4.46 EUR.",
            CustomsDue(payment=True, amount="23.85", currency="EUR"),
        ),
        (
            "Importo da pagare: 12,40 € (IVA 2,24 €, dazi 3,00 €, diritti 7,16 €)",
            CustomsDue(payment=True, amount="12.40", currency="EUR"),
        ),
        (
            "Total: 9,60 € (inclui IVA de 1,80 €)\nPague no portal.",
            CustomsDue(payment=True, amount="9.60", currency="EUR"),
        ),
        # A total of a weight, a count or the goods' value isn't.
        (
            "Peso total: 1,2 kg\nValor declarado: 45,00 €\nDireitos e impostos: 9,60 €",
            CustomsDue(payment=True, amount="9.60", currency="EUR"),
        ),
        (
            "Total value: EUR 45.00\nDuties and taxes: EUR 9.60",
            CustomsDue(payment=True, amount="9.60", currency="EUR"),
        ),
        # Paid, or nothing to pay from you: the notice asks for nothing, and
        # ends an earlier request.
        (
            "Thank you for your payment of EUR 23.85. Your shipment has been "
            "released by customs.",
            CustomsDue(settled=True),
        ),
        ("Pagamento efetuado com sucesso.", CustomsDue(settled=True)),
        ("Amount paid: EUR 23.85", CustomsDue(settled=True)),
        (
            "O IVA foi pago no momento da compra (IOSS), não tem de fazer nada.",
            NOTHING_DUE,
        ),
        ("Não precisa de efetuar nenhum pagamento.", NOTHING_DUE),
        ("You don't need to pay anything.", NOTHING_DUE),
        ("Hemos recibido su pago.", CustomsDue(settled=True)),
        ("Sie müssen nichts bezahlen.", NOTHING_DUE),
        ("Merci pour votre paiement.", CustomsDue(settled=True)),
        ("Non è richiesto alcun pagamento.", NOTHING_DUE),
        ("Er zijn geen kosten te betalen.", NOTHING_DUE),
        ("Total a pagar: 0,00 €", NOTHING_DUE),
        # Receipts that repeat what was due, or say when it was paid.
        (
            "Thank you for your payment.\nAmount due: EUR 23.85\nAmount paid: "
            "EUR 23.85\nBalance: EUR 0.00",
            CustomsDue(settled=True),
        ),
        ("Amount due: EUR 23.85 (paid on 9 December)", CustomsDue(settled=True)),
        ("Pagamento recebido.\nTotal a pagar: 6,75 €", CustomsDue(settled=True)),
        ("Total pago: 6,75 €", CustomsDue(settled=True)),
        # What's due on its line, not the VAT before it.
        (
            "Amount due (incl. VAT of EUR 4.46): EUR 23.85",
            CustomsDue(payment=True, amount="23.85", currency="EUR"),
        ),
        (
            "Total a pagar (inclui IVA de 1,26 €): 6,75 €",
            CustomsDue(payment=True, amount="6.75", currency="EUR"),
        ),
        (
            "Zu zahlender Betrag (inkl. MwSt. 2,15 €): 12,40 €",
            CustomsDue(payment=True, amount="12.40", currency="EUR"),
        ),
        (
            "Montant à payer (dont TVA 2,15 €) : 12,40 €",
            CustomsDue(payment=True, amount="12.40", currency="EUR"),
        ),
        (
            "Importo da pagare (di cui IVA 2,24 €): 12,40 €",
            CustomsDue(payment=True, amount="12.40", currency="EUR"),
        ),
        (
            "Te betalen (incl. btw € 2,15): € 12,40",
            CustomsDue(payment=True, amount="12.40", currency="EUR"),
        ),
        (
            "Importe a pagar (IVA incluido 2,15 €): 12,40 €",
            CustomsDue(payment=True, amount="12.40", currency="EUR"),
        ),
        (
            "Amount due: VAT EUR 4.46 + duty EUR 3.00 + fee EUR 2.00 = EUR 9.46",
            CustomsDue(payment=True, amount="9.46", currency="EUR"),
        ),
        # Not what the sender owes.
        (
            "Amount due by the sender: EUR 0.00\nAmount due by you: EUR 9.60",
            CustomsDue(payment=True, amount="9.60", currency="EUR"),
        ),
        (
            "Valor a pagar pelo remetente: 0,00 €\nValor a pagar pelo destinatário: "
            "9,60 €",
            CustomsDue(payment=True, amount="9.60", currency="EUR"),
        ),
        # A condition asks for nothing yet; cash on delivery is no customs charge.
        ("We will contact you if duties are due.", CustomsDue()),
        (
            "Your parcel has cleared customs. Cash on delivery: EUR 12.00, payable "
            "to the driver.",
            CustomsDue(),
        ),
        # An amount too long to be one isn't read.
        ("Amount due: EUR " + "9" * 5000, CustomsDue(payment=True)),
    ],
)
def test_what_a_customs_notice_says_is_due(text: str, expected: CustomsDue) -> None:
    """A notice asks to pay when it gives an amount or says so."""
    assert _customs(text, "ups") == expected


HELD = "Your shipment 1234567891 is held at customs."


@pytest.mark.parametrize(
    "later",
    [
        "Your shipment will be released once the duties have been paid.",
        "Once your payment is received, we will deliver your shipment.",
        "If you have already paid, please disregard this message.",
        "Assim que o pagamento for recebido, entregamos a encomenda.",
        "Pagamento confirmado? A encomenda segue para entrega.",
        "Una vez recibido el pago, entregaremos su envío.",
        "Si el pago ya fue realizado, ignore este mensaje.",
        "Sobald die Zahlung eingegangen ist, stellen wir die Sendung zu.",
        "Une fois le paiement reçu, nous livrerons votre colis.",
        "Si le paiement a été effectué, ignorez ce message.",
        "Dopo che il pagamento è stato ricevuto, consegneremo la spedizione.",
        "Zodra de betaling is ontvangen, bezorgen we uw zending.",
        "Indien de betaling al is voldaan, kunt u dit bericht negeren.",
        "There is no further payment at delivery.",
        "Não terá de pagar nada ao estafeta.",
        "Aucun frais supplémentaire à la livraison.",
        "No tendrá que pagar nada al repartidor.",
    ],
)
def test_paying_later_or_at_the_door_settles_nothing(later: str) -> None:
    """A request that says what happens once paid still asks for payment.

    So does one that says nothing more is paid to the driver: only a
    receipt or a statement that nothing is due settles a hold.
    """
    assert _customs(f"{HELD} Please pay the duties online. {later}", "dhl") == (
        CustomsDue(payment=True)
    )
    assert _customs(f"{HELD}\nTotal: EUR 9.60\n{later}", "dhl") == CustomsDue(
        payment=True, amount="9.60", currency="EUR"
    )


@pytest.mark.parametrize(
    "request_",
    [
        "Si prega di effettuare il pagamento dei dazi doganali.",
        "Se requiere el pago de los aranceles para entregar su envío.",
        "Se debe abonar el importe de los aranceles en línea.",
        "Solicita-se o pagamento dos direitos aduaneiros no portal.",
        "A encomenda encontra-se retida e deve efetuar o pagamento das taxas.",
        "Caso pretenda receber a encomenda, efetue o pagamento no portal.",
        "If you want to receive your shipment, please pay the duties online.",
        "Wenn Sie die Sendung erhalten möchten, bezahlen Sie bitte die Abgaben.",
        "Si vous souhaitez recevoir votre colis, veuillez payer les droits.",
        "Betaal de invoerrechten als volgt: via de link hieronder.",
        "Si desea recibir su envío, pague los aranceles en línea.",
    ],
)
def test_an_impersonal_or_conditional_request_asks(request_: str) -> None:
    """ "Si prega", "Se requiere" and a condition on receiving the parcel ask.

    Only duties that may apply ask for nothing yet.
    """
    assert _customs(f"{HELD} {request_}", "ctt") == CustomsDue(payment=True)


def test_a_later_notice_ends_a_request_only_by_saying_it_was_paid() -> None:
    """A reminder that speaks of paying keeps what the first notice asked."""
    first = _customs("Amount due: EUR 23.85\nPlease pay online.", "dhl")
    reminder = _customs(
        "Your shipment is on hold awaiting payment of duties and taxes.\nTotal: "
        "EUR 23.85\nOnce payment has been received, we will deliver your shipment.",
        "dhl",
    )
    receipt = _customs("Thank you for your payment.", "dhl")
    assert first is not None
    assert reminder is not None
    assert receipt is not None
    merged = merge_customs(first, reminder)
    assert (merged.payment, merged.amount) == (True, "23.85")
    assert merge_customs(merged, receipt) == CustomsDue(settled=True)


RR = "RR123456785PT"


def _news(sender: str, subject: str, text: str) -> MailMessage:
    return MailMessage(
        message_id="<20261210150000.news@example.com>",
        provider_id="test",
        provider="google",
        mailbox="alex@example.com",
        sender=sender,
        sender_name="Carrier",
        subject=subject,
        date=datetime(2026, 12, 10, 15, 0, tzinfo=UTC),
        text=text,
    )


@pytest.mark.parametrize(
    ("parser", "sender", "subject", "text", "kinds"),
    [
        (
            "ups",
            "pkginfo@ups.com",
            "UPS Update: Your package has shipped",
            "Your package 1Z999AA10123456784 has shipped.\n\nDuties and taxes: paid "
            "by the shipper.",
            (MailKind.SHIPPED, MailKind.IN_TRANSIT),
        ),
        (
            "ups",
            "pkginfo@ups.com",
            "UPS Update",
            "Your package 1Z999AA10123456784 is on its way. Duties and taxes are "
            "included.",
            (MailKind.IN_TRANSIT,),
        ),
        (
            "ups",
            "pkginfo@ups.com",
            "UPS Update",
            "Your package 1Z999AA10123456784 is in transit.\n\nThere are no import "
            "charges for this package.",
            (MailKind.IN_TRANSIT,),
        ),
        (
            "dhl",
            "noreply@dhl.com",
            "Shipment 1234567891 is on its way",
            "Your shipment 1234567891 is on its way.\n\nImport duties and taxes have "
            "been prepaid by the sender.",
            (MailKind.IN_TRANSIT,),
        ),
        (
            "fedex",
            "TrackingUpdates@fedex.com",
            "FedEx: 123456789012 in transit",
            "Your package 123456789012 is in transit.\n\nImport VAT: included in "
            "your order.",
            (MailKind.IN_TRANSIT,),
        ),
        (
            "dhl",
            "noreply@dhl.de",
            "Ihre Sendung ist unterwegs",
            "Ihre Sendung 1234567891 ist unterwegs.\n\nDie Zollgebühren wurden "
            "bereits bezahlt.",
            (MailKind.IN_TRANSIT,),
        ),
        (
            "ctt",
            "noreply@ctt.pt",
            f"Encomenda {RR} em trânsito",
            f"A sua encomenda {RR} está em trânsito.\n\nO IVA de importação foi "
            "cobrado pelo vendedor (IOSS).",
            (MailKind.IN_TRANSIT,),
        ),
        (
            "ctt",
            "noreply@ctt.pt",
            f"Encomenda {RR} disponível",
            f"A sua encomenda {RR} está disponível para levantamento na Loja CTT "
            "Exemplo. As taxas aduaneiras já foram pagas.",
            (MailKind.READY_FOR_PICKUP,),
        ),
        (
            "ctt",
            "noreply@ctt.pt",
            f"Encomenda {RR} no cacifo",
            f"A sua encomenda {RR} está disponível no Cacifo CTT Exemplo; o IVA de "
            "importação foi pago pelo vendedor.",
            (MailKind.READY_FOR_PICKUP,),
        ),
        (
            "dhl",
            "noreply@dhl.es",
            "Envío disponible",
            "Tras el pago de los aranceles, tu envío 1234567891 está disponible para "
            "recoger en el punto Exemplo.",
            (MailKind.READY_FOR_PICKUP,),
        ),
    ],
)
def test_duties_paid_or_included_are_no_hold(
    parser: str, sender: str, subject: str, text: str, kinds: tuple[MailKind, ...]
) -> None:
    """News that says the duties were paid, prepaid or included is no hold.

    Nor is a parcel that waits at a point once they're paid.
    """
    message = _news(sender, subject, text)
    verdict = SenderVerdict(domain=sender.split("@")[1], authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, parser)
    assert result is not None
    assert result.kind in kinds
    assert all(shipment.customs is None for shipment in result.shipments)


@pytest.mark.parametrize(
    ("parser", "sender", "text"),
    [
        (
            "ctt",
            "noreply@ctt.pt",
            f"A sua encomenda {RR} aguarda pagamento.\n\nDireitos aduaneiros e IVA "
            "incluídos: 6,75 €.",
        ),
        (
            "dhl",
            "noreply@dhl.com",
            "Your shipment 1234567891 can't be delivered yet: the seller didn't use "
            "IOSS, so import VAT is due. Please pay online.",
        ),
    ],
)
def test_duties_due_stay_a_customs_notice(parser: str, sender: str, text: str) -> None:
    """A line of what's due that includes the VAT, or IOSS not used, asks."""
    message = _news(sender, "Customs", text)
    verdict = SenderVerdict(domain=sender.split("@")[1], authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, parser)
    assert result is not None
    assert result.kind is MailKind.CUSTOMS
    [shipment] = result.shipments
    assert shipment.customs is not None
    assert shipment.customs.payment


def test_a_pickup_after_paying_keeps_its_point_and_last_day() -> None:
    """Paid at customs first, the parcel waits at its point until its day."""
    message = _news(
        "noreply@ctt.pt",
        f"Encomenda {RR} disponível",
        f"Após o pagamento das taxas aduaneiras, a sua encomenda {RR} está "
        "disponível para levantamento na Loja CTT Exemplo até 22/12/2026.",
    )
    verdict = SenderVerdict(domain="ctt.pt", authenticated=True, known=True)
    result = parse_message(message, verdict, LISBON)
    assert result.kind is MailKind.READY_FOR_PICKUP
    [shipment] = result.shipments
    assert shipment.collect_by == date(2026, 12, 22)
    assert shipment.pickup_point is not None
    assert "Loja CTT Exemplo" in shipment.pickup_point


# The parcel each language's notice holds, and its sender.
DX = "1234567891"
HELD_IN = {
    "en": f"Your shipment {DX} is held at customs.",
    "pt": f"A sua encomenda {RR} aguarda desalfandegamento.",
    "es": f"Su envío {DX} está retenido en aduanas.",
    "de": f"Ihre Sendung {DX} wird vom Zoll zurückgehalten.",
    "fr": f"Votre envoi {DX} est retenu en douane.",
    "it": f"La spedizione {DX} è trattenuta in dogana.",
    "nl": f"Uw zending {DX} wordt door de douane vastgehouden.",
}
CLEARING_IN = {
    "en": f"Your shipment {DX} is in customs clearance.",
    "pt": f"A sua encomenda {RR} está em desalfandegamento.",
    "es": f"Su envío {DX} está en trámite de aduanas.",
    "de": f"Ihre Sendung {DX} ist in der Verzollung.",
    "fr": f"Votre envoi {DX} est en dédouanement.",
    "it": f"La spedizione {DX} è in fase di sdoganamento.",
    "nl": f"Uw zending {DX} wordt ingeklaard bij de douane.",
}
SENDER_IN = {
    "en": "noreply@dhl.com",
    "pt": "noreply@ctt.pt",
    "es": "noreply@dhl.es",
    "de": "noreply@dhl.de",
    "fr": "noreply@dhl.fr",
    "it": "noreply@dhl.it",
    "nl": "noreply@dhl.nl",
}
DUTIES_IN = {
    "en": "Import duties: EUR 9.60",
    "pt": "Direitos e impostos: 9,60 €",
    "es": "Aranceles e impuestos: 9,60 €",
    "de": "Einfuhrabgaben: 9,60 €",
    "fr": "Droits et taxes : 9,60 €",
    "it": "Dazi e imposte: 9,60 €",
    "nl": "Invoerrechten en btw: € 9,60",
}
DUE = CustomsDue(payment=True, amount="9.60", currency="EUR")
LEFT = CustomsDue(payment=True, amount="4.60", currency="EUR")


# Subjects that don't say customs: the notice's text has to.
SUBJECT_IN = {
    "en": f"Shipment {DX}",
    "pt": f"Encomenda {RR}",
    "es": f"Envío {DX}",
    "de": f"Sendung {DX}",
    "fr": f"Envoi {DX}",
    "it": f"Spedizione {DX}",
    "nl": f"Zending {DX}",
}


def _notice(lang: str, text: str) -> CustomsDue | None:
    """Return what customs hold a whole notice in ``lang`` says is due."""
    sender = SENDER_IN[lang]
    message = _news(sender, SUBJECT_IN[lang], text)
    verdict = SenderVerdict(domain=sender.split("@")[1], authenticated=True, known=True)
    result = parse_message(message, verdict, LISBON)
    assert result.kind is MailKind.CUSTOMS
    [shipment] = result.shipments
    return shipment.customs


@pytest.mark.parametrize(
    ("lang", "text", "expected"),
    [
        # A hold said outright, whatever else was paid.
        (
            "en",
            f"Your prepaid shipment {DX} is held at customs.\n\nAmount due: EUR 9.60",
            DUE,
        ),
        (
            "pt",
            f"A sua encomenda {RR}, paga pelo remetente, está retida na alfândega."
            "\n\nValor a pagar: 9,60 €",
            DUE,
        ),
        (
            "es",
            f"Su envío {DX}, pagado por el remitente, está retenido en aduanas.\n\n"
            "Importe a pagar: 9,60 €",
            DUE,
        ),
        (
            "fr",
            f"Votre colis {DX}, déjà payé, est retenu en douane.\n\nMontant à payer : "
            "9,60 €",
            DUE,
        ),
        (
            "it",
            f"La spedizione {DX}, già pagata, è trattenuta in dogana.\n\nImporto da "
            "pagare: 9,60 €",
            DUE,
        ),
        (
            "en",
            f"Your shipment {DX} is held at customs because the VAT was paid by the "
            "seller but the import duties were not.",
            CustomsDue(payment=True),
        ),
        (
            "pt",
            f"A sua encomenda {RR} está retida na alfândega: o IVA foi pago pelo "
            "vendedor, mas os direitos aduaneiros não.",
            CustomsDue(payment=True),
        ),
        # Duties due, or awaited, whatever else was paid: the shipping, the
        # parcel.
        (
            "en",
            f"Import duties are due on your prepaid shipment {DX}.\n\nAmount due: "
            "EUR 9.60\n\nPay now.",
            DUE,
        ),
        (
            "pt",
            f"A sua encomenda {RR}, enviada com portes pagos pelo vendedor, aguarda o "
            "pagamento de taxas aduaneiras.\n\nValor a pagar: 9,60 €",
            DUE,
        ),
        (
            "es",
            f"Su envío {DX}, enviado con portes pagados por el remitente, tiene "
            "aranceles pendientes.\n\nImporte a pagar: 9,60 €",
            DUE,
        ),
        (
            "de",
            f"Für Ihre Sendung {DX}, deren Versand bereits bezahlt ist, fallen "
            "Einfuhrabgaben an.\n\nZu zahlender Betrag: 9,60 €",
            DUE,
        ),
        # Delivered once paid, which it will be: a request.
        (
            "en",
            f"After payment of the duties and taxes, your shipment {DX} will be "
            "delivered within 2 days.",
            CustomsDue(payment=True),
        ),
        (
            "pt",
            f"Após o pagamento das taxas aduaneiras, a encomenda {RR} será entregue no "
            "prazo de 2 dias úteis.",
            CustomsDue(payment=True),
        ),
    ],
)
def test_another_payment_never_loses_a_hold(
    lang: str, text: str, expected: CustomsDue
) -> None:
    """Only the duties themselves said paid settle a hold's sentence.

    The shipping, the order or the parcel paid for doesn't, nor the VAT when
    the duties weren't, which asks for them; a hold or a request said
    outright stays one.
    """
    assert _notice(lang, text) == expected


OTHER_PAID = [
    ("en", "Your order was paid by card at checkout."),
    ("en", "Shipping was prepaid by the seller."),
    ("en", "Postage paid."),
    ("en", "The shipping costs have been paid by the sender."),
    ("en", "Your order has already been paid."),
    ("pt", "Os portes foram pagos pelo vendedor."),
    ("pt", "A encomenda foi paga com cartão na loja online."),
    ("es", "El envío fue pagado por el remitente."),
    ("es", "Tu pedido ya está pagado."),
    ("de", "Der Versand wurde bereits bezahlt."),
    ("de", "Ihre Bestellung wurde mit Karte bezahlt."),
    ("fr", "Les frais de port ont été payés."),
    ("fr", "Votre commande a été payée par carte."),
    ("it", "Le spese di spedizione sono state pagate."),
    ("it", "L'ordine è già stato pagato."),
    ("nl", "De verzendkosten zijn al betaald."),
    ("nl", "Uw bestelling is betaald met iDEAL."),
    # Another fee than the duties.
    ("en", "Your storage fee has been paid."),
    ("en", "The return fee was paid."),
    ("en", "The handling fee was paid."),
    ("pt", "A taxa de armazenagem foi paga."),
    ("pt", "A taxa de devolução foi paga."),
    ("es", "Los gastos de almacenaje han sido pagados."),
    ("es", "La tasa de almacenamiento ya está pagada."),
    ("de", "Die Lagergebühr wurde bezahlt."),
    ("fr", "Les frais de stockage ont été payés."),
    ("it", "La tassa di giacenza è stata pagata."),
    ("nl", "De opslagkosten zijn betaald."),
]


@pytest.mark.parametrize(("lang", "paid"), OTHER_PAID)
def test_paying_for_something_else_settles_nothing(lang: str, paid: str) -> None:
    """The order, the shipping or another fee paid leaves the duties to pay."""
    text = f"{HELD_IN[lang]}\n{DUTIES_IN[lang]}\n{paid}"
    assert _customs(text, "dhl") == DUE


# Another parcel's duties said paid, named only by its number.
OTHER_PARCEL_PAID = {
    "en": "The duties for shipment 1234567802 have been paid.",
    "pt": "Os direitos da encomenda RR876543214PT foram pagos.",
    "es": "Los aranceles del envío 1234567802 han sido pagados.",
    "de": "Die Einfuhrabgaben für die Sendung 1234567802 wurden bezahlt.",
    "fr": "Les droits de l'envoi 1234567802 ont été payés.",
    "it": "I dazi della spedizione 1234567802 sono stati pagati.",
    "nl": "De invoerrechten voor zending 1234567802 zijn betaald.",
}


@pytest.mark.parametrize("lang", list(OTHER_PARCEL_PAID))
def test_another_parcels_duties_paid_settle_nothing(lang: str) -> None:
    """Duties said paid for a number the rest of the notice doesn't name
    are another parcel's: this one's still ask. Named alone, or with this
    parcel's number, they're this one's.
    """
    text = f"{OTHER_PARCEL_PAID[lang]}\n{HELD_IN[lang]}\n{DUTIES_IN[lang]}"
    assert _customs(text, "dhl") == DUE
    alone = _customs(OTHER_PARCEL_PAID[lang], "dhl")
    assert alone is not None
    assert alone.settled


@pytest.mark.parametrize(
    ("lang", "text", "expected"),
    [
        (
            "en",
            f"{HELD}\nThe handling fee was paid; the import VAT of EUR 4.60 is "
            "still due.",
            LEFT,
        ),
        (
            "en",
            f"{HELD}\nThe handling fee was paid.\nImport VAT of EUR 4.60 is still due.",
            LEFT,
        ),
        (
            "de",
            f"Ihre bereits bezahlte Sendung {DX} liegt beim Zoll; die Einfuhrabgaben "
            "sind noch offen.",
            CustomsDue(payment=True),
        ),
        (
            "nl",
            f"Uw zending {DX}, betaald met iDEAL, ligt bij de douane; de "
            "invoerrechten moeten nog worden betaald.",
            CustomsDue(payment=True),
        ),
        ("pt", f"{HELD_IN['pt']}\nOs direitos aduaneiros continuam por pagar.", None),
        ("es", f"{HELD_IN['es']}\nLos aranceles siguen pendientes de pago.", None),
        ("fr", f"{HELD_IN['fr']}\nLes droits sont encore dus.", None),
        ("it", f"{HELD_IN['it']}\nI dazi restano da pagare.", None),
        ("nl", f"{HELD_IN['nl']}\nDe invoerrechten staan nog open.", None),
        # After payment, a confirmation comes: a promise, no receipt.
        (
            "nl",
            f"{HELD_IN['nl']}\n{DUTIES_IN['nl']}\nNa betaling ontvangt u een "
            "betalingsbevestiging.",
            DUE,
        ),
        (
            "de",
            f"{HELD_IN['de']}\n{DUTIES_IN['de']}\nNach Zahlungseingang erhalten Sie "
            "eine Zahlungsbestätigung.",
            DUE,
        ),
    ],
)
def test_duties_still_owed_ask(
    lang: str, text: str, expected: CustomsDue | None
) -> None:
    """Duties said still due, open or to be paid ask, in any language."""
    customs = _customs(text, "dhl")
    assert customs is not None
    assert customs.payment
    if expected is not None:
        assert customs == expected


@pytest.mark.parametrize(
    "text",
    [
        "Die Filiale ist noch offen.",
        "The return fee is still due at the counter.",
    ],
)
def test_something_else_still_open_asks_nothing(text: str) -> None:
    """A branch still open, or another fee still due, isn't the duties."""
    assert _customs(f"{HELD_IN['de']}\n{text}", "dhl") == CustomsDue()


@pytest.mark.parametrize(
    "text",
    [
        "No duties or taxes are due.",
        "No import duties are due; the sender paid them (DDP).",
    ],
)
def test_no_duties_due_says_nothing_is_due(text: str) -> None:
    """Duties said not due aren't duties still owed."""
    assert _customs(f"{CLEARING_IN['en']}\n{text}", "dhl") == NOTHING_DUE


@pytest.mark.parametrize(
    ("lang", "text", "expected"),
    [
        (
            "en",
            "The import duties were paid by the sender. No customs charges are "
            "outstanding.",
            NOTHING_DUE,
        ),
        (
            "it",
            "I dazi sono stati pagati dal mittente. Nessun dazio è dovuto.",
            NOTHING_DUE,
        ),
        (
            "es",
            "Los aranceles han sido pagados por el remitente. Ningún arancel queda "
            "pendiente.",
            NOTHING_DUE,
        ),
        (
            "de",
            "Die Einfuhrabgaben wurden vom Absender bezahlt. Keine Abgaben sind offen.",
            NOTHING_DUE,
        ),
        (
            "en",
            "Thank you for your payment. Your duties are now settled and nothing "
            "remains outstanding.",
            PAID,
        ),
        ("en", "No import duties or taxes are outstanding.", CustomsDue()),
    ],
)
def test_none_said_still_owed_asks_nothing(
    lang: str, text: str, expected: CustomsDue
) -> None:
    """No duties, or nothing, said still owed isn't duties still owed."""
    assert _customs(f"{HELD_IN[lang]}\n{text}", "dhl") == expected


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        ("de", "Keine Sorge die Einfuhrabgaben sind noch offen."),
        ("pt", "Os direitos no valor indicado continuam em dívida."),
    ],
)
def test_duties_owed_after_a_none_that_isnt_them_ask(lang: str, text: str) -> None:
    """ "Keine Sorge" isn't the duties, and Portuguese "no" is "in the": the
    duties said still owed ask.
    """
    customs = _customs(f"{HELD_IN[lang]}\n{text}", "dhl")
    assert customs is not None
    assert customs.payment


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        ("es", "Los aranceles los paga el vendedor."),
        ("es", "Los impuestos de importación los abona el remitente."),
        ("it", "I dazi li paga il venditore."),
        ("de", "Die Einfuhrabgaben zahlt der Absender."),
        ("nl", "De invoerrechten betaalt de afzender."),
    ],
)
def test_the_seller_paying_asks_nothing(lang: str, text: str) -> None:
    """The seller or the sender pays them, said verb first: nothing asked."""
    customs = _customs(f"{CLEARING_IN[lang]}\n{text}", "dhl")
    assert customs is not None
    assert not customs.payment


def test_you_paying_them_asks() -> None:
    """ "Los aranceles los paga usted": you pay them."""
    customs = _customs(f"{CLEARING_IN['es']}\nLos aranceles los paga usted.", "dhl")
    assert customs is not None
    assert customs.payment


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        ("es", "Los aranceles no los paga el vendedor: debe abonarlos usted."),
        ("es", "Si no los paga el vendedor, deberá abonarlos usted."),
        ("it", "I dazi doganali non li paga il venditore."),
        ("pt", "Os direitos não os paga o vendedor."),
        # Negated after the verb, in German and Dutch.
        ("de", "Die Einfuhrabgaben zahlt der Absender nicht."),
        ("de", "Die Einfuhrabgaben zahlt nicht der Absender, sondern Sie."),
        (
            "de",
            "Zahlt der Absender die Abgaben nicht, werden sie Ihnen in Rechnung gestellt.",
        ),
        ("de", "Der Absender zahlt die anfallenden Einfuhrabgaben nicht."),
        ("nl", "De invoerrechten betaalt de afzender niet."),
        ("nl", "De invoerrechten betaalt de afzender nooit."),
        # Under a condition or a limit, or asked.
        ("es", "Los aranceles los paga el vendedor solo si lo indicó en el pedido."),
        ("it", "I dazi li paga il venditore solo se previsto dall'ordine."),
        ("it", "I dazi li paga il venditore, ma solo se previsto dall'ordine."),
        # "Se" is "if" in Italian and Portuguese.
        ("it", "I dazi li paga il venditore, se lo prevede l'ordine."),
        ("pt", "O vendedor paga os direitos, se o pedido o indicar."),
        (
            "es",
            "Los aranceles los paga el vendedor, salvo en pedidos de fuera de la UE.",
        ),
        ("en", "The seller pays the import duties only for orders within the EU."),
        (
            "de",
            "Die Einfuhrabgaben zahlt der Absender nur, wenn Sie DDP gewählt haben.",
        ),
        (
            "nl",
            "De invoerrechten betaalt de afzender alleen als u dat bij de bestelling koos.",
        ),
        ("es", "¿Los aranceles los paga el vendedor?"),
        ("de", "Zahlt der Absender die Einfuhrabgaben?"),
    ],
)
def test_the_seller_not_paying_them_asks(lang: str, text: str) -> None:
    """The seller paying them, said negated before or after, under a
    condition or a limit, or asked, isn't nothing due: it asks, whatever
    its verb, in its language or another.
    """
    for read in (lang, None):
        customs = _customs(f"{CLEARING_IN[lang]}\n{text}", "dhl", lang=read)
        assert customs is not None
        assert customs.payment


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        ("de", "Die Einfuhrabgaben zahlt der Absender, nicht Sie."),
        ("de", "Die Einfuhrabgaben zahlt der Absender und nicht Sie."),
        ("es", "Los aranceles los paga el vendedor, no usted."),
        ("es", "Los aranceles los paga el vendedor, y si tiene dudas, llámenos."),
        ("nl", "De invoerrechten betaalt de afzender, niet u."),
        ("pt", "O vendedor paga os impostos que se apliquem à encomenda."),
        # In Spanish, only "si" is "if": "se" is a pronoun.
        ("es", "Los aranceles los paga el vendedor, como se indica en su pedido."),
        ("es", "Los aranceles los paga el vendedor, se lo confirmamos."),
    ],
)
def test_the_seller_paying_them_not_you_asks_nothing(lang: str, text: str) -> None:
    """ "Not you" after the seller paying them, a condition about something
    else, or a reflexive "se", or a Spanish one, is still the seller paying
    them: nothing asked, in the notice read whole too.
    """
    customs = _customs(f"{CLEARING_IN[lang]}\n{text}", "dhl", lang=lang)
    assert customs is not None
    assert not customs.payment
    whole = _notice(lang, f"{CLEARING_IN[lang]}\n{text}")
    assert whole is not None
    assert not whole.payment


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # A receipt for another parcel.
        (
            "Thank you for your payment for shipment 1234567802.\nYour other shipment "
            f"{DX} is held at customs.\nAmount due: EUR 9.60",
            DUE,
        ),
        (
            "Recebemos o pagamento da encomenda RR876543214PT.\nA sua encomenda "
            f"{RR} aguarda desalfandegamento.\nValor a pagar: 9,60 €",
            DUE,
        ),
        # A payment of part of it: what's left is due.
        (f"{HELD}\nWe received your payment of EUR 5.00.\nAmount due: EUR 4.60", LEFT),
        (
            f"{HELD}\nTotal: EUR 9.60\nAmount paid: EUR 5.00\nBalance due: EUR 4.60",
            LEFT,
        ),
        (f"{HELD}\nAmount due: EUR 9.60\nAmount paid: EUR 5.00", DUE),
        (
            f"{HELD_IN['de']}\nVielen Dank für Ihre Teilzahlung.\nOffener Betrag: 4,60 €",
            LEFT,
        ),
        (
            f"{HELD_IN['es']}\nHemos recibido un pago parcial de 5,00 €.\nImporte "
            "pendiente: 4,60 €",
            LEFT,
        ),
        (
            f"{HELD_IN['it']}\nGrazie per il pagamento parziale.\nImporto da pagare: "
            "4,60 €",
            LEFT,
        ),
        (
            f"{HELD_IN['nl']}\nBedankt voor uw betaling van € 5,00.\nOpenstaand "
            "bedrag: € 4,60",
            LEFT,
        ),
        (
            f"{HELD_IN['pt']}\nObrigado pelo pagamento parcial.\nValor em falta: 4,60 €",
            LEFT,
        ),
        # A receipt of all of it settles.
        (f"{HELD}\nWe received your payment of EUR 9.60.\nAmount due: EUR 9.60", PAID),
        (f"{HELD}\nTotal: EUR 9.60\nAmount paid: EUR 9.60", PAID),
        (
            f"{HELD}\nThank you for your payment of EUR 9.60.\nAmount due: EUR 0.00",
            PAID,
        ),
    ],
)
def test_settling_needs_a_receipt_of_these_charges(
    text: str, expected: CustomsDue
) -> None:
    """A receipt settles only this parcel's charges, and only all of them."""
    assert _customs(text, "dhl") == expected


def test_a_partial_payment_keeps_an_earlier_request() -> None:
    """After a partial payment, what's left stays asked for, by its day."""
    first = _customs("Amount due: EUR 9.60\nPlease pay by 18 December 2026.", "dhl")
    partial = _customs(
        f"{HELD}\nWe received your payment of EUR 5.00.\nAmount due: EUR 4.60", "dhl"
    )
    assert first is not None
    assert partial is not None
    merged = merge_customs(first, partial)
    assert (merged.payment, merged.amount, merged.pay_by, merged.settled) == (
        True,
        "4.60",
        date(2026, 12, 18),
        False,
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            f"Your shipment {DX} is in customs clearance.\nDuties and taxes: prepaid "
            "(DDP).\nPayment status: paid.",
            NOTHING_DUE,
        ),
        (
            f"Your parcel {DX} is in customs clearance.\nVAT was collected at checkout "
            "under IOSS.\nPayment method: card.",
            CustomsDue(),
        ),
        ("Pagamento do IVA: efetuado pelo vendedor (IOSS).", NOTHING_DUE),
        ("Pago de aranceles: realizado por el remitente (DDP).", NOTHING_DUE),
        ("Zahlungsart: vom Absender vorausbezahlt (DDP).", NOTHING_DUE),
        ("Paiement des droits : pris en charge par l'expéditeur (DDP).", NOTHING_DUE),
        ("Pagamento dei dazi: a carico del mittente (DDP).", NOTHING_DUE),
        ("Betaling invoerrechten: door de afzender (DDP).", NOTHING_DUE),
        ("O vendedor paga o IVA (IOSS); não precisa de fazer nada.", CustomsDue()),
        ("IVA pago na compra (IOSS).\nPagamento: não aplicável.", NOTHING_DUE),
        (
            "Duties and taxes: paid by the shipper (DDP).\nPayment: not required.",
            NOTHING_DUE,
        ),
        # Still to pay, it asks.
        (f"{HELD}\nPayment status: unpaid.", CustomsDue(payment=True)),
        (f"{HELD}\nPagamento: pendente.", CustomsDue(payment=True)),
    ],
)
def test_a_label_of_the_duties_says_nothing_is_due(
    text: str, expected: CustomsDue
) -> None:
    """ "Payment status: paid" or "Pagamento do IVA: efetuado pelo vendedor".

    A label of the payment or the duties with such a value says nothing is
    due from you; one of how to pay asks for nothing.
    """
    assert _customs(text, "dhl") == expected


@pytest.mark.parametrize(
    "text",
    [
        # Terms: you pay them.
        "Duties and taxes: paid by the receiver.",
        "Direitos e impostos: pagos pelo destinatário.",
        # A payment not made, or still to make by its day.
        "Payment: none received.",
        "Pagamento: efetuado até 18/12/2026.",
        "Pagamento: na entrega.",
        # Not paid yet.
        "As taxas aduaneiras ainda não foram pagas.",
        "I dazi non sono stati pagati.",
        "Die Einfuhrabgaben wurden noch nicht bezahlt.",
    ],
)
def test_paid_by_you_or_still_due_settles_nothing(text: str) -> None:
    """Only what says nothing is due from you settles; in doubt, it asks."""
    customs = _customs(f"{HELD}\n{text}", "dhl")
    assert customs is not None
    assert not customs.settled


DUTIES_EN = "Import duties and taxes: EUR 9.60"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # A table's row: what's due, then what was paid.
        (f"{HELD}\nAmount due EUR 9.60 Amount paid EUR 0.00", DUE),
        (f"{HELD_IN['de']}\nZu zahlen 9,60 € Bezahlt 0,00 €", DUE),
        (f"{HELD}\nAmount due EUR 9.60 Amount paid EUR 5.00", DUE),
        (f"{HELD}\nTotal EUR 9.60 Amount paid EUR 5.00 Balance due EUR 4.60", LEFT),
        # A label of something else, of what came, in part, or with a "but".
        (f"{HELD}\n{DUTIES_EN}\nShipping payment: paid", DUE),
        (f"{HELD}\n{DUTIES_EN}\nIOSS: not applicable", DUE),
        (f"{HELD}\n{DUTIES_EN}\nPayments received: none", DUE),
        (f"{HELD}\n{DUTIES_EN}\nPayment status: Paid (partial)", DUE),
        (
            f"{HELD}\n{DUTIES_EN}\nImport VAT: paid by the seller (IOSS), but customs "
            "duties of EUR 3.00 are payable.",
            CustomsDue(payment=True),
        ),
        # One charge paid, another asked for.
        (
            f"{HELD_IN['de']}\nDie Einfuhrumsatzsteuer wurde vom Verkäufer bezahlt, "
            "aber Sie müssen den Zoll bezahlen.\nZoll: 3,00 €",
            CustomsDue(payment=True, amount="3.00", currency="EUR"),
        ),
        (
            f"{HELD}\nThe import duties were paid by the seller, but not the VAT.\n"
            "Import VAT: EUR 4.46",
            CustomsDue(payment=True, amount="4.46", currency="EUR"),
        ),
        # Paid by you: terms of the shipment.
        (
            f"{HELD_IN['pt']}\nDireitos e impostos pagos pelo destinatário (DAP).\n"
            "Direitos aduaneiros: 9,60 €",
            DUE,
        ),
        # Charges for the shipping.
        (
            f"{HELD}\n{DUTIES_EN}\nThe charges for shipping have been paid by the "
            "sender.",
            DUE,
        ),
        (
            f"{HELD_IN['de']}\n{DUTIES_IN['de']}\nDie Kosten für den Versand wurden "
            "bereits bezahlt.",
            DUE,
        ),
        # Part of it paid, the rest without a label of what's due.
        (f"{HELD}\nWe received your payment of EUR 5.00.\nOutstanding: EUR 4.60", LEFT),
        (
            f"{HELD}\nThank you for your payment of EUR 5.00. EUR 4.60 remains due.",
            CustomsDue(payment=True),
        ),
        # Not received, or a request with a receipt's words.
        (f"{HELD}\nWe have not received your payment yet.\nAmount due: EUR 9.60", DUE),
        (
            f"{HELD_IN['es']}\nNo hemos recibido su pago.\nImporte a pagar: 9,60 €",
            DUE,
        ),
        (
            f"{HELD_IN['es']}\nRealice el pago a través de nuestra web.\nImporte a "
            "pagar: 9,60 €",
            DUE,
        ),
        (
            f"{HELD}\nThe import duties must be paid on our website.\nAmount due: EUR "
            "9.60",
            DUE,
        ),
        (f"{HELD}\nPayment received: none", CustomsDue()),
        # Paid on its day settles.
        (
            f"{HELD}\nAmount paid on 9 December 2026: EUR 9.60\nAmount due: EUR 9.60",
            PAID,
        ),
    ],
)
def test_a_request_reads_as_one_whatever_else_it_says(
    text: str, expected: CustomsDue
) -> None:
    """In doubt, it asks: only a receipt or nothing due from you settles."""
    assert _customs(text, "ctt" if RR in text else "dhl") == expected


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        (
            "en",
            f"Your shipment {DX} is in customs clearance: the import VAT is taken care "
            "of by the seller, but the import duties must be paid by you. Amount: EUR "
            "3.00",
        ),
        (
            "it",
            f"La spedizione {DX} è in sdoganamento: l'IVA è a carico del venditore, ma i "
            "dazi doganali devono essere pagati.",
        ),
        (
            "en",
            f"Your shipment {DX} is in customs clearance, the import charges for "
            "delivery have been paid by the sender, please pay the import VAT.",
        ),
        (
            "en",
            f"Pay the import duties for shipment {DX} online: after payment of the "
            "duties your shipment is ready for pickup at your DHL ServicePoint.",
        ),
        (
            "pt",
            f"Após o pagamento das taxas aduaneiras, a encomenda {RR} é entregue no "
            "prazo de 2 dias úteis.",
        ),
    ],
)
def test_a_hold_that_asks_stays_one(lang: str, text: str) -> None:
    """A request in the hold's sentence keeps it, whatever else was paid."""
    customs = _notice(lang, text)
    assert customs is not None
    assert customs.payment


@pytest.mark.parametrize(
    ("lang", "request_"),
    [
        ("en", "Settle the import charges online to release it."),
        ("pt", "Regularize os encargos aduaneiros no portal."),
        ("es", "Abone los aranceles en nuestra web."),
        ("de", "Begleichen Sie die Einfuhrabgaben online."),
        ("fr", "Réglez les droits en ligne."),
        ("it", "Salda i dazi online."),
        ("nl", "Voldoe de invoerrechten online."),
        ("en", "Clear your shipment online by paying the duties."),
        ("de", "Bitte überweisen Sie die Einfuhrabgaben."),
        ("nl", "Maak de invoerrechten over via de link hieronder."),
        ("es", "Ingrese el importe de los aranceles para liberar el envío."),
    ],
)
def test_a_request_in_other_words_asks(lang: str, request_: str) -> None:
    """Common words for paying, besides "pay", ask."""
    assert _customs(f"{HELD_IN[lang]} {request_}", "dhl") == CustomsDue(payment=True)


@pytest.mark.parametrize(
    ("lang", "text", "payment"),
    [
        (
            "en",
            f"Your shipment {DX} is awaiting payment of import duties.\n\nAmount due: "
            "EUR 9.60\n\nAfter payment of the duties and taxes, your shipment will be "
            "delivered within 2 days.",
            True,
        ),
        (
            "pt",
            f"A sua encomenda {RR}, enviada com portes pagos pelo vendedor, aguarda o "
            "pagamento de taxas aduaneiras.\n\nValor a pagar: 9,60 €",
            True,
        ),
        (
            "en",
            f"Your shipment {DX} is held at customs.\n\nThank you for your payment of "
            "the handling fee.\n\nAmount due: EUR 9.60 (import VAT)\n\nPay now.",
            True,
        ),
        (
            "pt",
            f"A sua encomenda {RR} aguarda desalfandegamento.\n\nO pagamento da sua "
            "outra encomenda foi recebido.\n\nValor a pagar: 9,60 €\n\nEfetue o "
            "pagamento no portal.",
            True,
        ),
        (
            "pt",
            f"A sua encomenda {RR} está em desalfandegamento.\n\nIVA pago na compra "
            "(IOSS).\n\nPagamento: não aplicável.",
            False,
        ),
        (
            "en",
            f"Your shipment {DX} is being cleared through customs.\n\nDuties and taxes: "
            "paid by the shipper (DDP).\n\nPayment: not required.",
            False,
        ),
    ],
)
def test_whole_notices_ask_only_for_what_is_due(
    lang: str, text: str, payment: bool
) -> None:
    """Whole notices: a hold asks whatever else they say was paid."""
    customs = _notice(lang, text)
    assert customs is not None
    assert customs.payment is payment
    assert customs.settled is not payment


def test_french_duties_and_taxes_are_a_customs_notice() -> None:
    """ "Droits et taxes" makes a customs notice without the word douane."""
    message = _news(
        "noreply@dhl.fr",
        "Droits et taxes pour 1234567891",
        "Votre envoi 1234567891 est en attente du paiement des droits et taxes."
        "\n\nMontant total : 15,30 €\n\nUne fois le paiement reçu, nous livrerons "
        "votre colis.",
    )
    verdict = SenderVerdict(domain="dhl.fr", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.CUSTOMS
    [shipment] = result.shipments
    assert shipment.customs is not None
    assert (shipment.customs.payment, shipment.customs.amount) == (True, "15.30")


def test_only_a_documented_payment_host_links() -> None:
    """Only a payment link on the carrier's own documented host is kept.

    Not a look-alike or a longer host, not a help page, never for a carrier
    without a documented host, and never a link from CTT's e-mail.
    """
    text = "Amount due: EUR 9.90. Please pay before delivery."
    pay = Link("https://del.dhl.com/PT/p/5830271941?token=TEST0000", "Pay now")
    for link in (
        Link("https://del.dhl.com.example.net/pay", "Pay now"),
        Link("https://xdel.dhl.com/pay", "Pay now"),
        Link("http://del.dhl.com/pay", "Pay now"),
        Link("https://dhlcctt.com/pay", "Pay now"),
        Link("https://del.dhl.com/PT/help", "Help"),
    ):
        due = _customs(text, "dhl", link)
        assert due is not None
        assert due.url is None
    due = _customs(text, "dhl", Link("https://del.dhl.com/PT/help", "Help"), pay)
    assert due is not None
    assert due.url == pay.url
    fedex = Link("https://www.fedex.com/fedextrack/?trknbr=TESTTRACK000", "Track")
    fedex_pay = Link("https://www.fedex.com/en-pt/billing/pay-duties.html", "Pagar")
    due = _customs(text, "fedex", fedex, fedex_pay)
    assert due is not None
    assert due.url == fedex_pay.url
    # FedEx's apex is its www host.
    apex = Link("https://fedex.com/en-pt/billing/pay-duties.html?x=TEST0", "Pagar")
    due = _customs(text, "fedex", apex)
    assert due is not None
    assert due.url == "https://www.fedex.com/en-pt/billing/pay-duties.html?x=TEST0"
    for other in ("https://fedex.com.example.net/pay", "https://xfedex.com/pay"):
        due = _customs(text, "fedex", Link(other, "Pay now"))
        assert due is not None
        assert due.url is None
    # A page that isn't for paying, even the only one, isn't the payment page.
    due = _customs(text, "fedex", fedex)
    assert due is not None
    assert due.url is None
    # A token's letters say nothing; spaces or line breaks in a link drop it.
    token = Link("https://del.dhl.com/PT/p/x?token=Q7helpZ", "Pay now")
    due = _customs(text, "dhl", token)
    assert due is not None
    assert due.url == token.url
    for broken in (
        "https://del.dhl.com/pay\r\nX-Evil: 1",
        "https://del.dhl.com/pay now",
    ):
        due = _customs(text, "dhl", Link(broken, "Pay now"))
        assert due is not None
        assert due.url is None
    for carrier in ("ctt", "ups", "dpd"):
        due = _customs(text, carrier, Link("https://p1.appserver.ctt.pt/x", "Pay"))
        assert due is not None
        assert due.url is None
    assert _customs(text, "seur") is None


def test_ups_changed_delivery_date_is_delayed() -> None:
    """A UPS notice that the delivery date changed is a delay with the new date."""
    message = MailMessage(
        message_id="<20261117093000.ef56@ups.com>",
        provider_id="test",
        provider="google",
        mailbox="alex@example.com",
        sender="mcinfo@ups.com",
        sender_name="UPS",
        subject="UPS Update: Your delivery date has changed",
        date=datetime(2026, 11, 17, 9, 30, tzinfo=UTC),
        text=(
            "Hello Alex Doe,\n"
            "Scheduled Delivery: Friday, 11/20/2026\n"
            "Tracking Number 1ZWMGWFD4777499550\n"
        ),
    )
    verdict = SenderVerdict(domain="ups.com", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "ups")
    assert result is not None
    assert result.kind is MailKind.DELAYED
    [shipment] = result.shipments
    assert shipment.tracking_number == "1ZWMGWFD4777499550"
    assert shipment.eta is not None
    assert shipment.eta.start == date(2026, 11, 20)


GERMAN_NOTICES = (
    ("dhl", "noreply@dhl.de", "DHL Paket", "00340434618273591202"),
    ("dpd", "noreply@dpd.de", "DPD", "01906123456789"),
    ("gls", "noreply@gls-group.eu", "GLS", "620417392859"),
    ("ups", "mcinfo@ups.com", "UPS", "1ZX4V2690345127862"),
)


def _german_notice(
    parser: str, sender: str, name: str, line: str, subject: str = "Ihre Sendung"
) -> MailMessage:
    return MailMessage(
        message_id=f"<20261127150000.{parser}@example.com>",
        provider_id="test",
        provider="google",
        mailbox="alex@example.com",
        sender=sender,
        sender_name=name,
        subject=subject,
        date=datetime(2026, 11, 27, 15, 0, tzinfo=UTC),
        text=f"Hallo Alex,\n\n{line}\n",
    )


@pytest.mark.parametrize(("parser", "sender", "name", "number"), GERMAN_NOTICES)
@pytest.mark.parametrize(
    "line",
    [
        "Ihre Sendung {n} wird am 30. November zugestellt.",
        "Ihre Sendung {n} wird am Montag, 30. November geliefert.",
        "Ihre Sendung {n} wird voraussichtlich am 30.11. zugestellt.",
    ],
)
def test_german_date_full_stop_keeps_a_delivery_ahead(
    parser: str, sender: str, name: str, number: str, line: str
) -> None:
    """A German date's own full stop doesn't end the sentence.

    "am 30. November" and "am 30.11." keep "wird" governing "zugestellt",
    so the delivery stays ahead instead of reading as done.
    """
    message = _german_notice(parser, sender, name, line.format(n=number))
    verdict = SenderVerdict(domain=sender.split("@")[1], authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, parser)
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.tracking_number == number
    assert shipment.eta is not None
    assert shipment.eta.start == date(2026, 11, 30)


@pytest.mark.parametrize(("parser", "sender", "name", "number"), GERMAN_NOTICES)
@pytest.mark.parametrize(
    "line",
    [
        "Ihre Sendung {n} wurde am 26.11. zugestellt.",
        "Ihre Sendung {n} wurde am 26. November zugestellt. Wird etwas vermisst,"
        " melden Sie sich.",
        # A capital after the date's full stop starts a new sentence, so
        # the question that follows doesn't take the delivery with it.
        "Ihre Sendung {n} wurde zugestellt am 26.11. Haben Sie Fragen? Wir helfen.",
        "Ihre Sendung {n} wurde am Do., 26.11. zugestellt.",
    ],
)
def test_german_past_delivery_with_a_date_stays_delivered(
    parser: str, sender: str, name: str, number: str, line: str
) -> None:
    """A delivery that happened stays delivered around a German date."""
    message = _german_notice(parser, sender, name, line.format(n=number))
    verdict = SenderVerdict(domain=sender.split("@")[1], authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, parser)
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.tracking_number == number


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        # The words after the date still belong to the sentence.
        ("Ihre Sendung {n} wurde abgeholt am 26. November beim Absender.", "shipped"),
        ("Ihre Sendung {n} wurde abgeholt am 26.11. beim Versender.", "shipped"),
        (
            "Ihre Sendung {n} wurde zugestellt am 26.11. in die Packstation 105.",
            "ready_for_pickup",
        ),
        # A year's full stop ends the sentence even before a month's name.
        (
            "Ihre Sendung {n} wurde zugestellt am Donnerstag, 26. November 2026."
            " November-Gutschein: Haben Sie schon bestellt?",
            "delivered",
        ),
    ],
)
def test_german_date_full_stop_keeps_the_rest_of_the_sentence(
    line: str, kind: str
) -> None:
    """The words after a German date are read with the status before it."""
    number = "00340434618273591202"
    message = _german_notice(
        "dhl", "noreply@dhl.de", "DHL Paket", line.format(n=number)
    )
    verdict = SenderVerdict(domain="dhl.de", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind(kind)


@pytest.mark.parametrize(("parser", "sender", "name", "number"), GERMAN_NOTICES)
@pytest.mark.parametrize(
    ("line", "day"),
    [
        ("Ihre Sendung {n} wird am Mi., 02.12. zugestellt.", date(2026, 12, 2)),
        ("Ihre Sendung {n} wird am 2. Dez. zugestellt.", date(2026, 12, 2)),
        ("Ihre Sendung {n} wird vsl. morgen zugestellt.", date(2026, 11, 28)),
        ("Ihre Sendung {n} wird u. U. erst morgen zugestellt.", date(2026, 11, 28)),
        (
            "Ihre Sendung {n} wird am 02.12. Ihrem Nachbarn zugestellt.",
            date(2026, 12, 2),
        ),
        ("Ihre Sendung {n} wird am 02.12. Vormittags zugestellt.", date(2026, 12, 2)),
        (
            "Ihre Sendung {n} wird am 02.12. Ihrer Packstation zugestellt.",
            date(2026, 12, 2),
        ),
    ],
)
def test_german_abbreviations_keep_a_delivery_ahead(
    parser: str, sender: str, name: str, number: str, line: str, day: date
) -> None:
    """A German abbreviation's full stop doesn't end the sentence.

    Nor does a date's full stop before a capitalised noun: "wird" still
    governs "zugestellt", so the delivery stays ahead with its day.
    """
    message = _german_notice(parser, sender, name, line.format(n=number))
    verdict = SenderVerdict(domain=sender.split("@")[1], authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, parser)
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.tracking_number == number
    assert shipment.eta is not None
    assert shipment.eta.start == day


@pytest.mark.parametrize(
    ("line", "day"),
    [
        ("Je pakket {n} wordt op wo. 2 dec. bezorgd.", date(2026, 12, 2)),
        ("Je pakket {n} wordt vnl. morgen bezorgd.", date(2026, 11, 28)),
        ("Je pakket {n} wordt evt. morgen bij de buren bezorgd.", date(2026, 11, 28)),
    ],
)
def test_dutch_abbreviations_keep_a_delivery_ahead(line: str, day: date) -> None:
    """A Dutch abbreviation's full stop doesn't end the sentence either."""
    number = "00340434618273591202"
    message = _german_notice(
        "dhl", "noreply@dhl.com", "DHL", line.format(n=number), subject="Je pakket"
    )
    verdict = SenderVerdict(domain="dhl.com", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.eta is not None
    assert shipment.eta.start == day


def test_capital_after_an_english_date_starts_a_new_sentence() -> None:
    """Only German nouns carry a sentence on past a date's full stop.

    In English, "Mon., Nov. 30." ends the sentence about the expected day,
    so "Delivered today" isn't read with "should arrive".
    """
    number = "1ZX4V2690345127862"
    message = _german_notice(
        "ups",
        "mcinfo@ups.com",
        "UPS",
        f"Your package {number} should arrive Mon., Nov. 30. Delivered today at 14:02.",
        subject="UPS Update",
    )
    verdict = SenderVerdict(domain="ups.com", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "ups")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


DHL_DE = SenderVerdict(domain="dhl.de", authenticated=True, known=True)
INTERNATIONAL = "CO402173968DE"


def _dhl_notice(
    body: str, subject: str = "Your DHL shipment", *, day: int = 4, hour: int = 9
) -> MailMessage:
    """Build a DHL e-mail of ``day`` December 2026, a Friday by default.

    It's sent at ``hour``:46 UTC, 10:46 in Berlin by default: a delivery
    told for a later time of its day is still to come.
    """
    return MailMessage(
        message_id="<20261204094600.intl@dhl.de>",
        provider_id="test",
        provider="google",
        mailbox="alex@example.com",
        sender="noreply@dhl.de",
        sender_name="DHL",
        subject=subject,
        date=datetime(2026, 12, day, hour, 46, tzinfo=UTC),
        text=f"Hello Alex,\n\n{body}\n",
    )


@pytest.mark.parametrize("subject", ["Your DHL shipment", "Ihre DHL Sendung"])
@pytest.mark.parametrize(
    "body",
    [
        pytest.param(
            "Sendungsnummer {n}\n\nElektronisch angekündigt ✓\nIn Transport ✓\n"
            "Zustellung\nZugestellt\n\n"
            "Die Sendung wurde in das Zielland weitergeleitet.",
            id="de",
        ),
        pytest.param(
            "Your shipment {n}\n\nShipment information received\nIn transit\n"
            "Out for delivery\nDelivered\n\n"
            "The shipment has arrived in the destination country.",
            id="en",
        ),
    ],
)
def test_progress_bar_steps_are_not_the_status(body: str, subject: str) -> None:
    """The step labels of a tracking bar don't tell where the parcel is."""
    message = _dhl_notice(body.format(n=INTERNATIONAL), subject)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.tracking_number == INTERNATIONAL


@pytest.mark.parametrize(
    "line",
    [
        "Your shipment {n} has been delivered to our delivery partner in Portugal.",
        "The shipment {n} has been delivered to the partner for final delivery.",
        "The shipment {n} was delivered to the destination country.",
        "Ihre Sendung {n} wurde an unseren Zustellpartner in Portugal zugestellt.",
        "Ihre Sendung {n} wurde dem Zustellpartner im Zielland zugestellt.",
        "Ihre Sendung {n} wurde nach Portugal zugestellt.",
        "Zugestellt an Partner: Ihre Sendung {n} wurde an CTT übergeben.",
    ],
)
def test_hand_over_to_a_partner_or_a_country_is_no_delivery(line: str) -> None:
    """A parcel "delivered" to a partner or a country goes on with them."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT


@pytest.mark.parametrize(
    "line",
    [
        "Your shipment {n} was delivered by our partner.",
        "Ihre Sendung {n} wurde von unserem Zustellpartner zugestellt.",
        "Ihre Sendung {n} wurde in Portugal zugestellt.",
        "Unser Partner hat Ihre Sendung {n} zugestellt.",
        "Ihre Sendung {n} wurde zugestellt.",
    ],
)
def test_delivery_by_a_partner_stays_delivered(line: str) -> None:
    """A delivery by a partner, or in a country, is still a delivery."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "It is expected to arrive in 4-5 business days delivered by our local"
        " delivery partner .",
        "Sie wird voraussichtlich in 4-5 Werktagen zugestellt von unserem lokalen"
        " Zustellpartner.",
    ],
)
def test_expected_delivery_by_a_partner_is_ahead(line: str) -> None:
    """ "Expected … delivered by" a partner, with no auxiliary, is to come."""
    message = _dhl_notice(f"Sendung {INTERNATIONAL}\n\n{line}")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.eta == eta("2026-12-10", until="2026-12-11")


@pytest.mark.parametrize(
    "line",
    [
        "Your shipment {n} is expected to arrive tomorrow, delivered by our partner at 10:00.",
        "Tu envío {n} llegará mañana, entregado por nuestro colaborador.",
        "A sua encomenda {n} deverá chegar amanhã, entregue pelo nosso parceiro.",
    ],
)
def test_tomorrow_with_a_clock_is_still_forecast(line: str) -> None:
    """Tomorrow with a clock still means expected delivery, not delivered."""
    message = _dhl_notice(f"Sendung {INTERNATIONAL}\n\n{line.format(n=INTERNATIONAL)}")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.eta is not None
    assert shipment.eta.start == date(2026, 12, 5)


@pytest.mark.parametrize(
    "line",
    [
        "Your shipment {n} was expected on Monday and delivered by our partner today at 14:32.",
        "Expected: Monday 30 November · Delivered by DPD: today at 14:32 · Tracking {n}",
        "Erwartet: 03.12. · Zugestellt durch DPD: 04.12. um 14:32 Uhr. Sendung {n}",
    ],
)
def test_past_expected_delivery_with_a_clock_stays_delivered(line: str) -> None:
    """A dated delivery after a past expectation is a completed delivery.

    The e-mail is sent after the delivery's time.
    """
    message = _dhl_notice(f"{line.format(n=INTERNATIONAL)}", hour=16)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


def test_delivered_by_role_in_a_footer_is_not_a_delivery() -> None:
    """A footer role label "Delivered by" does not announce a completed step."""
    message = _dhl_notice(
        f"Shipped with Loja Exemplo · Delivered by DHL eCommerce · Tracking {INTERNATIONAL}"
    )
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind in (MailKind.SHIPPED, MailKind.IN_TRANSIT)


@pytest.mark.parametrize(
    "line",
    [
        "Expected: 3 December · Delivered by DPD on 5 December at 14:32 · Tracking {n}",
        "Your shipment {n} was expected on Monday and delivered by our partner"
        " tomorrow at 14:32.",
        "Your shipment {n} was expected on Monday and delivered by our partner on"
        " Saturday.",
        "Erwartet am 03.12., zugestellt von DPD am 05.12. um 14:32 Uhr. Sendung {n}",
    ],
)
def test_delivery_on_a_later_day_is_a_forecast(line: str) -> None:
    """Delivered by someone tomorrow, or after the e-mail's day, is to come.

    The e-mail is Friday 4 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Erwartet am 02.12., zugestellt von DPD am 03.12. Sendung {n}",
        "Expected: 2 December · Delivered by DPD on 3 December · Tracking {n}",
        "Erwartet am 03.12., zugestellt von DPD am 04.12. um 08:10 Uhr. Sendung {n}",
        "Your shipment {n} was expected on Monday and delivered by our partner on"
        " 3 December at 14:32.",
    ],
)
def test_delivery_before_the_mails_day_needs_no_clock(line: str) -> None:
    """Delivered by someone before the e-mail's day, or on it at a time, is a delivery.

    On the e-mail's day without a time, it's still to come (see
    ``test_a_delivery_told_with_who_brings_it_is_to_come``).
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


# Any expected day, for a forecast whose day depends on business days.
ANY_DAY = "any"


@pytest.mark.parametrize(
    ("line", "start"),
    [
        # No day, in news that the parcel is on its way or was sent.
        ("Your order has been dispatched. Delivered by DPD. Tracking {n}", None),
        ("Your shipment {n} is on its way, delivered by our partner.", None),
        # A time to come in days.
        ("Your shipment {n} is delivered by DPD within 2 days.", date(2026, 12, 5)),
        ("A sua encomenda {n} é entregue pelos CTT em 2 a 3 dias úteis.", ANY_DAY),
        ("Tu envío {n} es entregado por SEUR en 24-48 horas.", ANY_DAY),
        ("Entregue pelos CTT em 24 horas. Envio {n}", ANY_DAY),
        ("Delivered by DPD in 24 hours. Tracking {n}", ANY_DAY),
        ("Zugestellt von DHL innerhalb von 24 Stunden. Sendung {n}", ANY_DAY),
        ("Livré par DPD sous 48 h. Colis {n}", ANY_DAY),
        ("Consegnato da DHL entro 24 ore. Spedizione {n}", ANY_DAY),
        ("Bezorgd door DPD binnen 24 uur. Zending {n}", ANY_DAY),
        # The e-mail's own date, or a part of its day, without a time.
        ("Delivered by DPD on 4 December. Tracking {n}", date(2026, 12, 4)),
        ("Zugestellt von DPD am 04.12. Sendung {n}", date(2026, 12, 4)),
        ("Delivered by DPD this morning. Tracking {n}", date(2026, 12, 4)),
        ("Tracking {n}\n\nDelivered by:\nDPD\nDate: today", None),
        # Without who brings it.
        ("Delivered on Monday.\n\nTracking {n}", date(2026, 12, 7)),
        ("Zugestellt am Montag.\n\nSendung {n}", date(2026, 12, 7)),
        # After an arrival at a depot.
        (
            "Arrived at local depot \u2013 delivered by DPD on Monday. Tracking {n}",
            date(2026, 12, 7),
        ),
        (
            "Chegou ao centro operacional, entregue pela DPD na segunda-feira."
            " Envio {n}",
            date(2026, 12, 7),
        ),
        (
            "Ha llegado a la delegación, entregado por SEUR el lunes. Envío {n}",
            date(2026, 12, 7),
        ),
        (
            "Im Depot angekommen, zugestellt von DPD am Montag. Sendung {n}",
            date(2026, 12, 7),
        ),
        (
            "Arrivato al deposito, consegnato da DPD lunedì. Spedizione {n}",
            date(2026, 12, 7),
        ),
        (
            "Aangekomen in het depot, bezorgd door DPD op maandag. Zending {n}",
            date(2026, 12, 7),
        ),
        # Another event's date after a time window.
        (
            "Delivered by DPD on Monday between 10:49 and 11:49, ordered on"
            " 30 November. Tracking {n}",
            date(2026, 12, 7),
        ),
        # A weekday placed in a month or before a day: no day of its own.
        ("Delivered by DPD on the last Monday before Christmas. Tracking {n}", None),
        ("Zugestellt von DPD am letzten Montag des Monats. Sendung {n}", None),
        # A time later than the e-mail's, 10:46 in Berlin.
        ("Delivered by DPD on Friday at 14:32. Tracking {n}", date(2026, 12, 4)),
        ("Delivered by DPD today at 2pm. Tracking {n}", date(2026, 12, 4)),
    ],
)
def test_a_delivery_told_with_who_brings_it_is_to_come(
    line: str, start: date | str | None
) -> None:
    """In doubt, a delivery told without a fact of its own is still to come (#36).

    Who brings it, with no day, in news that the parcel is on its way; a
    time to come in days; the e-mail's own date, a part of its day or "Date:
    today", without a time; a bare participle dated only by a weekday; a
    delivery after an arrival at a depot; a time window with another
    event's date; a weekday placed in a month or before a day, which gives
    no day; and a time later than the e-mail's. The e-mail is Friday 4
    December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    [shipment] = result.shipments
    if start is None:
        assert shipment.eta is None
    elif start != ANY_DAY:
        assert shipment.eta is not None
        assert shipment.eta.start == start


@pytest.mark.parametrize(
    "line",
    [
        "Delivered by DPD. Signed for by Alex. Tracking {n}",
        "Delivered on Monday at 08:10.\n\nTracking {n}",
        "Your shipment {n} was delivered on Monday.",
        "Delivered last Monday.\n\nTracking {n}",
        "Delivered to your neighbour on Monday.\n\nTracking {n}",
        "Delivered on Thursday.\n\nTracking {n}",
        "Delivered by DPD today at 08:10. Tracking {n}",
        "Delivered by DPD yesterday. Tracking {n}",
        "Your shipment {n} was delivered by DPD within 2 days of dispatch.",
        "Zugestellt am Montag um 08:10 Uhr an Ihren Nachbarn.\n\nSendung {n}",
    ],
)
def test_a_delivery_told_with_a_fact_of_its_own_stays_one(line: str) -> None:
    """A delivery told with who took it, a time, a past day or a past auxiliary stays one.

    So does one dated by yesterday's weekday without its agent, and one
    whose next sentence says who signed for it. The e-mail is Friday 4
    December's, 10:46 in Berlin.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


def test_who_signed_for_it_keeps_a_delivery_under_a_coming_subject() -> None:
    """Under a subject that says the parcel is on its way, a signature next keeps it."""
    message = _dhl_notice(
        f"Delivered by DPD. Signed for by Alex. Tracking {INTERNATIONAL}",
        "Your shipment is on its way",
    )
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


def test_a_delivery_told_with_who_brings_it_is_to_come_under_a_coming_subject() -> None:
    """A subject that says the parcel was sent makes "Delivered by DPD." who brings it."""
    message = _dhl_notice(
        f"Delivered by DPD.\n\nTracking {INTERNATIONAL}",
        "Your order has been dispatched",
    )
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    ("subject", "body", "kind"),
    [
        (
            "Sendungsstatus: Zugestellt",
            "Sendung {n}\n\nElektronisch angekündigt ✓\nUnterwegs ✓\nIn Zustellung",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Your parcel has been delivered",
            "Your shipment {n} is out for delivery today.",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Your parcel has been delivered",
            "Your shipment {n} is on its way. Delivered by DPD on Monday.",
            MailKind.IN_TRANSIT,
        ),
    ],
)
def test_a_delivered_subject_over_an_earlier_stage_waits_for_the_user(
    subject: str, body: str, kind: MailKind
) -> None:
    """A subject that says delivered over a text of an earlier stage waits in Needs review.

    A tracking bar that stops at "In Zustellung", or news that the parcel is
    out for delivery or on its way: the text tells no delivery (#36). It
    waits as the text's stage.
    """
    message = _dhl_notice(body.format(n=INTERNATIONAL), subject)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is kind
    assert NOTE_KINDS_DIFFER in result.notes
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    "body",
    [
        "Sendung {n}\n\nElektronisch angekündigt ✓\nUnterwegs ✓\nIn Zustellung ✓"
        "\nZugestellt ✓",
        "Your shipment {n} was out for delivery this morning and was delivered at"
        " 08:10.",
        "Your shipment {n} was delivered today at 08:10.\n\nFollow your shipments"
        " on their way in the DHL app.",
        "Your shipment {n} was delivered.\n\nShipped with Example Shop \u00b7"
        " Delivered by DHL",
        "Sendung {n}\n\nAuftrag erteilt ✓\nUnterwegs ✓\nIn Zustellung ✓\nErledigt ✓",
        "Sendung {n}\n\n02.12. Versandt\n03.12. Unterwegs\n04.12. 08:10 Erledigt",
    ],
)
def test_a_delivered_subject_over_a_delivery_stays_one(body: str) -> None:
    """A text that tells the delivery too, or a bar that ends with it, keeps it.

    So does a footer about parcels in general or of roles, which names no
    parcel, a bar whose last step is in words the parsers don't read
    ("Erledigt"), and a dated history, whose newest step may be such a
    step.
    """
    message = _dhl_notice(
        body.format(n=INTERNATIONAL), "Your parcel has been delivered"
    )
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    assert NOTE_KINDS_DIFFER not in result.notes


@pytest.mark.parametrize(
    ("body", "collect_by"),
    [
        (
            "Ihre Sendung {n} wurde an unseren Partner Kiosk Sonne zugestellt, wo Sie"
            " sie bis 10.12. abholen können.",
            date(2026, 12, 10),
        ),
        (
            "Ihr Paket {n} wurde an unseren Partner Paketshop Exemplo übergeben."
            " Abholbar bis 24.12.",
            date(2026, 12, 24),
        ),
    ],
)
@pytest.mark.parametrize("subject", ["Ihre DHL Sendung", "Ihre Sendung ist unterwegs"])
def test_a_german_pickup_point_named_as_a_partner_waits_there(
    subject: str, body: str, collect_by: date
) -> None:
    """A pickup point named as a partner, with a day to collect it by, waits there (#36)."""
    message = _dhl_notice(body.format(n=INTERNATIONAL), subject)
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is MailKind.READY_FOR_PICKUP
    assert result.confidence >= CONFIDENCE_APPLY
    [shipment] = result.shipments
    assert shipment.collect_by == collect_by


@pytest.mark.parametrize(
    ("body", "collect_by"),
    [
        (
            "Ihre Sendung {n} wurde an unseren Partner Kiosk Sonne zugestellt, wo Sie"
            " sie bis 10.12. abholen können.",
            date(2026, 12, 10),
        ),
        ("Your shipment {n} was delivered to the parcel locker.", None),
        ("Ihre Sendung {n} wurde in die Packstation zugestellt.", None),
    ],
)
def test_a_delivered_subject_over_a_pickup_point_waits_there(
    body: str, collect_by: date | None
) -> None:
    """A subject that says delivered over a delivery to a pickup point waits there.

    The subject's delivery is to that point, and the user still collects
    the parcel there.
    """
    message = _dhl_notice(body.format(n=INTERNATIONAL), "Ihr Paket wurde zugestellt")
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is MailKind.READY_FOR_PICKUP
    assert NOTE_KINDS_DIFFER not in result.notes
    assert result.confidence >= CONFIDENCE_APPLY
    [shipment] = result.shipments
    assert shipment.collect_by == collect_by


@pytest.mark.parametrize(
    "body",
    [
        "Ihre Sendung {n} wurde an DHL übergeben.",
        "Ihre Sendung {n} wurde an unseren Partner Paketshop Exemplo übergeben.",
    ],
)
def test_a_hand_over_without_a_day_to_collect_stays_a_dispatch(body: str) -> None:
    """A hand-over to a carrier, or to a point without the user collecting it there, is sent."""
    message = _dhl_notice(body.format(n=INTERNATIONAL), "Ihre DHL Sendung")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.SHIPPED


_DELIVERED_SUBJECTS = ("Your shipment has been delivered", "Ihre DHL Sendung")


@pytest.mark.parametrize("subject", _DELIVERED_SUBJECTS)
@pytest.mark.parametrize(
    "body",
    [
        "Your shipment {n} was delivered to the parcel locker and collected at 08:40.",
        "Your shipment {n} was delivered to the parcel locker and picked up at 08:40.",
        "Your shipment {n} was delivered to the parcel locker. Collected today at"
        " 08:40.",
        "Your shipment {n} was delivered to the DHL Service Point and picked up by"
        " the receiver on 4/12 at 08:40.",
        "Your shipment {n} was delivered to the locker and collected by you on 4/12"
        " at 08:40.",
        "Your shipment {n} was delivered to the parcel locker on 3/12 and collected"
        " on 4/12 at 08:40.",
        "Your shipment {n} was delivered to the parcel locker on 3/12. Picked up on"
        " 4/12.",
        "A sua encomenda {n} foi entregue no Cacifo Exemplo e recolhida por si hoje"
        " às 08:40.",
        "A sua encomenda {n} foi entregue no Cacifo Exemplo e levantada hoje às 08:40.",
        "Tu envío {n} ha sido entregado en el punto de recogida Exemplo y recogido"
        " hoy a las 08:40.",
        "Tu envío {n} ha sido entregado en el punto Pickup Exemplo y retirado hoy a"
        " las 08:40.",
        "Ihre Sendung {n} wurde in die Packstation 123 zugestellt und am 4.12. um"
        " 08:40 Uhr abgeholt.",
        "Votre colis {n} a été livré au point relais Exemplo et retiré aujourd'hui à"
        " 08:40.",
        "Votre colis {n} a été livré au point relais Exemplo. Retiré le 4/12 à 08:40.",
        "Votre colis {n} a été livré au point relais Exemplo et récupéré"
        " aujourd'hui à 08:40.",
        "La tua spedizione {n} è stata consegnata al punto di ritiro Exemplo e"
        " ritirata oggi alle 08:40.",
        "Je pakket {n} is bezorgd bij het afhaalpunt Exemplo en vandaag om 08:40"
        " opgehaald.",
    ],
)
def test_a_parcel_collected_at_its_pickup_point_was_delivered(
    subject: str, body: str
) -> None:
    """A delivery to a pickup point that the text says was then collected is a delivery.

    In the 7 languages, with or without a time, under a delivered subject
    or another: the pickup point's wait is over.
    """
    message = _dhl_notice(body.format(n=INTERNATIONAL), subject)
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is MailKind.DELIVERED
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    "body",
    [
        "Your shipment {n} was delivered to the pickup point.\n\nStatus: Collected",
        "Ihre Sendung {n} wurde in die Packstation 123 zugestellt.\n\nStatus: Abgeholt",
        "A sua encomenda {n} foi entregue no Cacifo Exemplo.\n\nEstado: Levantada",
        "A sua encomenda {n} foi entregue no Cacifo Exemplo.\n\nEstado: Recolhida",
        "Tu envío {n} ha sido entregado en el punto Pickup Exemplo.\n\nEstado: Recogido",
        "Votre colis {n} a été livré au point relais Exemplo.\n\nStatut : Retiré",
        "Votre colis {n} a été livré au point relais Exemplo.\n\nStatut : Récupéré",
        "La tua spedizione {n} è stata consegnata al Fermopoint Exemplo.\n\nStato:"
        " Ritirata",
        "Je pakket {n} is bezorgd bij het DPD Pickup-punt Exemplo.\n\nStatus:"
        " Opgehaald",
        "A sua encomenda {n} foi entregue no Cacifo Exemplo e recolhida hoje às 08:40.",
    ],
)
def test_a_status_label_or_a_carriers_word_leaves_a_pickup_to_review(
    body: str,
) -> None:
    """A status label's collection never confirms a delivered subject (#36).

    After a delivery to a pickup point, "Status: Collected" in the 7
    languages, and Portuguese "recolhida" without a cue that the user took
    it: the parcel waits there, in Needs review.
    """
    message = _dhl_notice(
        body.format(n=INTERNATIONAL), "Your shipment has been delivered"
    )
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is MailKind.READY_FOR_PICKUP
    assert NOTE_KINDS_DIFFER in result.notes
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("body", "kind"),
    [
        (
            "Your shipment {n} was delivered to the pickup point.\n\nStatus: Collected",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "Ihre Sendung {n} wurde in die Packstation 123 zugestellt.\n\n"
            "Status: Abgeholt",
            MailKind.READY_FOR_PICKUP,
        ),
        # Earlier releases read these words as the user's collection.
        (
            "A sua encomenda {n} foi entregue no Cacifo Exemplo.\n\nEstado: Levantada",
            MailKind.DELIVERED,
        ),
        (
            "Votre colis {n} a été livré au point relais Exemplo.\n\nStatut : Récupéré",
            MailKind.DELIVERED,
        ),
    ],
)
def test_a_status_label_s_collection_doesn_t_undo_a_later_stage(
    body: str, kind: MailKind
) -> None:
    """A collection read as where the journey starts gives no status over a wait (#36)."""
    message = _dhl_notice(body.format(n=INTERNATIONAL), "Ihre DHL Sendung")
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is kind


@pytest.mark.parametrize(
    "body",
    [
        "Votre colis {n} a été retiré du point relais et sera retourné à l'expéditeur.",
        "Votre colis {n} a été retiré du point relais car le délai de retrait est"
        " dépassé.",
        "A sua encomenda {n} foi retirada do cacifo por ter expirado o prazo de"
        " levantamento.",
        "Tu envío {n} ha sido retirado del punto de recogida y será devuelto al"
        " remitente.",
        "La tua spedizione {n} è stata ritirata dal punto di ritiro e sarà"
        " restituita al mittente.",
        "La tua spedizione {n} è stata ritirata dal Fermopoint per mancato ritiro.",
        "Il tuo reso {n} è stato ritirato presso il Fermopoint Edicola Esempio.",
        "Votre retour {n} a été récupéré au point relais Tabac du Centre.",
        "A sua devolução {n} foi recolhida no cacifo.",
        "A encomenda {n} que enviou foi recolhida no Ponto CTT Papelaria Sol e segue"
        " para o destinatário.",
        "A sua encomenda {n} foi recolhida hoje às 14:25 no Cacifo CTT Bloco B.",
        "Je pakket {n} is opgehaald uit het pakketpunt Exemplo.",
    ],
)
def test_returns_expiries_and_drop_offs_aren_t_collections(body: str) -> None:
    """A collection whose sentence names a return, an expiry, the way back, a
    parcel the user sent, the parcel going on or a withdrawal is no delivery (#36).

    So is Portuguese "recolhida" without a cue of the user's.
    """
    message = _dhl_notice(body.format(n=INTERNATIONAL), "Ihre DHL Sendung")
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    "body",
    [
        "Vous avez retiré votre colis {n} du casier aujourd'hui à 08h40.",
        "Recolheu a sua encomenda {n} no Ponto CTT Papelaria Sol hoje às 10:12.",
        "A sua encomenda {n} foi recolhida por si no Cacifo CTT Avenida hoje às 10:12.",
        "Votre colis {n} a été retiré au point relais Tabac du Centre aujourd'hui"
        " à 10h12.",
    ],
)
def test_a_users_cue_keeps_a_collection(body: str) -> None:
    """The user's own collection stays a delivery, out of a locker too (#36)."""
    message = _dhl_notice(body.format(n=INTERNATIONAL), "Ihre DHL Sendung")
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is MailKind.DELIVERED
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize("subject", _DELIVERED_SUBJECTS)
@pytest.mark.parametrize(
    ("body", "collect_by"),
    [
        (
            "Ihre Sendung {n} wurde in die Packstation 123 zugestellt. Sie kann bis"
            " 10.12. abgeholt werden.",
            date(2026, 12, 10),
        ),
        (
            "Ihre Sendung {n} wurde in die Packstation 123 zugestellt. Sie muss bis"
            " 10.12. abgeholt werden.",
            date(2026, 12, 10),
        ),
        (
            "Your shipment {n} was delivered to the parcel locker and can be"
            " collected until 10 December.",
            date(2026, 12, 10),
        ),
        (
            "Your shipment {n} was delivered to the parcel locker and is ready to be"
            " picked up until 10 December.",
            None,
        ),
        (
            "A sua encomenda {n} foi entregue no Cacifo Exemplo e pode ser levantada"
            " até 10/12.",
            date(2026, 12, 10),
        ),
        (
            "Tu envío {n} ha sido entregado en el punto Pickup Exemplo y puede ser"
            " recogido hasta el 10/12.",
            date(2026, 12, 10),
        ),
        (
            "Votre colis {n} a été livré au point relais Exemplo et peut être retiré"
            " jusqu'au 10/12.",
            date(2026, 12, 10),
        ),
        (
            "Your shipment {n} was delivered to the parcel locker. It hasn't been"
            " collected yet.",
            None,
        ),
        (
            "Ihre Sendung {n} wurde in die Packstation zugestellt und noch nicht"
            " abgeholt.",
            None,
        ),
        (
            "Your shipment {n} was delivered to the parcel locker. If not collected"
            " by 10 December, it will be returned.",
            date(2026, 12, 10),
        ),
        (
            "A sua encomenda {n} foi entregue no Cacifo Exemplo. Caso não seja"
            " levantada até 10/12, será devolvida.",
            date(2026, 12, 10),
        ),
        (
            "Tu envío {n} ha sido entregado en el punto de recogida Exemplo. Fecha"
            " límite de recogida: 10/12.",
            date(2026, 12, 10),
        ),
        (
            "Your shipment {n} was delivered to the parcel locker. It was picked up"
            " by our courier from the sender on 1/12.",
            None,
        ),
    ],
)
def test_a_parcel_still_to_collect_at_its_pickup_point_waits_there(
    subject: str, body: str, collect_by: date | None
) -> None:
    """A collection that's possible, still to come, denied or the carrier's keeps the wait.

    "Sie muss bis 10.12. abgeholt werden" gives the day to collect it by,
    as "kann … abgeholt werden" does, and "Fecha límite de recogida" names
    no collection.
    """
    message = _dhl_notice(body.format(n=INTERNATIONAL), subject)
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is MailKind.READY_FOR_PICKUP
    assert result.confidence >= CONFIDENCE_APPLY
    [shipment] = result.shipments
    assert shipment.collect_by == collect_by


@pytest.mark.parametrize(
    ("subject", "body", "kind"),
    [
        (
            "Sendungsstatus: Zugestellt",
            "Ihre Sendung {n} ist heute in Zustellung.\nSendungsverlauf: Abgeholt >"
            " Unterwegs > In Zustellung",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Sendungsstatus: Zugestellt",
            "Ihre Sendung {n}\nAbgeholt\nUnterwegs\nIn Zustellung",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Sendungsstatus: Zugestellt",
            "Ihre Sendung {n} wurde abgeholt und ist unterwegs zu Ihnen.",
            MailKind.IN_TRANSIT,
        ),
        (
            "Sendungsstatus: Zugestellt",
            "Ihre Sendung {n} wurde gestern beim Absender abgeholt und ist heute in"
            " Zustellung.",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Your shipment has been delivered",
            "Your shipment {n} was collected from the sender yesterday and is out for"
            " delivery today.",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Your shipment has been delivered",
            "Shipment {n}\nCollected\nIn transit\nOut for delivery",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Encomenda entregue",
            "A sua encomenda {n} foi recolhida pelo nosso estafeta e está hoje em"
            " distribuição.",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Envío entregado",
            "Tu envío {n} ha sido recogido en origen y está hoy en reparto.",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Votre colis a été livré",
            "Colis {n}\nPris en charge\nEn transit\nEn cours de livraison",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Votre colis a été livré",
            "Colis {n}\nStatut : Pris en charge",
            MailKind.SHIPPED,
        ),
        (
            "Your shipment has been delivered",
            "Shipment {n}\n03/12 18:00 Collected\n04/12 07:30 Out for delivery",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Sendungsstatus: Zugestellt",
            "Sendung {n}\n04.12. 07:30 In Zustellung\n03.12. 18:00 Abgeholt",
            MailKind.OUT_FOR_DELIVERY,
        ),
    ],
)
def test_a_carriers_collection_leaves_a_delivered_subject_over_an_earlier_stage(
    subject: str, body: str, kind: MailKind
) -> None:
    """The carrier's collection, a bar's step or a list's line confirms no delivery.

    "Abgeholt" in a bar or a list is where the journey started, and so is
    a collection from the sender, by a courier, at the origin, or with no
    one and nowhere: the body's earlier stage waits for the user (#36). A
    status label's value and a bar's last step count as they are, and a
    dated history by its newest step, oldest or newest first.
    """
    message = _dhl_notice(body.format(n=INTERNATIONAL), subject)
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is kind
    assert NOTE_KINDS_DIFFER in result.notes
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("subject", "body"),
    [
        (
            "Sendungsstatus: Zugestellt",
            "Sie haben Ihre Sendung {n} heute um 08:40 in der Filiale abgeholt.",
        ),
        (
            "Encomenda entregue",
            "A sua encomenda {n} foi levantada hoje às 08:40 no Ponto CTT Exemplo.",
        ),
        (
            "Your shipment has been delivered",
            "You collected your shipment {n} from the Service Point today at 08:40.",
        ),
        (
            "Your shipment has been delivered",
            "Your shipment {n} was collected from the parcel locker today at 08:40.",
        ),
    ],
)
def test_the_users_collection_confirms_a_delivered_subject(
    subject: str, body: str
) -> None:
    """The user's collection, or one at a pickup point the sentence names, is the delivery."""
    message = _dhl_notice(body.format(n=INTERNATIONAL), subject)
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is MailKind.DELIVERED
    assert NOTE_KINDS_DIFFER not in result.notes
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    "body",
    [
        "Your shipment {n} was collected from the sender yesterday.",
        "A sua encomenda {n} foi recolhida pelo nosso estafeta.",
        "Tu envío {n} ha sido recogido en origen.",
        "Votre colis {n} a été enlevé chez l'expéditeur hier.",
        "Ihre Sendung {n} wurde abgeholt und ist unterwegs zu Ihnen.",
        "Je pakket {n} is opgehaald en is onderweg naar je.",
        "Ihre Sendung {n}\nStatus: Abgeholt",
        "Pakket {n}\nOpgehaald\nOnderweg\nIn bezorging",
        "Sendung {n}\n03.12. 18:00 Abgeholt\n04.12. 07:30 In Zustellung",
    ],
)
def test_a_collection_that_isnt_the_users_is_no_delivery(body: str) -> None:
    """The carrier's collection, a step, a status or a history's line isn't one (#36).

    With no one and nowhere ("wurde abgeholt und ist unterwegs"), the
    sender, a courier or the origin, a collection starts the journey.
    """
    message = _dhl_notice(body.format(n=INTERNATIONAL), "Ihre DHL Sendung")
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    "body",
    [
        "Levantou a sua encomenda {n} no Ponto CTT Papelaria Sol hoje às 08:40.",
        "Tu envío {n} fue recogido en la oficina de Correos Exemplo hoy a las 08:40.",
        "Vous avez retiré votre colis {n} au Relais Pickup Tabac du Centre"
        " aujourd'hui à 08h40.",
        "Votre colis {n} a été retiré aujourd'hui à 08h40.",
    ],
)
def test_the_users_collection_is_a_delivery(body: str) -> None:
    """The user's collection, or one at a place the sentence names, is the delivery.

    French "retirer", as Portuguese "levantar", is only the user's.
    """
    message = _dhl_notice(body.format(n=INTERNATIONAL), "Ihre DHL Sendung")
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is MailKind.DELIVERED
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize("subject", ["Ihre DHL Sendung", "Ihr Paket wurde zugestellt"])
@pytest.mark.parametrize(
    ("body", "collect_by", "point"),
    [
        (
            "Ihre Sendung {n} wurde an unseren Partner Kiosk Sonne zugestellt. Sie"
            " können sie dort bis zum 10.12. abholen.",
            date(2026, 12, 10),
            "Kiosk Sonne",
        ),
        (
            "Ihre Sendung {n} wurde an unseren Partner Kiosk Sonne zugestellt."
            " Abholung bis 10.12.",
            date(2026, 12, 10),
            "Kiosk Sonne",
        ),
        (
            "Ihre Sendung {n} wurde an unseren Partner Kiosk Sonne zugestellt. Bitte"
            " holen Sie sie bis 10.12. ab.",
            date(2026, 12, 10),
            "Kiosk Sonne",
        ),
        (
            "Ihre Sendung {n} wurde an unseren Partner Tabakladen Mond zugestellt."
            " Sie kann dort bis 10.12.2026 abgeholt werden.",
            date(2026, 12, 10),
            "Tabakladen Mond",
        ),
        (
            "Ihr Paket {n} wurde an unseren Partner Kiosk Sonne übergeben. Sie können"
            " es dort bis 10.12. abholen.",
            date(2026, 12, 10),
            "Kiosk Sonne",
        ),
        (
            "Ihr Paket {n} wurde an unseren Partner Paketshop Exemplo zugestellt, wo"
            " Sie es bis 10.12. abholen können.",
            date(2026, 12, 10),
            "Paketshop Exemplo",
        ),
        (
            "Your shipment {n} was delivered to our partner Papelaria Sol. Collect it"
            " by 10 December.",
            date(2026, 12, 10),
            "Papelaria Sol",
        ),
        (
            "Your shipment {n} was delivered to our partner Papelaria Sol. You can"
            " collect it there until 10 December.",
            date(2026, 12, 10),
            "Papelaria Sol",
        ),
        (
            "Ihre Sendung {n} wurde heute in die Packstation 123 eingeliefert. Bitte"
            " holen Sie sie bis 10.12.2026 ab.",
            date(2026, 12, 10),
            "Packstation 123",
        ),
    ],
)
def test_a_partner_or_point_with_a_day_to_collect_waits_there(
    subject: str, body: str, collect_by: date, point: str
) -> None:
    """Delivered or handed over to a partner or a point, with a day to collect it by, it waits.

    The rest of the sentence or the next gives the day, and the partner's
    name is the pickup point: in doubt, not in hand.
    """
    message = _dhl_notice(body.format(n=INTERNATIONAL), subject)
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is MailKind.READY_FOR_PICKUP
    assert result.confidence >= CONFIDENCE_APPLY
    [shipment] = result.shipments
    assert shipment.collect_by == collect_by
    assert shipment.pickup_point == point


@pytest.mark.parametrize(
    ("body", "kind"),
    [
        (
            "Ihre Sendung {n} wurde an unseren Partner Kiosk Sonne zugestellt und"
            " heute um 08:40 Uhr abgeholt.",
            MailKind.DELIVERED,
        ),
        (
            "Ihre Sendung {n} wurde an unseren Partner Kiosk Sonne zugestellt. Sie"
            " können sie dort bis zum 10.12. abholen. Sie haben sie heute um 08:40"
            " Uhr abgeholt.",
            MailKind.DELIVERED,
        ),
        (
            "Ihre Sendung {n} wurde an unseren Partner in Portugal übergeben. Die"
            " weitere Zustellung erfolgt durch CTT.",
            MailKind.SHIPPED,
        ),
        (
            "Your shipment {n} was delivered to our partner. Our partner CTT will"
            " deliver it within 2 days.",
            MailKind.IN_TRANSIT,
        ),
        ("Ihre Sendung {n} wurde in der Filiale eingeliefert.", None),
    ],
)
def test_a_partner_without_a_wait_leaves_its_reading(
    body: str, kind: MailKind | None
) -> None:
    """A partner's collection, one who delivers it on, or a hand-in alone makes no wait."""
    message = _dhl_notice(body.format(n=INTERNATIONAL), "Ihre DHL Sendung")
    result = parse_message(message, DHL_DE, LISBON)
    assert result.kind is not MailKind.READY_FOR_PICKUP
    if kind is not None:
        assert result.kind is kind


@pytest.mark.parametrize(
    "line",
    [
        "Your shipment {n} was delivered to Portugal today at 14:32. Our local"
        " delivery partner CTT will deliver it within 2 days.",
        "Your shipment {n} was delivered to Portugal today at 14:32. CTT will"
        " deliver it within 2 days.",
    ],
)
def test_delivery_to_a_country_then_a_partner_to_come_is_no_delivery(
    line: str,
) -> None:
    """A partner delivering it in the next sentence makes "today" a hand-over."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


def test_delivery_to_a_country_then_thanks_stays_delivered() -> None:
    """Another sentence without a delivery to come leaves the delivery."""
    message = _dhl_notice(
        f"Your shipment {INTERNATIONAL} was delivered to Portugal today at 14:32."
        " Thank you for choosing DHL."
    )
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Tu envío {n} fue entregado a nuestro socio local, que te lo entregó hoy a"
        " las 14:32.",
        "A sua encomenda {n} foi entregue ao nosso parceiro local, que a entregou"
        " hoje às 14:32.",
    ],
)
def test_hand_over_then_delivered_to_you_is_a_delivery(line: str) -> None:
    """A partner that delivered it to the user today ends the hand-over."""
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject="Update")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Tu envío {n} fue entregado a nuestro socio local, que lo entregará mañana.",
        "A sua encomenda {n} foi entregue ao nosso parceiro local, que a entregará"
        " amanhã.",
    ],
)
def test_hand_over_then_a_delivery_to_come_is_no_delivery(line: str) -> None:
    """A partner's delivery still to come keeps the hand-over."""
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject="Update")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Tu envío {n} ha sido entregado a nuestro socio Tabacos Sol, donde puedes"
        " recogerlo hasta el 10/12.",
    ],
)
def test_hand_over_to_a_partner_to_collect_from_waits(line: str) -> None:
    """A partner the user collects the parcel from has it ready for pickup."""
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject="Update")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP


@pytest.mark.parametrize(
    "line",
    [
        "Ihre Sendung {n} wurde zugestellt von DPD heute um 11.05 Uhr.",
        "Ihre Sendung {n} wurde zugestellt von DPD heute um 14.12 Uhr.",
        "Zugestellt von DPD am 04.12. um 11.05 Uhr. Sendung {n}",
        "Je pakket {n}\nBezorgd door DHL: vandaag om 11.05 uur",
        "Your parcel {n} was delivered by our driver today at 11.05am.",
        "Your parcel {n} was delivered to Portugal today at 11.05am.",
        "A sua encomenda {n} foi entregue pelo estafeta na Rua Exemplo 12-1 hoje às"
        " 14:32.",
        "Ihre Sendung {n} wurde zugestellt von DPD am Morgen um 08:10 Uhr.",
    ],
)
def test_a_clock_or_an_address_is_no_later_day(line: str) -> None:
    """A clock written with a dot, a house number or "am Morgen" isn't a day to come.

    Today's words beat any number: "heute um 11.05 Uhr" isn't 11 May. The
    e-mail is sent after the delivery's time.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), hour=16)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n} was delivered by our driver on Saturday, 28 November at"
        " 11:20.",
        "Ihre Sendung {n}\nZugestellt von DPD am Samstag, 28.11., um 11:20 Uhr.",
        "A sua encomenda {n} foi entregue pelo estafeta no sábado, 28 de novembro,"
        " às 11:20.",
        "Your parcel {n} was delivered by our driver on Saturday.",
        "Your parcel {n} was delivered by our partner on Sunday at 09:10.",
    ],
)
def test_a_past_weekday_is_a_delivery(line: str) -> None:
    """A date beats its weekday, and after "was" a weekday is the last one.

    The e-mail is Friday 4 December's: Saturday and Sunday are last week's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Your order has been dispatched. Delivered by DPD on Tuesday. Parcel {n}.",
        "Your parcel {n} is on its way, delivered by our partner on Monday.",
        "Ihre Sendung {n} ist unterwegs, zugestellt durch unseren Partner am Montag.",
        "A sua encomenda {n} está a caminho, entregue pelo nosso parceiro na"
        " segunda-feira.",
        "Tu envío {n} está en camino, entregado por nuestro socio el lunes.",
        "Your parcel {n}\nExpected delivery: Monday\nDelivered by DPD on Tuesday at"
        " 14:32",
        "Your parcel {n} is in transit, delivered by our partner on Monday.",
        "Your parcel {n} arrives on Monday, delivered by our partner on Monday.",
        "Tu envío {n} llegará el lunes, entregado por nuestro socio el lunes.",
        "A sua encomenda {n} chegará na segunda-feira, entregue pelo nosso parceiro na"
        " segunda-feira.",
        "Your parcel {n} will arrive on Monday. Delivered by DPD on Monday.",
        "Your order #5502 has been dispatched. Delivered by DPD on Tuesday. Parcel {n}.",
        "Your order #5502 is on its way. Delivered by DPD on Tuesday. Parcel {n}.",
        "Planned delivery: Monday\nDelivered by DPD on Monday\nParcel {n}",
        "Geplante Zustellung: Montag\nZugestellt von DPD am Montag\nPaket {n}",
        "Monday is your delivery day. Delivered by DPD on Monday. Parcel {n}.",
    ],
)
def test_a_weekday_after_a_bare_participle_is_to_come(line: str) -> None:
    """ "Delivered by DPD on Tuesday", without "was", after words that the
    parcel is still to come, is a forecast.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Parcel {n}\nDelivered by Monday.",
        "Parcel {n}: get it delivered by Monday with DPD Predict.",
        "Paket {n}\nZugestellt bis Montag.",
        "Encomenda {n}\nEntregue até segunda-feira.",
        "Parcel: {n}\nDelivery day: Monday\nTime slot: 10:49 - 11:49\nDelivered by: DPD",
        "Parcel: {n}\nDelivered by: DPD\nDelivery day: Monday",
    ],
)
def test_a_deadline_or_an_agent_label_is_to_come(line: str) -> None:
    """ "Delivered by Monday" is a deadline, and "Delivered by: DPD" a label
    of who delivers: Monday is when it's expected.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    assert result.shipments[0].eta is not None
    assert result.shipments[0].eta.start == date(2026, 12, 7)


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n} has been delivered.\nDelivered by: DPD",
        "Parcel: {n}\nDelivered by: DPD today at 14:32",
        "Sendung {n}\nZugestellt von: DPD am 04.12. um 14:32 Uhr",
        "Encomenda {n} entregue até às 14:32 de hoje.",
        "Your parcel {n} was delivered by 3 December.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr an Ihre Adresse in Lissabon"
        " zugestellt.",
        "Parcel: {n}\nDelivered by: DPD at 14:32",
        "Parcel: {n}\nDelivered by: DPD\nDate: 04.12.2026, 14:32",
        "Parcel: {n}\nDelivered by: DPD\nDelivery date: 04/12/2026\nDelivery time: 14:32",
        "Waybill: {n}\nDelivered by: DHL Express\nSigned by: ALEX",
        "Waybill: {n}\nDelivered by: DHL Express\nReceived by: Alex",
        "Parcel: {n}\nDelivered by: Sam (driver)\nTime: 14:32",
        "Sendung: {n}\nZugestellt von: DHL\nEmpfangen von: Alex",
        "Sendung: {n}\nZugestellt von: DPD\nDatum: 04.12.2026 14:32 Uhr",
        "Encomenda: {n}\nEntregue por: DPD\nData de entrega: 04/12/2026 14:32",
        "Envío: {n}\nEntregado por: SEUR\nFecha: 04/12/2026\nHora: 14:32",
    ],
)
def test_a_dated_or_told_delivery_with_by_is_a_delivery(line: str) -> None:
    """A label of who delivered, dated or under a delivery, a clock after
    "até", a past date and a delivery to an address in a town stay deliveries,
    and so does a "Delivered by:" label among labels of a delivery: a date on
    or before the e-mail's, a time, a recipient or nothing more. The e-mail
    is sent after the delivery's time.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), hour=16)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n} was delivered to Portugal today at 14:32. It is now on its"
        " way to the local delivery depot.",
        "Your parcel {n} was delivered to Portugal today at 14:32.\n\nWhat happens"
        " next?\nOur partner CTT will deliver it within 2 days.",
        "Your parcel {n} was delivered to Spain today at 14:32. Track it on Correos'"
        " website with the same number.",
        "Ihre Sendung {n} wurde heute im Zielland Portugal zugestellt. Sie wird in 2"
        " Tagen bei Ihnen sein.",
        "A sua encomenda {n} foi entregue em Portugal hoje às 14:32. A entrega final"
        " é feita pelos CTT.",
        "A sua encomenda {n} foi entregue em Portugal hoje às 14:32 e será entregue"
        " pelos CTT em 2 dias.",
        "Tu envío {n} ha sido entregado en Portugal hoy a las 14:32. La entrega final"
        " la realiza nuestro socio local.",
        "Votre colis {n} a été livré au Portugal aujourd'hui à 14h32. La livraison"
        " finale est assurée par CTT.",
        "Your parcel {n} was delivered in Portugal today at 14:32. The last mile is"
        " handled by CTT.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr in Portugal zugestellt. Die Übergabe"
        " erfolgte am Morgen, die Zustellung an Sie erfolgt durch CTT.",
        "Votre colis {n} a été livré au Portugal aujourd'hui à 14h32. Il a été pris en"
        " charge par notre partenaire CTT.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr in Portugal zugestellt. Die Übergabe"
        " erfolgte am Morgen und die Zustellung an Sie erfolgt durch CTT.",
        "Your parcel {n} was delivered in Portugal today at 14:32. The handover was done"
        " by our hub and the final delivery is made by CTT.",
        "A sua encomenda {n} foi entregue em Portugal hoje às 14:32. A triagem foi feita"
        " e a entrega final é feita pelos CTT.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr in Portugal zugestellt. Die Zustellung"
        " übernimmt unser Partner CTT.",
    ],
)
def test_delivery_in_a_country_that_goes_on_is_no_delivery(line: str) -> None:
    """The next sentences, past a heading, tell who still brings it."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n} was delivered to Portugal today at 14:32 and signed for by"
        " Alex. Your second parcel will be delivered by CTT tomorrow.",
        "Your parcel {n} was delivered to Portugal today at 14:32. We will deliver"
        " your next order with the same care.",
    ],
)
def test_delivery_in_a_country_to_the_user_stays_delivered(line: str) -> None:
    """Someone who signed for it, or another order to come, leaves the delivery."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n} was delivered to the GLS depot in Lisbon today at 14:32.",
        "Your parcel {n} was delivered to the DPD hub in Portugal today at 14:32.",
        "Your parcel {n} was delivered to the sorting centre in Lisbon today at 14:32.",
        "Your parcel {n} was delivered to the delivery station today at 14:32.",
        "Your parcel {n} was delivered to the Amazon delivery station in Lisbon today at"
        " 14:32.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr an den Zustellstützpunkt zugestellt.",
        "A sua encomenda {n} foi entregue no centro de distribuição local hoje às 14:32.",
        "Tu envío {n} ha sido entregado en la delegación local hoy a las 14:32.",
        "Votre colis {n} a été livré à l'agence locale aujourd'hui à 14h32.",
        "Votre colis {n} a été livré au centre de distribution aujourd'hui à 14h32.",
        "La tua spedizione {n} è stata consegnata al centro di distribuzione oggi alle"
        " 14:32.",
        "Je pakket {n} is vandaag om 14:32 bezorgd in het distributiecentrum.",
        "Ihre Sendung {n} wurde gestern an die Post in Portugal zugestellt.",
        "A sua encomenda {n} foi entregue ao operador postal de destino hoje às 14:32.",
        "Tu envío {n} ha sido entregado al operador local en Portugal hoy a las 14:32.",
        "Votre colis {n} a été livré au transporteur local au Portugal aujourd'hui à"
        " 14h32.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr an die Zustellbasis in Lissabon"
        " zugestellt.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr an unseren Partner in Lissabon"
        " zugestellt.",
    ],
)
def test_hand_over_to_a_depot_or_a_local_carrier_is_no_delivery(line: str) -> None:
    """A depot, a hub, the destination's post or a local carrier take it on."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n}\nDelivered by DPD on Monday at 14:32",
        "Ihre Sendung {n}\nZugestellt von DPD am Montag um 14:32 Uhr",
        "A sua encomenda {n}\nEntregue pelo estafeta na segunda-feira às 14:32",
        "Tu envío {n}\nEntregado por SEUR el lunes a las 14:32",
        "Delivered by DPD on Monday at 14:32. Parcel {n}.\nHow was your delivery?",
        "Your parcel {n}\nDelivered by DPD on Monday at 14:32, as expected.",
        "Ihre Sendung {n}\nZugestellt von DPD am Montag um 14:32 Uhr\n\nDiese E-Mail"
        " wurde automatisch versandt.",
        "Your parcel {n}\nDelivered by DPD on Monday at 14:32. Your other parcel is on"
        " its way.",
        "Your parcel {n}\nDelivered by DPD on Monday at 14:32\n\nIf it didn't arrive,"
        " please contact us.",
        "Your parcel {n}\nDelivered by DPD on Monday at 14:32\n\nDid it arrive safely?"
        " Rate your delivery.",
        "A sua encomenda {n}\nEntregue pelo estafeta na segunda-feira às 14:32\n\nSe"
        " não recebeu a encomenda, deve contactar-nos.",
        "Delivered by DPD on Monday at 14:32. Parcel {n}. A returns label will arrive by"
        " e-mail.",
        "Delivered by DPD on Monday at 14:32. Parcel {n}. Your invoice will arrive by"
        " e-mail.",
        "Delivered by DPD on Monday at 14:32. Parcel {n}. Your refund will arrive within"
        " 5 days.",
        "Delivered by DPD on Monday at 14:32. Parcel {n}. Your order #5502 is still on"
        " its way.",
        "Zugestellt von DPD am Montag um 14:32 Uhr. Paket {n}. Die Rechnung kommt per"
        " E-Mail.",
        "Entregue pela DPD na segunda-feira às 14:32. Encomenda {n}. A fatura chegará"
        " por e-mail.",
        "Entregado por SEUR el lunes a las 14:32. Envío {n}. La factura llegará por"
        " correo electrónico.",
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_a_weekday_after_a_bare_participle_is_the_last_one(
    line: str, subject: str
) -> None:
    """With a time and without words that the parcel is still to come, a
    weekday is last week's.

    The subject, the e-mail's own footer, a comparison and another parcel
    don't tell it. The e-mail is Friday 4 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject=subject)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


def _table(*rows: tuple[str, str]) -> str:
    """Return the text of an HTML table of labels and values, as Parcels reads it."""
    cells = "".join(
        f"<tr><td>{label}</td><td>{value}</td></tr>" for label, value in rows
    )
    return html_to_text(f"<table>{cells}</table>")[0]


@pytest.mark.parametrize(
    ("line", "sent", "day"),
    [
        ("Parcel {n}\nDelivered by DPD on Monday.", 4, 7),
        ("Today's the day! Delivered by DPD on Thursday. Parcel {n}.", 10, 10),
        (
            "Delivered by DPD on Thursday, your driver Sam arrives 10:49\u201311:49."
            " Parcel {n}.",
            10,
            10,
        ),
        ("Delivered by DPD on Monday. Want it on another day? Parcel {n}.", 4, 7),
        ("Delivered by DPD on Monday. Want it on another day? Parcel {n}.", 7, 7),
        ("Encomenda {n}\nEntregue pela DPD na segunda-feira.", 4, 7),
        ("Envío {n}\nEntregado por SEUR el lunes.", 4, 7),
        ("Parcel {n}\nStatus: Delivered by DPD on Monday", 4, 7),
        (_table(("Parcel", "{n}"), ("Status", "Delivered by DPD on Monday")), 4, 7),
        (
            _table(
                ("Parcel", "{n}"), ("Delivered by", "DPD"), ("Delivery day", "Monday")
            ),
            4,
            7,
        ),
        ("Your parcel {n}\nDelivered by our partner on Sunday", 4, 6),
        ("Ihre Sendung {n}\nZugestellt durch unseren Partner am Dienstag", 4, 8),
        ("Parcel {n}\nDelivered by DPD today.", 4, 4),
        (
            _table(
                ("Parcel", "{n}"),
                ("Delivered by", "DPD"),
                ("Estimated delivery", "Monday at 14:32"),
            ),
            4,
            7,
        ),
    ],
)
def test_a_weekday_without_a_time_after_a_bare_participle_is_to_come(
    line: str, sent: int, day: int
) -> None:
    """Without a time or a past marker, a weekday is the coming one, today's
    included, and today is still to come: in doubt, not delivered.

    So too after a status label or in table cells ("Delivered by | DPD" over
    "Delivery day | Monday", or an estimate with a time), under a subject
    that tells nothing. The e-mails are of Friday 4, Monday 7 and Thursday
    10 December; the day named is the expected one.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), "Update", day=sent)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    expected = result.shipments[0].eta
    assert expected is not None
    assert expected.start == date(2026, 12, day)


@pytest.mark.parametrize(
    ("line", "day"),
    [
        ("Your parcel {n}\nDelivered by DPD on Monday.", 7),
        ("Your parcel {n}\nDelivered by DPD on Friday.", 4),
        ("A sua encomenda {n}\nEntregue pela DPD na segunda-feira.", 7),
        ("A sua encomenda {n}\nEntregue pelo estafeta na sexta-feira.", 4),
        ("As suas encomendas {n}\nEntregues pelos CTT na segunda-feira.", 7),
        ("Tus envíos {n}\nEntregados por SEUR el lunes.", 7),
        ("Tu envío {n}\nEntregado por SEUR el viernes.", 4),
        ("Ihre Sendung {n}\nZugestellt von DPD am Montag.", 7),
        ("Ihre Sendung {n}\nZugestellt durch DPD am Freitag.", 4),
        ("Votre colis {n}\nLivré par GLS lundi.", 7),
        ("Votre commande {n}\nLivrée par GLS lundi.", 7),
        ("Votre colis livré par GLS vendredi. Colis {n}.", 4),
        ("La tua spedizione {n}\nConsegnata da BRT lunedì.", 7),
        ("I tuoi pacchi {n}\nConsegnati da BRT lunedì.", 7),
        ("Il tuo pacco {n}\nConsegnato da BRT venerdì.", 4),
        ("Je pakket {n}\nBezorgd door PostNL op maandag.", 7),
        ("Je pakket {n}\nBezorgd door PostNL op vrijdag.", 4),
        ("Parcel: {n}\nDelivered by: DPD\nDelivery day: Friday", 4),
    ],
)
def test_a_bare_participle_without_a_time_is_to_come_in_every_language(
    line: str, day: int
) -> None:
    """A weekday ahead, or today's, without a time, is when it's expected.

    In every language, with feminine and plural forms, and in a label block
    without a time. The e-mail is Friday 4 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), "Update")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    expected = result.shipments[0].eta
    assert expected is not None
    assert expected.start == date(2026, 12, day)


@pytest.mark.parametrize(
    "line",
    [
        "Parcel {n}\nDelivered by DPD on Monday, ETA 14:00.",
        "Parcel {n}\nDelivered by DPD on Monday, earliest 2pm.",
        "Parcel {n}\nDelivered by DPD on Monday within a 1h window.",
        "Parcel {n}\nDelivered by DPD on Monday, driver ETA 10:49.",
        "Parcel {n}\nDelivered by DPD on Monday around noon.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira depois das 14:00.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira cerca das 14h.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira, previsivelmente às 14:00.",
        "Envío {n}\nEntregado por SEUR el lunes después de las 14:00.",
        "Envío {n}\nEntregado por SEUR el lunes sobre las 14:00.",
        "Envío {n}\nEntregado por SEUR el lunes alrededor de las 14:00.",
        "Sendung {n}\nZugestellt von DPD am Montag frühestens um 14 Uhr.",
        "Sendung {n}\nZugestellt von DPD am Montag gegen Mittag.",
        "Sendung {n}\nZugestellt von DPD am Montag, rund um die Uhr verfolgbar.",
        "Spedizione {n}\nConsegnato da DPD lunedì dopo le 14:00.",
        "Spedizione {n}\nConsegnato da DPD lunedì intorno alle 14:00.",
        "Pakket {n}\nBezorgd door DPD op maandag tegen 14:00.",
        "Pakket {n}\nBezorgd door DPD op maandag ongeveer om 14:00.",
        "Parcel {n}\nDelivered by DPD on Monday. If you're out, it will be left with"
        " your neighbour.",
        "Parcel {n}\nDelivered by DPD on Monday, or to your neighbour if you're out.",
        "Parcel {n}\nDelivered by DPD on Monday. Want it left with a neighbour?",
        "Parcel {n}\nDelivered by DPD on Monday. Parcels not signed for are returned.",
        "Parcel {n}\nDelivered by DPD on Monday. Choose a safe place.",
        "Parcel {n}\nDelivered by DPD on Monday. Customer service: 9:00 - 18:00.",
    ],
)
def test_a_guess_or_an_offer_keeps_a_bare_participle_to_come(line: str) -> None:
    """A guessed hour ("ETA 14:00", "después de las 14:00", "gegen Mittag"),
    hours that aren't a time ("rund um die Uhr"), a neighbour or a signature
    offered, asked or to come, and a service's hours don't date a delivery.

    The e-mail is Friday 4 December's: Monday is when it's expected.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), "Update")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    expected = result.shipments[0].eta
    assert expected is not None
    assert expected.start == date(2026, 12, 7)


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        (
            "Parcel {n}\nDelivered by DPD on Monday between 10:00 and 12:00.",
            eta("2026-12-07", "10:00", "12:00"),
        ),
        (
            "Parcel {n}\nDelivered by DPD. Your driver Sam arrives 10:49\u201311:49.",
            None,
        ),
        (
            "Parcel {n}\nDelivered by DPD on 4 December between 10:49 and 11:49.",
            eta("2026-12-04", "10:49", "11:49"),
        ),
    ],
)
def test_a_window_makes_a_bare_participle_a_forecast(
    line: str, expected: Eta | None
) -> None:
    """A time window in the participle's sentence, or in the next one when it
    gives no time, is a delivery to come, in that slot of the day it names,
    the e-mail's own too.

    The e-mail is Friday 4 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), "Update")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    assert [shipment.eta for shipment in result.shipments] == [expected]


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n} was delivered by DPD on Monday.",
        "Your parcel {n}\nDelivered by DPD on Monday at 14:32.",
        "Your parcel {n}\nDelivered by DPD on Monday at 2pm.",
        "Your parcel {n}\nDelivered by DPD on Friday at 08:10.",
        "Your parcel {n}\nDelivered by DPD last Monday.",
        "Your parcel {n}\nDelivered by DPD on Monday, 30 November.",
        "Your parcel {n}\nDelivered by DPD yesterday.",
        "A sua encomenda {n} foi entregue pela DPD na segunda-feira.",
        "A sua encomenda {n}\nEntregue pela DPD na segunda-feira às 14:32.",
        "A sua encomenda {n}\nEntregue pela DPD na segunda-feira passada.",
        "A sua encomenda {n}\nEntregue pela DPD ontem.",
        "Tu envío {n} ha sido entregado por SEUR el lunes.",
        "Tu envío {n}\nEntregado por SEUR el lunes a las 14:32.",
        "Tu envío {n}\nEntregado por SEUR el lunes pasado.",
        "Tu envío {n}\nEntregado por SEUR ayer.",
        "Ihre Sendung {n} wurde zugestellt von DPD am Montag.",
        "Ihre Sendung {n}\nZugestellt von DPD am Montag um 14:32 Uhr.",
        "Ihre Sendung {n}\nZugestellt von DPD am Montag um 14 Uhr.",
        "Ihre Sendung {n}\nZugestellt von DPD am vergangenen Montag.",
        "Ihre Sendung {n}\nZugestellt von DPD gestern.",
        "Votre colis {n} a été livré par GLS lundi.",
        "Votre colis livré par GLS lundi à 14h32. Colis {n}.",
        "Votre colis livré par GLS lundi dernier. Colis {n}.",
        "Votre colis livré par GLS hier. Colis {n}.",
        "La tua spedizione {n} è stata consegnata da BRT lunedì.",
        "La tua spedizione {n}\nConsegnata da BRT lunedì alle 14:32.",
        "La tua spedizione {n}\nConsegnata da BRT lunedì scorso.",
        "La tua spedizione {n}\nConsegnata da BRT ieri.",
        "Je pakket {n} is bezorgd door PostNL op maandag.",
        "Je pakket {n}\nBezorgd door PostNL op maandag om 14:32.",
        "Je pakket {n}\nBezorgd door PostNL afgelopen maandag.",
        "Je pakket {n}\nBezorgd door PostNL gisteren.",
        "Parcel {n}\nStatus: Delivered",
        "Parcel {n}\nStatus: Delivered on 04.12.2026",
        "Parcel {n}\nStatus: Delivered at 14:32",
        "Parcel: {n}\nDelivered by: DPD\nDelivery day: Friday\nTime: 08:10",
        _table(
            ("Parcel", "{n}"), ("Delivered by", "DPD"), ("Date", "04.12.2026, 08:10")
        ),
        "Your parcel {n}\nDelivered by DPD on Monday at 2 o'clock.",
        "Your parcel {n}\nDelivered by DPD on Monday at noon.",
        "A sua encomenda {n}\nEntregue pela DPD na segunda-feira às 14 horas.",
        "Tu envío {n}\nEntregado por SEUR el lunes a las 14 horas.",
        "Ihre Sendung {n}\nZugestellt von DPD am Montag um vierzehn Uhr.",
        "Votre colis livré par GLS lundi à quatorze heures. Colis {n}.",
        "La tua spedizione {n}\nConsegnata da BRT lunedì alle ore 14.",
        "Je pakket {n}\nBezorgd door PostNL op maandag om twee uur.",
        _table(
            ("Parcel", "{n}"),
            ("Delivered by", "DPD"),
            ("Delivery day", "Monday at 14:32"),
        ),
        _table(
            ("Encomenda", "{n}"),
            ("Entregue pela", "DPD"),
            ("Data de entrega", "segunda-feira, 14:32"),
        ),
        _table(
            ("Sendung", "{n}"),
            ("Zugestellt von", "DPD"),
            ("Zustelltag", "Montag um 14:32 Uhr"),
        ),
        _table(
            ("Envío", "{n}"),
            ("Entregado por", "SEUR"),
            ("Día de entrega", "lunes a las 14:32"),
        ),
    ],
)
def test_a_past_marker_or_a_time_keeps_a_bare_participle_delivered(line: str) -> None:
    """A past auxiliary, a time, in figures or in words, a date on or before
    the e-mail's day, a weekday placed in the past and yesterday tell a
    delivery.

    In every language, and after a status label, in a label block or in
    table cells, where a weekday with a time is the last one as in a
    sentence. The e-mail is Friday 4 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), "Update")
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Parcel {n}\nDelivered by DPD yesterday between 10:49 and 11:49.",
        "Parcel {n}\nDelivered by DPD last Monday between 10:49 and 11:49.",
        "Parcel {n}\nDelivered by DPD on 7 December between 10:49 and 11:49.",
        "Parcel {n}\nDelivered by DPD on Monday 7 December between 10:49 and 11:49.",
        "Parcel {n}\nDelivered by DPD yesterday.\n\nCustomer service: Monday to"
        " Friday, 9:00 - 18:00.",
        "Parcel {n}\nDelivered by DPD last Monday. Your next parcel arrives 10:49 -"
        " 11:49 on Friday.",
        "Encomenda {n}\nEntregue pela DPD ontem. Apoio ao cliente das 9h às 18h.",
        "Encomenda {n}\nEntregue pela DPD ontem.\n\nLinha de apoio: dias úteis, das"
        " 9:00 às 18:00.",
        "Encomenda {n}\nEntregue pela DPD a 7 de dezembro. Linha de apoio: 9:00 -"
        " 18:00.",
        "Encomenda {n}\nEntregue pela DPD ontem entre as 10:49 e as 11:49.",
        "Envío {n}\nEntregado por SEUR ayer. Atención al cliente de 9:00 a 18:00.",
        "Envío {n}\nEntregado por SEUR el 7 de diciembre. Horario de atención: de"
        " 9:00 a 18:00.",
        "Envío {n}\nEntregado por SEUR ayer entre las 10:49 y las 11:49.",
        "Sendung {n}\nZugestellt von DPD gestern. Unser Kundenservice ist von 9 bis"
        " 18 Uhr erreichbar.",
        "Sendung {n}\nZugestellt von DPD am 7. Dezember. Servicezeiten: 9:00 - 18:00"
        " Uhr.",
        "Sendung {n}\nZugestellt von DPD gestern zwischen 10:49 und 11:49 Uhr.",
        "Votre colis livré par GLS hier entre 10h49 et 11h49. Colis {n}.",
        "Spedizione {n}\nConsegnato da DPD ieri. Servizio clienti: 9:00 - 18:00.",
        "Spedizione {n}\nConsegnato da DPD ieri tra le 10:49 e le 11:49.",
        "Pakket {n}\nBezorgd door DPD gisteren. Klantenservice: 9:00 - 18:00.",
        "Pakket {n}\nBezorgd door DPD op 7 december. Klantenservice bereikbaar van"
        " 9:00 tot 18:00.",
        "Pakket {n}\nBezorgd door DPD gisteren tussen 10:49 en 11:49.",
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_a_past_day_beats_a_time_window(line: str, subject: str) -> None:
    """Yesterday, an earlier date or a weekday placed in the past, first after
    the agent, tell a delivery whatever time window comes, in its sentence
    or the next: a service's hours, another parcel's slot or the delivery's
    own. The e-mail is Thursday 10 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject, day=10)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    assert all(shipment.eta is None for shipment in result.shipments)


@pytest.mark.parametrize(
    "line",
    [
        "Parcel {n}\nDelivered by DPD today and signed for by Alex.",
        "Parcel {n}\nDelivered by DPD on Monday and signed for by Alex.",
        "Parcel {n}\nDelivered by DPD on Monday, left with your neighbour at no. 12.",
        "Parcel {n}\nDelivered by DPD on Monday, received by Alex.",
        "Encomenda {n}\nEntregue pela DPD hoje, assinado por Alex.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira ao seu vizinho do n.º 12.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira, recebida por Alex.",
        "Envío {n}\nEntregado por SEUR hoy, firmado por Alex.",
        "Envío {n}\nEntregado por SEUR el lunes a tu vecino del n.º 12.",
        "Envío {n}\nEntregado por SEUR el lunes, firmado por Alex.",
        "Sendung {n}\nZugestellt von DPD am Montag bei Ihrem Nachbarn.",
        "Sendung {n}\nZugestellt von DPD am Montag, entgegengenommen von Alex.",
        "Votre colis livré par DPD lundi, signé par Alex. Colis {n}.",
        "Spedizione {n}\nConsegnato da DPD lunedì al tuo vicino.",
        "Spedizione {n}\nConsegnato da DPD lunedì, firmato da Alex.",
        "Pakket {n}\nBezorgd door DPD op maandag bij de buren.",
        "Pakket {n}\nBezorgd door DPD op maandag, ontvangen door Alex.",
        "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nTrack all your"
        " parcels in the DPD app.",
        "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nYour other"
        " parcel is on its way.",
        "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nWe will"
        " deliver your next order with care.",
        "Parcel {n}\nDelivered by DPD on Monday, left with your neighbour at no."
        " 12.\n\nHow did we do? Rate your delivery.",
        "Parcel {n}\nDelivered by DPD on Monday, left with your neighbour at no."
        " 12.\n\nNext time, choose a safe place in the app.",
        "Parcel {n}\nDelivered by DPD on Monday, received by Alex.\n\nQuestions?"
        " We'll be happy to help.",
        "Envío {n}\nEntregado por SEUR hoy, firmado por Alex.\n\nTe avisaremos de tus"
        " próximos envíos.",
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_who_took_it_keeps_a_bare_participle_delivered(line: str, subject: str) -> None:
    """Someone who signed for it, received it or had it left with them, in the
    delivered sentence, tell it came, as a past auxiliary does, and so does
    the user's neighbour on a weekday: today and a weekday without a time
    stay a delivery. A neighbour today may be one to come (see
    test_a_neighbour_today_waits_for_review).

    In every language, under a subject that says it's on its way too, and
    next to everyday lines about other parcels, the app or help. The e-mail
    is Thursday 10 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject, day=10)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    assert all(shipment.eta is None for shipment in result.shipments)


def _expected_on(line: str, subject: str, day: int) -> None:
    """Assert a Thursday 10 December e-mail is no delivery, expected on ``day``."""
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject, day=10)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    expected = result.shipments[0].eta
    assert expected is not None
    assert expected.start == date(2026, 12, day)


@pytest.mark.parametrize(
    ("line", "day"),
    [
        ("Parcel {n}\nDelivered by DPD on Monday to you or your neighbour.", 14),
        (
            "Parcel {n}\nDelivered by DPD on Monday \u2013 neighbour delivery enabled.",
            14,
        ),
        ("Parcel {n}\nDelivered by DPD on Monday with photo proof of delivery.", 14),
        (
            "Parcel {n}\nDelivered by DPD on Monday. Our driver takes a delivery photo.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD on Monday. You'll get a photo of your delivery.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD on Monday to your door, a neighbour or a safe"
            " place.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD on Monday. We'll send you a delivery photo.",
            14,
        ),
        (
            "Today's the day! Delivered by DPD today, to you or a neighbour. Parcel {n}.",
            10,
        ),
        ("Encomenda {n}\nEntregue pela DPD na segunda-feira a si ou a um vizinho.", 14),
        (
            "Encomenda {n}\nEntregue pela DPD na segunda-feira, com comprovativo de"
            " entrega.",
            14,
        ),
        ("Envío {n}\nEntregado por SEUR el lunes a ti o a un vecino.", 14),
        ("Envío {n}\nEntregado por SEUR el lunes, con prueba de entrega.", 14),
        (
            "Envío {n}\nEntregado por SEUR el lunes. Recibirás una foto de la entrega.",
            14,
        ),
        (
            "Sendung {n}\nZugestellt von DPD am Montag, bei Abwesenheit an einen"
            " Nachbarn.",
            14,
        ),
        ("Sendung {n}\nZugestellt von DPD am Montag \u2013 auch an Nachbarn.", 14),
        ("Sendung {n}\nZugestellt von DPD am Montag. Mit Zustellfoto.", 14),
        (
            "Sendung {n}\nZugestellt von DPD am Montag. Sie erhalten ein Zustellfoto.",
            14,
        ),
        ("Spedizione {n}\nConsegnato da DPD lunedì con prova di consegna.", 14),
        (
            "Spedizione {n}\nConsegnato da DPD lunedì. Riceverai una foto della"
            " consegna.",
            14,
        ),
        ("Pakket {n}\nBezorgd door DPD op maandag, eventueel bij de buren.", 14),
        ("Pakket {n}\nBezorgd door DPD op maandag, bij afwezigheid bij de buren.", 14),
        ("Pakket {n}\nBezorgd door DPD op maandag. Met bezorgfoto.", 14),
        ("Pakket {n}\nBezorgd door DPD op maandag. Je ontvangt een bezorgfoto.", 14),
        (
            "Parcel {n}\nDelivered by DPD on Monday to your neighbour or a safe place.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD today to your neighbour at no. 12 or to a"
            " parcel shop.",
            10,
        ),
        ("Parcel {n}\nDelivered by DPD on Monday, not to your neighbour.", 14),
        (
            "Parcel {n}\nDelivered by DPD on Monday and left with a neighbour if"
            " needed.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD on Monday and we'll leave it with your"
            " neighbour at no. 12.",
            14,
        ),
        ("Parcel {n}\nDelivered by DPD on Monday, signed for on delivery.", 14),
        ("Parcel {n}\nDelivered by DPD on Monday \u2013 Signed For service.", 14),
        ("Parcel {n}\nDelivered by DPD on Monday and received by our local depot.", 14),
        ("Parcel {n}\nDelivered by DPD on Monday and left in your safe place.", 14),
        ("Envío {n}\nEntregado por SEUR el lunes a tu vecino o en tu buzón.", 14),
        ("Pakket {n}\nBezorgd door DPD op maandag bij jou of bij de buren.", 14),
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_who_may_take_it_keeps_a_bare_participle_to_come(
    line: str, day: int, subject: str
) -> None:
    """A neighbour or a safe place offered, as an option ("to you or your
    neighbour", "eventueel bij de buren", "auch an Nachbarn") or on absence
    ("bei Abwesenheit", "bij afwezigheid"), a photo or a proof of delivery, a
    signature service, a depot or a place it may be left at, and anything to
    come tell no delivery: the day is when it's expected.

    In every language. The e-mail is Thursday 10 December's.
    """
    _expected_on(line, subject, day)


@pytest.mark.parametrize(
    ("line", "day"),
    [
        (
            "Your parcel {n} is on its way.\nDelivered by DPD on Monday.\nOur driver"
            " takes a photo as proof of delivery.",
            14,
        ),
        (
            "Good news! Your parcel {n} is on its way.\nDelivered by DPD on Monday to"
            " you or a neighbour.\nTrack it in the DPD app.",
            14,
        ),
        (
            "Your parcel {n} is on its way.\nDelivered by DPD on Monday between 10:49"
            " and 11:49 to you or your neighbour.",
            14,
        ),
        (
            "Your parcel {n} is on its way.\nDelivered by DPD on Monday.\nYou'll see a"
            " photo of the delivery in the app.",
            14,
        ),
        (
            "Your parcel {n} is on its way.\nDelivered by DPD today to you or a"
            " neighbour.",
            10,
        ),
        (
            "A sua encomenda {n} está a caminho.\nEntregue pela DPD na segunda-feira,"
            " com comprovativo de entrega.",
            14,
        ),
        (
            "A sua encomenda {n} está a caminho.\nEntregue pela DPD hoje, a si ou a um"
            " vizinho.",
            10,
        ),
        (
            "Tu envío {n} está en camino.\nEntregado por SEUR el lunes, con prueba de"
            " entrega.",
            14,
        ),
        (
            "Tu envío {n} está en camino.\nEntregado por SEUR hoy a ti o a un vecino.",
            10,
        ),
        (
            "Ihr Paket {n} ist unterwegs.\nZugestellt von DPD am Montag, bei"
            " Abwesenheit an einen Nachbarn.\nMit Zustellfoto.",
            14,
        ),
        (
            "Ihr Paket {n} ist unterwegs.\nZugestellt von DPD am Montag.\nSie erhalten"
            " ein Zustellfoto.",
            14,
        ),
        (
            "Ihr Paket {n} ist unterwegs.\nZugestellt von DPD heute \u2013 auch an"
            " Nachbarn.",
            10,
        ),
        (
            "Il tuo pacco {n} è in viaggio.\nConsegnato da DPD lunedì, con prova di"
            " consegna.",
            14,
        ),
        (
            "Je pakket {n} is onderweg.\nBezorgd door DPD op maandag, bij afwezigheid"
            " bij de buren.",
            14,
        ),
        (
            "Je pakket {n} is onderweg.\nBezorgd door DPD op maandag.\nJe ontvangt een"
            " bezorgfoto.",
            14,
        ),
        (
            "Je pakket {n} is onderweg.\nBezorgd door DPD vandaag, eventueel bij de"
            " buren.",
            10,
        ),
        (
            "Your parcel {n} is on its way.\nDelivered by DPD on Monday and signed for"
            " by Alex.",
            14,
        ),
        (
            "We will deliver your parcel {n} today. Delivered by DPD today to your"
            " neighbour at no. 12.",
            10,
        ),
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_on_its_way_beats_who_may_take_it(line: str, day: int, subject: str) -> None:
    """An e-mail that says the parcel is on its way, or that it will be
    delivered, tells a delivery to come, whatever neighbour, signature,
    safe place, photo or proof of delivery it names.

    In every language. The e-mail is Thursday 10 December's.
    """
    _expected_on(line, subject, day)


@pytest.mark.parametrize(
    "line",
    [
        "Parcel {n}\nDelivered by DPD on Monday between 10:49 and 11:49 (shipped"
        " yesterday).",
        "Parcel {n}\nDelivered by DPD on Monday 14 December between 10:49 and 11:49,"
        " dispatched yesterday.",
        "Parcel {n}\nDelivered by DPD on Monday between 10:49 and 11:49, as last"
        " Monday.",
        "Parcel {n}\nDelivered by DPD on Monday, 10:49\u201311:49 \u2014 order of"
        " 07/12/2026.",
        "Your parcel {n} is on its way.\nDelivered by DPD on Monday between 10:49 and"
        " 11:49 (shipped yesterday).",
        "Your parcel {n} is on its way.\nDelivered by DPD on Monday, 10:49\u201311:49"
        " \u2014 order of 07/12/2026.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira entre as 10:49 e as 11:49,"
        " expedida ontem.",
        "Envío {n}\nEntregado por SEUR el lunes entre las 10:49 y las 11:49 (enviado"
        " ayer).",
        "Sendung {n}\nZugestellt von DPD am Montag zwischen 10:49 und 11:49 Uhr,"
        " versendet gestern.",
        "Spedizione {n}\nConsegnato da DPD lunedì tra le 10:49 e le 11:49, spedito"
        " ieri.",
        "Pakket {n}\nBezorgd door DPD op maandag tussen 10:49 en 11:49, gisteren"
        " verzonden.",
        "Parcel {n}\nDelivered by DPD on Monday for your order of 07/12/2026, between"
        " 10:49 and 11:49.",
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_another_events_day_doesnt_beat_a_window(line: str, subject: str) -> None:
    """Only the first day after the agent dates the delivery: a past day after
    it belongs to another event ("shipped yesterday", "order of
    07/12/2026"), and the window stays the slot of a delivery to come.

    In every language. The e-mail is Thursday 10 December's.
    """
    _expected_on(line, subject, 14)


@pytest.mark.parametrize(
    "line",
    [
        "Parcel {n}\nDelivered by DPD. Your slot, set by customer service: 10:49 -"
        " 11:49.",
        "Encomenda {n}\nEntregue pela DPD. O apoio ao cliente confirmou a janela:"
        " 10:49 - 11:49.",
        "Envío {n}\nEntregado por SEUR. Atención al cliente ha reservado tu franja:"
        " 10:49 - 11:49.",
        "Sendung {n}\nZugestellt von DPD. Ihr Zeitfenster laut Kundenservice: 10:49 -"
        " 11:49 Uhr.",
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_a_slot_from_customer_service_is_to_come(line: str, subject: str) -> None:
    """A delivery slot that customer service set or confirmed, in the next
    sentence, is a delivery to come.

    The e-mail is Thursday 10 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject, day=10)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Parcel {n}\nDelivered by DPD on Monday in the late morning or at midday.",
        "Parcel {n}\nDelivered by DPD on Monday at 2 o'clock or later.",
        "Parcel {n}\nDelivered by DPD on Monday at 2pm or later.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira, perto do meio-dia.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira, às 14 horas"
        " aproximadamente.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira, às 14:00 aproximadamente.",
        "Envío {n}\nEntregado por SEUR el lunes, a eso del mediodía.",
        "Envío {n}\nEntregado por SEUR el lunes a las catorce horas aprox.",
        "Sendung {n}\nZugestellt von DPD am Montag über Mittag.",
        "Sendung {n}\nZugestellt von DPD am Montag um 14 Uhr ungefähr.",
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_a_hedged_hour_is_a_guess(line: str, subject: str) -> None:
    """An hour with a hedge before or right after it, in words or figures, is
    a guess, not when the parcel came: "über Mittag", "perto do meio-dia",
    "at 2 o'clock or later", "às 14 horas aproximadamente".

    The e-mail is Thursday 10 December's.
    """
    _expected_on(line, subject, 14)


@pytest.mark.parametrize(
    ("line", "day"),
    [
        (
            "Parcel {n}\nDelivered by DPD on Monday and signed for by the recipient"
            " upon delivery.",
            14,
        ),
        ("Parcel {n}\nDelivered by DPD on Monday, signed for by the recipient.", 14),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by the recipient on"
            " delivery.",
            10,
        ),
        ("Parcel {n}\nDelivered by DPD on Monday, signed for by an adult only.", 14),
        (
            "Parcel {n}\nDelivered by DPD on Monday and signed for by Alex upon"
            " delivery.",
            14,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD na segunda-feira e assinado pelo"
            " destinatário no ato da entrega.",
            14,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD na segunda-feira, assinado apenas por um"
            " adulto.",
            14,
        ),
        (
            "Envío {n}\nEntregado por SEUR el lunes y firmado por el destinatario en la"
            " entrega.",
            14,
        ),
        ("Envío {n}\nEntregado por SEUR el lunes, firmado solo por un adulto.", 14),
        (
            "Sendung {n}\nZugestellt von DPD am Montag und vom Empfänger bei Zustellung"
            " unterschrieben.",
            14,
        ),
        (
            "Sendung {n}\nZugestellt von DPD am Montag, nur von Erwachsenen"
            " unterschrieben.",
            14,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD lunedì e firmato dal destinatario alla"
            " consegna.",
            14,
        ),
        ("Spedizione {n}\nConsegnato da DPD lunedì, firmato solo da un adulto.", 14),
        (
            "Pakket {n}\nBezorgd door DPD op maandag en bij bezorging getekend door de"
            " ontvanger.",
            14,
        ),
        (
            "Pakket {n}\nBezorgd door DPD op maandag, alleen getekend door een"
            " volwassene.",
            14,
        ),
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_a_signature_a_delivery_asks_for_is_to_come(
    line: str, day: int, subject: str
) -> None:
    """A signature told as a rule, at delivery or by an adult only, or by a role
    rather than someone ("the recipient", "o destinatário", "vom
    Empfänger"), tells how the parcel is to be delivered, not who took it.

    In every language. The e-mail is Thursday 10 December's.
    """
    _expected_on(line, subject, day)


@pytest.mark.parametrize(
    ("line", "day"),
    [
        ("Parcel {n}\nDelivered by DPD on Monday to the neighbour you chose.", 14),
        (
            "Parcel {n}\nDelivered by DPD on Monday to your neighbour at no. 5, as you"
            " chose.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD on Monday and received by your neighbour, as"
            " arranged.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD on Monday and received by your neighbour at"
            " no. 5 as you asked.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD on Monday, left with your neighbour at no. 5"
            " as you requested.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD on Monday, received by your concierge as"
            " agreed.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD today to your neighbour at no. 5 as you chose"
            " in the app.",
            10,
        ),
        (
            "Parcel {n}\nDelivered by DPD today to your neighbour at no. 5, as you"
            " chose.",
            10,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD na segunda-feira ao vizinho que indicou.",
            14,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD na segunda-feira ao seu vizinho do n.º 5,"
            " conforme escolheu.",
            14,
        ),
        ("Encomenda {n}\nEntregue pela DPD hoje ao vizinho que escolheu.", 10),
        ("Envío {n}\nEntregado por SEUR el lunes al vecino que indicaste.", 14),
        (
            "Envío {n}\nEntregado por SEUR el lunes a tu vecino del 5, como elegiste.",
            14,
        ),
        ("Sendung {n}\nZugestellt von DPD am Montag beim Nachbarn Ihrer Wahl.", 14),
        (
            "Sendung {n}\nZugestellt von DPD am Montag bei Ihrem Nachbarn Nr. 5, wie"
            " gewünscht.",
            14,
        ),
        ("Sendung {n}\nZugestellt von DPD heute beim Nachbarn Ihrer Wahl.", 10),
        (
            "Spedizione {n}\nConsegnato da DPD lunedì al tuo vicino che hai indicato.",
            14,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD lunedì al tuo vicino al n. 5, come"
            " scelto.",
            14,
        ),
        (
            "Pakket {n}\nBezorgd door DPD op maandag bij de buren die u hebt gekozen.",
            14,
        ),
        (
            "Pakket {n}\nBezorgd door DPD op maandag bij je buren op nr. 5, zoals"
            " gekozen.",
            14,
        ),
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_a_neighbour_the_user_chose_is_to_come(
    line: str, day: int, subject: str
) -> None:
    """A neighbour the user chose, asked for or arranged ("the neighbour you
    chose", "beim Nachbarn Ihrer Wahl", "ao vizinho que indicou", "as
    arranged") is where the parcel is to go, not who took it.

    In every language. The e-mail is Thursday 10 December's.
    """
    _expected_on(line, subject, day)


@pytest.mark.parametrize(
    "line",
    [
        'Parcel {n}\nDelivered by DPD on Monday with your note "leave with the'
        ' neighbour at no. 5".',
        'Parcel {n}\nDelivered by DPD on Monday with instruction "to your neighbour'
        ' at no. 5".',
        "Parcel {n}\nDelivered by DPD on Monday \u201cto your neighbour at no. 5\u201d.",
        "Parcel {n}\nDelivered by DPD on Monday, your note: 'signed for by Alex'.",
        "Encomenda {n}\nEntregue pela DPD na segunda-feira com a sua instrução"
        ' "deixar ao vizinho do n.º 5".',
        "Sendung {n}\nZugestellt von DPD am Montag mit Ihrer Anweisung „bei Ihrem"
        " Nachbarn abgeben“.",
        "Envío {n}\nEntregado por SEUR el lunes con tu nota «dejar a tu vecino del 5».",
        'Pakket {n}\nBezorgd door DPD op maandag met je instructie "afgeven bij de'
        ' buren".',
        'Spedizione {n}\nConsegnato da DPD lunedì con la tua nota "lasciare al tuo'
        ' vicino".',
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_a_quoted_instruction_is_to_come(line: str, subject: str) -> None:
    """Quoted words in the delivered sentence, a note's or an instruction's,
    never tell who took the parcel: 'with your note "leave with the
    neighbour at no. 5"'.

    In every language. The e-mail is Thursday 10 December's.
    """
    _expected_on(line, subject, 14)


@pytest.mark.parametrize(
    ("line", "day"),
    [
        (
            "Parcel {n}\nDelivered by DPD on Monday, signed for by the recipient. A"
            " signature is needed. Your slot: 10:49 - 11:49.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD today to your neighbour at no. 5.\nDelivery"
            " tomorrow between 10:49 and 11:49 for your second parcel.",
            10,
        ),
        (
            "Parcel {n}\nDelivered by DPD on Monday, signed for by Alex.\n\nThanks for"
            " choosing DPD.\n\nYour delivery window: 10:49 - 11:49.",
            14,
        ),
        (
            "Parcel {n}\nDelivered by DPD today to your neighbour at no. 5.\nDelivery"
            " tomorrow.",
            10,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD hoje, assinado por Alex.\nEntrega amanhã.",
            10,
        ),
        (
            "Sendung {n}\nZugestellt von DPD heute bei Ihrem Nachbarn.\nZustellung"
            " morgen.",
            10,
        ),
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_a_window_or_a_delivery_tomorrow_beats_who_took_it(
    line: str, day: int, subject: str
) -> None:
    """A time window or a delivery tomorrow anywhere in the e-mail, not only
    near the delivered sentence, tells a delivery to come, whoever the
    sentence says took it.

    The e-mail is Thursday 10 December's.
    """
    _expected_on(line, subject, day)


SECOND_INTERNATIONAL = "CO402173971DE"


@pytest.mark.parametrize(
    ("body", "first"),
    [
        (
            "Your order came in 2 parcels.\nParcel {a} was delivered yesterday and"
            " signed for by Alex.\nParcel {b} is on its way: delivered by DPD on"
            " Monday.",
            MailKind.DELIVERED,
        ),
        (
            "Parcel {a} was delivered today at 14:32.\nParcel {b}: delivered by DPD on"
            " Monday.",
            MailKind.DELIVERED,
        ),
        (
            "Parcel {a} was delivered today at 14:32.\nParcel {b}: delivery tomorrow.",
            MailKind.DELIVERED,
        ),
        (
            "Parcel {a}: delivered by DPD on Monday, left with your neighbour at no."
            " 12.\nParcel {b}: delivered by DPD on Monday.",
            MailKind.IN_TRANSIT,
        ),
        (
            "Parcel {a}: delivered by DPD today to your neighbour at no. 12.\nParcel"
            " {b}: delivered by DPD tomorrow between 10:49 and 11:49.",
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Encomenda {a}: foi entregue ontem às 14:32.\nEncomenda {b}: entregue pela"
            " DPD na segunda-feira.",
            MailKind.DELIVERED,
        ),
        (
            "Envío {a}: ha sido entregado hoy a las 14:32.\nEnvío {b}: entregado por"
            " SEUR el lunes.",
            MailKind.DELIVERED,
        ),
        (
            "Paket {a} wurde heute um 14:32 Uhr zugestellt.\nPaket {b}: zugestellt von"
            " DPD am Montag.",
            MailKind.DELIVERED,
        ),
    ],
)
@pytest.mark.parametrize("subject", ["Your parcels", "Update"])
def test_another_parcel_still_to_come_is_never_delivered(
    body: str, first: MailKind, subject: str
) -> None:
    """In an e-mail of two parcels, the one still to come is never delivered.

    A delivery keeps the number its sentences give when the other's sentence
    gives it a status or a day, and someone who took the first parcel
    doesn't count next to the other's delivery to come. The e-mail is
    Thursday 10 December's.
    """
    message = _dhl_notice(
        body.format(a=INTERNATIONAL, b=SECOND_INTERNATIONAL), subject, day=10
    )
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    kinds = {shipment.tracking_number: shipment.kind for shipment in result.shipments}
    assert kinds[INTERNATIONAL] is first
    assert kinds.get(SECOND_INTERNATIONAL) is not MailKind.DELIVERED


_ON_ITS_WAY = "Your parcel is on its way"


@pytest.mark.parametrize(
    ("line", "subject"),
    [
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nCustomer"
            " service: 9:00 - 18:00.",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nCustomer"
            " service: Monday to Friday, 9:00 - 18:00.",
            _ON_ITS_WAY,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD hoje no seu local seguro.",
            _ON_ITS_WAY,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD hoje ao seu vizinho do n.º 12.\n\nLinha"
            " de apoio: 9:00 - 18:00.",
            _ON_ITS_WAY,
        ),
        (
            "Envío {n}\nEntregado por SEUR hoy, firmado por Alex.\n\nAtención al"
            " cliente: de 9:00 a 18:00.",
            _ON_ITS_WAY,
        ),
        (
            "Sendung {n}\nZugestellt von DPD heute bei Ihrem Nachbarn.\n\nKundenservice:"
            " 9:00 - 18:00 Uhr.",
            _ON_ITS_WAY,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD oggi al tuo vicino.\n\nServizio clienti:"
            " 9:00 - 18:00.",
            _ON_ITS_WAY,
        ),
        (
            "Pakket {n}\nBezorgd door DPD vandaag bij de buren.\n\nKlantenservice: 9:00"
            " - 18:00.",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nWith DPD"
            " Predict you get a 1-hour window, 10:00 - 11:00 for example.",
            _ON_ITS_WAY,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD hoje ao seu vizinho do n.º 12.\n\nCom o"
            " DPD Predict recebe uma janela de 1 hora, por exemplo 10:00 - 11:00.",
            _ON_ITS_WAY,
        ),
        (
            "Envío {n}\nEntregado por SEUR hoy, firmado por Alex.\n\nCon SEUR Predict"
            " recibes una franja de 1 hora, por ejemplo 10:00 - 11:00.",
            _ON_ITS_WAY,
        ),
        (
            "Sendung {n}\nZugestellt von DPD heute bei Ihrem Nachbarn.\n\nMit DPD"
            " Predict erhalten Sie ein Zeitfenster von 1 Stunde, z. B. 10:00 - 11:00"
            " Uhr.",
            _ON_ITS_WAY,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD oggi al tuo vicino.\n\nCon DPD Predict"
            " ricevi una fascia di 1 ora, ad esempio 10:00 - 11:00.",
            _ON_ITS_WAY,
        ),
        (
            "Pakket {n}\nBezorgd door DPD vandaag bij de buren.\n\nMet DPD Predict"
            " krijg je een tijdvak van 1 uur, bijvoorbeeld 10:00 - 11:00.",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nYour next"
            " delivery is tomorrow.",
            _ON_ITS_WAY,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD hoje ao seu vizinho do n.º 12.\n\nA sua"
            " próxima entrega é amanhã.",
            _ON_ITS_WAY,
        ),
        (
            "Envío {n}\nEntregado por SEUR hoy, firmado por Alex.\n\nTu próxima"
            " entrega es mañana.",
            _ON_ITS_WAY,
        ),
        (
            "Sendung {n}\nZugestellt von DPD heute bei Ihrem Nachbarn.\n\nIhre nächste"
            " Zustellung ist morgen.",
            _ON_ITS_WAY,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD oggi al tuo vicino.\n\nLa tua prossima"
            " consegna è domani.",
            _ON_ITS_WAY,
        ),
        (
            "Pakket {n}\nBezorgd door DPD vandaag bij de buren.\n\nJe volgende"
            " bezorging is morgen.",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nWhat"
            ' customers say: "Delivered by DPD on Monday, as promised!"',
            _ON_ITS_WAY,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD hoje ao seu vizinho do n.º 12.\n\nO que"
            ' dizem os clientes: "Entregue pela DPD na segunda-feira, como prometido!"',
            _ON_ITS_WAY,
        ),
        (
            "Envío {n}\nEntregado por SEUR hoy, firmado por Alex.\n\nLo que dicen los"
            " clientes: «Entregado por SEUR el lunes, ¡como prometieron!»",
            _ON_ITS_WAY,
        ),
        (
            "Sendung {n}\nZugestellt von DPD heute bei Ihrem Nachbarn.\n\nDas sagen"
            " Kunden: „Zugestellt von DPD am Montag, wie versprochen!“",
            _ON_ITS_WAY,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD oggi al tuo vicino.\n\nCosa dicono i"
            ' clienti: "Consegnato da DPD lunedì, come promesso!"',
            _ON_ITS_WAY,
        ),
        (
            "Pakket {n}\nBezorgd door DPD vandaag bij de buren.\n\nWat klanten zeggen:"
            ' "Bezorgd door DPD op maandag, zoals beloofd!"',
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nShipped with"
            " Example Shop · Delivered by DPD",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nShipped with"
            " Example Shop · Delivered by DPD",
            "Update",
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\nYour predicted"
            " window was 10:49 - 11:49.",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nYour next"
            " parcel will be delivered tomorrow between 10:00 and 11:00.",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nYour next"
            " parcel will be delivered tomorrow between 10:00 and 11:00.",
            "Update",
        ),
        (
            "Parcel {n}\nDelivered by DPD today, received by Alex.\n\nNew: evening"
            " delivery slots 18:00 - 21:00.",
            _ON_ITS_WAY,
        ),
        (
            'Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\n"Arrived'
            ' between 10:00 and 11:00, great!" \u2013 Sam, Lisbon',
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex, the recipient.",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today to your safe place. See the photo"
            " below.",
            _ON_ITS_WAY,
        ),
        ("Sendung {n}\nZugestellt von DPD heute an Ihrem Ablageort.", _ON_ITS_WAY),
        # Its proof in the next sentence, any neighbour, a place it was left.
        (
            "Parcel {n}\nDelivered by DPD today. Photo proof of delivery attached.",
            _ON_ITS_WAY,
        ),
        ("Parcel {n}\nDelivered by DPD today to a neighbour.", _ON_ITS_WAY),
        ("Parcel {n}\nDelivered by DPD today, left at the door.", _ON_ITS_WAY),
        (
            "Encomenda {n}\nEntregue pela DPD hoje. Comprovativo de entrega em anexo.",
            _ON_ITS_WAY,
        ),
        ("Sendung {n}\nZugestellt von DPD heute an einen Nachbarn.", _ON_ITS_WAY),
        (
            "Pakket {n}\nBezorgd door DPD vandaag, achtergelaten bij de voordeur.",
            _ON_ITS_WAY,
        ),
        # A proof told as there already, in every language.
        (
            "Envío {n}\nEntregado por SEUR hoy. Adjuntamos la foto de la entrega.",
            _ON_ITS_WAY,
        ),
        (
            "Sendung {n}\nZugestellt von DPD heute. Das Zustellfoto finden Sie im"
            " Anhang.",
            _ON_ITS_WAY,
        ),
        (
            "Colis {n}\nLivré par DPD aujourd'hui. Photo de livraison jointe.",
            _ON_ITS_WAY,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD oggi. In allegato la foto della"
            " consegna.",
            _ON_ITS_WAY,
        ),
        (
            "Pakket {n}\nBezorgd door DPD vandaag. De bezorgfoto staat in de bijlage.",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today. See the photo proof of delivery in the"
            " app.",
            _ON_ITS_WAY,
        ),
        # A proof said to be there now.
        (
            "Parcel {n}\nDelivered by DPD today. Your photo proof of delivery is"
            " available in the app.",
            _ON_ITS_WAY,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD hoje. O comprovativo de entrega está"
            " disponível na app.",
            _ON_ITS_WAY,
        ),
        (
            "Sendung {n}\nZugestellt von DPD heute. Ihr Zustellfoto ist in der App"
            " verfügbar.",
            _ON_ITS_WAY,
        ),
        (
            "Envío {n}\nEntregado por SEUR hoy. La foto de la entrega está disponible"
            " en la app.",
            _ON_ITS_WAY,
        ),
        (
            "Colis {n}\nLivré par DPD aujourd'hui. La photo de livraison est disponible"
            " dans l'appli.",
            _ON_ITS_WAY,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD oggi. La foto della consegna è"
            " disponibile nell'app.",
            _ON_ITS_WAY,
        ),
        (
            "Pakket {n}\nBezorgd door DPD vandaag. De bezorgfoto is beschikbaar in de"
            " app.",
            _ON_ITS_WAY,
        ),
        # Portuguese "o" is "the" and English "of" a preposition, not "or".
        (
            "Encomenda {n}\nEntregue pela DPD hoje com o comprovativo de entrega.",
            _ON_ITS_WAY,
        ),
        ("Encomenda {n}\nEntregue pela DPD hoje, com o registo em foto.", _ON_ITS_WAY),
        (
            "Parcel {n}\nDelivered by DPD today, outside of your front door, photo"
            " attached.",
            _ON_ITS_WAY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today, at the side of the house (your safe"
            " place).",
            _ON_ITS_WAY,
        ),
    ],
)
def test_a_handover_today_read_as_to_come_waits_for_review(
    line: str, subject: str
) -> None:
    """A delivery today with someone who took it, a safe place or a photo in
    its sentence, read as one to come because of a time window, a delivery
    tomorrow or a delivery to come elsewhere, may well have come: the
    reading waits in Needs review, neither delivered nor out for delivery
    on its own, under a subject that says the parcel is on its way too.

    In every language. The e-mail is Thursday 10 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject, day=10)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("line", "subject", "kind"),
    [
        (
            "Parcel {n}\nDelivered by DPD today and signed for by Alex.\n\nCustomer"
            " service: 9:00 - 18:00.",
            "Your parcel has been delivered",
            MailKind.DELIVERED,
        ),
        (
            "Parcel {n}\nDelivered by DPD today to your safe place. See the photo"
            " below.",
            "Your parcel has been delivered",
            MailKind.DELIVERED,
        ),
        (
            "Parcel {n}\nDelivered by DPD today to you or your neighbour.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today to the neighbour you chose.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today. You'll get a photo proof of"
            " delivery once it's there.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today. Track it live in the app.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        # Any neighbour as an option is one to come.
        (
            "Envío {n}\nEntregado por SEUR hoy a ti o a un vecino.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD oggi a te o a un vicino.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Pakket {n}\nBezorgd door DPD vandaag bij jou of de buren.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        # A proof promised, a forecast's, in every language.
        (
            "Encomenda {n}\nEntregue pela DPD hoje. Receberá o comprovativo de entrega"
            " por e-mail.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Envío {n}\nEntregado por SEUR hoy. Recibirás la foto de la entrega por"
            " e-mail.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Sendung {n}\nZugestellt von DPD heute. Sie erhalten ein Zustellfoto per"
            " E-Mail.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Colis {n}\nLivré par DPD aujourd'hui. Vous recevrez la photo de livraison"
            " par e-mail.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Spedizione {n}\nConsegnato da DPD oggi. Riceverai la foto della consegna"
            " via e-mail.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Pakket {n}\nBezorgd door DPD vandaag. Je ontvangt een bezorgfoto per"
            " e-mail.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today. Photo proof of delivery available in"
            " the app after delivery.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Parcel {n}\nDelivered by DPD today. Your photo proof of delivery is"
            " available in the app once your parcel is delivered.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Encomenda {n}\nEntregue pela DPD hoje. O comprovativo de entrega estará"
            " disponível na app.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        (
            "Sendung {n}\nZugestellt von DPD heute. Ihr Zustellfoto wird in der App"
            " verfügbar sein.",
            _ON_ITS_WAY,
            MailKind.OUT_FOR_DELIVERY,
        ),
        # A neighbour today under a delivered subject.
        (
            "Parcel {n}\nDelivered by DPD today to your neighbour.",
            "Your parcel has been delivered",
            MailKind.DELIVERED,
        ),
    ],
)
def test_a_handover_today_waits_for_review_only_when_in_doubt(
    line: str, subject: str, kind: MailKind
) -> None:
    """A delivered subject still decides, and a delivery today told as an
    option or the user's choice is still a delivery under way.

    The e-mail is Thursday 10 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject, day=10)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is kind
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    "line",
    [
        "Parcel {n}\nDelivered by DPD today to your neighbour.",
        "Parcel {n}\nDelivered by DPD today to your neighbour at no. 12.",
        "Parcel {n}\nDelivered by DPD today, left with your neighbour at no. 12.",
        "Parcel {n}\nDelivered by DPD today and signed for by your neighbour.",
        "Encomenda {n}\nEntregue pela DPD hoje ao vizinho.",
        "Encomenda {n}\nEntregue pela DPD hoje ao seu vizinho do n.º 12.",
        "Encomenda {n}\nEntregue pela DPD hoje ao seu vizinho do n.º 12.\n\nAcompanhe"
        " as suas próximas encomendas na app DPD.",
        "Envío {n}\nEntregado por SEUR hoy a su vecino.",
        "Envío {n}\nEntregado por SEUR hoy a tu vecino del n.º 12.",
        "Sendung {n}\nZugestellt von DPD heute beim Nachbarn.",
        "Sendung {n}\nZugestellt von DPD heute bei Ihrem Nachbarn.",
        "Sendung {n}\nZugestellt von DPD heute bei Ihrem Nachbarn.\n\nWir werden Sie"
        " über künftige Sendungen informieren.",
        "Colis {n}\nLivré par DPD aujourd'hui chez votre voisin.",
        "Votre colis livré par DPD aujourd'hui chez votre voisin. Colis {n}.",
        "Spedizione {n}\nConsegnato da DPD oggi al tuo vicino.",
        "Spedizione {n}\nConsegnato da DPD oggi al tuo vicino.\n\nSegui le tue"
        " spedizioni in arrivo nell'app DPD.",
        "Pakket {n}\nBezorgd door DPD vandaag bij de buren.",
        "Pakket {n}\nBezorgd door DPD vandaag bij de buren.\n\nJe volgende pakket"
        " wordt ook door DPD bezorgd.",
    ],
)
@pytest.mark.parametrize("subject", ["Your parcel is on its way", "Update"])
def test_a_neighbour_today_waits_for_review(line: str, subject: str) -> None:
    """A delivery today to the user's neighbour, or left with them, without
    a time, may be one to come: under a subject that doesn't say delivered,
    it waits in Needs review, neither delivered nor out for delivery on its
    own, in every language. A signer named, or a weekday, still tells a
    delivery (see test_who_took_it_keeps_a_bare_participle_delivered), and
    a delivered subject still decides.

    The e-mail is Thursday 10 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL), subject, day=10)
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    assert result.confidence < CONFIDENCE_APPLY


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n} was delivered in Portugal today at 14:32. Our partner CTT"
        " handled the final delivery.",
        "Your parcel {n} was delivered to Portugal today at 14:32. The last mile was"
        " handled by CTT.",
        "Your parcel {n} was delivered in Portugal today at 14:32. CTT took care of the"
        " last mile.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr in Portugal zugestellt. Die"
        " Zustellung an Sie erfolgte durch CTT.",
        "A sua encomenda {n} foi entregue em Portugal hoje às 14:32. A entrega final foi"
        " feita pelos CTT.",
        "Tu envío {n} ha sido entregado en Portugal hoy a las 14:32. La entrega final la"
        " realizó nuestro socio CTT.",
        "Votre colis {n} a été livré au Portugal aujourd'hui à 14h32. La livraison"
        " finale a été assurée par CTT.",
        "La tua spedizione {n} è stata consegnata in Portogallo oggi alle 14:32. La"
        " consegna finale è stata affidata a SDA.",
        "Je pakket {n} is vandaag om 14:32 bezorgd in Portugal. De laatste bezorging"
        " werd verzorgd door CTT.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr in Portugal zugestellt. Die Zustellung"
        " übernahm unser Partner CTT.",
    ],
)
def test_delivery_in_a_country_with_its_last_delivery_done_stays_delivered(
    line: str,
) -> None:
    """A last delivery told as done, in the next sentence, was this one."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n} was delivered to the GLS depot in Lisbon today at 14:32.",
        "Your parcel {n} was delivered to the local delivery depot today at 14:32.",
        "Your parcel {n} was delivered to the delivery station today at 14:32.",
        "A sua encomenda {n} foi entregue no centro de distribuição local hoje às 14:32.",
        "Tu envío {n} fue entregado a nuestro socio local hoy a las 14:32.",
        "A sua encomenda {n} foi entregue ao operador postal de destino hoje às 14:32.",
        "A sua encomenda {n} foi entregue em Portugal hoje às 14:32. A entrega final é"
        " feita pelos CTT.",
    ],
)
def test_a_hand_overs_day_is_no_eta(line: str) -> None:
    """A hand-over dated today stays in transit: that's when it was handed over."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT
    assert all(shipment.eta is None for shipment in result.shipments)


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        (
            "Your parcel {n} was delivered to the post office. You can collect it until"
            " 12 December.",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "Your parcel {n} was delivered to the parcel station in Lisbon. Your PIN is"
            " 4826.",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "A sua encomenda {n} foi entregue na estação de correios de Lisboa. Pode"
            " levantá-la até 12/12.",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "Tu envío {n} fue entregado en nuestra delegación de Lisboa. Puedes"
            " recogerlo hasta el 12/12.",
            MailKind.READY_FOR_PICKUP,
        ),
        (
            "Je pakket {n} is bezorgd bij het postkantoor. Je kunt het tot 12-12"
            " ophalen.",
            MailKind.READY_FOR_PICKUP,
        ),
        ("Your parcel {n} was delivered to the post office.", MailKind.DELIVERED),
        (
            "Your parcel {n} was delivered to your office. You can collect it from"
            " reception.",
            MailKind.DELIVERED,
        ),
        (
            "Your parcel {n} was delivered to your post office box. You can collect it"
            " until 12 December.",
            MailKind.DELIVERED,
        ),
        ("Your parcel {n} was delivered to your PO box.", MailKind.DELIVERED),
        ("Your parcel {n} was delivered to the mailroom.", MailKind.DELIVERED),
    ],
)
def test_a_post_office_to_collect_it_from(line: str, kind: MailKind) -> None:
    """Delivered to a post office or a parcel station, it waits there for the user.

    The same sentence or the next says so, or gives a pickup code; a
    delivery to an office, a post office box or a mailroom stays one.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is kind


@pytest.mark.parametrize(
    ("line", "kind", "expected"),
    [
        (
            "Your parcel {n} was handed over to our local delivery partner today at"
            " 14:32.",
            MailKind.SHIPPED,
            None,
        ),
        (
            "Your parcel {n} arrived at our delivery partner today at 06:10.",
            MailKind.IN_TRANSIT,
            None,
        ),
        (
            "Your parcel {n} was handed over to the courier for delivery today.",
            MailKind.OUT_FOR_DELIVERY,
            eta("2026-12-04"),
        ),
        (
            "Your parcel {n} is with our delivery partner, who will deliver it today"
            " between 10:00 and 12:00.",
            MailKind.OUT_FOR_DELIVERY,
            eta("2026-12-04", "10:00", "12:00"),
        ),
    ],
)
def test_a_delivery_partner_names_who_not_when(
    line: str, kind: MailKind, expected: Eta | None
) -> None:
    """A "delivery partner" has the parcel: the day it got it is no ETA.

    A courier or a partner delivering it today still dates it.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is kind
    assert [shipment.eta for shipment in result.shipments] == [expected]


@pytest.mark.parametrize(
    ("line", "start", "end"),
    [
        (
            "A sua encomenda {n} foi entregue ao nosso parceiro local hoje às 14:32 e"
            " será entregue amanhã.",
            5,
            5,
        ),
        (
            "Your parcel {n} was delivered to our partner in Portugal today at 14:32."
            " Expected delivery: 8 December.",
            8,
            8,
        ),
        (
            "Your parcel {n} was delivered to Portugal today at 14:32. Our local"
            " delivery partner CTT will deliver it within 2 days.",
            5,
            6,
        ),
        (
            "Your parcel {n} was delivered to Portugal today at 14:32. CTT will deliver"
            " it on Monday.",
            7,
            7,
        ),
        (
            "Your parcel {n} was delivered to Portugal yesterday. CTT will deliver it"
            " today.",
            4,
            4,
        ),
        (
            "Your parcel {n} was delivered to Portugal today at 14:32. Expected"
            " delivery: 14 December.",
            14,
            14,
        ),
        (
            "Your parcel {n} was delivered to Spain today at 14:32.\nExpected delivery"
            " date: 14.12.2026",
            14,
            14,
        ),
        (
            "Your parcel {n} was delivered to Portugal today at 14:32. Delivery is"
            " expected on Monday.",
            7,
            7,
        ),
        (
            "Your parcel {n} was delivered to Portugal today at 14:32. Delivery window:"
            " 14\u201315 December.",
            14,
            15,
        ),
        (
            "Your parcel {n} was delivered in Portugal today at 14:32. Expected"
            " delivery: 14 December.",
            14,
            14,
        ),
        (
            "Ihre Sendung {n} wurde heute in Portugal zugestellt. Zustellung"
            " voraussichtlich am 14.12.",
            14,
            14,
        ),
        (
            "A sua encomenda {n} foi entregue em Portugal hoje às 14:32. Entrega"
            " prevista: 14/12.",
            14,
            14,
        ),
        (
            "Tu envío {n} ha sido entregado en Portugal hoy a las 14:32. Entrega"
            " prevista: 14/12.",
            14,
            14,
        ),
        (
            "Votre colis {n} a été livré au Portugal aujourd'hui à 14h32. Livraison"
            " prévue : 14/12.",
            14,
            14,
        ),
    ],
)
def test_a_hand_over_keeps_the_day_it_is_expected_on(
    line: str, start: int, end: int
) -> None:
    """A day the parcel is expected on, besides the hand-over's, is its ETA.

    A delivery to or in a country followed by one is a hand-over. The
    e-mail is Friday 4 December's.
    """
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED
    expected = result.shipments[0].eta
    assert expected is not None
    assert (expected.start, expected.end) == (
        date(2026, 12, start),
        date(2026, 12, end),
    )


@pytest.mark.parametrize(
    "line",
    [
        "Your parcel {n} was delivered to Portugal today at 14:32. It travelled from"
        " Germany to Portugal in 4 days.",
        "Your parcel {n} was delivered to Portugal today at 14:32. It left Germany on"
        " Monday.",
        "Your parcel {n} was delivered to Portugal today at 14:32. It was expected on"
        " Monday.",
    ],
)
def test_delivery_to_a_country_then_its_journey_stays_delivered(line: str) -> None:
    """A past day of its journey, or a past expectation, isn't a delivery to come."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


@pytest.mark.parametrize(
    "line",
    [
        "A sua encomenda {n} foi entregue na sua morada hoje às 14:32.",
        "Tu envío {n} ha sido entregado en tu domicilio hoy a las 14:32.",
        "Votre colis {n} a été livré dans votre boîte aux lettres aujourd'hui à 14h32.",
        "Ihre Sendung {n} wurde heute um 14:32 Uhr im Paketkasten zugestellt.",
    ],
)
def test_delivery_at_home_stays_delivered(line: str) -> None:
    """A home, an address or a letterbox isn't a facility a hand-over goes to."""
    message = _dhl_notice(line.format(n=INTERNATIONAL))
    result = parse_carrier(message, DHL_DE, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.DELIVERED


# A carrier's e-mail of Thursday 10 December, by language: who sends it and
# the number it gives.
TODAY_FROM = {
    "pt": ("noreply@ctt.pt", RR),
    "es": ("notificaciones@seur.com", "0628174539"),
    "de": ("noreply@dhl.de", "JJD000390001234567890"),
    "fr": ("noreply@dpd.fr", "09981234567890"),
    "it": ("noreply@dhl.it", "1234567891"),
    "nl": ("noreply@dpd.nl", "09981234567890"),
    "en": ("noreply@dpd.com", "09981234567890"),
}
WEAK_LABEL_IN = {
    "pt": "Estado: Em trânsito",
    "es": "Estado: En tránsito",
    "de": "Sendungsstatus: Unterwegs",
    "fr": "Statut : En transit",
    "it": "Stato: In transito",
    "nl": "Status: Onderweg",
    "en": "Status: In transit",
}
EXPECTED_TODAY_IN = {
    "pt": "Data prevista de entrega: 10/12/2026",
    "es": "Fecha prevista de entrega: hoy",
    "de": "Voraussichtliche Zustellung: heute",
    "fr": "Livraison prévue : aujourd'hui",
    "it": "Consegna prevista: oggi",
    "nl": "Verwachte bezorging: vandaag",
    "en": "Expected delivery: today",
}
OUT_TODAY_IN = {
    "pt": "Boas notícias: a sua encomenda saiu hoje para entrega.",
    "es": "Buenas noticias: tu envío está en reparto hoy.",
    "de": "Ihre Sendung ist heute in Zustellung.",
    "fr": "Votre colis est en cours de livraison aujourd'hui.",
    "it": "La tua spedizione è in consegna oggi.",
    "nl": "Je pakket is vandaag in bezorging.",
    "en": "Good news: your parcel is out for delivery today.",
}
LANGS = tuple(TODAY_FROM)


def _today(lang: str, text: str, subject: str | None = None) -> ParseResult:
    """Return the reading of a carrier's e-mail of today, in ``lang``."""
    sender, number = TODAY_FROM[lang]
    message = _news(sender, subject or number, f"{text}\n\nTracking number: {number}")
    verdict = SenderVerdict(domain=sender.split("@")[1], authenticated=True, known=True)
    return parse_message(message, verdict, LISBON)


def _expected_today(result: ParseResult) -> bool:
    [shipment] = result.shipments
    return shipment.eta is not None and shipment.eta.start == shipment.eta.end == (
        date(2026, 12, 10)
    )


@pytest.mark.parametrize("lang", LANGS)
def test_a_weak_status_label_alone_stays_on_its_way_today(lang: str) -> None:
    """ "Estado: Em trânsito" with today's date and nothing else that says
    it's out: on its way, expected today, not out for delivery.
    """
    result = _today(lang, f"{WEAK_LABEL_IN[lang]}\n\n{EXPECTED_TODAY_IN[lang]}")
    assert result.kind is MailKind.IN_TRANSIT
    assert _expected_today(result)


@pytest.mark.parametrize(
    ("lang", "text", "kind"),
    [
        ("en", "Status: On the Way\n\nScheduled Delivery: Today", MailKind.IN_TRANSIT),
        ("en", "Status\n\nIn transit\n\nExpected delivery: today", MailKind.IN_TRANSIT),
        ("en", "Status: Shipped\n\nExpected delivery: today", MailKind.SHIPPED),
    ],
)
def test_other_weak_status_labels_alone_keep_their_kind(
    lang: str, text: str, kind: MailKind
) -> None:
    """UPS's "On the Way", a label over two cells and "Shipped" too."""
    if "On the Way" in text:
        message = _news(
            "pkginfo@ups.com", "UPS Update", f"{text}\n\n1Z999AA10123456784"
        )
        verdict = SenderVerdict(domain="ups.com", authenticated=True, known=True)
        result = parse_message(message, verdict, LISBON)
    else:
        result = _today(lang, text)
    assert result.kind is kind
    assert _expected_today(result)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("subject", [None, "Update"])
def test_out_for_delivery_today_wins_over_a_weak_status_label(
    lang: str, subject: str | None
) -> None:
    """A sentence that says it's out for delivery today, after the label:
    out for delivery, with its Live Activity, also under "Update".
    """
    result = _today(lang, f"{WEAK_LABEL_IN[lang]}\n\n{OUT_TODAY_IN[lang]}", subject)
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    "text",
    [
        # The driver, and a window today.
        "Status: In transit\n\nYour driver will deliver your parcel today between "
        "13:00 and 14:00.",
        # A window today in a label.
        "Status: In transit\n\nExpected delivery: today, 13:00 - 14:00",
        # A history, oldest first: the newer label says it's out.
        "Your parcel will be delivered today.\n\nTracking history:\n\nStatus: In "
        "transit (9 December, 18:00)\n\nStatus: Out for delivery (10 December, 07:00)",
        # An older history row, then today's delivery.
        "Your parcel will be delivered today.\n\nTracking history:\n\nStatus: In "
        "transit (9 December, 18:00)",
    ],
)
def test_a_window_or_a_newer_status_wins_over_a_weak_status_label(text: str) -> None:
    """In doubt, out for delivery: a Live Activity early beats one missed."""
    result = _today("en", text)
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("headline", "text"),
    [
        (
            "Informação recebida",
            "A tua encomenda da Zara chega hoje entre as 14:00 e as 16:00.",
        ),
        (
            "Información recibida",
            "Tu pedido de Zara llegará hoy entre las 14:00 y las 16:00.",
        ),
    ],
)
def test_paacks_headline_isnt_a_status_label(headline: str, text: str) -> None:
    """Paack's "information received" headline decides its kind, but says
    nothing of today: its arrival today, in a window, is out for delivery.
    """
    message = _news(
        "no-reply@paack.co",
        "Paack",
        f"Paack\n\n{headline}\n\n{text}\n\nCódigo de seguimento: PK7311805018",
    )
    verdict = SenderVerdict(domain="paack.co", authenticated=True, known=True)
    result = parse_message(message, verdict, LISBON)
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.confidence >= CONFIDENCE_APPLY


def test_an_out_for_delivery_subject_decides_over_a_weak_status_label() -> None:
    """The subject's out for delivery comes before the label's in transit."""
    result = _today(
        "pt",
        f"{WEAK_LABEL_IN['pt']}\n\n{EXPECTED_TODAY_IN['pt']}",
        "A sua encomenda saiu para entrega",
    )
    assert result.kind is MailKind.OUT_FOR_DELIVERY


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Tu envío 0628174539 está en camino y se entregará a partir de mañana.",
            date(2026, 12, 11),
        ),
        (
            "Tu envío 0628174539 está en camino. A partir de mañana, nuestro "
            "horario de atención cambia.",
            None,
        ),
        (
            "Tu envío 0628174539 está en camino. Desde mañana, nuestro horario "
            "de atención cambia.",
            None,
        ),
    ],
)
def test_from_tomorrow_dates_only_its_own_sentence(
    text: str, expected: date | None
) -> None:
    """ "A partir de mañana" is from tomorrow: the delivery's, in its own
    sentence; not when it opens another sentence, of something else.
    """
    message = _news("notificaciones@seur.com", "Tu envío está en camino", text)
    verdict = SenderVerdict(domain="seur.com", authenticated=True, known=True)
    result = parse_message(message, verdict, LISBON)
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert (shipment.eta.end if shipment.eta else None) == expected


# What doesn't say the parcel is out for delivery today, by language.
NOT_OUT_YET_IN = {
    "pt": "A sua encomenda ainda não saiu para entrega.",
    "es": "Tu envío todavía no ha salido para su entrega.",
    "de": "Ihre Sendung ist noch nicht in Zustellung.",
    "fr": "Votre colis n'est pas encore en cours de livraison.",
    "it": "La spedizione non è ancora in consegna.",
    "nl": "Je pakket is nog niet in bezorging.",
    "en": "Your parcel is not out for delivery yet.",
}
OUT_IF_IN = {
    "pt": "A sua encomenda pode sair para entrega hoje se confirmar a morada.",
    "es": "Tu envío puede estar en reparto hoy si confirmas tu dirección.",
    "de": "Ihre Sendung kann heute in Zustellung gehen, wenn Sie die Adresse "
    "bestätigen.",
    "fr": "Votre colis peut être en cours de livraison aujourd'hui si vous "
    "confirmez votre adresse.",
    "it": "La spedizione può essere in consegna oggi se confermi l'indirizzo.",
    "nl": "Je pakket kan vandaag in bezorging gaan als je je adres bevestigt.",
    "en": "Your parcel can be out for delivery today if you confirm your address.",
}
TELL_WHEN_OUT_IN = {
    "pt": "Receberá um SMS quando a sua encomenda estiver em distribuição.",
    "es": "Te avisaremos cuando tu envío esté en reparto.",
    "de": "Wir benachrichtigen Sie, sobald Ihre Sendung in Zustellung ist.",
    "fr": "Vous recevrez un SMS lorsque votre colis sera en cours de livraison.",
    "it": "Riceverai un SMS quando la spedizione sarà in consegna.",
    "nl": "Je ontvangt een bericht zodra je pakket in bezorging is.",
    "en": "We'll send you another e-mail when your parcel is out for delivery.",
}
DRIVER_WINDOW_IN = {
    "pt": "O estafeta passa entre as 13:00 e as 14:00.",
    "es": "El repartidor pasará entre las 13:00 y las 14:00.",
    "de": "Ihr Zusteller kommt zwischen 13:00 und 14:00 Uhr.",
    "fr": "Votre livreur passera entre 13h00 et 14h00.",
    "it": "Il corriere passerà tra le 13:00 e le 14:00.",
    "nl": "De bezorger komt tussen 13:00 en 14:00.",
    "en": "Your driver, Sam, will be with you between 13:00 and 14:00.",
}


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize(
    "said", [NOT_OUT_YET_IN, OUT_IF_IN, TELL_WHEN_OUT_IN], ids=["not yet", "if", "when"]
)
def test_a_weak_status_label_holds_against_what_doesnt_say_its_out(
    lang: str, said: dict[str, str]
) -> None:
    """Out for delivery not yet, only possible if, or a message to come when
    it is don't say this parcel is out: the label's on its way, expected
    today, holds.
    """
    result = _today(
        lang, f"{WEAK_LABEL_IN[lang]}\n\n{EXPECTED_TODAY_IN[lang]}\n\n{said[lang]}"
    )
    assert result.kind is MailKind.IN_TRANSIT
    assert _expected_today(result)


# That it's out for delivery, by language, with more in the sentence: what
# happens when nobody's home, the day it was sent, a shop that's open, or a
# window without the driver.
OUT_IF_NOBODY_HOME_IN = {
    "pt": "A sua encomenda saiu hoje para entrega, se não estiver em casa deixamos "
    "um aviso.",
    "es": "Tu envío está hoy en reparto, si no estás en casa lo dejaremos en tu "
    "punto Pickup.",
    "de": "Ihre Sendung ist heute in Zustellung, wenn Sie nicht zu Hause sind, "
    "geben wir sie beim Nachbarn ab.",
    "fr": "Votre colis est en cours de livraison aujourd'hui, si vous êtes absent, "
    "nous le déposerons en point relais.",
    "it": "La tua spedizione è in consegna oggi, se non sei a casa la lasceremo a "
    "un vicino.",
    "nl": "Je pakket is vandaag in bezorging, als je niet thuis bent, bezorgen we "
    "het bij de buren.",
    "en": "Your parcel is out for delivery today, if you're not at home we'll "
    "leave it with a neighbour.",
}
OUT_SENT_MONDAY_IN = {
    "pt": "A sua encomenda, expedida na segunda-feira, já saiu para entrega.",
    "es": "Tu envío, enviado el lunes, ya está en reparto.",
    "de": "Ihre am Montag versandte Sendung ist jetzt in Zustellung.",
    "fr": "Votre colis, expédié lundi, est en cours de livraison.",
    "it": "La tua spedizione, partita lunedì, è in consegna.",
    "nl": "Je pakket, maandag verzonden, is nu in bezorging.",
    "en": "Your parcel, sent on Monday, is now out for delivery.",
}
OUT_SHOP_OPEN_IN = {
    "pt": "A sua encomenda saiu hoje para entrega e a nossa loja está aberta até "
    "às 19:00.",
    "es": "Tu envío ha salido hoy a reparto y nuestra tienda está abierta hasta "
    "las 21:00.",
    "de": "Ihre Sendung ist heute in Zustellung und die Filiale ist bis 18 Uhr "
    "geöffnet.",
    "fr": "Votre colis est en cours de livraison aujourd'hui et le point relais est "
    "ouvert jusqu'à 19h.",
    "it": "La tua spedizione è in consegna oggi e il punto di ritiro è aperto fino "
    "alle 19:00.",
    "nl": "Je pakket is vandaag in bezorging en het afhaalpunt is geopend tot 18:00.",
    "en": "Your parcel is out for delivery today, or you can collect it from our "
    "ParcelShop, which is open until 19:00.",
}
WINDOW_TODAY_IN = {
    "pt": "A sua encomenda será entregue entre as 13:00 e as 14:00.",
    "es": "Tu envío se entregará entre las 13:00 y las 14:00.",
    "de": "Ihre Zustellerin kommt zwischen 13:00 und 14:00 Uhr.",
    "fr": "Votre livreuse passera entre 13h00 et 14h00.",
    "it": "Uno dei nostri corrieri passerà tra le 13:00 e le 14:00.",
    "nl": "Je pakketbezorger komt tussen 13:00 en 14:00.",
    "en": "Your parcel will be delivered between 13:00 and 14:00.",
}


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize(
    "said",
    [OUT_IF_NOBODY_HOME_IN, OUT_SENT_MONDAY_IN, OUT_SHOP_OPEN_IN, WINDOW_TODAY_IN],
    ids=["nobody home", "sent on Monday", "shop open", "window"],
)
def test_a_statement_or_a_window_wins_over_a_weak_status_label(
    lang: str, said: dict[str, str]
) -> None:
    """Out for delivery, whatever else its sentence says, or a window today:
    out for delivery. In doubt, a Live Activity early beats one missed.
    """
    result = _today(
        lang, f"{WEAK_LABEL_IN[lang]}\n\n{EXPECTED_TODAY_IN[lang]}\n\n{said[lang]}"
    )
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.confidence >= CONFIDENCE_APPLY


# A lead-in with a condition's word, then that it's out, by language.
LEAD_IN_OUT_IN = {
    "pt": "Caso ainda não saiba, a sua encomenda saiu hoje para entrega.",
    "es": "En cuanto a tu pedido, te informamos de que ha salido hoy para su entrega.",
    "de": "Falls Sie es noch nicht wussten: Ihre Sendung ist heute in Zustellung.",
    "fr": "Au cas où vous l'auriez manqué : votre colis est en cours de livraison "
    "aujourd'hui.",
    "it": "Nel caso te lo fossi perso: la tua spedizione è in consegna oggi.",
    "nl": "Mocht je het gemist hebben: je pakket is vandaag in bezorging.",
    "en": "In case you missed it: your parcel is out for delivery today.",
}


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        *LEAD_IN_OUT_IN.items(),
        ("nl", "Anders dan verwacht is je pakket vandaag al in bezorging."),
        ("en", "Once again, your parcel is out for delivery today."),
        (
            "en",
            "Your parcel is out for delivery today \u2013 if you're out, we'll leave it "
            "in your safe place.",
        ),
        (
            "en",
            "Your parcel is out for delivery today (if you're not in, we'll leave a "
            "card).",
        ),
        (
            "en",
            "Your parcel is out for delivery today and if nobody is home we'll leave "
            "a card.",
        ),
        (
            "pt",
            "A sua encomenda saiu hoje para entrega e, se não estiver em casa, "
            "deixamos um aviso.",
        ),
        (
            "en",
            "Your parcel is out for delivery, once it's delivered we'll send you a "
            "photo.",
        ),
        ("en", "Your Black Friday order is out for delivery."),
        ("de", "Guten Morgen, Ihre Sendung ist jetzt in Zustellung."),
        (
            "en",
            "Free returns for orders over €50 \u2013 your order is out for delivery today.",
        ),
        ("en", "Good news, we can confirm: out for delivery today."),
    ],
)
def test_more_ways_to_say_its_out_win_over_a_weak_status_label(
    lang: str, text: str
) -> None:
    """A lead-in that opens with a condition's word ("In case you missed
    it:"), a condition after the statement, a word for another day or a
    confirmation after "can" don't take the statement back.
    """
    result = _today(
        lang, f"{WEAK_LABEL_IN[lang]}\n\n{EXPECTED_TODAY_IN[lang]}\n\n{text}"
    )
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.confidence >= CONFIDENCE_APPLY


# A delivery window's label, by language.
WINDOW_LABEL_IN = {
    "pt": "Intervalo de entrega: 13:00 - 15:00",
    "es": "Horario de entrega: 13:00 - 15:00",
    "de": "Ihr Zustellfenster: 13:00 - 15:00 Uhr",
    "fr": "Plage horaire : 13h00 - 15h00",
    "it": "Finestra di consegna: 13:00 - 15:00",
    "nl": "Bezorgvenster: 13:00 - 15:00",
    "en": "Predicted window: 13:00 - 15:00",
}


@pytest.mark.parametrize("lang", LANGS)
def test_more_window_labels_give_todays_window(lang: str) -> None:
    """ "Intervalo de entrega", "Zustellfenster", "Plage horaire" and the
    others give the window today: out for delivery, in that window.
    """
    result = _today(
        lang,
        f"{WEAK_LABEL_IN[lang]}\n\n{EXPECTED_TODAY_IN[lang]}\n\n"
        f"{WINDOW_LABEL_IN[lang]}",
    )
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    [shipment] = result.shipments
    assert shipment.eta is not None
    assert (shipment.eta.window_start, shipment.eta.window_end) == (time(13), time(15))


@pytest.mark.parametrize("lang", LANGS)
def test_the_drivers_window_today_wins_over_a_weak_status_label(lang: str) -> None:
    """The driver's window is the parcel's: out for delivery."""
    result = _today(
        lang,
        f"{WEAK_LABEL_IN[lang]}\n\n{EXPECTED_TODAY_IN[lang]}\n\n"
        f"{DRIVER_WINDOW_IN[lang]}",
    )
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    [shipment] = result.shipments
    assert shipment.eta is not None
    assert shipment.eta.window_start == time(13)


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        (
            "es",
            "Tu envío está en camino. A partir de mañana lo recibirás en tu domicilio.",
        ),
        ("de", "Ihre Sendung ist unterwegs. Ab morgen 10 Uhr wird sie zugestellt."),
        (
            "fr",
            "Votre colis est en route. Dès demain, il sera livré à votre domicile.",
        ),
        (
            "it",
            "La tua spedizione è in viaggio. Da domani sarà consegnata al tuo "
            "indirizzo.",
        ),
        ("nl", "Je pakket is onderweg. Vanaf morgen wordt het bezorgd."),
        (
            "en",
            "Your parcel is on its way. From tomorrow, it will be delivered to your "
            "address.",
        ),
        (
            "en",
            "Your parcel is on its way. From tomorrow, your parcel will arrive at "
            "your address.",
        ),
        (
            "en",
            "Your parcel is on its way. From tomorrow, you'll receive your parcel at "
            "home.",
        ),
        (
            "pt",
            "A sua encomenda está a caminho. A partir de amanhã, receberá a "
            "encomenda em casa.",
        ),
        (
            "pt",
            "A sua encomenda está a caminho. A partir de amanhã, chega à sua morada.",
        ),
        ("es", "Tu envío está en camino. A partir de mañana llegará a tu domicilio."),
        (
            "es",
            "Tu envío está en camino. A partir de mañana recibirás tu pedido en casa.",
        ),
        ("de", "Ihre Sendung ist unterwegs. Ab morgen kommt sie bei Ihnen an."),
        ("fr", "Votre colis est en route. Dès demain, il arrivera chez vous."),
        (
            "it",
            "La tua spedizione è in viaggio. Da domani arriverà al tuo indirizzo.",
        ),
        ("nl", "Je pakket is onderweg. Vanaf morgen komt het bij je aan."),
    ],
)
def test_a_from_sentence_that_tells_the_delivery_dates_it(lang: str, text: str) -> None:
    """ "From tomorrow, it will be delivered", "…it will arrive" or "…you'll
    receive your parcel": that sentence's day is the delivery's, though it
    opens with "from".
    """
    result = _today(lang, text)
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.eta is not None
    assert shipment.eta.start == date(2026, 12, 11)


SERVICE_FROM_TOMORROW_IN = {
    "pt": "A sua encomenda está a caminho. A partir de amanhã, o nosso horário "
    "de atendimento muda.",
    "es": "Tu envío está en camino. A partir de mañana, nuestro horario de "
    "atención cambia.",
    "de": "Ihre Sendung ist unterwegs. Ab morgen ändern sich unsere Servicezeiten.",
    "fr": "Votre colis est en route. Dès demain, nos horaires de service changent.",
    "it": "La tua spedizione è in viaggio. Da domani cambiano gli orari del "
    "servizio clienti.",
    "nl": "Je pakket is onderweg. Vanaf morgen veranderen onze openingstijden.",
    "en": "Your parcel is on its way. From tomorrow, our customer service hours "
    "change.",
}


@pytest.mark.parametrize("lang", LANGS)
def test_a_from_sentence_of_something_else_dates_nothing(lang: str) -> None:
    """Service hours that change from tomorrow give the parcel no day."""
    result = _today(lang, SERVICE_FROM_TOMORROW_IN[lang])
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.eta is None


# "Delivered" said of parcels in general, by language.
DELIVERED_IN_GENERAL_IN = {
    "pt": "A sua encomenda está a caminho. As encomendas entregues podem ser "
    "avaliadas na app.",
    "es": "Tu envío está en camino. Los envíos entregados se pueden valorar en la app.",
    "de": "Ihre Sendung ist unterwegs. Zugestellte Pakete können in der App "
    "bewertet werden.",
    "fr": "Votre colis est en route. Les colis livrés peuvent être notés dans l'app.",
    "it": "La tua spedizione è in viaggio. I pacchi consegnati possono essere "
    "valutati nell'app.",
    "nl": "Je pakket is onderweg. Bezorgde pakketten kunnen in de app worden "
    "beoordeeld.",
    "en": "Your parcel is on its way. Delivered parcels can be rated in the app.",
}


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        *DELIVERED_IN_GENERAL_IN.items(),
        (
            "en",
            "Your parcel is on its way.\n\nDelivered parcels can be rated in the app.",
        ),
        (
            "en",
            "Your parcel is on its way. From tomorrow, delivered parcels can be "
            "returned at any DPD Pickup shop.",
        ),
        (
            "es",
            "Tu envío está en camino. A partir de mañana, los envíos entregados se "
            "pueden valorar en la app.",
        ),
        (
            "en",
            "Your parcel is on its way. Delivered goods can be returned within 30 days.",
        ),
        (
            "en",
            "Your parcel is on its way. Delivered parcels and returns can be tracked "
            "in the app.",
        ),
        ("en", "Your parcel is on its way. Delivered parcels: rate them in the app."),
    ],
)
def test_delivered_parcels_in_general_tell_no_delivery(lang: str, text: str) -> None:
    """ "Delivered parcels can be rated in the app" is about parcels in
    general: this one is on its way, and a "from tomorrow" sentence of it
    gives no day.
    """
    result = _today(lang, text)
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.eta is None


def test_a_delivery_before_delivered_parcels_in_general_reads_delivered() -> None:
    """The parcel's own delivery still reads as one."""
    result = _today(
        "en",
        "Your parcel was delivered today at 14:32. Delivered parcels can be rated "
        "in the app.",
    )
    assert result.kind is MailKind.DELIVERED


# News that the parcel is on its way, by language.
ON_ITS_WAY_IN = {
    "pt": "A sua encomenda está a caminho.",
    "es": "Tu envío está en camino.",
    "de": "Ihre Sendung ist unterwegs.",
    "fr": "Votre colis est en route.",
    "it": "La tua spedizione è in viaggio.",
    "nl": "Je pakket is onderweg.",
    "en": "Your parcel is on its way.",
}
# Delivered things in general that aren't this parcel's delivery, by #31's
# shapes: returns and statistics footers, possessive general sentences,
# hand-overs to a carrier, a point's footer, and the e-mail's own delivered
# parcels somewhere that isn't a place. Made up.
NOT_A_DELIVERY_IN = (
    (
        "pt",
        "As encomendas que foram entregues podem ser devolvidas no prazo de 30 dias.",
    ),
    ("es", "Los pedidos que han sido entregados se pueden devolver durante 30 días."),
    ("fr", "Les colis qui ont été livrés peuvent être retournés sous 30 jours."),
    (
        "it",
        "Gli ordini che sono stati consegnati possono essere restituiti entro 30 giorni.",
    ),
    ("pt", "Em 2025 foram entregues mais de 100 milhões de encomendas pelos CTT."),
    ("es", "En 2025 fueron entregados más de 50 millones de envíos."),
    ("fr", "En 2025, 50 millions de colis ont été livrés par DPD."),
    ("it", "Nel 2025 sono state consegnate oltre 50 milioni di spedizioni."),
    ("pt", "As suas encomendas entregues podem ser avaliadas na app."),
    ("es", "Tus envíos entregados se pueden valorar en la app."),
    ("fr", "Vos colis livrés peuvent être notés dans l'app."),
    ("it", "Le tue spedizioni consegnate possono essere valutate nell'app."),
    ("en", "Your delivered parcels can be rated in the app."),
    ("pt", "As suas encomendas foram entregues à transportadora e chegam amanhã."),
    (
        "es",
        "Tus envíos han sido entregados a la agencia de transporte y llegarán mañana.",
    ),
    ("fr", "Vos colis ont été livrés au transporteur et arriveront demain."),
    ("it", "I tuoi pacchi sono stati consegnati al corriere e arriveranno domani."),
    ("pt", "As encomendas entregues em Cacifo ficam disponíveis durante 3 dias."),
    ("es", "Los envíos entregados en un Punto Pickup se guardan durante 7 días."),
    ("fr", "Les colis livrés en Relais Pickup sont conservés 10 jours."),
    ("it", "Le spedizioni consegnate in un Fermopoint restano in giacenza 10 giorni."),
    ("en", "Your 2 delivered parcels are now in your account history."),
    ("en", "Your 2 delivered parcels can be found in the app."),
)


@pytest.mark.parametrize(("lang", "text"), NOT_A_DELIVERY_IN)
def test_delivered_things_that_arent_this_parcels_delivery(
    lang: str, text: str
) -> None:
    """A footer, a statistic, parcels in general or handed to a carrier tell
    no delivery and no pickup of this parcel, which is on its way. In doubt,
    not delivered (#31).
    """
    assert _today(lang, f"{ON_ITS_WAY_IN[lang]} {text}").kind is MailKind.IN_TRANSIT


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        ("en", "No worries: out for delivery today!"),
        ("en", "You can relax: out for delivery today."),
        ("pt", "Não se preocupe: em distribuição hoje."),
        ("pt", "Pode ficar descansado: em distribuição hoje."),
        ("es", "No te preocupes: en reparto hoy."),
        ("de", "Kein Stress: heute in Zustellung."),
        ("fr", "Pas de souci : en cours de livraison aujourd'hui."),
        ("it", "Non preoccuparti: in consegna oggi."),
        ("nl", "Niet vergeten: vandaag in bezorging."),
        ("en", "In case you missed it your parcel is out for delivery today."),
        ("pt", "Caso ainda não saiba a sua encomenda saiu hoje para entrega."),
        ("es", "Por si no lo sabías tu envío ya está en reparto."),
    ],
)
def test_a_short_statement_after_a_lead_in_wins_over_a_weak_status_label(
    lang: str, text: str
) -> None:
    """A statement without a subject after a lead-in with a negation or
    "can", or a lead-in without its comma, says it's out (#31).
    """
    result = _today(
        lang, f"{WEAK_LABEL_IN[lang]}\n\n{EXPECTED_TODAY_IN[lang]}\n\n{text}"
    )
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("lang", "text"),
    [
        (
            "en",
            "Your parcel is on its way. From tomorrow, we deliver on Saturdays too.",
        ),
        (
            "en",
            "Your parcel is on its way. Our deliveries will be made from tomorrow on "
            "Saturdays too.",
        ),
        (
            "en",
            "Your parcel is on its way. From tomorrow, you can receive parcels at our "
            "lockers too.",
        ),
        (
            "en",
            "Your parcel is on its way. From tomorrow, parcels arrive at our new "
            "Exemplo depot.",
        ),
        (
            "pt",
            "A sua encomenda está a caminho. A partir de amanhã, as encomendas também "
            "são entregues ao sábado.",
        ),
        (
            "pt",
            "A sua encomenda está a caminho. A partir de amanhã, passamos a entregar "
            "também ao sábado.",
        ),
        (
            "es",
            "Tu envío está en camino. A partir de mañana, los envíos también se "
            "entregarán los sábados.",
        ),
        ("de", "Ihre Sendung ist unterwegs. Ab morgen wird auch samstags zugestellt."),
        (
            "fr",
            "Votre colis est en route. Dès demain, vous pourrez recevoir vos colis en "
            "point relais.",
        ),
        (
            "it",
            "La tua spedizione è in viaggio. Da domani consegneremo anche il sabato.",
        ),
        (
            "nl",
            "Je pakket is onderweg. Vanaf morgen wordt er ook op zaterdag bezorgd.",
        ),
        (
            "en",
            "Your parcel is on its way. From Monday, we also deliver on Saturdays.",
        ),
        ("en", "Your parcel is on its way. From today, we also deliver on Saturdays."),
        (
            "pt",
            "A sua encomenda está a caminho. A partir de hoje, as encomendas também "
            "são entregues ao sábado.",
        ),
        ("de", "Ihre Sendung ist unterwegs. Ab heute liefern wir auch samstags."),
        ("en", "Your parcel will be delivered. From Monday, our opening hours change."),
    ],
)
def test_a_sentence_about_the_service_dates_nothing(lang: str, text: str) -> None:
    """ "From tomorrow, we deliver on Saturdays too" and other news of the
    service give the parcel no day, and "from today" doesn't make it out for
    delivery (#31).
    """
    result = _today(lang, text)
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.eta is None


@pytest.mark.parametrize(
    ("lang", "text", "day"),
    [
        ("en", "It will also arrive on Saturday, 12 December.", 12),
        (
            "en",
            "Good news: we also deliver on Saturdays, so it arrives on Saturday 12 "
            "December.",
            12,
        ),
        ("pt", "Também entregamos ao sábado: chega no sábado, 12 de dezembro.", 12),
        ("de", "Sie wird auch am Samstag, 12.12., zugestellt.", 12),
        ("en", "It will be delivered tomorrow, Friday, as well.", 11),
        ("es", "También llegará el lunes 14/12.", 14),
    ],
)
def test_the_parcels_own_day_with_also_dates_it(lang: str, text: str, day: int) -> None:
    """ "It will also arrive on Saturday, 12 December" is the parcel's day,
    not news of the service: the parcel is its subject (#31).
    """
    result = _today(lang, f"{ON_ITS_WAY_IN[lang]} {text}")
    assert result.kind is MailKind.IN_TRANSIT
    [shipment] = result.shipments
    assert shipment.eta is not None
    assert shipment.eta.start == date(2026, 12, day)


# GLS's notices in the wordings GLS's customers quote publicly
# (research-071-gls); made-up numbers and shops.
COUNTDOWN = (
    "Que comece a contagem decrescente! Temos o seu envio {n} de Exemplostore.com "
    "para entregar nos próximos dias."
)


def _gls(subject: str, text: str, sender: str = "noreply@gls-portugal.com"):
    message = _news(sender, subject, text)
    verdict = SenderVerdict(domain=sender.split("@")[1], authenticated=True, known=True)
    return parse_carrier(message, verdict, LISBON, "gls")


@pytest.mark.parametrize("number", ["123456789011", "12345678901"])
def test_gls_portugal_s_countdown_from_its_subject(number: str) -> None:
    """GLS Portugal's countdown notice says it in its subject: the parcel's
    number, the shop, and that GLS has its data, with no day of its own (#35)."""
    result = _gls(COUNTDOWN.format(n=number), "")
    assert result is not None
    assert (result.kind, result.merchant) == (MailKind.IN_TRANSIT, "Exemplostore.com")
    [shipment] = result.shipments
    assert (shipment.carrier, shipment.tracking_number) == ("gls", number)
    assert (shipment.kind, shipment.eta) == (MailKind.IN_TRANSIT, None)


def test_gls_portugal_s_countdown_with_its_day() -> None:
    """Its text may give the expected day and window: read as well (#35)."""
    result = _gls(
        COUNTDOWN.format(n="123456789011"),
        "Olá Alex,\n\nData de entrega prevista: 14/12/2026\nEntre as 09:00 e as "
        "18:00\n\nGLS Portugal",
    )
    assert result is not None
    [shipment] = result.shipments
    assert (shipment.kind, shipment.tracking_number) == (
        MailKind.IN_TRANSIT,
        "123456789011",
    )
    assert shipment.eta == Eta(
        date(2026, 12, 14), date(2026, 12, 14), time(9), time(18)
    )


_GLS_PLANNED = "Planeamos entregá-lo a 18/12/2026 na seguinte morada :"
_GLS_HOURS = "De 09:00:00 a 12:30:00 y de 14:00:00 a 18:00:00"


def _gls_countdown(planned: str = _GLS_PLANNED) -> list[str]:
    """GLS Portugal's countdown as it comes, with made-up names and
    addresses: the day GLS plans, the address, then nearby Parcel Shops,
    some with their opening hours."""
    lines = [
        "Olá Alex Exemplo!",
        "Já temos o seu pedido 123456789011 de Loja Exemplo com o N.º de "
        "seguimento GLS 1234567890.",
        planned,
        "Alex Exemplo",
        "Rua do Exemplo 1",
        "1000-100 Lisboa",
        "Se não vai estar em casa ou prefere uma entrega mais sustentável, "
        "facilitamos-lhe a vida.",
        "Selecione o seu ponto de recolha GLS Parcel Shop.",
    ]
    for shop, hours in (
        ("Papelaria Exemplo", _GLS_HOURS),
        ("Tabacaria Modelo", "De 10:00:00 a 13:00:00 y de 15:00:00 a 19:30:00"),
        ("Drogaria Teste", None),
        ("Mercearia Exemplo", "De 08:30:00 a 20:00:00"),
    ):
        lines += [shop, "0,4 km", "Rua Modelo 2", "1000-200 Lisboa"]
        lines += [hours] if hours else []
        lines += ["Ver no mapa", "Selecionar"]
    return [
        *lines,
        "Preferências do seu envio",
        "Siga o seu envio ou escolha uma entrega alternativa clicando no link a "
        "seguir:",
    ]


def _gls_countdown_result(text: str):
    subject = COUNTDOWN.format(n="123456789011").replace(
        "Exemplostore.com", "Loja Exemplo"
    )
    return _gls(subject, text)


@pytest.mark.parametrize("html", [False, True], ids=["text", "html"])
def test_gls_portugal_s_countdown_gives_the_day_gls_plans(html: bool) -> None:
    """ "Planeamos entregá-lo a 18/12/2026 na seguinte morada" is the day GLS
    plans, alone: the times the e-mail lists are its Parcel Shops' opening
    hours, never a delivery window. The numbers keep their roles: the
    10-digit number is the tracking number, the "pedido" the shop's order.
    """
    lines = _gls_countdown()
    text = "\n".join(lines)
    if html:
        cells = "".join(f"<tr><td>{line}</td></tr>" for line in lines)
        bold = cells.replace("18/12/2026", "<b>18/12/2026</b>")
        text = html_to_text(f"<table>{bold}</table>")[0]
    result = _gls_countdown_result(text)
    assert result is not None
    assert (result.kind, result.merchant, result.order_numbers) == (
        MailKind.IN_TRANSIT,
        "Loja Exemplo",
        ("123456789011",),
    )
    [shipment] = result.shipments
    assert (shipment.carrier, shipment.tracking_number) == ("gls", "1234567890")
    assert shipment.eta == Eta(date(2026, 12, 18), date(2026, 12, 18))


@pytest.mark.parametrize(
    "planned",
    [
        "Planeamos entregá-la a 18/12/2026 na seguinte morada :",
        "Planeamos entregar-lhe a 18/12/2026 na seguinte morada :",
        "Planeamos entregar o seu envio a 18/12/2026 na seguinte morada :",
        "Prevemos entregá-lo a 18/12/2026 na seguinte morada :",
        "Planeamos entregá-lo a 18 / 12 / 2026 na seguinte morada :",
        "Planeamos entregá-lo a\n18/12/2026\nna seguinte morada :",
    ],
)
def test_gls_portugal_s_planned_day_in_other_words(planned: str) -> None:
    """The template's other likely words give the day too, and so does a
    day with spaced slashes or on a line of its own."""
    result = _gls_countdown_result("\n".join(_gls_countdown(planned)))
    assert result is not None
    [shipment] = result.shipments
    assert shipment.eta == Eta(date(2026, 12, 18), date(2026, 12, 18))


@pytest.mark.parametrize(
    "text",
    [
        f"{_GLS_PLANNED}\n{_GLS_HOURS}",
        f"{_GLS_PLANNED} {_GLS_HOURS}",
        " ".join(_gls_countdown()),
    ],
    ids=["next-line", "same-line", "one-line"],
)
def test_gls_parcel_shop_hours_are_no_delivery_window(text: str) -> None:
    """A Parcel Shop's opening hours never give the delivery a time window,
    wherever they stand."""
    result = _gls_countdown_result(text)
    assert result is not None
    [shipment] = result.shipments
    assert shipment.eta == Eta(date(2026, 12, 18), date(2026, 12, 18))


def test_gls_portugal_s_planned_day_gone_gives_none() -> None:
    """A countdown that comes after the day GLS planned gives no day, and no
    other date of the e-mail takes its place."""
    result = _gls_countdown_result(
        "\n".join(_gls_countdown(_GLS_PLANNED.replace("18/12", "09/12")))
        + "\nData de entrega prevista: 14/12/2026"
    )
    assert result is not None
    [shipment] = result.shipments
    assert shipment.eta is None


@pytest.mark.parametrize(
    ("sender", "subject", "text"),
    [
        (
            "noreply@gls-portugal.com",
            "Oops! não foi possível entregar o seu envio",
            "Olá Alex,\n\nO seu envio 123456789011 de Exemplostore.com não pode ser "
            "entregue por a: Destinatário ausente.",
        ),
        (
            "noreply@gls-spain.com",
            "Oops! Tu envío no se ha podido entregar por Ausente",
            "Hola Alex,\n\nTu envío 123456789011 de Casa Ejemplo no se ha podido "
            "entregar por Ausente.",
        ),
    ],
    ids=["pt", "es"],
)
def test_gls_s_missed_deliveries(sender: str, subject: str, text: str) -> None:
    """GLS's "Oops!" notices: a delivery attempted (#35)."""
    result = _gls(subject, text, sender)
    assert result is not None
    [shipment] = result.shipments
    assert (shipment.kind, shipment.tracking_number) == (
        MailKind.ATTEMPTED,
        "123456789011",
    )


def test_gls_portugal_s_delivered_notice() -> None:
    """The number after "N.º de seguimento GLS", 10 digits there too; the
    "pedido" is the shop's order, and the shop the one it's "de" (#35)."""
    result = _gls(
        "O seu pedido foi entregue",
        "Olá Alex,\n\nO seu pedido 45210000001 de Casa Exemplo com o N.º de "
        "seguimento GLS 1234567890, já foi entregue.",
    )
    assert result is not None
    assert (result.kind, result.merchant, result.order_numbers) == (
        MailKind.DELIVERED,
        "Casa Exemplo",
        ("45210000001",),
    )
    [shipment] = result.shipments
    assert (shipment.carrier, shipment.tracking_number) == ("gls", "1234567890")
    # Without that label, 10 digits are no GLS number.
    assert _gls("O seu envio", "Olá Alex,\n\nO seu envio 1234567890 segue.") is None


@pytest.mark.parametrize(
    ("order", "local"),
    [
        # A 12-digit number with GLS's check digit; a 10-digit one with DHL
        # Express's.
        ("123456789011", "1234567891"),
        ("123456789012", "1234567890"),
        ("12345678901", "1234567890"),
    ],
)
@pytest.mark.parametrize(
    ("shop", "merchant"),
    [("da Loja Exemplo", "Loja Exemplo"), ("da GLS PLT INTERNAC.", None)],
    ids=["shop", "gls abroad"],
)
def test_gls_portugal_s_out_for_delivery_notice(
    order: str, local: str, shop: str, merchant: str | None
) -> None:
    """The number after "número de seguimento GLS" is the tracking number; the
    "encomenda" before it the order, the number the shop and GLS abroad know
    the parcel by; GLS abroad names no shop (#37)."""
    result = _gls(
        "Encomenda em distribuição!",
        f"Olá, Alex Exemplo!\nA sua encomenda {order} {shop}, com o número de "
        f"seguimento GLS {local}, já está em distribuição.\nA que horas chega a "
        "minha encomenda?",
    )
    assert result is not None
    assert (result.kind, result.merchant, result.order_numbers) == (
        MailKind.OUT_FOR_DELIVERY,
        merchant,
        (order,),
    )
    [shipment] = result.shipments
    assert (shipment.carrier, shipment.tracking_number) == ("gls", local)


@pytest.mark.parametrize(
    ("subject", "text"),
    [
        (
            "Envio entregue. Até breve!",
            "O seu pedido {order} de Loja Exemplo com o N.º de seguimento GLS "
            "{local} , já foi entregue.\nHora de entrega: 18/12/2026 14:10.",
        ),
        (
            "Que comece a contagem decrescente!",
            "Já temos o seu pedido {order} de Loja Exemplo com o nº de seguimento "
            "GLS {local}.",
        ),
        (
            "Encomenda em distribuição!",
            "A sua encomenda {order} da Exemplo e Filhos, Lda.\ncom o número de "
            "seguimento GLS {local}, já está em distribuição.",
        ),
    ],
    ids=["delivered", "countdown", "shop-with-dots"],
)
def test_gls_portugal_s_order_is_never_a_second_tracking_number(
    subject: str, text: str
) -> None:
    """A "pedido" with GLS's check digit is still the order beside the
    number of "N.º de seguimento GLS": one shipment (#37)."""
    result = _gls(subject, text.format(order="123456789011", local="1234567890"))
    assert result is not None
    assert result.order_numbers == ("123456789011",)
    assert [s.tracking_number for s in result.shipments] == ["1234567890"]


@pytest.mark.parametrize(
    ("fields", "order"),
    [
        (
            "Número de seguimento GLS: 1234567890\nEncomenda: 123456789011",
            "123456789011",
        ),
        ("Encomenda: 123456789011\nN.º de seguimento GLS: 1234567890", "123456789011"),
        ("Pedido: 12345678901\nNúmero de seguimento GLS: 1234567890", "12345678901"),
        ("Número de seguimento GLS 1234567890\nEncomenda 123456789011", "123456789011"),
        ("Encomenda 123456789011\nN.º de seguimento GLS 1234567890", "123456789011"),
        ("Envio: 123456789011\nNúmero de seguimento: 1234567890", "123456789011"),
        ("Pedido: 123456789011\nN.º de seguimento: 1234567890", "123456789011"),
        ("N.º de seguimento 1234567890\nPedido 12345678901", "12345678901"),
    ],
    ids=[
        "tracking-first",
        "order-first",
        "pedido",
        "no-colons",
        "no-colons-order-first",
        "envio-without-gls",
        "pedido-without-gls",
        "without-gls-or-colons",
    ],
)
def test_gls_portugal_s_labelled_order_is_never_a_second_tracking_number(
    fields: str, order: str
) -> None:
    """With the tracking number's field, the "Encomenda:", "Envio:" or
    "Pedido:" field's 11 or 12 digits are the order: one shipment (#37 round
    1). In GLS's own e-mails, its label needn't say "GLS" (#50)."""
    result = _gls(
        "Encomenda em distribuição!",
        f"Olá Alex,\n{fields}\nA sua encomenda já está em distribuição.",
    )
    assert result is not None
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.order_numbers == (order,)
    assert [s.tracking_number for s in result.shipments] == ["1234567890"]


def test_gls_portugal_s_own_number_after_the_label_without_gls() -> None:
    """GLS's 11-digit number after "Número de seguimento" alone is still the
    tracking number: only 10 digits are the label's own shape (#50)."""
    result = _gls(
        "Encomenda em distribuição!",
        "Olá Alex,\nA sua encomenda já está em distribuição.\n"
        "Número de seguimento: 12345678901",
    )
    assert result is not None
    assert result.order_numbers == ()
    assert [s.tracking_number for s in result.shipments] == ["12345678901"]


def test_gls_portugal_s_countdown_keeps_its_number_beside_a_track_id() -> None:
    """Without "N.º de seguimento GLS", the countdown's number is the
    tracking number, also when GLS's Track ID is given too."""
    subject = (
        "Que comece a contagem decrescente! Temos o seu envio 123456789011 de "
        "Loja Exemplo para entregar nos próximos dias."
    )
    result = _gls(subject, f"{subject}\n\nTrack ID: Z8K4M2Q9\nRemetente: Loja Exemplo")
    assert result is not None
    assert result.order_numbers == ()
    assert result.shipments[0].tracking_number == "123456789011"


_GLS_DELIVERED = (
    "Olá Alex,\n\nO seu pedido {order} de {shop} com o N.º de seguimento GLS"
    " 1234567890, já foi entregue."
)


@pytest.mark.parametrize(
    ("subject", "text", "sender", "merchant", "orders"),
    [
        (
            "O seu envio GLS foi entregue",
            _GLS_DELIVERED.format(order="4521-77", shop=shop),
            "noreply@gls-portugal.com",
            merchant,
            ("4521-77",),
        )
        for shop, merchant in (
            ("Casa do Gato", "Casa do Gato"),
            ("Loja do Gato", "Loja do Gato"),
            ("Mundo dos Brinquedos", "Mundo dos Brinquedos"),
            ("Pão de Açúcar", "Pão de Açúcar"),
            ("Casa das Flores do Porto", "Casa das Flores do Porto"),
            ("Exemplo e Filhos, Lda.", "Exemplo e Filhos"),
            ("Loja", None),
            ("Loja Exemplo <vendas@loja-exemplo.pt>", "Loja Exemplo"),
            ("Loja Exemplo (www.loja-exemplo.pt)", "Loja Exemplo"),
            ("Exemplo e Filhos, Lda. <vendas@exemplo.pt>", "Exemplo e Filhos"),
            ("Lda.", None),
            ("S.A.", None),
            ("Unipessoal Lda", None),
            (
                "Associação Cultural, Recreativa e Desportiva dos Amigos do Rancho"
                " Folclórico de Vila Exemplo",
                None,
            ),
        )
    ]
    + [
        (
            "O seu envio GLS foi entregue",
            _GLS_DELIVERED.format(order="4521-77", shop="Casa do Gato").replace(
                "Gato com", gap
            ),
            "noreply@gls-portugal.com",
            "Casa do Gato",
            ("4521-77",),
        )
        for gap in ("Gato\ncom", "Gato \n com", "Gato\n\ncom")
    ]
    + [
        (
            "O seu envio GLS foi entregue",
            _GLS_DELIVERED.format(order="4521-77", shop="Casa do Gato").replace(
                "de Casa", "de\nCasa"
            ),
            "noreply@gls-portugal.com",
            "Casa do Gato",
            ("4521-77",),
        )
    ]
    + [
        (
            "O seu envio GLS foi entregue",
            _GLS_DELIVERED.format(order=order, shop="Bambu Exemplo"),
            "noreply@gls-portugal.com",
            "Bambu Exemplo",
            (),
        )
        for order in ("12.05", "18/12", "31-12")
    ]
    + [
        (
            COUNTDOWN.format(n="123456789011").replace(
                "Exemplostore.com", "Casa do Gato"
            ),
            "",
            "noreply@gls-portugal.com",
            "Casa do Gato",
            (),
        ),
        (
            "Oops! Tu envío 123456789011 de Mundo de los Juguetes no se ha podido entregar"
            " por Ausente",
            "",
            "noreply@gls-spain.es",
            "Mundo de los Juguetes",
            (),
        ),
        (
            "Oops! Tu envío 123456789011 de la tienda Ejemplo no se ha podido entregar"
            " por Ausente",
            "",
            "noreply@gls-spain.es",
            "Ejemplo",
            (),
        ),
        (
            "Oops! Tu envío 123456789011 de Tienda Ejemplo (pedidos@tienda-ejemplo.es)"
            " no se ha podido entregar por Ausente",
            "",
            "noreply@gls-spain.es",
            "Tienda Ejemplo",
            (),
        ),
    ],
)
def test_gls_templates_name_the_whole_shop(
    subject: str, text: str, sender: str, merchant: str | None, orders: tuple[str, ...]
) -> None:
    """GLS's templates name the shop up to their own next words (#35).

    Connectors such as "do", "dos", "das" and "de los" stay in the name, its
    legal form doesn't, and "Loja" or a legal form alone names none, nor does
    a name of over 60 characters. An address or link after the name ends it,
    with its brackets; a line break may come before or after it. A "pedido"
    refused as a date still has its shop.
    """
    result = _gls(subject, text, sender)
    assert result is not None
    assert (result.merchant, result.order_numbers) == (merchant, orders)


@pytest.mark.parametrize(
    ("reference", "shop", "merchant"),
    [
        ("PT-458213", "Casa Exemplo", "Casa Exemplo"),
        ("#100234", "Casa Exemplo", "Casa Exemplo"),
        ("PT100234", "Casa Exemplo", "Casa Exemplo"),
        ("ORD-2026-4521", "Casa Exemplo", "Casa Exemplo"),
        ("4521-77", "Loja Exemplo Online", "Loja Exemplo Online"),
        ("4521-77", "Tienda Exemplo", "Tienda Exemplo"),
        ("4521-77", "loja Exemplo", "Exemplo"),
        ("4521-77", "Loja do Gato", "Loja do Gato"),
        ("4521-77", "Loja", None),
    ],
)
def test_gls_portugal_s_delivered_notice_names_the_shop(
    reference: str, shop: str, merchant: str | None
) -> None:
    """The shop after any of its order references; a capitalised "Loja" is its name's (#35).

    "da loja Exemplo" names the shop Exemplo; "Loja" alone names none. The
    reference is the shop's order, "4521-77" too, which can't be a date.
    """
    result = _gls(
        "O seu envio GLS foi entregue",
        f"Olá Alex,\n\nO seu pedido {reference} de {shop} com o N.º de seguimento"
        " GLS 1234567890, já foi entregue.",
    )
    assert result is not None
    assert (result.kind, result.merchant) == (MailKind.DELIVERED, merchant)
    assert result.order_numbers == (reference.removeprefix("#"),)


@pytest.mark.parametrize("domain", ["gls-portugal.pt", "gls-portugal.com"])
def test_gls_portugal_sends_from_both_its_domains(
    domain: str, verdict_for: VerdictFor
) -> None:
    """GLS Portugal sends from both domains its security advice names: each
    is a verified GLS sender, read by GLS's reader (#32)."""
    raw = (FIXTURES / "gls_flex_pt.eml").read_bytes()
    message = message_from_bytes(
        raw.replace(b"gls-portugal.pt", domain.encode()),
        mailbox="alex@example.com",
        provider_id="gls_flex_pt",
        provider="google",
    )
    verdict = verdict_for(message)
    assert verdict.verified

    result = parse_message(message, verdict, LISBON)

    assert result.parser == "gls"
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    [shipment] = result.shipments
    assert (shipment.carrier, shipment.tracking_number) == ("gls", "620417393436")


# Carriers' e-mails in each language, with the status label of a parcel on
# its way expected today (#34): sender, parser, number, subject, label.
_ON_ITS_WAY = {
    "pt": (
        "noreply@ctt.pt",
        "ctt",
        "RR123456785PT",
        "A sua encomenda",
        "Estado: Em trânsito\n\nData prevista de entrega: 10/12/2026",
    ),
    "en": (
        "noreply@dpd.com",
        "dpd",
        "09981234567890",
        "Your parcel",
        "Status: In transit\n\nExpected delivery: today",
    ),
    "es": (
        "notificaciones@seur.com",
        "seur",
        "0628174539",
        "Tu envío",
        "Estado: En tránsito\n\nFecha prevista de entrega: hoy",
    ),
    "de": (
        "noreply@dhl.de",
        "dhl",
        "JJD000390001234567890",
        "Ihre Sendung",
        "Sendungsstatus: Unterwegs\n\nVoraussichtliche Zustellung: heute",
    ),
    "fr": (
        "noreply@dpd.fr",
        "dpd",
        "09981234567890",
        "Votre colis",
        "Statut : En transit\n\nLivraison prévue : aujourd'hui",
    ),
    "it": (
        "noreply@dhl.it",
        "dhl",
        "1234567891",
        "La tua spedizione",
        "Stato: In transito\n\nConsegna prevista: oggi",
    ),
    "nl": (
        "noreply@dpd.nl",
        "dpd",
        "09981234567890",
        "Je pakket",
        "Status: Onderweg\n\nVerwachte bezorging: vandaag",
    ),
}


def _carrier_mail(
    lang: str, line: str, *, label: bool = True, hour: int = 9
) -> ParseResult | None:
    """Read a carrier's e-mail of Thursday 10 December 2026 in ``lang``.

    ``line`` follows the status label of a parcel on its way expected
    today, with ``label``; the e-mail is sent at ``hour`` in Lisbon.
    """
    sender, parser, number, subject, status = _ON_ITS_WAY[lang]
    domain = sender.split("@")[1]
    body = f"{status}\n\n{line}" if label else line
    message = MailMessage(
        message_id=f"<34.{lang}@{domain}>",
        provider_id="test",
        provider="google",
        mailbox="alex@example.com",
        sender=sender,
        sender_name="Carrier",
        subject=f"{subject} {number}",
        date=datetime(2026, 12, 10, hour, 0, tzinfo=LISBON),
        text=f"Hello Alex,\n\n{body}\n\nTracking number: {number}\n",
    )
    verdict = SenderVerdict(domain=domain, authenticated=True, known=True)
    return parse_carrier(message, verdict, LISBON, parser)


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        ("pt", "As suas 2 encomendas foram entregues hoje às 14:32."),
        ("es", "Tus 2 envíos han sido entregados hoy a las 14:32."),
        ("es", "Tus envíos fueron entregados hoy a las 14:32."),
        ("fr", "Vos 2 colis ont été livrés aujourd'hui à 14h32."),
        ("it", "Le tue spedizioni sono state consegnate oggi alle 14:32."),
        ("pt", "As encomendas foram entregues hoje às 14:32."),
        ("pt", "Encomendas entregues: 2"),
        ("fr", "Colis livrés : 2"),
    ],
)
def test_several_parcels_delivered_in_one_sentence(lang: str, line: str) -> None:
    """The e-mail's parcels delivered today, at a time, or counted on a label (#34)."""
    result = _carrier_mail(lang, line, label=False, hour=16)
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    assert result.confidence >= CONFIDENCE_APPLY


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        (
            "pt",
            "As encomendas que foram entregues podem ser devolvidas no prazo de 30 dias.",
        ),
        ("pt", "Em 2025 foram entregues mais de 100 milhões de encomendas pelos CTT."),
        ("es", "En 2025, el 98 % de los envíos fueron entregados a tiempo."),
        ("pt", "As encomendas entregues em Cacifo ficam disponíveis durante 3 dias."),
        ("fr", "Vos colis livrés peuvent être notés dans l'app."),
        ("pt", "As suas encomendas foram entregues à transportadora e chegam amanhã."),
        ("pt", "Encomendas entregues: avalie-as na app."),
        ("it", "Le tue spedizioni non sono ancora state consegnate."),
        ("pt", "As suas encomendas foram entregues hoje em 98% dos casos no prazo."),
    ],
)
def test_plural_deliveries_in_general_stay_out(lang: str, line: str) -> None:
    """Relative clauses, statistics, footers, hand-overs and negations deliver nothing."""
    result = _carrier_mail(lang, f"{_ON_ITS_WAY[lang][3]} está a caminho.\n\n{line}")
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        ("en", "Your parcel can't be out for delivery today."),
        ("en", "Out for delivery - not today."),
        ("pt", "Em distribuição: hoje não."),
        ("en", "Out for delivery: tomorrow."),
        ("pt", "Em distribuição: amanhã."),
        ("en", "Your parcel will be out for delivery on the 14th."),
        ("de", "Ihre Sendung geht erst nächste Woche in Zustellung."),
        ("fr", "Votre colis ne partira en livraison que demain."),
        ("it", "La spedizione andrà in consegna solo domani."),
        ("es", "Tu envío tampoco está hoy en reparto."),
        ("pt", "Nenhuma encomenda está hoje em distribuição na sua zona."),
        ("en", "Next: Out for delivery"),
        ("pt", "Próxima etapa: em distribuição"),
        ("de", "Nächster Status: In Zustellung"),
        ("en", "Not today, but out for delivery tomorrow."),
        ("de", "Heute nicht - morgen in Zustellung."),
        ("en", "Not yet: out for delivery."),
        ("de", "Noch nicht: in Zustellung."),
        ("pt", "Talvez hoje: em distribuição."),
    ],
)
def test_an_early_out_for_delivery_mention_keeps_the_label(
    lang: str, line: str
) -> None:
    """A mention for another day, denied, or a next step keeps a parcel in transit (#34).

    The carrier's label says in transit, expected today: the Live
    Activity waits for real news that it's out for delivery.
    """
    result = _carrier_mail(lang, line)
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        ("de", "Keine Sorge Ihre Sendung ist heute in Zustellung."),
        ("es", "Tu envío está en reparto y llegará a media mañana."),
        ("nl", "Je pakket is in bezorging en komt in de loop van de morgen."),
        ("en", "The parcel you ordered on Monday is out for delivery."),
        ("pt", "A sua encomenda já não está atrasada e está hoje em distribuição."),
        ("en", "Your parcel is out for delivery today."),
        ("en", "No worries: out for delivery today!"),
        ("en", "Today, not tomorrow: your parcel is out for delivery."),
        ("en", "Not tomorrow, today: your parcel is out for delivery."),
        ("fr", "Pas demain, aujourd'hui : votre colis est en cours de livraison."),
        ("it", "Non domani, oggi: la tua spedizione è in consegna."),
        ("de", "Nicht morgen \u2013 heute: Ihre Sendung ist in Zustellung."),
        ("es", "Hoy, no mañana: tu envío está en reparto."),
        ("pt", "Nenhuma encomenda fica para trás e a sua está hoje em distribuição."),
        ("de", "Ihre Sendung ist seit dem frühen Morgen in Zustellung."),
    ],
)
def test_a_real_out_for_delivery_statement_beats_the_label(
    lang: str, line: str
) -> None:
    """A real statement still makes the parcel out for delivery under the label."""
    result = _carrier_mail(lang, line)
    assert result is not None
    assert result.kind is MailKind.OUT_FOR_DELIVERY


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        ("pt", "Nenhuma das suas encomendas foi entregue hoje."),
        ("en", "None of your parcels have been delivered yet."),
        ("it", "Nessuna delle tue spedizioni è stata consegnata oggi."),
        ("es", "Ninguno de tus envíos ha sido entregado todavía."),
    ],
)
def test_none_of_the_parcels_delivered_is_no_delivery(lang: str, line: str) -> None:
    """A statement about none of the parcels gives no status (#34)."""
    result = _carrier_mail(lang, line, label=False, hour=16)
    assert result is not None
    assert result.kind is not MailKind.DELIVERED


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        ("pt", "As suas encomendas foram entregues hoje à transportadora."),
        ("pt", "As suas 2 encomendas foram entregues hoje às 08:42 ao estafeta."),
        ("pt", "Os seus pedidos foram entregues hoje ao nosso parceiro logístico."),
        ("es", "Tus envíos fueron entregados a SEUR a las 08:42."),
        (
            "fr",
            "Vos 2 colis ont été livrés aujourd'hui à notre partenaire de livraison.",
        ),
        ("it", "I tuoi pacchi sono stati consegnati al corriere alle 08:42."),
        ("pt", "A sua encomenda foi entregue hoje à transportadora."),
        ("es", "Tu envío ha sido entregado hoy a SEUR."),
        ("it", "La tua spedizione è stata consegnata oggi al corriere."),
    ],
)
def test_parcels_delivered_to_a_carrier_were_handed_over(lang: str, line: str) -> None:
    """Delivered to a carrier, a courier, an agency or a partner: on their way.

    One parcel or several, past a day or a time.
    """
    result = _carrier_mail(lang, line, label=False, hour=16)
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT


@pytest.mark.parametrize(
    ("lang", "line"),
    [
        (
            "nl",
            "Je pakket is vandaag om 08:42 bezorgd bij het DHL ServicePoint Tabak Zon.",
        ),
        (
            "en",
            "Your parcel was delivered today at 08:42 to the DPD Pickup shop Exemplo.",
        ),
    ],
)
def test_a_carriers_point_is_no_hand_over(lang: str, line: str) -> None:
    """A carrier's name before its point names a place, not the carrier."""
    result = _carrier_mail(lang, line, label=False, hour=16)
    assert result is not None
    assert result.kind is not MailKind.IN_TRANSIT


@pytest.mark.parametrize(
    ("line", "subject"),
    [
        (
            "A sua encomenda 09981234567890 de Loja Exemplo está disponível no DPD "
            "Pickup Papelaria Sol, Rua Exemplo 1, 2840-123 Quintela, até 24/11/2026.",
            "A sua encomenda está disponível num DPD Pickup",
        ),
        (
            "Tu paquete 09981234567890 de Tienda Ejemplo está disponible en el DPD "
            "Pickup Papelaria Sol, Rua Exemplo 1, 2840-123 Quintela, hasta el 24/11/2026.",
            "Tu paquete está disponible en un DPD Pickup",
        ),
    ],
    ids=["pt", "es"],
)
def test_dpd_pickup_says_where_and_until_when(line: str, subject: str) -> None:
    """DPD's notice that a parcel waits at a DPD Pickup is ready for pickup,
    with the point and the last day (#50)."""
    message = _message(
        f"Olá Alex,\n{line}\n",
        subject,
        sender="noreply@dpd.pt",
        sender_name="DPD Portugal",
    )
    verdict = SenderVerdict(domain="dpd.pt", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "dpd")
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP
    [shipment] = result.shipments
    assert shipment.eta is not None
    assert (shipment.tracking_number, shipment.pickup_point, shipment.eta.end) == (
        "09981234567890",
        "DPD Pickup Papelaria Sol, Rua Exemplo 1, 2840-123 Quintela",
        date(2026, 11, 24),
    )


@pytest.mark.parametrize(
    "line",
    [
        "A sua encomenda 09981234567890 de Loja Exemplo está disponível no DPD Pickup:",
        "Tu paquete 09981234567890 de Tienda Ejemplo está disponible en el DPD Pickup:",
    ],
    ids=["pt", "es"],
)
def test_dpd_pickup_named_on_the_next_line(line: str) -> None:
    """The DPD Pickup's name on the line after "no DPD Pickup:" is the point
    (#53)."""
    message = _message(
        f"Olá Alex,\n{line}\nPapelaria Sol\nRua Exemplo 1\n2840-123 Quintela\n"
        "Pode levantá-la até 24/11/2026.\n",
        "A sua encomenda está disponível num DPD Pickup",
        sender="noreply@dpd.pt",
        sender_name="DPD Portugal",
    )
    verdict = SenderVerdict(domain="dpd.pt", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "dpd")
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP
    [shipment] = result.shipments
    assert shipment.pickup_point == "Papelaria Sol"


def test_a_dpd_pickup_advert_is_no_parcel() -> None:
    """ "Disponível no DPD Pickup:" over a line that names no point, without
    a tracking number or a last day to collect, is an advert (#53)."""
    message = _message(
        "Olá,\nDisponível no DPD Pickup:\nConsulte os pontos no mapa",
        "Conheça o DPD Pickup",
        sender="noreply@dpd.pt",
        sender_name="DPD Portugal",
    )
    verdict = SenderVerdict(domain="dpd.pt", authenticated=True, known=True)
    assert parse_carrier(message, verdict, LISBON, "dpd") is None


# DHL eCommerce's real notice sticks two words together, "receberáo".
_DHL_ECOMMERCE_REAL = (
    "Olá Ana Exemplo,\nBrevemente receberáo seu envio de Loja Exemplo Express "
    "Ltd.(Not Sel! Pode fazer o seguimento do seu envio aqui.\nConfirme a morada de "
    "entrega. Se não estiver correta, pode alterá-la aqui.\nDados de entrega\n"
    "Data prevista de entrega: Segunda-feira, 28 de Dezembro de 26\n"
    "Numero de envio: CE123456785DE .\nMorada de entrega: Rua Exemplo 1\n"
    "Cidade de entrega: 1000001, lisboa\n\n"
    "Não vai estar em casa? Altere agora a entrega do seu envio.\n"
)
_DHL_ECOMMERCE_SPELT = (
    "Olá,\n\nBrevemente receberá o seu envio de Loja Exemplo! Pode acompanhá-lo "
    "em dhl.com.\n\nData prevista de entrega: Segunda-feira, 28 de Dezembro de "
    "2026\n\nNumero de envio: CE123456785DE .\n\nObrigado,\nDHL eCommerce\n"
)


@pytest.mark.parametrize(
    ("text", "shop"),
    [
        (_DHL_ECOMMERCE_REAL, "Loja Exemplo Express Ltd"),
        (_DHL_ECOMMERCE_SPELT, "Loja Exemplo"),
    ],
    ids=["real", "spelt"],
)
def test_dhl_ecommerce_portugal_notice_applies(text: str, shop: str) -> None:
    """DHL eCommerce's Portuguese notice says the parcel is on its way, with
    its day and the shop, confidently enough to apply by itself, also with
    its template's two words stuck together (#50)."""
    message = _message(
        text,
        "DHL-Notif. Entrega CE123456785DE",
        sender="noreply@dhl.com",
        sender_name="DHL",
    )
    message.date = datetime(2026, 12, 24, 3, 31, tzinfo=UTC)
    verdict = SenderVerdict(domain="dhl.com", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.IN_TRANSIT
    assert result.confidence >= CONFIDENCE_APPLY
    assert result.merchant == shop
    [shipment] = result.shipments
    assert (shipment.tracking_number, shipment.eta) == (
        "CE123456785DE",
        Eta(date(2026, 12, 28), date(2026, 12, 28)),
    )


def test_dpd_pickup_footer_isnt_a_pickup() -> None:
    """A delivery's footer, "disponível no DPD Pickup mais próximo", leaves it
    delivered (#50)."""
    message = _message(
        "Olá Alex,\nA sua encomenda 09981234567890 foi entregue hoje às 10:12.\n"
        "Serviço disponível no DPD Pickup mais próximo.\n",
        "A sua encomenda foi entregue",
        sender="noreply@dpd.pt",
        sender_name="DPD Portugal",
    )
    verdict = SenderVerdict(domain="dpd.pt", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "dpd")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
