"""
StockSense AI — Analytics Database Schema
Creates the relational tables used for SQL analysis and Tableau exports.
Separate from the pickle-based cache — this is a proper normalised schema.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from config.settings import BASE_DIR

# Path to the analytics DB (separate from cache DB)
ANALYTICS_DB = BASE_DIR / "data" / "analytics.db"


CREATE_COMPANIES = """
CREATE TABLE IF NOT EXISTS companies (
    ticker          TEXT PRIMARY KEY,
    company_name    TEXT NOT NULL,
    sector          TEXT DEFAULT 'Unknown',
    industry        TEXT DEFAULT 'Unknown',
    country         TEXT DEFAULT 'Unknown',
    exchange        TEXT DEFAULT 'Unknown',
    market_cap      REAL,
    employees       INTEGER,
    website         TEXT,
    description     TEXT,
    last_updated    TEXT NOT NULL
);
"""

CREATE_PRICE_HISTORY = """
CREATE TABLE IF NOT EXISTS price_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker      TEXT    NOT NULL,
    date        TEXT    NOT NULL,
    open        REAL,
    high        REAL,
    low         REAL,
    close       REAL    NOT NULL,
    volume      INTEGER,
    FOREIGN KEY (ticker) REFERENCES companies(ticker) ON DELETE CASCADE,
    UNIQUE (ticker, date)
);
"""

CREATE_FINANCIAL_RATIOS = """
CREATE TABLE IF NOT EXISTS financial_ratios (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker              TEXT    NOT NULL,
    report_date         TEXT    NOT NULL,
    pe_ratio            REAL,
    forward_pe          REAL,
    pb_ratio            REAL,
    peg_ratio           REAL,
    ev_ebitda           REAL,
    price_sales         REAL,
    gross_margin        REAL,
    operating_margin    REAL,
    net_margin          REAL,
    roe                 REAL,
    roa                 REAL,
    current_ratio       REAL,
    quick_ratio         REAL,
    debt_to_equity      REAL,
    interest_coverage   REAL,
    dividend_yield      REAL,
    payout_ratio        REAL,
    beta                REAL,
    revenue_growth_yoy  REAL,
    earnings_growth_yoy REAL,
    fcf_growth_yoy      REAL,
    revenue_cagr_3y     REAL,
    free_cashflow       REAL,
    total_revenue       REAL,
    FOREIGN KEY (ticker) REFERENCES companies(ticker) ON DELETE CASCADE,
    UNIQUE (ticker, report_date)
);
"""

CREATE_HEALTH_SCORES = """
CREATE TABLE IF NOT EXISTS health_scores (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker                  TEXT    NOT NULL,
    computed_date           TEXT    NOT NULL,
    overall_score           INTEGER NOT NULL,
    rating                  TEXT    NOT NULL,
    profitability_score     INTEGER,
    financial_strength_score INTEGER,
    growth_score            INTEGER,
    valuation_score         INTEGER,
    risk_score              INTEGER,
    momentum_score          INTEGER,
    cash_flow_score         INTEGER,
    FOREIGN KEY (ticker) REFERENCES companies(ticker) ON DELETE CASCADE,
    UNIQUE (ticker, computed_date)
);
"""

CREATE_TECHNICAL_INDICATORS = """
CREATE TABLE IF NOT EXISTS technical_indicators (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker          TEXT    NOT NULL,
    snapshot_date   TEXT    NOT NULL,
    rsi             REAL,
    macd            REAL,
    macd_signal     REAL,
    macd_histogram  REAL,
    sma_20          REAL,
    sma_50          REAL,
    sma_200         REAL,
    ema_12          REAL,
    ema_26          REAL,
    bb_upper        REAL,
    bb_lower        REAL,
    bb_pct_b        REAL,
    atr             REAL,
    adx             REAL,
    support         REAL,
    resistance      REAL,
    volume_trend    TEXT,
    trend           TEXT,
    rsi_signal      TEXT,
    macd_signal_str TEXT,
    FOREIGN KEY (ticker) REFERENCES companies(ticker) ON DELETE CASCADE,
    UNIQUE (ticker, snapshot_date)
);
"""

ALL_TABLES = [
    CREATE_COMPANIES,
    CREATE_PRICE_HISTORY,
    CREATE_FINANCIAL_RATIOS,
    CREATE_HEALTH_SCORES,
    CREATE_TECHNICAL_INDICATORS,
]

# Useful indexes for JOIN / GROUP BY performance
CREATE_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_price_ticker_date   ON price_history(ticker, date);
CREATE INDEX IF NOT EXISTS idx_ratios_ticker_date  ON financial_ratios(ticker, report_date);
CREATE INDEX IF NOT EXISTS idx_scores_ticker_date  ON health_scores(ticker, computed_date);
CREATE INDEX IF NOT EXISTS idx_tech_ticker_date    ON technical_indicators(ticker, snapshot_date);
"""


def init_db(db_path: Path = ANALYTICS_DB) -> sqlite3.Connection:
    """Create all tables and indexes. Returns an open connection."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")   # Better concurrency
    for ddl in ALL_TABLES:
        conn.execute(ddl)
    for stmt in CREATE_INDEXES.strip().split("\n"):
        if stmt.strip():
            conn.execute(stmt.strip())
    conn.commit()
    return conn


def get_connection(db_path: Path = ANALYTICS_DB) -> sqlite3.Connection:
    """Return a connection to the analytics DB (tables must already exist)."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row   # Allows dict-style access
    return conn
