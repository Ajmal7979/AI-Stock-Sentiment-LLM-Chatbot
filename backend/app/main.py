from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .db import init_db, list_articles
from .ingest import fetch_rss_and_store
from .embeddings import embed_texts, EMB_MODEL
from .vectorstore import init_store, FAISS_STORE
from .sentiment import analyze_sentiment
from .summarizer import summarize_text

import numpy as np
from collections import defaultdict
from datetime import datetime
from typing import List, Optional, Dict, Any
import re

# optional: sklearn
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
except Exception:
    TfidfVectorizer = None

# optional: local LLM wrapper
try:
    from .llm_ollama import generate_investment_thesis
except Exception:
    generate_investment_thesis = None

app = FastAPI(title="AI Stock Sentiment MVP")

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()
    dim = EMB_MODEL.get_sentence_embedding_dimension()
    init_store(dim)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class IngestRequest(BaseModel):
    symbol: str
    rss_url: Optional[str] = None


class ChatRequest(BaseModel):
    symbol: Optional[str] = None
    message: str
    history: Optional[List[dict]] = None


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
def _is_greeting(msg: str) -> bool:
    msg = msg.lower().strip()
    greetings = [
        "hi",
        "hello",
        "hey",
        "how are you",
        "how's it going",
        "good morning",
        "good evening",
    ]
    return any(g in msg for g in greetings)


def _extract_budget(msg: str) -> Optional[float]:
    """Try to detect numeric budget like '$500', '5000', etc."""
    m = re.search(r"\$?([0-9]{2,}(?:[,0-9]*)?(?:\.\d+)?)", msg.replace(",", ""))
    if m:
        try:
            return float(m.group(1))
        except Exception:
            return None

    low_words = ["small", "low", "beginner", "tiny"]
    mid_words = ["medium", "moderate"]
    high_words = ["high", "large", "huge", "big"]

    if any(w in msg for w in low_words):
        return 500.0
    if any(w in msg for w in mid_words):
        return 5000.0
    if any(w in msg for w in high_words):
        return 20000.0
    return None


def _budget_tier(budget: Optional[float]) -> str:
    if budget is None:
        return "unspecified"
    if budget < 1000:
        return "small"
    if budget < 10000:
        return "medium"
    return "large"


def _extract_symbol_from_message(message: str) -> Optional[str]:
    """
    Guess a stock symbol from text (NVDA, AAPL, MSFT ...).
    Very simple: look for 2–5 letter uppercase tokens, skip common words.
    """
    upper = message.upper()
    candidates = re.findall(r"\b[A-Z]{2,5}\b", upper)

    blacklist = {
        "AM",
        "CAN",
        "BUY",
        "SELL",
        "HOLD",
        "ETF",
        "ETFS",
        "HIGH",
        "LOW",
        "THE",
        "AND",
        "ARE",
        "YOU",
        "WHAT",
        "WHERE",
        "HOW",
        "WHY",
        "WITH",
        "THIS",
        "THAT",
        "STOCK",
        "STOCKS",
        "PRICE",
        "TODAY",
    }

    for c in candidates:
        if c not in blacklist:
            return c
    return None


