from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.utils.technical_analysis import full_technical_analysis
from bot.utils.market_data import fetch_price_history, fetch_price_history_coingecko, lookup_any_symbol, fetch_ngx_price_list
from bot.models.ml_model import predict_trend
from bot.config import CRYPTO_SYMBOLS, NIGERIA_STOCKS


def resolve_symbol(raw: str) -> str:
    raw = raw.upper()
    for s in CRYPTO_SYMBOLS:
        if raw == s.replace("-USD", "") or raw == s:
            return s
    for s in NIGERIA_STOCKS:
        if raw == s.replace(".LG", "") or raw == s:
            return s
    ngx_prices = fetch_ngx_price_list()
    if raw in ngx_prices:
        return raw + ".NGX"
    if "-" in raw or raw.endswith(".L") or raw.endswith(".NG"):
        return raw
    return raw + "-USD"


def fetch_prices_for_symbol(symbol: str) -> list:
    if symbol.endswith(".NGX"):
        return []
    prices = fetch_price_history(symbol, period="6mo")
    if len(prices) < 30:
        prices = fetch_price_history_coingecko(symbol, days=90)
    return prices


def build_ta_text(result: dict) -> str:
    if "error" in result:
        return f"⚠️ {result['error']}"

    summary_emoji = {"BULLISH": "🟢", "BEARISH": "🔴", "NEUTRAL": "🟡"}.get(result.get("summary", "NEUTRAL"), "🟡")
    symbol = result.get("symbol", "").replace("-USD", "").replace(".LG", "").replace(".NGX", "")
    price = result.get("current_price", "N/A")

    lines = [
        f"*📈 Technical Analysis: {symbol}*",
        f"Current Price: `{price}`",
        f"Overall: {summary_emoji} *{result.get('summary', 'N/A')}*\n",
        "*Signals:*",
    ]
    for signal in result.get("signals", []):
        lines.append(f"  • {signal}")

    if result.get("rsi"):
        lines.append(f"\nRSI: `{result['rsi']}`")
    if result.get("sma20"):
        lines.append(f"SMA20: `{result['sma20']}`")
    if result.get("sma50"):
        lines.append(f"SMA50: `{result['sma50']}`")

    return "\n".join(lines)


def build_ml_text(symbol: str, result: dict) -> str:
    clean = symbol.replace("-USD", "").replace(".LG", "").replace(".NGX", "")
    if "error" in result:
        return f"⚠️ ML Prediction for *{clean}*: {result['error']}"

    emoji = result.get("emoji", "➡️")
    return (
        f"*🤖 ML Prediction: {clean}*\n\n"
        f"Current Price: `{result.get('current_price', 'N/A')}`\n"
        f"Predicted Next: `{result.get('predicted_price', 'N/A')}`\n"
        f"Expected Change: `{result.get('pct_change', 'N/A')}%`\n"
        f"Trend: {emoji} *{result.get('trend', 'N/A')}*\n"
        f"Model Confidence: `{result.get('confidence', 'N/A')}%`\n\n"
        "_Note: ML predictions are estimates only and not financial advice._"
    )


async def ta_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        examples = "BTC, ETH, DANGCEM, GTCO, AAPL, TSLA, BTC-USD, ETH-GBP"
        await update.message.reply_text(
            f"Usage: `/ta SYMBOL`\n\nExamples: {examples}\n\n"
            "_Works with any Yahoo Finance ticker or any NGX-listed stock._",
            parse_mode="Markdown",
        )
        return

    raw = args[0].upper()
    symbol = resolve_symbol(raw)
    await update.message.reply_text(f"⏳ Running technical analysis on *{raw}*...", parse_mode="Markdown")

    prices = fetch_prices_for_symbol(symbol)
    if not prices:
        await update.message.reply_text(
            f"⚠️ Could not retrieve price history for `{raw}`.\n\n"
            "This may be an NGX stock (no OHLCV history available) or an unknown symbol.\n\n"
            "Try: BTC, ETH, ZKC, AAPL, TSLA or any CoinGecko-listed token.",
            parse_mode="Markdown",
        )
        return

    result = full_technical_analysis(prices, symbol)
    await update.message.reply_text(build_ta_text(result), parse_mode="Markdown")


