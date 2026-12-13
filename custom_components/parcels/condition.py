"""Parcels' conditions in the automation editor: "parcels.<key>".

Home Assistant's purpose-specific conditions, open to custom integrations
since 2026.7 (ha-triggers-blueprints.md, Part A). Each is true when any
parcel it's about holds, among the parcels that aren't archived:

- ``expected_today``: the parcel counts today as the "Arriving today"
  sensor counts it;
- ``waiting_for_pickup``: it waits at a pickup point, from the day it can
  be collected;
- ``customs_to_pay``: customs hold it until something is paid.

Their options are the triggers' (see :mod:`.matching`). Without the hub
loaded, none holds.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Final, Unpack, override

from homeassistant.const import CONF_OPTIONS
from homeassistant.core import HomeAssistant
from homeassistant.helpers.condition import (
    Condition,
    ConditionCheckParams,
    ConditionConfig,
)
from homeassistant.helpers.typing import ConfigType
import probatio as p

from . import summary
from .customs import asks_payment
from .engine import get_engine
from .matching import ParcelFilter, filter_options_schema
from .models import ParcelState, one_day
from .pickups import collectable

CONDITION_EXPECTED_TODAY: Final = "expected_today"
CONDITION_WAITING_FOR_PICKUP: Final = "waiting_for_pickup"
CONDITION_CUSTOMS_TO_PAY: Final = "customs_to_pay"

_SCHEMA: Final = p.Schema(
    {p.Required(CONF_OPTIONS, default=dict): filter_options_schema()}
)


class _ParcelCondition(Condition):
    """True when any parcel the options are about holds ``_holds``."""

    _holds: Callable[[ParcelState, date], bool]

    @classmethod
    @override
    async def async_validate_config(
        cls, hass: HomeAssistant, config: ConfigType
    ) -> ConfigType:
        """Validate the options."""
        return _SCHEMA(config)

    def __init__(self, hass: HomeAssistant, config: ConditionConfig) -> None:
        """Initialise the condition with its options."""
        super().__init__(hass, config)
        self._filter = ParcelFilter.from_options(config.options or {})

    @override
    def _async_check(self, **kwargs: Unpack[ConditionCheckParams]) -> bool:
        """Return True when a parcel it's about holds."""
        engine = get_engine(self._hass)
        if engine is None or not engine.started:
            return False
        today = summary.today()
        with one_day():
            return any(
                self._holds(parcel.state, today) and self._filter.matches(parcel)
                for parcel in engine.visible_parcels()
            )


def _expected_today(state: ParcelState, today: date) -> bool:
    return summary.arriving_today(state, today)


def _waiting_for_pickup(state: ParcelState, today: date) -> bool:
    # As the Ready for pickup sensor counts it, once it can be collected: a
    # missed delivery's notice may say only from tomorrow.
    return collectable(state, today)


def _customs_to_pay(state: ParcelState, today: date) -> bool:
    return asks_payment(state)


class ExpectedTodayCondition(_ParcelCondition):
    """A parcel counts today, as the "Arriving today" sensor counts it."""

    _holds = staticmethod(_expected_today)


class WaitingForPickupCondition(_ParcelCondition):
    """A parcel waits at a pickup point, from the day it can be collected."""

    _holds = staticmethod(_waiting_for_pickup)


class CustomsToPayCondition(_ParcelCondition):
    """Customs hold a parcel until something is paid."""

    _holds = staticmethod(_customs_to_pay)


CONDITIONS: Final[dict[str, type[Condition]]] = {
    CONDITION_EXPECTED_TODAY: ExpectedTodayCondition,
    CONDITION_WAITING_FOR_PICKUP: WaitingForPickupCondition,
    CONDITION_CUSTOMS_TO_PAY: CustomsToPayCondition,
}


async def async_get_conditions(hass: HomeAssistant) -> dict[str, type[Condition]]:
    """Return Parcels' conditions."""
    return CONDITIONS
