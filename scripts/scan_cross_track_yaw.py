import sys, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, '.'); sys.path.insert(0, 'scripts')
from ccgins.cli import _build_inputs, _filter_config, _wheel_input, load_config
from ccgins.pipeline import run
from audit_along_track import decompose
CFG = sys.argv[1]
def one(seed):
    raw = load_config(CFG)
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    log = run(truth, imu, gnss, spec, gs, _filter_config(raw), odometry=_wheel_input(raw, truth, seed), log_covariance=True)
    idx = np.round((log.t - truth.t[0]) / truth.dt).astype(int)
    err = log.p_est - truth.p[idx]; al, cr = decompose(err[:, :2], truth.R[idx])
    Rl = log.extra['rotation_est']; cov = np.asarray(log.extra['covariance'])
    out = []
    for s, d in gs.outages:
        i0 = int(np.flatnonzero(np.isclose(log.t, s))[0]); k0 = idx[i0]
        dy = float(np.angle(np.exp(1j*(np.arctan2(Rl[i0][1,0], Rl[i0][0,0]) - np.arctan2(truth.R[k0][1,0], truth.R[k0][0,0])))))
        m = (log.t >= s) & (log.t < s + d)
        # cross-track predicted from entry yaw error alone: -sin(dyaw) * distance travelled
        dist = np.cumsum(np.r_[0, np.linalg.norm(np.diff(truth.p[idx[m]][:, :2], axis=0), axis=1)])
        pred = np.sin(dy) * dist
        ks = np.arange(0, k0 + 1)
        moving = truth.v_body[ks, 0] > 1.0
        last_still = ks[~moving][-1] if (~moving).any() else -1
        out.append(dict(seed=seed, outage=s, yaw_err_deg=np.degrees(dy), yaw_sig_deg=float(np.degrees(np.sqrt(cov[i0][2, 2]))),
                        moving_s_before=(k0 - last_still) * truth.dt, cross=float(np.sqrt(np.mean(cr[m]**2))),
                        cross_pred_yaw=float(np.sqrt(np.mean(pred**2))), along=float(np.sqrt(np.mean(al[m]**2)))))
    return out
seeds = [int(x) for x in sys.argv[3:]]
with ProcessPoolExecutor(8) as ex:
    rows = [r for rr in ex.map(one, seeds) for r in rr]
json.dump(rows, open(sys.argv[2], 'w'), indent=1)
for r in sorted(rows, key=lambda r: -r['cross'])[:12]:
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})
c = np.array([r['cross'] for r in rows]); p = np.array([r['cross_pred_yaw'] for r in rows])
z = np.array([r['yaw_err_deg']/r['yaw_sig_deg'] for r in rows])
print('pooled cross', np.sqrt(np.mean(c**2)), 'corr(cross, yaw-pred)', np.corrcoef(c, p)[0, 1], 'yaw z rms', np.sqrt(np.mean(z**2)))
