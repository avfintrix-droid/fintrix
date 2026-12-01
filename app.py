import numpy as np
import pandas as pd
import yfinance as yf
import warnings
import time
import streamlit as st
from datetime import datetime, timedelta
import pytz

import plotly.graph_objects as go
from plotly.subplots import make_subplots

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────
# PLOTLY TEMPLATE (inlined — no external file)
# ─────────────────────────────────────────────────────────
PLOTLY_LAYOUT = {
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor": "#0B0F14",
    "font": {
        "family": "Inter, -apple-system, sans-serif",
        "color": "#E5E7EB",
        "size": 11,
    },
    "xaxis": {
        "gridcolor": "#1F2937",
        "gridwidth": 0.5,
        "linecolor": "#1F2937",
        "zeroline": False,
        "tickfont": {"family": "JetBrains Mono, monospace",
                     "color": "#9CA3AF", "size": 10},
        "showspikes": False,
    },
    "yaxis": {
        "gridcolor": "#1F2937",
        "gridwidth": 0.5,
        "linecolor": "#1F2937",
        "zeroline": False,
        "tickfont": {"family": "JetBrains Mono, monospace",
                     "color": "#9CA3AF", "size": 10},
        "showspikes": False,
    },
    "hoverlabel": {
        "bgcolor": "#172030",
        "bordercolor": "#1F2937",
        "font": {"family": "JetBrains Mono, monospace",
                 "color": "#E5E7EB", "size": 11},
    },
    "legend": {
        "bgcolor": "rgba(0,0,0,0)",
        "bordercolor": "#1F2937",
        "font": {"family": "Inter, sans-serif",
                 "color": "#9CA3AF", "size": 10},
    },
    "margin": {"l": 10, "r": 10, "t": 20, "b": 10},
    "showlegend": False,
    "hovermode": "x unified",
    "dragmode": "pan",
}

CANDLE_UP = "#22C55E"
CANDLE_DOWN = "#EF4444"
EMA_PRIMARY = "#00D1B2"
EMA_SECONDARY = "#C9A227"
SIGNAL_MARKER = "#C9A227"

# ─────────────────────────────────────────────────────────
# BRANDING + LEVEL MAPPING
# ─────────────────────────────────────────────────────────
BRAND_NAME = "FINTRIX ANALYTICS"
BRAND_TAG = "INSTITUTIONAL SIGNAL INTELLIGENCE"

QUOTES = [
    "In institutional finance, survival isn't luck—it is mathematical design.",
    "If you cannot identify where institutional liquidity sits, you are the liquidity.",
    "Retail traders react to price. Institutions engineer liquidity.",
    "Skillful risk control is the mark of the superior investor.",
]

LEVEL_LABEL = {"15m": "Level 1", "30m": "Level 2", "45m": "Level 3", "60m": "Level 4"}
LEVEL_ORDER = ["15m", "30m", "45m", "60m"]

# ─────────────────────────────────────────────────────────
# STRONG BUY THRESHOLDS (composite scoring)
# ─────────────────────────────────────────────────────────
Z_SCORE_DEEP        = -2.5
DISTANCE_PCT_FLOOR  = -4.0
STDEV_LOOKBACK      = 100

TURNING_BARS_MIN    = 3
TURNING_BARS_MAX    = 4

VOL_RATIO_MIN       = 2.0
VOL_RATIO_STRONG    = 2.5
VOL_LOOKBACK        = 20

DI_OVERSOLD_CEIL    = -8.0
DI_OVERSOLD_FLOOR   = -25.0
DI_IMPROVE_BARS     = 3

CLOSE_POS_MIN       = 0.40

W_EXHAUSTION        = 0.25
W_MOMENTUM          = 0.20
W_VOLUME            = 0.20
W_DI_TRANSITION     = 0.15
W_PRICE_ACTION      = 0.20

TIER_STRONG_BUY     = 85.0
TIER_BUY            = 70.0
TIER_WATCH          = 55.0
TIER_WEAK           = 40.0

# ─────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Fintrix Analytics · Signal Intelligence",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────
# INSTITUTIONAL CSS
# ─────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

:root {
    --bg-app:       #0B0F14;
    --bg-panel:     #121821;
    --bg-elevated:  #172030;
    --border:       #1F2937;
    --accent-teal:  #00D1B2;
    --accent-gold:  #C9A227;
    --bullish:      #22C55E;
    --bearish:      #EF4444;
    --warning:      #F59E0B;
    --text-primary: #E5E7EB;
    --text-muted:   #9CA3AF;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
}

.stApp { background: var(--bg-app); }

#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1500px; }

/* Section labels */
.section-label {
    font-size: 11px; font-weight: 600; letter-spacing: 0.08em;
    text-transform: uppercase; color: var(--text-muted);
    margin-bottom: 12px;
}

/* Landing page */
.land-wrap {
    max-width: 900px; margin: 80px auto 60px;
    text-align: center; padding: 0 24px;
}
.land-eyebrow {
    font-size: 11px; font-weight: 600; letter-spacing: 0.16em;
    text-transform: uppercase; color: var(--accent-gold);
    margin-bottom: 20px;
}
.land-title {
    font-size: 3.6rem; font-weight: 700; line-height: 1.05;
    color: var(--text-primary); margin: 0 0 8px 0;
    letter-spacing: -0.02em;
}
.land-title::after {
    content: ''; display: block; width: 64px; height: 2px;
    background: var(--accent-gold); margin: 20px auto 0;
}
.land-tagline {
    font-size: 1.05rem; color: var(--text-muted);
    font-weight: 500; letter-spacing: 0.04em;
    margin: 24px 0 12px 0;
}
.land-sub {
    color: var(--text-muted); font-size: 0.95rem; line-height: 1.7;
    max-width: 620px; margin: 0 auto;
}
.land-stats {
    display: flex; gap: 1px; justify-content: center;
    margin: 48px auto 0; flex-wrap: wrap;
    border: 1px solid var(--border); border-radius: 8px;
    overflow: hidden; background: var(--border);
    max-width: 560px;
}
.land-stat {
    background: var(--bg-panel); padding: 20px 40px; flex: 1;
    min-width: 150px;
}
.land-stat .num {
    color: var(--text-primary);
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.7rem; font-weight: 600; line-height: 1;
}
.land-stat .lbl {
    color: var(--text-muted); font-size: 10px; margin-top: 8px;
    letter-spacing: 0.08em; text-transform: uppercase; font-weight: 600;
}
.land-features {
    display: grid; grid-template-columns: repeat(3, 1fr);
    gap: 1px; margin-top: 48px; text-align: left;
    background: var(--border); border: 1px solid var(--border);
    border-radius: 8px; overflow: hidden;
}
.land-feature {
    background: var(--bg-panel); padding: 24px;
}
.land-feature h4 {
    color: var(--text-primary); font-size: 0.88rem;
    margin: 0 0 8px 0; font-weight: 600;
}
.land-feature p {
    color: var(--text-muted); font-size: 0.82rem;
    margin: 0; line-height: 1.6;
}

/* Hero header */
.hero-wrap {
    background: linear-gradient(180deg, #121821 0%, #0E131A 100%);
    border: 1px solid var(--border); border-radius: 8px;
    padding: 24px 28px; margin-bottom: 20px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.4);
}
.hero-eyebrow {
    font-size: 10px; font-weight: 600; letter-spacing: 0.16em;
    text-transform: uppercase; color: var(--accent-gold);
    margin-bottom: 8px;
}
.hero-title {
    font-size: 22px; font-weight: 600;
    color: var(--text-primary); margin: 0 0 6px 0;
    letter-spacing: -0.005em; line-height: 1.3;
}
.hero-title::after {
    content: ''; display: block; width: 48px; height: 1px;
    background: var(--accent-gold); margin-top: 10px;
}
.hero-sub {
    color: var(--text-muted); font-size: 12px;
    margin: 12px 0 0 0; letter-spacing: 0.02em;
}
.hero-quote {
    margin: 16px 0 0 0;
    padding-top: 14px;
    border-top: 1px solid var(--border);
    font-size: 12px;
    font-style: italic;
    color: var(--accent-gold);
    letter-spacing: 0.02em;
    line-height: 1.55;
    opacity: 0.92;
    transition: opacity 200ms ease;
}
.status-pill {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 5px 12px; border-radius: 4px;
    font-size: 10px; font-weight: 600;
    letter-spacing: 0.08em; text-transform: uppercase;
    margin-top: 14px;
}
.status-live {
    background: rgba(34, 197, 94, 0.1); color: var(--bullish);
    border: 1px solid rgba(34, 197, 94, 0.35);
}
.status-closed {
    background: rgba(245, 158, 11, 0.08); color: var(--warning);
    border: 1px solid rgba(245, 158, 11, 0.35);
}
.dot { width: 6px; height: 6px; border-radius: 50%; }
.dot-live { background: var(--bullish); box-shadow: 0 0 6px var(--bullish); }
.dot-closed { background: var(--warning); }

/* Control panel */
.control-card {
    background: var(--bg-panel);
    border: 1px solid var(--border); border-radius: 8px;
    padding: 22px 26px; margin-bottom: 18px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.4);
}
.control-title {
    color: var(--text-muted); font-size: 11px; letter-spacing: 0.08em;
    font-weight: 600; text-transform: uppercase;
    margin-bottom: 18px; padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
}

/* Metric cards */
[data-testid="stMetric"] {
    background: var(--bg-panel);
    border: 1px solid var(--border);
    border-top: 1px solid var(--border);
    border-radius: 8px; padding: 16px 18px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.4);
    transition: border-top-color 150ms ease, box-shadow 150ms ease;
}
[data-testid="stMetric"]:hover {
    border-top-color: var(--accent-teal);
    box-shadow: 0 1px 6px rgba(0, 209, 178, 0.1);
}
[data-testid="stMetricLabel"] {
    color: var(--text-muted) !important;
    font-size: 10px !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    font-weight: 600 !important;
}
[data-testid="stMetricValue"] {
    color: var(--text-primary) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-weight: 600 !important;
    font-size: 1.6rem !important;
}
[data-testid="stMetricDelta"] {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 11px !important; font-weight: 500 !important;
}

/* Buttons */
.stButton > button {
    border-radius: 6px; font-weight: 600; font-size: 12px;
    letter-spacing: 0.06em; text-transform: uppercase;
    padding: 0.65rem 1.2rem;
    transition: all 150ms ease;
    border: 1px solid var(--border);
    background: transparent;
    color: var(--text-primary) !important;
}
.stButton > button:hover {
    border-color: var(--accent-teal);
    color: var(--accent-teal) !important;
    background: rgba(0, 209, 178, 0.04);
}
.stButton > button[kind="primary"] {
    background: var(--accent-teal);
    color: #0B0F14 !important;
    border: 1px solid var(--accent-teal);
    font-weight: 700;
}
.stButton > button[kind="primary"]:hover {
    background: #00E5C4;
    border-color: #00E5C4;
    color: #0B0F14 !important;
    box-shadow: 0 0 20px rgba(0, 209, 178, 0.35);
}
.stDownloadButton > button {
    border-radius: 6px; font-weight: 600; font-size: 12px;
    letter-spacing: 0.06em; text-transform: uppercase;
    padding: 0.65rem 1.2rem;
    background: transparent;
    color: var(--accent-teal) !important;
    border: 1px solid var(--accent-teal);
}
.stDownloadButton > button:hover {
    background: rgba(0, 209, 178, 0.08);
    box-shadow: 0 0 16px rgba(0, 209, 178, 0.2);
}

