"""Plain-language engine: turns automation configs into sentences.

Pure Python, no Home Assistant imports. Everything the engine needs to
know about the home (names, areas, states) comes in through a Lookup,
so the engine can be tested with plain dictionaries.

Principle: never guess. A building block the engine does not know is
reported honestly and counted in ``unknown``; it is never invented.
"""

from __future__ import annotations

from collections.abc import Callable
import contextlib
from dataclasses import asdict, dataclass, field
import re
from typing import Any

try:
    from .template import TemplateReader
except ImportError:  # loaded as a single file (tests, corpus tools)
    import importlib.util
    from pathlib import Path

    _spec = importlib.util.spec_from_file_location(
        "hm_template", Path(__file__).with_name("template.py")
    )
    assert _spec and _spec.loader
    _template = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_template)
    TemplateReader = _template.TemplateReader

# ---------------------------------------------------------------------------
# Lookup: what the engine may ask about the home
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class Lookup:
    """Callbacks into the home. All of them may return None."""

    name: Callable[[str], str | None] = lambda entity_id: None
    area: Callable[[str], str | None] = lambda entity_id: None
    state: Callable[[str], str | None] = lambda entity_id: None
    device: Callable[[str], str | None] = lambda device_id: None
    self_entity_id: str | None = None


# ---------------------------------------------------------------------------
# Wording per language
# ---------------------------------------------------------------------------

