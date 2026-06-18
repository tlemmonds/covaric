from covaric.constraints import ForbiddenCombination
from covaric.coverage import (
    all_interactions,
    combined_coverage_matrix,
    efficiency_stats,
    measure,
    pair_matrix_data,
    render_pair_matrix,
)
from covaric.engine import generate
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


def test_combined_coverage_matrix_structure_and_drilldown():
    sut = small_sut()  # A,B,C each 2 values
    sut.add_constraint(ForbiddenCombination({"A": "a1", "B": "b1"}))
    tests = [
        {"A": "a2", "B": "b2", "C": "c1"},
        {"A": "a1", "B": "b2", "C": "c2"},
    ]
    cm = combined_coverage_matrix(sut, tests)
    assert cm["num_tests"] == 2
    # Rows are values of A,B (params 0..n-2); columns are values of B,C (1..n-1).
    assert [r["param"] for r in cm["row_axis"]] == ["A", "A", "B", "B"]
    assert [c["param"] for c in cm["col_axis"]] == ["B", "B", "C", "C"]

    def cell(pa, va, pb, vb):
        ri = next(i for i, r in enumerate(cm["row_axis"]) if r["param"] == pa and r["value"] == va)
        ci = next(i for i, c in enumerate(cm["col_axis"]) if c["param"] == pb and c["value"] == vb)
        return cm["cells"][ri][ci]

    # Lower-triangular / same-parameter intersections are blank.
    assert cell("B", "b1", "B", "b1") is None  # row B vs col B (ai>=bi)
    # Excluded pair A=a1,B=b1 -> valid False, no covering tests.
    c_excl = cell("A", "a1", "B", "b1")
    assert c_excl["valid"] is False and c_excl["tests"] == []
    # A=a2,B=b2 covered by test #1 only (1-based drill-down indices).
    assert cell("A", "a2", "B", "b2")["tests"] == [1]
    # B=b2,C=c2 covered by test #2.
    assert cell("B", "b2", "C", "c2")["tests"] == [2]

    # pair_stats: A-B has 3 valid pairs (a1b1 excluded), 2 covered here.
    ab_stat = next(s for s in cm["pair_stats"] if s["param_a"] == "A" and s["param_b"] == "B")
    assert ab_stat["total"] == 3


def test_efficiency_stats_quantify_the_win():
    from covaric.model import Parameter, SystemUnderTest

    # 4 params x 3 values: exhaustive = 81, pairwise array is far smaller.
    sut = SystemUnderTest("m", [Parameter.of(c, [c + "1", c + "2", c + "3"]) for c in "ABCD"])
    tests = [dict(t) for t in generate(sut, 2)]
    rep = measure(sut, tests, 2)
    eff = efficiency_stats(sut, tests, 2, rep.total, rep.covered_count)

    assert eff["exhaustive"] == "81"
    assert eff["num_tests"] == len(tests)
    assert 0 < eff["reduction_percent"] < 100
    # reduction matches the definition
    assert eff["reduction_percent"] == round((1 - len(tests) / 81) * 100, 1)
    assert eff["coverage_percent"] == 100.0
    assert eff["interactions_per_test"] > 0
    # per-strength comparison includes the current strength and grows with t
    ts = {row["t"]: row["tests"] for row in eff["by_strength"]}
    assert 2 in ts and ts[2] == len(tests)
    assert ts[1] <= ts[2] <= ts[3]  # higher strength never needs fewer tests
