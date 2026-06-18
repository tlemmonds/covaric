"""Human-readable coverage reporting, including the green/red interaction matrix.

For pairwise (t=2) coverage the most useful artifact is an *interaction matrix*:
for each pair of parameters, a grid of value-vs-value cells marked

* ``+`` green  — covered by the suite,
* ``-`` red    — a valid pair that is **not** covered,
* ``.`` grey   — an invalid pair (excluded by a constraint).

This is the green/red matrix described in the NIST combinatorial-testing
material; it makes coverage holes immediately visible.
"""

from __future__ import annotations

from itertools import combinations
from typing import Dict, Iterable, List

from ..model.sut import SystemUnderTest
from .measure import CoverageReport, covered_interactions, measure

Assignment = Dict[str, str]

# ANSI colors (only emitted when color=True).
_GREEN = "\033[32m"
_RED = "\033[31m"
_GREY = "\033[90m"
_RESET = "\033[0m"


def render_summary(report: CoverageReport, max_missing: int = 20) -> str:
    """One-paragraph text summary of a coverage measurement."""
    lines = [
        f"{report.strength}-way coverage: "
        f"{report.covered_count}/{report.total} interactions "
        f"({report.percent:.1f}%) across {report.num_tests} tests",
    ]
    if report.missing:
        human = report.missing_human()
        lines.append(f"Uncovered interactions ({len(human)}):")
        for item in human[:max_missing]:
            lines.append(f"  - {item}")
        if len(human) > max_missing:
            lines.append(f"  ... and {len(human) - max_missing} more")
    else:
        lines.append("All valid interactions covered.")
    return "\n".join(lines)


def render_pair_matrix(
    sut: SystemUnderTest,
    tests: Iterable[Assignment],
    color: bool = True,
) -> str:
    """Render the green/red pairwise interaction matrix for every parameter pair."""
    test_list = list(tests)
    names = sut.parameter_names
    covered = covered_interactions(sut, test_list, 2)
    covered_set = set(covered)

    def cell(idx_a: int, va: str, idx_b: int, vb: str) -> str:
        # interactions store indices in ascending order
        lo, hi = (idx_a, idx_b) if idx_a < idx_b else (idx_b, idx_a)
        lo_v, hi_v = (va, vb) if idx_a < idx_b else (vb, va)
        assignment = {names[lo]: lo_v, names[hi]: hi_v}
        valid = sut.is_consistent(assignment)
        interaction = ((lo, hi), (lo_v, hi_v))
        if not valid:
            return _paint(".", _GREY, color)
        if interaction in covered_set:
            return _paint("+", _GREEN, color)
        return _paint("-", _RED, color)

    blocks: List[str] = []
    n = len(names)
    for a, b in combinations(range(n), 2):
        pa, pb = sut.parameters[a], sut.parameters[b]
        width = max((len(v) for v in pb.values), default=1)
        rowlabel_w = max((len(v) for v in pa.values), default=1)
        header = " " * (rowlabel_w + 2) + "  ".join(v.rjust(width) for v in pb.values)
        block_lines = [f"{names[a]} x {names[b]}", header]
        for va in pa.values:
            cells = "  ".join(cell(a, va, b, vb).rjust(width) for vb in pb.values)
            block_lines.append(f"{va.ljust(rowlabel_w)}  {cells}")
        blocks.append("\n".join(block_lines))

    legend = _legend(color)
    return "\n\n".join(blocks) + "\n\n" + legend


def pair_matrix_data(sut: SystemUnderTest, tests: Iterable[Assignment]) -> list:
    """Structured (JSON-friendly) pairwise interaction matrix.

    Returns one grid per parameter pair::

        {"param_a", "param_b", "values_a", "values_b",
         "cells": [[state, ...], ...]}   # state: covered | uncovered | excluded

    The front-end renders these directly as colored grids; this keeps the visual
    matrix logic on the server (single source of truth) and the client trivial.
    """
    test_list = list(tests)
    names = sut.parameter_names
    covered_set = set(covered_interactions(sut, test_list, 2))
    grids = []
    for a, b in combinations(range(len(names)), 2):
        pa, pb = sut.parameters[a], sut.parameters[b]
        cells = []
        for va in pa.values:
            row = []
            for vb in pb.values:
                assignment = {names[a]: va, names[b]: vb}
                if not sut.is_consistent(assignment):
                    row.append("excluded")
                elif ((a, b), (va, vb)) in covered_set:
                    row.append("covered")
                else:
                    row.append("uncovered")
            cells.append(row)
        grids.append(
            {
                "param_a": names[a],
                "param_b": names[b],
                "values_a": list(pa.values),
                "values_b": list(pb.values),
                "cells": cells,
            }
        )
    return grids


