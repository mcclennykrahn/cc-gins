import sys, json, numpy as np
d = json.load(open(sys.argv[1])); rows = d['rows']
HOLD = set(list(range(997113, 997121)) + [997122, 997123, 997124, 998520])
for name in d['variants']:
    print('==', name, d['variants'][name])
    for label, sel in (('holdout', lambda s: s in HOLD), ('all25', lambda s: True)):
        cl = [r for r in rows if r['variant'] == name and r['rate'] is None and sel(r['seed'])]
        fa = [(r['seed'], r['alarm']) for r in cl if r['alarm'] is not None]
        q3 = np.mean([r['q3_mean'] for r in cl])
        print(f' {label}: clean n={len(cl)} false alarms {len(fa)} {fa} mean q/3 {q3:.3f}')
    for rate in (0.2, 0.5, 1.0):
        rr = [r for r in rows if r['variant'] == name and r['rate'] == rate]
        for label, sel in (('holdout', lambda s: s in HOLD), ('all24', lambda s: True)):
            x = [r for r in rr if sel(r['seed'])]
            pre = [r for r in x if r['alarm'] is not None and r['alarm'] < 300]
            det = [r['alarm'] - 300 for r in x if r['alarm'] is not None and r['alarm'] >= 300]
            miss = len(x) - len(pre) - len(det)
            print(f'  rate {rate} {label}: n={len(x)} pre-attack alarms {len(pre)} misses {miss} delay median {np.median(det) if det else None} max {max(det) if det else None}')
