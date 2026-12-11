"""costs_v2 (the driver-model switch, default OFF): parity with the switch off, and the arithmetic of the switch on.

Rows 36-39 are the deck's four cost rows; v2 components must add up to them, IPF must satisfy its closed form,
employee growth must come from the two last reported quarters, and the treasury must roll with PAT + depreciation - capex.
"""
import hashlib
import json
import os
import subprocess
import sys

import pytest

from src.engine import cdsl_model as CM
from src.engine.cdsl_model import costs_v2 as C2
from src.engine.cdsl_model.periods import QUARTERS, N_ACTUAL, quarters_of_fy
from src.live import cdsl_model_publish as P

ROOT = os.path.join(os.path.dirname(__file__), '..')
EST = QUARTERS[N_ACTUAL:]
INPUTS = CM.load_workbook_inputs(P.FIXTURE)
EV = C2.load_evidence()
WB = CM.run_model(INPUTS)
M = CM.run_model(INPUTS, None, {'costs_mode': 'v2'}, EV)
R, V2 = M['rows'], M['v2']
COMP = V2['components']
V = V2['levers']
TRE = M['aux']['treasury']


# ---------------------------------------------------------------- switch OFF = parity unchanged
def test_off_is_default_and_model_lines_are_byte_identical(tmp_path):
    assert CM.run_model(INPUTS)['switches']['costs_mode'] == 'workbook'
    built = P.build_run()
    assert 'v2' not in CM.run_model(INPUTS) and built['run']['parity_pass'] and 'switches_named' not in built['run']
    P.write_json(built, str(tmp_path))
    want = open(os.path.join(ROOT, 'out', 'cdsl', 'run_2026-12-04_parity', 'model_lines.json'), 'rb').read()
    got = (tmp_path / 'model_lines.json').read_bytes()
    assert hashlib.sha256(got).hexdigest() == hashlib.sha256(want).hexdigest()
    assert not any(r['line'].startswith('v2_') for r in built['model_lines'])


def test_v2_changes_estimates_only():
    for r in (36, 37, 38, 39, 40, 45, 47):
        for q in QUARTERS[:N_ACTUAL]:
            assert R[r][q] == WB['rows'][r][q]
    for fy in ('FY25', 'FY26'):
        assert R[47][fy] == WB['rows'][47][fy]
    # operating revenue lines are untouched (investment income, hence rows 27 and 30, moves with the treasury)
    for r in (23, 24, 25, 26, 29, 31):
        assert R[r] == WB['rows'][r]
    assert R[47]['FY28'] != WB['rows'][47]['FY28']


def test_v2_lever_keys():
    with pytest.raises(KeyError):
        CM.run_model(INPUTS, {'v2_not_a_lever': 1}, {'costs_mode': 'v2'}, EV)
    with pytest.raises(KeyError):
        CM.run_model(INPUTS, {'v2_ipf_ratio': 0.04})           # switch off
    hi = CM.run_model(INPUTS, {'v2_capex_cr_year': 200.0}, {'costs_mode': 'v2'}, EV)
    assert hi['v2']['levers']['capex_cr_year'] == 200.0 and hi['rows'][28]['FY30'] < R[28]['FY30']


# ---------------------------------------------------------------- D1
def test_d1_g_is_the_two_last_reported_quarters():
    want = (R[36]['Q1FY27'] + R[36]['Q2FY27']) / (R[36]['Q1FY26'] + R[36]['Q2FY26']) - 1
    assert V['g_employee'] == pytest.approx(want, abs=1e-12) and want == pytest.approx(93 / 80 - 1)
    assert V['g_employee_basis']['last_two_quarters'] == ['Q1FY27', 'Q2FY27']
    for q in EST:                                   # same quarter last year x (1 + g), constant, no taper
        base = QUARTERS[QUARTERS.index(q) - 4]
        assert R[36][q] == pytest.approx(R[36][base] * (1 + V['g_employee']), abs=1e-9)
    # recomputed from whatever the last two reported quarters are
    rows36 = {q: 10.0 for q in QUARTERS}
    rows36['Q3FY27'], rows36['Q4FY27'] = 22.0, 22.0
    rows36['Q3FY26'] = rows36['Q4FY26'] = 10.0
    g, last2, _ = C2.employee_growth(rows36, n_actual=N_ACTUAL + 2)
    assert last2 == ['Q3FY27', 'Q4FY27'] and g == pytest.approx(1.2)


# ---------------------------------------------------------------- D3
def test_ipf_closed_form_satisfies_its_equation():
    r = V['ipf_ratio']
    for q in EST:
        c = COMP[q]
        pbt_after = R[45][q]
        assert c['ipf'] == pytest.approx(r * (pbt_after - R[28][q]), abs=1e-9)
    assert C2.ipf_closed_form(100.0, 20.0, 0.05) == pytest.approx(0.05 * (100.0 - C2.ipf_closed_form(100.0, 20.0, 0.05) - 20.0))


