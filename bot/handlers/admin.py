import json
from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes
from bot.config import ADMIN_IDS, KNOWLEDGE_FILE
from bot.utils.storage import get_all_users, load_json, save_json


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS or len(ADMIN_IDS) == 0


async def admin_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("⛔ You are not authorized to use admin commands.")
        return

    users = get_all_users()
    user_count = len(users)

    help_text = (
        f"*🔧 Admin Panel*\n\n"
        f"Total Users: *{user_count}*\n\n"
        "*Commands:*\n"
        "/admin\\_stats — Show bot statistics\n"
        "/update\\_kb — Update knowledge base keyword\n"
        "/broadcast — Broadcast a message to all users\n"
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")


async def admin_stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("⛔ Unauthorized.")
        return

    users = get_all_users()
    total = len(users)
    alerts_on = sum(1 for u in users.values() if u.get("alerts_enabled", True))

    await update.message.reply_text(
        f"*📊 Bot Statistics*\n\n"
        f"Total Users: *{total}*\n"
        f"Users with Alerts ON: *{alerts_on}*\n"
        f"Users with Alerts OFF: *{total - alerts_on}*",
        parse_mode="Markdown",
    )


async def update_kb_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("⛔ Unauthorized.")
        return

    args = context.args
    if len(args) < 3:
        await update.message.reply_text(
            "Usage: `/update_kb <asset_type> <bullish|bearish> <keyword>`\n"
            "Example: `/update_kb crypto bullish etf approved`",
            parse_mode="Markdown",
        )
        return

    asset_type = args[0].lower()
    direction = args[1].lower()
    keyword = " ".join(args[2:]).lower()

    if asset_type not in ["crypto", "stock"] or direction not in ["bullish", "bearish"]:
        await update.message.reply_text("⚠️ asset_type must be 'crypto' or 'stock'. direction must be 'bullish' or 'bearish'.")
        return

    kb = load_json(KNOWLEDGE_FILE)
    key = f"{asset_type}_keywords"
    if key not in kb:
        kb[key] = {"bullish": [], "bearish": []}

    if keyword not in kb[key][direction]:
        kb[key][direction].append(keyword)

    kb["last_updated"] = datetime.utcnow().isoformat()
    save_json(KNOWLEDGE_FILE, kb)

    await update.message.reply_text(
        f"✅ Knowledge base updated!\n"
        f"Added *{keyword}* to {asset_type} {direction} keywords.",
        parse_mode="Markdown",
    )


async def broadcast_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("⛔ Unauthorized.")
        return

    if not context.args:
        await update.message.reply_text("Usage: `/broadcast <message>`", parse_mode="Markdown")
        return

    message = " ".join(context.args)
    users = get_all_users()
    sent = 0
    failed = 0

    for uid, user_data in users.items():
        if user_data.get("alerts_enabled", True):
            try:
                await context.bot.send_message(
                    chat_id=int(uid),
                    text=f"📢 *Admin Broadcast:*\n\n{message}",
                    parse_mode="Markdown",
                )
                sent += 1
            except Exception:
                failed += 1

    await update.message.reply_text(
        f"✅ Broadcast complete!\nSent: {sent} | Failed: {failed}"
    )
