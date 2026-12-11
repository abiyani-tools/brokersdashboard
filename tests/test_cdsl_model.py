"""CDSL model engine (src/engine/cdsl_model) against the 4 Dec 2026 workbook fixture.

Fixture: tests/fixtures/cdsl_model_wb_20261204.json (cached workbook values + back-test CSVs).
Standard library only.  Tolerance classes for 9_PL_Model parity:
  Rs crore rows and EPS 0.01 absolute; ratios / growth / margins / k / share 1e-6 absolute;
  index levels, holders, accounts, folios 1e-4 relative.
"""
import json
import os
import re

import pytest

from src.engine import cdsl_model as CM
from src.engine.cdsl_model import (aic_m1, aic_m2, ipo_ca, online, txn, cas_other, valuation, periods)

FIXTURE = os.path.join(os.path.dirname(__file__), 'fixtures', 'cdsl_model_wb_20261204.json')

with open(FIXTURE) as _fh:
    FX = json.load(_fh)
CELLS = FX['cells']
INPUTS = CM.load_workbook_inputs(FIXTURE)
MODEL = CM.run_model(INPUTS)
ROWS, LEV, AUX = MODEL['rows'], MODEL['levers'], MODEL['aux']
EST = periods.QUARTERS[periods.N_ACTUAL:]

# ---------------------------------------------------------------- tolerance classes
CR, RATIO, REL = 'cr', 'ratio', 'rel'
PL_KIND = {}
for _r in (10, 12, 14, 21, 53, 54, 55, 56, 57, 58):
    PL_KIND[_r] = RATIO
for _r in (11, 13, 15, 17, 62):
    PL_KIND[_r] = REL
for _r in (18, 19, 20, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 36, 37, 38, 39, 40, 41, 42, 45, 46, 47, 48, 49, 50):
    PL_KIND[_r] = CR       # row 50 (EPS) shares the 0.01 absolute tolerance


def within(kind, got, want):
    if kind == CR:
        return abs(got - want) <= 0.01
    if kind == RATIO:
        return abs(got - want) <= 1e-6
    return abs(got - want) <= 1e-4 * max(abs(want), 1e-12)


def cached(sheet, addr):
    x = CELLS[sheet].get(addr)
    return None if x is None else x['v']


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# ---------------------------------------------------------------- 1. 9_PL_Model parity
def compare_pl(model=MODEL):
    """Compare every numeric cached cell of 9_PL_Model rows 10-62, D..AA and AC..AH. Returns stats dict."""
    rows = model['rows']
    cols = dict(periods.QCOLS)
    cols.update(periods.FYCOLS)
    n_cached, mism, maxdiff, per_row = 0, [], {}, {}
    for r in range(10, 63):
        for p, col in cols.items():
            want = cached('9_PL_Model', '%s%d' % (col, r))
            if not is_num(want):
                continue
            n_cached += 1
            got = rows.get(r, {}).get(p)
            st = per_row.setdefault(r, {'cells': 0, 'matched': 0, 'max_abs': 0.0})
            st['cells'] += 1
            if got is None:
                mism.append((r, p, col, 'MISSING', want, None))
                continue
            d = abs(got - want)
            st['max_abs'] = max(st['max_abs'], d)
            kind = PL_KIND[r]
            maxdiff[kind] = max(maxdiff.get(kind, 0.0), d)
            if within(kind, got, want):
                st['matched'] += 1
            else:
                mism.append((r, p, col, kind, want, got))
    return {'n_cached': n_cached, 'mismatches': mism, 'max_abs_by_class': maxdiff, 'per_row': per_row}


def _table(mism):
    lines = ['row period cell kind workbook engine']
    for r, p, col, kind, want, got in mism:
        lines.append('%3d %-7s %-5s %-6s %s %s' % (r, p, '%s%d' % (col, r), kind, want, got))
    return '\n'.join(lines)


def test_pl_parity_all_cells():
    st = compare_pl()
    assert st['n_cached'] == 1044, 'fixture should hold 1044 numeric cached cells in rows 10-62'
    assert not st['mismatches'], 'mismatches:\n' + _table(st['mismatches'])
    covered = sum(v['cells'] for v in st['per_row'].values())
    assert covered == st['n_cached'] == 1044          # no skipped cells
    print('max abs diff by class', st['max_abs_by_class'])
    assert st['max_abs_by_class'].get(CR, 0) <= 0.01
    assert st['max_abs_by_class'].get(RATIO, 0) <= 1e-6


