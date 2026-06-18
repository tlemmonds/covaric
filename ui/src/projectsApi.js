// CRUD client for projects and models (the persistence layer).
const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

async function req(method, path, body) {
  let resp;
  try {
    resp = await fetch(BASE + path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    throw new Error("Network error: could not reach the API.");
  }
  let data = null;
  try {
    data = await resp.json();
  } catch (e) {
    /* empty / non-JSON */
  }
  if (!resp.ok) {
    const d = data && data.detail;
    const msg = typeof d === "string" ? d : Array.isArray(d) ? d.map((x) => x.msg).join("; ") : `HTTP ${resp.status}`;
    throw new Error(msg);
  }
  return data;
}

// Projects
export const listProjects = () => req("GET", "/api/projects");
export const createProject = (name, description = "") => req("POST", "/api/projects", { name, description });
export const getProject = (pid) => req("GET", `/api/projects/${pid}`);
export const updateProject = (pid, patch) => req("PATCH", `/api/projects/${pid}`, patch);
export const deleteProject = (pid) => req("DELETE", `/api/projects/${pid}`);

// Models
export const listModels = (pid) => req("GET", `/api/projects/${pid}/models`);
export const createModel = (pid, model) => req("POST", `/api/projects/${pid}/models`, model);
export const getModel = (mid) => req("GET", `/api/models/${mid}`);
export const updateModel = (mid, patch) => req("PATCH", `/api/models/${mid}`, patch);
export const deleteModel = (mid) => req("DELETE", `/api/models/${mid}`);
