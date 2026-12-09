"""10_IPO_CA: IPO and corporate-action income -> 9_PL_Model row 25 (columns D..Q = Q3FY27E..Q4FY30E).

Formula in words
  Quarter income = base (fitted intercept) + main-board IPOs x Rs-per-IPO x appetite + demerger fees.
  Rs-per-IPO = fitted slope x CDSL BO accounts (lakh) / 1000.
  IPO count: FY27E = FY26 count x (1 + 3-year CAGR FY23..FY26); FY28E..FY30E grow at the 4-year CAGR
  FY22..FY26.  Q3FY27/Q4FY27 = (FY27E - H1 actual 71) split by the Q3:Q4 seasonality; other quarters =
  year count x seasonality share (FY24..FY26 pattern).
  Demerger fee = holders x CDSL share x Rs 10 / 10^7 (Rs crore), booked in the quarter key of the event.
  Calibration (rows 48-61, Q1FY24..Q2FY27): y = IPO/CA revenue - demerger fees, x = IPOs x accounts/1000;
  intercept = C63, slope = C64 (R2 C65, standard error C66).

Workbook cells reproduced
  B7, B8, B9, B10, B11, B12:B15, B16, B17, B18, B24, C24:F24, C25:F25; rows 34-41 (D..Q); rows 48-61 (B, C, E, F, G, H, I);
  C63:C67; C112, C113.

Parity quirks
  QUIRK_IPO_CAGR_TYPED_EXP   C112 = (FY26/FY23)^(1/3)-1, C113 = (FY26/FY22)^(1/4)-1 (typed exponents).
  QUIRK_IPO_FIXED_WINDOWS    seasonality over rows 48:59 (FY24-FY26), regression rows 48:61 (14 quarters),
                             monthly SUMIFS rows 121:163, demerger SUMIFS rows 74:89.
  QUIRK_IPO_DEMERGER_SHARE   ALL demerger fees (history and future) use today's CDSL share (9a B10), so changing
                             the share moves the calibrated intercept and slope (coupling 9a B10 -> G48:G61).
  QUIRK_IPO_H1_ACTUAL        D34/E34 = (FY27E count - H1 actual) x Q3 or Q4 share / (Q3 + Q4 shares);
                             negative if H1 exceeds the annual estimate.
  QUIRK_IPO_FY24_TYPED       E48:F51 typed FY24 values (BO accounts, revenue).

Switch ipo_mode 'runrate' (named switch `ipo_runrate`, not in the workbook; AB approved 9 Dec 2026)
  The workbook back-solves H2FY27 as (FY26 count x 1.41 - H1 actual), giving Q3FY27 56 and Q4FY27 26.5 IPOs, while
  Q3FY27 actually lists about 42 (Oct 18, Nov 7, Dec about 17) against 63 in Q2FY27.  Under 'runrate':
    Q3FY27 = listed + scheduled main-board IPOs (lever ipo_q3fy27_count, data/extracted/cdsl_ipo_listings_q3fy27.json);
    Q4FY27 = Q3FY27 x Q4 share / Q3 share (the Q3 run-rate carried with the usual Q3 -> Q4 seasonal step);
    FY27 count = H1 actual + Q3 + Q4; FY28..FY30 = previous FY x (1 + ipo_runrate_growth_after, 10%), x seasonality.
  Rs-per-IPO, base, appetite and demerger fees are unchanged.
"""
from __future__ import annotations

import json
import os

from .periods import QUARTERS, N_ACTUAL, fy_of, quarter_end_date
from .stats import ols

LISTINGS_Q3FY27 = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'data', 'extracted',
                              'cdsl_ipo_listings_q3fy27.json')
RUNRATE_GROWTH_AFTER = 0.10     # FY28..FY30 main-board IPO growth under ipo_mode 'runrate' (AB, 9 Dec 2026)
IPO_MODES = ('workbook', 'runrate')

CAL_QUARTERS = ['Q%dFY%d' % (q, fy) for fy in (24, 25, 26) for q in (1, 2, 3, 4)] + ['Q1FY27', 'Q2FY27']  # rows 48..61


def main_board_count_by_quarter(inputs, qkey):
    """SUMIFS($C$121:$C$163, $B$121:$B$163, key)."""
    return sum(r['main_board_count'] for r in inputs['ipo']['monthly'] if r['quarter'] == qkey)


def demerger_fees_by_quarter(inputs, qkey, share, fee=None):
    """SUMIFS($I$74:$I$89, $D$74:$D$89, key), I = holders x share x Rs per record / 10^7."""
    fee = inputs['ipo']['fee_per_record_rs'] if fee is None else fee
    return sum(d['holders'] * share * fee / 10 ** 7 for d in inputs['ipo']['demergers'] if d['quarter'] == qkey)


def q3fy27_listings(path=LISTINGS_Q3FY27):
    """Main-board listings in Q3FY27 (listed + scheduled), as of the file's as_of date."""
    with open(path) as fh:
        return json.load(fh)


def calibration(inputs, share, fee=None):
    """Rows 48-61 and the fit C63:C67."""
    ip = inputs['ipo']
    rows, xs, ys = [], [], []
    for q in CAL_QUARTERS:
        if q in ip['calibration_typed_fy24']:
            t = ip['calibration_typed_fy24'][q]
            bo, rev = t['bo_accounts_lakh'], t['ipo_ca_revenue_cr']
        else:
            bo = inputs['pl_actual'][62][q]['value']
            rev = inputs['pl_actual'][25][q]['value']
        cnt = main_board_count_by_quarter(inputs, q)
        dem = demerger_fees_by_quarter(inputs, q, share, fee)
        h = rev - dem
        x = cnt * bo / 1000
        rows.append({'quarter': q, 'main_board_ipos': cnt, 'bo_lakh': bo, 'revenue': rev, 'demerger': dem,
                     'revenue_ex_demerger': h, 'ipos_x_accounts': x})
        xs.append(x)
        ys.append(h)
    fit = ols(xs, ys)
    return {'rows': rows, 'intercept': fit['intercept'], 'slope': fit['slope'], 'rsq': fit['rsq'],
            'steyx': fit['steyx'], 'n': fit['n']}


