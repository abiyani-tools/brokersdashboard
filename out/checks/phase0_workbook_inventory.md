# Phase 0 workbook inventory (read-only check)

Checker: recompute-checker. Workbook `CDSL_AIC_Method2_Workings.xlsx` loaded twice with openpyxl (formulas, then `data_only=True`); never saved. Note: `python3 -I` could not import openpyxl (it lives in the user site dir, which -I disables), so scripts ran as plain `python3` from the scratchpad. Nothing was written except this file and scratch scripts.

Verdict up front: **all 29 spec anchors MATCH the workbook cached values** (to 1 decimal). No None cached values on any P&L/driver/revenue sheet, no errors, no external links, no volatile functions. Real gaps are listed in section 9.

## 1. Sheets

| Sheet | Dimensions | Note |
|---|---|---|
| Summary | A1:D37 | extra (not in spec) |
| 1_Inputs | A1:H27 | billed folios, reported AIC, residual, tariff H27 = 11 |
| 2_Company_Holders | A1:V5575 | raw holders by company (~100k constants) |
| 3a_Spikes | A1:I16 | spike removal |
| 3b_Fills | A1:G4259 | half-yearly filer fills (8,510 formulas) |
| 4_Market_Folios | A1:H25 | cleaned quarter-end holders (col G, crore) |
| 5_CDSL_Share | A1:G67 | monthly CDSL and NSDL accounts, share, FY avg (rows 62-66) |
| 6_Method2 | A1:H50 | calibration m, k; walk-forward back-test |
| 7_FY28_Estimate | A1:G24 | FY28 estimate "to date" (B6 share, B7 k, B11 residual feed 9a) |
| 8_Mkt_Summary | A1:C31 | correlations |
| 8a_Mkt_Data | A1:AQ50 | Nifty closes, holders, growth; cols AP/AQ feed the a, b regression |
| 8b_Mkt_Results | A1:I85 | regressions and tests |
| 8c_Mkt_FY | A1:G22 | |
| 8d_Mkt_Sources | A1:F26 | |
| 9_PL_Model | A1:AH73 | P&L |
| 9a_PL_Drivers | A1:G55 | levers |
| 10_IPO_CA | A1:V173 | |
| 11_Online_Data | A1:V50 | |
| 12_Txn_Charges | A1:V35 | |
| 13_Other_Income | A1:V54 | |

All sheets the spec names exist. Spec says "Sheets 1-13"; the file also has Summary.

## 2. 9_PL_Model layout

- Header row 5 (labels), row 6 Actual/Estimate flag, row 7 FY, row 8 source (deck page for actuals, "Projection" for estimates). Data starts row 9.
- Quarters: D..M = Q1FY25..Q2FY27 (10 actual quarters); N..AA = Q3FY27E..Q4FY30E (14 estimate quarters). AB blank. FY totals: AC..AH = FY25, FY26, FY27E, FY28E, FY29E, FY30E. **No FY24 column.** Columns A=label, B=unit, C=method note (col C of rows 10-62 holds "Method (projection)" text).
- FY columns: flows are `=SUM(4 quarters)` (rows 23-31, 36-40, 45-47, 50 EPS = sum of quarterly EPS, rows 28/29 only FY27E+). Stocks/annual items are point links to the Q4 column: rows 11, 13, 17, 20 (`=G11`, `=O13` ...). Ratios (53-55) recompute from FY totals; growth rows 56-58 are FY/FY-1 (FY25 blank).
- Actual quarters: revenue, cost, tax, BO accounts and reported-comparison rows are hard-coded integers (deck rounding, Rs cr). Rows 10-14 actuals link to 8a rows 41-50; rows 17-21 actuals link to 1_Inputs/6_Method2.
- Check rows: 33 (total income - reported row 32), 42 (expenses - reported row 41), 49 (PAT - reported row 48). Present for D..M only; cached **0 for all 10 actual quarters** in each. No check cells for estimates or FY columns.

Row inventory (f = formula cells, c = constants; act D:M = 10 cols, est N:AA = 14 cols, FY AC:AH = 6 cols):

