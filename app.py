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

DATA_FILE = 'cleaned_student_survey.csv'
REQUIRED_COLS = ['monthly_income', 'monthly_spending']

ALL_SPEND_COLS = ['spend_housing', 'spend_meals_groceries', 'spend_eating_out', 'spend_transportation',
                  'spend_data_subscriptions', 'spend_academic', 'spend_personal_care', 'spend_entertainment']
ALL_SPEND_LABELS = ['Housing/Rent', 'Meals & Groceries', 'Eating Out/Cafes', 'Transportation',
                    'Data/Wi-Fi Subscriptions', 'Academic Expenses', 'Personal Care', 'Entertainment/Gaming']
ALL_SPEND_MAP = dict(zip(ALL_SPEND_COLS, ALL_SPEND_LABELS))
ALL_CATEGORY_COLORS = dict(zip(ALL_SPEND_LABELS, PALETTE))

# Every dimension / filter the app can use. Only the ones that exist in the CSV are kept (see below).
ALL_DIMENSIONS = {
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
ALL_FILTERS = {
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

SECTIONS = ['Overview', 'Chart Studio', 'Expenses', 'Distributions',
            'Correlation & heatmaps', 'Analytics', 'Data']

CHART_TYPES = {
    'Line graph': 'Track how income, spending or any category changes across years, age groups or over time.',
    'Scatter plot': 'Explore the relationship between any two numeric variables, with optional colour, size and trend line.',
    'Radar chart': 'Compare the spending profile of several groups across all expense categories at a glance.',
}
DATE_FREQ = {'Day': 'D', 'Week': 'W', 'Month': 'M'}


# ---------------------------------------------------------------- Data
@st.cache_data
def load_data():
    try:
        data = pd.read_csv(DATA_FILE)
    except FileNotFoundError:
        return None, f'Could not find `{DATA_FILE}`. Place it in the same folder as app.py.'
    except Exception as exc:  # unreadable / malformed file
        return None, f'Could not read `{DATA_FILE}`: {exc}'

    # Merge duplicate spellings found in the survey answers (only for columns that exist)
    fixes = {'track_expenses': {'No, Never': 'No, never'},
             'eating_out_frequency': {'2-3 times a weel': '2-3 times a week'}}
    fixes = {col: mapping for col, mapping in fixes.items() if col in data.columns}
    if fixes:
        data = data.replace(fixes)

    # Make sure money columns are numeric
    for col in REQUIRED_COLS + ALL_SPEND_COLS:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors='coerce')
    return data, None


df, load_error = load_data()
if load_error:
    st.error(load_error)
    st.stop()

missing_required = [c for c in REQUIRED_COLS if c not in df.columns]
if missing_required:
    st.error(
        'This dashboard requires its two core measures to calculate the existing KPIs and analyses: '
        + ', '.join(missing_required)
        + '. Add these columns to cleaned_student_survey.csv, then reload the app.'
    )
    st.stop()

# Keep only what the CSV actually contains, so a missing column never crashes the app
spend_cols = [c for c in ALL_SPEND_COLS if c in df.columns]
SPEND_MAP = {c: ALL_SPEND_MAP[c] for c in spend_cols}
spend_labels = list(SPEND_MAP.values())
CATEGORY_COLORS = {label: ALL_CATEGORY_COLORS[label] for label in spend_labels}
DIMENSIONS = {label: col for label, col in ALL_DIMENSIONS.items() if col in df.columns}
FILTERS = {col: label for col, label in ALL_FILTERS.items() if col in df.columns}
NUMERIC_LABELS = {'monthly_income': 'Monthly Income', 'monthly_spending': 'Monthly Spending', **SPEND_MAP}
HOVER = [c for c in ['university_name', 'year_of_study', 'gender'] if c in df.columns] or None

# Optional response date
TS_ALL = None
if 'timestamp' in df.columns:
    _ts = pd.to_datetime(df['timestamp'], errors='coerce', format='mixed')
    if _ts.notna().any():
        TS_ALL = _ts
HAS_DATE = TS_ALL is not None

LINE_X = {label: col for label, col in
          {'Year of Study': 'year_of_study', 'Age Group': 'age_group'}.items() if col in df.columns}
if HAS_DATE:
    LINE_X['Response date'] = '_date'

dropped = [c for c in [*ALL_SPEND_COLS, *ALL_FILTERS] if c not in df.columns]


def sort_options(col, values):
    if col == 'year_of_study':
        return sorted(values, key=lambda v: YEAR_ORDER.index(v) if v in YEAR_ORDER else len(YEAR_ORDER))
    return sorted(values, key=str)


def rgba(hex_color, alpha):
    h = hex_color.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f'rgba({r},{g},{b},{alpha})'


def measure_color(col):
    if col == 'monthly_income':
        return INCOME_COLOR
    if col == 'monthly_spending':
        return SPEND_COLOR
    return CATEGORY_COLORS.get(SPEND_MAP.get(col), SLATE)


def need(condition, message):
    """Show a friendly note instead of crashing when a required column is absent."""
    if not condition:
        st.info(message)
    return bool(condition)


NEED_DIM = 'This chart needs at least one grouping column (e.g. gender, year of study) that is not in the CSV.'
NEED_SPEND = 'This chart needs the spend_* category columns, which are not in the CSV.'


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

/* Chart studio */
.studio-label {{ color: {MUTED}; font-size: .74rem; font-weight: 700; letter-spacing: .06em;
    text-transform: uppercase; margin: 4px 0 6px; }}
.studio-hint {{ background: {PAPER}; border: 1px solid {LINE}; border-left: 4px solid {GREEN}; border-radius: 8px;
    padding: 10px 14px; margin: 10px 0 14px; font-size: .86rem; color: {INK}; line-height: 1.5; }}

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


# ---------------------------------------------------------------- Chart Studio renderers
def render_line(data):
    if not LINE_X:
        st.info('The line graph needs a Year of Study, Age Group or timestamp column, and none is in the CSV.')
        return
    c1, c2, c3 = st.columns([1, 1.5, 1])
    x_label = c1.selectbox('X-axis', list(LINE_X), key='line_x')
    measures = c2.multiselect('Measures', list(NUMERIC_LABELS), default=['monthly_income', 'monthly_spending'],
                              format_func=NUMERIC_LABELS.get, key='line_measures')
    stat = c3.radio('Statistic', ['Average', 'Median'], horizontal=True, key='line_stat')
    c4, c5 = st.columns(2)
    split_label = c4.selectbox('Split into separate lines by (optional)', ['None'] + list(DIMENSIONS),
                               key='line_split', help='Draws one line per group, using the first measure selected.')
    freq = 'Week'
    if x_label == 'Response date':
        freq = c5.radio('Group dates by', list(DATE_FREQ), index=1, horizontal=True, key='line_freq')

    if not measures:
        st.info('Select at least one measure to plot.')
        return

    work = data.copy()
    if x_label == 'Response date':
        ts = TS_ALL.loc[work.index]
        work['_x'] = ts.dt.to_period(DATE_FREQ[freq]).dt.start_time
    else:
        work['_x'] = work[LINE_X[x_label]]
    work = work.dropna(subset=['_x'])
    if work.empty:
        st.info('There is no data to plot for this selection.')
        return

    agg = 'mean' if stat == 'Average' else 'median'

    def order(idx):
        return sort_options('year_of_study', idx) if x_label == 'Year of Study' else sorted(idx)

    fig = go.Figure()
    if split_label == 'None':
        g = work.groupby('_x')[measures].agg(agg)
        g = g.reindex(order(g.index))
        sizes = work.groupby('_x').size().reindex(g.index)
        for m in measures:
            fig.add_scatter(x=g.index, y=g[m], mode='lines+markers', name=NUMERIC_LABELS[m],
                            line=dict(color=measure_color(m), width=3),
                            marker=dict(size=8, line=dict(color='#FFFFFF', width=1.5)),
                            customdata=sizes.values,
                            hovertemplate='%{x}<br><b>%{y:,.0f} BDT</b> (n=%{customdata})<extra>' + NUMERIC_LABELS[m] + '</extra>')
        title = f'{stat} of {", ".join(NUMERIC_LABELS[m] for m in measures)} by {x_label.lower()}'
    else:
        m = measures[0]
        split_col = DIMENSIONS[split_label]
        g = work.groupby(['_x', split_col])[m].agg(agg).unstack(split_col)
        g = g.reindex(order(g.index))
        for i, name in enumerate(g.columns):
            fig.add_scatter(x=g.index, y=g[name], mode='lines+markers', name=str(name), connectgaps=True,
                            line=dict(color=PALETTE[i % len(PALETTE)], width=2.5),
                            marker=dict(size=7, line=dict(color='#FFFFFF', width=1)),
                            hovertemplate='%{x}<br><b>%{y:,.0f} BDT</b><extra>' + str(name) + '</extra>')
        title = f'{stat} {NUMERIC_LABELS[m].lower()} by {x_label.lower()}, split by {split_label.lower()}'
        if len(measures) > 1:
            st.caption(f'Split view shows one measure at a time, so only {NUMERIC_LABELS[m]} is plotted.')

    fig.update_layout(title=title, yaxis_title='Amount (BDT)', xaxis_title=x_label, hovermode='x unified')
    if x_label != 'Response date':
        fig.update_xaxes(type='category')
    show(fig, 480)
    if len(g) < 2:
        st.caption('Only one point is available, so no line can be drawn. Widen the filters or change the x-axis.')


def render_scatter(data):
    c1, c2, c3, c4 = st.columns(4)
    x_var = c1.selectbox('X-axis', list(NUMERIC_LABELS), index=0, format_func=NUMERIC_LABELS.get, key='sc_x')
    y_var = c2.selectbox('Y-axis', list(NUMERIC_LABELS), index=1, format_func=NUMERIC_LABELS.get, key='sc_y')
    color_label = c3.selectbox('Colour by', ['None'] + list(DIMENSIONS), key='sc_color')
    size_var = c4.selectbox('Size by', ['None'] + list(NUMERIC_LABELS),
                            format_func=lambda k: NUMERIC_LABELS.get(k, k), key='sc_size')
    o1, o2 = st.columns(2)
    show_trend = o1.checkbox('Show trend line', value=True, key='sc_trend')
    show_equal = False
    if {x_var, y_var} == {'monthly_income', 'monthly_spending'}:
        show_equal = o2.checkbox('Show spending = income line', value=True, key='sc_equal')

    work = data.copy()
    cols = list({x_var, y_var, *([] if size_var == 'None' else [size_var])})
    work = work.dropna(subset=cols)
    if len(work) < 2:
        st.info('At least 2 respondents are needed for a scatter plot.')
        return

    kwargs = dict(x=x_var, y=y_var, opacity=0.65, labels={**NUMERIC_LABELS}, hover_data=HOVER)
    if color_label != 'None':
        kwargs.update(color=DIMENSIONS[color_label], color_discrete_sequence=PALETTE)
        kwargs['labels'][DIMENSIONS[color_label]] = color_label
    else:
        kwargs.update(color_discrete_sequence=[RIVER])
    if size_var != 'None':
        work['_size'] = work[size_var].clip(lower=0)
        kwargs.update(size='_size', size_max=18)
        kwargs['labels']['_size'] = NUMERIC_LABELS[size_var]
    fig = px.scatter(work, **kwargs)
    fig.update_traces(marker=dict(line=dict(color='#FFFFFF', width=0.8)))
    if size_var == 'None':
        fig.update_traces(marker=dict(size=8, line=dict(color='#FFFFFF', width=0.8)))

    xs, ys = work[x_var], work[y_var]
    metrics = st.columns(4)
    metrics[0].metric('Respondents plotted', f'{len(work):,}')
    if xs.nunique() > 1 and ys.nunique() > 1:
        slope, intercept = np.polyfit(xs, ys, 1)
        r = np.corrcoef(xs, ys)[0, 1]
        metrics[1].metric('Correlation (r)', f'{r:.2f}')
        metrics[2].metric('R²', f'{r ** 2:.2f}')
        metrics[3].metric('Slope', f'{slope:.2f}',
                          help=f'Change in {NUMERIC_LABELS[y_var]} for each 1 BDT of {NUMERIC_LABELS[x_var]}.')
        grid_x = np.linspace(xs.min(), xs.max(), 50)
        if show_trend:
            fig.add_scatter(x=grid_x, y=slope * grid_x + intercept, mode='lines', name='Trend line',
                            line=dict(color=INK, width=3), hoverinfo='skip')
    else:
        metrics[1].metric('Correlation (r)', 'N/A')
        st.caption('A trend line needs both variables to vary.')
    if show_equal:
        lo, hi = float(min(xs.min(), ys.min())), float(max(xs.max(), ys.max()))
        fig.add_scatter(x=[lo, hi], y=[lo, hi], mode='lines', name='Spending = income',
                        line=dict(color=RED, width=2, dash='dash'), hoverinfo='skip')

    fig.update_layout(title=f'{NUMERIC_LABELS[y_var]} vs. {NUMERIC_LABELS[x_var]}',
                      xaxis_title=f'{NUMERIC_LABELS[x_var]} (BDT)', yaxis_title=f'{NUMERIC_LABELS[y_var]} (BDT)')
    show(fig, 540)
    st.caption('Each dot is one respondent. Correlation shows association, not cause.')


def render_radar(data):
    if len(spend_cols) < 3 or not DIMENSIONS:
        st.info('The radar chart needs at least 3 spend_* category columns and one grouping column in the CSV.')
        return
    c1, c2 = st.columns(2)
    dim_label = c1.selectbox('Compare groups in', list(DIMENSIONS), key='rad_dim')
    mode = c2.radio('Show', ['Average spend (BDT)', 'Share of spending (%)', 'Index (highest group = 100)'],
                    horizontal=True, key='rad_mode')
    dim_col = DIMENSIONS[dim_label]
    counts = data[dim_col].dropna().value_counts()
    if counts.empty:
        st.info('There is no data to plot for this selection.')
        return
    options = sort_options(dim_col, list(counts.index))
    default = list(counts.index[:3])
    chosen = st.multiselect('Groups to compare (up to 6)', options, default=sort_options(dim_col, default),
                            max_selections=6, key=f'rad_groups_{dim_col}',
                            format_func=lambda g: f'{g}  (n={counts[g]})')
    if len(chosen) < 1:
        st.info('Pick at least one group to draw the radar chart.')
        return

    prof = data[data[dim_col].isin(chosen)].groupby(dim_col)[spend_cols].mean().rename(columns=SPEND_MAP)
    prof = prof.reindex(chosen)
    if mode.startswith('Share'):
        prof = prof.div(prof.sum(axis=1).where(lambda s: s > 0), axis=0) * 100
        suffix = '%'
    elif mode.startswith('Index'):
        prof = prof.div(prof.max().replace(0, np.nan), axis=1) * 100
        suffix = ''
    else:
        suffix = ' BDT'

    theta = list(prof.columns)
    fig = go.Figure()
    for i, (name, row) in enumerate(prof.iterrows()):
        color = PALETTE[i % len(PALETTE)]
        vals = [float(v) if pd.notna(v) else 0 for v in row.values]
        fig.add_trace(go.Scatterpolar(
            r=vals + vals[:1], theta=theta + theta[:1], name=f'{name} (n={counts[name]})',
            fill='toself', fillcolor=rgba(color, 0.18), line=dict(color=color, width=2.5),
            marker=dict(size=6),
            hovertemplate='%{theta}<br><b>%{r:,.1f}' + suffix + '</b><extra>' + str(name) + '</extra>'))
    radial = dict(gridcolor=GRID, linecolor=GRID, tickfont=dict(size=10, color=MUTED), showline=False)
    if mode.startswith('Index'):
        radial['range'] = [0, 105]
    fig.update_layout(
        title=f'Spending profile by {dim_label.lower()}',
        polar=dict(bgcolor='#FFFFFF', radialaxis=radial,
                   angularaxis=dict(gridcolor=GRID, linecolor=LINE, tickfont=dict(size=11, color=INK))))
    show(fig, 560)
    with st.expander('View the numbers behind the radar'):
        st.dataframe(prof.round(1), use_container_width=True)
    st.caption('Groups with a low n can look extreme by chance. Use Share or Index to compare shapes '
               'rather than absolute amounts.')


# ---------------------------------------------------------------- Sidebar: visualisation chooser + filters
RANGES = {}
BOUNDS = {}
RANGE_LABELS = {
    'monthly_income': 'Monthly Income (BDT)',
    'monthly_spending': 'Monthly Spending (BDT)',
    **{col: f'{SPEND_MAP[col]} (BDT)' for col in spend_cols},
}
for _col, _label in RANGE_LABELS.items():
    if _col not in df.columns:
        continue
    _s = pd.to_numeric(df[_col], errors='coerce').dropna()
    if not _s.empty:
        RANGES[_col] = _label
        _low, _high = float(_s.min()), float(_s.max())
        BOUNDS[_col] = (int(np.floor(_low)), int(np.ceil(_high)))


def reset_filters():
    for col in FILTERS:
        st.session_state[f'f_{col}'] = []
    for col in RANGES:
        st.session_state[f'r_{col}'] = BOUNDS[col]


st.sidebar.markdown('<div class="side-title">Visualizations</div>'
                    '<div class="side-sub">Choose which sections appear on the page.</div>',
                    unsafe_allow_html=True)
chosen_sections = st.sidebar.multiselect('Sections to display', SECTIONS, default=SECTIONS,
                                         key='sections', placeholder='Pick at least one section')
shown_sections = [section for section in SECTIONS if section in chosen_sections]

# Let users enable/disable the interactive Chart Studio plot types independently.
enabled_chart_types = st.sidebar.multiselect(
    'Chart types available in Chart Studio',
    list(CHART_TYPES),
    default=list(CHART_TYPES),
    key='enabled_chart_types',
)
st.sidebar.divider()

st.sidebar.markdown('<div class="side-title">Filters</div>'
                    '<div class="side-sub">Leave a filter empty to include everyone.</div>',
                    unsafe_allow_html=True)
st.sidebar.button('Reset filters', on_click=reset_filters, use_container_width=True)

PILL_FILTERS = [c for c in ['university_type', 'year_of_study', 'gender'] if c in FILTERS]
selections = {}
for col in PILL_FILTERS:
    options = sort_options(col, df[col].dropna().unique())
    selections[col] = st.sidebar.pills(FILTERS[col], options, selection_mode='multi', key=f'f_{col}')

other_filters = [c for c in FILTERS if c not in PILL_FILTERS]
if other_filters:
    with st.sidebar.expander('More filters'):
        for col in other_filters:
            options = sort_options(col, df[col].dropna().unique())
            selections[col] = st.multiselect(FILTERS[col], options, key=f'f_{col}', placeholder='All')

ranges = {}
for col, label in RANGES.items():
    low, high = BOUNDS[col]
    if low < high:
        st.session_state.setdefault(f'r_{col}', (low, high))
        if col in ('monthly_income', 'monthly_spending'):
            ranges[col] = st.sidebar.slider(label, low, high, key=f'r_{col}')
        else:
            with st.sidebar.expander('Expense category ranges'):
                ranges[col] = st.slider(label, low, high, key=f'r_{col}')

if dropped:
    with st.sidebar.expander('Columns not found in the CSV'):
        st.caption('These optional columns are missing, so the related filters and charts are switched off: '
                   + ', '.join(dropped))

filtered_df = df.copy()
for col, chosen in selections.items():
    if chosen:
        filtered_df = filtered_df[filtered_df[col].isin(chosen)]
for col, (low, high) in ranges.items():
    if (low, high) != BOUNDS[col]:
        filtered_df = filtered_df[filtered_df[col].between(low, high)]

# ---------------------------------------------------------------- Header + KPIs
latest = TS_ALL.max() if HAS_DATE else pd.NaT
badge = f'<span class="badge">Latest response: {latest:%d %b %Y}</span>' if pd.notna(latest) else ''
st.markdown(
    '<div class="banner"><div><h1>Bangladesh University Student Spending</h1>'
    '<p>How students earn, spend and save, and how it varies by living arrangement, year and university.</p></div>'
    f'{badge}</div>', unsafe_allow_html=True)

has_data = not filtered_df.empty
top_category, top_share = None, 0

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
    if spend_cols:
        cat_means = filtered_df[spend_cols].mean()
        if cat_means.notna().any() and cat_means.sum() > 0:
            top_category = SPEND_MAP[cat_means.idxmax()]
            top_share = cat_means.max() / cat_means.sum() * 100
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

top_text = (f'The largest expense is <b>{top_category}</b>, about <b>{top_share:.0f}%</b> of itemised spending. '
            if top_category else '')
st.markdown(
    f'<div class="insight">{top_text}The typical student earns <b>{med_income:,.0f} BDT</b> and spends '
    f'<b>{med_spending:,.0f} BDT</b> a month.</div>', unsafe_allow_html=True)
st.write('')

if not shown_sections:
    st.info('No sections are selected. Use "Sections to display" in the sidebar to bring charts back.')
    st.stop()

# ---------------------------------------------------------------- Tabs (only the sections the viewer picked)
tabs = dict(zip(shown_sections, st.tabs(shown_sections)))

if 'Overview' in tabs:
    with tabs['Overview']:
        p1, p2, p3 = st.columns(3)
        with p1, st.container(key='card_sun'):
            card_head('Student distribution', 'University type, then living arrangement. Click a slice to drill down.')
            path = [c for c in ['university_type', 'living_arrangement'] if c in filtered_df.columns]
            if need(path, 'This chart needs the university_type or living_arrangement column.'):
                fig = px.sunburst(filtered_df, path=path, color=path[0], color_discrete_sequence=[GREEN, RIVER, GOLD])
                fig.update_traces(
                    hovertemplate='<b>%{label}</b><br>%{value} students<br>%{percentParent:.1%} of parent<extra></extra>')
                show(fig, 360)
        with p2, st.container(key='card_year'):
            card_head('Income vs. spending by year', 'Average monthly amount in BDT')
            if need('year_of_study' in filtered_df.columns, 'This chart needs the year_of_study column.'):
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
            if need('living_arrangement' in filtered_df.columns, 'This chart needs the living_arrangement column.'):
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
                             'University Hall / Dormitory': 'Hall / Dorm',
                             'Alone / Private Apartment': 'Private flat'}.get(name, name)
                    fig.add_annotation(x=x + .23, y=y - .05, text=short, showarrow=False, xref='paper', yref='paper',
                                       xanchor='center', yanchor='middle', font_size=11, font_color=MUTED)
                fig.update_layout(showlegend=False)
                show(fig, 360)

        with st.container(key='card_donut'):
            card_head('Breakdown', 'Share of students in each group')
            if need(DIMENSIONS, NEED_DIM):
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
            if need(DIMENSIONS, NEED_DIM):
                group_label = st.selectbox('Group by', list(DIMENSIONS), index=min(1, len(DIMENSIONS) - 1),
                                           key='group_dim')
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

