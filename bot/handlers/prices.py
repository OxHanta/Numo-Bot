from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.utils.market_data import (
    fetch_all_crypto_prices,
    fetch_all_nigeria_stock_prices,
    lookup_any_symbol,
    format_price_display,
)


async def prices_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton("₿ Crypto Prices", callback_data="prices_crypto"),
            InlineKeyboardButton("🇳🇬 NGX Stock Prices", callback_data="prices_ngx"),
        ],
        [InlineKeyboardButton("🔍 Look Up Any Symbol", callback_data="lookup_prompt")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if update.message:
        await update.message.reply_text("Choose a market:", reply_markup=reply_markup)


async def send_crypto_prices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
        msg = query.message
    else:
        msg = update.message

    await msg.reply_text("⏳ Fetching live crypto prices...")

    prices = fetch_all_crypto_prices()
    lines = ["*📊 Live Crypto Prices*\n"]
    for item in prices:
        lines.append(format_price_display(item))

    keyboard = [[InlineKeyboardButton("🔍 Look Up Any Crypto", callback_data="lookup_prompt")]]
    await msg.reply_text(
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def send_ngx_prices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
        msg = query.message
    else:
        msg = update.message

    await msg.reply_text("⏳ Fetching live NGX prices from NGX Group...")

    prices = fetch_all_nigeria_stock_prices()
    lines = ["*🇳🇬 Nigeria Stock Exchange (NGX) Prices*\n"]
    for item in prices:
        lines.append(format_price_display(item))

    keyboard = [[InlineKeyboardButton("🔍 Look Up Any NGX Stock", callback_data="lookup_prompt")]]
    await msg.reply_text(
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def lookup_command_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "🔍 *Look Up Any Symbol*\n\n"
            "Usage: `/lookup <SYMBOL>`\n\n"
            "*Examples:*\n"
            "• `/lookup BTC` — Bitcoin price\n"
            "• `/lookup AAPL` — Apple Inc\n"
            "• `/lookup DANGCEM` — Dangote Cement (NGX)\n"
            "• `/lookup ETH-GBP` — Ethereum in GBP\n"
            "• `/lookup TSLA` — Tesla\n"
            "• `/lookup MTNN` — MTN Nigeria (NGX)\n"
            "• `/lookup BNB-USD` — BNB in USD\n\n"
            "_Supports all Yahoo Finance symbols and all NGX-listed stocks._",
            parse_mode="Markdown",
        )
        return

    symbol = args[0].upper()
    await update.message.reply_text(f"⏳ Looking up *{symbol}*...", parse_mode="Markdown")
    result = lookup_any_symbol(symbol)
    await _send_lookup_result(update.message, result)


async def _send_lookup_result(msg, result: dict):
    symbol = result.get("symbol", "")
    if result.get("price") is None:
        err = result.get("error", "Symbol not found.")
        await msg.reply_text(
            f"⚠️ {err}",
            parse_mode="Markdown",
        )
        return

    market = result.get("market", "")
    display = result.get("display_price", str(result["price"]))
    name = result.get("name", "")
    name_line = f"Name: {name}\n" if name else ""
    await msg.reply_text(
        f"💹 *{symbol}*\n"
        f"{name_line}"
        f"Price: `{display}`\n"
        f"Market: {market}",
        parse_mode="Markdown",
    )
