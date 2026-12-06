# CDSL "Consolidated P&L" and "Valuation" tabs vs the wealth dashboard's Consol P&L / Valuation: format spec and gap list

Date: 5 Dec 2026. Read-only research. Nothing in `exchangesdash-cdsl` was edited. Its working tree has uncommitted edits to
`dashboard/js/35-cdsl.js` and `tests/test_cdsl_view.py`. This report reads that working copy, which matches the live site.

Screenshots (same folder):
- `wealth_nuvama_consol_pnl_annual.jpg`: Nuvama Consol P&L, Annual view (1440 px)
- `wealth_nuvama_consol_pnl_quarterly.jpg`: Nuvama Consol P&L, Quarterly view
- `wealth_nuvama_valuation_bands.jpg`: Nuvama revenue-mix table and the start of the bands section (period buttons, Mcap / TTM sales chart, level strip)
- `wealth_nuvama_valuation_target_price.jpg`: the Mcap / AUM chart, then Target price with its Settings panel
- `cdsl_pl_now_quarterly.jpg`, `cdsl_valuation_now.jpg`: the CDSL tabs as they are now

---

## 0. Where the wealth source is

- **The live site is built from `/Users/abhishekbiyani/Documents/Wealth Dashboard - Final/web`.** It is a Next.js 14 app with Tailwind and react-chartjs-2. Its git remote is `abiyani-tools/wealth-dashboard` and `web/vercel.json` sets region bom1. The last commit is 4908604 (4 Dec 2026, "Target price: SD levels…"), and the live pages match this code line for line.
- `/Users/abhishekbiyani/Documents/Tusk Claude/wealth/wealth-management` is a different Vite + React app (remote `kshitij9111/wealth-management`). It is not the live site. Note: its `.git/config` remote URL has a GitHub personal access token in plain text, which should be rotated.

Files to copy from (all paths relative to `web/src/`):

| Piece | File | Notes |
|---|---|---|
| Nuvama P&L page (Annual and Quarterly toggle, quarterly table, line list) | `app/(dash)/nuvama/consol/pnl/page.tsx` | `LINES`, the `NO_GROWTH` set, the quarterly `<table>` with YoY sub-rows |
| 360 ONE P&L page (Annual only) | `app/(dash)/consol/pnl/page.tsx` + `lib/wm/consolPnl.ts` (`buildConsolPnl`, `PnlLine`) | |
| Annual P&L table | `components/valuation/ConsolPnlTable.tsx` | Columns, group rows, growth colouring |
| Growth maths | `lib/wm/segmentPat.ts` → `growth()`, `cagr()`, `fyShift()` | |
| Number formats | `lib/format.ts` → `cr`, `pct`, `isWholeKey`, `change`, `signed`, `periodLabel` | |
| Page header | `components/shell/PageHeader.tsx`, `components/shell/Page.tsx`, `components/nuvama/NPage.tsx` | |
| Section card, Tag, Info | `components/ui/Section.tsx` | |
| Hover-source number | `components/ui/Num.tsx` | |
| Design tokens | `app/globals.css` (`:root`, `.th .td .num .label-cond .section-bar .cell-fav .cell-unfav .memo`), `tailwind.config.ts` | |
| Segment PAT and growth | `components/valuation/SegmentPatTable.tsx` | |
| 360 ONE SOTP | `components/valuation/ValuationClient.tsx` | |
| Nuvama SOTP, revenue-mix P/E tables, PAT check | `components/nuvama/SotpValuation.tsx` (`part="main"` / `"check"`) | |
| Bands section (3 charts and the valuation tables) | `components/valuation/McapSalesBand.tsx` (360 ONE), `components/nuvama/NuvamaBands.tsx` | |
| Band chart | `components/charts/BandChart.tsx` | |
| Level strip and collapsed notes | `components/valuation/BandParts.tsx` (`BandLevels`, `Notes`) | |
| Target price (weights, SD levels, Settings) | `components/valuation/TargetPrice.tsx` (`TargetPrice`, `SotpBridge`, `usePublishSotp`, `weighted`) | |
| Save as default | `components/valuation/SaveDefault.tsx` → Supabase `public.valuation_defaults` | |
| Valuation pages | `app/(dash)/nuvama/consol/valuation/page.tsx`, `app/(dash)/consol/valuation/page.tsx` | |

The CDSL dashboard is vanilla JS that writes HTML strings (`rxPanel`, `rxTable`, `rxSeg`, `rxChart` in `00-core.js`). Nothing can be imported from the wealth app. Each piece has to be ported as a JS string builder, plus CSS scoped under `.cdsl-*` in `dashboard/cdsl.css`.

---

## 1. Shared visual language of the wealth pages (exact values)

Measured live with `getComputedStyle` and checked against `globals.css`:

