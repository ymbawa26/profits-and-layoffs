# Profits and Layoffs: Are Tech Companies Cutting Workers Because They Have To?

## Executive Summary

The matched sample contains 14 public companies, 17 layoff events, and 100,952 reported workers laid off. 58.8% of events occurred at companies that were profitable in the most recent prior fiscal year.

This report does not claim that financial performance caused layoffs. It tests whether layoff intensity is associated with profitability, revenue growth, liquidity, and leverage.

## Data and Methodology

The pipeline combines layoff events, manual company matching, and SEC Financial Statement Data Sets using DuckDB and SQL transformations. SEC tags are normalized into annual revenue, income, assets, liabilities, and cash metrics.

## Sample Construction

The included sample data is intentionally small so CI can run quickly. Replace it with full Layoffs.fyi-style and SEC quarterly data for a broader empirical study.

## Company Matching Limitations

The manual match file is transparent and editable. This is safer than fuzzy matching because layoff company names are often brand names rather than SEC registrant names.

## Descriptive Findings

- Average layoff size: 5,938
- Median layoff size: 4,100
- Profitable companies with layoffs: 9
- Events from high-cash companies: 52.9%

## Statistical Results

Correlation and regression outputs are saved in `reports/correlation_results.csv`, `reports/group_comparison_tests.csv`, and `reports/regression_results.md`. In the sample, relationship strength varies by metric; the project is built to update these findings when larger data is added.

| x_metric         | y_metric            | method   |   coefficient |    p_value |   n |
|:-----------------|:--------------------|:---------|--------------:|-----------:|----:|
| cash_to_assets   | total_laid_off      | spearman |     -0.63229  | 0.00646073 |  17 |
| profit_margin    | percentage_laid_off | pearson  |     -0.600529 | 0.0108015  |  17 |
| cash_to_assets   | total_laid_off      | pearson  |     -0.575331 | 0.015676   |  17 |
| profit_margin    | percentage_laid_off | spearman |     -0.537999 | 0.0259025  |  17 |
| operating_margin | total_laid_off      | pearson  |      0.495807 | 0.0429692  |  17 |
| operating_margin | total_laid_off      | spearman |      0.476366 | 0.0532214  |  17 |

## Outlier Analysis

Largest layoff events among profitable companies:

| company    | layoff_date         |   total_laid_off |   profit_margin |   revenue_growth_yoy |   cash_to_assets |
|:-----------|:--------------------|-----------------:|----------------:|---------------------:|-----------------:|
| Google     | 2023-01-20 00:00:00 |            12000 |      0.212038   |            0.0978082 |         0.311451 |
| Meta       | 2022-11-09 00:00:00 |            11000 |      0.333845   |          nan         |         0.289167 |
| Meta       | 2023-03-14 00:00:00 |            10000 |      0.198955   |           -0.0111932 |         0.219343 |
| Microsoft  | 2023-01-18 00:00:00 |            10000 |      0.366863   |            0.179561  |         0.287109 |
| Salesforce | 2023-01-04 00:00:00 |             8000 |      0.00663435 |            0.183452  |         0.122864 |

The strict strategic-cutter definition identifies 4 events in the current matched sample.

## Interpretation

The results are consistent with a mixed story: some layoffs occur in financially weak contexts, while others occur at profitable or cash-rich companies. That pattern is more consistent with a combination of distress, growth normalization, and strategic cost control than with a single explanation.

## Limitations

- Layoff counts can be incomplete or revised.
- SEC tag extraction is robust but still depends on available XBRL tags.
- Annual financials are a coarse proxy for financial condition around a specific layoff date.
- The sample results are demonstration outputs; full conclusions require the full raw datasets.

## Conclusion

The project provides a reproducible analytics framework for asking whether workforce cuts align with financial weakness or also appear among financially strong public tech companies. It keeps the evidence descriptive and avoids causal claims.

## Generated Key Insights

# Key Insights

Generated from the pipeline outputs. These statements are descriptive and do not claim causation.

1. 58.8% of matched layoff events occurred at companies that were profitable in the most recent prior fiscal year.
2. 58.8% of matched layoff events occurred after a year with positive revenue growth.
3. 52.9% of matched layoff events occurred at companies with above-median cash-to-assets ratios.
4. Amazon accounted for the largest total layoffs in the matched sample, with 27,000 workers across recorded events.
5. Using Spearman correlation, cash_to_assets had the strongest relationship with total layoff size among tested financial metrics (rho=-0.63, p=0.006).
6. Profit margin's Spearman relationship with total layoff size was rho=0.31, while debt-to-assets was rho=0.01; this suggests financial weakness was not the only pattern in the matched sample.
7. 4 events met the project's strict 'strategic cutter' definition: profitable, stable or positive revenue growth, and above-median cash-to-assets.
8. 9 events were classified as distressed layoffs because the company was unprofitable or carried high debt by the project's threshold.
9. The largest high-cash layoff events in the sample were concentrated at Google, Meta, Uber.
10. The largest weak-financial-context layoffs in the sample included Amazon, Meta, Amazon.

