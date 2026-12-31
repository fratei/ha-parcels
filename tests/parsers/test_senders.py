"""Tests for the known-sender table."""

from __future__ import annotations

import pytest

from custom_components.parcels.const import CARRIER_NAMES
from custom_components.parcels.parsers.senders import (
    KNOWN_SENDERS,
    is_free_mail,
    is_shop_domain,
    lookup,
    organizational_domain,
    relayed_sender,
    relays_carrier_mail,
)

# The random groups that end a made-up address of Apple's private relay.
RELAY = "ab12cd34ef56gh_k7m9p2q4"

PARSER_HINTS = {
    "amazon",
    "shop",
    "shopify",
    "leroymerlin",
    "zara",
    "ctt",
    "ctt_expresso",
    "dpd",
    "gls",
    "seur",
    "ups",
    "fedex",
    "dhl",
    "correos_express",
    "mrw",
    "nacex",
    "paack",
    "inpost",
    "vinted_go",
}


@pytest.mark.parametrize(
    ("domain", "expected"),
    [
        ("amazon.es", "amazon.es"),
        ("bounces.amazon.es", "amazon.es"),
        ("marketplace.amazon.co.uk", "amazon.co.uk"),
        ("AMAZON.CO.UK.", "amazon.co.uk"),
        ("mail.loja.com.pt", "loja.com.pt"),
        ("notifications.cttexpress.com", "cttexpress.com"),
        ("a.b.c.example.com.br", "example.com.br"),
        ("example", "example"),
        ("", ""),
    ],
)
def test_organizational_domain(domain: str, expected: str) -> None:
    """The registrable domain respects multi-label public suffixes."""
    assert organizational_domain(domain) == expected


@pytest.mark.parametrize(
    ("domain", "name", "parser"),
    [
        ("amazon.es", "Amazon", "amazon"),
        ("shipment-tracking.amazon.de", "Amazon", "amazon"),
        ("amazon.co.uk", "Amazon", "amazon"),
        ("shop.app", "Shop", "shop"),
        ("email.shopify.com", "Shopify", "shopify"),
        ("leroymerlin.pt", "Leroy Merlin", "leroymerlin"),
        ("mailing.leroymerlin.pt", "Leroy Merlin", "leroymerlin"),
        ("ctt.pt", "CTT", "ctt"),
        ("notifications.cttexpress.com", "CTT Expresso", "ctt_expresso"),
        ("dpd.de", "DPD", "dpd"),
        ("gls-group.eu", "GLS", "gls"),
        ("seur.com", "SEUR", "seur"),
        ("ups.com", "UPS", "ups"),
        ("dhl.de", "DHL", "dhl"),
        ("correosexpress.com", "Correos Express", "correos_express"),
        ("mrw.es", "MRW", "mrw"),
        ("nacex.es", "Nacex", "nacex"),
        ("paack.co", "Paack", "paack"),
        ("inpost.pt", "InPost", "inpost"),
        ("correos.es", "Correos", None),
    ],
)
def test_lookup(domain: str, name: str, parser: str | None) -> None:
    """Domains and their subdomains resolve to the sender and parser hint."""
    info = lookup(domain)
    assert info is not None
    assert info.name == name
    assert info.parser == parser


@pytest.mark.parametrize(
    ("domain", "relays"),
    [
        ("leroymerlin.pt", True),
        ("amazon.es", False),
        ("gls-group.eu", False),
        ("bricolage-exemplo.example", False),
        ("", False),
    ],
)
def test_relays_carrier_mail(domain: str, relays: bool) -> None:
    """Some known shops forward their carriers' notices from their own domain."""
    assert relays_carrier_mail(domain) is relays


def test_lookup_accepts_addresses() -> None:
    """An e-mail address is looked up by its domain."""
    info = lookup("ship-confirm@amazon.es")
    assert info is not None
    assert info.carrier == "amazon"


@pytest.mark.parametrize(
    "domain",
    [
        "",
        "example.com",
        "gmail.com",
        "dhl-tracking.example",
        "amazon.es.example",
        "notamazon.es",
        "myshopify.com",
    ],
)
def test_lookup_unknown(domain: str) -> None:
    """Look-alike and unrelated domains are not known."""
    assert lookup(domain) is None


