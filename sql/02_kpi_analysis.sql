-- =====================================================================
-- 02_kpi_analysis.sql : KPIs and sales / customer trend analysis
-- Run in MySQL Workbench, or:  python -m src.load_mysql --run-queries
-- Each query starts with a "-- Qn." line; the Python runner prints them in order.
-- =====================================================================
USE ecommerce_analytics;

-- Q1. Headline KPIs
SELECT  ROUND(SUM(sales), 2)                                   AS revenue,
        ROUND(SUM(profit), 2)                                  AS profit,
        ROUND(SUM(profit) / SUM(sales) * 100, 2)               AS profit_margin_pct,
        COUNT(DISTINCT order_id)                               AS orders,
        COUNT(DISTINCT customer_id)                            AS customers,
        SUM(quantity)                                          AS units_sold,
        ROUND(SUM(sales) / COUNT(DISTINCT order_id), 2)        AS avg_order_value,
        ROUND(COUNT(DISTINCT CASE WHEN is_returned = 1 THEN order_id END)
              / COUNT(DISTINCT order_id) * 100, 2)             AS return_rate_pct
FROM vw_sales;

-- Q2. Year-over-year growth
WITH yearly AS (
    SELECT YEAR(order_date) AS yr, SUM(sales) AS revenue, SUM(profit) AS profit,
           COUNT(DISTINCT order_id) AS orders, COUNT(DISTINCT customer_id) AS customers
    FROM vw_sales
    GROUP BY YEAR(order_date)
)
SELECT  yr, ROUND(revenue, 0) AS revenue, ROUND(profit, 0) AS profit, orders, customers,
        ROUND((revenue / LAG(revenue) OVER (ORDER BY yr) - 1) * 100, 1) AS revenue_growth_pct,
        ROUND((profit  / LAG(profit)  OVER (ORDER BY yr) - 1) * 100, 1) AS profit_growth_pct
FROM yearly
ORDER BY yr;

-- Q3. Monthly trend with month-over-month growth and a 3-month moving average
WITH monthly AS (
    SELECT DATE_FORMAT(order_date, '%Y-%m') AS month, SUM(sales) AS revenue, SUM(profit) AS profit
    FROM vw_sales
    GROUP BY DATE_FORMAT(order_date, '%Y-%m')
)
SELECT  month, ROUND(revenue, 0) AS revenue, ROUND(profit, 0) AS profit,
        ROUND((revenue / LAG(revenue) OVER (ORDER BY month) - 1) * 100, 1)          AS mom_growth_pct,
        ROUND(AVG(revenue) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0) AS revenue_3m_avg
FROM monthly
ORDER BY month;

-- Q4. Seasonality: share of revenue by calendar month (all years)
SELECT  MONTH(order_date)                                           AS month_no,
        MONTHNAME(MIN(order_date))                                  AS month,
        ROUND(SUM(sales), 0)                                        AS revenue,
        ROUND(SUM(sales) / SUM(SUM(sales)) OVER () * 100, 1)        AS pct_of_revenue
FROM vw_sales
GROUP BY MONTH(order_date)
ORDER BY month_no;

-- Q5. Category and sub-category profitability
SELECT  category, sub_category,
        ROUND(SUM(sales), 0)                         AS revenue,
        ROUND(SUM(profit), 0)                        AS profit,
        ROUND(SUM(profit) / SUM(sales) * 100, 1)     AS margin_pct,
        ROUND(AVG(discount) * 100, 1)                AS avg_discount_pct
FROM vw_sales
GROUP BY category, sub_category
ORDER BY profit;

-- Q6. Discount bands: where do discounts stop being profitable?
SELECT  CASE WHEN discount = 0    THEN '1. No discount'
             WHEN discount <= 0.2 THEN '2. 1-20%'
             WHEN discount <= 0.4 THEN '3. 21-40%'
             ELSE                      '4. Over 40%' END        AS discount_band,
        COUNT(*)                                               AS order_lines,
        ROUND(SUM(sales), 0)                                   AS revenue,
        ROUND(SUM(profit), 0)                                  AS profit,
        ROUND(SUM(profit) / SUM(sales) * 100, 1)               AS margin_pct
FROM vw_sales
GROUP BY discount_band
ORDER BY discount_band;

-- Q7. Top 10 cities by revenue (city + state, because city names repeat across states)
SELECT  city_state,
        ROUND(SUM(sales), 0)                                   AS revenue,
        ROUND(SUM(profit), 0)                                  AS profit,
        COUNT(DISTINCT order_id)                               AS orders,
        COUNT(DISTINCT customer_id)                            AS customers,
        RANK() OVER (ORDER BY SUM(sales) DESC)                 AS revenue_rank
