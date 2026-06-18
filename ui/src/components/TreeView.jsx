import React from "react";

// A read-only radial mind-map of the model: a central feature node with curved
// colored branches out to each parameter, and from each parameter out to its
// values. Laid out left → right and sized to its content (the container
// scrolls for large models). Pure SVG, no dependencies.

const PALETTE = ["#4f9dff", "#22b8cf", "#2ea043", "#e5534b", "#f0883e", "#a371f7", "#d2a106"];

const ROW = 28; // vertical space per leaf value
const PAD = 26; // top/bottom padding
const ROOT_X = 80;
const PARAM_X = 280;
const VALUE_X = 500;

// A smooth horizontal S-curve between two points.
function curve(x1, y1, x2, y2) {
  const mx = (x1 + x2) / 2;
  return `M ${x1} ${y1} C ${mx} ${y1}, ${mx} ${y2}, ${x2} ${y2}`;
}

export default function TreeView({ name, parameters }) {
  if (!parameters.length) {
    return (
      <div className="tree-empty muted">
        Add a parameter (e.g. <code>Gender: Female, Male, Other</code>) to see the tree.
      </div>
    );
  }

  // Assign every value a vertical slot, then center each parameter on its values.
  let leaf = 0;
  const params = parameters.map((p, pi) => {
    const values = p.values.map((label) => {
      const y = PAD + leaf * ROW + ROW / 2;
      leaf += 1;
      return { label, y };
    });
    const y = (values[0].y + values[values.length - 1].y) / 2;
    return { name: p.name, values, y, color: PALETTE[pi % PALETTE.length] };
  });

  const height = PAD * 2 + leaf * ROW;
  const rootY = height / 2;
  const longestValue = Math.max(...params.flatMap((p) => p.values.map((v) => v.label.length)));
  const width = VALUE_X + 16 + Math.max(60, longestValue * 8);

  return (
    <div className="tree-wrap">
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} className="tree-svg" role="img"
           aria-label="Parameter and value mind-map">
        {/* root → parameter branches */}
        {params.map((p) => (
          <path key={`b-${p.name}`} d={curve(ROOT_X + 60, rootY, PARAM_X - p.name.length * 4 - 6, p.y)}
                stroke={p.color} strokeWidth="2.5" fill="none" />
        ))}
        {/* parameter → value twigs */}
        {params.map((p) =>
          p.values.map((v, vi) => (
            <path key={`t-${p.name}-${vi}`} d={curve(PARAM_X + p.name.length * 4 + 6, p.y, VALUE_X - 6, v.y)}
                  stroke={p.color} strokeWidth="1.8" fill="none" opacity="0.85" />
          ))
        )}

        {/* root node */}
        <rect x={ROOT_X - 60} y={rootY - 17} width="120" height="34" rx="9" className="tree-root-box" />
        <text x={ROOT_X} y={rootY + 5} textAnchor="middle" className="tree-root-text">
          {name || "Model"}
        </text>

        {/* parameter labels */}
        {params.map((p) => (
          <text key={`pl-${p.name}`} x={PARAM_X} y={p.y + 4} textAnchor="middle" className="tree-param" fill={p.color}>
            {p.name}
          </text>
        ))}

        {/* value labels */}
        {params.map((p) =>
          p.values.map((v, vi) => (
            <text key={`vl-${p.name}-${vi}`} x={VALUE_X} y={v.y + 4} className="tree-value">
              {v.label}
            </text>
          ))
        )}
      </svg>
    </div>
  );
}
