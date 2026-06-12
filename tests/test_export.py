import ast

from covaric.engine import generate
from covaric.export import to_gherkin, to_gherkin_outline, to_pytest
from covaric.model import Parameter, SystemUnderTest


def sample():
    sut = SystemUnderTest(
        "s",
        [Parameter.of("OS", ["Win", "Mac"]), Parameter.of("Browser", ["Chrome", "Firefox"])],
    )
    return generate(sut, 2)


def test_gherkin_has_one_scenario_per_test():
    ts = sample()
    feature = to_gherkin(ts, "Demo")
    assert feature.startswith("Feature: Demo")
    assert feature.count("Scenario:") == len(ts)
    assert feature.count("Given OS is") == len(ts)
    assert "When the system under test is exercised" in feature
    assert "Then the expected behavior is observed" in feature


def test_gherkin_outline_has_examples_table():
    ts = sample()
    feature = to_gherkin_outline(ts, "Demo")
    assert "Scenario Outline:" in feature
    assert "Examples:" in feature
    # header row + one row per test
    table_rows = [ln for ln in feature.splitlines() if ln.strip().startswith("|")]
    assert len(table_rows) == len(ts) + 1


def test_pytest_scaffold_is_valid_python_and_parametrized():
    ts = sample()
    module = to_pytest(ts)
    tree = ast.parse(module)  # must be syntactically valid
    assert "pytest.mark.parametrize" in module
    assert module.count("{") >= len(ts)
    # The CASES list literal should have exactly len(ts) dict entries.
    namespace: dict = {}
    # Strip the decorator/test so we can exec just the data safely.
    data_part = module.split("@pytest.mark.parametrize")[0]
    exec(data_part.replace("import pytest", ""), namespace)
    assert len(namespace["CASES"]) == len(ts)
    assert len(namespace["CASE_IDS"]) == len(ts)