T: dict[str, dict[str, str]] = {
    "de": {
        "and": "und",
        "or": "oder",
        "daily_at": "täglich um {times} Uhr",
        "time_entity": "zur eingestellten Uhrzeit ({name}{value})",
        "sunset": "Sonnenuntergang",
        "sunrise": "Sonnenaufgang",
        "sun_at": "bei {event}",
        "sun_after": "{dur} nach {event}",
        "sun_before": "{dur} vor {event}",
        "ha_start": "beim Start von Home Assistant",
        "ha_stop": "beim Beenden von Home Assistant",
        "webhook": "auf Knopfdruck oder Befehl von außen (z. B. Taster, Loxone, Shortcut)",
        "event_entity": "wenn {name} etwas meldet",
        "state_to": "wenn {name} auf „{state}“ wechselt|wenn {name} auf „{state}“ wechseln",
        "state_from_to": "wenn {name} von „{from_}“ auf „{state}“ wechselt|wenn {name} von „{from_}“ auf „{state}“ wechseln",
        "state_any": "wenn sich {name} ändert|wenn sich {name} ändern",
        "num_below": "wenn {name} unter {value} fällt|wenn {name} unter {value} fallen",
        "num_above": "wenn {name} über {value} steigt|wenn {name} über {value} steigen",
        "num_between": "wenn {name} zwischen {low} und {high} liegt|wenn {name} zwischen {low} und {high} liegen",
        "for": "{phrase} (für {dur})",
        "occupancy_detected": "wenn {names} Anwesenheit erkennt|wenn {names} Anwesenheit erkennen",
        "occupancy_cleared": "wenn {names} keine Anwesenheit mehr meldet|wenn {names} keine Anwesenheit mehr melden",
        "occupancy_cleared_all": "wenn {names} alle keine Anwesenheit mehr melden",
        "event": "wenn das Ereignis „{event}“ eintritt",
        "time_pattern": "regelmäßig in festen Abständen",
        "zone_enter": "wenn {name} {zone} betritt",
        "zone_leave": "wenn {name} {zone} verlässt",
        "trigger_unknown": "durch einen Auslöser, den das Hausbuch noch nicht erklären kann ({kind})",
        "trigger_template": "wenn eine selbst geschriebene Regel zutrifft",
        # conditions
        "cond_state": "{name} „{state}“ ist|{name} „{state}“ sind",
        "cond_state_any": "eines von {name} „{state}“ ist",
        "tpl_trigger": "sobald {cond}",
        "tpl_guard": "die Daten des Auslösers vollständig sind",
        "tpl_more": "eine weitere selbst geschriebene Bedingung erfüllt ist",
        "tpl_changed": "sich der Zustand wirklich geändert hat",
        "tpl_wait_ok": "das Warten erfolgreich war",
        "tpl_wait_timeout": "die Wartezeit ohne Ereignis abgelaufen ist",
        "tpl_repeat": "es der {n}. Durchlauf ist",
        "tpl_event_type": "das Ereignis „{event}“ war",
        "tpl_same": "{a} und {b} denselben Zustand haben",
        "tpl_trigger_is": "das auslösende Gerät „{state}“ ist",
        "tpl_always": "immer",
        "tpl_attr": "{attr} von {name} „{value}“ ist",
        "tpl_attr_of": "{attr} von {name}",
        "tpl_has_value": "{name} einen gültigen Wert hat",
        "tpl_eq": "{name} gleich {value} ist",
        "tpl_ne": "{name} nicht {value} ist",
        "tpl_gt": "{name} über {value} liegt",
        "tpl_ge": "{name} mindestens {value} ist",
        "tpl_lt": "{name} unter {value} liegt",
        "tpl_le": "{name} höchstens {value} ist",
        "tpl_hour": "es gerade {hour} Uhr ist",
        "tpl_trigger_entity": "es durch {name} ausgelöst wurde",
        "tpl_new_state": "der neue Zustand „{state}“ ist",
        "tpl_old_state": "der vorherige Zustand „{state}“ war",
        "tpl_new_state_not": "der neue Zustand nicht „{state}“ ist",
        "tpl_old_state_not": "der vorherige Zustand nicht „{state}“ war",
        "cond_state_not": "{name} nicht „{state}“ ist",
        "workdays": "an Werktagen",
        "weekend": "am Wochenende",
        "mqtt": "wenn eine MQTT-Nachricht zu „{topic}“ ankommt",
        "device_trigger": "wenn {device} „{what}“ meldet",
        "a_device": "ein Gerät",
        "tag": "wenn ein NFC-Tag gescannt wird",
        "calendar_start": "wenn ein Termin in {name} beginnt",
        "calendar_end": "wenn ein Termin in {name} endet",
        "conversation": "wenn jemand zum Sprachassistenten „{sentence}“ sagt",
        "generic_trigger": "wenn {names} „{what}“ meldet",
        "fire_event": "das Ereignis „{event}“ wird ausgelöst",
        "template_service": "eine per Vorlage gewählte Aktion wird ausgeführt",
        "device_action": "{device}: „{what}“",
        "mqtt_publish": "eine MQTT-Nachricht wird an „{topic}“ gesendet",
        "press": "{names} wird gedrückt|{names} werden gedrückt",
        "timer_start": "{names} startet|{names} starten",
        "timer_cancel": "{names} wird abgebrochen|{names} werden abgebrochen",
        "timer_pause": "{names} wird angehalten|{names} werden angehalten",
        "fan_percent": "{names} läuft mit {value} %|{names} laufen mit {value} %",
        "repairs_create": "ein Hinweis unter „Reparaturen“ wird angelegt",
        "repairs_remove": "ein Hinweis unter „Reparaturen“ wird entfernt",
        "vacuum_start": "{names} beginnt zu saugen|{names} beginnen zu saugen",
        "vacuum_dock": "{names} fährt zur Ladestation|{names} fahren zur Ladestation",
        "vacuum_stop": "{names} hält an|{names} halten an",
        "arm_away": "{names} wird scharf geschaltet (abwesend)|{names} werden scharf geschaltet (abwesend)",
        "arm_home": "{names} wird scharf geschaltet (zu Hause)|{names} werden scharf geschaltet (zu Hause)",
        "arm_night": "{names} wird scharf geschaltet (Nacht)|{names} werden scharf geschaltet (Nacht)",
        "disarm": "{names} wird unscharf geschaltet|{names} werden unscharf geschaltet",
        "preset": "{names} wechselt in den Modus „{value}“|{names} wechseln in den Modus „{value}“",
        "update_entity": "{names} wird aktualisiert|{names} werden aktualisiert",
        "dismiss": "eine Meldung in Home Assistant wird entfernt",
        "increment": "{names} zählt eins hoch|{names} zählen eins hoch",
        "decrement": "{names} zählt eins herunter|{names} zählen eins herunter",
        "snapshot": "ein Foto von {names} wird gespeichert",
        "chosen": "die übergebenen Geräte",
        "service_generic": "die Aktion „{verb}“ von {domain} wird ausgeführt",
        "service_generic_target": "für {names} wird die Aktion „{verb}“ ausgeführt",
        "only_continue": "nur weiter, wenn {cond}",
        "delay_short": "kurz warten",
        "cond_time_between": "zwischen {after} und {before} Uhr",
        "cond_time_after": "nach {after} Uhr",
        "cond_time_before": "vor {before} Uhr",
        "cond_weekday": "{days}",
        "cond_sun_after": "nach {event}",
        "cond_sun_before": "vor {event}",
        "cond_num_below": "{name} unter {value} liegt",
        "cond_trigger": "es durch „{ids}“ ausgelöst wurde",
        "cond_num_above": "{name} über {value} liegt",
        "cond_template": "eine selbst geschriebene Bedingung erfüllt ist",
        "cond_unknown": "eine Bedingung, die das Hausbuch noch nicht erklären kann ({kind})",
        "cond_not": "nicht: {inner}",
        "cond_zone": "{name} in {zone} ist",
        # actions: {names} is subject; sg/pl variants separated by |
        "on": "{names} geht an|{names} gehen an",
        "off": "{names} geht aus|{names} gehen aus",
        "toggle": "{names} wird umgeschaltet|{names} werden umgeschaltet",
        "open": "{names} öffnet sich|{names} öffnen sich",
        "close": "{names} schließt sich|{names} schließen sich",
        "stop": "{names} hält an|{names} halten an",
        "position": "{names} fährt auf {value} %|{names} fahren auf {value} %",
        "brightness": "{names} geht mit {value} % Helligkeit an|{names} gehen mit {value} % Helligkeit an",
        "temperature": "{names} wird auf {value} °C gestellt|{names} werden auf {value} °C gestellt",
        "set_value": "{names} wird auf {value} gesetzt|{names} werden auf {value} gesetzt",
        "lock": "{names} wird abgeschlossen|{names} werden abgeschlossen",
        "unlock": "{names} wird aufgeschlossen|{names} werden aufgeschlossen",
        "scene": "die Szene {names} wird aktiviert|die Szenen {names} werden aktiviert",
        "script": "das Skript {names} startet|die Skripte {names} starten",
        "self_off": "die Automation schaltet sich danach selbst ab",
        "automation_on": "{names} wird eingeschaltet|{names} werden eingeschaltet",
        "automation_off": "{names} wird ausgeschaltet|{names} werden ausgeschaltet",
        "automation_trigger": "{names} wird ausgelöst|{names} werden ausgelöst",
        "media": "{names} wird gesteuert|{names} werden gesteuert",
        "notify": "eine Nachricht geht an {target}",
        "notify_titled": "eine Nachricht „{title}“ geht an {target}",
        "notify_command": "{target} bekommt einen Steuerbefehl",
        "notify_all": "alle Geräte",
        "tts": "eine Ansage wird abgespielt",
        "logbook": "ein Eintrag wird ins Logbuch geschrieben",
        "shell": "ein Befehl wird auf dem Home-Assistant-Server ausgeführt",
        "counter_up": "{names} zählt eins hoch|{names} zählen eins hoch",
        "counter_reset": "{names} wird zurückgesetzt|{names} werden zurückgesetzt",
        "ha_notification": "eine Meldung erscheint in Home Assistant",
        "reload": "eine Integration wird neu geladen",
        "delay": "kurz warten ({dur})",
        "wait": "warten, bis sich etwas ändert{timeout}",
        "wait_timeout": " (höchstens {dur})",
        "if": "wenn {cond}: {then}",
        "else": "sonst: {otherwise}",
        "stop_run": "der Ablauf endet",
        "repeat": "Folgendes wiederholt sich: {inner}",
        "parallel": "gleichzeitig: {inner}",
        "action_unknown": "ein Schritt, den das Hausbuch noch nicht erklären kann ({kind})",
        "and_more": "{shown} und {rest} weitere",
        "group": "{count} {what} ({areas})",
        "group_noarea": "{count} {what}",
        # nouns for groups
        "n_cover": "Rollläden/Fenster",
        "n_light": "Lichter",
        "n_switch": "Schalter",
        "n_climate": "Thermostate",
        "n_media_player": "Mediaplayer",
        "n_default": "Geräte",
        # durations
        "sec": "{n} Sekunde|{n} Sekunden",
        "min": "{n} Minute|{n} Minuten",
        "hour": "{n} Stunde|{n} Stunden",
        "short": "ganz kurz",
        # weekdays
        "mon": "montags",
        "tue": "dienstags",
        "wed": "mittwochs",
        "thu": "donnerstags",
        "fri": "freitags",
        "sat": "samstags",
        "sun": "sonntags",
        # states
        "s_on": "an",
        "s_off": "aus",
        "s_open": "offen",
        "s_closed": "geschlossen",
        "s_opening": "fährt auf",
        "s_closing": "fährt zu",
        "s_home": "zu Hause",
        "s_not_home": "unterwegs",
        "s_below_horizon": "unter dem Horizont",
        "s_above_horizon": "über dem Horizont",
        "s_locked": "abgeschlossen",
        "s_unlocked": "aufgeschlossen",
        "s_playing": "spielt",
        "s_idle": "untätig",
        "s_unavailable": "nicht erreichbar",
        "s_armed_away": "scharf (abwesend)",
        "s_disarmed": "unscharf",
        "s_armed_home": "scharf (zu Hause)",
        "s_armed_night": "scharf (Nacht)",
        "s_triggered": "ausgelöst",
        "s_pending": "wartend",
        "s_unknown": "unbekannt",
        "s_paused": "pausiert",
        "s_buffering": "lädt",
        "s_standby": "Standby",
        "s_docked": "an der Ladestation",
        "s_cleaning": "saugt",
        "s_returning": "fährt zurück",
        "s_heat": "Heizen",
        "s_cool": "Kühlen",
        "s_auto": "Automatik",
        "s_heat_cool": "Heizen/Kühlen",
        "s_dry": "Entfeuchten",
        "s_fan_only": "nur Lüfter",
        "s_jammed": "blockiert",
        "s_active": "aktiv",
        "s_problem": "Problem",
        "source": "{names} wechselt auf die Quelle „{value}“|{names} wechseln auf die Quelle „{value}“",
        "volume": "{names} wird auf Lautstärke {value} gestellt|{names} werden auf Lautstärke {value} gestellt",
        "play_media": "auf {names} wird etwas abgespielt",
        "media_pause": "{names} pausiert|{names} pausieren",
        "media_play": "{names} spielt weiter|{names} spielen weiter",
    },
    "en": {
        "and": "and",
        "or": "or",
        "daily_at": "every day at {times}",
        "time_entity": "at the time set in {name}{value}",
        "sunset": "sunset",
        "sunrise": "sunrise",
        "sun_at": "at {event}",
        "sun_after": "{dur} after {event}",
        "sun_before": "{dur} before {event}",
        "ha_start": "when Home Assistant starts",
        "ha_stop": "when Home Assistant shuts down",
        "webhook": "on a button press or an outside command (e.g. a switch, another system, a shortcut)",
        "event_entity": "when {name} reports something",
        "state_to": "when {name} changes to “{state}”|when {name} change to “{state}”",
        "state_from_to": "when {name} changes from “{from_}” to “{state}”|when {name} change from “{from_}” to “{state}”",
        "state_any": "when {name} changes|when {name} change",
        "num_below": "when {name} drops below {value}|when {name} drop below {value}",
        "num_above": "when {name} rises above {value}|when {name} rise above {value}",
        "num_between": "when {name} is between {low} and {high}|when {name} are between {low} and {high}",
        "for": "{phrase} (for {dur})",
        "occupancy_detected": "when {names} detects someone|when {names} detect someone",
        "occupancy_cleared": "when {names} no longer detects anyone|when {names} no longer detect anyone",
        "occupancy_cleared_all": "when none of {names} detects anyone any more",
        "event": "when the event “{event}” happens",
        "time_pattern": "regularly at fixed intervals",
        "zone_enter": "when {name} enters {zone}",
        "zone_leave": "when {name} leaves {zone}",
        "trigger_unknown": "by a trigger the manual cannot explain yet ({kind})",
        "trigger_template": "when a custom-written rule applies",
        "cond_state": "{name} is “{state}”|{name} are “{state}”",
        "cond_state_any": "one of {name} is “{state}”",
        "tpl_trigger": "as soon as {cond}",
        "tpl_guard": "the trigger data is complete",
        "tpl_more": "a further custom-written condition is met",
        "tpl_changed": "the state really changed",
        "tpl_wait_ok": "the wait was successful",
        "tpl_wait_timeout": "the wait timed out without an event",
        "tpl_repeat": "it is pass number {n}",
        "tpl_event_type": "the event was “{event}”",
        "tpl_same": "{a} and {b} have the same state",
        "tpl_trigger_is": "the triggering device is “{state}”",
        "tpl_always": "always",
        "tpl_attr": "the {attr} of {name} is “{value}”",
        "tpl_attr_of": "the {attr} of {name}",
        "tpl_has_value": "{name} has a valid value",
        "tpl_eq": "{name} equals {value}",
        "tpl_ne": "{name} is not {value}",
        "tpl_gt": "{name} is above {value}",
        "tpl_ge": "{name} is at least {value}",
        "tpl_lt": "{name} is below {value}",
        "tpl_le": "{name} is at most {value}",
        "tpl_hour": "it is {hour} o'clock",
        "tpl_trigger_entity": "it was triggered by {name}",
        "tpl_new_state": "the new state is “{state}”",
        "tpl_old_state": "the previous state was “{state}”",
        "tpl_new_state_not": "the new state is not “{state}”",
        "tpl_old_state_not": "the previous state was not “{state}”",
        "cond_state_not": "{name} is not “{state}”",
        "workdays": "weekdays",
        "weekend": "weekends",
        "mqtt": "when an MQTT message arrives on “{topic}”",
        "device_trigger": "when {device} reports “{what}”",
        "a_device": "a device",
        "tag": "when an NFC tag is scanned",
        "calendar_start": "when an event in {name} starts",
        "calendar_end": "when an event in {name} ends",
        "conversation": "when someone says “{sentence}” to the voice assistant",
        "generic_trigger": "when {names} reports “{what}”",
        "fire_event": "the event “{event}” is fired",
        "template_service": "an action chosen by a template runs",
        "device_action": "{device}: “{what}”",
        "mqtt_publish": "an MQTT message is sent to “{topic}”",
        "press": "{names} is pressed|{names} are pressed",
        "timer_start": "{names} starts|{names} start",
        "timer_cancel": "{names} is cancelled|{names} are cancelled",
        "timer_pause": "{names} is paused|{names} are paused",
        "fan_percent": "{names} runs at {value} %|{names} run at {value} %",
        "repairs_create": "an entry under “Repairs” is created",
        "repairs_remove": "an entry under “Repairs” is removed",
        "vacuum_start": "{names} starts cleaning|{names} start cleaning",
        "vacuum_dock": "{names} returns to its dock|{names} return to their docks",
        "vacuum_stop": "{names} stops|{names} stop",
        "arm_away": "{names} is armed (away)|{names} are armed (away)",
        "arm_home": "{names} is armed (home)|{names} are armed (home)",
        "arm_night": "{names} is armed (night)|{names} are armed (night)",
        "disarm": "{names} is disarmed|{names} are disarmed",
        "preset": "{names} switches to mode “{value}”|{names} switch to mode “{value}”",
        "update_entity": "{names} is refreshed|{names} are refreshed",
        "dismiss": "a notification in Home Assistant is removed",
        "increment": "{names} counts up by one|{names} count up by one",
        "decrement": "{names} counts down by one|{names} count down by one",
        "snapshot": "a snapshot of {names} is saved",
        "chosen": "the devices passed in",
        "service_generic": "the action “{verb}” of {domain} runs",
        "service_generic_target": "the action “{verb}” runs for {names}",
        "only_continue": "continue only if {cond}",
        "delay_short": "wait briefly",
        "cond_time_between": "between {after} and {before}",
        "cond_time_after": "after {after}",
        "cond_time_before": "before {before}",
        "cond_weekday": "on {days}",
        "cond_sun_after": "after {event}",
        "cond_sun_before": "before {event}",
        "cond_num_below": "{name} is below {value}",
        "cond_trigger": "it was triggered by “{ids}”",
        "cond_num_above": "{name} is above {value}",
        "cond_template": "a custom-written condition is met",
        "cond_unknown": "a condition the manual cannot explain yet ({kind})",
        "cond_not": "not: {inner}",
        "cond_zone": "{name} is in {zone}",
        "on": "{names} turns on|{names} turn on",
        "off": "{names} turns off|{names} turn off",
        "toggle": "{names} is toggled|{names} are toggled",
        "open": "{names} opens|{names} open",
        "close": "{names} closes|{names} close",
        "stop": "{names} stops|{names} stop",
        "position": "{names} moves to {value} %|{names} move to {value} %",
        "brightness": "{names} turns on at {value} % brightness|{names} turn on at {value} % brightness",
        "temperature": "{names} is set to {value} °C|{names} are set to {value} °C",
        "set_value": "{names} is set to {value}|{names} are set to {value}",
        "lock": "{names} locks|{names} lock",
        "unlock": "{names} unlocks|{names} unlock",
        "scene": "the scene {names} is activated|the scenes {names} are activated",
        "script": "the script {names} starts|the scripts {names} start",
        "self_off": "the automation then turns itself off",
        "automation_on": "{names} is turned on|{names} are turned on",
        "automation_off": "{names} is turned off|{names} are turned off",
        "automation_trigger": "{names} is triggered|{names} are triggered",
        "media": "{names} is controlled|{names} are controlled",
        "notify": "a message is sent to {target}",
        "notify_titled": "a message “{title}” is sent to {target}",
        "notify_command": "{target} receives a control command",
        "notify_all": "all devices",
        "tts": "an announcement is played",
        "logbook": "an entry is written to the logbook",
        "shell": "a command runs on the Home Assistant server",
        "counter_up": "{names} counts up by one|{names} count up by one",
        "counter_reset": "{names} is reset|{names} are reset",
        "ha_notification": "a notification appears in Home Assistant",
        "reload": "an integration is reloaded",
        "delay": "wait briefly ({dur})",
        "wait": "wait until something changes{timeout}",
        "wait_timeout": " (at most {dur})",
        "if": "if {cond}: {then}",
        "else": "otherwise: {otherwise}",
        "stop_run": "the sequence ends",
        "repeat": "the following repeats: {inner}",
        "parallel": "at the same time: {inner}",
        "action_unknown": "a step the manual cannot explain yet ({kind})",
        "and_more": "{shown} and {rest} more",
        "group": "{count} {what} ({areas})",
        "group_noarea": "{count} {what}",
        "n_cover": "shutters/windows",
        "n_light": "lights",
        "n_switch": "switches",
        "n_climate": "thermostats",
        "n_media_player": "media players",
        "n_default": "devices",
        "sec": "{n} second|{n} seconds",
        "min": "{n} minute|{n} minutes",
        "hour": "{n} hour|{n} hours",
        "short": "a moment",
        "mon": "Mondays",
        "tue": "Tuesdays",
        "wed": "Wednesdays",
        "thu": "Thursdays",
        "fri": "Fridays",
        "sat": "Saturdays",
        "sun": "Sundays",
        "s_on": "on",
        "s_off": "off",
        "s_open": "open",
        "s_closed": "closed",
        "s_opening": "opening",
        "s_closing": "closing",
        "s_home": "home",
        "s_not_home": "away",
        "s_below_horizon": "below the horizon",
        "s_above_horizon": "above the horizon",
        "s_locked": "locked",
        "s_unlocked": "unlocked",
        "s_playing": "playing",
        "s_idle": "idle",
        "s_unavailable": "unavailable",
        "s_armed_away": "armed (away)",
        "s_disarmed": "disarmed",
        "s_armed_home": "armed (home)",
        "s_armed_night": "armed (night)",
        "s_triggered": "triggered",
        "s_pending": "pending",
        "s_unknown": "unknown",
        "s_paused": "paused",
        "s_buffering": "buffering",
        "s_standby": "standby",
        "s_docked": "docked",
        "s_cleaning": "cleaning",
        "s_returning": "returning",
        "s_heat": "heat",
        "s_cool": "cool",
        "s_auto": "auto",
        "s_heat_cool": "heat/cool",
        "s_dry": "dry",
        "s_fan_only": "fan only",
        "s_jammed": "jammed",
        "s_active": "active",
        "s_problem": "problem",
        "source": "{names} switches to source “{value}”|{names} switch to source “{value}”",
        "volume": "{names} is set to volume {value}|{names} are set to volume {value}",
        "play_media": "something is played on {names}",
        "media_pause": "{names} pauses|{names} pause",
        "media_play": "{names} resumes|{names} resume",
    },
}

