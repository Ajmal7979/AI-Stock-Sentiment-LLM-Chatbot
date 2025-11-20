import React from "react";

export default function ArticleList({ articles }) {
  if (!articles || articles.length === 0) return null;

  return (
    <div className="card">
      <h3>Articles</h3>
      <ul>
        {articles.map((a) => (
          <li key={a.id} style={{ marginBottom: 8 }}>
            <a href={a.url} target="_blank" rel="noreferrer">{a.title}</a><br />
            <small>{a.published}</small>
          </li>
        ))}
      </ul>
    </div>
  );
}
