# Zippto Night Owl — Final Analysis Report

**GitHub repository:** https://github.com/professormoney12345-create/zippto-night-owl  
**Live dashboard (M5):** https://zippto-night-owl-klclptdiovsfoe95eljrrp.streamlit.app/  
**Dataset:** 16 weeks (`3 August – 22 November 2026 IST`; night delivery launched Week 9 on `28 September 2026 IST`)  
**Formula:** Official `cost_sheet.json` margin formula (no refund deduction; 22% refund deduction shown only as a sensitivity check)  

---

## M6 — 1-Page CFO Memo

> **TO:** Chief Financial Officer, Zippto  
> **FROM:** Data Analytics Team  
> **DATE:** 27 December 2026  
> **SUBJECT:** End Free Night Delivery; Keep Bengaluru, Trial Mumbai, Pause Gurugram & Hyderabad  

### Decision
**Stop free night delivery and charge Rs. 25 per night order.** Keep night delivery in **Bengaluru**. Run a **4-week trial in Mumbai** at Rs. 25: **keep it only if it reaches about 37 orders per store per night, otherwise pause.** **Pause Gurugram and Hyderabad.**

*All city profit figures below for "everyone pays Rs. 25" are **projections** from scaling the control group up to 100% of users — not guaranteed outcomes. Uses the official `cost_sheet.json` formula (no refund deduction).*

### Answer to the Growth Team
Free delivery gave a **temporary rise in orders**, and it **does not prove a lasting habit**. The lift was strong in Week 9, then showed **no significant lift by Week 16 (−0.03%, 95% CI −7.5% to +7.4%)**. Daytime orders showed no statistically significant lift (`+0.95%`, `p = 0.275`).

### 3 Pieces of Evidence

1. **Free delivery loses money and had no significant lift by Week 16.**  
   Over 8 weeks, free delivery lifted night orders by **+14.85%** (`p = 1.66 × 10⁻¹⁰`), **mainly from existing night buyers** ordering more often. Conversion barely moved (`+0.35 pp`, `p = 0.377`), though a non-significant result does not prove zero effect. Waiving Rs. 25/order lost **Rs. 12.48 more per user** on night profit than charging Rs. 25 (`−Rs. 21.25` vs. `−Rs. 8.77`, `p = 5.5 × 10⁻⁴⁸`). The lift fell from **+36.57% (Week 9)** to **no significant lift by Week 16 (−0.03%, 95% CI −7.5% to +7.4%, `p = 0.994`)**.

2. **Fixed store rent causes the night loss — not order economics.**  
   On average, a night order makes **+Rs. 61.99** before store rent when the user pays Rs. 25 (**+Rs. 48.71** blended). Fixed rent (**Rs. 2,300/store/night**, **Rs. 70.23/order**) pulls overall night margin to **−Rs. 21.52/order** (**−Rs. 631,513** over 8 weeks). At Rs. 25/order, a store needs **about 37 orders per night** to break even.

3. **City projections at Rs. 25 show where nights work.**  
   *(8-week projections scaling the control group to 100% of users.)*

   | City | Projected / store-night | Needed for BE | Projected 8-wk profit (Rs.) | Call |
   |---|---:|---:|---:|---|
   | **Bengaluru** | **42.64** | 37.20 | **+75,430** | **Keep open** |
   | **Mumbai** | **36.70** | 37.14 | **−6,086** | **4-wk trial** *(keep at ≥ ~37/night)* |
   | **Hyderabad** | **21.47** | 36.35 | **−210,871** | **Pause** |
   | **Gurugram** | **21.10** | 37.66 | **−226,502** | **Pause** |

   *Note:* The 4 city rows sum to **−Rs. 368,029**, while the pooled all-city projection is **−Rs. 368,266** (`Rs. 237` difference from city-specific vs. pooled control scaling factors). Together, Gurugram and Hyderabad project **−Rs. 437,373** in 8-week losses. Keeping Bengaluru and trialing Mumbai projects **+Rs. 69,344** — a **Rs. 700,858** improvement vs. the current **−Rs. 631,513** loss (and far better than all-free delivery, projected at **−Rs. 892,316**).

