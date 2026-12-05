"""data/extracted/cdsl_cash_trades_quarterly.json: NSE + BSE cash-market trades (mn) per quarter, summed from AB's
'backtesting cash' sheet (column N 'Total trades', one row per session) of the 9 Nov 2026 brokers workbook.
Read-only (data_only); the workbook is never re-saved.  Run by hand: python3 seed/build_cdsl_cash_trades.py"""
import collections
import hashlib
import json
import os
import sys

import openpyxl

WB = '/Users/abhishekbiyani/Documents/Brokers Dashboard - Final/New Model - 09.11.26/20260714_brokers dashboard v2.xlsx'
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'extracted', 'cdsl_cash_trades_quarterly.json')
KEEP = ['Q%d FY 20%d' % (q, y) for y, qs in ((25, (3, 4)), (26, (1, 2, 3, 4)), (27, (1, 2))) for q in qs]


def main(path=WB):
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    tr, n = collections.defaultdict(float), collections.Counter()
    for r in wb['backtesting cash'].iter_rows(min_row=3, values_only=True):
        if r[1] is None or not isinstance(r[13], (int, float)):
            continue
        tr[r[4]] += r[13]
        n[r[4]] += 1
    sha = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    ref = ("AB's brokers workbook '20260714_brokers dashboard v2.xlsx' (New Model - 09.11.26, sha256 %s), sheet 'backtesting cash', "
           "column N 'Total trades' (NSE + BSE cash-market trades, mn) summed over the sessions of the quarter in column E" % sha[:16])
    doc = {'broker_id': 'CDSL', 'unit': 'mn trades', 'source_ref': ref,
           'quarters': [{'quarter': q, 'trades_mn': tr[q], 'sessions': n[q]} for q in KEEP]}
    with open(OUT, 'w') as fh:
        json.dump(doc, fh, indent=1)
        fh.write('\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
