# CryptoNaija AlertBot

A Telegram bot for Crypto and Nigeria Stock Exchange (NGX) market alerts, built with Python 3.11.

## Architecture

```
main.py               — Entry point
bot/
  app.py              — Application setup, handlers registration, lifecycle hooks
  config.py           — Configuration constants (symbols, messages, file paths)
  callbacks.py        — Central callback query router for inline buttons
  scheduler.py        — APScheduler tasks: 3-day portfolio pings, 6-hour market alerts

  handlers/
    start.py          — /start, /help, /about, /disclaimer
    prices.py         — /prices, live crypto & NGX price display
    news.py           — /news, crypto & stock news with sentiment
    analysis.py       — /ta (technical analysis), /predict (ML prediction)
    portfolio.py      — /portfolio, /add_investment (ConversationHandler), /remove_investment
    settings.py       — /settings, inline toggle for alert preferences
    admin.py          — /admin, /admin_stats, /update_kb, /broadcast

  models/
    nlp_model.py      — TextBlob + keyword-based sentiment analysis
    ml_model.py       — scikit-learn LinearRegression trend prediction

  utils/
    technical_analysis.py     — RSI, MACD, Bollinger Bands, SMA computations
    news_sentiment_analysis.py — News fetching + sentiment formatting
    market_data.py            — yfinance price history & current price fetching
    storage.py                — JSON-based user & investment persistence

  data/
    users.json            — User preferences & alert settings
    user_investments.json — User portfolio holdings
    knowledge_base.json   — NLP keyword lists (admin-updatable)
```

## Features

- **Live Prices**: BTC, ETH, BNB, ADA, SOL, XRP + NGX top 5 stocks via yfinance
- **Sentiment Analysis**: TextBlob + custom keyword NLP on market news
- **Technical Analysis**: RSI, MACD, Bollinger Bands, SMA20/50
- **ML Predictions**: scikit-learn LinearRegression trend forecasting
- **Portfolio Tracking**: Add investments, see real-time P/L
- **3-Day Investment Pings**: Scheduled APScheduler jobs
- **Alert Preferences**: Per-user toggles (crypto, stocks, sentiment, TA, ML)
- **Admin Panel**: Broadcast messages, update knowledge base, view stats

## Tech Stack

- Python 3.11
- python-telegram-bot 20.7
- yfinance (market data)
- NLTK / TextBlob (NLP)
- scikit-learn (ML)
- pandas / numpy (data processing)
- matplotlib / seaborn (charting - available)
- APScheduler (scheduled tasks)
- Flask (available for future webhook deployment)

## Environment Variables

- `TELEGRAM_BOT_TOKEN` — Bot token from @BotFather (stored as Replit secret)
- `SESSION_SECRET` — Session secret (stored as Replit secret)

## Workflow

- **Start application**: `python main.py` (console output)
