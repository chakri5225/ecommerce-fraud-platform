# Step 6: let an AI model read the complaints

Customers pick a reason from a list, and they also type a message in Portuguese. The two
don't always agree. In this step an AI model (an LLM) reads each message and gives a reason
from a fixed list, as JSON that the pipeline can store.

It reads two kinds of messages:

| Messages | Real or simulated | Different texts |
|---|---|---|
| Typed with a return | Simulated, from a small set of sentences | 26 |
| Comments on 1 and 2 star reviews | **Real**, from Olist | about 8,600 so far |

The real comments are the real test: they have typos, slang and several problems at once.

## Part A: get a free key

1. Open https://aistudio.google.com/apikey and sign in with a Google account.
2. Click **Create API key**. Don't set up billing. Without it, the key can't cost money, and
   it stops when the free limit is reached.
3. Open your settings file:

```powershell
cd D:\fraud-platform
```
```powershell
notepad .env
```

4. Add this line at the end, with your key after the `=`, and save:

```
LLM_API_KEY=
```

Keep the key private, like a password. Git ignores `.env`.

**What Google sees:** on the free tier, Google may use the messages to improve its products.
The reviews are already public, and the script hides email addresses and long numbers before
sending. It doesn't find names, and some customers sign their comment, so those names do
reach Google. For private customer data, remove names first and use a paid plan.

## Part B: try it on 100 messages

```powershell
docker compose run --rm dbt build
```
```powershell
docker compose run --rm classify --limit 100
```

The first command makes the new tables. The second sends two groups of 50 messages and
saves the answers in `FRAUD_ANALYTICS.LLM.MESSAGE_LABELS`.

## Part C: all messages

```powershell
docker compose run --rm classify
```

This takes 20 to 40 minutes, because it waits between requests to stay under the free limit.
You can stop it with Ctrl+C at any time. Every group is saved, and the next run continues
from there. It uses roughly half a Snowflake credit from your trial. If it says `Reached the free limit`, run it again tomorrow.

Then update the tables and look at the results:

```powershell
docker compose run --rm dbt build --select source:llm+
```
```powershell
docker compose run --rm classify check
```

`check` shows three things:

1. Every simulated return sentence with its label. Read them and see if they make sense.
2. Twenty random real comments with their labels.
3. A test against facts. Comments labelled `not_received` should mostly come from orders that
   were not delivered when the review was written, and labels like `defective` mostly from
   orders that were.

## The new tables

| Table in `FRAUD_ANALYTICS.MARTS` | One row is |
|---|---|
| `return_reasons` | a return, with the picked reason, the AI's reason and whether they match |
| `review_complaints` | a bad review, with the AI's reason and whether the order had arrived |

The fraud flags from step 3 don't use the AI. It adds information for the person who reviews
a case, and its mistakes can't mark anyone as a fraudster.

## Every day, with Airflow

The daily pipeline now has two more tasks, `classify_messages` and `dbt_reasons`. They send
only the new messages, usually one request. They run beside the fraud report, so a problem
with the AI service never holds the report up. To give Airflow the key:

```powershell
docker compose up -d airflow
```

## Use another model

`LLM_URL` and `LLM_MODEL` in `.env` choose the service. Any service with an OpenAI-style API
and JSON schema support should work. This project was built for Gemini.
