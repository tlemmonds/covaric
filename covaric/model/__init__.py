"""Covaric model layer: parameters and the system under test.

See Kuhn, Kacker & Lei, "Introduction to Combinatorial Testing" for the
parameter / value / covering-array vocabulary used throughout.
"""

from .parameter import Parameter
from .sut import Assignment, SystemUnderTest

__all__ = ["Parameter", "SystemUnderTest", "Assignment"]