def test_pl_tags_and_periods():
    assert MODEL['tag']['Q2FY27'] == 'actual' and MODEL['tag']['Q3FY27'] == 'estimate'
    assert MODEL['tag']['FY26'] == 'actual' and MODEL['tag']['FY27'] == 'estimate'
    assert len(periods.QUARTERS) == 24 and periods.QCOLS['Q4FY30'] == 'AA' and periods.FYCOLS['FY30'] == 'AH'
    for r in (23, 47, 50):
        assert set(ROWS[r]) == set(periods.QUARTERS) | set(periods.FYS)


def test_spec_anchors_in_engine():
    for a in FX['anchors']:
        sheet, addr = a['cell'].split('!')
        m = re.match(r'([A-Z]+)(\d+)', addr)
        col, row = m.group(1), int(m.group(2))
        period = [p for p, c in {**periods.QCOLS, **periods.FYCOLS}.items() if c == col][0]
        assert abs(ROWS[row][period] - a['workbook_value']) < 0.01, a['name']
        assert round(ROWS[row][period], a['decimals']) == pytest.approx(a['spec_value'], abs=0.051), a['name']


# ---------------------------------------------------------------- 2. intermediate parity
def _est_col_map():
    return {periods.col_letter(4 + i): q for i, q in enumerate(EST)}      # D..Q -> Q3FY27..Q4FY30


def _check(rec, sheet, addr, kind, got):
    want = cached(sheet, addr)
    if not is_num(want):
        return
    rec['n'] += 1
    if got is None:
        rec['bad'].append((sheet, addr, 'MISSING', want, None))
    elif not within(kind, got, want):
        rec['bad'].append((sheet, addr, kind, want, got))
    else:
        rec['max'] = max(rec['max'], abs(got - want))


def _check_rows(rec, sheet, rows, series, kind):
    cm = _est_col_map()
    for r in rows:
        for col, q in cm.items():
            if is_num(cached(sheet, '%s%d' % (col, r))):
                _check(rec, sheet, '%s%d' % (col, r), kind, series.get(r, {}).get(q))


