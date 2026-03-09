import numpy as np
import pandas as pd

try:
    from sklearn.linear_model import LinearRegression
    from sklearn.preprocessing import MinMaxScaler
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False


def prepare_features(prices: list) -> tuple:
    if len(prices) < 10:
        return None, None

    df = pd.DataFrame({"price": prices})
    df["ma5"] = df["price"].rolling(5).mean()
    df["ma10"] = df["price"].rolling(10).mean()
    df["pct_change"] = df["price"].pct_change()
    df["volatility"] = df["price"].rolling(5).std()
    df = df.dropna()

    if len(df) < 3:
        return None, None

    X = df[["ma5", "ma10", "pct_change", "volatility"]].values
    y = df["price"].values

    return X, y


def predict_trend(prices: list) -> dict:
    if not SKLEARN_AVAILABLE:
        return {"error": "ML libraries not available", "trend": "UNKNOWN"}

    if len(prices) < 15:
        return {"error": "Not enough data (need 15+ data points)", "trend": "UNKNOWN"}

    X, y = prepare_features(prices)
    if X is None:
        return {"error": "Could not prepare features", "trend": "UNKNOWN"}

    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X)

    model = LinearRegression()
    model.fit(X_scaled[:-1], y[1:])

    last_features = X_scaled[-1].reshape(1, -1)
    predicted_price = model.predict(last_features)[0]
    current_price = prices[-1]

    pct_change = ((predicted_price - current_price) / current_price) * 100

    if pct_change > 1.0:
        trend = "UPWARD"
        emoji = "📈"
    elif pct_change < -1.0:
        trend = "DOWNWARD"
        emoji = "📉"
    else:
        trend = "SIDEWAYS"
        emoji = "➡️"

    r_sq = model.score(X_scaled[:-1], y[1:])

    return {
        "trend": trend,
        "emoji": emoji,
        "current_price": round(current_price, 4),
        "predicted_price": round(predicted_price, 4),
        "pct_change": round(pct_change, 2),
        "confidence": round(max(0, r_sq) * 100, 1),
    }