def _recommend_by_tier(
    tier: str, base_symbol: str, sentiment_score: float
) -> Dict[str, Any]:
    """
    Return a sample recommendation object for a budget tier.
    NOT real financial advice – just heuristic.
    """
    base_symbol = base_symbol.upper() if base_symbol else ""
    diversify_more = sentiment_score < -0.5

    if tier == "small":
        return {
            "budget_example": "< $1,000",
            "goal": "Start with low-cost, diversified holdings + fractional shares (if available).",
            "allocations": [
                {
                    "name": "Total market ETF (broad/diversified)",
                    "example": "VTI / VOO / SPY (or regional equivalent)",
                    "pct": 60 if not diversify_more else 70,
                },
                {
                    "name": "Blue-chip single stocks (fractional)",
                    "example": base_symbol or "Large-cap leaders (AAPL, MSFT, etc.)",
                    "pct": 25 if not diversify_more else 15,
                },
                {
                    "name": "Cash or short-term bonds",
                    "example": "Cash or bond ETF (BND, etc.)",
                    "pct": 15,
                },
            ],
            "notes": "Use fractional shares if your broker supports them; keep fees low.",
        }

    if tier == "medium":
        return {
            "budget_example": "$1,000 – $10,000",
            "goal": "Build a diversified core with some growth exposure.",
            "allocations": [
                {
                    "name": "Core ETFs (total market / large cap)",
                    "example": "VTI / VOO + a bond ETF",
                    "pct": 50 if not diversify_more else 60,
                },
                {
                    "name": "Growth / sector ETFs & leaders",
                    "example": "Tech ETFs (QQQ) + names like AAPL, MSFT",
                    "pct": 30 if not diversify_more else 20,
                },
                {
                    "name": "Cash / short-term bonds",
                    "example": "Cash, BND, SHV etc.",
                    "pct": 20,
                },
            ],
            "notes": "Dollar-cost averaging and yearly rebalancing help manage risk.",
        }

    # large
    return {
        "budget_example": "> $10,000",
        "goal": "Diversified core + satellites + clear risk allocation.",
        "allocations": [
            {
                "name": "Core broad-market ETFs",
                "example": "VTI / VOO + international ETF like VXUS",
                "pct": 40,
            },
            {
                "name": "Growth / sector / conviction",
                "example": "Tech leaders (AAPL, MSFT, NVDA, etc.) + sector ETFs",
                "pct": 30,
            },
            {
                "name": "Fixed income / stability",
                "example": "Bond ETFs, laddered bonds",
                "pct": 20,
            },
            {
                "name": "Alternatives / cash",
                "example": "Gold, REITs, or cash buffer",
                "pct": 10,
            },
        ],
        "notes": "Consider tax-advantaged accounts and professional advice for large sums.",
    }


# ---------------------------------------------------------------------------
# Ingest / articles / summary
# ---------------------------------------------------------------------------
@app.post("/ingest")
def ingest(req: IngestRequest):
    count = fetch_rss_and_store(req.symbol, req.rss_url)
    arts = list_articles(req.symbol)
    texts = [a["content"] or a["title"] for a in arts]
    if len(texts) == 0:
        return {"ingested": 0}

    embs = embed_texts(texts)
    metadatas = [
        {
            "id": a["id"],
            "title": a["title"],
            "url": a["url"],
            "published": a["published"],
            "symbol": a["symbol"],
        }
        for a in arts
    ]

    from .vectorstore import init_store as _init_store, FAISS_STORE as _FAISS_STORE

    _init_store(embs.shape[1])
    _FAISS_STORE.add(embs, metadatas)
    return {"ingested": count, "indexed": len(texts)}


@app.get("/articles")
def get_articles(symbol: str = None):
    return list_articles(symbol)


@app.get("/summary")
def get_summary(symbol: str):
    arts = list_articles(symbol)
    if len(arts) == 0:
        raise HTTPException(status_code=404, detail="no articles for symbol")

    combined = "\n\n".join([a["title"] + "\n" + (a["content"] or "") for a in arts[:5]])
    summary = summarize_text(combined, max_length=100)

    scores = []
    for a in arts[:5]:
        res = analyze_sentiment(a["content"] or a["title"])
        if isinstance(res, dict):
            label = res.get("label")
            score = float(res.get("score", 0.0))
        else:
            label = res["label"]
            score = float(res["score"])
        scores.append((label, score))

    num = 0.0
    for label, score in scores:
        if label and label.upper() == "POSITIVE":
            num += score
        else:
            num -= score

    if num > 1.0:
        signal = "BUY"
    elif num < -1.0:
        signal = "SELL"
    else:
        signal = "HOLD"

    return {
        "symbol": symbol,
        "summary": summary,
        "sentiment_score": num,
        "signal": signal,
        "article_sentiments": scores,
    }