| Row | Label | Unit | act f/c | est f/c | FY f |
|---|---|---|---|---|---|
| 10 | Nifty 500 growth QoQ | % | 10/0 | 0/14 (yellow inputs) | 0 |
| 11 | Nifty 500 quarter-end close | index | 10/0 | 14/0 | 6 |
| 12 | Nifty 500 return, 12m to PRIOR quarter-end | % | 10/0 | 14/0 | 0 |
| 13 | Market listed-equity holders, qtr-end | cr | 10/0 | 14/0 | 6 |
| 14 | growth QoQ | % | 10/0 | 14/0 | 0 |
| 15 | FY average holders (in Q4 col only: K,O,S,W,AA) | cr | 1/0 | 4/0 | 0 |
| 17 | Billed folios for the year | cr | 10/0 | 14/0 | 6 |
| 18 | Folio-based AIC (billed x 11) | Rs cr | 10/0 | 14/0 | 0 |
| 19 | Residual for the year | Rs cr | 10/0 | 14/0 | 0 |
| 20 | AIC for the year | Rs cr | 10/0 | 14/0 | 6 |
| 21 | k behind the bill | x | 10/0 | 14/0 | 0 |
| 23 | AIC (income) | Rs cr | 0/10 | 14/0 | 6 |
| 24 | Transaction charges | Rs cr | 0/10 | 14/0 | 6 |
| 25 | IPO / corporate action income | Rs cr | 0/10 | 14/0 | 6 |
| 26 | Online data charges | Rs cr | 0/10 | 14/0 | 6 |
| 27 | Other income incl. investment income | Rs cr | 0/10 | 14/0 | 6 |
| 28 | of which investment income | Rs cr | 0/5 (Q2FY26+) | 14/0 | 4 (FY27E+) |
| 29 | of which other income ex-investment | Rs cr | 0/5 (Q2FY26+) | 14/0 | 4 (FY27E+) |
| 30 | Total income | Rs cr | 10/0 | 14/0 | 6 |
| 31 | Operating revenue (rows 23-26) | Rs cr | 10/0 | 14/0 | 6 |
| 32 | Reported total income (deck) | Rs cr | 0/10 | 0 | 0 |
| 33 | Check total - reported | Rs cr | 10/0 | none | 0 |
| 36 | Employee cost | Rs cr | 0/10 | 14/0 | 6 |
| 37 | IT cost | Rs cr | 0/10 | 14/0 | 6 |
| 38 | SEBI / IPF | Rs cr | 0/10 | 14/0 | 6 |
| 39 | Other admin | Rs cr | 0/10 | 14/0 | 6 |
| 40 | Total expenses (excl. tax) | Rs cr | 10/0 | 14/0 | 6 |
| 41 | Reported total expenses (deck) | Rs cr | 0/10 | 0 | 0 |
| 42 | Check | Rs cr | 10/0 | none | 0 |
| 45 | PBT | Rs cr | 10/0 | 14/0 | 6 |
| 46 | Tax | Rs cr | 0/10 | 14/0 | 6 |
| 47 | PAT | Rs cr | 10/0 | 14/0 | 6 |
| 48 | Reported net profit (deck) | Rs cr | 0/10 | 0 | 0 |
| 49 | Check PAT - reported | Rs cr | 10/0 | none | 0 |
| 50 | EPS (PAT / 9a B31) | Rs | 10/0 | 14/0 | 6 (sum of quarterly EPS) |
| 53-55 | PBT margin, PAT margin, Expenses/total income | % | 10/0 | 14/0 | 6 |
| 56-58 | Total income, AIC (row 20), PAT growth YoY | % | 6/0 (Q1FY26+) | 14/0 | 5 (FY26+) |
| 62 | CDSL BO accounts, period-end | lakh | 0/10 | 14/0 | 0 |

Section headers: row 9 "A. Market drivers", 16 "B. AIC build", 22 "C. Income", 35 "D. Expenses", 44 "E. Profit", 52 "F. Ratios", 61 "Memo". Rows 66-73 are notes (text only; row 66 Nifty view, 67 AIC lag, 70 cost tapers, 71 trended k back-test text).

Workbook-wide scan: 9_PL_Model 880 formulas / 409 constants. No `[n]` external-link refs and no `.xls` in any formula; `F._external_links` empty. No NOW/TODAY/RAND/OFFSET/INDIRECT. No #REF/#DIV/0 anywhere (8b_Mkt_Results A4 holds the literal header "#"). **Cached None**: zero on 9_PL_Model, 9a, 10, 11, 12, 13, 1, 4, 6, 7, 8_Mkt_Summary. Cached None does occur in 5_CDSL_Share (E10, E30, E47) and 8a_Mkt_Data (245 cells, cols X,Y,Z,AA,AF,AG,AJ-AQ): these are `IF(...,"")` formulas returning an empty string for months/quarters without data, so expected, not a stale-save symptom. Conclusion: the file was saved after recalculation.

