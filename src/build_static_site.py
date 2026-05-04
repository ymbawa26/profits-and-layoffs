from __future__ import annotations

import html
import shutil
from pathlib import Path

import duckdb
import pandas as pd

from src.config import CHARTS_DIR, DB_PATH, PROJECT_ROOT, REPORTS_DIR


PUBLIC_DIR = PROJECT_ROOT / "public"
PUBLIC_CHARTS_DIR = PUBLIC_DIR / "charts"


def fmt_pct(value: float) -> str:
    if pd.isna(value):
        return "n/a"
    return f"{value * 100:.1f}%"


def fmt_number(value: float) -> str:
    if pd.isna(value):
        return "n/a"
    return f"{value:,.0f}"


def copy_charts() -> None:
    PUBLIC_CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    for chart_path in CHARTS_DIR.glob("*.png"):
        shutil.copy2(chart_path, PUBLIC_CHARTS_DIR / chart_path.name)


def read_insights() -> list[str]:
    path = REPORTS_DIR / "key_insights.md"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.split(". ", 1)[1] for line in lines if line[:2].isdigit() and ". " in line]


def table_html(df: pd.DataFrame, columns: list[str]) -> str:
    safe = df[columns].copy()
    for col in safe.columns:
        safe[col] = safe[col].map(lambda value: "" if pd.isna(value) else html.escape(str(value)))
    header = "".join(f"<th>{html.escape(col.replace('_', ' ').title())}</th>" for col in safe.columns)
    rows = []
    for _, row in safe.iterrows():
        rows.append("<tr>" + "".join(f"<td>{row[col]}</td>" for col in safe.columns) + "</tr>")
    return f"<table><thead><tr>{header}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def build_index() -> None:
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    copy_charts()
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        stats = con.sql("SELECT * FROM v_descriptive_stats").df().iloc[0]
        joined = con.sql("SELECT * FROM layoffs_financials_joined").df()
        classification = con.sql("SELECT * FROM v_company_classification_counts").df()
    corr = pd.read_csv(REPORTS_DIR / "correlation_results.csv")
    coeffs = pd.read_csv(REPORTS_DIR / "regression_coefficients.csv")

    top_companies = (
        joined.groupby("company", as_index=False)["total_laid_off"].sum()
        .sort_values("total_laid_off", ascending=False)
        .head(8)
    )
    top_companies["total_laid_off"] = top_companies["total_laid_off"].map(fmt_number)
    corr_display = (
        corr.sort_values("p_value")
        .head(8)
        .assign(
            coefficient=lambda df: df["coefficient"].round(3),
            p_value=lambda df: df["p_value"].round(4),
        )
    )
    coeff_display = coeffs[coeffs["model"].str.startswith("Model A")].copy()
    coeff_display = coeff_display.assign(
        coefficient=lambda df: df["coefficient"].round(3),
        p_value=lambda df: df["p_value"].round(4),
    )
    class_display = classification.sort_values("workers_laid_off", ascending=False).copy()
    class_display["workers_laid_off"] = class_display["workers_laid_off"].map(fmt_number)
    insights = read_insights()
    insight_items = "\n".join(f"<li>{html.escape(item)}</li>" for item in insights[:8])

    chart_cards = [
        ("layoffs_over_time.png", "Layoff Events Over Time"),
        ("top_companies_by_layoffs.png", "Top Companies by Layoffs"),
        ("profit_margin_vs_layoffs.png", "Profit Margin vs Layoff Size"),
        ("revenue_growth_vs_layoffs.png", "Revenue Growth vs Layoff Size"),
        ("cash_vs_layoffs.png", "Cash-to-Assets vs Layoff Size"),
        ("debt_vs_layoffs.png", "Debt-to-Assets vs Layoff Size"),
        ("strategic_cutters_quadrant.png", "Strategic Cutters Quadrant"),
        ("company_classification.png", "Layoff Context Classification"),
    ]
    charts_html = "\n".join(
        f"""
        <figure class="chart-card">
          <img src="charts/{filename}" alt="{html.escape(title)}">
          <figcaption>{html.escape(title)}</figcaption>
        </figure>
        """
        for filename, title in chart_cards
    )

    content = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Profits and Layoffs</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <header class="hero">
    <p class="eyebrow">Analytics engineering portfolio project</p>
    <h1>Profits and Layoffs</h1>
    <p class="subtitle">Are public tech companies cutting workers because they have to, or are profitable firms also reducing headcount?</p>
    <div class="actions">
      <a href="https://github.com/ymbawa26/profits-and-layoffs" target="_blank" rel="noreferrer">View GitHub</a>
      <a href="#findings">Read findings</a>
    </div>
  </header>

  <main>
    <section class="kpis" aria-label="Executive summary">
      <div><span>{int(stats["matched_public_companies"]):,}</span><p>Matched public companies</p></div>
      <div><span>{int(stats["layoff_events"]):,}</span><p>Layoff events analyzed</p></div>
      <div><span>{fmt_number(stats["workers_laid_off"])}</span><p>Workers laid off in sample</p></div>
      <div><span>{fmt_pct(stats["pct_events_profitable"])}</span><p>Events from profitable firms</p></div>
    </section>

    <section id="findings" class="section">
      <div class="section-heading">
        <p class="eyebrow">Key findings</p>
        <h2>Financial weakness was not the only pattern in the sample.</h2>
      </div>
      <ol class="insights">{insight_items}</ol>
    </section>

    <section class="section">
      <div class="section-heading">
        <p class="eyebrow">Evidence</p>
        <h2>Charts generated from the DuckDB pipeline</h2>
      </div>
      <div class="chart-grid">{charts_html}</div>
    </section>

    <section class="section split">
      <div>
        <p class="eyebrow">Top layoffs</p>
        <h2>Largest matched companies by reported layoffs</h2>
        {table_html(top_companies, ["company", "total_laid_off"])}
      </div>
      <div>
        <p class="eyebrow">Classification</p>
        <h2>Layoff context categories</h2>
        {table_html(class_display, ["layoff_context_category", "event_count", "workers_laid_off"])}
      </div>
    </section>

    <section class="section">
      <div class="section-heading">
        <p class="eyebrow">Statistical results</p>
        <h2>Correlation and regression outputs</h2>
      </div>
      <div class="split">
        <div>
          <h3>Strongest correlations</h3>
          {table_html(corr_display, ["x_metric", "y_metric", "method", "coefficient", "p_value", "n"])}
        </div>
        <div>
          <h3>OLS layoff-size model</h3>
          {table_html(coeff_display, ["term", "coefficient", "p_value", "n"])}
        </div>
      </div>
    </section>

    <section class="section">
      <div class="section-heading">
        <p class="eyebrow">Methodology</p>
        <h2>Built for reproducible public-data analysis</h2>
      </div>
      <p class="body-copy">The project combines a Layoffs.fyi-style events file, manual public-company matching, and SEC Financial Statement Data Sets. SQL transformations normalize XBRL facts into company-year metrics, join layoffs to prior financials, and produce tested analysis tables. Findings are descriptive and associational, not causal claims.</p>
    </section>
  </main>
</body>
</html>
"""
    (PUBLIC_DIR / "index.html").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    build_index()

