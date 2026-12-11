"""CDSL model publisher (run_cdsl_model.py, src/live/cdsl_model_publish.py), the load-SQL generators and the migration.
No database is touched; the DB writer is a fake."""
import importlib.util
import json
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)

from src.engine.cdsl_model import periods  # noqa: E402
from src.live import cdsl_model_publish as P  # noqa: E402

FX = P.load_fixture()
BUILT = P.build_run()
MIGRATION = os.path.join(ROOT, 'migrations', '20261204_sb_cdsl_tables.sql')


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'seed', name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tuples(sql):
    """Row tuples of the one-row-per-line VALUES lists: list of lists of python values (None for NULL)."""
    out = []
    for line in sql.splitlines():
        if not line.startswith('  ('):
            continue
        vals, i, s = [], 3, line
        while i < len(s):
            c = s[i]
            if c == "'":
                j, buf = i + 1, []
                while True:
                    if s[j] == "'" and s[j + 1:j + 2] == "'":
                        buf.append("'")
                        j += 2
                    elif s[j] == "'":
                        break
                    else:
                        buf.append(s[j])
                        j += 1
                vals.append(''.join(buf))
                i = j + 1
            elif s.startswith('NULL', i):
                vals.append(None)
                i += 4
            elif c in ', ' or s.startswith('::', i):
                i += 1 if c in ', ' else 2 + len(re.match(r'\w+', s[i + 2:]).group(0))
            elif c == ')':
                break
            else:
                m = re.match(r'[-0-9.eE+a-z:]+', s[i:])
                vals.append(m.group(0))
                i += len(m.group(0))
        out.append(vals)
    return out


# ---------------------------------------------------------------- run == fixture
def test_parity_gate_passes_on_every_cell():
    par = BUILT['parity']
    assert par['n_cached'] == 1044 and par['pass'] and not par['mismatches']
    assert BUILT['run']['parity_pass'] is True


def test_model_lines_equal_fixture_cells_for_every_line_and_period():
    cells = FX['cells']['9_PL_Model']
    want = {}
    for r in range(10, 63):
        for p, col in {**periods.QCOLS, **periods.FYCOLS}.items():
            v = (cells.get('%s%d' % (col, r)) or {}).get('v')
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                want[('r%d' % r, periods.repo_period_key(p))] = v
    got = {(l['line'], l['period_key']): l for l in BUILT['model_lines']}
    assert set(got) == set(want) and len(got) == 1044
    for k, v in want.items():
        r = int(k[0][1:])
        assert P._within(P.PL_KIND[r], got[k]['value'], v), (k, got[k]['value'], v)
    keys = [(l['freq'], l['period_key'], l['line'], l['method_key']) for l in BUILT['model_lines']]
    assert len(keys) == len(set(keys))          # the table's primary key (without run_id)


def test_model_line_fields():
    for l in BUILT['model_lines']:
        assert l['freq'] in ('q', 'fy') and l['tag'] in ('actual', 'estimate')    # 'scenario' is never published
        assert l['label'] and l['row_ref'].startswith('9_PL_Model!') and isinstance(l['sort_order'], int)
        assert (l['freq'] == 'q') == l['period_key'].startswith('Q')
    aic = [l for l in BUILT['model_lines'] if l['line'] == 'r23']
    assert aic and all(l['method_key'] == 'm1' for l in aic)
    assert all(l['method_key'] == '' for l in BUILT['model_lines'] if l['line'] == 'r30')
    tags = {l['period_key']: l['tag'] for l in BUILT['model_lines'] if l['line'] == 'r47'}
    assert tags['Q2 FY 2027'] == 'actual' and tags['Q3 FY 2027'] == 'estimate'
    assert tags['FY 2026'] == 'actual' and tags['FY 2027'] == 'estimate'


def test_period_key_mapping():
    assert periods.repo_period_key('Q3FY27') == 'Q3 FY 2027'
    assert periods.repo_period_key('Q1FY25') == 'Q1 FY 2025'
    assert periods.repo_period_key('Q4FY30') == 'Q4 FY 2030'
    assert periods.repo_period_key('FY27') == 'FY 2027'
    assert periods.repo_period_key('FY30') == 'FY 2030'
    assert len({periods.repo_period_key(p) for p in periods.QUARTERS + periods.FYS}) == 30
    util = _load('cdsl_sql_util')
    assert util.repo_key('Q3FY25') == 'Q3 FY 2025' and util.repo_key('FY24') == 'FY 2024'
    assert util.repo_key('Q3 FY 2025') == 'Q3 FY 2025' and util.repo_key('2026-09-30') == '2026-09-30'


