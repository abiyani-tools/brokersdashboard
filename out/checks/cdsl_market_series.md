# CDSL market series: workbook vs official publishers

Generated 2026-12-04. Workbook values from tests/fixtures/cdsl_model_wb_20261204.json. Official sources: sebi.gov.in (Monthly Bulletin annexures, issue-by-issue), cdslindia.com (cdslupdate.js), niftyindices.com. nsdl.co.in unreachable (expired TLS certificate). Raw files and sha256 are in the JSON `documents` list; downloads are under data/raw/cdsl/ (git-ignored).

Verdict rule: MATCH = within rounding of the workbook cell (whole lakh when the cell is an integer, else 0.01). "DIFFER (blank)" = workbook cell empty, official value found.

## Counts

| series | MATCH | DIFFER | NOT FOUND | n/a |
|---|---|---|---|---|
| cdsl_bo_lakh | 56 | 0 | 0 | 0 |
| nsdl_accounts_lakh | 48 | 6 | 0 | 2 |
| nifty500_close | 45 | 0 | 0 | 0 |
| ipo_mainboard_count | 43 | 0 | 0 | 0 |
| ipo_mainboard_raised_cr | 43 | 0 | 0 | 0 |
| ipo_sme_count | 43 | 0 | 0 | 0 |
| ipo_sme_raised_cr | 43 | 0 | 0 | 0 |
| ipo_annual_count | 4 | 0 | 10 | 0 |
| ipo_annual_mainboard_raised_cr | 4 | 0 | 0 | 0 |
| ipo_annual_sme_count | 4 | 0 | 0 | 0 |

## 1-2. CDSL and NSDL accounts (lakh), Mar-22 to Oct-26

Official = SEBI Monthly Bulletin depository table (Table 56/59/60/61/63 depending on issue; columns latest / previous month / year-ago). Where SEBI shows several observations the highest-precision one is used; stale/copied columns were rejected (see JSON `sebi_stale_columns_rejected`).

