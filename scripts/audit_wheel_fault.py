"""Paired added-sensor accuracy study, with explicitly supplied wheel fault flags.

No automatic slip detection is claimed. Calibrated wheel scale is an optimistic
external sensor assumption, never a base GNSS/IMU improvement or a truth update.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.zupt import OdometryData
from ccgins.wheel import WheelSpec, simulate_wheel
from scripts.audit_scheme import budget, consistency_budget, heading_budget, time_bins


VARIANTS = ('healthy', 'dropout_120_180', 'slip_135_165', 'flagged_slip_135_165')


def faulted(wheel, variant):
    """Copy a measured stream; flags are an external fault-label sensitivity bound."""
    if variant not in VARIANTS:
        raise ValueError('unknown wheel fault variant')
    speed, valid = wheel.speed.copy(), wheel.valid.copy()
    slip = (wheel.t >= 135.) & (wheel.t < 165.)
    if variant in ('slip_135_165', 'flagged_slip_135_165'):
        speed[slip] *= 1.05
    if variant == 'flagged_slip_135_165':
        valid[slip] = False
    if variant == 'dropout_120_180':
        valid[(wheel.t >= 120.) & (wheel.t < 180.)] = False
    return OdometryData(wheel.t.copy(), speed, wheel.sigma.copy(),
                        wheel.C_vb, wheel.lever_b, valid)


def experiment(raw, seed):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    if (truth.t[-1] != 180. or raw['metrics']['t_start'] != 30.
            or cfg.wheel_scale_state):
        raise ValueError('frozen 180s, t_start=30, externally calibrated scale required')
    wheel = simulate_wheel(truth, WheelSpec(scale_sigma=0., scale_rw=0.), seed)
    rows = []
    traces = {}
    for variant in ('base', *VARIANTS):
        sensor = None if variant == 'base' else faulted(wheel, variant)
        log = run(truth, imu, gnss, spec, gs, cfg, odometry=sensor)
        idx = np.searchsorted(truth.t, log.t)
        np.testing.assert_array_equal(truth.t[idx], log.t)
        error = log.p_est - log.p_true
        rows.append(dict(seed=seed, variant=variant,
            extra_sensor=variant != 'base',
            external_fault_flags=variant == 'flagged_slip_135_165',
            valid_wheel_epochs=0 if sensor is None else int(sensor.valid.sum()),
            segments=budget(log.t, error, gs.outages, 30., scenario_end=truth.t[-1]),
            heading_error=heading_budget(log.t, error, truth.R[idx], gs.outages,
                                        30., scenario_end=truth.t[-1]),
            consistency=consistency_budget(log.t, error, log.P_pos, gs.outages,
                                          30., scenario_end=truth.t[-1]),
            bins=time_bins(log.t, error, 30., truth.t[-1]),
            motion=log.extra['motion']))
        traces[variant] = np.column_stack([log.t, error])
    return rows, traces


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 998701, 998702])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, wheel_spec=dict(rate_hz=10., sigma=.05,
        scale_sigma=0., scale_rw=0., slip_per_mps2=.003,
        lever_arm=[-1.2, 0., -.4]), candidate_promoted=False,
        production_changed=False, rows=[])
    for seed in args.seeds:
        rows, traces = experiment(raw, seed)
        result['rows'].extend(rows)
        np.savez_compressed(args.out / f'traces_{seed}.npz', **traces)
        (args.out / 'wheel_fault.json').write_text(
            json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, [(r['variant'], r['segments']['outage_120_180']['rmse_h'])
                     for r in rows], flush=True)


if __name__ == '__main__':
    main()
