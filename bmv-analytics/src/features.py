"""
Requisitos:
- pandas
- pymongo
"""
import pandas as pd
from src.db import db


def load_prices_df(ticker: str) -> pd.DataFrame:
    cur = db["prices"].find({"ticker": ticker}, {"_id": 0})
    df = pd.DataFrame(list(cur)).sort_values("date")
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"])
    return df


def make_features(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df = df.copy()
    df["ret"] = df["close"].pct_change()
    df["ma_10"] = df["close"].rolling(10).mean()
    df["ma_50"] = df["close"].rolling(50).mean()
    df["close_t1"] = df["close"].shift(-1)
    return df.dropna().reset_index(drop=True)


def financial_means(ticker: str, statement="income", period="annual") -> dict:
    cur = db["financials"].find(
        {"ticker": ticker, "statement": statement, "period": period},
        {"_id": 0, "data": 1}
    )
    rows = [d["data"] for d in cur]
    if not rows:
        return {}
    return pd.DataFrame(rows).mean(numeric_only=True).to_dict()
