import React, { useEffect, useState } from "react";
import { getProject, listModels, createModel, deleteModel } from "../projectsApi.js";
import { navigate } from "../router.js";
import { EXAMPLE_MODEL } from "../example.js";

export default function ProjectDetail({ id }) {
  const [project, setProject] = useState(null);
  const [models, setModels] = useState(null);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    setError("");
    try {
      const [p, m] = await Promise.all([getProject(id), listModels(id)]);
      setProject(p);
      setModels(m);
    } catch (e) {
      setError(e.message);
    }
  }
  useEffect(() => {
    load();
  }, [id]);

  async function add(e) {
    e.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    setError("");
    try {
      // New models start from the example model so there's something to run.
      const m = await createModel(id, {
        name: name.trim(),
        model_text: EXAMPLE_MODEL,
        strength: 2,
        workflow: [],
      });
      navigate(`/models/${m.id}`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function remove(m) {
    if (!window.confirm(`Delete model "${m.name}"?`)) return;
    try {
      await deleteModel(m.id);
      load();
    } catch (e) {
      setError(e.message);
    }
  }

  if (error && !project) return <section className="panel page"><div className="error">{error}</div></section>;
  if (!project) return <section className="panel page"><p className="muted">Loading…</p></section>;

  return (
    <section className="panel page">
      <div className="crumbs">
        <a href="#/">Projects</a> <span className="muted">/</span> <strong>{project.name}</strong>
      </div>
      <div className="page-head">
        <h2>{project.name} — models</h2>
        <form className="inline-form" onSubmit={add}>
          <input
            placeholder="New model (feature) name…"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <button className="primary" disabled={busy || !name.trim()}>
            + New model
          </button>
        </form>
      </div>
      {error && <div className="error">{error}</div>}

      {models === null ? (
        <p className="muted">Loading…</p>
      ) : models.length === 0 ? (
        <div className="empty">
          <p>No models in this project yet.</p>
          <p className="muted small">A model is a feature: its parameters, constraints, and workflow.</p>
        </div>
      ) : (
        <ul className="card-list">
          {models.map((m) => (
            <li key={m.id} className="card" onClick={() => navigate(`/models/${m.id}`)}>
              <div className="card-main">
                <div className="card-title">{m.name}</div>
                <div className="muted small">
                  strength {m.strength} · {m.workflow?.length || 0} workflow step
                  {(m.workflow?.length || 0) === 1 ? "" : "s"} · updated {m.updated_at?.slice(0, 10)}
                </div>
              </div>
              <button
                className="danger"
                onClick={(e) => {
                  e.stopPropagation();
                  remove(m);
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
