import re
import requests
import yfinance as yf
from bot.config import CRYPTO_SYMBOLS, NIGERIA_STOCKS

NGX_URL = "https://ngxgroup.com/exchange/data/equities-price-list/?Market=NSE"
NGX_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120"
}
COINGECKO_SEARCH = "https://api.coingecko.com/api/v3/search?query={}"
COINGECKO_PRICE = "https://api.coingecko.com/api/v3/simple/price?ids={}&vs_currencies=usd,ngn"
COINGECKO_CHART = "https://api.coingecko.com/api/v3/coins/{}/market_chart?vs_currency=usd&days={}"

_ngx_cache = {}


def fetch_ngx_price_list() -> dict:
    global _ngx_cache
    try:
        r = requests.get(NGX_URL, headers=NGX_HEADERS, timeout=15)
        r.raise_for_status()
        html = r.text
        pattern = r'symbol=([A-Z0-9]+)&directory[^>]+>\s*\1[^<]*</a>\s*N([\d,]+\.?\d*)'
        matches = re.findall(pattern, html)
        prices = {}
        for symbol, price_str in matches:
            try:
                prices[symbol] = float(price_str.replace(",", ""))
            except ValueError:
                pass
        _ngx_cache = prices
        try:
            from bot.utils.storage import record_ngx_prices
            record_ngx_prices(prices)
        except Exception:
            pass
        return prices
    except Exception:
        return _ngx_cache


def get_ngx_price(symbol: str) -> dict:
    sym = symbol.upper().replace(".LG", "")
    prices = fetch_ngx_price_list()
    price = prices.get(sym)
    return {"symbol": sym, "price": price, "currency": "NGN"}


def lookup_coingecko(symbol: str) -> dict:
    sym = symbol.upper()
    try:
        r = requests.get(COINGECKO_SEARCH.format(sym), timeout=10)
        r.raise_for_status()
        coins = r.json().get("coins", [])
        if not coins:
            return {}

        exact = [c for c in coins if c["symbol"].upper() == sym]
        candidate = exact[0] if exact else coins[0]
        coin_id = candidate["id"]
        coin_name = candidate["name"]
        coin_symbol = candidate["symbol"].upper()

        pr = requests.get(COINGECKO_PRICE.format(coin_id), timeout=10)
        pr.raise_for_status()
        price_data = pr.json().get(coin_id, {})
        usd_price = price_data.get("usd")

        if usd_price is None:
            return {}

        return {
            "symbol": coin_symbol,
            "name": coin_name,
            "coin_id": coin_id,
            "price": round(float(usd_price), 8),
            "currency": "USD",
            "market": "CoinGecko (Binance/DEX)",
            "display_price": f"${usd_price:,.8f}".rstrip("0").rstrip("."),
        }
    except Exception:
        return {}


def fetch_price_history_coingecko(symbol: str, days: int = 90) -> list:
    sym = symbol.upper().replace("-USD", "")
    try:
        r = requests.get(COINGECKO_SEARCH.format(sym), timeout=10)
        r.raise_for_status()
        coins = r.json().get("coins", [])
        if not coins:
            return []
        exact = [c for c in coins if c["symbol"].upper() == sym]
        candidate = exact[0] if exact else coins[0]
        coin_id = candidate["id"]

        chart_r = requests.get(COINGECKO_CHART.format(coin_id, days), timeout=15)
        chart_r.raise_for_status()
        prices = chart_r.json().get("prices", [])
        if not prices:
            return []
        return [p[1] for p in prices]
    except Exception:
        return []


def fetch_price_history(symbol: str, period: str = "3mo", interval: str = "1d") -> list:
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period=period, interval=interval)
        if hist.empty:
            return []
        return hist["Close"].dropna().tolist()
    except Exception:
        return []


def fetch_current_price(symbol: str) -> dict:
    sym_upper = symbol.upper()

    if sym_upper.endswith(".LG") or sym_upper in [s.replace(".LG", "") for s in NIGERIA_STOCKS]:
        clean = sym_upper.replace(".LG", "")
        return get_ngx_price(clean)

    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="2d", interval="1d")
        if not hist.empty:
            price = hist["Close"].iloc[-1]
            return {"symbol": symbol, "price": round(float(price), 4), "currency": "USD"}
        info = ticker.fast_info
        price = getattr(info, "last_price", None)
        if price:
            return {"symbol": symbol, "price": round(float(price), 4), "currency": "USD"}
        return {"symbol": symbol, "price": None}
    except Exception as e:
        return {"symbol": symbol, "price": None, "error": str(e)}


def lookup_any_symbol(raw: str) -> dict:
    raw = raw.strip().upper()

    ngx_prices = fetch_ngx_price_list()
    if raw in ngx_prices:
        return {
            "symbol": raw,
            "price": ngx_prices[raw],
            "currency": "NGN",
            "market": "NGX (Nigeria Stock Exchange)",
            "display_price": f"₦{ngx_prices[raw]:,.2f}",
        }

    yf_variants = []
    if "-" in raw or "." in raw:
        yf_variants = [raw]
    else:
        yf_variants = [raw + "-USD", raw]

    for yf_sym in yf_variants:
        try:
            ticker = yf.Ticker(yf_sym)
            hist = ticker.history(period="2d", interval="1d")
            if not hist.empty:
                price = hist["Close"].iloc[-1]
                if "-" in yf_sym:
                    parts = yf_sym.split("-")
                    quote = parts[-1]
                    display = f"${price:,.4f}" if quote == "USD" else f"{price:,.4f} {quote}"
                else:
                    display = f"${price:,.4f}"
                return {
                    "symbol": yf_sym,
                    "price": round(float(price), 6),
                    "currency": "USD",
                    "market": "Yahoo Finance",
                    "display_price": display,
                }
        except Exception:
            pass

    cg_result = lookup_coingecko(raw)
    if cg_result:
        return cg_result

    return {
        "symbol": raw,
        "price": None,
        "error": (
            f"*{raw}* was not found.\n\n"
            "Try:\n"
            "• Full ticker: `OPN-USD`, `PEPE-USD`, `ETH-GBP`\n"
            "• NGX stocks: `DANGCEM`, `GTCO`, `SEPLAT`\n"
            "• Global stocks: `AAPL`, `TSLA`, `NVDA`\n"
            "• If it's a new token, it may not have pricing data yet."
        ),
    }


def fetch_all_crypto_prices() -> list:
    results = []
    for sym in CRYPTO_SYMBOLS:
        data = fetch_current_price(sym)
        results.append(data)
    return results


def fetch_all_nigeria_stock_prices() -> list:
    prices = fetch_ngx_price_list()
    results = []
    for sym in NIGERIA_STOCKS:
        clean = sym.replace(".LG", "")
        price = prices.get(clean)
        results.append({"symbol": clean, "price": price, "currency": "NGN"})
    return results


def format_price_display(item: dict) -> str:
    symbol = item.get("symbol", "")
    price = item.get("price")
    currency = item.get("currency", "USD")

    if not price:
        return f"*{symbol}*: N/A"

    if currency == "NGN":
        return f"*{symbol}*: ₦{price:,.2f}"
    return f"*{symbol}*: ${price:,.6f}".rstrip("0").rstrip(".")
