"""Fails if Postgres is holding more than 1 GB of changes for Airbyte."""
import sys

from score import postgres_rows

LIMIT_MB = 1024

rows = postgres_rows("""
    SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn) / 1024 / 1024
    FROM pg_replication_slots WHERE slot_name = 'airbyte_slot'""")
if not rows:
    sys.exit("The replication slot airbyte_slot is missing. See part A of docs/step-2-cdc.md.")
waiting = float(rows[0][0])
print(f"Changes waiting for Airbyte: {waiting:,.0f} MB (limit {LIMIT_MB:,} MB)")
if waiting > LIMIT_MB:
    sys.exit("Too many changes are waiting. Start Airbyte and run a sync.")
