"""Collect everything the manual needs from a running Home Assistant.

The collector only reads. It never changes the configuration.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
from typing import Any

from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry as ar,
    device_registry as dr,
    entity_registry as er,
    floor_registry as fr,
)

from .explain import Lookup, explain
from .references import (
    action_entities,
    most_common,
    referenced_areas,
    referenced_entities,
)


@dataclass(slots=True)
class RunbookItem:
    """One automation or script as the manual sees it."""

    entity_id: str
    name: str
    description: str | None
    enabled: bool
    area_id: str | None
    # "assigned" = the user set an area on the automation itself,
    # "derived" = we took the most common area of what it controls.
    area_source: str | None
    entities: list[str] = field(default_factory=list)
    last_triggered: str | None = None
    explanation: dict[str, Any] = field(default_factory=dict)
    #: Fingerprint of the configuration, to spot changes between printouts.
    config_hash: str = ""


def _entity_area(
    entity_id: str, ent_reg: er.EntityRegistry, dev_reg: dr.DeviceRegistry
) -> str | None:
    entry = ent_reg.async_get(entity_id)
    if entry is None:
        return None
    if entry.area_id:
        return entry.area_id
    if entry.device_id and (device := dev_reg.async_get(entry.device_id)):
        return device.area_id
    return None


def _component_entities(hass: HomeAssistant, domain: str) -> list[Any]:
    component = hass.data.get(domain)
    entities = getattr(component, "entities", None)
    return list(entities) if entities is not None else []


def _lookup(
    hass: HomeAssistant,
    ent_reg: er.EntityRegistry,
    dev_reg: dr.DeviceRegistry,
    area_names: dict[str, str],
    self_entity_id: str,
) -> Lookup:
    def name(entity_id: str) -> str | None:
        if state := hass.states.get(entity_id):
            return state.name
        entry = ent_reg.async_get(entity_id)
        return (entry.name or entry.original_name) if entry else None

    def area(entity_id: str) -> str | None:
        area_id = _entity_area(entity_id, ent_reg, dev_reg)
        return area_names.get(area_id) if area_id else None

    def state(entity_id: str) -> str | None:
        current = hass.states.get(entity_id)
        return current.state if current else None

    def device(device_id: str) -> str | None:
        found = dev_reg.async_get(device_id)
        return (found.name_by_user or found.name) if found else None

    return Lookup(name=name, area=area, state=state, device=device, self_entity_id=self_entity_id)


def _collect_items(
    hass: HomeAssistant,
    domain: str,
    ent_reg: er.EntityRegistry,
    dev_reg: dr.DeviceRegistry,
    area_names: dict[str, str],
) -> list[RunbookItem]:
    items: list[RunbookItem] = []
    language = hass.config.language or "en"
    for entity in _component_entities(hass, domain):
        config: dict[str, Any] = dict(getattr(entity, "raw_config", None) or {})
        entity_id: str = entity.entity_id
        state = hass.states.get(entity_id)
        entities = [e for e in referenced_entities(config) if e != entity_id]

        area_id: str | None = None
        area_source: str | None = None
        if (entry := ent_reg.async_get(entity_id)) and entry.area_id:
            area_id, area_source = entry.area_id, "assigned"
        else:
            # Prefer what the automation acts on; fall back to everything it uses.
            acted_on = [e for e in action_entities(config) if e != entity_id]
            for pool in (acted_on, entities):
                candidates = referenced_areas(config) + [
                    _entity_area(e, ent_reg, dev_reg) for e in pool
                ]
                if derived := most_common(candidates):
                    area_id, area_source = derived, "derived"
                    break

        last = state.attributes.get("last_triggered") if state else None
        items.append(
            RunbookItem(
                entity_id=entity_id,
                name=(state.name if state else None) or config.get("alias") or entity_id,
                description=config.get("description") or None,
                # A script is "off" whenever it is not running, so only
                # automations can be switched off in the user's sense.
                enabled=bool(state)
                and state.state != STATE_UNAVAILABLE
                and (domain != "automation" or state.state != STATE_OFF),
                area_id=area_id,
                area_source=area_source,
                entities=entities,
                last_triggered=last.isoformat() if hasattr(last, "isoformat") else last,
                config_hash=hashlib.sha1(
                    json.dumps(config, sort_keys=True, default=str).encode()
                ).hexdigest()[:12],
                explanation=explain(
                    config,
                    _lookup(hass, ent_reg, dev_reg, area_names, entity_id),
                    language,
                ).as_dict(),
            )
        )
    items.sort(key=lambda item: item.name.casefold())
    return items


# Entities people operate themselves, in the order a room chapter lists them.
CONTROL_DOMAINS = ("light", "cover", "climate", "fan", "switch", "media_player", "lock", "vacuum")


def _controls(
    hass: HomeAssistant, ent_reg: er.EntityRegistry, dev_reg: dr.DeviceRegistry
) -> list[dict[str, Any]]:
    """Visible entities a person can switch or set, with their area."""
    found = []
    for entry in ent_reg.entities.values():
        if entry.domain not in CONTROL_DOMAINS:
            continue
        if (
            entry.disabled_by
            or entry.hidden_by
            or entry.entity_category
            in (
                EntityCategory.CONFIG,
                EntityCategory.DIAGNOSTIC,
            )
        ):
            continue
        state = hass.states.get(entry.entity_id)
        found.append(
            {
                "entity_id": entry.entity_id,
                "domain": entry.domain,
                "name": state.name
                if state
                else (entry.name or entry.original_name or entry.entity_id),
                "area_id": _entity_area(entry.entity_id, ent_reg, dev_reg),
            }
        )
    found.sort(key=lambda c: (CONTROL_DOMAINS.index(c["domain"]), c["name"].casefold()))
    return found


def _scenes(
    hass: HomeAssistant, ent_reg: er.EntityRegistry, dev_reg: dr.DeviceRegistry
) -> list[dict[str, Any]]:
    """Scenes with their area: assigned, or taken from the entities they set."""
    scenes = []
    for state in hass.states.async_all("scene"):
        area_id = _entity_area(state.entity_id, ent_reg, dev_reg)
        source = "assigned" if area_id else None
        if not area_id:
            members = [e for e in state.attributes.get("entity_id", []) if isinstance(e, str)]
            area_id = most_common(_entity_area(e, ent_reg, dev_reg) for e in members)
            source = "derived" if area_id else None
        scenes.append(
            {
                "entity_id": state.entity_id,
                "name": state.name,
                "area_id": area_id,
                "area_source": source,
            }
        )
    scenes.sort(key=lambda s: s["name"].casefold())
    return scenes


def _all_devices(dev_reg: dr.DeviceRegistry) -> list[dr.DeviceEntry]:
    """All device entries; works before and after HA 2026.11 changed the API."""
    items = list(dev_reg.devices)
    if items and isinstance(items[0], str):  # older HA: a mapping of id -> entry
        return [entry for i in items if (entry := dev_reg.async_get(i))]
    return items


def _device_entry_ids(device: dr.DeviceEntry) -> list[str]:
    """Config entry ids of a device (one since HA 2026.11, a set before)."""
    single = getattr(device, "config_entry_id", None)
    if single:
        return [single]
    return list(getattr(device, "config_entries", None) or [])


def _devices(hass: HomeAssistant, dev_reg: dr.DeviceRegistry) -> list[dict[str, Any]]:
    """Physical and virtual devices for the device index."""
    devices = []
    for device in _all_devices(dev_reg):
        if device.disabled_by or device.entry_type == dr.DeviceEntryType.SERVICE:
            continue
        integrations = []
        for entry_id in _device_entry_ids(device):
            if entry := hass.config_entries.async_get_entry(entry_id):
                integrations.append(entry.title or entry.domain)
        devices.append(
            {
                "device_id": device.id,
                "name": device.name_by_user or device.name or "?",
                "manufacturer": device.manufacturer,
                "model": device.model,
                "area_id": device.area_id,
                "integration": ", ".join(dict.fromkeys(integrations)),
            }
        )
    devices.sort(key=lambda d: d["name"].casefold())
    return devices


def collect(hass: HomeAssistant) -> dict[str, Any]:
    """Return a JSON-serialisable snapshot of the home."""
    area_reg = ar.async_get(hass)
    floor_reg = fr.async_get(hass)
    dev_reg = dr.async_get(hass)
    ent_reg = er.async_get(hass)

    floors = sorted(
        (
            {"floor_id": f.floor_id, "name": f.name, "level": f.level}
            for f in floor_reg.async_list_floors()
        ),
        key=lambda f: (f["level"] is None, f["level"] or 0, f["name"]),
    )
    areas = sorted(
        (
            {"area_id": a.id, "name": a.name, "floor_id": a.floor_id}
            for a in area_reg.async_list_areas()
        ),
        key=lambda a: a["name"].casefold(),
    )

    area_names = {a["area_id"]: a["name"] for a in areas}
    automations = _collect_items(hass, "automation", ent_reg, dev_reg, area_names)
    scripts = _collect_items(hass, "script", ent_reg, dev_reg, area_names)

    hints: list[dict[str, str]] = []
    for item in automations:
        if item.area_source != "assigned":
            hints.append({"entity_id": item.entity_id, "kind": "no_area"})
        if not item.description:
            hints.append({"entity_id": item.entity_id, "kind": "no_description"})
        if not item.enabled:
            hints.append({"entity_id": item.entity_id, "kind": "disabled"})
        if not item.explanation.get("complete", True):
            hints.append({"entity_id": item.entity_id, "kind": "not_explained"})

    return {
        "language": hass.config.language,
        "location_name": hass.config.location_name,
        "floors": floors,
        "areas": areas,
        "counts": {
            "areas": len(areas),
            "devices": len(_all_devices(dev_reg)),
            "entities": len(ent_reg.entities),
            "automations": len(automations),
            "scripts": len(scripts),
            "scenes": len(hass.states.async_entity_ids("scene")),
        },
        "automations": [asdict(item) for item in automations],
        "scripts": [asdict(item) for item in scripts],
        "controls": _controls(hass, ent_reg, dev_reg),
        "scenes": _scenes(hass, ent_reg, dev_reg),
        "devices": _devices(hass, dev_reg),
        "hints": hints,
    }
