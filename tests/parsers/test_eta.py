"""Tests for delivery dates, ranges and time windows."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from custom_components.parcels.parsers.base import Eta
from custom_components.parcels.parsers.eta import (
    add_business_days,
    date_expressions,
    find_available_from,
    find_collect_by,
    find_delivery_eta,
    find_eta,
    find_next_attempt,
    find_pay_by,
    parse_eta,
    parse_time_window,
)

# Tuesday 17 November 2026; Lisbon is on UTC in November.
REF = datetime(2026, 11, 17, 9, 12, tzinfo=UTC)
# Wednesday 30 December 2026.
REF_YEAR_END = datetime(2026, 12, 30, 10, 0, tzinfo=UTC)
# Friday 20 November 2026.
REF_FRIDAY = datetime(2026, 11, 20, 10, 0, tzinfo=UTC)
# Monday 15 June 2026; Lisbon is on UTC+1 in June.
REF_JUNE = datetime(2026, 6, 15, 8, 30, tzinfo=UTC)


def _day(day: int, month: int = 11, year: int = 2026) -> date:
    return date(year, month, day)


def _dates(eta: Eta | None) -> tuple[date, date] | None:
    return None if eta is None else (eta.start, eta.end)


@pytest.mark.parametrize(
    "text",
    [
        "Tuesday, 18 November 2026",
        "terça-feira, 18 de novembro",
        "martes, 18 de noviembre",
        "Dienstag, 18. November",
        "mardi 18 novembre",
        "martedì 18 novembre",
        "dinsdag 18 november",
        "November 18",
        "Nov 18",
        "18 Nov",
        "Wed 18 Nov",
        "18 de nov.",
        "18 de novembro de 2026",
        "18/11/2026",
        "18/11",
        "18-11-2026",
        "18.11.2026",
        "18.11.",
        "2026-11-18",
    ],
)
def test_absolute_dates(text: str, tz: ZoneInfo) -> None:
    """Absolute dates parse with and without year and weekday."""
    assert _dates(parse_eta(text, REF, tz)) == (_day(18), _day(18))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("18\u201320 November", (_day(18), _day(20))),
        ("between 18 and 20 November", (_day(18), _day(20))),
        ("entre 18 e 20 de novembro", (_day(18), _day(20))),
        ("del 18 al 20 de noviembre", (_day(18), _day(20))),
        ("18. \u2013 20. November", (_day(18), _day(20))),
        ("du 18 au 20 novembre", (_day(18), _day(20))),
        ("dal 18 al 20 novembre", (_day(18), _day(20))),
        ("tussen 18 en 20 november", (_day(18), _day(20))),
        ("18 Nov - 20 Nov", (_day(18), _day(20))),
        ("Nov 30 - Dec 2", (_day(30), _day(2, 12))),
        ("30 - 2 December", (_day(30), _day(2, 12))),
        ("entre 30 e 2 de dezembro", (_day(30), _day(2, 12))),
        ("Thursday - Saturday", (_day(19), _day(21))),
        ("entre quinta e sábado", (_day(19), _day(21))),
        ("zwischen Donnerstag und Samstag", (_day(19), _day(21))),
        ("26-28/11", (_day(26), _day(28))),
        ("26 a 28/11", (_day(26), _day(28))),
        ("26.-28.11.", (_day(26), _day(28))),
        ("26 - 28/11/2026", (_day(26), _day(28))),
        ("entre el jueves 19 y el sábado 21 de noviembre", (_day(19), _day(21))),
    ],
)
def test_ranges(text: str, expected: tuple[date, date], tz: ZoneInfo) -> None:
    """Date and weekday ranges in all languages, also across a month."""
    assert _dates(parse_eta(text, REF, tz)) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2 January", (_day(2, 1, 2027), _day(2, 1, 2027))),
        ("2/1", (_day(2, 1, 2027), _day(2, 1, 2027))),
        ("23 December", (_day(23, 12), _day(23, 12))),
        ("Friday", (_day(1, 1, 2027), _day(1, 1, 2027))),
        ("Dec 30 - Jan 2", (_day(30, 12), _day(2, 1, 2027))),
        ("30 Dec \u2013 2 Jan", (_day(30, 12), _day(2, 1, 2027))),
        ("31/12 - 02/01", (_day(31, 12), _day(2, 1, 2027))),
        ("30 - 2 January", (_day(30, 12), _day(2, 1, 2027))),
        ("entre 30 de dezembro e 2 de janeiro", (_day(30, 12), _day(2, 1, 2027))),
        ("du 30 décembre au 2 janvier", (_day(30, 12), _day(2, 1, 2027))),
        ("3-5 business days", (_day(4, 1, 2027), _day(6, 1, 2027))),
    ],
)
def test_year_boundary(text: str, expected: tuple[date, date], tz: ZoneInfo) -> None:
    """Dates without a year around New Year get the nearest sensible year."""
    assert _dates(parse_eta(text, REF_YEAR_END, tz)) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("10 November", _day(10)),
        ("15 November", _day(15)),
        ("9 November", _day(9, 11, 2027)),
        ("18/11/2025", _day(18, 11, 2025)),
    ],
)
def test_year_inference(text: str, expected: date, tz: ZoneInfo) -> None:
    """Up to a week in the past stays this year; an explicit year is kept."""
    assert _dates(parse_eta(text, REF, tz)) == (expected, expected)


@pytest.mark.parametrize(
    "text", ["31/11", "31 November", "30 February 2026", "", "no date here"]
)
def test_impossible_or_missing_dates(text: str, tz: ZoneInfo) -> None:
    """Impossible dates and text without a date give None."""
    assert parse_eta(text, REF, tz) is None


def test_reversed_range_keeps_order(tz: ZoneInfo) -> None:
    """A range whose start can't precede its end never yields start > end."""
    eta = parse_eta("20-18 November", REF, tz)
    assert eta is not None
    assert eta.start <= eta.end == _day(18)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Arriving Friday", _day(20)),
        ("Chega sexta-feira", _day(20)),
        ("by Friday", _day(20)),
        ("Tuesday", _day(17)),
        ("terça", _day(17)),
    ],
)
def test_weekdays(text: str, expected: date, tz: ZoneInfo) -> None:
    """A weekday alone is the next such day on or after the reference."""
    assert _dates(parse_eta(text, REF, tz)) == (expected, expected)


@pytest.mark.parametrize(
    ("text", "lang", "day", "named", "weekday"),
    [
        ("Delivered on Friday.", "en", _day(20), False, True),
        ("Entregue na sexta-feira.", "pt", _day(20), False, True),
        ("Entregado el viernes.", "es", _day(20), False, True),
        ("Am Freitag zugestellt.", "de", _day(20), False, True),
        ("Livré vendredi.", "fr", _day(20), False, True),
        ("Consegnato venerdì.", "it", _day(20), False, True),
        ("Bezorgd op vrijdag.", "nl", _day(20), False, True),
        ("Delivered on Tuesday.", "en", _day(17), False, True),
        ("Delivered on Friday 20 November.", "en", _day(20), True, False),
        ("Entregue na sexta-feira, 20/11.", "pt", _day(20), True, False),
        ("Entregue a 20/11.", "pt", _day(20), True, False),
        ("Delivered today.", "en", _day(17), False, False),
        ("Wird morgen zugestellt.", "de", _day(18), False, False),
    ],
)
def test_named_and_weekday_dates(
    text: str, lang: str, day: date, named: bool, weekday: bool, tz: ZoneInfo
) -> None:
    """A date says whether it was written with its day of the month, or as a
    weekday alone."""
    (found,) = date_expressions(text, REF, tz, lang)
    assert (found.start, found.end) == (day, day)
    assert (found.named, found.weekday) == (named, weekday)


@pytest.mark.parametrize(
    ("text", "offset"),
    [
        ("today", 0),
        ("hoje", 0),
        ("hoy", 0),
        ("heute", 0),
        ("aujourd'hui", 0),
        ("oggi", 0),
        ("vandaag", 0),
        ("tomorrow", 1),
        ("amanhã", 1),
        ("mañana", 1),
        ("morgen", 1),
        ("demain", 1),
        ("domani", 1),
        ("day after tomorrow", 2),
        ("depois de amanhã", 2),
        ("pasado mañana", 2),
        ("übermorgen", 2),
        ("après-demain", 2),
        ("dopodomani", 2),
        ("overmorgen", 2),
        ("heute am Morgen", 0),
    ],
)
def test_relative_days(text: str, offset: int, tz: ZoneInfo) -> None:
    """Relative days in all languages count from the reference date."""
    expected = _day(17) + timedelta(days=offset)
    assert _dates(parse_eta(text, REF, tz)) == (expected, expected)


def test_german_morning_is_not_tomorrow(tz: ZoneInfo) -> None:
    """German "am Morgen" means in the morning, "Morgen ..." tomorrow."""
    assert parse_eta("am Morgen", REF, tz) is None
    eta = parse_eta("Morgen zwischen 9 und 12 Uhr", REF, tz)
    assert eta == Eta(_day(18), _day(18), time(9), time(12))


