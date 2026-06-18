import React, { useEffect, useState } from "react";
import { listProjects, createProject, deleteProject } from "../projectsApi.js";
import { navigate } from "../router.js";

export default function ProjectsList() {
  const [projects, setProjects] = useState(null);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    setError("");
    try {
      setProjects(await listProjects());
    } catch (e) {
      setError(e.message);
      setProjects([]);
    }
  }
  useEffect(() => {
    load();
  }, []);

  async function add(e) {
    e.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    setError("");
    try {
      const p = await createProject(name.trim());
      setName("");
      navigate(`/projects/${p.id}`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function remove(p) {
    if (!window.confirm(`Delete project "${p.name}" and its ${p.model_count} model(s)?`)) return;
    try {
      await deleteProject(p.id);
      load();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <section className="panel page">
      <div className="page-head">
        <h2>Projects</h2>
        <form className="inline-form" onSubmit={add}>
          <input
            placeholder="New project name…"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <button className="primary" disabled={busy || !name.trim()}>
            + New project
          </button>
        </form>
      </div>
      {error && <div className="error">{error}</div>}

      {projects === null ? (
        <p className="muted">Loading…</p>
      ) : projects.length === 0 ? (
        <div className="empty">
          <p>No projects yet.</p>
          <p className="muted small">Create one above to start adding models.</p>
        </div>
      ) : (
        <ul className="card-list">
          {projects.map((p) => (
            <li key={p.id} className="card" onClick={() => navigate(`/projects/${p.id}`)}>
              <div className="card-main">
                <div className="card-title">{p.name}</div>
                {p.description && <div className="muted small">{p.description}</div>}
                <div className="muted small">
                  {p.model_count} model{p.model_count === 1 ? "" : "s"} · created{" "}
                  {p.created_at?.slice(0, 10)}
                </div>
              </div>
              <button
                className="danger"
                title="Delete project"
                onClick={(e) => {
                  e.stopPropagation();
                  remove(p);
                }}
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
