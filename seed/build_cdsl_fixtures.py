"""Build the CDSL model fixture: one JSON dump of the AIC workbook (formulas + cached values), the 9_PL_Model
and 9a_PL_Drivers structured views, both back-test CSVs and the spec section 3 anchors.

Units: Rs crore unless a row says otherwise (BO accounts in lakh, holders/folios in crore, EPS in Rs).
The workbook is READ ONLY: loaded twice with openpyxl (formulas, then cached values) and never saved.

  python3 seed/build_cdsl_fixtures.py [--workbook PATH] [--out PATH]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter, column_index_from_string

DEFAULT_WB = ('/Users/abhishekbiyani/Documents/01 Work/Research/Capital Markets & Wealth/CDSL/02 AIC Tracker/'
              'CDSL_AIC_Method2_Workings.xlsx')
BT_DIR = Path(DEFAULT_WB).parent / 'Backtests'
DEFAULT_OUT = Path(__file__).resolve().parent.parent / 'tests/fixtures/cdsl_model_wb_20261204.json'
MAX_BYTES = 15 * 1024 * 1024

# spec section 3 anchors: (name, row label in 9_PL_Model, [(period, spec value)], decimals)
ANCHORS = [
    ('AIC', 'Annual issuer charges (AIC)', [('FY27', 515.0), ('FY28', 547.6), ('FY29', 605.0), ('FY30', 713.5)], 1),
    ('Transaction charges', 'Transaction charges', [('FY27', 273.7), ('FY28', 310.4), ('FY29', 352.0), ('FY30', 399.2)], 1),
    ('IPO / CA', 'IPO / corporate action income', [('FY27', 274.9), ('FY28', 361.1), ('FY29', 492.4), ('FY30', 677.9)], 1),
    ('Online data', 'Online data charges', [('FY27', 209.3), ('FY28', 246.2), ('FY29', 284.9), ('FY30', 330.2)], 1),
    ('Other income incl. investment', 'Other income (incl. investment income)',
     [('FY27', 239.8), ('FY28', 238.6), ('FY29', 260.5), ('FY30', 288.5)], 1),
    ('IT cost', 'IT cost', [('FY28', 292.9), ('FY29', 371.9), ('FY30', 453.7)], 1),
    ('PBT', 'Profit before tax', [('FY27', 756.2), ('FY28', 816.2), ('FY29', 966.9), ('FY30', 1238.3)], 1),
    ('PAT', 'Net profit (PAT)', [('FY30', 928.7)], 1),
    ('EPS', 'EPS', [('FY30', 44.44)], 2),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def jv(x):
    """JSON-safe cell value; dates become ISO strings."""
    if isinstance(x, (dt.datetime, dt.date, dt.time)):
        return x.isoformat()
    if isinstance(x, (int, float, str, bool)) or x is None:
        return x
    return str(x)


def fstr(x):
    """Formula text or None (ArrayFormula objects are reduced to their text)."""
    if isinstance(x, str) and x.startswith('='):
        return x
    if x is not None and not isinstance(x, (int, float, str, bool, dt.datetime, dt.date, dt.time)):
        return getattr(x, 'text', str(x))
    return None


def load_cells(wf, wv):
    cells = {}
    for sf in wf.worksheets:
        sv = wv[sf.title]
        d = {}
        for row in sf.iter_rows():
            for c in row:
                if c.value is None:
                    continue
                f = fstr(c.value)
                d[c.coordinate] = {'f': f, 'v': jv(sv[c.coordinate].value if f else c.value)}
        cells[sf.title] = d
    return cells


def build_pl(cells):
    pl = cells['9_PL_Model']
    g = lambda ref: (pl.get(ref) or {}).get('v')
    periods = {}
    for ci in range(column_index_from_string('D'), column_index_from_string('AH') + 1):
        col = get_column_letter(ci)
        lab = g(f'{col}5')
        if not isinstance(lab, str):
            continue
        kind = 'q' if lab.startswith('Q') else 'fy'
        flag = g(f'{col}6')
        if flag is None:   # FY columns have no row-6 flag: the header suffix E marks an estimate
            flag = 'Estimate' if lab.endswith('E') else 'Actual'
        name = lab[:-1] if lab.endswith('E') else lab
        periods[col] = {'label': name, 'header': lab, 'kind': kind, 'flag': flag,
                        'fy': g(f'{col}7') if kind == 'q' else name, 'source': g(f'{col}8')}
    lines = []
    for r in range(9, 74):
        lab = g(f'A{r}')
        if not isinstance(lab, str):
            continue
        vals, fms = {}, {}
        for col, p in periods.items():
            cell = pl.get(f'{col}{r}')
            if cell is None:
                continue
            vals[p['label']] = cell['v']
            if cell['f']:
                fms[p['label']] = cell['f']
        lines.append({'row': r, 'label': lab, 'unit': g(f'B{r}'), 'method': g(f'C{r}'),
                      'values': vals, 'formulas': fms})
    return {'periods': periods, 'lines': lines}


def build_levers(cells):
    d = cells['9a_PL_Drivers']
    out = []
    for r in range(1, 56):
        b = d.get(f'B{r}')
        if b is None:
            continue
        note = ' | '.join(str(d[f'{c}{r}']['v']) for c in 'CD' if f'{c}{r}' in d and isinstance(d[f'{c}{r}']['v'], str))
        out.append({'cell': f'B{r}', 'label': (d.get(f'A{r}') or {}).get('v'), 'value': b['v'], 'formula': b['f'],
                    'note': note or None,
                    'row_cells': {c: d[f'{c}{r}'] for c in 'ABCDEFG' if f'{c}{r}' in d}})
    return out


def load_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    clean = [{k: (None if (v is None or v.strip() in ('', '-')) else v) for k, v in r.items()} for r in rows]
    return {'file': Path(path).name, 'sha256': sha256(path), 'columns': list(rows[0].keys()), 'rows': clean}


def build_anchors(pl):
    by_label = {}
    for ln in pl['lines']:
        by_label.setdefault(ln['label'], ln)
    colof = {p['label']: c for c, p in pl['periods'].items()}
    out = []
    for name, label, items, dp in ANCHORS:
        ln = by_label[label]            # KeyError = label drift: fail loudly, never guess
        for per, spec in items:
            out.append({'name': f'{name} {per}', 'spec_value': spec, 'decimals': dp,
                        'cell': f"9_PL_Model!{colof[per]}{ln['row']}", 'workbook_value': ln['values'][per]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workbook', default=DEFAULT_WB)
    ap.add_argument('--out', default=str(DEFAULT_OUT))
    a = ap.parse_args()
    wbp = Path(a.workbook)
    st = wbp.stat()
    wf = openpyxl.load_workbook(wbp)                    # formulas
    wv = openpyxl.load_workbook(wbp, data_only=True)    # cached values
    cells = load_cells(wf, wv)
    pl = build_pl(cells)
    bt = BT_DIR
    fix = {
        'meta': {'workbook': str(wbp), 'size_bytes': st.st_size, 'sha256': sha256(wbp),
                 'mtime': dt.datetime.fromtimestamp(st.st_mtime).isoformat(),
                 'built_at': dt.datetime.now().isoformat(timespec='seconds'),
                 'openpyxl': openpyxl.__version__, 'sheets': wf.sheetnames,
                 'note': 'read twice; never saved'},
        'cells': cells,
        'pl': pl,
        'levers': build_levers(cells),
        'backtests': {'AIC_method1_backtest': load_csv(bt / 'AIC_method1_backtest.csv'),
                      'AIC_method2_backtest': load_csv(bt / 'AIC_method2_backtest.csv')},
        'anchors': build_anchors(pl),
    }
    text = json.dumps(fix, separators=(',', ':'), ensure_ascii=False)
    if len(text.encode()) > MAX_BYTES:
        per = {s: len(json.dumps(c)) for s, c in cells.items()}
        print('JSON would exceed 15 MB; not written. Bytes per sheet:', json.dumps(per, indent=1), file=sys.stderr)
        sys.exit(2)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding='utf-8')
    n = sum(len(c) for c in cells.values())
    print(f'wrote {out} ({len(text.encode())/1e6:.2f} MB): {n} cells in {len(cells)} sheets, '
          f"{len(pl['lines'])} pl lines, {len(fix['levers'])} levers, {len(fix['anchors'])} anchors")


if __name__ == '__main__':
    main()