@pytest.mark.parametrize(
    "text",
    [
        "3-5 business days",
        "3 a 5 dias úteis",
        "3-5 días laborables",
        "3-5 días hábiles",
        "3\u20135 Werktage",
        "3 \u2013 5 Werktage",
        "3 à 5 jours ouvrés",
        "3 à 5 jours ouvrables",
        "3-5 giorni lavorativi",
        "3-5 werkdagen",
    ],
)
def test_business_days(text: str, tz: ZoneInfo) -> None:
    """Business-day spans skip weekends, from a Tuesday and from a Friday."""
    assert _dates(parse_eta(text, REF, tz)) == (_day(20), _day(24))
    assert _dates(parse_eta(text, REF_FRIDAY, tz)) == (_day(25), _day(27))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1 business day", (_day(18), _day(18))),
        ("in 2 business days", (_day(19), _day(19))),
        ("within 2 business days", (_day(18), _day(19))),
        ("2-4 business days", (_day(19), _day(23))),
        ("3-5 days", (_day(20), _day(22))),
        ("within 3-5 days", (_day(20), _day(22))),
    ],
)
def test_day_spans(text: str, expected: tuple[date, date], tz: ZoneInfo) -> None:
    """Single business days, "within" spans and calendar-day spans."""
    assert _dates(parse_eta(text, REF, tz)) == expected


def test_add_business_days() -> None:
    """Saturdays and Sundays are skipped, or only Sundays."""
    assert add_business_days(_day(20), 1) == _day(23)
    assert add_business_days(_day(17), 0) == _day(17)
    assert add_business_days(_day(21), 5) == _day(27)
    assert add_business_days(_day(20), 1, saturdays=True) == _day(21)
    assert add_business_days(_day(21), 1, saturdays=True) == _day(23)


@pytest.mark.parametrize(
    ("text", "lang", "expected"),
    [
        # German "Werktage" are Monday to Saturday: the earlier last day.
        ("Ihr Paket liegt 5 Werktage zur Abholung bereit.", "de", _day(26, 12)),
        ("Ihr Paket liegt 5 Arbeitstage zur Abholung bereit.", "de", _day(28, 12)),
        ("Disponível para levantamento durante 5 dias úteis.", "pt", _day(28, 12)),
        ("Je pakket ligt 5 werkdagen klaar om op te halen.", "nl", _day(28, 12)),
    ],
)
def test_german_werktage_count_saturdays_for_a_last_day(
    text: str, lang: str, expected: date, tz: ZoneInfo
) -> None:
    """From Monday 21 December, without holidays: Saturday 26 for German
    "Werktage", to collect or to pay by, and Monday 28 for working days
    elsewhere. A delivery's still count Monday to Friday, as deliveries here
    go.
    """
    monday = datetime(2026, 12, 21, 9, 0, tzinfo=UTC)
    assert find_collect_by(text, monday, tz, lang, pickup=True) == expected
    pay = "Bitte zahlen Sie die Einfuhrabgaben innerhalb von 5 Werktagen."
    assert find_pay_by(pay, monday, tz, "de") == _day(26, 12)
    friday = datetime(2026, 12, 18, 9, 0, tzinfo=UTC)
    eta = find_delivery_eta("Lieferung in 1-2 Werktagen.", friday, tz, "de")
    assert _dates(eta) == (_day(21, 12), _day(22, 12))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Wednesday 18 November between 9am and 1pm",
            Eta(_day(18), _day(18), time(9), time(13)),
        ),
        ("18 Nov, 1:00 PM \u2013 2:00 PM", Eta(_day(18), _day(18), time(13), time(14))),
        ("tomorrow, 13:00 - 14:00", Eta(_day(18), _day(18), time(13), time(14))),
        (
            "amanhã, entre as 13:00 e as 14:00",
            Eta(_day(18), _day(18), time(13), time(14)),
        ),
        ("Thursday by 9pm", Eta(_day(19), _day(19), None, time(21))),
    ],
)
def test_dates_with_windows(text: str, expected: Eta, tz: ZoneInfo) -> None:
    """A time window next to the date is returned with it."""
    assert parse_eta(text, REF, tz) == expected


def test_reference_is_converted_to_local_time(tz: ZoneInfo) -> None:
    """The reference date is the e-mail date in the local time zone."""
    pacific = datetime(2026, 11, 17, 23, 30, tzinfo=timezone(timedelta(hours=-8)))
    assert _dates(parse_eta("tomorrow", pacific, tz)) == (_day(19), _day(19))
    naive = datetime(2026, 11, 17, 9, 12)
    assert _dates(parse_eta("tomorrow", naive, tz)) == (_day(18), _day(18))


@pytest.mark.parametrize(
    ("reference", "text", "expected"),
    [
        # 00:30 on Sunday 25 October in Lisbon, before the clocks go back.
        (datetime(2026, 10, 24, 23, 30, tzinfo=UTC), "today", _day(25, 10)),
        (datetime(2026, 10, 24, 23, 30, tzinfo=UTC), "tomorrow", _day(26, 10)),
        (datetime(2026, 10, 24, 23, 30, tzinfo=UTC), "Monday", _day(26, 10)),
        # Still Saturday 28 March in Lisbon; the clocks go forward that night.
        (datetime(2026, 3, 28, 23, 30, tzinfo=UTC), "amanhã", _day(29, 3)),
        # 00:30 on Monday 30 March in Lisbon, in summer time.
        (datetime(2026, 3, 29, 23, 30, tzinfo=UTC), "hoje", _day(30, 3)),
    ],
)
def test_dst_weeks(
    reference: datetime, text: str, expected: date, tz: ZoneInfo
) -> None:
    """Dates around the DST changes use the local date of the e-mail."""
    assert _dates(parse_eta(text, reference, tz)) == (expected, expected)


def test_business_days_over_dst_week(tz: ZoneInfo) -> None:
    """Business days across the March DST change and a weekend."""
    reference = datetime(2026, 3, 27, 12, 0, tzinfo=UTC)
    assert _dates(parse_eta("3-5 business days", reference, tz)) == (
        _day(1, 4),
        _day(3, 4),
    )


@pytest.mark.parametrize(
    "text",
    [
        "13:00 - 14:00",
        "13:00\u201314:00",
        "13h00-14h00",
        "13h-14h",
        "13.00 - 14.00 Uhr",
        "between 13:00 and 14:00",
        "entre as 13:00 e as 14:00",
        "entre las 13:00 y las 14:00",
        "zwischen 13:00 und 14:00 Uhr",
        "entre 13h00 et 14h00",
        "tra le 13:00 e le 14:00",
        "tussen 13:00 en 14:00",
        "1pm - 2pm",
        "1:00 PM \u2013 2:00 PM",
    ],
)
def test_time_windows(text: str) -> None:
    """Time windows in all languages and notations."""
    assert parse_time_window(text) == (time(13), time(14))


@pytest.mark.parametrize(
    "text",
    [
        "by 9pm",
        "até às 21:00",
        "antes de las 21:00",
        "bis 21 Uhr",
        "avant 21h",
        "entro le 21:00",
        "voor 21:00",
        "antes das 21:00",
        "antes das 21h",
        "vor 21:00 Uhr",
        "vor 21 Uhr",
    ],
)
def test_open_ended_windows(text: str) -> None:
    """Open-ended windows return no start."""
    assert parse_time_window(text) == (None, time(21))


@pytest.mark.parametrize(
    ("text", "lang", "window_end"),
    [
        ("quinta-feira, 19 de novembro, antes das 20:00", "pt", time(20)),
        ("Donnerstag, 19.11.2026, vor 12:00 Uhr", "de", time(12)),
    ],
)
def test_date_with_open_ended_window(
    text: str, lang: str, window_end: time, tz: ZoneInfo
) -> None:
    """A scheduled delivery "before" a time keeps the time as the window end."""
    assert parse_eta(text, REF, tz, lang) == Eta(_day(19), _day(19), None, window_end)


