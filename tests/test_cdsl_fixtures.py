"""Sanity gate for tests/fixtures/cdsl_model_wb_20261204.json (built by seed/build_cdsl_fixtures.py from the
CDSL AIC workbook). Reads only the JSON: no openpyxl."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

FIX_PATH = Path(__file__).parent / 'fixtures/cdsl_model_wb_20261204.json'


@pytest.fixture(scope='module')
def fix():
    return json.load(open(FIX_PATH, encoding='utf-8'))


def test_round_trip(fix):
    assert json.loads(json.dumps(fix)) == fix
    assert fix['meta']['note'] == 'read twice; never saved'
    assert len(fix['meta']['sha256']) == 64


def test_every_sheet_present(fix):
    assert set(fix['meta']['sheets']) == set(fix['cells'])
    assert {'9_PL_Model', '9a_PL_Drivers', '10_IPO_CA', '13_Other_Income'} <= set(fix['cells'])


def test_anchor_count(fix):
    assert len(fix['anchors']) == 29


def test_anchors_match_spec(fix):
    for a in fix['anchors']:
        assert a['workbook_value'] is not None, a['name']
        assert round(a['workbook_value'], a['decimals']) == a['spec_value'], (a['name'], a['cell'], a['workbook_value'])


def test_anchor_cells_agree_with_cells_dump(fix):
    for a in fix['anchors']:
        sheet, ref = a['cell'].split('!')
        assert fix['cells'][sheet][ref]['v'] == a['workbook_value'], a['name']


def test_pl_periods(fix):
    per = fix['pl']['periods']
    labels = [p['label'] for p in per.values()]
    q = [f'Q{i}FY{y}' for y in range(25, 31) for i in range(1, 5)]
    fy = [f'FY{y}' for y in range(25, 31)]
    assert [p['label'] for p in per.values() if p['kind'] == 'q'] == q and len(q) == 24
    assert [p['label'] for p in per.values() if p['kind'] == 'fy'] == fy
    assert len(labels) == 30
    flags = {p['label']: p['flag'] for p in per.values()}
    assert all(flags[x] == 'Actual' for x in q[:10]) and all(flags[x] == 'Estimate' for x in q[10:])


def test_pl_formula_cells_have_cached_values(fix):
    n = 0
    for ln in fix['pl']['lines']:
        for p in ln['formulas']:
            n += 1
            assert ln['values'][p] is not None, (ln['row'], ln['label'], p)
    assert n > 800   # inventory: 880 formulas on 9_PL_Model


def test_pl_lines_cover_driver_and_check_rows(fix):
    rows = {ln['row'] for ln in fix['pl']['lines']}
    assert {10, 11, 13, 15, 17, 21, 23, 33, 42, 49, 50, 62} <= rows


def test_levers(fix):
    cells = {x['cell']: x for x in fix['levers']}
    assert cells['B31']['value'] == 20.9
    assert cells['B7']['formula'].startswith('=INTERCEPT(')
    assert round(cells['B41']['value'], 4) == 0.1625


def test_backtest_row_counts(fix):
    bt = fix['backtests']
    assert len(bt['AIC_method1_backtest']['rows']) == 122
    assert len(bt['AIC_method2_backtest']['rows']) == 242
    for b in bt.values():
        assert len(b['sha256']) == 64
        assert all(set(r) == set(b['columns']) for r in b['rows'])
