"""
StockSense AI — Financial Statements Collector
Fetches income statement, balance sheet, and cash flow via yfinance.
"""

from __future__ import annotations

import pandas as pd
import yfinance as yf
from utils.logger import logger


def get_financials(ticker: str) -> dict:
    """
    Returns raw financial statement DataFrames plus the info dict.
    Empty DataFrames are returned on failure so downstream code never
    needs to None-check DataFrames.
    """
    result = {
        "income_statement": pd.DataFrame(),
        "balance_sheet": pd.DataFrame(),
        "cash_flow": pd.DataFrame(),
        "info": {},
    }

    try:
        stock = yf.Ticker(ticker)
        result["info"] = stock.info or {}

        try:
            result["income_statement"] = stock.financials
        except Exception as e:
            logger.warning(f"[financials] Income statement unavailable for {ticker}: {e}")

        try:
            result["balance_sheet"] = stock.balance_sheet
        except Exception as e:
            logger.warning(f"[financials] Balance sheet unavailable for {ticker}: {e}")

        try:
            result["cash_flow"] = stock.cashflow
        except Exception as e:
            logger.warning(f"[financials] Cash flow unavailable for {ticker}: {e}")

    except Exception as e:
        logger.error(f"[financials] Fatal error for {ticker}: {e}")

    return result