if 'Chart Studio' in tabs:
    with tabs['Chart Studio']:
        with st.container(key='card_studio'):
            card_head('Chart Studio',
                      'Choose what you want to see, then fine-tune it. Sidebar filters apply to every chart.')
            available_types = [
                chart for chart in CHART_TYPES
                if chart in enabled_chart_types
                and not (chart == 'Line graph' and not LINE_X)
                and not (chart == 'Radar chart' and (len(spend_cols) < 3 or not DIMENSIONS))
            ]
            if not available_types:
                st.info('No Chart Studio chart types are enabled or supported by the available CSV columns. '
                        'Enable a chart type in the sidebar, or check the optional columns in your dataset.')
            else:
                st.markdown('<div class="studio-label">What would you like to see?</div>', unsafe_allow_html=True)
                default_chart = st.session_state.get('studio_type')
                if default_chart not in available_types:
                    default_chart = available_types[0]
                chart_type = st.segmented_control(
                    'Chart type', available_types, default=default_chart,
                    key='studio_type', label_visibility='collapsed'
                ) or available_types[0]
                st.markdown(f'<div class="studio-hint">{CHART_TYPES[chart_type]}</div>', unsafe_allow_html=True)
                if chart_type == 'Line graph':
                    render_line(filtered_df)
                elif chart_type == 'Scatter plot':
                    render_scatter(filtered_df)
                elif chart_type == 'Radar chart':
                    render_radar(filtered_df)

