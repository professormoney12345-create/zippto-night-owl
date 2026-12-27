"""Step 4: Free-delivery experiment readout (Zippto Night Owl).

Compares free_delivery vs control since launch (2026-09-28 to 2026-11-22 IST):
  1. Randomisation & balance checks (SRM, city, signup date, pre-launch Weeks 1-8)
  2. Compliance check (delivery fee actually charged in each group)
  3. Primary & secondary treatment effects with p-values and 95% CIs
     (user-level metrics include all 42,000 assigned users, zero-order users = 0)
  4. City-level treatment effects
  5. Weekly novelty-effect analysis (Weeks 9-16) + linear trend & early-vs-late test
  6. Total profit per assigned user (user-share vs order-share store cost allocation)
  7. Counterfactual check: does night break even if everyone pays the Rs. 25 fee?

Saves:
  - data/clean/experiment.json

Run from the project root:
    python experiment.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

OUT_PATH = Path("data/clean/experiment.json")
ANSWERS_PATH = Path("data/clean/answers.json")

NIGHT_STORE_COST_PER_NIGHT = 2300.0
LAUNCH_NIGHTS = 56
STORES_PER_CITY = 4
TOTAL_NIGHT_STORES = 16
TOTAL_STORE_COST = TOTAL_NIGHT_STORES * LAUNCH_NIGHTS * NIGHT_STORE_COST_PER_NIGHT
CITY_STORE_COST = STORES_PER_CITY * LAUNCH_NIGHTS * NIGHT_STORE_COST_PER_NIGHT


def welch_diff_ci(x_treat: np.ndarray, x_ctrl: np.ndarray, alpha: float = 0.05) -> dict:
    """Two-sample Welch t-test and 95% CI for mean(treat) - mean(ctrl)."""
    n1, n0 = len(x_treat), len(x_ctrl)
    m1, m0 = float(np.mean(x_treat)), float(np.mean(x_ctrl))
    v1, v0 = float(np.var(x_treat, ddof=1)), float(np.var(x_ctrl, ddof=1))
    diff = m1 - m0
    se = math.sqrt(v1 / n1 + v0 / n0)
    if se == 0:
        return {
            "treat_mean": m1,
            "ctrl_mean": m0,
            "diff": diff,
            "se": 0.0,
            "ci_low": diff,
            "ci_high": diff,
            "rel_lift_pct": 0.0 if m0 == 0 else (diff / m0) * 100.0,
            "rel_ci_low_pct": 0.0,
            "rel_ci_high_pct": 0.0,
            "p_value": 1.0,
        }
    t_stat, p_val = stats.ttest_ind(x_treat, x_ctrl, equal_var=False)
    df_num = (v1 / n1 + v0 / n0) ** 2
    df_den = ((v1 / n1) ** 2) / (n1 - 1) + ((v0 / n0) ** 2) / (n0 - 1)
    df_welch = df_num / df_den
    t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df_welch))
    ci_low = diff - t_crit * se
    ci_high = diff + t_crit * se

    # Delta-method 95% CI for relative lift (m1/m0 - 1) assuming independent groups
    if m0 != 0:
        rel = diff / m0
        ratio_se = math.sqrt((v1 / n1) / (m0**2) + ((m1**2) * (v0 / n0)) / (m0**4))
        rel_ci_low = (rel - t_crit * ratio_se) * 100.0
        rel_ci_high = (rel + t_crit * ratio_se) * 100.0
        rel_pct = rel * 100.0
    else:
        rel_pct, rel_ci_low, rel_ci_high = None, None, None

    return {
        "treat_mean": m1,
        "ctrl_mean": m0,
        "diff": diff,
        "se": se,
        "t_stat": float(t_stat),
        "ci_low": ci_low,
        "ci_high": ci_high,
        "rel_lift_pct": rel_pct,
        "rel_ci_low_pct": rel_ci_low,
        "rel_ci_high_pct": rel_ci_high,
        "p_value": float(p_val),
    }


def prop_diff_ci(k1: int, n1: int, k0: int, n0: int, alpha: float = 0.05) -> dict:
    """Two-proportion z-test (pooled) and Wald 95% CI for p1 - p0 (in proportions)."""
    p1 = k1 / n1
    p0 = k0 / n0
    diff = p1 - p0
    p_pool = (k1 + k0) / (n1 + n0)
    se_pool = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n0))
    se_unpool = math.sqrt(p1 * (1.0 - p1) / n1 + p0 * (1.0 - p0) / n0)
    z_crit = float(stats.norm.ppf(1.0 - alpha / 2.0))
    z_stat = 0.0 if se_pool == 0 else diff / se_pool
    p_val = 1.0 if se_pool == 0 else float(2.0 * (1.0 - stats.norm.cdf(abs(z_stat))))

    ci_low = diff - z_crit * se_unpool
    ci_high = diff + z_crit * se_unpool

    # Delta-method CI for relative lift
    if p0 > 0:
        rel = diff / p0
        var_p1 = p1 * (1.0 - p1) / n1
        var_p0 = p0 * (1.0 - p0) / n0
        ratio_se = math.sqrt(var_p1 / (p0**2) + (p1**2 * var_p0) / (p0**4))
        rel_pct = rel * 100.0
        rel_ci_low = (rel - z_crit * ratio_se) * 100.0
        rel_ci_high = (rel + z_crit * ratio_se) * 100.0
    else:
        rel_pct, rel_ci_low, rel_ci_high = None, None, None

    return {
        "treat_count": int(k1),
        "treat_n": int(n1),
        "treat_rate": p1,
        "ctrl_count": int(k0),
        "ctrl_n": int(n0),
        "ctrl_rate": p0,
        "diff": diff,
        "z_stat": z_stat,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "rel_lift_pct": rel_pct,
        "rel_ci_low_pct": rel_ci_low,
        "rel_ci_high_pct": rel_ci_high,
        "p_value": p_val,
    }


def main() -> None:
    con = duckdb.connect()

    # Load order-level enriched table (all 16 weeks)
    orders = con.execute(
        """
        SELECT
            o.*,
            r.rider_cost_per_order,
            e.experiment_group,
            0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
            0.22 * o.refund_amount AS refund_margin_loss,
            (0.22 * (o.gmv - o.discount) + o.delivery_fee)
                - r.rider_cost_per_order
                - 7.0 AS var_cm
        FROM read_parquet('data/clean/orders_clean.parquet') o
        JOIN read_csv_auto('data/raw/cost_rider_by_hour.csv') r
          ON o.hour_ist = r.hour
        JOIN read_csv_auto('data/raw/experiment_assignment.csv') e
          ON o.customer_id = e.customer_id
        """
    ).fetchdf()

    # Load all 42,000 assigned users with city & signup_date
    users = con.execute(
        """
        SELECT
            e.customer_id,
            e.experiment_group,
            e.assigned_at::DATE AS assigned_at,
            c.city,
            c.signup_date::DATE AS signup_date
        FROM read_csv_auto('data/raw/experiment_assignment.csv') e
        JOIN read_csv_auto('data/raw/customers.csv') c
          ON e.customer_id = c.customer_id
        """
    ).fetchdf()

    users["tenure_days_at_launch"] = (
        pd.Timestamp("2026-09-28") - pd.to_datetime(users["signup_date"])
    ).dt.days

    # Split orders into pre-launch and post-launch (day & night)
    pre = orders[~orders["since_launch"]]
    post = orders[orders["since_launch"]]
    post_night = post[post["is_night"]]
    post_day = post[~post["is_night"]]

    # Aggregate user-level pre-launch metrics (LEFT JOIN via merge -> zeros included)
    pre_u = (
        pre.groupby("customer_id", as_index=False)
        .agg(
            pre_orders=("order_id", "count"),
            pre_gmv=("gmv", "sum"),
            pre_discount=("discount", "sum"),
            pre_refund=("refund_amount", "sum"),
            pre_var_cm=("var_cm", "sum"),
            pre_on_time=("is_on_time", "sum"),
        )
    )
    post_n_u = (
        post_night.groupby("customer_id", as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            night_gmv=("gmv", "sum"),
            night_discount=("discount", "sum"),
            night_fee=("delivery_fee", "sum"),
            night_refund=("refund_amount", "sum"),
            night_var_cm=("var_cm", "sum"),
            night_on_time=("is_on_time", "sum"),
        )
    )
    post_d_u = (
        post_day.groupby("customer_id", as_index=False)
        .agg(
            day_orders=("order_id", "count"),
            day_gmv=("gmv", "sum"),
            day_var_cm=("var_cm", "sum"),
        )
    )

    u = (
        users.merge(pre_u, on="customer_id", how="left")
        .merge(post_n_u, on="customer_id", how="left")
        .merge(post_d_u, on="customer_id", how="left")
    )
    fill_cols = [
        "pre_orders", "pre_gmv", "pre_discount", "pre_refund", "pre_var_cm", "pre_on_time",
        "night_orders", "night_gmv", "night_discount", "night_fee", "night_refund", "night_var_cm", "night_on_time",
        "day_orders", "day_gmv", "day_var_cm",
    ]
    u[fill_cols] = u[fill_cols].fillna(0.0)
    u["pre_converted"] = (u["pre_orders"] >= 1).astype(int)
    u["night_converted"] = (u["night_orders"] >= 1).astype(int)
    u["night_repeat"] = (u["night_orders"] >= 2).astype(int)
    u["total_post_orders"] = u["night_orders"] + u["day_orders"]
    u["total_post_var_cm"] = u["night_var_cm"] + u["day_var_cm"]

    # Shared fixed store cost per assigned user (same for every user -> unbiased)
    n_total = len(u)
    fixed_store_per_user = TOTAL_STORE_COST / n_total
    u["night_profit_user_share"] = u["night_var_cm"] - fixed_store_per_user
    u["total_profit_user_share"] = u["total_post_var_cm"] - fixed_store_per_user

    fd = u[u["experiment_group"] == "free_delivery"]
    ct = u[u["experiment_group"] == "control"]
    n_fd, n_ct = len(fd), len(ct)

    # 1. RANDOMISATION & BALANCE CHECKS
    srm_chi2, srm_p = stats.chisquare([n_fd, n_ct], [n_total / 2, n_total / 2])
    city_ct = pd.crosstab(u["experiment_group"], u["city"])
    city_chi2, city_p, _, _ = stats.chi2_contingency(city_ct)

    pre_fd_ord = pre[pre["experiment_group"] == "free_delivery"]
    pre_ct_ord = pre[pre["experiment_group"] == "control"]

    randomisation = {
        "n_free_delivery": int(n_fd),
        "n_control": int(n_ct),
        "n_total": int(n_total),
        "share_free_delivery_pct": round(100.0 * n_fd / n_total, 3),
        "srm_chi2": round(float(srm_chi2), 4),
        "srm_p_value": round(float(srm_p), 4),
        "city_chi2": round(float(city_chi2), 4),
        "city_p_value": round(float(city_p), 4),
        "city_breakdown": {
            city: {
                "free_delivery": int(city_ct.loc["free_delivery", city]),
                "control": int(city_ct.loc["control", city]),
                "fd_share_pct": round(
                    100.0
                    * city_ct.loc["free_delivery", city]
                    / (city_ct.loc["free_delivery", city] + city_ct.loc["control", city]),
                    2,
                ),
            }
            for city in sorted(city_ct.columns)
        },
        "tenure_days_at_launch": welch_diff_ci(
            fd["tenure_days_at_launch"].to_numpy(), ct["tenure_days_at_launch"].to_numpy()
        ),
        "pre_launch_conversion": prop_diff_ci(
            int(fd["pre_converted"].sum()), n_fd, int(ct["pre_converted"].sum()), n_ct
        ),
        "pre_launch_orders_per_user": welch_diff_ci(
            fd["pre_orders"].to_numpy(), ct["pre_orders"].to_numpy()
        ),
        "pre_launch_gmv_per_user": welch_diff_ci(
            fd["pre_gmv"].to_numpy(), ct["pre_gmv"].to_numpy()
        ),
        "pre_launch_var_cm_per_user": welch_diff_ci(
            fd["pre_var_cm"].to_numpy(), ct["pre_var_cm"].to_numpy()
        ),
        "pre_launch_aov_order_level": welch_diff_ci(
            pre_fd_ord["gmv"].to_numpy(), pre_ct_ord["gmv"].to_numpy()
        ),
        "pre_launch_discount_order_level": welch_diff_ci(
            pre_fd_ord["discount"].to_numpy(), pre_ct_ord["discount"].to_numpy()
        ),
        "pre_launch_on_time_order_level": prop_diff_ci(
            int(pre_fd_ord["is_on_time"].sum()), len(pre_fd_ord),
            int(pre_ct_ord["is_on_time"].sum()), len(pre_ct_ord),
        ),
        "pre_launch_refund_orders_order_level": prop_diff_ci(
            int(pre_fd_ord["is_refunded"].sum()), len(pre_fd_ord),
            int(pre_ct_ord["is_refunded"].sum()), len(pre_ct_ord),
        ),
        "pre_launch_night_orders_fd": int(pre_fd_ord["is_night"].sum()),
        "pre_launch_night_orders_ctrl": int(pre_ct_ord["is_night"].sum()),
    }

    # 2. COMPLIANCE CHECK (fees actually charged)
    pn_fd = post_night[post_night["experiment_group"] == "free_delivery"]
    pn_ct = post_night[post_night["experiment_group"] == "control"]
    pd_fd = post_day[post_day["experiment_group"] == "free_delivery"]
    pd_ct = post_day[post_day["experiment_group"] == "control"]

    compliance = {
        "night_free_delivery_fees": {str(k): int(v) for k, v in pn_fd["delivery_fee"].value_counts().to_dict().items()},
        "night_control_fees": {str(k): int(v) for k, v in pn_ct["delivery_fee"].value_counts().to_dict().items()},
        "day_free_delivery_fees": {str(k): int(v) for k, v in pd_fd["delivery_fee"].value_counts().to_dict().items()},
        "day_control_fees": {str(k): int(v) for k, v in pd_ct["delivery_fee"].value_counts().to_dict().items()},
    }

    # 3. POST-LAUNCH TREATMENT EFFECTS (USER-LEVEL & ORDER-LEVEL)
    fd_buyers = fd[fd["night_orders"] >= 1]
    ct_buyers = ct[ct["night_orders"] >= 1]

    effects = {
        "night_conversion_user": prop_diff_ci(
            int(fd["night_converted"].sum()), n_fd, int(ct["night_converted"].sum()), n_ct
        ),
        "night_orders_per_user": welch_diff_ci(
            fd["night_orders"].to_numpy(), ct["night_orders"].to_numpy()
        ),
        "night_gmv_per_user": welch_diff_ci(
            fd["night_gmv"].to_numpy(), ct["night_gmv"].to_numpy()
        ),
        "night_var_cm_per_user": welch_diff_ci(
            fd["night_var_cm"].to_numpy(), ct["night_var_cm"].to_numpy()
        ),
        "night_profit_per_user_shared_store": welch_diff_ci(
            fd["night_profit_user_share"].to_numpy(), ct["night_profit_user_share"].to_numpy()
        ),
        "day_orders_per_user": welch_diff_ci(
            fd["day_orders"].to_numpy(), ct["day_orders"].to_numpy()
        ),
        "day_var_cm_per_user": welch_diff_ci(
            fd["day_var_cm"].to_numpy(), ct["day_var_cm"].to_numpy()
        ),
        "total_orders_per_user": welch_diff_ci(
            fd["total_post_orders"].to_numpy(), ct["total_post_orders"].to_numpy()
        ),
        "total_profit_per_user_shared_store": welch_diff_ci(
            fd["total_profit_user_share"].to_numpy(), ct["total_profit_user_share"].to_numpy()
        ),
        "night_orders_per_night_buyer": welch_diff_ci(
            fd_buyers["night_orders"].to_numpy(), ct_buyers["night_orders"].to_numpy()
        ),
        "night_repeat_among_buyers": prop_diff_ci(
            int(fd_buyers["night_repeat"].sum()), len(fd_buyers),
            int(ct_buyers["night_repeat"].sum()), len(ct_buyers),
        ),
        "night_aov_order_level": welch_diff_ci(
            pn_fd["gmv"].to_numpy(), pn_ct["gmv"].to_numpy()
        ),
        "night_discount_order_level": welch_diff_ci(
            pn_fd["discount"].to_numpy(), pn_ct["discount"].to_numpy()
        ),
        "night_var_cm_order_level": welch_diff_ci(
            pn_fd["var_cm"].to_numpy(), pn_ct["var_cm"].to_numpy()
        ),
        "night_on_time_order_level": prop_diff_ci(
            int(pn_fd["is_on_time"].sum()), len(pn_fd),
            int(pn_ct["is_on_time"].sum()), len(pn_ct),
        ),
        "night_refunded_share_order_level": prop_diff_ci(
            int(pn_fd["is_refunded"].sum()), len(pn_fd),
            int(pn_ct["is_refunded"].sum()), len(pn_ct),
        ),
    }

    # Verify Q12 exact match against answers.json
    answers = json.loads(ANSWERS_PATH.read_text(encoding="utf-8"))
    q12 = answers["questions"]["Q12"]["rows"][0]
    assert int(fd["night_orders"].sum()) == int(q12["free_delivery_night_orders"])
    assert int(ct["night_orders"].sum()) == int(q12["control_night_orders"])
    assert abs(effects["night_orders_per_user"]["rel_lift_pct"] - float(q12["lift_pct"])) < 0.01

    # 4. CITY-LEVEL TREATMENT EFFECTS
    city_effects = []
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        uc = u[u["city"] == city]
        fc = uc[uc["experiment_group"] == "free_delivery"]
        cc = uc[uc["experiment_group"] == "control"]
        ord_res = welch_diff_ci(fc["night_orders"].to_numpy(), cc["night_orders"].to_numpy())
        vcm_res = welch_diff_ci(fc["night_var_cm"].to_numpy(), cc["night_var_cm"].to_numpy())
        conv_res = prop_diff_ci(int(fc["night_converted"].sum()), len(fc), int(cc["night_converted"].sum()), len(cc))
        city_effects.append({
            "city": city,
            "fd_users": len(fc),
            "ctrl_users": len(cc),
            "fd_night_orders": int(fc["night_orders"].sum()),
            "ctrl_night_orders": int(cc["night_orders"].sum()),
            "fd_orders_per_user": round(ord_res["treat_mean"], 4),
            "ctrl_orders_per_user": round(ord_res["ctrl_mean"], 4),
            "ord_diff": round(ord_res["diff"], 4),
            "ord_ci_low": round(ord_res["ci_low"], 4),
            "ord_ci_high": round(ord_res["ci_high"], 4),
            "ord_lift_pct": round(ord_res["rel_lift_pct"], 2),
            "ord_p_value": ord_res["p_value"],
            "conv_fd_pct": round(conv_res["treat_rate"] * 100, 2),
            "conv_ctrl_pct": round(conv_res["ctrl_rate"] * 100, 2),
            "conv_p_value": conv_res["p_value"],
            "fd_var_cm_per_user": round(vcm_res["treat_mean"], 2),
            "ctrl_var_cm_per_user": round(vcm_res["ctrl_mean"], 2),
            "var_cm_diff_per_user": round(vcm_res["diff"], 2),
            "var_cm_p_value": vcm_res["p_value"],
        })

    # 5. WEEKLY NOVELTY-EFFECT ANALYSIS (WEEKS 9-16)
    weekly_rows = []
    for wk in range(9, 17):
        pw = post_night[post_night["week_num"] == wk]
        wk_start = str(pd.to_datetime(pw["order_date"]).min().date())
        wu = pw.groupby("customer_id", as_index=False).agg(
            wk_orders=("order_id", "count"),
            wk_var_cm=("var_cm", "sum"),
        )
        m = u[["customer_id", "experiment_group"]].merge(wu, on="customer_id", how="left")
        m["wk_orders"] = m["wk_orders"].fillna(0.0)
        m["wk_var_cm"] = m["wk_var_cm"].fillna(0.0)
        m["wk_conv"] = (m["wk_orders"] >= 1).astype(int)

        fw = m[m["experiment_group"] == "free_delivery"]
        cw = m[m["experiment_group"] == "control"]
        ord_w = welch_diff_ci(fw["wk_orders"].to_numpy(), cw["wk_orders"].to_numpy())
        conv_w = prop_diff_ci(int(fw["wk_conv"].sum()), len(fw), int(cw["wk_conv"].sum()), len(cw))
        vcm_w = welch_diff_ci(fw["wk_var_cm"].to_numpy(), cw["wk_var_cm"].to_numpy())

        weekly_rows.append({
            "week_num": wk,
            "week_start": wk_start,
            "fd_orders": int(fw["wk_orders"].sum()),
            "ctrl_orders": int(cw["wk_orders"].sum()),
            "fd_orders_per_user": round(ord_w["treat_mean"], 5),
            "ctrl_orders_per_user": round(ord_w["ctrl_mean"], 5),
            "abs_diff": round(ord_w["diff"], 5),
            "ci_low": round(ord_w["ci_low"], 5),
            "ci_high": round(ord_w["ci_high"], 5),
            "lift_pct": round(ord_w["rel_lift_pct"], 2),
            "lift_ci_low_pct": round(ord_w["rel_ci_low_pct"], 2),
            "lift_ci_high_pct": round(ord_w["rel_ci_high_pct"], 2),
            "p_value": ord_w["p_value"],
            "conv_fd_pct": round(conv_w["treat_rate"] * 100, 2),
            "conv_ctrl_pct": round(conv_w["ctrl_rate"] * 100, 2),
            "fd_var_cm_per_user": round(vcm_w["treat_mean"], 2),
            "ctrl_var_cm_per_user": round(vcm_w["ctrl_mean"], 2),
            "var_cm_diff_per_user": round(vcm_w["diff"], 2),
        })

    # Formal novelty tests: (a) linear regression slope of weekly lift_pct over weeks 9-16
    wks = np.array([r["week_num"] for r in weekly_rows], dtype=float)
    lifts = np.array([r["lift_pct"] for r in weekly_rows], dtype=float)
    diffs = np.array([r["abs_diff"] for r in weekly_rows], dtype=float)
    slope_lift = stats.linregress(wks, lifts)
    slope_diff = stats.linregress(wks, diffs)

    # (b) Direct comparison: Early (Weeks 9-10) vs Late (Weeks 13-16) lift using user-level difference-in-differences
    early_pw = post_night[post_night["week_num"].isin([9, 10])].groupby("customer_id", as_index=False)["order_id"].count().rename(columns={"order_id": "early_ord"})
    late_pw = post_night[post_night["week_num"].isin([13, 14, 15, 16])].groupby("customer_id", as_index=False)["order_id"].count().rename(columns={"order_id": "late_ord"})
    w1_pw = post_night[post_night["week_num"] == 9].groupby("customer_id", as_index=False)["order_id"].count().rename(columns={"order_id": "w9_ord"})
    w8_pw = post_night[post_night["week_num"] == 16].groupby("customer_id", as_index=False)["order_id"].count().rename(columns={"order_id": "w16_ord"})
    nv = u[["customer_id", "experiment_group"]].merge(early_pw, on="customer_id", how="left").merge(late_pw, on="customer_id", how="left").merge(w1_pw, on="customer_id", how="left").merge(w8_pw, on="customer_id", how="left").fillna(0.0)
    nv["early_rate_pw"] = nv["early_ord"] / 2.0
    nv["late_rate_pw"] = nv["late_ord"] / 4.0
    nv["change_late_minus_early"] = nv["late_rate_pw"] - nv["early_rate_pw"]
    nv["change_w16_minus_w9"] = nv["w16_ord"] - nv["w9_ord"]
    nv_fd = nv[nv["experiment_group"] == "free_delivery"]
    nv_ct = nv[nv["experiment_group"] == "control"]
    did_early_late = welch_diff_ci(nv_fd["change_late_minus_early"].to_numpy(), nv_ct["change_late_minus_early"].to_numpy())
    did_w9_w16 = welch_diff_ci(nv_fd["change_w16_minus_w9"].to_numpy(), nv_ct["change_w16_minus_w9"].to_numpy())

    novelty_tests = {
        "lift_pct_slope_per_week": round(float(slope_lift.slope), 3),
        "lift_pct_slope_r2": round(float(slope_lift.rvalue ** 2), 3),
        "lift_pct_slope_p_value": float(slope_lift.pvalue),
        "abs_diff_slope_per_week": round(float(slope_diff.slope), 5),
        "abs_diff_slope_p_value": float(slope_diff.pvalue),
        "early_w9_10_vs_late_w13_16": {
            "early_lift_pct": round(
                100.0 * (nv_fd["early_rate_pw"].mean() - nv_ct["early_rate_pw"].mean()) / nv_ct["early_rate_pw"].mean(), 2
            ),
            "late_lift_pct": round(
                100.0 * (nv_fd["late_rate_pw"].mean() - nv_ct["late_rate_pw"].mean()) / nv_ct["late_rate_pw"].mean(), 2
            ),
            "early_fd_per_wk": round(float(nv_fd["early_rate_pw"].mean()), 5),
            "early_ctrl_per_wk": round(float(nv_ct["early_rate_pw"].mean()), 5),
            "late_fd_per_wk": round(float(nv_fd["late_rate_pw"].mean()), 5),
            "late_ctrl_per_wk": round(float(nv_ct["late_rate_pw"].mean()), 5),
            "did_diff_per_user_per_wk": round(did_early_late["diff"], 5),
            "did_ci_low": round(did_early_late["ci_low"], 5),
            "did_ci_high": round(did_early_late["ci_high"], 5),
            "did_p_value": float(did_early_late["p_value"]),
        },
        "w9_vs_w16_did": {
            "diff": round(did_w9_w16["diff"], 5),
            "ci_low": round(did_w9_w16["ci_low"], 5),
            "ci_high": round(did_w9_w16["ci_high"], 5),
            "p_value": float(did_w9_w16["p_value"]),
        },
    }

    # 6. TOTAL PROFIT PER ASSIGNED USER (BOTH ALLOCATIONS)
    fd_night_vcm = float(fd["night_var_cm"].sum())
    ct_night_vcm = float(ct["night_var_cm"].sum())
    fd_day_vcm = float(fd["day_var_cm"].sum())
    ct_day_vcm = float(ct["day_var_cm"].sum())

    store_cost_fd_user_share = TOTAL_STORE_COST * (n_fd / n_total)
    store_cost_ct_user_share = TOTAL_STORE_COST * (n_ct / n_total)
    total_night_ord = float(fd["night_orders"].sum() + ct["night_orders"].sum())
    store_cost_fd_ord_share = TOTAL_STORE_COST * (float(fd["night_orders"].sum()) / total_night_ord)
    store_cost_ct_ord_share = TOTAL_STORE_COST * (float(ct["night_orders"].sum()) / total_night_ord)

    profit_summary = {
        "total_store_cost_inr": TOTAL_STORE_COST,
        "fixed_store_cost_per_assigned_user_inr": round(fixed_store_per_user, 2),
        "user_share_allocation": {
            "free_delivery": {
                "assigned_users": n_fd,
                "night_var_cm_total": round(fd_night_vcm, 2),
                "night_var_cm_per_user": round(fd_night_vcm / n_fd, 2),
                "store_cost_total": round(store_cost_fd_user_share, 2),
                "store_cost_per_user": round(store_cost_fd_user_share / n_fd, 2),
                "night_profit_total": round(fd_night_vcm - store_cost_fd_user_share, 2),
                "night_profit_per_user": round((fd_night_vcm - store_cost_fd_user_share) / n_fd, 2),
                "day_var_cm_total": round(fd_day_vcm, 2),
                "day_var_cm_per_user": round(fd_day_vcm / n_fd, 2),
                "total_profit_total": round(fd_night_vcm + fd_day_vcm - store_cost_fd_user_share, 2),
                "total_profit_per_user": round((fd_night_vcm + fd_day_vcm - store_cost_fd_user_share) / n_fd, 2),
            },
            "control": {
                "assigned_users": n_ct,
                "night_var_cm_total": round(ct_night_vcm, 2),
                "night_var_cm_per_user": round(ct_night_vcm / n_ct, 2),
                "store_cost_total": round(store_cost_ct_user_share, 2),
                "store_cost_per_user": round(store_cost_ct_user_share / n_ct, 2),
                "night_profit_total": round(ct_night_vcm - store_cost_ct_user_share, 2),
                "night_profit_per_user": round((ct_night_vcm - store_cost_ct_user_share) / n_ct, 2),
                "day_var_cm_total": round(ct_day_vcm, 2),
                "day_var_cm_per_user": round(ct_day_vcm / n_ct, 2),
                "total_profit_total": round(ct_night_vcm + ct_day_vcm - store_cost_ct_user_share, 2),
                "total_profit_per_user": round((ct_night_vcm + ct_day_vcm - store_cost_ct_user_share) / n_ct, 2),
            },
        },
        "order_share_allocation_sensitivity": {
            "free_delivery_store_cost_total": round(store_cost_fd_ord_share, 2),
            "free_delivery_store_cost_per_user": round(store_cost_fd_ord_share / n_fd, 2),
            "free_delivery_night_profit_per_user": round((fd_night_vcm - store_cost_fd_ord_share) / n_fd, 2),
            "control_store_cost_total": round(store_cost_ct_ord_share, 2),
            "control_store_cost_per_user": round(store_cost_ct_ord_share / n_ct, 2),
            "control_night_profit_per_user": round((ct_night_vcm - store_cost_ct_ord_share) / n_ct, 2),
        },
    }

    # Check exact reconciliation of total night CM with Step 2/3 (official formula)
    q06_night_total = float(
        [r for r in answers["questions"]["Q06"]["rows"] if r["day_part"] == "night"][0]["total_cm_inr"]
    )
    total_reconciled_night_cm = (
        profit_summary["user_share_allocation"]["free_delivery"]["night_profit_total"]
        + profit_summary["user_share_allocation"]["control"]["night_profit_total"]
    )
    assert abs(total_reconciled_night_cm - q06_night_total) < 0.05, (
        total_reconciled_night_cm,
        q06_night_total,
    )

    # 7. COUNTERFACTUAL: DOES NIGHT BREAK EVEN IF EVERYONE PAYS Rs. 25?
    # Scale control group up to 100% of users (overall and per city)
    cf_rows = []
    for scope, cities_filter, store_nights_count, store_cost_val in [
        ("All 4 cities", ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"], TOTAL_NIGHT_STORES * LAUNCH_NIGHTS, TOTAL_STORE_COST),
        ("Bengaluru", ["Bengaluru"], STORES_PER_CITY * LAUNCH_NIGHTS, CITY_STORE_COST),
        ("Mumbai", ["Mumbai"], STORES_PER_CITY * LAUNCH_NIGHTS, CITY_STORE_COST),
        ("Gurugram", ["Gurugram"], STORES_PER_CITY * LAUNCH_NIGHTS, CITY_STORE_COST),
        ("Hyderabad", ["Hyderabad"], STORES_PER_CITY * LAUNCH_NIGHTS, CITY_STORE_COST),
    ]:
        u_sc = u[u["city"].isin(cities_filter)]
        c_sc = u_sc[u_sc["experiment_group"] == "control"]
        scale = len(u_sc) / len(c_sc)

        ctrl_ord_mean = float(c_sc["night_orders"].mean())
        ctrl_ord_se = float(c_sc["night_orders"].std(ddof=1) / math.sqrt(len(c_sc)))
        proj_orders = ctrl_ord_mean * len(u_sc)
        proj_orders_low = (ctrl_ord_mean - 1.96 * ctrl_ord_se) * len(u_sc)
        proj_orders_high = (ctrl_ord_mean + 1.96 * ctrl_ord_se) * len(u_sc)

        proj_opsn = proj_orders / store_nights_count
        proj_opsn_low = proj_orders_low / store_nights_count
        proj_opsn_high = proj_orders_high / store_nights_count

        ctrl_vcm_mean = float(c_sc["night_var_cm"].mean())
        ctrl_vcm_se = float(c_sc["night_var_cm"].std(ddof=1) / math.sqrt(len(c_sc)))
        proj_vcm_total = ctrl_vcm_mean * len(u_sc)
        proj_profit_total = proj_vcm_total - store_cost_val
        proj_profit_low = (ctrl_vcm_mean - 1.96 * ctrl_vcm_se) * len(u_sc) - store_cost_val
        proj_profit_high = (ctrl_vcm_mean + 1.96 * ctrl_vcm_se) * len(u_sc) - store_cost_val

        var_cm_per_order_ctrl = float(c_sc["night_var_cm"].sum() / c_sc["night_orders"].sum())
        be_opsn_ctrl = NIGHT_STORE_COST_PER_NIGHT / var_cm_per_order_ctrl

        # Also show counterfactual if EVERYONE got free delivery (for complete comparison)
        f_sc = u_sc[u_sc["experiment_group"] == "free_delivery"]
        fd_proj_orders = float(f_sc["night_orders"].mean()) * len(u_sc)
        fd_proj_opsn = fd_proj_orders / store_nights_count
        fd_proj_profit = float(f_sc["night_var_cm"].mean()) * len(u_sc) - store_cost_val

        cf_rows.append({
            "scope": scope,
            "total_users": int(len(u_sc)),
            "ctrl_users": int(len(c_sc)),
            "scale_factor": round(scale, 4),
            "store_nights": int(store_nights_count),
            "store_cost_inr": round(store_cost_val, 2),
            "ctrl_var_cm_per_order": round(var_cm_per_order_ctrl, 2),
            "be_orders_per_store_night_rs25": round(be_opsn_ctrl, 2),
            "proj_orders_all_rs25": round(proj_orders, 0),
            "proj_opsn_all_rs25": round(proj_opsn, 2),
            "proj_opsn_ci_low": round(proj_opsn_low, 2),
            "proj_opsn_ci_high": round(proj_opsn_high, 2),
            "proj_profit_all_rs25_inr": round(proj_profit_total, 2),
            "proj_profit_ci_low_inr": round(proj_profit_low, 2),
            "proj_profit_ci_high_inr": round(proj_profit_high, 2),
            "proj_cm_per_order_all_rs25": round(proj_profit_total / proj_orders, 2),
            "breaks_even_all_rs25": bool(proj_profit_total > 0),
            "all_free_proj_opsn": round(fd_proj_opsn, 2),
            "all_free_proj_profit_inr": round(fd_proj_profit, 2),
        })

    # Print key summaries
    print("=== 1. RANDOMISATION & BALANCE ===")
    print(f"Users: free_delivery={n_fd}, control={n_ct} (FD share={randomisation['share_free_delivery_pct']}%, SRM p={randomisation['srm_p_value']})")
    print(f"City balance chi2={randomisation['city_chi2']}, p={randomisation['city_p_value']}")
    for k in ["tenure_days_at_launch", "pre_launch_orders_per_user", "pre_launch_gmv_per_user", "pre_launch_aov_order_level", "pre_launch_discount_order_level"]:
        r = randomisation[k]
        print(f"  {k}: FD={r['treat_mean']:.4f}, Ctrl={r['ctrl_mean']:.4f}, diff={r['diff']:.4f}, p={r['p_value']:.4f}")
    pc = randomisation["pre_launch_conversion"]
    print(f"  pre_launch_conversion: FD={pc['treat_rate']*100:.2f}%, Ctrl={pc['ctrl_rate']*100:.2f}%, p={pc['p_value']:.4f}")
    print(f"  pre_launch_night_orders: FD={randomisation['pre_launch_night_orders_fd']}, Ctrl={randomisation['pre_launch_night_orders_ctrl']}")

    print("\n=== 2. COMPLIANCE ===")
    print(json.dumps(compliance, indent=2))

    print("\n=== 3. TREATMENT EFFECTS (SINCE LAUNCH) ===")
    for k, r in effects.items():
        if "treat_rate" in r:
            print(f"  {k}: FD={r['treat_rate']*100:.2f}%, Ctrl={r['ctrl_rate']*100:.2f}%, diff={r['diff']*100:+.2f} pp [{r['ci_low']*100:+.2f}, {r['ci_high']*100:+.2f}], lift={r['rel_lift_pct']:+.2f}%, p={r['p_value']:.4g}")
        else:
            print(f"  {k}: FD={r['treat_mean']:.4f}, Ctrl={r['ctrl_mean']:.4f}, diff={r['diff']:+.4f} [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}], lift={r['rel_lift_pct']:+.2f}%, p={r['p_value']:.4g}")

    print("\n=== 4. CITY EFFECTS ===")
    print(pd.DataFrame(city_effects).to_string(index=False))

    print("\n=== 5. WEEKLY NOVELTY CHECK ===")
    print(pd.DataFrame(weekly_rows).to_string(index=False))
    print("Novelty tests:", json.dumps(novelty_tests, indent=2))

    print("\n=== 6. PROFIT PER ASSIGNED USER ===")
    print(json.dumps(profit_summary, indent=2))

    print("\n=== 7. COUNTERFACTUAL: ALL USERS PAY Rs. 25 FEE ===")
    print(pd.DataFrame(cf_rows).to_string(index=False))

    payload = {
        "randomisation": randomisation,
        "compliance": compliance,
        "effects": effects,
        "city_effects": city_effects,
        "weekly_novelty": weekly_rows,
        "novelty_tests": novelty_tests,
        "profit_per_assigned_user": profit_summary,
        "counterfactual_all_rs25": cf_rows,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nSaved {OUT_PATH}")


if __name__ == "__main__":
    main()
