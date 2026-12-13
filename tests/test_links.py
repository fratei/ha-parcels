"""Tests for the links to carriers' and shops' pages."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.parcels.const import MailKind, ParcelStatus
from custom_components.parcels.links import (
    ALLOWED_HOSTS,
    CTT_CUSTOMS_PORTAL,
    OrderLink,
    ParcelLinks,
    allowed,
    carrier_links,
    customs_payment_url,
    email_url,
    order_links,
    parcel_links,
)
from custom_components.parcels.models import Origin, Parcel, ParcelEvent, Source
from custom_components.parcels.parsers.base import CustomsDue
from custom_components.parcels.views import Viewer, parcel_json

NOW = datetime(2026, 12, 11, 9, tzinfo=UTC)
CTT = "https://www.ctt.pt/feapl_2/app/open/objectSearch/objectSearch.jspx?lang=def"
MYDPD = "https://www.dpdgroup.com/pt/mydpd/"
SEUR = "https://www.seur.com/livetracking/?segOnlineIdentificador="
CEX = "https://s.correosexpress.com/SeguimientoSinCP/search-es?shippingNumber="
ODD = "https://delivery.dhl.com/prg/waybill.xhtml?ctrycode=PT"
AMAZON_TRACK = (
    "https://www.amazon.es/progress-tracker/package?orderId=302-1234567-1234567"
)


@pytest.mark.parametrize(
    ("carrier", "number", "expected"),
    [
        (
            "ctt",
            "RR123456785PT",
            ParcelLinks(
                tracking=f"{CTT}&objects=RR123456785PT",
                manage=f"{CTT}&objects=RR123456785PT",
            ),
        ),
        (
            "correos_express",
            "9314159265358975",
            ParcelLinks(
                tracking=f"{CEX}9314159265358975",
                manage=f"{CEX}9314159265358975",
            ),
        ),
        # A label number links the shipment it holds.
        (
            "correos_express",
            "63141592653589701828207",
            ParcelLinks(
                tracking=f"{CEX}9314159265358975",
                manage=f"{CEX}9314159265358975",
            ),
        ),
        (
            "gls",
            "00A6Z78A",
            ParcelLinks(
                tracking="https://gls-group.com/PT/pt/receber-envios/seguir-envio/"
                "?match=00A6Z78A"
            ),
        ),
        (
            "gls",
            "51234567890",
            ParcelLinks(
                tracking="https://gls-group.com/PT/pt/receber-envios/seguir-envio/"
                "?match=51234567890"
            ),
        ),
        (
            "dpd",
            "01234567890128",
            ParcelLinks(
                tracking="https://tracking.dpd.pt/pt?reference=01234567890128",
                manage=MYDPD,
                live=MYDPD,
            ),
        ),
        (
            "ups",
            "1Z999AA10123456784",
            ParcelLinks(
                tracking="https://www.ups.com/track?loc=pt_PT"
                "&tracknum=1Z999AA10123456784"
            ),
        ),
        (
            "fedex",
            "123456789012",
            ParcelLinks(
                tracking="https://www.fedex.com/fedextrack/?trknbr=123456789012"
            ),
        ),
        (
            "seur",
            "07334001234567",
            ParcelLinks(
                tracking=f"{SEUR}07334001234567&segOnlineIdioma=es",
                manage="https://www.seur.com/en/private/change-my-delivery/",
                live=f"{SEUR}07334001234567&segOnlineIdioma=es",
            ),
        ),
        (
            "dhl",
            "1234567891",
            ParcelLinks(
                tracking="https://www.dhl.com/pt-pt/home/tracking.html?submit=1"
                "&tracking-id=1234567891",
                manage=ODD,
            ),
        ),
        (
            "dhl",
            "JJD000390007827441123",
            ParcelLinks(
                tracking="https://www.dhl.com/pt-pt/home/tracking.html?submit=1"
                "&tracking-id=JJD000390007827441123"
            ),
        ),
        (
            "dhl",
            "00340434161234567896",
            ParcelLinks(
                tracking="https://www.dhl.com/pt-pt/home/tracking.html?submit=1"
                "&tracking-id=00340434161234567896"
            ),
        ),
        (
            "paack",
            "Ab3dE7gH9_1",
            ParcelLinks(tracking="https://paack.co/shipments/tracking"),
        ),
        (
            "mrw",
            "01234567",
            ParcelLinks(tracking="https://www.mrw.es/seguimiento/"),
        ),
    ],
)
def test_carrier_links(carrier: str, number: str, expected: ParcelLinks) -> None:
    """Each carrier's own pages, from a number in one of its full formats.

    Only a DHL Express waybill can be managed on On Demand Delivery, and
    Paack's and MRW's pages take the number typed in.
    """
    assert carrier_links(carrier, number) == expected


SEARCH = {
    "correos_express": ParcelLinks(
        tracking="https://www.correosexpress.es/es/herramientas/localizador-de-envios"
    ),
    "ctt": ParcelLinks(
        tracking="https://www.ctt.pt/feapl_2/app/open/objectSearch/objectSearch.jspx"
    ),
    "seur": ParcelLinks(
        tracking="https://www.seur.com/livetracking/",
        manage="https://www.seur.com/en/private/change-my-delivery/",
    ),
    "dpd": ParcelLinks(tracking="https://tracking.dpd.pt/pt", manage=MYDPD, live=MYDPD),
    "gls": ParcelLinks(
        tracking="https://gls-group.com/PT/pt/receber-envios/seguir-envio/"
    ),
    "ups": ParcelLinks(tracking="https://www.ups.com/track?loc=pt_PT"),
    "fedex": ParcelLinks(tracking="https://www.fedex.com/fedextrack/"),
    "dhl": ParcelLinks(tracking="https://www.dhl.com/pt-pt/home/tracking.html"),
}


@pytest.mark.parametrize(
    ("carrier", "number"),
    [
        ("correos_express", "00000000000"),
        ("correos_express", "1234567890"),
        ("correos_express", "123456789012345"),
        ("correos_express", "9314159265358976"),
        ("correos_express", "93141592653589750"),
        ("ctt", "RR123456784PT"),
        ("ctt", "RR123456785P"),
        ("ctt", "AB1234567CD"),
        ("ctt", "RR\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff15PT"),
        ("seur", "ABC12345"),
        ("seur", "0123456789"),
        ("seur", "0733400123456"),
        ("dpd", "0123456789012"),
        ("dpd", "012345678901280"),
        (
            "dpd",
            "\uff10\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff19\uff10\uff11\uff12\uff18",
        ),
        ("gls", "123456789012"),
        ("gls", "12345678"),
        ("ups", "1Z999AA10123456785"),
        ("fedex", "123456789013"),
        ("dhl", "1234567890"),
        ("dhl", "JJD00039000782744112"),
        ("dhl", "123456789012"),
    ],
)
def test_a_number_not_in_a_full_format_opens_the_search_page(
    carrier: str, number: str
) -> None:
    """A partial, mistyped or unchecked number could show someone else's parcel.

    All zeros, a digit short or too many, a wrong check digit, other digits
    than ASCII ones, or a format without a check digit Parcels can't tell
    whole: the carrier's search page, where the number is typed, and only
    the pages that don't take it.
    """
    assert carrier_links(carrier, number) == SEARCH[carrier]


def test_no_number_no_link() -> None:
    """Without a number, a carrier's pages don't show."""
    assert carrier_links("dpd", None) == ParcelLinks()
    assert carrier_links("correos_express", "") == ParcelLinks()


def test_kept_links() -> None:
    """A carrier without pages here keeps the parsers' link, on its own host.

    Amazon's "Track package" link also shows the courier on the day.
    """
    assert carrier_links(None, None, AMAZON_TRACK) == ParcelLinks(
        tracking=AMAZON_TRACK, live=AMAZON_TRACK
    )
    assert carrier_links("amazon", "TBA123456789012", AMAZON_TRACK) == ParcelLinks(
        tracking=AMAZON_TRACK, live=AMAZON_TRACK
    )
    assert carrier_links(
        "other", "AB1234567890", "https://t.17track.net/en#nums=AB1234567890"
    ) == ParcelLinks(tracking="https://t.17track.net/en#nums=AB1234567890")
    for kept in (
        "https://track.example.com/AB1234567890",
        "http://www.amazon.es/progress-tracker/package",
        "https://user@www.amazon.es/progress-tracker/package",
        "https://www.amazon.es:8443/progress-tracker/package",
        "https://bit.ly/3AbCdEf",
    ):
        assert carrier_links("other", "AB1234567890", kept) == ParcelLinks()


def test_allowed_hosts() -> None:
    """Only the carriers', Amazon's, Leroy Merlin's and 17TRACK's hosts."""
    assert "www.amazon.es" in ALLOWED_HOSTS
    assert "www.leroymerlin.pt" in ALLOWED_HOSTS
    assert allowed("https://www.dpdgroup.com/pt/mydpd/")
    assert not allowed("https://www.dpdgroup.com.evil.example/pt/mydpd/")
    assert not allowed(None)


def _parcel(*origins: Origin) -> Parcel:
    parcel = Parcel(
        id="p_000000000001",
        created=NOW,
        updated=NOW,
        origins={origin.id: origin for origin in origins},
        events=[ParcelEvent(time=NOW, source=Source.PARSER, origin=origins[0].id)],
    )
    return parcel


def test_order_links() -> None:
    """Amazon's orders open in the store their e-mails came from.

    Newest e-mail first; a digital order, one in other digits than ASCII
    ones, or an order named by another sender, has none. Leroy Merlin's e-mails open its orders page once.
    """
    parcel = _parcel(
        Origin(
            id="o1",
            source=Source.PARSER,
            time=NOW,
            label="amazon.de",
            order_numbers=(
                "302-1234567-1234567",
                "D01-1234567-1234567",
                # In fullwidth digits.
                "302-1234567-1234567".translate(
                    {ord(d): ord(d) + 0xFEE0 for d in "0123456789"}
                ),
            ),
        ),
        Origin(
            id="o2",
            source=Source.PARSER,
            time=NOW.replace(hour=10),
            label="amazon.co.uk",
            order_numbers=("405-7654321-7654321",),
        ),
        Origin(
            id="o3",
            source=Source.PARSER,
            time=NOW,
            label="ctt.pt",
            order_numbers=("123-1234567-1234567",),
        ),
        Origin(
            id="o4",
            source=Source.PARSER,
            time=NOW.replace(hour=8),
            label="leroymerlin.pt",
        ),
        Origin(
            id="o5",
            source=Source.PARSER,
            time=NOW.replace(hour=7),
            label="leroymerlin.pt",
        ),
    )
    assert order_links(parcel) == (
        OrderLink(
            url="https://www.amazon.co.uk/your-orders/order-details"
            "?orderID=405-7654321-7654321",
            order="405-7654321-7654321",
        ),
        OrderLink(
            url="https://www.amazon.de/your-orders/order-details"
            "?orderID=302-1234567-1234567",
            order="302-1234567-1234567",
        ),
        OrderLink(url="https://www.leroymerlin.pt/area-de-cliente/seguir-encomenda/"),
    )


def test_page_shows_links_to_who_may_see_them() -> None:
    """The parcel's details have its links, and say it's archived as not
    the home's; someone who may not see the parcel gets none of it.
    """
    parcel = _parcel(
        Origin(
            id="o1",
            source=Source.PARSER,
            time=NOW,
            label="amazon.es",
            carrier="dpd",
            tracking_number="01234567890128",
            order_numbers=("302-1234567-1234567",),
        )
    )
    parcel.not_mine = True
    parcel.archived = NOW
    links = parcel_links(parcel)
    shown = parcel_json(parcel, Viewer(is_admin=True))
    assert shown["tracking_url"] == links.tracking
    assert shown["manage_url"] == shown["live_url"] == MYDPD
    assert shown["order_links"] == [
        {"url": links.order, "order": "302-1234567-1234567"}
    ]
    assert shown["not_mine"] is True

    parcel.private = True
    parcel.origins["o1"].owners = ("person.sam_example",)
    parcel.touch(NOW)
    hidden = parcel_json(parcel, Viewer(is_admin=True))
    assert hidden["restricted"] is True
    assert hidden["tracking_url"] is hidden["manage_url"] is hidden["live_url"] is None
    assert hidden["order_links"] == []
    assert hidden["not_mine"] is False


def _held(carrier: str, customs: CustomsDue) -> Parcel:
    """Return a parcel that customs hold, from its carrier's notice."""
    parcel = _parcel(Origin(id="o1", source=Source.PARSER, time=NOW, carrier=carrier))
    parcel.events.append(
        ParcelEvent(
            time=NOW,
            source=Source.PARSER,
            origin="o1",
            status=ParcelStatus.EXCEPTION,
            kind=MailKind.CUSTOMS,
            customs=customs,
        )
    )
    return parcel


