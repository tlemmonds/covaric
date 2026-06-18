import React from "react";

// Renders the generated covering array as a table: one column per parameter,
// one row per test case.
export default function TestTable({ result }) {
  if (!result) return null;
  const { parameter_names, tests, count, strength, seed_count = 0 } = result;
  return (
    <div>
      <p className="muted">
        <strong>{count}</strong> tests &middot; strength {strength} (
        {strength === 2 ? "pairwise" : `${strength}-way`}) &middot;{" "}
        {parameter_names.length} parameters
        {seed_count > 0 && (
          <>
            {" "}&middot; <span className="mustrun-note">★ {seed_count} must-run first</span>
          </>
        )}
      </p>
      <div className="table-wrap">
        <table className="grid">
          <thead>
            <tr>
              <th className="rownum">#</th>
              {parameter_names.map((n) => (
                <th key={n}>{n}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {tests.map((t, i) => {
              const mustRun = i < seed_count;
              return (
                <tr key={i} className={mustRun ? "mustrun" : ""}>
                  <td className="rownum">
                    {mustRun && <span className="star" title="Must-run scenario">★</span>}
                    {i + 1}
                  </td>
                  {parameter_names.map((n) => (
                    <td key={n}>{t[n]}</td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
