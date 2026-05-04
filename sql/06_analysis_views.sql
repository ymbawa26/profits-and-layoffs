CREATE OR REPLACE VIEW v_descriptive_stats AS
SELECT
    COUNT(*) AS layoff_events,
    SUM(total_laid_off) AS workers_laid_off,
    AVG(total_laid_off) AS average_layoff_size,
    median(total_laid_off) AS median_layoff_size,
    COUNT(DISTINCT ticker) AS matched_public_companies,
    COUNT(DISTINCT CASE WHEN profitable_flag THEN ticker END) AS profitable_companies_with_layoffs,
    AVG(CASE WHEN profitable_flag THEN 1.0 ELSE 0.0 END) AS pct_events_profitable,
    AVG(CASE WHEN revenue_growth_yoy > 0 THEN 1.0 ELSE 0.0 END) AS pct_events_positive_revenue_growth,
    AVG(CASE WHEN high_cash_flag THEN 1.0 ELSE 0.0 END) AS pct_events_high_cash
FROM layoffs_financials_joined;

CREATE OR REPLACE VIEW v_company_classification_counts AS
SELECT layoff_context_category, COUNT(*) AS event_count, SUM(total_laid_off) AS workers_laid_off
FROM layoffs_financials_joined
GROUP BY layoff_context_category;

CREATE OR REPLACE VIEW v_profitable_large_layoffs AS
SELECT *
FROM layoffs_financials_joined
WHERE profitable_flag
ORDER BY total_laid_off DESC
LIMIT 10;

CREATE OR REPLACE VIEW v_high_cash_large_layoffs AS
SELECT *
FROM layoffs_financials_joined
WHERE high_cash_flag
ORDER BY total_laid_off DESC
LIMIT 10;

CREATE OR REPLACE VIEW v_weak_financial_large_layoffs AS
SELECT *
FROM layoffs_financials_joined
WHERE NOT profitable_flag OR negative_revenue_growth_flag OR debt_to_assets >= 0.6
ORDER BY total_laid_off DESC
LIMIT 10;

