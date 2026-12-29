"""Incremental load: copy new and changed rows from shop_source to ecommerce_dwh.raw.

Usage:
    python ingestion/load_raw.py
"""
import os

import psycopg
from psycopg import sql

SERVER = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5433"),
    "user": os.getenv("DB_USER", "shop"),
    "password": os.getenv("DB_PASSWORD", "shop"),
}
SOURCE_DB = os.getenv("SOURCE_DB", "shop_source")
TARGET_DB = os.getenv("TARGET_DB", "ecommerce_dwh")

# Re-read a few minutes before the watermark to catch rows committed late.
# This is safe: the upsert skips rows that are already loaded.
LOOKBACK = "5 minutes"

# table: (primary key, other columns)
TABLES = {
    "customers": ("customer_id", ["country", "created_at", "updated_at"]),
    "products": ("stock_code", ["description", "unit_price", "created_at", "updated_at"]),
    "orders": ("invoice_no", ["customer_id", "country", "order_ts", "created_at", "updated_at"]),
    "order_items": ("order_item_id", ["invoice_no", "stock_code", "description", "quantity",
                                      "unit_price", "item_ts", "created_at", "updated_at"]),
}


def load_table(source, target, table, key, other_columns):
    """Load one table and return the number of inserted or updated rows."""
    columns = [key] + other_columns
    names = {
        "table": sql.Identifier(table),
        "tmp": sql.Identifier(f"tmp_{table}"),
        "key": sql.Identifier(key),
        "cols": sql.SQL(", ").join(map(sql.Identifier, columns)),
        "updates": sql.SQL(", ").join(
            sql.SQL("{c} = EXCLUDED.{c}").format(c=sql.Identifier(c)) for c in other_columns
        ),
    }

    # 1. Where did the previous load stop?
    row = target.execute(
        "SELECT watermark FROM raw.load_state WHERE table_name = %s", (table,)
    ).fetchone()
    watermark = row[0] if row else None

    # 2. Read only new and changed rows from the shop.
    query = sql.SQL("SELECT {cols} FROM {table}").format(**names)
    params = ()
    if watermark is not None:
        query += sql.SQL(" WHERE updated_at > %s::timestamptz - %s::interval")
        params = (watermark, LOOKBACK)

    # 3. Put them into a temporary table in the warehouse.
    target.execute(
        sql.SQL("CREATE TEMP TABLE {tmp} ON COMMIT DROP AS "
                "SELECT {cols} FROM raw.{table} WITH NO DATA").format(**names)
    )
    with source.cursor(name=f"read_{table}") as reader:
        reader.itersize = 10_000
        reader.execute(query, params)
        with target.cursor().copy(
            sql.SQL("COPY {tmp} ({cols}) FROM STDIN").format(**names)
        ) as copy:
            for record in reader:
                copy.write_row(record)

    # 4. Upsert: insert new keys, update changed rows, skip the rest.
    written = target.execute(
        sql.SQL(
            "INSERT INTO raw.{table} AS t ({cols}) SELECT {cols} FROM {tmp} "
            "ON CONFLICT ({key}) DO UPDATE SET {updates}, loaded_at = now() "
            "WHERE t.updated_at < EXCLUDED.updated_at"
        ).format(**names)
    ).rowcount

    # 5. Remember the new stopping point.
    target.execute(
        sql.SQL(
            "INSERT INTO raw.load_state (table_name, watermark) "
            "SELECT %s, MAX(updated_at) FROM {tmp} HAVING MAX(updated_at) IS NOT NULL "
            "ON CONFLICT (table_name) DO UPDATE "
            "SET watermark = GREATEST(load_state.watermark, EXCLUDED.watermark)"
        ).format(**names),
        (table,),
    )
    return written


def main():
    with psycopg.connect(**SERVER, dbname=SOURCE_DB) as source, \
         psycopg.connect(**SERVER, dbname=TARGET_DB) as target:
        # All four tables are read from the same consistent snapshot of the shop.
        source.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        source.read_only = True

        # The warehouse side is one transaction: everything is saved or nothing is.
        for table, (key, other_columns) in TABLES.items():
            written = load_table(source, target, table, key, other_columns)
            print(f"{table}: {written} rows inserted or updated")


if __name__ == "__main__":
    main()