# ---------------------------------------------------------------- evidence, valuation, run
def test_every_evidence_payload_has_source_refs():
    ev = BUILT['evidence']
    assert {(e['panel'], e['chart_key']) for e in ev} >= {
        ('aic', 'm1_backtest'), ('aic', 'm1_trended_k'), ('aic', 'm1_regression'), ('aic', 'm1_correlations'),
        ('aic', 'm1_k_by_year'), ('aic', 'm2_backtest'), ('aic', 'm2_k_by_year'), ('ipo', 'ipo_calibration'),
        ('online', 'online_calibration'), ('txn', 'txn_calibration')}
    assert len({(e['panel'], e['chart_key']) for e in ev}) == len(ev)
    for e in ev:
        refs = e['payload']['source_refs']
        assert refs and all(isinstance(r, str) and r.strip() for r in refs), e['chart_key']
        json.dumps(e['payload'], allow_nan=False)          # serialisable, no NaN
    reg = next(e['payload'] for e in ev if e['chart_key'] == 'm1_regression')
    assert reg['n'] == len(reg['points']) == 19 and 0.64 < reg['r2'] < 0.65
    corr = next(e['payload'] for e in ev if e['chart_key'] == 'm1_correlations')
    assert [c['cell'] for c in corr['rows']] == ['8_Mkt_Summary!B%d' % r for r in (5, 6, 7, 8)]
    m2 = next(e['payload'] for e in ev if e['chart_key'] == 'm2_backtest')
    assert set(m2['bases']) == {'monthly', 'quarter_end'}


def test_valuation_empty_and_run_record():
    assert BUILT['valuation'] == []
    run = BUILT['run']
    assert run['broker'] == 'CDSL' and run['as_of'] == '2026-12-04' and run['switches_on']['aic_source'] == 'm1'
    assert run['notes'] == 'CDSL model (parity, workbook 4 Dec 2026)' and run['engine_version']
    assert 'valuation.json' in run['valuation_note'] and 'one sb_cdsl_valuation row per as-of date' in run['valuation_note']


def test_json_cli_writes_four_files(tmp_path):
    out = tmp_path / 'run'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'run_cdsl_model.py'), '--json', str(out),
                        '--prices', str(tmp_path / 'none.csv')],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    for name in ('model_lines', 'evidence', 'valuation', 'run'):
        assert (out / (name + '.json')).exists()
    assert json.loads((out / 'valuation.json').read_text()) == []
    assert len(json.loads((out / 'model_lines.json').read_text())) == 1379   # published v2 run: 1044 + v2 component lines


def test_json_cli_writes_valuation_when_prices_exist(tmp_path):
    out = tmp_path / 'run'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'run_cdsl_model.py'), '--json', str(out)],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    v = json.loads((out / 'valuation.json').read_text())
    assert set(v) >= {'daily', 'quarters', 'ex_dates', 'bands', 'forward', 'implied_price_fy28', 'notes'}
    assert [e['ex_date'] for e in v['ex_dates']] == ['2024-08-23']


def test_publish_refuses_when_parity_fails_and_writes_nothing():
    class Writer:
        def __init__(self):
            self.calls = []

        def insert(self, t, rows, **k):
            self.calls.append(t)
            return len(rows)

        def update(self, *a, **k):
            self.calls.append('update')

    bad = dict(BUILT, run=dict(BUILT['run'], parity_pass=False, parity_mismatches=3))
    w = Writer()
    with pytest.raises(RuntimeError, match='parity failed'):
        P.publish(bad, w, 'rid')
    assert w.calls == []
    w = Writer()
    counts = P.publish(BUILT, w, 'rid')
    assert w.calls == ['sb_runs', 'sb_cdsl_model_lines', 'sb_cdsl_evidence', 'update']
    assert counts == {'sb_cdsl_model_lines': 1044, 'sb_cdsl_evidence': 31}  # 11 panels + 17 evidence panels (16 spec-listed + pl_history) + costs_v2 + inputs_doc + run_doc


