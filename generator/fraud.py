"""Adds what Olist does not publish: devices, returns, and fraud with an answer key.

Real orders stay exactly as they are, and no real customer or seller is ever marked
as a fraudster. Every fraudster is an invented account whose orders copy the timing,
product and price of a random real order, so they blend in.
"""
import random
from bisect import bisect_left
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

import texts

# behaviour: (accounts, fewest orders, most orders, chance that an item is returned)
ACCOUNTS = {
    "loyal_customer": (400, 3, 10, 0.05),       # honest
    "frequent_returner": (100, 4, 10, 0.35),    # honest, just picky
    "serial_returner": (120, 5, 14, 0.65),
    "empty_box": (100, 4, 10, 0.50),
    "not_received": (100, 4, 10, 0.50),
}
RINGS = 20
RING_RETURN_CHANCE = 0.55
FAKE_SELLERS = 12
FRAUD_BEHAVIOURS = {"serial_returner", "empty_box", "not_received", "return_ring"}


class Simulator:
    def __init__(self, tables, random_seed):
        self.t = tables
        self.rng = random.Random(random_seed)
        for name in ("seller_logins", "checkout_sessions", "returns",
                     "simulated_orders", "fraud_orders", "fraud_returns"):
            self.t[name] = []

    def run(self):
        self.items_of = defaultdict(list)
        for item in self.t["order_items"]:
            self.items_of[item["order_id"]].append(item)
        self.weight_of = {p["product_id"]: p["product_weight_g"] for p in self.t["products"]}
        # Copies are taken from delivered orders with one item, oldest first
        self.models = sorted(
            (o for o in self.t["orders"]
             if o["order_status"] == "delivered" and len(self.items_of[o["order_id"]]) == 1
             and all(o[c] for c in ("order_approved_at", "order_delivered_carrier_date",
                                    "order_delivered_customer_date"))),
            key=lambda o: o["order_purchase_timestamp"])
        self.model_dates = [o["order_purchase_timestamp"] for o in self.models]
        self.places = [{k: c[k] for k in ("customer_zip_code_prefix", "customer_city", "customer_state")}
                       for c in self.rng.sample(self.t["customers"], min(5000, len(self.t["customers"])))]

        self._real_orders()
        for seller in self.t["sellers"]:
            self._seller_login(seller["seller_id"])
        self._accounts()
        self._rings()
        self._fake_sellers()
        return self.t

    # ---------- small helpers ----------
    def _id(self):
        return f"{self.rng.getrandbits(128):032x}"  # same shape as Olist's ids

    def _device(self):
        return f"dev_{self.rng.getrandbits(48):012x}"

    def _ip(self):
        # 10.x addresses are private, so no real person's address is used
        return "10." + ".".join(str(self.rng.randint(1, 254)) for _ in range(3))

    def _after(self, moment, low_days, high_days):
        return moment + timedelta(seconds=self.rng.randint(low_days * 86400, high_days * 86400))

    def _seller_login(self, seller_id):
        login = {"seller_id": seller_id, "device_id": self._device(), "ip_address": self._ip()}
        self.t["seller_logins"].append(login)
        return login

    def _session(self, order_id, device, card, ip=None):
        self.t["checkout_sessions"].append({
            "order_id": order_id, "device_id": device, "ip_address": ip or self._ip(), "card_fingerprint": card})

    # ---------- real orders: add devices and honest returns ----------
    def _real_orders(self):
        person_of = {c["customer_id"]: c for c in self.t["customers"]}
        pays_by_card = {p["order_id"] for p in self.t["order_payments"] if p["payment_type"] == "credit_card"}
        review_of = {r["order_id"]: r for r in self.t["order_reviews"]}
        device_of, last_in_zip = {}, {}
        for order in self.t["orders"]:
            customer = person_of[order["customer_id"]]
            person, zip_code = customer["customer_unique_id"], customer["customer_zip_code_prefix"]
            if person not in device_of:
                # Some families share a device, so sharing alone is not proof of fraud
                shared = last_in_zip.get(zip_code) if self.rng.random() < 0.03 else None
                device_of[person] = shared or self._device()
                last_in_zip[zip_code] = device_of[person]
            device = device_of[person] if self.rng.random() < 0.9 else self._device()
            card = device_of[person].replace("dev_", "card_") if order["order_id"] in pays_by_card else None
            self._session(order["order_id"], device, card)
            if order["order_status"] != "delivered" or not order["order_delivered_customer_date"]:
                continue
            review = review_of.get(order["order_id"])
            score = review["review_score"] if review else 5
            message = (review["review_comment_message"] or "").lower() if review else ""
            not_arrived = any(phrase in message for phrase in texts.NOT_ARRIVED)
            # Unhappy reviewers return more often
            chance = 0.5 if not_arrived else {1: 0.22, 2: 0.18, 3: 0.08}.get(score, 0.025)
            for item in self.items_of[order["order_id"]]:
                if self.rng.random() < chance:
                    self._honest_return(order, item, "not_received" if not_arrived else None)

    # ---------- returns ----------
    def _honest_return(self, order, item, reason=None):
        reason = reason or self.rng.choices(
            ["wrong_size", "defective", "not_as_described", "changed_mind", "not_received"], [22, 30, 24, 21, 3])[0]
        text = self.rng.choice(texts.RETURN_TEXTS[reason])
        # Some shoppers pick a dropdown reason that does not match what they type
        if reason != "not_received" and self.rng.random() < 0.12:
            reason = self.rng.choice(["changed_mind", "defective", "not_as_described"])
        # An honest customer sometimes forgets a part in the box
        weight = self.rng.uniform(0.6, 0.9) if self.rng.random() < 0.03 else self.rng.uniform(0.96, 1.04)
        self._return(order, item, reason, text, weight)

    def _fraud_return(self, order, item, trick, pattern):
        weight = self.rng.uniform(0.96, 1.04)
        if trick == "serial_returner":
            reason = self.rng.choice(["changed_mind", "not_as_described", "defective"])
            special = texts.SERIAL_TEXTS
        elif trick == "empty_box":
            reason = self.rng.choice(["defective", "changed_mind"])
            special = texts.EMPTY_BOX_TEXTS
            weight = self.rng.uniform(0.05, 0.45)
        else:
            reason, special = "not_received", texts.PUSHY_NOT_RECEIVED
        row = self._return(order, item, reason, self.rng.choice(special + texts.RETURN_TEXTS[reason]), weight)
        self.t["fraud_returns"].append({"return_id": row["return_id"], "pattern": pattern})

    def _return(self, order, item, reason, text, weight):
        requested = self._after(order["order_delivered_customer_date"], 1, 14)
        parcel_comes_back = reason != "not_received"
        received = self._after(requested, 2, 10) if parcel_comes_back else None
        expected = self.weight_of[item["product_id"]] or 500  # a few real products have no weight
        row = {
            "return_id": self._id(), "order_id": item["order_id"], "order_item_id": item["order_item_id"],
            "reason_code": reason, "reason_text": text, "return_status": "refunded", "refund_amount": item["price"],
            "received_weight_g": max(1, round(expected * weight)) if parcel_comes_back else None,
            "requested_at": requested, "received_at": received,
            "refunded_at": self._after(received or requested, 1, 5)}
        self.t["returns"].append(row)
        return row

    # ---------- invented accounts ----------
    def _person(self, place=None, device=None):
        device = device or self._device()
        return {"id": self._id(), "place": place or self.rng.choice(self.places), "device": device,
                "card": device.replace("dev_", "card_") if self.rng.random() < 0.85 else None}

    def _active_period(self, days):
        """The stretch of real orders an account copies from."""
        first, last = self.model_dates[0], self.model_dates[-1]
        latest_start = max(1, (last - first).days - days)
        start = first + timedelta(days=self.rng.randint(0, latest_start))
        low = bisect_left(self.model_dates, start)
        high = bisect_left(self.model_dates, start + timedelta(days=days))
        return (low, high) if high > low else (0, len(self.models))

    def _order(self, person, period, behaviour, group=None, listing=None, ip=None):
        """Place an order that copies a real one. `listing` swaps in a fake seller's product."""
        model = self.models[self.rng.randrange(*period)]
        model_item = self.items_of[model["order_id"]][0]
        shift = timedelta(seconds=self.rng.randint(60, 6 * 3600))
        order_id, customer_id = self._id(), self._id()
        order = {**model, "order_id": order_id, "customer_id": customer_id}
        for column in ("order_purchase_timestamp", "order_approved_at",
                       "order_delivered_carrier_date", "order_delivered_customer_date"):
            order[column] = model[column] + shift
        item = {**model_item, **(listing or {}), "order_id": order_id,
                "shipping_limit_date": model_item["shipping_limit_date"] + shift}
        self.t["customers"].append(
            {"customer_id": customer_id, "customer_unique_id": person["id"], **person["place"]})
        self.t["orders"].append(order)
        self.t["order_items"].append(item)
        self.t["order_payments"].append({
            "order_id": order_id, "payment_sequential": 1,
            "payment_type": "credit_card" if person["card"] else "boleto", "payment_installments": 1,
            "payment_value": item["price"] + item["freight_value"]})
        self._session(order_id, person["device"] if self.rng.random() < 0.9 else self._device(), person["card"], ip)
        self.t["simulated_orders"].append({"order_id": order_id, "behaviour": behaviour, "group_id": group})
        return order, item

    def _review(self, order, score, message=None):
        created = (order["order_delivered_customer_date"] + timedelta(days=1)).replace(hour=0, minute=0, second=0)
        self.t["order_reviews"].append({
            "review_id": self._id(), "order_id": order["order_id"], "review_score": score,
            "review_comment_title": None, "review_comment_message": message,
            "review_creation_date": created, "review_answer_timestamp": self._after(created, 1, 4)})

    def _honest_score(self):
        return self.rng.choices([5, 4, 3, 2, 1], [58, 19, 8, 3, 12])[0]  # close to Olist's real mix

    def _shop_around(self, person, period, orders, behaviour, return_chance, group=None):
        for _ in range(orders):
            order, item = self._order(person, period, behaviour, group)
            if self.rng.random() < 0.6:
                self._review(order, self._honest_score())
            if self.rng.random() >= return_chance:
                continue
            # Fraudsters make some honest returns too
            if behaviour in FRAUD_BEHAVIOURS and self.rng.random() < 0.85:
                trick = self.rng.choice(["empty_box", "not_received"]) if behaviour == "return_ring" else behaviour
                self._fraud_return(order, item, trick, behaviour)
            else:
                self._honest_return(order, item)

    def _accounts(self):
        for behaviour, (accounts, fewest, most, return_chance) in ACCOUNTS.items():
            for _ in range(accounts):
                self._shop_around(self._person(), self._active_period(180), self.rng.randint(fewest, most),
                                  behaviour, return_chance)

    def _rings(self):
        """One person behind several accounts: same device, same card, same area."""
        for number in range(1, RINGS + 1):
            place, device, period = self.rng.choice(self.places), self._device(), self._active_period(120)
            for _ in range(self.rng.randint(3, 5)):
                self._shop_around(self._person(place, device), period, self.rng.randint(3, 7),
                                  "return_ring", RING_RETURN_CHANCE, f"ring_{number}")

    def _fake_sellers(self):
        """Invented sellers who buy from themselves to look popular."""
        real_products = [p for p in self.t["products"] if p["product_weight_g"]]
        for number in range(1, FAKE_SELLERS + 1):
            group, place = f"fake_seller_{number}", self.rng.choice(self.places)
            seller_id = self._id()
            self.t["sellers"].append({"seller_id": seller_id, **{
                column.replace("customer", "seller"): value for column, value in place.items()}})
            login = self._seller_login(seller_id)
            listings = []
            for product in self.rng.sample(real_products, 5):
                product = {**product, "product_id": self._id()}
                self.t["products"].append(product)
                self.weight_of[product["product_id"]] = product["product_weight_g"]
                listings.append({"product_id": product["product_id"], "seller_id": seller_id,
                                 "price": Decimal(self.rng.randint(1990, 24990)) / 100})
            period = self._active_period(150)
            # The careful buyers use their own device
            buyers = [self._person(device=login["device_id"] if self.rng.random() < 0.6 else None)
                      for _ in range(self.rng.randint(8, 15))]
            for _ in range(self.rng.randint(60, 140)):
                order, _ = self._order(self.rng.choice(buyers), period, "fake_buyer", group, self.rng.choice(listings),
                                       login["ip_address"] if self.rng.random() < 0.5 else None)
                self.t["fraud_orders"].append({"order_id": order["order_id"], "pattern": "fake_seller"})
                if self.rng.random() < 0.8:
                    self._review(order, 5, self.rng.choice(texts.FAKE_REVIEWS))
            # Real-looking shoppers buy there too
            for _ in range(self.rng.randint(20, 60)):
                order, item = self._order(self._person(), period, "one_time_buyer", group, self.rng.choice(listings))
                self._review(order, self._honest_score())
                if self.rng.random() < 0.1:
                    self._honest_return(order, item)
