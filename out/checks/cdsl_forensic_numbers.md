# CDSL dashboard: forensic numbers check (live, read-only)

- Pulled: 5 Dec 2026, https://depository-tracking.vercel.app, all 8 views with a `_=<ts>` cache-buster.
- Live run: as_of 2026-12-04, engine b8bfea430abd, costs_mode v2, 1,379 lines, parity_pass true.
- Tracker run: 9db4b431, as_of 2026-12-04.
- Local `out/cdsl/run_2026-12-04/model_lines.json` matches the live lines exactly (0 of 1,379 differ). `valuation.json` is identical too. `inputs.json` and `evidence.json` differ only in key order, int/float types and the fixture path.
- Scripts and pulled JSON: /private/tmp/claude-501/s/998673832222/scratchpad/f/

## Verdict
No material numeric defect. Everything below ties to 1e-6 or better:
- P&L arithmetic
- the JS mirror
- the valuation bands and P/E
- the tracker daily rows, summary and calibration

There are 5 low-severity findings (one is a known parity quirk) and 2 info notes.

## What was checked (all pass)

### 1. P&L arithmetic (all 30 periods)
These identities all hold to 1e-6, with no exceptions:
- r31 = r23+r24+r25+r26
- r30 = r31+r27
- r27 = r28+r29
- r40 = r36..r39
- r45 = r30−r40
- r47 = r45−r46
- r50 = r47/20.9
- r53, r54 and r55 ratios
- r33, r42 and r49 = 0 for every reported quarter
- tax = 25% of PBT in estimate quarters
- r18 = r17×11 and r20 = r18+r19 in estimates

Other P&L checks:
- **FY columns:** they equal the sum of the quarters, or Q4 for the point rows 11, 13, 17 and 20.
- **YoY:** r56, r57 and r58 (quarterly and FY) recompute exactly.
- **v2 rows:** r36 = v2_employee, r37 = v2_it, r38 = sebi+ipf+dp, and r39 = the other components − associate, for every estimate quarter.
- **Tags:** Q1 FY25 to Q2 FY27, FY25 and FY26 are `actual`; Q3 FY27 onward and FY27 to FY30 are `estimate`. There are no actual tags after Q2 FY27.
- **Spot checks of the v2 drivers all tie:**
  - SEBI fee = 2% of AIC
  - DP incentive = 5.2% of AIC
  - CSR = 2% of the 3-year average PBT
  - employee growth = (47+46)/(39+41) − 1 = 16.25%, compounding
  - IPF closed form, Q3 FY27: 8.57
  - treasury roll: Q3→Q4 FY27 1518.85→1664.44; the FY27 dividend of 332.6 in Q2 FY28 = 0.5857 × 567.85

### 2. JS mirror vs engine
Ran `35-cdsl-model.js` in node on view=inputs with the published switches (costs_mode v2):
- All 1,379 published cells are reproduced, with no missing or extra cells and no tag mismatches.
- Largest absolute difference: 4.2e-8 (r11 Q3 FY29). Others: r30 4.9e-9, r62 4.5e-9, v2_treasury_start 4.7e-9. All other lines are below 1e-9.
- 0 cells exceed the 1e-6 relative tolerance.

Workbook vs v2 mode:
- Actual periods are identical in both modes.
- The estimates differ only in r36, r38 and r39, and the knock-on rows: r27, r28 and r30 through the treasury, then r40 to r58.
- FY30 PAT is 892.5 under v2 and 928.7 in workbook mode. The gap comes mainly from v2's employee cost (284.9 vs 217.0), because v2 compounds 16.25% a year where workbook mode tapers. This is consistent with the design.

### 3. Valuation
- **P/E:** close × shares ÷ TTM PAT holds on all 894 days.
- **TTM PAT:** it equals the sum of the four listed quarters, and the quarter enters on its results date (0 lags).
- **Shares:** 10.45 cr before the 2024-08-23 ex-date and 20.9 cr from it.
- **Bands:** for 6M, 1Y, 2Y, 3Y and since 1 Apr 2025, the n, mean, STDEV.S and ±1/±2 SD levels match a recompute exactly. 3Y: n = 746, mean 59.47, SD 6.93, ±1 SD 52.54–66.40.
- **JS window:** `cdslVAddMonths` gives the same 3Y start (2023-12-04).
- **Latest close:** 1434.0 on 2026-12-04, the same as the last row of `out/prices/cdsl_nse_closes.csv`. TTM P/E is 59.36.
- **Forward P/E:** FY27 EPS 27.1696 and FY28 EPS 29.2943 equal r50, giving forward P/Es of 52.78 and 48.95.
- **Implied FY28 price:** 1742.06 = 3Y mean × FY28 EPS.

