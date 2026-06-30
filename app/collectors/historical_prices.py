"""
StockSense AI — Historical Price Collector
Fetches OHLCV data for technical analysis.
"""

from __future__ import annotations

import pandas as pd
import yfinance as yf

from config.settings import HISTORICAL_PERIOD, HISTORICAL_INTERVAL
from utils.logger import logger


def get_historical_prices(
    ticker: str,
    period: str = HISTORICAL_PERIOD,
    interval: str = HISTORICAL_INTERVAL,
) -> pd.DataFrame:
    """
    Returns a DataFrame with columns: Open, High, Low, Close, Volume, Dividends, Stock Splits.
    Returns an empty DataFrame on failure.
    """
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period, interval=interval, auto_adjust=True)

        if hist.empty:
            logger.warning(f"[historical_prices] No price data returned for {ticker}")
            return pd.DataFrame()

        logger.info(f"[historical_prices] Fetched {len(hist)} rows for {ticker}")
        return hist

    except Exception as e:
        logger.error(f"[historical_prices] Error for {ticker}: {e}")
        return pd.DataFrame()
