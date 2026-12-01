"""Persistent data the manual keeps itself: emergency sheet and printouts.

Saved in .storage/home_manual, so it survives restarts and is part of
every Home Assistant backup.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN

STORAGE_VERSION = 1

EMPTY_EMERGENCY: dict[str, Any] = {
    "server_location": "",
    "without_ha": "",
    "contacts": [],
    "notes": "",
}


class ManualStore:
    """Small wrapper around Home Assistant's Store helper."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, DOMAIN)
        self.data: dict[str, Any] = {"emergency": dict(EMPTY_EMERGENCY), "export": {}}

    async def async_load(self) -> None:
        stored = await self._store.async_load()
        if stored:
            self.data["emergency"] = {**EMPTY_EMERGENCY, **stored.get("emergency", {})}
            self.data["export"] = stored.get("export", {})

    async def async_save_emergency(self, emergency: dict[str, Any]) -> None:
        self.data["emergency"] = {**EMPTY_EMERGENCY, **emergency}
        await self._store.async_save(self.data)

    async def async_mark_exported(self, hashes: dict[str, str]) -> str:
        """Remember what the manual looked like when it was last printed."""
        at = dt_util.utcnow().isoformat()
        self.data["export"] = {"at": at, "hashes": hashes}
        await self._store.async_save(self.data)
        return at

    def changed_since_export(self, hashes: dict[str, str]) -> list[str]:
        """Automations and scripts that are new or changed since the printout."""
        known = self.data["export"].get("hashes")
        if not known:
            return []
        return [entity_id for entity_id, value in hashes.items() if known.get(entity_id) != value]
