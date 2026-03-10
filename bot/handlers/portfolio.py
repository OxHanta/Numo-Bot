from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from bot.utils.storage import get_investments, add_investment, remove_investment, edit_investment
from bot.utils.market_data import (
    lookup_any_symbol,
    fetch_ngx_price_list,
    lookup_coingecko,
)

AWAIT_TYPE, AWAIT_SYMBOL, AWAIT_QTY, AWAIT_PRICE = range(4)
EDIT_SELECT, EDIT_ACTION, EDIT_ADDQTY, EDIT_ADDPRICE, EDIT_SETPRICE = range(10, 15)

TYPE_KEYBOARD = InlineKeyboardMarkup([
    [
        InlineKeyboardButton("₿ Crypto / Token", callback_data="inv_type_crypto"),
        InlineKeyboardButton("🇳🇬 NGX Stock", callback_data="inv_type_stock"),
    ],
    [InlineKeyboardButton("🌍 Global Stock / ETF", callback_data="inv_type_global")],
    [InlineKeyboardButton("❌ Cancel", callback_data="inv_cancel")],
])

TYPE_HINTS = {
    "crypto": (
        "₿ *Crypto / Token*\n\n"
        "Enter the token symbol:\n"
        "Examples: `BTC`, `ETH`, `OPN`, `PEPE`, `SOL`, `DOGE`\n\n"
        "_Supports all coins on CoinGecko (Binance, DEXes, etc.)_"
    ),
    "stock": (
        "🇳🇬 *NGX Stock*\n\n"
        "Enter the NGX stock symbol:\n"
        "Examples: `DANGCEM`, `GTCO`, `ZENITHBANK`, `MTNN`, `SEPLAT`, `NESTLE`\n\n"
        "_Supports all 337+ stocks listed on the Nigeria Stock Exchange._"
    ),
    "global": (
        "🌍 *Global Stock / ETF*\n\n"
        "Enter the Yahoo Finance ticker:\n"
        "Examples: `AAPL`, `TSLA`, `NVDA`, `AMZN`, `SPY`, `QQQ`\n\n"
        "_Supports any stock or ETF listed on Yahoo Finance._"
    ),
}


async def validate_symbol(symbol: str, asset_type: str) -> dict:
    sym = symbol.upper().strip()
    if asset_type == "stock":
        prices = fetch_ngx_price_list()
        if sym in prices:
            return {
                "valid": True,
                "symbol": sym,
                "price": prices[sym],
                "display": f"₦{prices[sym]:,.2f}",
                "name": sym,
                "currency": "NGN",
            }
        return {"valid": False, "error": f"`{sym}` not found on NGX. Check the symbol and try again.\nBrowse NGX stocks at ngxgroup.com"}

    if asset_type == "crypto":
        cg = lookup_coingecko(sym)
        if cg and cg.get("price"):
            return {
                "valid": True,
                "symbol": cg["symbol"],
                "name": cg["name"],
                "coin_id": cg.get("coin_id", ""),
                "price": cg["price"],
                "display": cg["display_price"],
                "currency": "USD",
            }
        yf_result = lookup_any_symbol(sym + "-USD")
        if yf_result.get("price"):
            return {
                "valid": True,
                "symbol": sym,
                "name": sym,
                "price": yf_result["price"],
                "display": yf_result.get("display_price", f"${yf_result['price']}"),
                "currency": "USD",
            }
        return {"valid": False, "error": f"`{sym}` not found. Make sure you entered the correct ticker symbol (e.g. BTC, OPN, PEPE)."}

    if asset_type == "global":
        for ticker in [sym, sym + ".L", sym + ".NS"]:
            result = lookup_any_symbol(ticker)
            if result.get("price"):
                return {
                    "valid": True,
                    "symbol": ticker,
                    "name": ticker,
                    "price": result["price"],
                    "display": result.get("display_price", f"${result['price']}"),
                    "currency": "USD",
                }
        return {"valid": False, "error": f"`{sym}` not found on Yahoo Finance. Try the full ticker (e.g. AAPL, TSLA, NVDA)."}

    return {"valid": False, "error": "Unknown asset type."}


