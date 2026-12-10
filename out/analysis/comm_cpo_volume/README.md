# Angel commodity contracts per order: projection backtest and India VIX test

AB, 10 Dec 2026: the same two questions as `../cpo_window_vix` (F&O), asked for commodity contracts per order
(CPO, `Commodities!Z`): which projection predicts best, and does it move with India VIX? The answer became live
switch **l** (`src/engine/switches.py`, bridge `out/bridges/l.md`).

## Data
- `comm_monthly_run_8bcc26ae.json`: the 30 actual months, Apr 2024 – Sep 2026, from `sb_calibration` (segment comm,
  live run 8bcc26ae). CPO = MCX contracts ÷ (Angel commodity orders ÷ Angel share of MCX orders).
- `mcx_days.json`: MCX trading days per month from `sb_market_daily` (value > 0), and the Oct–Dec 2026 contracts.
- India VIX: `../cpo_window_vix/india_vix_history.json` (ExchangesDash, Yahoo ^INDIAVIX).
- No regime break (the Nov 2024 SEBI F&O measures did not cover MCX). A commodity month turns actual only when Angel
  reports the quarter's commodity share of orders, so up to 3 months are projected at once: tested 1–3 months ahead.

Run: `python3 -I comm_cpo_backtest.py`; output in `results/comm_cpo_backtest.txt`.

## Findings
1. **CPO trends up with MCX volume:** +2.6% a month (6.85 → 13.05 over the first vs last 6 months);
   corr(ln CPO, ln MCX contracts per trading day) = +0.92, slope β = 0.3955. Monthly changes: r = +0.55 (p = 0.003).
2. **Plain averages all forecast too low** (bias +4% to +27%), longer windows worst. Among them last month, 2M and 3M
   are close (last month vs 3M: p = 0.66).
3. **Volume-adjusted 3M average (switch l) is best at every horizon.** Forecast = mean of the last 3 actual CPOs ×
   (MCX contracts/day in the month ÷ their 3-month average)^β, with β re-estimated each month from earlier months only.

   | Mean abs error | 1M ahead | 2M ahead | 3M ahead |
   |---|---:|---:|---:|
   | Switch l | **9.9%** | **11.7%** | **12.9%** |
   | Engine rule before l (Z41 3M avg, Z42 avg of 2M + Z41, then carry) | 11.9% | 14.7% | 18.2% |
   | Last month | 11.2% | 14.2% | 15.7% |
   | 3M avg | 11.9% | 15.9% | 19.2% |
   | 12M avg | 20.5% | 24.2% | 26.9% |

   Switch l beats the engine rule in 12/18, 12/17 and 13/16 months (sign-flip p = 0.12, 0.06, 0.02); over the
   latest 9 months alone, 11.2% vs 14.1% one month ahead. Bias falls to +2% to +7%.
4. **No VIX link:** level r = −0.03 (p = 0.87), detrended +0.09, monthly changes +0.07 to +0.09 (all p > 0.6),
   partial r after MCX volume −0.02. India VIX measures equity volatility.

## Effect now (last actual month Sep-26, β = 0.3955, MCX/day Jul–Sep avg 20.59 Mn)
| Month | MCX Mn/day | CPO before l | CPO with l | Commodity orders and revenue |
|---|---:|---:|---:|---:|
| Oct 2026 | 25.72 (21 days) | 13.3952 | 14.6255 | × 0.9159 |
| Nov 2026 | 30.35 (22 days) | 13.8890 | 15.6154 | × 0.8894 |
| Dec 2026 (1–9 Dec) | 17.11 (7 days) | 13.8890 | 12.4491 | × 1.1157 (moves as the month fills) |
