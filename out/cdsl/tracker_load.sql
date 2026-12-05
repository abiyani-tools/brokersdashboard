-- CDSL transaction tracker inputs (seed/build_cdsl_tracker_sql.py). NOT YET APPLIED: AB pastes it and runs it.
-- What it does, in one transaction:
--   (1) aborts if CDSL 'cdsl_txn_charges_cr' facts or any of the 3 tracker assumptions already exist;
--   (2) inserts 8 facts into sb_disclosure_facts, status 'reviewed' (AB, 5 Dec 2026; out/checks/cdsl_txn_facts_review.md);
--   (3) inserts 3 assumptions into sb_assumptions (broker CDSL): cdsl_tariff_rs_per_debit, cdsl_share_of_trades, cdsl_trailing_quarters.
-- Rolling back:
--   delete from sb_disclosure_facts where broker_id = 'CDSL' and metric = 'cdsl_txn_charges_cr';
--   delete from sb_assumptions where broker_id = 'CDSL' and key in ('cdsl_tariff_rs_per_debit', 'cdsl_share_of_trades', 'cdsl_trailing_quarters');

begin;

do $$
begin
  if exists (select 1 from sb_disclosure_facts where broker_id = 'CDSL' and metric = 'cdsl_txn_charges_cr') then
    raise exception 'CDSL transaction-charge facts are already loaded; nothing done';
  end if;
  if exists (select 1 from sb_assumptions where broker_id = 'CDSL' and key in ('cdsl_tariff_rs_per_debit', 'cdsl_share_of_trades', 'cdsl_trailing_quarters')) then
    raise exception 'CDSL tracker assumptions are already loaded; nothing done';
  end if;
end $$;

insert into sb_disclosure_facts (broker_id, period_type, period_key, metric, segment, value, unit, page, table_label, source_ref, extracted_by, status, reviewed_at, note) values
  ('CDSL', 'Q', 'Q3 FY 2025', 'cdsl_txn_charges_cr', '', 59, 'Rs Cr', 18, 'Financial performance (Standalone): Transactions Charges', 'CDSL investor presentation Q1 FY26 (NSE 26 Jul 2025, CDSL_26072025144746_IntimationInvestorPresentation.pdf, sha256 16e6a383b0ba2804…) p.18, Q3FY25 column: 81 + 59 + 58 + 37 = 235 total income', 'claude', 'reviewed', '2026-12-05'::timestamptz, 'url: https://nsearchives.nseindia.in/corporate/CDSL_26072025144746_IntimationInvestorPresentation.pdf'),
  ('CDSL', 'Q', 'Q4 FY 2025', 'cdsl_txn_charges_cr', '', 49, 'Rs Cr', 18, 'Financial performance (Standalone): Transactions Charges', 'CDSL investor presentation Q1 FY26 (NSE 26 Jul 2025, CDSL_26072025144746_IntimationInvestorPresentation.pdf, sha256 16e6a383b0ba2804…) p.18, Q4FY25 column: 87 + 49 + 25 + 44 = 205 total income', 'claude', 'reviewed', '2026-12-05'::timestamptz, 'url: https://nsearchives.nseindia.in/corporate/CDSL_26072025144746_IntimationInvestorPresentation.pdf'),
  ('CDSL', 'Q', 'Q1 FY 2026', 'cdsl_txn_charges_cr', '', 62, 'Rs Cr', 18, 'Financial performance (Standalone): Transactions Charges', 'CDSL investor presentation Q1 FY26 (NSE 26 Jul 2025, CDSL_26072025144746_IntimationInvestorPresentation.pdf, sha256 16e6a383b0ba2804…) p.18, Q1FY26 column: 114 + 62 + 21 + 62 + 53 = 312 total income', 'claude', 'reviewed', '2026-12-05'::timestamptz, 'url: https://nsearchives.nseindia.in/corporate/CDSL_26072025144746_IntimationInvestorPresentation.pdf'),
  ('CDSL', 'Q', 'Q2 FY 2026', 'cdsl_txn_charges_cr', '', 59, 'Rs Cr', 18, 'Financial performance (Standalone): Transactions Charges', 'CDSL investor presentation Q2 FY26 (NSE 1 Nov 2025, CDSL_01112025150330_InvestorPresentationFinal_Signed.pdf, sha256 bcb184cb4e989b5f…) p.18, Q2FY26 column: 115 + 59 + 62 + 54 = 290 total income', 'claude', 'reviewed', '2026-12-05'::timestamptz, 'url: https://nsearchives.nseindia.in/corporate/CDSL_01112025150330_InvestorPresentationFinal_Signed.pdf'),
  ('CDSL', 'Q', 'Q3 FY 2026', 'cdsl_txn_charges_cr', '', 60, 'Rs Cr', 18, 'Financial performance (Standalone): Transactions Charges', 'CDSL investor presentation Q3 FY26 (NSE 31 Jan 2026, CDSL_31012026152749_InvestorpresentationSD_02012026.pdf, sha256 9c4502a9b540d4be…) p.18, Q3FY26 column: 113 + 60 + 59 + 47 = 279 total income', 'claude', 'reviewed', '2026-12-05'::timestamptz, 'url: https://nsearchives.nseindia.in/corporate/CDSL_31012026152749_InvestorpresentationSD_02012026.pdf'),
  ('CDSL', 'Q', 'Q4 FY 2026', 'cdsl_txn_charges_cr', '', 59, 'Rs Cr', 18, 'Financial performance (Standalone): Transactions Charges', 'CDSL investor presentation Q4 FY26 (NSE 2 May 2026, CDSL_02052026161257_NSEIntimation_InvestorPresentation.pdf, sha256 e5171db3e83e28d2…) p.18, Q4FY26 column: 114 + 59 + 17 + 25 = 215 total income', 'claude', 'reviewed', '2026-12-05'::timestamptz, 'url: https://nsearchives.nseindia.in/corporate/CDSL_02052026161257_NSEIntimation_InvestorPresentation.pdf'),
  ('CDSL', 'Q', 'Q1 FY 2027', 'cdsl_txn_charges_cr', '', 66, 'Rs Cr', 18, 'Financial performance (Standalone): Transactions Charges', 'CDSL investor presentation Q1 FY27 (NSE 1 Aug 2026, CDSL_01082026134647_NSEIntimation_InvestorPresentation.pdf, sha256 3923fe1b0b46c992…) p.18, Q1FY27 column: 128 + 66 + 27 + 40 + 66 = 327 total income', 'claude', 'reviewed', '2026-12-05'::timestamptz, 'url: https://nsearchives.nseindia.in/corporate/CDSL_01082026134647_NSEIntimation_InvestorPresentation.pdf'),
  ('CDSL', 'Q', 'Q2 FY 2027', 'cdsl_txn_charges_cr', '', 68, 'Rs Cr', 18, 'Financial performance (Standalone): Transactions Charges', 'CDSL investor presentation Q2 FY27 (NSE 31 Oct 2026, CDSL_31102026155542_CDSL_InvestorPresentation_Signed.pdf, sha256 10e58ea8cb737b0e…) p.18, Q2FY27 column: 129 + 68 + 102 + 18 + 42 = 359 total income', 'claude', 'reviewed', '2026-12-05'::timestamptz, 'url: https://nsearchives.nseindia.in/corporate/CDSL_31102026155542_CDSL_InvestorPresentation_Signed.pdf');

