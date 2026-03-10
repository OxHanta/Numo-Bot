import json
import os
from datetime import datetime
from bot.config import DB_FILE, INVESTMENTS_FILE, NGX_HISTORY_FILE, SEEN_HEADLINES_FILE


def load_json(filepath: str) -> dict:
    if not os.path.exists(filepath):
        return {}
    with open(filepath, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


def save_json(filepath: str, data: dict):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2, default=str)


def get_user(user_id: int) -> dict:
    users = load_json(DB_FILE)
    uid = str(user_id)
    if uid not in users:
        users[uid] = {
            "user_id": user_id,
            "alerts_enabled": True,
            "crypto_alerts": True,
            "stock_alerts": True,
            "sentiment_alerts": True,
            "technical_alerts": True,
            "ml_alerts": True,
            "watchlist_alerts": True,
            "joined": datetime.utcnow().isoformat(),
            "last_update": None,
        }
        save_json(DB_FILE, users)
    return users[uid]


def update_user(user_id: int, updates: dict):
    users = load_json(DB_FILE)
    uid = str(user_id)
    if uid not in users:
        get_user(user_id)
        users = load_json(DB_FILE)
    users[uid].update(updates)
    save_json(DB_FILE, users)


def get_all_users() -> dict:
    return load_json(DB_FILE)


def get_investments(user_id: int) -> list:
    data = load_json(INVESTMENTS_FILE)
    return data.get(str(user_id), [])


def add_investment(user_id: int, symbol: str, asset_type: str, quantity: float, buy_price: float, coin_id: str = ""):
    data = load_json(INVESTMENTS_FILE)
    uid = str(user_id)
    if uid not in data:
        data[uid] = []
    data[uid].append({
        "symbol": symbol.upper(),
        "asset_type": asset_type,
        "quantity": quantity,
        "buy_price": buy_price,
        "coin_id": coin_id,
        "added_at": datetime.utcnow().isoformat(),
    })
    save_json(INVESTMENTS_FILE, data)


def remove_investment(user_id: int, index: int) -> bool:
    data = load_json(INVESTMENTS_FILE)
    uid = str(user_id)
    if uid in data and 0 <= index < len(data[uid]):
        data[uid].pop(index)
        save_json(INVESTMENTS_FILE, data)
        return True
    return False


def update_last_ping(user_id: int):
    update_user(user_id, {"last_update": datetime.utcnow().isoformat()})


def record_ngx_prices(prices: dict):
    data = load_json(NGX_HISTORY_FILE)
    today = datetime.utcnow().strftime("%Y-%m-%d")
    for symbol, price in prices.items():
        if symbol not in data:
            data[symbol] = []
        existing_dates = {entry["date"] for entry in data[symbol]}
        if today not in existing_dates:
            data[symbol].append({"date": today, "price": price})
        data[symbol] = sorted(data[symbol], key=lambda x: x["date"])
        if len(data[symbol]) > 365:
            data[symbol] = data[symbol][-365:]
    save_json(NGX_HISTORY_FILE, data)


def get_ngx_history(symbol: str) -> list:
    data = load_json(NGX_HISTORY_FILE)
    entries = data.get(symbol.upper().replace(".NGX", ""), [])
    return [e["price"] for e in entries]


def get_ngx_history_count(symbol: str) -> int:
    return len(get_ngx_history(symbol))


def edit_investment(user_id: int, index: int, updates: dict) -> bool:
    data = load_json(INVESTMENTS_FILE)
    uid = str(user_id)
    if uid in data and 0 <= index < len(data[uid]):
        data[uid][index].update(updates)
        save_json(INVESTMENTS_FILE, data)
        return True
    return False


def get_seen_headlines(user_id: int) -> set:
    data = load_json(SEEN_HEADLINES_FILE)
    return set(data.get(str(user_id), {}).get("headlines", []))


def add_seen_headlines(user_id: int, headlines: list):
    data = load_json(SEEN_HEADLINES_FILE)
    uid = str(user_id)
    today = datetime.utcnow().strftime("%Y-%m-%d")
    if uid not in data:
        data[uid] = {"headlines": [], "last_cleared": today}
    last_cleared = data[uid].get("last_cleared", today)
    days_since = (datetime.utcnow() - datetime.strptime(last_cleared, "%Y-%m-%d")).days
    if days_since >= 7:
        data[uid] = {"headlines": [], "last_cleared": today}
    existing = set(data[uid]["headlines"])
    existing.update(headlines)
    data[uid]["headlines"] = list(existing)[-500:]
    save_json(SEEN_HEADLINES_FILE, data)