# ---------------------------------------------------------------------------
# Analysis endpoint (LLM + upsert to vector store)
# ---------------------------------------------------------------------------
@app.get("/analysis")
def get_analysis(symbol: str):
    try:
        from .llm_utils import safe_parse_json
    except Exception:
        import json

        def safe_parse_json(text: str):
            try:
                return json.loads(text), None
            except Exception as e:
                return None, f"parse error: {e}"

    arts = list_articles(symbol)
    if len(arts) == 0:
        raise HTTPException(status_code=404, detail="no articles for symbol")

    combined = "\n\n".join(
        [a["title"] + "\n" + (a.get("content") or "") for a in arts[:6]]
    )
    summary_text = summarize_text(combined, max_length=120)
    top_titles = [a["title"] for a in arts[:6]]

    llm_raw: Any = "LLM not configured"
    if generate_investment_thesis is not None:
        try:
            llm_raw = generate_investment_thesis(summary_text, top_titles)
        except Exception as e:
            llm_raw = f"LLM error: {e}"

    llm_parsed = None
    llm_error = None
    if isinstance(llm_raw, dict):
        llm_parsed = llm_raw
    else:
        parsed, err = safe_parse_json(str(llm_raw))
        if parsed is not None:
            llm_parsed = parsed
        else:
            llm_error = err or "unknown JSON parse error"

    texts = [a.get("content") or a.get("title") for a in arts]
    embs = embed_texts(texts)
    metadatas = [
        {
            "title": a["title"],
            "url": a["url"],
            "published": a["published"],
            "symbol": a["symbol"],
        }
        for a in arts
    ]

    try:
        vecs = embs.tolist() if hasattr(embs, "tolist") else list(map(list, embs))
        init_store(len(vecs[0]) if vecs else embs.shape[1])
        FAISS_STORE.add(np.array(vecs), metadatas)
    except Exception as e:
        print("Warning: FAISS upsert failed:", e)

    result: Dict[str, Any] = {
        "symbol": symbol,
        "summary": summary_text,
        "llm_raw": llm_raw,
        "llm_parsed": llm_parsed,
    }
    if llm_error:
        result["llm_error"] = llm_error
    return result


