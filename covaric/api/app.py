"""Covaric HTTP API (FastAPI).

A thin web layer over the existing engine/coverage/export modules. It exposes
the same three operations as the CLI — generate, coverage, export — as JSON
endpoints, accepting a model either as a structured object (the JSON model
schema, see :func:`covaric.model.from_dict`) or as PICT-inspired text.

Run locally:

    uvicorn covaric.api.app:app --reload

Interactive docs are served at ``/docs`` (Swagger) and ``/redoc``.
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from .. import __version__
from ..coverage import (
    combined_coverage_matrix,
    efficiency_stats,
    measure,
    pair_matrix_data,
    render_pair_matrix,
)
from ..engine import generate
from ..export import to_gherkin, to_gherkin_outline, to_pytest
from ..model import from_dict, from_text
from ..model.sut import SystemUnderTest

# --- safety bounds: keep a single request from monopolizing the service ----
MAX_PARAMETERS = 50
MAX_VALUES_PER_PARAM = 50
MIN_STRENGTH = 1
MAX_STRENGTH = 6


app = FastAPI(
    title="Covaric API",
    version=__version__,
    description=(
        "Combinatorial (pairwise / N-way) test design via IPOG. "
        "Submit a parameter model and get back a t-way covering array, "
        "coverage measurement, or test artifacts."
    ),
)

# CORS: the API is browser-callable from the front-end. Origins are configurable
# via the CORS_ALLOW_ORIGINS env var (comma-separated); default "*" suits a
# public, unauthenticated demo. Tighten this to the deployed UI origin(s) to lock
# the API to your own front-end.
_origins = os.environ.get("CORS_ALLOW_ORIGINS", "*")
_allow_origins = [o.strip() for o in _origins.split(",") if o.strip()] or ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allow_origins,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------
class _Base(BaseModel):
    # The domain term is "model"; opt out of pydantic's model_ namespace guard.
    model_config = ConfigDict(protected_namespaces=())


class ModelInput(_Base):
    """A SUT model, supplied as a structured object **or** as text.

    Provide exactly one of ``model`` (structured) or ``model_text`` (PICT-style).
    """

    model: Optional[dict] = Field(
        default=None,
        description="Structured model: {name, parameters:[{name,values}], constraints:[...]}",
    )
    model_text: Optional[str] = Field(
        default=None,
        description='PICT-style text, e.g. "OS: Win, Mac\\nIF [OS]=\\"Win\\" THEN ...;"',
    )
    strength: int = Field(default=2, ge=MIN_STRENGTH, le=MAX_STRENGTH, description="Interaction strength t")
    seeds: Optional[List[Dict[str, str]]] = Field(
        default=None,
        description=(
            "Must-run scenarios (seeding): each is a partial {param: value} "
            "assignment guaranteed to appear in the suite, emitted first in order."
        ),
    )


class GenerateResponse(_Base):
    strength: int
    parameter_names: List[str]
    count: int
    seed_count: int = 0
    tests: List[Dict[str, str]]


class CoverageRequest(ModelInput):
    tests: Optional[List[Dict[str, str]]] = Field(
        default=None,
        description="Measure these tests instead of a freshly generated suite.",
    )
    include_matrix: bool = Field(default=True, description="Include the pairwise text matrix (t=2 only).")


class PairGrid(_Base):
    param_a: str
    param_b: str
    values_a: List[str]
    values_b: List[str]
    cells: List[List[str]]  # state per cell: covered | uncovered | excluded


class CoverageResponse(_Base):
    strength: int
    total: int
    covered: int
    percent: float
    num_tests: int
    missing: List[str]
    matrix: Optional[str] = None
    matrix_data: Optional[List[PairGrid]] = None
    coverage_matrix: Optional[dict] = None  # combined interactive matrix payload
    efficiency: Optional[dict] = None  # value-add metrics (vs exhaustive, per strength)
    tests: List[Dict[str, str]]


class ExportRequest(ModelInput):
    format: str = Field(default="gherkin", description="gherkin | outline | pytest")
    feature_name: str = "Combinatorial test suite"
    workflow: Optional[List[Dict[str, str]]] = Field(
        default=None,
        description="Optional ordered [{keyword, text}] steps woven into Gherkin scenarios.",
    )


class ExportResponse(_Base):
    format: str
    strength: int
    artifact: str


# ---------------------------------------------------------------------------
# Model building / validation
# ---------------------------------------------------------------------------
def _build_sut(payload: ModelInput) -> SystemUnderTest:
    if (payload.model is None) == (payload.model_text is None):
        raise HTTPException(
            status_code=422,
            detail="Provide exactly one of 'model' (structured) or 'model_text' (text).",
        )
    try:
        sut = from_dict(payload.model) if payload.model is not None else from_text(payload.model_text)
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid model: {exc}") from exc

    if sut.arity == 0:
        raise HTTPException(status_code=400, detail="Model has no parameters.")
    if sut.arity > MAX_PARAMETERS:
        raise HTTPException(status_code=413, detail=f"Too many parameters (max {MAX_PARAMETERS}).")
    for p in sut.parameters:
        if p.cardinality > MAX_VALUES_PER_PARAM:
            raise HTTPException(
                status_code=413,
                detail=f"Parameter {p.name!r} has too many values (max {MAX_VALUES_PER_PARAM}).",
            )
    if payload.strength > sut.arity:
        raise HTTPException(
            status_code=400,
            detail=f"strength {payload.strength} exceeds parameter count {sut.arity}.",
        )
    return sut


def _generate(sut: SystemUnderTest, strength: int, seeds=None):
    """Run the engine, surfacing seed/model errors as HTTP 400."""
    try:
        return generate(sut, strength, seeds=seeds)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid must-run scenario: {exc}") from exc


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
# All data endpoints live under the /api prefix so the UI can own "/". The only
# exception is the bare /health liveness probe, kept at the root because that is
# the platform (Render) health-check path; /api/health mirrors it for symmetry.
api = APIRouter(prefix="/api", tags=["covaric"])


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok", "version": __version__}


@api.get("", tags=["meta"])
def api_info() -> dict:
    return {
        "name": "covaric",
        "version": __version__,
        "description": "Combinatorial (pairwise / N-way) test design via IPOG.",
        "endpoints": [
            "/api/generate",
            "/api/coverage",
            "/api/export",
            "/api/health",
            "/docs",
        ],
    }


@api.get("/health", tags=["meta"])
def api_health() -> dict:
    return {"status": "ok", "version": __version__}


@api.post("/generate", response_model=GenerateResponse)
def generate_endpoint(req: ModelInput) -> GenerateResponse:
    """Generate a t-way covering array honoring the model's constraints."""
    sut = _build_sut(req)
    ts = _generate(sut, req.strength, seeds=req.seeds)
    return GenerateResponse(
        strength=ts.strength,
        parameter_names=ts.parameter_names,
        count=len(ts),
        seed_count=ts.seed_count,
        tests=[dict(t) for t in ts],
    )


