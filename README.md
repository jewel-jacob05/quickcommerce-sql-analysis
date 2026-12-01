<h1 align="center">Quick-Commerce Growth and Operations SQL Analysis</h1>

<p align="center"><img width="497" height="282" alt="quick commerce" src="https://github.com/user-attachments/assets/71db0065-4cb1-431c-893b-daaa2bd82924" />


**Tools used:** SQL (DuckDB), Python, Jupyter Notebook

**Data:** Synthetic dataset, 7 tables.

**Business problem:** Where does a 10-minute delivery app lose customers?

## Questions I wanted to answer
**1. How are orders, GMV and average order value trending by month?**

**Tables used:** `orders`

> **Terms used**
> - **GMV (Gross Merchandise Value):** the total value of goods sold in a period, before refunds, costs or profit. If a store sells ₹5 lakh worth of goods in January, its January GMV is ₹5 lakh.
> - **AOV (Average Order Value):** the average amount a customer spends per order.
```sql
SELECT STRFTIME('%m', order_time) AS month,
       COUNT(*) AS orders,
       SUM(order_total) AS GMV,
       ROUND(AVG(order_total), 1) AS AOV
FROM orders
WHERE order_status = 'delivered'
GROUP BY STRFTIME('%m', order_time)
ORDER BY month;
```
**Result:**

<img width="200" height="278" alt="q1_result" src="https://github.com/user-attachments/assets/6790ec9b-c631-4810-b2b4-867744933a0b" />

**Insight:** Monthly orders rose from 970 in January to 4,704 in September, with average order value flat at about ₹404 to ₹420. September GMV is about ₹19.6 lakh. Growth comes from order volume, not bigger baskets, because average order value barely moves. Growth levers are therefore acquisition and repeat orders.

**2. What share of revenue, and of baskets, does each category account for?**

**Tables used:** `order_items`,`products`,`orders`
```sql
WITH item_lines AS(
                    SELECT oi.order_id,p.category,oi.quantity*oi.unit_price AS line_items
                    FROM order_items oi
                    JOIN products p ON oi.product_id=p.product_id
                    JOIN orders o ON oi.order_id=o.order_id
                    WHERE o.order_status='delivered'
                    )
SELECT category,
       SUM(line_items) AS revenue,
       ROUND(100*SUM(line_items)/(SELECT SUM(line_items) FROM item_lines),1) AS pct_of_revenue,
       COUNT(DISTINCT order_id) AS orders_containing,
       ROUND(100*COUNT(DISTINCT order_id)/(SELECT COUNT(DISTINCT order_id) FROM item_lines),1) AS pct_of_orders
FROM item_lines
GROUP BY category
ORDER BY revenue DESC;
```
> **Query note: why don't the order percentages add up to 100%? One order can contain items from several categories, so it counts toward each of them. An order with milk and bananas counts for both Dairy and Eggs and Fruits and Vegetables. Each percentage means "share of all orders that include this category", so the column totals about 244%, or roughly 2.4 categories per basket. Revenue shares do add up to 100%, because each rupee belongs to only one category.

**Result:**

<img width="476" height="246" alt="q2_a_result" src="https://github.com/user-attachments/assets/d3a5569c-1982-4c4e-850a-310c81d9b436" />

**Insight:** Revenue and basket presence tell two different stories. Staples and Fruits and Vegetables each bring in about a fifth of revenue (21.5% and 20.9%), but Fruits and Vegetables appear in 54.1% of orders while Staples appear in only 26.2%. Fruits and Vegetables (54.1%), Dairy and Eggs (46.1%) and Snacks (36.9%) are the traffic builders: they are in the most baskets but bring in less money each time (Snacks are in 36.9% of orders but only 8.0% of revenue). Staples and Personal Care are the value drivers: each order containing them spends far more on that category. Together, Staples and Fruits and Vegetables make up 42.4% of revenue. The business should therefore use the everyday categories to bring customers back and test adding Staples and Personal Care as add-ons in those baskets, since the data cannot yet say whether shoppers would accept them.

