# Step 7: the Power BI dashboard

The report has four pages:

| Page | What it answers |
|---|---|
| Overview | How much is sold, sent back and flagged each month |
| Return abuse | Which rules catch the most, and which customers to review first |
| Fake sellers | Which sellers seem to buy from themselves |
| What customers say | What the AI read in bad reviews, checked against the delivery dates |

Everything here is free. You need Power BI Desktop, a recent version from the Microsoft Store.
You don't need a Power BI account.

## Part A: a read-only login

Power BI gets its own key and login. It can read the finished tables and nothing else.

```powershell
docker compose run --rm snowflake-keys
```
```powershell
docker compose run --rm terraform plan
```

The first command makes `report_key.p8` and keeps the keys you already have. The plan must say
**2 to add** and **0 to destroy**. Then:

```powershell
docker compose run --rm terraform apply
```

Type `yes`. It makes `REPORT_USER` and gives it `REPORT_ROLE`.

## Part B: save the empty report to Git first

Do this before you open the report. The last command tells Git to ignore changes to one file,
because that file will soon hold your own Snowflake address.

```powershell
git add .
git status
git commit -m "Add step 7: Power BI dashboard"
```
```powershell
git update-index --skip-worktree powerbi/FraudDashboard.SemanticModel/definition/expressions.tmdl
```

## Part C: open it and load the data

Close Airflow first if your laptop is short of memory: `docker compose stop`.

1. Open `D:\fraud-platform\powerbi\FraudDashboard.pbip`. The charts are empty for now.
2. On the **Home** tab, click the small arrow under **Transform data**, then **Edit parameters**.
3. Enter your Snowflake address, the same as `SNOWFLAKE_ACCOUNT` in `.env`. It must end in
   `.snowflakecomputing.com` and have no `https://`. Click **OK**.
4. Copy the key. This puts it on the clipboard without showing it:

   ```powershell
   Get-Content snowflake\keys\report_key.p8 | Set-Clipboard
   ```
5. Back in Power BI, click **Apply changes** or **Refresh**. When it asks you to sign in to
   Snowflake, choose **Key pair** on the left. The user name is `REPORT_USER`. Paste the key,
   or choose the file `report_key.p8` if it asks for a file. Leave the passphrase empty.
6. Click **Connect** and wait for the tables to load. Then save with Ctrl+S.
7. Copy any other text, so the key leaves the clipboard.

## Part D: check the numbers

Run this in a Snowflake worksheet. The results should match the cards on the Overview page when
no dates are chosen. The cards round large numbers.

```sql
SELECT SUM(ORDERS) AS ORDERS, SUM(SALES) AS SALES, SUM(RETURNS) AS RETURNS,
       SUM(REFUND_AMOUNT) AS REFUNDS, SUM(FLAGGED_SALES) AS FLAGGED_SALES,
       SUM(FLAGGED_REFUND_AMOUNT) AS FLAGGED_REFUNDS
FROM FRAUD_ANALYTICS.MARTS.DAILY_SUMMARY;
```

Then save, commit and push:

```powershell
git add .
git status
git commit -m "Load the dashboard in Power BI"
git push
```

The list must not show `expressions.tmdl`, a `.pbi` folder, `.env` or anything ending in `.p8`.

## Things to know

- A flag means "look at this", not "this is fraud". The fraud itself is simulated.
- The dates filter works on every page. Risk levels always use all the data.
- A return can break several rules. The charts count it once, under the first rule.
- "Not delivered when written" checks the AI's labels against delivery dates. It is not an
  accuracy score, because nobody has checked the labels by hand.
- The report has no review text in it, because customers sometimes sign with their name.

## How the report is built

- The tables form a star: orders, returns and messages in the middle, and dates, customers and
  sellers around them.
- `powerbi/FraudDashboard.SemanticModel` holds the queries, links and formulas.
  `powerbi/FraudDashboard.Report` holds the pages and charts.
- Power BI keeps a copy of the data in a `.pbi` folder. Git ignores it.

## If something goes wrong

| Message | What to do |
|---|---|
| The file can't be opened, or it was made with a newer version | Update Power BI Desktop in the Microsoft Store |
| Failed to parse PEM block | Copy the key again with the command in part C. Paste the key itself, not its path |
| JWT token is invalid | Check the user name `REPORT_USER`, and that part A finished |
| It never asks you to sign in, or it uses the wrong login | **File**, **Options and settings**, **Data source settings**, pick Snowflake, **Clear permissions**, then refresh |
| The key didn't match any rows in the table | Check that `docker compose run --rm dbt build` finished and that `terraform apply` made `REPORT_ROLE` |
