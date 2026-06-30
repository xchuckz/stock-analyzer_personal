"""
StockSense AI — Ticker Validator & Resolver
Resolves company names to valid ticker symbols using a local JSON mapping
plus lightweight yfinance validation. No external APIs required.
"""

from __future__ import annotations

import json
from pathlib import Path

import yfinance as yf

from config.settings import TICKER_MAPPING_FILE
from utils.logger import logger


class TickerValidator:
    """
    Resolves user input (company name or raw ticker) to a confirmed ticker symbol.

    Resolution order:
    1. Exact match in ticker_mapping.json  (e.g. "apple" → "AAPL")
    2. Partial / substring match in mapping
    3. Raw ticker validated directly via yfinance
    4. Ticker + ".NS" suffix for potential Indian stocks
    5. Ticker + ".BO" suffix for BSE stocks
    """

    def __init__(self):
        self.mapping: dict[str, str] = self._load_mapping()

    # ── Internal ───────────────────────────────────────────────────────────────

    def _load_mapping(self) -> dict[str, str]:
        try:
            with open(TICKER_MAPPING_FILE, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning(f"[validator] ticker_mapping.json not found at {TICKER_MAPPING_FILE}")
            return {}
        except json.JSONDecodeError as e:
            logger.error(f"[validator] Malformed ticker_mapping.json: {e}")
            return {}

    def _yf_validate(self, ticker: str) -> bool:
        """Return True if Yahoo Finance recognises this ticker."""
        try:
            info = yf.Ticker(ticker).info
            return bool(
                info.get("regularMarketPrice")
                or info.get("currentPrice")
                or info.get("previousClose")
            )
        except Exception:
            return False

    # ── Public API ─────────────────────────────────────────────────────────────

    def resolve(self, user_input: str) -> str:
        """
        Resolve user_input → valid ticker symbol.
        Raises ValueError if resolution fails.
        """
        cleaned_lower = user_input.strip().lower()
        cleaned_upper = user_input.strip().upper()

        logger.info(f"[validator] Resolving: '{user_input}'")

        # 1. Exact mapping match
        if cleaned_lower in self.mapping:
            ticker = self.mapping[cleaned_lower]
            logger.info(f"[validator] Exact match: '{user_input}' → '{ticker}'")
            return ticker

        # 2. Partial / substring mapping match
        matches = [
            (name, sym)
            for name, sym in self.mapping.items()
            if cleaned_lower in name or name in cleaned_lower
        ]
        if matches:
            # Pick the closest (shortest key first = most specific)
            best_name, ticker = min(matches, key=lambda x: len(x[0]))
            logger.info(f"[validator] Partial match: '{user_input}' → '{ticker}' (via '{best_name}')")
            return ticker

        # 3. Direct ticker validation
        if self._yf_validate(cleaned_upper):
            logger.info(f"[validator] Direct ticker confirmed: '{cleaned_upper}'")
            return cleaned_upper

        # 4. NSE suffix
        ns_ticker = f"{cleaned_upper}.NS"
        if self._yf_validate(ns_ticker):
            logger.info(f"[validator] NSE ticker confirmed: '{ns_ticker}'")
            return ns_ticker

        # 5. BSE suffix
        bo_ticker = f"{cleaned_upper}.BO"
        if self._yf_validate(bo_ticker):
            logger.info(f"[validator] BSE ticker confirmed: '{bo_ticker}'")
            return bo_ticker

        raise ValueError(
            f"Could not resolve '{user_input}' to a valid ticker symbol.\n"
            f"Try entering the exact ticker (e.g. AAPL, RELIANCE.NS)."
        )

    def is_indian_stock(self, ticker: str) -> bool:
        return ticker.endswith(".NS") or ticker.endswith(".BO")

    def get_currency_symbol(self, ticker: str) -> str:
        return "₹" if self.is_indian_stock(ticker) else "$"
