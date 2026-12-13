USE cart2insights;

-- 1. Business overview (aggregations and subqueries)
SELECT
    ROUND(SUM(order_value), 2) AS total_revenue,
    COUNT(*) AS total_orders,
    COUNT(DISTINCT customer_unique_id) AS total_customers,
    ROUND(AVG(order_value), 2) AS avg_order_value,
    (SELECT COUNT(*) FROM sellers) AS total_sellers,
    (SELECT ROUND(AVG(review_score), 2) FROM order_reviews) AS avg_review_score
FROM order_features
WHERE order_status NOT IN ('canceled', 'unavailable');

-- 2. Monthly revenue and change from the previous month (CTE and window function)
WITH monthly AS (
    SELECT DATE_FORMAT(order_purchase_timestamp, '%Y-%m') AS month,
           SUM(order_value) AS revenue
    FROM order_features
    WHERE order_status NOT IN ('canceled', 'unavailable')
    GROUP BY month
)
SELECT month,
       revenue,
       revenue - LAG(revenue) OVER (ORDER BY month) AS change_from_previous
FROM monthly
ORDER BY month;

-- 3. Top 10 sellers by revenue (window function)
SELECT seller_id,
       seller_revenue,
       seller_order_count,
       RANK() OVER (ORDER BY seller_revenue DESC) AS revenue_rank
FROM seller_features
ORDER BY revenue_rank
LIMIT 10;

-- 4. Seller ratings, only sellers with 50 or more reviewed orders (joins and HAVING)
WITH seller_orders AS (
    SELECT DISTINCT seller_id, order_id
    FROM order_items
)
SELECT s.seller_id,
       COUNT(*) AS reviewed_orders,
       ROUND(AVG(r.review_score), 2) AS avg_score
FROM seller_orders s
JOIN order_reviews r ON s.order_id = r.order_id
GROUP BY s.seller_id
HAVING COUNT(*) >= 50
ORDER BY avg_score DESC
LIMIT 10;

-- 5. Delivery performance by customer state (joins)
SELECT c.customer_state,
       COUNT(*) AS delivered_orders,
       ROUND(AVG(f.delivery_days), 1) AS avg_delivery_days,
       ROUND(AVG(f.is_delayed) * 100, 2) AS delayed_percent
FROM order_features f
JOIN orders o ON f.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
WHERE f.is_delayed IS NOT NULL
GROUP BY c.customer_state
ORDER BY delayed_percent DESC;

-- 6. Repeat and one-time customers
SELECT CASE WHEN is_repeat = 1 THEN 'Repeat' ELSE 'One-time' END AS customer_type,
       COUNT(*) AS customers,
       ROUND(SUM(total_spending), 2) AS total_spending
FROM customer_features
GROUP BY customer_type;

-- 7. Customers who spend more than the average (subquery)
SELECT customer_unique_id, order_count, total_spending
FROM customer_features
WHERE total_spending > (SELECT AVG(total_spending) FROM customer_features)
ORDER BY total_spending DESC
LIMIT 10;

-- 8. Best-selling product in each category (CTE and window function)
WITH product_sales AS (
    SELECT p.product_category_name_english AS category,
           p.product_id,
           COUNT(*) AS units_sold
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    JOIN orders o ON oi.order_id = o.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY p.product_category_name_english, p.product_id
),
ranked AS (
    SELECT category, product_id, units_sold,
           ROW_NUMBER() OVER (PARTITION BY category ORDER BY units_sold DESC) AS position
    FROM product_sales
)
SELECT category, product_id, units_sold
FROM ranked
WHERE position = 1
ORDER BY units_sold DESC;
