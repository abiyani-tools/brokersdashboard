"""Build the CDSL Phase 3 fact review page: out/review/cdsl_facts_review.html (one self-contained local file).

Reads the staged facts in data/extracted/ (P&L history, typed-input confirmations, cost evidence, market series).
Top: items that need AB's judgement (differences, restatements, missing sources). Below: every staged fact by group,
with Approve / Flag per row and "approve all" per group. Decisions are kept in the browser (localStorage) and
downloaded as JSON (fact id = '<file>#<index>'), the input to the apply-review step. Nothing is written to a database.
"""
from __future__ import annotations

import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, 'data', 'extracted')
OUT = os.path.join(ROOT, 'out', 'review', 'cdsl_facts_review.html')


def load(name):
    with open(os.path.join(EX, name + '.json')) as fh:
        return json.load(fh)


def esc(x):
    return html.escape('' if x is None else str(x))


def num(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return f'{v:,.5f}'.rstrip('0').rstrip('.')
    return esc(v)


def link(url):
    return f' <a href="{esc(url)}" target="_blank" rel="noopener">link</a>' if url else ''


def fact_rows(file, facts, extra=None):
    out = []
    for i, f in enumerate(facts):
        fid = f'{file}#{i}'
        note = ' · '.join(esc(f[k]) for k in ('label_verbatim', 'note') if f.get(k))
        if extra:
            note = ' · '.join(x for x in (note, esc(extra(i, f))) if x)
        out.append(
            f'<tr data-id="{fid}"><td>{esc(f.get("metric") or f.get("series"))}</td>'
            f'<td>{esc(f.get("period_key") or f.get("date"))}</td><td class="n">{num(f.get("value"))}</td>'
            f'<td>{esc(f.get("unit"))}</td><td class="src">{esc(f.get("source_ref"))}{link(f.get("url"))}'
            f'{"<div class=nt>" + note + "</div>" if note else ""}</td><td class="act"></td></tr>')
    return out


def table(rows, head=('Metric', 'Period', 'Value', 'Unit', 'Source', 'Decision')):
    return ('<table><thead><tr>' + ''.join(f'<th>{h}</th>' for h in head) + '</tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table>')


def group(gid, title, rows, open_=False):
    return (f'<details class="grp" data-g="{gid}"{" open" if open_ else ""}><summary>{esc(title)} '
            f'<span class="cnt">({len(rows)})</span> <button class="all" data-g="{gid}">Approve all</button> '
            f'<span class="done" data-g="{gid}"></span></summary>{table(rows)}</details>')


def main():
    pl, inp, cost, mkt = (load('cdsl_pl_history'), load('cdsl_input_confirmations'),
                          load('cdsl_cost_evidence_facts'), load('cdsl_market_series'))

    # ── needs a decision ──
    dec = []
    sup = {f['supersedes']: i for i, f in enumerate(pl['facts']) if isinstance(f.get('supersedes'), int)}
    for old, new in sorted(sup.items()):
        a, b = pl['facts'][old], pl['facts'][new]
        dec.append((f'restate#{old}', 'Restated in a later filing', f'{a["metric"]} {a["period_key"]}',
                    f'{num(a["value"])} → {num(b["value"])}',
                    f'earlier: {a["source_ref"]}<br>later: {b["source_ref"]}', 'Use the later (restated) figure'))
    for c in pl.get('checks', []):
        if not c.get('ok', True):
            dec.append((f'check#{c.get("period")}#{c.get("test")}', 'Sum check failed', f'{c.get("period")}',
                        esc(c.get('test')), esc(c.get('detail')), 'Accept (rounding / regrouping)'))
    for i, it in enumerate(inp['items']):
        if it['verdict'] != 'MATCH':
            dec.append((f'input#{i}', 'Workbook input not confirmed', f'{it["workbook_cell"]} {it["label"]}',
                        f'workbook {num(it["workbook_value"])} / official {num(it.get("official_value"))}',
                        esc(it.get('note') or it.get('source_ref')), '[SOURCE NEEDED] stays open'))
    for i, c in enumerate(mkt['comparisons']):
        if c['verdict'] != 'MATCH':
            dec.append((f'market#{i}', 'Market series differs', f'{c["series"]} {c["period"]} ({c["workbook_cell"]})',
                        f'workbook {num(c["workbook_value"])} / official {num(c["official_value"])}',
                        esc(c.get('note')), 'Official value, applied as a named switch with a bridge'))
    for c in cost['checks']:
        if c.get('result') != 'MATCH':
            dec.append((f'cost#{c["csv_row"]}', f'Cost evidence: {c["result"]}', f'CSV row {c["csv_row"]} {c["item"]} {c["fy"]}',
                        num(c.get('csv_value')), esc(c.get('note')), 'Correct the page reference'))
    dec.append(('note#row41', 'Definition', '9_PL_Model row 41 (reported total expenses, deck)', '10 quarters',
                'The workbook sums the deck\'s four whole-crore cost bars; results filings print total expenses in '
                'decimals net of the associate\'s share (e.g. Q3 FY25 129 vs 130.45). Not an error.',
                'Keep the deck sum for the check row'))
    dec.append(('note#sebi_ipf', 'Spec correction', 'Spec §3.5 deck SEBI / IPF line', 'FY23-FY26',
                'Deck SEBI/IPF bars (26 / 38 / 49 / 56) equal AR SEBI fees + IPF + DP incentive in every year, so '
                'the DP incentive is in the line from FY23, not only from FY25; the "+105% in FY25" note is wrong.',
                'Correct the spec'))
    for s in pl.get('source_needed', []) + inp.get('source_needed', []) + mkt.get('source_needed', []):
        dec.append((f'sn#{abs(hash(str(s))) % 10**8}', '[SOURCE NEEDED]', '', '', esc(s), 'Stays open'))
    dec_rows = [f'<tr data-id="{did}"><td>{esc(kind)}</td><td>{esc(what)}</td><td class="n">{val}</td>'
                f'<td class="src">{why}</td><td>{esc(prop)}</td><td class="act"></td></tr>'
                for did, kind, what, val, why, prop in dec]

    # ── staged facts by group ──
    groups = []
    by_metric = {}
    for i, f in enumerate(pl['facts']):
        by_metric.setdefault(f['metric'], []).append(i)
    for m, idx in sorted(by_metric.items()):
        rows = fact_rows('pl', pl['facts'])
        groups.append(group(f'pl-{m}', f'P&L history: {m}', [rows[i] for i in idx]))
    groups.append(group('inputs', 'Typed workbook inputs confirmed', fact_rows('inputs', inp['facts'])))
    cost_res = {c['csv_row']: c['result'] for c in cost['checks']}
    groups.append(group('cost', 'Cost evidence (annual reports)',
                        fact_rows('cost', cost['facts'], lambda i, f: f'AR re-read: {cost_res.get(f.get("csv_row"), "")}')))
    for s, vals in mkt['series'].items():
        groups.append(group(f'mkt-{s}', f'Market series: {s}',
                            fact_rows(f'mkt-{s}', [dict(v, metric=s) for v in vals])))

    n_facts = len(pl['facts']) + len(inp['facts']) + len(cost['facts']) + sum(len(v) for v in mkt['series'].values())
    page = TEMPLATE.replace('{{N_DEC}}', str(len(dec_rows))).replace('{{N_FACTS}}', str(n_facts)).replace(
        '{{DECISIONS}}', table(dec_rows, ('Kind', 'What', 'Values', 'Why / sources', 'Proposal', 'Decision'))).replace(
        '{{GROUPS}}', ''.join(groups))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as fh:
        fh.write(page)
    print(f'{OUT}: {len(dec_rows)} decisions, {n_facts} facts in {len(groups)} groups')


TEMPLATE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>CDSL fact review (Phase 3)</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
:root{--bg:#fafaf9;--fg:#1c1917;--mut:#78716c;--line:#e7e5e4;--ok:#15803d;--fl:#b45309;--card:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#1c1917;--fg:#f5f5f4;--mut:#a8a29e;--line:#44403c;--card:#292524}}
body{font:14px/1.45 system-ui,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:24px;max-width:1400px}
h1{font-size:20px;margin:0 0 4px}h2{font-size:16px;margin:28px 0 8px}p{color:var(--mut);margin:4px 0}
.bar{position:sticky;top:0;background:var(--bg);padding:8px 0;border-bottom:1px solid var(--line);display:flex;gap:12px;align-items:center;z-index:2}
table{border-collapse:collapse;width:100%;background:var(--card);font-size:13px}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{position:sticky;top:44px;background:var(--card);font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td.src{color:var(--mut);max-width:620px}.nt{color:var(--fg);margin-top:2px}td.act{white-space:nowrap}
button{font:inherit;padding:3px 8px;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:6px;cursor:pointer}
tr.ok{background:color-mix(in srgb,var(--ok) 10%,transparent)}tr.fl{background:color-mix(in srgb,var(--fl) 14%,transparent)}
details.grp{margin:6px 0;border:1px solid var(--line);border-radius:8px;background:var(--card)}summary{padding:8px 10px;cursor:pointer}
.cnt,.done{color:var(--mut)}input.note{width:180px;font:inherit;padding:2px 4px}
</style></head><body>
<h1>CDSL fact review: Phase 3</h1>
<p>Staged facts from official filings (decks, results, annual reports, SEBI bulletins, cdslindia.com, niftyindices.com). Approve or flag each; nothing reaches the database until the SQL is shown to AB in Phase 4.</p>
<div class="bar"><b id="prog"></b><button id="dl">Download decisions (JSON)</button><button id="reset">Clear my decisions</button></div>
<h2>Needs your decision ({{N_DEC}})</h2><p>Each row has a proposal; Approve accepts it, Flag keeps it open with your note.</p>{{DECISIONS}}
<h2>Staged facts ({{N_FACTS}})</h2><p>Open a group to check rows; "Approve all" approves every row in it.</p>{{GROUPS}}
<script>
const KEY='cdsl_phase3_review_v1';let D=JSON.parse(localStorage.getItem(KEY)||'{}');
const save=()=>{localStorage.setItem(KEY,JSON.stringify(D));paint()};
function cell(tr){const id=tr.dataset.id,td=tr.querySelector('td.act');td.innerHTML='';
 const a=document.createElement('button');a.textContent='Approve';a.onclick=()=>{D[id]={s:'approved'};save()};
 const f=document.createElement('button');f.textContent='Flag';f.onclick=()=>{D[id]={s:'flagged',note:(D[id]&&D[id].note)||''};save()};
 td.append(a,' ',f);if(D[id]&&D[id].s==='flagged'){const i=document.createElement('input');i.className='note';i.placeholder='note';i.value=D[id].note||'';
 i.onchange=()=>{D[id].note=i.value;save()};td.append(' ',i)}}
function paint(){let n=0,ok=0,fl=0;document.querySelectorAll('tr[data-id]').forEach(tr=>{n++;const d=D[tr.dataset.id];
 tr.className=d?(d.s==='approved'?'ok':'fl'):'';if(d)d.s==='approved'?ok++:fl++;if(!tr.querySelector('td.act input')||!d||d.s!=='flagged')cell(tr)});
 document.querySelectorAll('details.grp').forEach(g=>{const rs=[...g.querySelectorAll('tr[data-id]')];const a=rs.filter(r=>D[r.dataset.id]&&D[r.dataset.id].s==='approved').length;
 g.querySelector('.done').textContent=a?`${a} approved`:''});document.getElementById('prog').textContent=`${ok} approved · ${fl} flagged · ${n-ok-fl} to review`}
document.querySelectorAll('button.all').forEach(b=>b.onclick=e=>{e.preventDefault();
 document.querySelectorAll(`details[data-g="${b.dataset.g}"] tr[data-id]`).forEach(tr=>{if(!D[tr.dataset.id])D[tr.dataset.id]={s:'approved'}});save()});
document.getElementById('dl').onclick=()=>{const blob=new Blob([JSON.stringify({reviewed_on:new Date().toISOString(),decisions:D},null,1)],{type:'application/json'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='cdsl_phase3_review_decisions.json';a.click()};
document.getElementById('reset').onclick=()=>{if(confirm('Clear all decisions in this browser?')){D={};save()}};
paint();
</script></body></html>"""

if __name__ == '__main__':
    sys.exit(main())
