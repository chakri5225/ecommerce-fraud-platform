"""Reads the real Olist files from data/raw, either unzipped or as Kaggle's zip."""
import csv
import io
import sys
import zipfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path

DATA = Path("/data")
FILES = {
    "category_translation": "product_category_name_translation.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
}
INTEGERS = {
    "order_item_id", "payment_sequential", "payment_installments", "review_score",
    "product_name_lenght", "product_description_lenght", "product_photos_qty", "product_weight_g",
    "product_length_cm", "product_height_cm", "product_width_cm",
}
MONEY = {"price", "freight_value", "payment_value"}
TIMES = {
    "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
    "order_delivered_customer_date", "order_estimated_delivery_date", "shipping_limit_date",
    "review_creation_date", "review_answer_timestamp",
}


def _convert(column, value):
    if value == "":
        return None
    if column in INTEGERS:
        return int(float(value))
    if column in MONEY:
        return Decimal(value)
    if column in TIMES:
        return datetime.fromisoformat(value)
    return value


def _open(filename):
    for path in DATA.rglob(filename):
        return path.open("rb")
    for archive in DATA.glob("*.zip"):
        with zipfile.ZipFile(archive) as z:
            for member in z.namelist():
                if Path(member).name == filename:
                    return io.BytesIO(z.read(member))
    sys.exit(f"Missing {filename}. Download the Olist dataset from Kaggle and put the zip, "
             "or its CSV files, in the data\\raw folder. The README has the link.")


def read():
    """Returns {table: [row, ...]} with proper types. Empty text becomes None."""
    tables = {}
    for table, filename in FILES.items():
        # utf-8-sig drops the invisible marker at the start of the translation file
        with _open(filename) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
            tables[table] = [{c: _convert(c, v) for c, v in row.items()} for row in csv.DictReader(text)]
    return tables
