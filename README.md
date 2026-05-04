# Profits and Layoffs: Are Tech Companies Cutting Workers Because They Have To?

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![SQL](https://img.shields.io/badge/SQL-analytics-111827)
![DuckDB](https://img.shields.io/badge/DuckDB-local_OLAP-FFF000)
![pytest](https://img.shields.io/badge/tests-pytest-0A9EDC)
![GitHub Actions](https://img.shields.io/badge/CI-GitHub_Actions-2088FF)
![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-FF4B4B)

This project tests whether layoffs among public tech companies are more closely associated with financial weakness or with workforce cuts by firms that remain financially strong.

## Links

- Live Vercel dashboard: [profits-and-layoffs.vercel.app](https://profits-and-layoffs.vercel.app)
- GitHub repository: [github.com/ymbawa26/profits-and-layoffs](https://github.com/ymbawa26/profits-and-layoffs)

## Why This Project Matters

Tech layoffs are often explained as unavoidable responses to weak profitability, slowing growth, or financial distress. This project builds a reproducible analytics pipeline to test that claim with layoff events and public financial statements. The goal is not to prove causation. The goal is to separate patterns consistent with distress from patterns consistent with strategic cost-cutting.

## Research Questions

- Are larger layoffs associated with lower profit margins?
- Are layoffs more common when revenue growth slows or turns negative?
- Do companies with high cash reserves still conduct major layoffs?
- Do debt and balance sheet pressure explain layoff intensity better than profitability?
- Which firms appear financially weak before layoffs, and which remain profitable or cash-rich?

## Data Sources

1. Layoff events CSV based on Layoffs.fyi-style data. Place the real file at `data/raw/layoffs.csv`.
2. SEC Financial Statement Data Sets. Place quarterly SEC folders or ZIPs under `data/raw/sec/`.
3. Manual company matching file at `data/manual/company_match.csv`.

The repo includes small realistic sample files in `data/sample/` so the pipeline, tests, reports, and dashboard can run in CI.

## Tech Stack

- Python 3.11
- pandas, numpy
- DuckDB and SQL
- scipy, statsmodels, scikit-learn
- matplotlib and plotly
- Streamlit
- pytest
- GitHub Actions

## Project Architecture

```text
data/raw/                 real input location
data/sample/              small CI-safe fixtures
sql/                      DuckDB transformations and quality checks
src/                      loaders, pipeline orchestration, stats, charts, reports
tests/                    pytest coverage for each stage
charts/                   generated static figures
reports/                  generated methodology, insights, and final report
app/streamlit_app.py      portfolio dashboard
```

## Data Pipeline

The pipeline loads layoff events, company matches, and SEC `sub.txt`/`num.txt` files into DuckDB. SQL scripts clean layoff records, normalize SEC facts, extract financial metrics, build company-year financials, and join each layoff event to the most recent prior annual financial statement.

Run the sample pipeline:

```bash
make setup
make run
```

## SQL Transformations

The SQL layer creates:

- `clean_layoffs`
- `financial_statement_facts`
- `company_year_financials`
- `layoffs_financials_joined`
- `company_year_layoff_summary`
- analysis views and data quality checks

SEC tags are mapped into common metrics such as revenue, net income, operating income, assets, liabilities, and cash. The methodology report documents tag selection and duplicate handling.

## Statistical Methodology

The analysis includes:

- Descriptive statistics
- Pearson and Spearman correlations
- t-tests and Mann-Whitney U tests
- OLS regression predicting log layoff size
- Logistic regression predicting company-year layoff incidence
- Outlier classification
- Robustness-oriented outputs for alternate layoff measures and subgroup views

The project uses associational language only: associated with, correlated with, consistent with, and suggests. It does not claim that profitability, debt, or revenue growth caused layoffs.

## Key Findings

The generated findings live in `reports/key_insights.md` after running the pipeline. The included sample data is for demonstration and CI, so the report is honest about sample-size limits. Replace the sample files with full public datasets to produce the final empirical version.

## Dashboard Screenshots

Run the dashboard locally:

```bash
make app
```

The dashboard includes executive KPI cards, filters, relationship charts, outlier tables, regression output, and a short methodology section.

The Vercel deployment serves a static portfolio dashboard generated from the same pipeline outputs in `public/`. The Streamlit dashboard remains available for local interactive analysis.

## How To Run Locally

```bash
git clone <repo-url>
cd profits-and-layoffs
python -m venv .venv
source .venv/bin/activate
make setup
make run
```

For full data, replace the sample path by placing files here:

- `data/raw/layoffs.csv`
- `data/raw/sec/<quarter>/sub.txt`
- `data/raw/sec/<quarter>/num.txt`

Then run:

```bash
python -m src.run_sql_pipeline
```

## How To Run Tests

```bash
make test
```

The tests run the sample pipeline and validate raw inputs, cleaned tables, SEC loading, financial metrics, joined timing, statistical outputs, charts, reports, and integration artifacts.

## CI/CD

GitHub Actions runs on push and pull request. The workflow installs dependencies, runs the sample pipeline, runs pytest, and confirms key charts and reports were generated.

## Limitations

- Layoff trackers can miss events or revise counts.
- Company matching is manual by design and must be reviewed when expanded.
- SEC XBRL tags vary by company and filing.
- Annual financials are a coarse proxy for financial condition near a specific layoff event.
- Correlation and regression results are not causal estimates.

## Future Improvements

- Add quarterly SEC joins for tighter event timing.
- Expand the public-company match file.
- Add industry-specific models when sample size supports it.
- Add market data such as stock returns or valuation multiples.
- Compare tech companies with non-tech public companies.

## Portfolio Relevance

This project demonstrates SQL data modeling, messy public-data cleaning, SEC financial metric extraction, statistical analysis, automated testing, CI/CD, charting, dashboarding, and careful business interpretation. It is structured as an analytics engineering project rather than a one-notebook analysis.
