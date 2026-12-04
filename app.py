import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title='University Student Spending Dashboard',
    page_icon='📊',
    layout='wide'
)

@st.cache_data
def load_data():
    df = pd.read_csv('cleaned_student_survey.csv')
    return df

df = load_data()

st.title('📊 Bangladesh University Student Spending Dashboard')
st.markdown('This interactive dashboard analyzes the spending behavior, monthly income, and living arrangements of university students in Bangladesh. Use the sidebar filters to dynamically explore the metrics and visualizations.')

st.sidebar.header('Filter Options')
all_univ_types = ['All'] + list(df['university_type'].dropna().unique())
selected_univ_type = st.sidebar.selectbox('Select University Type', all_univ_types)

all_years = ['All'] + list(df['year_of_study'].dropna().unique())
selected_year = st.sidebar.selectbox('Select Year of Study', all_years)

all_genders = ['All'] + list(df['gender'].dropna().unique())
selected_gender = st.sidebar.selectbox('Select Gender', all_genders)

filtered_df = df.copy()
if selected_univ_type != 'All':
    filtered_df = filtered_df[filtered_df['university_type'] == selected_univ_type]
if selected_year != 'All':
    filtered_df = filtered_df[filtered_df['year_of_study'] == selected_year]
if selected_gender != 'All':
    filtered_df = filtered_df[filtered_df['gender'] == selected_gender]

st.subheader('📈 Key Statistics')
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric('Sample Size (Filtered)', f'{len(filtered_df)} respondents')
with col2:
    avg_income = filtered_df['monthly_income'].mean()
    st.metric('Avg Monthly Income', f'{avg_income:,.2f} BDT' if not pd.isna(avg_income) else 'N/A')
with col3:
    avg_spending = filtered_df['monthly_spending'].mean()
    st.metric('Avg Monthly Spending', f'{avg_spending:,.2f} BDT' if not pd.isna(avg_spending) else 'N/A')
with col4:
    ratio = (avg_spending / avg_income * 100) if (avg_income and avg_spending) else 0
    st.metric('Spending/Income Ratio', f'{ratio:.1f}%' if ratio else 'N/A')

st.markdown('---')

col_chart1, col_chart2 = st.columns(2)
with col_chart1:
    st.subheader('💰 Monthly Income vs. Spending Distribution')
    if not filtered_df.empty:
        fig1 = px.box(
            filtered_df,
            y=['monthly_income', 'monthly_spending'],
            labels={'value': 'Amount (BDT)', 'variable': 'Category'},
            color_discrete_sequence=px.colors.qualitative.Set2,
            title='Range and Median of Income and Spending'
        )
        fig1.update_layout(xaxis_title='Category', yaxis_title='BDT')
        st.plotly_chart(fig1, use_container_width=True)
    else:
        st.info('No data available for the selected filters.')

with col_chart2:
    st.subheader('🏡 Living Arrangement Breakdown')
    if not filtered_df.empty and filtered_df['living_arrangement'].dropna().nunique() > 0:
        fig2 = px.pie(
            filtered_df,
            names='living_arrangement',
            title='Where Do Students Live?',
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info('No data available for the selected filters.')

st.subheader('📊 Category-Wise Expense Analysis')
spend_cols = ['spend_housing', 'spend_meals_groceries', 'spend_eating_out', 'spend_transportation', 'spend_data_subscriptions', 'spend_academic', 'spend_personal_care', 'spend_entertainment']
spend_labels = ['Housing/Rent', 'Meals & Groceries', 'Eating Out/Cafes', 'Transportation', 'Data/Wi-Fi Subscriptions', 'Academic Expenses', 'Personal Care', 'Entertainment/Gaming']

if not filtered_df.empty:
    mean_spends = filtered_df[spend_cols].mean().reset_index()
    mean_spends.columns = ['Expense Category', 'Average Spend (BDT)']
    mean_spends['Expense Category'] = spend_labels
    mean_spends = mean_spends.sort_values(by='Average Spend (BDT)', ascending=False)
    fig3 = px.bar(
        mean_spends,
        x='Expense Category',
        y='Average Spend (BDT)',
        text_auto='.1f',
        title='Average Spending Across Key Categories (BDT)',
        color='Average Spend (BDT)',
        color_continuous_scale=px.colors.sequential.Viridis
    )
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info('No data available to compute category-wise metrics.')