/* Inputs */
.stSelectbox label, .stMultiSelect label,
.stSlider label, .stRadio label, .stTextInput label {
    color: var(--text-muted) !important;
    font-weight: 500 !important;
    font-size: 11px !important;
    letter-spacing: 0.06em !important;
    text-transform: uppercase !important;
}
[data-baseweb="select"] > div {
    background: var(--bg-elevated) !important;
    border: 1px solid var(--border) !important;
    border-radius: 6px !important;
    color: var(--text-primary) !important;
}
[data-baseweb="select"] > div:focus-within {
    border-color: var(--accent-teal) !important;
    box-shadow: 0 0 0 2px rgba(0, 209, 178, 0.15) !important;
}
[data-baseweb="tag"] {
    background: rgba(0, 209, 178, 0.15) !important;
    color: var(--accent-teal) !important;
    border: 1px solid rgba(0, 209, 178, 0.3) !important;
}
[data-baseweb="tag"] span { color: var(--accent-teal) !important; }
.stSlider [data-baseweb="slider"] [role="slider"] {
    background: var(--accent-teal) !important;
    border: 2px solid var(--bg-panel) !important;
    box-shadow: 0 0 0 1px var(--accent-teal) !important;
}
.stRadio [role="radiogroup"] label {
    text-transform: none !important; letter-spacing: 0 !important;
    font-size: 13px !important;
    color: var(--text-primary) !important;
}
.stRadio [role="radiogroup"] label[data-checked="true"] {
    color: var(--accent-teal) !important;
}
.stCheckbox label {
    color: var(--text-primary) !important;
    font-size: 13px !important;
    text-transform: none !important;
    letter-spacing: 0 !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 0; border-bottom: 1px solid var(--border);
    padding-bottom: 0;
}
.stTabs [data-baseweb="tab"] {
    color: var(--text-muted); font-weight: 600;
    font-size: 11px; letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 12px 20px;
    border-bottom: 2px solid transparent;
    transition: color 150ms ease, border-color 150ms ease;
}
.stTabs [data-baseweb="tab"]:hover { color: var(--text-primary); }
.stTabs [aria-selected="true"] {
    color: var(--accent-teal) !important;
    border-bottom: 2px solid var(--accent-teal) !important;
    background: transparent !important;
}

/* Headings */
h2, h3, h4 {
    color: var(--text-primary) !important;
    letter-spacing: -0.01em; font-weight: 600 !important;
}
h2 { font-size: 16px !important; margin-top: 1.4rem !important;
     padding-bottom: 10px; border-bottom: 1px solid var(--border); }
h3 { font-size: 14px !important; }
h4 { font-size: 13px !important; }

/* Dataframes */
[data-testid="stDataFrame"] {
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    overflow: hidden !important;
    background: var(--bg-panel) !important;
}
[data-testid="stDataFrame"] [role="columnheader"] {
    background: var(--bg-elevated) !important;
    color: var(--text-muted) !important;
    font-size: 10px !important;
    font-weight: 600 !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    border-bottom: 1px solid var(--border) !important;
    padding: 10px 12px !important;
}
[data-testid="stDataFrame"] [role="gridcell"] {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 12px !important;
    color: var(--text-primary) !important;
    padding: 8px 12px !important;
    border-bottom: 1px solid rgba(31, 41, 55, 0.5) !important;
}
[data-testid="stDataFrame"] [role="row"]:nth-child(even) [role="gridcell"] {
    background: #0F141C !important;
}
[data-testid="stDataFrame"] [role="row"]:nth-child(odd) [role="gridcell"] {
    background: var(--bg-panel) !important;
}
[data-testid="stDataFrame"] [role="row"]:hover [role="gridcell"] {
    background: var(--bg-elevated) !important;
}

/* Alerts */
div[data-testid="stAlert"] {
    border-radius: 6px;
    border: 1px solid var(--border);
    border-left-width: 3px;
    background: var(--bg-panel);
}
div[data-testid="stAlert"] p {
    color: var(--text-primary) !important;
    font-size: 13px !important;
    line-height: 1.6;
}

/* Progress */
.stProgress > div > div > div > div {
    background: var(--accent-teal) !important;
}

/* Captions */
.stCaption, [data-testid="stCaptionContainer"] {
    color: var(--text-muted) !important;
    font-size: 11px !important;
}

/* Scrollbar */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: var(--bg-app); }
::-webkit-scrollbar-thumb {
    background: #334155; border-radius: 4px;
    transition: background 150ms ease;
}
::-webkit-scrollbar-thumb:hover { background: var(--accent-teal); }

/* Footer */
.fintrix-footer {
    text-align: center; margin-top: 56px;
    padding: 32px 20px 16px;
    border-top: 1px solid var(--border);
}
.fintrix-footer .brand {
    font-size: 12px; font-weight: 700;
    letter-spacing: 0.20em; text-transform: uppercase;
    color: var(--accent-gold); margin-bottom: 6px;
}
.fintrix-footer .tag {
    color: var(--text-muted); font-size: 10px;
    letter-spacing: 0.16em; text-transform: uppercase;
    font-weight: 500;
}

