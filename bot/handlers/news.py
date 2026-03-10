from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.utils.news_sentiment_analysis import (
    fetch_crypto_news,
    fetch_nigeria_stock_news,
    fetch_global_market_news,
    format_news_summary,
)

NEWS_MENU = InlineKeyboardMarkup([
    [
        InlineKeyboardButton("🔥 Crypto News", callback_data="news_crypto"),
        InlineKeyboardButton("🇳🇬 Nigeria News", callback_data="news_stock"),
    ],
    [InlineKeyboardButton("🌍 Global Markets", callback_data="news_global")],
])


async def news_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message:
        await update.message.reply_text(
            "📰 *Market News & Sentiment*\n\nChoose a category to view the latest breaking news:",
            parse_mode="Markdown",
            reply_markup=NEWS_MENU,
        )


async def news_crypto_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("⏳ Fetching live crypto news from 5 sources...")
    news = fetch_crypto_news(top_n=8)
    text = format_news_summary(news, "Crypto")
    await query.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def news_stock_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("⏳ Fetching live Nigeria market news...")
    news = fetch_nigeria_stock_news(top_n=8)
    text = format_news_summary(news, "Nigeria Stock")
    await query.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def news_global_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("⏳ Fetching global market news...")
    news = fetch_global_market_news(top_n=6)
    text = format_news_summary(news, "Global Markets")
    await query.message.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)


async def watchlist_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    await msg.reply_text("⏳ Scanning the market for what to look out for...")
    try:
        from bot.utils.news_sentiment_analysis import fetch_watchlist_opportunities, format_watchlist_message
        data = fetch_watchlist_opportunities()
        text = format_watchlist_message(data)
        await msg.reply_text(text, parse_mode="Markdown", disable_web_page_preview=True)
    except Exception as e:
        await msg.reply_text(f"⚠️ Could not fetch watchlist at this time. Try again shortly.")


async def _send_all_news(msg):
    await msg.reply_text(
        "📰 *Market News & Sentiment*\n\nChoose a category:",
        parse_mode="Markdown",
        reply_markup=NEWS_MENU,
    )
