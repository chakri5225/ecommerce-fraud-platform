"""Command line for the shop database.

seed      load the shop's history up to a day (first run only, or with --reset)
simulate  move the shop forward by some days: new orders, status changes, refunds
verify    check that the loaded data makes sense
"""
import argparse
import sys
from datetime import date, datetime, time, timedelta

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

import olist
from fraud import Simulator
from shop import changes

DEFAULT_START = date(2018, 5, 31)  # leaves June, July and August 2018 to replay
LAST_DAY = date(2018, 8, 31)       # Olist has almost no orders after this
KEYS = {"shop.orders": "order_id", "shop.returns": "return_id"}  # the only tables with updates


def name_of(table):
    return sql.Identifier(*table.split("."))


def end_of(day):
    return datetime.combine(day, time.max)


def save(conn, tables, since, until):
    """Write everything that happened after `since`, up to `until`."""
    print(f"\n{'table':<22}{'new rows':>10}{'updated rows':>15}")
    with conn.cursor() as cur:
        for table, new, updated in changes(tables, since, until):
            if new:
                columns = sql.SQL(", ").join(map(sql.Identifier, new[0]))
                with cur.copy(sql.SQL("COPY {} ({}) FROM STDIN").format(name_of(table), columns)) as copy:
                    for row in new:
                        copy.write_row(list(row.values()))
            if updated:
                key = KEYS[table]
                assignments = sql.SQL(", ").join(
                    sql.SQL("{} = {}").format(sql.Identifier(c), sql.Placeholder(c)) for c in updated[0] if c != key)
                cur.executemany(sql.SQL("UPDATE {} SET {} WHERE {} = {}").format(
                    name_of(table), assignments, sql.Identifier(key), sql.Placeholder(key)), updated)
            if table.startswith("shop."):
                print(f"{table[5:]:<22}{len(new):>10,}{len(updated):>15,}")


def load_state(conn):
    if not conn.execute("SELECT to_regclass('lab.simulated_orders') AS t").fetchone()["t"]:
        sys.exit("This database was made by an older version. Run 'docker compose down -v', then start again.")
    return conn.execute("SELECT * FROM lab.simulation FOR UPDATE").fetchone()


def seed(conn, args):
    if load_state(conn):
        if not args.reset:
            sys.exit("The shop already has data. Use 'simulate' to add days, or 'seed --reset' to start again.")
        conn.execute("""TRUNCATE shop.category_translation, shop.sellers, shop.products, shop.customers, shop.orders,
                        shop.order_items, shop.order_payments, shop.order_reviews, shop.seller_logins,
                        shop.checkout_sessions, shop.returns, lab.simulated_orders, lab.fraud_orders,
                        lab.fraud_returns, lab.simulation""")
    print(f"Reading the Olist files and loading history up to {args.until}...")
    tables = Simulator(olist.read(), args.random_seed).run()
    save(conn, tables, None, end_of(args.until))
    conn.execute("INSERT INTO lab.simulation (random_seed, last_day) VALUES (%s, %s)", (args.random_seed, args.until))


def simulate(conn, args):
    state = load_state(conn)
    if not state:
        sys.exit("The shop is empty. Run 'seed' first.")
    if state["last_day"] >= LAST_DAY:
        sys.exit(f"The replay ended on {LAST_DAY}. Run 'seed --reset' to start again.")
    # The same files and the same random seed always give the same shop
    tables = Simulator(olist.read(), state["random_seed"]).run()
    day = state["last_day"]
    for _ in range(args.days):
        if day >= LAST_DAY:
            print(f"\nStopping: the replay ends on {LAST_DAY}.")
            break
        since, day = end_of(day), day + timedelta(days=1)
        print(f"\n=== {day} ===", end="")
        save(conn, tables, since, end_of(day))
        conn.execute("UPDATE lab.simulation SET last_day = %s", (day,))
        conn.commit()  # each day is its own transaction, as it would be in a live shop


# Each query counts rows that break a rule, so every answer should be 0.
CHECKS = {
    "every order has a checkout session":
        "SELECT count(*) FROM shop.orders LEFT JOIN shop.checkout_sessions s USING (order_id) WHERE s.order_id IS NULL",
    "only delivered orders are returned, and only after delivery":
        """SELECT count(*) FROM shop.returns r JOIN shop.orders o USING (order_id)
           WHERE o.order_delivered_customer_date IS NULL OR r.requested_at < o.order_delivered_customer_date""",
    "return dates match the return status":
        """SELECT count(*) FROM shop.returns WHERE (return_status = 'refunded') <> (refunded_at IS NOT NULL)
           OR (return_status = 'requested' AND received_at IS NOT NULL) OR refunded_at < received_at""",
    "a refund equals the price of the item":
        """SELECT count(*) FROM shop.returns r JOIN shop.order_items i USING (order_id, order_item_id)
           WHERE r.refund_amount <> i.price""",
    "nothing happens after the shop's current day":
        """SELECT count(*) FROM (SELECT updated_at FROM shop.orders UNION ALL SELECT updated_at FROM shop.returns) x,
           lab.simulation WHERE updated_at >= last_day + 1""",
    "no real Olist order is marked as fraud":
        """SELECT count(*) FROM (SELECT order_id FROM lab.fraud_orders UNION ALL
           SELECT order_id FROM lab.fraud_returns JOIN shop.returns USING (return_id)) f
           LEFT JOIN lab.simulated_orders s USING (order_id) WHERE s.order_id IS NULL""",
}


def verify(conn, args):
    state = load_state(conn)
    if not state:
        sys.exit("The shop is empty. Run 'seed' first.")
    expected = sum(o["order_purchase_timestamp"] <= end_of(state["last_day"]) for o in olist.read()["orders"])
    real = conn.execute("""SELECT count(*) FROM shop.orders LEFT JOIN lab.simulated_orders s USING (order_id)
                           WHERE s.order_id IS NULL""").fetchone()["count"]
    results = {f"all {expected:,} real orders up to {state['last_day']} are loaded": abs(expected - real)}
    results |= {rule: conn.execute(query).fetchone()["count"] for rule, query in CHECKS.items()}
    for rule, bad in results.items():
        print(f"{'FAIL' if bad else 'ok  '}  {rule}" + (f" ({bad:,} bad rows)" if bad else ""))
    if any(results.values()):
        sys.exit("Some checks failed.")
    print("All checks passed.")


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    s = commands.add_parser("seed")
    s.add_argument("--reset", action="store_true", help="delete the current data first")
    s.add_argument("--until", type=date.fromisoformat, default=DEFAULT_START, help="last day of history to load")
    s.add_argument("--random-seed", type=int, default=42)
    s.set_defaults(run=seed)
    m = commands.add_parser("simulate")
    m.add_argument("--days", type=positive, default=1)
    m.set_defaults(run=simulate)
    commands.add_parser("verify").set_defaults(run=verify)
    args = parser.parse_args()
    # Connection details come from the PG* variables in docker-compose.yml.
    # Leaving the block commits; an error rolls back what was not yet committed.
    with psycopg.connect(row_factory=dict_row) as conn:
        args.run(conn, args)


if __name__ == "__main__":
    main()
