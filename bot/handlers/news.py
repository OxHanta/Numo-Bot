from telegram import Update
from telegram.ext import ContextTypes
from bot.utils.news_sentiment_analysis import fetch_crypto_news, fetch_nigeria_stock_news, format_news_summary


async def news_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message:
        await update.message.reply_text("⏳ Fetching market news & sentiment analysis...")
        await _send_all_news(update.message)


async def news_crypto_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("⏳ Fetching crypto news...")
    news = fetch_crypto_news()
    text = format_news_summary(news, "Crypto")
    await query.message.reply_text(text, parse_mode="Markdown")


async def news_stock_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("⏳ Fetching Nigeria stock news...")
    news = fetch_nigeria_stock_news()
    text = format_news_summary(news, "Nigeria Stock")
    await query.message.reply_text(text, parse_mode="Markdown")


async def _send_all_news(msg):
    crypto_news = fetch_crypto_news()
    stock_news = fetch_nigeria_stock_news()
    await msg.reply_text(format_news_summary(crypto_news, "Crypto"), parse_mode="Markdown")
    await msg.reply_text(format_news_summary(stock_news, "Nigeria Stock"), parse_mode="Markdown")
