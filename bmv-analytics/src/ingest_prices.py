# src/ingest_prices.py
"""
Requisitos:
- yfinance
- pandas
- pymongo
- python-dotenv
"""
import os
import time
import pathlib
import yfinance as yf
import pandas as pd
from dotenv import load_dotenv
from src.db import upsert_many
from src.tickers import TICKERS

# Cargar variables
env_path = pathlib.Path(__file__).parent.parent / "config" / "env_vars.env"
load_dotenv(env_path)

START = os.getenv("START_DATE", "2019-01-01")
END = os.getenv("END_DATE")  # None -> hasta hoy

# Símbolos alternativos (dejar lista vacía si no sabes otros)
ALT_SYMBOLS = {
    "AMXB.MX": ["AMXL.MX", "AMX.MX"],
    # Puedes añadir más alternos si hace falta
}


def _normalize_ohlcv(df: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """
    Asegura columnas: ticker, date, open, high, low, close, adj_close, volume
    sin importar cómo lo entregue yfinance.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    # 1) mover índice fecha a columna y homogeneizar nombres
    df = df.reset_index()

    # 2) estandarizar nombres a minúsculas (después de reset_index)
    df.columns = [str(c).strip().lower() for c in df.columns]

    # 3) detectar columna de fecha
    date_col = None
    for cand in ("date", "datetime", "index"):
        if cand in df.columns:
            date_col = cand
            break
    if date_col is None:
        # no hay fecha -> no servible
        return pd.DataFrame()

    # 4) renombrar alias y asegurar presencia de adj_close
    rename_map = {
        "adj close": "adj_close",
        "adjclose": "adj_close",
    }
    df = df.rename(columns=rename_map)

    # 5) si falta adj_close, igualar a close
    if "adj_close" not in df.columns and "close" in df.columns:
        df["adj_close"] = df["close"]

    # 6) normalizar tipos
    df[date_col] = pd.to_datetime(
        df[date_col], errors="coerce").dt.tz_localize(None)

    # 7) quedarnos solo con columnas estándar si existen
    keep = ["open", "high", "low", "close", "adj_close", "volume"]
    present = [c for c in keep if c in df.columns]
    if not {"open", "high", "low", "close"}.issubset(set(present)):
        return pd.DataFrame()  # sin OHLC no sirve

    out = df[[date_col] + present].copy()
    out.insert(0, "ticker", ticker)
    out = out.rename(columns={date_col: "date"})
    out = out.dropna(subset=["date"])
    return out.sort_values("date")


def _try_download(ticker: str, start: str, end: str) -> pd.DataFrame:
    # Algunos entornos fallan menos si no pasas start/end y usas period
    try:
        df = yf.download(ticker, start=start or None, end=end or None,
                         auto_adjust=False, progress=False, threads=False)
        return _normalize_ohlcv(df, ticker)
    except Exception:
        return pd.DataFrame()


def _try_history(ticker: str, start: str, end: str) -> pd.DataFrame:
    try:
        tk = yf.Ticker(ticker)
        # Si falla con start/end, probar solo con period
        if start or end:
            df = tk.history(start=start or None, end=end or None,
                            interval="1d", auto_adjust=False)
            out = _normalize_ohlcv(df, ticker)
            if not out.empty:
                return out
        df = tk.history(period="10y", interval="1d", auto_adjust=False)
        return _normalize_ohlcv(df, ticker)
    except Exception:
        return pd.DataFrame()


def fetch_prices_resilient(ticker: str, max_retries: int = 3, sleep_s: float = 1.0) -> pd.DataFrame:
    candidates = [ticker] + ALT_SYMBOLS.get(ticker, [])
    for sym in candidates:
        last = None
        for i in range(max_retries):
            # 1) download()
            df = _try_download(sym, START, END)
            if not df.empty:
                # guarda con el ticker "oficial" de proyecto
                df["ticker"] = ticker
                return df
            # 2) Ticker().history()
            df = _try_history(sym, START, END)
            if not df.empty:
                df["ticker"] = ticker
                return df
            time.sleep(sleep_s * (i + 1))
            last = f"retry {i+1} for {sym}"
        # siguiente símbolo alternativo
    return pd.DataFrame()


def run(tickers: list[str]):
    for t in tickers:
        df = fetch_prices_resilient(t)
        if df.empty:
            print(f"[WARN] {t}: 0 rows (sin datos)")
            continue
        upsert_many("prices", df.to_dict("records"), ["ticker", "date"])
        print(f"[OK] {t}: {len(df)} rows")


if __name__ == "__main__":
    run(TICKERS)
