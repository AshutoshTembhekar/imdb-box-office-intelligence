# 🎬 IMDb Box-Office Intelligence

[![Live Dashboard](https://img.shields.io/badge/📈_Live_Interactive_Dashboard-open-38bdf8?style=for-the-badge)](https://ashutoshtembhekar.github.io/imdb-box-office-intelligence/)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)
![Lint](https://img.shields.io/badge/lint-ruff-D7FF64)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 👋 About

An end-to-end analytics project on the Kaggle **IMDb Top 1000** dataset: a validated ETL pipeline, statistical analysis, a box-office tier classifier, an **interactive dashboard**, and a containerised, tested workflow.

> 🖱️ **Try it:** open the [**interactive dashboard**](https://ashutoshtembhekar.github.io/imdb-box-office-intelligence/). Toggle genres between *median gross* and *Bayesian rating*, compare top directors, read the model KPIs, and switch between **light and dark mode**. The dashboard is a single file, [`docs/index.html`](docs/index.html), so you can also open it locally in any browser.

> [!TIP]
> **See the dashboard in both themes.** Click a screenshot to open the live version.
>
> | 🌙 Dark mode | ☀️ Light mode |
> |:---:|:---:|
> | [<img src="docs/dashboard-dark.png" alt="Dashboard in dark mode" width="420">](https://ashutoshtembhekar.github.io/imdb-box-office-intelligence/) | [<img src="docs/dashboard-light.png" alt="Dashboard in light mode" width="420">](https://ashutoshtembhekar.github.io/imdb-box-office-intelligence/) |

**Explore this README** (click to expand):

<details>
<summary><b>🔎 What's inside the dashboard?</b></summary>

```mermaid
flowchart LR
    D[📈 Interactive Dashboard] --> TH[☀️/🌙 Light / dark toggle]
    D --> K[4 KPI cards<br/>titles · ROC-AUC · threshold · class rate]
    D --> G[Genre chart<br/>toggle gross ↔ Bayesian]
    D --> R[Top directors chart]
    D --> T[Genre ROI table]
```

Built by [`src/dashboard.py`](src/dashboard.py) with Chart.js. No server or build step needed.

</details>

<details>
<summary><b>🎯 Key results at a glance</b></summary>

| | |
|---|---|
| Titles analysed | 1,000 (831 with reported gross) |
| Top genre by median gross | Animation (~$75.1M) |
| Top-rated director (min 5 films) | Christopher Nolan |
| Ratings across decades | Significant shift (Kruskal-Wallis, p ≈ 1.7e-5) |
| Box-office tier model | 5-fold CV ROC-AUC **0.771** |

</details>

<details>
<summary><b>🚀 Quick start</b></summary>

```bash
docker compose run --rm imdb-analytics     # run the pipeline
python -m src.dashboard                    # build docs/index.html
```

</details>

<details>
<summary><b>🧭 Jump to a section</b></summary>

[Pipeline](#-pipeline-overview) · [ETL](#-etl-srcetlpy) · [Analytics](#-analytics-srcanalyticspy) · [Model](#-model-srcmodelpy) · [Dashboard](#-interactive-dashboard-srcdashboardpy) · [Run it](#-run-it) · [Tests](#-tests) · [Limitations](#️-limitations)

</details>

```mermaid
mindmap
  root((IMDb Box-Office Intelligence))
    ETL
      Schema validation
      Type parsing
      Anomaly patching
      Feature engineering
    Analytics
      Bayesian ratings
      Genre table
      Director table
      Kruskal-Wallis
      Mann-Whitney U
      TF-IDF themes
    Model
      Logistic regression
      TF-IDF + metadata
      5-fold stratified CV
    Dashboard
      Standalone HTML
      Chart.js charts
      KPI cards
    Engineering
      Docker
      docker-compose
      pytest
      ruff
```

---

## 🧭 Pipeline Overview

```mermaid
flowchart LR
    A[(imdb_top_1000.csv)] --> B[etl.py<br/>validate + clean]
    B --> C[(imdb_clean.parquet)]
    B --> D[analytics.py]
    B --> E[model.py]
    D --> F[(imdb_enriched.parquet)]
    D --> G[(genre_roi.csv)]
    D --> H[(director_roi.csv)]
    D --> I[/Hypothesis tests<br/>+ TF-IDF themes/]
    E --> J[(model_metrics.json)]
    G --> K[dashboard.py]
    H --> K
    J --> K
    K --> L[(docs/index.html)]

    style A fill:#fde68a,stroke:#b45309
    style C fill:#bbf7d0,stroke:#15803d
    style F fill:#bbf7d0,stroke:#15803d
    style G fill:#bbf7d0,stroke:#15803d
    style H fill:#bbf7d0,stroke:#15803d
    style J fill:#bbf7d0,stroke:#15803d
    style L fill:#bfdbfe,stroke:#1d4ed8
```

---

## 🧹 ETL (`src/etl.py`)

```mermaid
flowchart TD
    A[Load CSV] --> B{File exists?}
    B -- No --> X[FileNotFoundError]
    B -- Yes --> C{All 15 required<br/>columns present?}
    C -- No --> Y[ValueError]
    C -- Yes --> D[Strip whitespace]
    D --> E[Patch sentinel year<br/>Apollo 13: 'PG' → 1995]
    E --> F[Parse Runtime<br/>'142 min' → 142]
    F --> G[Parse Gross<br/>'28,341,469' → float]
    G --> H[Coerce numeric metrics<br/>Rating, Meta_score, Votes]
    H --> I[Missing Certificate → 'Unrated']
    I --> J[Engineer features<br/>Decade, Primary_Genre,<br/>Genre_List, Has_Gross]
    J --> K[Drop duplicates<br/>Title + Year]
    K --> L[(Clean DataFrame)]
```

**Result:** 1,000 titles · 831 with reported gross · years 1920–2020.

> Missing gross is **flagged, not imputed** (`Has_Gross`), so downstream analysis stays transparent about coverage.

---

## 📊 Analytics (`src/analytics.py`)

```mermaid
flowchart LR
    subgraph Inputs
        R[IMDB_Rating]
        V[No_of_Votes]
    end
    R --> W
    V --> W
    W["Bayesian rating<br/>(v·R + m·C) / (v + m)<br/>m = 25th pct of votes<br/>C = mean rating"]
    W --> G[Genre table<br/>min 10 titles]
    W --> D[Director table<br/>min 5 titles]
    W --> T1[Kruskal-Wallis<br/>rating ~ decade]
    W --> T2[Mann-Whitney U<br/>high vs low gross]
    W --> T3[TF-IDF<br/>top vs bottom quartile<br/>overview terms]
```

### Findings

```mermaid
xychart-beta
    title "Median Gross by Primary Genre (USD millions)"
    x-axis [Animation, Action, Horror, Biography, Adventure]
    y-axis "Median gross ($M)" 0 --> 90
    bar [75.1, 66.2, 51.5, 46.8, 44.8]
```

```mermaid
flowchart LR
    Q1{Do ratings differ<br/>across decades?}
    Q1 -->|"Kruskal-Wallis<br/>H = 39.9, p ≈ 1.7e-5"| A1[✅ Yes, significant shift]
    Q2{Do high-grossing films<br/>rate higher?}
    Q2 -->|"Mann-Whitney U<br/>median 7.9 vs 7.9, p ≈ 0.053"| A2[❌ No clear separation]
```

| Question | Test | Result |
|---|---|---|
| Ratings shift by decade? | Kruskal-Wallis (11 decades) | Significant (p ≈ 1.7e-5) |
| Do blockbusters rate higher? | Mann-Whitney U | Not significant at 5% (p ≈ 0.053), both medians 7.9 |
| Top-director ranking | Bayesian rating, min 5 titles | Christopher Nolan leads (8 films, avg Bayesian 8.45) |

---

## 🤖 Model (`src/model.py`)

**Task:** predict whether a film lands in the **top quartile of gross** (≥ $80.75M).

```mermaid
flowchart LR
    subgraph Features
        N[Runtime, Released_Year<br/>StandardScaler]
        C[Certificate, Primary_Genre<br/>OneHotEncoder]
        T[Overview<br/>TF-IDF, 300 features, 1-2 grams]
    end
    N --> P[ColumnTransformer]
    C --> P
    T --> P
    P --> L[Logistic Regression<br/>class_weight = balanced]
    L --> CV[5-fold Stratified CV<br/>out-of-fold predictions]
    CV --> M[(model_metrics.json)]
```

```mermaid
pie showData
    title Class balance (831 titles with gross)
    "Top quartile (positive)" : 208
    "Rest" : 623
```

| Metric | Value |
|---|---|
| Samples | 831 |
| Positive rate | 25.0% |
| CV ROC-AUC | **0.771** |
| Accuracy | 0.698 |
| Precision (top quartile) | 0.430 |
| Recall (top quartile) | 0.630 |
| F1 (top quartile) | 0.511 |

This is a **baseline**: it uses only metadata and plot text, with out-of-fold scoring to avoid leakage. Votes and ratings are deliberately excluded as features.

---

## 📈 Interactive Dashboard (`src/dashboard.py`)

A single self-contained HTML file (`docs/index.html`) built from the pipeline outputs. No server or build step: open it in a browser or host it on GitHub Pages.

```mermaid
flowchart LR
    G[(genre_roi.csv)] --> D[dashboard.py<br/>embed data as JSON]
    R[(director_roi.csv)] --> D
    M[(model_metrics.json)] --> D
    D --> H[(docs/index.html)]
    H --> K[4 KPI cards]
    H --> C1[Genre bar chart<br/>toggle: gross / Bayesian]
    H --> C2[Top-8 directors<br/>horizontal bars]
    H --> T[Genre ROI table]
    H --> TH[Light / dark theme toggle]
```

```mermaid
flowchart TD
    subgraph KPI cards
        K1[Modeled titles: 831]
        K2[5-fold CV ROC-AUC: 0.7708]
        K3[Top-quartile gross: $80.75M]
        K4[Positive class rate: 0.2503]
    end
    subgraph Charts
        C1[Genres: median gross ↔ Bayesian rating]
        C2[Directors: Bayesian rating, axis 7.0 to 9.2]
    end
```

```bash
python -m src.dashboard      # writes docs/index.html
```

The theme follows the visitor's system setting on first load, then remembers their choice with the **☀️ Light / 🌙 Dark** toggle. Charts, axes and KPI text switch with it.

> **Live demo:** [ashutoshtembhekar.github.io/imdb-box-office-intelligence](https://ashutoshtembhekar.github.io/imdb-box-office-intelligence/)
>
> The dashboard reads `outputs/`, so run the pipeline first. If `model_metrics.json` is missing, the KPI cards show `N/A`.

---

## 🐳 Run It

```mermaid
flowchart LR
    subgraph docker-compose
        S1[imdb-analytics<br/>etl → analytics → model]
        S2[tests<br/>ruff check → pytest]
    end
    D1[(./data)] --> S1
    S1 --> O1[(./outputs)]
```

```bash
# Run the full pipeline (writes to ./outputs)
docker compose run --rm imdb-analytics

# Lint + test
docker compose run --rm tests
```

Without Docker:

```bash
pip install -r requirements.txt
python -m src.etl
python -m src.analytics
python -m src.model
python -m src.dashboard
pytest -v
```

> Place `imdb_top_1000.csv` in `data/` first (Kaggle: *IMDB Dataset of Top 1000 Movies and TV Shows*).

---

## ✅ Tests

```mermaid
flowchart LR
    T[test_etl.py<br/>4 tests] --> A[Type parsing<br/>runtime, gross, decade, genre]
    T --> B[Apollo 13 sentinel year fixed]
    T --> C[Missing gross flagged as Has_Gross = False]
    T --> D[Missing file raises FileNotFoundError]
```

---

## 🗂️ Project Structure

```mermaid
flowchart TD
    root[imdb-box-office-intelligence/]
    root --> src[src/]
    src --> s0[__init__.py]
    src --> s1[etl.py]
    src --> s2[analytics.py]
    src --> s3[model.py]
    src --> s4[dashboard.py]
    root --> tests[tests/]
    tests --> t1[test_etl.py]
    root --> data[data/<br/>imdb_top_1000.csv]
    root --> docs[docs/<br/>index.html]
    root --> out[outputs/<br/>parquet · csv · json]
    root --> f1[Dockerfile]
    root --> f2[docker-compose.yml]
    root --> f3[requirements.txt]
```

---

## 🛠️ Tech Stack

```mermaid
flowchart LR
    Python --> pandas & numpy & scipy & scikit-learn
    pandas --> pyarrow
    Python --> pytest & ruff
    Python --> Chart.js
    Python --> Docker
```

---

## ⚠️ Limitations

```mermaid
flowchart TD
    L[Limitations] --> L1[Top 1000 only:<br/>survivorship bias toward well-rated films]
    L --> L2[Gross not inflation-adjusted<br/>nor budget-normalised]
    L --> L3[Gross missing for 169 titles]
    L --> L4[Primary genre only<br/>ignores multi-genre overlap]
```

## 🔭 Next Steps

```mermaid
flowchart LR
    A[Today] --> B[Inflation-adjust gross]
    B --> C[Add budget data → true ROI]
    C --> D[Gradient boosting + SHAP]
    D --> E[Host dashboard on GitHub Pages]
```

---

## 📄 License

This project is released under the [MIT License](LICENSE). You are free to use, modify and distribute it, provided the copyright notice is kept.

---

## 👤 Author

**Ashutosh Tembhekar**: Data Analytics Portfolio

[GitHub](https://github.com/AshutoshTembhekar) | [LinkedIn](https://www.linkedin.com/in/ashutoshtembhekar/)