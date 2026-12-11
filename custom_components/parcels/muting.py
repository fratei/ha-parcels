"""Muting Parcels' notifications per shop or carrier.

A parcel whose shop or carrier the hub's options mute gets no phone
notifications: no Live Activity, notification, attention alert, heads-up or
number reminder. Its shop is its merchant or, on a marketplace, its seller;
names compare as :func:`.models.merchant_key` does, so "Amazon.es" mutes
"Amazon". The page, the sensors, the calendar and the persistent
notification still show it, return pickups still notify, and so does a
return reminder turned on for the parcel.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .const import CONF_MUTED_CARRIERS, CONF_MUTED_SHOPS
from .models import ParcelState, merchant_key


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, list | tuple | set | frozenset):
        return [item for item in value if isinstance(item, str) and item.strip()]
    return []


@dataclass(frozen=True, slots=True)
class Muting:
    """The shops and carriers whose parcels don't notify."""

    shops: frozenset[str] = frozenset()
    carriers: frozenset[str] = frozenset()

    @classmethod
    def from_options(cls, options: Mapping[str, Any]) -> Muting:
        """Read the hub options."""
        return cls(
            shops=frozenset(
                key
                for name in _strings(options.get(CONF_MUTED_SHOPS))
                if (key := merchant_key(name))
            ),
            carriers=frozenset(
                name.strip() for name in _strings(options.get(CONF_MUTED_CARRIERS))
            ),
        )

    def mutes(self, state: ParcelState) -> bool:
        """Return True when a parcel's shop or carrier is muted."""
        if state.carrier is not None and state.carrier in self.carriers:
            return True
        if not self.shops:
            return False
        return any(
            (key := merchant_key(name)) and key in self.shops
            for name in (state.merchant, state.seller)
        )
