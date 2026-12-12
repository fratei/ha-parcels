"""Tests for the carrier parsers' entry point and shared behaviour.

This module also holds the helpers the per-carrier test modules share. Each
carrier fixture is named ``<name>_<language>.eml`` and is read in the time
zone of a user who gets e-mails in that language.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time
import logging
from pathlib import Path
from time import perf_counter
from zoneinfo import ZoneInfo

import pytest

from custom_components.parcels.const import CONFIDENCE_APPLY, MailKind
from custom_components.parcels.parsers import carriers, senders
from custom_components.parcels.parsers.base import (
    CustomsDue,
    Eta,
    MailMessage,
    ParseResult,
    SenderVerdict,
)
from custom_components.parcels.parsers.carriers import CARRIER_PARSERS, parse_carrier
from custom_components.parcels.parsers.tracking import (
    normalize_tracking_number,
    tracking_url,
    validate_tracking_number,
)

type Loader = Callable[..., MailMessage]
type VerdictFor = Callable[..., SenderVerdict]

FIXTURES = Path(__file__).parent.parent / "fixtures" / "emails" / "carriers"
ZONES = {
    "pt": "Europe/Lisbon",
    "en": "Europe/London",
    "es": "Europe/Madrid",
    "de": "Europe/Berlin",
    "fr": "Europe/Paris",
    "it": "Europe/Rome",
    "nl": "Europe/Amsterdam",
}
# A clear layout and kind with a validated number.
CLEAR = 0.85
LISBON = ZoneInfo("Europe/Lisbon")
CTT = SenderVerdict(domain="ctt.pt", authenticated=True, known=True)


def zone(name: str) -> ZoneInfo:
    """Return the time zone of the user who gets fixture ``name``."""
    return ZoneInfo(ZONES[name.rsplit("_", 1)[1]])


def eta(
    day: str, start: str | None = None, end: str | None = None, *, until: str = ""
) -> Eta:
    """Build an Eta: one day with an optional window, or a range of days."""
    first = date.fromisoformat(day)
    return Eta(
        first,
        date.fromisoformat(until) if until else first,
        time.fromisoformat(start) if start else None,
        time.fromisoformat(end) if end else None,
    )


@dataclass(frozen=True, slots=True)
class Case:
    """What a carrier fixture must parse to.

    ``carrier`` defaults to ``parser``; ``event`` is a local ISO date and
    time in the fixture's time zone.
    """

    name: str
    parser: str
    kind: MailKind
    number: str
    carrier: str | None = None
    eta: Eta | None = None
    event: str | None = None
    pickup_point: str | None = None
    pickup_code: str | None = None
    merchant: str | None = None
    notes: tuple[str, ...] = ()
    customs: CustomsDue | None = None


def _load(
    name: str, load_eml: Loader, verdict_for: VerdictFor
) -> tuple[MailMessage, SenderVerdict, str]:
    """Load a fixture and check that it comes from a verified carrier sender.

    Returns the message, its verdict and the parser its sender routes to.
    """
    message = load_eml(f"carriers/{name}.eml")
    verdict = verdict_for(message)
    assert verdict.verified
    info = senders.lookup(message.sender_domain)
    assert info is not None
    assert info.parser in CARRIER_PARSERS
    return message, verdict, info.parser


def check_case(case: Case, load_eml: Loader, verdict_for: VerdictFor) -> None:
    """Assert that the fixture of ``case`` parses to what the case expects."""
    message, verdict, parser = _load(case.name, load_eml, verdict_for)
    assert parser == case.parser
    check_result(case, message, verdict)


def check_result(case: Case, message: MailMessage, verdict: SenderVerdict) -> None:
    """Assert that the carrier parser of ``case`` reads ``message`` as expected."""
    tz = zone(case.name)
    result = parse_carrier(message, verdict, tz, case.parser)
    assert result is not None
    carrier = case.carrier or case.parser
    assert result.parser == case.parser
    assert result.kind is case.kind
    assert result.merchant == case.merchant
    assert result.language == case.name.rsplit("_", 1)[1]
    assert result.notes == case.notes
    assert CLEAR <= result.confidence <= 1
    [shipment] = result.shipments
    assert shipment.carrier == carrier
    assert shipment.tracking_number == case.number
    assert normalize_tracking_number(case.number) == case.number
    assert validate_tracking_number(case.number, carrier)
    assert shipment.kind is case.kind
    assert shipment.eta == case.eta
    event = None
    if case.event is not None:
        event = datetime.fromisoformat(case.event).replace(tzinfo=tz)
    assert shipment.event_time == event
    assert shipment.pickup_point == case.pickup_point
    assert shipment.pickup_code == case.pickup_code
    assert shipment.customs == case.customs
    assert shipment.tracking_url == tracking_url(carrier, case.number)


def check_negative(name: str, load_eml: Loader, verdict_for: VerdictFor) -> None:
    """Assert that a carrier e-mail without parcel news parses to None."""
    message, verdict, parser = _load(name, load_eml, verdict_for)
    assert parse_carrier(message, verdict, zone(name), parser) is None


def _message(
    text: str,
    subject: str = "Atualização do seu envio",
    *,
    sender: str = "notificacoes@ctt.pt",
    sender_name: str = "CTT",
) -> MailMessage:
    """Return an e-mail with ``text`` as its body, from CTT by default."""
    return MailMessage(
        message_id="<20261117093000.ab12@mail.example.com>",
        provider_id="test",
        provider="google",
        mailbox="alex@example.com",
        sender=sender,
        sender_name=sender_name,
        subject=subject,
        date=datetime(2026, 11, 17, 9, 30, tzinfo=UTC),
        text=text,
    )


def _out_for_delivery(number: str) -> MailMessage:
    """Return a minimal CTT out-for-delivery e-mail about ``number``."""
    return _message(
        "Olá Alex Doe,\n"
        f"O seu objeto {number} está em distribuição e será entregue hoje"
        " entre as 14:00 e as 18:00.\n",
        subject=f"O seu objeto {number} está em distribuição",
    )


# One CTT notice written the ways real layouts vary.
LAYOUTS = {
    "sentence": (
        "O seu objeto RR123456785PT está em distribuição e será entregue hoje"
        " entre as 14:00 e as 18:00.\n"
    ),
    "rows": (
        "Número do objeto: RR123456785PT\n"
        "Estado: Em distribuição\n"
        "Janela horária: 14:00 - 18:00\n"
    ),
    "stacked": (
        "Número do objeto\nRR123456785PT\n\n"
        "Estado\nEm distribuição\n\n"
        "Janela horária\n14h00 - 18h00\n"
    ),
    "spaced": (
        "  NÚMERO DO OBJETO :   RR 1234 5678 5 PT\n\n"
        "  ESTADO :  EM DISTRIBUIÇÃO\n\n"
        "  JANELA HORÁRIA :  das 14h às 18h\n"
    ),
}

# Return-to-sender notices: parser, sender, subject and body.
RETURNS = {
    "pt": (
        "ctt",
        "notificacoes@ctt.pt",
        "Objeto devolvido ao remetente",
        "Olá Alex Doe,\nO seu objeto RR482915732PT foi devolvido ao remetente.\n",
    ),
    "en": (
        "ups",
        "pkginfo@ups.com",
        "UPS Update: Package Returned to Sender",
        "Hello Alex Doe,\n"
        "Your package 1ZX4V2690345127862 is being returned to the sender.\n",
    ),
    "es": (
        "seur",
        "notificaciones@seur.com",
        "Tu envío ha sido devuelto",
        "Hola Alex Doe,\nTu envío 0628174539 ha sido devuelto al remitente.\n",
    ),
    "de": (
        "dhl",
        "noreply@dhl.de",
        "Ihre Sendung wurde an den Absender zurückgesendet",
        "Hallo Alex Doe,\n"
        "Ihre DHL Sendung 00340434618273591202 wurde an den Absender"
        " zurückgesendet.\n",
    ),
}


def test_carrier_parsers() -> None:
    """Each carrier with a dedicated parser has its own id."""
    assert {
        "ctt",
        "ctt_expresso",
        "dpd",
        "gls",
        "seur",
        "ups",
        "dhl",
        "correos_express",
        "mrw",
        "nacex",
        "paack",
        "inpost",
        "vinted_go",
        "fedex",
    } == CARRIER_PARSERS


def test_carrier_parsers_match_the_sender_hints() -> None:
    """The handled ids are the carrier hints of the sender allow-list."""
    hints = {info.parser for info in senders.KNOWN_SENDERS.values()}
    assert hints >= CARRIER_PARSERS


def test_unknown_carrier_returns_none() -> None:
    """A parser id that isn't a carrier's gives no result."""
    message = _out_for_delivery("RR123456785PT")
    assert parse_carrier(message, CTT, LISBON, "postnl") is None


@pytest.mark.parametrize("layout", LAYOUTS)
def test_layouts_read_the_same(layout: str) -> None:
    """Sentences, label rows, stacked labels and odd spacing give one result."""
    message = _message(f"Olá Alex Doe,\n{LAYOUTS[layout]}")
    result = parse_carrier(message, CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert result.confidence >= CLEAR
    [shipment] = result.shipments
    assert shipment.tracking_number == "RR123456785PT"
    assert shipment.eta == eta("2026-11-17", "14:00", "18:00")


@pytest.mark.parametrize("language", RETURNS)
def test_return_to_sender(language: str) -> None:
    """A parcel on its way back to the shop is a return, in each language."""
    parser, sender, subject, text = RETURNS[language]
    message = _message(text, subject, sender=sender, sender_name=parser.upper())
    domain = sender.partition("@")[2]
    verdict = SenderVerdict(domain=domain, authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, parser)
    assert result is not None
    assert result.kind is MailKind.RETURN
    assert result.language == language
    assert result.confidence >= CLEAR
    [shipment] = result.shipments
    assert shipment.carrier == parser
    assert shipment.tracking_number is not None
    assert shipment.tracking_number in text


def test_pickup_deadline_warning_is_not_a_return() -> None:
    """A pickup notice saying when the parcel goes back stays a pickup notice."""
    message = _message(
        "Hallo Alex Doe,\n"
        "Ihre DHL Sendung 00340434618273591202 liegt in der Packstation 123"
        " zur Abholung bereit.\n"
        "Bitte holen Sie die Sendung bis zum 24.11.2026 ab, andernfalls wird sie"
        " an den Absender zurückgesendet.\n",
        "Ihre Sendung liegt zur Abholung bereit",
        sender="noreply@dhl.de",
        sender_name="DHL",
    )
    verdict = SenderVerdict(domain="dhl.de", authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, "dhl")
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP
    [shipment] = result.shipments
    assert shipment.pickup_point == "Packstation 123"
    assert shipment.eta == eta("2026-11-17", until="2026-11-24")


def _ctt_point(point: str) -> tuple[str, str, str, str, str]:
    """Return a CTT pickup sentence naming ``point``, then another sentence."""
    return (
        "ctt",
        "notificacoes@ctt.pt",
        "O seu objeto aguarda levantamento",
        f"Olá Alex Doe,\nO seu objeto RR123456785PT foi depositado no {point}."
        " Levante-o até 24-11-2026.\n",
        point,
    )


# Pickup sentences whose point is followed by another sentence: the parser,
# sender, subject, body and the point.
POINT_SENTENCES = {
    "inpost": (
        "inpost",
        "notificacoes@inpost.pt",
        "A sua encomenda está pronta para levantamento",
        "Olá Alex Doe,\nA sua encomenda 620417393912 está disponível no Locker"
        " PT-LIS-01. Levante-a no prazo de 3 dias.\n",
        "Locker PT-LIS-01",
    ),
    "ctt": (
        "ctt",
        "notificacoes@ctt.pt",
        "O seu objeto aguarda levantamento",
        "Olá Alex Doe,\nO seu objeto RR123456785PT aguarda levantamento no Cacifo"
        " CTT Av. Liberdade. Leve o código que lhe enviámos.\n",
        "Cacifo CTT Av. Liberdade",
    ),
    "dhl": (
        "dhl",
        "noreply@dhl.de",
        "Ihre Sendung liegt zur Abholung bereit",
        "Hallo Alex Doe,\nIhre DHL Sendung 00340434618273591202 liegt in der"
        " Packstation 123. Bitte holen Sie sie innerhalb von 7 Tagen ab.\n",
        "Packstation 123",
    ),
    "ctt-long-word": _ctt_point("Cacifo CTT Saldanha"),
    "ctt-short-word": _ctt_point("Cacifo CTT Sol"),
    "ctt-four-letters": _ctt_point("Loja CTT Lapa"),
    "ctt-company": _ctt_point("Ponto CTT Papelaria Exemplo, Lda"),
    "ctt-company-initials": _ctt_point("Ponto CTT Quiosque Exemplo, S.A"),
    "ctt-title": _ctt_point("Ponto CTT Farmácia Dr. Sá"),
    "ctt-initial": _ctt_point("Ponto CTT Papelaria J. Silva"),
    "ctt-initials": _ctt_point("Ponto CTT Quiosque C.C. Colombo"),
    "ctt-street": _ctt_point("Loja CTT R. Augusta"),
    "ctt-saint": _ctt_point("Ponto CTT Quiosque Sta. Apolónia"),
    "ctt-number": _ctt_point("Cacifo CTT 1234"),
    "ctt-block-letter": _ctt_point("Cacifo CTT Bloco B"),
    "ctt-building-letter": _ctt_point("Ponto CTT Edifício A"),
    "ctt-towers-letter": _ctt_point("Cacifo CTT Torres B"),
    "ctt-name-after-letter": _ctt_point("Ponto CTT Papelaria Torre A. Silva"),
    "ctt-name-after-letter-at-line-end": (
        "ctt",
        "notificacoes@ctt.pt",
        "O seu objeto aguarda levantamento",
        "Olá Alex Doe,\nO seu objeto RR123456785PT aguarda levantamento no Ponto"
        " CTT Papelaria Torre A. Silva\nLevante-o até 24-11-2026.\n",
        "Ponto CTT Papelaria Torre A. Silva",
    ),
    "ctt-code-after-letter": (
        "ctt",
        "notificacoes@ctt.pt",
        "O seu objeto aguarda levantamento",
        "Olá Alex Doe,\nO seu objeto RR123456785PT aguarda levantamento no Cacifo"
        " CTT Bloco B. PIN 4829.\n",
        "Cacifo CTT Bloco B",
    ),
    "ctt-thanks-after-word": (
        "ctt",
        "notificacoes@ctt.pt",
        "O seu objeto aguarda levantamento",
        "Olá Alex Doe,\nO seu objeto RR123456785PT aguarda levantamento no Cacifo"
        " CTT Sol. Obrigado.\n",
        "Cacifo CTT Sol",
    ),
    "ctt-thanks-after-unit-number": (
        "ctt",
        "notificacoes@ctt.pt",
        "O seu objeto aguarda levantamento",
        "Olá Alex Doe,\nO seu objeto RR123456785PT aguarda levantamento no Cacifo"
        " CTT Torre 2. Obrigado.\n",
        "Cacifo CTT Torre 2",
    ),
}


@pytest.mark.parametrize("case", POINT_SENTENCES)
def test_pickup_point_ends_with_its_sentence(case: str) -> None:
    """A point named in a sentence stops where the sentence ends.

    A full stop ends the name, except after an initial or an abbreviation that
    a name goes on after, as in "Av. Liberdade". After a letter naming a part
    of a building, as in "Bloco B.", the name goes on only when a name follows
    it, as in "Torre A. Silva".
    """
    parser, sender, subject, text, point = POINT_SENTENCES[case]
    message = _message(text, subject, sender=sender, sender_name=parser.upper())
    domain = sender.partition("@")[2]
    verdict = SenderVerdict(domain=domain, authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, parser)
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP
    [shipment] = result.shipments
    assert shipment.pickup_point == point


def test_number_with_a_bad_check_digit_is_not_used() -> None:
    """A number that fails its check digit isn't reported or trusted."""
    result = parse_carrier(_out_for_delivery("RR123456784PT"), CTT, LISBON, "ctt")
    assert result is not None
    assert [shipment.tracking_number for shipment in result.shipments] == [None]
    assert result.shipments[0].tracking_url is None
    assert result.notes == ("no_tracking_number",)
    assert result.confidence < CONFIDENCE_APPLY


