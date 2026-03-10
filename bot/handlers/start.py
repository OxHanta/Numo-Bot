from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.utils.storage import get_user
from bot.config import ABOUT, DISCLAIMER

MAIN_KEYBOARD = [
    [
        InlineKeyboardButton("📊 Crypto Prices", callback_data="prices_crypto"),
        InlineKeyboardButton("🇳🇬 NGX Stocks", callback_data="prices_ngx"),
    ],
    [
        InlineKeyboardButton("🔍 Look Up Any Symbol", callback_data="lookup_prompt"),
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


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    get_user(user.id)

    await update.message.reply_text(
        f"👋 Welcome to *WealthPulse*, {user.first_name}!\n\n"
        "I'm your go-to bot for staying ahead in crypto and stock markets. Get real-time alerts based on:\n"
        "• News sentiment analysis\n"
        "• Technical indicators\n"
        "• ML-driven insights\n\n"
        "Track your investments — add them once, and I'll ping you every 3 days with updates.\n\n"
        "Use /menu to explore commands, set preferences, view news, or check technicals.\n\n"
        "⚠️ *Important:* This is NOT investment advice. Crypto & stocks involve high risk — use at your own discretion.\n\n"
        "Choose an option below 👇",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(MAIN_KEYBOARD),
    )


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "*Available Commands:*\n\n"
        "/start — Main menu\n"
        "/prices — Current prices\n"
        "/lookup <SYMBOL> — Look up *any* asset price\n"
        "/news — Market news & sentiment\n"
        "/ta <SYMBOL> — Technical analysis\n"
        "/predict <SYMBOL> — ML price prediction\n"
        "/portfolio — View my investments\n"
        "/add\\_investment — Track an investment\n"
        "/remove\\_investment — Remove an investment\n"
        "/settings — Alert preferences\n"
        "/about — About this bot\n"
        "/disclaimer — Risk disclaimer\n"
        "/admin — Admin panel (admins only)\n\n"
        "*Lookup Examples:*\n"
        "`/lookup DANGCEM` — NGX stock\n"
        "`/lookup BTC` — Bitcoin\n"
        "`/lookup AAPL` — Apple Inc\n"
        "`/lookup ETH-GBP` — Ethereum in GBP\n"
        "`/lookup PEPE-USD` — PEPE token\n"
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")


async def about_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"ℹ️ {ABOUT}", parse_mode="Markdown")


async def disclaimer_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"⚠️ {DISCLAIMER}", parse_mode="Markdown")
