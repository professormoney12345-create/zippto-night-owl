# Zippto Night Owl — Night Delivery Profitability & Experiment Analysis

Data analysis, DuckDB SQL queries, unit economics, A/B experiment readout, and interactive Streamlit dashboard evaluating Zippto's midnight-to-4 AM delivery launch across Bengaluru, Mumbai, Gurugram, and Hyderabad (16 weeks: 3 August – 22 November 2026 IST; night delivery launched Week 9 on 28 September 2026).

> **Note:** Raw data (`data/raw/`) is excluded via `.gitignore`. All scripts, SQL queries, markdown reports, and compact dashboard data (`data/app/`, 2.53 MB) are included.

## Headline Findings

1. **Data quality fixed (`clean.py` → `DATA_QUALITY.md`):**
   - `340,249` raw rows cleaned to **`316,981` delivered orders** (all 16 weeks).
   - Fixed **`102,224` UTC timestamps** (all `legacy_pos`), **`102,359` messy city spellings** (incl. trailing spaces), **`3,702` duplicate rows** on `(order_id, status)`, **`900` unique test orders** (`917` raw), **`10,005` refund rows** (each stamped 6 hours after the original order), and removed **`8,661` cancelled orders**.
2. **Unit economics (`unit_economics.py` → `UNIT_ECONOMICS.md`):**
   - Night orders are **variable-margin positive** (**+₹45.87/order** blended; **+₹59.13** with ₹25 fee; **+₹34.43** with free delivery).
   - After fixed night store cost (**`16 stores × 56 nights × ₹2,300 = ₹2,060,800`**, or **₹70.23/night order**), night loses **−₹24.36/order** (**−₹714,893.05** total over 8 weeks). Day earns **+₹94.88/order** (**+₹13,699,481.55** total).
   - Worst night city per order: **Hyderabad (−₹54.67/order)**, followed by Gurugram (−₹53.49), Mumbai (−₹12.34), and Bengaluru (−₹4.69).
3. **Free-delivery experiment (`experiment.py` → `EXPERIMENT.md`):**
   - Overall 8-week lift: **+14.85%** night orders per assigned user (`0.7467` vs. `0.6501`, `p = 1.66 × 10⁻¹⁰`), driven by higher frequency—not new night buyers (`+0.35 pp` conversion, `p = 0.377`).
   - **Strong novelty effect:** lift fell from **+36.57% in Week 9** (`p = 5.6 × 10⁻¹⁷`) to **−0.03% in Week 16** (`p = 0.994`), declining **−4.26 pp/week** (`p = 0.0022`).
   - **Profit impact:** free delivery **lost ₹12.73 more per assigned user** on night profit (`−₹23.36` vs. `−₹10.62`, `p = 7.3 × 10⁻⁵⁴`) and **−₹7.75/user** across day + night (`p = 0.014`).
   - **If everyone pays the ₹25 fee** (control scaled to 100% of users): **Bengaluru breaks even** (`42.64` projected orders/store-night vs. `39.10` needed, **+₹46,640** 8-week profit), **Mumbai just misses** (`36.70` vs. `39.01`, **−₹30,530**), and **Gurugram/Hyderabad lose heavily**. Overall night would lose **−₹446,229** vs. **−₹981,061** under all free delivery.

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

1. Download the dataset linked in [BRIEF.md](BRIEF.md) and extract all 9 files into `data/raw/`.
2. Run in order:
   ```bash
   python clean.py
   python run_queries.py
   python unit_economics.py
   python experiment.py
   python build_app_data.py
   ```

## Margin Assumptions
- `Net revenue = 22% × (GMV − discount) + delivery fee`
- **User assumption:** subtract `22% × refund_amount` from margin (sensitivity without this deduction is shown in `ANSWERS.md`).
- Rider cost joined on IST order hour from `cost_rider_by_hour.csv`; packaging cost = `₹7.00/order`; night store cost = `₹2,300` per night-enabled store per night since launch (`16 × 56 = 896` store-nights = `₹2,060,800`).
- Note: Night (`00–03 IST`) has a **15-min promise**; day (`06–23 IST`) has a **10-min promise**.

## Deployment
- **Streamlit Community Cloud:** Main file path `app.py` (uses relative paths under `data/app/`).
- **Live dashboard URL:** https://zippto-night-owl-klclptdiovsfoe95eljrrp.streamlit.app/
