"""Forbidden-combination constraint.

The simplest exclusion rule: a specific set of ``parameter = value`` bindings
that must never co-occur in a test. This is the explicit-exclusion form of the
NIST ACTS / PICT constraint model (PICT writes it as a negated conjunction).
"""

from __future__ import annotations

from typing import Dict, List

from .base import Assignment, Constraint


class ForbiddenCombination(Constraint):
    """Forbid an assignment that binds *all* of ``mapping`` to those values.

    Example: ``ForbiddenCombination({"Payment": "Crypto", "OS": "macOS"})``
    excludes any test where Payment is Crypto *and* OS is macOS.
    """

    def __init__(self, mapping: Dict[str, str]):
        if not mapping:
            raise ValueError("A forbidden combination must reference at least one parameter")
        self.mapping: Dict[str, str] = {k: str(v) for k, v in mapping.items()}

    def parameters(self) -> List[str]:
        return list(self.mapping)

    def is_violated(self, assignment: Assignment) -> bool:
        # Determined only when every referenced parameter is bound; violated
        # iff they all match the forbidden values.
        for name, forbidden_value in self.mapping.items():
            if name not in assignment:
                return False  # undetermined -> not (yet) violated
            if assignment[name] != forbidden_value:
                return False  # some binding differs -> rule does not fire
        return True

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        terms = ", ".join(f'[{k}] = "{v}"' for k, v in self.mapping.items())
        return f"FORBID {terms}"

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"ForbiddenCombination({self.mapping!r})"
