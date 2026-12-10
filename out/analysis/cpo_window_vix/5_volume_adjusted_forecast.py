import json, math, os, statistics as st, sys
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
rows = [r for r in json.load(open(f'{D}/chart.json')) if r['ym'] >= '2025-01']
c = [r['cpo'] for r in rows]; m = [r['mpd'] for r in rows]; v = [r['vix'] for r in rows]; lab = [r['ym'] for r in rows]
def elast(t):                        # OLS slope of %chg CPO on %chg mkt/day, data before month t only
    x = [math.log(m[i]/m[i-1]) for i in range(1, t)]; y = [math.log(c[i]/c[i-1]) for i in range(1, t)]
    mx, my = st.mean(x), st.mean(y)
    return sum((a-mx)*(b-my) for a, b in zip(x, y)) / sum((a-mx)**2 for a in x)
F = {
 'Last month':            lambda t: c[t-1],
 '3M avg':                lambda t: st.mean(c[t-3:t]),
 '3M avg x vol (fixed 0.5)':     lambda t: st.mean(c[t-3:t]) * (m[t]/st.mean(m[t-3:t]))**0.5,
 '3M avg x vol (rolling beta)':  lambda t: st.mean(c[t-3:t]) * (m[t]/st.mean(m[t-3:t]))**elast(t),
 'Last month x vol (rolling beta)': lambda t: c[t-1] * (m[t]/m[t-1])**elast(t),
}
for start in ('2025-07', '2026-01'):
    T = [t for t in range(len(c)) if lab[t] >= start]
    print(f'\n1 month ahead, {lab[T[0]]} .. {lab[T[-1]]} (n={len(T)}); rolling beta uses only earlier months')
    print('| Method | Mean abs error | RMSE | Bias |'); print('|---|---:|---:|---:|')
    for k, f in sorted(F.items(), key=lambda kv: st.mean(abs(math.log(c[t]/kv[1](t))) for t in T)):
        e = [math.log(c[t]/f(t)) for t in T]
        print(f'| {k} | {100*st.mean(map(abs,e)):.1f}% | {100*math.sqrt(st.mean([x*x for x in e])):.1f}% | {100*st.mean(e):+.1f}% |')
print('\nRolling beta path:', ', '.join(f'{lab[t]} {elast(t):.2f}' for t in range(7, len(c), 3)))
for t in range(len(c)-3, len(c)):
    print(lab[t], f'actual {c[t]:.2f}', ' '.join(f'{k}={f(t):.2f}' for k, f in F.items()))
