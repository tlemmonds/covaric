import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from covaric.api.app import app  # noqa: E402

client = TestClient(app)


def test_project_and_model_lifecycle(clean_db):
    # create project
    r = client.post("/api/projects", json={"name": "Checkout", "description": "flows"})
    assert r.status_code == 201
    pid = r.json()["id"]

    # it shows up in the list
    assert any(p["id"] == pid for p in client.get("/api/projects").json())

    # create a model with a workflow
    wf = [{"keyword": "When", "text": "user pays"}, {"keyword": "Then", "text": "receipt shown"}]
    r = client.post(
        f"/api/projects/{pid}/models",
        json={"name": "Payment", "model_text": "A: a1,a2\nB: b1,b2\n", "strength": 2, "workflow": wf},
    )
    assert r.status_code == 201
    mid = r.json()["id"]
    assert r.json()["workflow"] == wf

    # project now reports one model
    assert client.get(f"/api/projects/{pid}").json()["model_count"] == 1
    assert len(client.get(f"/api/projects/{pid}/models").json()) == 1

    # update the model
    r = client.patch(f"/api/models/{mid}", json={"strength": 3})
    assert r.status_code == 200 and r.json()["strength"] == 3

    # delete model, then project
    assert client.delete(f"/api/models/{mid}").status_code == 200
    assert client.get(f"/api/projects/{pid}/models").json() == []
    assert client.delete(f"/api/projects/{pid}").status_code == 200
    assert client.get(f"/api/projects/{pid}").status_code == 404


def test_unknown_ids_return_404(clean_db):
    assert client.get("/api/projects/nope").status_code == 404
    assert client.get("/api/models/nope").status_code == 404
    assert client.delete("/api/projects/nope").status_code == 404
    assert client.post("/api/projects/nope/models", json={"name": "X"}).status_code == 404


def test_project_name_required(clean_db):
    assert client.post("/api/projects", json={"description": "no name"}).status_code == 422
    assert client.post("/api/projects", json={"name": ""}).status_code == 422


def test_export_weaves_workflow_into_gherkin(clean_db):
    wf = [{"keyword": "When", "text": "the user submits"}, {"keyword": "Then", "text": "it succeeds"}]
    r = client.post(
        "/api/export",
        json={"model_text": "A: a1,a2\nB: b1,b2\n", "strength": 2, "format": "gherkin", "workflow": wf},
    )
    assert r.status_code == 200
    art = r.json()["artifact"]
    assert "When the user submits" in art
    assert "Then it succeeds" in art
