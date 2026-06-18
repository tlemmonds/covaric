"""SQLite persistence for projects and models.

A two-level hierarchy: a **project** groups **models**, and a model holds a
named feature's combinatorial definition (PICT-style ``model_text`` + interaction
``strength``) plus an ordered **workflow** (a list of ``{keyword, text}`` steps,
e.g. Given/When/Then) describing the feature's flow.

Storage is plain ``sqlite3`` from the standard library (no extra dependency).
The database file is ``$COVARIC_DB_PATH`` (default ``covaric.db`` in the working
directory; the Render deployment points it at a persistent disk, e.g.
``/data/covaric.db``). Connections are opened per call — fine for this app's
low, single-writer traffic and safe under uvicorn's threadpool.
"""

from __future__ import annotations

import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import List, Optional

DEFAULT_DB = "covaric.db"


def _db_path() -> str:
    return os.environ.get("COVARIC_DB_PATH", DEFAULT_DB)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _new_id() -> str:
    return uuid.uuid4().hex


@contextmanager
def _conn():
    path = _db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they do not exist (idempotent)."""
    with _conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
              id          TEXT PRIMARY KEY,
              name        TEXT NOT NULL,
              description TEXT NOT NULL DEFAULT '',
              created_at  TEXT NOT NULL,
              updated_at  TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS models (
              id          TEXT PRIMARY KEY,
              project_id  TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
              name        TEXT NOT NULL,
              description TEXT NOT NULL DEFAULT '',
              model_text  TEXT NOT NULL DEFAULT '',
              strength    INTEGER NOT NULL DEFAULT 2,
              workflow    TEXT NOT NULL DEFAULT '[]',
              seeds       TEXT NOT NULL DEFAULT '[]',
              created_at  TEXT NOT NULL,
              updated_at  TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_models_project ON models(project_id);
            """
        )
        # Migrate older databases that predate a column (the Render disk persists
        # across deploys, so the table may already exist without `seeds`).
        _ensure_column(c, "models", "seeds", "TEXT NOT NULL DEFAULT '[]'")


def _ensure_column(c, table: str, column: str, ddl: str) -> None:
    existing = {r[1] for r in c.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in existing:
        c.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------
def _project_dict(conn, row) -> dict:
    d = dict(row)
    d["model_count"] = conn.execute(
        "SELECT COUNT(*) FROM models WHERE project_id=?", (d["id"],)
    ).fetchone()[0]
    return d


def list_projects() -> List[dict]:
    with _conn() as c:
        rows = c.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
        return [_project_dict(c, r) for r in rows]


def get_project(project_id: str) -> Optional[dict]:
    with _conn() as c:
        row = c.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        return _project_dict(c, row) if row else None


def create_project(name: str, description: str = "") -> dict:
    pid, now = _new_id(), _now()
    with _conn() as c:
        c.execute(
            "INSERT INTO projects (id,name,description,created_at,updated_at) VALUES (?,?,?,?,?)",
            (pid, name, description, now, now),
        )
        row = c.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
        return _project_dict(c, row)


def update_project(project_id: str, name: Optional[str] = None, description: Optional[str] = None) -> Optional[dict]:
    sets, vals = [], []
    if name is not None:
        sets.append("name=?")
        vals.append(name)
    if description is not None:
        sets.append("description=?")
        vals.append(description)
    if sets:
        sets.append("updated_at=?")
        vals.append(_now())
        vals.append(project_id)
        with _conn() as c:
            cur = c.execute(f"UPDATE projects SET {','.join(sets)} WHERE id=?", vals)
            if cur.rowcount == 0:
                return None
    return get_project(project_id)


def delete_project(project_id: str) -> bool:
    with _conn() as c:
        cur = c.execute("DELETE FROM projects WHERE id=?", (project_id,))
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
def _model_dict(row) -> dict:
    d = dict(row)
    d["workflow"] = json.loads(d.get("workflow") or "[]")
    d["seeds"] = json.loads(d.get("seeds") or "[]")
    return d


def list_models(project_id: str) -> List[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM models WHERE project_id=? ORDER BY created_at ASC", (project_id,)
        ).fetchall()
        return [_model_dict(r) for r in rows]


def get_model(model_id: str) -> Optional[dict]:
    with _conn() as c:
        row = c.execute("SELECT * FROM models WHERE id=?", (model_id,)).fetchone()
        return _model_dict(row) if row else None


def create_model(
    project_id: str,
    name: str,
    description: str = "",
    model_text: str = "",
    strength: int = 2,
    workflow: Optional[list] = None,
    seeds: Optional[list] = None,
) -> Optional[dict]:
    with _conn() as c:
        if not c.execute("SELECT 1 FROM projects WHERE id=?", (project_id,)).fetchone():
            return None
        mid, now = _new_id(), _now()
        c.execute(
            """INSERT INTO models
               (id,project_id,name,description,model_text,strength,workflow,seeds,created_at,updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (mid, project_id, name, description, model_text, strength,
             json.dumps(workflow or []), json.dumps(seeds or []), now, now),
        )
        row = c.execute("SELECT * FROM models WHERE id=?", (mid,)).fetchone()
        return _model_dict(row)


def update_model(model_id: str, **fields) -> Optional[dict]:
    allowed = {"name", "description", "model_text", "strength", "workflow", "seeds"}
    sets, vals = [], []
    for key, value in fields.items():
        if key not in allowed or value is None:
            continue
        sets.append(f"{key}=?")
        vals.append(json.dumps(value) if key in ("workflow", "seeds") else value)
    if sets:
        sets.append("updated_at=?")
        vals.append(_now())
        vals.append(model_id)
        with _conn() as c:
            cur = c.execute(f"UPDATE models SET {','.join(sets)} WHERE id=?", vals)
            if cur.rowcount == 0:
                return None
    return get_model(model_id)


def delete_model(model_id: str) -> bool:
    with _conn() as c:
        cur = c.execute("DELETE FROM models WHERE id=?", (model_id,))
        return cur.rowcount > 0