### Key Risks
- **Daytime spillover from pausing:** Pausing night delivery in Gurugram and Hyderabad might affect daytime orders or brand trust in those cities.
- **Price-switch churn:** Users who saw Rs. 0 for 8 weeks may order less at first when moved to Rs. 25.
- **Short window & seasonality:** The 8-week test ran Oct–Nov and cannot measure long-term retention.
- **Small baseline imbalance:** `free_delivery` had slightly higher pre-launch conversion (`+1.05 pp`, `p = 0.0017`), though it barely correlates with night orders (`r = 0.0023`).
- **Sensitivity & cost assumptions:** If 22% of refunded GMV were also deducted (sensitivity check), Bengaluru would still break even (`+Rs. 46,640`), Mumbai would widen to `−Rs. 30,530`, and the city calls would remain unchanged. Assumes flat store/rider costs and no household account sharing.

---

## M1 — Data Quality Summary

Full audit: [DATA_QUALITY.md](DATA_QUALITY.md) · Cleaning code: [clean.py](clean.py) · Output counts: [cleaning_summary.json](data/clean/cleaning_summary.json)

### Before → After row funnel

| Step | Rows before | Removed / linked | Rows after | Notes |
|---|---:|---:|---:|---|
| Raw `orders.csv` | — | — | **340,249** | 321,328 `DELIVERED`, 10,128 `REFUNDED`, 8,793 `CANCELLED` |
| 1. Convert UTC timestamps to IST | 340,249 | 0 dropped (102,224 fixed) | 340,249 | All `legacy_pos` rows ended in `Z` (UTC); converted +5:30 to IST |
| 2. Standardize city spellings | 340,249 | 0 dropped (102,359 fixed) | 340,249 | Mapped 9 variants (incl. `'bengaluru '`, `'hyderabad '` trailing spaces) |
| 3. Deduplicate on `(order_id, status)` | 340,249 | **3,702** dropped | 336,547 | Verified 100% agreement on all business columns after fixes (incl. 17 dup test rows) |
| 4. Remove test orders (`is_test=True`) | 336,547 | **900** dropped | 335,647 | QA account `C_TEST_QA` (`917` raw test rows − `17` dup test rows) |
| 5. Link refunds (`-R` suffix rows) | 335,647 | **10,005** folded in | 325,642 | Stored positive `refund_amount` on original `DELIVERED` order (`Rs. 3,374,553.45`) |
| 6. Keep `DELIVERED` orders only | 325,642 | **8,661** dropped | **316,981** | Excluded `CANCELLED` rows (none had refunds attached) |

### Why each planted issue mattered
- **Mixed UTC/IST (102,224 raw rows):** Leaving UTC unfixed flips **15,484** delivered orders between day and night (`12,071` since launch) and makes **3,413** pre-launch orders look like night orders (**0** after fix).
- **Hidden duplicates (3,702 extra rows):** Naive raw `drop_duplicates()` finds only **1,133** duplicates because **1,547** pairs span `app` (IST) vs. `legacy_pos` (UTC) and **1,794** pairs differ on raw city spelling.
- **Messy city names (102,359 raw rows):** `Bombay`, `mumbai`, `bengaluru `, `Bangalore`, `BLR`, `Gurgaon`, `gurugram`, `hyderabad `, `Hyd` → standardized to `Bengaluru` (107,135), `Mumbai` (97,030), `Gurugram` (56,772), `Hyderabad` (56,044); **0** mismatches vs. `stores.csv`, `riders.csv`, `customers.csv`.
- **Refund timestamp offset (10,005 refunds):** Every refund row is stamped **exactly 6.0 hours after** the original order. Using the refund's own timestamp would move all **1,357** night refunds into the day and **2,946** day refunds into the night.

