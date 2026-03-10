from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from bot.utils.storage import get_user, update_user


def settings_keyboard(user: dict) -> InlineKeyboardMarkup:
    def toggle_label(key: str) -> str:
        return "✅ ON" if user.get(key, True) else "❌ OFF"

    keyboard = [
        [InlineKeyboardButton(f"All Alerts: {toggle_label('alerts_enabled')}", callback_data="toggle_alerts_enabled")],
        [
            InlineKeyboardButton(f"Crypto: {toggle_label('crypto_alerts')}", callback_data="toggle_crypto_alerts"),
            InlineKeyboardButton(f"Stocks: {toggle_label('stock_alerts')}", callback_data="toggle_stock_alerts"),
        ],
        [
            InlineKeyboardButton(f"Sentiment: {toggle_label('sentiment_alerts')}", callback_data="toggle_sentiment_alerts"),
            InlineKeyboardButton(f"Technical: {toggle_label('technical_alerts')}", callback_data="toggle_technical_alerts"),
        ],
        [InlineKeyboardButton(f"ML Predictions: {toggle_label('ml_alerts')}", callback_data="toggle_ml_alerts")],
        [InlineKeyboardButton(f"📋 Watchlist Alerts: {toggle_label('watchlist_alerts')}", callback_data="toggle_watchlist_alerts")],
        [InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)


async def settings_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        user_id = query.from_user.id
        user = get_user(user_id)
        await query.message.reply_text(
            "⚙️ *Alert Settings*\n\nToggle your alert preferences below:",
            parse_mode="Markdown",
            reply_markup=settings_keyboard(user),
        )
    elif update.message:
        user_id = update.effective_user.id
        user = get_user(user_id)
        await update.message.reply_text(
            "⚙️ *Alert Settings*\n\nToggle your alert preferences below:",
            parse_mode="Markdown",
            reply_markup=settings_keyboard(user),
        )


async def toggle_setting_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    key = query.data.replace("toggle_", "")
    user = get_user(user_id)
    current = user.get(key, True)
    update_user(user_id, {key: not current})
    user = get_user(user_id)

    await query.edit_message_reply_markup(reply_markup=settings_keyboard(user))
    status = "enabled ✅" if not current else "disabled ❌"
    await query.answer(f"{key.replace('_', ' ').title()} {status}", show_alert=True)