def seasonality(inputs):
    """B12:B15: share of FY24-FY26 main-board IPOs listed in Q1..Q4 (rows 48:59)."""
    cnt = {q: main_board_count_by_quarter(inputs, q) for q in CAL_QUARTERS[:12]}
    total = sum(cnt.values())
    return [sum(cnt['Q%dFY%d' % (n, fy)] for fy in (24, 25, 26)) / total for n in (1, 2, 3, 4)]


def levers(inputs, share, overrides=None):
    """Levers of 10_IPO_CA; `share` = final 9a B10 (the demerger coupling)."""
    ov = overrides or {}
    ann = inputs['ipo']['annual_main_board_count']
    t = inputs['typed_in_formula']
    fee = ov.get('ipo_fee_per_record', inputs['ipo']['fee_per_record_rs'])
    cal = calibration(inputs, share, fee)
    L = {}
    L['ipo_growth_fy27'] = ov.get('ipo_growth_fy27', (ann['FY26'] / ann['FY23']) ** (1.0 / t['ipo_cagr_years_fy27']) - 1)
    L['ipo_growth_after'] = ov.get('ipo_growth_after', (ann['FY26'] / ann['FY22']) ** (1.0 / t['ipo_cagr_years_after']) - 1)
    L['ipo_base'] = ov.get('ipo_base', cal['intercept'])
    L['ipo_slope'] = ov.get('ipo_slope', cal['slope'])
    L['ipo_seasonality'] = ov.get('ipo_seasonality', seasonality(inputs))
    L['ipo_fee_per_record'] = fee
    L['ipo_h1_actual'] = ov.get('ipo_h1_actual', main_board_count_by_quarter(inputs, 'Q1FY27')
                                + main_board_count_by_quarter(inputs, 'Q2FY27'))
    L['ipo_fy26_count'] = ov.get('ipo_fy26_count', ann['FY26'])
    L['ipo_appetite'] = ov.get('ipo_appetite', dict(inputs['ipo']['appetite_factor']))
    # ipo_mode 'runrate' only (no effect on the workbook run)
    L['ipo_q3fy27_count'] = ov.get('ipo_q3fy27_count', inputs['ipo']['q3fy27_listings']['count'])
    L['ipo_runrate_growth_after'] = ov.get('ipo_runrate_growth_after', RUNRATE_GROWTH_AFTER)
    return L


def annual_counts(L):
    """C24:F24: main-board IPOs for FY27E..FY30E."""
    c = L['ipo_fy26_count'] * (1 + L['ipo_growth_fy27'])
    out = {'FY27': c}
    for fy in ('FY28', 'FY29', 'FY30'):
        c = c * (1 + L['ipo_growth_after'])
        out[fy] = c
    return out


def annual_counts_runrate(L):
    """FY27..FY30 main-board IPOs under ipo_mode 'runrate' (FY27 = H1 actual + Q3 known + Q4 from the Q3 run-rate)."""
    s = L['ipo_seasonality']
    q3 = L['ipo_q3fy27_count']
    q4 = q3 * s[3] / s[2]
    c = L['ipo_h1_actual'] + q3 + q4
    out = {'FY27': c}
    for fy in ('FY28', 'FY29', 'FY30'):
        c = c * (1 + L['ipo_runrate_growth_after'])
        out[fy] = c
    return out, {'Q3FY27': q3, 'Q4FY27': q4}


def project(inputs, L, accounts_lakh, share, mode='workbook'):
    """Rows 34-41 for the 14 estimate quarters. accounts_lakh = {qkey: P&L row 62}. mode: 'workbook' | 'runrate'."""
    if mode not in IPO_MODES:
        raise NotImplementedError("ipo_mode '%s' (known: %s)" % (mode, ', '.join(IPO_MODES)))
    s = L['ipo_seasonality']
    if mode == 'runrate':
        ann, fy27_q = annual_counts_runrate(L)
    else:
        ann, fy27_q = annual_counts(L), None
    out = {r: {} for r in (34, 35, 36, 37, 38, 39, 40, 41)}
    for q in QUARTERS[N_ACTUAL:]:
        fy = fy_of(q)
        qn = int(q[1])
        if fy27_q and q in fy27_q:
            out[34][q] = fy27_q[q]
        elif fy == 'FY27':     # QUIRK_IPO_H1_ACTUAL
            out[34][q] = (ann['FY27'] - L['ipo_h1_actual']) * s[qn - 1] / (s[2] + s[3])
        else:
            out[34][q] = ann[fy] * s[qn - 1]
        out[35][q] = accounts_lakh[q]
        out[36][q] = L['ipo_slope'] * out[35][q] / 1000
        out[37][q] = L['ipo_appetite'][fy]
        out[38][q] = out[34][q] * out[36][q] * out[37][q]
        out[39][q] = L['ipo_base']
        fee = L['ipo_fee_per_record']
        out[40][q] = sum(d['holders'] * share * fee / 10 ** 7 for d in inputs['ipo']['demergers']
                         if d['quarter'] == q)
        out[41][q] = out[38][q] + out[39][q] + out[40][q]
    return out
