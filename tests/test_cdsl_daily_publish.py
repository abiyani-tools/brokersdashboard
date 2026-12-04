"""Daily CDSL job with a fake DB (no network): hash-gated model run, valuation row per as-of date pruned to 30, inputs
doc row, closes from and to sb_cdsl_series. The fake reader/writer mimic the PostgREST helpers of src/live/db.py."""
import datetime as dt
import importlib.util
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)

from src.live import cdsl_model_publish as P  # noqa: E402
from src.live import cdsl_nse_prices as NP  # noqa: E402

BUILT = P.build_run(named_switches=P.PUBLISHED_SWITCHES)
PRICES_CSV = P.DEFAULT_PRICES


class FakeDB:
    """Reader and writer over dict-of-lists tables."""

    def __init__(self):
        self.t = {}
        self.calls = []

    # reader
    def table(self, name, **eq):
        return [dict(r) for r in self.t.get(name, []) if all(str(r.get(k)) == str(v) for k, v in eq.items())]

    def columns(self, name, cols, order=None, limit=None, **eq):
        rows = self.table(name, **eq)
        if order:
            col, _, d = order.partition('.')
            rows.sort(key=lambda r: r[col], reverse=(d == 'desc'))
        rows = rows[:limit] if limit else rows
        return [{c: r[c] for c in cols.split(',')} for r in rows]

    def latest(self, name, column, **eq):
        v = [r[column] for r in self.table(name, **eq)]
        return max(v) if v else None

    # writer
    def insert(self, name, rows):
        self.calls.append(('insert', name))
        self.t.setdefault(name, []).extend(dict(r) for r in rows)
        return len(rows)

    def upsert(self, name, rows, on_conflict):
        self.calls.append(('upsert', name))
        tab = self.t.setdefault(name, [])
        for r in rows:
            key = tuple(r[k] for k in on_conflict)
            tab[:] = [x for x in tab if tuple(x[k] for k in on_conflict) != key]
            tab.append(dict(r))
        return len(rows)

    def update(self, name, values, **eq):
        for r in self.t.get(name, []):
            if all(str(r.get(k)) == str(v) for k, v in eq.items()):
                r.update(values)

    def delete(self, name, **filters):
        self.calls.append(('delete', name))
        ((col, spec),) = filters.items()
        op, _, val = spec.partition('.')
        assert op == 'lt'
        self.t[name] = [r for r in self.t.get(name, []) if not r[col] < val]


def _doc(as_of, pe=50.0):
    return {'daily': [{'date': '2026-01-01', 'close': 1.0, 'pe': 1.0}, {'date': as_of, 'close': 1400.0, 'pe': pe}],
            'bands': {}}


def _runs(db):
    return [r for r in db.t.get('sb_runs', []) if r['broker_id'] == 'CDSL']


# ---------------------------------------------------------------- model run: only when the content changed
def test_unchanged_content_makes_no_new_run():
    db, logs = FakeDB(), []
    first = P.publish_daily(BUILT, None, db, db, 'run-1', log=logs.append)
    assert first['model'] == 'published' and first['run_id'] == 'run-1' and len(_runs(db)) == 1
    n_lines, n_ev = len(db.t['sb_cdsl_model_lines']), len(db.t['sb_cdsl_evidence'])
    again = P.publish_daily(BUILT, None, db, db, 'run-2', log=logs.append)
    assert again['model'] == 'unchanged' and again['run_id'] == 'run-1'
    assert len(_runs(db)) == 1 and len(db.t['sb_cdsl_model_lines']) == n_lines and len(db.t['sb_cdsl_evidence']) == n_ev
    assert any('unchanged' in l for l in logs)
    assert P.HASH_TAG + P.content_hash(BUILT) in _runs(db)[0]['notes']


def test_engine_version_alone_does_not_change_the_hash():
    other = dict(BUILT, run=dict(BUILT['run'], engine_version='deadbeef0000', notes='x'))
    assert P.content_hash(other) == P.content_hash(BUILT)


def test_changed_content_makes_a_new_run():
    db = FakeDB()
    P.publish_daily(BUILT, None, db, db, 'run-1', log=lambda *_: None)
    lines = [dict(r) for r in BUILT['model_lines']]
    lines[0]['value'] += 1.0
    changed = dict(BUILT, model_lines=lines)
    assert P.content_hash(changed) != P.content_hash(BUILT)
    res = P.publish_daily(changed, None, db, db, 'run-2', log=lambda *_: None)
    assert res['model'] == 'published' and res['run_id'] == 'run-2' and len(_runs(db)) == 2
    assert sum(1 for r in db.t['sb_cdsl_model_lines'] if r['run_id'] == 'run-2') == len(lines)
    # a changed inputs doc alone is a change too
    inp = dict(BUILT, inputs_doc=dict(BUILT['inputs_doc'], levers=dict(BUILT['inputs_doc']['levers'], a=123.0)))
    assert P.publish_daily(inp, None, db, db, 'run-3', log=lambda *_: None)['model'] == 'published'


