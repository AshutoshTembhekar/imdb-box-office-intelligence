"""Baseline box-office tier classifier for the IMDb Top 1000 dataset."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.etl import clean_imdb_data, load_raw_data


def prepare_training_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, float]:
    """Filter to titles with reported Gross_USD and define the top-quartile target."""
    model_df = df.dropna(subset=["Gross_USD", "Runtime_Min", "Released_Year"]).copy()
    model_df["Overview"] = model_df["Overview"].fillna("")
    model_df["Certificate"] = model_df["Certificate"].fillna("Unrated")
    model_df["Primary_Genre"] = model_df["Primary_Genre"].fillna("Unknown")

    threshold = float(model_df["Gross_USD"].quantile(0.75))
    y = (model_df["Gross_USD"] >= threshold).astype(int)

    features = model_df[
        ["Runtime_Min", "Released_Year", "Certificate", "Primary_Genre", "Overview"]
    ].copy()
    features["Runtime_Min"] = features["Runtime_Min"].astype(float)
    features["Released_Year"] = features["Released_Year"].astype(float)
    return features, y, threshold


def build_pipeline() -> Pipeline:
    """Create a scikit-learn pipeline combining tabular metadata and Overview TF-IDF."""
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), ["Runtime_Min", "Released_Year"]),
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["Certificate", "Primary_Genre"]),
            (
                "txt",
                TfidfVectorizer(stop_words="english", max_features=300, ngram_range=(1, 2)),
                "Overview",
            ),
        ]
    )

    return Pipeline(
        steps=[
            ("preprocess", preprocessor),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        ]
    )


def run_model(
    input_csv: str | Path = "data/imdb_top_1000.csv",
    output_dir: str | Path = "outputs",
) -> dict[str, object]:
    """Evaluate 5-fold stratified CV performance and save metrics JSON."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    df = clean_imdb_data(load_raw_data(input_csv))
    X, y, threshold = prepare_training_frame(df)

    pipeline = build_pipeline()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    oof_probs = cross_val_predict(pipeline, X, y, cv=cv, method="predict_proba")[:, 1]
    oof_preds = (oof_probs >= 0.5).astype(int)

    roc_auc = float(roc_auc_score(y, oof_probs))
    report = classification_report(y, oof_preds, output_dict=True, zero_division=0)

    metrics: dict[str, object] = {
        "n_samples": len(X),
        "positive_class_rate": round(float(np.mean(y)), 4),
        "top_quartile_gross_threshold_usd": round(threshold, 2),
        "cv_roc_auc": round(roc_auc, 4),
        "classification_report": report,
    }

    metrics_file = out_path / "model_metrics.json"
    metrics_file.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(f"Samples with Gross_USD: {len(X)} | Top-quartile threshold: ${threshold:,.0f}")
    print(f"5-fold CV ROC-AUC: {roc_auc:.4f}")
    print(f"Saved metrics to {metrics_file}")
    return metrics


if __name__ == "__main__":
    run_model()