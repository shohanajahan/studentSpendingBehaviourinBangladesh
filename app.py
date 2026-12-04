import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title='University Student Spending Dashboard',
    page_icon='📊',
    layout='wide'
)

# ---------------------------------------------------------------- Constants
NAVY = '#0F294A'
BLUE, GREEN, CORAL = '#2563EB', '#10B981', '#F43F5E'
AMBER, PURPLE, CYAN = '#F59E0B', '#8B5CF6', '#06B6D4'
PALETTE = [BLUE, GREEN, CORAL, AMBER, PURPLE, CYAN, '#EC4899', '#84CC16', '#64748B']

spend_cols = ['spend_housing', 'spend_meals_groceries', 'spend_eating_out', 'spend_transportation',
              'spend_data_subscriptions', 'spend_academic', 'spend_personal_care', 'spend_entertainment']
spend_labels = ['Housing/Rent', 'Meals & Groceries', 'Eating Out/Cafes', 'Transportation',
                'Data/Wi-Fi Subscriptions', 'Academic Expenses', 'Personal Care', 'Entertainment/Gaming']
SPEND_MAP = dict(zip(spend_cols, spend_labels))
CATEGORY_COLORS = dict(zip(spend_labels, PALETTE))

NUMERIC_LABELS = {'monthly_income': 'Monthly Income', 'monthly_spending': 'Monthly Spending', **SPEND_MAP}

DIMENSIONS = {
    'Living Arrangement': 'living_arrangement',
    'Year of Study': 'year_of_study',
    'University Type': 'university_type',
    'Gender': 'gender',
    'Age Group': 'age_group',
    'University': 'university_name',
    'Payment Method': 'primary_payment_method',
    'Expense Tracking': 'track_expenses',
    'End-of-Month Status': 'financial_status_end_month',
    'Highest Spending Category': 'highest_spending_category',
}

# Sidebar multi-select filters: column -> label
FILTERS = {
    'university_type': 'University Type',
    'year_of_study': 'Year of Study',
    'gender': 'Gender',
    'university_name': 'University',
    'living_arrangement': 'Living Arrangement',
    'age_group': 'Age Group',
    'primary_payment_method': 'Payment Method',
    'highest_spending_category': 'Highest Spending Category',
    'track_expenses': 'Expense Tracking',
    'financial_status_end_month': 'End-of-Month Status',
}

YEAR_ORDER = ['1st Year', '2nd Year', '3rd Year', '4th Year', '5th Year', 'Masters']


# ---------------------------------------------------------------- Data
@st.cache_data
def load_data():
    df = pd.read_csv('cleaned_student_survey.csv')
    # Merge duplicate spellings found in the survey answers
    df = df.replace({
        'track_expenses': {'No, Never': 'No, never'},
        'eating_out_frequency': {'2-3 times a weel': '2-3 times a week'},
    })
    missing = [c for c in ['monthly_income', 'monthly_spending', *spend_cols, *FILTERS] if c not in df.columns]
    if missing:
        st.error(f'The CSV is missing these columns: {", ".join(missing)}')
        st.stop()
    return df


df = load_data()


def sort_options(col, values):
    if col == 'year_of_study':
        return sorted(values, key=lambda v: YEAR_ORDER.index(v) if v in YEAR_ORDER else len(YEAR_ORDER))
    return sorted(values, key=str)