## 3. Spec cell references (9a and 9_PL_Model)

| Spec item | Cell | Label / formula | Cached | Spec | Result |
|---|---|---|---|---|---|
| a | 9a!B7 | `INTERCEPT('8a'!AP8:AP50, AQ8:AQ50)` | 0.012890 | 1.29% | MATCH |
| b | 9a!B8 | `SLOPE(...)` | 0.203098 | 0.203 | MATCH |
| R2 / n | 9a!B9, D9 | `RSQ(...)`; D9 = "19 quarters" | 0.647165 | 0.65 | MATCH |
| CDSL share | 9a!B10 | `='7_FY28_Estimate'!B6` (6_Method2 G20; avg Apr-Sep 26) | 0.803155 | 80.32% | MATCH |
| k | 9a!B11 | `='7'!B7` = 6_Method2 F21 | 1.109086 | 1.1091 | MATCH |
| k growth | 9a!B12 | `='6_Method2'!F21/E21-1` | 0.030797 | 3.08% | MATCH |
| (ref only) | 9a!B13 | 3-yr avg k growth, not used | 0.021222 | n/a | - |
| tariff | 9a!B14 | `='1_Inputs'!H27` | 11 | 11 | MATCH |
| residual | 9a!B15 | `='7'!B11` = 1_Inputs F24 (514 - 38.73x11) | 87.97 | 87.97 | MATCH |
| FY27 billed folios | 9a!B16 | `='1_Inputs'!C9` | 38.73 | (not in spec) | - |
| txn QTD | 9a!B19 | hard-coded | 44.538 | 44.54 | MATCH |
| Muhurat | 9a!B20 | hard-coded | 0.2915 | n/a | in spec only implicitly |
| sessions | 9a!B21 | hard-coded | 37 | 37 | MATCH |
| avg per session | 9a!B22 | `=(B19-B20)/B21` | 1.195851 | | |
| sessions left | 9a!B23 | hard-coded | 24 | | |
| Q3FY27E txn | 9a!B24 | `=B19+B22*B23` | 73.2384 | 73.24 | MATCH |
| SEBI / IPF | 9a!B29 | last-4Q ratio, `SUM(J38:M38)/SUM(J31:M31)` | 0.054434 | 5.44% | MATCH |
| tax | 9a!B30 | `SUM(J46:M46)/SUM(J45:M45)` | 0.25 (exactly) | 25% | MATCH |
| shares | 9a!B31 | hard-coded | 20.9 | 20.9 | MATCH |
| employee taper | 9a!B32 | hard-coded | 0.05 | 5 pts | MATCH |
| IT taper | 9a!B33 | hard-coded | 0.05 | 5 pts | MATCH |
| BO growth Q2FY27 | 9a!B34 | `=M62/I62-1` | 0.171411 | (used only by NOT USED row 39) | see 8 |
| employee lever | 9a!B41 / C / D / E | H2FY27 `(L36+M36)/(H36+I36)-1`; then -taper | 0.1625 / 0.1125 / 0.0625 / 0.0125 | 16.25% | MATCH |
| IT lever | 9a!B42 / C / D / E | same mechanic | 0.369863 / 0.319863 / 0.269863 / 0.219863 | 37% -> 32 -> 27 -> 22 | MATCH (to 0.01 pt: 36.99 not 37.00) |
| other admin | 9a!B43 / C / D / E | `=B43` flat | 0.108333 all | 10.83% | MATCH |
| Nifty view | 9_PL_Model!N10:S10 = 0.035 (Q3FY27..Q4FY28, 6 qtrs); T10:AA10 = 0.03 (8 qtrs) | constants (yellow) | | 3.5% / 3.0% | MATCH. Note row 66: FY30 at 3% is a Tusk extension beyond AB's view |
| Holders Sep-26 | 9_PL_Model!M13 (= 8a G50 = 4_Market_Folios G23) | | 45.5452 | 45.55 | MATCH |
| 9_PL_Model rows 10-14 | see section 2 | | | | exist |
| row 15 | FY avg, Q4 col only (K15 43.7231, O15 45.5112, S15 49.6619, W15 58.2856, AA15 68.0241) | | | | exists |
| rows 17, 21 | P17 `=$O$15*9a!B10*P21`; P21 `=9a!B11*(1+9a!B12)^n`, n=1 (FY28), 2 (FY29), 3 (FY30) | | | | exists |
| rows 18-20, 23 | P18 `=P17*9a!B14`; P19 `=9a!B15`; P20 `=P18+P19`; P23 `=P20/4` | | | | exists |
| row 23 FY27 | N23, O23 `=$M$23` (=129) | | | | Q3, Q4 = Q2 |
| treasury | 13_Other_Income!B17 (formula) | | 1518.85 | 1,518.85 | MATCH |
| yield | 13_Other_Income!B13 `=B12/AVERAGE(B10,B11)` (B12 = 35+SUM(PL I28:K28) = 86) | | 0.0573 | 5.73% | MATCH |
| payout | 13_Other_Income!B15 `=B14/9_PL_Model!AD50` (12.75/FY26 EPS) | | 0.5857 | 58.6% | MATCH |
| capex (treasury) | 13_Other_Income!B16 | hard-coded | 54.79 | 54.79 | MATCH (see 8) |
| e-CAS / e-voting growth, other op | 13!B7 / B8 / B9 | 0.05, 0.10 constants; B9 = AVERAGE(F50:F53) | 8.61 | 5%, 10%, 8.61 | MATCH |
| txn tariff, debits drift | 12_Txn_Charges!B7, B9 | 3.5; `=B8/2` | 3.5; -0.0279 | 3.50; -2.8% | MATCH |
| IPO slope/base | 10_IPO_CA!B10 / B9 / C65 / C66 | fitted `SLOPE/INTERCEPT/RSQ/STEYX` | 0.7467 / 10.1627 / 0.9084 / 7.879 | 0.7467 / 10.16 / 0.91 / 7.9 | MATCH |
| IPO growth | 10!B7 / B8 / B24 / C24 | 3y CAGR FY23-26; 4y CAGR FY22-26; FY26 count | 0.4086 / 0.2091 / 109 / 153.54 | 109 x 1.409; 20.9% | MATCH |
| IPO seasonality | 10!B12:B15 | | 0.0985 / 0.3598 / 0.3674 / 0.1742 | 9.8 / 36.0 / 36.7 / 17.4 | MATCH |
| demerger fee | 10!B16 `=9a!B10`; B17 = 10; I74:I89 `=E*G*H/10^7` | | | | MATCH |
| online data | 11!B12 / B13 / B7 / B8 | fitted | 3.4103 / 0.5368 / 0.1667 / 0 | 3.41 / 0.537 / 16.7% | MATCH (R2 0.9624 at C46) |

