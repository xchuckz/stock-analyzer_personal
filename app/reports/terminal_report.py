"""
StockSense AI — Terminal Report
Produces a rich, coloured terminal display of the full analysis.
Uses the `rich` library for tables, panels, and progress bars.
"""

from __future__ import annotations

from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text
from rich.rule import Rule
from rich.align import Align
from rich import box

from utils.helpers import (
    fmt_large, fmt_pct, fmt_ratio, fmt_price,
    score_to_color, score_to_rating,
    sentiment_to_color, trend_to_color, risk_to_color,
)
from config.settings import APP_NAME, APP_VERSION, DISCLAIMER

console = Console()


def render_terminal_report(bundle: dict) -> None:
    """
    Render the complete analysis to the terminal.
    `bundle` is the AnalysisBundle dict produced by report_generator.
    """
    ci    = bundle.get("company_info", {})
    fin   = bundle.get("financial", {})
    tech  = bundle.get("technical", {})
    val   = bundle.get("valuation", {})
    grow  = bundle.get("growth", {})
    risk  = bundle.get("risk", {})
    hs    = bundle.get("health_score", {})
    sent  = bundle.get("sentiment", {})
    rec   = bundle.get("recommendation", {})
    exp   = bundle.get("explanation", {})
    news  = bundle.get("news", [])
    mkt   = bundle.get("market_data", {})
    ticker = bundle.get("ticker", "N/A")

    currency = "₹" if ticker.endswith((".NS", ".BO")) else "$"

    # ── Header ─────────────────────────────────────────────────────────────────
    console.print()
    console.print(Rule(style="bright_blue"))
    console.print(
        Align.center(
            Text(f"  {APP_NAME} v{APP_VERSION}  ", style="bold white on #0f3460")
        )
    )
    console.print(Rule(style="bright_blue"))
    console.print()

    # ── Company Overview ───────────────────────────────────────────────────────
    price   = ci.get("current_price") or 0
    mktcap  = ci.get("market_cap") or 0
    name    = ci.get("company_name", ticker)

    overview_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    overview_table.add_column("Field",  style="dim")
    overview_table.add_column("Value",  style="bold white")

    overview_table.add_row("Company",   name)
    overview_table.add_row("Ticker",    f"[bold cyan]{ticker}[/bold cyan]")
    overview_table.add_row("Price",     fmt_price(price, currency))
    overview_table.add_row("Market Cap", fmt_large(mktcap, currency))
    overview_table.add_row("Sector",    ci.get("sector", "N/A"))
    overview_table.add_row("Industry",  ci.get("industry", "N/A"))
    overview_table.add_row("Country",   ci.get("country", "N/A"))
    overview_table.add_row("Exchange",  ci.get("exchange", "N/A"))

    week_hi = mkt.get("week_52_high")
    week_lo = mkt.get("week_52_low")
    if week_hi and week_lo:
        overview_table.add_row(
            "52-Week Range",
            f"{fmt_price(week_lo, currency)} – {fmt_price(week_hi, currency)}"
        )

    div_yield = mkt.get("dividend_yield") or 0
    if div_yield:
        overview_table.add_row("Dividend Yield", fmt_pct(div_yield))

    console.print(Panel(overview_table, title="[bold]Company Overview[/bold]",
                        border_style="bright_blue", padding=(1, 2)))

    # ── Health Score ───────────────────────────────────────────────────────────
    score  = hs.get("overall", 0)
    rating = hs.get("rating", "N/A")
    color  = score_to_color(score)

    score_bar = _progress_bar(score, color=color)
    cat_scores = hs.get("category_scores", {})

    hs_table = Table(box=box.SIMPLE, show_header=True, padding=(0, 2))
    hs_table.add_column("Dimension",    style="dim", width=22)
    hs_table.add_column("Score",        justify="right", width=8)
    hs_table.add_column("Visual",       width=24)

    dim_labels = {
        "profitability":      "Profitability",
        "financial_strength": "Financial Strength",
        "growth":             "Growth",
        "valuation":          "Valuation",
        "risk":               "Risk",
        "momentum":           "Momentum",
        "cash_flow":          "Cash Flow",
    }

    for key, label in dim_labels.items():
        s = cat_scores.get(key, 0)
        c = score_to_color(s)
        hs_table.add_row(label, f"[{c}]{s}[/{c}]", _progress_bar(s, width=20, color=c))

    overall_text = Text()
    overall_text.append(f"\n  Overall Score: ", style="bold")
    overall_text.append(f"{score} / 100", style=f"bold {color}")
    overall_text.append(f"  ●  {rating}\n", style=f"bold {color}")
    overall_text.append(f"  {score_bar}\n")

    console.print(Panel(
        Align.left(overall_text.__str__() + "\n") if False else
        _render_health_panel(score, rating, color, score_bar, hs_table),
        title="[bold]Health Score[/bold]",
        border_style=color,
        padding=(1, 2),
    ))

    # ── Financial Analysis ─────────────────────────────────────────────────────
    prof = fin.get("profitability", {})
    liq  = fin.get("liquidity", {})
    debt = fin.get("debt", {})

    fin_table = Table(box=box.SIMPLE_HEAVY, show_header=True, padding=(0, 2))
    fin_table.add_column("Metric",   style="dim",   width=26)
    fin_table.add_column("Value",    justify="right", width=12)
    fin_table.add_column("Rating",   justify="center", width=12)

    _add_fin_row(fin_table, "Gross Margin",     fmt_pct(prof.get("gross_margin")),   prof.get("gross_margin"),   40, 20)
    _add_fin_row(fin_table, "Operating Margin", fmt_pct(prof.get("operating_margin")),prof.get("operating_margin"),15, 5)
    _add_fin_row(fin_table, "Net Margin",       fmt_pct(prof.get("net_margin")),     prof.get("net_margin"),     10, 0)
    _add_fin_row(fin_table, "ROE",              fmt_pct(prof.get("roe")),            prof.get("roe"),            15, 0)
    _add_fin_row(fin_table, "ROA",              fmt_pct(prof.get("roa")),            prof.get("roa"),            5,  0)
    fin_table.add_row("", "", "")
    _add_fin_row(fin_table, "Current Ratio",    fmt_ratio(liq.get("current_ratio")), liq.get("current_ratio"),  1.5, 1.0, higher_is_better=True)
    _add_fin_row(fin_table, "Quick Ratio",      fmt_ratio(liq.get("quick_ratio")),   liq.get("quick_ratio"),    1.0, 0.5, higher_is_better=True)
    fin_table.add_row("", "", "")
    _add_fin_row(fin_table, "Debt / Equity",    fmt_ratio(debt.get("debt_to_equity")), debt.get("debt_to_equity"), 0.5, 1.0, higher_is_better=False)
    ic = debt.get("interest_coverage")
    _add_fin_row(fin_table, "Interest Coverage", fmt_ratio(ic), ic, 5, 2, higher_is_better=True)
    fin_table.add_row("Total Debt",  fmt_large(debt.get("total_debt"), currency),  "")
    fin_table.add_row("Total Cash",  fmt_large(debt.get("total_cash"), currency),  "")

    console.print(Panel(fin_table, title="[bold]Financial Analysis[/bold]",
                        border_style="cyan", padding=(0, 1)))

    # ── Technical Analysis ─────────────────────────────────────────────────────
    tech_table = Table(box=box.SIMPLE_HEAVY, show_header=True, padding=(0, 2))
    tech_table.add_column("Indicator",  style="dim",   width=22)
    tech_table.add_column("Value",      justify="right", width=14)
    tech_table.add_column("Signal",     justify="center", width=18)

    trend     = tech.get("trend", "N/A")
    rsi       = tech.get("rsi")
    rsi_sig   = tech.get("rsi_signal", "N/A")
    macd_sig  = tech.get("macd_signal_str", "N/A")
    vol_trend = tech.get("volume_trend", "N/A")

    tech_table.add_row("Trend",         trend,    f"[{trend_to_color(trend)}]{trend}[/{trend_to_color(trend)}]")
    tech_table.add_row("RSI (14)",      f"{rsi:.1f}" if rsi else "N/A",
                       f"[{'red' if rsi_sig=='Overbought' else 'green' if rsi_sig=='Oversold' else 'yellow'}]{rsi_sig}[/{'red' if rsi_sig=='Overbought' else 'green' if rsi_sig=='Oversold' else 'yellow'}]")
    tech_table.add_row("MACD",          f"{tech.get('macd'):.4f}" if tech.get('macd') else "N/A",
                       f"[{trend_to_color(macd_sig)}]{macd_sig}[/{trend_to_color(macd_sig)}]")
    tech_table.add_row("SMA 50",        fmt_price(tech.get("sma_50"), currency),  tech.get("price_vs_sma50", "N/A"))
    tech_table.add_row("SMA 200",       fmt_price(tech.get("sma_200"), currency), tech.get("price_vs_sma200", "N/A"))
    tech_table.add_row("Bollinger Upper", fmt_price(tech.get("bb_upper"), currency), "")
    tech_table.add_row("Bollinger Lower", fmt_price(tech.get("bb_lower"), currency), "")
    tech_table.add_row("ATR (14)",      fmt_price(tech.get("atr"), ""), "")
    tech_table.add_row("ADX (14)",      f"{tech.get('adx'):.1f}" if tech.get('adx') else "N/A",
                       "Strong Trend" if (tech.get("adx") or 0) > 25 else "Weak Trend")
    tech_table.add_row("Volume Trend",  vol_trend, "")
    tech_table.add_row("Support",       fmt_price(tech.get("support"), currency), "")
    tech_table.add_row("Resistance",    fmt_price(tech.get("resistance"), currency), "")

    console.print(Panel(tech_table, title="[bold]Technical Analysis[/bold]",
                        border_style="magenta", padding=(0, 1)))

    # ── Valuation & Growth ─────────────────────────────────────────────────────
    vg_table = Table(box=box.SIMPLE_HEAVY, show_header=True, padding=(0, 2))
    vg_table.add_column("Metric",   style="dim",   width=24)
    vg_table.add_column("Value",    justify="right", width=14)
    vg_table.add_column("Context",  width=24)

    vg_table.add_row("[bold]Valuation[/bold]", "", "")
    vg_table.add_row("P/E Ratio",    fmt_ratio(val.get("pe_ratio")),    val.get("pe_context", "N/A"))
    vg_table.add_row("P/B Ratio",    fmt_ratio(val.get("pb_ratio")),    val.get("pb_context", "N/A"))
    vg_table.add_row("PEG Ratio",    fmt_ratio(val.get("peg_ratio")),   "")
    vg_table.add_row("EV / EBITDA",  fmt_ratio(val.get("ev_ebitda")),   "")
    vg_table.add_row("Price / Sales",fmt_ratio(val.get("price_sales")), "")
    vg_table.add_row("Assessment",   val.get("assessment", "N/A"),      "")
    vg_table.add_row("", "", "")
    vg_table.add_row("[bold]Growth[/bold]", "", "")
    vg_table.add_row("Revenue Growth (YoY)",  fmt_pct(grow.get("revenue_growth_yoy")),  "")
    vg_table.add_row("Revenue CAGR (3Y)",     fmt_pct(grow.get("revenue_cagr_3y")),     "")
    vg_table.add_row("Earnings Growth (YoY)", fmt_pct(grow.get("earnings_growth_yoy")), "")
    vg_table.add_row("FCF Growth (YoY)",      fmt_pct(grow.get("fcf_growth_yoy")),      "")
    vg_table.add_row("Free Cash Flow",        fmt_large(grow.get("fcf_current"), currency), "")
    vg_table.add_row("Growth Rating",         grow.get("rating", "N/A"), "")

    console.print(Panel(vg_table, title="[bold]Valuation & Growth[/bold]",
                        border_style="yellow", padding=(0, 1)))

    # ── Risk Analysis ──────────────────────────────────────────────────────────
    risk_color = risk_to_color(risk.get("overall_risk_level", "Moderate"))
    risk_table = Table(box=box.SIMPLE_HEAVY, show_header=True, padding=(0, 2))
    risk_table.add_column("Risk Factor",   style="dim",   width=26)
    risk_table.add_column("Value",         justify="right", width=14)
    risk_table.add_column("Assessment",    justify="center", width=16)

    risk_level = risk.get("overall_risk_level", "N/A")
    risk_table.add_row("Overall Risk",   f"[{risk_color}]{risk_level}[/{risk_color}]", "")
    risk_table.add_row("Beta",           str(risk.get("beta") or "N/A"),      risk.get("beta_context", ""))
    risk_table.add_row("Volatility 30D", fmt_pct(risk.get("volatility_30d")), "")
    risk_table.add_row("Volatility 90D", fmt_pct(risk.get("volatility_90d")), "")
    risk_table.add_row("Debt Risk",      risk.get("debt_risk", "N/A"), "")
    risk_table.add_row("Earnings Consistency", risk.get("earnings_consistency", "N/A"), "")
    risk_table.add_row("Dividend Stability",   risk.get("dividend_stability", "N/A"), "")

    factors = risk.get("risk_factors", [])
    if factors:
        risk_table.add_row("", "", "")
        for f in factors:
            risk_table.add_row("[red]⚠[/red] " + f, "", "")

    console.print(Panel(risk_table, title="[bold]Risk Analysis[/bold]",
                        border_style=risk_color, padding=(0, 1)))

    # ── News & Sentiment ───────────────────────────────────────────────────────
    overall_sent = sent.get("overall", "Neutral")
    sent_color   = sentiment_to_color(overall_sent)
    scored_news  = sent.get("scored_news", [])

    news_table = Table(box=box.SIMPLE, show_header=True, padding=(0, 1))
    news_table.add_column("Sentiment",  width=10, justify="center")
    news_table.add_column("Headline",   width=60)
    news_table.add_column("Source",     width=18)

    for item in scored_news[:8]:
        s     = item.get("sentiment", "Neutral")
        sc    = sentiment_to_color(s)
        icon  = "▲" if s == "Positive" else ("▼" if s == "Negative" else "●")
        title = (item.get("title") or "")[:78]
        pub   = (item.get("publisher") or "")[:16]
        news_table.add_row(f"[{sc}]{icon} {s}[/{sc}]", title, pub)

    sentiment_summary = Text()
    sentiment_summary.append(f"\n  Overall Sentiment: ", style="bold")
    sentiment_summary.append(f"{overall_sent}\n", style=f"bold {sent_color}")
    sentiment_summary.append(
        f"  Positive: {sent.get('positive', 0)}  |  "
        f"Neutral: {sent.get('neutral', 0)}  |  "
        f"Negative: {sent.get('negative', 0)}\n",
        style="dim",
    )

    console.print(Panel(
        sentiment_summary.__str__() + "\n" if False else
        _sentiment_panel_content(sentiment_summary, news_table),
        title="[bold]News & Sentiment[/bold]",
        border_style=sent_color,
        padding=(0, 1),
    ))

    # ── AI Explanation ─────────────────────────────────────────────────────────
    highlights = exp.get("key_highlights", [])
    overall_ex = exp.get("overall_summary", "")

    exp_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    exp_table.add_column("Section",  style="bold cyan", width=20)
    exp_table.add_column("Explanation", width=70, overflow="fold")

    exp_table.add_row("Financial",    exp.get("financial_summary", "N/A"))
    exp_table.add_row("Technical",    exp.get("technical_summary", "N/A"))
    exp_table.add_row("Valuation",    exp.get("valuation_summary", "N/A"))
    exp_table.add_row("Growth",       exp.get("growth_summary",    "N/A"))
    exp_table.add_row("Risk",         exp.get("risk_summary",      "N/A"))

    console.print(Panel(exp_table, title="[bold]AI Explanations[/bold]",
                        border_style="bright_cyan", padding=(0, 1)))

    # ── Key Highlights ─────────────────────────────────────────────────────────
    if highlights:
        hl_text = "\n".join(f"  [bold bright_green]{h}[/bold bright_green]" for h in highlights)
        console.print(Panel(hl_text, title="[bold]Key Highlights[/bold]",
                            border_style="bright_green", padding=(1, 2)))

    # ── Investment Profile ─────────────────────────────────────────────────────
    profiles = rec.get("suitable_for", [])
    not_for  = rec.get("not_suitable_for", [])
    horizon  = rec.get("suggested_horizon", "Variable")

    profile_text = Text()
    profile_text.append("\n  Suitable For:\n", style="bold")
    for p in profiles:
        profile_text.append(f"    ✔ {p}\n", style="bold bright_green")
    if not_for:
        profile_text.append("\n  Less Suitable For:\n", style="bold")
        for n in not_for:
            profile_text.append(f"    ✘ {n}\n", style="dim red")
    profile_text.append(f"\n  Suggested Holding Period: ", style="bold")
    profile_text.append(f"{horizon}\n", style="cyan")

    console.print(Panel(profile_text, title="[bold]Investor Profile[/bold]",
                        border_style="bright_magenta", padding=(0, 2)))

    # ── Overall Summary ────────────────────────────────────────────────────────
    console.print(Panel(
        Text(f"\n  {overall_ex}\n", overflow="fold"),
        title="[bold]Summary[/bold]",
        border_style="bright_blue",
        padding=(0, 2),
    ))

    # ── Footer ─────────────────────────────────────────────────────────────────
    console.print()
    console.print(Rule(style="dim"))
    console.print(f"[dim]  {DISCLAIMER}[/dim]")
    console.print(f"[dim]  Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/dim]")
    console.print(Rule(style="dim"))
    console.print()


