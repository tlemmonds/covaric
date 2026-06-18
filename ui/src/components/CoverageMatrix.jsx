import React, { useEffect, useMemo, useRef, useState } from "react";
import { matrixToMarkdown, matrixToCsv, downloadText } from "../matrixExport.js";

// Interactive combined coverage matrix.
// Concept (a test-by-test coverage matrix with a slider) was inspired by a
// public Hexawise blog post; the implementation and data are Covaric's own.
// See README PROVENANCE.
export default function CoverageMatrix({ cm, tests, overall }) {
  const N = cm.num_tests;
  const [k, setK] = useState(N);
  const [playing, setPlaying] = useState(false);
  const [selected, setSelected] = useState(null); // {ri, ci}
  const [onlyGaps, setOnlyGaps] = useState(false);
  const timer = useRef(null);

  // Reset when a new matrix arrives.
  useEffect(() => {
    setK(N);
    setSelected(null);
    setPlaying(false);
  }, [cm, N]);

  // Slider animation.
  useEffect(() => {
    if (!playing) return;
    if (k >= N) {
      setPlaying(false);
      return;
    }
    timer.current = setTimeout(() => setK((v) => Math.min(v + 1, N)), 450);
    return () => clearTimeout(timer.current);
  }, [playing, k, N]);

  const rowGroups = useMemo(() => groupAxis(cm.row_axis), [cm]);
  const colGroups = useMemo(() => groupAxis(cm.col_axis), [cm]);

  const maxCount = useMemo(() => {
    let m = 1;
    for (const row of cm.cells)
      for (const c of row) if (c && c.valid) m = Math.max(m, c.tests.length);
    return m;
  }, [cm]);

  // Coverage at the current slider position k.
  const { coveredK, totalValid } = useMemo(() => {
    let cov = 0,
      tot = 0;
    for (const row of cm.cells)
      for (const c of row) {
        if (!c || !c.valid) continue;
        tot += 1;
        if (c.tests.some((t) => t <= k)) cov += 1;
      }
    return { coveredK: cov, totalValid: tot };
  }, [cm, k]);

  const pctK = totalValid ? (100 * coveredK) / totalValid : 100;
  const atFull = k >= N;

  function exportMd() {
    downloadText(matrixToMarkdown(cm), "covaric-coverage-matrix.md", "text/markdown");
  }
  function exportCsv() {
    downloadText(matrixToCsv(cm), "covaric-coverage-matrix.csv", "text/csv");
  }

  return (
    <div className="cov-matrix">
      <div className="cov-top">
        <div className="coverage-headline">
          <div className={"pct " + (pctK >= 100 ? "ok" : "warn")}>{pctK.toFixed(1)}%</div>
          <div className="pct-detail">
            <div>
              {coveredK} / {totalValid} valid pairs covered
            </div>
            <div className="muted">
              {atFull ? `all ${N} tests` : `after test ${k} of ${N}`}
            </div>
          </div>
        </div>
        <div className="cov-actions">
          <button className="secondary" onClick={() => setOnlyGaps((v) => !v)}>
            {onlyGaps ? "Show all" : "Highlight gaps"}
          </button>
          <button className="secondary" onClick={exportMd}>
            Export .md
          </button>
          <button className="secondary" onClick={exportCsv}>
            Export .csv
          </button>
        </div>
      </div>

      {/* test-by-test slider */}
      <div className="slider-row">
        <button
          className="play"
          onClick={() => {
            if (k >= N) setK(0);
            setPlaying((p) => !p);
          }}
          title={playing ? "Pause" : "Play coverage build-up"}
        >
          {playing ? "❚❚" : "▶"}
        </button>
        <input
          type="range"
          min={0}
          max={N}
          value={k}
          onChange={(e) => {
            setPlaying(false);
            setK(Number(e.target.value));
          }}
        />
        <span className="slider-label muted">
          {k === 0 ? "no tests" : `test ${k}`} / {N}
        </span>
      </div>

      <div className="legend">
        <span className="chip covered">covered</span>
        <span className="chip uncovered">uncovered</span>
        <span className="chip excluded">excluded</span>
        <span className="muted small">darker green = covered by more tests</span>
      </div>

      <div className="matrix-scroll">
        <table className="cov-table">
          <thead>
            <tr>
              <th className="corner" colSpan={2} rowSpan={2} />
              {colGroups.map((g, gi) => (
                <th key={gi} className="colparam" colSpan={g.span}>
                  {g.param}
                </th>
              ))}
            </tr>
            <tr>
              {cm.col_axis.map((c, ci) => (
                <th key={ci} className="colval" title={`${c.param}=${c.value}`}>
                  {c.value}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {cm.row_axis.map((r, ri) => {
              const groupStart = ri === 0 || cm.row_axis[ri - 1].param_index !== r.param_index;
              const grp = rowGroups.find((g) => g.startIndex === ri);
              return (
                <tr key={ri}>
                  {groupStart && (
                    <th className="rowparam" rowSpan={grp.span}>
                      <span className="rowparam-text">{r.param}</span>
                    </th>
                  )}
                  <th className="rowval" title={`${r.param}=${r.value}`}>
                    {r.value}
                  </th>
                  {cm.cells[ri].map((cell, ci) => (
                    <Cell
                      key={ci}
                      cell={cell}
                      k={k}
                      maxCount={maxCount}
                      onlyGaps={onlyGaps}
                      selected={selected && selected.ri === ri && selected.ci === ci}
                      onClick={() => cell && setSelected({ ri, ci })}
                    />
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <DrillPanel cm={cm} tests={tests} selected={selected} k={k} onClose={() => setSelected(null)} />

      <details className="pairstats">
        <summary>Per-pair coverage ({cm.pair_stats.length} parameter pairs)</summary>
        <table className="grid">
          <thead>
            <tr>
              <th>Pair</th>
              <th>Covered</th>
              <th>Total</th>
              <th>%</th>
            </tr>
          </thead>
          <tbody>
            {cm.pair_stats.map((s, i) => (
              <tr key={i}>
                <td>
                  {s.param_a} × {s.param_b}
                </td>
                <td className="rownum">{s.covered}</td>
                <td className="rownum">{s.total}</td>
                <td className={"rownum " + (s.percent >= 100 ? "ok-text" : "warn-text")}>
                  {s.percent}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}

function Cell({ cell, k, maxCount, onlyGaps, selected, onClick }) {
  if (cell == null) return <td className="cell blank" />;
  let cls = "cell";
  let style = {};
  if (!cell.valid) {
    cls += " excluded";
  } else {
    const countK = cell.tests.filter((t) => t <= k).length;
    if (countK > 0) {
      cls += " covered";
      const alpha = 0.3 + 0.7 * (countK / maxCount);
      style = { backgroundColor: `rgba(46,160,67,${alpha.toFixed(3)})` };
      if (onlyGaps) style.opacity = 0.2;
    } else {
      cls += " uncovered";
    }
  }
  if (selected) cls += " selected";
  const countK = cell.valid ? cell.tests.filter((t) => t <= k).length : 0;
  return (
    <td className={cls} style={style} onClick={onClick} title={tooltip(cell, k)}>
      {cell.valid ? (countK > 0 ? countK : "") : "×"}
    </td>
  );
}

function tooltip(cell, k) {
  if (!cell.valid) return "excluded by constraint";
  const all = cell.tests;
  const nowK = all.filter((t) => t <= k);
  if (!all.length) return "not covered by any test";
  return `covered by test(s): ${all.join(", ")}` + (nowK.length ? `\nfirst at test ${all[0]}` : "");
}

function DrillPanel({ cm, tests, selected, k, onClose }) {
  if (!selected) {
    return (
      <div className="drill empty muted small">
        Click any cell to see which tests cover that pair.
      </div>
    );
  }
  const r = cm.row_axis[selected.ri];
  const c = cm.col_axis[selected.ci];
  const cell = cm.cells[selected.ri][selected.ci];
  return (
    <div className="drill">
      <div className="drill-head">
        <strong>
          {r.param}={r.value} <span className="muted">×</span> {c.param}={c.value}
        </strong>
        <button className="x" onClick={onClose} title="close">
          ✕
        </button>
      </div>
      {!cell.valid ? (
        <p className="muted">Excluded by a constraint — this pair can never appear.</p>
      ) : cell.tests.length === 0 ? (
        <p className="warn-text">Not covered by any test.</p>
      ) : (
        <>
          <p className="muted small">
            Covered by {cell.tests.length} test(s); first at test {cell.tests[0]}
            {k < cm.num_tests ? ` (slider at test ${k})` : ""}.
          </p>
          <ul className="drill-tests">
            {cell.tests.map((idx) => {
              const t = tests[idx - 1];
              const dim = idx > k;
              return (
                <li key={idx} className={dim ? "dim" : ""}>
                  <span className="tnum">#{idx}</span>{" "}
                  {t ? Object.entries(t).map(([p, v]) => `${p}=${v}`).join(", ") : ""}
                </li>
              );
            })}
          </ul>
        </>
      )}
    </div>
  );
}

function groupAxis(axis) {
  const groups = [];
  axis.forEach((e, i) => {
    const last = groups[groups.length - 1];
    if (last && last.param === e.param && last.paramIndex === e.param_index) {
      last.span += 1;
    } else {
      groups.push({ param: e.param, paramIndex: e.param_index, span: 1, startIndex: i });
    }
  });
  return groups;
}
