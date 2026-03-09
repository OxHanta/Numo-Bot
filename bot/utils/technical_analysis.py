import numpy as np
import pandas as pd


def compute_rsi(prices: list, period: int = 14) -> float:
    if len(prices) < period + 1:
        return None
    df = pd.Series(prices)
    delta = df.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return round(rsi.iloc[-1], 2)


def compute_macd(prices: list) -> dict:
    if len(prices) < 26:
        return None
    df = pd.Series(prices)
    ema12 = df.ewm(span=12, adjust=False).mean()
    ema26 = df.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    histogram = macd_line - signal_line
    return {
        "macd": round(macd_line.iloc[-1], 4),
        "signal": round(signal_line.iloc[-1], 4),
        "histogram": round(histogram.iloc[-1], 4),
    }


def compute_bollinger_bands(prices: list, period: int = 20) -> dict:
    if len(prices) < period:
        return None
    df = pd.Series(prices)
    sma = df.rolling(period).mean()
    std = df.rolling(period).std()
    upper = sma + (2 * std)
    lower = sma - (2 * std)
    return {
        "upper": round(upper.iloc[-1], 4),
        "middle": round(sma.iloc[-1], 4),
        "lower": round(lower.iloc[-1], 4),
        "current": round(prices[-1], 4),
    }


def compute_sma(prices: list, period: int = 20) -> float:
    if len(prices) < period:
        return None
    return round(sum(prices[-period:]) / period, 4)


def full_technical_analysis(prices: list, symbol: str) -> dict:
    result = {"symbol": symbol, "signals": [], "summary": "NEUTRAL"}

    if not prices or len(prices) < 5:
        result["error"] = "Insufficient price data"
        return result

    current = prices[-1]
    result["current_price"] = round(current, 4)

    rsi = compute_rsi(prices)
    if rsi is not None:
        result["rsi"] = rsi
        if rsi < 30:
            result["signals"].append(f"RSI={rsi} → Oversold (potential buy signal) 🟢")
        elif rsi > 70:
            result["signals"].append(f"RSI={rsi} → Overbought (potential sell signal) 🔴")
        else:
            result["signals"].append(f"RSI={rsi} → Neutral zone 🟡")

    macd = compute_macd(prices)
    if macd:
        result["macd"] = macd
        if macd["histogram"] > 0:
            result["signals"].append(f"MACD Histogram={macd['histogram']} → Bullish momentum 📈")
        else:
            result["signals"].append(f"MACD Histogram={macd['histogram']} → Bearish momentum 📉")

    bb = compute_bollinger_bands(prices)
    if bb:
        result["bollinger"] = bb
        if current < bb["lower"]:
            result["signals"].append("Price below Lower Bollinger Band → Potential bounce 🟢")
        elif current > bb["upper"]:
            result["signals"].append("Price above Upper Bollinger Band → Potential pullback 🔴")
        else:
            result["signals"].append("Price within Bollinger Bands → Normal range 🟡")

    sma20 = compute_sma(prices, 20)
    sma50 = compute_sma(prices, 50)
    if sma20:
        result["sma20"] = sma20
    if sma50:
        result["sma50"] = sma50
    if sma20 and sma50:
        if sma20 > sma50:
            result["signals"].append("SMA20 > SMA50 → Golden cross (bullish) ✨")
        else:
            result["signals"].append("SMA20 < SMA50 → Death cross (bearish) ⚠️")

    bullish = sum(1 for s in result["signals"] if "🟢" in s or "📈" in s or "✨" in s)
    bearish = sum(1 for s in result["signals"] if "🔴" in s or "📉" in s or "⚠️" in s)

    if bullish > bearish:
        result["summary"] = "BULLISH"
    elif bearish > bullish:
        result["summary"] = "BEARISH"
    else:
        result["summary"] = "NEUTRAL"

    return result
