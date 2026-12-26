"""Lists the returns flagged on the shop's latest day, and saves them to the reports folder."""
import csv
from pathlib import Path

from score import snowflake_rows

COLUMNS = ["return_id", "person_id", "main_reason", "refund_amount", "return_status", "requested_at"]

rows = snowflake_rows(f"""
    SELECT {', '.join(COLUMNS)} FROM MARTS.FCT_RETURN_RISK
    WHERE is_flagged AND CAST(requested_at AS DATE) = (SELECT CAST(MAX(ordered_at) AS DATE) FROM MARTS.FCT_ORDER_RISK)
    ORDER BY refund_amount DESC""")
day = snowflake_rows("SELECT CAST(MAX(ordered_at) AS DATE) FROM MARTS.FCT_ORDER_RISK")[0][0]
path = Path("/project/reports") / f"flagged_returns_{day}.csv"
with path.open("w", newline="", encoding="utf-8") as file:
    csv.writer(file).writerows([COLUMNS, *rows])

print(f"{day}: {len(rows)} returns to review before refunding, worth R$ {sum(r[3] for r in rows):,.2f}")
for return_id, _, reason, amount, status, _ in rows[:10]:
    print(f"  {return_id[:8]}  R$ {amount:>9,.2f}  {reason:<20} {status}")
print(f"Full list: reports/{path.name}")
