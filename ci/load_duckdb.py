"""Copies the shop from Postgres into DuckDB, standing in for Airbyte and Snowflake in the
automatic tests. DuckDB is a free database that runs inside the test itself.

Like Airbyte, it stamps each row with the time it was loaded, and rows that didn't change
keep their old stamp. dbt's incremental models rely on that. The answer key is not copied.

Usage: python ci/load_duckdb.py <DuckDB file>
"""
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import psycopg

TYPES = {"text": "VARCHAR", "inet": "VARCHAR", "bool": "BOOLEAN", "int4": "INTEGER", "numeric": "DECIMAL(38, 9)", "timestamp": "TIMESTAMP"}
now = datetime.now(timezone.utc).replace(tzinfo=None)

with psycopg.connect() as shop, duckdb.connect(sys.argv[1]) as warehouse, tempfile.TemporaryDirectory() as temp:
    warehouse.execute("CREATE SCHEMA IF NOT EXISTS shop")
    tables = {}
    for table, column, kind in shop.execute(
            """SELECT table_name, column_name, udt_name FROM information_schema.columns
               WHERE table_schema = 'shop' ORDER BY table_name, ordinal_position"""):
        tables.setdefault(table, {})[column] = TYPES[kind]

    for table, columns in tables.items():
        file = Path(temp, f"{table}.csv")
        with file.open("wb") as out, shop.cursor().copy(f"COPY shop.{table} TO STDOUT (FORMAT csv, HEADER)") as rows:
            for chunk in rows:
                out.write(chunk)
        warehouse.execute(f"CREATE OR REPLACE TEMP TABLE latest AS SELECT * FROM read_csv(?, header = true, columns = {columns})", [str(file)])
        warehouse.execute(f"""CREATE TABLE IF NOT EXISTS shop.{table} AS
            SELECT *, now()::TIMESTAMP AS _airbyte_extracted_at, NULL::VARCHAR AS _ab_cdc_deleted_at FROM latest LIMIT 0""")
        # Take out rows that changed or are gone, then add the ones that are missing
        names = ", ".join(columns)
        warehouse.execute(f"DELETE FROM shop.{table} WHERE hash({names}) NOT IN (SELECT hash({names}) FROM latest)")
        warehouse.execute(f"""INSERT INTO shop.{table} SELECT *, ?, NULL FROM latest
            WHERE hash({names}) NOT IN (SELECT hash({names}) FROM shop.{table})""", [now])
        total, new = warehouse.execute(f"SELECT count(*), count(*) FILTER (_airbyte_extracted_at = ?) FROM shop.{table}", [now]).fetchone()
        print(f"{table}: {total:,} rows, {new:,} new or changed")