| Element | Wealth value |
|---|---|
| Page background | `--page #f7f7f5`; cards `#ffffff`; text `--ink #16181d`; muted `#62656d`; rule `#e2e2de` |
| Fonts | IBM Plex Sans for body and cells; IBM Plex Sans Condensed for headers, labels and section bars. Both are already loaded in exchangesdash `style.css` (`--font-body`, `--font-display`) |
| Corner radius | 0 everywhere |
| Section card (`Section`) | `border: 1px solid #e31b23`, white background. Title bar `.section-bar` is `#e31b23` with white text, condensed, uppercase, 12 px, weight 600, `tracking-wide`, padding 8 px 12 px. The title is followed by a sub-title in sans, normal case, weight 400, white (e.g. "₹ Cr · actuals from the Data Book · estimates labelled") |
| Table header `.th` | Background `#050505`, white, condensed, uppercase, 11 px, weight 500, `tracking-wide`, padding 6 px, nowrap |
| Estimate column header | Same, with background `#3a3f4a` |
| Cell `.td` | 13 px sans, padding 6 px, `border-bottom: 1px solid #e2e2de`, tabular numbers, nowrap. `.num` aligns right |
| Estimate cells | Background `--forecast #e8f0fb` (light blue) |
| First column | Sticky (`sticky left-0 bg-card`), labels wrap (`!whitespace-normal`) |
| Group / sub-header row, Annual table | Full-width `<td>`, background `#efefec`, condensed, 12 px, weight 600, uppercase, `tracking-wider`, padding 6 px 12 px |
| Group / sub-header row, Quarterly table | Full-width black `.th` row (`<td colSpan class="th text-left">`) |
| Total rows (`strong`) | `font-semibold` on the whole row |
| Ratio / memo rows (`memo`) | `.memo` = italic, muted `#62656d` |
| Growth cells | Text colour only: positive `--fav-fg #08711e`, negative `--unfav-fg #a30c15`, muted when null or a memo row. Not filled |
| Upside-vs-CMP cells (valuation) | Filled chips: `.cell-fav` (bg `#c6efce`, fg `#08711e`, semibold) and `.cell-unfav` (bg `#ffc7ce`, fg `#a30c15`, semibold) |
| Segmented toggles (Annual / Quarterly, band period) | `inline-flex border-b-[3px] border-accent bg-thead`: a black strip with a 3 px red underline. The active item is `bg-accent` red with white text; the others are white text with `hover:bg-white/10`. `.label-cond` = condensed, uppercase, 11 px, weight 500, `tracking-wider`, padding 10 px 16 px (period buttons: 6 px 12 px) |
| Tags (`Tag`) | Small outlined box: 1 px border, condensed, 10 px, uppercase, `tracking-wider`. Tones: muted (grey) "Actual", info (`#2b5cc8`) "Estimate", accent (red) "Derived · cross-check", known (amber) |
| Footnote | `border-t border-rule px-3 py-2 text-[11px] leading-snug text-muted`, inside the section card |
| Hover sources | Every number is a `<Num>`: `title` = the source, dotted underline on hover |
| Page header (`PageHeader`) | White strip with `border-b`. Left: `<h1>` 18 px, weight 600, e.g. "Consol P&L · Nuvama". Right: the period chip (last actual quarter, condensed semibold, "Q2 FY27"), then a "\|" rule, then "Last updated: 17 Nov 2026 (Data Book Q2 FY27)" (condensed), a green dot `#2e9d55` (8 px), and a red "REPORT" button (disabled) |
| Content padding | `p-4 lg:p-6`, sections stacked with `gap-5` (20 px) |

CDSL now uses the exchangesdash "rx" language: `.rx-table` with **grey** uppercase headers on white (`--rx-muted`, `--font-display` 11 px, weight 600), 12.5 px cells, padding 5 px 10 px, `rxPanel` cards with a light rule, `rxSeg` pill toggles, and `rxChip` Actual / Estimate pills in a second header row. To match the wealth pages, a scoped CSS block is needed, e.g. `.cdsl-w` (port of the `.th .td .num .section-bar .cell-fav .cell-unfav .memo` rules, the `#3a3f4a` and `#e8f0fb` estimate colours, the black-and-red segmented toggle). Apply it only inside the two tabs so the other five tabs are untouched.

---

## 2. Consolidated P&L

### 2.1 Wealth format: order of the page

1. **Page header**: "Consol P&L · Nuvama" / "Consol P&L · 360 ONE"; period chip = last actual quarter (Q2 FY27); "Last updated: <upload date> (Data Book Q2 FY27)"; green dot; REPORT button.
2. **Toggle row (Nuvama only; 360 ONE has none)**: black-and-red segmented `ANNUAL | QUARTERLY`. It is a link to `?view=q`; Annual is the default. To its right, one muted `text-xs` line: "Actuals: Nuvama Data Book. Estimates [ESTIMATE tag]: default levers (change them on the Consol Predictor)…" plus one sentence on basis.
3. Optional blue `Info` banner `[SOURCE NEEDED: …]` when forecast inputs are missing.
4. **Section "Consolidated P&L"**, sub-title "₹ Cr · actuals from the Data Book · estimates labelled", holding the Annual table (§2.2). In the quarterly view the section is "Consolidated P&L · quarterly" with sub-title "₹ Cr · grey columns are estimates" (§2.3).
5. **Footnote inside the card**: [ACTUAL tag] years and sources; [ESTIMATE tag] years and how they are built; growth rules ("YoY and 3- / 5-year CAGRs to FY26 (the 5-year CAGR runs from FY21), and the FY26–28E CAGR; blank when either end is missing or a loss, and for ratios, one-offs and residual lines. Hover any number for its source.").
6. **Nuvama only: a "Ties" paragraph under the card** (`max-w-5xl text-xs text-muted`): which totals tie to which reported lines.

