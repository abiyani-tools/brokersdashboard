"""CDSL tracker publish path: run_cdsl.py --db --publish (fake DB) and the reviewed seed / load SQL."""
import importlib.util
import json
from pathlib import Path

import pytest

import run_cdsl
from src.engine import cdsl as C
from src.live import db as DB
from tests.test_cdsl import FACTS, inputs

ROOT = Path(__file__).resolve().parent.parent


class FakeReader:
    def __init__(self, tables):
        self.tables = tables

    def table(self, name, **eq):
        return [r for r in self.tables.get(name, []) if all(str(r.get(k)) == str(v) for k, v in eq.items())]


class FakeWriter:
    def __init__(self):
        self.rows, self.updates = {}, []

    def insert(self, table, rows, returning=False):
        self.rows.setdefault(table, []).extend(rows)
        return len(rows)

    def update(self, table, values, **eq):
        self.updates.append((table, values, eq))


def fake_db(monkeypatch, facts):
    lake, cal = inputs()
    tables = {
        'sb_disclosure_facts': [dict(f, broker_id='CDSL') for f in facts],
        'sb_assumptions': [dict(broker_id='CDSL', key=k, value=v)
                           for k, v in {C.A_TARIFF: 3.5, C.A_SHARE: 0.8, C.A_TRAILING: 2}.items()],
        'sb_market_daily': [dict(r, source='exchangesdash_json') for r in lake],
        'sb_calendar': cal,
    }
    writer = FakeWriter()
    monkeypatch.setattr(DB, 'SupabaseReader', lambda: FakeReader(tables))
    monkeypatch.setattr(DB, 'SupabaseWriter', lambda: writer)
    return writer


def test_db_publish_writes_a_live_cdsl_run(monkeypatch, tmp_path):
    writer = fake_db(monkeypatch, FACTS)
    run_cdsl.main(['--db', '--publish', '--out', str(tmp_path)])
    run = writer.rows['sb_runs'][0]
    assert run['broker_id'] == 'CDSL' and run['mode'] == 'live' and run['as_of_date'] == '2025-12-31'
    assert writer.updates[-1][1]['status'] == 'success'
    assert {r['segment'] for r in writer.rows['sb_daily_revenue']} == {'txn'}
    assert writer.rows['sb_summary_cells'] and writer.rows['sb_calibration']


def test_db_publish_is_refused_on_staged_facts(monkeypatch, tmp_path):
    writer = fake_db(monkeypatch, [dict(f, status='staged') for f in FACTS])
    with pytest.raises(Exception, match='not reviewed'):
        run_cdsl.main(['--db', '--publish', '--out', str(tmp_path)])
    assert not writer.rows


def test_seed_facts_are_reviewed_and_the_load_sql_carries_them():
    seed = json.loads((ROOT / 'seed' / 'cdsl_facts.json').read_text())
    assert len(seed['facts']) == 8 and {f['status'] for f in seed['facts']} == {'reviewed'}
    assert all('sha256' in f['source_ref'] and 'p.18' in f['source_ref'] for f in seed['facts'])
    spec = importlib.util.spec_from_file_location('tracker_sql', ROOT / 'seed' / 'build_cdsl_tracker_sql.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sql, nf, na = mod.build()
    assert (nf, na) == (8, 3)
    assert sql.count("'cdsl_txn_charges_cr', '', ") == 8 and sql.strip().endswith(';')
    assert (ROOT / 'out' / 'cdsl' / 'tracker_load.sql').read_text() == sql
