"""The evidence panels the spec lists per tab (src/live/cdsl_evidence_panels.py): shape, and values traced to their source
(workbook cells, data/extracted/*.json facts with pages).  No database."""
import json
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)

from src.live import cdsl_model_publish as P  # noqa: E402

BUILT = P.build_run(named_switches=P.PUBLISHED_SWITCHES)
EV = {r['chart_key']: r['payload'] for r in BUILT['evidence']}
NEW = {'aic': ['m1_index_choice', 'm1_up_down', 'm1_organic_vs_new', 'm1_implied_folios_monthly', 'm2_bo_monthly', 'm2_active_accounts'],
       'txn': ['txn_backtest'], 'ipo': ['ipo_counts_monthly', 'ipo_counts_annual', 'ipo_tariff', 'ipo_appetite_misses'],
       'cas': ['cas_ar_history'],
       'costs': ['costs_ar_evidence', 'costs_history', 'costs_deck_ar_map', 'costs_commentary']}


def _ex(name):
    with open(os.path.join(ROOT, 'data', 'extracted', name)) as fh:
        return json.load(fh)


def test_every_new_panel_is_published_with_source_refs_under_its_tab():
    by = {(r['panel'], r['chart_key']) for r in BUILT['evidence']}
    for panel, keys in NEW.items():
        for k in keys:
            assert (panel, k) in by, (panel, k)
            assert EV[k]['source_refs'] and EV[k]['source_refs'][0].startswith('CDSL_AIC_Method2_Workings.xlsx')
    assert len(by) == len(BUILT['evidence'])                      # no duplicate (panel, chart_key)


def test_up_down_quarters_equal_the_cached_workbook_rows():
    u = EV['m1_up_down']
    up, dn = u['rows']
    c = u['cached_8b']
    assert (up['quarters'], dn['quarters']) == (c['up_quarters'], c['down_quarters']) == (27, 16)
    assert up['avg_organic_qoq'] == pytest.approx(c['up_avg_organic'], abs=1e-9) and round(up['avg_organic_qoq'], 3) == 0.029
    assert dn['avg_organic_qoq'] == pytest.approx(c['down_avg_organic'], abs=1e-9) and round(dn['avg_organic_qoq'], 3) == 0.029
    assert (up['quarters_organic_negative'], dn['quarters_organic_negative']) == (c['up_organic_negative'], c['down_organic_negative'])


def test_organic_vs_new_listing_by_quarter():
    o = EV['m1_organic_vs_new']
    assert len(o['rows']) == 43 and o['rows'][0]['quarter'] == 'Mar-2016' and o['rows'][-1]['quarter'] == 'Sep-2026'
    last = o['rows'][-1]
    assert last['organic_qoq'] == pytest.approx(last['same_cos_this_cr'] / last['same_cos_prior_cr'] - 1, abs=1e-9)   # 8a M = I / H - 1
    assert o['cumulative_organic']['value'] == pytest.approx(o['cumulative_organic']['cached_8b_C40'], abs=1e-9)       # -4.66%
    assert o['cleaned_growth']['value'] == pytest.approx(o['cleaned_growth']['cached_8b_C41'], abs=1e-9)             # +4.98%
    assert round(o['cumulative_organic']['value'], 4) == -0.0466


def test_implied_folios_monthly_ties_to_the_model_k():
    f = EV['m1_implied_folios_monthly']
    fy = {r['avg_fy']: r for r in f['fys']}
    assert fy['FY23']['folios_cr'] == 19.5 and fy['FY23']['months'] == 12                       # FY24 bill, CFO p.14 (FY25-Q4 concall)
    assert fy['FY26']['k_monthly_basis'] == pytest.approx(2.3348, abs=1e-4)                     # build plan 3b: 2.335
    # a monthly value is folios x 100 / accounts
    r = f['rows'][0]
    assert r['implied_folios_per_account'] == pytest.approx(r['folios_cr'] * 100 / r['accounts_lakh'])
    assert fy['FY27']['basis'].startswith('Method 1 nowcast')
    # the mean of the months sits within the min-max band and close to the model's monthly-basis k
    for x in f['fys'][:4]:
        assert x['min'] <= x['mean_of_months'] <= x['max'] and abs(x['mean_of_months'] - x['k_monthly_basis']) < 0.02


