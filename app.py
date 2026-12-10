import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG & THEME
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="University Student Survey Dashboard",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE = ["#4F46E5", "#06B6D4", "#F59E0B", "#10B981", "#EF4444", "#8B5CF6", "#EC4899", "#14B8A6"]
AUTO = "Auto (sum of spending categories)"
NONE = "— None —"
INCOME_LABEL = "Income bracket"
TOTAL = "computed_total_spending"

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1600px;}
    .hero {background: linear-gradient(120deg, #4F46E5 0%, #06B6D4 100%);
           padding: 1.4rem 1.8rem; border-radius: 16px; margin-bottom: 1.2rem;}
    .hero h1 {color: #FFFFFF; margin: 0; font-size: 2rem; padding: 0;}
    .hero p {color: #E0F2FE; margin: .3rem 0 0 0; font-size: 1rem;}
    div[data-testid="stMetric"] {background: #FFFFFF; border: 1px solid #E5E7EB;
           border-left: 5px solid #4F46E5; border-radius: 12px; padding: 14px 18px;
           box-shadow: 0 1px 3px rgba(16,24,40,.08);}
    div[data-testid="stMetricLabel"] * {color: #6B7280 !important; font-weight: 600;}
    div[data-testid="stMetricValue"] * {color: #111827 !important;}
    .stTabs [data-baseweb="tab-list"] {gap: 6px;}
    .stTabs [data-baseweb="tab"] {border-radius: 10px 10px 0 0; padding: 8px 16px; font-weight: 600;}
    </style>
    <div class="hero">
        <h1>🎓 University Student Survey Dashboard</h1>
        <p>Explore interactive analytics of the survey dataset — filter, compare and export in real time.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def _version_tuple(v):
    return tuple(int(n) for n in re.findall(r"\d+", v)[:3])


STRETCH = {"width": "stretch"} if _version_tuple(st.__version__) >= (1, 50, 0) else {"use_container_width": True}


def show_chart(fig, key):
    """Render a Plotly figure with a consistent, executive look."""
    fig.update_layout(
        template="plotly_white",
        colorway=PALETTE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=70, b=30),
        height=500,
        font=dict(size=13),
        title=dict(font=dict(size=18)),
    )
    try:
        st.plotly_chart(fig, key=key, **STRETCH)
    except Exception:
        st.plotly_chart(fig, key=key, use_container_width=True)


def show_df(frame):
    try:
        st.dataframe(frame, height=420, **STRETCH)
    except Exception:
        st.dataframe(frame, height=420, use_container_width=True)


def pretty(c):
    return str(c).replace("_", " ").title()


def natural_key(v):
    parts = re.split(r"(\d+)", str(v))
    return [int(p) if i % 2 else p.lower() for i, p in enumerate(parts)]


def safe_index(options, value, default=0):
    return options.index(value) if value in options else default


def pick(cols, keywords):
    for k in keywords:
        for c in cols:
            if k in c:
                return c
    return None


def has_kw(col, kws):
    return any(k in col for k in kws)


def short(v):
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.1f}"


# ─────────────────────────────────────────────────────────────────────────────
# LOAD DATA  (original loading logic preserved)
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    # Make sure this file is uploaded to your GitHub repository alongside app.py
    file_path = 'combined_university_student_survey-1.xlsx'
    try:
        df = pd.read_excel(file_path)
        # Clean columns
        df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
        return df
    except Exception as e:
        st.error(f"Error loading dataset: {e}. Please ensure '{file_path}' is present in the GitHub repository.")
        return None


def to_label(s):
    """Turn a column into clean string labels (1.0 -> '1', NaN -> 'Unknown')."""
    if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
        vals = s.dropna()
        if len(vals) and (vals % 1 == 0).all():
            return s.map(lambda v: "Unknown" if pd.isna(v) else str(int(v)))
    return s.astype(str).where(s.notna(), "Unknown")


@st.cache_data
def build_dataset(raw):
    """Clean types and split columns into categorical / numeric."""
    df = raw.copy()
    df = df.loc[:, ~df.columns.astype(str).str.startswith("unnamed")]
    df = df.dropna(how="all").reset_index(drop=True)

    # Text columns that are really numbers (e.g. "1,200") -> numeric
    for c in df.columns:
        s = df[c]
        if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_datetime64_any_dtype(s):
            continue
        present = s.notna()
        txt = s.astype(str).str.strip().replace("", np.nan).where(present, np.nan)
        num = pd.to_numeric(txt.str.replace(",", "", regex=False), errors="coerce")
        if present.sum() and num.notna().sum() / present.sum() >= 0.9:
            df[c] = num
        else:
            df[c] = txt

    year_re = re.compile(r"year|semester")
    id_re = re.compile(r"(^|_)(id|sl|sr|serial|index|timestamp)($|_)|^s_?no$")
    cat_cols, num_cols = [], []
    for c in df.columns:
        s = df[c]
        n = s.nunique(dropna=True)
        if pd.api.types.is_datetime64_any_dtype(s) or id_re.search(c):
            continue
        if pd.api.types.is_bool_dtype(s):
            cat_cols.append(c)
        elif pd.api.types.is_numeric_dtype(s):
            if n <= 8 and year_re.search(c):
                cat_cols.append(c)
            elif n >= 1:
                num_cols.append(c)
        elif 2 <= n <= 40:
            cat_cols.append(c)

    for c in cat_cols:
        df[c] = to_label(df[c])
    return df, cat_cols, num_cols


raw_df = load_data()
if raw_df is None:
    st.stop()

base_df, cat_cols, num_cols = build_dataset(raw_df)
df = base_df.copy()

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR  (containers keep a fixed visual order)
# ─────────────────────────────────────────────────────────────────────────────
st.sidebar.markdown("## 🎛️ Dashboard Controls")
view_box = st.sidebar.container()
filter_box = st.sidebar.container()
map_box = st.sidebar.container()

# --- Column mapping (auto-detected, user-adjustable) -------------------------
INCOME_KW = ("income", "allowance", "pocket", "salary", "stipend")
SPEND_KW = ("spend", "spent", "expens", "cost", "food", "transport", "rent", "entertain", "book",
            "tuition", "shopping", "grocer", "utilit", "health", "medical", "travel", "cloth",
            "recreat", "internet", "mobile", "fee", "snack", "outing", "dining", "subscription")
NON_SPEND_KW = ("age", "gpa", "year", "rating", "score", "hours", "satisf", "rank", "semester", "credit")

det_income = [c for c in num_cols if has_kw(c, INCOME_KW)]
det_total = [c for c in num_cols if "total" in c and has_kw(c, ("spend", "expens", "cost"))]
det_spend = [c for c in num_cols if has_kw(c, SPEND_KW) and not has_kw(c, INCOME_KW)
             and "total" not in c and c not in det_total]
if not det_spend:
    det_spend = [c for c in num_cols if not has_kw(c, INCOME_KW + NON_SPEND_KW)
                 and "total" not in c and c not in det_total]

with map_box:
    with st.expander("⚙️ Column mapping & settings"):
        st.caption("Auto-detected from your column names — adjust if something looks off.")
        spend_cols = st.multiselect("Spending category columns", num_cols, default=det_spend, format_func=pretty)
        total_options = [AUTO] + num_cols
        total_choice = st.selectbox(
            "Total spending column", total_options,
            index=safe_index(total_options, det_total[0] if det_total else None), format_func=pretty,
        )
        income_options = [NONE] + num_cols
        income_choice = st.selectbox(
            "Income / allowance column", income_options,
            index=safe_index(income_options, det_income[0] if det_income else None), format_func=pretty,
        )
        currency = st.text_input("Currency symbol (optional)", value="", max_chars=4)

income_col = None if income_choice == NONE else income_choice
spend_cols = [c for c in spend_cols if c != total_choice]
num_all = list(num_cols)
if total_choice == AUTO:
    if spend_cols:
        df[TOTAL] = df[spend_cols].sum(axis=1, min_count=1)
        total_col = TOTAL
        num_all.append(TOTAL)
    else:
        total_col = None
else:
    total_col = total_choice


def money(v):
    return f"{currency}{v:,.0f}" if abs(v) >= 100 else f"{currency}{v:,.2f}"


# --- Filters -----------------------------------------------------------------
PRIORITY = ("universit", "gender", "sex", "year", "living", "hostel", "accommodation",
            "residence", "depart", "program", "major", "faculty")


def prio(c):
    for i, k in enumerate(PRIORITY):
        if k in c:
            return i
    return len(PRIORITY)


sorted_cats = sorted(cat_cols, key=prio)
mask = pd.Series(True, index=df.index)


def reset_filters():
    for k in list(st.session_state.keys()):
        if str(k).startswith("f_"):
            del st.session_state[k]


def cat_filter(col):
    options = sorted(df[col].unique(), key=natural_key)
    sel = st.multiselect(pretty(col), options, default=options, key=f"f_{col}")
    return df[col].isin(sel)


def num_filter(col):
    s = df[col].dropna()
    if s.empty or s.min() == s.max():
        return None
    is_int = bool((s % 1 == 0).all())
    if is_int:
        lo, hi, step = int(s.min()), int(s.max()), 1
    else:
        lo, hi = float(s.min()), float(s.max())
        step = (hi - lo) / 100
    sel = st.slider(pretty(col), lo, hi, (lo, hi), step=step, key=f"f_{col}")
    if tuple(sel) == (lo, hi):
        return None
    return df[col].between(sel[0], sel[1])


with filter_box:
    st.markdown("### 🔎 Filters")
    for c in sorted_cats[:4]:
        mask &= cat_filter(c)
    if len(sorted_cats) > 4:
        with st.expander("More category filters"):
            for c in sorted_cats[4:14]:
                mask &= cat_filter(c)

    slider_cols = []
    for c in [income_col, total_col, pick(num_all, ("age",))]:
        if c and c in num_all and c not in slider_cols:
            slider_cols.append(c)
    if slider_cols:
        with st.expander("Numeric range filters", expanded=True):
            for c in slider_cols:
                m = num_filter(c)
                if m is not None:
                    mask &= m

    df_f = df[mask]
    st.caption(f"**{len(df_f):,}** of {len(df):,} respondents match")
    st.button("↺ Reset filters", on_click=reset_filters)

if df_f.empty:
    st.warning("No respondents match the current filters. Adjust or reset the filters in the sidebar.")
    st.stop()

# --- View selector -----------------------------------------------------------
VIEWS = {
    "📊 Bar: Spending by Group": "bar",
    "🍩 Donut: Breakdown": "donut",
    "📈 Line: Trends": "line",
    "🔵 Scatter: Correlation": "scatter",
    "🕸️ Radar: Group Comparison": "radar",
}
with view_box:
    st.markdown("### 👁️ View")
    selected_views = st.multiselect("What do you want to see?", list(VIEWS), default=list(VIEWS))

# ─────────────────────────────────────────────────────────────────────────────
# KPI CARDS
# ─────────────────────────────────────────────────────────────────────────────
kpis = [("👥 Respondents", f"{len(df_f):,}", f"{len(df_f) / len(df):.0%} of all responses", "Filtered respondents")]

if total_col:
    avg_all, avg_f = df[total_col].mean(), df_f[total_col].mean()
    if pd.notna(avg_f):
        delta = f"{avg_f - avg_all:+,.0f} vs all students" if pd.notna(avg_all) else None
        kpis.append(("💳 Avg. Total Spending", money(avg_f), delta, "Mean total spending of filtered students"))
        kpis.append(("📏 Median Spending", money(df_f[total_col].median()), None, "Median total spending"))

if income_col:
    inc_all, inc_f = df[income_col].mean(), df_f[income_col].mean()
    if pd.notna(inc_f):
        delta = f"{inc_f - inc_all:+,.0f} vs all students" if pd.notna(inc_all) else None
        kpis.append((f"💰 Avg. {pretty(income_col)}", money(inc_f), delta, "Mean of the selected income column"))
        if total_col and df_f[income_col].mean() > 0 and pd.notna(df_f[total_col].mean()):
            kpis.append(("⚖️ Spend-to-Income", f"{df_f[total_col].mean() / df_f[income_col].mean():.0%}", None,
                         "Average spending as a share of average income"))

if spend_cols:
    means = df_f[spend_cols].mean()
    if means.notna().any():
        top = means.idxmax()
        kpis.append(("🏆 Top Spending Category", pretty(top), f"avg {money(means[top])}", "Highest average spending category"))

if sorted_cats:
    seg = sorted_cats[0]
    vc = df_f[seg].value_counts()
    kpis.append((f"🎯 Largest {pretty(seg)}", str(vc.idxmax()), f"{vc.max() / len(df_f):.0%} of respondents",
                 "Most common group"))

for start in range(0, len(kpis), 4):
    row = kpis[start:start + 4]
    for col, (label, value, delta, tip) in zip(st.columns(4), row):
        col.metric(label, value, delta, delta_color="off", help=tip)

st.write("")


# ─────────────────────────────────────────────────────────────────────────────
# VIEWS
# ─────────────────────────────────────────────────────────────────────────────
def need_spend(min_cols=1):
    if len(spend_cols) < min_cols:
        st.info("Not enough spending columns were detected. Map them under **⚙️ Column mapping & settings** in the sidebar.")
        return True
    return False


def view_bar():
    if need_spend() or not cat_cols:
        if not cat_cols:
            st.info("No categorical columns available for grouping.")
        return
    c1, c2, c3 = st.columns([1.3, 1, 1])
    group = c1.selectbox("Compare across", cat_cols, index=safe_index(cat_cols, pick(cat_cols, ("gender", "sex", "universit"))),
                         format_func=pretty)
    agg = c2.selectbox("Aggregation", ["Average", "Median", "Total"])
    mode = c3.radio("Bar mode", ["Grouped", "Stacked"], horizontal=True)
    cats = st.multiselect("Categories to compare", spend_cols, default=spend_cols[:8], format_func=pretty)
    if not cats:
        st.warning("Select at least one spending category.")
        return
    fn = {"Average": "mean", "Median": "median", "Total": "sum"}[agg]
    g = df_f.groupby(group)[cats].agg(fn).reset_index()
    long = g.melt(id_vars=group, var_name="Spending Category", value_name="Value")
    long["Spending Category"] = long["Spending Category"].map(pretty)
    order = sorted(df_f[group].unique(), key=natural_key)
    fig = px.bar(
        long, x=group, y="Value", color="Spending Category",
        barmode="group" if mode == "Grouped" else "stack",
        category_orders={group: order}, color_discrete_sequence=PALETTE,
        labels={group: pretty(group), "Value": f"{agg} spending"},
        title=f"{agg} spending by {pretty(group)}",
    )
    show_chart(fig, "bar_chart")


def view_donut():
    left, right = st.columns(2)
    with left:
        if len(spend_cols) < 1:
            st.info("No spending columns detected.")
        else:
            vals = df_f[spend_cols].sum().clip(lower=0)
            vals = vals[vals > 0]
            if vals.empty:
                st.info("No positive spending values to display.")
            else:
                fig = px.pie(names=[pretty(i) for i in vals.index], values=vals.values, hole=0.4,
                             color_discrete_sequence=PALETTE, title="Share of total spending by category")
                fig.update_traces(textposition="inside", textinfo="percent")
                fig.add_annotation(text="Spending<br>mix", x=0.5, y=0.5, showarrow=False, font=dict(size=15))
                show_chart(fig, "donut_spend")
    with right:
        if not cat_cols:
            st.info("No categorical columns available.")
        else:
            col = st.selectbox("Student category", cat_cols,
                               index=safe_index(cat_cols, pick(cat_cols, ("universit", "gender", "sex", "year"))),
                               format_func=pretty)
            vc = df_f[col].value_counts()
            fig = px.pie(names=vc.index, values=vc.values, hole=0.4, color_discrete_sequence=PALETTE,
                         title=f"Respondents by {pretty(col)}")
            fig.update_traces(textposition="inside", textinfo="percent")
            fig.add_annotation(text="Students", x=0.5, y=0.5, showarrow=False, font=dict(size=15))
            show_chart(fig, "donut_students")


def view_line():
    y_options = spend_cols + ([total_col] if total_col and total_col not in spend_cols else [])
    x_options = ([INCOME_LABEL] if income_col else []) + cat_cols
    if not y_options or not x_options:
        st.info("Need at least one spending column and one grouping column (category or income) for a trend line.")
        return
    default_x = pick(cat_cols, ("year", "semester"))
    c1, c2 = st.columns([1, 2])
    xsel = c1.selectbox("X-axis (progression)", x_options,
                        index=safe_index(x_options, default_x if default_x else INCOME_LABEL),
                        format_func=lambda x: x if x == INCOME_LABEL else pretty(x))
    ycols = c2.multiselect("Spending measures", y_options, default=[total_col] if total_col else y_options[:3],
                           format_func=pretty)
    if not ycols:
        st.warning("Select at least one measure.")
        return

    work = df_f.copy()
    if xsel == INCOME_LABEL:
        bins = c1.slider("Number of income brackets", 3, 10, 5)
        try:
            codes = pd.qcut(work[income_col], q=bins, labels=False, duplicates="drop")
        except ValueError:
            st.info("Income values don't have enough variety to form brackets.")
            return
        work["_bin"] = codes
        work = work.dropna(subset=["_bin"])
        rng = work.groupby("_bin")[income_col].agg(["min", "max"])
        labelmap = {k: f"Q{int(k) + 1}: {short(r['min'])}–{short(r['max'])}" for k, r in rng.iterrows()}
        work["_x"] = work["_bin"].map(labelmap)
        order = [labelmap[k] for k in sorted(labelmap)]
        xname = f"{pretty(income_col)} bracket"
    else:
        work["_x"] = work[xsel]
        order = sorted(work["_x"].unique(), key=natural_key)
        xname = pretty(xsel)

    split = None
    if len(ycols) == 1:
        split_opts = [NONE] + [c for c in cat_cols if c != xsel]
        pick_split = c2.selectbox("Split lines by (optional)", split_opts, format_func=lambda x: x if x == NONE else pretty(x))
        split = None if pick_split == NONE else pick_split

    if split:
        g = work.groupby(["_x", split])[ycols[0]].mean().reset_index()
        g["_x"] = pd.Categorical(g["_x"], categories=order, ordered=True)
        g = g.sort_values("_x")
        fig = px.line(g, x="_x", y=ycols[0], color=split, markers=True, category_orders={"_x": order},
                      color_discrete_sequence=PALETTE,
                      labels={"_x": xname, ycols[0]: f"Average {pretty(ycols[0])}", split: pretty(split)},
                      title=f"Average {pretty(ycols[0])} across {xname}")
    else:
        g = work.groupby("_x")[ycols].mean().reset_index()
        g["_x"] = pd.Categorical(g["_x"], categories=order, ordered=True)
        g = g.sort_values("_x").rename(columns={c: pretty(c) for c in ycols})
        fig = px.line(g, x="_x", y=[pretty(c) for c in ycols], markers=True, category_orders={"_x": order},
                      color_discrete_sequence=PALETTE,
                      labels={"_x": xname, "value": "Average amount", "variable": "Measure"},
                      title=f"Average spending across {xname}")
    fig.update_traces(line=dict(width=3), marker=dict(size=9))
    show_chart(fig, "line_chart")


def view_scatter():
    if len(num_all) < 2:
        st.info("Need at least two numeric columns for a correlation plot.")
        return
    xi = safe_index(num_all, income_col, 0)
    yi = safe_index(num_all, total_col, 1)
    if xi == yi:
        yi = (xi + 1) % len(num_all)
    c1, c2, c3, c4 = st.columns([1.2, 1.2, 1, 0.8])
    x = c1.selectbox("X-axis", num_all, index=xi, format_func=pretty)
    y = c2.selectbox("Y-axis", num_all, index=yi, format_func=pretty)
    color = c3.selectbox("Colour by", [NONE] + cat_cols, format_func=lambda v: v if v == NONE else pretty(v))
    show_trend = c4.checkbox("Trendline", value=True)
    color = None if color == NONE else color

    hover_cols = [c for c in cat_cols[:4] if c != color]
    keep = list(dict.fromkeys([x, y] + hover_cols + ([color] if color else [])))
    data = df_f[keep].dropna(subset=[x, y])
    if len(data) < 2:
        st.info("Not enough data points for this selection.")
        return

    fig = px.scatter(data, x=x, y=y, color=color, hover_data=hover_cols, opacity=0.75,
                     color_discrete_sequence=PALETTE, labels={x: pretty(x), y: pretty(y)},
                     title=f"{pretty(y)} vs {pretty(x)}")
    fig.update_traces(marker=dict(size=9, line=dict(width=0.5, color="white")))

    if show_trend and len(data) >= 3 and data[x].nunique() > 1 and x != y:
        slope, intercept = np.polyfit(data[x], data[y], 1)
        r = data[x].corr(data[y])
        xs = np.linspace(data[x].min(), data[x].max(), 50)
        fig.add_trace(go.Scatter(x=xs, y=slope * xs + intercept, mode="lines",
                                 name=f"Trend (r = {r:.2f})", line=dict(color="#111827", width=3, dash="dash")))
        strength = "strong" if abs(r) >= 0.7 else "moderate" if abs(r) >= 0.4 else "weak"
        direction = "positive" if r > 0 else "negative"
        m1, m2, m3 = st.columns(3)
        m1.metric("Pearson correlation (r)", f"{r:.2f}", f"{strength} {direction}", delta_color="off")
        m2.metric("R²", f"{r ** 2:.2f}", help="Share of variance in Y explained by X")
        m3.metric("Slope", f"{slope:,.3f}", help=f"Change in {pretty(y)} per 1 unit of {pretty(x)}")
    show_chart(fig, "scatter_chart")


def view_radar():
    if need_spend(3) or not cat_cols:
        if not cat_cols:
            st.info("No categorical columns available for grouping.")
        return
    c1, c2 = st.columns(2)
    group = c1.selectbox("Compare groups of", cat_cols,
                         index=safe_index(cat_cols, pick(cat_cols, ("living", "hostel", "accommodation", "residence", "resid", "gender"))),
                         format_func=pretty)
    feats = c2.multiselect("Spending dimensions (min. 3)", spend_cols, default=spend_cols[:8], format_func=pretty)
    c3, c4 = st.columns(2)
    mode = c3.radio("Scale", ["Average amount", "Index (overall average = 100)"], horizontal=True)
    options = sorted(df_f[group].unique(), key=natural_key)
    top = list(df_f[group].value_counts().index[:4])
    groups = c4.multiselect("Groups to compare", options, default=[o for o in options if o in top])
    if len(feats) < 3:
        st.warning("Select at least 3 spending dimensions.")
        return
    if not groups:
        st.warning("Select at least one group.")
        return

    means = df_f[df_f[group].isin(groups)].groupby(group)[feats].mean()
    if mode.startswith("Index"):
        overall = df_f[feats].mean().replace(0, np.nan)
        means = means.div(overall).mul(100).fillna(0)
    maxv = float(np.nanmax(means.values)) if means.size else 1.0
    theta = [pretty(f) for f in feats]
    theta_closed = theta + [theta[0]]

    fig = go.Figure()
    for i, g in enumerate(groups):
        if g not in means.index:
            continue
        vals = means.loc[g].tolist()
        fig.add_trace(go.Scatterpolar(r=vals + [vals[0]], theta=theta_closed, fill="toself", name=str(g),
                                      line=dict(color=PALETTE[i % len(PALETTE)], width=2), opacity=0.55))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, maxv * 1.1 if maxv > 0 else 1])),
        showlegend=True,
        title=f"Spending profile by {pretty(group)}",
    )
    show_chart(fig, "radar_chart")


RENDERERS = {"bar": view_bar, "donut": view_donut, "line": view_line, "scatter": view_scatter, "radar": view_radar}

if not selected_views:
    st.info("👈 Use **What do you want to see?** in the sidebar to choose which views to display.")
else:
    for tab, name in zip(st.tabs(selected_views), selected_views):
        with tab:
            RENDERERS[VIEWS[name]]()

# ─────────────────────────────────────────────────────────────────────────────
# DATA EXPLORER & EXPORT
# ─────────────────────────────────────────────────────────────────────────────
st.write("")
with st.expander("🗂️ Data Explorer — filtered data", expanded=False):
    st.caption(f"{len(df_f):,} rows × {df_f.shape[1]} columns (reflects the sidebar filters)")
    shown = st.multiselect("Columns to display", list(df_f.columns), default=list(df_f.columns), format_func=pretty)
    show_df(df_f[shown] if shown else df_f)
    st.download_button(
        "⬇️ Download filtered data (CSV)",
        data=df_f.to_csv(index=False).encode("utf-8"),
        file_name="filtered_student_survey.csv",
        mime="text/csv",
    )

st.caption("Built with Streamlit & Plotly · All charts update instantly as you change the sidebar filters.")