## 4. Anchors (9_PL_Model FY columns AC..AH; cached)

| Item | Row | FY27E AE | FY28E AF | FY29E AG | FY30E AH | Spec | Result |
|---|---|---|---|---|---|---|---|
| AIC (income) | 23 | 515.0000 | 547.6429 | 605.0128 | 713.4843 | 515.0 / 547.6 / 605.0 / 713.5 | MATCH x4 |
| AIC for the year (bill) | 20 | **514** | 547.6429 | 605.0128 | 713.4843 | | FY27 differs: row 20 AE = 514 (H1 x 2); row 23 AE = 515 (128+129+129+129) |
| Txn charges | 24 | 273.7068 | 310.3716 | 352.0121 | 399.2392 | 273.7 / 310.4 / 352.0 / 399.2 | MATCH x4 |
| IPO / CA | 25 | 274.9140 | 361.0819 | 492.3860 | 677.8900 | 274.9 / 361.1 / 492.4 / 677.9 | MATCH x4 |
| Online data | 26 | 209.3147 | 246.1738 | 284.9341 | 330.1551 | 209.3 / 246.2 / 284.9 / 330.2 | MATCH x4 |
| Other income incl. investment | 27 | 239.7732 | 238.6301 | 260.4772 | 288.4878 | 239.8 / 238.6 / 260.5 / 288.5 | MATCH x4. Row 27 is a single row: actual quarters constants; estimate quarters `=row28+row29`; FY `=SUM(4 qtrs)`. Rows 28 (investment, 13!row 32) and 29 (ex-investment, 13!row 29) are separate memo rows |
| IT cost | 37 | 221.9178 | 292.9011 | 371.9443 | 453.7211 | FY28 292.9 / FY29 371.9 / FY30 453.7 | MATCH x3 |
| PBT | 45 | 756.2198 | 816.2445 | 966.9324 | 1238.2650 | 756.2 / 816.2 / 966.9 / 1,238.3 | MATCH x4 |
| PAT | 47 | 560.4149 | 612.1834 | 725.1993 | **928.6987** | FY30 928.7 | MATCH |
| EPS | 50 | 26.8141 | 29.2911 | 34.6985 | **44.4353** | FY30 44.44 | MATCH |