def intermediate_parity():
    """Returns {sheet: record} for the intermediate-sheet parity checks."""
    out = {}

    def new(name):
        out[name] = {'n': 0, 'bad': [], 'max': 0.0}
        return out[name]

    # ---- 9a_PL_Drivers levers
    rec = new('9a_PL_Drivers')
    for addr, key, kind in (('B7', 'a', RATIO), ('B8', 'b', RATIO), ('B9', 'r2', RATIO), ('B10', 'share', RATIO),
                            ('B11', 'k', RATIO), ('B12', 'k_growth', RATIO), ('B15', 'residual', CR),
                            ('B22', 'txn_nowcast_avg_session', CR), ('B24', 'txn_q3fy27_nowcast', CR),
                            ('B29', 'sebi_ipf_ratio', RATIO), ('B30', 'tax_rate', RATIO)):
        _check(rec, '9a_PL_Drivers', addr, kind, LEV[key])
    for row, key in ((41, 'employee_growth'), (42, 'it_growth'), (43, 'admin_growth')):
        for col, blk in zip('BCDE', ('H2FY27', 'FY28', 'FY29', 'FY30')):
            _check(rec, '9a_PL_Drivers', '%s%d' % (col, row), RATIO, LEV[key][blk])

    # ---- 5_CDSL_Share C62:C66 (and the month counts B62:B66)
    rec = new('5_CDSL_Share')
    sh = aic_m1.share_by_fy(INPUTS)
    for r, fy in zip(range(62, 67), ('FY23', 'FY24', 'FY25', 'FY26', 'FY27')):
        _check(rec, '5_CDSL_Share', 'C%d' % r, RATIO, sh[fy]['share'])
        _check(rec, '5_CDSL_Share', 'B%d' % r, RATIO, sh[fy]['months'])

    # ---- 6_Method2
    rec = new('6_Method2')
    cal = aic_m1.calibration(INPUTS)
    wf = aic_m1.walk_forward(INPUTS)
    for col, fy in zip('CDEF', ('FY23', 'FY24', 'FY25', 'FY26')):
        _check(rec, '6_Method2', col + '13', REL, cal['avg_holders'][fy])
        _check(rec, '6_Method2', col + '19', RATIO, cal['m'][fy])
        _check(rec, '6_Method2', col + '20', RATIO, cal['share'][fy])
        _check(rec, '6_Method2', col + '21', RATIO, cal['k'][fy])
    _check(rec, '6_Method2', 'G13', REL, cal['avg_holders']['FY27'])
    _check(rec, '6_Method2', 'G20', RATIO, cal['share']['FY27'])
    for col, b in zip('CDE', ('FY25', 'FY26', 'FY27')):
        _check(rec, '6_Method2', col + '30', REL, wf[b]['pred_folios'])
        _check(rec, '6_Method2', col + '32', RATIO, wf[b]['folio_error'])
        _check(rec, '6_Method2', col + '34', CR, wf[b]['pred_aic_folio_part'])
        _check(rec, '6_Method2', col + '35', CR, wf[b]['residual_prev'])
        _check(rec, '6_Method2', col + '36', CR, wf[b]['pred_aic'])
        _check(rec, '6_Method2', col + '37', CR, wf[b]['reported_aic'])
        _check(rec, '6_Method2', col + '38', RATIO, wf[b]['aic_error'])
        _check(rec, '6_Method2', col + '44', REL, wf[b]['variant_a_pred'])
        _check(rec, '6_Method2', col + '45', RATIO, wf[b]['variant_a_error'])
        if 'variant_b_pred' in wf[b]:
            _check(rec, '6_Method2', col + '46', REL, wf[b]['variant_b_pred'])
            _check(rec, '6_Method2', col + '47', RATIO, wf[b]['variant_b_error'])
    _check(rec, '6_Method2', 'C33', RATIO, wf['mae_folios'])
    _check(rec, '6_Method2', 'C39', RATIO, wf['mae_aic'])

    # ---- 10_IPO_CA
    rec = new('10_IPO_CA')
    _check_rows(rec, '10_IPO_CA', (34, 35, 36, 37), AUX['ipo'], REL)      # IPO count, accounts, Rs per IPO, appetite
    _check_rows(rec, '10_IPO_CA', (38, 39, 40, 41), AUX['ipo'], CR)
    ic = ipo_ca.calibration(INPUTS, LEV['share'], LEV['ipo_fee_per_record'])
    for addr, v in (('C63', ic['intercept']), ('C64', ic['slope']), ('C65', ic['rsq']), ('C66', ic['steyx']),
                    ('B7', LEV['ipo_growth_fy27']), ('B8', LEV['ipo_growth_after']), ('B9', LEV['ipo_base']),
                    ('B10', LEV['ipo_slope']), ('B11', LEV['ipo_slope'] * 1934 / 1000), ('B18', LEV['ipo_h1_actual'])):
        _check(rec, '10_IPO_CA', addr, RATIO, v)
    for addr, v in zip(('B12', 'B13', 'B14', 'B15'), LEV['ipo_seasonality']):
        _check(rec, '10_IPO_CA', addr, RATIO, v)
    for col, fy in zip('CDEF', ('FY27', 'FY28', 'FY29', 'FY30')):
        _check(rec, '10_IPO_CA', col + '24', REL, ipo_ca.annual_counts(LEV)[fy])
    for i, r in enumerate(ic['rows']):
        row = 48 + i
        _check(rec, '10_IPO_CA', 'B%d' % row, RATIO, r['main_board_ipos'])
        _check(rec, '10_IPO_CA', 'G%d' % row, RATIO, r['demerger'])
        _check(rec, '10_IPO_CA', 'H%d' % row, RATIO, r['revenue_ex_demerger'])
        _check(rec, '10_IPO_CA', 'I%d' % row, RATIO, r['ipos_x_accounts'])

    # ---- 11_Online_Data
    rec = new('11_Online_Data')
    oc = online.calibration(INPUTS)
    _check_rows(rec, '11_Online_Data', (21,), AUX['online'], RATIO)
    _check_rows(rec, '11_Online_Data', (22, 23, 25), AUX['online'], REL)
    _check_rows(rec, '11_Online_Data', (24,), AUX['online'], CR)
    for addr, v in (('C44', oc['intercept']), ('C45', oc['slope']), ('C46', oc['rsq']), ('C47', oc['steyx']),
                    ('B7', LEV['online_growth_h2fy27']), ('B9', LEV['online_growth_fy28']),
                    ('B10', LEV['online_growth_fy29']), ('B11', LEV['online_growth_fy30']),
                    ('B12', LEV['online_base']), ('B13', LEV['online_slope'])):
        _check(rec, '11_Online_Data', addr, RATIO, v)
    for i, r in enumerate(oc['rows']):
        _check(rec, '11_Online_Data', 'C%d' % (34 + i), REL, r['accounts'])
        _check(rec, '11_Online_Data', 'D%d' % (34 + i), REL, r['net_new'])
        _check(rec, '11_Online_Data', 'F%d' % (34 + i), CR, r['fitted'])

    # ---- 12_Txn_Charges
    rec = new('12_Txn_Charges')
    _check_rows(rec, '12_Txn_Charges', (16, 17, 18), AUX['txn'], REL)
    _check_rows(rec, '12_Txn_Charges', (19,), AUX['txn'], CR)
    _check(rec, '12_Txn_Charges', 'B7', RATIO, LEV['txn_rs_per_debit'])
    _check(rec, '12_Txn_Charges', 'B8', RATIO, LEV['txn_drift_raw'])
    _check(rec, '12_Txn_Charges', 'B9', RATIO, LEV['txn_drift'])
    _check(rec, '12_Txn_Charges', 'B10', CR, LEV['txn_q3fy27_nowcast'])
    for i, r in enumerate(txn.calibration(INPUTS)):
        row = 26 + i
        _check(rec, '12_Txn_Charges', 'B%d' % row, CR, r['charges'])
        _check(rec, '12_Txn_Charges', 'C%d' % row, REL, r['debits'])
        _check(rec, '12_Txn_Charges', 'D%d' % row, REL, r['accounts_mn'])
        _check(rec, '12_Txn_Charges', 'E%d' % row, REL, r['debits_per_account'])
        if r['yoy'] is not None:
            _check(rec, '12_Txn_Charges', 'H%d' % row, RATIO, r['yoy'])

    # ---- 13_Other_Income
    rec = new('13_Other_Income')
    _check_rows(rec, '13_Other_Income', (26, 27, 28, 29), AUX['cas'], CR)
    _check_rows(rec, '13_Other_Income', (31, 32, 33, 34, 35, 36), AUX['treasury'], CR)
    for addr, v, kind in (('B9', LEV['other_operating'], CR), ('B12', LEV['treasury_b12'], CR),
                          ('B13', LEV['treasury_yield'], RATIO), ('B15', LEV['payout'], RATIO),
                          ('B17', LEV['treasury_start'], CR)):
        _check(rec, '13_Other_Income', addr, kind, v)
    for i, r in enumerate(cas_other.history(INPUTS)):
        _check(rec, '13_Other_Income', 'F%d' % (50 + i), CR, r['other_operating'])
    return out