DHL_PAY = "https://del.dhl.com/PT/p/5830271941?token=TEST0000"


@pytest.mark.parametrize(
    ("carrier", "customs", "expected"),
    [
        ("ctt", CustomsDue(payment=True), CTT_CUSTOMS_PORTAL),
        ("ctt_expresso", CustomsDue(payment=True, url=DHL_PAY), CTT_CUSTOMS_PORTAL),
        ("dhl", CustomsDue(payment=True, url=DHL_PAY), DHL_PAY),
        # Only on a host the carrier documents, and only to pay.
        (
            "dhl",
            CustomsDue(payment=True, url="https://del.dhl.com.example.net/p"),
            None,
        ),
        ("ups", CustomsDue(payment=True, url=DHL_PAY), None),
        ("ctt", CustomsDue(), None),
    ],
)
def test_customs_payment_link(
    carrier: str, customs: CustomsDue, expected: str | None
) -> None:
    """CTT's portal, or the carrier's documented page from its own notice."""
    parcel = _held(carrier, customs)
    assert customs_payment_url(parcel.state) == expected
    assert parcel_links(parcel).pay == expected


def test_page_shows_customs_to_who_may_see_them() -> None:
    """What's due, and where to pay; someone who may not see the parcel gets neither."""
    parcel = _held(
        "ctt",
        CustomsDue(payment=True, amount="6.75", currency="EUR"),
    )
    shown = parcel_json(parcel, Viewer(is_admin=True))
    assert shown["status"] == "exception"
    assert shown["customs"] == {
        "payment": True,
        "amount": "6.75",
        "currency": "EUR",
        # CTT's 20 days from its notice.
        "pay_by": "2026-12-31",
        "pay_by_typical": True,
        "settled": False,
        "nothing_due": False,
        "settled_at": None,
    }
    assert shown["pay_url"] == CTT_CUSTOMS_PORTAL
    parcel.private = True
    parcel.origins["o1"].owners = ("person.sam_example",)
    parcel.touch(NOW)
    hidden = parcel_json(parcel, Viewer(is_admin=True))
    assert hidden["customs"] is hidden["pay_url"] is None


@pytest.mark.parametrize(
    ("provider", "address", "message_id", "expected"),
    [
        (
            "google",
            "alex@example.com",
            "18c1f3a2b4d5e6f7",
            "https://mail.google.com/mail/u/?authuser=alex@example.com#all/18c1f3a2b4d5e6f7",
        ),
        (
            "microsoft",
            "alex@example.com",
            "AAMkAGI1AAAoZCfHAAA=",
            "https://outlook.live.com/owa/?ItemID=AAMkAGI1AAAoZCfHAAA%3D"
            "&exvsurl=1&viewmodel=ReadMessageItem",
        ),
        # Not an ID its provider gives, or no provider.
        ("google", "alex@example.com", "ctt_in_transit_pt.eml", None),
        ("microsoft", "alex@example.com", "short", None),
        ("other", "alex@example.com", "18c1f3a2b4d5e6f7", None),
    ],
)
def test_email_link(
    provider: str, address: str, message_id: str, expected: str | None
) -> None:
    """The e-mail in Gmail, in its account, or in Outlook.com on the web."""
    assert email_url(provider, address, message_id) == expected
