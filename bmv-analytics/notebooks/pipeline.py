from src.viz_financials import plot_quarterly_revenue_with_mean, plot_revenue_vs_marketcap
from src.viz import plot_close, plot_with_mas
from src.models import fit_ols_close, fit_arima_close_t1
from src.features import load_prices_df, make_features, financial_means
from src.tickers import TICKERS
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


ticker = "WALMEX.MX"
df = load_prices_df(ticker)
feat = make_features(df)

plot_close(df, f"{ticker} - Close")
plot_with_mas(feat, f"{ticker} - Close + MAs")

print("OLS:",   fit_ols_close(ticker))
print("ARIMA:", fit_arima_close_t1(ticker))
print("Financial means:", financial_means(ticker))


# 1) Ingresos trimestrales + promedio (para la empresa que ya usaste arriba en el pipeline)
plot_quarterly_revenue_with_mean(ticker)

# 2) Relación Ingresos vs Market Cap (todas tus emisoras)
# o "avg4" para promedio últimos 4 quarters
plot_revenue_vs_marketcap(TICKERS, mode="latest")