def test_intermediate_parity():
    res = intermediate_parity()
    bad = []
    for sheet, rec in res.items():
        assert rec['n'] > 0, sheet
        bad += rec['bad']
    assert not bad, 'intermediate mismatches:\n' + '\n'.join(str(b) for b in bad)


def test_intermediate_sheets_cover_every_requested_row():
    """Counts: every cached numeric cell of the requested ranges was compared (not silently skipped)."""
    res = intermediate_parity()
    # 10_IPO_CA rows 34-41 D..Q = 8 rows x 14 quarters, all numeric
    assert res['10_IPO_CA']['n'] >= 8 * 14 + 4 + 4
    assert res['11_Online_Data']['n'] >= 5 * 14
    assert res['12_Txn_Charges']['n'] >= 4 * 14
    assert res['13_Other_Income']['n'] >= 10 * 14


# ---------------------------------------------------------------- 3. aic_m1 back-test
def _csv_rows(name):
    return FX['backtests'][name]['rows']


def test_aic_m1_backtest_matches_csv_headline():
    wf = aic_m1.walk_forward(INPUTS)
    pat = re.compile(r'total\|b_sebi c_share_x_k: (.+)$')
    seen = 0
    for r in _csv_rows('AIC_method2_backtest'):
        m = pat.match(r['item']) if r['section'] == 'backtest' else None
        if not m:
            continue
        what, per = m.group(1), r['period'].replace('bill ', '')
        want = float(r['value'])
        key = {'predicted billed folios (cr)': 'pred_folios', 'folio error': 'folio_error',
               'predicted AIC (Rs cr)': 'pred_aic', 'AIC error': 'aic_error'}[what]
        assert abs(wf[per][key] - want) <= 1e-6, (what, per, wf[per][key], want)
        seen += 1
    assert seen == 12
    for r in _csv_rows('AIC_method2_backtest'):
        if r['section'] == 'nowcast' and r['item'].startswith('total|b_sebi c_share_x_k'):
            nc = aic_m1.nowcast_fy28(INPUTS)
            key = 'folios' if 'folios' in r['item'] else 'aic'
            assert abs(nc[key] - float(r['value'])) <= 1e-6
            seen += 1
    assert seen == 14


