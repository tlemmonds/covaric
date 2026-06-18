import React from "react";

// Editor for must-run scenarios ("seeds"): each is a partial {param: value}
// assignment that the engine guarantees in the suite and floats to the top.
// The list order IS the run order — reorder with the ↑/↓ controls.
//
// `params` comes from the live model text ([{name, values}]). A seed only needs
// to fix the parameters you care about; the rest are completed by the engine.
export default function SeedEditor({ params, seeds, onChange }) {
  const paramNames = params.map((p) => p.name);

  function update(i, mut) {
    const next = seeds.map((s) => ({ ...s }));
    mut(next[i], next);
    onChange(next);
  }

  function setValue(i, name, value) {
    update(i, (seed) => {
      if (value === "") delete seed[name];
      else seed[name] = value;
    });
  }

  function move(i, dir) {
    const j = i + dir;
    if (j < 0 || j >= seeds.length) return;
    const next = seeds.map((s) => ({ ...s }));
    [next[i], next[j]] = [next[j], next[i]];
    onChange(next);
  }

  function remove(i) {
    onChange(seeds.filter((_, k) => k !== i));
  }

  function add() {
    onChange([...seeds, {}]);
  }

  if (!params.length) {
    return (
      <p className="muted small">
        Add parameters first — must-run scenarios pin specific parameter values.
      </p>
    );
  }

  return (
    <div className="seeds">
      <p className="muted small">
        Pin the parameter values a scenario <strong>must</strong> exercise; leave the rest as
        <em> any</em>. Each is guaranteed in the suite and floated to the top, in this order.
      </p>

      {seeds.length === 0 && (
        <p className="muted small seeds-empty">No must-run scenarios. The suite is ordered by the generator.</p>
      )}

      <ol className="seed-list">
        {seeds.map((seed, i) => {
          const staleKeys = Object.keys(seed).filter((k) => !paramNames.includes(k));
          const fixedCount = Object.keys(seed).length;
          return (
            <li key={i} className="seed-row">
              <div className="seed-rank" title="Run order">{i + 1}</div>
              <div className="seed-fields">
                {params.map((p) => {
                  const val = seed[p.name] ?? "";
                  const missing = val !== "" && !p.values.includes(val);
                  return (
                    <label key={p.name} className="seed-field">
                      <span className="muted small">{p.name}</span>
                      <select value={val} onChange={(e) => setValue(i, p.name, e.target.value)}>
                        <option value="">— any —</option>
                        {p.values.map((v) => (
                          <option key={v} value={v}>{v}</option>
                        ))}
                        {missing && <option value={val}>{val} (removed)</option>}
                      </select>
                    </label>
                  );
                })}
                {staleKeys.map((k) => (
                  <span key={k} className="seed-stale" title="Parameter no longer in the model">
                    {k}={seed[k]}
                    <button className="link" onClick={() => setValue(i, k, "")}>✕</button>
                  </span>
                ))}
                {fixedCount === 0 && <span className="muted small seed-warn">⚠ no values pinned — ignored</span>}
              </div>
              <div className="seed-controls">
                <button className="icon" title="Move up" onClick={() => move(i, -1)} disabled={i === 0}>↑</button>
                <button className="icon" title="Move down" onClick={() => move(i, 1)} disabled={i === seeds.length - 1}>↓</button>
                <button className="icon danger" title="Remove" onClick={() => remove(i)}>✕</button>
              </div>
            </li>
          );
        })}
      </ol>

      <button className="secondary" onClick={add}>+ Add must-run scenario</button>
    </div>
  );
}
