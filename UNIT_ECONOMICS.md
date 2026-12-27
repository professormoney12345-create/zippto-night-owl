# Unit Economics Deep-Dive (Step 3)

All numbers below come directly from [unit_economics.py](unit_economics.py) (saved in [unit_economics.json](data/clean/unit_economics.json)) and match [ANSWERS.md](ANSWERS.md) exactly.

**Period covered:** Since launch (`2026-09-28 00:00 IST` through `2026-11-22 23:59 IST`, Weeks 9–16 = **56 nights**).

**Same margin formula as Step 2:**
- `Goods margin = 22% × (GMV − discount)`
- `Net revenue = Goods margin + delivery fee`
- `Variable CM = Net revenue − 22% × refund_amount (user assumption) − rider cost (by IST hour) − Rs. 7.00 packaging`
- `Contribution margin (CM) = Variable CM − night store cost (Rs. 2,300 per night-enabled store per night, incl. zero-order nights)`

## Executive takeaway (plain English)

- **Are night orders margin-positive *before* fixed store costs?** **Yes.** Every night order makes **+Rs. 45.87** on average (+Rs. 59.13 for control users paying Rs. 25, +Rs. 34.43 for free-delivery users paying Rs. 0).
- **Are night orders margin-positive *after* fixed store costs?** **No.** Fixed night store cost (`16 stores × 56 nights × Rs. 2,300 = Rs. 2,060,800`, or **Rs. 70.23 per night order**) pushes overall night CM to **−Rs. 24.36 per order** (**−Rs. 714,893.05 total** over 8 weeks).
- **Why do some cities look much worse?** Variable CM per night order is nearly identical across all 4 cities (**Rs. 44.85 to Rs. 47.12**). The giant loss gap is almost purely **order volume per store-night**: Bengaluru (`44.96` orders/store-night) and Mumbai (`40.06`) are close to breaking even, while Hyderabad (`22.59`) and Gurugram (`23.39`) sit below half of break-even.
- **Delivery promise note:** Night orders have a **15-minute promise**; day orders have a **10-minute promise**. Even though night has a higher on-time % (**80.31%** vs. **66.58%**), night deliveries actually take **3.39 minutes longer on average** (**12.51 min** vs. **9.12 min**).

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
| Less: 22% refund loss *(user assumption)* | −Rs. 2.84 | −Rs. 2.29 | −Rs. 0.55 |
| Less: Rider cost (by IST hour) | −Rs. 58.00 | −Rs. 34.81 | −Rs. 23.19 |
| Less: Packaging cost | −Rs. 7.00 | −Rs. 7.00 | Rs. 0.00 |
| **= Variable CM (before store cost)** | **+Rs. 45.87** | **+Rs. 94.88** | −Rs. 49.01 |
| Less: Fixed night store cost (`896 × Rs. 2,300`) | −Rs. 70.23 | Rs. 0.00 | −Rs. 70.23 |
| **= Contribution Margin (CM) / order** | **−Rs. 24.36** | **+Rs. 94.88** | **−Rs. 119.25** |
| **Total CM (8 weeks)** | **−Rs. 714,893.05** | **+Rs. 13,699,481.55** | — |
| Avg. promised minutes | 15.00 min | 10.00 min | +5.00 min |
| Avg. delivered minutes | 12.51 min | 9.12 min | +3.39 min |
| On-time % | 80.31% | 66.58% | +13.73 pp |
| Refund rate (% of GMV) | 2.72% | 1.81% | +0.91 pp |
| Promo usage % | 18.12% (`NIGHT15`) | 17.89% (`SAVE15`) | +0.23 pp |

*(Minor Rs. 0.01 differences between column subtractions and totals are from rounding each line to 2 decimals; exact unrounded gap is −Rs. 119.25.)*

---

## 2. Contribution Margin by Hour Band (all cities, since launch)

*Note: `04–05 IST` has **0 orders** (Zippto is closed during those two hours).*

