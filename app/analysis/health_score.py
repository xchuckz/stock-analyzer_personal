"""
StockSense AI — Health Score Engine
Aggregates all analysis modules into a single 0-100 score
across 7 weighted dimensions.
"""

from __future__ import annotations

from app.analysis.constants import (
    HEALTH_SCORE_WEIGHTS, RATING_BANDS,
    ROE_EXCELLENT, ROE_GOOD, ROE_FAIR,
    NET_MARGIN_EXCELLENT, NET_MARGIN_GOOD, NET_MARGIN_FAIR,
    CURRENT_RATIO_EXCELLENT, CURRENT_RATIO_GOOD, CURRENT_RATIO_POOR,
    DE_RATIO_EXCELLENT, DE_RATIO_GOOD, DE_RATIO_HIGH,
    REVENUE_GROWTH_EXCELLENT, REVENUE_GROWTH_GOOD, REVENUE_GROWTH_FAIR,
    EARNINGS_GROWTH_EXCELLENT, EARNINGS_GROWTH_GOOD,
    PE_LOW, PE_FAIR, PE_HIGH,
    PB_LOW, PB_FAIR, PB_HIGH,
    RSI_OVERSOLD, RSI_OVERBOUGHT,
    FCF_GROWTH_EXCELLENT, FCF_GROWTH_GOOD,
)
from utils.logger import logger


class HealthScoreEngine:
    """
    Produces a 0-100 overall score and per-dimension breakdown.
    Individual dimension scores are also 0-100; the overall score is
    a weighted average per HEALTH_SCORE_WEIGHTS.
    """

    def __init__(
        self,
        financial:  dict,
        technical:  dict,
        valuation:  dict,
        growth:     dict,
        risk:       dict,
    ):
        self.financial  = financial  or {}
        self.technical  = technical  or {}
        self.valuation  = valuation  or {}
        self.growth     = growth     or {}
        self.risk       = risk       or {}

    # ── Public ─────────────────────────────────────────────────────────────────

    def compute(self) -> dict:
        dimension_scores = {
            "profitability":      self._score_profitability(),
            "financial_strength": self._score_financial_strength(),
            "growth":             self._score_growth(),
            "valuation":          self._score_valuation(),
            "risk":               self._score_risk(),
            "momentum":           self._score_momentum(),
            "cash_flow":          self._score_cash_flow(),
        }

        weights = HEALTH_SCORE_WEIGHTS
        overall = sum(
            dimension_scores[k] * weights[k] / 100
            for k in dimension_scores
        )
        overall = max(0, min(100, round(overall)))

        return {
            "overall":          overall,
            "category_scores":  dimension_scores,
            "rating":           self._rating(overall),
            "weights":          weights,
        }

    # ── Dimension Scorers (0-100 each) ─────────────────────────────────────────

    def _score_profitability(self) -> int:
        prof = self.financial.get("profitability", {})
        score = 50

        roe = prof.get("roe") or 0
        if roe > ROE_EXCELLENT:   score += 25
        elif roe > ROE_GOOD:      score += 15
        elif roe > ROE_FAIR:      score += 5
        elif roe < 0:             score -= 25

        nm = prof.get("net_margin") or 0
        if nm > NET_MARGIN_EXCELLENT: score += 25
        elif nm > NET_MARGIN_GOOD:    score += 15
        elif nm > NET_MARGIN_FAIR:    score += 5
        elif nm < 0:                  score -= 20

        return max(0, min(100, score))

    def _score_financial_strength(self) -> int:
        liq  = self.financial.get("liquidity", {})
        debt = self.financial.get("debt", {})
        score = 50

        cr = liq.get("current_ratio")
        if cr is not None:
            if cr >= CURRENT_RATIO_EXCELLENT: score += 20
            elif cr >= CURRENT_RATIO_GOOD:    score += 10
            elif cr < CURRENT_RATIO_POOR:     score -= 20

        de = debt.get("debt_to_equity")
        if de is not None:
            if de < DE_RATIO_EXCELLENT:  score += 30
            elif de < DE_RATIO_GOOD:     score += 15
            elif de >= DE_RATIO_HIGH:    score -= 20

        ic = debt.get("interest_coverage")
        if ic is not None:
            if ic > 10:   score += 10
            elif ic < 2:  score -= 10

        return max(0, min(100, score))

    def _score_growth(self) -> int:
        rev  = self.growth.get("revenue_growth_yoy") or 0
        earn = self.growth.get("earnings_growth_yoy") or 0
        score = 50

        if rev > REVENUE_GROWTH_EXCELLENT:   score += 25
        elif rev > REVENUE_GROWTH_GOOD:      score += 15
        elif rev > REVENUE_GROWTH_FAIR:      score += 5
        elif rev < -5:                       score -= 20

        if earn > EARNINGS_GROWTH_EXCELLENT: score += 25
        elif earn > EARNINGS_GROWTH_GOOD:    score += 15
        elif earn > 0:                       score += 5
        elif earn < -10:                     score -= 15

        return max(0, min(100, score))

    def _score_valuation(self) -> int:
        pe = self.valuation.get("pe_ratio")
        pb = self.valuation.get("pb_ratio")
        score = 55  # Slightly favourable baseline

        if pe is not None and pe > 0:
            if pe < PE_LOW:    score += 25
            elif pe < PE_FAIR: score += 10
            elif pe > PE_HIGH: score -= 15

        if pb is not None and pb > 0:
            if pb < PB_LOW:    score += 20
            elif pb < PB_FAIR: score += 10
            elif pb > PB_HIGH: score -= 15

        return max(0, min(100, score))

    def _score_risk(self) -> int:
        level = self.risk.get("overall_risk_level", "Moderate")
        return {"Low": 85, "Moderate": 55, "High": 25}.get(level, 55)

    def _score_momentum(self) -> int:
        score = 50
        trend = self.technical.get("trend", "Neutral")
        rsi   = self.technical.get("rsi")
        macd  = self.technical.get("macd_signal_str", "N/A")
        adx   = self.technical.get("adx")

        trend_delta = {
            "Bullish": 25, "Moderately Bullish": 12,
            "Neutral": 0,
            "Moderately Bearish": -12, "Bearish": -25,
        }
        score += trend_delta.get(trend, 0)

        if "Bullish" in (macd or ""):    score += 10
        elif "Bearish" in (macd or ""):  score -= 10

        if rsi is not None and RSI_OVERSOLD < rsi < RSI_OVERBOUGHT:
            score += 5

        if adx is not None and adx > 25:
            score += 5   # Strong confirmed trend

        return max(0, min(100, score))

    def _score_cash_flow(self) -> int:
        score = 55
        fcf_growth = self.growth.get("fcf_growth_yoy")
        fcf_current = self.growth.get("fcf_current")

        if fcf_current is not None:
            if float(fcf_current) > 0:   score += 10
            elif float(fcf_current) < 0: score -= 15

        if fcf_growth is not None:
            if fcf_growth > FCF_GROWTH_EXCELLENT:  score += 25
            elif fcf_growth > FCF_GROWTH_GOOD:     score += 15
            elif fcf_growth > 0:                   score += 5
            elif fcf_growth < -20:                 score -= 15

        return max(0, min(100, score))

    # ── Rating Label ───────────────────────────────────────────────────────────

    def _rating(self, score: int) -> str:
        for threshold, label in RATING_BANDS:
            if score >= threshold:
                return label
        return "Very Poor"
