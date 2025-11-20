import React, { useState, useEffect, useRef } from "react";
import "./ChatBot.css";

/**
 * ChatBot component
 * Props: none (reads symbol from an input inside)
 *
 * Expects backend /chat endpoint at http://127.0.0.1:8000/chat
 */
export default function ChatBot() {
  const [symbol, setSymbol] = useState("AAPL");
  const [message, setMessage] = useState("");
  const [history, setHistory] = useState([]); // {from: "user"|"bot", text: string}
  const [loading, setLoading] = useState(false);
  const [lastResp, setLastResp] = useState(null);
  const bottomRef = useRef(null);

  useEffect(() => {
    // initial greeting
    pushBot(`Hi — ask about ${symbol}. You can ask "can we buy", "where to invest $500", or "what are the risks?"`);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [history]);

  function pushUser(text) {
    setHistory((h) => [...h, { from: "user", text }]);
  }
  function pushBot(text) {
    setHistory((h) => [...h, { from: "bot", text }]);
  }

  async function sendMessage(e) {
    e?.preventDefault();
    const txt = message.trim();
    if (!txt) return;
    pushUser(txt);
    setMessage("");
    setLoading(true);
    try {
      const res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symbol, message: txt, history }),
      });
      const data = await res.json();
      // Prefer friendly reply text
      const reply = (data && (data.reply || data.llm_raw || JSON.stringify(data))) || "Sorry, no reply.";
      setLastResp(data);
      pushBot(reply);
    } catch (err) {
      pushBot("Network error: could not reach backend. Is it running?");
      console.error(err);
    } finally {
      setLoading(false);
    }
  }

  // Render recommendation card if present in lastResp
  function RecommendationCard({ rec }) {
    if (!rec) return null;
    return (
      <div className="rec-card glass">
        <div className="rec-head">
          <div><strong>Budget</strong>: {rec.budget_example}</div>
          <div className="pill">Suggestion</div>
        </div>
        <div className="rec-goal">{rec.goal}</div>
        <div className="alloc-list">
          {rec.allocations.map((a, i) => (
            <div key={i} className="alloc-row">
              <div className="alloc-left">
                <div className="alloc-name">{a.name}</div>
                <div className="alloc-ex">{a.example}</div>
              </div>
              <div className="alloc-right">
                <div className="alloc-pct">{a.pct}%</div>
                <div className="alloc-bar">
                  <div className="alloc-bar-fill" style={{ width: `${a.pct}%` }} />
                </div>
              </div>
            </div>
          ))}
        </div>
        {rec.note_on_symbol && <div className="rec-note">{rec.note_on_symbol}</div>}
        <div className="rec-footer">{rec.notes}</div>
      </div>
    );
  }

  return (
    <div className="chat-wrap">
      <div className="chat-header glass">
        <div className="title">LLM Chat — Market Helper</div>
        <div className="controls">
          <input className="sym-input" value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} />
        </div>
      </div>

      <div className="chat-body">
        {history.map((m, idx) => (
          <div key={idx} className={`msg ${m.from === "user" ? "user" : "bot"}`}>
            <div className="bubble">{m.text}</div>
          </div>
        ))}
        <div ref={bottomRef} />

        {/* show recommendation card if last response had recommendations */}
        {lastResp && lastResp.recommendations && (
          <div style={{ padding: "12px" }}>
            <RecommendationCard rec={lastResp.recommendations} />
          </div>
        )}

        {/* show disclaimer or llm_error under the chat */}
        {lastResp && (
          <div className="meta-row">
            {lastResp.disclaimer && <div className="disclaimer">{lastResp.disclaimer}</div>}
            {lastResp.llm_error && <div className="llm-error">LLM debug: {String(lastResp.llm_error)}</div>}
          </div>
        )}
      </div>

      <form className="chat-controls" onSubmit={sendMessage}>
        <input
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder='Ask e.g. "can we buy", "where invest $500"'
          className="input-text"
        />
        <button type="submit" className="send-btn" disabled={loading}>
          {loading ? "..." : "Send"}
        </button>
      </form>
    </div>
  );
}
