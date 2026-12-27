# E-commerce Fraud and Return Abuse Platform

[![Tests](https://github.com/chakri5225/ecommerce-fraud-platform/actions/workflows/tests.yml/badge.svg)](https://github.com/chakri5225/ecommerce-fraud-platform/actions/workflows/tests.yml)

Online marketplaces lose money to sellers who fake their own orders and to shoppers
who abuse returns. This project builds the data platform that finds them, on about
99,000 real marketplace orders with simulated fraud scenarios added.

## Progress

- [x] 1. Source database and daily replay (Postgres, Docker, Python)
- [x] 2. CDC ingestion into Snowflake
- [x] 3. dbt models, tests and snapshots
- [x] 4. Airflow orchestration
- [ ] 5. Terraform and GitHub Actions
- [ ] 6. LLM classification of return reasons
- [ ] 7. Power BI dashboard

## What is real and what is simulated

| Real, from Olist | Simulated by this project |
|---|---|
| Orders with their dates and statuses, items, payments, sellers, products, customer areas and review text (2016 to 2018) | Returns, devices, IP addresses and card fingerprints |
| | About 7,500 extra orders from invented accounts, both fraudulent and honest |
| | All fraud, plus the answer key that says where it is |

- Real orders are loaded unchanged. No real customer or seller is ever marked as a fraudster.
- Invented orders copy the timing and price level of random real ones, so they blend in.
- Olist gives no time for statuses such as `canceled`, so the replay assumes two days
  after the last known step.
- `updated_at` on orders is added by this project. Olist's large map coordinates file is not used.

**Data credit:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). It is for
non-commercial use, so this repository links to it and does not include it.

## Run step 1

1. Install Docker Desktop and start it.
2. Download the dataset from the Kaggle link above (free account) and put the zip in
   `data\raw`. You don't need to unzip it.
3. Open PowerShell and run these one at a time:

```powershell
cd D:\fraud-platform
copy .env.example .env
docker compose up -d --wait postgres
docker compose build generator
docker compose run --rm generator seed
docker compose run --rm generator verify
docker compose exec postgres psql -U shop -d shop -f /queries/explore.sql
docker compose run --rm generator simulate
```

| Command | What it does |
|---|---|
| `up` | Starts Postgres and creates the empty tables |
| `seed` | Loads the shop's history up to 31 May 2018 |
| `verify` | Checks that every real order is loaded and that returns, dates and refunds agree |
| `explore.sql` | Shows the shop's size, three fraud clues and the answer key |
| `simulate` | Moves the shop forward one day (`simulate --days 7` for a week) |

`simulate` replays what really happened next: that day's orders arrive, and earlier
orders get approved, shipped and delivered at their real times. Those inserts and
updates are what CDC (change data capture) picks up in step 2. The replay runs until
31 August 2018.

To stop and keep the data: `docker compose stop`. To delete the database:
`docker compose down -v`.

## Run step 2

Follow [docs/step-2-cdc.md](docs/step-2-cdc.md). It sets up Airbyte and Snowflake, one small
part at a time.

![Airbyte sync history: one sync that did not complete, then two that succeeded](docs/images/airbyte-syncs.png)

*The first load was about 584,000 records. The connection to Postgres dropped partway, and
the next sync finished the job. After one new day in the shop, CDC loaded only the 1,090
records that were new or changed. The order counts in Snowflake then matched Postgres.*

## Run step 3

Follow [docs/step-3-dbt.md](docs/step-3-dbt.md). dbt cleans the raw data, applies the fraud
rules, tests the result and keeps the history of every order and return.

| Main table (`FRAUD_ANALYTICS.MARTS`) | One row is |
|---|---|
| `fct_return_risk` | a return, with the fraud rules it breaks |
| `fct_order_risk` | an order and seller, with signs that the seller bought from itself |
| `customer_risk`, `seller_risk` | a person or a seller, with a risk level |
| `daily_summary` | a day, with sales, refunds and flagged amounts |

Results on **simulated fraud**, measured in Snowflake against the answer key, with the shop at
2 June 2018 (7,771 returns and 87,482 orders with items):

| | Precision | Recall |
|---|---|---|
| Return abuse | 74% | 72% |
| Fake seller orders | 99% | 91% |

| Pattern | Caught |
|---|---|
| Empty box | 299 of 301 |
| Return ring | 139 of 152 |
| "Not received" abuse | 198 of 289 |
| Serial returner | 326 of 598 |
| Fake seller | 914 of 1,004 |

Precision is the share of flagged cases that are really fraud. Recall is the share of all
fraud that was flagged. Serial returners are the hardest, because each return is judged only
on what was known when it was requested, and honest picky shoppers look much the same.

The fraud is simulated, so these numbers show that the method works on planted patterns.
They don't predict how it would do in a real shop.

## Run step 4

Follow [docs/step-4-airflow.md](docs/step-4-airflow.md). Airflow runs the whole day in order:
new orders, sync to Snowflake, dbt, scoring and a list of returns to review before refunding.
A second pipeline checks every hour that changes aren't piling up in Postgres.

Airbyte and Airflow together need more memory than a small laptop has. So the daily pipeline
waits until Snowflake matches Postgres, however the sync was started, and then carries on.

![Airflow showing the daily_fraud_pipeline run with all eight tasks green](docs/images/airflow-daily-run.png)

*A finished daily run on real Snowflake. The 1m 22s covers only the last part of the run, from
dbt onward. It leaves out the Airbyte sync, which ran while Airflow was stopped.*

## Run step 5

Follow [docs/step-5-terraform-ci.md](docs/step-5-terraform-ci.md).

- **Terraform** describes the Snowflake warehouses, databases, roles, logins, permissions and
  spending limit. It took over the ones that already existed without recreating them, and it
  refuses to delete them.
- **GitHub Actions** tests every push: the full pipeline from Postgres through dbt, the
  Airflow pipelines and the Terraform files. It uses made-up data and DuckDB in place of
  Olist and Snowflake, so it needs no passwords. It also fails if the fraud rules stop
  finding the planted fraud.

## The data

| Table (schema `shop`) | One row is | Source |
|---|---|---|
| `customers` | the buyer on one order; `customer_unique_id` is the person | Olist |
| `sellers`, `products`, `category_translation` | a merchant, an item for sale, a category name in English | Olist |
| `orders`, `order_items`, `order_payments` | a purchase, each item in it, each payment for it | Olist |
| `order_reviews` | a review, often with a comment in Portuguese | Olist |
| `checkout_sessions` | the device, IP address and card used for an order | simulated |
| `seller_logins` | the device and IP address a seller works from | simulated |
| `returns` | one returned item, with the typed reason and the warehouse weight | simulated |

| Fraud pattern | What happens | Clue in the data |
|---|---|---|
| Fake seller | The seller buys from itself to look popular | Buyers use the seller's device or IP address, and leave gushing 5-star reviews |
| Empty box | The customer sends back a box without the item | Returned weight is far below the product weight |
| Not received | The customer claims delivered orders never came, again and again | Repeated `not_received` claims from one person |
| Return ring | One person runs several accounts | Shared device and card, same area |
| Serial returner | The customer uses items and returns most of them | Very high return rate |

Honest customers can look suspicious too: some families share a device, some shoppers
return a lot, some forget a part in the box. So simple rules will raise false alarms.

The schema `lab` holds the answer key. The pipeline must never read it; it is only for
scoring the results.