def test_published_run_has_the_four_switches_and_goes_to_sb_runs_as_parity_mode():
    pub = P.build_run(named_switches=P.PUBLISHED_SWITCHES)
    assert P.PUBLISHED_SWITCHES == ('costs_v2', 'ipo_runrate', 'share_decay', 'residual_growth')
    assert pub['run']['switches_named'] == ['costs_v2', 'ipo_runrate', 'share_decay', 'residual_growth']
    assert pub['run']['parity_pass'] and pub['run']['parity_cells'] == 438   # actual periods only
    rows = {}

    class Writer:
        def insert(self, t, r, **k):
            rows[t] = r
            return len(r)

        def update(self, *a, **k):
            pass

    P.publish(pub, Writer(), 'rid')
    rec = rows['sb_runs'][0]
    assert rec['mode'] == 'parity' and 'costs_v2' in rec['notes'] and 'residual_growth' in rec['notes'] and rec['code_version'].endswith('costs_v2 ipo_runrate share_decay residual_growth')
    assert len(rows['sb_cdsl_model_lines']) == 1379


def test_db_publish_needs_env_key(monkeypatch):
    monkeypatch.delenv('SUPABASE_SERVICE_KEY', raising=False)
    from src.live.db import MissingCredentials, SupabaseWriter
    with pytest.raises(MissingCredentials):
        SupabaseWriter()


# ---------------------------------------------------------------- SQL generators
FACTS = _load('build_cdsl_facts_sql')
SERIES = _load('build_cdsl_series_sql')
ASSUME = _load('build_cdsl_assumptions_sql')
SECRET = re.compile(r'service_key|supabase_service|apikey|secret|bearer|eyJ[A-Za-z0-9_-]{10,}|sb_secret', re.I)


def test_facts_sql_rows_and_sources():
    sql, n, pairs = FACTS.build()
    rows, _, skipped, unapproved, _ = FACTS.collect()
    assert n == len(rows) == 786 and pairs == 52 and not unapproved
    assert len(skipped) == 4 and all(('rule' in x) or ('text value' in x) for x in skipped)   # 3 cost rules + the bonus ratio text
    assert {r['period_type'] for r in rows} <= {'Q', 'FY', 'asof'}
    tuples = _tuples(sql)
    assert len(tuples) == n
    for t in tuples:
        assert t[0] == 'CDSL' and t[9] and t[9].strip(), t[:5]            # source_ref
        assert t[10] == 'claude' and t[11] == 'reviewed'
    assert all(r['value'] is not None for r in rows)
    assert sql.count('begin;') == 1 and sql.count('commit;') == 1
    assert "column_name = 'supersedes'" in sql and 'raise notice' in sql and 'raise exception' in sql
    assert sql.count('update sb_disclosure_facts n set supersedes') == 52
    assert not SECRET.search(sql)


def test_facts_sql_restated_pairs_keep_both_rows():
    rows, pairs, *_ = FACTS.collect()
    assert len(pairs) == 52
    for old, new in pairs:
        assert (old['metric'], old['period_key']) == (new['metric'], new['period_key'])
        assert old['source_ref'] != new['source_ref'] and old in rows and new in rows


def test_series_sql():
    sql, n, counts = SERIES.build()
    assert n == 353 and counts['holders_qe_cr'] == 19 and counts['ipo_annual_count'] == 4
    t = _tuples(sql)
    assert len(t) == n and all(r[5] and r[5].strip() for r in t)             # source_ref
    assert sql.count('begin;') == 1 and sql.count('commit;') == 1 and 'on conflict (series_key, period_date)' in sql
    assert not SECRET.search(sql)
    h = [r for r in t if r[0] == 'holders_qe_cr']
    assert re.fullmatch(r'CDSL_AIC_Method2_Workings\.xlsx 4_Market_Folios!G\d+ \(shareholder_db_master\.xlsx, cleaned\)', h[0][5])
    assert {r[0] for r in t} == {'cdsl_bo_lakh', 'nsdl_accounts_lakh', 'nifty500_close', 'holders_qe_cr', 'ipo_mainboard_count',
                                 'ipo_mainboard_raised_cr', 'ipo_sme_count', 'ipo_sme_raised_cr', 'ipo_annual_count'}


def test_assumptions_sql_covers_every_lever():
    from src.engine import cdsl_model as CM
    sql, n = ASSUME.build()
    lev = CM.default_levers(CM.load_workbook_inputs(P.FIXTURE))
    assert set(lev) <= set(ASSUME.META)
    keys = {r[0] for r in _tuples(sql)}
    assert len(keys) == n == 82 and {'a', 'b', 'share', 'k', 'tax_rate', 'nifty_view.Q3FY27', 'ipo_seasonality.Q4',
                                     'employee_growth.FY28'} <= keys
    assert all(r[3] and r[4] and r[5] == ('AB' if r[0].startswith(('ipo_q3fy27', 'ipo_runrate', 'share_step', 'residual_growth')) else 'workbook')
               for r in _tuples(sql))
    assert not SECRET.search(sql)