| month | CDSL wb | CDSL official | CDSL | NSDL wb | NSDL official | NSDL |
|---|---|---|---|---|---|---|
| 2022-03 | 630 | 629.97046 | MATCH |  | 266.83925 | n/a |
| 2022-04 | 650 | 650.35578 | MATCH | 271 | 270.78156 | MATCH |
| 2022-05 | 672 | 671.55919 | MATCH | 271 | 276.10017 | DIFFER |
| 2022-06 | 685 | 685.3217 | MATCH | 280 | 280.02108 | MATCH |
| 2022-07 | 699 | 699.03639 | MATCH | 284 | 284.31848 | MATCH |
| 2022-08 | 717 | 716.50886 | MATCH | 289 | 288.59976 | MATCH |
| 2022-09 | 734 | 733.54239 | MATCH |  | 292.55378 | DIFFER (blank) |
| 2022-10 | 748 | 748.1085 | MATCH | 296 | 295.58112 | MATCH |
| 2022-11 | 762 | 761.94036 | MATCH | 299 | 299.28371 | MATCH |
| 2022-12 | 779 | 778.94769 | MATCH | 304 | 303.7513 | MATCH |
| 2023-01 | 797 | 796.78589 | MATCH | 308 | 307.83425 | MATCH |
| 2023-02 | 814 | 813.73441 | MATCH | 312 | 311.68149 | MATCH |
| 2023-03 | 830 | 830.01541 | MATCH | 315 | 314.63053 | MATCH |
| 2023-04 | 844 | 843.65181 | MATCH | 315 | 316.85643 | DIFFER |
| 2023-05 | 862 | 862.2513 | MATCH | 320 | 319.90873 | MATCH |
| 2023-06 | 882 | 881.71228 | MATCH | 323 | 323.42936 | MATCH |
| 2023-07 | 907 | 907.31547 | MATCH | 328 | 327.63591 | MATCH |
| 2023-08 | 936 | 935.73724 | MATCH | 331 | 331.20785 | MATCH |
| 2023-09 | 962.00036 | 962.00036 | MATCH | 335 | 334.72533 | MATCH |
| 2023-10 | 985 | 985.41568 | MATCH | 338 | 338.04521 | MATCH |
| 2023-11 | 1,009.7287 | 1,009.7287 | MATCH | 342 | 341.53959 | MATCH |
| 2023-12 | 1,047.21142 | 1,047.21142 | MATCH | 346 | 345.83613 | MATCH |
| 2024-01 | 1088 | 1,088.44054 | MATCH | 351 | 350.60904 | MATCH |
| 2024-02 | 1128 | 1,127.82754 | MATCH | 355 | 354.68889 | MATCH |
| 2024-03 | 1156 | 1,156.05419 | MATCH | 358 | 357.70759 | MATCH |
| 2024-04 | 1184 | 1,183.91409 | MATCH | 361 | 360.57704 | MATCH |
| 2024-05 | 1,216.28451 | 1,216.28451 | MATCH |  | 364.21902 | DIFFER (blank) |
| 2024-06 | 1,254.94403 | 1,254.94403 | MATCH | 368 | 367.93916 | MATCH |
| 2024-07 | 1,296.33061 | 1,296.33061 | MATCH | 372 | 372.03971 | MATCH |
| 2024-08 | 1,334.35655 | 1,334.35655 | MATCH | 372 | 376.29366 | DIFFER |
| 2024-09 | 1,373.37476 | 1,373.37476 | MATCH | 381 | 380.89585 | MATCH |
| 2024-10 | 1404 | 1,404.31102 | MATCH | 384 | 384.47 | MATCH |
| 2024-11 | 1,432.52892 | 1,432.52892 | MATCH | 388 | 387.93 | MATCH |
| 2024-12 | 1,465.35315 | 1,465.35315 | MATCH | 387.68 | 387.68 | MATCH |
| 2025-01 | 1,493.19127 | 1,493.19127 | MATCH | 388.17 | 388.17 | MATCH |
| 2025-02 | 1,512.36779 | 1,512.36779 | MATCH | 391.61 | 391.61 | MATCH |
| 2025-03 | 1,529.84202 | 1,529.84202 | MATCH | 394.52403 | 394.52403 | MATCH |
| 2025-04 | 1,546.98198 | 1,546.98198 | MATCH | 397.52538 | 397.52538 | MATCH |
| 2025-05 | 1,565.4572 | 1,565.4572 | MATCH | 400 | 400 | MATCH |
| 2025-06 | 1,586.47958 | 1,586.47958 | MATCH | 404.9349 | 404.9349 | MATCH |
| 2025-07 | 1,611.14428 | 1,611.14428 | MATCH | 410.02186 | 410.02186 | MATCH |
| 2025-08 | 1,631.73936 | 1,631.73936 | MATCH | 414.26038 | 414.26038 | MATCH |
| 2025-09 | 1,651.74182 | 1,651.74182 | MATCH | 418.85444 | 418.85444 | MATCH |
| 2025-10 | 1,677.3772 | 1,677.3772 | MATCH |  | 423.17767 | DIFFER (blank) |
| 2025-11 | 1,700.15863 | 1,700.15863 | MATCH | 427.40193 | 427.40193 | MATCH |
| 2025-12 | 1,727.46099 | 1,727.46099 | MATCH | 431.85189 | 431.85189 | MATCH |
| 2026-01 | 1,759.0227 | 1,759.0227 | MATCH | 436.4704 | 436.4704 | MATCH |
| 2026-02 | 1,782.82918 | 1,782.82918 | MATCH | 440.79849 | 440.79849 | MATCH |
| 2026-03 | 1,801.23835 | 1,801.23835 | MATCH | 443.89501 | 443.89501 | MATCH |
| 2026-04 | 1,820.51087 | 1,820.51087 | MATCH | 447.48194 | 447.48194 | MATCH |
| 2026-05 | 1,838.26328 | 1,838.26328 | MATCH | 451.4707 | 451.4707 | MATCH |
| 2026-06 | 1,859.20991 | 1,859.20991 | MATCH | 456.25427 | 456.25427 | MATCH |
| 2026-07 | 1,882.58094 | 1,882.58094 | MATCH | 461.73386 | 461.73386 | MATCH |
| 2026-08 | 1,909.97499 | 1,909.97499 | MATCH | 467.00882 | 467.00882 | MATCH |
| 2026-09 | 1,934.06915 | 1,934.07 | MATCH | 471.83877 | 471.83877 | MATCH |
| 2026-10 | 1,962.61235 | 1,962.61 | MATCH |  | 477 | n/a |

