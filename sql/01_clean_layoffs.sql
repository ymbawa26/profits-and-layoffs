CREATE OR REPLACE TABLE clean_layoffs AS
SELECT
    lower(trim(company)) AS company_clean,
    CAST(date AS DATE) AS layoff_date,
    EXTRACT(year FROM CAST(date AS DATE))::INTEGER AS layoff_year,
    EXTRACT(quarter FROM CAST(date AS DATE))::INTEGER AS layoff_quarter,
    TRY_CAST(total_laid_off AS DOUBLE) AS total_laid_off,
    CASE
        WHEN TRY_CAST(percentage_laid_off AS DOUBLE) > 1 THEN TRY_CAST(percentage_laid_off AS DOUBLE) / 100
        ELSE TRY_CAST(percentage_laid_off AS DOUBLE)
    END AS percentage_laid_off,
    industry,
    country,
    company AS source_company_name,
    (
        company IS NOT NULL
        AND CAST(date AS DATE) IS NOT NULL
        AND TRY_CAST(total_laid_off AS DOUBLE) >= 0
    ) AS is_valid_layoff_record
FROM raw_layoffs;

CREATE OR REPLACE TABLE company_match AS
SELECT
    lower(trim(layoff_company)) AS layoff_company_clean,
    layoff_company,
    sec_name,
    ticker,
    TRY_CAST(cik AS BIGINT) AS cik,
    sector,
    lower(CAST(public_company_flag AS VARCHAR)) IN ('true', '1', 'yes', 'y') AS public_company_flag
FROM raw_company_match;

