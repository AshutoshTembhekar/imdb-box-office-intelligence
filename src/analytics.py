"""Statistical and content analytics module for the IMDb Top 1000 dataset."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.feature_extraction.text import TfidfVectorizer

from src.etl import clean_imdb_data, load_raw_data


def compute_bayesian_ratings(df: pd.DataFrame, quantile_m: float = 0.25) -> pd.DataFrame:
    """Compute IMDb-style Bayesian weighted ratings to shrink low-vote variance."""
    out = df.copy()
    votes = pd.to_numeric(out["No_of_Votes"], errors="coerce").fillna(0.0)
    ratings = pd.to_numeric(out["IMDB_Rating"], errors="coerce")

    c_mean = float(ratings.mean())
    m_threshold = float(votes.quantile(quantile_m))
    denom = votes + m_threshold

    out["Bayesian_Rating"] = np.where(
        denom > 0,
        ((votes * ratings) + (m_threshold * c_mean)) / denom,
        c_mean,
    )
    return out


def build_genre_roi_table(df: pd.DataFrame, min_titles: int = 10) -> pd.DataFrame:
    """Aggregate ratings, votes, and box-office gross by primary genre."""
    grouped = (
        df.groupby("Primary_Genre", dropna=True)
        .agg(
            titles=("Series_Title", "count"),
            avg_rating=("IMDB_Rating", "mean"),
            avg_bayesian=("Bayesian_Rating", "mean"),
            median_votes=("No_of_Votes", "median"),
            gross_coverage=("Has_Gross", "mean"),
            median_gross_usd=("Gross_USD", "median"),
        )
        .reset_index()
    )
    filtered = grouped[grouped["titles"] >= min_titles].copy()
    return filtered.sort_values(["median_gross_usd", "avg_bayesian"], ascending=[False, False])


def build_director_roi_table(df: pd.DataFrame, min_titles: int = 5) -> pd.DataFrame:
    """Rank directors with at least `min_titles` entries by Bayesian rating and gross."""
    grouped = (
        df.groupby("Director", dropna=True)
        .agg(
            titles=("Series_Title", "count"),
            avg_rating=("IMDB_Rating", "mean"),
            avg_bayesian=("Bayesian_Rating", "mean"),
            total_votes=("No_of_Votes", "sum"),
            median_gross_usd=("Gross_USD", "median"),
        )
        .reset_index()
    )
    filtered = grouped[grouped["titles"] >= min_titles].copy()
    return filtered.sort_values(["avg_bayesian", "total_votes"], ascending=[False, False])


def run_hypothesis_tests(df: pd.DataFrame) -> dict[str, dict[str, float | int | None]]:
    """Run non-parametric tests for decade rating shifts and gross-vs-rating separation."""
    results: dict[str, dict[str, float | int | None]] = {}

    decade_groups = [
        grp["IMDB_Rating"].dropna().to_numpy(dtype=float)
        for _, grp in df.groupby("Decade")
        if len(grp["IMDB_Rating"].dropna()) >= 5
    ]
    if len(decade_groups) >= 2:
        kw_stat, kw_p = stats.kruskal(*decade_groups)
        results["decade_rating_kruskal"] = {
            "groups": len(decade_groups),
            "statistic": float(kw_stat),
            "p_value": float(kw_p),
        }
    else:
        results["decade_rating_kruskal"] = {"groups": len(decade_groups), "statistic": None, "p_value": None}

    gross_df = df.dropna(subset=["Gross_USD", "IMDB_Rating"])
    if len(gross_df) >= 10:
        median_gross = gross_df["Gross_USD"].median()
        high_gross = gross_df[gross_df["Gross_USD"] >= median_gross]["IMDB_Rating"]
        low_gross = gross_df[gross_df["Gross_USD"] < median_gross]["IMDB_Rating"]
        mw_stat, mw_p = stats.mannwhitneyu(high_gross, low_gross, alternative="two-sided")
        results["gross_split_rating_mannwhitney"] = {
            "high_gross_median_rating": float(high_gross.median()),
            "low_gross_median_rating": float(low_gross.median()),
            "statistic": float(mw_stat),
            "p_value": float(mw_p),
        }

    return results


def top_overview_terms_by_tier(df: pd.DataFrame, top_n: int = 8) -> dict[str, list[str]]:
    """Extract representative TF-IDF terms for top-quartile vs. bottom-quartile rated films."""
    valid = df.dropna(subset=["Overview", "IMDB_Rating"]).copy()
    if len(valid) < 8:
        return {"high_rated": [], "lower_rated": []}

    q75 = valid["IMDB_Rating"].quantile(0.75)
    q25 = valid["IMDB_Rating"].quantile(0.25)

    high_docs = [" ".join(valid[valid["IMDB_Rating"] >= q75]["Overview"].astype(str))]
    low_docs = [" ".join(valid[valid["IMDB_Rating"] <= q25]["Overview"].astype(str))]

    vec = TfidfVectorizer(stop_words="english", max_features=2000, ngram_range=(1, 2))
    matrix = vec.fit_transform([high_docs[0], low_docs[0]]).toarray()
    terms = np.array(vec.get_feature_names_out())

    high_idx = np.argsort(matrix[0])[::-1][:top_n]
    low_idx = np.argsort(matrix[1])[::-1][:top_n]

    return {
        "high_rated": terms[high_idx].tolist(),
        "lower_rated": terms[low_idx].tolist(),
    }


def run_analytics(
    input_csv: str | Path = "data/imdb_top_1000.csv",
    output_dir: str | Path = "outputs",
) -> None:
    """Run all analytics tables and save CSV summaries."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    df = clean_imdb_data(load_raw_data(input_csv))
    df = compute_bayesian_ratings(df)

    genre_roi = build_genre_roi_table(df)
    director_roi = build_director_roi_table(df)
    tests = run_hypothesis_tests(df)
    terms = top_overview_terms_by_tier(df)

    df.to_parquet(out_path / "imdb_enriched.parquet", index=False)
    genre_roi.to_csv(out_path / "genre_roi.csv", index=False)
    director_roi.to_csv(out_path / "director_roi.csv", index=False)

    print(f"Saved enriched dataset ({len(df)} rows) to {out_path}")
    print("\nTop Genres by Median Gross:")
    print(genre_roi.head(5).to_string(index=False))
    print("\nHypothesis Tests:")
    for name, payload in tests.items():
        print(f"  {name}: {payload}")
    print(f"\nOverview TF-IDF themes (high): {', '.join(terms['high_rated'])}")


if __name__ == "__main__":
    run_analytics()