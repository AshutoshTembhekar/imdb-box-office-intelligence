"""Unit tests for the IMDb Top 1000 ETL pipeline."""

from __future__ import annotations

import pandas as pd
import pytest

from src.etl import clean_imdb_data, load_raw_data


@pytest.fixture
def sample_raw_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Series_Title": "The Shawshank Redemption",
                "Released_Year": "1994",
                "Certificate": "A",
                "Runtime": "142 min",
                "Genre": "Drama",
                "IMDB_Rating": 9.3,
                "Overview": "Two imprisoned men bond over a number of years.",
                "Meta_score": 80.0,
                "Director": "Frank Darabont",
                "Star1": "Tim Robbins",
                "Star2": "Morgan Freeman",
                "Star3": "Bob Gunton",
                "Star4": "William Sadler",
                "No_of_Votes": 2343110,
                "Gross": "28,341,469",
            },
            {
                "Series_Title": "Apollo 13",
                "Released_Year": "PG",  # Known sentinel anomaly in Kaggle CSV
                "Certificate": None,
                "Runtime": "140 min",
                "Genre": "Adventure, Drama, History",
                "IMDB_Rating": 7.6,
                "Overview": "NASA must devise a strategy to return Apollo 13 to Earth.",
                "Meta_score": 77.0,
                "Director": "Ron Howard",
                "Star1": "Tom Hanks",
                "Star2": "Bill Paxton",
                "Star3": "Kevin Bacon",
                "Star4": "Gary Sinise",
                "No_of_Votes": 269197,
                "Gross": "173,837,933",
            },
            {
                "Series_Title": "No Gross Title",
                "Released_Year": "2020",
                "Certificate": "",
                "Runtime": "115 min",
                "Genre": "Action, Sci-Fi",
                "IMDB_Rating": 8.0,
                "Overview": "A test film missing box office revenue.",
                "Meta_score": None,
                "Director": "Test Director",
                "Star1": "Actor A",
                "Star2": "Actor B",
                "Star3": "Actor C",
                "Star4": "Actor D",
                "No_of_Votes": 10000,
                "Gross": None,
            },
        ]
    )


def test_clean_imdb_data_parses_types(sample_raw_df: pd.DataFrame) -> None:
    clean = clean_imdb_data(sample_raw_df)

    assert len(clean) == 3
    assert clean.loc[0, "Runtime_Min"] == 142
    assert clean.loc[0, "Gross_USD"] == pytest.approx(28341469.0)
    assert clean.loc[0, "Decade"] == 1990
    assert clean.loc[0, "Primary_Genre"] == "Drama"
    assert clean.loc[0, "Has_Gross"] == True


def test_apollo_13_sentinel_year_fixed(sample_raw_df: pd.DataFrame) -> None:
    clean = clean_imdb_data(sample_raw_df)
    apollo = clean[clean["Series_Title"] == "Apollo 13"].iloc[0]

    assert apollo["Released_Year"] == 1995
    assert apollo["Decade"] == 1990
    assert apollo["Certificate"] == "Unrated"
    assert apollo["Genre_List"] == ["Adventure", "Drama", "History"]


def test_missing_gross_flagged_transparently(sample_raw_df: pd.DataFrame) -> None:
    clean = clean_imdb_data(sample_raw_df)
    no_gross = clean[clean["Series_Title"] == "No Gross Title"].iloc[0]

    assert pd.isna(no_gross["Gross_USD"])
    assert no_gross["Has_Gross"] == False
    assert no_gross["Certificate"] == "Unrated"


def test_load_raw_data_missing_file() -> None:
    with pytest.raises(FileNotFoundError):
        load_raw_data("data/does_not_exist.csv")