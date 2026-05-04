from __future__ import annotations

import logging
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from src.config import CHARTS_DIR, DB_PATH, REPORTS_DIR, ensure_directories

os.environ.setdefault("MPLCONFIGDIR", str(CHARTS_DIR / ".matplotlib"))
os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

LOGGER = logging.getLogger(__name__)
ACCENT = "#2563eb"
DARK = "#111827"
MUTED = "#6b7280"
SECONDARY = "#f97316"


def _style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#d1d5db",
            "axes.labelcolor": DARK,
            "xtick.color": DARK,
            "ytick.color": DARK,
            "text.color": DARK,
            "font.size": 10,
            "axes.titleweight": "bold",
            "axes.grid": True,
            "grid.color": "#e5e7eb",
            "grid.linewidth": 0.7,
        }
    )


def _save(fig: plt.Figure, filename: str) -> None:
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / filename, dpi=180, bbox_inches="tight")
    plt.close(fig)


def _label_outliers(ax, df: pd.DataFrame, x: str, y: str, label: str, n: int = 4) -> None:
    sample = df.dropna(subset=[x, y]).sort_values(y, ascending=False).head(n)
    for _, row in sample.iterrows():
        ax.annotate(row[label], (row[x], row[y]), xytext=(5, 5), textcoords="offset points", fontsize=8)


def generate_all(db_path: Path = DB_PATH) -> None:
    ensure_directories()
    _style()
    with duckdb.connect(str(db_path)) as con:
        joined = con.sql("SELECT * FROM layoffs_financials_joined").df()
        classification = con.sql("SELECT * FROM v_company_classification_counts").df()
    corr = pd.read_csv(REPORTS_DIR / "correlation_results.csv")
    coeffs_path = REPORTS_DIR / "regression_coefficients.csv"
    coeffs = pd.read_csv(coeffs_path) if coeffs_path.exists() and coeffs_path.stat().st_size else pd.DataFrame()

    monthly = joined.assign(month=pd.to_datetime(joined["layoff_date"]).dt.to_period("M").dt.to_timestamp())
    monthly = monthly.groupby("month", as_index=False)["total_laid_off"].sum()
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.bar(monthly["month"], monthly["total_laid_off"], color=ACCENT, width=25)
    ax.set_title("Layoff Intensity Was Concentrated in Specific Months")
    ax.set_xlabel("Layoff month")
    ax.set_ylabel("Workers laid off")
    _save(fig, "layoffs_over_time.png")

    top = joined.groupby("company", as_index=False)["total_laid_off"].sum().sort_values("total_laid_off").tail(12)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.barh(top["company"], top["total_laid_off"], color=ACCENT)
    ax.set_title("Layoff Totals Were Concentrated in a Small Number of Firms")
    ax.set_xlabel("Workers laid off")
    ax.set_ylabel("")
    _save(fig, "top_companies_by_layoffs.png")

    scatter_specs = [
        ("profit_margin", "profit_margin_vs_layoffs.png", "Many Layoffs Occurred at Profitable Companies", "Profit margin"),
        ("revenue_growth_yoy", "revenue_growth_vs_layoffs.png", "Revenue Growth Shows a Mixed Relationship With Layoff Size", "Revenue growth YoY"),
        ("cash_to_assets", "cash_vs_layoffs.png", "High-Cash Companies Were Not Immune From Workforce Cuts", "Cash-to-assets ratio"),
        ("debt_to_assets", "debt_vs_layoffs.png", "Debt Burden Varied Across Large Layoff Events", "Debt-to-assets ratio"),
    ]
    for x, filename, title, xlabel in scatter_specs:
        fig, ax = plt.subplots(figsize=(7.4, 5.2))
        colors = np.where(joined["profitable_flag"], ACCENT, SECONDARY)
        ax.scatter(joined[x], joined["total_laid_off"], s=70, c=colors, alpha=0.78, edgecolor="white", linewidth=0.8)
        _label_outliers(ax, joined, x, "total_laid_off", "company")
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Workers laid off")
        _save(fig, filename)

    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    groups = [
        joined.loc[joined["profitable_flag"], "total_laid_off"].dropna(),
        joined.loc[~joined["profitable_flag"], "total_laid_off"].dropna(),
    ]
    ax.boxplot(
        groups,
        tick_labels=["Profitable", "Unprofitable"],
        patch_artist=True,
        boxprops={"facecolor": "#dbeafe"},
    )
    ax.set_title("Profitable vs Unprofitable Layoff Intensity")
    ax.set_xlabel("Profitability in most recent prior fiscal year")
    ax.set_ylabel("Workers laid off")
    _save(fig, "profitable_vs_unprofitable_boxplot.png")

    fig, ax = plt.subplots(figsize=(8, 5.5))
    sizes = np.clip(joined["total_laid_off"] / joined["total_laid_off"].max() * 900, 80, 900)
    colors = np.where(joined["high_cash_flag"], ACCENT, MUTED)
    ax.scatter(joined["revenue_growth_yoy"], joined["profit_margin"], s=sizes, c=colors, alpha=0.7, edgecolor="white")
    ax.axhline(0, color="#9ca3af", linewidth=1)
    ax.axvline(0, color="#9ca3af", linewidth=1)
    _label_outliers(ax, joined, "revenue_growth_yoy", "profit_margin", "company")
    ax.set_title("Strategic Cutters Quadrant: Growth, Profitability, and Cash")
    ax.set_xlabel("Revenue growth YoY")
    ax.set_ylabel("Profit margin")
    _save(fig, "strategic_cutters_quadrant.png")

    corr_pivot = corr[corr["method"] == "spearman"].pivot(index="x_metric", columns="y_metric", values="coefficient")
    fig, ax = plt.subplots(figsize=(6.5, 4.6))
    im = ax.imshow(corr_pivot.fillna(0), cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr_pivot.columns)), corr_pivot.columns, rotation=25, ha="right")
    ax.set_yticks(range(len(corr_pivot.index)), corr_pivot.index)
    ax.set_title("Correlation Between Financial Metrics and Layoff Measures")
    fig.colorbar(im, ax=ax, shrink=0.82)
    _save(fig, "correlation_heatmap.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    if not coeffs.empty:
        plot = coeffs[coeffs["model"].str.startswith("Model A")].copy()
        plot = plot.sort_values("coefficient")
        ax.errorbar(
            plot["coefficient"],
            plot["term"],
            xerr=[plot["coefficient"] - plot["conf_low"], plot["conf_high"] - plot["coefficient"]],
            fmt="o",
            color=ACCENT,
            ecolor="#93c5fd",
        )
        ax.axvline(0, color="#9ca3af", linewidth=1)
        ax.set_xlabel("Coefficient estimate")
    else:
        ax.text(0.5, 0.5, "Regression coefficients unavailable for this sample", ha="center", va="center")
        ax.set_axis_off()
    ax.set_title("Regression Coefficients for Layoff Size Model")
    _save(fig, "regression_coefficients.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    classification = classification.sort_values("workers_laid_off", ascending=False)
    ax.bar(classification["layoff_context_category"], classification["workers_laid_off"], color=ACCENT)
    ax.set_title("Company Layoff Context Classification")
    ax.set_ylabel("Workers laid off")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=20)
    _save(fig, "company_classification.png")
    LOGGER.info("Charts written to %s", CHARTS_DIR)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    generate_all()
