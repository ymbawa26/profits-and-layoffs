from __future__ import annotations

import pytest

from src.config import DB_PATH
from src.run_sql_pipeline import run_pipeline


@pytest.fixture(scope="session")
def sample_pipeline():
    run_pipeline(use_sample=True)
    return DB_PATH

