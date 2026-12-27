# Free-Delivery Experiment Readout (Step 4)

All numbers below come directly from [experiment.py](experiment.py) (saved in [experiment.json](data/clean/experiment.json)) using cleaned delivered orders since launch (`2026-09-28 00:00 IST` to `2026-11-22 23:59 IST`, Weeks 9–16 = 8 weeks / 56 nights).

**Question tested:** Does waiving the **Rs. 25 night delivery fee** (`free_delivery`) beat charging Rs. 25 (`control`)?

## Executive takeaway (plain English)

1. **Yes, free delivery raised night orders over the 8 weeks — by +14.85%** (`0.7467` vs. `0.6501` orders per assigned user; `p = 1.7 × 10⁻¹⁰`). It did *not* meaningfully bring in *new* night buyers (`+0.35 pp` conversion, `p = 0.377`); instead, it made existing night buyers order **more often** (`3.47` vs. `3.07` night orders per buyer, `+12.97%`, `p = 2.2 × 10⁻²⁹`).
2. **No, it did NOT pay for itself:** Giving up Rs. 25 per order cut night variable contribution margin per order by **−41.77%** (Rs. 34.43 vs. Rs. 59.13). Free delivery **lost Rs. 12.73 more per assigned user** on night profit than control (95% CI: **−Rs. 14.35 to −Rs. 11.12**, `p = 7.3 × 10⁻⁵⁴`). Even combining day + night profit, free delivery lost **Rs. 7.75 more per assigned user** (`p = 0.014`).
3. **Strong novelty effect — the lift completely disappeared by Week 16:** Free delivery lifted night orders by **+36.57%** in Week 9, faded steadily by **−4.26 percentage points per week** (`p = 0.0022`), and hit **−0.03%** (`p = 0.994`) in Week 16.
4. **If everyone pays the Rs. 25 fee:** Overall night delivery **still loses money** (**−Rs. 446,228.75** over 8 weeks; `30.47` projected orders/store-night vs. `38.90` needed). **However, Bengaluru breaks even** (`42.64` actual-scaled orders/store-night, 95% CI `40.44–44.85`, vs. `39.10` needed → **+Rs. 46,640.40** profit). Mumbai is just short (`36.70` vs. `39.01` needed → **−Rs. 30,530.25**). Hyderabad and Gurugram lose heavily.

---

## 1. Randomisation & Compliance Check

### Sample Ratio Mismatch (SRM) & city balance
- **Assigned users:** `21,098` `free_delivery` (`50.233%`) vs. `20,902` `control` (`49.767%`) out of `42,000` total.
  - Chi-square SRM test vs. 50/50: `χ² = 0.9145`, **`p = 0.3389`** → **Pass** (no split bug).
- **City split:** `χ² = 2.4062`, **`p = 0.4925`** → **Pass**.
  - Bengaluru: `7,255` vs. `7,119` (`50.47%` FD)
  - Mumbai: `6,387` vs. `6,254` (`50.53%` FD)
  - Gurugram: `3,729` vs. `3,798` (`49.54%` FD)
  - Hyderabad: `3,727` vs. `3,731` (`49.97%` FD)

### Pre-launch balance (Weeks 1–8: `2026-08-03` to `2026-09-27 IST`)

| Pre-launch metric | `free_delivery` | `control` | Diff (FD − Ctrl) | p-value | Result |
|---|---:|---:|---:|---:|---|
| Orders per assigned user | 3.4076 | 3.4141 | −0.0065 | 0.8257 | Balanced |
| GMV per assigned user (Rs.) | 1,961.78 | 1,972.91 | −11.13 | 0.5337 | Balanced |
| AOV per order (Rs.) | 575.71 | 577.87 | −2.16 | 0.1381 | Balanced |
| Discount per order (Rs.) | 11.81 | 11.87 | −0.06 | 0.6373 | Balanced |
| On-time % (order level) | 66.30% | 66.73% | −0.43 pp | 0.0815 | Balanced |
| Refunded orders % (order level) | 3.05% | 2.99% | +0.06 pp | 0.5172 | Balanced |
| Pre-launch night orders | 0 | 0 | 0 | — | Balanced |
| **Tenure at launch (days since signup)** | **253.62** | **256.57** | **−2.95** | **0.0088** | **Small imbalance** |
| **Any pre-launch order (conversion %)** | **86.82%** | **85.77%** | **+1.05 pp** | **0.0017** | **Small imbalance** |

