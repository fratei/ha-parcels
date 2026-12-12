"""Diagnostics: counts, states and errors, never e-mail content or names."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CONF_ADDRESS,
    CONF_DOOR_SENSORS,
    CONF_DOORBELLS,
    CONF_ENTRY_TYPE,
    CONF_EXCLUDED_DEVICES,
    CONF_MUTED_SHOPS,
    CONF_NOBODY_HOME_PERSONS,
    CONF_NOTIFY_PERSONS,
    CONF_OWNER,
    CONF_PACKAGE_CAMERAS,
    CONF_PARCEL_APP_KEY,
    CONF_PARCEL_APP_OWNER,
    CONF_PARCEL_APP_POSTCODE,
    CONF_TEST_DEVICE,
    ENTRY_TYPE_MAILBOX,
)
from .engine import MailboxRuntime, ParcelsEngine
from .feed import feed_count

TO_REDACT = {
    "access_token",
    "refresh_token",
    "id_token",
    "token",
    CONF_ADDRESS,
    CONF_OWNER,
    CONF_NOTIFY_PERSONS,
    CONF_EXCLUDED_DEVICES,
    CONF_MUTED_SHOPS,
    CONF_TEST_DEVICE,
    CONF_PARCEL_APP_KEY,
    CONF_PARCEL_APP_OWNER,
    CONF_PARCEL_APP_POSTCODE,
    CONF_DOORBELLS,
    CONF_DOOR_SENSORS,
    CONF_PACKAGE_CAMERAS,
    CONF_NOBODY_HOME_PERSONS,
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for the hub or a mailbox."""
    result: dict[str, Any] = {
        "entry": {
            "title": "**REDACTED**"
            if entry.data.get(CONF_ENTRY_TYPE) == ENTRY_TYPE_MAILBOX
            else entry.title,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
            "state": entry.state.value,
        }
    }
    runtime = getattr(entry, "runtime_data", None)
    if isinstance(runtime, ParcelsEngine):
        result["engine"] = runtime.diagnostics() if runtime.started else None
        notifier = getattr(runtime, "notifier", None)
        result["notifications"] = notifier.diagnostics() if notifier else None
        reminders = getattr(runtime, "reminders", None)
        result["number_reminders"] = reminders.diagnostics() if reminders else None
        alerts = getattr(runtime, "alerts", None)
        result["attention_alerts"] = alerts.diagnostics() if alerts else None
        notices = getattr(runtime, "notices", None)
        result["notices"] = notices.diagnostics() if notices else None
        buttons = getattr(runtime, "buttons", None)
        result["notification_buttons"] = buttons.diagnostics() if buttons else None
        doorstep = getattr(runtime, "doorstep", None)
        result["doorstep"] = doorstep.diagnostics() if doorstep else None
        deadlines = getattr(runtime, "deadlines", None)
        result["deadline_reminders"] = deadlines.diagnostics() if deadlines else None
        widgets = getattr(runtime, "widgets", None)
        result["widget_reloads"] = widgets.diagnostics() if widgets else None
        tracker = getattr(runtime, "tracker", None)
        result["seventeentrack"] = tracker.diagnostics() if tracker else None
        sync = getattr(runtime, "parcelapp", None)
        result["parcelapp"] = sync.diagnostics() if sync else None
        # How many users have a calendar feed; never their links.
        result["calendar_feeds"] = feed_count(runtime.data) if runtime.started else None
    elif isinstance(runtime, MailboxRuntime):
        coordinator = runtime.coordinator
        result["mailbox"] = {
            "provider": runtime.client.provider,
            "sync": coordinator.diagnostics() if coordinator else None,
        }
    return result
