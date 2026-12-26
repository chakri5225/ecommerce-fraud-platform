# Step 2: copy every change into Snowflake

**CDC (change data capture)** means copying only what changed. Postgres writes every
insert and update to a log. Airbyte reads that log and applies the same changes in
Snowflake, so an order that goes from `shipped` to `delivered` is updated there too.

```
Postgres (Docker)  ->  Airbyte (Docker)  ->  Snowflake (cloud)
```

Do the parts in order. **Don't sign up for Snowflake before part D**, because the free
trial lasts 30 days.

Airbyte needs about 8 GB of memory. Before parts B, C, E and F, close other programs.

## Part A: prepare Postgres

```powershell
cd D:\fraud-platform
```
```powershell
docker compose up -d --wait postgres
```
```powershell
docker compose exec postgres psql -U shop -d shop -f /queries/cdc_setup.sql
```

It asks you to choose a password, twice. Nothing shows while you type. Write it down for
part C. It should end with `11 | airbyte_slot | t`.

This made two things: a login that can read the shop but not the answer key, and a
replication slot, which is Postgres's bookmark of the last change Airbyte has read.

## Part B: install Airbyte

1. Open the [abctl download page](https://github.com/airbytehq/abctl/releases/latest).
   abctl is Airbyte's installer. Download the zip whose name ends in `windows-amd64.zip`.
2. Unzip it, and copy `abctl.exe` into a new folder, `D:\airbyte`.
3. Run these one at a time. The install downloads a lot, so give it time.

```powershell
cd D:\airbyte
```
```powershell
.\abctl version
```
```powershell
.\abctl local install --low-resource-mode
```
```powershell
.\abctl local credentials
```

4. Open http://localhost:8000. Type your email, and sign in with the password that the last
   command showed.

## Part C: connect Airbyte to Postgres

In Airbyte, go to **Sources**, choose **Postgres**, and fill in:

| Box | Value |
|---|---|
| Host | `host.docker.internal` |
| Port | `5433` |
| Database Name | `shop` |
| Schemas | `shop` |
| Username | `airbyte` |
| Password | the one you chose in part A |
| SSL Mode | `disable` (fine here, because nothing leaves your laptop) |
| SSH Tunnel Method | No Tunnel |
| Update Method | Read Changes using Change Data Capture (CDC) |
| Replication Slot | `airbyte_slot` |
| Publication | `shop_publication` |
| Initial Waiting Time in Seconds | `120` |

The last box matters. When nothing has changed, Airbyte waits this long before it stops,
and the default is 20 minutes.

Click **Set up source** and wait for the test to pass.

## Part D: set up Snowflake

1. **Now** sign up at https://signup.snowflake.com. Choose the **Standard** edition. It needs
   no credit card.
2. Make the key Airbyte signs in with:

```powershell
cd D:\fraud-platform
```
```powershell
docker compose run --rm snowflake-keys
```

3. Open the new script and copy all of it:

```powershell
notepad snowflake\keys\setup.sql
```

4. In Snowflake, create a new SQL worksheet, paste, and choose **Run All**.
5. The last result, `AIRBYTE_HOST`, is your Snowflake address. Copy it for part E.

The script makes a small warehouse that sleeps when idle, a database called `FRAUD_RAW`, a
login for Airbyte, and a limit of 20 credits a month.

## Part E: connect Airbyte to Snowflake

In Airbyte, go to **Destinations**, choose **Snowflake**, and fill in:

| Box | Value |
|---|---|
| Host | your `AIRBYTE_HOST` |
| Role | `AIRBYTE_ROLE` |
| Warehouse | `LOADING_WH` |
| Database | `FRAUD_RAW` |
| Default Schema | `SHOP` |
| Username | `AIRBYTE_USER` |
| Authorization Method | Key Pair Authentication |
| Private Key | everything in `snowflake\keys\private_key.p8` |
| Passphrase | leave empty |
| Decimal Data Type | `NUMBER(38,9)` |

`NUMBER` keeps money exact. The default, `FLOAT`, can turn 57.22 into 57.2199999.

To copy the private key, run `notepad snowflake\keys\private_key.p8`. Include the BEGIN and
END lines. Never share this file. Git ignores it.

## Part F: copy the data

1. Go to **Connections**, click **New connection**, and pick your Postgres and Snowflake.
2. Under **Select sync mode**, choose **Replicate sources**.
3. Select all 11 tables. Their sync mode should say **Incremental | Append + Deduped**.
4. Click **Next**. Set the schedule to **Manual** and the destination namespace to the
   destination's default, which is `SHOP`.
5. Click **Set up connection**, and start the first sync if it doesn't start by itself.

Then compare the two sides. In Snowflake:

```sql
SELECT ORDER_STATUS, COUNT(*) FROM FRAUD_RAW.SHOP.ORDERS GROUP BY 1 ORDER BY 1;
```

In PowerShell:

```powershell
docker compose exec postgres psql -U shop -d shop -f /queries/order_status.sql
```

The numbers should be the same.

## Part G: watch CDC work

```powershell
docker compose run --rm generator simulate
```

Press **Sync now** in Airbyte. This time it copies only the few hundred rows that changed,
not the whole shop. Run both counts again, and they should still match.

## Good to know

- To free memory, run `.\abctl local uninstall` in `D:\airbyte`. It stops Airbyte and keeps
  your setup. Run the install command again to bring it back.
- After `generator seed --reset`, clear the data in the Airbyte connection and sync again.
  CDC does not copy the mass delete that a reset does.
- Don't leave Airbyte unused for weeks while you keep running `simulate`. Postgres saves
  every change until Airbyte collects it, which slowly fills the disk.
