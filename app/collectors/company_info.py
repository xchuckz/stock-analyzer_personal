"""
StockSense AI — Company Information Collector
Fetches basic company profile from Yahoo Finance via yfinance.
"""

from __future__ import annotations

import yfinance as yf
from utils.logger import logger


def get_company_info(ticker: str) -> dict:
    """
    Returns a dictionary with company profile fields.
    All values default gracefully to 'N/A' or 0 on failure.
    """
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        price = (
            info.get("currentPrice")
            or info.get("regularMarketPrice")
            or info.get("previousClose")
            or 0
        )

        return {
            "ticker": ticker,
            "company_name": info.get("longName") or info.get("shortName") or ticker,
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "description": info.get("longBusinessSummary", "N/A"),
            "employees": info.get("fullTimeEmployees", "N/A"),
            "country": info.get("country", "N/A"),
            "city": info.get("city", "N/A"),
            "website": info.get("website", "N/A"),
            "market_cap": info.get("marketCap", 0),
            "current_price": float(price),
            "currency": info.get("currency", "USD"),
            "exchange": info.get("exchange", "N/A"),
            "logo_url": info.get("logo_url", ""),
        }

    except Exception as e:
        logger.error(f"[company_info] Error for {ticker}: {e}")
        return {
            "ticker": ticker,
            "company_name": ticker,
            "sector": "N/A",
            "industry": "N/A",
            "description": "N/A",
            "employees": "N/A",
            "country": "N/A",
            "city": "N/A",
            "website": "N/A",
            "market_cap": 0,
            "current_price": 0,
            "currency": "USD",
            "exchange": "N/A",
            "logo_url": "",
        }
