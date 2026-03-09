import json
import re
import os
from textblob import TextBlob
from bot.config import KNOWLEDGE_FILE


def load_knowledge_base():
    if os.path.exists(KNOWLEDGE_FILE):
        with open(KNOWLEDGE_FILE, "r") as f:
            return json.load(f)
    return {}


def clean_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", "", text)
    return text.strip()


def analyze_sentiment(text: str, asset_type: str = "crypto") -> dict:
    kb = load_knowledge_base()
    cleaned = clean_text(text)

    blob = TextBlob(text)
    polarity = blob.sentiment.polarity

    bullish_keywords = kb.get(f"{asset_type}_keywords", {}).get("bullish", [])
    bearish_keywords = kb.get(f"{asset_type}_keywords", {}).get("bearish", [])

    bullish_hits = [kw for kw in bullish_keywords if kw in cleaned]
    bearish_hits = [kw for kw in bearish_keywords if kw in cleaned]

    keyword_score = len(bullish_hits) - len(bearish_hits)

    combined = polarity + (keyword_score * 0.2)
    combined = max(-1.0, min(1.0, combined))

    if combined > 0.1:
        label = "BULLISH"
        emoji = "🟢"
    elif combined < -0.1:
        label = "BEARISH"
        emoji = "🔴"
    else:
        label = "NEUTRAL"
        emoji = "🟡"

    return {
        "label": label,
        "emoji": emoji,
        "score": round(combined, 3),
        "polarity": round(polarity, 3),
        "bullish_signals": bullish_hits,
        "bearish_signals": bearish_hits,
    }


def batch_analyze(news_items: list, asset_type: str = "crypto") -> list:
    results = []
    for item in news_items:
        sentiment = analyze_sentiment(item.get("text", ""), asset_type)
        sentiment["title"] = item.get("title", "")
        results.append(sentiment)
    return results
