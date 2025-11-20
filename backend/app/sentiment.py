# sentiment pipeline using transformers
from transformers import pipeline
# downloads the model on first run
SENT_PIPE = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")

def analyze_sentiment(text: str):
    # truncate long text for single call - chunking can be added later
    piece = (text or "")[:1000]
    res = SENT_PIPE(piece)
    # returns list e.g. [{"label":"POSITIVE", "score":0.98}]
    return res[0]
