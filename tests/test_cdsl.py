"""CDSL transaction revenue (src/engine/cdsl.py, src/live/cdsl_run.py) on small synthetic inputs."""
import datetime as dt

import pytest

from src.engine import cdsl as C
from src.engine import publish as P
from src.live import cdsl_run as R

A = {C.A_TARIFF: 3.5, C.A_SHARE: 0.8, C.A_TRAILING: 3}


def days_of(start, end):
    d, out = dt.date.fromisoformat(start), []
    while d <= dt.date.fromisoformat(end):
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def inputs(end='2025-12-31', nse=30e6, bse=3e6, special=()):
    days = days_of('2025-01-01', end)
    cal = [dict(trade_date=d, is_equity_day=True, is_mcx_day=True, special_session='muhurat' if d in special else None)
           for d in days]
    lake = [dict(trade_date=d, dataset=ds, metric='trades', value=v, status='ok')
            for d in days for ds, v in (('nse_cash', nse), ('bse_cash', bse))]
    return lake, cal


def fact(q, cr, status='reviewed'):
    return dict(metric=C.FACT_METRIC, period_key=q, value=cr, status=status, source_ref='test')


FACTS = [fact('Q4 FY 2025', 60), fact('Q1 FY 2026', 62), fact('Q2 FY 2026', 59)]


def test_reported_quarters_add_up_and_open_quarter_uses_trailing_average():
    lake, cal = inputs()
    run = R.live_run_cdsl(lake, cal, FACTS, A)
    res = run['res']
    for f in FACTS:
        tot = sum(r['rev_mn'] for d, r in res['daily'].items() if C.q_of(d) == f['period_key'])
        assert tot == pytest.approx(f['value'] * 10, rel=1e-12)
        assert res['calib'][f['period_key']]['regime'] == 'actual'
    q3 = res['calib']['Q3 FY 2026']
    assert q3['regime'] == 'projected'
    assert q3['ratio_from'] == ['Q4 FY 2025', 'Q1 FY 2026', 'Q2 FY 2026']
    ratios = [res['calib'][f['period_key']]['ratio'] for f in FACTS]
    assert q3['ratio'] == pytest.approx(sum(ratios) / 3)
    # daily arithmetic: trades x share x tariff / ratio
    d = '2025-10-01'
    assert res['daily'][d]['rev_mn'] == pytest.approx(33 * 0.8 * 3.5 / q3['ratio'])
    assert res['daily'][d]['regime'] == 'projected'


def test_ratio_matches_the_workbook_block():
    """'backtesting cash'!AJ171: Q1 FY26 trades 2,345.740864 mn x 0.798 / (618 / 3.5) = 10.601382254291261."""
    t = 2345.740864
    assert t * 0.798 / (618 / 3.5) == pytest.approx(10.601382254291261, rel=1e-12)


def test_share_and_tariff_cancel_in_reported_quarters_and_the_estimate():
    lake, cal = inputs()
    a = R.live_run_cdsl(lake, cal, FACTS, A)['res']
    b = R.live_run_cdsl(lake, cal, FACTS, {**A, C.A_SHARE: 0.7, C.A_TARIFF: 4.4})['res']
    for d in a['daily']:
        assert a['daily'][d]['rev_mn'] == pytest.approx(b['daily'][d]['rev_mn'], rel=1e-12)


def test_out_of_sample_check_on_the_fourth_reported_quarter():
    lake, cal = inputs('2026-03-31')
    facts = FACTS + [fact('Q3 FY 2026', 61)]
    res = R.live_run_cdsl(lake, cal, facts, A)['res']
    c = res['calib']['Q3 FY 2026']
    assert c['check_from'] == ['Q4 FY 2025', 'Q1 FY 2026', 'Q2 FY 2026']
    assert c['check_est_mn'] == pytest.approx(c['cdsl_trades_mn'] * 3.5 / c['check_ratio'])
    assert 'check_est_mn' not in res['calib']['Q2 FY 2026']
    assert res['calib']['Q4 FY 2026']['regime'] == 'projected'


def test_staged_facts_are_refused_unless_previewing():
    lake, cal = inputs()
    staged = [dict(f, status='staged') for f in FACTS]
    with pytest.raises(R.CdslRefused):
        R.live_run_cdsl(lake, cal, staged, A)
    run = R.live_run_cdsl(lake, cal, staged, A, allow_staged=True)
    assert not run['facts_reviewed'] and run['note'].startswith('PREVIEW')


def test_a_missing_bse_day_blocks_and_the_as_of_is_the_last_complete_day():
    lake, cal = inputs()
    lake = [r for r in lake if not (r['dataset'] == 'bse_cash' and r['trade_date'] in ('2025-08-06', '2025-12-31'))]
    run = R.live_run_cdsl(lake, cal, FACTS, A)
    assert run['as_of'] == '2025-12-30'
    assert run['report'].blocking and run['report'].errors[0].key == 'bse_cash:trades'


def test_a_quarter_without_a_fact_inside_the_reported_span_is_refused():
    lake, cal = inputs()
    with pytest.raises(R.CdslRefused):
        R.live_run_cdsl(lake, cal, [fact('Q4 FY 2025', 60), fact('Q2 FY 2026', 59), fact('Q3 FY 2026', 60)], A)


def test_special_sessions_count_in_the_quarter_but_not_the_averages():
    lake, cal = inputs(special=('2025-10-21',))
    run = R.live_run_cdsl(lake, cal, FACTS, A)
    assert run['res']['daily']['2025-10-21']['special']
    q = next(r for r in run['rows'] if r['period_type'] == 'Q' and r['row_label'] == 'Q3 FY 2026')
    normal = [r['rev_mn'] for d, r in run['res']['daily'].items() if C.q_of(d) == 'Q3 FY 2026' and not r['special']]
    assert q['value'] == pytest.approx(sum(normal) / len(normal) / 10)


def test_rows_for_publish():
    lake, cal = inputs()
    run = R.live_run_cdsl(lake, cal, FACTS, A)
    daily = P.cdsl_daily_rows('r', run['daily'])
    assert {r['segment'] for r in daily} == {'txn'} and {r['regime'] for r in daily} == {'actual', 'projected'}
    calib = P.cdsl_calibration_rows('r', run['calib'])
    est = [r for r in calib if r['param'] == 'trades_per_debit' and r['regime'] == 'projected']
    assert est[0]['source_periods'] == 'Q4 FY 2025, Q1 FY 2026, Q2 FY 2026'
    panels = {r['panel'] for r in run['rows']}
    assert panels == {C.PANEL}


def test_the_seed_window_is_two_quarters_and_the_rule_text_follows_it():
    facts, a = R.seed_inputs()
    assert a[C.A_TRAILING] == 2
    lake, cal = inputs('2026-03-31')
    facts = [dict(f, status='reviewed') for f in FACTS + [fact('Q3 FY 2026', 61)]]
    run = R.live_run_cdsl(lake, cal, facts, {**A, C.A_TRAILING: 2})
    assert run['calib']['Q4 FY 2026']['ratio_from'] == ['Q2 FY 2026', 'Q3 FY 2026']
    rows = P.cdsl_calibration_rows('r', run['calib'])
    rule = {(r['period_key'], r['param']): r['rule'] for r in rows}
    assert rule[('Q4 FY 2026', 'trades_per_debit')] == "average of the last 2 reported quarters' ratios"
    assert '/ the 2 prior reported quarters' in rule[('Q3 FY 2026', 'check_estimate_cr')]
