from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.utils.technical_analysis import full_technical_analysis
from bot.utils.market_data import fetch_price_history
from bot.models.ml_model import predict_trend
from bot.config import CRYPTO_SYMBOLS, NIGERIA_STOCKS


def build_ta_text(result: dict) -> str:
    if "error" in result:
        return f"⚠️ {result['error']}"

    summary_emoji = {"BULLISH": "🟢", "BEARISH": "🔴", "NEUTRAL": "🟡"}.get(result.get("summary", "NEUTRAL"), "🟡")
    symbol = result.get("symbol", "").replace("-USD", "").replace(".LG", "")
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
    clean = symbol.replace("-USD", "").replace(".LG", "")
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
        all_symbols = [s.replace("-USD", "").replace(".LG", "") for s in CRYPTO_SYMBOLS + NIGERIA_STOCKS]
        await update.message.reply_text(
            f"Usage: `/ta SYMBOL`\nAvailable: {', '.join(all_symbols)}",
            parse_mode="Markdown",
        )
        return

    raw = args[0].upper()
    symbol = None

    for s in CRYPTO_SYMBOLS:
        if raw in s:
            symbol = s
            break
    if not symbol:
        for s in NIGERIA_STOCKS:
            if raw in s:
                symbol = s
                break

    if not symbol:
        symbol = raw + "-USD" if not raw.endswith(".LG") else raw

    await update.message.reply_text(f"⏳ Running technical analysis on *{raw}*...", parse_mode="Markdown")

    prices = fetch_price_history(symbol, period="6mo")
    if not prices:
        await update.message.reply_text(f"⚠️ Could not fetch data for `{raw}`. Check the symbol and try again.")
        return

    result = full_technical_analysis(prices, symbol)
    await update.message.reply_text(build_ta_text(result), parse_mode="Markdown")


async def ml_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        all_symbols = [s.replace("-USD", "").replace(".LG", "") for s in CRYPTO_SYMBOLS + NIGERIA_STOCKS]
        await update.message.reply_text(
            f"Usage: `/predict SYMBOL`\nAvailable: {', '.join(all_symbols)}",
            parse_mode="Markdown",
        )
        return

    raw = args[0].upper()
    symbol = None

    for s in CRYPTO_SYMBOLS:
        if raw in s:
            symbol = s
            break
    if not symbol:
        for s in NIGERIA_STOCKS:
            if raw in s:
                symbol = s
                break
    if not symbol:
        symbol = raw + "-USD"

    await update.message.reply_text(f"⏳ Running ML prediction on *{raw}*...", parse_mode="Markdown")

    prices = fetch_price_history(symbol, period="6mo")
    if not prices:
        await update.message.reply_text(f"⚠️ Could not fetch data for `{raw}`.")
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
    await query.message.reply_text(
        "📈 *Select a symbol for Technical Analysis:*",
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
    await query.message.reply_text(
        "🤖 *Select a symbol for ML Prediction:*",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(rows),
    )


async def ta_symbol_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    symbol = query.data.replace("ta_", "")
    await query.message.reply_text(f"⏳ Analysing *{symbol.replace('-USD','').replace('.LG','')}*...", parse_mode="Markdown")
    prices = fetch_price_history(symbol, period="6mo")
    if not prices:
        await query.message.reply_text(f"⚠️ Could not fetch data for `{symbol}`.")
        return
    result = full_technical_analysis(prices, symbol)
    await query.message.reply_text(build_ta_text(result), parse_mode="Markdown")


async def ml_symbol_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    symbol = query.data.replace("ml_", "")
    await query.message.reply_text(f"⏳ Running ML prediction for *{symbol.replace('-USD','').replace('.LG','')}*...", parse_mode="Markdown")
    prices = fetch_price_history(symbol, period="6mo")
    if not prices:
        await query.message.reply_text(f"⚠️ Could not fetch data for `{symbol}`.")
        return
    result = predict_trend(prices)
    await query.message.reply_text(build_ml_text(symbol, result), parse_mode="Markdown")