GROUP_FROM = 4  # from this many entities on, list them as a group


# ---------------------------------------------------------------------------
# Result types
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class Rule:
    """One "when … then …" block. Most automations have exactly one."""

    when: list[str] = field(default_factory=list)
    only_if: list[str] = field(default_factory=list)
    then: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Explanation:
    rules: list[Rule] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    partial: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return not self.unknown

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["complete"] = self.complete
        return data


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _cap(text: str) -> str:
    """Capitalise the first letter, but keep names like iPad or eHeizung."""
    if not text or (len(text) > 1 and text[1].isupper()):
        return text
    return text[:1].upper() + text[1:]


class _Explainer:
    def __init__(self, lookup: Lookup, language: str) -> None:
        self.lu = lookup
        self.t = T.get(language.split("-")[0], T["en"])
        self.unknown: list[str] = []
        self.partial: list[str] = []
        self.reader = TemplateReader(
            self.w, self.t, self.name, self.state_word, self.number, self.join
        )

    # -- helpers ----------------------------------------------------------

    def w(self, key: str, plural: bool = False, **kwargs: Any) -> str:
        text = self.t[key]
        if "|" in text:
            singular, plural_text = text.split("|", 1)
            text = plural_text if plural else singular
        return text.format(**kwargs)

    def join(self, items: list[str], word: str = "and") -> str:
        items = [i for i in items if i]
        if len(items) <= 1:
            return "".join(items)
        return f"{', '.join(items[:-1])} {self.t[word]} {items[-1]}"

    def name(self, entity_id: str) -> str:
        found = self.lu.name(entity_id)
        if found:
            return found
        object_id = entity_id.split(".", 1)[-1]
        return object_id.replace("_", " ").strip().capitalize()

    def names(self, entity_ids: list[str]) -> tuple[str, bool]:
        """Return a readable list of names and whether it is plural."""
        ids = [e for e in dict.fromkeys(entity_ids) if e]
        if not ids:
            return "", False
        if len(ids) < GROUP_FROM:
            return self.join([self.name(e) for e in ids]), len(ids) > 1
        domains = {e.split(".", 1)[0] for e in ids}
        what = (
            self.t.get(f"n_{domains.pop()}", self.t["n_default"])
            if len(domains) == 1
            else self.t["n_default"]
        )
        areas = [a for a in dict.fromkeys(self.lu.area(e) for e in ids) if a]
        if areas:
            return self.w("group", count=len(ids), what=what, areas=self.join(sorted(areas))), True
        return self.w("group_noarea", count=len(ids), what=what), True

    def state_word(self, state: Any) -> str:
        if isinstance(state, bool):
            state = "on" if state else "off"
        text = str(state)
        return self.t.get(f"s_{text}", text)

    def duration(self, value: Any) -> str:
        seconds = _seconds(value)
        if seconds is None:
            return str(value)
        if seconds < 1:
            return self.t["short"]
        hours, rest = divmod(round(seconds), 3600)
        minutes, secs = divmod(rest, 60)
        parts = []
        if hours:
            parts.append(self.w("hour", hours != 1, n=hours))
        if minutes:
            parts.append(self.w("min", minutes != 1, n=minutes))
        if secs:
            parts.append(self.w("sec", secs != 1, n=secs))
        return self.join(parts)

    def number(self, value: Any) -> str:
        if isinstance(value, float) and self.t is T["de"]:
            return f"{value:g}".replace(".", ",")
        return f"{value:g}" if isinstance(value, float) else str(value)

    def limit(self, value: Any) -> str | None:
        """A threshold: a number, or a helper entity that holds the number."""
        if value is None:
            return None
        if isinstance(value, str) and "." in value and not value.replace(".", "").isdigit():
            current = self.lu.state(value)
            with contextlib.suppress(ValueError, TypeError):
                current = self.number(float(current)) if current is not None else None
            return f"{self.name(value)} ({current})" if current else self.name(value)
        return self.number(value)

    def targets(self, step: dict[str, Any]) -> list[str]:
        found: list[str] = []
        for source in (step.get("target"), step.get("data"), step):
            if isinstance(source, dict):
                for entity_id in _as_list(source.get("entity_id")):
                    if isinstance(entity_id, str) and "." in entity_id and "{" not in entity_id:
                        found.append(entity_id)
        return list(dict.fromkeys(found))

    def miss(self, kind: str) -> None:
        self.unknown.append(kind)

    def vague(self, kind: str) -> None:
        """Explained, but only roughly (e.g. a custom template)."""
        self.partial.append(kind)

    # -- triggers ---------------------------------------------------------

    def triggers(self, triggers: list[dict[str, Any]]) -> list[str]:
        phrases: list[str] = []
        times: list[str] = []
        for trig in triggers:
            if not isinstance(trig, dict):
                self.miss("trigger:?")
                phrases.append(self.w("trigger_unknown", kind="?"))
                continue
            kind = trig.get("trigger") or trig.get("platform") or "?"
            if kind == "time" and all(
                isinstance(a, str) and re.fullmatch(r"\d{1,2}:\d{2}(:\d{2})?", a)
                for a in _as_list(trig.get("at"))
            ):
                times.extend(a[:5] for a in _as_list(trig.get("at")))
                continue
            phrases.append(self.trigger(trig, kind))
        if times:
            phrases.insert(0, self.w("daily_at", times=self.join(sorted(set(times)))))
        return list(dict.fromkeys(p for p in phrases if p))

    def trigger(self, trig: dict[str, Any], kind: str) -> str:
        phrase = self._trigger(trig, kind)
        if trig.get("for") and kind not in ("time",):
            phrase = self.w("for", phrase=phrase, dur=self.duration(trig["for"]))
        return phrase

    def _trigger(self, trig: dict[str, Any], kind: str) -> str:
        entities = self.targets(trig)
        if kind == "time":
            parts = []
            for at in _as_list(trig.get("at")):
                if isinstance(at, str) and "." in at:
                    value = self.lu.state(at)
                    shown = f": {value[:5]}" if value and re.match(r"\d{1,2}:\d{2}", value) else ""
                    parts.append(self.w("time_entity", name=self.name(at), value=shown))
                else:
                    parts.append(self.w("daily_at", times=str(at)[:5]))
            return self.join(parts, "or")
        if kind == "sun":
            event = self.t["sunset" if trig.get("event") == "sunset" else "sunrise"]
            offset = _seconds(trig.get("offset"))
            if not offset:
                return self.w("sun_at", event=event)
            key = "sun_after" if offset > 0 else "sun_before"
            return self.w(key, dur=self.duration(abs(offset)), event=event)
        if kind == "homeassistant":
            return self.t["ha_start" if trig.get("event") == "start" else "ha_stop"]
        if kind == "webhook":
            return self.t["webhook"]
        if kind == "state":
            names, plural = self.names(entities)
            if entities and all(e.startswith("event.") for e in entities):
                return self.w("event_entity", name=names)
            if "to" in trig and trig["to"] is not None:
                to = self.join([self.state_word(s) for s in _as_list(trig["to"])], "or")
                if "from" in trig and trig["from"] is not None:
                    from_ = self.join([self.state_word(s) for s in _as_list(trig["from"])], "or")
                    return self.w("state_from_to", plural, name=names, from_=from_, state=to)
                return self.w("state_to", plural, name=names, state=to)
            return self.w("state_any", plural, name=names)
        if kind == "numeric_state":
            names, plural = self.names(entities)
            below, above = self.limit(trig.get("below")), self.limit(trig.get("above"))
            if below is not None and above is not None:
                return self.w("num_between", plural, name=names, low=above, high=below)
            if below is not None:
                return self.w("num_below", plural, name=names, value=below)
            if above is not None:
                return self.w("num_above", plural, name=names, value=above)
        if kind == "template":
            read = self.reader.read(str(trig.get("value_template", "")))
            if read:
                if self.reader.partly:
                    self.vague("trigger:template")
                return self.w("tpl_trigger", cond=read)
            self.vague("trigger:template")
            return self.t["trigger_template"]
        if kind == "mqtt":
            return self.w("mqtt", topic=trig.get("topic", "?"))
        if kind == "device":
            what = str(trig.get("subtype") or trig.get("type") or "?").replace("_", " ")
            device = self.names(entities)[0] if entities else self._device(trig)
            return self.w("device_trigger", device=device, what=what)
        if kind == "tag":
            return self.t["tag"]
        if kind == "calendar":
            names, _ = self.names(entities)
            key = "calendar_end" if trig.get("event") == "end" else "calendar_start"
            return self.w(key, name=names)
        if kind == "conversation":
            sentences = [f"{x}" for x in _as_list(trig.get("command"))]
            return self.w("conversation", sentence=self.join(sentences, "or"))
        if kind == "event":
            return self.w("event", event=trig.get("event_type", "?"))
        if kind == "time_pattern":
            return self.t["time_pattern"]
        if kind == "zone":
            names, _ = self.names(entities)
            zone = self.name(trig.get("zone", "zone.home"))
            key = "zone_leave" if trig.get("event") == "leave" else "zone_enter"
            return self.w(key, name=names, zone=zone)
        if kind.endswith(".detected") or kind.endswith(".cleared"):
            # Target-based triggers, e.g. occupancy.detected (HA 2026+)
            names, plural = self.names(entities)
            behavior = (trig.get("options") or {}).get("behavior")
            if kind.endswith(".detected"):
                phrase = self.w("occupancy_detected", plural, names=names)
            elif behavior == "all" and len(entities) > 1:
                phrase = self.w("occupancy_cleared_all", names=names)
            else:
                phrase = self.w("occupancy_cleared", plural, names=names)
            duration = (trig.get("options") or {}).get("for")
            if duration:
                phrase = self.w("for", phrase=phrase, dur=self.duration(duration))
            return phrase
        if "." in kind and entities:
            # Integration-specific trigger such as garage_door.opened
            self.vague(f"trigger:{kind}")
            names, _ = self.names(entities)
            return self.w(
                "generic_trigger", names=names, what=kind.split(".", 1)[1].replace("_", " ")
            )
        self.miss(f"trigger:{kind}")
        return self.w("trigger_unknown", kind=kind)

    # -- conditions -------------------------------------------------------

    def conditions(self, conditions: list[Any]) -> list[str]:
        return [c for c in (self.condition(c) for c in conditions) if c]

    def template_condition(self, template: Any) -> str:
        if isinstance(template, str):
            read = self.reader.read(template)
            if read:
                if self.reader.partly:
                    self.vague("condition:template")
                return read
        self.vague("condition:template")
        return self.t["cond_template"]

    def condition(self, cond: Any) -> str:
        if isinstance(cond, str):  # shorthand template
            return self.template_condition(cond)
        if not isinstance(cond, dict):
            self.miss("condition:?")
            return self.w("cond_unknown", kind="?")
        if "condition" not in cond:
            for short in ("and", "or", "not"):
                if short in cond:
                    cond = {"condition": short, "conditions": cond[short]}
                    break
        kind = cond.get("condition", "?")
        if isinstance(kind, str) and "{" in kind:
            return self.template_condition(kind)
        entities = self.targets(cond)
        if kind == "state":
            names, plural = self.names(entities)
            state = self.join([self.state_word(s) for s in _as_list(cond.get("state"))], "or")
            return self.w("cond_state", plural, name=names, state=state)
        if kind == "trigger":
            ids = self.join([f"{i}" for i in _as_list(cond.get("id"))], "or")
            return self.w("cond_trigger", ids=ids)
        if kind == "time":
            after, before = cond.get("after"), cond.get("before")
            parts = []
            if after and before:
                parts.append(
                    self.w("cond_time_between", after=str(after)[:5], before=str(before)[:5])
                )
            elif after:
                parts.append(self.w("cond_time_after", after=str(after)[:5]))
            elif before:
                parts.append(self.w("cond_time_before", before=str(before)[:5]))
            days = _as_list(cond.get("weekday"))
            if days:
                parts.append(
                    self.w("cond_weekday", days=self.join([self.t.get(d, d) for d in days]))
                )
            return " ".join(parts)
        if kind == "sun":
            phrases = []
            for key, word in (("after", "cond_sun_after"), ("before", "cond_sun_before")):
                if cond.get(key):
                    event = self.t["sunset" if cond[key] == "sunset" else "sunrise"]
                    phrases.append(self.w(word, event=event))
            return self.join(phrases)
        if kind == "numeric_state":
            names, _ = self.names(entities)
            if cond.get("below") is not None:
                return self.w("cond_num_below", name=names, value=self.limit(cond["below"]))
            if cond.get("above") is not None:
                return self.w("cond_num_above", name=names, value=self.limit(cond["above"]))
        if kind == "zone":
            names, _ = self.names(entities)
            return self.w("cond_zone", name=names, zone=self.name(cond.get("zone", "zone.home")))
        if kind in ("and", "or"):
            subs = _as_list(cond.get("conditions"))
            merged = self._merge_states(subs, kind)
            if merged:
                return merged
            return self.join(self.conditions(subs), kind)
        if kind == "not":
            inner = self.join(self.conditions(_as_list(cond.get("conditions"))), "or")
            return self.w("cond_not", inner=inner)
        if kind == "template":
            return self.template_condition(cond.get("value_template"))
        if kind == "device":
            self.vague("condition:device")
            what = str(cond.get("type", "?")).replace("_", " ")
            return self.w("device_action", device=self._device(cond), what=what)
        self.miss(f"condition:{kind}")
        return self.w("cond_unknown", kind=kind)

    def _merge_states(self, subs: list[Any], kind: str) -> str | None:
        """'A is opening or B is opening' -> 'one of A and B is opening'."""
        if len(subs) < 2 or not all(
            isinstance(c, dict) and c.get("condition") == "state" and "for" not in c for c in subs
        ):
            return None
        states = {tuple(map(str, _as_list(c.get("state")))) for c in subs}
        if len(states) != 1:
            return None
        entities = [e for c in subs for e in self.targets(c)]
        names, plural = self.names(entities)
        state = self.join([self.state_word(x) for x in next(iter(states))], "or")
        if kind == "or":
            return self.w("cond_state_any", name=names, state=state)
        return self.w("cond_state", plural, name=names, state=state)

    # -- actions ----------------------------------------------------------

    def actions(self, steps: Any) -> list[str]:
        sentences: list[str] = []
        for step in _merge_steps(_as_list(steps)):
            if isinstance(step, dict):
                sentence = self.action(step)
                if sentence and (not sentences or sentences[-1] != sentence):
                    sentences.append(sentence)
        return sentences

    def action(self, step: dict[str, Any]) -> str:
        if "action" in step or "service" in step:
            return self.service(step)
        if "service_template" in step:
            self.vague("action:template")
            return self.t["template_service"]
        if "event" in step and isinstance(step["event"], str):
            return self.w("fire_event", event=step["event"])
        if "device_id" in step and "type" in step:
            self.vague("action:device")
            what = str(step.get("type", "?")).replace("_", " ")
            return self.w("device_action", device=self._device(step), what=what)
        if any(k in step for k in ("and", "or", "not")) and "condition" not in step:
            return self.w("only_continue", cond=self.condition(step))
        if "delay" in step:
            seconds = _seconds(step["delay"])
            if seconds is not None and seconds < 1:
                return self.t["delay_short"]
            return self.w("delay", dur=self.duration(step["delay"]))
        if "wait_for_trigger" in step or "wait_template" in step:
            timeout = step.get("timeout")
            extra = self.w("wait_timeout", dur=self.duration(timeout)) if timeout else ""
            return self.w("wait", timeout=extra)
        if "choose" in step:
            parts = []
            for option in [o for o in _as_list(step["choose"]) if isinstance(o, dict)]:
                cond = self.join(self.conditions(_as_list(option.get("conditions"))))
                then = "; ".join(self.actions(option.get("sequence")))
                parts.append(self.w("if", cond=cond, then=then))
            if step.get("default"):
                parts.append(self.w("else", otherwise="; ".join(self.actions(step["default"]))))
            return " – ".join(parts)
        if "if" in step:
            cond = self.join(self.conditions(_as_list(step["if"])))
            text = self.w("if", cond=cond, then="; ".join(self.actions(step.get("then"))))
            if step.get("else"):
                text += " – " + self.w("else", otherwise="; ".join(self.actions(step["else"])))
            return text
        if "repeat" in step and isinstance(step["repeat"], dict):
            return self.w("repeat", inner="; ".join(self.actions(step["repeat"].get("sequence"))))
        if "parallel" in step:
            return self.w("parallel", inner="; ".join(self.actions(step["parallel"])))
        if "sequence" in step:
            return "; ".join(self.actions(step["sequence"]))
        if "stop" in step:
            return self.t["stop_run"]
        if "variables" in step:
            return ""  # internal bookkeeping, nothing happens in the home
        if "condition" in step:
            return self.w("only_continue", cond=self.condition(step))
        kind = next(iter(step), "?")
        self.miss(f"action:{kind}")
        return self.w("action_unknown", kind=kind)

    def service(self, step: dict[str, Any]) -> str:
        service = step.get("action") or step.get("service") or ""
        if not isinstance(service, str) or "{" in service or "." not in service:
            self.vague("action:template")
            return self.t["template_service"]
        domain, verb = service.split(".", 1)
        data = step.get("data") or {}
        entities = self.targets(step)

        if domain == "notify":
            if verb == "send_message" and entities:
                target = self.names(entities)[0]
            elif verb == "notify":
                target = self.t["notify_all"]
            else:
                target = self._notify_target(verb)
            message = str(data.get("message", ""))
            if re.fullmatch(r"(kiosk|command)_[a-z_]+", message):
                return self.w("notify_command", target=target)
            if data.get("title"):
                return self.w("notify_titled", title=data["title"], target=target)
            return self.w("notify", target=target)
        if domain == "tts":
            return self.t["tts"]
        if domain == "logbook":
            return self.t["logbook"]
        if domain == "shell_command":
            return self.t["shell"]
        if domain == "mqtt" and verb == "publish":
            return self.w("mqtt_publish", topic=data.get("topic", "?"))
        if domain == "repairs":
            return self.t["repairs_create" if verb == "create" else "repairs_remove"]
        if domain == "persistent_notification" and verb == "dismiss":
            return self.t["dismiss"]
        if domain == "persistent_notification" and verb == "create":
            return self.t["ha_notification"]
        if domain == "counter" and (entities or _has_template_target(step)):
            names, plural = self.names(entities)
            if not names:
                self.vague("action:template_target")
                names, plural = self.t["chosen"], True
            key = (
                "counter_up"
                if verb == "increment"
                else "counter_reset"
                if verb == "reset"
                else None
            )
            if key:
                return self.w(key, plural, names=names)
        if domain == "homeassistant" and verb.startswith("reload"):
            return self.t["reload"]
        if domain == "scene" and verb == "turn_on":
            names, plural = self.names(entities)
            if not names:
                self.vague("action:template_target")
                names, plural = "…", False
            return self.w("scene", plural, names=names)
        if domain == "script":
            ids = entities if verb in ("turn_on", "toggle") else [service]
            names, plural = self.names(ids)
            return self.w("script", plural, names=names)
        if domain == "automation":
            if entities == [self.lu.self_entity_id] and verb == "turn_off":
                return self.t["self_off"]
            key = {"turn_on": "automation_on", "turn_off": "automation_off"}.get(
                verb, "automation_trigger"
            )
            names, plural = self.names(entities)
            return self.w(key, plural, names=names)

        names, plural = self.names(entities)
        if not names and _has_template_target(step):
            self.vague("action:template_target")
            names, plural = self.t["chosen"], True
        if not names:
            self.vague(f"action:{service}")
            return self.w("service_generic", verb=verb.replace("_", " "), domain=_pretty(domain))

        key = {
            "turn_on": "on",
            "turn_off": "off",
            "toggle": "toggle",
            "open_cover": "open",
            "close_cover": "close",
            "stop_cover": "stop",
            "open_cover_tilt": "open",
            "close_cover_tilt": "close",
            "lock": "lock",
            "unlock": "unlock",
            "open": "unlock",
        }.get(verb)
        extra = {
            "press": "press",
            "start": "vacuum_start" if domain == "vacuum" else "timer_start",
            "cancel": "timer_cancel",
            "pause": "timer_pause" if domain == "timer" else "vacuum_stop",
            "return_to_base": "vacuum_dock",
            "alarm_arm_away": "arm_away",
            "alarm_arm_home": "arm_home",
            "alarm_arm_night": "arm_night",
            "alarm_disarm": "disarm",
            "update_entity": "update_entity",
            "increment": "increment",
            "decrement": "decrement",
            "snapshot": "snapshot",
        }.get(verb)
        if domain == "vacuum" and verb == "stop":
            extra = "vacuum_stop"
        if extra:
            return self.w(extra, plural, names=names)
        if verb == "set_percentage" and "percentage" in data:
            return self.w("fan_percent", plural, names=names, value=data["percentage"])
        if verb in ("set_preset_mode", "set_hvac_mode", "set_fan_mode", "set_operation_mode"):
            mode = next((v for k, v in data.items() if k.endswith("_mode")), "?")
            if isinstance(mode, str) and "{" in mode:
                self.vague("action:template")
                mode = "…"
            return self.w("preset", plural, names=names, value=self.state_word(mode))
        if verb == "set_cover_position":
            return self.w("position", plural, names=names, value=data.get("position", "?"))
        if verb == "turn_on" and "brightness_pct" in data:
            return self.w("brightness", plural, names=names, value=data["brightness_pct"])
        if verb == "set_temperature" and "temperature" in data:
            return self.w(
                "temperature", plural, names=names, value=self.number(data["temperature"])
            )
        if verb in ("set_value", "select_option", "set_datetime"):
            value = data.get("value", data.get("option", data.get("time", "?")))
            if isinstance(value, str) and "{" in value:
                self.vague("action:template")
                value = "…"
            return self.w("set_value", plural, names=names, value=value)
        if key:
            return self.w(key, plural, names=names)
        if domain == "media_player":
            if verb == "select_source" and data.get("source"):
                return self.w("source", plural, names=names, value=data["source"])
            if verb == "volume_set" and "volume_level" in data:
                level = data["volume_level"]
                if isinstance(level, (int, float)):
                    level = f"{round(level * 100)} %"
                return self.w("volume", plural, names=names, value=level)
            if verb == "play_media":
                return self.w("play_media", names=names)
            if verb == "media_pause":
                return self.w("media_pause", plural, names=names)
            if verb == "media_play":
                return self.w("media_play", plural, names=names)
            return self.w("media", plural, names=names)
        self.vague(f"action:{service}")
        return self.w("service_generic_target", names=names, verb=verb.replace("_", " "))

    def _device(self, item: dict[str, Any]) -> str:
        device_id = item.get("device_id")
        if isinstance(device_id, str):
            found = self.lu.device(device_id)
            if found:
                return found
        return self.t["a_device"]

    def _notify_target(self, verb: str) -> str:
        device = verb.removeprefix("mobile_app_")
        for candidate in (f"notify.{verb}", f"device_tracker.{device}"):
            found = self.lu.name(candidate)
            if found:
                return re.sub(r"\s*\(\d+\)$", "", found)
        label = verb.removeprefix("mobile_app_").replace("_", " ").strip()
        label = re.sub(r"\s+\d+$", "", label)  # "iphone von tim 2" -> "iphone von tim"
        return label[:1].upper() + label[1:] if label else verb

    # -- whole automation -------------------------------------------------

    def explain(self, config: dict[str, Any]) -> Explanation:
        triggers = _as_list(config.get("triggers") or config.get("trigger"))
        conditions = _as_list(config.get("conditions") or config.get("condition"))
        actions = _as_list(config.get("actions") or config.get("action"))

        split = self._split_by_trigger_id(triggers, actions)
        rules: list[Rule] = []
        shared_conditions = self.conditions(conditions)
        if split:
            for branch_triggers, extra_conditions, branch_actions in split:
                rules.append(
                    Rule(
                        when=self.triggers(branch_triggers),
                        only_if=shared_conditions + self.conditions(extra_conditions),
                        then=[_cap(s) for s in self.actions(branch_actions)],
                    )
                )
        else:
            rules.append(
                Rule(
                    when=self.triggers(triggers),
                    only_if=shared_conditions,
                    then=[_cap(s) for s in self.actions(actions)],
                )
            )
        return Explanation(
            rules=rules,
            unknown=list(dict.fromkeys(self.unknown)),
            partial=list(dict.fromkeys(self.partial)),
        )

    def _split_by_trigger_id(
        self, triggers: list[dict[str, Any]], actions: list[Any]
    ) -> list[tuple[list[dict[str, Any]], list[Any], list[Any]]] | None:
        """Turn "choose by trigger id" into one rule per branch.

        Only when the whole action is a single choose whose every branch
        starts with a trigger-id condition. Anything else stays one rule.
        """
        if len(actions) != 1 or not isinstance(actions[0], dict) or "choose" not in actions[0]:
            return None
        if actions[0].get("default"):
            return None
        by_id = {t.get("id"): t for t in triggers if isinstance(t, dict) and t.get("id")}
        branches = []
        for option in _as_list(actions[0]["choose"]):
            conds = _as_list(option.get("conditions"))
            ids = [
                i
                for c in conds
                if isinstance(c, dict) and c.get("condition") == "trigger"
                for i in _as_list(c.get("id"))
            ]
            if not ids or any(i not in by_id for i in ids):
                return None
            rest = [
                c for c in conds if not (isinstance(c, dict) and c.get("condition") == "trigger")
            ]
            branches.append(([by_id[i] for i in ids], rest, _as_list(option.get("sequence"))))
        return branches or None


