import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from covaric.api.app import app  # noqa: E402

client = TestClient(app)

TEXT_MODEL = (
    "OS: Windows, macOS, Linux\n"
    "Browser: Chrome, Firefox, Safari\n"
    "Payment: Card, PayPal, Crypto\n"
    'IF [OS] = "Windows" THEN [Browser] <> "Safari";\n'
    '[Payment] = "Crypto", [OS] = "macOS";\n'
)

JSON_MODEL = {
    "parameters": [
        {"name": "A", "values": ["a1", "a2", "a3"]},
        {"name": "B", "values": ["b1", "b2", "b3"]},
        {"name": "C", "values": ["c1", "c2", "c3"]},
        {"name": "D", "values": ["d1", "d2", "d3"]},
    ],
    "constraints": [],
}


def test_health_and_info():
    assert client.get("/health").json()["status"] == "ok"
    body = client.get("/api").json()
    assert body["name"] == "covaric"
    assert "/api/generate" in body["endpoints"]


def test_generate_from_text_honors_constraints():
    r = client.post("/api/generate", json={"model_text": TEXT_MODEL, "strength": 2})
    assert r.status_code == 200
    data = r.json()
    assert data["parameter_names"] == ["OS", "Browser", "Payment"]
    for t in data["tests"]:
        assert not (t["OS"] == "Windows" and t["Browser"] == "Safari")
        assert not (t["Payment"] == "Crypto" and t["OS"] == "macOS")


def test_generate_from_structured_model():
    r = client.post("/api/generate", json={"model": JSON_MODEL, "strength": 2})
    assert r.status_code == 200
    assert r.json()["count"] >= 9


def test_coverage_reports_full_and_matrix():
    r = client.post("/api/coverage", json={"model": JSON_MODEL, "strength": 2})
    assert r.status_code == 200
    data = r.json()
    assert data["percent"] == 100.0
    assert data["missing"] == []
    assert "Legend:" in data["matrix"]
    # Structured matrix for the front-end grid: one grid per parameter pair.
    grids = data["matrix_data"]
    assert len(grids) == 6  # C(4,2)
    g = grids[0]
    assert {"param_a", "param_b", "values_a", "values_b", "cells"} <= set(g)
    states = {c for row in g["cells"] for c in row}
    assert states <= {"covered", "uncovered", "excluded"}
    assert "covered" in states  # full suite -> every valid cell covered


def test_export_pytest_is_python():
    import ast

    r = client.post("/api/export", json={"model": JSON_MODEL, "strength": 2, "format": "pytest"})
    assert r.status_code == 200
    ast.parse(r.json()["artifact"])


def test_requires_exactly_one_model_form():
    assert client.post("/api/generate", json={"strength": 2}).status_code == 422
    both = {"model": JSON_MODEL, "model_text": TEXT_MODEL}
    assert client.post("/api/generate", json=both).status_code == 422


def test_strength_bounds_and_too_many_params_rejected():
    assert client.post("/api/generate", json={"model": JSON_MODEL, "strength": 0}).status_code == 422
    # strength greater than parameter count -> 400
    r = client.post("/api/generate", json={"model": JSON_MODEL, "strength": 5})
    assert r.status_code == 400


def test_invalid_model_returns_400():
    bad = {"parameters": [{"name": "A", "values": []}]}
    assert client.post("/api/generate", json={"model": bad}).status_code == 400


def test_generate_with_seeds_floats_them_first():
    seeds = [{"A": "a3", "B": "b3"}, {"D": "d2"}]
    r = client.post("/api/generate", json={"model": JSON_MODEL, "strength": 2, "seeds": seeds})
    assert r.status_code == 200
    data = r.json()
    assert data["seed_count"] == 2
    assert data["tests"][0]["A"] == "a3" and data["tests"][0]["B"] == "b3"
    assert data["tests"][1]["D"] == "d2"


def test_invalid_seed_returns_400():
    r = client.post(
        "/api/generate",
        json={"model_text": TEXT_MODEL, "strength": 2,
              "seeds": [{"OS": "Windows", "Browser": "Safari"}]},  # violates IF/THEN
    )
    assert r.status_code == 400
    assert "must-run" in r.json()["detail"].lower()


def test_coverage_with_seeds_stays_complete():
    seeds = [{"A": "a1", "B": "b2"}]
    r = client.post("/api/coverage", json={"model": JSON_MODEL, "strength": 2, "seeds": seeds})
    assert r.status_code == 200
    data = r.json()
    assert data["percent"] == 100.0
    assert data["tests"][0]["A"] == "a1" and data["tests"][0]["B"] == "b2"
