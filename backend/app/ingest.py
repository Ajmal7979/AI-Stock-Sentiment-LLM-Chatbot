# ingestion: fetch RSS (SeekingAlpha or general RSS). Uses feedparser.
import feedparser
from bs4 import BeautifulSoup
from .db import insert_article
from datetime import datetime

def clean_html(html: str) -> str:
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(separator="\n").strip()

def fetch_rss_and_store(symbol: str, rss_url: str = None) -> int:
    """
    Fetch RSS for given symbol. If rss_url not provided, tries Seeking Alpha combined feed.
    Returns number of articles inserted.
    """
    if rss_url is None:
        rss_url = f"https://seekingalpha.com/api/sa/combined/{symbol}.xml"
    feed = feedparser.parse(rss_url)
    count = 0
    for entry in feed.entries:
        title = entry.title
        link = entry.link
        published = entry.get("published", datetime.utcnow().isoformat())
        content = ""
        # try different fields for content
        if 'content' in entry:
            content = entry.content[0].value
        elif 'summary' in entry:
            content = entry.summary
        content_text = clean_html(content)
        # insert to DB
        insert_article(symbol, title, link, published, content_text)
        count += 1
    return count
