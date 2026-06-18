import React, { useEffect, useState } from "react";
import {
  getProject,
  listModels,
  createModel,
  deleteModel,
  updateModel,
  updateProject,
} from "../projectsApi.js";
import { navigate } from "../router.js";
import { EXAMPLE_MODEL } from "../example.js";
import EntityCard from "./EntityCard.jsx";

export default function ProjectDetail({ id }) {
  const [project, setProject] = useState(null);
  const [models, setModels] = useState(null);
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [editingProject, setEditingProject] = useState(false);
  const [pName, setPName] = useState("");
  const [pDesc, setPDesc] = useState("");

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

  function startEditProject() {
    setPName(project.name);
    setPDesc(project.description || "");
    setEditingProject(true);
  }
  async function saveProject(e) {
    e.preventDefault();
    if (!pName.trim()) return;
    try {
      await updateProject(id, { name: pName.trim(), description: pDesc });
      setEditingProject(false);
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
      {editingProject ? (
        <form className="project-edit" onSubmit={saveProject}>
          <input value={pName} autoFocus placeholder="Project name" onChange={(e) => setPName(e.target.value)} />
          <input value={pDesc} placeholder="Description (optional)" onChange={(e) => setPDesc(e.target.value)} />
          <div className="card-edit-actions">
            <button className="primary" disabled={!pName.trim()}>Save</button>
            <button type="button" className="secondary" onClick={() => setEditingProject(false)}>
              Cancel
            </button>
          </div>
        </form>
      ) : (
        <div className="page-head">
          <div className="title-with-edit">
            <h2>{project.name} — models</h2>
            <button className="secondary small-btn" onClick={startEditProject} title="Edit project">
              Edit project
            </button>
            {project.description && <div className="muted small">{project.description}</div>}
          </div>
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
      )}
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
            <EntityCard
              key={m.id}
              title={m.name}
              description={m.description}
              subtitle={
                <div className="muted small">
                  strength {m.strength} · {m.workflow?.length || 0} workflow step
                  {(m.workflow?.length || 0) === 1 ? "" : "s"} · updated {m.updated_at?.slice(0, 10)}
                </div>
              }
              onOpen={() => navigate(`/models/${m.id}`)}
              onSave={async (patch) => {
                await updateModel(m.id, patch);
                load();
              }}
              onDelete={() => remove(m)}
            />
          ))}
        </ul>
      )}
    </section>
  );
}
