"""Fails if the fraud rules stop finding the planted fraud. Reads DuckDB instead of Snowflake.

The sample data is the same every time. The limits are a little below its normal results,
which are 69% and 74% for returns, and 100% and 93% for orders.
"""
import os
import sys
from pathlib import Path

import duckdb

sys.path.append(str(Path(__file__).parent.parent / "dbt"))
from score import CASES, postgres_rows, score  # noqa: E402

LOWEST = {"returns": (0.6, 0.65), "orders": (0.9, 0.85)}  # precision, recall

failed = False
with duckdb.connect(os.environ["DUCKDB_FILE"], read_only=True) as warehouse:
    for name, queries in CASES.items():
        flags = warehouse.execute(queries["flags"].replace("BOOLOR_AGG", "bool_or")).fetchall()
        answers = postgres_rows(queries["answers"])
        score(name, flags, answers)
        flagged = {row_id for row_id, is_flagged, _ in flags if is_flagged}
        fraud = {row_id for row_id, _ in answers} & {row_id for row_id, _, _ in flags}
        caught = len(flagged & fraud)
        precision, recall = caught / max(len(flagged), 1), caught / max(len(fraud), 1)
        if precision < LOWEST[name][0] or recall < LOWEST[name][1]:
            print(f"  FAIL: precision and recall must be at least {LOWEST[name]}")
            failed = True
sys.exit(failed)
