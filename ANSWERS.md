# Answers to the 12 Business Questions (Step 2)

All answers below come directly from running [queries.sql](queries.sql) with DuckDB via [run_queries.py](run_queries.py). Structured outputs are saved in [answers.json](data/clean/answers.json).

## Definitions & Assumptions (in simple English)

- **Night:** orders placed between **00:00 and 04:00 IST** (`hour_ist < 4`). Every other order is **day** (in this dataset, day orders happen between 06:00 and 23:59 IST; no orders occur from 04:00 to 05:59).
- **Since launch:** orders placed on or after **28 September 2026, 00:00 IST** through **22 November 2026, 23:59 IST** (Weeks 9–16 = **56 nights**).
- **Cleaned data (`Q01`–`Q09`, `Q12`):** [orders_clean.parquet](data/clean/orders_clean.parquet) (delivered orders only, IST timestamps, deduplicated, test orders removed, refunds linked by `order_id`).
- **Raw data (`Q10`, `Q11`):** [orders.csv](data/raw/orders.csv) queried directly.
- **Net revenue per order:**
  `Net revenue = 22% × (GMV − discount) + delivery fee`
  *Plain English:* Zippto keeps 22% of what the customer paid for the groceries (after promo discounts), plus the full delivery fee.
- **Contribution margin (CM) per order:**
  `CM = Net revenue − 22% × refund_amount − rider cost − packaging cost − night store cost`
  - **User assumption (explicitly stated):** We also subtract **22% of the refunded amount** (`0.22 × refund_amount`) from margin, assuming Zippto loses its 22% gross margin on refunded items. *(A sensitivity table below shows the exact numbers without this deduction.)*
  - **Rider cost:** pulled from [cost_rider_by_hour.csv](data/raw/cost_rider_by_hour.csv) using the order's IST hour (`Rs. 58` for 00–03, `Rs. 42` for 04–05 and 22–23, `Rs. 34` for 06–21).
  - **Packaging cost:** flat **Rs. 7.00** per order.
  - **Night store cost:** **Rs. 2,300.00** per night-enabled store for every night since launch, including any store-night with zero orders.
    - **Stores counted:** **16** night-enabled stores (`4` per city from [stores.csv](data/raw/stores.csv)).
    - **Nights counted:** **56** nights (`2026-09-28` through `2026-11-22`, inclusive).
    - **Total store-nights:** `16 × 56 = 896` store-nights (`224` per city).
    - **Store-nights with zero orders:** **0** (all 896 store-nights had at least 1 order, though the SQL still uses `generate_series` cross-joined with `stores.csv` so empty nights would always be included).
    - **Total night store cost:** `896 × Rs. 2,300 = Rs. 2,060,800.00` (`Rs. 515,200.00` per city).

---

## Answer Table (Question, Answer, and DuckDB Query)

