import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from bot.utils.storage import (
    get_all_users, get_investments, update_last_ping,
    record_ngx_prices, get_seen_headlines, add_seen_headlines,
)
from bot.utils.market_data import fetch_current_price, fetch_ngx_price_list, COINGECKO_PRICE
from bot.utils.news_sentiment_analysis import (
    fetch_symbol_news, fetch_watchlist_opportunities,
    format_watchlist_message, _is_important, DYOR,
)
import requests as _requests

logger = logging.getLogger(__name__)


def _get_price_for_inv(inv: dict):
    asset_type = inv.get("asset_type", "crypto")
    symbol = inv["symbol"]
    coin_id = inv.get("coin_id", "")

    if asset_type == "stock":
        prices = fetch_ngx_price_list()
        return prices.get(symbol.upper())

    if asset_type == "crypto":
        if coin_id:
            try:
                r = _requests.get(COINGECKO_PRICE.format(coin_id), timeout=8)
                pdata = r.json().get(coin_id, {})
                usd = pdata.get("usd")
                if usd:
                    return float(usd)
            except Exception:
                pass
        data = fetch_current_price(symbol + "-USD")
        return data.get("price")

    data = fetch_current_price(symbol)
    return data.get("price")


def build_portfolio_update_message(user_id: int) -> str:
    investments = get_investments(user_id)
    if not investments:
        return None

    lines = ["📊 *3-Day Portfolio Update*\n"]

    crypto_inv = crypto_cur = 0.0
    stock_inv = stock_cur = 0.0
    global_inv = global_cur = 0.0

    crypto_rows, stock_rows, global_rows = [], [], []

    for inv in investments:
        symbol = inv["symbol"]
        asset_type = inv.get("asset_type", "crypto")
        qty = inv["quantity"]
        buy_price = inv["buy_price"]
        currency = "₦" if asset_type == "stock" else "$"
        invested = qty * buy_price

        current = _get_price_for_inv(inv)

        if current:
            pnl_pct = ((current - buy_price) / buy_price) * 100 if buy_price else 0
            sign = "+" if pnl_pct >= 0 else ""
            emoji = "🟢" if pnl_pct >= 0 else "🔴"
            current_val = qty * current
            row = f"  {emoji} *{symbol}*: {currency}{current:,.4f} ({sign}{pnl_pct:.1f}%)"
        else:
            row = f"  ⚪ *{symbol}*: unavailable"
            current_val = 0.0

        if asset_type == "crypto":
            crypto_rows.append(row)
            crypto_inv += invested
            crypto_cur += current_val
        elif asset_type == "stock":
            stock_rows.append(row)
            stock_inv += invested
            stock_cur += current_val
        else:
            global_rows.append(row)
            global_inv += invested
            global_cur += current_val

    if crypto_rows:
        lines.append("₿ *Crypto*")
        lines.extend(crypto_rows)
        if crypto_inv:
            pnl = crypto_cur - crypto_inv
            sign = "+" if pnl >= 0 else ""
            emoji = "🟢" if pnl >= 0 else "🔴"
            lines.append(f"  Total P/L: {emoji} {sign}${pnl:,.2f}\n")

    if stock_rows:
        lines.append("🇳🇬 *NGX Stocks*")
        lines.extend(stock_rows)
        if stock_inv:
            pnl = stock_cur - stock_inv
            sign = "+" if pnl >= 0 else ""
            emoji = "🟢" if pnl >= 0 else "🔴"
            lines.append(f"  Total P/L: {emoji} {sign}₦{pnl:,.2f}\n")

    if global_rows:
        lines.append("🌍 *Global Stocks*")
        lines.extend(global_rows)
        if global_inv:
            pnl = global_cur - global_inv
            sign = "+" if pnl >= 0 else ""
            emoji = "🟢" if pnl >= 0 else "🔴"
            lines.append(f"  Total P/L: {emoji} {sign}${pnl:,.2f}\n")

    lines.append("_Use /portfolio for full details._")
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

    for uid, user_data in users.items():
        if not user_data.get("alerts_enabled", True):
            continue
        if not user_data.get("sentiment_alerts", True):
            continue

        investments = get_investments(int(uid))
        if not investments:
            continue

        seen = get_seen_headlines(int(uid))
        alert_lines = []
        new_headlines = []

        for inv in investments:
            symbol = inv["symbol"]
            asset_type = inv.get("asset_type", "crypto")

            if asset_type == "stock" and not user_data.get("stock_alerts", True):
                continue
            if asset_type == "crypto" and not user_data.get("crypto_alerts", True):
                continue

            try:
                articles = fetch_symbol_news(symbol, top_n=5)
            except Exception as e:
                logger.warning(f"Symbol news fetch failed for {symbol}: {e}")
                continue

            fresh_important = [
                a for a in articles
                if a["title"] not in seen and _is_important(a)
            ]

            if not fresh_important:
                continue

            display = symbol.replace("-USD", "").replace(".LG", "").replace(".NGX", "")
            alert_lines.append(f"📌 *{display}*")
            for article in fresh_important[:2]:
                link = article.get("link", "")
                title = article["title"]
                emoji = article.get("emoji", "⚪")
                sentiment = article.get("sentiment", "NEUTRAL")
                source = article.get("source", "")
                entry = f"{emoji} [{title}]({link})" if link else f"{emoji} {title}"
                if sentiment != "NEUTRAL":
                    entry += f" — *{sentiment}*"
                if source:
                    entry += f"\n   _{source}_"
                alert_lines.append(entry)
                new_headlines.append(title)

        if alert_lines:
            header = "🚨 *Breaking News — Your Holdings*\n"
            msg = header + "\n\n".join(alert_lines)
            try:
                await app.bot.send_message(
                    chat_id=int(uid),
                    text=msg,
                    parse_mode="Markdown",
                    disable_web_page_preview=True,
                )
                add_seen_headlines(int(uid), new_headlines)
                logger.info(f"Sent symbol news alert to {uid} ({len(new_headlines)} headlines)")
            except Exception as e:
                logger.error(f"Alert send error for {uid}: {e}")


async def send_watchlist_alerts(app):
    users = get_all_users()

    try:
        data = fetch_watchlist_opportunities()
        msg = format_watchlist_message(data)
    except Exception as e:
        logger.error(f"Watchlist fetch failed: {e}")
        return

    has_content = (
        data.get("trending_crypto") or
        data.get("crypto_picks") or
        data.get("nigeria_picks")
    )
    if not has_content:
        return

    for uid, user_data in users.items():
        if not user_data.get("alerts_enabled", True):
            continue
        if not user_data.get("watchlist_alerts", True):
            continue
        try:
            await app.bot.send_message(
                chat_id=int(uid),
                text=msg,
                parse_mode="Markdown",
                disable_web_page_preview=True,
            )
            logger.info(f"Sent watchlist alert to {uid}")
        except Exception as e:
            logger.error(f"Watchlist alert send error for {uid}: {e}")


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
        send_watchlist_alerts,
        "interval",
        hours=12,
        args=[app],
        id="watchlist_alerts",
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
