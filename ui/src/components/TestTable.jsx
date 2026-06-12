import React from "react";

// Renders the generated covering array as a table: one column per parameter,
// one row per test case.
export default function TestTable({ result }) {
  if (!result) return null;
  const { parameter_names, tests, count, strength } = result;
  return (
    <div>
      <p className="muted">
        <strong>{count}</strong> tests &middot; strength {strength} (
        {strength === 2 ? "pairwise" : `${strength}-way`}) &middot;{" "}
        {parameter_names.length} parameters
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
            {tests.map((t, i) => (
              <tr key={i}>
                <td className="rownum">{i + 1}</td>
                {parameter_names.map((n) => (
                  <td key={n}>{t[n]}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
