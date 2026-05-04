from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from src.config import DB_PATH, REPORTS_DIR, ensure_directories


def _pct(value: float) -> str:
    return "n/a" if pd.isna(value) else f"{value * 100:.1f}%"


def generate_methodology(reports_dir: Path = REPORTS_DIR) -> None:
    content = """# Methodology

## Data Sources

This project is designed for two public data sources: a Layoffs.fyi-style layoff events CSV and the SEC Financial Statement Data Sets. The sample files in `data/sample/` are small, realistic fixtures for testing and CI. For a full study, place the layoff CSV at `data/raw/layoffs.csv` and SEC quarterly folders or ZIP files under `data/raw/sec/`.

## Company Matching

Layoff company names are matched to public-company SEC identifiers using `data/manual/company_match.csv`. This is intentionally manual because company names in layoff trackers are not always legal registrant names. The matching file can be expanded without changing pipeline code.

## SEC Metric Extraction

SEC XBRL tags vary across companies. The pipeline maps several tags into common metrics:

- Revenue: `Revenues`, `RevenueFromContractWithCustomerExcludingAssessedTax`, `SalesRevenueNet`, `SalesRevenueGoodsNet`
- Net income: `NetIncomeLoss`, `ProfitLoss`
- Operating income: `OperatingIncomeLoss`
- Assets: `Assets`
- Liabilities: `Liabilities`, with current and noncurrent liability tags supported when present
- Cash: `CashAndCashEquivalentsAtCarryingValue`, `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents`

When duplicate facts exist for the same company, fiscal year, and metric, the SQL prioritizes 10-K facts, latest filing dates, non-null values, and common annual/balance-sheet periods. Employee counts are left missing unless a reliable employee-specific tag exists; share-count tags are not treated as employees.

## Join Timing

Layoff events are joined to the most recent prior annual financial statement available by fiscal year. This avoids using financial information from far after the layoff date. Future work could add quarterly joins for more precise event timing.

## Statistical Approach

The analysis uses descriptive statistics, Pearson and Spearman correlations, group comparison tests, OLS regression for log layoff size, logistic regression for company-year layoff incidence, outlier classifications, and robustness-oriented views. All findings are associational, not causal.

## Limitations

The layoff tracker can miss events or report estimates. SEC statement tags are messy and require judgment. Company matching is not perfect. The sample dataset is intentionally small for CI and should not be interpreted as the final empirical result.
"""
    (reports_dir / "methodology.md").write_text(content, encoding="utf-8")


def generate_final_report(db_path: Path = DB_PATH, reports_dir: Path = REPORTS_DIR) -> None:
    with duckdb.connect(str(db_path)) as con:
        stats_df = con.sql("SELECT * FROM v_descriptive_stats").df()
        classification = con.sql("SELECT * FROM v_company_classification_counts").df()
        joined = con.sql("SELECT * FROM layoffs_financials_joined").df()

    stats_row = stats_df.iloc[0]
    key_insights_path = reports_dir / "key_insights.md"
    insights_text = key_insights_path.read_text(encoding="utf-8") if key_insights_path.exists() else ""
    corr = pd.read_csv(reports_dir / "correlation_results.csv")
    group_tests = pd.read_csv(reports_dir / "group_comparison_tests.csv")
    top_profitable = joined[joined["profitable_flag"]].sort_values("total_laid_off", ascending=False).head(5)
    strategic = joined[joined["layoff_context_category"] == "strategic cost-cutting layoffs"]

    content = [
        "# Profits and Layoffs: Are Tech Companies Cutting Workers Because They Have To?",
        "",
        "## Executive Summary",
        "",
        (
            f"The matched sample contains {int(stats_row['matched_public_companies'])} public companies, "
            f"{int(stats_row['layoff_events'])} layoff events, and {stats_row['workers_laid_off']:,.0f} reported workers laid off. "
            f"{_pct(stats_row['pct_events_profitable'])} of events occurred at companies that were profitable in the most recent prior fiscal year."
        ),
        "",
        "This report does not claim that financial performance caused layoffs. It tests whether layoff intensity is associated with profitability, revenue growth, liquidity, and leverage.",
        "",
        "## Data and Methodology",
        "",
        "The pipeline combines layoff events, manual company matching, and SEC Financial Statement Data Sets using DuckDB and SQL transformations. SEC tags are normalized into annual revenue, income, assets, liabilities, and cash metrics.",
        "",
        "## Sample Construction",
        "",
        "The included sample data is intentionally small so CI can run quickly. Replace it with full Layoffs.fyi-style and SEC quarterly data for a broader empirical study.",
        "",
        "## Company Matching Limitations",
        "",
        "The manual match file is transparent and editable. This is safer than fuzzy matching because layoff company names are often brand names rather than SEC registrant names.",
        "",
        "## Descriptive Findings",
        "",
        f"- Average layoff size: {stats_row['average_layoff_size']:,.0f}",
        f"- Median layoff size: {stats_row['median_layoff_size']:,.0f}",
        f"- Profitable companies with layoffs: {int(stats_row['profitable_companies_with_layoffs'])}",
        f"- Events from high-cash companies: {_pct(stats_row['pct_events_high_cash'])}",
        "",
        "## Statistical Results",
        "",
        "Correlation and regression outputs are saved in `reports/correlation_results.csv`, `reports/group_comparison_tests.csv`, and `reports/regression_results.md`. In the sample, relationship strength varies by metric; the project is built to update these findings when larger data is added.",
        "",
        corr.sort_values("coefficient", key=lambda s: s.abs(), ascending=False).head(6).to_markdown(index=False),
        "",
        "## Outlier Analysis",
        "",
        "Largest layoff events among profitable companies:",
        "",
        top_profitable[["company", "layoff_date", "total_laid_off", "profit_margin", "revenue_growth_yoy", "cash_to_assets"]].to_markdown(index=False),
        "",
        f"The strict strategic-cutter definition identifies {len(strategic)} events in the current matched sample.",
        "",
        "## Interpretation",
        "",
        "The results are consistent with a mixed story: some layoffs occur in financially weak contexts, while others occur at profitable or cash-rich companies. That pattern is more consistent with a combination of distress, growth normalization, and strategic cost control than with a single explanation.",
        "",
        "## Limitations",
        "",
        "- Layoff counts can be incomplete or revised.",
        "- SEC tag extraction is robust but still depends on available XBRL tags.",
        "- Annual financials are a coarse proxy for financial condition around a specific layoff date.",
        "- The sample results are demonstration outputs; full conclusions require the full raw datasets.",
        "",
        "## Conclusion",
        "",
        "The project provides a reproducible analytics framework for asking whether workforce cuts align with financial weakness or also appear among financially strong public tech companies. It keeps the evidence descriptive and avoids causal claims.",
        "",
        "## Generated Key Insights",
        "",
        insights_text,
    ]
    (reports_dir / "final_report.md").write_text("\n".join(content) + "\n", encoding="utf-8")


def run_all(db_path: Path = DB_PATH, reports_dir: Path = REPORTS_DIR) -> None:
    ensure_directories()
    generate_methodology(reports_dir)
    generate_final_report(db_path, reports_dir)


if __name__ == "__main__":
    run_all()