def test_generated_files_match_the_generators():
    for mod, name in ((FACTS, 'facts_load.sql'), (SERIES, 'series_load.sql'), (ASSUME, 'assumptions_load.sql')):
        path = os.path.join(ROOT, 'out', 'cdsl', name)
        assert os.path.exists(path), 'run seed/%s.py' % mod.__name__
        assert open(path).read() == mod.build()[0], name + ' is stale'


# ---------------------------------------------------------------- migration
def test_migration_parses_and_creates_exactly_five_tables():
    sql = open(MIGRATION).read()
    body = '\n'.join(l for l in sql.splitlines() if not l.strip().startswith('--'))
    assert len(re.findall(r'^begin;', body, re.M)) == 1 and len(re.findall(r'^commit;', body, re.M)) == 1
    assert body.index('begin;') < body.index('commit;')
    assert body.count('(') == body.count(')')
    tables = re.findall(r'create table (public\.\w+)', body)
    assert tables == ['public.sb_cdsl_series', 'public.sb_cdsl_assumptions', 'public.sb_cdsl_model_lines',
                      'public.sb_cdsl_evidence', 'public.sb_cdsl_valuation']
    for t in tables:
        assert re.search(r'alter table %s\s+enable row level security' % re.escape(t), body)
        assert re.search(r'create policy public_read on %s\s+for select to anon, authenticated using \(true\)' % re.escape(t), body)
    assert 'insert into public.sb_brokers' in body and 'on conflict (broker_id) do nothing' in body
    assert 'NOT YET APPLIED' in sql and not SECRET.search(body)
    assert "check (tag in ('actual', 'estimate', 'scenario'))" in body
    assert "check (set_by in ('AB', 'Tusk default', 'workbook'))" in body


# ---------------------------------------------------------------- inputs.json for the browser (dashboard/js/35-cdsl-model.js)
def test_inputs_json_round_trips_into_run_model(tmp_path):
    from src.engine import cdsl_model as CM
    P.write_json(BUILT, str(tmp_path))
    doc = json.loads((tmp_path / 'inputs.json').read_text())
    assert set(doc) == {'inputs', 'levers', 'switches', 'costs_v2'}  # costs_v2 evidence rides along for the UI toggle
    inputs = CM.inputs_from_json(doc['inputs'])
    base = CM.run_model(inputs)
    want = CM.run_model(CM.load_workbook_inputs(P.FIXTURE))
    assert base['rows'] == want['rows']
    # the default levers shipped with it are the workbook's, and feeding them back as overrides changes nothing
    assert P.stable(json.loads(json.dumps(CM.default_levers(inputs)))) == doc['levers']   # shipped at 12 significant digits
    assert CM.run_model(inputs, CM.default_levers(inputs))['rows'] == want['rows']


def test_valuation_carries_ttm_sales_and_mcap_to_sales():
    with open(os.path.join(ROOT, 'out', 'cdsl', 'run_2026-12-04', 'valuation.json')) as fh:
        v = json.load(fh)
    assert all(q.get('sales_cr') and q.get('sales_source') for q in v['quarters'])
    by_q = {q['quarter']: q['sales_cr'] for q in v['quarters']}
    for r in v['daily']:
        ts = sum(by_q[q] for q in r['ttm_quarters'])
        assert abs(r['ttm_sales_cr'] - ts) < 1e-9 and abs(r['mcap_sales'] - r['close'] * r['shares_cr'] / ts) < 1e-9


def test_m1_history_is_8a_columns_l_and_s_from_dec_2016():
    # the 10-year holder growth vs lagged Nifty 500 chart (AB, 8 Dec 2026): engine series = the workbook's 8a L and S
    from src.live.cdsl_model_publish import _m1_history, run_from_fixture
    inputs, _, fx = run_from_fixture()
    h = _m1_history(inputs)
    cell = lambda col, r: fx['cells']['8a_Mkt_Data']['%s%d' % (col, r)]['v']
    assert len(h) == 40 and h[0]['date'] == '2016-12-31' and h[-1]['date'] == '2026-09-30'
    for i, r in enumerate(range(11, 51)):
        assert abs(h[i]['holder_growth_qoq'] - cell('L', r)) < 1e-12 and abs(h[i]['nifty500_12m_to_prior_qe'] - cell('S', r)) < 1e-12
    assert [p['date'] for p in h if p['in_regression']] == [p['date'] for p in BUILT_REG_POINTS()]


def BUILT_REG_POINTS():
    from src.live.cdsl_model_publish import _m1_regression, run_from_fixture
    return _m1_regression(run_from_fixture()[0])
