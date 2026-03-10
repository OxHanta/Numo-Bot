import feedparser
import requests
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from bot.models.nlp_model import analyze_sentiment

logger = logging.getLogger(__name__)

CRYPTO_FEEDS = [
    ("CoinDesk",         "https://www.coindesk.com/arc/outboundfeeds/rss/?outputType=xml"),
    ("Cointelegraph",    "https://cointelegraph.com/rss"),
    ("Decrypt",          "https://decrypt.co/feed"),
    ("CryptoSlate",      "https://cryptoslate.com/feed/"),
    ("Investing Crypto", "https://www.investing.com/rss/news_301.rss"),
]

NIGERIA_FEEDS = [
    ("Nairametrics",   "https://nairametrics.com/feed/"),
    ("BusinessDay NG", "https://businessday.ng/feed/"),
]

GLOBAL_FEEDS = [
    ("MarketWatch", "https://feeds.marketwatch.com/marketwatch/topstories/"),
]

GLOBAL_KEYWORDS = {
    "market", "stock", "shares", "index", "dow", "nasdaq", "s&p", "sp500",
    "bond", "yield", "rate", "fed", "inflation", "gdp", "earnings", "revenue",
    "ipo", "merger", "acquisition", "trading", "investor", "wall street",
    "economy", "recession", "rally", "selloff", "sell-off", "bull", "bear",
}

IMPORTANT_KEYWORDS = {
    "surge", "surges", "crash", "crashes", "plunge", "plunges", "rally",
    "record high", "record low", "all-time high", "ath", "halving", "hack",
    "exploit", "bankrupt", "bankruptcy", "fraud", "sec", "regulation",
    "ban", "banned", "launch", "partnership", "acquisition", "merger",
    "breaking", "alert", "warning", "spike", "soar", "soars", "tumble",
    "collapses", "doubles", "tripled", "profit", "loss", "dividend", "etf",
    "approved", "rejected", "listing", "delisted",
}

DYOR = (
    "\n\n⚠️ *DYOR — Not financial advice.* Always do your own research "
    "before making any investment decisions."
)

