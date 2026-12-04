"""13_Other_Income rows 31-36: treasury roll-forward and investment income -> 9_PL_Model row 28.

Formula in words
  Investment income of a quarter = treasury at the START of the quarter x yield / 4.
  End of quarter = start + PAT of that quarter - dividend - capex / 4; it is the start of the next quarter.
  So investment income of quarter t depends on the PAT of quarter t-1 (which already contains the investment
  income of t-1): the model is SEQUENTIAL, there is no same-quarter loop.
  yield (B13) = (35 + sum of P&L row 28 for Q2FY26..Q4FY26) / average(treasury Mar-25, Mar-26).
  Treasury start (B17) = Mar-26 treasury + PAT(Q1FY27) + PAT(Q2FY27) - DPS x shares - capex / 2.
  Dividends are typed 0 except in the three cells G34, K34, O34 (Q2FY28, Q2FY29, Q2FY30), which pay
  the PAT of the previous FY x payout (payout B15 = DPS / FY26 EPS).

Workbook cells reproduced: B9 (via cas_other), B12, B13, B14, B15, B16, B17; rows 31-36 (D..Q).

Parity quirks
  QUIRK_TREASURY_TYPED_35     B12 has a typed 35 (Q1FY26 investment income, call p.9) inside the formula.
  QUIRK_TREASURY_CAPEX_HALF   B17 subtracts capex / 2 (typed 2) for H1FY27.
  QUIRK_TREASURY_PAYOUT       payout = Rs 12.75 / FY26 EPS (FY26 EPS = sum of the four quarterly EPS).
  QUIRK_DIVIDEND_CELLS        dividends are three cell-specific formulas, typed zero elsewhere;
                              Q3-Q4 FY27 dividend = 0 because the FY26 dividend is netted in B17.
  QUIRK_TREASURY_Q_COLUMN     the sheet also carries Q33/Q36 for Q4FY30 (computed here too).
"""
from __future__ import annotations


def levers(inputs, pat_q1fy27, pat_q2fy27, fy26_eps, inv_income_q2_q4_fy26, overrides=None):
    """B13 yield, B15 payout, B16 capex, B17 start. Inputs from the actual P&L rows (computed by pl.py)."""
    ov = overrides or {}
    o = inputs['other']
    t = inputs['typed_in_formula']
    b12 = o['q1fy26_investment_income'] + inv_income_q2_q4_fy26
    L = {}
    L['treasury_yield'] = ov.get('treasury_yield', b12 / ((o['treasury_mar25'] + o['treasury_mar26']) / 2))
    L['dps'] = ov.get('dps', o['dps_rs'])
    L['payout'] = ov.get('payout', L['dps'] / fy26_eps)
    L['capex'] = ov.get('capex', o['capex_cr'])
    L['treasury_start'] = ov.get('treasury_start', o['treasury_mar26'] + pat_q1fy27 + pat_q2fy27
                                 - L['dps'] * inputs['shares_cr'] - L['capex'] / t['treasury_capex_divisor'])
    L['treasury_b12'] = b12
    return L


def step(start, pat_of_quarter, dividend, capex_per_quarter):
    """One quarter of rows 31..36 for a given start: returns end (= next start)."""
    return start + pat_of_quarter - dividend - capex_per_quarter


def investment_income(start, treasury_yield):
    """Row 32 = start x yield / 4."""
    return start * treasury_yield / 4


def dividend(inputs, L, qkey, fy_pat):
    """Row 34: typed 0 cells, or previous FY PAT x payout in the three formula cells. fy_pat = {FY: PAT}."""
    o = inputs['other']
    if qkey in o['dividend_typed']:
        return o['dividend_typed'][qkey]
    if qkey in o['dividend_formula_quarters']:
        prev_fy = 'FY%d' % (int(qkey[4:]) - 1)
        return fy_pat[prev_fy] * L['payout']
    raise KeyError('no dividend rule for ' + qkey)
