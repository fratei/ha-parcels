"""Tests for muting Parcels' notifications per shop or carrier."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from custom_components.parcels.buttons import shop_to_mute
from custom_components.parcels.const import CONF_MUTED_CARRIERS, CONF_MUTED_SHOPS
from custom_components.parcels.models import Origin, Parcel, Source
from custom_components.parcels.muting import Muting

NOW = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)


def parcel(
    merchant: str | None, carrier: str | None = None, seller: str | None = None
) -> Parcel:
    """Return a parcel from one e-mail."""
    found = Parcel(id="p1", created=NOW, updated=NOW)
    found.origins["o1"] = Origin(
        id="o1",
        source=Source.PARSER,
        time=NOW,
        merchant=merchant,
        carrier=carrier,
        tracking_number="TEST00000001" if carrier else None,
        seller=seller,
    )
    return found


@pytest.mark.parametrize(
    ("merchant", "carrier", "seller", "muted"),
    [
        ("Amazon", "dpd", None, True),
        ("AMAZON EU SARL", None, None, True),
        ("Zalando", "gls", None, True),
        ("Amazon Fresh", None, None, True),
        ("Amazonas Store", None, None, False),
        ("Zalando", "dpd", None, False),
        ("Amazon", "dpd", "Bambu Lab", True),
        ("Marketplace", None, "Example Seller", True),
        (None, None, None, False),
    ],
)
def test_muted_by_shop_seller_or_carrier(
    merchant: str | None, carrier: str | None, seller: str | None, muted: bool
) -> None:
    """Shop names compare as merchant keys do; a marketplace's seller counts too."""
    muting = Muting.from_options(
        {
            CONF_MUTED_SHOPS: ["Amazon.es", " Example Seller ", ""],
            CONF_MUTED_CARRIERS: ["gls"],
        }
    )
    assert muting.mutes(parcel(merchant, carrier, seller).state) is muted


def test_nothing_muted_by_default() -> None:
    """Without the options, or with damaged ones, nothing is muted."""
    for options in ({}, {CONF_MUTED_SHOPS: 3, CONF_MUTED_CARRIERS: None}):
        assert not Muting.from_options(options).mutes(parcel("Amazon", "dpd").state)


def test_muted_shops_compare_as_the_automation_options_do() -> None:
    """A website with "www." is its shop's; another script's name matches itself."""
    muting = Muting.from_options({CONF_MUTED_SHOPS: ["www.zara.com", "Озон", "."]})
    assert muting.mutes(parcel("Zara").state)
    assert muting.mutes(parcel("Озон".upper()).state)
    assert not muting.mutes(parcel("京东").state)
    assert not muting.mutes(parcel("Amazon").state)


def test_mute_this_shop_offers_a_shop_in_any_script() -> None:
    """The seller, else the merchant, when it names something."""
    assert shop_to_mute(parcel("Marketplace", seller="Озон")) == "Озон"
    assert shop_to_mute(parcel("Zara", seller=".")) == "Zara"
    assert shop_to_mute(parcel("-")) is None
