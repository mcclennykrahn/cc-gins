"""Added independent synthetic GNSS antenna-velocity experiment; no default change.

Velocity noise is independent white 0.1 m/s per axis. The same fix validity mask
removes position AND velocity in outages. No real receiver validation is claimed.
"""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from ccgins import pipeline
from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.geometry import skew
from scripts.audit_scheme import budget, consistency_budget, time_bins


def antenna_velocity_model(filt, gyro, lever):
    """ENU antenna velocity, body angular-rate sample at the same epoch.

    Restricted to flat nonrotating ENU and InEKF; gyro sample noise is neglected
    in measurement R (a declared approximation). No truth enters this model.
    """
    if filt.kind != 'inekf' or filt.earth.get('w_ie') is not None:
        raise ValueError('flat nonrotating InEKF required')
    h = filt.v + filt.R @ np.cross(gyro - filt.bg, lever)
    H = np.zeros((3, filt.P.shape[0]))
    H[:, :3] = -skew(h)
    H[:, 3:6] = np.eye(3)
    H[:, 9:12] = filt.R @ skew(lever)
    return h, H


def observations(truth, gnss, lever, seed, sigma=.1):
    """Simulated receiver data, separate from navigation and position-noise RNG."""
    rng = np.random.default_rng(seed + 7_000_000)
    k = gnss.idx
    velocity = truth.v[k] + np.einsum('nij,nj->ni', truth.R[k],
                                           np.cross(truth.gyro[k], lever))
    return velocity + sigma * rng.standard_normal(velocity.shape)


@contextmanager
def doppler_updates(imu, gnss, lever, measured, sigma=.1):
    """Hook actual position updates: add same-epoch velocity after valid fixes.

    Invocation order is checked, including position fixes with invalid flags.
    All array inputs to the receiver update are sensor observations, not truth.
    """
    native = pipeline.make_filter
    used = []
    expected = np.flatnonzero(gnss.valid)

    def factory(*args, **kwargs):
        filt = native(*args, **kwargs)
        update = filt.update_gnss

        def wrapped(*a, **kw):
            j = int(expected[len(used)])
            if not np.array_equal(np.asarray(a[0]), gnss.pos[j]):
                raise AssertionError('GNSS update order differs from valid sensor epochs')
            info = update(*a, **kw)
            h, H = antenna_velocity_model(filt, imu.gyro[gnss.idx[j]], lever)
            vi = filt.update(measured[j] - h, H, np.eye(3)*sigma**2)
            used.append(dict(t=float(gnss.t[j]), nis=vi.nis, accepted=vi.accepted))
            return info
        filt.update_gnss = wrapped
        return filt

    with patch.object(pipeline, 'make_filter', factory):
        yield used
    if len(used) != len(expected):
        raise AssertionError('not all valid Doppler epochs consumed')


def experiment(raw, seed, out):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    if cfg.monitor != 'none' or cfg.filter != 'inekf' or cfg.earth_model() is not None:
        raise ValueError('requires single nonrotating InEKF without monitor')
    measured = observations(truth, gnss, gs.lever_arm, seed)
    rows = []
    for arm in ('native', 'doppler'):
        if arm == 'native':
            log = pipeline.run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
            used = []
        else:
            with doppler_updates(imu, gnss, gs.lever_arm, measured) as used:
                log = pipeline.run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
        error = log.p_est - log.p_true
        np.testing.assert_array_equal(log.t, truth.t[np.searchsorted(truth.t, log.t)])
        entries = []
        for epoch, _ in gs.outages:
            i = np.flatnonzero(np.isclose(log.t, epoch, atol=1e-9, rtol=0))
            if len(i) != 1:
                raise ValueError('exact outage entry epoch required')
            i = int(i[0]); k = int(np.searchsorted(truth.t, epoch))
            entries.append(dict(t=epoch,
                velocity_error_enu=(log.v_est[i]-truth.v[k]).tolist(),
                accel_bias_error_body=(log.extra['bias_est'][i, 3:]-imu.accel_bias[k]).tolist(),
                accel_bias_sigma=np.sqrt(np.diag(log.extra['covariance'][i])[12:15]).tolist()))
        rows.append(dict(seed=seed, arm=arm, updates=used, entries=entries,
            segments=budget(log.t, error, gs.outages, raw['metrics']['t_start'], scenario_end=truth.t[-1]),
            consistency=consistency_budget(log.t, error, log.P_pos, gs.outages,
                raw['metrics']['t_start'], scenario_end=truth.t[-1]),
            bins=time_bins(log.t, error, raw['metrics']['t_start'], truth.t[-1])))
        np.savez_compressed(out/f'{seed}_{arm}.npz', t=log.t, error=error,
                            covariance=log.P_pos, doppler=measured, valid=gnss.valid,
                            observation_t=gnss.t)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 999301, 999302])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, sigma_velocity_per_axis=.1, added_sensor=True,
                  production_navigation_changed=False, rows=[])
    for seed in args.seeds:
        result['rows'].extend(experiment(raw, seed, args.out))
        (args.out/'doppler.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, [(r['arm'], r['segments']['outage_120_180']['rmse_h'])
                     for r in result['rows'] if r['seed'] == seed], flush=True)


if __name__ == '__main__':
    main()
