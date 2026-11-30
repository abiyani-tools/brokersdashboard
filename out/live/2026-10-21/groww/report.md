# Live run (dry run) · GROWW — as of 2026-10-21

Switches: g-abcdefgijk · E5: pass (0 blocking, 1 warnings, 5 info) · E1 coverage: pass · Summary rows: 1302

Nothing was written to the database.

## Headline (Rs crore per trading day; MTF gross)

| Period | Panel | ADR | vs previous | YoY |
|---|---|---:|---:|---:|
| FY 2027 | Broking | 17.7094 | — | — |
| FY 2027 | Cash | 4.1767 | — | +25.4% |
| FY 2027 | Commodities | 1.3654 | — | — |
| FY 2027 | Consolidated | 19.9676 | — | — |
| FY 2027 | F&O | 12.1673 | — | +12.5% |
| FY 2027 | MTF | 2.2582 | — | +118.4% |
| FY 2027 October | Broking | 20.8827 | +25.5% | +29.8% |
| FY 2027 October | Cash | 4.5385 | +4.2% | +29.0% |
| FY 2027 October | Commodities | 1.8010 | +16.6% | +153.2% |
| FY 2027 October | Consolidated | 23.3551 | +22.0% | +36.5% |
| FY 2027 October | F&O | 14.5432 | +35.4% | +22.7% |
| FY 2027 October | MTF | 2.4724 | -1.5% | +142.7% |
| Q2 FY 2027 | Broking | 16.1343 | -13.9% | — |
| Q2 FY 2027 | Cash | 4.1239 | -0.8% | +38.5% |
| Q2 FY 2027 | Commodities | 1.4472 | +22.1% | — |
| Q2 FY 2027 | Consolidated | 18.5281 | -10.9% | — |
| Q2 FY 2027 | F&O | 10.5633 | -21.1% | +10.9% |
| Q2 FY 2027 | MTF | 2.3938 | +15.9% | +204.4% |

Calibration (contracts per order, trades per order, commodity market orders and take rates) is borrowed from the Angel One live run of the same snapshot, as of 2026-10-21. 41 Groww inputs come from 43 reviewed facts; the rest are the workbook's. Optional IR switches ik are on (archived Groww IR page, snapshot 2026-10-31).

## E5 integrity report

```
E5: 0 blocking, 1 warning, 5 info
INFO    jump     mcx:contracts 2025-01-01: 406,749 outside 0.2×2,205,346 .. 5.0×7,748,851 — known: 406,749 contracts against a trailing 20-day minimum of 2,205,346: New Year's Day, MCX traded the morning session only (evening session from 5 pm closed; Zerodha bulletin 31 Dec 2024). Genuine thin day, not a data error; not marked special in sb_calendar, so it stays in the commodity averages
WARNING missing  mtf_industry:book_cr 2026-04-08: no value on a trading day
INFO    status   bse_fo:contracts [excel_seed] 2026-09-29..2026-10-21 (15 days): status imputed
INFO    frozen   bse_fo:contracts [excel_seed] 2026-09-28..2026-10-21 (16 days): 18,962,859 repeated 16 days
INFO    jump     mcx:contracts [excel_seed] 2025-01-01: 406,749 outside 0.2×2,205,346 .. 5.0×7,748,851
INFO    missing  mtf_industry:book_cr [excel_seed] 2026-04-08: no value on a trading day
```