if 'Expenses' in tabs:
    with tabs['Expenses']:
        with st.container(key='card_category'):
            card_head('Category-wise expenses', 'Where the average student spends money each month')
            if need(spend_cols, NEED_SPEND):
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
                    fig = px.pie(mean_spends, names='Expense Category', values='Average Spend (BDT)', hole=0.58,
                                 **common)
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
            if need(spend_cols and DIMENSIONS, 'This chart needs the spend_* columns and one grouping column.'):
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

if 'Distributions' in tabs:
    with tabs['Distributions']:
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
            if need(DIMENSIONS, NEED_DIM):
                c1, c2, c3 = st.columns(3)
                metric = c1.selectbox('Numeric variable', list(NUMERIC_LABELS), index=1,
                                      format_func=NUMERIC_LABELS.get)
                split_label = c2.selectbox('Split by', list(DIMENSIONS), key='dist_dim')
                kind = c3.radio('Plot type', ['Box', 'Violin'], horizontal=True)
                split_col = DIMENSIONS[split_label]
                args = dict(x=split_col, y=metric, color=split_col, color_discrete_sequence=PALETTE,
                            labels={split_col: split_label, metric: NUMERIC_LABELS[metric] + ' (BDT)'},
                            category_orders={split_col: sort_options(split_col, filtered_df[split_col].dropna().unique())},
                            hover_data=HOVER)
                if kind == 'Box':
                    fig = px.box(filtered_df, points='all', **args)
                else:
                    fig = px.violin(filtered_df, box=True, points='all', **args)
                fig.update_traces(marker=dict(opacity=0.55, size=4))
                fig.update_layout(showlegend=False)
                show(fig, 500)

        with st.container(key='card_scatter'):
            card_head('Income vs. spending', 'Bubble size shows how many students share the same values')
            if need(DIMENSIONS, NEED_DIM):
                color_label = st.selectbox('Colour by', list(DIMENSIONS), key='scatter_dim')
                color_col = DIMENSIONS[color_label]
                # Many students share the same values, so bubble size shows how many overlap
                bubbles = (filtered_df.dropna(subset=['monthly_income', 'monthly_spending'])
                           .groupby(['monthly_income', 'monthly_spending', color_col]).size()
                           .reset_index(name='Students'))
                fig = px.scatter(bubbles, x='monthly_income', y='monthly_spending', size='Students', color=color_col,
                                 color_discrete_sequence=PALETTE, size_max=28, opacity=0.75,
                                 labels={**NUMERIC_LABELS, color_col: color_label})
                fig.update_traces(marker=dict(line=dict(color='#FFFFFF', width=1)))
                show(fig, 500)

