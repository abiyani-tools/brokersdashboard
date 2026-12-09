"""Workbook INPUTS for the CDSL model: every hard-coded (non-formula) cell the P&L chain needs.

`load_workbook_inputs(fixture_path)` reads the 4 Dec 2026 workbook dump
(`tests/fixtures/cdsl_model_wb_20261204.json`) and returns ONE plain dict. Formula cells are never
read as inputs: the engine recomputes them. Exceptions (data, not rules):

* 4_Market_Folios col G (cleaned quarter-end holders, crore) is an INPUT here. In the workbook it is
  `(raw total - spikes removed + gaps filled) / 10^7` from sheets 2/3a/3b; that cleaning is upstream
  data and is NOT ported (formula map irregularity 16). tests/test_cdsl_model.py checks the identity.
* The monthly BO-account series for dashboard method 2 comes from the CSV `AIC_method1_backtest.csv`
  (kept inside the fixture under backtests), because it has Mar-22 and Oct-26 which 5_CDSL_Share lacks.

Every entry keeps its workbook cell address(es) in `inputs['source_refs']` (same key as the input).
For keyed inputs (dict by date / period) the ref is a dict with the same keys; for scalars a string.

Typed numbers that the workbook hides INSIDE a formula (parity quirks) are exposed under
`inputs['typed_in_formula']` so a later switch can replace them: the x2 annualisation of H1 FY27 AIC
(1_Inputs!F17), the /2 on the txn drift (12!B9), the typed 35 in 13!B12, the /2 on capex in 13!B17,
the CAGR exponents 1/3 and 1/4 (10!C112/C113), the per-FY exponents 1/2/3 of the k growth (9_PL row 21),
the date gate DATE(2022,3,1) (8a AP/AQ) and the quarterly compounding power 1/4 in 11!D22.

Date keys are ISO 'YYYY-MM-DD'. Units: Rs crore unless stated; accounts in lakh; holders, folios in crore.
"""
from __future__ import annotations

import json
import os

from .periods import QUARTERS, QCOLS, quarter_key_from_label

PL = '9_PL_Model'


def _d(s):
    """'2022-03-31T00:00:00' -> '2022-03-31'."""
    return s[:10]


class _Reader:
    def __init__(self, cells):
        self.c = cells

    def typed(self, sheet, addr):
        x = self.c[sheet].get(addr)
        if x is None or x['v'] is None:
            return None
        if x['f'] is not None:
            raise ValueError('%s!%s is a formula, not an input' % (sheet, addr))
        return x['v']

    def cached(self, sheet, addr):
        """Cached value of a cell that is an input here by decision (4_Market_Folios col G)."""
        x = self.c[sheet].get(addr)
        return None if x is None else x['v']


