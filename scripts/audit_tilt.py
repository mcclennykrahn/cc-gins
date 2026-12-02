"""Frozen pitch-excitation diagnostic and colored-GNSS local information.

Changed terrain/trajectory is a scenario intervention, never a production gain.
Information assumes constant biases and independent nominal NHC residuals; it is
an optimistic local sensitivity diagnostic, not a posterior covariance forecast.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.filters import ESKF
from ccgins.geometry import so3_exp, so3_log
from ccgins.learning import WINDOW
from ccgins.sim import G_NAV, simulate_gnss
from scripts.audit_maneuver import experiment
from scripts.audit_observability import bias_spectrum, discrete_tangent


def excite(truth):
    """Two windowed body-y pitch cycles of <=0.08 rad during 90–120s.

    Preserve body velocity including slip/heave; reconstruct navigation velocity,
    position and ideal IMU inputs under the same flat discrete mechanization.
    The changed route includes height changes and is not a flat-road sensor aid.
    """
    x = np.clip((truth.t - 90.) / 30., 0., 1.)
    angle = .08 * np.sin(np.pi*x)**4 * np.sin(4*np.pi*x)
    angle[(truth.t <= 90.) | (truth.t >= 120.)] = 0.
    R = np.stack([r @ so3_exp([0., a, 0.]) for r, a in zip(truth.R, angle)])
    v = np.einsum('nij,nj->ni', R, truth.v_body)
    p = np.empty_like(truth.p)
    p[0] = truth.p[0]
    p[1:] = p[0] + np.cumsum((v[:-1]+v[1:]) * (.5*truth.dt), axis=0)
    accel = np.empty_like(truth.accel)
    accel[:-1] = np.einsum('nji,nj->ni', R[:-1], np.diff(v, axis=0)/truth.dt-G_NAV)
    gyro = np.empty_like(truth.gyro)
    gyro[:-1] = np.stack([so3_log(r.T @ s)/truth.dt for r, s in zip(R[:-1], R[1:])])
    gyro[-1], accel[-1] = gyro[-2], accel[-2]
    return replace(truth, R=R, v=v, p=p, gyro=gyro, accel=accel)


def whiten_gnss(design, times, sigmas, mp_sigma, mp_tau):
    """Marginalize stationary colored receiver error, retaining temporal covariance.

    Each design block is 3xN in ENU. Stationary multipath is conservative versus
    the simulator's zero multipath at its first fix; no information uses a prior.
    """
    times, sigmas = np.asarray(times), np.asarray(sigmas)
    temporal = mp_sigma**2 * np.exp(-np.abs(times[:, None]-times[None, :])/mp_tau)
    blocks = np.asarray(design)
    return np.vstack([np.linalg.solve(np.linalg.cholesky(
        temporal + np.eye(len(times))*sigma**2), blocks[:, axis, :])
        for axis, sigma in enumerate(sigmas)])


def information(truth, gnss, spec, gs, cfg, start=90., end=120.):
    """Noise-whitened 15-state finite-horizon design in standardized SI coordinates."""
    first, stop = np.searchsorted(truth.t, [start, end])
    scales = np.r_[np.full(3, np.deg2rad(1.)), np.ones(6),
                   np.full(3, np.deg2rad(spec.gyro_bias_sigma)/3600.),
                   np.full(3, spec.accel_bias_sigma*1e-3*9.81)]
    transition = np.diag(scales)
    f = ESKF(truth.R[first], truth.v[first], truth.p[first], np.eye(15), None)
    fixes = set(gnss.idx[gnss.valid])
    gh, times, nh = [], [], []
    for k in range(first, stop):
        if k > first:
            transition = discrete_tangent(truth.R[k-1], truth.gyro[k-1],
                                           truth.accel[k-1], truth.dt) @ transition
        f.R, f.v, f.p = truth.R[k], truth.v[k], truth.p[k]
        if k in fixes:
            gh.append(f.gnss_model(gs.lever_arm)[1] @ transition)
            times.append(truth.t[k])
        if k >= WINDOW and k % cfg.pseudo_every == 0:
            nh.append((f.body_vel_model((1, 2))[1] @ transition)
                      / np.sqrt(cfg.nhc_variances())[:, None])
    design = np.vstack([whiten_gnss(gh, times, gnss.sigma, gs.mp_sigma, gs.mp_tau), *nh])
    # Profile every other coordinate to isolate pitch/forward-bias ambiguity.
    target = [1, 12]
    nuisance = np.delete(design, target, axis=1)
    u, s, _ = np.linalg.svd(nuisance, full_matrices=False)
    q = u[:, s > s[0]*max(nuisance.shape)*np.finfo(float).eps]
    pair = design[:, target] - q @ (q.T @ design[:, target])
    return dict(start=start, end=end, scales_si=scales.tolist(),
        assumptions='constant biases, ideal local tangent, independent nominal NHC; stationary colored GNSS marginalized; no process noise or entry prior',
        pitch_forward_bias_profiled_singular_values=np.linalg.svd(pair, compute_uv=False).tolist(),
        **bias_spectrum([design]))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 998601, 998602])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, production_changed=False, candidate_promoted=False, rows=[])
    for seed in args.seeds:
        rows = experiment(raw, seed, excite, 'pregap_pitch')
        native, _, _, spec, gs = _build_inputs(raw, seed_override=seed)
        for row, truth in zip(rows, [native, excite(native)]):
            row['information'] = information(truth, simulate_gnss(truth, gs, seed),
                                              spec, gs, _filter_config(raw))
            row['height_range_m'] = float(np.ptp(truth.p[:, 2]))
        result['rows'].extend(rows)
        (args.out/'tilt.json').write_text(json.dumps(result, indent=2)+'\n')
        print(seed, [(r['variant'], r['segments']['outage_120_180']['rmse_h']) for r in rows], flush=True)


if __name__ == '__main__':
    main()
