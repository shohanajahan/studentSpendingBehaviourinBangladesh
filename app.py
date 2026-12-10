import re
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ==========================================================
# UNIVERSITY STUDENT SPENDING BEHAVIOR DASHBOARD
# Save this file as app.py
# Run: streamlit run app.py
# ==========================================================

st.set_page_config(
    page_title="Student Spending Analytics",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

COLORS = [
    "#4F46E5", "#06B6D4", "#F59E0B", "#10B981",
    "#EF4444", "#8B5CF6", "#EC4899", "#14B8A6",
]
AUTO_TOTAL = "Auto-calculate from selected categories"
NO_COLUMN = "— None —"

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.3rem; max-width: 1600px;}
    .hero {
        background: linear-gradient(120deg,#312E81,#4F46E5,#0891B2);
        padding: 28px; border-radius: 18px; margin-bottom: 22px;
    }
    .hero h1 {color: white; margin: 0; font-size: 32px;}
    .hero p {color: #E0F2FE; margin: 8px 0 0 0; font-size: 16px;}
    div[data-testid="stMetric"] {
        background: white; border: 1px solid #E5E7EB;
        border-left: 5px solid #4F46E5; border-radius: 12px;
        padding: 14px 17px; box-shadow: 0 2px 5px rgba(0,0,0,.04);
    }
    </style>
    <div class="hero">
      <h1>🎓 University Student Spending Analytics</h1>
      <p>Explore student income, expenses, spending patterns and financial behavior.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# --------------------------- Data loading ---------------------------

@st.cache_data(show_spinner=False)
def read_dataset(file_bytes, file_name):
    from io import BytesIO
    buffer = BytesIO(file_bytes)
    if file_name.lower().endswith(".csv"):
        data = pd.read_csv(buffer)
    else:
        data = pd.read_excel(buffer)

    data.columns = (
        data.columns.astype(str).str.strip().str.lower()
        .str.replace(r"[^a-z0-9]+", "_", regex=True)
        .str.strip("_")
    )
    data = data.loc[:, ~data.columns.str.startswith("unnamed")]
    data = data.dropna(how="all").reset_index(drop=True)

    for col in data.columns:
        if pd.api.types.is_numeric_dtype(data[col]) or pd.api.types.is_datetime64_any_dtype(data[col]):
            continue
        text = data[col].astype("string").str.strip()
        cleaned = text.str.replace(",", "", regex=False)
        numeric = pd.to_numeric(cleaned, errors="coerce")
        valid_count = text.notna().sum()
        if valid_count and numeric.notna().sum() / valid_count >= 0.90:
            data[col] = numeric
        else:
            data[col] = text.astype(object).where(text.notna(), np.nan)

    return data


uploaded = st.sidebar.file_uploader(
    "📂 Upload survey dataset",
    type=["xlsx", "xls", "csv"],
    help="Upload your student survey Excel or CSV file.",
)

if uploaded is not None:
    try:
        raw_df = read_dataset(uploaded.getvalue(), uploaded.name)
    except Exception as exc:
        st.error(f"Could not read the uploaded file: {exc}")
        st.stop()
else:
    default_file = "combined_university_student_survey-1.xlsx"
    try:
        with open(default_file, "rb") as f:
            raw_df = read_dataset(f.read(), default_file)
    except FileNotFoundError:
        st.info(
            "Upload your survey dataset using the sidebar. "
            "Alternatively, place 'combined_university_student_survey-1.xlsx' "
            "in the same folder as app.py."
        )
        st.stop()
    except Exception as exc:
        st.error(f"Could not read {default_file}: {exc}")
        st.stop()

if raw_df.empty:
    st.error("The uploaded dataset is empty.")
    st.stop()

# --------------------------- Detect columns ---------------------------

income_keywords = ("income", "allowance", "pocket", "salary", "stipend")
spending_keywords = (
    "spend", "spent", "expense", "cost", "food", "transport", "rent",
    "entertain", "book", "tuition", "shopping", "grocery", "utility",
    "health", "medical", "travel", "cloth", "recreat", "internet",
    "mobile", "fee", "snack", "outing", "dining", "subscription",
)
non_spending_keywords = (
    "age", "gpa", "year", "rating", "score", "hours", "satisf",
    "rank", "semester", "credit",
)
id_pattern = re.compile(r"(^|_)(id|sl|sr|serial|index|timestamp)($|_)|^s_?no$")

numeric_cols = [
    c for c in raw_df.columns
    if pd.api.types.is_numeric_dtype(raw_df[c]) and not id_pattern.search(c)
]

categorical_cols = []
for c in raw_df.columns:
    if id_pattern.search(c):
        continue
    if pd.api.types.is_bool_dtype(raw_df[c]):
        categorical_cols.append(c)
    elif not pd.api.types.is_numeric_dtype(raw_df[c]):
        if 2 <= raw_df[c].nunique(dropna=True) <= 50:
            categorical_cols.append(c)
    elif any(k in c for k in ("year", "semester")) and raw_df[c].nunique(dropna=True) <= 12:
        categorical_cols.append(c)

income_detected = [c for c in numeric_cols if any(k in c for k in income_keywords)]
total_detected = [
    c for c in numeric_cols
    if "total" in c and any(k in c for k in ("spend", "expense", "cost"))
]
spending_detected = [
    c for c in numeric_cols
    if any(k in c for k in spending_keywords)
    and not any(k in c for k in income_keywords)
    and "total" not in c
]

if not spending_detected:
    spending_detected = [
        c for c in numeric_cols
        if c not in income_detected + total_detected
        and not any(k in c for k in non_spending_keywords)
    ]

# Convert categorical columns to readable labels
df = raw_df.copy()
for col in categorical_cols:
    df[col] = df[col].astype("string").fillna("Unknown").astype(str)

def pretty(col):
    return str(col).replace("_", " ").title()

def money(value, symbol):
    if pd.isna(value):
        return "N/A"
    return f"{symbol}{value:,.2f}"

def show_chart(fig, key, height=470):
    fig.update_layout(
        template="plotly_white",
        colorway=COLORS,
        height=height,
        margin=dict(l=25, r=25, t=70, b=35),
        font=dict(size=12),
        paper_bgcolor="white",
        plot_bgcolor="white",
        legend_title_text="",
    )
    st.plotly_chart(fig, use_container_width=True, key=key)

# --------------------------- Sidebar mapping ---------------------------

st.sidebar.markdown("---")
st.sidebar.header("⚙️ Column Mapping")

currency = st.sidebar.text_input("Currency symbol", value="৳", max_chars=5)

default_spending = [c for c in spending_detected if c in numeric_cols]
spend_cols = st.sidebar.multiselect(
    "Spending category columns",
    options=numeric_cols,
    default=default_spending,
    format_func=pretty,
)

income_options = [NO_COLUMN] + income_detected
income_choice = st.sidebar.selectbox(
    "Income / allowance column",
    income_options,
    format_func=lambda x: x if x == NO_COLUMN else pretty(x),
)
income_col = None if income_choice == NO_COLUMN else income_choice

total_options = [AUTO_TOTAL] + [c for c in total_detected if c not in spend_cols]
total_choice = st.sidebar.selectbox(
    "Total spending column",
    total_options,
    format_func=lambda x: x if x == AUTO_TOTAL else pretty(x),
)

# Work on a fresh copy so the original data remains unchanged.
df = raw_df.copy()
for col in categorical_cols:
    df[col] = df[col].astype("string").fillna("Unknown").astype(str)

spend_cols = [c for c in spend_cols if c != income_col]
if total_choice == AUTO_TOTAL:
    if spend_cols:
        df["computed_total_spending"] = df[spend_cols].sum(axis=1, min_count=1)
        total_col = "computed_total_spending"
    else:
        total_col = None
else:
    total_col = total_choice

# --------------------------- Filters ---------------------------

st.sidebar.markdown("---")
st.sidebar.header("🔎 Student Filters")

filtered = df.copy()
filter_categories = st.sidebar.multiselect(
    "Choose category filters",
    options=categorical_cols,
    default=categorical_cols[:3],
    format_func=pretty,
)

for col in filter_categories:
    options = sorted(filtered[col].dropna().unique().tolist(), key=str)
    selected = st.sidebar.multiselect(
        f"{pretty(col)}",
        options,
        default=options,
        key=f"category_filter_{col}",
    )
    filtered = filtered[filtered[col].isin(selected)]

numeric_filter_cols = []
for col in (income_col, total_col):
    if col and col in filtered.columns and col not in numeric_filter_cols:
        numeric_filter_cols.append(col)

for col in numeric_filter_cols:
    series = filtered[col].dropna()
    if not series.empty and series.min() < series.max():
        low, high = float(series.min()), float(series.max())
        selected_range = st.sidebar.slider(
            f"{pretty(col)} range",
            min_value=low,
            max_value=high,
            value=(low, high),
            key=f"numeric_filter_{col}",
        )
        filtered = filtered[filtered[col].between(*selected_range)]

st.sidebar.caption(f"{len(filtered):,} of {len(df):,} respondents match the filters.")

if st.sidebar.button("↺ Reset filters"):
    st.rerun()

if filtered.empty:
    st.warning("No respondents match the selected filters. Reset or adjust your filters.")
    st.stop()

# --------------------------- Visualization chooser ---------------------------

st.sidebar.markdown("---")
st.sidebar.header("📊 Visualization Selection")

VISUALS = [
    "Bar Chart", "Donut Chart", "Line Graph", "Scatter Plot",
    "Radar Chart", "Histogram", "Box Plot", "Violin Plot",
    "Area Chart", "Treemap", "Correlation Heatmap",
]

selected_visuals = st.sidebar.multiselect(
    "What do you want to see?",
    VISUALS,
    default=VISUALS,
    key="selected_visuals",
)

b1, b2 = st.sidebar.columns(2)
if b1.button("Select all"):
    st.session_state["selected_visuals"] = VISUALS
    st.rerun()
if b2.button("Clear all"):
    st.session_state["selected_visuals"] = []
    st.rerun()

available_spending = [
    c for c in spend_cols
    if c in filtered.columns and filtered[c].notna().any()
]
if total_col and total_col in filtered.columns and total_col not in available_spending:
    available_spending.append(total_col)

available_numeric = [
    c for c in numeric_cols
    if c in filtered.columns and filtered[c].notna().any()
]
if total_col and total_col in filtered.columns and total_col not in available_numeric:
    available_numeric.append(total_col)

available_categories = [
    c for c in categorical_cols
    if c in filtered.columns and filtered[c].nunique(dropna=True) > 1
]

# --------------------------- KPI cards ---------------------------

st.subheader("📌 Key Performance Indicators")

kpis = [("👥 Respondents", f"{len(filtered):,}")]
if total_col and total_col in filtered:
    kpis.extend([
        ("💳 Average spending", money(filtered[total_col].mean(), currency)),
        ("📏 Median spending", money(filtered[total_col].median(), currency)),
        ("⬆️ Highest spending", money(filtered[total_col].max(), currency)),
    ])
if income_col and income_col in filtered:
    kpis.append(("💰 Average income", money(filtered[income_col].mean(), currency)))
    if total_col and total_col in filtered:
        avg_income = filtered[income_col].mean()
        avg_spending = filtered[total_col].mean()
        ratio = avg_spending / avg_income if pd.notna(avg_income) and avg_income > 0 else np.nan
        kpis.append(("⚖️ Spending / income", f"{ratio:.1%}" if pd.notna(ratio) else "N/A"))
if available_spending:
    means = filtered[available_spending].mean(numeric_only=True).dropna()
    if not means.empty:
        kpis.append(("🏆 Top category", pretty(means.idxmax())))

for start in range(0, len(kpis), 4):
    metric_cols = st.columns(min(4, len(kpis[start:start + 4])))
    for col, (label, value) in zip(metric_cols, kpis[start:start + 4]):
        col.metric(label, value)

st.caption("All charts and KPI cards update when you change the sidebar filters.")
st.markdown("---")

if not selected_visuals:
    st.info("Choose one or more visualizations from the sidebar to display charts.")

# Shared grouping selection
if available_categories and any(v in selected_visuals for v in ("Bar Chart", "Line Graph", "Radar Chart", "Area Chart")):
    shared_group = st.selectbox(
        "👥 Main student grouping",
        available_categories,
        format_func=pretty,
        key="shared_group",
    )
else:
    shared_group = available_categories[0] if available_categories else None

# --------------------------- 1. Bar chart ---------------------------

if "Bar Chart" in selected_visuals:
    st.subheader("📊 Spending Comparison — Bar Chart")
    if available_spending and available_categories:
        c1, c2 = st.columns(2)
        group_col = c1.selectbox("Compare students by", available_categories, index=available_categories.index(shared_group) if shared_group in available_categories else 0, format_func=pretty, key="bar_group")
        aggregation = c2.selectbox("Aggregation", ["Average", "Median", "Total"], key="bar_aggregation")
        selected_measures = st.multiselect("Spending measures", available_spending, default=available_spending[:8], format_func=pretty, key="bar_measures")
        if selected_measures:
            agg = {"Average": "mean", "Median": "median", "Total": "sum"}[aggregation]
            grouped = filtered.groupby(group_col, observed=True)[selected_measures].agg(agg).reset_index()
            long = grouped.melt(id_vars=group_col, var_name="Spending category", value_name="Amount")
            fig = px.bar(long, x=group_col, y="Amount", color="Spending category", barmode="group", title=f"{aggregation} spending by {pretty(group_col)}", color_discrete_sequence=COLORS)
            fig.update_xaxes(title=pretty(group_col))
            fig.update_yaxes(title=f"{aggregation} spending ({currency})")
            show_chart(fig, "bar_chart")
        else:
            st.info("Select at least one spending measure.")
    else:
        st.info("Bar chart needs at least one spending measure and one category column.")
    st.markdown("---")

# --------------------------- 2. Donut chart ---------------------------

if "Donut Chart" in selected_visuals:
    st.subheader("🍩 Spending Breakdown — Donut Chart")
    if available_spending:
        values = filtered[available_spending].sum().clip(lower=0).dropna()
        values = values[values > 0]
        if not values.empty:
            fig = px.pie(names=[pretty(c) for c in values.index], values=values.values, hole=0.52, title="Share of total spending by category", color_discrete_sequence=COLORS)
            fig.update_traces(textposition="inside", textinfo="percent+label")
            show_chart(fig, "donut_chart")
        else:
            st.info("No positive spending values are available.")
    else:
        st.info("No spending columns are selected.")
    st.markdown("---")

# --------------------------- 3. Line graph ---------------------------

if "Line Graph" in selected_visuals:
    st.subheader("📈 Spending Trends — Line Graph")
    if available_spending and available_categories:
        c1, c2 = st.columns(2)
        x_col = c1.selectbox("X-axis / group", available_categories, format_func=pretty, key="line_x")
        y_col = c2.selectbox("Spending measure", available_spending, format_func=pretty, key="line_y")
        split_options = [NO_COLUMN] + [c for c in available_categories if c != x_col]
        split_col = st.selectbox("Optional: split lines by", split_options, format_func=lambda x: x if x == NO_COLUMN else pretty(x), key="line_split")
        if split_col == NO_COLUMN:
            trend = filtered.groupby(x_col, observed=True)[y_col].mean().reset_index()
            trend[x_col] = trend[x_col].astype(str)
            fig = px.line(trend, x=x_col, y=y_col, markers=True, title=f"Average {pretty(y_col)} by {pretty(x_col)}", color_discrete_sequence=COLORS)
        else:
            trend = filtered.groupby([x_col, split_col], observed=True)[y_col].mean().reset_index()
            trend[x_col] = trend[x_col].astype(str)
            fig = px.line(trend, x=x_col, y=y_col, color=split_col, markers=True, title=f"{pretty(y_col)} by {pretty(x_col)} and {pretty(split_col)}", color_discrete_sequence=COLORS)
        show_chart(fig, "line_chart")
    else:
        st.info("Line graph needs a spending measure and a category column.")
    st.markdown("---")

# --------------------------- 4. Scatter plot ---------------------------

if "Scatter Plot" in selected_visuals:
    st.subheader("🔵 Relationship Analysis — Scatter Plot")
    if len(available_numeric) >= 2:
        c1, c2, c3 = st.columns(3)
        default_x = income_col if income_col in available_numeric else available_numeric[0]
        default_y = total_col if total_col in available_numeric and total_col != default_x else next((c for c in available_numeric if c != default_x), available_numeric[1])
        x_col = c1.selectbox("X-axis variable", available_numeric, index=available_numeric.index(default_x), format_func=pretty, key="scatter_x")
        y_choices = [c for c in available_numeric if c != x_col]
        y_col = c2.selectbox("Y-axis variable", y_choices, index=y_choices.index(default_y) if default_y in y_choices else 0, format_func=pretty, key="scatter_y")
        color_choices = [NO_COLUMN] + available_categories
        color_col = c3.selectbox("Color by group", color_choices, format_func=lambda x: x if x == NO_COLUMN else pretty(x), key="scatter_color")
        fig = px.scatter(filtered, x=x_col, y=y_col, color=None if color_col == NO_COLUMN else color_col, hover_data=available_categories[:3], trendline="ols" if len(filtered) >= 3 else None, title=f"{pretty(y_col)} vs {pretty(x_col)}", color_discrete_sequence=COLORS, opacity=0.75)
        show_chart(fig, "scatter_chart")
        corr = filtered[[x_col, y_col]].corr().iloc[0, 1]
        if pd.notna(corr):
            st.caption(f"Pearson correlation between {pretty(x_col)} and {pretty(y_col)}: **{corr:.3f}**")
    else:
        st.info("Scatter plot needs at least two numeric columns.")
    st.markdown("---")

# --------------------------- 5. Radar chart ---------------------------

if "Radar Chart" in selected_visuals:
    st.subheader("🕸️ Group Comparison — Radar Chart")
    if available_spending and available_categories:
        c1, c2 = st.columns(2)
        group_col = c1.selectbox("Group students by", available_categories, format_func=pretty, key="radar_group")
        measures = c2.multiselect("Spending categories", available_spending, default=available_spending[:6], format_func=pretty, key="radar_measures")
        if measures:
            radar_data = filtered.groupby(group_col, observed=True)[measures].mean()
            fig = go.Figure()
            for group_name, row in radar_data.iterrows():
                labels = [pretty(c) for c in measures]
                values = row.fillna(0).tolist()
                fig.add_trace(go.Scatterpolar(r=values + values[:1], theta=labels + labels[:1], fill="toself", name=str(group_name)))
            fig.update_layout(polar=dict(radialaxis=dict(visible=True)), title=f"Average spending profile by {pretty(group_col)}")
            show_chart(fig, "radar_chart")
        else:
            st.info("Select at least one spending category.")
    else:
        st.info("Radar chart needs spending and category columns.")
    st.markdown("---")

# --------------------------- 6. Histogram ---------------------------

if "Histogram" in selected_visuals:
    st.subheader("📶 Spending Distribution — Histogram")
    if available_numeric:
        chosen = st.selectbox("Choose numeric variable", available_numeric, format_func=pretty, key="hist_variable")
        bins = st.slider("Number of bins", 5, 60, 20, key="hist_bins")
        fig = px.histogram(filtered, x=chosen, nbins=bins, marginal="rug", title=f"Distribution of {pretty(chosen)}", color_discrete_sequence=COLORS)
        show_chart(fig, "histogram")
    else:
        st.info("No numeric columns are available.")
    st.markdown("---")

# --------------------------- 7. Box plot ---------------------------

if "Box Plot" in selected_visuals:
    st.subheader("📦 Spending Variation — Box Plot")
    if available_numeric:
        c1, c2 = st.columns(2)
        measure = c1.selectbox("Numeric measure", available_numeric, format_func=pretty, key="box_measure")
        group_choices = [NO_COLUMN] + available_categories
        group = c2.selectbox("Group by (optional)", group_choices, format_func=lambda x: x if x == NO_COLUMN else pretty(x), key="box_group")
        fig = px.box(filtered, x=None if group == NO_COLUMN else group, y=measure, points="outliers", color=None if group == NO_COLUMN else group, title=f"Distribution of {pretty(measure)}", color_discrete_sequence=COLORS)
        show_chart(fig, "box_plot")
    else:
        st.info("No numeric columns are available.")
    st.markdown("---")

# --------------------------- 8. Violin plot ---------------------------

if "Violin Plot" in selected_visuals:
    st.subheader("🎻 Spending Density — Violin Plot")
    if available_numeric:
        c1, c2 = st.columns(2)
        measure = c1.selectbox("Numeric measure", available_numeric, format_func=pretty, key="violin_measure")
        group_choices = [NO_COLUMN] + available_categories
        group = c2.selectbox("Group by (optional)", group_choices, format_func=lambda x: x if x == NO_COLUMN else pretty(x), key="violin_group")
        fig = px.violin(filtered, x=None if group == NO_COLUMN else group, y=measure, color=None if group == NO_COLUMN else group, box=True, points="outliers", title=f"Distribution density of {pretty(measure)}", color_discrete_sequence=COLORS)
        show_chart(fig, "violin_plot")
    else:
        st.info("No numeric columns are available.")
    st.markdown("---")

# --------------------------- 9. Area chart ---------------------------

if "Area Chart" in selected_visuals:
    st.subheader("🏔️ Spending Composition — Area Chart")
    if available_spending and available_categories:
        c1, c2 = st.columns(2)
        group = c1.selectbox("X-axis group", available_categories, format_func=pretty, key="area_group")
        measures = c2.multiselect("Spending categories", available_spending, default=available_spending[:5], format_func=pretty, key="area_measures")
        if measures:
            area_data = filtered.groupby(group, observed=True)[measures].mean().reset_index()
            long = area_data.melt(id_vars=group, var_name="Category", value_name="Average spending")
            long[group] = long[group].astype(str)
            fig = px.area(long, x=group, y="Average spending", color="Category", title=f"Average spending composition by {pretty(group)}", color_discrete_sequence=COLORS)
            show_chart(fig, "area_chart")
        else:
            st.info("Select at least one spending category.")
    else:
        st.info("Area chart needs spending and category columns.")
    st.markdown("---")

# --------------------------- 10. Treemap ---------------------------

if "Treemap" in selected_visuals:
    st.subheader("🌳 Spending Composition — Treemap")
    if available_spending:
        tree_data = filtered[available_spending].sum().clip(lower=0).reset_index()
        tree_data.columns = ["Category", "Spending"]
        tree_data = tree_data[tree_data["Spending"] > 0]
        if not tree_data.empty:
            tree_data["Category"] = tree_data["Category"].map(pretty)
            fig = px.treemap(tree_data, path=["Category"], values="Spending", title="Total spending by category", color="Spending", color_continuous_scale="Blues")
            show_chart(fig, "treemap")
        else:
            st.info("No positive spending values are available.")
    else:
        st.info("No spending columns are selected.")
    st.markdown("---")

# --------------------------- 11. Correlation heatmap ---------------------------

if "Correlation Heatmap" in selected_visuals:
    st.subheader("🔥 Variable Relationships — Correlation Heatmap")
    if len(available_numeric) >= 2:
        corr_data = filtered[available_numeric].corr(numeric_only=True)
        fig = px.imshow(corr_data, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r", zmin=-1, zmax=1, title="Correlation matrix of numeric variables")
        show_chart(fig, "correlation_heatmap", height=560)
    else:
        st.info("Heatmap needs at least two numeric columns.")
    st.markdown("---")

# --------------------------- Data preview and export ---------------------------

st.subheader("📋 Filtered Survey Data")
st.caption("Preview the records that match your current filters.")

st.dataframe(filtered, use_container_width=True, height=350)

csv_data = filtered.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    "⬇️ Download filtered data (CSV)",
    data=csv_data,
    file_name="filtered_student_spending_data.csv",
    mime="text/csv",
)

st.success("Dashboard loaded. Use the sidebar to change filters and choose visualizations.")
