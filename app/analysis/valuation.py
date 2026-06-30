"""
StockSense AI — Valuation Analysis Engine
Computes PE, PB, PEG, EV/EBITDA, Price/Sales and qualitative assessments.
"""

from __future__ import annotations

from app.analysis.constants import (
    PE_LOW, PE_FAIR, PE_HIGH,
    PB_LOW, PB_FAIR, PB_HIGH,
    PEG_UNDERVALUED,
    EV_EBITDA_LOW, EV_EBITDA_FAIR, EV_EBITDA_HIGH,
)
from utils.logger import logger


class ValuationAnalyzer:
    def __init__(self, info: dict, market_data: dict):
        self.info   = info or {}
        self.market = market_data or {}

    # ── Public ─────────────────────────────────────────────────────────────────

    def analyze(self) -> dict:
        pe        = self._get("trailingPE") or self._get("forwardPE")
        forward_pe = self._get("forwardPE")
        pb        = self._get("priceToBook")
        peg       = self._get("pegRatio")
        ev_ebitda = self._get("enterpriseToEbitda")
        ps        = self._get("priceToSalesTrailing12Months")
        ev        = self.market.get("enterprise_value")
        ebitda    = self.market.get("ebitda")

        return {
            "pe_ratio":         pe,
            "forward_pe":       forward_pe,
            "pb_ratio":         pb,
            "peg_ratio":        peg,
            "ev_ebitda":        ev_ebitda,
            "price_sales":      ps,
            "enterprise_value": ev,
            "ebitda":           ebitda,
            "assessment":       self._assess(pe, pb, peg, ev_ebitda),
            "pe_context":       self._pe_context(pe),
            "pb_context":       self._pb_context(pb),
        }

    # ── Qualitative ────────────────────────────────────────────────────────────

    def _assess(self, pe, pb, peg, ev_ebitda) -> str:
        scores = []

        if pe and pe > 0:
            if pe < PE_LOW:      scores.append(3)
            elif pe < PE_FAIR:   scores.append(2)
            elif pe < PE_HIGH:   scores.append(1)
            else:                scores.append(0)

        if pb and pb > 0:
            if pb < PB_LOW:      scores.append(3)
            elif pb < PB_FAIR:   scores.append(2)
            elif pb < PB_HIGH:   scores.append(1)
            else:                scores.append(0)

        if peg and peg > 0:
            if peg < PEG_UNDERVALUED: scores.append(3)
            elif peg < 2:             scores.append(2)
            else:                     scores.append(1)

        if not scores:
            return "N/A"

        avg = sum(scores) / len(scores)
        if avg >= 2.5: return "Undervalued"
        if avg >= 1.8: return "Fair Value"
        if avg >= 1.0: return "Slightly Overvalued"
        return "Overvalued"

    def _pe_context(self, pe) -> str:
        if pe is None:
            return "N/A"
        if pe < 0:
            return "Negative (company not profitable)"
        if pe < PE_LOW:
            return f"Low ({pe:.1f}x) — potential value opportunity"
        if pe < PE_FAIR:
            return f"Reasonable ({pe:.1f}x) — market confidence in earnings"
        if pe < PE_HIGH:
            return f"Elevated ({pe:.1f}x) — growth expectations priced in"
        return f"High ({pe:.1f}x) — significant growth premium"

    def _pb_context(self, pb) -> str:
        if pb is None:
            return "N/A"
        if pb < PB_LOW:
            return f"Below book value ({pb:.2f}x)"
        if pb < PB_FAIR:
            return f"Reasonable ({pb:.2f}x)"
        if pb < PB_HIGH:
            return f"Premium ({pb:.2f}x)"
        return f"High premium ({pb:.2f}x)"

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _get(self, key: str) -> float | None:
        val = self.info.get(key)
        if val is None:
            return None
        try:
            v = float(val)
            return round(v, 2) if v == v else None   # NaN check
        except (TypeError, ValueError):
            return None