def test_long_run_without_an_address_is_read_once() -> None:
    """A long run with no "@" doesn't slow a carrier e-mail down.

    Blanking e-mail addresses used to read such a run again from each of its
    characters: about 7 seconds for 60,000 characters.
    """
    message = _out_for_delivery("RR123456785PT")
    message = replace(message, text=message.text + "26-" * 20_000)
    start = perf_counter()
    result = parse_carrier(message, CTT, LISBON, "ctt")
    assert perf_counter() - start < 2
    assert result is not None
    assert result.kind is MailKind.OUT_FOR_DELIVERY
    assert [shipment.tracking_number for shipment in result.shipments] == [
        "RR123456785PT"
    ]


def test_code_only_email_gives_the_code_of_its_parcel() -> None:
    """A PIN for a parcel the e-mail names is a CODE result.

    The PIN isn't read as a second tracking number, and a PIN for no parcel
    gives no result.
    """
    sender = "notificaciones@seur.com"
    verdict = SenderVerdict(domain="seur.com", authenticated=True, known=True)
    message = _message(
        "Hola Alex Doe,\n"
        "El código de entrega de tu envío es 73915204.\n"
        "Número de envío: 0628174539\n",
        "Tu código de entrega",
        sender=sender,
        sender_name="SEUR",
    )
    result = parse_carrier(message, verdict, LISBON, "seur")
    assert result is not None
    assert result.kind is MailKind.CODE
    assert result.confidence >= CONFIDENCE_APPLY
    [shipment] = result.shipments
    assert shipment.kind is MailKind.CODE
    assert shipment.tracking_number == "0628174539"
    assert shipment.pickup_code == "73915204"
    assert shipment.eta is None
    no_parcel = _message(
        "Hola Alex Doe,\nTu código de entrega: 73915204\n",
        "Tu código de entrega",
        sender=sender,
        sender_name="SEUR",
    )
    assert parse_carrier(no_parcel, verdict, LISBON, "seur") is None


