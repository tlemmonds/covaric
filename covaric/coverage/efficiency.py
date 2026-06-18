"""Efficiency / value-add metrics for a generated suite.

Quantifies the central combinatorial-testing value proposition — *more coverage
in fewer tests* — directly from Covaric's own engine: how small the covering
array is versus exhaustive testing, the interaction coverage it achieves, how
many interactions each test exercises (diversity, not repetition), and the
test-count cost at each interaction strength.

The numbers are all computed here from the user's model; none are taken from any
third-party source. (The framing was informed at a conceptual level by public
combinatorial-testing writing — see README PROVENANCE — but the math is ours,
grounded in the covering-array and coverage definitions of Kuhn, Kacker & Lei.)
"""

from __future__ import annotations

from math import comb
from typing import Iterable

from ..model.sut import SystemUnderTest

Assignment = dict


def _humanize(n: int) -> str:
    if n < 10_000_000:
        return f"{n:,}"
    return f"{float(n):.2e}"


def efficiency_stats(
    sut: SystemUnderTest,
    tests: Iterable[Assignment],
    strength: int,
    interactions_total: int,
    interactions_covered: int,
) -> dict:
    """Compute the efficiency payload for a suite of ``tests`` at ``strength``."""
    # Lazily import to keep the module dependency-light at load time.
    from ..engine import generate

    n = sut.arity
    test_list = list(tests)
    num_tests = len(test_list)

    exhaustive = 1
    for p in sut.parameters:
        exhaustive *= p.cardinality

    reduction = (1.0 - num_tests / float(exhaustive)) * 100.0 if exhaustive else 0.0

    # Covering-array size at each strength (the cost/coverage tradeoff). Capped so
    # a single request never runs away; always include the current strength.
    top = min(n, max(4, strength)) if n else 0
    by_strength = []
    for k in range(1, top + 1):
        count = num_tests if k == strength else len(generate(sut, k))
        by_strength.append({"t": k, "tests": count})

    return {
        "strength": strength,
        "num_tests": num_tests,
        # exhaustive can exceed JS's safe-integer range, so ship it as a string
        # plus a humanized display; reduction is computed server-side.
        "exhaustive": str(exhaustive),
        "exhaustive_display": _humanize(exhaustive),
        "reduction_percent": round(reduction, 1),
        "coverage_percent": round(100.0 * interactions_covered / interactions_total, 1)
        if interactions_total
        else 100.0,
        "interactions_total": interactions_total,
        "interactions_per_test": round(interactions_covered / num_tests, 1) if num_tests else 0,
        "interactions_per_test_max": comb(n, strength) if n >= strength else 0,
        "by_strength": by_strength,
    }
