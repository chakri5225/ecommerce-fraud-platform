# Step 3: find the fraud with dbt

Snowflake now holds a raw copy of the shop. **dbt** turns it into answers. Each dbt model is
one SQL file that builds one table or view, and dbt runs them in the right order and tests
the results.

```
FRAUD_RAW.SHOP  ->  STAGING     ->  INTERMEDIATE  ->  MARTS
raw copy            clean names     joins and         fraud flags,
                    and types       history           risk levels
                                         SNAPSHOTS: every past version of orders and returns
```

dbt does its work inside Snowflake, so it needs little memory. Stop Airbyte first if your
laptop is slow: `.\abctl local uninstall` in `D:\airbyte` keeps your setup.

## Part A: let dbt into Snowflake

```powershell
cd D:\fraud-platform
```
```powershell
docker compose run --rm snowflake-keys
```

It should keep your Airbyte key and make a new one for dbt. Open the new script:

```powershell
notepad snowflake\keys\dbt_setup.sql
```

Copy all of it into a new Snowflake SQL worksheet and choose **Run All**. The last result
should be `dbt is ready`.

## Part B: tell dbt your Snowflake address

```powershell
notepad .env
```

Add this line at the end, with the address you used as Host in Airbyte. Save and close.

```
SNOWFLAKE_ACCOUNT=yourorg-youraccount.snowflakecomputing.com
```

## Part C: check the connection

```powershell
docker compose build dbt
```
```powershell
docker compose run --rm dbt debug --connection
```

Look for `Connection test: [OK connection ok]`.

## Part D: build and test everything

```powershell
docker compose run --rm dbt build
```

It should end with `PASS=72 WARN=1 ERROR=0`. The warning is expected: about 200 real Olist
orders were paid with a different total than their items add up to. dbt reports it without
stopping.

## Part E: score the result

```powershell
docker compose up -d --wait postgres
```
```powershell
docker compose run --rm score
```

This compares the flags with the answer key, which dbt never sees.

- **Precision:** of everything flagged, how much is really fraud.
- **Recall:** of all the real fraud, how much was flagged.

With the shop at 2 June 2018 (88,152 orders), expect about 74% precision and 72% recall for
returns, and 99% and 91% for orders.

## Part F: see history being kept

1. Move the shop forward: `docker compose run --rm generator simulate`
2. Sync in Airbyte.
3. Run `docker compose run --rm dbt build` again. It now processes only recent rows.
4. In Snowflake, look at an order that changed:

```sql
SELECT ORDER_ID, ORDER_STATUS, DBT_VALID_FROM, DBT_VALID_TO
FROM FRAUD_ANALYTICS.SNAPSHOTS.ORDERS_HISTORY
QUALIFY COUNT(*) OVER (PARTITION BY ORDER_ID) > 1
ORDER BY ORDER_ID, DBT_VALID_FROM
LIMIT 10;
```

Airbyte overwrote the old status, but the snapshot kept both.

## How the fraud rules work

| Rule | Flags | Why it isn't perfect |
|---|---|---|
| Empty box | The parcel weighs less than half of the product | Very reliable |
| Repeat "never arrived" | The person claimed this before | Misses the first claim |
| Shared device | Three or more people use one device | Misses a ring's first orders |
| High return rate | Two or more earlier returns, at least half of what was delivered | Flags honest picky shoppers, and misses early abuse |
| Own seller | The order came from the seller's device or IP address, or the buyer keeps returning to one seller | Misses careful buyers at first |

Each return is judged only on what was known **when it was requested**. Using later
information would give better scores that no real shop could reach.

The limits are in `dbt/dbt_project.yml`. Change one, run `dbt build --full-refresh`, and score
again to see precision and recall trade off.
