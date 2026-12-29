"""Simulate the online shop: add the next day of orders to shop_source.

Usage:
    python simulator/simulate_day.py             # add one day
    python simulator/simulate_day.py --days 7    # add seven days
"""
import argparse
import csv
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import psycopg

CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "data.csv"

DB = {
    "host": os.getenv("SHOP_DB_HOST", "localhost"),
    "port": os.getenv("SHOP_DB_PORT", "5433"),
    "dbname": os.getenv("SHOP_DB_NAME", "shop_source"),
    "user": os.getenv("SHOP_DB_USER", "shop"),
    "password": os.getenv("SHOP_DB_PASSWORD", "shop"),
}


def read_csv_by_day():
    """Read the CSV and group its lines by order date."""
    days = defaultdict(list)
    with open(CSV_PATH, encoding="latin-1", newline="") as f:
        for line_id, row in enumerate(csv.DictReader(f), start=1):
            ts = datetime.strptime(row["InvoiceDate"], "%m/%d/%Y %H:%M")
            days[ts.date()].append({
                "id": line_id,
                "invoice": row["InvoiceNo"],
                "code": row["StockCode"],
                "description": row["Description"].strip() or None,
                "quantity": int(row["Quantity"]),
                "ts": ts,
                "price": row["UnitPrice"],
                "customer": row["CustomerID"] or None,
                "country": row["Country"],
            })
    return days


def load_day(cur, lines):
    """Insert one day of data. Parents go first because of the foreign keys."""
    customers, products, orders = {}, {}, {}

    for r in lines:
        if r["customer"]:
            customers[r["customer"]] = r["country"]

        # The latest regular sale of the day defines the current price.
        product = products.setdefault(r["code"], {"description": None, "price": None})
        if float(r["price"]) > 0 and r["quantity"] > 0:
            product["description"] = r["description"]
            product["price"] = r["price"]

        orders.setdefault(r["invoice"], (r["invoice"], r["customer"], r["country"], r["ts"]))

    # updated_at changes only when the row itself has really changed.
    cur.executemany(
        """
        INSERT INTO customers (customer_id, country) VALUES (%s, %s)
        ON CONFLICT (customer_id) DO UPDATE
            SET country = EXCLUDED.country, updated_at = now()
            WHERE customers.country IS DISTINCT FROM EXCLUDED.country
        """,
        list(customers.items()),
    )
    cur.executemany(
        """
        INSERT INTO products (stock_code, description, unit_price) VALUES (%s, %s, %s)
        ON CONFLICT (stock_code) DO UPDATE
            SET description = COALESCE(EXCLUDED.description, products.description),
                unit_price  = COALESCE(EXCLUDED.unit_price, products.unit_price),
                updated_at  = now()
            WHERE (products.description, products.unit_price) IS DISTINCT FROM
                  (COALESCE(EXCLUDED.description, products.description),
                   COALESCE(EXCLUDED.unit_price, products.unit_price))
        """,
        [(code, p["description"], p["price"]) for code, p in products.items()],
    )
    cur.executemany(
        "INSERT INTO orders (invoice_no, customer_id, country, order_ts) VALUES (%s, %s, %s, %s)",
        list(orders.values()),
    )
    with cur.copy(
        """COPY order_items (order_item_id, invoice_no, stock_code, description,
                             quantity, unit_price, item_ts) FROM STDIN"""
    ) as copy:
        for r in lines:
            copy.write_row((r["id"], r["invoice"], r["code"], r["description"],
                            r["quantity"], r["price"], r["ts"]))
    return len(orders)


def main():
    parser = argparse.ArgumentParser(description="Add the next day(s) of orders to the shop.")
    parser.add_argument("--days", type=int, default=1, help="how many days to add")
    args = parser.parse_args()

    days = read_csv_by_day()

    with psycopg.connect(**DB, autocommit=True) as conn:
        # The shop itself remembers progress: continue after its last order date.
        last_day = conn.execute("SELECT MAX(order_ts)::date FROM orders").fetchone()[0]
        pending = [d for d in sorted(days) if last_day is None or d > last_day]

        if not pending:
            print("No more days left in the dataset.")
            return

        for day in pending[:args.days]:
            # One transaction per day: a day is loaded completely or not at all.
            with conn.transaction(), conn.cursor() as cur:
                order_count = load_day(cur, days[day])
            print(f"{day}: {order_count} orders, {len(days[day])} items")


if __name__ == "__main__":
    main()
