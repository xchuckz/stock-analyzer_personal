"""
StockSense AI — Analytics DB Manager
Insert, upsert, and query helpers that sit on top of schema.py.
All writes use INSERT OR REPLACE / INSERT OR IGNORE for idempotency.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, date
from pathlib import Path
from typing import Optional

import pandas as pd

from app.database.schema import ANALYTICS_DB, init_db, get_connection
from utils.logger import logger


class DBManager:
    """
    Write-side interface for the analytics DB.
    Call DBManager() once; it creates all tables on first run.
    """

    def __init__(self, db_path: Path = ANALYTICS_DB):
        self.db_path = db_path
        self.conn = init_db(db_path)

    def close(self) -> None:
        self.conn.close()

    # ── Companies ──────────────────────────────────────────────────────────────

    def upsert_company(self, company_info: dict) -> None:
        sql = """
        INSERT OR REPLACE INTO companies
            (ticker, company_name, sector, industry, country, exchange,
             market_cap, employees, website, description, last_updated)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        self.conn.execute(sql, (
            company_info.get("ticker", ""),
            company_info.get("company_name", "N/A"),
            company_info.get("sector", "Unknown"),
            company_info.get("industry", "Unknown"),
            company_info.get("country", "Unknown"),
            company_info.get("exchange", "Unknown"),
            company_info.get("market_cap"),
            _safe_int(company_info.get("employees")),
            company_info.get("website"),
            (company_info.get("description") or "")[:500],
            datetime.now().isoformat(timespec="seconds"),
        ))
        self.conn.commit()
        logger.debug(f"[db] Upserted company: {company_info.get('ticker')}")

    # ── Price History ──────────────────────────────────────────────────────────

    def insert_price_history(self, ticker: str, prices_df: pd.DataFrame) -> int:
        """Bulk-insert OHLCV rows. Returns number of rows inserted."""
        if prices_df is None or prices_df.empty:
            return 0

        rows = []
        for idx, row in prices_df.iterrows():
            dt = idx.date() if hasattr(idx, "date") else str(idx)
            rows.append((
                ticker,
                str(dt),
                _safe_float(row.get("Open")),
                _safe_float(row.get("High")),
                _safe_float(row.get("Low")),
                _safe_float(row.get("Close")),
                _safe_int(row.get("Volume")),
            ))

        self.conn.executemany(
            """
            INSERT OR IGNORE INTO price_history
                (ticker, date, open, high, low, close, volume)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        self.conn.commit()
        logger.debug(f"[db] Inserted {len(rows)} price rows for {ticker}")
        return len(rows)

    # ── Financial Ratios ───────────────────────────────────────────────────────

    def upsert_financial_ratios(
        self, ticker: str, fin: dict, growth: dict, market: dict, val: dict | None = None
    ) -> None:
        prof = fin.get("profitability", {})
        liq  = fin.get("liquidity", {})
        debt = fin.get("debt", {})
        val  = val or {}
        today = datetime.now().strftime("%Y-%m-%d")

        sql = """
        INSERT OR REPLACE INTO financial_ratios
            (ticker, report_date,
             pe_ratio, forward_pe, pb_ratio, peg_ratio, ev_ebitda, price_sales,
             gross_margin, operating_margin, net_margin, roe, roa,
             current_ratio, quick_ratio, debt_to_equity, interest_coverage,
             dividend_yield, payout_ratio, beta,
             revenue_growth_yoy, earnings_growth_yoy, fcf_growth_yoy,
             revenue_cagr_3y, free_cashflow, total_revenue)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        self.conn.execute(sql, (
            ticker, today,
            val.get("pe_ratio"),           # from ValuationAnalyzer output
            val.get("forward_pe"),
            val.get("pb_ratio"),
            val.get("peg_ratio"),
            val.get("ev_ebitda"),
            val.get("price_sales"),
            prof.get("gross_margin"),
            prof.get("operating_margin"),
            prof.get("net_margin"),
            prof.get("roe"),
            prof.get("roa"),
            liq.get("current_ratio"),
            liq.get("quick_ratio"),
            debt.get("debt_to_equity"),
            debt.get("interest_coverage"),
            market.get("dividend_yield"),  # from market_data collector
            market.get("payout_ratio"),
            market.get("beta"),
            growth.get("revenue_growth_yoy"),
            growth.get("earnings_growth_yoy"),
            growth.get("fcf_growth_yoy"),
            growth.get("revenue_cagr_3y"),
            growth.get("fcf_current"),
            growth.get("total_revenue"),
        ))
        self.conn.commit()
        logger.debug(f"[db] Upserted financial ratios for {ticker}")

    # ── Health Scores ──────────────────────────────────────────────────────────

    def upsert_health_score(self, ticker: str, hs: dict) -> None:
        today = datetime.now().strftime("%Y-%m-%d")
        cats  = hs.get("category_scores", {})

        sql = """
        INSERT OR REPLACE INTO health_scores
            (ticker, computed_date, overall_score, rating,
             profitability_score, financial_strength_score, growth_score,
             valuation_score, risk_score, momentum_score, cash_flow_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        self.conn.execute(sql, (
            ticker, today,
            hs.get("overall", 0),
            hs.get("rating", "N/A"),
            cats.get("profitability"),
            cats.get("financial_strength"),
            cats.get("growth"),
            cats.get("valuation"),
            cats.get("risk"),
            cats.get("momentum"),
            cats.get("cash_flow"),
        ))
        self.conn.commit()
        logger.debug(f"[db] Upserted health score for {ticker}")

    # ── Technical Indicators ───────────────────────────────────────────────────

    def upsert_technical_indicators(self, ticker: str, tech: dict) -> None:
        today = datetime.now().strftime("%Y-%m-%d")

        sql = """
        INSERT OR REPLACE INTO technical_indicators
            (ticker, snapshot_date,
             rsi, macd, macd_signal, macd_histogram,
             sma_20, sma_50, sma_200, ema_12, ema_26,
             bb_upper, bb_lower, bb_pct_b, atr, adx,
             support, resistance, volume_trend, trend,
             rsi_signal, macd_signal_str)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        self.conn.execute(sql, (
            ticker, today,
            tech.get("rsi"),
            tech.get("macd"),
            tech.get("macd_signal"),
            tech.get("macd_histogram"),
            tech.get("sma_20"),
            tech.get("sma_50"),
            tech.get("sma_200"),
            tech.get("ema_12"),
            tech.get("ema_26"),
            tech.get("bb_upper"),
            tech.get("bb_lower"),
            tech.get("bb_pct_b"),
            tech.get("atr"),
            tech.get("adx"),
            tech.get("support"),
            tech.get("resistance"),
            tech.get("volume_trend"),
            tech.get("trend"),
            tech.get("rsi_signal"),
            tech.get("macd_signal_str"),
        ))
        self.conn.commit()
        logger.debug(f"[db] Upserted technical indicators for {ticker}")

    # ── Utility Reads ──────────────────────────────────────────────────────────

    def ticker_exists(self, ticker: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM companies WHERE ticker = ?", (ticker,)
        ).fetchone()
        return row is not None

    def get_all_tickers(self) -> list[str]:
        rows = self.conn.execute("SELECT ticker FROM companies ORDER BY ticker").fetchall()
        return [r[0] for r in rows]


# ── Helpers ────────────────────────────────────────────────────────────────────

def _safe_float(v) -> Optional[float]:
    try:
        f = float(v)
        return None if (f != f) else f   # NaN check
    except (TypeError, ValueError):
        return None


def _safe_int(v) -> Optional[int]:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None