---

## M2 — Unit Economics (Margin by Hour Band & City)

Full report: [UNIT_ECONOMICS.md](UNIT_ECONOMICS.md) · Code: [unit_economics.py](unit_economics.py) · Data: [unit_economics.json](data/clean/unit_economics.json)

**Official `cost_sheet.json` formula (same across Steps 2–6):**  
`Net revenue = 22% × (GMV − discount) + delivery fee`  
`Variable CM = Net revenue − rider cost (IST hour) − Rs. 7 packaging`  
`Contribution margin (CM) = Variable CM − fixed night store cost (Rs. 2,300 × 16 stores × 56 nights = Rs. 2,060,800)`  
*Sensitivity check:* Subtracting `22% × refund_amount` lowers night CM by Rs. 2.84/order (`−Rs. 21.52 → −Rs. 24.36`) and day CM by Rs. 2.29/order (`+Rs. 97.17 → +Rs. 94.88`).

### By hour band (since launch, all cities; `04–05 IST` closed = 0 orders)

| Hour band | Orders | GMV | Disc. | Goods Margin | Fee | Net Rev. | Rider | Pack. | Var. CM | Store Cost | **CM / order** | **Total CM (Rs.)** | Avg. min | On-time % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **00-03 Night** *(15m)* | 29,343 | 475.08 | 10.84 | 102.13 | 11.58 | 113.71 | 58.00 | 7.00 | +48.71 | 70.23 | **−21.52** | **−631,513.43** | 12.51 | 80.31% |
| **06-11 Morning** *(10m)* | 30,545 | 573.51 | 11.63 | 123.61 | 15.00 | 138.61 | 34.00 | 7.00 | +97.61 | 0.00 | **+97.61** | **+2,981,613.32** | 9.12 | 66.46% |
| **12-17 Afternoon** *(10m)* | 49,634 | 577.25 | 11.72 | 124.42 | 15.00 | 139.42 | 34.00 | 7.00 | +98.42 | 0.00 | **+98.42** | **+4,884,796.40** | 9.10 | 66.91% |
| **18-21 Evening** *(10m)* | 49,548 | 574.40 | 11.78 | 123.77 | 15.00 | 138.77 | 34.00 | 7.00 | +97.77 | 0.00 | **+97.77** | **+4,844,531.53** | 9.15 | 66.11% |
| **22-23 Late Eve** *(10m)* | 14,656 | 575.48 | 11.74 | 124.02 | 15.00 | 139.02 | 42.00 | 7.00 | +90.02 | 0.00 | **+90.02** | **+1,319,372.51** | 9.09 | 67.34% |

*Promise nuance:* Night has a **15-minute promise** while day has a **10-minute promise**. Higher night on-time % (**80.31%** vs. **66.58%**) hides that night deliveries take **3.39 min longer on average** (**12.51 min** vs. **9.12 min**).

### Night CM & Break-Even by City (since launch; 224 store-nights / Rs. 515,200 per city)

| City | Night Orders | Orders / store-night (actual) | Var. CM / order | Store Cost / order | **CM / order** | **Total Night CM (Rs.)** | BE needed (blended) | BE needed (@ Rs. 25 fee) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Hyderabad** | 5,061 | 22.59 | +49.65 | 101.80 | **−52.14** | −263,896.17 | 46.32 | 36.35 |
| **Gurugram** | 5,239 | 23.39 | +47.68 | 98.34 | **−50.65** | −265,379.95 | 48.23 | 37.66 |
| **Mumbai** | 8,973 | 40.06 | +48.01 | 57.42 | **−9.41** | −84,421.58 | 47.91 | 37.14 |
| **Bengaluru** | 10,070 | 44.96 | +49.39 | 51.16 | **−1.77** | −17,815.72 | 46.57 | 37.20 |

