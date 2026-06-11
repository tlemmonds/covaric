"""Covaric export layer: turn a covering array into test artifacts.

Exporters:
* :func:`to_gherkin` / :func:`to_gherkin_outline` — Cucumber/Behave feature files.
* :func:`to_pytest` — a skeletal parametrized pytest module.
"""

from .gherkin import to_gherkin, to_gherkin_outline
from .scaffold import to_pytest

__all__ = ["to_gherkin", "to_gherkin_outline", "to_pytest"]
