import json
from pathlib import Path
import numpy as np
root = Path(__file__).resolve().parents[1]
report = json.loads((root/'scale.json').read_text())
checks = []
for row in report['rows']:
    seed, arm = row['seed'], row['arm']
    z = np.load(root/f'traces_{seed}.npz')
    t,e = z[arm][:,0],z[arm][:,1:]
    P = z[arm+'_P']
    assert P.shape == (len(t),3,3)
    assert np.isfinite(P).all()
    np.linalg.cholesky(P)
    masks = {'outage_60_90': (t>=60-1e-9)&(t<90-1e-9),
             'outage_120_180': (t>=120-1e-9)&(t<180-1e-9)}
    masks['overall'] = t>=30-1e-9
    masks['available'] = masks['overall']&~(masks['outage_60_90']|masks['outage_120_180'])
    for name, mask in masks.items():
        h = np.sqrt(np.mean(np.sum(e[mask,:2]**2,axis=1)))
        v = np.sqrt(np.mean(e[mask,2]**2))
        np.testing.assert_allclose([h,v], [row['segments'][name]['rmse_h'],row['segments'][name]['rmse_v']],rtol=1e-12)
        eh,Ph = e[mask,:2],P[mask,:2,:2]
        nees = np.einsum('ni,ni->n',eh,np.linalg.solve(Ph,eh[...,None])[...,0])
        cov = float(np.mean(nees<=5.991464547107979))
        np.testing.assert_allclose(cov,row['consistency'][name]['coverage95_h'],atol=1e-12)
    a,b = z['uncalibrated_sensor'],z['marginal_variance_sensor']
    np.testing.assert_array_equal(a[:,:2],b[:,:2])
    np.testing.assert_array_equal(a,z['scale_state_sensor'])
    np.testing.assert_allclose(b[:,2],np.hypot(a[:,2],.01*np.abs(a[:,1])),rtol=1e-14)
    checks.append({'seed':seed,'arm':arm,'segment_rmse_recomputed':True,'coverage_recomputed':True,'P_shape_spd':True,'paired_measurements':True})
(root/'reviews/verification.json').write_text(json.dumps({'status':'PASS','rows':checks},indent=2)+'\n')
print(f'PASS: {len(checks)} arms, four segment summaries each; paired sensor streams and covariance checks')
