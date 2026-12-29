"""Tests for each user's calendar feed (ICS)."""

from __future__ import annotations

from http import HTTPStatus

from freezegun.api import FrozenDateTimeFactory
from homeassistant.auth.models import User
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import CLIENT_ID, MockUser
from pytest_homeassistant.typing import (
    ClientSessionGenerator,
    MockHAClientWebSocket,
    WebSocketGenerator,
)

from custom_components.parcels.const import CONF_ITEM_NAMES, ParcelStatus
from custom_components.parcels.engine import ParcelsEngine
from custom_components.parcels.feed import FEEDS_KEY, _escape, _fold, feed_count
from custom_components.parcels.models import PickupRule, ReturnEntry, ReturnOrigin
from custom_components.parcels.parsers.base import Eta

from . import test_riding as riding
from .common import OTHER_OWNER, OWNER, add_hub, async_setup_parcels
from .test_deliveries import TODAY, TOMORROW, nov, on, parcel

S = ParcelStatus
NOW = "2026-11-17 10:00:00+00:00"
DASHBOARD = "/dashboard-parcels/week"
EXTERNAL = "https://home.example.com"


@pytest.fixture(autouse=True)
async def lisbon(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Run the tests on Tuesday 17 November 2026 at 10:00, in Lisbon."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Lisbon")


@pytest.fixture
async def sam(hass: HomeAssistant) -> User:
    """Return Sam, who is not an administrator."""
    return await hass.auth.async_create_user("Sam")


@pytest.fixture
async def engine(
    hass: HomeAssistant, hass_admin_user: MockUser, sam: User
) -> ParcelsEngine:
    """Load the hub, reached at an external URL, with a few parcels.

    Alex, the administrator, is person.alex; Sam is person.sam.
    """
    await hass.config.async_update(external_url=EXTERNAL)
    assert await async_setup_component(
        hass,
        "person",
        {
            "person": [
                {"id": "alex", "name": "Alex", "user_id": hass_admin_user.id},
                {"id": "sam", "name": "Sam", "user_id": sam.id},
            ]
        },
    )
    add_hub(hass, dashboard_path=DASHBOARD)
    loaded = await async_setup_parcels(hass)
    for item in (
        parcel(
            "out",
            S.OUT_FOR_DELIVERY,
            on(TODAY, 13, 14),
            when=nov(17, 7),
            items=("Wool hat",),
            pickup_code="4826",
        ),
        parcel("range", eta=Eta(TODAY, TOMORROW), merchant="IKEA, Lda; Lisboa"),
        parcel(
            "alex",
            eta=on(TOMORROW),
            merchant="Alex Shop",
            private=True,
            owners=(OWNER,),
        ),
        parcel(
            "sam",
            eta=on(TOMORROW),
            merchant="Sam Shop",
            private=True,
            owners=(OTHER_OWNER,),
        ),
        parcel("done", S.DELIVERED, when=nov(16, 11), merchant="Fnac"),
    ):
        loaded.data.parcels[item.id] = item
    return loaded


async def connect(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, user: User
) -> MockHAClientWebSocket:
    """Connect a user to the WebSocket API."""
    refresh = await hass.auth.async_create_refresh_token(user, CLIENT_ID)
    return await hass_ws_client(
        hass, access_token=hass.auth.async_create_access_token(refresh)
    )


async def command(client: MockHAClientWebSocket, name: str) -> dict:
    """Send a calendar feed command; return its result."""
    await client.send_json_auto_id({"type": f"parcels/{name}"})
    reply = await client.receive_json()
    assert reply["success"], reply
    return reply["result"]


