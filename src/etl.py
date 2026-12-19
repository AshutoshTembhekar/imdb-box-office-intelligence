"""ETL and schema validation pipeline for the IMDb Top 1000 dataset."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = [
    "Series_Title",
    "Released_Year",
    "Certificate",
    "Runtime",
    "Genre",
    "IMDB_Rating",
    "Overview",
    "Meta_score",
    "Director",
    "Star1",
    "Star2",
    "Star3",
    "Star4",
    "No_of_Votes",
    "Gross",
]

# Known anomaly in Kaggle's imdb_top_1000.csv: Apollo 13 has "PG" in Released_Year
KNOWN_YEAR_FIXES = {
    "Apollo 13": 1995,
}


def load_raw_data(filepath: str | Path) -> pd.DataFrame:
    """Load raw CSV and verify all required columns exist."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at: {path}")

    df = pd.read_csv(path)
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    return df


def clean_imdb_data(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Clean types, patch known sentinel anomalies, and engineer core features."""
    df = raw_df.copy()

    # 1. Strip whitespace from string columns
    obj_cols = df.select_dtypes(include=["object", "string"]).columns
    for col in obj_cols:
        df[col] = df[col].astype("string").str.strip()

    # 2. Fix Released_Year sentinel anomalies (e.g., "PG" for Apollo 13)
    for title, year in KNOWN_YEAR_FIXES.items():
        mask = df["Series_Title"] == title
        df.loc[mask, "Released_Year"] = str(year)

    df["Released_Year"] = pd.to_numeric(df["Released_Year"], errors="coerce").astype("Int64")

    # 3. Parse Runtime ("142 min" -> 142)
    df["Runtime_Min"] = (
        df["Runtime"].str.replace(r"[^\d]", "", regex=True).replace("", pd.NA)
    )
    df["Runtime_Min"] = pd.to_numeric(df["Runtime_Min"], errors="coerce").astype("Int64")

    # 4. Parse Gross ("28,341,469" -> 28341469.0)
    df["Gross_USD"] = (
        df["Gross"].str.replace(r"[$,]", "", regex=True).replace("", pd.NA)
    )
    df["Gross_USD"] = pd.to_numeric(df["Gross_USD"], errors="coerce")

    # 5. Enforce numeric types on core metrics
    df["IMDB_Rating"] = pd.to_numeric(df["IMDB_Rating"], errors="coerce")
    df["Meta_score"] = pd.to_numeric(df["Meta_score"], errors="coerce")
    df["No_of_Votes"] = pd.to_numeric(df["No_of_Votes"], errors="coerce").astype("Int64")

    # 6. Standardize missing Certificates
    df["Certificate"] = df["Certificate"].fillna("Unrated").replace("", "Unrated")

    # 7. Feature Engineering
    df["Decade"] = ((df["Released_Year"] // 10) * 10).astype("Int64")
    df["Primary_Genre"] = df["Genre"].str.split(",").str[0].str.strip()
    df["Genre_List"] = df["Genre"].apply(
        lambda x: [g.strip() for g in str(x).split(",")] if pd.notna(x) else []
    )
    df["Has_Gross"] = df["Gross_USD"].notna()

    # Drop exact duplicates on Title + Released_Year if any
    df = df.drop_duplicates(subset=["Series_Title", "Released_Year"]).reset_index(drop=True)

    return df


def run_etl(
    input_path: str | Path = "data/imdb_top_1000.csv",
    output_path: str | Path = "data/processed/imdb_clean.parquet",
) -> pd.DataFrame:
    """Execute full ETL pipeline and persist cleaned dataset."""
    raw_df = load_raw_data(input_path)
    clean_df = clean_imdb_data(raw_df)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_parquet(out, index=False)
    return clean_df


if __name__ == "__main__":
    result = run_etl()
    print(
        f"ETL complete: {len(result)} rows | "
        f"{result['Has_Gross'].sum()} with Gross USD | "
        f"Years: {result['Released_Year'].min()}-{result['Released_Year'].max()}"
    )