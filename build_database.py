"""
StockSense AI — Database Population Script
==========================================
Fetches data for a curated list of stocks across sectors,
runs all analysis engines, and writes results into analytics.db.

Usage:
    python build_database.py               # runs all default tickers
    python build_database.py AAPL MSFT     # run specific tickers only

Tickers span 5 sectors (US + India) to produce meaningful GROUP BY results.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich import box

# ── Encoding safety on Windows ─────────────────────────────────────────────────
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from app.collectors.stock_collector import StockCollector
from app.processors.transformer import transform
from app.analysis.financial_analysis import FinancialAnalyzer
from app.analysis.technical_analysis import TechnicalAnalyzer
from app.analysis.valuation import ValuationAnalyzer
from app.analysis.growth_analysis import GrowthAnalyzer
from app.analysis.risk_analysis import RiskAnalyzer
from app.analysis.health_score import HealthScoreEngine
from app.analysis.sentiment import SentimentAnalyzer
from app.database.db_manager import DBManager
from utils.logger import logger

console = Console()

# ── Default ticker list (cross-sector for meaningful SQL GROUP BY) ─────────────
DEFAULT_TICKERS = [
    # Technology
    "AAPL",    # Apple
    "MSFT",    # Microsoft
    "NVDA",    # NVIDIA
    "GOOGL",   # Alphabet
    "META",    # Meta
    # Healthcare
    "JNJ",     # Johnson & Johnson
    "PFE",     # Pfizer
    "UNH",     # UnitedHealth
    # Finance
    "JPM",     # JPMorgan Chase
    "GS",      # Goldman Sachs
    "BAC",     # Bank of America
    # Consumer / Retail
    "AMZN",    # Amazon
    "WMT",     # Walmart
    # Energy
    "XOM",     # ExxonMobil
    "CVX",     # Chevron
    # Indian Market
    "RELIANCE.NS",  # Reliance Industries
    "TCS.NS",       # Tata Consultancy Services
    "INFY.NS",      # Infosys
    "HDFCBANK.NS",  # HDFC Bank
    "SBIN.NS",      # State Bank of India
]


def build_for_ticker(ticker: str, db: DBManager) -> dict:
    """
    Full pipeline for one ticker: collect → transform → analyse → store.
    Returns a status dict.
    """
    result = {"ticker": ticker, "status": "ok", "error": None}
    try:
        # 1. Collect
        collector = StockCollector(ticker, use_cache=True)
        raw = collector.collect_all()

        if not raw.get("company_info"):
            result.update({"status": "skip", "error": "No company info returned"})
            return result

        # 2. Transform
        data = transform(raw)

        ci      = data.get("company_info", {})
        fin_raw = data.get("financials", {})
        hist    = data.get("historical_prices")
        mkt     = data.get("market_data", {})

        # 3. Analysis engines
        fin   = FinancialAnalyzer(fin_raw, mkt).analyze()
        tech  = TechnicalAnalyzer(hist).analyze()
        val   = ValuationAnalyzer(fin_raw.get("info") or ci, mkt).analyze()
        grow  = GrowthAnalyzer(fin_raw, ci, mkt).analyze()
        risk  = RiskAnalyzer(hist, mkt, fin_raw).analyze()
        hs    = HealthScoreEngine(fin, tech, val, grow, risk).compute()

        # Merge valuation into a flat market dict for DB writes
        mkt_extended = {**mkt, **val}

        # 4. Store everything
        db.upsert_company({**ci, "ticker": ticker})
        if hist is not None and not hist.empty:
            db.insert_price_history(ticker, hist)
        db.upsert_financial_ratios(ticker, fin, grow, mkt, val=val)
        db.upsert_health_score(ticker, hs)
        db.upsert_technical_indicators(ticker, tech)

        result["score"] = hs.get("overall", 0)
        result["rating"] = hs.get("rating", "N/A")

    except Exception as e:
        logger.error(f"[build_db] Error processing {ticker}: {e}", exc_info=False)
        result.update({"status": "error", "error": str(e)})

    return result


def main(tickers: list[str]) -> None:
    console.print()
    console.rule("[bold bright_blue]StockSense AI — Database Builder[/bold bright_blue]")
    console.print(f"  [dim]Building analytics.db with {len(tickers)} tickers...[/dim]\n")

    db = DBManager()
    results = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(bar_width=30),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Processing tickers...", total=len(tickers))

        for ticker in tickers:
            progress.update(task, description=f"  Fetching {ticker:<18}")
            res = build_for_ticker(ticker, db)
            results.append(res)
            progress.advance(task)
            # Rate-limit: avoid hammering Yahoo Finance API
            time.sleep(1.5)

    db.close()

    # ── Summary Table ──────────────────────────────────────────────────────────
    console.print()
    table = Table(title="Build Summary", box=box.SIMPLE_HEAVY,
                  show_header=True, border_style="bright_blue")
    table.add_column("Ticker",  style="cyan",        width=18)
    table.add_column("Status",  justify="center",    width=8)
    table.add_column("Score",   justify="right",     width=8)
    table.add_column("Rating",  justify="center",    width=12)
    table.add_column("Notes",   style="dim",         width=35)

    ok = error = skip = 0
    for r in results:
        status = r["status"]
        if status == "ok":
            ok += 1
            color, icon = "bright_green", "✓"
        elif status == "skip":
            skip += 1
            color, icon = "yellow", "—"
        else:
            error += 1
            color, icon = "red", "✗"

        table.add_row(
            r["ticker"],
            f"[{color}]{icon} {status}[/{color}]",
            str(r.get("score", "")) if r.get("score") else "",
            r.get("rating", ""),
            r.get("error", "") or "",
        )

    console.print(table)
    console.print(f"\n  [bold green]Done.[/bold green]  "
                  f"OK: {ok}  |  Skipped: {skip}  |  Errors: {error}\n")
    console.rule(style="bright_blue")


if __name__ == "__main__":
    args = sys.argv[1:]
    tickers = [a.upper() for a in args] if args else DEFAULT_TICKERS
    main(tickers)
