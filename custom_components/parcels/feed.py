"""A calendar feed of each user's deliveries, for phone calendars (ICS).

Any user can make a secret link to their own feed on the Parcels page: a
calendar app that subscribes to it shows the same events as
``calendar.parcels``, as that user may see them on the page. Someone else's
private parcels are left out, as are parcels archived as not for the home;
the user's own show with their details. An event tells what the lock screen
does: item names come only with the hub option that also shows them there
(``CONF_ITEM_NAMES``), and tracking numbers, PINs and pickup codes never,
since calendar services keep what they fetch. Each event keeps its
parcel's ID, so it moves when the parcel's day changes.

The link holds a random token, kept with the engine data by user: anyone
with the link can read the feed, as calendar apps can't sign in. A new link
replaces it, and turning the feed off deletes it. The feed answers only
while the token's user exists and is active.
"""

from __future__ import annotations

from datetime import date, datetime
import hmac
from http import HTTPStatus
import re
import secrets
from typing import Any, Final

from aiohttp import web
from homeassistant.core import HomeAssistant
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from .calendar import parcel_event, return_event
from .const import CONF_ITEM_NAMES
from .customer_returns import linked_parcels, order_index
from .engine import ParcelsEngine, get_engine
from .models import ParcelsData, dt_from_str, dt_to_str
from .riding import day_rides
from .views import Viewer, viewer_for

FEEDS_KEY: Final = "calendar_feeds"
FEED_PATH: Final = "/api/parcels/calendar/{token}.ics"
TOKEN_BYTES: Final = 32
CALENDAR_NAME: Final = "Parcels"
# How often calendar apps are asked to look again.
REFRESH: Final = "PT1H"
# Lines are folded at 75 octets (RFC 5545, 3.1).
LINE_OCTETS: Final = 75
UID_DOMAIN: Final = "parcels.home-assistant"
CRLF: Final = "\r\n"
# Control characters, which TEXT values can't hold (RFC 5545, 3.3.11), but
# for the tab and the line breaks that are escaped.
_CONTROL_RE: Final = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


# -- Tokens -------------------------------------------------------------------


def _feeds(data: ParcelsData) -> dict[str, dict[str, str]]:
    """Return the stored feeds by user, dropping any that can't be read."""
    stored = data.engine.get(FEEDS_KEY)
    if not isinstance(stored, dict):
        return {}
    return {
        user_id: feed
        for user_id, feed in stored.items()
        if isinstance(user_id, str)
        and isinstance(feed, dict)
        and isinstance(feed.get("token"), str)
        and feed["token"]
    }


def feed_count(data: ParcelsData) -> int:
    """Return how many users have a feed."""
    return len(_feeds(data))


def feed_of(data: ParcelsData, user_id: str) -> dict[str, str] | None:
    """Return a user's feed (its token and when it was made), or None."""
    return _feeds(data).get(user_id)


def create_feed(
    data: ParcelsData, user_id: str, now: datetime, *, renew: bool = False
) -> dict[str, str]:
    """Return a user's feed, made now if it had none, or with ``renew``."""
    feeds = _feeds(data)
    if renew or user_id not in feeds:
        feeds[user_id] = {
            "token": secrets.token_urlsafe(TOKEN_BYTES),
            "created": dt_to_str(now) or "",
        }
        data.engine[FEEDS_KEY] = feeds
    return feeds[user_id]


def delete_feed(data: ParcelsData, user_id: str) -> bool:
    """Delete a user's feed; return True when there was one."""
    feeds = _feeds(data)
    if feeds.pop(user_id, None) is None:
        return False
    data.engine[FEEDS_KEY] = feeds
    return True


def user_of(data: ParcelsData, token: str) -> str | None:
    """Return the user whose feed has ``token``, comparing in constant time."""
    found: str | None = None
    given = token.encode()
    for user_id, feed in _feeds(data).items():
        if hmac.compare_digest(feed["token"].encode(), given):
            found = user_id
    return found


def feed_path(token: str) -> str:
    """Return the path of a feed."""
    return FEED_PATH.format(token=token)


def base_url(hass: HomeAssistant) -> str | None:
    """Return the URL phones reach Home Assistant at, preferring the external one."""
    try:
        return get_url(hass, prefer_external=True, allow_ip=True)
    except NoURLAvailableError:
        return None


def item_names(engine: ParcelsEngine) -> bool:
    """Return True when feeds name items: the hub's item names option."""
    return bool(engine.options.get(CONF_ITEM_NAMES))


def feed_json(
    hass: HomeAssistant, feed: dict[str, str] | None, *, items: bool
) -> dict[str, Any]:
    """Return a user's feed as the page shows it: its path and full URL, and
    whether its events name items, which the page says before a link is made.
    """
    if feed is None:
        return {"path": None, "url": None, "created": None, "item_names": items}
    path = feed_path(feed["token"])
    base = base_url(hass)
    created = dt_from_str(feed.get("created"))
    return {
        "path": path,
        "url": f"{base.rstrip('/')}{path}" if base else None,
        "created": dt_to_str(created),
        "item_names": items,
    }


