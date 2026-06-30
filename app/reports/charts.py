"""
StockSense AI — Chart Generator
Produces matplotlib PNG charts embedded in Excel and PDF reports.
Charts generated: price history, RSI, MACD, volume.
"""

from __future__ import annotations

import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")   # Non-interactive backend — no display required
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import pandas as pd
import numpy as np

from utils.logger import logger

# ── Style ──────────────────────────────────────────────────────────────────────
plt.rcParams.update({
    "figure.facecolor":  "#1a1a2e",
    "axes.facecolor":    "#16213e",
    "axes.edgecolor":    "#0f3460",
    "axes.labelcolor":   "#e0e0e0",
    "xtick.color":       "#a0a0a0",
    "ytick.color":       "#a0a0a0",
    "text.color":        "#e0e0e0",
    "grid.color":        "#0f3460",
    "grid.linestyle":    "--",
    "grid.alpha":        0.5,
    "lines.linewidth":   1.5,
    "font.family":       "DejaVu Sans",
    "font.size":         9,
})

ACCENT   = "#e94560"
PRIMARY  = "#0f3460"
GREEN    = "#06d6a0"
YELLOW   = "#ffd166"
BLUE     = "#118ab2"


def generate_all_charts(
    prices: pd.DataFrame,
    ticker: str,
    technical: dict,
    output_dir: Path,
) -> dict[str, Path]:
    """
    Generate all charts and save to output_dir.
    Returns a dict mapping chart name → Path.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    charts: dict[str, Path] = {}

    if prices is None or prices.empty or len(prices) < 30:
        logger.warning("[charts] Insufficient price data for chart generation")
        return charts

    try:
        charts["price_history"] = _price_chart(prices, ticker, technical, output_dir)
    except Exception as e:
        logger.error(f"[charts] Price chart error: {e}")

    try:
        charts["rsi_macd"] = _rsi_macd_chart(prices, ticker, output_dir)
    except Exception as e:
        logger.error(f"[charts] RSI/MACD chart error: {e}")

    try:
        charts["volume"] = _volume_chart(prices, ticker, output_dir)
    except Exception as e:
        logger.error(f"[charts] Volume chart error: {e}")

    return charts


# ── Individual Chart Functions ─────────────────────────────────────────────────

def _price_chart(
    prices: pd.DataFrame,
    ticker: str,
    technical: dict,
    output_dir: Path,
) -> Path:
    """Candlestick-style price chart with SMA overlays."""
    fig, ax = plt.subplots(figsize=(12, 5))
    fig.patch.set_facecolor("#1a1a2e")

    # Use last 1 year (~252 days)
    df = prices.tail(252).copy()
    dates = df.index

    # Price line
    ax.plot(dates, df["Close"], color=ACCENT, linewidth=1.8, label="Close Price", zorder=3)

    # Fill under price
    ax.fill_between(dates, df["Close"], alpha=0.15, color=ACCENT)

    # SMA overlays
    sma50  = technical.get("sma_50")
    sma200 = technical.get("sma_200")

    try:
        import ta
        sma50_series  = ta.trend.sma_indicator(df["Close"], window=50)
        sma200_series = ta.trend.sma_indicator(df["Close"], window=200)
        ax.plot(dates, sma50_series,  color=YELLOW, linewidth=1.2, linestyle="--",
                label="50-Day SMA", alpha=0.8)
        ax.plot(dates, sma200_series, color=BLUE,   linewidth=1.2, linestyle="-.",
                label="200-Day SMA", alpha=0.8)
    except Exception:
        pass  # Skip SMAs if ta unavailable

    ax.set_title(f"{ticker} — Price History (1 Year)", fontsize=13, fontweight="bold",
                 color="#e0e0e0", pad=12)
    ax.set_ylabel("Price", color="#a0a0a0")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.xticks(rotation=30)
    ax.legend(facecolor="#0f3460", edgecolor="#0f3460", labelcolor="#e0e0e0", fontsize=8)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()

    path = output_dir / f"{ticker}_price_history.png"
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def _rsi_macd_chart(prices: pd.DataFrame, ticker: str, output_dir: Path) -> Path:
    """Two-panel RSI + MACD chart."""
    try:
        import ta as ta_lib
    except ImportError:
        raise RuntimeError("ta library required for RSI/MACD chart")

    df    = prices.tail(252).copy()
    close = df["Close"]
    dates = df.index

    rsi       = ta_lib.momentum.rsi(close, window=14)
    macd_obj  = ta_lib.trend.MACD(close)
    macd_line = macd_obj.macd()
    sig_line  = macd_obj.macd_signal()
    hist      = macd_obj.macd_diff()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    fig.patch.set_facecolor("#1a1a2e")

    # ── RSI ──
    ax1.plot(dates, rsi, color=BLUE, linewidth=1.5, label="RSI(14)")
    ax1.axhline(70, color=ACCENT, linestyle="--", linewidth=0.9, alpha=0.7, label="Overbought (70)")
    ax1.axhline(30, color=GREEN,  linestyle="--", linewidth=0.9, alpha=0.7, label="Oversold (30)")
    ax1.axhline(50, color="#555", linestyle=":",  linewidth=0.7, alpha=0.5)
    ax1.fill_between(dates, rsi, 70, where=(rsi >= 70), alpha=0.15, color=ACCENT)
    ax1.fill_between(dates, rsi, 30, where=(rsi <= 30), alpha=0.15, color=GREEN)
    ax1.set_ylabel("RSI", color="#a0a0a0")
    ax1.set_ylim(0, 100)
    ax1.set_title(f"{ticker} — RSI & MACD", fontsize=12, fontweight="bold",
                  color="#e0e0e0", pad=10)
    ax1.legend(facecolor="#0f3460", edgecolor="#0f3460", labelcolor="#e0e0e0", fontsize=7)
    ax1.grid(True, alpha=0.3)

    # ── MACD ──
    ax2.plot(dates, macd_line, color=BLUE,  linewidth=1.3, label="MACD")
    ax2.plot(dates, sig_line,  color=YELLOW, linewidth=1.1, linestyle="--", label="Signal")
    colors = [GREEN if h >= 0 else ACCENT for h in hist]
    ax2.bar(dates, hist, color=colors, alpha=0.6, width=1, label="Histogram")
    ax2.axhline(0, color="#555", linewidth=0.8, alpha=0.6)
    ax2.set_ylabel("MACD", color="#a0a0a0")
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.xticks(rotation=30)
    ax2.legend(facecolor="#0f3460", edgecolor="#0f3460", labelcolor="#e0e0e0", fontsize=7)
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    path = output_dir / f"{ticker}_rsi_macd.png"
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def _volume_chart(prices: pd.DataFrame, ticker: str, output_dir: Path) -> Path:
    """Volume bar chart with 20-day average overlay."""
    df    = prices.tail(180).copy()
    dates = df.index
    vol   = df["Volume"]
    close = df["Close"]

    avg_vol = vol.rolling(20).mean()

    # Color bars green/red based on price direction
    price_change = close.diff()
    colors = [GREEN if pc >= 0 else ACCENT for pc in price_change]

    fig, ax = plt.subplots(figsize=(12, 4))
    fig.patch.set_facecolor("#1a1a2e")

    ax.bar(dates, vol, color=colors, alpha=0.7, width=1)
    ax.plot(dates, avg_vol, color=YELLOW, linewidth=1.5, label="20-Day Avg Volume")
    ax.set_title(f"{ticker} — Volume (6 Months)", fontsize=12, fontweight="bold",
                 color="#e0e0e0", pad=10)
    ax.set_ylabel("Volume", color="#a0a0a0")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1))
    plt.xticks(rotation=30)
    ax.legend(facecolor="#0f3460", edgecolor="#0f3460", labelcolor="#e0e0e0", fontsize=8)
    ax.grid(True, alpha=0.3, axis="y")

    # Format y-axis with M/B suffix
    ax.yaxis.set_major_formatter(
        plt.FuncFormatter(lambda x, _: f"{x/1e6:.0f}M" if x < 1e9 else f"{x/1e9:.1f}B")
    )

    plt.tight_layout()
    path = output_dir / f"{ticker}_volume.png"
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def generate_health_gauge(score: int, output_dir: Path, ticker: str) -> Path:
    """Semi-circular gauge chart for the health score."""
    fig, ax = plt.subplots(figsize=(6, 3.5), subplot_kw={"aspect": "equal"})
    fig.patch.set_facecolor("#1a1a2e")
    ax.set_facecolor("#1a1a2e")

    # Score arc colours
    if score >= 80:   bar_color = GREEN
    elif score >= 65: bar_color = "#7ecb20"
    elif score >= 50: bar_color = YELLOW
    elif score >= 35: bar_color = "orange"
    else:             bar_color = ACCENT

    # Background arc
    bg_theta   = np.linspace(np.pi, 0, 100)
    ax.fill_between(np.cos(bg_theta), np.sin(bg_theta) * 0,
                    np.sin(bg_theta), alpha=0.15, color="#444")

    # Score arc (0-100 mapped to π→0 radians)
    end_angle  = np.pi - (score / 100) * np.pi
    score_theta = np.linspace(np.pi, end_angle, 100)
    ax.fill_between(
        np.cos(score_theta) * 0.6, np.sin(score_theta) * 0.6,
        np.cos(score_theta), np.sin(score_theta),
        color=bar_color, alpha=0.85,
    )

    # Score text
    ax.text(0, 0.1, str(score), ha="center", va="center",
            fontsize=36, fontweight="bold", color=bar_color)
    ax.text(0, -0.25, "/ 100", ha="center", va="center",
            fontsize=14, color="#a0a0a0")

    ax.set_xlim(-1.2, 1.2)
    ax.set_ylim(-0.5, 1.2)
    ax.axis("off")
    ax.set_title("Overall Health Score", fontsize=11, color="#e0e0e0", pad=5)

    plt.tight_layout()
    path = output_dir / f"{ticker}_health_gauge.png"
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return path
