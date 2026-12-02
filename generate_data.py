"""
generate_data.py
Synthetic quick-commerce dataset for the SQL portfolio project.

Usage:   python generate_data.py            (writes CSVs into ./data)
         python generate_data.py my_folder  (writes CSVs into ./my_folder)

Needs:   pip install pandas
All data is synthetic. Patterns are planted on purpose so there is
something real to find (see the list at the bottom of this file).
"""
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

SEED = 42
N_USERS = 12_000
START = date(2026, 1, 1)           # first possible signup
SIGNUP_END = date(2026, 9, 25)     # last possible signup
OBS_END = datetime(2026, 9, 30, 23, 59, 59)   # data ends here
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(SEED)

# ---------------------------------------------------------------- dark stores
STORES = [
    (1, "Andheri West DS", "Mumbai", "Andheri"),
    (2, "Bandra DS", "Mumbai", "Bandra"),
    (3, "Powai DS", "Mumbai", "Powai"),
    (4, "Thane DS", "Mumbai", "Thane"),
    (5, "Indiranagar DS", "Bengaluru", "Indiranagar"),
    (6, "Koramangala DS", "Bengaluru", "Koramangala"),
    (7, "HSR Layout DS", "Bengaluru", "HSR"),
    (8, "Gurugram Sec 56 DS", "Delhi NCR", "Gurugram"),
    (9, "Noida Sec 62 DS", "Delhi NCR", "Noida"),
    (10, "Dwarka DS", "Delhi NCR", "Dwarka"),
    (11, "Whitefield DS", "Bengaluru", "Whitefield"),
    (12, "Lower Parel DS", "Mumbai", "Lower Parel"),
]
SLOW_STORE = 4   # Thane: many late deliveries
DNR_STORE = 9    # Noida: many "delivered but not received" cases
stores_by_city = {}
for s in STORES:
    stores_by_city.setdefault(s[2], []).append(s[0])
dark_stores = pd.DataFrame(
    [(s[0], s[1], s[2], s[3], (date(2025, 1, 1) + timedelta(days=rng.randint(0, 300))).isoformat())
     for s in STORES],
    columns=["store_id", "store_name", "city", "zone", "opened_date"],
)

# ------------------------------------------------------------------- products
CATEGORIES = {  # name: (how many products, min price, max price, popularity weight)
    "Fruits & Vegetables": (30, 15, 120, 0.25),
    "Dairy & Eggs": (20, 12, 90, 0.20),
    "Snacks": (25, 10, 80, 0.15),
    "Beverages": (20, 15, 110, 0.12),
    "Staples": (15, 40, 300, 0.10),
    "Packaged Food": (15, 20, 150, 0.08),
    "Personal Care": (10, 50, 350, 0.05),
    "Household": (10, 30, 250, 0.05),
}
prod_rows, products_by_cat = [], {}
pid = 0
for cat, (n, lo, hi, _) in CATEGORIES.items():
    for i in range(1, n + 1):
        pid += 1
        prod_rows.append((pid, f"{cat} SKU {i:02d}", cat, rng.randint(lo, hi)))
        products_by_cat.setdefault(cat, []).append(pid)
products = pd.DataFrame(prod_rows, columns=["product_id", "product_name", "category", "price"])
price_of = dict(zip(products.product_id, products.price))
cat_names = list(CATEGORIES)
cat_weights = [CATEGORIES[c][3] for c in cat_names]


def pick_product():
    cat = rng.choices(cat_names, cat_weights)[0]
    return rng.choice(products_by_cat[cat])


# ---------------------------------------------------------------------- users
CHANNELS = ["organic", "paid_social", "referral", "search_ads"]
CHANNEL_W = [0.40, 0.25, 0.15, 0.20]
CITIES = ["Mumbai", "Bengaluru", "Delhi NCR"]
CITY_W = [0.40, 0.35, 0.25]
PAY_OK = {"organic": 0.84, "referral": 0.86, "search_ads": 0.80, "paid_social": 0.68}  # planted
HOUR_W = [1, .5, .3, .2, .2, .5, 1.5, 3, 5, 4, 3, 3, 4, 4, 3, 3, 4, 5, 7, 9, 10, 9, 6, 3]
signup_span = (SIGNUP_END - START).days

users, events, orders, order_items, tickets = [], [], [], [], []
session_id = 0