| # | Question | Answer | Query (DuckDB SQL) |
|---|---|---|---|
| **Q01** | How many delivered orders are there after cleaning (all 16 weeks)? | **316,981** delivered orders | `SELECT COUNT(*) AS delivered_orders FROM read_parquet('data/clean/orders_clean.parquet');` |
| **Q02** | Net GMV (`GMV − refunds`) by city since launch, ranked | **1. Bengaluru:** Rs. 32,123,771.74<br>**2. Mumbai:** Rs. 29,164,027.49<br>**3. Gurugram:** Rs. 17,017,372.66<br>**4. Hyderabad:** Rs. 16,815,852.52 | `SELECT ROW_NUMBER() OVER (ORDER BY SUM(gmv - refund_amount) DESC) AS rank, city, ROUND(SUM(gmv - refund_amount), 2) AS net_gmv_inr FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch = TRUE GROUP BY city ORDER BY rank;` |
| **Q03** | Share of orders since launch that are night orders (%) | **16.89%** (`29,343` night orders out of `173,726` total orders since launch) | `SELECT COUNT(*) AS total_orders_since_launch, COUNT(*) FILTER (WHERE is_night) AS night_orders, ROUND(100.0 * COUNT(*) FILTER (WHERE is_night) / COUNT(*), 2) AS night_share_pct FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch = TRUE;` |
| **Q04** | Average order value (GMV) of night and day orders since launch | **Night:** Rs. 475.08<br>**Day:** Rs. 575.30 | `SELECT day_part, ROUND(AVG(gmv), 2) AS aov_gmv_inr FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch = TRUE GROUP BY day_part ORDER BY day_part DESC;` |
| **Q05** | On-time % (delivered within promised minutes) for night and day since launch | **Night:** **80.31%** (`23,566 / 29,343`, 15-min promise)<br>**Day:** **66.58%** (`96,136 / 144,383`, 10-min promise) | `SELECT day_part, ROUND(100.0 * COUNT(*) FILTER (WHERE delivered_minutes <= promised_minutes) / COUNT(*), 2) AS on_time_pct FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch = TRUE GROUP BY day_part ORDER BY day_part DESC;` |
| **Q06** | Contribution margin per order for night and day since launch *(incl. 22% refund margin deduction — user assumption; 896 store-nights = 16 stores × 56 nights)* | **Night:** **−Rs. 24.36 / order** (total CM: −Rs. 714,893.05)<br>**Day:** **+Rs. 94.88 / order** (total CM: +Rs. 13,699,481.55) | See **Full SQL: Q06** below |
| **Q07** | Which city has the most negative contribution margin per night order? | **Hyderabad: −Rs. 54.67 / night order**<br>*(vs. Gurugram: −Rs. 53.49, Mumbai: −Rs. 12.34, Bengaluru: −Rs. 4.69)* | See **Full SQL: Q07** below |
| **Q08** | Night repeat rate (% of night customers with 2+ night orders since launch) | **85.72%** (`7,687` repeat customers out of `8,968` night customers) | `WITH c AS (SELECT customer_id, COUNT(*) AS n FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch AND is_night GROUP BY customer_id) SELECT COUNT(*) AS night_customers, COUNT(*) FILTER (WHERE n >= 2) AS repeat_night_customers, ROUND(100.0 * COUNT(*) FILTER (WHERE n >= 2) / COUNT(*), 2) AS night_repeat_rate_pct FROM c;` |
| **Q09** | Refund rate (refunded GMV as % of GMV) for night and day since launch | **Night:** **2.72%** (Rs. 378,998.28 / Rs. 13,940,154.26)<br>**Day:** **1.81%** (Rs. 1,503,782.75 / Rs. 83,063,651.18) | `SELECT day_part, ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch = TRUE GROUP BY day_part ORDER BY day_part DESC;` |
| **Q10** | How many duplicate order rows did you remove? *(raw data)* | **3,702** duplicate rows (`340,249` raw rows − `336,547` unique `(order_id, status)` pairs) | `SELECT COUNT(*) - COUNT(DISTINCT (order_id, status)) AS duplicate_rows_removed FROM read_csv('data/raw/orders.csv', header=TRUE, types={'order_id':'VARCHAR','status':'VARCHAR'});` |
| **Q11** | How many raw rows have timestamps stamped in UTC? *(raw data)* | **102,224** raw rows (`30.04%` of `340,249` raw rows) | `SELECT COUNT(*) FILTER (WHERE RIGHT(created_at, 1) = 'Z') AS raw_utc_rows FROM read_csv('data/raw/orders.csv', header=TRUE, types={'created_at':'VARCHAR'});` |
| **Q12** | Experiment: night orders per assigned user in free-delivery vs. control since launch, and % lift | **Free delivery:** `0.746706` (`15,754 / 21,098`)<br>**Control:** `0.650129` (`13,589 / 20,902`)<br>**Lift:** **+14.85%** (`+0.096577` orders/user) | See **Full SQL: Q12** below |

*(Full formatted SQL for every query, including all diagnostic columns, is in [queries.sql](queries.sql).)*

---

## Detailed Breakdown of Key Questions

### Q02 — Net GMV by city since launch
*Formula:* `Net GMV = Sum of GMV − Sum of refunded GMV` for each city, sorted highest to lowest.

