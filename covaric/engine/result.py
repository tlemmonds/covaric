"""Covering-array result container."""

from __future__ import annotations

from typing import Dict, Iterator, List

Assignment = Dict[str, str]


class TestSet:
    """An ordered set of generated test cases (a covering array).

    Each test is an :class:`Assignment` (parameter name -> value). The object
    knows the parameter order so it can render itself as a table for exporters
    and reports.
    """

    def __init__(
        self,
        tests: List[Assignment],
        parameter_names: List[str],
        strength: int,
        seed_count: int = 0,
    ):
        self.tests: List[Assignment] = tests
        self.parameter_names: List[str] = list(parameter_names)
        self.strength: int = strength
        # The first ``seed_count`` tests are must-run (seeded) scenarios, emitted
        # first in the order they were supplied.
        self.seed_count: int = seed_count

    def __len__(self) -> int:
        return len(self.tests)

    def __iter__(self) -> Iterator[Assignment]:
        return iter(self.tests)

    def __getitem__(self, i: int) -> Assignment:
        return self.tests[i]

    @property
    def header(self) -> List[str]:
        return list(self.parameter_names)

    def rows(self) -> List[List[str]]:
        """Tests as a list of value-rows aligned to :attr:`parameter_names`."""
        return [[test[name] for name in self.parameter_names] for test in self.tests]

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"TestSet(strength={self.strength}, tests={len(self.tests)}, params={len(self.parameter_names)})"
