from __future__ import annotations

import logging
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.genmod.generalized_linear_model import SET_USE_BIC_LLF
from scipy import stats

from src.config import DB_PATH, REPORTS_DIR, ensure_directories

LOGGER = logging.getLogger(__name__)
SET_USE_BIC_LLF(True)


CORRELATION_PAIRS = [
    ("profit_margin", "total_laid_off"),
    ("profit_margin", "percentage_laid_off"),
    ("revenue_growth_yoy", "total_laid_off"),
    ("operating_margin", "total_laid_off"),
    ("debt_to_assets", "total_laid_off"),
    ("cash_to_assets", "total_laid_off"),
]


def _corr(df: pd.DataFrame, x: str, y: str, method: str) -> tuple[float, float, int]:
    clean = df[[x, y]].replace([np.inf, -np.inf], np.nan).dropna()
    if len(clean) < 3 or clean[x].nunique() < 2 or clean[y].nunique() < 2:
        return np.nan, np.nan, len(clean)
    fn = stats.pearsonr if method == "pearson" else stats.spearmanr
    result = fn(clean[x], clean[y])
    return float(result.statistic), float(result.pvalue), len(clean)


def run_correlations(joined: pd.DataFrame, output_path: Path) -> pd.DataFrame:
    rows = []
    for x, y in CORRELATION_PAIRS:
        for method in ["pearson", "spearman"]:
            coefficient, p_value, n = _corr(joined, x, y, method)
            rows.append(
                {
                    "x_metric": x,
                    "y_metric": y,
                    "method": method,
                    "coefficient": coefficient,
                    "p_value": p_value,
                    "n": n,
                }
            )
    result = pd.DataFrame(rows)
    result.to_csv(output_path, index=False)
    return result


def _group_test(df: pd.DataFrame, flag_col: str, value_col: str, label: str) -> dict[str, object]:
    clean = df[[flag_col, value_col]].replace([np.inf, -np.inf], np.nan).dropna()
    group_true = clean.loc[clean[flag_col].astype(bool), value_col]
    group_false = clean.loc[~clean[flag_col].astype(bool), value_col]
    row: dict[str, object] = {
        "comparison": label,
        "metric": value_col,
        "n_true": len(group_true),
        "n_false": len(group_false),
        "mean_true": group_true.mean() if len(group_true) else np.nan,
        "mean_false": group_false.mean() if len(group_false) else np.nan,
        "median_true": group_true.median() if len(group_true) else np.nan,
        "median_false": group_false.median() if len(group_false) else np.nan,
    }
    if len(group_true) >= 2 and len(group_false) >= 2:
        row["ttest_p_value"] = stats.ttest_ind(group_true, group_false, equal_var=False).pvalue
        row["mannwhitney_p_value"] = stats.mannwhitneyu(
            group_true, group_false, alternative="two-sided"
        ).pvalue
    else:
        row["ttest_p_value"] = np.nan
        row["mannwhitney_p_value"] = np.nan
    return row


def run_group_tests(joined: pd.DataFrame, output_path: Path) -> pd.DataFrame:
    df = joined.copy()
    df["positive_revenue_growth_flag"] = df["revenue_growth_yoy"] > 0
    df["high_debt_flag"] = df["debt_to_assets"] >= df["debt_to_assets"].median()
    tests = [
        ("profitable_flag", "profitable vs unprofitable companies"),
        ("positive_revenue_growth_flag", "positive vs negative revenue growth companies"),
        ("high_cash_flag", "high vs low cash companies"),
        ("high_debt_flag", "high vs low debt companies"),
    ]
    rows = [_group_test(df, col, "total_laid_off", label) for col, label in tests]
    result = pd.DataFrame(rows)
    result.to_csv(output_path, index=False)
    return result


