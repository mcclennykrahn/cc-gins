import json,sys,numpy as np
d=json.load(open(sys.argv[1])); A,B=sys.argv[2],sys.argv[3]
segs=['available','outage_60_90','outage_120_180','overall']
rows=d['rows']; n=len(rows)
sc=[r for r in rows if r[A].get('scorable') and r[B].get('scorable')]
st=[r[B]['startup'] for r in rows]
print('n',n,'scorable both',len(sc),'B status',{s:sum(1 for x in st if x.get('status')==s) for s in set(x.get('status') for x in st)})
print('B init times',sorted(round(x['t'],0) for x in st if x.get('t') is not None))
if '-v' in sys.argv:
    for r in sc: print(r['seed'],'  '.join(f"{r[A]['segments'][s]['rmse_h']:.3f}->{r[B]['segments'][s]['rmse_h']:.3f}" for s in segs))
for s in segs:
    a=np.array([r[A]['segments'][s]['rmse_h'] for r in sc]); b=np.array([r[B]['segments'][s]['rmse_h'] for r in sc])
    print(f"{s:16s} pooled {np.sqrt(np.mean(a**2)):.3f}->{np.sqrt(np.mean(b**2)):.3f} median {np.median(a):.3f}->{np.median(b):.3f} improved {(b<a).sum()}/{len(sc)}")
for v in (A,B):
    print(v,'NEES/3',round(np.mean([r[v]['outage_detail']['overall']['nees3'] for r in sc]),3),'cov95',round(np.mean([r[v]['outage_detail']['overall']['cov95'] for r in sc]),3))
    for g in ['outage_60_90','outage_120_180']:
        print('  ',g,'along/cross pooled',round(float(np.sqrt(np.mean([r[v]['outage_detail'][g]['along_rmse']**2 for r in sc]))),3),round(float(np.sqrt(np.mean([r[v]['outage_detail'][g]['cross_rmse']**2 for r in sc]))),3))
