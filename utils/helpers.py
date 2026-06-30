"""
StockSense AI — Formatting & Display Helpers
Provides consistent number formatting, color coding, and rating helpers.
"""

from __future__ import annotations


# ── Number Formatting ──────────────────────────────────────────────────────────

def fmt_large(value: float | int | None, currency: str = "$") -> str:
    """Format large numbers with T/B/M suffix. e.g. 3_200_000_000_000 → '$3.20T'"""
    if value is None:
        return "N/A"
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "N/A"

    if abs(v) >= 1e12:
        return f"{currency}{v / 1e12:.2f}T"
    if abs(v) >= 1e9:
        return f"{currency}{v / 1e9:.2f}B"
    if abs(v) >= 1e6:
        return f"{currency}{v / 1e6:.2f}M"
    if abs(v) >= 1e3:
        return f"{currency}{v / 1e3:.2f}K"
    return f"{currency}{v:,.2f}"


def fmt_pct(value: float | None, decimals: int = 2) -> str:
    """Format a percentage. e.g. 15.234 → '15.23%'"""
    if value is None:
        return "N/A"
    try:
        return f"{float(value):.{decimals}f}%"
    except (TypeError, ValueError):
        return "N/A"


def fmt_ratio(value: float | None, decimals: int = 2) -> str:
    """Format a ratio/multiple. e.g. 25.4 → '25.40x'"""
    if value is None:
        return "N/A"
    try:
        return f"{float(value):.{decimals}f}x"
    except (TypeError, ValueError):
        return "N/A"


def fmt_price(value: float | None, currency: str = "$") -> str:
    """Format a price with 2 decimal places."""
    if value is None:
        return "N/A"
    try:
        return f"{currency}{float(value):,.2f}"
    except (TypeError, ValueError):
        return "N/A"


def fmt_volume(value: float | int | None) -> str:
    """Format volume without currency symbol."""
    return fmt_large(value, currency="")


# ── Rating Helpers ─────────────────────────────────────────────────────────────

def score_to_rating(score: int) -> str:
    """Convert 0-100 score to a human-readable rating label."""
    if score >= 80:
        return "Excellent"
    elif score >= 65:
        return "Good"
    elif score >= 50:
        return "Fair"
    elif score >= 35:
        return "Poor"
    return "Very Poor"


def score_to_color(score: int) -> str:
    """Return a Rich colour string for a given health score."""
    if score >= 80:
        return "bright_green"
    elif score >= 65:
        return "green"
    elif score >= 50:
        return "yellow"
    elif score >= 35:
        return "orange3"
    return "red"


def value_to_color(value: float | None, good_above: float | None = None,
                   bad_below: float | None = None) -> str:
    """Generic good/bad colour helper for metric cells."""
    if value is None:
        return "white"
    if good_above is not None and value >= good_above:
        return "bright_green"
    if bad_below is not None and value < bad_below:
        return "red"
    return "yellow"


def sentiment_to_color(sentiment: str) -> str:
    mapping = {"Positive": "bright_green", "Negative": "red", "Neutral": "yellow"}
    return mapping.get(sentiment, "white")


def trend_to_color(trend: str) -> str:
    if "Bullish" in trend:
        return "bright_green"
    if "Bearish" in trend:
        return "red"
    return "yellow"


def risk_to_color(risk: str) -> str:
    mapping = {"Low": "bright_green", "Moderate": "yellow", "High": "red"}
    return mapping.get(risk, "white")
