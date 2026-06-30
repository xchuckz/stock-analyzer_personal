"""
StockSense AI — AI Explanation Engine
Converts raw financial metrics into clear, beginner-friendly plain English.

Design Principles:
  • Never recommend buying or selling.
  • Use accessible language (no jargon without explanation).
  • Each section explains WHY a metric matters, not just WHAT it is.
  • Rule-based templates — 100% offline, no LLM required.
"""

from __future__ import annotations

from app.analysis.constants import (
    ROE_EXCELLENT, ROE_GOOD, ROE_FAIR,
    NET_MARGIN_EXCELLENT, NET_MARGIN_GOOD, NET_MARGIN_FAIR,
    GROSS_MARGIN_EXCELLENT,
    CURRENT_RATIO_GOOD, CURRENT_RATIO_POOR,
    DE_RATIO_EXCELLENT, DE_RATIO_GOOD, DE_RATIO_HIGH,
    PE_LOW, PE_FAIR, PE_HIGH,
    PB_LOW, PB_FAIR, PB_HIGH,
    RSI_OVERSOLD, RSI_OVERBOUGHT,
    REVENUE_GROWTH_EXCELLENT, REVENUE_GROWTH_GOOD, REVENUE_GROWTH_FAIR,
    EARNINGS_GROWTH_EXCELLENT, EARNINGS_GROWTH_GOOD,
    BETA_LOW, BETA_HIGH,
    VOLATILITY_LOW, VOLATILITY_HIGH,
)


