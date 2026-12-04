# CDSL holders cross-check (Task 2)

Database: `shareholder_db_master.xlsx`, sheet "Total History" (row 1 = headers: Company, ISIN, then 44 quarter columns Dec-2015 to Sep-2026; one row per company, 5,574 companies, rows 2-5575). DB total for a quarter = sum of that column (blank cells skipped). Workbook total = `2_Company_Holders` row 5 (`=SUM(x7:x5575)`) from the fixture.

| Quarter | DB column | DB total | Workbook total (2_Company_Holders row 5) | Diff (wb - DB) | Companies with value (DB) |
|---|---|---|---|---|---|
| Q3 FY22 (Dec-2021) | AA | 221,119,455 | 221,119,455 | 0 | 3,839 |
| Q4 FY22 (Mar-2022) | AB | 248,331,429 | 248,331,429 | 0 | 4,108 |
| Q1 FY23 (Jun-2022) | AC | 258,406,521 | 258,406,521 | 0 | 3,897 |
| Q2 FY23 (Sep-2022) | AD | 264,635,763 | 264,635,763 | 0 | 4,193 |
| Q3 FY23 (Dec-2022) | AE | 266,680,982 | 266,680,982 | 0 | 3,973 |
| Q4 FY23 (Mar-2023) | AF | 270,559,858 | 270,559,858 | 0 | 4,298 |
| Q1 FY24 (Jun-2023) | AG | 269,271,308 | 269,271,308 | 0 | 4,003 |
| Q2 FY24 (Sep-2023) | AH | 287,837,981 | 287,837,981 | 0 | 4,421 |
| Q3 FY24 (Dec-2023) | AI | 304,315,390 | 304,315,390 | 0 | 4,109 |
| Q4 FY24 (Mar-2024) | AJ | 355,685,472 | 355,685,472 | 0 | 4,590 |
| Q1 FY25 (Jun-2024) | AK | 363,815,831 | 363,815,831 | 0 | 4,166 |
| Q2 FY25 (Sep-2024) | AL | 401,813,075 | 401,813,075 | 0 | 4,809 |
| Q3 FY25 (Dec-2024) | AM | 424,290,327 | 424,290,327 | 0 | 4,315 |
| Q4 FY25 (Mar-2025) | AN | 433,691,333 | 433,691,333 | 0 | 4,939 |
| Q1 FY26 (Jun-2025) | AO | 432,579,959 | 432,579,959 | 0 | 4,335 |
| Q2 FY26 (Sep-2025) | AP | 436,086,554 | 436,086,554 | 0 | 5,097 |
| Q3 FY26 (Dec-2025) | AQ | 440,712,607 | 440,712,607 | 0 | 4,493 |
| Q4 FY26 (Mar-2026) | AR | 441,428,606 | 441,428,606 | 0 | 5,312 |
| Q1 FY27 (Jun-2026) | AS | 555,530,409 | 555,530,409 | 0 | 4,637 |
| Q2 FY27 (Sep-2026) | AT | 455,452,135 | 455,452,135 | 0 | 5,477 |

Result: all 20 quarters (Q3 FY22 to Q2 FY27) agree exactly, difference 0. The workbook lists 5,569 companies vs 5,574 in the DB; the 5 omitted have no value in the window (consistent with the sheet note).

Latest DB quarter is Sep-2026 (= Q2 FY27, workbook column V). The DB has no Dec-2026 column, so the workbook is not behind the DB (not expected yet on 4 Dec 2026; Dec-quarter filings fall due in Jan 2027). The DB also holds Dec-2015 to Sep-2021, which the workbook does not use.

Other sheet: DB "Market Trend" totals are not the same series as the raw column sums (e.g. Jun-2026 555,519,457 over 4,633 companies vs 555,530,409 over 4,637; Sep-2026 455,444,969 vs 455,452,135) because it counts only companies with a clean retail/total pair. It was not used for the cross-check.

## 4_Market_Folios check: G = (C - D + E) / 1e7

Fixture formulas: F = C-D+E, G = F/10^7. Sheet starts at Q4 FY22 (row 5), so Q3 FY22 has no row there (19 quarters).

| Quarter | C raw | D spikes removed | E gaps filled | (C-D+E)/1e7 | G (fixture) | abs diff |
|---|---|---|---|---|---|---|
| Q4 FY22 | 248,331,429 | 5,512,029 | 52,595 | 24.2871995 | 24.2871995 | 0.0e+00 |
| Q1 FY23 | 258,406,521 | 0 | 143,508 | 25.8550029 | 25.8550029 | 0.0e+00 |
| Q2 FY23 | 264,635,763 | 453,650 | 16,197 | 26.4198310 | 26.4198310 | 0.0e+00 |
| Q3 FY23 | 266,680,982 | 0 | 89,244 | 26.6770226 | 26.6770226 | 0.0e+00 |
| Q4 FY23 | 270,559,858 | 0 | 0 | 27.0559858 | 27.0559858 | 0.0e+00 |
| Q1 FY24 | 269,271,308 | 0 | 117,505 | 26.9388813 | 26.9388813 | 0.0e+00 |
| Q2 FY24 | 287,837,981 | 0 | 6,025 | 28.7844006 | 28.7844006 | 0.0e+00 |
| Q3 FY24 | 304,315,390 | 500,628 | 225,274 | 30.4040036 | 30.4040036 | 0.0e+00 |
| Q4 FY24 | 355,685,472 | 15,347,724 | 92,075 | 34.0429823 | 34.0429823 | 0.0e+00 |
| Q1 FY25 | 363,815,831 | 0 | 371,078 | 36.4186909 | 36.4186909 | 0.0e+00 |
| Q2 FY25 | 401,813,075 | 0 | 43,773 | 40.1856848 | 40.1856848 | 0.0e+00 |
| Q3 FY25 | 424,290,327 | 1,605,045 | 688,745 | 42.3374027 | 42.3374027 | 0.0e+00 |
| Q4 FY25 | 433,691,333 | 0 | 137,800 | 43.3829133 | 43.3829133 | 0.0e+00 |
| Q1 FY26 | 432,579,959 | 0 | 829,974 | 43.3409933 | 43.3409933 | 0.0e+00 |
| Q2 FY26 | 436,086,554 | 0 | 335,077 | 43.6421631 | 43.6421631 | 0.0e+00 |
| Q3 FY26 | 440,712,607 | 0 | 1,250,662 | 44.1963269 | 44.1963269 | 0.0e+00 |
| Q4 FY26 | 441,428,606 | 1,022,142 | 22,363 | 44.0428827 | 44.0428827 | 0.0e+00 |
| Q1 FY27 | 555,530,409 | 100,522,853 | 878,827 | 45.5886383 | 45.5886383 | 0.0e+00 |
| Q2 FY27 | 455,452,135 | 0 | 0 | 45.5452135 | 45.5452135 | 0.0e+00 |

Result: G equals (C-D+E)/1e7 in all 19 rows (max abs diff 0.0e+00); F also equals C-D+E exactly, and C links to the 2_Company_Holders row 5 totals.

## Observation

Q1 FY27 (Jun-2026) raw total is 555.5 million versus 441.4 million (Mar-2026) and 455.5 million (Sep-2026). Cause: Blue Cloud Softech Solutions Limited reports 100,095,123 holders in Jun-2026 (61,546 in Mar-2026, 83,186 in Sep-2026). Workbook sheet 3a_Spikes removes 100,095,123 for it in Q1 FY27 (plus 427,730 for Symbiotec Pharmalab), so the cleaned Q1 FY27 figure is 455.9 million. Spike removal is working as designed; the DB itself still carries the bad value.
