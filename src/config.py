from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
SAMPLE_DIR = DATA_DIR / "sample"
MANUAL_DIR = DATA_DIR / "manual"
PROCESSED_DIR = DATA_DIR / "processed"
SQL_DIR = PROJECT_ROOT / "sql"
CHARTS_DIR = PROJECT_ROOT / "charts"
REPORTS_DIR = PROJECT_ROOT / "reports"
APP_DIR = PROJECT_ROOT / "app"

DB_PATH = PROCESSED_DIR / "profits_layoffs.duckdb"
RAW_LAYOFFS_CSV = RAW_DIR / "layoffs.csv"
RAW_SEC_DIR = RAW_DIR / "sec"
COMPANY_MATCH_CSV = MANUAL_DIR / "company_match.csv"

SAMPLE_LAYOFFS_CSV = SAMPLE_DIR / "sample_layoffs.csv"
SAMPLE_COMPANY_MATCH_CSV = SAMPLE_DIR / "sample_company_match.csv"
SAMPLE_SEC_DIR = SAMPLE_DIR / "sec"

REQUIRED_LAYOFF_COLUMNS = {
    "company",
    "location",
    "industry",
    "total_laid_off",
    "percentage_laid_off",
    "date",
    "stage",
    "country",
    "funds_raised",
}

REQUIRED_MATCH_COLUMNS = {
    "layoff_company",
    "sec_name",
    "ticker",
    "cik",
    "sector",
    "public_company_flag",
}

REQUIRED_SUB_COLUMNS = {"adsh", "cik", "name", "fy", "fp", "form", "period", "filed"}
REQUIRED_NUM_COLUMNS = {"adsh", "tag", "ddate", "qtrs", "uom", "value", "fy", "fp", "form", "filed"}

CHART_FILES = [
    "layoffs_over_time.png",
    "top_companies_by_layoffs.png",
    "profit_margin_vs_layoffs.png",
    "revenue_growth_vs_layoffs.png",
    "cash_vs_layoffs.png",
    "debt_vs_layoffs.png",
    "profitable_vs_unprofitable_boxplot.png",
    "strategic_cutters_quadrant.png",
    "correlation_heatmap.png",
    "regression_coefficients.png",
    "company_classification.png",
]


def ensure_directories() -> None:
    for path in [PROCESSED_DIR, CHARTS_DIR, REPORTS_DIR]:
        path.mkdir(parents=True, exist_ok=True)