Anchors matched: 29 of 29 spec values (AIC 4, txn 4, IPO 4, online 4, other income 4, IT 3, PBT 4, PAT 1, EPS 1), all MATCH. No MISMATCH, no NOT FOUND. Other cached FY values for the record: total income 1512.71 / 1703.90 / 1994.82 / 2409.26; total expenses 756.49 / 887.66 / 1027.89 / 1170.99; PAT 560.41 / 612.18 / 725.20 / 928.70; FY25 and FY26 PAT 526 / 455; EPS FY25 25.17, FY26 21.77.

## 5. FY columns, FY24, checks

- FY totals are separate formulas per column (not a generic shifted formula): flows `=SUM(Q1:Q4)`, point-in-time `=Q4 cell`, ratios recomputed. EPS FY = SUM of quarterly EPS (equals FY PAT / 20.9 because shares are constant). FY25/FY26 rows 28-29 blank (investment income only disclosed from Q2FY26, so FY26 split would be partial); 13!B12 adds a typed 35 for Q1FY26 (FY26-Q1 call p.9).
- No FY24 anywhere on 9_PL_Model; FY25 growth rows (56-58 AC) blank, Q1-Q4FY25 YoY blank. FY24 P&L must come from AR FY24 / deck as the spec says. (1_Inputs has FY24 AIC 255 and billed folios 19.5 only.)
- Check rows 33, 42, 49 exist and are 0 for D..M (all 30 cells cached 0). Reported rows 32/41/48 are constants for D..M. Row 41 is expenses excluding tax.

## 6. Formula dependency map

9_PL_Model formulas depend on these other sheets:

- `8a_Mkt_Data` (rows 41-50: cols E Nifty500 close, G holders, L growth, O QoQ return, S trailing return) for actual rows 10-14. 8a G rows link to `4_Market_Folios`!G (cleaned holders), which links to `2_Company_Holders` (raw), `3a_Spikes`, `3b_Fills`. These are the hard-coded input end of the chain.
- `9a_PL_Drivers`: B7, B8 (holder equation), B10, B11, B12, B14, B15, B29, B30, B31, B41:E43 (cost levers).
- `1_Inputs`: C7:C9 billed folios, F22:F24 residual, B24 (AIC 514 for FY27).
- `6_Method2`: row 21 (k) for actuals; D21/E21/F21 and 9a B12.
- `7_FY28_Estimate`: B6, B7, B11 (via 9a B10, B11, B15).
- `12_Txn_Charges` row 19 (N24:AA24), `10_IPO_CA` row 41 (row 25), `11_Online_Data` row 24 (row 26) and row 25 (row 62), `13_Other_Income` rows 32 (row 28) and 29 (row 29).

Back-references (these create ordering requirements, no true circularity): 13_Other_Income row 33 pulls 9_PL_Model PAT (row 47) -> treasury roll-forward -> next quarter investment income (row 32) -> next quarter P&L. Dividend G34/K34/O34 = prior-FY PAT (9_PL_Model AE47/AF47/AG47) x 58.57%, paid Q2 of FY28/29/30; Q3-Q4FY27 dividend 0 (the Rs 12.75 FY26 dividend is netted inside the Sep-26 start balance B17). Engine must compute quarter by quarter in order. 12_Txn_Charges and 10_IPO_CA read 9_PL_Model row 62 (BO accounts), which itself comes from 11_Online_Data row 25 (industry accounts x 9a B10). 9a rows 19-24 (nowcast) feed 12!B10 -> 12!D19 -> 9_PL_Model N24.

AIC chain depth: rows 10-23 are NOT self-contained. Row 13 (projected) needs 9a a, b; row 17 needs the FY avg row 15, share (9a B10 <- 7 <- 6_Method2 G20 <- 5_CDSL_Share C66 <- monthly CDSL/NSDL accounts), k (9a B11 <- 6_Method2 F21 <- billed folios 1_Inputs and avg holders 4_Market_Folios and share). The a, b regression itself is live (INTERCEPT/SLOPE/RSQ over 8a AP8:AP50 vs AQ8:AQ50, 19 qtrs with data, quarters from Mar-22 only). Depth: P&L -> 9a -> 7 -> 6 -> 5 and 4 -> 3a/3b -> 2 (hard-coded raw holders, NSDL/CDSL accounts, billed folios, AIC, Nifty closes). Hard-coded inputs live in 1_Inputs, 2, 3a, 5, 8a (Nifty closes, same-company holder columns H,I,J,K), 9a (B19-B21, B23, B31), 10 (IPO monthly counts rows 121-163, annual counts rows 96-108, demerger list rows 74-89, calibration BO/revenue E48:F51), 12 (cash trades F26:F33), 13 (call-sourced e-CAS/e-voting C46:D53, treasury B10/B11, DPS B14, capex B16).

