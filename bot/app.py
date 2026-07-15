import logging
import os
import traceback
import threading
from flask import Flask
from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
from bot.config import TELEGRAM_BOT_TOKEN
from bot.handlers.start import start_handler, help_handler, about_handler, disclaimer_handler
from bot.handlers.prices import prices_handler, lookup_command_handler
from bot.handlers.news import news_handler, watchlist_handler
from bot.handlers.analysis import ta_command_handler, ml_command_handler
from bot.handlers.portfolio import (
    portfolio_handler,
    add_investment_start,
    remove_investment_command,
    await_symbol,
    await_type_callback,
    await_quantity,
    await_price,
    cancel_handler,
    edit_inv_menu,
    edit_select_callback,
    edit_action_callback,
    edit_addqty_handler,
    edit_addprice_handler,
    edit_setprice_handler,
    AWAIT_SYMBOL,
    AWAIT_TYPE,
    AWAIT_QTY,
    AWAIT_PRICE,
    EDIT_SELECT,
    EDIT_ACTION,
    EDIT_ADDQTY,
    EDIT_ADDPRICE,
    EDIT_SETPRICE,
)
from bot.handlers.settings import settings_handler
from bot.handlers.admin import admin_handler, admin_stats_handler, update_kb_handler, broadcast_handler
from bot.callbacks import button_router
from bot.scheduler import setup_scheduler

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

_scheduler = None


BOT_COMMANDS = [
    BotCommand("start", "Main menu"),
    BotCommand("lookup", "Look up any asset price (crypto, stocks, tokens)"),
    BotCommand("prices", "Live crypto & NGX stock prices"),
    BotCommand("news", "Market news with sentiment analysis"),
    BotCommand("watchlist", "Market scanner — stocks & crypto to look out for"),
    BotCommand("ta", "Technical analysis — /ta BTC or /ta DANGCEM"),
    BotCommand("predict", "ML price trend prediction — /predict ETH"),
    BotCommand("portfolio", "View my tracked investments"),
    BotCommand("add_investment", "Add an investment to track"),
    BotCommand("remove_investment", "Remove an investment"),
    BotCommand("settings", "Toggle alert preferences"),
    BotCommand("about", "About this bot"),
    BotCommand("disclaimer", "Risk disclaimer"),
    BotCommand("help", "Full command list"),
]


async def post_init(app: Application):
    global _scheduler
    await app.bot.set_my_commands(BOT_COMMANDS)
    logger.info("Bot commands registered.")
    _scheduler = setup_scheduler(app)
    _scheduler.start()
    logger.info("Scheduler started.")


async def post_shutdown(app: Application):
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler shut down.")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error("Unhandled exception:", exc_info=context.error)
    tb = "".join(traceback.format_exception(type(context.error), context.error, context.error.__traceback__))
    logger.error(tb)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "⚠️ Something went wrong processing your request. Please try again.",
            )
        except Exception:
            pass


def run_health_server():
    server = Flask(__name__)

    @server.route("/")
    def health():
        return "Numo Bot is running.", 200

    @server.route("/health")
    def ping():
        return "OK", 200

    log = logging.getLogger("werkzeug")
    log.setLevel(logging.ERROR)
    port = int(os.environ.get("PORT", 5000))
    server.run(host="0.0.0.0", port=port, use_reloader=False)


def main():
    health_thread = threading.Thread(target=run_health_server, daemon=True)
    health_thread.start()

    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN is not set!")
        return

    app = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("help", help_handler))
    app.add_handler(CommandHandler("about", about_handler))
    app.add_handler(CommandHandler("disclaimer", disclaimer_handler))
    app.add_handler(CommandHandler("prices", prices_handler))
    app.add_handler(CommandHandler("lookup", lookup_command_handler))
    app.add_handler(CommandHandler("news", news_handler))
    app.add_handler(CommandHandler("watchlist", watchlist_handler))
    app.add_handler(CommandHandler("ta", ta_command_handler))
    app.add_handler(CommandHandler("predict", ml_command_handler))
    app.add_handler(CommandHandler("portfolio", portfolio_handler))
    app.add_handler(CommandHandler("remove_investment", remove_investment_command))
    app.add_handler(CommandHandler("settings", settings_handler))
    app.add_handler(CommandHandler("admin", admin_handler))
    app.add_handler(CommandHandler("admin_stats", admin_stats_handler))
    app.add_handler(CommandHandler("update_kb", update_kb_handler))
    app.add_handler(CommandHandler("broadcast", broadcast_handler))

    add_investment_conv = ConversationHandler(
        entry_points=[
            CommandHandler("add_investment", add_investment_start),
            CallbackQueryHandler(add_investment_start, pattern="^add_inv$"),
        ],
        states={
            AWAIT_TYPE: [
                CallbackQueryHandler(await_type_callback, pattern="^inv_type_"),
                CallbackQueryHandler(await_type_callback, pattern="^inv_cancel$"),
            ],
            AWAIT_SYMBOL: [MessageHandler(filters.TEXT & ~filters.COMMAND, await_symbol)],
            AWAIT_QTY: [MessageHandler(filters.TEXT & ~filters.COMMAND, await_quantity)],
            AWAIT_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, await_price)],
        },
        fallbacks=[CommandHandler("cancel", cancel_handler)],
        per_message=False,
        allow_reentry=True,
    )
    app.add_handler(add_investment_conv)

    edit_investment_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(edit_inv_menu, pattern="^edit_inv_menu$"),
        ],
        states={
            EDIT_SELECT: [
                CallbackQueryHandler(edit_select_callback, pattern="^edit_select_"),
                CallbackQueryHandler(edit_select_callback, pattern="^edit_cancel$"),
            ],
            EDIT_ACTION: [
                CallbackQueryHandler(edit_action_callback, pattern="^edit_action_"),
                CallbackQueryHandler(edit_action_callback, pattern="^edit_cancel$"),
            ],
            EDIT_ADDQTY: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_addqty_handler)],
            EDIT_ADDPRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_addprice_handler)],
            EDIT_SETPRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_setprice_handler)],
        },
        fallbacks=[CommandHandler("cancel", cancel_handler)],
        per_message=False,
        allow_reentry=True,
    )
    app.add_handler(edit_investment_conv)

    app.add_handler(CallbackQueryHandler(button_router))
    app.add_error_handler(error_handler)

    logger.info("CryptoNaija AlertBot is starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