def test_ipf_ratio_table_is_the_evidence():
    t = {x['fy']: x for x in C2.ipf_table(EV)}
    assert t['FY26']['ratio'] == pytest.approx(23.7528 / (613.089 - 93.5766))
    assert [round(100 * t[f]['ratio'], 1) for f in C2.HIST_FYS] == [4.1, 3.8, 4.1, 4.0, 4.5, 4.6]
    assert t['FY24']['standalone_ratio'] == pytest.approx(0.05, abs=1e-6)


# ---------------------------------------------------------------- mapping: components = the four deck rows
def test_components_sum_to_the_four_rows():
    for q in EST:
        c = COMP[q]
        assert R[36][q] == pytest.approx(c['employee'])
        assert R[37][q] == pytest.approx(c['it'])
        assert R[38][q] == pytest.approx(c['sebi_fee'] + c['ipf'] + c['dp_incentive'])
        other = sum(c[k] for k in ('fixed', 'kyc', 'evoting_cost', 'ecas_cost', 'sms', 'esign', 'csr', 'depreciation',
                                   'impairment', 'residual')) - c['associate']
        assert R[39][q] == pytest.approx(other)
        assert R[40][q] == pytest.approx(sum(c[k] for k in C2.COMPONENTS if k != 'associate') - c['associate'])
        assert R[45][q] == pytest.approx(R[30][q] - R[40][q])
    lines = V2['lines']
    for fy in ('FY28', 'FY29', 'FY30'):
        assert sum(lines['v2_' + k]['values'][fy] for k in C2.COMPONENTS if k != 'associate') \
            - lines['v2_associate']['values'][fy] == pytest.approx(R[40][fy])


def test_ratio_defaults_apply_to_the_quarters_lines():
    cas = M['aux']['cas']
    for q in EST:
        c = COMP[q]
        assert c['sebi_fee'] == pytest.approx(0.02 * R[23][q]) and c['dp_incentive'] == pytest.approx(0.052 * R[23][q])
        assert c['kyc'] == pytest.approx(0.175 * R[26][q])
        assert c['evoting_cost'] == pytest.approx(0.22 * cas[27][q]) and c['ecas_cost'] == pytest.approx(0.16 * cas[26][q])
        assert c['impairment'] == pytest.approx(0.015 * R[31][q]) and c['esign'] == pytest.approx(3.625)
        i = QUARTERS.index(q)
        assert c['sms'] == pytest.approx(0.68 * (R[62][QUARTERS[i - 1]] + R[62][q]) / 2 / 100 / 4)
        assert c['it'] == pytest.approx(WB['rows'][37][q])            # IT as workbook mode


def test_fixed_base_and_csr():
    fc = C2.annual_components(EV, 'FY26')
    assert fc['fixed'] == pytest.approx(79.2, abs=0.05)           # AR other expenses less every named line
    assert V2['state']['fixed_fy']['FY27'] == pytest.approx(fc['fixed'] * (1 + 0.108333333), rel=1e-6)
    assert sum(V['fixed_phasing_by_quarter_no'].values()) == pytest.approx(1.0)
    pbt = {f: EV['series']['pbt_pre_assoc'][f] for f in ('FY24', 'FY25', 'FY26')}
    assert V2['state']['csr_fy']['FY27'] == pytest.approx(0.02 * sum(pbt.values()) / 3)
    # FY28 uses the model's own FY27 PBT
    pbt27 = sum(R[45][q] for q in quarters_of_fy('FY27'))
    assert V2['state']['csr_fy']['FY28'] == pytest.approx(0.02 * (pbt['FY25'] + pbt['FY26'] + pbt27) / 3)


def test_depreciation_rule_and_fit():
    fit = C2.dep_fit(EV)
    assert 0.19 < fit['delta'] < 0.26 and all(abs(r['diff']) < 3.0 for r in fit['rows'])
    d27 = V['dep_fy26'] + V['dep_delta'] * ((V['capex_fy26'] - V['dep_fy26']) + (V['capex_cr_year'] - V['capex_fy26']) / 2)
    assert V2['state']['dep_fy']['FY27'] == pytest.approx(d27)
    for q in quarters_of_fy('FY28'):
        assert COMP[q]['depreciation'] == pytest.approx(V2['state']['dep_fy']['FY28'] / 4)


# ---------------------------------------------------------------- treasury identity
def test_treasury_roll_forward_identity():
    prev_end = None
    for q in EST:
        start, pat, div, capex, end = TRE[31][q], TRE[33][q], TRE[34][q], TRE[35][q], TRE[36][q]
        assert capex == pytest.approx(V['capex_cr_year'] / 4)
        assert end == pytest.approx(start + pat + COMP[q]['depreciation'] - capex - div)
        assert pat == pytest.approx(R[47][q])
        assert R[28][q] == pytest.approx(start * M['levers']['treasury_yield'] / 4)
        if prev_end is not None:
            assert start == pytest.approx(prev_end)
        prev_end = end
    assert TRE[31]['Q3FY27'] == pytest.approx(M['levers']['treasury_start'])
    # workbook mode keeps its own net capex
    assert WB['aux']['treasury'][35]['Q3FY27'] == pytest.approx(54.79 / 4)


