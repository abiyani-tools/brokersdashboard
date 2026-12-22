-- Angel One FY29 MTF QoQ 7% -> 4%, the same as FY28 (AB, 22 Dec 2026). Applied 22 Dec 2026, after
-- assumptions_angel_defaults_2026-12-22.sql. Target: everjfpbnlbcpuarnhob, sb_assumptions.
-- Rollback: value 0.07 on the row.

update public.sb_assumptions set value = 0.04,
       source_ref = 'AB instruction, 22 Dec 2026: MTF 4% QoQ in FY28 and FY29',
       note = 'MTF ADR grows by this each quarter of FY29, from Q4 FY28 (AB, 22 Dec 2026: 4%, the same as FY28; briefly 7% earlier that day, the FY28 MTF rate before). Default of the PAT Predictor page''s FY29 MTF input (in_mtf_qoq_growth_fy29).'
 where broker_id = 'ANGELONE' and key = 'pat_mtf_qoq_growth_fy29' and value = 0.07;
