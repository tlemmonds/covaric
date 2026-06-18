import json
import sys

from covaric.cli.main import main

# The covaric.cli package re-exports `main`, which shadows the submodule name on
# the package, so `covaric.cli.main` resolves to the function. Grab the real
# module object from sys.modules so monkeypatch can target its RemoteClient.
cli_main = sys.modules["covaric.cli.main"]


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


def test_no_model_source_is_an_error(capsys):
    # Exactly one of --model / --remote / --model-id is required.
    rc = main(["generate"])
    assert rc == 2
    assert "exactly one model source" in capsys.readouterr().err.lower()


# --- remote source (monkeypatched client; no network) ----------------------
class _FakeClient:
    base = "http://test"

    def __init__(self, server=None, timeout=30.0):
        pass

    def list_projects(self):
        return [{"id": "p1", "name": "ReserveFlow", "model_count": 1}]

    def list_models(self, project_id):
        return [_MODEL_PAYLOAD]

    def resolve_project(self, ref):
        return {"id": "p1", "name": "ReserveFlow"}

    def resolve_model(self, remote=None, model_id=None):
        return _MODEL_PAYLOAD


_MODEL_PAYLOAD = {
    "id": "m1",
    "name": "Lifecycle",
    "model_text": "A: a1, a2\nB: b1, b2\nC: c1, c2\n",
    "strength": 2,
    "seeds": [{"A": "a2", "B": "b2"}],
    "workflow": [],
}


def test_generate_from_remote_inherits_seed(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli_main, "RemoteClient", _FakeClient)
    rc = main(["generate", "--remote", "ReserveFlow/Lifecycle", "--format", "json"])
    assert rc == 0
    out = capsys.readouterr().out
    data = json.loads(out)
    # The saved seed is honored and floated to the top, without an explicit --seed.
    assert data[0] == {"A": "a2", "B": "b2", "C": data[0]["C"]}


def test_explicit_seed_overrides_remote_seed(capsys, monkeypatch):
    monkeypatch.setattr(cli_main, "RemoteClient", _FakeClient)
    rc = main(["generate", "--remote", "ReserveFlow/Lifecycle", "--seed", "A=a1", "--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data[0]["A"] == "a1"  # CLI --seed replaced the saved seed


def test_projects_and_models_listings(capsys, monkeypatch):
    monkeypatch.setattr(cli_main, "RemoteClient", _FakeClient)
    assert main(["projects"]) == 0
    assert "ReserveFlow" in capsys.readouterr().out
    assert main(["models", "--project", "ReserveFlow"]) == 0
    out = capsys.readouterr().out
    assert "Lifecycle" in out
