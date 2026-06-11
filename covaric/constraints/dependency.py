"""IF ... THEN ... dependency constraint.

A dependency says: when the antecedent conjunction holds, the consequent
conjunction must also hold. It is violated only when the antecedent is fully
*determined true* and some determined consequent conjunct is *false*. This is
the implication form of the public PICT constraint grammar
(``IF [A] = "x" THEN [B] <> "y";``).

Three-valued antecedent semantics:
* antecedent is **true**  iff every condition evaluates True,
* antecedent is **false** iff any condition evaluates False,
* otherwise antecedent is **undetermined** (some condition unbound) and the
  rule cannot yet fire.
"""

from __future__ import annotations

from typing import Dict, List, Sequence

from .base import Assignment, Constraint
from .condition import Condition


class IfThen(Constraint):
    """``IF <all antecedents> THEN <all consequents>`` implication rule."""

    def __init__(self, antecedent: Sequence[Condition], consequent: Sequence[Condition]):
        self.antecedent: List[Condition] = list(antecedent)
        self.consequent: List[Condition] = list(consequent)
        if not self.antecedent or not self.consequent:
            raise ValueError("IfThen requires at least one antecedent and one consequent")

    def parameters(self) -> List[str]:
        seen: List[str] = []
        for cond in (*self.antecedent, *self.consequent):
            if cond.parameter not in seen:
                seen.append(cond.parameter)
        return seen

    def _antecedent_holds(self, assignment: Assignment) -> bool:
        # True only when *every* antecedent condition is determined True.
        for cond in self.antecedent:
            if cond.evaluate(assignment) is not True:
                return False
        return True

    def _consequent_broken(self, assignment: Assignment) -> bool:
        # The consequent conjunction is broken iff some conjunct is determined
        # False. An unbound conjunct is not (yet) broken.
        for cond in self.consequent:
            if cond.evaluate(assignment) is False:
                return True
        return False

    def is_violated(self, assignment: Assignment) -> bool:
        return self._antecedent_holds(assignment) and self._consequent_broken(assignment)

    # -- ergonomic builders -------------------------------------------------
    @classmethod
    def build(
        cls,
        if_: Dict[str, str],
        then: Dict[str, str],
    ) -> "IfThen":
        """Build a simple equality-only rule from two ``name -> value`` dicts."""
        ante = [Condition.eq(k, v) for k, v in if_.items()]
        cons = [Condition.eq(k, v) for k, v in then.items()]
        return cls(ante, cons)

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        a = " AND ".join(str(c) for c in self.antecedent)
        c = " AND ".join(str(c) for c in self.consequent)
        return f"IF {a} THEN {c}"

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"IfThen(antecedent={self.antecedent!r}, consequent={self.consequent!r})"
