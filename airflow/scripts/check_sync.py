"""Exits 0 when Snowflake holds the same data as Postgres, or 99 when it doesn't yet."""
import sys

from score import postgres_rows, snowflake_rows

QUERY = """
    SELECT 'orders ' || order_status, COUNT(*) FROM {schema}.orders GROUP BY order_status
    UNION ALL SELECT 'returns ' || return_status, COUNT(*) FROM {schema}.returns GROUP BY return_status
    UNION ALL SELECT 'order_items', COUNT(*) FROM {schema}.order_items
    UNION ALL SELECT 'order_payments', COUNT(*) FROM {schema}.order_payments
    UNION ALL SELECT 'order_reviews', COUNT(*) FROM {schema}.order_reviews
    UNION ALL SELECT 'customers', COUNT(*) FROM {schema}.customers
    UNION ALL SELECT 'checkout_sessions', COUNT(*) FROM {schema}.checkout_sessions
"""

postgres = dict(postgres_rows(QUERY.format(schema="shop")))
snowflake = dict(snowflake_rows(QUERY.format(schema="FRAUD_RAW.SHOP")))
different = sorted(k for k in postgres.keys() | snowflake.keys() if postgres.get(k, 0) != snowflake.get(k, 0))
if different:
    print("Snowflake doesn't match Postgres yet. If no sync is running, start one in Airbyte.")
    for name in different:
        print(f"  {name:<24} Postgres {postgres.get(name, 0):>8,}   Snowflake {snowflake.get(name, 0):>8,}")
    sys.exit(99)
print("Snowflake matches Postgres.")
