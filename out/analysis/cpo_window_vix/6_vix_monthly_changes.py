import json, math, os, statistics as st, sys, random
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
ser = {r['ym']: r for r in json.load(open(f'{D}/chart.json'))}
vix = json.load(open(f'{D}/india_vix_history.json'))['daily']
vm = {}
for d, v in vix: vm.setdefault(d[:7], []).append(v)
months = sorted(ser)
def pairs(include_2024):
    out = []
    for a, b in zip(months, months[1:]):
        ya, ma = map(int, a.split('-')); yb, mb = map(int, b.split('-'))
        if (yb*12+mb) - (ya*12+ma) != 1: continue                      # skip gaps (Jul-24 missing)
        post = a >= '2025-01'
        pre = b <= '2024-11'
        if not (post or (include_2024 and pre)): continue                # never across the SEBI break
        va, vb = vm[a], vm[b]
        out.append(dict(m=b, dcpo=math.log(ser[b]['cpo']/ser[a]['cpo']), cpo=ser[b]['cpo'],
            avg_abs=st.mean(vb)-st.mean(va), avg_pct=math.log(st.mean(vb)/st.mean(va)),
            end_abs=vb[-1]-va[-1], end_pct=math.log(vb[-1]/va[-1]),
            dvol=math.log(ser[b]['mpd']/ser[a]['mpd'])))
    for i, p in enumerate(out):                                          # previous month's VIX change (lead test)
        p['prev_end_abs'] = out[i-1]['end_abs'] if i and out[i-1]['m'] < p['m'] else None
    return out
def corr(x, y):
    mx, my = st.mean(x), st.mean(y)
    return sum((a-mx)*(b-my) for a, b in zip(x, y)) / math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))
def rank(x):
    s = sorted(range(len(x)), key=lambda i: x[i]); r = [0]*len(x)
    for k, i in enumerate(s): r[i] = k
    return r
def perm(x, y, k=20000):
    random.seed(7); r0 = abs(corr(x, y)); y = list(y)
    return sum(abs(corr(x, (random.shuffle(y) or y))) >= r0 for _ in range(k)) / k
def partial(x, y, z):                                                     # corr(x, y | z)
    rxy, rxz, ryz = corr(x, y), corr(x, z), corr(y, z)
    return (rxy - rxz*ryz) / math.sqrt((1-rxz**2)*(1-ryz**2))
for inc in (False, True):
    P = pairs(inc); y = [p['dcpo'] for p in P]; vol = [p['dvol'] for p in P]
    print(f"\n### {'Post-break + 2024 same-regime months' if inc else 'Post-break only'} (n={len(P)} monthly changes, {P[0]['m']} .. {P[-1]['m']})")
    print('| VIX change measure | Pearson r | p (permutation) | Spearman | Slope: CPO %chg per unit | r after removing market volume |')
    print('|---|---:|---:|---:|---:|---:|')
    for key, name, unit in (('avg_abs','Monthly avg, points',1),('avg_pct','Monthly avg, %',100),('end_abs','Month-end close, points',1),('end_pct','Month-end close, %',100)):
        x = [p[key] for p in P]; r = corr(x, y)
        slope = r*st.pstdev(y)/st.pstdev(x)
        print(f"| {name} | {r:+.2f} | {perm(x, y):.2f} | {corr(rank(x), rank(y)):+.2f} | {100*slope/unit:+.2f}% per {'pt' if unit==1 else '1% VIX'} | {partial(x, y, vol):+.2f} |")
    L = [p for p in P if p['prev_end_abs'] is not None]
    x = [p['prev_end_abs'] for p in L]; yy = [p['dcpo'] for p in L]
    print(f"| Previous month's month-end change (lead) | {corr(x, yy):+.2f} | {perm(x, yy):.2f} | {corr(rank(x), rank(yy)):+.2f} | | |")
    up = [p['dcpo'] for p in P if p['avg_abs'] > 1]; dn = [p['dcpo'] for p in P if p['avg_abs'] < -1]; fl = [p['dcpo'] for p in P if -1 <= p['avg_abs'] <= 1]
    print(f"VIX avg up >1pt: n={len(up)}, CPO {100*st.mean(up):+.1f}% avg, rose in {sum(v>0 for v in up)}/{len(up)}  |  flat ±1pt: n={len(fl)}, {100*st.mean(fl):+.1f}%  |  down >1pt: n={len(dn)}, {100*st.mean(dn):+.1f}%, rose in {sum(v>0 for v in dn)}/{len(dn)}")
    print(f"market volume %chg vs CPO %chg: r={corr(vol, y):+.2f}; VIX avg pts vs volume %chg: r={corr([p['avg_abs'] for p in P], vol):+.2f}")
json.dump([{'month': p['m'], 'VIX change (avg, pts)': round(p['avg_abs'], 2), 'CPO change %': round(100*p['dcpo'], 1)} for p in pairs(False)], open(f'{D}/chg.json', 'w'))
print('\n' + '\n'.join(f"{p['m']}  VIX {p['avg_abs']:+5.1f}pt  CPO {100*p['dcpo']:+6.1f}%  vol {100*p['dvol']:+6.1f}%" for p in pairs(False)))
