"""WebSocket API used by the panel."""

from __future__ import annotations

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
import voluptuous as vol

from .collector import collect
from .const import WS_TYPE_OVERVIEW


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register all WebSocket commands."""
    websocket_api.async_register_command(hass, ws_overview)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): WS_TYPE_OVERVIEW})
@callback
def ws_overview(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the current snapshot of the home."""
    connection.send_result(msg["id"], collect(hass))
