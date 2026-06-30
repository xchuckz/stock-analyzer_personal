"""
StockSense AI — Master Stock Collector
Orchestrates all sub-collectors and integrates the cache layer.
"""

from __future__ import annotations

from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn

from app.collectors.company_info import get_company_info
from app.collectors.financials import get_financials
from app.collectors.historical_prices import get_historical_prices
from app.collectors.news import get_news
from app.collectors.market_data import get_market_data
from app.database.cache import CacheManager
from utils.logger import logger


class StockCollector:
    """
    Single entry-point for all data collection.
    Checks cache first; fetches live data on cache miss.
    """

    def __init__(self, ticker: str, use_cache: bool = True):
        self.ticker = ticker.upper()
        self.use_cache = use_cache
        self.cache = CacheManager()

    def collect_all(self) -> dict:
        """Return a complete raw-data bundle for the given ticker."""

        # ── Cache check ────────────────────────────────────────────────────────
        if self.use_cache:
            cached = self.cache.get(self.ticker)
            if cached:
                return cached

        data: dict = {}

        steps = [
            ("Company Info",       lambda: get_company_info(self.ticker)),
            ("Financial Data",     lambda: get_financials(self.ticker)),
            ("Price History",      lambda: get_historical_prices(self.ticker)),
            ("News",               lambda: get_news(self.ticker)),
            ("Market Data",        lambda: get_market_data(self.ticker)),
        ]

        with Progress(
            SpinnerColumn(),
            TextColumn("[bold cyan]{task.description}"),
            BarColumn(),
            TimeElapsedColumn(),
            transient=True,
        ) as progress:
            task = progress.add_task("Fetching data...", total=len(steps))

            for label, fn in steps:
                progress.update(task, description=f"[bold cyan]Fetching {label}...")
                try:
                    key = label.lower().replace(" ", "_")
                    data[key] = fn()
                except Exception as e:
                    logger.warning(f"[collector] {label} failed for {self.ticker}: {e}")
                    data[label.lower().replace(" ", "_")] = {} if label != "Price History" else None
                finally:
                    progress.advance(task)

        # Normalise keys to match downstream expectations
        result = {
            "company_info":     data.get("company_info", {}),
            "financials":       data.get("financial_data", {}),
            "historical_prices": data.get("price_history", None),
            "news":             data.get("news", []),
            "market_data":      data.get("market_data", {}),
        }

        # ── Cache write ────────────────────────────────────────────────────────
        if self.use_cache:
            self.cache.set(self.ticker, result)

        logger.info(f"[collector] Data collection complete for {self.ticker}")
        return result
