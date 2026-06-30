#!/usr/bin/env python
"""
StockSense AI — Command Line Interface
Main entry point for analyzing a stock.

Usage:
  python analyze.py AAPL
  python analyze.py "Apple Inc."
  python analyze.py --clear-cache
"""

from __future__ import annotations

import sys
from pathlib import Path

from config.settings import EXCEL_DIR, PDF_DIR, RAW_DIR
from utils.logger import logger
from app.processors.validator import TickerValidator
from app.processors.transformer import transform
from app.collectors.stock_collector import StockCollector
from app.reports.report_generator import ReportGenerator
from app.database.cache import CacheManager


def main() -> None:
    # Force UTF-8 encoding on standard output/error to prevent charmap/cp1252 crashes on Windows terminal
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

    # ── Handle Command Line Options ───────────────────────────────────────────
    args = sys.argv[1:]

    if "--clear-cache" in args:
        CacheManager().clear_all()
        print("Cache cleared successfully.")
        return

    # Check for help
    if "-h" in args or "--help" in args:
        print(__doc__)
        return

    # Determine input ticker or name
    if args:
        # Join multiple args in case user typed e.g. python analyze.py Apple Inc.
        user_input = " ".join([a for a in args if not a.startswith("-")])
    else:
        user_input = input("Enter Stock Symbol or Company Name (e.g., AAPL, Reliance, MSFT): ").strip()

    if not user_input:
        print("Error: No input provided. Exiting.")
        sys.exit(1)

    # ── 1. Resolve Ticker ──────────────────────────────────────────────────────
    validator = TickerValidator()
    try:
        ticker = validator.resolve(user_input)
    except ValueError as e:
        logger.error(str(e))
        sys.exit(1)

    # ── 2. Collect Data ────────────────────────────────────────────────────────
    collector = StockCollector(ticker, use_cache=True)
    raw_data = collector.collect_all()

    if not raw_data.get("company_info") or not raw_data.get("historical_prices") is not None:
        logger.error(f"Failed to fetch sufficient data for {ticker}. Aborting.")
        sys.exit(1)

    # ── 3. Transform Data ──────────────────────────────────────────────────────
    transformed_data = transform(raw_data)

    # ── 4. Generate Reports ────────────────────────────────────────────────────
    # Save chart images inside data/raw/ or similar temp directory so report builders can access them
    temp_chart_dir = RAW_DIR / "temp_charts"
    temp_chart_dir.mkdir(parents=True, exist_ok=True)

    generator = ReportGenerator(transformed_data, ticker)
    results = generator.generate_all(output_dir=temp_chart_dir)

    # ── 5. Output Summary ──────────────────────────────────────────────────────
    print("\n" + "=" * 52)
    print("            REPORT GENERATED SUCCESSFULLY")
    print("=" * 52)
    if results.get("excel_report"):
        print(f"Excel Report Saved: {results['excel_report'].resolve()}")
    if results.get("pdf_report"):
        print(f"PDF Report Saved:   {results['pdf_report'].resolve()}")
    print("=" * 52 + "\n")


if __name__ == "__main__":
    main()