def test_monthly_bo_accounts_carry_their_official_source():
    b = EV['m2_bo_monthly']
    assert b['rows'][0]['month'] == '2022-03' and b['rows'][-1]['month'] >= '2026-10'
    assert b['rows'][0]['official_lakh'] == pytest.approx(629.97046) and 'SEBI Monthly Bulletin' in b['rows'][0]['source_ref']
    assert all(r['source_ref'] for r in b['rows'])
    assert b['fy_average_lakh']['FY26'] == pytest.approx(1658.83, abs=0.01)


def test_active_accounts_note_is_source_needed_not_a_number():
    a = EV['m2_active_accounts']
    assert a['status'] == 'source_needed' and '[SOURCE NEEDED' in a['note'] and set(a) == {'status', 'note', 'source_refs'}


def test_txn_backtest_misses_and_revenue_per_trade():
    t = EV['txn_backtest']
    rows = {r['quarter']: r for r in t['rows']}
    assert rows['Q1FY26']['cash_trades_mn'] == pytest.approx(2345.740864)                    # src/engine/cdsl.py docstring (618 / 3.5 ratio basis)
    assert rows['Q3FY25']['miss'] is None and rows['Q4FY25']['miss'] is None
    assert round(rows['Q1FY27']['miss'], 3) == 0.012 and abs(rows['Q2FY27']['miss']) < 0.001      # spec quotes +1.1% and 0.0%
    q = rows['Q2FY27']                                                                          # revenue per trade = charges x 10 / trades
    assert q['revenue_per_trade_rs'] == pytest.approx(q['charges_cr'] * 10 / q['cash_trades_mn'])
    assert q['predicted_cr'] == pytest.approx(q['cash_trades_mn'] / q['ratio_used'] * 3.5 / 10)
    assert {x['quarter'] for x in t['spec_quoted']} == {'Q1FY27', 'Q2FY27'}


def test_ipo_monthly_annual_tariff_and_misses():
    m = EV['ipo_counts_monthly']['rows']
    assert m[0]['month'] == '2023-04' and m[0]['mainboard_ipos'] == 2 and m[0]['sme_ipos'] == 8 and m[-1]['month'] == '2026-10'
    a = {r['fy']: r for r in EV['ipo_counts_annual']['rows']}
    assert a['FY26']['mainboard_ipos'] == 109 and a['FY26']['verified_against_sebi_bulletin']
    assert a['FY14']['mainboard_ipos'] == 2 and not a['FY14']['verified_against_sebi_bulletin'] and 'SOURCE NEEDED' in a['FY14']['check']
    t = {r['item']: r['rs'] for r in EV['ipo_tariff']['rows']}
    assert sorted(t.values()) == [2, 10, 20000] and 'SOURCE NEEDED' in EV['ipo_tariff']['note']
    ms = EV['ipo_appetite_misses']
    cal = EV['ipo_calibration']['rows']
    assert len(ms['rows']) == len(cal) and ms['rows'][0]['miss'] == pytest.approx(cal[0]['actual'] - cal[0]['fitted'])
    assert '1.7 times' in ms['workbook_note'] and ms['retail_subscription']['status'] == 'source_needed'


def test_cas_ar_history_matches_the_spec_and_the_facts():
    rows = {r['fy']: r for r in EV['cas_ar_history']['rows']}
    assert [round(rows[fy]['ecas_income_cr'], 1) for fy in ('FY21', 'FY22', 'FY23', 'FY24', 'FY25', 'FY26')] == [12.6, 16.2, 22.9, 34.2, 46.9, 50.3]
    assert round(rows['FY21']['ecas_cost_ratio'], 2) == 0.37 and round(rows['FY26']['ecas_cost_ratio'], 2) == 0.16
    assert [round(rows[fy]['evoting_cost_ratio'], 2) for fy in ('FY22', 'FY23', 'FY24', 'FY25', 'FY26')] == [0.24, 0.20, 0.24, 0.23, 0.22]
    r = rows['FY26']
    assert r['ecas_income_per_account_rs'] == pytest.approx(r['ecas_income_cr'] * 100 / r['avg_cdsl_accounts_lakh'])
    assert rows['FY22']['ecas_income_per_account_rs'] is None and rows['FY21']['evoting_cost_ratio'] is None   # no source: shown as [SOURCE NEEDED]
    assert 'p.321' in rows['FY26']['ecas_income_src'] and 'note 19' in rows['FY26']['ecas_income_src']


