"""
Requisitos:
- yfinance
- pandas
- pymongo
"""
import pandas as pd
import yfinance as yf
from src.db import upsert_many
from src.tickers import TICKERS


def _df_to_docs(df, ticker, statement, period):
    if df is None or df.empty:
        return []
    docs = []
    for col in df.columns:
        values = df[col].fillna(0).to_dict()
        docs.append({
            "ticker": ticker,
            "statement": statement,         # income|balance|cashflow
            "period": period,               # annual|quarterly
            "as_of": str(pd.to_datetime(col).date()),
            "data": {str(k): float(v) if pd.notna(v) else None for k, v in values.items()}
        })
    return docs


def run(tickers):
    for t in tickers:
        tk = yf.Ticker(t)
        pairs = [
            ("income",  tk.financials,             "annual"),
            ("balance", tk.balance_sheet,          "annual"),
            ("cashflow", tk.cashflow,               "annual"),
            ("income",  tk.quarterly_financials,   "quarterly"),
            ("balance", tk.quarterly_balance_sheet, "quarterly"),
            ("cashflow", tk.quarterly_cashflow,     "quarterly"),
        ]
        total = 0
        for st, df, period in pairs:
            docs = _df_to_docs(df, t, st, period)
            upsert_many("financials", docs, [
                        "ticker", "statement", "period", "as_of"])
            total += len(docs)
        print(f"[OK] fundamentals {t}: {total} docs")


if __name__ == "__main__":
    run(TICKERS)