# Status e-mails with a code and an order number: the lines after the status
# line, the order numbers and the code they must give.
ORDER_AND_CODE = {
    "code_is_no_order": (
        "está em distribuição e será entregue hoje.\nCódigo de entrega do pedido: 4821\n",
        (),
        "4821",
    ),
    "order_is_no_code": (
        "está disponível para levantamento no Cacifo CTT Saldanha.\n"
        "Pedido n.º 48213\nCódigo de levantamento: 48213\n",
        ("48213",),
        None,
    ),
}


@pytest.mark.parametrize("case", ORDER_AND_CODE)
def test_code_and_order_number_stay_apart(case: str) -> None:
    """A code is never an order number, and an order number never a code."""
    lines, orders, code = ORDER_AND_CODE[case]
    message = _message(f"Olá Alex Doe,\nO seu objeto RR123456785PT {lines}")
    result = parse_carrier(message, CTT, LISBON, "ctt")
    assert result is not None
    assert result.order_numbers == orders
    [shipment] = result.shipments
    assert shipment.tracking_number == "RR123456785PT"
    assert shipment.order_numbers == orders
    assert shipment.pickup_code == code


def test_tracking_number_is_never_the_code() -> None:
    """A tracking number written after a code label isn't the code."""
    rows = "Olá Alex Doe,\nN.º do objeto: 7391520486\nEstado: Em distribuição\n"
    for line, code in (
        ("Código de entrega: 7391520486\n", None),
        ("Código de entrega do objeto 7391520486: 4821\n", "4821"),
    ):
        result = parse_carrier(_message(rows + line), CTT, LISBON, "ctt")
        assert result is not None
        assert result.kind is MailKind.OUT_FOR_DELIVERY
        [shipment] = result.shipments
        assert shipment.tracking_number == "7391520486"
        assert shipment.pickup_code == code


