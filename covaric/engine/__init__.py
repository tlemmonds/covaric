"""Covaric engine: the IPOG t-way covering-array generator.

Implements the IPOG-Test algorithm of Lei et al. (ECBS 2007). See
:mod:`covaric.engine.ipog`.
"""

from .ipog import generate
from .result import TestSet

__all__ = ["generate", "TestSet"]
