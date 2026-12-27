# Unit Economics Deep-Dive (Step 3)

All numbers below come directly from [unit_economics.py](unit_economics.py) (saved in [unit_economics.json](data/clean/unit_economics.json)) and match [ANSWERS.md](ANSWERS.md) exactly.

**Period covered:** Since launch (`2026-09-28 00:00 IST` through `2026-11-22 23:59 IST`, Weeks 9–16 = **56 nights**).

**Official `cost_sheet.json` margin formula (no refund deduction):**
- `Goods margin = 22% × (GMV − discount)`
- `Net revenue = Goods margin + delivery fee`
- `Variable CM = Net revenue − rider cost (by IST hour) − Rs. 7.00 packaging`
- `Contribution margin (CM) = Variable CM − night store cost (Rs. 2,300 per night-enabled store per night, incl. zero-order nights)`
- *Sensitivity note:* Subtracting `22% × refund_amount` lowers night CM by Rs. 2.84/order (`−Rs. 21.52 → −Rs. 24.36`) and day CM by Rs. 2.29/order (`+Rs. 97.17 → +Rs. 94.88`).

## Executive takeaway (plain English)

- **Are night orders margin-positive *before* fixed store costs?** **Yes.** On average, a night order makes **+Rs. 48.71** blended (**+Rs. 61.99** with Rs. 25 fee; **+Rs. 37.26** with free delivery).
- **Are night orders margin-positive *after* fixed store costs?** **No.** Fixed night store cost (`16 stores × 56 nights × Rs. 2,300 = Rs. 2,060,800`, or **Rs. 70.23 per night order**) pushes overall night CM to **−Rs. 21.52 per order** (**−Rs. 631,513.43 total** over 8 weeks).
- **Why do some cities look much worse?** Variable CM per night order is nearly identical across all 4 cities (**Rs. 47.68 to Rs. 49.65**). The giant loss gap is almost purely **order volume per store-night**: Bengaluru (`44.96` actual) and Mumbai (`40.06` actual) are close to breaking even, while Hyderabad (`22.59`) and Gurugram (`23.39`) sit below half of blended break-even.
- **Delivery promise note:** Night orders have a **15-minute promise**; day orders have a **10-minute promise**. Night's higher on-time % (**80.31%** vs. **66.58%**) hides that night deliveries take **3.39 minutes longer on average** (**12.51 min** vs. **9.12 min**).

---

## 1. Day vs. Night — Step-by-Step from GMV to Margin (per order, since launch)

| Line item | Night (00–03 IST) | Day (06–23 IST) | Night − Day |
|---|---:|---:|---:|
| Delivered orders | 29,343 | 144,383 | — |
| **GMV (AOV)** | **Rs. 475.08** | **Rs. 575.30** | −Rs. 100.22 |
| Less: Discount | −Rs. 10.84 | −Rs. 11.73 | +Rs. 0.89 |
| **= GMV after discount** | **Rs. 464.24** | **Rs. 563.57** | −Rs. 99.33 |
| Goods margin (22%) | +Rs. 102.13 | +Rs. 123.99 | −Rs. 21.85 |
| Plus: Delivery fee (actual blended) | +Rs. 11.58 | +Rs. 15.00 | −Rs. 3.42 |
| **= Net revenue** | **Rs. 113.71** | **Rs. 138.99** | −Rs. 25.27 |
| Less: Rider cost (by IST hour) | −Rs. 58.00 | −Rs. 34.81 | −Rs. 23.19 |
| Less: Packaging cost | −Rs. 7.00 | −Rs. 7.00 | Rs. 0.00 |
| **= Variable CM (before store cost)** | **+Rs. 48.71** | **+Rs. 97.17** | −Rs. 48.46 |
| Less: Fixed night store cost (`896 × Rs. 2,300`) | −Rs. 70.23 | Rs. 0.00 | −Rs. 70.23 |
| **= Contribution Margin (CM) / order** | **−Rs. 21.52** | **+Rs. 97.17** | **−Rs. 118.70** |
| **Total CM (8 weeks)** | **−Rs. 631,513.43** | **+Rs. 14,030,313.76** | — |
| Avg. promised / delivered minutes | 15.00 / 12.51 | 10.00 / 9.12 | +5.00 / +3.39 |
| On-time % | 80.31% | 66.58% | +13.73 pp |
| Refund rate (% of GMV, *info only*) | 2.72% | 1.81% | +0.91 pp |
| Promo usage % | 18.12% (`NIGHT15`) | 17.89% (`SAVE15`) | +0.23 pp |