# ---------------------------------------------------------------------------
# Chat endpoint
# ---------------------------------------------------------------------------
@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    """
    Chatbot endpoint:
      - Detects ticker from message or uses provided symbol.
      - If there is news, uses summary + sentiment.
      - If no news, acts as generic investing helper.
    """
    message = (req.message or "").strip()
    if not message:
        return {
            "reply": (
                "Say something like 'AAPL', 'Can we buy NVDA?', "
                "or 'Where to invest 5000?'."
            ),
            "recommendations": None,
            "sentiment_score": None,
            "context": {},
            "disclaimer": "General information only; not financial advice.",
        }

    base_symbol = (req.symbol or "").upper().strip()
    detected_symbol = _extract_symbol_from_message(message)
    symbol = detected_symbol or base_symbol

    lower = message.lower()

    # ------------------------------------------------------------------
    # If we have a symbol, try to load articles (no auto-ingest here to
    # keep things simple – ingest via main UI, or you can call /ingest first)
    # ------------------------------------------------------------------
    arts = list_articles(symbol) if symbol else []

    # =================== NO ARTICLES / GENERIC CHAT ===================
    if not arts:
        # greeting
        if _is_greeting(message):
            return {
                "reply": (
                    "Hi! I'm your market helper. You can ask things like:\n"
                    "- 'Can I buy AAPL now?'\n"
                    "- 'Where to invest $500 or $5000?'\n"
                    "- 'What are the risks of tech stocks?'\n\n"
                    "I can't show live prices, but I can explain concepts, "
                    "risk levels and diversification."
                ),
                "recommendations": None,
                "sentiment_score": None,
                "context": {},
                "disclaimer": "This is general information, not financial advice.",
            }

        # budget-style questions
        wants_recommendation = any(
            w in lower
            for w in [
                "where to invest",
                "where should i invest",
                "recommend",
                "should i buy",
                "suggest",
                "invest",
            ]
        )
        budget = _extract_budget(lower)
        tier = _budget_tier(budget)

        if wants_recommendation and budget is None:
            return {
                "reply": (
                    "I can give generic allocations by budget. "
                    "Tell me your budget (for example '<$1k', '$1k-$10k', '>10k' "
                    "or say 'small', 'medium', 'large')."
                ),
                "recommendations": None,
                "sentiment_score": None,
                "context": {},
                "disclaimer": "Not financial advice.",
            }

        if wants_recommendation:
            rec = _recommend_by_tier(tier, "", 0.0)
            alloc_strings = [
                "{} ({}%)".format(p["name"], p["pct"]) for p in rec["allocations"]
            ]
            alloc_line = "Allocations: " + ", ".join(alloc_strings)

            reply = (
                "Here's a generic diversified allocation suggestion for a "
                f"{tier} budget:\n\n{rec['goal']}\n{alloc_line}\n\nNotes: {rec.get('notes')}"
            )
            return {
                "reply": reply,
                "recommendations": rec,
                "sentiment_score": 0.0,
                "context": {},
                "disclaimer": "Not financial advice. Consider your own risk tolerance.",
            }

        # generic explanation fallback
        return {
            "reply": (
                "I don't have recent news for a specific ticker here, "
                "but I can still talk about investing basics, diversification, "
                "risk levels and budgeting.\n\n"
                "Try questions like:\n"
                "- 'Explain what an ETF is'\n"
                "- 'Difference between value and growth stocks'\n"
                "- 'How should a beginner think about risk?'\n\n"
                "For live prices, use a site like Yahoo Finance or your broker app."
            ),
            "recommendations": None,
            "sentiment_score": None,
            "context": {},
            "disclaimer": "This is general information, not financial advice.",
        }

    # =================== WE HAVE ARTICLES (symbol has news) ===================
    combined = "\n\n".join(
        [a["title"] + "\n" + (a.get("content") or "") for a in arts[:6]]
    )
    summary_text = summarize_text(combined, max_length=120)

    scores = []
    for a in arts[:6]:
        try:
            r = analyze_sentiment(a.get("content") or a.get("title"))
            if isinstance(r, dict):
                lab = r.get("label", "").upper()
                sc = float(r.get("score", 0.0))
            else:
                lab = r["label"].upper()
                sc = float(r["score"])
            scores.append(sc if lab == "POSITIVE" else -sc)
        except Exception:
            pass
    sentiment_score = float(sum(scores) / len(scores)) if scores else 0.0

    # Greeting
    if _is_greeting(message):
        reply = (
            f"Hi — I'm good, thanks! I can help with quick market views and "
            f"investment suggestions for {symbol}. Recent sentiment for {symbol} is "
            f"{sentiment_score:.2f}. Ask 'where to invest' or "
            "'suggest for $500 / small / medium / high budget'."
        )
        return {
            "reply": reply,
            "recommendations": None,
            "sentiment_score": round(sentiment_score, 4),
            "context": {
                "summary": summary_text,
                "top_titles": [a["title"] for a in arts[:6]],
                "symbol": symbol,
            },
            "disclaimer": "This is general information, not financial advice.",
        }

    # price questions (no live data, but explain)
    if "price" in lower or "quote" in lower:
        reply = (
            f"I can't give live prices for {symbol}. "
            "For the latest quote, please check your broker app or a site like "
            "Yahoo Finance / Google Finance.\n\n"
            f"From recent news, my sentiment score for {symbol} is {sentiment_score:.2f}."
        )
        return {
            "reply": reply,
            "recommendations": None,
            "sentiment_score": round(sentiment_score, 4),
            "context": {
                "summary": summary_text,
                "top_titles": [a["title"] for a in arts[:6]],
                "symbol": symbol,
            },
            "disclaimer": "Not real-time market data; general information only.",
        }

    # budget recommendations with symbol context
    wants_recommendation = any(
        w in lower
        for w in [
            "where to invest",
            "where should i invest",
            "recommend",
            "should i buy",
            "suggest",
            "invest",
        ]
    )
    budget = _extract_budget(lower)
    tier = _budget_tier(budget)

    if wants_recommendation and budget is None:
        reply = (
            "I can give recommendations by budget. What budget do you have in mind? "
            "(e.g. <$1k, $1k-$10k, >$10k). Or say 'small', 'medium', or 'large' budget — "
            "I'll give a suggested allocation and reasons."
        )
        return {
            "reply": reply,
            "recommendations": None,
            "sentiment_score": round(sentiment_score, 4),
            "context": {
                "summary": summary_text,
                "top_titles": [a["title"] for a in arts[:6]],
                "symbol": symbol,
            },
            "disclaimer": "Not financial advice.",
        }

    if wants_recommendation:
        rec = _recommend_by_tier(tier, symbol, sentiment_score)
        if sentiment_score > 0.8:
            rec["note_on_symbol"] = (
                f"{symbol} has strong positive news signal; you might increase "
                "single-stock allocation if you are comfortable with risk."
            )
        elif sentiment_score < -0.8:
            rec["note_on_symbol"] = (
                f"{symbol} has strong negative news signal; prefer diversified ETFs "
                "instead of concentrating everything in this name."
            )

        alloc_strings = [
            "{} ({}%)".format(p["name"], p["pct"]) for p in rec["allocations"]
        ]
        alloc_line = "Allocations: " + ", ".join(alloc_strings)

        reply = (
            f"Okay — based on recent news for {symbol} "
            f"(sentiment {sentiment_score:.2f}) here's a {tier} budget suggestion:\n\n"
            f"{rec['goal']}\n{alloc_line}\n\nNotes: {rec.get('notes')}"
        )

        return {
            "reply": reply,
            "recommendations": rec,
            "sentiment_score": round(sentiment_score, 4),
            "context": {
                "summary": summary_text,
                "top_titles": [a["title"] for a in arts[:6]],
                "symbol": symbol,
            },
            "disclaimer": "Not financial advice. Consider your risk tolerance and local rules.",
        }

    # default: LLM or summary-based answer
    llm_reply = None
    llm_error = None
    if generate_investment_thesis is not None:
        try:
            prompt_summary = (
                f"Summary: {summary_text}\nUser asks: {message}\n"
                "Answer conversationally for a retail investor."
            )
            llm_raw = generate_investment_thesis(
                prompt_summary, [a["title"] for a in arts[:6]]
            )
            if isinstance(llm_raw, dict):
                llm_reply = (
                    llm_raw.get("reply")
                    or llm_raw.get("thesis")
                    or str(llm_raw)
                )
            else:
                llm_reply = str(llm_raw)

            if llm_reply and (
                llm_reply.startswith("LLM error") or "Extra data" in llm_reply
            ):
                llm_error = llm_reply
                llm_reply = None
        except Exception as e:
            llm_error = str(e)
            llm_reply = None

    if not llm_reply:
        simple_signal = (
            "BUY" if sentiment_score > 0.3 else "SELL" if sentiment_score < -0.3 else "HOLD"
        )
        reply_lines = [
            f"Here's a quick summary for {symbol}: {summary_text}",
            f"Short suggestion based on news sentiment: {simple_signal} "
            f"(score {sentiment_score:.2f}).",
            "You can ask: 'Should I buy', 'Give me a recommendation for $500', "
            "or 'What are the risks?'.",
        ]
        llm_reply = "\n\n".join(reply_lines)

    response = {
        "reply": llm_reply,
        "recommendations": None,
        "sentiment_score": round(sentiment_score, 4),
        "context": {
            "summary": summary_text,
            "top_titles": [a["title"] for a in arts[:6]],
            "symbol": symbol,
        },
        "disclaimer": "This is general information, not financial advice.",
    }
    if llm_error:
        response["llm_error"] = llm_error
    return response