**3. Which 10 products earn the most revenue?**

**Tables used:** `order_items`,`products`,`orders`

> **Terms used**
> - **SKU (Stock Keeping Unit):** It is a unique alphanumeric code that retailers assign to individual products to track inventory and manage sales. Unlike a universal barcode, an SKU is internal, meaning each business creates its own custom coding system.
```sql
SELECT p.product_name,
       p.category,
       SUM(oi.quantity) AS units_sold,
       SUM(quantity*unit_price) AS revenue
FROM order_items oi
JOIN products p ON oi.product_id=p.product_id
JOIN orders o ON oi.order_id=o.order_id
WHERE o.order_status='delivered'
GROUP BY p.product_name,p.category
ORDER BY revenue DESC
LIMIT 10;
```

**Result:**

<img width="343" height="312" alt="q2_result" src="https://github.com/user-attachments/assets/03e3b00d-3680-458b-aec4-d42a7817895f" />

**Insight:** The top 10 products are all Staples (6) and Personal Care (4) items, together bringing in about ₹24.7 lakh, led by Staples SKU 09 at about ₹2.9 lakh. Units sold are similar across them (750 to 1,035), so the ranking is driven by price, not volume. Revenue is therefore concentrated in higher-priced categories, while the most frequently bought categories (Fruits and Vegetables, Dairy and Eggs) bring shoppers in but don't appear in the top 10. Keeping these top-revenue SKUs in stock at every dark store protects the biggest revenue lines.

**4. Which dark stores deliver late most often?**

**Tables used:** `orders`,`dark_stores`
```sql
SELECT s.store_id,
       s.store_name,
       COUNT(*) AS delivered_orders,
       COUNT(*) FILTER(WHERE o.actual_minutes>o.promised_minutes) AS late_orders,
       ROUND(100*COUNT(*) FILTER(WHERE o.actual_minutes>o.promised_minutes)/COUNT(*),1) AS late_pct_orders,
       ROUND(AVG(o.actual_minutes-o.promised_minutes),1) AS avg_minutes_vs_promised
FROM orders o
JOIN dark_stores s ON s.store_id=o.store_id
WHERE o.order_status='delivered'
GROUP BY s.store_id,s.store_name
HAVING COUNT(*)>=100 
ORDER BY late_pct_orders DESC;
```
> **Query note: why `HAVING COUNT(*) >= 100`?** A percentage on a tiny base is unreliable. A store with 5 orders and 2 late shows a 40% late rate, which would outrank a busy store at 25%, but that 40% is noise, not a real problem. Requiring at least 100 orders means each late rate rests on enough data to be worth ranking.

**Result:**

<img width="620" height="363" alt="q4_result" src="https://github.com/user-attachments/assets/20ab6ed1-6855-4c9a-b359-a6006a069081" />

**Insight:** Late delivery is a one-store problem, not a network-wide one. Thane DS is late on 45.5% of its 2,205 orders (1,004 late deliveries), more than three times the rate of every other store (12.0% to 13.8%). It is also the only store that is late on average (+2.7 minutes against the promise, versus about -1.4 minutes elsewhere), so it is not just a few bad days. Because the other stores all perform similarly, the cause is most likely local to Thane (rider supply, pick-and-pack time or its delivery area), not a flaw in the 10-minute promise itself. The team should investigate Thane first, rather than change delivery promises across all stores.

**5. What share of signups never place an order, by channel?**

**Tables used:** `users`,`orders`
```sql
SELECT u.acquisition_channel,
       COUNT(*) AS signups,
       COUNT(*) FILTER(WHERE o.user_id IS NULL) AS never_ordered,
       ROUND(100*COUNT(*) FILTER(WHERE o.user_id IS NULL)/COUNT(*),1) AS pct_never_ordered
FROM users u
LEFT JOIN (SELECT DISTINCT user_id FROM orders) o
ON u.user_id=o.user_id
GROUP BY u.acquisition_channel
ORDER BY pct_never_ordered DESC;
```

**Result:**

