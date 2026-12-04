-- Allow annual ('FY') and point-in-time ('asof') facts in sb_disclosure_facts (CDSL, 4 Dec 2026).
-- Why: out/cdsl/facts_load.sql carries 396 annual-report facts (FY) and 4 as-of facts (shares outstanding etc.)
--   next to 386 quarterly ones; the live constraint allows only 'M' and 'Q' (checked by AB in the SQL editor, 4 Dec 2026).
--   Mapping FY figures to 'Q4 FY …' would collide with the real Q4 quarter facts of the same metric.
-- Effect: widens the allowed set to 'M', 'Q', 'FY', 'asof' (the same set sb_summary_cells uses). Every existing row is
--   'M' or 'Q', so the constraint validates without touching data. Readers: the CDSL tracker filters on metric
--   'cdsl_txn_charges_cr' (none of the new facts use it); other brokers filter on broker_id.
-- Rollback: delete the FY / asof rows (broker_id 'CDSL'), then re-add the old check:
--   alter table public.sb_disclosure_facts drop constraint sb_disclosure_facts_period_type_check;
--   alter table public.sb_disclosure_facts add constraint sb_disclosure_facts_period_type_check
--     check (period_type = any (array['M'::text, 'Q'::text]));

begin;

alter table public.sb_disclosure_facts drop constraint sb_disclosure_facts_period_type_check;
alter table public.sb_disclosure_facts add constraint sb_disclosure_facts_period_type_check
  check (period_type = any (array['M'::text, 'Q'::text, 'FY'::text, 'asof'::text]));

commit;
