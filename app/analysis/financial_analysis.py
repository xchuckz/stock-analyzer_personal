"""
StockSense AI — Financial Analysis Engine
Computes profitability, liquidity, and debt metrics from yfinance data.
"""

from __future__ import annotations

import pandas as pd
from app.analysis.constants import (
    ROE_EXCELLENT, ROE_GOOD, ROE_FAIR,
    NET_MARGIN_EXCELLENT, NET_MARGIN_GOOD, NET_MARGIN_FAIR,
    GROSS_MARGIN_EXCELLENT, GROSS_MARGIN_GOOD,
    CURRENT_RATIO_EXCELLENT, CURRENT_RATIO_GOOD, CURRENT_RATIO_POOR,
    DE_RATIO_EXCELLENT, DE_RATIO_GOOD, DE_RATIO_HIGH,
    INTEREST_COVERAGE_EXCELLENT, INTEREST_COVERAGE_GOOD, INTEREST_COVERAGE_POOR,
)
from utils.logger import logger


class FinancialAnalyzer:
    def __init__(self, financials: dict, market_data: dict):
        self.info     = financials.get("info", {}) or {}
        self.income   = financials.get("income_statement", pd.DataFrame())
        self.balance  = financials.get("balance_sheet", pd.DataFrame())
        self.cashflow = financials.get("cash_flow", pd.DataFrame())
        self.market   = market_data or {}

    # ── Public ─────────────────────────────────────────────────────────────────

    def analyze(self) -> dict:
        return {
            "profitability": self._profitability(),
            "liquidity":     self._liquidity(),
            "debt":          self._debt(),
        }

    # ── Profitability ──────────────────────────────────────────────────────────

    def _profitability(self) -> dict:
        i = self.info

        gross_margin     = self._pct(i.get("grossMargins"))
        operating_margin = self._pct(i.get("operatingMargins"))
        net_margin       = self._pct(i.get("profitMargins"))
        roe              = self._pct(i.get("returnOnEquity"))
        roa              = self._pct(i.get("returnOnAssets"))

        return {
            "gross_margin":     gross_margin,
            "operating_margin": operating_margin,
            "net_margin":       net_margin,
            "roe":              roe,
            "roa":              roa,
            "rating":           self._profitability_rating(roe, net_margin),
        }

    def _profitability_rating(self, roe, net_margin) -> str:
        good = 0
        if roe is not None and roe > ROE_GOOD:
            good += 1
        if net_margin is not None and net_margin > NET_MARGIN_GOOD:
            good += 1
        if good == 2:
            return "Excellent"
        if good == 1:
            return "Good"
        return "Fair"

    # ── Liquidity ──────────────────────────────────────────────────────────────

    def _liquidity(self) -> dict:
        i = self.info
        cr = self._round(i.get("currentRatio"))
        qr = self._round(i.get("quickRatio"))
        return {
            "current_ratio": cr,
            "quick_ratio":   qr,
            "rating":        self._liquidity_rating(cr),
        }

    def _liquidity_rating(self, cr) -> str:
        if cr is None:
            return "N/A"
        if cr >= CURRENT_RATIO_EXCELLENT:
            return "Strong"
        if cr >= CURRENT_RATIO_GOOD:
            return "Adequate"
        if cr >= CURRENT_RATIO_POOR:
            return "Weak"
        return "Critical"

    # ── Debt ───────────────────────────────────────────────────────────────────

    def _debt(self) -> dict:
        i = self.info

        # yfinance returns D/E as a percentage in some versions; normalise
        raw_de = i.get("debtToEquity")
        de = None
        if raw_de is not None:
            de = round(float(raw_de) / 100, 3) if float(raw_de) > 10 else round(float(raw_de), 3)

        interest_coverage = self._calc_interest_coverage()

        return {
            "debt_to_equity":    de,
            "interest_coverage": interest_coverage,
            "total_debt":        i.get("totalDebt"),
            "total_cash":        i.get("totalCash"),
            "net_debt":          self._net_debt(i),
            "rating":            self._debt_rating(de, interest_coverage),
        }

    def _calc_interest_coverage(self):
        try:
            if self.income.empty:
                return None
            ebit_keys = ["EBIT", "Operating Income"]
            ie_keys   = ["Interest Expense", "Interest And Debt Expense"]

            ebit = None
            for k in ebit_keys:
                if k in self.income.index:
                    ebit = self.income.loc[k].iloc[0]
                    break

            ie = None
            for k in ie_keys:
                if k in self.income.index:
                    ie = self.income.loc[k].iloc[0]
                    break

            if ebit is not None and ie is not None and ie != 0:
                return round(abs(float(ebit) / float(ie)), 2)
        except Exception:
            pass
        return None

    def _net_debt(self, i: dict):
        total_debt = i.get("totalDebt")
        total_cash = i.get("totalCash")
        if total_debt is not None and total_cash is not None:
            return total_debt - total_cash
        return None

    def _debt_rating(self, de, ic) -> str:
        if de is None:
            return "N/A"
        if de < DE_RATIO_EXCELLENT:
            return "Low"
        if de < DE_RATIO_GOOD:
            return "Moderate"
        if de < DE_RATIO_HIGH:
            return "High"
        return "Very High"

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _pct(self, value) -> float | None:
        if value is None:
            return None
        try:
            return round(float(value) * 100, 2)
        except (TypeError, ValueError):
            return None

    def _round(self, value, dp: int = 2) -> float | None:
        if value is None:
            return None
        try:
            return round(float(value), dp)
        except (TypeError, ValueError):
            return None
