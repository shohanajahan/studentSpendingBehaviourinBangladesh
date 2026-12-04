import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title='Bangladesh University Student Spending',
    page_icon='📊',
    layout='wide',
    initial_sidebar_state='expanded',
)

# ---------------------------------------------------------------- Design tokens
INK = '#14212B'        # text, headings, banner
MUTED = '#5F7080'      # secondary text
PAPER = '#F4F7F6'      # page background
LINE = '#DCE5E2'       # borders and dividers
GRID = '#E8EEEC'       # chart gridlines

GREEN = '#0A7A5A'      # primary accent
RIVER = '#2F6F9F'      # income
GOLD = '#E0A030'       # spending
RED = '#D64550'        # warnings / negative savings
PLUM = '#7A5C9E'
TEAL = '#2A9D8F'
LIME = '#8FB339'
SLATE = '#6B7C8A'
RUST = '#B5651D'

INCOME_COLOR, SPEND_COLOR = RIVER, GOLD
PALETTE = [GREEN, RIVER, GOLD, RED, PLUM, TEAL, LIME, SLATE, RUST]
FONT = "'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif"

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
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

.stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp button, .stApp input,
.stApp textarea {{ font-family: {FONT}; }}
.stApp {{ background: {PAPER}; color: {INK}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container {{ padding-top: 2.4rem; padding-bottom: 3rem; max-width: 1500px; }}

/* Sidebar */
section[data-testid="stSidebar"] {{ background: #FFFFFF; border-right: 1px solid {LINE}; }}
section[data-testid="stSidebar"] .block-container {{ padding-top: 1.6rem; }}
.side-title {{ color: {INK}; font-weight: 700; font-size: 1.05rem; margin-bottom: 2px; }}
.side-sub {{ color: {MUTED}; font-size: .8rem; margin-bottom: 10px; }}

/* Banner */
.banner {{ background: {INK}; border-radius: 10px; padding: 22px 28px; margin-bottom: 18px;
    border-left: 6px solid {GREEN};
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 14px; }}
.banner h1 {{ color: #FFFFFF; font-size: 1.55rem; font-weight: 700; letter-spacing: -.01em; margin: 0; padding: 0; }}
.banner p {{ color: #AFC0CC; margin: 6px 0 0; font-size: .92rem; }}
.badge {{ color: #E7EEF2; background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.22);
    border-radius: 6px; padding: 7px 14px; font-size: .8rem; font-weight: 500; }}

/* KPI strip: one panel, divided cells */
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); background: #FFFFFF;
    border: 1px solid {LINE}; border-radius: 10px; overflow: hidden; }}
.kpi {{ padding: 16px 20px; border-right: 1px solid {LINE}; border-top: 3px solid var(--accent); }}
.kpi:last-child {{ border-right: none; }}
.kpi .title {{ color: {MUTED}; font-size: .78rem; font-weight: 600; }}
.kpi .value {{ color: {INK}; font-size: 1.6rem; font-weight: 700; margin-top: 6px; letter-spacing: -.02em;
    font-variant-numeric: tabular-nums; line-height: 1.15; }}
.kpi .unit {{ color: {MUTED}; font-size: .72rem; font-weight: 500; margin-left: 5px; letter-spacing: 0; }}
.kpi .note {{ color: {MUTED}; font-size: .74rem; margin-top: 6px; }}

/* Insight line */
.insight {{ background: #FFFFFF; border: 1px solid {LINE}; border-left: 4px solid {GREEN}; border-radius: 8px;
    padding: 11px 16px; margin: 14px 0 6px; font-size: .9rem; color: {INK}; line-height: 1.55; }}
.insight b {{ font-weight: 700; }}

/* Chart cards */
div[class*="st-key-card"] {{ background: #FFFFFF; border: 1px solid {LINE}; border-radius: 10px;
    padding: 18px 20px 12px; box-shadow: 0 1px 2px rgba(20,33,43,.04); }}
.ctitle {{ color: {INK}; font-size: 1.02rem; font-weight: 700; margin: 0; letter-spacing: -.005em; }}
.csub {{ color: {MUTED}; font-size: .82rem; margin: 3px 0 10px; }}

/* Tabs */
div[data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid {LINE}; }}
button[data-baseweb="tab"] {{ padding: 10px 16px; }}
button[data-baseweb="tab"] p {{ font-weight: 600; font-size: .92rem; }}
div[data-baseweb="tab-highlight"] {{ background-color: {GREEN}; height: 3px; }}

/* Controls */
div[data-baseweb="select"] > div {{ border-radius: 6px; }}
.stButton > button, .stDownloadButton > button {{ border-radius: 6px; font-weight: 600; border: 1px solid {LINE}; }}
.stButton > button:hover, .stDownloadButton > button:hover {{ border-color: {GREEN}; color: {GREEN}; }}
</style>
""", unsafe_allow_html=True)


def card_head(title, subtitle=''):
    sub = f'<div class="csub">{subtitle}</div>' if subtitle else '<div style="height:8px"></div>'
    st.markdown(f'<div class="ctitle">{title}</div>{sub}', unsafe_allow_html=True)


def kpi_html(title, value, accent, unit='', note=''):
    unit_html = f'<span class="unit">{unit}</span>' if unit else ''
    note_html = f'<div class="note">{note}</div>' if note else ''
    return (f'<div class="kpi" style="--accent:{accent}"><div class="title">{title}</div>'
            f'<div class="value">{value}{unit_html}</div>{note_html}</div>')


def show(fig, height=430):
    has_title = bool(fig.layout.title.text)
    fig.update_layout(
        template='plotly_white', height=height, paper_bgcolor='#FFFFFF', plot_bgcolor='#FFFFFF',
        colorway=PALETTE,
        font=dict(family=FONT, color=INK, size=12),
        title=dict(font=dict(size=14, color=INK), x=0, xanchor='left', y=0.97, yanchor='top'),
        margin=dict(l=10, r=10, t=84 if has_title else 36, b=10),
        legend=dict(orientation='h', yanchor='bottom', y=1.01, xanchor='left', x=0,
                    title_text='', font=dict(size=11)),
        hoverlabel=dict(bgcolor=INK, font_color='#FFFFFF', font_family=FONT, bordercolor=INK))
    fig.update_xaxes(showgrid=False, linecolor='#C9D3D0', ticks='outside', tickcolor='#C9D3D0')
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor='rgba(0,0,0,0)')
    st.plotly_chart(fig, use_container_width=True, theme=None)


# ---------------------------------------------------------------- Sidebar filters
RANGES = {'monthly_income': 'Monthly Income (BDT)', 'monthly_spending': 'Monthly Spending (BDT)'}
BOUNDS = {c: (int(df[c].min() // 1), int(-(-df[c].max() // 1))) for c in RANGES}


def reset_filters():
    for col in FILTERS:
        st.session_state[f'f_{col}'] = []
    for col in RANGES:
        st.session_state[f'r_{col}'] = BOUNDS[col]


st.sidebar.markdown('<div class="side-title">Filters</div>'
                    '<div class="side-sub">Leave a filter empty to include everyone.</div>',
                    unsafe_allow_html=True)
st.sidebar.button('Reset filters', on_click=reset_filters, use_container_width=True)

PILL_FILTERS = ['university_type', 'year_of_study', 'gender']
selections = {}
for col in PILL_FILTERS:
    options = sort_options(col, df[col].dropna().unique())
    selections[col] = st.sidebar.pills(FILTERS[col], options, selection_mode='multi', key=f'f_{col}')

with st.sidebar.expander('More filters'):
    for col, label in FILTERS.items():
        if col not in PILL_FILTERS:
            options = sort_options(col, df[col].dropna().unique())
            selections[col] = st.multiselect(label, options, key=f'f_{col}', placeholder='All')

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
latest = pd.to_datetime(df['timestamp'], errors='coerce', format='mixed').max()
badge = f'<span class="badge">Latest response: {latest:%d %b %Y}</span>' if pd.notna(latest) else ''
st.markdown(
    '<div class="banner"><div><h1>Bangladesh University Student Spending</h1>'
    '<p>How students earn, spend and save, and how it varies by living arrangement, year and university.</p></div>'
    f'{badge}</div>', unsafe_allow_html=True)

has_data = not filtered_df.empty

if has_data:
    avg_income = filtered_df['monthly_income'].mean()
    avg_spending = filtered_df['monthly_spending'].mean()
    med_income = filtered_df['monthly_income'].median()
    med_spending = filtered_df['monthly_spending'].median()
    savings = avg_income - avg_spending
    ratio = (avg_spending / avg_income * 100) if avg_income else None
    overspend = (filtered_df['monthly_spending'] > filtered_df['monthly_income']).mean() * 100
    total_income = filtered_df['monthly_income'].sum()
    total_text = f'{total_income / 1e6:.2f}M' if total_income >= 1e6 else f'{total_income / 1e3:,.0f}K'
    cat_means = filtered_df[spend_cols].mean()
    top_category = SPEND_MAP[cat_means.idxmax()]
    top_share = cat_means.max() / cat_means.sum() * 100 if cat_means.sum() else 0
    share_of_all = len(filtered_df) / len(df) * 100

    cells = [
        kpi_html('Respondents', f'{len(filtered_df):,}', GREEN, '', f'{share_of_all:.0f}% of {len(df):,} total'),
        kpi_html('Total monthly income', total_text, RIVER, 'BDT', 'Sum across respondents'),
        kpi_html('Average income', f'{avg_income:,.0f}', RIVER, 'BDT', f'Median {med_income:,.0f}'),
        kpi_html('Average spending', f'{avg_spending:,.0f}', GOLD, 'BDT', f'Median {med_spending:,.0f}'),
        kpi_html('Average savings', f'{savings:,.0f}', GREEN if savings >= 0 else RED, 'BDT',
                 f'{overspend:.0f}% spend more than they earn'),
        kpi_html('Spending / income', f'{ratio:.1f}%' if ratio is not None else 'N/A', PLUM, '',
                 'Share of income spent'),
    ]
else:
    cells = [kpi_html('Respondents', '0', GREEN), kpi_html('Total monthly income', 'N/A', RIVER),
             kpi_html('Average income', 'N/A', RIVER), kpi_html('Average spending', 'N/A', GOLD),
             kpi_html('Average savings', 'N/A', GREEN), kpi_html('Spending / income', 'N/A', PLUM)]

st.markdown(f'<div class="kpis">{"".join(cells)}</div>', unsafe_allow_html=True)

if not has_data:
    st.warning('No students match these filters. Widen your selection or select Reset filters.')
    st.stop()

st.markdown(
    f'<div class="insight">The largest expense is <b>{top_category}</b>, about <b>{top_share:.0f}%</b> of '
    f'itemised spending. The typical student earns <b>{med_income:,.0f} BDT</b> and spends '
    f'<b>{med_spending:,.0f} BDT</b> a month.</div>', unsafe_allow_html=True)
st.write('')

# ---------------------------------------------------------------- Tabs
tab_over, tab_exp, tab_dist, tab_heat, tab_ana, tab_data = st.tabs(
    ['Overview', 'Expenses', 'Distributions', 'Correlation & heatmaps', 'Analytics', 'Data'])

with tab_over:
    p1, p2, p3 = st.columns(3)
    with p1, st.container(key='card_sun'):
        card_head('Student distribution', 'University type, then living arrangement. Click a slice to drill down.')
        fig = px.sunburst(filtered_df, path=['university_type', 'living_arrangement'],
                          color='university_type', color_discrete_sequence=[GREEN, RIVER, GOLD])
        fig.update_traces(
            hovertemplate='<b>%{label}</b><br>%{value} students<br>%{percentParent:.1%} of parent<extra></extra>')
        show(fig, 360)
    with p2, st.container(key='card_year'):
        card_head('Income vs. spending by year', 'Average monthly amount in BDT')
        yearly = filtered_df.groupby('year_of_study')[['monthly_income', 'monthly_spending']].mean()
        yearly = yearly.reindex(sort_options('year_of_study', yearly.index))
        fig = go.Figure()
        for col, color in [('monthly_income', INCOME_COLOR), ('monthly_spending', SPEND_COLOR)]:
            fig.add_bar(x=list(yearly.index), y=yearly[col], name=NUMERIC_LABELS[col], marker_color=color,
                        hovertemplate='%{x}<br>%{y:,.0f} BDT<extra></extra>')
        fig.update_layout(barmode='group', bargap=0.3, yaxis_title='Amount (BDT)')
        show(fig, 360)
    with p3, st.container(key='card_rings'):
        card_head('Living arrangement share', 'Four most common arrangements, % of students')
        top4 = filtered_df['living_arrangement'].value_counts().head(4)
        fig = go.Figure()
        spots = [(0, .58), (.54, .58), (0, .08), (.54, .08)]
        for (name, n), (x, y), color in zip(top4.items(), spots, [GREEN, RIVER, GOLD, PLUM]):
            share = n / len(filtered_df) * 100
            fig.add_pie(values=[share, 100 - share], hole=0.78, sort=False, direction='clockwise',
                        marker_colors=[color, GRID], textinfo='none',
                        domain=dict(x=[x, x + .46], y=[y, y + .40]),
                        hovertext=[f'{name}: {n} students', 'Others'], hoverinfo='text')
            fig.add_annotation(x=x + .23, y=y + .20, text=f'<b>{share:.0f}%</b>', showarrow=False,
                               xref='paper', yref='paper', xanchor='center', yanchor='middle', font_size=18)
            short = {'Living with family/parents': 'With family', 'Shared Mess / Sublet / Hostel': 'Mess / Hostel',
                     'University Hall / Dormitory': 'Hall / Dorm', 'Alone / Private Apartment': 'Private flat'}.get(name, name)
            fig.add_annotation(x=x + .23, y=y - .05, text=short, showarrow=False, xref='paper', yref='paper',
                               xanchor='center', yanchor='middle', font_size=11, font_color=MUTED)
        fig.update_layout(showlegend=False)
        show(fig, 360)

    with st.container(key='card_donut'):
        card_head('Breakdown', 'Share of students in each group')
        donut_label = st.selectbox('Break down students by', list(DIMENSIONS), key='donut_dim')
        counts = filtered_df[DIMENSIONS[donut_label]].value_counts().reset_index()
        counts.columns = [donut_label, 'Students']
        fig = px.pie(counts, names=donut_label, values='Students', hole=0.58,
                     color_discrete_sequence=PALETTE, title=f'Students by {donut_label}')
        fig.update_traces(textinfo='percent', textposition='inside',
                          marker=dict(line=dict(color='#FFFFFF', width=2)),
                          hovertemplate='<b>%{label}</b><br>%{value} students (%{percent})<extra></extra>')
        fig.update_layout(legend=dict(orientation='v', yanchor='middle', y=0.5, xanchor='left', x=1.02))
        show(fig, 400)

    with st.container(key='card_group'):
        card_head('Average income vs. spending by group', 'Compare how the two measures differ across groups')
        group_label = st.selectbox('Group by', list(DIMENSIONS), index=1, key='group_dim')
        group_col = DIMENSIONS[group_label]
        grouped = filtered_df.groupby(group_col)[['monthly_income', 'monthly_spending']].mean()
        grouped = grouped.reindex(sort_options(group_col, grouped.index))
        grouped = grouped.rename(columns=NUMERIC_LABELS).reset_index().melt(
            id_vars=group_col, var_name='Measure', value_name='BDT')
        sizes = filtered_df[group_col].value_counts()
        grouped['Students'] = grouped[group_col].map(sizes)
        fig = px.bar(grouped, x=group_col, y='BDT', color='Measure', barmode='group',
                     color_discrete_map={'Monthly Income': INCOME_COLOR, 'Monthly Spending': SPEND_COLOR},
                     text_auto=',.0f', hover_data={'BDT': ':,.0f', 'Students': True},
                     labels={group_col: group_label, 'BDT': 'Amount (BDT)'})
        fig.update_traces(textposition='outside', cliponaxis=False)
        fig.update_layout(bargap=0.3)
        show(fig)

with tab_exp:
    with st.container(key='card_category'):
        card_head('Category-wise expenses', 'Where the average student spends money each month')
        view = st.radio('Chart type', ['Bar', 'Donut', 'Treemap'], horizontal=True)
        mean_spends = filtered_df[spend_cols].mean().rename(SPEND_MAP).reset_index()
        mean_spends.columns = ['Expense Category', 'Average Spend (BDT)']
        mean_spends = mean_spends.sort_values(by='Average Spend (BDT)', ascending=False)
        common = dict(color='Expense Category', color_discrete_map=CATEGORY_COLORS,
                      title='Average spending by category (BDT)')
        if view == 'Bar':
            fig = px.bar(mean_spends, x='Expense Category', y='Average Spend (BDT)',
                         text_auto=',.0f', hover_data={'Average Spend (BDT)': ':,.1f'}, **common)
            fig.update_traces(textposition='outside', cliponaxis=False)
            fig.update_layout(showlegend=False, bargap=0.3)
        elif view == 'Donut':
            fig = px.pie(mean_spends, names='Expense Category', values='Average Spend (BDT)', hole=0.58, **common)
            fig.update_traces(marker=dict(line=dict(color='#FFFFFF', width=2)),
                              hovertemplate='<b>%{label}</b><br>%{value:,.1f} BDT (%{percent})<extra></extra>')
            fig.update_layout(legend=dict(orientation='v', yanchor='middle', y=0.5, xanchor='left', x=1.02))
        else:
            fig = px.treemap(mean_spends, path=['Expense Category'], values='Average Spend (BDT)', **common)
            fig.update_traces(texttemplate='%{label}<br>%{value:,.0f} BDT',
                              hovertemplate='<b>%{label}</b><br>%{value:,.1f} BDT<extra></extra>',
                              marker=dict(line=dict(color='#FFFFFF', width=2)))
        show(fig, 460)

    with st.container(key='card_stack'):
        card_head('Expense mix by group', 'See how the spending pattern changes between groups')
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
        fig = px.bar(mix, x=stack_col, y=value_name, color='Expense Category',
                     barmode='group' if mode == 'Grouped' else 'relative',
                     color_discrete_map=CATEGORY_COLORS, labels={stack_col: stack_label},
                     hover_data={value_name: ':,.1f'})
        fig.update_layout(bargap=0.3)
        show(fig, 500)

with tab_dist:
    with st.container(key='card_box'):
        card_head('Income and spending distribution', 'Range and median across respondents')
        long_df = filtered_df.melt(value_vars=['monthly_income', 'monthly_spending'],
                                   var_name='Category', value_name='BDT')
        long_df['Category'] = long_df['Category'].map(NUMERIC_LABELS)
        fig = px.box(long_df, x='Category', y='BDT', color='Category',
                     color_discrete_map={'Monthly Income': INCOME_COLOR, 'Monthly Spending': SPEND_COLOR},
                     labels={'BDT': 'Amount (BDT)'})
        fig.update_layout(showlegend=False)
        show(fig)

    with st.container(key='card_dist'):
        card_head('Box and violin explorer', 'Pick a measure and a group to compare')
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
        fig.update_traces(marker=dict(opacity=0.55, size=4))
        fig.update_layout(showlegend=False)
        show(fig, 500)

    with st.container(key='card_scatter'):
        card_head('Income vs. spending', 'Bubble size shows how many students share the same values')
        color_label = st.selectbox('Colour by', list(DIMENSIONS), key='scatter_dim')
        color_col = DIMENSIONS[color_label]
        # Many students share the same values, so bubble size shows how many overlap
        bubbles = filtered_df.groupby(['monthly_income', 'monthly_spending', color_col]).size().reset_index(name='Students')
        fig = px.scatter(bubbles, x='monthly_income', y='monthly_spending', size='Students', color=color_col,
                         color_discrete_sequence=PALETTE, size_max=28, opacity=0.75,
                         labels={**NUMERIC_LABELS, color_col: color_label})
        fig.update_traces(marker=dict(line=dict(color='#FFFFFF', width=1)))
        show(fig, 500)

with tab_heat:
    with st.container(key='card_corr'):
        card_head('Correlation matrix', 'How strongly each pair of numeric variables moves together')
        c1, c2 = st.columns(2)
        method = c1.radio('Method', ['pearson', 'spearman'], horizontal=True, format_func=str.title)
        scale = c2.selectbox('Colour scale', ['RdBu_r', 'RdYlBu_r', 'Spectral_r', 'Turbo'])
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
            st.caption(f'Based on {len(numeric)} respondents. +1 means the values rise together, 0 means no '
                       'linear or rank link, and -1 means they move in opposite directions. '
                       'Correlation does not show cause.')

    with st.container(key='card_cross'):
        card_head('Cross-tab heatmap', 'Average values for every combination of two groups')
        c1, c2, c3 = st.columns(3)
        row_label = c1.selectbox('Rows', list(DIMENSIONS), key='heat_row')
        col_choices = ['Expense Category'] + [d for d in DIMENSIONS if d != row_label]
        col_label = c2.selectbox('Columns', col_choices, key='heat_col')
        heat_scale = c3.selectbox('Colour scale', ['Viridis', 'Plasma', 'Turbo'], key='heat_scale')
        row_col = DIMENSIONS[row_label]
        if col_label == 'Expense Category':
            table = filtered_df.groupby(row_col)[spend_cols].mean().rename(columns=SPEND_MAP)
            title = f'Average spend (BDT): {row_label} vs. expense category'
        else:
            col_col = DIMENSIONS[col_label]
            value = st.selectbox('Value to average', list(NUMERIC_LABELS), index=1,
                                 format_func=NUMERIC_LABELS.get, key='heat_value')
            table = filtered_df.pivot_table(index=row_col, columns=col_col, values=value, aggfunc='mean')
            table = table[sort_options(col_col, table.columns)]
            title = f'Average {NUMERIC_LABELS[value].lower()} (BDT): {row_label} vs. {col_label}'
        table = table.reindex(sort_options(row_col, table.index))
        sizes = filtered_df[row_col].value_counts()
        table.index = [f'{name} (n={sizes[name]})' for name in table.index]
        fig = px.imshow(table, text_auto=',.0f', color_continuous_scale=heat_scale, aspect='auto', title=title,
                        labels=dict(x=col_label, y=row_label, color='BDT'))
        fig.update_traces(xgap=2, ygap=2)
        show(fig, max(420, 34 * len(table) + 180))
        st.caption('Blank cells mean no respondents in that combination. Treat small groups (low n) with caution.')

with tab_ana:
    # ---- 1. Group scorecard
    with st.container(key='card_score'):
        card_head('Group scorecard', 'Key statistics for each group. Small groups (low n) can mislead.')
        c1, c2 = st.columns(2)
        sc_label = c1.selectbox('Group by', list(DIMENSIONS), key='sc_dim')
        sort_by = c2.selectbox('Sort by', ['Students', 'Avg income', 'Avg spending', 'Avg savings',
                                           'Spending / income (%)', 'Overspending (%)'], key='sc_sort')
        sc_col = DIMENSIONS[sc_label]
        d = filtered_df.assign(_sav=filtered_df['monthly_income'] - filtered_df['monthly_spending'],
                               _over=filtered_df['monthly_spending'] > filtered_df['monthly_income'])
        score = d.groupby(sc_col).agg(**{
            'Students': ('monthly_income', 'size'),
            'Avg income': ('monthly_income', 'mean'), 'Median income': ('monthly_income', 'median'),
            'Avg spending': ('monthly_spending', 'mean'), 'Median spending': ('monthly_spending', 'median'),
            'Avg savings': ('_sav', 'mean'), 'Overspending (%)': ('_over', 'mean')})
        score['Overspending (%)'] *= 100
        score['Spending / income (%)'] = (score['Avg spending'] / score['Avg income'] * 100).replace(
            [np.inf, -np.inf], np.nan)
        score = score.sort_values(sort_by, ascending=False).round(1)
        score.index.name = sc_label
        st.dataframe(score, use_container_width=True, column_config={
            'Overspending (%)': st.column_config.ProgressColumn(format='%.0f%%', min_value=0, max_value=100),
            'Avg income': st.column_config.NumberColumn(format='%,.0f'),
            'Median income': st.column_config.NumberColumn(format='%,.0f'),
            'Avg spending': st.column_config.NumberColumn(format='%,.0f'),
            'Median spending': st.column_config.NumberColumn(format='%,.0f'),
            'Avg savings': st.column_config.NumberColumn(format='%,.0f')})
        st.download_button('Download scorecard (CSV)', score.to_csv().encode('utf-8-sig'),
                           'group_scorecard.csv', 'text/csv')

    # ---- 2. Savings behaviour
    with st.container(key='card_savings'):
        card_head('Savings behaviour', 'Savings rate = (income - spending) / income. Capped at ±100% for readability.')
        rate_df = filtered_df[filtered_df['monthly_income'] > 0].copy()
        if rate_df.empty:
            st.info('No respondents with a positive income in the current selection.')
        else:
            rate_df['Savings rate (%)'] = ((rate_df['monthly_income'] - rate_df['monthly_spending'])
                                           / rate_df['monthly_income'] * 100).clip(-100, 100)
            bands = pd.cut(rate_df['Savings rate (%)'], [-np.inf, 0, 20, np.inf], right=False,
                           labels=['Overspending', 'Saving under 20%', 'Saving 20% or more'])
            share = bands.value_counts(normalize=True).reindex(bands.cat.categories).fillna(0) * 100
            m1, m2, m3, m4 = st.columns(4)
            m1.metric('Overspending', f'{share.iloc[0]:.0f}%')
            m2.metric('Saving under 20%', f'{share.iloc[1]:.0f}%')
            m3.metric('Saving 20% or more', f'{share.iloc[2]:.0f}%')
            m4.metric('Median savings rate', f'{rate_df["Savings rate (%)"].median():.0f}%')
            fig = px.histogram(rate_df, x='Savings rate (%)', nbins=30, color_discrete_sequence=[GREEN],
                               title='How savings rates are spread across students')
            fig.add_vline(x=0, line_dash='dash', line_color=RED)
            fig.update_layout(yaxis_title='Students', bargap=0.05)
            show(fig, 380)

    # ---- 3. Income bands
    with st.container(key='card_bands'):
        card_head('Income bands', 'Students split into four equal-sized groups by monthly income')
        if len(filtered_df) < 8:
            st.info('At least 8 respondents are needed to build income bands.')
        else:
            q = filtered_df.copy()
            q['Income band'] = pd.qcut(q['monthly_income'].rank(method='first'), 4,
                                       labels=['Q1 (lowest)', 'Q2', 'Q3', 'Q4 (highest)'])
            qa = q.groupby('Income band', observed=True).agg(
                inc=('monthly_income', 'mean'), sp=('monthly_spending', 'mean')).reset_index()
            qa['Spending / income (%)'] = qa['sp'] / qa['inc'] * 100
            b1, b2 = st.columns(2)
            with b1:
                fig = px.bar(qa, x='Income band', y='Spending / income (%)', text_auto='.0f',
                             color_discrete_sequence=[PLUM], title='Share of income spent')
                fig.update_traces(textposition='outside', cliponaxis=False)
                fig.update_layout(bargap=0.35)
                show(fig, 380)
            with b2:
                mixq = q.groupby('Income band', observed=True)[spend_cols].mean()
                mixq = mixq.div(mixq.sum(axis=1).where(lambda s: s > 0), axis=0) * 100
                mixq = mixq.rename(columns=SPEND_MAP).reset_index().melt(
                    id_vars='Income band', var_name='Expense Category', value_name='Share (%)')
                fig = px.bar(mixq, x='Income band', y='Share (%)', color='Expense Category',
                             color_discrete_map=CATEGORY_COLORS, title='How the spending mix shifts')
                fig.update_layout(bargap=0.35, showlegend=False)
                show(fig, 380)
            st.caption('Lower bands usually spend a larger share of income. Check whether that holds here.')

    # ---- 4. Income-spending relationship
    with st.container(key='card_trend'):
        card_head('Income and spending relationship', 'Fitted line shows how spending changes as income rises')
        xs, ys = filtered_df['monthly_income'], filtered_df['monthly_spending']
        if len(filtered_df) < 3 or xs.nunique() < 2:
            st.info('At least 3 respondents with different incomes are needed to fit a trend.')
        else:
            slope, intercept = np.polyfit(xs, ys, 1)
            r2 = np.corrcoef(xs, ys)[0, 1] ** 2
            t1, t2, t3 = st.columns(3)
            t1.metric('Extra spending per 1,000 BDT income', f'{slope * 1000:,.0f} BDT')
            t2.metric('Fit quality (R²)', f'{r2:.2f}')
            t3.metric('Spending at zero income', f'{intercept:,.0f} BDT')
            grid_x = np.linspace(xs.min(), xs.max(), 50)
            fig = go.Figure()
            fig.add_scatter(x=xs, y=ys, mode='markers', name='Students',
                            marker=dict(color=RIVER, opacity=0.45, size=6),
                            hovertemplate='Income %{x:,.0f}<br>Spending %{y:,.0f}<extra></extra>')
            fig.add_scatter(x=grid_x, y=slope * grid_x + intercept, mode='lines', name='Fitted trend',
                            line=dict(color=GREEN, width=3))
            fig.add_scatter(x=grid_x, y=grid_x, mode='lines', name='Spending = income',
                            line=dict(color=RED, width=2, dash='dash'))
            fig.update_layout(xaxis_title='Monthly income (BDT)', yaxis_title='Monthly spending (BDT)')
            show(fig, 440)
            st.caption('Points above the dashed line spend more than they earn. '
                       'R² near 1 means income explains most of the variation in spending.')

    # ---- 5. Outliers
    with st.container(key='card_outliers'):
        card_head('Outlier finder', 'Flags values far outside the typical range (1.5 × IQR rule)')
        o_metric = st.selectbox('Check variable', list(NUMERIC_LABELS), index=1,
                                format_func=NUMERIC_LABELS.get, key='out_metric')
        s = filtered_df[o_metric]
        q1, q3 = s.quantile(.25), s.quantile(.75)
        iqr = q3 - q1
        low_cut, high_cut = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        flagged = filtered_df[(s < low_cut) | (s > high_cut)].sort_values(o_metric, ascending=False)
        o1, o2, o3 = st.columns(3)
        o1.metric('Outliers found', f'{len(flagged)}', f'{len(flagged) / len(filtered_df) * 100:.1f}% of students',
                  delta_color='off')
        o2.metric('Lower limit', f'{max(low_cut, 0):,.0f} BDT')
        o3.metric('Upper limit', f'{high_cut:,.0f} BDT')
        if flagged.empty:
            st.success('No outliers under this rule.')
        else:
            st.dataframe(flagged, use_container_width=True, hide_index=True, height=260)
            st.caption('Review these rows before drawing conclusions: they may be typing errors or genuine extremes.')

with tab_data:
    with st.container(key='card_data'):
        card_head('Filtered responses', f'{len(filtered_df):,} rows match the current filters')
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)
        st.download_button('Download filtered data (CSV)', filtered_df.to_csv(index=False).encode('utf-8-sig'),
                           'filtered_student_survey.csv', 'text/csv')
