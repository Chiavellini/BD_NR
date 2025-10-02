"""
Requisitos:
- matplotlib
- pandas
"""
import matplotlib.pyplot as plt
import pandas as pd


def plot_close(df: pd.DataFrame, title="Precio de Cierre"):
    if df.empty:
        print("Sin datos para graficar.")
        return
    s = df.set_index("date")["close"]
    plt.figure(figsize=(10, 4))
    plt.plot(s, label="Close")
    plt.title(title)
    plt.xlabel("Fecha")
    plt.ylabel("MXN")
    plt.legend()
    plt.tight_layout()
    plt.show()


def plot_with_mas(df: pd.DataFrame, title="Cierre con MAs"):
    if df.empty:
        print("Sin datos para graficar.")
        return
    d = df.set_index("date")
    plt.figure(figsize=(10, 4))
    plt.plot(d["close"], label="Close")
    if "ma_10" in d.columns:
        plt.plot(d["ma_10"], label="MA10")
    if "ma_50" in d.columns:
        plt.plot(d["ma_50"], label="MA50")
    plt.legend()
    plt.title(title)
    plt.tight_layout()
    plt.show()