# -- The calendar ---------------------------------------------------------------


def _escape(text: str) -> str:
    """Escape a TEXT value (RFC 5545, 3.3.11), without control characters."""
    return (
        _CONTROL_RE.sub("", text)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def _fold(line: str) -> str:
    """Fold a content line at 75 octets, never inside a character."""
    data = line.encode()
    parts: list[bytes] = []
    limit = LINE_OCTETS
    while len(data) > limit:
        cut = limit
        while cut > 0 and data[cut] & 0xC0 == 0x80:
            cut -= 1
        parts.append(data[:cut])
        data = data[cut:]
        # A folded line starts with a space, which counts.
        limit = LINE_OCTETS - 1
    parts.append(data)
    return (CRLF + " ").join(part.decode() for part in parts)


def _date(value: date) -> str:
    return value.strftime("%Y%m%d")


def _utc(value: datetime) -> str:
    return dt_util.as_utc(value).strftime("%Y%m%dT%H%M%SZ")


def _when(key: str, value: date | datetime) -> str:
    if isinstance(value, datetime):
        return f"{key}:{_utc(value)}"
    return f"{key};VALUE=DATE:{_date(value)}"


def _event_lines(event: Any, uid: str, stamp: str, url: str | None) -> list[str]:
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid}@{UID_DOMAIN}",
        f"DTSTAMP:{stamp}",
        _when("DTSTART", event.start),
        _when("DTEND", event.end),
        f"SUMMARY:{_escape(event.summary)}",
        "TRANSP:TRANSPARENT",
    ]
    if event.description:
        lines.append(f"DESCRIPTION:{_escape(event.description)}")
    if event.location:
        lines.append(f"LOCATION:{_escape(event.location)}")
    if url:
        lines.append(f"URL:{url}")
    lines.append("END:VEVENT")
    return lines


def calendar_text(
    engine: ParcelsEngine, viewer: Viewer, now: datetime, base: str | None = None
) -> str:
    """Return a user's feed: their parcels' and returns' events, as ICS.

    ``base`` is the URL each event links to the Parcels page at, if any.
    """
    data = engine.data
    today = dt_util.as_local(now).date()
    items = item_names(engine)
    notifier = engine.notifier
    stamp = _utc(now)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Parcels//Home Assistant//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{CALENDAR_NAME}",
        f"X-WR-TIMEZONE:{engine.hass.config.time_zone}",
        f"REFRESH-INTERVAL;VALUE=DURATION:{REFRESH}",
        f"X-PUBLISHED-TTL:{REFRESH}",
    ]
    events: list[tuple[Any, str, str | None]] = []
    visible = [parcel for parcel in data.parcels.values() if viewer.can_see(parcel)]
    # An order riding along today is in its package's event (#46).
    rides = day_rides(data, visible, today)
    for parcel in visible:
        if rides.rides(parcel.id):
            continue
        event = parcel_event(
            parcel,
            today,
            named=True,
            items=items,
            number=False,
            riders=[data.parcels[pid] for pid in rides.holds(parcel.id)],
        )
        if event is None:
            continue
        link = notifier.parcel_url(parcel.id) if notifier and base else None
        events.append((event, parcel.id, link))
    if data.returns:
        index = order_index(data)
        for entry in data.returns.values():
            linked = linked_parcels(entry, index)
            if not viewer.can_see_return(entry, linked):
                continue
            event = return_event(entry, linked, today, named=True, number=False)
            link = notifier.return_url(entry.id) if notifier and base else None
            events.append((event, entry.id, link))
    events.sort(key=lambda row: (row[0].start_datetime_local, row[1]))
    for event, uid, link in events:
        url = f"{base.rstrip('/')}{link}" if base and link else None
        lines.extend(_event_lines(event, uid, stamp, url))
    lines.append("END:VCALENDAR")
    return "".join(_fold(line) + CRLF for line in lines)


class CalendarFeedView(HomeAssistantView):
    """Serve a user's feed to calendar apps, which can't sign in."""

    url = "/api/parcels/calendar/{token}"
    name = "api:parcels:calendar"
    requires_auth = False

    async def get(self, request: web.Request, token: str) -> web.Response:
        """Return the feed of the token's user, or 404."""
        hass = request.app[KEY_HASS]
        engine = get_engine(hass)
        if engine is None or not engine.started:
            return web.Response(status=HTTPStatus.SERVICE_UNAVAILABLE)
        user_id = user_of(engine.data, token.removesuffix(".ics"))
        user = await hass.auth.async_get_user(user_id) if user_id else None
        if user is None or not user.is_active:
            return web.Response(status=HTTPStatus.NOT_FOUND)
        text = calendar_text(
            engine, viewer_for(hass, user), dt_util.utcnow(), base_url(hass)
        )
        return web.Response(
            text=text,
            content_type="text/calendar",
            charset="utf-8",
            headers={
                "Cache-Control": "no-cache",
                "Content-Disposition": 'inline; filename="parcels.ics"',
            },
        )
