"""t-way coverage measurement.

Given a SUT and a set of tests, compute exactly which valid t-way interactions
are covered. The definition of coverage follows Kuhn, Kacker & Lei: a t-way
interaction is a choice of values for some t parameters; a test *covers* it if
the test assigns those values; the suite covers it if any test does. Only
*valid* interactions (those the constraints permit) are counted toward the
denominator — there is no credit, and no penalty, for impossible combinations.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product
from typing import Dict, Iterable, List, Sequence, Set, Tuple

from ..model.sut import SystemUnderTest

Assignment = Dict[str, str]
# An interaction: (tuple of parameter indices, tuple of values).
Interaction = Tuple[Tuple[int, ...], Tuple[str, ...]]


def all_interactions(sut: SystemUnderTest, t: int) -> Set[Interaction]:
    """Every constraint-valid t-way interaction over the SUT."""
    params = sut.parameters
    names = [p.name for p in params]
    n = len(params)
    if t > n:
        raise ValueError(f"strength {t} exceeds parameter count {n}")
    out: Set[Interaction] = set()
    for idxs in combinations(range(n), t):
        for values in product(*(params[k].values for k in idxs)):
            assignment = {names[idxs[m]]: values[m] for m in range(t)}
            if sut.is_consistent(assignment):
                out.add((idxs, values))
    return out


def covered_interactions(
    sut: SystemUnderTest, tests: Iterable[Assignment], t: int
) -> Set[Interaction]:
    """The valid t-way interactions actually covered by ``tests``."""
    names = [p.name for p in sut.parameters]
    targets = all_interactions(sut, t)
    covered: Set[Interaction] = set()
    test_list = list(tests)
    for interaction in targets:
        idxs, values = interaction
        for test in test_list:
            if all(test.get(names[idx]) == val for idx, val in zip(idxs, values)):
                covered.add(interaction)
                break
    return covered


@dataclass
class CoverageReport:
    """Result of a t-way coverage measurement."""

    strength: int
    parameter_names: List[str]
    total: int
    covered_count: int
    missing: List[Interaction]
    num_tests: int

    @property
    def percent(self) -> float:
        if self.total == 0:
            return 100.0
        return 100.0 * self.covered_count / self.total

    def missing_human(self) -> List[str]:
        """Missing interactions rendered as ``A=a1 & B=b2`` strings."""
        out = []
        for idxs, values in self.missing:
            out.append(
                " & ".join(f"{self.parameter_names[idx]}={val}" for idx, val in zip(idxs, values))
            )
        return sorted(out)


def measure(sut: SystemUnderTest, tests: Iterable[Assignment], t: int = 2) -> CoverageReport:
    """Measure how much of the valid t-way space ``tests`` covers."""
    names = [p.name for p in sut.parameters]
    test_list = list(tests)
    targets = all_interactions(sut, t)
    covered = covered_interactions(sut, test_list, t)
    missing = sorted(targets - covered)
    return CoverageReport(
        strength=t,
        parameter_names=names,
        total=len(targets),
        covered_count=len(covered),
        missing=missing,
        num_tests=len(test_list),
    )
