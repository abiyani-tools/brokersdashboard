"""CDSL daily closes from NSE's official CM bhavcopy archive (static files on nsearchives.nseindia.com).

    python -m src.live.cdsl_nse_prices --from 2023-04-01 --to 2026-12-04 --out out/prices/cdsl_nse_closes.csv

Two archive formats (both NSE-hosted, no cookies):
  from 2024-07-08  content/cm/BhavCopy_NSE_CM_0_0_0_<YYYYMMDD>_F_0000.csv.zip   (TckrSymb, SctySrs, ClsPric, PrvsClsgPric, TradDt, TtlTradgVol)
  before           content/historical/EQUITIES/<YYYY>/<MON>/cm<DD><MON><YYYY>bhav.csv.zip (SYMBOL, SERIES, CLOSE, PREVCLOSE, TIMESTAMP, TOTTRDQTY)
Rows: symbol CDSL, series EQ; close and prev_close exactly as NSE prints them (unadjusted).  A 404 is a holiday or
weekend and is skipped.  Downloaded zips are cached in out/prices/nse_cache/ so reruns fetch only new days.
Corporate-action days (NSE prev_close differs from the prior session's close by more than 1%) go to the ex-dates csv
with ratio = prior_close / prev_close.

Database mode (daily.yml, `python -m src.live.cdsl_nse_prices --db`): the closes live in sb_cdsl_series, series_key
'cdsl_nse_close', one row per session: period_date = trade date, value = the raw close, unit 'Rs', is_actual true,
url = the NSE URL of the file, source_ref = '<bhavcopy file name>; prev_close=<NSE PrvsClsgPric>'.  prev_close rides in
source_ref (the table has no column for it) so the ex-date test (a) above works from database rows exactly as from the
csv; a row without it falls back to the prior session's close, which leaves only test (b), the price break.  Volume is
not stored (nothing reads it).  --db reads the latest period_date, fetches only the calendar days after it (weekends
included, as above) and upserts them on (series_key, period_date) with the service key (SUPABASE_URL /
SUPABASE_SERVICE_KEY from the environment); the full history is loaded once from out/cdsl/prices_load.sql.
CSV mode (--from/--to/--out) is unchanged.  Stdlib only (requests is imported lazily by src/live/db.py).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NEW_FORMAT_FROM = dt.date(2024, 7, 8)
BASE = 'https://nsearchives.nseindia.com/content'
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/124.0 Safari/537.36')
SYMBOL, SERIES = 'CDSL', 'EQ'
SLEEP_S = 0.4
SERIES_KEY, SERIES_UNIT = 'cdsl_nse_close', 'Rs'
PREV_TAG = '; prev_close='
CSV_FIELDS = ['trade_date', 'close', 'prev_close', 'volume', 'source_file', 'source_url']
EX_FIELDS = ['ex_date', 'prior_session', 'prior_close', 'nse_prev_close', 'ratio', 'method', 'source_file', 'source_url']
_MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']


def file_and_url(d):
    """(file name, url) of the bhavcopy zip for trading date d."""
    if d >= NEW_FORMAT_FROM:
        name = 'BhavCopy_NSE_CM_0_0_0_%s_F_0000.csv.zip' % d.strftime('%Y%m%d')
        return name, '%s/cm/%s' % (BASE, name)
    mon = _MON[d.month - 1]
    name = 'cm%02d%s%dbhav.csv.zip' % (d.day, mon, d.year)
    return name, '%s/historical/EQUITIES/%d/%s/%s' % (BASE, d.year, mon, name)


def parse_row(raw_zip, d):
    """CDSL EQ row from a bhavcopy zip (bytes), or None if the symbol is absent. Parsed with csv, never eval."""
    with zipfile.ZipFile(io.BytesIO(raw_zip)) as z:
        member = z.namelist()[0]
        text = z.read(member).decode('utf-8-sig')
    for r in csv.DictReader(io.StringIO(text)):
        r = {k.strip(): (v or '').strip() for k, v in r.items() if k}
        if d >= NEW_FORMAT_FROM:
            sym, ser, close, prev, vol, when = (r['TckrSymb'], r['SctySrs'], r['ClsPric'], r['PrvsClsgPric'],
                                                r['TtlTradgVol'], r['TradDt'])
            day = dt.date.fromisoformat(when)
        else:
            sym, ser, close, prev, vol, when = (r['SYMBOL'], r['SERIES'], r['CLOSE'], r['PREVCLOSE'],
                                                r['TOTTRDQTY'], r['TIMESTAMP'])
            day = dt.datetime.strptime(when.title(), '%d-%b-%Y').date()
        if sym == SYMBOL and ser == SERIES:
            if day != d:
                raise ValueError('file for %s holds trade date %s' % (d, day))
            return {'trade_date': day.isoformat(), 'close': float(close), 'prev_close': float(prev),
                    'volume': int(float(vol))}
    return None


def fetch(url, retries=2):
    """Bytes, or None on 404.  Retries twice with backoff on other errors."""
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = e
        if attempt == retries:
            raise RuntimeError('fetch failed for %s: %s' % (url, err))
        time.sleep(2 * (attempt + 1))


def collect(start, end, cache_dir, log=print):
    """Rows for every trading day in [start, end]. Every calendar day is requested (404 = closed): NSE holds special
    Saturday / Sunday sessions (Budget day, Diwali muhurat) that a weekday-only loop would miss."""
    os.makedirs(cache_dir, exist_ok=True)
    rows = []
    d, today = start, dt.date.today()
    while d <= end:
        if True:
            name, url = file_and_url(d)
            path = os.path.join(cache_dir, name)
            miss = path + '.404'
            raw = None
            if os.path.exists(path):
                with open(path, 'rb') as fh:
                    raw = fh.read()
            elif not os.path.exists(miss):
                raw = fetch(url)
                time.sleep(SLEEP_S)
                if raw is not None:
                    with open(path, 'wb') as fh:
                        fh.write(raw)
                elif (today - d).days > 3:         # a recent 404 may just be "not published yet": do not cache it
                    open(miss, 'w').close()
            if raw is not None:
                row = parse_row(raw, d)
                if row is None:
                    log('%s: no %s %s row in %s' % (d, SYMBOL, SERIES, name))
                else:
                    row.update(source_file=name, source_url=url)
                    rows.append(row)
        d += dt.timedelta(days=1)
    return rows


def find_ex_dates(rows, threshold=0.01, break_ratio=0.6):
    """Corporate-action days, two tests: (a) NSE's prev_close differs from the prior session's close by more than
    `threshold` (relative) -> method 'prev_close', ratio prior_close / prev_close; (b) NSE leaves prev_close
    unadjusted but the close falls to below `break_ratio` (or rises above its inverse) of the prior close -> method
    'close_break', ratio prior_close / close (includes that day's market move)."""
    out = []
    for prev, cur in zip(rows, rows[1:]):
        if abs(prev['close'] - cur['prev_close']) / prev['close'] > threshold:
            method, ratio = 'prev_close', prev['close'] / cur['prev_close']
        elif not break_ratio < cur['close'] / prev['close'] < 1 / break_ratio:
            method, ratio = 'close_break', prev['close'] / cur['close']
        else:
            continue
        out.append({'ex_date': cur['trade_date'], 'prior_session': prev['trade_date'],
                    'prior_close': prev['close'], 'nse_prev_close': cur['prev_close'], 'ratio': ratio,
                    'method': method, 'source_file': cur['source_file'], 'source_url': cur['source_url']})
    return out


def write_csv(path, fields, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in fields})


