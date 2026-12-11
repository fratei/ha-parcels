"""Tests for the links to carriers' and shops' pages."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.parcels.links import (
    ALLOWED_HOSTS,
    OrderLink,
    ParcelLinks,
    allowed,
    carrier_links,
    order_links,
    parcel_links,
)
from custom_components.parcels.models import Origin, Parcel, ParcelEvent, Source
from custom_components.parcels.views import Viewer, parcel_json

NOW = datetime(2026, 12, 11, 9, tzinfo=UTC)
CTT = "https://www.ctt.pt/feapl_2/app/open/objectSearch/objectSearch.jspx?lang=def"
MYDPD = "https://www.dpdgroup.com/pt/mydpd/"
SEUR = "https://www.seur.com/livetracking/?segOnlineIdentificador="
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
            "4567890123456789",
            ParcelLinks(
                tracking="https://s.correosexpress.com/SeguimientoSinCP/search-es"
                "?shippingNumber=4567890123456789",
                manage="https://s.correosexpress.com/SeguimientoSinCP/search-es"
                "?shippingNumber=4567890123456789",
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
            "ES12345678",
            ParcelLinks(
                tracking=f"{SEUR}ES12345678&segOnlineIdioma=es",
                manage="https://www.seur.com/en/private/change-my-delivery/",
                live=f"{SEUR}ES12345678&segOnlineIdioma=es",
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
            "JJD000390007827441",
            ParcelLinks(
                tracking="https://www.dhl.com/pt-pt/home/tracking.html?submit=1"
                "&tracking-id=JJD000390007827441"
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
    """Each carrier's own pages, from the number alone.

    Only a DHL Express waybill can be managed on On Demand Delivery, and
    Paack's and MRW's pages take the number typed in.
    """
    assert carrier_links(carrier, number) == expected


@pytest.mark.parametrize(
    ("carrier", "number"),
    [
        ("correos_express", "00000000000"),
        ("dpd", "0123456789012"),
        ("ups", "1Z999AA10123456785"),
        ("dhl", "1234567890"),
        ("ctt", "RR123456784PT"),
    ],
)
def test_no_link_for_a_number_that_isnt_whole(carrier: str, number: str) -> None:
    """A partial or mistyped number could show someone else's parcel.

    An all-zero number, one digit short, a wrong check digit: no link at all,
    also where the page takes the number typed in.
    """
    assert carrier_links(carrier, number) == ParcelLinks()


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

    Newest e-mail first; a digital order, or an order named by another
    sender, has none. Leroy Merlin's e-mails open its orders page once.
    """
    parcel = _parcel(
        Origin(
            id="o1",
            source=Source.PARSER,
            time=NOW,
            label="amazon.de",
            order_numbers=("302-1234567-1234567", "D01-1234567-1234567"),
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
