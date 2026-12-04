"""11_Online_Data: online (KYC) data charges and projected CDSL BO accounts -> 9_PL_Model rows 26 and 62.

Formula in words
  Industry demat accounts (CDSL + NSDL, lakh) grow at last year's rate (Mar-26 / Mar-25), compounded
  quarterly as (1+g)^(1/4).  Net new industry accounts per quarter drive online data income:
  income = a + b x net new (a, b from an OLS fit on 9 quarters Q2FY25..Q2FY27 of reported row 26).
  CDSL BO accounts = industry accounts x CDSL share (FY27-to-date average, 9a B10).

Workbook cells reproduced
  B7 growth, B8 taper, B9:B11, B12/B13 (= C44/C45 intercept, slope), rows 21-25 (D..Q), calibration rows 34-42.

Parity quirks
  QUIRK_ONLINE_FIXED_CELLS   B7 reads fixed Mar-26 / Mar-25 cells; D22/D23 read the fixed Sep-26 cell.
  QUIRK_ONLINE_WINDOW        regression window is rows 34..42 (9 quarters), does not roll.
  QUIRK_ONLINE_TAPER_ZERO    B8 typed 0 (sheet text E8 mentions an obsolete 1-point taper).
  QUIRK_ONLINE_SHARE_JUMP    projected accounts use the FY27-to-date share, so Q3FY27 (2,008.2) jumps +3.8%
                             from the Q2FY27 actual 1,934.
"""
from __future__ import annotations

from .periods import QUARTERS, N_ACTUAL, quarter_end_date, fy_of
from .stats import ols

CAL_QUARTERS = QUARTERS[1:10]          # Q2FY25..Q2FY27 = sheet rows 34..42


def industry_accounts(inputs, date):
    """5_CDSL_Share C + D at a month-end (lakh)."""
    return inputs['cdsl_bo_lakh'][date] + inputs['nsdl_lakh'][date]


def calibration(inputs):
    """Rows 34-42: C accounts, D net new, E reported online income; plus the OLS fit (C44, C45, C46, C47)."""
    rows, xs, ys = [], [], []
    for q in CAL_QUARTERS:
        i = QUARTERS.index(q)
        c = industry_accounts(inputs, quarter_end_date(q))
        prev = industry_accounts(inputs, quarter_end_date(QUARTERS[i - 1]))
        e = inputs['pl_actual'][26][q]['value']
        rows.append({'quarter': q, 'accounts': c, 'net_new': c - prev, 'online_income': e})
        xs.append(c - prev)
        ys.append(e)
    fit = ols(xs, ys)
    for r in rows:
        r['fitted'] = fit['intercept'] + fit['slope'] * r['net_new']
    return {'rows': rows, 'intercept': fit['intercept'], 'slope': fit['slope'], 'rsq': fit['rsq'],
            'steyx': fit['steyx'], 'n': fit['n']}


def levers(inputs, overrides=None):
    """B7..B13 as computed in the workbook (each derived lever uses the final value of its precedent)."""
    ov = overrides or {}
    cal = calibration(inputs)
    L = {}
    g0 = (industry_accounts(inputs, '2026-03-31') / industry_accounts(inputs, '2025-03-31')) - 1
    L['online_growth_h2fy27'] = ov.get('online_growth_h2fy27', g0)
    L['online_taper'] = ov.get('online_taper', inputs['online']['taper'])
    L['online_growth_fy28'] = ov.get('online_growth_fy28', L['online_growth_h2fy27'] - L['online_taper'])
    L['online_growth_fy29'] = ov.get('online_growth_fy29', L['online_growth_fy28'] - L['online_taper'])
    L['online_growth_fy30'] = ov.get('online_growth_fy30', L['online_growth_fy29'] - L['online_taper'])
    L['online_base'] = ov.get('online_base', cal['intercept'])
    L['online_slope'] = ov.get('online_slope', cal['slope'])
    return L


def project(inputs, L, share):
    """Rows 21..25 for the 14 estimate quarters: {row: {qkey: value}}."""
    growth_by_fy = {'FY27': L['online_growth_h2fy27'], 'FY28': L['online_growth_fy28'],
                    'FY29': L['online_growth_fy29'], 'FY30': L['online_growth_fy30']}
    npq = inputs['typed_in_formula']['online_compounding_quarters_per_year']
    base_ind = industry_accounts(inputs, '2026-09-30')
    out = {r: {} for r in (21, 22, 23, 24, 25)}
    prev = None
    for q in QUARTERS[N_ACTUAL:]:
        g = growth_by_fy[fy_of(q)]
        out[21][q] = g
        start = base_ind if prev is None else out[22][prev]
        out[22][q] = start * (1 + g) ** (1.0 / npq)
        out[23][q] = out[22][q] - start
        out[24][q] = L['online_base'] + L['online_slope'] * out[23][q]
        out[25][q] = out[22][q] * share
        prev = q
    return out
