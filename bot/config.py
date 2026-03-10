import os

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
SESSION_SECRET = os.environ.get("SESSION_SECRET", "dev-secret-key")

ADMIN_IDS = []

DB_FILE = "bot/data/users.json"
INVESTMENTS_FILE = "bot/data/user_investments.json"
KNOWLEDGE_FILE = "bot/data/knowledge_base.json"
NGX_HISTORY_FILE = "bot/data/ngx_price_history.json"
SEEN_HEADLINES_FILE = "bot/data/seen_headlines.json"

INVESTMENT_UPDATE_INTERVAL_DAYS = 3
ALERT_CHECK_INTERVAL_HOURS = 6

CRYPTO_SYMBOLS = ["BTC-USD", "ETH-USD", "BNB-USD", "ADA-USD", "SOL-USD", "XRP-USD"]
NIGERIA_STOCKS = ["DANGCEM.LG", "GTCO.LG", "ZENITHBANK.LG", "MTNN.LG", "AIRTELAFRI.LG"]

CRYPTO_NEWS_SOURCES = [
    "https://cryptonews.com/news/",
    "https://coindesk.com/",
]

DISCLAIMER = (
    "This bot provides information and alerts only — not financial or investment advice. "
    "Always do your own research and consider the high risks of trading crypto and stocks. "
    "Past performance is no guarantee of future results."
)

ABOUT = (
    "Numo is your personal market intelligence bot. Get real-time alerts on crypto and stocks, "
    "track market sentiment, monitor technicals, stay ahead of breaking news, and keep tabs on "
    "your portfolio — all in one place. Whether you're a seasoned trader or just getting started, "
    "Numo turns market noise into clear, actionable signals. Stay informed. Stay ahead."
)
