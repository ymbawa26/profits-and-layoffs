from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "profits_layoffs.duckdb"
REPORTS_DIR = ROOT / "reports"

st.set_page_config(
    page_title="Profits and Layoffs",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if not DB_PATH.exists():
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        joined = con.sql("SELECT * FROM layoffs_financials_joined").df()
        stats_df = con.sql("SELECT * FROM v_descriptive_stats").df()
        corr = pd.read_csv(REPORTS_DIR / "correlation_results.csv")
    return joined, stats_df, corr


def money(value: float) -> str:
    if pd.isna(value):
        return "n/a"
    return f"${value / 1_000_000_000:,.1f}B"


def pct(value: float) -> str:
    if pd.isna(value):
        return "n/a"
    return f"{value * 100:.1f}%"


def apply_optional_filter(df: pd.DataFrame, column: str, selected: list) -> pd.DataFrame:
    if not selected:
        return df
    return df[df[column].isin(selected)]


def display_metric_table(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    pct_cols = [
        "percentage_laid_off",
        "profit_margin",
        "revenue_growth_yoy",
        "cash_to_assets",
        "debt_to_assets",
    ]
    for col in pct_cols:
        if col in out.columns:
            out[col] = out[col].map(lambda value: pct(value) if pd.notna(value) else "n/a")
    if "total_laid_off" in out.columns:
        out["total_laid_off"] = out["total_laid_off"].map(lambda value: f"{value:,.0f}")
    return out


joined, stats_df, corr = load_data()

st.title("Profits and Layoffs: Are Tech Companies Cutting Workers Because They Have To?")

if joined.empty:
    st.info("Run `make run` first to generate the DuckDB database and analysis outputs.")
    st.stop()

stats_row = stats_df.iloc[0]

st.subheader("Executive Summary")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Matched public companies", f"{int(stats_row['matched_public_companies']):,}")
col2.metric("Layoff events analyzed", f"{int(stats_row['layoff_events']):,}")
col3.metric("Workers laid off", f"{stats_row['workers_laid_off']:,.0f}")
col4.metric("Events from profitable firms", pct(stats_row["pct_events_profitable"]))

st.sidebar.header("Filters")
years = sorted(joined["layoff_year"].dropna().unique().tolist())
companies = sorted(joined["company"].dropna().unique().tolist())
industries = sorted(joined["industry"].dropna().unique().tolist())
categories = sorted(joined["layoff_context_category"].dropna().unique().tolist())

year_filter = st.sidebar.multiselect("Year", years, default=years)
company_filter = st.sidebar.multiselect("Company", companies, placeholder="All companies")
industry_filter = st.sidebar.multiselect("Industry", industries, placeholder="All industries")
profit_filter = st.sidebar.selectbox("Profitability status", ["All", "Profitable", "Unprofitable"])
category_filter = st.sidebar.multiselect("Layoff category", categories, placeholder="All categories")

filtered = joined[joined["layoff_year"].isin(year_filter)].copy()
filtered = apply_optional_filter(filtered, "company", company_filter)
filtered = apply_optional_filter(filtered, "industry", industry_filter)
filtered = apply_optional_filter(filtered, "layoff_context_category", category_filter)
if profit_filter == "Profitable":
    filtered = filtered[filtered["profitable_flag"]]
elif profit_filter == "Unprofitable":
    filtered = filtered[~filtered["profitable_flag"]]

st.subheader("Data Explorer")
explorer_cols = [
    "company",
    "ticker",
    "layoff_date",
    "total_laid_off",
    "percentage_laid_off",
    "profit_margin",
    "revenue_growth_yoy",
    "cash_to_assets",
    "debt_to_assets",
    "layoff_context_category",
]
st.dataframe(
    display_metric_table(
        filtered[
            explorer_cols
        ].sort_values("total_laid_off", ascending=False)
    ),
    use_container_width=True,
    hide_index=True,
)

if filtered.empty:
    st.warning("No rows match the selected filters.")
    st.stop()

st.subheader("Main Relationship")
left, right = st.columns(2)
with left:
    fig = px.scatter(
        filtered,
        x="profit_margin",
        y="total_laid_off",
        color="layoff_context_category",
        size="total_laid_off",
        hover_name="company",
        title="Profit Margin vs Layoff Size",
        labels={"profit_margin": "Profit margin", "total_laid_off": "Workers laid off"},
        template="plotly_white",
    )
    st.plotly_chart(fig, use_container_width=True)
with right:
    fig = px.scatter(
        filtered,
        x="revenue_growth_yoy",
        y="total_laid_off",
        color="high_cash_flag",
        size="total_laid_off",
        hover_name="company",
        title="Revenue Growth vs Layoff Size",
        labels={"revenue_growth_yoy": "Revenue growth YoY", "total_laid_off": "Workers laid off"},
        template="plotly_white",
    )
    st.plotly_chart(fig, use_container_width=True)

st.caption("All relationships are descriptive associations. They are not causal estimates.")
st.dataframe(
    corr.sort_values("p_value").round(4),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Company Outliers")
outlier_tabs = st.tabs(["Profitable with large layoffs", "High cash with layoffs", "Negative growth with layoffs"])
with outlier_tabs[0]:
    st.dataframe(
        display_metric_table(
            joined[joined["profitable_flag"]].sort_values("total_laid_off", ascending=False).head(10)[
                explorer_cols
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )
with outlier_tabs[1]:
    st.dataframe(
        display_metric_table(
            joined[joined["high_cash_flag"]].sort_values("total_laid_off", ascending=False).head(10)[
                explorer_cols
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )
with outlier_tabs[2]:
    st.dataframe(
        display_metric_table(
            joined[joined["negative_revenue_growth_flag"]].sort_values("total_laid_off", ascending=False).head(10)[
                explorer_cols
            ]
        ),
        use_container_width=True,
        hide_index=True,
    )

st.subheader("Statistical Results")
st.caption(
    "The sample dashboard keeps model output compact. Full generated files remain available in the reports folder."
)

coeff_path = REPORTS_DIR / "regression_coefficients.csv"
diagnostics_path = REPORTS_DIR / "regression_model_diagnostics.csv"
group_path = REPORTS_DIR / "group_comparison_tests.csv"

if diagnostics_path.exists() and diagnostics_path.stat().st_size:
    diagnostics = pd.read_csv(diagnostics_path)
    st.dataframe(diagnostics.round(3), use_container_width=True, hide_index=True)

if coeff_path.exists() and coeff_path.stat().st_size:
    coeffs = pd.read_csv(coeff_path)
    if not coeffs.empty:
        coeffs_display = coeffs[
            ["model", "term", "coefficient", "std_error", "p_value", "conf_low", "conf_high", "n"]
        ].round(4)
        st.dataframe(coeffs_display, use_container_width=True, hide_index=True)

        plot = coeffs[coeffs["model"].str.startswith("Model A")].copy()
        if not plot.empty:
            plot["error_plus"] = plot["conf_high"] - plot["coefficient"]
            plot["error_minus"] = plot["coefficient"] - plot["conf_low"]
            fig = px.scatter(
                plot.sort_values("coefficient"),
                x="coefficient",
                y="term",
                error_x="error_plus",
                error_x_minus="error_minus",
                title="Model A Coefficients With 95% Confidence Intervals",
                labels={"coefficient": "Coefficient", "term": ""},
                template="plotly_white",
            )
            fig.add_vline(x=0, line_color="#9ca3af", line_width=1)
            st.plotly_chart(fig, use_container_width=True)
else:
    st.warning("Regression coefficient output has not been generated yet.")

if group_path.exists() and group_path.stat().st_size:
    st.markdown("**Group comparison tests**")
    group_tests = pd.read_csv(group_path)
    st.dataframe(group_tests.round(4), use_container_width=True, hide_index=True)

with st.expander("Plain-English interpretation"):
    st.write(
        "The models estimate whether financial metrics are associated with layoff size or company-year layoff incidence. "
        "Because the sample is small and observational, the results are best read as directional evidence, not proof that any financial metric caused layoffs."
    )

st.subheader("Methodology")
st.markdown(
    """
The project combines a layoff event file, a transparent manual company matching table, and SEC Financial Statement Data Sets.
Financial statement tags are normalized into comparable metrics such as revenue, net income, assets, liabilities, and cash.
Layoff events are joined to the most recent prior annual financials to reduce future-information leakage.

The analysis uses correlations, group comparison tests, OLS regression, logistic regression, outlier definitions, and robustness-oriented views.
Correlation is not causation: the results show whether layoff intensity is associated with financial measures, not whether those measures caused layoffs.
"""
)
