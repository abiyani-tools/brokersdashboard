"""13_Other_Income rows 26-29: e-CAS, e-voting, other operating -> 9_PL_Model row 29 (ex-investment income).

Formula in words
  e-CAS (row 26) = same quarter last year x (1 + 5%); e-voting (row 27) = same quarter last year x (1 + 10%);
  the first four projected quarters (Q3FY27..Q2FY28) take the same quarter of the typed history C50:D53
  (Q3FY26..Q2FY27).  Other operating (row 28) = flat average of the last four quarters of
  (other income ex-investment - e-CAS - e-voting) (B9 = AVERAGE(F50:F53)).  Row 29 = rows 26 + 27 + 28.

Workbook cells reproduced: B7, B8, B9; rows 26, 27, 28, 29 (D..Q); history rows 50-53 (E, F).

Parity quirks
  QUIRK_CAS_FIXED_HISTORY   D26:G27 read the fixed history cells C50:D53; B9 averages the fixed window F50:F53.
  QUIRK_EVOTING_TYPED_22    D53 (Q2FY27 e-voting, 22) is typed, call-sourced.
"""
from __future__ import annotations

from .periods import QUARTERS, N_ACTUAL

HIST_QUARTERS = ['Q3FY26', 'Q4FY26', 'Q1FY27', 'Q2FY27']      # rows 50..53


def history(inputs):
    """Rows 50-53: C e-CAS, D e-voting (typed), E P&L row 29 actual, F = E - C - D (other operating)."""
    o = inputs['other']
    rows = []
    for i, q in enumerate(HIST_QUARTERS):
        c, d = o['history_ecas_q3fy26_q2fy27'][i], o['history_evoting_q3fy26_q2fy27'][i]
        e = inputs['pl_actual'][29][q]['value']
        rows.append({'quarter': q, 'ecas': c, 'evoting': d, 'other_ex_inv': e, 'other_operating': e - c - d})
    return rows


def levers(inputs, overrides=None):
    ov = overrides or {}
    h = history(inputs)
    return {'ecas_growth': ov.get('ecas_growth', inputs['other']['ecas_growth']),
            'evoting_growth': ov.get('evoting_growth', inputs['other']['evoting_growth']),
            'other_operating': ov.get('other_operating', sum(r['other_operating'] for r in h) / 4)}


def project(inputs, L):
    """Rows 26-29 for the 14 estimate quarters: {row: {qkey: value}}."""
    h = history(inputs)
    out = {r: {} for r in (26, 27, 28, 29)}
    for i, q in enumerate(QUARTERS[N_ACTUAL:]):
        if i < 4:
            base_c, base_v = h[i]['ecas'], h[i]['evoting']
        else:
            p = QUARTERS[N_ACTUAL + i - 4]
            base_c, base_v = out[26][p], out[27][p]
        out[26][q] = base_c * (1 + L['ecas_growth'])
        out[27][q] = base_v * (1 + L['evoting_growth'])
        out[28][q] = L['other_operating']
        out[29][q] = out[26][q] + out[27][q] + out[28][q]
    return out
