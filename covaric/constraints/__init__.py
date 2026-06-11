"""Covaric constraint layer.

Exclusion rules over the parameter space, modeled on the NIST ACTS constraint
handling and the public Microsoft PICT constraint grammar. Two concrete forms:
:class:`ForbiddenCombination` (explicit exclusion) and :class:`IfThen`
(dependency / implication), both built from atomic :class:`Condition` objects.
"""

from .base import Constraint
from .condition import EQ, IN, NE, Condition
from .dependency import IfThen
from .forbidden import ForbiddenCombination

__all__ = [
    "Constraint",
    "Condition",
    "EQ",
    "NE",
    "IN",
    "ForbiddenCombination",
    "IfThen",
]
