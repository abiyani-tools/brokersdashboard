"""CDSL NSE closes as database rows: out/cdsl/prices_load.sql (nothing is written to a database here).

    python3 seed/build_cdsl_prices_sql.py

NOT APPLIED; needs migrations/20261204_sb_cdsl_tables.sql first. Source: out/prices/cdsl_nse_closes.csv (NSE CM bhavcopy,
src/live/cdsl_nse_prices.py). One sb_cdsl_series row per session: series_key 'cdsl_nse_close', value = raw close, unit
'Rs', source_ref = '<bhavcopy file>; prev_close=<NSE prev close>', url = the NSE URL. Upsert on (series_key, period_date),
so it can be re-run; after this one-off load `python -m src.live.cdsl_nse_prices --db` adds only the newer sessions.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdsl_sql_util import OUT, ROOT, lit, write  # noqa: E402

sys.path.insert(0, ROOT)
from src.live.cdsl_nse_prices import db_row, read_rows  # noqa: E402

CSV = os.path.join(ROOT, 'out', 'prices', 'cdsl_nse_closes.csv')


def build(csv_path=CSV):
    rows = [db_row(r) for r in read_rows(csv_path)]
    h = ['-- CDSL NSE closes into sb_cdsl_series (seed/build_cdsl_prices_sql.py). DRAFT. NOT YET APPLIED.',
         "-- Needs migrations/20261204_sb_cdsl_tables.sql applied first, and AB's OK (CLAUDE.md rule 7).",
         '-- Upsert on (series_key, period_date): re-running replaces the same rows. %d rows, series_key cdsl_nse_close, '
         '%s..%s.' % (len(rows), rows[0]['period_date'], rows[-1]['period_date'])]
    s = '\n'.join(h) + '\n\nbegin;\n\n'
    cols = 'series_key, period_date, value, unit, is_actual, source_ref, url'
    for i in range(0, len(rows), 50):
        s += 'insert into public.sb_cdsl_series (%s) values\n' % cols
        s += ',\n'.join("  (%s, '%s'::date, %s, %s, %s, %s, %s)" % (
            lit(r['series_key']), r['period_date'], lit(r['value']), lit(r['unit']), lit(r['is_actual']),
            lit(r['source_ref']), lit(r['url'])) for r in rows[i:i + 50])
        s += ('\non conflict (series_key, period_date) do update set value = excluded.value, unit = excluded.unit,\n'
              '  is_actual = excluded.is_actual, source_ref = excluded.source_ref, url = excluded.url, loaded_at = now();\n')
    return s + '\ncommit;\n', len(rows)


def main():
    sql, n = build()
    path = os.path.join(OUT, 'prices_load.sql')
    write(path, sql)
    print('%s: %d rows' % (path, n))


if __name__ == '__main__':
    main()
