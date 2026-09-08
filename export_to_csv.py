"""
StockSense AI — CSV Export for Tableau
=======================================
Runs all 4 SQL queries against analytics.db and exports each result
to a CSV file under /tableau_data/.

Usage:
    python export_to_csv.py

Output files (ready to open in Tableau Public):
    tableau_data/sector_health.csv          — Query 1: sector averages
    tableau_data/valuation_trends.csv       — Query 2: monthly price + ratios
    tableau_data/indicator_comparison.csv   — Query 3: RSI/MACD ranking
    tableau_data/master_comparison.csv      — Query 4: full fundamental view
"""

from __future__ import annotations

import sys
from pathlib import Path
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import pandas as pd
from rich.console import Console
from rich.table import Table
from rich import box

from queries import (
    query_sector_health,
    query_valuation_trend,
    query_technical_ranking,
    query_master_comparison,
)
from app.database.schema import get_connection
from utils.logger import logger

console = Console()

TABLEAU_DIR = Path(__file__).parent / "tableau_data"
TABLEAU_DIR.mkdir(exist_ok=True)


def export_all() -> list[dict]:
    """Run all 4 queries, save to CSV, return export summary."""
    conn = get_connection()
    exports = []

    tasks = [
        {
            "name":     "Sector Health Scorecard",
            "fn":       query_sector_health,
            "filename": "sector_health.csv",
            "desc":     "AVG health score by sector — drives bar chart Sheet 1",
        },
        {
            "name":     "Valuation Trend Over Time",
            "fn":       query_valuation_trend,
            "filename": "valuation_trends.csv",
            "desc":     "Monthly avg close + P/E per company — drives line chart Sheet 2",
        },
        {
            "name":     "Technical Indicator Ranking",
            "fn":       query_technical_ranking,
            "filename": "indicator_comparison.csv",
            "desc":     "RSI/MACD/ADX with RANK() window — drives scatter/heatmap Sheet 3",
        },
        {
            "name":     "Master Fundamental Comparison",
            "fn":       query_master_comparison,
            "filename": "master_comparison.csv",
            "desc":     "Full 4-table LEFT JOIN — used as supplementary Tableau source",
        },
    ]

    for task in tasks:
        out = {
            "name": task["name"],
            "file": TABLEAU_DIR / task["filename"],
            "rows": 0,
            "cols": 0,
            "status": "ok",
            "error": None,
        }
        try:
            df = task["fn"](conn)
            out["rows"] = len(df)
            out["cols"] = len(df.columns)

            # Write CSV with UTF-8 BOM so Excel opens it correctly
            path = TABLEAU_DIR / task["filename"]
            df.to_csv(path, index=False, encoding="utf-8-sig")
            logger.info(f"[export] {task['filename']} — {len(df)} rows written")

        except Exception as e:
            out["status"] = "error"
            out["error"] = str(e)
            logger.error(f"[export] {task['name']} failed: {e}")

        exports.append(out)

    conn.close()
    return exports


def print_summary(exports: list[dict]) -> None:
    console.print()
    console.rule("[bold bright_blue]Tableau CSV Export Summary[/bold bright_blue]")

    table = Table(box=box.SIMPLE_HEAVY, show_header=True, border_style="bright_blue")
    table.add_column("Query",            style="cyan",       width=34)
    table.add_column("File",             style="dim",        width=28)
    table.add_column("Rows",             justify="right",    width=7)
    table.add_column("Cols",             justify="right",    width=7)
    table.add_column("Status",           justify="center",   width=8)

    for e in exports:
        status = e["status"]
        color  = "bright_green" if status == "ok" else "red"
        icon   = "✓" if status == "ok" else "✗"
        table.add_row(
            e["name"],
            e["file"].name,
            str(e["rows"]),
            str(e["cols"]),
            f"[{color}]{icon} {status}[/{color}]",
        )

    console.print(table)
    console.print(f"\n  [dim]Files saved to:[/dim] [bold]{TABLEAU_DIR.resolve()}[/bold]")
    console.print()

    # Tableau Quick-Start Guide
    console.print("  [bold yellow]Tableau Public Quick-Start[/bold yellow]")
    console.print("  ─────────────────────────────────────────────────")
    console.print("  1. Open Tableau Public Desktop")
    console.print("  2. Connect → Text File → select [bold]sector_health.csv[/bold]")
    console.print("     Relate/join valuation_trends.csv on 'sector' column")
    console.print("  3. Sheet 1 → Bar chart: sector vs avg_health_score")
    console.print("     (Color by dominant_rating, add filter on sector)")
    console.print("  4. Sheet 2 → Line chart: year_month vs avg_close_price")
    console.print("     (filter by ticker, overlay pe_ratio on dual-axis)")
    console.print("  5. Sheet 3 → Scatter: rsi (X) vs macd (Y)")
    console.print("     (Color by rsi_zone, size by adx, label with ticker)")
    console.print("  6. Dashboard → drag all 3 sheets, add sector filter")
    console.print("  7. Publish to Tableau Public (free account required)")
    console.print()
    console.rule(style="bright_blue")


if __name__ == "__main__":
    exports = export_all()
    print_summary(exports)