def _fit_model(formula: str, df: pd.DataFrame, model_type: str):
    clean = df.replace([np.inf, -np.inf], np.nan).dropna(
        subset=[
            col
            for col in [
                "profit_margin",
                "revenue_growth_yoy",
                "operating_margin",
                "debt_to_assets",
                "cash_to_assets",
                "log_revenue",
            ]
            if col in df.columns
        ]
    )
    if len(clean) < 8:
        return None, clean
    try:
        if model_type == "ols":
            return smf.ols(formula, data=clean).fit(cov_type="HC3"), clean
        return smf.glm(formula, data=clean, family=sm.families.Binomial()).fit(), clean
    except Exception as exc:  # statsmodels can fail on tiny/perfectly separated samples.
        LOGGER.warning("Model failed: %s", exc)
        return None, clean


def run_regressions(joined: pd.DataFrame, summary: pd.DataFrame, reports_dir: Path) -> pd.DataFrame:
    joined = joined.copy()
    joined["log_total_laid_off"] = np.log1p(joined["total_laid_off"])
    joined["log_revenue"] = np.log1p(joined["revenue"])

    summary = summary.copy()
    summary["log_revenue"] = np.log1p(summary["revenue"])
    summary["had_layoff_flag"] = summary["had_layoff_flag"].astype(int)

    model_a, clean_a = _fit_model(
        "log_total_laid_off ~ profit_margin + revenue_growth_yoy + operating_margin + "
        "debt_to_assets + cash_to_assets + log_revenue + C(layoff_year)",
        joined,
        "ols",
    )
    model_b, clean_b = _fit_model(
        "had_layoff_flag ~ profit_margin + revenue_growth_yoy + debt_to_assets + "
        "cash_to_assets + log_revenue + C(fiscal_year)",
        summary,
        "logit",
    )

    lines = [
        "# Regression Results",
        "",
        "Models are estimated on the available matched sample. Coefficients are associational and should not be interpreted as causal effects.",
        "",
    ]
    rows: list[dict[str, object]] = []
    diagnostics: list[dict[str, object]] = []
    for label, model, clean in [
        ("Model A: OLS predicting log layoff size", model_a, clean_a),
        ("Model B: logistic regression predicting company-year layoffs", model_b, clean_b),
    ]:
        lines.extend([f"## {label}", ""])
        if model is None:
            lines.append(
                "Model could not be estimated reliably on the available sample. "
                "The pipeline keeps running and reports this as a sample-size limitation."
            )
            lines.append("")
            continue
        diagnostics.append(
            {
                "model": label,
                "observations": int(model.nobs),
                "r_squared": getattr(model, "rsquared", np.nan),
                "aic": getattr(model, "aic", np.nan),
                "bic": getattr(model, "bic", np.nan),
            }
        )
        lines.append(f"- Observations: {int(model.nobs)}")
        if hasattr(model, "rsquared"):
            lines.append(f"- R-squared: {model.rsquared:.3f}")
        if hasattr(model, "aic"):
            lines.append(f"- AIC: {model.aic:.2f}")
        lines.append("")
        conf = model.conf_int()
        model_rows = []
        for term, coef in model.params.items():
            if term == "Intercept" or term.startswith("C("):
                continue
            row = {
                "model": label,
                "term": term,
                "coefficient": coef,
                "std_error": model.bse.get(term, np.nan),
                "p_value": model.pvalues.get(term, np.nan),
                "conf_low": conf.loc[term, 0],
                "conf_high": conf.loc[term, 1],
                "n": int(model.nobs),
            }
            rows.append(row)
            model_rows.append(row)
        if model_rows:
            table = pd.DataFrame(model_rows)[
                ["term", "coefficient", "std_error", "p_value", "conf_low", "conf_high"]
            ].round(4)
            lines.append(table.to_markdown(index=False))
            lines.append("")

    regression_md = reports_dir / "regression_results.md"
    regression_md.write_text("\n".join(lines), encoding="utf-8")
    coeffs = pd.DataFrame(rows)
    coeffs.to_csv(reports_dir / "regression_coefficients.csv", index=False)
    pd.DataFrame(diagnostics).to_csv(reports_dir / "regression_model_diagnostics.csv", index=False)
    return coeffs


