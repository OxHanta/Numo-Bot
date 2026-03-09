from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.utils.market_data import fetch_all_crypto_prices, fetch_all_nigeria_stock_prices, format_price_display


async def prices_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [
            InlineKeyboardButton("₿ Crypto Prices", callback_data="prices_crypto"),
            InlineKeyboardButton("🇳🇬 NGX Stock Prices", callback_data="prices_ngx"),
        ]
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
        lines.append(format_price_display(item["symbol"], item.get("price")))

    text = "\n".join(lines)
    await msg.reply_text(text, parse_mode="Markdown")


async def send_ngx_prices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
        msg = query.message
    else:
        msg = update.message

    await msg.reply_text("⏳ Fetching NGX stock prices...")

    prices = fetch_all_nigeria_stock_prices()
    lines = ["*🇳🇬 Nigeria Stock Exchange Prices*\n"]
    for item in prices:
        lines.append(format_price_display(item["symbol"], item.get("price")))

    text = "\n".join(lines)
    await msg.reply_text(text, parse_mode="Markdown")
