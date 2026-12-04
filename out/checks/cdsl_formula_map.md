# CDSL 9_PL_Model formula map (engine spec)

Source: `CDSL_AIC_Method2_Workings.xlsx` (read twice with openpyxl, never saved); dump in `tests/fixtures/cdsl_model_wb_20261204.json` (sha256 in `meta`). Every rule below was read from the formulas in that dump; precedents were traced programmatically (transitive closure of every 9_PL_Model formula: 880 formulas, 409 constants). Cached values quoted are from the same dump. Units: Rs crore unless stated; BO accounts in lakh (1 mn = 10 lakh); holders, folios in crore; k is dimensionless.

Workbook flags: `calcPr fullCalcOnLoad="1"`, no `iterate` flag (no iterative calc), no defined names, no external links, no volatile functions, **no ROUND/ROUNDUP/INT anywhere in the workbook** (functions used: SUM, SUMIF(S), COUNT(IFS), AVERAGE(IFS), INTERCEPT, SLOPE, RSQ, STEYX, CORREL, SUMPRODUCT, IF, AND, OR, ISNUMBER, ABS, DATE). In the P&L chain only SUM, SUMIF, SUMIFS, COUNT, AVERAGE, AVERAGEIFS, INTERCEPT, SLOPE, RSQ, STEYX, IF, AND, ISNUMBER, DATE occur.

## 0. Sheets the P&L depends on (14 of 20)

`1_Inputs, 2_Company_Holders, 3a_Spikes, 3b_Fills, 4_Market_Folios, 5_CDSL_Share, 6_Method2, 7_FY28_Estimate, 8a_Mkt_Data, 9a_PL_Drivers, 10_IPO_CA, 11_Online_Data, 12_Txn_Charges, 13_Other_Income`.
NOT in the chain (no formula of 9_PL_Model reaches them): `Summary, 8_Mkt_Summary, 8b_Mkt_Results, 8c_Mkt_FY, 8d_Mkt_Sources`.

## 1. 9_PL_Model layout

- Row 5 label, row 6 Actual/Estimate (quarters only), row 7 FY, row 8 source; data rows 9-62; notes 65-73 (text, contain numbers that do NOT update).
- Quarter columns D..AA: **D..M = Q1FY25..Q2FY27 actual (10)**, **N..AA = Q3FY27E..Q4FY30E estimate (14)**. AB blank. FY columns **AC..AH = FY25, FY26, FY27E, FY28E, FY29E, FY30E** (no FY24). FY blocks of quarters: FY25 D:G, FY26 H:K, FY27 L:O, FY28 P:S, FY29 T:W, FY30 X:AA.
- Same-quarter-last-year = 4 columns to the left. Previous quarter = 1 column to the left.
- Column cross-map to the projection sheets: P&L N..AA = columns D..Q (offset -10) of 10_IPO_CA, 11_Online_Data, 12_Txn_Charges, 13_Other_Income. P&L actual D..M map to 8a rows 41..50 (D->41 ... M->50).

## 2. 9_PL_Model, line by line

Notation: `r23` = row 23 same column; `r23[-4]` = row 23, four columns left; `9a!B31` = '9a_PL_Drivers'!$B$31 (all 9a refs are absolute). "CONST" = typed number (deck-rounded integers for actuals).