def test_failure_returns_none_and_logs_no_email_content(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A parser error gives None and logs no e-mail text."""
    message = _out_for_delivery("RR123456785PT")

    def fail(*args: object) -> ParseResult:
        raise ValueError(message.text)

    monkeypatch.setattr(carriers, "parse_with_spec", fail)
    with caplog.at_level(logging.DEBUG):
        assert parse_carrier(message, CTT, LISBON, "ctt") is None
    assert "ValueError" in caplog.text
    assert "Alex Doe" not in caplog.text
    assert "distribuição" not in caplog.text
    assert all(record.exc_info is None for record in caplog.records)


def test_every_fixture_has_expectations() -> None:
    """Each carrier fixture is checked by one of the carrier test modules."""
    # Imported here: those modules import this one.
    from . import (
        test_carriers_es,
        test_carriers_fedex,
        test_carriers_intl,
        test_carriers_lockers,
        test_carriers_pt,
    )

    modules = (
        test_carriers_pt,
        test_carriers_es,
        test_carriers_intl,
        test_carriers_lockers,
        test_carriers_fedex,
    )
    names = [case.name for module in modules for case in module.CASES]
    names += [name for module in modules for name in module.NEGATIVE]
    # Fixtures that a test of their own checks.
    names += [
        name for module in modules for name in getattr(module, "CHECKED_ALONE", ())
    ]
    assert len(names) == len(set(names))
    assert set(names) == {path.stem for path in FIXTURES.glob("*.eml")}


# A delivery's clock said with a past day, and how many days ago that is.
PAST_DAY_CLOCKS = [
    pytest.param("O objeto RR123456785PT foi entregue ontem às 18:40.", 1, id="pt"),
    pytest.param("Tu envío RR123456785PT fue entregado ayer a las 18:40.", 1, id="es"),
    pytest.param(
        "Your package RR123456785PT was delivered yesterday at 18:40.", 1, id="en"
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde gestern um 18:40 Uhr zugestellt.",
        1,
        id="de",
    ),
    pytest.param("Votre colis RR123456785PT a été livré hier à 18h40.", 1, id="fr"),
    pytest.param(
        "Il tuo pacco RR123456785PT è stato consegnato ieri alle 18:40.", 1, id="it"
    ),
    pytest.param("Je pakket RR123456785PT is gisteren om 18:40 bezorgd.", 1, id="nl"),
    pytest.param(
        "Ontem, o objeto RR123456785PT foi entregue às 18:40.", 1, id="pt-first"
    ),
    pytest.param(
        "O objeto RR123456785PT foi entregue ontem, pelas 18:40.", 1, id="pt-comma"
    ),
    pytest.param(
        "Your package RR123456785PT was delivered at 6:40 PM yesterday.",
        1,
        id="en-after",
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde um 18:40 Uhr gestern zugestellt.",
        1,
        id="de-after",
    ),
    pytest.param(
        "Votre colis RR123456785PT a été livré à 18h40 hier.", 1, id="fr-after"
    ),
    pytest.param(
        "O objeto RR123456785PT foi entregue anteontem às 18:40.", 2, id="pt-before"
    ),
    pytest.param(
        "O objeto RR123456785PT foi entregue antes de ontem às 18:40.",
        2,
        id="pt-before-words",
    ),
    pytest.param(
        "Tu envío RR123456785PT fue entregado anteayer a las 18:40.",
        2,
        id="es-before",
    ),
    pytest.param(
        "Your package RR123456785PT was delivered the day before yesterday at 18:40.",
        2,
        id="en-before",
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde vorgestern um 18:40 Uhr zugestellt.",
        2,
        id="de-before",
    ),
    pytest.param(
        "Votre colis RR123456785PT a été livré avant-hier à 18h40.",
        2,
        id="fr-before",
    ),
    pytest.param(
        "Il tuo pacco RR123456785PT è stato consegnato l'altro ieri alle 18:40.",
        2,
        id="it-before",
    ),
    pytest.param(
        "Je pakket RR123456785PT is eergisteren om 18:40 bezorgd.",
        2,
        id="nl-before",
    ),
    # A part of the day, "about", or the day after the clock.
    pytest.param(
        "O objeto RR123456785PT foi entregue ontem à tarde, às 18:40.",
        1,
        id="pt-afternoon",
    ),
    pytest.param(
        "O objeto RR123456785PT foi entregue ontem ao fim do dia (18:40).",
        1,
        id="pt-end-of-day",
    ),
    pytest.param(
        "O objeto RR123456785PT foi entregue ontem ao final do dia, por volta das"
        " 18:40.",
        1,
        id="pt-end-of-day-about",
    ),
    pytest.param(
        "O objeto RR123456785PT foi entregue às 18:40 de ontem.",
        1,
        id="pt-of-yesterday",
    ),
    pytest.param(
        "Tu envío RR123456785PT fue entregado ayer por la tarde a las 18:40.",
        1,
        id="es-afternoon",
    ),
    pytest.param(
        "Tu envío RR123456785PT fue entregado a las 18:40 de ayer.",
        1,
        id="es-of-yesterday",
    ),
    pytest.param(
        "Tu envío RR123456785PT fue entregado anteayer por la tarde a las 18:40.",
        2,
        id="es-before-afternoon",
    ),
    pytest.param(
        "Your package RR123456785PT was delivered yesterday evening at 6:40 pm.",
        1,
        id="en-evening",
    ),
    pytest.param(
        "Your package RR123456785PT was delivered on yesterday's round at 18:40.",
        1,
        id="en-round",
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde gestern Abend um 18:40 Uhr zugestellt.",
        1,
        id="de-evening",
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde gestern gegen 18:40 Uhr zugestellt.",
        1,
        id="de-around",
    ),
    pytest.param(
        "Votre colis RR123456785PT a été livré hier soir à 18h40.",
        1,
        id="fr-evening",
    ),
    pytest.param(
        "Il tuo pacco RR123456785PT è stato consegnato ieri sera alle 18:40.",
        1,
        id="it-evening",
    ),
    pytest.param(
        "Il tuo pacco RR123456785PT è stato consegnato ieri pomeriggio alle 18:40.",
        1,
        id="it-afternoon",
    ),
    pytest.param(
        "Il tuo pacco RR123456785PT è stato consegnato alle 18:40 di ieri.",
        1,
        id="it-of-yesterday",
    ),
    pytest.param(
        "Je pakket RR123456785PT is gisteravond om 18:40 bezorgd.",
        1,
        id="nl-evening",
    ),
    pytest.param(
        "Je pakket RR123456785PT is gisteren in de avond om 18:40 bezorgd.",
        1,
        id="nl-in-the-evening",
    ),
    pytest.param(
        "Je pakket RR123456785PT is gisteren rond 18:40 bezorgd.",
        1,
        id="nl-around",
    ),
]


def _sent_at(text: str, hour: int) -> MailMessage:
    return replace(
        _message(f"{text}\n", subject="RR123456785PT"),
        date=datetime(2026, 11, 27, hour, 30, tzinfo=UTC),
    )


@pytest.mark.parametrize("hour", [15, 21])
@pytest.mark.parametrize(("text", "days"), PAST_DAY_CLOCKS)
def test_clock_said_with_a_past_day_keeps_that_day(
    text: str, days: int, hour: int
) -> None:
    """A delivery "yesterday at 18:40" happened yesterday.

    Read after 18:40, it used to become today at 18:40; read before, a time
    still to come, so it had none.
    """
    result = parse_carrier(_sent_at(text, hour), CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time == datetime(2026, 11, 27 - days, 18, 40, tzinfo=LISBON)


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(
            "Your package RR123456785PT, shipped yesterday, was delivered at 14:00.",
            id="shipped-yesterday",
        ),
        pytest.param(
            "Your package RR123456785PT, shipped yesterday evening, was delivered"
            " at 14:00.",
            id="shipped-yesterday-evening",
        ),
        pytest.param(
            "Your package RR123456785PT: ordered yesterday, delivered today at 14:00.",
            id="today-after-yesterday",
        ),
        pytest.param(
            "Yesterday we tried, and today your package RR123456785PT was delivered"
            " at 14:00.",
            id="yesterday-then-today",
        ),
        pytest.param(
            "A encomenda RR123456785PT de 20/11 entregue hoje às 14:00.",
            id="date-then-today",
        ),
        # "hier" is "here" in German and Dutch.
        pytest.param(
            "Ihre Sendung RR123456785PT wurde hier um 14:00 Uhr zugestellt.",
            id="de-hier",
        ),
        pytest.param("Je pakket RR123456785PT is hier om 14:00 bezorgd.", id="nl-hier"),
    ],
)
def test_clock_without_its_own_past_day_is_today(text: str) -> None:
    """A past day elsewhere in the sentence leaves the clock today's."""
    result = parse_carrier(_sent_at(text, 21), CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time == datetime(2026, 11, 27, 14, 0, tzinfo=LISBON)


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(
            "Primeira tentativa: ontem às 18:40. 2.ª tentativa: o objeto"
            " RR123456785PT foi entregue hoje.",
            id="pt-attempt-before",
        ),
        pytest.param(
            "Ontem às 18:40 não estava ninguém em casa. Hoje, o objeto"
            " RR123456785PT foi entregue.",
            id="pt-nobody-home",
        ),
        pytest.param(
            "O objeto RR123456785PT foi entregue hoje. A primeira tentativa foi"
            " ontem às 18:40.",
            id="pt-attempt-after",
        ),
        pytest.param(
            "We tried yesterday at 18:40. Your package RR123456785PT was delivered"
            " today.",
            id="en",
        ),
        pytest.param(
            "Premier passage : hier à 18h40. Votre colis RR123456785PT a été livré"
            " aujourd'hui.",
            id="fr",
        ),
    ],
)
def test_another_sentences_past_day_isnt_the_delivery_time(text: str) -> None:
    """An attempt "yesterday at 18:40" on the delivery's line isn't its time.

    It made a delivery of today one of yesterday, too old to announce.
    """
    result = parse_carrier(_sent_at(text, 15), CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time is None


@pytest.mark.parametrize(
    ("text", "when"),
    [
        # The delivery's own clock, after another sentence's past day.
        pytest.param(
            "Tentámos entregar ontem às 18:40. O objeto RR123456785PT foi entregue"
            " hoje às 10:12.",
            datetime(2026, 11, 27, 10, 12, tzinfo=LISBON),
            id="own-clock",
        ),
        # A labelled line is the delivery's own.
        pytest.param(
            "O objeto RR123456785PT foi entregue.\nData de entrega: ontem às 18:40",
            datetime(2026, 11, 26, 18, 40, tzinfo=LISBON),
            id="labelled",
        ),
    ],
)
def test_the_deliverys_own_time_stands(text: str, when: datetime) -> None:
    """The delivery's own sentence, or its labelled line, still dates it."""
    result = parse_carrier(_sent_at(text, 15), CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time == when


# A delivery said with an earlier day but no time, and that day of November.
PAST_DAYS = [
    pytest.param("O objeto RR123456785PT foi entregue a 4 de novembro.", 4, id="pt"),
    pytest.param("Tu envío RR123456785PT fue entregado el 4 de noviembre.", 4, id="es"),
    pytest.param("Your package RR123456785PT was delivered on 4 November.", 4, id="en"),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde am 4. November zugestellt.", 4, id="de"
    ),
    pytest.param("Votre colis RR123456785PT a été livré le 4 novembre.", 4, id="fr"),
    pytest.param(
        "Il tuo pacco RR123456785PT è stato consegnato il 4 novembre.", 4, id="it"
    ),
    pytest.param("Je pakket RR123456785PT is op 4 november bezorgd.", 4, id="nl"),
    pytest.param(
        "Your package RR123456785PT was delivered on Friday, 6 November.",
        6,
        id="en-weekday",
    ),
    pytest.param(
        "Your package RR123456785PT was delivered on 04/11/2026.", 4, id="en-numeric"
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde am Montag, 23. November zugestellt.",
        23,
        id="de-weekday",
    ),
    pytest.param(
        "Je pakket RR123456785PT is op maandag 23 november bezorgd.",
        23,
        id="nl-weekday",
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde am Montag, den 23. November zugestellt.",
        23,
        id="de-weekday-den",
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde am Mo., 23.11. zugestellt.",
        23,
        id="de-weekday-abbreviated",
    ),
    pytest.param(
        "Je pakket RR123456785PT werd op ma. 23 nov. bezorgd.",
        23,
        id="nl-weekday-abbreviated",
    ),
    pytest.param(
        "Your package RR123456785PT was delivered on Mon., 23 Nov.",
        23,
        id="en-weekday-abbreviated",
    ),
    pytest.param("O objeto RR123456785PT foi entregue ontem.", 26, id="pt-yesterday"),
    pytest.param(
        "Your package RR123456785PT was delivered yesterday.", 26, id="en-yesterday"
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde gestern zugestellt.", 26, id="de-yesterday"
    ),
    pytest.param(
        "Gestern wurde Ihre Sendung RR123456785PT zugestellt.",
        26,
        id="de-yesterday-first",
    ),
    pytest.param("Je pakket RR123456785PT is gisteren bezorgd.", 26, id="nl-yesterday"),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde gestern Abend zugestellt.",
        26,
        id="de-yesterday-evening",
    ),
    pytest.param(
        "Je pakket RR123456785PT is gisteravond bezorgd.",
        26,
        id="nl-yesterday-evening",
    ),
    pytest.param(
        "Je pakket RR123456785PT is gisteren in de avond bezorgd.",
        26,
        id="nl-yesterday-in-the-evening",
    ),
    pytest.param(
        "Ihre Sendung RR123456785PT wurde am 23. November nachmittags zugestellt.",
        23,
        id="de-on-day-afternoon",
    ),
    pytest.param(
        "Ihr Paket RR123456785PT wurde am Montag, 23. November abends zugestellt.",
        23,
        id="de-on-weekday-evening",
    ),
    pytest.param(
        "Je pakket RR123456785PT is op 23 november 's avonds bezorgd.",
        23,
        id="nl-on-day-evening",
    ),
    pytest.param(
        "O objeto RR123456785PT foi entregue anteontem.", 25, id="pt-day-before"
    ),
    pytest.param(
        "Your package RR123456785PT was delivered the day before yesterday.",
        25,
        id="en-the-day-before",
    ),
    pytest.param(
        "O objeto RR123456785PT foi levantado a 4 de novembro.", 4, id="pt-collected"
    ),
]


