"""CDSL approved facts as database rows: out/cdsl/facts_load.sql (nothing is written to a database here).

    python3 seed/build_cdsl_facts_sql.py

NOT APPLIED. Sources: data/extracted/cdsl_pl_history.json, cdsl_input_confirmations.json (facts) and
cdsl_cost_evidence_facts.json. Approval: out/review/cdsl_phase3_review_decisions.json (AB, 4 Dec 2026: every proposal and
every staged fact approved); a fact without an 'approved' decision is not loaded. A fact whose value is null ([SOURCE
NEEDED]) is not loaded; the header lists them.
Rows: broker CDSL, extracted_by 'claude', status 'reviewed', reviewed_at 4 Dec 2026, segment '' (as the MOSL loads), note =
label as printed / basis / url / the extractor's note. Restated pairs are both inserted; the later row's `supersedes`
is then set to the earlier row's fact_id, found by (broker_id, metric, period_key, source_ref).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdsl_sql_util import EX, OUT, ROOT, load_json, lit, repo_key, write  # noqa: E402

DECISIONS = os.path.join(ROOT, 'out', 'review', 'cdsl_phase3_review_decisions.json')
COLS = ('broker_id, period_type, period_key, metric, segment, value, unit, page, table_label, source_ref, '
        'extracted_by, status, reviewed_at, note')
REVIEWED_ON = '2026-12-04'


def _note(f):
    parts = []
    if f.get('label_verbatim'):
        parts.append('label_verbatim: %s' % f['label_verbatim'])
    if f.get('basis'):
        parts.append('basis: %s' % f['basis'])
    if f.get('url'):
        parts.append('url: %s' % f['url'])
    if f.get('note'):
        parts.append(f['note'])
    return ' | '.join(parts) or None


def collect():
    """(rows, restated_pairs, skipped_null, not_approved, source_needed). Row = dict of the insert columns."""
    dec = load_json(DECISIONS)['decisions']
    pl = load_json(os.path.join(EX, 'cdsl_pl_history.json'))
    inp = load_json(os.path.join(EX, 'cdsl_input_confirmations.json'))
    cost = load_json(os.path.join(EX, 'cdsl_cost_evidence_facts.json'))
    rows, idx_of, skipped, unapproved, rules, textual = [], {}, [], [], [], []
    for prefix, facts in (('pl', pl['facts']), ('inputs', inp['facts']), ('cost', cost['facts'])):
        for i, f in enumerate(facts):
            fid = '%s#%d' % (prefix, i)
            if dec.get(fid, {}).get('s') != 'approved':
                unapproved.append(fid)
                continue
            if f.get('value') is None:
                skipped.append('%s %s %s' % (fid, f['metric'], f['period_key']))
                continue
            if f['period_type'] == 'rule':          # a rule (IPF 5%, DP incentive 20%, SEBI 2%), not a disclosed figure:
                skipped.append('rule, kept in the cost evidence for costs_v2: %s %s' % (fid, f['metric']))   # it stays in the cost evidence for costs_v2's assumptions
                continue
            if not isinstance(f['value'], (int, float)) or isinstance(f['value'], bool):
                textual.append(f); skipped.append('text value, carried in the note of shares_outstanding: %s %s' % (fid, f['metric']))   # value column is numeric
                continue
            idx_of[fid] = len(rows)
            ptype = 'asof' if f['period_type'] == 'point' else f['period_type']   # the repo's point-in-time type
            rows.append(dict(broker_id='CDSL', period_type=ptype, period_key=repo_key(f['period_key']),
                             metric=f['metric'], segment=f.get('segment') or '', value=f['value'], unit=f.get('unit'),
                             page=f.get('page') or None, table_label=f.get('label_verbatim') or f.get('table_label') or None,
                             source_ref=f['source_ref'], extracted_by='claude', status='reviewed',
                             reviewed_at=REVIEWED_ON, note=_note(f)))
    for t in textual:                                   # the bonus issue rides on the share count it explains
        for r in rows:
            if r['metric'] == 'shares_outstanding':
                r['note'] = ((r['note'] or '') + ' | %s: %s (%s)' % (t['metric'], t['value'], t['source_ref'])).strip(' |')
    pairs = []
    for i, f in enumerate(pl['facts']):
        old = f.get('supersedes')
        if isinstance(old, int) and 'pl#%d' % i in idx_of and 'pl#%d' % old in idx_of:
            pairs.append((rows[idx_of['pl#%d' % old]], rows[idx_of['pl#%d' % i]]))
    keys = {}
    for r in rows:
        k = (r['metric'], r['period_key'], r['segment'], r['source_ref'])
        assert k not in keys, 'two facts share metric/period/source_ref: %s' % (k,)
        keys[k] = 1
    needed = [s for d in (pl, inp, cost) for s in d.get('source_needed', [])]
    return rows, pairs, skipped, unapproved, needed


def row_sql(r):
    vals = [r['broker_id'], r['period_type'], r['period_key'], r['metric'], r['segment'], r['value'], r['unit'], r['page'],
            r['table_label'], r['source_ref'], r['extracted_by'], r['status']]
    return '  (' + ', '.join(lit(v) for v in vals) + ", '%s'::timestamptz, %s)" % (r['reviewed_at'], lit(r['note']))


def build():
    rows, pairs, skipped, unapproved, needed = collect()
    h = ['-- CDSL approved facts into sb_disclosure_facts (seed/build_cdsl_facts_sql.py). DRAFT. NOT YET APPLIED.',
         '-- Needs AB\'s OK (CLAUDE.md rule 7). Approval basis: out/review/cdsl_phase3_review_decisions.json (AB, 4 Dec 2026).',
         '-- Sources: data/extracted/cdsl_pl_history.json, cdsl_input_confirmations.json (facts), cdsl_cost_evidence_facts.json.',
         '-- What it does: (1) aborts if CDSL facts with extracted_by \'claude\' and reviewed_at on 4 Dec 2026 already exist;',
         '--   (2) inserts %d facts, status \'reviewed\', fact_id from the table\'s sequence; (3) for the %d restated pairs both rows'
         % (len(rows), len(pairs)),
         '--   are kept and the later row\'s supersedes is set to the earlier row\'s fact_id (only if the column exists; else a notice).',
         '-- Not loaded: %d facts (rules, a text value; none null), %d without an approved decision.' % (len(skipped), len(unapproved))]
    h += ['--   ' + s for s in skipped]
    h += ['--   not approved: ' + s for s in unapproved]
    h.append('-- Open [SOURCE NEEDED] items in the extracted files (nothing loaded for them):')
    h += ['--   ' + ' '.join(str(s).split())[:220] for s in needed]
    h.append('-- period_type: Q, FY, and \'asof\' (the repo\'s point-in-time type; period_key = the ISO date) for balance-sheet and')
    h.append('--   tariff facts. Cost rules and text values are not loaded (listed above).')
    h.append('-- Rolling back: delete from sb_disclosure_facts where broker_id = \'CDSL\' and extracted_by = \'claude\' and reviewed_at')
    h.append('--   >= \'2026-12-04\' and reviewed_at < \'2026-12-05\';')
    s = '\n'.join(h) + '\n\nbegin;\n\n'
    s += ("do $$\nbegin\n  if exists (select 1 from sb_disclosure_facts where broker_id = 'CDSL' and extracted_by = 'claude'\n"
          "             and reviewed_at >= '2026-12-04' and reviewed_at < '2026-12-05') then\n"
          "    raise exception 'CDSL facts of 4 Dec 2026 are already loaded; nothing done';\n  end if;\nend $$;\n\n")
    for i in range(0, len(rows), 50):
        s += 'insert into sb_disclosure_facts (%s) values\n' % COLS
        s += ',\n'.join(row_sql(r) for r in rows[i:i + 50]) + ';\n'
    s += ("\ndo $$\nbegin\n  if not exists (select 1 from information_schema.columns where table_schema = 'public'\n"
          "                 and table_name = 'sb_disclosure_facts' and column_name = 'supersedes') then\n"
          "    raise notice 'sb_disclosure_facts has no supersedes column: %d restated pairs left unlinked (both rows are loaded); add the column and re-run the update block';\n"
          "  else\n" % len(pairs))
    for old, new in pairs:
        s += ("    update sb_disclosure_facts n set supersedes = o.fact_id from sb_disclosure_facts o\n"
              "     where n.broker_id = 'CDSL' and n.metric = %s and n.period_key = %s and n.source_ref = %s\n"
              "       and o.broker_id = 'CDSL' and o.metric = %s and o.period_key = %s and o.source_ref = %s;\n"
              % (lit(new['metric']), lit(new['period_key']), lit(new['source_ref']),
                 lit(old['metric']), lit(old['period_key']), lit(old['source_ref'])))
    s += '  end if;\nend $$;\n\ncommit;\n'
    return s, len(rows), len(pairs)


def main():
    sql, n, p = build()
    path = os.path.join(OUT, 'facts_load.sql')
    write(path, sql)
    print('%s: %d facts, %d restated pairs' % (path, n, p))


if __name__ == '__main__':
    main()
