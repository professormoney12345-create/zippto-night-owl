"""Step 3: Unit economics deep-dive for Zippto Night Owl.

Computes step-by-step contribution margin build-ups (GMV -> Discount ->
Goods Margin -> Delivery Fee -> Net Revenue -> Refund Margin Loss ->
Rider Cost -> Packaging -> Night Store Cost -> Contribution Margin) using
the exact same formula as Step 2 (queries.sql / ANSWERS.md).

Outputs:
  - data/clean/unit_economics.json
  - Printed reconciliation tables

Run from the project root:
    python unit_economics.py
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb

OUT_PATH = Path("data/clean/unit_economics.json")
ANSWERS_PATH = Path("data/clean/answers.json")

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

HOUR_BAND_ORDER = """
CASE hour_band
    WHEN '00-03 Night' THEN 1
    WHEN '04-05 Closed' THEN 2
    WHEN '06-11 Morning' THEN 3
    WHEN '12-17 Afternoon' THEN 4
    WHEN '18-21 Evening' THEN 5
    WHEN '22-23 Late Eve' THEN 6
END
"""


def main() -> None:
    con = duckdb.connect()

    # Load orders since launch joined with rider costs and experiment group
    con.execute(
        f"""
        CREATE OR REPLACE TEMP VIEW enriched_orders AS
        SELECT
            o.*,
            {HOUR_BAND_CASE} AS hour_band,
            r.rider_cost_per_order,
            e.experiment_group,
            s.night_enabled,
            0.22 * (o.gmv - o.discount) AS goods_margin,
            0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
            0.22 * o.refund_amount AS refund_margin_loss,
            7.0 AS packaging_cost,
            (0.22 * (o.gmv - o.discount) + o.delivery_fee)
                - (0.22 * o.refund_amount)
                - r.rider_cost_per_order
                - 7.0 AS var_cm
        FROM read_parquet('data/clean/orders_clean.parquet') o
        JOIN read_csv_auto('data/raw/cost_rider_by_hour.csv') r
          ON o.hour_ist = r.hour
        JOIN read_csv_auto('data/raw/experiment_assignment.csv') e
          ON o.customer_id = e.customer_id
        JOIN read_csv_auto('data/raw/stores.csv') s
          ON o.store_id = s.store_id
        WHERE o.since_launch = TRUE;

        CREATE OR REPLACE TEMP VIEW store_nights_by_city AS
        WITH launch_nights AS (
            SELECT d::DATE AS night_date
            FROM generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS t(d)
        )
        SELECT
            s.city,
            COUNT(DISTINCT s.store_id) AS night_stores,
            COUNT(DISTINCT ln.night_date) AS nights,
            COUNT(*) AS store_nights,
            COUNT(*) * 2300.0 AS store_cost_inr
        FROM read_csv_auto('data/raw/stores.csv') s
        CROSS JOIN launch_nights ln
        WHERE s.night_enabled = TRUE
        GROUP BY s.city;
        """
    )

    total_store_nights = int(con.execute("SELECT SUM(store_nights) FROM store_nights_by_city").fetchone()[0])
    total_store_cost = float(con.execute("SELECT SUM(store_cost_inr) FROM store_nights_by_city").fetchone()[0])

    # 1. Day vs Night full step-by-step waterfall
    day_vs_night = con.execute(
        f"""
        SELECT
            day_part,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS gmv_per_order,
            ROUND(AVG(discount), 2) AS discount_per_order,
            ROUND(AVG(gmv - discount), 2) AS net_gmv_after_disc_per_order,
            ROUND(AVG(goods_margin), 2) AS goods_margin_per_order,
            ROUND(AVG(delivery_fee), 2) AS delivery_fee_per_order,
            ROUND(AVG(net_revenue), 2) AS net_revenue_per_order,
            ROUND(AVG(refund_margin_loss), 2) AS refund_loss_per_order,
            ROUND(AVG(rider_cost_per_order), 2) AS rider_cost_per_order,
            ROUND(AVG(packaging_cost), 2) AS packaging_per_order,
            ROUND(AVG(var_cm), 2) AS var_cm_per_order,
            ROUND(CASE WHEN day_part = 'night' THEN {total_store_cost} / COUNT(*) ELSE 0.0 END, 2) AS store_cost_per_order,
            ROUND((SUM(var_cm) - CASE WHEN day_part = 'night' THEN {total_store_cost} ELSE 0.0 END) / COUNT(*), 2) AS cm_per_order,
            ROUND(SUM(var_cm) - CASE WHEN day_part = 'night' THEN {total_store_cost} ELSE 0.0 END, 2) AS total_cm_inr,
            ROUND(AVG(promised_minutes), 2) AS avg_promised_min,
            ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
            ROUND(100.0 * COUNT(*) FILTER (WHERE is_on_time) / COUNT(*), 2) AS on_time_pct,
            ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct,
            ROUND(100.0 * COUNT(*) FILTER (WHERE discount > 0) / COUNT(*), 2) AS promo_usage_pct,
            ROUND(SUM(gmv), 2) AS total_gmv_inr,
            ROUND(SUM(discount), 2) AS total_discount_inr,
            ROUND(SUM(delivery_fee), 2) AS total_delivery_fee_inr,
            ROUND(SUM(net_revenue), 2) AS total_net_revenue_inr,
            ROUND(SUM(refund_margin_loss), 2) AS total_refund_loss_inr,
            ROUND(SUM(rider_cost_per_order), 2) AS total_rider_cost_inr,
            ROUND(SUM(packaging_cost), 2) AS total_packaging_inr,
            CASE WHEN day_part = 'night' THEN {total_store_cost} ELSE 0.0 END AS total_store_cost_inr
        FROM enriched_orders
        GROUP BY day_part
        ORDER BY day_part DESC
        """
    ).fetchdf()

    # 2. By hour band (all cities combined)
    by_hour_band = con.execute(
        f"""
        SELECT
            hour_band,
            COUNT(*) AS orders,
            ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS order_share_pct,
            ROUND(AVG(gmv), 2) AS gmv_per_order,
            ROUND(AVG(discount), 2) AS discount_per_order,
            ROUND(AVG(goods_margin), 2) AS goods_margin_per_order,
            ROUND(AVG(delivery_fee), 2) AS delivery_fee_per_order,
            ROUND(AVG(net_revenue), 2) AS net_revenue_per_order,
            ROUND(AVG(refund_margin_loss), 2) AS refund_loss_per_order,
            ROUND(AVG(rider_cost_per_order), 2) AS rider_cost_per_order,
            ROUND(AVG(packaging_cost), 2) AS packaging_per_order,
            ROUND(AVG(var_cm), 2) AS var_cm_per_order,
            ROUND(CASE WHEN hour_band = '00-03 Night' THEN {total_store_cost} / COUNT(*) ELSE 0.0 END, 2) AS store_cost_per_order,
            ROUND((SUM(var_cm) - CASE WHEN hour_band = '00-03 Night' THEN {total_store_cost} ELSE 0.0 END) / COUNT(*), 2) AS cm_per_order,
            ROUND(SUM(var_cm) - CASE WHEN hour_band = '00-03 Night' THEN {total_store_cost} ELSE 0.0 END, 2) AS total_cm_inr,
            ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
            ROUND(100.0 * COUNT(*) FILTER (WHERE is_on_time) / COUNT(*), 2) AS on_time_pct,
            ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
        FROM enriched_orders
        GROUP BY hour_band
        ORDER BY {HOUR_BAND_ORDER}
        """
    ).fetchdf()

    # 3. By city x hour band
    by_city_hour_band = con.execute(
        f"""
        SELECT
            e.city,
            e.hour_band,
            COUNT(*) AS orders,
            ROUND(AVG(e.gmv), 2) AS gmv_per_order,
            ROUND(AVG(e.discount), 2) AS discount_per_order,
            ROUND(AVG(e.goods_margin), 2) AS goods_margin_per_order,
            ROUND(AVG(e.delivery_fee), 2) AS delivery_fee_per_order,
            ROUND(AVG(e.net_revenue), 2) AS net_revenue_per_order,
            ROUND(AVG(e.refund_margin_loss), 2) AS refund_loss_per_order,
            ROUND(AVG(e.rider_cost_per_order), 2) AS rider_cost_per_order,
            ROUND(AVG(e.packaging_cost), 2) AS packaging_per_order,
            ROUND(AVG(e.var_cm), 2) AS var_cm_per_order,
            ROUND(CASE WHEN e.hour_band = '00-03 Night' THEN MAX(s.store_cost_inr) / COUNT(*) ELSE 0.0 END, 2) AS store_cost_per_order,
            ROUND((SUM(e.var_cm) - CASE WHEN e.hour_band = '00-03 Night' THEN MAX(s.store_cost_inr) ELSE 0.0 END) / COUNT(*), 2) AS cm_per_order,
            ROUND(SUM(e.var_cm) - CASE WHEN e.hour_band = '00-03 Night' THEN MAX(s.store_cost_inr) ELSE 0.0 END, 2) AS total_cm_inr
        FROM enriched_orders e
        JOIN store_nights_by_city s ON e.city = s.city
        GROUP BY e.city, e.hour_band
        ORDER BY e.city, {HOUR_BAND_ORDER}
        """
    ).fetchdf()

    # 4. City x day_part summary (incl. break-even orders/store/night for night)
    by_city_daypart = con.execute(
        """
        SELECT
            e.city,
            e.day_part,
            COUNT(*) AS orders,
            ROUND(AVG(e.gmv), 2) AS gmv_per_order,
            ROUND(AVG(e.discount), 2) AS discount_per_order,
            ROUND(AVG(e.goods_margin), 2) AS goods_margin_per_order,
            ROUND(AVG(e.delivery_fee), 2) AS delivery_fee_per_order,
            ROUND(AVG(e.net_revenue), 2) AS net_revenue_per_order,
            ROUND(AVG(e.refund_margin_loss), 2) AS refund_loss_per_order,
            ROUND(AVG(e.rider_cost_per_order), 2) AS rider_cost_per_order,
            ROUND(AVG(e.packaging_cost), 2) AS packaging_per_order,
            ROUND(AVG(e.var_cm), 2) AS var_cm_per_order,
            ROUND(CASE WHEN e.day_part = 'night' THEN MAX(s.store_cost_inr) / COUNT(*) ELSE 0.0 END, 2) AS store_cost_per_order,
            ROUND((SUM(e.var_cm) - CASE WHEN e.day_part = 'night' THEN MAX(s.store_cost_inr) ELSE 0.0 END) / COUNT(*), 2) AS cm_per_order,
            ROUND(SUM(e.var_cm) - CASE WHEN e.day_part = 'night' THEN MAX(s.store_cost_inr) ELSE 0.0 END, 2) AS total_cm_inr,
            ROUND(AVG(e.delivered_minutes), 2) AS avg_delivered_min,
            ROUND(100.0 * COUNT(*) FILTER (WHERE e.is_on_time) / COUNT(*), 2) AS on_time_pct,
            ROUND(100.0 * SUM(e.refund_amount) / SUM(e.gmv), 2) AS refund_rate_pct
        FROM enriched_orders e
        JOIN store_nights_by_city s ON e.city = s.city
        GROUP BY e.city, e.day_part
        ORDER BY e.day_part DESC, cm_per_order ASC
        """
    ).fetchdf()

    # 5. Break-even orders per store per night (overall & by city, plus fee scenarios)
    breakeven_city = con.execute(
        """
        WITH city_night AS (
            SELECT
                e.city,
                COUNT(*) AS night_orders,
                MAX(s.store_nights) AS store_nights,
                MAX(s.store_cost_inr) AS store_cost_inr,
                AVG(e.var_cm) AS var_cm_blended,
                AVG(e.var_cm) FILTER (WHERE e.experiment_group = 'control') AS var_cm_control_rs25,
                AVG(e.var_cm) FILTER (WHERE e.experiment_group = 'free_delivery') AS var_cm_free_rs0
            FROM enriched_orders e
            JOIN store_nights_by_city s ON e.city = s.city
            WHERE e.is_night = TRUE
            GROUP BY e.city
        )
        SELECT
            city,
            night_orders,
            store_nights,
            ROUND(night_orders::DOUBLE / store_nights, 2) AS actual_orders_per_store_night,
            ROUND(var_cm_blended, 2) AS var_cm_blended,
            ROUND(2300.0 / var_cm_blended, 2) AS be_blended,
            ROUND(var_cm_control_rs25, 2) AS var_cm_rs25_fee,
            ROUND(2300.0 / var_cm_control_rs25, 2) AS be_rs25_fee,
            ROUND(var_cm_free_rs0, 2) AS var_cm_rs0_fee,
            ROUND(2300.0 / var_cm_free_rs0, 2) AS be_rs0_fee,
            ROUND(100.0 * (night_orders::DOUBLE / store_nights) / (2300.0 / var_cm_blended), 1) AS pct_of_be_blended
        FROM city_night
        ORDER BY be_blended - (night_orders::DOUBLE / store_nights) DESC
        """
    ).fetchdf()

    breakeven_overall = con.execute(
        f"""
        SELECT
            COUNT(*) AS night_orders,
            {total_store_nights} AS store_nights,
            ROUND(COUNT(*)::DOUBLE / {total_store_nights}, 2) AS actual_orders_per_store_night,
            ROUND(AVG(var_cm), 2) AS var_cm_blended,
            ROUND(2300.0 / AVG(var_cm), 2) AS be_blended,
            ROUND(AVG(var_cm) FILTER (WHERE experiment_group = 'control'), 2) AS var_cm_rs25_fee,
            ROUND(2300.0 / AVG(var_cm) FILTER (WHERE experiment_group = 'control'), 2) AS be_rs25_fee,
            ROUND(AVG(var_cm) FILTER (WHERE experiment_group = 'free_delivery'), 2) AS var_cm_rs0_fee,
            ROUND(2300.0 / AVG(var_cm) FILTER (WHERE experiment_group = 'free_delivery'), 2) AS be_rs0_fee,
            ROUND(AVG(var_cm) + (25.0 - AVG(delivery_fee)), 2) AS var_cm_if_all_rs25_est,
            ROUND(2300.0 / (AVG(var_cm) + (25.0 - AVG(delivery_fee))), 2) AS be_if_all_rs25_est
        FROM enriched_orders
        WHERE is_night = TRUE
        """
    ).fetchdf()

    # 6. Night breakdown by experiment group (free_delivery vs control)
    night_by_fee_group = con.execute(
        """
        SELECT
            experiment_group,
            COUNT(*) AS night_orders,
            ROUND(AVG(gmv), 2) AS gmv_per_order,
            ROUND(AVG(discount), 2) AS discount_per_order,
            ROUND(AVG(goods_margin), 2) AS goods_margin_per_order,
            ROUND(AVG(delivery_fee), 2) AS delivery_fee_per_order,
            ROUND(AVG(net_revenue), 2) AS net_revenue_per_order,
            ROUND(AVG(refund_margin_loss), 2) AS refund_loss_per_order,
            ROUND(AVG(rider_cost_per_order), 2) AS rider_cost_per_order,
            ROUND(AVG(packaging_cost), 2) AS packaging_per_order,
            ROUND(AVG(var_cm), 2) AS var_cm_per_order,
            ROUND(SUM(var_cm), 2) AS total_var_cm_inr,
            ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min,
            ROUND(100.0 * COUNT(*) FILTER (WHERE is_on_time) / COUNT(*), 2) AS on_time_pct,
            ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
        FROM enriched_orders
        WHERE is_night = TRUE
        GROUP BY experiment_group
        ORDER BY experiment_group DESC
        """
    ).fetchdf()

    # 7. Individual night-enabled stores performance (16 stores)
    by_store_night = con.execute(
        """
        SELECT
            store_id,
            city,
            COUNT(*) AS night_orders,
            ROUND(COUNT(*)::DOUBLE / 56.0, 2) AS orders_per_night,
            ROUND(AVG(var_cm), 2) AS var_cm_per_order,
            ROUND(56.0 * 2300.0 / COUNT(*), 2) AS store_cost_per_order,
            ROUND((SUM(var_cm) - 56.0 * 2300.0) / COUNT(*), 2) AS cm_per_order,
            ROUND(SUM(var_cm) - 56.0 * 2300.0, 2) AS total_night_cm_inr,
            ROUND(2300.0 / AVG(var_cm), 2) AS be_orders_per_night
        FROM enriched_orders
        WHERE is_night = TRUE
        GROUP BY store_id, city
        ORDER BY total_night_cm_inr ASC
        """
    ).fetchdf()

    # 8. Night weekly trend (Weeks 9-16)
    night_weekly = con.execute(
        f"""
        SELECT
            week_num,
            MIN(order_date::DATE)::VARCHAR AS week_start,
            COUNT(*) AS night_orders,
            ROUND(COUNT(*)::DOUBLE / (16 * 7), 2) AS orders_per_store_night,
            ROUND(AVG(gmv), 2) AS gmv_per_order,
            ROUND(AVG(var_cm), 2) AS var_cm_per_order,
            ROUND((16 * 7 * 2300.0) / COUNT(*), 2) AS store_cost_per_order,
            ROUND((SUM(var_cm) - 16 * 7 * 2300.0) / COUNT(*), 2) AS cm_per_order,
            ROUND(SUM(var_cm) - 16 * 7 * 2300.0, 2) AS total_night_cm_inr
        FROM enriched_orders
        WHERE is_night = TRUE
        GROUP BY week_num
        ORDER BY week_num
        """
    ).fetchdf()

    # 9. Exact Day -> Night CM per order bridge
    d_row = day_vs_night[day_vs_night["day_part"] == "day"].iloc[0]
    n_row = day_vs_night[day_vs_night["day_part"] == "night"].iloc[0]
    # Recompute unrounded values in SQL so bridge sums exactly
    bridge_raw = con.execute(
        f"""
        WITH stats AS (
            SELECT
                day_part,
                COUNT(*) AS orders,
                AVG(goods_margin) AS gm,
                AVG(delivery_fee) AS fee,
                AVG(refund_margin_loss) AS ref_loss,
                AVG(rider_cost_per_order) AS rider,
                AVG(packaging_cost) AS pkg,
                CASE WHEN day_part = 'night' THEN {total_store_cost} / COUNT(*) ELSE 0.0 END AS store
            FROM enriched_orders
            GROUP BY day_part
        ),
        p AS (
            SELECT
                MAX(CASE WHEN day_part = 'day' THEN gm END) AS d_gm,
                MAX(CASE WHEN day_part = 'night' THEN gm END) AS n_gm,
                MAX(CASE WHEN day_part = 'day' THEN fee END) AS d_fee,
                MAX(CASE WHEN day_part = 'night' THEN fee END) AS n_fee,
                MAX(CASE WHEN day_part = 'day' THEN ref_loss END) AS d_ref,
                MAX(CASE WHEN day_part = 'night' THEN ref_loss END) AS n_ref,
                MAX(CASE WHEN day_part = 'day' THEN rider END) AS d_rider,
                MAX(CASE WHEN day_part = 'night' THEN rider END) AS n_rider,
                MAX(CASE WHEN day_part = 'day' THEN pkg END) AS d_pkg,
                MAX(CASE WHEN day_part = 'night' THEN pkg END) AS n_pkg,
                MAX(CASE WHEN day_part = 'day' THEN store END) AS d_store,
                MAX(CASE WHEN day_part = 'night' THEN store END) AS n_store
            FROM stats
        )
        SELECT
            ROUND(d_gm + d_fee - d_ref - d_rider - d_pkg - d_store, 2) AS day_cm,
            ROUND(n_gm - d_gm, 2) AS delta_goods_margin,
            ROUND(n_fee - d_fee, 2) AS delta_delivery_fee,
            ROUND(-(n_ref - d_ref), 2) AS delta_refund_loss,
            ROUND(-(n_rider - d_rider), 2) AS delta_rider_cost,
            ROUND(-(n_pkg - d_pkg), 2) AS delta_packaging,
            ROUND(-(n_store - d_store), 2) AS delta_store_cost,
            ROUND(n_gm + n_fee - n_ref - n_rider - n_pkg - n_store, 2) AS night_cm,
            ROUND((n_gm + n_fee - n_ref - n_rider - n_pkg - n_store) - (d_gm + d_fee - d_ref - d_rider - d_pkg - d_store), 2) AS total_gap
        FROM p
        """
    ).fetchdf()

    # 10. Promo code usage night vs day
    promo_stats = con.execute(
        """
        SELECT
            day_part,
            COALESCE(promo_code, 'NONE') AS promo_code,
            COUNT(*) AS orders,
            ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY day_part), 2) AS share_pct,
            ROUND(AVG(gmv), 2) AS avg_gmv,
            ROUND(AVG(discount), 2) AS avg_discount
        FROM enriched_orders
        GROUP BY day_part, COALESCE(promo_code, 'NONE')
        ORDER BY day_part DESC, orders DESC
        """
    ).fetchdf()

    # 11. Reconcile strictly against Step 2 answers.json
    answers = json.loads(ANSWERS_PATH.read_text(encoding="utf-8"))
    q06 = {r["day_part"]: r for r in answers["questions"]["Q06"]["rows"]}
    q07 = {r["city"]: r for r in answers["questions"]["Q07"]["rows"]}

    assert int(n_row["orders"]) == int(q06["night"]["orders"])
    assert int(d_row["orders"]) == int(q06["day"]["orders"])
    assert abs(float(n_row["total_cm_inr"]) - float(q06["night"]["total_cm_inr"])) < 0.02
    assert abs(float(d_row["total_cm_inr"]) - float(q06["day"]["total_cm_inr"])) < 0.02
    assert abs(float(n_row["cm_per_order"]) - float(q06["night"]["cm_per_order_inr"])) < 0.01
    assert abs(float(d_row["cm_per_order"]) - float(q06["day"]["cm_per_order_inr"])) < 0.01

    night_cities = by_city_daypart[by_city_daypart["day_part"] == "night"]
    for _, row in night_cities.iterrows():
        c = row["city"]
        assert int(row["orders"]) == int(q07[c]["night_orders"])
        assert abs(float(row["total_cm_inr"]) - float(q07[c]["total_night_cm_inr"])) < 0.02
        assert abs(float(row["cm_per_order"]) - float(q07[c]["night_cm_per_order_inr"])) < 0.01

    print("=== DAY VS NIGHT ===")
    print(day_vs_night.to_string(index=False))
    print("\n=== BY HOUR BAND ===")
    print(by_hour_band.to_string(index=False))
    print("\n=== BY CITY x DAY_PART ===")
    print(by_city_daypart.to_string(index=False))
    print("\n=== BY CITY x HOUR BAND ===")
    print(by_city_hour_band.to_string(index=False))
    print("\n=== DAY -> NIGHT CM BRIDGE ===")
    print(bridge_raw.to_string(index=False))
    print("\n=== BREAK-EVEN OVERALL ===")
    print(breakeven_overall.to_string(index=False))
    print("\n=== BREAK-EVEN BY CITY ===")
    print(breakeven_city.to_string(index=False))
    print("\n=== NIGHT BY EXPERIMENT GROUP (FEE) ===")
    print(night_by_fee_group.to_string(index=False))
    print("\n=== PROMO CODE STATS ===")
    print(promo_stats.to_string(index=False))
    print("\n=== NIGHT BY STORE (16 NIGHT-ENABLED STORES) ===")
    print(by_store_night.to_string(index=False))
    print("\n=== NIGHT WEEKLY TREND ===")
    print(night_weekly.to_string(index=False))
    print("\nRECONCILIATION CHECK PASSED: All totals match ANSWERS.md (Q06 & Q07).")

    # Also compute exact delivery fee foregone from free_delivery at night
    fd_row = night_by_fee_group[night_by_fee_group["experiment_group"] == "free_delivery"].iloc[0]
    ctrl_row = night_by_fee_group[night_by_fee_group["experiment_group"] == "control"].iloc[0]
    fee_foregone_total = float(fd_row["night_orders"]) * 25.0

    # Extra decomposition: goods margin delta into GMV vs discount
    gm_decomp = con.execute(
        """
        SELECT
            ROUND(0.22 * (MAX(CASE WHEN day_part = 'night' THEN avg_gmv END) - MAX(CASE WHEN day_part = 'day' THEN avg_gmv END)), 2) AS gmv_effect_on_margin,
            ROUND(-0.22 * (MAX(CASE WHEN day_part = 'night' THEN avg_disc END) - MAX(CASE WHEN day_part = 'day' THEN avg_disc END)), 2) AS discount_effect_on_margin
        FROM (
            SELECT day_part, AVG(gmv) AS avg_gmv, AVG(discount) AS avg_disc
            FROM enriched_orders
            GROUP BY day_part
        )
        """
    ).fetchdf()
    print("\n=== GOODS MARGIN DELTA DECOMPOSITION (GMV vs DISCOUNT) ===")
    print(gm_decomp.to_string(index=False))

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "day_vs_night": json.loads(day_vs_night.to_json(orient="records")),
        "by_hour_band": json.loads(by_hour_band.to_json(orient="records")),
        "by_city_daypart": json.loads(by_city_daypart.to_json(orient="records")),
        "by_city_hour_band": json.loads(by_city_hour_band.to_json(orient="records")),
        "bridge_day_to_night": json.loads(bridge_raw.to_json(orient="records")),
        "goods_margin_decomp": json.loads(gm_decomp.to_json(orient="records")),
        "breakeven_overall": json.loads(breakeven_overall.to_json(orient="records")),
        "breakeven_city": json.loads(breakeven_city.to_json(orient="records")),
        "night_by_fee_group": json.loads(night_by_fee_group.to_json(orient="records")),
        "promo_stats": json.loads(promo_stats.to_json(orient="records")),
        "by_store_night": json.loads(by_store_night.to_json(orient="records")),
        "night_weekly": json.loads(night_weekly.to_json(orient="records")),
        "fee_foregone_free_delivery_inr": round(fee_foregone_total, 2),
        "reconciled_with_answers_json": True,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nSaved {OUT_PATH}")


if __name__ == "__main__":
    main()