insert into sb_assumptions (broker_id, key, value, value_text, unit, source_ref, note) values
  ('CDSL', 'cdsl_tariff_rs_per_debit', 3.5, NULL, 'Rs per debit', 'CDSL''s charge per demat debit from Oct 2024 (about Rs 4.4 before): AB''s 20260421_CDSL vF PA.xlsx, Tracker!V40 (management meeting, Mar 2025). [SOURCE NEEDED: CDSL tariff circular]. It cancels in a reported quarter, and every quarter published here (from Q3 FY25) is at this rate.', NULL),
  ('CDSL', 'cdsl_share_of_trades', 0.8, NULL, 'fraction', 'AB''s brokers workbook, ''backtesting cash''!AE173 (CDSL market share, Q3 FY26). It cancels in a reported quarter, and since it is the same in every quarter it also cancels from the trailing ratio.', NULL),
  ('CDSL', 'cdsl_trailing_quarters', 2, NULL, 'quarters', 'AB, 24 Nov 2026: a quarter CDSL has not reported uses the average trades-per-debit ratio of the last 2 reported quarters (switched from 3 after the out-of-sample backtest: on Q3 FY26-Q2 FY27 the 2-quarter window missed by 4.7% on average against 8.0% for 3).', NULL);

commit;

-- Check (expect 8 and 3):
select (select count(*) from sb_disclosure_facts where broker_id = 'CDSL' and metric = 'cdsl_txn_charges_cr' and status = 'reviewed') as facts,
       (select count(*) from sb_assumptions where broker_id = 'CDSL' and key in ('cdsl_tariff_rs_per_debit', 'cdsl_share_of_trades', 'cdsl_trailing_quarters')) as assumptions;