There are no KPI cards and no charts on either wealth P&L page.

### 2.2 Annual table (`ConsolPnlTable.tsx`)

Columns, in order:

`₹ CR` (sticky) | FY22 FY23 FY24 FY25 FY26 (actual) | `YOY (FY26)` | `3-YEAR CAGR` | `5-YEAR CAGR` | FY27E FY28E (360 ONE: FY29E as well), with header background `#3a3f4a` and cells `#e8f0fb` | `FY26–28E CAGR` (360 ONE: `FY26–29E CAGR`)

- Header labels: actual years are bare ("FY26"); estimate years carry the suffix "E" ("FY27E"). There is no separate Actual / Estimate chip row.
- Growth, from `growth()`:
  - YoY = FY26 / FY25 − 1
  - 3-year CAGR = (FY26 / FY23)^(1/3) − 1
  - 5-year CAGR = (FY26 / FY21)^(1/5) − 1, so **FY21 is read but not shown**
  - Forward CAGR = (last estimate / FY26)^(1/n) − 1
  - The result is null when either end is missing or ≤ 0. It is printed `+17.5%` / `−19.2%` (U+2212 minus, 1 dp, no space before %) and "—" when null.
  - Colour: green `#08711e` if > 0, red `#a30c15` if < 0, muted if null or the row is a memo.
  - Rows flagged `noGrowth` (ratios, one-offs, residuals, NCI, corporate) show a muted "—" in all four growth columns.
- Values, from `lib/format.ts`:
  - Revenue, cost, PBT, tax, PAT (keys matching `^(rev|cost|opb|pbt|tax|pat|pat_pre)`) are **whole ₹ Cr** with Indian grouping (`1,322`; `4,74,159`).
  - Other income, associates, NCI, exceptional items and net worth keep **2 dp** (`137.21`, `-117.10`).
  - Ratios are `pct(v,1)`, e.g. `55.7%`, and the row is a memo (italic muted).
  - Negatives in value cells use the Intl hyphen-minus (`-8`, `-33`); only growth columns use U+2212.
  - A value that rounds to 0 prints `0`, never `-0`. A blank prints "—".
- Rows: a group header, then segment lines (plain), then a total (bold). Ratios sit straight under their total as an italic muted memo.

Nuvama rows:
- **REVENUE**: Nuvama Wealth, Nuvama Private, Asset Services, Capital Markets, Asset Management (Ind-AS…), Corporate & eliminations; **Total revenue**
- **COSTS**: the four segment cost lines, then Unallocated (memo); **Total operating costs**
- **PROFIT**: segment operating PBT ×5; **Operating PBT**; Cost-to-income
- **BELOW OPERATING PBT**: Tax; Effective tax rate; Share of associates; NCI line; **PAT before exceptional items**; Exceptional items, net of tax (memo); **Reported PAT**; PAT margin (pre-exceptional)
- **BALANCE SHEET (ACTUALS ONLY)**: Closing net worth, ROE (estimates blank)

360 ONE rows:
- **REVENUE FROM OPERATIONS**: WM, AM, **Revenue from operations**
- **COSTS**: WM, AM, **Total costs**, Cost to income
- **PROFIT**: Operating PBT WM, Operating PBT AM, **Operating PBT**; Other income / treasury (2 dp); Exceptional items (memo); **PBT**; **PAT**; Tax; Effective tax rate; PAT before exceptional items (memo); PAT margin

There is no EPS row on either wealth P&L.

### 2.3 Quarterly table (Nuvama page, inline in `page.tsx`)

- **Columns**: `₹ CR` (sticky) | the last six actual quarters (`shiftQuarter(last, -5..0)`, e.g. Q1 FY26 … Q2 FY27) | every forecast quarter (Q3 FY27E … Q4 FY28E). Estimate headers have background `#3a3f4a` and the suffix "E" ("Q3 FY27E"); estimate cells are `#e8f0fb`. There are no growth or CAGR columns.
- **Group headers**: full-width black `.th` rows (REVENUE, OPERATING COSTS, OPERATING PBT BY SEGMENT, BELOW OPERATING PBT, BALANCE SHEET).
- **YoY sub-row**: after each `yoy: true` line (Total revenue, Operating PBT, PAT before exceptional items) there is a memo row labelled "YoY". It is indented `pl-6`, `text-xs`, muted italic, and shows the value vs the same quarter a year earlier, e.g. `+15.4%`. The sign is shown; the text is muted, not coloured.
- **Values**: same formats as Annual (`cr` whole / 2 dp, `pct` 1 dp).

### 2.4 CDSL tab now (`cdslVBuildPl`, `CDSL_V_PL_ROWS`, `cdslVTable` in `35-cdsl.js`)

