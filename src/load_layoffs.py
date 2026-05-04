from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import REQUIRED_LAYOFF_COLUMNS


def read_layoffs(path: Path) -> pd.DataFrame:
    """Read a Layoffs.fyi-style CSV and perform light type normalization."""
    if not path.exists():
        raise FileNotFoundError(
            f"Layoffs CSV not found at {path}. Place a real file there or run with --sample."
        )
    df = pd.read_csv(path)
    missing = REQUIRED_LAYOFF_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Layoffs CSV is missing required columns: {sorted(missing)}")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["total_laid_off"] = pd.to_numeric(df["total_laid_off"], errors="coerce")
    df["percentage_laid_off"] = pd.to_numeric(df["percentage_laid_off"], errors="coerce")
    return df

