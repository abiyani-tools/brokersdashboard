"""Groww live bridge for an optional IR switch: the same database snapshot run twice, before and after, nothing
published (read only). For AB's sign-off of g-k (30 Nov 2026): BEFORE = published chain + g-i, AFTER = + g-k.

    python -m src.live.groww_live_bridge [--before i] [--after ik]     # needs SUPABASE_URL / SUPABASE_SERVICE_KEY

Writes out/bridge/groww_<after>/<as_of>.md (also to the GitHub job summary): every MTF day that moved (book basis,
book Rs Cr, gross revenue Rs Cr/day before -> after) and every published Summary cell that moved (Rs Cr/day).
"""
from __future__ import annotations

import argparse
import os
import sys


def runs(before: str, after: str):
    from .db import CachingReader, SupabaseReader
    from .groww_run import SWITCHES, groww_inputs, ir_inputs, live_run_groww
    from .run import live_run_snapshot
    from .snapshot import build_snapshot, complete_through, trim
    reader = CachingReader(SupabaseReader())
    snap, reviewed = build_snapshot(reader)
    as_of, _ = complete_through(snap)
    angel = live_run_snapshot(trim(snap, as_of), reviewed)
    gsnap, facts = groww_inputs(reader)
    ir, turnover = ir_inputs(reader)
    a = live_run_groww(angel, gsnap, facts, SWITCHES + before, ir, turnover)
    b = live_run_groww(angel, gsnap, facts, SWITCHES + after, ir, turnover)
    return angel['as_of'], ir.snapshot_date, a, b


def bridge_md(as_of, ir_date, a, b, before, after, rel=1e-9) -> str:
    da, db = a['daily']['mtf'], b['daily']['mtf']
    moved = [d for d in sorted(set(da) | set(db))
             if d not in da or d not in db or abs(da[d]['gross_cr'] - db[d]['gross_cr']) > rel]
    out = [f"# Groww live bridge: g-{before} -> g-{after} (as of {as_of}, IR snapshot {ir_date})", "",
           "Daily MTF revenue = Groww MTF book x 14.95% / FY trading days (g-i; k = 1 in an unreported quarter).", "",
           f"## MTF days that moved ({len(moved)})", "",
           "| Day | Basis before | Basis after | Book before (Rs Cr) | Book after (Rs Cr) | MTF before (Rs Cr/day) "
           "| MTF after (Rs Cr/day) |", "|---|---|---|---:|---:|---:|---:|"]
    for d in moved:
        x, y = da.get(d, {}), db.get(d, {})
        out.append(f"| {d} | {x.get('book_basis', '-')} | {y.get('book_basis', '-')} | {x.get('groww_book_cr', 0):,.2f} "
                   f"| {y.get('groww_book_cr', 0):,.2f} | {x.get('gross_cr', 0):.4f} | {y.get('gross_cr', 0):.4f} |")
    if moved:
        sa = sum(da[d]['gross_cr'] for d in moved if d in da)
        sb = sum(db[d]['gross_cr'] for d in moved if d in db)
        out += ["", f"Sum over these days: {sa:.4f} -> {sb:.4f} Rs Cr ({sb - sa:+.4f})."]
    key = lambda r: (r['panel'], r['period_type'], r['period_key'], r['row_label'])   # one cell, whatever comparison
    ra, rb = {}, {}
    for src, dst in ((a['rows'], ra), (b['rows'], rb)):
        for r in src:
            dst.setdefault(key(r), r)
    cells = []
    for k in sorted(set(ra) | set(rb)):
        x, y = ra.get(k, {}).get('value'), rb.get(k, {}).get('value')
        if (x is None) != (y is None) or (x is not None and abs(x - y) > rel):
            cells.append((k, x, y))
    out += ["", f"## Summary cells that moved ({len(cells)})", "",
            "| Panel | Period | Row | Before | After | Change |", "|---|---|---|---:|---:|---:|"]
    for (panel, _, pk, label), x, y in cells:
        ch = f"{(y / x - 1) * 100:+.2f}%" if x and y is not None else "-"
        out.append(f"| {panel} | {pk} | {label} | {x if x is None else f'{x:.4f}'} | "
                   f"{y if y is None else f'{y:.4f}'} | {ch} |")
    others = [s for s in ('fo', 'cash', 'comm') if a['daily'][s] != b['daily'][s]]
    out += ["", f"F&O, cash and commodity daily rows unchanged: {'yes' if not others else 'NO: ' + ', '.join(others)}."]
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument('--before', default='i')
    p.add_argument('--after', default='ik')
    o = p.parse_args(argv)
    as_of, ir_date, a, b = runs(o.before, o.after)
    md = bridge_md(as_of, ir_date, a, b, o.before, o.after)
    path = f"out/bridge/groww_{o.after}/{as_of}.md"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w').write(md)
    print(md)
    print('written', path)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as fh:
            fh.write(md)
    return 0


if __name__ == '__main__':
    sys.exit(main())
