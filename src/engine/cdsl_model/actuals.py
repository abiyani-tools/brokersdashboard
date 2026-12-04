"""Actual-quarter P&L rows (Q1FY25..Q2FY27): typed deck constants plus the workbook's derived rows.

Typed (inputs['pl_actual']): 23-29, 32, 36-39, 41, 46, 48, 62.  Derived here with the workbook formulas:
  30 total income  = SUM(r23:r26) + r27          31 operating revenue = SUM(r23:r26)
  33 check         = r30 - r32                   40 total expenses    = SUM(r36:r39)
  42 check         = r40 - r41                   45 PBT = r30 - r40
  47 PAT = r45 - r46                             49 check = r47 - r48
  50 EPS = r47 / shares (9a B31)
Parity quirk QUIRK_ACTUALS_ARE_CONSTANTS: deck-rounded integers (Rs cr); parity for actuals = constants.
Rows 28/29 exist only from Q2FY26 (disclosed from then); [SOURCE NEEDED] none, the earlier cells are blank in the workbook.
"""
from __future__ import annotations

from .periods import QUARTERS, N_ACTUAL


def actual_rows(inputs, shares_cr):
    """{row: {qkey: value}} for the 10 actual quarters, typed rows plus derived rows."""
    pla = inputs['pl_actual']
    rows = {r: {q: v['value'] for q, v in cells.items()} for r, cells in pla.items()}
    for r in (30, 31, 33, 40, 42, 45, 47, 49, 50):
        rows[r] = {}
    for q in QUARTERS[:N_ACTUAL]:
        r = {k: rows[k][q] for k in rows if q in rows[k]}
        rows[31][q] = r[23] + r[24] + r[25] + r[26]
        rows[30][q] = rows[31][q] + r[27]
        rows[33][q] = rows[30][q] - r[32]
        rows[40][q] = r[36] + r[37] + r[38] + r[39]
        rows[42][q] = rows[40][q] - r[41]
        rows[45][q] = rows[30][q] - rows[40][q]
        rows[47][q] = rows[45][q] - r[46]
        rows[49][q] = rows[47][q] - r[48]
        rows[50][q] = rows[47][q] / shares_cr
    return rows
