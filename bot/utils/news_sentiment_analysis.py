import requests
import re
from bot.models.nlp_model import analyze_sentiment

CRYPTO_NEWS_HEADLINES = [
    "Bitcoin surges as institutional adoption grows",
    "Ethereum upgrade boosts network efficiency",
    "SEC approves new crypto ETF applications",
    "BNB token burns continue reducing supply",
    "Solana network upgrades improve speed",
    "XRP legal clarity boosts investor confidence",
]

NIGERIA_STOCK_HEADLINES = [
    "Dangote Cement reports strong quarterly earnings",
    "GTCO declares impressive dividend for shareholders",
    "Zenith Bank expands digital banking services",
    "MTN Nigeria records subscriber growth",
    "Airtel Africa revenue rises across markets",
]


def fetch_crypto_news() -> list:
    items = []
    for headline in CRYPTO_NEWS_HEADLINES:
        sentiment = analyze_sentiment(headline, "crypto")
        items.append({
            "title": headline,
            "sentiment": sentiment["label"],
            "emoji": sentiment["emoji"],
            "score": sentiment["score"],
            "signals": sentiment["bullish_signals"] + sentiment["bearish_signals"],
        })
    return items


def fetch_nigeria_stock_news() -> list:
    items = []
    for headline in NIGERIA_STOCK_HEADLINES:
        sentiment = analyze_sentiment(headline, "stock")
        items.append({
            "title": headline,
            "sentiment": sentiment["label"],
            "emoji": sentiment["emoji"],
            "score": sentiment["score"],
            "signals": sentiment["bullish_signals"] + sentiment["bearish_signals"],
        })
    return items


def format_news_summary(news_items: list, market: str) -> str:
    if not news_items:
        return f"No {market} news available at this time."

    lines = [f"📰 *{market} News Sentiment*\n"]
    for item in news_items[:5]:
        lines.append(
            f"{item['emoji']} {item['title']}\n"
            f"   Sentiment: *{item['sentiment']}* (score: {item['score']})"
        )
    return "\n\n".join(lines)
