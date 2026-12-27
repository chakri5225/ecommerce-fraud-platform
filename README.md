# E-commerce Fraud and Return Abuse Platform

[![Tests](https://github.com/chakri5225/ecommerce-fraud-platform/actions/workflows/tests.yml/badge.svg)](https://github.com/chakri5225/ecommerce-fraud-platform/actions/workflows/tests.yml)

Online marketplaces lose money to sellers who fake their own orders and to shoppers
who abuse returns. This project builds the data platform that finds them, on about
81,000 real marketplace orders with simulated returns and fraud added.

## Architecture

```mermaid
flowchart LR
    pg[("<b>Postgres</b><br/>real orders,<br/>simulated returns<br/>and fraud")] -- "Airbyte<br/>CDC" --> raw

    subgraph snowflake [Snowflake]
        raw[("Raw<br/>tables")] -- "dbt" --> staging[("Staging,<br/>snapshots")] -- "dbt" --> marts[("Fraud<br/>marts")]
    end

    staging --> llm["<b>Gemini</b><br/>reads why<br/>people complain"] --> marts
    marts --> bi["<b>Power BI</b><br/>dashboard"]
    marts --> report["Daily list<br/>of returns<br/>to review"]
```

| Around the data flow | What it does |
|---|---|
| **Docker** | Runs Postgres, Airbyte, dbt, Airflow and the scripts on one laptop |
| **Airflow** | Runs each day's steps in order, waits for Snowflake to catch up, and checks CDC every hour |
| **Terraform** | Manages the Snowflake warehouses, databases, roles, logins and spending limit |
| **GitHub Actions** | Tests the pipeline, the Airflow files and the Terraform files on every push |

## Highlights

- Built an end-to-end fraud detection platform on about 81,000 real Olist marketplace orders,
  with simulated returns and fraud, using Postgres, Airbyte, Snowflake, dbt, Airflow and Power BI.
- Replicated 11 Postgres tables to Snowflake with log-based CDC in Airbyte: about 584,000 records
  in the first load, then only the 1,090 new or changed records for the next day.
- Built 20 dbt models, including incremental fact tables, with 59 data tests and 2 snapshots that
  keep the history of every order and return.
- Wrote rules that flagged simulated fake-seller orders with 99% precision and 91% recall, and
  simulated return abuse with 74% precision and 72% recall, scored against a separate answer key.
- Orchestrated the daily run in Airflow with retries and a sensor that waits until Snowflake
  matches Postgres, plus an hourly check for changes piling up in Postgres.
- Managed Snowflake with Terraform, importing existing resources without recreating them and
  giving each tool its own role and key-pair login. Added GitHub Actions tests for every push.
- Used the Gemini API to sort 8,971 real review comments in Portuguese into fixed reasons as
  JSON, and checked the labels against delivery dates.
- Built a four-page Power BI report on sales, return abuse, fake sellers and complaints, stored
  in Git as text files.

## Skills covered

| Area | Used here |
|---|---|
| Data ingestion | Airbyte, change data capture (CDC), Postgres logical replication |
| Data warehouse | Snowflake: roles, key-pair logins, separate warehouses, spending limit |
| Transformation | dbt: staging and mart models, incremental models, snapshots, data tests |
| Orchestration | Airflow: sensors, retries, daily and hourly pipelines |
| Infrastructure and CI | Terraform, Docker, GitHub Actions |
| AI | Gemini API with structured JSON output |
| Reporting | Power BI: star schema, DAX, Power Query |
| Languages | SQL, Python |

## Progress

- [x] 1. Source database and daily replay (Postgres, Docker, Python)
- [x] 2. CDC ingestion into Snowflake
- [x] 3. dbt models, tests and snapshots
- [x] 4. Airflow orchestration
- [x] 5. Terraform and GitHub Actions
- [x] 6. LLM classification of return reasons
- [x] 7. Power BI dashboard

## What is real and what is simulated

| Real, from Olist | Simulated by this project |
|---|---|
| Orders with their dates and statuses, items, payments, sellers, products, customer areas and review text (2016 to 2018) | Returns, devices, IP addresses and card fingerprints |
| | About 7,400 extra orders from invented accounts, both fraudulent and honest |
| | All fraud, plus the answer key that says where it is |

- These counts are for the shop at 3 June 2018, the last day loaded so far. Olist has 99,441
  orders in total, and the replay adds the rest day by day.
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

![GitHub Actions run with three green jobs and Build on Snowflake skipped](docs/images/github-actions-run.png)

*The first run on GitHub: all three test jobs passed. "Build on Snowflake" is optional and
turned off, so it was skipped.*

## Run step 6

Follow [docs/step-6-llm.md](docs/step-6-llm.md). An LLM reads what customers wrote, in
Portuguese, and returns a reason from a fixed list as JSON. It reads the simulated return
messages and the **real** comments on 1 and 2 star reviews. Each different message is sent
once, email addresses and long numbers are hidden first, and the fraud flags don't depend on it.

Gemini's free tier labelled the comments. Olist's delivery dates give a way to check the labels
against facts that the model never saw. With the shop at 3 June 2018:

| Reason the AI read | Real comments | Order not delivered when the review was written |
|---|---|---|
| Not received | 2,833 | 80% |
| Late delivery | 809 | 68% |
| Poor service | 659 | 62% |
| Other | 512 | 41% |
| Changed mind | 124 | 31% |
| Incomplete order | 1,442 | 4% |
| Wrong size | 143 | 4% |
| Defective | 782 | 3% |
| Not as described | 845 | 2% |
| Wrong item | 822 | 2% |

The pattern makes sense: complaints about the product itself come almost only from orders that
had arrived, and "not received" mostly from orders that had not. **This is a plausibility check,
not an accuracy score.** Nobody labelled the comments by hand, so the share of correct labels is
unknown. "Late delivery" also covers customers who were still waiting.

## Run step 7

Follow [docs/step-7-power-bi.md](docs/step-7-power-bi.md). A Power BI report reads the finished
tables from Snowflake. It has four pages: an overview, return abuse, fake sellers, and what
customers say. It signs in with its own login, which Terraform makes and which can only read.

The report is saved as text files in [powerbi](powerbi), so Git shows every change to a page, a
formula or a query. The files hold no data. Power BI loads it from Snowflake when you refresh.

![Overview page with sales, refunds and flagged amounts by month](docs/images/power-bi-overview.png)

*Overview. The 88K orders are about 81,000 real ones and 7,400 simulated ones. All returns and
all fraud are simulated.*

![Return abuse page with flagged returns by reason and a list of customers to review](docs/images/power-bi-return-abuse.png)

*Return abuse. About one return in six breaks a rule. The list shows whom to review first.*

![Fake sellers page with flagged orders by month and a list of sellers to review](docs/images/power-bi-fake-sellers.png)

*Fake sellers. Twelve sellers stand out, with more than half of their orders flagged.*

![What customers say page with bad reviews by the reason the AI read](docs/images/power-bi-customers.png)

*What customers say. The AI's reasons for real bad reviews, checked against the delivery dates.
This is not an accuracy score.*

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
