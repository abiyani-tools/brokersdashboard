"""Shared helpers for the CDSL load-SQL generators (no database access; text only)."""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
EX = os.path.join(ROOT, 'data', 'extracted')
OUT = os.path.join(ROOT, 'out', 'cdsl')
FIXTURE = os.path.join(ROOT, 'tests', 'fixtures', 'cdsl_model_wb_20261204.json')


def load_json(path):
    with open(path) as fh:
        return json.load(fh)


def lit(v):
    """SQL literal: NULL, number, or a quoted string (quotes doubled)."""
    if v is None:
        return 'NULL'
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def repo_key(k):
    """'Q3FY25' -> 'Q3 FY 2025', 'FY24' -> 'FY 2024'; keys already in the repo form (and dates, 'all') pass through."""
    if len(k) == 6 and k[0] == 'Q' and k[2:4] == 'FY' and k[4:].isdigit():
        return 'Q%s FY %d' % (k[1], 2000 + int(k[4:]))
    if len(k) == 4 and k[:2] == 'FY' and k[2:].isdigit():
        return 'FY %d' % (2000 + int(k[2:]))
    return k


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as fh:
        fh.write(text)


# sb_disclosure_facts insert columns and one row's values: the CDSL facts load (build_cdsl_facts_sql.py) and the tracker
# load (build_cdsl_tracker_sql.py) write the same shape
FACT_COLS = ('broker_id, period_type, period_key, metric, segment, value, unit, page, table_label, source_ref, '
             'extracted_by, status, reviewed_at, note')


def fact_row_sql(r):
    vals = [r['broker_id'], r['period_type'], r['period_key'], r['metric'], r['segment'], r['value'], r['unit'], r['page'],
            r['table_label'], r['source_ref'], r['extracted_by'], r['status']]
    return '  (' + ', '.join(lit(v) for v in vals) + ", '%s'::timestamptz, %s)" % (r['reviewed_at'], lit(r['note']))
