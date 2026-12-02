"""Separate-sensor batch/stream audit; wheel truth diagnostics never aid navigation."""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, _wheel_input, load_config
from ccgins.pipeline import run
from ccgins.stream import StreamingNavigator
from scripts.audit_scheme import budget, heading_budget


def measure(raw, seed):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = _filter_config(raw)
    wheel = _wheel_input(raw, truth, seed)
    batch = run(truth, imu, gnss, spec, gs, cfg, odometry=wheel, log_covariance=True)
    start = raw['metrics']['t_start']
    error = batch.p_est - batch.p_true
    idx = np.searchsorted(truth.t, batch.t)
    row = dict(seed=seed, segments=budget(batch.t, error, gs.outages, start,
               scenario_end=truth.t[-1]), heading_error=heading_budget(
               batch.t, error, truth.R[idx], gs.outages, start, scenario_end=truth.t[-1]))
    try:
        nav = StreamingNavigator.from_truth(truth, spec, gs, cfg)
    except ValueError as exc:
        row['stream'] = dict(status='refused', reason=str(exc))
        return row, batch, None
    fixes = {int(k): j for j, k in enumerate(gnss.idx) if gnss.valid[j]}
    wheels = {int(k): j for j, k in enumerate(np.rint(wheel.t / truth.dt).astype(int))}
    logged = set(idx)
    states = []
    for k, epoch in enumerate(truth.t):
        # Events are delivered just before the matching IMU epoch, never in bulk.
        if k in fixes:
            j = fixes[k]
            nav.push_gnss(epoch, gnss.pos[j], np.diag(gnss.sigma**2))
        if k in wheels:
            j = wheels[k]
            nav.push_odometry(epoch, wheel.speed[j], wheel.sigma[j],
                              wheel.C_vb, wheel.lever_b, bool(wheel.valid[j]))
        nav.push_imu(epoch, imu.accel[k], imu.gyro[k])
        if k in logged:
            states.append(nav.get_state())
    p = np.array([s.position for s in states])
    cov = np.array([s.covariance for s in states])
    row['stream'] = dict(status='ok', segments=budget(batch.t, p-batch.p_true,
        gs.outages, start, scenario_end=truth.t[-1]),
        max_position_delta=float(np.max(abs(p-batch.p_est))),
        max_velocity_delta=float(np.max(abs(np.array([s.velocity for s in states])-batch.v_est))),
        max_covariance_delta=float(np.max(abs(cov-batch.extra['covariance']))),
        wheel_scale_estimate=float(nav.filter.wheel_scale),
        covariance_dimension=int(cov.shape[-1]))
    return row, batch, p


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', nargs='+', type=int, default=[900, 998101, 998102])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim_wheel.yaml')
    result = dict(config=raw, extra_sensor='simulated calibrated wheel; separate configuration', rows=[])
    for seed in args.seeds:
        row, batch, stream = measure(raw, seed)
        result['rows'].append(row)
        arrays = dict(t=batch.t, error=batch.p_est-batch.p_true,
                      covariance=batch.extra['covariance'])
        if stream is not None:
            arrays['stream_error'] = stream-batch.p_true
        np.savez_compressed(args.out / f'trace_{seed}.npz', **arrays)
        (args.out / 'budget.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, row['stream'], flush=True)


if __name__ == '__main__':
    main()
