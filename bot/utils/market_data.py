import yfinance as yf
from bot.config import CRYPTO_SYMBOLS, NIGERIA_STOCKS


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
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.fast_info
        price = getattr(info, "last_price", None)
        if price is None:
            hist = ticker.history(period="1d", interval="1m")
            if not hist.empty:
                price = hist["Close"].iloc[-1]
        return {"symbol": symbol, "price": round(float(price), 4) if price else None}
    except Exception as e:
        return {"symbol": symbol, "price": None, "error": str(e)}


def fetch_all_crypto_prices() -> list:
    results = []
    for sym in CRYPTO_SYMBOLS:
        data = fetch_current_price(sym)
        results.append(data)
    return results


def fetch_all_nigeria_stock_prices() -> list:
    results = []
    for sym in NIGERIA_STOCKS:
        data = fetch_current_price(sym)
        results.append(data)
    return results


def format_price_display(symbol: str, price) -> str:
    clean_sym = symbol.replace("-USD", "").replace(".LG", "")
    if price:
        return f"*{clean_sym}*: ${price:,.4f}" if "-USD" in symbol else f"*{clean_sym}*: ₦{price:,.2f}"
    return f"*{clean_sym}*: N/A"
