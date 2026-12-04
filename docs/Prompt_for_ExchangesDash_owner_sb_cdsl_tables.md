# Note for the ExchangesDash owner: five new tables `sb_cdsl_*` and the CDSL dashboard

*From Tusk (Abhishek Biyani) · DRAFT, not sent. AB decided (4 Dec 2026) to build the CDSL dashboard on localhost first; send this when the migration is applied.*

Hi Jay,

This is about the new CDSL view (seven tabs, spec in `docs/CDSL_DASHBOARD_SPEC.md`) and the tables behind it.

1. **The tables will exist on our side.** `public.sb_cdsl_series`, `sb_cdsl_assumptions`, `sb_cdsl_model_lines`,
   `sb_cdsl_evidence` and `sb_cdsl_valuation` are created in the brokers-dashboard project (`everjfpbnlbcpuarnhob`) by
   `migrations/20261204_sb_cdsl_tables.sql` (not yet applied). Anon gets read access on all five, so your publishable key can
   read them. The same migration adds a `CDSL` row to `sb_brokers` if it is missing. Here are the mirror definitions, without the
   foreign keys and CHECK constraints, as in your other definitions:

   ```sql
   create table if not exists public.sb_cdsl_series (
     series_key text not null,
     period_date date not null,
     value numeric,
     unit text not null,
     is_actual boolean not null,
     source_ref text not null,
     url text,
     loaded_at timestamptz not null default now(),
     primary key (series_key, period_date)
   );
   create table if not exists public.sb_cdsl_assumptions (
     key text not null,
     effective_from date not null,
     value numeric,
     unit text not null,
     rationale text not null,
     set_by text not null,
     set_on date not null,
     primary key (key, effective_from)
   );
   create table if not exists public.sb_cdsl_model_lines (
     run_id uuid not null,
     freq text not null,
     period_key text not null,
     line text not null,
     label text not null,
     value numeric,
     unit text not null,
     tag text not null,
     method_key text not null default '',
     row_ref text not null,
     sort_order integer not null,
     primary key (run_id, freq, period_key, line, method_key)
   );
   create table if not exists public.sb_cdsl_evidence (
     run_id uuid not null,
     panel text not null,
     chart_key text not null,
     payload jsonb not null,
     primary key (run_id, panel, chart_key)
   );
   create table if not exists public.sb_cdsl_valuation (
     run_id uuid not null,
     kind text not null,
     key text not null,
     close numeric,
     eps_ttm numeric,
     pe numeric,
     mean numeric,
     sd numeric,
     n integer,
     primary key (run_id, kind, key)
   );
   alter table public.sb_cdsl_series enable row level security;
   alter table public.sb_cdsl_assumptions enable row level security;
   alter table public.sb_cdsl_model_lines enable row level security;
   alter table public.sb_cdsl_evidence enable row level security;
   alter table public.sb_cdsl_valuation enable row level security;
   comment on table public.sb_cdsl_series is 'Copy of brokers-dashboard sb_cdsl_series (scripts/brokers_mirror.py); not edited by hand.';
   -- same comment on the other four
   ```

2. **What is in them.**
   - `sb_cdsl_model_lines`: one published model run (an `sb_runs` row, broker `CDSL`), one row per line and period. `freq` is
     `q` or `fy`; `period_key` is `Q3 FY 2027` / `FY 2028`; `line` is `r<row>` of the workbook's P&L sheet; `tag` is `actual` or
     `estimate`; `method_key` is `''` except the annual-issuer-charge build lines, which carry the source (`m1`).
   - `sb_cdsl_evidence`: one jsonb payload per chart (back-tests, regression points, calibrations), each with a `source_refs` list.
   - `sb_cdsl_series`: monthly and quarterly market series (CDSL and NSDL accounts, Nifty 500, market holders, SEBI IPO counts).
     `sb_cdsl_assumptions`: every model lever with its rationale.
   - `sb_cdsl_valuation`: empty until CDSL share prices are in `sb_share_prices`.
3. **Size.** Per run: 1,044 model-line rows and 11 evidence rows (about 25 KB). `sb_cdsl_series` has 353 rows and
   `sb_cdsl_assumptions` 77, loaded once and updated when a new month or quarter arrives. Publishing is a daily job step, off
   until we switch it on; it deletes nothing.
4. **The front end** (`dashboard/js/35-cdsl.js`, a `view=cdsl` in `dashboard/api/brokers.js`) comes in a separate PR. No other
   `sb_*` table changes.

Thanks,
Abhishek
