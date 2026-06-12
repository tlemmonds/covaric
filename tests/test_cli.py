import json

from covaric.cli.main import main


MODEL = """
A: a1, a2, a3
B: b1, b2, b3
C: c1, c2, c3
"""


def write_model(tmp_path):
    p = tmp_path / "model.txt"
    p.write_text(MODEL, encoding="utf-8")
    return str(p)


def test_generate_json_output(tmp_path, capsys):
    model = write_model(tmp_path)
    out = tmp_path / "tests.json"
    rc = main(["generate", "--model", model, "--strength", "2", "--format", "json", "-o", str(out)])
    assert rc == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert all(set(t) == {"A", "B", "C"} for t in data)


def test_coverage_reports_full(tmp_path, capsys):
    model = write_model(tmp_path)
    rc = main(["coverage", "--model", model, "--no-color"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "100.0%" in out
    assert "Interaction matrix:" in out


def test_export_pytest(tmp_path, capsys):
    model = write_model(tmp_path)
    rc = main(["export", "--model", model, "--format", "pytest"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "pytest.mark.parametrize" in out


def test_missing_model_returns_error_code(capsys):
    rc = main(["generate", "--model", "does_not_exist.txt"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "error" in err.lower()
