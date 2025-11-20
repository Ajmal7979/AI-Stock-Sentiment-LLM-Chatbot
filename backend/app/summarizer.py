# summarizer using transformers (pegasus or bart). This is a light summarizer.
from transformers import pipeline
SUM_PIPE = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")

def summarize_text(text: str, max_length: int = 80):
    # summarization models expect modest-length input; truncate if huge
    chunk = (text or "")[:3000]
    out = SUM_PIPE(chunk, max_length=max_length, min_length=20, do_sample=False)
    return out[0]['summary_text']
