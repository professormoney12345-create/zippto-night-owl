# Zippto Night Owl — Night Delivery Profitability & Experiment Analysis

Data analysis, DuckDB SQL queries, unit economics, A/B experiment readout, and interactive Streamlit dashboard evaluating Zippto's midnight-to-4 AM delivery launch across Bengaluru, Mumbai, Gurugram, and Hyderabad (16 weeks: 3 August – 22 November 2026 IST; night delivery launched Week 9 on 28 September 2026).

> **Note:** Raw data (`data/raw/`) is excluded via `.gitignore`. All scripts, SQL queries, markdown reports, and compact dashboard data (`data/app/`, 2.53 MB) are included.

## Headline Findings

1. **Data quality fixed (`clean.py` → `DATA_QUALITY.md`):**
   - `340,249` raw rows cleaned to **`316,981` delivered orders** (all 16 weeks).
   - Fixed **`102,224` UTC timestamps** (all `legacy_pos`), **`102,359` messy city spellings** (incl. trailing spaces), **`3,702` duplicate rows** on `(order_id, status)`, **`900` unique test orders** (`917` raw), **`10,005` refund rows** (each stamped 6 hours after the original order), and removed **`8,661` cancelled orders**.
2. **Unit economics (`unit_economics.py` → `UNIT_ECONOMICS.md`):**
   - Official `cost_sheet.json` formula (no refund deduction; 22% refund deduction kept only as a sensitivity check).
   - Night orders are **variable-margin positive** (**+₹48.71/order** blended; **+₹61.99** with ₹25 fee; **+₹37.26** with free delivery).
   - After fixed night store cost (**`16 stores × 56 nights × ₹2,300 = ₹2,060,800`**, or **₹70.23/night order**), night loses **−₹21.52/order** (**−₹631,513.43** total over 8 weeks). Day earns **+₹97.17/order** (**+₹14,030,313.76** total).
   - Worst night city per order: **Hyderabad (−₹52.14/order)**, followed by Gurugram (−₹50.65), Mumbai (−₹9.41), and Bengaluru (−₹1.77).
3. **Free-delivery experiment (`experiment.py` → `EXPERIMENT.md`):**
   - Overall 8-week lift: **+14.85%** night orders per assigned user (`0.7467` vs. `0.6501`, `p = 1.66 × 10⁻¹⁰`), driven mainly by higher frequency (`+0.35 pp` conversion, `p = 0.377`).
   - **Strong novelty effect:** lift fell from **+36.57% in Week 9** (`p = 5.6 × 10⁻¹⁷`) to **no significant lift by Week 16 (−0.03%, 95% CI −7.5% to +7.4%, `p = 0.994`)**, declining **−4.26 pp/week** (`p = 0.0022`).
   - **Profit impact:** free delivery **lost ₹12.48 more per assigned user** on night profit (`−₹21.25` vs. `−₹8.77`, `p = 5.5 × 10⁻⁴⁸`) and **−₹7.47/user** across day + night (`p = 0.020`).
   - **If everyone pays the ₹25 fee** (control scaled to 100% of users): **Bengaluru breaks even** (`42.64` projected orders/store-night vs. `37.20` needed, **+₹75,430** 8-week profit), **Mumbai just misses** (`36.70` vs. `37.14`, **−₹6,086** — 0.44 orders/store-night short, 95% CI crosses zero!), and **Gurugram/Hyderabad lose heavily**. Overall pooled projection is **−₹368,266** vs. **−₹892,316** under all free delivery.

## Repository Structure

| File / Folder | Purpose |
|---|---|
| `app.py` | Interactive Streamlit dashboard (KPIs, filters, city → store drill-down, waterfall, experiment lift, break-even, Q01–Q12 check) |
| `requirements.txt` | Python dependencies for running locally and deploying on Streamlit Community Cloud |
| `data/app/` | Compact, self-contained dashboard data (**2.53 MB** total, relative paths) |
| `clean.py` | Step 1 cleaning pipeline (`data/raw/orders.csv` → `data/clean/orders_clean.parquet`) |
| `queries.sql` | All 12 DuckDB SQL queries (`Q10` & `Q11` run directly on raw CSV) |
| `run_queries.py` | Executes `queries.sql` and saves `data/clean/answers.json` |
| `unit_economics.py` | Step 3 unit economics & break-even script |
| `experiment.py` | Step 4 randomisation, significance, novelty & counterfactual script |
| `build_app_data.py` | Builds compact `data/app/` files from cleaned outputs |
| `BRIEF.md` | Original contest brief |
| `REPORT.md` | **Final report covering M1–M7**, including the 1-page CFO memo |
| `DATA_QUALITY.md` | Step 1 before/after data quality audit |
| `ANSWERS.md` | Step 2 answer table for all 12 business questions with SQL & plain-English formulas |
| `UNIT_ECONOMICS.md` | Step 3 step-by-step GMV → CM analysis & break-even |
| `EXPERIMENT.md` | Step 4 free-delivery experiment readout & honest risks |
| `AI_LOG.md` | Honest log of AI help, checks, and real mistakes caught |

## Run the Dashboard Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

*(On Windows if `streamlit` is not on `PATH`, run `python -m streamlit run app.py`.)*

## Reproduce Full Pipeline from Raw Data

1. Download the dataset directly from https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip (also linked in [BRIEF.md](BRIEF.md)) and extract all 9 files into `data/raw/`.
2. Run in order:
   ```bash
   python clean.py
   python run_queries.py
   python unit_economics.py
   python experiment.py
   python build_app_data.py
   ```

## Margin Formula (Official `cost_sheet.json`)
- `Net revenue = 22% × (GMV − discount) + delivery fee`
- **No refund deduction** in the official main formula (`22% × refund_amount` is kept only as a sensitivity check in `ANSWERS.md` and `UNIT_ECONOMICS.md`).
- Rider cost joined on IST order hour from `cost_rider_by_hour.csv`; packaging cost = `₹7.00/order`; night store cost = `₹2,300` per night-enabled store per night since launch (`16 × 56 = 896` store-nights = `₹2,060,800`).
- Note: Night (`00–03 IST`) has a **15-min promise**; day (`06–23 IST`) has a **10-min promise**.

## Deployment
- **Streamlit Community Cloud:** Main file path `app.py` (uses relative paths under `data/app/`).
- **Live dashboard URL:** https://zippto-night-owl-klclptdiovsfoe95eljrrp.streamlit.app/
