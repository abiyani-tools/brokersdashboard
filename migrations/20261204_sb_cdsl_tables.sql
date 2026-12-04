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
--      payload has a source_refs list.
--   5. sb_cdsl_valuation: daily close, TTM EPS and P/E (kind 'day', key = ISO date) and the band statistics per window
--      (kind 'window', key '6m' | '1y' | '2y' | '3y'). Empty until CDSL prices exist.
--   6. Adds the CDSL row to sb_brokers if it is not there (on conflict do nothing). Columns as the table is defined in
--      Reply_ExchangesDash_PR36_sb_schema.md: broker_id, name, nse_symbol, bse_code, active (created_at defaults).
--   7. Public read (anon) on all five, like the other output tables; writes only with the service key.
-- Size per run (4 Dec 2026 parity run): sb_cdsl_model_lines 1,044 rows, sb_cdsl_evidence 11 rows (about 25 KB of jsonb),
-- sb_cdsl_valuation 0. Daily publishing adds one such run per day (about 1,100 rows); the job deletes nothing. The three
-- run tables cascade when an sb_runs row is deleted. sb_cdsl_series 353 rows and sb_cdsl_assumptions 77 rows (the load files in out/cdsl/).
-- Rolling back = drop table public.sb_cdsl_valuation, public.sb_cdsl_evidence, public.sb_cdsl_model_lines,
-- public.sb_cdsl_assumptions, public.sb_cdsl_series (the sb_brokers row can stay).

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
  run_id uuid    not null references public.sb_runs (run_id) on delete cascade,
  kind   text    not null check (kind in ('day', 'window')),
  key    text    not null,
  close  numeric null,
  eps_ttm numeric null,
  pe     numeric null,
  mean   numeric null,
  sd     numeric null,
  n      integer null,
  primary key (run_id, kind, key)
);

-- The primary keys of the three run tables start with run_id, so they already serve "all rows of a run". Latest-run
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
