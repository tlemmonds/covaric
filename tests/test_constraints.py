import pytest

from covaric.constraints import Condition, ForbiddenCombination, IfThen


def test_forbidden_combination_fires_only_when_fully_bound():
    f = ForbiddenCombination({"Payment": "Crypto", "OS": "macOS"})
    assert f.parameters() == ["Payment", "OS"]
    assert f.is_violated({"Payment": "Crypto", "OS": "macOS"})
    assert not f.is_violated({"Payment": "Crypto"})  # partial
    assert not f.is_violated({"Payment": "Card", "OS": "macOS"})  # mismatch
    assert f.is_satisfied({"Payment": "Card", "OS": "macOS"})


def test_forbidden_requires_nonempty():
    with pytest.raises(ValueError):
        ForbiddenCombination({})


def test_condition_three_valued():
    eq = Condition.eq("OS", "Win")
    assert eq.evaluate({"OS": "Win"}) is True
    assert eq.evaluate({"OS": "Mac"}) is False
    assert eq.evaluate({}) is None
    ne = Condition.ne("B", "Safari")
    assert ne.evaluate({"B": "Safari"}) is False
    assert ne.evaluate({"B": "Chrome"}) is True
    in_ = Condition.in_("P", ["Card", "PayPal"])
    assert in_.evaluate({"P": "Card"}) is True
    assert in_.evaluate({"P": "Crypto"}) is False


def test_ifthen_implication_semantics():
    rule = IfThen([Condition.eq("OS", "Windows")], [Condition.ne("Browser", "Safari")])
    assert set(rule.parameters()) == {"OS", "Browser"}
    # antecedent true, consequent broken -> violated
    assert rule.is_violated({"OS": "Windows", "Browser": "Safari"})
    # antecedent true, consequent ok
    assert not rule.is_violated({"OS": "Windows", "Browser": "Chrome"})
    # antecedent false -> rule does not fire
    assert not rule.is_violated({"OS": "Linux", "Browser": "Safari"})
    # antecedent undetermined -> rule does not fire yet
    assert not rule.is_violated({"Browser": "Safari"})


def test_ifthen_build_helper_and_conjunctions():
    rule = IfThen.build({"A": "1", "B": "2"}, {"C": "3"})
    assert rule.is_violated({"A": "1", "B": "2", "C": "9"})
    assert not rule.is_violated({"A": "1", "B": "2", "C": "3"})
    # antecedent only partially true -> not fired
    assert not rule.is_violated({"A": "1", "C": "9"})


def test_ifthen_requires_both_sides():
    with pytest.raises(ValueError):
        IfThen([], [Condition.eq("A", "x")])
