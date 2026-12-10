import json, math, os, statistics as st, sys
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(f'{D}/series.json'))
post = [r for r in rows if tuple(r['ym']) >= (2025, 1)]
c = [r['cpo'] for r in post]; lab = [f"{r['ym'][0]}-{r['ym'][1]:02d}" for r in post]
def ewma(h, a):
    s = h[0]
    for x in h[1:]: s = a*x + (1-a)*s
    return s
M = {'Last month': lambda h: h[-1], '2M avg': lambda h: st.mean(h[-2:]), '3M avg': lambda h: st.mean(h[-3:]),
     '4M avg': lambda h: st.mean(h[-4:]), '6M avg': lambda h: st.mean(h[-6:]), '12M avg': lambda h: st.mean(h[-12:]),
     '3M median': lambda h: st.median(h[-3:]), 'EWMA a=0.5': lambda h: ewma(h, .5), 'All since Jan-25': lambda h: st.mean(h)}
NEED = {'Last month':1,'2M avg':2,'3M avg':3,'4M avg':4,'6M avg':6,'12M avg':12,'3M median':3,'EWMA a=0.5':3,'All since Jan-25':3}
def run(h, first_target, methods, drop=()):
    out = {}
    for name in methods:
        errs = []
        for t in range(len(c)):
            if lab[t] < first_target or lab[t] in drop: continue
            hist = c[:t - h + 1]
            if len(hist) < NEED[name]: continue
            f = M[name](hist); errs.append((lab[t], math.log(c[t]/f)))
        out[name] = errs
    common = set.intersection(*[{m for m, _ in v} for v in out.values()])
    return {k: [x for x in v if x[0] in common] for k, v in out.items()}
def table(title, res):
    print(f'\n## {title}')
    n = {len(v) for v in res.values()}; assert len(n) == 1, n
    print(f'n = {n.pop()} months ({list(res.values())[0][0][0]} .. {list(res.values())[0][-1][0]})')
    print('| Method | Mean abs error | RMSE | Bias (actual vs forecast) | Worst month | Best-of-methods months |')
    print('|---|---:|---:|---:|---|---:|')
    best = {k: 0 for k in res}
    for i in range(len(next(iter(res.values())))):
        k = min(res, key=lambda k: abs(res[k][i][1])); best[k] += 1
    for k, e in sorted(res.items(), key=lambda kv: st.mean(abs(x) for _, x in kv[1])):
        a = [x for _, x in e]; w = max(e, key=lambda z: abs(z[1]))
        print(f'| {k} | {100*st.mean(map(abs,a)):.1f}% | {100*math.sqrt(st.mean([x*x for x in a])):.1f}% | {100*st.mean(a):+.1f}% | {w[0]} {100*w[1]:+.0f}% | {best[k]} |')
allm = list(M)
base = ['Last month','2M avg','3M avg','4M avg','6M avg','3M median','EWMA a=0.5','All since Jan-25']
table('1 month ahead, Jul-25 .. Nov-26 (all but 12M)', run(1, '2025-07', base))
table('1 month ahead, Jan-26 .. Nov-26 (incl. 12M)', run(1, '2026-01', allm))
table('2 months ahead, Aug-25 .. Nov-26', run(2, '2025-07', base))
table('1 month ahead, Jul-25 .. Sep-26 (drop Oct/Nov-26: projected F&O % of orders)', run(1, '2025-07', base, drop=('2026-10','2026-11')))
table('1 month ahead, Apr-25 .. Nov-26 (short windows only, longer sample)', run(1, '2025-04', ['Last month','2M avg','3M avg','3M median','EWMA a=0.5']))
# split halves for stability
for a, b in (('2025-07','2026-02'), ('2026-03','2026-11')):
    r = run(1, a, base); r = {k: [x for x in v if x[0] <= b] for k, v in r.items()}
    table(f'1 month ahead, sub-period {a} .. {b}', r)
# month-on-month persistence
d = [math.log(c[i]/c[i-1]) for i in range(1, len(c))]
x, y = d[:-1], d[1:]; mx, my = st.mean(x), st.mean(y)
lag = sum((a-mx)*(b-my) for a, b in zip(x, y)) / math.sqrt(sum((a-mx)**2 for a in x) * sum((b-my)**2 for b in y))
print(f'\nAutocorrelation of monthly % changes (Feb-25..Nov-26): {lag:+.2f} (negative = moves tend to reverse)')
print(f'Std dev of monthly change: {100*st.pstdev(d):.1f}%')
