from __future__ import annotations

import pandas as pd

from src.config import REPORTS_DIR


def test_statistical_output_files_are_valid(sample_pipeline):
    corr_path = REPORTS_DIR / "correlation_results.csv"
    regression_path = REPORTS_DIR / "regression_results.md"
    group_path = REPORTS_DIR / "group_comparison_tests.csv"
    assert corr_path.exists()
    assert regression_path.exists()
    assert group_path.exists()

    corr = pd.read_csv(corr_path)
    assert {"coefficient", "p_value", "method"}.issubset(corr.columns)
    valid_p = corr["p_value"].dropna()
    assert valid_p.between(0, 1).all()

    groups = pd.read_csv(group_path)
    for col in ["ttest_p_value", "mannwhitney_p_value"]:
        valid = groups[col].dropna()
        assert valid.between(0, 1).all()

    text = regression_path.read_text(encoding="utf-8")
    assert "Regression Results" in text