@pytest.mark.parametrize(
    "text",
    [
        "Bitte warten Sie, bis das 2. Paket ankommt",
        "vor 2 Tagen",
        "vor 3 Wochen bestellt",
    ],
)
def test_not_open_ended_windows(text: str) -> None:
    """Articles and durations after "bis", "vor" or "antes" aren't windows."""
    assert parse_time_window(text) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("from 9:00", (time(9), None)),
        ("ab 9 Uhr", (time(9), None)),
        ("dalle 9 alle 13", (time(9), time(13))),
        ("das 9h às 13h", (time(9), time(13))),
        ("de 9h a 13h", (time(9), time(13))),
        ("before noon", (None, time(12))),
        ("9am to noon", (time(9), time(12))),
        ("12:00 - 24:00", (time(12), time(23, 59))),
    ],
)
def test_other_windows(text: str, expected: tuple[time | None, time | None]) -> None:
    """Windows that start at a time, with hour words, noon and midnight."""
    assert parse_time_window(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "",
        "Total 13.00 - 14.00 €",
        "Order total 24,90 €",
        "2-3 days",
        "valid 2026-11-18",
        "Call 21 000 0000",
    ],
)
def test_not_time_windows(text: str) -> None:
    """Prices, durations, dates and phone numbers are not windows."""
    assert parse_time_window(text) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Order placed: 16/11/2026\nArriving: Thursday", Eta(_day(19), _day(19))),
        ("Your parcel will be delivered on 19/11/2026.", Eta(_day(19), _day(19))),
        (
            "Hi Alex, your order (placed on 16 November) is arriving on Thursday.",
            Eta(_day(19), _day(19)),
        ),
        ("Arrives: Nov 19 - Nov 21", Eta(_day(19), _day(21))),
        ("Estimated delivery: 3-5 business days", Eta(_day(20), _day(24))),
        ("Expected delivery\n\nFriday, 20 November", Eta(_day(20), _day(20))),
        (
            "Arriving tomorrow\n13:00 - 14:00",
            Eta(_day(18), _day(18), time(13), time(14)),
        ),
        ("A sua encomenda chega amanhã.", Eta(_day(18), _day(18))),
        (
            "Entrega prevista:\nquinta-feira, 19 de novembro",
            Eta(_day(19), _day(19)),
        ),
        ("Tu pedido llegará el jueves.", Eta(_day(19), _day(19))),
        ("Entrega estimada: jueves, 19 de noviembre", Eta(_day(19), _day(19))),
        ("Llegada: entre el jueves y el sábado", Eta(_day(19), _day(21))),
        (
            "Voraussichtliche Zustellung: Donnerstag, 19.11.2026",
            Eta(_day(19), _day(19)),
        ),
        ("Ihr Paket wird morgen zugestellt.", Eta(_day(18), _day(18))),
        (
            "Ihr Paket wird voraussichtlich am Donnerstag, 19.11. zwischen 13 und"
            " 15 Uhr zugestellt.",
            Eta(_day(19), _day(19), time(13), time(15)),
        ),
        (
            "Livraison prévue le jeudi 19 novembre entre 13h00 et 14h00",
            Eta(_day(19), _day(19), time(13), time(14)),
        ),
        ("Votre colis arrivera demain.", Eta(_day(18), _day(18))),
        ("Consegna prevista: giovedì 19 novembre", Eta(_day(19), _day(19))),
        ("Il pacco arriverà domani.", Eta(_day(18), _day(18))),
        (
            "Verwachte bezorging: donderdag 19 november tussen 13:00 en 14:00",
            Eta(_day(19), _day(19), time(13), time(14)),
        ),
        ("Je pakket wordt morgen bezorgd.", Eta(_day(18), _day(18))),
        ("Bezorgd op donderdag 19 november", Eta(_day(19), _day(19))),
        (
            "Je pakket komt morgen tussen 13:00 en 15:00",
            Eta(_day(18), _day(18), time(13), time(15)),
        ),
        (
            "Delivery date: 19 November. Order date: 16 November",
            Eta(_day(19), _day(19)),
        ),
        (
            "Order date: 16 November. Delivery date: 19 November",
            Eta(_day(19), _day(19)),
        ),
        (
            "Your parcel will not be delivered today. New delivery date: Thursday",
            Eta(_day(19), _day(19)),
        ),
        (
            "Offer valid until 30/11. Delivery in 3-5 business days.",
            Eta(_day(20), _day(24)),
        ),
        (
            "Die Zustellung erfolgt zwischen dem 19. und 21. November.",
            Eta(_day(19), _day(21)),
        ),
        ("Entrega prevista: 26-28/11", Eta(_day(26), _day(28))),
        ("Lieferung: 26.-28.11.", Eta(_day(26), _day(28))),
    ],
)
def test_find_eta_anchored(text: str, expected: Eta, tz: ZoneInfo) -> None:
    """Dates after delivery phrases in all languages are found."""
    assert find_eta(text, REF, tz) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Encomendado em 16/11/2026. Total 24,90 €",
        "Thanks for shopping with us.\n© 2026 Example Store · 01/01/2026",
        "Date of order: 18/11/2026\nDelivery address: Rua Exemplo 1",
        "Sendung verfolgen\nBestelldatum: 16.11.2026",
        "Estimated delivery date\nShipped on 16 November",
        "Free delivery tomorrow on orders over €30",
        "Entrega gratuita amanhã em encomendas acima de 30 €",
        "Your return label expires on 30/11",
        "Dit aanbod komt te vervallen op 30/11",
        "Your parcel won't arrive today.",
        "A encomenda não chega hoje.",
        "Tu pedido no llegará hoy.",
        "Das Paket wird heute nicht zugestellt",
        "Votre colis n'arrivera pas aujourd'hui.",
        "Il pacco non arriverà oggi.",
        "Je pakket wordt vandaag niet bezorgd.",
        "Your parcel was handed to the local delivery depot today at 14:32.",
        "Your parcel arrived at the delivery station today at 06:10.",
        "Your parcel was handed over to our local delivery partner today at 14:32.",
        "Your parcel arrived at our delivery partner today at 06:10.",
        "",
    ],
)
def test_find_eta_ignores_unanchored_dates(text: str, tz: ZoneInfo) -> None:
    """Order dates, footers, offers, deadlines, negations and places are no ETA."""
    assert find_eta(text, REF, tz) is None


@pytest.mark.parametrize(
    "text",
    [
        "Die Zustellung Ihrer Sendung 00340434618273591202 erfolgt am Donnerstag,"
        " den 19. November.",
        "Wir stellen Ihr Paket 00340434618273591202 am Donnerstag, den 19."
        " November zu.",
        "Ihre Sendung 00340434618273591202 soll am 19.11. zugestellt werden.",
        "We bezorgen je pakket 00340434618273591202 op donderdag 19 november.",
        "Je pakket 00340434618273591202 zal op donderdag 19 november bezorgd worden.",
    ],
)
def test_find_eta_after_a_long_subject_or_object(text: str, tz: ZoneInfo) -> None:
    """German and Dutch may put a tracking number between the verb and the day."""
    assert find_eta(text, REF, tz) == Eta(_day(19), _day(19))


@pytest.mark.parametrize(
    "text",
    [
        "Wir stellen Ihr Paket heute nicht zu.",
        "Wir stellen Ihnen die Rechnung am 30.11. zur Verfügung.",
        "Ihre Sendung soll nicht am 30.11. zugestellt werden.",
        "Die Zahlung Ihrer Bestellung erfolgt am 30.11.",
        "Die Lieferung ist unterwegs. Die Zahlung erfolgt am 30.11.",
    ],
)
def test_find_eta_split_verbs_keep_their_guards(text: str, tz: ZoneInfo) -> None:
    """A negation, another verb or another noun gives no delivery day."""
    assert find_eta(text, REF, tz) is None


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("Your delivery on 20 November has been rescheduled to 24 November.", "en"),
        ("Entrega de 20/11 adiada. Nova data: 24/11.", "pt"),
        ("Tu entrega del 20/11 se ha aplazado al 24/11.", "es"),
        ("Ursprünglich geplant war der 20.11., neuer Termin ist der 24.11.", "de"),
        (
            "Livraison prévue le 20/11 reportée. Nouvelle date de livraison : 24/11.",
            "fr",
        ),
        ("La consegna prevista per il 20/11 è stata posticipata al 24/11.", "it"),
        ("De bezorging stond gepland op 20/11 en is verplaatst naar 24/11.", "nl"),
    ],
)
def test_find_eta_takes_the_new_date(text: str, lang: str, tz: ZoneInfo) -> None:
    """A new or moved-to date wins over the date it replaces."""
    assert _dates(find_eta(text, REF, tz, lang)) == (_day(24), _day(24))
    assert _dates(find_delivery_eta(text, REF, tz, lang)) == (_day(24), _day(24))


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        (
            "Rescheduled to a later slot after the storm of 20 November. "
            "Arriving: 24 November.",
            "en",
        ),
        (
            "Nueva fecha: la tienda cierra por inventario el 20/11. Llegada: 24/11.",
            "es",
        ),
    ],
)
def test_new_date_phrase_needs_a_close_date(text: str, lang: str, tz: ZoneInfo) -> None:
    """A new-date phrase only takes a date at most three words after it."""
    assert _dates(find_eta(text, REF, tz, lang)) == (_day(24), _day(24))


@pytest.mark.parametrize(
    ("text", "lang", "day"),
    [
        ("Pode levantá-la até 25/11.", "pt", _day(25)),
        ("A encomenda fica disponível até 25/11 para levantar.", "pt", _day(25)),
        ("Pode devolvê-la até 18/12.", "pt", _day(18, 12)),
        ("Tienes hasta el 28/11 para recogerlo.", "es", _day(28)),
        ("Sie können es bis zum 25.11. abholen.", "de", _day(25)),
        ("Please pay the import VAT by 25/11.", "en", _day(25)),
        ("Votre colis est disponible jusqu'au 25/11 au point relais.", "fr", _day(25)),
        ("Il pacco resterà in giacenza fino al 25/11.", "it", _day(25)),
        ("Je kunt het pakket tot 25/11 ophalen.", "nl", _day(25)),
    ],
)
def test_deadlines(text: str, lang: str, day: date, tz: ZoneInfo) -> None:
    """Dates to collect, return or pay by, and hold periods, are deadlines."""
    (found,) = date_expressions(text, REF, tz, lang)
    assert (found.start, found.end) == (day, day)
    assert found.deadline
    assert not found.other


