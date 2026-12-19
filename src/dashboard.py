"""Generate a self-contained interactive HTML dashboard from pipeline outputs."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _load_json_safe(path: Path) -> dict[str, object]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _load_csv_safe(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    df = pd.read_csv(path)
    return df.to_dict(orient="records")


def build_dashboard_html(
    genre_rows: list[dict[str, object]],
    director_rows: list[dict[str, object]],
    metrics: dict[str, object],
) -> str:
    """Render standalone HTML with embedded JSON data and interactive Chart.js views."""
    payload = {
        "genres": genre_rows[:12],
        "directors": director_rows[:12],
        "metrics": metrics,
    }
    data_json = json.dumps(payload).replace("</", "<\\/")

    n_samples = metrics.get("n_samples", "N/A")
    roc_auc = metrics.get("cv_roc_auc", "N/A")
    threshold = metrics.get("top_quartile_gross_threshold_usd", "N/A")
    pos_rate = metrics.get("positive_class_rate", "N/A")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>IMDb Box Office &amp; Rating Dynamics — Dashboard</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
  <style>
    :root {{
      --bg: #0f172a;
      --panel: #1e293b;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --accent2: #f59e0b;
      --border: #334155;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 24px;
    }}
    .wrap {{ max-width: 1160px; margin: 0 auto; }}
    h1 {{ margin: 0 0 6px; font-size: 1.65rem; }}
    .sub {{ color: var(--muted); margin: 0 0 22px; font-size: 0.95rem; }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 14px;
      margin-bottom: 22px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px;
    }}
    .kpi-label {{ color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi-val {{ font-size: 1.45rem; font-weight: 700; margin-top: 6px; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(460px, 1fr));
      gap: 18px;
      margin-bottom: 22px;
    }}
    .controls {{ display: flex; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }}
    button {{
      background: #0f172a;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 6px 12px;
      cursor: pointer;
      font-size: 0.85rem;
    }}
    button.active {{ border-color: var(--accent); color: var(--accent); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
    th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ color: var(--muted); font-weight: 600; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>IMDb Box Office &amp; Rating Dynamics</h1>
    <p class="sub">Interactive summary generated from pipeline outputs (Bayesian ROI, director benchmarks, and 5-fold CV baseline).</p>

    <div class="kpis">
      <div class="card"><div class="kpi-label">Modeled Titles</div><div class="kpi-val">{n_samples}</div></div>
      <div class="card"><div class="kpi-label">5-Fold CV ROC-AUC</div><div class="kpi-val">{roc_auc}</div></div>
      <div class="card"><div class="kpi-label">Top-Quartile Gross ($)</div><div class="kpi-val">{threshold}</div></div>
      <div class="card"><div class="kpi-label">Positive Class Rate</div><div class="kpi-val">{pos_rate}</div></div>
    </div>

    <div class="grid">
      <div class="card">
        <div class="controls">
          <button id="btn-gross" class="active" type="button">Median Gross ($)</button>
          <button id="btn-bayes" type="button">Bayesian Rating</button>
        </div>
        <canvas id="genreChart" height="220"></canvas>
      </div>
      <div class="card">
        <h3 style="margin:0 0 12px;font-size:1rem;">Top Directors (Bayesian Rating)</h3>
        <canvas id="directorChart" height="220"></canvas>
      </div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px;font-size:1rem;">Genre ROI Breakdown</h3>
      <table>
        <thead>
          <tr>
            <th>Primary Genre</th>
            <th>Titles</th>
            <th>Bayesian Rating</th>
            <th>Median Gross (USD)</th>
          </tr>
        </thead>
        <tbody id="genreTableBody"></tbody>
      </table>
    </div>
  </div>

  <script>
    const DATA = {data_json};

    const tbody = document.getElementById("genreTableBody");
    for (const row of DATA.genres) {{
      const tr = document.createElement("tr");
      const gross = row.median_gross_usd != null ? Number(row.median_gross_usd).toLocaleString() : "N/A";
      const bayes = row.avg_bayesian != null ? Number(row.avg_bayesian).toFixed(3) : "N/A";
      tr.innerHTML = `<td>${{row.Primary_Genre ?? ""}}</td><td>${{row.titles ?? ""}}</td><td>${{bayes}}</td><td>${{gross}}</td>`;
      tbody.appendChild(tr);
    }}

    const genreCtx = document.getElementById("genreChart");
    let mode = "gross";
    const genreChart = new Chart(genreCtx, {{
      type: "bar",
      data: {{
        labels: DATA.genres.map(r => r.Primary_Genre),
        datasets: [{{
          label: "Median Gross (USD)",
          data: DATA.genres.map(r => Number(r.median_gross_usd || 0)),
          backgroundColor: "#38bdf8",
          borderRadius: 6
        }}]
      }},
      options: {{ responsive: true, plugins: {{ legend: {{ display: false }} }} }}
    }});

    function setGenreMode(nextMode) {{
      mode = nextMode;
      document.getElementById("btn-gross").classList.toggle("active", mode === "gross");
      document.getElementById("btn-bayes").classList.toggle("active", mode === "bayes");
      genreChart.data.datasets[0].label = mode === "gross" ? "Median Gross (USD)" : "Bayesian Rating";
      genreChart.data.datasets[0].backgroundColor = mode === "gross" ? "#38bdf8" : "#f59e0b";
      genreChart.data.datasets[0].data = DATA.genres.map(r =>
        mode === "gross" ? Number(r.median_gross_usd || 0) : Number(r.avg_bayesian || 0)
      );
      genreChart.update();
    }}
    document.getElementById("btn-gross").addEventListener("click", () => setGenreMode("gross"));
    document.getElementById("btn-bayes").addEventListener("click", () => setGenreMode("bayes"));

    new Chart(document.getElementById("directorChart"), {{
      type: "bar",
      data: {{
        labels: DATA.directors.slice(0, 8).map(r => r.Director),
        datasets: [{{
          label: "Bayesian Rating",
          data: DATA.directors.slice(0, 8).map(r => Number(r.avg_bayesian || 0)),
          backgroundColor: "#f59e0b",
          borderRadius: 6
        }}]
      }},
      options: {{
        indexAxis: "y",
        responsive: true,
        plugins: {{ legend: {{ display: false }} }},
        scales: {{ x: {{ min: 7.0, max: 9.2 }} }}
      }}
    }});
  </script>
</body>
</html>
"""


def run_dashboard(
    outputs_dir: str | Path = "outputs",
    output_html: str | Path = "docs/index.html",
) -> Path:
    """Build and write the standalone HTML dashboard."""
    out_dir = Path(outputs_dir)
    genres = _load_csv_safe(out_dir / "genre_roi.csv")
    directors = _load_csv_safe(out_dir / "director_roi.csv")
    metrics = _load_json_safe(out_dir / "model_metrics.json")

    html = build_dashboard_html(genres, directors, metrics)
    target = Path(output_html)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")
    print(f"Wrote dashboard to {target}")
    return target


if __name__ == "__main__":
    run_dashboard()