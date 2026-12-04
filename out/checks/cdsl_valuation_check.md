# CDSL valuation check (NSE closes, TTM P/E, bands)

Run: out/cdsl/run_2026-12-04/valuation.json. Closes: NSE CM bhavcopy (nsearchives.nseindia.com), raw, unadjusted: out/prices/cdsl_nse_closes.csv.

## Series

- Sessions fetched: 911, first 2023-04-03, last 2026-12-04 (symbol CDSL, series EQ)
- Daily P/E points: 894, first 2023-05-02 (first session with four reported quarters in force), last 2026-12-04
- Corporate-action day NSE shows (prev_close differs from prior close by more than 1%): **2024-08-23**. Prior session 2024-08-22 close 2898.10, NSE prev_close 2898.10, ratio 1.8477. File: BhavCopy_NSE_CM_0_0_0_20240823_F_0000.csv.zip
- Record date per CDSL filings: 24 Aug 2024 (AR FY25 p.57, p.211; data/extracted/cdsl_input_confirmations.json). NSE ex-date is the first session after the record date was set to trade ex; shares: 10.45 cr before the ex-date, 20.9 cr from it.
- Latest close: 1434.00 on 2026-12-04
- Latest TTM P/E: 59.36 = 1434.00 x 20.90 cr / 504.91 cr (TTM quarters Q3 FY 2026, Q4 FY 2026, Q1 FY 2027, Q2 FY 2027)

## Results dates (board approval date, printed in the company results filing) and PAT

| Quarter | Results date | PAT, consolidated owners (Rs cr) | Source of date |
|---|---|---|---|
| Q1 FY 2023 | 2022-07-30 | 57.78 | data/raw/cdsl/CDSL_Q1FY23_Results.pdf p.11 |
| Q2 FY 2023 | 2022-10-22 | 80.41 | data/raw/cdsl/CDSL_Q2FY23_Results.pdf p.14 |
| Q3 FY 2023 | 2023-02-01 | 74.64 | data/raw/cdsl/CDSL_Q3FY23_Results.pdf p.6 |
| Q4 FY 2023 | 2023-04-29 | 63.10 | data/raw/cdsl/CDSL_Q4FY23_Results.pdf p.6 |
| Q1 FY 2024 | 2023-08-05 | 73.57 | data/raw/cdsl/CDSL_Q1FY24_Results.pdf p.6 |
| Q2 FY 2024 | 2023-10-28 | 108.85 | data/raw/cdsl/CDSL_Q2FY24_Results.pdf p.6 |
| Q3 FY 2024 | 2024-02-03 | 107.42 | data/raw/cdsl/CDSL_Q3FY24_Results.pdf p.6 |
| Q4 FY 2024 | 2024-05-04 | 129.26 | data/raw/cdsl/CDSL_Q4FY24_Results.pdf p.6 |
| Q1 FY 2025 | 2024-08-03 | 134.20 | data/raw/cdsl/CDSL_Q1FY25_Results.pdf p.5 |
| Q2 FY 2025 | 2024-10-26 | 162.03 | data/raw/cdsl/CDSL_Q2FY25_Results.pdf p.4 |
| Q3 FY 2025 | 2025-01-25 | 130.10 | data/raw/cdsl/CDSL_Q3FY25_ResultsWeb.pdf p.4 |
| Q4 FY 2025 | 2025-05-03 | 100.31 | data/raw/cdsl/CDSL_Q4FY25_ResultsWeb.pdf p.5 |
| Q1 FY 2026 | 2025-07-26 | 102.37 | data/raw/cdsl/CDSL_Q1FY26_ResultsWeb.pdf p.4 |
| Q2 FY 2026 | 2025-11-01 | 140.22 | data/raw/cdsl/CDSL_Q2FY26_ResultsWeb.pdf p.4 |
| Q3 FY 2026 | 2026-01-31 | 133.33 | data/raw/cdsl/CDSL_Q3FY26_ResultsWeb.pdf p.4 |
| Q4 FY 2026 | 2026-05-02 | 80.22 | data/raw/cdsl/CDSL_Q4FY26_ResultsWeb.pdf p.5 |
| Q1 FY 2027 | 2026-08-01 | 117.51 | data/raw/cdsl/CDSL_Q1FY27_ResultsWeb.pdf p.4 |
| Q2 FY 2027 | 2026-10-31 | 173.85 | data/raw/cdsl/CDSL_Q2FY27_ResultsWeb.pdf p.3 |

All dates are sourced; none is [SOURCE NEEDED]. Pages of image PDFs were read by local OCR of the rendered page and the date string matches the printed note. All dates except Q3 FY23 are Saturdays.

## Bands (STDEV.S of daily P/E; windows end at the latest close)

| Window | n | from | to | mean | -2SD | -1SD | +1SD | +2SD |
|---|---|---|---|---|---|---|---|---|
| 3Y | 746 | 2023-12-04 | 2026-12-04 | 59.47 | 45.61 | 52.54 | 66.40 | 73.33 |
| 2Y | 497 | 2024-12-04 | 2026-12-04 | 60.01 | 44.50 | 52.26 | 67.77 | 75.53 |
| 1Y | 248 | 2025-12-04 | 2026-12-04 | 58.93 | 51.13 | 55.03 | 62.83 | 66.73 |
| 6M | 127 | 2026-06-04 | 2026-12-04 | 59.21 | 53.28 | 56.25 | 62.18 | 65.14 |
| since_2025-04-01 | 416 | 2025-04-01 | 2026-12-04 | 60.77 | 48.44 | 54.61 | 66.93 | 73.09 |

## Forward P/E (model r50 EPS, this run)

- FY27E EPS 26.81 -> 53.48x; FY28E EPS 29.29 -> 48.96x at close 1434.00 (2026-12-04)
- Implied FY28E price at the 3Y band: -2SD 1336, -1SD 1539, mean 1742, +1SD 1945, +2SD 2148
- No historical forward-P/E bands: no non-sell-side record of past forward EPS.

## Three spot checks by hand (from the csv and the extracted PAT; not through the engine)

- 2024-08-22: close 2898.10 x 10.45 cr = Rs 30285.14 cr market cap; TTM PAT = 108.85 + 107.42 + 129.26 + 134.20 = 479.73 cr; P/E = 30285.14 / 479.73 = **63.13** (engine 63.13)
- 2024-08-23: close 1568.50 x 20.90 cr = Rs 32781.65 cr market cap; TTM PAT = 108.85 + 107.42 + 129.26 + 134.20 = 479.73 cr; P/E = 32781.65 / 479.73 = **68.33** (engine 68.33)
- 2026-12-04: close 1434.00 x 20.90 cr = Rs 29970.60 cr market cap; TTM PAT = 133.33 + 80.22 + 117.51 + 173.85 = 504.91 cr; P/E = 29970.60 / 504.91 = **59.36** (engine 59.36)
