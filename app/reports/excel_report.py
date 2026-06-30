"""
StockSense AI — Excel Report Generator
Produces a multi-sheet, formatted workbook using openpyxl.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter
from openpyxl.drawing.image import Image as XLImage
from openpyxl.chart import BarChart, Reference

from config.settings import EXCEL_DIR, APP_NAME, DISCLAIMER
from utils.helpers import fmt_large, fmt_pct, fmt_ratio, fmt_price
from utils.logger import logger

# ── Colour Palette ─────────────────────────────────────────────────────────────
BG_DARK      = "1A1A2E"
BG_MID       = "16213E"
BG_ACCENT    = "0F3460"
TEXT_WHITE   = "FFFFFF"
TEXT_LIGHT   = "E0E0E0"
TEXT_DIM     = "A0A0A0"
GREEN_HEX    = "06D6A0"
RED_HEX      = "E94560"
YELLOW_HEX   = "FFD166"
BLUE_HEX     = "118AB2"
HEADER_BLUE  = "0F3460"


def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def _font(bold=False, size=10, color=TEXT_WHITE, italic=False) -> Font:
    return Font(bold=bold, size=size, color=color, italic=italic,
                name="Calibri")


def _border() -> Border:
    side = Side(style="thin", color="2A2A4A")
    return Border(left=side, right=side, top=side, bottom=side)


def _align(horizontal="left", vertical="center", wrap=False) -> Alignment:
    return Alignment(horizontal=horizontal, vertical=vertical, wrap_text=wrap)


def _header_row(ws, row: int, values: list, widths: list | None = None) -> None:
    """Write a dark-background header row."""
    for col, val in enumerate(values, 1):
        cell = ws.cell(row=row, column=col, value=val)
        cell.font      = _font(bold=True, size=10)
        cell.fill      = _fill(HEADER_BLUE)
        cell.alignment = _align(horizontal="center")
        cell.border    = _border()
    if widths:
        for col, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(col)].width = w


def _data_row(ws, row: int, values: list, alt: bool = False) -> None:
    bg = "1E1E3A" if alt else "16213E"
    for col, val in enumerate(values, 1):
        cell = ws.cell(row=row, column=col, value=val)
        cell.font      = _font(size=10, color=TEXT_LIGHT)
        cell.fill      = _fill(bg)
        cell.alignment = _align(wrap=True)
        cell.border    = _border()


def _section_title(ws, row: int, title: str, ncols: int = 4) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    cell = ws.cell(row=row, column=1, value=title)
    cell.font      = _font(bold=True, size=12, color=YELLOW_HEX)
    cell.fill      = _fill(BG_ACCENT)
    cell.alignment = _align(horizontal="center")


# ── Main Entry ─────────────────────────────────────────────────────────────────

def generate_excel_report(bundle: dict, charts: dict) -> Path:
    """Generate and save the Excel workbook. Returns the file path."""
    ticker = bundle.get("ticker", "STOCK")
    ts     = datetime.now().strftime("%Y%m%d_%H%M%S")
    path   = EXCEL_DIR / f"{ticker}_report_{ts}.xlsx"

    wb = openpyxl.Workbook()
    wb.remove(wb.active)   # Remove default sheet

    # Build sheets
    _sheet_summary(wb, bundle)
    _sheet_financials(wb, bundle)
    _sheet_technical(wb, bundle)
    _sheet_valuation_growth(wb, bundle)
    _sheet_risk(wb, bundle)
    _sheet_news(wb, bundle)
    _sheet_explanation(wb, bundle)
    _sheet_charts(wb, bundle, charts)

    wb.save(path)
    logger.info(f"[excel] Saved: {path}")
    return path


# ── Sheets ─────────────────────────────────────────────────────────────────────

def _sheet_summary(wb: openpyxl.Workbook, bundle: dict) -> None:
    ws = wb.create_sheet("Summary")
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "0F3460"

    ticker = bundle.get("ticker", "N/A")
    ci     = bundle.get("company_info", {})
    hs     = bundle.get("health_score", {})
    rec    = bundle.get("recommendation", {})
    mkt    = bundle.get("market_data", {})
    currency = "₹" if ticker.endswith((".NS", ".BO")) else "$"

    # Title block
    ws.merge_cells("A1:F1")
    title_cell = ws["A1"]
    title_cell.value = f"  {APP_NAME}  —  Stock Analysis Report"
    title_cell.font  = _font(bold=True, size=16)
    title_cell.fill  = _fill(BG_DARK)
    title_cell.alignment = _align(horizontal="center")
    ws.row_dimensions[1].height = 36

    ws.merge_cells("A2:F2")
    sub = ws["A2"]
    sub.value = f"  {ci.get('company_name', ticker)}  ({ticker})  |  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    sub.font  = _font(size=10, color=TEXT_DIM, italic=True)
    sub.fill  = _fill(BG_DARK)
    sub.alignment = _align(horizontal="center")
    ws.row_dimensions[2].height = 20

    # ── Company Details ──────────────────────────────────────────────────────
    row = 4
    _section_title(ws, row, "Company Overview", ncols=4)
    row += 1
    fields = [
        ("Company",       ci.get("company_name", "N/A")),
        ("Ticker",        ticker),
        ("Current Price", fmt_price(ci.get("current_price"), currency)),
        ("Market Cap",    fmt_large(ci.get("market_cap"), currency)),
        ("Sector",        ci.get("sector", "N/A")),
        ("Industry",      ci.get("industry", "N/A")),
        ("Country",       ci.get("country", "N/A")),
        ("Exchange",      ci.get("exchange", "N/A")),
        ("52W High",      fmt_price(mkt.get("week_52_high"), currency)),
        ("52W Low",       fmt_price(mkt.get("week_52_low"), currency)),
        ("Dividend Yield",fmt_pct(mkt.get("dividend_yield"))),
        ("Beta",          str(mkt.get("beta") or "N/A")),
    ]
    for i, (label, value) in enumerate(fields):
        _data_row(ws, row + i, [label, value, "", ""], alt=(i % 2 == 0))
    row += len(fields)

    # ── Health Score ─────────────────────────────────────────────────────────
    row += 1
    _section_title(ws, row, "Health Score", ncols=4)
    row += 1
    overall = hs.get("overall", 0)
    rating  = hs.get("rating", "N/A")
    _data_row(ws, row, ["Overall Score", f"{overall} / 100", rating, ""])
    row += 1
    cat = hs.get("category_scores", {})
    for i, (key, label) in enumerate([
        ("profitability",      "Profitability"),
        ("financial_strength", "Financial Strength"),
        ("growth",             "Growth"),
        ("valuation",          "Valuation"),
        ("risk",               "Risk"),
        ("momentum",           "Momentum"),
        ("cash_flow",          "Cash Flow"),
    ]):
        _data_row(ws, row, [label, f"{cat.get(key, 0)} / 100", "", ""], alt=(i % 2 == 0))
        row += 1

    # ── Investor Profile ─────────────────────────────────────────────────────
    row += 1
    _section_title(ws, row, "Investor Profile", ncols=4)
    row += 1
    for p in rec.get("suitable_for", []):
        _data_row(ws, row, ["✔ Suitable For", p, "", ""])
        row += 1
    for p in rec.get("not_suitable_for", []):
        _data_row(ws, row, ["✘ Less Suitable", p, "", ""])
        row += 1
    _data_row(ws, row, ["Suggested Horizon", rec.get("suggested_horizon", "Variable"), "", ""])
    row += 2

    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    disc = ws.cell(row=row, column=1, value=DISCLAIMER)
    disc.font      = _font(size=8, color=TEXT_DIM, italic=True)
    disc.fill      = _fill(BG_DARK)
    disc.alignment = _align(wrap=True)
    ws.row_dimensions[row].height = 40

    # Column widths
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 35
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 18


def _sheet_financials(wb: openpyxl.Workbook, bundle: dict) -> None:
    ws = wb.create_sheet("Financials")
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "06D6A0"

    fin  = bundle.get("financial", {})
    prof = fin.get("profitability", {})
    liq  = fin.get("liquidity", {})
    debt = fin.get("debt", {})
    ticker = bundle.get("ticker", "")
    currency = "₹" if ticker.endswith((".NS", ".BO")) else "$"

    row = 1
    ws.merge_cells("A1:D1")
    t = ws["A1"]
    t.value = "Financial Analysis"
    t.font  = _font(bold=True, size=14)
    t.fill  = _fill(BG_DARK)
    t.alignment = _align(horizontal="center")
    ws.row_dimensions[1].height = 30

    sections = [
        ("Profitability", [
            ("Gross Margin",     fmt_pct(prof.get("gross_margin"))),
            ("Operating Margin", fmt_pct(prof.get("operating_margin"))),
            ("Net Margin",       fmt_pct(prof.get("net_margin"))),
            ("ROE",              fmt_pct(prof.get("roe"))),
            ("ROA",              fmt_pct(prof.get("roa"))),
            ("Rating",           prof.get("rating", "N/A")),
        ]),
        ("Liquidity", [
            ("Current Ratio", fmt_ratio(liq.get("current_ratio"))),
            ("Quick Ratio",   fmt_ratio(liq.get("quick_ratio"))),
            ("Rating",        liq.get("rating", "N/A")),
        ]),
        ("Debt", [
            ("Debt / Equity",     fmt_ratio(debt.get("debt_to_equity"))),
            ("Interest Coverage", fmt_ratio(debt.get("interest_coverage"))),
            ("Total Debt",        fmt_large(debt.get("total_debt"), currency)),
            ("Total Cash",        fmt_large(debt.get("total_cash"), currency)),
            ("Net Debt",          fmt_large(debt.get("net_debt"), currency)),
            ("Rating",            debt.get("rating", "N/A")),
        ]),
    ]

    for section_name, rows in sections:
        row += 1
        _section_title(ws, row, section_name, ncols=4)
        row += 1
        _header_row(ws, row, ["Metric", "Value", "", ""])
        row += 1
        for i, (k, v) in enumerate(rows):
            _data_row(ws, row, [k, v, "", ""], alt=(i % 2 == 0))
            row += 1

    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 20


def _sheet_technical(wb: openpyxl.Workbook, bundle: dict) -> None:
    ws = wb.create_sheet("Technical")
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "E94560"

    tech = bundle.get("technical", {})
    ticker = bundle.get("ticker", "")
    currency = "₹" if ticker.endswith((".NS", ".BO")) else "$"

    ws.merge_cells("A1:D1")
    t = ws["A1"]
    t.value = "Technical Analysis"
    t.font  = _font(bold=True, size=14)
    t.fill  = _fill(BG_DARK)
    t.alignment = _align(horizontal="center")
    ws.row_dimensions[1].height = 30

    rows = [
        ("Trend",            tech.get("trend", "N/A")),
        ("RSI (14)",         f"{tech.get('rsi'):.2f}" if tech.get("rsi") else "N/A"),
        ("RSI Signal",       tech.get("rsi_signal", "N/A")),
        ("MACD",             f"{tech.get('macd'):.4f}" if tech.get("macd") else "N/A"),
        ("MACD Signal",      tech.get("macd_signal", "N/A")),
        ("MACD Signal",      tech.get("macd_signal_str", "N/A")),
        ("MACD Histogram",   f"{tech.get('macd_histogram'):.4f}" if tech.get("macd_histogram") else "N/A"),
        ("SMA 20",           fmt_price(tech.get("sma_20"), currency)),
        ("SMA 50",           fmt_price(tech.get("sma_50"), currency)),
        ("SMA 200",          fmt_price(tech.get("sma_200"), currency)),
        ("EMA 12",           fmt_price(tech.get("ema_12"), currency)),
        ("EMA 26",           fmt_price(tech.get("ema_26"), currency)),
        ("Bollinger Upper",  fmt_price(tech.get("bb_upper"), currency)),
        ("Bollinger Middle", fmt_price(tech.get("bb_middle"), currency)),
        ("Bollinger Lower",  fmt_price(tech.get("bb_lower"), currency)),
        ("ATR (14)",         f"{tech.get('atr'):.4f}" if tech.get("atr") else "N/A"),
        ("ADX (14)",         f"{tech.get('adx'):.2f}" if tech.get("adx") else "N/A"),
        ("Support",          fmt_price(tech.get("support"), currency)),
        ("Resistance",       fmt_price(tech.get("resistance"), currency)),
        ("Volume Trend",     tech.get("volume_trend", "N/A")),
        ("Price vs SMA50",   tech.get("price_vs_sma50", "N/A")),
        ("Price vs SMA200",  tech.get("price_vs_sma200", "N/A")),
    ]

    row = 2
    _header_row(ws, row, ["Indicator", "Value", "", ""])
    row += 1
    for i, (k, v) in enumerate(rows):
        _data_row(ws, row, [k, v, "", ""], alt=(i % 2 == 0))
        row += 1

    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 18


def _sheet_valuation_growth(wb: openpyxl.Workbook, bundle: dict) -> None:
    ws = wb.create_sheet("Valuation & Growth")
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "FFD166"

    val  = bundle.get("valuation", {})
    grow = bundle.get("growth", {})
    ticker = bundle.get("ticker", "")
    currency = "₹" if ticker.endswith((".NS", ".BO")) else "$"

    ws.merge_cells("A1:D1")
    t = ws["A1"]
    t.value = "Valuation & Growth"
    t.font  = _font(bold=True, size=14)
    t.fill  = _fill(BG_DARK)
    t.alignment = _align(horizontal="center")
    ws.row_dimensions[1].height = 30

    row = 2
    _section_title(ws, row, "Valuation", ncols=4)
    row += 1
    val_rows = [
        ("P/E Ratio (Trailing)", fmt_ratio(val.get("pe_ratio"))),
        ("P/E Ratio (Forward)",  fmt_ratio(val.get("forward_pe"))),
        ("P/B Ratio",            fmt_ratio(val.get("pb_ratio"))),
        ("PEG Ratio",            fmt_ratio(val.get("peg_ratio"))),
        ("EV / EBITDA",          fmt_ratio(val.get("ev_ebitda"))),
        ("Price / Sales",        fmt_ratio(val.get("price_sales"))),
        ("Assessment",           val.get("assessment", "N/A")),
        ("P/E Context",          val.get("pe_context", "N/A")),
    ]
    _header_row(ws, row, ["Metric", "Value", "", ""])
    row += 1
    for i, (k, v) in enumerate(val_rows):
        _data_row(ws, row, [k, v, "", ""], alt=(i % 2 == 0))
        row += 1

    row += 1
    _section_title(ws, row, "Growth", ncols=4)
    row += 1
    grow_rows = [
        ("Revenue Growth (YoY)",    fmt_pct(grow.get("revenue_growth_yoy"))),
        ("Revenue CAGR (3Y)",       fmt_pct(grow.get("revenue_cagr_3y"))),
        ("Earnings Growth (YoY)",   fmt_pct(grow.get("earnings_growth_yoy"))),
        ("FCF Growth (YoY)",        fmt_pct(grow.get("fcf_growth_yoy"))),
        ("Free Cash Flow",          fmt_large(grow.get("fcf_current"), currency)),
        ("Operating Cash Flow",     fmt_large(grow.get("operating_cashflow"), currency)),
        ("Total Revenue",           fmt_large(grow.get("total_revenue"), currency)),
        ("Growth Rating",           grow.get("rating", "N/A")),
    ]
    _header_row(ws, row, ["Metric", "Value", "", ""])
    row += 1
    for i, (k, v) in enumerate(grow_rows):
        _data_row(ws, row, [k, v, "", ""], alt=(i % 2 == 0))
        row += 1

    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 18


def _sheet_risk(wb: openpyxl.Workbook, bundle: dict) -> None:
    ws = wb.create_sheet("Risk Analysis")
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "E94560"

    risk = bundle.get("risk", {})

    ws.merge_cells("A1:D1")
    t = ws["A1"]
    t.value = "Risk Analysis"
    t.font  = _font(bold=True, size=14)
    t.fill  = _fill(BG_DARK)
    t.alignment = _align(horizontal="center")
    ws.row_dimensions[1].height = 30

    rows = [
        ("Overall Risk Level",    risk.get("overall_risk_level", "N/A")),
        ("Beta",                  str(risk.get("beta") or "N/A")),
        ("Beta Context",          risk.get("beta_context", "N/A")),
        ("Volatility (30D)",      fmt_pct(risk.get("volatility_30d"))),
        ("Volatility (90D)",      fmt_pct(risk.get("volatility_90d"))),
        ("Volatility (1Y)",       fmt_pct(risk.get("volatility_1y"))),
        ("Debt Risk",             risk.get("debt_risk", "N/A")),
        ("Earnings Consistency",  risk.get("earnings_consistency", "N/A")),
        ("Dividend Stability",    risk.get("dividend_stability", "N/A")),
    ]

    row = 2
    _header_row(ws, row, ["Risk Factor", "Assessment", "", ""])
    row += 1
    for i, (k, v) in enumerate(rows):
        _data_row(ws, row, [k, v, "", ""], alt=(i % 2 == 0))
        row += 1

    factors = risk.get("risk_factors", [])
    if factors:
        row += 1
        _section_title(ws, row, "Risk Factors Identified", ncols=4)
        row += 1
        for i, f in enumerate(factors):
            _data_row(ws, row, [f"⚠ {f}", "", "", ""], alt=(i % 2 == 0))
            row += 1

    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 35
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 18


def _sheet_news(wb: openpyxl.Workbook, bundle: dict) -> None:
    ws = wb.create_sheet("News & Sentiment")
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "118AB2"

    sent = bundle.get("sentiment", {})
    news = sent.get("scored_news", [])

    ws.merge_cells("A1:E1")
    t = ws["A1"]
    t.value = f"News & Sentiment  |  Overall: {sent.get('overall', 'N/A')}  |  " \
              f"+{sent.get('positive', 0)} Positive  " \
              f"{sent.get('neutral', 0)} Neutral  " \
              f"-{sent.get('negative', 0)} Negative"
    t.font  = _font(bold=True, size=12)
    t.fill  = _fill(BG_DARK)
    t.alignment = _align(horizontal="center")
    ws.row_dimensions[1].height = 28

    row = 2
    _header_row(ws, row, ["Sentiment", "Score", "Headline", "Publisher", "Source"],
                widths=[14, 10, 65, 22, 12])
    row += 1

    for i, item in enumerate(news):
        s = item.get("sentiment", "Neutral")
        _data_row(ws, row, [
            s,
            f"{item.get('compound_score', 0):.3f}",
            item.get("title", "")[:120],
            item.get("publisher", "")[:20],
            item.get("source", ""),
        ], alt=(i % 2 == 0))
        row += 1

    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 10
    ws.column_dimensions["C"].width = 65
    ws.column_dimensions["D"].width = 22
    ws.column_dimensions["E"].width = 12


def _sheet_explanation(wb: openpyxl.Workbook, bundle: dict) -> None:
    ws = wb.create_sheet("AI Explanations")
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "A855F7"

    exp = bundle.get("explanation", {})

    ws.merge_cells("A1:B1")
    t = ws["A1"]
    t.value = "AI Explanations (Educational)"
    t.font  = _font(bold=True, size=14)
    t.fill  = _fill(BG_DARK)
    t.alignment = _align(horizontal="center")
    ws.row_dimensions[1].height = 30

    sections = [
        ("Financial Summary",   exp.get("financial_summary", "N/A")),
        ("Technical Summary",   exp.get("technical_summary", "N/A")),
        ("Valuation Summary",   exp.get("valuation_summary", "N/A")),
        ("Growth Summary",      exp.get("growth_summary", "N/A")),
        ("Risk Summary",        exp.get("risk_summary", "N/A")),
        ("Overall Summary",     exp.get("overall_summary", "N/A")),
    ]

    row = 2
    _header_row(ws, row, ["Section", "Explanation"], widths=[22, 90])
    row += 1
    for i, (label, text) in enumerate(sections):
        cell_label = ws.cell(row=row, column=1, value=label)
        cell_label.font      = _font(bold=True, size=10)
        cell_label.fill      = _fill("1E1E3A" if i % 2 == 0 else BG_MID)
        cell_label.alignment = _align(vertical="top")
        cell_label.border    = _border()

        cell_text = ws.cell(row=row, column=2, value=text)
        cell_text.font      = _font(size=10, color=TEXT_LIGHT)
        cell_text.fill      = _fill("1E1E3A" if i % 2 == 0 else BG_MID)
        cell_text.alignment = _align(wrap=True)
        cell_text.border    = _border()

        ws.row_dimensions[row].height = max(60, len(text) // 2)
        row += 1

    row += 1
    highlights = exp.get("key_highlights", [])
    if highlights:
        _section_title(ws, row, "Key Highlights", ncols=2)
        row += 1
        for i, h in enumerate(highlights):
            _data_row(ws, row, [h, ""], alt=(i % 2 == 0))
            row += 1

    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 90


def _sheet_charts(wb: openpyxl.Workbook, bundle: dict, charts: dict) -> None:
    if not charts:
        return

    ws = wb.create_sheet("Charts")
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "FFD166"

    ws.merge_cells("A1:J1")
    t = ws["A1"]
    t.value = "Charts"
    t.font  = _font(bold=True, size=14)
    t.fill  = _fill(BG_DARK)
    t.alignment = _align(horizontal="center")
    ws.row_dimensions[1].height = 30

    row = 3
    for chart_name, chart_path in charts.items():
        try:
            img = XLImage(str(chart_path))
            img.anchor = f"A{row}"
            ws.add_image(img)
            row += 30
        except Exception as e:
            logger.warning(f"[excel] Could not embed chart {chart_name}: {e}")
