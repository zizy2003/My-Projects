
CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.customers (
    customer_id text PRIMARY KEY,
    country     text,
    created_at  timestamptz,
    updated_at  timestamptz,
    loaded_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.products (
    stock_code  text PRIMARY KEY,
    description text,
    unit_price  numeric(12, 3),
    created_at  timestamptz,
    updated_at  timestamptz,
    loaded_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.orders (
    invoice_no  text PRIMARY KEY,
    customer_id text,
    country     text,
    order_ts    timestamp,
    created_at  timestamptz,
    updated_at  timestamptz,
    loaded_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.order_items (
    order_item_id bigint PRIMARY KEY,
    invoice_no    text,
    stock_code    text,
    description   text,
    quantity      integer,
    unit_price    numeric(12, 3),
    item_ts       timestamp,
    created_at    timestamptz,
    updated_at    timestamptz,
    loaded_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.load_state (
    table_name text PRIMARY KEY,
    watermark  timestamptz NOT NULL
);