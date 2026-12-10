"""Is the 3M average's edge over last month significant? Paired abs-error gaps, Jul-25..Nov-26, sign-flip test."""
import json, math, os, statistics as st, sys, random
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
rows = [r for r in json.load(open(f'{D}/chart.json')) if r['ym'] >= '2025-01']
c = [r['cpo'] for r in rows]; lab = [r['ym'] for r in rows]
T = [t for t in range(len(c)) if lab[t] >= '2025-07']
for name, f in (('2M', lambda t: st.mean(c[t-2:t])), ('3M', lambda t: st.mean(c[t-3:t])), ('6M', lambda t: st.mean(c[t-6:t]))):
    d = [abs(math.log(c[t]/c[t-1])) - abs(math.log(c[t]/f(t))) for t in T]
    tt = st.mean(d) / (st.stdev(d) / math.sqrt(len(d)))
    random.seed(2); obs = st.mean(d)
    p = sum(abs(st.mean([x*random.choice((1, -1)) for x in d])) >= abs(obs) for _ in range(20000)) / 20000
    print(f'Last month minus {name} avg: mean abs-error gap {100*obs:+.2f}pp, t={tt:+.2f}, sign-flip p={p:.2f}, {name} better in {sum(x > 0 for x in d)}/{len(d)} months')
