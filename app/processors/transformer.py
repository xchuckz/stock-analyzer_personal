"""
StockSense AI — Data Transformer
Converts cleaned raw data into structured dicts that the analysis
modules expect. Acts as an adapter between collectors and analysis.
"""

from __future__ import annotations

import pandas as pd
from app.processors.cleaner import clean_raw_data
from utils.logger import logger


def transform(raw_data: dict) -> dict:
    """
    Clean and reshape raw collector output.
    Returns a dict ready for the analysis engine.
    """
    try:
        cleaned = clean_raw_data(raw_data)
    except Exception as e:
        logger.error(f"[transformer] Cleaning failed: {e}")
        cleaned = raw_data

    return {
        "company_info":      cleaned.get("company_info", {}),
        "financials":        cleaned.get("financials", {}),
        "historical_prices": cleaned.get("historical_prices", pd.DataFrame()),
        "news":              cleaned.get("news", []),
        "market_data":       cleaned.get("market_data", {}),
    }