@pytest.mark.parametrize(
    ("text", "lang", "other"),
    [
        ("Bestelldatum: 16.11.2026", "de", [True]),
        ("Shipped on 16 November", "en", [True]),
        (
            "A entrega prevista para 20/11 foi adiada. Nova data de entrega: 24/11.",
            "pt",
            [True, False],
        ),
        ("Neuer Liefertermin: 24.11. (bisher 20.11.)", "de", [False, True]),
        (
            "Die Zustellung wurde vom 20.11. auf den 24.11. verschoben.",
            "de",
            [True, False],
        ),
        ("De bezorging is van 20/11 naar 24/11 verplaatst.", "nl", [True, False]),
        ("Entrega prevista: 20/11.", "pt", [False]),
    ],
)
def test_other_dates(text: str, lang: str, other: list[bool], tz: ZoneInfo) -> None:
    """Order, shipping and replaced dates are other dates; a delivery isn't."""
    found = date_expressions(text, REF, tz, lang)
    assert [expression.other for expression in found] == other
    assert not any(expression.deadline for expression in found)


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("Expected delivery was 20 November, but your parcel is delayed.", "en"),
        ("A entrega prevista era 20/11, mas a encomenda está atrasada.", "pt"),
        ("La entrega prevista era el 20/11, pero tu paquete se ha retrasado.", "es"),
        ("Der geplante Liefertermin war der 20.11., Ihr Paket verspätet sich.", "de"),
        ("La livraison prévue était le 20/11, mais votre colis a du retard.", "fr"),
        ("La consegna prevista era il 20/11, ma il pacco è in ritardo.", "it"),
        ("De verwachte bezorgdatum was 20/11, maar je pakket is vertraagd.", "nl"),
    ],
)
def test_past_date_is_other(text: str, lang: str, tz: ZoneInfo) -> None:
    """A date right after a past "was" is no pending delivery date."""
    (found,) = date_expressions(text, REF, tz, lang)
    assert found.other
    assert find_delivery_eta(text, REF, tz, lang) is None


@pytest.mark.parametrize(
    ("text", "lang", "expected"),
    [
        ("A entrega prevista para 20/11 foi adiada.", "pt", None),
        ("La entrega prevista para el 20/11 se ha aplazado.", "es", None),
        ("Die Zustellung am 20.11. wurde verschoben.", "de", None),
        ("La livraison prévue le 20/11 a été reportée.", "fr", None),
        ("La consegna prevista per il 20/11 è stata rinviata.", "it", None),
        ("De bezorging van 20/11 is uitgesteld.", "nl", None),
        (
            "Entrega prevista: 20/11. Pode devolvê-la até 18/12.",
            "pt",
            (_day(20), _day(20)),
        ),
        (
            "Expected delivery was 20 November. It will now arrive on 24 November.",
            "en",
            (_day(24), _day(24)),
        ),
    ],
)
def test_find_delivery_eta(
    text: str, lang: str, expected: tuple[date, date] | None, tz: ZoneInfo
) -> None:
    """Replaced dates are skipped; the delivery date is still found."""
    assert _dates(find_delivery_eta(text, REF, tz, lang)) == expected


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("[Order #10001] (November 13, 2026)", "en"),
        ("Order #10001 (November 13, 2026)", "en"),
        ("[ORDER #10001] (NOVEMBER 13, 2026)", "en"),
        ("Order #WC-10001 (Friday, November 13, 2026 at 10:00 am)", "en"),
        ("Order #10001 (2026-11-13)", "en"),
        ("[Encomenda #10001] (13 de Novembro de 2026)", "pt"),
        ("Encomenda #10001 (13/11/2026 às 10:00)", "pt"),
        ("Pedido nº10001 (13/11/2026)", "pt"),
        ("[Pedido #10001] (13 de noviembre de 2026)", "es"),
        ("Pedido n.º 10001 (viernes, 13 de noviembre de 2026)", "es"),
        ("[Commande n°10001] (13 novembre 2026)", "fr"),
        ("Commande #10001 (13/11/2026 à 10h00)", "fr"),
        ("[Bestellung Nr. 10001] (13. November 2026)", "de"),
        ("Bestellnummer 10001 (13.11.2026 um 10:00 Uhr)", "de"),
        ("[Ordine #10001] (13 Novembre 2026)", "it"),
        ("[Bestelling # 10001] (13 november 2026)", "nl"),
        ("Bestelnummer 10001 (vrijdag 13 november 2026)", "nl"),
    ],
)
def test_order_heading_date_is_other(text: str, lang: str, tz: ZoneInfo) -> None:
    """A date that is all a pair of parentheses holds after an order number
    is the order date, as WooCommerce's e-mails print it."""
    (found,) = date_expressions(text, REF, tz, lang)
    assert (found.start, found.end) == (_day(13), _day(13))
    assert found.other


@pytest.mark.parametrize(
    ("text", "lang", "day"),
    [
        ("Encomenda #10001 (entrega 20/11)", "pt", _day(20)),
        ("Order #10001 (delivery on November 25)", "en", _day(25)),
        ("Entrega prevista (25/11)", "pt", _day(25)),
    ],
)
def test_parenthesised_delivery_date(
    text: str, lang: str, day: date, tz: ZoneInfo
) -> None:
    """Parentheses that hold other words, or follow no order number, keep a
    delivery date."""
    (found,) = date_expressions(text, REF, tz, lang)
    assert not found.other
    assert _dates(find_delivery_eta(text, REF, tz, lang)) == (day, day)


@pytest.mark.parametrize(
    ("text", "lang", "day"),
    [
        ("Receberá a sua encomenda hoje.", "pt", _day(17)),
        ("Receberás a tua encomenda hoje.", "pt", _day(17)),
        ("Vai receber a sua encomenda hoje.", "pt", _day(17)),
        ("Vais receber a tua encomenda hoje.", "pt", _day(17)),
        ("Recebe hoje a sua encomenda.", "pt", _day(17)),
        ("Recebes hoje a tua encomenda.", "pt", _day(17)),
        ("Você receberá o seu pedido hoje.", "pt", _day(17)),
        ("You'll receive your order today.", "en", _day(17)),
        ("You will receive your order today.", "en", _day(17)),
        ("You will get your parcel today.", "en", _day(17)),
        ("You'll get your parcel today.", "en", _day(17)),
        ("Recibirá su pedido hoy.", "es", _day(17)),
        ("Recibirás tu pedido hoy.", "es", _day(17)),
        ("Usted recibirá su pedido hoy.", "es", _day(17)),
        ("Vous recevrez votre colis aujourd'hui.", "fr", _day(17)),
        ("Tu recevras ton colis aujourd'hui.", "fr", _day(17)),
        ("Sie erhalten Ihr Paket heute.", "de", _day(17)),
        ("Du erhältst dein Paket heute.", "de", _day(17)),
        ("Riceverai il tuo ordine oggi.", "it", _day(17)),
        ("Riceverà il suo ordine oggi.", "it", _day(17)),
        ("Je ontvangt je pakket vandaag.", "nl", _day(17)),
        ("U ontvangt uw pakket vandaag.", "nl", _day(17)),
        # The day first, other days and other word orders.
        ("Hoje, vai receber a sua encomenda.", "pt", _day(17)),
        ("Today you'll receive your parcel.", "en", _day(17)),
        ("Heute erhalten Sie Ihr Paket.", "de", _day(17)),
        ("Vandaag ontvang je je pakket.", "nl", _day(17)),
        ("Sie werden Ihr Paket morgen erhalten.", "de", _day(18)),
        ("Am 20. November erhalten Sie Ihr Paket.", "de", _day(20)),
        ("Vous recevrez votre colis demain.", "fr", _day(18)),
        ("You'll receive your order on 20 November.", "en", _day(20)),
        ("Olá, receberá a sua nova encomenda amanhã.", "pt", _day(18)),
        # A pronoun stands for the parcel the sentence names.
        ("O seu pedido foi enviado e vai recebê-lo amanhã.", "pt", _day(18)),
        ("Tu pedido está en camino y lo recibirá hoy.", "es", _day(17)),
        ("Votre colis est en route, vous le recevrez demain.", "fr", _day(18)),
        ("Il tuo pacco è in viaggio e lo riceverai domani.", "it", _day(18)),
        ("Your order has shipped and you will receive it today.", "en", _day(17)),
    ],
)
def test_receive_phrase(text: str, lang: str, day: date, tz: ZoneInfo) -> None:
    """The day the customer receives the parcel is a delivery date."""
    assert _dates(find_delivery_eta(text, REF, tz, lang)) == (day, day)


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        # The shop receives the order.
        ("Recebemos hoje a sua encomenda.", "pt"),
        ("We received your order today.", "en"),
        ("Hemos recibido tu pedido hoy.", "es"),
        ("Nous avons reçu votre commande aujourd'hui.", "fr"),
        ("Wir haben Ihre Bestellung heute erhalten.", "de"),
        ("Abbiamo ricevuto il tuo ordine oggi.", "it"),
        ("We hebben je bestelling vandaag ontvangen.", "nl"),
        ("O vendedor recebe hoje a sua encomenda.", "pt"),
        # Something else is received.
        ("Receberá hoje um e-mail com o código de seguimento.", "pt"),
        ("You'll receive a tracking number today.", "en"),
        ("You'll receive your order confirmation today.", "en"),
        ("Sie erhalten heute eine Versandbestätigung.", "de"),
        ("Recibirá un SMS hoy.", "es"),
        ("Receberá o código de entrega por SMS no dia 20.", "pt"),
        ("Enviámos-lhe um e-mail. Vai recebê-lo hoje.", "pt"),
        ("Sobald die Sendung zugestellt wurde, erhalten Sie eine E-Mail.", "de"),
        ("Zodra je pakket is bezorgd, ontvang je een e-mail.", "nl"),
        ("You'll get free delivery today.", "en"),
        # Shipping today.
        ("Envio hoje, 17/11.", "pt"),
        ("Ships today.", "en"),
        ("Envio hoje, receberá a sua encomenda.", "pt"),
        # An offer.
        ("Encomende hoje e receberá a sua encomenda.", "pt"),
        ("Order today and you'll receive your parcel.", "en"),
        # No statement that the parcel comes that day.
        ("Não receberá a sua encomenda hoje.", "pt"),
        ("Sie erhalten Ihr Paket heute nicht.", "de"),
        ("Recebe hoje a sua encomenda?", "pt"),
        ("Erhalten Sie Ihr Paket heute?", "de"),
        ("Ontvang je pakket vandaag.", "nl"),
        ("Quand vous recevrez votre colis demain, vérifiez son contenu.", "fr"),
        ("Receberá a sua encomenda hoje se encomendar até às 14h.", "pt"),
    ],
)
def test_receive_phrase_needs_the_customer_and_the_parcel(
    text: str, lang: str, tz: ZoneInfo
) -> None:
    """The shop receiving, something else received, shipping, negations,
    questions and conditions give no delivery date."""
    assert find_delivery_eta(text, REF, tz, lang) is None


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        (
            "Receberá o seu envio:\nquarta-feira 30 de dezembro - segunda-feira 4 de janeiro",
            "pt",
        ),
        ("Recibirás tu envío:\nmiércoles 30 de diciembre - lunes 4 de enero", "es"),
        (
            "You will receive your order:\nWednesday 30 December - Monday 4 January",
            "en",
        ),
        (
            "Sie erhalten Ihre Sendung:\nMittwoch, 30. Dezember - Montag, 4. Januar",
            "de",
        ),
        ("Vous recevrez votre colis :\nmercredi 30 décembre - lundi 4 janvier", "fr"),
        ("Riceverai il tuo ordine:\nmercoledì 30 dicembre - lunedì 4 gennaio", "it"),
        (
            "Je ontvangt je bestelling:\n\nwoensdag 30 december - maandag 4 januari",
            "nl",
        ),
    ],
)
def test_receive_label_has_its_days_on_the_next_line(
    text: str, lang: str, tz: ZoneInfo
) -> None:
    """A sentence saying the customer receives the parcel that ends in a
    colon, as a label, has its days on the next line, over the new year
    too (#50)."""
    sent = datetime(2026, 12, 28, 9, 0, tzinfo=UTC)
    assert _dates(find_delivery_eta(text, sent, tz, lang)) == (
        _day(30, 12),
        _day(4, 1, 2027),
    )


