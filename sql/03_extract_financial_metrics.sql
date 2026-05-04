CREATE OR REPLACE TABLE financial_statement_facts AS
WITH mapped AS (
    SELECT
        s.cik,
        s.name AS sec_company_name,
        n.adsh,
        TRY_CAST(n.fy AS INTEGER) AS fiscal_year,
        n.form,
        n.tag,
        n.qtrs,
        n.uom,
        TRY_CAST(n.value AS DOUBLE) AS value,
        n.ddate::DATE AS period_end_date,
        n.filed::DATE AS filed_date,
        CASE
            WHEN n.tag IN ('Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet') THEN 'revenue'
            WHEN n.tag IN ('NetIncomeLoss', 'ProfitLoss') THEN 'net_income'
            WHEN n.tag = 'OperatingIncomeLoss' THEN 'operating_income'
            WHEN n.tag = 'Assets' THEN 'total_assets'
            WHEN n.tag IN ('Liabilities', 'LiabilitiesCurrent', 'LiabilitiesNoncurrent') THEN 'total_liabilities'
            WHEN n.tag IN ('CashAndCashEquivalentsAtCarryingValue', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents') THEN 'cash_and_equivalents'
            ELSE NULL
        END AS metric_name
    FROM raw_sec_numbers n
    JOIN raw_sec_submissions_clean s
      ON n.adsh = s.adsh
    WHERE n.uom = 'USD'
)
SELECT *
FROM mapped
WHERE metric_name IS NOT NULL
  AND value IS NOT NULL;

