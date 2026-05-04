CREATE OR REPLACE TABLE raw_sec_submissions_clean AS
SELECT
    adsh,
    TRY_CAST(cik AS BIGINT) AS cik,
    name,
    TRY_CAST(fy AS INTEGER) AS fiscal_year,
    fp,
    form,
    period::DATE AS period_date,
    filed::DATE AS filed_date
FROM raw_sec_submissions
WHERE TRY_CAST(fy AS INTEGER) >= 2019
  AND form IN ('10-K', '10-Q');