/* MOBILE */
@media (max-width: 768px) {
    .block-container { padding-left: 0.85rem; padding-right: 0.85rem; padding-top: 1rem; }
    .land-wrap { margin: 40px auto 30px; padding: 0 16px; }
    .land-title { font-size: 2.2rem !important; }
    .land-title::after { margin-top: 14px; width: 44px; }
    .land-tagline { font-size: 0.9rem !important; margin: 20px 0 10px 0; }
    .land-sub { font-size: 0.85rem !important; line-height: 1.6 !important; }
    .land-eyebrow { font-size: 10px !important; margin-bottom: 16px; }
    .land-stats { margin-top: 32px; max-width: 100%; }
    .land-stat { padding: 16px 20px; min-width: 100px; }
    .land-stat .num { font-size: 1.4rem; }
    .land-stat .lbl { font-size: 9px; }
    .land-features { grid-template-columns: 1fr; margin-top: 32px; }
    .land-feature { padding: 18px; }
    .hero-wrap { padding: 18px 20px !important; }
    .hero-title { font-size: 18px !important; }
    .hero-eyebrow { font-size: 9px !important; }
    .hero-sub { font-size: 11px !important; }
    .hero-quote { font-size: 11px !important; padding-top: 12px !important; }
    .status-pill { font-size: 9px !important; padding: 4px 10px !important; }
    .control-card { padding: 16px 18px !important; }
    .control-title { font-size: 10px !important; margin-bottom: 14px !important; }
    [data-testid="stMetric"] { padding: 12px 14px !important; }
    [data-testid="stMetricValue"] { font-size: 1.3rem !important; }
    [data-testid="stMetricLabel"] { font-size: 9px !important; }
    .stButton > button { padding: 0.7rem 1rem !important; font-size: 11px !important;
                         min-height: 42px !important; }
    .stTabs [data-baseweb="tab"] { font-size: 10px !important; padding: 9px 10px !important; }
    h2 { font-size: 14px !important; }
    h3 { font-size: 13px !important; }
    h4 { font-size: 12px !important; }
    [data-testid="stDataFrame"] [role="gridcell"] { font-size: 11px !important; }
    .fintrix-footer { margin-top: 40px; padding-top: 24px; }
    .fintrix-footer .brand { font-size: 10px; letter-spacing: 0.16em; }
    .fintrix-footer .tag { font-size: 9px; }
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────
# INSTRUMENT UNIVERSES
# ─────────────────────────────────────────────────────────
STANDARD_SYMBOLS = [
    "AARTIIND.NS", "ABB.NS", "ABBOTINDIA.NS", "ABCAPITAL.NS", "ABFRL.NS",
    "ACC.NS", "ADANIENT.NS", "ADANIGREEN.NS", "ADANIPORTS.NS", "ADANIENSOL.NS",
    "ADANIPOWER.NS", "ALKEM.NS", "AMBUJACEM.NS", "APOLLOHOSP.NS", "APOLLOTYRE.NS",
    "ASHOKLEY.NS", "ASIANPAINT.NS", "ASTRAL.NS", "ATUL.NS", "AUBANK.NS",
    "AUROPHARMA.NS", "AXISBANK.NS", "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS",
    "BALKRISIND.NS", "BALRAMCHIN.NS", "BANDHANBNK.NS", "BANKBARODA.NS", "BATAINDIA.NS",
    "BEL.NS", "BERGEPAINT.NS", "BHARATFORG.NS", "BHARTIARTL.NS", "BHEL.NS",
    "BIOCON.NS", "BOSCHLTD.NS", "BPCL.NS", "BRITANNIA.NS", "BSOFT.NS",
    "CANBK.NS", "CANFINHOME.NS", "CHAMBLFERT.NS", "CHOLAFIN.NS", "CIPLA.NS",
    "COALINDIA.NS", "COFORGE.NS", "COLPAL.NS", "CONCOR.NS", "COROMANDEL.NS",
    "CROMPTON.NS", "CUMMINSIND.NS", "CYIENT.NS", "DABUR.NS", "DALBHARAT.NS",
    "DEEPAKNTR.NS", "DELHIVERY.NS", "DIVISLAB.NS", "DLF.NS", "DRREDDY.NS",
    "EICHERMOT.NS", "ESCORTS.NS", "EXIDEIND.NS", "FEDERALBNK.NS", "FORTIS.NS",
    "GAIL.NS", "GLENMARK.NS", "GMRINFRA.NS", "GODREJCP.NS", "GODREJPROP.NS",
    "GRANULES.NS", "GRASIM.NS", "GUJGASLTD.NS", "HAL.NS", "HAVELLS.NS",
    "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS", "HEROMOTOCO.NS", "HINDALCO.NS",
    "HINDCOPPER.NS", "HINDPETRO.NS", "HINDUNILVR.NS", "ICICIBANK.NS", "ICICIGI.NS",
    "ICICIPRULI.NS", "IDEA.NS", "IDFCFIRSTB.NS", "IEX.NS", "IGL.NS",
    "INDHOTEL.NS", "INDIACEM.NS", "INDIAMART.NS", "INDIGO.NS", "INDUSINDBK.NS",
    "INDUSTOWER.NS", "INFY.NS", "IOC.NS", "IPCALAB.NS", "IRCTC.NS",
    "IRFC.NS", "ITC.NS", "JINDALSTEL.NS", "JIOFIN.NS", "JKCEMENT.NS",
    "JSWENERGY.NS", "JSWSTEEL.NS", "JUBLFOOD.NS", "KALYANKJIL.NS", "KEI.NS",
    "KFINTECH.NS", "KOTAKBANK.NS", "KPITTECH.NS", "LALPATHLAB.NS", "LICHSGFIN.NS",
    "LICI.NS", "LTIM.NS", "LT.NS", "LTTS.NS", "LUPIN.NS",
    "M&M.NS", "M&MFIN.NS", "MANAPPURAM.NS", "MARICO.NS", "MARUTI.NS",
    "MAXHEALTH.NS", "METROBRAND.NS", "MCX.NS", "MOTHERSON.NS", "MPHASIS.NS",
    "MRF.NS", "MUTHOOTFIN.NS", "NATIONALUM.NS", "NAUKRI.NS", "NAVINFLUOR.NS",
    "NESTLEIND.NS", "NHPC.NS", "NMDC.NS", "NTPC.NS", "OBEROIRLTY.NS",
    "OFSS.NS", "OIL.NS", "ONGC.NS", "PAGEIND.NS", "PAYTM.NS",
    "PEL.NS", "PERSISTENT.NS", "PETRONET.NS", "PFC.NS", "PHOENIXLTD.NS",
    "PIDILITIND.NS", "PIIND.NS", "PNB.NS", "POLYCAB.NS", "POWERGRID.NS",
    "PRESTIGE.NS", "PVRINOX.NS", "RAMCOCEM.NS", "RBLBANK.NS", "RECLTD.NS",
    "RELIANCE.NS", "RVNL.NS", "SAIL.NS", "SBICARD.NS", "SBILIFE.NS",
    "SBIN.NS", "SHREECEM.NS", "SHRIRAMFIN.NS", "SIEMENS.NS", "SOLARINDS.NS",
    "SONACOMS.NS", "SRF.NS", "SUNPHARMA.NS", "SUNTV.NS", "SUPREMEIND.NS",
    "SUZLON.NS", "SYNGENE.NS", "TATACOMM.NS", "TATACONSUM.NS", "TATAELXSI.NS",
    "TATAMOTORS.NS", "TATAPOWER.NS", "TATASTEEL.NS", "TCS.NS", "TECHM.NS",
    "TIINDIA.NS", "TITAN.NS", "TORNTPHARM.NS", "TORNTPOWER.NS", "TRENT.NS",
    "TRIDENT.NS", "TVSMOTOR.NS", "UBL.NS", "ULTRACEMCO.NS", "UNIONBANK.NS",
    "UNOMINDA.NS", "UPL.NS", "VBL.NS", "VEDL.NS", "VOLTAS.NS",
    "WIPRO.NS", "YESBANK.NS", "ZEEL.NS", "ZOMATO.NS", "ZYDUSLIFE.NS"
]

HIGH_VOL_SYMBOLS = [
    "BSE.NS", "MCX.NS", "RVNL.NS", "MAZDOCK.NS", "BHEL.NS",
    "GODREJPROP.NS", "PRESTIGE.NS", "DLF.NS", "PFC.NS", "RECLTD.NS",
    "SUZLON.NS", "IDEA.NS", "ZOMATO.NS", "PAYTM.NS", "IRFC.NS",
    "GMRINFRA.NS", "SAIL.NS", "TATACOMM.NS", "MOTHERSON.NS", "ADANIENT.NS",
    "ADANIPOWER.NS", "ADANIGREEN.NS", "ADANIENSOL.NS", "NATIONALUM.NS", "HINDCOPPER.NS",
    "IRB.NS", "INDUSTOWER.NS", "BANDHANBNK.NS", "PNB.NS", "BANKBARODA.NS",
    "CANBK.NS", "IDFCFIRSTB.NS", "RBLBANK.NS", "UNIONBANK.NS", "ABCAPITAL.NS",
    "JIOFIN.NS", "GVT&D.NS", "INOXWIND.NS", "VOLTAS.NS", "CHOLAFIN.NS",
    "SHRIRAMFIN.NS", "TRENT.NS", "HAL.NS", "BEL.NS", "COCHINSHIP.NS",
    "TATAMOTORS.NS", "TVSMOTOR.NS", "ASHOKLEY.NS", "BHARATFORG.NS", "HINDALCO.NS",
    "JINDALSTEL.NS", "JSWENERGY.NS", "POLYCAB.NS", "KEI.NS", "KPITTECH.NS",
    "COFORGE.NS", "EXIDEIND.NS", "FORTIS.NS", "GLENMARK.NS", "BIOCON.NS"
]

ALL_SYMBOLS = list(dict.fromkeys(
    [t.replace(".NS", "") for t in (STANDARD_SYMBOLS + HIGH_VOL_SYMBOLS)]
))

TIMEFRAME_MAP = {"15m": "15min", "30m": "30min", "45m": "45min", "60m": "60min"}


# ─────────────────────────────────────────────────────────
# QUANT TREND UNIVERSE (indices / macro + every stock)
# ─────────────────────────────────────────────────────────
QUANT_TREND_UNIVERSE = {
    "GSPC":       "S&P 500",
    "IXIC":       "Nasdaq Composite",
    "NDX":        "Nasdaq 100",
    "DJI":        "Dow Jones",
    "RUT":        "Russell 2000",
    "NSEI":       "Nifty 50",
    "BSESN":      "BSE Sensex",
    "NSEBANK":    "Bank Nifty",
    "INDIAVIX":   "India VIX",
    "FTSE":       "FTSE 100",
    "GDAXI":      "DAX",
    "FCHI":       "CAC 40",
    "STOXX50E":   "Euro Stoxx 50",
    "N225":       "Nikkei 225",
    "HSI":        "Hang Seng",
    "000001.SS":  "Shanghai Composite",
    "KS11":       "KOSPI",
    "AXJO":       "ASX 200",
    "STI":        "Straits Times",
    "GC=F":       "Gold",
    "SI=F":       "Silver",
    "HG=F":       "Copper",
    "PL=F":       "Platinum",
    "PA=F":       "Palladium",
    "CL=F":       "Crude Oil",
    "BZ=F":       "Brent Crude",
    "NG=F":       "Natural Gas",
    "VIX":        "VIX",
    "DX-Y.NYB":   "Dollar Index",
    "USDINR=X":   "USD/INR",
    "TNX":        "US 10Y Yield",
    "BTC-USD":    "Bitcoin",
    "ETH-USD":    "Ethereum",
    "CNXIT":      "NIFTY IT",
    "CNXAUTO":    "NIFTY Auto",
    "CNXPHARMA":  "NIFTY Pharma",
    "CNXMETAL":   "NIFTY Metal",
    "CNXENERGY":  "NIFTY Energy",
    "CNXINFRA":   "NIFTY Infra",
    "CNXREALTY":  "NIFTY Realty",
    "CNXFMCG":    "NIFTY FMCG",
    "CNXPSUBANK": "NIFTY PSU Bank",
    "CNXCMDT":    "NIFTY Commodities",
    "CRSLDX":     "NIFTY 500",
    "NSEMDCP50":  "NIFTY Midcap 50",
}


def to_yahoo_index_symbol(sym: str) -> str:
    """Map a raw index key to its Yahoo Finance symbol."""
    if any(ch in sym for ch in ["^", "=", "-"]) or "." in sym:
        return sym
    return "^" + sym


def _build_qt_universe():
    """Combined Quant Trend / Strong Buy universe: indices + every stock."""
    items = []
    seen = set()

    for key, disp in QUANT_TREND_UNIVERSE.items():
        ysym = to_yahoo_index_symbol(key)
        if ysym in seen:
            continue
        seen.add(ysym)
        items.append((ysym, disp))

    for t in ALL_SYMBOLS:
        ysym = f"{t}.NS"
        if ysym in seen:
            continue
        seen.add(ysym)
        items.append((ysym, t))

    return items


QT_UNIVERSE_ITEMS = _build_qt_universe()


# ─────────────────────────────────────────────────────────
# INDICATOR HELPERS
# ─────────────────────────────────────────────────────────
def ta_ema(series, length):
    return series.ewm(span=length, adjust=False).mean()

def ta_sma(series, length):
    return series.rolling(window=length).mean()

def ta_rma(series, length):
    alpha = 1 / length
    rma = np.full(len(series), np.nan)
    if len(series) >= length:
        rma[length - 1] = series.iloc[:length].mean()
        for i in range(length, len(series)):
            rma[i] = alpha * series.iloc[i] + (1 - alpha) * rma[i - 1]
    return pd.Series(rma, index=series.index)

def ta_stdev_pop(series, length):
    return series.rolling(window=length).std(ddof=0)


# ─────────────────────────────────────────────────────────
# CORE DETECTION ENGINE
# ─────────────────────────────────────────────────────────
def detect_signals(df):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.copy()
    df.columns = [str(c).lower() for c in df.columns]
    results = df.copy()

    results["ema_value"] = ta_ema(results["close"], 20)
    results["distance_pct"] = ((results["close"] - results["ema_value"]) / results["ema_value"]) * 100
    results["dist_stdev"] = ta_stdev_pop(results["distance_pct"], 100)
    results["exhaustion_band"] = -(results["dist_stdev"] * 2.5)

    results["vol_ma"] = ta_sma(results["volume"], 20)
    results["is_vol_surge"] = results["volume"] > (results["vol_ma"] * 2.0)

    dp = results["distance_pct"]
    results["is_turning_up"] = (dp > dp.shift(1)) & (dp.shift(1) < dp.shift(2))
    results["is_deep_exhaust"] = results["distance_pct"] <= results["exhaustion_band"]

    results["option_bottom_confirmed"] = (
        results["is_deep_exhaust"] & results["is_turning_up"] & results["is_vol_surge"]
    )

    di_len = 100
    high, low, close = results["high"], results["low"], results["close"]

    up_move = high - high.shift(1)
    down_move = low.shift(1) - low
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    tr = pd.concat([high - low, (high - close.shift(1)).abs(),
                    (low - close.shift(1)).abs()], axis=1).max(axis=1)

    tr_rma = ta_rma(tr, di_len)
    plus_dm_rma = ta_rma(pd.Series(plus_dm, index=results.index), di_len)
    minus_dm_rma = ta_rma(pd.Series(minus_dm, index=results.index), di_len)

    plus_di = np.where(tr_rma != 0, 100 * plus_dm_rma / tr_rma, 0.0)
    minus_di = np.where(tr_rma != 0, 100 * minus_dm_rma / tr_rma, 0.0)
    results["raw_di_diff"] = plus_di - minus_di

    results["signal_final"] = (
        results["option_bottom_confirmed"] & (results["raw_di_diff"] < -10)
    )
    return results


# ─────────────────────────────────────────────────────────
# STRONG BUY COMPOSITE SCORER
# ─────────────────────────────────────────────────────────
def score_bar(scanned, i, has_volume=True):
    """Score a single bar for strong-buy candidacy (0–100 composite).
    Returns dict with per-component scores, gate status, and tier."""
    if i < 1 or i >= len(scanned):
        return None

    bar = scanned.iloc[i]
    prev = scanned.iloc[i - 1]

    if (pd.isna(bar["close"]) or pd.isna(bar["distance_pct"])
            or pd.isna(bar["raw_di_diff"])):
        return None

    # ── 1. Exhaustion Depth (25%) ─────────────────────────
    dp = float(bar["distance_pct"])
    stdev = bar.get("dist_stdev", np.nan)
    z = dp / float(stdev) if (pd.notna(stdev) and float(stdev) > 0) else 0.0

    if abs(z) >= 2.5:
        exhaust_score = 100.0
    elif abs(z) <= 1.5:
        exhaust_score = 0.0
    else:
        exhaust_score = (abs(z) - 1.5) / 1.0 * 100.0
    exhaust_score = max(0.0, min(100.0, exhaust_score))

    # ── 2. Momentum Reversal (20%) ────────────────────────
    turning_bars = 0
    for k in range(i, 1, -1):
        cur_dp = scanned.iloc[k]["distance_pct"]
        prev_dp = scanned.iloc[k - 1]["distance_pct"]
        if pd.notna(cur_dp) and pd.notna(prev_dp) and cur_dp > prev_dp:
            turning_bars += 1
        else:
            break
    momentum_score = min(100.0, turning_bars * 25.0)

    # ── 3. Volume Quality (20%) ───────────────────────────
    if not has_volume:
        vol_ratio = float("nan")
        volume_score = 50.0
    else:
        vol_ma = bar.get("vol_ma", np.nan)
        vol_ratio = (float(bar["volume"]) / float(vol_ma)
                     if (pd.notna(vol_ma) and float(vol_ma) > 0) else 0.0)
        direction_mult = 1.0 if bar["close"] > bar["open"] else 0.4
        if vol_ratio <= 1.5:
            volume_score = 0.0
        else:
            volume_score = min(100.0, (vol_ratio - 1.5) * 100.0 * direction_mult)

    # ── 4. DI Transition (15%) ────────────────────────────
    bias = float(bar["raw_di_diff"])
    bias_3ago = scanned.iloc[max(0, i - 3)]["raw_di_diff"]
    bias_3ago = float(bias_3ago) if pd.notna(bias_3ago) else bias

    di_improve = 50.0 if bias > bias_3ago else 0.0
    di_ceiling = 50.0 if (-25.0 <= bias <= -8.0) else 0.0
    di_score = di_improve + di_ceiling

    # ── 5. Price Action (20%) ─────────────────────────────
    candle_score = 100.0 if bar["close"] > bar["open"] else (
        50.0 if bar["close"] > prev["close"] else 0.0
    )

    rng = float(bar["high"]) - float(bar["low"])
    close_pos = (float(bar["close"]) - float(bar["low"])) / rng if rng > 0 else 0.5
    close_pos_score = 100.0 if close_pos >= 0.6 else (close_pos / 0.6 * 100.0)

    engulf_score = 0.0
    if (bar["close"] > bar["open"] and prev["close"] < prev["open"]
            and bar["close"] >= prev["open"] and bar["open"] <= prev["close"]):
        engulf_score = 100.0

    pa_score = candle_score * 0.4 + close_pos_score * 0.3 + engulf_score * 0.3

    # ── Weighted total ────────────────────────────────────
    total = (exhaust_score * W_EXHAUSTION +
             momentum_score * W_MOMENTUM +
             volume_score * W_VOLUME +
             di_score * W_DI_TRANSITION +
             pa_score * W_PRICE_ACTION)

    # ── Hard gates ────────────────────────────────────────
    g1 = (z <= Z_SCORE_DEEP) or (dp <= DISTANCE_PCT_FLOOR)
    g2 = turning_bars >= TURNING_BARS_MIN
    g3 = bar["close"] > bar["open"]
    g4 = True if not has_volume else (vol_ratio >= VOL_RATIO_MIN)
    g5 = (bias <= DI_OVERSOLD_CEIL) and (bias > bias_3ago)

    gates_passed = int(sum([bool(g1), bool(g2), bool(g3), bool(g4), bool(g5)]))
    all_gates = gates_passed == 5

    if total >= TIER_STRONG_BUY and all_gates:
        tier = "STRONG BUY"
    elif total >= TIER_BUY and gates_passed >= 4:
        tier = "BUY"
    elif total >= TIER_WATCH and gates_passed >= 3:
        tier = "WATCH"
    elif total >= TIER_WEAK:
        tier = "WEAK"
    else:
        tier = "REJECT"

    return {
        "total":          round(total, 1),
        "tier":           tier,
        "gates_passed":   gates_passed,
        "z":              round(z, 2),
        "turning_bars":   int(turning_bars),
        "vol_ratio":      round(vol_ratio, 2) if pd.notna(vol_ratio) else None,
        "volume_available": bool(has_volume),
        "bias":           round(bias, 2),
        "bias_3ago":      round(bias_3ago, 2),
        "close_pos":      round(close_pos, 2),
        "exhaust_score":  round(exhaust_score, 1),
        "momentum_score": round(momentum_score, 1),
        "volume_score":   round(volume_score, 1),
        "di_score":       round(di_score, 1),
        "pa_score":       round(pa_score, 1),
        "g1": bool(g1), "g2": bool(g2), "g3": bool(g3),
        "g4": bool(g4), "g5": bool(g5),
    }


# ─────────────────────────────────────────────────────────
# BATCH FETCH (intraday)
# ─────────────────────────────────────────────────────────
def batch_fetch(tickers, period="60d", interval="15m"):
    symbols = [f"{t}.NS" if not t.endswith(".NS") else t for t in tickers]
    try:
        raw = yf.download(
            symbols, period=period, interval=interval,
            progress=False, auto_adjust=True, threads=True,
            group_by="ticker",
        )
    except Exception as e:
        return {}, f"Download error: {e}"

    if raw is None or raw.empty:
        return {}, "No data returned by provider"

    out = {}
    if isinstance(raw.columns, pd.MultiIndex):
        available = raw.columns.get_level_values(0).unique()
        for sym in symbols:
            if sym not in available:
                continue
            df = raw[sym].dropna(how="all")
            if df.empty:
                continue
            df.columns = [str(c).lower() for c in df.columns]
            out[sym.replace(".NS", "")] = df
    else:
        if len(symbols) == 1 and not raw.dropna(how="all").empty:
            df = raw.dropna(how="all")
            df.columns = [str(c).lower() for c in df.columns]
            out[symbols[0].replace(".NS", "")] = df

    return out, None


# ─────────────────────────────────────────────────────────
# QUANT TREND / STRONG BUY FETCH (daily bars)
# ─────────────────────────────────────────────────────────
@st.cache_data(ttl=1800, show_spinner=False)
def cached_quant_trend_fetch(symbols_tuple):
    if not symbols_tuple:
        return None, "No symbols"
    try:
        raw = yf.download(
            list(symbols_tuple), period="1y", interval="1d",
            progress=False, auto_adjust=True, threads=True,
            group_by="ticker",
        )
    except Exception as e:
        return None, f"Download error: {e}"
    if raw is None or raw.empty:
        return None, "No data returned"
    return raw, None


def _extract_symbol_df(raw, ysym, n_items):
    """Pull one symbol's frame from a yfinance multi/single download."""
    if isinstance(raw.columns, pd.MultiIndex):
        available = raw.columns.get_level_values(0).unique()
        if ysym not in available:
            return None
        df = raw[ysym].dropna(how="all")
    else:
        if n_items != 1:
            return None
        df = raw.dropna(how="all")

    if df is None or df.empty:
        return None

    df = df.copy()
    df.columns = [str(c).lower() for c in df.columns]

    has_volume = "volume" in df.columns
    if has_volume:
        df["volume"] = df["volume"].fillna(1.0).replace(0, 1.0)
        if float(df["volume"].max()) <= 1.0:
            has_volume = False
    else:
        df["volume"] = 1.0

    for col in ["open", "high", "low", "close"]:
        if col not in df.columns:
            return None

    return df, has_volume


# ─────────────────────────────────────────────────────────
# QUANT TREND SCAN
# ─────────────────────────────────────────────────────────
def scan_quant_trend(items, progress_cb=None):
    if not items:
        return None, "No symbols"

    yahoo_syms = tuple(y for y, _ in items)
    raw, err = cached_quant_trend_fetch(yahoo_syms)
    if err:
        return None, err

    results = []
    total = max(len(items), 1)

    for i, (ysym, disp) in enumerate(items, 1):
        try:
            extracted = _extract_symbol_df(raw, ysym, len(items))
            if extracted is None:
                if progress_cb: progress_cb(i / total)
                continue
            df, _ = extracted

            if len(df) < 100:
                if progress_cb: progress_cb(i / total)
                continue

            scanned = detect_signals(df)
            if len(scanned) == 0:
                if progress_cb: progress_cb(i / total)
                continue

            latest = scanned.iloc[-1]
            bias_val = latest["raw_di_diff"]
            if pd.isna(bias_val) or bias_val >= -10:
                if progress_cb: progress_cb(i / total)
                continue

            crossed_now = False
            if len(scanned) >= 2:
                prev_bias = scanned.iloc[-2]["raw_di_diff"]
                if pd.notna(prev_bias) and prev_bias >= -10:
                    crossed_now = True

            last_date = scanned.index[-1]
            date_str = (last_date.strftime("%d %b %Y")
                        if hasattr(last_date, "strftime") else str(last_date)[:10])

            results.append({
                "symbol":       ysym,
                "display":      disp,
                "close":        float(latest["close"]),
                "distance_pct": float(latest["distance_pct"]),
                "raw_di_diff":  float(bias_val),
                "crossed_now":  crossed_now,
                "date_str":     date_str,
            })
        except Exception:
            pass

        if progress_cb: progress_cb(i / total)

    return results, None


# ─────────────────────────────────────────────────────────
# STRONG BUY SCAN
# ─────────────────────────────────────────────────────────
def scan_strong_buy(items, lookback_bars=5, progress_cb=None):
    """Scan the combined universe for tiered buy signals on daily bars.
    Reports the most recent qualifying bar per instrument."""
    if not items:
        return None, "No symbols"

    yahoo_syms = tuple(y for y, _ in items)
    raw, err = cached_quant_trend_fetch(yahoo_syms)
    if err:
        return None, err

    results = []
    total = max(len(items), 1)

    for i, (ysym, disp) in enumerate(items, 1):
        try:
            extracted = _extract_symbol_df(raw, ysym, len(items))
            if extracted is None:
                if progress_cb: progress_cb(i / total)
                continue
            df, has_volume = extracted

            if len(df) < 100:
                if progress_cb: progress_cb(i / total)
                continue

            scanned = detect_signals(df)
            if len(scanned) < 100:
                if progress_cb: progress_cb(i / total)
                continue

            for offset in range(0, lookback_bars):
                idx = len(scanned) - 1 - offset
                if idx < 1:
                    break
                sc = score_bar(scanned, idx, has_volume=has_volume)
                if sc is None:
                    continue
                if sc["tier"] in ("STRONG BUY", "BUY", "WATCH"):
                    bar = scanned.iloc[idx]
                    dt = scanned.index[idx]
                    date_str = (dt.strftime("%d %b %Y")
                                if hasattr(dt, "strftime") else str(dt)[:10])
                    results.append({
                        "symbol":    ysym,
                        "display":   disp,
                        "date_str":  date_str,
                        "close":     float(bar["close"]),
                        "deviation": float(bar["distance_pct"]),
                        "bias":      float(bar["raw_di_diff"]),
                        "bars_ago":  offset,
                        **sc,
                    })
                    break
        except Exception:
            pass

        if progress_cb: progress_cb(i / total)

    return results, None


# ─────────────────────────────────────────────────────────
# PROCESS BATCH (intraday)
# ─────────────────────────────────────────────────────────
def process_batch(batch_data, timeframes, days_back=10,
                  progress_cb=None, ticker_cb=None):
    t0 = time.time()
    tf_map = [(tf, TIMEFRAME_MAP[tf]) for tf in timeframes if tf in TIMEFRAME_MAP]

    all_results = []
    errors = []
    diag_total = {"empty_data": 0, "stage_a": 0, "stage_b": 0, "final": 0}

    ist = pytz.timezone("Asia/Kolkata")
    cutoff = (datetime.now(ist) - timedelta(days=days_back)).date()

    now_ist = datetime.now(ist)
    is_live_market = (now_ist.weekday() < 5) and (
        (now_ist.hour > 9 or (now_ist.hour == 9 and now_ist.minute >= 15))
        and (now_ist.hour < 15 or (now_ist.hour == 15 and now_ist.minute <= 30))
    )

    items = list(batch_data.items())
    total = max(len(items), 1)

    for i, (ticker, raw) in enumerate(items, 1):
        try:
            if raw is None or raw.empty:
                diag_total["empty_data"] += 1
                if ticker_cb: ticker_cb(ticker, 0)
                if progress_cb: progress_cb(i / total)
                continue

            if not isinstance(raw.index, pd.DatetimeIndex):
                raw.index = pd.to_datetime(raw.index)

            if raw.index.tz is None:
                raw.index = raw.index.tz_localize("UTC").tz_convert("Asia/Kolkata")
            else:
                raw.index = raw.index.tz_convert("Asia/Kolkata")

            if isinstance(raw.columns, pd.MultiIndex):
                raw.columns = raw.columns.get_level_values(0)
            raw.columns = [str(c).lower() for c in raw.columns]

            if "volume" not in raw.columns:
                errors.append((ticker, "missing volume column"))
                if ticker_cb: ticker_cb(ticker, 0)
                if progress_cb: progress_cb(i / total)
                continue

            raw = raw[raw["volume"] > 0]
            if len(raw) < 100:
                if ticker_cb: ticker_cb(ticker, 0)
                if progress_cb: progress_cb(i / total)
                continue

            ticker_signals = 0
            for tf_name, resample_rule in tf_map:
                resampled = raw.resample(
                    resample_rule, origin="start_day", offset="9h15min",
                    label="left", closed="left",
                ).agg({
                    "open": "first", "high": "max",
                    "low": "min", "close": "last", "volume": "sum",
                }).dropna()

                if len(resampled) < 100:
                    continue

                if is_live_market and len(resampled) > 1:
                    resampled = resampled.iloc[:-1]

                scanned = detect_signals(resampled)

                diag_total["stage_a"] += int(scanned["option_bottom_confirmed"].sum())
                diag_total["stage_b"] += int((scanned["raw_di_diff"] < -10).sum())
                diag_total["final"] += int(scanned["signal_final"].sum())

                sigs = scanned[scanned["signal_final"]].copy()
                if not sigs.empty:
                    idx_name = sigs.index.name or "datetime"
                    sigs = sigs.reset_index().rename(columns={idx_name: "datetime"})
                    sigs["ticker"] = ticker
                    sigs["timeframe"] = tf_name
                    cols_out = ["datetime", "ticker", "timeframe", "close",
                                "distance_pct", "raw_di_diff"]
                    all_results.append(sigs[cols_out])
                    ticker_signals += len(sigs)

            if ticker_cb: ticker_cb(ticker, ticker_signals)

        except Exception as e:
            errors.append((ticker, str(e)))

        if progress_cb: progress_cb(i / total)

    elapsed = round(time.time() - t0, 1)

    if all_results:
        df = pd.concat(all_results, ignore_index=True)
        df = df[df["datetime"].dt.date >= cutoff]
    else:
        df = pd.DataFrame(columns=["datetime", "ticker", "timeframe",
                                    "close", "distance_pct", "raw_di_diff"])

    return {
        "results_df": df,
        "diag": diag_total,
        "errors": errors,
        "scan_time_s": elapsed,
        "cutoff": cutoff,
        "tickers_processed": len(items),
    }


# ─────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────
def market_status():
    now = datetime.now(pytz.timezone("Asia/Kolkata"))
    if now.weekday() >= 5:
        return False, "SESSION CLOSED"
    in_session = (
        (now.hour > 9 or (now.hour == 9 and now.minute >= 15))
        and (now.hour < 15 or (now.hour == 15 and now.minute <= 30))
    )
    return (True, "SESSION LIVE") if in_session else (False, "SESSION CLOSED")

def to_csv_bytes(df):
    if df is None or df.empty:
        return b""
    exp = df[["ticker", "distance_pct", "raw_di_diff"]].copy()
    exp.columns = ["Stock Name", "Dev %", "Bias"]
    return exp.to_csv(index=False).encode("utf-8")

@st.cache_data(ttl=600, show_spinner=False)
def cached_batch(tickers_tuple):
    return batch_fetch(list(tickers_tuple), period="60d", interval="15m")


# ─────────────────────────────────────────────────────────
# ANALYTICS (chart tab helpers)
# ─────────────────────────────────────────────────────────
def compute_signal_context(scanned, row):
    sig_dt = row["datetime"]
    if sig_dt in scanned.index:
        sig_pos = scanned.index.get_loc(sig_dt)
    else:
        sig_pos = int(scanned.index.get_indexer([sig_dt], method="nearest")[0])

    bar = scanned.iloc[sig_pos]
    vol_ma = bar.get("vol_ma", np.nan)
    vol_ratio = float(bar["volume"] / vol_ma) if (vol_ma and vol_ma > 0) else 0.0
    dev = float(bar["distance_pct"])
    bias = float(bar["raw_di_diff"])

    vol_score = min(100.0, max(0.0, (vol_ratio - 2.0) / 4.0 * 100))
    dev_score = min(100.0, abs(dev) / 12.0 * 100)
    bias_score = min(100.0, abs(bias) / 35.0 * 100)
    quality = round(0.30 * vol_score + 0.35 * dev_score + 0.35 * bias_score)

    if quality >= 80:   label = "Exceptional"
    elif quality >= 65: label = "Strong"
    elif quality >= 50: label = "Moderate"
    elif quality >= 35: label = "Weak"
    else:               label = "Marginal"

    lookback = scanned.iloc[max(0, sig_pos - 100):sig_pos + 1]
    recent_high = float(lookback["high"].max())
    recent_low  = float(lookback["low"].min())
    dist_from_high = (float(bar["close"]) - recent_high) / recent_high * 100
    dist_from_low  = (float(bar["close"]) - recent_low) / recent_low * 100

    bars_since = len(scanned) - 1 - sig_pos
    if sig_pos < len(scanned) - 1:
        current_close = float(scanned.iloc[-1]["close"])
        change_since = (current_close - float(bar["close"])) / float(bar["close"]) * 100
    else:
        change_since = 0.0

    return {
        "vol_ratio": vol_ratio, "vol_score": vol_score,
        "dev": dev, "bias": bias,
        "quality": quality, "quality_label": label,
        "dist_from_high": dist_from_high, "dist_from_low": dist_from_low,
        "bars_since": int(bars_since), "change_since": float(change_since),
        "sig_pos": int(sig_pos), "bar": bar,
        "recent_high": recent_high, "recent_low": recent_low,
    }


def get_current_mtf_state(raw):
    result = {}
    for tf_name, rule in TIMEFRAME_MAP.items():
        try:
            rs = raw.resample(rule, origin="start_day", offset="9h15min",
                              label="left", closed="left").agg({
                                  "open": "first", "high": "max", "low": "min",
                                  "close": "last", "volume": "sum"}).dropna()
            if len(rs) < 100:
                result[tf_name] = None
                continue
            scanned = detect_signals(rs)
            last = scanned.iloc[-1]
            vma = last.get("vol_ma", np.nan)
            vol_ratio = float(last["volume"] / vma) if (vma and vma > 0) else 0.0
            vol_score = min(100.0, max(0.0, (vol_ratio - 2.0) / 4.0 * 100))

            if bool(last["signal_final"]):
                status = "Active"
            elif bool(last["option_bottom_confirmed"]):
                status = "Exhaustion"
            elif float(last["raw_di_diff"]) < -10:
                status = "Bias Only"
            else:
                status = "Quiet"

            result[tf_name] = {
                "status": status,
                "signal": bool(last["signal_final"]),
                "bias": float(last["raw_di_diff"]),
                "dev": float(last["distance_pct"]),
                "vol_ratio": vol_ratio, "vol_score": vol_score,
            }
        except Exception:
            result[tf_name] = None
    return result


def build_pro_chart(scanned, row, ctx, window_days=7):
    sig_dt = row["datetime"]
    start = sig_dt - pd.Timedelta(days=window_days)
    end   = sig_dt + pd.Timedelta(days=2)
    win = scanned.loc[(scanned.index >= start) & (scanned.index <= end)].copy()
    if win.empty:
        return None

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        vertical_spacing=0.04, row_heights=[0.74, 0.26])

    fig.add_trace(go.Candlestick(
        x=win.index, open=win["open"], high=win["high"],
        low=win["low"], close=win["close"], name="Price",
        increasing_line_color=CANDLE_UP, decreasing_line_color=CANDLE_DOWN,
        increasing_fillcolor="rgba(34,197,94,0.35)",
        decreasing_fillcolor="rgba(239,68,68,0.35)",
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=win.index, y=win["ema_value"], name="Baseline",
        line=dict(color=EMA_PRIMARY, width=1.5), opacity=0.9,
        hovertemplate="Baseline: %{y:.2f}<extra></extra>",
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=[sig_dt], y=[float(ctx["bar"]["close"])],
        mode="markers",
        marker=dict(symbol="diamond", size=14, color=SIGNAL_MARKER,
                    line=dict(color="#E5E7EB", width=1.5)),
        name="Signal", hoverinfo="skip", showlegend=False,
    ), row=1, col=1)

    colors = [CANDLE_UP if c >= o else CANDLE_DOWN
              for o, c in zip(win["open"], win["close"])]
    fig.add_trace(go.Bar(
        x=win.index, y=win["volume"], name="Volume",
        marker_color=colors, marker_line_width=0, opacity=0.65,
    ), row=2, col=1)

    fig.update_layout(height=520, **PLOTLY_LAYOUT)
    fig.update_xaxes(rangeslider_visible=False)
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    return fig


