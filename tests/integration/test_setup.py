"""End-to-end test: set up the integration and query the overview."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry as ar,
    entity_registry as er,
    floor_registry as fr,
)
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.home_manual.const import DOMAIN, PANEL_URL_PATH

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")


async def _setup(hass: HomeAssistant) -> None:
    hass.config.language = "de"
    floor = fr.async_get(hass).async_create("Obergeschoss", level=1)
    area = ar.async_get(hass).async_create("Schlafzimmer", floor_id=floor.floor_id)
    ent_reg = er.async_get(hass)
    cover = ent_reg.async_get_or_create("cover", "demo", "bedroom_cover")
    ent_reg.async_update_entity(cover.entity_id, area_id=area.id)
    hass.states.async_set(cover.entity_id, "closed")

    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {
                    "id": "morning",
                    "alias": "Rollläden morgens öffnen",
                    "description": "Öffnet die Rollläden.",
                    # An event trigger keeps the test free of lingering timers.
                    "triggers": [{"trigger": "event", "event_type": "morning"}],
                    "actions": [
                        {"action": "cover.open_cover", "target": {"entity_id": cover.entity_id}}
                    ],
                },
                {
                    "id": "loose",
                    "alias": "Ohne Raum",
                    "triggers": [{"trigger": "event", "event_type": "test"}],
                    "actions": [],
                },
            ]
        },
    )
    entry = MockConfigEntry(domain=DOMAIN)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_panel_registered(hass: HomeAssistant) -> None:
    await _setup(hass)
    panels = hass.data["frontend_panels"]
    assert PANEL_URL_PATH in panels
    assert panels[PANEL_URL_PATH].sidebar_title == "Hausbuch"


async def test_overview(hass: HomeAssistant, hass_ws_client: Any) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "home_manual/overview"})
    msg = await client.receive_json()
    assert msg["success"], msg
    data = msg["result"]

    assert data["counts"]["automations"] == 2
    assert [f["name"] for f in data["floors"]] == ["Obergeschoss"]

    by_name = {a["name"]: a for a in data["automations"]}
    morning = by_name["Rollläden morgens öffnen"]
    assert morning["area_source"] == "derived"
    assert morning["area_id"] == data["areas"][0]["area_id"]
    assert morning["description"] == "Öffnet die Rollläden."
    assert morning["explanation"]["complete"] is True
    assert morning["explanation"]["rules"][0]["when"] == ["wenn das Ereignis „morning“ eintritt"]
    assert morning["explanation"]["rules"][0]["then"][0].endswith("öffnet sich")

    loose = by_name["Ohne Raum"]
    assert loose["area_id"] is None
    kinds = {(h["entity_id"], h["kind"]) for h in data["hints"]}
    assert (loose["entity_id"], "no_description") in kinds
    assert (loose["entity_id"], "no_area") in kinds


async def test_unload_removes_panel(hass: HomeAssistant) -> None:
    await _setup(hass)
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert PANEL_URL_PATH not in hass.data["frontend_panels"]


async def test_idle_script_counts_as_enabled(hass: HomeAssistant, hass_ws_client: Any) -> None:
    await _setup(hass)
    assert await async_setup_component(
        hass, "script", {"script": {"idle": {"sequence": [{"delay": 0}]}}}
    )
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "home_manual/overview"})
    msg = await client.receive_json()
    script = msg["result"]["scripts"][0]
    assert script["entity_id"] == "script.idle"
    assert script["enabled"] is True


async def test_controls_scenes_and_devices(hass: HomeAssistant, hass_ws_client: Any) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "home_manual/overview"})
    data = (await client.receive_json())["result"]
    controls = {c["entity_id"]: c for c in data["controls"]}
    assert controls["cover.demo_bedroom_cover"]["area_id"] == data["areas"][0]["area_id"]
    assert isinstance(data["scenes"], list)
    assert isinstance(data["devices"], list)
    assert data["emergency"]["contacts"] == []
    assert data["last_export"] is None
    assert data["changed_since_export"] == []


async def test_emergency_sheet_is_saved(hass: HomeAssistant, hass_ws_client: Any) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    sheet = {
        "server_location": "Keller, Netzwerkschrank",
        "without_ha": "Alle Lichtschalter",
        "contacts": [{"name": "Benny", "role": "Elektriker", "phone": "0123"}],
        "notes": "",
    }
    await client.send_json_auto_id({"type": "home_manual/save_emergency", "emergency": sheet})
    assert (await client.receive_json())["success"]
    await client.send_json_auto_id({"type": "home_manual/overview"})
    data = (await client.receive_json())["result"]
    assert data["emergency"] == sheet


async def test_emergency_sheet_rejects_unknown_fields(
    hass: HomeAssistant, hass_ws_client: Any
) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "home_manual/save_emergency", "emergency": {"evil": "x"}}
    )
    assert not (await client.receive_json())["success"]


async def test_changes_since_last_printout(hass: HomeAssistant, hass_ws_client: Any) -> None:
    await _setup(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "home_manual/mark_exported"})
    assert (await client.receive_json())["success"]
    await client.send_json_auto_id({"type": "home_manual/overview"})
    data = (await client.receive_json())["result"]
    assert data["last_export"]
    assert data["changed_since_export"] == []

    # Pretend the automation did not exist at printout time: it is now "new".
    store = hass.data["home_manual"]["store"]
    store.data["export"]["hashes"].pop("automation.ohne_raum")
    await client.send_json_auto_id({"type": "home_manual/overview"})
    data = (await client.receive_json())["result"]
    assert data["changed_since_export"] == ["automation.ohne_raum"]
