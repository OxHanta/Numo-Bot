from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters
from bot.utils.storage import get_investments, add_investment, remove_investment
from bot.utils.market_data import fetch_current_price

AWAIT_SYMBOL, AWAIT_TYPE, AWAIT_QTY, AWAIT_PRICE = range(4)


def format_portfolio(investments: list) -> str:
    if not investments:
        return (
            "💼 *Your Portfolio is Empty*\n\n"
            "Use /add\\_investment to start tracking your investments."
        )

    lines = ["💼 *Your Portfolio*\n"]
    total_invested = 0
    total_current = 0

    for i, inv in enumerate(investments):
        symbol = inv["symbol"]
        qty = inv["quantity"]
        buy_price = inv["buy_price"]
        asset_type = inv.get("asset_type", "crypto")

        if asset_type == "crypto":
            lookup = symbol + "-USD"
        else:
            lookup = symbol + ".LG"

        current_data = fetch_current_price(lookup)
        current_price = current_data.get("price")

        invested = qty * buy_price
        total_invested += invested

        currency = "$" if asset_type == "crypto" else "₦"

        if current_price:
            current_val = qty * current_price
            total_current += current_val
            pnl = current_val - invested
            pnl_pct = (pnl / invested) * 100 if invested else 0
            pnl_emoji = "🟢" if pnl >= 0 else "🔴"
            sign = "+" if pnl >= 0 else ""
            lines.append(
                f"{i+1}. *{symbol}* ({asset_type.upper()})\n"
                f"   Qty: {qty} | Buy: {currency}{buy_price:,.4f}\n"
                f"   Current: {currency}{current_price:,.4f}\n"
                f"   P/L: {pnl_emoji} {sign}{currency}{pnl:,.2f} ({sign}{pnl_pct:.1f}%)"
            )
        else:
            invested_display = f"{currency}{invested:,.2f}"
            lines.append(
                f"{i+1}. *{symbol}* ({asset_type.upper()})\n"
                f"   Qty: {qty} | Buy: {currency}{buy_price:,.4f}\n"
                f"   Current price: unavailable\n"
                f"   Invested: {invested_display}"
            )

    lines.append(f"\n*Total Invested:* ${total_invested:,.2f}")
    if total_current:
        total_pnl = total_current - total_invested
        total_pnl_pct = (total_pnl / total_invested) * 100 if total_invested else 0
        sign = "+" if total_pnl >= 0 else ""
        emoji = "🟢" if total_pnl >= 0 else "🔴"
        lines.append(f"*Portfolio Value:* ${total_current:,.2f}")
        lines.append(f"*Total P/L:* {emoji} {sign}${total_pnl:,.2f} ({sign}{total_pnl_pct:.1f}%)")

    return "\n".join(lines)


async def portfolio_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        user_id = query.from_user.id
        msg = query.message
    else:
        user_id = update.effective_user.id
        msg = update.message

    await msg.reply_text("⏳ Loading your portfolio...")
    investments = get_investments(user_id)
    text = format_portfolio(investments)

    keyboard = [
        [
            InlineKeyboardButton("➕ Add Investment", callback_data="add_inv"),
            InlineKeyboardButton("➖ Remove Investment", callback_data="remove_inv_menu"),
        ]
    ]
    await msg.reply_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))


async def add_investment_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
        msg = update.callback_query.message
    else:
        msg = update.message

    await msg.reply_text(
        "➕ *Add Investment*\n\nStep 1/4: Enter the asset symbol.\n"
        "Examples: `BTC`, `ETH`, `DANGCEM`, `GTCO`\n\n"
        "Type /cancel to cancel.",
        parse_mode="Markdown",
    )
    return AWAIT_SYMBOL


async def await_symbol(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["inv_symbol"] = update.message.text.strip().upper()
    keyboard = [
        [
            InlineKeyboardButton("Crypto", callback_data="inv_type_crypto"),
            InlineKeyboardButton("Nigeria Stock", callback_data="inv_type_stock"),
        ]
    ]
    await update.message.reply_text(
        f"Symbol: *{context.user_data['inv_symbol']}*\n\nStep 2/4: Is this Crypto or a Nigeria Stock?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return AWAIT_TYPE


async def await_type_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    asset_type = "crypto" if query.data == "inv_type_crypto" else "stock"
    context.user_data["inv_type"] = asset_type
    await query.message.reply_text(
        f"Type: *{asset_type.upper()}*\n\nStep 3/4: Enter the quantity you hold.\nExample: `0.5` or `100`",
        parse_mode="Markdown",
    )
    return AWAIT_QTY


async def await_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        qty = float(update.message.text.strip())
        if qty <= 0:
            raise ValueError
        context.user_data["inv_qty"] = qty
    except ValueError:
        await update.message.reply_text("⚠️ Please enter a valid positive number for quantity.")
        return AWAIT_QTY

    currency = "$" if context.user_data.get("inv_type") == "crypto" else "₦"
    await update.message.reply_text(
        f"Quantity: *{qty}*\n\nStep 4/4: Enter your average buy price per unit ({currency}).\nExample: `45000`",
        parse_mode="Markdown",
    )
    return AWAIT_PRICE


async def await_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        price = float(update.message.text.strip().replace(",", ""))
        if price <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Please enter a valid positive price.")
        return AWAIT_PRICE

    symbol = context.user_data["inv_symbol"]
    asset_type = context.user_data["inv_type"]
    qty = context.user_data["inv_qty"]

    add_investment(update.effective_user.id, symbol, asset_type, qty, price)

    await update.message.reply_text(
        f"✅ *Investment Added!*\n\n"
        f"Asset: *{symbol}* ({asset_type.upper()})\n"
        f"Quantity: {qty}\n"
        f"Buy Price: {price:,.4f}\n\n"
        f"Use /portfolio to view your holdings.",
        parse_mode="Markdown",
    )
    return ConversationHandler.END


async def cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Operation cancelled.")
    return ConversationHandler.END


async def remove_investment_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    investments = get_investments(user_id)
    if not investments:
        await update.message.reply_text("Your portfolio is empty. Nothing to remove.")
        return
    buttons = []
    for i, inv in enumerate(investments):
        label = f"{i+1}. {inv['symbol']} ({inv['quantity']})"
        buttons.append([InlineKeyboardButton(label, callback_data=f"remove_inv_{i}")])
    await update.message.reply_text(
        "Select an investment to remove:",
        reply_markup=InlineKeyboardMarkup(buttons),
    )


async def remove_inv_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    investments = get_investments(user_id)
    if not investments:
        await query.message.reply_text("Your portfolio is empty. Nothing to remove.")
        return

    buttons = []
    for i, inv in enumerate(investments):
        label = f"{i+1}. {inv['symbol']} ({inv['quantity']})"
        buttons.append([InlineKeyboardButton(label, callback_data=f"remove_inv_{i}")])

    await query.message.reply_text(
        "Select an investment to remove:",
        reply_markup=InlineKeyboardMarkup(buttons),
    )


async def remove_inv_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    index = int(query.data.replace("remove_inv_", ""))
    user_id = query.from_user.id
    success = remove_investment(user_id, index)
    if success:
        await query.message.reply_text("✅ Investment removed successfully.")
    else:
        await query.message.reply_text("⚠️ Could not find that investment.")
