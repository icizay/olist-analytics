-- name: monthly_kpis
-- Revenue (items + freight), orders, average order value and unique customers per month.
-- Delivered orders only; months with very few orders at the edges of the dataset are dropped.
WITH order_value AS (
    SELECT order_id, SUM(price + freight_value) AS value
    FROM order_items GROUP BY order_id
)
SELECT strftime('%Y-%m', o.order_purchase_timestamp)            AS month,
       COUNT(*)                                                  AS orders,
       ROUND(SUM(v.value), 0)                                    AS revenue_brl,
       ROUND(AVG(v.value), 2)                                    AS avg_order_value_brl,
       COUNT(DISTINCT c.customer_unique_id)                      AS customers
FROM orders o
JOIN order_value v USING (order_id)
JOIN customers c USING (customer_id)
WHERE o.order_status = 'delivered'
GROUP BY month
HAVING COUNT(*) >= 100
ORDER BY month;

-- name: repeat_rate
-- Share of customers (by customer_unique_id) with more than one delivered order.
WITH per_customer AS (
    SELECT c.customer_unique_id, COUNT(*) AS n_orders
    FROM orders o JOIN customers c USING (customer_id)
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
)
SELECT COUNT(*)                                             AS customers,
       SUM(n_orders > 1)                                    AS repeat_customers,
       ROUND(100.0 * SUM(n_orders > 1) / COUNT(*), 2)       AS repeat_pct
FROM per_customer;

-- name: cohort_retention
-- Monthly acquisition cohorts: % of each cohort that ordered again 1, 2, 3 and 6 months later.
WITH firsts AS (
    SELECT c.customer_unique_id,
           MIN(date(o.order_purchase_timestamp, 'start of month')) AS cohort
    FROM orders o JOIN customers c USING (customer_id)
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
),
activity AS (
    SELECT DISTINCT c.customer_unique_id,
           date(o.order_purchase_timestamp, 'start of month') AS month
    FROM orders o JOIN customers c USING (customer_id)
    WHERE o.order_status = 'delivered'
),
offsets AS (
    SELECT f.cohort, f.customer_unique_id,
           (CAST(strftime('%Y', a.month) AS INT) - CAST(strftime('%Y', f.cohort) AS INT)) * 12
         + (CAST(strftime('%m', a.month) AS INT) - CAST(strftime('%m', f.cohort) AS INT)) AS k
    FROM firsts f JOIN activity a USING (customer_unique_id)
)
SELECT strftime('%Y-%m', cohort)                                                          AS cohort,
       COUNT(DISTINCT CASE WHEN k = 0 THEN customer_unique_id END)                        AS size,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN k = 1 THEN customer_unique_id END)
             / COUNT(DISTINCT CASE WHEN k = 0 THEN customer_unique_id END), 2)            AS m1_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN k = 2 THEN customer_unique_id END)
             / COUNT(DISTINCT CASE WHEN k = 0 THEN customer_unique_id END), 2)            AS m2_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN k = 3 THEN customer_unique_id END)
             / COUNT(DISTINCT CASE WHEN k = 0 THEN customer_unique_id END), 2)            AS m3_pct,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN k = 6 THEN customer_unique_id END)
             / COUNT(DISTINCT CASE WHEN k = 0 THEN customer_unique_id END), 2)            AS m6_pct
FROM offsets
GROUP BY cohort
HAVING size >= 500 AND cohort <= '2018-02-01'
ORDER BY cohort;

-- name: delivery_vs_review
-- Average review score by delivery delay versus the estimated date.
WITH d AS (
    SELECT o.order_id,
           julianday(date(o.order_delivered_customer_date)) - julianday(date(o.order_estimated_delivery_date)) AS delay_days
    FROM orders o
    WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
),
r AS (SELECT order_id, AVG(review_score) AS score FROM order_reviews GROUP BY order_id)
SELECT CASE
           WHEN delay_days <= -7 THEN '1) 7+ days early'
           WHEN delay_days <= 0  THEN '2) 0-6 days early / on time'
           WHEN delay_days <= 3  THEN '3) 1-3 days late'
           WHEN delay_days <= 7  THEN '4) 4-7 days late'
           ELSE                       '5) 8+ days late'
       END                                            AS delivery,
       COUNT(*)                                       AS orders,
       ROUND(AVG(r.score), 2)                         AS avg_review,
       ROUND(100.0 * AVG(r.score <= 2), 1)            AS pct_1_or_2_stars
FROM d JOIN r USING (order_id)
GROUP BY delivery
ORDER BY delivery;

-- name: late_share
-- Share of delivered orders that arrived after the estimated date.
SELECT COUNT(*) AS delivered,
       ROUND(100.0 * AVG(date(order_delivered_customer_date) > date(order_estimated_delivery_date)), 2) AS late_pct
FROM orders
WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL;

-- name: top_categories
-- Top 10 categories by delivered revenue, with share of total.
WITH rev AS (
    SELECT COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
           SUM(i.price) AS revenue, COUNT(DISTINCT i.order_id) AS orders
    FROM order_items i
    JOIN orders o USING (order_id)
    JOIN products p USING (product_id)
    LEFT JOIN category_translation t USING (product_category_name)
    WHERE o.order_status = 'delivered'
    GROUP BY category
)
SELECT category, orders, ROUND(revenue, 0) AS revenue_brl,
       ROUND(100.0 * revenue / (SELECT SUM(revenue) FROM rev), 2) AS revenue_share_pct
FROM rev ORDER BY revenue DESC LIMIT 10;

-- name: payment_mix
-- Payment methods: share of payments and of value, and average instalments for cards.
SELECT payment_type,
       COUNT(*)                                                           AS payments,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM order_payments), 2) AS share_of_payments_pct,
       ROUND(100.0 * SUM(payment_value) / (SELECT SUM(payment_value) FROM order_payments), 2) AS share_of_value_pct,
       ROUND(AVG(payment_installments), 2)                                AS avg_installments
FROM order_payments
WHERE payment_type <> 'not_defined'
GROUP BY payment_type
ORDER BY payments DESC;