def _fetch_current_price(inv: dict):
    asset_type = inv.get("asset_type", "crypto")
    symbol = inv["symbol"]
    coin_id = inv.get("coin_id", "")

    if asset_type == "stock":
        return lookup_any_symbol(symbol).get("price")

    if asset_type == "crypto":
        if coin_id:
            from bot.utils.market_data import COINGECKO_PRICE
            import requests
            try:
                r = requests.get(COINGECKO_PRICE.format(coin_id), timeout=8)
                pdata = r.json().get(coin_id, {})
                usd = pdata.get("usd")
                if usd:
                    return float(usd)
            except Exception:
                pass
        return lookup_any_symbol(symbol + "-USD").get("price")

    return lookup_any_symbol(symbol).get("price")


def _pl_line(pnl: float, pnl_pct: float, currency: str) -> str:
    emoji = "🟢" if pnl >= 0 else "🔴"
    sign = "+" if pnl >= 0 else ""
    return f"   P/L: {emoji} {sign}{currency}{pnl:,.4f} ({sign}{pnl_pct:.1f}%)"


def _section_summary(label: str, invested: float, current: float, currency: str) -> str:
    if not invested:
        return ""
    pnl = current - invested
    pnl_pct = (pnl / invested) * 100
    sign = "+" if pnl >= 0 else ""
    emoji = "🟢" if pnl >= 0 else "🔴"
    return (
        f"📌 *{label} Summary*\n"
        f"   Invested: {currency}{invested:,.2f}\n"
        f"   Current:  {currency}{current:,.2f}\n"
        f"   P/L: {emoji} {sign}{currency}{pnl:,.2f} ({sign}{pnl_pct:.1f}%)"
    )


def format_portfolio(investments: list) -> str:
    if not investments:
        return (
            "💼 *Your Portfolio is Empty*\n\n"
            "Use /add\\_investment to start tracking your investments."
        )

    crypto_lines, stock_lines, global_lines = [], [], []
    crypto_inv = crypto_cur = 0.0
    stock_inv = stock_cur = 0.0
    global_inv = global_cur = 0.0

    crypto_idx = stock_idx = global_idx = 1

    for inv in investments:
        symbol = inv["symbol"]
        qty = inv["quantity"]
        buy_price = inv["buy_price"]
        asset_type = inv.get("asset_type", "crypto")
        currency = "₦" if asset_type == "stock" else "$"
        invested = qty * buy_price
        current_price = _fetch_current_price(inv)

        if current_price:
            current_val = qty * current_price
            pnl = current_val - invested
            pnl_pct = (pnl / invested) * 100 if invested else 0
            row = (
                f"  {symbol}\n"
                f"   Qty: {qty} | Buy: {currency}{buy_price:,.4f}\n"
                f"   Invested: {currency}{invested:,.2f}\n"
                f"   Now: {currency}{current_price:,.4f}\n"
                f"{_pl_line(pnl, pnl_pct, currency)}"
            )
        else:
            current_val = 0.0
            row = (
                f"  {symbol}\n"
                f"   Qty: {qty} | Buy: {currency}{buy_price:,.4f}\n"
                f"   Invested: {currency}{invested:,.2f} | Current: unavailable"
            )

        if asset_type == "crypto":
            crypto_lines.append(f"{crypto_idx}. *{symbol}*\n" + "\n".join(row.split("\n")[1:]))
            crypto_idx += 1
            crypto_inv += invested
            crypto_cur += current_val
        elif asset_type == "stock":
            stock_lines.append(f"{stock_idx}. *{symbol}*\n" + "\n".join(row.split("\n")[1:]))
            stock_idx += 1
            stock_inv += invested
            stock_cur += current_val
        else:
            global_lines.append(f"{global_idx}. *{symbol}*\n" + "\n".join(row.split("\n")[1:]))
            global_idx += 1
            global_inv += invested
            global_cur += current_val

    sections = ["💼 *Your Portfolio*"]

    if crypto_lines:
        sections.append("\n₿ *Crypto Holdings*")
        sections.extend(crypto_lines)
        if crypto_inv:
            sections.append(_section_summary("Crypto", crypto_inv, crypto_cur, "$"))

    if stock_lines:
        sections.append("\n🇳🇬 *NGX Stock Holdings*")
        sections.extend(stock_lines)
        if stock_inv:
            sections.append(_section_summary("NGX Stocks", stock_inv, stock_cur, "₦"))

    if global_lines:
        sections.append("\n🌍 *Global Stock Holdings*")
        sections.extend(global_lines)
        if global_inv:
            sections.append(_section_summary("Global Stocks", global_inv, global_cur, "$"))

    return "\n".join(sections)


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
            InlineKeyboardButton("✏️ Edit Investment", callback_data="edit_inv_menu"),
        ],
        [
            InlineKeyboardButton("➖ Remove Investment", callback_data="remove_inv_menu"),
        ],
    ]
    await msg.reply_text(text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))


