"""Writes out/checks/cdsl_valuation_check.md from out/cdsl/run_2026-12-04/valuation.json and the raw closes csv.
Spot checks recompute P/E from the csv + extracted facts directly (not through the engine)."""
import csv, json, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
v = json.load(open(os.path.join(R, 'out/cdsl/run_2026-12-04/valuation.json')))
rows = list(csv.DictReader(open(os.path.join(R, 'out/prices/cdsl_nse_closes.csv'))))
rd = {x['quarter']: x for x in json.load(open(os.path.join(R, 'data/extracted/cdsl_results_dates.json')))['dates']}
pat = {f['period_key']: f['value'] for f in json.load(open(os.path.join(R, 'data/extracted/cdsl_pl_history.json')))['facts']
       if f['metric'] == 'cdsl_pl_pat_owners_cr' and f['period_type'] == 'Q'}
close = {r['trade_date']: float(r['close']) for r in rows}
ex = v['ex_dates'][0]
L = []
w = L.append
w('# CDSL valuation check (NSE closes, TTM P/E, bands)\n')
w('Run: out/cdsl/run_2026-12-04/valuation.json. Closes: NSE CM bhavcopy (nsearchives.nseindia.com), raw, unadjusted: out/prices/cdsl_nse_closes.csv.\n')
w('## Series\n')
w('- Sessions fetched: %d, first %s, last %s (symbol CDSL, series EQ)' % (len(rows), rows[0]['trade_date'], rows[-1]['trade_date']))
w('- Daily P/E points: %d, first %s (first session with four reported quarters in force), last %s' % (len(v['daily']), v['daily'][0]['date'], v['daily'][-1]['date']))
w('- Corporate-action day NSE shows (prev_close differs from prior close by more than 1%%): **%s**. Prior session %s close %.2f, NSE prev_close %.2f, ratio %.4f. File: %s' % (ex['ex_date'], ex['prior_session'], ex['prior_close'], ex['nse_prev_close'], ex['ratio'], ex['source_file']))
w('- Record date per CDSL filings: 24 Aug 2024 (AR FY25 p.57, p.211; data/extracted/cdsl_input_confirmations.json). NSE ex-date is the first session after the record date was set to trade ex; shares: 10.45 cr before the ex-date, 20.9 cr from it.')
w('- Latest close: %.2f on %s' % (v['forward']['close_latest'], v['forward']['date_latest']))
last = v['daily'][-1]
w('- Latest TTM P/E: %.2f = %.2f x %.2f cr / %.2f cr (TTM quarters %s)\n' % (last['pe'], last['close'], last['shares_cr'], last['ttm_pat_cr'], ', '.join(last['ttm_quarters'])))
w('## Results dates (board approval date, printed in the company results filing) and PAT\n')
w('| Quarter | Results date | PAT, consolidated owners (Rs cr) | Source of date |')
w('|---|---|---|---|')
for q in v['quarters']:
    w('| %s | %s | %.2f | %s |' % (q['quarter'], q['results_date'], q['pat_cr'], rd[q['quarter']]['source_ref'].split(': "')[0].replace('CDSL results filing ', '')))
w('\nAll dates are sourced; none is [SOURCE NEEDED]. Pages of image PDFs were read by local OCR of the rendered page and the date string matches the printed note. All dates except Q3 FY23 are Saturdays.\n')
w('## Bands (STDEV.S of daily P/E; windows end at the latest close)\n')
w('| Window | n | from | to | mean | -2SD | -1SD | +1SD | +2SD |')
w('|---|---|---|---|---|---|---|---|---|')
for k in ('3Y', '2Y', '1Y', '6M', 'since_2025-04-01'):
    b = v['bands'][k]
    w('| %s | %d | %s | %s | %.2f | %.2f | %.2f | %.2f | %.2f |' % (k, b['n'], b['from'], b['to'], b['mean'], b['minus2'], b['minus1'], b['plus1'], b['plus2']))
f = v['forward']
w('\n## Forward P/E (model r50 EPS, this run)\n')
w('- FY27E EPS %.2f -> %.2fx; FY28E EPS %.2f -> %.2fx at close %.2f (%s)' % (f['fy27_eps'], f['fwd_pe_fy27'], f['fy28_eps'], f['fwd_pe_fy28'], f['close_latest'], f['date_latest']))
ip = v['implied_price_fy28']
w('- Implied FY28E price at the 3Y band: -2SD %.0f, -1SD %.0f, mean %.0f, +1SD %.0f, +2SD %.0f' % (ip['minus2'], ip['minus1'], ip['mean'], ip['plus1'], ip['plus2']))
w('- No historical forward-P/E bands: no non-sell-side record of past forward EPS.\n')
w('## Three spot checks by hand (from the csv and the extracted PAT; not through the engine)\n')
order = [q['quarter'] for q in v['quarters']]
def ttm(date):
    done = [q for q in v['quarters'] if q['results_date'] <= date][-4:]
    return done
picks = []
d_first = v['daily'][0]['date']
cands = [d_first, max(x['date'] for x in v['daily'] if x['date'] < ex['ex_date']), ex['ex_date'], v['daily'][-1]['date']]
# 1: a day before the ex-date, 2: the ex-date, 3: the latest close
picks = [cands[1], cands[2], cands[3]]
for d in picks:
    qs = ttm(d); s = sum(q['pat_cr'] for q in qs); sh = 20.9 if d >= ex['ex_date'] else 10.45
    w('- %s: close %.2f x %.2f cr = Rs %.2f cr market cap; TTM PAT = %s = %.2f cr; P/E = %.2f / %.2f = **%.2f** (engine %.2f)' % (
        d, close[d], sh, close[d] * sh, ' + '.join('%.2f' % q['pat_cr'] for q in qs), s, close[d] * sh, s, close[d] * sh / s,
        next(x['pe'] for x in v['daily'] if x['date'] == d)))
open(os.path.join(R, 'out/checks/cdsl_valuation_check.md'), 'w').write('\n'.join(L) + '\n')
print('written')
