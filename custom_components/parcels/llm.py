"""The LLM tool of Parcels: what arrives when, for conversation agents.

An agent using the Assist API can ask what arrives today or tomorrow, or
what's still to come, as the user it talks to may see it on the Parcels
page (see :mod:`.deliveries`). Private parcels are only counted. An agent
may run on a cloud service, so the tool tells what the lock screen and the
sensors do: no tracking numbers, and item names only with the hub option
that shows them on the lock screen (``CONF_ITEM_NAMES``).
"""

from __future__ import annotations

from typing import Final, override

from homeassistant.components.llm import LLMTools
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.llm import (
    LLM_API_ASSIST,
    LLMContext,
    Tool,
    ToolAnnotations,
    ToolInput,
    ToolResult,
)
from homeassistant.util import dt as dt_util
import probatio as p

from .const import CONF_ITEM_NAMES, DOMAIN
from .deliveries import DAY_UPCOMING, DAYS, answer, answer_json
from .engine import get_engine
from .views import async_viewer

ATTR_DAY: Final = "day"


class GetDeliveriesTool(Tool):
    """Tell what arrives today or tomorrow, or every parcel still to come."""

    name = f"{DOMAIN}__get_deliveries"
    title = "Get parcel deliveries"
    description = (
        "Get the user's parcels from Parcels: what arrives today or tomorrow, "
        "what is out for delivery, what was delivered today, what waits for "
        "pickup, and when every parcel still to come is expected. Use it for "
        "questions like 'What arrives today?', 'Is my parcel out for "
        "delivery?', 'What's coming tomorrow?' or 'When does my Zalando order "
        "arrive?'. Expected days come from shops, carriers and trackers; a "
        "parcel without one has none. Private parcels are only counted: "
        "never guess what they are."
    )
    parameters = p.Schema(
        {
            p.Optional(
                ATTR_DAY,
                description=(
                    "today: what arrives, was delivered or waits for pickup "
                    "today; tomorrow: what's expected tomorrow; upcoming: every "
                    "parcel still to come or waiting for pickup"
                ),
                default=DAY_UPCOMING,
            ): p.In(list(DAYS))
        }
    )
    annotations = ToolAnnotations(
        read_only=True, destructive=False, idempotent=True, open_world=False
    )
    integration = DOMAIN

    @override
    async def async_call(
        self, hass: HomeAssistant, tool_input: ToolInput, llm_context: LLMContext
    ) -> ToolResult:
        """Answer for the user the agent talks to."""
        engine = get_engine(hass)
        if engine is None or not engine.started:
            return ToolResult(data={"error": "Parcels isn't loaded."}, error=True)
        try:
            args = self.parameters(tool_input.tool_args)
        except p.Invalid as err:
            return ToolResult(data={"error": str(err)}, error=True)
        context = llm_context.context
        viewer = await async_viewer(hass, context.user_id if context else None)
        day = args.get(ATTR_DAY, DAY_UPCOMING)
        found = answer(
            engine.data.parcels.values(),
            viewer,
            day,
            dt_util.now(),
            data=engine.data,
        )
        items = bool(engine.options.get(CONF_ITEM_NAMES))
        return ToolResult(
            data=answer_json(
                found, items=items, numbers=False, workdays=engine.workdays
            )
        )


@callback
def async_get_tools(
    hass: HomeAssistant, llm_context: LLMContext, api_id: str
) -> LLMTools | None:
    """Return the tool for the Assist API, while the hub is loaded."""
    if api_id != LLM_API_ASSIST:
        return None
    engine = get_engine(hass)
    if engine is None or not engine.started:
        return None
    return LLMTools(tools=[GetDeliveriesTool()])