1. A **runbar** ("As of 4 Dec 2026 · Published run… · Engine b8bf… · ACTUAL ESTIMATE SCENARIO chips"), an **Inputs** button, and a **Cost mode** toggle (Driver model v2 / Workbook).
2. A **KPI strip** of four cards: FY27–FY30 PAT, YoY and EPS.
3. **Panel "Consolidated P&L"**:
   - The toggle reads `Quarterly | Annual`, with Quarterly selected by default.
   - A "Download CSV" button.
   - Columns: Quarterly = all 24 quarters, Q1 FY25 … Q4 FY30. Annual = FY25 … FY30.
   - A second header row of Actual / Estimate chips. FY27 is tagged Estimate and its header has no "E" suffix.
   - All ₹ values are 1 dp (`287.0`). Percentages are `57.9 %` (with a space), and negatives use a hyphen (`-13.5 %`).
   - Sections are muted small-caps text rows, not shaded bands.
   - With a scenario open, a changed row expands into Base, Scenario and Δ lines.
4. **Section "Other revenue lines"**: a table of online data and investment income, plus the chart "Online data: fitted vs actual" (bars and a line).

CDSL already has quarterly estimates for every line (Q3 FY27 to Q4 FY30), so a quarterly view in the wealth format is fully fillable.

### 2.5 Row mapping: wealth rows → CDSL model lines (9_PL_Model row numbers)

Recommended layout, following 360 ONE's ("Revenue from operations", then other income below operating PBT). CDSL's other income is mostly treasury, like 360 ONE's.

| Wealth row (group) | CDSL line | Row | Format | Notes |
|---|---|---|---|---|
| **REVENUE FROM OPERATIONS** (group) | | | | |
| segment revenue 1 | AIC | 23 | whole ₹ Cr | |
| segment revenue 2 | Transaction charges | 24 | whole | |
| segment revenue 3 | IPO / corporate action income | 25 | whole | |
| segment revenue 4 | Online data charges (KYC, CVL) | 26 | whole | |
| *(optional)* CAS / e-voting / other operating | other income ex-investment | 29 | whole | FY25 and FY26 not split in the run (blank). This is "operating" in substance; see Decision D4 |
| **Revenue from operations** (strong) | Operating revenue | 31 | whole | The CDSL label "Operating revenue (AIC + transaction + IPO / CA + online data)" becomes the plain wealth label |
| **COSTS** (group) | | | | |
| cost lines | Employee cost / IT cost / SEBI / IPF / Other admin | 36 / 37 / 38 / 39 | whole | CDSL costs are by nature, not by segment. The rows keep CDSL's own names |
| **Total costs** (strong) | Total expenses (excl. tax) | 40 | whole | |
| Cost to income (memo %) | Expenses ÷ total income | 55 | 1 dp % | Wealth divides by revenue from operations. Row 55 divides by **total** income. Either relabel it "Costs ÷ total income" or compute 40 ÷ 31 (display arithmetic) |
| **PROFIT** (group) | | | | |
| **Operating PBT** (strong) | none | 31 − 40 | whole | **No model line.** Display arithmetic, or ask the engine to publish it |
| Other income / treasury (2 dp) | Other income, incl. investment income | 27 | 2 dp | Optionally split into investment income (28) and ex-investment (29) as memo sub-rows: estimates and the last 5 quarters only |
| Exceptional items | none | | | CDSL has no exceptional line. Drop it |
| **PBT** (strong) | Profit before tax | 45 | whole | |
| Tax | Tax | 46 | whole | |
| Effective tax rate (memo %) | none | 46 ÷ 45 | 1 dp % | Display arithmetic. The estimate rate is the `tax_rate` lever |
| **PAT** (strong) | Net profit (PAT) | 47 | whole | |
| PAT margin (memo %) | PAT margin | 54 | 1 dp % | Check its denominator (total income) against the wealth denominator (revenue from operations) |
| *(CDSL extra)* EPS, ₹ | EPS | 50 | 2 dp | Not in the wealth P&L, but AB asked for EPS. Keep it as a strong row after PAT, with growth columns |
| *(CDSL extra)* PBT margin | PBT margin | 53 | 1 dp % memo | Optional |
| Associates, NCI, Corporate & elims, Balance sheet (net worth, ROE) | none | | | Drop them. Net worth and ROE are not in the run |
| Segment PBT lines | none | | | CDSL does not report or model PBT by revenue stream |
| CDSL "Check: … less reported" rows (33, 42, 49), "Reported … (deck)" rows (32, 41, 48) | not in wealth | | | Move them to the footnote ("check rows are zero for every reported quarter"), or keep them as memo rows in the quarterly view only |
| CDSL "Total income growth / AIC growth / PAT growth YoY" rows (56–58) | replaced | | | The wealth format puts growth in the YoY / CAGR columns (annual) and in YoY sub-rows (quarterly). Drop these rows |
| CDSL "Total income" (30) | | 30 | whole | Wealth has no total income row (360 ONE goes operating PBT + other income = PBT). Keep it only as a memo if wanted |
| CDSL driver "BO accounts, lakh" (62) | none | | 0 dp | Drop it, or put it in a memo group "Driver" |

### 2.6 Column gap (annual)

