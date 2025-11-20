// frontend/src/App.jsx
import React, { useState, useEffect } from "react";
import "./styles.css";

import SearchBar from "./components/SearchBar";
import SummaryCard from "./components/SummaryCard";
import ArticleList from "./components/ArticleList";
import SentimentChart from "./components/SentimentChart";
import KeywordsCloud from "./components/KeywordsCloud";
// replaced LLMChat with Chatbot (new component)
import Chatbot from "./components/ChatBot";
import LLMAnalysisCard from "./components/LLMAnalysisCard";

import {
  ingest,
  getSummary, 
  getArticles,
  getAnalysis,
  getSentimentHistory,
  getKeywords,
} from "./api";

export default function App() {
  const [symbol, setSymbol] = useState("AAPL");
  const [loading, setLoading] = useState(false);
  const [summary, setSummary] = useState(null);
  const [articles, setArticles] = useState([]);
  const [history, setHistory] = useState([]);
  const [keywords, setKeywords] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [error, setError] = useState(null);

  // quick load when app opens (load extras only)
  useEffect(() => {
    if (symbol) {
      loadExtras(symbol);
      // do not auto-ingest on mount (user triggers analyze)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function loadExtras(sym) {
    try {
      const [hRes, kwRes] = await Promise.allSettled([
        getSentimentHistory(sym),
        getKeywords(sym),
      ]);
      if (hRes.status === "fulfilled")
        setHistory(hRes.value?.data || hRes.value || []);
      if (kwRes.status === "fulfilled")
        setKeywords(kwRes.value?.data || kwRes.value || []);
    } catch (e) {
      // ignore
    }
  }

  // main analyze flow: ingest -> summary+articles -> analysis + extras
  async function analyze(submittedSymbol) {
    const sym = (submittedSymbol || symbol || "").trim().toUpperCase();
    if (!sym) {
      setError("Please enter a stock symbol (e.g. AAPL, MSFT).");
      return;
    }
    setSymbol(sym);
    setError(null);
    setLoading(true);

    try {
      // 1) ingest (RSS fetch + store)
      await ingest(sym);

      // 2) fetch summary + articles in parallel (fast)
      const [sRes, aRes] = await Promise.all([getSummary(sym), getArticles(sym)]);
      setSummary(sRes?.data ?? null);
      setArticles(Array.isArray(aRes?.data) ? aRes.data : []);

      // 3) call analysis (LLM) - can be slow
      try {
        const an = await getAnalysis(sym);
        setAnalysis(an?.data ?? null);
      } catch (e) {
        console.warn("analysis error", e);
        setAnalysis(null);
      }

      // 4) fetch extras (history & keywords) in parallel
      try {
        const [hRes, kwRes] = await Promise.allSettled([
          getSentimentHistory(sym),
          getKeywords(sym),
        ]);
        if (hRes.status === "fulfilled")
          setHistory(hRes.value?.data || hRes.value || []);
        if (kwRes.status === "fulfilled")
          setKeywords(kwRes.value?.data || kwRes.value || []);
      } catch (e) {
        // swallow
      }
    } catch (err) {
      console.error("Analyze error:", err);
      setError(err?.response?.data || err.message || "Unknown error");
      setSummary(null);
      setArticles([]);
      setAnalysis(null);
      setHistory([]);
      setKeywords([]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-wrap">
      <div className="header">
        <div className="brand">AI Stock Sentiment Analyzer</div>
        <div className="subtitle">Local LLM • Free stack • Interactive dashboard</div>
      </div>

      <div className="card controls">
        <SearchBar defaultSymbol={symbol} onSubmit={(s) => analyze(s)} />
        <div style={{ marginLeft: 12 }}>
          <button
            className="btn"
            onClick={() => analyze(symbol)}
            disabled={loading}
            title="Fetch latest articles, compute summary, sentiment and LLM analysis"
          >
            {loading ? "Processing..." : "Analyze"}
          </button>
        </div>
        <div style={{ marginLeft: 12 }} className="hint">
          {loading ? "Working: ingesting & indexing..." : "Enter symbol and click Analyze"}
        </div>
      </div>

      {error && (
        <div style={{ color: "salmon", margin: "8px 0" }}>Error: {String(error)}</div>
      )}

      <div className="grid">
        {/* LEFT: main column */}
        <div>
          <SummaryCard summary={summary} />
          <SentimentChart data={history} />
          <KeywordsCloud keywords={keywords} />
          <ArticleList articles={articles} />
        </div>

        {/* RIGHT: side column */}
        <div>
          {/* Chatbot replaced old LLMChat - it accepts symbol prop */}
          <Chatbot symbol={symbol} />
          {analysis && (
            <div className="card" style={{ marginTop: 12 }}>
              <div className="card-head">
                <div className="card-title">LLM Analysis (raw)</div>
                <div className="pill">thesis</div>
              </div>
              <pre style={{ whiteSpace: "pre-wrap", fontSize: 13, margin: 0 }}>
                {typeof analysis === "string" ? analysis : JSON.stringify(analysis, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
