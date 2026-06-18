// Lightweight client-side extractor for the parameter → value tree.
//
// It pulls just the `Name: v1, v2, …` parameter declarations out of the
// PICT-inspired model text so the tree view can render live as the user
// types — no server round-trip. Constraint lines (IF/FORBID or anything with
// a `[`) are skipped: the tree visualizes test *ideas*, not the rules between
// them. The recognition logic mirrors covaric/model/loader.py's text parser.

function stripComment(line) {
  const i = line.indexOf("#");
  return i < 0 ? line : line.slice(0, i);
}

function isConstraintLine(line) {
  const u = line.toUpperCase();
  return u.startsWith("IF ") || u.startsWith("FORBID ") || line.includes("[");
}

export function parseParameters(text) {
  const params = [];
  for (const raw of (text || "").split(/\r?\n/)) {
    const line = stripComment(raw).trim();
    if (!line || isConstraintLine(line)) continue;
    const idx = line.indexOf(":");
    if (idx < 0) continue;
    const name = line.slice(0, idx).trim();
    const values = line
      .slice(idx + 1)
      .split(",")
      .map((v) => v.trim())
      .filter(Boolean);
    if (name && values.length) params.push({ name, values });
  }
  return params;
}
