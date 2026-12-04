"""12_Txn_Charges: transaction charges -> 9_PL_Model row 24 (columns D..Q = Q3FY27E..Q4FY30E).

Formula in words
  Q3FY27 is the live nowcast: quarter-to-date charges + average per regular session x sessions left
  (9a B22, B24; typed inputs B19..B23).  Debits per account for Q3FY27 is BACK-SOLVED from that nowcast:
  charges -> debits (x10/Rs per debit) -> / accounts.  Q4FY27, Q1FY28, Q2FY28 take the calibrated debits
  per account of the same quarter last year (calibration rows 31, 32, 33 = Q4FY26, Q1FY27, Q2FY27)
  x (1 + drift).  Every later quarter = same quarter last year x (1 + drift).
  debits (mn) = accounts (mn) x debits per account;  charges (Rs cr) = debits x Rs 3.5 / 10.
  drift = (average year-on-year change in debits per account over Q3FY26..Q2FY27) / 2.

Workbook cells reproduced
  B7 (Rs per debit), B8, B9, B10; rows 16-19 (D..Q); calibration rows 26-33 (B, C, D, E, H).

Parity quirks
  QUIRK_TXN_NOWCAST_TYPED   9a B19..B23 are typed (tracker run of 26 Nov 2026). The live daily nowcast of
                            `src/engine/cdsl.py` will replace the typed one later as a NAMED SWITCH
                            (`txn_nowcast_source`); it is NOT wired here.
  QUIRK_TXN_DRIFT_FIXED     B8 averages the fixed window H30:H33; B9 divides by a typed 2 (AB decision).
  QUIRK_TXN_CAL_CELLS       E17, F17, G17 point to absolute calibration cells E31, E32, E33.
"""
from __future__ import annotations

from .periods import QUARTERS, N_ACTUAL, quarter_end_date

CAL_QUARTERS = QUARTERS[2:10]          # Q3FY25..Q2FY27 = rows 26..33


def nowcast(inputs):
    """9a B22 (average per regular session) and B24 (quarter estimate)."""
    n = inputs['txn_nowcast']
    avg = (n['qtd_txn_cr'] - n['muhurat_cr']) / n['regular_sessions_done']
    return {'avg_per_session': avg, 'quarter_estimate': n['qtd_txn_cr'] + avg * n['regular_sessions_left']}


def calibration(inputs):
    """Rows 26-33: B charges, C debits (mn), D accounts (mn), E debits per account; H = E / E[-4] - 1."""
    rate = inputs['txn']['rs_per_debit']
    rows = []
    for q in CAL_QUARTERS:
        b = inputs['pl_actual'][24][q]['value']
        c = b * 10 / rate
        d = inputs['pl_actual'][62][q]['value'] / 10
        rows.append({'quarter': q, 'charges': b, 'debits': c, 'accounts_mn': d, 'debits_per_account': c / d})
    for i, r in enumerate(rows):
        r['yoy'] = r['debits_per_account'] / rows[i - 4]['debits_per_account'] - 1 if i >= 4 else None
    return rows


def levers(inputs, overrides=None):
    ov = overrides or {}
    cal = calibration(inputs)
    nc = nowcast(inputs)
    raw = sum(r['yoy'] for r in cal[4:8]) / 4                     # H30:H33
    L = {}
    L['txn_nowcast_avg_session'] = ov.get('txn_nowcast_avg_session', nc['avg_per_session'])
    L['txn_q3fy27_nowcast'] = ov.get('txn_q3fy27_nowcast', nc['quarter_estimate'])
    L['txn_rs_per_debit'] = ov.get('txn_rs_per_debit', inputs['txn']['rs_per_debit'])
    L['txn_drift_raw'] = ov.get('txn_drift_raw', raw)
    L['txn_drift'] = ov.get('txn_drift', L['txn_drift_raw'] / inputs['typed_in_formula']['txn_drift_divisor'])
    return L


def project(inputs, L, accounts_lakh):
    """Rows 16-19 for the 14 estimate quarters. accounts_lakh = {qkey: P&L row 62 value}."""
    rate, drift = L['txn_rs_per_debit'], L['txn_drift']
    cal = calibration(inputs)
    cal_dpa = {r['quarter']: r['debits_per_account'] for r in cal}
    out = {r: {} for r in (16, 17, 18, 19)}
    for i, q in enumerate(QUARTERS[N_ACTUAL:]):
        out[16][q] = accounts_lakh[q] / 10
        if i == 0:                                     # D: Q3FY27 back-solved from the nowcast
            out[19][q] = L['txn_q3fy27_nowcast']
            out[18][q] = out[19][q] * 10 / rate
            out[17][q] = out[18][q] / out[16][q]
        else:
            if i in (1, 2, 3):                         # E, F, G: absolute calibration cells E31, E32, E33
                base = cal_dpa[('Q4FY26', 'Q1FY27', 'Q2FY27')[i - 1]]
            else:                                      # H..Q: same quarter last year (4 columns left)
                base = out[17][QUARTERS[N_ACTUAL + i - 4]]
            out[17][q] = base * (1 + drift)
            out[18][q] = out[16][q] * out[17][q]
            out[19][q] = out[18][q] * rate / 10
    return out
