# Angel One F&O contracts per order: which window, and does India VIX matter? (10 Dec 2026)

Two questions from AB:
1. Which projection of contracts per order (CPO) predicts best: last month, a 2-, 3-, 6- or 12-month average, or longer?
2. Does CPO move with India VIX?

**Answer.** (1) The 3-month average is the best or tied-best in every test, the rule switch (k) has used since 10 Dec
2026 (PR #42). The 2-, 4- and 6-month averages are close; the gaps are not statistically significant. (2) No correlation
with VIX, by level or by monthly change. Holding market F&O volume fixed, a 1-point VIX rise goes with about 1.2% lower
CPO, but adjusting for it does not reliably beat the 3-month average yet. No model change.

## Data
- `cpo_monthly_run_8bcc26ae.json`: the engine's monthly F&O calibration (`sb_calibration`, segment `fo`, actual months)
  from live run `8bcc26ae` (as of 9 Dec 2026, switches a–k): CPO = Angel share × market contracts ÷ (total orders × F&O %
  of orders). Oct 2024 – Nov 2026. Oct and Nov 2026 use the projected F&O % of orders (Q3 FY27 not reported yet).
- Jun, Aug, Sep 2024 rebuilt in `1_build_series.py` with the same formula from staged workbook facts (share_fo,
  total_orders, quarterly orders_fo / orders_total) and `sb_market_daily`; Apr, May, Jul 2024 have no F&O share in the DB.
- `india_vix_history.json`: daily India VIX closes (Yahoo `^INDIAVIX`), Dec 2016 – 9 Dec 2026, from
  sucaanalytics-max/ExchangesDash `dashboard/data/india_vix_history.json` (read-only copy). Monthly = mean of daily closes.

**Regime break.** SEBI's F&O measures (20 Nov 2024: larger contracts, one weekly expiry per exchange) cut CPO from
about 21–29 (Jun–Nov 2024) to about 11–16 (from Jan 2025). All tests use Jan 2025 onward, and no average or change
crosses the break.

## 1. Window backtest (`3_backtest_windows.py`, `4_paired_test.py`)
Error = ln(actual ÷ forecast), which carries one for one into projected F&O orders and revenue.

| Method | Mean abs error, 1M ahead, Jul-25 – Nov-26 (n=17) | Jan-26 – Nov-26 (n=11) | 2M ahead, Aug-25 – Nov-26 (n=16) |
|---|---:|---:|---:|
| **3M avg** | **6.5%** | **6.2%** | 7.2% |
| 4M avg | 6.5% | 6.2% | 7.4% |
| 6M avg | 6.9% | 6.5% | 8.1% |
| 2M avg | 7.0% | 7.5% | 7.1% |
| Last month | 7.2% | 8.3% | 8.0% |
| 12M avg | — | 9.9% | — |
| All months since Jan-25 | 9.0% | 10.5% | 10.1% |

- Last month vs 3M avg: 0.7 pp gap, 3M better in 9 of 17 months, sign-flip p = 0.57. Not significant.
- Monthly changes reverse (autocorrelation −0.36; s.d. 10.3%), which is why one month alone is noisy.
- CPO has risen about 1% a month since early 2025, so 12-month and all-history averages run low (bias +7.5% to +10%).
- Dropping Oct/Nov 2026 (projected F&O %), or using the longer Apr-25 – Nov-26 sample, changes nothing material.

## 2. India VIX (`2_vix_levels.py`, `6_vix_monthly_changes.py`)
| Test, Jan-25 – Nov-26 | Result |
|---|---|
| CPO level vs monthly average VIX (n=23) | r = −0.05, permutation p = 0.83 |
| ln CPO on trend + VIX | VIX −0.3% per point (t = −0.5); trend +1.0% a month (t = +3.8) |
| % change CPO vs change in VIX: monthly avg points / avg % / month-end points / month-end % (n=22) | r = −0.11 / −0.09 / −0.04 / 0.00, all p > 0.6 |
| Last month's VIX change → this month's CPO change | r = −0.12, p = 0.60 |
| Pooled with Jun–Dec 2024 and a post-SEBI dummy (n=29) | VIX −0.3% per point (t = −0.4) |
| VIX up > 1 pt (n=7) / down > 1 pt (n=11) | CPO fell in 5/7 (avg −3.4%) / rose in 8/11; borderline (binomial p ≈ 0.1) |

**Market volume.** Monthly % changes in CPO track % changes in market F&O contracts per trading day
(r = +0.76, elasticity ≈ 0.54): Angel's orders rise about half as fast as market contracts. This is partly mechanical
(market contracts are in CPO's numerator). VIX and volume move together (r = +0.26), so they offset: with volume held
fixed, VIX is −1.2% per point (t = −2.4; partial r ≈ −0.5).

## 3. Do volume or VIX improve the forecast? (`5_volume_adjusted_forecast.py`, `7_vix_volume_forecast.py`)
Betas estimated only from months before the one forecast.

| Method | Jul-25 – Nov-26 | Jan-26 – Nov-26 |
|---|---:|---:|
| 3M avg | 6.5% | 6.2% |
| 3M avg × volume (rolling beta) | 6.5% | 7.6% |
| 3M avg × VIX only (rolling beta) | 5.9% | 6.2% |
| 3M avg × (volume + VIX) (rolling betas) | 5.3% | 6.2% |

Better over the longer window, a tie over the latest 11 months: not adopted. Worth retesting around mid-2027 with
12–18 more post-SEBI months.

## Rerun
```
cd out/analysis/cpo_window_vix
for f in [1-7]_*.py; do python3 -I "$f" > "results/${f%.py}.txt"; done
```
`series.json`, `chart.json` and `chg.json` are intermediate outputs of steps 1, 2 and 6. To refresh the inputs, export
the `fo` monthly rows of the latest live run from `sb_calibration` and the VIX file from ExchangesDash.
