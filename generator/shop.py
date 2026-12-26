"""Works out what the shop's database looked like at any moment.

Olist records when each order was bought, approved, shipped and delivered. So the
state of the shop on any day can be rebuilt, and moving from one day to the next
gives the real inserts and updates.
"""
from datetime import timedelta

ORDER_STEPS = (  # column, the status an order has once that moment has passed
    ("order_approved_at", "approved"),
    ("order_delivered_carrier_date", "shipped"),
    ("order_delivered_customer_date", "delivered"),
)
RETURN_STEPS = (("received_at", "received"), ("refunded_at", "refunded"))


def order_at(order, moment):
    """The order row as it looked at `moment`: later timestamps are still empty."""
    row, status, updated = dict(order), "created", order["order_purchase_timestamp"]
    everything = [updated]
    full_status = "created"
    for column, name in ORDER_STEPS:
        if order[column]:
            everything.append(order[column])
            full_status = name
            if order[column] <= moment:
                status, updated = name, max(updated, order[column])
            else:
                row[column] = None
    # Olist gives no time for statuses like "canceled". Assume two days after the last known step.
    settled = max(everything)
    if order["order_status"] != full_status:
        settled += timedelta(days=2)
    if settled <= moment:
        status, updated = order["order_status"], max(updated, settled)
    row.update(order_status=status, updated_at=updated)
    return row


def return_at(row, moment):
    row, status, updated = dict(row), "requested", row["requested_at"]
    for column, name in RETURN_STEPS:
        if row[column] and row[column] <= moment:
            status, updated = name, row[column]
        else:
            row[column] = None
    if row["received_at"] is None:
        row["received_weight_g"] = None
    row.update(return_status=status, updated_at=updated)
    return row


def changes(tables, since, until):
    """Yields (table, new rows, updated rows) for the time after `since`, up to `until`.

    `since` is None for the first load. Parent tables come before child tables.
    """
    bought = {o["order_id"]: o["order_purchase_timestamp"] for o in tables["orders"]}
    buyer_bought = {o["customer_id"]: o["order_purchase_timestamp"] for o in tables["orders"]}
    requested = {r["return_id"]: r["requested_at"] for r in tables["returns"]}

    def is_new(moment):
        return (since is None or moment > since) and moment <= until

    def new_rows(table, moment_of):
        return [row for row in tables[table] if is_new(moment_of(row))]

    def moving_rows(table, start, at):
        new, updated = [], []
        for source in tables[table]:
            if source[start] > until:
                continue
            row = at(source, until)
            if is_new(source[start]):
                new.append(row)
            elif row["updated_at"] > since:
                updated.append(row)
        return new, updated

    # The catalogue has no dates in Olist, so all of it is there from the start
    for table in ("category_translation", "sellers", "products", "seller_logins"):
        yield f"shop.{table}", tables[table] if since is None else [], []
    yield "shop.customers", new_rows("customers", lambda r: buyer_bought[r["customer_id"]]), []
    yield "shop.orders", *moving_rows("orders", "order_purchase_timestamp", order_at)
    for table in ("order_items", "order_payments", "checkout_sessions"):
        yield f"shop.{table}", new_rows(table, lambda r: bought[r["order_id"]]), []
    yield "shop.returns", *moving_rows("returns", "requested_at", return_at)
    yield "shop.order_reviews", new_rows(
        "order_reviews", lambda r: max(r["review_answer_timestamp"], bought[r["order_id"]])), []
    for table in ("simulated_orders", "fraud_orders"):
        yield f"lab.{table}", new_rows(table, lambda r: bought[r["order_id"]]), []
    yield "lab.fraud_returns", new_rows("fraud_returns", lambda r: requested[r["return_id"]]), []
