"""Home Manual (Hausbuch): a plain-language manual of your Home Assistant home."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import (
    DOMAIN,
    PANEL_COMPONENT,
    PANEL_FILENAME,
    PANEL_ICON,
    PANEL_STATIC_URL,
    PANEL_TITLES,
    PANEL_URL_PATH,
)
from .store import ManualStore
from .websocket import async_register as async_register_websocket

FRONTEND_DIR = Path(__file__).parent / "frontend"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Home Manual from a config entry."""
    data = hass.data.setdefault(DOMAIN, {})

    if "store" not in data:
        store = ManualStore(hass)
        await store.async_load()
        data["store"] = store

    if not data.get("static_registered"):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_STATIC_URL, str(FRONTEND_DIR), False)]
        )
        async_register_websocket(hass)
        data["static_registered"] = True

    integration = await async_get_integration(hass, DOMAIN)
    language = (hass.config.language or "en").split("-")[0]
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_COMPONENT,
        sidebar_title=PANEL_TITLES.get(language, PANEL_TITLES["en"]),
        sidebar_icon=PANEL_ICON,
        # The version busts the browser cache after every update.
        module_url=f"{PANEL_STATIC_URL}/{PANEL_FILENAME}?v={integration.version}",
        require_admin=True,
        config={},
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the panel again."""
    frontend.async_remove_panel(hass, PANEL_URL_PATH)
    return True
