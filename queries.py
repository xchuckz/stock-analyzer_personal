"""
StockSense AI — SQL Analytics Queries
======================================
Four production-grade queries against the analytics.db schema:

  Query 1 — Sector Health Scorecard
    JOIN companies + health_scores, GROUP BY sector
    Aggregates average/min/max score per dimension per sector.

  Query 2 — Valuation Trend Over Time
    JOIN companies + price_history + financial_ratios
    Monthly average close price alongside static P/E, P/B, EV/EBITDA.

  Query 3 — Technical Indicator Comparison (window function)
    JOIN companies + technical_indicators
    RANK() OVER (ORDER BY rsi) to find overbought/oversold stocks.

  Query 4 — Full Fundamental Comparison
    LEFT JOINs across all 4 tables for a single master comparison row per company.

All functions accept an optional sqlite3.Connection (defaults to analytics.db).
Each returns a pandas DataFrame ready for df.to_csv() export.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from app.database.schema import ANALYTICS_DB, get_connection
from utils.logger import logger


# ══════════════════════════════════════════════════════════════════════════════
# Query 1 — Sector Health Scorecard
# ══════════════════════════════════════════════════════════════════════════════

SECTOR_HEALTH_SQL = """
SELECT
    c.sector,
    COUNT(DISTINCT c.ticker)                    AS company_count,
    ROUND(AVG(hs.overall_score),         2)     AS avg_health_score,
    ROUND(MIN(hs.overall_score),         2)     AS min_health_score,
    ROUND(MAX(hs.overall_score),         2)     AS max_health_score,
    ROUND(AVG(hs.profitability_score),   2)     AS avg_profitability,
    ROUND(AVG(hs.financial_strength_score), 2)  AS avg_financial_strength,
    ROUND(AVG(hs.growth_score),          2)     AS avg_growth,
    ROUND(AVG(hs.valuation_score),       2)     AS avg_valuation,
    ROUND(AVG(hs.risk_score),            2)     AS avg_risk,
    ROUND(AVG(hs.momentum_score),        2)     AS avg_momentum,
    ROUND(AVG(hs.cash_flow_score),       2)     AS avg_cash_flow,
    -- Which rating appears most often in this sector
    (
        SELECT rating
        FROM health_scores hs2
        JOIN companies c2 ON c2.ticker = hs2.ticker
        WHERE c2.sector = c.sector
        GROUP BY rating
        ORDER BY COUNT(*) DESC
        LIMIT 1
    )                                           AS dominant_rating
FROM companies c
JOIN health_scores hs ON c.ticker = hs.ticker
GROUP BY c.sector
ORDER BY avg_health_score DESC;
"""


def query_sector_health(conn: sqlite3.Connection | None = None) -> pd.DataFrame:
    """
    Sector-level aggregation of all 7 health-score dimensions.
    Uses GROUP BY + correlated subquery for dominant_rating.
    """
    close = conn is None
    if conn is None:
        conn = get_connection()
    try:
        df = pd.read_sql_query(SECTOR_HEALTH_SQL, conn)
        logger.info(f"[queries] sector_health: {len(df)} rows returned")
        return df
    finally:
        if close:
            conn.close()


# ══════════════════════════════════════════════════════════════════════════════
# Query 2 — Valuation Trend Over Time
# ══════════════════════════════════════════════════════════════════════════════

VALUATION_TREND_SQL = """
SELECT
    c.ticker,
    c.company_name,
    c.sector,
    strftime('%Y-%m', ph.date)              AS year_month,
    ROUND(AVG(ph.close),          2)        AS avg_close_price,
    ROUND(AVG(ph.volume / 1e6),   2)        AS avg_volume_millions,
    -- Valuation ratios are static (one row per ticker today),
    -- so we repeat them alongside each monthly price point
    fr.pe_ratio,
    fr.pb_ratio,
    fr.ev_ebitda,
    fr.price_sales,
    fr.peg_ratio,
    fr.net_margin,
    fr.roe,
    -- Implied trailing earnings per share proxy: close / pe_ratio
    ROUND(ph.close / NULLIF(fr.pe_ratio, 0), 2) AS implied_eps
