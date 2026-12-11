"""Parity vectors for the dashboard's JS port of the CDSL model (exchangesdash dashboard/js/35-cdsl-model.js).

    python3 seed/build_cdsl_model_vectors.py [out.json]      default tests/fixtures/cdsl_model_vectors.json

Writes: the workbook inputs (plain JSON), the default levers, the base run's `rows` (every row x period), five
scenarios (seeded random lever overrides, random.Random(20261204); every one varies the Nifty view, a, b, share,
k growth, residual, employee/IT levers, IPO growth, IPO appetite, the txn drift, the AIC source and the m2 k choice)
each with its full `rows`, the back-tests of both AIC methods, the costs_v2 case (evidence + eight runs, up to the published costs_v2 + ipo_runrate + share_decay + residual_growth), and SYNTHETIC valuation unit vectors (made-up
prices and EPS, not market data).  Tuple keys of the Python back-tests are written as 'rule|FY'.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.engine.cdsl_model import load_workbook_inputs, default_levers, run_model, valuation as V  # noqa: E402
from src.engine.cdsl_model import aic_m1, aic_m2  # noqa: E402
from src.engine.cdsl_model.periods import QUARTERS, N_ACTUAL  # noqa: E402

FIXTURE = ROOT / 'tests' / 'fixtures' / 'cdsl_model_wb_20261204.json'
OUT = ROOT / 'tests' / 'fixtures' / 'cdsl_model_vectors.json'
SOURCES = ['m1', 'm2', 'avg', 'm2', 'avg']
K_CHOICES = ['last', 'mean4', 'trend', 'trend', 'last']


def plain(o):
    """JSON-safe copy: tuple keys -> 'a|b', int keys -> text, tuples -> lists."""
    if isinstance(o, dict):
        return {('|'.join(map(str, k)) if isinstance(k, tuple) else str(k) if not isinstance(k, str) else k): plain(v)
                for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [plain(v) for v in o]
    return o


def scenarios(inputs, base):
    rng = random.Random(20261204)
    u = rng.uniform
    est = QUARTERS[N_ACTUAL:]
    out = []
    for i in range(5):
        ov = {}
        if i % 2 == 0:
            ov['nifty_view'] = [round(u(-0.04, 0.07), 4) for _ in est]
        else:
            ov['nifty_view'] = {q: round(u(-0.04, 0.07), 4) for q in rng.sample(est, 7)}
        ov['a'] = base['a'] * u(0.6, 1.4)
        ov['b'] = base['b'] * u(0.6, 1.4)
        ov['share'] = base['share'] + u(-0.02, 0.02)
        ov['k_growth'] = base['k_growth'] + u(-0.05, 0.05)
        ov['residual'] = base['residual'] * u(0.5, 1.5)
        ov['employee_growth'] = {'H2FY27': round(u(0.04, 0.16), 4), 'FY29': round(u(0.0, 0.1), 4)}
        ov['it_growth'] = {'H2FY27': round(u(0.04, 0.2), 4), 'FY28': round(u(0.0, 0.12), 4)}
        ov['taper_employee_pp'] = round(u(0.0, 0.06), 4)
        ov['taper_it_pp'] = round(u(0.0, 0.06), 4)
        ov['ipo_growth_fy27'] = base['ipo_growth_fy27'] + u(-0.1, 0.1)
        ov['ipo_growth_after'] = base['ipo_growth_after'] + u(-0.1, 0.1)
        ov['ipo_appetite'] = {fy: round(u(0.6, 1.4), 3) for fy in rng.sample(['FY27', 'FY28', 'FY29', 'FY30'], 2)}
        ov['txn_drift'] = base['txn_drift'] + u(-0.03, 0.03)
        sw = {'aic_source': SOURCES[i], 'm2_k_choice': K_CHOICES[i]}
        res = run_model(inputs, ov, sw)
        out.append({'name': 'scenario_%d' % (i + 1), 'levers': plain(ov), 'switches': sw, 'rows': plain(res['rows']),
                    'tag': res['tag']})
    return out


def backtests(inputs):
    m2 = inputs['m2_inputs']
    tariff = inputs['tariff_rs_per_folio']
    return plain({
        'm1_walk_forward': aic_m1.walk_forward(inputs),
        'm1_trended_k': aic_m1.trended_k_backtest(inputs),
        'm1_nowcast_fy28': aic_m1.nowcast_fy28(inputs),
        'm2_backtest_monthly': aic_m2.backtest(m2, tariff, 'monthly'),
        'm2_backtest_quarter_end': aic_m2.backtest(m2, tariff, 'quarter-end'),
        'm2_nowcast_fy28': aic_m2.nowcast_fy28(m2, tariff),
    })


def valuation_vectors():
    """SYNTHETIC: made-up quarterly EPS, prices and dates; they test the arithmetic only."""
    qs = [('2025-08-01', 5.0), ('2025-11-01', 5.5), ('2026-02-01', 6.0), ('2026-05-01', 6.5), ('2026-08-01', 7.0),
          ('2026-11-01', 7.5)]
    series = V.ttm_eps_series(qs)
    prices = [('2025-12-%02d' % d, 100.0 + 3 * d) for d in range(1, 29)] + \
             [('2026-06-%02d' % d, 150.0 - 2 * d) for d in range(1, 29)] + \
             [('2026-12-%02d' % d, 160.0 + d * d * 0.1) for d in range(1, 4)]
    pe = V.pe_series(prices, series)
    win = V.window(pe, '2026-01-01', '2026-12-31')
    pe_all = [v for _, v in pe]
    band = V.bands([v for _, v in win])
    neg = V.pe_series([('2026-09-01', 100.0)], [('2026-08-01', -1.0)])
    return plain({'_about': 'SYNTHETIC unit vectors (invented EPS and prices), arithmetic only, not market data',
                  'quarters': qs, 'prices': prices, 'ttm_series': series,
                  'ttm_on': [{'date': d, 'value': V.ttm_eps_on(series, d)}
                             for d in ('2025-10-01', '2025-12-31', '2026-05-01', '2026-12-31')],
                  'pe_series': pe, 'window_start': '2026-01-01', 'window_end': '2026-12-31', 'window': win,
                  'bands_all': V.bands(pe_all), 'bands_window': band, 'eps_fy28e': 9.25,
                  'implied_prices': V.implied_prices(band, 9.25), 'implied_price': V.implied_price(28.5, 9.25),
                  'pe_skips_nonpositive_eps': neg})


def costs_v2_cases(inputs):
    """The costs_v2 switch (costs_mode 'v2'): the AR evidence it reads (plain JSON), its levers, and every row / component
    line, for the base run and one run with overrides (`v2_<name>` keys). The JS mirror reads the evidence from here."""
    from src.engine.cdsl_model import costs_v2 as C2
    ev = C2.load_evidence()
    cases = []
    ipo, dec, grow = {'ipo_mode': 'runrate'}, {'share_mode': 'decay'}, {'residual_mode': 'grow'}
    for name, ov, extra in (('costs_v2_base', {}, {}),
                            ('costs_v2_overrides', {'v2_ipf_ratio': 0.043, 'v2_capex_cr_year': 90.0, 'v2_g_employee': 0.12,
                                                    'v2_dep_delta': 0.2, 'v2_impairment_pct_oprev': 0.012}, {}),
                            # costs_v2 + ipo_runrate, and ipo_runrate with its own levers moved
                            ('costs_v2_ipo_runrate', {}, ipo),
                            ('costs_v2_ipo_runrate_overrides', {'ipo_q3fy27_count': 35, 'ipo_runrate_growth_after': 0.15}, ipo),
                            # + share_decay (11 Dec 2026), with its levers moved
                            ('costs_v2_share_decay', {}, dict(ipo, **dec)),
                            ('costs_v2_share_decay_overrides', {'share_step': 0.01, 'share_step_decay': 0.8}, dict(ipo, **dec)),
                            # the published run since 11 Dec 2026 (+ residual_growth), and residual_growth moved on the
                            # BO-accounts / average AIC source (the residual path feeds both methods)
                            ('costs_v2_published', {}, dict(ipo, **dec, **grow)),
                            ('costs_v2_residual_growth_overrides', {'residual_growth': 0.05},
                             dict(ipo, **dec, **grow, aic_source='avg'))):
        sw = dict({'costs_mode': 'v2'}, **extra)
        res = run_model(inputs, ov or None, sw, ev)
        v2 = res['v2']
        cases.append({'name': name, 'levers': plain(ov), 'switches': res['switches'], 'rows': plain(res['rows']),
                      'tag': res['tag'], 'v2_levers': plain(v2['levers']), 'components': plain(v2['components']),
                      'lines': plain(v2['lines']), 'treasury': plain({r: v for r, v in res['aux']['treasury'].items()})})
    return {'_about': 'costs_v2 vectors: evidence = data/extracted AR facts as read by costs_v2.load_evidence(); '
                      'each case = run_model(inputs, levers, {costs_mode: v2}, evidence)',
            'evidence': plain(ev), 'cases': cases}


def wb_costs_published_case(inputs):
    """Workbook costs + every other published switch (ipo_runrate, share_decay, residual_growth): the dashboard's 'Cost mode: Workbook'
    run on the published base (the cost bridge keeps the other switches)."""
    sw = {'ipo_mode': 'runrate', 'share_mode': 'decay', 'residual_mode': 'grow'}
    res = run_model(inputs, None, sw)
    return {'switches': res['switches'], 'rows': plain(res['rows']), 'tag': res['tag']}


def build():
    inputs = load_workbook_inputs(FIXTURE)
    levers = default_levers(inputs)
    base = run_model(inputs)
    return {'_about': 'Parity vectors for dashboard/js/35-cdsl-model.js, written by seed/build_cdsl_model_vectors.py '
                      '(random.Random(20261204)).  Valuation vectors are synthetic.',
            'inputs': plain(inputs), 'levers': plain(levers), 'switches': base['switches'],
            'base': {'rows': plain(base['rows']), 'tag': base['tag']},
            'scenarios': scenarios(inputs, levers), 'backtests': backtests(inputs),
            'valuation': valuation_vectors(), 'costs_v2': costs_v2_cases(inputs), 'wb_costs_published': wb_costs_published_case(inputs)}


def main(dst=OUT):
    doc = build()
    Path(dst).write_text(json.dumps(doc, separators=(',', ':')) + '\n')
    print('wrote %s: base %d rows, %d scenarios' % (dst, len(doc['base']['rows']), len(doc['scenarios'])))


if __name__ == '__main__':
    main(*sys.argv[1:2])
