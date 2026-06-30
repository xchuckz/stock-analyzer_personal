"""
StockSense AI — Market Data Collector
Fetches dividends, institutional holders, earnings dates, and key market stats.
"""

from __future__ import annotations

import yfinance as yf
from utils.logger import logger


def get_market_data(ticker: str) -> dict:
    """
    Returns a flat dict of market metadata. All values default gracefully.
    """
    result = {
        "dividend_yield": 0.0,
        "dividend_rate": 0.0,
        "ex_dividend_date": "N/A",
        "payout_ratio": None,
        "beta": None,
        "week_52_high": None,
        "week_52_low": None,
        "avg_volume": None,
        "avg_volume_10d": None,
        "shares_outstanding": None,
        "float_shares": None,
        "short_ratio": None,
        "forward_eps": None,
        "trailing_eps": None,
        "book_value": None,
        "enterprise_value": None,
        "ebitda": None,
        "free_cashflow": None,
        "operating_cashflow": None,
        "total_revenue": None,
        "gross_profit": None,
    }

    try:
        stock = yf.Ticker(ticker)
        info = stock.info or {}

        div_yield = info.get("dividendYield") or 0
        result.update({
            "dividend_yield":      round(float(div_yield) * 100, 2),
            "dividend_rate":       info.get("dividendRate") or 0,
            "ex_dividend_date":    str(info.get("exDividendDate", "N/A")),
            "payout_ratio":        info.get("payoutRatio"),
            "beta":                info.get("beta"),
            "week_52_high":        info.get("fiftyTwoWeekHigh"),
            "week_52_low":         info.get("fiftyTwoWeekLow"),
            "avg_volume":          info.get("averageVolume"),
            "avg_volume_10d":      info.get("averageVolume10days"),
            "shares_outstanding":  info.get("sharesOutstanding"),
            "float_shares":        info.get("floatShares"),
            "short_ratio":         info.get("shortRatio"),
            "forward_eps":         info.get("forwardEps"),
            "trailing_eps":        info.get("trailingEps"),
            "book_value":          info.get("bookValue"),
            "enterprise_value":    info.get("enterpriseValue"),
            "ebitda":              info.get("ebitda"),
            "free_cashflow":       info.get("freeCashflow"),
            "operating_cashflow":  info.get("operatingCashflow"),
            "total_revenue":       info.get("totalRevenue"),
            "gross_profit":        info.get("grossProfits"),
        })

        logger.info(f"[market_data] Collected for {ticker}")

    except Exception as e:
        logger.error(f"[market_data] Error for {ticker}: {e}")

    return result
