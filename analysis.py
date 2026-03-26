import pandas as pd
import numpy as np
from config import *

def load_data(file):
    df = pd.read_csv(file)
    return df

def enrich_data(df):
    df["DataSizeGB"] = df["DataSizeMB"] / 1024
    df["LogSizeGB"] = df["LogSizeMB"] / 1024
    df["TotalSizeGB"] = df["TotalSizeMB"] / 1024

    df["LogToDataRatio"] = df["LogSizeMB"] / df["DataSizeMB"].replace(0, np.nan)

    return df

def storage_insights(df):
    top_dbs = df.nlargest(10, "TotalSizeMB")

    storage_by_vm = df.groupby("Hostname")["TotalSizeMB"].sum().reset_index()
    storage_by_instance = df.groupby("InstanceName")["TotalSizeMB"].sum().reset_index()

    return top_dbs, storage_by_vm, storage_by_instance

def classify_db_size(df):
    def size_bucket(x):
        if x < SMALL_DB_THRESHOLD:
            return "Small"
        elif x < MEDIUM_DB_THRESHOLD:
            return "Medium"
        else:
            return "Large"

    df["SizeCategory"] = df["TotalSizeMB"].apply(size_bucket)
    return df

def identify_cleanup_candidates(df):
    df["SmallDB"] = df["TotalSizeMB"] < SMALL_DB_THRESHOLD
    df["HighLog"] = df["LogToDataRatio"] > HIGH_LOG_RATIO

    # Duplicate DB detection
    dup_counts = df["DatabaseName"].value_counts()
    duplicates = dup_counts[dup_counts >= DUPLICATE_DB_MIN_COUNT].index
    df["DuplicateDB"] = df["DatabaseName"].isin(duplicates)

    return df

def estimate_savings(df):
    small_savings = df[df["SmallDB"]]["TotalSizeMB"].sum() * SMALL_DB_DELETE_FACTOR
    log_savings = df[df["HighLog"]]["LogSizeMB"].sum() * HIGH_LOG_REDUCTION_FACTOR
    duplicate_savings = df[df["DuplicateDB"]]["TotalSizeMB"].sum() * DUPLICATE_REDUCTION_FACTOR

    total_savings_mb = small_savings + log_savings + duplicate_savings
    total_storage_mb = df["TotalSizeMB"].sum()

    percent = (total_savings_mb / total_storage_mb) * 100

    return {
        "total_savings_mb": total_savings_mb,
        "total_storage_mb": total_storage_mb,
        "percent": percent
    }

def fleet_metrics(df):
    return {
        "total_vms": df["Hostname"].nunique(),
        "total_instances": df["InstanceName"].nunique(),
        "total_dbs": df["DatabaseName"].nunique(),
        "avg_db_size_gb": df["TotalSizeGB"].mean(),
        "max_db_size_gb": df["TotalSizeGB"].max()
    }