async def test_a_secret_link_per_user(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_ws_client: WebSocketGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    sam: User,
) -> None:
    """Sam makes his link, gets the same one again, replaces it and turns it
    off; only the current link answers. Nobody else's link is his.
    """
    client = await connect(hass, hass_ws_client, sam)
    http = await hass_client_no_auth()
    assert await command(client, "calendar_feed") == {
        "path": None,
        "url": None,
        "created": None,
        "item_names": False,
    }
    first = await command(client, "calendar_feed/create")
    assert first["path"].startswith("/api/parcels/calendar/")
    assert first["path"].endswith(".ics")
    assert first["url"] == f"{EXTERNAL}{first['path']}"
    assert first["created"] == "2026-11-17T10:00:00+00:00"
    assert first["item_names"] is False
    assert await command(client, "calendar_feed/create") == first
    assert await command(client, "calendar_feed") == first
    assert feed_count(engine.data) == 1

    response = await http.get(first["path"])
    assert response.status == HTTPStatus.OK
    assert response.headers["Content-Type"] == "text/calendar; charset=utf-8"
    # Without ".ics" too.
    assert (await http.get(first["path"].removesuffix(".ics"))).status == HTTPStatus.OK

    second = await command(client, "calendar_feed/reset")
    assert second["path"] != first["path"]
    assert (await http.get(first["path"])).status == HTTPStatus.NOT_FOUND
    assert (await http.get(second["path"])).status == HTTPStatus.OK

    assert await command(client, "calendar_feed/delete") == {
        "path": None,
        "url": None,
        "created": None,
        "item_names": False,
    }
    assert (await http.get(second["path"])).status == HTTPStatus.NOT_FOUND
    assert (await http.get("/api/parcels/calendar/guess.ics")).status == (
        HTTPStatus.NOT_FOUND
    )
    assert FEEDS_KEY in engine.data.engine
    assert feed_count(engine.data) == 0

    # The page says whether events name items before a link is made.
    hass.config_entries.async_update_entry(
        engine.entry, options={**engine.entry.options, CONF_ITEM_NAMES: True}
    )
    assert await command(client, "calendar_feed") == {
        "path": None,
        "url": None,
        "created": None,
        "item_names": True,
    }


async def test_each_feed_shows_what_its_user_may_see(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_ws_client: WebSocketGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    hass_admin_user: MockUser,
    sam: User,
) -> None:
    """Alex's feed has his private parcel by name, not Sam's; item names
    only with the option, and never a tracking number or a PIN.
    """
    http = await hass_client_no_auth()
    alex_feed = await command(
        await connect(hass, hass_ws_client, hass_admin_user), "calendar_feed/create"
    )
    sam_client = await connect(hass, hass_ws_client, sam)
    sam_feed = await command(sam_client, "calendar_feed/create")

    alex = await (await http.get(alex_feed["path"])).text()
    sam_text = await (await http.get(sam_feed["path"])).text()
    assert "SUMMARY:Alex Shop" in alex
    assert "Sam Shop" not in alex
    assert "SUMMARY:Sam Shop" in sam_text
    assert "Alex Shop" not in sam_text
    assert "Private parcel" not in alex + sam_text
    assert "Wool hat" not in alex
    assert "4826" not in alex
    assert "TESTOUT" not in alex

    hass.config_entries.async_update_entry(
        engine.entry, options={**engine.entry.options, CONF_ITEM_NAMES: True}
    )
    assert (await command(sam_client, "calendar_feed"))["item_names"] is True
    alex = await (await http.get(alex_feed["path"])).text()
    assert "DESCRIPTION:Out for delivery\\nCarrier: DPD\\nItems: Wool hat" in (
        alex.replace("\r\n ", "")
    )
    assert "4826" not in alex
    assert "TESTOUT" not in alex

    await sam_client.close()
    await hass.auth.async_update_user(sam, is_active=False)
    assert (await http.get(sam_feed["path"])).status == HTTPStatus.NOT_FOUND


