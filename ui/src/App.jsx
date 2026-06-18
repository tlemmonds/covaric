import React, { useState } from "react";
import { generate, coverage } from "./api.js";
import { EXAMPLE_MODEL } from "./example.js";
import TestTable from "./components/TestTable.jsx";
import Matrix from "./components/Matrix.jsx";
import CoverageMatrix from "./components/CoverageMatrix.jsx";
import ExportPanel from "./components/ExportPanel.jsx";

export default function App() {
  const [modelText, setModelText] = useState(EXAMPLE_MODEL);
  const [strength, setStrength] = useState(2);
  const [result, setResult] = useState(null);
  const [cover, setCover] = useState(null);
  const [tab, setTab] = useState("tests");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run() {
    setBusy(true);
    setError("");
    try {
      // Generate + measure together so both tabs are ready immediately.
      const [gen, cov] = await Promise.all([
        generate(modelText, strength),
        coverage(modelText, strength),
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

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">▦</span>
          <div>
            <h1>Covaric</h1>
            <span className="tag">Combinatorial (pairwise / N-way) test design · IPOG</span>
          </div>
        </div>
        <a className="docs-link" href="/docs" target="_blank" rel="noreferrer">
          API docs ↗
        </a>
      </header>

      <main className="layout">
        <section className="panel input-panel">
          <h2>Model</h2>
          <p className="muted small">
            One parameter per line as <code>Name: v1, v2, …</code>. Add{" "}
            <code>IF [A]="x" THEN [B]&lt;&gt;"y";</code> rules or a bare{" "}
            <code>[A]="x", [B]="y";</code> forbidden combination.
          </p>
          <textarea
            value={modelText}
            spellCheck={false}
            onChange={(e) => setModelText(e.target.value)}
          />
          <div className="controls">
            <label>
              Strength&nbsp;t
              <select value={strength} onChange={(e) => setStrength(Number(e.target.value))}>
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
            <button
              className="secondary"
              onClick={() => setModelText(EXAMPLE_MODEL)}
              disabled={busy}
            >
              Reset example
            </button>
          </div>
          {error && <div className="error">{error}</div>}
        </section>

        <section className="panel result-panel">
          {!result && !error && (
            <div className="empty">
              <p>Define a model and click <strong>Generate</strong>.</p>
              <p className="muted small">
                Covaric builds the smallest test set that covers every t-way value
                combination, skipping anything your constraints forbid.
              </p>
            </div>
          )}

          {result && (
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
                {tab === "tests" && <TestTable result={result} />}
                {tab === "coverage" &&
                  (cover && cover.coverage_matrix ? (
                    <CoverageMatrix cm={cover.coverage_matrix} tests={cover.tests} />
                  ) : (
                    <Matrix coverage={cover} />
                  ))}
                {tab === "export" && <ExportPanel modelText={modelText} strength={strength} />}
              </div>
            </>
          )}
        </section>
      </main>

      <footer className="footer muted small">
        Covaric · IPOG covering-array generator · built from public CS literature
        (IPOG, NIST ACTS, PICT)
      </footer>
    </div>
  );
}