| Rank | City | Delivered Orders | Gross GMV (Rs.) | Refunds (Rs.) | Net GMV (Rs.) |
|---:|---|---:|---:|---:|---:|
| 1 | Bengaluru | 58,749 | 32,768,928.70 | 645,156.96 | **32,123,771.74** |
| 2 | Mumbai | 53,326 | 29,750,190.00 | 586,162.51 | **29,164,027.49** |
| 3 | Gurugram | 31,009 | 17,351,666.92 | 334,294.26 | **17,017,372.66** |
| 4 | Hyderabad | 30,642 | 17,133,019.82 | 317,167.30 | **16,815,852.52** |

### Q06 — Contribution margin build-up (since launch)
*Formula:* `CM per order = (Net revenue − 22% × refunds − rider cost − packaging cost − night store cost) ÷ number of orders`

| Component | Night (Rs.) | Night / order (Rs.) | Day (Rs.) | Day / order (Rs.) |
|---|---:|---:|---:|---:|
| Delivered orders | 29,343 | — | 144,383 | — |
| Net revenue (`22% × (GMV − discount) + fee`) | 3,336,581.57 | +113.71 | 20,067,264.76 | +138.99 |
| Less: 22% of refunds *(user assumption)* | −83,379.62 | −2.84 | −330,832.20 | −2.29 |
| Less: Rider cost (by IST hour) | −1,701,894.00 | −58.00 | −5,026,270.00 | −34.81 |
| Less: Packaging cost (Rs. 7/order) | −205,401.00 | −7.00 | −1,010,681.00 | −7.00 |
| Less: Night store cost (`16 × 56 × Rs. 2,300`) | −2,060,800.00 | −70.23 | 0.00 | 0.00 |
| **Total / Per-order CM** | **−714,893.05** | **−24.36** | **+13,699,481.55** | **+94.88** |

### Q07 — Night contribution margin by city (since launch)
Each city has **4 night-enabled stores × 56 nights = 224 store-nights** (`224 × Rs. 2,300 = Rs. 515,200` fixed night store cost per city).

| City | Night Orders | Net Revenue (Rs.) | 22% Refund Loss (Rs.) | Rider Cost (Rs.) | Packaging (Rs.) | Store Cost (Rs.) | Total Night CM (Rs.) | CM / Night Order (Rs.) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Hyderabad** | 5,061 | 580,268.83 | 12,804.24 | 293,538.00 | 35,427.00 | 515,200.00 | −276,700.42 | **−54.67** |
| **Gurugram** | 5,239 | 590,355.05 | 14,841.95 | 303,862.00 | 36,673.00 | 515,200.00 | −280,221.90 | **−53.49** |
| **Mumbai** | 8,973 | 1,014,023.42 | 26,296.29 | 520,434.00 | 62,811.00 | 515,200.00 | −110,717.87 | **−12.34** |
| **Bengaluru** | 10,070 | 1,151,934.28 | 29,437.14 | 584,060.00 | 70,490.00 | 515,200.00 | −47,252.86 | **−4.69** |

*Useful nuance:* **Hyderabad** loses the most **per night order** (−Rs. 54.67), while **Gurugram** loses slightly more **total cash** (−Rs. 280,221.90 vs. −Rs. 276,700.42) because it has 178 more night orders.

### Sensitivity check: What if we did NOT subtract 22% of refunds?
Because our user assumption subtracts `0.22 × refund_amount`, here is the comparison against the literal note in `cost_sheet.json` (without refund margin adjustment). Neither the sign nor the city ranking changes:

| Segment / City | With 22% refund deduction *(used above)* | Without refund deduction | Difference (refund adj. / order) |
|---|---:|---:|---:|
| Night (all cities) | −Rs. 24.36 | −Rs. 21.52 | Rs. 2.84 |
| Day (all cities) | +Rs. 94.88 | +Rs. 97.17 | Rs. 2.29 |
| Hyderabad (night) | −Rs. 54.67 | −Rs. 52.14 | Rs. 2.53 |
| Gurugram (night) | −Rs. 53.49 | −Rs. 50.65 | Rs. 2.83 |
| Mumbai (night) | −Rs. 12.34 | −Rs. 9.41 | Rs. 2.93 |
| Bengaluru (night) | −Rs. 4.69 | −Rs. 1.77 | Rs. 2.92 |

---

## Plain-English Formula Reference (all 12 questions)

