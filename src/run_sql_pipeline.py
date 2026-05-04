from __future__ import annotations

import argparse
import logging
from pathlib import Path

import duckdb

from src import generate_report, statistical_analysis, visualizations
from src.company_matching import read_company_match
from src.config import (
    COMPANY_MATCH_CSV,
    DB_PATH,
    PROCESSED_DIR,
    RAW_LAYOFFS_CSV,
    RAW_SEC_DIR,
    SAMPLE_COMPANY_MATCH_CSV,
    SAMPLE_LAYOFFS_CSV,
    SAMPLE_SEC_DIR,
    SQL_DIR,
    ensure_directories,
)
from src.load_layoffs import read_layoffs
from src.load_sec_data import read_sec_data

LOGGER = logging.getLogger(__name__)
SQL_FILES = [
    "00_schema.sql",
    "01_clean_layoffs.sql",
    "02_clean_sec_submissions.sql",
    "03_extract_financial_metrics.sql",
    "04_build_company_year_metrics.sql",
    "05_join_layoffs_financials.sql",
    "06_analysis_views.sql",
    "07_quality_checks.sql",
]


def _register_input_tables(con: duckdb.DuckDBPyConnection, use_sample: bool) -> None:
    layoffs_path = SAMPLE_LAYOFFS_CSV if use_sample else RAW_LAYOFFS_CSV
    match_path = SAMPLE_COMPANY_MATCH_CSV if use_sample else COMPANY_MATCH_CSV
    sec_dir = SAMPLE_SEC_DIR if use_sample else RAW_SEC_DIR
    LOGGER.info("Loading layoffs from %s", layoffs_path)
    layoffs = read_layoffs(layoffs_path)
    company_match = read_company_match(match_path)
    sec_sub, sec_num = read_sec_data(sec_dir)
    con.register("layoffs_df", layoffs)
    con.register("company_match_df", company_match)
    con.register("sec_sub_df", sec_sub)
    con.register("sec_num_df", sec_num)
    con.sql("CREATE OR REPLACE TABLE raw_layoffs AS SELECT * FROM layoffs_df")
    con.sql("CREATE OR REPLACE TABLE raw_company_match AS SELECT * FROM company_match_df")
    con.sql("CREATE OR REPLACE TABLE raw_sec_submissions AS SELECT * FROM sec_sub_df")
    con.sql("CREATE OR REPLACE TABLE raw_sec_numbers AS SELECT * FROM sec_num_df")


def _run_sql_files(con: duckdb.DuckDBPyConnection) -> None:
    for filename in SQL_FILES:
        path = SQL_DIR / filename
        LOGGER.info("Running %s", filename)
        con.execute(path.read_text(encoding="utf-8"))


def _export_outputs(con: duckdb.DuckDBPyConnection, output_dir: Path) -> None:
    outputs = [
        "clean_layoffs",
        "company_year_financials",
        "layoffs_financials_joined",
        "company_year_layoff_summary",
    ]
    for table in outputs:
        path = output_dir / f"{table}.csv"
        con.sql(f"COPY (SELECT * FROM {table}) TO '{path}' (HEADER, DELIMITER ',')")


def run_pipeline(use_sample: bool = False, db_path: Path = DB_PATH) -> None:
    ensure_directories()
    if db_path.exists():
        db_path.unlink()
    with duckdb.connect(str(db_path)) as con:
        _register_input_tables(con, use_sample=use_sample)
        _run_sql_files(con)
        failed = con.sql("SELECT * FROM data_quality_checks WHERE NOT passed").df()
        if not failed.empty:
            raise RuntimeError(f"Data quality checks failed:\n{failed.to_string(index=False)}")
        _export_outputs(con, PROCESSED_DIR)
    statistical_analysis.run_all(db_path=db_path)
    visualizations.generate_all(db_path=db_path)
    generate_report.run_all(db_path=db_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the profits and layoffs analytics pipeline.")
    parser.add_argument("--sample", action="store_true", help="Use small sample files from data/sample.")
    return parser.parse_args()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parse_args()
    run_pipeline(use_sample=args.sample)

