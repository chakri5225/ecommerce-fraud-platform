\pset pager off
\pset footer off
\echo '1. How big is the shop? (money is in Brazilian reais)'
SELECT (SELECT count(DISTINCT customer_unique_id) FROM shop.customers) AS people,
       (SELECT count(*) FROM shop.sellers) AS sellers, (SELECT count(*) FROM shop.orders) AS orders,
       (SELECT count(*) FROM shop.returns) AS returns,
       (SELECT sum(refund_amount) FROM shop.returns WHERE return_status = 'refunded') AS refunded;

\echo '2. How much of it is real?'
SELECT CASE WHEN s.order_id IS NULL THEN 'real Olist orders' ELSE 'simulated orders' END AS source, count(*) AS orders
FROM shop.orders LEFT JOIN lab.simulated_orders s USING (order_id) GROUP BY 1 ORDER BY 1;

\echo '3. Fake seller clue: orders placed from the seller''s own device or IP address'
SELECT left(i.seller_id, 8) AS seller, count(*) AS items_sold,
       count(*) FILTER (WHERE c.device_id = l.device_id OR c.ip_address = l.ip_address) AS from_seller_itself
FROM shop.order_items i JOIN shop.checkout_sessions c USING (order_id) JOIN shop.seller_logins l USING (seller_id)
GROUP BY i.seller_id HAVING count(*) FILTER (WHERE c.device_id = l.device_id OR c.ip_address = l.ip_address) > 0
ORDER BY from_seller_itself DESC LIMIT 5;

\echo '4. Empty box clue: the returned parcel weighs less than half of the product'
SELECT left(r.return_id, 8) AS return, p.product_category_name AS category, p.product_weight_g AS expected_g,
       r.received_weight_g AS received_g, r.refund_amount
FROM shop.returns r JOIN shop.order_items i USING (order_id, order_item_id) JOIN shop.products p USING (product_id)
WHERE r.received_weight_g < 0.5 * p.product_weight_g
ORDER BY r.refund_amount DESC LIMIT 5;

\echo '5. Return ring clue: one device, many people, many returns'
SELECT c.device_id, count(DISTINCT u.customer_unique_id) AS people, count(DISTINCT o.order_id) AS orders,
       count(DISTINCT r.return_id) AS returns
FROM shop.checkout_sessions c JOIN shop.orders o USING (order_id) JOIN shop.customers u USING (customer_id)
LEFT JOIN shop.returns r USING (order_id)
GROUP BY 1 HAVING count(DISTINCT u.customer_unique_id) >= 3
ORDER BY count(DISTINCT r.return_id) DESC LIMIT 5;

\echo '6. The answer key: fraud cases planted in the data'
SELECT pattern, count(*) AS cases, sum(amount) AS amount FROM (
    SELECT f.pattern, r.refund_amount AS amount FROM lab.fraud_returns f JOIN shop.returns r USING (return_id)
    UNION ALL
    SELECT f.pattern, i.price FROM lab.fraud_orders f JOIN shop.order_items i USING (order_id)
) x GROUP BY 1 ORDER BY 1;
