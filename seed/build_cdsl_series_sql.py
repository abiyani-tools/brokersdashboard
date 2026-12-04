"""CDSL market time series as database rows: out/cdsl/series_load.sql (nothing is written to a database here).

    python3 seed/build_cdsl_series_sql.py

NOT APPLIED; needs migrations/20261204_sb_cdsl_tables.sql first. Sources: data/extracted/cdsl_market_series.json (official
values: SEBI Monthly Bulletin, cdslindia.com, niftyindices.com; approved by AB 4 Dec 2026) and the quarter-end market-wide
holders (crore) from the workbook fixture, 4_Market_Folios column G (cleaned shareholder database). Upsert on the primary key
(series_key, period_date), so it can be re-run.
Period dates: a month 'YYYY-MM' is its month-end; Nifty uses its quarter-end trading date; an annual IPO count is the FY end
(31 March) and the year-to-date row is the last month it covers (unit 'count, year to date').
"""
import calendar
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdsl_sql_util import EX, FIXTURE, OUT, load_json, lit, write  # noqa: E402

UNITS = {'cdsl_bo_lakh': 'lakh', 'nsdl_accounts_lakh': 'lakh', 'nifty500_close': 'index', 'ipo_mainboard_count': 'count',
         'ipo_mainboard_raised_cr': 'Rs crore', 'ipo_sme_count': 'count', 'ipo_sme_raised_cr': 'Rs crore',
         'ipo_annual_count': 'count'}
FIRST_HOLDERS_ROW, LAST_HOLDERS_ROW = 5, 23


def _date(series, rec):
    if rec.get('date'):
        return rec['date']
    k = rec['period_key']
    m = re.fullmatch(r'(\d{4})-(\d{2})', k)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        return '%04d-%02d-%02d' % (y, mo, calendar.monthrange(y, mo)[1])
    m = re.fullmatch(r'FY(\d{2})', k)
    if m:
        return '20%s-03-31' % m.group(1)
    m = re.match(r'FY(\d{2}) to date \(Apr-(\w{3}) (\d{4})\)', k)
    if m:
        mo = list(calendar.month_abbr).index(m.group(2))
        y = int(m.group(3))
        return '%04d-%02d-%02d' % (y, mo, calendar.monthrange(y, mo)[1])
    raise ValueError('unparsed period %r in %s' % (k, series))


def collect():
    """[dict(series_key, period_date, value, unit, is_actual, source_ref, url)]"""
    mkt = load_json(os.path.join(EX, 'cdsl_market_series.json'))['series']
    rows = []
    for key, recs in mkt.items():
        for rec in recs:
            unit = UNITS[key]
            if key == 'ipo_annual_count' and 'to date' in rec['period_key']:
                unit = 'count, year to date'
            rows.append(dict(series_key=key, period_date=_date(key, rec), value=rec.get('value'), unit=unit, is_actual=True,
                             source_ref=rec['source_ref'], url=rec.get('url')))
    cells = load_json(FIXTURE)['cells']['4_Market_Folios']
    for n in range(FIRST_HOLDERS_ROW, LAST_HOLDERS_ROW + 1):
        d, v = cells['B%d' % n]['v'][:10], cells['G%d' % n]['v']
        rows.append(dict(series_key='holders_qe_cr', period_date=d, value=v, unit='crore', is_actual=True,
                         source_ref='CDSL_AIC_Method2_Workings.xlsx 4_Market_Folios!G%d (shareholder_db_master.xlsx, cleaned)' % n,
                         url=None))
    seen = set()
    for r in rows:
        k = (r['series_key'], r['period_date'])
        assert k not in seen, 'duplicate series row %s' % (k,)
        seen.add(k)
        assert r['source_ref'], k
    return rows


def build():
    rows = collect()
    counts = {}
    for r in rows:
        counts[r['series_key']] = counts.get(r['series_key'], 0) + 1
    h = ['-- CDSL market series into sb_cdsl_series (seed/build_cdsl_series_sql.py). DRAFT. NOT YET APPLIED.',
         "-- Needs migrations/20261204_sb_cdsl_tables.sql applied first, and AB's OK (CLAUDE.md rule 7).",
         '-- Upsert on (series_key, period_date): re-running replaces the same rows. %d rows: %s.' % (
             len(rows), ', '.join('%s %d' % kv for kv in counts.items()))]
    s = '\n'.join(h) + '\n\nbegin;\n\n'
    cols = 'series_key, period_date, value, unit, is_actual, source_ref, url'
    for i in range(0, len(rows), 50):
        s += 'insert into public.sb_cdsl_series (%s) values\n' % cols
        s += ',\n'.join("  (%s, '%s'::date, %s, %s, %s, %s, %s)" % (
            lit(r['series_key']), r['period_date'], lit(r['value']), lit(r['unit']), lit(r['is_actual']),
            lit(r['source_ref']), lit(r['url'])) for r in rows[i:i + 50])
        s += ('\non conflict (series_key, period_date) do update set value = excluded.value, unit = excluded.unit,\n'
              '  is_actual = excluded.is_actual, source_ref = excluded.source_ref, url = excluded.url, loaded_at = now();\n')
    return s + '\ncommit;\n', len(rows), counts


def main():
    sql, n, counts = build()
    path = os.path.join(OUT, 'series_load.sql')
    write(path, sql)
    print('%s: %d rows %s' % (path, n, counts))


if __name__ == '__main__':
    main()