**Honest check on the two `p < 0.01` pre-launch flags:**
- `free_delivery` had `+1.05 pp` more users with ≥1 pre-launch order (mostly in Bengaluru: `86.93%` vs. `85.00%`, `p = 0.0008`; the other 3 cities had `p ≥ 0.12`) and `2.95` fewer days of tenure.
- Could this be causing our night experiment results? **Checked:** `pre_launch_conversion` has near-zero correlation with post-launch night orders (`r = 0.0023`; buyers averaged `0.7001` night orders vs. `0.6895` for non-buyers), and core volume metrics (`orders/user`, `GMV/user`, `AOV`, `discount`) are all well balanced. Even so, it is worth logging as a minor randomisation caveat (see Section 6).

### Treatment compliance (fees actually charged)
- **Night `free_delivery`:** `15,754 / 15,754` orders paid **Rs. 0.00** (100% compliant).
- **Night `control`:** `13,589 / 13,589` orders paid **Rs. 25.00** (100% compliant).
- **Day (both groups):** `72,871 / 72,871` FD and `71,512 / 71,512` control paid **Rs. 15.00** (no accidental leakage into daytime fees).

---

## 2. Treatment Effects Since Launch (Weeks 9–16)

All **user-level** rows include **all 42,000 assigned users** (users with 0 orders count as `0`). Tests: two-proportion z-test for rates, Welch's t-test for means, delta-method 95% CI for % lift.

| Metric | Level | `free_delivery` | `control` | Diff (FD − Ctrl) | 95% CI of Diff | % Lift | p-value |
|---|---|---:|---:|---:|---|---:|---:|
| **Night conversion %** (≥1 night order) | User (`n=42k`) | 21.53% | 21.18% | +0.35 pp | [−0.43, +1.14 pp] | +1.67% | 0.3773 |
| **Night orders per assigned user** *(Q12)* | User (`n=42k`) | **0.7467** | **0.6501** | **+0.0966** | **[+0.0670, +0.1262]** | **+14.85%** | **1.66 × 10⁻¹⁰** |
| **Night GMV per assigned user** (Rs.) | User (`n=42k`) | 355.09 | 308.51 | +46.57 | [+32.03, +61.11] | +15.10% | 3.47 × 10⁻¹⁰ |
| **Night variable CM per assigned user** (Rs.) | User (`n=42k`) | **25.71** | **38.44** | **−12.73** | **[−14.35, −11.12]** | **−33.13%** | **7.31 × 10⁻⁵⁴** |
| **Night profit per user** *(shared store cost)* | User (`n=42k`) | **−23.36** | **−10.62** | **−12.73** | **[−14.35, −11.12]** | — | **7.31 × 10⁻⁵⁴** |
| Day orders per assigned user | User (`n=42k`) | 3.4539 | 3.4213 | +0.0326 | [−0.0260, +0.0912] | +0.95% | 0.2752 |
| Day variable CM per assigned user (Rs.) | User (`n=42k`) | 328.66 | 323.68 | +4.98 | [−0.99, +10.95] | +1.54% | 0.1019 |
| Total orders per user (day + night) | User (`n=42k`) | 4.2006 | 4.0714 | +0.1292 | [+0.0635, +0.1949] | +3.17% | 0.00012 |
| **Total profit per user** *(day + night)* | User (`n=42k`) | **305.30** | **313.05** | **−7.75** | **[−13.93, −1.57]** | **−2.48%** | **0.0140** |
| Night orders per *night buyer* *(frequency)* | Buyers (`n=8,968`) | 3.4685 | 3.0703 | +0.3982 | [+0.3291, +0.4674] | +12.97% | 2.17 × 10⁻²⁹ |
| Night repeat rate (2+ among buyers) | Buyers (`n=8,968`) | 88.11% | 83.26% | +4.85 pp | [+3.41, +6.30 pp] | +5.83% | 5.15 × 10⁻¹¹ |
| **Night AOV** *(GMV/order)* | Order (`n=29,343`) | 475.54 | 474.54 | +0.99 | [−4.19, +6.18] | +0.21% | 0.7072 |
| Night discount per order (Rs.) | Order (`n=29,343`) | 10.73 | 10.97 | −0.25 | [−0.80, +0.30] | −2.26% | 0.3778 |
| **Night variable CM per order** (Rs.) | Order (`n=29,343`) | **34.43** | **59.13** | **−24.70** | **[−25.86, −23.54]** | **−41.77%** | **< 10⁻¹⁰⁰** |
| Night on-time % *(15-min promise)* | Order (`n=29,343`) | 80.36% | 80.26% | +0.10 pp | [−0.81, +1.02 pp] | +0.13% | 0.8225 |
| Night % of orders with any refund | Order (`n=29,343`) | 4.68% | 4.56% | +0.13 pp | [−0.35, +0.61 pp] | +2.84% | 0.5988 |