Engine traps spotted: (a) 9a B7:B9 ranges are fixed at 8a rows 8:50, so a new actual quarter needs the range extended (a, b, R2 will move); (b) 9a B29/B30 are fixed last-4-quarter windows (J:M) and will not roll unless re-pointed; (c) 9a B22-B24 nowcast cells are typed numbers from the CDSL tracker; (d) 12_Txn_Charges D17 (Q3FY27) is back-solved from the nowcast, other quarters = same quarter last year x (1 + B9); (e) 13!B17 treasury is a formula on H1FY27 PAT and the actual Rs 12.75 DPS x 20.9 shares, so it must be recomputed when actuals change.

NOT USED cells that look like levers but are dead: 9a B25 (txn elasticity), B28 (investment income avg), row 38 (IPO growth), row 39 (online growth, still references B34 17.14%), row 40 (other income growth). Do not port these.

## 7. Back-test CSVs

`AIC_method1_backtest.csv` (BO-accounts method = dashboard "Method 2"): 123 lines incl. header; columns `section,item,value,source / formula`. Sections: input 64, monthly 22, quarter-end 22, nowcast 14. Inputs = monthly CDSL BO accounts Mar-22..Oct-26 (lakh), billed folios FY24-FY27 bills (19.5, 22.76, 33.26, 38.73), reported AIC FY24-FY27 (255, 326, 456, 514). Not quarters or years as row index: it is a long item list.
- FY25 +13.5%, FY26 -4.1%, FY27 +4.8% folio errors: present in section `monthly` as `a_last` (last k): "FY25 bill folios pred 25.84 ... err +13.5%", "FY26 31.88 ... -4.1%", "FY27 40.594 ... +4.8%". CONFIRMED.
- Folios per account 2.663 / 2.3456 / 2.4471 / 2.3348 (FY23..FY26): present as `monthly` k rows. CONFIRMED (spec rounds to 2.346 / 2.447 / 2.335).
- AIC errors in the same file: FY25 -0.4%, FY26 -6.5%, FY27 +4.4% (a_last, monthly). 4-year mean (b_mean) and trend (c_trend) variants exist: b_mean FY26/FY27 +2.3%/+6.4%, c_trend -17.1%/+9.2%. Nowcast FY28: a_last to-date 569.57 (43.782 cr), a_last flat 578.93, b_mean 592.85/602.66, c_trend 546.40/555.30.
- A second basis `quarter-end` (average of 4 quarter-ends): k 2.576 / 2.2494 / 2.3658 / 2.2894, errors +14.5% / -4.9% / +3.3%. Ambiguity: spec/UI numbers are the monthly basis; the engine must default to the monthly SEBI-style average (0.5 x Mar + 11 month-ends + 0.5 x Mar)/12.
- Reproducible from inputs: yes. All BO monthly inputs, billed folios and reported AIC are rows in the CSV; residuals come from prior-year reported AIC minus billed x 11 (derivable). The a_last / b_mean / c_trend definitions (last k, mean of k over years so far, linear trend) are only described in the item text, not formulas; mean/trend need to be defined by the engine and checked against the CSV values (FY26 b_mean k 2.5043; c_trend k 2.0282; so c_trend is NOT a simple 2k(t-1)-k(t-2) in k, check formula before coding). Treat as an open definition.