---

## 2. Contribution Margin by Hour Band (all cities, since launch)

*Note: `04–05 IST` has **0 orders** (Zippto is closed during those two hours).*

| Hour band | Orders | Share | GMV | Disc. | Goods Margin | Fee | Net Rev. | Rider | Pack. | Var. CM | Store Cost | **CM / order** | **Total CM (Rs.)** | Avg. Min | On-time % | Refund % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **00-03 Night** | 29,343 | 16.89% | 475.08 | 10.84 | 102.13 | 11.58 | 113.71 | 58.00 | 7.00 | +48.71 | 70.23 | **−21.52** | **−631,513.43** | 12.51 | 80.31% | 2.72% |
| **06-11 Morning** | 30,545 | 17.58% | 573.51 | 11.63 | 123.61 | 15.00 | 138.61 | 34.00 | 7.00 | +97.61 | 0.00 | **+97.61** | **+2,981,613.32** | 9.12 | 66.46% | 1.88% |
| **12-17 Afternoon** | 49,634 | 28.57% | 577.25 | 11.72 | 124.42 | 15.00 | 139.42 | 34.00 | 7.00 | +98.42 | 0.00 | **+98.42** | **+4,884,796.40** | 9.10 | 66.91% | 1.79% |
| **18-21 Evening** | 49,548 | 28.52% | 574.40 | 11.78 | 123.77 | 15.00 | 138.77 | 34.00 | 7.00 | +97.77 | 0.00 | **+97.77** | **+4,844,531.53** | 9.15 | 66.11% | 1.78% |
| **22-23 Late Eve** | 14,656 | 8.44% | 575.48 | 11.74 | 124.02 | 15.00 | 139.02 | 42.00 | 7.00 | +90.02 | 0.00 | **+90.02** | **+1,319,372.51** | 9.09 | 67.34% | 1.85% |

---

## 3. Contribution Margin by City (Day/Night & Hour Band)

### City × Day / Night (all values Rs./order unless noted)

| City | Part | Orders | GMV | Disc. | Goods Margin | Fee | Net Rev. | Rider | Pack. | Var. CM | Store Cost | **CM / order** | **Total CM (Rs.)** | Avg. Min | On-time % | Refund % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hyderabad | night | 5,061 | 478.21 | 11.08 | 102.77 | 11.89 | 114.65 | 58.00 | 7.00 | +49.65 | 101.80 | **−52.14** | −263,896.17 | 12.51 | 80.08% | 2.40% |
| Gurugram | night | 5,239 | 471.39 | 10.92 | 101.30 | 11.38 | 112.68 | 58.00 | 7.00 | +47.68 | 98.34 | **−50.65** | −265,379.95 | 12.56 | 79.92% | 2.73% |
| Mumbai | night | 8,973 | 472.94 | 10.77 | 101.68 | 11.33 | 113.01 | 58.00 | 7.00 | +48.01 | 57.42 | **−9.41** | −84,421.58 | 12.50 | 80.73% | 2.82% |
| Bengaluru | night | 10,070 | 477.32 | 10.74 | 102.65 | 11.75 | 114.39 | 58.00 | 7.00 | +49.39 | 51.16 | **−1.77** | −17,815.72 | 12.51 | 80.26% | 2.78% |
| Bengaluru | day | 48,679 | 574.42 | 11.70 | 123.80 | 15.00 | 138.80 | 34.81 | 7.00 | +96.98 | 0.00 | **+96.98** | +4,721,095.36 | 9.14 | 66.46% | 1.83% |
| Mumbai | day | 44,353 | 575.08 | 11.62 | 123.96 | 15.00 | 138.96 | 34.82 | 7.00 | +97.14 | 0.00 | **+97.14** | +4,308,567.26 | 9.10 | 66.81% | 1.83% |
| Hyderabad | day | 25,581 | 575.15 | 11.80 | 123.94 | 15.00 | 138.94 | 34.80 | 7.00 | +97.14 | 0.00 | **+97.14** | +2,484,849.01 | 9.10 | 66.81% | 1.76% |
| Gurugram | day | 25,770 | 577.50 | 11.88 | 124.44 | 15.00 | 139.44 | 34.81 | 7.00 | +97.63 | 0.00 | **+97.63** | +2,515,802.12 | 9.15 | 66.20% | 1.79% |