*Quick reading guide:*
- **Orders rose (+14.85%), basket size didn't (+0.21%, `p = 0.71`), and variable margin per order dropped by ~Rs. 25 (−Rs. 24.70).**
- **Did free delivery create daytime habit (halo) or steal daytime orders (cannibalisation)?** Daytime orders showed `+0.95%` (`p = 0.2752`, *not* statistically significant) and daytime variable CM showed `+Rs. 4.98/user` (`p = 0.1019`, *not* significant). Even if that noisy +Rs. 4.98 were real, it still wouldn't cover the −Rs. 12.73 night loss (net total profit is **−Rs. 7.75/user**, `p = 0.014`).
- **Safety checks passed:** On-time % (`p = 0.82`) and refunded-order % (`p = 0.60`) were virtually identical across both groups.

### By city (night orders & variable CM per assigned user)

| City | FD Orders/user | Ctrl Orders/user | Diff [95% CI] | % Lift | p-value | FD Var. CM/user | Ctrl Var. CM/user | Var. CM Diff/user | p-value |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| **Bengaluru** | 0.7359 | 0.6646 | +0.0713 [+0.0208, +0.1219] | +10.74% | 0.0057 | Rs. 26.15 | Rs. 39.09 | **−Rs. 12.94** | 3.8 × 10⁻²⁰ |
| **Mumbai** | 0.7681 | 0.6503 | +0.1178 [+0.0636, +0.1720] | +18.12% | 0.00002 | Rs. 25.79 | Rs. 38.34 | **−Rs. 12.55** | 4.6 × 10⁻¹⁷ |
| **Gurugram** | 0.7654 | 0.6280 | +0.1374 [+0.0665, +0.2083] | +21.88% | 0.00015 | Rs. 25.88 | Rs. 36.46 | **−Rs. 10.58** | 4.6 × 10⁻⁸ |
| **Hyderabad** | 0.7124 | 0.6449 | +0.0675 [−0.0017, +0.1367] | +10.47% | 0.0558 | Rs. 24.55 | Rs. 39.40 | **−Rs. 14.85** | 7.8 × 10⁻¹⁴ |

Every single city loses **Rs. 10.58 to Rs. 14.85 per assigned user** on free delivery (`p ≤ 4.6 × 10⁻⁸` in all 4 cities!).

---

## 3. Novelty Effect Check (Week by Week, Weeks 9–16)

| Week | Start Date | FD Orders | Ctrl Orders | FD / user | Ctrl / user | Diff [95% CI] | **% Lift [95% CI]** | p-value | Var. CM Diff / user |
|---:|---|---:|---:|---:|---:|---|---|---:|---:|
| **9** | 2026-09-28 | 2,287 | 1,659 | 0.10840 | 0.07937 | +0.02903 [+0.0222, +0.0358] | **+36.57%** [+26.6, +46.5%] | 5.6 × 10⁻¹⁷ | −Rs. 0.84 |
| **10** | 2026-10-05 | 2,117 | 1,649 | 0.10034 | 0.07889 | +0.02145 [+0.0149, +0.0280] | **+27.19%** [+17.9, +36.5%] | 1.3 × 10⁻¹⁰ | −Rs. 1.26 |
| **11** | 2026-10-12 | 2,012 | 1,779 | 0.09536 | 0.08511 | +0.01025 [+0.0037, +0.0169] | **+12.05%** [+3.9, +20.3%] | 0.0023 | −Rs. 1.78 |
| **12** | 2026-10-19 | 1,908 | 1,652 | 0.09044 | 0.07904 | +0.01140 [+0.0051, +0.0177] | **+14.42%** [+5.9, +22.9%] | 0.0004 | −Rs. 1.59 |
| **13** | 2026-10-26 | 1,863 | 1,675 | 0.08830 | 0.08014 | +0.00817 [+0.0019, +0.0145] | **+10.19%** [+1.9, +18.5%] | 0.0112 | −Rs. 1.71 |
| **14** | 2026-11-02 | 1,934 | 1,703 | 0.09167 | 0.08148 | +0.01019 [+0.0038, +0.0166] | **+12.51%** [+4.2, +20.8%] | 0.0017 | −Rs. 1.63 |
| **15** | 2026-11-09 | 1,856 | 1,711 | 0.08797 | 0.08186 | +0.00611 [−0.0003, +0.0125] | **+7.47%** [−0.7, +15.6%] | 0.0620 | −Rs. 1.78 |
| **16** | 2026-11-16 | 1,777 | 1,761 | 0.08423 | 0.08425 | −0.00002 [−0.0063, +0.0063] | **−0.03%** [−7.5, +7.4%] | 0.9940 | −Rs. 2.15 |

