"""Tests for reading how long a shop takes returns from its e-mails."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.parcels.parsers import parse_message
from custom_components.parcels.parsers.base import MailMessage, SenderVerdict
from custom_components.parcels.parsers.return_window import (
    ReturnWindow,
    find_return_window,
)

REF = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
LAST_DAY = date(2026, 12, 30)


@pytest.mark.parametrize(
    "text",
    [
        "Free returns until 30 December.",
        "Return window closes on 30 December.",
        "Pode devolver até 30/12.",
        "Puedes devolverlo hasta el 30/12.",
        "Rückgabe bis 30.12.2026 möglich.",
        "Retour possible jusqu'au 30/12.",
        "Reso gratuito entro il 30/12.",
        "Retourneren kan tot 30-12-2026.",
        "Print your return label. Free returns until 30 December.",
        "Send it back to us until 30 December; the label is in the box.",
        "Restituisci o sostituisci articoli: idoneo fino al 30 dicembre 2026.",
        "Christmas returns: anything bought now can be returned until 30 December.",
    ],
)
def test_a_last_day_to_return(text: str, tz: ZoneInfo) -> None:
    """A date after a return word and "until", "até", "bis"... is the last day."""
    assert find_return_window(text, REF, tz) == ReturnWindow(until=LAST_DAY)


@pytest.mark.parametrize(
    ("text", "days"),
    [
        ("You have 30 days to return it.", 30),
        ("You can return items within 30 days of delivery.", 30),
        ("Tens 30 dias para devolver a encomenda.", 30),
        ("Devolução gratuita em 30 dias.", 30),
        ("Tienes 30 días para devolverlo.", 30),
        ("100 Tage Rückgaberecht.", 100),
        ("Rückgabe innerhalb von 14 Tagen.", 14),
        ("Retour sous 30 jours.", 30),
        ("Reso entro 30 giorni.", 30),
        ("30 dagen bedenktijd.", 30),
        ("Retourneren binnen 30 dagen.", 30),
        ("Return period: 30 days.", 30),
        ("Plazo de devolución: 30 días.", 30),
        ("Rückgabefrist: 30 Tage.", 30),
        ("Délai de retour : 30 jours.", 30),
        ("Prazo de devolução: 30 dias.", 30),
    ],
)
def test_days_to_return(text: str, days: int, tz: ZoneInfo) -> None:
    """A number of days with a return word counts from the delivery."""
    assert find_return_window(text, REF, tz) == ReturnWindow(days=days)


@pytest.mark.parametrize(
    "text",
    [
        "Refunds within 14 days of receiving your return.",
        "We process your return within 14 days.",
        "If not collected by 30/12, it will be returned to the sender.",
        "Your return label expires on 30/11.",
        "Delivery in 3-5 days. Returns are free.",
        "Track your parcel until 30 December.",
        "Returns accepted within 2 days.",
        "Free returns until 30 November 2026.",
        "If nobody is home, the courier will return it to the sender by 30 December.",
        "Se ninguém estiver, será devolvida ao remetente até 30/12.",
        "Si no hay nadie, se devolverá al remitente hasta el 30/12.",
        "Wird an den Absender zurückgesendet bis 30.12.2026.",
        "Sinon, il sera retourné à l'expéditeur jusqu'au 30/12.",
        "Altrimenti sarà reso al mittente entro il 30/12.",
        "Anders gaat het retour naar de afzender tot 30-12-2026.",
        "Your return label is valid until 30 December.",
        "A etiqueta de devolução é válida até 30/12.",
        "La etiqueta de devolución es válida hasta el 30/12.",
        "Das Rücksendeetikett ist gültig bis 30.12.2026.",
        "L'étiquette de retour est valable jusqu'au 30/12.",
        "L'etichetta di reso è valida fino al 30/12.",
        "Het retourlabel is geldig tot 30-12-2026.",
        "Your return label is valid for 30 days.",
        "Free returns and delivery by 24 December when you order today.",
        "Free returns, delivery by 18 December.",
        "Kostenlose Rücksendung und Lieferung bis 24.12.",
        "Devoluções grátis e entrega até 24/12.",
        "Devoluciones gratis y entrega hasta el 24/12.",
        "Retour gratuit et livraison avant le 24/12.",
        "Reso gratuito e consegna entro il 24/12.",
        "Return shipping takes up to 10 days.",
        "If you don't pick it up within 7 days, we'll send it back to our warehouse.",
        "La devolución del importe se hará en 14 días.",
        "Te devolveremos el importe en 14 días.",
        "Devolvemos o valor em 14 dias após recebermos o artigo.",
        "A devolução do dinheiro é feita em 10 dias.",
        "La consegna è resa disponibile entro il 20 dicembre.",
        "Il pacco sarà reso disponibile entro il 20 dicembre.",
    ],
)
def test_not_a_return_window(text: str, tz: ZoneInfo) -> None:
    """Refunds, pickup deadlines, labels, short or past days aren't one."""
    assert find_return_window(text, REF, tz) is None


def test_a_shops_parcel_gets_its_return_window(
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """Each shipment of a shop's e-mail gets what it says of returns."""
    message = load_eml("shop/delivered_es.eml")
    plain = parse_message(message, verdict_for(message), tz)
    assert [shipment.return_days for shipment in plain.shipments] == [None]

    message = replace(
        message, text=f"{message.text}\n\nTienes 30 días para devolverlo."
    )
    result = parse_message(message, verdict_for(message), tz)
    assert result.shipments
    assert [shipment.return_days for shipment in result.shipments] == [30] * len(
        result.shipments
    )


@pytest.mark.parametrize(
    "fixture", ["carriers/ctt_delivered_pt.eml", "carriers/ctt_locker_ready_pt.eml"]
)
def test_a_carriers_e_mail_says_nothing_of_returns(
    fixture: str,
    load_eml: Callable[..., MailMessage],
    verdict_for: Callable[..., SenderVerdict],
    tz: ZoneInfo,
) -> None:
    """A carrier doesn't set the shop's terms."""
    message = load_eml(fixture)
    message = replace(message, text=f"{message.text}\n\nTens 30 dias para devolver.")
    result = parse_message(message, verdict_for(message), tz)
    assert result.shipments
    assert all(shipment.return_days is None for shipment in result.shipments)


@pytest.mark.parametrize(
    ("text", "days"),
    [
        (
            "Para além da garantia de devolução no prazo de 30 dias, os clientes "
            "residentes na União Europeia têm o direito legal ao cancelamento/"
            "devolução no prazo de 14 dias consecutivos.",
            30,
        ),
        ("Tem o direito de devolução no prazo de 14 dias.", 14),
        ("Tienes derecho a la devolución en un plazo de 30 días.", 30),
        (
            "Rückgabe innerhalb von 14 Tagen. Freiwillige Rückgabe: 30 Tage.",
            30,
        ),
    ],
    ids=["amazon-pt", "legal-pt", "es-plazo", "longest"],
)
def test_a_number_of_days_is_never_a_last_day(
    text: str, days: int, tz: ZoneInfo
) -> None:
    """A number of days counts from the delivery, never from the e-mail; of
    several, the longest is the shop's own guarantee (#47)."""
    assert find_return_window(text, REF, tz) == ReturnWindow(days=days)
