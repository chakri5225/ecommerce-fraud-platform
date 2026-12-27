# Step 5: Terraform and GitHub Actions

Two things make this project safe to change:

- **Terraform** keeps the Snowflake setup in files. You see what will change before it changes.
- **GitHub Actions** tests the whole pipeline on GitHub's computers every time you push.

Both are free here. Making a role or a warehouse uses no Snowflake credits, and GitHub
Actions is free for public repositories.

## Part A: a login for Terraform

```powershell
cd D:\fraud-platform
```
```powershell
docker compose run --rm snowflake-keys
```

It keeps the keys you already have and makes one more. Then copy the new script:

```powershell
Get-Content snowflake\keys\terraform_setup.sql | Set-Clipboard
```

In Snowflake, open a new SQL worksheet, paste, and run all of it. The last result says
`Terraform is ready`.

This login can change anything in your Snowflake account, so never share
`terraform_key.p8`. Git ignores it.

## Part B: look before you change anything

```powershell
docker compose run --rm terraform init
```
```powershell
docker compose run --rm terraform plan
```

`init` downloads the Snowflake plugin. `plan` compares the files with your real account and
**changes nothing**. The line to look for is near the end:

```
Plan: 9 to import, 20 to add, 2 to change, 0 to destroy.
```

| Part | What it means |
|---|---|
| 9 to import | The spending limit, warehouses, databases, roles and logins you already have. Terraform takes them over as they are |
| 20 to add | `REPORT_WH` and `REPORT_ROLE` for Power BI, and 18 permissions. 12 of those are already there, and adding them again changes nothing |
| 2 to change | A reset of the unlock timer on the two logins. It has no effect on them |
| **0 to destroy** | Nothing is deleted |

**If "to destroy" is not 0, stop and don't go on to part C.** The number to change can
differ a little.

## Part C: apply it

```powershell
docker compose run --rm terraform apply
```

It shows the plan again. Type `yes` and press Enter. Then run the plan once more:

```powershell
docker compose run --rm terraform plan
```

Now it says `No changes`. The files and your account match.

### If it says `invalid property 'WAIT_FOR_COMPLETION' for 'WAREHOUSE'`

Your two older warehouses are of Snowflake's `ADAPTIVE` type, which has no fixed size. Newer
accounts can choose that type when a script doesn't name one. The scripts here now ask for
`STANDARD`, but warehouses made earlier keep their type. Run this in Snowflake, then `plan` again:

```sql
USE ROLE ACCOUNTADMIN;
ALTER WAREHOUSE LOADING_WH SET WAREHOUSE_TYPE = 'STANDARD';
ALTER WAREHOUSE LOADING_WH SET WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60;
ALTER WAREHOUSE TRANSFORM_WH SET WAREHOUSE_TYPE = 'STANDARD';
ALTER WAREHOUSE TRANSFORM_WH SET WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60;
SHOW WAREHOUSES;
```

A warehouse is only computing power. Changing its type doesn't touch your data.

### What protects your data

- Everything that existed before has `prevent_destroy`. If a change to the files would
  delete or recreate one, Terraform stops with an error.
- Terraform doesn't manage the tables. Airbyte and dbt make those.
- `terraform.tfstate` is Terraform's record of your account. It stays on your computer. If
  you lose it, run `plan` again and Terraform imports everything again. `REPORT_WH`,
  `REPORT_ROLE` and `REPORT_USER` would then need to be imported or deleted first.

## Part D: tests on GitHub

`.github/workflows/tests.yml` runs on every push. It has three jobs:

| Job | What it checks |
|---|---|
| Data pipeline | Loads a small made-up shop into Postgres, builds all dbt models and tests, moves the shop one day, updates the models, and checks that the rules still find the fraud |
| Airflow pipelines load | Builds the Airflow image and looks for errors in both pipelines |
| Terraform is valid | Checks the format and the settings |

The tests use **made-up data and DuckDB**, a small free database, instead of Olist and
Snowflake. So they need no passwords and cost nothing. They can miss a problem that only
happens on Snowflake.

After you push, open the **Actions** tab of your repository on GitHub. A green tick means
that everything passed. For a red cross, click the job and then the red step to see why.

## Part E: optional, build on Snowflake after each push

This makes GitHub run `dbt build` on your real Snowflake after the tests pass on `main`.
Each run uses a small amount of credits. It also means that GitHub stores dbt's key,
encrypted. That key can only read the raw data and build the models.

In your repository on GitHub, open **Settings**, then **Secrets and variables**, then **Actions**.

1. Under **Secrets**, add `SNOWFLAKE_ACCOUNT` with the same value as in your `.env` file.
2. Add `DBT_PRIVATE_KEY`. Run `Get-Content snowflake\keys\dbt_key.p8 | Set-Clipboard` and
   paste it into the box on GitHub, and nowhere else.
3. Under **Variables**, add `DEPLOY_TO_SNOWFLAKE` with the value `true`.

To turn it off, delete the variable.
