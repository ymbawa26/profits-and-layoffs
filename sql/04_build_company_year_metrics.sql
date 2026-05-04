CREATE OR REPLACE TABLE company_year_metric_values AS
WITH ranked AS (
    SELECT
        f.*,
        ROW_NUMBER() OVER (
            PARTITION BY cik, fiscal_year, metric_name
            ORDER BY
                CASE WHEN form = '10-K' THEN 0 ELSE 1 END,
                filed_date DESC,
                CASE WHEN tag IN ('Liabilities', 'Assets') THEN 0 ELSE 1 END,
                CASE WHEN qtrs IN (4, 0) THEN 0 ELSE 1 END
        ) AS rn
    FROM financial_statement_facts f
)
SELECT
    cik,
    ANY_VALUE(sec_company_name) AS company_name,
    fiscal_year,
    metric_name,
    value
FROM ranked
WHERE rn = 1
GROUP BY cik, fiscal_year, metric_name, value;

CREATE OR REPLACE TABLE company_year_financials_base AS
SELECT
    m.cik,
    cm.ticker,
    COALESCE(cm.sec_name, ANY_VALUE(m.company_name)) AS company_name,
    m.fiscal_year,
    MAX(CASE WHEN metric_name = 'revenue' THEN value END) AS revenue,
    MAX(CASE WHEN metric_name = 'net_income' THEN value END) AS net_income,
    MAX(CASE WHEN metric_name = 'operating_income' THEN value END) AS operating_income,
    MAX(CASE WHEN metric_name = 'total_assets' THEN value END) AS total_assets,
    MAX(CASE WHEN metric_name = 'total_liabilities' THEN value END) AS total_liabilities,
    MAX(CASE WHEN metric_name = 'cash_and_equivalents' THEN value END) AS cash_and_equivalents,
    NULL::DOUBLE AS employees
FROM company_year_metric_values m
LEFT JOIN company_match cm
  ON m.cik = cm.cik
GROUP BY m.cik, cm.ticker, cm.sec_name, m.fiscal_year;

CREATE OR REPLACE TABLE company_year_financials AS
WITH ratios AS (
    SELECT
        *,
        net_income / NULLIF(revenue, 0) AS profit_margin,
        operating_income / NULLIF(revenue, 0) AS operating_margin,
        net_income / NULLIF(total_assets, 0) AS return_on_assets,
        total_liabilities / NULLIF(total_assets, 0) AS debt_to_assets,
        cash_and_equivalents / NULLIF(total_assets, 0) AS cash_to_assets,
        (revenue - LAG(revenue) OVER (PARTITION BY cik ORDER BY fiscal_year))
            / NULLIF(LAG(revenue) OVER (PARTITION BY cik ORDER BY fiscal_year), 0) AS revenue_growth_yoy,
        (net_income - LAG(net_income) OVER (PARTITION BY cik ORDER BY fiscal_year))
            / NULLIF(ABS(LAG(net_income) OVER (PARTITION BY cik ORDER BY fiscal_year)), 0) AS net_income_growth_yoy
    FROM company_year_financials_base
)
SELECT
    *,
    net_income > 0 AS profitable_flag,
    revenue_growth_yoy < 0 AS negative_revenue_growth_flag,
    (
        CASE WHEN net_income <= 0 THEN 1 ELSE 0 END
        + CASE WHEN revenue_growth_yoy < 0 THEN 1 ELSE 0 END
        + CASE WHEN total_liabilities / NULLIF(total_assets, 0) > 0.6 THEN 1 ELSE 0 END
        + CASE WHEN cash_and_equivalents / NULLIF(total_assets, 0) < 0.08 THEN 1 ELSE 0 END
    ) AS financial_distress_score
FROM ratios;

