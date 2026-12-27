# Free-Delivery Experiment Readout (Step 4)

All numbers below come directly from [experiment.py](experiment.py) (saved in [experiment.json](data/clean/experiment.json)) using cleaned delivered orders since launch (`2026-09-28 00:00 IST` to `2026-11-22 23:59 IST`, Weeks 9–16 = 8 weeks / 56 nights) and the **official `cost_sheet.json` margin formula** (no refund deduction; 22% refund deduction kept only as a sensitivity check).

## Executive takeaway (plain English)

1. **Free delivery raised night orders over the 8 weeks by +14.85%** (`0.7467` vs. `0.6501` orders per assigned user; `p = 1.66 × 10⁻¹⁰`), driven **mainly by existing night buyers** ordering more often (`3.47` vs. `3.07`, `+12.97%`, `p = 2.2 × 10⁻²⁹`). Conversion barely moved (`+0.35 pp`, `p = 0.377`), though a non-significant result does not prove zero effect.
2. **It did NOT pay for itself:** Giving up Rs. 25/order cut night variable CM/order by **−39.89%** (Rs. 37.26 vs. Rs. 61.99). Free delivery **lost Rs. 12.48 more per assigned user** on night profit (`−Rs. 21.25` vs. `−Rs. 8.77`, 95% CI `[−14.16, −10.80]`, `p = 5.5 × 10⁻⁴⁸`) and **−Rs. 7.47/user** across day + night (`p = 0.020`).
3. **Strong novelty effect:** Lift fell from **+36.57% in Week 9** (`p = 5.6 × 10⁻¹⁷`) by **−4.26 pp/week** (`p = 0.0022`) to **no significant lift by Week 16 (−0.03%, 95% CI −7.5% to +7.4%, `p = 0.994`)**.
4. **If everyone pays Rs. 25 (projections scaling control to 100% of users):** Overall pooled night still loses (**−Rs. 368,266**). **Bengaluru clears break-even** (`42.64` vs. `37.20` needed → **+Rs. 75,430**). **Mumbai is almost at break-even** (`36.70` vs. `37.14` needed → **−Rs. 6,086**, only **0.44 orders/store-night** short, 95% CI `−Rs. 36,899` to `+Rs. 24,728` crosses zero!). Hyderabad and Gurugram lose heavily.

---

## 1. Randomisation & Compliance Check

- **SRM check:** `21,098` `free_delivery` (`50.233%`) vs. `20,902` `control` (`49.767%`), `χ² = 0.9145`, **`p = 0.3389`** → **Pass**.
- **City balance:** `χ² = 2.4062`, **`p = 0.4925`** → **Pass**.
- **Pre-launch balance (Weeks 1–8):** Orders/user (`p = 0.8257`), GMV/user (`p = 0.5337`), AOV (`p = 0.1381`), discount (`p = 0.6373`), on-time (`p = 0.0815`), refund share (`p = 0.5172`) all pass; pre-launch night orders = `0` in both groups.
- **Two small pre-launch flags logged honestly:** `pre_launch_conversion` (`86.82%` vs. `85.77%`, `p = 0.0017`, mostly Bengaluru `+1.94 pp`, `p = 0.0008`; correlation with post-launch night orders is `r = 0.0023`) and `tenure` (`253.62` vs. `256.57` days, `p = 0.0088`).
- **Compliance:** **100%** (`15,754/15,754` FD night orders paid Rs. 0; `13,589/13,589` control night orders paid Rs. 25; all day orders paid Rs. 15).

---

## 2. Treatment Effects Since Launch (Weeks 9–16, zero-order users included)

