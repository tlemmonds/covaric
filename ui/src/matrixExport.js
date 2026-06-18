// Build Markdown / CSV exports of the combined coverage matrix (client-side,
// no dependencies). Cells show the number of tests covering each pair; excluded
// pairs are marked, blank (lower-triangular) cells are empty.

function label(axisEntry) {
  return `${axisEntry.param}=${axisEntry.value}`;
}

function cellText(cell) {
  if (cell == null) return "";
  if (!cell.valid) return "X"; // excluded by constraint
  return String(cell.tests.length); // coverage count
}

export function matrixToMarkdown(cm) {
  const header = ["", ...cm.col_axis.map(label)];
  const lines = [];
  lines.push("| " + header.join(" | ") + " |");
  lines.push("| " + header.map(() => "---").join(" | ") + " |");
  cm.row_axis.forEach((r, ri) => {
    const row = [label(r), ...cm.cells[ri].map(cellText)];
    lines.push("| " + row.join(" | ") + " |");
  });

  const stats = [
    "",
    "| Pair | Covered | Total | % |",
    "| --- | --- | --- | --- |",
    ...cm.pair_stats.map(
      (s) => `| ${s.param_a} × ${s.param_b} | ${s.covered} | ${s.total} | ${s.percent}% |`
    ),
  ];

  return (
    `# Covaric pairwise coverage matrix\n\n` +
    `Cells show how many tests cover each value-pair (X = excluded by constraint).\n\n` +
    lines.join("\n") +
    "\n\n## Per-pair coverage\n\n" +
    stats.join("\n") +
    "\n"
  );
}

export function matrixToCsv(cm) {
  const esc = (s) => {
    const str = String(s);
    return /[",\n]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str;
  };
  const rows = [];
  rows.push(["", ...cm.col_axis.map(label)].map(esc).join(","));
  cm.row_axis.forEach((r, ri) => {
    rows.push([label(r), ...cm.cells[ri].map(cellText)].map(esc).join(","));
  });
  return rows.join("\n") + "\n";
}

export function downloadText(text, filename, mime) {
  const blob = new Blob([text], { type: mime || "text/plain" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
