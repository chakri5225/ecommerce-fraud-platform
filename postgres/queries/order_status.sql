\pset pager off
\pset footer off
SELECT order_status, count(*) FROM shop.orders GROUP BY 1 ORDER BY 1;