`AIC_method2_backtest.csv` (market-holders method = dashboard "Method 1"): 243 lines incl. header; columns `section,item,period,value,formula / arithmetic,source`. Sections: input 46 (quarter-end holders total and retail<=2L Mar-22..Sep-26; billed folios FY23-26; reported AIC FY24-27), derived 44 (FY averages `a_qavg` quarter-average and `b_sebi` half-weight, m, CDSL share, residual), backtest 128, nowcast 24. Variants: total vs retail, a_qavg vs b_sebi, a_last_m / b_trend_m / c_share_x_k.
- Walk-forward -0.7%, -2.5%, -3.0%: present as `total|b_sebi c_share_x_k` folio error -0.007077 (FY25 bill), -0.025243 (FY26), -0.029876 (FY27). CONFIRMED and equal to 6_Method2 C32:E32 (-0.0071, -0.0252, -0.0299).
- Trended k -1.8%, -0.5%: **NOT in this CSV and NOT in any workbook cell.** The CSV's `b_trend_m` is a trend in m, with folio errors -3.4% / +2.4% (b_sebi, FY26 / FY27) - a different thing. The only place -1.8% / -0.5% appear is the text of 9_PL_Model!A71 and the 7_FY28_Estimate sensitivity row 21. I recomputed by hand from cached 6_Method2 values: k(t-1) x (1 + last annual growth in k): FY26 bill 32.651 cr vs 33.26 = -1.83%; FY27 bill 38.55 vs 38.73 = -0.46%. So the numbers reproduce, but the engine/test must compute them (no oracle cell). Flag for the spec: the "k growth" back-test belongs in the new back-test, not 6_Method2 rows 18-33.
- 6_Method2 rows 18-33: row 18 billed folios, 19 m, 20 share, 21 k, 27-31 prediction inputs, 30 predicted folios (22.5989 / 32.4204 / 37.5729), 32 error (-0.0071 / -0.0252 / -0.0299), 33 mean abs error 0.0207. Rows 34-39 predicted AIC errors -11.3%, -5.2%, -2.1% (FY27 reported AIC = H1 x 2 = 514), MAE 6.19%. Rows 44-49: variants.
- 8_Mkt_Summary rows 5-10: B5 0.0238 (same qtr), B6 0.5728 (prior 4Q), B7 0.7071 (ex-COVID), B8 0.8239 (Mar-22 on), B9 0.5748 (seasoned), B10 0.6088 (total). Spec 0.02 / 0.57 / 0.71 / 0.82 = rows 5-8: MATCH. Up vs down: B14 0.0285 vs B15 0.0288 (2.9% vs 2.9%): MATCH.
- Reproduce from inputs: yes for the holders path (holders, billed folios and AIC are in the CSV, but the CDSL share is only in a `derived` row, FY avg from 5_CDSL_Share; the share needs the NSDL accounts that are not in the BO CSV).

## 8. Spec vs workbook inconsistencies and ambiguities

