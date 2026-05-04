from __future__ import annotations

import pandas as pd

from src.config import REQUIRED_NUM_COLUMNS, REQUIRED_SUB_COLUMNS, SAMPLE_SEC_DIR
from src.load_sec_data import read_sec_data


def test_sec_raw_files_can_be_loaded():
    sub, num = read_sec_data(SAMPLE_SEC_DIR)
    assert REQUIRED_SUB_COLUMNS.issubset(sub.columns)
    assert REQUIRED_NUM_COLUMNS.issubset(num.columns)
    assert pd.api.types.is_numeric_dtype(num["value"])
    assert pd.api.types.is_datetime64_any_dtype(sub["filed"])
    assert pd.api.types.is_datetime64_any_dtype(num["filed"])
    assert len(sub) > 0
    assert len(num) > 0