_MERGE_SKIP = {"target", "entity_id", "metadata", "alias", "enabled"}


def _merge_steps(steps: list[Any]) -> list[Any]:
    """Merge consecutive calls of the same action with the same data.

    Four "close window X" steps become one "close windows X, Y, Z, W".
    """
    merged: list[Any] = []
    for step in steps:
        prev = merged[-1] if merged else None
        if (
            isinstance(step, dict)
            and isinstance(prev, dict)
            and (step.get("action") or step.get("service"))
            and (step.get("action") or step.get("service"))
            == (prev.get("action") or prev.get("service"))
            and {k: v for k, v in step.items() if k not in _MERGE_SKIP}
            == {k: v for k, v in prev.items() if k not in _MERGE_SKIP}
        ):
            ids = _as_list((prev.get("target") or {}).get("entity_id")) + _as_list(
                prev.get("entity_id")
            )
            ids += _as_list((step.get("target") or {}).get("entity_id")) + _as_list(
                step.get("entity_id")
            )
            if ids and all(isinstance(i, str) and "{" not in i for i in ids):
                combined = {k: v for k, v in prev.items() if k not in ("target", "entity_id")}
                combined["target"] = {"entity_id": list(dict.fromkeys(ids))}
                merged[-1] = combined
                continue
        merged.append(step)
    return merged