<img width="392" height="139" alt="q3_result" src="https://github.com/user-attachments/assets/14b4d06c-dc8f-429a-b1c7-fdd00adf2b10" />

**Insight:** About 3 in 10 signups (3,770 of 12,000, or 31.4%) never place an order. Paid social is the weakest channel: 35.8% of its signups (1,084 of 3,028) never order, 5 to 8 points worse than organic (30.7%), search ads (29.9%) and referral (28.0%). Paid social is also a quarter of all signups, so it is where the most acquisition spend is being lost.

**6. Where does each acquisition channel lose users?**

**Tables used:** `events`,`users`
```sql
WITH session_steps AS (
  SELECT session_id, user_id,
         MAX(CASE WHEN event_name = 'add_to_cart' THEN 1 ELSE 0 END) AS carted,
         MAX(CASE WHEN event_name = 'checkout_started' THEN 1 ELSE 0 END) AS checkout,
         MAX(CASE WHEN event_name = 'payment_success' THEN 1 ELSE 0 END) AS paid
  FROM events
  GROUP BY session_id, user_id
)
SELECT u.acquisition_channel,
       COUNT(*) AS sessions,
       SUM(ss.carted) AS carts,
       ROUND(100.0 * SUM(ss.checkout) / SUM(ss.carted), 1) AS cart_to_checkout_pct,
       ROUND(100.0 * SUM(ss.paid) / SUM(ss.checkout), 1) AS checkout_to_paid_pct,
       ROUND(100.0 * SUM(ss.paid) / COUNT(*), 1) AS session_to_paid_pct
FROM session_steps ss
JOIN users u ON u.user_id = ss.user_id
GROUP BY u.acquisition_channel
ORDER BY checkout_to_paid_pct;
```

**Result:**

<img width="617" height="141" alt="q7_result" src="https://github.com/user-attachments/assets/621660f1-23e2-427b-898c-fb2f5ff529f7" />

**Insight:** All four channels convert alike from cart to checkout (61.4% to 62.8%), but paid social loses users at payment: only 67.4% of its checkouts succeed, against 80.8% to 86.0% for the other channels. As a result, paid social has the weakest session-to-order rate (20.6% vs 24.3% to 26.0%) despite being about a quarter of all sessions. Its users show no less intent, so this points to a payment-step problem for that audience. The team should investigate payment failures for paid-social users before spending more on the channel.

**7. Of all app sessions, how many reach each step of the purchase funnel?**

**Tables used:** `events`
```sql
WITH session_steps AS (
  SELECT session_id,
         MAX(CASE WHEN event_name = 'app_open' THEN 1 ELSE 0 END) AS opened,
         MAX(CASE WHEN event_name = 'product_view' THEN 1 ELSE 0 END) AS viewed,
         MAX(CASE WHEN event_name = 'add_to_cart' THEN 1 ELSE 0 END) AS carted,
         MAX(CASE WHEN event_name = 'checkout_started' THEN 1 ELSE 0 END) AS checkout,
         MAX(CASE WHEN event_name = 'payment_success' THEN 1 ELSE 0 END) AS paid
  FROM events
  GROUP BY session_id
),
steps AS (
  SELECT 1 AS step_no, 'app_open' AS step, SUM(opened) AS sessions FROM session_steps
  UNION ALL
  SELECT 2, 'product_view', SUM(viewed) FROM session_steps
  UNION ALL
  SELECT 3, 'add_to_cart', SUM(carted) FROM session_steps
  UNION ALL
  SELECT 4, 'checkout_started', SUM(checkout) FROM session_steps
  UNION ALL
  SELECT 5, 'payment_success', SUM(paid) FROM session_steps
)
SELECT step_no,
       step,
       sessions,
       ROUND(100.0 * sessions / LAG(sessions) OVER (ORDER BY step_no), 1) AS pct_of_previous_step,
       ROUND(100.0 * sessions / FIRST_VALUE(sessions) OVER (ORDER BY step_no), 1) AS pct_of_app_opens
FROM steps
ORDER BY step_no;
```