| Wealth column | Data CDSL has |
|---|---|
| FY22, FY23, FY24 actual | **Not in the run.** The published run starts at Q1 FY25, and the annual note says "FY24 is not in the run". Quarterly results PDFs for Q1 FY23 onward are in `brokersdashboard-cdsl/data/raw/cdsl/` (Results and InvestorPPT), so FY23 and FY24 can be extracted; FY22 and FY21 cannot. `valuation.json` already carries quarterly PAT from Q1 FY23 (the TTM PAT table), so FY23 and FY24 **PAT** sums exist today |
| FY25, FY26 actual | Published (rows above) |
| YoY (FY26) | Computable (FY26 / FY25) |
| 3-year CAGR (FY23→FY26) | Needs FY23. PAT can use valuation.json now; revenue and cost lines need extraction |
| 5-year CAGR (FY21→FY26) | Needs FY21. **No FY21 or FY22 filings on file** |
| FY27E … FY30E (estimate, shaded) | Published. FY27 = Q1–Q2 actual + Q3–Q4 estimate, like Nuvama's FY27E. Show it as "FY27E" |
| Forward CAGR | FY26 → FY30E (four years) or FY26 → FY28E to match Nuvama; see Decision D3 |

### 2.7 Changes the coder must make (P&L)

1. Replace `cdslVTable` for this tab with a port of `ConsolPnlTable`:
   - one header row, with no chip row;
   - estimate headers on `#3a3f4a` with the "E" suffix, and estimate cells on `#e8f0fb`;
   - the four growth columns, with `growth()` and `cagr()` ported (null when either end ≤ 0);
   - group rows as `#efefec` bands;
   - `strong` and `memo` row classes;
   - a sticky first column.
2. Number formats: whole ₹ Cr for revenue, cost, PBT, tax and PAT; 2 dp for other income; 2 dp for EPS; ratios `55.7%` with no space; growth `+17.5%` / `−19.2%`. CDSL's `cdslVPct` adds a space and uses a hyphen, so it needs a new helper.
3. Toggle: change `rxSeg` Quarterly | Annual (Quarterly default) to the wealth black-and-red segment `ANNUAL | QUARTERLY`, with **Annual as the default**.
4. Quarterly view: show the last 6 reported quarters (Q1 FY26–Q2 FY27) and every estimate quarter (Q3 FY27E–Q4 FY30E, 14 columns). Use black `.th` group rows and YoY memo sub-rows under Revenue from operations, Operating PBT, PBT / PAT and EPS. YoY of Q1 FY26 needs Q1 FY25, which is in the run.
5. Put the section in a red-bar card titled "Consolidated P&L" with the sub-title "₹ Cr · actuals from CDSL's filed results · estimates labelled". Add the in-card footnote with Actual and Estimate tags, the sources (published run, 9_PL_Model rows, engine version), the growth rules and "Hover any number for its source". Give each number a `title` with its 9_PL_Model row, or the filing for actuals.
6. Remove the KPI strip and the "Other revenue lines" section (online data table and fitted-vs-actual chart) from this tab. They could move to the CAS tab or a new "Online data" block; see D5. Keep Download CSV only if AB wants it (wealth has none).
7. Runbar, cost-mode toggle, Inputs drawer and the scenario Base / Scenario / Δ rows have no wealth equivalent; see D6.
8. Header: the shell shows "CDSL model: consolidated P&L", the chip "Q3 FY27" (the first estimate quarter, from `cdslVMeta`) and "Last Updated: 4 Dec 2026". The wealth header shows the **last actual** quarter (Q2 FY27). To match, change `cdslVMeta().quarter` to the last reported quarter, and the title to "Consol P&L · CDSL" (`registerBrokerView.titles`). The shell header is shared, so this is optional.

---

## 3. Valuation

### 3.1 Wealth format: order of the page

**Nuvama** (`nuvama/consol/valuation`):
1. Intro line, plus "Reset inputs to default" and "Save as default" (the save is server-wide).
2. **Segment PAT and growth**, with the same columns as the Annual P&L:
   - Segment | FY22–FY26 PAT | YoY | 3Y | 5Y | FY27E–FY28E PAT (shaded) | forward CAGR
   - Small grey tags after labels ("allocation", "Ind-AS")
   - Σ segments; total consolidated PAT before exceptional items; exceptional items (memo); reported PAT
   - Values are whole ₹ Cr
3. **Sum of the parts · FY28E** (model 'SOTP' sheet layout):
   - Segment | FY28E PAT | Bear / Base / Bull P/E (editable inputs; header cells on bear `#f4b0b0`, base `#ffe38a`, bull `#b4dca2`) | Bear / Base / Bull value
   - Total equity value; value per share; upside vs CMP; implied P/E
   - Black "DISCOUNTED" sub-header; per-share value discounted twice; discounted upside
   - Input strip underneath: CMP, shares, bear×, bull×, two discount rates
4. Nuvama Wealth and Nuvama Private **revenue mix and P/E** tables (stream share by year × stream P/E → segment P/E). These are specific to Nuvama.
5. **Mcap / TTM sales, P/E and Mcap / AUM bands** (one red-bar card):
   - Tags: DERIVED · CROSS-CHECK, NOT A RECOMMENDATION, INPUTS: ACTUALS, SHARES: ASSUMPTION.
   - Period segment 3M 6M 1Y 2Y **3Y** (default), black and red, "Period for all three charts — it sets each band's mean and SD…".
   - Three stacked charts, each with:
     - a `label-cond` h3 title;
     - a `BandChart` (260 px);
     - a `BandLevels` strip (−2 SD, −1 SD, **Mean**, +1 SD, +2 SD as a 5-column `dl`, 12 px);
     - collapsed `Notes` ("▸ SHOW NOTES", red, 10 px).
   - The three charts are (1) Mcap / TTM sales (x), (2) Trailing P/E, market cap ÷ TTM PAT before exceptional items (x), (3) Mcap / fee-earning AUM (%).
