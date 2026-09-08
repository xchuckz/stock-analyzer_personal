"""
StockSense AI — Report Generator Orchestrator
Coordinates chart generation, terminal display, Excel, and PDF reports.
"""

from __future__ import annotations

from pathlib import Path
from utils.logger import logger
from utils.helpers import score_to_rating

from app.analysis.financial_analysis import FinancialAnalyzer
from app.analysis.technical_analysis import TechnicalAnalyzer
from app.analysis.valuation import ValuationAnalyzer
from app.analysis.growth_analysis import GrowthAnalyzer
from app.analysis.risk_analysis import RiskAnalyzer
from app.analysis.health_score import HealthScoreEngine
from app.analysis.sentiment import SentimentAnalyzer
from app.analysis.recommendation import RecommendationEngine
from app.analysis.explanation_engine import ExplanationEngine

from app.reports.charts import generate_all_charts, generate_health_gauge
from app.reports.terminal_report import render_terminal_report
from app.reports.excel_report import generate_excel_report
from app.reports.pdf_report import generate_pdf_report


class ReportGenerator:
    """
    Main orchestrator that runs the entire analysis pipeline on a raw data bundle
    and writes out all report formats.
    """

    def __init__(self, raw_data: dict, ticker: str):
        self.raw_data = raw_data
        self.ticker = ticker.upper()

    def generate_all(self, output_dir: Path) -> dict:
        """
        Runs analysis, generates charts, renders console report,
        and saves Excel & PDF reports.
        """
        logger.info(f"[report_generator] Beginning analysis pipeline for {self.ticker}")

        # ── 1. Extract Clean Data ──────────────────────────────────────────────
        ci = self.raw_data.get("company_info", {})
        financials = self.raw_data.get("financials", {})
        historical = self.raw_data.get("historical_prices")
        news = self.raw_data.get("news", [])
        market_data = self.raw_data.get("market_data", {})

        # ── 2. Run Engines ─────────────────────────────────────────────────────
        fin_analyzer = FinancialAnalyzer(financials, market_data)
        financial_results = fin_analyzer.analyze()

        tech_analyzer = TechnicalAnalyzer(historical)
        technical_results = tech_analyzer.analyze()

        val_analyzer = ValuationAnalyzer(financials.get("info") or ci, market_data)
        valuation_results = val_analyzer.analyze()

        growth_analyzer = GrowthAnalyzer(financials, ci, market_data)
        growth_results = growth_analyzer.analyze()

        risk_analyzer = RiskAnalyzer(historical, market_data, financials)
        risk_results = risk_analyzer.analyze()

        hs_engine = HealthScoreEngine(
            financial=financial_results,
            technical=technical_results,
            valuation=valuation_results,
            growth=growth_results,
            risk=risk_results,
        )
        health_results = hs_engine.compute()

        sentiment_analyzer = SentimentAnalyzer()
        sentiment_results = sentiment_analyzer.analyze(news)

        rec_engine = RecommendationEngine(
            health_score=health_results,
            financial=financial_results,
            risk=risk_results,
            valuation=valuation_results,
            growth=growth_results,
            market_data=market_data,
        )
        recommendation_results = rec_engine.generate()

        exp_engine = ExplanationEngine()
        explanation_results = exp_engine.explain_all(
            financial=financial_results,
            technical=technical_results,
            valuation=valuation_results,
            growth=growth_results,
            risk=risk_results,
            health=health_results,
            market_data=market_data,
        )

        # ── 3. Bundle Results ──────────────────────────────────────────────────
        bundle = {
            "ticker": self.ticker,
            "company_info": ci,
            "financial": financial_results,
            "technical": technical_results,
            "valuation": valuation_results,
            "growth": growth_results,
            "risk": risk_results,
            "health_score": health_results,
            "sentiment": sentiment_results,
            "recommendation": recommendation_results,
            "explanation": explanation_results,
            "news": news,
            "market_data": market_data,
        }

        # ── 4. Generate Charts ─────────────────────────────────────────────────
        charts = {}
        if historical is not None and not historical.empty:
            logger.info("[report_generator] Generating charts...")
            charts = generate_all_charts(historical, self.ticker, technical_results, output_dir)
            
            # Add health gauge
            score = health_results.get("overall", 50)
            try:
                gauge_path = generate_health_gauge(score, output_dir, self.ticker)
                charts["health_gauge"] = gauge_path
            except Exception as e:
                logger.warning(f"[report_generator] Health gauge generation failed: {e}")

        # ── 5. Render Console / Save Excel & PDF ──────────────────────────────
        render_terminal_report(bundle)

        excel_path = None
        pdf_path = None

        try:
            excel_path = generate_excel_report(bundle, charts)
        except Exception as e:
            logger.error(f"[report_generator] Excel generation failed: {e}", exc_info=True)

        try:
            pdf_path = generate_pdf_report(bundle, charts)
        except Exception as e:
            logger.error(f"[report_generator] PDF generation failed: {e}", exc_info=True)

        return {
            "bundle": bundle,
            "excel_report": excel_path,
            "pdf_report": pdf_path,
            "charts": charts,
        }