def build_signal_timeline(ticker_df):
    fig = go.Figure()
    level_colors = {
        "15m": "#00D1B2", "30m": "#22C55E",
        "45m": "#C9A227", "60m": "#9CA3AF",
    }
    for tf in LEVEL_ORDER:
        sub = ticker_df[ticker_df["timeframe"] == tf]
        if sub.empty:
            continue
        fig.add_trace(go.Scatter(
            x=sub["datetime"], y=[LEVEL_LABEL[tf]] * len(sub),
            mode="markers",
            marker=dict(size=11, color=level_colors[tf],
                        line=dict(color="#0B0F14", width=1)),
            name=LEVEL_LABEL[tf],
            hovertemplate=f"{LEVEL_LABEL[tf]}<br>%{{x|%d %b %H:%M}}<extra></extra>",
        ))
    fig.update_layout(height=160, **PLOTLY_LAYOUT)
    fig.update_yaxes(categoryorder="array",
                     categoryarray=[LEVEL_LABEL[t] for t in reversed(LEVEL_ORDER)])
    return fig


# ─────────────────────────────────────────────────────────
# LANDING SCREEN
# ─────────────────────────────────────────────────────────
if not st.session_state.get("entered"):
    st.markdown(f"""
    <div class="land-wrap">
        <div class="land-eyebrow">{BRAND_TAG}</div>
        <h1 class="land-title">{BRAND_NAME}</h1>
        <p class="land-tagline">Institutional-Grade Signal Discovery</p>
        <p class="land-sub">
            A multi-level confluence engine that surfaces high-probability
            exhaustion patterns across four intraday analysis horizons.
        </p>
        <div class="land-stats">
            <div class="land-stat"><div class="num">04</div><div class="lbl">Levels</div></div>
            <div class="land-stat"><div class="num">02</div><div class="lbl">Stage Filters</div></div>
            <div class="land-stat"><div class="num">250+</div><div class="lbl">Instruments</div></div>
        </div>
        <div class="land-features">
            <div class="land-feature">
                <h4>Multi-Level Confluence</h4>
                <p>Independent detection across four horizons ensures only
                   durable signals reach the surface.</p>
            </div>
            <div class="land-feature">
                <h4>Quant Scoring</h4>
                <p>Every signal is graded 0–100 on quant, exhaustion depth,
                   and directional bias strength.</p>
            </div>
            <div class="land-feature">
                <h4>Deep Analytics</h4>
                <p>Candlestick overlays, level alignment matrix, and
                   automated analysis for every qualified hit.</p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    _, c, _ = st.columns([1, 1, 1])
    with c:
        if st.button("ENTER PLATFORM", use_container_width=True, type="primary"):
            st.session_state.entered = True
            st.rerun()
    st.stop()


# ─────────────────────────────────────────────────────────
# HERO
# ─────────────────────────────────────────────────────────
live, status_label = market_status()
pill_cls = "status-live" if live else "status-closed"
dot_cls  = "dot-live" if live else "dot-closed"

_rotating_quote = QUOTES[int(time.time() // 30) % len(QUOTES)]

st.markdown(f"""
<div class="hero-wrap">
    <div class="hero-eyebrow">{BRAND_TAG}</div>
    <div class="hero-title">{BRAND_NAME}</div>
    <p class="hero-sub">Multi-level confluence engine · Four intraday analysis horizons</p>
    <div class="status-pill {pill_cls}">
        <span class="dot {dot_cls}"></span> {status_label}
    </div>
    <p class="hero-quote">“{_rotating_quote}”</p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────
# CONTROL PANEL
# ─────────────────────────────────────────────────────────
st.markdown('<div class="control-card">', unsafe_allow_html=True)
st.markdown('<div class="control-title">Scan Configuration</div>', unsafe_allow_html=True)

rc1, rc2 = st.columns([2, 1])
with rc1:
    universe = st.radio(
        "Instrument Universe",
        ["Standard (~190)", "High Volatility (~60)", "Full (~250)"],
        index=2, horizontal=True,
    )
    if universe.startswith("Standard"):
        base = [t.replace(".NS", "") for t in STANDARD_SYMBOLS]
    elif universe.startswith("High"):
        base = [t.replace(".NS", "") for t in HIGH_VOL_SYMBOLS]
    else:
        base = ALL_SYMBOLS
with rc2:
    max_tickers = st.slider(
        "Max Instruments", min_value=10, max_value=len(base),
        value=len(base), step=10,
    )
tickers = base[:max_tickers]

rc3, rc4 = st.columns([3, 2])
with rc3:
    st.markdown('<div class="section-label">Analysis Levels</div>', unsafe_allow_html=True)
    lvl_cols = st.columns(4)
    lvl_1 = lvl_cols[0].checkbox("Level 1", value=True)
    lvl_2 = lvl_cols[1].checkbox("Level 2", value=True)
    lvl_3 = lvl_cols[2].checkbox("Level 3", value=True)
    lvl_4 = lvl_cols[3].checkbox("Level 4", value=True)
    selected_tfs = [tf for tf, on in
                    [("15m", lvl_1), ("30m", lvl_2),
                     ("45m", lvl_3), ("60m", lvl_4)] if on]
with rc4:
    days_back = st.slider("Look-back Window (days)", 5, 30, 10, 1)

st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
b1, b2, b3, b4 = st.columns([2, 1, 1, 1])
with b1:
    run_btn = st.button("RUN SCAN", use_container_width=True, type="primary")
with b2:
    refresh_btn = st.button("Refresh", use_container_width=True)
with b3:
    clear_btn = st.button("Clear", use_container_width=True)
with b4:
    if st.session_state.get("scan_out"):
        df_now = st.session_state.scan_out["results_df"]
        if not df_now.empty:
            st.download_button(
                "Export", data=to_csv_bytes(df_now),
                file_name=f"signals_{datetime.now():%Y%m%d_%H%M}.csv",
                mime="text/csv", use_container_width=True,
            )

st.markdown('</div>', unsafe_allow_html=True)

if clear_btn:
    st.session_state.scan_out = None
    st.session_state.qt_results = None
    st.session_state.sb_results = None
    st.rerun()

if refresh_btn:
    st.cache_data.clear()
    st.session_state.scan_out = None
    st.session_state.qt_results = None
    st.session_state.sb_results = None
    st.success("Cache cleared. Next scan will pull fresh data.")


# ─────────────────────────────────────────────────────────
# RUN SCAN (intraday)
# ─────────────────────────────────────────────────────────
if "scan_out" not in st.session_state:
    st.session_state.scan_out = None
if "qt_results" not in st.session_state:
    st.session_state.qt_results = None
if "sb_results" not in st.session_state:
    st.session_state.sb_results = None

if run_btn:
    if not selected_tfs:
        st.error("Select at least one level.")
        st.stop()
    if not tickers:
        st.error("No instruments selected.")
        st.stop()

    fetch_slot = st.empty()
    fetch_slot.info(f"Fetching data for {len(tickers)} instruments…")
    batch_data, fetch_err = cached_batch(tuple(tickers))

    if fetch_err:
        fetch_slot.empty()
        st.error(f"Fetch failed: {fetch_err}")
        st.stop()
    if not batch_data:
        fetch_slot.empty()
        st.error("No data returned. Try Refresh and scan again.")
        st.stop()

    fetch_slot.success(f"{len(batch_data)}/{len(tickers)} instruments loaded. Processing…")
    progress = st.progress(0.0, text="Detecting signals…")
    status_slot = st.empty()

    def _prog(p):
        progress.progress(min(p, 1.0), text=f"Scanning… {int(p*100)}%")

    def _tick(name, n):
        if n > 0:
            status_slot.success(f"{name} — {n} qualified")
        else:
            status_slot.info(f"{name}")

    out = process_batch(batch_data, selected_tfs, days_back=days_back,
                        progress_cb=_prog, ticker_cb=_tick)
    progress.empty()
    status_slot.empty()
    fetch_slot.empty()

    st.session_state.scan_out = out
    st.session_state.scan_meta = {
        "tickers_scanned": len(batch_data),
        "timeframes": selected_tfs,
        "days_back": days_back,
    }
    st.success(
        f"Scan complete — {len(out['results_df'])} signal(s) "
        f"across {len(batch_data)} instruments in {out['scan_time_s']}s."
    )


# ─────────────────────────────────────────────────────────
# RESULTS
# ─────────────────────────────────────────────────────────
out = st.session_state.scan_out

if out is None:
    st.info("Configure the scan above, then click RUN SCAN.")
    st.stop()

df   = out["results_df"]
diag = out["diag"]
meta = st.session_state.get("scan_meta", {})

levels_str = " · ".join([LEVEL_LABEL[t] for t in meta.get("timeframes", [])])

k1, k2, k3, k4 = st.columns(4)
k1.metric("Instruments Scanned", meta.get("tickers_scanned", out.get("tickers_processed", 0)))
k2.metric("Signals Detected", len(df),
          delta=f"{df['ticker'].nunique()} unique" if len(df) else "none")
k3.metric("Scan Duration", f"{out['scan_time_s']}s")
k4.metric("Active Levels", levels_str)

tab_sig, tab_qt, tab_strong, tab_chart, tab_diag, tab_err = st.tabs(
    ["SIGNALS", "QUANT TREND", "STRONG BUY", "CHART", "ANALYTICS", "NOTES"]
)


# ─── TAB 1: SIGNALS ─────────────────────────────────────
with tab_sig:
    if df.empty:
        st.info(f"No signals detected in the last {meta.get('days_back', 10)} days.")
    else:
        f1, f2, f3 = st.columns(3)
        with f1:
            tf_f = st.multiselect(
                "Level",
                options=sorted(df["timeframe"].unique().tolist()),
                default=sorted(df["timeframe"].unique().tolist()),
                format_func=lambda x: LEVEL_LABEL.get(x, x),
            )
        with f2:
            tk_f = st.multiselect(
                "Instrument",
                sorted(df["ticker"].unique().tolist()),
                default=[], placeholder="All instruments",
            )
        with f3:
            min_bias = st.slider(
                "Max Bias Threshold",
                float(df["raw_di_diff"].min()), 0.0, 0.0,
            )

        filt = df[df["timeframe"].isin(tf_f) & (df["raw_di_diff"] <= min_bias)]
        if tk_f:
            filt = filt[filt["ticker"].isin(tk_f)]
        filt = filt.sort_values(["datetime", "ticker"], ascending=[False, True])

        disp = filt.copy().reset_index(drop=True)
        disp.insert(0, "Rank", range(1, len(disp) + 1))
        disp["Timestamp"] = disp["datetime"].dt.strftime("%d %b %Y · %H:%M")
        disp["Instrument"] = disp["ticker"]
        disp["Level"] = disp["timeframe"].map(LEVEL_LABEL)
        disp["Last Price"] = disp["close"].round(2)
        disp["Deviation"] = disp["distance_pct"].round(2)
        disp["Bias"] = disp["raw_di_diff"].round(2)

        cols_show = ["Rank", "Timestamp", "Instrument", "Level",
                     "Last Price", "Deviation", "Bias"]
        disp = disp[cols_show]

        top3 = set(range(min(3, len(disp))))

        def _style_row(row):
            styles = [''] * len(row)
            if row.name in top3:
                styles = ['background-color: rgba(34, 197, 94, 0.10); '
                          'color: #22C55E; font-weight: 600'] * len(row)
            return styles

        styled = disp.style.apply(_style_row, axis=1)

        st.dataframe(
            styled,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Rank": st.column_config.NumberColumn("#", width="small"),
                "Timestamp": st.column_config.TextColumn("Timestamp", width="medium"),
                "Instrument": st.column_config.TextColumn("Instrument", width="small"),
                "Level": st.column_config.TextColumn("Level", width="small"),
                "Last Price": st.column_config.NumberColumn("Last", format="%.2f", width="small"),
                "Deviation": st.column_config.NumberColumn("Dev %", format="%.2f%%", width="small"),
                "Bias": st.column_config.NumberColumn("Bias", format="%.2f", width="small"),
            },
        )

        st.caption("Highlighted rows mark the three most recent signals.")


