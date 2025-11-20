// frontend/src/components/SentimentChart.jsx
import React from "react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

export default function SentimentChart({ data = [] }) {
  if (!data || data.length === 0) {
    return (
      <div className="card chart-wrap">
        <div className="card-head"><div className="card-title">Sentiment (last N days)</div></div>
        <div style={{padding:18, color:'var(--muted)'}}>No sentiment history yet.</div>
      </div>
    );
  }

  return (
    <div className="card chart-wrap fade-in">
      <div className="card-head">
        <div className="card-title">Sentiment (daily average)</div>
        <div className="pill">score</div>
      </div>
      <ResponsiveContainer width="100%" height="80%">
        <AreaChart data={data}>
          <defs>
            <linearGradient id="gradScore" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#7c3aed" stopOpacity={0.9}/>
              <stop offset="95%" stopColor="#06b6d4" stopOpacity={0.2}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 6" opacity={0.06} />
          <XAxis dataKey="date" tick={{ fontSize: 12, fill: "var(--muted)" }} />
          <YAxis tick={{ fontSize: 12, fill: "var(--muted)" }} />
          <Tooltip />
          <Area type="monotone" dataKey="score" stroke="#7c3aed" fill="url(#gradScore)" fillOpacity={0.8} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