### Margin by City & Hour Band — Night vs. Day (since launch, all values Rs./order except Orders & Total CM)

| City | Day/Night | Hour band | Orders | GMV | Disc. | Goods Margin | Fee | Net Rev. | Rider | Pack. | Var. CM | Store Cost | **CM / order** | **Total CM (Rs.)** |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bengaluru | Night | 00-03 Night | 10,070 | 477.32 | 10.74 | 102.65 | 11.75 | 114.39 | 58.00 | 7.00 | +49.39 | 51.16 | **−1.77** | −17,815.72 |
| Bengaluru | Day | 06-11 Morning | 10,267 | 573.55 | 11.27 | 123.70 | 15.00 | 138.70 | 34.00 | 7.00 | +97.70 | 0.00 | **+97.70** | +1,003,099.57 |
| Bengaluru | Day | 12-17 Afternoon | 16,608 | 579.72 | 11.86 | 124.93 | 15.00 | 139.93 | 34.00 | 7.00 | +98.93 | 0.00 | **+98.93** | +1,643,018.93 |
| Bengaluru | Day | 18-21 Evening | 16,847 | 570.90 | 11.71 | 123.02 | 15.00 | 138.02 | 34.00 | 7.00 | +97.02 | 0.00 | **+97.02** | +1,634,536.59 |
| Bengaluru | Day | 22-23 Late Eve | 4,957 | 570.44 | 12.02 | 122.85 | 15.00 | 137.85 | 42.00 | 7.00 | +88.85 | 0.00 | **+88.85** | +440,440.26 |
| Gurugram | Night | 00-03 Night | 5,239 | 471.39 | 10.92 | 101.30 | 11.38 | 112.68 | 58.00 | 7.00 | +47.68 | 98.34 | **−50.65** | −265,379.95 |
| Gurugram | Day | 06-11 Morning | 5,413 | 575.99 | 11.79 | 124.12 | 15.00 | 139.12 | 34.00 | 7.00 | +98.12 | 0.00 | **+98.12** | +531,149.24 |
| Gurugram | Day | 12-17 Afternoon | 8,958 | 579.61 | 12.07 | 124.86 | 15.00 | 139.86 | 34.00 | 7.00 | +98.86 | 0.00 | **+98.86** | +885,580.60 |
| Gurugram | Day | 18-21 Evening | 8,788 | 576.74 | 11.98 | 124.25 | 15.00 | 139.25 | 34.00 | 7.00 | +98.25 | 0.00 | **+98.25** | +863,396.05 |
| Gurugram | Day | 22-23 Late Eve | 2,611 | 575.90 | 11.07 | 124.26 | 15.00 | 139.26 | 42.00 | 7.00 | +90.26 | 0.00 | **+90.26** | +235,676.23 |
| Hyderabad | Night | 00-03 Night | 5,061 | 478.21 | 11.08 | 102.77 | 11.89 | 114.65 | 58.00 | 7.00 | +49.65 | 101.80 | **−52.14** | −263,896.17 |
| Hyderabad | Day | 06-11 Morning | 5,523 | 570.68 | 11.85 | 122.94 | 15.00 | 137.94 | 34.00 | 7.00 | +96.94 | 0.00 | **+96.94** | +535,413.98 |
| Hyderabad | Day | 12-17 Afternoon | 8,818 | 574.43 | 11.50 | 123.84 | 15.00 | 138.84 | 34.00 | 7.00 | +97.84 | 0.00 | **+97.84** | +862,791.32 |
| Hyderabad | Day | 18-21 Evening | 8,684 | 576.82 | 12.10 | 124.24 | 15.00 | 139.24 | 34.00 | 7.00 | +98.24 | 0.00 | **+98.24** | +853,104.08 |
| Hyderabad | Day | 22-23 Late Eve | 2,556 | 581.59 | 11.73 | 125.37 | 15.00 | 140.37 | 42.00 | 7.00 | +91.37 | 0.00 | **+91.37** | +233,539.62 |
| Mumbai | Night | 00-03 Night | 8,973 | 472.94 | 10.77 | 101.68 | 11.33 | 113.01 | 58.00 | 7.00 | +48.01 | 57.42 | **−9.41** | −84,421.58 |
| Mumbai | Day | 06-11 Morning | 9,342 | 573.71 | 11.81 | 123.62 | 15.00 | 138.62 | 34.00 | 7.00 | +97.62 | 0.00 | **+97.62** | +911,950.52 |
| Mumbai | Day | 12-17 Afternoon | 15,250 | 574.81 | 11.49 | 123.93 | 15.00 | 138.93 | 34.00 | 7.00 | +97.93 | 0.00 | **+97.93** | +1,493,405.55 |
| Mumbai | Day | 18-21 Evening | 15,229 | 575.53 | 11.58 | 124.07 | 15.00 | 139.07 | 34.00 | 7.00 | +98.07 | 0.00 | **+98.07** | +1,493,494.80 |
| Mumbai | Day | 22-23 Late Eve | 4,532 | 577.30 | 11.82 | 124.41 | 15.00 | 139.41 | 42.00 | 7.00 | +90.41 | 0.00 | **+90.41** | +409,716.40 |

