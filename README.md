📈 AI Stock Sentiment Analyzer + LLM Chatbot

A full-stack finance AI system that analyzes stock sentiment from real-time news, generates investment signals (BUY / HOLD / SELL), visualizes sentiment history, extracts keywords using TF-IDF, and provides a powerful conversational LLM-powered market chatbot.

This project uses:

FastAPI (Backend)

React.js + Vite (Frontend)

FAISS Vector Store

Sentence Transformer Embeddings

Local LLM (Optional via Ollama)

RSS News Ingestion (SeekingAlpha Format)

🚀 Features
1️⃣ Stock News Ingestion

Fetches stock-related RSS news

Saves articles into SQLite DB

Automatically embeds articles using Sentence Transformers

Saves embeddings into FAISS for semantic search

2️⃣ Sentiment Analysis

For each article, it performs:

Natural language sentiment scoring

Calculation of aggregated sentiment

Generates BUY / HOLD / SELL signals

3️⃣ LLM-Powered Market Chatbot

Your chatbot can:

Answer finance questions

Detect tickers inside chat (e.g., “NVDA price?”)

Give allocation recommendations

Explain concepts like ETFs, risk, diversification

Works even without an LLM (fallback answers included)

4️⃣ Sentiment History Charts

Shows last 30 days daily sentiment

Great for visualizing trends

5️⃣ Keyword Extraction (TF-IDF)

Extracts top keywords from news:

Useful for trend detection

Shows market themes

6️⃣ Fully Styled Modern UI

Includes:

Dark mode

Glassmorphism UI

Real chatbot-style message bubbles

Allocation cards with animated bars

📁 Project Structure
AI-Stock-Sentiment-LLM-Chatbot/
│
├── backend/
│   ├── app/
│   │   ├── main.py                # Main API
│   │   ├── ingest.py              # RSS ingestion
│   │   ├── db.py                  # SQLite DB
│   │   ├── embeddings.py          # SentenceTransformers
│   │   ├── summarizer.py          # News summarizer
│   │   ├── sentiment.py           # Sentiment analyzer
│   │   ├── vectorstore.py         # FAISS storage
│   │   ├── llm_ollama.py          # Local LLM (optional)
│   │   └── llm_utils.py           # Safe JSON parser
│   ├── requirements.txt
│   └── README.md
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatBot.jsx
│   │   │   ├── LLMChat.jsx
│   │   │   └── SentimentChart.jsx
│   │   ├── App.jsx
│   │   └── index.css
│   └── package.json
│
└── README.md
