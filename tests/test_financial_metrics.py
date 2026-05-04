from __future__ import annotations

import duckdb
import numpy as np


def test_financial_metrics_are_reasonable(sample_pipeline):
    with duckdb.connect(str(sample_pipeline), read_only=True) as con:
        df = con.sql("SELECT * FROM company_year_financials").df()
    assert (df["revenue"].dropna() >= 0).all()
    assert (df["total_assets"].dropna() > 0).all()
    assert np.isfinite(df["profit_margin"].dropna()).all()
    assert np.isfinite(df["debt_to_assets"].dropna()).all()
    assert df["cash_to_assets"].dropna().between(0, 1.5).all()
    first_years = df.sort_values("fiscal_year").groupby("cik").head(1)
    assert first_years["revenue_growth_yoy"].isna().all()