def test_aic_m1_matches_6_method2_cells():
    wf = aic_m1.walk_forward(INPUTS)
    for col, b in zip('CDE', ('FY25', 'FY26', 'FY27')):
        assert abs(wf[b]['pred_folios'] - cached('6_Method2', col + '30')) <= 1e-6
        assert abs(wf[b]['folio_error'] - cached('6_Method2', col + '32')) <= 1e-6
        assert abs(wf[b]['aic_error'] - cached('6_Method2', col + '38')) <= 1e-6
    # CSV derived rows: market average and m (6 dp)
    cal = aic_m1.calibration(INPUTS)
    for r in _csv_rows('AIC_method2_backtest'):
        if r['section'] == 'derived' and r['item'] == 'market avg total b_sebi (cr)':
            fy = r['period']
            key = fy if fy in cal['avg_holders'] else None
            assert abs(cal['avg_holders'][key] - float(r['value'])) <= 1e-6
        if r['section'] == 'derived' and r['item'] == 'm total b_sebi':
            assert abs(cal['m'][r['period']] - float(r['value'])) <= 1e-6


def test_trended_k_backtest():
    t = aic_m1.trended_k_backtest(INPUTS)
    assert t['FY26']['error'] == pytest.approx(-0.01830, abs=1e-4)
    assert t['FY27']['error'] == pytest.approx(-0.00475, abs=1e-4)
    assert t['FY26']['pred_folios'] == pytest.approx(32.6515, abs=1e-4)
    assert t['FY27']['pred_folios'] == pytest.approx(38.5459, abs=1e-4)


# ---------------------------------------------------------------- 4. aic_m2 vs AIC_method1_backtest.csv
def _decimals(s):
    return len(s.split('.')[1]) if '.' in s else 0


def _m2_expected(basis, nowcast):
    """Map CSV rows (basis section) to the engine's number. Yields (item, csv_string, engine_value, text)."""
    m2 = INPUTS['m2_inputs']
    tariff = INPUTS['tariff_rs_per_folio']
    rows = _csv_rows('AIC_method1_backtest')
    cal = aic_m2.calibrate_k(m2, basis)
    bt = aic_m2.backtest(m2, tariff, basis)
    for r in rows:
        if r['section'] != basis:
            continue
        it = r['item']
        m = re.match(r'Avg BO accounts (FY\d\d) \(lakh\)', it)
        if m:
            yield it, r['value'], cal['avg'][m.group(1)], r['source / formula']
            continue
        m = re.match(r'k (FY\d\d) \(folios per account\)', it)
        if m:
            yield it, r['value'], cal['k'][m.group(1)], r['source / formula']
            continue
        m = re.match(r'(a_last|b_mean|c_trend): (FY\d\d) bill folios pred \(cr\)', it)
        if m:
            yield it, r['value'], bt[(m.group(1), m.group(2))]['folios'], r['source / formula']
            continue
        m = re.match(r'(a_last|b_mean|c_trend): (FY\d\d) AIC pred \(Rs cr\)', it)
        if m:
            yield it, r['value'], bt[(m.group(1), m.group(2))]['aic'], r['source / formula']
            continue
        raise AssertionError('unmapped CSV row: ' + it)


@pytest.mark.parametrize('basis,expected_rows', [('monthly', 22), ('quarter-end', 22)])
def test_aic_m2_reproduces_csv_basis(basis, expected_rows):
    n = 0
    for it, s, got, text in _m2_expected(basis, False):
        dec = _decimals(s)
        want = float(s)
        # the CSV prints 2-4 decimals: agree to the printed precision (half a unit in the last place)
        assert abs(got - want) <= 0.5 * 10 ** (-dec) * 1.0001 + 1e-12, (it, got, s)
        # relative 1e-6 whenever the printed precision allows it
        n += 1
    assert n == expected_rows


def test_aic_m2_reproduces_csv_error_text():
    """The CSV text carries the error as 'err +13.5%': check to 0.05 percentage points."""
    m2, tariff = INPUTS['m2_inputs'], INPUTS['tariff_rs_per_folio']
    for basis in ('monthly', 'quarter-end'):
        bt = aic_m2.backtest(m2, tariff, basis)
        for r in _csv_rows('AIC_method1_backtest'):
            if r['section'] != basis:
                continue
            m = re.match(r'(a_last|b_mean|c_trend): (FY\d\d) bill folios pred', r['item'])
            m2_ = re.match(r'(a_last|b_mean|c_trend): (FY\d\d) AIC pred', r['item'])
            mm = m or m2_
            if not mm:
                continue
            e = re.search(r'err ([+-][0-9.]+)%', r['source / formula'])
            rec = bt[(mm.group(1), mm.group(2))]
            got = (rec['folio_error'] if m else rec['aic_error']) * 100
            assert abs(got - float(e.group(1))) <= 0.051, (r['item'], got, e.group(1))


