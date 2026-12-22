SELECT COUNT(*)                                       AS total_rows,
       COUNT(DISTINCT invoice_no)                     AS invoices,
       COUNT(*) FILTER (WHERE invoice_no LIKE 'C%')   AS cancel_rows,
       COUNT(DISTINCT stock_code)                     AS products,
       COUNT(DISTINCT COALESCE(customer_id, 'Guest')) AS customers,
       SUM(quantity::int * unit_price::numeric)       AS revenue
FROM raw.online_retail
WHERE unit_price::numeric > 0
  AND stock_code NOT IN ('AMAZONFEE', 'POST', 'M', 'B', 'D', 'S', 'CRUK')
  AND invoice_no NOT IN ('541431', '581483');


WITH legacy AS (
    SELECT s.*
    FROM staging.stg_order_lines s
    JOIN raw.online_retail r USING (row_id)
    WHERE NOT s.is_bad_price
      AND r.stock_code NOT IN ('AMAZONFEE', 'POST', 'M', 'B', 'D', 'S', 'CRUK')
      AND s.invoice_no NOT IN ('541431', '581483')
)
SELECT 1 AS step, 'Pandas cleaning' AS item, COUNT(*) AS line_count, SUM(line_amount) AS amount FROM legacy
UNION ALL
SELECT 2, 'Removed cancellations of two outliers', -COUNT(*), -SUM(line_amount) FROM legacy WHERE is_outlier
UNION ALL
SELECT 3, 'Removed DOT, BANK CHARGES, C2, m', -COUNT(*), -SUM(line_amount)
FROM legacy WHERE is_service AND NOT is_outlier
UNION ALL
SELECT 4, 'Removed exact duplicates', -COUNT(*), -SUM(line_amount)
FROM legacy WHERE is_duplicate AND NOT is_service AND NOT is_outlier
UNION ALL
SELECT 5, 'New Cleaning', COUNT(*), SUM(line_amount) FROM staging.stg_order_lines_clean
ORDER BY step;