Notes: Mar-22 CDSL official 629.97046 (SEBI Apr-2023 bulletin, year-ago column) vs CSV 630.0 (CDSL investor deck): MATCH at whole lakh. Oct-26 CDSL official 1962.61 (SEBI Nov-2026 bulletin Table 63) vs CSV 1962.61235: MATCH at 2 dp; 5-dp value rests on the Wayback capture of cdslupdate.js recorded in the CSV, not re-fetched. Live cdslindia.com (fetched 2026-12-04) shows Nov-26 = 19,84,25,004 = 1984.25004 lakh (in the JSON). NSDL Mar-22 (266.83925) and Oct-26 (477) are outside workbook rows 5..58. The CSV equals the workbook CDSL column in all 54 overlapping months.

NSDL DIFFERs (workbook vs official):

- 2022-05 (5_CDSL_Share!D6): workbook 271, official 276.10017
- 2022-09 (5_CDSL_Share!D10): workbook blank, official 292.55378
- 2023-04 (5_CDSL_Share!D17): workbook 315, official 316.85643
- 2024-05 (5_CDSL_Share!D30): workbook blank, official 364.21902
- 2024-08 (5_CDSL_Share!D33): workbook 372, official 376.29366
- 2025-10 (5_CDSL_Share!D47): workbook blank, official 423.17767

Reasons for the three non-blank DIFFERs: May-22 (276.10017, SEBI Jul-2022 bulletin previous column; the workbook took 271, which is the Apr-22 value repeated in the Jun-2022/Jun-2023 bulletins). Apr-23 (316.85643, SEBI May-2023 latest and May-2024 year-ago; workbook 315 comes from the Jun-2023 bulletin previous column, which repeats Mar-23). Aug-24 (376.29366, SEBI Sep-2024 latest; workbook 372 repeats the Jul-24 figure from later bulletins). The series Jun-24 368, Jul-24 372.04, Aug-24 376.29, Sep-24 380.9 is smooth only with the 376.29 reading.

## 2b. Effect of filling the three missing NSDL months on CDSL share FY averages

Fills (NSDL lakh, from SEBI): Sep-22 292.55378 (Oct-2022 bulletin latest; Oct-2023 year-ago), May-24 364.21902 (Jun-2025 bulletin year-ago; Jul-2024 previous; Jun-2024 bulletin shows 364 whole lakh), Oct-25 423.17767 (Nov-2025 bulletin latest; Nov-2026 shows 423). CDSL for those months is the workbook value (734, 1216.28451, 1677.3772). Simple average of CDSL/(CDSL+NSDL) over months with both.

| FY | workbook avg (months) | after fill (months) | change | after fill, NSDL whole lakh | fill + 3 NSDL corrections |
|---|---|---|---|---|---|
| FY23 | 0.715915 (11) | 0.715840 (12) | -0.000075 (-0.8 bp) | 0.715814 | 0.715520 |
| FY24 | 0.743977 (12) | 0.743977 (12) | +0.000000 (+0.0 bp) | 0.743977 | 0.743880 |
| FY25 | 0.784301 (11) | 0.783072 (12) | -0.001229 (-12.3 bp) | 0.783081 | 0.782909 |
| FY26 | 0.798677 (11) | 0.798666 (12) | -0.000011 (-0.1 bp) | 0.798672 | 0.798666 |
| FY27 | 0.803155 (6) | 0.803155 (6) | +0.000000 (+0.0 bp) | 0.803155 | 0.803155 |

FY23 gains Sep-22, FY25 gains May-24, FY26 gains Oct-25; FY24 and FY27 are unchanged. Last column also replaces the workbook May-22, Apr-23, Aug-24 NSDL values with the official ones. No engine file was changed.

## 3. Nifty 500 quarter-end closes (8a_Mkt_Data!E6:E50)

Official = niftyindices.com historical index data (NIFTY 500 CLOSE), last trading day on/before quarter-end; workbook "NSE file date used" column also compared. All 45 match to 0.01 and all 45 dates agree.