### 4. Tracker
- **Daily rows:** 540 rows, 2024-10-01 to 2026-12-04, with no duplicates. revenue = debits × Rs 0.35 on every row.
- **Quarter sums:** the daily revenue adds up to the reported charges exactly for every quarter: Q3 FY25 59, 49, 62, 59, 60, 59, 66, and Q2 FY27 68.
- **Summary average daily revenue (ADR):** the Q, FY, M, week and weekday cells all recompute exactly once the five special sessions are excluded. These are three Muhurat sessions (2024-11-01, 2025-10-21, 2026-11-08) and two weekend Budget-day sessions (2025-02-01, 2026-02-01).
- **Comparisons:** WoW, vs 45 days, QoQ and YoY recompute.
- **Calibration rows:** all tie:
  - cdsl_trades = cash × 0.8
  - debits = reported × 10 / 3.5
  - trades per debit (tpd) = cdsl_trades / debits
  - estimate = trades / (average of the last 2 quarters' tpd) × 0.35
  - Q3 FY27 to date: 50.94
- **Cross-check with the model:** the open-quarter ADR of 1.178 × about 62 sessions is about 73, which agrees with the model's r24 Q3 FY27 of 73.24.

### 5. Evidence
Recomputes of the regressions and back-tests all tie:
- **OLS fits** (intercept, slope, R², STEYX):
  - online data, n = 9
  - IPO, n = 14
  - m1 holder regression, n = 19
- **AIC back-tests:**
  - m1 back-test: pred = holders × share × k, plus the residual
  - m2 back-test: folios = k × average accounts, AIC = folios × 11 + residual
- **Transaction-charge panels:** txn_calibration and txn_backtest (ratio, predicted, miss).

Rendering:
- [SOURCE NEEDED] appears only inside text notes, never in a numeric field.
- Every null numeric field in the evidence is rendered as '—' by `35-cdsl.js`; no NaN reaches the page.

## Findings

### F1 (Low): FY27 AIC is 515 in the P&L but 514 as "AIC for the year"
- **Where:** lines r23 (FY 2027 = 515.00) vs r20 (FY 2027 = 514.00).
- **Evidence:** Q3 and Q4 FY27 estimates in r23 are both 129.00, a copy of Q2 FY27. r20 / 4 would give 128.5.
- **Also uses 514:** the evidence panel `m1_backtest`, whose reported_aic for FY27 is 514.
- **Knock-on:** r57 FY27 AIC growth is 12.94%; on 514 it would be 12.72%.
- **Cause:** a deliberate workbook-parity quirk, QUIRK_FY27_BILL_514. See `src/engine/cdsl_model/aic_m1.py:23-24, 296` and `35-cdsl-model.js:261`.
- **Effect:** FY27 total income and PBT are overstated by Rs 1 cr compared with the 514 bill. The two numbers are internally inconsistent on the page, but this is documented parity behaviour, not a code bug.

### F2 (Low): duplicated quarters in the "Investor deck, by quarter" cost chart
- **Where:** evidence `costs_history.quarterly_deck` carries the same quarter from several decks:
  - IT, Q1 FY23: 8 and 9
  - employee, Q4 FY23: 18 and 19
  - other admin, Q1 FY23: 48, 47 and 28
  - other admin, Q2 FY23: 55, 54 and 27
  - other admin, Q3 FY23: 52 and 27
  - other admin, Q4 FY23: 27 and 26
- **Front end:** `35-cdsl.js:706` builds the x-axis from `Q.it.map(r => r.quarter)`, so "Q1 FY23" appears twice. Each series then takes the first match with `.find`, which is the oldest deck, not the restated figure.
- **Effect:** other admin plots 48, 55, 52, then 27. That is the pre-restatement basis for Q1 to Q3 FY23 next to the restated basis from Q4 FY23, so the series shows a false break of about 25 cr.
- **Cause:**
  - `src/live/cdsl_evidence_panels.py:331-341` appends every fact without de-duplicating by quarter.
  - `35-cdsl.js:706-707` uses the IT quarters as the axis and takes the first match.
- **Expected:** one value per quarter, the latest restated deck figure.

### F3 (Low): two sources give different cash trades for the same quarters
- **Where:** cash_trades_mn for Q3 FY26 is 2116.998 in evidence `txn_backtest` (workbook 'backtesting cash' sheet) and 2118.927 in tracker `calibration` (the live database).
- **Knock-on:** different checks for the same quarters:
  - Q3 FY26: 55.657 vs 55.708
  - Q4 FY26: 65.332 vs 65.303
  - Q1 FY27: 66.767 vs 66.739
- **Other quarters:** all identical.
- **Cause:** different inputs, `data/extracted/cdsl_cash_trades_quarterly.json` (`cdsl_evidence_panels.py:148`) vs the tracker's database series. The evidence note acknowledges rounding differences, but the gap is a 1.9 mn trade-count difference, not rounding.
- **Next step:** identify the session(s) in Q3 FY26 that differ.

### F4 (Low): the ex-date note contradicts its own data
- **Where:** valuation `ex_dates[0]` has method "close_break" and nse_prev_close = prior_close = 2898.1, yet its note reads "NSE prev_close differs from prior close".
- **Cause:** the note text is hard-coded at `src/live/cdsl_model_publish.py:386`, whatever method `find_ex_dates` used (`cdsl_nse_prices.py:144-145`).
- **Effect:** none on the numbers.

### F5 (Low): the P/E chart help text calls the pre-ex-date closes "bonus-adjusted", but they are raw
- **Where:** `35-cdsl.js:1133`.
- **Evidence:** the close is 2898.1 on 2024-08-22 and 1568.5 on 2024-08-23. The engine's own note says the closes are "raw (unadjusted)" and shows 10.45 cr shares before the ex-date.
- **Effect:** none on P/E (it is basis-invariant), but the text is wrong.

### I1 (Info): r28 investment income Q4 FY26 = 2.00
Investment income is 2.00 in Q4 FY26, against 21 and 28 in the two prior quarters and 44 in the next one. It comes from `pl_actual` (the deck) and ties to r27 = 29. It is worth checking against the deck page; not verified here.

### I2 (Info): small presentation gaps
- Unit strings are mixed: "Rs cr" on the P&L rows, "Rs crore" on the v2_* rows.
- The v2_* component lines have no FY27 total, because only Q3 and Q4 FY27 are estimates.
- run.json reports `counts.sb_cdsl_valuation` = 0 while view=valuation serves 894 days. run.json's valuation_note explains this.

## Dates
- as_of is 2026-12-04 in run, lines, tracker (live and parity), summary "through", valuation `date_latest` and the NSE csv.
- The tracker summary is 0 days behind.
- The front end's "updated" label uses run.as_of (`35-cdsl.js:1327`), which is consistent.
- No stale view was found.
