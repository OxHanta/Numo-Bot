from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.handlers.prices import send_crypto_prices, send_ngx_prices
from bot.handlers.news import news_crypto_callback, news_stock_callback
from bot.handlers.analysis import ta_menu_callback, ml_menu_callback, ta_symbol_callback, ml_symbol_callback
from bot.handlers.portfolio import portfolio_handler, add_investment_start, remove_inv_menu, remove_inv_callback
from bot.handlers.settings import settings_handler, toggle_setting_callback
from bot.config import ABOUT, DISCLAIMER


async def button_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data

    if data == "prices_crypto":
        await send_crypto_prices(update, context)
    elif data == "prices_ngx":
        await send_ngx_prices(update, context)
    elif data == "news_crypto":
        await news_crypto_callback(update, context)
    elif data == "news_stock":
        await news_stock_callback(update, context)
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
    elif data == "add_inv":
        await add_investment_start(update, context)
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
        keyboard = [
            [
                InlineKeyboardButton("📊 Crypto Prices", callback_data="prices_crypto"),
                InlineKeyboardButton("🇳🇬 NGX Stocks", callback_data="prices_ngx"),
            ],
            [
                InlineKeyboardButton("📰 Crypto News", callback_data="news_crypto"),
                InlineKeyboardButton("📰 Stock News", callback_data="news_stock"),
            ],
            [
                InlineKeyboardButton("📈 Technical Analysis", callback_data="ta_menu"),
                InlineKeyboardButton("🤖 ML Prediction", callback_data="ml_menu"),
            ],
            [
                InlineKeyboardButton("💼 My Portfolio", callback_data="portfolio"),
                InlineKeyboardButton("⚙️ Settings", callback_data="settings"),
            ],
            [
                InlineKeyboardButton("ℹ️ About", callback_data="about"),
                InlineKeyboardButton("⚠️ Disclaimer", callback_data="disclaimer"),
            ],
        ]
        await query.message.reply_text(
            "Main Menu — choose an option:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
    else:
        await query.answer("Unknown option.")
