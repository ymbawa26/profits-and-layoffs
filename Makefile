.PHONY: setup test run charts report app clean

setup:
	python -m pip install --upgrade pip
	python -m pip install -r requirements.txt

test:
	pytest -q

run:
	python -m src.run_sql_pipeline --sample

charts:
	python -m src.visualizations

report:
	python -m src.generate_report

static:
	python -m src.build_static_site

app:
	streamlit run app/streamlit_app.py

clean:
	rm -f data/processed/*.csv data/processed/*.duckdb data/processed/*.duckdb.wal
	rm -f charts/*.png reports/correlation_results.csv reports/group_comparison_tests.csv reports/regression_results.md reports/key_insights.md reports/final_report.md
