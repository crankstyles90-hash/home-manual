"""Constants for Home Manual."""

from __future__ import annotations

DOMAIN = "home_manual"

PANEL_URL_PATH = "home-manual"
PANEL_COMPONENT = "home-manual-panel"
PANEL_ICON = "mdi:book-open-page-variant"
PANEL_STATIC_URL = "/home_manual_static"
PANEL_FILENAME = "home-manual-panel.js"

# Sidebar title per Home Assistant language. Everything else falls back to English.
PANEL_TITLES = {
    "de": "Hausbuch",
    "en": "Home Manual",
}

WS_TYPE_OVERVIEW = f"{DOMAIN}/overview"
