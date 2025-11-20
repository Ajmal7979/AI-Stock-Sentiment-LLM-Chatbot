// frontend/src/components/KeywordsCloud.jsx
import React from "react";
import ReactWordCloud from "react-wordcloud";

export default function KeywordsCloud({ keywords = [] }) {
  if (!keywords || keywords.length === 0) {
    return <div className="card wordcloud-wrap fade-in"><div className="card-title">Trending Keywords</div><div style={{padding:12,color:'var(--muted)'}}>No keywords yet.</div></div>;
  }

  const options = {
    rotations: 2,
    rotationAngles: [-10, 10],
    fontSizes: [14, 42],
    enableTooltip: true,
  };

  return (
    <div className="card wordcloud-wrap fade-in">
      <div className="card-head">
        <div className="card-title">Trending Keywords</div>
        <div className="pill">keywords</div>
      </div>
      <div style={{height:190}}>
        <ReactWordCloud words={keywords} options={options} />
      </div>
    </div>
  );
}
