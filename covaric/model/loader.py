"""Model file loaders.

Two equivalent on-disk formats are supported:

* **Text** (``.txt`` / default) — a PICT-inspired grammar. Its shape is modeled
  on the *public* Microsoft PICT model grammar (https://github.com/microsoft/pict):

    ```
    # comments start with '#'
    OS:      Windows, macOS, Linux
    Browser: Chrome, Firefox, Safari
    Payment: Card, PayPal, Crypto

    IF [OS] = "Windows" THEN [Browser] <> "Safari";
    [Payment] = "Crypto", [OS] = "macOS";   # a forbidden combination
    ```

  A ``Name: v1, v2`` line declares a parameter. A line beginning with ``IF``
  declares an :class:`~covaric.constraints.IfThen` dependency. A bare
  conjunction of ``[P] = "v"`` equalities declares a
  :class:`~covaric.constraints.ForbiddenCombination`.

* **JSON** (``.json``) — an explicit structured form (see :func:`from_dict`).

No PICT source code is used; only its documented public grammar is mirrored.
"""

from __future__ import annotations

import json
import re
from typing import Dict, List

from ..constraints import Condition, ForbiddenCombination, IfThen
from ..constraints.condition import EQ, IN, NE
from .parameter import Parameter
from .sut import SystemUnderTest

# [Param] <op> "value"   (op is = or <>); also [Param] IN {"a", "b"}
_COND_RE = re.compile(
    r'\[\s*(?P<param>[^\]]+?)\s*\]\s*'
    r'(?P<op><>|=|IN)\s*'
    r'(?P<rest>.+)',
    re.IGNORECASE,
)
_QUOTED_RE = re.compile(r'"([^"]*)"')


def load(path: str) -> SystemUnderTest:
    """Load a SUT model from a file, dispatching on extension."""
    with open(path, "r", encoding="utf-8") as fh:
        content = fh.read()
    if path.lower().endswith(".json"):
        return from_dict(json.loads(content))
    return from_text(content)


# ---------------------------------------------------------------------------
# Text format
# ---------------------------------------------------------------------------
def from_text(text: str) -> SystemUnderTest:
    sut = SystemUnderTest()
    constraint_lines: List[str] = []

    # First pass: parameters. Constraints are buffered so they can reference
    # parameters declared in any order.
    for raw in text.splitlines():
        line = _strip_comment(raw).strip()
        if not line:
            continue
        if _is_constraint_line(line):
            constraint_lines.append(line.rstrip(";").strip())
            continue
        name, _, values_part = line.partition(":")
        name = name.strip()
        values = [v.strip() for v in values_part.split(",") if v.strip()]
        if not name or not values:
            raise ValueError(f"Cannot parse parameter line: {raw!r}")
        sut.add_parameter(Parameter(name, values))

    # Second pass: constraints.
    for line in constraint_lines:
        sut.add_constraint(_parse_constraint(line))
    return sut


def _strip_comment(line: str) -> str:
    idx = line.find("#")
    return line if idx < 0 else line[:idx]


def _is_constraint_line(line: str) -> bool:
    upper = line.upper()
    return upper.startswith("IF ") or upper.startswith("FORBID ") or "[" in line


def _parse_constraint(line: str):
    upper = line.upper()
    if upper.startswith("IF "):
        return _parse_ifthen(line)
    if upper.startswith("FORBID "):
        line = line[len("FORBID "):].strip()
    return _parse_forbidden(line)


def _parse_ifthen(line: str) -> IfThen:
    # Drop the leading IF, then split on the first standalone THEN.
    body = re.sub(r"^IF\b", "", line, flags=re.IGNORECASE).strip()
    parts = re.split(r"\bTHEN\b", body, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) != 2:
        raise ValueError(f"IF constraint missing THEN: {line!r}")
    antecedent = _parse_conditions(parts[0])
    consequent = _parse_conditions(parts[1])
    return IfThen(antecedent, consequent)