# ─── TAB 2: QUANT TREND ─────────────────────────────────
with tab_qt:
    st.markdown("#### Quant Trend · Cross-Below Detection")
    st.caption(
        "Combined scan across the index / macro universe and every stock in the platform list. "
        "Only instruments whose trend condition has triggered on the latest reading are surfaced here."
    )

    qtc1, qtc2 = st.columns([1, 2])
    with qtc1:
        qt_run = st.button(
            "RUN QUANT TREND",
            use_container_width=True,
            type="primary",
            key="qt_run_btn",
        )
    with qtc2:
        if st.session_state.get("qt_results"):
            qt_export_df = pd.DataFrame(st.session_state.qt_results)
            if not qt_export_df.empty:
                qt_export_df = qt_export_df.sort_values("raw_di_diff").reset_index(drop=True)
                exp = qt_export_df[["display", "close", "distance_pct", "raw_di_diff"]].copy()
                exp.columns = ["Instrument", "Last", "Dev %", "Bias"]
                st.download_button(
                    "Export Quant Trend",
                    data=exp.to_csv(index=False).encode("utf-8"),
                    file_name=f"quant_trend_{datetime.now():%Y%m%d_%H%M}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

    if qt_run:
        progress_qt = st.progress(0.0, text="Scanning instruments…")

        def _qt_prog(p):
            progress_qt.progress(min(p, 1.0), text=f"Scanning… {int(p*100)}%")

        qt_results, qt_err = scan_quant_trend(QT_UNIVERSE_ITEMS, progress_cb=_qt_prog)
        progress_qt.empty()

        if qt_err:
            st.error(f"Quant trend scan failed: {qt_err}")
        else:
            st.session_state.qt_results = qt_results
            st.session_state.qt_scan_ts = datetime.now(pytz.timezone("Asia/Kolkata"))

    qt_results = st.session_state.get("qt_results")

    if qt_results is None:
        st.info("Click 'RUN QUANT TREND' to surface instruments currently flagged by the quant trend.")
    elif not qt_results:
        st.success("No instruments are currently flagged. All clear.")
    else:
        scan_ts = st.session_state.get("qt_scan_ts")
        ts_str = scan_ts.strftime("%d %b %Y · %H:%M IST") if scan_ts else "—"

        m1, m2, m3 = st.columns(3)
        m1.metric("Flagged", len(qt_results))
        fresh = sum(1 for r in qt_results if r["crossed_now"])
        m2.metric("Fresh Crosses", fresh)
        m3.metric("Last Scan", ts_str)

        qt_df = pd.DataFrame(qt_results)
        qt_df = qt_df.sort_values("raw_di_diff").reset_index(drop=True)
        qt_df.insert(0, "Rank", range(1, len(qt_df) + 1))
        qt_df["Last"] = qt_df["close"].round(2)
        qt_df["Deviation"] = qt_df["distance_pct"].round(2)
        qt_df["Bias"] = qt_df["raw_di_diff"].round(2)
        qt_df["Status"] = qt_df["crossed_now"].apply(
            lambda x: "Fresh Cross" if x else "Sustained"
        )

        disp_qt = qt_df[[
            "Rank", "display", "date_str", "Last", "Deviation", "Bias", "Status"
        ]].copy()
        disp_qt.columns = ["#", "Instrument", "As Of", "Last", "Dev %", "Bias", "Status"]

        def _qt_style(row):
            if row["Status"] == "Fresh Cross":
                return ['background-color: rgba(239, 68, 68, 0.12); '
                        'color: #EF4444; font-weight: 600'] * len(row)
            return [''] * len(row)

        styled_qt = disp_qt.style.apply(_qt_style, axis=1)

        st.dataframe(
            styled_qt,
            use_container_width=True,
            hide_index=True,
            column_config={
                "#": st.column_config.NumberColumn("#", width="small"),
                "Instrument": st.column_config.TextColumn("Instrument", width="medium"),
                "As Of": st.column_config.TextColumn("As Of", width="small"),
                "Last": st.column_config.NumberColumn("Last", format="%.2f"),
                "Dev %": st.column_config.NumberColumn("Dev %", format="%.2f%%"),
                "Bias": st.column_config.NumberColumn("Bias", format="%.2f"),
                "Status": st.column_config.TextColumn("Status", width="small"),
            },
        )

        st.caption(
            "Fresh Cross marks instruments where the crossing occurred on the "
            "latest reading. Sustained marks instruments where the condition has persisted."
        )


# ─── TAB 3: STRONG BUY ──────────────────────────────────
with tab_strong:
    st.markdown("#### Strong Buy · Composite Signal Detection")
    st.caption(
        "Five-component composite scoring across exhaustion, momentum, volume, "
        "directional bias, and price action. Scans indices / macro / stocks; "
        "the most recent qualifying bar per instrument is reported. "
        "During market hours the current bar may still be forming."
    )

    sb1, sb2 = st.columns([1, 2])
    with sb1:
        sb_run = st.button(
            "RUN STRONG BUY",
            use_container_width=True,
            type="primary",
            key="sb_run_btn",
        )
    with sb2:
        sb_lookback = st.slider(
            "Look-back (bars)", min_value=1, max_value=15,
            value=5, step=1, key="sb_lookback",
        )

    if sb_run:
        progress_sb = st.progress(0.0, text="Scanning universe…")

        def _sb_prog(p):
            progress_sb.progress(min(p, 1.0), text=f"Scanning… {int(p*100)}%")

        sb_results, sb_err = scan_strong_buy(
            QT_UNIVERSE_ITEMS, lookback_bars=sb_lookback, progress_cb=_sb_prog,
        )
        progress_sb.empty()

        if sb_err:
            st.error(f"Strong buy scan failed: {sb_err}")
        else:
            st.session_state.sb_results = sb_results
            st.session_state.sb_scan_ts = datetime.now(pytz.timezone("Asia/Kolkata"))

    sb_results = st.session_state.get("sb_results")

    if sb_results is None:
        st.info("Click 'RUN STRONG BUY' to scan for tiered buy signals.")
    elif not sb_results:
        st.success("No qualifying buy signals in the current window.")
    else:
        scan_ts = st.session_state.get("sb_scan_ts")
        ts_str = scan_ts.strftime("%d %b %Y · %H:%M IST") if scan_ts else "—"

        n_strong = sum(1 for r in sb_results if r["tier"] == "STRONG BUY")
        n_buy    = sum(1 for r in sb_results if r["tier"] == "BUY")
        n_watch  = sum(1 for r in sb_results if r["tier"] == "WATCH")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Strong Buy", n_strong)
        m2.metric("Buy", n_buy)
        m3.metric("Watch", n_watch)
        m4.metric("Last Scan", ts_str)

        sb_df = pd.DataFrame(sb_results)
        exp = sb_df[["display", "date_str", "close", "deviation", "bias", "total", "tier"]].copy()
        exp.columns = ["Instrument", "As Of", "Last", "Dev %", "Bias", "Score", "Tier"]
        st.download_button(
            "Export Strong Buy",
            data=exp.to_csv(index=False).encode("utf-8"),
            file_name=f"strong_buy_{datetime.now():%Y%m%d_%H%M}.csv",
            mime="text/csv",
        )

        sb_df = sb_df.sort_values(["total", "bars_ago"], ascending=[False, True]).reset_index(drop=True)
        sb_df.insert(0, "Rank", range(1, len(sb_df) + 1))

        disp_sb = sb_df[[
            "Rank", "display", "date_str", "close", "deviation", "bias",
            "total", "tier", "bars_ago",
        ]].copy()
        disp_sb.columns = ["#", "Instrument", "As Of", "Last", "Dev %",
                           "Bias", "Score", "Tier", "Bars Ago"]

        def _sb_style(row):
            t = row["Tier"]
            if t == "STRONG BUY":
                return ['background-color: rgba(34, 197, 94, 0.15); '
                        'color: #22C55E; font-weight: 600'] * len(row)
            if t == "BUY":
                return ['background-color: rgba(0, 209, 178, 0.10); '
                        'color: #00D1B2; font-weight: 600'] * len(row)
            if t == "WATCH":
                return ['background-color: rgba(245, 158, 11, 0.08); '
                        'color: #F59E0B'] * len(row)
            return [''] * len(row)

        styled_sb = disp_sb.style.apply(_sb_style, axis=1)

        st.dataframe(
            styled_sb,
            use_container_width=True,
            hide_index=True,
            column_config={
                "#": st.column_config.NumberColumn("#", width="small"),
                "Instrument": st.column_config.TextColumn("Instrument", width="medium"),
                "As Of": st.column_config.TextColumn("As Of", width="small"),
                "Last": st.column_config.NumberColumn("Last", format="%.2f"),
                "Dev %": st.column_config.NumberColumn("Dev %", format="%.2f%%"),
                "Bias": st.column_config.NumberColumn("Bias", format="%.2f"),
                "Score": st.column_config.NumberColumn("Score", format="%.1f", width="small"),
                "Tier": st.column_config.TextColumn("Tier", width="small"),
                "Bars Ago": st.column_config.NumberColumn("Bars Ago", width="small"),
            },
        )

        # ── Per-signal breakdown ─────────────────────────
        st.markdown("#### Component Breakdown")
        labels = sb_df.apply(
            lambda r: f"{r['display']} · {r['date_str']} · {r['tier']} · {r['total']:.0f}/100",
            axis=1,
        ).tolist()
        pick_sb = st.selectbox("Select a signal for detailed breakdown", labels, key="sb_detail_pick")
        idx_sb = labels.index(pick_sb)
        r_sb = sb_df.iloc[idx_sb]

        comp_df = pd.DataFrame([
            {"Component": "Exhaustion Depth", "Weight": "25%",
             "Score": r_sb["exhaust_score"], "Detail": f"Z = {r_sb['z']:.2f}"},
            {"Component": "Momentum Reversal", "Weight": "20%",
             "Score": r_sb["momentum_score"], "Detail": f"{r_sb['turning_bars']} bars turning"},
            {"Component": "Volume Quality", "Weight": "20%",
             "Score": r_sb["volume_score"],
             "Detail": f"{r_sb['vol_ratio']:.2f}× avg" if r_sb["volume_available"] else "N/A (index)"},
            {"Component": "DI Transition", "Weight": "15%",
             "Score": r_sb["di_score"],
             "Detail": f"Bias {r_sb['bias']:.1f} (3ago {r_sb['bias_3ago']:.1f})"},
            {"Component": "Price Action", "Weight": "20%",
             "Score": r_sb["pa_score"], "Detail": f"Close pos {r_sb['close_pos']:.2f}"},
        ])

        st.dataframe(
            comp_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Component": st.column_config.TextColumn("Component"),
                "Weight": st.column_config.TextColumn("Weight", width="small"),
                "Score": st.column_config.ProgressColumn(
                    "Score", min_value=0, max_value=100, format="%.1f",
                ),
                "Detail": st.column_config.TextColumn("Detail"),
            },
        )

        # ── Hard gates ───────────────────────────────────
        st.markdown("#### Hard Gates")
        gates_df = pd.DataFrame([
            {"Gate": "G1 · Deep Exhaustion",
             "Status": "✓ Pass" if r_sb["g1"] else "✗ Fail"},
            {"Gate": "G2 · Multi-bar Turn (≥3)",
             "Status": "✓ Pass" if r_sb["g2"] else "✗ Fail"},
            {"Gate": "G3 · Bullish Close",
             "Status": "✓ Pass" if r_sb["g3"] else "✗ Fail"},
            {"Gate": "G4 · Institutional Volume (≥2×)",
             "Status": "✓ Pass" if r_sb["g4"] else "✗ Fail"},
            {"Gate": "G5 · DI Improving",
             "Status": "✓ Pass" if r_sb["g5"] else "✗ Fail"},
        ])

        def _gate_style(val):
            v = str(val)
            if v.startswith("✓"):
                return "color: #22C55E; font-weight: 600;"
            if v.startswith("✗"):
                return "color: #EF4444; font-weight: 600;"
            return ""

        styled_gates = gates_df.style.map(_gate_style, subset=["Status"])

        st.dataframe(styled_gates, use_container_width=True, hide_index=True)

        st.caption(
            f"Total Score: {r_sb['total']:.1f}/100 · "
            f"Gates Passed: {r_sb['gates_passed']}/5 · "
            f"Tier: {r_sb['tier']}"
        )


