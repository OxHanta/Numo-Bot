import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from bot.utils.storage import get_all_users, get_investments, update_last_ping, record_ngx_prices
from bot.utils.market_data import fetch_current_price, fetch_ngx_price_list
from bot.utils.news_sentiment_analysis import fetch_crypto_news, fetch_nigeria_stock_news, format_news_summary

logger = logging.getLogger(__name__)


def build_portfolio_update_message(user_id: int) -> str:
    investments = get_investments(user_id)
    if not investments:
        return None

    lines = ["📊 *3-Day Portfolio Update*\n"]
    for inv in investments:
        symbol = inv["symbol"]
        asset_type = inv.get("asset_type", "crypto")
        qty = inv["quantity"]
        buy_price = inv["buy_price"]

        lookup = symbol + "-USD" if asset_type == "crypto" else symbol + ".LG"
        data = fetch_current_price(lookup)
        current = data.get("price")
        currency = "$" if asset_type == "crypto" else "₦"

        if current:
            pnl = (current - buy_price) * qty
            pnl_pct = ((current - buy_price) / buy_price) * 100
            sign = "+" if pnl >= 0 else ""
            emoji = "🟢" if pnl >= 0 else "🔴"
            lines.append(
                f"{emoji} *{symbol}*: {currency}{current:,.4f} ({sign}{pnl_pct:.1f}%)"
            )
        else:
            lines.append(f"⚪ *{symbol}*: price unavailable")

    lines.append("\n_Use /portfolio for full details._")
    return "\n".join(lines)


async def record_daily_ngx_prices():
    try:
        prices = fetch_ngx_price_list()
        if prices:
            record_ngx_prices(prices)
            logger.info(f"Recorded daily NGX prices for {len(prices)} symbols.")
    except Exception as e:
        logger.error(f"Failed to record NGX prices: {e}")


async def send_portfolio_updates(app):
    users = get_all_users()
    now = datetime.utcnow()
    three_days_ago = now - timedelta(days=3)

    for uid, user_data in users.items():
        if not user_data.get("alerts_enabled", True):
            continue

        last_update = user_data.get("last_update")
        if last_update:
            try:
                last_dt = datetime.fromisoformat(last_update)
                if last_dt > three_days_ago:
                    continue
            except Exception:
                pass

        msg = build_portfolio_update_message(int(uid))
        if msg:
            try:
                await app.bot.send_message(chat_id=int(uid), text=msg, parse_mode="Markdown")
                update_last_ping(int(uid))
                logger.info(f"Sent portfolio update to user {uid}")
            except Exception as e:
                logger.error(f"Failed to send update to {uid}: {e}")


async def send_market_alerts(app):
    users = get_all_users()
    crypto_news = fetch_crypto_news()
    stock_news = fetch_nigeria_stock_news()

    strong_crypto = [n for n in crypto_news if abs(n["score"]) > 0.4]
    strong_stock = [n for n in stock_news if abs(n["score"]) > 0.4]

    for uid, user_data in users.items():
        if not user_data.get("alerts_enabled", True):
            continue
        if not user_data.get("sentiment_alerts", True):
            continue

        messages = []
        if user_data.get("crypto_alerts", True) and strong_crypto:
            lines = ["🚨 *Crypto Sentiment Alert*\n"]
            for item in strong_crypto[:3]:
                lines.append(f"{item['emoji']} {item['title']} — *{item['sentiment']}*")
            messages.append("\n".join(lines))

        if user_data.get("stock_alerts", True) and strong_stock:
            lines = ["🚨 *NGX Stock Sentiment Alert*\n"]
            for item in strong_stock[:3]:
                lines.append(f"{item['emoji']} {item['title']} — *{item['sentiment']}*")
            messages.append("\n".join(lines))

        for msg in messages:
            try:
                await app.bot.send_message(chat_id=int(uid), text=msg, parse_mode="Markdown")
            except Exception as e:
                logger.error(f"Alert send error for {uid}: {e}")


def setup_scheduler(app) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="UTC")

    scheduler.add_job(
        send_portfolio_updates,
        "interval",
        hours=12,
        args=[app],
        id="portfolio_updates",
    )

    scheduler.add_job(
        send_market_alerts,
        "interval",
        hours=6,
        args=[app],
        id="market_alerts",
    )

    scheduler.add_job(
        record_daily_ngx_prices,
        "cron",
        hour=18,
        minute=0,
        timezone="Africa/Lagos",
        id="ngx_daily_record",
    )

    return scheduler
