"""
StockSense AI — Technical Analysis Engine
Computes indicators using the `ta` library (replacement for pandas-ta).
All indicators use the standard 'ta' API.
"""

from __future__ import annotations

import pandas as pd
import numpy as np

try:
    import ta
    TA_AVAILABLE = True
except ImportError:
    TA_AVAILABLE = False

from app.analysis.constants import (
    RSI_OVERSOLD, RSI_OVERBOUGHT, RSI_NEUTRAL_LOW, RSI_NEUTRAL_HIGH,
    ADX_STRONG_TREND,
)
from utils.logger import logger


class TechnicalAnalyzer:
    def __init__(self, historical_prices: pd.DataFrame):
        self.prices = historical_prices if historical_prices is not None else pd.DataFrame()

    # ── Public ─────────────────────────────────────────────────────────────────

    def analyze(self) -> dict:
        if not TA_AVAILABLE:
            logger.error("[technical] 'ta' library not installed. Run: pip install ta")
            return {"error": "ta library not available"}

        if self.prices.empty or len(self.prices) < 30:
            logger.warning("[technical] Insufficient price data")
            return {"error": "Insufficient price data (need ≥30 days)"}

        close  = self.prices["Close"]
        high   = self.prices["High"]
        low    = self.prices["Low"]
        volume = self.prices["Volume"]

        result = {}

        # ── Moving Averages ────────────────────────────────────────────────────
        result["sma_20"]  = self._last(ta.trend.sma_indicator(close, window=20))
        result["sma_50"]  = self._last(ta.trend.sma_indicator(close, window=50))
        result["sma_200"] = self._last(ta.trend.sma_indicator(close, window=200))
        result["ema_12"]  = self._last(ta.trend.ema_indicator(close, window=12))
        result["ema_26"]  = self._last(ta.trend.ema_indicator(close, window=26))

        # ── RSI ────────────────────────────────────────────────────────────────
        result["rsi"] = self._last(ta.momentum.rsi(close, window=14))

        # ── MACD ───────────────────────────────────────────────────────────────
        macd_obj = ta.trend.MACD(close, window_slow=26, window_fast=12, window_sign=9)
        result["macd"]           = self._last(macd_obj.macd())
        result["macd_signal"]    = self._last(macd_obj.macd_signal())
        result["macd_histogram"] = self._last(macd_obj.macd_diff())

        # ── Bollinger Bands ────────────────────────────────────────────────────
        bb_obj = ta.volatility.BollingerBands(close, window=20, window_dev=2)
        result["bb_upper"]  = self._last(bb_obj.bollinger_hband())
        result["bb_middle"] = self._last(bb_obj.bollinger_mavg())
        result["bb_lower"]  = self._last(bb_obj.bollinger_lband())
        result["bb_pct_b"]  = self._last(bb_obj.bollinger_pband())  # %B position

        # ── ATR ────────────────────────────────────────────────────────────────
        result["atr"] = self._last(
            ta.volatility.average_true_range(high, low, close, window=14)
        )

        # ── ADX ────────────────────────────────────────────────────────────────
        result["adx"] = self._last(ta.trend.adx(high, low, close, window=14))

        # ── Support & Resistance (52-week range) ───────────────────────────────
        lookback = min(252, len(self.prices))
        result["support"]    = round(float(low.tail(lookback).min()), 4)
        result["resistance"] = round(float(high.tail(lookback).max()), 4)

        # ── Volume Analysis ────────────────────────────────────────────────────
        avg_vol_20 = volume.tail(20).mean()
        avg_vol_50 = volume.tail(50).mean()
        result["volume_trend"]   = "Increasing" if avg_vol_20 > avg_vol_50 else "Decreasing"
        result["current_volume"] = int(volume.iloc[-1])
        result["avg_volume_20"]  = int(avg_vol_20)

        # ── Current Price ──────────────────────────────────────────────────────
        result["current_price"] = round(float(close.iloc[-1]), 4)

        # ── Derived Signals ────────────────────────────────────────────────────
        result["trend"]          = self._determine_trend(result)
        result["rsi_signal"]     = self._rsi_signal(result.get("rsi"))
        result["macd_signal_str"] = self._macd_signal_str(result)
        result["price_vs_sma50"] = self._price_vs_sma(result, "sma_50")
        result["price_vs_sma200"] = self._price_vs_sma(result, "sma_200")

        return result

    # ── Derived Signal Helpers ─────────────────────────────────────────────────

    def _determine_trend(self, r: dict) -> str:
        price  = r.get("current_price")
        sma50  = r.get("sma_50")
        sma200 = r.get("sma_200")

        if price and sma50 and sma200:
            if price > sma50 > sma200:
                return "Bullish"
            if price < sma50 < sma200:
                return "Bearish"
            if price > sma50:
                return "Moderately Bullish"
            if price < sma50:
                return "Moderately Bearish"
        if price and sma50:
            return "Moderately Bullish" if price > sma50 else "Moderately Bearish"
        return "Neutral"

    def _rsi_signal(self, rsi) -> str:
        if rsi is None:
            return "N/A"
        if rsi < RSI_OVERSOLD:
            return "Oversold"
        if rsi > RSI_OVERBOUGHT:
            return "Overbought"
        if rsi >= RSI_NEUTRAL_HIGH:
            return "Bullish"
        if rsi <= RSI_NEUTRAL_LOW:
            return "Bearish"
        return "Neutral"

    def _macd_signal_str(self, r: dict) -> str:
        macd   = r.get("macd")
        signal = r.get("macd_signal")
        hist   = r.get("macd_histogram")
        if macd is None or signal is None:
            return "N/A"
        if macd > signal:
            return "Bullish" if (hist and hist > 0) else "Moderately Bullish"
        return "Bearish" if (hist and hist < 0) else "Moderately Bearish"

    def _price_vs_sma(self, r: dict, sma_key: str) -> str:
        price = r.get("current_price")
        sma   = r.get(sma_key)
        if price is None or sma is None:
            return "N/A"
        diff_pct = ((price - sma) / sma) * 100
        if diff_pct > 5:
            return f"Above ({diff_pct:+.1f}%)"
        if diff_pct < -5:
            return f"Below ({diff_pct:+.1f}%)"
        return f"Near ({diff_pct:+.1f}%)"

    # ── Utility ────────────────────────────────────────────────────────────────

    def _last(self, series: pd.Series) -> float | None:
        try:
            val = series.iloc[-1]
            if pd.isna(val):
                return None
            return round(float(val), 4)
        except Exception:
            return None
