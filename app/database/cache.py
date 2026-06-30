"""
StockSense AI — SQLite Cache Manager
Avoids re-fetching Yahoo Finance data within the TTL window.
Data is serialised with pickle and stored in a local SQLite DB.
"""

from __future__ import annotations

import sqlite3
import pickle
import time
import hashlib
from pathlib import Path

from config.settings import CACHE_DB_FILE, CACHE_TTL_SECONDS
from utils.logger import logger


class CacheManager:
    """Thread-safe, file-backed cache using SQLite + pickle."""

    def __init__(self, db_path: Path = CACHE_DB_FILE, ttl: int = CACHE_TTL_SECONDS):
        self.db_path = db_path
        self.ttl = ttl
        self._init_db()

    # ── Internal ───────────────────────────────────────────────────────────────

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS cache (
                    key       TEXT PRIMARY KEY,
                    value     BLOB NOT NULL,
                    cached_at REAL NOT NULL
                )
                """
            )
            conn.commit()

    def _key(self, ticker: str) -> str:
        return hashlib.md5(ticker.upper().encode()).hexdigest()

    # ── Public API ─────────────────────────────────────────────────────────────

    def get(self, ticker: str) -> dict | None:
        """Return cached data if it exists and hasn't expired."""
        key = self._key(ticker)
        try:
            with sqlite3.connect(self.db_path) as conn:
                row = conn.execute(
                    "SELECT value, cached_at FROM cache WHERE key = ?", (key,)
                ).fetchone()

            if row is None:
                return None

            value_blob, cached_at = row
            age = time.time() - cached_at

            if age > self.ttl:
                logger.debug(f"Cache expired for {ticker} (age={age:.0f}s)")
                return None

            logger.info(f"[Cache HIT] {ticker} — cached {age:.0f}s ago")
            return pickle.loads(value_blob)

        except Exception as e:
            logger.warning(f"Cache read error for {ticker}: {e}")
            return None

    def set(self, ticker: str, data: dict) -> None:
        """Serialise and store data in the cache."""
        key = self._key(ticker)
        try:
            blob = pickle.dumps(data)
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO cache (key, value, cached_at)
                    VALUES (?, ?, ?)
                    """,
                    (key, blob, time.time()),
                )
                conn.commit()
            logger.debug(f"[Cache SET] {ticker}")
        except Exception as e:
            logger.warning(f"Cache write error for {ticker}: {e}")

    def invalidate(self, ticker: str) -> None:
        """Force-remove a ticker from the cache."""
        key = self._key(ticker)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM cache WHERE key = ?", (key,))
            conn.commit()
        logger.info(f"Cache invalidated for {ticker}")

    def clear_all(self) -> None:
        """Wipe the entire cache table."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM cache")
            conn.commit()
        logger.info("Cache cleared")