| quarter-end | wb cell | wb close | official close | official date | verdict |
|---|---|---|---|---|---|
| 2015-09-30 | 8a_Mkt_Data!E6 | 6,646.1 | 6,646.1 | 30-Sep-2015 | MATCH |
| 2015-12-31 | 8a_Mkt_Data!E7 | 6,724.75 | 6,724.75 | 31-Dec-2015 | MATCH |
| 2016-03-31 | 8a_Mkt_Data!E8 | 6,452.15 | 6,452.15 | 31-Mar-2016 | MATCH |
| 2016-06-30 | 8a_Mkt_Data!E9 | 6,980.8 | 6,980.8 | 30-Jun-2016 | MATCH |
| 2016-09-30 | 8a_Mkt_Data!E10 | 7,394.85 | 7,394.85 | 30-Sep-2016 | MATCH |
| 2016-12-31 | 8a_Mkt_Data!E11 | 6,982.8 | 6,982.8 | 30-Dec-2016 | MATCH |
| 2017-03-31 | 8a_Mkt_Data!E12 | 7,995.05 | 7,995.05 | 31-Mar-2017 | MATCH |
| 2017-06-30 | 8a_Mkt_Data!E13 | 8,331.6 | 8,331.6 | 30-Jun-2017 | MATCH |
| 2017-09-30 | 8a_Mkt_Data!E14 | 8600 | 8,600 | 29-Sep-2017 | MATCH |
| 2017-12-31 | 8a_Mkt_Data!E15 | 9,490.65 | 9,490.65 | 29-Dec-2017 | MATCH |
| 2018-03-31 | 8a_Mkt_Data!E16 | 8,912.1 | 8,912.1 | 28-Mar-2018 | MATCH |
| 2018-06-30 | 8a_Mkt_Data!E17 | 9,162.45 | 9,162.45 | 29-Jun-2018 | MATCH |
| 2018-09-30 | 8a_Mkt_Data!E18 | 9116 | 9,116 | 28-Sep-2018 | MATCH |
| 2018-12-31 | 8a_Mkt_Data!E19 | 9170 | 9,170 | 31-Dec-2018 | MATCH |
| 2019-03-31 | 8a_Mkt_Data!E20 | 9,663.7 | 9,663.7 | 29-Mar-2019 | MATCH |
| 2019-06-30 | 8a_Mkt_Data!E21 | 9,657.95 | 9,657.95 | 28-Jun-2019 | MATCH |
| 2019-09-30 | 8a_Mkt_Data!E22 | 9,340.9 | 9,340.9 | 30-Sep-2019 | MATCH |
| 2019-12-31 | 8a_Mkt_Data!E23 | 9,872.55 | 9,872.55 | 31-Dec-2019 | MATCH |
| 2020-03-31 | 8a_Mkt_Data!E24 | 6,996.75 | 6,996.75 | 31-Mar-2020 | MATCH |
| 2020-06-30 | 8a_Mkt_Data!E25 | 8,474.8 | 8,474.8 | 30-Jun-2020 | MATCH |
| 2020-09-30 | 8a_Mkt_Data!E26 | 9,341.75 | 9,341.75 | 30-Sep-2020 | MATCH |
| 2020-12-31 | 8a_Mkt_Data!E27 | 11,518.3 | 11,518.3 | 31-Dec-2020 | MATCH |
| 2021-03-31 | 8a_Mkt_Data!E28 | 12,313.7 | 12,313.7 | 31-Mar-2021 | MATCH |
| 2021-06-30 | 8a_Mkt_Data!E29 | 13,473.55 | 13,473.55 | 30-Jun-2021 | MATCH |
| 2021-09-30 | 8a_Mkt_Data!E30 | 15,052.65 | 15,052.65 | 30-Sep-2021 | MATCH |
| 2021-12-31 | 8a_Mkt_Data!E31 | 14,996.2 | 14,996.2 | 31-Dec-2021 | MATCH |
| 2022-03-31 | 8a_Mkt_Data!E32 | 14,894.5 | 14,894.5 | 31-Mar-2022 | MATCH |
| 2022-06-30 | 8a_Mkt_Data!E33 | 13,387.55 | 13,387.55 | 30-Jun-2022 | MATCH |
| 2022-09-30 | 8a_Mkt_Data!E34 | 14,829.35 | 14,829.35 | 30-Sep-2022 | MATCH |
| 2022-12-31 | 8a_Mkt_Data!E35 | 15,448.85 | 15,448.85 | 30-Dec-2022 | MATCH |
| 2023-03-31 | 8a_Mkt_Data!E36 | 14,557.85 | 14,557.85 | 31-Mar-2023 | MATCH |
| 2023-06-30 | 8a_Mkt_Data!E37 | 16430 | 16,430 | 30-Jun-2023 | MATCH |
| 2023-09-30 | 8a_Mkt_Data!E38 | 17,292.6 | 17,292.6 | 29-Sep-2023 | MATCH |
| 2023-12-31 | 8a_Mkt_Data!E39 | 19,429.15 | 19,429.15 | 29-Dec-2023 | MATCH |
| 2024-03-31 | 8a_Mkt_Data!E40 | 20,255.15 | 20,255.15 | 28-Mar-2024 | MATCH |
| 2024-06-30 | 8a_Mkt_Data!E41 | 22,559.7 | 22,559.7 | 28-Jun-2024 | MATCH |
| 2024-09-30 | 8a_Mkt_Data!E42 | 24,245.2 | 24,245.2 | 30-Sep-2024 | MATCH |
| 2024-12-31 | 8a_Mkt_Data!E43 | 22,375.4 | 22,375.4 | 31-Dec-2024 | MATCH |
| 2025-03-31 | 8a_Mkt_Data!E44 | 21,339.55 | 21,339.55 | 28-Mar-2025 | MATCH |
| 2025-06-30 | 8a_Mkt_Data!E45 | 23,617.2 | 23,617.2 | 30-Jun-2025 | MATCH |
| 2025-09-30 | 8a_Mkt_Data!E46 | 22,734.1 | 22,734.1 | 30-Sep-2025 | MATCH |
| 2025-12-31 | 8a_Mkt_Data!E47 | 23,871.55 | 23,871.55 | 31-Dec-2025 | MATCH |
| 2026-03-31 | 8a_Mkt_Data!E48 | 20,528.05 | 20,528.05 | 30-Mar-2026 | MATCH |
| 2026-06-30 | 8a_Mkt_Data!E49 | 22,995.65 | 22,995.65 | 30-Jun-2026 | MATCH |
| 2026-09-30 | 8a_Mkt_Data!E50 | 22,072.1 | 22,072.1 | 30-Sep-2026 | MATCH |

