"""Engine tests: the core deliverable is pairwise completeness + constraints."""

import pytest

from covaric.constraints import Condition, ForbiddenCombination, IfThen
from covaric.engine import generate
from covaric.model import Parameter, SystemUnderTest

from .helpers import constraint_violations, missing_t_way


def make_model(num_params, num_values, prefix="P"):
    params = [
        Parameter.of(f"{prefix}{i}", [f"{prefix}{i}v{j}" for j in range(num_values)])
        for i in range(num_params)
    ]
    return SystemUnderTest("model", params)


def test_pairwise_completeness_4x3():
    """The headline guarantee: every pair is covered on a 4-param x 3-value model."""
    sut = make_model(4, 3)
    ts = generate(sut, 2)
    assert missing_t_way(sut, list(ts), 2) == []
    # An exhaustive suite would be 3**4 = 81 tests; pairwise must be far smaller.
    assert len(ts) < 81
    # Lower bound for pairwise of two 3-value params is 9.
    assert len(ts) >= 9


def test_pairwise_completeness_mixed_cardinality():
    sut = SystemUnderTest(
        "mixed",
        [
            Parameter.of("A", ["a1", "a2", "a3", "a4"]),
            Parameter.of("B", ["b1", "b2"]),
            Parameter.of("C", ["c1", "c2", "c3"]),
            Parameter.of("D", ["d1", "d2"]),
            Parameter.of("E", ["e1", "e2", "e3"]),
        ],
    )
    ts = generate(sut, 2)
    assert missing_t_way(sut, list(ts), 2) == []


def test_three_way_completeness():
    sut = make_model(5, 3)
    ts = generate(sut, 3)
    assert missing_t_way(sut, list(ts), 3) == []


def test_single_strength_covers_every_value():
    sut = make_model(4, 3)
    ts = generate(sut, 1)
    assert missing_t_way(sut, list(ts), 1) == []


def test_strength_equal_to_param_count_is_exhaustive():
    sut = make_model(3, 2)  # 2**3 = 8 combinations
    ts = generate(sut, 3)
    assert len(ts) == 8
    assert missing_t_way(sut, list(ts), 3) == []


def test_constraints_are_honored_and_still_complete():
    sut = SystemUnderTest(
        "web",
        [
            Parameter.of("OS", ["Windows", "macOS", "Linux"]),
            Parameter.of("Browser", ["Chrome", "Firefox", "Safari"]),
            Parameter.of("Payment", ["Card", "PayPal", "Crypto"]),
        ],
    )
    sut.add_constraint(IfThen([Condition.eq("OS", "Windows")], [Condition.ne("Browser", "Safari")]))
    sut.add_constraint(ForbiddenCombination({"Payment": "Crypto", "OS": "macOS"}))

    ts = generate(sut, 2)
    tests = list(ts)
    # No test may violate a constraint.
    assert constraint_violations(sut, tests) == []
    # Specifically the forbidden / dependency combinations never appear.
    assert not any(t["OS"] == "Windows" and t["Browser"] == "Safari" for t in tests)
    assert not any(t["Payment"] == "Crypto" and t["OS"] == "macOS" for t in tests)
    # Every *valid* pair is still covered.
    assert missing_t_way(sut, tests, 2) == []


def test_empty_and_trivial_models():
    assert list(generate(SystemUnderTest("empty"), 2)) == []
    sut = SystemUnderTest("one", [Parameter.of("A", ["a1", "a2"])])
    ts = generate(sut, 2)  # t > n falls back to exhaustive over the single param
    assert {t["A"] for t in ts} == {"a1", "a2"}


def test_invalid_strength_rejected():
    with pytest.raises(ValueError):
        generate(make_model(3, 2), 0)