6. **Target price** (inside the same card, `TargetPrice.tsx`). Red bar: "Target price · ₹ per share · vs CMP ₹1,854.00 (Yahoo Finance close 3 Dec)". Two columns:
   - **Left table**:
     - Columns: Method | Weight (editable %) | Bear / Base / Bull. Headers show the SD level under each case ("−1 SD / Mean / +1 SD").
     - Rows: SOTP (own P/E cases), P/E, Mcap / Sales, Mcap / AUM. Each has an ⓘ tooltip with the arithmetic and a sub-line such as "−1 SD / Mean / +1 SD · 23.3 / 26.5 / 29.6x".
     - Each case cell is a bold right-aligned ₹ / share over a bordered upside chip (cell-fav or cell-unfav).
     - A **Weighted average** row (`border-t-2 border-ink`); the weight total is green at 100%, red otherwise.
   - **Right "Settings" panel**:
     - SD levels by method: Apply to (company / all companies), then Base select (−2 … +2 SD) and Bear / Bull spread (± 0.5 … 2 SD) per method.
     - Band period buttons.
     - SOTP note.
     - Weights: Reset weights, then "Save as default" (Supabase).
   - Footnote with Derived and Not a recommendation tags.
7. **PAT check · Tusk model vs live forecast**: Segment | FY27E model | FY27E live | Live vs model | FY28E …. Deltas are cell-fav / cell-unfav, with an Estimate tag and an explanation.

**360 ONE** (`consol/valuation`) has the same order: Segment PAT and growth → Sum-of-the-parts (ValuationClient) → Bands, with Target price inside the bands card → PAT check. Differences from Nuvama:
- The SOTP has a PAT-basis toggle (Tusk model / Live) and year buttons. Its rows are segments value, warrant cash, equity, shares input, discount input, per-share discounted rows, vs CMP, implied P/E, and memo rows.
- Under the Target price there are two more tables:
  - "Valuation = (latest TTM sales × multiple + warrant cash) ÷ diluted shares": Case | Multiple | Mcap ₹ Cr | ₹ / share | vs CMP.
  - "Inputs": TTM sales and its four quarters, carry memo, shares basic / diluted, warrant cash, CMP, mcap today, Mcap / TTM sales today.
- A `<details>` block "Sources · quarterly sales and share-count history".

**BandChart** (`components/charts/BandChart.tsx`), a Chart.js line chart:
- The series is ink `#16181d`, 1.6 px, with no points.
- "Average" is a solid blue line (`BLUE` from WmChart).
- ±1 SD lines are `#7a7d85`, dash [5,4]; ±2 SD lines are `#b8bbc2`, dash [2,3]. **Lines only, no fill.**
- Legend at the bottom, 11 px boxes.
- x labels "30 May 25", at most 8 ticks, no x grid.
- y ticks are `26.5x` or `28.62%`.
- Tooltip: date title; "P/E (TTM): 26.5x (avg …, SD …)"; footer with the day's inputs (close × shares = mcap ÷ TTM …) and the source.

### 3.2 CDSL tab now (`cdslVBuildVal`, `cdslVDrawVal`)

1. Runbar and cost-mode toggle (as on the P&L).
2. KPI strip: Latest close; TTM P/E; Forward P/E FY27E and FY28E; 3Y mean P/E.
3. **Panel "TTM P/E · 3Y"**:
   - Window segment: 6M 1Y 2Y 3Y "Since 1 Apr 2025" Custom (date inputs).
   - Chart from `brkValBandChart` (34-brokers-valuation.js): **shaded** ±1 / ±2 SD fills, a dashed mean, and a diamond for the bonus ex-date.
   - Legend in rx style.
4. The line "No historical forward-P/E bands…".
5. **Implied price** table: Band (−2 SD … +2 SD) | P/E | FY27E base ₹ and vs close | FY28E base ₹ and vs close (scenario columns when a scenario is open).
6. **TTM PAT** table: Quarter | PAT | Results date | Source. Covers Q1 FY23 onward.
7. **EPS** table: Q1–Q4 EPS and FY EPS by year.

### 3.3 Mapping and gap, section by section