### City × Hour Band (all values Rs./order except Orders & Total CM)

| City | Day/Night | Hour band | Orders | GMV | Disc. | Goods Margin | Fee | Net Rev. | Rider | Pack. | Var. CM | Store Cost | **CM / order** | **Total CM (Rs.)** |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bengaluru | Night | 00-03 Night | 10,070 | 477.32 | 10.74 | 102.65 | 11.75 | 114.39 | 58.00 | 7.00 | +49.39 | 51.16 | **−1.77** | −17,815.72 |
| Bengaluru | Day | 06-11 Morning | 10,267 | 573.55 | 11.27 | 123.70 | 15.00 | 138.70 | 34.00 | 7.00 | +97.70 | 0.00 | **+97.70** | +1,003,099.57 |
| Bengaluru | Day | 12-17 Afternoon | 16,608 | 579.72 | 11.86 | 124.93 | 15.00 | 139.93 | 34.00 | 7.00 | +98.93 | 0.00 | **+98.93** | +1,643,018.93 |
| Bengaluru | Day | 18-21 Evening | 16,847 | 570.90 | 11.71 | 123.02 | 15.00 | 138.02 | 34.00 | 7.00 | +97.02 | 0.00 | **+97.02** | +1,634,536.59 |
| Bengaluru | Day | 22-23 Late Eve | 4,957 | 570.44 | 12.02 | 122.85 | 15.00 | 137.85 | 42.00 | 7.00 | +88.85 | 0.00 | **+88.85** | +440,440.26 |
| Gurugram | Night | 00-03 Night | 5,239 | 471.39 | 10.92 | 101.30 | 11.38 | 112.68 | 58.00 | 7.00 | +47.68 | 98.34 | **−50.65** | −265,379.95 |
| Gurugram | Day | 06-11 Morning | 5,413 | 575.99 | 11.79 | 124.12 | 15.00 | 139.12 | 34.00 | 7.00 | +98.12 | 0.00 | **+98.12** | +531,149.24 |
| Gurugram | Day | 12-17 Afternoon | 8,958 | 579.61 | 12.07 | 124.86 | 15.00 | 139.86 | 34.00 | 7.00 | +98.86 | 0.00 | **+98.86** | +885,580.60 |
| Gurugram | Day | 18-21 Evening | 8,788 | 576.74 | 11.98 | 124.25 | 15.00 | 139.25 | 34.00 | 7.00 | +98.25 | 0.00 | **+98.25** | +863,396.05 |
| Gurugram | Day | 22-23 Late Eve | 2,611 | 575.90 | 11.07 | 124.26 | 15.00 | 139.26 | 42.00 | 7.00 | +90.26 | 0.00 | **+90.26** | +235,676.23 |
| Hyderabad | Night | 00-03 Night | 5,061 | 478.21 | 11.08 | 102.77 | 11.89 | 114.65 | 58.00 | 7.00 | +49.65 | 101.80 | **−52.14** | −263,896.17 |
| Hyderabad | Day | 06-11 Morning | 5,523 | 570.68 | 11.85 | 122.94 | 15.00 | 137.94 | 34.00 | 7.00 | +96.94 | 0.00 | **+96.94** | +535,413.98 |
| Hyderabad | Day | 12-17 Afternoon | 8,818 | 574.43 | 11.50 | 123.84 | 15.00 | 138.84 | 34.00 | 7.00 | +97.84 | 0.00 | **+97.84** | +862,791.32 |
| Hyderabad | Day | 18-21 Evening | 8,684 | 576.82 | 12.10 | 124.24 | 15.00 | 139.24 | 34.00 | 7.00 | +98.24 | 0.00 | **+98.24** | +853,104.08 |
| Hyderabad | Day | 22-23 Late Eve | 2,556 | 581.59 | 11.73 | 125.37 | 15.00 | 140.37 | 42.00 | 7.00 | +91.37 | 0.00 | **+91.37** | +233,539.62 |
| Mumbai | Night | 00-03 Night | 8,973 | 472.94 | 10.77 | 101.68 | 11.33 | 113.01 | 58.00 | 7.00 | +48.01 | 57.42 | **−9.41** | −84,421.58 |
| Mumbai | Day | 06-11 Morning | 9,342 | 573.71 | 11.81 | 123.62 | 15.00 | 138.62 | 34.00 | 7.00 | +97.62 | 0.00 | **+97.62** | +911,950.52 |
| Mumbai | Day | 12-17 Afternoon | 15,250 | 574.81 | 11.49 | 123.93 | 15.00 | 138.93 | 34.00 | 7.00 | +97.93 | 0.00 | **+97.93** | +1,493,405.55 |
| Mumbai | Day | 18-21 Evening | 15,229 | 575.53 | 11.58 | 124.07 | 15.00 | 139.07 | 34.00 | 7.00 | +98.07 | 0.00 | **+98.07** | +1,493,494.80 |
| Mumbai | Day | 22-23 Late Eve | 4,532 | 577.30 | 11.82 | 124.41 | 15.00 | 139.41 | 42.00 | 7.00 | +90.41 | 0.00 | **+90.41** | +409,716.40 |

