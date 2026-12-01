"""Collect everything the manual needs from a running Home Assistant.

The collector only reads. It never changes the configuration.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from homeassistant.const import STATE_OFF, STATE_UNAVAILABLE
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

    return Lookup(name=name, area=area, state=state, self_entity_id=self_entity_id)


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
                explanation=explain(
                    config,
                    _lookup(hass, ent_reg, dev_reg, area_names, entity_id),
                    language,
                ).as_dict(),
            )
        )
    items.sort(key=lambda item: item.name.casefold())
    return items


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
            "devices": len(dev_reg.devices),
            "entities": len(ent_reg.entities),
            "automations": len(automations),
            "scripts": len(scripts),
            "scenes": len(hass.states.async_entity_ids("scene")),
        },
        "automations": [asdict(item) for item in automations],
        "scripts": [asdict(item) for item in scripts],
        "hints": hints,
    }
