"""IPOG: a general strategy for t-way test generation.

This is a direct implementation of the **IPOG-Test** algorithm from:

    Lei, Kacker, Kuhn, Okun & Lawrence,
    "IPOG: A General Strategy for T-Way Software Testing", ECBS 2007.

IPOG ("In-Parameter-Order, General") builds a t-way covering array
incrementally. It fully covers the first ``t`` parameters, then for each
remaining parameter P_i it performs:

* **Horizontal growth** — extend every existing test with a value for P_i,
  greedily choosing the value that covers the most still-uncovered t-way
  combinations involving P_i.
* **Vertical growth** — for each t-way combination still uncovered, either fold
  it into an existing test that has compatible / don't-care slots, or append a
  new test for it.

Constraint handling follows the NIST ACTS exclusion model: any candidate
combination or extension that the SUT reports inconsistent is skipped, so every
emitted test is valid and only *valid* t-way combinations are ever targeted.
Unbound slots ("don't cares", represented as ``None``) are filled at the end
with any constraint-consistent value.
"""

from __future__ import annotations

from itertools import combinations, product
from typing import Dict, List, Optional, Sequence, Set, Tuple

from ..model.sut import SystemUnderTest
from .result import TestSet

# A partially-built test: a list aligned to the parameter order, where a slot
# is either a chosen value (str) or DONT_CARE (not yet bound).
DONT_CARE = None
Row = List[Optional[str]]

# A target t-way combination: (tuple of parameter indices, tuple of values).
Target = Tuple[Tuple[int, ...], Tuple[str, ...]]


def generate(sut: SystemUnderTest, strength: int = 2) -> TestSet:
    """Generate a ``strength``-way covering array for ``sut`` honoring constraints."""
    t = strength
    params = sut.parameters
    n = len(params)
    names = [p.name for p in params]

    if t < 1:
        raise ValueError("strength must be >= 1")
    if n == 0:
        return TestSet([], names, t)

    # If the strength meets or exceeds the parameter count, the covering array
    # is just the (constraint-filtered) exhaustive cartesian product.
    if t >= n:
        tests = _exhaustive(sut)
        return TestSet(tests, names, t)

    # --- Step 1: seed with all consistent combinations of the first t params.
    rows: List[Row] = []
    for value_tuple in product(*(params[j].values for j in range(t))):
        assignment = {names[j]: value_tuple[j] for j in range(t)}
        if sut.is_consistent(assignment):
            row: Row = [DONT_CARE] * n
            for j in range(t):
                row[j] = value_tuple[j]
            rows.append(row)

    # --- Step 2: grow one parameter at a time.
    for i in range(t, n):
        targets = _targets_for(sut, i, t)

        # Horizontal growth: assign P_i to every existing test.
        for row in rows:
            best_value: Optional[str] = None
            best_cover: Set[Target] = set()
            best_count = -1
            for v in params[i].values:
                assignment = _assignment(row, names)
                assignment[names[i]] = v
                if not sut.is_consistent(assignment):
                    continue
                cover = _covered_by_value(row, i, v, targets)
                if len(cover) > best_count:
                    best_count = len(cover)
                    best_value = v
                    best_cover = cover
            if best_value is not None:
                row[i] = best_value
                targets -= best_cover
            # else: no consistent value for P_i in this test; leave DONT_CARE
            # and let the final fill pass resolve it.

        # Vertical growth: cover what horizontal growth missed.
        for target in list(targets):
            if _already_covered(rows, target):
                continue
            placed = False
            for row in rows:
                if _compatible(row, target) and _consistent_with(sut, row, names, target):
                    _apply(row, target)
                    placed = True
                    break
            if not placed:
                new_row: Row = [DONT_CARE] * n
                _apply(new_row, target)
                # Targets are pre-filtered for consistency, so the new row is
                # valid by construction; guard anyway for safety.
                if sut.is_consistent(_assignment(new_row, names)):
                    rows.append(new_row)

    # --- Step 3: fill any remaining don't-cares with a consistent value.
    for row in rows:
        _fill_dont_cares(sut, row, names)

    tests = [_assignment(row, names) for row in rows]
    return TestSet(tests, names, t)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _exhaustive(sut: SystemUnderTest) -> List[Dict[str, str]]:
    names = [p.name for p in sut.parameters]
    out: List[Dict[str, str]] = []
    for value_tuple in product(*(p.values for p in sut.parameters)):
        assignment = dict(zip(names, value_tuple))
        if sut.is_consistent(assignment):
            out.append(assignment)
    return out


def _assignment(row: Row, names: Sequence[str]) -> Dict[str, str]:
    """Bound slots of ``row`` as a name -> value dict (don't-cares omitted)."""
    return {names[k]: row[k] for k in range(len(row)) if row[k] is not DONT_CARE}


def _targets_for(sut: SystemUnderTest, i: int, t: int) -> Set[Target]:
    """All consistent t-way combinations that involve parameter ``i``.

    Each target picks ``t-1`` parameters from indices ``0..i-1`` together with
    ``i`` itself, then every value tuple over those parameters that the SUT
    considers consistent.
    """
    params = sut.parameters
    names = [p.name for p in params]
    targets: Set[Target] = set()
    for combo in combinations(range(i), t - 1):
        idxs: Tuple[int, ...] = combo + (i,)
        for values in product(*(params[k].values for k in idxs)):
            assignment = {names[idxs[m]]: values[m] for m in range(len(idxs))}
            if sut.is_consistent(assignment):
                targets.add((idxs, values))
    return targets


def _covered_by_value(row: Row, i: int, v: str, targets: Set[Target]) -> Set[Target]:
    """Targets covered if slot ``i`` of ``row`` is set to ``v``."""
    covered: Set[Target] = set()
    for target in targets:
        idxs, values = target
        ok = True
        for idx, val in zip(idxs, values):
            current = v if idx == i else row[idx]
            if current != val:  # DONT_CARE (None) never equals a required value
                ok = False
                break
        if ok:
            covered.add(target)
    return covered


def _already_covered(rows: List[Row], target: Target) -> bool:
    idxs, values = target
    for row in rows:
        if all(row[idx] == val for idx, val in zip(idxs, values)):
            return True
    return False


def _compatible(row: Row, target: Target) -> bool:
    """True if ``target`` can be laid onto ``row`` without overwriting a value."""
    idxs, values = target
    for idx, val in zip(idxs, values):
        if row[idx] is not DONT_CARE and row[idx] != val:
            return False
    return True


def _consistent_with(sut: SystemUnderTest, row: Row, names: Sequence[str], target: Target) -> bool:
    assignment = _assignment(row, names)
    idxs, values = target
    for idx, val in zip(idxs, values):
        assignment[names[idx]] = val
    return sut.is_consistent(assignment)


def _apply(row: Row, target: Target) -> None:
    idxs, values = target
    for idx, val in zip(idxs, values):
        row[idx] = val


def _fill_dont_cares(sut: SystemUnderTest, row: Row, names: Sequence[str]) -> None:
    for idx in range(len(row)):
        if row[idx] is not DONT_CARE:
            continue
        assignment = _assignment(row, names)
        chosen: Optional[str] = None
        for v in sut.parameters[idx].values:
            assignment[names[idx]] = v
            if sut.is_consistent(assignment):
                chosen = v
                break
        # Fall back to the first value if the model is over-constrained; this
        # keeps the row complete (coverage measurement will reflect any gap).
        row[idx] = chosen if chosen is not None else sut.parameters[idx].values[0]
