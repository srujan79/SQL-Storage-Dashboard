import streamlit as st
import pandas as pd
import plotly.express as px

from analysis import *

st.set_page_config(layout="wide")
st.title("💾 SQL Storage Optimization Dashboard")

uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

if uploaded_file:
    df = load_data(uploaded_file)
    df = enrich_data(df)
    df = classify_db_size(df)
    df = identify_cleanup_candidates(df)

    top_dbs, storage_by_vm, storage_by_instance = storage_insights(df)
    savings = estimate_savings(df)
    metrics = fleet_metrics(df)

    # ================= KPIs =================
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total VMs", metrics["total_vms"])
    col2.metric("Total Databases", metrics["total_dbs"])
    col3.metric("Avg DB Size (GB)", f"{metrics['avg_db_size_gb']:.2f}")
    col4.metric("Potential Savings", f"{savings['percent']:.1f}%")

    st.divider()

    # ================= Charts =================
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Top 10 Largest Databases")
        fig = px.bar(top_dbs, x="DatabaseName", y="TotalSizeGB")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Storage by VM")
        fig = px.bar(storage_by_vm.nlargest(10, "TotalSizeMB"),
                     x="Hostname", y="TotalSizeMB")
        st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("DB Size Distribution")
        fig = px.histogram(df, x="TotalSizeGB", nbins=50)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Data vs Log Ratio")
        fig = px.scatter(df,
                         x="DataSizeGB",
                         y="LogSizeGB",
                         color="HighLog")
        st.plotly_chart(fig, use_container_width=True)

    # ================= Tables =================
    st.subheader("Cleanup Candidates")

    candidates = df[
        (df["SmallDB"]) |
        (df["HighLog"]) |
        (df["DuplicateDB"])
    ]

    st.dataframe(candidates.sort_values(by="TotalSizeMB", ascending=False))

    # ================= Insights =================
    st.subheader("📌 Actionable Insights")

    st.markdown(f"""
    - **Total Storage:** {savings['total_storage_mb']/1024:.2f} GB  
    - **Estimated Savings:** {savings['total_savings_mb']/1024:.2f} GB  
    - **Reduction Opportunity:** {savings['percent']:.2f}%  

    ### Key Observations:
    - Presence of small databases indicates cleanup opportunity
    - High log/data ratio suggests missing log maintenance
    - Duplicate DB names may indicate stale/test environments
    - Storage is concentrated in top databases (Pareto effect)

    ### Recommended Actions:
    - Archive or remove small unused databases
    - Implement log backup + shrink strategy
    - Review duplicate databases across VMs
    - Focus on top 10 DBs for maximum impact
    """)
