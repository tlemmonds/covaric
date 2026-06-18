import React from "react";

const KEYWORDS = ["Given", "When", "Then", "And", "But"];

// Edits an ordered list of {keyword, text} steps describing the feature's flow.
// These are persisted with the model and woven into the Gherkin export.
export default function WorkflowEditor({ steps, onChange }) {
  function update(i, patch) {
    onChange(steps.map((s, j) => (j === i ? { ...s, ...patch } : s)));
  }
  function remove(i) {
    onChange(steps.filter((_, j) => j !== i));
  }
  function move(i, dir) {
    const j = i + dir;
    if (j < 0 || j >= steps.length) return;
    const next = steps.slice();
    [next[i], next[j]] = [next[j], next[i]];
    onChange(next);
  }
  function add() {
    const keyword = steps.length === 0 ? "Given" : "And";
    onChange([...steps, { keyword, text: "" }]);
  }

  return (
    <div className="workflow">
      {steps.length === 0 && (
        <p className="muted small">
          No workflow steps. Add Given/When/Then steps describing this feature's flow — they’re
          saved with the model and woven into the Gherkin export.
        </p>
      )}
      {steps.map((s, i) => (
        <div className="wf-row" key={i}>
          <select value={s.keyword} onChange={(e) => update(i, { keyword: e.target.value })}>
            {KEYWORDS.map((k) => (
              <option key={k} value={k}>
                {k}
              </option>
            ))}
          </select>
          <input
            className="wf-text"
            placeholder="step text, e.g. the user submits the order"
            value={s.text}
            onChange={(e) => update(i, { text: e.target.value })}
          />
          <button className="icon" title="Move up" onClick={() => move(i, -1)} disabled={i === 0}>
            ↑
          </button>
          <button
            className="icon"
            title="Move down"
            onClick={() => move(i, 1)}
            disabled={i === steps.length - 1}
          >
            ↓
          </button>
          <button className="icon danger" title="Remove" onClick={() => remove(i)}>
            ✕
          </button>
        </div>
      ))}
      <button className="secondary" onClick={add}>
        + Add step
      </button>
    </div>
  );
}
