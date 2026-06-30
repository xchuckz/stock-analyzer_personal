"""
StockSense AI — Validator Unit Tests
"""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock

from app.processors.validator import TickerValidator


@pytest.fixture
def mock_validator(mocker):
    # Mock ticker_mapping.json loading or modify mapping directly
    validator = TickerValidator()
    validator.mapping = {
        "apple": "AAPL",
        "microsoft": "MSFT",
        "reliance": "RELIANCE.NS",
        "tcs": "TCS.NS"
    }
    # Mock yfinance validate method to return True for known symbols and False for others
    def mock_yf(ticker: str) -> bool:
        known = {"AAPL", "MSFT", "RELIANCE.NS", "TCS.NS", "TSLA", "SBIN.NS", "INFY.BO"}
        return ticker in known

    mocker.patch.object(validator, "_yf_validate", side_effect=mock_yf)
    return validator


def test_resolve_exact_match(mock_validator):
    assert mock_validator.resolve("Apple") == "AAPL"
    assert mock_validator.resolve("reliance") == "RELIANCE.NS"


def test_resolve_partial_match(mock_validator):
    assert mock_validator.resolve("Microsoft Corp") == "MSFT"


def test_resolve_direct_ticker(mock_validator):
    assert mock_validator.resolve("TSLA") == "TSLA"


def test_resolve_indian_suffix(mock_validator):
    # SBIN exists in mock_yf under SBIN.NS
    assert mock_validator.resolve("SBIN") == "SBIN.NS"
    # INFY exists in mock_yf under INFY.BO
    assert mock_validator.resolve("INFY") == "INFY.BO"


def test_resolve_failure(mock_validator):
    with pytest.raises(ValueError):
        mock_validator.resolve("NonExistentCompany")


def test_is_indian_stock(mock_validator):
    assert mock_validator.is_indian_stock("RELIANCE.NS") is True
    assert mock_validator.is_indian_stock("INFY.BO") is True
    assert mock_validator.is_indian_stock("AAPL") is False


def test_get_currency_symbol(mock_validator):
    assert mock_validator.get_currency_symbol("RELIANCE.NS") == "₹"
    assert mock_validator.get_currency_symbol("AAPL") == "$"
