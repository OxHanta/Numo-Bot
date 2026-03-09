from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.utils.storage import get_user
from bot.config import ABOUT, DISCLAIMER


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    get_user(user.id)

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
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"👋 Welcome, *{user.first_name}*!\n\n"
        "I'm *CryptoNaija AlertBot* — your market intelligence assistant for:\n"
        "• Cryptocurrency markets (BTC, ETH, BNB, ADA, SOL, XRP)\n"
        "• Nigeria Stock Exchange (NGX) top stocks\n\n"
        "I use *NLP sentiment analysis*, *ML price prediction*, and *technical analysis* "
        "to keep you informed.\n\n"
        "Choose an option below to get started 👇",
        parse_mode="Markdown",
        reply_markup=reply_markup,
    )


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "*Available Commands:*\n\n"
        "/start — Main menu\n"
        "/prices — Current prices\n"
        "/news — Market news & sentiment\n"
        "/ta <SYMBOL> — Technical analysis\n"
        "/predict <SYMBOL> — ML price prediction\n"
        "/portfolio — View my investments\n"
        "/add\\_investment — Track an investment\n"
        "/remove\\_investment — Remove an investment\n"
        "/settings — Alert preferences\n"
        "/about — About this bot\n"
        "/disclaimer — Risk disclaimer\n"
        "/admin — Admin panel (admins only)\n"
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")


async def about_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"ℹ️ {ABOUT}", parse_mode="Markdown")


async def disclaimer_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"⚠️ {DISCLAIMER}", parse_mode="Markdown")
