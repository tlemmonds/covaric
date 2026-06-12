from covaric.constraints import ForbiddenCombination
from covaric.coverage import (
    all_interactions,
    measure,
    pair_matrix_data,
    render_pair_matrix,
)
from covaric.engine import generate
from covaric.model import Parameter, SystemUnderTest


def small_sut():
    return SystemUnderTest(
        "s",
        [
            Parameter.of("A", ["a1", "a2"]),
            Parameter.of("B", ["b1", "b2"]),
            Parameter.of("C", ["c1", "c2"]),
        ],
    )


def test_full_suite_reaches_100_percent():
    sut = small_sut()
    ts = generate(sut, 2)
    report = measure(sut, list(ts), 2)
    assert report.percent == 100.0
    assert report.missing == []


def test_partial_suite_reports_gaps():
    sut = small_sut()
    # A single test can cover at most C(3,2)=3 pairs.
    one_test = [{"A": "a1", "B": "b1", "C": "c1"}]
    report = measure(sut, one_test, 2)
    assert report.covered_count == 3
    assert report.total == 12  # 3 pairs of params * 2 * 2
    assert 0 < report.percent < 100
    assert len(report.missing) == 9


def test_invalid_interactions_excluded_from_denominator():
    sut = small_sut()
    sut.add_constraint(ForbiddenCombination({"A": "a1", "B": "b1"}))
    targets = all_interactions(sut, 2)
    # The (A=a1,B=b1) pair must not be a target.
    assert (((0, 1), ("a1", "b1"))) not in targets
    ts = generate(sut, 2)
    report = measure(sut, list(ts), 2)
    assert report.percent == 100.0


def test_matrix_marks_covered_uncovered_and_excluded():
    sut = small_sut()
    sut.add_constraint(ForbiddenCombination({"A": "a1", "B": "b1"}))
    one_test = [{"A": "a2", "B": "b2", "C": "c1"}]
    matrix = render_pair_matrix(sut, one_test, color=False)
    assert "+" in matrix  # covered cell
    assert "-" in matrix  # valid-but-uncovered cell
    assert "." in matrix  # constraint-excluded cell
    assert "Legend:" in matrix


def test_structured_pair_matrix_states():
    sut = small_sut()
    sut.add_constraint(ForbiddenCombination({"A": "a1", "B": "b1"}))
    one_test = [{"A": "a2", "B": "b2", "C": "c1"}]
    grids = pair_matrix_data(sut, one_test)
    assert len(grids) == 3  # C(3,2)
    ab = next(g for g in grids if g["param_a"] == "A" and g["param_b"] == "B")
    # A=a1,B=b1 is excluded; A=a2,B=b2 is covered; the rest valid-but-uncovered.
    i_a1, i_b1 = ab["values_a"].index("a1"), ab["values_b"].index("b1")
    i_a2, i_b2 = ab["values_a"].index("a2"), ab["values_b"].index("b2")
    assert ab["cells"][i_a1][i_b1] == "excluded"
    assert ab["cells"][i_a2][i_b2] == "covered"
    assert ab["cells"][i_a1][i_b2] == "uncovered"
