from __future__ import annotations

import duckdb
import pandas as pd


def test_joined_dataset_is_valid(sample_pipeline):
    with duckdb.connect(str(sample_pipeline), read_only=True) as con:
        df = con.sql("SELECT * FROM layoffs_financials_joined").df()
    assert not df.empty
    assert df["company"].notna().all()
    assert pd.to_datetime(df["layoff_date"], errors="coerce").notna().all()
    assert df[["ticker", "cik"]].notna().any(axis=1).all()
    assert (df["financial_fiscal_year"] <= df["layoff_year"] - 1).all()
    assert df["financial_fiscal_year"].between(2019, 2025).all()

