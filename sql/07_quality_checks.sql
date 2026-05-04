CREATE OR REPLACE TABLE data_quality_checks AS
SELECT 'clean_layoffs_nonempty' AS check_name, COUNT(*) > 0 AS passed, COUNT(*)::VARCHAR AS detail FROM clean_layoffs
UNION ALL
SELECT 'company_match_nonempty', COUNT(*) >= 10, COUNT(*)::VARCHAR FROM company_match
UNION ALL
SELECT 'financials_nonempty', COUNT(*) > 0, COUNT(*)::VARCHAR FROM company_year_financials
UNION ALL
SELECT 'joined_nonempty', COUNT(*) > 0, COUNT(*)::VARCHAR FROM layoffs_financials_joined
UNION ALL
SELECT 'no_future_annual_financials', COUNT(*) = 0, COUNT(*)::VARCHAR
FROM layoffs_financials_joined
WHERE financial_fiscal_year > layoff_year - 1;

