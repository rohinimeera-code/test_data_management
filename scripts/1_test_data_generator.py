"""
Script 1: Test Data Generator
==============================
Generates realistic test data for users, orders, and transactions.
Outputs data as CSV and Excel files for use in downstream QA scripts.

Usage:
    python 1_test_data_generator.py
    python 1_test_data_generator.py --records 500 --output ../data
"""

import argparse
import csv
import os
import random
from datetime import datetime, timedelta

import pandas as pd
from faker import Faker

fake = Faker()
Faker.seed(42)
random.seed(42)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# ── Constants ─────────────────────────────────────────────────────────────────
STATUSES      = ["active", "inactive", "pending", "suspended"]
ORDER_STATUS  = ["placed", "processing", "shipped", "delivered", "cancelled", "returned"]
CATEGORIES    = ["Electronics", "Clothing", "Books", "Home & Garden", "Sports", "Toys"]
DEFECT_SEVERITY = ["Critical", "High", "Medium", "Low"]
MODULES       = ["Login", "Checkout", "Search", "Profile", "Payments", "Notifications"]


# ── Generators ────────────────────────────────────────────────────────────────

def generate_users(n: int) -> list[dict]:
    """Generate n synthetic user records."""
    users = []
    for i in range(1, n + 1):
        dob = fake.date_of_birth(minimum_age=18, maximum_age=70)
        users.append({
            "user_id":      f"USR-{i:05d}",
            "name":         fake.name(),
            "email":        fake.email(),
            "phone":        fake.phone_number(),
            "dob":          dob.strftime("%Y-%m-%d"),
            "address":      fake.address().replace("\n", ", "),
            "city":         fake.city(),
            "country":      fake.country_code(),
            "status":       random.choice(STATUSES),
            "signup_date":  fake.date_between(start_date="-5y", end_date="today").strftime("%Y-%m-%d"),
            "last_login":   fake.date_between(start_date="-1y", end_date="today").strftime("%Y-%m-%d"),
        })
    return users


def generate_orders(n: int, user_ids: list[str]) -> list[dict]:
    """Generate n synthetic order records linked to existing users."""
    orders = []
    for i in range(1, n + 1):
        order_date = fake.date_between(start_date="-2y", end_date="today")
        qty = random.randint(1, 10)
        unit_price = round(random.uniform(5.0, 500.0), 2)
        orders.append({
            "order_id":     f"ORD-{i:06d}",
            "user_id":      random.choice(user_ids),
            "product_name": fake.catch_phrase(),
            "category":     random.choice(CATEGORIES),
            "quantity":     qty,
            "unit_price":   unit_price,
            "total_amount": round(qty * unit_price, 2),
            "status":       random.choice(ORDER_STATUS),
            "order_date":   order_date.strftime("%Y-%m-%d"),
            "delivery_date": (order_date + timedelta(days=random.randint(1, 14))).strftime("%Y-%m-%d"),
        })
    return orders


def generate_defects(n: int) -> list[dict]:
    """Generate n synthetic defect/bug records for QA analysis."""
    defects = []
    for i in range(1, n + 1):
        found_date = fake.date_between(start_date="-1y", end_date="today")
        resolved = random.choice([True, True, False])
        defects.append({
            "defect_id":     f"BUG-{i:04d}",
            "title":         fake.sentence(nb_words=6).rstrip("."),
            "module":        random.choice(MODULES),
            "severity":      random.choice(DEFECT_SEVERITY),
            "reported_by":   fake.name(),
            "assigned_to":   fake.name(),
            "found_date":    found_date.strftime("%Y-%m-%d"),
            "resolved_date": (found_date + timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d") if resolved else "",
            "status":        "Closed" if resolved else random.choice(["Open", "In Progress", "Reopened"]),
            "environment":   random.choice(["QA", "Staging", "UAT", "Production"]),
        })
    return defects


# ── Writers ───────────────────────────────────────────────────────────────────

def save_to_csv(records: list[dict], filename: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    return path


def save_to_excel(datasets: dict[str, list[dict]], filename: str) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, filename)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet_name, records in datasets.items():
            df = pd.DataFrame(records)
            df.to_excel(writer, sheet_name=sheet_name, index=False)
    return path


# ── Main ──────────────────────────────────────────────────────────────────────

def main(n_users: int = 100, n_orders: int = 300, n_defects: int = 80):
    print(f"\n{'='*55}")
    print("  TEST DATA GENERATOR")
    print(f"{'='*55}")

    print(f"\n[1/3] Generating {n_users} users …")
    users = generate_users(n_users)
    user_ids = [u["user_id"] for u in users]
    users_csv = save_to_csv(users, "users.csv")
    print(f"      ✓ Saved → {users_csv}")

    print(f"\n[2/3] Generating {n_orders} orders …")
    orders = generate_orders(n_orders, user_ids)
    orders_csv = save_to_csv(orders, "orders.csv")
    print(f"      ✓ Saved → {orders_csv}")

    print(f"\n[3/3] Generating {n_defects} defect records …")
    defects = generate_defects(n_defects)
    defects_csv = save_to_csv(defects, "defects.csv")
    print(f"      ✓ Saved → {defects_csv}")

    # Also write combined Excel workbook
    xl_path = save_to_excel(
        {"Users": users, "Orders": orders, "Defects": defects},
        "test_data_combined.xlsx"
    )
    print(f"\n[+]   Combined Excel workbook → {xl_path}")

    print(f"\n{'='*55}")
    print("  Summary")
    print(f"{'='*55}")
    print(f"  Users   : {len(users):>5} records")
    print(f"  Orders  : {len(orders):>5} records")
    print(f"  Defects : {len(defects):>5} records")
    print(f"{'='*55}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic QA test data")
    parser.add_argument("--users",   type=int, default=100, help="Number of user records (default: 100)")
    parser.add_argument("--orders",  type=int, default=300, help="Number of order records (default: 300)")
    parser.add_argument("--defects", type=int, default=80,  help="Number of defect records (default: 80)")
    args = parser.parse_args()

    main(n_users=args.users, n_orders=args.orders, n_defects=args.defects)
