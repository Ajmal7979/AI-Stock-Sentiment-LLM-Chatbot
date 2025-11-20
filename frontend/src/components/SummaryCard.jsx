import React from "react";
import SentimentMeter from "./SentimentMeter";

export default function SummaryCard({ summary }) {
  if (!summary) return null;

  // defensive unpack
  const { symbol, signal, summary: text, sentiment_score, article_sentiments } = summary || {};

  return (
    <div className="card">
      <h2 style={{ marginTop: 0 }}>{symbol} — {signal}</h2>

      <SentimentMeter value={Number(sentiment_score || 0)} />

      <p><strong>Summary:</strong> {text || "—"}</p>

      <hr />

      <h3>Article Sentiments</h3>
      <ul>
        {(article_sentiments || []).length === 0 && <li>No per-article sentiments</li>}
        {(article_sentiments || []).map((s, i) => {
          const label = Array.isArray(s) ? s[0] : s.label;
          const score = Array.isArray(s) ? s[1] : s.score;
          return <li key={i}>{label} ({Number(score).toFixed(2)})</li>;
        })}
      </ul>
    </div>
  );
}
