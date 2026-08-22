"""Data loader and cache engine for AP NEET UG Merit List dataset.

Loads 14,310 verified applicant records with fallback path resolution:
1. Local bundled: medical_predictor/data/cleaned_merit_list.parquet
2. Parent cache: ui_output/20260822154846200/cleaned_merit_list.parquet
3. Rebuild from raw: ui_output/20260822154846200/parquet/
"""

import os
import glob
import pandas as pd
import numpy as np

# Path resolutions supporting both standalone directory execution and parent workspace
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_DATA_DIR = os.path.join(BASE_DIR, "data")
LOCAL_PARQUET_PATH = os.path.join(LOCAL_DATA_DIR, "cleaned_merit_list.parquet")
LOCAL_CSV_PATH = os.path.join(LOCAL_DATA_DIR, "cleaned_merit_list.csv")

PARENT_CLEANED_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "ui_output", "20260822154846200", "cleaned_merit_list.parquet"))
SOURCE_PARQUET_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "ui_output", "20260822154846200", "parquet"))


def clean_and_build_dataset() -> pd.DataFrame:
    """Read all parquet files, clean headers, parse data types, and compute state ranks."""
    if not os.path.exists(SOURCE_PARQUET_DIR):
        raise FileNotFoundError(f"Raw parquet directory not found at {SOURCE_PARQUET_DIR}")

    parquet_files = sorted(glob.glob(os.path.join(SOURCE_PARQUET_DIR, "table_*.parquet")))
    if not parquet_files:
        raise FileNotFoundError(f"No parquet files found in {SOURCE_PARQUET_DIR}")

    all_records = []
    expected_cols = [
        "S.No.", "Registration ID", "NEET Roll No", "NEET Rank", "NEET Score",
        "Name of the Candidate", "Gender", "Category", "Area", "Minority",
        "Anglo Indian", "EWS", "PMC"
    ]

    for p in parquet_files:
        try:
            df = pd.read_parquet(p)
            # Check if this table has header as first row
            if "NEET Rank" not in df.columns:
                for idx in range(min(10, len(df))):
                    row_vals = [str(x).strip() for x in df.iloc[idx].values]
                    if "NEET Rank" in row_vals:
                        header_idx = idx
                        new_cols = []
                        for col_val in row_vals:
                            new_cols.append(col_val if col_val and col_val != "nan" else f"Col_{len(new_cols)}")
                        df_sub = df.iloc[header_idx + 1:].copy()
                        df_sub.columns = new_cols[:len(df_sub.columns)]
                        df = df_sub
                        break

            avail_cols = [c for c in expected_cols if c in df.columns]
            if "NEET Rank" in avail_cols and "NEET Score" in avail_cols:
                sub = df[avail_cols].copy()
                all_records.append(sub)
        except Exception as e:
            print(f"Error processing {p}: {e}")

    if not all_records:
        raise ValueError("Failed to extract valid student records from parquet files")

    master_df = pd.concat(all_records, ignore_index=True)

    # Standardize numeric columns
    master_df["NEET Rank"] = pd.to_numeric(master_df["NEET Rank"], errors="coerce")
    master_df["NEET Score"] = pd.to_numeric(master_df["NEET Score"], errors="coerce")
    if "S.No." in master_df.columns:
        master_df["S.No."] = pd.to_numeric(master_df["S.No."], errors="coerce").fillna(0).astype(int)

    master_df = master_df.dropna(subset=["NEET Rank", "NEET Score"]).copy()
    master_df["NEET Rank"] = master_df["NEET Rank"].astype(int)
    master_df["NEET Score"] = master_df["NEET Score"].astype(int)

    # Standardize string columns
    for col in ["Registration ID", "NEET Roll No", "Name of the Candidate", "Gender", "Category", "Area", "Minority", "Anglo Indian", "EWS", "PMC"]:
        if col in master_df.columns:
            master_df[col] = master_df[col].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
            master_df[col] = master_df[col].replace(["nan", "None", ""], "Unknown")

    # Deduplicate
    if "Registration ID" in master_df.columns:
        master_df = master_df.drop_duplicates(subset=["Registration ID"], keep="first")
    elif "NEET Roll No" in master_df.columns:
        master_df = master_df.drop_duplicates(subset=["NEET Roll No"], keep="first")

    # Category normalization
    category_map = {
        "OC": "OC",
        "BC-A": "BC-A",
        "BC-B": "BC-B",
        "BC-C": "BC-C",
        "BC-D": "BC-D",
        "BC-E": "BC-E",
        "SC G-I": "SC G-I",
        "SC G-II": "SC G-II",
        "SC G-III": "SC G-III",
        "SC": "SC G-III",
        "ST": "ST"
    }
    master_df["Category"] = master_df["Category"].map(lambda x: category_map.get(x, x if x in category_map.values() else "OC"))

    # Area normalization
    area_map = {
        "AU": "AU",
        "SVU": "SVU",
        "APNL": "APNL",
        "NL": "APNL",
        "NON-LOCAL": "APNL",
        "NON LOCAL": "APNL"
    }
    master_df["Area"] = master_df["Area"].map(lambda x: area_map.get(x, "AU" if "AU" in str(x).upper() else ("SVU" if "SVU" in str(x).upper() else "APNL")))

    # Gender normalization
    gender_map = {
        "Female": "Female",
        "FEMALE": "Female",
        "F": "Female",
        "Male": "Male",
        "MALE": "Male",
        "M": "Male"
    }
    master_df["Gender"] = master_df["Gender"].map(lambda x: gender_map.get(x, "Male"))

    # EWS normalization
    ews_map = {"Yes": "Yes", "YES": "Yes", "Y": "Yes"}
    master_df["EWS"] = master_df["EWS"].map(lambda x: "Yes" if x in ews_map else "No")

    # Minority normalization
    minority_map = {
        "Muslim": "Muslim",
        "MUSLIM": "Muslim",
        "Christian": "Christian",
        "CHRISTIAN": "Christian",
        "JAIN": "Jain",
        "Jain": "Jain"
    }
    master_df["Minority"] = master_df["Minority"].map(lambda x: minority_map.get(x, "Non-Minority"))

    # Sort strictly by NEET Rank ascending
    master_df = master_df.sort_values(by=["NEET Rank", "NEET Score"], ascending=[True, False]).reset_index(drop=True)

    # Compute standings
    master_df["State_Merit_Rank"] = range(1, len(master_df) + 1)
    master_df["State_Category_Rank"] = master_df.groupby("Category").cumcount() + 1
    master_df["Area_Rank"] = master_df.groupby("Area").cumcount() + 1
    master_df["Area_Category_Rank"] = master_df.groupby(["Area", "Category"]).cumcount() + 1

    female_mask = master_df["Gender"] == "Female"
    master_df["Female_Area_Category_Rank"] = 0
    if female_mask.any():
        master_df.loc[female_mask, "Female_Area_Category_Rank"] = (
            master_df[female_mask].groupby(["Area", "Category"]).cumcount() + 1
        )
    master_df["Female_Area_Category_Rank"] = master_df["Female_Area_Category_Rank"].astype(int)

    total_cand = len(master_df)
    master_df["State_Percentile"] = ((total_cand - master_df["State_Merit_Rank"] + 1) / total_cand * 100).round(2)

    # Save to local bundled data directory
    os.makedirs(LOCAL_DATA_DIR, exist_ok=True)
    master_df.to_parquet(LOCAL_PARQUET_PATH, index=False)
    master_df.to_csv(LOCAL_CSV_PATH, index=False)

    return master_df


def load_merit_dataset(force_reload: bool = False) -> pd.DataFrame:
    """Load cleaned merit dataset with multiple fallback sources."""
    if not force_reload:
        if os.path.exists(LOCAL_PARQUET_PATH):
            try:
                return pd.read_parquet(LOCAL_PARQUET_PATH)
            except Exception:
                pass
        if os.path.exists(PARENT_CLEANED_PATH):
            try:
                return pd.read_parquet(PARENT_CLEANED_PATH)
            except Exception:
                pass
    return clean_and_build_dataset()


def search_candidate(query: str, df: pd.DataFrame) -> pd.DataFrame:
    """Search candidates by NEET Roll No, NEET Rank, Registration ID, or Name."""
    query = str(query).strip()
    if not query:
        return pd.DataFrame()

    if query.isdigit():
        q_num = int(query)
        res = df[(df["NEET Rank"] == q_num) | (df["NEET Roll No"].str.contains(query, na=False))]
        if not res.empty:
            return res

    q_lower = query.lower()
    res = df[
        df["Registration ID"].str.lower().str.contains(q_lower, na=False) |
        df["Name of the Candidate"].str.lower().str.contains(q_lower, na=False) |
        df["NEET Roll No"].str.contains(query, na=False)
    ]
    return res
