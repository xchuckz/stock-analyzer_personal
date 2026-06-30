"""
StockSense AI — Investor Profile Engine
Determines which investing styles this stock suits based on its metrics.
IMPORTANT: This engine never gives BUY/SELL advice.
It only describes investor suitability profiles.
"""

from __future__ import annotations

from app.analysis.constants import (
    DIV_YIELD_GOOD,
    REVENUE_GROWTH_GOOD,
    EARNINGS_GROWTH_GOOD,
)
from utils.logger import logger


class RecommendationEngine:
    """
    Generates investor suitability profiles (NOT buy/sell signals).
    Educational output only.
    """

    def __init__(
        self,
        health_score: dict,
        financial:    dict,
        risk:         dict,
        valuation:    dict,
        growth:       dict,
        market_data:  dict,
    ):
        self.health   = health_score or {}
        self.financial = financial or {}
        self.risk     = risk or {}
        self.valuation = valuation or {}
        self.growth   = growth or {}
        self.market   = market_data or {}

    # ── Public ─────────────────────────────────────────────────────────────────

    def generate(self) -> dict:
        profiles    = self._investor_profiles()
        not_for     = self._not_suitable(profiles)
        risk_level  = self.risk.get("overall_risk_level", "Moderate")
        score       = self.health.get("overall", 50)

        return {
            "suitable_for":     profiles,
            "not_suitable_for": not_for,
            "risk_level":       risk_level,
            "suggested_horizon": self._hold_horizon(profiles),
            "overall_score":    score,
            "disclaimer":       (
                "This section is for educational purposes only. "
                "It does not constitute financial advice. "
                "Always consult a qualified financial advisor before investing."
            ),
        }

    # ── Profile Builder ────────────────────────────────────────────────────────

    def _investor_profiles(self) -> list[str]:
        profiles: list[str] = []
        score      = self.health.get("overall", 50)
        cat_scores = self.health.get("category_scores", {})
        risk_level = self.risk.get("overall_risk_level", "Moderate")
        div_yield  = float(self.market.get("dividend_yield") or 0)
        growth_score = cat_scores.get("growth", 50)
        val_assessment = self.valuation.get("assessment", "")
        rev_growth = self.growth.get("revenue_growth_yoy") or 0
        earn_growth = self.growth.get("earnings_growth_yoy") or 0

        # Long-Term Investors — strong fundamentals, low-moderate risk
        if score >= 60 and risk_level in ("Low", "Moderate"):
            profiles.append("Long-Term Investing")

        # Dividend Investors — consistent dividends
        if div_yield >= DIV_YIELD_GOOD:
            stability = self.risk.get("dividend_stability", "")
            if stability in ("Stable", "Moderate"):
                profiles.append("Dividend Investing")

        # Growth Investors — above-average revenue/earnings growth
        if rev_growth > REVENUE_GROWTH_GOOD or earn_growth > EARNINGS_GROWTH_GOOD:
            if growth_score >= 60:
                profiles.append("Growth Investing")

        # Value Investors — undervalued or fair value with solid fundamentals
        if val_assessment in ("Undervalued", "Fair Value") and score >= 55:
            profiles.append("Value Investing")

        # Conservative / Defensive Investors — low risk, stable cash flows
        if risk_level == "Low" and score >= 60:
            prof = self.financial.get("profitability", {})
            if (prof.get("net_margin") or 0) > 5:
                profiles.append("Conservative Investing")

        return profiles if profiles else ["General / Diversified Investing"]

    def _not_suitable(self, profiles: list[str]) -> list[str]:
        not_for: list[str] = []
        risk_level  = self.risk.get("overall_risk_level", "Moderate")
        growth_score = self.health.get("category_scores", {}).get("growth", 50)
        div_yield   = float(self.market.get("dividend_yield") or 0)
        vol         = self.risk.get("volatility_30d") or 0

        if risk_level != "High" and vol < 35 and growth_score < 70:
            not_for.append("Aggressive Short-Term Trading")

        if div_yield < 1.0:
            not_for.append("Pure Income / Yield Investing")

        return not_for

    def _hold_horizon(self, profiles: list[str]) -> str:
        if "Long-Term Investing" in profiles or "Dividend Investing" in profiles:
            return "3–5+ Years"
        if "Growth Investing" in profiles:
            return "1–3 Years"
        if "Value Investing" in profiles:
            return "1–3 Years"
        return "Variable — depends on personal goals"
