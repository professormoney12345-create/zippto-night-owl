-- Zippto Night Owl — 12 Business Questions (DuckDB SQL)
--
-- Definitions (from data/raw/questions.md):
--   Night        = orders placed 00:00 to 04:00 IST (hour_ist < 4). Everything else is day.
--   Since launch = orders placed on or after 2026-09-28 00:00 IST (weeks 9-16; ends 2026-11-22).
--   Cleaned data = data/clean/orders_clean.parquet (delivered orders only, IST timestamps,
--                  deduplicated, test orders removed, refunds linked via order_id).
--   Raw data     = data/raw/orders.csv (used directly for Q10 and Q11).
--
-- Cost & margin assumptions:
--   Net revenue        = 0.22 * (gmv - discount) + delivery_fee
--   Refund margin loss = 0.22 * refund_amount  [USER ASSUMPTION]
--   Rider cost         = cost_rider_by_hour.csv joined on IST order hour
--   Packaging cost     = Rs. 7.00 per order
--   Night store cost   = Rs. 2,300.00 per night-enabled store per night since launch
--                        (includes store-nights with zero orders)

-- === Q01: Delivered orders after cleaning (all 16 weeks) ===
SELECT
    COUNT(*) AS delivered_orders
FROM read_parquet('data/clean/orders_clean.parquet');

-- === Q02: Net GMV (GMV minus refunds) by city since launch, ranked ===
SELECT
    ROW_NUMBER() OVER (ORDER BY SUM(gmv - refund_amount) DESC) AS rank,
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gmv_inr,
    ROUND(SUM(refund_amount), 2) AS refunds_inr,
    ROUND(SUM(gmv - refund_amount), 2) AS net_gmv_inr
FROM read_parquet('data/clean/orders_clean.parquet')
WHERE since_launch = TRUE
GROUP BY city
ORDER BY rank;

-- === Q03: Share of orders since launch that are night orders (%) ===
SELECT
    COUNT(*) AS total_orders_since_launch,
    COUNT(*) FILTER (WHERE is_night) AS night_orders,
    COUNT(*) FILTER (WHERE NOT is_night) AS day_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_night) / COUNT(*), 2) AS night_share_pct
FROM read_parquet('data/clean/orders_clean.parquet')
WHERE since_launch = TRUE;

-- === Q04: Average order value (GMV) of night and day orders since launch ===
SELECT
    day_part,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS total_gmv_inr,
    ROUND(AVG(gmv), 2) AS aov_gmv_inr
FROM read_parquet('data/clean/orders_clean.parquet')
WHERE since_launch = TRUE
GROUP BY day_part
ORDER BY day_part DESC;

-- === Q05: On-time % (delivered within promised minutes) for night and day since launch ===
SELECT
    day_part,
    COUNT(*) AS orders,
    COUNT(*) FILTER (WHERE delivered_minutes <= promised_minutes) AS on_time_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE delivered_minutes <= promised_minutes) / COUNT(*), 2) AS on_time_pct
FROM read_parquet('data/clean/orders_clean.parquet')
WHERE since_launch = TRUE
GROUP BY day_part
ORDER BY day_part DESC;