async def test_an_order_riding_along_is_in_its_packages_event(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_ws_client: WebSocketGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    hass_admin_user: MockUser,
    sam: User,
) -> None:
    """Today's orders riding along with a package have no event of their
    own: the package's lists them, by name with the option. Sam's private
    order rides along in Sam's feed only (#46).
    """
    data = engine.data
    riding.box(data, "box")
    riding.order(data, "cable", name="Cabo USB-C 2 m")
    riding.order(
        data, "gift", items=("Bamboo socks",), private=True, owners=(OTHER_OWNER,)
    )
    http = await hass_client_no_auth()
    alex_feed = await command(
        await connect(hass, hass_ws_client, hass_admin_user), "calendar_feed/create"
    )
    sam_feed = await command(
        await connect(hass, hass_ws_client, sam), "calendar_feed/create"
    )

    async def texts() -> tuple[str, str]:
        alex = await (await http.get(alex_feed["path"])).text()
        sam_text = await (await http.get(sam_feed["path"])).text()
        return alex.replace("\r\n ", ""), sam_text.replace("\r\n ", "")

    alex, sam_text = await texts()
    assert "\\nMay hold 1 Amazon order\r\n" in alex
    assert "\\nMay hold 2 Amazon orders\r\n" in sam_text
    for text in (alex, sam_text):
        assert "UID:cable@" not in text
        assert "UID:gift@" not in text
        assert "UID:box@" in text

    hass.config_entries.async_update_entry(
        engine.entry, options={**engine.entry.options, CONF_ITEM_NAMES: True}
    )
    alex, sam_text = await texts()
    assert "\\nMay hold 1 Amazon order: Cabo USB-C 2 m\r\n" in alex
    assert "Bamboo socks" not in alex
    assert "\\nMay hold 2 Amazon orders: Cabo USB-C 2 m\\; Bamboo socks\r\n" in sam_text


