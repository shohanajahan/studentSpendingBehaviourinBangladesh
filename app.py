import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# Set page title and layout
st.set_page_config(page_title="University Student Survey Dashboard", layout="wide")

st.title("🎓 University Student Survey Dashboard")
st.markdown("Explore interactive analytics of the survey dataset.")

# Load Data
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

df = load_data()

if df is not None:
    # Sidebar Filters
    st.sidebar.header("Dashboard Filters")

    # Identify columns
    cat_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    # General KPIs / Summary
    st.subheader("📊 Dataset Overview")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Survey Responses", len(df))
    with col2:
        st.metric("Total Dimensions Tracked", len(df.columns))

    st.dataframe(df.head(10))

    # Interactive Visualization Area
    st.subheader("📈 Interactive Visualizations")
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "Categorical Distributions", 
        "Numerical Correlations", 
        "Violin Plots (Distributions)",
        "Histograms",
        "Area Charts",
        "Radar Charts (Multi-dimensional Analysis)"
    ])

    with tab1:
        if len(cat_cols) > 0:
            selected_cat = st.selectbox("Select a categorical column:", cat_cols, key="cat_tab")
            freq_df = df[selected_cat].value_counts().reset_index()
            freq_df.columns = [selected_cat, 'count']

            fig_bar = px.bar(freq_df, x=selected_cat, y='count', color='count',
                             title=f"Distribution of: {selected_cat.replace('_', ' ').title()}",
                             template="plotly_dark")
            st.plotly_chart(fig_bar, use_container_width=True)

    with tab2:
        if len(numeric_cols) >= 2:
            num_col1 = st.selectbox("Select X-axis metric:", numeric_cols, index=0, key="num_scat_x")
            num_col2 = st.selectbox("Select Y-axis metric:", numeric_cols, index=min(1, len(numeric_cols)-1), key="num_scat_y")

            fig_scatter = px.scatter(df, x=num_col1, y=num_col2, trendline="ols",
                                     title=f"Correlation: {num_col1} vs {num_col2}",
                                     template="plotly_dark")
            st.plotly_chart(fig_scatter, use_container_width=True)
        else:
            st.warning("Need at least 2 numerical columns for a scatter correlation plot.")

    with tab3:
        if len(numeric_cols) > 0:
            selected_num_v = st.selectbox("Select numeric column for Violin:", numeric_cols, key="violin_num")
            selected_cat_v = st.selectbox("Group by Categorical column (Optional):", [None] + cat_cols, key="violin_cat")
            
            fig_violin = px.violin(df, y=selected_num_v, x=selected_cat_v, box=True, points="all",
                                   title=f"Violin Plot of {selected_num_v} {f'grouped by {selected_cat_v}' if selected_cat_v else ''}",
                                   template="plotly_dark")
            st.plotly_chart(fig_violin, use_container_width=True)
        else:
            st.warning("No numeric columns available for violin plot.")

    with tab4:
        if len(numeric_cols) > 0:
            selected_num_h = st.selectbox("Select numerical column for Histogram:", numeric_cols, key="hist_num")
            nbins = st.slider("Number of bins:", min_value=5, max_value=100, value=30, key="hist_bins")
            
            fig_hist = px.histogram(df, x=selected_num_h, nbins=nbins, marginal="rug",
                                    title=f"Histogram of {selected_num_h}",
                                    template="plotly_dark")
            st.plotly_chart(fig_hist, use_container_width=True)
        else:
            st.warning("No numeric columns available for histogram.")

    with tab5:
        if len(numeric_cols) > 0:
            selected_num_a = st.selectbox("Select numerical variable for Area Chart:", numeric_cols, key="area_num")
            # We sort by an index or sequence to make an area chart meaningful
            area_df = df[[selected_num_a]].copy().reset_index()
            fig_area = px.area(area_df, x="index", y=selected_num_a,
                               title=f"Area Trend Line of {selected_num_a} across indices",
                               template="plotly_dark")
            st.plotly_chart(fig_area, use_container_width=True)

    with tab6:
        if len(numeric_cols) >= 3:
            st.markdown("### Radar/Spider Comparison")
            st.write("Select multiple metrics to analyze average scores on a Radar Chart.")
            radar_features = st.multiselect("Select metrics (at least 3):", numeric_cols, default=numeric_cols[:min(5, len(numeric_cols))])
            
            if len(radar_features) >= 3:
                # Compute aggregate averages for the features
                avg_values = df[radar_features].mean().tolist()
                # Radar needs to close the loop
                radar_features_closed = radar_features + [radar_features[0]]
                avg_values_closed = avg_values + [avg_values[0]]
                
                fig_radar = go.Figure()
                fig_radar.add_trace(go.Scatterpolar(
                    r=avg_values_closed,
                    theta=radar_features_closed,
                    fill='toself',
                    name='Dataset Mean'
                ))
                fig_radar.update_layout(
                    polar=dict(radialaxis=dict(visible=True, range=[0, max(avg_values_closed) * 1.1])),
                    showlegend=True,
                    template="plotly_dark",
                    title="Overall Average Multi-Dimensional Profile"
                )
                st.plotly_chart(fig_radar, use_container_width=True)
            else:
                st.warning("Please select at least 3 numerical metrics to build a Radar chart.")
        else:
            st.warning("At least 3 numerical columns are required for a radar profile.")
