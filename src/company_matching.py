from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import REQUIRED_MATCH_COLUMNS


def normalize_company_name(value: str | float | None) -> str:
    if pd.isna(value):
        return ""
    return " ".join(str(value).strip().lower().replace(".", "").replace(",", "").split())


def read_company_match(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Company matching file not found at {path}")
    df = pd.read_csv(path, dtype={"cik": "string"})
    missing = REQUIRED_MATCH_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Company match file is missing required columns: {sorted(missing)}")
    df["layoff_company_clean"] = df["layoff_company"].map(normalize_company_name)
    df["public_company_flag"] = df["public_company_flag"].astype(str).str.lower().isin(
        ["true", "1", "yes", "y"]
    )
    return df

