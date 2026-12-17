"""Working days, for the day a carrier picks up a customer return.

Monday to Friday, minus the public holidays of Home Assistant's country when
the holidays package is installed. Home Assistant's Workday and Holiday
integrations use that package; Parcels doesn't require it. Without it,
Parcels knows Portugal's national holidays itself, and other countries count
Monday to Friday.
"""

from __future__ import annotations

from datetime import date, timedelta
import logging

from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

SOURCE_WEEKDAYS = "weekdays"
SOURCE_HOLIDAYS = "holidays"
# Portugal's national holidays, which Parcels knows without the package.
SOURCE_BUILT_IN = "national"

_WEEKEND = frozenset({5, 6})
# A run of days off longer than this is a bad holiday list; stop looking.
_MAX_DAYS_OFF = 14


# Portugal's national public holidays on the same day each year (Lei n.º
# 7/2009, Código do Trabalho, art. 234.º): New Year, Freedom Day, Labour
# Day, Portugal Day, the Assumption, the Republic, All Saints, the
# Restoration of Independence, the Immaculate Conception and Christmas.
_PT_FIXED = (
    (1, 1),
    (4, 25),
    (5, 1),
    (6, 10),
    (8, 15),
    (10, 5),
    (11, 1),
    (12, 1),
    (12, 8),
    (12, 25),
)


def _easter(year: int) -> date:
    """Return Easter Sunday of a Gregorian year (the anonymous computus)."""
    golden = year % 19
    century, rest = divmod(year, 100)
    leap_c, leap_c_rest = divmod(century, 4)
    shift = (century + 8) // 25
    moon = (century - shift + 1) // 3
    epact = (19 * golden + century - leap_c - moon + 15) % 30
    leap_y, leap_y_rest = divmod(rest, 4)
    weekday = (32 + 2 * leap_c_rest + 2 * leap_y - epact - leap_y_rest) % 7
    late = (golden + 11 * epact + 22 * weekday) // 451
    month, day = divmod(epact + weekday - 7 * late + 114, 31)
    return date(year, month, day + 1)


def portugal_holidays(years: list[int]) -> frozenset[date]:
    """Return Portugal's national public holidays in ``years``.

    The fixed ones, and Good Friday, Easter and Corpus Christi, from Easter.
    Not Carnival, which isn't one, nor a municipality's own day.
    """
    days: set[date] = set()
    for year in years:
        days.update(date(year, month, day) for month, day in _PT_FIXED)
        easter = _easter(year)
        days.update((easter - timedelta(days=2), easter, easter + timedelta(days=60)))
    return frozenset(days)


def _country_holidays(country: str, years: list[int]) -> frozenset[date]:
    """Return the public holidays of ``country`` in ``years``.

    Runs in the executor: importing the package and building a country's
    holidays read files.
    """
    import holidays

    return frozenset(holidays.country_holidays(country, years=years))


class WorkingDays:
    """Monday to Friday, minus the public holidays of Home Assistant's country."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Start with Monday to Friday until the holidays are loaded."""
        self.hass = hass
        self._holidays: frozenset[date] = frozenset()
        self._years: tuple[int, ...] = ()
        self.source = SOURCE_WEEKDAYS

    async def async_load(self, today: date, since: date | None = None) -> None:
        """Load the holidays of last year, this year and next year.

        With ``since``, of every year from its year: the delivery statistics
        count the working days of every parcel Parcels keeps. Nothing is
        loaded again until the years change. Without the holidays package,
        Portugal has its national holidays, which Parcels knows; for another
        country, or one the package doesn't know, it's Monday to Friday.
        """
        first = min(today.year - 1, since.year if since else today.year)
        years = tuple(range(first, today.year + 2))
        if years == self._years:
            return
        self._years = years
        country = self.hass.config.country
        found: frozenset[date] = frozenset()
        source = SOURCE_WEEKDAYS
        if country:
            try:
                found = await self.hass.async_add_executor_job(
                    _country_holidays, country, list(years)
                )
            except ImportError:
                _LOGGER.debug("The holidays package isn't installed")
                if country == "PT":
                    found = portugal_holidays(list(years))
                    source = f"{SOURCE_BUILT_IN}:{country}"
            except Exception as err:  # Never fail the hub's start over holidays.
                _LOGGER.debug("No public holidays: %s", type(err).__name__)
            else:
                source = f"{SOURCE_HOLIDAYS}:{country}"
        self._holidays = found
        self.source = source

    def is_working_day(self, day: date) -> bool:
        """Return True on a weekday that isn't a public holiday."""
        return day.weekday() not in _WEEKEND and day not in self._holidays

    @property
    def holidays(self) -> frozenset[date]:
        """Return the public holidays loaded; none without the holidays package."""
        return self._holidays

    def next_working_day(self, day: date) -> date:
        """Return the first working day after ``day``."""
        following = day + timedelta(days=1)
        for _ in range(_MAX_DAYS_OFF):
            if self.is_working_day(following):
                return following
            following += timedelta(days=1)
        return following
