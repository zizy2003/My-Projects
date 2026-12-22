CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;

CREATE TABLE IF NOT EXISTS raw.online_retail (
    row_id       bigint GENERATED ALWAYS AS IDENTITY,
    invoice_no   text,
    stock_code   text,
    description  text,
    quantity     text,
    invoice_date text,
    unit_price   text,
    customer_id  text,
    country      text,
    loaded_at    timestamptz NOT NULL DEFAULT now()
);

BEGIN;
TRUNCATE raw.online_retail RESTART IDENTITY;
COPY raw.online_retail
    (invoice_no, stock_code, description, quantity, invoice_date, unit_price, customer_id, country)
FROM 'C:\Users\lelik\Desktop\vs\AlexIrnazarovPet_projects\E-commerceDataPipeline\data\data.csv'
WITH (FORMAT csv, HEADER true, ENCODING 'LATIN1');
COMMIT;
