"""Diagnostic (not an evaluator): per-epoch guard statistic q split into block NEES of the
DR guard B vs truth. Usage: diagnose_detection_guard_blocks.py SEED '{config overrides}'.
Used only on validation seeds 500-503 before selection, and on seed 902 after the v1 test.
"""
import os, sys, json, numpy as np
sys.path.insert(0, '.'); sys.path.insert(0, 'scripts')
import torch; torch.set_num_threads(1)
import ccgins.pipeline as P
from ccgins.learning import load, predict, WINDOW
from ccgins.scenarios import make_scenario
from audit_joint_consistency import invariant_error
rec = []
orig = P.dr_statistic
def patched(fB, z, lever, Rm):
    q = orig(fB, z, lever, Rm)
    h, H = fB.gnss_model(lever)
    rec.append(dict(q=q, z=np.array(z), h=h, HPH=H @ fB.P @ H.T, Rm=np.array(Rm), R=fB.R.copy(), v=fB.v.copy(), p=fB.p.copy(),
                    b=np.r_[fB.bg, fB.ba], P=fB.P[:15, :15].copy()))
    return q
P.dr_statistic = patched
seed = int(sys.argv[1]); kw = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
BASE = dict(filter='inekf', pseudo='hybrid', corr_scale=(38.02,61.09,39.1), aci=True, aci_gamma=.05, aci_window=100,
            hybrid_max_kappa=10., hybrid_bias_z=4., hybrid_bias_latch=True, monitor='dual', dr_reset_period=30., recovery_epochs=0,
            cusum_k=3., cusum_h=1e12, gnss_colored=True); BASE.update(kw)
sc = make_scenario(seed); tr = sc.truth
pred = None
if BASE['pseudo'] == 'hybrid':
    net = load('results/motionnet.pt'); idx = np.arange(WINDOW, len(tr.t), 10)
    with torch.no_grad(): mu, var = predict(net, sc.imu6(), idx)
    pred = (idx, mu, var)
log = P.run(tr, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, P.Config(init_seed=seed, **BASE), pred=pred)
gz = np.asarray(sc.gnss.pos)
gt = np.asarray(sc.gnss.t)
out = []
for r in rec:
    j = int(np.argmin(np.linalg.norm(gz - r['z'], axis=1)))
    t = gt[j]; k = int(sc.gnss.idx[j])
    Rt = tr.R[k]; bt = np.r_[sc.imu.gyro_bias[k], sc.imu.accel_bias[k]]
    e = invariant_error(r['R'], r['v'], r['p'], r['b'], Rt, tr.v[k], tr.p[k], bt)
    Pc = r['P']
    nees = lambda s: float(e[s] @ np.linalg.solve(Pc[s, s], e[s]))
    out.append(dict(t=float(t), q=r['q'], att=nees(slice(0,3)), vel=nees(slice(3,6)), pos=nees(slice(6,9)),
                    bg=nees(slice(9,12)), ba=nees(slice(12,15)), core=nees(slice(0,15)),
                    yaw_err_deg=float(np.degrees(e[2])), yaw_sig_deg=float(np.degrees(np.sqrt(Pc[2,2])))))
json.dump(out, open(os.environ.get('OUT', f'/tmp/guard_blocks_{seed}.json'), 'w'))
import collections
for o in out:
    if 30 <= o["t"] <= 80 and int(o["t"]) % 3 == 0:
        print('%.0f q %.1f | att %.1f vel %.1f pos %.1f bg %.1f ba %.1f core/15 %.2f | yaw err %.2f sig %.2f deg' % (
            o['t'], o['q'], o['att'], o['vel'], o['pos'], o['bg'], o['ba'], o['core']/15, o['yaw_err_deg'], o['yaw_sig_deg']))
for key in ['att', 'vel', 'pos', 'bg', 'ba', 'core']:
    a = np.array([o[key] for o in out if o['t'] > 30]); print(key, 'mean NEES/dim %.2f' % (a.mean() / (15 if key == 'core' else 3)))