def combined_coverage_matrix(sut: SystemUnderTest, tests: Iterable[Assignment]) -> dict:
    """One combined pairwise coverage matrix with per-cell drill-down data.

    Lays every value of parameters ``P0..P(n-2)`` down the rows and every value
    of ``P1..P(n-1)`` across the columns, so each filled cell is the intersection
    of a value from an earlier parameter with a value from a later one (the
    upper-triangular pairing; lower/diagonal cells are ``None``).

    Each filled cell records whether the pair is constraint-*valid* and the
    1-based indices of the tests that cover it (in test order). From those index
    lists the client derives everything else — covered/uncovered state, a
    coverage-count heatmap, the "which test first covers this pair" drill-down,
    and the cumulative coverage at any point in a test-by-test slider — without
    another round trip. ``pair_stats`` gives per-parameter-pair coverage %.

    This is the data behind the interactive coverage-matrix UI (see the UI
    disclosure in README PROVENANCE); the computation itself is Covaric's own.
    """
    test_list = list(tests)
    params = sut.parameters
    names = sut.parameter_names
    n = len(params)

    row_axis = [
        {"param": names[pi], "param_index": pi, "value": v}
        for pi in range(0, max(n - 1, 0))
        for v in params[pi].values
    ]
    col_axis = [
        {"param": names[pi], "param_index": pi, "value": v}
        for pi in range(1, n)
        for v in params[pi].values
    ]

    cells = []
    for r in row_axis:
        row_cells = []
        for c in col_axis:
            ai, va = r["param_index"], r["value"]
            bi, vb = c["param_index"], c["value"]
            if ai >= bi:
                row_cells.append(None)
                continue
            valid = sut.is_consistent({names[ai]: va, names[bi]: vb})
            covering = (
                [i + 1 for i, t in enumerate(test_list)
                 if t.get(names[ai]) == va and t.get(names[bi]) == vb]
                if valid else []
            )
            row_cells.append({"valid": valid, "tests": covering})
        cells.append(row_cells)

    pair_stats = []
    for a, b in combinations(range(n), 2):
        total = covered = 0
        for va in params[a].values:
            for vb in params[b].values:
                if sut.is_consistent({names[a]: va, names[b]: vb}):
                    total += 1
                    if any(t.get(names[a]) == va and t.get(names[b]) == vb for t in test_list):
                        covered += 1
        pair_stats.append(
            {
                "param_a": names[a],
                "param_b": names[b],
                "total": total,
                "covered": covered,
                "percent": round(100.0 * covered / total, 1) if total else 100.0,
            }
        )

    return {
        "num_tests": len(test_list),
        "row_axis": row_axis,
        "col_axis": col_axis,
        "cells": cells,
        "pair_stats": pair_stats,
    }


def full_report(
    sut: SystemUnderTest,
    tests: Iterable[Assignment],
    strength: int = 2,
    color: bool = True,
) -> str:
    """Summary + (for t=2) the green/red interaction matrix."""
    test_list = list(tests)
    rep = measure(sut, test_list, strength)
    parts = [render_summary(rep)]
    if strength == 2:
        parts.append("")
        parts.append("Interaction matrix:")
        parts.append(render_pair_matrix(sut, test_list, color=color))
    return "\n".join(parts)


def _paint(text: str, color_code: str, enabled: bool) -> str:
    if not enabled:
        return text
    return f"{color_code}{text}{_RESET}"


def _legend(color: bool) -> str:
    return (
        "Legend: "
        f"{_paint('+', _GREEN, color)} covered   "
        f"{_paint('-', _RED, color)} valid but uncovered   "
        f"{_paint('.', _GREY, color)} excluded by constraint"
    )
