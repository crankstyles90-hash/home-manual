"""Tests for the pure config helpers (no Home Assistant needed)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

# Load references.py directly so the test does not import the
# integration package (which needs Home Assistant).
_PATH = Path(__file__).parents[1] / "custom_components" / "home_manual" / "references.py"
_spec = importlib.util.spec_from_file_location("references", _PATH)
assert _spec and _spec.loader
references = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(references)

# Real automation from the reference home, shortened.
MORNING_COVERS = {
    "alias": "Rollläden - morgens öffnen",
    "triggers": [{"trigger": "time", "at": "input_datetime.rollladen_morgens_offnen"}],
    "conditions": [],
    "actions": [
        {
            "action": "cover.open_cover",
            "target": {
                "entity_id": [
                    "cover.schlafzimmer_automatikbeschattung",
                    "cover.rollladen_kinderzimmer_lokal",
                ]
            },
        },
        {
            "action": "automation.turn_off",
            "target": {"entity_id": "automation.rollladen_morgens_offnen"},
        },
    ],
}


def test_referenced_entities_keeps_order_and_sources() -> None:
    assert references.referenced_entities(MORNING_COVERS) == [
        "input_datetime.rollladen_morgens_offnen",
        "cover.schlafzimmer_automatikbeschattung",
        "cover.rollladen_kinderzimmer_lokal",
        "automation.rollladen_morgens_offnen",
    ]


def test_plain_times_and_templates_are_not_entities() -> None:
    config = {
        "triggers": [
            {"trigger": "time", "at": "07:00:00"},
            {"trigger": "state", "entity_id": "binary_sensor.door"},
        ],
        "conditions": [{"condition": "time", "after": "22:00", "before": "06:00"}],
        "actions": [{"action": "light.turn_on", "target": {"entity_id": "{{ target }}"}}],
    }
    assert references.referenced_entities(config) == ["binary_sensor.door"]


def test_duplicates_removed() -> None:
    config = {
        "triggers": [{"trigger": "state", "entity_id": ["light.a", "light.a"]}],
        "actions": [{"action": "light.turn_off", "target": {"entity_id": "light.a"}}],
    }
    assert references.referenced_entities(config) == ["light.a"]


def test_empty_config() -> None:
    assert references.referenced_entities(None) == []
    assert references.referenced_entities({}) == []


def test_referenced_areas() -> None:
    config = {"actions": [{"action": "light.turn_on", "target": {"area_id": ["kueche", "flur"]}}]}
    assert references.referenced_areas(config) == ["kueche", "flur"]


def test_most_common() -> None:
    assert references.most_common(["wohnzimmer", None, "kueche", "wohnzimmer"]) == "wohnzimmer"
    assert references.most_common(["bad", "wc"]) == "bad"
    assert references.most_common([None, ""]) is None


def test_action_entities_ignore_triggers() -> None:
    config = {
        "triggers": [{"trigger": "state", "entity_id": "event.doorbell_person"}],
        "conditions": [{"condition": "state", "entity_id": "sun.sun", "state": "below_horizon"}],
        "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.stairs"}}],
    }
    assert references.action_entities(config) == ["light.stairs"]


def test_action_entities_for_scripts() -> None:
    config = {"sequence": [{"action": "cover.close_cover", "entity_id": "cover.bath"}]}
    assert references.action_entities(config) == ["cover.bath"]
