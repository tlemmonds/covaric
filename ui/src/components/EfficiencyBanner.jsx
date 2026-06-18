import React from "react";

// Compact value-add strip shown above the Test cases table.
export default function EfficiencyBanner({ eff }) {
  if (!eff) return null;
  const tw = eff.strength === 2 ? "pairwise" : `${eff.strength}-way`;
  return (
    <div className="eff-banner">
      <span className="eff-banner-big">{eff.num_tests}</span>
      <span className="eff-banner-text">
        tests instead of <strong>{eff.exhaustive_display}</strong> exhaustive —{" "}
        <span className="ok-text">{eff.reduction_percent}% fewer</span>, yet{" "}
        <strong>{eff.coverage_percent}%</strong> {tw} coverage.
      </span>
    </div>
  );
}
