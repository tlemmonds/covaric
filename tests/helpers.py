"""Shared test helpers."""

from __future__ import annotations

from itertools import combinations, product
from typing import Dict, List

from covaric.model import SystemUnderTest

Assignment = Dict[str, str]


def missing_t_way(sut: SystemUnderTest, tests: List[Assignment], t: int) -> List[dict]:
    """Brute-force list of valid t-way interactions not covered by ``tests``.

    Independent of covaric.coverage so the tests cross-check the engine against
    a from-scratch oracle rather than against Covaric's own measurement code.
    """
    names = sut.parameter_names
    n = len(names)
    missing = []
    for idxs in combinations(range(n), t):
        for values in product(*(sut.parameters[k].values for k in idxs)):
            assignment = {names[idxs[m]]: values[m] for m in range(t)}
            if not sut.is_consistent(assignment):
                continue  # invalid interaction: not required
            covered = any(
                all(test[names[idxs[m]]] == values[m] for m in range(t)) for test in tests
            )
            if not covered:
                missing.append(assignment)
    return missing


def constraint_violations(sut: SystemUnderTest, tests: List[Assignment]) -> List[Assignment]:
    """Tests that violate any constraint (should always be empty)."""
    return [t for t in tests if not sut.is_consistent(t)]
