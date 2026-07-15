-- =====================================================================
-- RCA: False Pickup / False Delivery Status Integrity
-- SQL queries (SQLite dialect)
-- =====================================================================

-- -----------------------------------------------------------------
-- 1. STATUS-INTEGRITY FUNNEL
-- Order Placed -> Marked Picked Up -> Actually Picked Up ->
-- Marked Delivered -> Customer Actually Received
-- -----------------------------------------------------------------
SELECT
    COUNT(*) AS orders_placed,
    SUM(marked_picked_up) AS marked_picked_up,
    SUM(actual_food_picked_up) AS actually_picked_up,
    SUM(marked_delivered) AS marked_delivered,
    SUM(customer_received_order) AS actually_received,
    ROUND(100.0 * SUM(actual_food_picked_up) / SUM(marked_picked_up), 2) AS pct_pickup_marks_that_are_true,
    ROUND(100.0 * SUM(customer_received_order) / SUM(marked_delivered), 2) AS pct_delivered_marks_that_are_true
FROM orders;

-- -----------------------------------------------------------------
-- 2. THE CORE BUG: does the app allow "delivered" even without receipt?
-- -----------------------------------------------------------------
SELECT
    customer_received_order,
    COUNT(*) AS orders,
    SUM(marked_delivered) AS marked_delivered_count,
    ROUND(100.0 * SUM(marked_delivered) / COUNT(*), 1) AS pct_marked_delivered
FROM orders
GROUP BY customer_received_order;

-- -----------------------------------------------------------------
-- 3. FALSE-PICKUP RATE BY ADDRESS COMPLEXITY
-- Tests the "prime road / hard-to-locate restaurant" hypothesis
-- -----------------------------------------------------------------
SELECT
    high_complexity_address,
    COUNT(*) AS orders,
    SUM(CASE WHEN NOT actual_food_picked_up THEN 1 ELSE 0 END) AS false_pickups,
    ROUND(100.0 * SUM(CASE WHEN NOT actual_food_picked_up THEN 1 ELSE 0 END) / COUNT(*), 2) AS false_pickup_rate_pct
FROM orders
GROUP BY high_complexity_address;

-- -----------------------------------------------------------------
-- 4. DOES THE EXISTING SAFEGUARD (OTP/PHOTO) ACTUALLY WORK?
-- Natural experiment: required vs not required, among orders where food
-- WAS actually picked up (isolates delivery-execution failure only)
-- -----------------------------------------------------------------
SELECT
    otp_or_photo_required,
    COUNT(*) AS orders_with_food_picked_up,
    SUM(CASE WHEN NOT customer_received_order THEN 1 ELSE 0 END) AS non_receipt_cases,
    ROUND(100.0 * SUM(CASE WHEN NOT customer_received_order THEN 1 ELSE 0 END) / COUNT(*), 2) AS non_receipt_rate_pct
FROM orders
WHERE actual_food_picked_up = 1
GROUP BY otp_or_photo_required;

-- -----------------------------------------------------------------
-- 5. COMPLAINT MIX
-- -----------------------------------------------------------------
SELECT
    complaint_type,
    COUNT(*) AS orders,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM orders), 2) AS pct_of_all_orders
FROM orders
GROUP BY complaint_type
ORDER BY orders DESC;

-- -----------------------------------------------------------------
-- 6. SUPPORT EXPERIENCE BY COMPLAINT TYPE
-- (first response time, agent transfers, resolution time, CSAT)
-- -----------------------------------------------------------------
SELECT
    complaint_type,
    COUNT(*) AS cases,
    ROUND(AVG(first_response_min), 1) AS avg_first_response_min,
    ROUND(AVG(agent_transfers), 2) AS avg_agent_transfers,
    ROUND(AVG(refund_resolution_hours), 1) AS avg_refund_resolution_hours,
    ROUND(AVG(csat_score), 2) AS avg_csat
FROM orders
WHERE complaint_filed = 1
GROUP BY complaint_type;

-- -----------------------------------------------------------------
-- 7. RETENTION IMPACT
-- -----------------------------------------------------------------
SELECT
    complaint_type,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(repeat_order_30d) / COUNT(*), 1) AS repeat_rate_pct
FROM orders
GROUP BY complaint_type
ORDER BY repeat_rate_pct ASC;

-- -----------------------------------------------------------------
-- 8. AGENT TRANSFERS VS RESOLUTION TIME (does routing overhead cost time?)
-- -----------------------------------------------------------------
SELECT
    agent_transfers,
    COUNT(*) AS cases,
    ROUND(AVG(refund_resolution_hours), 1) AS avg_resolution_hours,
    ROUND(AVG(csat_score), 2) AS avg_csat
FROM orders
WHERE complaint_filed = 1
GROUP BY agent_transfers
ORDER BY agent_transfers;

-- -----------------------------------------------------------------
-- 9. CITY-LEVEL FALSE-PICKUP CONCENTRATION
-- -----------------------------------------------------------------
SELECT
    city,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(CASE WHEN NOT actual_food_picked_up THEN 1 ELSE 0 END) / COUNT(*), 2) AS false_pickup_rate_pct
FROM orders
GROUP BY city
ORDER BY false_pickup_rate_pct DESC;
