from __future__ import annotations

import pandas as pd

from src.company_matching import read_company_match
from src.config import REQUIRED_MATCH_COLUMNS, SAMPLE_COMPANY_MATCH_CSV


def test_company_match_file_is_valid():
    df = read_company_match(SAMPLE_COMPANY_MATCH_CSV)
    assert REQUIRED_MATCH_COLUMNS.issubset(df.columns)
    assert not df["layoff_company"].duplicated().any()
    assert df["public_company_flag"].dtype == bool
    assert len(df) >= 10
    assert df["cik"].astype(str).str.fullmatch(r"\d+").all()