if 'Correlation & heatmaps' in tabs:
    with tabs['Correlation & heatmaps']:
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
            if need(DIMENSIONS, NEED_DIM):
                c1, c2, c3 = st.columns(3)
                row_label = c1.selectbox('Rows', list(DIMENSIONS), key='heat_row')
                col_choices = (['Expense Category'] if spend_cols else []) + \
                              [d for d in DIMENSIONS if d != row_label]
                if not col_choices:
                    st.info('A second grouping column or the spend_* columns are needed for this heatmap.')
                else:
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
                    fig = px.imshow(table, text_auto=',.0f', color_continuous_scale=heat_scale, aspect='auto',
                                    title=title, labels=dict(x=col_label, y=row_label, color='BDT'))
                    fig.update_traces(xgap=2, ygap=2)
                    show(fig, max(420, 34 * len(table) + 180))
                    st.caption('Blank cells mean no respondents in that combination. '
                               'Treat small groups (low n) with caution.')

if 'Analytics' in tabs:
    with tabs['Analytics']:
        # ---- 1. Group scorecard
        with st.container(key='card_score'):
            card_head('Group scorecard', 'Key statistics for each group. Small groups (low n) can mislead.')
            if need(DIMENSIONS, NEED_DIM):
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
            card_head('Savings behaviour',
                      'Savings rate = (income - spending) / income. Capped at ±100% for readability.')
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
            band_src = filtered_df.dropna(subset=['monthly_income'])
            if len(band_src) < 8:
                st.info('At least 8 respondents are needed to build income bands.')
            else:
                q = band_src.copy()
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
                    if need(spend_cols, NEED_SPEND):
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
            pair = filtered_df[['monthly_income', 'monthly_spending']].dropna()
            xs, ys = pair['monthly_income'], pair['monthly_spending']
            if len(pair) < 3 or xs.nunique() < 2:
                st.info('At least 3 respondents with different incomes are needed to fit a trend.')
            else:
                slope, intercept = np.polyfit(xs, ys, 1)
                r2 = np.corrcoef(xs, ys)[0, 1] ** 2 if ys.nunique() > 1 else float('nan')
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
            if s.dropna().empty:
                st.info('There are no values for this variable in the current selection.')
            else:
                q1, q3 = s.quantile(.25), s.quantile(.75)
                iqr = q3 - q1
                low_cut, high_cut = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                flagged = filtered_df[(s < low_cut) | (s > high_cut)].sort_values(o_metric, ascending=False)
                o1, o2, o3 = st.columns(3)
                o1.metric('Outliers found', f'{len(flagged)}',
                          f'{len(flagged) / len(filtered_df) * 100:.1f}% of students', delta_color='off')
                o2.metric('Lower limit', f'{max(low_cut, 0):,.0f} BDT')
                o3.metric('Upper limit', f'{high_cut:,.0f} BDT')
                if flagged.empty:
                    st.success('No outliers under this rule.')
                else:
                    st.dataframe(flagged, use_container_width=True, hide_index=True, height=260)
                    st.caption('Review these rows before drawing conclusions: '
                               'they may be typing errors or genuine extremes.')

if 'Data' in tabs:
    with tabs['Data']:
        with st.container(key='card_data'):
            card_head('Filtered responses', f'{len(filtered_df):,} rows match the current filters')
            st.dataframe(filtered_df, use_container_width=True, hide_index=True)
            st.download_button('Download filtered data (CSV)', filtered_df.to_csv(index=False).encode('utf-8-sig'),
                               'filtered_student_survey.csv', 'text/csv')