@pytest.mark.parametrize(("text", "day"), PAST_DAYS)
def test_delivery_day_without_its_time_is_that_days_start(text: str, day: int) -> None:
    """A delivery "on 4 November", said on the 27th, happened on the 4th.

    Its time isn't known: it starts the day, marked as having no time. It
    used to take the e-mail's own time, as delivered today.
    """
    result = parse_carrier(_sent_at(text, 21), CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time == datetime(2026, 11, day, tzinfo=LISBON)
    assert shipment.timeless


def test_delivery_day_leaves_the_confidence_as_it_was() -> None:
    """The day isn't more proof that the e-mail is about a delivery."""
    dated, plain = (
        parse_carrier(_sent_at(text, 21), CTT, LISBON, "ctt")
        for text in (
            "O objeto RR123456785PT foi entregue a 4 de novembro.",
            "O objeto RR123456785PT foi entregue.",
        )
    )
    assert dated is not None
    assert plain is not None
    assert dated.shipments[0].timeless
    assert dated.confidence == plain.confidence


@pytest.mark.parametrize(
    "text",
    [
        # The order's day, not the delivery's.
        pytest.param(
            "A sua encomenda de 2 de novembro foi entregue. Objeto RR123456785PT.",
            id="pt-order",
        ),
        pytest.param(
            "Your order from 2 November was delivered. Tracking RR123456785PT.",
            id="en-order",
        ),
        pytest.param(
            "Ihre Bestellung vom 2. November wurde zugestellt. Sendung RR123456785PT.",
            id="de-order",
        ),
        pytest.param(
            "Bestellt am 2. November. Zugestellt wurde Ihre Sendung RR123456785PT.",
            id="de-another-sentence",
        ),
        pytest.param(
            "Ihre Sendung RR123456785PT, am 2. November bestellt, wurde zugestellt.",
            id="de-ordered-between",
        ),
        pytest.param(
            "Your package RR123456785PT was delivered. Ordered on 2 November.",
            id="en-order-after",
        ),
        # Another status's day, a stray "am" and a deadline.
        pytest.param(
            "O objeto RR123456785PT, enviado a 2 de novembro, foi entregue.",
            id="pt-shipped-day",
        ),
        pytest.param(
            "Am Montag: Paket vom 2. November zugestellt. Sendung RR123456785PT.",
            id="de-am-elsewhere",
        ),
        pytest.param(
            "Je pakket RR123456785PT is uiterlijk op 4 november bezorgd.",
            id="nl-deadline",
        ),
        # Too old to be the delivery's, or not before the e-mail.
        pytest.param(
            "O objeto RR123456785PT foi entregue a 4 de outubro.", id="too-old"
        ),
        pytest.param(
            "O objeto RR123456785PT foi entregue a 30 de novembro.", id="ahead"
        ),
        pytest.param(
            "O objeto RR123456785PT foi entregue a 27 de novembro.", id="that-day"
        ),
        pytest.param("O objeto RR123456785PT foi entregue hoje.", id="today"),
    ],
)
def test_delivery_without_its_own_earlier_day_keeps_the_mails_time(text: str) -> None:
    """Only a day that tells when the delivery was dates it."""
    result = parse_carrier(_sent_at(text, 21), CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time is None
    assert not shipment.timeless


def test_delivery_day_with_its_time_has_both() -> None:
    """With its time, the delivery's day is no longer all that's known."""
    result = parse_carrier(
        _sent_at("O objeto RR123456785PT foi entregue a 4 de novembro, às 14:20.", 21),
        CTT,
        LISBON,
        "ctt",
    )
    assert result is not None
    [shipment] = result.shipments
    assert shipment.event_time == datetime(2026, 11, 4, 14, 20, tzinfo=LISBON)
    assert not shipment.timeless


# 23:20 on 30 November in Lisbon is already 1 December in Madrid, Berlin,
# Paris, Rome and Amsterdam.
LATE_IN_LISBON = datetime(2026, 11, 30, 23, 20, tzinfo=UTC)
# An address with no country, so the language counts the days.
NO_COUNTRY = "avisos@example.com"


def _sent_late(text: str, sender: str = NO_COUNTRY) -> MailMessage:
    return replace(
        _message(f"{text}\n", subject="RR123456785PT", sender=sender),
        date=LATE_IN_LISBON,
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            "Tu envío RR123456785PT fue entregado ayer a las 18:40.",
            datetime(2026, 11, 30, 18, 40, tzinfo=LISBON),
            id="es",
        ),
        pytest.param(
            "Ihre Sendung RR123456785PT wurde gestern um 18:40 Uhr zugestellt.",
            datetime(2026, 11, 30, 18, 40, tzinfo=LISBON),
            id="de",
        ),
        pytest.param(
            "Votre colis RR123456785PT a été livré hier à 18h40.",
            datetime(2026, 11, 30, 18, 40, tzinfo=LISBON),
            id="fr",
        ),
        pytest.param(
            "Tu envío RR123456785PT fue entregado anteayer a las 18:40.",
            datetime(2026, 11, 29, 18, 40, tzinfo=LISBON),
            id="es-before",
        ),
        # Said without a day, or today, the sender's day: an hour after the
        # e-mail in Lisbon, within the tolerance for carriers' own clocks.
        pytest.param(
            "Tu envío RR123456785PT fue entregado hoy a las 00:10.",
            datetime(2026, 12, 1, 0, 10, tzinfo=LISBON),
            id="es-today",
        ),
        pytest.param(
            "Tu envío RR123456785PT fue entregado a las 00:10.",
            datetime(2026, 12, 1, 0, 10, tzinfo=LISBON),
            id="es-clock",
        ),
        pytest.param(
            "Hoy, tu envío RR123456785PT fue entregado a las 00:10.",
            datetime(2026, 12, 1, 0, 10, tzinfo=LISBON),
            id="es-today-first",
        ),
        # Portuguese and English keep Home Assistant's day.
        pytest.param(
            "O objeto RR123456785PT foi entregue ontem às 18:40.",
            datetime(2026, 11, 29, 18, 40, tzinfo=LISBON),
            id="pt",
        ),
        pytest.param(
            "Your package RR123456785PT was delivered yesterday at 18:40.",
            datetime(2026, 11, 29, 18, 40, tzinfo=LISBON),
            id="en",
        ),
    ],
)
def test_relative_day_is_the_senders(text: str, expected: datetime) -> None:
    """A Spanish "ayer", sent at 00:20 Madrid time, is 30 November.

    That's 23:20 on the 30th in Lisbon, whose yesterday it used to be read
    on: a day early, so a delivery at 18:40 looked more than a day old. The
    clock stays in Home Assistant's zone.
    """
    result = parse_carrier(_sent_late(text), CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time == expected
    assert not shipment.timeless


@pytest.mark.parametrize(
    ("text", "day"),
    [
        pytest.param("Tu envío RR123456785PT fue entregado ayer.", 30, id="es"),
        pytest.param(
            "Ihre Sendung RR123456785PT wurde gestern zugestellt.", 30, id="de"
        ),
        pytest.param("Votre colis RR123456785PT a été livré hier.", 30, id="fr"),
        pytest.param(
            "Il tuo pacco RR123456785PT è stato consegnato ieri.", 30, id="it"
        ),
        pytest.param("Je pakket RR123456785PT is gisteren bezorgd.", 30, id="nl"),
        pytest.param(
            "Tu envío RR123456785PT fue entregado el 30 de noviembre.", 30, id="es-date"
        ),
        pytest.param("O objeto RR123456785PT foi entregue ontem.", 29, id="pt"),
        pytest.param(
            "Your package RR123456785PT was delivered yesterday.", 29, id="en"
        ),
    ],
)
def test_delivery_day_is_the_senders(text: str, day: int) -> None:
    """Without a time, the delivery is dated the sender's yesterday.

    And a day written out is earlier than the e-mail's on the sender's
    calendar, though not on Lisbon's.
    """
    result = parse_carrier(_sent_late(text), CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time == datetime(2026, 11, day, tzinfo=LISBON)
    assert shipment.timeless


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("Tu envío RR123456785PT fue entregado hoy.", id="today"),
        pytest.param(
            "Tu envío RR123456785PT fue entregado el 1 de diciembre.", id="that-day"
        ),
        pytest.param(
            "Tu envío RR123456785PT fue entregado el 31 de octubre.", id="too-old"
        ),
    ],
)
def test_senders_today_keeps_the_mails_time(text: str) -> None:
    """On the sender's calendar, these aren't days before the e-mail's."""
    result = parse_carrier(_sent_late(text), CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time is None
    assert not shipment.timeless


# Longer than the news, so the whole e-mail reads as English.
ENGLISH_FOOTER = (
    "\nThis is an automatic message, please do not reply to it. Read how we"
    " handle your personal data in our privacy policy, and manage your"
    " preferences and your account on our website at any time. Thank you"
    " for choosing us."
)


@pytest.mark.parametrize(
    ("sender", "text", "language", "expected"),
    [
        # A day's word counts in its own language's zone, whatever the rest
        # of the e-mail is in.
        pytest.param(
            NO_COUNTRY,
            "Tu envío RR123456785PT fue entregado ayer a las 18:40." + ENGLISH_FOOTER,
            None,
            datetime(2026, 11, 30, 18, 40, tzinfo=LISBON),
            id="english-footer",
        ),
        pytest.param(
            NO_COUNTRY,
            "Tu envío RR123456785PT fue entregado ayer a las 18:40.",
            "en",
            datetime(2026, 11, 30, 18, 40, tzinfo=LISBON),
            id="content-language",
        ),
        # The address's country counts them first ...
        pytest.param(
            "noreply@dhl.de",
            "Your package RR123456785PT was delivered yesterday at 18:40.",
            None,
            datetime(2026, 11, 30, 18, 40, tzinfo=LISBON),
            id="german-address",
        ),
        pytest.param(
            "notificacoes@ctt.pt",
            "Tu envío RR123456785PT fue entregado ayer a las 18:40.",
            None,
            datetime(2026, 11, 29, 18, 40, tzinfo=LISBON),
            id="portuguese-address",
        ),
        # ... and so does a national carrier.
        pytest.param(
            "notificaciones@seur.com",
            "O objeto RR123456785PT foi entregue ontem às 18:40.",
            None,
            datetime(2026, 11, 30, 18, 40, tzinfo=LISBON),
            id="seur",
        ),
    ],
)
def test_the_senders_country_counts_its_days(
    sender: str, text: str, language: str | None, expected: datetime
) -> None:
    """The e-mail's language no longer decides whose yesterday it is."""
    message = replace(_sent_late(text, sender=sender), language=language)
    result = parse_carrier(message, CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time == expected


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("Tu envío RR123456785PT fue entregado a las 18:40.", id="clock"),
        pytest.param(
            "Tu envío RR123456785PT fue entregado hoy a las 18:40.", id="today"
        ),
        pytest.param("O objeto RR123456785PT foi entregue hoje às 18:40.", id="pt"),
    ],
)
def test_a_clock_still_to_come_on_the_senders_new_day_is_the_evening_before(
    text: str,
) -> None:
    """SEUR's 18:40, in an e-mail sent at 00:20 Madrid time, has passed.

    Not on Madrid's new day, but on Home Assistant's, which is still the
    30th.
    """
    message = _sent_late(text, sender="notificaciones@seur.com")
    result = parse_carrier(message, CTT, LISBON, "ctt")
    assert result is not None
    assert result.kind is MailKind.DELIVERED
    [shipment] = result.shipments
    assert shipment.event_time == datetime(2026, 11, 30, 18, 40, tzinfo=LISBON)
    assert not shipment.timeless


