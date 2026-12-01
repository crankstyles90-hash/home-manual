"""Tests for the plain-language engine.

The configs are modelled on real automations from the reference home,
with names made generic.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

_PATH = Path(__file__).parents[1] / "custom_components" / "home_manual" / "explain.py"
_spec = importlib.util.spec_from_file_location("hm_explain", _PATH)
assert _spec and _spec.loader
explain_mod = importlib.util.module_from_spec(_spec)
sys.modules["hm_explain"] = explain_mod  # dataclasses need the module registered
_spec.loader.exec_module(explain_mod)

NAMES = {
    "cover.kids_shutter": "Rollladen Kinderzimmer",
    "cover.bath": "Rollladen Bad",
    "cover.kitchen": "Rollladen Küche",
    "cover.living": "Rollladen Wohnzimmer",
    "cover.wc": "Rollladen WC",
    "cover.bedroom": "Rollladen Schlafzimmer",
    "switch.cellar_light": "Kellerlicht",
    "binary_sensor.cellar_room": "Keller Raum",
    "binary_sensor.cellar_hall": "Keller Gang",
    "light.stairs": "Treppenhaus",
    "binary_sensor.stairs_presence": "Treppenhaus Präsenz",
    "event.doorbell_detection": "Klingel Erkennung",
    "input_datetime.morning": "Rollläden morgens",
    "sensor.heating_pressure": "Heizungsdruck",
    "notify.mobile_app_phone_2": "Telefon von Alex",
}
AREAS = {
    "cover.kids_shutter": "Kinderzimmer",
    "cover.bath": "Bad",
    "cover.kitchen": "Küche",
    "cover.living": "Wohnzimmer",
    "cover.wc": "WC",
    "cover.bedroom": "Schlafzimmer",
}
STATES = {"input_datetime.morning": "07:00:00"}


def run(config, lang="de", self_id=None):
    lookup = explain_mod.Lookup(
        name=NAMES.get, area=AREAS.get, state=STATES.get, self_entity_id=self_id
    )
    return explain_mod.explain(config, lookup, lang)


def test_webhook_with_stop_or_open() -> None:
    result = run(
        {
            "triggers": [{"trigger": "webhook", "webhook_id": "x", "local_only": True}],
            "actions": [
                {
                    "choose": [
                        {
                            "conditions": [
                                {
                                    "condition": "state",
                                    "entity_id": "cover.kids_shutter",
                                    "state": ["opening"],
                                }
                            ],
                            "sequence": [
                                {
                                    "action": "cover.stop_cover",
                                    "target": {"entity_id": "cover.kids_shutter"},
                                }
                            ],
                        }
                    ],
                    "default": [
                        {
                            "action": "cover.open_cover",
                            "target": {"entity_id": "cover.kids_shutter"},
                        }
                    ],
                }
            ],
        }
    )
    assert result.complete
    rule = result.rules[0]
    assert rule.when == ["auf Knopfdruck oder Befehl von außen (z. B. Taster, Loxone, Shortcut)"]
    assert rule.then == [
        "Wenn Rollladen Kinderzimmer „fährt auf“ ist: Rollladen Kinderzimmer hält an"
        " – sonst: Rollladen Kinderzimmer öffnet sich"
    ]


def test_sunset_offset_groups_many_covers() -> None:
    result = run(
        {
            "triggers": [{"trigger": "sun", "event": "sunset", "offset": "00:15:00"}],
            "actions": [
                {
                    "action": "cover.close_cover",
                    "target": {
                        "entity_id": [
                            "cover.bedroom",
                            "cover.bath",
                            "cover.kitchen",
                            "cover.living",
                            "cover.wc",
                        ]
                    },
                }
            ],
        }
    )
    assert result.complete
    assert result.rules[0].when == ["15 Minuten nach Sonnenuntergang"]
    assert result.rules[0].then == [
        "5 Rollläden/Fenster (Bad, Küche, Schlafzimmer, WC und Wohnzimmer) schließen sich"
    ]


def test_choose_by_trigger_id_becomes_two_rules() -> None:
    sensors = ["binary_sensor.cellar_room", "binary_sensor.cellar_hall"]
    result = run(
        {
            "triggers": [
                {
                    "id": "motion",
                    "trigger": "occupancy.detected",
                    "target": {"entity_id": sensors},
                    "options": {"behavior": "each"},
                },
                {
                    "id": "quiet",
                    "trigger": "occupancy.cleared",
                    "target": {"entity_id": sensors},
                    "options": {"behavior": "all", "for": "00:05:00"},
                },
            ],
            "actions": [
                {
                    "choose": [
                        {
                            "conditions": [{"condition": "trigger", "id": "motion"}],
                            "sequence": [
                                {
                                    "action": "switch.turn_on",
                                    "target": {"entity_id": "switch.cellar_light"},
                                }
                            ],
                        },
                        {
                            "conditions": [{"condition": "trigger", "id": "quiet"}],
                            "sequence": [
                                {
                                    "action": "switch.turn_off",
                                    "target": {"entity_id": "switch.cellar_light"},
                                }
                            ],
                        },
                    ]
                }
            ],
        }
    )
    assert result.complete
    assert [(r.when, r.then) for r in result.rules] == [
        (["wenn Keller Raum und Keller Gang Anwesenheit erkennen"], ["Kellerlicht geht an"]),
        (
            ["wenn Keller Raum und Keller Gang alle keine Anwesenheit mehr melden (für 5 Minuten)"],
            ["Kellerlicht geht aus"],
        ),
    ]


def test_template_condition_is_partial_not_unknown() -> None:
    result = run(
        {
            "triggers": [{"trigger": "state", "entity_id": "event.doorbell_detection"}],
            "conditions": [
                {"condition": "template", "value_template": "{{ states.sun.sun | count > 0 }}"}
            ],
            "actions": [
                {"action": "light.turn_on", "target": {"entity_id": "light.stairs"}},
                {"delay": "00:01:00"},
                {
                    "if": [
                        {
                            "condition": "state",
                            "entity_id": "binary_sensor.stairs_presence",
                            "state": "off",
                        }
                    ],
                    "then": [{"action": "light.turn_off", "target": {"entity_id": "light.stairs"}}],
                    "else": [
                        {
                            "wait_for_trigger": [
                                {"trigger": "state", "entity_id": "binary_sensor.stairs_presence"}
                            ],
                            "timeout": "00:05:00",
                        },
                        {"action": "light.turn_off", "target": {"entity_id": "light.stairs"}},
                    ],
                },
            ],
        }
    )
    assert result.complete
    assert result.partial == ["condition:template"]
    rule = result.rules[0]
    assert rule.when == ["wenn Klingel Erkennung etwas meldet"]
    assert rule.only_if == ["eine selbst geschriebene Bedingung erfüllt ist"]
    assert rule.then == [
        "Treppenhaus geht an",
        "Kurz warten (1 Minute)",
        "Wenn Treppenhaus Präsenz „aus“ ist: Treppenhaus geht aus – sonst: warten, bis sich"
        " etwas ändert (höchstens 5 Minuten); Treppenhaus geht aus",
    ]


def test_time_entity_and_self_turn_off() -> None:
    result = run(
        {
            "triggers": [{"trigger": "time", "at": "input_datetime.morning"}],
            "actions": [
                {"action": "cover.open_cover", "target": {"entity_id": "cover.kids_shutter"}},
                {"action": "automation.turn_off", "target": {"entity_id": "automation.me"}},
            ],
        },
        self_id="automation.me",
    )
    assert result.rules[0].when == ["zur eingestellten Uhrzeit (Rollläden morgens: 07:00)"]
    assert result.rules[0].then == [
        "Rollladen Kinderzimmer öffnet sich",
        "Die Automation schaltet sich danach selbst ab",
    ]


def test_multiple_daily_times_and_kiosk_command() -> None:
    result = run(
        {
            "triggers": [
                {"trigger": "time", "at": "19:00:00"},
                {"trigger": "time", "at": "07:00:00"},
                {"trigger": "homeassistant", "event": "start"},
            ],
            "actions": [
                {
                    "action": "notify.mobile_app_tablet",
                    "data": {"message": "kiosk_set_brightness", "data": {"level": 50}},
                }
            ],
        }
    )
    assert result.complete
    assert result.rules[0].when == [
        "täglich um 07:00 und 19:00 Uhr",
        "beim Start von Home Assistant",
    ]
    assert result.rules[0].then == ["Tablet bekommt einen Steuerbefehl"]


def test_numeric_state_with_duration_and_notification() -> None:
    result = run(
        {
            "triggers": [
                {
                    "trigger": "numeric_state",
                    "entity_id": "sensor.heating_pressure",
                    "below": 1.3,
                    "for": {"minutes": 10},
                    "id": "low",
                }
            ],
            "actions": [
                {
                    "choose": [
                        {
                            "conditions": [{"condition": "trigger", "id": "low"}],
                            "sequence": [
                                {
                                    "action": "notify.mobile_app_phone_2",
                                    "data": {"title": "Druck niedrig", "message": "x"},
                                }
                            ],
                        }
                    ]
                }
            ],
        }
    )
    assert result.complete
    assert result.rules[0].when == ["wenn Heizungsdruck unter 1,3 fällt (für 10 Minuten)"]
    assert result.rules[0].then == ["Eine Nachricht „Druck niedrig“ geht an Telefon von Alex"]


def test_position_and_english() -> None:
    result = run(
        {
            "triggers": [{"trigger": "webhook", "webhook_id": "x"}],
            "actions": [
                {
                    "action": "cover.set_cover_position",
                    "target": {"entity_id": "cover.bedroom"},
                    "data": {"position": 10},
                }
            ],
        },
        lang="en",
    )
    assert result.rules[0].then == ["Rollladen Schlafzimmer moves to 10 %"]


def test_unknown_blocks_are_reported_not_guessed() -> None:
    result = run(
        {
            "triggers": [{"trigger": "persistent_notification"}],
            "actions": [{"action": "robot.dance", "target": {"entity_id": "robot.r2"}}],
        }
    )
    assert not result.complete
    assert result.unknown == ["trigger:persistent_notification"]
    assert "noch nicht erklären" in result.rules[0].when[0]
    # An unknown action is still named factually, never guessed.
    assert result.partial == ["action:robot.dance"]
    assert result.rules[0].then == ["Für R2 wird die Aktion „dance“ ausgeführt"]


def test_script_sequence() -> None:
    result = run(
        {"sequence": [{"action": "light.turn_off", "target": {"entity_id": "light.stairs"}}]}
    )
    assert result.rules[0].when == []
    assert result.rules[0].then == ["Treppenhaus geht aus"]


def test_duration_parsing() -> None:
    seconds = explain_mod._seconds
    assert seconds("00:15:00") == 900
    assert seconds("-00:30:00") == -1800
    assert seconds({"minutes": 2, "seconds": 5}) == 125
    assert seconds(30) == 30
    assert seconds("{{ x }}") is None


def test_template_trigger_shell_counter_and_ha_notification() -> None:
    result = run(
        {
            "triggers": [
                {"trigger": "template", "value_template": "{{ x | length > y }}"},
                {"trigger": "time_pattern", "minutes": "/15"},
            ],
            "actions": [
                {"action": "shell_command.trace"},
                {"action": "counter.increment", "target": {"entity_id": "counter.aborts"}},
                {"action": "persistent_notification.create", "data": {"message": "x"}},
                {
                    "action": "notify.send_message",
                    "target": {"entity_id": "notify.diagnosis_log"},
                    "data": {"message": "{{ now() }}"},
                },
            ],
        }
    )
    assert result.complete
    assert result.partial == ["trigger:template"]
    assert result.rules[0].when == [
        "wenn eine selbst geschriebene Regel zutrifft",
        "regelmäßig in festen Abständen",
    ]
    assert result.rules[0].then == [
        "Ein Befehl wird auf dem Home-Assistant-Server ausgeführt",
        "Aborts zählt eins hoch",
        "Eine Meldung erscheint in Home Assistant",
        "Eine Nachricht geht an Diagnosis log",
    ]


def test_threshold_from_helper_and_plural_sensors() -> None:
    STATES["input_number.limit"] = "38.0"
    NAMES["input_number.limit"] = "Notfallgrenze"
    result = run(
        {
            "triggers": [
                {
                    "trigger": "numeric_state",
                    "entity_id": "sensor.water_temp",
                    "below": "input_number.limit",
                },
                {
                    "trigger": "numeric_state",
                    "entity_id": ["sensor.ping_a", "sensor.ping_b"],
                    "above": 30,
                },
            ],
            "actions": [{"action": "script.measure"}],
        }
    )
    assert result.rules[0].when == [
        "wenn Water temp unter Notfallgrenze (38) fällt",
        "wenn Ping a und Ping b über 30 steigen",
    ]
    assert result.rules[0].then == ["Das Skript Measure startet"]


def test_trigger_condition_inside_choose() -> None:
    result = run(
        {
            "triggers": [{"trigger": "webhook", "webhook_id": "x", "id": "a"}],
            "actions": [
                {"action": "logbook.log", "data": {"message": "x"}},
                {
                    "choose": [
                        {
                            "conditions": [{"condition": "trigger", "id": "a"}],
                            "sequence": [
                                {"action": "light.turn_on", "target": {"entity_id": "light.stairs"}}
                            ],
                        }
                    ]
                },
            ],
        }
    )
    assert result.complete
    assert result.rules[0].then[1] == "Wenn es durch „a“ ausgelöst wurde: Treppenhaus geht an"


def test_consecutive_same_actions_are_merged_and_deduplicated() -> None:
    covers = ["cover.bath", "cover.kitchen", "cover.living", "cover.wc"]
    result = run(
        {
            "triggers": [{"trigger": "webhook", "webhook_id": "x"}],
            "actions": [
                *[{"action": "cover.close_cover", "target": {"entity_id": c}} for c in covers],
                {"action": "notify.mobile_app_tablet", "data": {"message": "kiosk_a"}},
                {"action": "notify.mobile_app_tablet", "data": {"message": "kiosk_b"}},
            ],
        }
    )
    assert result.rules[0].then == [
        "4 Rollläden/Fenster (Bad, Küche, WC und Wohnzimmer) schließen sich",
        "Tablet bekommt einen Steuerbefehl",
    ]


def test_or_of_same_state_is_merged() -> None:
    result = run(
        {
            "triggers": [{"trigger": "webhook", "webhook_id": "x"}],
            "actions": [
                {
                    "choose": [
                        {
                            "conditions": [
                                {
                                    "condition": "or",
                                    "conditions": [
                                        {"condition": "state", "entity_id": e, "state": ["opening"]}
                                        for e in ["cover.bath", "cover.wc"]
                                    ],
                                }
                            ],
                            "sequence": [
                                {
                                    "action": "cover.stop_cover",
                                    "target": {"entity_id": ["cover.bath", "cover.wc"]},
                                }
                            ],
                        }
                    ]
                }
            ],
        }
    )
    assert result.rules[0].then == [
        "Wenn eines von Rollladen Bad und Rollladen WC „fährt auf“ ist:"
        " Rollladen Bad und Rollladen WC halten an"
    ]


def test_templated_targets_and_device_tracker_names() -> None:
    NAMES["device_tracker.phone_of_sam_2"] = "Phone of Sam (2)"
    result = run(
        {
            "sequence": [
                {"condition": "template", "value_template": "{{ x }}"},
                {"action": "cover.stop_cover", "target": {"entity_id": "{{ covers }}"}},
                {"action": "notify.mobile_app_phone_of_sam_2", "data": {"message": "hi"}},
            ]
        }
    )
    assert result.complete
    assert result.rules[0].then == [
        "Nur weiter, wenn eine selbst geschriebene Bedingung erfüllt ist",
        "Die übergebenen Geräte halten an",
        "Eine Nachricht geht an Phone of Sam",
    ]


def test_capitalisation_keeps_brand_names() -> None:
    assert explain_mod._cap("iPad bekommt einen Steuerbefehl") == "iPad bekommt einen Steuerbefehl"
    assert explain_mod._cap("eine Nachricht") == "Eine Nachricht"


def _cond(template: str):
    return run(
        {
            "triggers": [{"trigger": "webhook", "webhook_id": "x"}],
            "conditions": [{"condition": "template", "value_template": template}],
            "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.stairs"}}],
        }
    )


def test_template_is_state_and_numbers() -> None:
    result = _cond(
        "{{ is_state('light.stairs', 'on') and states('sensor.heating_pressure')|float > 1.5 }}"
    )
    assert result.partial == []
    assert result.rules[0].only_if == ["Treppenhaus „an“ ist und Heizungsdruck über 1,5 liegt"]


def test_template_time_weekday_and_guards() -> None:
    result = _cond(
        "{{ trigger.to_state is not none and now().hour >= 22 and now().weekday() < 5 }}"
    )
    assert result.partial == []
    assert result.rules[0].only_if == ["nach 22:00 Uhr und an Werktagen"]


def test_template_only_guards() -> None:
    result = _cond("{{ trigger.to_state is not none and trigger.from_state is not none }}")
    assert result.rules[0].only_if == ["die Daten des Auslösers vollständig sind"]


def test_template_partly_understood_keeps_known_parts() -> None:
    result = _cond(
        "{{ is_state('sun.sun', 'below_horizon') and "
        "(trigger.to_state.attributes.event_type in ['person', 'face']) }}"
    )
    assert result.partial == ["condition:template"]
    assert result.rules[0].only_if == [
        "Sun „unter dem Horizont“ ist und eine weitere selbst geschriebene Bedingung erfüllt ist"
    ]


def test_template_not_understood_stays_honest() -> None:
    result = _cond("{% set x = 1 %}{{ x > 0 }}")
    assert result.partial == ["condition:template"]
    assert result.rules[0].only_if == ["eine selbst geschriebene Bedingung erfüllt ist"]


def test_template_trigger_reads_as_as_soon_as() -> None:
    result = run(
        {
            "triggers": [
                {
                    "trigger": "template",
                    "value_template": "{{ states('sensor.heating_pressure')|float < 1 }}",
                }
            ],
            "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.stairs"}}],
        }
    )
    assert result.rules[0].when == ["sobald Heizungsdruck unter 1 liegt"]


def test_template_negations_read_naturally() -> None:
    result = _cond(
        "{{ trigger.to_state.state not in ['unknown', 'unavailable', ''] "
        "and states('light.stairs') != 'off' }}"
    )
    assert result.partial == []
    assert result.rules[0].only_if == [
        "der neue Zustand nicht „unbekannt oder nicht erreichbar“ ist"
        " und Treppenhaus nicht „aus“ ist"
    ]
