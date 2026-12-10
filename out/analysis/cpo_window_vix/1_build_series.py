import json, math, os, statistics as st, sys
D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
MON = ['April','May','June','July','August','September','October','November','December','January','February','March']
def cal(pk):                      # 'FY 2026 April' -> (2025, 4)
    fy, mon = int(pk[3:7]), pk[8:]
    i = MON.index(mon); y = fy - 1 if i < 9 else fy
    return y, (i + 3) % 12 + 1
rows = json.load(open(f'{D}/cpo_monthly_run_8bcc26ae.json'))
for r in rows: r['ym'] = cal(r['m'])
# pre-Oct-24 months rebuilt with the engine formula (staged seed facts): share x mkt / (total orders x quarterly F&O %)
extra = {(2024,6): (0.207, 12919123317, 168.01, 348/462), (2024,8): (0.207, 15149811681, 161.18, 349/489),
         (2024,9): (0.207, 15582310151, 156.68, 349/489)}
for ym, (sh, mkt, tot, pct) in extra.items():
    rows.append({'ym': ym, 'cpo': sh*mkt/1e6/(tot*pct), 'share': sh, 'mkt': mkt, 'fo_orders': tot*pct, 'fo_pct_reg': 'actual', 'rebuilt': True})
rows.sort(key=lambda r: r['ym'])
vix = json.load(open(f'{D}/india_vix_history.json'))['daily']
vm = {}
for d, v in vix:
    vm.setdefault((int(d[:4]), int(d[5:7])), []).append(v)
for r in rows:
    vs = vm.get(r['ym']); r['vix'] = st.mean(vs) if vs else None
    r['vix_end'] = vs[-1] if vs else None
json.dump(rows, open(f'{D}/series.json','w'), indent=0)
print('month    CPO    VIX   mkt(Mn/month)  fo_pct')
for r in rows:
    print(f"{r['ym'][0]}-{r['ym'][1]:02d}  {r['cpo']:6.2f}  {r['vix']:5.2f}  {r['mkt']/1e6:9.0f}  {r['fo_pct_reg']}{' (rebuilt)' if r.get('rebuilt') else ''}")
