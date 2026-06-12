import React from "react";

// Green / red interaction matrix. For each parameter pair, a grid of value-vs-
// value cells colored by coverage state (covered / uncovered / excluded).
export default function Matrix({ coverage }) {
  if (!coverage) return null;
  const { percent, covered, total, num_tests, missing, matrix_data, strength } = coverage;

  if (strength !== 2 || !matrix_data) {
    return (
      <CoverageHeadline
        percent={percent}
        covered={covered}
        total={total}
        numTests={num_tests}
        note={`Visual matrix is shown for pairwise (t=2); current strength is ${strength}.`}
      />
    );
  }

  return (
    <div>
      <CoverageHeadline percent={percent} covered={covered} total={total} numTests={num_tests} />

      <div className="legend">
        <span className="chip covered">covered</span>
        <span className="chip uncovered">valid, uncovered</span>
        <span className="chip excluded">excluded by constraint</span>
      </div>

      <div className="matrix-grids">
        {matrix_data.map((g) => (
          <PairGrid key={`${g.param_a}-${g.param_b}`} grid={g} />
        ))}
      </div>

      {missing && missing.length > 0 && (
        <details className="missing">
          <summary>{missing.length} uncovered interaction(s)</summary>
          <ul>
            {missing.map((m) => (
              <li key={m}>{m}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function CoverageHeadline({ percent, covered, total, numTests, note }) {
  const full = percent >= 100;
  return (
    <div className="coverage-headline">
      <div className={"pct " + (full ? "ok" : "warn")}>{percent.toFixed(1)}%</div>
      <div className="pct-detail">
        <div>
          {covered} / {total} valid interactions covered
        </div>
        <div className="muted">across {numTests} tests</div>
        {note && <div className="muted">{note}</div>}
      </div>
    </div>
  );
}

function PairGrid({ grid }) {
  const { param_a, param_b, values_a, values_b, cells } = grid;
  return (
    <div className="pair-grid">
      <div className="pair-title">
        {param_a} <span className="muted">×</span> {param_b}
      </div>
      <table className="matrix">
        <thead>
          <tr>
            <th className="corner"></th>
            {values_b.map((vb) => (
              <th key={vb} title={vb}>
                {vb}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {values_a.map((va, i) => (
            <tr key={va}>
              <th className="rowhead" title={va}>
                {va}
              </th>
              {values_b.map((vb, j) => (
                <td key={vb} className={"cell " + cells[i][j]} title={`${va} × ${vb}: ${cells[i][j]}`}>
                  {symbol(cells[i][j])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function symbol(state) {
  if (state === "covered") return "✓";
  if (state === "uncovered") return "○";
  return "·";
}
