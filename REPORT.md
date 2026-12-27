# Zippto Night Owl — Final Analysis Report

**Dataset:** 16 weeks (`3 August – 22 November 2026 IST`; night delivery launched Week 9 on `28 September 2026 IST`)  
**Live dashboard (M5):** https://zippto-night-owl-klclptdiovsfoe95eljrrp.streamlit.app/  
**Public GitHub repo:** https://github.com/professormoney12345-create/zippto-night-owl  

---

## M6 — 1-Page CFO Memo

> **TO:** Chief Financial Officer, Zippto  
> **FROM:** Data Analytics Team  
> **DATE:** 27 December 2026  
> **SUBJECT:** Recommendation — End Free Night Delivery; Keep Bengaluru, Trial Mumbai, Pause Gurugram & Hyderabad  

### Decision
**Stop free night delivery immediately, charge Rs. 25 across all active night orders, keep night delivery open in Bengaluru, run a short 4-week trial in Mumbai, and pause Gurugram and Hyderabad.**

Every piece of this decision matches the data (we do not disagree with any part of it). *Important note: all city-level profit figures below for "everyone pays Rs. 25" are **projections** made by scaling the control group up to 100% of users — not guaranteed outcomes.*

### 3 Pieces of Evidence

1. **Free delivery burns cash and its order lift disappeared by Week 16.**  
   Over the 8 weeks since launch, waiving the Rs. 25 fee lifted night orders by **+14.85%** (`0.7467` vs. `0.6501` orders per assigned user, `p = 1.66 × 10⁻¹⁰`), purely from existing night buyers ordering more often — not from new night customers (`+0.35 pp` conversion, `p = 0.377`). Giving up Rs. 25/order slashed variable margin per order by **41.77%** (Rs. 34.43 vs. Rs. 59.13), losing **Rs. 12.73 more per assigned user** on night profit (`−Rs. 23.36` vs. `−Rs. 10.62`, 95% CI `[−14.35, −11.12]`, `p = 7.3 × 10⁻⁵⁴`) and **−Rs. 7.75/user** across day + night combined (`p = 0.014`). Worse, the lift was a classic launch rush: **+36.57% in Week 9** (`p = 5.6 × 10⁻¹⁷`), falling **−4.26 pp/week** (`p = 0.0022`) to **−0.03% in Week 16** (`p = 0.994`).

2. **Fixed store rent — not broken order economics — drives the night loss.**  
   Each night order *already* makes **+Rs. 45.87** blended variable margin (**+Rs. 59.13** with the Rs. 25 fee). The reason night loses **−Rs. 24.36/order** (**−Rs. 714,893.05** over 8 weeks) is the fixed **Rs. 2,300/store/night** cost (`16 stores × 56 nights = Rs. 2,060,800`, or **Rs. 70.23/night order**), which accounts for **58.9%** of the Day → Night margin gap (`+Rs. 94.88 → −Rs. 24.36`), ahead of higher rider pay (**−Rs. 23.19**) and smaller baskets (**−Rs. 21.85** net of discount). At a Rs. 25 fee, each store needs **~38.9 orders/night** to break even.

