"""Which parcels a trigger or a condition of Parcels is about (its options).

``person``: the parcel is one of theirs or has no owner, as the Today card's
person filter does; a private parcel matches only its owners. ``shop``: its
shop, by name, whatever the case or accents, or its shop's website
("amazon.es" or "www.amazon.es" for Amazon), as muting compares shops (see
:func:`.models.shop_key`): its merchant, or on a marketplace its seller; a
private parcel never matches a shop, as no one but its owners may know it,
and a shop needs a name, not only "https://", "www" or punctuation.
``carrier``: its carrier. Each takes several values, any of which matches;
none means any parcel.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from homeassistant.helpers import config_validation as cv
import probatio as p

from .const import CARRIER_NAMES
from .models import Parcel, shop_key, shop_keys
from .news import ATTENTION_REASONS

CONF_PERSON: Final = "person"
CONF_SHOP: Final = "shop"
CONF_CARRIER: Final = "carrier"
CONF_REASON: Final = "reason"

MAX_VALUES: Final = 50
MAX_SHOP: Final = 100


def _named(value: str) -> str:
    """Accept a shop that names something: ".", "-" or "https://" is no shop."""
    if not shop_key(value):
        raise p.Invalid("a shop needs a name")
    return value


def filter_options_schema(extra: Mapping[Any, Any] | None = None) -> p.Schema:
    """Return the schema of the options: person, shop, carrier, and ``extra``."""
    return p.Schema(
        {
            p.Optional(CONF_PERSON): p.All(
                cv.ensure_list, [cv.entity_domain("person")], p.Length(max=MAX_VALUES)
            ),
            p.Optional(CONF_SHOP): p.All(
                cv.ensure_list,
                [p.All(cv.string, p.Strip, p.Length(min=1, max=MAX_SHOP), _named)],
                p.Length(max=MAX_VALUES),
            ),
            p.Optional(CONF_CARRIER): p.All(
                cv.ensure_list,
                [p.All(cv.string, p.Lower, p.In(list(CARRIER_NAMES)))],
                p.Length(max=MAX_VALUES),
            ),
            **(extra or {}),
        }
    )


def reason_schema() -> Any:
    """Return the schema of the reasons a parcel needs attention."""
    return p.All(
        cv.ensure_list,
        [p.All(cv.string, p.In(list(ATTENTION_REASONS)))],
        p.Length(max=len(ATTENTION_REASONS)),
    )


@dataclass(frozen=True, slots=True)
class ParcelFilter:
    """The parcels a trigger's or a condition's options are about."""

    persons: frozenset[str] = frozenset()
    shops: frozenset[str] = frozenset()
    carriers: frozenset[str] = frozenset()

    @classmethod
    def from_options(cls, options: Mapping[str, Any]) -> ParcelFilter:
        """Return the filter of validated options."""
        return cls(
            persons=frozenset(options.get(CONF_PERSON) or ()),
            # A shop that names nothing stays, and matches no parcel.
            shops=frozenset(shop_key(shop) for shop in options.get(CONF_SHOP) or ()),
            carriers=frozenset(options.get(CONF_CARRIER) or ()),
        )

    def matches(self, parcel: Parcel) -> bool:
        """Return True when the options are about a parcel."""
        state = parcel.state
        if self.persons:
            # Its owners and who it's for; of a private parcel, its owners.
            people = parcel.people
            if (parcel.private or people) and self.persons.isdisjoint(people):
                return False
        if self.shops and (
            parcel.private
            or self.shops.isdisjoint(shop_keys(state.merchant, state.seller))
        ):
            return False
        return not self.carriers or state.carrier in self.carriers
