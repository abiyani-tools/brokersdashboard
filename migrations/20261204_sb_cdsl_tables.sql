-- CDSL dashboard (docs/CDSL_DASHBOARD_SPEC.md sections 2, 6, 7 Phase 4): five tables behind the CDSL tabs.
-- DRAFT. NOT YET APPLIED. Needs AB's OK (CLAUDE.md rule 7) and a notice to the ExchangesDash owner, whose mirror copies
-- every sb_* table the dashboard reads (docs/Prompt_for_ExchangesDash_owner_sb_cdsl_tables.md; not sent: AB builds on
-- localhost first).
--
-- What it does, step by step:
--   1. sb_cdsl_series: market time series the model reads, one row per (series_key, period_date). Keys:
--        cdsl_bo_lakh              CDSL investor accounts, month-end, lakh
--        nsdl_accounts_lakh        NSDL demat accounts, month-end, lakh
--        nifty500_close            Nifty 500 close, last trading day on or before a quarter-end
--        holders_qe_cr             market-wide holders at quarter-end, crore (shareholder_db_master.xlsx, cleaned)
--        ipo_mainboard_count       main-board IPOs in the month, SEBI Bulletin
--        ipo_mainboard_raised_cr   main-board IPO money raised in the month, Rs crore
--        ipo_sme_count             SME IPOs in the month
--        ipo_sme_raised_cr         SME IPO money raised in the month, Rs crore
--        ipo_annual_count          main-board IPOs in a financial year (period_date = the FY end, or the last month of a
--                                  year to date)
--        cdsl_nse_close            CDSL's NSE close (raw, unadjusted), one row per trading session, unit 'Rs';
--                                  period_date = the trade date; source_ref = '<bhavcopy file name>; prev_close=<NSE
--                                  previous close>' (kept so the ex-date test works from these rows), url = its NSE URL.
--                                  Loaded once from out/cdsl/prices_load.sql (911 rows, 3 Apr 2023 to 4 Dec 2026), then
--                                  topped up daily by src/live/cdsl_nse_prices.py --db (only sessions after the latest date).
--      Every row carries source_ref (not null) and, where there is one, the url. period_date is the month-end or
--      quarter-end the value refers to. value is NULL, never 0, when the source shows "-" or blank.
--   2. sb_cdsl_assumptions: every model lever with its value, unit and rationale; set_by 'AB' | 'Tusk default' |
--      'workbook'. A change is a new row with a later effective_from; old rows stay.
--   3. sb_cdsl_model_lines: one published model run (sb_runs row, broker CDSL), one row per line and period. freq 'q' |
--      'fy'; period_key as the rest of the repo writes it ('Q3 FY 2027', 'FY 2028'); line = 'r<row>' of the workbook's
--      9_PL_Model; tag 'actual' | 'estimate' ('scenario' is allowed by the check but is never published: scenarios are
--      computed in the browser); method_key '' except the AIC build rows, which carry the AIC source ('m1'); row_ref =
--      the workbook cell, for parity.
--   4. sb_cdsl_evidence: one jsonb payload per (run, panel, chart_key): back-tests, regressions, calibrations. Every
--      payload has a source_refs list. Panel 'inputs' (no check constraint on panel, so none to extend) holds two rows per
--      run: chart_key 'inputs_doc' (the browser's scenario document = out/cdsl/run_*/inputs.json) and 'run_doc' (the
--      run's summary = run.json). /api/cdsl serves them as views inputs and run and leaves the panel out of view evidence.
--   5. sb_cdsl_valuation: ONE ROW PER AS-OF DATE (as_of primary key). doc = valuation.json (daily P/E, quarters, ex-dates,
--      bands, forward block, notes) as the engine built it that day from sb_cdsl_series; close and ttm_pe = its last day;
--      run_id = the model run whose EPS it used (set null if that run is deleted). Upserted every day, even when the model
--      run is unchanged; the job deletes rows older than the latest 30 as-of dates. /api/cdsl serves the latest doc.
--   6. Adds the CDSL row to sb_brokers if it is not there (on conflict do nothing). Columns as the table is defined in
--      Reply_ExchangesDash_PR36_sb_schema.md: broker_id, name, nse_symbol, bse_code, active (created_at defaults).
--   7. Public read (anon) on all five, like the other output tables; writes only with the service key.
-- Model runs: the daily job (run_cdsl_model.py --db --publish) writes a NEW sb_runs row (broker CDSL, mode 'parity') plus
-- its lines and evidence only when the sha256 of the model lines, evidence, inputs doc and workbook hash differs from the
-- latest successful CDSL model run's; the hash is stored in sb_runs.notes as 'content_sha256=<64 hex>' (no new sb_runs
-- column). Otherwise it says "unchanged" and writes nothing for the model.
-- Size (rows measured from the 4 Dec 2026 published run; bytes are estimates from the JSON file sizes plus row overhead and
-- the primary-key index, not measured in a database):
--   one model run:   sb_runs 1 row; sb_cdsl_model_lines 1,379 rows (about 0.3 MB with its index); sb_cdsl_evidence 14 rows
--                    (12 panels, about 32 KB of jsonb, plus inputs_doc about 89 KB and run_doc under 1 KB; TOAST compresses
--                    jsonb, so this is an upper bound). Total about 0.45 MB per run. (The 4 Dec parity build alone is 1,044
--                    lines; the published v2 run adds the v2_* component lines.)
--   sb_cdsl_valuation: at most 30 rows, each a doc of about 218 KB (894 daily P/E points): about 6.5 MB uncompressed, flat,
--                    not growing (a daily upsert plus a prune of the oldest row; autovacuum reclaims it).
--   sb_cdsl_series:  cdsl_nse_close 911 rows now (about 0.2 MB), plus about 250 rows a year (about 55 KB); the other nine
--                    keys 353 rows now and about 100 rows a year (about 25 KB). sb_cdsl_assumptions 77 rows, a change adds
--                    rows (a few KB).
-- Steady-state growth per year: prices and series about 0.1 MB, plus 0.45 MB per model run that actually changes. The model
-- depends only on the workbook inputs, so runs change when they do: 4 a year (a quarter's results) is about 1.8 MB, 12 a
-- year about 5.4 MB. Total about 2 to 6 MB a year, on top of the flat 6.5 MB valuation window. (Publishing a full run every
-- day, as first drafted, would have been about 160 MB a year.) If a live loader later makes the inputs change daily, the hash
-- changes daily and the worst case returns to that figure.
-- The two run tables cascade when an sb_runs row is deleted; sb_cdsl_valuation.run_id is set null instead.
-- Load files in out/cdsl/: series_load.sql (353 rows), prices_load.sql (911 rows), assumptions_load.sql (77 rows).
-- Rolling back = drop table public.sb_cdsl_valuation, public.sb_cdsl_evidence, public.sb_cdsl_model_lines,
-- public.sb_cdsl_assumptions, public.sb_cdsl_series (the sb_brokers row can stay; published sb_runs rows with
-- broker_id 'CDSL' and mode 'parity' can be deleted by hand).

begin;

create table public.sb_cdsl_series (
  series_key  text        not null,
  period_date date        not null,
  value       numeric     null,
  unit        text        not null,
  is_actual   boolean     not null,
  source_ref  text        not null,
  url         text        null,
  loaded_at   timestamptz not null default now(),
  primary key (series_key, period_date)
);

create table public.sb_cdsl_assumptions (
  key            text    not null,
  effective_from date    not null,
  value          numeric null,
  unit           text    not null,
  rationale      text    not null,
  set_by         text    not null check (set_by in ('AB', 'Tusk default', 'workbook')),
  set_on         date    not null,
  primary key (key, effective_from)
);

create table public.sb_cdsl_model_lines (
  run_id     uuid    not null references public.sb_runs (run_id) on delete cascade,
  freq       text    not null check (freq in ('q', 'fy')),
  period_key text    not null,
  line       text    not null,
  label      text    not null,
  value      numeric null,
  unit       text    not null,
  tag        text    not null check (tag in ('actual', 'estimate', 'scenario')),
  method_key text    not null default '',
  row_ref    text    not null,
  sort_order integer not null,
  primary key (run_id, freq, period_key, line, method_key)
);

create table public.sb_cdsl_evidence (
  run_id    uuid  not null references public.sb_runs (run_id) on delete cascade,
  panel     text  not null,
  chart_key text  not null,
  payload   jsonb not null,
  primary key (run_id, panel, chart_key)
);

create table public.sb_cdsl_valuation (
  as_of        date        primary key,
  run_id       uuid        null references public.sb_runs (run_id) on delete set null,
  close        numeric     null,
  ttm_pe       numeric     null,
  doc          jsonb       not null,
  published_at timestamptz not null default now()
);

-- The primary keys of the model-line and evidence tables start with run_id, so they already serve "all rows of a run". Latest-run
-- lookups go through sb_runs (broker_id, status, finished_at). Series are read by key and date range: the primary key.

alter table public.sb_cdsl_series      enable row level security;
alter table public.sb_cdsl_assumptions enable row level security;
alter table public.sb_cdsl_model_lines enable row level security;
alter table public.sb_cdsl_evidence    enable row level security;
alter table public.sb_cdsl_valuation   enable row level security;

create policy public_read on public.sb_cdsl_series      for select to anon, authenticated using (true);
create policy public_read on public.sb_cdsl_assumptions for select to anon, authenticated using (true);
create policy public_read on public.sb_cdsl_model_lines for select to anon, authenticated using (true);
create policy public_read on public.sb_cdsl_evidence    for select to anon, authenticated using (true);
create policy public_read on public.sb_cdsl_valuation   for select to anon, authenticated using (true);

-- CDSL as a broker row: the foreign keys of sb_runs and the engine's CDSL facts point at it. NSE symbol CDSL; CDSL is
-- listed on NSE only (BSE Ltd is its shareholder: 15% in the Sep-2026 shareholding pattern), so bse_code is null.
insert into public.sb_brokers (broker_id, name, nse_symbol, bse_code, active)
values ('CDSL', 'Central Depository Services (India)', 'CDSL', null, true)
on conflict (broker_id) do nothing;

commit;
