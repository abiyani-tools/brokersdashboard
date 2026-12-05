"""CDSL transaction tracker inputs as database rows: out/cdsl/tracker_load.sql (nothing is written to a database here).

    python3 seed/build_cdsl_tracker_sql.py

Source: seed/cdsl_facts.json, the inputs of src/live/cdsl_run.py (db_inputs reads them back):
  - 8 facts, metric 'cdsl_txn_charges_cr' (Rs Cr, Q3 FY 2025 .. Q2 FY 2027), into sb_disclosure_facts. Reviewed by AB on
    5 Dec 2026 after each value was checked against its cited deck page (out/checks/cdsl_txn_facts_review.md).
  - 3 assumptions (Rs per debit, CDSL share of cash trades, trailing quarters), into sb_assumptions (broker CDSL), the
    table the brokers' runs read; not sb_cdsl_assumptions, which is the CDSL model's.
The file refuses to run twice: it aborts if any CDSL 'cdsl_txn_charges_cr' fact or any of the three assumption keys exists.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdsl_sql_util import OUT, ROOT, lit, load_json, write  # noqa: E402

SEED = os.path.join(ROOT, 'seed', 'cdsl_facts.json')
FACT_COLS = ('broker_id, period_type, period_key, metric, segment, value, unit, page, table_label, source_ref, '
             'extracted_by, status, reviewed_at, note')
ASSUMPTION_COLS = 'broker_id, key, value, value_text, unit, source_ref, note'
PAGE = 18   # PDF page (printed slide 17) of every cited deck: out/checks/cdsl_txn_facts_review.md
TABLE_LABEL = 'Financial performance (Standalone): Transactions Charges'


def collect():
    d = load_json(SEED)
    broker = d['broker_id']
    facts = d['facts']
    bad = [f['period_key'] for f in facts if f.get('status') != 'reviewed' or not f.get('reviewed_at')]
    if bad:
        raise SystemExit('build_cdsl_tracker_sql: facts not reviewed: %s' % ', '.join(bad))
    fact_rows = [dict(broker_id=broker, period_type=f['period_type'], period_key=f['period_key'], metric=f['metric'],
                      segment='', value=f['value'], unit=f['unit'], page=PAGE, table_label=TABLE_LABEL,
                      source_ref=f['source_ref'], extracted_by='claude', status='reviewed', reviewed_at=f['reviewed_at'],
                      note='url: %s' % f['url']) for f in facts]
    assumption_rows = [dict(broker_id=broker, key=a['key'], value=a['value'], value_text=None, unit=a['unit'],
                            source_ref=a['source'], note=None) for a in d['assumptions']]
    return broker, fact_rows, assumption_rows


def build():
    broker, facts, assumptions = collect()
    metric = facts[0]['metric']
    keys = [a['key'] for a in assumptions]
    h = ['-- CDSL transaction tracker inputs (seed/build_cdsl_tracker_sql.py). NOT YET APPLIED: AB pastes it and runs it.',
         '-- What it does, in one transaction:',
         "--   (1) aborts if CDSL '%s' facts or any of the %d tracker assumptions already exist;" % (metric, len(keys)),
         "--   (2) inserts %d facts into sb_disclosure_facts, status 'reviewed' (AB, 5 Dec 2026; out/checks/cdsl_txn_facts_review.md);"
         % len(facts),
         '--   (3) inserts %d assumptions into sb_assumptions (broker %s): %s.' % (len(assumptions), broker, ', '.join(keys)),
         '-- Rolling back:',
         "--   delete from sb_disclosure_facts where broker_id = '%s' and metric = '%s';" % (broker, metric),
         "--   delete from sb_assumptions where broker_id = '%s' and key in (%s);" % (broker, ', '.join(lit(k) for k in keys))]
    s = '\n'.join(h) + '\n\nbegin;\n\n'
    s += ("do $$\nbegin\n"
          "  if exists (select 1 from sb_disclosure_facts where broker_id = %s and metric = %s) then\n"
          "    raise exception 'CDSL transaction-charge facts are already loaded; nothing done';\n  end if;\n"
          "  if exists (select 1 from sb_assumptions where broker_id = %s and key in (%s)) then\n"
          "    raise exception 'CDSL tracker assumptions are already loaded; nothing done';\n  end if;\nend $$;\n\n"
          % (lit(broker), lit(metric), lit(broker), ', '.join(lit(k) for k in keys)))
    s += 'insert into sb_disclosure_facts (%s) values\n' % FACT_COLS
    s += ',\n'.join('  (' + ', '.join(lit(f[c]) for c in ('broker_id', 'period_type', 'period_key', 'metric', 'segment',
                                                            'value', 'unit', 'page', 'table_label', 'source_ref',
                                                            'extracted_by', 'status'))
                    + ", '%s'::timestamptz, %s)" % (f['reviewed_at'], lit(f['note'])) for f in facts) + ';\n\n'
    s += 'insert into sb_assumptions (%s) values\n' % ASSUMPTION_COLS
    s += ',\n'.join('  (' + ', '.join(lit(a[c]) for c in ('broker_id', 'key', 'value', 'value_text', 'unit', 'source_ref',
                                                            'note')) + ')' for a in assumptions) + ';\n\n'
    s += 'commit;\n\n'
    s += ("-- Check (expect %d and %d):\n"
          "select (select count(*) from sb_disclosure_facts where broker_id = %s and metric = %s and status = 'reviewed') as facts,\n"
          "       (select count(*) from sb_assumptions where broker_id = %s and key in (%s)) as assumptions;\n"
          % (len(facts), len(assumptions), lit(broker), lit(metric), lit(broker), ', '.join(lit(k) for k in keys)))
    return s, len(facts), len(assumptions)


def main():
    s, nf, na = build()
    path = os.path.join(OUT, 'tracker_load.sql')
    write(path, s)
    print('%s: %d facts, %d assumptions' % (path, nf, na))


if __name__ == '__main__':
    main()
