"""Step 2: Run all 12 business-question queries in queries.sql using DuckDB.

Prints readable tables for every question, runs extra verification checks
(store-nights with zero orders and margin sensitivity without the 22% refund
margin deduction), and saves the structured output to data/clean/answers.json.

Run from the project root:
    python run_queries.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb

SQL_PATH = Path("queries.sql")
OUT_PATH = Path("data/clean/answers.json")

SECTION_PATTERN = re.compile(r"^--\s*===\s*(Q\d+):\s*(.*?)\s*===$", re.MULTILINE)


def parse_queries(sql_text: str) -> list[tuple[str, str, str]]:
    """Split queries.sql into (query_id, title, sql) tuples."""
    matches = list(SECTION_PATTERN.finditer(sql_text))
    if len(matches) != 12:
        raise ValueError(f"Expected 12 queries in {SQL_PATH}, found {len(matches)}.")

    queries: list[tuple[str, str, str]] = []
    for idx, match in enumerate(matches):
        qid = match.group(1)
        title = match.group(2)
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(sql_text)
        sql = sql_text[start:end].strip().rstrip(";").strip()
        queries.append((qid, title, sql))
    return queries


def main() -> None:
    sql_text = SQL_PATH.read_text(encoding="utf-8")
    queries = parse_queries(sql_text)

    con = duckdb.connect()
    results: dict[str, dict] = {}

    for qid, title, sql in queries:
        df = con.execute(sql).fetchdf()
        print(f"\n=== {qid}: {title} ===")
        print(df.to_string(index=False))
        results[qid] = {
            "title": title,
            "sql": sql,
            "rows": json.loads(df.to_json(orient="records")),
        }

    # Extra check 1: How many store-nights had zero orders since launch?
    store_nights_check_sql = """
    WITH launch_nights AS (
        SELECT d::DATE AS night_date
        FROM generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS t(d)
    ),
    night_stores AS (
        SELECT store_id, city
        FROM read_csv_auto('data/raw/stores.csv')
        WHERE night_enabled = TRUE
    ),
    active_store_nights AS (
        SELECT DISTINCT store_id, order_date::DATE AS night_date
        FROM read_parquet('data/clean/orders_clean.parquet')
        WHERE since_launch = TRUE AND is_night = TRUE
    )
    SELECT
        (SELECT COUNT(*) FROM night_stores) AS night_enabled_stores,
        (SELECT COUNT(*) FROM launch_nights) AS nights_since_launch,
        (SELECT COUNT(*) FROM night_stores CROSS JOIN launch_nights) AS total_store_nights,
        (SELECT COUNT(*) FROM active_store_nights) AS store_nights_with_orders,
        (
            SELECT COUNT(*)
            FROM night_stores ns
            CROSS JOIN launch_nights ln
            LEFT JOIN active_store_nights asn
              ON ns.store_id = asn.store_id AND ln.night_date = asn.night_date
            WHERE asn.store_id IS NULL
        ) AS store_nights_with_zero_orders,
        (SELECT MIN(order_date::DATE) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch = TRUE)::VARCHAR AS launch_start_date,
        (SELECT MAX(order_date::DATE) FROM read_parquet('data/clean/orders_clean.parquet') WHERE since_launch = TRUE)::VARCHAR AS launch_end_date
    """
    sn_df = con.execute(store_nights_check_sql).fetchdf()
    print("\n=== CHECK: Store-nights since launch ===")
    print(sn_df.to_string(index=False))

    # Extra check 2: Sensitivity on Q06 & Q07 WITHOUT subtracting 22% of refund_amount
    sensitivity_q06_sql = """
    WITH launch_nights AS (
        SELECT d::DATE AS night_date
        FROM generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS t(d)
    ),
    night_store_cost AS (
        SELECT COUNT(*) * 2300.0 AS store_cost_inr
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
        ROUND((oc.net_revenue_inr - oc.refund_margin_loss_inr - oc.rider_cost_inr - oc.packaging_cost_inr
               - CASE WHEN oc.day_part = 'night' THEN nsc.store_cost_inr ELSE 0.0 END) / oc.orders, 2) AS cm_per_order_with_refund_adj,
        ROUND((oc.net_revenue_inr - oc.rider_cost_inr - oc.packaging_cost_inr
               - CASE WHEN oc.day_part = 'night' THEN nsc.store_cost_inr ELSE 0.0 END) / oc.orders, 2) AS cm_per_order_without_refund_adj,
        ROUND(oc.refund_margin_loss_inr / oc.orders, 2) AS refund_adj_per_order_inr
    FROM order_costs oc
    CROSS JOIN night_store_cost nsc
    ORDER BY oc.day_part DESC
    """
    sens_q06_df = con.execute(sensitivity_q06_sql).fetchdf()
    print("\n=== SENSITIVITY: Q06 with vs without 22% refund margin deduction ===")
    print(sens_q06_df.to_string(index=False))

    sensitivity_q07_sql = """
    WITH launch_nights AS (
        SELECT d::DATE AS night_date
        FROM generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS t(d)
    ),
    city_store_costs AS (
        SELECT s.city, COUNT(*) * 2300.0 AS store_cost_inr
        FROM read_csv_auto('data/raw/stores.csv') s
        CROSS JOIN launch_nights n
        WHERE s.night_enabled = TRUE
        GROUP BY s.city
    ),
    city_orders AS (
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
        co.city,
        ROUND((co.net_revenue_inr - co.refund_margin_loss_inr - co.rider_cost_inr - co.packaging_cost_inr - csc.store_cost_inr) / co.night_orders, 2) AS cm_with_refund_adj,
        ROUND((co.net_revenue_inr - co.rider_cost_inr - co.packaging_cost_inr - csc.store_cost_inr) / co.night_orders, 2) AS cm_without_refund_adj,
        ROUND(co.refund_margin_loss_inr / co.night_orders, 2) AS refund_adj_per_order_inr
    FROM city_orders co
    JOIN city_store_costs csc ON co.city = csc.city
    ORDER BY cm_with_refund_adj ASC
    """
    sens_q07_df = con.execute(sensitivity_q07_sql).fetchdf()
    print("\n=== SENSITIVITY: Q07 with vs without 22% refund margin deduction ===")
    print(sens_q07_df.to_string(index=False))

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "questions": results,
        "checks": {
            "store_nights": json.loads(sn_df.to_json(orient="records")),
            "q06_refund_sensitivity": json.loads(sens_q06_df.to_json(orient="records")),
            "q07_refund_sensitivity": json.loads(sens_q07_df.to_json(orient="records")),
        },
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nSaved structured answers to {OUT_PATH}")


if __name__ == "__main__":
    main()
