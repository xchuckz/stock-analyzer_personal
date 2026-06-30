"""
StockSense AI — Growth Analysis Engine
Calculates YoY and 3-year CAGR for revenue, earnings, and free cash flow.
"""

from __future__ import annotations

import pandas as pd
import numpy as np

from app.analysis.constants import (
    REVENUE_GROWTH_EXCELLENT, REVENUE_GROWTH_GOOD, REVENUE_GROWTH_FAIR,
    EARNINGS_GROWTH_EXCELLENT, EARNINGS_GROWTH_GOOD,
)
from utils.logger import logger


class GrowthAnalyzer:
    def __init__(self, financials: dict, info: dict, market_data: dict):
        self.info     = info or {}
        self.income   = financials.get("income_statement", pd.DataFrame())
        self.cashflow = financials.get("cash_flow", pd.DataFrame())
        self.market   = market_data or {}

    # ── Public ─────────────────────────────────────────────────────────────────

    def analyze(self) -> dict:
        rev_yoy    = self._revenue_growth_yoy()
        rev_3y     = self._revenue_cagr_3y()
        earn_yoy   = self._earnings_growth_yoy()
        fcf_yoy    = self._fcf_growth_yoy()

        return {
            "revenue_growth_yoy":   rev_yoy,
            "revenue_cagr_3y":      rev_3y,
            "earnings_growth_yoy":  earn_yoy,
            "fcf_growth_yoy":       fcf_yoy,
            "fcf_current":          self.market.get("free_cashflow"),
            "operating_cashflow":   self.market.get("operating_cashflow"),
            "total_revenue":        self.market.get("total_revenue"),
            "rating":               self._growth_rating(rev_yoy, earn_yoy),
        }

    # ── Revenue ────────────────────────────────────────────────────────────────

    def _revenue_growth_yoy(self) -> float | None:
        # Try income statement first
        result = self._series_growth(self.income, ["Total Revenue", "Revenue"])
        if result is not None:
            return result
        # Fallback to info dict
        v = self.info.get("revenueGrowth")
        return round(float(v) * 100, 2) if v is not None else None

    def _revenue_cagr_3y(self) -> float | None:
        try:
            for key in ["Total Revenue", "Revenue"]:
                if key in self.income.index:
                    series = self.income.loc[key].dropna()
                    if len(series) >= 4:
                        newest = float(series.iloc[0])
                        oldest = float(series.iloc[3])
                        if oldest > 0:
                            cagr = (newest / oldest) ** (1 / 3) - 1
                            return round(cagr * 100, 2)
        except Exception:
            pass
        return None

    # ── Earnings ───────────────────────────────────────────────────────────────

    def _earnings_growth_yoy(self) -> float | None:
        result = self._series_growth(self.income, ["Net Income", "Net Income Common Stockholders"])
        if result is not None:
            return result
        v = self.info.get("earningsGrowth")
        return round(float(v) * 100, 2) if v is not None else None

    # ── Free Cash Flow ─────────────────────────────────────────────────────────

    def _fcf_growth_yoy(self) -> float | None:
        return self._series_growth(
            self.cashflow,
            ["Free Cash Flow", "FreeCashFlow"]
        )

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _series_growth(self, df: pd.DataFrame, keys: list[str]) -> float | None:
        """YoY growth from the most recent two periods in a DataFrame."""
        if df is None or df.empty:
            return None
        try:
            for key in keys:
                if key in df.index:
                    series = df.loc[key].dropna()
                    if len(series) >= 2:
                        newest = float(series.iloc[0])
                        prev   = float(series.iloc[1])
                        if prev != 0:
                            return round(((newest - prev) / abs(prev)) * 100, 2)
        except Exception:
            pass
        return None

    def _growth_rating(self, rev: float | None, earn: float | None) -> str:
        count = 0
        if rev is not None and rev > REVENUE_GROWTH_GOOD:
            count += 1
        if earn is not None and earn > EARNINGS_GROWTH_GOOD:
            count += 1

        if count == 2:
            return "Strong"
        if count == 1:
            return "Moderate"
        if (rev is not None and rev > REVENUE_GROWTH_FAIR) or \
           (earn is not None and earn > 0):
            return "Stable"
        return "Weak"