SYMBOL_SEARCH_NAMES = {
    "BTC-USD":        "Bitcoin BTC",
    "ETH-USD":        "Ethereum ETH",
    "BNB-USD":        "BNB Binance Coin",
    "ADA-USD":        "Cardano ADA",
    "SOL-USD":        "Solana SOL",
    "XRP-USD":        "XRP Ripple",
    "DANGCEM.LG":     "Dangote Cement DANGCEM Nigeria",
    "GTCO.LG":        "GTCO Guaranty Trust Nigeria",
    "ZENITHBANK.LG":  "Zenith Bank Nigeria",
    "MTNN.LG":        "MTN Nigeria MTNN",
    "AIRTELAFRI.LG":  "Airtel Africa Nigeria",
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
        if not any(len(words & s) >= seen_words_threshold for s in seen):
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
            enriched.append({**item, "sentiment": "NEUTRAL", "emoji": "⚪", "score": 0.0, "signals": []})
    return enriched


def _is_important(item: dict) -> bool:
    score = abs(item.get("score", 0))
    title_lower = item["title"].lower()
    has_keyword = any(kw in title_lower for kw in IMPORTANT_KEYWORDS)
    return score > 0.35 or has_keyword


def fetch_crypto_news(top_n: int = 8) -> list:
    raw = _fetch_parallel(CRYPTO_FEEDS)
    return _enrich_with_sentiment(raw, "crypto", top_n)


def fetch_nigeria_stock_news(top_n: int = 8) -> list:
    raw = _fetch_parallel(NIGERIA_FEEDS)
    return _enrich_with_sentiment(raw, "stock", top_n)


def fetch_global_market_news(top_n: int = 6) -> list:
    raw = _fetch_parallel(GLOBAL_FEEDS)
    filtered = [i for i in raw if any(kw in i["title"].lower() for kw in GLOBAL_KEYWORDS)]
    return _enrich_with_sentiment(filtered if filtered else raw, "stock", top_n)


def fetch_symbol_news(symbol: str, top_n: int = 5) -> list:
    query = SYMBOL_SEARCH_NAMES.get(symbol.upper(), symbol.replace("-USD", "").replace(".LG", ""))
    url = f"https://news.google.com/rss/search?q={requests.utils.quote(query + ' stock news')}&hl=en-US&gl=US&ceid=US:en"
    context = "crypto" if "-USD" in symbol.upper() else "stock"
    raw = _fetch_feed("Google News", url, limit=20)
    raw.sort(key=lambda x: x["date"], reverse=True)
    return _enrich_with_sentiment(raw, context, top_n)


def fetch_watchlist_opportunities() -> dict:
    results = {"trending_crypto": [], "crypto_picks": [], "nigeria_picks": []}

    try:
        r = requests.get("https://api.coingecko.com/api/v3/search/trending", timeout=8)
        coins = r.json().get("coins", [])
        for c in coins[:7]:
            item = c.get("item", {})
            results["trending_crypto"].append({
                "symbol": item.get("symbol", "").upper(),
                "name": item.get("name", ""),
                "rank": item.get("market_cap_rank"),
                "price_btc": item.get("price_btc", 0),
            })
    except Exception as e:
        logger.warning(f"CoinGecko trending fetch failed: {e}")

    crypto_queries = [
        ("Crypto Opportunities", "https://news.google.com/rss/search?q=crypto+coins+to+watch+this+week&hl=en-US&gl=US&ceid=US:en"),
        ("Crypto Opportunities", "https://news.google.com/rss/search?q=altcoin+breakout+opportunity+2026&hl=en-US&gl=US&ceid=US:en"),
    ]
    crypto_raw = _fetch_parallel(crypto_queries, limit_per_feed=8)
    results["crypto_picks"] = _enrich_with_sentiment(crypto_raw, "crypto", top_n=4)

    nigeria_queries = [
        ("Nigeria Stocks", "https://news.google.com/rss/search?q=NGX+Nigeria+stocks+to+watch+buy&hl=en-US&gl=US&ceid=US:en"),
        ("Nairametrics", "https://nairametrics.com/feed/"),
    ]
    ngx_raw = _fetch_parallel(nigeria_queries, limit_per_feed=10)
    watch_keywords = {"watch", "buy", "opportunity", "bullish", "upside", "growth", "strong"}
    ngx_filtered = [i for i in ngx_raw if any(kw in i["title"].lower() for kw in watch_keywords)]
    results["nigeria_picks"] = _enrich_with_sentiment(ngx_filtered if ngx_filtered else ngx_raw, "stock", top_n=4)

    return results


def format_news_summary(news_items: list, market: str, show_links: bool = True) -> str:
    icons = {"Crypto": "🔥", "Nigeria Stock": "🇳🇬", "Global Markets": "🌍"}
    icon = icons.get(market, "📰")
    if not news_items:
        return f"_{icon} No {market} news available right now. Try again in a few minutes._"

    lines = [f"{icon} *{market} News*\n"]
    for item in news_items:
        source_tag = f"_{item.get('source', '')}_" if item.get("source") else ""
        link = item.get("link", "")
        title = item["title"]
        sentiment_tag = f"*{item['sentiment']}*" if item.get("sentiment") != "NEUTRAL" else item.get("sentiment", "")
        headline_line = f"{item['emoji']} [{title}]({link})" if (show_links and link) else f"{item['emoji']} {title}"
        meta = f"   {source_tag}  •  {sentiment_tag}" if source_tag else f"   {sentiment_tag}"
        lines.append(f"{headline_line}\n{meta}")

    lines.append(f"\n_Updated: {datetime.utcnow().strftime('%b %d, %H:%M')} UTC_")
    return "\n\n".join(lines)


def format_watchlist_message(data: dict) -> str:
    now = datetime.utcnow().strftime("%b %d, %Y — %H:%M UTC")
    lines = [f"🔍 *Numo Watchlist — What to Look Out For*\n_{now}_\n"]

    if data.get("trending_crypto"):
        lines.append("🔥 *Trending on CoinGecko*")
        for coin in data["trending_crypto"][:5]:
            rank = f"  Rank #{coin['rank']}" if coin.get("rank") else ""
            lines.append(f"  • *{coin['symbol']}* ({coin['name']}){rank}")
        lines.append("")

    if data.get("crypto_picks"):
        lines.append("💡 *Crypto to Watch*")
        for item in data["crypto_picks"]:
            link = item.get("link", "")
            title = item["title"]
            emoji = item.get("emoji", "⚪")
            sentiment = item.get("sentiment", "NEUTRAL")
            source = item.get("source", "")
            entry = f"{emoji} [{title}]({link})" if link else f"{emoji} {title}"
            if sentiment != "NEUTRAL":
                entry += f" — *{sentiment}*"
            if source:
                entry += f"\n   _{source}_"
            lines.append(entry)
        lines.append("")

    if data.get("nigeria_picks"):
        lines.append("🇳🇬 *Nigeria/NGX to Watch*")
        for item in data["nigeria_picks"]:
            link = item.get("link", "")
            title = item["title"]
            emoji = item.get("emoji", "⚪")
            sentiment = item.get("sentiment", "NEUTRAL")
            source = item.get("source", "")
            entry = f"{emoji} [{title}]({link})" if link else f"{emoji} {title}"
            if sentiment != "NEUTRAL":
                entry += f" — *{sentiment}*"
            if source:
                entry += f"\n   _{source}_"
            lines.append(entry)
        lines.append("")

    lines.append(DYOR.strip())
    return "\n\n".join(lines)