| Row | Label (unit) | (a) Actual quarters D..M | (b) Estimate quarters N..AA | (c) FY columns AC..AH |
|---|---|---|---|---|
| 9,16,22,35,44,52,61 | section headers | text | | |
| 10 | Nifty 500 growth QoQ (%) | `='8a_Mkt_Data'!O{41..50}` (O = E_t/E_{t-1}-1), D->41 ... M->50 | **CONST inputs (yellow)**: N..S = 0.035 (6 qtrs Q3FY27..Q4FY28), T..AA = 0.03 (8 qtrs) | empty |
| 11 | Nifty 500 qtr-end close (index) | `='8a_Mkt_Data'!E{41..50}` | `=r11[-1]*(1+r10)` | point link to the Q4 column: AC=G11, AD=K11, AE=O11, AF=S11, AG=W11, AH=AA11 |
| 12 | Nifty 500 return, 12m to PRIOR qtr-end (%) | `='8a_Mkt_Data'!S{41..50}` (S = prior row's R = E_{t-1}/E_{t-5}-1) | `=r11[-1]/r11[-5]-1` e.g. N12 `=M11/I11-1` | empty |
| 13 | Market listed-equity holders, qtr-end (cr) | `='8a_Mkt_Data'!G{41..50}` (-> 4_Market_Folios col G) | `=r13[-1]*(1+9a!B7+9a!B8*r12)` (a + b x return) | point link to Q4 col (same as row 11) |
| 14 | growth QoQ (%) | `='8a_Mkt_Data'!L{41..50}` (L = G_t/G_{t-1}-1) | `=r13/r13[-1]-1` | empty |
| 15 | FY average holders (cr) | only K15 (Q4FY26): `=(0.5*G13+H13+I13+J13+0.5*K13)/4`; D..J, L, M empty | only Q4 columns O,S,W,AA: `=(0.5*r13[-4]+r13[-3]+r13[-2]+r13[-1]+0.5*r13)/4`; others empty | empty |
| 17 | Billed folios for the year (cr) | D..G `='1_Inputs'!C7` (FY25 bill 22.76); H..K `='1_Inputs'!C8` (33.26); L,M `='9a_PL_Drivers'!$B$16` (=1_Inputs C9, 38.73) | N,O `=9a!B16`; P..S `=$O$15*9a!B10*r21`; T..W `=$S$15*9a!B10*r21`; X..AA `=$W$15*9a!B10*r21` | point link to Q4 col |
| 18 | Folio-based AIC (Rs cr) | `=r17*9a!B14` (tariff Rs 11) | same | empty |
| 19 | Residual for the year (Rs cr) | D..G `='1_Inputs'!F22`; H..K `=F23`; L,M `=F24` | N,O `='1_Inputs'!F24`; P..AA `=9a!B15` (=7!B11=1_Inputs F24, 87.97) | empty |
| 20 | AIC for the year (Rs cr) | D..G `='1_Inputs'!B22` (326); H..K `=B23` (456); L,M `=B24` (514) | N,O `='1_Inputs'!B24` (514); P..AA `=r18+r19` | point link to Q4 col (AE20 = O20 = **514**) |
| 21 | k behind the bill (x) | D..G `='6_Method2'!D21`; H..K `=E21`; L,M `=F21` | N,O `='6_Method2'!F21`; P..S `=9a!B11*(1+9a!B12)`; T..W `=9a!B11*(1+9a!B12)^2`; X..AA `=9a!B11*(1+9a!B12)^3` | empty |
| 23 | AIC income (Rs cr) | CONST (77,81,81,87 / 114,115,113,114 / 128,129) | N,O `=$M$23` (=129); P..AA `=r20/4` | `=SUM(4 qtrs)` (AE23 = 128+129+129+129 = **515**) |
| 24 | Transaction charges | CONST | `='12_Txn_Charges'!{col-10}19` (N24 = 12!D19) | SUM of 4 qtrs |
| 25 | IPO / corporate action income | CONST | `='10_IPO_CA'!{col-10}41` (N25 = 10!D41) | SUM of 4 qtrs |
| 26 | Online data charges | CONST | `='11_Online_Data'!{col-10}24` (N26 = 11!D24) | SUM of 4 qtrs |
| 27 | Other income incl. investment income | CONST | `=r28+r29` | SUM of 4 qtrs |
| 28 | of which investment income | CONST I..M only (21,28,2,44,21); D..H empty | `='13_Other_Income'!{col-10}32` | AE..AH `=SUM(4 qtrs)`; AC, AD empty |
| 29 | of which other income ex-investment | CONST I..M only (38,25,27,31,43); D..H empty | `='13_Other_Income'!{col-10}29` | AE..AH SUM; AC, AD empty |
| 30 | Total income | `=SUM(r23:r26)+r27` | same | SUM of 4 qtrs |
| 31 | Operating revenue (AIC+txn+IPO/CA+online) | `=SUM(r23:r26)` | same | SUM of 4 qtrs |
| 32 | Reported total income (deck) | CONST | empty | empty |
| 33 | Check total - reported | `=r30-r32` (all 0) | empty | empty |
| 36 | Employee cost | CONST | `=r36[-4]*(1+9a!{lever col}41)`: N,O $B; P..S $C; T..W $D; X..AA $E | SUM of 4 qtrs |
| 37 | IT cost | CONST | same with row 42 | SUM |
| 38 | SEBI / IPF | CONST | `=r31*9a!B29` | SUM |
| 39 | Other admin | CONST | `=r39[-4]*(1+9a!{lever col}43)` | SUM |
| 40 | Total expenses (excl. tax) | `=SUM(r36:r39)` | same | SUM |
| 41 | Reported total expenses (deck, excl. tax) | CONST | empty | empty |
| 42 | Check | `=r40-r41` (all 0) | empty | empty |
| 45 | PBT | `=r30-r40` | same | SUM of 4 qtrs |
| 46 | Tax | CONST | `=r45*9a!B30` | SUM |
| 47 | PAT | `=r45-r46` | same | SUM of 4 qtrs |
| 48 | Reported net profit (deck) | CONST | empty | empty |
| 49 | Check PAT - reported | `=r47-r48` (all 0) | empty | empty |
| 50 | EPS (Rs) | `=r47/9a!B31` | same | **`=SUM` of 4 quarterly EPS** (not FY PAT / shares) |
| 53 | PBT margin | `=r45/r30` | same | same (FY45/FY30) |
| 54 | PAT margin | `=r47/r30` | same | same |
| 55 | Expenses / total income | `=r40/r30` | same | same |
| 56 | Total income growth YoY | H..M `=r30/r30[-4]-1`; D..G empty | same | AD..AH `=r30/r30[-1]-1` (previous FY column); AC empty |
| 57 | AIC growth YoY (row 23) | H..M `=r23/r23[-4]-1`; D..G empty | same | AD..AH `=r23/r23[-1]-1` |
| 58 | PAT growth YoY | H..M `=r47/r47[-4]-1` | same | AD..AH `=r47/r47[-1]-1` |
| 62 | CDSL BO accounts, period-end (lakh) | CONST (1255,1373,1465,1529,1586,1651,1727,1801,1859,1934) | `='11_Online_Data'!{col-10}25` (N62 = 11!D25) | empty |

Lever columns on 9a: B = H2FY27 (applies to N,O), C = FY28, D = FY29, E = FY30. Values: employee 16.25% / 11.25 / 6.25 / 1.25%; IT 36.9863% / 31.9863 / 26.9863 / 21.9863; other admin 10.8333% flat; SEBI/IPF 5.4434% (B29); tax 25.0% (B30); shares 20.9 cr (B31).

Order of calculation inside a quarter (engine): rows 10 -> 11,12,13,14 -> (FY-average row 15 at Q4) -> 17,18,19,20,21 -> 23..29 -> 30,31 -> 36..39 -> 38 needs 31 -> 40 -> 45 -> 46 -> 47 -> 50. Treasury (13_Other_Income) needs row 47 of the previous quarter. The FY average (row 15) of year Y needs Q4 of year Y, and drives the bill of year Y+1, so it is available one year before it is billed.

## 3. Precedent sheets (top-down)

### 3.1 9a_PL_Drivers (levers; column B values)

Formulas:
- B7 `=INTERCEPT('8a_Mkt_Data'!$AP$8:$AP$50,'8a_Mkt_Data'!$AQ$8:$AQ$50)` = 0.012890; B8 `=SLOPE(same)` = 0.203098; B9 `=RSQ(same)` = 0.647165 (D9 = count text "19 quarters"). x = AQ (N500 trailing 4Q return to prior qtr-end), y = AP (total holder growth QoQ). Only quarters >= Mar-2022 with both numeric (rows 32..50 = 19).
- B10 `='7_FY28_Estimate'!B6` (=6_Method2 G20 = 5_CDSL_Share C66) = 0.803155. B11 `='7_FY28_Estimate'!B7` (=6_Method2 F21) = 1.109086. B12 `='6_Method2'!F21/'6_Method2'!E21-1` = 0.030797. B13 (ref only, unused) `=('6_Method2'!F21/'6_Method2'!C21)^(1/3)-1`.
- B14 `='1_Inputs'!H27` = 11. B15 `='7_FY28_Estimate'!B11` (=1_Inputs F24) = 87.97. B16 `='1_Inputs'!C9` = 38.73.
- B22 `=($B$19-$B$20)/$B$21` = 1.195851; B24 `=$B$19+$B$22*$B$23` = 73.238432 (feeds 12!B10).
- B29 `=SUM('9_PL_Model'!J38:'9_PL_Model'!M38)/SUM('9_PL_Model'!J31:'9_PL_Model'!M31)` = 0.054434. B30 `=SUM(J46:M46)/SUM(J45:M45)` = 0.25.
- B34 `='9_PL_Model'!M62/'9_PL_Model'!I62-1` (not in chain). B41 `=('9_PL_Model'!L36+'9_PL_Model'!M36)/('9_PL_Model'!H36+'9_PL_Model'!I36)-1`; C41 `=B41-$B$32`; D41 `=C41-$B$32`; E41 `=D41-$B$32`. Row 42 same with row 37 and $B$33. Row 43: B43 = same pattern with row 39; C43 `=B43`, D43 `=B43`, E43 `=D43`.
- Rows 28, 38, 39, 40, B25 are labelled NOT USED (B28 `=AVERAGE('9_PL_Model'!J28:'9_PL_Model'!M28)`; row 38/39/40 growth formulas; B25 = 1). Do not port.

Hard-coded inputs (blue): B19 = 44.538 (Rs cr, Q3FY27 txn charges 1 Oct-26 Nov 2026, tracker model), B20 = 0.2915 (Muhurat), B21 = 37 (regular sessions to date), B23 = 24 (sessions left in Q3FY27), B31 = 20.9 (cr shares; sheet text flags `[SOURCE NEEDED]`), B32 = 0.05, B33 = 0.05 (pp tapers). These are the only typed numbers the P&L reads from 9a.

### 3.2 12_Txn_Charges (-> P&L row 24, cols D..Q = Q3FY27E..Q4FY30E)

Inputs: B7 = 3.5 (Rs per debit, typed). B8 `=AVERAGE($H$30:$H$33)` = -0.05575 (avg YoY change in debits per account, Q3FY26..Q2FY27). B9 `=$B$8/2` = -0.02788 (typed "/2", AB decision). B10 `='9a_PL_Drivers'!$B$24` = 73.238.
Rows (col D..Q):
- r16 `='9_PL_Model'!N62/10` (BO accounts mn).
- r17 debits per account per quarter: **D17 `=D18/D16`** (back-solved); **E17 `=$E$31*(1+$B$9)`**, **F17 `=$E$32*(1+$B$9)`**, **G17 `=$E$33*(1+$B$9)`** (same quarter last year from the calibration table: Q4FY26, Q1FY27, Q2FY27); H17..Q17 `=r17[-4]*(1+$B$9)` (4 columns left).
- r18 debits (mn): D18 `=D19*10/$B$7`; E..Q `=r16*r17`.
- r19 Rs cr: D19 `=$B$10` (Q3FY27 = nowcast); E..Q `=r18*$B$7/10`.
Calibration table (rows 26..33 = Q3FY25..Q2FY27): B `='9_PL_Model'!{F..M}24` (actual txn charges), C `=B*10/$B$7`, D `='9_PL_Model'!{F..M}62/10`, E `=C/D`, H30:H33 `=E30/E26-1` etc. F26:F33 (cash trades NSE+BSE, mn: 2515.5, 2568.1, 2345.7, 2256.1, 2118.9, 2401.6, 2536.8, 2692) are typed but **not in the P&L chain** (memo; G = F/C).
Net rule: Q3FY27 = nowcast; Q4FY27..Q2FY28 = {Q4FY26, Q1FY27, Q2FY27} debits/account x (1+drift) x accounts x Rs 3.5/10; every later quarter = same quarter prior year debits/account x (1+drift) x accounts x 3.5/10. H17 (Q3FY28) compounds from the back-solved Q3FY27 value.

### 3.3 10_IPO_CA (-> P&L row 25, cols D..Q)

Inputs/links: B7 `=$C$112` = 0.4086 [C112 `=(B108/B105)^(1/3)-1`, FY26/FY23, typed exponent]; B8 `=$C$113` = 0.20911 [C113 `=(B108/B104)^(1/4)-1`, FY26/FY22]; B9 `=$C$63` = 10.1627 (INTERCEPT); B10 `=$C$64` = 0.74674 (SLOPE); B12..B15 seasonality shares = Q1..Q4 sums over rows 48:59 (FY24-FY26) `/SUM($B$48:$B$59)` (0.0985, 0.3598, 0.3674, 0.1742); B16 `='9a_PL_Drivers'!$B$10`; B17 = 10 (typed Rs per record); B18 `=$B$60+$B$61` = 71 (H1FY27 actual main-board IPOs); B24 `=$B$108` = 109; C24 `=B24*(1+$B$7)` = 153.54; D24 `=C24*(1+$B$8)`; E24, F24 same; row 25 appetite factor C25:F25 = 1 (typed).
Projection (D..Q; key row 32 typed text 'Q3FY27'..'Q4FY30'):
- r34 IPOs: **D34 `=($C$24-$B$18)*$B$14/($B$14+$B$15)`**, **E34 `=($C$24-$B$18)*$B$15/($B$14+$B$15)`** (H2FY27 = full-year less H1 actual, split Q3:Q4); F..I `=$D$24*$B$12/13/14/15`; J..M `=$E$24*...`; N..Q `=$F$24*...`.
- r35 `='9_PL_Model'!N62` (BO lakh); r36 `=$B$10*D35/1000`; r37 appetite `=$C$25` (D,E), `$D$25` (F..I), `$E$25` (J..M), `$F$25` (N..Q); r38 `=D34*D36*D37`; r39 `=$B$9`; r40 `=SUMIFS($I$74:$I$89,$D$74:$D$89,D32)`; **r41 `=D38+D39+D40`** (-> P&L).
Calibration (rows 48..61 = Q1FY24..Q2FY27): B `=SUMIFS($C$121:$C$163,$B$121:$B$163,$A48)` (main-board IPOs by quarter key from monthly table), E (BO lakh): E48:E51 typed 882, 962, 1047, 1156; E52..E61 `='9_PL_Model'!{D..M}62`; F (IPO/CA revenue): F48:F51 typed 10, 26, 31, 26; F52..F61 `='9_PL_Model'!{D..M}25`; G `=SUMIFS($I$74:$I$89,$D$74:$D$89,$A48)`; H `=F-G`; I `=B*E/1000`. C63 `=INTERCEPT($H$48:$H$61,$I$48:$I$61)`, C64 `=SLOPE(same)`, C65 RSQ 0.9084, C66 STEYX 7.879.
Demergers rows 74..89: typed D (quarter key), E (holders, count), F (as-of text); G `=$B$16` (CDSL share), H `=$B$17`, **I `=E*G*H/10^7`** (Rs cr).
Hard-coded input ranges: monthly IPO counts rows 121..163 (Apr-23..Oct-26; A month text, B quarter key text, C main-board count, D main-board raised Rs cr, E SME count, F SME raised Rs cr); annual counts B96:B108 (FY14..FY26; B104, B105, B108 used); demerger list E74:E89; E48:F51; C25:F25; B17.

### 3.4 11_Online_Data (-> P&L rows 26 and 62, cols D..Q)

B7 `=('5_CDSL_Share'!C52+'5_CDSL_Share'!D52)/('5_CDSL_Share'!C40+'5_CDSL_Share'!D40)-1` = 0.166687 (industry accounts Mar-26 / Mar-25, CDSL+NSDL); B8 = 0 (typed taper); B9 `=$B$7-$B$8`, B10 `=$B$9-$B$8`, B11 `=$B$10-$B$8`; B12 `=$C$44` (INTERCEPT of E34:E42 on D34:D42) = 3.41028; B13 `=$C$45` (SLOPE) = 0.53682; B14 `='9a_PL_Drivers'!$B$10`.
Projection: r21 growth: D,E `=$B$7`; F..I `=$B$9`; J..M `=$B$10`; N..Q `=$B$11`. **D22 `=('5_CDSL_Share'!C58+'5_CDSL_Share'!D58)*(1+D21)^(1/4)`** (Sep-26 industry accounts = 2,405.9 lakh); E..Q `=r22[-1]*(1+r21)^(1/4)`. r23 net new `=D22-('5_CDSL_Share'!C58+'5_CDSL_Share'!D58)`; E..Q `=r22-r22[-1]`. **r24 `=$B$12+$B$13*r23`** (-> P&L 26). **r25 `=r22*$B$14`** (-> P&L 62).
Calibration rows 34..42 (Q2FY25..Q2FY27): C `='5_CDSL_Share'!C{r}+D{r}` at quarter-end month rows 34, 37, 40, 43, 46, 49, 52, 55, 58; D = net new vs the quarter-end three months earlier; E `='9_PL_Model'!{E..M}26`; F, G, H derived. Hard-coded: B8 only (plus everything from 5_CDSL_Share).

### 3.5 13_Other_Income (-> P&L rows 28, 29, cols D..Q)

Inputs: B7 = 0.05, B8 = 0.10 (typed growth); B9 `=AVERAGE($F$50:$F$53)` = 8.61 (other operating, Q3FY26..Q2FY27); B10 = 1477.51, B11 = 1521.72 (treasury Mar-25, Mar-26, typed); B12 `=35+SUM('9_PL_Model'!I28:K28)` = 86; B13 `=$B$12/AVERAGE($B$10,$B$11)` = 0.057350; B14 = 12.75 (DPS); B15 `=$B$14/'9_PL_Model'!AD50` = 0.58566; B16 = 54.79 (capex net, typed); **B17 `=$B$11+'9_PL_Model'!L47+'9_PL_Model'!M47-$B$14*'9a_PL_Drivers'!$B$31-$B$16/2`** = 1518.85.
History rows 50..53 (Q3FY26..Q2FY27): C (e-CAS) 12.78, 12.08, 14.8, 12.77; D (e-voting) 5.23, 5.58, 6.32, 22 (typed, call-sourced); E `='9_PL_Model'!{J..M}29`; F `=E-C-D`; G `='9_PL_Model'!{J..M}28`. (C46:D49 typed but not in the chain.)
Projection (D..Q): r26 e-CAS D `=$C$50*(1+$B$7)`, E `=$C$51*..`, F `=$C$52*..`, G `=$C$53*..`, H..Q `=r26[-4]*(1+$B$7)`; r27 e-voting same with column D rows 50..53 and $B$8; r28 `=$B$9`; **r29 `=SUM(r26:r28)`** (-> P&L 29); r31 treasury start: D `=$B$17`, E..Q `=r36[-1]`; **r32 `=r31*$B$13/4`** (-> P&L 28); r33 `='9_PL_Model'!N47..` (PAT; D..P only, Q33 absent); r34 dividend: typed 0 except **G34 `='9_PL_Model'!AE47*$B$15`, K34 `='9_PL_Model'!AF47*$B$15`, O34 `='9_PL_Model'!AG47*$B$15`** (Q2FY28, Q2FY29, Q2FY30); r35 `=$B$16/4`; r36 `=r31+r33-r34-r35` (D..P; Q36 absent).

### 3.6 7_FY28_Estimate (pointer sheet; only 3 cells feed the P&L)

B6 `='6_Method2'!G20`; B7 `='6_Method2'!F21`; B11 `='1_Inputs'!F24`. Not in the P&L chain: B5 `='6_Method2'!G13`, B8 `=B5*B6*B7` etc. (FY28 AIC 530.78). Row 21 trended k there is additive: `F21 ='6_Method2'!F21+('6_Method2'!F21-'6_Method2'!E21)` (1.1422), which differs from the P&L's multiplicative `B11*(1+B12)` (1.1432).

### 3.7 6_Method2

Columns C..F = FY23..FY26 holders-average year (G = FY27 to date). Rows: 8..12 `='4_Market_Folios'!G{n}` (opening Mar, Jun, Sep, Dec, closing Mar; D8 = G9 ... E8 = G13, F8 = G17, G8 = G21); r13 `=(0.5*r8+r9+r10+r11+0.5*r12)/4` (C..F); **G13 `=(0.5*G8+G9+0.5*G10)/2`** (to date); r18 `='1_Inputs'!C6..C9` (billed folios; the bill is raised the FY after); r19 `=r18/r13` (m); r20 `='5_CDSL_Share'!C62..C66`; **r21 `=r19/r20` (k)**; values C..F 1.041368, 1.048790, 1.075950, 1.109086. Column D (FY24 holders) is the base of the FY25 bill, so P&L actual k for FY25 quarters = D21, FY26 = E21, FY27 = F21. Back-test block rows 25..49: see section 6.

### 3.8 1_Inputs

Typed: C6..C9 billed folios FY24..FY27 bills = 19.5, 22.76, 33.26, 38.73 (B col = the FY averaged over); B15:E15 FY25 quarterly AIC 77, 81, 81, 87; B16:E16 FY26 114, 115, 113, 114; B14:E14 FY24 63, 63, 64, 65; B17:C17 FY27 H1 128, 129; H27 = 11 (Rs per folio).
Formulas: F14..F16 `=SUM(B:E)`; **F17 `=(B17+C17)*2`** = 514 (H1 x 2, typed 2); B21..B24 `=F14..F17`; C21..C24 `=C6..C9`; D `=$H$27`; E `=C*D`; **F21..F24 `=B-E`** residual (FY24 40.5, FY25 75.64, FY26 90.14, FY27 87.97).

### 3.9 5_CDSL_Share

Rows 5..58 = month-ends Apr-22..Sep-26 (A date, B "FY23".."FY27" typed text, C CDSL BO accounts lakh typed, D NSDL accounts lakh typed, E `=IF(AND(ISNUMBER(C5),ISNUMBER(D5)),C5/(C5+D5),"")`). Missing NSDL: D10 (Sep-22), D30 (May-24), D47 (Oct-25) -> E blank, month dropped from the average. Rows 62..66: `B =COUNTIFS($B$5:$B$58,"FY23",$E$5:$E$58,">0")`, `C =AVERAGEIFS($E$5:$E$58,$B$5:$B$58,"FY23")` (FY23..FY27; months counted 11, 12, 11, 11, 6; FY27 = Apr-Sep only). Shares 0.715915, 0.743977, 0.784301, 0.798677, 0.803155. Simple (not account-weighted) average of monthly shares.

### 3.10 4_Market_Folios

Rows 5..23 = quarter-ends Mar-22..Sep-26 (A typed text "Q4 FY22".."Q2 FY27", B date). C `='2_Company_Holders'!{D..V}5`; D `=SUMIF('3a_Spikes'!$C$6:$C$14,A,'3a_Spikes'!$D$6:$D$14)`; E `=SUMIF('3b_Fills'!$C$5:$C$4259,A,'3b_Fills'!$D$5:$D$4259)`; F `=C-D+E`; **G `=F/10^7`** (crore); H `=COUNT('2_Company_Holders'!{col}7:{col}5575)`.

### 3.11 3a_Spikes, 3b_Fills, 2_Company_Holders

- 2_Company_Holders: row 4 quarter labels C..V = Q3 FY22..Q2 FY27 (20 quarters); row 5 `=SUM(C7:C5575)`; rows 7..5575 = 5,569 listed companies (A name, B ISIN, C..V holder counts; constants, blanks where not reported; ~3,800-5,500 per quarter). Source: shareholder_db_master.xlsx (Jay Bansal export). Raw, units = holders (count).
- 3a_Spikes rows 6..14 (9 rows): C quarter label typed, D `='2_Company_Holders'!{col}{row}` (cell-specific link, e.g. D6 `='2_Company_Holders'!D530`), E,F typed neighbours, G..I rule tests (rule: > 3,00,000 and > 5x both neighbours).
- 3b_Fills rows 5..4259 (4,255 rows): C typed quarter filled; D cell-specific link to the previous-quarter value (e.g. D5 `='2_Company_Holders'!C521`), E typed "carried from", F link to next-quarter value, G flag.

### 3.12 8a_Mkt_Data (rows 6..50 = Sep-15..Sep-26; used rows)

Typed: A label, B quarter-end date, E Nifty 500 close (rows 6..50), D/F other indices (not in chain), G cleaned holders (cr) rows 7..31 (Dec-15..Dec-21, from an older cleaning); G32..G50 `='4_Market_Folios'!G5..G23`. Formulas: L `=G_t/G_{t-1}-1`; O `=E_t/E_{t-1}-1`; R `=E_t/E_{t-4}-1` (from row 10); S `=R_{t-1}` (prior row's R); **AP `=IF(AND(B8>=DATE(2022,3,1),ISNUMBER(L8),ISNUMBER(S8)),L8,"")`, AQ same with S8** (86 reached cells carry the literal DATE(2022,3,1)). P&L actual rows 10..14 read rows 41..50 (Jun-24..Sep-26), columns O, E, S, G, L.

## 4. Order of evaluation and cycles

No circular reference exists (traced). Dependencies that force ordering:
1. 5 -> 6 -> 7 -> 9a (B10 share, B11 k, B15 residual); 4 -> 8a -> 9a (B7, B8 regression) and P&L rows 10-14.
2. P&L row 62 (BO accounts) <- 11!r25 <- 9a!B10 and 5!C58, D58; 12 (row 16) and 10 (row 35) read row 62.
3. P&L N24 <- 12!D19 <- 9a!B24 (nowcast) <- typed 9a B19, B20, B21, B23.
4. **Treasury (sequential)**: 13!r31/r36 roll quarter to quarter; investment income of quarter t = start-of-quarter treasury x B13 / 4, where the start balance of t = end of t-1 = start + PAT(t-1) - dividend - capex/4. PAT(t-1) = P&L row 47 of the prior quarter, which already contains investment income of t-1. So quarters must be computed in order; there is no same-quarter loop. Dividends: Q2FY28 = FY27 PAT (AE47) x 58.566%, Q2FY29 = FY28 PAT (AF47) x payout, Q2FY30 = FY29 PAT (AG47) x payout; Q3-Q4FY27 dividend = 0 (the Rs 12.75 FY26 dividend is netted in B17); no dividend in Q2FY27 projection.
5. 10_IPO_CA / 11_Online_Data / 12_Txn_Charges / 13_Other_Income each read P&L actual columns (D..M) for calibration and P&L row 62 / row 47 for projections; none reads its own P&L output row in the same cell chain.
6. 9a B29/B30 read actual P&L J:M only (rows 38, 31, 46, 45).

## 5. Irregularities and engine traps (numbered)

1. **FY27 AIC 514 vs 515.** AE20 = O20 `='1_Inputs'!B24` (=F17 `=(B17+C17)*2` = 514) but AE23 = SUM(L23:O23) = 128+129+129+129 = 515 (N23, O23 `=$M$23`). Residual 87.97 uses 514. Use row 23 for the P&L, 514 for residual and back-test.
2. Row 23 N,O `=$M$23`: Q3/Q4FY27 AIC equals Q2FY27 by construction (bill booked evenly); P..AA `=r20/4`.
3. Row 17 pattern breaks: FY25/FY26 point to 1_Inputs C7/C8 directly; L,M,N,O point to `9a!B16`; P..AA use block-absolute anchors `$O$15`, `$S$15`, `$W$15` (FY average of the PREVIOUS FY, held only in that FY's Q4 column).
4. Row 21 exponents 1, 2, 3 are typed per FY block (`^2`, `^3`); `(1+9a!B12)^n` is not generic.
5. Row 19: N,O `='1_Inputs'!F24` but P..AA `=9a!B15` (two routes to 87.97; 9a!B15 -> 7!B11 -> 1_Inputs!F24).
6. Rows 36, 37, 39: the lever column on 9a is hard-wired by column block ($B N:O, $C P:S, $D T:W, $E X:AA); base is same quarter last year (r[-4]), so P36 uses actual L36 and N36 uses actual J36. No rule exists for FY31.
7. 9a B41:B43 fixed to H1FY27 vs H1FY26 `(L+M)/(H+I)-1`; will not roll when Q3FY27 becomes actual. Tapers C..E subtract typed 0.05 (B32, B33); other admin held flat (C43 `=B43`, E43 `=D43`).
8. 9a B29, B30 fixed windows J:M (Q3FY26..Q2FY27); do not roll. B30 caches exactly 0.25 (as a ratio of deck tax to PBT).
9. 9a B7:B9 regression fixed to 8a rows 8:50 (19 numeric pairs, quarters Mar-22..Sep-26); a new actual quarter needs the range extended, and a, b, R2 move. A 19-point fit is used for 14 projected quarters.
10. 9a B19..B23 nowcast typed (from the tracker run of 26 Nov 2026); B24 recomputed from them; B22 = (QTD - Muhurat) / regular sessions.
11. 9a B31 shares 20.9 typed (sheet note: `[SOURCE NEEDED]` for the share count).
12. 9a B12 `='6_Method2'!F21/'6_Method2'!E21-1` = last single-year growth in k (3.08%); 3-year version B13 unused. FY28..FY30 k compounds at that rate (1.1432, 1.1784, 1.2147).
13. 7_FY28_Estimate row 21 trended k is additive (`F21+(F21-E21)`), not the P&L's multiplicative growth; B5 uses 6_Method2 G13 `=(0.5*G8+G9+0.5*G10)/2` (different shape to D13:F13).
14. 5_CDSL_Share: ranges fixed to rows 5:58 (Oct-26 absent); share = simple average of monthly shares over months with both depositories (Sep-22, May-24, Oct-25 dropped); FY27 average = 6 months and is held flat for all projected quarters (Sep-26 spot is 80.39%). FY key in column B is typed text.
15. 4_Market_Folios: SUMIF/COUNT ranges fixed (3a C6:C14, 3b C5:C4259, sheet 2 rows 7:5575); a new quarter needs a new column in sheet 2 and a new row 24; quarter keys are typed text "Q4 FY22".
16. 3a/3b: 9 spike rows and 4,255 fill rows are cell-specific links into sheet 2 (e.g. `='2_Company_Holders'!D530`); sorting or inserting rows in sheet 2 breaks them; the fills are generated by a rule that is only described in text, so an engine must regenerate the fill list from raw data (half-yearly filers) or load the cleaned quarter totals (col G) as inputs.
17. 8a G7:G31 typed (older cleaning) and G32+ linked; the Mar-22 regression point uses `L32=G32/G31-1`, mixing a typed Dec-21 base (22.0209) with a cleaned Mar-22 value (24.2872): growth 10.29%.
18. 8a AP/AQ carry the literal `DATE(2022,3,1)`; this is the only date-gated IF in the chain (the others are empty-string guards in 5!E).
19. P&L actual rows 10-14 read fixed 8a rows 41..50 by column; adding an actual quarter needs a new 8a row and a repointed column.
20. 10_IPO_CA fixed windows: seasonality `$B$48:$B$59` (FY24-FY26), regression `$H$48:$H$61`/`$I$48:$I$61` (14 quarters Q1FY24-Q2FY27), monthly SUMIFS `$121:$163`, demerger SUMIFS `$74:$89`, CAGR cells C112/C113 (FY26 vs FY23 / FY22, typed exponents 1/3, 1/4), B24 = B108 (FY26), B18 `=$B$60+$B$61`.
21. 10: D34/E34 = (FY27E count - H1 actual 71) x Q3 or Q4 share / (Q3+Q4 shares): negative if H1 exceeds the annual estimate; FY27E is H1 actual + H2 here.
22. 10: demerger fee uses today's CDSL share `=$B$16` (=9a!B10) for ALL demergers including history, so a change in the share moves the calibrated intercept and slope (coupling 9a!B10 -> 10!G48:G61 -> C63, C64).
23. 10: E48:F51 typed FY24 values (BO 882, 962, 1047, 1156 lakh; revenue 10, 26, 31, 26), E52:F61 link to P&L actuals; quarter keys in row 32 and A48:A61 are typed text; appetite C25:F25 typed 1; demerger holders E74:E89 typed (India Glycols is parent x 2); 10!E8 text mentions an obsolete rule.
24. 11: B7 refs fixed Mar-26/Mar-25 cells (C52, D52, C40, D40); D22/D23 refs fixed Sep-26 cells (C58, D58); calibration rows 34..42 and regression `$E$34:$E$42` fixed (9 quarters); B8 taper typed 0 (E8 text mentions an obsolete 1-point taper); growth applies as `(1+g)^(1/4)` per quarter.
25. 11: projected CDSL accounts use the FY27-to-date average share, so N62 (2,008.2) jumps from Q2FY27 actual 1,934 (+3.8%).
26. 12: Q3FY27 back-solved from the nowcast (D17 `=D18/D16`, D18 `=D19*10/$B$7`); E17, F17, G17 point to absolute calibration cells `$E$31`, `$E$32`, `$E$33`; H17.. compound from D17; B8 fixed window H30:H33; B9 typed `/2`; B7 = 3.5 typed.
27. 13: B9 fixed window F50:F53; e-CAS / e-voting D26:G27 fixed to C50:D53; **B12 `=35+SUM('9_PL_Model'!I28:K28)`** has a typed 35 (Q1FY26 investment income, call p.9) inside a formula; B16 = 54.79 typed; B17 has typed `/2` and depends on L47, M47 and the typed DPS 12.75 x 20.9.
28. 13: row 34 dividends are typed 0 except three cell-specific formulas (G34, K34, O34); Q33 and Q36 do not exist; payout B15 = 12.75 / FY26 EPS (AD50).
29. Treasury is sequential (section 4, item 4); investment income depends on prior-quarter PAT.
30. FY columns: EPS = SUM of quarterly EPS; rows 28, 29 FY only for FY27E+; point links per column (AC=G ... AH=AA) are typed pointers, not shifted formulas; growth rows AC empty.
31. Check rows 33, 42, 49 exist only for D..M; none for estimates or FY.
32. P&L row 10 estimates are typed constants (6 x 3.5%, 8 x 3.0%); the FY30 3.0% is a Tusk assumption beyond management's view (note A66).
33. Notes A66..A73 embed numbers (16.2%, 37%, -1.8%, -0.5%) as text; they do not update.
34. Actual-quarter P&L lines (rows 23-27, 36-39, 41, 46, 48, 62, 32) are typed deck-rounded integers (Rs cr); parity for actuals = constants. FY25/FY26 investment/ex-investment split (rows 28/29) is blank (disclosed from Q2FY26 only).
35. Row 38 base is operating revenue (row 31, excludes other income), not total income.
36. ROUND: none anywhere. IF branches by period: none in the P&L rows; only the AP/AQ date gate and the 5!E blank-guard (items 18, 14). `fullCalcOnLoad=1` (workbook recalculates on open); no iterative calculation.

Count: 36 items. Five most important for the engine: item 1 (FY27 AIC 514 vs 515), item 22/20 (calibration coupling and fixed windows in 10/11/12/13 and 9a B7:B9, B29:B30, B41:B43 that will not roll), item 29/4 (sequential treasury), item 16 (3a/3b cell-specific fills), item 12/13 (k trend definition: multiplicative in P&L, additive in sheet 7).

## 6. AIC back-tests

Naming (reversal, keep a mapping in code): workbook "Method 2" (sheet 6) = market holders x CDSL share x k = **dashboard "method 1" = `AIC_method2_backtest.csv`**; the BO-accounts method = **dashboard "method 2" = `AIC_method1_backtest.csv`**.

### 6.1 Holders method (workbook sheet 6; CSV `AIC_method2_backtest.csv`, 242 rows: input 46, derived 44, backtest 128, nowcast 24; columns section, item, period, value, formula / arithmetic, source)

Workbook cells: avg holders `6_Method2!C13:F13`; m `C19:F19`; share `C20:G20`; k `C21:F21`; walk-forward rows 27..39 (C = FY25 bill, D = FY26 bill, E = FY27 bill): C27 `=D13` (avg holders FY t), C28 `=D20`, C29 `=C21` (k from FY t-1), **C30 `=C27*C28*C29`** predicted folios (22.5989, 32.4204, 37.5729), C31 actual `=D18`, **C32 `=C30/C31-1`** (-0.0071, -0.0252, -0.0299), C33 MAE 0.0207; C34 `=C30*'1_Inputs'!$H$27`, C35 `='1_Inputs'!F21` (residual from previous bill year), C36 `=C34+C35`, C37 `='1_Inputs'!B22` (reported AIC; FY27 = H1 x 2 = 514), **C38 `=C36/C37-1`** (-0.1132, -0.0521, -0.0205), C39 MAE 0.0619. Variants rows 44..49: (a) last m, (b) m trend `holders x (2*m(t-1) - m(t-2))`, (c) chosen.
CSV fields: the headline back-test = items `total|b_sebi c_share_x_k: ...` (folio error -0.007077, -0.025243, -0.029876 for bill FY25/26/27; AIC error -0.113226, -0.052051, -0.020541; FY28 nowcast folios 40.255016, AIC 530.775174). Matches 6_Method2 C30:E32 and C38:E38 (checked). Other variants in the CSV: `total` vs `retail<=2L` universes, `a_qavg` (mean of four quarter-ends) vs `b_sebi` (`(0.5*prevMar+Jun+Sep+Dec+0.5*Mar)/4`), rules `a_last_m`, `b_trend_m`, `c_share_x_k`.
Inputs the engine needs: quarter-end holders (cr), total series = 4_Market_Folios col G (CSV `input` rows 'market holders total, quarter-end (cr)', Mar-2022..Sep-2026; the retail<=2L series exists ONLY in the CSV, not in the workbook), billed folios (1_Inputs C6:C9; CSV input rows FY23..FY26), reported AIC (1_Inputs F14:F17; FY24..FY27), CDSL share FY average (5_CDSL_Share C62:C66; CSV `derived` rows, note: share needs NSDL accounts, which are not in the BO CSV), residual `reported AIC - billed x 11` (1_Inputs F21:F24).
**Trended-k back-test (-1.8%, -0.5%)**: no oracle cell and not in the CSV (the CSV `b_trend_m` is a trend in m, errors -3.4%/+2.4%). Definition that reproduces the text of 9_PL_Model!A71: predicted bill(t) = holders_avg(t-1) x share(t-1) x k_prev x (k_prev/k_prevprev), where k_prev and k_prevprev are 6_Method2 row 21 for the two years before; FY26 bill = `E13*E20*D21*(D21/C21)` = 32.6515 vs 33.26 = **-1.830%**; FY27 bill = `F13*F20*E21*(E21/D21)` = 38.5459 vs 38.73 = **-0.475%** (rounds to -0.5%). Verified from the dump.

### 6.2 BO-accounts method (dashboard method 2; CSV `AIC_method1_backtest.csv`, 122 rows: input 64, monthly 22, quarter-end 22, nowcast 14; columns section, item, value, source / formula)

No sheet in the workbook computes it. Inputs are all in the CSV (`input` rows): monthly CDSL BO accounts (lakh) Mar-22..Oct-26 (56 rows; 5_CDSL_Share col C has Apr-22..Sep-26 only, so Mar-22 = 630.0 and Oct-26 = 1962.61235 exist only in the CSV and in CDSL_BO_accounts_monthly.csv), billed folios FY24..FY27 bills (= 1_Inputs C6:C9), reported AIC FY24..FY27 (= 1_Inputs F14:F17, FY27 = 514).
Definitions, all reproduced exactly from the CSV inputs by an independent check (values below match the CSV to the printed precision):
- Monthly basis, FY t average: `(0.5*Mar_{t-1} + 11 month-ends Apr..Feb + 0.5*Mar_t)/12` -> FY23..FY26 = 732.25, 970.3284, 1359.1377, 1658.8278 lakh. Quarter-end basis: mean of Jun, Sep, Dec, Mar -> 757.0, 1011.8029, 1405.8785, 1691.7302.
- k(t) = billed(bill t+1) x 100 / avg(t) (folios per account; folios cr, accounts lakh) -> 2.663, 2.3456, 2.4471, 2.3348 (monthly); 2.576, 2.2494, 2.3658, 2.2894 (quarter-end).
- Prediction for bill B (FY25..FY27) = avg(B-1) x k_rule / 100: `a_last` k_rule = k(B-2) (last k); `b_mean` = mean of all k known before B (FY26: mean(2.663, 2.3456) = 2.5043; FY27: 2.4853); `c_trend` = 2 x k(B-2) - k(B-3) (FY26: 2.0282; FY27: 2.5487).
- AIC prediction = predicted folios x 11 + residual of the previous bill year; error = pred / reported - 1.
- Monthly a_last errors: folios +13.5%, -4.1%, +4.8% (FY25, FY26, FY27 bills); AIC -0.4%, -6.5%, +4.4% (FY27 reported = H1 x 2 = 514). b_mean FY26/FY27 folios +2.3%/+6.4%; c_trend -17.1%/+9.2%. (The inventory note that c_trend was "not a simple 2k(t-1)-k(t-2)" was wrong: it is exactly that.)
- Nowcast FY28: FY27 to-date average `(0.5*Mar-26 + Apr..Sep-26 + 0.5*Oct-26)/7` = 1875.2192 lakh; flat variant carries Oct-26 (1962.61) to Mar-27 -> 1911.633 (ASSUMPTION row in the CSV). a_last k = 2.3348: folios 43.782 (to date) / 44.632 (flat), AIC 569.57 / 578.93 (residual FY27 87.97).
Ambiguity: two bases (monthly vs quarter-end) with different errors; the spec/UI numbers are the monthly basis.