@pytest.mark.parametrize(
    "text",
    [
        # No label.
        "Receberá o seu envio em breve.\nquarta-feira 30 de dezembro",
        # Something else is received.
        "Receberá um SMS:\nquarta-feira 30 de dezembro",
        # The line after the label isn't the next one with words.
        "Receberá o seu envio:\nPode segui-lo na sua conta.\nquarta-feira 30 de dezembro",
    ],
)
def test_receive_label_takes_only_its_next_line(text: str, tz: ZoneInfo) -> None:
    """Only a label's next line gives its days (#50)."""
    sent = datetime(2026, 12, 28, 9, 0, tzinfo=UTC)
    assert find_delivery_eta(text, sent, tz, "pt") is None


@pytest.mark.parametrize(
    ("label", "days", "lang"),
    [
        (
            "Receberás a tua entrega:",
            "Quarta-feira 30, Dezembro - Segunda-feira 04, Janeiro",
            "pt",
        ),
        (
            "Receberás a tua entrega:",
            "Quarta-feira 30, Dezembro a Segunda-feira 04, Janeiro",
            "pt",
        ),
        ("Receberás a tua entrega:", "30, Dezembro - 04, Janeiro", "pt"),
        ("Recibirás tu entrega:", "Miércoles 30, Diciembre - Lunes 04, Enero", "es"),
        (
            "You will receive your delivery:",
            "Wednesday 30, December - Monday 04, January",
            "en",
        ),
        (
            "Tu recevras ta livraison :",
            "Mercredi 30, Décembre - Lundi 04, Janvier",
            "fr",
        ),
        (
            "Riceverai la tua consegna:",
            "Mercoledì 30, Dicembre - Lunedì 04, Gennaio",
            "it",
        ),
        (
            "Du erhältst deine Lieferung:",
            "Mittwoch 30, Dezember - Montag 04, Januar",
            "de",
        ),
        (
            "Je ontvangt je levering:",
            "Woensdag 30, December - Maandag 04, Januari",
            "nl",
        ),
    ],
)
def test_days_with_a_comma_before_the_month(
    label: str, days: str, lang: str, tz: ZoneInfo
) -> None:
    """Zara's "sent" e-mail writes a comma between the day and the month:
    after a weekday, or alone on the line under the label, the whole range
    counts, not only its first day (#53)."""
    sent = datetime(2026, 12, 29, 10, 4, tzinfo=UTC)
    assert _dates(find_delivery_eta(f"{label}\n{days}", sent, tz, lang)) == (
        _day(30, 12),
        _day(4, 1, 2027),
    )


def test_a_day_with_a_comma_alone_is_that_day(tz: ZoneInfo) -> None:
    """One day with a comma before its month reads as that day (#53)."""
    sent = datetime(2026, 12, 29, 10, 4, tzinfo=UTC)
    text = "Receberás a tua entrega:\nQuarta-feira 30, Dezembro"
    assert _dates(find_delivery_eta(text, sent, tz, "pt")) == (_day(30, 12),) * 2


@pytest.mark.parametrize(
    ("text", "day"),
    [
        # 30 January is a Saturday: the comma ends the date, as before.
        (
            "Entrega prevista: quarta-feira 30, janeiro começa com saldos!",
            _day(30, 12),
        ),
        ("Entrega prevista: sábado 30, janeiro", _day(30, 1, 2027)),
    ],
)
def test_a_day_with_a_comma_falls_on_its_weekday(
    text: str, day: date, tz: ZoneInfo
) -> None:
    """A day with a comma before its month counts only on the weekday
    before it (#53)."""
    sent = datetime(2026, 12, 29, 10, 4, tzinfo=UTC)
    assert _dates(find_delivery_eta(text, sent, tz, "pt")) == (day, day)


