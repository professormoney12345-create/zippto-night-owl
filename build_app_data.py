"""Build compact, GitHub-friendly data files under data/app/ for app.py.

Using data/app/ keeps Streamlit Cloud fast and fully self-contained with
relative paths (no dependency on the 37 MB raw orders.csv).

Run from the project root:
    python build_app_data.py
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import duckdb

APP_DATA_DIR = Path("data/app")

HOUR_BAND_CASE = """
CASE
    WHEN o.hour_ist BETWEEN 0 AND 3 THEN '00-03 Night'
    WHEN o.hour_ist BETWEEN 4 AND 5 THEN '04-05 Closed'
    WHEN o.hour_ist BETWEEN 6 AND 11 THEN '06-11 Morning'
    WHEN o.hour_ist BETWEEN 12 AND 17 THEN '12-17 Afternoon'
    WHEN o.hour_ist BETWEEN 18 AND 21 THEN '18-21 Evening'
    WHEN o.hour_ist BETWEEN 22 AND 23 THEN '22-23 Late Eve'
END
"""


def main() -> None:
    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()

    # 1. Slim orders parquet (exact customer-level repeat rate for any filter combo)
    slim_path = APP_DATA_DIR / "orders_slim.parquet"
    con.execute(
        f"""
        COPY (
            SELECT
                CAST(SUBSTRING(o.customer_id, 2) AS INTEGER) AS customer_num,
                o.city,
                o.store_id,
                CAST(o.week_num AS TINYINT) AS week_num,
                o.since_launch,
                o.is_night,
                {HOUR_BAND_CASE} AS hour_band,
                e.experiment_group,
                CAST(o.gmv AS FLOAT) AS gmv,
                CAST(o.discount AS FLOAT) AS discount,
                CAST(o.delivery_fee AS FLOAT) AS delivery_fee,
                CAST(o.refund_amount AS FLOAT) AS refund_amount,
                CAST(r.rider_cost_per_order AS TINYINT) AS rider_cost,
                CAST(o.promised_minutes AS TINYINT) AS promised_minutes,
                CAST(o.delivered_minutes AS FLOAT) AS delivered_minutes,
                o.is_on_time
            FROM read_parquet('data/clean/orders_clean.parquet') o
            JOIN read_csv_auto('data/raw/cost_rider_by_hour.csv') r
              ON o.hour_ist = r.hour
            JOIN read_csv_auto('data/raw/experiment_assignment.csv') e
              ON o.customer_id = e.customer_id
        ) TO '{slim_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD, COMPRESSION_LEVEL 9);
        """
    )

    # 2. Compact stores metadata + assigned user counts per (city, experiment_group)
    shutil.copy2("data/raw/stores.csv", APP_DATA_DIR / "stores.csv")

    user_counts_df = con.execute(
        """
        SELECT
            c.city,
            e.experiment_group,
            COUNT(*) AS assigned_users
        FROM read_csv_auto('data/raw/experiment_assignment.csv') e
        JOIN read_csv_auto('data/raw/customers.csv') c
          ON e.customer_id = c.customer_id
        GROUP BY c.city, e.experiment_group
        ORDER BY c.city, e.experiment_group
        """
    ).fetchdf()
    user_counts_df.to_csv(APP_DATA_DIR / "user_counts.csv", index=False)

    # 3. Copy compact summary JSONs for experiment & reference checks
    for fname in ["answers.json", "experiment.json", "unit_economics.json", "cleaning_summary.json"]:
        src = Path("data/clean") / fname
        if src.exists():
            shutil.copy2(src, APP_DATA_DIR / fname)

    # Print sizes so we confirm everything is tiny for GitHub
    print("=== data/app/ contents ===")
    total_bytes = 0
    for p in sorted(APP_DATA_DIR.iterdir()):
        sz = os.path.getsize(p)
        total_bytes += sz
        print(f"  {p.name:28s} {sz / 1024:8.1f} KB")
    print(f"  TOTAL:                       {total_bytes / (1024 * 1024):8.2f} MB")

    # Sanity check: row count matches clean parquet
    cnt = int(con.execute(f"SELECT COUNT(*) FROM read_parquet('{slim_path.as_posix()}')").fetchone()[0])
    assert cnt == 316981, f"Expected 316981 rows, got {cnt}"
    print(f"Verified orders_slim.parquet row count: {cnt:,}")


if __name__ == "__main__":
    main()