**Formal novelty tests:**
- **Linear trend in weekly % lift:** **−4.258 percentage points per week** (`R² = 0.814`, **`p = 0.0022`**).
- **Linear trend in weekly absolute diff:** **−0.00337 orders/user per week** (**`p = 0.0018`**).
- **Early (Weeks 9–10) vs. Late (Weeks 13–16) difference-in-differences:** Lift dropped from **+31.90%** to **+7.46%** (`DiD = −0.01913` orders/user/week, 95% CI `[−0.02412, −0.01414]`, **`p = 5.9 × 10⁻¹⁴`**).
- **Week 9 vs. Week 16:** Lift dropped from **+36.57%** to **−0.03%** (`DiD = −0.02905`, 95% CI `[−0.03712, −0.02099]`, **`p = 1.7 × 10⁻¹²`**).

*Plain English:* Free delivery created a launch-week rush that **faded completely**. Meanwhile, the **control group stayed flat-to-slightly-up** (`0.0794` in Week 9 → `0.0843` in Week 16), meaning charging Rs. 25 did *not* kill steady demand! Notice the weekly variable CM loss from free delivery **more than doubled** from **−Rs. 0.84/user** in Week 9 to **−Rs. 2.15/user** in Week 16.

---

## 4. Total Profit per Assigned User (How Store Cost Is Shared)

Total fixed night store cost = `16 stores × 56 nights × Rs. 2,300 = Rs. 2,060,800.00`.

**Primary method (user-share allocation — unbiased for A/B testing):**
Because fixed store rent does not change when you assign one user to `free_delivery` vs. `control`, we split `Rs. 2,060,800` **equally per assigned user**:
`Rs. 2,060,800 ÷ 42,000 = Rs. 49.07 per assigned user` in both groups (`Rs. 1,035,208.53` to `free_delivery`, `Rs. 1,025,591.47` to `control`).

| Group | Assigned users | Night Var. CM / user | Fixed Store Cost / user | **Night Profit / user** | Day Var. CM / user | **Total Profit / user (Day + Night)** | Total 8-wk Night Profit (Rs.) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`free_delivery`** | 21,098 | +Rs. 25.71 | −Rs. 49.07 | **−Rs. 23.36** | +Rs. 328.66 | **+Rs. 305.30** | −Rs. 492,819.88 |
| **`control`** | 20,902 | +Rs. 38.44 | −Rs. 49.07 | **−Rs. 10.62** | +Rs. 323.68 | **+Rs. 313.05** | −Rs. 222,073.18 |
| **Diff (FD − Ctrl)** | — | **−Rs. 12.73** | Rs. 0.00 | **−Rs. 12.73** | +Rs. 4.98 *(n.s.)* | **−Rs. 7.75** *(p=0.014)* | −Rs. 270,746.70 |

*(Check: `−492,819.88 + (−222,073.18) = −714,893.06`, matching `ANSWERS.md` Q06 `−714,893.05` within Rs. 0.01 rounding!)*

**Alternative sensitivity check (order-share allocation):**
If instead we split `Rs. 2,060,800` by **share of night orders** (`15,754 / 29,343` vs. `13,589 / 29,343`), `free_delivery` absorbs `Rs. 52.44/user` (`−Rs. 26.73/user` night profit) and `control` absorbs `Rs. 45.66/user` (`−Rs. 7.22/user` night profit). Both methods agree free delivery is dramatically worse — we prefer **user-share** because extra orders didn't require opening extra stores.

---

## 5. Counterfactual: Does Night Break Even If Everyone Pays the Rs. 25 Fee?

To answer this without guessing, we scale up the **control group** (users who *actually* paid Rs. 25) to 100% of users in each city (`scale_factor = total_city_users ÷ control_city_users`, roughly `2.0×`). This removes the free-delivery order lift cleanly!

