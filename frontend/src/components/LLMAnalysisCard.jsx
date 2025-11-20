// frontend/src/components/LLMAnalysisCard.jsx
import React from "react";

/**
 * Expects prop `analysis` which may be:
 * - a string (raw LLM text)
 * - an object (JSON parsed from LLM)
 *
 * Display fields: thesis, suggestion, risks (list)
 */
export default function LLMAnalysisCard({ analysis }) {
  if (!analysis) return null;

  let parsed = null;
  if (typeof analysis === "string") {
    // try parse as JSON
    try {
      parsed = JSON.parse(analysis);
    } catch (e) {
      parsed = null;
    }
  } else {
    parsed = analysis;
  }

  return (
    <div className="card fade-in" style={{ marginTop: 12 }}>
      <div className="card-head">
        <div className="card-title">LLM Investment Thesis</div>
        <div className="pill">AI</div>
      </div>

      {parsed ? (
        <div style={{ fontSize: 14, lineHeight: 1.45 }}>
          {parsed.thesis && (
            <>
              <div style={{ fontWeight: 700, marginBottom: 6 }}>Thesis</div>
              <div style={{ marginBottom: 10 }}>{parsed.thesis}</div>
            </>
          )}

          {parsed.suggestion && (
            <>
              <div style={{ fontWeight: 700, marginBottom: 6 }}>Suggestion</div>
              <div style={{ marginBottom: 10 }}>{parsed.suggestion}</div>
            </>
          )}

          {parsed.risks && Array.isArray(parsed.risks) && (
            <>
              <div style={{ fontWeight: 700, marginBottom: 6 }}>Top Risks</div>
              <ul style={{ marginTop: 0 }}>
                {parsed.risks.map((r, i) => (
                  <li key={i} style={{ marginBottom: 6 }}>{r}</li>
                ))}
              </ul>
            </>
          )}
        </div>
      ) : (
        <div style={{ whiteSpace: "pre-wrap", fontSize: 13 }}>{typeof analysis === "string" ? analysis : JSON.stringify(analysis, null, 2)}</div>
      )}
    </div>
  );
}
