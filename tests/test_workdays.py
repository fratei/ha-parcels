"""Tests for the working days of return pickups."""

from __future__ import annotations

from datetime import date
import sys
from types import SimpleNamespace

from homeassistant.core import HomeAssistant
import pytest

from custom_components.parcels.workdays import WorkingDays, portugal_holidays

TODAY = date(2026, 11, 20)
# Tuesday 1 and Tuesday 8 December 2026 are public holidays in Portugal.
PT_HOLIDAYS = {
    date(2026, 12, 1): "Restauração da Independência",
    date(2026, 12, 8): "Imaculada Conceição",
}


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, list[int]]]:
    """Install a holidays package that knows Portugal only."""
    found: list[tuple[str, list[int]]] = []

    def country_holidays(country: str, years: list[int]) -> dict[date, str]:
        found.append((country, years))
        if country != "PT":
            raise NotImplementedError(f"Country {country} not available")
        return dict(PT_HOLIDAYS)

    monkeypatch.setitem(
        sys.modules, "holidays", SimpleNamespace(country_holidays=country_holidays)
    )
    return found


async def test_public_holidays_are_not_working_days(
    hass: HomeAssistant, calls: list[tuple[str, list[int]]]
) -> None:
    """The holidays of Home Assistant's country are skipped, then weekends."""
    hass.config.country = "PT"
    days = WorkingDays(hass)

    await days.async_load(TODAY)

    assert calls == [("PT", [2025, 2026, 2027])]
    assert days.source == "holidays:PT"
    assert days.next_working_day(date(2026, 11, 30)) == date(2026, 12, 2)
    assert days.next_working_day(date(2026, 12, 7)) == date(2026, 12, 9)
    assert days.next_working_day(date(2026, 11, 20)) == date(2026, 11, 23)

    await days.async_load(date(2026, 12, 31))
    assert len(calls) == 1
    await days.async_load(date(2027, 1, 1))
    assert calls[-1] == ("PT", [2026, 2027, 2028])


async def test_holidays_from_the_first_day_the_statistics_count(
    hass: HomeAssistant, calls: list[tuple[str, list[int]]]
) -> None:
    """With the first day the kept parcels tell of, every year from its own:
    the statistics count their working days. Not again while the years stay.
    """
    hass.config.country = "PT"
    days = WorkingDays(hass)

    await days.async_load(TODAY, date(2023, 6, 1))
    await days.async_load(TODAY, date(2023, 12, 31))
    await days.async_load(TODAY, date(2026, 1, 5))

    assert calls == [
        ("PT", [2023, 2024, 2025, 2026, 2027]),
        ("PT", [2025, 2026, 2027]),
    ]


@pytest.mark.parametrize(("country", "asked"), [(None, 0), ("XX", 1)])
async def test_monday_to_friday_for_an_unknown_country(
    hass: HomeAssistant,
    calls: list[tuple[str, list[int]]],
    country: str | None,
    asked: int,
) -> None:
    """Without a country the holidays package knows, it's Monday to Friday."""
    hass.config.country = country
    days = WorkingDays(hass)

    await days.async_load(TODAY)

    assert len(calls) == asked
    assert days.source == "weekdays"
    assert days.next_working_day(date(2026, 11, 30)) == date(2026, 12, 1)
    assert days.next_working_day(date(2026, 11, 20)) == date(2026, 11, 23)


async def test_portugal_without_the_holidays_package(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Parcels doesn't require the holidays package: it knows Portugal's
    national holidays itself, and another country counts Monday to Friday.
    """
    monkeypatch.setitem(sys.modules, "holidays", None)
    hass.config.country = "PT"
    days = WorkingDays(hass)

    await days.async_load(TODAY)

    assert days.source == "national:PT"
    assert days.next_working_day(date(2026, 11, 30)) == date(2026, 12, 2)
    assert days.next_working_day(date(2026, 12, 24)) == date(2026, 12, 28)

    hass.config.country = "ES"
    days = WorkingDays(hass)
    await days.async_load(TODAY)
    assert days.source == "weekdays"
    assert days.next_working_day(date(2026, 11, 30)) == date(2026, 12, 1)


def test_portugal_national_holidays() -> None:
    """The fixed ones, and Good Friday, Easter and Corpus Christi."""
    assert sorted(portugal_holidays([2026])) == [
        date(2026, 1, 1),
        date(2026, 4, 3),
        date(2026, 4, 5),
        date(2026, 4, 25),
        date(2026, 5, 1),
        date(2026, 6, 4),
        date(2026, 6, 10),
        date(2026, 8, 15),
        date(2026, 10, 5),
        date(2026, 11, 1),
        date(2026, 12, 1),
        date(2026, 12, 8),
        date(2026, 12, 25),
    ]
    assert {date(2027, 3, 26), date(2027, 5, 27)} <= portugal_holidays([2027])
