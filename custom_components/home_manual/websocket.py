"""WebSocket API used by the panel."""

from __future__ import annotations

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
import voluptuous as vol

from .collector import collect
from .const import DOMAIN, WS_TYPE_OVERVIEW
from .store import ManualStore

CONTACT = vol.Schema(
    {
        vol.Optional("name", default=""): vol.All(str, vol.Length(max=100)),
        vol.Optional("role", default=""): vol.All(str, vol.Length(max=100)),
        vol.Optional("phone", default=""): vol.All(str, vol.Length(max=50)),
    }
)
EMERGENCY = vol.Schema(
    {
        vol.Optional("server_location", default=""): vol.All(str, vol.Length(max=500)),
        vol.Optional("without_ha", default=""): vol.All(str, vol.Length(max=3000)),
        vol.Optional("contacts", default=[]): vol.All([CONTACT], vol.Length(max=20)),
        vol.Optional("notes", default=""): vol.All(str, vol.Length(max=3000)),
    }
)


def _store(hass: HomeAssistant) -> ManualStore:
    return hass.data[DOMAIN]["store"]


def _hashes(data: dict[str, Any]) -> dict[str, str]:
    return {
        item["entity_id"]: item["config_hash"] for item in data["automations"] + data["scripts"]
    }


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register all WebSocket commands."""
    websocket_api.async_register_command(hass, ws_overview)
    websocket_api.async_register_command(hass, ws_save_emergency)
    websocket_api.async_register_command(hass, ws_mark_exported)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): WS_TYPE_OVERVIEW})
@callback
def ws_overview(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the current snapshot of the home."""
    data = collect(hass)
    store = _store(hass)
    data["emergency"] = store.data["emergency"]
    data["last_export"] = store.data["export"].get("at")
    data["changed_since_export"] = store.changed_since_export(_hashes(data))
    connection.send_result(msg["id"], data)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/save_emergency", vol.Required("emergency"): EMERGENCY}
)
@websocket_api.async_response
async def ws_save_emergency(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Save the emergency sheet the person filled in."""
    await _store(hass).async_save_emergency(msg["emergency"])
    connection.send_result(msg["id"], _store(hass).data["emergency"])


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/mark_exported"})
@websocket_api.async_response
async def ws_mark_exported(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Remember the current state as "printed" for the change list."""
    at = await _store(hass).async_mark_exported(_hashes(collect(hass)))
    connection.send_result(msg["id"], {"at": at})
