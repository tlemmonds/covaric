"""Parameter model.

A *parameter* (a.k.a. factor) is a single input dimension of the system under
test, taking one of a fixed, discrete set of *values* (a.k.a. levels). This is
the unit of a combinatorial model as defined in Kuhn, Kacker & Lei,
"Introduction to Combinatorial Testing".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Sequence


@dataclass(frozen=True)
class Parameter:
    """A named input dimension with a finite list of discrete values.

    Values are stored as strings (the canonical exchange form used by the model
    file and exporters). Duplicate values are rejected; a parameter must have at
    least one value to be useful in a covering array.
    """

    name: str
    values: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("Parameter name must be a non-empty string")
        if len(self.values) == 0:
            raise ValueError(f"Parameter {self.name!r} must have at least one value")
        if len(set(self.values)) != len(self.values):
            raise ValueError(f"Parameter {self.name!r} has duplicate values: {self.values}")

    @property
    def cardinality(self) -> int:
        """Number of distinct values (the parameter's domain size)."""
        return len(self.values)

    def index_of(self, value: str) -> int:
        return self.values.index(value)

    @classmethod
    def of(cls, name: str, values: Sequence) -> "Parameter":
        """Convenience constructor that coerces values to strings."""
        return cls(name=name, values=[str(v) for v in values])

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return f"{self.name}: {', '.join(self.values)}"
