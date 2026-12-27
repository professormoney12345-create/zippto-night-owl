# AI Judgment Log

Honest log of where AI helped, how I verified its work, and real mistakes or edge cases caught along the way.

## Step 1 — Data Cleaning (`clean.py` & `DATA_QUALITY.md`)

### Where AI helped
- Quickly profiled all 9 files in `data/raw/` and identified every planted issue: mixed UTC/IST timestamps (`legacy_pos` vs `app`), 9 messy city spellings (including trailing spaces on `'bengaluru '` and `'hyderabad '`), duplicate `(order_id, status)` pairs hidden across different formats, QA test orders, and refund rows offset by exactly 6 hours.
- Wrote `clean.py` with built-in assertions (foreign keys, city agreement, duplicate agreement, refund bounds, pre-launch night count = 0, promised minutes by day/night) and generated `data/clean/orders_clean.parquet` plus `data/clean/cleaning_summary.json`.

### How we checked the output
- Re-read `data/clean/orders_clean.parquet` using DuckDB directly to verify row count (`316,981`), unique `order_id` count (`316,981`), zero bad GMV/null `delivered_minutes`, zero pre-launch night orders, and refund totals (`Rs. 3,374,553.45` across `10,005` orders).
- Verified all 3 checkpoint numbers against the brief:
  - UTC rows: `102,224` (exact match)
  - Duplicates removed: `3,702` (exact match)
  - Delivered orders after cleaning: `316,981` (exact match)

### Real mistake / subtle discrepancy caught during Step 1
- **Before-fix UTC flip count shifted by 118 rows (15,602 vs. 15,484):** In our initial exploratory check, we deduplicated `orders.csv` with `keep='first'` in raw CSV order. For the 1,547 duplicate pairs that had one `app` (IST) copy and one `legacy_pos` (UTC) copy, whichever copy happened to appear first determined the "before UTC fix" raw hour. Later in `clean.py`, we deliberately sorted to prefer `app` over `legacy_pos` before deduplicating, which dropped the "flipped day/night" diagnostic count from `15,602` (and `3,438` pre-launch false-night rows) to `15,484` (and `3,413` pre-launch false-night rows). The final cleaned IST timestamps and row counts are 100% identical either way — only the diagnostic "before fix" counter changed. We reported the exact reproducible numbers from `clean.py` in `DATA_QUALITY.md`.
- **Environment check:** The first `pip install` attempt ran inside the sandbox with no internet access and failed to reach `pypi.org`; it succeeded once re-run outside the sandbox.

## Step 2 — 12 Business Questions (`queries.sql`, `run_queries.py`, `ANSWERS.md`)

### Where AI helped
- Wrote all 12 DuckDB SQL queries in `queries.sql` (including `generate_series` cross-joined with night-enabled stores so zero-order store-nights are always included, raw-CSV queries for Q10 and Q11, and a `LEFT JOIN` from all 42,000 assigned users for Q12).
- Built `run_queries.py` to parse and execute `queries.sql` directly as a single source of truth and save `data/clean/answers.json`.

### How we checked the output
- Reconciled totals across queries:
  - Sum of Q02 city orders: `58,749 + 53,326 + 31,009 + 30,642 = 173,726` (matches Q03).
  - Sum of Q07 city night orders: `5,061 + 5,239 + 8,973 + 10,070 = 29,343` (matches Q03, Q06, and Q12 `15,754 + 13,589`).
  - Sum of Q07 city night CM: `−276,700.42 − 280,221.90 − 110,717.87 − 47,252.86 = −714,893.05` (matches Q06).
- Ran a sensitivity check comparing Q06 and Q07 with and without the user's 22% refund margin deduction assumption: neither the negative sign on night CM nor the city ranking changed.

### Real mistake / nuance caught during Step 2
- **PowerShell quoting error on initial inline check:** Running a multi-line DuckDB query inside `python -c "..."` failed in Windows PowerShell 5.1 due to nested quotes and `<` / `*` parsing. Moving the SQL directly into `queries.sql` and executing via `run_queries.py` solved it cleanly.
- **Float formatting on Q12 order counts:** DuckDB returned `15754.0` instead of `15754` for `COALESCE(SUM(u.night_orders), 0)` after the `LEFT JOIN`. Adding `::BIGINT` in `queries.sql` fixed the integer display.

