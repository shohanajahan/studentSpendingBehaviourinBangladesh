# ================================================================
# UNIVERSITY STUDENT SPENDING BEHAVIOR DASHBOARD
# Complete Streamlit application
#
# 1) Save as: app.py
# 2) Keep your Excel file beside app.py OR upload it in the sidebar.
# 3) Install: pip install streamlit pandas numpy plotly openpyxl
# 4) Run: streamlit run app.py
# ================================================================

from io import BytesIO
import re
import warnings

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

warnings.filterwarnings("ignore", category=FutureWarning)

# ============================== PAGE ==============================

st.set_page_config(
    page_title="University Student Spending Dashboard",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

COLORS = [
    "#4F46E5", "#06B6D4", "#F59E0B", "#10B981", "#EF4444",
    "#8B5CF6", "#EC4899", "#14B8A6", "#F97316", "#64748B",
]

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1700px;}
    .hero {
        padding: 28px 30px; border-radius: 18px; margin-bottom: 20px;
        background: linear-gradient(115deg,#1E1B4B 0%,#4338CA 52%,#0891B2 100%);
    }
    .hero h1 {color:#fff; font-size:32px; margin:0; font-weight:750;}
    .hero p {color:#E0F2FE; font-size:15px; margin:8px 0 0 0;}
    .section-note {color:#64748B; font-size:13px;}
    div[data-testid="stMetric"] {
        background:#fff; border:1px solid #E2E8F0; border-left:5px solid #4F46E5;
        padding:14px 16px; border-radius:12px;
    }
    [data-testid="stSidebar"] {border-right:1px solid #E5E7EB;}
    </style>
    <div class="hero">
      <h1>🎓 University Student Spending Behavior</h1>
      <p>Interactive survey analytics • Income • Expenses • Financial habits • Student comparisons</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ============================== HELPERS ==============================

def pretty(value):
    return str(value).replace("_", " ").replace("-", " ").title()


def money(value, symbol):
    if value is None or pd.isna(value):
        return "N/A"
    return f"{symbol}{value:,.2f}"


def natural_key(value):
    parts = re.split(r"(\d+)", str(value))
    return [int(part) if part.isdigit() else part.lower() for part in parts]


def unique_columns(columns):
    """Make duplicate column names unique and safe to reference."""
    seen = {}
    result = []
    for column in columns:
        name = str(column).strip().lower()
        name = re.sub(r"[^a-z0-9]+", "_", name).strip("_")
        if not name:
            name = "column"
        count = seen.get(name, 0)
        seen[name] = count + 1
        result.append(name if count == 0 else f"{name}_{count + 1}")
    return result


def render_chart(fig, key, height=480):
    fig.update_layout(
        template="plotly_white",
        colorway=COLORS,
        height=height,
        margin=dict(l=25, r=25, t=75, b=35),
        font=dict(family="Arial", size=12, color="#334155"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend_title_text="",
    )
    st.plotly_chart(
        fig,
        use_container_width=True,
        key=key,
        config={"displaylogo": False, "responsive": True},
    )


def show_empty(message):
    st.info(message)


def safe_mean(frame, column):
    if column not in frame.columns:
        return np.nan
    values = pd.to_numeric(frame[column], errors="coerce")
    return values.mean()


# ============================== DATA LOADING ==============================

@st.cache_data(show_spinner=False)
def load_uploaded_data(file_bytes, filename):
    buffer = BytesIO(file_bytes)
    lower_name = filename.lower()

    if lower_name.endswith(".csv"):
        data = pd.read_csv(buffer)
    elif lower_name.endswith((".xlsx", ".xls")):
        data = pd.read_excel(buffer)
    else:
        raise ValueError("Please upload an Excel (.xlsx/.xls) or CSV file.")

    data.columns = unique_columns(data.columns)
    data = data.dropna(how="all").reset_index(drop=True)

    # Convert text-formatted numbers such as "1,200" to numeric.
    for column in data.columns:
        if pd.api.types.is_numeric_dtype(data[column]):
            continue
        if pd.api.types.is_datetime64_any_dtype(data[column]):
            continue

        original = data[column]
        text = original.astype("string").str.strip()
        cleaned = (
            text.str.replace(",", "", regex=False)
                .str.replace(r"^[৳$€£]\s*", "", regex=True)
                .str.replace(r"\s*(৳|BDT|Tk\.?)$", "", regex=True, case=False)
        )
        converted = pd.to_numeric(cleaned, errors="coerce")
        valid = text.notna().sum()

        if valid > 0 and converted.notna().sum() / valid >= 0.85:
            data[column] = converted
        else:
            data[column] = original.astype("object")

    return data


def detect_columns(data):
    numeric = [
        col for col in data.columns
        if pd.api.types.is_numeric_dtype(data[col])
    ]

    id_pattern = re.compile(
        r"(^|_)(id|sl|sr|serial|index|timestamp|response_id)($|_)|^s_?no$"
    )
    numeric = [col for col in numeric if not id_pattern.search(col)]

    income_words = (
        "income", "allowance", "pocket_money", "pocket", "salary",
        "stipend", "monthly_budget", "budget",
    )
    spend_words = (
        "spend", "spent", "expense", "cost", "food", "transport",
        "rent", "entertain", "book", "tuition", "shopping", "grocery",
        "utility", "health", "medical", "travel", "cloth", "recreat",
        "internet", "mobile", "fee", "snack", "outing", "dining",
        "subscription", "accommodation", "hostel",
    )
    non_spend_words = (
        "age", "gpa", "cgpa", "score", "rating", "hours", "rank",
        "semester", "credit", "year_of_study",
    )

    income = [c for c in numeric if any(k in c for k in income_words)]
    total = [
        c for c in numeric
        if "total" in c and any(k in c for k in ("spend", "expense", "cost"))
    ]
    spending = [
        c for c in numeric
        if any(k in c for k in spend_words)
        and not any(k in c for k in income_words)
        and c not in total
    ]

    if not spending:
        spending = [
            c for c in numeric
            if c not in income + total
            and not any(k in c for k in non_spend_words)
            and data[c].nunique(dropna=True) > 1
        ]

    categorical = []
    for col in data.columns:
        series = data[col]
        if pd.api.types.is_datetime64_any_dtype(series):
            continue
        if col in numeric:
            if any(k in col for k in ("year", "semester")) and series.nunique(dropna=True) <= 20:
                categorical.append(col)
            continue
        if 2 <= series.nunique(dropna=True) <= 100:
            categorical.append(col)

    return numeric, categorical, income, spending, total


# ============================== SIDEBAR: FILE ==============================

st.sidebar.title("🎛️ Dashboard Controls")
st.sidebar.caption("Upload a survey file or use the default Excel file.")

uploaded_file = st.sidebar.file_uploader(
    "Upload student survey dataset",
    type=["xlsx", "xls", "csv"],
)

if uploaded_file is not None:
    try:
        raw_df = load_uploaded_data(uploaded_file.getvalue(), uploaded_file.name)
        source_name = uploaded_file.name
    except Exception as error:
        st.error(f"Dataset could not be read: {error}")
        st.stop()
else:
    default_filename = "combined_university_student_survey-1.xlsx"
    try:
        with open(default_filename, "rb") as file:
            raw_df = load_uploaded_data(file.read(), default_filename)
        source_name = default_filename
    except FileNotFoundError:
        st.warning(
            "No dataset has been loaded. Upload your Excel/CSV file from the sidebar. "
            "Or put combined_university_student_survey-1.xlsx beside app.py."
        )
        st.stop()
    except Exception as error:
        st.error(f"Could not load the default dataset: {error}")
        st.stop()

if raw_df.empty:
    st.error("The dataset has no usable rows.")
    st.stop()

numeric_cols, categorical_cols, detected_income, detected_spending, detected_total = detect_columns(raw_df)

# ============================== COLUMN MAPPING ==============================

st.sidebar.markdown("---")
st.sidebar.subheader("⚙️ Column Mapping")

currency = st.sidebar.text_input("Currency symbol", value="৳", max_chars=6)

default_spending = [c for c in detected_spending if c in numeric_cols]
selected_spending = st.sidebar.multiselect(
    "Spending category columns",
    options=numeric_cols,
    default=default_spending,
    format_func=pretty,
)

income_choices = ["None"] + detected_income
income_choice = st.sidebar.selectbox(
    "Income / allowance column",
    income_choices,
    format_func=lambda x: x if x == "None" else pretty(x),
)
income_col = None if income_choice == "None" else income_choice

total_choices = [AUTO_TOTAL] + detected_total
total_choice = st.sidebar.selectbox(
    "Total spending column",
    total_choices,
    format_func=lambda x: x if x == AUTO_TOTAL else pretty(x),
)

# Always work on a fresh copy.
df = raw_df.copy()

# Fill categorical missing values without turning numeric values into strings.
for col in categorical_cols:
    df[col] = df[col].astype("string").fillna("Unknown").astype(str)

selected_spending = [
    col for col in selected_spending
    if col != income_col and col != total_choice
]

if total_choice == AUTO_TOTAL:
    if selected_spending:
        df["computed_total_spending"] = df[selected_spending].apply(
            pd.to_numeric, errors="coerce"
        ).sum(axis=1, min_count=1)
        total_col = "computed_total_spending"
    else:
        total_col = None
else:
    total_col = total_choice

# ============================== SIDEBAR: FILTERS ==============================

st.sidebar.markdown("---")
st.sidebar.subheader("🔎 Filter Students")

filtered = df.copy()

filterable_categories = [
    col for col in categorical_cols
    if filtered[col].nunique(dropna=True) > 1
]

selected_filter_columns = st.sidebar.multiselect(
    "Choose category filters",
    options=filterable_categories,
    default=filterable_categories[:4],
    format_func=pretty,
)

for col in selected_filter_columns:
    values = sorted(filtered[col].dropna().unique().tolist(), key=natural_key)
    selected_values = st.sidebar.multiselect(
        pretty(col),
        options=values,
        default=values,
        key=f"filter_category_{col}",
    )
    filtered = filtered[filtered[col].isin(selected_values)]

range_columns = []
for col in (income_col, total_col):
    if col and col in filtered.columns and col not in range_columns:
        range_columns.append(col)

for col in range_columns:
    series = pd.to_numeric(filtered[col], errors="coerce").dropna()
    if not series.empty and series.min() < series.max():
        low, high = float(series.min()), float(series.max())
        chosen_range = st.sidebar.slider(
            f"{pretty(col)} range",
            min_value=low,
            max_value=high,
            value=(low, high),
            key=f"filter_range_{col}",
        )
        filtered = filtered[
            pd.to_numeric(filtered[col], errors="coerce").between(
                chosen_range[0], chosen_range[1]
            )
        ]

st.sidebar.caption(f"Matched respondents: {len(filtered):,} / {len(df):,}")

if st.sidebar.button("↺ Reset all filters", use_container_width=True):
    for key in list(st.session_state.keys()):
        if key.startswith("filter_category_") or key.startswith("filter_range_"):
            del st.session_state[key]
    st.rerun()

if filtered.empty:
    st.warning("No respondents match these filters. Change or reset the filters.")
    st.stop()

# ============================== CHART SELECTION ==============================

st.sidebar.markdown("---")
st.sidebar.subheader("📊 Choose What to See")

VISUALS = [
    "Bar Chart",
    "Stacked Bar Chart",
    "Donut Chart",
    "Pie Chart",
    "Line Graph",
    "Area Chart",
    "Scatter Plot",
    "Bubble Chart",
    "Radar Chart",
    "Histogram",
    "Box Plot",
    "Violin Plot",
    "Treemap",
    "Correlation Heatmap",
    "Funnel Chart",
]

selected_visuals = st.sidebar.multiselect(
    "Select visualizations",
    options=VISUALS,
    default=VISUALS,
    key="chosen_visuals",
)

select_all_col, clear_all_col = st.sidebar.columns(2)
if select_all_col.button("Select all", use_container_width=True):
    st.session_state["chosen_visuals"] = VISUALS
    st.rerun()
if clear_all_col.button("Clear all", use_container_width=True):
    st.session_state["chosen_visuals"] = []
    st.rerun()

# Available columns after filtering
spending_cols = [
    col for col in selected_spending
    if col in filtered.columns
    and pd.to_numeric(filtered[col], errors="coerce").notna().any()
]
if total_col and total_col in filtered.columns and total_col not in spending_cols:
    spending_cols.append(total_col)

numeric_measures = [
    col for col in numeric_cols
    if col in filtered.columns
    and pd.to_numeric(filtered[col], errors="coerce").notna().any()
]
if total_col and total_col in filtered.columns and total_col not in numeric_measures:
    numeric_measures.append(total_col)

category_measures = [
    col for col in categorical_cols
    if col in filtered.columns and filtered[col].nunique(dropna=True) > 1
]

# ============================== KPI CARDS ==============================

st.subheader("📌 Key Performance Indicators")

kpis = [("👥 Respondents", f"{len(filtered):,}")]

if total_col and total_col in filtered.columns:
    kpis.extend([
        ("💳 Average spending", money(safe_mean(filtered, total_col), currency)),
        ("📏 Median spending", money(filtered[total_col].median(), currency)),
        ("⬆️ Maximum spending", money(filtered[total_col].max(), currency)),
    ])

if income_col and income_col in filtered.columns:
    kpis.append(("💰 Average income", money(safe_mean(filtered, income_col), currency)))
    if total_col and total_col in filtered.columns:
        avg_income = safe_mean(filtered, income_col)
        avg_spending = safe_mean(filtered, total_col)
        ratio = avg_spending / avg_income if pd.notna(avg_income) and avg_income > 0 else np.nan
        kpis.append(("⚖️ Spending / income", f"{ratio:.1%}" if pd.notna(ratio) else "N/A"))

if spending_cols:
    category_means = filtered[spending_cols].apply(pd.to_numeric, errors="coerce").mean().dropna()
    if not category_means.empty:
        kpis.append(("🏆 Highest average category", pretty(category_means.idxmax())))

for start in range(0, len(kpis), 4):
    current = kpis[start:start + 4]
    columns = st.columns(len(current))
    for column, (label, value) in zip(columns, current):
        column.metric(label, value)

st.caption(f"Dataset: {source_name}  •  {len(df):,} total records  •  {len(filtered):,} filtered records")
st.markdown("---")

# ============================== SHARED CHART CONTROLS ==============================

def category_selector(label, key, default=None):
    if not category_measures:
        return None
    options = category_measures
    index = options.index(default) if default in options else 0
    return st.selectbox(label, options, index=index, format_func=pretty, key=key)


def spending_selector(label, key, default=None, multi=False):
    if not spending_cols:
        return [] if multi else None
    if multi:
        initial = default if default is not None else spending_cols[:6]
        initial = [x for x in initial if x in spending_cols]
        return st.multiselect(label, spending_cols, default=initial, format_func=pretty, key=key)
    options = spending_cols
    index = options.index(default) if default in options else 0
    return st.selectbox(label, options, index=index, format_func=pretty, key=key)


if not selected_visuals:
    st.info("Choose one or more charts from the sidebar to display your dashboard.")

# ============================== 1. BAR CHART ==============================

if "Bar Chart" in selected_visuals:
    st.subheader("📊 Bar Chart — Spending by Student Group")
    if spending_cols and category_measures:
        c1, c2, c3 = st.columns(3)
        group = c1.selectbox("Group students by", category_measures, format_func=pretty, key="bar_group")
        measure = c2.selectbox("Spending measure", spending_cols, format_func=pretty, key="bar_measure")
        aggregation = c3.selectbox("Calculation", ["Average", "Median", "Total"], key="bar_agg")
        agg_func = {"Average": "mean", "Median": "median", "Total": "sum"}[aggregation]
        result = filtered.groupby(group, observed=True)[measure].agg(agg_func).reset_index()
        result[group] = result[group].astype(str)
        fig = px.bar(result, x=group, y=measure, color=group, title=f"{aggregation} {pretty(measure)} by {pretty(group)}", color_discrete_sequence=COLORS)
        fig.update_layout(showlegend=False)
        render_chart(fig, "chart_bar")
    else:
        show_empty("Select at least one spending category and one categorical grouping column.")
    st.markdown("---")

# ============================== 2. STACKED BAR ==============================

if "Stacked Bar Chart" in selected_visuals:
    st.subheader("📚 Stacked Bar Chart — Category Composition")
    if spending_cols and category_measures:
        c1, c2 = st.columns(2)
        group = c1.selectbox("Group by", category_measures, format_func=pretty, key="stack_group")
        measures = c2.multiselect("Spending categories", spending_cols, default=spending_cols[:6], format_func=pretty, key="stack_measures")
        if measures:
            result = filtered.groupby(group, observed=True)[measures].mean().reset_index()
            long = result.melt(id_vars=group, var_name="Category", value_name="Average spending")
            long[group] = long[group].astype(str)
            fig = px.bar(long, x=group, y="Average spending", color="Category", barmode="stack", title=f"Average spending composition by {pretty(group)}", color_discrete_sequence=COLORS)
            render_chart(fig, "chart_stacked")
        else:
            show_empty("Select spending categories.")
    else:
        show_empty("Spending categories and a grouping column are required.")
    st.markdown("---")

# ============================== 3. DONUT ==============================

if "Donut Chart" in selected_visuals:
    st.subheader("🍩 Donut Chart — Spending Share")
    if spending_cols:
        totals = filtered[spending_cols].apply(pd.to_numeric, errors="coerce").sum().clip(lower=0)
        totals = totals[totals > 0]
        if not totals.empty:
            fig = px.pie(names=[pretty(x) for x in totals.index], values=totals.values, hole=0.55, title="Share of total spending by category", color_discrete_sequence=COLORS)
            fig.update_traces(textposition="inside", textinfo="percent+label")
            render_chart(fig, "chart_donut")
        else:
            show_empty("No positive spending values are available.")
    else:
        show_empty("Select spending categories in Column Mapping.")
    st.markdown("---")

# ============================== 4. PIE ==============================

if "Pie Chart" in selected_visuals:
    st.subheader("🥧 Pie Chart — Student Distribution")
    if category_measures:
        group = category_selector("Choose student characteristic", "pie_group")
        counts = filtered[group].value_counts().reset_index()
        counts.columns = ["Group", "Respondents"]
        fig = px.pie(counts, names="Group", values="Respondents", title=f"Respondents by {pretty(group)}", color_discrete_sequence=COLORS)
        fig.update_traces(textposition="inside", textinfo="percent+label")
        render_chart(fig, "chart_pie")
    else:
        show_empty("No categorical columns are available.")
    st.markdown("---")

# ============================== 5. LINE ==============================

if "Line Graph" in selected_visuals:
    st.subheader("📈 Line Graph — Spending Trends Across Groups")
    if spending_cols and category_measures:
        c1, c2, c3 = st.columns(3)
        x_col = c1.selectbox("X-axis group", category_measures, format_func=pretty, key="line_x")
        y_col = c2.selectbox("Spending measure", spending_cols, format_func=pretty, key="line_y")
        split_options = ["None"] + [c for c in category_measures if c != x_col]
        split = c3.selectbox("Separate lines by", split_options, format_func=lambda x: x if x == "None" else pretty(x), key="line_split")
        if split == "None":
            result = filtered.groupby(x_col, observed=True)[y_col].mean().reset_index()
            result[x_col] = result[x_col].astype(str)
            fig = px.line(result, x=x_col, y=y_col, markers=True, title=f"Average {pretty(y_col)} by {pretty(x_col)}", color_discrete_sequence=COLORS)
        else:
            result = filtered.groupby([x_col, split], observed=True)[y_col].mean().reset_index()
            result[x_col] = result[x_col].astype(str)
            fig = px.line(result, x=x_col, y=y_col, color=split, markers=True, title=f"{pretty(y_col)} by {pretty(x_col)} and {pretty(split)}", color_discrete_sequence=COLORS)
        render_chart(fig, "chart_line")
    else:
        show_empty("A spending measure and categorical grouping are required.")
    st.markdown("---")

# ============================== 6. AREA ==============================

if "Area Chart" in selected_visuals:
    st.subheader("🏔️ Area Chart — Spending Composition")
    if spending_cols and category_measures:
        c1, c2 = st.columns(2)
        group = c1.selectbox("X-axis group", category_measures, format_func=pretty, key="area_group")
        measures = c2.multiselect("Spending categories", spending_cols, default=spending_cols[:5], format_func=pretty, key="area_measures")
        if measures:
            result = filtered.groupby(group, observed=True)[measures].mean().reset_index()
            result[group] = result[group].astype(str)
            long = result.melt(id_vars=group, var_name="Category", value_name="Average spending")
            fig = px.area(long, x=group, y="Average spending", color="Category", title=f"Average spending composition by {pretty(group)}", color_discrete_sequence=COLORS)
            render_chart(fig, "chart_area")
        else:
            show_empty("Select at least one spending category.")
    else:
        show_empty("A spending category and grouping column are required.")
    st.markdown("---")

# ============================== 7. SCATTER ==============================

if "Scatter Plot" in selected_visuals:
    st.subheader("🔵 Scatter Plot — Relationship Between Variables")
    if len(numeric_measures) >= 2:
        c1, c2, c3 = st.columns(3)
        default_x = income_col if income_col in numeric_measures else numeric_measures[0]
        x_col = c1.selectbox("X-axis", numeric_measures, index=numeric_measures.index(default_x), format_func=pretty, key="scatter_x")
        y_options = [c for c in numeric_measures if c != x_col]
        preferred_y = total_col if total_col in y_options else y_options[0]
        y_col = c2.selectbox("Y-axis", y_options, index=y_options.index(preferred_y), format_func=pretty, key="scatter_y")
        color_options = ["None"] + category_measures
        color_by = c3.selectbox("Color by", color_options, format_func=lambda x: x if x == "None" else pretty(x), key="scatter_color")
        fig = px.scatter(filtered, x=x_col, y=y_col, color=None if color_by == "None" else color_by, hover_data=category_measures[:4], trendline="ols" if len(filtered) >= 3 else None, opacity=0.75, title=f"{pretty(y_col)} vs {pretty(x_col)}", color_discrete_sequence=COLORS)
        render_chart(fig, "chart_scatter")
        correlation = filtered[[x_col, y_col]].corr(numeric_only=True).iloc[0, 1]
        if pd.notna(correlation):
            st.caption(f"Pearson correlation: **{correlation:.3f}**. Correlation describes association, not causation.")
    else:
        show_empty("Scatter plot needs at least two numeric variables.")
    st.markdown("---")

# ============================== 8. BUBBLE ==============================

if "Bubble Chart" in selected_visuals:
    st.subheader("🫧 Bubble Chart — Three-Variable Comparison")
    if len(numeric_measures) >= 3:
        c1, c2, c3 = st.columns(3)
        x_col = c1.selectbox("X-axis", numeric_measures, format_func=pretty, key="bubble_x")
        y_opts = [c for c in numeric_measures if c != x_col]
        y_col = c2.selectbox("Y-axis", y_opts, format_func=pretty, key="bubble_y")
        size_opts = [c for c in numeric_measures if c not in (x_col, y_col)]
        size_col = c3.selectbox("Bubble size", size_opts, format_func=pretty, key="bubble_size")
        color_opts = ["None"] + category_measures
        color_by = st.selectbox("Color by group", color_opts, format_func=lambda x: x if x == "None" else pretty(x), key="bubble_color")
        bubble_data = filtered.copy()
        bubble_data[size_col] = pd.to_numeric(bubble_data[size_col], errors="coerce").clip(lower=0)
        fig = px.scatter(bubble_data, x=x_col, y=y_col, size=size_col, color=None if color_by == "None" else color_by, hover_data=category_measures[:3], title="Bubble comparison of student variables", color_discrete_sequence=COLORS, size_max=45)
        render_chart(fig, "chart_bubble")
    else:
        show_empty("Bubble chart needs at least three numeric variables.")
    st.markdown("---")

# ============================== 9. RADAR ==============================

if "Radar Chart" in selected_visuals:
    st.subheader("🕸️ Radar Chart — Student Group Spending Profile")
    if spending_cols and category_measures:
        c1, c2 = st.columns(2)
        group = c1.selectbox("Compare groups by", category_measures, format_func=pretty, key="radar_group")
        measures = c2.multiselect("Radar dimensions", spending_cols, default=spending_cols[:6], format_func=pretty, key="radar_measures")
        if measures:
            radar_data = filtered.groupby(group, observed=True)[measures].mean()
            fig = go.Figure()
            for group_name, row in radar_data.iterrows():
                labels = [pretty(c) for c in measures]
                values = row.fillna(0).tolist()
                fig.add_trace(go.Scatterpolar(r=values + values[:1], theta=labels + labels[:1], fill="toself", name=str(group_name)))
            fig.update_layout(polar=dict(radialaxis=dict(visible=True)), title=f"Average spending profile by {pretty(group)}")
            render_chart(fig, "chart_radar")
        else:
            show_empty("Choose at least one spending dimension.")
    else:
        show_empty("Radar chart needs spending categories and a grouping column.")
    st.markdown("---")

# ============================== 10. HISTOGRAM ==============================

if "Histogram" in selected_visuals:
    st.subheader("📶 Histogram — Distribution of a Variable")
    if numeric_measures:
        c1, c2 = st.columns(2)
        measure = c1.selectbox("Choose numeric variable", numeric_measures, format_func=pretty, key="hist_measure")
        bins = c2.slider("Number of bins", 5, 60, 20, key="hist_bins")
        fig = px.histogram(filtered, x=measure, nbins=bins, marginal="box", title=f"Distribution of {pretty(measure)}", color_discrete_sequence=COLORS)
        render_chart(fig, "chart_histogram")
    else:
        show_empty("No numeric variables are available.")
    st.markdown("---")

# ============================== 11. BOX ==============================

if "Box Plot" in selected_visuals:
    st.subheader("📦 Box Plot — Spending Spread and Outliers")
    if numeric_measures:
        c1, c2 = st.columns(2)
        measure = c1.selectbox("Numeric measure", numeric_measures, format_func=pretty, key="box_measure")
        group_options = ["None"] + category_measures
        group = c2.selectbox("Group by", group_options, format_func=lambda x: x if x == "None" else pretty(x), key="box_group")
        fig = px.box(filtered, x=None if group == "None" else group, y=measure, color=None if group == "None" else group, points="outliers", title=f"Distribution of {pretty(measure)}", color_discrete_sequence=COLORS)
        render_chart(fig, "chart_box")
    else:
        show_empty("No numeric variables are available.")
    st.markdown("---")

# ============================== 12. VIOLIN ==============================

if "Violin Plot" in selected_visuals:
    st.subheader("🎻 Violin Plot — Distribution Density")
    if numeric_measures:
        c1, c2 = st.columns(2)
        measure = c1.selectbox("Numeric measure", numeric_measures, format_func=pretty, key="violin_measure")
        group_options = ["None"] + category_measures
        group = c2.selectbox("Group by", group_options, format_func=lambda x: x if x == "None" else pretty(x), key="violin_group")
        fig = px.violin(filtered, x=None if group == "None" else group, y=measure, color=None if group == "None" else group, box=True, points="outliers", title=f"Density of {pretty(measure)}", color_discrete_sequence=COLORS)
        render_chart(fig, "chart_violin")
    else:
        show_empty("No numeric variables are available.")
    st.markdown("---")

# ============================== 13. TREEMAP ==============================

if "Treemap" in selected_visuals:
    st.subheader("🌳 Treemap — Spending Category Composition")
    if spending_cols:
        totals = filtered[spending_cols].apply(pd.to_numeric, errors="coerce").sum().clip(lower=0)
        tree_data = totals[totals > 0].rename_axis("Category").reset_index(name="Spending")
        if not tree_data.empty:
            tree_data["Category"] = tree_data["Category"].map(pretty)
            fig = px.treemap(tree_data, path=["Category"], values="Spending", color="Spending", color_continuous_scale="Blues", title="Total spending by category")
            render_chart(fig, "chart_treemap")
        else:
            show_empty("No positive spending values are available.")
    else:
        show_empty("Select spending categories in Column Mapping.")
    st.markdown("---")

# ============================== 14. HEATMAP ==============================

if "Correlation Heatmap" in selected_visuals:
    st.subheader("🔥 Correlation Heatmap — Numeric Variable Relationships")
    if len(numeric_measures) >= 2:
        corr = filtered[numeric_measures].corr(numeric_only=True)
        fig = px.imshow(corr, text_auto=".2f", aspect="auto", zmin=-1, zmax=1, color_continuous_scale="RdBu_r", title="Correlation matrix")
        render_chart(fig, "chart_heatmap", height=600)
        st.caption("Values near +1 indicate positive association; values near -1 indicate negative association. Correlation does not prove causation.")
    else:
        show_empty("Heatmap needs at least two numeric variables.")
    st.markdown("---")

# ============================== 15. FUNNEL ==============================

if "Funnel Chart" in selected_visuals:
    st.subheader("🔻 Funnel Chart — Spending Category Ranking")
    if spending_cols:
        totals = filtered[spending_cols].apply(pd.to_numeric, errors="coerce").sum().clip(lower=0)
        totals = totals[totals > 0].sort_values(ascending=False)
        if not totals.empty:
            fig = go.Figure(go.Funnel(
                y=[pretty(c) for c in totals.index],
                x=totals.values,
                textinfo="value+percent initial",
                marker={"color": COLORS},
            ))
            fig.update_layout(title="Categories ranked by total spending")
            render_chart(fig, "chart_funnel")
        else:
            show_empty("No positive spending values are available.")
    else:
        show_empty("Select spending categories in Column Mapping.")
    st.markdown("---")

# ============================== DATA TABLE & DOWNLOAD ==============================

st.subheader("📋 Survey Data Preview")
st.caption("This table shows the records after applying your filters.")
st.dataframe(filtered, use_container_width=True, height=380)

csv_bytes = filtered.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    label="⬇️ Download filtered data as CSV",
    data=csv_bytes,
    file_name="student_spending_filtered_data.csv",
    mime="text/csv",
)

st.markdown("---")
st.caption(
    "University Student Spending Behavior Dashboard • Built with Python, "
    "Streamlit, Pandas, NumPy and Plotly"
)
