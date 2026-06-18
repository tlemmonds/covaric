import React from "react";
import { useRoute } from "./router.js";
import ProjectsList from "./components/ProjectsList.jsx";
import ProjectDetail from "./components/ProjectDetail.jsx";
import ModelView from "./components/ModelView.jsx";

export default function App() {
  const route = useRoute();
  return (
    <div className="app">
      <header className="topbar">
        <a className="brand" href="#/" style={{ textDecoration: "none" }}>
          <span className="logo">▦</span>
          <div>
            <h1>Covaric</h1>
            <span className="tag">Combinatorial (pairwise / N-way) test design · IPOG</span>
          </div>
        </a>
        <a className="docs-link" href="/docs" target="_blank" rel="noreferrer">
          API docs ↗
        </a>
      </header>

      <main className="route-main">
        {route.name === "projects" && <ProjectsList />}
        {route.name === "project" && <ProjectDetail id={route.id} />}
        {route.name === "model" && <ModelView id={route.id} />}
      </main>

      <footer className="footer muted small">
        Covaric · IPOG covering-array generator · built from public CS literature
        (IPOG, NIST ACTS, PICT)
      </footer>
    </div>
  );
}