def test_failed_or_legacy_latest_run_republishes():
    db = FakeDB()
    db.t['sb_runs'] = [dict(run_id='old', broker_id='CDSL', mode='parity', status='success', started_at='2026-12-01T00:00:00',
                            notes='CDSL model (no hash)')]
    assert P.publish_daily(BUILT, None, db, db, 'new', log=lambda *_: None)['model'] == 'published'
    # a 'live' run of the transaction tracker is not a model run
    db2 = FakeDB()
    db2.t['sb_runs'] = [dict(run_id='trk', broker_id='CDSL', mode='live', status='success', started_at='2026-12-01T00:00:00',
                             notes=P.HASH_TAG + P.content_hash(BUILT))]
    assert P.latest_model_run(db2) is None


def test_inputs_doc_and_run_doc_rows():
    db = FakeDB()
    P.publish_daily(BUILT, None, db, db, 'run-1', log=lambda *_: None)
    ev = {(r['panel'], r['chart_key']): r['payload'] for r in db.t['sb_cdsl_evidence']}
    assert ev[('inputs', 'inputs_doc')] == BUILT['inputs_doc'] and ev[('inputs', 'run_doc')] == BUILT['run']
    assert len([k for k in ev if k[0] == 'inputs']) == 2 and len(ev) == len(BUILT['evidence']) + 2
    assert all(r['run_id'] == 'run-1' for r in db.t['sb_cdsl_evidence'])


def test_parity_failure_writes_nothing():
    db = FakeDB()
    bad = dict(BUILT, run=dict(BUILT['run'], parity_pass=False, parity_mismatches=3))
    with pytest.raises(RuntimeError, match='parity failed'):
        P.publish_daily(bad, _doc('2026-12-04'), db, db, 'r', log=lambda *_: None)
    assert db.t == {} and db.calls == []


# ---------------------------------------------------------------- valuation: one row per as-of date, latest 30 kept
def test_valuation_upsert_prune_to_30_and_published_when_model_unchanged():
    db = FakeDB()
    start = dt.date(2026, 10, 1)
    for i in range(35):
        d = (start + dt.timedelta(days=i)).isoformat()
        res = P.publish_daily(BUILT, _doc(d, pe=40.0 + i), db, db, 'run-%d' % i, log=lambda *_: None)
        assert res['valuation_as_of'] == d and res['model'] == ('published' if i == 0 else 'unchanged')
    rows = db.t['sb_cdsl_valuation']
    assert len(rows) == 30 and len(_runs(db)) == 1
    dates = sorted(r['as_of'] for r in rows)
    assert dates[0] == '2026-10-06' and dates[-1] == '2026-11-04'            # the latest 30 as-of dates
    assert all(r['run_id'] == 'run-0' for r in rows)                         # the (unchanged) run whose EPS it used
    last = [r for r in rows if r['as_of'] == '2026-11-04'][0]
    assert last['close'] == 1400.0 and last['ttm_pe'] == 74.0 and last['doc'] == _doc('2026-11-04', 74.0)


def test_valuation_same_day_rerun_is_an_upsert():
    db = FakeDB()
    P.publish_daily(BUILT, _doc('2026-12-04', 50.0), db, db, 'r1', log=lambda *_: None)
    P.publish_daily(BUILT, _doc('2026-12-04', 51.0), db, db, 'r2', log=lambda *_: None)
    assert [(r['as_of'], r['ttm_pe']) for r in db.t['sb_cdsl_valuation']] == [('2026-12-04', 51.0)]


def test_no_prune_below_30_and_no_valuation_without_closes():
    db = FakeDB()
    for i in range(3):
        P.publish_daily(BUILT, _doc('2026-12-0%d' % (i + 1)), db, db, 'r', log=lambda *_: None)
    assert len(db.t['sb_cdsl_valuation']) == 3 and ('delete', 'sb_cdsl_valuation') not in db.calls
    db2, logs = FakeDB(), []
    res = P.publish_daily(BUILT, None, db2, db2, 'r', log=logs.append)
    assert res['valuation_as_of'] is None and 'sb_cdsl_valuation' not in db2.t


