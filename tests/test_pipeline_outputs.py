from __future__ import annotations

from src.config import CHARTS_DIR, CHART_FILES, PROCESSED_DIR, REPORTS_DIR


def test_pipeline_creates_expected_outputs(sample_pipeline):
    expected_processed = [
        "clean_layoffs.csv",
        "company_year_financials.csv",
        "layoffs_financials_joined.csv",
        "company_year_layoff_summary.csv",
    ]
    for filename in expected_processed:
        path = PROCESSED_DIR / filename
        assert path.exists()
        assert path.stat().st_size > 0

    for filename in CHART_FILES:
        path = CHARTS_DIR / filename
        assert path.exists()
        assert path.stat().st_size > 0

    for filename in ["final_report.md", "methodology.md", "key_insights.md"]:
        path = REPORTS_DIR / filename
        assert path.exists()
        assert path.stat().st_size > 0

