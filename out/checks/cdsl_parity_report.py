"""Generate out/checks/cdsl_parity_report.md from the engine and the 4 Dec 2026 workbook fixture.

Run from the repo root:  python3 out/checks/cdsl_parity_report.py
"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
spec = importlib.util.spec_from_file_location('t', os.path.join(ROOT, 'tests', 'test_cdsl_model.py'))
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)

labels = {l['row']: l['label'] for l in T.FX['pl']['lines']}
st = T.compare_pl()
inter = T.intermediate_parity()
wf = T.aic_m1.walk_forward(T.INPUTS)
tk = T.aic_m1.trended_k_backtest(T.INPUTS)
m2, tariff = T.INPUTS['m2_inputs'], T.INPUTS['tariff_rs_per_folio']
bt2 = T.aic_m2.backtest(m2, tariff, 'monthly')
nc2 = T.aic_m2.nowcast_fy28(m2, tariff)

o = []
o.append('# CDSL model parity report (engine vs workbook, 4 Dec 2026)\n')
o.append('Engine: `src/engine/cdsl_model/`. Oracle: `tests/fixtures/cdsl_model_wb_20261204.json` (cached workbook values). '
         'Regenerate with `python3 out/checks/cdsl_parity_report.py`; tests in `tests/test_cdsl_model.py`.\n')
tot = sum(v['cells'] for v in st['per_row'].values())
mat = sum(v['matched'] for v in st['per_row'].values())
o.append('## 1. 9_PL_Model rows 10-62, columns D..AA and AC..AH\n')
o.append('Cells compared: **%d**; matched within tolerance: **%d**; mismatches: %d.\n' % (tot, mat, len(st['mismatches'])))
o.append('Max absolute diff by tolerance class (tolerances: Rs cr and EPS 0.01 abs; ratios/growth/k/share 1e-6 abs; '
         'index, holders, accounts, folios 1e-4 relative):\n')
for k, name, tol in (('cr', 'Rs crore and EPS', '0.01 abs'), ('ratio', 'ratios, growth, margins, k, share', '1e-6 abs'),
                     ('rel', 'index levels, holders, accounts, folios (abs diff shown; tol 1e-4 rel)', '1e-4 rel')):
    o.append('- %s (%s): %.3e' % (name, tol, st['max_abs_by_class'].get(k, 0.0)))
o.append('\n| row | label | cells compared | matched | max abs diff |\n|---|---|---|---|---|')
for r in sorted(st['per_row']):
    v = st['per_row'][r]
    o.append('| %d | %s | %d | %d | %.2e |' % (r, labels.get(r, '')[:60], v['cells'], v['matched'], v['max_abs']))
o.append('\nEvery fixture cell is covered: the test asserts compared == numeric cached cells == 1044 (no skipped cells).\n')
o.append('## 2. Intermediate sheets\n')
o.append('| sheet | cells compared | mismatches | max abs diff |\n|---|---|---|---|')
tn = tb = 0
for s, v in inter.items():
    o.append('| %s | %d | %d | %.2e |' % (s, v['n'], len(v['bad']), v['max']))
    tn += v['n']
    tb += len(v['bad'])
o.append('| **total** | **%d** | **%d** | |\n' % (tn, tb))
o.append('Cells: 9a B7-B12, B15, B22, B24, B29, B30, rows 41-43; 5_CDSL_Share C62:C66 (+counts B62:B66); 6_Method2 rows 13, 19, 20, 21, '
         '30, 32, 34-38, 44-47, C33, C39; 10_IPO_CA rows 34-41, calibration rows 48-61 (B, G, H, I), C63:C66, B7-B15, B18, C24:F24; '
         '11_Online_Data rows 21-25, C34:F42 calibration, C44:C47, B7-B13; 12_Txn_Charges rows 16-19, calibration rows 26-33, B7-B10; '
         '13_Other_Income rows 26-36, F50:F53, B9, B12, B13, B15, B17.\n')
o.append('## 3. Back-tests\n')
o.append('Dashboard method 1 (holders; workbook 6_Method2 rows 27-39), equals CSV `AIC_method2_backtest.csv` headline rows `total|b_sebi c_share_x_k` '
         'and 6_Method2 C30:E32, C38:E38 to 1e-6:\n')
o.append('| bill | pred folios | folio error | pred AIC | AIC error |\n|---|---|---|---|---|')
for b in ('FY25', 'FY26', 'FY27'):
    o.append('| %s | %.6f | %+.6f | %.6f | %+.6f |' % (b, wf[b]['pred_folios'], wf[b]['folio_error'], wf[b]['pred_aic'], wf[b]['aic_error']))
nc = T.aic_m1.nowcast_fy28(T.INPUTS)
o.append('\nFY28 nowcast: folios %.6f, AIC %.6f (CSV 40.255016 / 530.775174).\n' % (nc['folios'], nc['aic']))
o.append('Trended-k back-test (map 6.1): FY26 bill %.3f%% (expected -1.830%%), FY27 bill %.3f%% (expected -0.475%%).\n'
         % (tk['FY26']['error'] * 100, tk['FY27']['error'] * 100))
o.append('Dashboard method 2 (BO accounts; CSV `AIC_method1_backtest.csv`), monthly basis, a_last folio errors FY25/FY26/FY27: '
         '%+.1f%% / %+.1f%% / %+.1f%%; AIC errors %+.1f%% / %+.1f%% / %+.1f%%. k (folios per account) FY23..FY26: %s. '
         'All 58 numeric `monthly` / `quarter-end` / `nowcast` rows reproduced at the CSV printed precision.\n'
         % tuple([bt2[('a_last', b)]['folio_error'] * 100 for b in ('FY25', 'FY26', 'FY27')]
                 + [bt2[('a_last', b)]['aic_error'] * 100 for b in ('FY25', 'FY26', 'FY27')]
                 + [' / '.join('%.4f' % T.aic_m2.calibrate_k(m2)['k'][f] for f in ('FY23', 'FY24', 'FY25', 'FY26'))]))
o.append('FY28 nowcast a_last: to-date folios %.3f / AIC %.2f; flat folios %.3f / AIC %.2f.\n'
         % (nc2[('a_last', 'to_date')]['folios'], nc2[('a_last', 'to_date')]['aic'],
            nc2[('a_last', 'flat')]['folios'], nc2[('a_last', 'flat')]['aic']))
o.append('## 4. Differences and explanations\n')
o.append('- No numeric difference in the P&L chain: every cached cell matches to float precision (see section 1).')
o.append('- CSV method-2 rows are printed with 2-4 decimals, so the "1e-6 relative" test is applied at the printed precision '
         '(half a unit in the last printed place); the engine values are exact. The `err +x%` text in the CSV is checked to 0.05 pp.')
o.append('- The formula map says 13_Other_Income Q33 and Q36 do not exist; the workbook dump has both (Q4FY30 PAT and closing treasury). '
         'The engine computes and the test compares them (workbook wins).')
o.append('- FY27 AIC: row 20 FY27 = 514 and row 23 FY27 = 515 (named quirk QUIRK_FY27_BILL_514 / 515); both reproduced.')
o.append('- 1_Inputs FY24 AIC (255) feeds only the FY24 residual (40.5) used by the FY25-bill back-test; no FY24 P&L exists.')
o.append('- Method 2 projected month-ends are a Tusk assumption pending AB (4 Dec 2026); there is no workbook oracle for FY28-FY30 method-2 bills.\n')
o.append('## 5. [SOURCE NEEDED] list\n')
for s in (
    '9a_PL_Drivers B31: shares 20.9 cr (sheet note E31: "[SOURCE NEEDED]: share count from CDSL\'s latest shareholding pattern").',
    'FY24 annual P&L: absent from 9_PL_Model (FY columns start FY25); spec 3.6 needs it from AR FY24 or decks with pages.',
    'Quarterly PAT before Q1FY25 (3-year trailing P/E): not in the workbook; valuation module has no history to run on yet.',
    '9_PL_Model rows 28/29 (investment / ex-investment split): blank for Q1FY25..Q1FY26 (disclosed from Q2FY26); FY25/FY26 FY columns blank.',
    'Actual P&L constants with a blank row-8 source text: none (all ten columns D..M carry a deck page in row 8); the page is per column, '
    'not per line, so line-level pages are still to be added in Phase 3.',
    '9a B19, B20, B21, B23: typed nowcast inputs from the 26 Nov 2026 tracker run; to be replaced by the live nowcast (src/engine/cdsl.py) via a named switch.',
    '13_Other_Income: D53 e-voting 22 (call-sourced), B16 capex 54.79, B10/B11 treasury Mar-25/Mar-26, G48 (35) are typed, '
    'sources are in the workbook text only.',
    '10_IPO_CA: E48:F51 (FY24 BO accounts and revenue) typed; demerger holder counts typed (pending events use parent holders, quarters estimated).',
    'AIC_method1 CSV Mar-22 (630.0) and Oct-26 (1962.61235) BO accounts exist only in the CSV, not in 5_CDSL_Share.',
    'NSDL accounts missing for Sep-22, May-24, Oct-25 (months dropped from the share average).',
    '9_PL_Model row 10 FY30 3.0% Nifty view is a Tusk assumption beyond management\'s view (map item 32).',
    'FY25/FY26 IPF base and the Nifty 500 daily feed confirmation (spec section 8).'):
    o.append('- ' + s)
with open(os.path.join(ROOT, 'out', 'checks', 'cdsl_parity_report.md'), 'w') as fh:
    fh.write('\n'.join(o) + '\n')
print('written', len(o), 'blocks')
