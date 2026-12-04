"""CDSL daily P/E from price x shares / TTM PAT, STDEV.S bands, run wiring."""
import math
import statistics

import pytest

from src.engine.cdsl_model import valuation as V

# 5 quarters; results dates are Saturdays so the first session to use them is the following Monday
QS = [('Q1', '2023-01-07', 10.0), ('Q2', '2023-02-04', 20.0), ('Q3', '2023-03-04', 30.0), ('Q4', '2023-04-01', 40.0),
      ('Q5', '2023-05-06', 50.0)]
PRICES = [('2023-03-31', 100.0), ('2023-04-03', 100.0), ('2023-05-05', 100.0), ('2023-05-08', 100.0),
          ('2023-05-09', 120.0)]


def test_pe_starts_after_four_quarters_and_steps_on_results_dates():
    out = V.daily_pe(PRICES, QS, ex_date='2099-01-01')
    assert [r['date'] for r in out] == ['2023-04-03', '2023-05-05', '2023-05-08', '2023-05-09']   # 31 Mar: only 3 quarters
    assert out[0]['ttm_pat_cr'] == 100.0 and out[1]['ttm_pat_cr'] == 100.0          # Q1..Q4
    assert out[2]['ttm_pat_cr'] == 140.0 and out[2]['ttm_quarters'] == ['Q2', 'Q3', 'Q4', 'Q5']   # steps Mon 8 May
    assert out[0]['pe'] == pytest.approx(100 * 10.45 / 100.0)
    assert out[2]['pe'] == pytest.approx(100 * 10.45 / 140.0)
    assert out[3]['pe'] == pytest.approx(120 * 10.45 / 140.0)


def test_results_day_itself_uses_the_new_ttm():
    out = V.daily_pe([('2023-05-06', 100.0)], QS, '2099-01-01')
    assert out[0]['ttm_quarters'] == ['Q2', 'Q3', 'Q4', 'Q5']


def test_shares_switch_on_ex_date():
    assert V.shares_on('2024-08-22', '2024-08-23') == 10.45
    assert V.shares_on('2024-08-23', '2024-08-23') == 20.9
    out = V.daily_pe([('2023-05-08', 100.0), ('2023-05-09', 50.0)], QS, ex_date='2023-05-09')
    assert [r['shares_cr'] for r in out] == [10.45, 20.9]
    assert out[0]['pe'] == pytest.approx(100 * 10.45 / 140.0) and out[1]['pe'] == pytest.approx(50 * 20.9 / 140.0)
    assert out[0]['pe'] == pytest.approx(out[1]['pe'])                               # a 1:1 bonus leaves P/E unchanged


def test_nonpositive_ttm_skipped():
    qs = [('a', '2023-01-01', -5.0), ('b', '2023-01-02', 1.0), ('c', '2023-01-03', 1.0), ('d', '2023-01-04', 1.0)]
    assert V.daily_pe([('2023-02-01', 10.0)], qs, '2099-01-01') == []


def test_window_starts_and_month_end_clamp():
    s = V.window_starts('2026-12-04')
    assert s == {'3Y': '2023-12-04', '2Y': '2024-12-04', '1Y': '2025-12-04', '6M': '2026-06-04',
                 'since_2025-04-01': '2025-04-01'}
    assert V._minus('2024-02-29', years=1) == '2023-02-28'


def test_bands_match_hand_stdev_s():
    daily = [{'date': '2026-12-0%d' % i, 'pe': v} for i, v in enumerate([20.0, 22.0, 24.0, 26.0, 28.0], 1)]
    b = V.window_bands(daily, '2026-12-05')['6M']
    m, sd = 24.0, math.sqrt(sum((x - 24.0) ** 2 for x in [20, 22, 24, 26, 28]) / 4)   # n-1 = 4 -> sqrt(10)
    assert sd == pytest.approx(math.sqrt(10)) and sd == pytest.approx(statistics.stdev([20, 22, 24, 26, 28]))
    assert (b['mean'], b['n'], b['from'], b['to']) == (24.0, 5, '2026-12-01', '2026-12-05')
    assert b['plus1'] == pytest.approx(m + sd) and b['minus2'] == pytest.approx(m - 2 * sd)


def test_window_ends_at_latest_close_and_excludes_older_days():
    daily = [{'date': '2023-01-02', 'pe': 100.0}, {'date': '2026-11-02', 'pe': 10.0}, {'date': '2026-12-04', 'pe': 20.0}]
    bands = V.window_bands(daily, '2026-12-04')
    assert bands['1Y']['n'] == 2 and bands['1Y']['mean'] == 15.0 and bands['3Y']['n'] == 2


def test_build_valuation_forward_and_implied():
    ex = [{'ex_date': '2099-01-01'}]
    qs = [{'quarter': q, 'results_date': d, 'pat_cr': p, 'source': 's'} for q, d, p in QS]
    doc = V.build_valuation(PRICES, qs, ex, {'FY27': 10.0, 'FY28': 12.5})
    assert doc['forward']['fwd_pe_fy27'] == pytest.approx(12.0) and doc['forward']['fwd_pe_fy28'] == pytest.approx(9.6)
    assert doc['forward']['date_latest'] == '2023-05-09'
    assert doc['implied_price_fy28']['mean'] == pytest.approx(doc['bands']['3Y']['mean'] * 12.5)
    assert any('No historical forward-P/E bands' in n for n in doc['notes'])
    with pytest.raises(ValueError):
        V.build_valuation(PRICES, qs, [], {'FY27': 1, 'FY28': 1})
