"""Apply the pre-registered selection rule to calibration output -> selected.json"""
import sys, json, numpy as np
res = sum((json.load(open(f)) for f in sys.argv[1].split(',')), []); out = {}; table = []
GRID = {'a_reseed_inflate': 'guard_reseed_inflate', 'b_leak_q': 'guard_pitch_leak_deg', 'c_reseed_vel_sigma': 'guard_reseed_vel_sigma', 'a2_reseed_inflate_all': 'guard_reseed_inflate'}
IDENT = {'a_reseed_inflate': 1.0, 'b_leak_q': None, 'c_reseed_vel_sigma': 0.0, 'a2_reseed_inflate_all': 1.0}
for k, flag in GRID.items():
    vals = []
    if not any(r['kind'] == k for r in res): continue
    for r in res:
        if r['kind'] == k and r['val'] not in vals: vals.append(r['val'])
    chosen = None
    for v in vals:
        n = np.concatenate([r['nees9'] for r in res if r['kind'] == k and r['val'] == v])
        f99 = float(np.mean(n > 21.67)); f999 = float(np.mean(n > 27.88))
        al = sum(r['alarm'] is not None for r in res if r['kind'] == k and r['val'] == v)
        ok = f99 <= 0.01 and f999 <= 0.001
        table.append(dict(kind=k, val=v, n=len(n), mean=float(n.mean()), p99=float(np.percentile(n, 99)), f_gt_21_67=f99, f_gt_27_88=f999, ok=ok, cal_clean_alarms=al))
        if ok and chosen is None: chosen = v
    out[k] = dict(flag=flag, selected=chosen if chosen is not None else vals[-1], satisfied=chosen is not None)
    print(k, out[k])
for t in table: print(t)
json.dump(dict(selected=out, table=table), open(sys.argv[2], 'w'), indent=1)
