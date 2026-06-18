import React, { useEffect, useState } from "react";
import { getModel, updateModel, getProject } from "../projectsApi.js";
import { generate, coverage } from "../api.js";
import { navigate } from "../router.js";
import TestTable from "./TestTable.jsx";
import Matrix from "./Matrix.jsx";
import CoverageMatrix from "./CoverageMatrix.jsx";
import ExportPanel from "./ExportPanel.jsx";
import WorkflowEditor from "./WorkflowEditor.jsx";
import TreeView from "./TreeView.jsx";
import SeedEditor from "./SeedEditor.jsx";
import { parseParameters } from "../parseModel.js";

// Keep only seed entries the current model can honor: known parameter, current
// value, and at least one pinned value. Stale/empty seeds are dropped before
// they reach the engine (which would otherwise reject them).
function cleanSeeds(seeds, params) {
  const values = Object.fromEntries(params.map((p) => [p.name, p.values]));
  return seeds
    .map((s) => {
      const out = {};
      for (const [k, v] of Object.entries(s)) {
        if (values[k] && values[k].includes(v)) out[k] = v;
      }
      return out;
    })
    .filter((s) => Object.keys(s).length > 0);
}
import EfficiencyBanner from "./EfficiencyBanner.jsx";
import EfficiencyPanel from "./EfficiencyPanel.jsx";

export default function ModelView({ id }) {
  const [model, setModel] = useState(null);
  const [project, setProject] = useState(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [modelText, setModelText] = useState("");
  const [strength, setStrength] = useState(2);
  const [workflow, setWorkflow] = useState([]);
  const [seeds, setSeeds] = useState([]);
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loadError, setLoadError] = useState("");

  const [result, setResult] = useState(null);
  const [cover, setCover] = useState(null);
  const [tab, setTab] = useState("model");
  const [paramView, setParamView] = useState("text");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const m = await getModel(id);
        setModel(m);
        getProject(m.project_id).then(setProject).catch(() => {});
        setName(m.name);
        setDescription(m.description || "");
        setModelText(m.model_text);
        setStrength(m.strength);
        setWorkflow(m.workflow || []);
        setSeeds(m.seeds || []);
        setDirty(false);
      } catch (e) {
        setLoadError(e.message);
      }
    })();
  }, [id]);

  function edit(setter) {
    return (v) => {
      setter(v);
      setDirty(true);
    };
  }

  async function save() {
    setSaving(true);
    setError("");
    try {
      const m = await updateModel(id, {
        name: name.trim() || model.name,
        description,
        model_text: modelText,
        strength,
        workflow,
        seeds,
      });
      setModel(m);
      setDirty(false);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  async function run() {
    setBusy(true);
    setError("");
    try {
      const sent = cleanSeeds(seeds, parseParameters(modelText));
      const [gen, cov] = await Promise.all([
        generate(modelText, strength, sent),
        coverage(modelText, strength, sent),
      ]);
      setResult(gen);
      setCover(cov);
      setTab("tests");
    } catch (e) {
      setError(e.message);
      setResult(null);
      setCover(null);
    } finally {
      setBusy(false);
    }
  }

  if (loadError) return <section className="panel page"><div className="error">{loadError}</div></section>;
  if (!model) return <section className="panel page"><p className="muted">Loading…</p></section>;

  return (
    <div className="model-layout">
      <section className="panel input-panel">
        <div className="crumbs">
          <a href="#/">Projects</a> <span className="muted">/</span>{" "}
          <a href={`#/projects/${model.project_id}`}>{project ? project.name : "…"}</a>{" "}
          <span className="muted">/</span> <strong>{model.name}</strong>
        </div>

        <label className="field">
          <span className="muted small">Model (feature) name</span>
          <input value={name} onChange={(e) => edit(setName)(e.target.value)} />
        </label>
        <label className="field">
          <span className="muted small">Description (optional)</span>
          <input
            value={description}
            placeholder="What this feature covers…"
            onChange={(e) => edit(setDescription)(e.target.value)}
          />
        </label>

        <div className="section-head">
          <h2>Parameters &amp; constraints</h2>
          <div className="seg" role="tablist">
            <button className={paramView === "text" ? "active" : ""} onClick={() => setParamView("text")}>
              Text
            </button>
            <button className={paramView === "tree" ? "active" : ""} onClick={() => setParamView("tree")}>
              Tree
            </button>
          </div>
        </div>
        {paramView === "text" ? (
          <>
            <p className="muted small">
              One parameter per line as <code>Name: v1, v2, …</code>; add{" "}
              <code>IF […] THEN […];</code> or forbidden combinations.
            </p>
            <textarea value={modelText} spellCheck={false} onChange={(e) => edit(setModelText)(e.target.value)} />
          </>
        ) : (
          <>
            <p className="muted small">
              Live mind-map of your parameters and values. Edit in the <strong>Text</strong> view.
            </p>
            <TreeView name={name} parameters={parseParameters(modelText)} />
          </>
        )}

        <h2 className="mt">Workflow</h2>
        <WorkflowEditor steps={workflow} onChange={edit(setWorkflow)} />

        <h2 className="mt">Must-run scenarios</h2>
        <SeedEditor params={parseParameters(modelText)} seeds={seeds} onChange={edit(setSeeds)} />

        <div className="controls">
          <label>
            Strength&nbsp;t
            <select value={strength} onChange={(e) => edit(setStrength)(Number(e.target.value))}>
              {[1, 2, 3, 4, 5, 6].map((n) => (
                <option key={n} value={n}>
                  {n}
                  {n === 2 ? " (pairwise)" : ""}
                </option>
              ))}
            </select>
          </label>
          <button className="primary" onClick={run} disabled={busy}>
            {busy ? "Generating…" : "Generate"}
          </button>
          <button className={"secondary" + (dirty ? " attn" : "")} onClick={save} disabled={saving || !dirty}>
            {saving ? "Saving…" : dirty ? "Save *" : "Saved"}
          </button>
        </div>
        {error && <div className="error">{error}</div>}
      </section>

      <section className="panel result-panel">
        {!result ? (
          <div className="empty">
            <p>Edit the model, then click <strong>Generate</strong>.</p>
            <p className="muted small">Remember to <strong>Save</strong> to persist changes to this project.</p>
          </div>
        ) : (
          <>
            <nav className="tabs">
              <button className={tab === "tests" ? "active" : ""} onClick={() => setTab("tests")}>
                Test cases
              </button>
              <button className={tab === "coverage" ? "active" : ""} onClick={() => setTab("coverage")}>
                Coverage
              </button>
              <button className={tab === "export" ? "active" : ""} onClick={() => setTab("export")}>
                Export
              </button>
            </nav>
            <div className="tab-body">
              {tab === "tests" && (
                <>
                  {cover && <EfficiencyBanner eff={cover.efficiency} />}
                  <TestTable result={result} />
                </>
              )}
              {tab === "coverage" && (
                <>
                  {cover && <EfficiencyPanel eff={cover.efficiency} />}
                  {cover && cover.coverage_matrix ? (
                    <CoverageMatrix cm={cover.coverage_matrix} tests={cover.tests} />
                  ) : (
                    <Matrix coverage={cover} />
                  )}
                </>
              )}
              {tab === "export" && (
                <ExportPanel
                  modelText={modelText}
                  strength={strength}
                  workflow={workflow}
                  seeds={cleanSeeds(seeds, parseParameters(modelText))}
                />
              )}
            </div>
          </>
        )}
      </section>
    </div>
  );
}
