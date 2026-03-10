import feedparser
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from bot.models.nlp_model import analyze_sentiment

logger = logging.getLogger(__name__)

CRYPTO_FEEDS = [
    ("CoinDesk",       "https://www.coindesk.com/arc/outboundfeeds/rss/?outputType=xml"),
    ("Cointelegraph",  "https://cointelegraph.com/rss"),
    ("Decrypt",        "https://decrypt.co/feed"),
    ("CryptoSlate",    "https://cryptoslate.com/feed/"),
    ("Investing Crypto", "https://www.investing.com/rss/news_301.rss"),
]

NIGERIA_FEEDS = [
    ("Nairametrics",  "https://nairametrics.com/feed/"),
    ("BusinessDay NG", "https://businessday.ng/feed/"),
]

GLOBAL_FEEDS = [
    ("MarketWatch",   "https://feeds.marketwatch.com/marketwatch/topstories/"),
]

GLOBAL_KEYWORDS = {
    "market", "stock", "shares", "index", "dow", "nasdaq", "s&p", "sp500",
    "bond", "yield", "rate", "fed", "inflation", "gdp", "earnings", "revenue",
    "ipo", "merger", "acquisition", "trading", "investor", "wall street",
    "economy", "recession", "rally", "selloff", "sell-off", "bull", "bear",
}


def _parse_date(entry) -> datetime:
    for attr in ("published_parsed", "updated_parsed"):
        t = getattr(entry, attr, None)
        if t:
            try:
                return datetime(*t[:6], tzinfo=timezone.utc)
            except Exception:
                pass
    return datetime.min.replace(tzinfo=timezone.utc)


def _fetch_feed(source_name: str, url: str, limit: int = 15) -> list:
    try:
        d = feedparser.parse(url)
        items = []
        for entry in d.entries[:limit]:
            title = getattr(entry, "title", "").strip()
            link = getattr(entry, "link", "").strip()
            if not title:
                continue
            items.append({
                "title": title,
                "link": link,
                "source": source_name,
                "date": _parse_date(entry),
            })
        return items
    except Exception as e:
        logger.warning(f"Feed fetch failed [{source_name}]: {e}")
        return []


def _deduplicate(items: list, seen_words_threshold: int = 4) -> list:
    seen = []
    unique = []
    for item in items:
        words = set(item["title"].lower().split())
        is_dup = False
        for s in seen:
            if len(words & s) >= seen_words_threshold:
                is_dup = True
                break
        if not is_dup:
            seen.append(words)
            unique.append(item)
    return unique


def _fetch_parallel(feeds: list, limit_per_feed: int = 12) -> list:
    all_items = []
    with ThreadPoolExecutor(max_workers=len(feeds)) as ex:
        futures = {ex.submit(_fetch_feed, name, url, limit_per_feed): name for name, url in feeds}
        for future in as_completed(futures):
            all_items.extend(future.result())
    all_items.sort(key=lambda x: x["date"], reverse=True)
    return all_items


def _enrich_with_sentiment(items: list, context: str, top_n: int = 8) -> list:
    deduped = _deduplicate(items)[:top_n]
    enriched = []
    for item in deduped:
        try:
            s = analyze_sentiment(item["title"], context)
            enriched.append({
                **item,
                "sentiment": s["label"],
                "emoji": s["emoji"],
                "score": s["score"],
                "signals": s["bullish_signals"] + s["bearish_signals"],
            })
        except Exception:
            enriched.append({
                **item,
                "sentiment": "NEUTRAL",
                "emoji": "⚪",
                "score": 0.0,
                "signals": [],
            })
    return enriched


def fetch_crypto_news(top_n: int = 8) -> list:
    raw = _fetch_parallel(CRYPTO_FEEDS)
    return _enrich_with_sentiment(raw, "crypto", top_n)


def fetch_nigeria_stock_news(top_n: int = 8) -> list:
    raw = _fetch_parallel(NIGERIA_FEEDS)
    return _enrich_with_sentiment(raw, "stock", top_n)


def fetch_global_market_news(top_n: int = 6) -> list:
    raw = _fetch_parallel(GLOBAL_FEEDS)
    filtered = [
        item for item in raw
        if any(kw in item["title"].lower() for kw in GLOBAL_KEYWORDS)
    ]
    return _enrich_with_sentiment(filtered if filtered else raw, "stock", top_n)


def format_news_summary(news_items: list, market: str, show_links: bool = True) -> str:
    icons = {
        "Crypto": "🔥",
        "Nigeria Stock": "🇳🇬",
        "Global Markets": "🌍",
    }
    icon = icons.get(market, "📰")
    if not news_items:
        return f"_{icon} No {market} news available right now. Try again in a few minutes._"

    lines = [f"{icon} *{market} News*\n"]
    for item in news_items:
        source_tag = f"_{item.get('source', '')}_" if item.get("source") else ""
        link = item.get("link", "")
        title = item["title"]
        sentiment_tag = f"*{item['sentiment']}*" if item.get("sentiment") != "NEUTRAL" else item.get("sentiment", "")

        if show_links and link:
            headline_line = f"{item['emoji']} [{title}]({link})"
        else:
            headline_line = f"{item['emoji']} {title}"

        meta = f"   {source_tag}  •  {sentiment_tag}" if source_tag else f"   {sentiment_tag}"
        lines.append(f"{headline_line}\n{meta}")

    lines.append(f"\n_Updated: {datetime.utcnow().strftime('%b %d, %H:%M')} UTC_")
    return "\n\n".join(lines)