# ── Helpers ────────────────────────────────────────────────────────────────────

def _progress_bar(score: int, width: int = 30, color: str = "green") -> str:
    filled = int((score / 100) * width)
    return f"[{color}]{'█' * filled}[/{color}]{'░' * (width - filled)}"


def _add_fin_row(
    table: Table,
    label: str,
    display: str,
    value,
    good_threshold,
    bad_threshold,
    higher_is_better: bool = True,
) -> None:
    if value is None:
        table.add_row(label, display, "[dim]N/A[/dim]")
        return

    v = float(value)
    if higher_is_better:
        if v >= good_threshold:   color, symbol = "bright_green", "✓ Good"
        elif v >= bad_threshold:  color, symbol = "yellow", "~ Fair"
        else:                     color, symbol = "red", "✗ Weak"
    else:
        if v <= good_threshold:   color, symbol = "bright_green", "✓ Low"
        elif v <= bad_threshold:  color, symbol = "yellow", "~ Moderate"
        else:                     color, symbol = "red", "✗ High"

    table.add_row(label, f"[{color}]{display}[/{color}]", f"[{color}]{symbol}[/{color}]")


def _render_health_panel(score, rating, color, bar, table):
    from rich.console import Group
    score_text = Text()
    score_text.append(f"\n  Overall: ", style="bold")
    score_text.append(f"{score} / 100  ●  {rating}\n", style=f"bold {color}")
    score_text.append(f"  {bar}\n\n")
    return Group(score_text, table)


def _sentiment_panel_content(summary, table):
    from rich.console import Group
    return Group(summary, table)
