import json, math, os, statistics as st, sys, random
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(f'{D}/series.json'))
vix = json.load(open(f'{D}/india_vix_history.json'))['daily']
days = {}
for d, v in vix: days[(int(d[:4]), int(d[5:7]))] = days.get((int(d[:4]), int(d[5:7])), 0) + 1
for r in rows: r['mpd'] = r['mkt'] / 1e6 / days[tuple(r['ym'])]          # market F&O contracts per trading day, Mn
def corr(x, y):
    mx, my = st.mean(x), st.mean(y); sx = math.sqrt(sum((a-mx)**2 for a in x)); sy = math.sqrt(sum((b-my)**2 for b in y))
    return sum((a-mx)*(b-my) for a, b in zip(x, y)) / (sx*sy)
def tstat(r, n): return r*math.sqrt((n-2)/(1-r*r))
def perm_p(x, y, k=20000, seed=1):
    random.seed(seed); r0 = abs(corr(x, y)); y = list(y); c = 0
    for _ in range(k):
        random.shuffle(y); c += abs(corr(x, y)) >= r0
    return c / k
def ols(X, y):                     # tiny OLS with intercept; returns coefs, t-stats, R2
    n, k = len(y), len(X[0]) + 1
    A = [[1.0] + list(row) for row in X]
    AtA = [[sum(A[i][a]*A[i][b] for i in range(n)) for b in range(k)] for a in range(k)]
    Aty = [sum(A[i][a]*y[i] for i in range(n)) for a in range(k)]
    M = [row[:] + [Aty[i]] + [1.0 if j == i else 0.0 for j in range(k)] for i, row in enumerate(AtA)]
    for c in range(k):             # Gauss-Jordan for beta and inverse
        p = max(range(c, k), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        pv = M[c][c]; M[c] = [v/pv for v in M[c]]
        for r in range(k):
            if r != c: f = M[r][c]; M[r] = [a - f*b for a, b in zip(M[r], M[c])]
    beta = [M[i][k] for i in range(k)]; inv = [M[i][k+1:] for i in range(k)]
    res = [y[i] - sum(beta[j]*A[i][j] for j in range(k)) for i in range(n)]
    s2 = sum(e*e for e in res) / (n - k); my = st.mean(y)
    r2 = 1 - sum(e*e for e in res) / sum((v-my)**2 for v in y)
    return beta, [beta[j]/math.sqrt(s2*inv[j][j]) for j in range(k)], r2
post = [r for r in rows if tuple(r['ym']) >= (2025, 1)]
n = len(post)
cpo = [r['cpo'] for r in post]; lc = [math.log(x) for x in cpo]; v = [r['vix'] for r in post]; lm = [math.log(r['mpd']) for r in post]
print(f'Post-break sample Jan-25..Nov-26, n={n}')
r = corr(cpo, v); print(f'1) Level: corr(CPO, avg VIX) = {r:+.2f}  t={tstat(r,n):+.2f}  permutation p={perm_p(cpo, v):.3f}')
t = list(range(n))
b, ts, r2 = ols([[i, x] for i, x in zip(t, v)], lc)
print(f'2) ln CPO on trend + VIX: VIX coef {100*b[2]:+.2f}% per VIX point (t={ts[2]:+.2f}); trend {100*b[1]:+.2f}%/month (t={ts[1]:+.2f}); R2={r2:.2f}')
dl = [lc[i]-lc[i-1] for i in range(1, n)]; dv = [v[i]-v[i-1] for i in range(1, n)]; dm = [lm[i]-lm[i-1] for i in range(1, n)]
r = corr(dl, dv); print(f'3) Changes: corr(% chg CPO, chg VIX) = {r:+.2f}  t={tstat(r,n-1):+.2f}  permutation p={perm_p(dl, dv):.3f}  (n={n-1})')
ve = [r['vix_end'] for r in post]; dve = [ve[i-1]-ve[i-2] for i in range(2, n)]
r = corr(dl[1:], dve); print(f'4) Lead: corr(% chg CPO this month, chg VIX last month) = {r:+.2f}  p={perm_p(dl[1:], dve):.3f}')
# VIX regimes
hi = [c for c, x in zip(cpo, v) if x >= 15]; lo = [c for c, x in zip(cpo, v) if x < 13]; mid = [c for c, x in zip(cpo, v) if 13 <= x < 15]
print(f'5) CPO by VIX bucket: VIX<13 mean {st.mean(lo):.2f} (n={len(lo)}); 13-15 {st.mean(mid):.2f} (n={len(mid)}); >=15 {st.mean(hi):.2f} (n={len(hi)})')
# market activity as a comparison driver
r = corr(dl, dm); print(f'6) Changes: corr(% chg CPO, % chg market contracts/day) = {r:+.2f}  t={tstat(r,n-1):+.2f}  p={perm_p(dl, dm):.3f}')
b, ts, r2 = ols([[a, c] for a, c in zip(dv, dm)], dl)
print(f'7) % chg CPO on chg VIX + % chg mkt/day: VIX {100*b[1]:+.2f}%/pt (t={ts[1]:+.2f}); mkt elasticity {b[2]:+.2f} (t={ts[2]:+.2f}); R2={r2:.2f}')
r = corr(lm, v); print(f'8) corr(ln market contracts/day, VIX) level = {r:+.2f}')
# pooled incl pre-break, with regime dummy
allr = [r for r in rows]; dummy = [1.0 if tuple(r['ym']) >= (2025, 1) else 0.0 for r in allr]
b, ts, r2 = ols([[d, r['vix']] for d, r in zip(dummy, allr)], [math.log(r['cpo']) for r in allr])
print(f'9) Pooled Jun-24..Nov-26 (n={len(allr)}), ln CPO on post-SEBI dummy + VIX: VIX {100*b[2]:+.2f}%/pt (t={ts[2]:+.2f}); dummy {100*(math.exp(b[1])-1):+.0f}% (t={ts[1]:+.1f})')
json.dump([{'ym': f"{r['ym'][0]}-{r['ym'][1]:02d}", 'cpo': r['cpo'], 'vix': r['vix'], 'mpd': r['mpd'], 'proj': r['fo_pct_reg']=='projected'} for r in rows], open(f'{D}/chart.json','w'))
