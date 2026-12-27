"""Writes made-up files in the same format as the Olist dataset, for the automatic tests.

The real data can't be in the repository because of its license. These files have the same
names, columns and oddities (missing dates, line breaks in reviews), and invented contents.

Usage: python ci/sample_data.py <folder> [number of orders]
"""
import csv
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

folder = Path(sys.argv[1])
order_count = int(sys.argv[2]) if len(sys.argv) > 2 else 20_000
if any(folder.glob("*.csv")) or any(folder.glob("*.zip")):
    sys.exit(f"{folder} already has data in it. Use an empty folder.")
folder.mkdir(parents=True, exist_ok=True)

rng = random.Random(1)  # the same files every time
FIRST_DAY = datetime(2016, 9, 4)
STATUSES = {"delivered": 970, "shipped": 11, "canceled": 6, "unavailable": 6, "invoiced": 3, "processing": 3, "created": 1}
REVIEWS = ["", "", "ótimo, chegou antes do prazo", 'Não recebi o produto\r\n\r\n"péssimo"']


def new_id():
    return f"{rng.getrandbits(128):032x}"


def text(moment):
    return moment.strftime("%Y-%m-%d %H:%M:%S") if moment else ""


def midnight(moment):
    return moment.replace(hour=0, minute=0, second=0)


def write(name, columns, rows, encoding="utf-8"):
    with open(folder / name, "w", newline="", encoding=encoding) as file:
        writer = csv.writer(file)
        writer.writerow(columns.split(","))
        writer.writerows(rows)
    print(f"{name}: {len(rows):,} rows")


sellers = [(new_id(), f"{rng.randint(1000, 99999):05d}", "sao paulo", "SP") for _ in range(order_count // 32)]
products = [(new_id(), rng.choice(["perfumaria", "brinquedos", ""]), 40, 287, 1, rng.choice([rng.randint(50, 9000)] * 50 + [""]), 16, 10, 14)
            for _ in range(order_count // 3)]
people = [(new_id(), f"{rng.randint(1000, 99999):05d}") for _ in range(int(order_count * 0.97))]
customers, orders, items, payments, reviews = [], [], [], [], []

for _ in range(order_count):
    order_id, customer_id = new_id(), new_id()
    person, zip_code = rng.choice(people)
    status = rng.choices(list(STATUSES), STATUSES.values())[0]

    bought = FIRST_DAY + timedelta(seconds=int(rng.random() ** 0.6 * 725 * 86400))  # busier over time
    approved = bought + timedelta(hours=rng.randint(0, 40)) if status != "created" else None
    shipped = bought + timedelta(hours=rng.randint(41, 150)) if status in ("shipped", "delivered") else None
    delivered = shipped + timedelta(hours=rng.randint(20, 400)) if status == "delivered" else None

    customers.append((customer_id, person, zip_code, "rio de janeiro", "RJ"))
    orders.append((order_id, customer_id, status, text(bought), text(approved), text(shipped), text(delivered),
                   text(midnight(bought + timedelta(days=25)))))
    total = 0
    if status != "unavailable":
        for number in range(1, rng.choices([1, 2, 3], [88, 9, 3])[0] + 1):
            price, freight = rng.randint(500, 30000) / 100, rng.randint(500, 4000) / 100
            total += price + freight
            items.append((order_id, number, rng.choice(products)[0], rng.choice(sellers)[0],
                          text(bought + timedelta(days=6)), price, freight))
    payments.append((order_id, 1, rng.choices(["credit_card", "boleto", "voucher"], [75, 19, 6])[0], 1, round(total, 2)))
    asked = (delivered or bought) + timedelta(days=1)
    reviews.append((new_id(), order_id, rng.choices([5, 4, 3, 2, 1], [57, 19, 8, 3, 13])[0], "", rng.choice(REVIEWS),
                    text(midnight(asked)), text(asked + timedelta(days=2))))

write("product_category_name_translation.csv", "product_category_name,product_category_name_english",
      [("perfumaria", "perfumery"), ("brinquedos", "toys")], "utf-8-sig")
write("olist_sellers_dataset.csv", "seller_id,seller_zip_code_prefix,seller_city,seller_state", sellers)
write("olist_products_dataset.csv", "product_id,product_category_name,product_name_lenght,product_description_lenght,"
      "product_photos_qty,product_weight_g,product_length_cm,product_height_cm,product_width_cm", products)
write("olist_customers_dataset.csv", "customer_id,customer_unique_id,customer_zip_code_prefix,customer_city,customer_state", customers)
write("olist_orders_dataset.csv", "order_id,customer_id,order_status,order_purchase_timestamp,order_approved_at,"
      "order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date", orders)
write("olist_order_items_dataset.csv", "order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value", items)
write("olist_order_payments_dataset.csv", "order_id,payment_sequential,payment_type,payment_installments,payment_value", payments)
write("olist_order_reviews_dataset.csv", "review_id,order_id,review_score,review_comment_title,review_comment_message,"
      "review_creation_date,review_answer_timestamp", reviews)
