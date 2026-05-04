CREATE OR REPLACE TABLE layoffs_financials_joined AS
WITH matched AS (
    SELECT
        l.*,
        cm.ticker,
        cm.cik,
        cm.sec_name,
        cm.sector,
        f.fiscal_year AS financial_fiscal_year,
        f.revenue,
        f.net_income,
        f.operating_income,
        f.total_assets,
        f.total_liabilities,
        f.cash_and_equivalents,
        f.profit_margin,
        f.operating_margin,
        f.revenue_growth_yoy,
        f.debt_to_assets,
        f.cash_to_assets,
        f.profitable_flag,
        f.negative_revenue_growth_flag,
        ROW_NUMBER() OVER (
            PARTITION BY l.source_company_name, l.layoff_date, l.total_laid_off
            ORDER BY f.fiscal_year DESC
        ) AS rn
    FROM clean_layoffs l
    JOIN company_match cm
      ON l.company_clean = cm.layoff_company_clean
     AND cm.public_company_flag
    LEFT JOIN company_year_financials f
      ON cm.cik = f.cik
     AND f.fiscal_year <= l.layoff_year - 1
    WHERE l.is_valid_layoff_record
),
median_cash AS (
    SELECT median(cash_to_assets) AS sample_median_cash_to_assets
    FROM matched
    WHERE rn = 1
)
SELECT
    source_company_name AS company,
    ticker,
    cik,
    sec_name AS sec_company_name,
    sector AS industry,
    layoff_date,
    layoff_year,
    layoff_quarter,
    financial_fiscal_year,
    total_laid_off,
    percentage_laid_off,
    revenue,
    net_income,
    operating_income,
    total_assets,
    total_liabilities,
    cash_and_equivalents,
    profit_margin,
    operating_margin,
    revenue_growth_yoy,
    debt_to_assets,
    cash_to_assets,
    profitable_flag,
    negative_revenue_growth_flag,
    cash_to_assets >= sample_median_cash_to_assets AS high_cash_flag,
    CASE
        WHEN percentage_laid_off >= 0.15 THEN 'severe'
        WHEN percentage_laid_off >= 0.08 THEN 'elevated'
        ELSE 'moderate'
    END AS layoff_intensity_category,
    CASE
        WHEN profitable_flag AND COALESCE(revenue_growth_yoy, 0) >= -0.03 AND cash_to_assets >= sample_median_cash_to_assets
            THEN 'strategic cost-cutting layoffs'
        WHEN NOT profitable_flag OR debt_to_assets >= 0.6
            THEN 'distressed layoffs'
        WHEN profitable_flag AND revenue_growth_yoy < -0.03
            THEN 'growth slowdown layoffs'
        ELSE 'unclear/mixed cases'
    END AS layoff_context_category
FROM matched
CROSS JOIN median_cash
WHERE rn = 1;

CREATE OR REPLACE TABLE company_year_layoff_summary AS
WITH layoff_summary AS (
    SELECT
        ticker,
        layoff_year AS fiscal_year,
        SUM(total_laid_off) AS total_layoffs,
        COUNT(*) AS layoff_events_count,
        MAX(percentage_laid_off) AS max_percentage_laid_off,
        TRUE AS had_layoff_flag
    FROM layoffs_financials_joined
    GROUP BY ticker, layoff_year
)
SELECT
    f.ticker,
    f.company_name,
    f.fiscal_year,
    COALESCE(l.total_layoffs, 0) AS total_layoffs,
    COALESCE(l.layoff_events_count, 0) AS layoff_events_count,
    l.max_percentage_laid_off,
    COALESCE(l.had_layoff_flag, FALSE) AS had_layoff_flag,
    f.revenue,
    f.net_income,
    f.profit_margin,
    f.operating_margin,
    f.revenue_growth_yoy,
    f.debt_to_assets,
    f.cash_to_assets,
    f.profitable_flag
FROM company_year_financials f
LEFT JOIN layoff_summary l
  ON f.ticker = l.ticker
 AND f.fiscal_year = l.fiscal_year
WHERE f.ticker IS NOT NULL;

