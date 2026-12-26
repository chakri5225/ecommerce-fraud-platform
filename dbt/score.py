"""Compares what the dbt models flagged with the answer key.

The models never see the answer key. It stays in Postgres (schema lab), and only this
script reads both sides.

  precision: of everything flagged, how much is really fraud
  recall:    of all real fraud, how much was flagged
"""
import os
import warnings

import psycopg
import snowflake.connector

warnings.filterwarnings("ignore", category=FutureWarning, module="snowflake")

CASES = {
    "returns": {
        "flags": "SELECT return_id, is_flagged, refund_amount FROM MARTS.FCT_RETURN_RISK",
        "answers": "SELECT return_id, pattern FROM lab.fraud_returns",
    },
    "orders": {
        "flags": "SELECT order_id, BOOLOR_AGG(is_flagged), SUM(amount) FROM MARTS.FCT_ORDER_RISK GROUP BY order_id",
        "answers": "SELECT order_id, pattern FROM lab.fraud_orders",
    },
}


def snowflake_rows(query):
    account = os.environ["SNOWFLAKE_ACCOUNT"].strip().removeprefix("https://").removesuffix(".snowflakecomputing.com")
    with snowflake.connector.connect(
        account=account, user="DBT_USER", role="DBT_ROLE", private_key_file="/keys/dbt_key.p8",
        warehouse="TRANSFORM_WH", database="FRAUD_ANALYTICS",
    ) as conn:
        return conn.cursor().execute(query).fetchall()


def postgres_rows(query):
    with psycopg.connect() as conn:  # connection details come from docker-compose.yml
        return conn.execute(query).fetchall()


def percent(part, whole):
    return f"{100 * part / whole:.0f}%" if whole else "n/a"


def score(name, flags, answers):
    amounts = {row_id: amount for row_id, _, amount in flags}
    flagged = {row_id for row_id, is_flagged, _ in flags if is_flagged}
    # Leave out fraud that has not been copied to Snowflake yet
    fraud = {row_id: pattern for row_id, pattern in answers if row_id in amounts}
    caught = flagged & fraud.keys()
    print(f"\n{name.upper()}: {len(amounts):,} checked, {len(fraud):,} are fraud, {len(flagged):,} were flagged")
    print(f"  precision {percent(len(caught), len(flagged))}   recall {percent(len(caught), len(fraud))}   "
          f"fraud caught R$ {sum(amounts[i] for i in caught):,.0f} of R$ {sum(amounts[i] for i in fraud):,.0f}")
    for pattern in sorted(set(fraud.values())):
        cases = {i for i, p in fraud.items() if p == pattern}
        print(f"  {pattern:<16} caught {len(cases & caught):>5,} of {len(cases):>5,}  ({percent(len(cases & caught), len(cases))})")


if __name__ == "__main__":
    for name, queries in CASES.items():
        score(name, snowflake_rows(queries["flags"]), postgres_rows(queries["answers"]))
