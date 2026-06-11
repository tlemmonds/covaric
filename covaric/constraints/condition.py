"""Atomic conditions used to build dependency constraints.

A :class:`Condition` is a single predicate over one parameter, e.g.
``[OS] = "Windows"`` or ``[Browser] <> "Safari"``. Conditions evaluate to a
three-valued result against a (possibly partial) assignment:

* ``True``  — the parameter is bound and the predicate holds,
* ``False`` — the parameter is bound and the predicate fails,
* ``None``  — the parameter is unbound, so the predicate is *undetermined*.

The three-valued logic is what makes constraint checking correct on partial
assignments: we only ever forbid a test once a rule is *determined* to be
broken. This mirrors the value-expression operators (``=``, ``<>``, ``IN``)
exposed by the public PICT model grammar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, Optional, Sequence

Assignment = Dict[str, str]

EQ = "="
NE = "<>"
IN = "IN"

_OPERATORS = (EQ, NE, IN)


@dataclass(frozen=True)
class Condition:
    """A single ``parameter <op> value`` predicate."""

    parameter: str
    operator: str
    # For EQ/NE this is a single value; for IN it is a set of allowed values.
    values: FrozenSet[str]

    def __post_init__(self) -> None:
        if self.operator not in _OPERATORS:
            raise ValueError(f"Unknown operator {self.operator!r}; expected one of {_OPERATORS}")
        if not self.values:
            raise ValueError("Condition must reference at least one value")
        if self.operator in (EQ, NE) and len(self.values) != 1:
            raise ValueError(f"Operator {self.operator!r} takes exactly one value")

    # -- builders -----------------------------------------------------------
    @classmethod
    def eq(cls, parameter: str, value: str) -> "Condition":
        return cls(parameter, EQ, frozenset({str(value)}))

    @classmethod
    def ne(cls, parameter: str, value: str) -> "Condition":
        return cls(parameter, NE, frozenset({str(value)}))

    @classmethod
    def in_(cls, parameter: str, values: Sequence[str]) -> "Condition":
        return cls(parameter, IN, frozenset(str(v) for v in values))

    # -- evaluation ---------------------------------------------------------
    def evaluate(self, assignment: Assignment) -> Optional[bool]:
        """Three-valued evaluation; ``None`` when the parameter is unbound."""
        if self.parameter not in assignment:
            return None
        actual = assignment[self.parameter]
        if self.operator == EQ:
            return actual in self.values
        if self.operator == NE:
            return actual not in self.values
        # IN
        return actual in self.values

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        if self.operator == IN:
            inner = ", ".join(f'"{v}"' for v in sorted(self.values))
            return f"[{self.parameter}] IN {{{inner}}}"
        (value,) = tuple(self.values)
        return f'[{self.parameter}] {self.operator} "{value}"'