| Scope | Projected Orders / Store-Night [95% CI] | Break-even Needed (Rs. 25 fee) | Projected 8-wk Profit [95% CI] (Rs.) | Projected CM / order | **Breaks even?** | *Compare: If all got free delivery* |
|---|---:|---:|---:|---:|---|---:|
| **All 4 cities (16 stores)** | **30.47** [29.55, 31.40] | 38.90 | **−446,228.75** [−500,358, −392,099] | −Rs. 16.34 | **No** | −Rs. 981,061.46 *(35.00/s-n)* |
| **Bengaluru (4 stores)** | **42.64** [40.44, 44.85] | 39.10 | **+46,640.40** [+14,919, +78,362] | **+Rs. 4.88** | **Yes** *(even lower CI!)* | −Rs. 139,386.02 *(47.22/s-n)* |
| **Mumbai (4 stores)** | **36.70** [34.66, 38.74] | 39.01 | **−30,530.25** [−60,152, −908] | −Rs. 3.71 | **No** *(just 2.3 short!)* | −Rs. 189,235.71 *(43.35/s-n)* |
| **Gurugram (4 stores)** | **21.10** [19.57, 22.63] | 39.62 | **−240,784.30** [−263,080, −218,488] | −Rs. 50.94 | **No** | −Rs. 320,389.25 *(25.72/s-n)* |
| **Hyderabad (4 stores)** | **21.47** [19.93, 23.01] | 37.64 | **−221,347.21** [−244,790, −197,905] | −Rs. 46.02 | **No** | −Rs. 332,113.03 *(23.72/s-n)* |

**Key strategic takeaway (and why Step 3 warned against guessing):**
- In Step 3, **Mumbai's** *blended* volume (`40.06/store-night`) looked higher than the Rs. 25-fee break-even (`39.01`). Once we remove free-delivery lift, Mumbai drops to **`36.70`** (95% CI upper bound `38.74` < `39.01`) — **it just misses break-even.**
- **Bengaluru**, on the other hand, **clears break-even even on control-group demand alone** (`42.64`, lower CI bound `40.44` > `39.10`), turning a **−Rs. 47,253 loss** into a **+Rs. 46,640 profit** over 8 weeks!
- **All free delivery** would more than **double** the company-wide loss (`−Rs. 981k` vs. `−Rs. 446k`).

---

## 6. What Could Make This Result Wrong? (Honest Risks)

1. **Minor pre-launch imbalance:** `free_delivery` had `+1.05 pp` higher pre-launch conversion (`p = 0.0017`, mostly Bengaluru) and `2.95` fewer days of tenure (`p = 0.0088`). Though pre-launch conversion doesn't correlate with night orders (`r = 0.0023`), any true residual imbalance would slightly shift Bengaluru's estimate.
2. **Short window & long-term habit:** The test ran for **8 weeks**. While the *treatment lift* faded to zero by Week 16, we can't measure 6–12 month retention, brand loyalty, or whether free delivery acquired a tiny set of high-LTV customers whose value shows up months later.
3. **Price-drop backlash / anchoring:** Users in `free_delivery` saw **Rs. 0** for 8 weeks. Moving them to **Rs. 25** could cause temporary churn below control's `0.6501` orders/user (anchoring effect), so our all-Rs.-25 projection might be slightly optimistic right after switching.
4. **Spillover / household sharing (SUTVA):** If roommates or family members were split between `free_delivery` and `control`, they could have ordered through the free-delivery account—inflating `free_delivery` and slightly depressing `control`.
5. **Seasonality (Oct–Nov window):** The 8-week test covered late September through late November 2026 (including festive weeks). Night demand could differ in winter, monsoon, or exam/sports seasons.
6. **Margin & capacity assumptions:**
   - We assumed **22% of refunded GMV** is lost from margin (without it, every city gains ~Rs. 2.5–2.9/order, making Mumbai nearly break even at ~`−Rs. 0.8/order`!).
   - Fixed store cost (`Rs. 2,300/night`) and rider cost (`Rs. 58/order`) are treated as flat step-functions; scaling Mumbai/Bengaluru higher could trigger extra rider/staffing costs (or conversely, better batching might lower rider cost).
7. **Order-level selection bias:** Comparing AOV, on-time %, and refund % *among placed orders* is conditional on ordering. Because `free_delivery` caused extra orders, those metrics could hide subtle mix shifts (though here AOV barely moved: `+Rs. 0.99`, `p = 0.71`).
8. **Testing many metrics (multiple comparisons):** We ran ~16 significance tests plus 4 city cuts and 8 weekly cuts. Huge effects (`p < 10⁻¹⁰` on orders/user, profit/user, and novelty DiD) survive any Bonferroni/FDR correction; borderline results (like `day_var_cm p = 0.10`, `total_profit p = 0.014`, `Hyderabad orders p = 0.056`, and `tenure p = 0.0088`) should be treated cautiously.
