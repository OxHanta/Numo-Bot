# Numo Bot — Telegram Market Intelligence & Alert Bot

Numo is a Telegram bot providing market intelligence, sentiment analysis, technical indicators, and price updates for Crypto and Nigeria Stock Exchange (NGX) assets.

## Features

- **Live Asset Prices**: Instant price checks for top crypto assets (BTC, ETH, BNB, SOL, ADA, XRP) and NGX stocks (DANGCEM, GTCO, ZENITHBANK, MTNN, AIRTELAFRI).
- **Market News & Sentiment Analysis**: Real-time RSS market news enriched with NLP sentiment scoring (TextBlob + keyword analysis).
- **Technical Analysis (`/ta`)**: Indicators including RSI, MACD, Bollinger Bands, and Moving Averages.
- **ML Price Trend Prediction (`/predict`)**: Trend forecasting using scikit-learn models.
- **Portfolio Tracker**: Track holdings, real-time P/L, and receive automated 3-day performance updates.
- **Customizable Alerts**: User configurable notification preferences for crypto, stocks, sentiment, and watchlist opportunities.
- **Admin Tools**: Knowledge base updates, broadcast messages, and usage statistics.

## Tech Stack

- **Language**: Python 3.11
- **Framework**: `python-telegram-bot` 20.7
- **Web Server**: Flask (for health checks on dynamic `$PORT`)
- **Data & Sentiment**: `yfinance`, `feedparser`, `textblob`, `scikit-learn`, `pandas`, `numpy`
- **Scheduler**: `apscheduler`

---

## Deploying on Railway

1. **Fork or Push** this repository to your GitHub account.
2. Log into [Railway.app](https://railway.app) and create a **New Project**.
3. Select **Deploy from GitHub repo** and select your `Numo-Bot` repository.
4. Railway will automatically detect the `Dockerfile` and `railway.json`.
5. Under project **Variables**, add the required environment variables:
   - `TELEGRAM_BOT_TOKEN` (required): Your Telegram bot token obtained from [@BotFather](https://t.me/BotFather).
   - `SESSION_SECRET` (optional): Secret key string (defaults to `dev-secret-key`).
6. Railway will bind the `$PORT` variable automatically and monitor the `/health` endpoint for container health checks.
7. Click **Deploy**. Your bot will start polling and responding on Telegram immediately.

---

## Local Development Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/OxHanta/Numo-Bot.git
   cd Numo-Bot
   ```

2. **Set up virtual environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables**:
   Set `TELEGRAM_BOT_TOKEN`:
   ```bash
   export TELEGRAM_BOT_TOKEN="your_telegram_bot_token_here"
   ```

5. **Run the bot**:
   ```bash
   python main.py
   ```

---

## File Structure

```
main.py               — Entry point
Dockerfile            — Production container definition
railway.json          — Railway configuration & healthcheck settings
Procfile              — Process configuration
bot/
  app.py              — Telegram Application setup, handlers, and Flask health endpoint
  config.py           — Configuration variables and constants
  callbacks.py        — Inline button callback router
  scheduler.py        — Scheduled jobs (market updates & portfolio pings)
  handlers/           — Bot command and conversation handlers
  models/             — NLP sentiment analysis and ML trend prediction models
  utils/              — Market data fetching, storage, and technical analysis helpers
  data/               — Storage JSON files
```
