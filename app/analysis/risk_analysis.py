"""
StockSense AI — Risk Analysis Engine
Calculates beta, annualised volatility, debt risk, earnings consistency,
and dividend stability. No external APIs required.
"""

from __future__ import annotations

import pandas as pd
import numpy as np

from app.analysis.constants import (
    BETA_LOW, BETA_HIGH,
    VOLATILITY_LOW, VOLATILITY_MEDIUM, VOLATILITY_HIGH,
    DE_RATIO_EXCELLENT, DE_RATIO_GOOD, DE_RATIO_HIGH, DE_RATIO_VERY_HIGH,
    PAYOUT_RATIO_SAFE, PAYOUT_RATIO_HIGH,
    DIV_YIELD_GOOD,
)
from utils.logger import logger


class RiskAnalyzer:
    def __init__(
        self,
        historical_prices: pd.DataFrame,
        market_data: dict,
        financials: dict,
    ):
        self.prices  = historical_prices if historical_prices is not None else pd.DataFrame()
        self.market  = market_data or {}
        self.info    = (financials.get("info") or {}) if financials else {}

    # ── Public ─────────────────────────────────────────────────────────────────

    def analyze(self) -> dict:
        vol_30  = self._annualised_volatility(30)
        vol_90  = self._annualised_volatility(90)
        vol_1y  = self._annualised_volatility(252)
        beta    = self.market.get("beta")
        de_raw  = self.info.get("debtToEquity")

        # Normalise D/E: yfinance sometimes returns as e.g. 145 meaning 1.45
        de = None
        if de_raw is not None:
            de = float(de_raw) / 100 if float(de_raw) > 10 else float(de_raw)

        risk_level, risk_factors = self._overall_risk(beta, vol_30, de)

        return {
            "volatility_30d":       vol_30,
            "volatility_90d":       vol_90,
            "volatility_1y":        vol_1y,
            "beta":                 round(float(beta), 2) if beta else None,
            "beta_context":         self._beta_context(beta),
            "debt_risk":            self._debt_risk(de),
            "earnings_consistency": self._earnings_consistency(),
            "dividend_stability":   self._dividend_stability(),
            "overall_risk_level":   risk_level,
            "risk_factors":         risk_factors,
        }

    # ── Volatility ─────────────────────────────────────────────────────────────

    def _annualised_volatility(self, days: int) -> float | None:
        if self.prices.empty or len(self.prices) < days:
            return None
        try:
            close   = self.prices["Close"].tail(days)
            returns = close.pct_change().dropna()
            ann_vol = returns.std() * np.sqrt(252) * 100
            return round(float(ann_vol), 2)
        except Exception:
            return None

    # ── Risk Assessments ───────────────────────────────────────────────────────

    def _beta_context(self, beta) -> str:
        if beta is None:
            return "N/A"
        b = float(beta)
        if b < 0:
            return "Inverse market correlation"
        if b < BETA_LOW:
            return "Low market sensitivity (defensive)"
        if b <= 1.0:
            return "Slightly below market sensitivity"
        if b <= BETA_HIGH:
            return "Moderate market sensitivity"
        return "High market sensitivity (aggressive)"

    def _debt_risk(self, de: float | None) -> str:
        if de is None:
            return "Unknown"
        if de < DE_RATIO_EXCELLENT:
            return "Low"
        if de < DE_RATIO_GOOD:
            return "Moderate"
        if de < DE_RATIO_HIGH:
            return "High"
        return "Very High"

    def _earnings_consistency(self) -> str:
        eg = self.info.get("earningsGrowth")
        if eg is None:
            return "N/A"
        eg = float(eg)
        if eg > 0.15:
            return "Consistent Growth"
        if eg > 0:
            return "Moderate Growth"
        if eg > -0.1:
            return "Flat / Declining"
        return "Inconsistent"

    def _dividend_stability(self) -> str:
        div_yield  = float(self.market.get("dividend_yield") or 0)
        payout     = float(self.info.get("payoutRatio") or 0)

        if div_yield < 0.01:
            return "No Dividend"
        if payout < PAYOUT_RATIO_SAFE and div_yield > 0:
            return "Stable"
        if payout < PAYOUT_RATIO_HIGH:
            return "Moderate"
        return "High Payout Risk"

    # ── Composite Risk ─────────────────────────────────────────────────────────

    def _overall_risk(
        self, beta, volatility: float | None, de: float | None
    ) -> tuple[str, list[str]]:
        score   = 0
        factors = []

        if beta is not None:
            b = float(beta)
            if b > BETA_HIGH:
                score += 2
                factors.append(f"High market sensitivity (Beta {b:.2f})")
            elif b > 1.0:
                score += 1

        if volatility is not None:
            if volatility > VOLATILITY_HIGH:
                score += 2
                factors.append(f"High price volatility ({volatility:.1f}% annualised)")
            elif volatility > VOLATILITY_MEDIUM:
                score += 1
                factors.append(f"Moderate volatility ({volatility:.1f}% annualised)")

        if de is not None:
            if de > DE_RATIO_VERY_HIGH:
                score += 2
                factors.append(f"Very high debt-to-equity ({de:.2f})")
            elif de > DE_RATIO_HIGH:
                score += 1
                factors.append(f"Elevated debt-to-equity ({de:.2f})")

        if score <= 1:
            return "Low", factors
        if score <= 3:
            return "Moderate", factors
        return "High", factors