@api.post("/coverage", response_model=CoverageResponse)
def coverage_endpoint(req: CoverageRequest) -> CoverageResponse:
    """Measure t-way coverage of a generated (or supplied) test set."""
    sut = _build_sut(req)
    if req.tests is not None:
        tests = req.tests
    else:
        tests = [dict(t) for t in _generate(sut, req.strength, seeds=req.seeds)]
    report = measure(sut, tests, req.strength)
    matrix = None
    matrix_data = None
    coverage_matrix = None
    if req.include_matrix and req.strength == 2:
        matrix = render_pair_matrix(sut, tests, color=False)
        matrix_data = pair_matrix_data(sut, tests)
        coverage_matrix = combined_coverage_matrix(sut, tests)
    efficiency = efficiency_stats(sut, tests, req.strength, report.total, report.covered_count)
    return CoverageResponse(
        strength=report.strength,
        total=report.total,
        covered=report.covered_count,
        percent=round(report.percent, 2),
        num_tests=report.num_tests,
        missing=report.missing_human(),
        matrix=matrix,
        matrix_data=matrix_data,
        coverage_matrix=coverage_matrix,
        efficiency=efficiency,
        tests=tests,
    )


@api.post("/export", response_model=ExportResponse)
def export_endpoint(req: ExportRequest) -> ExportResponse:
    """Export the covering array as a Gherkin feature or pytest scaffold."""
    sut = _build_sut(req)
    ts = _generate(sut, req.strength, seeds=req.seeds)
    fmt = req.format.lower()
    if fmt == "gherkin":
        artifact = to_gherkin(ts, req.feature_name, workflow=req.workflow)
    elif fmt == "outline":
        artifact = to_gherkin_outline(ts, req.feature_name, workflow=req.workflow)
    elif fmt == "pytest":
        artifact = to_pytest(ts)
    else:
        raise HTTPException(
            status_code=422, detail="format must be one of: gherkin, outline, pytest"
        )
    return ExportResponse(format=fmt, strength=ts.strength, artifact=artifact)


app.include_router(api)

# Persistence layer: projects + models CRUD, backed by SQLite (see store.py).
from . import store  # noqa: E402
from .projects import router as projects_router  # noqa: E402

store.init_db()
app.include_router(projects_router)


# ---------------------------------------------------------------------------
# Bundled front-end (single-service deploy, mirrors the ReserveFlow pattern)
# ---------------------------------------------------------------------------
# When COVARIC_STATIC_DIR points at a built UI (the Docker UI stage writes the
# Vite bundle there), serve it from the same origin as the API. Mounted LAST so
# every API route and /docs take precedence; the catch-all then serves
# index.html + assets. In plain `uvicorn` dev without the env var, the API runs
# UI-less and this mount is simply skipped.
_static_dir = os.environ.get("COVARIC_STATIC_DIR", "")
if _static_dir and os.path.isdir(_static_dir):  # pragma: no cover - deploy only
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=_static_dir, html=True), name="ui")
