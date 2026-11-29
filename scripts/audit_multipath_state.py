"""Paired causal multipath-state diagnostic for the example InEKF.

The candidate knows the simulated multipath hyperparameters and zero initial
mean and variance. It receives no simulated multipath samples or truth updates.
"""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.filters import InEKF
from ccgins.pipeline import run
from scripts.audit_joint_consistency import CHECKPOINTS, consistency, invariant_error
from scripts.audit_scheme import budget, _error_summary
from ccgins.timing import at_or_after, in_window


class MultipathInEKF(InEKF):
    """Append three additive ENU antenna errors with independent OU dynamics."""

    def __init__(self, *args, sigma, tau, start_delay=0., **kwargs):
        super().__init__(*args, **kwargs)
        self.mp = np.zeros(3)
        self.mp_sigma = sigma
        self.mp_tau = tau
        self.mp_start_delay = start_delay
        self.P = np.pad(self.P, ((0, 3), (0, 3)))

    def propagate(self, gyro_m, accel_m, dt):
        F, _ = self._jacobians(gyro_m - self.bg, accel_m - self.ba)
        mp_dt = max(0., dt - self.mp_start_delay)
        self.mp_start_delay = max(0., self.mp_start_delay - dt)
        decay = np.exp(-mp_dt / self.mp_tau)
        cross = decay * ((np.eye(15) + F * dt) @ self.P[:15, 15:])
        mp_cov = decay**2 * self.P[15:, 15:]
        mp_cov += np.eye(3) * self.mp_sigma**2 * (-np.expm1(-2 * mp_dt / self.mp_tau))
        self.mp *= decay
        self.P = self.P[:15, :15]
        super().propagate(gyro_m, accel_m, dt)
        self.P = np.block([[self.P, cross], [cross.T, mp_cov]])

    def gnss_model(self, lever):
        h, H = super().gnss_model(lever)
        return h + self.mp, np.column_stack((H, np.eye(3)))

    def _H_body_vel(self):
        return np.pad(super()._H_body_vel(), ((0, 0), (0, 3)))

    def _J_pos(self):
        return np.pad(super()._J_pos(), ((0, 0), (0, 3)))

    def _reset_jacobian(self, dx):
        reset = np.eye(18)
        reset[:15, :15] = super()._reset_jacobian(dx[:15])
        return reset

    def _inject(self, dx):
        super()._inject(dx[:15])
        self.mp += dx[15:]


def navigation_checkpoints(log, truth, imu):
    """Use the same 15-state marginal for all three filters."""
    rows = []
    for epoch in CHECKPOINTS:
        i = np.flatnonzero(np.isclose(log.t, epoch, rtol=0, atol=1e-8))[0]
        k = np.flatnonzero(np.isclose(truth.t, epoch, rtol=0, atol=1e-8))[0]
        error = invariant_error(
            log.extra['rotation_est'][i], log.v_est[i], log.p_est[i],
            log.extra['bias_est'][i], truth.R[k], truth.v[k], truth.p[k],
            np.r_[imu.gyro_bias[k], imu.accel_bias[k]],
        )
        rows.append(dict(t=epoch, error=error.tolist(),
                         covariance=log.extra['covariance'][i, :15, :15].tolist()))
    return rows


def experiment(raw, seed, out, *, joint=False):
    truth, imu, gnss, imu_spec, spec = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    if cfg.filter != 'inekf' or cfg.monitor != 'none':
        raise ValueError('requires an InEKF with monitor disabled')

    def colored_filter(*args, **kwargs):
        return MultipathInEKF(*args, sigma=spec.mp_sigma, tau=spec.mp_tau,
                              start_delay=gnss.t[0] - truth.t[0], **kwargs)

    rows = []
    with patch.dict('ccgins.filters.FILTERS', {'colored': colored_filter}):
        for mode in ('native', 'inflated_white', 'colored'):
            if mode == 'colored':
                # make_filter applies the right-invariant covariance mapping
                # for every non-ESKF entry.
                cfg.filter = 'colored'
            if mode == 'inflated_white':
                with patch.object(gnss, 'sigma', np.hypot(gnss.sigma, spec.mp_sigma)):
                    log = run(truth, imu, gnss, imu_spec, spec, cfg, log_covariance=joint)
            else:
                log = run(truth, imu, gnss, imu_spec, spec, cfg, log_covariance=joint)
            error = log.p_est - log.p_true
            rows.append(dict(seed=seed, mode=mode, segments=budget(
                log.t, error, spec.outages, raw['metrics']['t_start'],
                scenario_end=truth.t[-1])))
            if joint:
                rows[-1]['checkpoints'] = navigation_checkpoints(log, truth, imu)
            total = np.sum(error[at_or_after(log.t, raw['metrics']['t_start']), :2]**2)
            rows[-1]['bins'] = [dict(start=float(start), **_error_summary(
                error[in_window(log.t, start, min(start + 10., truth.t[-1]))], total))
                for start in np.arange(raw['metrics']['t_start'], truth.t[-1], 10.)]
            np.savez_compressed(out/f'trace_{seed}_{mode}.npz', t=log.t, error=error)
            print(seed, mode, rows[-1]['segments']['overall']['rmse_h'], flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--seeds', nargs='+', type=int, default=[900, 137001, 137002])
    parser.add_argument('--joint', action='store_true',
                        help='compare the navigation-state marginal at fixed checkpoints')
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        parser.error('duplicate seeds are not independent drives')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, scoring='same-epoch IMU origin; t>=30; half-open outages; 180s fix separate',
                  status='experimental, not enabled in production', rows=[])
    for seed in args.seeds:
        result['rows'].extend(experiment(raw, seed, args.out, joint=args.joint))
        (args.out/'comparison.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    if args.joint:
        result['ensemble_scope'] = ('15-state navigation marginal, excluding reference seed 900; '
                                    'conditional on the default synthetic initialization draw')
        result['ensemble'] = {}
        for mode in ('native', 'inflated_white', 'colored'):
            samples = [r['checkpoints'] for r in result['rows']
                       if r['mode'] == mode and r['seed'] != 900]
            result['ensemble'][mode] = {
                str(epoch): consistency([s[i] for s in samples])
                for i, epoch in enumerate(CHECKPOINTS) if samples
            }
        (args.out/'comparison.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
