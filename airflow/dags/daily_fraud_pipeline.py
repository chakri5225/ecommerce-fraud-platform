"""One day in the shop, from new orders to scored fraud flags.

Airflow and Airbyte are too heavy to run together on a small laptop, so this pipeline
doesn't need them to. It waits until Snowflake matches Postgres, however the sync was
started, and then carries on.
"""
from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.sensors.bash import BashSensor
from airflow.sdk import DAG

PYTHON = "/home/airflow/pipeline/bin/python"
DBT = "cd /project/dbt && /home/airflow/pipeline/bin/dbt"

with DAG(
    dag_id="daily_fraud_pipeline",
    description="New shop day, sync to Snowflake, dbt, fraud report",
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Chicago"),
    catchup=False,        # don't make up for days when the laptop was off
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    tags=["fraud"],
    doc_md=__doc__,
) as dag:
    simulate_day = BashOperator(
        task_id="simulate_day",
        bash_command=f"{PYTHON} /project/generator/main.py simulate",
        retries=0,        # a repeat would move the shop forward one more day
    )

    start_sync = BashOperator(
        task_id="start_sync",
        bash_command=f"{PYTHON} /project/airflow/scripts/start_sync.py",
    )

    wait_for_snowflake = BashSensor(
        task_id="wait_for_snowflake",
        bash_command=f"{PYTHON} /project/airflow/scripts/check_sync.py",
        retry_exit_code=99,               # 99 means "not yet"; anything else is a real error
        mode="reschedule",                # frees its slot between checks
        poke_interval=timedelta(minutes=3),
        timeout=timedelta(hours=6),
    )

    dbt_staging = BashOperator(
        task_id="dbt_staging",
        # "cautious" leaves tests that also need the marts for the marts task
        bash_command=f"{DBT} build --select staging --indirect-selection cautious",
    )

    dbt_snapshots = BashOperator(
        task_id="dbt_snapshots",
        bash_command=f"{DBT} snapshot",
    )

    dbt_marts = BashOperator(
        task_id="dbt_marts",
        bash_command=f"{DBT} build --select intermediate marts",
    )

    score = BashOperator(
        task_id="score",
        bash_command=f"{PYTHON} /project/dbt/score.py",
    )

    fraud_report = BashOperator(
        task_id="fraud_report",
        bash_command=f"{PYTHON} /project/airflow/scripts/fraud_report.py",
    )

    # Off to the side, so a problem with the AI service never holds up the fraud report
    classify_messages = BashOperator(
        task_id="classify_messages",
        bash_command=f"{PYTHON} /project/llm/classify.py",
    )

    dbt_reasons = BashOperator(
        task_id="dbt_reasons",
        bash_command=f"{DBT} build --select source:llm+",
    )

    simulate_day >> start_sync >> wait_for_snowflake
    wait_for_snowflake >> dbt_staging >> dbt_snapshots >> dbt_marts >> [score, fraud_report]
    dbt_marts >> classify_messages >> dbt_reasons