---

## 4. Why Night Loses Money (Day → Night Bridge)

Going from **Day CM (+Rs. 97.17)** to **Night CM (−Rs. 21.52)** is a drop of **−Rs. 118.70 per order**:

| Driver | Impact vs. Day (Rs./order) | Share of gap | Plain-English explanation |
|---|---:|---:|---|
| **1. Fixed night store cost** | **−Rs. 70.23** | **59.2%** | `Rs. 2,300/store/night` spread over only `32.75` orders/store-night (`Rs. 2,060,800` total). |
| **2. Higher rider cost** | **−Rs. 23.19** | **19.5%** | Night riders cost **Rs. 58.00/order** vs. **Rs. 34.81/order** during the day. |
| **3. Lower order value (net of discount)** | **−Rs. 21.85** | **18.4%** | Night baskets are **Rs. 100.22 smaller** (−Rs. 22.05 in 22% margin, offset by +Rs. 0.20 lower avg. discount). |
| **4. Free delivery (blended fee drop)** | **−Rs. 3.42** | **2.9%** | Blended night fee is **Rs. 11.58** vs. day's **Rs. 15.00** (Rs. 393,850 waived vs. charging Rs. 25 on all night orders). |
| **5. Packaging** | **Rs. 0.00** | **0.0%** | Flat Rs. 7.00 both day and night. |
| **Total Day → Night gap** | **−Rs. 118.70** | **100.0%** | *(Note: refunds are tracked operationally at 2.72% night vs. 1.81% day; sensitivity with −22% refund deduction adds −Rs. 0.55 to the gap.)* |

### Free delivery vs. Rs. 25 fee at night (same 56 nights)

| Experiment group | Night orders | AOV (GMV) | Delivery fee | Net rev./order | Var. CM/order | Total Var. CM (Rs.) |
|---|---:|---:|---:|---:|---:|---:|
| **Free delivery (`Rs. 0`)** | 15,754 | Rs. 475.54 | Rs. 0.00 | Rs. 102.26 | **+Rs. 37.26** | 586,968.58 |
| **Control (`Rs. 25`)** | 13,589 | Rs. 474.54 | Rs. 25.00 | Rs. 126.99 | **+Rs. 61.99** | 842,317.99 |