class ExplanationEngine:
    """
    Generates natural-language explanations for each analysis dimension.
    All output is educational. No financial advice is given.
    """

    def explain_all(
        self,
        financial:  dict,
        technical:  dict,
        valuation:  dict,
        growth:     dict,
        risk:       dict,
        health:     dict,
        market_data: dict,
    ) -> dict:
        return {
            "financial_summary":  self._explain_financial(financial),
            "technical_summary":  self._explain_technical(technical),
            "valuation_summary":  self._explain_valuation(valuation),
            "growth_summary":     self._explain_growth(growth),
            "risk_summary":       self._explain_risk(risk),
            "overall_summary":    self._overall_summary(health, financial, growth, risk, market_data),
            "key_highlights":     self._key_highlights(financial, technical, growth, risk, health, market_data),
        }

    # ── Financial ──────────────────────────────────────────────────────────────

    def _explain_financial(self, financial: dict) -> str:
        prof = financial.get("profitability", {})
        liq  = financial.get("liquidity", {})
        debt = financial.get("debt", {})
        parts = []

        roe = prof.get("roe")
        if roe is not None:
            if roe > ROE_EXCELLENT:
                parts.append(
                    f"The company generates an exceptional {roe:.1f}% return on equity, "
                    "meaning it is highly efficient at turning shareholders' money into profit."
                )
            elif roe > ROE_GOOD:
                parts.append(
                    f"A return on equity of {roe:.1f}% reflects efficient use of shareholder capital."
                )
            elif roe > 0:
                parts.append(
                    f"The return on equity is {roe:.1f}%, which is modest but positive."
                )
            else:
                parts.append(
                    f"The negative return on equity ({roe:.1f}%) indicates the company is "
                    "not currently generating profit for shareholders."
                )

        nm = prof.get("net_margin")
        if nm is not None:
            if nm > NET_MARGIN_EXCELLENT:
                parts.append(
                    f"A net profit margin of {nm:.1f}% is excellent — the company keeps "
                    f"{nm:.1f} cents of every dollar it earns after all expenses."
                )
            elif nm > NET_MARGIN_GOOD:
                parts.append(
                    f"The net profit margin of {nm:.1f}% reflects solid profitability."
                )
            elif nm > 0:
                parts.append(
                    f"A thin net margin of {nm:.1f}% suggests a competitive or capital-intensive business."
                )
            else:
                parts.append(
                    f"The company is currently operating at a net loss ({nm:.1f}% margin), "
                    "which may reflect early-stage growth or near-term challenges."
                )

        de = debt.get("debt_to_equity")
        if de is not None:
            if de < DE_RATIO_EXCELLENT:
                parts.append(
                    f"With a low debt-to-equity ratio of {de:.2f}, the company relies "
                    "primarily on equity rather than borrowing — a sign of financial caution."
                )
            elif de < DE_RATIO_GOOD:
                parts.append(
                    f"A debt-to-equity ratio of {de:.2f} represents moderate leverage, "
                    "which is common in many established industries."
                )
            elif de >= DE_RATIO_HIGH:
                parts.append(
                    f"The high debt-to-equity ratio of {de:.2f} means the company is "
                    "significantly funded by debt. Higher debt can amplify returns but also increases risk."
                )

        cr = liq.get("current_ratio")
        if cr is not None:
            if cr >= CURRENT_RATIO_GOOD:
                parts.append(
                    f"A current ratio of {cr:.2f} indicates the company can comfortably "
                    "cover its short-term obligations with available assets."
                )
            elif cr < CURRENT_RATIO_POOR:
                parts.append(
                    f"A current ratio of {cr:.2f} suggests potential short-term liquidity pressure — "
                    "the company may face difficulty covering near-term liabilities."
                )

        return " ".join(parts) or "Detailed financial data is not available for this stock."

    # ── Technical ──────────────────────────────────────────────────────────────

    def _explain_technical(self, technical: dict) -> str:
        parts = []
        trend     = technical.get("trend", "Neutral")
        rsi       = technical.get("rsi")
        rsi_sig   = technical.get("rsi_signal", "N/A")
        macd_sig  = technical.get("macd_signal_str", "N/A")
        current   = technical.get("current_price")
        sma50     = technical.get("sma_50")
        sma200    = technical.get("sma_200")
        bb_pct    = technical.get("bb_pct_b")
        vol_trend = technical.get("volume_trend", "")

        parts.append(f"The stock is currently in a {trend.lower()} price trend.")

        if rsi is not None:
            if rsi_sig == "Oversold":
                parts.append(
                    f"The RSI of {rsi:.1f} is in the oversold zone (below 30), "
                    "which can sometimes precede a price recovery, though it is not a guarantee."
                )
            elif rsi_sig == "Overbought":
                parts.append(
                    f"The RSI of {rsi:.1f} is in the overbought zone (above 70), "
                    "suggesting the stock may be due for a short-term pullback."
                )
            else:
                parts.append(
                    f"The RSI of {rsi:.1f} is in a balanced range, "
                    "indicating neither extreme buying nor selling pressure."
                )

        if "N/A" not in str(macd_sig):
            parts.append(
                f"The MACD is currently showing a {macd_sig.lower()} signal, "
                "which traders use as a gauge of short-term price momentum."
            )

        if current and sma50:
            direction = "above" if current > sma50 else "below"
            parts.append(
                f"The stock is trading {direction} its 50-day moving average "
                f"(${sma50:,.2f}), a commonly used trend reference point."
            )

        if vol_trend:
            parts.append(
                f"Trading volume has been {vol_trend.lower()} over the past 20 days "
                "compared to the 50-day average."
            )

        return " ".join(parts) or "Technical data is not available."

    # ── Valuation ──────────────────────────────────────────────────────────────

    def _explain_valuation(self, valuation: dict) -> str:
        parts = []
        pe        = valuation.get("pe_ratio")
        pb        = valuation.get("pb_ratio")
        peg       = valuation.get("peg_ratio")
        ev_ebitda = valuation.get("ev_ebitda")
        assessment = valuation.get("assessment", "N/A")

        if pe is not None and pe > 0:
            if pe < PE_LOW:
                parts.append(
                    f"The P/E ratio of {pe:.1f}x is relatively low, suggesting the stock "
                    "may be trading at a discount relative to its earnings power."
                )
            elif pe < PE_FAIR:
                parts.append(
                    f"A P/E ratio of {pe:.1f}x is within a reasonable historical range, "
                    "reflecting balanced market expectations."
                )
            elif pe < PE_HIGH:
                parts.append(
                    f"The P/E of {pe:.1f}x is elevated, indicating investors are paying "
                    "a premium for anticipated future growth."
                )
            else:
                parts.append(
                    f"The high P/E of {pe:.1f}x suggests significant growth expectations "
                    "are already priced into the stock."
                )

        if pb is not None:
            parts.append(
                f"The price-to-book ratio of {pb:.2f}x shows how the market values "
                "the company relative to its net assets on the balance sheet."
            )

        if peg is not None and peg > 0:
            if peg < 1.0:
                parts.append(
                    f"A PEG ratio below 1.0 ({peg:.2f}) may indicate the stock is "
                    "attractively priced relative to its growth rate."
                )
            else:
                parts.append(
                    f"The PEG ratio of {peg:.2f} factors in growth when assessing "
                    "whether the current price is justified."
                )

        if assessment and assessment != "N/A":
            parts.append(f"Overall valuation appears: {assessment}.")

        return " ".join(parts) or "Valuation data is limited for this stock."

    # ── Growth ─────────────────────────────────────────────────────────────────

    def _explain_growth(self, growth: dict) -> str:
        parts = []
        rev  = growth.get("revenue_growth_yoy")
        earn = growth.get("earnings_growth_yoy")
        fcf  = growth.get("fcf_growth_yoy")
        rev3y = growth.get("revenue_cagr_3y")

        if rev is not None:
            if rev > REVENUE_GROWTH_EXCELLENT:
                parts.append(
                    f"Revenue grew by {rev:.1f}% year-over-year — an impressive pace "
                    "that signals strong demand for the company's products or services."
                )
            elif rev > REVENUE_GROWTH_GOOD:
                parts.append(
                    f"Revenue growth of {rev:.1f}% demonstrates solid and consistent business expansion."
                )
            elif rev > 0:
                parts.append(
                    f"Revenue grew modestly by {rev:.1f}%, indicating stable but slower expansion."
                )
            elif rev < 0:
                parts.append(
                    f"Revenue declined by {abs(rev):.1f}% year-over-year, which warrants attention "
                    "to understand whether this reflects a cyclical headwind or structural challenge."
                )

        if earn is not None:
            if earn > EARNINGS_GROWTH_EXCELLENT:
                parts.append(
                    f"Earnings grew by {earn:.1f}%, well ahead of revenue — "
                    "typically a sign of improving operational efficiency or margin expansion."
                )
            elif earn > 0:
                parts.append(
                    f"Earnings grew {earn:.1f}%, reflecting improving bottom-line profitability."
                )
            elif earn < 0:
                parts.append(
                    f"Earnings declined by {abs(earn):.1f}%, which may reflect near-term "
                    "cost pressures or revenue slowdown."
                )

        if rev3y is not None:
            parts.append(
                f"Over the past 3 years, the company has grown revenue at a CAGR of {rev3y:.1f}%."
            )

        return " ".join(parts) or "Growth data is limited for this stock."

    # ── Risk ───────────────────────────────────────────────────────────────────

    def _explain_risk(self, risk: dict) -> str:
        parts = []
        level   = risk.get("overall_risk_level", "Moderate")
        beta    = risk.get("beta")
        vol30   = risk.get("volatility_30d")
        factors = risk.get("risk_factors", [])
        debt_r  = risk.get("debt_risk", "Unknown")
        earn_c  = risk.get("earnings_consistency", "N/A")

        parts.append(
            f"This stock carries {level.lower()} overall investment risk based on "
            "volatility, leverage, and market sensitivity."
        )

        if beta is not None:
            ctx = risk.get("beta_context", "")
            parts.append(
                f"Its beta of {beta:.2f} means the stock tends to move "
                f"{'more' if beta > 1 else 'less'} than the broader market ({ctx})."
            )

        if vol30 is not None:
            if vol30 > VOLATILITY_HIGH:
                parts.append(
                    f"The 30-day annualised volatility of {vol30:.1f}% is high, "
                    "meaning the stock price can swing significantly in short periods."
                )
            elif vol30 < VOLATILITY_LOW:
                parts.append(
                    f"Low volatility of {vol30:.1f}% (annualised) suggests relatively "
                    "stable price behaviour."
                )
            else:
                parts.append(
                    f"Price volatility stands at {vol30:.1f}% (annualised), "
                    "which is typical for mid-to-large cap stocks."
                )

        if debt_r not in ("Unknown", "Low"):
            parts.append(
                f"Debt risk is assessed as {debt_r.lower()}, which is a factor "
                "investors should consider alongside earnings stability."
            )

        if earn_c and earn_c != "N/A":
            parts.append(f"Earnings consistency: {earn_c}.")

        return " ".join(parts)

    # ── Overall Summary ────────────────────────────────────────────────────────

    def _overall_summary(
        self, health: dict, financial: dict, growth: dict, risk: dict, market_data: dict
    ) -> str:
        score  = health.get("overall", 50)
        rating = health.get("rating", "Fair")
        level  = risk.get("overall_risk_level", "Moderate")

        intro = (
            f"Based on an analysis of publicly available financial data, this stock has received "
            f"an overall health score of {score}/100, rated '{rating}'. "
        )

        if score >= 80:
            body = (
                "The company demonstrates strong fundamentals across multiple dimensions — "
                "solid profitability, manageable debt, and positive growth momentum. "
            )
        elif score >= 65:
            body = (
                "The company shows good overall financial health, with clear strengths "
                "in several areas and some room for improvement in others. "
            )
        elif score >= 50:
            body = (
                "The company shows mixed signals — some dimensions appear healthy "
                "while others present challenges worth monitoring. "
            )
        else:
            body = (
                "The company faces challenges in several financial dimensions. "
                "Careful due diligence is especially important before any decisions. "
            )

        risk_note = f"Overall market risk is assessed as {level.lower()}. "
        disclaimer = (
            "Past performance does not guarantee future results. This analysis is "
            "for educational purposes only — it does not constitute financial advice. "
            "Always evaluate your personal financial goals and risk tolerance."
        )

        return intro + body + risk_note + disclaimer

    # ── Key Highlights ─────────────────────────────────────────────────────────

    def _key_highlights(
        self,
        financial: dict,
        technical: dict,
        growth:    dict,
        risk:      dict,
        health:    dict,
        market_data: dict,
    ) -> list[str]:
        highlights: list[str] = []
        prof = financial.get("profitability", {})

        roe = prof.get("roe") or 0
        if roe > ROE_EXCELLENT:
            highlights.append(f"✦ Exceptional return on equity ({roe:.1f}%)")

        nm = prof.get("net_margin") or 0
        if nm > NET_MARGIN_EXCELLENT:
            highlights.append(f"✦ High net profit margin ({nm:.1f}%)")

        trend = technical.get("trend", "")
        if trend == "Bullish":
            highlights.append("✦ Strong bullish price trend confirmed by moving averages")

        rev = growth.get("revenue_growth_yoy") or 0
        if rev > REVENUE_GROWTH_EXCELLENT:
            highlights.append(f"✦ Outstanding revenue growth ({rev:.1f}% YoY)")

        risk_level = risk.get("overall_risk_level", "")
        if risk_level == "Low":
            highlights.append("✦ Low overall investment risk profile")

        de = (financial.get("debt", {}) or {}).get("debt_to_equity")
        if de is not None and de < DE_RATIO_EXCELLENT:
            highlights.append(f"✦ Conservative leverage (D/E ratio: {de:.2f})")

        div = float(market_data.get("dividend_yield") or 0)
        if div > 2.0:
            highlights.append(f"✦ Attractive dividend yield ({div:.1f}%)")

        score = health.get("overall", 0)
        if score >= 80:
            highlights.append(f"✦ Overall health score: {score}/100 — Excellent")

        return highlights[:6]   # Cap at 6 highlights for readability