def read_closes(path):
    """[(date, close)] from a closes csv, chronological."""
    with open(path, newline='') as fh:
        return [(r['trade_date'], float(r['close'])) for r in csv.DictReader(fh)]


def read_rows(path):
    """Full rows of a closes csv (floats parsed), chronological."""
    with open(path, newline='') as fh:
        return [dict(r, close=float(r['close']), prev_close=float(r['prev_close']), volume=int(r['volume']))
                for r in csv.DictReader(fh)]


def db_row(r):
    """sb_cdsl_series row for one session (a dict from collect() / read_rows())."""
    return {'series_key': SERIES_KEY, 'period_date': r['trade_date'], 'value': r['close'], 'unit': SERIES_UNIT,
            'is_actual': True, 'source_ref': '%s%s%r' % (r['source_file'], PREV_TAG, float(r['prev_close'])),
            'url': r['source_url']}


def from_db_row(d):
    """Inverse of db_row: {trade_date, close, prev_close (None if not in source_ref), source_file, source_url}."""
    name, _, prev = d['source_ref'].partition(PREV_TAG)
    return {'trade_date': d['period_date'], 'close': float(d['value']), 'prev_close': float(prev) if prev else None,
            'source_file': name, 'source_url': d['url']}


def read_closes_db(reader):
    """Session rows from sb_cdsl_series, chronological, in the shape collect() returns (a missing prev_close becomes the
    prior session's close, so the NSE-adjusted-prev_close test cannot fire for that row)."""
    rows = sorted((from_db_row(d) for d in reader.table('sb_cdsl_series', series_key=SERIES_KEY) if d['value'] is not None),
                  key=lambda r: r['trade_date'])
    for prev, cur in zip([None] + rows, rows):
        if cur['prev_close'] is None:
            cur['prev_close'] = prev['close'] if prev else cur['close']
    return rows