def build_key_insights(
    joined: pd.DataFrame,
    corr: pd.DataFrame,
    group_tests: pd.DataFrame,
    reports_dir: Path,
) -> list[str]:
    total_events = len(joined)
    pct_profitable = joined["profitable_flag"].mean() * 100
    pct_positive_growth = (joined["revenue_growth_yoy"] > 0).mean() * 100
    pct_high_cash = joined["high_cash_flag"].mean() * 100
    top_company = (
        joined.groupby("company", as_index=False)["total_laid_off"].sum().sort_values(
            "total_laid_off", ascending=False
        )
    ).iloc[0]
    strategic = joined[joined["layoff_context_category"] == "strategic cost-cutting layoffs"]
    distressed = joined[joined["layoff_context_category"] == "distressed layoffs"]
    corr_total = corr[(corr["method"] == "spearman") & (corr["y_metric"] == "total_laid_off")]
    strongest = corr_total.loc[corr_total["coefficient"].abs().idxmax()]
    profit_corr = corr_total[corr_total["x_metric"] == "profit_margin"].iloc[0]
    debt_corr = corr_total[corr_total["x_metric"] == "debt_to_assets"].iloc[0]
    high_cash_large = joined[joined["high_cash_flag"]].sort_values("total_laid_off", ascending=False).head(3)
    weak_large = joined[
        (~joined["profitable_flag"]) | (joined["negative_revenue_growth_flag"]) | (joined["debt_to_assets"] >= 0.6)
    ].sort_values("total_laid_off", ascending=False).head(3)

    insights = [
        f"{pct_profitable:.1f}% of matched layoff events occurred at companies that were profitable in the most recent prior fiscal year.",
        f"{pct_positive_growth:.1f}% of matched layoff events occurred after a year with positive revenue growth.",
        f"{pct_high_cash:.1f}% of matched layoff events occurred at companies with above-median cash-to-assets ratios.",
        f"{top_company['company']} accounted for the largest total layoffs in the matched sample, with {top_company['total_laid_off']:,.0f} workers across recorded events.",
        f"Using Spearman correlation, {strongest['x_metric']} had the strongest relationship with total layoff size among tested financial metrics (rho={strongest['coefficient']:.2f}, p={strongest['p_value']:.3f}).",
        f"Profit margin's Spearman relationship with total layoff size was rho={profit_corr['coefficient']:.2f}, while debt-to-assets was rho={debt_corr['coefficient']:.2f}; this suggests financial weakness was not the only pattern in the matched sample.",
        f"{len(strategic)} events met the project's strict 'strategic cutter' definition: profitable, stable or positive revenue growth, and above-median cash-to-assets.",
        f"{len(distressed)} events were classified as distressed layoffs because the company was unprofitable or carried high debt by the project's threshold.",
    ]
    if not high_cash_large.empty:
        names = ", ".join(high_cash_large["company"].tolist())
        insights.append(f"The largest high-cash layoff events in the sample were concentrated at {names}.")
    if not weak_large.empty:
        names = ", ".join(weak_large["company"].tolist())
        insights.append(f"The largest weak-financial-context layoffs in the sample included {names}.")

    content = ["# Key Insights", "", "Generated from the pipeline outputs. These statements are descriptive and do not claim causation.", ""]
    content.extend([f"{i + 1}. {text}" for i, text in enumerate(insights)])
    (reports_dir / "key_insights.md").write_text("\n".join(content) + "\n", encoding="utf-8")
    return insights


def run_all(db_path: Path = DB_PATH, reports_dir: Path = REPORTS_DIR) -> None:
    ensure_directories()
    with duckdb.connect(str(db_path)) as con:
        joined = con.sql("SELECT * FROM layoffs_financials_joined").df()
        summary = con.sql("SELECT * FROM company_year_layoff_summary").df()
    corr = run_correlations(joined, reports_dir / "correlation_results.csv")
    group_tests = run_group_tests(joined, reports_dir / "group_comparison_tests.csv")
    run_regressions(joined, summary, reports_dir)
    build_key_insights(joined, corr, group_tests, reports_dir)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run_all()
