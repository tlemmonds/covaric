import pytest

from covaric.model import Parameter, SystemUnderTest


def test_parameter_validation():
    p = Parameter.of("OS", ["Win", "Mac"])
    assert p.cardinality == 2
    assert p.index_of("Mac") == 1
    with pytest.raises(ValueError):
        Parameter("Empty", [])
    with pytest.raises(ValueError):
        Parameter("Dup", ["a", "a"])
    with pytest.raises(ValueError):
        Parameter("  ", ["a"])


def test_sut_indexing_and_duplicates():
    sut = SystemUnderTest("s", [Parameter.of("A", [1, 2]), Parameter.of("B", ["x"])])
    assert sut.arity == 2
    assert sut.parameter_names == ["A", "B"]
    assert sut.index_of("B") == 1
    assert sut.parameter("A").values == ["1", "2"]
    with pytest.raises(ValueError):
        sut.add_parameter(Parameter.of("A", [9]))


def test_sut_rejects_constraint_with_unknown_parameter():
    from covaric.constraints import ForbiddenCombination

    sut = SystemUnderTest("s", [Parameter.of("A", ["a"])])
    with pytest.raises(ValueError):
        sut.add_constraint(ForbiddenCombination({"Nonexistent": "v"}))


def test_is_consistent_partial_assignment_is_lenient():
    from covaric.constraints import ForbiddenCombination

    sut = SystemUnderTest(
        "s",
        [Parameter.of("A", ["a1", "a2"]), Parameter.of("B", ["b1", "b2"])],
        [ForbiddenCombination({"A": "a1", "B": "b1"})],
    )
    assert sut.is_consistent({"A": "a1"})  # undetermined -> consistent
    assert not sut.is_consistent({"A": "a1", "B": "b1"})  # determined violation
    assert sut.is_consistent({"A": "a1", "B": "b2"})