def _has_template_target(step: dict[str, Any]) -> bool:
    for source in (step.get("target"), step.get("data"), step):
        if isinstance(source, dict):
            for value in _as_list(source.get("entity_id")):
                if isinstance(value, str) and "{" in value:
                    return True
    return False


def _pretty(domain: str) -> str:
    return domain.replace("_", " ").capitalize()


def _seconds(value: Any) -> float | None:
    """Parse HA durations: 'HH:MM:SS', seconds, or {'minutes': 5, ...}."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, dict):
        units = {"days": 86400, "hours": 3600, "minutes": 60, "seconds": 1, "milliseconds": 0.001}
        try:
            return sum(float(value.get(k, 0)) * f for k, f in units.items())
        except (TypeError, ValueError):
            return None
    if isinstance(value, str):
        text = value.strip()
        sign = -1 if text.startswith("-") else 1
        text = text.lstrip("+-")
        parts = text.split(":")
        try:
            numbers = [float(p) for p in parts]
        except ValueError:
            return None
        if len(numbers) == 3:
            return sign * (numbers[0] * 3600 + numbers[1] * 60 + numbers[2])
        if len(numbers) == 2:
            return sign * (numbers[0] * 3600 + numbers[1] * 60)
        if len(numbers) == 1:
            return sign * numbers[0]
    return None


def explain(config: dict[str, Any] | None, lookup: Lookup, language: str = "en") -> Explanation:
    """Explain one automation or script config in plain language."""
    if not config:
        return Explanation()
    explainer = _Explainer(lookup, language)
    if "sequence" in config and "triggers" not in config and "trigger" not in config:
        # Scripts: no triggers, only a sequence.
        return Explanation(
            rules=[Rule(then=[_cap(s) for s in explainer.actions(config["sequence"])])],
            unknown=list(dict.fromkeys(explainer.unknown)),
            partial=list(dict.fromkeys(explainer.partial)),
        )
    return explainer.explain(config)
