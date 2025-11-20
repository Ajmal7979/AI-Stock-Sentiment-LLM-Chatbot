// frontend/src/components/SearchBar.jsx
import React, { useState, useEffect } from "react";

export default function SearchBar({ onSubmit, defaultSymbol = "AAPL" }) {
  const [value, setValue] = useState(defaultSymbol);

  useEffect(() => {
    setValue(defaultSymbol);
  }, [defaultSymbol]);

  function submit(e) {
    e && e.preventDefault();
    const s = (value || "").trim().toUpperCase();
    if (!s) return;
    if (typeof onSubmit === "function") onSubmit(s);
  }

  return (
    <form onSubmit={submit} style={{ display: "flex", gap: 8, width: "100%" }}>
      <input
        aria-label="stock symbol"
        className="input"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder="Enter symbol e.g. AAPL"
      />
      <button type="submit" className="btn">Analyze</button>
    </form>
  );
}