async def add_investment_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
        msg = update.callback_query.message
    else:
        msg = update.message

    context.user_data.clear()
    await msg.reply_text(
        "➕ *Add Investment*\n\n"
        "Step 1/4: What type of asset do you want to track?",
        parse_mode="Markdown",
        reply_markup=TYPE_KEYBOARD,
    )
    return AWAIT_TYPE


async def await_type_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "inv_cancel":
        await query.message.reply_text("❌ Cancelled.")
        return ConversationHandler.END

    type_map = {
        "inv_type_crypto": "crypto",
        "inv_type_stock": "stock",
        "inv_type_global": "global",
    }
    asset_type = type_map.get(data, "crypto")
    context.user_data["inv_type"] = asset_type

    await query.message.reply_text(
        f"Step 2/4: {TYPE_HINTS[asset_type]}\n\nType /cancel to cancel.",
        parse_mode="Markdown",
    )
    return AWAIT_SYMBOL


async def await_symbol(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.message.text.strip().upper()
    asset_type = context.user_data.get("inv_type", "crypto")

    await update.message.reply_text(f"🔍 Validating *{raw}*...", parse_mode="Markdown")

    result = await validate_symbol(raw, asset_type)

    if not result["valid"]:
        await update.message.reply_text(
            f"⚠️ {result['error']}\n\nPlease try a different symbol or type /cancel.",
            parse_mode="Markdown",
        )
        return AWAIT_SYMBOL

    context.user_data["inv_symbol"] = result["symbol"]
    context.user_data["inv_name"] = result.get("name", result["symbol"])
    context.user_data["inv_coin_id"] = result.get("coin_id", "")
    context.user_data["inv_currency"] = result.get("currency", "USD")
    context.user_data["inv_current_price"] = result["price"]

    currency_sym = "₦" if result.get("currency") == "NGN" else "$"
    name_line = f"Name: *{result['name']}*\n" if result.get("name") and result["name"] != result["symbol"] else ""

    await update.message.reply_text(
        f"✅ *{result['symbol']}* found!\n"
        f"{name_line}"
        f"Current Price: `{currency_sym}{result['price']:,.6f}`\n\n"
        f"Step 3/4: How many units do you hold?\n"
        f"Example: `0.5`, `100`, `1000`",
        parse_mode="Markdown",
    )
    return AWAIT_QTY


async def await_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        qty = float(update.message.text.strip().replace(",", ""))
        if qty <= 0:
            raise ValueError
        context.user_data["inv_qty"] = qty
    except ValueError:
        await update.message.reply_text("⚠️ Please enter a valid positive number. Example: `0.5` or `1000`", parse_mode="Markdown")
        return AWAIT_QTY

    currency_sym = "₦" if context.user_data.get("inv_currency") == "NGN" else "$"
    current = context.user_data.get("inv_current_price", 0)
    await update.message.reply_text(
        f"Quantity: *{qty}*\n\n"
        f"Step 4/4: What was your average *buy price* per unit? ({currency_sym})\n"
        f"Current price is `{currency_sym}{current:,.6f}`\n"
        f"Example: `{current:,.2f}`",
        parse_mode="Markdown",
    )
    return AWAIT_PRICE


async def await_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        price = float(update.message.text.strip().replace(",", ""))
        if price <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Please enter a valid positive price.", parse_mode="Markdown")
        return AWAIT_PRICE

    symbol = context.user_data["inv_symbol"]
    asset_type = context.user_data["inv_type"]
    qty = context.user_data["inv_qty"]
    coin_id = context.user_data.get("inv_coin_id", "")
    currency_sym = "₦" if context.user_data.get("inv_currency") == "NGN" else "$"
    current = context.user_data.get("inv_current_price", price)

    pnl = (current - price) * qty
    pnl_pct = ((current - price) / price) * 100 if price else 0
    pnl_emoji = "🟢" if pnl >= 0 else "🔴"
    sign = "+" if pnl >= 0 else ""

    add_investment(update.effective_user.id, symbol, asset_type, qty, price, coin_id)

    await update.message.reply_text(
        f"✅ *Investment Added!*\n\n"
        f"Asset: *{symbol}* ({asset_type.upper()})\n"
        f"Quantity: `{qty}`\n"
        f"Buy Price: `{currency_sym}{price:,.6f}`\n"
        f"Current Price: `{currency_sym}{current:,.6f}`\n"
        f"Unrealised P/L: {pnl_emoji} {sign}{currency_sym}{abs(pnl):,.4f} ({sign}{pnl_pct:.1f}%)\n\n"
        f"Use /portfolio to view all holdings.",
        parse_mode="Markdown",
    )
    return ConversationHandler.END


async def cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ Cancelled.")
    return ConversationHandler.END


async def remove_investment_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    investments = get_investments(user_id)
    if not investments:
        await update.message.reply_text("Your portfolio is empty. Nothing to remove.")
        return
    buttons = []
    for i, inv in enumerate(investments):
        label = f"{i+1}. {inv['symbol']} — {inv['asset_type'].upper()} ({inv['quantity']})"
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
        label = f"{i+1}. {inv['symbol']} — {inv['asset_type'].upper()} ({inv['quantity']})"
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


async def edit_inv_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    investments = get_investments(user_id)
    if not investments:
        await query.message.reply_text("Your portfolio is empty. Nothing to edit.")
        return ConversationHandler.END

    buttons = []
    for i, inv in enumerate(investments):
        currency = "₦" if inv.get("asset_type") == "stock" else "$"
        label = f"{i+1}. {inv['symbol']} — {inv['quantity']} units @ {currency}{inv['buy_price']:,.4f}"
        buttons.append([InlineKeyboardButton(label, callback_data=f"edit_select_{i}")])
    buttons.append([InlineKeyboardButton("❌ Cancel", callback_data="edit_cancel")])

    await query.message.reply_text(
        "✏️ *Edit Investment*\n\nWhich investment do you want to edit?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(buttons),
    )
    return EDIT_SELECT


async def edit_select_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "edit_cancel":
        await query.message.reply_text("❌ Cancelled.")
        return ConversationHandler.END

    index = int(query.data.replace("edit_select_", ""))
    user_id = query.from_user.id
    investments = get_investments(user_id)
    inv = investments[index]
    currency = "₦" if inv.get("asset_type") == "stock" else "$"

    context.user_data["edit_index"] = index
    context.user_data["edit_inv"] = inv
    context.user_data["edit_currency"] = currency

    buttons = [
        [InlineKeyboardButton("➕ Add More Units", callback_data="edit_action_addunits")],
        [InlineKeyboardButton("📝 Update Avg Buy Price", callback_data="edit_action_setprice")],
        [InlineKeyboardButton("❌ Cancel", callback_data="edit_cancel")],
    ]
    await query.message.reply_text(
        f"✏️ *Editing {inv['symbol']}*\n"
        f"Current: {inv['quantity']} units @ {currency}{inv['buy_price']:,.4f}\n\n"
        "What would you like to do?",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(buttons),
    )
    return EDIT_ACTION


async def edit_action_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "edit_cancel":
        await query.message.reply_text("❌ Cancelled.")
        return ConversationHandler.END

    inv = context.user_data.get("edit_inv", {})
    currency = context.user_data.get("edit_currency", "$")

    if query.data == "edit_action_addunits":
        context.user_data["edit_action"] = "addunits"
        await query.message.reply_text(
            f"➕ *Add More Units to {inv['symbol']}*\n\n"
            f"Current holding: *{inv['quantity']} units* @ {currency}{inv['buy_price']:,.4f}\n\n"
            "How many *additional units* did you buy?\n"
            "Example: `0.5`, `100`, `1000`",
            parse_mode="Markdown",
        )
        return EDIT_ADDQTY

    if query.data == "edit_action_setprice":
        context.user_data["edit_action"] = "setprice"
        await query.message.reply_text(
            f"📝 *Update Buy Price for {inv['symbol']}*\n\n"
            f"Current avg buy price: {currency}{inv['buy_price']:,.4f}\n\n"
            f"Enter your new average buy price ({currency}):\n"
            f"Example: `{inv['buy_price']:,.2f}`",
            parse_mode="Markdown",
        )
        return EDIT_SETPRICE

    return EDIT_ACTION


async def edit_addqty_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        new_qty = float(update.message.text.strip().replace(",", ""))
        if new_qty <= 0:
            raise ValueError
        context.user_data["edit_new_qty"] = new_qty
    except ValueError:
        await update.message.reply_text("⚠️ Please enter a valid positive number. Example: `0.5` or `100`", parse_mode="Markdown")
        return EDIT_ADDQTY

    inv = context.user_data.get("edit_inv", {})
    currency = context.user_data.get("edit_currency", "$")
    await update.message.reply_text(
        f"At what price did you buy the additional *{new_qty}* units? ({currency})\n"
        f"Example: `{inv.get('buy_price', 0):,.2f}`",
        parse_mode="Markdown",
    )
    return EDIT_ADDPRICE


async def edit_addprice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        new_price = float(update.message.text.strip().replace(",", ""))
        if new_price <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Please enter a valid positive price.", parse_mode="Markdown")
        return EDIT_ADDPRICE

    user_id = update.effective_user.id
    index = context.user_data["edit_index"]
    inv = context.user_data["edit_inv"]
    new_qty = context.user_data["edit_new_qty"]
    currency = context.user_data.get("edit_currency", "$")

    old_qty = inv["quantity"]
    old_price = inv["buy_price"]
    total_qty = old_qty + new_qty
    avg_price = (old_qty * old_price + new_qty * new_price) / total_qty

    edit_investment(user_id, index, {"quantity": total_qty, "buy_price": round(avg_price, 8)})

    await update.message.reply_text(
        f"✅ *{inv['symbol']} Updated*\n\n"
        f"Added: {new_qty} units @ {currency}{new_price:,.4f}\n"
        f"New total: *{total_qty} units*\n"
        f"New avg buy price: *{currency}{avg_price:,.4f}*\n\n"
        "Use /portfolio to view your updated holdings.",
        parse_mode="Markdown",
    )
    return ConversationHandler.END


async def edit_setprice_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        new_price = float(update.message.text.strip().replace(",", ""))
        if new_price <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Please enter a valid positive price.", parse_mode="Markdown")
        return EDIT_SETPRICE

    user_id = update.effective_user.id
    index = context.user_data["edit_index"]
    inv = context.user_data["edit_inv"]
    currency = context.user_data.get("edit_currency", "$")

    edit_investment(user_id, index, {"buy_price": round(new_price, 8)})

    await update.message.reply_text(
        f"✅ *{inv['symbol']} Updated*\n\n"
        f"New avg buy price: *{currency}{new_price:,.4f}*\n\n"
        "Use /portfolio to view your updated holdings.",
        parse_mode="Markdown",
    )
    return ConversationHandler.END