# ---------------------------------------------------------------------------
# Sentiment history
# ---------------------------------------------------------------------------
@app.get("/sentiment_history")
def sentiment_history(symbol: str, days: int = 30):
    arts = list_articles(symbol)
    daily = defaultdict(list)

    for a in arts:
        pub = a.get("published", "") or ""
        date_key = ""
        try:
            try:
                dt = datetime.strptime(pub[:25], "%a, %d %b %Y %H:%M:%S")
                date_key = dt.strftime("%Y-%m-%d")
            except Exception:
                if len(pub) >= 10 and pub[0:4].isdigit():
                    date_key = pub[:10]
                else:
                    date_key = pub[:10]
        except Exception:
            date_key = pub[:10]

        text = (a.get("content") or a.get("title") or "")[:1024]
        try:
            res = analyze_sentiment(text)
            if isinstance(res, dict):
                label = res.get("label", "").upper()
                score = float(res.get("score", 0.0))
            else:
                label = res["label"].upper()
                score = float(res["score"])
            numeric = score if label == "POSITIVE" else -score
        except Exception:
            numeric = 0.0
        daily[date_key].append(numeric)

    items = []
    for date, scores in daily.items():
        if not date:
            continue
        avg = sum(scores) / len(scores) if scores else 0.0
        items.append({"date": date, "score": round(avg, 4)})

    items = sorted(items, key=lambda x: x["date"])
    return items[-days:]


# ---------------------------------------------------------------------------
# Keywords endpoint (TF-IDF)
# ---------------------------------------------------------------------------
@app.get("/keywords")
def keywords(symbol: str, top_n: int = 25):
    if TfidfVectorizer is None:
        raise HTTPException(
            status_code=500,
            detail="sklearn not installed (pip install scikit-learn)",
        )

    arts = list_articles(symbol)
    texts = [(a.get("content") or a.get("title") or "") for a in arts]
    if not texts:
        return []

    vec = TfidfVectorizer(
        stop_words="english", ngram_range=(1, 2), max_features=2000
    )
    X = vec.fit_transform(texts)
    scores = X.sum(axis=0).A1
    feats = vec.get_feature_names_out()
    pairs = sorted(zip(feats, scores), key=lambda x: -x[1])[:top_n]

    return [{"text": p[0], "value": float(p[1])} for p in pairs]