3. **City projections at Rs. 25 fee separate winners from heavy cash drains.**  
   Scaling the control group (who actually paid Rs. 25) to 100% of users gives these **8-week projections**:

   | City | Projected orders / store-night [95% CI] | Needed for BE | Projected 8-wk profit (Rs.) | Call |
   |---|---:|---:|---:|---|
   | **Bengaluru** | **42.64** [40.44, 44.85] | 39.10 | **+46,640** *(+Rs. 4.88/order)* | **Keep open** (even lower CI clears BE) |
   | **Mumbai** | **36.70** [34.66, 38.74] | 39.01 | **−30,530** *(−Rs. 3.71/order)* | **Short 4-wk trial** (2.31 short; rose from 36.09 in W9–12 to 37.30 in W13–16; −Rs. 0.74/order without 22% refund assumption) |
   | **Hyderabad** | **21.47** [19.93, 23.01] | 37.64 | **−221,347** *(−Rs. 46.02/order)* | **Pause** (57.0% of BE) |
   | **Gurugram** | **21.10** [19.57, 22.63] | 39.62 | **−240,784** *(−Rs. 50.94/order)* | **Pause** (53.3% of BE) |

   Together, Gurugram and Hyderabad represent **−Rs. 462,132** in projected 8-week losses — **more than 100%** of the all-4-cities projected loss (**−Rs. 446,229**). Following this plan gives a projected **+Rs. 16,110** combined 8-week profit across Bengaluru + Mumbai — a **Rs. 731,003** improvement vs. the current **−Rs. 714,893** loss (and **~Rs. 997k** better than extending free delivery to everyone, projected at **−Rs. 981,061**).

### Key Risks & Mitigations
- **Price-switch churn:** Users who saw Rs. 0 for 8 weeks may temporarily order less when moved to Rs. 25. *Mitigation:* monitor Bengaluru and Mumbai weekly for 4 weeks; only pause Mumbai if volume stalls below ~39/store-night.
- **Small pre-launch imbalance:** `free_delivery` had `+1.05 pp` higher pre-launch conversion (`p = 0.0017`, mostly Bengaluru `+1.94 pp`, `p = 0.0008`). Check showed zero correlation with night orders (`r = 0.0023`), so it does not explain the lift or profit loss.
- **Short horizon & seasonality:** The 8-week test ran Oct–Nov (incl. festive weeks) and cannot measure 6–12 month retention.
- **Model & margin assumptions:** Profit assumes **22% of refunded GMV** is lost from margin, fixed step-function store/rider costs, and no household spillover between accounts (SUTVA).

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

**Formula (same across Steps 2–6):**  
`Net revenue = 22% × (GMV − discount) + delivery fee`  
`Variable CM = Net revenue − 22% × refund_amount (user assumption) − rider cost (IST hour) − Rs. 7 packaging`  
`Contribution margin (CM) = Variable CM − fixed night store cost (Rs. 2,300 × 16 stores × 56 nights = Rs. 2,060,800)`

### By hour band (since launch, all cities; `04–05 IST` closed = 0 orders)

| Hour band | Orders | GMV | Disc. | Goods Margin | Fee | Net Rev. | 22% Ref. | Rider | Pack. | Var. CM | Store Cost | **CM / order** | **Total CM (Rs.)** | Avg. min | On-time % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **00–03 Night** *(15m)* | 29,343 | 475.08 | 10.84 | 102.13 | 11.58 | 113.71 | 2.84 | 58.00 | 7.00 | +45.87 | 70.23 | **−24.36** | **−714,893.05** | 12.51 | 80.31% |
| **06–11 Morning** *(10m)* | 30,545 | 573.51 | 11.63 | 123.61 | 15.00 | 138.61 | 2.37 | 34.00 | 7.00 | +95.25 | 0.00 | **+95.25** | **+2,909,276.88** | 9.12 | 66.46% |
| **12–17 Afternoon** *(10m)* | 49,634 | 577.25 | 11.72 | 124.42 | 15.00 | 139.42 | 2.27 | 34.00 | 7.00 | +96.14 | 0.00 | **+96.14** | **+4,772,017.49** | 9.10 | 66.91% |
| **18–21 Evening** *(10m)* | 49,548 | 574.40 | 11.78 | 123.77 | 15.00 | 138.77 | 2.25 | 34.00 | 7.00 | +95.53 | 0.00 | **+95.53** | **+4,733,085.19** | 9.15 | 66.11% |
| **22–23 Late Eve** *(10m)* | 14,656 | 575.48 | 11.74 | 124.02 | 15.00 | 139.02 | 2.34 | 42.00 | 7.00 | +87.68 | 0.00 | **+87.68** | **+1,285,102.00** | 9.09 | 67.34% |