Collector note: see JSON `niftyindices_access` (POST /BackPage/getHistoricaldatatabletoString with a session cookie; JSON rows DD Mon YYYY, OPEN/HIGH/LOW/CLOSE).

## 4. SEBI IPO counts

Monthly: SEBI Monthly Bulletin consolidated primary-market table, row "A. IPOs (Main Board)" and "B. IPO (SME)", listing-date basis. Apr-23..Mar-24 from the April-2024 issue Table 5; Apr-24..Mar-25 April-2025 issue Table 5 (Financial + Non-Financial summed); Apr-25..Mar-26 April-2026 issue Table 6; Apr-26..Oct-26 November-2026 issue Table 6 (the workbook labels these "Table 5/6", consistent). All 172 monthly cells match (counts exactly, amounts to rounding).

| month | wb cell row | main count wb/official | main raised wb/official | SME count wb/official | SME raised wb/official | verdict |
|---|---|---|---|---|---|---|
| 2023-04 | A! | 2 / 2 | 931 / 930.9998 | 8 / 8 | 179 / 179.4076 | MATCH |
| 2023-05 | A! | 1 / 1 | 4326 / 4,326.355 | 7 / 7 | 157 / 157.2753 | MATCH |
| 2023-06 | A! | 1 / 1 | 607 / 606.5 | 17 / 17 | 680 / 680.0802 | MATCH |
| 2023-07 | A! | 6 / 6 | 3175 / 3,175.24 | 15 / 15 | 435 / 434.7356 | MATCH |
| 2023-08 | A! | 6 / 6 | 4646 / 4,646.34 | 15 / 15 | 478 / 477.97 | MATCH |
| 2023-09 | A! | 11 / 11 | 8758 / 8,758.23 | 20 / 20 | 527 / 526.76 | MATCH |
| 2023-10 | A! | 6 / 6 | 4478 / 4,478.3 | 24 / 24 | 680 / 680.02 | MATCH |
| 2023-11 | A! | 10 / 10 | 13016 / 13,015.6741 | 16 / 16 | 415 / 415.38 | MATCH |
| 2023-12 | A! | 12 / 12 | 8932 / 8,931.78 | 19 / 19 | 602 / 602 | MATCH |
| 2024-01 | A! | 4 / 4 | 2956 / 2,955.6803 | 18 / 18 | 463 / 463.0478 | MATCH |
| 2024-02 | A! | 9 / 9 | 6920 / 6,919.71 | 20 / 20 | 764 / 764.3982 | MATCH |
| 2024-03 | A! | 8 / 8 | 3115 / 3,115.0381 | 17 / 17 | 714 / 714.3902 | MATCH |
| 2024-04 | A! | 3 / 3 | 5,054.67 / 5,054.6736 | 23 / 23 | 672.73 / 672.7267 | MATCH |
| 2024-05 | A! | 5 / 5 | 9,606.13 / 9,606.1314 | 21 / 21 | 527.22 / 527.2234 | MATCH |
| 2024-06 | A! | 5 / 5 | 1,957.4 / 1,957.3966 | 17 / 17 | 563.36 / 563.3602 | MATCH |
| 2024-07 | A! | 5 / 5 | 4,878.18 / 4,878.1769 | 25 / 25 | 1,182.06 / 1,182.0597 | MATCH |
| 2024-08 | A! | 8 / 8 | 14,700.32 / 14,700.3171 | 25 / 25 | 769 / 768.998 | MATCH |
| 2024-09 | A! | 13 / 13 | 14,824.57 / 14,824.5738 | 34 / 34 | 1,388.21 / 1,388.2068 | MATCH |
| 2024-10 | A! | 7 / 7 | 33,758.99 / 33,758.9887 | 22 / 22 | 1224 / 1224 | MATCH |
| 2024-11 | A! | 8 / 8 | 35,728.87 / 35,728.8653 | 4 / 4 | 119.77 / 119.7712 | MATCH |
| 2024-12 | A! | 15 / 15 | 26025 / 26,024.9998 | 19 / 19 | 1,006.19 / 1,006.192 | MATCH |
| 2025-01 | A! | 6 / 6 | 2,078.21 / 2,078.2117 | 22 / 22 | 987.39 / 987.3916 | MATCH |
| 2025-02 | A! | 4 / 4 | 13,904.88 / 13,904.8753 | 17 / 17 | 840.46 / 840.4584 | MATCH |
| 2025-03 | A! | 0 / 0 | 0 / 0 | 12 / 12 | 530.55 / 530.5513 | MATCH |
| 2025-04 | A! | 0 / 0 | 0 / 0 | 8 / 8 | 254.86 / 254.86 | MATCH |
| 2025-05 | A! | 3 / 3 | 5,275.65 / 5,275.65 | 10 / 10 | 408.21 / 408.2062 | MATCH |
| 2025-06 | A! | 6 / 6 | 8,574.93 / 8,574.9347 | 18 / 18 | 950.66 / 950.6595 | MATCH |
| 2025-07 | A! | 13 / 13 | 24,561.72 / 24,561.7193 | 31 / 31 | 1,485.16 / 1,485.1645 | MATCH |
| 2025-08 | A! | 16 / 16 | 16,930.39 / 16,930.3937 | 28 / 28 | 1,330.91 / 1,330.9054 | MATCH |
| 2025-09 | A! | 17 / 17 | 9,583.86 / 9,583.8634 | 36 / 36 | 1,728.29 / 1,728.2881 | MATCH |
| 2025-10 | A! | 17 / 17 | 40,401.86 / 40,401.8565 | 35 / 35 | 1,381.27 / 1,381.27 | MATCH |
| 2025-11 | A! | 12 / 12 | 33,013.75 / 33,013.75 | 10 / 10 | 493.15 / 493.15 | MATCH |
| 2025-12 | A! | 10 / 10 | 21,858.14 / 21,858.14 | 41 / 41 | 1,694.95 / 1,694.9511 | MATCH |
| 2026-01 | A! | 3 / 3 | 4,764.67 / 4,764.6696 | 15 / 15 | 767.98 / 767.9825 | MATCH |
| 2026-02 | A! | 3 / 3 | 4,008.6 / 4,008.6 | 14 / 14 | 641.02 / 641.02 | MATCH |
| 2026-03 | A! | 9 / 9 | 8,055.67 / 8,055.67 | 11 / 11 | 451.15 / 451.15 | MATCH |
| 2026-04 | A! | 4 / 4 | 2,098.85 / 2,098.85 | 7 / 7 | 394.33 / 394.33 | MATCH |
| 2026-05 | A! | 1 / 1 | 925.92 / 925.92 | 12 / 12 | 650.71 / 650.71 | MATCH |
| 2026-06 | A! | 3 / 3 | 1,652.16 / 1,652.16 | 19 / 19 | 844.55 / 844.55 | MATCH |
| 2026-07 | A! | 13 / 13 | 18,349.2 / 18,349.2 | 20 / 20 | 888 / 888 | MATCH |
| 2026-08 | A! | 18 / 18 | 28,975.97 / 28,975.97 | 22 / 22 | 1,219.38 / 1,219.38 | MATCH |
| 2026-09 | A! | 32 / 32 | 40,354.97 / 40,354.97 | 38 / 38 | 1,683.83 / 1,683.83 | MATCH |
| 2026-10 | A! | 18 / 18 | 45,793.01 / 45,793.01 | 28 / 28 | 1,282.25 / 1,282.25 | MATCH |

