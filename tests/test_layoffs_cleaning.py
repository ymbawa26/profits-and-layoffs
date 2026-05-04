from __future__ import annotations

from datetime import datetime

import duckdb
import pandas as pd

from src.config import REQUIRED_LAYOFF_COLUMNS, SAMPLE_LAYOFFS_CSV


def test_raw_layoffs_file_exists_and_has_required_columns():
    assert SAMPLE_LAYOFFS_CSV.exists()
    df = pd.read_csv(SAMPLE_LAYOFFS_CSV)
    assert REQUIRED_LAYOFF_COLUMNS.issubset(df.columns)
    assert pd.to_datetime(df["date"], errors="coerce").notna().all()
    assert pd.to_numeric(df["total_laid_off"], errors="coerce").notna().all()
    assert df["company"].notna().all()


def test_clean_layoffs_values(sample_pipeline):
    with duckdb.connect(str(sample_pipeline), read_only=True) as con:
        df = con.sql("SELECT * FROM clean_layoffs").df()
    current_year = datetime.now().year
    assert df["company_clean"].notna().all()
    assert pd.to_datetime(df["layoff_date"], errors="coerce").notna().all()
    assert df["layoff_year"].between(2020, current_year).all()
    assert (df["total_laid_off"] >= 0).all()
    pct = df["percentage_laid_off"].dropna()
    assert pct.between(0, 1).all()