FROM vw_sales
GROUP BY city_state
ORDER BY revenue_rank
LIMIT 10;

-- Q8. Least profitable cities (revenue over $10K)
SELECT  city_state, ROUND(SUM(sales), 0) AS revenue, ROUND(SUM(profit), 0) AS profit,
        ROUND(AVG(discount) * 100, 1) AS avg_discount_pct
FROM vw_sales
GROUP BY city_state
HAVING SUM(sales) > 10000
ORDER BY profit
LIMIT 10;

-- Q9. Region performance with return rate and regional manager
SELECT  s.region, m.regional_manager,
        ROUND(SUM(s.sales), 0)                                                    AS revenue,
        ROUND(SUM(s.profit) / SUM(s.sales) * 100, 1)                              AS margin_pct,
        ROUND(COUNT(DISTINCT CASE WHEN s.is_returned = 1 THEN s.order_id END)
              / COUNT(DISTINCT s.order_id) * 100, 1)                              AS return_rate_pct
FROM vw_sales s
JOIN regional_managers m ON m.region = s.region
GROUP BY s.region, m.regional_manager
ORDER BY revenue DESC;

-- Q10. Top 3 products in each category (DENSE_RANK inside a partition)
WITH ranked AS (
    SELECT  category, product_name, SUM(sales) AS revenue,
            DENSE_RANK() OVER (PARTITION BY category ORDER BY SUM(sales) DESC) AS rnk
    FROM vw_sales
    GROUP BY category, product_name
)
SELECT category, rnk, product_name, ROUND(revenue, 0) AS revenue
FROM ranked
WHERE rnk <= 3
ORDER BY category, rnk;

-- Q11. Top 10 customers by revenue
SELECT  customer_id, customer_name, segment,
        COUNT(DISTINCT order_id)   AS orders,
        ROUND(SUM(sales), 0)       AS revenue,
        ROUND(SUM(profit), 0)      AS profit,
        MIN(order_date)            AS first_order,
        MAX(order_date)            AS last_order
FROM vw_sales
GROUP BY customer_id, customer_name, segment
ORDER BY revenue DESC
LIMIT 10;

-- Q12. Customer value tiers (NTILE quartiles by lifetime revenue)
WITH cust AS (
    SELECT  customer_id,
            SUM(sales)                                   AS revenue,
            COUNT(DISTINCT order_id)                     AS orders,
            DATEDIFF('2017-12-31', MAX(order_date))      AS days_since_last_order,
            NTILE(4) OVER (ORDER BY SUM(sales) DESC)     AS tier
    FROM vw_sales
    GROUP BY customer_id
)
SELECT  CASE tier WHEN 1 THEN '1. Top 25%' WHEN 2 THEN '2. Upper-mid'
                  WHEN 3 THEN '3. Lower-mid' ELSE '4. Bottom 25%' END        AS value_tier,
        COUNT(*)                                                            AS customers,
        ROUND(SUM(revenue), 0)                                              AS revenue,
        ROUND(SUM(revenue) / SUM(SUM(revenue)) OVER () * 100, 1)            AS pct_of_revenue,
        ROUND(AVG(orders), 1)                                               AS avg_orders,
        ROUND(AVG(days_since_last_order), 0)                                AS avg_days_since_last_order
FROM cust
GROUP BY tier
ORDER BY tier;

-- Q13. New customers acquired per year (first purchase year)
WITH first_order AS (
    SELECT customer_id, MIN(order_date) AS first_date
    FROM orders
    GROUP BY customer_id
)
SELECT YEAR(first_date) AS yr, COUNT(*) AS new_customers
FROM first_order
GROUP BY YEAR(first_date)
ORDER BY yr;

-- Q14. Segment performance
SELECT  segment,
        COUNT(DISTINCT customer_id)                                  AS customers,
        ROUND(SUM(sales), 0)                                         AS revenue,
        ROUND(SUM(sales) / COUNT(DISTINCT customer_id), 0)           AS revenue_per_customer,
        ROUND(SUM(profit) / SUM(sales) * 100, 1)                     AS margin_pct
FROM vw_sales
GROUP BY segment
ORDER BY revenue DESC;

-- Q15. Shipping: average days to ship and return rate by ship mode
SELECT  ship_mode,
        COUNT(*)                                                     AS orders,
        ROUND(AVG(days_to_ship), 1)                                  AS avg_days_to_ship,
        ROUND(AVG(is_returned) * 100, 1)                             AS return_rate_pct
FROM orders
GROUP BY ship_mode
ORDER BY avg_days_to_ship;