| Metric | Level | `free_delivery` | `control` | Diff [95% CI] | % Lift | p-value |
|---|---|---:|---:|---|---:|---:|
| Night conversion % | User (`n=42k`) | 21.53% | 21.18% | +0.35 pp [−0.43, +1.14 pp] | +1.67% | 0.3773 |
| **Night orders / assigned user** *(Q12)* | User (`n=42k`) | **0.7467** | **0.6501** | **+0.0966** [+0.0670, +0.1262] | **+14.85%** | **1.66 × 10⁻¹⁰** |
| Night GMV / assigned user (Rs.) | User (`n=42k`) | 355.09 | 308.51 | +46.57 [+32.03, +61.11] | +15.10% | 3.47 × 10⁻¹⁰ |
| **Night variable CM / user (Rs.)** | User (`n=42k`) | **27.82** | **40.30** | **−12.48** [−14.16, −10.80] | **−30.96%** | **5.50 × 10⁻⁴⁸** |
| **Night profit / user** *(shared Rs. 49.07 store cost)* | User (`n=42k`) | **−21.25** | **−8.77** | **−12.48** [−14.16, −10.80] | — | **5.50 × 10⁻⁴⁸** |
| Day orders / assigned user | User (`n=42k`) | 3.4539 | 3.4213 | +0.0326 [−0.0260, +0.0912] | +0.95% | 0.2752 |
| Day variable CM / user (Rs.) | User (`n=42k`) | 336.55 | 331.54 | +5.01 [−1.07, +11.09] | +1.51% | 0.1062 |
| Total orders / user (day + night) | User (`n=42k`) | 4.2006 | 4.0714 | +0.1292 [+0.0635, +0.1949] | +3.17% | 0.00012 |
| **Total profit / user** *(day + night)* | User (`n=42k`) | **315.30** | **322.77** | **−7.47** [−13.77, −1.16] | **−2.31%** | **0.0204** |
| Night orders / *night buyer* | Buyers (`n=8,968`) | 3.4685 | 3.0703 | +0.3982 [+0.3291, +0.4674] | +12.97% | 2.17 × 10⁻²⁹ |
| Night AOV (GMV/order) | Order (`n=29,343`) | 475.54 | 474.54 | +0.99 [−4.19, +6.18] | +0.21% | 0.7072 |
| **Night variable CM / order** | Order (`n=29,343`) | **37.26** | **61.99** | **−24.73** [−25.86, −23.59] | **−39.89%** | **< 10⁻¹⁰⁰** |
| Night on-time % *(15-min promise)* | Order (`n=29,343`) | 80.36% | 80.26% | +0.10 pp [−0.81, +1.02 pp] | +0.13% | 0.8225 |
| Night % of orders with any refund | Order (`n=29,343`) | 4.68% | 4.56% | +0.13 pp [−0.35, +0.61 pp] | +2.84% | 0.5988 |

### By city (night orders & variable CM per assigned user)

| City | FD Orders/user | Ctrl Orders/user | Diff [95% CI] | % Lift | p-value | FD Var. CM/user | Ctrl Var. CM/user | Var. CM Diff/user | p-value |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| **Bengaluru** | 0.7359 | 0.6646 | +0.0713 [+0.0208, +0.1219] | +10.74% | 0.005675 | Rs. 28.24 | Rs. 41.09 | **−Rs. 12.85** | 2.00e-18 |
| **Mumbai** | 0.7681 | 0.6503 | +0.1178 [+0.0636, +0.1720] | +18.12% | 2.051e-05 | Rs. 28.01 | Rs. 40.27 | **−Rs. 12.26** | 3.31e-15 |
| **Gurugram** | 0.7654 | 0.6280 | +0.1374 [+0.0665, +0.2083] | +21.88% | 0.0001462 | Rs. 27.93 | Rs. 38.35 | **−Rs. 10.43** | 2.44e-07 |
| **Hyderabad** | 0.7124 | 0.6449 | +0.0675 [-0.0017, +0.1367] | +10.47% | 0.05577 | Rs. 26.58 | Rs. 40.81 | **−Rs. 14.23** | 3.81e-12 |

---

## 3. Novelty Effect Check (Week by Week, Weeks 9–16)

| Week | Start | FD Orders | Ctrl Orders | FD / user | Ctrl / user | Diff [95% CI] | **% Lift [95% CI]** | p-value | Var. CM Diff / user |
|---:|---|---:|---:|---:|---:|---|---|---:|---:|
| **9** | 2026-09-28 | 2,287 | 1,659 | 0.10840 | 0.07937 | +0.02903 [+0.0222, +0.0358] | **+36.57%** [+26.6, +46.5%] | 5.61e-17 | −Rs. 0.77 |
| **10** | 2026-10-05 | 2,117 | 1,649 | 0.10034 | 0.07889 | +0.02145 [+0.0149, +0.0280] | **+27.19%** [+17.9, +36.5%] | 1.31e-10 | −Rs. 1.18 |
| **11** | 2026-10-12 | 2,012 | 1,779 | 0.09536 | 0.08511 | +0.01025 [+0.0037, +0.0169] | **+12.05%** [+3.9, +20.2%] | 0.00233 | −Rs. 1.76 |
| **12** | 2026-10-19 | 1,908 | 1,652 | 0.09044 | 0.07904 | +0.01140 [+0.0051, +0.0177] | **+14.42%** [+5.9, +22.9%] | 0.000379 | −Rs. 1.50 |
| **13** | 2026-10-26 | 1,863 | 1,675 | 0.08830 | 0.08014 | +0.00817 [+0.0019, +0.0145] | **+10.19%** [+1.9, +18.4%] | 0.0112 | −Rs. 1.65 |
| **14** | 2026-11-02 | 1,934 | 1,703 | 0.09167 | 0.08148 | +0.01019 [+0.0038, +0.0166] | **+12.51%** [+4.2, +20.8%] | 0.00175 | −Rs. 1.63 |
| **15** | 2026-11-09 | 1,856 | 1,711 | 0.08797 | 0.08186 | +0.00611 [-0.0003, +0.0125] | **+7.47%** [-0.7, +15.6%] | 0.062 | −Rs. 1.83 |
| **16** | 2026-11-16 | 1,777 | 1,761 | 0.08423 | 0.08425 | −0.00002 [-0.0063, +0.0063] | **-0.03%** [-7.5, +7.4%] | 0.994 | −Rs. 2.17 |

