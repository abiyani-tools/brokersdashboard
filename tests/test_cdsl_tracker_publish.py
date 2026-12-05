"""CDSL tracker publish path: run_cdsl.py --db --publish (fake DB) and the reviewed seed / load SQL."""
import importlib.util
import json
from pathlib import Path

import pytest

import run_cdsl
from src.engine import cdsl as C
from tests.fake_db import FakeDB
from tests.test_cdsl import FACTS, inputs

ROOT = Path(__file__).resolve().parent.parent


def fake_db(facts):
    lake, cal = inputs()
    db = FakeDB()
    db.t = {
        'sb_disclosure_facts': [dict(f, broker_id='CDSL') for f in facts],
        'sb_assumptions': [dict(broker_id='CDSL', key=k, value=v)
                           for k, v in {C.A_TARIFF: 3.5, C.A_SHARE: 0.8, C.A_TRAILING: 2}.items()],
        'sb_market_daily': [dict(r, source='exchangesdash_json') for r in lake],
        'sb_calendar': cal,
    }
    return db


def run_on(db, out):
    run_cdsl.main(['--db', '--publish', '--out', str(out)], reader_factory=lambda: db, writer_factory=lambda: db)


def test_db_publish_writes_a_live_cdsl_run(tmp_path):
    db = fake_db(FACTS)
    run_on(db, tmp_path)
    run = db.t['sb_runs'][0]
    assert run['broker_id'] == 'CDSL' and run['mode'] == 'live' and run['as_of_date'] == '2025-12-31'
    assert run['status'] == 'success'
    assert {r['segment'] for r in db.t['sb_daily_revenue']} == {'txn'}
    assert db.t['sb_summary_cells'] and db.t['sb_calibration']
    local = json.loads((tmp_path / '2025-12-31' / 'tables.json').read_text())
    assert local['sb_runs'][0]['run_id'] == run['run_id']   # the local copy is the published run


def test_db_publish_is_refused_on_staged_facts(tmp_path):
    db = fake_db([dict(f, status='staged') for f in FACTS])
    with pytest.raises(Exception, match='not reviewed'):
        run_on(db, tmp_path)
    assert 'sb_runs' not in db.t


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