def test_costs_ar_evidence_has_pages_and_per_head_matches_the_spec():
    e = EV['costs_ar_evidence']
    ln = {x['line']: x for x in e['lines']}
    assert {fy for fy in ln['emp']['by_fy']} == {'FY21', 'FY22', 'FY23', 'FY24', 'FY25', 'FY26'}
    assert [ln['headcount']['by_fy'][fy]['value'] for fy in sorted(ln['headcount']['by_fy'])] == [221, 246, 279, 335, 403, 494]
    for x in e['lines']:
        for v in x['by_fy'].values():
            assert v['parts'] and all(p['page'] and p['source_ref'] for p in v['parts'])
    assert [round(p['cost_per_head_lakh'], 2) for p in e['cost_per_head']] == [26.12, 26.13, 27.56, 29.47]       # spec 3.5, FY23-FY26
    assert [(n['fy'], n['increment']) for n in e['nrc_increment']] == [('FY24', 0.1), ('FY25', 0.1), ('FY26', 0.092)]
    assert 'SOURCE NEEDED' in e['ipf_unexplained']


def test_costs_history_mapping_and_commentary():
    h = EV['costs_history']
    assert h['annual_ar']['it']['FY26'] == pytest.approx(162.2206, abs=1e-3)
    assert [round(x['it_share_of_income'], 3) for x in h['it_share_of_total_income'] if x['fy'] in ('FY24', 'FY25', 'FY26')] == [0.070, 0.094, 0.131]
    assert h['quarterly_deck']['it'][0]['quarter'] == 'Q1FY23' and all(x['source_ref'] for x in h['quarterly_deck']['it'])
    m = EV['costs_deck_ar_map']
    for r in m['rows']:
        if r['itemised']:
            assert abs(r['diff_cr']) < 0.05, r                       # employee, IT, SEBI/IPF(+DP incentive): AR sums equal the deck
    g = {x['fy']: x for x in m['sebi_ipf_growth']}
    assert abs(g['FY25']['deck_sebi_ipf_yoy'] - 0.321) < 0.001 and abs(g['FY25']['ar_sebi_ipf_dp_yoy'] - g['FY25']['deck_sebi_ipf_yoy']) < 0.001
    c = EV['costs_commentary']
    pages = {(i['quarter'], i['page']) for i in c['items']}
    assert pages == {('FY27-Q1', 5), ('FY27-Q2', 7), ('FY26-Q4', 11), ('FY26-Q4', 9), ('FY25-Q4', 5)}
    assert all(len(i['excerpt'].split()) <= 15 for i in c['items'])
    assert [round(x['it_share'], 3) for x in c['claim_vs_data']['data']] == [0.070, 0.094, 0.131]


def test_content_hash_covers_the_new_panels_and_is_stable():
    h = P.content_hash(BUILT)
    assert h == P.content_hash(P.build_run(named_switches=P.PUBLISHED_SWITCHES))
    ev2 = json.loads(json.dumps(BUILT['evidence']))
    ev2[-1]['payload']['source_refs'] = ['x']
    assert P.content_hash(dict(BUILT, evidence=ev2)) != h


def test_index_choice_ties_to_the_section_a_equation():
    ic = EV['m1_index_choice']
    used = ic['rows'][0]
    assert used['used'] and used['n'] == 19
    assert used['r2'] == pytest.approx(EV['m1_regression']['r2'], abs=1e-9)
    by = {r['label'][:20]: round(r['correlation'], 2) for r in ic['rows']}
    assert list(by.values()) == [0.80, 0.88, 0.12, 0.30]
    assert [round(a['correlation'], 2) for a in ic['annual']] == [0.47, 0.48]