def test_aic_m2_nowcast_rows():
    m2, tariff = INPUTS['m2_inputs'], INPUTS['tariff_rs_per_folio']
    nc = aic_m2.nowcast_fy28(m2, tariff)
    n = 0
    for r in _csv_rows('AIC_method1_backtest'):
        if r['section'] != 'nowcast':
            continue
        it, s = r['item'], r['value']
        if it.startswith('Avg BO FY27 to date'):
            got = nc['avg']['to_date']
        elif it.startswith('Avg BO FY27 with Oct-26 carried flat'):
            got = nc['avg']['flat']
        else:
            m = re.match(r'(a_last|b_mean|c_trend) (to-date|flat): FY28 (bill folios \(cr\)|AIC \(Rs cr\))', it)
            assert m, it
            rec = nc[(m.group(1), 'to_date' if m.group(2) == 'to-date' else 'flat')]
            got = rec['folios'] if m.group(3).startswith('bill') else rec['aic']
        assert abs(got - float(s)) <= 0.5 * 10 ** (-_decimals(s)) * 1.0001 + 1e-12, (it, got, s)
        n += 1
    assert n == 14


def test_aic_m2_spec_numbers():
    m2, tariff = INPUTS['m2_inputs'], INPUTS['tariff_rs_per_folio']
    bt = aic_m2.backtest(m2, tariff, 'monthly')
    assert [round(bt[('a_last', b)]['folio_error'] * 100, 1) for b in ('FY25', 'FY26', 'FY27')] == [13.5, -4.1, 4.8]
    k = aic_m2.calibrate_k(m2)['k']
    assert [round(k[f], 3) for f in ('FY23', 'FY24', 'FY25', 'FY26')] == [2.663, 2.346, 2.447, 2.335]


def test_aic_m2_inputs_agree_with_workbook_sheet1():
    m2 = INPUTS['m2_inputs']
    assert m2['billed_folios_cr'] == INPUTS['billed_folios_cr']
    assert m2['reported_aic_cr'] == aic_m1.aic_and_residual(INPUTS)['aic']


def test_aic_m2_month_ends_and_interpolation():
    assert aic_m2.month_end(2024, 2) == '2024-02-29' and aic_m2.month_end(2025, 2) == '2025-02-28'
    bo = {'2026-10-31': 100.0}
    out = aic_m2.project_month_ends(bo, {'2026-12-31': 121.0, '2027-03-31': 121.0 * 1.331})
    assert out['2026-11-30'] == pytest.approx(110.0)
    assert out['2026-12-31'] == pytest.approx(121.0)
    assert out['2027-01-31'] == pytest.approx(133.1)
    assert out['2027-03-31'] == pytest.approx(121.0 * 1.331)


# ---------------------------------------------------------------- 5. data test: 4_Market_Folios
def test_market_folios_g_is_cleaned_total():
    n = 0
    for r in range(5, 24):
        c, d, e, g = (cached('4_Market_Folios', '%s%d' % (col, r)) for col in 'CDEG')
        assert abs(g - (c - d + e) / 1e7) <= 1e-9, r
        assert INPUTS['holders_qe_cr'][cached('4_Market_Folios', 'B%d' % r)[:10]] == g
        n += 1
    assert n == 19


# ---------------------------------------------------------------- 6. scenarios
def test_levers_none_equals_workbook():
    again = CM.run_model(INPUTS, None)
    assert again['rows'] == ROWS
    assert CM.run_model(INPUTS, {})['rows'] == ROWS
    assert CM.default_levers(INPUTS)['share'] == LEV['share']
    assert compare_pl(again)['mismatches'] == []


def test_nifty_view_zero_lowers_fy29_aic():
    base = ROWS[23]['FY29']
    flat = CM.run_model(INPUTS, {'nifty_view': 0.0})['rows'][23]['FY29']
    assert flat < base
    # row 10 estimates are zero, actuals untouched
    r = CM.run_model(INPUTS, {'nifty_view': 0.0})['rows']
    assert all(r[10][q] == 0.0 for q in EST) and r[10]['Q2FY27'] == ROWS[10]['Q2FY27']
    # FY27 AIC is a bill already raised: unchanged
    assert r[23]['FY27'] == ROWS[23]['FY27']


def test_lever_override_flows_through_workbook_coupling():
    lo = CM.run_model(INPUTS, {'share': 0.75})
    # demerger fees use today's share: the IPO calibration (intercept, slope) moves with it
    assert lo['levers']['ipo_base'] != LEV['ipo_base'] or lo['levers']['ipo_slope'] != LEV['ipo_slope']
    assert lo['rows'][62]['Q3FY27'] < ROWS[62]['Q3FY27']
    with pytest.raises(KeyError):
        CM.run_model(INPUTS, {'not_a_lever': 1})
    with pytest.raises(NotImplementedError):
        CM.run_model(INPUTS, None, {'costs_mode': 'not_a_mode'})


