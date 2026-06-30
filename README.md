# StockSense AI

A production-grade, 100% free and offline-capable stock analysis platform designed to explain, analyze, and educate. StockSense AI collects financial and market data from Yahoo Finance, computes core valuation, financial, growth, and technical metrics, classifies news sentiment using VADER, and outputs rich terminal reports along with formatted Excel workbooks and professional PDF reports.

## System Architecture

```
                 User Input
                     │
                     ▼
         Company Name / Stock Symbol
                     │
                     ▼
           Search & Validation Engine
                     │
                     ▼
              Data Collection Layer
                     │
     ┌───────────────┼────────────────┐
     │               │                │
     ▼               ▼                ▼
 Yahoo Finance   News Sources   Market Metadata
     │
     ▼
        Raw Financial & Market Data
                     │
                     ▼
          Data Cleaning & Processing
                     │
                     ▼
             Analysis Engine
     ┌──────────┬──────────┬──────────┐
     │          │          │          │
 Financial   Technical   Risk     AI Explanation
 Analysis    Analysis   Analysis    Engine
     │          │          │          │
     └──────────┴──────────┴──────────┘
                     │
                     ▼
            Stock Health Score
                     │
                     ▼
          Report Generation Engine
      ┌──────────────┼──────────────┐
      │              │              │
      ▼              ▼              ▼
     Terminal      Excel Report    PDF Report
```

## Features

1. **Free & Offline First**: Zero subscription, API keys, or internet-based AI costs. Utilizes public APIs and rule-based template logic.
2. **Robust Company Search**: Automatically maps common names (e.g. `Apple`, `Reliance`) to their ticker symbols (`AAPL`, `RELIANCE.NS`) using a local database of 200+ companies.
3. **Comprehensive Financial Engine**: Calculates margins, return on equity (ROE/ROA), liquidity ratios (Current/Quick), debt-to-equity, and interest coverage.
4. **Technical Indicator Engine**: Computes moving averages (SMA/EMA), RSI, MACD, Bollinger Bands, ATR, ADX, Support/Resistance levels, and volume trends.
5. **Multi-Factor Health Score**: Generates a 0–100 overall score across 7 weighted dimensions.
6. **VADER Offline Sentiment**: Classifies news headlines as Positive, Neutral, or Negative using VADER Sentiment analysis.
7. **Educational AI Explanations**: Converts complex financial ratios and indicators into natural language summaries explaining the *why* behind the numbers. Never issues buy/sell recommendations.
8. **Professional Reports**: Automatically generates rich-coloured terminal output, a multi-sheet structured Excel workbook, and a publication-quality PDF report with embedded charts.

## Installation

Ensure you have Python 3.8+ installed.

1. Clone or navigate to the project directory:
   ```bash
   cd stocksense-ai
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Analyze a stock by running:
```bash
python analyze.py AAPL
```
or search by company name:
```bash
python analyze.py "Apple"
```
or run with Indian exchange tickers:
```bash
python analyze.py RELIANCE.NS
```

If you don't provide arguments, the tool runs in interactive mode, prompting you to enter a company name or ticker symbol.

### Clearing cache
To invalidate or clear the local SQLite cache database:
```bash
python analyze.py --clear-cache
```

## Testing

Run unit tests via `pytest`:
```bash
pytest tests/ -v
```

## Project Directory Structure

* **`config/`**: App settings and threshold constants.
* **`utils/`**: Shared formatter utilities and rich logger setup.
* **`app/`**: Core application codebase:
  * **`database/`**: Dataclasses and SQLite caching manager.
  * **`collectors/`**: Data crawlers for yfinance information, financials, news, and market data.
  * **`processors/`**: Sanitization, name-resolution, and transformation pipelines.
  * **`analysis/`**: Modules for technicals, financials, valuations, risk, health score, VADER, investor profiles, and educational explanations.
  * **`reports/`**: Excel (openpyxl), PDF (reportlab), Terminal (rich), and Chart (matplotlib) generators.
* **`exports/`**: Subdirectories for saved PDF, Excel, and JSON reports.
* **`tests/`**: Automated unit tests.

## Disclaimer

This project is created strictly for educational purposes and does not constitute financial advice. The recommendations, scores, and analysis generated are descriptive and educational, not predictive. Always consult a qualified professional before making investment decisions.
