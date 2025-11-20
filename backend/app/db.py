# Simple SQLite storage for articles and metadata
import sqlite3
from typing import List, Dict, Any
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT,
        title TEXT,
        url TEXT,
        published TEXT,
        content TEXT
    )
    """)
    conn.commit()
    conn.close()

def insert_article(symbol: str, title: str, url: str, published: str, content: str) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO articles (symbol, title, url, published, content) VALUES (?, ?, ?, ?, ?)
    """, (symbol, title, url, published, content))
    conn.commit()
    id = cur.lastrowid
    conn.close()
    return id

def list_articles(symbol: str = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    if symbol:
        cur.execute("SELECT * FROM articles WHERE symbol=? ORDER BY published DESC", (symbol,))
    else:
        cur.execute("SELECT * FROM articles ORDER BY published DESC")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]
