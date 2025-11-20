export const getSentimentHistory = (symbol) => API.get("/sentiment_history", { params: { symbol } });
export const getKeywords = (symbol) => API.get("/keywords", { params: { symbol } });
export const getAnalysis = (symbol) => API.get("/analysis", { params: { symbol } });


import axios from "axios";

const API = axios.create({
  baseURL: "http://127.0.0.1:8000",
  timeout: 600000, // generous timeout for initial model downloads (ms)
});

export const ingest = (symbol) => API.post("/ingest", { symbol });

export const getSummary = (symbol) => API.get("/summary", { params: { symbol } });

export const getArticles = (symbol) => API.get("/articles", { params: { symbol } });
