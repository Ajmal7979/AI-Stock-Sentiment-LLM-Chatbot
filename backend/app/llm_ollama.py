# backend/app/llm_ollama.py
"""
Simple Ollama (local) client wrapper.
Requires Ollama running locally (default http://localhost:11434).
Model example: 'llama3.2' (pull with `ollama pull llama3.2`)
"""
import requests
import os
from typing import List

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")

def generate_from_ollama(model: str, prompt: str, max_tokens: int = 256, temperature: float = 0.0):
    url = f"{OLLAMA_URL}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "maxTokens": max_tokens,
        "temperature": temperature,
    }
    resp = requests.post(url, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    return data.get("response", "")

def generate_investment_thesis(summary: str, top_articles: List[str], model: str = "llama3.2"):
    # Structured prompt that asks for JSON output
    prompt = f"""
You are a concise financial analyst. Given the summary and the top article titles, output a JSON object with keys:
  - thesis: short investment thesis (1-3 sentences)
  - risks: list of top 3 risks (short bullet list)
  - suggestion: one of BUY/HOLD/SELL and a 1-2 line justification

Summary:
\"\"\"{summary}\"\"\"

Top article titles:
\"\"\"
{chr(10).join(top_articles)}
\"\"\"

Return only valid JSON (no explanation or extra text).
"""
    raw = generate_from_ollama(model=model, prompt=prompt, max_tokens=500, temperature=0.0)
    return raw