def sync_db(reader, writer, today, cache_dir, fetch_rows=None, log=print):
    """Fetch the sessions after the latest stored period_date up to `today` and upsert them. Returns the rows written."""
    last = reader.latest('sb_cdsl_series', 'period_date', series_key=SERIES_KEY)
    if last is None:
        raise RuntimeError('sb_cdsl_series has no %s rows: load out/cdsl/prices_load.sql first' % SERIES_KEY)
    start = dt.date.fromisoformat(last) + dt.timedelta(days=1)
    if start > today:
        log('closes up to date (latest %s)' % last)
        return []
    rows = (fetch_rows or collect)(start, today, cache_dir)
    if rows:
        writer.upsert('sb_cdsl_series', [db_row(r) for r in rows], on_conflict=('series_key', 'period_date'))
    log('%d new sessions %s..%s upserted (latest before: %s)' % (
        len(rows), rows[0]['trade_date'] if rows else '-', rows[-1]['trade_date'] if rows else '-', last))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--from', dest='start')
    ap.add_argument('--to', dest='end', default=dt.date.today().isoformat())
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'prices', 'cdsl_nse_closes.csv'))
    ap.add_argument('--cache', default=os.path.join(ROOT, 'out', 'prices', 'nse_cache'))
    ap.add_argument('--db', action='store_true',
                    help='incremental: fetch sessions after the latest sb_cdsl_series date and upsert them (service key in env)')
    a = ap.parse_args(argv)
    if a.db:
        from .db import SupabaseReader, SupabaseWriter
        sync_db(SupabaseReader(), SupabaseWriter(), dt.date.today(), a.cache)
        return 0
    if not a.start:
        ap.error('--from is required (or --db)')
    rows = collect(dt.date.fromisoformat(a.start), dt.date.fromisoformat(a.end), a.cache)
    write_csv(a.out, CSV_FIELDS, rows)
    ex = find_ex_dates(rows)
    ex_path = os.path.join(os.path.dirname(os.path.abspath(a.out)), 'cdsl_nse_ex_dates.csv')
    write_csv(ex_path, EX_FIELDS, ex)
    print('%d sessions %s..%s -> %s' % (len(rows), rows[0]['trade_date'], rows[-1]['trade_date'], a.out))
    for e in ex:
        print('corporate-action day %(ex_date)s: prior close %(prior_close)s, NSE prev_close %(nse_prev_close)s, '
              'ratio %(ratio).4f (%(method)s)' % e)
    return 0


if __name__ == '__main__':
    sys.exit(main())
