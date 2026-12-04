# CDSL cost evidence CSV audit (Task 1)

Independent re-read of every CSV row against the AR PDF at the cited page (pdftotext, no engine code). Rows: 321. MATCH 319, DIFFER 0, PAGE WRONG 1, UNVERIFIED 1. All 321 rows were checked (value to 2 dp of Rs lakh, correct column CY/PY, label on same line); full row-level results are in `data/extracted/cdsl_cost_evidence_facts.json` under `checks`. `csv_row` = line number in the CSV (header = line 1).

Conventions: PDFs print Rs lakh; CSV is Rs cr (= lakh/100). "PDF" column shows the printed figure (lakh) for the matching column on the cited page. Headcount and counts are as printed.

## 1b. Row-by-row (required series)

### Headcount (31 Mar, standalone; spec 221/246/279/335/403/494)

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 223 | FY21 | Employees on the rolls at 31 March | 221.0 | number | 221.0 | 94 | MATCH |  |
| 224 | FY22 | Employees on the rolls at 31 March | 246.0 | number | 246.0 | 68 | MATCH |  |
| 225 | FY23 | Employees on the rolls at 31 March | 279.0 | number | 279.0 | 133 | MATCH |  |
| 226 | FY24 | Employees on the rolls at 31 March | 335.0 | number | 335.0 | 146 | MATCH |  |
| 227 | FY25 | Employees on the rolls at 31 March | 403.0 | number | 403.0 | 138 | MATCH |  |
| 228 | FY26 | Employees on the rolls at 31 March | 494.0 | number | 494.0 | 170 | MATCH |  |

### Employee cost (standalone and consolidated)

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 233 | FY21 | Employee benefits expense | 34.1875 | Rs cr | 3418.75 | 109 | MATCH |  |
| 236 | FY22 | Employee benefits expense | 41.0519 | Rs cr | 4105.19 | 124 | MATCH |  |
| 239 | FY23 | Employee benefits expense | 68.5573 | Rs cr | 6855.73 | 188 | MATCH |  |
| 242 | FY24 | Employee benefits expense | 80.2245 | Rs cr | 8022.45 | 188 | MATCH |  |
| 245 | FY25 | Employee benefits expense | 101.7063 | Rs cr | 10170.63 | 188 | MATCH |  |
| 248 | FY26 | Employee benefits expense | 132.155 | Rs cr | 13215.5 | 226 | MATCH |  |
| 251 | FY21 | Employee benefits expense | 41.3333 | Rs cr | 4133.33 | 192 | MATCH |  |
| 256 | FY22 | Employee benefits expense | 50.5503 | Rs cr | 5055.03 | 192 | MATCH |  |
| 261 | FY23 | Employee benefits expense | 80.854 | Rs cr | 8085.4 | 240 | MATCH |  |
| 266 | FY24 | Employee benefits expense | 96.4253 | Rs cr | 9642.53 | 240 | MATCH |  |
| 271 | FY25 | Employee benefits expense | 121.9256 | Rs cr | 12192.56 | 288 | MATCH |  |
| 276 | FY26 | Employee benefits expense | 156.5354 | Rs cr | 15653.54 | 288 | MATCH |  |

### SEBI annual fees

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 3 | FY21 | Annual SEBI fees | 2.0658 | Rs cr | 206.58 | 229-230 | MATCH |  |
| 39 | FY22 | Annual SEBI fees | 2.6795 | Rs cr | 267.95 | 265 | MATCH |  |
| 74 | FY23 | Annual SEBI fees | 4.0498 | Rs cr | 404.98 | 269-270 | MATCH |  |
| 110 | FY24 | Annual SEBI fees | 5.4062 | Rs cr | 540.62 | 282-283 | MATCH |  |
| 148 | FY25 | Annual SEBI fees | 6.6265 | Rs cr | 662.65 | 323 | MATCH |  |
| 186 | FY26 | Annual SEBI fees | 9.0494 | Rs cr | 904.94 | 323 | MATCH |  |

