"""
StockSense AI — Data Cleaner
Sanitises raw collector output: handles NaN/None, type coercion,
and ensures downstream analysis modules receive clean inputs.
"""

from __future__ import annotations

import pandas as pd
import numpy as np
from utils.logger import logger


def clean_float(value, default=None) -> float | None:
    """Safely coerce to float, returning default on failure."""
    if value is None:
        return default
    try:
        v = float(value)
        return None if (np.isnan(v) or np.isinf(v)) else v
    except (TypeError, ValueError):
        return default


def clean_info(info: dict) -> dict:
    """
    Walk the yfinance info dict, replacing NaN / Inf floats with None.
    This makes downstream code simpler — a None check is enough.
    """
    cleaned = {}
    for key, val in info.items():
        if isinstance(val, float) and (np.isnan(val) or np.isinf(val)):
            cleaned[key] = None
        else:
            cleaned[key] = val
    return cleaned


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Replace Inf with NaN, then forward-fill and back-fill missing values."""
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.ffill().bfill()
    return df


def clean_raw_data(raw: dict) -> dict:
    """
    Top-level cleaner called by the transformer.
    Cleans company_info, financials, and historical_prices in-place.
    """
    try:
        # Clean info dicts
        if "company_info" in raw:
            raw["company_info"] = clean_info(raw["company_info"])

        if "financials" in raw and isinstance(raw["financials"], dict):
            if "info" in raw["financials"]:
                raw["financials"]["info"] = clean_info(raw["financials"]["info"])

            for key in ["income_statement", "balance_sheet", "cash_flow"]:
                if key in raw["financials"]:
                    raw["financials"][key] = clean_dataframe(raw["financials"][key])

        if "market_data" in raw:
            raw["market_data"] = clean_info(raw["market_data"])

        # Clean historical prices
        if "historical_prices" in raw and raw["historical_prices"] is not None:
            raw["historical_prices"] = clean_dataframe(raw["historical_prices"])

    except Exception as e:
        logger.error(f"[cleaner] Error during data cleaning: {e}")

    return raw
