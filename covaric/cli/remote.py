"""Minimal client for a remote Covaric API (saved projects + models).

The CLI is otherwise stateless — it operates on local model files. This client
lets it also pull models saved through the web app (the same FastAPI service),
so ``generate``/``coverage``/``export`` can run against a stored model by name,
inheriting its saved strength, must-run seeds, and workflow.

Standard library only (``urllib``) to keep the CLI dependency-free.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import List, Optional

DEFAULT_SERVER = os.environ.get("COVARIC_API", "https://covaric.onrender.com")


class RemoteError(Exception):
    """A remote lookup failed (network, HTTP, or an unresolved name)."""


class RemoteClient:
    """Read-only client over the Covaric ``/api`` project + model endpoints."""

    def __init__(self, server: Optional[str] = None, timeout: float = 30.0):
        self.base = (server or DEFAULT_SERVER).rstrip("/")
        self.timeout = timeout

    def _get(self, path: str):
        url = f"{self.base}{path}"
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise RemoteError(f"server returned {exc.code} {exc.reason} for {url}") from exc
        except urllib.error.URLError as exc:
            raise RemoteError(f"cannot reach {url}: {exc.reason}") from exc
        except (ValueError, json.JSONDecodeError) as exc:
            raise RemoteError(f"invalid response from {url}: {exc}") from exc

    # -- raw endpoints -----------------------------------------------------
    def list_projects(self) -> List[dict]:
        return self._get("/api/projects")

    def list_models(self, project_id: str) -> List[dict]:
        return self._get(f"/api/projects/{project_id}/models")

    def get_model(self, model_id: str) -> dict:
        return self._get(f"/api/models/{model_id}")

    # -- name resolution ---------------------------------------------------
    def resolve_project(self, ref: str) -> dict:
        """Find a project by id or (case-insensitive) name."""
        projects = self.list_projects()
        for p in projects:
            if p["id"] == ref or p["name"].lower() == ref.strip().lower():
                return p
        names = ", ".join(p["name"] for p in projects) or "(none)"
        raise RemoteError(f"project {ref!r} not found. Available: {names}")

    def resolve_model(self, remote: Optional[str] = None, model_id: Optional[str] = None) -> dict:
        """Resolve a stored model by id, or by a ``Project/Model`` name path."""
        if model_id:
            return self.get_model(model_id)
        if not remote or "/" not in remote:
            raise RemoteError("remote reference must be 'Project/Model' (or pass --model-id)")
        proj_ref, _, model_ref = remote.partition("/")
        project = self.resolve_project(proj_ref.strip())
        model_ref = model_ref.strip()
        for m in self.list_models(project["id"]):
            if m["id"] == model_ref or m["name"].lower() == model_ref.lower():
                return m  # list payload already includes model_text, seeds, workflow
        names = ", ".join(m["name"] for m in self.list_models(project["id"])) or "(none)"
        raise RemoteError(f"model {model_ref!r} not found in {project['name']!r}. Available: {names}")