# ---------------------------------------------------------------- closes in sb_cdsl_series
def _series_db(rows):
    db = FakeDB()
    db.t['sb_cdsl_series'] = [NP.db_row(r) for r in rows]
    return db


def test_db_row_shape_and_round_trip():
    rows = NP.read_rows(PRICES_CSV)
    assert len(rows) == 911
    d = NP.db_row(rows[0])
    assert d == {'series_key': 'cdsl_nse_close', 'period_date': '2023-04-03', 'value': 927.45, 'unit': 'Rs', 'is_actual': True,
                 'source_ref': 'cm03APR2023bhav.csv.zip; prev_close=908.75', 'url': rows[0]['source_url']}
    back = NP.from_db_row(d)
    assert (back['trade_date'], back['close'], back['prev_close'], back['source_file']) == ('2023-04-03', 927.45, 908.75,
                                                                                          'cm03APR2023bhav.csv.zip')


def test_ex_date_and_valuation_from_db_rows_equal_the_csv_run():
    rows = NP.read_rows(PRICES_CSV)
    db = _series_db(rows)
    got = NP.read_closes_db(db)
    assert [(r['trade_date'], r['close'], r['prev_close']) for r in got] == [
        (r['trade_date'], r['close'], r['prev_close']) for r in rows]
    assert NP.find_ex_dates(got) == NP.find_ex_dates(rows) and len(NP.find_ex_dates(got)) == 1
    ml = BUILT['model_lines']
    assert P.valuation_doc_db(db, ml) == P.valuation_doc(PRICES_CSV, ml)
    assert P.valuation_doc_db(FakeDB(), ml) is None


def test_ex_date_by_prev_close_works_from_db_rows():
    rows = [{'trade_date': '2026-12-01', 'close': 100.0, 'prev_close': 99.0, 'source_file': 'a', 'source_url': 'u'},
            {'trade_date': '2026-12-02', 'close': 90.0, 'prev_close': 80.0, 'source_file': 'b', 'source_url': 'u'}]
    ex = NP.find_ex_dates(NP.read_closes_db(_series_db(rows)))
    assert [(e['ex_date'], e['method'], round(e['ratio'], 4)) for e in ex] == [('2026-12-02', 'prev_close', 1.25)]


def test_prices_incremental_from_the_last_date():
    rows = NP.read_rows(PRICES_CSV)
    db = _series_db(rows[:-2])                    # DB lacks the last two sessions
    last = rows[-3]['trade_date']
    seen = {}

    def fetch(start, end, cache):
        seen['range'] = (start, end)
        return rows[-2:]

    out = NP.sync_db(db, db, dt.date(2026, 12, 5), 'cache', fetch_rows=fetch, log=lambda *_: None)
    assert seen['range'] == (dt.date.fromisoformat(last) + dt.timedelta(days=1), dt.date(2026, 12, 5))
    assert len(out) == 2 and len(db.t['sb_cdsl_series']) == 911
    assert db.t['sb_cdsl_series'][-1] == NP.db_row(rows[-1]) and ('upsert', 'sb_cdsl_series') in db.calls
    # nothing newer than today: no fetch, no write
    db.calls.clear()
    assert NP.sync_db(db, db, dt.date(2026, 12, 4), 'cache', fetch_rows=lambda *a: pytest.fail('fetched'),
                      log=lambda *_: None) == []
    assert db.calls == []
    # a fetch with no new sessions (weekend / holiday) writes nothing
    assert NP.sync_db(db, db, dt.date(2026, 12, 7), 'cache', fetch_rows=lambda *a: [], log=lambda *_: None) == []
    assert db.calls == []


def test_prices_sync_needs_the_initial_load():
    with pytest.raises(RuntimeError, match='prices_load.sql'):
        NP.sync_db(FakeDB(), FakeDB(), dt.date(2026, 12, 4), 'cache')


def test_prices_load_sql_matches_generator_and_csv():
    spec = importlib.util.spec_from_file_location('build_cdsl_prices_sql', os.path.join(ROOT, 'seed', 'build_cdsl_prices_sql.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sql, n = mod.build()
    assert n == 911 and sql.count("('cdsl_nse_close', '") == 911 and 'on conflict (series_key, period_date)' in sql
    assert open(os.path.join(ROOT, 'out', 'cdsl', 'prices_load.sql')).read() == sql
    assert 'service_key' not in sql.lower() and 'apikey' not in sql.lower()
