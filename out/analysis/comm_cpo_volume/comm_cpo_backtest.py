"""Angel commodity contracts per order (CPO): which projection predicts best, and does it move with India VIX?

Inputs (this folder): comm_monthly_run_8bcc26ae.json (actual months, Apr-24..Sep-26), mcx_days.json (MCX trading
days per month); ../cpo_window_vix/india_vix_history.json. Run: python3 -I comm_cpo_backtest.py [dir]
Errors are log errors, ln(actual / forecast): mean abs error ~ % error; positive bias = forecast too low.
"""
import json, math, os, random, statistics as st, sys
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
R = json.load(open(f'{D}/comm_monthly_run_8bcc26ae.json'))['rows']
M = json.load(open(f'{D}/mcx_days.json'))
vix = json.load(open(f'{D}/../cpo_window_vix/india_vix_history.json'))['daily']
vm = {}
for d, v in vix:
    vm.setdefault(d[:7], []).append(v)
R.sort(key=lambda r: r['month'])
lab = [r['month'] for r in R]; c = [r['cpo'] for r in R]
m = [r['mcx_contracts'] / 1e6 / M['days'][r['month']] for r in R]           # MCX Mn contracts per MCX trading day
v = [st.mean(vm[x]) for x in lab]; n = len(c)


def corr(x, y):
    mx, my = st.mean(x), st.mean(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def slope(x, y):
    mx, my = st.mean(x), st.mean(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)


def perm(x, y, k=20000):
    random.seed(7); r0 = abs(corr(x, y)); y = list(y)
    return sum(abs(corr(x, (random.shuffle(y) or y))) >= r0 for _ in range(k)) / k


def signflip(dd, k=20000):
    random.seed(2); o = st.mean(dd)
    return sum(abs(st.mean([x * random.choice((1, -1)) for x in dd])) >= abs(o) for _ in range(k)) / k


def beta(a):                    # switch l: ln CPO on ln MCX/day, actual months up to index a only
    return slope([math.log(x) for x in m[:a + 1]], [math.log(x) for x in c[:a + 1]])


def engine_rule(a, h):          # workbook: Z41 = avg last 3, Z42 = avg(last 2, Z41), then carry
    p1 = st.mean(c[a - 2:a + 1])
    return p1 if h == 1 else st.mean(c[a - 1:a + 1] + [p1])


lc = [math.log(x) for x in c]; T0 = list(range(n)); b = slope(T0, lc)
print('month    CPO    MCX Mn/day  days  VIX')
for i in range(n):
    print(f'{lab[i]}  {c[i]:6.2f}  {m[i]:8.2f}  {M["days"][lab[i]]:4d}  {v[i]:5.2f}')
print(f'\nTrend: {100 * (math.exp(b) - 1):+.1f}% a month (r = {corr(T0, lc):+.2f}); first 6 months avg {st.mean(c[:6]):.2f}, last 6 {st.mean(c[-6:]):.2f}')
d = [math.log(c[i] / c[i - 1]) for i in range(1, n)]
print(f'Monthly change s.d. {100 * st.pstdev(d):.1f}%, autocorrelation {corr(d[:-1], d[1:]):+.2f}')

F = {'Last month': lambda t, a, h: c[a],
     '2M avg': lambda t, a, h: st.mean(c[a - 1:a + 1]),
     '3M avg': lambda t, a, h: st.mean(c[a - 2:a + 1]),
     '6M avg': lambda t, a, h: st.mean(c[a - 5:a + 1]),
     '12M avg': lambda t, a, h: st.mean(c[a - 11:a + 1]),
     'Engine rule now (3M, 2M+proj, carry)': lambda t, a, h: engine_rule(a, h),
     'Switch l: 3M avg x (MCX/day / its 3M avg)^beta': lambda t, a, h: st.mean(c[a - 2:a + 1]) * (m[t] / st.mean(m[a - 2:a + 1])) ** beta(a),
     'Last month x (MCX/day / last month)^beta': lambda t, a, h: c[a] * (m[t] / m[a]) ** beta(a)}
L = 'Switch l: 3M avg x (MCX/day / its 3M avg)^beta'; E = 'Engine rule now (3M, 2M+proj, carry)'
for h in (1, 2, 3):
    T = list(range(12 + h - 1, n))
    print(f'\n## {h} month(s) ahead: targets {lab[T[0]]} .. {lab[T[-1]]} (n = {len(T)}); beta re-estimated from earlier months only')
    print('| Method | Mean abs error | RMSE | Bias |\n|---|---:|---:|---:|')
    res = {k: [math.log(c[t] / f(t, t - h, h)) for t in T] for k, f in F.items()}
    for k, e in sorted(res.items(), key=lambda kv: st.mean(map(abs, kv[1]))):
        print(f'| {k} | {100 * st.mean(map(abs, e)):.1f}% | {100 * math.sqrt(st.mean([x * x for x in e])):.1f}% | {100 * st.mean(e):+.1f}% |')
    dd = [abs(x) - abs(y) for x, y in zip(res[E], res[L])]
    print(f'Switch l vs engine rule: better in {sum(x > 0 for x in dd)}/{len(dd)} months, {100 * st.mean(dd):+.2f}pp, sign-flip p = {signflip(dd):.3f}')
    if h == 1:
        T2 = [i for i, t in enumerate(T) if lab[t] >= '2026-01']
        print('Latest 9 months only: ' + ', '.join(f'{k} {100 * st.mean(abs(res[k][i]) for i in T2):.1f}%' for k in ('Last month', '3M avg', E, L)))
        dd = [abs(x) - abs(y) for x, y in zip(res['Last month'], res['3M avg'])]
        print(f'Last month vs 3M avg: 3M better in {sum(x > 0 for x in dd)}/{len(dd)}, sign-flip p = {signflip(dd):.2f}')

print('\n## India VIX')
dv = [v[i] - v[i - 1] for i in range(1, n)]; dm = [math.log(m[i] / m[i - 1]) for i in range(1, n)]
de = [vm[lab[i]][-1] - vm[lab[i - 1]][-1] for i in range(1, n)]
print(f'Level: corr(CPO, VIX) = {corr(c, v):+.2f}, p = {perm(c, v):.2f}')
det = [lc[i] - (st.mean(lc) + b * (i - st.mean(T0))) for i in T0]
print(f'Detrended level: corr(ln CPO less trend, VIX) = {corr(det, v):+.2f}, p = {perm(det, v):.2f}')
for name, x in (('monthly avg, points', dv), ('month-end, points', de), ('monthly avg, %', [math.log(v[i] / v[i - 1]) for i in range(1, n)])):
    print(f'Changes: corr(% chg CPO, VIX change {name}) = {corr(d, x):+.2f}, p = {perm(d, x):.2f}')
rxy, rxz, ryz = corr(d, dv), corr(d, dm), corr(dv, dm)
print(f'VIX change with MCX volume held fixed: partial r = {(rxy - rxz * ryz) / math.sqrt((1 - rxz ** 2) * (1 - ryz ** 2)):+.2f}')

print('\n## MCX volume')
print(f'Level: corr(ln CPO, ln MCX/day) = {corr(lc, [math.log(x) for x in m]):+.2f}; beta (levels, all {n} months) = {beta(n - 1):.4f}')
print(f'Changes: corr(% chg CPO, % chg MCX/day) = {corr(d, dm):+.2f}, p = {perm(d, dm):.3f}; slope {slope(dm, d):.2f}')

print('\n## Live months now (last actual Sep-26)')
bb, base, mb = beta(n - 1), st.mean(c[-3:]), st.mean(m[-3:])
eng = {'2026-10': engine_rule(n - 1, 1), '2026-11': engine_rule(n - 1, 2)}; eng['2026-12'] = eng['2026-11']
print(f'3M avg Jul-Sep = {base:.4f}; MCX/day 3M avg = {mb:.4f} Mn; beta = {bb:.4f}')
for k, x in M['projected_month_contracts'].items():
    mpd = x / 1e6 / M['days'][k]; f = base * (mpd / mb) ** bb
    print(f'{k}: MCX {mpd:.2f} Mn/day ({M["days"][k]} days) -> CPO {eng[k]:.4f} -> {f:.4f}; commodity orders and revenue x {eng[k] / f:.4f}')
