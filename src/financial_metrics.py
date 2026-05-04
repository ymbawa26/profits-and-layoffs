from __future__ import annotations

import numpy as np
import pandas as pd


def safe_ratio(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    denominator = denominator.replace({0: np.nan})
    return numerator / denominator


def add_financial_ratios(df: pd.DataFrame) -> pd.DataFrame:
    """Add core profitability and balance sheet ratios to a financial table."""
    out = df.copy()
    out["profit_margin"] = safe_ratio(out["net_income"], out["revenue"])
    out["operating_margin"] = safe_ratio(out["operating_income"], out["revenue"])
    out["return_on_assets"] = safe_ratio(out["net_income"], out["total_assets"])
    out["debt_to_assets"] = safe_ratio(out["total_liabilities"], out["total_assets"])
    out["cash_to_assets"] = safe_ratio(out["cash_and_equivalents"], out["total_assets"])
    return out


def classify_layoff_context(row: pd.Series, median_cash_to_assets: float) -> str:
    profitable = bool(row.get("profitable_flag", False))
    revenue_growth = row.get("revenue_growth_yoy")
    stable_growth = pd.isna(revenue_growth) or revenue_growth >= -0.03
    high_cash = row.get("cash_to_assets", np.nan) >= median_cash_to_assets
    high_debt = row.get("debt_to_assets", np.nan) >= 0.6
    if profitable and stable_growth and high_cash:
        return "strategic cost-cutting"
    if (not profitable) or high_debt:
        return "distressed layoffs"
    if profitable and pd.notna(revenue_growth) and revenue_growth < -0.03:
        return "growth slowdown layoffs"
    return "unclear or mixed"

