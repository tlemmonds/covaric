"""Constraint base class.

A constraint prunes the space of legal tests. Following the NIST ACTS model,
Covaric treats constraints as *exclusion* rules: a constraint identifies
assignments that must never appear in the generated suite. Two concrete forms
are provided (see this package): an explicit forbidden combination and an
``IF ... THEN ...`` dependency.

The key contract is :meth:`Constraint.is_violated`, which must return ``True``
**only** when a (possibly partial) assignment *definitely* breaks the rule —
i.e. every parameter the rule needs to make that judgement is already bound.
This monotonicity (an unbroken partial assignment can never retroactively
become "already broken" by binding fewer parameters) lets the engine grow tests
one value at a time and prune as soon as a violation is certain.
"""

from __future__ import annotations

import abc
from typing import Dict, List

Assignment = Dict[str, str]


class Constraint(abc.ABC):
    """Abstract exclusion rule over an assignment of parameter -> value."""

    @abc.abstractmethod
    def is_violated(self, assignment: Assignment) -> bool:
        """Return True iff ``assignment`` definitely violates this constraint."""

    @abc.abstractmethod
    def parameters(self) -> List[str]:
        """Names of every parameter referenced by this constraint."""

    def is_satisfied(self, assignment: Assignment) -> bool:
        """Convenience inverse of :meth:`is_violated`."""
        return not self.is_violated(assignment)