### Annual main-board IPO counts (10_IPO_CA!B96:B108, plus B109)

| FY | cell | workbook | official | verdict | source |
|---|---|---|---|---|---|
| FY24 | 10_IPO_CA!B106 | 76 | 76 | MATCH | SEBI bulletin full-year column |
| FY25 | 10_IPO_CA!B107 | 79 | 79 | MATCH | SEBI bulletin full-year column |
| FY26 | 10_IPO_CA!B108 | 109 | 109 | MATCH | SEBI bulletin full-year column |
| FY27 to date (Apr-Oct 2026) | 10_IPO_CA!B109 | 89 | 89 | MATCH | SEBI bulletin full-year column |
| FY14 | 10_IPO_CA!B96 | 2 |  | NOT FOUND | not retrievable (see below) |
| FY15 | 10_IPO_CA!B97 | 6 |  | NOT FOUND | not retrievable (see below) |
| FY16 | 10_IPO_CA!B98 | 24 |  | NOT FOUND | not retrievable (see below) |
| FY17 | 10_IPO_CA!B99 | 25 |  | NOT FOUND | not retrievable (see below) |
| FY18 | 10_IPO_CA!B100 | 40 |  | NOT FOUND | not retrievable (see below) |
| FY19 | 10_IPO_CA!B101 | 13 |  | NOT FOUND | not retrievable (see below) |
| FY20 | 10_IPO_CA!B102 | 12 |  | NOT FOUND | not retrievable (see below) |
| FY21 | 10_IPO_CA!B103 | 29 |  | NOT FOUND | not retrievable (see below) |
| FY22 | 10_IPO_CA!B104 | 51 |  | NOT FOUND | not retrievable (see below) |
| FY23 | 10_IPO_CA!B105 | 39 |  | NOT FOUND | not retrievable (see below) |