**Day (+Rs. 97.17) → Night (−Rs. 21.52) bridge (−Rs. 118.70/order):** Fixed night store cost **−Rs. 70.23** (59.2%) · Rider cost **−Rs. 23.19** (19.5%) · Lower AOV net of discount **−Rs. 21.85** (18.4%) · Blended fee drop from free delivery **−Rs. 3.42** (2.9%; Rs. 393,850 waived vs. Rs. 25 on all night orders).

---

## M3 — All 12 Business Questions & Queries

Full file: [ANSWERS.md](ANSWERS.md) · Executable SQL: [queries.sql](queries.sql) · Runner: [run_queries.py](run_queries.py)

| # | Question | Answer | DuckDB SQL Summary |
|---|---|---|---|
| **Q01** | Delivered orders after cleaning (all 16 weeks) | **316,981** | `SELECT COUNT(*) FROM read_parquet('data/clean/orders_clean.parquet');` |
| **Q02** | Net GMV by city since launch, ranked | **1. Bengaluru:** Rs. 32,123,771.74<br>**2. Mumbai:** Rs. 29,164,027.49<br>**3. Gurugram:** Rs. 17,017,372.66<br>**4. Hyderabad:** Rs. 16,815,852.52 | `SELECT ROW_NUMBER() OVER (ORDER BY SUM(gmv-refund_amount) DESC), city, ROUND(SUM(gmv-refund_amount),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch GROUP BY city;` |
| **Q03** | Share of orders since launch that are night (%) | **16.89%** (`29,343 / 173,726`) | `SELECT ROUND(100.0*COUNT(*) FILTER (WHERE is_night)/COUNT(*),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch;` |
| **Q04** | AOV (GMV) night / day since launch | **Night:** Rs. 475.08 · **Day:** Rs. 575.30 | `SELECT day_part, ROUND(AVG(gmv),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch GROUP BY day_part;` |
| **Q05** | On-time % night / day since launch | **Night:** **80.31%** (15m) · **Day:** **66.58%** (10m) | `SELECT day_part, ROUND(100.0*COUNT(*) FILTER (WHERE delivered_minutes<=promised_minutes)/COUNT(*),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch GROUP BY day_part;` |
| **Q06** | CM per order night / day *(official `cost_sheet.json`; 16×56=896 store-nights)* | **Night:** **−Rs. 21.52** (−Rs. 631,513.43)<br>**Day:** **+Rs. 97.17** (+Rs. 14,030,313.76) | Full SQL below (**Q06**). *Sensitivity w/ 22% refund ded.: −Rs. 24.36 night / +Rs. 94.88 day.* |
| **Q07** | City with most negative CM per night order | **Hyderabad: −Rs. 52.14/order** | Full SQL below (**Q07**). *Sensitivity w/ 22% refund ded.: Hyderabad −Rs. 54.67.* |
| **Q08** | Night repeat rate (2+ night orders since launch) | **85.72%** (`7,687 / 8,968`) | `WITH c AS (SELECT customer_id, COUNT(*) n FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch AND is_night GROUP BY 1) SELECT ROUND(100.0*COUNT(*) FILTER (WHERE n>=2)/COUNT(*),2) FROM c;` |
| **Q09** | Refund rate (refunded GMV % of GMV) | **Night:** **2.72%** · **Day:** **1.81%** | `SELECT day_part, ROUND(100.0*SUM(refund_amount)/SUM(gmv),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch GROUP BY day_part;` |
| **Q10** | Duplicate order rows removed *(raw)* | **3,702** | `SELECT COUNT(*)-COUNT(DISTINCT (order_id, status)) FROM read_csv('data/raw/orders.csv', ...);` |
| **Q11** | Raw rows with UTC timestamps *(raw)* | **102,224** (`30.04%`) | `SELECT COUNT(*) FILTER (WHERE RIGHT(created_at,1)='Z') FROM read_csv('data/raw/orders.csv', ...);` |
| **Q12** | Experiment night orders/user & % lift | **FD:** `0.746706` (`15,754/21,098`) · **Ctrl:** `0.650129` (`13,589/20,902`) · **+14.85%** | Full SQL below (**Q12**). |

