import json

from covaric.constraints import ForbiddenCombination, IfThen
from covaric.model import from_dict, from_text, load


TEXT_MODEL = """
# a comment
OS:      Windows, macOS, Linux
Browser: Chrome, Firefox, Safari
Payment: Card, PayPal, Crypto

IF [OS] = "Windows" THEN [Browser] <> "Safari";
[Payment] = "Crypto", [OS] = "macOS";   # forbidden combo
"""


def test_from_text_parses_parameters_and_constraints():
    sut = from_text(TEXT_MODEL)
    assert sut.parameter_names == ["OS", "Browser", "Payment"]
    assert sut.parameter("Browser").values == ["Chrome", "Firefox", "Safari"]
    assert len(sut.constraints) == 2
    kinds = sorted(type(c).__name__ for c in sut.constraints)
    assert kinds == ["ForbiddenCombination", "IfThen"]
    # Semantics survive parsing.
    assert not sut.is_consistent({"OS": "Windows", "Browser": "Safari"})
    assert not sut.is_consistent({"Payment": "Crypto", "OS": "macOS"})
    assert sut.is_consistent({"OS": "Linux", "Browser": "Safari"})


def test_text_and_json_models_are_equivalent():
    data = {
        "name": "m",
        "parameters": [
            {"name": "OS", "values": ["Windows", "macOS", "Linux"]},
            {"name": "Browser", "values": ["Chrome", "Firefox", "Safari"]},
            {"name": "Payment", "values": ["Card", "PayPal", "Crypto"]},
        ],
        "constraints": [
            {"type": "ifthen",
             "if": [{"param": "OS", "op": "=", "value": "Windows"}],
             "then": [{"param": "Browser", "op": "<>", "value": "Safari"}]},
            {"type": "forbidden", "mapping": {"Payment": "Crypto", "OS": "macOS"}},
        ],
    }
    sut_json = from_dict(data)
    sut_text = from_text(TEXT_MODEL)
    assert sut_json.parameter_names == sut_text.parameter_names
    for probe in (
        {"OS": "Windows", "Browser": "Safari"},
        {"Payment": "Crypto", "OS": "macOS"},
        {"OS": "Linux", "Browser": "Chrome", "Payment": "Card"},
    ):
        assert sut_json.is_consistent(probe) == sut_text.is_consistent(probe)


def test_in_set_with_commas_parses():
    # The comma inside IN {"a", "b"} must NOT be treated as a conjunction
    # separator (regression: "Cannot parse condition: '\"b\"}'").
    sut = from_text(
        'Transition: Confirm, Cancel\n'
        'FromStatus: Requested, Confirmed, Seated\n'
        'IF [Transition] = "Cancel" THEN [FromStatus] IN {"Requested", "Confirmed"};\n'
    )
    assert len(sut.constraints) == 1
    # Cancelling from Seated violates the IN membership; from Requested is fine.
    assert not sut.is_consistent({"Transition": "Cancel", "FromStatus": "Seated"})
    assert sut.is_consistent({"Transition": "Cancel", "FromStatus": "Requested"})
    assert sut.is_consistent({"Transition": "Cancel", "FromStatus": "Confirmed"})


def test_in_set_combined_with_and():
    sut = from_text(
        'A: a1, a2\nB: b1, b2\nC: c1, c2\n'
        'IF [A] = "a1" THEN [B] IN {"b1", "b2"} AND [C] = "c1";\n'
    )
    rule = sut.constraints[0]
    assert len(rule.consequent) == 2  # the IN survived; AND split correctly
    assert not sut.is_consistent({"A": "a1", "B": "b1", "C": "c2"})


def test_load_dispatches_on_extension(tmp_path):
    txt = tmp_path / "m.txt"
    txt.write_text(TEXT_MODEL, encoding="utf-8")
    sut = load(str(txt))
    assert sut.parameter_names == ["OS", "Browser", "Payment"]

    js = tmp_path / "m.json"
    js.write_text(json.dumps({
        "parameters": [{"name": "A", "values": ["1", "2"]}],
        "constraints": [],
    }), encoding="utf-8")
    sut2 = load(str(js))
    assert sut2.parameter_names == ["A"]
