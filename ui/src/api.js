// Thin client for the Covaric API. Same-origin by default (the bundle is served
// by FastAPI); override with VITE_API_URL for dev against a remote service.
const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

async function post(path, body) {
  let resp;
  try {
    resp = await fetch(BASE + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch (e) {
    throw new Error("Network error: could not reach the API.");
  }
  let data = null;
  try {
    data = await resp.json();
  } catch (e) {
    /* non-JSON error body */
  }
  if (!resp.ok) {
    const detail = data && data.detail ? formatDetail(data.detail) : `HTTP ${resp.status}`;
    throw new Error(detail);
  }
  return data;
}

function formatDetail(detail) {
  if (typeof detail === "string") return detail;
  // FastAPI validation errors come back as an array of {loc, msg, ...}.
  if (Array.isArray(detail)) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
  }
  return JSON.stringify(detail);
}

// modelText -> the PICT-style text from the editor.
// seeds -> must-run scenarios: [{param: value, …}] guaranteed first, in order.
// Data endpoints are namespaced under /api (the UI owns "/").
export function generate(modelText, strength, seeds) {
  return post("/api/generate", { model_text: modelText, strength, seeds });
}

export function coverage(modelText, strength, seeds) {
  return post("/api/coverage", { model_text: modelText, strength, include_matrix: true, seeds });
}

export function exportArtifact(modelText, strength, format, workflow, seeds) {
  return post("/api/export", { model_text: modelText, strength, format, workflow, seeds });
}
