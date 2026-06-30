"""
StockSense AI — PDF Report Generator
Produces a professional, styled PDF report using ReportLab.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, Image, KeepTogether, PageBreak
)
from reportlab.platypus.flowables import HRFlowable

from config.settings import PDF_DIR, APP_NAME, APP_VERSION, DISCLAIMER
from utils.helpers import fmt_large, fmt_pct, fmt_ratio, fmt_price
from utils.logger import logger

# ── Colour Palette ─────────────────────────────────────────────────────────────
C_DARK   = colors.HexColor("#1A1A2E")
C_MID    = colors.HexColor("#16213E")
C_ACCENT = colors.HexColor("#0F3460")
C_WHITE  = colors.white
C_LIGHT  = colors.HexColor("#E0E0E0")
C_DIM    = colors.HexColor("#A0A0A0")
C_GREEN  = colors.HexColor("#06D6A0")
C_RED    = colors.HexColor("#E94560")
C_YELLOW = colors.HexColor("#FFD166")
C_BLUE   = colors.HexColor("#118AB2")
C_PURPLE = colors.HexColor("#9B59B6")


def _styles():
    """Build and return a dict of Paragraph styles."""
    base = getSampleStyleSheet()

    custom = {
        "Title": ParagraphStyle(
            "Title", parent=base["Normal"],
            fontSize=22, fontName="Helvetica-Bold",
            textColor=C_WHITE, alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "Subtitle": ParagraphStyle(
            "Subtitle", parent=base["Normal"],
            fontSize=11, fontName="Helvetica",
            textColor=C_DIM, alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "SectionHeader": ParagraphStyle(
            "SectionHeader", parent=base["Normal"],
            fontSize=13, fontName="Helvetica-Bold",
            textColor=C_YELLOW, spaceBefore=14, spaceAfter=6,
        ),
        "Body": ParagraphStyle(
            "Body", parent=base["Normal"],
            fontSize=9, fontName="Helvetica",
            textColor=C_LIGHT, spaceAfter=4,
            leading=14, alignment=TA_JUSTIFY,
        ),
        "Label": ParagraphStyle(
            "Label", parent=base["Normal"],
            fontSize=9, fontName="Helvetica-Bold",
            textColor=C_LIGHT, spaceAfter=2,
        ),
        "Highlight": ParagraphStyle(
            "Highlight", parent=base["Normal"],
            fontSize=10, fontName="Helvetica-Bold",
            textColor=C_GREEN, spaceAfter=3,
        ),
        "Disclaimer": ParagraphStyle(
            "Disclaimer", parent=base["Normal"],
            fontSize=7, fontName="Helvetica-Oblique",
            textColor=C_DIM, alignment=TA_JUSTIFY,
            leading=10,
        ),
        "ScoreBig": ParagraphStyle(
            "ScoreBig", parent=base["Normal"],
            fontSize=42, fontName="Helvetica-Bold",
            textColor=C_GREEN, alignment=TA_CENTER,
        ),
        "NewsTitle": ParagraphStyle(
            "NewsTitle", parent=base["Normal"],
            fontSize=8, fontName="Helvetica",
            textColor=C_LIGHT, leading=12, spaceAfter=2,
        ),
    }
    return custom


def _score_color(score: int) -> colors.Color:
    if score >= 80:   return C_GREEN
    if score >= 65:   return colors.HexColor("#7ECB20")
    if score >= 50:   return C_YELLOW
    if score >= 35:   return colors.HexColor("#FF8C00")
    return C_RED


def _table_style(has_header=True) -> TableStyle:
    cmds = [
        ("BACKGROUND",  (0, 0), (-1, -1), C_MID),
        ("TEXTCOLOR",   (0, 0), (-1, -1), C_LIGHT),
        ("FONTNAME",    (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",    (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_MID, colors.HexColor("#1E1E3A")]),
        ("GRID",        (0, 0), (-1, -1), 0.4, colors.HexColor("#2A2A4A")),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING",   (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 4),
    ]
    if has_header:
        cmds += [
            ("BACKGROUND", (0, 0), (-1, 0), C_ACCENT),
            ("TEXTCOLOR",  (0, 0), (-1, 0), C_WHITE),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, 0), 9),
        ]
    return TableStyle(cmds)


# ── Page Template ──────────────────────────────────────────────────────────────

def _on_first_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(C_DARK)
    canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.setFillColor(C_ACCENT)
    canvas.rect(0, A4[1] - 55, A4[0], 55, fill=1, stroke=0)
    canvas.setFillColor(C_WHITE)
    canvas.setFont("Helvetica-Bold", 18)
    canvas.drawCentredString(A4[0] / 2, A4[1] - 35, f"{APP_NAME} — Stock Analysis Report")
    canvas.setFillColor(C_DIM)
    canvas.setFont("Helvetica", 9)
    canvas.drawCentredString(A4[0] / 2, A4[1] - 50, f"v{APP_VERSION}  |  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    # Footer
    canvas.setFillColor(C_ACCENT)
    canvas.rect(0, 0, A4[0], 22, fill=1, stroke=0)
    canvas.setFillColor(C_DIM)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(20, 7, DISCLAIMER[:120] + "...")
    canvas.restoreState()


def _on_later_pages(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(C_DARK)
    canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.setFillColor(C_ACCENT)
    canvas.rect(0, A4[1] - 28, A4[0], 28, fill=1, stroke=0)
    canvas.setFillColor(C_WHITE)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.drawString(20, A4[1] - 18, APP_NAME)
    canvas.setFillColor(C_DIM)
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(A4[0] - 20, A4[1] - 18, f"Page {doc.page}")
    canvas.setFillColor(C_ACCENT)
    canvas.rect(0, 0, A4[0], 18, fill=1, stroke=0)
    canvas.setFillColor(C_DIM)
    canvas.setFont("Helvetica-Oblique", 6)
    canvas.drawString(20, 5, "Educational purposes only — not financial advice")
    canvas.restoreState()


# ── Main Entry ─────────────────────────────────────────────────────────────────

def generate_pdf_report(bundle: dict, charts: dict) -> Path:
    """Generate and save the PDF report. Returns the file path."""
    ticker = bundle.get("ticker", "STOCK")
    ts     = datetime.now().strftime("%Y%m%d_%H%M%S")
    path   = PDF_DIR / f"{ticker}_report_{ts}.pdf"

    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        topMargin=65, bottomMargin=35,
        leftMargin=20*mm, rightMargin=20*mm,
    )

    styles  = _styles()
    story   = _build_story(bundle, charts, styles)

    doc.build(story, onFirstPage=_on_first_page, onLaterPages=_on_later_pages)
    logger.info(f"[pdf] Saved: {path}")
    return path


# ── Story Builder ──────────────────────────────────────────────────────────────

def _build_story(bundle: dict, charts: dict, S: dict) -> list:
    ci     = bundle.get("company_info", {})
    fin    = bundle.get("financial", {})
    tech   = bundle.get("technical", {})
    val    = bundle.get("valuation", {})
    grow   = bundle.get("growth", {})
    risk   = bundle.get("risk", {})
    hs     = bundle.get("health_score", {})
    sent   = bundle.get("sentiment", {})
    rec    = bundle.get("recommendation", {})
    exp    = bundle.get("explanation", {})
    mkt    = bundle.get("market_data", {})
    ticker = bundle.get("ticker", "N/A")
    currency = "₹" if ticker.endswith((".NS", ".BO")) else "$"

    story = []

    # ── Cover Info ─────────────────────────────────────────────────────────────
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph(ci.get("company_name", ticker), S["Title"]))
    story.append(Paragraph(
        f"Ticker: {ticker}  |  {ci.get('sector', 'N/A')}  |  {ci.get('exchange', 'N/A')}",
        S["Subtitle"]
    ))
    story.append(HRFlowable(width="100%", color=C_ACCENT, thickness=1.5, spaceAfter=8))

    # ── Company Summary Table ──────────────────────────────────────────────────
    story.append(Paragraph("Company Overview", S["SectionHeader"]))

    price  = ci.get("current_price") or 0
    mktcap = ci.get("market_cap") or 0

    overview_data = [
        ["Field", "Value", "Field", "Value"],
        ["Current Price", fmt_price(price, currency), "Market Cap",    fmt_large(mktcap, currency)],
        ["Sector",        ci.get("sector", "N/A"),    "Industry",      ci.get("industry", "N/A")],
        ["Country",       ci.get("country", "N/A"),   "Exchange",      ci.get("exchange", "N/A")],
        ["52W High",      fmt_price(mkt.get("week_52_high"), currency),
         "52W Low",       fmt_price(mkt.get("week_52_low"), currency)],
        ["Dividend Yield",fmt_pct(mkt.get("dividend_yield")), "Beta", str(mkt.get("beta") or "N/A")],
    ]

    t = Table(overview_data, colWidths=[40*mm, 45*mm, 40*mm, 45*mm])
    t.setStyle(_table_style())
    story.append(t)
    story.append(Spacer(1, 6*mm))

    # ── Health Score ───────────────────────────────────────────────────────────
    score   = hs.get("overall", 0)
    rating  = hs.get("rating", "N/A")
    sc_col  = _score_color(score)

    story.append(HRFlowable(width="100%", color=C_ACCENT, thickness=1))
    story.append(Paragraph("Health Score", S["SectionHeader"]))

    score_style = ParagraphStyle(
        "ScoreNum", fontSize=48, fontName="Helvetica-Bold",
        textColor=sc_col, alignment=TA_CENTER
    )
    story.append(Paragraph(f"{score} / 100", score_style))
    story.append(Paragraph(f"Rating: {rating}", S["Subtitle"]))

    # Category scores table
    cat = hs.get("category_scores", {})
    cat_labels = [
        ("Profitability",      "profitability"),
        ("Financial Strength", "financial_strength"),
        ("Growth",             "growth"),
        ("Valuation",          "valuation"),
        ("Risk",               "risk"),
        ("Momentum",           "momentum"),
        ("Cash Flow",          "cash_flow"),
    ]
    hs_data = [["Dimension", "Score", "Dimension", "Score"]]
    pairs   = [(cat_labels[i], cat_labels[i+1]) for i in range(0, len(cat_labels)-1, 2)]
    for (l1, k1), (l2, k2) in pairs:
        hs_data.append([l1, f"{cat.get(k1, 0)}/100", l2, f"{cat.get(k2, 0)}/100"])
    hs_data.append([cat_labels[-1][0], f"{cat.get(cat_labels[-1][1], 0)}/100", "", ""])

    ht = Table(hs_data, colWidths=[50*mm, 25*mm, 50*mm, 25*mm])
    ht.setStyle(_table_style())
    story.append(Spacer(1, 4*mm))
    story.append(ht)
    story.append(Spacer(1, 6*mm))

    # ── Price Chart ────────────────────────────────────────────────────────────
    if "price_history" in charts:
        try:
            story.append(Paragraph("Price History", S["SectionHeader"]))
            img = Image(str(charts["price_history"]), width=170*mm, height=65*mm)
            story.append(img)
            story.append(Spacer(1, 4*mm))
        except Exception as e:
            logger.warning(f"[pdf] Price chart embed error: {e}")

    # ── Financial Analysis ─────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(Paragraph("Financial Analysis", S["SectionHeader"]))
    prof = fin.get("profitability", {})
    liq  = fin.get("liquidity", {})
    debt = fin.get("debt", {})

    fin_data = [
        ["Metric",            "Value",          "Metric",           "Value"],
        ["Gross Margin",      fmt_pct(prof.get("gross_margin")),
         "Operating Margin",  fmt_pct(prof.get("operating_margin"))],
        ["Net Margin",        fmt_pct(prof.get("net_margin")),
         "ROE",               fmt_pct(prof.get("roe"))],
        ["ROA",               fmt_pct(prof.get("roa")),
         "Current Ratio",     fmt_ratio(liq.get("current_ratio"))],
        ["Quick Ratio",       fmt_ratio(liq.get("quick_ratio")),
         "D/E Ratio",         fmt_ratio(debt.get("debt_to_equity"))],
        ["Interest Coverage", fmt_ratio(debt.get("interest_coverage")),
         "Total Debt",        fmt_large(debt.get("total_debt"), currency)],
        ["Total Cash",        fmt_large(debt.get("total_cash"), currency),
         "Net Debt",          fmt_large(debt.get("net_debt"), currency)],
    ]
    ft = Table(fin_data, colWidths=[45*mm, 40*mm, 45*mm, 40*mm])
    ft.setStyle(_table_style())
    story.append(ft)

    story.append(Paragraph(exp.get("financial_summary", ""), S["Body"]))
    story.append(Spacer(1, 6*mm))

    # ── Technical Analysis ─────────────────────────────────────────────────────
    story.append(Paragraph("Technical Analysis", S["SectionHeader"]))

    tech_data = [
        ["Indicator",   "Value",              "Indicator",   "Value"],
        ["Trend",       tech.get("trend", "N/A"),
         "RSI (14)",    f"{tech.get('rsi'):.1f}" if tech.get("rsi") else "N/A"],
        ["MACD Signal", tech.get("macd_signal_str", "N/A"),
         "ADX",         f"{tech.get('adx'):.1f}" if tech.get("adx") else "N/A"],
        ["SMA 50",      fmt_price(tech.get("sma_50"), currency),
         "SMA 200",     fmt_price(tech.get("sma_200"), currency)],
        ["BB Upper",    fmt_price(tech.get("bb_upper"), currency),
         "BB Lower",    fmt_price(tech.get("bb_lower"), currency)],
        ["ATR",         f"{tech.get('atr'):.4f}" if tech.get("atr") else "N/A",
         "Volume Trend",tech.get("volume_trend", "N/A")],
        ["Support",     fmt_price(tech.get("support"), currency),
         "Resistance",  fmt_price(tech.get("resistance"), currency)],
    ]
    tt = Table(tech_data, colWidths=[45*mm, 40*mm, 45*mm, 40*mm])
    tt.setStyle(_table_style())
    story.append(tt)
    story.append(Paragraph(exp.get("technical_summary", ""), S["Body"]))

    # RSI/MACD Chart
    if "rsi_macd" in charts:
        try:
            img = Image(str(charts["rsi_macd"]), width=170*mm, height=85*mm)
            story.append(img)
        except Exception as e:
            logger.warning(f"[pdf] RSI/MACD chart embed error: {e}")

    story.append(Spacer(1, 6*mm))

    # ── Valuation & Growth ─────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(Paragraph("Valuation & Growth", S["SectionHeader"]))

    vg_data = [
        ["Metric",          "Value",             "Metric",           "Value"],
        ["P/E Ratio",       fmt_ratio(val.get("pe_ratio")),
         "P/B Ratio",       fmt_ratio(val.get("pb_ratio"))],
        ["PEG Ratio",       fmt_ratio(val.get("peg_ratio")),
         "EV / EBITDA",     fmt_ratio(val.get("ev_ebitda"))],
        ["Price / Sales",   fmt_ratio(val.get("price_sales")),
         "Assessment",      val.get("assessment", "N/A")],
        ["Rev Growth (YoY)",fmt_pct(grow.get("revenue_growth_yoy")),
         "Rev CAGR (3Y)",   fmt_pct(grow.get("revenue_cagr_3y"))],
        ["EPS Growth (YoY)",fmt_pct(grow.get("earnings_growth_yoy")),
         "FCF Growth",      fmt_pct(grow.get("fcf_growth_yoy"))],
        ["Free Cash Flow",  fmt_large(grow.get("fcf_current"), currency),
         "Growth Rating",   grow.get("rating", "N/A")],
    ]
    vgt = Table(vg_data, colWidths=[45*mm, 40*mm, 45*mm, 40*mm])
    vgt.setStyle(_table_style())
    story.append(vgt)
    story.append(Paragraph(exp.get("valuation_summary", ""), S["Body"]))
    story.append(Paragraph(exp.get("growth_summary", ""), S["Body"]))
    story.append(Spacer(1, 6*mm))

    # ── Risk Analysis ──────────────────────────────────────────────────────────
    story.append(Paragraph("Risk Analysis", S["SectionHeader"]))

    risk_level = risk.get("overall_risk_level", "N/A")
    risk_data  = [
        ["Risk Metric",       "Value",         "Risk Metric",      "Value"],
        ["Overall Risk",      risk_level,
         "Beta",              str(risk.get("beta") or "N/A")],
        ["Volatility (30D)",  fmt_pct(risk.get("volatility_30d")),
         "Volatility (90D)",  fmt_pct(risk.get("volatility_90d"))],
        ["Debt Risk",         risk.get("debt_risk", "N/A"),
         "Div Stability",     risk.get("dividend_stability", "N/A")],
        ["Earnings Consistency", risk.get("earnings_consistency", "N/A"), "", ""],
    ]
    rt = Table(risk_data, colWidths=[45*mm, 40*mm, 45*mm, 40*mm])
    rt.setStyle(_table_style())
    story.append(rt)
    story.append(Paragraph(exp.get("risk_summary", ""), S["Body"]))
    story.append(Spacer(1, 6*mm))

    # ── News & Sentiment ───────────────────────────────────────────────────────
    story.append(Paragraph("News & Sentiment", S["SectionHeader"]))
    story.append(Paragraph(
        f"Overall sentiment: <b>{sent.get('overall', 'N/A')}</b>  |  "
        f"Positive: {sent.get('positive', 0)}  |  "
        f"Neutral: {sent.get('neutral', 0)}  |  "
        f"Negative: {sent.get('negative', 0)}",
        S["Body"]
    ))

    news_data = [["Sentiment", "Score", "Headline", "Source"]]
    for item in sent.get("scored_news", [])[:8]:
        news_data.append([
            item.get("sentiment", "N/A"),
            f"{item.get('compound_score', 0):.3f}",
            (item.get("title") or "")[:75],
            (item.get("publisher") or "")[:18],
        ])
    if len(news_data) > 1:
        nt = Table(news_data, colWidths=[22*mm, 14*mm, 95*mm, 25*mm])
        nt.setStyle(_table_style())
        story.append(nt)

    story.append(Spacer(1, 6*mm))

    # ── Investor Profile ───────────────────────────────────────────────────────
    story.append(PageBreak())
    story.append(Paragraph("Investor Profile", S["SectionHeader"]))

    for p in rec.get("suitable_for", []):
        story.append(Paragraph(f"✔ Suitable For: <b>{p}</b>", S["Highlight"]))
    for p in rec.get("not_suitable_for", []):
        story.append(Paragraph(f"✘ Less Suitable: {p}",
            ParagraphStyle("NF", fontSize=9, textColor=C_DIM, fontName="Helvetica")))
    story.append(Paragraph(
        f"Suggested Holding Period: <b>{rec.get('suggested_horizon', 'Variable')}</b>",
        S["Label"]
    ))
    story.append(Spacer(1, 5*mm))

    # ── Key Highlights ─────────────────────────────────────────────────────────
    highlights = exp.get("key_highlights", [])
    if highlights:
        story.append(Paragraph("Key Highlights", S["SectionHeader"]))
        for h in highlights:
            story.append(Paragraph(h, S["Highlight"]))

    story.append(Spacer(1, 5*mm))

    # ── Overall Summary ────────────────────────────────────────────────────────
    story.append(Paragraph("Summary", S["SectionHeader"]))
    story.append(Paragraph(exp.get("overall_summary", ""), S["Body"]))
    story.append(Spacer(1, 8*mm))

    # ── Disclaimer ────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", color=C_ACCENT, thickness=1))
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph(DISCLAIMER, S["Disclaimer"]))

    return story
