-- Angel One PAT page inputs saved as default (AB, 22 Dec 2026): MTF QoQ 4% (new row; MTF grew at the broking 3%),
-- FY29 MTF QoQ 7% (new row), discount FY27 -> today 5% -> 0%. Broking 3% (FY28 and FY29) and the 20% a year discount were
-- already the default (only the broking row's note changes). Target: everjfpbnlbcpuarnhob, sb_assumptions. Groww is unchanged.
-- Rollback: pat_discount_today value 0.05, and
--   delete from public.sb_assumptions where broker_id = 'ANGELONE' and key in ('pat_mtf_qoq_growth', 'pat_mtf_qoq_growth_fy29');

begin;

update public.sb_assumptions set value = 0,
       source_ref = 'AB instruction, 22 Dec 2026: discount to today 0% as default',
       note = 'Second discount from the FY27 price to today: 0% (AB, 22 Dec 2026; was 5% from 8 Dec, 10% before)'
 where broker_id = 'ANGELONE' and key = 'pat_discount_today' and value = 0.05;
update public.sb_assumptions set note = 'Broking (and cash) ADR grows by this each quarter from the start ADR (the current quarter''s QTD ADR; the previous quarter''s full-quarter ADR under 5 engine days): the current quarter''s remaining days at the start ADR, the next quarter × (1+g), and so on through Q4 FY28. MTF has its own rate since 22 Dec 2026 (pat_mtf_qoq_growth). Default of the PAT Predictor page''s input (in_qoq_growth). Input: edit in sb_assumptions.'
 where broker_id = 'ANGELONE' and key = 'pat_adr_qoq_growth' and value = 0.03;
insert into public.sb_assumptions (broker_id, key, value, value_text, unit, source_ref, note)
values ('ANGELONE', 'pat_mtf_qoq_growth', 0.04, null, 'per quarter', 'AB instruction, 22 Dec 2026: PAT page inputs saved as default (MTF 4% QoQ)',
        'MTF ADR grows by this each quarter to Q4 FY28 from the start MTF ADR, like broking at pat_adr_qoq_growth (AB, 22 Dec 2026; before, MTF grew at the broking rate, 3%). FY29 has its own rate, pat_mtf_qoq_growth_fy29. Default of the PAT Predictor page''s MTF input (in_mtf_qoq_growth).'),
       ('ANGELONE', 'pat_mtf_qoq_growth_fy29', 0.07, null, 'per quarter', 'AB instruction, 22 Dec 2026: PAT page inputs saved as default (FY29 MTF 7% QoQ)',
        'MTF ADR grows by this each quarter of FY29, from Q4 FY28 (AB, 22 Dec 2026; before, FY29 used the FY28 MTF rate). Default of the PAT Predictor page''s FY29 MTF input (in_mtf_qoq_growth_fy29).');

commit;