@pytest.mark.parametrize(
    "text",
    [
        # A list or a count before a month's name isn't a date.
        "Encomendas 3, Dezembro 2026",
        "Receberás a tua entrega:\nEncomendas 3, Dezembro 2026",
        "Lote 1, 2, 3, Dezembro",
        # Alone on its line, but under no label.
        "30, Dezembro - 04, Janeiro",
        "Obrigado pela compra.\n30, Dezembro",
    ],
)
def test_a_comma_before_a_month_needs_a_weekday_or_a_line_of_its_own(
    text: str, tz: ZoneInfo
) -> None:
    """Without a weekday before it, a day with a comma before a month's name
    is a date only alone on its line under a label (#53)."""
    sent = datetime(2026, 12, 29, 10, 4, tzinfo=UTC)
    assert parse_eta(text, sent, tz, "pt") is None


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        # The order verb before the date.
        ("Encomende hoje e receberá a sua encomenda amanhã.", "pt"),
        ("Compre hoje e receberá a sua encomenda amanhã.", "pt"),
        ("Se encomendar hoje, a sua encomenda chega amanhã.", "pt"),
        ("Prime members: order today, you'll receive your order tomorrow.", "en"),
        ("Order within 2 hrs and you'll get it tomorrow.", "en"),
        ("Order now and you'll get it today.", "en"),
        ("Buy today, get it tomorrow.", "en"),
        ("If you order today, your parcel arrives tomorrow.", "en"),
        ("Pide hoy y recibirás tu pedido mañana.", "es"),
        ("Si compras hoy, tu pedido llega mañana.", "es"),
        ("Commandez aujourd'hui, vous recevrez votre colis demain.", "fr"),
        ("Si vous commandez aujourd'hui, votre colis arrive demain.", "fr"),
        ("Bestellen Sie heute und Sie erhalten Ihr Paket morgen.", "de"),
        ("Wenn Sie heute bestellen, kommt Ihr Paket morgen an.", "de"),
        ("Ordina oggi e riceverai il tuo ordine domani.", "it"),
        ("Se ordini oggi, il tuo pacco arriva domani.", "it"),
        ("Bestel vandaag en je ontvangt je pakket morgen.", "nl"),
        ("Als je vandaag bestelt, komt je pakket morgen aan.", "nl"),
        # The order verb after it, as the date's condition.
        ("Get it tomorrow if you order within 3 hrs.", "en"),
        ("Get it tomorrow when you order within 3 hrs.", "en"),
        ("Your parcel arrives tomorrow morning if you order today.", "en"),
        ("A sua encomenda chega amanhã se encomendar hoje.", "pt"),
        ("Entrega mañana si pides antes de las 14h.", "es"),
        ("Livraison demain si vous commandez avant 14h.", "fr"),
        ("Ihr Paket kommt morgen an, wenn Sie heute bestellen.", "de"),
        ("Consegna domani se ordini entro le 14.", "it"),
        ("Je pakket komt morgen aan als je vandaag bestelt.", "nl"),
        ("Je ontvangt je pakket morgen als je vandaag bestelt.", "nl"),
    ],
)
def test_offer_gives_no_delivery_date(text: str, lang: str, tz: ZoneInfo) -> None:
    """An offer to whoever orders now gives no delivery date, whether its
    order verb comes before the date or after it."""
    assert find_delivery_eta(text, REF, tz, lang) is None


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("Unfortunately you'll receive your order today only if you are home.", "en"),
        ("You'll receive your parcel today, but only if you are home.", "en"),
        ("Your parcel arrives today only if you are home.", "en"),
        ("Receberá a sua encomenda hoje apenas se estiver em casa.", "pt"),
        ("A sua encomenda chega hoje, mas só se estiver em casa.", "pt"),
        ("Recibirás tu pedido hoy solo si estás en casa.", "es"),
        ("Vous recevrez votre colis aujourd'hui seulement si vous êtes là.", "fr"),
        ("Sie erhalten Ihr Paket heute nur, wenn Sie zu Hause sind.", "de"),
        ("Ihr Paket kommt heute an, aber nur wenn Sie zu Hause sind.", "de"),
        ("Riceverai il tuo ordine oggi solo se sei a casa.", "it"),
        ("Je ontvangt je pakket vandaag alleen als je thuis bent.", "nl"),
        ("Je pakket komt vandaag aan, maar alleen als je thuis bent.", "nl"),
    ],
)
def test_only_if_gives_no_delivery_date(text: str, lang: str, tz: ZoneInfo) -> None:
    """A day that holds only if something else happens is no delivery date."""
    assert find_delivery_eta(text, REF, tz, lang) is None


@pytest.mark.parametrize(
    ("text", "lang", "first", "last"),
    [
        # Receiving on a day.
        ("A sua encomenda foi enviada. Receberá a sua encomenda hoje.", "pt", 17, 17),
        ("Receberá a sua encomenda entre 17 e 18 de novembro.", "pt", 17, 18),
        ("Deverá receber a sua encomenda até 25 de novembro.", "pt", 25, 25),
        ("You'll receive your order within 2-3 business days.", "en", 19, 20),
        ("Sie werden Ihr Paket am 20. November erhalten.", "de", 20, 20),
        ("Your order is on its way. You'll get it on Friday.", "en", 20, 20),
        # Order words that make no offer.
        ("Encomenda enviada, receberá a sua encomenda amanhã.", "pt", 18, 18),
        ("Purchase confirmed, you'll receive it tomorrow.", "en", 18, 18),
        ("Thank you for your order. You'll receive it tomorrow.", "en", 18, 18),
        ("Order now shipped: you'll receive it tomorrow.", "en", 18, 18),
        ("Tu compra ha sido enviada y la recibirás mañana.", "es", 18, 18),
        ("Commande expédiée : vous la recevrez demain.", "fr", 18, 18),
        ("Vielen Dank für Ihren Kauf, Sie erhalten Ihr Paket morgen.", "de", 18, 18),
        ("Ordine spedito, riceverai il tuo ordine domani.", "it", 18, 18),
        ("Bestelling verzonden, je ontvangt je pakket morgen.", "nl", 18, 18),
        # An offer that isn't the date's condition.
        ("Arriving tomorrow - order more today!", "en", 18, 18),
        (
            "Your order arrives tomorrow. Order more today for free shipping.",
            "en",
            18,
            18,
        ),
        (
            "Your parcel arrives tomorrow and, if you order more today, we'll add it.",
            "en",
            18,
            18,
        ),
        (
            "Je pakket komt morgen aan. Als je vandaag bestelt, sturen we het apart.",
            "nl",
            18,
            18,
        ),
        # Other conditions.
        ("Your parcel arrives tomorrow morning if all goes well.", "en", 18, 18),
        ("A sua encomenda chega amanhã se tudo correr bem.", "pt", 18, 18),
        ("Llega mañana si no hay incidencias.", "es", 18, 18),
        ("Zustellung morgen, falls keine Verzögerung eintritt.", "de", 18, 18),
        (
            "You'll receive your parcel today, but if you're out we'll try again.",
            "en",
            17,
            17,
        ),
        ("Tu pedido llega hoy, solo se necesita tu firma.", "es", 17, 17),
        (
            "Your parcel arrives today\nOnly if you're out, ask a neighbour.",
            "en",
            17,
            17,
        ),
    ],
)
def test_delivery_date_beside_an_offer_or_condition(
    text: str, lang: str, first: int, last: int, tz: ZoneInfo
) -> None:
    """Order words that make no offer, an offer that isn't the date's
    condition, other conditions, Spanish "solo se" and a condition in the
    next sentence keep the delivery date."""
    assert _dates(find_delivery_eta(text, REF, tz, lang)) == (_day(first), _day(last))


def _june(day: int, month: int = 6) -> date:
    return date(2026, month, day)


@pytest.mark.parametrize(
    ("text", "lang", "expected"),
    [
        ("A sua encomenda está no cacifo. Levante até 26/06.", "pt", _june(26)),
        ("Prazo de levantamento: 23/06/2026", "pt", _june(23)),
        ("O seu pacote está disponível na loja até 22/06.", "pt", _june(22)),
        (
            "Disponível para levantamento a partir de amanhã, 16-06-2026, "
            "durante 10 dias úteis.",
            "pt",
            _june(29),
        ),
        (
            "Tu paquete te espera en el punto de recogida. "
            "Recógelo antes del 25 de junio.",
            "es",
            _june(25),
        ),
        ("Plazo de recogida: 25/06/2026", "es", _june(25)),
        (
            "Your parcel is waiting at the locker. Collect it by Friday.",
            "en",
            _june(19),
        ),
        ("Please pick up your package before 26 June.", "en", _june(26)),
        ("Ihr Paket liegt bis zum 23.06. zur Abholung bereit.", "de", _june(23)),
        ("Abholfrist: 26.06.2026", "de", _june(26)),
        ("Lagerfrist bis 26.06.2026", "de", _june(26)),
        ("Votre colis est à retirer avant le 27 juin.", "fr", _june(27)),
        ("Délai de retrait : 25/06/2026", "fr", _june(25)),
        ("Il pacco resterà in giacenza fino al 29 giugno.", "it", _june(29)),
        ("Termine per il ritiro: 26/06/2026", "it", _june(26)),
        # GLS Italy's (#35, research-071-gls).
        (
            "La tua spedizione GLS 12345678901 è pronta per il ritiro presso il "
            "Parcel Shop fino al giorno 26/06/2026 compreso.",
            "it",
            _june(26),
        ),
        ("Je pakket ligt tot 25 juni klaar om op te halen.", "nl", _june(25)),
        ("Uiterste ophaaldatum: 25-06-2026", "nl", _june(25)),
        (
            "Votre colis est mis à disposition au point relais jusqu'au 25 juin.",
            "fr",
            _june(25),
        ),
        ("Ihr Paket liegt in der Filiale bis zum 26.06. bereit.", "de", _june(26)),
        (
            "Je pakket ligt voor je klaar bij het afhaalpunt tot en met 25 juni.",
            "nl",
            _june(25),
        ),
    ],
)
def test_find_collect_by(text: str, lang: str, expected: date, tz: ZoneInfo) -> None:
    """The last day to collect a parcel, in the 7 languages."""
    assert find_collect_by(text, REF_JUNE, tz, lang, pickup=True) == expected
    assert find_collect_by(text, REF_JUNE, tz, lang) == expected
    assert find_collect_by(text, REF_JUNE, tz, None, pickup=True) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Data limite: 23/06/2026", _june(23)),
        ("Disponível até 01/07/2026", _june(1, 7)),
    ],
)
def test_collect_by_needs_a_pickup_for_plain_deadlines(
    text: str, expected: date, tz: ZoneInfo
) -> None:
    """A deadline that doesn't say "collect" counts only on pickup notices."""
    assert find_collect_by(text, REF_JUNE, tz, "pt", pickup=True) == expected
    assert find_collect_by(text, REF_JUNE, tz, "pt") is None


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("Desconto de 10% disponível até 30/06.", "pt"),
        ("Pague os direitos aduaneiros até 25/06 para receber a encomenda.", "pt"),
        ("Pode devolver o artigo até 30/06.", "pt"),
        ("Disponível para devolução até 30/06.", "pt"),
        ("Prazo de entrega: 19/06/2026", "pt"),
        ("Lieferfrist: 19.06.2026", "de"),
        ("Levante até 30/09/2026.", "pt"),
        ("Levante até 10/06/2026.", "pt"),
        ("Disponível desde hoje às 09:15.", "pt"),
        ("Free delivery on orders until 30 June.", "en"),
        (
            "Envía tus paquetes desde cualquier punto pickup con un 25% de "
            "descuento hasta el 30/06.",
            "es",
        ),
    ],
)
def test_collect_by_skips_other_deadlines(text: str, lang: str, tz: ZoneInfo) -> None:
    """Offers, duties, returns, delivery deadlines, past and far dates."""
    assert find_collect_by(text, REF_JUNE, tz, lang, pickup=True) is None


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        (
            "Your parcel will be available for collection at the locker by "
            "Tuesday 23 June.",
            "en",
        ),
        ("Your parcel will be available for pickup by 23/06.", "en"),
        (
            "A sua encomenda estará disponível para levantamento o mais tardar "
            "a 23/06.",
            "pt",
        ),
        ("Tu paquete estará disponible para recoger antes del 23/06.", "es"),
        (
            "Ihr Paket wird spätestens am 23.06. in der Filiale zur Abholung "
            "bereitliegen.",
            "de",
        ),
        ("Votre colis sera disponible en point relais au plus tard le 23/06.", "fr"),
        (
            "Votre colis sera mis à disposition dans votre point relais au plus "
            "tard le 23/06.",
            "fr",
        ),
        ("Il pacco sarà disponibile per il ritiro entro il 23/06.", "it"),
        ("Je pakket ligt uiterlijk 23 juni klaar bij het afhaalpunt.", "nl"),
    ],
)
def test_available_by_is_an_arrival(text: str, lang: str, tz: ZoneInfo) -> None:
    """Available "by" a date is when it arrives, not the last day to collect."""
    assert find_collect_by(text, REF_JUNE, tz, lang, pickup=True) is None
    assert find_collect_by(text, REF_JUNE, tz, None) is None


