"""
StockSense AI — News Collector
Primary source: yfinance built-in news endpoint.
Fallback: Yahoo Finance RSS feed (no API key required).
"""

from __future__ import annotations

import time
import feedparser
import yfinance as yf

from config.settings import NEWS_LIMIT
from utils.logger import logger


def get_news(ticker: str, limit: int = NEWS_LIMIT) -> list[dict]:
    """
    Returns a list of news dicts with keys:
      title, publisher, link, published_ts, source
    """
    news_items: list[dict] = []

    # ── Primary: yfinance news ─────────────────────────────────────────────────
    try:
        stock = yf.Ticker(ticker)
        yf_news = stock.news or []

        for item in yf_news[:limit]:
            content = item.get("content", {})
            title = (
                content.get("title")
                or item.get("title")
                or ""
            )
            publisher = (
                content.get("provider", {}).get("displayName")
                or item.get("publisher")
                or "Yahoo Finance"
            )
            link = (
                content.get("canonicalUrl", {}).get("url")
                or item.get("link")
                or ""
            )
            pub_ts = (
                content.get("pubDate")
                or item.get("providerPublishTime")
                or 0
            )

            if title:
                news_items.append({
                    "title": title,
                    "publisher": publisher,
                    "link": link,
                    "published_ts": pub_ts,
                    "source": "yfinance",
                })

        logger.info(f"[news] Fetched {len(news_items)} articles via yfinance for {ticker}")

    except Exception as e:
        logger.warning(f"[news] yfinance news error for {ticker}: {e}")

    # ── Fallback: Yahoo Finance RSS ────────────────────────────────────────────
    if len(news_items) < 3:
        try:
            rss_url = (
                f"https://feeds.finance.yahoo.com/rss/2.0/headline"
                f"?s={ticker}&region=US&lang=en-US"
            )
            feed = feedparser.parse(rss_url)

            for entry in feed.entries[: max(0, limit - len(news_items))]:
                title = entry.get("title", "")
                if title and title not in [n["title"] for n in news_items]:
                    news_items.append({
                        "title": title,
                        "publisher": entry.get("author", "Yahoo Finance RSS"),
                        "link": entry.get("link", ""),
                        "published_ts": 0,
                        "source": "rss",
                    })

            logger.info(f"[news] RSS fallback added articles. Total: {len(news_items)}")

        except Exception as e:
            logger.warning(f"[news] RSS fallback error for {ticker}: {e}")

    return news_items[:limit]