Free delivery drove **+2,165 more orders**, **but** generated **Rs. 255,349.41 LESS total variable CM** because waiving Rs. 25 cut variable CM per order by **39.89%** (`+Rs. 61.99 → +Rs. 37.26`).

---

## 5. Break-Even Orders per Store per Night

*Formula:* `Break-even orders / store / night = Rs. 2,300 ÷ Variable CM per night order`

| Scope | Actual orders / store-night | Blended Var. CM | **Break-even (blended)** | **% of BE** | Break-even at **Rs. 25 fee** (control) | Break-even at **Rs. 0 fee** (free deliv.) |
|---|---:|---:|---:|---:|---:|---:|
| **All 4 cities (16 stores)** | **32.75** | Rs. 48.71 | **47.22** | **69.4%** | **37.11** *(Var. CM Rs. 61.99)* | **61.73** *(Var. CM Rs. 37.26)* |
| **Bengaluru (4 stores)** | **44.96** | Rs. 49.39 | **46.57** | **96.5%** | **37.20** *(Var. CM Rs. 61.83)* | **59.94** *(Var. CM Rs. 38.37)* |
| **Mumbai (4 stores)** | **40.06** | Rs. 48.01 | **47.91** | **83.6%** | **37.14** *(Var. CM Rs. 61.93)* | **63.07** *(Var. CM Rs. 36.47)* |
| **Hyderabad (4 stores)** | **22.59** | Rs. 49.65 | **46.32** | **48.8%** | **36.35** *(Var. CM Rs. 63.28)* | **61.65** *(Var. CM Rs. 37.31)* |
| **Gurugram (4 stores)** | **23.39** | Rs. 47.68 | **48.23** | **48.5%** | **37.66** *(Var. CM Rs. 61.08)* | **63.03** *(Var. CM Rs. 36.49)* |

**What this means:**
1. At the **current blended mix**, *zero* cities break even — Bengaluru needs **1.61** more orders/store-night (`44.96` actual vs. `46.57` needed), Mumbai needs **7.85** more (`40.06` actual vs. `47.91` needed), Hyderabad needs **23.73** more (`22.59` actual vs. `46.32` needed), and Gurugram needs **24.84** more (`23.39` actual vs. `48.23` needed).
2. At **Rs. 25 delivery fee economics** (break-even ~**37.11 orders/store-night** needed overall), blended actual volume in **Bengaluru (`44.96` actual vs. `37.20` needed)** and **Mumbai (`40.06` actual vs. `37.14` needed)** sits above break-even — *warning:* those blended numbers include free-delivery lift; Step 4 tests control-group demand alone!
3. **Individual store check:** **1 of 16 stores** is already profitable even under the current blended mix: **`SBEN01` (Bengaluru: `46.21` actual orders/night vs. `45.99` needed, `+Rs. 0.25/order`, `+Rs. 636.62` over 8 weeks)**. Worst single store by total cash loss is **`SHYD00` (Hyderabad: `22.50` actual orders/night, `−Rs. 67,813.49`)**.
4. **Weekly trend (Weeks 9–16):** Night volume slipped from **35.23 orders/store-night** (Week 9) to **31.59** (Week 16), pushing store cost/order up from Rs. 65.28 to Rs. 72.81.

---

## 6. Reconciliation Check Against `ANSWERS.md`

All automated assertions in [unit_economics.py](unit_economics.py) passed:
- Night orders `29,343` · Day orders `144,383`
- Night CM/order **−Rs. 21.52** (−Rs. 631,513.43) · Day CM/order **+Rs. 97.17** (+Rs. 14,030,313.76)
- Hyderabad **−Rs. 52.14** · Gurugram **−Rs. 50.65** · Mumbai **−Rs. 9.41** · Bengaluru **−Rs. 1.77**
