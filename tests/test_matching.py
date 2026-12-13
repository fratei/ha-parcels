"""Tests for the shops a trigger's or a condition's options are about."""

from __future__ import annotations

from datetime import UTC, datetime

import probatio as p
import pytest

from custom_components.parcels.matching import ParcelFilter, filter_options_schema
from custom_components.parcels.models import Origin, Parcel, Source

NOW = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)


def parcel(merchant: str | None, *, private: bool = False) -> Parcel:
    """Return a parcel from one e-mail."""
    found = Parcel(id="p1", created=NOW, updated=NOW, private=private)
    found.origins["o1"] = Origin(
        id="o1", source=Source.PARSER, time=NOW, merchant=merchant
    )
    return found


@pytest.mark.parametrize(
    ("shop", "merchant", "matched"),
    [
        ("www.amazon.es", "Amazon", True),
        ("https://www.amazon.es/gp/css", "AMAZON EU SARL", True),
        ("www.lojaexemplo.pt", "Loja Exemplo", True),
        ("Loja Exemplo", "www.lojaexemplo.pt", True),
        ("Озон", "Озон".upper(), True),
        ("京东", "京东", True),
        ("Ελληνικά", "ΕΛΛΗΝΙΚΆ", True),
        ("Zara", "Zara Ελλάδα", True),
        ("京东", "Озон", False),
        ("Озон", "Zara", False),
        ("Ελληνικά", None, False),
    ],
)
def test_a_shop_is_its_name_or_website_in_any_script(
    shop: str, merchant: str | None, matched: bool
) -> None:
    """A website with "www." is its shop's, and a name in another script
    matches itself, whatever the case or accents, not every parcel.
    """
    filter_options_schema()({"shop": [shop]})
    assert ParcelFilter.from_options({"shop": [shop]}).matches(parcel(merchant)) is (
        matched
    )


@pytest.mark.parametrize(
    "shop", [".", "-", "!!", "...", "www.", "www", "https://", "http://www.", "https"]
)
def test_a_shop_that_names_nothing_is_refused_and_matches_no_parcel(
    shop: str,
) -> None:
    """Options keep it out; kept from before, it matches no parcel, not all."""
    with pytest.raises(p.Invalid):
        filter_options_schema()({"shop": ["Zara", shop]})
    chosen = ParcelFilter.from_options({"shop": [shop]})
    assert not chosen.matches(parcel("Zara"))
    assert not chosen.matches(parcel(None))


@pytest.mark.parametrize(
    "shops",
    [["Zara"], ["www.zara.com"], ["Озон"], ["Zara Ελλάδα"], ["."], ["-", "Zara"]],
)
def test_a_private_parcel_never_matches_a_shop(shops: list[str]) -> None:
    """Whatever the shop, as no one but its owners may know a private parcel's."""
    chosen = ParcelFilter.from_options({"shop": shops})
    for merchant in ("Zara", "Озон", "Zara Ελλάδα", None):
        assert not chosen.matches(parcel(merchant, private=True))