# ---------------------------------------------------------------- Styling
st.markdown(f"""
<style>
.stApp {{ background: #F0F4F8; color: #0F172A; }}
.block-container {{ padding-top: 3.5rem; }}
section[data-testid="stSidebar"] {{ background: {NAVY}; }}
section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3, section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] label p,
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
section[data-testid="stSidebar"] [data-testid="stSliderTickBarMin"],
section[data-testid="stSidebar"] [data-testid="stSliderTickBarMax"] {{ color: #FFFFFF; }}
section[data-testid="stSidebar"] button {{
    background: {AMBER}; border: none; font-weight: 700; }}
section[data-testid="stSidebar"] button p {{ color: {NAVY}; }}
section[data-testid="stSidebar"] [data-baseweb="tag"] {{ background: {BLUE}; }}
section[data-testid="stSidebar"] [data-baseweb="tag"] button {{ background: transparent; }}
.banner {{ background: linear-gradient(120deg, {NAVY} 65%, #1E4A80); border-radius: 14px;
    padding: 22px 28px; margin-bottom: 18px; box-shadow: 0 4px 14px rgba(15,41,74,.25); }}
.banner h1 {{ color: #FFFFFF; font-size: 1.8rem; margin: 0; padding: 0; }}
.banner p {{ color: #FFFFFF; opacity: .9; margin: 8px 0 0; }}
.kpi {{ background: #FFFFFF; border-radius: 12px; border-top: 6px solid; padding: 14px 16px;
    box-shadow: 0 2px 8px rgba(15,41,74,.10); min-height: 128px; margin-bottom: 8px; }}
.kpi .icon {{ font-size: 1.5rem; }}
.kpi .title {{ color: #64748B; font-size: .8rem; font-weight: 600; }}
.kpi .value {{ color: {NAVY}; font-size: 1.35rem; font-weight: 800; }}
div[class*="st-key-card"] {{ background: #FFFFFF; border-radius: 12px; padding: 16px;
    box-shadow: 0 2px 8px rgba(15,41,74,.10); }}
button[data-baseweb="tab"] p {{ font-weight: 700; }}
</style>
""", unsafe_allow_html=True)


def kpi_card(column, icon, title, value, color):
    column.markdown(
        f'<div class="kpi" style="border-top-color:{color}"><div class="icon">{icon}</div>'
        f'<div class="title">{title}</div><div class="value">{value}</div></div>',
        unsafe_allow_html=True)


def show(fig, height=430):
    fig.update_layout(
        template='plotly_white', height=height, paper_bgcolor='#FFFFFF', plot_bgcolor='#FFFFFF',
        font=dict(color=NAVY), margin=dict(l=10, r=10, t=60, b=10),
        hoverlabel=dict(bgcolor=NAVY, font_color='#FFFFFF'))
    st.plotly_chart(fig, use_container_width=True, theme=None)


