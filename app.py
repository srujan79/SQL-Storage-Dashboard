import streamlit as st
import plotly.express as px
import pandas as pd
import datetime

from analysis import *

# ================= PAGE CONFIG =================
st.set_page_config(page_title="SQL DB Dashboard", layout="wide")

# ================= BRANDING =================
st.markdown("""
<div style='text-align: right; font-size: 12px; color: gray;'>
Created by Srujan at VitalEdge Technologies
</div>
""", unsafe_allow_html=True)

# ================= TITLE =================
st.title("💾 SQL DB Optimization Dashboard")

# ================= FILE UPLOAD =================
uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

# ================= MAIN =================
if uploaded_file:

    df = load_data(uploaded_file)
    df = enrich_data(df)

    # ================= STATE DATA =================
    state_df = db_state_distribution(df)
    state_vm_df = db_state_by_vm(df)
    state_storage_df = db_state_storage(df)

    vm_df = storage_by_vm(df)
    inst_df = storage_by_instance(df)
    density_df = db_count_per_vm(df)
    dup_df = duplicate_dbs(df)
    metrics = fleet_metrics(df)

    # ================= KPIs =================
    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total Storage (GB)", f"{metrics['total_storage']:.1f}")
    col2.metric("Total DBs", metrics["total_dbs"])
    col3.metric("Total VMs", metrics["total_vms"])
    col4.metric("Avg DB (GB)", f"{metrics['avg_db']:.2f}")
    col5.metric("Largest DB (GB)", f"{metrics['largest_db']:.1f}")

    st.divider()

    # ================= DATABASE STATE =================
    st.subheader("🧭 Database State Overview")

    col1, col2 = st.columns(2)

    with col1:
        fig_state = px.pie(
            state_df,
            names="DatabaseState",
            values="Count",
            title="DB Count by State"
        )
        st.plotly_chart(fig_state, use_container_width=True, key="state_pie")

    with col2:
        fig_state_storage = px.bar(
            state_storage_df,
            x="DatabaseState",
            y="TotalSizeGB",
            title="Storage by DB State"
        )
        st.plotly_chart(fig_state_storage, use_container_width=True, key="state_storage")

    # ================= STATE HEATMAP =================
    st.subheader("🗺️ DB State Distribution Across VMs")

    fig_heat = px.density_heatmap(
        state_vm_df,
        x="Hostname",
        y="DatabaseState",
        z="Count",
        title="State vs VM Heatmap"
    )
    st.plotly_chart(fig_heat, use_container_width=True, key="state_heatmap")

    # ================= TOP STORAGE =================
    st.subheader("🔥 Top Storage Consumers")

    top_dbs = df.nlargest(15, "TotalSizeGB")

    fig_top = px.bar(
        top_dbs,
        x="DatabaseName",
        y="TotalSizeGB",
        hover_data=["Hostname", "InstanceName", "DatabaseState"]
    )
    st.plotly_chart(fig_top, use_container_width=True, key="top_storage")

    # ================= VM + INSTANCE =================
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Storage by VM")
        fig_vm = px.bar(
            vm_df.nlargest(10, "TotalSizeGB"),
            x="Hostname",
            y="TotalSizeGB"
        )
        st.plotly_chart(fig_vm, use_container_width=True, key="vm_storage")

    with col2:
        st.subheader("Storage by Instance")
        fig_inst = px.bar(
            inst_df.nlargest(10, "TotalSizeGB"),
            x="InstanceName",
            y="TotalSizeGB"
        )
        st.plotly_chart(fig_inst, use_container_width=True, key="instance_storage")

    # ================= DISTRIBUTION + DENSITY =================
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("DB Size Distribution")
        fig_dist = px.histogram(df, x="TotalSizeGB", nbins=50)
        st.plotly_chart(fig_dist, use_container_width=True, key="distribution")

    with col2:
        st.subheader("DB Density per VM")
        fig_density = px.bar(
            density_df.sort_values(by="DBCount", ascending=False).head(10),
            x="Hostname",
            y="DBCount"
        )
        st.plotly_chart(fig_density, use_container_width=True, key="density")

    # ================= LOG HEAVY =================
    st.subheader("⚠️ Log Heavy Databases")

    df["LogPct"] = (df["LogSizeGB"] / df["TotalSizeGB"]) * 100

    log_heavy = df.sort_values(by="LogPct", ascending=False).head(10)

    fig_log = px.bar(
        log_heavy,
        x="DatabaseName",
        y="LogPct",
        hover_data=["TotalSizeGB", "DatabaseState"]
    )
    st.plotly_chart(fig_log, use_container_width=True, key="log_heavy")

    # ================= PROBLEMATIC DBS =================
    st.subheader("🚨 Problematic Databases (Action Required)")

    problem_dbs = df[
        (df["LogPct"] > 50) |
        (df["EfficiencyScore"] < 0.6) |
        (df["DatabaseState"] != "ONLINE")
    ].copy()

    def classify_issue(row):
        issues = []
        if row["LogPct"] > 50:
            issues.append("High Log Usage")
        if row["EfficiencyScore"] < 0.6:
            issues.append("Low Efficiency")
        if row["DatabaseState"] != "ONLINE":
            issues.append(f"State: {row['DatabaseState']}")
        return ", ".join(issues)

    problem_dbs["Issue"] = problem_dbs.apply(classify_issue, axis=1)

    top_issues = problem_dbs.sort_values(by="TotalSizeGB", ascending=False).head(15)

    fig_problem = px.bar(
        top_issues,
        x="DatabaseName",
        y="TotalSizeGB",
        color="Issue",
        hover_data=["Hostname", "InstanceName", "LogPct", "EfficiencyScore"]
    )

    st.plotly_chart(fig_problem, use_container_width=True, key="problem_dbs")

    st.dataframe(top_issues[[
        "Hostname", "InstanceName", "DatabaseName",
        "DatabaseState", "TotalSizeGB", "LogPct",
        "EfficiencyScore", "Issue"
    ]])

    # ================= Small DBs =================
    st.subheader("🧩 Small Databases (Potential Cleanup)")

    small_dbs = df[df["TotalSizeGB"] < 0.1]

    st.metric("Small DB Count", len(small_dbs))

    fig_small = px.histogram(df, x="TotalSizeGB", nbins=40)
    st.plotly_chart(fig_small, use_container_width=True)

    # ================= FILTER =================
    st.subheader("🔍 Explore Data")

    col1, col2, col3, col4 = st.columns(4)

    hosts = col1.multiselect("Hostname", df["Hostname"].unique())
    instances = col2.multiselect("Instance", df["InstanceName"].unique())
    dbs = col3.multiselect("Database", df["DatabaseName"].unique())
    states = col4.multiselect("State", df["DatabaseState"].unique())

    filtered = df.copy()

    if hosts:
        filtered = filtered[filtered["Hostname"].isin(hosts)]

    if instances:
        filtered = filtered[filtered["InstanceName"].isin(instances)]

    if dbs:
        filtered = filtered[filtered["DatabaseName"].isin(dbs)]

    if states:
        filtered = filtered[filtered["DatabaseState"].isin(states)]

    st.dataframe(filtered)

    # ================= EXPORT =================
    st.subheader("⬇️ Export Filtered Data")

    csv = filtered.to_csv(index=False).encode('utf-8')

    filename = f"sql_filtered_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.csv"

    st.download_button(
        label="Download CSV",
        data=csv,
        file_name=filename,
        mime="text/csv"
    )

    # ================= INSIGHTS =================
    st.subheader("📌 Executive Insights")

    st.markdown(f"""
    - **Total Storage:** {metrics['total_storage']:.1f} GB  
    - Focus on top databases for maximum impact  
    - Log-heavy DBs indicate reclaim opportunity  
    - OFFLINE / RESTORING DBs need attention  
    - Duplicate DBs suggest redundancy  
    """)