@pytest.mark.parametrize(
    ("text", "lang", "expected"),
    [
        (
            "Não foi possível entregar a sua encomenda. "
            "Nova tentativa: quarta-feira, 17 de junho.",
            "pt",
            _june(17),
        ),
        (
            "No hemos podido entregar tu paquete. Volveremos a intentarlo el 17/06.",
            "es",
            _june(17),
        ),
        ("We missed you today. We'll try again tomorrow.", "en", _june(16)),
        ("Next attempt:\nWednesday 17 June", "en", _june(17)),
        (
            "Wir haben Sie nicht angetroffen. "
            "Der nächste Zustellversuch erfolgt am 17.06.",
            "de",
            _june(17),
        ),
        (
            "Nous sommes passés en votre absence. "
            "Nouvelle tentative de livraison le 17 juin.",
            "fr",
            _june(17),
        ),
        (
            "Non eri in casa. "
            "Il prossimo tentativo di consegna è previsto per il 17 giugno.",
            "it",
            _june(17),
        ),
        (
            "We hebben je gemist. De volgende bezorgpoging is op woensdag 17 juni.",
            "nl",
            _june(17),
        ),
        ("Ausente. Nueva entrega mañana.", "es", _june(16)),
        ("Volveremos a pasar el miércoles.", "es", _june(17)),
        ("Destinatário ausente. Voltaremos a passar amanhã.", "pt", _june(16)),
        ("Le livreur repassera demain.", "fr", _june(16)),
        ("Il corriere ripasserà mercoledì.", "it", _june(17)),
        ("Wir versuchen es morgen erneut.", "de", _june(16)),
        ("We proberen het morgen opnieuw.", "nl", _june(16)),
        (
            "Nous sommes passés en votre absence. "
            "Nouvelle livraison : mardi 16/06 entre 9h et 12h.",
            "fr",
            _june(16),
        ),
        ("Prochaine livraison : mercredi 17 juin, entre 13h et 18h.", "fr", _june(17)),
        ("Un nouveau passage aura lieu demain.", "fr", _june(16)),
        ("Prochain passage : mercredi 17 juin.", "fr", _june(17)),
        ("Nouvelle date de livraison : 17/06.", "fr", _june(17)),
        ("Próxima entrega: quarta-feira, 17 de junho.", "pt", _june(17)),
        ("Nova data de entrega: 17/06.", "pt", _june(17)),
        ("Próxima entrega: miércoles 17 de junio.", "es", _june(17)),
        ("Nueva fecha de entrega: 17/06.", "es", _june(17)),
        ("Haremos un nuevo reparto mañana.", "es", _june(16)),
        ("Next delivery: Wednesday 17 June.", "en", _june(17)),
        ("New delivery date: 17/06.", "en", _june(17)),
        ("Neuer Zustelltermin: Mittwoch, 17.06.", "de", _june(17)),
        ("Die nächste Zustellung erfolgt am 17.06.", "de", _june(17)),
        ("Nuova consegna: mercoledì 17 giugno.", "it", _june(17)),
        ("Il corriere effettuerà un nuovo passaggio domani.", "it", _june(16)),
        ("Prossima consegna: 17/06.", "it", _june(17)),
        ("Nieuwe bezorgdatum: woensdag 17 juni.", "nl", _june(17)),
        ("Volgende bezorging: woensdag 17 juni.", "nl", _june(17)),
    ],
)
def test_find_next_attempt(text: str, lang: str, expected: date, tz: ZoneInfo) -> None:
    """The day of the next delivery attempt, in the 7 languages."""
    assert find_next_attempt(text, REF_JUNE, tz, lang) == expected
    assert find_next_attempt(text, REF_JUNE, tz, None) == expected
    # The date in the text wins over the parser's estimate.
    assert find_next_attempt(text, REF_JUNE, tz, lang, eta_start=_june(18)) == expected


def test_next_attempt_without_a_date_takes_the_estimate(tz: ZoneInfo) -> None:
    """A planned attempt with no date of its own is on the estimated day."""
    text = "We'll try again soon."
    assert find_next_attempt(text, REF_JUNE, tz, "en", eta_start=_june(18)) == _june(18)
    assert find_next_attempt(text, REF_JUNE, tz, "en") is None
    # Not too far ahead.
    assert find_next_attempt(text, REF_JUNE, tz, "en", eta_start=_june(3, 7)) is None


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("Não haverá nova tentativa de entrega. A encomenda foi devolvida.", "pt"),
        ("Pode solicitar uma nova tentativa até 19/06.", "pt"),
        ("Request a redelivery by Friday.", "en"),
        ("No further attempts will be made.", "en"),
        ("If you would like a new attempt, choose a date.", "en"),
        ("Ein weiterer Zustellversuch erfolgt nicht.", "de"),
        ("Pide una nueva entrega antes del 19/06.", "es"),
        ("Agende uma nova entrega no nosso site.", "pt"),
        ("Le livreur ne repassera pas.", "fr"),
        ("Bitte versuchen Sie es später erneut.", "de"),
        ("Choisissez une nouvelle date de livraison sur notre site.", "fr"),
        ("Choose a new delivery date online.", "en"),
        ("Wählen Sie einen neuen Liefertermin.", "de"),
        ("Elige una nueva fecha de entrega antes del 19/06.", "es"),
        ("Scegli una nuova data di consegna.", "it"),
        ("Kies een nieuwe bezorgdatum.", "nl"),
        ("Escolha uma nova data de entrega até 19/06.", "pt"),
        ("Enter a new delivery address by 19/06.", "en"),
    ],
)
def test_no_next_attempt(text: str, lang: str, tz: ZoneInfo) -> None:
    """Denied, offered or conditional attempts aren't planned ones."""
    assert find_next_attempt(text, REF_JUNE, tz, lang, eta_start=_june(18)) is None


def test_next_attempt_too_far_ahead(tz: ZoneInfo) -> None:
    """An attempt more than 14 days ahead isn't read."""
    assert find_next_attempt("Next attempt: 3 July.", REF_JUNE, tz, "en") is None


@pytest.mark.parametrize(
    ("text", "lang", "expected"),
    [
        (
            "O objeto vai ficar disponível para levantamento a partir de amanhã, "
            "16-06-2026, no local indicado abaixo, durante 10 dias úteis.",
            "pt",
            _june(16),
        ),
        ("Pode levantar a encomenda a partir de quarta-feira.", "pt", _june(17)),
        (
            "Your parcel will be available for collection from tomorrow.",
            "en",
            _june(16),
        ),
        ("You can collect it from Wednesday at the Pickup point.", "en", _june(17)),
        ("Podrás recoger tu paquete a partir de mañana.", "es", _june(16)),
        ("Ihr Paket liegt ab morgen zur Abholung bereit.", "de", _june(16)),
        ("Ab dem 17.06. können Sie Ihr Paket in der Filiale abholen.", "de", _june(17)),
        ("Votre colis sera disponible en point relais dès demain.", "fr", _june(16)),
        ("Vous pourrez retirer votre colis à partir de demain.", "fr", _june(16)),
        ("Potrai ritirare il pacco da domani.", "it", _june(16)),
        (
            "Il pacco sarà disponibile per il ritiro a partire da domani.",
            "it",
            _june(16),
        ),
        ("Je pakket ligt vanaf morgen klaar om op te halen.", "nl", _june(16)),
        ("Vanaf woensdag kun je je pakket ophalen.", "nl", _june(17)),
    ],
)
def test_find_available_from(
    text: str, lang: str, expected: date, tz: ZoneInfo
) -> None:
    """A missed delivery's parcel collectable from a later day, in 7 languages."""
    assert find_available_from(text, REF_JUNE, tz, lang) == expected


