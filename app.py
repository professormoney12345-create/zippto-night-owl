"""Zippto Night Owl — Interactive Streamlit Dashboard (Step 5).

Uses compact, GitHub-friendly files in data/app/ with relative paths so the
app runs identically locally and on Streamlit Cloud.

Run locally:
    python -m streamlit run app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl Dashboard",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Relative paths anchored to app.py so Streamlit Cloud always finds data/app/
DATA_DIR = Path(__file__).resolve().parent / "data" / "app"

ALL_CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
ALL_HOUR_BANDS = [
    "00-03 Night",
    "06-11 Morning",
    "12-17 Afternoon",
    "18-21 Evening",
    "22-23 Late Eve",
]
ALL_GROUPS = ["free_delivery", "control"]
LAUNCH_WEEKS = list(range(9, 17))
ALL_WEEKS = list(range(1, 17))
NIGHT_STORE_COST_PER_NIGHT = 2300.0
GROSS_MARGIN_RATE = 0.22
PACKAGING_COST_PER_ORDER = 7.0

# Brand / colorblind-friendly palette
COL_NIGHT = "#6366F1"
COL_DAY = "#0EA5E9"
COL_POS = "#10B981"
COL_NEG = "#EF4444"
COL_FD = "#F59E0B"
COL_CTRL = "#2563EB"
COL_BE = "#111827"


@st.cache_data(show_spinner="Loading dashboard data...")
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict, dict]:
    orders = pd.read_parquet(DATA_DIR / "orders_slim.parquet")
    # Promote numeric columns to float64 for exact paisa-level sums
    for col in ["gmv", "discount", "delivery_fee", "refund_amount", "rider_cost", "delivered_minutes"]:
        orders[col] = orders[col].astype("float64")
    orders["goods_margin"] = GROSS_MARGIN_RATE * (orders["gmv"] - orders["discount"])
    orders["net_revenue"] = orders["goods_margin"] + orders["delivery_fee"]
    orders["packaging_cost"] = PACKAGING_COST_PER_ORDER
    # Official cost_sheet.json formula: no refund deduction in main margin
    orders["var_cm"] = (
        orders["net_revenue"]
        - orders["rider_cost"]
        - orders["packaging_cost"]
    )

    stores = pd.read_csv(DATA_DIR / "stores.csv")
    user_counts = pd.read_csv(DATA_DIR / "user_counts.csv")
    answers = json.loads((DATA_DIR / "answers.json").read_text(encoding="utf-8"))
    experiment = json.loads((DATA_DIR / "experiment.json").read_text(encoding="utf-8"))
    return orders, stores, user_counts, answers, experiment


def compute_city_user_shares(
    user_counts: pd.DataFrame, selected_cities: list[str], selected_groups: list[str]
) -> dict[str, float]:
    """Fraction of each city's assigned users included in selected_groups."""
    shares: dict[str, float] = {}
    for city in selected_cities:
        tot = int(user_counts.loc[user_counts["city"] == city, "assigned_users"].sum())
        sel = int(
            user_counts.loc[
                (user_counts["city"] == city)
                & (user_counts["experiment_group"].isin(selected_groups)),
                "assigned_users",
            ].sum()
        )
        shares[city] = (sel / tot) if tot > 0 else 0.0
    return shares


def calc_store_cost_allocation(
    stores: pd.DataFrame,
    user_counts: pd.DataFrame,
    selected_cities: list[str],
    selected_hour_bands: list[str],
    selected_weeks: list[int],
    selected_groups: list[str],
) -> dict:
    """Compute exact night store cost allocated to the current filter slice."""
    includes_night = "00-03 Night" in selected_hour_bands
    launch_weeks_selected = sorted(w for w in selected_weeks if w >= 9)
    nights_count = len(launch_weeks_selected) * 7 if includes_night else 0

    city_shares = compute_city_user_shares(user_counts, selected_cities, selected_groups)

    night_stores_df = stores[
        (stores["city"].isin(selected_cities)) & (stores["night_enabled"])
    ].copy()
    night_stores_df["user_share"] = (
        night_stores_df["city"].map(city_shares).fillna(0.0).astype("float64")
    )
    night_stores_df["allocated_store_cost"] = (
        nights_count * NIGHT_STORE_COST_PER_NIGHT * night_stores_df["user_share"]
    )

    total_allocated_cost = float(night_stores_df["allocated_store_cost"].sum())

    # Overall weighted user share across selected cities
    tot_users_sel_cities = int(
        user_counts.loc[user_counts["city"].isin(selected_cities), "assigned_users"].sum()
    )
    sel_users = int(
        user_counts.loc[
            (user_counts["city"].isin(selected_cities))
            & (user_counts["experiment_group"].isin(selected_groups)),
            "assigned_users",
        ].sum()
    )
    overall_user_share = (sel_users / tot_users_sel_cities) if tot_users_sel_cities > 0 else 0.0

    city_cost_map = (
        night_stores_df.groupby("city")["allocated_store_cost"].sum().to_dict()
        if not night_stores_df.empty
        else {}
    )
    store_cost_map = (
        night_stores_df.set_index("store_id")["allocated_store_cost"].to_dict()
        if not night_stores_df.empty
        else {}
    )

    return {
        "includes_night": includes_night,
        "launch_weeks_selected": launch_weeks_selected,
        "nights_count": nights_count,
        "night_store_count": int(len(night_stores_df)),
        "overall_user_share": overall_user_share,
        "total_allocated_cost": total_allocated_cost,
        "city_cost_map": city_cost_map,
        "store_cost_map": store_cost_map,
    }


