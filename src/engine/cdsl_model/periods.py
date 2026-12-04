"""Period keys and workbook column maps for the CDSL model (plain lists and dicts, port-friendly).

Quarter keys 'Q1FY25'..'Q4FY30' (24, index 0..23), FY keys 'FY25'..'FY30' (6).
9_PL_Model columns: quarters D..AA (D = Q1FY25), FY AC..AH. Column AB is blank.
Actual quarters = the first N_ACTUAL (10: Q1FY25..Q2FY27); the rest are estimates.
Projection sheets 10/11/12/13 use columns D..Q for Q3FY27..Q4FY30 (P&L column minus 10).
"""
from __future__ import annotations

QUARTERS = ['Q%dFY%d' % (q, fy) for fy in range(25, 31) for q in range(1, 5)]
FYS = ['FY%d' % fy for fy in range(25, 31)]
N_ACTUAL = 10  # Q1FY25..Q2FY27 are reported; Q3FY27 is the first estimate

_ABC = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'


def col_letter(n):
    """1-based column number to letters (1 -> A, 27 -> AA)."""
    s = ''
    while n:
        n, r = divmod(n - 1, 26)
        s = _ABC[r] + s
    return s


QCOLS = {k: col_letter(4 + i) for i, k in enumerate(QUARTERS)}   # D..AA
FYCOLS = {k: col_letter(29 + i) for i, k in enumerate(FYS)}      # AC..AH
PERIOD_COLS = dict(QCOLS)
PERIOD_COLS.update(FYCOLS)


def fy_of(qkey):
    """'Q3FY27' -> 'FY27'."""
    return qkey[2:]


def quarters_of_fy(fy):
    return [k for k in QUARTERS if k.endswith(fy)]


def qidx(qkey):
    return QUARTERS.index(qkey)


def is_actual(qkey):
    return qidx(qkey) < N_ACTUAL


def quarter_end_date(qkey):
    """ISO calendar date of the quarter end: Q1FY25 -> 2024-06-30 (Indian FY, April-March)."""
    q = int(qkey[1])
    fy = 2000 + int(qkey[4:])
    month = {1: 6, 2: 9, 3: 12, 4: 3}[q]
    year = fy if q == 4 else fy - 1
    day = {3: 31, 6: 30, 9: 30, 12: 31}[month]
    return '%04d-%02d-%02d' % (year, month, day)


def quarter_key_from_label(label):
    """Workbook text 'Q4 FY22' -> 'Q4FY22'."""
    return label.replace(' ', '')


def repo_period_key(p):
    """Engine key to the repo's published key: 'Q3FY27' -> 'Q3 FY 2027', 'FY28' -> 'FY 2028'."""
    if p.startswith('Q'):
        return 'Q%s FY %d' % (p[1], 2000 + int(p[4:]))
    return 'FY %d' % (2000 + int(p[2:]))