## Step 3 — Unit Economics (`unit_economics.py`, `UNIT_ECONOMICS.md`)

### Where AI helped
- Built `unit_economics.py` to compute step-by-step GMV-to-CM waterfalls by day/night, hour band, city × hour band, individual store, weekly trend, and experiment fee group, plus exact break-even orders per store per night.
- Surfaced the key operational insight: night orders are **variable-margin positive (+Rs. 45.87/order)**, and fixed store cost (`Rs. 70.23/order`) causes **58.9%** of the Day → Night margin gap.

### How we checked the output
- Added strict assertions inside `unit_economics.py` comparing every headline order count, CM/order, and total CM against `data/clean/answers.json` (Step 2 Q06 & Q07). All checks passed with `< Rs. 0.02` rounding tolerance.
- Caught and explicitly warned against a classic beginner trap: **do not** compare *blended* city volume (`44.96` Bengaluru, `40.06` Mumbai) directly against the *Rs. 25-fee* break-even (`~39/store-night`) without first removing the free-delivery order lift (to be checked carefully in Step 4).

## Step 3 Review Fix — Ambiguous Chat Summary Ordering

### Real mistake caught by user
- In the **chat summary** after Step 3, line 1 wrote `50.14 needed vs. 32.75 actual`, and then the next two city lines switched order silently to `44.96 vs. 49.49` and `22.59 vs. 48.81` (`actual vs. needed`). That made the city figures look swapped against the opening line.
- Checked `UNIT_ECONOMICS.md` Section 5 table: every number was in the right column (`Actual orders / store-night` = `32.75 / 44.96 / 40.06 / 22.59 / 23.39`; `Break-even (blended)` = `50.14 / 49.49 / 51.02 / 48.81 / 51.28`), and we updated the text bullets right beneath the table to label every number explicitly as `actual` or `needed` so there is zero ambiguity.

## Step 4 — Experiment Readout (`experiment.py`, `EXPERIMENT.md`)

### Where AI helped
- Built `experiment.py` with SRM check, pre-launch balance tests (Weeks 1–8), 100% fee compliance check, Welch t-tests and two-proportion z-tests with 95% CIs (including delta-method CIs for % lift), weekly novelty tests (slope + early-vs-late DiD), dual store-cost allocation profit comparison, and counterfactual all-Rs.-25 break-even projections with 95% CIs.
- Discovered that free delivery's **+14.85%** 8-week lift completely vanished from **+36.57% (Week 9)** to **−0.03% (Week 16, p = 0.994)**, and proved that **Bengaluru breaks even on control demand alone** (`42.64` vs. `39.10` needed, **+Rs. 46.6k**), while **Mumbai just misses** (`36.70` vs. `39.01`, **−Rs. 30.5k**).

### How we checked the output
- Asserted exact agreement with Step 2 `Q12` (`15,754` FD orders, `13,589` control orders, `+14.85%` lift) and Step 2/3 total night CM (`−Rs. 714,893.05`).
- Diagnosed the two `p < 0.01` pre-launch flags (`pre_launch_conversion p = 0.0017`, `tenure p = 0.0088`) and verified `pre_launch_conversion` has near-zero correlation with night orders (`r = 0.0023`).
- Real quick error fixed: inline Python inspection threw a PowerShell quote-escaping `SyntaxError` on `f'{r[\"treat_rate\"]}'`; re-ran without nested quotes.

## Step 5 — Streamlit Dashboard (`build_app_data.py`, `app.py`, `requirements.txt`)

### Where AI helped
- Created `build_app_data.py` to generate compact, GitHub-friendly files under `data/app/` (**2.53 MB total**), including `orders_slim.parquet` for exact customer-level repeat rates under any filter combination, using relative paths for Streamlit Cloud compatibility.
- Built `app.py` with orders, GMV, AOV, CM/order, repeat rate, and on-time %; filters for city, hour band, week, and experiment group; empty-filter guards; city → store drill-down; waterfall and hour-band charts; weekly experiment lift (with 95% CI novelty fade); city break-even chart; and a Q01–Q12 reconciliation tab.

