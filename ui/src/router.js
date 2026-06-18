import { useEffect, useState } from "react";

// Minimal hash-based router (no dependency, and no server deep-link 404s since
// everything lives under the URL fragment). Routes:
//   #/                  -> { name: "projects" }
//   #/projects/:id      -> { name: "project", id }
//   #/models/:id        -> { name: "model", id }
export function navigate(path) {
  window.location.hash = path.startsWith("#") ? path : "#" + path;
}

export function useRoute() {
  const [hash, setHash] = useState(window.location.hash || "#/");
  useEffect(() => {
    const on = () => setHash(window.location.hash || "#/");
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return parse(hash);
}

function parse(hash) {
  const seg = hash.replace(/^#/, "").split("/").filter(Boolean);
  if (seg[0] === "projects" && seg[1]) return { name: "project", id: seg[1] };
  if (seg[0] === "models" && seg[1]) return { name: "model", id: seg[1] };
  return { name: "projects" };
}