FROM companies      c
JOIN price_history  ph ON ph.ticker = c.ticker
LEFT JOIN financial_ratios fr
    ON fr.ticker = c.ticker
    -- Use the most recent ratio record for each ticker
    AND fr.report_date = (
        SELECT MAX(report_date)
        FROM financial_ratios
        WHERE ticker = c.ticker
    )
WHERE ph.close IS NOT NULL
GROUP BY c.ticker, year_month
ORDER BY c.ticker, year_month;
"""


def query_valuation_trend(conn: sqlite3.Connection | None = None) -> pd.DataFrame:
    """
    Monthly average close price per company with snapshot valuation ratios.
    JOIN: companies ⟕ price_history ⟕ financial_ratios (subquery for latest).
    """
    close = conn is None
    if conn is None:
        conn = get_connection()
    try:
        df = pd.read_sql_query(VALUATION_TREND_SQL, conn)
        logger.info(f"[queries] valuation_trend: {len(df)} rows returned")
        return df
    finally:
        if close:
            conn.close()


# ══════════════════════════════════════════════════════════════════════════════
# Query 3 — Technical Indicator Comparison with Window-Style Ranking
# ══════════════════════════════════════════════════════════════════════════════
# SQLite < 3.25 lacks OVER(), so we emulate rank with a correlated subquery.
# SQLite 3.25+ (bundled with Python 3.8+) supports actual window functions.

TECHNICAL_RANKING_SQL = """
WITH latest_tech AS (
    -- Take the most recent snapshot per ticker
    SELECT ti.*
    FROM technical_indicators ti
    WHERE ti.snapshot_date = (
        SELECT MAX(snapshot_date)
        FROM technical_indicators
        WHERE ticker = ti.ticker
    )
)
SELECT
    c.ticker,
    c.company_name,
    c.sector,
    lt.snapshot_date,
    lt.rsi,
    lt.macd,
    lt.macd_histogram,
    lt.sma_50,
    lt.sma_200,
    lt.atr,
    lt.adx,
    lt.trend,
    lt.rsi_signal,
    lt.macd_signal_str,
    lt.volume_trend,
    -- Window function: rank by RSI descending (most overbought first)
    RANK() OVER (ORDER BY lt.rsi DESC)                  AS rsi_rank,
    -- Rank by absolute MACD histogram (strongest momentum signal)
    RANK() OVER (ORDER BY ABS(lt.macd_histogram) DESC)  AS momentum_rank,
    -- Rank by ADX (strongest trend confirmation first)
    RANK() OVER (ORDER BY lt.adx DESC)                  AS trend_strength_rank,
    CASE
        WHEN lt.rsi > 70 THEN 'Overbought'
        WHEN lt.rsi < 30 THEN 'Oversold'
        ELSE 'Neutral'
    END                                                 AS rsi_zone,
    CASE
        WHEN lt.sma_50 > lt.sma_200 THEN 'Golden Cross'
        WHEN lt.sma_50 < lt.sma_200 THEN 'Death Cross'
        ELSE 'Aligned'
    END                                                 AS ma_crossover,
    -- Distance of current RSI from the midpoint (50) — indicates deviation
    ROUND(ABS(lt.rsi - 50), 2)                          AS rsi_deviation
