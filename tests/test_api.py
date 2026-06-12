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


def test_health_and_root():
    assert client.get("/health").json()["status"] == "ok"
    body = client.get("/").json()
    assert body["name"] == "covaric"
    assert "/generate" in body["endpoints"]


def test_generate_from_text_honors_constraints():
    r = client.post("/generate", json={"model_text": TEXT_MODEL, "strength": 2})
    assert r.status_code == 200
    data = r.json()
    assert data["parameter_names"] == ["OS", "Browser", "Payment"]
    for t in data["tests"]:
        assert not (t["OS"] == "Windows" and t["Browser"] == "Safari")
        assert not (t["Payment"] == "Crypto" and t["OS"] == "macOS")


def test_generate_from_structured_model():
    r = client.post("/generate", json={"model": JSON_MODEL, "strength": 2})
    assert r.status_code == 200
    assert r.json()["count"] >= 9


def test_coverage_reports_full_and_matrix():
    r = client.post("/coverage", json={"model": JSON_MODEL, "strength": 2})
    assert r.status_code == 200
    data = r.json()
    assert data["percent"] == 100.0
    assert data["missing"] == []
    assert "Legend:" in data["matrix"]


def test_export_pytest_is_python():
    import ast

    r = client.post("/export", json={"model": JSON_MODEL, "strength": 2, "format": "pytest"})
    assert r.status_code == 200
    ast.parse(r.json()["artifact"])


def test_requires_exactly_one_model_form():
    assert client.post("/generate", json={"strength": 2}).status_code == 422
    both = {"model": JSON_MODEL, "model_text": TEXT_MODEL}
    assert client.post("/generate", json=both).status_code == 422


def test_strength_bounds_and_too_many_params_rejected():
    assert client.post("/generate", json={"model": JSON_MODEL, "strength": 0}).status_code == 422
    # strength greater than parameter count -> 400
    r = client.post("/generate", json={"model": JSON_MODEL, "strength": 5})
    assert r.status_code == 400


def test_invalid_model_returns_400():
    bad = {"parameters": [{"name": "A", "values": []}]}
    assert client.post("/generate", json={"model": bad}).status_code == 400
