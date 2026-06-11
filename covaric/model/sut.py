"""System Under Test (SUT) model.

A SUT bundles the ordered list of :class:`Parameter` objects with the set of
constraints that restrict which value combinations are valid. This is the
complete input to the IPOG engine and the coverage measurement.

The structure mirrors the conceptual model used by NIST ACTS and Microsoft
PICT: a flat list of parameters plus a separate list of constraint rules that
prune the space of legal tests.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional

from .parameter import Parameter

# A test case is a mapping from parameter name -> chosen value.
Assignment = Dict[str, str]


class SystemUnderTest:
    """An ordered collection of parameters plus constraints."""

    def __init__(
        self,
        name: str = "SUT",
        parameters: Optional[Iterable[Parameter]] = None,
        constraints: Optional[Iterable[object]] = None,
    ) -> None:
        self.name = name
        self.parameters: List[Parameter] = []
        self.constraints: List[object] = []  # constraints.base.Constraint instances
        self._index: Dict[str, int] = {}

        for p in parameters or []:
            self.add_parameter(p)
        for c in constraints or []:
            self.add_constraint(c)

    # -- parameters ---------------------------------------------------------
    def add_parameter(self, parameter: Parameter) -> "SystemUnderTest":
        if parameter.name in self._index:
            raise ValueError(f"Duplicate parameter name: {parameter.name!r}")
        self._index[parameter.name] = len(self.parameters)
        self.parameters.append(parameter)
        return self

    def parameter(self, name: str) -> Parameter:
        return self.parameters[self._index[name]]

    def index_of(self, name: str) -> int:
        return self._index[name]

    @property
    def parameter_names(self) -> List[str]:
        return [p.name for p in self.parameters]

    @property
    def arity(self) -> int:
        """Number of parameters."""
        return len(self.parameters)

    # -- constraints --------------------------------------------------------
    def add_constraint(self, constraint: object) -> "SystemUnderTest":
        # Validate that the constraint only references known parameters.
        applies = getattr(constraint, "parameters", None)
        if callable(applies):
            referenced = set(constraint.parameters())
            unknown = referenced - set(self._index)
            if unknown:
                raise ValueError(
                    f"Constraint references unknown parameter(s): {sorted(unknown)}"
                )
        self.constraints.append(constraint)
        return self

    # -- validity -----------------------------------------------------------
    def is_consistent(self, assignment: Assignment) -> bool:
        """True if ``assignment`` (possibly partial) violates no constraint.

        A constraint can only *definitely* be violated once all the parameters
        it references are bound, so partial assignments are conservatively
        treated as consistent until proven otherwise. This monotonic property
        is what lets the IPOG engine extend tests value-by-value safely.
        """
        for c in self.constraints:
            if c.is_violated(assignment):
                return False
        return True

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return (
            f"SystemUnderTest(name={self.name!r}, "
            f"parameters={self.arity}, constraints={len(self.constraints)})"
        )