def _parse_forbidden(line: str) -> ForbiddenCombination:
    conditions = _parse_conditions(line)
    mapping: Dict[str, str] = {}
    for cond in conditions:
        if cond.operator != EQ:
            raise ValueError(
                f"Forbidden combination supports only '=' conditions; "
                f"use IF/THEN for {cond}. In: {line!r}"
            )
        (value,) = tuple(cond.values)
        mapping[cond.parameter] = value
    return ForbiddenCombination(mapping)


def _split_conjuncts(segment: str) -> List[str]:
    """Split a conjunction on top-level ``,`` / ``AND`` separators.

    Commas inside a ``{...}`` value set (e.g. ``IN {"a", "b"}``) and inside
    quotes are NOT separators, so set-membership conditions survive intact.
    """
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    in_quote = False
    i = 0
    while i < len(segment):
        ch = segment[i]
        if ch == '"':
            in_quote = not in_quote
            buf.append(ch)
        elif not in_quote and ch == "{":
            depth += 1
            buf.append(ch)
        elif not in_quote and ch == "}":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif not in_quote and depth == 0 and ch == ",":
            parts.append("".join(buf))
            buf = []
        elif (
            not in_quote
            and depth == 0
            and segment[i : i + 3].upper() == "AND"
            and (i == 0 or not segment[i - 1].isalnum())
            and (i + 3 >= len(segment) or not segment[i + 3].isalnum())
        ):
            parts.append("".join(buf))
            buf = []
            i += 3
            continue
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def _parse_conditions(segment: str) -> List[Condition]:
    """Parse a conjunction of conditions separated by ``AND`` or commas."""
    conditions: List[Condition] = [_parse_condition(chunk) for chunk in _split_conjuncts(segment)]
    if not conditions:
        raise ValueError(f"No conditions found in: {segment!r}")
    return conditions


def _parse_condition(text: str) -> Condition:
    m = _COND_RE.match(text.strip())
    if not m:
        raise ValueError(f"Cannot parse condition: {text!r}")
    param = m.group("param").strip()
    op = m.group("op").upper()
    rest = m.group("rest").strip()
    if op == IN:
        values = _QUOTED_RE.findall(rest)
        if not values:
            raise ValueError(f"IN condition needs a {{\"a\", \"b\"}} value set: {text!r}")
        return Condition.in_(param, values)
    quoted = _QUOTED_RE.findall(rest)
    value = quoted[0] if quoted else rest.strip().strip('"')
    if op == EQ:
        return Condition.eq(param, value)
    return Condition.ne(param, value)  # NE


# ---------------------------------------------------------------------------
# JSON format
# ---------------------------------------------------------------------------
def from_dict(data: dict) -> SystemUnderTest:
    sut = SystemUnderTest(name=data.get("name", "SUT"))
    for p in data.get("parameters", []):
        sut.add_parameter(Parameter(p["name"], [str(v) for v in p["values"]]))
    for c in data.get("constraints", []):
        sut.add_constraint(_constraint_from_dict(c))
    return sut


def _constraint_from_dict(c: dict):
    ctype = c.get("type", "").lower()
    if ctype == "forbidden":
        return ForbiddenCombination({k: str(v) for k, v in c["mapping"].items()})
    if ctype in ("ifthen", "if_then", "dependency"):
        ante = [_cond_from_dict(d) for d in c["if"]]
        cons = [_cond_from_dict(d) for d in c["then"]]
        return IfThen(ante, cons)
    raise ValueError(f"Unknown constraint type: {ctype!r}")


def _cond_from_dict(d: dict) -> Condition:
    op = d.get("op", "=")
    param = d["param"]
    if op.upper() == IN:
        return Condition.in_(param, [str(v) for v in d["values"]])
    if op == NE or op.upper() == "NE":
        return Condition.ne(param, str(d["value"]))
    return Condition.eq(param, str(d["value"]))