*Promise nuance:* Night has a **15-minute promise** while day has a **10-minute promise**. Higher night on-time % (**80.31%** vs. **66.58%**) hides that night deliveries take **3.39 min longer on average** (**12.51 min** vs. **9.12 min**).

### Night CM & Break-Even by City (since launch; 224 store-nights / Rs. 515,200 per city)

| City | Night Orders | Orders / store-night (actual) | Var. CM / order | Store Cost / order | **CM / order** | **Total Night CM (Rs.)** | BE needed (blended) | BE needed (@ Rs. 25 fee) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Hyderabad** | 5,061 | 22.59 | +47.12 | 101.80 | **−54.67** | −276,700.42 | 48.81 | 37.64 |
| **Gurugram** | 5,239 | 23.39 | +44.85 | 98.34 | **−53.49** | −280,221.90 | 51.28 | 39.62 |
| **Mumbai** | 8,973 | 40.06 | +45.08 | 57.42 | **−12.34** | −110,717.87 | 51.02 | 39.01 |
| **Bengaluru** | 10,070 | 44.96 | +46.47 | 51.16 | **−4.69** | −47,252.86 | 49.49 | 39.10 |

**Day (+Rs. 94.88) → Night (−Rs. 24.36) bridge (−Rs. 119.25/order):** Fixed night store cost **−Rs. 70.23** (58.9%) · Rider cost **−Rs. 23.19** (19.4%) · Lower AOV net of discount **−Rs. 21.85** (18.3%) · Blended fee drop from free delivery **−Rs. 3.42** (2.9%; Rs. 393,850 waived vs. Rs. 25 on all night orders) · Higher refund loss **−Rs. 0.55** (0.5%).

---

## M3 — All 12 Business Questions & Queries

Full file with multi-CTE SQL: [ANSWERS.md](ANSWERS.md) · Executable SQL: [queries.sql](queries.sql) · Runner: [run_queries.py](run_queries.py)

