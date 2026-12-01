"""Understand simple Jinja templates without running them.

Only a small, safe subset is recognised: comparisons of entity states,
attributes, numbers, time of day, weekday and trigger details, joined with
``and``/``or``/``not``. If any part of a template is not recognised, the
whole template is reported as not understood. Nothing is ever evaluated.
"""

from __future__ import annotations

from collections.abc import Callable
import re

Word = Callable[..., str]  # the explainer's wording function

_ENTITY = r"[a-z_]+\.[a-z0-9_]+"
_STR = r"""(?:'([^']*)'|"([^"]*)")"""
_NUM = r"(-?\d+(?:\.\d+)?)"
_CAST = r"(?:\s*\|\s*(?:float|int)(?:\([^)]*\))?)?"
_LIST = r"\[\s*((?:" + _STR + r"\s*,?\s*)+)\]"

_OPS = {
    "==": "eq",
    "!=": "ne",
    ">": "gt",
    ">=": "ge",
    "<": "lt",
    "<=": "le",
}


def _s(match: re.Match[str], group: int) -> str:
    """Return the string literal captured by the two _STR groups."""
    value = match.group(group)
    return value if value is not None else match.group(group + 1)


def _strings(raw: str) -> list[str]:
    return [a or b for a, b in re.findall(_STR, raw)]


def body(template: str) -> str | None:
    """Return the expression inside a single {{ … }} block, else None."""
    text = template.strip()
    if "{%" in text:
        return None
    match = re.fullmatch(r"\{\{\s*(.*?)\s*\}\}", text, flags=re.S)
    if not match:
        return None
    return re.sub(r"\s+", " ", match.group(1)).strip()


def split_top(expr: str, word: str) -> list[str]:
    """Split on a keyword (and/or) outside parentheses and quotes."""
    parts, depth, quote, start, i = [], 0, None, 0, 0
    token = f" {word} "
    while i < len(expr):
        ch = expr[i]
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif depth == 0 and expr.startswith(token, i):
            parts.append(expr[start:i])
            i += len(token)
            start = i
            continue
        i += 1
    parts.append(expr[start:])
    return [p.strip() for p in parts]


def _strip_parens(expr: str) -> str:
    expr = expr.strip()
    while expr.startswith("(") and expr.endswith(")"):
        inner = expr[1:-1]
        depth = 0
        balanced = True
        for ch in inner:
            depth += ch == "("
            depth -= ch == ")"
            if depth < 0:
                balanced = False
                break
        if not balanced or depth:
            break
        expr = inner.strip()
    return expr


