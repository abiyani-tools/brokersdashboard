"""Parity → live switches (LIVE_SPEC §4). Each switch is exact and isolated; no switches = parity."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src.engine.inputs import load_snapshot, Inputs
from src.engine import calibrate, daily, switches as SW

ROOT = os.path.join(os.path.dirname(__file__), '..')
SNAP = os.path.join(ROOT, 'snapshot', 'db_snapshot_2026-10-23.json')
REVIEWED = os.path.join(ROOT, 'snapshot', 'facts_reviewed_2026-10-23.json')


@pytest.fixture(scope='module')
def parity():
    return load_snapshot(SNAP)


@pytest.fixture(scope='module')
def with_a():
    return load_snapshot(SNAP, 'a', REVIEWED)


def test_reviewed_snapshot_is_the_178_reviewed_facts():
    facts = json.load(open(REVIEWED))['facts']
    assert len(facts) == 178 and {f['status'] for f in facts} == {'reviewed'}
    assert sorted(f['fact_id'] for f in facts) == list(range(478, 656))


def test_no_switches_is_parity(parity):
    assert parity.switches == frozenset() and parity.overrides == {}
    assert parity.ws('J', 8) == 36


def test_switch_a_replaces_j8_with_the_reviewed_fact(parity, with_a):
    assert with_a.overrides == {('Working sheet - Angel One', 'J', 8): (35, 596, 'a')}
    assert with_a.ws('J', 8) == 35
    # Commodities!AI11 = J17 × J99 / J8: the fixed take rate rises by exactly 36/35
    tr_parity, q = daily.run(parity)['calib']['comm_take_rate']
    tr_a, _ = daily.run(with_a)['calib']['comm_take_rate']
    assert q == 'Q3 FY 2026'
    assert tr_parity == pytest.approx(22.29495, rel=1e-6)
    assert tr_a / tr_parity == pytest.approx(36 / 35, rel=1e-12)
    # row 10: Q3 FY26 F&O share of orders = 277 / (277 + 68 + J8)
    assert calibrate.take_rates(with_a)['Q3 FY 2026']['fo_pct'] == pytest.approx(277 / 380, rel=1e-12)
    assert calibrate.take_rates(parity)['Q3 FY 2026']['fo_pct'] == pytest.approx(277 / 381, rel=1e-12)


def test_switch_a_moves_only_commodity_and_fo(parity, with_a):
    a, b = daily.run(parity)['daily'], daily.run(with_a)['daily']
    for seg, key in (('cash', 'rev_mn'), ('mtf', 'gross_cr')):
        assert all(a[seg][d][key] == b[seg][d][key] for d in a[seg])
    assert all(b['comm'][d]['rev_mn'] / a['comm'][d]['rev_mn'] == pytest.approx(36 / 35, rel=1e-12)
               for d in a['comm'] if a['comm'][d]['rev_mn'])
    # F&O: Q3 FY26 days rise by 381/380 (their own F&O %), Q4 FY26 days do not move
    assert b['fo']['2025-11-03']['rev_mn'] / a['fo']['2025-11-03']['rev_mn'] == pytest.approx(381 / 380, rel=1e-12)
    assert b['fo']['2026-02-02']['rev_mn'] == a['fo']['2026-02-02']['rev_mn']


def test_a_switch_needs_a_reviewed_fact():
    snap = json.load(open(SNAP))
    reviewed = [f for f in json.load(open(REVIEWED))['facts'] if f['fact_id'] != 596]
    with pytest.raises(SW.SwitchError, match='no reviewed fact'):
        Inputs(snap, 'a', reviewed)


def test_unknown_and_unimplemented_switches_are_refused():
    snap = json.load(open(SNAP))
    with pytest.raises(SW.SwitchError, match='unknown'):
        Inputs(snap, 'z', [])
    with pytest.raises(SW.SwitchError, match='unknown'):
        Inputs(snap, 'x', [])


def test_cumulative_order():
    assert SW.cumulative('a') == (frozenset(), frozenset('a'))
    assert SW.cumulative('c') == (frozenset('ab'), frozenset('abc'))


@pytest.fixture(scope='module')
def with_ab():
    return load_snapshot(SNAP, 'ab', REVIEWED)


def test_switch_b_replaces_the_21_revenue_mix_cells(with_ab):
    b = {c: v for c, v in with_ab.overrides.items() if v[2] == 'b'}
    assert len(b) == 21 and {c[2] for c in b} == {15, 16, 17} and {c[1] for c in b} == set('FGHIJKM')
    assert with_ab.ws('J', 17) == 0.061 and with_ab.ws('M', 16) == 0.086 and with_ab.ws('F', 15) == 0.525


def test_switch_b_daily_ratios_are_the_mix_ratios(with_a, with_ab):
    a, b = daily.run(with_a)['daily'], daily.run(with_ab)['daily']
    ratio = lambda seg, d, k='rev_mn': b[seg][d][k] / a[seg][d][k]
    # commodity: fixed Q3 FY26 take rate, J17 0.06 -> 0.061, on every day
    assert all(ratio('comm', d) == pytest.approx(0.061 / 0.06, rel=1e-12) for d in a['comm'] if a['comm'][d]['rev_mn'])
    # F&O Q3 FY26 days use their own quarter's take rate: J15 0.44 -> 0.443
    assert ratio('fo', '2025-11-03') == pytest.approx(0.443 / 0.44, rel=1e-12)
    # cash Q1 FY27 is an actual quarter: M16 0.09 -> 0.086
    assert ratio('cash', '2026-05-04') == pytest.approx(0.086 / 0.09, rel=1e-12)
    # cash projected quarters: average of the last three quarters' take rates (Q3 FY26..Q1 FY27)
    assert ratio('cash', '2026-08-03') == pytest.approx(16.5122 / 16.7752, rel=1e-4)
    assert all(a['mtf'][d]['gross_cr'] == b['mtf'][d]['gross_cr'] for d in a['mtf'])


@pytest.fixture(scope='module')
def with_abc():
    return load_snapshot(SNAP, 'abc', REVIEWED)


def test_switch_c_unfreezes_bse_contracts_from_the_lake(with_ab, with_abc):
    days = with_abc.market_overrides[('bse_fo', 'contracts')]
    assert len(days) == 15 and min(days) == '2026-09-29' and max(days) == '2026-10-21'
    assert days['2026-10-01'] == (512976127, 'ok')
    assert all(with_ab.series('bse_fo', 'contracts')[d] == 18962859 for d in days)
    assert with_abc.status('bse_fo', 'contracts')['2026-10-01'] == 'ok'
    assert with_ab.status('bse_fo', 'contracts')['2026-10-01'] == 'imputed'


def test_switch_c_scales_each_day_by_its_market_volume(with_ab, with_abc):
    a, b = daily.run(with_ab)['daily']['fo'], daily.run(with_abc)['daily']['fo']
    nse = with_ab.series('nse_fo', 'contracts')
    old, new = with_ab.series('bse_fo', 'contracts'), with_abc.series('bse_fo', 'contracts')
    changed = {d for d in a if b[d]['rev_mn'] != a[d]['rev_mn']}
    assert changed == set(with_abc.market_overrides[('bse_fo', 'contracts')])
    for d in changed:   # same contracts/order, share and take rate: revenue ∝ NSE + BSE contracts
        assert b[d]['rev_mn'] / a[d]['rev_mn'] == pytest.approx((nse[d] + new[d]) / (nse[d] + old[d]), rel=1e-12)


def test_switch_d_drops_special_sessions_from_averages_only():
    from statistics import mean
    from src.engine import bridge as B
    from src.engine.inputs import fy_month_of
    I_c = load_snapshot(SNAP, 'abc', REVIEWED)
    I_d = load_snapshot(SNAP, 'abcd', REVIEWED)
    assert SW.excluded_dates(I_c) == set()
    assert SW.excluded_dates(I_d) == {'2023-11-12', '2024-01-20', '2024-03-02', '2024-05-18', '2024-11-01', '2025-02-01',
                                      '2025-10-21', '2026-02-01'}
    t_c, r_c, _ = B.adr(I_c)
    t_d, r_d, _ = B.adr(I_d)
    assert r_c['daily'] == r_d['daily']                       # daily rows (and totals) untouched
    fo = {d: r['rev_mn'] / 10 for d, r in r_d['daily']['fo'].items() if fy_month_of(d) == 'FY 2026 October'}
    assert t_c[('M', 'FY 2026 October', 'F&O')] == pytest.approx(mean(fo.values()), rel=1e-12)
    assert t_d[('M', 'FY 2026 October', 'F&O')] == pytest.approx(
        mean(v for d, v in fo.items() if d != '2025-10-21'), rel=1e-12)
    # MTF keeps special sessions (AB, 23 Oct 2026): its averages do not move
    for p_, k in B.PERIODS:
        assert t_c[(p_, k, 'MTF')] == t_d[(p_, k, 'MTF')]
    for k in ('FY 2027', 'Q2 FY 2027', 'FY 2027 October'):   # no special session in FY27 to date
        p = 'FY' if k == 'FY 2027' else ('Q' if k.startswith('Q') else 'M')
        assert t_c[(p, k, 'Consolidated')] == t_d[(p, k, 'Consolidated')]


def test_switch_e_projected_cash_days_use_the_monthly_share():
    I_d = load_snapshot(SNAP, 'abcd', REVIEWED)
    I_e = load_snapshot(SNAP, 'abcde', REVIEWED)
    a, b = daily.run(I_d)['daily']['cash'], daily.run(I_e)['daily']['cash']
    changed = sorted(d for d in a if b[d]['rev_mn'] != a[d]['rev_mn'])
    assert changed[0] == '2026-07-01' and changed[-1] == '2026-10-21' and len(changed) == 78
    assert all(a[d]['regime'] == 'projected' for d in changed)
    want = {'07': 0.171, '08': 0.17, '09': 0.162, '10': 0.162}   # Oct: latest disclosed month (Sep)
    for d in changed:
        assert b[d]['share'] == pytest.approx(want[d[5:7]], rel=1e-12)
        assert b[d]['rev_mn'] / a[d]['rev_mn'] == pytest.approx(want[d[5:7]] / 0.174, rel=1e-12)
    assert SW.monthly_share(I_e.facts, 'share_cash', 'FY 2027 October') == (0.162, 'FY 2027 September', 561)


def test_switch_f_each_quarter_uses_its_own_commodity_take_rate():
    from src.engine.inputs import q_of
    I_e = load_snapshot(SNAP, 'abcde', REVIEWED)
    I_f = load_snapshot(SNAP, 'abcdef', REVIEWED)
    ra, rb = daily.run(I_e), daily.run(I_f)
    a, b = ra['daily']['comm'], rb['daily']['comm']
    rates = {q: v[0] for q, v in rb['calib']['comm_take_rate_q'].items()}
    fixed = ra['calib']['comm_take_rate'][0]                         # Q3 FY26 after a + b: 23.3141
    assert fixed == pytest.approx(0.061 * 13376.97 / 35, rel=1e-12)
    assert rates['Q4 FY 2026'] == pytest.approx(0.065 * 14672.46 / 43, rel=1e-12)
    assert rates['Q2 FY 2025'] == pytest.approx(0.037 * 15160 / 23, rel=1e-12)   # reviewed mix, no cell
    want = {'Q1 FY 2025': rates['Q2 FY 2025'], 'Q2 FY 2027': rates['Q1 FY 2027'], 'Q3 FY 2027': rates['Q1 FY 2027']}
    for d in a:
        if not a[d]['rev_mn']:
            continue
        q = q_of(d)
        assert b[d]['rev_mn'] / a[d]['rev_mn'] == pytest.approx(want.get(q, rates.get(q, fixed)) / fixed, rel=1e-12)
    assert b['2024-05-02']['regime'] == 'projected'                  # Q1 FY25: no own rate (flagged)
    assert all(b[d]['rev_mn'] == a[d]['rev_mn'] for d in a if q_of(d) == 'Q3 FY 2026')


def test_switch_g_mtf_gross_everywhere_plus_a_net_panel():
    from src.engine import bridge as B
    I_f = load_snapshot(SNAP, 'abcdef', REVIEWED)
    I_g = load_snapshot(SNAP, 'abcdefg', REVIEWED)
    t_f, r_f, s_f = B.adr(I_f)
    t_g, r_g, s_g = B.adr(I_g)
    assert r_f['daily'] == r_g['daily']                                   # presentation only
    assert all(t_g[k] == v for k, v in t_f.items())                       # FY / Q / M unchanged
    net = I_g.assume['mtf_net_factor'][0]
    assert net == 0.45
    for p, k in B.PERIODS:
        assert t_g[(p, k, 'MTF (net)')] == pytest.approx(net * t_g[(p, k, 'MTF')], rel=1e-12)
    # weekday tables: MTF switches from net to gross (x 1/0.45); Consolidated moves by the same amount
    for day in ('Monday', 'Thursday'):
        before, after = s_f[('MTF', 'Weekday', day)], s_g[('MTF', 'Weekday', day)]
        assert after == pytest.approx(before / net, rel=1e-12)
        assert s_g[('Consolidated', 'Weekday', day)] - s_f[('Consolidated', 'Weekday', day)] == pytest.approx(after - before, rel=1e-12)
    assert s_g[('MTF (net)', 'Weekday', 'Monday')] == pytest.approx(s_f[('MTF', 'Weekday', 'Monday')], rel=1e-12)
    # week tables already used gross: unchanged
    assert s_g[('Consolidated', 'Week', 'Last 5 trading days')] == s_f[('Consolidated', 'Week', 'Last 5 trading days')]


def test_switch_h_adds_q2_fy27_as_an_actual_quarter():
    from statistics import mean
    from src.engine.inputs import q_of
    I_g = load_snapshot(SNAP, 'abcdefg', REVIEWED)
    I_h = load_snapshot(SNAP, 'abcdefgh', REVIEWED)
    col = SW.H_COL
    assert {r: I_h.ws(col, r) for r in (6, 7, 8, 15, 16, 17, 40, 99)} == \
        {6: 256, 7: 66, 8: 45, 15: 0.387, 16: 0.087, 17: 0.071, 40: 0.168, 99: 14315}
    assert (I_h.ws('C', SW.H_ROW2), I_h.ws('F', SW.H_ROW2)) == (366.46, 45)
    assert I_h.pin('cash_last_actual_quarter')[1] == 'Q2 FY 2027' and I_g.pin('cash_last_actual_quarter')[1] == 'Q1 FY 2027'

    rg, rh = daily.run(I_g), daily.run(I_h)
    tr = rh['calib']['take_rates']
    assert tr['Q2 FY 2027']['take_rate_fo'] == pytest.approx(0.387 * 14315 / 256, rel=1e-12)
    assert tr['Q2 FY 2027']['take_rate_cash'] == pytest.approx(0.087 * 14315 / 66, rel=1e-12)
    assert tr['Q2 FY 2027']['take_rate_comm'] == pytest.approx(0.071 * 14315 / 45, rel=1e-12)
    # F&O: actual through Q2 FY27, Q3 FY27 = average of the last three quarters
    fo_tr = rh['calib']['fo_take_rate']
    assert fo_tr['Q2 FY 2027'][1] == 'actual'
    assert fo_tr['Q3 FY 2027'][0] == pytest.approx(mean(tr[q]['take_rate_fo'] for q in ('Q4 FY 2026', 'Q1 FY 2027', 'Q2 FY 2027')), rel=1e-12)
    # cash: Q2 FY27 actual with the quarterly share; Q3 FY27 averages the last three quarters
    cq = rh['calib']['cash_quarter']
    assert cq['Q2 FY 2027']['regime'] == 'actual' and cq['Q2 FY 2027']['share'] == 0.168
    assert cq['Q3 FY 2027']['take_rate'] == pytest.approx(mean(cq[q]['take_rate'] for q in ('Q4 FY 2026', 'Q1 FY 2027', 'Q2 FY 2027')), rel=1e-12)
    # MTF: Q2 FY27 share = disclosed book / daily industry average; Q3 FY27 = average of the last six quarters
    mq = rh['calib']['mtf_quarter']
    assert mq['Q2 FY 2027']['angel_book_cr'] == pytest.approx(7453.0, rel=1e-12)
    assert mq['Q2 FY 2027']['share'] == pytest.approx(7453.0 / mq['Q2 FY 2027']['industry_avg_cr'], rel=1e-12)
    six = ('Q1 FY 2026', 'Q2 FY 2026', 'Q3 FY 2026', 'Q4 FY 2026', 'Q1 FY 2027', 'Q2 FY 2027')
    assert mq['Q3 FY 2027']['share'] == pytest.approx(mean(mq[q]['share'] for q in six), rel=1e-12)
    # commodity (switch f): Jul-Oct days move from Q1 FY27's rate to Q2 FY27's own
    a, b = rg['daily']['comm'], rh['daily']['comm']
    ratio = tr['Q2 FY 2027']['take_rate_comm'] / tr['Q1 FY 2027']['take_rate_comm']
    for d in b:
        if q_of(d) in ('Q2 FY 2027', 'Q3 FY 2027') and a[d]['rev_mn']:
            assert b[d]['rev_mn'] / a[d]['rev_mn'] == pytest.approx(ratio, rel=1e-12)
    # nothing before April 2026 moves
    for seg, key in (('fo', 'rev_mn'), ('cash', 'rev_mn'), ('comm', 'rev_mn'), ('mtf', 'gross_cr')):
        assert all(rg['daily'][seg][d][key] == rh['daily'][seg][d][key] for d in rg['daily'][seg] if d < '2026-04-01')


def test_switch_i_monthly_inputs_run_to_september():
    from statistics import mean
    I_h = load_snapshot(SNAP, 'abcdefgh', REVIEWED)
    I_i = load_snapshot(SNAP, 'abcdefghi', REVIEWED)
    ch, ci = daily.run(I_h)['calib'], daily.run(I_i)['calib']
    fo, cm = ci['fo_month'], ci['comm_month']
    # F&O: June-September are actual months now (reviewed monthly orders and shares)
    for m, C, sh in (('FY 2027 June', 140.04, 0.221), ('FY 2027 July', 134.68, 0.222),
                     ('FY 2027 August', 109.5, 0.217), ('FY 2027 September', 122.29, 0.225)):
        r = fo[m]
        assert (r['total_orders'], r['share_rule'], r['rule']) == (C, 'actual', 'H = G / F')
        assert r['share'] == pytest.approx(sh, rel=1e-12)
        assert r['cpo'] == pytest.approx((sh * r['mkt_contracts'] / 1e6) / (r['fo_pct'] * C), rel=1e-12)
    assert fo['FY 2027 July']['fo_pct'] == pytest.approx(256 / 367, rel=1e-12)          # Q2 FY27 (switch h)
    assert fo['FY 2027 October']['share'] == pytest.approx(mean([0.222, 0.217, 0.225]), rel=1e-12)
    assert fo['FY 2027 October']['cpo'] == fo['FY 2027 September']['cpo']
    # months the workbook already had do not change
    assert fo['FY 2027 May'] == ch['fo_month']['FY 2027 May'] and cm['FY 2027 June'] == ch['comm_month']['FY 2027 June']
    # commodity: July-September actual with Q2 FY27's commodity % (45 / 366.46); October = mean of the three
    for m in ('FY 2027 July', 'FY 2027 August', 'FY 2027 September'):
        assert cm[m]['regime'] == 'actual' and cm[m]['comm_pct'] == pytest.approx(45 / 366.46, rel=1e-12)
    assert cm['FY 2027 September']['share'] == pytest.approx(0.417, rel=1e-12)
    assert cm['FY 2027 October']['cpo'] == pytest.approx(
        mean(cm[m]['cpo'] for m in ('FY 2027 July', 'FY 2027 August', 'FY 2027 September')), rel=1e-12)
    # cash and MTF untouched
    dh, di = daily.run(I_h)['daily'], daily.run(I_i)['daily']
    assert dh['cash'] == di['cash'] and dh['mtf'] == di['mtf']


# ── switch j: MTF basis per Q5 / Q6 for every reported quarter (A-08, A-09) ──
def _mtf_q(switches):
    return daily.run(load_snapshot(SNAP, switches, REVIEWED))['calib']['mtf_quarter']


def _daily_avg(I, q):
    from statistics import mean
    from src.engine.inputs import q_of
    return mean(v for d, v in I.series('mtf_industry', 'book_cr').items() if q_of(d) == q)


def test_switch_j_takes_the_book_from_the_reviewed_facts():
    before, after = _mtf_q('abcdefghi'), _mtf_q('abcdefghij')
    facts = {'Q1 FY 2026': (581, 42060), 'Q2 FY 2026': (582, 53050), 'Q4 FY 2026': (580, 58490),
             'Q1 FY 2027': (498, 61370), 'Q2 FY 2027': (566, 74530)}
    for q, (fid, mn) in facts.items():
        assert after[q]['angel_book_cr'] == pytest.approx(mn / 10, rel=1e-12)           # Rs Mn -> Rs Cr
        assert after[q]['angel_book_src'] == f'fact {fid}'
    assert before['Q4 FY 2026']['angel_book_cr'] == pytest.approx(5796.1333, rel=1e-6)   # back-solved pin
    assert after['Q4 FY 2026']['angel_book_cr'] == 5849.0


def test_switch_j_keeps_the_pin_where_there_is_no_reviewed_fact():
    before, after = _mtf_q('abcdefghi'), _mtf_q('abcdefghij')
    # Q3 FY26 has only a staged workbook fact (58,590): not reviewed, so the pin stays
    for q in ('Q1 FY 2025', 'Q2 FY 2025', 'Q3 FY 2025', 'Q4 FY 2025', 'Q3 FY 2026'):
        assert after[q]['angel_book_src'] == 'pin'
        assert after[q]['angel_book_cr'] == before[q]['angel_book_cr']


def test_switch_j_uses_the_daily_average_where_daily_data_exists():
    I = load_snapshot(SNAP, 'abcdefghij', REVIEWED)
    before, after = _mtf_q('abcdefghi'), daily.run(I)['calib']['mtf_quarter']
    for q in ('Q3 FY 2025', 'Q4 FY 2025', 'Q1 FY 2026', 'Q2 FY 2026', 'Q3 FY 2026', 'Q4 FY 2026', 'Q1 FY 2027', 'Q2 FY 2027'):
        assert after[q]['industry_avg_cr'] == pytest.approx(_daily_avg(I, q), rel=1e-12)
    assert after['Q1 FY 2027']['industry_avg_cr'] == pytest.approx(120750.79, abs=0.01)   # LIVE_SPEC Q6
    assert before['Q1 FY 2027']['industry_avg_cr'] == 119000                              # monthly
    # the daily series starts 2024-10-01: Q1, Q2 FY25 keep the monthly average
    for q in ('Q1 FY 2025', 'Q2 FY 2025'):
        assert min(d for d in I.series('mtf_industry', 'book_cr')) == '2024-10-01'
        assert after[q]['industry_avg_cr'] == before[q]['industry_avg_cr'] and 'industry_avg_monthly_cr' not in after[q]


def test_switch_j_drops_the_q3_fy25_override_and_the_projection_follows():
    from statistics import mean
    before, after = _mtf_q('abcdefghi'), _mtf_q('abcdefghij')
    assert before['Q3 FY 2025']['share'] == 0.0485 and before['Q3 FY 2025']['rule'] == 'override'
    r = after['Q3 FY 2025']
    assert r['share'] == pytest.approx(4050 / r['industry_avg_cr'], rel=1e-12) and r['share'] != 0.0485
    assert r['rule'].startswith('Q = P / D')
    for q in ('Q4 FY 2025', 'Q1 FY 2026', 'Q2 FY 2026', 'Q3 FY 2026', 'Q4 FY 2026', 'Q1 FY 2027', 'Q2 FY 2027'):
        assert after[q]['share'] == pytest.approx(after[q]['angel_book_cr'] / after[q]['industry_avg_cr'], rel=1e-12)
    six = ('Q1 FY 2026', 'Q2 FY 2026', 'Q3 FY 2026', 'Q4 FY 2026', 'Q1 FY 2027', 'Q2 FY 2027')
    assert after['Q3 FY 2027']['share'] == pytest.approx(mean(after[q]['share'] for q in six), rel=1e-12)
    assert after['Q3 FY 2027']['share'] != before['Q3 FY 2027']['share']


def test_switch_j_moves_only_mtf_and_only_before_q3_fy27_through_the_share():
    ra = daily.run(load_snapshot(SNAP, 'abcdefghi', REVIEWED))['daily']
    rb = daily.run(load_snapshot(SNAP, 'abcdefghij', REVIEWED))['daily']
    for seg in ('fo', 'cash', 'comm'):
        assert ra[seg] == rb[seg]
    assert set(ra['mtf']) == set(rb['mtf'])
    from src.engine.inputs import q_of
    for d in ra['mtf']:                            # Q2 FY27 is unchanged (same book and daily average)
        if q_of(d) == 'Q2 FY 2027':
            assert ra['mtf'][d]['gross_cr'] == pytest.approx(rb['mtf'][d]['gross_cr'], rel=1e-12)
    assert any(ra['mtf'][d]['gross_cr'] != rb['mtf'][d]['gross_cr'] for d in ra['mtf'])


def test_switch_j_does_not_touch_parity_or_the_other_switches():
    assert SW.ORDER == 'abcdefghijkl' and SW.check('j') == frozenset('j')
    SW.check('abcdefghij')
    # j off: switches a-i give the previous MTF calibration (no new keys, override kept)
    q = _mtf_q('abcdefghi')
    assert q['Q3 FY 2025']['share'] == 0.0485 and all('angel_book_src' not in r for r in q.values())
    assert q['Q1 FY 2027']['angel_book_cr'] == pytest.approx(6133.3333, rel=1e-6)
    # parity: no switches, MTF calibration unchanged and exact
    p = daily.run(load_snapshot(SNAP))['calib']['mtf_quarter']
    assert p['Q3 FY 2025']['share'] == 0.0485 and p['Q1 FY 2027']['industry_avg_cr'] == 119000
    # j without the other switches still builds (it needs only the reviewed facts)
    only_j = load_snapshot(SNAP, 'j', REVIEWED)
    assert daily.run(only_j)['calib']['mtf_quarter']['Q4 FY 2026']['angel_book_cr'] == 5849.0


def test_bridge_j_is_reproducible_and_lists_the_pins_kept():
    from src.engine import bridge as B
    b = B.bridge('j', SNAP, REVIEWED)
    md = B.markdown(b)
    assert b['before'] == list('abcdefghi') and b['after'] == list('abcdefghij')
    assert 'Q1 FY 2025, Q2 FY 2025, Q3 FY 2025, Q4 FY 2025, Q3 FY 2026' in md
    assert 'monthly (the daily series starts 2024-10-01)' in md or 'stays monthly' in md
    assert any(r['period'] == 'Q1 FY 2027' for r in b['rows'])
    assert {r['period'] for r in b['rows']} >= {'FY 2027', 'Q2 FY 2027', 'FY 2027 October', 'FY 2026', 'Q1 FY 2027'}
    non_mtf = [r for r in b['rows'] if r['panel'] in ('Broking', 'F&O', 'Cash', 'Commodities')]
    assert all(r['delta'] == 0 for r in non_mtf)


# ── (k) F&O contracts per order: first unreported month = mean of the last 3 actual months, then carried ──
def test_switch_k_first_projected_month_is_the_mean_of_the_last_3_actual_cpos():
    from statistics import mean
    before = daily.run(load_snapshot(SNAP, 'abcdefghij', REVIEWED))['calib']['fo_month']
    after = daily.run(load_snapshot(SNAP, 'abcdefghijk', REVIEWED))['calib']['fo_month']
    actual = [m for m, r in after.items() if r['regime'] == 'actual']
    proj = [m for m, r in after.items() if r['regime'] == 'projected']
    assert proj and actual[-1] == 'FY 2027 September' and proj[0] == 'FY 2027 October'
    for m in actual:                                                    # reported months are untouched
        assert after[m]['cpo'] == before[m]['cpo']
    avg3 = mean(after[m]['cpo'] for m in actual[-3:])
    assert after[proj[0]]['cpo'] == pytest.approx(avg3, rel=1e-15) and after[proj[0]]['rule'] == 'avg_last_3_actual_months'
    assert before[proj[0]]['cpo'] == before[actual[-1]]['cpo']           # without k: the last actual month carried
    for m in proj[1:]:
        assert after[m]['cpo'] == after[proj[0]]['cpo'] and after[m]['rule'] == 'carry'


def test_switch_k_moves_only_projected_fo_days():
    ra = daily.run(load_snapshot(SNAP, 'abcdefghij', REVIEWED))
    rb = daily.run(load_snapshot(SNAP, 'abcdefghijk', REVIEWED))
    for seg in ('cash', 'comm', 'mtf'):
        assert ra['daily'][seg] == rb['daily'][seg], seg
    changed = [d for d in ra['daily']['fo'] if ra['daily']['fo'][d] != rb['daily']['fo'][d]]
    assert changed and all(ra['daily']['fo'][d]['regime'] == 'projected' for d in changed)
    assert SW.check('k') == frozenset('k') and SW.cumulative('k') == (frozenset('abcdefghij'), frozenset('abcdefghijk'))


def test_switch_l_projected_comm_cpo_is_the_3m_avg_scaled_by_mcx_volume():
    from math import log
    from statistics import mean
    before = daily.run(load_snapshot(SNAP, 'abcdefghijk', REVIEWED))['calib']['comm_month']
    after = daily.run(load_snapshot(SNAP, 'abcdefghijkl', REVIEWED))['calib']['comm_month']
    actual = [m for m, r in after.items() if r['regime'] == 'actual']
    proj = [m for m, r in after.items() if r['regime'] == 'projected']
    assert actual[0] == 'FY 2025 April' and actual[-1] == 'FY 2027 September' and proj[0] == 'FY 2027 October'
    for m in actual:                                                    # reported months are untouched
        assert after[m]['cpo'] == before[m]['cpo']
    m0 = proj[0]                                                        # October: 14 MCX days to 21 Oct in the snapshot
    assert after[m0]['mcx_days'] == 14
    assert after[m0]['mcx_per_day'] == pytest.approx(after[m0]['mcx_contracts'] / 1e6 / 14, rel=1e-15)
    x = [log(after[m]['mcx_per_day']) for m in actual]; y = [log(after[m]['cpo']) for m in actual]
    beta = sum((a - mean(x)) * (b - mean(y)) for a, b in zip(x, y)) / sum((a - mean(x)) ** 2 for a in x)
    assert after[m0]['beta'] == pytest.approx(beta, rel=1e-12) and 0.3 < beta < 0.5
    want = mean(after[m]['cpo'] for m in actual[-3:]) * (
        after[m0]['mcx_per_day'] / mean(after[m]['mcx_per_day'] for m in actual[-3:])) ** beta
    assert after[m0]['cpo'] == pytest.approx(want, rel=1e-12)
    assert before[m0]['cpo'] == pytest.approx(mean(before[m]['cpo'] for m in actual[-3:]), rel=1e-15)   # Z41 without l
    assert after[m0]['cpo'] > before[m0]['cpo']                         # October MCX volume above the Jul-Sep average


def test_switch_l_moves_only_projected_comm_days():
    ra = daily.run(load_snapshot(SNAP, 'abcdefghijk', REVIEWED))
    rb = daily.run(load_snapshot(SNAP, 'abcdefghijkl', REVIEWED))
    for seg in ('fo', 'cash', 'mtf'):
        assert ra['daily'][seg] == rb['daily'][seg], seg
    changed = [d for d in ra['daily']['comm'] if ra['daily']['comm'][d] != rb['daily']['comm'][d]]
    assert changed and all(ra['daily']['comm'][d]['regime'] == 'projected' for d in changed)
    for d in changed:                                                   # orders and revenue scale by old CPO / new CPO
        k = ra['daily']['comm'][d]['cpo'] / rb['daily']['comm'][d]['cpo']
        assert rb['daily']['comm'][d]['rev_mn'] == pytest.approx(ra['daily']['comm'][d]['rev_mn'] * k, rel=1e-12)
    assert SW.check('l') == frozenset('l') and SW.cumulative('l') == (frozenset('abcdefghijk'), frozenset('abcdefghijkl'))