### How we checked the output
- Ran an automated check against `app.load_data.__wrapped__()` confirming exact matches to `ANSWERS.md`: `316,981` all-16-week orders, night CM/order `−Rs. 24.36` (`−Rs. 714,893.05`), day CM/order `+Rs. 94.88` (`+Rs. 13,699,481.55`), night AOV `Rs. 475.08`, day AOV `Rs. 575.30`, night on-time `80.31%`, day on-time `66.58%`, night repeat `85.72%`, night refund `2.72%`, day refund `1.81%`, and all 4 city night CM/order figures.
- Checked `data/app/orders_slim.parquet` `float32` sums in DuckDB against `answers.json` Q02: `0.00` difference on all 4 cities.

### Real bug caught during Step 5
- **pandas 3 + PyArrow empty-filter crash:** Testing `calc_store_cost_allocation` with all-empty filter lists threw `TypeError: Can only string multiply by an integer.` because `night_stores_df["city"].map({})` returned an empty PyArrow string Series instead of float. Fixed by casting `.astype("float64")` before multiplying.
- **Minor allocation note:** When filtering to a single experiment group across all 4 cities, `app.py` weights each city's `Rs. 515,200` by that city's assigned-user share (`FD = Rs. 1,033,048`, `Ctrl = Rs. 1,027,752`, sum = `Rs. 2,060,800`), whereas Step 4 weighted the global `Rs. 2,060,800` by the global share (`50.23%`, `FD = Rs. 1,035,208.53`, `Ctrl = Rs. 1,025,591.47`, sum = `Rs. 2,060,800`). Both are unbiased and sum to `Rs. 2,060,800`; city-level weighting is slightly cleaner for city slices.

## GitHub Prep — Security & Privacy Scan

### Real issue caught and fixed
- A pre-push scan found **0 passwords, API keys, emails, or phone numbers**, **but** caught **18 local Windows paths** (`file:///c:/Users/...`) inside `ANSWERS.md` (8), `DATA_QUALITY.md` (3), `EXPERIMENT.md` (2), and `UNIT_ECONOMICS.md` (5). Replaced all 18 with clean relative links so no local username/folder path is leaked and every link works on GitHub.

## Final Audit Revision — Switched Main Margin Formula to Official `cost_sheet.json`

### Real mistake / discrepancy caught
- Earlier in Steps 2–6, we used a custom assumption subtracting **`22% × refund_amount`** from contribution margin as the *main* formula. During the final read-only audit against `data/raw/cost_sheet.json`, we confirmed the official formula is literally: **`Net revenue = 22% of (GMV − discount) + delivery fee`** with **no refund deduction** (only rider cost, packaging cost, and night store cost are subtracted).
- **Fix:** Switched the main formula across `queries.sql`, `run_queries.py`, `unit_economics.py`, `experiment.py`, `app.py`, `ANSWERS.md`, `UNIT_ECONOMICS.md`, `EXPERIMENT.md`, `README.md`, and `REPORT.md` to the official `cost_sheet.json` formula, keeping `−22% × refund_amount` strictly as a **sensitivity check**. Re-ran the full pipeline and reconciled all outputs.
- **Additional audit fixes applied at the same time:**
  - Changed dashboard KPIs in `app.py` from 1 row of 6 columns (which truncated visually with `...` on Streamlit Cloud) to **2 rows of 3 columns**, made the Tab 3 Bengaluru card dynamic, and confirmed `Q07` formats with `₹` via `fmt_inr_signed`.
  - Replaced `"faded to zero"` in `REPORT.md` with `"no significant lift by Week 16 (−0.03%, 95% CI −7.5% to +7.4%)"`.
  - Added a footnote explaining why the 4 city-level all-Rs.-25 projections sum to `−Rs. 368,029` rather than the pooled all-city projection `−Rs. 368,266` (`Rs. 237` difference from city-specific vs. pooled control scaling factors).
  - Added the direct CloudFront dataset download URL to `README.md`.