def test_table_is_consistent() -> None:
    """Keys are organizational domains and hints and carriers are known ids."""
    for key, info in KNOWN_SENDERS.items():
        assert key == info.domain == organizational_domain(key)
        assert info.kind in {"merchant", "carrier", "platform"}
        assert info.parser is None or info.parser in PARSER_HINTS
        assert info.carrier is None or info.carrier in CARRIER_NAMES
    assert {info.parser for info in KNOWN_SENDERS.values()} - {None} == PARSER_HINTS


@pytest.mark.parametrize(
    ("domain", "expected"),
    [
        ("loja-exemplo.example", True),
        ("mail.loja-exemplo.example", True),
        ("shopify.com", True),
        ("shop.app", True),
        ("leroymerlin.pt", True),
        ("ctt.pt", False),
        ("dhl.de", False),
        ("amazon.es", False),
        ("vinted.pt", False),
        ("gmail.com", False),
        ("", False),
    ],
)
def test_is_shop_domain(domain: str, expected: bool) -> None:
    """Shops ship through carriers; carriers, Amazon and free mail aren't shops."""
    assert is_shop_domain(domain) is expected


@pytest.mark.parametrize(
    "domain",
    [
        "gls-portugal.pt",
        "gls-portugal.com",
        "gls-spain.com",
        "comunicaciones.gls-spain.com",
        "mail.gls-spain.es",
        "gls-france.com",
        "gls-netherlands.com",
        "gls.nl",
    ],
)
def test_gls_s_domains_are_gls(domain: str) -> None:
    """The domains GLS's countries list as theirs are GLS's, for its reader
    and its tracking links (#32, #35)."""
    info = lookup(f"noreply.{domain}")
    assert info is not None
    assert (info.kind, info.carrier, info.parser) == ("carrier", "gls", "gls")


@pytest.mark.parametrize(
    "domain",
    ["gls-belgium.com", "gls-spain-com.example", "glsnl.com", "gls.nl.example"],
)
def test_lookalikes_of_gls_aren_t_gls(domain: str) -> None:
    """Unverified or lookalike domains aren't GLS's (#35)."""
    info = lookup(domain)
    assert info is None or info.carrier != "gls"


@pytest.mark.parametrize(
    ("address", "original"),
    [
        (f"notifications_at_paack_co_{RELAY}@icloud.com", "notifications@paack.co"),
        (
            f"store+12345678901_at_t_shopifyemail_com_{RELAY}@icloud.com",
            "store+12345678901@t.shopifyemail.com",
        ),
        # A domain ending in ".at", and "_at_" in the local part.
        (f"noreply_at_post_at_{RELAY}@icloud.com", "noreply@post.at"),
        (
            f"first_at_last_at_loja-exemplo_pt_{RELAY}@privaterelay.appleid.com",
            "first_at_last@loja-exemplo.pt",
        ),
    ],
)
def test_relay_address_gives_the_original_sender(address: str, original: str) -> None:
    """Apple's private relay writes the sender's address in its own: the
    domain's dots as underscores, its hyphens kept, two random groups at the
    end (#55)."""
    assert relayed_sender(address) == original
    assert relayed_sender(f"<{address.upper()}>") == original


@pytest.mark.parametrize(
    "address",
    [
        # A person's own iCloud address: free mail, as before.
        "alex.exemplo@icloud.com",
        f"notifications_at_paack_co_{RELAY}@mail.example",
        # Not Apple's groups, or no domain behind them.
        "notifications_at_paack_co_ab12cd34ef56g_k7m9p2q4@icloud.com",
        f"notifications_at_localhost_{RELAY}@icloud.com",
        # Longer than any address can be: never tried.
        "x" * 300 + f"_at_paack_co_{RELAY}@icloud.com",
        # A "+" only as a Shopify store's own: else a tag on an iCloud
        # user's own address.
        f"ana+notifications_at_paack_co_{RELAY}@icloud.com",
        f"store+abc_at_t_shopifyemail_com_{RELAY}@icloud.com",
        f"store+12345678901_at_paack_co_{RELAY}@icloud.com",
    ],
)
def test_other_addresses_are_no_relay(address: str) -> None:
    """Only Apple's relay addresses name another sender (#55)."""
    assert relayed_sender(address) is None
    assert is_free_mail("icloud.com")
