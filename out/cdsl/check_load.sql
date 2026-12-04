-- Read-only check after the CDSL migration and the four load files. Expected counts in the right-hand comments.
select 'series (excl. prices)' as what, count(*) from public.sb_cdsl_series where series_key <> 'cdsl_nse_close'  -- 353
union all select 'nse closes', count(*) from public.sb_cdsl_series where series_key = 'cdsl_nse_close'               -- 911
union all select 'assumptions', count(*) from public.sb_cdsl_assumptions                                              -- 77
union all select 'facts', count(*) from public.sb_disclosure_facts
  where broker_id = 'CDSL' and reviewed_at::date = '2026-12-04'                                                       -- 786
union all select 'restated links', count(*) from public.sb_disclosure_facts
  where broker_id = 'CDSL' and supersedes is not null                                                                 -- 52 (0 if no supersedes column)
union all select 'sb_brokers CDSL', count(*) from public.sb_brokers where broker_id = 'CDSL'                          -- 1
union all select 'model lines (expect 0)', count(*) from public.sb_cdsl_model_lines                                   -- 0
union all select 'valuation (expect 0)', count(*) from public.sb_cdsl_valuation;                                      -- 0
