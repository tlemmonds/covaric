"""Covaric coverage layer: t-way coverage measurement and reporting.

Concepts follow Kuhn, Kacker & Lei, "Introduction to Combinatorial Testing":
count covered vs. total *valid* t-way interactions and visualize gaps with a
green/red interaction matrix.
"""

from .measure import (
    CoverageReport,
    all_interactions,
    covered_interactions,
    measure,
)
from .efficiency import efficiency_stats
from .report import (
    combined_coverage_matrix,
    full_report,
    pair_matrix_data,
    render_pair_matrix,
    render_summary,
)

__all__ = [
    "CoverageReport",
    "all_interactions",
    "covered_interactions",
    "measure",
    "render_summary",
    "render_pair_matrix",
    "pair_matrix_data",
    "combined_coverage_matrix",
    "efficiency_stats",
    "full_report",
]