Also matched: annual main-board raised (C106:C109), SME counts (D106:D109). FY24 76 / 61,859.85 / SME 196 (April-2024 issue); FY25 79 / 162,517.21 / 241 (April-2025 issue; April-2026 issue revises to 162,516.82, which the workbook uses); FY26 109 / 177,029 / 257 (April-2026 and Oct/Nov-2026 issues); FY27 to date 89 / 138,150.08 / 146 (November-2026 issue).

## Source needed

- [SOURCE NEEDED: SEBI Handbook of Statistics 2025-26 Table 1 annual main-board IPO counts FY14-FY23 (workbook 10_IPO_CA B96:B105). sebi.gov.in serves only a 4-page contents PDF for the Handbook (2025-26, 2024-25, 2023-24, 2022, 2021 editions all checked); the tables themselves are not published as downloadable files. Old Handbook 2016 Table 1 uses a different IPO definition (no main-board/SME split, e.g. FY14 38 IPOs), so is not comparable.]
- [SOURCE NEEDED: NSDL demat accounts, Nov-2026: SEBI Dec-2026 bulletin not yet published; nsdl.co.in has an expired TLS certificate, so no verified-TLS access. CDSL Nov-2026 is available (1984.25004 lakh, cdslindia.com).]
- [SOURCE NEEDED: direct nsdl.co.in / cdslindia.com monthly archives for NSDL series. All NSDL and pre-Nov-2026 CDSL values here are taken from the SEBI Monthly Bulletin depository tables (SEBI cites NSDL and CDSL as the source); nsdl.co.in was unreachable (expired certificate), cdslindia.com exposes only the latest month.]
- [SOURCE NEEDED: whole-lakh precision. Oct-26 NSDL is 477 (SEBI Table 63, whole lakh); Oct-26 CDSL is 1962.61 (2 dp) in SEBI vs 1962.61235 in the local CSV (Wayback capture of cdslindia.com, not re-fetched).]