@pytest.mark.parametrize(
    ("parser", "sender", "text", "point", "code"),
    [
        (
            "gls",
            "noreply@gls-group.eu",
            "Your parcel 12345679972 is ready for collection at GLS ParcelShop Sol"
            " PIN 4829 until 17 December.",
            "GLS ParcelShop Sol",
            "4829",
        ),
        (
            "ups",
            "mcinfo@ups.com",
            "Your package 1Z9W8R371139971011 is ready for pickup at UPS Access Point"
            " Sol PIN 482913 until 17 December.",
            "UPS Access Point Sol",
            "482913",
        ),
        (
            "ctt",
            "notificacoes@ctt.pt",
            "O objeto RR123456785PT está disponível para levantamento.\n"
            "Ponto de recolha: Papelaria Sol (código 482913)\nPode levantar até 17/12.",
            "Papelaria Sol",
            None,
        ),
    ],
)
def test_a_pickup_points_name_stops_at_its_code(
    parser: str, sender: str, text: str, point: str, code: str | None
) -> None:
    """A code right after a pickup point's name isn't part of it: the name
    shows where the code must not, and the code is read on its own.
    """
    domain = sender.partition("@")[2]
    message = _message(
        f"Olá Alex,\n\n{text}\n",
        "Your parcel is ready for pickup",
        sender=sender,
        sender_name=parser.upper(),
    )
    verdict = SenderVerdict(domain=domain, authenticated=True, known=True)
    result = parse_carrier(message, verdict, LISBON, parser)
    assert result is not None
    assert result.kind is MailKind.READY_FOR_PICKUP
    [shipment] = result.shipments
    assert (shipment.pickup_point, shipment.pickup_code) == (point, code)