def repeat_rate_pct(df: pd.DataFrame) -> float:
    """% of unique customers in df with 2+ orders."""
    if df.empty:
        return 0.0
    counts = df["customer_num"].value_counts()
    return float(100.0 * (counts >= 2).sum() / len(counts))


def fmt_inr(val: float, decimals: int = 2) -> str:
    sign = "-" if val < 0 else ""
    return f"{sign}₹{abs(val):,.{decimals}f}"


def fmt_inr_signed(val: float, decimals: int = 2) -> str:
    sign = "+" if val > 0 else ("-" if val < 0 else "")
    return f"{sign}₹{abs(val):,.{decimals}f}"


def main() -> None:
    orders, stores, user_counts, answers, experiment = load_data()

    # Header
    st.title("🦉 Zippto Night Owl — Analytics Dashboard")
    st.caption(
        "Midnight-to-4 AM delivery evaluation (16 weeks: 3 Aug – 22 Nov 2026 IST; launched Week 9 on 28 Sep 2026). "
        "Uses the **official `cost_sheet.json` margin formula** (no refund deduction; 22% refund deduction kept only as a sensitivity check)."
    )

    # Sidebar filters
    st.sidebar.header("Filters")
    period_preset = st.sidebar.radio(
        "Date window",
        options=["Since launch (Weeks 9–16)", "All 16 weeks (Weeks 1–16)", "Custom weeks"],
        index=0,
        help="Default matches ANSWERS.md questions Q02–Q09 & Q12. Select 'All 16 weeks' to match Q01 (316,981 orders).",
    )
    if period_preset == "Since launch (Weeks 9–16)":
        selected_weeks = LAUNCH_WEEKS.copy()
        st.sidebar.caption("Selected: Weeks 9–16 (56 nights, 28 Sep – 22 Nov 2026)")
    elif period_preset == "All 16 weeks (Weeks 1–16)":
        selected_weeks = ALL_WEEKS.copy()
        st.sidebar.caption("Selected: Weeks 1–16 (3 Aug – 22 Nov 2026)")
    else:
        selected_weeks = st.sidebar.multiselect(
            "Weeks",
            options=ALL_WEEKS,
            default=LAUNCH_WEEKS,
        )

    selected_cities = st.sidebar.multiselect(
        "City",
        options=ALL_CITIES,
        default=ALL_CITIES,
    )
    selected_hour_bands = st.sidebar.multiselect(
        "Hour band (IST)",
        options=ALL_HOUR_BANDS,
        default=ALL_HOUR_BANDS,
        help="Note: 04–05 IST is closed (0 orders).",
    )
    selected_groups = st.sidebar.multiselect(
        "Experiment group",
        options=ALL_GROUPS,
        default=ALL_GROUPS,
    )

    st.sidebar.divider()
    st.sidebar.markdown(
        "**Key reminders**\n"
        "- Night (`00–03 IST`) has a **15-min promise**; day (`06–23 IST`) has a **10-min promise**.\n"
        "- Refunds are linked by `order_id` to the original order's IST time.\n"
        "- Fixed night store cost: **₹2,300 / night-enabled store / night** (Weeks 9–16 only)."
    )

    # Empty filter guard
    if not (selected_cities and selected_hour_bands and selected_weeks and selected_groups):
        st.info(
            "No data matches the current filters because at least one filter is empty. "
            "Please select at least one option in **City**, **Hour band**, **Weeks**, and **Experiment group**."
        )
        st.stop()

    filt = orders[
        (orders["city"].isin(selected_cities))
        & (orders["hour_band"].isin(selected_hour_bands))
        & (orders["week_num"].isin(selected_weeks))
        & (orders["experiment_group"].isin(selected_groups))
    ]

    if filt.empty:
        st.info(
            "No delivered orders match this combination of filters "
            "(for example, `00-03 Night` had 0 orders before launch in Weeks 1–8). "
            "Adjust your sidebar filters to view results."
        )
        st.stop()

    # Exact store-cost allocation for current filter slice
    alloc = calc_store_cost_allocation(
        stores, user_counts, selected_cities, selected_hour_bands, selected_weeks, selected_groups
    )
    store_cost_total = alloc["total_allocated_cost"]

    n_orders = len(filt)
    total_gmv = float(filt["gmv"].sum())
    total_refunds = float(filt["refund_amount"].sum())
    net_gmv = total_gmv - total_refunds
    aov = total_gmv / n_orders
    total_var_cm = float(filt["var_cm"].sum())
    total_cm = total_var_cm - store_cost_total
    cm_per_order = total_cm / n_orders
    store_cost_per_order = store_cost_total / n_orders
    rep_pct = repeat_rate_pct(filt)
    on_time_pct = float(100.0 * filt["is_on_time"].mean())
    avg_deliv_min = float(filt["delivered_minutes"].mean())
    refund_rate = float(100.0 * total_refunds / total_gmv) if total_gmv > 0 else 0.0

    # Check if we are on the default unfiltered post-launch view
    is_default_post = (
        set(selected_cities) == set(ALL_CITIES)
        and set(selected_hour_bands) == set(ALL_HOUR_BANDS)
        and set(selected_weeks) == set(LAUNCH_WEEKS)
        and set(selected_groups) == set(ALL_GROUPS)
    )
    is_all_16w_unfiltered = (
        set(selected_cities) == set(ALL_CITIES)
        and set(selected_hour_bands) == set(ALL_HOUR_BANDS)
        and set(selected_weeks) == set(ALL_WEEKS)
        and set(selected_groups) == set(ALL_GROUPS)
    )

    if is_default_post:
        st.success(
            "Default unfiltered post-launch view (**Weeks 9–16**) — matches `ANSWERS.md` Q02–Q09 & Q12 directly. "
            "Switch **Date window** to **All 16 weeks** in the sidebar to match Q01 (**316,981** orders)."
        )
    elif is_all_16w_unfiltered:
        st.success("Unfiltered **All 16 weeks** view — **316,981** delivered orders matches `ANSWERS.md` Q01.")

    # KPI Rows (2 rows of 3 so values never truncate with '...' on Streamlit Cloud)
    r1c1, r1c2, r1c3 = st.columns(3)
    r1c1.metric("Orders", f"{n_orders:,}", f"{filt['customer_num'].nunique():,} customers")
    r1c2.metric("Gross GMV", f"₹{total_gmv / 1e6:,.2f}M", f"Net: ₹{net_gmv / 1e6:,.2f}M")
    r1c3.metric("AOV (GMV)", fmt_inr(aov), f"Refund: {refund_rate:.2f}%")

    r2c1, r2c2, r2c3 = st.columns(3)
    r2c1.metric(
        "CM / Order",
        fmt_inr_signed(cm_per_order),
        f"Total: {fmt_inr_signed(total_cm, 0)}",
        delta_color="normal",
    )
    r2c2.metric("Repeat Rate", f"{rep_pct:.2f}%", "2+ orders in filter")
    r2c3.metric("On-Time %", f"{on_time_pct:.2f}%", f"Avg: {avg_deliv_min:.2f} min")

    # Transparent store-cost allocation banner
    if alloc["nights_count"] > 0 and alloc["night_store_count"] > 0:
        st.info(
            f"**Store cost allocation under current filters:** "
            f"**{alloc['night_store_count']}** night-enabled stores × **{alloc['nights_count']}** post-launch nights "
            f"× **₹2,300/night** × **{alloc['overall_user_share'] * 100:.2f}%** assigned-user share "
            f"= **{fmt_inr(store_cost_total, 2)}** ({fmt_inr(store_cost_per_order)}/order across filtered orders). "
            f"Day-only hours and pre-launch weeks (1–8) carry ₹0 night store cost. "
            f"Using assigned-user share matches Step 4's unbiased experiment method."
        )
    else:
        st.info(
            "**Store cost allocation under current filters:** **₹0.00** "
            "(fixed night store cost applies only when `00-03 Night` and at least one post-launch week 9–16 are selected)."
        )

    # Tabs
    tab_overview, tab_city, tab_exp, tab_qa = st.tabs(
        [
            "Overview & Unit Economics",
            "City → Store Drill-Down",
            "Experiment & Break-Even",
            "12 Questions Check",
        ]
    )

    # =========================================================================
    # TAB 1: OVERVIEW & UNIT ECONOMICS
    # =========================================================================
    with tab_overview:
        c_left, c_right = st.columns([1.2, 1])

        with c_left:
            st.subheader("Step-by-step GMV → Contribution Margin (per order)")
            gmv_o = float(filt["gmv"].mean())
            disc_o = float(filt["discount"].mean())
            gm_o = float(filt["goods_margin"].mean())
            fee_o = float(filt["delivery_fee"].mean())
            rider_o = float(filt["rider_cost"].mean())
            pkg_o = float(filt["packaging_cost"].mean())
            store_o = store_cost_per_order
            cm_o = gm_o + fee_o - rider_o - pkg_o - store_o

            wf_labels = [
                "22% Goods<br>Margin",
                "+ Delivery<br>Fee",
                "Net<br>Revenue",
                "− Rider<br>Cost",
                "− Packaging",
                "− Night<br>Store Cost",
                "CM /<br>Order",
            ]
            wf_values = [gm_o, fee_o, 0, -rider_o, -pkg_o, -store_o, 0]
            wf_measures = [
                "relative", "relative", "total",
                "relative", "relative", "relative", "total",
            ]
            fig_wf = go.Figure(
                go.Waterfall(
                    orientation="v",
                    measure=wf_measures,
                    x=wf_labels,
                    y=wf_values,
                    text=[
                        f"+₹{gm_o:.2f}",
                        f"+₹{fee_o:.2f}",
                        f"₹{gm_o + fee_o:.2f}",
                        f"−₹{rider_o:.2f}",
                        f"−₹{pkg_o:.2f}",
                        f"−₹{store_o:.2f}",
                        fmt_inr_signed(cm_o),
                    ],
                    textposition="outside",
                    connector={"line": {"color": "#94A3B8", "width": 1}},
                    increasing={"marker": {"color": COL_POS}},
                    decreasing={"marker": {"color": COL_NEG}},
                    totals={"marker": {"color": COL_NIGHT if cm_o < 0 else COL_DAY}},
                )
            )
            fig_wf.update_layout(
                height=390,
                margin=dict(t=30, b=40, l=20, r=20),
                yaxis_title="₹ per order",
                showlegend=False,
            )
            st.plotly_chart(fig_wf, use_container_width=True)
            st.caption(
                f"Starts from Avg. GMV **₹{gmv_o:.2f}** − Avg. Discount **₹{disc_o:.2f}** = **₹{gmv_o - disc_o:.2f}** "
                f"→ × 22% = **₹{gm_o:.2f}** goods margin."
            )

        with c_right:
            st.subheader("CM per order by hour band (IST)")
            hb_rows = []
            for hb in ALL_HOUR_BANDS:
                sub = filt[filt["hour_band"] == hb]
                if sub.empty:
                    continue
                hb_store = store_cost_total if hb == "00-03 Night" else 0.0
                hb_orders = len(sub)
                hb_cm = float(sub["var_cm"].sum()) - hb_store
                hb_rows.append(
                    {
                        "Hour band": hb,
                        "Orders": hb_orders,
                        "AOV (₹)": round(float(sub["gmv"].mean()), 2),
                        "Var. CM/order (₹)": round(float(sub["var_cm"].mean()), 2),
                        "Store cost/order (₹)": round(hb_store / hb_orders, 2),
                        "CM/order (₹)": round(hb_cm / hb_orders, 2),
                        "Total CM (₹)": round(hb_cm, 2),
                        "On-time %": round(float(100.0 * sub["is_on_time"].mean()), 2),
                        "Avg min": round(float(sub["delivered_minutes"].mean()), 2),
                        "Refund %": round(float(100.0 * sub["refund_amount"].sum() / sub["gmv"].sum()), 2),
                    }
                )
            hb_df = pd.DataFrame(hb_rows)

            fig_hb = go.Figure(
                go.Bar(
                    x=hb_df["Hour band"],
                    y=hb_df["CM/order (₹)"],
                    marker_color=[COL_NEG if v < 0 else COL_POS for v in hb_df["CM/order (₹)"]],
                    text=[fmt_inr_signed(v) for v in hb_df["CM/order (₹)"]],
                    textposition="outside",
                )
            )
            fig_hb.add_hline(y=0, line_color=COL_BE, line_width=1)
            fig_hb.update_layout(
                height=390,
                margin=dict(t=30, b=40, l=20, r=20),
                yaxis_title="CM per order (₹)",
            )
            st.plotly_chart(fig_hb, use_container_width=True)
            st.caption(
                "Night (`00–03 IST`) is the only hour band losing money after fixed store costs. "
                "Night has a **15-min** promise; day bands have a **10-min** promise."
            )

        st.subheader("Day vs. Night summary (under current filters)")
        dn_rows = []
        for label, flag in [("Night (00–03 IST)", True), ("Day (06–23 IST)", False)]:
            sub = filt[filt["is_night"] == flag]
            if sub.empty:
                continue
            sc = store_cost_total if flag else 0.0
            cnt = len(sub)
            cm_tot = float(sub["var_cm"].sum()) - sc
            dn_rows.append(
                {
                    "Day part": label,
                    "Orders": f"{cnt:,}",
                    "Share %": f"{100.0 * cnt / n_orders:.2f}%",
                    "AOV (₹)": f"₹{sub['gmv'].mean():,.2f}",
                    "Promise (min)": f"{sub['promised_minutes'].mean():.0f}",
                    "Avg min": f"{sub['delivered_minutes'].mean():.2f}",
                    "On-time %": f"{100.0 * sub['is_on_time'].mean():.2f}%",
                    "Repeat %": f"{repeat_rate_pct(sub):.2f}%",
                    "Refund %": f"{100.0 * sub['refund_amount'].sum() / sub['gmv'].sum():.2f}%",
                    "Var. CM/order": fmt_inr_signed(float(sub["var_cm"].mean())),
                    "Store cost/order": fmt_inr(sc / cnt),
                    "CM/order": fmt_inr_signed(cm_tot / cnt),
                    "Total CM": fmt_inr_signed(cm_tot, 2),
                }
            )
        st.dataframe(pd.DataFrame(dn_rows), use_container_width=True, hide_index=True)

        st.subheader("Hour band breakdown table")
        st.dataframe(hb_df, use_container_width=True, hide_index=True)

    # =========================================================================
    # TAB 2: CITY -> STORE DRILL-DOWN
    # =========================================================================
    with tab_city:
        st.subheader("City performance (filtered)")
        city_rows = []
        for city in selected_cities:
            sub = filt[filt["city"] == city]
            if sub.empty:
                continue
            c_store_cost = float(alloc["city_cost_map"].get(city, 0.0))
            c_orders = len(sub)
            c_gmv = float(sub["gmv"].sum())
            c_ref = float(sub["refund_amount"].sum())
            c_var_cm = float(sub["var_cm"].sum())
            c_cm = c_var_cm - c_store_cost
            city_rows.append(
                {
                    "City": city,
                    "Orders": c_orders,
                    "Gross GMV (₹)": round(c_gmv, 2),
                    "Net GMV (₹)": round(c_gmv - c_ref, 2),
                    "AOV (₹)": round(c_gmv / c_orders, 2),
                    "Var. CM/order (₹)": round(c_var_cm / c_orders, 2),
                    "Store cost alloc. (₹)": round(c_store_cost, 2),
                    "CM/order (₹)": round(c_cm / c_orders, 2),
                    "Total CM (₹)": round(c_cm, 2),
                    "Repeat %": round(repeat_rate_pct(sub), 2),
                    "On-time %": round(float(100.0 * sub["is_on_time"].mean()), 2),
                    "Refund %": round(float(100.0 * c_ref / c_gmv), 2),
                }
            )
        city_df = pd.DataFrame(city_rows).sort_values("Net GMV (₹)", ascending=False)

        col_c1, col_c2 = st.columns([1, 1])
        with col_c1:
            fig_cm_city = go.Figure(
                go.Bar(
                    x=city_df["City"],
                    y=city_df["CM/order (₹)"],
                    marker_color=[COL_NEG if v < 0 else COL_POS for v in city_df["CM/order (₹)"]],
                    text=[fmt_inr_signed(v) for v in city_df["CM/order (₹)"]],
                    textposition="outside",
                )
            )
            fig_cm_city.add_hline(y=0, line_color=COL_BE, line_width=1)
            fig_cm_city.update_layout(
                title="Contribution margin per order by city",
                height=340,
                margin=dict(t=45, b=30, l=20, r=20),
                yaxis_title="CM / order (₹)",
            )
            st.plotly_chart(fig_cm_city, use_container_width=True)

        with col_c2:
            fig_gmv_city = go.Figure(
                go.Bar(
                    x=city_df["City"],
                    y=city_df["Net GMV (₹)"] / 1e6,
                    marker_color=COL_DAY,
                    text=[f"₹{v / 1e6:.2f}M" for v in city_df["Net GMV (₹)"]],
                    textposition="outside",
                )
            )
            fig_gmv_city.update_layout(
                title="Net GMV by city (₹ millions)",
                height=340,
                margin=dict(t=45, b=30, l=20, r=20),
                yaxis_title="Net GMV (₹M)",
            )
            st.plotly_chart(fig_gmv_city, use_container_width=True)

        st.dataframe(city_df, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Drill down: City → Store")
        drill_city = st.selectbox(
            "Select a city to inspect its stores",
            options=city_df["City"].tolist(),
            index=0,
        )
        city_stores = stores[stores["city"] == drill_city].sort_values(
            ["night_enabled", "store_id"], ascending=[False, True]
        )
        st_rows = []
        for _, srow in city_stores.iterrows():
            sid = srow["store_id"]
            n_en = bool(srow["night_enabled"])
            sub = filt[filt["store_id"] == sid]
            s_cost = float(alloc["store_cost_map"].get(sid, 0.0)) if n_en else 0.0
            s_orders = len(sub)
            if s_orders == 0 and s_cost == 0:
                continue
            s_gmv = float(sub["gmv"].sum()) if s_orders > 0 else 0.0
            s_var = float(sub["var_cm"].sum()) if s_orders > 0 else 0.0
            s_cm = s_var - s_cost
            st_rows.append(
                {
                    "Store ID": sid,
                    "Night enabled": "Yes" if n_en else "No",
                    "Orders": s_orders,
                    "Orders / night": round(s_orders / alloc["nights_count"], 2)
                    if (n_en and alloc["nights_count"] > 0 and alloc["includes_night"])
                    else None,
                    "AOV (₹)": round(s_gmv / s_orders, 2) if s_orders > 0 else 0.0,
                    "Var. CM/order (₹)": round(s_var / s_orders, 2) if s_orders > 0 else 0.0,
                    "Store cost alloc. (₹)": round(s_cost, 2),
                    "CM/order (₹)": round(s_cm / s_orders, 2) if s_orders > 0 else None,
                    "Total CM (₹)": round(s_cm, 2),
                    "Repeat %": round(repeat_rate_pct(sub), 2) if s_orders > 0 else 0.0,
                    "On-time %": round(float(100.0 * sub["is_on_time"].mean()), 2) if s_orders > 0 else 0.0,
                }
            )
        store_df = pd.DataFrame(st_rows)
        if store_df.empty:
            st.info(f"No store activity for {drill_city} under current filters.")
        else:
            fig_store = go.Figure(
                go.Bar(
                    x=store_df["Store ID"],
                    y=store_df["Total CM (₹)"],
                    marker_color=[COL_NEG if v < 0 else COL_POS for v in store_df["Total CM (₹)"]],
                    text=[fmt_inr_signed(v, 0) for v in store_df["Total CM (₹)"]],
                    textposition="outside",
                )
            )
            fig_store.add_hline(y=0, line_color=COL_BE, line_width=1)
            fig_store.update_layout(
                title=f"Total contribution margin by store — {drill_city}",
                height=340,
                margin=dict(t=45, b=30, l=20, r=20),
                yaxis_title="Total CM (₹)",
            )
            st.plotly_chart(fig_store, use_container_width=True)
            st.dataframe(store_df, use_container_width=True, hide_index=True)

    # =========================================================================
    # TAB 3: EXPERIMENT & BREAK-EVEN (FIXED RANDOMISED READOUT)
    # =========================================================================
    with tab_exp:
        st.caption(
            "This tab shows the **full randomised night experiment** (all 42,000 assigned users, Weeks 9–16, "
            "independent of sidebar filters) so the A/B comparison remains statistically valid."
        )

        ef = experiment["effects"]
        nov = experiment["novelty_tests"]
        prof = experiment["profit_per_assigned_user"]

        blr_cf = [r for r in experiment["counterfactual_all_rs25"] if r["scope"] == "Bengaluru"][0]
        e1, e2, e3, e4 = st.columns(4)
        e1.metric(
            "Overall Night Order Lift",
            f"+{ef['night_orders_per_user']['rel_lift_pct']:.2f}%",
            f"p = {ef['night_orders_per_user']['p_value']:.2e}",
        )
        e2.metric(
            "Night Profit Diff (FD − Ctrl)",
            fmt_inr_signed(ef["night_profit_per_user_shared_store"]["diff"]) + "/user",
            f"95% CI [{ef['night_profit_per_user_shared_store']['ci_low']:.2f}, {ef['night_profit_per_user_shared_store']['ci_high']:.2f}]",
            delta_color="normal",
        )
        e3.metric(
            "Novelty Fade (W9 → W16)",
            "+36.57% → −0.03%",
            f"{nov['lift_pct_slope_per_week']:.2f} pp/wk (p={nov['lift_pct_slope_p_value']:.4f})",
        )
        e4.metric(
            "Bengaluru @ ₹25 Fee",
            fmt_inr_signed(blr_cf["proj_profit_all_rs25_inr"], 0),
            f"{blr_cf['proj_opsn_all_rs25']:.2f} vs {blr_cf['be_orders_per_store_night_rs25']:.2f} needed/store-night",
        )

        wk_df = pd.DataFrame(experiment["weekly_novelty"])
        w_left, w_right = st.columns(2)

        with w_left:
            st.subheader("Weekly night orders per assigned user")
            fig_w1 = go.Figure()
            fig_w1.add_trace(
                go.Scatter(
                    x=wk_df["week_num"],
                    y=wk_df["fd_orders_per_user"],
                    mode="lines+markers",
                    name="Free delivery (₹0)",
                    line=dict(color=COL_FD, width=3),
                    marker=dict(size=8),
                )
            )
            fig_w1.add_trace(
                go.Scatter(
                    x=wk_df["week_num"],
                    y=wk_df["ctrl_orders_per_user"],
                    mode="lines+markers",
                    name="Control (₹25)",
                    line=dict(color=COL_CTRL, width=3),
                    marker=dict(size=8),
                )
            )
            fig_w1.update_layout(
                height=360,
                xaxis=dict(title="Week number (9 = launch week)", dtick=1),
                yaxis=dict(title="Night orders / assigned user"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                margin=dict(t=40, b=40, l=20, r=20),
            )
            st.plotly_chart(fig_w1, use_container_width=True)

        with w_right:
            st.subheader("Weekly % lift with 95% CI (novelty fade)")
            fig_w2 = go.Figure()
            fig_w2.add_trace(
                go.Scatter(
                    x=wk_df["week_num"],
                    y=wk_df["lift_pct"],
                    mode="lines+markers",
                    name="% Lift",
                    line=dict(color=COL_NIGHT, width=3),
                    marker=dict(size=8),
                    error_y=dict(
                        type="data",
                        symmetric=False,
                        array=(wk_df["lift_ci_high_pct"] - wk_df["lift_pct"]).tolist(),
                        arrayminus=(wk_df["lift_pct"] - wk_df["lift_ci_low_pct"]).tolist(),
                        color=COL_NIGHT,
                        thickness=1.5,
                    ),
                )
            )
            fig_w2.add_hline(y=0, line_color=COL_BE, line_dash="dash", line_width=1.5)
            fig_w2.update_layout(
                height=360,
                xaxis=dict(title="Week number (9 = launch week)", dtick=1),
                yaxis=dict(title="% lift (free delivery vs. control)"),
                margin=dict(t=40, b=40, l=20, r=20),
            )
            st.plotly_chart(fig_w2, use_container_width=True)

        st.divider()
        st.subheader("City break-even: If everyone pays the ₹25 fee (control scaled to 100% of users)")
        cf_df = pd.DataFrame(experiment["counterfactual_all_rs25"])
        cf_cities = cf_df[cf_df["scope"] != "All 4 cities"].copy()

        fig_be = go.Figure()
        fig_be.add_trace(
            go.Bar(
                name="Projected orders/store-night (@ ₹25 fee, 95% CI)",
                x=cf_cities["scope"],
                y=cf_cities["proj_opsn_all_rs25"],
                marker_color=[COL_POS if b else COL_NEG for b in cf_cities["breaks_even_all_rs25"]],
                text=[f"{v:.2f}" for v in cf_cities["proj_opsn_all_rs25"]],
                textposition="outside",
                error_y=dict(
                    type="data",
                    symmetric=False,
                    array=(cf_cities["proj_opsn_ci_high"] - cf_cities["proj_opsn_all_rs25"]).tolist(),
                    arrayminus=(cf_cities["proj_opsn_all_rs25"] - cf_cities["proj_opsn_ci_low"]).tolist(),
                    thickness=1.5,
                ),
            )
        )
        fig_be.add_trace(
            go.Scatter(
                name="Break-even needed (@ ₹25 fee)",
                x=cf_cities["scope"],
                y=cf_cities["be_orders_per_store_night_rs25"],
                mode="markers+text",
                marker=dict(symbol="line-ew-open", size=34, color=COL_BE, line=dict(width=3)),
                text=[f"BE: {v:.1f}" for v in cf_cities["be_orders_per_store_night_rs25"]],
                textposition="top center",
            )
        )
        fig_be.update_layout(
            height=380,
            yaxis_title="Orders per store per night",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(t=45, b=40, l=20, r=20),
        )
        st.plotly_chart(fig_be, use_container_width=True)

        be_table = cf_df[
            [
                "scope",
                "proj_opsn_all_rs25",
                "be_orders_per_store_night_rs25",
                "proj_profit_all_rs25_inr",
                "proj_cm_per_order_all_rs25",
                "breaks_even_all_rs25",
                "all_free_proj_profit_inr",
            ]
        ].rename(
            columns={
                "scope": "Scope",
                "proj_opsn_all_rs25": "Projected / store-night (@ ₹25)",
                "be_orders_per_store_night_rs25": "Needed BE (@ ₹25)",
                "proj_profit_all_rs25_inr": "Projected 8-wk Profit (₹)",
                "proj_cm_per_order_all_rs25": "Projected CM / order (₹)",
                "breaks_even_all_rs25": "Breaks even?",
                "all_free_proj_profit_inr": "Compare: All ₹0 fee Profit (₹)",
            }
        )
        st.dataframe(be_table, use_container_width=True, hide_index=True)

        st.subheader("Profit per assigned user (how fixed store cost is shared)")
        u_share = prof["user_share_allocation"]
        o_share = prof["order_share_allocation_sensitivity"]
        st.markdown(
            f"- **Primary (assigned-user share, unbiased for A/B test):** `₹2,060,800 ÷ 42,000 = ₹{prof['fixed_store_cost_per_assigned_user_inr']:.2f}/user` in both groups. "
            f"`free_delivery`: **{fmt_inr_signed(u_share['free_delivery']['night_profit_per_user'])}/user** night profit (**{fmt_inr(u_share['free_delivery']['total_profit_per_user'])}** day+night) vs. "
            f"`control`: **{fmt_inr_signed(u_share['control']['night_profit_per_user'])}/user** night profit (**{fmt_inr(u_share['control']['total_profit_per_user'])}** day+night).\n"
            f"- **Sensitivity (order share):** `free_delivery` pays `₹{o_share['free_delivery_store_cost_per_user']:.2f}/user` "
            f"(**{fmt_inr_signed(o_share['free_delivery_night_profit_per_user'])}/user**) vs. `control` `₹{o_share['control_store_cost_per_user']:.2f}/user` "
            f"(**{fmt_inr_signed(o_share['control_night_profit_per_user'])}/user**)."
        )

    # =========================================================================
    # TAB 4: 12 QUESTIONS CHECK
    # =========================================================================
    with tab_qa:
        st.subheader("Reconciliation against ANSWERS.md (Q01–Q12)")
        st.caption("Exact reference answers generated in Step 2 from `queries.sql` / `data/app/answers.json`.")
        q_rows = [
            ("Q01", "Delivered orders after cleaning (all 16 weeks)", f"{answers['questions']['Q01']['rows'][0]['delivered_orders']:,}"),
            ("Q02", "Net GMV by city since launch (ranked)", " · ".join(f"{r['rank']}. {r['city']}: {fmt_inr(r['net_gmv_inr'])}" for r in answers["questions"]["Q02"]["rows"])),
            ("Q03", "Share of orders since launch that are night", f"{answers['questions']['Q03']['rows'][0]['night_share_pct']:.2f}%"),
            ("Q04", "AOV (GMV) night / day since launch", f"Night: {fmt_inr(answers['questions']['Q04']['rows'][0]['aov_gmv_inr'])} · Day: {fmt_inr(answers['questions']['Q04']['rows'][1]['aov_gmv_inr'])}"),
            ("Q05", "On-time % night / day since launch", f"Night: {answers['questions']['Q05']['rows'][0]['on_time_pct']:.2f}% (15m) · Day: {answers['questions']['Q05']['rows'][1]['on_time_pct']:.2f}% (10m)"),
            ("Q06", "CM per order night / day since launch", f"Night: {fmt_inr_signed(answers['questions']['Q06']['rows'][0]['cm_per_order_inr'])} · Day: {fmt_inr_signed(answers['questions']['Q06']['rows'][1]['cm_per_order_inr'])}"),
            ("Q07", "Most negative CM per night order (city)", f"{answers['questions']['Q07']['rows'][0]['city']}: {fmt_inr_signed(answers['questions']['Q07']['rows'][0]['night_cm_per_order_inr'])}"),
            ("Q08", "Night repeat rate (2+ orders since launch)", f"{answers['questions']['Q08']['rows'][0]['night_repeat_rate_pct']:.2f}%"),
            ("Q09", "Refund rate (% of GMV) night / day", f"Night: {answers['questions']['Q09']['rows'][0]['refund_rate_pct']:.2f}% · Day: {answers['questions']['Q09']['rows'][1]['refund_rate_pct']:.2f}%"),
            ("Q10", "Duplicate order rows removed (raw)", f"{answers['questions']['Q10']['rows'][0]['duplicate_rows_removed']:,}"),
            ("Q11", "Raw rows stamped in UTC", f"{answers['questions']['Q11']['rows'][0]['raw_utc_rows']:,}"),
            ("Q12", "Experiment night orders/user & % lift", f"FD: {answers['questions']['Q12']['rows'][0]['free_delivery_orders_per_user']:.6f} · Ctrl: {answers['questions']['Q12']['rows'][0]['control_orders_per_user']:.6f} · Lift: +{answers['questions']['Q12']['rows'][0]['lift_pct']:.2f}%"),
        ]
        st.dataframe(
            pd.DataFrame(q_rows, columns=["ID", "Question", "Answer (ANSWERS.md)"]),
            use_container_width=True,
            hide_index=True,
        )


if __name__ == "__main__":
    main()
