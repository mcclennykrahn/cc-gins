"""Compare 997121 vs 998520 false-alarm mechanisms (base and a2). Dev seeds only."""
import sys, json, numpy as np, torch
sys.path.insert(0, '.')
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from scipy.spatial.transform import Rotation as Rot
from ccgins.geometry import so3_exp, so3_left_jacobian, skew
from ccgins.sim import G_NAV
from ccgins.filters import NavFilter

VARIANTS = {
    'base': {},
    'a2_infl2': {'guard_reseed_inflate': 2.0, 'guard_reseed_inflate_pos': True},
}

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

    recB = []
    recA = []
    reseeds = []
    orig = pl.dr_statistic
    orig_copy = NavFilter.copy
    orig_gnss = NavFilter.update_gnss
    box = {'t': None, 'after_stat': False}

    def wrap(fB, z, lever, Rm):
        out = orig(fB, z, lever, Rm)
        recB.append((box['t'], fB.R.copy(), fB.v.copy(), fB.p.copy(), fB.P[:9, :9].copy(),
                     fB.ba.copy(), float(np.ravel(out)[0])))
        box['after_stat'] = True
        return out

    def copy(self):
        G = orig_copy(self)
        if box['after_stat']:
            reseeds.append(float(box['t']) if box['t'] is not None else None)
        return G

    def update_gnss(self, z, lever, Rm, gate=None, force=False, robust_delta=None):
        info = orig_gnss(self, z, lever, Rm, gate=gate, force=force, robust_delta=robust_delta)
        recA.append((box['t'], self.R.copy(), self.v.copy(), self.p.copy(), self.P[:9, :9].copy(),
                     self.ba.copy(), float(info.nis), np.asarray(z, float).copy()))
        return info

    pl.dr_statistic = wrap
    NavFilter.copy = copy
    NavFilter.update_gnss = update_gnss

    c = dict(structure='guard_nhc_colored_armed', cusum_k=6., cusum_h=100.)
    cfg = replace(v2.cfg_of(c, seed), **VARIANTS[name])
    net = load('results/motionnet.pt'); sc = make_scenario(seed)
    idx = np.arange(WINDOW, len(sc.truth.t), 10)
    with torch.no_grad():
        mu, var = predict(net, sc.imu6(), idx)

    # stamp time by wrapping run's GNSS loop is hard; instead set box['t'] via a thin wrap of cusum? 
    # We inject times after the fact from log.gnss_t. Hook: wrap nothing else; recB/recA order follows GNSS epochs.
    # box['t'] stays None during the run; we fill from log afterwards.
    log = pl.run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, cfg, pred=(idx, mu, var))
    tr = sc.truth
    gnss_t = np.asarray(log.gnss_t, float)
    q = np.asarray(log.stat_q, float)
    g = np.asarray(log.stat_g, float)
    alarm = None if log.alarm_time is None else float(log.alarm_time)

    # Align recB with gnss_t (one per valid GNSS used by the monitor)
    assert len(recB) == len(gnss_t), (len(recB), len(gnss_t))
    # recA is one per attempted A GNSS update (same valid epochs if use=True)
    # reseeds were recorded with box['t'] None; recover by comparing B to A at next epoch? 
    # Better: detect reseeds from B state jumping toward A of the previous epoch.
    # We'll recompute reseeds: after epoch j (A updated, maybe reseed), B at epoch j+1
    # starts from inflated A_j if reseeded.

    rows = []
    # GNSS along-track error vs truth (measurement, not residual)
    zg = sc.gnss.pos  # may include invalid rows
    valid = np.asarray(sc.gnss.valid, bool) if hasattr(sc.gnss, 'valid') else np.ones(len(sc.gnss.t), bool)
    # Build per-epoch rows for B and A
    A_by_t = {}
    for item in recA:
        t = None  # filled below
    # recA length should match recB if every monitor epoch also updated A
    # If lengths differ, match by order after assigning times from gnss_t for recB,
    # and for recA use the same if equal.
    n = len(recB)
    if len(recA) != n:
        # still proceed with min
        pass

    for j in range(n):
        t = float(gnss_t[j])
        gi = int(np.argmin(np.abs(tr.t - t)))
        Rt, vt, pt = tr.R[gi], tr.v[gi], tr.p[gi]
        u = float(tr.v_body[gi, 0]) if hasattr(tr, 'v_body') else float(np.linalg.norm(vt))
        # accel along body x from truth
        if gi + 1 < len(tr.t):
            a_long = float((Rt.T @ (tr.v[min(gi+10, len(tr.t)-1)] - vt))[0] / max(tr.t[min(gi+10, len(tr.t)-1)] - t, 1e-6))
        else:
            a_long = 0.0
        _, Rh, vh, ph, P, ba, qB = recB[j]
        phi, xi = _xi(Rh, vh, ph, Rt, vt, pt)
        n9 = float(xi @ np.linalg.solve(P, xi))
        n_att = float(xi[:3] @ np.linalg.solve(P[:3, :3], xi[:3]))
        n_vel = float(xi[3:6] @ np.linalg.solve(P[3:6, 3:6], xi[3:6]))
        dv_b = Rt.T @ (vh - vt)
        dpit = float(np.degrees(np.arcsin(np.clip(Rh[2, 0], -1, 1)) - np.arcsin(np.clip(Rt[2, 0], -1, 1))))
        dba_b = Rt.T @ (ba - sc.imu.accel_bias[gi])
        # GNSS along-track position error (measured - truth, body of truth)
        # find GNSS sample
        gj = int(np.argmin(np.abs(sc.gnss.t - t)))
        e_gnss_b = Rt.T @ (sc.gnss.pos[gj] - pt)
        row = dict(t=t, u=u, a_long=a_long,
                   B_dv_along=float(dv_b[0]), B_n_att=n_att, B_n_vel=n_vel, B_n9=n9,
                   B_dpit=dpit, B_dba_along=float(dba_b[0]),
                   B_sig_v=float(np.sqrt(max(np.diag(P)[3], 0))),
                   q3=float(q[j] / 3.0) if j < len(q) else float(qB / 3.0),
                   g=float(g[j]) if j < len(g) else None,
                   gnss_along=float(e_gnss_b[0]), gnss_horiz=float(np.linalg.norm((sc.gnss.pos[gj] - pt)[:2]) if False else np.linalg.norm(sc.gnss.pos[gj][:2] - pt[:2])))
        if j < len(recA):
            _, Rha, vha, pha, Pa, baa, nis, z = recA[j]
            phia, xia = _xi(Rha, vha, pha, Rt, vt, pt)
            row.update(
                A_dv_along=float((Rt.T @ (vha - vt))[0]),
                A_n_att=float(xia[:3] @ np.linalg.solve(Pa[:3, :3], xia[:3])),
                A_n_vel=float(xia[3:6] @ np.linalg.solve(Pa[3:6, 3:6], xia[3:6])),
                A_n9=float(xia @ np.linalg.solve(Pa, xia)),
                A_dpit=float(np.degrees(np.arcsin(np.clip(Rha[2, 0], -1, 1)) - np.arcsin(np.clip(Rt[2, 0], -1, 1)))),
                A_nis=float(nis),
                A_sig_v=float(np.sqrt(max(np.diag(Pa)[3], 0))),
            )
        rows.append(row)

    # Detect reseeds: B's position/vel snap to A's previous epoch (after A update).
    reseed_t = []
    for j in range(1, n):
        # B_j just after a possible reseed at t_{j-1} plus 1 s of DR
        # A jump indicator: ||B.p[j] - A.p[j-1]|| small relative to previous B error? 
        # Simpler: P of B increases (inflation) and p is close to A's previous p.
        if j-1 >= len(recA):
            break
        _, _, _, pB, PB, _, _ = recB[j]
        _, _, _, pA, PA, _, _, _ = recA[j-1]
        _, _, _, pB0, PB0, _, _ = recB[j-1]
        dist = float(np.linalg.norm(pB - pA))
        # After 1s of DR, position should be within a few metres of A's last p if just copied
        # and P often jumps up under a2 (c=2). Also t spacing of 30 s typically.
        dt = rows[j]['t'] - rows[j-1]['t']
        if dist < 5.0 and (rows[j]['t'] - (reseed_t[-1] if reseed_t else rows[0]['t'] - 30)) >= 29.0:
            # also require that B moved a lot toward A vs previous B
            if float(np.linalg.norm(pB0 - pA)) > dist or abs(np.trace(PB) - np.trace(PB0)) > 0:
                reseed_t.append(rows[j-1]['t'])  # reseed happens after A update at t_{j-1}

    print(seed, name, 'alarm', alarm, 'reseeds', reseed_t, flush=True)
    return dict(seed=seed, variant=name, alarm=alarm, reseeds=reseed_t, rows=rows)

if __name__ == '__main__':
    jobs = [(s, v) for s in (997121, 998520) for v in VARIANTS]
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(job, jobs))
    json.dump(res, open(sys.argv[1], 'w'))