def at_hour(d, hour=None):
    h = hour if hour is not None else rng.choices(range(24), HOUR_W)[0]
    return datetime(d.year, d.month, d.day, h, rng.randint(0, 59), rng.randint(0, 59))


for uid in range(1, N_USERS + 1):
    signup = START + timedelta(days=rng.randint(0, signup_span))
    channel = rng.choices(CHANNELS, CHANNEL_W)[0]
    city = rng.choices(CITIES, CITY_W)[0]
    home_store = rng.choice(stores_by_city[city])
    device = "android" if rng.random() < 0.72 else "ios"
    users.append((uid, signup.isoformat(), channel, None if rng.random() < 0.01 else city, device, home_store))

    weekly_rate = max(0.25, min(5.0, 2.718 ** rng.gauss(0.2, 0.6)))
    gap_mult = 1.0
    coupon_user = rng.random() < (0.55 if channel == "paid_social" else 0.30)   # planted
    if coupon_user:
        gap_mult *= 1.25
    n_orders, churned = 0, False
    t = at_hour(signup)

    while not churned and t <= OBS_END:
        session_id += 1
        ts = t
        events.append((uid, session_id, "app_open", ts, None))
        if rng.random() < 0.90:                                   # browsed
            for _ in range(rng.randint(1, 3)):
                ts += timedelta(seconds=rng.randint(15, 90))
                events.append((uid, session_id, "product_view", ts, pick_product()))
            if rng.random() < (0.60 if device == "ios" else 0.52):  # added to cart
                cart = {}
                for _ in range(rng.randint(1, 5)):
                    p = pick_product()
                    cart[p] = cart.get(p, 0) + rng.choice([1, 1, 1, 2, 2, 3])
                    ts += timedelta(seconds=rng.randint(10, 60))
                    events.append((uid, session_id, "add_to_cart", ts, p))
                if rng.random() < 0.62:                           # started checkout
                    ts += timedelta(seconds=rng.randint(20, 120))
                    events.append((uid, session_id, "checkout_started", ts, None))
                    ts += timedelta(seconds=rng.randint(10, 90))
                    if rng.random() < PAY_OK[channel]:            # paid
                        events.append((uid, session_id, "payment_success", ts, None))
                        n_orders += 1
                        # ---------------------------------------------- the order
                        store = home_store if rng.random() < 0.9 else rng.choice(stores_by_city[city])
                        gross = sum(price_of[p] * q for p, q in cart.items())
                        coupon, discount, fee = None, 0, 25 if gross < 199 else 0
                        if n_orders == 1 and coupon_user:
                            coupon, discount = "WELCOME50", min(50, round(gross * 0.3))
                        elif rng.random() < 0.05:
                            coupon, fee = "FREEDEL", 0
                        total = gross - discount + fee
                        method = rng.choices(["upi", "card", "cod", "wallet"], [0.60, 0.20, 0.10, 0.10])[0]
                        promised = rng.choices([10, 15, 20], [0.55, 0.30, 0.15])[0]
                        hour = ts.hour
                        status = "cancelled" if rng.random() < 0.025 else "delivered"
                        actual, late, dnr = None, False, False
                        if status == "delivered":
                            p_late = 0.42 if store == SLOW_STORE else 0.10
                            if 19 <= hour <= 22:
                                p_late += 0.08                    # evening rush (planted)
                            late = rng.random() < p_late
                            if late:
                                extra = rng.randint(4, 14) if store == SLOW_STORE else rng.randint(2, 10)
                                actual = promised + extra
                            else:
                                actual = max(4, promised - rng.randint(1, 4))
                            dnr = rng.random() < (0.07 if store == DNR_STORE else 0.006)  # planted
                        oid = len(orders) + 1                     # temporary id, remapped below
                        orders.append(dict(tmp=oid, user_id=uid, store_id=store, order_time=ts,
                                           order_status=status, payment_method=method,
                                           coupon_code=coupon, discount_amount=discount,
                                           delivery_fee=fee, order_total=total,
                                           promised_minutes=promised, actual_minutes=actual))
                        for p, q in cart.items():
                            order_items.append((oid, p, q, price_of[p]))
                        # -------------------------------------------- support ticket
                        if status == "delivered":
                            issue = None
                            if dnr:
                                issue = "delivered_not_received"
                            elif late and rng.random() < 0.14:
                                issue = "late_delivery"
                            elif rng.random() < 0.025:
                                issue = rng.choices(["missing_item", "quality_issue", "wrong_item"],
                                                    [0.40, 0.35, 0.25])[0]
                            if issue:
                                created = ts + timedelta(minutes=actual + rng.randint(5, 240))
                                if issue == "delivered_not_received":
                                    refund = total if rng.random() < 0.85 else 0
                                    res_h = round(rng.gammavariate(2.0, 11.0), 1)   # slow
                                elif issue == "late_delivery":
                                    refund = fee if rng.random() < 0.3 else 0
                                    res_h = round(rng.gammavariate(2.0, 3.0), 1)
                                else:
                                    refund = rng.randint(20, 150)
                                    res_h = round(rng.gammavariate(2.0, 3.0), 1)
                                is_open = rng.random() < 0.04
                                tickets.append((oid, uid, created, issue,
                                                "open" if is_open else "resolved",
                                                None if is_open else res_h, refund))
                        # ------------------------------------- churn after an order
                        churn = 0.05
                        if n_orders == 1 and late:
                            churn += 0.22                          # bad first order (planted)
                        if late:
                            churn += 0.04
                            gap_mult = max(gap_mult, 1.3)
                        if dnr:
                            churn += 0.30
                        if coupon_user:
                            churn += 0.03
                        churned = rng.random() < churn
                    else:
                        events.append((uid, session_id, "payment_failed", ts, None))
        if n_orders == 0 and rng.random() < 0.12:                  # never ordered, drifts away
            churned = True
        elif n_orders > 0 and rng.random() < 0.02:
            churned = True
        gap_days = max(1, round(rng.expovariate(weekly_rate / 7.0 / gap_mult)))
        t = at_hour(t.date() + timedelta(days=gap_days))