### Full Runnable DuckDB SQL for All 12 Questions (copied verbatim from `queries.sql`)

```sql
-- Zippto Night Owl — 12 Business Questions (DuckDB SQL)
--
-- Definitions (from data/raw/questions.md):
--   Night        = orders placed 00:00 to 04:00 IST (hour_ist < 4). Everything else is day.
--   Since launch = orders placed on or after 2026-09-28 00:00 IST (weeks 9-16; ends 2026-11-22).
--   Cleaned data = data/clean/orders_clean.parquet (delivered orders only, IST timestamps,
--                  deduplicated, test orders removed, refunds linked via order_id).
--   Raw data     = data/raw/orders.csv (used directly for Q10 and Q11).
--
-- Cost & margin assumptions (official formula from data/raw/cost_sheet.json):
--   Net revenue      = 0.22 * (gmv - discount) + delivery_fee
--   Refund deduction = NONE in official main formula (22% * refund_amount kept only
--                      as a sensitivity check in run_queries.py / ANSWERS.md)
--   Rider cost       = cost_rider_by_hour.csv joined on IST order hour
--   Packaging cost   = Rs. 7.00 per order
--   Night store cost = Rs. 2,300.00 per night-enabled store per night since launch
--                      (includes store-nights with zero orders)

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
        - oc.rider_cost_inr
        - oc.packaging_cost_inr
        - CASE WHEN oc.day_part = 'night' THEN nsn.total_night_store_cost_inr ELSE 0.0 END,
        2
    ) AS total_cm_inr,
    ROUND(
        (
            oc.net_revenue_inr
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
    ROUND(coc.rider_cost_inr, 2) AS rider_cost_inr,
    ROUND(coc.packaging_cost_inr, 2) AS packaging_cost_inr,
    ROUND(csc.store_cost_inr, 2) AS store_cost_inr,
    ROUND(
        coc.net_revenue_inr
        - coc.rider_cost_inr
        - coc.packaging_cost_inr
        - csc.store_cost_inr,
        2
    ) AS total_night_cm_inr,
    ROUND(
        (
            coc.net_revenue_inr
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
```

---

## M4 — Experiment Readout & Novelty Effect

Full readout: [EXPERIMENT.md](EXPERIMENT.md) · Code: [experiment.py](experiment.py) · Data: [experiment.json](data/clean/experiment.json)

