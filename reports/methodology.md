# Methodology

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