# ------------------------------------------------------------------ assemble
# orders: renumber chronologically so order_id grows with time
orders.sort(key=lambda o: o["order_time"])
remap = {o["tmp"]: i for i, o in enumerate(orders, start=1)}
orders_df = pd.DataFrame(orders)
orders_df["order_id"] = orders_df["tmp"].map(remap)
orders_df = orders_df[["order_id", "user_id", "store_id", "order_time", "order_status", "payment_method",
                       "coupon_code", "discount_amount", "delivery_fee", "order_total",
                       "promised_minutes", "actual_minutes"]]
orders_df["actual_minutes"] = orders_df["actual_minutes"].astype("Int64")

items_df = pd.DataFrame(order_items, columns=["order_id", "product_id", "quantity", "unit_price"])
items_df["order_id"] = items_df["order_id"].map(remap)
items_df = items_df.sort_values("order_id").reset_index(drop=True)
items_df.insert(0, "order_item_id", range(1, len(items_df) + 1))

tickets_df = pd.DataFrame(tickets, columns=["order_id", "user_id", "created_at", "issue_type",
                                            "status", "resolution_hours", "refund_amount"])
tickets_df["order_id"] = tickets_df["order_id"].map(remap)
tickets_df = tickets_df.sort_values("created_at").reset_index(drop=True)
tickets_df.insert(0, "ticket_id", range(1, len(tickets_df) + 1))

events.sort(key=lambda e: (e[3], e[1]))
dup_events = []
for e in events:                                   # ~0.5% duplicated rows (dirty data on purpose)
    dup_events.append(e)
    if rng.random() < 0.005:
        dup_events.append(e)
events_df = pd.DataFrame(dup_events, columns=["user_id", "session_id", "event_name", "event_time", "product_id"])
events_df.insert(0, "event_id", range(1, len(events_df) + 1))
events_df["product_id"] = events_df["product_id"].astype("Int64")

users_df = pd.DataFrame(users, columns=["user_id", "signup_date", "acquisition_channel", "city",
                                        "device", "home_store_id"])

for name, df in [("users", users_df), ("dark_stores", dark_stores), ("products", products),
                 ("events", events_df), ("orders", orders_df), ("order_items", items_df),
                 ("support_tickets", tickets_df)]:
    df.to_csv(OUT / f"{name}.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    print(f"{name:16s}{len(df):>9,} rows")

# Planted patterns (what your analysis should discover):
#  1. paid_social users drop off most at the payment step
#  2. Thane DS (store 4) is late far more often than any other store
#  3. Noida Sec 62 DS (store 9) has ~10x the DNR (delivered-but-not-received) rate
#  4. a late FIRST order sharply lowers the chance of a second order
#  5. a DNR ticket is the strongest churn trigger
#  6. 7pm to 10pm orders are late more often
#  7. WELCOME50 (first-order coupon) users retain worse
