"""CRUD API for projects and models (the persistence layer).

Routes (all under ``/api``):

    GET    /projects                 list projects
    POST   /projects                 create a project
    GET    /projects/{pid}           get one project
    PATCH  /projects/{pid}           rename / update a project
    DELETE /projects/{pid}           delete a project (cascades to its models)
    GET    /projects/{pid}/models    list a project's models
    POST   /projects/{pid}/models    create a model in a project
    GET    /models/{mid}             get one model
    PATCH  /models/{mid}             update a model
    DELETE /models/{mid}             delete a model

A model stores the combinatorial definition (``model_text`` + ``strength``) and
an ordered ``workflow`` of Given/When/Then-style steps. Test generation itself
stays stateless (``/api/generate`` etc. operate on ``model_text`` directly); this
layer only persists the definitions.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from . import store

router = APIRouter(prefix="/api", tags=["projects"])

STRENGTH_MIN, STRENGTH_MAX = 1, 6


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class WorkflowStep(BaseModel):
    keyword: str = Field(default="Given", description="Given | When | Then | And | But")
    text: str = ""


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None


# A must-run scenario: a partial {param: value} assignment (seeding).
Seed = Dict[str, str]


class ModelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    model_text: str = ""
    strength: int = Field(default=2, ge=STRENGTH_MIN, le=STRENGTH_MAX)
    workflow: List[WorkflowStep] = Field(default_factory=list)
    seeds: List[Seed] = Field(default_factory=list)


class ModelUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    model_text: Optional[str] = None
    strength: Optional[int] = Field(default=None, ge=STRENGTH_MIN, le=STRENGTH_MAX)
    workflow: Optional[List[WorkflowStep]] = None
    seeds: Optional[List[Seed]] = None


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------
@router.get("/projects")
def list_projects() -> list:
    return store.list_projects()


@router.post("/projects", status_code=201)
def create_project(body: ProjectCreate) -> dict:
    return store.create_project(body.name.strip(), body.description)


@router.get("/projects/{pid}")
def get_project(pid: str) -> dict:
    proj = store.get_project(pid)
    if not proj:
        raise HTTPException(404, "Project not found")
    return proj


@router.patch("/projects/{pid}")
def update_project(pid: str, body: ProjectUpdate) -> dict:
    proj = store.update_project(pid, name=body.name, description=body.description)
    if not proj:
        raise HTTPException(404, "Project not found")
    return proj


@router.delete("/projects/{pid}")
def delete_project(pid: str) -> dict:
    if not store.delete_project(pid):
        raise HTTPException(404, "Project not found")
    return {"deleted": True, "id": pid}


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
@router.get("/projects/{pid}/models")
def list_models(pid: str) -> list:
    if not store.get_project(pid):
        raise HTTPException(404, "Project not found")
    return store.list_models(pid)


@router.post("/projects/{pid}/models", status_code=201)
def create_model(pid: str, body: ModelCreate) -> dict:
    model = store.create_model(
        pid,
        name=body.name.strip(),
        description=body.description,
        model_text=body.model_text,
        strength=body.strength,
        workflow=[s.model_dump() for s in body.workflow],
        seeds=body.seeds,
    )
    if not model:
        raise HTTPException(404, "Project not found")
    return model


@router.get("/models/{mid}")
def get_model(mid: str) -> dict:
    model = store.get_model(mid)
    if not model:
        raise HTTPException(404, "Model not found")
    return model


@router.patch("/models/{mid}")
def update_model(mid: str, body: ModelUpdate) -> dict:
    fields = body.model_dump(exclude_none=True)
    if "workflow" in fields:
        fields["workflow"] = [s.model_dump() if hasattr(s, "model_dump") else s for s in body.workflow]
    model = store.update_model(mid, **fields)
    if not model:
        raise HTTPException(404, "Model not found")
    return model


@router.delete("/models/{mid}")
def delete_model(mid: str) -> dict:
    if not store.delete_model(mid):
        raise HTTPException(404, "Model not found")
    return {"deleted": True, "id": mid}
