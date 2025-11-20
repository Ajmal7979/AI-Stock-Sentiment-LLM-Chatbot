import React from "react";

export default function SentimentMeter({ value = 0 }) {
  // clamp to [-5,5] (your backend used sums; clamp for UI)
  const v = Math.max(-5, Math.min(5, Number(value)));
  const percent = ((v + 5) / 10) * 100;
  return (
    <div>
      <div className="meter" aria-hidden>
        <div className="meter-fill" style={{ width: `${percent}%` }} />
      </div>
      <div style={{ fontSize: 13, color: "#333" }}>Score: {v.toFixed(2)}</div>
    </div>
  );
}
