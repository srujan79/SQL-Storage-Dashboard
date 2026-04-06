import pandas as pd
import numpy as np

def load_data(file):
    df = pd.read_csv(file)
    return df

def enrich_data(df):
    # Convert to GB
    df["DataSizeGB"] = df["DataSizeMB"] / 1024
    df["LogSizeGB"] = df["LogSizeMB"] / 1024
    df["TotalSizeGB"] = df["TotalSizeMB"] / 1024

    # Ratios
    df["LogToDataRatio"] = df["LogSizeMB"] / df["DataSizeMB"].replace(0, np.nan)

    # Efficiency score
    df["EfficiencyScore"] = df["DataSizeGB"] / df["TotalSizeGB"]

    return df

def pareto_data(df):
    df_sorted = df.sort_values(by="TotalSizeGB", ascending=False).copy()
    df_sorted["CumulativeGB"] = df_sorted["TotalSizeGB"].cumsum()
    df_sorted["CumulativePct"] = df_sorted["CumulativeGB"] / df_sorted["TotalSizeGB"].sum() * 100
    return df_sorted

def storage_by_vm(df):
    return df.groupby("Hostname")["TotalSizeGB"].sum().reset_index()

def storage_by_instance(df):
    return df.groupby("InstanceName")["TotalSizeGB"].sum().reset_index()

def db_count_per_vm(df):
    return df.groupby("Hostname")["DatabaseName"].count().reset_index(name="DBCount")

def duplicate_dbs(df):
    counts = df["DatabaseName"].value_counts()
    dup_names = counts[counts > 1].index
    return df[df["DatabaseName"].isin(dup_names)]

def fleet_metrics(df):
    total_storage = df["TotalSizeGB"].sum()

    top10 = df.nlargest(10, "TotalSizeGB")["TotalSizeGB"].sum()
    top10_pct = (top10 / total_storage) * 100

    return {
        "total_storage": total_storage,
        "total_dbs": df["DatabaseName"].nunique(),
        "total_vms": df["Hostname"].nunique(),
        "avg_db": df["TotalSizeGB"].mean(),
        "largest_db": df["TotalSizeGB"].max(),
        "top10_pct": top10_pct
    }

def db_state_distribution(df):
    return df["DatabaseState"].value_counts().reset_index(name="Count").rename(columns={"index": "DatabaseState"})


def db_state_by_vm(df):
    return df.groupby(["Hostname", "DatabaseState"]).size().reset_index(name="Count")


def db_state_storage(df):
    return df.groupby("DatabaseState")["TotalSizeGB"].sum().reset_index()