| # | Question | Answer | DuckDB SQL Summary |
|---|---|---|---|
| **Q01** | Delivered orders after cleaning (all 16 weeks) | **316,981** | `SELECT COUNT(*) FROM read_parquet('data/clean/orders_clean.parquet');` |
| **Q02** | Net GMV by city since launch, ranked | **1. Bengaluru:** Rs. 32,123,771.74<br>**2. Mumbai:** Rs. 29,164,027.49<br>**3. Gurugram:** Rs. 17,017,372.66<br>**4. Hyderabad:** Rs. 16,815,852.52 | `SELECT ROW_NUMBER() OVER (ORDER BY SUM(gmv-refund_amount) DESC), city, ROUND(SUM(gmv-refund_amount),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch GROUP BY city;` |
| **Q03** | Share of orders since launch that are night (%) | **16.89%** (`29,343 / 173,726`) | `SELECT ROUND(100.0*COUNT(*) FILTER (WHERE is_night)/COUNT(*),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch;` |
| **Q04** | AOV (GMV) night / day since launch | **Night:** Rs. 475.08 · **Day:** Rs. 575.30 | `SELECT day_part, ROUND(AVG(gmv),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch GROUP BY day_part;` |
| **Q05** | On-time % night / day since launch | **Night:** **80.31%** (15m) · **Day:** **66.58%** (10m) | `SELECT day_part, ROUND(100.0*COUNT(*) FILTER (WHERE delivered_minutes<=promised_minutes)/COUNT(*),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch GROUP BY day_part;` |
| **Q06** | CM per order night / day *(incl. 22% refund assumption; 16×56=896 store-nights)* | **Night:** **−Rs. 24.36** (−Rs. 714,893.05)<br>**Day:** **+Rs. 94.88** (+Rs. 13,699,481.55) | Cross-joins `generate_series('2026-09-28','2026-11-22')` × night-enabled stores (`queries.sql`, **Q06**). *Without 22% refund adj.: −Rs. 21.52 night / +Rs. 97.17 day.* |
| **Q07** | City with most negative CM per night order | **Hyderabad: −Rs. 54.67/order** | Same formula grouped by city (`queries.sql`, **Q07**). *Without 22% refund adj.: Hyderabad still worst at −Rs. 52.14.* |
| **Q08** | Night repeat rate (2+ night orders since launch) | **85.72%** (`7,687 / 8,968`) | `WITH c AS (SELECT customer_id, COUNT(*) n FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch AND is_night GROUP BY 1) SELECT ROUND(100.0*COUNT(*) FILTER (WHERE n>=2)/COUNT(*),2) FROM c;` |
| **Q09** | Refund rate (refunded GMV % of GMV) | **Night:** **2.72%** · **Day:** **1.81%** | `SELECT day_part, ROUND(100.0*SUM(refund_amount)/SUM(gmv),2) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch GROUP BY day_part;` |
| **Q10** | Duplicate order rows removed *(raw)* | **3,702** | `SELECT COUNT(*)-COUNT(DISTINCT (order_id, status)) FROM read_csv('data/raw/orders.csv', ...);` |
| **Q11** | Raw rows with UTC timestamps *(raw)* | **102,224** (`30.04%`) | `SELECT COUNT(*) FILTER (WHERE RIGHT(created_at,1)='Z') FROM read_csv('data/raw/orders.csv', ...);` |
| **Q12** | Experiment night orders/user & % lift | **FD:** `0.746706` (`15,754/21,098`) · **Ctrl:** `0.650129` (`13,589/20,902`) · **+14.85%** | `LEFT JOIN` from all 42,000 assigned users in `experiment_assignment.csv` to night orders (`queries.sql`, **Q12**). |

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
| Night variable CM / order (order level) | Rs. 34.43 | Rs. 59.13 | −Rs. 24.70 [−25.86, −23.54] | **−41.77%** | < 10⁻¹⁰⁰ |
| Night profit / user *(shared Rs. 49.07 store cost)* | −Rs. 23.36 | −Rs. 10.62 | **−Rs. 12.73** [−14.35, −11.12] | — | **7.31 × 10⁻⁵⁴** |
| Day orders / assigned user (`n = 42k`) | 3.4539 | 3.4213 | +0.0326 [−0.0260, +0.0912] | +0.95% | 0.2752 |
| Total profit / user (day + night) | Rs. 305.30 | Rs. 313.05 | **−Rs. 7.75** [−13.93, −1.57] | −2.48% | **0.0140** |

*(Order-share store-cost allocation sensitivity gives an even wider gap: `−Rs. 26.73/user` FD vs. `−Rs. 7.22/user` control.)*

### Weekly novelty effect (Weeks 9–16)

| Week | Start | FD / user | Ctrl / user | **% Lift [95% CI]** | p-value | Var. CM diff / user |
|---:|---|---:|---:|---|---:|---:|
| **9** | 2026-09-28 | 0.10840 | 0.07937 | **+36.57%** [+26.6, +46.5%] | 5.6 × 10⁻¹⁷ | −Rs. 0.84 |
| **10** | 2026-10-05 | 0.10034 | 0.07889 | **+27.19%** [+17.9, +36.5%] | 1.3 × 10⁻¹⁰ | −Rs. 1.26 |
| **11** | 2026-10-12 | 0.09536 | 0.08511 | **+12.05%** [+3.9, +20.3%] | 0.0023 | −Rs. 1.78 |
| **12** | 2026-10-19 | 0.09044 | 0.07904 | **+14.42%** [+5.9, +22.9%] | 0.0004 | −Rs. 1.59 |
| **13** | 2026-10-26 | 0.08830 | 0.08014 | **+10.19%** [+1.9, +18.5%] | 0.0112 | −Rs. 1.71 |
| **14** | 2026-11-02 | 0.09167 | 0.08148 | **+12.51%** [+4.2, +20.8%] | 0.0017 | −Rs. 1.63 |
| **15** | 2026-11-09 | 0.08797 | 0.08186 | **+7.47%** [−0.7, +15.6%] | 0.0620 | −Rs. 1.78 |
| **16** | 2026-11-16 | 0.08423 | 0.08425 | **−0.03%** [−7.5, +7.4%] | 0.9940 | −Rs. 2.15 |

