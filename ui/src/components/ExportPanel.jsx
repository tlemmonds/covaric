import React, { useState } from "react";
import { exportArtifact } from "../api.js";

const FORMATS = [
  { id: "gherkin", label: "Gherkin (Scenario per test)", ext: "feature" },
  { id: "outline", label: "Gherkin (Scenario Outline)", ext: "feature" },
  { id: "pytest", label: "pytest scaffold", ext: "py" },
];

export default function ExportPanel({ modelText, strength, workflow, seeds }) {
  const [format, setFormat] = useState("gherkin");
  const [artifact, setArtifact] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  async function run() {
    setBusy(true);
    setError("");
    setCopied(false);
    try {
      const res = await exportArtifact(modelText, strength, format, workflow, seeds);
      setArtifact(res.artifact);
    } catch (e) {
      setError(e.message);
      setArtifact("");
    } finally {
      setBusy(false);
    }
  }

  function download() {
    const ext = FORMATS.find((f) => f.id === format)?.ext || "txt";
    const blob = new Blob([artifact], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `covaric-${format}.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(artifact);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch (e) {
      /* clipboard blocked; ignore */
    }
  }

  return (
    <div>
      <div className="export-controls">
        <select value={format} onChange={(e) => setFormat(e.target.value)}>
          {FORMATS.map((f) => (
            <option key={f.id} value={f.id}>
              {f.label}
            </option>
          ))}
        </select>
        <button onClick={run} disabled={busy}>
          {busy ? "Generating…" : "Generate artifact"}
        </button>
        {artifact && (
          <>
            <button className="secondary" onClick={copy}>
              {copied ? "Copied!" : "Copy"}
            </button>
            <button className="secondary" onClick={download}>
              Download
            </button>
          </>
        )}
      </div>
      {error && <div className="error">{error}</div>}
      {artifact && <pre className="artifact">{artifact}</pre>}
    </div>
  );
}