class TemplateReader:
    """Translate a recognised template expression into words."""

    def __init__(
        self,
        w: Word,
        t: dict[str, str],
        name: Callable[[str], str],
        state_word: Callable[[object], str],
        number: Callable[[object], str],
        join: Callable[[list[str], str], str],
    ) -> None:
        self.w, self.t, self.name, self.state_word, self.number, self.join = (
            w,
            t,
            name,
            state_word,
            number,
            join,
        )
        #: True when the last read() only understood part of the template.
        self.partly = False

    def read(self, template: str) -> str | None:
        self.partly = False
        expr = body(template)
        if expr is None:
            return None
        text = self.expr(expr)
        if text == "":
            # Only technical safety checks: tell the reader so, briefly.
            return self.t["tpl_guard"]
        return text

    def expr(self, expr: str) -> str | None:
        expr = _strip_parens(expr)
        for word in ("or", "and"):
            parts = split_top(expr, word)
            if len(parts) > 1:
                read = [self.expr(p) for p in parts]
                known = [r for r in read if r]
                if any(r is None for r in read):
                    # Inside "and", the understood parts still hold for sure.
                    if word != "and" or not known:
                        return None
                    self.partly = True
                    known.append(self.t["tpl_more"])
                return self.join(known, word)
        if expr.startswith("not "):
            inner = self.expr(expr[4:])
            if inner is None:
                return None
            return self.w("cond_not", inner=inner) if inner else ""
        return self.atom(expr)

    # -- atoms ------------------------------------------------------------

    def atom(self, a: str) -> str | None:
        if a in ("true", "True"):
            return self.t["tpl_always"]

        # Technical safety checks carry no meaning for people: hide them.
        if re.fullmatch(r"(trigger|wait)(\.[a-z_]+)+\s+is\s+(not\s+none|defined|not\s+defined)", a):
            return ""

        if re.fullmatch(
            r"trigger\.from_state\.state\s*!=\s*trigger\.to_state\.state", a
        ) or re.fullmatch(r"trigger\.to_state\.state\s*!=\s*trigger\.from_state\.state", a):
            return self.t["tpl_changed"]
        if a == "wait.completed":
            return self.t["tpl_wait_ok"]
        if re.fullmatch(r"wait\.trigger\s*(is\s+none|==\s*none)", a):
            return self.t["tpl_wait_timeout"]

        m = re.fullmatch(r"repeat\.index\s*==\s*(\d+)", a)
        if m:
            return self.w("tpl_repeat", n=m.group(1))
        m = re.fullmatch(r"trigger\.event\.event_type\s*(==|!=)\s*" + _STR, a)
        if m:
            text = self.w("tpl_event_type", event=_s(m, 2))
            return text if m.group(1) == "==" else self.w("cond_not", inner=text)
        m = re.fullmatch(r"is_number\(\s*states\(\s*" + _STR + r"\s*\)\s*\)", a)
        if m and re.fullmatch(_ENTITY, _s(m, 1)):
            return self.w("tpl_has_value", name=self.name(_s(m, 1)))
        m = re.fullmatch(
            r"states\(\s*" + _STR + r"\s*\)\s*(==|!=)\s*states\(\s*" + _STR + r"\s*\)", a
        )
        if m and re.fullmatch(_ENTITY, _s(m, 1)) and re.fullmatch(_ENTITY, _s(m, 4)):
            text = self.w("tpl_same", a=self.name(_s(m, 1)), b=self.name(_s(m, 4)))
            return text if m.group(3) == "==" else self.w("cond_not", inner=text)
        m = re.fullmatch(
            r"is_state\(\s*trigger\.entity_id\s*,\s*(" + _STR + r"|" + _LIST + r")\s*\)", a
        )
        if m:
            state = self.join([self.state_word(x) for x in _strings(m.group(1))], "or")
            return self.w("tpl_trigger_is", state=state)
        m = re.fullmatch(
            r"trigger\.event\.data\.(new_state|old_state)\.state\s*(==|!=)\s*" + _STR, a
        )
        if m:
            key = "tpl_new_state" if m.group(1) == "new_state" else "tpl_old_state"
            text = self.w(key, state=self.state_word(_s(m, 3)))
            return text if m.group(2) == "==" else self.w("cond_not", inner=text)

        # is_state('x', 'on') / is_state('x', ['a','b'])
        m = re.fullmatch(r"is_state\(\s*" + _STR + r"\s*,\s*(" + _STR + r"|" + _LIST + r")\s*\)", a)
        if m and re.fullmatch(_ENTITY, _s(m, 1)):
            states = _strings(m.group(3))
            return self._is(_s(m, 1), states)

        # is_state_attr('x', 'attr', 'v')
        m = re.fullmatch(
            r"is_state_attr\(\s*"
            + _STR
            + r"\s*,\s*"
            + _STR
            + r"\s*,\s*("
            + _STR
            + r"|"
            + _NUM
            + r"|true|false)\s*\)",
            a,
        )
        if m and re.fullmatch(_ENTITY, _s(m, 1)):
            value = m.group(5)
            if value.startswith(("'", '"')):
                value = value[1:-1]
            return self.w(
                "tpl_attr",
                name=self.name(_s(m, 1)),
                attr=_s(m, 3).replace("_", " "),
                value=self.state_word(value),
            )

        # has_value('x')
        m = re.fullmatch(r"has_value\(\s*" + _STR + r"\s*\)", a)
        if m and re.fullmatch(_ENTITY, _s(m, 1)):
            return self.w("tpl_has_value", name=self.name(_s(m, 1)))

        # states('x') == 'on' / != / in [...] / not in [...]
        m = re.fullmatch(r"states\(\s*" + _STR + r"\s*\)\s*(==|!=)\s*" + _STR, a)
        if m and re.fullmatch(_ENTITY, _s(m, 1)):
            text = self._is(_s(m, 1), [_s(m, 4)])
            return text if m.group(3) == "==" else self.w("cond_not", inner=text)
        m = re.fullmatch(r"states\(\s*" + _STR + r"\s*\)\s*(not in|in)\s*" + _LIST, a)
        if m and re.fullmatch(_ENTITY, _s(m, 1)):
            text = self._is(_s(m, 1), _strings(m.group(4)))
            return text if m.group(3) == "in" else self.w("cond_not", inner=text)

        # states('x')|float > 20   (also state_attr(...)|float)
        m = re.fullmatch(
            r"states\(\s*" + _STR + r"\s*\)" + _CAST + r"\s*(==|!=|>=|<=|>|<)\s*" + _NUM, a
        )
        if m and re.fullmatch(_ENTITY, _s(m, 1)):
            return self._compare(self.name(_s(m, 1)), m.group(3), m.group(4))
        m = re.fullmatch(
            r"state_attr\(\s*"
            + _STR
            + r"\s*,\s*"
            + _STR
            + r"\s*\)"
            + _CAST
            + r"\s*(==|!=|>=|<=|>|<)\s*"
            + _NUM,
            a,
        )
        if m and re.fullmatch(_ENTITY, _s(m, 1)):
            subject = self.w(
                "tpl_attr_of", attr=_s(m, 3).replace("_", " "), name=self.name(_s(m, 1))
            )
            return self._compare(subject, m.group(5), m.group(6))

        # now().hour >= 22 / now().weekday() < 5
        m = re.fullmatch(r"now\(\)\.hour\s*(>=|<=|>|<|==)\s*(\d+)", a)
        if m:
            hour = int(m.group(2))
            if m.group(1) in (">=",):
                return self.w("cond_time_after", after=f"{hour:02d}:00")
            if m.group(1) == ">":
                return self.w("cond_time_after", after=f"{hour + 1:02d}:00")
            if m.group(1) == "<":
                return self.w("cond_time_before", before=f"{hour:02d}:00")
            if m.group(1) == "<=":
                return self.w("cond_time_before", before=f"{hour + 1:02d}:00")
            return self.w("tpl_hour", hour=f"{hour:02d}")
        m = re.fullmatch(r"now\(\)\.weekday\(\)\s*(>=|<=|>|<|==|!=)\s*(\d)", a)
        if m:
            return self._weekday(m.group(1), int(m.group(2)))
        m = re.fullmatch(r"now\(\)\.weekday\(\)\s*(not in|in)\s*\[([\d,\s]+)\]", a)
        if m:
            days = [int(d) for d in re.findall(r"\d", m.group(2))]
            text = self.w("cond_weekday", days=self._days(days))
            return text if m.group(1) == "in" else self.w("cond_not", inner=text)

        # trigger details
        m = re.fullmatch(r"trigger\.id\s*(==|!=)\s*" + _STR, a)
        if m:
            text = self.w("cond_trigger", ids=_s(m, 2))
            return text if m.group(1) == "==" else self.w("cond_not", inner=text)
        m = re.fullmatch(r"trigger\.id\s*(not in|in)\s*" + _LIST, a)
        if m:
            text = self.w("cond_trigger", ids=self.join(_strings(m.group(2)), "or"))
            return text if m.group(1) == "in" else self.w("cond_not", inner=text)
        m = re.fullmatch(r"trigger\.entity_id\s*(==|!=)\s*" + _STR, a)
        if m and re.fullmatch(_ENTITY, _s(m, 2)):
            text = self.w("tpl_trigger_entity", name=self.name(_s(m, 2)))
            return text if m.group(1) == "==" else self.w("cond_not", inner=text)
        m = re.fullmatch(r"trigger\.(to_state|from_state)\.state\s*(==|!=)\s*" + _STR, a)
        if m:
            key = "tpl_new_state" if m.group(1) == "to_state" else "tpl_old_state"
            text = self.w(key, state=self.state_word(_s(m, 3)))
            return text if m.group(2) == "==" else self.w("cond_not", inner=text)
        m = re.fullmatch(r"trigger\.(to_state|from_state)\.state\s*(not in|in)\s*" + _LIST, a)
        if m:
            key = "tpl_new_state" if m.group(1) == "to_state" else "tpl_old_state"
            states = self.join([self.state_word(s) for s in _strings(m.group(3))], "or")
            text = self.w(key, state=states)
            return text if m.group(2) == "in" else self.w("cond_not", inner=text)
        return None

    # -- helpers ----------------------------------------------------------

    def _is(self, entity_id: str, states: list[str]) -> str:
        state = self.join([self.state_word(s) for s in states], "or")
        return self.w("cond_state", name=self.name(entity_id), state=state)

    def _compare(self, subject: str, op: str, value: str) -> str:
        number = self.number(float(value)) if "." in value else value
        return self.w(f"tpl_{_OPS[op]}", name=subject, value=number)

    def _days(self, days: list[int]) -> str:
        keys = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
        if sorted(days) == [0, 1, 2, 3, 4]:
            return self.t["workdays"]
        if sorted(days) == [5, 6]:
            return self.t["weekend"]
        return self.join([self.t[keys[d]] for d in sorted(set(days)) if 0 <= d <= 6], "and")

    def _weekday(self, op: str, day: int) -> str:
        all_days = range(7)
        chosen = {
            "<": [d for d in all_days if d < day],
            "<=": [d for d in all_days if d <= day],
            ">": [d for d in all_days if d > day],
            ">=": [d for d in all_days if d >= day],
            "==": [day],
            "!=": [d for d in all_days if d != day],
        }[op]
        return self.w("cond_weekday", days=self._days(chosen))
