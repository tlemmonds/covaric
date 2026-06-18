import React from "react";

// Full efficiency breakdown shown in the Coverage tab: headline reduction,
// diversity, the per-strength cost/coverage tradeoff, and the (NIST-grounded)
// rationale for why so few tests catch so many interaction faults.
export default function EfficiencyPanel({ eff }) {
  if (!eff) return null;
  const tw = eff.strength === 2 ? "pairwise" : `${eff.strength}-way`;

  return (
    <div className="eff-panel">
      <div className="eff-stats">
        <Stat big={`${eff.reduction_percent}%`} label="fewer tests than exhaustive"
          sub={`${eff.num_tests} vs ${eff.exhaustive_display} combinations`} />
        <Stat big={`${eff.coverage_percent}%`} label={`${tw} coverage`}
          sub={`${eff.interactions_total} valid interactions`} />
        <Stat big={eff.interactions_per_test} label="interactions per test (avg)"
          sub="diversity, not repetition" />
      </div>

      <table className="grid eff-table">
        <thead>
          <tr>
            <th>Strength</th>
            <th>Tests</th>
            <th>Covers</th>
          </tr>
        </thead>
        <tbody>
          {eff.by_strength.map((r) => (
            <tr key={r.t} className={r.t === eff.strength ? "hl" : ""}>
              <td>
                t={r.t}
                {r.t === 1 ? " — each value" : r.t === 2 ? " — pairwise" : ` — ${r.t}-way`}
              </td>
              <td className="rownum">{r.tests}</td>
              <td className="muted small">every {r.t}-way value combination</td>
            </tr>
          ))}
          <tr>
            <td>exhaustive</td>
            <td className="rownum">{eff.exhaustive_display}</td>
            <td className="muted small">every combination of all parameters</td>
          </tr>
        </tbody>
      </table>

      <p className="muted small eff-note">
        <strong>Why so few tests catch so much:</strong> the empirical fault studies behind
        NIST's combinatorial-testing work found that most software failures are triggered by a
        single value or the interaction of just two parameters, and essentially all by interactions
        of six or fewer. A {tw} covering array exercises <em>every</em> such interaction, so a small,
        diverse suite finds the bulk of interaction defects that exhaustive testing would — at a
        fraction of the cost.
      </p>
    </div>
  );
}

function Stat({ big, label, sub }) {
  return (
    <div className="eff-stat">
      <div className="eff-stat-big">{big}</div>
      <div className="eff-stat-label">{label}</div>
      <div className="muted small">{sub}</div>
    </div>
  );
}