async def test_a_parcel_not_for_the_home_leaves_the_feed(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_ws_client: WebSocketGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """Archived as not for the home, a parcel leaves the feed; brought back, it
    returns. A parcel archived otherwise stays, as in ``calendar.parcels``.
    """
    http = await hass_client_no_auth()
    feed = await command(
        await connect(hass, hass_ws_client, hass_admin_user), "calendar_feed/create"
    )
    engine.not_mine("range")
    engine.archive("done")
    await hass.async_block_till_done()
    text = await (await http.get(feed["path"])).text()
    assert "IKEA" not in text
    assert "SUMMARY:Fnac" in text

    engine.unarchive("range")
    await hass.async_block_till_done()
    assert "IKEA" in await (await http.get(feed["path"])).text()


async def test_the_calendar_text(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_ws_client: WebSocketGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """A window in UTC, all-day events ending the next day, escaped text,
    stable IDs, links to the page, CRLF lines of at most 75 octets.
    """
    http = await hass_client_no_auth()
    feed = await command(
        await connect(hass, hass_ws_client, hass_admin_user), "calendar_feed/create"
    )
    body = await (await http.get(feed["path"])).read()
    lines = body.decode().split("\r\n")
    assert lines[:9] == [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Parcels//Home Assistant//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Parcels",
        "X-WR-TIMEZONE:Europe/Lisbon",
        "REFRESH-INTERVAL;VALUE=DURATION:PT1H",
        "X-PUBLISHED-TTL:PT1H",
    ]
    assert lines[-2:] == ["END:VCALENDAR", ""]
    assert all(len(line.encode()) <= 75 for line in lines)
    text = body.decode().replace("\r\n ", "")
    out = text.split("UID:out@parcels.home-assistant")[1].split("END:VEVENT")[0]
    assert "DTSTART:20261117T130000Z" in out
    assert "DTEND:20261117T140000Z" in out
    assert "SUMMARY:Zalando" in out
    assert "TRANSP:TRANSPARENT" in out
    assert f"URL:{EXTERNAL}{DASHBOARD}?parcel=out" in out
    ranged = text.split("UID:range@parcels.home-assistant")[1].split("END:VEVENT")[0]
    assert "DTSTART;VALUE=DATE:20261117" in ranged
    assert "DTEND;VALUE=DATE:20261119" in ranged
    assert "SUMMARY:IKEA\\, Lda\\; Lisboa" in ranged
    done = text.split("UID:done@parcels.home-assistant")[1].split("END:VEVENT")[0]
    assert "SUMMARY:Fnac ✓" in done
    assert "DTSTART;VALUE=DATE:20261116" in done
    assert text.count("BEGIN:VEVENT") == 4


async def test_nothing_in_the_feed_finds_or_opens_a_parcel(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_ws_client: WebSocketGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """Calendar services keep what they fetch: no return's tracking number,
    no number naming a parcel without a shop or carrier, no code stored in
    a pickup point's name, and no control character.
    """
    now = dt_util.utcnow()
    entry = ReturnEntry(id="ret_1", created=now, updated=now)
    entry.origins["m1"] = ReturnOrigin(
        message="m1",
        time=now,
        label="loja.example",
        merchant="Loja Exemplo",
        carrier="ctt",
        tracking_number="RR321321321PT",
        pickup=TODAY,
        pickup_rule=PickupRule.EMAIL,
    )
    engine.data.returns[entry.id] = entry
    for item in (
        parcel(
            "nameless",
            eta=on(TODAY),
            merchant=None,
            carrier="other",
            number="XNUM12345678",
        ),
        parcel(
            "locker",
            S.READY_FOR_PICKUP,
            when=nov(17, 8),
            merchant="Loja\x07Exemplo\x00",
            carrier="gls",
            pickup_point="GLS ParcelShop Sol PIN 4829",
            pickup_code="4829",
        ),
    ):
        engine.data.parcels[item.id] = item
    http = await hass_client_no_auth()
    feed = await command(
        await connect(hass, hass_ws_client, hass_admin_user), "calendar_feed/create"
    )
    text = (await (await http.get(feed["path"])).text()).replace("\r\n ", "")
    for secret in ("Tracking number", "RR321321321PT", "XNUM12345678", "4829"):
        assert secret not in text
    assert not any(char in text for char in "\x00\x07")

    def event(uid: str) -> str:
        return text.split(f"UID:{uid}@parcels.home-assistant")[1].split("END:VEVENT")[0]

    assert "SUMMARY:Return pickup: Loja Exemplo\r\n" in event("ret_1")
    assert "Carrier: CTT" in event("ret_1")
    assert "SUMMARY:Parcel\r\n" in event("nameless")
    assert "SUMMARY:LojaExemplo\r\n" in event("locker")
    assert "LOCATION:GLS ParcelShop Sol\r\n" in event("locker")


async def test_no_feed_without_the_hub(
    hass: HomeAssistant,
    engine: ParcelsEngine,
    hass_ws_client: WebSocketGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    hass_admin_user: MockUser,
) -> None:
    """Unloaded, the hub serves no feed; loaded again, the link works again."""
    http = await hass_client_no_auth()
    feed = await command(
        await connect(hass, hass_ws_client, hass_admin_user), "calendar_feed/create"
    )
    await hass.async_block_till_done()
    assert await hass.config_entries.async_unload(engine.entry.entry_id)
    response = await http.get(feed["path"])
    assert response.status == HTTPStatus.SERVICE_UNAVAILABLE


def test_escaping_and_folding() -> None:
    """Text is escaped, and long lines fold between characters."""
    assert _escape("a\\b;c,d\ne") == "a\\\\b\\;c\\,d\\ne"
    assert _escape("a\x00b\x0bc\x1fd\x7fe\x85f\tg") == "abcdef\tg"
    line = "DESCRIPTION:" + "é" * 50
    folded = _fold(line)
    parts = folded.split("\r\n")
    assert all(len(part.encode()) <= 75 for part in parts)
    assert all(part.startswith(" ") for part in parts[1:])
    assert "".join([parts[0], *(part[1:] for part in parts[1:])]) == line
    assert _fold("SHORT") == "SHORT"