### IPF contribution

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 10 | FY21 | Contribution to investor protection fund | 8.23 | Rs cr | 823.0 | 229-230 | MATCH |  |
| 46 | FY22 | Contribution to investor protection fund (IPF) | 13.601 | Rs cr | 1360.1 | 265 | MATCH |  |
| 82 | FY23 | Contribution to investor protection fund (IPF) | 12.5511 | Rs cr | 1255.11 | 269-270 | MATCH |  |
| 118 | FY24 | Contribution to investor protection fund (IPF) | 18.5431 | Rs cr | 1854.31 | 282-283 | MATCH |  |
| 156 | FY25 | Contribution to investor protection fund (IPF) ( Refer  | 25.9411 | Rs cr | 2594.11 | 323 | MATCH |  |
| 194 | FY26 | Contribution to investor protection fund (IPF) ( Refer  | 23.7528 | Rs cr | 2375.28 | 323 | MATCH |  |

### DP incentive

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 16 | FY21 | Incentive scheme for DP's (refer note 37) | 4.3729 | Rs cr | 437.29 | 229-230 | MATCH |  |
| 54 | FY22 | Incentive scheme for DP's (refer note 39) | 5.8618 | Rs cr | 586.18 | 265 | MATCH |  |
| 92 | FY23 | Incentive scheme for DP's (Refer note 39) | 9.6724 | Rs cr | 967.24 | 269-270 | MATCH |  |
| 128 | FY24 | Incentive scheme for DP's (refer note 39) | 13.6123 | Rs cr | 1361.23 | 282-283 | MATCH |  |
| 166 | FY25 | Incentive scheme for DP's (refer note 39) | 17.0472 | Rs cr | 1704.72 | 323 | MATCH |  |
| 204 | FY26 | Incentive scheme for DP's (refer note 39) | 23.7423 | Rs cr | 2374.23 | 323 | MATCH |  |

### KYC / onboarding costs (Aadhaar auth, masking, KYC agency, Inter-KRA, POS, data entry)

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 2 | FY21 | AADHAR Authentication Expenses | 0.8627 | Rs cr | 86.27 | 229-230 | MATCH |  |
| 12 | FY21 | Data entry charges (PACL/KRA) | 0.3102 | Rs cr | 31.02 | 229-230 | MATCH |  |
| 18 | FY21 | Inter KRA Charges Expenses | 14.5313 | Rs cr | 1453.13 | 229-230 | MATCH |  |
| 22 | FY21 | Point of Service (POS) charges | 4.3862 | Rs cr | 438.62 | 229-230 | MATCH |  |
| 37 | FY22 | AADHAR Authentication Expenses | 0.8412 | Rs cr | 84.12 | 265 | MATCH |  |
| 38 | FY22 | Aadhar Masking Charges | 0.4279 | Rs cr | 42.79 | 265 | MATCH |  |
| 56 | FY22 | Inter KRA Charges Expenses | 27.2058 | Rs cr | 2720.58 | 265 | MATCH |  |
| 61 | FY22 | Point of Service (POS) charges | 7.0573 | Rs cr | 705.73 | 265 | MATCH |  |
| 73 | FY23 | Aadhar masking expenses | 0.4282 | Rs cr | 42.82 | 269-270 | MATCH |  |
| 79 | FY23 | Authentication/KYC service agency expenses | 0.6132 | Rs cr | 61.32 | 269-270 | MATCH |  |
| 94 | FY23 | Inter KRA charges expenses | 17.1104 | Rs cr | 1711.04 | 269-270 | MATCH |  |
| 98 | FY23 | Point of service (POS) charges | 6.4653 | Rs cr | 646.53 | 269-270 | MATCH |  |
| 109 | FY24 | Aadhar masking expenses | 0.5193 | Rs cr | 51.93 | 282-283 | MATCH |  |
| 115 | FY24 | Authentication/ KYC service agency expenses | 0.5008 | Rs cr | 50.08 | 282-283 | MATCH |  |
| 130 | FY24 | Inter KRA charges expenses | 29.8453 | Rs cr | 2984.53 | 282-283 | MATCH |  |
| 135 | FY24 | Point of service (POS) charges | 5.7056 | Rs cr | 570.56 | 282-283 | MATCH |  |
| 147 | FY25 | Aadhar masking expenses | 0.3422 | Rs cr | 34.22 | 323 | MATCH |  |
| 153 | FY25 | Authentication/ KYC service agency expenses | 0.4993 | Rs cr | 49.93 | 323 | MATCH |  |
| 168 | FY25 | Inter KRA charges expenses | 31.8773 | Rs cr | 3187.73 | 323 | MATCH |  |
| 173 | FY25 | Point of service (POS) charges | 4.4216 | Rs cr | 442.16 | 323 | MATCH |  |
| 185 | FY26 | Aadhar masking expenses | 0.154 | Rs cr | 15.4 | 323 | MATCH |  |
| 191 | FY26 | Authentication/ KYC service agency expenses | 2.0037 | Rs cr | 200.37 | 323 | MATCH |  |
| 206 | FY26 | Inter KRA charges expenses | 25.4108 | Rs cr | 2541.08 | 323 | MATCH |  |
| 211 | FY26 | Point of service (POS) charges | 3.8681 | Rs cr | 386.81 | 323 | MATCH |  |

### E-voting cost

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 50 | FY22 | Evoting Expenses | 2.1427 | Rs cr | 214.27 | 265 | MATCH |  |
| 89 | FY23 | Evoting expenses | 4.8025 | Rs cr | 480.25 | 269-270 | MATCH |  |
| 125 | FY24 | Evoting expenses | 6.2366 | Rs cr | 623.66 | 282-283 | MATCH |  |
| 163 | FY25 | Evoting expenses | 7.9045 | Rs cr | 790.45 | 323 | MATCH |  |
| 201 | FY26 | Evoting expenses | 8.2563 | Rs cr | 825.63 | 323 | MATCH |  |

### E-CAS cost

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 8 | FY21 | E CAS Expenses | 4.6272 | Rs cr | 462.72 | 229-230 | MATCH |  |
| 49 | FY22 | E-CAS and BO Statement Expenses | 5.838 | Rs cr | 583.8 | 265 | MATCH |  |
| 86 | FY23 | E-CAS and BO statement expenses | 5.4315 | Rs cr | 543.15 | 269-270 | MATCH |  |
| 122 | FY24 | E-CAS statement expenses | 9.4448 | Rs cr | 944.48 | 282-283 | MATCH |  |
| 160 | FY25 | E-CAS statement expenses | 9.5306 | Rs cr | 953.06 | 323 | MATCH |  |
| 198 | FY26 | E-CAS statement expenses | 7.9742 | Rs cr | 797.42 | 323 | MATCH |  |

### SMS / communication

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 23 | FY21 | Postage, telephone and communication charges | 1.3024 | Rs cr | 130.24 | 229-230 | MATCH |  |
| 31 | FY21 | SMS Alert Expenses | 2.7173 | Rs cr | 271.73 | 229-230 | MATCH |  |
| 62 | FY22 | Postage, telephone and communication charges | 5.2136 | Rs cr | 521.36 | 265 | MATCH |  |
| 69 | FY22 | SMS Alert Expenses | 8.0389 | Rs cr | 803.89 | 265 | MATCH |  |
| 99 | FY23 | Postage, telephone and communication charges | 2.791 | Rs cr | 279.1 | 269-270 | MATCH |  |
| 105 | FY23 | SMS alert expenses | 7.2245 | Rs cr | 722.45 | 269-270 | MATCH |  |
| 136 | FY24 | Postage, telephone and communication charges | 3.1245 | Rs cr | 312.45 | 282-283 | MATCH |  |
| 143 | FY24 | SMS alert expenses | 12.5426 | Rs cr | 1254.26 | 282-283 | MATCH |  |
| 174 | FY25 | Postage, telephone and communication charges | 3.2069 | Rs cr | 320.69 | 323 | MATCH |  |
| 181 | FY25 | SMS alert expenses | 13.9714 | Rs cr | 1397.14 | 323 | MATCH |  |
| 212 | FY26 | Postage, telephone and communication charges | 2.9742 | Rs cr | 297.42 | 323 | MATCH |  |
| 219 | FY26 | SMS alert expenses | 8.3726 | Rs cr | 837.26 | 323 | MATCH |  |

### E-sign cost

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 51 | FY22 | E-sign Project Expenses | 0.0 | Rs cr |  | 265 | MATCH | PDF cell is "-" (nil) on cited page |
| 88 | FY23 | E-sign project expenses | 0.0116 | Rs cr | 1.16 | 269-270 | MATCH |  |
| 124 | FY24 | E-sign project expenses | 2.1238 | Rs cr | 212.38 | 282-283 | MATCH |  |
| 162 | FY25 | E-sign project expenses | 9.7599 | Rs cr | 975.99 | 323 | MATCH |  |
| 200 | FY26 | E-sign project expenses | 14.5379 | Rs cr | 1453.79 | 323 | MATCH |  |

### CSR expense

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 11 | FY21 | Corporate social responsibility Expenses (refer note 24 | 2.5405 | Rs cr | 254.05 | 229-230 | MATCH |  |
| 47 | FY22 | Corporate social responsibility Expenses (refer note 25 | 3.3249 | Rs cr | 332.49 | 265 | MATCH |  |
| 84 | FY23 | Corporate social responsibility expenses (Refer note 25 | 5.212 | Rs cr | 521.2 | 269-270 | MATCH |  |
| 120 | FY24 | Corporate social responsibility expenses (refer note 25 | 7.0008 | Rs cr | 700.08 | 282-283 | MATCH |  |
| 158 | FY25 | Corporate social responsibility expenses (refer note 25 | 8.8653 | Rs cr | 886.53 | 323 | MATCH |  |
| 196 | FY26 | Corporate social responsibility expenses (refer note 25 | 10.4295 | Rs cr | 1042.95 | 323 | MATCH |  |

### Fixed / other (computer tech, insurance, rates, directors fees, Total)

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 7 | FY21 | Business promotion expenses | 0.9652 | Rs cr | 0.96 | 229-230 | MATCH |  |
| 9 | FY21 | Computer technology related expenses | 19.9102 | Rs cr | 1991.02 | 229-230 | MATCH |  |
| 13 | FY21 | Directors' sitting fees | 2.2135 | Rs cr | 221.35 | 229-230 | MATCH |  |
| 17 | FY21 | Insurance expenses | 0.7541 | Rs cr | 75.41 | 229-230 | MATCH |  |
| 20 | FY21 | Miscellaneous expenses | 0.8676 | Rs cr | 86.76 | 229-230 | MATCH |  |
| 28 | FY21 | Rates and taxes | 0.1239 | Rs cr | 12.39 | 229-230 | MATCH |  |
| 36 | FY21 | Total | 80.8739 | Rs cr | 8087.39 | 229-230 | MATCH |  |
| 44 | FY22 | Business promotion expenses | 1.3689 | Rs cr | 136.89 | 265 | MATCH |  |
| 45 | FY22 | Computer technology related expenses | 26.4269 | Rs cr | 2642.69 | 265 | MATCH |  |
| 48 | FY22 | Directors' sitting fees | 2.5916 | Rs cr | 259.16 | 265 | MATCH |  |
| 55 | FY22 | Insurance expenses | 0.9029 | Rs cr | 90.29 | 265 | MATCH |  |
| 59 | FY22 | Miscellaneous expenses | 2.0421 | Rs cr | 204.21 | 265 | MATCH |  |
| 67 | FY22 | Rates and taxes | 0.4248 | Rs cr | 42.48 | 265 | MATCH |  |
| 72 | FY22 | Total | 126.5112 | Rs cr | 12651.12 | 265 | MATCH |  |
| 80 | FY23 | Business promotion expenses | 2.4171 | Rs cr | 241.71 | 269-270 | MATCH |  |
| 81 | FY23 | Computer technology related expenses | 38.3955 | Rs cr | 3839.55 | 269-270 | MATCH |  |
| 85 | FY23 | Directors' sitting fees | 2.3209 | Rs cr | 232.09 | 269-270 | MATCH |  |
| 93 | FY23 | Insurance expenses | 0.9489 | Rs cr | 94.89 | 269-270 | MATCH |  |
| 96 | FY23 | Miscellaneous expenses | 3.2033 | Rs cr | 320.33 | 269-270 | MATCH |  |
| 102 | FY23 | Rates and taxes | 0.4236 | Rs cr | 42.36 | 269-270 | MATCH |  |
| 108 | FY23 | Total | 143.8009 | Rs cr | 14380.09 | 269-270 | MATCH |  |
| 116 | FY24 | Business promotion expenses | 4.3467 | Rs cr | 434.67 | 282-283 | MATCH |  |
| 117 | FY24 | Computer technology related expenses | 63.3232 | Rs cr | 6332.32 | 282-283 | MATCH |  |
| 121 | FY24 | Directors' sitting fees | 2.857 | Rs cr | 285.7 | 282-283 | MATCH |  |
| 129 | FY24 | Insurance expenses | 1.349 | Rs cr | 134.9 | 282-283 | MATCH |  |
| 133 | FY24 | Miscellaneous expenses | 5.7975 | Rs cr | 579.75 | 282-283 | MATCH |  |
| 139 | FY24 | Rates and taxes | 0.6213 | Rs cr | 62.13 | 282-283 | MATCH |  |
| 146 | FY24 | Total | 218.3981 | Rs cr | 21839.81 | 282-283 | MATCH |  |
| 154 | FY25 | Business promotion expenses | 5.7784 | Rs cr | 577.84 | 323 | MATCH |  |
| 155 | FY25 | Computer technology related expenses | 113.1596 | Rs cr | 11315.96 | 323 | MATCH |  |
| 159 | FY25 | Directors' sitting fees | 4.409 | Rs cr | 440.9 | 323 | MATCH |  |
| 167 | FY25 | Insurance expenses | 1.9 | Rs cr | 190.0 | 323 | MATCH |  |
| 171 | FY25 | Miscellaneous expenses | 9.8001 | Rs cr | 980.01 | 323 | MATCH |  |
| 177 | FY25 | Rates and taxes | 1.0219 | Rs cr | 102.19 | 323 | MATCH |  |
| 184 | FY25 | Total | 326.3572 | Rs cr | 32635.72 | 323 | MATCH |  |
| 192 | FY26 | Business promotion expenses | 7.6208 | Rs cr | 762.08 | 323 | MATCH |  |
| 193 | FY26 | Computer technology related expenses | 162.2206 | Rs cr | 16222.06 | 323 | MATCH |  |
| 197 | FY26 | Directors' sitting fees | 3.914 | Rs cr | 391.4 | 323 | MATCH |  |
| 205 | FY26 | Insurance expenses | 6.6504 | Rs cr | 665.04 | 323 | MATCH |  |
| 209 | FY26 | Miscellaneous expenses | 7.7775 | Rs cr | 777.75 | 323 | MATCH |  |
| 215 | FY26 | Rates and taxes | 1.0078 | Rs cr | 100.78 | 323 | MATCH |  |
| 222 | FY26 | Total | 381.963 | Rs cr | 38196.3 | 323 | MATCH |  |

### Depreciation (consolidated; FY26 spec 66.2)

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 252 | FY21 | Depreciation | 9.2005 | Rs cr | 920.05 | 192 | MATCH |  |
| 257 | FY22 | Depreciation | 11.4628 | Rs cr | 1146.28 | 192 | MATCH |  |
| 262 | FY23 | Depreciation | 19.4804 | Rs cr | 1948.04 | 240 | MATCH |  |
| 267 | FY24 | Depreciation | 27.2337 | Rs cr | 2723.37 | 240 | MATCH |  |
| 272 | FY25 | Depreciation | 48.9843 | Rs cr | 4898.43 | 288 | MATCH |  |
| 277 | FY26 | Depreciation | 66.1936 | Rs cr | 6619.36 | 288 | MATCH |  |

### Bad-debt / impairment on trade receivables (consolidated)

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 253 | FY21 | Impairment | 9.68 | Rs cr | 968.0 | 192 | MATCH |  |
| 258 | FY22 | Impairment | 7.4175 | Rs cr | 741.75 | 192 | MATCH |  |
| 263 | FY23 | Impairment | 7.0886 | Rs cr | 708.86 | 240 | MATCH |  |
| 268 | FY24 | Impairment | 8.042 | Rs cr | 804.2 | 240 | MATCH |  |
| 273 | FY25 | Impairment | 9.6314 | Rs cr | 963.14 | 288 | MATCH |  |
| 278 | FY26 | Impairment | 20.5408 | Rs cr | 2054.08 | 288 | MATCH |  |

### E-CAS income (spec 12.6/16.2/22.9/34.2/46.9/50.3)

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 299 | FY21 | E-CAS statement charges | 12.5864 | Rs cr | 1258.64 | 227 | MATCH |  |
| 300 | FY22 | E-CAS statement charges | 16.2437 | Rs cr | 1624.37 | 227 | MATCH |  |
| 301 | FY23 | E-CAS statement charges | 22.8533 | Rs cr | 2285.33 | 268 | MATCH |  |
| 302 | FY24 | E-CAS statement charges | 34.1627 | Rs cr | 3416.27 | 280 | MATCH |  |
| 303 | FY25 | E-CAS statement charges | 46.8797 | Rs cr | 4687.97 | 321 | MATCH |  |
| 304 | FY26 | E-CAS statement charges | 50.3391 | Rs cr | 5033.91 | 321 | MATCH |  |

### E-voting income

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 305 | FY21 | E-Voting charges | 6.6183 | Rs cr | 661.83 | 227 | MATCH |  |
| 306 | FY22 | E-Voting charges | 8.9971 | Rs cr | 899.71 | 227 | MATCH |  |
| 307 | FY23 | E-Voting charges | 23.8903 | Rs cr | 2389.03 | 268 | MATCH |  |
| 308 | FY24 | E-Voting charges | 25.777 | Rs cr | 2577.7 | 280 | MATCH |  |
| 309 | FY25 | E-Voting charges | 33.798 | Rs cr | 3379.8 | 321 | MATCH |  |
| 310 | FY26 | E-Voting charges | 37.121 | Rs cr | 3712.1 | 321 | MATCH |  |

### E-sign income

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 311 | FY21 | E-Sign charges | 0.0 | Rs cr |  | 227 | MATCH | p.227 eSign Project FY21 column is "-" (nil) |
| 312 | FY22 | E-Sign charges | 0.0008 | Rs cr |  | 227 | MATCH | checked manually: eSign Project | 0.08 | - |
| 313 | FY23 | E-Sign charges | 0.1476 | Rs cr | 14.76 | 268 | MATCH |  |
| 314 | FY24 | E-Sign charges | 2.4525 | Rs cr | 245.25 | 280 | MATCH |  |
| 315 | FY25 | E-Sign charges | 15.9756 | Rs cr | 1597.56 | 321 | MATCH |  |
| 316 | FY26 | E-Sign charges | 20.3189 | Rs cr | 2031.89 | 321 | MATCH |  |

### Capex (standalone, from CSV)

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 320 | FY25 | Purchase of PPE + intangibles (standalone cash flow) | 74.5598 | Rs cr |  | 228 | MATCH | p.228: PPE+CWIP (4,995.07) + intangibles (2,460.91) lakh = 7,455.98 lakh = 74.5598 cr |
| 321 | FY26 | Purchase of PPE + intangibles (standalone cash flow) | 91.3237 | Rs cr |  | 228 | MATCH | p.228: PPE+CWIP (7,775.40) + intangibles (1,356.97) lakh = 9,132.37 lakh = 91.3237 cr |

### Rules / other

| csv_row | FY | item | CSV | unit | PDF (printed) | cited page | result | note |
|---|---|---|---|---|---|---|---|---|
| 229 | FY24 | Annual increment on fixed pay approved by NRC | 0.1 | fraction |  | 145 | MATCH | p.145 shows 15% (MD&CEO) and 10% (CFO); p.146 10% (CS): increment is officer-specific, not company-wide |
| 230 | FY25 | Annual increment on fixed pay approved by NRC | 0.1 | fraction |  | 137 | MATCH | p.137 shows 15% (MD&CEO), 10% (CFO) and 10% (CS): officer-specific, not company-wide |
| 231 | FY26 | Annual increment on fixed pay approved by NRC | 0.092 | fraction |  | 169 | PAGE WRONG | 9.20% (Company Secretary) is on p.170; p.169 shows 10% (MD&CEO) and 9.80% (CFO) only |
| 317 | all | IPF = 5% of standalone profit from depository operation | 0.05 | fraction |  | 345 | MATCH | p.345 states IPF contribution at 5% of profit from depository operations (Reg 73(2) text not in AR) |
| 318 | all | DP incentive = 20% of incremental revenue from issuers  | 0.2 | fraction |  | 345 | MATCH | p.345 states DP incentive = 20% of incremental revenue from issuers |
| 319 | all | SEBI annual charge = 2% of annual custody charges colle | 0.02 | fraction |  | 63 | UNVERIFIED | external SEBI regulation (not an AR page); not checked against AR PDFs |
| 322 | FY21 | CDSL demat accounts (lakh) | 334.0 | lakh |  | 13 | MATCH | p.13: "over 3.34 Crore (33.4 million) demat accounts" = 334 lakh |

### Additional checks outside the CSV

| item | spec | PDF | page | result |
|---|---|---|---|---|
| CSR required to be spent, FY26 | 10.26 | 1,026.14 lakh = 10.2614 cr (FY25: 860.42 lakh) | AR FY26 p.324 note 25(b), consolidated | MATCH (CSV has expense 10.4295 = board-approved 1,042.95 lakh, p.323/324) |
| Employee cost per head FY23/24/25/26 | 26.12/26.13/27.56/29.47 lakh | standalone employee cost / average of opening and closing headcount, recomputed: 26.12 / 26.13 / 27.56 / 29.47 | derived from CSV rows 236-248 + headcount | MATCH (definition = standalone employee cost / average headcount; on closing headcount it would be 24.57/23.95/25.24/26.75) |
| Depreciation FY26 | 66.2 | 6,619.36 lakh = 66.1936 cr (consolidated) | AR FY26 p.288 | MATCH |

## Findings that need a decision

1. PAGE WRONG, row 231 (FY26 NRC increment 9.2%): p.169 shows 10% (MD&CEO) and 9.80% (CFO). The 9.20% is the Company Secretary on p.170. The NRC increments are per officer, not company-wide (FY24: MD 15% / CFO 10% / CS 10%; FY25: MD 15% / CFO 10% / CS 10%; FY26: MD 10% / CFO 9.80% / CS 9.20%), so using them as a company-wide pay-rise driver is a judgement.
2. UNVERIFIED, row 319 (SEBI charge = 2% of annual custody charges): cites SEBI D&P Regulations p.63, not an AR page. Not checked.
3. Basis break in e-CAS income FY22: CSV FY22 = 16.2437 cr (AR FY22 p.227, line "E CAS Expenses" inside the revenue note) matches the spec 16.2, but AR FY23 p.263 restates the FY22 comparative to 1,854.28 lakh = 18.5428 cr (FY23 22.8533 is on the new basis). FY21 12.5864 is also old basis. Growth FY22 to FY23 is +23% on a like-for-like basis, +41% on the CSV series.
4. Same pattern in costs: FY22 e-CAS expense in CSV is 5.838 cr (AR FY23 restated comparative) versus 8.9009 cr in AR FY22 itself, while FY21 4.6272 is taken from AR FY22 (old basis). FY24 e-sign expense is 2.1238 cr (AR FY25 comparative) versus 0.5399 cr in AR FY24 as first printed; FY24 e-CAS expense 9.4448 (AR FY25) versus 8.9075 (AR FY24). CSV mixes original and restated comparatives across years; FY21 and FY22 revenue lines are on the originally reported basis. Not errors against the cited pages, but the series is not on one consistent basis.
5. Zero values (rows 33, 34, 43, 51, 132, 142, 218, 311) are "-" cells in the PDF, so MATCH.
6. Capex rows 320/321 are sums of two cash-flow lines (PPE incl. CWIP + intangibles incl. under development); both agree to the PDF (see 1c).

## 1c. Capex from cash-flow statements (purchase of PPE incl. capital WIP + intangibles incl. under development), Rs cr

Lines as printed (Rs lakh). PPE line already includes capital work in progress; consolidated PPE line is "PPE and capital advances" in AR FY21-FY23.

| FY | Standalone PPE+CWIP (lakh) | Standalone intangibles (lakh) | Standalone total (Rs cr) | Standalone page | Consol PPE (lakh) | Consol intangibles (lakh) | Consol total (Rs cr) | Consol page |
|---|---|---|---|---|---|---|---|---|
| FY21 | 834.16 | 765.24 | 15.99 | AR FY21 p.111 | 919.11 | 888.74 | 18.08 | AR FY21 p.165 |
| FY22 | 1,242.51 | 1,065.51 | 23.08 | AR FY22 p.126 | 1,384.54 | 1,139.36 | 25.24 | AR FY22 p.194 |
| FY23 | 18,599.32 | 693.60 | 192.93 | AR FY23 p.173 | 19,431.45 | 1,127.47 | 205.59 | AR FY24 p.243 PY col (restated; AR FY23 p.233 orig PPE 19,728.62) |
| FY24 | 4,756.39 | 1,796.17 | 65.53 | AR FY24 p.190 | 5,384.59 | 1,960.95 | 73.46 | AR FY24 p.243 |
| FY25 | 4,995.07 | 2,460.91 | 74.56 | AR FY25 p.190 / AR FY26 p.228 PY | 12,440.64 | 3,134.69 | 155.75 | AR FY25 p.251 |
| FY26 | 7,775.40 | 1,356.97 | 91.32 | AR FY26 p.228 | 9,969.85 | 2,100.07 | 120.70 | AR FY26 p.291 |

- 5-year average FY22-FY26: standalone 89.48 cr; consolidated 116.15 cr.
- Same average excluding FY23 (office premises purchase): standalone 63.62 cr; consolidated 93.79 cr. FY23 includes Rs 172.98 cr (17,297.82 lakh) of 'Office premises' additions (AR FY23 p.187 standalone, p.249 consolidated).
- FY24-FY26 standalone average: 77.14 cr; consolidated 116.64 cr.
- Trend (standalone): 16.0, 23.1, then 192.9 (one-off building), 65.5, 74.6, 91.3. Ex-building it rises each year since FY24 (+14% FY25, +22% FY26). Consolidated: 18.1, 25.2, 205.6, 73.5, 155.8, 120.7; FY25 consolidated PPE is 124.4 cr vs 50.0 cr standalone, so about 74 cr of FY25 PPE sits in subsidiaries (not investigated further).
- Restatement note: FY23 consolidated PPE is 19,728.62 lakh in AR FY23 p.233 but 19,431.45 lakh as the comparative in AR FY24 p.243 (table uses the later figure: 205.59 cr vs 208.56 cr originally). FY24 standalone PPE/intangibles split moves between AR FY24 (4,756.39/1,796.17) and the AR FY25 comparative (4,755.44/1,797.12); total identical at 65.53 cr. FY25 standalone 74.56 cr is the same in AR FY25 p.190 and the AR FY26 p.228 comparative.
- Capex / depreciation context: consolidated depreciation FY26 66.19 cr, FY25 48.98 cr (CSV rows 276/271).
