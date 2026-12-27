# Step 4: run the whole pipeline with Airflow

So far you ran each part by hand. **Airflow** runs them in the right order, on a schedule,
retries what fails, and keeps the logs. A pipeline in Airflow is called a DAG.

```
daily_fraud_pipeline (6 AM, Dallas time)

simulate_day -> start_sync -> wait_for_snowflake -> dbt_staging -> dbt_snapshots -> dbt_marts -> score
                                                                                             -> fraud_report
```

| Task | What it does |
|---|---|
| `simulate_day` | One new day in the shop |
| `start_sync` | Asks Airbyte to sync, if Airbyte is running and connected (part F) |
| `wait_for_snowflake` | Checks every 3 minutes until Snowflake matches Postgres |
| `dbt_staging`, `dbt_snapshots`, `dbt_marts` | Build and test the models, and keep the history |
| `score` | Compares the flags with the answer key |
| `fraud_report` | Lists the returns flagged that day, and saves them in `reports` |

Step 6 adds two more tasks, `classify_messages` and `dbt_reasons`.

A second DAG, `hourly_cdc_check`, fails if too many changes are waiting for Airbyte.

**Airflow and Airbyte don't run together here.** Airflow uses about 1 GB of memory and
Airbyte much more. Because `wait_for_snowflake` only looks at the data, you can stop Airflow,
sync, and start it again. It remembers where it was.

## Part A: start Airflow

Airbyte should be stopped.

```powershell
cd D:\fraud-platform
```
```powershell
docker compose up -d --build airflow
```

The first time takes a few minutes. Wait one more minute, then open http://localhost:8080.
There is no login, because only your computer can open it. Click **Dags** to see both.

## Part B: start a run

1. Turn on the switch for `hourly_cdc_check`. It runs once right away and should turn green.
2. Turn on the switch for `daily_fraud_pipeline`. **This also starts a run right away, so
   don't press Trigger too**, or the shop moves two days.
3. Open the run. `simulate_day` and `start_sync` turn green, and `wait_for_snowflake` keeps
   waiting. That is correct: the new day isn't in Snowflake yet.

## Part C: sync, with Airflow stopped

```powershell
docker compose stop airflow
```
```powershell
cd D:\airbyte
```
```powershell
.\abctl local install --low-resource-mode
```

Open http://localhost:8000, press **Sync now**, and wait until it succeeds. Then:

```powershell
.\abctl local uninstall
```
```powershell
cd D:\fraud-platform
```
```powershell
docker compose start airflow
```

## Part D: watch it finish

Within a few minutes `wait_for_snowflake` turns green, and the rest follows. Click
`fraud_report` and open its **Logs** to see the flagged returns. The full list is a file in
`D:\fraud-platform\reports`.

### If a task turns red

1. Open its logs and fix the cause.
2. Click the red task and choose **Clear**, with **Downstream** selected. The tasks after it
   show `upstream_failed` and never ran, and Downstream makes them run too.
3. Airflow continues from there.

**Never clear `simulate_day` once it has worked**, and don't trigger a new run to recover.
Either one moves the shop forward another day.

## Part E: see the history

In Snowflake:

```sql
SELECT ORDER_ID, ORDER_STATUS, DBT_VALID_FROM, DBT_VALID_TO
FROM FRAUD_ANALYTICS.SNAPSHOTS.ORDERS_HISTORY
QUALIFY COUNT(*) OVER (PARTITION BY ORDER_ID) > 1
ORDER BY ORDER_ID, DBT_VALID_FROM
LIMIT 10;
```

Each order has two rows: the old status, with the time it ended, and the new one. Airbyte
overwrote the old status, but the snapshot kept both.

## Part F: optional, let Airflow start the sync

This needs enough memory to run both. Add three lines to `.env`:

```
AIRBYTE_CONNECTION_ID=
AIRBYTE_CLIENT_ID=
AIRBYTE_CLIENT_SECRET=
```

The connection ID is the long code after `/connections/` in the address bar when you open
your connection. `.\abctl local credentials` shows the other two. Then run
`docker compose up -d airflow`.

## When you're done for the day

Turn off both switches, so no run starts at 6 AM, and stop everything:

```powershell
docker compose --profile airflow stop
```

Turning a switch on again later starts a run right away if one was due while it was off.