async def ml_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "Usage: `/predict SYMBOL`\n\nExamples: BTC, ETH, ZKC, AAPL, TSLA, PEPE\n\n"
            "_Works with any Yahoo Finance ticker or any token listed on CoinGecko._",
            parse_mode="Markdown",
        )
        return

    raw = args[0].upper()
    symbol = resolve_symbol(raw)
    await update.message.reply_text(f"⏳ Running ML prediction on *{raw}*...", parse_mode="Markdown")

    prices = fetch_prices_for_symbol(symbol)
    if not prices:
        await update.message.reply_text(
            f"⚠️ Could not retrieve price history for `{raw}`.\n\n"
            "This symbol may not be supported by Yahoo Finance or CoinGecko, "
            "or it may be an NGX stock (ML prediction requires price history not available for NGX).\n\n"
            "Try: BTC, ETH, ZKC, AAPL, TSLA or any CoinGecko-listed token.",
            parse_mode="Markdown",
        )
        return

    result = predict_trend(prices)
    await update.message.reply_text(build_ml_text(symbol, result), parse_mode="Markdown")


async def ta_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    buttons = []
    for sym in CRYPTO_SYMBOLS:
        clean = sym.replace("-USD", "")
        buttons.append(InlineKeyboardButton(clean, callback_data=f"ta_{sym}"))

    for sym in NIGERIA_STOCKS:
        clean = sym.replace(".LG", "")
        buttons.append(InlineKeyboardButton(clean, callback_data=f"ta_{sym}"))

    rows = [buttons[i:i+3] for i in range(0, len(buttons), 3)]
    rows.append([InlineKeyboardButton("🔍 Any Symbol → use /ta SYMBOL", callback_data="noop")])
    await query.message.reply_text(
        "📈 *Select a symbol for Technical Analysis:*\n"
        "_Or use /ta SYMBOL for any market (e.g. /ta AAPL, /ta TSLA)_",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(rows),
    )


async def ml_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    buttons = []
    for sym in CRYPTO_SYMBOLS:
        clean = sym.replace("-USD", "")
        buttons.append(InlineKeyboardButton(clean, callback_data=f"ml_{sym}"))

    for sym in NIGERIA_STOCKS:
        clean = sym.replace(".LG", "")
        buttons.append(InlineKeyboardButton(clean, callback_data=f"ml_{sym}"))

    rows = [buttons[i:i+3] for i in range(0, len(buttons), 3)]
    rows.append([InlineKeyboardButton("🔍 Any Symbol → use /predict SYMBOL", callback_data="noop")])
    await query.message.reply_text(
        "🤖 *Select a symbol for ML Prediction:*\n"
        "_Or use /predict SYMBOL for any market (e.g. /predict AAPL)_",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(rows),
    )


async def ta_symbol_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    symbol = query.data.replace("ta_", "")
    display = symbol.replace("-USD", "").replace(".LG", "")
    await query.message.reply_text(f"⏳ Analysing *{display}*...", parse_mode="Markdown")
    prices = fetch_prices_for_symbol(symbol)
    if not prices:
        await query.message.reply_text(
            f"⚠️ Not enough historical data for `{display}`. Try using `/ta {display}` directly.",
            parse_mode="Markdown",
        )
        return
    result = full_technical_analysis(prices, symbol)
    await query.message.reply_text(build_ta_text(result), parse_mode="Markdown")


async def ml_symbol_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    symbol = query.data.replace("ml_", "")
    display = symbol.replace("-USD", "").replace(".LG", "")
    await query.message.reply_text(f"⏳ Running ML prediction for *{display}*...", parse_mode="Markdown")
    prices = fetch_prices_for_symbol(symbol)
    if not prices:
        await query.message.reply_text(
            f"⚠️ Not enough historical data for `{display}`. Try `/predict {display}`.",
            parse_mode="Markdown",
        )
        return
    result = predict_trend(prices)
    await query.message.reply_text(build_ml_text(symbol, result), parse_mode="Markdown")
