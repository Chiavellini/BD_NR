"""
Requisitos:
- pandas
- numpy
- scikit-learn
- statsmodels
- pymongo
"""
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, mean_absolute_error
from statsmodels.tsa.arima.model import ARIMA
from src.db import db
from src.features import load_prices_df, make_features


def fit_ols_close(ticker: str):
    df = make_features(load_prices_df(ticker))
    if df.empty:
        return {}
    X, y = df[["open", "high", "low", "volume"]], df["close"]
    n = int(len(df)*0.8)
    model = LinearRegression().fit(X[:n], y[:n])
    yhat = model.predict(X[n:])
    metrics = {"r2": r2_score(y[n:], yhat),
               "mae": mean_absolute_error(y[n:], yhat)}
    db["models"].update_one({"ticker": ticker, "model": "OLS"}, {
                            "$set": {"metrics": metrics}}, upsert=True)
    return metrics


def fit_arima_close_t1(ticker: str, order=(1, 1, 1)):
    df = make_features(load_prices_df(ticker))
    if df.empty:
        return {}
    y = df["close"]
    n = int(len(y)*0.8)
    model = ARIMA(y[:n], order=order).fit()
    forecast = model.forecast(steps=len(y[n:]))
    mae = mean_absolute_error(y[n:], forecast)
    db["models"].update_one({"ticker": ticker, "model": "ARIMA"}, {
                            "$set": {"mae": mae}}, upsert=True)
    return {"mae": mae}
