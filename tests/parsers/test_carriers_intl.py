"""Tests for the DPD, GLS, UPS and DHL e-mail parsers."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from custom_components.parcels.const import MailKind
from custom_components.parcels.parsers.base import MailMessage, SenderVerdict
from custom_components.parcels.parsers.carriers import parse_carrier

from .test_carriers_common import (
    LISBON,
    Case,
    Loader,
    VerdictFor,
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
)
NEGATIVE = (
    "dpd_marketing_en",
    "gls_marketing_it",
    "ups_marketing_en",
    "ups_changed_layout_en",
    "dhl_marketing_de",
)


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