def test_pl_history_fills_the_years_before_the_run_filings_first():
    from src.live.cdsl_evidence_panels import pl_history
    p = pl_history()
    a, q = p['annual'], p['quarterly']
    # years before the run only: FY19-FY24, Q1 FY23-Q4 FY24
    assert all(set(d) <= {'FY19', 'FY20', 'FY21', 'FY22', 'FY23', 'FY24'} for d in a.values())
    assert all(set(d) == {'Q%d FY%d' % (n, y) for y in (23, 24) for n in (1, 2, 3, 4)} for d in q.values())
    # FY23-FY24 from filings, FY19-FY22 from the vendor; every number has a source
    assert a['r47']['FY23']['type'] == 'annual_report' and abs(a['r47']['FY23']['v'] - 275.96) < 0.01
    assert a['r47']['FY21'] == {'v': 201, 'type': 'data_vendor', 'src': a['r47']['FY21']['src']} and 'StockScans' in a['r47']['FY21']['src']
    assert all(c['src'] for d in list(a.values()) + list(q.values()) for c in d.values())
    # EPS before the 1:1 bonus is halved and marked derived; FY24 was restated by CDSL
    assert a['r50']['FY23']['type'] == 'derived' and abs(a['r50']['FY23']['v'] - 26.41 / 2) < 1e-9
    assert a['r50']['FY24']['type'] == 'annual_report' and q['r50']['Q2 FY24']['type'] == 'results_filing'
    assert q['r50']['Q1 FY23']['type'] == 'derived'
    # operating revenue = the four filed revenue lines; total income for vendor years = revenue + other income
    assert abs(a['r31']['FY24']['v'] - sum(a[r]['FY24']['v'] for r in ('r23', 'r24', 'r25', 'r26'))) < 1e-9
    assert a['r30']['FY22']['v'] == 551 + 53.2 and a['r30']['FY22']['type'] == 'data_vendor'


def test_vendor_history_ties_to_the_filings_where_both_exist():
    from src.live.cdsl_evidence_panels import _filed_facts, _load
    filed = _filed_facts()
    ss = {(f['metric'], f['period_key']): f['value'] for f in _load('cdsl_pl_history_stockscans.json')['facts']}
    for fy in ('FY 2023', 'FY 2024', 'FY 2025', 'FY 2026'):
        for v, fl in (('pat', 'pat'), ('pbt', 'pbt'), ('tax', 'tax'), ('employee', 'employee')):
            assert abs(ss[('cdsl_ss_%s_cr' % v, fy)] - filed[('cdsl_pl_%s_cr' % fl, 'FY', fy)]['value']) <= 1.0, (v, fy)


def test_pl_history_other_income_is_on_the_model_basis():
    # r27 = total income less the four revenue lines, as in the run (the AR's narrower "other income" is not used)
    from src.live.cdsl_evidence_panels import pl_history
    p = pl_history()
    for rows in (p['annual'], p['quarterly']):
        for per, c in rows['r27'].items():
            assert abs(c['v'] - (rows['r30'][per]['v'] - rows['r31'][per]['v'])) < 1e-9, per
    assert set(p['annual']['r27']) == {'FY23', 'FY24'}       # no split for the vendor years


def test_pl_history_aic_from_the_annual_reports():
    from src.live import cdsl_evidence_panels as EP
    h = EP.pl_history()['annual']
    assert {k: h['r23'][k]['v'] for k in ('FY20', 'FY21', 'FY22', 'FY23')} == {'FY20': 77.48, 'FY21': 86.12, 'FY22': 115.4, 'FY23': 183.22}
    assert 'p.194' in h['r23']['FY21']['src'] and 'p.263' in h['r23']['FY22']['src']
    assert 'FY19' not in h['r23']                                    # no annual report on file: left out
    assert 'FY22' not in h.get('r31', {})                            # the other revenue lines are not filed for FY22
