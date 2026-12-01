"""Pure helpers that read automation and script configs.

Nothing in this module imports Home Assistant, so it can be unit-tested
without a running instance.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import Any

# Keys whose values are entity ids (single string or list) in triggers,
# conditions, actions and targets.
_ENTITY_KEYS = ("entity_id",)
# Keys that hold a single entity id used as a time/value source.
_SOURCE_KEYS = ("at", "before", "after")


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _walk(node: Any) -> Iterator[dict[str, Any]]:
    """Yield every dict inside a nested config structure."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item)


def _looks_like_entity_id(value: Any) -> bool:
    if not isinstance(value, str) or "." not in value:
        return False
    if "{" in value or " " in value:  # templates and free text
        return False
    domain, _, object_id = value.partition(".")
    return bool(domain) and bool(object_id) and domain.replace("_", "").isalnum()


def referenced_entities(config: dict[str, Any] | None) -> list[str]:
    """Return all entity ids an automation or script config refers to.

    Order is preserved and duplicates are removed, so the result can be
    shown to people as-is.
    """
    if not config:
        return []

    found: list[str] = []
    seen: set[str] = set()

    def add(values: Iterable[Any]) -> None:
        for value in values:
            if _looks_like_entity_id(value) and value not in seen:
                seen.add(value)
                found.append(value)

    for node in _walk(config):
        for key in _ENTITY_KEYS:
            add(_as_list(node.get(key)))
        for key in _SOURCE_KEYS:
            add(_as_list(node.get(key)))
        target = node.get("target")
        if isinstance(target, dict):
            add(_as_list(target.get("entity_id")))

    return found


def action_entities(config: dict[str, Any] | None) -> list[str]:
    """Return the entity ids an automation or script acts on.

    Only the action part counts (``actions``/``action`` for automations,
    ``sequence`` for scripts). Triggers and conditions say *when*
    something happens, the actions say *where*.
    """
    if not config:
        return []
    found: list[str] = []
    for key in ("actions", "action", "sequence"):
        part = config.get(key)
        if isinstance(part, (list, dict)):
            for entity_id in referenced_entities({"_": part}):
                if entity_id not in found:
                    found.append(entity_id)
    return found


def referenced_areas(config: dict[str, Any] | None) -> list[str]:
    """Return area ids that a config targets directly (e.g. target.area_id)."""
    if not config:
        return []
    found: list[str] = []
    for node in _walk(config):
        for key in ("area_id",):
            for value in _as_list(node.get(key)):
                if isinstance(value, str) and value not in found:
                    found.append(value)
    return found


def most_common(values: Iterable[str | None]) -> str | None:
    """Return the most frequent non-empty value, first seen wins on ties."""
    counts: dict[str, int] = {}
    for value in values:
        if value:
            counts[value] = counts.get(value, 0) + 1
    if not counts:
        return None
    best = max(counts.values())
    for value, count in counts.items():
        if count == best:
            return value
    return None
