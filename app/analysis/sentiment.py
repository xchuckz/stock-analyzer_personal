"""
StockSense AI — Sentiment Analysis Engine
Uses VADER (Valence Aware Dictionary and sEntiment Reasoner) to classify
news headlines as Positive / Neutral / Negative.
VADER is 100% offline — no API key required.
"""

from __future__ import annotations

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from utils.logger import logger


class SentimentAnalyzer:
    """
    Wraps VADER for finance-specific news sentiment.
    Returns per-article scores and an aggregate summary.
    """

    # VADER compound thresholds
    POSITIVE_THRESHOLD = 0.05
    NEGATIVE_THRESHOLD = -0.05

    def __init__(self):
        try:
            self.vader = SentimentIntensityAnalyzer()
            self._available = True
        except Exception as e:
            logger.error(f"[sentiment] VADER init failed: {e}")
            self._available = False

    # ── Public ─────────────────────────────────────────────────────────────────

    def analyze(self, news_items: list[dict]) -> dict:
        if not news_items:
            return self._empty_result()

        if not self._available:
            return self._empty_result(reason="VADER not available")

        scored = []
        for item in news_items:
            title = (item.get("title") or "").strip()
            if not title:
                continue

            scores = self.vader.polarity_scores(title)
            compound = scores["compound"]

            if compound >= self.POSITIVE_THRESHOLD:
                sentiment = "Positive"
            elif compound <= self.NEGATIVE_THRESHOLD:
                sentiment = "Negative"
            else:
                sentiment = "Neutral"

            scored.append({
                **item,
                "sentiment":      sentiment,
                "compound_score": round(compound, 4),
                "pos":            round(scores["pos"], 3),
                "neg":            round(scores["neg"], 3),
                "neu":            round(scores["neu"], 3),
            })

        positive = sum(1 for s in scored if s["sentiment"] == "Positive")
        negative = sum(1 for s in scored if s["sentiment"] == "Negative")
        neutral  = len(scored) - positive - negative

        total = len(scored) or 1
        avg_compound = sum(s["compound_score"] for s in scored) / total

        # Overall sentiment
        if positive > negative and positive > neutral:
            overall = "Positive"
        elif negative > positive and negative > neutral:
            overall = "Negative"
        else:
            overall = "Neutral"

        return {
            "overall":      overall,
            "positive":     positive,
            "neutral":      neutral,
            "negative":     negative,
            "total":        len(scored),
            "avg_compound": round(avg_compound, 4),
            "scored_news":  scored,
        }

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _empty_result(self, reason: str = "No news available") -> dict:
        return {
            "overall":      "Neutral",
            "positive":     0,
            "neutral":      0,
            "negative":     0,
            "total":        0,
            "avg_compound": 0.0,
            "scored_news":  [],
        }
