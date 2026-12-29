CREATE TABLE IF NOT EXISTS customers (
    customer_id text PRIMARY KEY,
    country     text        NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
)
;

CREATE TABLE IF NOT EXISTS products (

    stock_code  text PRIMARY KEY,
    description text,
    unit_price  numeric(12, 3),
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()


);

CREATE TABLE IF NOT EXISTS orders (

    invoice_no  text PRIMARY KEY,
    customer_id text REFERENCES customers (customer_id),  -- NULL = guest order
    country     text        NOT NULL,
    order_ts    timestamp   NOT NULL,                     
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()     


)
;


CREATE TABLE IF NOT EXISTS order_items (

  order_item_id bigint PRIMARY KEY,                  
    invoice_no    text    NOT NULL REFERENCES orders (invoice_no),
    stock_code    text    NOT NULL REFERENCES products (stock_code),
    description   text,                                  
    quantity      integer NOT NULL,
    unit_price    numeric(12, 3) NOT NULL,                
    item_ts       timestamp   NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now(

    )
CREATE INDEX IF NOT EXISTS idx_orders_order_ts        ON orders (order_ts);
CREATE INDEX IF NOT EXISTS idx_orders_updated_at      ON orders (updated_at);
CREATE INDEX IF NOT EXISTS idx_order_items_invoice_no ON order_items (invoice_no);
CREATE INDEX IF NOT EXISTS idx_order_items_updated_at ON order_items (updated_at);