| Wealth section | CDSL equivalent today | What must change, and whether data exists |
|---|---|---|
| Header and intro line, Reset / Save as default | Runbar and KPI strip | Replace the KPI strip with a one-line intro: "Forward P/E on model EPS and trailing bands… PAT: [ESTIMATE] published run (scenario if open)". There is no server-side "Save as default" in exchangesdash (no `valuation_defaults` table); see D7 |
| **Segment PAT and growth** | None (an EPS table instead) | **No segment PAT in CDSL**: one consolidated business, no PAT by revenue stream. Replace it with a "PAT and EPS and growth" table in the exact Segment-PAT format. Rows: PAT (47), EPS (50); optionally PBT (45). Columns: FY23 … FY26 PAT \| YoY \| 3Y \| 5Y \| FY27E–FY30E \| forward CAGR. FY23 and FY24 PAT can be summed from `valuation.json` quarters; FY21 and FY22 are missing, so the 5Y column stays "—" (see D1). A per-stream PAT allocation (AIC, transaction, IPO, online data, other, by revenue share × CDSL margin), like 360 ONE's WM split, is possible but would be an *allocation*, not a disclosure; see D2 |
| **Sum of the parts** | "Implied price" (band P/E × FY27E / FY28E EPS) | CDSL is not valued by SOTP, so there is **no CDSL equivalent**. Closest port: the SOTP **table format** with one row, "CDSL consolidated":<br>• FY28E PAT, and Bear / Base / Bull P/E as editable inputs coloured bear / base / bull<br>• Default P/E = the −1 SD / Mean / +1 SD of the 3Y TTM P/E band, or AB's own<br>• Value, then ÷ shares (lever `shares_cr` 20.9 Cr), then per share<br>• Discount back to FY27E (rate input), then vs CMP, then implied P/E<br>This becomes the "SOTP"-slot row of the Target price (rename it "Forward P/E"). Alternatively, show it as a multi-row table per revenue stream if D2 is yes |
| Revenue-mix P/E tables | None | Nuvama only. Drop them. A CDSL analogue (stream share × stream P/E) would need D2 |
| **Band 1: Mcap / TTM sales** | None | **Data gap.** Needs quarterly revenue (total income or operating revenue) for every TTM in the window. The run has Q1 FY25+; for a 3Y window ending Dec 2026 the TTM must reach back to Q4 FY23 / Q1 FY24. Results PDFs for Q1 FY23+ are in `data/raw/cdsl/`, but `valuation.json` carries only PAT. The engine would need to publish `ttm_sales` per day (the same method as `ttm_pat`, from results dates). Shares in force per day already exist (`shares_cr`) |
| **Band 2: Trailing P/E** | Exists (TTM P/E chart, `valuation.json` daily `pe`, bands from `cdslMBands`) | Restyle only:<br>• Port `BandChart` (lines only, blue mean, grey dashed SD lines, legend at the bottom) in place of `brkValBandChart`'s shaded fills. The bonus ex-date marker can stay as an extra dataset<br>• Add the `BandLevels` strip and collapsed `Notes`<br>• Periods: wealth uses 3M 6M 1Y 2Y 3Y; CDSL has 6M 1Y 2Y 3Y, Since 1 Apr 2025, Custom. Add 3M; whether to keep "Since" and "Custom" is D8 |
| **Band 3: Mcap / fee-earning AUM** | None | **No CDSL equivalent.** Candidate analogues, each needing a daily series:<br>• Mcap / BO accounts (₹ per demat account): row 62 is quarterly from Q1 FY25 only; earlier quarters would come from the investor PPTs<br>• Mcap / custody value (demat assets under custody)<br>Otherwise, drop it (D9) |
| **Target price** (weights, SD levels, Settings, weighted average) | None | Port `TargetPrice.tsx` to vanilla JS:<br>• Methods: "Forward P/E" (the SOTP slot, from the table above), "P/E band" (TTM P/E mean ± k·SD × TTM EPS, or × FY27E EPS?; see D10), and "Mcap / Sales" if band 1 is built<br>• Weights and SD levels in localStorage. `SaveDefault` needs a backend (D7)<br>• Note: the wealth P/E band method values on the **latest TTM PAT** (no forecast). CDSL's "Implied price" applies the band to **forward EPS**. Decide which (D10) |
| 360 ONE "Valuation = TTM sales × multiple" and "Inputs" tables | The Implied price table (partly) | Build them if Mcap / Sales is built. Inputs rows: TTM sales and its four quarters, shares in force (20.9 Cr, `valuation.json`), CMP (latest close, NSE bhavcopy), mcap today, multiple today |
| 360 ONE "Sources · quarterly sales and share-count history" (`<details>`) | The TTM PAT table (Quarter, PAT, results date, source) | Move the TTM PAT table into a collapsed `<details>` "Sources · quarterly PAT (and sales) and share-count history", in wealth table style. The bonus 1:1 (23 Aug 2024) goes in the share-count rows |
| **PAT check · model vs live** | None | Closest CDSL analogue: "PAT check · Workbook vs driver model v2". The parity run is available via `cdslVWbRun()`; the v2 run is the published base. Columns: FY27E–FY30E workbook \| v2 \| v2 vs workbook (cell-fav / cell-unfav). Or drop it (D11) |
| EPS table (CDSL only) | Exists | Fold the FY EPS into the "PAT and EPS and growth" table. Keep the quarterly EPS split in the Sources details, or drop it |
| Scenario columns (CDSL only) | Exists | Wealth has none on this page. If the scenario is kept, the Forward P/E SOTP-slot row reads the scenario EPS (D6) |

### 3.4 Data CDSL already has, for the valuation port