Trend: **−4.258 pp/week** (`R² = 0.814`, `p = 0.0022`). Early (W9–10) **+31.90%** vs. Late (W13–16) **+7.46%** (`DiD p = 5.9 × 10⁻¹⁴`). Week 9 vs. Week 16: `DiD = −0.02905` (`p = 1.7 × 10⁻¹²`).

---

## 4. Total Profit per Assigned User (How Store Cost Is Shared)

Primary method (**assigned-user share**, unbiased for A/B testing): `Rs. 2,060,800 ÷ 42,000 = Rs. 49.07/user` in both groups.

| Group | Users | Night Var. CM/user | Store Cost/user | **Night Profit/user** | Day Var. CM/user | **Total Profit/user** | Total 8-wk Night Profit |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`free_delivery`** | 21,098 | +27.82 | −49.07 | **−21.25** | +336.55 | **315.30** | −Rs. 448,239.95 |
| **`control`** | 20,902 | +40.30 | −49.07 | **−8.77** | +331.54 | **322.77** | −Rs. 183,273.48 |

*(Order-share sensitivity: `free_delivery` pays `Rs. 52.44/user` → `−Rs. 24.62/user`; `control` pays `Rs. 45.66/user` → `−Rs. 5.36/user`.)*

---

## 5. Counterfactual Projections: If Everyone Pays Rs. 25

*Scaling the control group up to 100% of users (`total_city_users ÷ control_city_users`, ~2.0×). Note: these are **projections**, not guaranteed outcomes.*

| Scope | Projected Orders / Store-Night [95% CI] | Needed BE (@ Rs. 25) | Projected 8-wk Profit [95% CI] (Rs.) | Projected CM/order | Breaks even? | Compare: All Rs. 0 fee |
|---|---|---:|---|---:|---|---:|
| **All 4 cities** | **30.47** [29.55, 31.40] | 37.11 | **−368,265.53** [-424,489, -312,042] | −Rs. 13.49 | **No** | −Rs. 892,315.77 *(35.00/s-n)* |
| **Bengaluru** | **42.64** [40.44, 44.85] | 37.20 | **+75,430.20** [+42,433, +108,427] | +Rs. 7.90 | **Yes** *(even lower CI!)* | −Rs. 109,313.69 *(47.22/s-n)* |
| **Mumbai** | **36.70** [34.66, 38.74] | 37.14 | **−6,085.75** [-36,899, +24,728] | −Rs. 0.74 | **No** *(just 0.44 short; CI crosses 0!)* | −Rs. 161,126.19 *(43.35/s-n)* |
| **Gurugram** | **21.10** [19.57, 22.63] | 37.66 | **−226,502.28** [-249,830, -203,174] | −Rs. 47.92 | **No** | −Rs. 304,977.01 *(25.72/s-n)* |
| **Hyderabad** | **21.47** [19.93, 23.01] | 36.35 | **−210,871.10** [-234,934, -186,808] | −Rs. 43.85 | **No** | −Rs. 316,978.16 *(23.72/s-n)* |

*Why the 4 city projections do not add exactly to the pooled "All 4 cities" row:* Each city row scales by its own control user ratio (`Bengaluru 2.0191`, `Mumbai 2.0213`, `Gurugram 1.9818`, `Hyderabad 1.9989`), so the 4 cities sum to **−Rs. 368,028.93**, whereas the pooled row scales once by `42,000 ÷ 20,902 = 2.0094` (**−Rs. 368,265.53** — a Rs. 236.60 difference).

---

## 6. What Could Make This Result Wrong?

1. **Minor pre-launch imbalance:** `free_delivery` had `+1.05 pp` higher pre-launch conversion (`p = 0.0017`, mostly Bengaluru) and `−2.95` days tenure (`p = 0.0088`). Correlation with night orders is `r = 0.0023`.
2. **Short 8-week horizon:** Cannot measure 6–12 month retention or brand habit.
3. **Price-switch churn (anchoring):** Moving `free_delivery` users from Rs. 0 to Rs. 25 may temporarily lower demand below control's baseline.
4. **Household spillover (SUTVA):** Roommates/family split across groups could order through the free-delivery account.
5. **Seasonality:** Late Sep–Nov includes festive weeks.
6. **Cost assumptions:** Fixed store cost (`Rs. 2,300/night`) and rider cost (`Rs. 58/order`) are treated as step-functions; scaling volume could change staffing/batching costs.
7. **22% refund deduction sensitivity:** Not in the official `cost_sheet.json` formula; if subtracted, night profit per user drops by ~Rs. 2/user and Mumbai's projected profit moves from `−Rs. 6,086` to `−Rs. 30,530`.
8. **Multiple comparisons:** Huge effects (`p < 10⁻¹⁰`) survive any correction; borderline metrics (`day_var_cm p = 0.11`, `total_profit p = 0.020`, `Hyderabad orders p = 0.056`, `tenure p = 0.0088`) should be interpreted cautiously.