1. **FY27 AIC 514 vs 515.** Row 20 (annual bill, `1_Inputs`!F17 = (128+129) x 2) = 514; row 23 income FY27 = 515 (Q1 128 + Q2 129 + Q3 129 + Q4 129, with Q3/Q4 set to Q2). Spec anchor 515.0 is row 23; spec text "FY27 = H1 x 2" describes row 20/residual (514 - 426.03 = 87.97). 6_Method2 E37 and the AIC back-test use 514. The engine needs both; pick row 23 for the P&L, 514 for residual and back-test.
2. **Method naming reversal.** Workbook sheet 6 "Method 2" = holders = dashboard "Method 1"; `AIC_method1_backtest.csv` (BO) = dashboard "Method 2". The spec handles this; keep a mapping in code (file name -> dashboard name) so the UI does not mislabel.
3. **IT taper** "37 -> 32 -> 27 -> 22": actual cells are 36.99 / 31.99 / 26.99 / 21.99 (B42 is computed from H1 actuals). Spec's numbers are rounded; parity must use the formula, not 37.0.
4. **Employee lever** 16.25% -> 11.25 -> 6.25 -> 1.25 (spec only states the first and "-5 points a year": consistent).
5. **Capex**: spec 3.4 uses Rs 54.79 cr a year (13!B16, net increase in fixed assets) for the treasury roll-forward; spec 3.5 v2 table says capex Rs 90 cr a year "also used in the treasury roll-forward (Decision D4)". Under workbook mode the roll-forward is 54.79; under v2 it would change to 90. Confirm D4 will swap the 13!B16 input when `costs_v2` is on. Also the treasury start B17 deducts half-year capex 27.395 (54.79/2) and the FY26 dividend; v2 with 90 changes B17 only if the switch is applied to history.
6. **Account growth**: 11_Online_Data!B7 = 16.67% (formula from 5_CDSL_Share), taper B8 = 0; no 15% taper survives in any cell (E8 text mentions "earlier 1 point a year from 15%"). The 17.14% in 9a!B34 is a different number (CDSL-only YoY at Q2FY27) and is only used in dead cells. Spec "16.7%" is right; quarterly compounding is (1+g)^(1/4) from Sep-26 industry accounts (CDSL+NSDL = 2,405.9 lakh).
7. **Share used for CDSL accounts** is the FY27-to-date average 80.32% (6_Method2 G20 = AVERAGEIFS Apr-Sep), while Sep-26 spot share is 80.39%. Spec states 80.32%: consistent, but 9_PL_Model row 62 projection uses the average, so Q2FY27 actual 1,934 lakh vs projected N62 = 2,008.2 (= industry Sep x (1.1667)^0.25 x 0.8032) implies a +3.8% QoQ jump in CDSL accounts at Q3FY27 (vs Q2 +4.0%): note only.
8. **IPO H2 FY27**: engine needs IPO count H1 actual 71 (10!B18 = Q1+Q2 main-board counts 8 + 63 from the monthly rows), full year 153.54, H2 split by Q3:Q4 shares 36.74:17.42 (not Q1:Q2). The spec states the annual count and quarterly split but not the H1-actual netting.
9. **FY27 in 9_PL_Model** is H1 actual + H2 estimate for every flow row; the quarter row 15/17/20 for FY27 uses actual billed folios (38.73) not a formula.
10. **7_FY28_Estimate** gives FY28 AIC 530.78 (FY27 to-date avg holders 45.19, flat k) vs 9_PL_Model FY28 AIC 547.64 (projected full-year FY27 avg 45.51, trended k 1.1432). Not an error but a second FY28 number in the workbook; the UI should show which is which.
11. **Back-test K trend** (-1.8% / -0.5%) has no oracle cell (see section 7).
12. **Regression window**: a, b, R2 are fit over 8a rows 8:50 where L (total growth QoQ) and S (trailing return lagged one quarter) are both numeric and quarter-end >= Mar-22 (19 quarters). Spec says "R2 0.65" and a, b: match. The spec's "since Mar-22 0.82" correlation (8b E16) and 9a regression are different datasets (organic vs total growth).
13. **Employee/IT/admin levers use same-quarter-last-year** and the FY28 Q1 formula refers to actual Q1FY27 (L); P36 = L36 x (1 + C41). Parity OK.
14. **Spec 3.6 "P&L rows 23-58"** correct; row 62 BO accounts also needed (memo).
15. **No 15% account-growth taper remains**: checked 11!B8 = 0 (constant) and 9a rows 39 (dead).

## 9. Gaps and risks to resolve before coding

- No oracle for method 2 (BO) projection (spec says so); no oracle cell for trended-k back-test (-1.8% / -0.5%).
- Cost evidence "v2" has no workbook oracle (expected).
- Actual-quarter P&L inputs are rounded integers from decks (Rs cr); parity for actuals = constants. FY25/FY26 investment income split is missing (rows 28/29 FY25-FY26 blank).
- Hard-coded nowcast (9a B19-B23) and 12!F26:F33 cash trades come from outside the workbook; the existing `src/engine/cdsl.py` must reproduce 44.538 / 37 / 24.
- Ranges fixed to row 50 in 9a B7:B9 and last-4Q windows in B28:B30: define explicit "as of" rules.
- Two copies of quarter-end holders: 8a col G (via 4_Market_Folios) and 6_Method2 rows 8-12 (also 4_Market_Folios): equal.
- The file contains a few non-ASCII/prose notes in rows 66-73; the engine need not read them.

## 10. Data CSVs

- `CDSL_BO_accounts_monthly.csv`: 56 data rows (57 lines), columns `month_end,cdsl_bo_accounts_lakh,source`, 2022-03-31 to 2026-10-31 (Oct-26 = 1,962.61235; Sep-26 = 1,934.06915, matches 9_PL_Model M62 = 1,934 and 5_CDSL_Share C58). Source column present on every row: 28 cdslindia.com (Wayback captures), 26 SEBI bulletins, 2 CDSL deck.
- `CDSL_cost_evidence_FY21_FY26.csv`: 321 data rows, columns `series,fy,item,value,unit,source`. Series: other_expense_line 221, consol_revenue_line 36, consol_pl 31, standalone_pl 18, headcount_standalone_31Mar 6 (221/246/279/335/403/494, matches spec), nrc_annual_increment 3, rule 3, capex_standalone 2 (FY25 74.5598, FY26 91.3237), cdsl_bo_accounts_31Mar 1. Years FY21-FY26 plus "all". Every row's `source` carries a page/note/PDF-page reference (0 rows without a page-type ref).
