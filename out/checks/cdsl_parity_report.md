# CDSL model parity report (engine vs workbook, 4 Dec 2026)

Engine: `src/engine/cdsl_model/`. Oracle: `tests/fixtures/cdsl_model_wb_20261204.json` (cached workbook values). Regenerate with `python3 out/checks/cdsl_parity_report.py`; tests in `tests/test_cdsl_model.py`.

## 1. 9_PL_Model rows 10-62, columns D..AA and AC..AH

Cells compared: **1044**; matched within tolerance: **1044**; mismatches: 0.

Max absolute diff by tolerance class (tolerances: Rs cr and EPS 0.01 abs; ratios/growth/k/share 1e-6 abs; index, holders, accounts, folios 1e-4 relative):

- Rs crore and EPS (0.01 abs): 4.775e-12
- ratios, growth, margins, k, share (1e-6 abs): 4.663e-15
- index levels, holders, accounts, folios (abs diff shown; tol 1e-4 rel) (1e-4 rel): 4.729e-11

| row | label | cells compared | matched | max abs diff |
|---|---|---|---|---|
| 10 | Nifty 500 growth, quarter on quarter | 24 | 24 | 4.44e-16 |
| 11 | Nifty 500, quarter-end close | 30 | 30 | 4.73e-11 |
| 12 | Nifty 500 return, 12 months to PRIOR quarter-end | 24 | 24 | 3.89e-16 |
| 13 | Market listed-equity holders, quarter-end | 30 | 30 | 4.97e-14 |
| 14 |   growth QoQ | 24 | 24 | 6.94e-17 |
| 15 | FY average holders (0.5 x opening + 3 qtr-ends + 0.5 x closi | 5 | 5 | 4.26e-14 |
| 17 | Billed folios for the year | 30 | 30 | 8.53e-14 |
| 18 | Folio-based AIC for the year | 24 | 24 | 7.96e-13 |
| 19 | Residual for the year | 24 | 24 | 4.26e-14 |
| 20 | AIC for the year | 30 | 30 | 7.96e-13 |
| 21 | k behind the bill | 24 | 24 | 4.66e-15 |
| 23 | Annual issuer charges (AIC) | 30 | 30 | 7.96e-13 |
| 24 | Transaction charges | 30 | 30 | 4.55e-13 |
| 25 | IPO / corporate action income | 30 | 30 | 4.83e-13 |
| 26 | Online data charges | 30 | 30 | 4.83e-13 |
| 27 | Other income (incl. investment income) | 30 | 30 | 2.27e-13 |
| 28 |   of which investment income | 23 | 23 | 2.13e-13 |
| 29 |   of which other income ex-investment | 23 | 23 | 2.84e-14 |
| 30 | Total income | 30 | 30 | 4.77e-12 |
| 31 |   Operating revenue (AIC + transaction + IPO/CA + online dat | 30 | 30 | 4.55e-12 |
| 32 | Reported total income (deck) | 10 | 10 | 0.00e+00 |
| 33 | Check: total - reported | 10 | 10 | 0.00e+00 |
| 36 | Employee cost | 30 | 30 | 1.71e-13 |
| 37 | IT cost | 30 | 30 | 4.12e-13 |
| 38 | SEBI / IPF | 30 | 30 | 3.55e-13 |
| 39 | Other admin | 30 | 30 | 5.12e-13 |
| 40 | Total expenses (excl. tax) | 30 | 30 | 2.05e-12 |
| 41 | Reported total expenses (deck, excl. tax) | 10 | 10 | 0.00e+00 |
| 42 | Check: total - reported | 10 | 10 | 0.00e+00 |
| 45 | Profit before tax | 30 | 30 | 1.82e-12 |
| 46 | Tax | 30 | 30 | 5.68e-13 |
| 47 | Net profit (PAT) | 30 | 30 | 6.82e-13 |
| 48 | Reported net profit (deck) | 10 | 10 | 0.00e+00 |
| 49 | Check: PAT - reported | 10 | 10 | 0.00e+00 |
| 50 | EPS | 30 | 30 | 4.62e-14 |
| 53 | PBT margin (PBT / total income) | 30 | 30 | 6.11e-16 |
| 54 | PAT margin | 30 | 30 | 6.66e-16 |
| 55 | Expenses / total income | 30 | 30 | 5.55e-16 |
| 56 | Total income growth YoY | 25 | 25 | 7.49e-16 |
| 57 | AIC growth YoY | 25 | 25 | 4.86e-16 |
| 58 | PAT growth YoY | 25 | 25 | 8.88e-16 |
| 62 | CDSL BO accounts, period-end | 24 | 24 | 5.00e-12 |

Every fixture cell is covered: the test asserts compared == numeric cached cells == 1044 (no skipped cells).

## 2. Intermediate sheets

| sheet | cells compared | mismatches | max abs diff |
|---|---|---|---|
| 9a_PL_Drivers | 23 | 0 | 2.84e-14 |
| 5_CDSL_Share | 10 | 0 | 3.33e-16 |
| 6_Method2 | 51 | 0 | 2.84e-13 |
| 10_IPO_CA | 186 | 0 | 5.00e-12 |
| 11_Online_Data | 107 | 0 | 5.00e-12 |
| 12_Txn_Charges | 96 | 0 | 5.12e-13 |
| 13_Other_Income | 149 | 0 | 3.87e-12 |
| **total** | **622** | **0** | |

Cells: 9a B7-B12, B15, B22, B24, B29, B30, rows 41-43; 5_CDSL_Share C62:C66 (+counts B62:B66); 6_Method2 rows 13, 19, 20, 21, 30, 32, 34-38, 44-47, C33, C39; 10_IPO_CA rows 34-41, calibration rows 48-61 (B, G, H, I), C63:C66, B7-B15, B18, C24:F24; 11_Online_Data rows 21-25, C34:F42 calibration, C44:C47, B7-B13; 12_Txn_Charges rows 16-19, calibration rows 26-33, B7-B10; 13_Other_Income rows 26-36, F50:F53, B9, B12, B13, B15, B17.

## 3. Back-tests

Dashboard method 1 (holders; workbook 6_Method2 rows 27-39), equals CSV `AIC_method2_backtest.csv` headline rows `total|b_sebi c_share_x_k` and 6_Method2 C30:E32, C38:E38 to 1e-6:

| bill | pred folios | folio error | pred AIC | AIC error |
|---|---|---|---|---|
| FY25 | 22.598925 | -0.007077 | 289.088172 | -0.113226 |
| FY26 | 32.420413 | -0.025243 | 432.264544 | -0.052051 |
| FY27 | 37.572886 | -0.029876 | 503.441749 | -0.020541 |

FY28 nowcast: folios 40.255016, AIC 530.775174 (CSV 40.255016 / 530.775174).

Trended-k back-test (map 6.1): FY26 bill -1.830% (expected -1.830%), FY27 bill -0.475% (expected -0.475%).

Dashboard method 2 (BO accounts; CSV `AIC_method1_backtest.csv`), monthly basis, a_last folio errors FY25/FY26/FY27: +13.5% / -4.1% / +4.8%; AIC errors -0.4% / -6.5% / +4.4%. k (folios per account) FY23..FY26: 2.6630 / 2.3456 / 2.4471 / 2.3348. All 58 numeric `monthly` / `quarter-end` / `nowcast` rows reproduced at the CSV printed precision.

FY28 nowcast a_last: to-date folios 43.782 / AIC 569.57; flat folios 44.632 / AIC 578.93.

## 4. Differences and explanations

- No numeric difference in the P&L chain: every cached cell matches to float precision (see section 1).
- CSV method-2 rows are printed with 2-4 decimals, so the "1e-6 relative" test is applied at the printed precision (half a unit in the last printed place); the engine values are exact. The `err +x%` text in the CSV is checked to 0.05 pp.
- The formula map says 13_Other_Income Q33 and Q36 do not exist; the workbook dump has both (Q4FY30 PAT and closing treasury). The engine computes and the test compares them (workbook wins).
- FY27 AIC: row 20 FY27 = 514 and row 23 FY27 = 515 (named quirk QUIRK_FY27_BILL_514 / 515); both reproduced.
- 1_Inputs FY24 AIC (255) feeds only the FY24 residual (40.5) used by the FY25-bill back-test; no FY24 P&L exists.
- Method 2 projected month-ends are a Tusk assumption pending AB (4 Dec 2026); there is no workbook oracle for FY28-FY30 method-2 bills.

## 5. [SOURCE NEEDED] list

- 9a_PL_Drivers B31: shares 20.9 cr (sheet note E31: "[SOURCE NEEDED]: share count from CDSL's latest shareholding pattern").
- FY24 annual P&L: absent from 9_PL_Model (FY columns start FY25); spec 3.6 needs it from AR FY24 or decks with pages.
- Quarterly PAT before Q1FY25 (3-year trailing P/E): not in the workbook; valuation module has no history to run on yet.
- 9_PL_Model rows 28/29 (investment / ex-investment split): blank for Q1FY25..Q1FY26 (disclosed from Q2FY26); FY25/FY26 FY columns blank.
- Actual P&L constants with a blank row-8 source text: none (all ten columns D..M carry a deck page in row 8); the page is per column, not per line, so line-level pages are still to be added in Phase 3.
- 9a B19, B20, B21, B23: typed nowcast inputs from the 26 Nov 2026 tracker run; to be replaced by the live nowcast (src/engine/cdsl.py) via a named switch.
- 13_Other_Income: D53 e-voting 22 (call-sourced), B16 capex 54.79, B10/B11 treasury Mar-25/Mar-26, G48 (35) are typed, sources are in the workbook text only.
- 10_IPO_CA: E48:F51 (FY24 BO accounts and revenue) typed; demerger holder counts typed (pending events use parent holders, quarters estimated).
- AIC_method1 CSV Mar-22 (630.0) and Oct-26 (1962.61235) BO accounts exist only in the CSV, not in 5_CDSL_Share.
- NSDL accounts missing for Sep-22, May-24, Oct-25 (months dropped from the share average).
- 9_PL_Model row 10 FY30 3.0% Nifty view is a Tusk assumption beyond management's view (map item 32).
- FY25/FY26 IPF base and the Nifty 500 daily feed confirmation (spec section 8).
