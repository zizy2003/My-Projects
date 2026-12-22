DROP VIEW IF EXISTS staging.stg_order_lines_clean;
DROP VIEW IF EXISTS staging.stg_order_lines;

CREATE VIEW  staging.stg_order_lines  AS
WITH typed AS (

SELECT row_id,
TRIM(invoice_no) AS invoice_no,
UPPER(TRIM(stock_code)) AS stock_code,
NULLIF(TRIM(description), '') AS description,
quantity::integer as quantity,
to_timestamp(invoice_date, 'MM/DD/YYYY HH24:MI')::timestamp AS invoice_ts,
unit_price::numeric(12,3) AS unit_price,
NULLIF(TRIM(customer_id),'') AS customer_id,
TRIM(country) AS country
FROM raw.online_retail


)


SELECT t.*,
invoice_ts::date AS invoice_date,
EXTRACT(HOUR FROM invoice_ts)::int AS invoice_hour,
quantity * unit_price AS line_amount,
invoice_no LIKE 'C%' AS is_cancellation,
customer_id IS NULL AS is_guest,
unit_price <= 0 AS is_bad_price,
stock_code IN ('AMAZONFEE', 'POST', 'M', 'B', 'D', 'S', 'CRUK',
                   'DOT', 'BANK CHARGES', 'C2') AS is_service,

invoice_no IN ('541431', 'C541433', '581483', 'C581484') AS is_outlier,
ROW_NUMBER() OVER(PARTITION BY invoice_no, stock_code, description, quantity,
                     invoice_ts, unit_price, customer_id, country ORDER BY row_id ) > 1
AS is_duplicate
FROM typed t;



CREATE VIEW staging.stg_order_lines_clean AS
SELECT row_id, invoice_no, stock_code, description, quantity, invoice_ts, invoice_date,
       invoice_hour, unit_price, line_amount, customer_id, country, is_cancellation, is_guest
FROM staging.stg_order_lines
WHERE NOT is_bad_price
  AND NOT is_service
  AND NOT is_outlier
  AND NOT is_duplicate;