| Hour band | Orders | Share | GMV | Disc. | Goods Margin | Fee | Net Rev. | 22% Refund | Rider | Pack. | Var. CM | Store Cost | **CM / order** | **Total CM (Rs.)** | Avg. Min | On-time % | Refund % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **00–03 Night** *(15m promise)* | 29,343 | 16.89% | 475.08 | 10.84 | 102.13 | 11.58 | 113.71 | 2.84 | 58.00 | 7.00 | +45.87 | 70.23 | **−24.36** | **−714,893.05** | 12.51 | 80.31% | 2.72% |
| **06–11 Morning** *(10m)* | 30,545 | 17.58% | 573.51 | 11.63 | 123.61 | 15.00 | 138.61 | 2.37 | 34.00 | 7.00 | +95.25 | 0.00 | **+95.25** | **+2,909,276.88** | 9.12 | 66.46% | 1.88% |
| **12–17 Afternoon** *(10m)* | 49,634 | 28.57% | 577.25 | 11.72 | 124.42 | 15.00 | 139.42 | 2.27 | 34.00 | 7.00 | +96.14 | 0.00 | **+96.14** | **+4,772,017.49** | 9.10 | 66.91% | 1.79% |
| **18–21 Evening** *(10m)* | 49,548 | 28.52% | 574.40 | 11.78 | 123.77 | 15.00 | 138.77 | 2.25 | 34.00 | 7.00 | +95.53 | 0.00 | **+95.53** | **+4,733,085.19** | 9.15 | 66.11% | 1.78% |
| **22–23 Late Eve** *(10m)* | 14,656 | 8.44% | 575.48 | 11.74 | 124.02 | 15.00 | 139.02 | 2.34 | 42.00 | 7.00 | +87.68 | 0.00 | **+87.68** | **+1,285,102.00** | 9.09 | 67.34% | 1.85% |

*Notice:* Every daytime band earns **+Rs. 87.68 to +Rs. 96.14/order** (late evening drops by Rs. 8 purely because rider pay rises from Rs. 34 to Rs. 42 at 22:00). Night is the **only** money-losing band.

---

## 3. Contribution Margin by City (Night vs. Day, and Hour Band)

### City × Day / Night (all values Rs./order unless noted)

| City | Part | Orders | GMV | Disc. | Goods Margin | Fee | Net Rev. | 22% Refund | Rider | Pack. | Var. CM | Store Cost | **CM / order** | **Total CM (Rs.)** | Avg. Min | On-time % | Refund % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hyderabad | night | 5,061 | 478.21 | 11.08 | 102.77 | 11.89 | 114.65 | 2.53 | 58.00 | 7.00 | +47.12 | 101.80 | **−54.67** | −276,700.42 | 12.51 | 80.08% | 2.40% |
| Gurugram | night | 5,239 | 471.39 | 10.92 | 101.30 | 11.38 | 112.68 | 2.83 | 58.00 | 7.00 | +44.85 | 98.34 | **−53.49** | −280,221.90 | 12.56 | 79.92% | 2.73% |
| Mumbai | night | 8,973 | 472.94 | 10.77 | 101.68 | 11.33 | 113.01 | 2.93 | 58.00 | 7.00 | +45.08 | 57.42 | **−12.34** | −110,717.87 | 12.50 | 80.73% | 2.82% |
| Bengaluru | night | 10,070 | 477.32 | 10.74 | 102.65 | 11.75 | 114.39 | 2.92 | 58.00 | 7.00 | +46.47 | 51.16 | **−4.69** | −47,252.86 | 12.51 | 80.26% | 2.78% |
| Bengaluru | day | 48,679 | 574.42 | 11.70 | 123.80 | 15.00 | 138.80 | 2.31 | 34.81 | 7.00 | +94.67 | 0.00 | **+94.67** | +4,608,597.97 | 9.14 | 66.46% | 1.83% |
| Mumbai | day | 44,353 | 575.08 | 11.62 | 123.96 | 15.00 | 138.96 | 2.31 | 34.82 | 7.00 | +94.83 | 0.00 | **+94.83** | +4,205,907.81 | 9.10 | 66.81% | 1.83% |
| Hyderabad | day | 25,581 | 575.15 | 11.80 | 123.94 | 15.00 | 138.94 | 2.23 | 34.80 | 7.00 | +94.91 | 0.00 | **+94.91** | +2,427,876.44 | 9.10 | 66.81% | 1.76% |
| Gurugram | day | 25,770 | 577.50 | 11.88 | 124.44 | 15.00 | 139.44 | 2.28 | 34.81 | 7.00 | +95.35 | 0.00 | **+95.35** | +2,457,099.34 | 9.15 | 66.20% | 1.79% |

### City × Hour Band — CM per Order (Rs.)