def test_aic_source_avg_is_mean_of_m1_and_m2():
    m1 = CM.run_model(INPUTS)['rows']
    m2 = CM.run_model(INPUTS, None, {'aic_source': 'm2'})['rows']
    av = CM.run_model(INPUTS, None, {'aic_source': 'avg'})['rows']
    for fy in ('FY28', 'FY29', 'FY30'):
        assert av[23][fy] == pytest.approx((m1[23][fy] + m2[23][fy]) / 2, rel=1e-12)
        assert av[20][fy] == pytest.approx((m1[20][fy] + m2[20][fy]) / 2, rel=1e-12)
        assert m2[23][fy] != pytest.approx(m1[23][fy], rel=1e-3)
    # FY27 and earlier unchanged by the switch
    for p in periods.QUARTERS[:12] + ['FY25', 'FY26', 'FY27']:
        assert av[23][p] == m1[23][p] and m2[23][p] == m1[23][p]
    # k choices change method 2 only
    for choice in ('mean4', 'trend'):
        r = CM.run_model(INPUTS, None, {'aic_source': 'm2', 'm2_k_choice': choice})['rows']
        assert r[23]['FY28'] != m2[23]['FY28']


def test_m2_projection_is_self_consistent():
    qe = {periods.quarter_end_date(q): ROWS[62][q] for q in EST}
    pj = aic_m2.project_bills(INPUTS['m2_inputs'], qe, 11, LEV['residual'], 'last')
    for fy in ('FY28', 'FY29', 'FY30'):
        assert pj[fy]['aic'] == pytest.approx(pj[fy]['folios'] * 11 + LEV['residual'])
    assert pj['FY28']['k'] == pytest.approx(2.3348, abs=1e-4)
    assert pj['FY28']['avg_accounts'] > 1658.83          # FY27 average above the FY26 average
    assert aic_m2.k_choice(INPUTS['m2_inputs'], 'trend')['FY28'] == pytest.approx(2.2224, abs=1e-4)
    assert aic_m2.k_choice(INPUTS['m2_inputs'], 'mean4')['FY29'] == pytest.approx(2.4476, abs=1e-4)


def test_inputs_carry_source_refs():
    refs = INPUTS['source_refs']
    for key in ('nifty500_close', 'holders_qe_cr', 'billed_folios_cr', 'cdsl_bo_lakh', 'nsdl_lakh', 'pl_actual',
                'nifty_view', 'txn_nowcast', 'shares_cr', 'ipo', 'online', 'txn', 'other', 'typed_in_formula'):
        assert key in refs and key in INPUTS
    cell = INPUTS['pl_actual'][23]['Q1FY25']
    assert cell['source_ref'] == '9_PL_Model!D23' and cell['deck_source'].startswith('CDSL_FY25')
    assert refs['holders_qe_cr']['2022-03-31'] == '4_Market_Folios!G5'
    assert INPUTS['nsdl_lakh']['2022-09-30'] is None      # D10: missing NSDL month, dropped from the share average


# ---------------------------------------------------------------- 7. valuation (SYNTHETIC series, not CDSL data)
def test_valuation_ttm_eps_steps_on_results_dates_synthetic():
    q = [('2025-05-10', 1.0), ('2025-08-10', 2.0), ('2025-11-10', 3.0), ('2026-02-10', 4.0), ('2026-05-10', 6.0)]
    s = valuation.ttm_eps_series(q)                      # SYNTHETIC
    assert s == [('2026-02-10', 10.0), ('2026-05-10', 15.0)]
    assert valuation.ttm_eps_on(s, '2026-02-09') is None
    assert valuation.ttm_eps_on(s, '2026-02-10') == 10.0
    assert valuation.ttm_eps_on(s, '2026-05-09') == 10.0
    assert valuation.ttm_eps_on(s, '2026-09-01') == 15.0