@pytest.mark.parametrize(
    ("text", "lang"),
    [
        ("A encomenda já está disponível para levantamento na loja.", "pt"),
        ("Disponível para levantamento a partir de hoje.", "pt"),
        ("Faremos nova tentativa de entrega a partir de amanhã.", "pt"),
        ("Pode acompanhar a encomenda a partir de amanhã.", "pt"),
        ("Delivery from tomorrow between 9 and 18.", "en"),
        ("Collect it by Friday.", "en"),
        ("Te lo entregaremos por la mañana.", "es"),
        ("Available for collection from 3 July.", "en"),
        # Something else available from tomorrow, or its availability.
        ("A partir de amanhã poderá consultar a disponibilidade da encomenda.", "pt"),
        ("Ab morgen ist unser Kundenservice auch samstags verfügbar.", "de"),
        ("Da domani il servizio clienti è disponibile anche il sabato.", "it"),
        ("Vanaf morgen is onze klantenservice ook op zaterdag beschikbaar.", "nl"),
        ("From tomorrow our customer service is available on Saturdays.", "en"),
    ],
)
def test_no_available_from(text: str, lang: str, tz: ZoneInfo) -> None:
    """Collectable now, a delivery's or a tracking's day, too far ahead, or
    something else than the parcel available.
    """
    assert find_available_from(text, REF_JUNE, tz, lang) is None


@pytest.mark.parametrize(
    ("text", "lang", "expected"),
    [
        ("Pay by 4 December.", "en", date(2026, 12, 4)),
        (
            "Your package is available for pickup until 12 December. Pay the "
            "duties by 10 December.",
            "en",
            date(2026, 12, 10),
        ),
        (
            "A encomenda fica disponível para levantamento até 12 de dezembro. "
            "Pague os direitos até 10 de dezembro.",
            "pt",
            date(2026, 12, 10),
        ),
        ("Collect by 9 December. Payment due by 5 December.", "en", date(2026, 12, 5)),
        ("Payment due by 5 December. Collect by 9 December.", "en", date(2026, 12, 5)),
        ("Collect by 9 December.\nPay by 5 December.", "en", date(2026, 12, 5)),
        (
            "Abholung bis 12.12. Zahlen Sie die Gebühren bis 10.12.",
            "de",
            date(2026, 12, 10),
        ),
        # A German noun after a date's own full stop is capitalised: the words
        # after a date with none before it still say what it's for.
        ("Bitte bis zum 12.12. Zollgebühren bezahlen.", "de", date(2026, 12, 12)),
        ("Bitte bis 12.12. Paket abholen.", "de", None),
        (
            "Your parcel is held at our warehouse until 12 December to pay the "
            "import duties.",
            "en",
            date(2026, 12, 12),
        ),
    ],
)
def test_find_pay_by(text: str, lang: str, expected: date | None, tz: ZoneInfo) -> None:
    """A deadline to pay counts; one to collect, in its own sentence, doesn't."""
    assert find_pay_by(text, REF, tz, lang) == expected


# Tuesday 1 December 2026.
DEC1 = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
DEC5 = date(2026, 12, 5)
DEC9 = date(2026, 12, 9)


@pytest.mark.parametrize(
    ("text", "lang", "pay", "collect"),
    [
        ("Collect by 9 December. Pay by 5 December.", "en", DEC5, DEC9),
        ("Pay by 5 December. Collect by 9 December.", "en", DEC5, DEC9),
        (
            "Collect it by 9 December and pay the duties by 5 December.",
            "en",
            DEC5,
            DEC9,
        ),
        ("Levante até 9 de dezembro e pague até 5 de dezembro.", "pt", DEC5, DEC9),
        (
            "Recógelo antes del 9 de diciembre y paga antes del 5 de diciembre.",
            "es",
            DEC5,
            DEC9,
        ),
        (
            "Holen Sie die Sendung bis zum 09.12. ab und bezahlen Sie bis zum 05.12.",
            "de",
            DEC5,
            DEC9,
        ),
        ("Abholung bis 09.12. Zahlung bis 05.12.", "de", DEC5, DEC9),
        (
            "Retirez le colis avant le 9 décembre et payez avant le 5 décembre.",
            "fr",
            DEC5,
            DEC9,
        ),
        (
            "Ritira il pacco entro il 9 dicembre e paga entro il 5 dicembre.",
            "it",
            DEC5,
            DEC9,
        ),
        (
            "Haal het pakket op vóór 9 december en betaal vóór 5 december.",
            "nl",
            DEC5,
            DEC9,
        ),
        # Table cells, under their headings.
        (
            "Data limite de pagamento\n05/12/2026\nPrazo de levantamento\n09/12/2026",
            "pt",
            DEC5,
            DEC9,
        ),
        ("Abholfrist\n09.12.2026\nZahlungsfrist\n05.12.2026", "de", DEC5, DEC9),
        # A range ends on its last day.
        ("Abholbar vom 03.12. bis 09.12., Zahlung bis 05.12.", "de", DEC5, DEC9),
        ("Zahlbar vom 02.12. bis 05.12.", "de", DEC5, None),
        # Collecting after paying: the day is to collect.
        ("Retrait jusqu'au 09/12/2026 après paiement.", "fr", None, DEC9),
        ("Levantamento até 09/12/2026 após pagamento.", "pt", None, DEC9),
        # A delivery after paying gives no day to pay.
        ("Pay now and we'll deliver by 9 December.", "en", None, None),
        ("Pague agora e entregamos até 9 de dezembro.", "pt", None, None),
        (
            "Assim que o pagamento for confirmado, entregamos o envio no prazo de "
            "1 a 2 dias úteis.",
            "pt",
            None,
            None,
        ),
        (
            "Nach Zahlungseingang stellen wir die Sendung innerhalb von 1-2 "
            "Werktagen zu.",
            "de",
            None,
            None,
        ),
        # Labels of the day to pay.
        (
            "Prazo de pagamento: 05/12/2026. Depois desta data, o envio é "
            "devolvido ao remetente.",
            "pt",
            DEC5,
            None,
        ),
        ("Payment due date: 5 December 2026.", "en", DEC5, None),
        ("Vencimiento del pago: 05/12/2026.", "es", DEC5, None),
        ("Zahlungsfrist: 05.12.2026.", "de", DEC5, None),
        ("Échéance de paiement : 05/12/2026.", "fr", DEC5, None),
        ("Scadenza del pagamento: 05/12/2026.", "it", DEC5, None),
        ("Uiterste betaaldatum: 05-12-2026.", "nl", DEC5, None),
        # A comma before the limit word: the words before it say what for.
        ("Pague os direitos aduaneiros, até 5 de dezembro.", "pt", DEC5, None),
        ("Please pay the duties, no later than 5 December.", "en", DEC5, None),
        # A delivery that's paid for, after its preposition, is no delivery day.
        ("Pay the import duties for your delivery by 5 December.", "en", DEC5, None),
        ("Pague as taxas da sua entrega até 5 de dezembro.", "pt", DEC5, None),
        (
            "Bezahlen Sie die Gebühren für die Zustellung bis 05.12.2026.",
            "de",
            DEC5,
            None,
        ),
        ("Paga i dazi per la consegna entro il 5 dicembre.", "it", DEC5, None),
        (
            "We deliver within 2 days of payment, which is due by 5 December.",
            "en",
            DEC5,
            None,
        ),
        # The payment to be made by a day, then another date.
        (
            "O pagamento deve ser efetuado até 05/12/2026, caso contrário a "
            "encomenda será devolvida a 09/12/2026.",
            "pt",
            DEC5,
            None,
        ),
        (
            "Il pagamento va effettuato entro il 05/12/2026; la consegna avverrà "
            "entro il 09/12/2026.",
            "it",
            DEC5,
            None,
        ),
        # A pickup's period said without its word, and a range with it after.
        (
            "A encomenda fica no cacifo durante 3 dias (até 04/12/2026).",
            "pt",
            None,
            date(2026, 12, 4),
        ),
        ("Vom 03.12. bis 09.12. abholbar.", "de", None, DEC9),
        (
            "Betaal uiterlijk 5 december; wij bezorgen dan binnen 2 werkdagen.",
            "nl",
            DEC5,
            None,
        ),
    ],
)
def test_each_deadline_has_its_own_purpose(
    text: str, lang: str, pay: date | None, collect: date | None, tz: ZoneInfo
) -> None:
    """A date goes with its own deadline word: to pay, or to collect.

    Not with the next sentence's, nor with paying that a delivery follows.
    """
    assert find_pay_by(text, DEC1, tz, lang) == pay
    assert find_collect_by(text, DEC1, tz, lang, pickup=True) == collect
