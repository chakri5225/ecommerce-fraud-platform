"""Checks that changes aren't piling up in Postgres.

Postgres keeps every change until Airbyte collects it. If Airbyte stops for too long, those
changes slowly fill the disk. This check reads only Postgres, so it costs no Snowflake credits.
"""
from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

with DAG(
    dag_id="hourly_cdc_check",
    description="Fails if too many changes are waiting for Airbyte",
    schedule="@hourly",
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Chicago"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=1)},
    tags=["fraud"],
    doc_md=__doc__,
) as dag:
    BashOperator(
        task_id="check_waiting_changes",
        bash_command="/home/airflow/pipeline/bin/python /project/airflow/scripts/check_slot.py",
    )