-- === Q06: Contribution margin per order for night and day since launch ===
WITH launch_nights AS (
    SELECT d::DATE AS night_date
    FROM generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS t(d)
),
night_store_nights AS (
    SELECT
        COUNT(DISTINCT s.store_id) AS night_stores,
        COUNT(DISTINCT n.night_date) AS total_nights,
        COUNT(*) AS store_nights,
        COUNT(*) * 2300.0 AS total_night_store_cost_inr
    FROM read_csv_auto('data/raw/stores.csv') s
    CROSS JOIN launch_nights n
    WHERE s.night_enabled = TRUE
),
order_costs AS (
    SELECT
        o.day_part,
        COUNT(*) AS orders,
        SUM(0.22 * (o.gmv - o.discount) + o.delivery_fee) AS net_revenue_inr,
        SUM(0.22 * o.refund_amount) AS refund_margin_loss_inr,
        SUM(r.rider_cost_per_order) AS rider_cost_inr,
        SUM(7.0) AS packaging_cost_inr
    FROM read_parquet('data/clean/orders_clean.parquet') o
    JOIN read_csv_auto('data/raw/cost_rider_by_hour.csv') r
      ON o.hour_ist = r.hour
    WHERE o.since_launch = TRUE
    GROUP BY o.day_part
)
SELECT
    oc.day_part,
    oc.orders,
    ROUND(oc.net_revenue_inr, 2) AS net_revenue_inr,
    ROUND(oc.refund_margin_loss_inr, 2) AS refund_margin_loss_inr,
    ROUND(oc.rider_cost_inr, 2) AS rider_cost_inr,
    ROUND(oc.packaging_cost_inr, 2) AS packaging_cost_inr,
    CASE
        WHEN oc.day_part = 'night' THEN nsn.total_night_store_cost_inr
        ELSE 0.0
    END AS store_cost_inr,
    CASE
        WHEN oc.day_part = 'night' THEN nsn.night_stores
        ELSE 0
    END AS night_stores_counted,
    CASE
        WHEN oc.day_part = 'night' THEN nsn.total_nights
        ELSE 0
    END AS nights_counted,
    CASE
        WHEN oc.day_part = 'night' THEN nsn.store_nights
        ELSE 0
    END AS store_nights_counted,
    ROUND(
        oc.net_revenue_inr
        - oc.refund_margin_loss_inr
        - oc.rider_cost_inr
        - oc.packaging_cost_inr
        - CASE WHEN oc.day_part = 'night' THEN nsn.total_night_store_cost_inr ELSE 0.0 END,
        2
    ) AS total_cm_inr,
    ROUND(
        (
            oc.net_revenue_inr
            - oc.refund_margin_loss_inr
            - oc.rider_cost_inr
            - oc.packaging_cost_inr
            - CASE WHEN oc.day_part = 'night' THEN nsn.total_night_store_cost_inr ELSE 0.0 END
        ) / oc.orders,
        2
    ) AS cm_per_order_inr
FROM order_costs oc
CROSS JOIN night_store_nights nsn
ORDER BY oc.day_part DESC;

-- === Q07: City with the most negative contribution margin per night order ===
WITH launch_nights AS (
    SELECT d::DATE AS night_date
    FROM generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS t(d)
),
city_store_costs AS (
    SELECT
        s.city,
        COUNT(DISTINCT s.store_id) AS night_stores,
        COUNT(DISTINCT n.night_date) AS total_nights,
        COUNT(*) AS store_nights,
        COUNT(*) * 2300.0 AS store_cost_inr
    FROM read_csv_auto('data/raw/stores.csv') s
    CROSS JOIN launch_nights n
    WHERE s.night_enabled = TRUE
    GROUP BY s.city
),
city_order_costs AS (
    SELECT
        o.city,
        COUNT(*) AS night_orders,
        SUM(0.22 * (o.gmv - o.discount) + o.delivery_fee) AS net_revenue_inr,
        SUM(0.22 * o.refund_amount) AS refund_margin_loss_inr,
        SUM(r.rider_cost_per_order) AS rider_cost_inr,
        SUM(7.0) AS packaging_cost_inr
    FROM read_parquet('data/clean/orders_clean.parquet') o
    JOIN read_csv_auto('data/raw/cost_rider_by_hour.csv') r
      ON o.hour_ist = r.hour
    WHERE o.since_launch = TRUE AND o.is_night = TRUE
    GROUP BY o.city
)
SELECT
    coc.city,
    coc.night_orders,
    csc.night_stores,
    csc.total_nights,
    csc.store_nights,
    ROUND(coc.net_revenue_inr, 2) AS net_revenue_inr,
    ROUND(coc.refund_margin_loss_inr, 2) AS refund_margin_loss_inr,
    ROUND(coc.rider_cost_inr, 2) AS rider_cost_inr,
    ROUND(coc.packaging_cost_inr, 2) AS packaging_cost_inr,
    ROUND(csc.store_cost_inr, 2) AS store_cost_inr,
    ROUND(
        coc.net_revenue_inr
        - coc.refund_margin_loss_inr
        - coc.rider_cost_inr
        - coc.packaging_cost_inr
        - csc.store_cost_inr,
        2
    ) AS total_night_cm_inr,
    ROUND(
        (
            coc.net_revenue_inr
            - coc.refund_margin_loss_inr
            - coc.rider_cost_inr
            - coc.packaging_cost_inr
            - csc.store_cost_inr
        ) / coc.night_orders,
        2
    ) AS night_cm_per_order_inr