- **Randomisation:** SRM `21,098` vs. `20,902` (`p = 0.3389`), city balance (`p = 0.4925`), pre-launch orders/user (`p = 0.8257`), GMV/user (`p = 0.5337`), AOV (`p = 0.1381`), and discount (`p = 0.6373`) all pass. Two small pre-launch flags noted honestly: `pre_launch_conversion` (`86.82%` vs. `85.77%`, `p = 0.0017`, `r = 0.0023` with night orders) and `tenure` (`253.62` vs. `256.57` days, `p = 0.0088`). Compliance: **100%** (every night FD order paid Rs. 0; every night control order paid Rs. 25; every day order paid Rs. 15).

### Key treatment effects (`free_delivery` vs. `control`, Weeks 9–16)

| Metric | `free_delivery` | `control` | Diff [95% CI] | % Lift | p-value |
|---|---:|---:|---|---:|---:|
| Night conversion % (`n = 42k`) | 21.53% | 21.18% | +0.35 pp [−0.43, +1.14 pp] | +1.67% | 0.3773 |
| Night orders / assigned user (`n = 42k`) | 0.7467 | 0.6501 | +0.0966 [+0.0670, +0.1262] | **+14.85%** | **1.66 × 10⁻¹⁰** |
| Night orders / night buyer (`n = 8,968`) | 3.4685 | 3.0703 | +0.3982 [+0.3291, +0.4674] | +12.97% | 2.17 × 10⁻²⁹ |
| Night AOV (order level, `n = 29,343`) | Rs. 475.54 | Rs. 474.54 | +Rs. 0.99 [−4.19, +6.18] | +0.21% | 0.7072 |
| Night variable CM / order (order level) | Rs. 37.26 | Rs. 61.99 | −Rs. 24.73 [−25.86, −23.59] | **−39.89%** | < 10⁻¹⁰⁰ |
| Night profit / user *(shared Rs. 49.07 store cost)* | −Rs. 21.25 | −Rs. 8.77 | **−Rs. 12.48** [−14.16, −10.80] | — | **5.50 × 10⁻⁴⁸** |
| Day orders / assigned user (`n = 42k`) | 3.4539 | 3.4213 | +0.0326 [−0.0260, +0.0912] | +0.95% | 0.2752 |
| Total profit / user (day + night) | Rs. 315.30 | Rs. 322.77 | **−Rs. 7.47** [−13.77, −1.16] | −2.31% | **0.0204** |

*(Order-share store-cost allocation sensitivity: `−Rs. 24.62/user` FD vs. `−Rs. 5.36/user` control. Full 8-item uncertainty checklist is in [EXPERIMENT.md](EXPERIMENT.md).)*

### Weekly novelty effect (Weeks 9–16)

| Week | Start | FD / user | Ctrl / user | **% Lift [95% CI]** | p-value | Var. CM diff / user |
|---:|---|---:|---:|---|---:|---:|
| **9** | 2026-09-28 | 0.10840 | 0.07937 | **+36.57%** [+26.6, +46.5%] | 5.61e-17 | −Rs. 0.77 |
| **10** | 2026-10-05 | 0.10034 | 0.07889 | **+27.19%** [+17.9, +36.5%] | 1.31e-10 | −Rs. 1.18 |
| **11** | 2026-10-12 | 0.09536 | 0.08511 | **+12.05%** [+3.9, +20.2%] | 0.00233 | −Rs. 1.76 |
| **12** | 2026-10-19 | 0.09044 | 0.07904 | **+14.42%** [+5.9, +22.9%] | 0.000379 | −Rs. 1.50 |
| **13** | 2026-10-26 | 0.08830 | 0.08014 | **+10.19%** [+1.9, +18.4%] | 0.0112 | −Rs. 1.65 |
| **14** | 2026-11-02 | 0.09167 | 0.08148 | **+12.51%** [+4.2, +20.8%] | 0.00175 | −Rs. 1.63 |
| **15** | 2026-11-09 | 0.08797 | 0.08186 | **+7.47%** [-0.7, +15.6%] | 0.062 | −Rs. 1.83 |
| **16** | 2026-11-16 | 0.08423 | 0.08425 | **-0.03%** [-7.5, +7.4%] | 0.994 | −Rs. 2.17 |

