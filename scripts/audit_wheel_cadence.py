"""Paired wheel-cadence accuracy study; explicit added sensor, no base tuning.

Subsample one 10 Hz draw, preserving shared errors at retained epochs. Keep the
first sample at 0.1 s in every arm so cadence is not confounded with first fix.
No interpolation, held-speed updates, truth-fed measurements or noise rescaling.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.wheel import WheelSpec, simulate_wheel
from ccgins.zupt import OdometryData
from scripts.audit_scheme import budget, consistency_budget, time_bins


def subsample(wheel, stride):
    if isinstance(stride, bool) or not isinstance(stride, (int, np.integer)) or stride < 1:
        raise ValueError('positive integer stride required')
    sl = slice(None, None, stride)
    return OdometryData(wheel.t[sl].copy(), wheel.speed[sl].copy(),
                        wheel.sigma[sl].copy(), wheel.C_vb.copy(),
                        wheel.lever_b.copy(), wheel.valid[sl].copy())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 998901, 998902])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, production_changed=False, promoted=False, rows=[])
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        wheel = simulate_wheel(truth, WheelSpec(scale_sigma=0., scale_rw=0.), seed)
        traces = {}
        for stride in (1, 10, 50):
            sensor = subsample(wheel, stride)
            log = run(truth, imu, gnss, spec, gs, _filter_config(raw), odometry=sensor)
            error = log.p_est - log.p_true
            key = f'stride_{stride}'
            traces[key] = np.column_stack([log.t, error])
            traces[key+'_sensor'] = np.column_stack([sensor.t, sensor.speed, sensor.sigma])
            result['rows'].append(dict(seed=seed, stride=stride, rate_hz=10./stride,
                epochs=len(sensor.t), first_epoch=float(sensor.t[0]),
                segments=budget(log.t,error,gs.outages,30.,scenario_end=180.),
                consistency=consistency_budget(log.t,error,log.P_pos,gs.outages,30.,scenario_end=180.),
                bins=time_bins(log.t,error,30.,180.), motion=log.extra['motion']))
            np.savez_compressed(args.out/f'traces_{seed}.npz', **traces)
            (args.out/'cadence.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
            print(seed,stride,result['rows'][-1]['segments']['outage_120_180']['rmse_h'],flush=True)


if __name__ == '__main__':
    main()
