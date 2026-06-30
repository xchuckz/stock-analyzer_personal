"""
StockSense AI — Central Settings
All paths and configurable defaults live here.
"""

from pathlib import Path

# ── Project Paths ──────────────────────────────────────────────────────────────
BASE_DIR     = Path(__file__).parent.parent
CONFIG_DIR   = BASE_DIR / "config"
DATA_DIR     = BASE_DIR / "data"
EXPORTS_DIR  = BASE_DIR / "exports"
EXCEL_DIR    = EXPORTS_DIR / "excel"
PDF_DIR      = EXPORTS_DIR / "pdf"
JSON_DIR     = EXPORTS_DIR / "json"
CACHE_DIR    = DATA_DIR / "cache"
RAW_DIR      = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

TICKER_MAPPING_FILE = DATA_DIR / "ticker_mapping.json"
CACHE_DB_FILE       = CACHE_DIR / "stocksense_cache.db"

# Ensure export + cache directories exist at import time
for _dir in [EXCEL_DIR, PDF_DIR, JSON_DIR, CACHE_DIR, RAW_DIR, PROCESSED_DIR]:
    _dir.mkdir(parents=True, exist_ok=True)

# ── Cache ──────────────────────────────────────────────────────────────────────
CACHE_TTL_SECONDS = 3600   # 1 hour — avoids hammering Yahoo Finance

# ── Data Collection ────────────────────────────────────────────────────────────
HISTORICAL_PERIOD   = "2y"   # used for technical indicators (need 200-day SMA)
HISTORICAL_INTERVAL = "1d"
NEWS_LIMIT          = 10

# ── Supported Exchange Suffixes ────────────────────────────────────────────────
EXCHANGE_SUFFIXES = {
    "NSE": ".NS",   # National Stock Exchange, India
    "BSE": ".BO",   # Bombay Stock Exchange, India
}

# ── Report Branding ────────────────────────────────────────────────────────────
APP_NAME    = "StockSense AI"
APP_VERSION = "1.0.0"
DISCLAIMER  = (
    "This report is generated for educational purposes only and does not constitute "
    "financial advice. Always consult a qualified financial advisor before making "
    "investment decisions. Past performance does not guarantee future results."
)