# ─── TAB 4: CHART ───────────────────────────────────────
with tab_chart:
    if df.empty:
        st.info("No signals available — run a scan with at least one qualified hit.")
    else:
        labels = df.apply(
            lambda r: f"{r['ticker']} · {LEVEL_LABEL[r['timeframe']]} · "
                      f"{r['datetime']:%d %b %Y %H:%M}",
            axis=1,
        ).tolist()
        pick = st.selectbox("Select a signal", labels, key="chart_pick")
        idx = labels.index(pick)
        row = df.iloc[idx]

        data, ferr = cached_batch((row["ticker"],))
        if ferr or row["ticker"] not in data:
            st.error(f"Could not load data for {row['ticker']}. Try refreshing.")
        else:
            raw = data[row["ticker"]].copy()
            if not isinstance(raw.index, pd.DatetimeIndex):
                raw.index = pd.to_datetime(raw.index)
            if raw.index.tz is None:
                raw.index = raw.index.tz_localize("UTC").tz_convert("Asia/Kolkata")
            else:
                raw.index = raw.index.tz_convert("Asia/Kolkata")

            rule = TIMEFRAME_MAP[row["timeframe"]]
            rs = raw.resample(
                rule, origin="start_day", offset="9h15min",
                label="left", closed="left",
            ).agg({
                "open": "first", "high": "max", "low": "min",
                "close": "last", "volume": "sum",
            }).dropna()

            scanned = detect_signals(rs)
            ctx = compute_signal_context(scanned, row)
            mtf = get_current_mtf_state(raw)

            q1, q2, q3, q4, q5 = st.columns(5)
            q1.metric("Signal Quality", f"{ctx['quality']}/100", ctx["quality_label"])
            q2.metric("Quant Score", f"{ctx['vol_score']:.0f}/100",
                      "high" if ctx['vol_score'] >= 50 else "moderate")
            q3.metric("Deviation", f"{ctx['dev']:.2f}%")
            q4.metric("Bias", f"{ctx['bias']:.2f}")
            q5.metric("Bars Since", ctx["bars_since"], f"{ctx['change_since']:+.2f}%")

            st.markdown("#### Price Action · Signal Overlay")
            fig = build_pro_chart(scanned, row, ctx, window_days=7)
            if fig is not None:
                st.plotly_chart(fig, use_container_width=True,
                                config={"displayModeBar": True, "displaylogo": False})
            else:
                st.warning("No price bars available around this signal.")

            st.markdown("#### Level Alignment Matrix")
            mtf_rows = []
            for tf_name in LEVEL_ORDER:
                state = mtf.get(tf_name)
                if state is None:
                    mtf_rows.append({
                        "Level": LEVEL_LABEL[tf_name], "Status": "—",
                        "Bias": "—", "Deviation": "—", "Quant Score": "—",
                    })
                else:
                    mtf_rows.append({
                        "Level": LEVEL_LABEL[tf_name],
                        "Status": state["status"],
                        "Bias": round(state["bias"], 2),
                        "Deviation": round(state["dev"], 2),
                        "Quant Score": round(state["vol_score"], 0),
                    })
            mtf_df = pd.DataFrame(mtf_rows)

            def _style_status(val):
                v = str(val)
                if v == "Active":
                    return "background-color: rgba(34,197,94,0.12); color: #22C55E; font-weight: 600;"
                if v == "Exhaustion":
                    return "background-color: rgba(245,158,11,0.12); color: #F59E0B; font-weight: 600;"
                if v == "Bias Only":
                    return "background-color: rgba(0,209,178,0.10); color: #00D1B2; font-weight: 600;"
                if v == "Quiet":
                    return "color: #9CA3AF;"
                return ""

            styled_mtf = mtf_df.style.map(_style_status, subset=["Status"])

            st.dataframe(
                styled_mtf,
                use_container_width=True, hide_index=True,
                column_config={
                    "Level": st.column_config.TextColumn("Level", width="small"),
                    "Status": st.column_config.TextColumn("Status", width="medium"),
                    "Bias": st.column_config.NumberColumn("Bias", format="%.2f"),
                    "Deviation": st.column_config.NumberColumn("Dev %", format="%.2f%%"),
                    "Quant Score": st.column_config.NumberColumn("Quant Score", format="%.0f"),
                },
            )

            ticker_hist = df[df["ticker"] == row["ticker"]].copy()
            if len(ticker_hist) >= 1:
                st.markdown("#### Signal History · This Instrument")
                timeline_fig = build_signal_timeline(ticker_hist)
                st.plotly_chart(timeline_fig, use_container_width=True,
                                config={"displayModeBar": False})

            st.markdown("#### Swing Context")
            s1, s2, s3, s4 = st.columns(4)
            s1.metric("Recent High", f"{ctx['recent_high']:.2f}",
                      f"{ctx['dist_from_high']:.2f}%")
            s2.metric("Recent Low", f"{ctx['recent_low']:.2f}",
                      f"{ctx['dist_from_low']:+.2f}%")
            s3.metric("Bars Since Signal", ctx["bars_since"])
            s4.metric("Change Since", f"{ctx['change_since']:+.2f}%")

            related = df[(df["ticker"] == row["ticker"])].copy()
            if len(related) > 1:
                related = related.drop(df.index[idx]) if idx in df.index else related
                if not related.empty:
                    st.markdown("#### Related Signals · Same Instrument")
                    rel = related.reset_index(drop=True)
                    rel.insert(0, "Rank", range(1, len(rel) + 1))
                    rel["Timestamp"] = rel["datetime"].dt.strftime("%d %b %Y · %H:%M")
                    rel["Level"] = rel["timeframe"].map(LEVEL_LABEL)
                    rel["Last Price"] = rel["close"].round(2)
                    rel["Deviation"] = rel["distance_pct"].round(2)
                    rel["Bias"] = rel["raw_di_diff"].round(2)
                    st.dataframe(
                        rel[["Rank", "Timestamp", "Level", "Last Price",
                             "Deviation", "Bias"]],
                        use_container_width=True, hide_index=True,
                        column_config={
                            "Rank": st.column_config.NumberColumn("#", width="small"),
                            "Timestamp": st.column_config.TextColumn("Timestamp", width="medium"),
                            "Level": st.column_config.TextColumn("Level", width="small"),
                            "Last Price": st.column_config.NumberColumn("Last", format="%.2f"),
                            "Deviation": st.column_config.NumberColumn("Dev %", format="%.2f%%"),
                            "Bias": st.column_config.NumberColumn("Bias", format="%.2f"),
                        },
                    )


# ─── TAB 5: ANALYTICS ───────────────────────────────────
with tab_diag:
    st.markdown("### Detection Funnel")
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Filter 1 Match", diag["stage_a"])
    d2.metric("Filter 2 Match", diag["stage_b"])
    d3.metric("Qualified", diag["final"])
    d4.metric("No Data", diag["empty_data"])
    st.caption(
        f"Window cutoff: {out['cutoff']} · Duration: {out['scan_time_s']}s · "
        f"Instruments processed: {out.get('tickers_processed', 0)}"
    )


# ─── TAB 6: NOTES ───────────────────────────────────────
with tab_err:
    if not out["errors"]:
        st.success("No exceptions — all instruments processed cleanly.")
    else:
        st.warning(f"{len(out['errors'])} instrument(s) returned a processing note.")
        st.dataframe(pd.DataFrame(out["errors"], columns=["Instrument", "Note"]),
                     use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────────────────
st.markdown(f"""
<div class="fintrix-footer">
    <div class="brand">{BRAND_NAME}</div>
    <div class="tag">{BRAND_TAG}</div>
</div>
""", unsafe_allow_html=True)
