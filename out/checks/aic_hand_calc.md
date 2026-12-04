# AIC hand calculation (independent recompute)

Sources: BO = `CDSL_BO_accounts_monthly.csv` (lakh, month-end); billed folios and reported AIC = workbook `1_Inputs` C6:C9, B21:B24 via fixture `cdsl_model_wb_20261204.json`; holders from `6_Method2`, `4_Market_Folios`. Units: accounts in lakh, folios in crore, so k = folios(cr) x 100 / accounts(lakh). Dashboard 'method 2' = BO method = CSV `AIC_method1_backtest.csv`; dashboard 'method 1' = holders = `AIC_method2_backtest.csv`.

## 0. BO CSV vs back-test CSV input rows
BO CSV months: 56; back-test input months: 56; months that differ or are missing on one side: none

## 1. BO-accounts method
### 1a. SEBI-style FY average (lakh)
- FY23: opening 2022-03-31=630.0, closing 2023-03-31=830.0; Apr-Feb sum of 11 = 8057.00000. (315.000 + 8057.00000 + 415.00000) / 12 = 732.2500
- FY24: opening 2023-03-31=830.0, closing 2024-03-31=1156.0; Apr-Feb sum of 11 = 10650.94048. (415.000 + 10650.94048 + 578.00000) / 12 = 970.3284
- FY25: opening 2024-03-31=1156.0, closing 2025-03-31=1529.84202; Apr-Feb sum of 11 = 14966.73159. (578.000 + 14966.73159 + 764.92101) / 12 = 1359.1377
- FY26: opening 2025-03-31=1529.84202, closing 2026-03-31=1801.23835; Apr-Feb sum of 11 = 18240.39292. (764.921 + 18240.39292 + 900.61918) / 12 = 1658.8278

### 1b. Folios per account k = billed folios of next FY (cr) x 100 / avg accounts (lakh)
- k FY23 = FY24 bill 19.5 cr (1_Inputs C6) x 100 / 732.2500 = 2.6630  (expected 2.663: MATCH)
- k FY24 = FY25 bill 22.76 cr (1_Inputs C7) x 100 / 970.3284 = 2.3456  (expected 2.346: MATCH)
- k FY25 = FY26 bill 33.26 cr (1_Inputs C8) x 100 / 1359.1377 = 2.4471  (expected 2.447: MATCH)
- k FY26 = FY27 bill 38.73 cr (1_Inputs C9) x 100 / 1658.8278 = 2.3348  (expected 2.335: MATCH)

### 1c. Walk-forward 'last' rule: bill t predicted = avg(FY t-1) x k(FY t-2) / 100
Residual = reported - billed x 11 (1_Inputs B21:C24): FY24 255.0-19.5x11=40.5000; FY25 326.0-22.76x11=75.6400; FY26 456.0-33.26x11=90.1400; FY27 514.0-38.73x11=87.9700 (FY27 reported = H1 x 2 = (128+129) x 2 = 514)
- FY25 bill: avg FY24 970.3284 x k FY23 2.6630 / 100 = 25.8401 cr vs actual 22.76 -> error +13.53%. CSV pred 25.84 (match)
  AIC: 25.8401 x 11 + residual FY24 40.50 = 324.74 vs reported 326.0 -> -0.39%. CSV 324.74 (match)
- FY26 bill: avg FY25 1359.1377 x k FY24 2.3456 / 100 = 31.8799 cr vs actual 33.26 -> error -4.15%. CSV pred 31.88 (match)
  AIC: 31.8799 x 11 + residual FY25 75.64 = 426.32 vs reported 456.0 -> -6.51%. CSV 426.32 (match)
- FY27 bill: avg FY26 1658.8278 x k FY25 2.4471 / 100 = 40.5938 cr vs actual 38.73 -> error +4.81%. CSV pred 40.594 (match)
  AIC: 40.5938 x 11 + residual FY26 90.14 = 536.67 vs reported 514.0 -> +4.41%. CSV 536.67 (match)

## 2. Holders method (6_Method2: row 13 avg holders, row 20 CDSL share, row 21 k, row 18 billed)
- FY25 bill: 29.169192 x 0.743977 x k(FY23) 1.041368 = 22.5989 cr vs actual 22.76 -> -0.71%. CSV 22.5989, err -0.71% (match)
- FY26 bill: 39.413682 x 0.784301 x k(FY24) 1.048790 = 32.4204 cr vs actual 33.26 -> -2.52%. CSV 32.4204, err -2.52% (match)
- FY27 bill: 43.723095 x 0.798677 x k(FY25) 1.075950 = 37.5729 cr vs actual 38.73 -> -2.99%. CSV 37.5729, err -2.99% (match)

## 3. Trended k: pred = avg x share x k_prev x (k_prev/k_prevprev)
- FY26 bill: k_trend = 1.04879 x (1.04879/1.04137) = 1.05627; pred = 39.41368 x 0.78430 x 1.05627 = 32.6515 vs 33.26 -> -1.83%
- FY27 bill: k_trend = 1.07595 x (1.07595/1.04879) = 1.10381; pred = 43.72310 x 0.79868 x 1.10381 = 38.5459 vs 38.73 -> -0.48%

## 4. Market-holders FY average (4_Market_Folios col G rows 5-21)
- FY23: (0.5x24.2871995 + 25.8550029 + 26.419831 + 26.6770226 + 0.5x27.0559858)/4 = 26.155862 vs 6_Method2 row 13 26.155862 (MATCH)
- FY24: (0.5x27.0559858 + 26.9388813 + 28.7844006 + 30.4040036 + 0.5x34.0429823)/4 = 29.169192 vs 6_Method2 row 13 29.169192 (MATCH)
- FY25: (0.5x34.0429823 + 36.4186909 + 40.1856848 + 42.3374027 + 0.5x43.3829133)/4 = 39.413682 vs 6_Method2 row 13 39.413682 (MATCH)
- FY26: (0.5x43.3829133 + 43.3409933 + 43.6421631 + 44.1963269 + 0.5x44.0428827)/4 = 43.723095 vs 6_Method2 row 13 43.723095 (MATCH)
