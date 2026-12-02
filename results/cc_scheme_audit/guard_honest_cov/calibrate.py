"""Calibration of guard-covariance candidates (protocol.json). Clean runs on calibration seeds only.
Records B's right-invariant joint 9-dim NEES at each GNSS epoch t>=30 s. Selection uses only NEES."""
import sys, json, numpy as np, torch
sys.path.insert(0, '.')
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from scipy.spatial.transform import Rotation as Rot
from ccgins.geometry import so3_exp, so3_left_jacobian

CAL = list(range(997101, 997113)) + [997121]
GRID = {
    'a_reseed_inflate': ('guard_reseed_inflate', [1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 9.0]),
    'b_leak_q': ('guard_pitch_leak_deg', [None, 0.1, 0.2, 0.4, 0.8, 1.6, 3.2]),
    'c_reseed_vel_sigma': ('guard_reseed_vel_sigma', [0.0, 0.05, 0.1, 0.2, 0.3, 0.5]),
    # amendment_1 (added after the first calibration, before any holdout run)
    'a2_reseed_inflate_all': ('guard_reseed_inflate', [1.0, 1.1, 1.25, 1.5, 2.0, 3.0]),
}

def job(args):
    kind, val, seed = args
    import importlib.util
    spec = importlib.util.spec_from_file_location('v2', 'results/cc_scheme_audit/detection_guard_v2/evaluate.py')
    v2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v2)
    from ccgins.learning import load, predict, WINDOW
    import ccgins.pipeline as pl
    from ccgins.scenarios import make_scenario
    torch.set_num_threads(1)
    rec = []; orig = pl.dr_statistic
    def wrap(fB, z, lever, Rm):
        out = orig(fB, z, lever, Rm)
        rec.append((fB.R.copy(), fB.v.copy(), fB.p.copy(), fB.P[:9, :9].copy()))
        return out
    pl.dr_statistic = wrap
    c = dict(structure='guard_nhc_colored_armed', cusum_k=6., cusum_h=100.)
    cfg = v2.cfg_of(c, seed)
    if kind != 'base':
        cfg = replace(cfg, **{GRID[kind][0]: val})
        if kind == 'a2_reseed_inflate_all': cfg = replace(cfg, guard_reseed_inflate_pos=True)
    net = load('results/motionnet.pt'); sc = make_scenario(seed)
    idx = np.arange(WINDOW, len(sc.truth.t), 10)
    with torch.no_grad(): mu, var = predict(net, sc.imu6(), idx)
    log = pl.run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, cfg, pred=(idx, mu, var))
    tr = sc.truth; n9 = []
    for j, (Rh, vh, ph, P) in enumerate(rec):
        t = float(log.gnss_t[j])
        if t < 30: continue
        gi = int(np.argmin(abs(tr.t - t)))
        phi = Rot.from_matrix(tr.R[gi] @ Rh.T).as_rotvec(); dR = so3_exp(phi); Ji = np.linalg.inv(so3_left_jacobian(phi))
        xi = np.r_[phi, Ji @ (tr.v[gi] - dR @ vh), Ji @ (tr.p[gi] - dR @ ph)]
        n9.append(float(xi @ np.linalg.solve(P, xi)))
    print(kind, val, seed, 'alarm', log.alarm_time, flush=True)
    return dict(kind=kind, val=val, seed=seed, nees9=n9, alarm=None if log.alarm_time is None else float(log.alarm_time))

if __name__ == '__main__':
    only = sys.argv[2:]  # optional subset of kinds
    jobs = [('base', None, s) for s in CAL] if not only else []
    for k, (_, vals) in GRID.items():
        if only and k not in only: continue
        jobs += [(k, v, s) for v in vals for s in CAL]
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(job, jobs))
    json.dump(res, open(sys.argv[1], 'w'))
