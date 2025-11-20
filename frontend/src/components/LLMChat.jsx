// frontend/src/components/LLMChat.jsx
import React, { useState, useRef } from "react";
import { motion } from "framer-motion";
import axios from "axios";

export default function LLMChat({ symbol }) {
  const [messages, setMessages] = useState([
    {
      role: "agent",
      text:
        "Hi! I'm your market helper. You can ask about any stock (e.g. AAPL, NVDA) " +
        "or say 'where to invest $500', 'small / medium / large budget', 'what are the risks?', etc.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const [recommendations, setRecommendations] = useState(null);
  const [sentiment, setSentiment] = useState(null);
  const [disclaimer, setDisclaimer] = useState(
    "This is general information, not financial advice."
  );
  const [llmError, setLlmError] = useState(null);

  const boxRef = useRef(null);

  // Helper: scroll chat to bottom
  const scrollToBottom = () => {
    if (boxRef.current) {
      boxRef.current.scrollTop = boxRef.current.scrollHeight;
    }
  };

  async function send() {
    const trimmed = input.trim();
    if (!trimmed) return;

    // push user message into history
    const userMsg = { role: "user", text: trimmed };
    setMessages((m) => [...m, userMsg]);
    setInput("");
    setLoading(true);
    setLlmError(null);

    try {
      // Build payload for /chat
      const payload = {
        symbol: symbol || "", // can be empty, backend will try to detect from message
        message: trimmed,
        history: messages.map((m) => ({ role: m.role, text: m.text })),
      };

      const res = await axios.post("http://127.0.0.1:8000/chat", payload);
      const data = res.data || {};

      const replyText =
        data.reply ||
        "No response from chat endpoint. (Check backend /chat implementation.)";

      // Add bot reply to messages
      setMessages((m) => [...m, { role: "agent", text: replyText }]);

      // Save extra info for nice UI
      setRecommendations(data.recommendations || null);
      setSentiment(
        typeof data.sentiment_score === "number" ? data.sentiment_score : null
      );
      setDisclaimer(
        data.disclaimer ||
          "This is general information, not financial advice."
      );
      if (data.llm_error) {
        setLlmError(data.llm_error);
      }
    } catch (err) {
      const errText =
        "Error contacting chat API: " +
        (err.response?.data?.detail || err.message || "Unknown error");
      setMessages((m) => [...m, { role: "agent", text: errText }]);
    } finally {
      setLoading(false);
      setTimeout(scrollToBottom, 50);
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!loading) send();
    }
  }

  return (
    <motion.div
      className="chat-wrap"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >
      {/* Header */}
      <div className="chat-header">
        <div className="title">LLM Chat — Market Helper</div>
        <input
          className="sym-input"
          value={symbol || ""}
          readOnly
          placeholder="Symbol (optional)"
        />
      </div>

      {/* Messages */}
      <div className="chat-body" ref={boxRef}>
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role === "user" ? "user" : "bot"}`}>
            <div className="bubble">{m.text}</div>
          </div>
        ))}
      </div>

      {/* Input row */}
      <div className="chat-controls">
        <input
          className="input-text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything about markets, stocks, or investing..."
        />
        <button className="send-btn" onClick={send} disabled={loading}>
          {loading ? "Thinking..." : "Send"}
        </button>
      </div>

      {/* Recommendation card (if backend returned one) */}
      {recommendations && (
        <div className="rec-card">
          <div className="rec-head">
            <div>
              <div className="alloc-name">
                Suggested Allocation ({recommendations.budget_example || ""})
              </div>
              <div className="alloc-ex">{recommendations.goal}</div>
            </div>
            <div className="pill">allocation idea</div>
          </div>

          <div className="alloc-list">
            {(recommendations.allocations || []).map((a, idx) => (
              <div className="alloc-row" key={idx}>
                <div className="alloc-left">
                  <div className="alloc-name">{a.name}</div>
                  <div className="alloc-ex">{a.example}</div>
                </div>
                <div className="alloc-right">
                  <div className="alloc-pct">{a.pct}%</div>
                  <div className="alloc-bar">
                    <div
                      className="alloc-bar-fill"
                      style={{ width: `${a.pct}%` }}
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>

          {recommendations.notes && (
            <div className="rec-note">{recommendations.notes}</div>
          )}
          {recommendations.note_on_symbol && (
            <div className="rec-note">{recommendations.note_on_symbol}</div>
          )}
        </div>
      )}

      {/* Bottom meta row */}
      <div className="meta-row">
        {sentiment !== null ? (
          <span>News sentiment: {sentiment.toFixed(2)}</span>
        ) : (
          <span>News sentiment: n/a</span>
        )}
        <span className="disclaimer">{disclaimer}</span>
      </div>

      {llmError && (
        <div className="llm-error">
          LLM debug: {typeof llmError === "string" ? llmError : JSON.stringify(llmError)}
        </div>
      )}
    </motion.div>
  );
}
