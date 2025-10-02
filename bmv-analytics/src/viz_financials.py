"""
Requisitos:
- pandas
- matplotlib
- yfinance
- pymongo
- python-dotenv (ya lo usas en db.py)
"""
from src.db import db
import sys
import pathlib
import pandas as pd
import matplotlib.pyplot as plt
import yfinance as yf

# permitir ejecutar este archivo suelto
ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


# --- Helpers de datos --- #

def _fetch_quarterly_income_docs(ticker: str) -> pd.DataFrame:
    """
    Lee de Mongo los estados 'income' trimestrales para el ticker.
    Retorna DataFrame con columnas: ['as_of', 'Total Revenue', ...]
    """
    cur = db["financials"].find(
        {"ticker": ticker, "statement": "income", "period": "quarterly"},
        {"_id": 0, "as_of": 1, "data": 1}
    )
    rows = list(cur)
    if not rows:
        return pd.DataFrame()

    # Expandir data en columnas
    df = pd.DataFrame(rows)
    data_df = pd.json_normalize(df["data"])
    data_df.columns = [str(c) for c in data_df.columns]  # asegurar str
    out = pd.concat([pd.to_datetime(df["as_of"]), data_df], axis=1)
    out = out.rename(columns={0: "as_of"})
    out = out.sort_values("as_of")
    return out


def _choose_revenue_column(cols: list[str]) -> str | None:
    """
    yfinance puede nombrar ingresos como 'Total Revenue', 'TotalRevenue', o similar.
    Detecta la mejor columna candidata.
    """
    candidates = [
        "Total Revenue", "TotalRevenue", "total_revenue", "Revenue", "Total Sales", "Sales"
    ]
    # prefer exact names first
    for c in candidates:
        if c in cols:
            return c
    # fallback: busca alguna columna que contenga 'revenue' o 'ventas'
    lowers = {c.lower(): c for c in cols}
    for key, orig in lowers.items():
        if "revenue" in key or "ventas" in key:
            return orig
    return None


def quarterly_revenue_series(ticker: str) -> pd.DataFrame:
    """
    Devuelve DataFrame con columnas: ['as_of', 'revenue'] (MXN si así lo reporta Yahoo).
    """
    df = _fetch_quarterly_income_docs(ticker)
    if df.empty:
        return df

    rev_col = _choose_revenue_column(df.columns.tolist())
    if not rev_col or rev_col not in df.columns:
        return pd.DataFrame(columns=["as_of", "revenue"])

    out = df[["as_of", rev_col]].copy()
    out = out.rename(columns={rev_col: "revenue"})
    # numérico
    out["revenue"] = pd.to_numeric(out["revenue"], errors="coerce")
    out = out.dropna(subset=["revenue"])
    return out


def fetch_market_caps(tickers: list[str]) -> dict[str, float | None]:
    """
    Obtiene market cap actual de yfinance (fast_info > info).
    Devuelve dict {ticker: market_cap (float o None)}.
    """
    caps = {}
    for t in tickers:
        try:
            tk = yf.Ticker(t)
            cap = None
            # fast_info es más rápido si está disponible
            fi = getattr(tk, "fast_info", None)
            if fi and hasattr(fi, "market_cap"):
                cap = fi.market_cap
            if cap is None:
                info = tk.info or {}
                cap = info.get("marketCap")
            caps[t] = float(cap) if cap is not None else None
        except Exception:
            caps[t] = None
    return caps


# --- Gráficas --- #

def plot_quarterly_revenue_with_mean(ticker: str, title_prefix: str = "") -> None:
    """
    Grafica ingresos trimestrales (línea) y el promedio (línea horizontal).
    """
    ser = quarterly_revenue_series(ticker)
    if ser.empty:
        print(f"[WARN] Sin ingresos trimestrales para {ticker}")
        return

    avg = ser["revenue"].mean()
    plt.figure(figsize=(10, 4))
    plt.plot(ser["as_of"], ser["revenue"], marker="o")
    plt.axhline(avg, linestyle="--")
    ttl = f"{title_prefix}{ticker} - Ingresos trimestrales + promedio"
    plt.title(ttl)
    plt.xlabel("Fecha (quarter)")
    plt.ylabel("Ingresos (unidades reportadas)")
    plt.tight_layout()
    plt.show()


def plot_revenue_vs_marketcap(tickers: list[str], mode: str = "latest", label_points: bool = True) -> None:
    """
    Relación entre Ingresos y Capitalización:
    - x = revenue trimestral (último 'latest') o promedio de los últimos 4 quarters ('avg4')
    - y = market cap actual
    """
    # prepara ingresos por ticker
    xs, ys, labs = [], [], []
    caps = fetch_market_caps(tickers)

    for t in tickers:
        ser = quarterly_revenue_series(t)
        if ser.empty:
            continue

        if mode == "avg4":
            val = ser["revenue"].tail(4).mean()
        else:  # latest
            val = ser["revenue"].iloc[-1]

        cap = caps.get(t)
        if pd.notna(val) and cap is not None:
            xs.append(val)
            ys.append(cap)
            labs.append(t)

    if not xs:
        print(
            "[WARN] No hay datos suficientes para la dispersión (revenue + market cap).")
        return

    plt.figure(figsize=(8, 6))
    plt.scatter(xs, ys)
    if label_points:
        for x, y, lab in zip(xs, ys, labs):
            plt.annotate(lab, (x, y), xytext=(5, 3),
                         textcoords="offset points", fontsize=8)
    plt.xlabel(
        f"Ingresos trimestrales ({'promedio 4Q' if mode=='avg4' else 'último Q'})")
    plt.ylabel("Capitalización de mercado (MXN o USD según fuente)")
    plt.title("Relación: Ingresos trimestrales vs Capitalización de mercado")
    plt.tight_layout()
    plt.show()