def load_workbook_inputs(fixture_path):
    with open(fixture_path) as fh:
        fx = json.load(fh)
    R = _Reader(fx['cells'])
    refs = {}
    inp = {'meta': {'fixture': str(fixture_path), 'workbook_sha256': fx['meta'].get('sha256'),
                    'workbook_mtime': fx['meta'].get('mtime')},
           'source_refs': refs}

    # ---- 8a_Mkt_Data: Nifty 500 close E6:E50, dates B6:B50, older typed holders G7:G31 -------------
    close, dates, hold_typed, rc, rh = {}, [], {}, {}, {}
    for r in range(6, 51):
        d = _d(R.typed('8a_Mkt_Data', 'B%d' % r))
        dates.append(d)
        close[d] = R.typed('8a_Mkt_Data', 'E%d' % r)
        rc[d] = '8a_Mkt_Data!E%d' % r
        if 7 <= r <= 31:
            hold_typed[d] = R.typed('8a_Mkt_Data', 'G%d' % r)
            rh[d] = '8a_Mkt_Data!G%d' % r
    inp['mkt_dates'] = dates                      # rows 6..50 (Sep-15..Sep-26); row = 6 + index
    inp['nifty500_close'] = close
    inp['holders_typed_cr'] = hold_typed          # older cleaning, Dec-15..Dec-21
    refs['mkt_dates'] = '8a_Mkt_Data!B6:B50'
    refs['nifty500_close'] = rc
    refs['holders_typed_cr'] = rh

    # ---- 4_Market_Folios col G (INPUT: cleaned quarter totals, crore), rows 5..23 -------------------
    hq, hk, rq = {}, {}, {}
    for r in range(5, 24):
        d = _d(R.typed('4_Market_Folios', 'B%d' % r))
        hq[d] = R.cached('4_Market_Folios', 'G%d' % r)
        hk[d] = quarter_key_from_label(R.typed('4_Market_Folios', 'A%d' % r))
        rq[d] = '4_Market_Folios!G%d' % r
    inp['holders_qe_cr'] = hq
    inp['holders_qe_key'] = hk
    refs['holders_qe_cr'] = rq
    refs['holders_qe_key'] = '4_Market_Folios!A5:A23 (typed text)'

    # ---- 1_Inputs -----------------------------------------------------------------------------------
    inp['billed_folios_cr'] = {}                  # keyed by BILL year (the FY it is raised in)
    inp['billed_folios_avg_over'] = {}
    refs['billed_folios_cr'], refs['billed_folios_avg_over'] = {}, {}
    for r in range(6, 10):
        fy = R.typed('1_Inputs', 'A%d' % r)
        inp['billed_folios_cr'][fy] = R.typed('1_Inputs', 'C%d' % r)
        inp['billed_folios_avg_over'][fy] = R.typed('1_Inputs', 'B%d' % r)
        refs['billed_folios_cr'][fy] = '1_Inputs!C%d' % r
        refs['billed_folios_avg_over'][fy] = '1_Inputs!B%d' % r
    inp['aic_quarterly_cr'] = {}                  # reported AIC by quarter, Q1..Q4 (FY27: Q1, Q2 only)
    refs['aic_quarterly_cr'] = {}
    for r in range(14, 18):
        fy = R.typed('1_Inputs', 'A%d' % r)
        cols = 'BCDE' if r < 17 else 'BC'
        inp['aic_quarterly_cr'][fy] = [R.typed('1_Inputs', '%s%d' % (c, r)) for c in cols]
        refs['aic_quarterly_cr'][fy] = '1_Inputs!B%d:%s%d' % (r, cols[-1], r)
    inp['tariff_rs_per_folio'] = R.typed('1_Inputs', 'H27')
    refs['tariff_rs_per_folio'] = '1_Inputs!H27'

    # ---- 5_CDSL_Share: month-ends Apr-22..Sep-26 (rows 5..58) ---------------------------------------
    cdsl, nsdl, fyk, r1, r2, r3 = {}, {}, {}, {}, {}, {}
    for r in range(5, 59):
        d = _d(R.typed('5_CDSL_Share', 'A%d' % r))
        cdsl[d] = R.typed('5_CDSL_Share', 'C%d' % r)
        nsdl[d] = R.typed('5_CDSL_Share', 'D%d' % r)   # None where NSDL is missing (Sep-22, May-24, Oct-25)
        fyk[d] = R.typed('5_CDSL_Share', 'B%d' % r)
        r1[d], r2[d], r3[d] = '5_CDSL_Share!C%d' % r, '5_CDSL_Share!D%d' % r, '5_CDSL_Share!B%d' % r
    inp['cdsl_bo_lakh'], inp['nsdl_lakh'], inp['cdsl_share_fy_key'] = cdsl, nsdl, fyk
    refs['cdsl_bo_lakh'], refs['nsdl_lakh'], refs['cdsl_share_fy_key'] = r1, r2, r3

    # ---- 9_PL_Model: actual constants, with source_ref and the row-8 deck page text -----------------
    actual_rows = [23, 24, 25, 26, 27, 28, 29, 32, 36, 37, 38, 39, 41, 46, 48, 62]
    pl_actual = {}
    for row in actual_rows:
        pl_actual[row] = {}
        for k in QUARTERS[:10]:
            col = QCOLS[k]
            v = R.typed(PL, '%s%d' % (col, row))
            if v is None:
                continue          # rows 28/29 are blank before Q2FY26 (not disclosed): [SOURCE NEEDED] none
            pl_actual[row][k] = {'value': v, 'source_ref': '%s!%s%d' % (PL, col, row),
                                 'deck_source': R.typed(PL, '%s8' % col)}
    inp['pl_actual'] = pl_actual
    refs['pl_actual'] = '9_PL_Model rows %s, columns D..M' % actual_rows
    inp['pl_deck_source'] = {k: R.typed(PL, '%s8' % QCOLS[k]) for k in QUARTERS[:10]}
    refs['pl_deck_source'] = '9_PL_Model!D8:M8'

    # Nifty view (yellow typed row 10, N..AA)
    view, rv = {}, {}
    for k in QUARTERS[10:]:
        view[k] = R.typed(PL, '%s10' % QCOLS[k])
        rv[k] = '%s!%s10' % (PL, QCOLS[k])
    inp['nifty_view'] = view
    refs['nifty_view'] = rv

    # ---- 9a_PL_Drivers typed cells ------------------------------------------------------------------
    A9 = '9a_PL_Drivers'
    inp['txn_nowcast'] = {'qtd_txn_cr': R.typed(A9, 'B19'), 'muhurat_cr': R.typed(A9, 'B20'),
                          'regular_sessions_done': R.typed(A9, 'B21'),
                          'regular_sessions_left': R.typed(A9, 'B23')}
    refs['txn_nowcast'] = {'qtd_txn_cr': A9 + '!B19', 'muhurat_cr': A9 + '!B20',
                           'regular_sessions_done': A9 + '!B21', 'regular_sessions_left': A9 + '!B23'}
    inp['shares_cr'] = R.typed(A9, 'B31')         # [SOURCE NEEDED] sheet note E31: share count from CDSL shareholding pattern
    refs['shares_cr'] = A9 + '!B31'
    inp['taper_employee_pp'] = R.typed(A9, 'B32')
    inp['taper_it_pp'] = R.typed(A9, 'B33')
    refs['taper_employee_pp'], refs['taper_it_pp'] = A9 + '!B32', A9 + '!B33'

    # ---- 10_IPO_CA ----------------------------------------------------------------------------------
    S10 = '10_IPO_CA'
    monthly = []
    for r in range(121, 164):
        monthly.append({'month': R.typed(S10, 'A%d' % r), 'quarter': R.typed(S10, 'B%d' % r),
                        'main_board_count': R.typed(S10, 'C%d' % r),
                        'main_board_raised_cr': R.typed(S10, 'D%d' % r),
                        'sme_count': R.typed(S10, 'E%d' % r), 'sme_raised_cr': R.typed(S10, 'F%d' % r),
                        'source_ref': '%s!A%d:F%d' % (S10, r, r)})
    annual = {R.typed(S10, 'A%d' % r): R.typed(S10, 'B%d' % r) for r in range(96, 109)}
    demergers = []
    for r in range(74, 90):
        demergers.append({'name': R.typed(S10, 'A%d' % r), 'quarter': R.typed(S10, 'D%d' % r),
                          'holders': R.typed(S10, 'E%d' % r), 'holders_as_of': R.typed(S10, 'F%d' % r),
                          'status': R.typed(S10, 'J%d' % r), 'source_ref': '%s!D%d:F%d' % (S10, r, r)})
    calib_typed = {}
    for r in range(48, 52):
        calib_typed[R.typed(S10, 'A%d' % r)] = {
            'bo_accounts_lakh': R.typed(S10, 'E%d' % r), 'ipo_ca_revenue_cr': R.typed(S10, 'F%d' % r),
            'source_ref': '%s!E%d:F%d' % (S10, r, r)}
    inp['ipo'] = {
        'monthly': monthly,                       # rows 121..163, Apr-23..Oct-26
        'annual_main_board_count': annual,        # B96:B108, FY14..FY26
        'demergers': demergers,                   # rows 74..89
        'calibration_typed_fy24': calib_typed,    # E48:F51 (Q1FY24..Q4FY24)
        'fee_per_record_rs': R.typed(S10, 'B17'),
        'appetite_factor': {'FY27': R.typed(S10, 'C25'), 'FY28': R.typed(S10, 'D25'),
                            'FY29': R.typed(S10, 'E25'), 'FY30': R.typed(S10, 'F25')},
    }
    refs['ipo'] = {'monthly': '10_IPO_CA!A121:F163', 'annual_main_board_count': '10_IPO_CA!A96:B108',
                   'demergers': '10_IPO_CA!A74:F89 (D quarter, E holders, F as-of)',
                   'calibration_typed_fy24': '10_IPO_CA!E48:F51', 'fee_per_record_rs': '10_IPO_CA!B17',
                   'appetite_factor': '10_IPO_CA!C25:F25'}

    # ---- 11_Online_Data ------------------------------------------------------------------------------
    inp['online'] = {'taper': R.typed('11_Online_Data', 'B8')}
    refs['online'] = {'taper': '11_Online_Data!B8'}

    # ---- 12_Txn_Charges ------------------------------------------------------------------------------
    inp['txn'] = {'rs_per_debit': R.typed('12_Txn_Charges', 'B7')}
    refs['txn'] = {'rs_per_debit': '12_Txn_Charges!B7'}

    # ---- 13_Other_Income -----------------------------------------------------------------------------
    S13 = '13_Other_Income'
    ec = [R.typed(S13, 'C%d' % r) for r in range(50, 54)]
    ev = [R.typed(S13, 'D%d' % r) for r in range(50, 54)]
    div_typed, div_ref = {}, {}
    div_formula_cells = {}
    for i, k in enumerate(QUARTERS[10:]):         # D..Q on sheet 13 = Q3FY27..Q4FY30
        sc = _col13(k)
        x = fx['cells'][S13].get('%s34' % sc)
        if x is None:
            continue
        if x['f'] is None:
            div_typed[k] = x['v']
            div_ref[k] = '%s!%s34' % (S13, sc)
        else:
            div_formula_cells[k] = '%s!%s34' % (S13, sc)
    inp['other'] = {
        'ecas_growth': R.typed(S13, 'B7'), 'evoting_growth': R.typed(S13, 'B8'),
        'treasury_mar25': R.typed(S13, 'B10'), 'treasury_mar26': R.typed(S13, 'B11'),
        'dps_rs': R.typed(S13, 'B14'), 'capex_cr': R.typed(S13, 'B16'),
        'q1fy26_investment_income': R.typed(S13, 'G48'),   # 35, typed also inside the B12 formula
        'history_ecas_q3fy26_q2fy27': ec, 'history_evoting_q3fy26_q2fy27': ev,
        'dividend_typed': div_typed,              # typed 0 cells in row 34
        'dividend_formula_quarters': div_formula_cells,   # G34, K34, O34: FY PAT x payout
    }
    refs['other'] = {'ecas_growth': S13 + '!B7', 'evoting_growth': S13 + '!B8',
                     'treasury_mar25': S13 + '!B10', 'treasury_mar26': S13 + '!B11',
                     'dps_rs': S13 + '!B14', 'capex_cr': S13 + '!B16',
                     'q1fy26_investment_income': S13 + '!G48 (also literal 35 in B12 formula)',
                     'history_ecas_q3fy26_q2fy27': S13 + '!C50:C53',
                     'history_evoting_q3fy26_q2fy27': S13 + '!D50:D53',
                     'dividend_typed': div_ref, 'dividend_formula_quarters': div_formula_cells}

    # ---- numbers typed inside formulas (parity quirks, exposed so a switch can replace them) ---------
    inp['typed_in_formula'] = {
        'fy27_aic_annualisation_factor': 2,       # 1_Inputs!F17 =(B17+C17)*2
        'txn_drift_divisor': 2,                   # 12_Txn_Charges!B9 =B8/2
        'treasury_capex_divisor': 2,              # 13_Other_Income!B17 ... -B16/2
        'ipo_cagr_years_fy27': 3,                 # 10_IPO_CA!C112 ^(1/3)
        'ipo_cagr_years_after': 4,                # 10_IPO_CA!C113 ^(1/4)
        'k_growth_exponent_by_fy': {'FY28': 1, 'FY29': 2, 'FY30': 3},   # 9_PL_Model row 21 ^1/^2/^3
        'holder_regression_first_date': '2022-03-01',   # 8a AP/AQ DATE(2022,3,1)
        'online_compounding_quarters_per_year': 4,      # 11_Online_Data!D22 ^(1/4)
    }
    refs['typed_in_formula'] = {
        'fy27_aic_annualisation_factor': '1_Inputs!F17', 'txn_drift_divisor': '12_Txn_Charges!B9',
        'treasury_capex_divisor': '13_Other_Income!B17', 'ipo_cagr_years_fy27': '10_IPO_CA!C112',
        'ipo_cagr_years_after': '10_IPO_CA!C113',
        'k_growth_exponent_by_fy': '9_PL_Model!P21:AA21', 'holder_regression_first_date': "8a_Mkt_Data!AP8:AQ50",
        'online_compounding_quarters_per_year': '11_Online_Data!D22:Q22'}

    # ---- dashboard method 2 (BO accounts): inputs of AIC_method1_backtest.csv --------------------------
    rows = fx['backtests']['AIC_method1_backtest']['rows']
    bo, billed, aic = {}, {}, {}
    for i, r in enumerate(rows):
        if r['section'] != 'input':
            continue
        it = r['item']
        if it.startswith('CDSL BO accounts (lakh) '):
            bo[it[-10:]] = float(r['value'])
        elif it.startswith('Billed folios '):
            billed[it.split()[2]] = float(r['value'])        # 'FY24' = bill year
        elif it.startswith('Reported AIC '):
            aic[it.split()[2]] = float(r['value'])
    inp['m2_inputs'] = {'bo_accounts_monthly_lakh': bo, 'billed_folios_cr': billed, 'reported_aic_cr': aic}
    refs['m2_inputs'] = 'AIC_method1_backtest.csv input rows (fixture backtests.AIC_method1_backtest)'

    # ---- not in the workbook: Q3FY27 main-board listings for ipo_mode 'runrate' (switch ipo_runrate) --------------
    from .ipo_ca import q3fy27_listings, LISTINGS_Q3FY27
    lst = q3fy27_listings()
    inp['ipo']['q3fy27_listings'] = {
        'count': len(lst['listings']), 'listed': sum(1 for r in lst['listings'] if r['status'] == 'listed'),
        'scheduled': sum(1 for r in lst['listings'] if r['status'] == 'scheduled'), 'as_of': lst['as_of'],
        'source': lst['source']}
    refs['ipo']['q3fy27_listings'] = 'data/extracted/' + os.path.basename(LISTINGS_Q3FY27)
    return inp


def inputs_from_json(doc):
    """Inverse of json.dumps(inputs): JSON turns the integer P&L row keys of `pl_actual` into text, restore them."""
    out = dict(doc)
    out['pl_actual'] = {int(r): cells for r, cells in doc['pl_actual'].items()}
    return out


def _col13(qkey):
    """Column letter on sheets 10..13 (D..Q) for a projected quarter (P&L column minus 10)."""
    from .periods import col_letter
    i = QUARTERS.index(qkey) - 10
    return col_letter(4 + i)
