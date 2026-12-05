# CDSL Live Dashboard: Build Spec v1.0 (4 Dec 2026)

**Owner:** AB (Tusk Investments). **Builder:** Claude Code. The main session runs on Opus and uses subagents per `brokersdashboard/docs/PLAN.md` §4.

**Goal:** turn the CDSL P&L model (`CDSL_AIC_Method2_Workings.xlsx`) into a live dashboard inside ExchangesDash, with seven tabs:
1. AIC
2. Transaction income
3. IPO income
4. CAS
5. Cost drivers
6. Consolidated P&L
7. Valuation

Inputs can be toggled and flow through to the P&L. Every number traces to a document and page, or to a workbook cell.

---

## 0. House rules (non-negotiable; same as `brokersdashboard/CLAUDE.md`)

1. **No invented numbers.** Every actual traces to a filing and page (`source_ref`) or a workbook cell. If something can't be sourced, write `[SOURCE NEEDED: …]`. Sell-side notes and news are never the source of record.
2. **Show the arithmetic.** Derived numbers are computed from stored inputs at run time, never typed in. Each panel has a "How this is calculated" line.
3. **Indian conventions:** FY runs Apr–Mar; quarters read "Q3 FY27"; units are Rs crore; Indian digit grouping (1,23,456.78).
4. **Label every number** as Actual, Estimate (Tusk model) or Assumption (a lever). A scenario (the user's toggles) is labelled "Scenario" and never overwrites the published base.
5. **Parity first.** The engine must reproduce the workbook before any change. Each change after that is a named switch, shown with a bridge (before → after).
6. **The workbook and source files are read-only.** Never re-save the `.xlsx`: openpyxl strips charts and cached values. Read it twice, once with formulas and once with `data_only=True`.
7. **Secrets:** never commit keys. CI reads `SUPABASE_URL` and `SUPABASE_SERVICE_KEY` from GitHub secrets that AB adds. The browser only ever reaches data through `/api/*` with the publishable key.
8. **Explain before anything irreversible.** Give AB a step-by-step explanation before migrations, pushes, PRs and bulk updates.

---

## 1. Where things are

| What | Path (Mac) | Notes |
|---|---|---|
| **Model (test oracle)** | `~/Documents/01 Work/Research/Capital Markets & Wealth/CDSL/02 AIC Tracker/CDSL_AIC_Method2_Workings.xlsx` | Saved 4 Dec 2026. Sheets 1–13. P&L: `9_PL_Model`; levers: `9a_PL_Drivers`; revenue sheets: `10_IPO_CA`, `11_Online_Data`, `12_Txn_Charges`, `13_Other_Income`; AIC sheets: `4`–`8d` |
| Method write-up | `…/CDSL/02 AIC Tracker/CDSL_AIC_Method_Explained.docx` | AIC method 1 in plain words |
| AIC back-tests | `…/CDSL/02 AIC Tracker/Backtests/AIC_method1_backtest.csv` (BO-accounts method), `AIC_method2_backtest.csv` (market-holders method) | **Naming:** the files carry the workbook's names. On the dashboard the order is reversed (see §3.1) |
| Older tracker model | `…/CDSL/01 Models/20261124_CDSL vF PA (Tracker updated v2).xlsx` | Quarterly P&L history before Q1 FY25 (needed for FY24 and valuation history) |
| Filings | `…/CDSL/04 Company Filings/` (Concall Transcripts, Quarterly PPTs, Exchange Filings, **Annual Reports FY21–FY26**) | Source of record for actuals |
| Data | `…/CDSL/05 Data/Database/` (`CDSL_BO_accounts_monthly.csv`, `shareholder_db_master.xlsx`, **`CDSL_cost_evidence_FY21_FY26.csv`**), `…/05 Data/SEBI Bulletin/` | Inputs, each row with its source |
| Engine repo (worktree) | `~/Documents/Brokers Dashboard - Final/brokersdashboard-cdsl` (git worktree of `abiyani-tools/brokersdashboard`) | Already has `src/engine/cdsl.py`, `src/live/cdsl_run.py`, `run_cdsl.py`, `seed/cdsl_facts.json` (the transaction-charges tracker) |
| Front-end repo (worktree) | `~/Documents/Brokers Dashboard - Final/exchangesdash-cdsl` (git worktree of `exchangesdash-replica`) | Already has the CDSL transaction view inside `dashboard/js/30-brokers.js` (`depository: true`), `dashboard/api/brokers.js`, and the P/E-band valuation pattern in `34-brokers-valuation.js` |
| Repo rules | `brokersdashboard-cdsl/CLAUDE.md`, `docs/PLAN.md`; `exchangesdash-cdsl/CLAUDE.md`, `docs/BROKERS_INTEGRATION.md` | Read all four before coding |
| Related docs (claude.ai project "Brokers Dashboard") | `CDSL_AIC_Tracker_Build_Plan.md` (data audit, BO method, collectors), `Engine_Parity_Status.md` | AB can paste these in if needed |

---

## 2. Architecture

```
collectors (GitHub Actions; Mac fallback)        facts (reviewed)            engine (Python, parity-tested)          front end (ExchangesDash)
 NSE/BSE cash trades (lake, daily)  ─┐                                         src/engine/cdsl_model/*                  dashboard/js/35-cdsl-*.js
 Nifty 500 close (daily)            ─┤→ sb_disclosure_facts (broker CDSL) ──→  aic_m1, aic_m2, txn, ipo_ca,   ──publish──→  7 tabs, base = published run
 CDSL BO accounts (monthly)         ─┤   + sb_cdsl_series (time series)        online, cas_other, treasury,           scenario = JS mirror of the engine
 SEBI bulletin IPO tables (monthly) ─┤   + sb_cdsl_assumptions (levers)        costs, pl, valuation                   (35-cdsl-model.js), tested equal
 Shareholder DB (quarterly)         ─┤                                         → sb_runs, sb_cdsl_model_lines,         to the Python engine on fixtures
 CDSL decks / calls (quarterly)     ─┤                                           sb_cdsl_evidence, sb_cdsl_valuation
 Annual reports (yearly)            ─┤
 CDSL share price (daily)           ─┘
```

**Decisions in force:**
- **A1. The Python engine is the source of truth.** The dashboard's default view shows the latest published run.
- **A2. Toggles recompute in the browser** through `35-cdsl-model.js`, a line-by-line port of the engine.
  - A test (`tests/test_cdsl_model_js.py`, running Node) feeds both engines the same fixtures. They must agree to Rs 0.01 cr on every line and period.
  - ExchangesDash's rule is that the front end never recomputes. Toggled numbers are labelled "Scenario", and the PR body explains this, citing the existing JS mirrors (`computeShareModel`).
  - A "Reset to base" button restores the published run.
- **A3. Placement.** CDSL becomes its own view: `registerBrokerView({ id: 'cdsl', label: 'CDSL', tabs: [...7] })` in `dashboard/js/35-cdsl.js`.
  - The current CDSL entry in `30-brokers.js` moves into the Transaction income tab, reusing its panel builder so the format matches the brokers dashboard.
  - The view sits under the Brokers pill, because no "Depositories" mode exists yet. Ask the owner, in the PR, whether they want one.
- **A4. One PR per tab group.** PR 1 = shell + AIC + Transaction; PR 2 = IPO + CAS; PR 3 = Cost drivers + P&L; PR 4 = Valuation. Each PR passes ExchangesDash's checks and has screenshots at 1440 and 390 px.
- **A5. Write target:** only the brokers-dashboard Supabase project (`everjfpbnlbcpuarnhob`), only `sb_*` tables, only through migrations. New tables are announced to the ExchangesDash owner with a prompt file, because their mirror copies `sb_*`.

---

## 3. Model specification (what the engine must compute)

Quarterly from Q1 FY25 (actuals to Q2 FY27) to Q4 FY30, plus FY totals. Workbook cells are given so the parity tests can find them.

### 3.1 AIC: two methods, both shown; method 1 feeds the P&L by default

**Dashboard naming:**
- **Method 1 = market-holders method:** Nifty 500 → market holders → billed folios → AIC. The workbook calls this "Method 2" (sheets 4–9, `AIC_method2_backtest.csv`).
- **Method 2 = BO-accounts method:** CDSL BO accounts × folios per account. The workbook calls this "method 1" (`AIC_method1_backtest.csv`; build plan §3b).
- Add a one-line note on the tab saying this.

**Method 1 (default in the P&L)**

| Step | Rule | Default | Workbook |
|---|---|---|---|
| 1. Tariff | Rs 11 a year per folio, on the previous FY's average folios; billed in April, booked evenly over 4 quarters | 11 | `9a` B14; SEBI CIR/MRD/DP/18/2015 |
| 2. Market holders | Quarter-end holders across all listed companies, from the shareholder DB, cleaned of spikes, half-yearly filers filled | Sep-26 = 45.55 cr | sheets 2–4 |
| 3. Growth | Holder growth QoQ = a + b × Nifty 500 return over the 12 months to the **prior** quarter-end | a 1.29%, b 0.203 (R² 0.65) | `9a` B7–B9; `9_PL_Model` rows 10–14 |
| 4. Nifty view | Nifty 500 QoQ growth, per quarter. **Main toggle** | +3.5% a quarter to Q4 FY28, +3.0% after | `9_PL_Model` row 10 (yellow) |
| 5. FY average | (0.5 × opening Mar + Jun + Sep + Dec + 0.5 × closing Mar) / 4 | | row 15 |
| 6. Billed folios | Prior-FY average holders × CDSL share × k | share 80.32%, k 1.1091 (FY26), k growth +3.08% a year from the FY28 bill | `9a` B10–B12; rows 17, 21 |
| 7. AIC | billed folios × 11 + residual; each quarter = year ÷ 4 | residual Rs 87.97 cr; FY27 = H1 × 2 | `9a` B15; rows 18–20, 23 |

Anchors (4 Dec workbook): AIC FY27 515.0 · FY28 547.6 · FY29 605.0 · FY30 713.5 (Rs cr).

**Method 2 (BO accounts)**
- Billed folios (bill year t+1) = SEBI-style average of CDSL BO accounts over FY t × folios per account.
- Folios per account calibrations: FY23 2.663, FY24 2.346, FY25 2.447, FY26 2.335 (build plan §3b).
- Lever options: last (2.335, default), 4-year mean, or trend.
- CDSL BO accounts: actuals from `CDSL_BO_accounts_monthly.csv`; projected as industry demat accounts × 80.32%, industry growing 16.7% a year (`11_Online_Data`; `9_PL_Model` row 62).
- AIC = folios × 11 + residual (same residual lever).
- There is **no workbook projection for method 2**. Test it against `AIC_method1_backtest.csv` and a hand calculation written in `out/checks/`.
- P&L toggle: AIC source = method 1 (default) / method 2 / average of the two.

**Evidence panels** (data in sheets 8–8d and 6, and the two back-test CSVs):
- Nifty 500 trailing-4Q return vs next-quarter holder growth. Show the scatter with the fit line and the correlations: same quarter 0.02; prior 4Q 0.57; ex-COVID 0.71; since Mar-22 0.82 (`8_Mkt_Summary` rows 5–10).
- Holder growth in up quarters vs down quarters (2.9% vs 2.9%).
- Organic vs new-listing growth by quarter (build plan §2b table).
- Calibration of m and k by year, and the walk-forward back-test: −0.7%, −2.5%, −3.0%; trended k −1.8%, −0.5% (`6_Method2` rows 18–33).
- Method 2 back-test: FY25 +13.5%, FY26 −4.1%, FY27 +4.8%; folios per account by year.
- The lag chain chart: 12-month return → holder growth → FY average → next April's bill → booked over the FY.

### 3.2 Transaction charges
- **Current quarter (live nowcast):** existing engine `src/engine/cdsl.py`. Daily revenue = NSE + BSE cash trades × CDSL share × Rs 3.50 ÷ trades per debit.
  - A reported quarter uses its own ratio; an open quarter uses the average of the last 2 reported quarters.
  - Q3 FY27 to 26 Nov: Rs 44.54 cr on 37 sessions; quarter estimate 73.24 (`9a` B19–B24).
- **Forward quarters:** CDSL accounts × debits per account × Rs 3.50, where debits per account = same quarter last year × (1 − 2.8%) (`12_Txn_Charges`).
- Anchors: FY27 273.7 · FY28 310.4 · FY29 352.0 · FY30 399.2.

### 3.3 IPO / corporate action income (`10_IPO_CA`)
- Quarter = Rs 10.16 cr base + main-board IPOs × (0.7467 × CDSL accounts in lakh ÷ 1,000) × appetite (1.0) + demerger fees.
- Demerger fees = holders × 80.32% × Rs 10 per record.
- IPO count: FY27 = 109 × 1.409 (3-year CAGR, FY23–FY26), then +20.9% a year (4-year CAGR, FY22–FY26).
- Quarterly split: Q1 9.8%, Q2 36.0%, Q3 36.7%, Q4 17.4%.
- SME IPOs are excluded.
- Toggles: IPO growth per year, appetite, base, seasonality, demerger list.
- Evidence:
  - calibration Q1 FY24–Q2 FY27 (R² 0.91, typical miss Rs 7.9 cr a quarter), actual vs fitted chart;
  - misses vs retail subscription (appetite);
  - SEBI Handbook annual IPO counts FY14–FY26; monthly SEBI bulletin counts Apr-23 onward;
  - CDSL tariff (Rs 2 per application check, Rs 10 per record credited, Rs 20,000 per issue).
- Anchors: FY27 274.9 · FY28 361.1 · FY29 492.4 · FY30 677.9.

### 3.4 CAS and other income (`13_Other_Income`; online data `11_Online_Data`)
- e-CAS: same quarter last year × 1.05. e-voting: × 1.10. Other operating: flat Rs 8.61 cr a quarter.
- Online data (KYC): 3.41 + 0.537 × industry net new demat accounts (lakh) per quarter; industry accounts +16.7% a year.
- Investment income = treasury × 5.73% ÷ 4.
- Treasury roll-forward from Rs 1,518.85 cr underlying at Sep-26: + PAT − dividends (58.6% payout, paid in Q2) − Rs 54.79 cr a year capex.
- Evidence for the CAS tab (AR consolidated revenue note 19; `CDSL_cost_evidence_FY21_FY26.csv`):
  - e-CAS income FY21–FY26: 12.6 / 16.2 / 22.9 / 34.2 / 46.9 / 50.3 (Rs cr);
  - e-CAS income per average CDSL account;
  - e-CAS cost ÷ income: 37% falling to 16%;
  - e-voting income and cost ratio (22–24%).
- Anchors: online FY27 209.3 · FY28 246.2 · FY29 284.9 · FY30 330.2; other income incl. investment FY27 239.8 · FY28 238.6 · FY29 260.5 · FY30 288.5.

### 3.5 Costs: two modes, the switch named `costs_v2`

**Mode "Workbook" (parity, the default until AB signs off v2)**
- Employee: same quarter last year × (1 + lever); H2 FY27 lever = H1 FY27 YoY (16.25%), then −5 points a year.
- IT: same quarter last year × (1 + lever); 37.0% for H2 FY27, then −5 points a year (37 → 32 → 27 → 22; AB, 4 Dec 2026).
- SEBI / IPF: 5.44% of operating revenue.
- Other admin: +10.83% YoY.
- Tax 25%; shares 20.9 cr.
- Levers: `9a` rows 29–33, 41–43.
- Anchors: IT FY28 292.9 · FY29 371.9 · FY30 453.7; PBT FY27 756.2 · FY28 816.2 · FY29 966.9 · FY30 1,238.3; PAT FY30 928.7; EPS FY30 44.44.

**Mode "Driver model v2"** (from CDSL annual reports FY21–FY26; every figure is in `CDSL_cost_evidence_FY21_FY26.csv` with its PDF page)

| Line | Driver | Evidence | Default (Tusk assumption, **pending AB's decision**) |
|---|---|---|---|
| Employee | average headcount × cost per head | Headcount 221/246/279/335/403/494 (FY21–FY26); cost per head Rs 26.12/26.13/27.56/29.47 lakh (FY23–FY26); NRC increment 10%/10%/9.2% | headcount +9% (implied by H1 FY27), cost per head +7% (**Decision D1**) |
| IT | same quarter last year × (1 + growth), growth tapering 5 points a year | IT +81% FY25, +42% FY26, +37% H1 FY27; no guidance | as in Workbook mode |
| SEBI annual charge | 2% × AIC | SEBI fees ÷ AIC 2.40% → 1.98%; SEBI (D&P) Regs 2018, Second Schedule | 2.0% |
| DP incentive | 5.2% × AIC (20% of incremental issuer revenue) | 5.08–5.35% of AIC, FY21–FY26; AR note 39 | 5.2% |
| IPF | 5% of standalone (PBT − other income), after the contribution; consolidated proxy = r × (PBT − investment income) | Exact FY21–FY24; FY25 +Rs 3.08 cr, FY26 +0.34 cr unexplained [SOURCE NEEDED: CDSL's FY25/FY26 IPF working]; consolidated ratio 4.1/3.8/4.1/4.0/4.5/4.6% | r = 4.6% (**Decision D3**: 4.6% or 4.3%) |
| KYC / onboarding | 21% × online data income | 36% → 18% → 21% (FY21–FY26) | 21% |
| e-voting cost | 22% × e-voting income | 24/20/24/23/22% | 22% |
| e-CAS cost | 16% × e-CAS income | 37% → 16% | 16% |
| SMS + communication | Rs per average CDSL account × accounts | Rs 2.75 → 0.68 | Rs 0.68 |
| e-sign cost | flat (e-sign income sits in flat "other operating") | Rs 14.5 cr FY26 | flat |
| CSR | 2% of average net profit of the 3 preceding years (Companies Act s.135) | FY26 required Rs 10.26 cr (AR FY26 note 25) | statutory |
| Fixed / other | grows with employee cost (or a flat rate) | Rs 79.2 cr FY26; +39.5% a year FY21–FY26, +8.2% FY26 | grow with employee cost (**Decision D2**) |
| Depreciation | capex-driven | Rs 66.2 cr FY26; standalone capex Rs 74.6 / 91.3 cr (FY25 / FY26) | capex Rs 90 cr a year, also used in the treasury roll-forward (**Decision D4**) |
| Bad-debt impairment | % of operating revenue | 0.9% FY25, 1.8% FY26 | 1.5% |

**Mapping to the deck's four cost lines** (verified to within Rs 1 cr for FY25 and FY26):
- deck "Other admin" = the AR's other admin + depreciation + impairment + finance cost − share of associate profit;
- deck "SEBI / IPF" = SEBI fee + IPF + DP incentive, but **only from FY25**. Before FY25 the DP incentive sat in admin, so the deck's FY25 "+105%" is +32% like-for-like.
- The engine stores the AR split and the deck split, with a mapping table.

**Switch `costs_v2`:**
- Off until AB answers D1–D4.
- Then turn it on as one commit, with a bridge by line (Workbook → v2) for FY27–FY30.

### 3.6 P&L, EPS, valuation
- P&L lines as `9_PL_Model` rows 23–58, with check rows against reported figures (they must equal 0 for actual quarters).
- EPS = PAT ÷ 20.9 cr shares.
- **History needed:**
  - Q1 FY25–Q2 FY27 is already in the workbook (10 quarters).
  - FY24 annual for the P&L: take it from AR FY24 or the decks, with pages.
  - Quarterly PAT back to Q1 FY23 for 3-year trailing P/E, from `Tracker (updated v2)` and the decks, with pages. [SOURCE NEEDED: any quarter whose deck isn't in `04 Company Filings`; download from NSE and record the page.]
- **Valuation:**
  - Daily CDSL close: reuse `src/live/refresh_prices.py` / the price table the brokers use. TTM EPS steps on each results date.
  - P/E = close ÷ TTM EPS.
  - Bands: mean, ±1 SD and ±2 SD over the chosen window (6M / 1Y / 2Y / 3Y / custom from–to).
  - Forward read: current price ÷ FY27E / FY28E EPS (Tusk base or scenario).
  - Implied price = band P/E × FY28E EPS.
  - No historical forward-P/E bands: there is no non-sell-side record of past forward EPS. Say so in the UI.

---

## 4. Data inventory and collectors

| Series | Source of record | Cadence | Collector (GitHub Actions) | Fallback |
|---|---|---|---|---|
| NSE + BSE cash trades | Data lake via ExchangesDash JSON (`refresh_market.py`) | Daily | existing `daily.yml` | — |
| Nifty 500 close | niftyindices.com historical index data (official) | Daily | new `refresh_index.py` | Run on Mac if CI is blocked. [SOURCE NEEDED: confirm the feed; never use a sell-side feed] |
| Market holders | `shareholder_db_master.xlsx` (Jay Bansal's DB) | Quarterly, about 21 days after quarter-end | manual load script `load_holders.py` + review | Jay sends the file |
| CDSL BO accounts | cdslindia.com `IncludesNew/js/Home/cdslupdate.js`; SEBI bulletin depository table | Monthly | new `refresh_cdsl_accounts.py` | Bulletin parser |
| IPO counts, subscription | SEBI Monthly Bulletin annexure Tables 6 and 3 | Monthly, about 4 weeks' lag | new `refresh_sebi_bulletin.py` | Manual xlsx drop in `05 Data/SEBI Bulletin` |
| Reported P&L lines | CDSL investor deck / results (NSE announcements) | Quarterly | filing watcher (as for Angel One) → `sb_disclosure_facts` staged → review page | — |
| Billed folios | Q1 concall | Annual (August) | filing-extractor | — |
| Cost notes, headcount | Annual report (NSE `annual_reports`) | Annual (July) | filing-extractor → `CDSL_cost_evidence` rows | — |
| CDSL close price | existing price refresher | Daily | existing | — |

**Rules:**
- Facts arrive as `staged`. The engine uses only `reviewed` facts, with seeds as fallback.
- `"-"` and blank load as NULL, never 0.
- Restatements supersede earlier rows; they never overwrite them.
- When a new SEBI month, BO month, results quarter or Nifty close arrives, the engine re-runs and publishes. The header shows "as of".

---

## 5. Tab-by-tab UI spec

Common to all tabs:
- Use ExchangesDash styling (`rx*` components, Chart.js 4.4, `style.css` tokens) and the `brkVal*` patterns.
- Each tab has three blocks in this order: **Projections → Methodology → Evidence**. Methodology and Evidence are collapsible.
- Each table has an Actual / Estimate / Scenario tag per period and a "Source" footer.
- Charts are keyed `brk-cdsl-…`.
- Toggles live in a right-hand "Inputs" drawer, with a "Reset to base" button. A changed input is highlighted, and the P&L tab shows "Scenario active: N inputs changed".

### Tab 1: AIC
- **Method 1 projections:**
  - KPI cards: FY27–FY30 AIC, YoY, billed folios.
  - Chain chart: Nifty 500 (actual + view) → holders (quarterly) → FY-average holders → billed folios → AIC, with a lag annotation.
  - Table by FY: average holders, share, k, billed folios, × Rs 11, residual, AIC.
  - **Toggles:** Nifty 500 QoQ per quarter (editable row, with presets "AB view", "flat", "+5% a quarter", "−3% for 4 quarters then +3%"), a, b, CDSL share, k growth, residual, Rs per folio.
- **Method 1 evidence:** the panels in §3.1, plus the back-test table and a monthly cross-check of implied folios per CDSL account.
- **Method 2 projections:**
  - FY-average CDSL BO accounts → folios per account → billed folios → AIC.
  - **Toggles:** account growth, folios-per-account choice, residual.
  - Comparison chart: method 1 vs method 2 vs actual billed folios.
- **Method 2 evidence:**
  - monthly BO accounts chart (Mar-22 →), folios per account by year, back-test errors;
  - why active accounts were rejected (build plan §3c).
- Selector: "AIC used in the P&L: M1 / M2 / average".

### Tab 2: Transaction income (same format as the brokers dashboard)
- Reuse the CDSL panel from `30-brokers.js`:
  - Financial Year / Quarter / Month / Week / Weekday tables;
  - FY / Q / M dropdowns;
  - daily revenue chart; QTD actual vs nowcast;
  - Actual / Estimate tags.
- Add a forward block: quarterly projection (accounts × debits per account × Rs 3.50).
  - **Toggles:** debit-per-account drift (−2.8%), tariff, account growth.
  - Evidence: debits per account by quarter, revenue per trade, back-test misses (+1.1% Q1 FY27, 0.0% Q2 FY27).

### Tab 3: IPO income
- **Projections:** quarterly bars (actual / estimate) by component: base, IPO-driven, demergers. FY table.
- **Methodology:** the formula, with today's numbers filled in (worked example Q2 FY28).
- **Evidence:** fitted vs actual, residual vs appetite, IPO counts history (SEBI), tariff.
- **Toggles:** IPO growth FY27 / FY28–FY30, appetite, base, seasonality.

### Tab 4: CAS
- **Projections:** e-CAS (and e-voting and other operating, as sub-panels) by quarter and FY.
- **Methodology:** growth rules.
- **Evidence:** AR revenue history, per-account income, cost ratios.
- **Toggles:** e-CAS growth (5%), e-voting growth (10%), other operating level.
- **Note:** online data (KYC) and investment income have no tab of their own. Show them under P&L → "Other revenue lines" with their method and evidence (AB to confirm this placement).

### Tab 5: Cost drivers
- Mode switch: **Workbook** (parity) | **Driver model v2**.
- For each cost line, one card:
  - the driver formula, history chart (AR FY21–FY26 plus deck quarters), current assumption (editable), FY27–FY30 output;
  - evidence table with PDF page references;
  - management commentary with transcript pages (no guidance on costs: FY27-Q1 p.5, FY27-Q2 p.7, FY26-Q4 p.11; FY26-Q4 p.9 notes that tech cost is now above employee cost).
- "Claim vs data" callout: in FY25-Q4 (p.5) management said tech spend was a "steady %" of revenue, but IT ÷ income was 7.0% → 9.5% → 13.1% (FY24–FY26).
- The deck ↔ AR mapping table (§3.5) and the FY25 reclassification note.
- Any change here flows to the P&L tab immediately (Scenario).

### Tab 6: Consolidated P&L
- Toggle **Quarterly | Annual**:
  - Quarterly = last 10 reported quarters (now Q1 FY25–Q2 FY27) + next 8 (Q3 FY27–Q2 FY29). The window rolls as results arrive.
  - Annual = last 3 reported FYs (FY24–FY26) + FY27E–FY30E.
- Rows:
  - each revenue line (AIC, transaction, IPO/CA, online data, e-CAS, e-voting, other operating, investment income), total income;
  - each cost line with **its driver rows underneath** (e.g. Employee → headcount, cost per head), total expenses;
  - PBT, tax, PAT, EPS; growth YoY / QoQ; margins.
- Check rows vs reported for actual periods.
- Columns: Base | Scenario | Δ, shown when a scenario is active.
- Download as CSV.
- "Other revenue lines" panel (online data, treasury) with method and evidence.

### Tab 7: Valuation
- P/E band chart (TTM) with window toggle **6M / 1Y / 2Y / 3Y / Custom** (date pickers).
- Readouts: mean, ±1 SD, ±2 SD (sample SD, as the brokers' P/E bands); current P/E. No percentile (AB, 4 Dec 2026).
- Implied price table: band P/E × FY27E / FY28E EPS, base and scenario.
- Forward P/E on Tusk EPS.
- Preset windows are published by the engine. Custom is computed in the browser from the published daily P/E series. A test checks that the browser's preset results equal the engine's.

---

## 6. Database (migrations in `brokersdashboard-cdsl/migrations/`)

| Table | Key | Columns |
|---|---|---|
| reuse `sb_disclosure_facts` | broker_id = 'CDSL', metric, period | value, unit, source_ref, status (staged / reviewed), supersedes |
| `sb_cdsl_series` | series_key, period_date | value, unit, is_actual, source_ref, loaded_at |
| `sb_cdsl_assumptions` | key, effective_from | value, unit, rationale, set_by ('AB' / 'Tusk default'), set_on |
| `sb_cdsl_model_lines` | run_id, freq ('q' / 'fy'), period_key, line | value, tag ('actual' / 'estimate'), method_key |
| `sb_cdsl_evidence` | run_id, panel, chart_key | payload jsonb (x / y / labels, n, r, notes, source_refs) |
| `sb_cdsl_valuation` | run_id, date | close, eps_ttm, pe; plus `window_key` rows with mean, sd, pct |
| reuse `sb_runs` | | engine_version, parity_pass, switches_on |

**Before applying:**
- Show AB the SQL.
- Write `docs/Prompt_for_ExchangesDash_owner_sb_cdsl_tables.md` for the mirror.
- Extend `dashboard/api/brokers.js`, or add `api/cdsl.js`, with the same caching rules: `s-maxage` set identically in the function and in `vercel.json`, and no cache-busting.

---

## 7. Phases, each with an exit test (do them in order; stop for AB's sign-off where marked)

| Phase | Work | Exit test |
|---|---|---|
| **0. Read & plan** | Read the 4 repo docs and this spec. Make branch `feat/cdsl-dashboard` in both worktrees. Copy this spec to `brokersdashboard-cdsl/docs/CDSL_DASHBOARD_SPEC.md`. List open questions | AB answers the questions (stop) |
| **1. Fixtures** | `seed/build_cdsl_fixtures.py` reads the workbook twice (formulas + values) and writes `tests/fixtures/cdsl_model_wb_20261204.json`: every `9_PL_Model` row × quarter and FY, `9a` levers, key rows of sheets 6–8 and 10–13, plus both back-test CSVs | The JSON round-trips; the anchors in §3 are present |
| **2. Engine parity** | `src/engine/cdsl_model/` (inputs, aic_m1, aic_m2, txn [wrap `cdsl.py`], ipo_ca, online, cas_other, treasury, costs_workbook, pl, valuation); `tests/test_cdsl_model.py` | Every fixture line equals the workbook to Rs 0.01 cr; method 2 reproduces the back-test CSV; the existing parity tests still pass |
| **3. Facts & history** | Load reviewed facts: quarterly P&L to Q1 FY23 and FY24 annual with pages; AR cost evidence CSV; BO monthly; SEBI IPO tables; holders. Review page for AB | Every actual on the dashboard has a `source_ref`; AB approves (stop) |
| **4. Migrations & publish** | §6 tables; `run_cdsl_model.py` publishes a run; `daily.yml` and monthly jobs | A local run equals the fixture run; the SQL was shown to AB first |
| **5. JS mirror** | `dashboard/js/35-cdsl-model.js` + `tests/test_cdsl_model_js.py` | JS = Python on fixtures and on 5 random scenarios, to 0.01 |
| **6. UI PRs 1–4** | Tabs per §5 (A4 order) | ExchangesDash checks pass; screenshots at 1440 / 390; numbers equal the published run |
| **7. `costs_v2` switch** | After AB answers D1–D4 | Bridge by line FY27–FY30, independently recomputed by `recompute-checker` |
| **8. Collectors live** | Nifty, BO accounts, SEBI bulletin, filing watcher | 10 days unattended, no silent gaps; freshness panel |

**Agents:**
- `filing-extractor` (Sonnet) for decks, ARs and transcripts;
- `engine-coder` (Sonnet) for engine modules to this spec;
- `recompute-checker` (Sonnet) for independent checks;
- `dashboard-builder` (Sonnet) for tabs;
- `ops-runner` (Haiku) for pushes and files only;
- never Haiku for numbers or units.

**Token rules:** as in `PLAN.md` §3. Never read the workbook or PDFs whole in the main session: subagents write `data/extracted/*.json` and return ≤ 30 lines.

---

## 8. Open items and decisions

- **D1** Employee: headcount growth and cost-per-head growth (Tusk default +9% / +7%).
- **D2** Fixed / other admin: grow with employee cost, or a flat rate?
- **D3** IPF ratio: 4.6% (FY26) or 4.3% (FY23–FY26 average) of group operating profit.
- **D4** Capex: raise Rs 54.79 cr a year to about Rs 90 cr (treasury roll-forward and depreciation)?
- **D5** Placement of online data and investment income: under P&L → "Other revenue lines" (default), or their own tab?
- **D6** Depositories mode in ExchangesDash, or CDSL under the Brokers pill (default)?
- [SOURCE NEEDED] Nifty 500 daily feed confirmed as official; FY25/FY26 IPF base; quarterly PAT for any quarter before Q1 FY25 whose deck isn't in the folder.
- The memory note on IPO/CA still shows the old 15%-taper account growth; the workbook now uses 16.7% a year (AB, 3 Dec 2026).

---

## 9. Decisions log (AB, 4 Dec 2026)

- Branches `feat/cdsl-dashboard` cut from the latest main in both repos; the 24 Nov CDSL transaction work carried over.
- Phase 0 questions 4–13 and the engine coder's choices accepted as proposed (`out/checks/phase0_questions.md`); modules keep the spec's names (`aic_m1` = holders, `aic_m2` = BO accounts).
- Valuation: P/E bands as the brokers' (mean ± 1 / 2 STDEV.S); no percentile.
- Sources for Phase 3: shares from the latest AR / NSE shareholding pattern; FY24 P&L from AR FY24; quarterly PAT to Q1 FY23 from ARs / decks; typed workbook inputs confirmed against official filings; BO accounts from cdslindia.com (monthly) and the SEBI bulletin; Nifty 500 from official sources only (niftyindices.com), not a broker feed.
- Rows 28/29: show the investment / ex-investment split where disclosed, otherwise the total only.
- Transaction nowcast: the live `src/engine/cdsl.py` replaces the typed 9a B19–B23 as a named switch with a bridge.
- NSDL months missing in 5_CDSL_Share (Sep-22, May-24, Oct-25): fill from official sources as a named switch with a bridge (share → AIC → P&L).
- AIC evidence §2b (organic vs new-listing growth) recomputed from the shareholder DB; §3c note written from AB's conclusion.
- D1 Employee (costs_v2): same quarter last year × (1 + YoY growth of the last two reported quarters); recomputed as each quarter is reported; no taper (AB's words: "keep the employee cost growth as the growth for the last two quarters"). Replaces headcount × cost per head.
- D2 Fixed / other admin (costs_v2): as the workbook (+10.83% YoY, held flat).
- D3 IPF ratio: the one the FY21–FY26 data supports; the choice and its evidence shown in the costs_v2 bridge.
- D4 Capex: Tusk judgement from the last 5 years of capex (AR FY22–FY26), proposed with the evidence in the costs_v2 bridge; feeds depreciation and the treasury roll-forward.
- D5 Online data and investment income: their own P&L lines (no separate tab).
- D6 Hosting: build and run on localhost first (`dashboard/` served locally, `/api/*` stubbed from the engine's published JSON); where to host is decided later. No ExchangesDash PR until then.
- Phase 4 (AB, 4 Dec 2026): stay local. Migration and load SQL drafted, not applied; the localhost dashboard reads the JSON run in out/cdsl/run_<as_of>/. The database steps wait until hosting is decided (D6).
- CDSL price series (AB, 4 Dec 2026): NSE CM bhavcopy closes (official), not Yahoo; collector `src/live/cdsl_nse_prices.py`. P/E = close × shares in force ÷ TTM consolidated PAT attributable to owners; bonus ex-date 23 Aug 2024 taken from NSE's data.
- **costs_v2 approved as the published cost mode (AB, 4 Dec 2026: "Yes, publish v2").** Approved assumptions: employee growth 16.25% a year, no taper (D1); fixed/other +10.83% (D2); IPF r = 4.6% (D3); capex Rs 120 cr a year consolidated (D4), feeding depreciation (rate 22.4%, capex-driven) and the treasury roll-forward (+ PAT + depreciation − capex − dividends); CSR 2% of the 3-year average consolidated PBT; KYC/onboarding 17.5% of the model's online data income (row 26, deck basis), replacing the AR-basis 21%. Other v2 ratios as §3.5. The workbook mode stays as `--parity` (the parity test oracle) and as a comparison toggle on the dashboard. Bridge: `out/checks/cdsl_costs_v2_bridge.md`; independent recompute: `out/checks/cdsl_costs_v2_recompute.md`.
- §3.5 correction: the deck's "SEBI / IPF" line includes the DP incentive from **FY23**, not FY25 (AR sums match the deck for FY23–FY26).
- **Neither data switch published (AB, 5 Dec 2026: "Publish neither switch for now").** `txn_nowcast` (live transaction nowcast for 9a B19–B23) and `nsdl_fill` (the three missing NSDL months) stay built on the local branch `feat/cdsl-switches`, with their bridges, and are off in the published run; the dashboard keeps the workbook's typed values.
- Forensic check (5 Dec 2026): `out/checks/cdsl_forensic_numbers.md`, `out/checks/cdsl_forensic_api.md`. Left as is, by design: FY27 AIC 515 vs the 514 bill (workbook quirk QUIRK_FY27_BILL_514; changing it needs a switch), Q3 FY26 cash trades 2,116.998 in the workbook vs 2,118.927 in the database (a source difference; parity keeps the workbook's).
