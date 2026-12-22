-- Groww PAT page inputs saved as default (AB, 22 Dec 2026): MTF QoQ 12.7% -> 12%, FY29 MTF QoQ 9% (new row; was FY28's
-- rate), discount FY27 -> today 5% -> 0%. Broking 4% (FY28 and FY29) and the 20% a year discount were already the default.
-- Target: everjfpbnlbcpuarnhob, sb_assumptions. Angel One is unchanged.
-- Rollback: value 0.127 and 0.05 on the two rows, and
--   delete from public.sb_assumptions where broker_id = 'GROWW' and key = 'pat_mtf_qoq_growth_fy29';

begin;

update public.sb_assumptions set value = 0.12,
       source_ref = 'AB instruction, 22 Dec 2026: PAT page inputs saved as default (MTF 12% QoQ)',
       note = 'MTF ADR grows by this each quarter to Q4 FY28 from the start MTF ADR, like broking at pat_adr_qoq_growth (AB, 22 Dec 2026; was 12.7%, about Rs 500 Cr of book a quarter). FY29 has its own rate, pat_mtf_qoq_growth_fy29. Default of the PAT Predictor page''s MTF input (in_mtf_qoq_growth).'
 where broker_id = 'GROWW' and key = 'pat_mtf_qoq_growth' and value = 0.127;
update public.sb_assumptions set value = 0,
       source_ref = 'AB instruction, 22 Dec 2026: PAT page inputs saved as default (discount to today 0%)',
       note = 'Second discount from the FY27 price to today: 0% (AB, 22 Dec 2026; was 5% from 8 Dec, 10% before)'
 where broker_id = 'GROWW' and key = 'pat_discount_today' and value = 0.05;
insert into public.sb_assumptions (broker_id, key, value, value_text, unit, source_ref, note)
values ('GROWW', 'pat_mtf_qoq_growth_fy29', 0.09, null, 'per quarter',
        'AB instruction, 22 Dec 2026: PAT page inputs saved as default (FY29 MTF 9% QoQ)',
        'MTF ADR grows by this each quarter of FY29, from Q4 FY28 (AB, 22 Dec 2026; before, FY29 used the FY28 MTF rate). Default of the PAT Predictor page''s FY29 MTF input (in_mtf_qoq_growth_fy29).');

commit;
