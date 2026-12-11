"""CDSL P&L model -> rows for sb_cdsl_model_lines / sb_cdsl_evidence / sb_cdsl_valuation (Phase 4).

Pure builders (no I/O except reading the fixture and `git`), used by run_cdsl_model.py (JSON dry run and DB publish)
and by tests/test_cdsl_publish.py.  The published run = PUBLISHED_SWITCHES (costs_v2, AB 4 Dec 2026; ipo_runrate, AB 9 Dec 2026;
share_decay and residual_growth, AB 11 Dec 2026); the pure
workbook run (no switches) is the parity run.  Inputs come from the 4 Dec 2026 workbook fixture; a later live loader
replaces `load_workbook_inputs`.  Stdlib only.

Row conventions
  sb_cdsl_model_lines  line = 'r<row>' (the 9_PL_Model row), label/unit from the workbook, period_key as the rest of the
                       repo writes it ('Q3 FY 2027', 'FY 2028'), row_ref = '9_PL_Model!<col><row>', sort_order = row,
                       tag 'actual' | 'estimate' ('scenario' is never published), method_key = the AIC source switch
                       ('m1') on the AIC build rows (17-21, 23), '' elsewhere.
  sb_cdsl_evidence     (panel, chart_key) -> payload; every payload carries 'source_refs'.
  sb_cdsl_evidence     also holds, per run, panel 'inputs': chart_key 'inputs_doc' (inputs.json, the browser's scenario
                       document) and 'run_doc' (run.json); /api/cdsl serves them as views inputs and run, and leaves the
                       panel out of view evidence.
  sb_cdsl_valuation    one row per as-of date (valuation.json in `doc`, plus close and TTM P/E), upserted every day, only
                       the latest 30 kept; run_id = the model run whose EPS it used.

Daily publishing (publish_daily): a new model run only when its content hash differs from the latest successful CDSL
model run's (stored in sb_runs.notes as 'content_sha256=<hex>'); the valuation row is written every day.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess

from ..engine import cdsl_model as CM
from ..engine.cdsl_model import aic_m1, aic_m2, ipo_ca, online, txn
from ..engine.cdsl_model.periods import (QUARTERS, FYS, QCOLS, FYCOLS, repo_period_key, quarter_end_date)

BROKER = 'CDSL'
FIXTURE = os.path.join(os.path.dirname(__file__), '..', '..', 'tests', 'fixtures', 'cdsl_model_wb_20261204.json')
NOTES = 'CDSL model (parity, workbook 4 Dec 2026)'
PUBLISHED_NOTES = ('CDSL model (workbook 4 Dec 2026 + costs_v2, approved by AB 4 Dec 2026 + ipo_runrate, approved by AB '
                   '9 Dec 2026 + share_decay and residual_growth, approved by AB 11 Dec 2026)')
AIC_ROWS = (17, 18, 19, 20, 21, 23)
VALUATION_NOTE = ('valuation.json is built from the NSE closes and published daily as one sb_cdsl_valuation row per '
                  'as-of date; the model run itself carries no valuation rows')
VALUATION_KEEP = 30                  # sb_cdsl_valuation keeps the latest 30 as-of dates
HASH_TAG = 'content_sha256='
INPUTS_PANEL, INPUTS_KEY, RUN_KEY = 'inputs', 'inputs_doc', 'run_doc'

# Tolerances of the 9_PL_Model parity test (tests/test_cdsl_model.py): Rs crore rows and EPS 0.01 absolute, ratios 1e-6
# absolute, index levels / holders / accounts / folios 1e-4 relative.
_CR, _RATIO, _REL = 'cr', 'ratio', 'rel'
PL_KIND = {}
for _r in (10, 12, 14, 21, 53, 54, 55, 56, 57, 58):
    PL_KIND[_r] = _RATIO
for _r in (11, 13, 15, 17, 62):
    PL_KIND[_r] = _REL
for _r in (18, 19, 20, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 36, 37, 38, 39, 40, 41, 42, 45, 46, 47, 48, 49, 50):
    PL_KIND[_r] = _CR


def _within(kind, got, want):
    if kind == _CR:
        return abs(got - want) <= 0.01
    if kind == _RATIO:
        return abs(got - want) <= 1e-6
    return abs(got - want) <= 1e-4 * max(abs(want), 1e-12)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def load_fixture(path=FIXTURE):
    with open(path) as fh:
        return json.load(fh)


def run_from_fixture(path=FIXTURE, switches=None):
    """(inputs, model, fixture) for the parity run (or the named-switch run, e.g. {'costs_mode': 'v2'})."""
    inputs = CM.load_workbook_inputs(path)
    return inputs, CM.run_model(inputs, None, switches), load_fixture(path)


def as_of(fx):
    return fx['meta']['mtime'][:10]


def engine_version():
    sha = os.environ.get('GITHUB_SHA')
    if not sha:
        try:
            root = os.path.join(os.path.dirname(__file__), '..', '..')
            sha = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True, check=True,
                                 cwd=root).stdout.strip()
        except Exception:
            sha = 'unknown'
    return sha[:12]


# ---------------------------------------------------------------- parity gate
def parity_check(model, fx, actuals_only=False):
    """Every numeric cached cell of 9_PL_Model rows 10-62, D..AA and AC..AH, against the engine.
    actuals_only (a named switch that changes estimates, e.g. costs_v2): compare only the periods tagged 'actual'.
    Returns {'n_cached', 'mismatches': [(row, period, cell, kind, want, got)], 'pass'}."""
    cells = fx['cells']['9_PL_Model']
    cols = dict(QCOLS)
    cols.update(FYCOLS)
    n, mism = 0, []
    for r in range(10, 63):
        for p, col in cols.items():
            if actuals_only and model['tag'][p] != 'actual':
                continue
            x = cells.get('%s%d' % (col, r))
            want = None if x is None else x['v']
            if not _num(want):
                continue
            n += 1
            got = model['rows'].get(r, {}).get(p)
            if got is None:
                mism.append((r, p, '%s%d' % (col, r), 'MISSING', want, None))
            elif not _within(PL_KIND[r], got, want):
                mism.append((r, p, '%s%d' % (col, r), PL_KIND[r], want, got))
    return {'n_cached': n, 'mismatches': mism, 'pass': n > 0 and not mism}


# ---------------------------------------------------------------- sb_cdsl_model_lines
def model_line_rows(model, fx):
    """One dict per (line, period) with a value; run_id is added by the writer."""
    meta = {l['row']: l for l in fx['pl']['lines']}
    cols = dict(QCOLS)
    cols.update(FYCOLS)
    aic_source = model['switches']['aic_source']
    out = []
    for r in sorted(model['rows']):
        info = meta[r]
        for p in QUARTERS + FYS:
            v = model['rows'][r].get(p)
            if v is None:
                continue
            tag = model['tag'][p]
            if tag not in ('actual', 'estimate'):
                raise ValueError('tag %r is not publishable' % tag)
            out.append({'freq': 'q' if p.startswith('Q') else 'fy', 'period_key': repo_period_key(p),
                        'line': 'r%d' % r, 'label': info['label'].strip(), 'value': float(v),
                        'unit': info['unit'] or '', 'tag': tag,
                        'method_key': aic_source if r in AIC_ROWS else '',
                        'row_ref': '9_PL_Model!%s%d' % (cols[p], r), 'sort_order': r})
    # costs_v2 component split: new line keys (v2_*), not workbook rows; FY27 has no total (the H1 split is not disclosed)
    for i, (key, ln) in enumerate((model.get('v2') or {}).get('lines', {}).items()):
        for p in QUARTERS + FYS:
            v = ln['values'].get(p)
            if v is None:
                continue
            out.append({'freq': 'q' if p.startswith('Q') else 'fy', 'period_key': repo_period_key(p), 'line': key,
                        'label': ln['label'], 'value': float(v), 'unit': ln['unit'], 'tag': model['tag'][p],
                        'method_key': '', 'row_ref': 'costs_v2:%s' % key, 'sort_order': 1000 + i})
    return out


# ---------------------------------------------------------------- sb_cdsl_evidence
def _refs(fx, *extra):
    m = fx['meta']
    base = 'CDSL_AIC_Method2_Workings.xlsx (saved %s, sha256 %s)' % (m['mtime'][:10], m['sha256'])
    return [base] + list(extra)


def _m1_regression(inputs):
    series = aic_m1.mkt_series(inputs)
    L, _, _, S = aic_m1._derived(series)
    gate = inputs['typed_in_formula']['holder_regression_first_date']
    pts = []
    for i, rec in enumerate(series):
        if 8 <= rec['row'] <= 50 and rec['date'] >= gate and L[i] is not None and S[i] is not None:
            pts.append({'date': rec['date'], 'x_nifty500_trailing_return_to_prior_qe': S[i],
                        'y_holder_growth_qoq': L[i]})
    return pts


def _m1_history(inputs):
    """All quarters of 8a rows 8-50 with both series (Dec-2016 on: the 12-month return needs four quarters before it), for the
    10-year chart of holder growth vs the lagged Nifty 500 return (AB, 8 Dec 2026). in_regression marks the quarters the fit
    uses (from 9a's first regression date)."""
    series = aic_m1.mkt_series(inputs)
    L, _, _, S = aic_m1._derived(series)
    gate = inputs['typed_in_formula']['holder_regression_first_date']
    return [{'date': rec['date'], 'holder_growth_qoq': L[i], 'nifty500_12m_to_prior_qe': S[i], 'in_regression': rec['date'] >= gate}
            for i, rec in enumerate(series) if 8 <= rec['row'] <= 50 and L[i] is not None and S[i] is not None]


def _m2_backtest_rows(bt):
    return [dict(rule=rule, bill_fy=fy, **{k: v for k, v in rec.items()}) for (rule, fy), rec in sorted(bt.items(),
            key=lambda kv: (kv[0][0], kv[0][1]))]


def evidence_rows(inputs, model, fx):
    """[{panel, chart_key, payload}] with source_refs in every payload."""
    L = model['levers']
    ev = []

    def add(panel, key, payload, *refs):
        payload = dict(payload)
        payload['source_refs'] = _refs(fx, *refs)
        ev.append({'panel': panel, 'chart_key': key, 'payload': payload})

    # ---- AIC method 1 (market holders; the workbook calls it "Method 2")
    wf = aic_m1.walk_forward(inputs)
    add('aic', 'm1_backtest', {
        'rows': [dict(bill_fy=fy, **wf[fy]) for fy in ('FY25', 'FY26', 'FY27')],
        'mae_folios': wf['mae_folios'], 'mae_aic': wf['mae_aic'], 'note': 'k held at the last calibration (variant c)'},
        '6_Method2 rows 27-39 and 44-49', '1_Inputs C6:C9 (billed folios), F14:F17 (reported AIC), F21:F24 (residual)',
        'data/extracted/cdsl_input_confirmations.json (billed_folios facts, CDSL concalls)')
    add('aic', 'm1_trended_k', {'rows': [dict(bill_fy=fy, **v) for fy, v in aic_m1.trended_k_backtest(inputs).items()],
                                'rule': 'pred = avg holders x share x k(t-1) x (k(t-1) / k(t-2))'},
        '9_PL_Model!A71 (quotes -1.8% and -0.5%)', '6_Method2 rows 13, 18-21')
    pts = _m1_regression(inputs)
    add('aic', 'm1_regression', {
        'points': pts, 'history': _m1_history(inputs), 'a': L['a'], 'b': L['b'], 'r2': L['r2'], 'n': L['n_regression_points'],
        'x_label': 'Nifty 500 return over the 4 quarters to the prior quarter-end',
        'y_label': 'Holder growth, quarter on quarter (market-wide, quarter-end holders)'},
        '9a_PL_Drivers B7:B9', '8a_Mkt_Data rows 8-50 (AP, AQ)', '4_Market_Folios G (shareholder_db_master.xlsx, cleaned)',
        'data/extracted/cdsl_market_series.json (nifty500_close, niftyindices.com)')
    corr = []
    for r in (5, 6, 7, 8):
        a, b, c = (fx['cells']['8_Mkt_Summary'].get('%s%d' % (col, r)) for col in 'ABC')
        corr.append({'label': a['v'].strip(), 'value': b['v'], 'cell': '8_Mkt_Summary!B%d' % r, 'where': c['v']})
    add('aic', 'm1_correlations', {'rows': corr, 'note': 'cached workbook values: evidence only, not model inputs'},
        '8_Mkt_Summary B5:B8 (cached values)', '8b_Mkt_Results rows 5, 10, 15, 16')
    cal = aic_m1.calibration(inputs)
    add('aic', 'm1_k_by_year', {
        'rows': [{'avg_fy': fy, 'avg_holders_cr': cal['avg_holders'][fy], 'billed_folios_cr': cal['billed'].get(fy),
                  'm': cal['m'].get(fy), 'share': cal['share'][fy], 'k': cal['k'].get(fy)}
                 for fy in ('FY23', 'FY24', 'FY25', 'FY26', 'FY27')],
        'k_growth_last': L['k_growth'], 'note': 'FY27 holds only the to-date average and share (bill not yet raised)'},
        '6_Method2 rows 13, 18-21', '5_CDSL_Share C62:C66')
    nc = aic_m1.nowcast_fy28(inputs)
    add('aic', 'm1_nowcast_fy28', nc, '7_FY28_Estimate B5:B8', '6_Method2!G13')

    # ---- AIC method 2 (BO accounts; the workbook calls it "method 1")
    m2, tariff = inputs['m2_inputs'], inputs['tariff_rs_per_folio']
    bases = {}
    for basis in ('monthly', 'quarter_end'):
        bt = aic_m2.backtest(m2, tariff, basis)
        ck = aic_m2.calibrate_k(m2, basis)
        bases[basis] = {'backtest': _m2_backtest_rows(bt), 'avg_accounts_lakh': ck['avg'], 'k_folios_per_account': ck['k']}
    add('aic', 'm2_backtest', {'bases': bases,
                               'note': 'monthly basis = 12-interval average; quarter_end basis = mean of Jun, Sep, Dec, Mar'},
        'data/extracted/cdsl_market_series.json (cdsl_bo_lakh monthly, SEBI bulletin and cdslindia.com)',
        '1_Inputs billed folios and reported AIC', 'AIC_method1_backtest.csv (workbook naming)')
    add('aic', 'm2_k_by_year', {'rows': [{'avg_fy': fy, 'k_monthly': bases['monthly']['k_folios_per_account'][fy],
                                          'k_quarter_end': bases['quarter_end']['k_folios_per_account'][fy]}
                                         for fy in aic_m2.AVG_YEARS]},
        'data/extracted/cdsl_market_series.json (cdsl_bo_lakh)', '1_Inputs billed folios')

    # ---- calibrations behind the other revenue lines
    ic = ipo_ca.calibration(inputs, L['share'], L['ipo_fee_per_record'])
    add('ipo', 'ipo_calibration', {
        'rows': [dict(r, fitted=ic['intercept'] + ic['slope'] * r['ipos_x_accounts'], actual=r['revenue_ex_demerger'])
                 for r in ic['rows']],
        'intercept': ic['intercept'], 'slope': ic['slope'], 'rsq': ic['rsq'], 'steyx': ic['steyx'], 'n': ic['n']},
        '10_IPO_CA rows 48-61 and C63:C67', 'data/extracted/cdsl_market_series.json (ipo_mainboard_count, SEBI bulletin)')
    oc = online.calibration(inputs)
    add('online', 'online_calibration', {
        'rows': [dict(r, actual=r['online_income']) for r in oc['rows']], 'intercept': oc['intercept'],
        'slope': oc['slope'], 'rsq': oc['rsq'], 'steyx': oc['steyx'], 'n': oc['n']},
        '11_Online_Data rows 34-42 and C44:C47', 'data/extracted/cdsl_market_series.json (cdsl_bo_lakh, nsdl_accounts_lakh)')
    add('txn', 'txn_calibration', {'rows': txn.calibration(inputs), 'rs_per_debit': inputs['txn']['rs_per_debit']},
        '12_Txn_Charges rows 26-33', '9_PL_Model rows 24 and 62 (actual quarters)')

    # ---- the remaining evidence the spec lists per tab (built in cdsl_evidence_panels from the sourced files)
    from .cdsl_evidence_panels import extra_panels
    for panel, key, payload, refs in extra_panels(inputs, model, fx):
        add(panel, key, payload, *refs)
    return ev


# ---------------------------------------------------------------- whole run
SWITCHES = {'costs_v2': {'costs_mode': 'v2'}, 'ipo_runrate': {'ipo_mode': 'runrate'}, 'share_decay': {'share_mode': 'decay'},
            'residual_growth': {'residual_mode': 'grow'}}
PUBLISHED_SWITCHES = ('costs_v2', 'ipo_runrate', 'share_decay', 'residual_growth')   # AB approved costs_v2 4 Dec,
                                                                  # ipo_runrate 9 Dec, share_decay and residual_growth 11 Dec 2026


def stable_float(x):
    """Round to 12 significant digits (-0.0 -> 0.0). Serialization only, never inside the engine: Python 3.12's float sum()
    is compensated, so the last 1-2 digits differ from 3.9; 12 digits makes every output byte-identical across versions."""
    return float(f'{x:.12g}') + 0.0


def stable(o):
    """stable_float applied recursively to a JSON-able structure (ints, bools, str, None untouched)."""
    if isinstance(o, float):
        return stable_float(o)
    if isinstance(o, dict):
        return {k: stable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [stable(v) for v in o]
    return o


def build_run(path=FIXTURE, named_switches=()):
    """Everything one run writes. Raises nothing on a parity miss: the caller decides (parity_pass is in 'run').
    named_switches: names from SWITCHES (e.g. ('costs_v2',)); parity is then checked on the actual periods only."""
    sw = {}
    for n in named_switches:
        sw.update(SWITCHES[n])
    inputs, model, fx = run_from_fixture(path, sw or None)
    par = parity_check(model, fx, actuals_only=bool(sw))
    lines = model_line_rows(model, fx)
    evidence = evidence_rows(inputs, model, fx)
    # the costs_v2 evidence and levers ride along in every run (the browser's Workbook | v2 toggle needs them);
    # in a workbook run they come from a side v2 run and change no model line
    v2src = model if 'v2' in model else run_from_fixture(path, dict(SWITCHES['costs_v2']))[1]
    evidence.append(costs_v2_evidence_row(fx, v2src))
    run = {'broker': BROKER, 'engine_version': engine_version(), 'parity_pass': par['pass'],
           'parity_cells': par['n_cached'], 'parity_mismatches': len(par['mismatches']),
           'switches_on': {k: v for k, v in model['switches'].items()}, 'as_of': as_of(fx), 'notes': NOTES,
           'workbook_sha256': fx['meta']['sha256'], 'valuation_note': VALUATION_NOTE,
           'counts': {'sb_cdsl_model_lines': len(lines), 'sb_cdsl_evidence': len(evidence), 'sb_cdsl_valuation': 0}}
    if sw:
        run['switches_named'] = list(named_switches)
        run['parity_scope'] = 'actual periods only (estimates differ by design under %s)' % ', '.join(named_switches)
        run['notes'] = (PUBLISHED_NOTES if tuple(named_switches) == PUBLISHED_SWITCHES
                        else 'CDSL model (workbook 4 Dec 2026 + switch %s)' % ', '.join(named_switches))
    # the browser recomputes scenarios from this (dashboard/js/35-cdsl-model.js): inputs + default levers, plain JSON
    inputs_doc = {'inputs': inputs, 'levers': CM.default_levers(inputs), 'switches': model['switches']}
    inputs_doc['costs_v2'] = {'evidence': v2src['v2']['evidence'], 'levers': v2src['v2']['levers']}
    return {'run': stable(run), 'model_lines': stable(lines), 'evidence': stable(evidence), 'valuation': [], 'parity': par,
            'inputs_doc': stable(inputs_doc)}      # parity was checked on the raw engine values above


def costs_v2_evidence_row(fx, model):
    """One evidence payload for the costs_v2 panel: its levers, the D3/D4/depreciation/CSR tables and where each number is from."""
    from ..engine.cdsl_model import costs_v2 as C2
    ev, V = model['v2']['evidence'], model['v2']['levers']
    payload = {'levers': V, 'ipf_ratio_by_year': C2.ipf_table(ev), 'capex_consolidated': C2.capex_cr('consolidated'),
               'capex_standalone': C2.capex_cr('standalone'), 'depreciation_fit': C2.dep_fit(ev),
               'csr_basis': C2.csr_basis_table(ev),
               'ar_components': {fy: C2.annual_components(ev, fy) for fy in ('FY25', 'FY26')},
               'source_refs': _refs(fx, 'data/extracted/cdsl_cost_evidence_facts.json (AR FY21-FY26 notes, pages in each fact)',
                                    'data/extracted/cdsl_pl_history.json (deck quarterly lines, AR annual P&L)',
                                    'out/checks/cdsl_cost_evidence_audit.md section 1c (cash-flow capex lines and pages)',
                                    'docs/CDSL_DASHBOARD_SPEC.md section 3.5 (Tusk defaults) and section 9 (AB D1-D4)')}
    return {'panel': 'costs', 'chart_key': 'costs_v2', 'payload': payload}


def check_finite(rows):
    for r in rows:
        for k, v in r.items():
            if isinstance(v, float) and not math.isfinite(v):
                raise ValueError('non-finite %s in %s' % (k, r))


DEFAULT_PRICES = os.path.join(os.path.dirname(__file__), '..', '..', 'out', 'prices', 'cdsl_nse_closes.csv')
_EXTRACTED = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'extracted')
SHARES_SOURCE = ('data/extracted/cdsl_input_confirmations.json: 20.9 cr = 20,90,00,000 shares (SHP 30 Sep 2026 p.2; AR FY26 '
                 'Note 13 p.250); 10.45 cr = 20.9 cr less the 1:1 bonus of 10,45,00,000 shares (AR FY25 p.57, p.211; '
                 'record date 24 Aug 2024), in force before the NSE ex-date')


def valuation_doc(prices_path, model_lines):
    """valuation.json from the NSE closes csv (+ the ex-dates csv beside it); see valuation_doc_from."""
    import csv
    from .cdsl_nse_prices import read_closes
    prices = read_closes(prices_path)
    with open(os.path.join(os.path.dirname(os.path.abspath(prices_path)), 'cdsl_nse_ex_dates.csv'), newline='') as fh:
        ex = [dict(r, prior_close=float(r['prior_close']), nse_prev_close=float(r['nse_prev_close']),
                   ratio=float(r['ratio'])) for r in csv.DictReader(fh)]
    return valuation_doc_from(prices, ex, model_lines)


def valuation_doc_db(reader, model_lines):
    """valuation.json from the closes in sb_cdsl_series (None if there are none); the ex-dates are found from those rows
    (src/live/cdsl_nse_prices.find_ex_dates; prev_close rides in source_ref), the same test the csv run uses."""
    from .cdsl_nse_prices import find_ex_dates, read_closes_db
    rows = read_closes_db(reader)
    if not rows:
        return None
    return valuation_doc_from([(r['trade_date'], r['close']) for r in rows], find_ex_dates(rows), model_lines)


def valuation_doc_from(prices, ex, model_lines):
    """valuation.json: daily P/E, bands, forward P/E. prices = [(date, raw close)], ex = ex-date dicts. Other inputs:
    reported quarterly PAT (data/extracted/cdsl_pl_history.json, pat_owners_cr, consolidated Reg 33) and results
    dates (data/extracted/cdsl_results_dates.json). Nothing here is estimated except FY27/FY28 EPS (model r50)."""
    from ..engine.cdsl_model import valuation as V
    with open(os.path.join(_EXTRACTED, 'cdsl_pl_history.json')) as fh:
        pl = json.load(fh)
    with open(os.path.join(_EXTRACTED, 'cdsl_results_dates.json')) as fh:
        rd = {x['quarter']: x for x in json.load(fh)['dates']}
    pat = {f['period_key']: f for f in pl['facts'] if f['metric'] == 'cdsl_pl_pat_owners_cr' and f['period_type'] == 'Q'}
    # Quarterly total income ("sales" for mcap / TTM sales): filed before the run (pl_history), the run's actual r30 after
    from .cdsl_evidence_panels import pl_history
    filed_ti = {'Q%s FY 20%s' % (k[1], k[-2:]): c for k, c in pl_history()['quarterly'].get('r30', {}).items()}
    run_ti = {r['period_key']: r for r in model_lines if r['line'] == 'r30' and r['freq'] == 'q' and r['tag'] == 'actual'}
    quarters = []
    for k in sorted(rd, key=lambda k: rd[k]['results_date']):
        if k not in pat:
            raise ValueError('no consolidated PAT fact for %s' % k)
        q = {'quarter': k, 'pat_cr': pat[k]['value'], 'results_date': rd[k]['results_date'],
             'source': 'PAT: %s | results date: %s' % (pat[k]['source_ref'], rd[k]['source_ref'])}
        if k in filed_ti:
            q.update(sales_cr=filed_ti[k]['v'], sales_source=filed_ti[k]['src'])
        elif k in run_ti:
            q.update(sales_cr=run_ti[k]['value'], sales_source='total income, model run %s (actual)' % run_ti[k]['row_ref'])
        quarters.append(q)
    eps = {}
    for fy, key in (('FY27', 'FY 2027'), ('FY28', 'FY 2028')):
        eps[fy] = next(r['value'] for r in model_lines if r['line'] == 'r50' and r['period_key'] == key)
    how = {'prev_close': 'NSE prev_close differs from the prior close',
           'close_break': 'close-to-close break (NSE prev_close left unadjusted)'}
    for e in ex:
        e['note'] = '%s: 1:1 bonus, record date 24 Aug 2024 (AR FY25 p.57, p.211)' % how.get(e['method'], e['method'])
    doc = V.build_valuation(prices, quarters, ex, eps, notes=[
        'Shares: ' + SHARES_SOURCE,
        'TTM PAT = sum of the last four reported quarters of consolidated profit attributable to owners (pat_owners_cr, '
        'Reg 33 results, Rs crore), counted from each quarter\'s board-approval date.',
        'Closes are NSE CM bhavcopy, raw (unadjusted); source file per day in out/prices/cdsl_nse_closes.csv and in '
        'sb_cdsl_series (series_key cdsl_nse_close).',
        'FY27/FY28 EPS are the model\'s r50 (this run); forward P/E = latest close / EPS.',
        'TTM sales = sum of the last four reported quarters of total income (Q1 FY23-Q4 FY24 as filed, then the run\'s '
        'actual r30), counted from each results date; mcap / TTM sales = close x shares in force / TTM sales.'])
    return stable(doc)


def write_json(built, outdir, valuation=None):
    os.makedirs(outdir, exist_ok=True)
    for name in ('model_lines', 'evidence', 'valuation', 'run'):
        with open(os.path.join(outdir, name + '.json'), 'w') as fh:
            json.dump(valuation if (name == 'valuation' and valuation is not None) else built[name], fh, indent=1,
                      sort_keys=False)
            fh.write('\n')
    with open(os.path.join(outdir, 'inputs.json'), 'w') as fh:
        json.dump(built['inputs_doc'], fh, indent=1, sort_keys=False)
        fh.write('\n')


def content_hash(built):
    """sha256 of what a run publishes: the model lines, the evidence, the inputs doc and the workbook it came from. Not the
    engine version, the run doc or any timestamp: a code-only commit must not make a new run."""
    body = json.dumps({'model_lines': built['model_lines'], 'evidence': built['evidence'], 'inputs_doc': built['inputs_doc'],
                       'workbook_sha256': built['run']['workbook_sha256']}, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(body.encode()).hexdigest()


def latest_model_run(reader):
    """The latest successful CDSL model run (sb_runs row, mode 'parity') or None, with its stored hash ('hash' or None)."""
    runs = [r for r in reader.table('sb_runs', broker_id=BROKER, mode='parity', status='success')]
    if not runs:
        return None
    r = max(runs, key=lambda x: x['started_at'])
    m = re.search(re.escape(HASH_TAG) + r'([0-9a-f]{64})', r.get('notes') or '')
    return dict(r, hash=m.group(1) if m else None)


def evidence_with_docs(built):
    """The evidence rows plus the run's inputs doc and run doc (panel 'inputs'; the browser's views inputs and run)."""
    return built['evidence'] + [{'panel': INPUTS_PANEL, 'chart_key': INPUTS_KEY, 'payload': built['inputs_doc']},
                                {'panel': INPUTS_PANEL, 'chart_key': RUN_KEY, 'payload': built['run']}]


def publish(built, writer, run_id):
    """sb_runs 'running' -> the child tables -> 'success' (the pattern of src/live/publish.py). The content hash goes into
    sb_runs.notes so the next day can tell whether anything changed."""
    import datetime as dt
    run = built['run']
    if not run['parity_pass']:
        raise RuntimeError('parity failed (%d of %d cells); nothing written' % (run['parity_mismatches'], run['parity_cells']))
    check_finite(built['model_lines'])
    notes = '%s; %s%s' % (run['notes'], HASH_TAG, content_hash(built))
    now = lambda: dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    writer.insert('sb_runs', [dict(run_id=run_id, broker_id=BROKER, mode='parity',   # the workbook-parity model; CDSL 'live' runs are the transaction tracker's
                                    as_of_date=run['as_of'],
                                   started_at=now(), status='running', parity_pass=True,
                                   code_version='cdsl_model engine (%s)%s' % (run['engine_version'], ''.join(' ' + n for n in run.get('switches_named', []))), notes=notes)])
    try:
        tag = lambda rows: [dict(r, run_id=run_id) for r in rows]
        counts = {'sb_cdsl_model_lines': writer.insert('sb_cdsl_model_lines', tag(built['model_lines'])),
                  'sb_cdsl_evidence': writer.insert('sb_cdsl_evidence', tag(evidence_with_docs(built)))}
    except Exception as e:
        writer.update('sb_runs', dict(status='failed', finished_at=now(), notes=('%s; FAILED: %s' % (notes, e))[:2000]),
                      run_id=run_id)
        raise
    writer.update('sb_runs', dict(status='success', finished_at=now()), run_id=run_id)
    return counts


def valuation_row(doc, run_id):
    """One sb_cdsl_valuation row from valuation.json: as_of = its last daily date."""
    if not doc.get('daily'):
        raise ValueError('valuation doc has no daily rows')
    last = doc['daily'][-1]
    return {'as_of': last['date'], 'run_id': run_id, 'close': last['close'], 'ttm_pe': last.get('pe'), 'doc': doc}


def publish_valuation(doc, run_id, writer, reader, keep=VALUATION_KEEP):
    """Upsert today's row on as_of, then delete the rows older than the latest `keep` as-of dates. Returns the row's as_of."""
    row = valuation_row(doc, run_id)
    writer.upsert('sb_cdsl_valuation', [row], on_conflict=('as_of',))
    dates = [r['as_of'] for r in reader.columns('sb_cdsl_valuation', 'as_of', order='as_of.desc', limit=keep)]
    if len(dates) >= keep:
        writer.delete('sb_cdsl_valuation', as_of='lt.%s' % dates[keep - 1])
    return row['as_of']


def publish_daily(built, valuation, writer, reader, run_id, log=print):
    """The daily job. Gate: parity (publish() refuses otherwise). A new model run only if the content hash differs from the
    latest successful CDSL model run's; the valuation row (valuation = valuation.json or None) is written either way.
    Returns {'model': 'published' | 'unchanged', 'run_id', 'counts', 'valuation_as_of'}."""
    if not built['run']['parity_pass']:
        raise RuntimeError('parity failed (%d of %d cells); nothing written' % (
            built['run']['parity_mismatches'], built['run']['parity_cells']))
    h, last = content_hash(built), latest_model_run(reader)
    out = {'model': 'unchanged', 'run_id': last and last['run_id'], 'counts': {}, 'valuation_as_of': None}
    if last and last['hash'] == h:
        log('model unchanged (content_sha256 %s.. = run %s): no new run' % (h[:12], last['run_id']))
    else:
        out.update(model='published', run_id=run_id, counts=publish(built, writer, run_id))
        log('model changed: published run %s (%s)' % (run_id, out['counts']))
    if valuation is None:
        log('no closes in sb_cdsl_series: valuation not published')
    elif out['run_id'] is None:
        raise RuntimeError('no model run to attach the valuation to')
    else:
        out['valuation_as_of'] = publish_valuation(valuation, out['run_id'], writer, reader)
        log('valuation published for %s' % out['valuation_as_of'])
    return out
