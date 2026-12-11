"""
Interactive Analytics Dashboard
================================
Run with:
    pip install streamlit pandas plotly openpyxl
    streamlit run app.py

Data: put an Excel/CSV file next to this script (e.g. data.xlsx) or upload one
from the sidebar. If nothing is found, a built-in sample dataset is used.
Tip: the design is built for Streamlit's *Light* theme (menu -> Settings -> Theme).
"""
from __future__ import annotations

import hashlib
import html
import inspect
import io
import math
import re
import warnings
from collections import defaultdict
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(layout="wide", page_title="Interactive Analytics Dashboard", page_icon="📊")
st.markdown(
    """
    <style>
    /* মূল ব্যাকগ্রাউন্ড এবং সাইডবার সবসময় সাদা/হালকা রাখার জন্য */
    [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #FFFFFF !important;
        color: #000000 !important;
    }
    [data-testid="stSidebar"] {
        background-color: #F0F2F6 !important;
    }
    /* সাইডবারের সাধারণ লেখা কালো করার জন্য */
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] small {
        color: #000000 !important;
    }
    /* কালো ইনপুট বক্স এবং ড্রপডাউনের ভেতরের লেখা সাদা রাখার জন্য */
    [data-testid="stFileUploaderDropzone"],
    [data-testid="stFileUploaderDropzone"] *,
    [data-baseweb="select"] > div,
    [data-baseweb="select"] span,
    [data-baseweb="select"] input {
        color: #FFFFFF !important;
    }
    /* চার্টের লেখা কালো রাখার জন্য */
    .js-plotly-plot .plotly text {
        fill: #000000 !important;
        color: #000000 !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)
# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------
DEFAULT_FILES = [
    "data.xlsx",
    "data.csv",
    "combined_university_student_survey-1__2_.xlsx",
    "combined_university_student_survey.xlsx",
    "cleaned_student_survey.csv",
]
COUNT_LABEL = "— Count of records —"
NONE_LABEL = "None"
VAL = "_v"  # internal name of the aggregated value column
OTHER_LEVELS = ("Other", "Missing")
AGG_FUNCS = {"Mean": "mean", "Median": "median", "Sum": "sum", "Max": "max", "Min": "min"}
AGG_OPTIONS = ["Mean", "Median", "Sum", "Count", "Max", "Min"]
METRIC_HINTS = ("spend", "spent", "sales", "revenue", "amount", "total", "price", "cost",
                "income", "profit", "salary", "expense", "value")
CAT_KEYWORDS = ("year", "category", "status", "gender", "method", "type", "source",
                "region", "segment", "group", "department", "arrangement")

PALETTES = {
    "Vibrant": ["#6C5CE7", "#00B894", "#FF6B6B", "#0984E3", "#FDCB6E", "#E17055",
                "#00CEC9", "#E84393", "#A29BFE", "#55EFC4"],
    "Bold": px.colors.qualitative.Bold,
    "Vivid": px.colors.qualitative.Vivid,
    "Safe": px.colors.qualitative.Safe,
}

CHART_ORDER = [
    "Bar Chart (Grouped / Stacked)",
    "Horizontal Bar Chart",
    "Donut Chart",
    "Line / Area Chart",
    "Radar Chart",
    "Scatter Plot",
    "Correlation Heatmap",
]
ROW_PATTERN = [2, 3, 2]  # responsive grid: 2 columns, 3 columns, 2 columns, repeat

KPI_COLORS = [
    ("#10B981", "#059669"),  # green
    ("#FF6B6B", "#EE5253"),  # coral red
    ("#8B5CF6", "#6D28D9"),  # purple
    ("#38BDF8", "#0EA5E9"),  # sky blue
]

PLOT_CONFIG = {"displaylogo": False, "responsive": True,
               "modeBarButtonsToRemove": ["lasso2d", "select2d"]}

# Streamlit 1.50+ deprecates `use_container_width=True` in favour of `width="stretch"`.
# Older versions only know `use_container_width`, so pick whichever the installed version supports.
def _st_version() -> tuple:
    try:
        return tuple(int(p) for p in re.findall(r"\d+", st.__version__)[:2])
    except Exception:
        return (0, 0)


_NEW_WIDTH_API = _st_version() >= (1, 50)
STRETCH = {"width": "stretch"} if _NEW_WIDTH_API else {"use_container_width": True}
STRETCH_PLOT = STRETCH
STRETCH_DF = STRETCH

CSS = """
<style>
html, body, .stApp { background-color: #F4F6F9; }
[data-testid="stHeader"] { background: rgba(244,246,249,0); }
.block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1650px; }
[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E7EBF1; }
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3,
[data-testid="stMain"] h4, [data-testid="stMain"] label, [data-testid="stMain"] p { color: #1F2937; }

.dash-title { font-size: 1.85rem; font-weight: 800; color: #111827; margin: 0 0 .1rem 0; letter-spacing: -.5px; }
.dash-sub { color: #6B7280; font-size: .92rem; margin-bottom: 1rem; }
.chip { display:inline-block; background:#EEF2FF; color:#4338CA; border-radius:999px;
        padding:2px 10px; font-size:.78rem; font-weight:600; margin-right:6px; }

/* KPI cards */
.kpi-card { border-radius: 12px; padding: 1rem 1.2rem; color: #FFFFFF; min-height: 128px;
            box-shadow: 0 6px 16px rgba(16,24,40,.14); }
.kpi-top { display:flex; justify-content:space-between; align-items:center; }
.kpi-title { font-size: .82rem; font-weight: 600; letter-spacing: .4px; text-transform: uppercase; opacity: .92; }
.kpi-icon { font-size: 1.35rem; opacity: .95; }
.kpi-value { font-size: 2.35rem; font-weight: 800; line-height: 1.15; margin: .35rem 0 .15rem 0; color:#FFFFFF; }
.kpi-sub { font-size: .8rem; opacity: .92; }

/* White chart cards (containers created with key "dashcard-...") */
div[class*="st-key-dashcard-"] { background: #FFFFFF; border: 1px solid #E7EBF1; border-radius: 10px;
    box-shadow: 0 2px 10px rgba(16,24,40,.07); padding: .9rem 1rem .6rem 1rem; margin-bottom: .75rem; }
.card-title { font-size: 1.02rem; font-weight: 700; color: #111827; margin: 0; }
.card-sub { font-size: .78rem; color: #6B7280; margin: 0 0 .35rem 0; }
</style>
"""

# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------
def esc(x) -> str:
    return html.escape(str(x))


def trunc(text, n: int = 40) -> str:
    """Shorten text on a word boundary where possible."""
    s = str(text)
    if len(s) <= n:
        return s
    cut = s[: n - 1].rstrip()
    if " " in cut and len(cut.split()) > 3:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:-/") + "…"


def fmt_num(v) -> str:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "—"
    if not np.isfinite(v):
        return "—"
    a = abs(v)
    if a >= 1e9:
        return f"{v / 1e9:.2f}B"
    if a >= 1e6:
        return f"{v / 1e6:.2f}M"
    if a >= 100:
        return f"{v:,.0f}"
    return f"{v:,.2f}"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def show_chart(fig, key: str) -> None:
    st.plotly_chart(fig, key=key, config=PLOT_CONFIG, **STRETCH_PLOT)


# ----------------------------------------------------------------------------
# Data loading
# ----------------------------------------------------------------------------
def find_default_file():
    bases = []
    try:
        bases.append(Path(__file__).resolve().parent)
    except NameError:
        pass
    bases.append(Path.cwd())
    for b in bases:
        for name in DEFAULT_FILES:
            p = b / name
            if p.is_file():
                return p
    for b in bases:
        for pattern in ("*.xlsx", "*.csv"):
            for p in sorted(b.glob(pattern)):
                if not p.name.startswith(("~$", ".")) and any(k in p.name.lower() for k in ("survey", "data")):
                    return p
    return None


@st.cache_data(show_spinner=False)
def list_sheets(file_bytes: bytes, name: str):
    if name.lower().endswith(".csv"):
        return ["(csv)"]
    with pd.ExcelFile(io.BytesIO(file_bytes), engine="openpyxl") as xl:
        return list(xl.sheet_names)


@st.cache_data(show_spinner="Loading data…")
def load_table(file_bytes: bytes, name: str, sheet: str) -> pd.DataFrame:
    if name.lower().endswith(".csv"):
        try:
            return pd.read_csv(io.BytesIO(file_bytes), sep=None, engine="python", encoding="utf-8-sig")
        except UnicodeDecodeError:
            return pd.read_csv(io.BytesIO(file_bytes), sep=None, engine="python", encoding="latin-1")
    return pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet, engine="openpyxl")


def make_sample_data(n: int = 300, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 330, n), unit="D")
    df = pd.DataFrame({
        "Order Date": dates,
        "Region": rng.choice(["North", "South", "East", "West", "Central"], n),
        "Category": rng.choice(["Electronics", "Clothing", "Home", "Sports", "Beauty", "Books"], n,
                               p=[.25, .2, .2, .15, .1, .1]),
        "Segment": rng.choice(["Consumer", "Corporate", "Small Business"], n),
        "Quantity": rng.integers(1, 12, n),
        "Unit Price": rng.normal(80, 25, n).clip(5).round(2),
        "Discount %": rng.choice([0, 5, 10, 15, 20], n),
        "Rating": rng.integers(1, 6, n).astype(float),
    })
    df["Sales"] = (df["Quantity"] * df["Unit Price"] * (1 - df["Discount %"] / 100)).round(2)
    df["Profit"] = (df["Sales"] * rng.normal(0.18, 0.1, n)).round(2)
    for c in ["Sales", "Rating", "Region"]:
        df.loc[rng.choice(n, 8, replace=False), c] = np.nan
    return df.sort_values("Order Date").reset_index(drop=True)


# ----------------------------------------------------------------------------
# Data preparation (type detection, cleaning, missing values)
# ----------------------------------------------------------------------------
_STEMS = [
    r"^(?:approximately|approx\.?)\s+",
    r"^how much (?:do |did )?you\s+",
    r"^(?:what|which) (?:is|are) (?:your|the)\s+",
    r"^do you\s+",
]
_NUM_RE = re.compile(r"\d[\d,]*\.?\d*")
_DATE_SHAPE = re.compile(
    r"^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}(?:[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\s?[AaPp][Mm])?)?$")
_MISSING_TOKENS = {"nan", "null", "n/a", "na", "#n/a", "nat"}


def make_label(col) -> tuple[str, str | None]:
    """Readable short column label. Returns (label, bracket_group_prefix)."""
    raw = str(col).strip()
    prefix = None
    m = re.search(r"\[([^\]]+)\]\s*$", raw)
    if m:
        prefix = raw[: m.start()].strip()
        s = m.group(1)
    else:
        s = re.sub(r"^\s*(?:q(?:uestion)?\s*)?\d+\s*[\.\):\-]\s*", "", raw, flags=re.I)
        s = s.split("?")[0]
        for stem in _STEMS:
            s = re.sub(stem, "", s, flags=re.I)
    cleaned = re.sub(r"\s*\([^)]*\)", "", s)
    s = cleaned if cleaned.strip() else s
    s = re.sub(r"\s+", " ", s).strip(" -:.")
    s = s[:1].upper() + s[1:]
    return (trunc(s, 50) or raw), prefix


def clean_cell(v):
    if isinstance(v, str):
        s = re.sub(r"\s+", " ", v).strip()
        return np.nan if (s == "" or s.lower() in _MISSING_TOKENS) else s
    if v is None:
        return np.nan
    try:
        if pd.isna(v):
            return np.nan
    except (TypeError, ValueError):
        pass
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        return str(int(v)) if float(v).is_integer() else str(v)
    return str(v)


def range_to_value(v):
    """'1001 - 3000 BDT' -> 2000.5, 'Above 5000' -> 6000, 'Below 5,000' -> 2500, '0 BDT (None)' -> 0."""
    if not isinstance(v, str):
        return np.nan
    s = v.strip().lower()
    if re.search(r"almost every ?day|every ?day", s):
        return 7.0
    nums = []
    for tok in _NUM_RE.findall(s):
        try:
            nums.append(float(tok.replace(",", "").rstrip(".")))
        except ValueError:
            continue
    if not nums:
        return np.nan
    if len(nums) >= 2:
        return (nums[0] + nums[1]) / 2.0
    n = nums[0]
    if re.search(r"(below|under|less than|up to|upto)", s) or s.startswith("<"):
        return n / 2.0
    if re.search(r"(above|over|more than|at least)", s) or "+" in s or s.startswith(">"):
        return n * 1.2
    return n


def _to_datetime(s: pd.Series, dayfirst: bool) -> pd.Series:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            return pd.to_datetime(s, errors="coerce", dayfirst=dayfirst, format="mixed")
        except (TypeError, ValueError):
            return pd.to_datetime(s, errors="coerce", dayfirst=dayfirst)


def _harmonize(s: pd.Series) -> pd.Series:
    """Merge spellings that differ only by case/spacing ('No, never' vs 'No, Never')."""
    key = s.str.lower().str.replace(r"\s+", " ", regex=True)
    canon = s.groupby(key).agg(lambda x: x.value_counts().index[0])
    return key.map(canon)


def prepare_data(raw: pd.DataFrame):
    df = raw.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df = df.loc[:, ~pd.Index(df.columns).duplicated()]
    df = df.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)

    # --- readable, unique labels
    used: dict[str, int] = {}
    new_cols, original, prefix_of = [], {}, {}
    for c in df.columns:
        lab, prefix = make_label(c)
        n = used.get(lab, 0)
        used[lab] = n + 1
        lab = lab if n == 0 else f"{lab} ({n + 1})"
        new_cols.append(lab)
        original[lab] = str(c)
        if prefix:
            prefix_of[lab] = prefix
    df.columns = new_cols

    meta = dict(cats=[], nums=[], dates=[], derived={}, twin={}, original=original, groups={})
    for col in list(df.columns):
        s = df[col]
        if pd.api.types.is_datetime64_any_dtype(s):
            meta["dates"].append(col)
            continue
        if pd.api.types.is_bool_dtype(s):
            df[col] = s.map({True: "Yes", False: "No"}).fillna("Missing")
            meta["cats"].append(col)
            continue
        if pd.api.types.is_numeric_dtype(s):
            df[col] = pd.to_numeric(s, errors="coerce")
            if df[col].notna().sum() == 0:
                df = df.drop(columns=col)
                continue
            meta["nums"].append(col)
            continue

        s = s.astype(object).map(clean_cell)
        nn = int(s.notna().sum())
        if nn == 0:
            df = df.drop(columns=col)
            continue

        # numeric stored as text
        num = pd.to_numeric(s.str.replace(",", "", regex=False), errors="coerce")
        if num.notna().sum() >= 0.9 * nn:
            df[col] = num
            meta["nums"].append(col)
            continue

        # dates stored as text
        if s.dropna().str.match(_DATE_SHAPE).mean() >= 0.9:
            a, b = _to_datetime(s, False), _to_datetime(s, True)
            dt = a if a.notna().sum() >= b.notna().sum() else b
            if dt.notna().sum() >= 0.9 * nn:
                df[col] = dt
                meta["dates"].append(col)
                continue

        # categorical (+ numeric twin for range-like answers such as "1001 - 3000 BDT")
        twin_vals = s.map(range_to_value)
        if (twin_vals.notna().sum() >= 0.85 * nn and s.nunique() <= 40
                and twin_vals.nunique() >= 2):
            has_bdt = s.dropna().str.contains(r"bdt|৳|taka|\btk\b", case=False, regex=True).mean() > 0.3
            twin = f"{col} (est. BDT)" if has_bdt else f"{col} (est.)"
            while twin in df.columns:
                twin += "'"
            df[twin] = twin_vals.astype(float)
            meta["twin"][col] = twin
            meta["derived"][twin] = col
            meta["nums"].append(twin)
            original[twin] = f"Numeric estimate (range midpoint) of: {original.get(col, col)}"
        df[col] = _harmonize(s).fillna("Missing")
        meta["cats"].append(col)

    # question groups such as "11. ... [Rent]", "11. ... [Meals]" (used for radar defaults)
    groups = defaultdict(list)
    for lab, pref in prefix_of.items():
        if lab in df.columns:
            groups[pref].append(lab)
    meta["groups"] = {p: v for p, v in groups.items() if len(v) >= 3}
    meta["cats"] = [c for c in meta["cats"] if c in df.columns]
    return df, meta


@st.cache_data(show_spinner="Preparing data…")
def prepare_cached(raw: pd.DataFrame):
    return prepare_data(raw)


# ----------------------------------------------------------------------------
# Chart data helpers
# ----------------------------------------------------------------------------
def as_labels(s: pd.Series) -> pd.Series:
    """Series of display strings (NaN kept) so any column can be used as a category."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s.dt.strftime("%Y-%m-%d")

    def one(v):
        if pd.isna(v):
            return np.nan
        if isinstance(v, (int, float, np.integer, np.floating)):
            fv = float(v)
            return str(int(fv)) if fv.is_integer() else f"{fv:g}"
        return trunc(v, 44)

    return s.map(one)


def limit_levels(labels: pd.Series, n: int, other: bool) -> pd.Series:
    keep = labels.value_counts().index[:n]
    if other:
        return labels.where(labels.isin(keep) | labels.isna(), "Other")
    return labels.where(labels.isin(keep))


def build_work(df, x=None, color=None, y=None, top_x=10, top_c=8, other_x=False) -> pd.DataFrame:
    w = pd.DataFrame(index=df.index)
    if x:
        w["_x"] = limit_levels(as_labels(df[x]), top_x, other_x)
    if color:
        w["_c"] = limit_levels(as_labels(df[color]), top_c, True)
    if y:
        w["_y"] = df[y]
    return w


def aggregate(w: pd.DataFrame, by: list, y: str | None, agg: str) -> pd.DataFrame:
    by = list(dict.fromkeys(by))
    g = w.groupby(by, dropna=True, sort=False)
    if y is None or agg == "Count":
        out = g.size().reset_index(name=VAL)
    else:
        out = g[y].agg(AGG_FUNCS[agg]).reset_index(name=VAL)
    return out.dropna(subset=[VAL])


def natural_order(levels: list, ctx, col: str) -> list:
    """Order levels sensibly: by numeric twin / numeric value / alphabetically."""
    def tail(v):
        return v in OTHER_LEVELS

    twin = ctx.meta["twin"].get(col)
    full = ctx.df_full
    if twin:
        lab = as_labels(full[col])
        means = full[twin].groupby(lab).mean()

        def key(v):
            m = means.get(v, np.nan)
            return (tail(v), bool(pd.isna(m)), 0.0 if pd.isna(m) else float(m), str(v).lower())
        return sorted(levels, key=key)
    if pd.api.types.is_numeric_dtype(full[col]):
        def key(v):
            try:
                return (tail(v), 0, float(v), "")
            except (TypeError, ValueError):
                return (True, 1, 0.0, str(v))
        return sorted(levels, key=key)
    return sorted(levels, key=lambda v: (tail(v), str(v).lower()))


def order_levels(overall: pd.DataFrame, ctx, col: str, sort: str) -> list:
    levels = list(overall["_x"])
    if sort.startswith("Value"):
        return list(overall.sort_values(VAL, ascending=False)["_x"])
    if sort.startswith("A"):
        return sorted(levels, key=lambda v: (v in OTHER_LEVELS, str(v).lower()))
    return natural_order(levels, ctx, col)


def value_label(ctx, agg=None) -> str:
    agg = agg or ctx.agg
    if ctx.y is None or agg == "Count":
        return "Count of records"
    return f"{agg} of {trunc(ctx.y, 34)}"


def style_fig(fig, height=390, legend="top", show_legend=True):
    fig.update_layout(
        height=height, template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=52 if (legend == "top" and show_legend) else 14,
                    b=40 if legend == "bottom" else 10),
        font=dict(family="Inter, Segoe UI, Roboto, sans-serif", size=12, color="#374151"),
        hoverlabel=dict(bgcolor="white", font_size=12, bordercolor="#E5E7EB"),
        showlegend=show_legend,
    )
    if legend == "bottom":
        fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.02, xanchor="center", x=0.5,
                                      title_text="", font=dict(size=11)))
    else:
        fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                                      title_text="", font=dict(size=11)))
    fig.update_xaxes(showgrid=False, linecolor="#E5E7EB", automargin=True)
    fig.update_yaxes(gridcolor="#EEF1F5", zeroline=False, automargin=True)
    return fig


def text_fmt(values: pd.Series) -> str:
    vmax = float(np.nanmax(np.abs(values))) if len(values) else 0
    return ",.0f" if vmax >= 100 else ",.1f"


def note_truncation(df, col, top_n):
    total = as_labels(df[col]).nunique()
    if total > top_n:
        st.caption(f"Showing top {top_n} of {total} categories (change in sidebar).")


def pick_metric(df, meta):
    raw = [c for c in meta["nums"] if c not in meta["derived"] and df[c].nunique() > 1]
    pool = raw or [c for c in meta["nums"] if df[c].nunique() > 1]
    if not pool:
        return None
    return sorted(pool, key=lambda c: (0 if any(h in c.lower() for h in METRIC_HINTS) else 1,
                                       -df[c].nunique()))[0]


def best_partner(df, y, cols):
    best, bv = None, -1.0
    for c in cols:
        if c == y:
            continue
        pair = df[[c, y]].dropna()
        if len(pair) < 10 or pair[c].nunique() < 2 or pair[y].nunique() < 2:
            continue
        v = abs(pair[c].corr(pair[y]))
        if pd.notna(v) and v > bv:
            best, bv = c, v
    return best or next((c for c in cols if c != y), None)


def neutralize_outliers(df: pd.DataFrame, meta: dict, factor: float = 10.0):
    """Treat absurd values (beyond Q1/Q3 -/+ factor x IQR) in raw numeric columns as missing.
    Rows are kept; only the offending cell is ignored. Returns (clean_df, {column: count})."""
    out, report = df.copy(), {}
    for c in meta["nums"]:
        if c in meta["derived"]:
            continue
        s = out[c]
        if s.nunique() < 8:
            continue
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        if not np.isfinite(iqr) or iqr <= 0:
            continue
        bad = (s < q1 - factor * iqr) | (s > q3 + factor * iqr)
        if bad.any():
            report[c] = int(bad.sum())
            out.loc[bad, c] = np.nan
    return out, report


# ----------------------------------------------------------------------------
# Cards / KPI
# ----------------------------------------------------------------------------
def card(name: str):
    try:
        return st.container(key=f"dashcard-{slug(name)}")
    except TypeError:  # very old Streamlit without container keys
        return st.container(border=True)


def kpi_html(title, value, sub, colors, icon) -> str:
    c1, c2 = colors
    return ("".join([
        f'<div class="kpi-card" style="background:linear-gradient(135deg,{c1},{c2});">',
        f'<div class="kpi-top"><span class="kpi-title">{esc(title)}</span><span class="kpi-icon">{icon}</span></div>',
        f'<div class="kpi-value">{esc(value)}</div>',
        f'<div class="kpi-sub">{esc(sub)}</div></div>',
    ]))


def render_kpis(df, ctx):
    total_full = len(ctx.df_full)
    cards = []
    cards.append(("Total Records", f"{len(df):,}",
                  f"{len(df) / max(total_full, 1) * 100:.0f}% of {total_full:,} after filters", "👥"))
    m = ctx.metric
    if m is not None and df[m].notna().any():
        s = df[m].dropna()
        cards.append((f"Average · {trunc(m, 26)}", fmt_num(s.mean()),
                      f"Range {fmt_num(s.min())} – {fmt_num(s.max())}", "📈"))
        cards.append((f"Median · {trunc(m, 26)}", fmt_num(s.median()),
                      f"Std. deviation {fmt_num(s.std())}", "🎯"))
    else:
        cards.append(("Columns", f"{df.shape[1]:,}", f"{len(ctx.meta['nums'])} numeric", "🧮"))
        miss = df.isna().mean().mean() * 100
        cards.append(("Missing Cells", f"{miss:.1f}%", "of all values", "🧩"))
    vc = as_labels(df[ctx.x]).value_counts()
    if len(vc):
        cards.append((f"Top · {trunc(ctx.x, 26)}", f"{vc.iloc[0] / vc.sum() * 100:.0f}%",
                      trunc(vc.index[0], 38), "🏆"))
    else:
        cards.append(("Top category", "—", "no data", "🏆"))
    for col, (t, v, sub, icon), colors in zip(st.columns(4, gap="medium"), cards, KPI_COLORS):
        col.markdown(kpi_html(t, v, sub, colors, icon), unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Charts (each returns a Plotly figure, or None after showing a message)
# ----------------------------------------------------------------------------
def chart_bar(df, ctx, k):
    with st.expander("⚙️ Options"):
        mode = st.radio("Bar mode", ["Grouped", "Stacked"], horizontal=True, key=f"{k}_mode")
        sort = st.selectbox("Sort categories", ["Value (high → low)", "Natural order", "A → Z"], key=f"{k}_sort")
    x, y, color = ctx.x, ctx.y, ctx.color
    w = build_work(df, x=x, color=color, y=y, top_x=ctx.top_n)
    yy = "_y" if y else None
    by = ["_x"] + (["_c"] if color else [])
    t = aggregate(w, by, yy, ctx.agg)
    if t.empty:
        st.info("No data to display for this selection.")
        return None
    overall = aggregate(w, ["_x"], yy, ctx.agg)
    order = order_levels(overall, ctx, x, sort)
    labels = {"_x": trunc(x, 40), "_c": trunc(color, 30) if color else "", VAL: value_label(ctx)}
    if color:
        fig = px.bar(t, x="_x", y=VAL, color="_c", barmode="group" if mode == "Grouped" else "stack",
                     color_discrete_sequence=ctx.palette, category_orders={"_x": order}, labels=labels)
    else:
        fig = px.bar(t, x="_x", y=VAL, color="_x", color_discrete_sequence=ctx.palette,
                     category_orders={"_x": order}, labels=labels)
        fig.update_traces(texttemplate="%{y:" + text_fmt(t[VAL]) + "}", textposition="outside", cliponaxis=False)
    fig.update_traces(marker_line_width=0)
    fig.update_layout(bargap=0.25)
    fig.update_xaxes(tickangle=-25, title_text="")
    fig.update_yaxes(title_text=value_label(ctx))
    style_fig(fig, 390, show_legend=bool(color))
    show_chart(fig, f"{k}_plot")
    note_truncation(df, x, ctx.top_n)
    return fig


def chart_hbar(df, ctx, k):
    with st.expander("⚙️ Options"):
        cat = st.selectbox("Category", ctx.x_opts, index=ctx.x_opts.index(ctx.alt_x1),
                           key=f"{k}_cat", format_func=lambda c: trunc(c, 60))
    y, color = ctx.y, (ctx.color if ctx.color != cat else None)
    w = build_work(df, x=cat, color=color, y=y, top_x=ctx.top_n)
    yy = "_y" if y else None
    t = aggregate(w, ["_x"] + (["_c"] if color else []), yy, ctx.agg)
    if t.empty:
        st.info("No data to display for this selection.")
        return None
    overall = aggregate(w, ["_x"], yy, ctx.agg)
    order = list(overall.sort_values(VAL, ascending=True)["_x"])  # largest ends up on top
    labels = {"_x": trunc(cat, 40), "_c": trunc(color, 30) if color else "", VAL: value_label(ctx)}
    if color:
        fig = px.bar(t, y="_x", x=VAL, color="_c", orientation="h", barmode="stack",
                     color_discrete_sequence=ctx.palette, category_orders={"_x": order}, labels=labels)
    else:
        fig = px.bar(t, y="_x", x=VAL, color="_x", orientation="h",
                     color_discrete_sequence=ctx.palette, category_orders={"_x": order}, labels=labels)
        fig.update_traces(texttemplate="%{x:" + text_fmt(t[VAL]) + "}", textposition="outside", cliponaxis=False)
    fig.update_traces(marker_line_width=0)
    fig.update_layout(bargap=0.25)
    fig.update_yaxes(title_text="", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(title_text=value_label(ctx), showgrid=True, gridcolor="#EEF1F5")
    style_fig(fig, 390, show_legend=bool(color))
    show_chart(fig, f"{k}_plot")
    note_truncation(df, cat, ctx.top_n)
    return fig


def chart_donut(df, ctx, k):
    with st.expander("⚙️ Options"):
        cat = st.selectbox("Slice by", ctx.x_opts, index=ctx.x_opts.index(ctx.alt_x2),
                           key=f"{k}_cat", format_func=lambda c: trunc(c, 60))
        measure = st.radio("Slice size", ["Number of records", "Sum of metric"], key=f"{k}_measure",
                           help="'Sum of metric' uses the Y-axis column selected in the sidebar.")
    use_sum = measure == "Sum of metric" and ctx.y is not None
    w = build_work(df, x=cat, y=ctx.y if use_sum else None, top_x=min(ctx.top_n, 8), other_x=True)
    t = aggregate(w, ["_x"], "_y" if use_sum else None, "Sum" if use_sum else "Count")
    t = t[t[VAL] > 0]
    if t.empty:
        st.info("No positive values to display for this selection.")
        return None
    labels = {"_x": trunc(cat, 40), VAL: f"Sum of {trunc(ctx.y, 30)}" if use_sum else "Records"}
    fig = px.pie(t, names="_x", values=VAL, hole=0.62, color="_x",
                 color_discrete_sequence=ctx.palette, labels=labels)
    fig.update_traces(textinfo="percent", textposition="outside", sort=True,
                      marker=dict(line=dict(color="#FFFFFF", width=2)),
                      hovertemplate="<b>%{label}</b><br>%{value:,.0f} (%{percent})<extra></extra>")
    total = t[VAL].sum()
    caption = f"Total {trunc(ctx.y, 18)}" if use_sum else "Total records"
    fig.add_annotation(text=f"<b>{fmt_num(total)}</b><br><span style='font-size:12px;color:#6B7280'>{esc(caption)}</span>",
                       x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                       font=dict(size=26, color="#111827"))
    style_fig(fig, 390, legend="bottom")
    show_chart(fig, f"{k}_plot")
    return fig


def _period(s: pd.Series, choice: str) -> pd.Series:
    if choice == "Auto":
        span = s.max() - s.min()
        if span <= pd.Timedelta(days=2):
            choice = "Hour"
        elif span <= pd.Timedelta(days=120):
            choice = "Day"
        elif span <= pd.Timedelta(days=900):
            choice = "Week"
        else:
            choice = "Month"
    if choice == "Hour":
        return s.dt.floor("60min")
    if choice == "Day":
        return s.dt.floor("D")
    if choice == "Week":
        return s.dt.to_period("W").dt.start_time
    return s.dt.to_period("M").dt.start_time


def chart_line(df, ctx, k):
    with st.expander("⚙️ Options"):
        default_t = ctx.meta["dates"][0] if ctx.meta["dates"] else ctx.x
        tcol = st.selectbox("Trend / sequence axis", ctx.trend_opts,
                            index=ctx.trend_opts.index(default_t) if default_t in ctx.trend_opts else 0,
                            key=f"{k}_t", format_func=lambda c: trunc(c, 60))
        style = st.radio("Style", ["Line", "Area"], horizontal=True, key=f"{k}_style")
        gran = st.selectbox("Date granularity (date axes)", ["Auto", "Hour", "Day", "Week", "Month"],
                            key=f"{k}_gran")
    y = ctx.y
    yy = "_y" if y else None
    color = ctx.color
    w = pd.DataFrame(index=df.index)
    is_cat = False
    s = df[tcol]
    if pd.api.types.is_datetime64_any_dtype(s):
        w["_t"] = _period(s, gran)
    elif pd.api.types.is_numeric_dtype(s):
        if s.nunique() > 40:
            b = pd.cut(s, bins=30)
            w["_t"] = b.map(lambda iv: iv.mid if pd.notna(iv) else np.nan).astype(float)
        else:
            w["_t"] = s
    else:
        w["_t"] = limit_levels(as_labels(s), ctx.top_n, False)
        is_cat = True
    if color:
        w["_c"] = limit_levels(as_labels(df[color]), 6, True)
    if y:
        w["_y"] = df[y]
    t = aggregate(w, ["_t"] + (["_c"] if color else []), yy, ctx.agg)
    if t.empty:
        st.info("No data to display for this selection.")
        return None
    labels = {"_t": trunc(tcol, 40), "_c": trunc(color, 30) if color else "", VAL: value_label(ctx)}
    orders = {}
    if is_cat:
        overall = aggregate(w, ["_t"], yy, ctx.agg).rename(columns={"_t": "_x"})
        orders = {"_t": natural_order(list(overall["_x"]), ctx, tcol)}
    else:
        t = t.sort_values("_t")
    common = dict(x="_t", y=VAL, color="_c" if color else None, labels=labels,
                  color_discrete_sequence=ctx.palette, category_orders=orders)
    if style == "Line":
        fig = px.line(t, markers=True, **common)
        fig.update_traces(line=dict(width=3), marker=dict(size=7))
    else:
        fig = px.area(t, **common)
        fig.update_traces(line=dict(width=2))
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(title_text="", tickangle=-25 if is_cat else 0)
    fig.update_yaxes(title_text=value_label(ctx))
    style_fig(fig, 390, show_legend=bool(color))
    show_chart(fig, f"{k}_plot")
    return fig


def chart_scatter(df, ctx, k):
    nums = [c for c in ctx.nums if df[c].nunique() > 1]
    if len(nums) < 2:
        st.info("Scatter plots need at least two numeric columns with variation.")
        return None
    with st.expander("⚙️ Options"):
        ydef = ctx.metric if ctx.metric in nums else nums[0]
        xdef = best_partner(ctx.df_full, ydef, nums) or nums[0]
        xs = st.selectbox("X (numeric)", nums, index=nums.index(xdef), key=f"{k}_x",
                          format_func=lambda c: trunc(c, 60))
        ys = st.selectbox("Y (numeric)", nums, index=nums.index(ydef), key=f"{k}_y",
                          format_func=lambda c: trunc(c, 60))
        size_opts = [NONE_LABEL] + nums
        size = st.selectbox("Bubble size", size_opts, key=f"{k}_size", format_func=lambda c: trunc(c, 60))
        copts = [NONE_LABEL] + ctx.color_opts
        cdef = ctx.color if ctx.color in copts else NONE_LABEL
        col = st.selectbox("Color by", copts, index=copts.index(cdef), key=f"{k}_color",
                           format_func=lambda c: trunc(c, 60))
        trend = st.checkbox("Show trendline", value=True, key=f"{k}_trend")
        jitter = st.checkbox("Jitter discrete values", value=True, key=f"{k}_jit",
                             help="Adds a small random offset so overlapping points become visible.")
    w = pd.DataFrame({"_x": df[xs], "_y": df[ys]})
    if col != NONE_LABEL:
        w["_c"] = limit_levels(as_labels(df[col]), 8, True)
    if size != NONE_LABEL:
        sz = df[size]
        w["_s"] = sz.fillna(sz.median()).clip(lower=0) + 1e-9
    w = w.dropna(subset=["_x", "_y"])
    if len(w) < 2:
        st.info("Not enough rows with both X and Y values.")
        return None
    w["_xj"], w["_yj"] = w["_x"].astype(float), w["_y"].astype(float)
    if jitter:
        rng = np.random.default_rng(42)
        for src, dst in (("_x", "_xj"), ("_y", "_yj")):
            rngv = float(w[src].max() - w[src].min())
            if w[src].nunique() <= 20 and rngv > 0:
                w[dst] = w[src] + rng.normal(0, rngv * 0.012, len(w))
    labels = {"_xj": trunc(xs, 40), "_yj": trunc(ys, 40), "_c": trunc(col, 30) if col != NONE_LABEL else ""}
    fig = px.scatter(w, x="_xj", y="_yj", color="_c" if col != NONE_LABEL else None,
                     size="_s" if size != NONE_LABEL else None, size_max=24, opacity=0.7,
                     color_discrete_sequence=ctx.palette, labels=labels, custom_data=["_x", "_y"])
    fig.update_traces(hovertemplate=f"{esc(trunc(xs, 30))}: %{{customdata[0]:,.2f}}<br>"
                                    f"{esc(trunc(ys, 30))}: %{{customdata[1]:,.2f}}<extra>%{{fullData.name}}</extra>")
    if col == NONE_LABEL and size == NONE_LABEL:
        fig.update_traces(marker=dict(size=9, color=ctx.palette[0], line=dict(width=0.5, color="white")))
    if trend and w["_x"].nunique() > 1 and len(w) >= 3:
        slope, intercept = np.polyfit(w["_x"].astype(float), w["_y"].astype(float), 1)
        r = np.corrcoef(w["_x"].astype(float), w["_y"].astype(float))[0, 1]
        xr = np.array([w["_x"].min(), w["_x"].max()], dtype=float)
        fig.add_trace(go.Scatter(x=xr, y=slope * xr + intercept, mode="lines",
                                 name=f"Trend (R² = {r * r:.2f})", hoverinfo="skip",
                                 line=dict(color="#111827", width=2, dash="dash")))
    fig.update_xaxes(title_text=trunc(xs, 40), showgrid=True, gridcolor="#EEF1F5")
    fig.update_yaxes(title_text=trunc(ys, 40))
    style_fig(fig, 420, show_legend=True)
    show_chart(fig, f"{k}_plot")
    return fig


def chart_radar(df, ctx, k):
    nums = [c for c in ctx.nums if df[c].nunique() > 1]
    if len(nums) < 3 or not ctx.group_opts:
        st.info("The radar chart needs at least 3 numeric columns and 1 categorical column.")
        return None
    with st.expander("⚙️ Options"):
        metrics = st.multiselect("Metrics (min. 3)", nums, default=[m for m in ctx.radar_default if m in nums],
                                 key=f"{k}_metrics", format_func=lambda c: trunc(c, 55))
        gdef = next((c for c in (ctx.color, ctx.x) if c in ctx.group_opts and df[c].nunique() <= 8),
                    ctx.group_opts[0])
        group = st.selectbox("Compare by", ctx.group_opts, index=ctx.group_opts.index(gdef),
                             key=f"{k}_group", format_func=lambda c: trunc(c, 60))
        stat = st.radio("Statistic", ["Mean", "Median", "Sum"], horizontal=True, key=f"{k}_stat")
        normalize = st.checkbox("Normalize to 0–100 (relative to top group)", value=ctx.radar_norm,
                                key=f"{k}_norm")
    if len(metrics) < 3:
        st.info("Select at least 3 metrics in ⚙️ Options.")
        return None
    lv = as_labels(df[group])
    top = list(lv.value_counts().index[:6])
    sub = df.loc[lv.isin(top), metrics].copy()
    sub["_g"] = lv[lv.isin(top)]
    tbl = sub.groupby("_g")[metrics].agg(AGG_FUNCS[stat]).dropna(how="all")
    if tbl.empty:
        st.info("No data to display for this selection.")
        return None
    tbl = tbl.fillna(0)
    if normalize:
        den = tbl.max(axis=0).replace(0, np.nan)
        plot = (tbl / den * 100).fillna(0)
    else:
        plot = tbl
    theta = [trunc(m, 24) for m in metrics]
    theta_closed = theta + theta[:1]
    fig = go.Figure()
    for i, g in enumerate(tbl.index):
        color = ctx.palette[i % len(ctx.palette)]
        r = list(plot.loc[g].values) + [plot.loc[g].values[0]]
        raw = list(tbl.loc[g].values) + [tbl.loc[g].values[0]]
        fig.add_trace(go.Scatterpolar(
            r=r, theta=theta_closed, name=trunc(g, 28), fill="toself", opacity=0.6,
            line=dict(color=color, width=2), customdata=raw,
            hovertemplate="%{theta}<br>" + stat + ": %{customdata:,.1f}<extra>" + esc(trunc(g, 28)) + "</extra>"))
    rmax = 100 if normalize else float(plot.values.max()) * 1.1
    fig.update_layout(polar=dict(
        bgcolor="rgba(0,0,0,0)",
        radialaxis=dict(visible=True, range=[0, rmax if rmax > 0 else 1], gridcolor="#E5E7EB",
                        tickfont=dict(size=9)),
        angularaxis=dict(gridcolor="#E5E7EB", tickfont=dict(size=10))))
    style_fig(fig, 390, legend="bottom")
    fig.update_layout(margin=dict(l=50, r=50, t=20, b=45))
    show_chart(fig, f"{k}_plot")
    return fig


def chart_heatmap(df, ctx, k):
    nums = [c for c in ctx.nums if df[c].nunique() > 1]
    if len(nums) < 2:
        st.info("The heatmap needs at least two numeric columns with variation.")
        return None
    with st.expander("⚙️ Options"):
        cols = st.multiselect("Numeric columns", nums, default=[c for c in ctx.heat_default if c in nums],
                              key=f"{k}_cols", format_func=lambda c: trunc(c, 55))
        method = st.radio("Method", ["Pearson", "Spearman"], horizontal=True, key=f"{k}_method")
    cols = [c for c in cols if df[c].nunique() > 1]
    if len(cols) < 2:
        st.info("Select at least 2 numeric columns in ⚙️ Options.")
        return None
    corr = df[cols].corr(method=method.lower())
    names, seen = [], {}
    for c in cols:
        t = trunc(c, 26)
        seen[t] = seen.get(t, 0) + 1
        names.append(t if seen[t] == 1 else f"{t} ({seen[t]})")
    corr.index, corr.columns = names, names
    fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
    fig.update_traces(textfont_size=10, hovertemplate="%{y} × %{x}<br>r = %{z:.2f}<extra></extra>")
    fig.update_xaxes(tickangle=-40, side="bottom")
    fig.update_layout(coloraxis_colorbar=dict(title="r", thickness=12, len=0.9))
    style_fig(fig, 420, show_legend=False)
    show_chart(fig, f"{k}_plot")
    return fig


CHARTS = {
    "Bar Chart (Grouped / Stacked)": ("📊", "Compare categories using the sidebar X, Y and Color selections", chart_bar),
    "Horizontal Bar Chart": ("📶", "Ranked category comparison", chart_hbar),
    "Donut Chart": ("🍩", "Share of the total by category", chart_donut),
    "Line / Area Chart": ("📈", "Trend over time or along a sequence", chart_line),
    "Radar Chart": ("🕸️", "Compare several metrics across groups", chart_radar),
    "Scatter Plot": ("🔵", "Relationship between two numeric variables", chart_scatter),
    "Correlation Heatmap": ("🔥", "How numeric variables move together", chart_heatmap),
}


def render_chart_card(name, df, ctx):
    icon, subtitle, fn = CHARTS[name]
    with card(name):
        st.markdown(f'<p class="card-title">{icon} {esc(name)}</p><p class="card-sub">{esc(subtitle)}</p>',
                    unsafe_allow_html=True)
        try:
            fn(df, ctx, f"{ctx.sig}_{slug(name)}")
        except Exception as exc:  # never let one chart break the dashboard
            st.warning(f"This chart could not be drawn with the current selection ({type(exc).__name__}: {exc}).")


# ----------------------------------------------------------------------------
# Sidebar filters
# ----------------------------------------------------------------------------
def reset_filters(sig: str):
    for key in list(st.session_state.keys()):
        if str(key).startswith(f"{sig}_f_"):
            del st.session_state[key]


def multiselect_all(label, options, key, help=None):
    try:
        return st.multiselect(label, options, key=key, placeholder="All", help=help)
    except TypeError:
        return st.multiselect(label, options, key=key, help=help)


def build_filters(df, meta, sig):
    cat_opts = [c for c in meta["cats"] if 2 <= df[c].nunique() <= 40]
    num_opts = [c for c in meta["nums"] if df[c].nunique() > 1]
    date_opts = [c for c in meta["dates"] if df[c].nunique() > 1]
    candidates = date_opts + cat_opts + num_opts
    raw_nums = [c for c in num_opts if c not in meta["derived"]]
    default = date_opts[:1] + cat_opts[:5] + raw_nums[:2]
    mask = pd.Series(True, index=df.index)
    active = 0
    with st.sidebar.expander("🔎 Dynamic filters", expanded=True):
        if not candidates:
            st.caption("No filterable columns found.")
            return mask, 0
        chosen = st.multiselect("Columns to filter by", candidates, default=default, key=f"{sig}_f_cols",
                                format_func=lambda c: trunc(c, 50))
        st.caption("Filters update every KPI and chart. Leave a filter empty to include everything.")
        for col in chosen:
            key = f"{sig}_f_{col}"
            tip = meta["original"].get(col, col)
            s = df[col]
            if col in cat_opts:
                options = s.value_counts().index.tolist()
                sel = multiselect_all(trunc(col, 46), options, key, help=tip)
                if sel:
                    mask &= s.isin(sel)
                    active += 1
            elif col in date_opts:
                lo = s.min().normalize()
                hi = max(s.max().normalize(), lo + pd.Timedelta(days=1))
                val = st.slider(trunc(col, 46), min_value=lo.date(), max_value=hi.date(),
                                value=(lo.date(), hi.date()), step=timedelta(days=1), key=key, help=tip)
                full = (val[0] == lo.date() and val[1] == hi.date())
                inside = (s >= pd.Timestamp(val[0])) & (s < pd.Timestamp(val[1]) + pd.Timedelta(days=1))
                mask &= inside | (s.isna() if full else False)
                active += 0 if full else 1
            else:
                nn = s.dropna()
                lo, hi = float(nn.min()), float(nn.max())
                if lo == hi:
                    continue
                if bool((nn % 1 == 0).all()):
                    lo_b, hi_b, step = int(math.floor(lo)), int(math.ceil(hi)), 1
                else:
                    step = 10 ** math.floor(math.log10((hi - lo) / 100))
                    lo_b = round(math.floor(lo / step) * step, 10)
                    hi_b = round(math.ceil(hi / step) * step, 10)
                    step = float(step)
                val = st.slider(trunc(col, 46), min_value=lo_b, max_value=hi_b, value=(lo_b, hi_b),
                                step=step, key=key, help=tip)
                full = (val[0] == lo_b and val[1] == hi_b)
                mask &= s.between(val[0], val[1]) | (s.isna() if full else False)
                active += 0 if full else 1
        st.button("↺ Reset filters", on_click=reset_filters, args=(sig,), key=f"{sig}_reset")
    return mask, active


# ----------------------------------------------------------------------------
# Main app
# ----------------------------------------------------------------------------
def main():
    st.markdown(CSS, unsafe_allow_html=True)
    st.sidebar.markdown("## 📊 Control panel")

    # ---- data source -------------------------------------------------------
    uploaded = st.sidebar.file_uploader("Upload your data (.xlsx or .csv)", type=["xlsx", "xlsm", "csv"])
    file_bytes, file_name, source_note = None, "Sample data", "Built-in sample data"
    if uploaded is not None:
        file_bytes, file_name = uploaded.getvalue(), uploaded.name
        source_note = f"Uploaded file: {file_name}"
    else:
        default_path = find_default_file()
        if default_path is not None:
            try:
                file_bytes, file_name = default_path.read_bytes(), default_path.name
                source_note = f"Default file: {file_name}"
            except OSError:
                file_bytes = None

    sheet = None
    raw = None
    if file_bytes is not None:
        try:
            sheets = list_sheets(file_bytes, file_name)
            sheet = sheets[0] if len(sheets) == 1 else st.sidebar.selectbox(
                "Sheet", sheets, key=f"sheet_{hashlib.md5(file_name.encode()).hexdigest()[:6]}")
            raw = load_table(file_bytes, file_name, sheet)
        except Exception as exc:
            st.sidebar.error(f"Could not read **{file_name}** ({type(exc).__name__}). Showing sample data instead.")
            raw = None
    if raw is None:
        raw, file_name, sheet, source_note = make_sample_data(), "Sample data", None, "Built-in sample data"
        if uploaded is None:
            st.sidebar.info("No data file found next to app.py — showing sample data. Upload a file above.")

    if raw.shape[0] == 0 or raw.shape[1] == 0:
        st.error("The selected sheet is empty.")
        st.stop()

    df, meta = prepare_cached(raw)
    if df.empty:
        st.error("No usable rows were found in this data.")
        st.stop()
    sig = hashlib.md5(f"{file_name}|{sheet}|{df.shape}|{'|'.join(df.columns)}".encode()).hexdigest()[:8]
    ignore_outliers = st.sidebar.checkbox(
        "Ignore extreme outliers", value=True, key=f"{sig}_outliers",
        help="Values far outside the normal range (more than 10× the interquartile range beyond Q1/Q3) "
             "are treated as missing in numeric columns - typically typos. Rows are kept.")
    if ignore_outliers:
        df, outlier_report = neutralize_outliers(df, meta)
        for col_name, n_bad in outlier_report.items():
            st.sidebar.caption(f"⚠️ {n_bad} extreme value{'s' if n_bad != 1 else ''} ignored in “{trunc(col_name, 40)}”")
    st.sidebar.caption(f"{source_note}" + (f" · sheet “{sheet}”" if sheet else "")
                       + f" · {len(df):,} rows × {df.shape[1]} columns")

    cats, nums, dates = meta["cats"], meta["nums"], meta["dates"]

    # ---- chart selector ------------------------------------------------------
    st.sidebar.markdown("### 👀 What do you want to see?")
    chosen_charts = st.sidebar.multiselect("Visualizations", CHART_ORDER, default=CHART_ORDER,
                                           label_visibility="collapsed")

    # ---- axis selectors ------------------------------------------------------
    good = [c for c in cats if 3 <= df[c].nunique() <= 12]

    def prio(c):
        low = c.lower()
        return next((i for i, kw in enumerate(CAT_KEYWORDS) if kw in low), 99)

    good_sorted = sorted(good, key=prio)  # stable: keeps original order inside a priority
    x_opts = list(dict.fromkeys(
        cats + dates + [c for c in nums if c not in meta["derived"] and df[c].nunique() <= 30]))
    if not x_opts:
        x_opts = list(df.columns)
    pool = good_sorted or [c for c in cats if df[c].nunique() >= 2] or x_opts
    x_def = pool[0]
    alt1 = next((c for c in pool if c != x_def), x_def)
    alt2 = next((c for c in pool if c not in (x_def, alt1)), alt1)

    metric_def = pick_metric(df, meta)
    y_opts = [COUNT_LABEL] + [c for c in nums if df[c].nunique() > 1]
    color_opts = [c for c in cats if 2 <= df[c].nunique() <= 12]

    st.sidebar.markdown("### 🎛️ Chart axes")
    x = st.sidebar.selectbox("X-axis (category)", x_opts, index=x_opts.index(x_def),
                             key=f"{sig}_x", format_func=lambda c: trunc(c, 60))
    y_sel = st.sidebar.selectbox("Y-axis (metric)", y_opts,
                                 index=y_opts.index(metric_def) if metric_def in y_opts else 0,
                                 key=f"{sig}_y", format_func=lambda c: trunc(c, 60))
    c_sel = st.sidebar.selectbox("Color grouping", [NONE_LABEL] + color_opts, key=f"{sig}_color",
                                 format_func=lambda c: trunc(c, 60))
    y = None if y_sel == COUNT_LABEL else y_sel
    color = None if (c_sel == NONE_LABEL or c_sel == x) else c_sel
    if y is None:
        agg = "Count"
    else:
        agg = st.sidebar.selectbox("Aggregation", AGG_OPTIONS, key=f"{sig}_agg")
    top_n = st.sidebar.slider("Max categories shown", 3, 30, 10, key=f"{sig}_topn")
    palette_name = st.sidebar.selectbox("Color palette", list(PALETTES), key="palette")

    # ---- filters ---------------------------------------------------------------
    mask, n_active = build_filters(df, meta, sig)
    fdf = df[mask]
    if fdf.empty:
        st.warning("No records match the current filters. Adjust or reset the filters in the sidebar.")
        st.stop()

    # ---- context shared by all charts -----------------------------------------
    raw_nums = [c for c in nums if c not in meta["derived"]]
    num_pref = raw_nums + [c for c in nums if c in meta["derived"]]
    radar_default = []
    if meta["groups"]:
        biggest = max(meta["groups"].values(), key=len)
        radar_default = [meta["twin"].get(c, c) for c in biggest if meta["twin"].get(c, c) in nums]
    if len(radar_default) < 3:
        radar_default = num_pref[:6]
    radar_default = radar_default[:8]
    means = df[radar_default].mean().abs() if radar_default else pd.Series(dtype=float)
    pos = means[means > 0]
    radar_norm = bool(len(pos) > 1 and pos.max() / pos.min() > 10)
    heat_default = list(dict.fromkeys(radar_default + num_pref))[:12]

    metric = y if y else metric_def
    ctx = SimpleNamespace(
        sig=sig, df_full=df, meta=meta, nums=num_pref, x=x, y=y, color=color, agg=agg, top_n=top_n,
        palette=PALETTES[palette_name], metric=metric, x_opts=x_opts, alt_x1=alt1, alt_x2=alt2,
        color_opts=color_opts, group_opts=[c for c in cats if 2 <= df[c].nunique() <= 30],
        trend_opts=list(dict.fromkeys(dates + [c for c in nums if df[c].nunique() > 1]
                                      + [c for c in cats if df[c].nunique() <= 30])) or x_opts,
        radar_default=radar_default, radar_norm=radar_norm, heat_default=heat_default,
    )

    # ---- header ---------------------------------------------------------------
    st.markdown('<p class="dash-title">📊 Interactive Analytics Dashboard</p>', unsafe_allow_html=True)
    chips = [f"📁 {esc(file_name)}", f"{len(fdf):,} of {len(df):,} records",
             f"{n_active} filter{'s' if n_active != 1 else ''} active"]
    st.markdown('<p class="dash-sub">' + "".join(f'<span class="chip">{c}</span>' for c in chips) + "</p>",
                unsafe_allow_html=True)

    render_kpis(fdf, ctx)
    st.write("")

    # ---- chart grid (2 / 3 / 2 columns, flows with the selection) --------------
    selected = [c for c in CHART_ORDER if c in chosen_charts]
    if not selected:
        st.info("Select at least one visualization in the sidebar (“What do you want to see?”).")
    i = r = 0
    while i < len(selected):
        size = ROW_PATTERN[r % len(ROW_PATTERN)]
        batch = selected[i:i + size]
        for col, name in zip(st.columns(len(batch), gap="medium"), batch):
            with col:
                render_chart_card(name, fdf, ctx)
        i += size
        r += 1

    # ---- data explorer ------------------------------------------------------------
    with st.expander("🗂️ Data explorer & column dictionary"):
        tab1, tab2 = st.tabs(["Filtered data", "Column dictionary"])
        with tab1:
            st.dataframe(fdf.head(1000), hide_index=True, **STRETCH_DF)
            st.download_button("⬇️ Download filtered data (CSV)",
                               data=fdf.to_csv(index=False).encode("utf-8-sig"),
                               file_name="filtered_data.csv", mime="text/csv")
        with tab2:
            kind = {**{c: "category" for c in cats}, **{c: "numeric" for c in nums},
                    **{c: "date" for c in dates}}
            dic = pd.DataFrame({
                "Column": df.columns,
                "Type": [kind.get(c, "other") for c in df.columns],
                "Unique values": [df[c].nunique() for c in df.columns],
                "Original name / note": [meta["original"].get(c, c) for c in df.columns],
            })
            st.dataframe(dic, hide_index=True, **STRETCH_DF)

    st.caption("Tip: hover over any chart for tooltips · use ⚙️ Options inside a card for chart-specific settings.")


main()
