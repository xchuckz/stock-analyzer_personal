"""
StockSense AI — Analysis Engine Unit Tests
"""

from __future__ import annotations

import pandas as pd
import numpy as np
import pytest

from app.analysis.financial_analysis import FinancialAnalyzer
from app.analysis.technical_analysis import TechnicalAnalyzer
from app.analysis.valuation import ValuationAnalyzer
from app.analysis.growth_analysis import GrowthAnalyzer
from app.analysis.risk_analysis import RiskAnalyzer
from app.analysis.health_score import HealthScoreEngine
from app.analysis.sentiment import SentimentAnalyzer


@pytest.fixture
def sample_financials():
    income_statement = pd.DataFrame(
        data={
            "2023": [100000, 25000, 30000, 2000],
            "2022": [90000, 20000, 25000, 2000],
            "2021": [80000, 15000, 18000, 2000],
            "2020": [70000, 10000, 12000, 2000],
        },
        index=["Total Revenue", "Net Income", "EBIT", "Interest Expense"]
    )
    balance_sheet = pd.DataFrame()
    cash_flow = pd.DataFrame(
        data={
            "2023": [30000],
            "2022": [25000],
            "2021": [20000],
            "2020": [15000],
        },
        index=["Free Cash Flow"]
    )

    info = {
        "grossMargins": 0.65,
        "operatingMargins": 0.30,
        "profitMargins": 0.25,
        "returnOnEquity": 0.22,
        "returnOnAssets": 0.12,
        "currentRatio": 2.1,
        "quickRatio": 1.5,
        "debtToEquity": 35.0,  # 35%
        "totalDebt": 50000,
        "totalCash": 80000,
        "trailingPE": 22.5,
        "priceToBook": 4.2,
        "pegRatio": 1.1,
        "enterpriseToEbitda": 14.2,
        "priceToSalesTrailing12Months": 5.0,
        "revenueGrowth": 0.11,
        "earningsGrowth": 0.25,
    }

    return {
        "info": info,
        "income_statement": income_statement,
        "balance_sheet": balance_sheet,
        "cash_flow": cash_flow,
    }


@pytest.fixture
def sample_market_data():
    return {
        "dividend_yield": 2.5,
        "dividend_rate": 2.0,
        "payout_ratio": 0.45,
        "beta": 1.15,
        "week_52_high": 150.0,
        "week_52_low": 100.0,
        "avg_volume": 1000000,
        "shares_outstanding": 10000000,
        "enterprise_value": 1200000,
        "ebitda": 90000,
        "free_cashflow": 30000,
        "operating_cashflow": 35000,
        "total_revenue": 100000,
    }


@pytest.fixture
def sample_prices():
    # 260 days of mock prices to satisfy moving average lookbacks (need >200 days)
    np.random.seed(42)
    dates = pd.date_range(end="2026-06-28", periods=260)
    
    # Generate simple trending price series starting at 100
    close = [100.0]
    for _ in range(259):
        close.append(close[-1] * (1.0 + np.random.normal(0.0005, 0.01)))

    df = pd.DataFrame({
        "Open": close,
        "High": [c * 1.01 for c in close],
        "Low": [c * 0.99 for c in close],
        "Close": close,
        "Volume": [1000000 + int(np.random.normal(0, 100000)) for _ in close],
    }, index=dates)
    
    return df


# ── Tests ──────────────────────────────────────────────────────────────────────

def test_financial_analyzer(sample_financials, sample_market_data):
    analyzer = FinancialAnalyzer(sample_financials, sample_market_data)
    res = analyzer.analyze()

    assert res["profitability"]["gross_margin"] == 65.0
    assert res["profitability"]["roe"] == 22.0
    assert res["profitability"]["rating"] == "Excellent"

    assert res["liquidity"]["current_ratio"] == 2.1
    assert res["liquidity"]["rating"] == "Strong"

    assert res["debt"]["debt_to_equity"] == 0.35
    assert res["debt"]["interest_coverage"] == 15.0  # EBIT 30000 / Interest Expense 2000
    assert res["debt"]["rating"] == "Low"


def test_technical_analyzer(sample_prices):
    analyzer = TechnicalAnalyzer(sample_prices)
    res = analyzer.analyze()

    assert "error" not in res
    assert "rsi" in res
    assert "macd" in res
    assert "sma_50" in res
    assert "sma_200" in res
    assert res["rsi"] >= 0 and res["rsi"] <= 100
    assert res["trend"] in ["Bullish", "Bearish", "Moderately Bullish", "Moderately Bearish", "Neutral"]


def test_valuation_analyzer(sample_financials, sample_market_data):
    analyzer = ValuationAnalyzer(sample_financials["info"], sample_market_data)
    res = analyzer.analyze()

    assert res["pe_ratio"] == 22.5
    assert res["pb_ratio"] == 4.2
    assert res["peg_ratio"] == 1.1
    assert res["assessment"] in ["Undervalued", "Fair Value", "Slightly Overvalued", "Overvalued"]


def test_growth_analyzer(sample_financials, sample_market_data):
    analyzer = GrowthAnalyzer(sample_financials, sample_financials["info"], sample_market_data)
    res = analyzer.analyze()

    assert res["revenue_growth_yoy"] == 11.11  # (100k - 90k) / 90k * 100
    assert res["earnings_growth_yoy"] == 25.0  # (25k - 20k) / 20k * 100
    assert res["rating"] in ["Strong", "Moderate", "Stable", "Weak"]


def test_risk_analyzer(sample_prices, sample_market_data, sample_financials):
    analyzer = RiskAnalyzer(sample_prices, sample_market_data, sample_financials)
    res = analyzer.analyze()

    assert res["beta"] == 1.15
    assert res["volatility_30d"] > 0
    assert res["overall_risk_level"] in ["Low", "Moderate", "High"]


def test_health_score_engine(sample_financials, sample_market_data, sample_prices):
    fin = FinancialAnalyzer(sample_financials, sample_market_data).analyze()
    tech = TechnicalAnalyzer(sample_prices).analyze()
    val = ValuationAnalyzer(sample_financials["info"], sample_market_data).analyze()
    gro = GrowthAnalyzer(sample_financials, sample_financials["info"], sample_market_data).analyze()
    risk = RiskAnalyzer(sample_prices, sample_market_data, sample_financials).analyze()

    engine = HealthScoreEngine(fin, tech, val, gro, risk)
    score_res = engine.compute()

    assert score_res["overall"] >= 0 and score_res["overall"] <= 100
    assert score_res["rating"] in ["Excellent", "Good", "Fair", "Poor", "Very Poor"]


def test_sentiment_analyzer():
    analyzer = SentimentAnalyzer()
    news = [
        {"title": "Stock rallies to all-time high on record profits", "publisher": "Reuters"},
        {"title": "Market crash looms as interest rates spike", "publisher": "Bloomberg"},
        {"title": "Company files routine quarterly paperwork", "publisher": "SEC"},
    ]
    res = analyzer.analyze(news)

    assert res["total"] == 3
    assert res["positive"] == 1
    assert res["negative"] == 1
    assert res["neutral"] == 1
    assert res["overall"] in ["Positive", "Negative", "Neutral"]
