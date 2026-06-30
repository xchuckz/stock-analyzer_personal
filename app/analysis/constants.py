"""
StockSense AI — Analysis Constants & Thresholds
All scoring thresholds live here. Changing a value updates every calculation
that references it — no hunting through business logic files.
"""

# ── Profitability ──────────────────────────────────────────────────────────────
GROSS_MARGIN_EXCELLENT = 60   # %
GROSS_MARGIN_GOOD      = 40
GROSS_MARGIN_FAIR      = 20

OPERATING_MARGIN_EXCELLENT = 25
OPERATING_MARGIN_GOOD      = 15
OPERATING_MARGIN_FAIR      = 5

NET_MARGIN_EXCELLENT = 20
NET_MARGIN_GOOD      = 10
NET_MARGIN_FAIR      = 5

ROE_EXCELLENT = 20   # %
ROE_GOOD      = 15
ROE_FAIR      = 10

ROA_EXCELLENT = 10   # %
ROA_GOOD      = 5
ROA_FAIR      = 2

# ── Liquidity ──────────────────────────────────────────────────────────────────
CURRENT_RATIO_EXCELLENT = 2.0
CURRENT_RATIO_GOOD      = 1.5
CURRENT_RATIO_POOR      = 1.0

QUICK_RATIO_GOOD = 1.0
QUICK_RATIO_POOR = 0.5

# ── Debt ───────────────────────────────────────────────────────────────────────
DE_RATIO_EXCELLENT = 0.5
DE_RATIO_GOOD      = 1.0
DE_RATIO_HIGH      = 2.0
DE_RATIO_VERY_HIGH = 3.0

INTEREST_COVERAGE_EXCELLENT = 10
INTEREST_COVERAGE_GOOD      = 5
INTEREST_COVERAGE_POOR      = 2

# ── Valuation ──────────────────────────────────────────────────────────────────
PE_LOW  = 15
PE_FAIR = 25
PE_HIGH = 40

PB_LOW  = 1.0
PB_FAIR = 3.0
PB_HIGH = 5.0

PEG_UNDERVALUED = 1.0    # PEG < 1 → often considered undervalued

EV_EBITDA_LOW  = 10
EV_EBITDA_FAIR = 15
EV_EBITDA_HIGH = 25

# ── Growth ─────────────────────────────────────────────────────────────────────
REVENUE_GROWTH_EXCELLENT = 20   # % YoY
REVENUE_GROWTH_GOOD      = 10
REVENUE_GROWTH_FAIR      = 5

EARNINGS_GROWTH_EXCELLENT = 25  # % YoY
EARNINGS_GROWTH_GOOD      = 15
EARNINGS_GROWTH_FAIR      = 5

FCF_GROWTH_EXCELLENT = 20
FCF_GROWTH_GOOD      = 10

# ── Technical Indicators ───────────────────────────────────────────────────────
RSI_OVERSOLD      = 30
RSI_OVERBOUGHT    = 70
RSI_NEUTRAL_LOW   = 40
RSI_NEUTRAL_HIGH  = 60

ADX_STRONG_TREND  = 25   # ADX > 25 → trending market
ADX_WEAK_TREND    = 20

# ── Risk & Volatility ──────────────────────────────────────────────────────────
BETA_LOW  = 0.8
BETA_HIGH = 1.5

VOLATILITY_LOW    = 15   # % annualised
VOLATILITY_MEDIUM = 30
VOLATILITY_HIGH   = 40

# ── Dividend ───────────────────────────────────────────────────────────────────
DIV_YIELD_GOOD     = 2.0   # %
DIV_YIELD_HIGH     = 5.0
PAYOUT_RATIO_SAFE  = 0.60  # < 60% payout → generally stable
PAYOUT_RATIO_HIGH  = 0.80

# ── Health Score Weights (must sum to 100) ─────────────────────────────────────
HEALTH_SCORE_WEIGHTS = {
    "profitability":      20,
    "financial_strength": 15,
    "growth":             15,
    "valuation":          15,
    "risk":               15,
    "momentum":           10,
    "cash_flow":          10,
}

# ── Rating Labels ──────────────────────────────────────────────────────────────
RATING_BANDS = [
    (80, "Excellent"),
    (65, "Good"),
    (50, "Fair"),
    (35, "Poor"),
    (0,  "Very Poor"),
]
