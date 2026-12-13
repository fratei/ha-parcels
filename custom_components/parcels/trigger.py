"""Parcels' triggers in the automation editor: "parcels.<key>".

Home Assistant's purpose-specific triggers, open to custom integrations since
2026.7 (ha-triggers-blueprints.md, Part A: contributors' "Triggers and
conditions", core PR #174450; device triggers no longer take new
implementations). Each listens to the engine's news (see :mod:`.news`), so
it fires at the moments Parcels fires its bus events, by the same rules.

Options, all optional: ``person`` (the parcel is theirs, or has no owner, as
the Today card's person filter; a private parcel only its owners'), ``shop``
(a private parcel never matches one), ``carrier``, and, for
``needs_attention``, ``reason``. Parcels aren't entities, so there's no
target.

``trigger`` gets the news's payload: the parcel's ID, status, carrier and
expected days, its shop and tracking number unless it's private, and per
trigger its reason, window or customs request; never item names, PINs or
codes.
"""

from __future__ import annotations

from typing import Any, Final, override

from homeassistant.const import CONF_OPTIONS
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.trigger import (
    Trigger,
    TriggerActionRunner,
    TriggerConfig,
    TriggerNotTriggeredReporter,
)
from homeassistant.helpers.typing import ConfigType
import probatio as p

from .matching import (
    CONF_REASON,
    ParcelFilter,
    filter_options_schema,
    reason_schema,
)
from .news import (
    SIGNAL_NEWS,
    TRIGGER_DELIVERED,
    TRIGGER_DELIVERY_DAY_CHANGED,
    TRIGGER_NEEDS_ATTENTION,
    TRIGGER_OUT_FOR_DELIVERY,
    TRIGGER_PAY_CUSTOMS,
    TRIGGER_READY_FOR_PICKUP,
    News,
)

_SCHEMA: Final = p.Schema(
    {p.Required(CONF_OPTIONS, default=dict): filter_options_schema()}
)
_ATTENTION_SCHEMA: Final = p.Schema(
    {
        p.Required(CONF_OPTIONS, default=dict): filter_options_schema(
            {p.Optional(CONF_REASON): reason_schema()}
        )
    }
)


class _ParcelTrigger(Trigger):
    """A trigger on the engine's news of one kind (``_key``)."""

    _key: str
    _schema: p.Schema = _SCHEMA

    @classmethod
    @override
    async def async_validate_config(
        cls, hass: HomeAssistant, config: ConfigType
    ) -> ConfigType:
        """Validate the options."""
        return cls._schema(config)

    def __init__(self, hass: HomeAssistant, config: TriggerConfig) -> None:
        """Initialise the trigger with its options."""
        super().__init__(hass, config)
        options: dict[str, Any] = config.options or {}
        self._filter = ParcelFilter.from_options(options)
        self._reasons: frozenset[str] = frozenset(options.get(CONF_REASON) or ())

    @override
    async def async_attach_runner(
        self,
        run_action: TriggerActionRunner,
        did_not_trigger: TriggerNotTriggeredReporter | None = None,
    ) -> CALLBACK_TYPE:
        """Run the action for each news of the trigger's kind that matches."""

        @callback
        def _news(news: News) -> None:
            if news.key != self._key or not self._filter.matches(news.parcel):
                return
            if self._reasons and news.reason not in self._reasons:
                return
            run_action(dict(news.payload), news.description)

        return async_dispatcher_connect(self._hass, SIGNAL_NEWS, _news)


class OutForDeliveryTrigger(_ParcelTrigger):
    """A parcel is out for delivery."""

    _key = TRIGGER_OUT_FOR_DELIVERY


class DeliveredTrigger(_ParcelTrigger):
    """A parcel was delivered: once per delivery report."""

    _key = TRIGGER_DELIVERED


class ReadyForPickupTrigger(_ParcelTrigger):
    """A parcel is ready for pickup."""

    _key = TRIGGER_READY_FOR_PICKUP


class DeliveryDayChangedTrigger(_ParcelTrigger):
    """A parcel's expected day or window changed."""

    _key = TRIGGER_DELIVERY_DAY_CHANGED


class NeedsAttentionTrigger(_ParcelTrigger):
    """A parcel newly needs attention, for any reason or the chosen ones."""

    _key = TRIGGER_NEEDS_ATTENTION
    _schema = _ATTENTION_SCHEMA


class PayCustomsTrigger(_ParcelTrigger):
    """A parcel's customs hold started asking for payment."""

    _key = TRIGGER_PAY_CUSTOMS


TRIGGERS: Final[dict[str, type[Trigger]]] = {
    TRIGGER_OUT_FOR_DELIVERY: OutForDeliveryTrigger,
    TRIGGER_DELIVERED: DeliveredTrigger,
    TRIGGER_READY_FOR_PICKUP: ReadyForPickupTrigger,
    TRIGGER_DELIVERY_DAY_CHANGED: DeliveryDayChangedTrigger,
    TRIGGER_NEEDS_ATTENTION: NeedsAttentionTrigger,
    TRIGGER_PAY_CUSTOMS: PayCustomsTrigger,
}


async def async_get_triggers(hass: HomeAssistant) -> dict[str, type[Trigger]]:
    """Return Parcels' triggers."""
    return TRIGGERS