Trend: **−4.258 pp/week** (`R² = 0.814`, `p = 0.0022`). Early (W9–10) **+31.90%** vs. Late (W13–16) **+7.46%** (`DiD p = 5.9 × 10⁻¹⁴`).

---

## M5 — Live Dashboard

- **Live URL (Streamlit Community Cloud):** https://zippto-night-owl-klclptdiovsfoe95eljrrp.streamlit.app/
- **Source code:** [app.py](app.py) · Data builder: [build_app_data.py](build_app_data.py) · Dependencies: [requirements.txt](requirements.txt) · Compact data: `data/app/` (**2.53 MB**, relative paths).
- **Features:** 2×3 KPI grid (Orders, Gross/Net GMV, AOV, CM/order, Repeat rate, On-time %); filters for Date window, City, Hour band, and Experiment group (with empty-filter protection); live store-cost allocation banner; GMV → CM waterfall; hour-band CM chart; **City → Store drill-down**; weekly experiment lift (95% CI); city break-even chart (@ ₹25 fee); and Q01–Q12 reconciliation tab.

---

## M7 — AI Judgment (from [AI_LOG.md](AI_LOG.md))

- **Where AI helped:** Quickly profiled all 9 raw files to uncover every planted data issue (`legacy_pos` UTC timestamps, trailing-space city variants, duplicates hidden across systems, 6-hour refund offset), generated assertion-checked pipelines (`clean.py`, `queries.sql`, `unit_economics.py`, `experiment.py`, `app.py`), and spotted the novelty fade (`+36.57% → −0.03%`) plus Bengaluru's control-only break-even.
- **How we checked it:** Cross-checked row counts and totals across DuckDB SQL, Python scripts, and `app.py` (exact match to Step 1 checkpoints `102,224` / `3,702` / `316,981` and Step 2 `ANSWERS.md` Q01–Q12 to `< Rs. 0.02`); verified live dashboard against fresh DuckDB SQL; ran sensitivity checks with 22% refund deduction and with order-share store-cost allocation; diagnosed pre-launch imbalance correlation (`r = 0.0023`); tested empty-filter and day-only filter edge cases; and ran a secret/PII scan before pushing.
- **Where AI was wrong (real mistakes caught & fixed):**
  1. **Added a refund deduction not in the official formula:** Earlier versions subtracted `22% × refund_amount` in the main margin formula. During the final audit against `data/raw/cost_sheet.json`, we saw the official formula has **no refund deduction**. We switched every script, query, dashboard, and report to the official formula and kept `−22% × refund_amount` strictly as a sensitivity check.
  2. **Swapped break-even phrasing in Step 3 chat summary:** Line 1 wrote `50.14 needed vs. 32.75 actual`, and the next city bullets flipped silently to `actual vs. needed`. Updated `UNIT_ECONOMICS.md` bullets to label every number explicitly as `actual` or `needed`.
  3. **Empty-filter crash in `app.py` (pandas 3 + PyArrow):** Calling `calc_store_cost_allocation` with empty filter lists threw `TypeError: Can only string multiply by an integer.` on an empty Arrow string Series. Fixed by casting `.astype("float64")`.
  4. **Pre-push privacy & UI catches:** Replaced 18 local Windows paths inside 4 markdown files with relative GitHub links before pushing, changed the Streamlit KPI grid from 1×6 (which truncated values with `...`) to 2×3, and replaced `"faded to zero"` with `"no significant lift by Week 16 (−0.03%, 95% CI −7.5% to +7.4%)"`.
