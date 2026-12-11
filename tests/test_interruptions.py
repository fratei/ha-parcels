"""Tests for quiet hours and time-sensitive notifications."""

from __future__ import annotations

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest

from custom_components.parcels.const import (
    CONF_CUTOFF_TIME,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_START_TIME,
)
from custom_components.parcels.interruptions import (
    QuietHours,
    mark_time_sensitive,
    valid_quiet_hours,
)

TZ = ZoneInfo("Europe/Lisbon")
DAY = date(2026, 12, 10)


def at(hour: int, minute: int = 0, day: date = DAY) -> datetime:
    """Return a moment in Lisbon, as UTC."""
    return dt_util.as_utc(
        datetime(day.year, day.month, day.day, hour, minute, tzinfo=TZ)
    )


@pytest.fixture(autouse=True)
async def lisbon(hass: HomeAssistant) -> None:
    """Run in Lisbon."""
    await hass.config.async_set_time_zone("Europe/Lisbon")


def test_quiet_hours_follow_the_cutoff_and_start_until_set() -> None:
    """Unset, they run from the cut-off to the start time."""
    assert QuietHours.from_options({}) == QuietHours(time(22), time(8))
    options = {CONF_CUTOFF_TIME: "21:30:00", CONF_START_TIME: "07:00:00"}
    assert QuietHours.from_options(options) == QuietHours(time(21, 30), time(7))
    options |= {CONF_QUIET_START: "23:00:00", CONF_QUIET_END: "06:45:00"}
    assert QuietHours.from_options(options) == QuietHours(time(23), time(6, 45))


@pytest.mark.parametrize(
    ("start", "end", "valid"),
    [
        (time(22), time(7), True),
        (time(0), time(7), True),
        (time(23), time(0), True),
        (time(0), time(0), True),
        (time(13), time(15), False),
    ],
)
def test_quiet_hours_run_through_midnight(start: time, end: time, valid: bool) -> None:
    """Quiet hours run through midnight; the same time twice is none."""
    assert valid_quiet_hours(start, end) is valid


async def test_when_quiet_hours_hold() -> None:
    """From their start to their end, the next morning; 00:00 is midnight."""
    quiet = QuietHours(time(22), time(7))
    assert quiet.window(DAY) == (at(7), at(22))
    assert [
        quiet.quiet(moment) for moment in (at(6, 59), at(7), at(21, 59), at(22))
    ] == [
        True,
        False,
        False,
        True,
    ]
    assert quiet.next_end(at(23)) == at(7, day=date(2026, 12, 11))
    assert quiet.next_end(at(3)) == at(7)
    assert [quiet.allows(time(hour)) for hour in (6, 7, 21, 22)] == [
        False,
        True,
        True,
        False,
    ]

    midnight = QuietHours(time(0), time(7))
    assert midnight.window(DAY) == (at(7), at(0, day=date(2026, 12, 11)))
    assert not midnight.quiet(at(23, 59))
    assert midnight.allows(time(23, 59))

    none = QuietHours(time(0), time(0))
    assert none.window(DAY) == (at(0), at(0, day=date(2026, 12, 11)))
    assert not none.quiet(at(3))
    assert none.allows(time(3))


def test_time_sensitive_has_high_priority_on_android_and_no_ttl() -> None:
    """Android gets high priority alone: a phone that's off gets it later.

    A ttl of 0 would drop it instead, though the companion app's relay
    doesn't forward one.
    """
    android: dict[str, object] = {"tag": "parcel"}
    mark_time_sensitive(android, android=True)
    assert android == {"tag": "parcel", "priority": "high"}

    apple: dict[str, object] = {"tag": "parcel"}
    mark_time_sensitive(apple, android=False)
    assert apple == {"tag": "parcel", "push": {"interruption-level": "time-sensitive"}}