FROM companies          c
JOIN latest_tech        lt ON lt.ticker = c.ticker
ORDER BY lt.rsi DESC;
"""


def query_technical_ranking(conn: sqlite3.Connection | None = None) -> pd.DataFrame:
    """
    Technical indicator comparison with RANK() window functions.
    Shows overbought/oversold classification and Golden/Death Cross detection.
    """
    close = conn is None
    if conn is None:
        conn = get_connection()
    try:
        df = pd.read_sql_query(TECHNICAL_RANKING_SQL, conn)
        logger.info(f"[queries] technical_ranking: {len(df)} rows returned")
        return df
    finally:
        if close:
            conn.close()


# ══════════════════════════════════════════════════════════════════════════════
# Query 4 — Master Fundamental Comparison (all tables joined)
# ══════════════════════════════════════════════════════════════════════════════

MASTER_COMPARISON_SQL = """
SELECT
    -- Identity
    c.ticker,
    c.company_name,
    c.sector,
    c.industry,
    c.country,
    ROUND(c.market_cap / 1e9, 2)            AS market_cap_billions,
    c.employees,

    -- Health Score
    hs.overall_score,
    hs.rating,
    hs.profitability_score,
    hs.financial_strength_score,
    hs.growth_score,
    hs.valuation_score,
    hs.risk_score,
    hs.momentum_score,
    hs.cash_flow_score,

    -- Valuation Ratios
    fr.pe_ratio,
    fr.pb_ratio,
    fr.peg_ratio,
    fr.ev_ebitda,
    fr.price_sales,

    -- Profitability
    fr.gross_margin,
    fr.net_margin,
    fr.roe,
    fr.roa,

    -- Financial Health
    fr.current_ratio,
    fr.debt_to_equity,
    fr.interest_coverage,
    fr.dividend_yield,
    fr.beta,

    -- Growth
    fr.revenue_growth_yoy,
    fr.earnings_growth_yoy,
    fr.fcf_growth_yoy,
    fr.revenue_cagr_3y,

    -- Technical (latest snapshot)
    ti.rsi,
    ti.macd,
    ti.adx,
    ti.trend,
    ti.rsi_signal,
    ti.macd_signal_str,
    CASE
        WHEN ti.sma_50 > ti.sma_200 THEN 'Above 200-SMA'
        WHEN ti.sma_50 < ti.sma_200 THEN 'Below 200-SMA'
        ELSE 'At 200-SMA'
    END                                     AS price_vs_200sma,

    -- Sector-level averages (correlated subquery for context)
    (
        SELECT ROUND(AVG(hs2.overall_score), 1)
        FROM health_scores hs2
        JOIN companies c2 ON c2.ticker = hs2.ticker
        WHERE c2.sector = c.sector
    )                                       AS sector_avg_health_score,

    -- Performance vs sector peer (deviation from sector average)
    ROUND(
        hs.overall_score -
        (
            SELECT AVG(hs3.overall_score)
            FROM health_scores hs3
            JOIN companies c3 ON c3.ticker = hs3.ticker
            WHERE c3.sector = c.sector
        ),
    1)                                      AS vs_sector_avg

FROM companies              c
LEFT JOIN health_scores     hs ON hs.ticker = c.ticker
LEFT JOIN financial_ratios  fr
    ON fr.ticker = c.ticker
    AND fr.report_date = (
        SELECT MAX(report_date)
        FROM financial_ratios
        WHERE ticker = c.ticker
    )
LEFT JOIN technical_indicators ti
    ON ti.ticker = c.ticker
    AND ti.snapshot_date = (
        SELECT MAX(snapshot_date)
        FROM technical_indicators
        WHERE ticker = c.ticker
    )
ORDER BY hs.overall_score DESC NULLS LAST;
"""


def query_master_comparison(conn: sqlite3.Connection | None = None) -> pd.DataFrame:
    """
    Full cross-table comparison: companies LEFT JOIN health_scores
    LEFT JOIN financial_ratios LEFT JOIN technical_indicators.
    Includes correlated subqueries for sector-average context.
    """
    close = conn is None
    if conn is None:
        conn = get_connection()
    try:
        df = pd.read_sql_query(MASTER_COMPARISON_SQL, conn)
        logger.info(f"[queries] master_comparison: {len(df)} rows returned")
        return df
    finally:
        if close:
            conn.close()


# ══════════════════════════════════════════════════════════════════════════════
# Quick CLI runner — prints row counts for all 4 queries
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")

    print("\n" + "=" * 60)
    print("   StockSense AI — Query Validation")
    print("=" * 60)

    conn = get_connection()

    queries = [
        ("Query 1 — Sector Health Scorecard",         query_sector_health),
        ("Query 2 — Valuation Trend Over Time",        query_valuation_trend),
        ("Query 3 — Technical Indicator Ranking",      query_technical_ranking),
        ("Query 4 — Master Fundamental Comparison",    query_master_comparison),
    ]

    for name, fn in queries:
        try:
            df = fn(conn)
            print(f"\n  {name}")
            print(f"  Rows: {len(df)}  |  Columns: {list(df.columns)[:6]} ...")
            print(df.head(3).to_string(index=False))
        except Exception as e:
            print(f"  ERROR: {e}")

    conn.close()
    print("\n" + "=" * 60 + "\n")
