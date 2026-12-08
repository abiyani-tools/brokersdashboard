-- Discount FY27 → today: 10% -> 5% for both brokers (AB, 8 Dec 2026). APPLIED 8 Dec 2026 (AB: "Apply and push").
-- Target: everjfpbnlbcpuarnhob, sb_assumptions (2 rows). No sb_input_defaults row overrides this key (checked 8 Dec 2026).
-- Effect: the engine's next daily run publishes the FY28 (and, once brokersdashboard FY29-valuation merges, FY29)
-- target price today at ÷ 1.05 instead of ÷ 1.10 (every target × 1.10 / 1.05 = +4.76%), and the Valuation Model's ADR leg with it.
-- Rollback: the same UPDATEs with value = 0.1 and the old notes (git show HEAD:seed/pat_assumptions.json).

begin;

update public.sb_assumptions set value = 0.05,
       note = 'Second discount from the FY27 price to today: 5% (AB, 8 Dec 2026; was 10% from the 06.11 workbook, 9% before)'
 where broker_id = 'ANGELONE' and key = 'pat_discount_today';
update public.sb_assumptions set value = 0.05,
       note = 'Second discount from the FY27 price to today: 5% (AB, 8 Dec 2026; was 10%, the workbook''s G35)'
 where broker_id = 'GROWW' and key = 'pat_discount_today';

commit;

-- Check: select broker_id, key, value, note from sb_assumptions where key = 'pat_discount_today' order by 1;
