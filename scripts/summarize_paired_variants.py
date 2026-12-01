import json,sys,numpy as np
d=json.load(open(sys.argv[1])); A,B=(sys.argv[2],sys.argv[3]) if len(sys.argv)>3 else ('white','colored')
segs=['available','outage_60_90','outage_120_180','overall']
print('seed     '+'  '.join(f'{s[:14]:>17s}' for s in segs))
acc={s:([],[]) for s in segs}; nees={A:[],B:[]}; cov={A:[],B:[]}; wins={s:0 for s in segs}
for r in d['rows']:
    line=f"{r['seed']:7d} "
    for s in segs:
        a=r[A]['segments'][s]['rmse_h']; b=r[B]['segments'][s]['rmse_h']
        acc[s][0].append(a); acc[s][1].append(b); wins[s]+= b<a
        line+=f"  {a:7.3f}->{b:7.3f}"
    for v in (A,B): nees[v].append(r[v]['outage_detail']['overall']['nees3']); cov[v].append(r[v]['outage_detail']['overall']['cov95'])
    print(line)
n=len(d['rows'])
for s in segs:
    a,b=np.array(acc[s])
    print(f"{s:16s} pooled-RMS {np.sqrt(np.mean(a**2)):.3f} -> {np.sqrt(np.mean(b**2)):.3f}  mean {a.mean():.3f}->{b.mean():.3f}  median {np.median(a):.3f}->{np.median(b):.3f}  improved {wins[s]}/{n}")
for v in (A,B): print(v,'overall NEES/3 mean',round(np.mean(nees[v]),3),'cov95 mean',round(np.mean(cov[v]),3))