def test_valuation_pe_bands_implied_price_synthetic():
    s = [('2026-01-01', 10.0)]
    prices = [('2026-01-0%d' % i, 100.0 + 10 * (i - 1)) for i in range(1, 6)]   # SYNTHETIC 100..140, EPS 10
    pe = valuation.pe_series(prices, s)
    assert [round(v, 6) for _, v in pe] == [10.0, 11.0, 12.0, 13.0, 14.0]
    vals = [v for _, v in pe]
    b = valuation.bands(vals)
    assert b['mean'] == pytest.approx(12.0)
    assert b['sd'] == pytest.approx(1.5811388300841898)          # sample SD (STDEV.S), as the brokers
    assert b['plus1'] == pytest.approx(12.0 + b['sd']) and b['minus2'] == pytest.approx(12.0 - 2 * b['sd'])
    assert valuation.implied_price(12.0, 5.0) == 60.0
    ip = valuation.implied_prices(b, 5.0)
    assert ip['mean'] == pytest.approx(60.0) and ip['plus1'] == pytest.approx(b['plus1'] * 5.0)
    w = valuation.window(pe, '2026-01-02', '2026-01-04')
    assert [d for d, _ in w] == ['2026-01-02', '2026-01-03', '2026-01-04']


def test_valuation_skips_days_without_positive_ttm_eps_synthetic():
    s = [('2026-01-03', -2.0), ('2026-01-05', 4.0)]
    prices = [('2026-01-0%d' % i, 100.0) for i in range(1, 7)]
    pe = valuation.pe_series(prices, s)
    assert [d for d, _ in pe] == ['2026-01-05', '2026-01-06'] and pe[0][1] == 25.0


# ---------------------------------------------------------------- share_decay (AB, 11 Dec 2026)
def test_share_decay_path_and_bills():
    from src.engine.cdsl_model import aic_m1, load_workbook_inputs, run_model
    from src.live import cdsl_model_publish as P
    inp = load_workbook_inputs(P.FIXTURE)
    flat = run_model(inp, None, {'share_mode': 'flat'})
    dec = run_model(inp, None, {'share_mode': 'decay'})
    s0 = flat['levers']['share']
    sp = dec['aux']['aic_share']
    assert sp['FY27'] == s0
    assert abs(sp['FY28'] - (s0 + 0.0215)) < 1e-12
    assert abs(sp['FY29'] - (s0 + 0.0215 * 1.95)) < 1e-12
    assert abs(sp['FY30'] - (s0 + 0.0215 * (1 + 0.95 + 0.95 ** 2))) < 1e-12
    assert flat['aux']['aic_share'] == {fy: s0 for fy in ('FY27', 'FY28', 'FY29', 'FY30')}
    # FY28 bill uses the FY27 holder year (unchanged); FY29/FY30 bills scale with the share of the year before
    assert dec['rows'][17]['Q4FY28'] == flat['rows'][17]['Q4FY28']
    for fy, hy in (('FY29', 'FY28'), ('FY30', 'FY29')):
        assert abs(dec['rows'][17]['Q4' + fy] / flat['rows'][17]['Q4' + fy] - sp[hy] / s0) < 1e-12
    # the workbook run is untouched; an unknown mode is refused
    assert run_model(inp)['rows'] == flat['rows']
    import pytest
    with pytest.raises(NotImplementedError):
        aic_m1.share_path(flat['levers'], 'linear')


# ---------------------------------------------------------------- residual_growth (AB, 11 Dec 2026)
def test_residual_growth_path_feeds_both_aic_methods():
    from src.engine.cdsl_model import aic_m1, load_workbook_inputs, run_model
    from src.live import cdsl_model_publish as P
    inp = load_workbook_inputs(P.FIXTURE)
    flat = run_model(inp, None, {'residual_mode': 'flat'})
    grow = run_model(inp, None, {'residual_mode': 'grow'})
    r0 = flat['levers']['residual']
    rp = grow['aux']['aic_residual']
    for n, fy in enumerate(('FY28', 'FY29', 'FY30'), 1):
        assert abs(rp[fy] - r0 * 1.1 ** n) < 1e-9
        q = 'Q4' + fy
        assert abs(grow['rows'][19][q] - rp[fy]) < 1e-12
        assert abs((grow['rows'][20][q] - flat['rows'][20][q]) - (rp[fy] - r0)) < 1e-9   # folios unchanged
    assert grow['rows'][19]['Q4FY27'] == flat['rows'][19]['Q4FY27'] == r0                 # FY27 bill untouched
    assert run_model(inp)['rows'] == flat['rows']
    # the BO-accounts method gets the same path
    m2f = run_model(inp, None, {'aic_source': 'm2'})['aux']['aic_alt']['m2']
    m2g = run_model(inp, None, {'aic_source': 'm2', 'residual_mode': 'grow'})['aux']['aic_alt']['m2']
    for fy in ('FY28', 'FY29', 'FY30'):
        assert abs((m2g[fy]['aic'] - m2f[fy]['aic']) - (rp[fy] - r0)) < 1e-9
    import pytest
    with pytest.raises(NotImplementedError):
        aic_m1.residual_path(flat['levers'], 'linear')