# ---------------------------------------------------------------- backcast, run record, vectors
def test_backcast_uses_actual_lines_and_reports_the_four_rows():
    for fy in ('FY25', 'FY26'):
        b = C2.backcast(INPUTS, EV, V, WB['rows'], fy)
        assert set(b['v2']) == {36, 37, 38, 39} and set(b['deck_reported']) == {36, 37, 38, 39}
        assert b['deck_reported'][36] == WB['rows'][36][fy]
        assert abs(sum(b['v2'].values()) - sum(b['deck_reported'].values())) < 40
        assert b['components']['sebi_fee'] == pytest.approx(0.02 * WB['rows'][23][fy])
    # the AR split reproduces the deck lines: DP incentive is in SEBI / IPF from FY23
    for fy, want in (('FY23', 26.27), ('FY24', 37.56), ('FY25', 49.61), ('FY26', 56.54)):
        assert C2.deck_rows_from_components(C2.annual_components(EV, fy))[38] == pytest.approx(want, abs=0.01)


def test_cli_published_run_is_v2(tmp_path):
    out = tmp_path / 'run'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'run_cdsl_model.py'), '--json', str(out),
                        '--prices', str(tmp_path / 'none.csv')], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    run = json.loads((out / 'run.json').read_text())
    assert run['switches_named'] == ['costs_v2', 'ipo_runrate', 'share_decay', 'residual_growth'] and run['switches_on']['residual_mode'] == 'grow' and run['switches_on']['costs_mode'] == 'v2' and run['switches_on']['ipo_mode'] == 'runrate' and run['switches_on']['share_mode'] == 'decay' and run['parity_pass']
    lines = json.loads((out / 'model_lines.json').read_text())
    assert {l['line'] for l in lines if l['line'].startswith('v2_')} >= {'v2_employee', 'v2_depreciation', 'v2_capex'}
    assert all(l['sort_order'] >= 1000 for l in lines if l['line'].startswith('v2_'))
    assert 'costs_v2' in json.loads((out / 'inputs.json').read_text())
    assert any(e['chart_key'] == 'costs_v2' and e['payload']['source_refs'] for e in json.loads((out / 'evidence.json').read_text()))


def test_published_switches_and_run_folders():
    assert P.PUBLISHED_SWITCHES == ('costs_v2', 'ipo_runrate', 'share_decay', 'residual_growth') and C2.DEFAULTS['kyc_pct_online'] == 0.175
    d = os.path.join(ROOT, 'out', 'cdsl')
    pub = json.load(open(os.path.join(d, 'run_2026-12-04', 'run.json')))
    par = json.load(open(os.path.join(d, 'run_2026-12-04_parity', 'run.json')))
    assert pub['switches_named'] == ['costs_v2', 'ipo_runrate', 'share_decay', 'residual_growth'] and pub['parity_pass'] and 'switches_named' not in par
    assert par['parity_cells'] == 1044 and par['parity_mismatches'] == 0
    assert not os.path.exists(os.path.join(d, 'run_2026-12-04_costs_v2'))
    for run in ('run_2026-12-04', 'run_2026-12-04_parity'):
        assert json.load(open(os.path.join(d, run, 'valuation.json')))['forward']


def test_cli_parity_flag_writes_the_workbook_run(tmp_path):
    out = tmp_path / 'par'
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'run_cdsl_model.py'), '--json', str(out), '--parity',
                        '--prices', str(tmp_path / 'none.csv')], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    run = json.loads((out / 'run.json').read_text())
    assert 'switches_named' not in run and run['parity_pass'] and run['parity_cells'] == 1044
    assert hashlib.sha256((out / 'model_lines.json').read_bytes()).hexdigest().startswith('f82d00b7')


def test_vectors_fixture_has_the_costs_v2_case():
    doc = json.load(open(os.path.join(ROOT, 'tests', 'fixtures', 'cdsl_model_vectors.json')))
    cv = doc['costs_v2']
    assert [c['name'] for c in cv['cases']] == ['costs_v2_base', 'costs_v2_overrides', 'costs_v2_ipo_runrate',
                                                 'costs_v2_ipo_runrate_overrides', 'costs_v2_share_decay',
                                                 'costs_v2_share_decay_overrides', 'costs_v2_published',
                                                 'costs_v2_residual_growth_overrides']
    assert cv['cases'][4]['switches']['share_mode'] == 'decay'
    assert cv['cases'][6]['switches']['residual_mode'] == 'grow' and cv['cases'][7]['switches']['aic_source'] == 'avg'
    assert cv['cases'][2]['switches']['ipo_mode'] == 'runrate'
    base = cv['cases'][0]
    assert base['rows']['47']['FY28'] == pytest.approx(R[47]['FY28'])
    assert base['v2_levers']['g_employee'] == pytest.approx(V['g_employee'])
    assert cv['cases'][1]['v2_levers']['ipf_ratio'] == 0.043
    assert doc['base']['rows']['47']['FY28'] == pytest.approx(WB['rows'][47]['FY28'])   # existing cases are the workbook's