- Daily `close`, `pe`, `ttm_pat_cr`, `shares_cr`, `ttm_quarters`, plus `quarters[]` (PAT, results date, source) and `ex_dates`. These come from `/api/cdsl?view=valuation` → `valuation.json` (`cdslVLoad`, line 131).
- EPS by quarter (row 50); FY EPS = sum of the quarters (`cdslVEpsFy`); PAT (row 47); the `shares_cr` lever.
- Band statistics: `cdslMBands` (sample SD) in `35-cdsl-model.js`.
- **Missing**:
  - daily TTM sales (for Mcap / Sales);
  - any AUM-like denominator;
  - FY21 and FY22 financials (for the 5Y CAGR) and FY23 / FY24 line items other than PAT (for the P&L's 3Y CAGR);
  - a persistent store for "Save as default".

---

## 4. Effort (estimate for a coder who knows the codebase)

| Work | Effort |
|---|---|
| Scoped wealth CSS block (`.cdsl-w`: th/td/section-bar/segment toggle/tags/estimate shading/fav-unfav) | 0.5 day |
| P&L: Annual table port (columns, growth, formats, groups, footnote, hover sources) and Quarterly view (6 actual and 14 estimate columns, YoY sub-rows), toggle, removing the KPI and other-lines blocks, updating `tests/test_cdsl_view.py` | 1–1.5 days |
| P&L: FY23 and FY24 line items extracted from the results PDFs and published by the engine (for 3Y CAGR) | 1–2 days of engine and data work (optional; D1) |
| Valuation: PAT and EPS growth table, Forward P/E SOTP-slot table, restyled P/E band (BandChart, BandLevels, Notes, period buttons), Sources details | 1.5 days |
| Valuation: Target price port (weights, SD settings, weighted average, localStorage) | 1 day |
| Valuation: Mcap / TTM sales band (engine publishes daily TTM sales; page adds chart, levels and the valuation and inputs tables) | 1–1.5 days (optional; D9) |
| PAT check (Workbook vs v2) | 0.5 day (optional; D11) |

Total: about 4–5 days for the core (P&L both views; Valuation without Mcap / Sales and AUM), about 7–8 days with every optional data item.

Wait for the other session's uncommitted edits to `35-cdsl.js` to land first. Both pieces of work touch the same builders (`cdslVBuildPl`, `cdslVBuildVal`, `cdslVTable`).

---

## 5. Decisions AB must make

- **D1. History columns.** The wealth annual view shows FY22–FY26 actuals with 3Y and 5Y CAGRs. The CDSL run starts at FY25 and there are no FY21 or FY22 filings on file. Options:
  - (a) Show FY25–FY26 actuals only, YoY only, and "—" for the 3Y and 5Y columns (quick).
  - (b) Extract FY23 and FY24 from the Q1 FY23+ results and PPTs already in `data/raw/cdsl`, which enables the 3Y CAGR. The 5Y CAGR stays blank until FY21 is sourced.
  - (c) Also source FY21 and FY22 (the FY22 annual report).
- **D2. Segment PAT and SOTP.** CDSL has no segment PAT and is not a SOTP story. Options:
  - (a) Show consolidated PAT and EPS in the Segment-PAT format, with a one-row "Forward P/E" table in the SOTP format (recommended).
  - (b) Allocate PAT to AIC, transaction, IPO, online data and other by revenue share, and value each stream on its own P/E, as with 360 ONE's WM split. This is labelled an allocation.
- **D3. Estimate horizon.** Show FY27E–FY30E (all of the run, forward CAGR FY26–30E) or cut to FY27E–FY28E like Nuvama.
- **D4. Where CAS / e-voting income sits.** Row 29 (other income ex-investment) is operating in substance, but FY25 and FY26 are not split from investment income in the run. Options: keep it inside "Other income / treasury" (as now), or show it as a revenue line (blank for FY25 and FY26).
- **D5. Blocks to drop or move.** The PAT KPI strip and "Other revenue lines" (online data table and fitted chart) on the P&L, and the KPI strip on Valuation, have no wealth equivalent. Options: drop them, or move them to the CAS or AIC tabs.
- **D6. Scenario machinery** (Inputs drawer, Base / Scenario / Δ rows, cost-mode toggle, runbar). Wealth shows estimates at default levers only, with levers on a separate Predictor page. Options: keep them on these two tabs as extras, or hide them here and keep them on the driver tabs.
- **D7. "Save as default".** The wealth Target price and SOTP save to Supabase for everyone. CDSL has no store. Options: localStorage only, or add a `valuation_defaults` table and API.
- **D8. Band windows.** Wealth uses 3M 6M 1Y 2Y 3Y. CDSL adds "Since 1 Apr 2025" and Custom. Options: match exactly, or keep the extras.
- **D9. Mcap / Sales and Mcap / AUM bands.** Mcap / Sales needs the engine to publish daily TTM sales. Mcap / AUM has no CDSL denominator (an "Mcap / BO accounts" or "Mcap / custody value" analogue would be new data). Options: build Mcap / Sales and drop AUM; build both with an analogue; or P/E only.
- **D10. P/E band valuation basis.** Wealth applies the band multiple to the **latest TTM** PAT (no forecast). CDSL's current Implied price applies it to **FY27E / FY28E EPS**. For the Target price "P/E" row, pick TTM (matches wealth) or forward EPS (keeps CDSL's current logic), and set the default weights (Nuvama uses 60 / 0 / 20 / 20, 360 ONE 40 / 20 / 20 / 20).
- **D11. PAT check.** Options: replace "model vs live" with "Workbook vs driver model v2", or drop it.
- **D12. Header.** Options: show the last reported quarter (Q2 FY27) in the period chip and title the pages "Consol P&L · CDSL" / "Valuation · CDSL" (this touches the shared broker shell's meta), or leave the shell as is.
