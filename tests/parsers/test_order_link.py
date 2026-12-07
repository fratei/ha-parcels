"""Tests for picking a shop's order page link from an e-mail."""

from __future__ import annotations

from collections.abc import Callable
from urllib.parse import quote

import pytest

from custom_components.parcels.parsers.base import Link, MailMessage
from custom_components.parcels.parsers.normalize import html_to_text
from custom_components.parcels.parsers.order_link import (
    MAX_LINKS,
    order_page_link,
    unwrap_link,
)

SHOP = "https://www.loja-exemplo.example/conta/pedido/PE000001"
CTT = (
    "https://appserver.ctt.pt/CustomerArea/PublicArea_Detail"
    "?IsFromPublicArea=true&ObjectCodeInput=RR123456785PT"
)
UBIQUITI_STATUS = (
    "https://eu.store.ui.com/eu/en/order/00000000-0000-4000-8000-000000000001"
    "/status?customerId=00000000-0000-4000-8000-000000000002"
)


def _ses(target: str) -> str:
    """Wrap a link in Amazon SES click tracking."""
    return (
        "https://a1b2c3.r.eu-west-1.awstrack.me/L0/"
        + quote(target, safe=":=")
        + "/2/0102019a1b2c3d4e-5f6a7b8c-9d0e-4f1a-8b2c-3d4e5f6a7b8c-000000"
        "/Xy3kQ9wPzL_-2mN8vB4cR1tY6uE=474"
    )


def _safe(target: str) -> str:
    """Wrap a link in Outlook's Safe Links."""
    return (
        "https://eur01.safelinks.protection.outlook.com/?url="
        + quote(target, safe="")
        + "&data=05%7C02%7Calex%40example.com&reserved=0"
    )


def test_ubiquiti_order_page(load_eml: Callable[..., MailMessage]) -> None:
    """The wrapped "View Order" link is unwrapped; the invoice is skipped."""
    message = load_eml("common/ubiquiti_shipped_wrapped_link.eml")
    assert order_page_link(message.links) == UBIQUITI_STATUS


def test_image_button_alt_text() -> None:
    """A button that is an image is picked by its alt text."""
    _, links = html_to_text(
        "<p>A sua encomenda foi enviada.</p>"
        f'<a href="{_safe(_ses(SHOP))}"><img alt="VER PEDIDO"></a>'
        '<a href="https://www.instagram.com/loja"><img alt="Instagram"></a>'
    )
    assert order_page_link(links) == SHOP


@pytest.mark.parametrize(
    "text",
    [
        "VER PEDIDO",
        "Ver o meu pedido",
        "Acompanhar encomenda",
        "Rastrear pedido",
        "Seguimiento del pedido",
        "Sendung verfolgen",
        "Bestellung ansehen",
        "Voir ma commande",
        "Suivre mon colis",
        "Visualizza ordine",
        "Traccia il pacco",
        "Bekijk je bestelling",
        "Volg je pakket",
        "View Order",
        "Track your order",
        "Order #1001",
    ],
)
def test_order_and_track_texts(text: str) -> None:
    """Order and tracking buttons in the languages Parcels reads are picked."""
    assert (
        order_page_link([Link("https://www.example.com/", "Home"), Link(SHOP, text)])
        == SHOP
    )


@pytest.mark.parametrize(
    "text",
    [
        "Download Invoice",
        "Ver fatura",
        "Unsubscribe",
        "Return an item",
        "Write a review",
        "Cancel order",
        "Help",
        "Contact us",
        "Siga-nos",
        "Download on the App Store",
        "Shop now",
        "Home",
        "",
        "Track " + "the parcel that you ordered from our shop last week " * 2,
    ],
)
def test_other_texts(text: str) -> None:
    """Invoices, returns, help, apps, shopping and sentences are never picked."""
    assert order_page_link([Link(SHOP, text)]) is None


def test_track_beats_order() -> None:
    """The shop's tracking page comes before its order page."""
    links = [Link(SHOP, "View order"), Link(f"{SHOP}/track", "Track your order")]
    assert order_page_link(links) == f"{SHOP}/track"


def test_carrier_track_after_order() -> None:
    """A carrier's page without a number comes after the shop's order page."""
    assert (
        order_page_link([Link(CTT, "Seguir envio"), Link(SHOP, "Ver pedido")]) == SHOP
    )
    assert order_page_link([Link(CTT, "Seguir envio")]) == CTT


@pytest.mark.parametrize(
    "url",
    [
        "http://www.loja-exemplo.example/conta/pedido/PE000001",
        "https://eur01.safelinks.protection.outlook.com/?data=05%7C02&reserved=0",
        "https://www.instagram.com/loja",
        "https://www.facebook.com/loja/orders",
        "mailto:ajuda@loja-exemplo.example",
        "https://alex@www.loja-exemplo.example/pedido",
        SHOP + "?" + "a" * 2048,
    ],
)
def test_unusable_links_skipped(url: str) -> None:
    """Plain http, unreadable Safe Links and social pages are never kept."""
    assert order_page_link([Link(url, "Track order")]) is None
    assert order_page_link([Link(url, "Track order"), Link(SHOP, "Ver pedido")]) == SHOP


def test_links_looked_at() -> None:
    """Only an e-mail's first links are looked at."""
    links = [Link(f"https://www.example.com/{n}", "Home") for n in range(MAX_LINKS)]
    assert order_page_link([*links, Link(SHOP, "View order")]) is None
    assert order_page_link([*links[1:], Link(SHOP, "View order")]) == SHOP


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (SHOP, SHOP),
        (_ses(SHOP), SHOP),
        (_safe(SHOP), SHOP),
        (_safe(_ses(SHOP)), SHOP),
        (_safe(_safe(_ses(SHOP))), SHOP),
        (_safe(_safe(_safe(_safe(SHOP)))), None),
        (_safe("http://www.loja-exemplo.example/pedido"), None),
        ("http://www.loja-exemplo.example/pedido", None),
        ("https://a1b2c3.r.eu-west-1.awstrack.me/L0/opaque/2/0102019a/sig=474", None),
        ("https://eur01.safelinks.protection.outlook.com/?data=05&reserved=0", None),
        ("mailto:ajuda@loja-exemplo.example", None),
    ],
)
def test_unwrap_link(url: str, expected: str | None) -> None:
    """Safe Links and SES click tracking are taken off, a few levels deep."""
    assert unwrap_link(url) == expected