| City | 00–03 Night | 06–11 Morning | 12–17 Afternoon | 18–21 Evening | 22–23 Late Eve |
|---|---:|---:|---:|---:|---:|
| **Bengaluru** | −4.69 | +95.35 | +96.73 | +94.65 | +86.48 |
| **Mumbai** | −12.34 | +95.36 | +95.51 | +95.89 | +87.84 |
| **Gurugram** | −53.49 | +95.64 | +96.49 | +96.11 | +88.24 |
| **Hyderabad** | −54.67 | +94.46 | +95.78 | +96.00 | +89.17 |

*(Full step-by-step columns for all 20 city × hour-band rows are saved in [unit_economics.json](data/clean/unit_economics.json).)*

---

## 4. Why Night Loses Money (Day → Night Bridge)

Going from **Day CM (+Rs. 94.88/order)** to **Night CM (−Rs. 24.36/order)** is a drop of **−Rs. 119.25 per order**. Here is every single driver, ranked biggest to smallest:

| Driver | Impact vs. Day (Rs./order) | Share of gap | Plain-English explanation |
|---|---:|---:|---|
| **1. Fixed night store cost** | **−Rs. 70.23** | **58.9%** | `Rs. 2,300/store/night` spread over only `32.75` orders/store-night (`Rs. 2,060,800` total). Almost **Rs. 100/order** in Hyderabad & Gurugram! |
| **2. Higher rider cost** | **−Rs. 23.19** | **19.4%** | Night riders cost **Rs. 58.00/order** vs. **Rs. 34.81/order** during the day (`Rs. 34` from 06–21, `Rs. 42` from 22–23). |
| **3. Lower order value (net of discount)** | **−Rs. 21.85** | **18.3%** | Night baskets are **Rs. 100.22 smaller** (Rs. 475.08 vs. Rs. 575.30), costing **−Rs. 22.05** in 22% goods margin (slightly offset by **+Rs. 0.20** from smaller average discounts). |
| **4. Free delivery (blended fee drop)** | **−Rs. 3.42** | **2.9%** | Night *list* fee is Rs. 25 (higher than day's Rs. 15!), **but** half of users got free delivery (`Rs. 0`), pulling the blended fee down to **Rs. 11.58**. Across `15,754` free-delivery orders, Zippto waived **Rs. 393,850** (`Rs. 13.42/night order` vs. charging all night orders Rs. 25). |
| **5. Higher refund rate** | **−Rs. 0.55** | **0.5%** | Night refund rate is **2.72%** vs. **1.81%** day (+0.91 pp), adding only Rs. 0.55/order in 22% lost margin. Real issue, tiny share of the cash gap. |
| **6. Packaging** | **Rs. 0.00** | **0.0%** | Flat Rs. 7.00 both day and night. |
| **Total Day → Night gap** | **−Rs. 119.25** | **100.0%** | Sum of rounded lines = −Rs. 119.24 (Rs. 0.01 rounding). |

### Free delivery vs. Rs. 25 fee at night (same 56 nights)

| Experiment group | Night orders | AOV (GMV) | Delivery fee | Net rev./order | Var. CM/order | Total Var. CM (Rs.) | Avg. min | On-time % | Refund % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Free delivery (`Rs. 0`)** | 15,754 | Rs. 475.54 | Rs. 0.00 | Rs. 102.26 | **+Rs. 34.43** | Rs. 542,388.66 | 12.51 | 80.36% | 2.70% |
| **Control (`Rs. 25`)** | 13,589 | Rs. 474.54 | Rs. 25.00 | Rs. 126.99 | **+Rs. 59.13** | Rs. 803,518.29 | 12.52 | 80.26% | 2.73% |

**Wait — look at those two columns together!** Free delivery generated **+2,165 more orders** (+14.85% per assigned user), **but** it made **Rs. 261,129.63 LESS total variable contribution margin** (`Rs. 542k` vs. `Rs. 804k`) because giving up Rs. 25 per order crushed variable CM by **41.8%** (`+Rs. 59.13 → +Rs. 34.43`). We will test statistical significance and novelty effects formally in Step 4!

*Note on promo codes:* `NIGHT15` is used on **18.12%** of night orders (avg. discount Rs. 59.82 on orders where used) vs. `SAVE15` on **17.89%** of day orders (avg. discount Rs. 65.54). Average discount across *all* orders is actually slightly *lower* at night (Rs. 10.84 vs. Rs. 11.73), so promos are **not** what makes night worse than day.

---

## 5. Break-Even Orders per Store per Night

*Formula:* `Break-even orders / store / night = Rs. 2,300 ÷ Variable CM per night order`

| Scope | Actual orders / store-night | Blended Var. CM | **Break-even (blended)** | **% of BE** | Break-even at **Rs. 25 fee** (control) | Break-even at **Rs. 0 fee** (free deliv.) |
|---|---:|---:|---:|---:|---:|---:|
| **All 4 cities (16 stores)** | **32.75** | Rs. 45.87 | **50.14** | **65.3%** | **38.90** *(Var. CM Rs. 59.13)* | **66.80** *(Var. CM Rs. 34.43)* |
| **Bengaluru (4 stores)** | **44.96** | Rs. 46.47 | **49.49** | **90.8%** | **39.10** *(Var. CM Rs. 58.82)* | **64.74** *(Var. CM Rs. 35.53)* |
| **Mumbai (4 stores)** | **40.06** | Rs. 45.08 | **51.02** | **78.5%** | **39.01** *(Var. CM Rs. 58.96)* | **68.51** *(Var. CM Rs. 33.57)* |
| **Hyderabad (4 stores)** | **22.59** | Rs. 47.12 | **48.81** | **46.3%** | **37.64** *(Var. CM Rs. 61.10)* | **66.74** *(Var. CM Rs. 34.46)* |
| **Gurugram (4 stores)** | **23.39** | Rs. 44.85 | **51.28** | **45.6%** | **39.62** *(Var. CM Rs. 58.06)* | **68.01** *(Var. CM Rs. 33.82)* |

**What this means (with an important warning):**
1. At the **current blended mix**, *zero* cities break even — Bengaluru needs 4.53 more orders/store-night (`44.96` actual vs. `49.49` needed), Mumbai needs 10.96 more (`40.06` actual vs. `51.02` needed), Hyderabad needs 26.22 more (`22.59` actual vs. `48.81` needed), and Gurugram needs 27.89 more (`23.39` actual vs. `51.28` needed).
2. At **Rs. 25 delivery fee economics** (break-even ~**38.90 orders/store-night** needed overall), blended actual volume in **Bengaluru (`44.96` actual vs. `39.10` needed)** and **Mumbai (`40.06` actual vs. `39.01` needed)** *appears* to be above break-even.
   - **Important warning:** Those `44.96` and `40.06` numbers *include* extra orders driven by free delivery! When you remove free delivery, volume drops—we must check in **Step 4** whether control-group demand alone clears the Rs. 25-fee break-even in Bengaluru and Mumbai!
3. **Individual store check:** Under the current blended mix, **all 16 night-enabled stores lose money**. Closest is `SBEN01` (Bengaluru: `46.21` actual vs. `48.77` needed, **−Rs. 2.61/order**); worst total cash loss is `SGUR00` (Gurugram: `22.66` actual orders/night, **−Rs. 70,872.59** over 8 weeks).
4. **Weekly trend (Weeks 9–16):** Night volume **did not grow** toward break-even—it slipped from **35.23 orders/store-night** in Week 9 (`3,946` orders) to **31.59** in Week 16 (`3,538` orders). Store cost per order climbed from Rs. 65.28 to Rs. 72.81 as volume cooled.

---

## 6. Reconciliation Check Against `ANSWERS.md`

All automated assertions in [unit_economics.py](unit_economics.py) passed:

| Check | `ANSWERS.md` (Step 2) | `UNIT_ECONOMICS.md` (Step 3) | Match? |
|---|---:|---:|---|
| Night orders since launch | 29,343 | 29,343 | Yes |
| Day orders since launch | 144,383 | 144,383 | Yes |
| Night CM / order | −Rs. 24.36 | −Rs. 24.36 | Yes |
| Night total CM | −Rs. 714,893.05 | −Rs. 714,893.05 | Yes |
| Day CM / order | +Rs. 94.88 | +Rs. 94.88 | Yes |
| Day total CM | +Rs. 13,699,481.55 | +Rs. 13,699,481.55 | Yes |
| Hyderabad night CM / order | −Rs. 54.67 | −Rs. 54.67 | Yes |
| Gurugram night CM / order | −Rs. 53.49 | −Rs. 53.49 | Yes |
| Mumbai night CM / order | −Rs. 12.34 | −Rs. 12.34 | Yes |
| Bengaluru night CM / order | −Rs. 4.69 | −Rs. 4.69 | Yes |