Trend: **−4.258 pp/week** (`R² = 0.814`, `p = 0.0022`). Early (W9–10) **+31.90%** vs. Late (W13–16) **+7.46%** (`DiD p = 5.9 × 10⁻¹⁴`).

---

## M5 — Live Dashboard

- **Live URL (Streamlit Community Cloud):** https://zippto-night-owl-klclptdiovsfoe95eljrrp.streamlit.app/
- **Source code:** [app.py](app.py) · Data builder: [build_app_data.py](build_app_data.py) · Dependencies: [requirements.txt](requirements.txt) · Compact data: `data/app/` (**2.53 MB**, relative paths).
- **Features:** Orders, Gross/Net GMV, AOV, CM/order, Repeat rate (exact customer-level `2+` orders), and On-time %; filters for Date window, City, Hour band, and Experiment group (with empty-filter protection); live store-cost allocation banner; GMV → CM waterfall; hour-band CM chart; **City → Store drill-down**; weekly experiment lift (95% CI); city break-even chart (@ ₹25 fee); and Q01–Q12 reconciliation tab.

---

## M7 — AI Judgment (from [AI_LOG.md](AI_LOG.md))

- **Where AI helped:** Quickly profiled all 9 raw files to uncover every planted data issue (`legacy_pos` UTC timestamps, trailing-space city variants, duplicates hidden across systems, 6-hour refund offset), generated assertion-checked pipelines (`clean.py`, `queries.sql`, `unit_economics.py`, `experiment.py`, `app.py`), and spotted the novelty fade (`+36.57% → −0.03%`) plus Bengaluru's control-only break-even.
- **How we checked it:** Cross-checked row counts and totals across DuckDB SQL, Python scripts, and `app.py` (exact match to Step 1 checkpoints `102,224` / `3,702` / `316,981` and Step 2 `ANSWERS.md` Q01–Q12 to `< Rs. 0.02`); ran sensitivity checks without the 22% refund assumption and with order-share store-cost allocation; diagnosed pre-launch imbalance correlation (`r = 0.0023`); tested empty-filter and day-only filter edge cases in `app.py`; and ran a secret/PII scan before pushing.
- **Where AI was wrong (real mistakes caught & fixed):**
  1. **Swapped break-even phrasing in Step 3 chat summary:** Line 1 wrote `50.14 needed vs. 32.75 actual`, and the next city bullets flipped silently to `actual vs. needed` (`44.96 vs. 49.49`, etc.). The `UNIT_ECONOMICS.md` table columns were accurate, so we updated the text bullets to label every number explicitly as `actual` or `needed` and logged it.
  2. **Empty-filter crash in `app.py` (pandas 3 + PyArrow):** Calling `calc_store_cost_allocation` with empty filter lists threw `TypeError: Can only string multiply by an integer.` on an empty Arrow string Series. Fixed by casting `.astype("float64")` before multiplying.
  3. **18 local Windows paths caught before push:** Our pre-push privacy scan caught `file:///c:/Users/...` links inside 4 markdown reports; all 18 were replaced with clean relative GitHub links.
  4. **Minor earlier catches:** Initial raw-order diagnostic flip counter shifted by 118 rows (`15,602 → 15,484`) when `clean.py` sorted to prefer `app` over `legacy_pos` (final IST data identical); PowerShell quoting broke an inline DuckDB check (moved SQL into `queries.sql`); Q12 float display fixed with `::BIGINT`.