1. **Q01 (Delivered orders):** Count every row in the cleaned delivered table.
2. **Q02 (Net GMV by city):** Add up `GMV − refund_amount` for each city since launch, then rank highest to lowest.
3. **Q03 (Night share %):** `(Night orders since launch ÷ All orders since launch) × 100`.
4. **Q04 (AOV):** `Total GMV ÷ Number of orders` (computed separately for night and day since launch).
5. **Q05 (On-time %):** `(Orders where delivered_minutes ≤ promised_minutes ÷ Total orders) × 100`. *Watch-out:* night orders have a 15-minute promise while day orders have a 10-minute promise, so higher night on-time % does not automatically mean faster delivery!
6. **Q06 (CM per order):** `Net revenue − 22% × refunds (user assumption) − rider cost − Rs. 7 packaging − night store cost (for night only)`, divided by order count.
7. **Q07 (Worst night city):** Same night CM formula as Q06, grouped by city (`4 stores × 56 nights = 224 store-nights` per city).
8. **Q08 (Night repeat rate):** First count night orders per customer since launch. Then `(Customers with 2 or more night orders ÷ Customers with at least 1 night order) × 100`.
9. **Q09 (Refund rate %):** `(Sum of refunded GMV ÷ Sum of total GMV) × 100` (separately for night and day since launch).
10. **Q10 (Duplicates removed):** On raw `orders.csv`, `Total rows − Unique (order_id, status) pairs`.
11. **Q11 (UTC raw rows):** On raw `orders.csv`, count rows where `created_at` ends with `'Z'`.
12. **Q12 (Experiment orders/user & % lift):** Use a `LEFT JOIN` from all `42,000` assigned users to each user's night order count since launch (so users with 0 orders stay in the denominator as `0`). Then:
    - `Orders per assigned user = Total night orders in group ÷ Total assigned users in group`
    - `% lift = ((Free delivery rate − Control rate) ÷ Control rate) × 100`

---

## Full SQL for Multi-CTE Queries (`Q06`, `Q07`, `Q12`)

### Full SQL: Q06
```sql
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
    CASE WHEN oc.day_part = 'night' THEN nsn.total_night_store_cost_inr ELSE 0.0 END AS store_cost_inr,
    CASE WHEN oc.day_part = 'night' THEN nsn.night_stores ELSE 0 END AS night_stores_counted,
    CASE WHEN oc.day_part = 'night' THEN nsn.total_nights ELSE 0 END AS nights_counted,
    CASE WHEN oc.day_part = 'night' THEN nsn.store_nights ELSE 0 END AS store_nights_counted,
    ROUND(oc.net_revenue_inr - oc.refund_margin_loss_inr - oc.rider_cost_inr - oc.packaging_cost_inr
          - CASE WHEN oc.day_part = 'night' THEN nsn.total_night_store_cost_inr ELSE 0.0 END, 2) AS total_cm_inr,
    ROUND((oc.net_revenue_inr - oc.refund_margin_loss_inr - oc.rider_cost_inr - oc.packaging_cost_inr
          - CASE WHEN oc.day_part = 'night' THEN nsn.total_night_store_cost_inr ELSE 0.0 END) / oc.orders, 2) AS cm_per_order_inr
FROM order_costs oc
CROSS JOIN night_store_nights nsn
ORDER BY oc.day_part DESC;
```

### Full SQL: Q07
```sql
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
    ROUND(coc.net_revenue_inr - coc.refund_margin_loss_inr - coc.rider_cost_inr - coc.packaging_cost_inr - csc.store_cost_inr, 2) AS total_night_cm_inr,
    ROUND((coc.net_revenue_inr - coc.refund_margin_loss_inr - coc.rider_cost_inr - coc.packaging_cost_inr - csc.store_cost_inr) / coc.night_orders, 2) AS night_cm_per_order_inr
FROM city_order_costs coc
JOIN city_store_costs csc ON coc.city = csc.city
ORDER BY night_cm_per_order_inr ASC;
```

### Full SQL: Q12
```sql
WITH user_night_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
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
    LEFT JOIN user_night_orders u ON e.customer_id = u.customer_id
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
```