# ---------------------------------------------------------------- Sidebar filters
RANGES = {'monthly_income': 'Monthly Income (BDT)', 'monthly_spending': 'Monthly Spending (BDT)'}
BOUNDS = {c: (int(df[c].min() // 1), int(-(-df[c].max() // 1))) for c in RANGES}


def reset_filters():
    for col in FILTERS:
        st.session_state[f'f_{col}'] = []
    for col in RANGES:
        st.session_state[f'r_{col}'] = BOUNDS[col]


st.sidebar.header('🎛️ Filter Options')
st.sidebar.button('🔄 Reset Filters', on_click=reset_filters, use_container_width=True)
st.sidebar.caption('Leave a box empty to include everything.')

selections = {}
for col, label in FILTERS.items():
    options = sort_options(col, df[col].dropna().unique())
    selections[col] = st.sidebar.multiselect(label, options, key=f'f_{col}', placeholder='All')

ranges = {}
for col, label in RANGES.items():
    low, high = BOUNDS[col]
    if low < high:
        st.session_state.setdefault(f'r_{col}', (low, high))
        ranges[col] = st.sidebar.slider(label, low, high, key=f'r_{col}')

filtered_df = df.copy()
for col, chosen in selections.items():
    if chosen:
        filtered_df = filtered_df[filtered_df[col].isin(chosen)]
for col, (low, high) in ranges.items():
    if (low, high) != BOUNDS[col]:
        filtered_df = filtered_df[filtered_df[col].between(low, high)]

# ---------------------------------------------------------------- Header + KPIs
st.markdown(
    '<div class="banner"><h1>📊 Bangladesh University Student Spending Dashboard</h1>'
    '<p>This interactive dashboard analyzes the spending behavior, monthly income, and living arrangements '
    'of university students in Bangladesh. Use the sidebar filters to dynamically explore the metrics and '
    'visualizations.</p></div>', unsafe_allow_html=True)

avg_income = filtered_df['monthly_income'].mean()
avg_spending = filtered_df['monthly_spending'].mean()
ratio = (avg_spending / avg_income * 100) if (pd.notna(avg_income) and avg_income and pd.notna(avg_spending)) else None
if filtered_df.empty:
    top_category = 'N/A'
else:
    top_category = SPEND_MAP[filtered_df[spend_cols].mean().idxmax()]

k1, k2, k3, k4, k5 = st.columns(5)
kpi_card(k1, '👥', 'Sample Size (Filtered)', f'{len(filtered_df)} of {len(df)}', BLUE)
kpi_card(k2, '💵', 'Avg Monthly Income', f'{avg_income:,.0f} BDT' if pd.notna(avg_income) else 'N/A', GREEN)
kpi_card(k3, '🛒', 'Avg Monthly Spending', f'{avg_spending:,.0f} BDT' if pd.notna(avg_spending) else 'N/A', CORAL)
kpi_card(k4, '⚖️', 'Spending/Income Ratio', f'{ratio:.1f}%' if ratio is not None else 'N/A', AMBER)
kpi_card(k5, '🏆', 'Top Expense Category', top_category, PURPLE)

if filtered_df.empty:
    st.warning('No data available for the selected filters. Widen your selection or press Reset Filters.')
    st.stop()

# ---------------------------------------------------------------- Tabs
tab_over, tab_exp, tab_dist, tab_heat, tab_data = st.tabs(
    ['🏠 Overview', '🧾 Expenses', '📦 Distributions', '🔥 Heatmaps & Correlation', '🗂️ Data'])

with tab_over:
    left, right = st.columns(2)
    with left, st.container(key='card_box'):
        st.subheader('💰 Monthly Income vs. Spending')
        long_df = filtered_df.melt(value_vars=['monthly_income', 'monthly_spending'],
                                   var_name='Category', value_name='BDT')
        long_df['Category'] = long_df['Category'].map(NUMERIC_LABELS)
        show(px.box(long_df, x='Category', y='BDT', color='Category',
                    color_discrete_sequence=[BLUE, CORAL],
                    title='Range and Median of Income and Spending'))
    with right, st.container(key='card_donut'):
        st.subheader('🍩 Breakdown Donut')
        donut_label = st.selectbox('Break down students by', list(DIMENSIONS), key='donut_dim')
        counts = filtered_df[DIMENSIONS[donut_label]].value_counts().reset_index()
        counts.columns = [donut_label, 'Students']
        fig = px.pie(counts, names=donut_label, values='Students', hole=0.55,
                     color_discrete_sequence=PALETTE, title=f'Students by {donut_label}')
        fig.update_traces(textinfo='percent', textposition='inside',
                          hovertemplate='<b>%{label}</b><br>%{value} students (%{percent})<extra></extra>')
        show(fig, 360)

    with st.container(key='card_group'):
        st.subheader('📊 Average Income vs. Spending by Group')
        group_label = st.selectbox('Group by', list(DIMENSIONS), index=1, key='group_dim')
        group_col = DIMENSIONS[group_label]
        grouped = filtered_df.groupby(group_col)[['monthly_income', 'monthly_spending']].mean()
        grouped = grouped.reindex(sort_options(group_col, grouped.index))
        grouped = grouped.rename(columns=NUMERIC_LABELS).reset_index().melt(
            id_vars=group_col, var_name='Measure', value_name='BDT')
        sizes = filtered_df[group_col].value_counts()
        grouped['Students'] = grouped[group_col].map(sizes)
        show(px.bar(grouped, x=group_col, y='BDT', color='Measure', barmode='group',
                    color_discrete_sequence=[BLUE, CORAL], text_auto=',.0f',
                    hover_data={'BDT': ':,.0f', 'Students': True},
                    labels={group_col: group_label}))

with tab_exp:
    with st.container(key='card_category'):
        st.subheader('📊 Category-Wise Expense Analysis')
        view = st.radio('Chart type', ['Bar', 'Donut', 'Treemap'], horizontal=True)
        mean_spends = filtered_df[spend_cols].mean().rename(SPEND_MAP).reset_index()
        mean_spends.columns = ['Expense Category', 'Average Spend (BDT)']
        mean_spends = mean_spends.sort_values(by='Average Spend (BDT)', ascending=False)
        common = dict(color='Expense Category', color_discrete_map=CATEGORY_COLORS,
                      title='Average Spending Across Key Categories (BDT)')
        if view == 'Bar':
            fig = px.bar(mean_spends, x='Expense Category', y='Average Spend (BDT)',
                         text_auto='.1f', hover_data={'Average Spend (BDT)': ':,.1f'}, **common)
            fig.update_layout(showlegend=False)
        elif view == 'Donut':
            fig = px.pie(mean_spends, names='Expense Category', values='Average Spend (BDT)', hole=0.55, **common)
            fig.update_traces(hovertemplate='<b>%{label}</b><br>%{value:,.1f} BDT (%{percent})<extra></extra>')
        else:
            fig = px.treemap(mean_spends, path=['Expense Category'], values='Average Spend (BDT)', **common)
            fig.update_traces(texttemplate='%{label}<br>%{value:,.0f} BDT',
                              hovertemplate='<b>%{label}</b><br>%{value:,.1f} BDT<extra></extra>')
        show(fig, 460)

    with st.container(key='card_stack'):
        st.subheader('🧱 Expense Mix by Group')
        c1, c2 = st.columns(2)
        stack_label = c1.selectbox('Compare groups', list(DIMENSIONS), key='stack_dim')
        mode = c2.radio('Layout', ['Stacked', 'Grouped', '100% Stacked'], horizontal=True)
        stack_col = DIMENSIONS[stack_label]
        mix = filtered_df.groupby(stack_col)[spend_cols].mean()
        mix = mix.reindex(sort_options(stack_col, mix.index))
        if mode == '100% Stacked':
            mix = mix.div(mix.sum(axis=1).where(lambda s: s > 0), axis=0) * 100
        value_name = 'Share (%)' if mode == '100% Stacked' else 'Average Spend (BDT)'
        mix = mix.rename(columns=SPEND_MAP).reset_index().melt(
            id_vars=stack_col, var_name='Expense Category', value_name=value_name)
        show(px.bar(mix, x=stack_col, y=value_name, color='Expense Category',
                    barmode='group' if mode == 'Grouped' else 'relative',
                    color_discrete_map=CATEGORY_COLORS, labels={stack_col: stack_label},
                    hover_data={value_name: ':,.1f'}), 500)

with tab_dist:
    with st.container(key='card_dist'):
        st.subheader('📦 Box / Violin Explorer')
        c1, c2, c3 = st.columns(3)
        metric = c1.selectbox('Numeric variable', list(NUMERIC_LABELS), index=1,
                              format_func=NUMERIC_LABELS.get)
        split_label = c2.selectbox('Split by', list(DIMENSIONS), key='dist_dim')
        kind = c3.radio('Plot type', ['Box', 'Violin'], horizontal=True)
        split_col = DIMENSIONS[split_label]
        args = dict(x=split_col, y=metric, color=split_col, color_discrete_sequence=PALETTE,
                    labels={split_col: split_label, metric: NUMERIC_LABELS[metric] + ' (BDT)'},
                    category_orders={split_col: sort_options(split_col, filtered_df[split_col].dropna().unique())},
                    hover_data=['university_name', 'year_of_study', 'gender'])
        if kind == 'Box':
            fig = px.box(filtered_df, points='all', **args)
        else:
            fig = px.violin(filtered_df, box=True, points='all', **args)
        fig.update_layout(showlegend=False)
        show(fig, 500)

    with st.container(key='card_scatter'):
        st.subheader('🎯 Income vs. Spending (Bubble View)')
        color_label = st.selectbox('Colour by', list(DIMENSIONS), key='scatter_dim')
        color_col = DIMENSIONS[color_label]
        # Many students share the same values, so bubble size shows how many overlap
        bubbles = filtered_df.groupby(['monthly_income', 'monthly_spending', color_col]).size().reset_index(name='Students')
        show(px.scatter(bubbles, x='monthly_income', y='monthly_spending', size='Students', color=color_col,
                        color_discrete_sequence=PALETTE, size_max=28, opacity=0.75,
                        labels={**NUMERIC_LABELS, color_col: color_label}), 500)

with tab_heat:
    with st.container(key='card_corr'):
        st.subheader('🔗 Correlation Matrix Heatmap')
        c1, c2 = st.columns(2)
        method = c1.radio('Method', ['pearson', 'spearman'], horizontal=True, format_func=str.title)
        scale = c2.selectbox('Colour scale', ['RdYlBu_r', 'Spectral_r', 'Turbo'])
        numeric = filtered_df[list(NUMERIC_LABELS)]
        numeric = numeric.loc[:, numeric.nunique() > 1]
        if len(numeric) < 3 or numeric.shape[1] < 2:
            st.info('At least 3 respondents with varying values are needed for a correlation matrix.')
        else:
            corr = numeric.corr(method=method).rename(index=NUMERIC_LABELS, columns=NUMERIC_LABELS)
            fig = px.imshow(corr, text_auto='.2f', color_continuous_scale=scale, zmin=-1, zmax=1, aspect='auto')
            fig.update_traces(hovertemplate='%{y}<br>%{x}<br>r = %{z:.2f}<extra></extra>', xgap=2, ygap=2)
            fig.update_xaxes(tickangle=-40)
            show(fig, 650)
            st.caption(f'Based on {len(numeric)} respondents. +1 = move together, 0 = no linear/rank link, '
                       '-1 = move in opposite directions. Correlation does not show cause.')

    with st.container(key='card_cross'):
        st.subheader('🌡️ Category Cross-Tab Heatmap')
        c1, c2, c3 = st.columns(3)
        row_label = c1.selectbox('Rows', list(DIMENSIONS), key='heat_row')
        col_choices = ['Expense Category'] + [d for d in DIMENSIONS if d != row_label]
        col_label = c2.selectbox('Columns', col_choices, key='heat_col')
        heat_scale = c3.selectbox('Colour scale', ['Viridis', 'Plasma', 'Turbo'], key='heat_scale')
        row_col = DIMENSIONS[row_label]
        if col_label == 'Expense Category':
            table = filtered_df.groupby(row_col)[spend_cols].mean().rename(columns=SPEND_MAP)
            title = f'Average Spend (BDT): {row_label} vs. Expense Category'
        else:
            col_col = DIMENSIONS[col_label]
            value = st.selectbox('Value to average', list(NUMERIC_LABELS), index=1,
                                 format_func=NUMERIC_LABELS.get, key='heat_value')
            table = filtered_df.pivot_table(index=row_col, columns=col_col, values=value, aggfunc='mean')
            table = table[sort_options(col_col, table.columns)]
            title = f'Average {NUMERIC_LABELS[value]} (BDT): {row_label} vs. {col_label}'
        table = table.reindex(sort_options(row_col, table.index))
        sizes = filtered_df[row_col].value_counts()
        table.index = [f'{name} (n={sizes[name]})' for name in table.index]
        fig = px.imshow(table, text_auto=',.0f', color_continuous_scale=heat_scale, aspect='auto', title=title,
                        labels=dict(x=col_label, y=row_label, color='BDT'))
        fig.update_traces(xgap=2, ygap=2)
        show(fig, max(420, 34 * len(table) + 180))
        st.caption('Blank cells mean no respondents in that combination. Treat small groups (low n) with caution.')

with tab_data:
    with st.container(key='card_data'):
        st.subheader('🗂️ Filtered Responses')
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)
        st.download_button('⬇️ Download filtered data (CSV)', filtered_df.to_csv(index=False).encode('utf-8-sig'),
                           'filtered_student_survey.csv', 'text/csv')
