from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.handlers.prices import send_crypto_prices, send_ngx_prices
from bot.handlers.news import news_crypto_callback, news_stock_callback, news_global_callback
from bot.handlers.analysis import ta_menu_callback, ml_menu_callback, ta_symbol_callback, ml_symbol_callback
from bot.handlers.portfolio import portfolio_handler, add_investment_start, remove_inv_menu, remove_inv_callback
from bot.handlers.settings import settings_handler, toggle_setting_callback
from bot.handlers.start import MAIN_KEYBOARD
from bot.config import ABOUT, DISCLAIMER


async def button_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data

    if data == "noop":
        await query.answer()
        return

    if data == "prices_crypto":
        await send_crypto_prices(update, context)
    elif data == "prices_ngx":
        await send_ngx_prices(update, context)
    elif data == "lookup_prompt":
        await query.answer()
        await query.message.reply_text(
            "🔍 *Look Up Any Symbol*\n\n"
            "Use the command: `/lookup SYMBOL`\n\n"
            "*Examples:*\n"
            "• `/lookup BTC` — Bitcoin\n"
            "• `/lookup DANGCEM` — Dangote Cement (NGX)\n"
            "• `/lookup GTCO` — GT Bank (NGX)\n"
            "• `/lookup AAPL` — Apple Inc\n"
            "• `/lookup TSLA` — Tesla\n"
            "• `/lookup PEPE-USD` — PEPE token\n"
            "• `/lookup ETH-GBP` — Ethereum in GBP\n"
            "• `/lookup ZENITHBANK` — Zenith Bank (NGX)\n\n"
            "_Supports all NGX-listed stocks and any Yahoo Finance ticker._",
            parse_mode="Markdown",
        )
    elif data == "news_crypto":
        await news_crypto_callback(update, context)
    elif data == "news_stock":
        await news_stock_callback(update, context)
    elif data == "news_global":
        await news_global_callback(update, context)
    elif data == "ta_menu":
        await ta_menu_callback(update, context)
    elif data == "ml_menu":
        await ml_menu_callback(update, context)
    elif data.startswith("ta_"):
        await ta_symbol_callback(update, context)
    elif data.startswith("ml_"):
        await ml_symbol_callback(update, context)
    elif data == "portfolio":
        await portfolio_handler(update, context)
    elif data == "remove_inv_menu":
        await remove_inv_menu(update, context)
    elif data.startswith("remove_inv_"):
        await remove_inv_callback(update, context)
    elif data == "settings":
        await settings_handler(update, context)
    elif data.startswith("toggle_"):
        await toggle_setting_callback(update, context)
    elif data == "about":
        await query.answer()
        await query.message.reply_text(f"ℹ️ {ABOUT}", parse_mode="Markdown")
    elif data == "disclaimer":
        await query.answer()
        await query.message.reply_text(f"⚠️ {DISCLAIMER}", parse_mode="Markdown")
    elif data == "back_to_menu":
        await query.answer()
        await query.message.reply_text(
            "Main Menu — choose an option:",
            reply_markup=InlineKeyboardMarkup(MAIN_KEYBOARD),
        )
    else:
        await query.answer("Unknown option.")