**Result:**

<img width="461" height="167" alt="q6_result" src="https://github.com/user-attachments/assets/bd7b770e-de28-48d8-b6f3-c07d800c9c3b" />

**Insight:** Only 24.1% of app sessions end in an order (31,323 of 130,079). The biggest leak is between viewing a product and adding it to the cart: just 54.1% of sessions that view a product go on to add one, so about 53,700 sessions are lost at that step, more than at any other. The next weakest step is cart to checkout (62.0%), which loses a further 24,100 sessions. Opening the app to viewing a product is healthy at 90.1%, and payment is the strongest later step at 79.7%, so interest in the app is not the problem. The problem is turning browsing into a basket. As an illustration, lifting view-to-cart by 5 points (from 54.1% to 59.1%) would add roughly 2,900 orders (about 9% more than now), assuming the later steps convert as they do today. The team should start with product discovery and the add-to-cart experience, then look at what happens between cart and checkout.

**8. What is the weekly retention by first-order cohort**

**Tables used:** `orders`

```sql
WITH first_order AS(
                    SELECT user_id,MIN(order_time) AS first_order_time
                    FROM orders
                    GROUP BY user_id
                    ),
cohort AS(
          SELECT user_id,date_trunc('week',first_order_time) AS cohort_week --returns the Monday date of it's week 
          FROM first_order
          ),
activity AS(
            SELECT DISTINCT user_id,date_trunc('week',order_time) AS active_week
            FROM orders
            ),
joined AS(
          SELECT c.cohort_week,c.user_id,
          date_diff('week',c.cohort_week,a.active_week) AS weeks_since_first_order
          FROM cohort c
          JOIN activity a ON a.user_id=c.user_id AND a.active_week>=c.cohort_week --just a safety check to avoid negatives
          )
SELECT cohort_week,
       COUNT(DISTINCT CASE WHEN weeks_since_first_order=0 THEN user_id END) AS cohort_users,
       ROUND(100*COUNT(DISTINCT CASE WHEN weeks_since_first_order=1 THEN user_id END)
            /COUNT(DISTINCT CASE WHEN weeks_since_first_order=0 THEN user_id END),1) AS week_1_pct,
       ROUND(100*COUNT(DISTINCT CASE WHEN weeks_since_first_order=2 THEN user_id END)
            /COUNT(DISTINCT CASE WHEN weeks_since_first_order=0 THEN user_id END),1) AS week_2_pct,
       ROUND(100*COUNT(DISTINCT CASE WHEN weeks_since_first_order=4 THEN user_id END)
            /COUNT(DISTINCT CASE WHEN weeks_since_first_order=0 THEN user_id END),1) AS week_4_pct,
       ROUND(100*COUNT(DISTINCT CASE WHEN weeks_since_first_order=8 THEN user_id END)
            /COUNT(DISTINCT CASE WHEN weeks_since_first_order=0 THEN user_id END),1) AS week_8_pct
FROM joined
GROUP BY cohort_week
ORDER BY cohort_week;
```
> **Query note: date_trunc('week', ...) rounds each date to its Monday, which defines the cohort. The query returns one row per weekly cohort (about 40 rows), so the notebook display is limited to 10 rows with %config SqlMagic.displaylimit = 10; the query itself still calculates all cohorts. Recent cohorts haven't had enough time to reach weeks 4 and 8 yet, so their later columns show 0.0 because there is no data, not because customers left.

**Result:**

<img width="514" height="308" alt="q8_result" src="https://github.com/user-attachments/assets/0ac04427-f672-47f7-94c1-d6a50e031253" />

**Insight:** Most new customers don't come back quickly. Only about 22% order again in the week after their first order, falling to 18% by week 4 and 14% by week 8, so roughly 1 in 7 first-time customers is still ordering two months later. The biggest loss happens right after the first order. Cohorts of about 200 users vary between 18% and 28% in week 1, but that looks like random variation, not a trend. Since growth here comes from new customers (Insight from Q1), improving early repeat orders is the biggest opportunity.
