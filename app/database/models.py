"""
StockSense AI — Data Models (Dataclasses)
Type-safe containers for data passed between layers.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CompanyInfo:
    ticker: str
    company_name: str
    sector: str = "N/A"
    industry: str = "N/A"
    description: str = "N/A"
    country: str = "N/A"
    website: str = "N/A"
    employees: Any = "N/A"
    currency: str = "USD"
    exchange: str = "N/A"
    market_cap: Optional[float] = None
    current_price: Optional[float] = None


@dataclass
class MarketData:
    dividend_yield: float = 0.0          # as percentage
    dividend_rate: float = 0.0
    payout_ratio: Optional[float] = None
    beta: Optional[float] = None
    week_52_high: Optional[float] = None
    week_52_low: Optional[float] = None
    avg_volume: Optional[float] = None
    shares_outstanding: Optional[float] = None
    short_ratio: Optional[float] = None


@dataclass
class RawStockData:
    """Aggregated raw data bundle passed between collection and processing layers."""
    company_info: dict = field(default_factory=dict)
    financials: dict = field(default_factory=dict)
    historical_prices: Any = None          # pd.DataFrame
    news: list = field(default_factory=list)
    market_data: dict = field(default_factory=dict)


@dataclass
class AnalysisBundle:
    """All analysis results bundled for report generation."""
    ticker: str
    company_info: dict = field(default_factory=dict)
    financial: dict = field(default_factory=dict)
    technical: dict = field(default_factory=dict)
    valuation: dict = field(default_factory=dict)
    growth: dict = field(default_factory=dict)
    risk: dict = field(default_factory=dict)
    health_score: dict = field(default_factory=dict)
    sentiment: dict = field(default_factory=dict)
    recommendation: dict = field(default_factory=dict)
    explanation: dict = field(default_factory=dict)
    news: list = field(default_factory=list)
    market_data: dict = field(default_factory=dict)
