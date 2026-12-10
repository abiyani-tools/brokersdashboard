"""Out-of-sample: 3M avg (or last month) adjusted for this month's market volume and India VIX; betas from earlier months only."""
import json, math, os, statistics as st, sys
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
R = [r for r in json.load(open(f'{D}/chart.json')) if r['ym'] >= '2025-01']
c = [r['cpo'] for r in R]; m = [r['mpd'] for r in R]; v = [r['vix'] for r in R]; lab = [r['ym'] for r in R]
def ols(X, y):
    k = len(X[0]) + 1; A = [[1.0] + list(x) for x in X]
    M = [[sum(a[i]*a[j] for a in A) for j in range(k)] + [sum(a[i]*yy for a, yy in zip(A, y))] for i in range(k)]
    for col in range(k):
        p = max(range(col, k), key=lambda r: abs(M[r][col])); M[col], M[p] = M[p], M[col]; pv = M[col][col]; M[col] = [x/pv for x in M[col]]
        for r in range(k):
            if r != col: f = M[r][col]; M[r] = [a - f*b for a, b in zip(M[r], M[col])]
    return [M[i][k] for i in range(k)]
def fit(t):
    X = [(math.log(m[i]/m[i-1]), v[i]-v[i-1]) for i in range(1, t)]; y = [math.log(c[i]/c[i-1]) for i in range(1, t)]
    return ols(X, y)
def fit_vix(t):
    return ols([(v[i]-v[i-1],) for i in range(1, t)], [math.log(c[i]/c[i-1]) for i in range(1, t)])
F = {'3M avg': lambda t: st.mean(c[t-3:t]),
     'Last month x (volume + VIX), rolling betas': lambda t: (lambda b: c[t-1]*math.exp(b[1]*math.log(m[t]/m[t-1]) + b[2]*(v[t]-v[t-1])))(fit(t)),
     '3M avg x (volume + VIX vs 3M avg), rolling betas': lambda t: (lambda b: st.mean(c[t-3:t])*math.exp(b[1]*math.log(m[t]/st.mean(m[t-3:t])) + b[2]*(v[t]-st.mean(v[t-3:t]))))(fit(t)),
     '3M avg x VIX only, rolling beta': lambda t: (lambda b: st.mean(c[t-3:t])*math.exp(b[1]*(v[t]-st.mean(v[t-3:t]))))(fit_vix(t))}
for s in ('2025-07', '2026-01'):
    T = [t for t in range(len(c)) if lab[t] >= s]
    print(f'\n1 month ahead {lab[T[0]]}..{lab[T[-1]]} (n={len(T)})')
    for k, f in sorted(F.items(), key=lambda kv: st.mean(abs(math.log(c[t]/kv[1](t))) for t in T)):
        e = [math.log(c[t]/f(t)) for t in T]
        print(f'  {k:52s} {100*st.mean(map(abs, e)):.1f}%  RMSE {100*math.sqrt(st.mean([x*x for x in e])):.1f}%')
b = fit(len(c)); print(f'\nFull-sample fit: CPO %chg = {100*b[1]:.0f}% x volume %chg {100*b[2]:+.2f}% per VIX point')
