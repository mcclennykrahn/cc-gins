"""High-rate diagnosis of 997121 post-accel along-track growth (dev seeds only)."""
import sys, json, numpy as np, torch
sys.path.insert(0, '.')
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from scipy.spatial.transform import Rotation as Rot
from ccgins.geometry import so3_exp, so3_left_jacobian, skew
from ccgins.sim import G_NAV
from ccgins.filters import NavFilter

SEEDS = (997121, 998520, 997101)
VARIANTS = {
    'base': {},
    'zupt': {'zupt': True},
}

def _pit(R):
    return float(np.degrees(np.arcsin(np.clip(R[2, 0], -1, 1))))

def _xi(Rh, vh, ph, Rt, vt, pt):
    phi = Rot.from_matrix(Rt @ Rh.T).as_rotvec()
    dR = so3_exp(phi)
    Ji = np.linalg.inv(so3_left_jacobian(phi))
    return phi, np.r_[phi, Ji @ (vt - dR @ vh), Ji @ (pt - dR @ ph)]

def job(args):
    seed, name = args
    import importlib.util
    spec = importlib.util.spec_from_file_location('v2', 'results/cc_scheme_audit/detection_guard_v2/evaluate.py')
    v2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v2)
    from ccgins.learning import load, predict, WINDOW
    import ccgins.pipeline as pl
    from ccgins.scenarios import make_scenario
    torch.set_num_threads(1)

    recB_1hz, recA_1hz, rec_nhc, rec_10hz = [], [], [], []
    step = {'k': 0, 't': 0.0}
    orig_stat = pl.dr_statistic
    orig_copy = NavFilter.copy
    orig_gnss = NavFilter.update_gnss
    orig_zupt = pl.zupt_update
    zupt_events = []

    def wrap_stat(fB, z, lever, Rm):
        out = orig_stat(fB, z, lever, Rm)
        recB_1hz.append((step['t'], fB.R.copy(), fB.v.copy(), fB.p.copy(), fB.P[:9,:9].copy(),
                         fB.ba.copy(), fB.bg.copy(), float(np.ravel(out)[0])))
        return out

    def wrap_zupt(nav, sigma=0.01, gate=None, force=False):
        info = orig_zupt(nav, sigma, gate=gate, force=force)
        zupt_events.append((float(step['t']), bool(info.accepted), float(info.nis), id(nav)))
        return info

    def copy(self):
        B = orig_copy(self)
        bid = id(B)
        orig_p, orig_u = B.propagate, B.update
        def propagate(gyro_m, accel_m, dt):
            orig_p(gyro_m, accel_m, dt)
            step['k'] += 1
            step['t'] += dt
            # 10 Hz
            if step['k'] % 10 == 0:
                rec_10hz.append((step['t'], B.R.copy(), B.v.copy(), B.p.copy(), B.ba.copy(), B.bg.copy(),
                                 float((B.R.T @ (B.v - getattr(propagate, 'v0', B.v)))[0]) if False else 0.0))
            propagate.v0 = B.v.copy()
        def update(r, H, Rm, gate=None, force=False):
            r = np.asarray(r, float).reshape(-1)
            info = orig_u(r, H, Rm, gate=gate, force=force)
            if r.size == 2:
                rec_nhc.append((step['t'], float(info.nis), float(r[0]), float(r[1]), bool(info.accepted)))
            return info
        B.propagate, B.update = propagate, update
        return B

    def update_gnss(self, z, lever, Rm, gate=None, force=False, robust_delta=None):
        info = orig_gnss(self, z, lever, Rm, gate=gate, force=force, robust_delta=robust_delta)
        recA_1hz.append((step['t'], self.R.copy(), self.v.copy(), self.p.copy(), self.P[:9,:9].copy(),
                         self.ba.copy(), self.bg.copy(), float(info.nis)))
        return info

    pl.dr_statistic = wrap_stat
    pl.zupt_update = wrap_zupt
    NavFilter.copy = copy
    NavFilter.update_gnss = update_gnss

    c = dict(structure='guard_nhc_colored_armed', cusum_k=6., cusum_h=100.)
    cfg = replace(v2.cfg_of(c, seed), **VARIANTS[name])
    net = load('results/motionnet.pt'); sc = make_scenario(seed)
    idx = np.arange(WINDOW, len(sc.truth.t), 10)
    with torch.no_grad():
        mu, var = predict(net, sc.imu6(), idx)
    log = pl.run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, cfg, pred=(idx, mu, var))
    tr = sc.truth
    alarm = None if log.alarm_time is None else float(log.alarm_time)
    g = np.asarray(log.stat_g, float)
    q = np.asarray(log.stat_q, float)
    gnss_t = np.asarray(log.gnss_t, float)
    motion = log.extra.get('motion') if hasattr(log, 'extra') and log.extra else None
    # Log is a dataclass; motion may be on log
    zupt_times = []
    zupt_acc = zupt_att = None
    if hasattr(log, 'motion') and log.motion is not None:
        zupt_times = [float(x) for x in log.motion.get('zupt_times', [])]
        zupt_acc = int(log.motion.get('zupt_accepted', 0))
        zupt_att = int(log.motion.get('zupt_attempted', 0))

    def pack_row(t, Rh, vh, ph, P, ba, bg, extra=None):
        gi = int(np.argmin(np.abs(tr.t - t)))
        Rt, vt, pt = tr.R[gi], tr.v[gi], tr.p[gi]
        phi, xi = _xi(Rh, vh, ph, Rt, vt, pt)
        dba = ba - sc.imu.accel_bias[gi]
        dbg = bg - sc.imu.gyro_bias[gi]
        dv_b = Rt.T @ (vh - vt)
        dba_b = Rt.T @ dba
        dbg_b = Rt.T @ dbg if False else (Rh.T @ dbg)  # gyro bias in estimated body
        n_vel = float(xi[3:6] @ np.linalg.solve(P[3:6, 3:6], xi[3:6])) if P is not None else None
        n_att = float(xi[:3] @ np.linalg.solve(P[:3, :3], xi[:3])) if P is not None else None
        u = float(tr.v_body[gi, 0])
        a = float((Rt.T @ ((tr.v[min(gi+10, len(tr.t)-1)] - vt)))[0] / max(tr.t[min(gi+10, len(tr.t)-1)] - t, 1e-6))
        row = dict(t=float(t), u=u, a_long=a, h=float(pt[2]),
                   pit_t=_pit(Rt), pit_h=_pit(Rh), dpit=_pit(Rh)-_pit(Rt),
                   dv_along=float(dv_b[0]), dba_along=float(dba_b[0]),
                   dba_mg=float(dba_b[0]/9.81*1e3),
                   dbg_y_dph=float(dbg[1]*180/np.pi*3600),  # body-y gyro ~ pitch rate, in deg/h
                   dbg_body=(Rh.T @ dbg).tolist(),
                   n_vel=n_vel, n_att=n_att,
                   fx=float(tr.accel[gi, 0]),
                   leak=float(G_NAV[2] * np.radians(_pit(Rh)-_pit(Rt))) )  # g*δθ approx (g is -down? G_NAV)
        if extra:
            row.update(extra)
        return row

    # G_NAV direction: check sign later; store raw g*sin(δθ) as well
    rowsB, rowsA = [], []
    for j, item in enumerate(recB_1hz):
        t, Rh, vh, ph, P, ba, bg, qB = item
        # prefer log.gnss_t alignment
        if j < len(gnss_t):
            t = float(gnss_t[j])
        extra = dict(q3=float(q[j]/3) if j < len(q) else qB/3,
                     g=float(g[j]) if j < len(g) else None)
        rowsB.append(pack_row(t, Rh, vh, ph, P, ba, bg, extra))
    for item in recA_1hz:
        t, Rh, vh, ph, P, ba, bg, nis = item
        rowsA.append(pack_row(t, Rh, vh, ph, P, ba, bg, dict(nis=nis)))

    # 10 Hz B: no P
    rows10 = []
    for t, Rh, vh, ph, ba, bg, _ in rec_10hz:
        if t < 350 or t > 500:
            continue
        gi = int(np.argmin(np.abs(tr.t - t)))
        Rt, vt = tr.R[gi], tr.v[gi]
        dv_b = Rt.T @ (vh - vt)
        dba_b = Rt.T @ (ba - sc.imu.accel_bias[gi])
        rows10.append(dict(t=float(t), u=float(tr.v_body[gi,0]),
                           pit_t=_pit(Rt), dpit=_pit(Rh)-_pit(Rt),
                           dv_along=float(dv_b[0]), dba_along=float(dba_b[0]),
                           dbg_y_dph=float((Rh.T @ (bg - sc.imu.gyro_bias[gi]))[1]*180/np.pi*3600)))

    nhc = [dict(t=float(t), nis=nis, r_lat=r0, r_vert=r1, ok=ok) for t,nis,r0,r1,ok in rec_nhc if 350 <= t <= 500]
    print(seed, name, 'alarm', alarm, 'zupt_acc', zupt_acc, 'zupt_att', zupt_att,
          'zupt_times_in_win', [t for t in zupt_times if 400 <= t <= 430],
          'nhc', len(nhc), 'B', len(rowsB), flush=True)
    return dict(seed=seed, variant=name, alarm=alarm,
                zupt_accepted=zupt_acc, zupt_attempted=zupt_att,
                zupt_times=zupt_times, rowsB=rowsB, rowsA=rowsA, rows10=rows10, nhc=nhc)

if __name__ == '__main__':
    jobs = [(s, v) for s in SEEDS for v in VARIANTS]
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(job, jobs))
    json.dump(res, open(sys.argv[1], 'w'))
