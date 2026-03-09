import os

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
SESSION_SECRET = os.environ.get("SESSION_SECRET", "dev-secret-key")

ADMIN_IDS = []

DB_FILE = "bot/data/users.json"
INVESTMENTS_FILE = "bot/data/user_investments.json"
KNOWLEDGE_FILE = "bot/data/knowledge_base.json"
NGX_HISTORY_FILE = "bot/data/ngx_price_history.json"

INVESTMENT_UPDATE_INTERVAL_DAYS = 3
ALERT_CHECK_INTERVAL_HOURS = 6

CRYPTO_SYMBOLS = ["BTC-USD", "ETH-USD", "BNB-USD", "ADA-USD", "SOL-USD", "XRP-USD"]
NIGERIA_STOCKS = ["DANGCEM.LG", "GTCO.LG", "ZENITHBANK.LG", "MTNN.LG", "AIRTELAFRI.LG"]

CRYPTO_NEWS_SOURCES = [
    "https://cryptonews.com/news/",
    "https://coindesk.com/",
]

DISCLAIMER = (
    "DISCLAIMER: This bot provides market analysis and alerts for informational purposes only. "
    "It does NOT constitute financial advice. Crypto and stock investments carry significant risk, "
    "including loss of principal. Always do your own research and consult a licensed financial "
    "advisor before making investment decisions. Past performance is not indicative of future results."
)

ABOUT = (
    "CryptoNaija AlertBot\n\n"
    "This bot monitors cryptocurrency and Nigeria Stock Exchange (NGX) markets to provide:\n"
    "• Sentiment analysis on market news\n"
    "• Technical analysis signals (RSI, MACD, Bollinger Bands)\n"
    "• ML-based price trend predictions\n"
    "• Portfolio tracking and 3-day update pings\n\n"
    "Supported Markets:\n"
    "• Crypto: BTC, ETH, BNB, ADA, SOL, XRP\n"
    "• NGX Stocks: DANGCEM, GTCO, ZENITHBANK, MTN, AIRTELAFRI\n\n"
    "Built with Python, NLTK, scikit-learn, and python-telegram-bot."
)
