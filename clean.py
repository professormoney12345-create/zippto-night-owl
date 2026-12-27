"""Step 1: Clean the raw Zippto Night Owl orders dataset.

Reads data/raw/orders.csv (plus dimension tables for validation), fixes all
known data-quality issues, verifies business rules, and writes:
  - data/clean/orders_clean.parquet
  - data/clean/cleaning_summary.json

Run from the project root:
    python clean.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")

# Canonical city names -> lowercase/trimmed aliases observed in raw orders
CITY_MAP: dict[str, str] = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

DATASET_START_IST = pd.Timestamp("2026-08-03 00:00:00")
LAUNCH_IST = pd.Timestamp("2026-09-28 00:00:00")


def parse_timestamps_to_ist(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Convert timestamps ending in 'Z' from UTC to IST; keep others as IST.

    Returns (created_at_ist_naive, is_utc_mask).
    """
    is_utc = series.str.endswith("Z", na=False)
    ts_ist = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    if is_utc.any():
        ts_utc = pd.to_datetime(
            series.loc[is_utc],
            format="%Y-%m-%dT%H:%M:%SZ",
            utc=True,
        )
        ts_ist.loc[is_utc] = ts_utc.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)

    if (~is_utc).any():
        ts_ist.loc[~is_utc] = pd.to_datetime(
            series.loc[~is_utc],
            format="%Y-%m-%d %H:%M:%S",
        )

    if ts_ist.isna().any():
        raise ValueError(f"Failed to parse {int(ts_ist.isna().sum())} timestamps.")

    return ts_ist, is_utc


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load raw orders and dimension tables
    raw_dtypes = {
        "order_id": "string",
        "customer_id": "string",
        "store_id": "string",
        "rider_id": "string",
        "city": "string",
        "created_at": "string",
        "source_system": "string",
        "status": "string",
        "promo_code": "string",
    }
    df = pd.read_csv(RAW_DIR / "orders.csv", dtype=raw_dtypes)
    customers = pd.read_csv(RAW_DIR / "customers.csv", dtype="string")
    stores = pd.read_csv(
        RAW_DIR / "stores.csv",
        dtype={"store_id": "string", "city": "string", "night_enabled": "bool"},
    )
    riders = pd.read_csv(RAW_DIR / "riders.csv", dtype="string")
    experiment = pd.read_csv(RAW_DIR / "experiment_assignment.csv", dtype="string")

    raw_rows = len(df)
    raw_status_counts = {k: int(v) for k, v in df["status"].value_counts().to_dict().items()}
    raw_exact_full_row_dups = int(df.duplicated().sum())

    # 2. Convert UTC timestamps (ending in 'Z') to IST
    raw_source_vs_utc = pd.crosstab(df["source_system"], df["created_at"].str.endswith("Z", na=False))
    ts_ist, is_utc = parse_timestamps_to_ist(df["created_at"])
    utc_rows_raw = int(is_utc.sum())
    utc_rows_by_status = {
        k: int(v) for k, v in df.loc[is_utc, "status"].value_counts().to_dict().items()
    }
    utc_rows_test = int(df.loc[is_utc, "is_test"].sum())

    # Keep raw naive timestamp briefly only to measure how many rows shift day/night
    raw_naive_ts = pd.to_datetime(
        df["created_at"].str.replace("Z", "", regex=False).str.replace("T", " ", regex=False)
    )

    df["created_at_ist"] = ts_ist
    df["was_utc"] = is_utc
    df["raw_naive_ts"] = raw_naive_ts

    # 3. Standardize city spellings (strip trailing spaces + map aliases)
    raw_city_counts = {k: int(v) for k, v in df["city"].value_counts().to_dict().items()}
    city_clean = df["city"].str.strip().str.lower().map(CITY_MAP)
    if city_clean.isna().any():
        unknown = df.loc[city_clean.isna(), "city"].unique().tolist()
        raise ValueError(f"Unmapped city values found: {unknown}")

    non_standard_city_rows = int((df["city"] != city_clean).sum())
    non_standard_city_breakdown = {
        k: int(v)
        for k, v in df.loc[df["city"] != city_clean, "city"].value_counts().to_dict().items()
    }
    df["city"] = city_clean

    # 4. Check that duplicate copies on (order_id, status) agree, then deduplicate
    dup_extra_mask = df.duplicated(subset=["order_id", "status"], keep="first")
    dup_group_mask = df.duplicated(subset=["order_id", "status"], keep=False)
    dup_groups = df.loc[dup_group_mask]

    business_cols = [
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "created_at_ist",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
    ]
    nunique_per_group = dup_groups.groupby(["order_id", "status"], observed=True)[
        business_cols
    ].nunique(dropna=False)
    disagreeing = (nunique_per_group > 1).sum()
    if (disagreeing > 0).any():
        bad_cols = disagreeing[disagreeing > 0].to_dict()
        raise ValueError(
            f"Duplicate (order_id, status) copies disagree on business columns: {bad_cols}"
        )

    # Track why raw exact full-row dedup would have missed duplicates
    raw_dup_groups_source_mixed = int(
        (dup_groups.groupby(["order_id", "status"], observed=True)["source_system"].nunique() > 1).sum()
    )
    dup_extra_rows = int(dup_extra_mask.sum())
    dup_extra_by_status = {
        k: int(v) for k, v in df.loc[dup_extra_mask, "status"].value_counts().to_dict().items()
    }
    dup_extra_test = int(df.loc[dup_extra_mask, "is_test"].sum())
    dup_extra_non_test = dup_extra_rows - dup_extra_test

    # Prefer 'app' row when duplicates span both source systems (values already verified identical)
    df = df.sort_values(by=["order_id", "status", "source_system"], kind="mergesort")
    df = df.drop_duplicates(subset=["order_id", "status"], keep="first").copy()
    rows_after_dedup = len(df)

    # 5. Remove test orders
    test_rows_removed = int(df["is_test"].sum())
    test_removed_by_status = {
        k: int(v) for k, v in df.loc[df["is_test"], "status"].value_counts().to_dict().items()
    }
    df = df.loc[~df["is_test"]].copy()
    rows_after_test_filter = len(df)

    # Safety check: no hidden test orders left behind
    hidden_test_cust = int(df["customer_id"].str.contains("TEST", case=False, na=False).sum())
    hidden_test_oid = int(df["order_id"].str.startswith("T", na=False).sum())
    if hidden_test_cust > 0 or hidden_test_oid > 0:
        raise ValueError(
            f"Possible unflagged test orders remain: customer_id={hidden_test_cust}, order_id={hidden_test_oid}"
        )

    # 6. Split out REFUNDED and CANCELLED rows; keep DELIVERED rows
    refunds = df.loc[df["status"] == "REFUNDED"].copy()
    cancelled = df.loc[df["status"] == "CANCELLED"].copy()
    delivered = df.loc[df["status"] == "DELIVERED"].copy()

    # Validate refund rows before linking
    if not refunds["order_id"].str.endswith("-R").all():
        raise ValueError("Found REFUNDED rows whose order_id does not end with '-R'.")
    if (refunds["gmv"] >= 0).any():
        raise ValueError("Found REFUNDED rows with non-negative GMV.")
    if (refunds["discount"] != 0).any() or (refunds["delivery_fee"] != 0).any():
        raise ValueError("Found REFUNDED rows with non-zero discount or delivery_fee.")
    if refunds["promo_code"].notna().any():
        raise ValueError("Found REFUNDED rows with a non-null promo_code.")

    refunds["base_order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
    if refunds["base_order_id"].duplicated().any():
        raise ValueError("Multiple refund rows map to the same base order_id.")

    delivered_ids = set(delivered["order_id"])
    unmatched_refunds = int((~refunds["base_order_id"].isin(delivered_ids)).sum())
    if unmatched_refunds > 0:
        raise ValueError(f"{unmatched_refunds} refund rows do not match a DELIVERED order.")

    # Check how refund timestamps compare to original order timestamps
    ref_check = refunds[["base_order_id", "created_at_ist", "gmv"]].merge(
        delivered[["order_id", "created_at_ist", "gmv"]],
        left_on="base_order_id",
        right_on="order_id",
        suffixes=("_ref", "_orig"),
    )
    refund_exceeds_orig = int((ref_check["gmv_ref"].abs() > ref_check["gmv_orig"] + 0.01).sum())
    if refund_exceeds_orig > 0:
        raise ValueError(f"{refund_exceeds_orig} refunds exceed the original order GMV.")

    refund_lag_hours = (
        (ref_check["created_at_ist_ref"] - ref_check["created_at_ist_orig"]).dt.total_seconds() / 3600
    )
    orig_is_night = ref_check["created_at_ist_orig"].dt.hour < 4
    ref_is_night_own_ts = ref_check["created_at_ist_ref"].dt.hour < 4
    refunds_misclassified_night_to_day = int((orig_is_night & ~ref_is_night_own_ts).sum())
    refunds_misclassified_day_to_night = int((~orig_is_night & ref_is_night_own_ts).sum())
    full_refunds = int(((ref_check["gmv_orig"] + ref_check["gmv_ref"]).abs() < 0.01).sum())
    partial_refunds = len(ref_check) - full_refunds

    # Attach positive refund_amount onto original DELIVERED orders
    refund_map = refunds.set_index("base_order_id")["gmv"].abs()
    delivered["refund_amount"] = delivered["order_id"].map(refund_map).fillna(0.0).round(2)
    delivered["is_refunded"] = delivered["refund_amount"] > 0
    delivered["net_gmv"] = (delivered["gmv"] - delivered["refund_amount"]).round(2)

    # 7. Add time & SLA columns (using original order's IST timestamp)
    delivered["hour_ist"] = delivered["created_at_ist"].dt.hour.astype("int8")
    delivered["is_night"] = delivered["hour_ist"] < 4
    delivered["day_part"] = delivered["is_night"].map({True: "night", False: "day"})
    delivered["order_date"] = delivered["created_at_ist"].dt.normalize()
    delivered["week_num"] = (
        ((delivered["created_at_ist"] - DATASET_START_IST).dt.days // 7) + 1
    ).astype("int8")
    delivered["since_launch"] = delivered["created_at_ist"] >= LAUNCH_IST
    delivered["is_on_time"] = delivered["delivered_minutes"] <= delivered["promised_minutes"]

    # Measure UTC->IST impact on delivered orders (before dropping helper column)
    raw_hour_deliv = delivered["raw_naive_ts"].dt.hour
    raw_is_night_deliv = raw_hour_deliv < 4
    deliv_flipped_day_night = int((delivered["is_night"] != raw_is_night_deliv).sum())
    deliv_flipped_day_night_post = int(
        ((delivered["is_night"] != raw_is_night_deliv) & delivered["since_launch"]).sum()
    )
    deliv_pre_launch_false_night_before_fix = int(
        ((~delivered["since_launch"]) & raw_is_night_deliv).sum()
    )
    deliv_flipped_launch_boundary = int(
        (delivered["since_launch"] != (delivered["raw_naive_ts"] >= LAUNCH_IST)).sum()
    )

    # 8. Final data-quality & cross-table assertions on cleaned delivered orders
    assert delivered["order_id"].is_unique, "order_id must be unique in delivered orders"
    assert (delivered["gmv"] > 0).all(), "All delivered orders must have GMV > 0"
    assert (delivered["discount"] >= 0).all(), "Discount must be >= 0"
    assert (delivered["discount"] <= delivered["gmv"]).all(), "Discount must be <= GMV"
    assert delivered["delivered_minutes"].notna().all(), "Delivered minutes must be non-null"
    assert (delivered["delivered_minutes"] > 0).all(), "Delivered minutes must be > 0"
    assert (
        delivered.loc[~delivered["since_launch"], "is_night"].sum() == 0
    ), "Pre-launch period should have 0 night orders in IST"
    assert (
        delivered.loc[delivered["is_night"], "promised_minutes"] == 15
    ).all(), "All night orders should have 15-min promise"
    assert (
        delivered.loc[~delivered["is_night"], "promised_minutes"] == 10
    ).all(), "All day orders should have 10-min promise"

    # Foreign keys & city consistency
    assert delivered["customer_id"].isin(customers["customer_id"]).all()
    assert delivered["customer_id"].isin(experiment["customer_id"]).all()
    assert delivered["store_id"].isin(stores["store_id"]).all()
    assert delivered["rider_id"].isin(riders["rider_id"]).all()

    store_city_map = stores.set_index("store_id")["city"]
    store_night_map = stores.set_index("store_id")["night_enabled"]
    rider_city_map = riders.set_index("rider_id")["city"]
    cust_city_map = customers.set_index("customer_id")["city"]

    assert (delivered["city"] == delivered["store_id"].map(store_city_map)).all()
    assert (delivered["city"] == delivered["rider_id"].map(rider_city_map)).all()
    assert (delivered["city"] == delivered["customer_id"].map(cust_city_map)).all()
    assert (
        delivered.loc[delivered["is_night"], "store_id"].map(store_night_map).all()
    ), "All night orders must come from night_enabled stores"

    # Select final column order and sort chronologically
    output_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "created_at_ist",
        "order_date",
        "hour_ist",
        "week_num",
        "since_launch",
        "is_night",
        "day_part",
        "was_utc",
        "source_system",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "refund_amount",
        "is_refunded",
        "net_gmv",
        "promised_minutes",
        "delivered_minutes",
        "is_on_time",
    ]
    clean_df = (
        delivered[output_cols]
        .sort_values(["created_at_ist", "order_id"])
        .reset_index(drop=True)
    )

    parquet_path = CLEAN_DIR / "orders_clean.parquet"
    clean_df.to_parquet(parquet_path, index=False)

    # Save audit summary JSON so documentation uses exact computed numbers
    summary = {
        "raw_rows": raw_rows,
        "raw_status_counts": raw_status_counts,
        "raw_exact_full_row_duplicates": raw_exact_full_row_dups,
        "raw_utc_rows": utc_rows_raw,
        "raw_utc_rows_by_status": utc_rows_by_status,
        "raw_utc_rows_is_test": utc_rows_test,
        "legacy_pos_equals_utc_exactly": bool(
            (raw_source_vs_utc.loc["legacy_pos", False] == 0)
            and (raw_source_vs_utc.loc["app", True] == 0)
        ),
        "raw_non_standard_city_rows": non_standard_city_rows,
        "raw_non_standard_city_breakdown": non_standard_city_breakdown,
        "raw_city_counts": raw_city_counts,
        "clean_city_counts_delivered": {
            k: int(v) for k, v in clean_df["city"].value_counts().to_dict().items()
        },
        "duplicates_removed_on_order_id_status": dup_extra_rows,
        "duplicates_removed_by_status": dup_extra_by_status,
        "duplicates_removed_test_rows": dup_extra_test,
        "duplicates_removed_non_test_rows": dup_extra_non_test,
        "duplicate_pairs_spanning_app_and_legacy_pos": raw_dup_groups_source_mixed,
        "rows_after_dedup": rows_after_dedup,
        "test_rows_removed_after_dedup": test_rows_removed,
        "test_rows_removed_raw_total": test_rows_removed + dup_extra_test,
        "test_rows_removed_by_status_after_dedup": test_removed_by_status,
        "rows_after_test_filter": rows_after_test_filter,
        "refund_rows_linked": int(len(refunds)),
        "refund_rows_full": full_refunds,
        "refund_rows_partial": partial_refunds,
        "refund_total_inr": round(float(clean_df["refund_amount"].sum()), 2),
        "refund_lag_hours_min": float(refund_lag_hours.min()),
        "refund_lag_hours_max": float(refund_lag_hours.max()),
        "refunds_misclassified_night_to_day_if_own_ts": refunds_misclassified_night_to_day,
        "refunds_misclassified_day_to_night_if_own_ts": refunds_misclassified_day_to_night,
        "cancelled_rows_removed": int(len(cancelled)),
        "clean_delivered_orders": int(len(clean_df)),
        "clean_delivered_pre_launch": int((~clean_df["since_launch"]).sum()),
        "clean_delivered_since_launch": int(clean_df["since_launch"].sum()),
        "clean_delivered_day_all_16w": int((~clean_df["is_night"]).sum()),
        "clean_delivered_night_all_16w": int(clean_df["is_night"].sum()),
        "clean_delivered_day_since_launch": int(
            (clean_df["since_launch"] & ~clean_df["is_night"]).sum()
        ),
        "clean_delivered_night_since_launch": int(
            (clean_df["since_launch"] & clean_df["is_night"]).sum()
        ),
        "delivered_orders_flipped_day_night_by_utc_fix": deliv_flipped_day_night,
        "delivered_orders_flipped_day_night_since_launch": deliv_flipped_day_night_post,
        "delivered_pre_launch_false_night_before_utc_fix": deliv_pre_launch_false_night_before_fix,
        "delivered_flipped_launch_boundary_by_utc_fix": deliv_flipped_launch_boundary,
        "clean_date_min_ist": str(clean_df["created_at_ist"].min()),
        "clean_date_max_ist": str(clean_df["created_at_ist"].max()),
        "total_gmv_all_16w_inr": round(float(clean_df["gmv"].sum()), 2),
        "total_net_gmv_all_16w_inr": round(float(clean_df["net_gmv"].sum()), 2),
        "parquet_path": str(parquet_path),
    }

    summary_path = CLEAN_DIR / "cleaning_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== CLEANING COMPLETE ===")
    print(f"Raw rows:                        {raw_rows:,}")
    print(f"Raw UTC rows ('Z'):              {utc_rows_raw:,}")
    print(f"Non-standard city rows fixed:    {non_standard_city_rows:,}")
    print(f"Duplicates removed (id+status):  {dup_extra_rows:,} ({dup_extra_non_test:,} non-test + {dup_extra_test:,} test)")
    print(f"Unique test orders removed:      {test_rows_removed:,} (raw total incl. dup tests: {test_rows_removed + dup_extra_test:,})")
    print(f"Refund rows linked (-R removed): {len(refunds):,} (Rs. {summary['refund_total_inr']:,.2f})")
    print(f"Cancelled orders removed:        {len(cancelled):,}")
    print(f"Clean delivered orders saved:    {len(clean_df):,}")
    print(f"Saved parquet:                   {parquet_path}")
    print(f"Saved summary:                   {summary_path}")


if __name__ == "__main__":
    main()