FROM city_order_costs coc
JOIN city_store_costs csc
  ON coc.city = csc.city
ORDER BY night_cm_per_order_inr ASC;

-- === Q08: Night repeat rate (% of night customers with 2+ night orders since launch) ===
WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM read_parquet('data/clean/orders_clean.parquet')
    WHERE since_launch = TRUE AND is_night = TRUE
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_night_customers,
    ROUND(100.0 * COUNT(*) FILTER (WHERE night_orders >= 2) / COUNT(*), 2) AS night_repeat_rate_pct
FROM customer_night_orders;

-- === Q09: Refund rate (refunded GMV as % of GMV) for night and day since launch ===
SELECT
    day_part,
    COUNT(*) AS orders,
    COUNT(*) FILTER (WHERE is_refunded) AS refunded_orders,
    ROUND(SUM(gmv), 2) AS gmv_inr,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv_inr,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
FROM read_parquet('data/clean/orders_clean.parquet')
WHERE since_launch = TRUE
GROUP BY day_part
ORDER BY day_part DESC;

-- === Q10: Duplicate order rows removed (computed directly from raw orders.csv) ===
SELECT
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT (order_id, status)) AS unique_order_status_pairs,
    COUNT(*) - COUNT(DISTINCT (order_id, status)) AS duplicate_rows_removed
FROM read_csv(
    'data/raw/orders.csv',
    header = TRUE,
    types = {'order_id': 'VARCHAR', 'status': 'VARCHAR'}
);

-- === Q11: Raw rows with timestamps stamped in UTC (ending in 'Z') ===
SELECT
    COUNT(*) AS raw_rows,
    COUNT(*) FILTER (WHERE RIGHT(created_at, 1) = 'Z') AS raw_utc_rows,
    ROUND(100.0 * COUNT(*) FILTER (WHERE RIGHT(created_at, 1) = 'Z') / COUNT(*), 2) AS raw_utc_share_pct
FROM read_csv(
    'data/raw/orders.csv',
    header = TRUE,
    types = {'created_at': 'VARCHAR'}
);

-- === Q12: Experiment night orders per assigned user and % lift since launch ===
WITH user_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM read_parquet('data/clean/orders_clean.parquet')
    WHERE since_launch = TRUE AND is_night = TRUE
    GROUP BY customer_id
),
group_stats AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS assigned_users,
        COALESCE(SUM(u.night_orders), 0)::BIGINT AS night_orders,
        COALESCE(SUM(u.night_orders), 0)::DOUBLE / COUNT(*) AS night_orders_per_user
    FROM read_csv_auto('data/raw/experiment_assignment.csv') e
    LEFT JOIN user_night_orders u
      ON e.customer_id = u.customer_id
    GROUP BY e.experiment_group
),
pivoted AS (
    SELECT
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN assigned_users END) AS fd_users,
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders END) AS fd_orders,
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_user END) AS fd_rate,
        MAX(CASE WHEN experiment_group = 'control' THEN assigned_users END) AS ctrl_users,
        MAX(CASE WHEN experiment_group = 'control' THEN night_orders END) AS ctrl_orders,
        MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END) AS ctrl_rate
    FROM group_stats
)
SELECT
    fd_users AS free_delivery_users,
    fd_orders AS free_delivery_night_orders,
    ROUND(fd_rate, 6) AS free_delivery_orders_per_user,
    ctrl_users AS control_users,
    ctrl_orders AS control_night_orders,
    ROUND(ctrl_rate, 6) AS control_orders_per_user,
    ROUND(fd_rate - ctrl_rate, 6) AS absolute_lift_orders_per_user,
    ROUND(100.0 * (fd_rate - ctrl_rate) / ctrl_rate, 2) AS lift_pct
FROM pivoted;
