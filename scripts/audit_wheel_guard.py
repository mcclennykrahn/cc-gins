"""Causal wheel-refusal experiment; explicit extra sensor, no production change.

A bounded vehicle acceleration and independent white encoder errors motivate a
speed-jump screen. A first violation permanently refuses this stream. This is
not a calibrated integrity monitor: slow slip and legitimate high acceleration
can defeat it. No truth, fault schedule, GNSS or navigation estimates enter the
screen. Never auto-rearm from agreement with an already contaminated filter.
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


def jump_guard(wheel, max_accel=3., noise_multiplier=4.):
    if (not np.isfinite([max_accel, noise_multiplier]).all()
            or max_accel <= 0 or noise_multiplier <= 0):
        raise ValueError('positive finite screen parameters required')
    valid = wheel.valid.copy()
    previous = None
    trip = None
    for j in range(len(wheel.t)):
        if trip is not None:
            valid[j] = False
        elif valid[j]:
            if previous is not None:
                dt = wheel.t[j] - wheel.t[previous]
                bound = max_accel * dt + noise_multiplier * np.hypot(
                    wheel.sigma[j], wheel.sigma[previous])
                if abs(wheel.speed[j] - wheel.speed[previous]) > bound:
                    trip = float(wheel.t[j])
                    valid[j] = False
            previous = j
    return OdometryData(wheel.t.copy(), wheel.speed.copy(), wheel.sigma.copy(),
                        wheel.C_vb, wheel.lever_b, valid), trip


def inject(wheel, variant):
    speed = wheel.speed.copy()
    t = wheel.t
    if variant == 'step':
        speed[(t >= 135.) & (t < 165.)] *= 1.05
    elif variant == 'ramp':
        # Continuous triangular slip: negative control for a jump-only screen.
        slip = .05 * np.maximum(0., 1. - np.abs(t - 150.) / 15.)
        speed *= 1. + slip
    elif variant != 'healthy':
        raise ValueError('unknown fault variant')
    return OdometryData(t.copy(), speed, wheel.sigma.copy(),
                        wheel.C_vb, wheel.lever_b, wheel.valid.copy())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', nargs='+', type=int, default=[900, 998801, 998802])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, production_changed=False, promoted=False, rows=[])
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        wheel = simulate_wheel(truth, WheelSpec(scale_sigma=0., scale_rw=0.), seed)
        traces = {}
        for fault in ('healthy', 'step', 'ramp'):
            sensor = inject(wheel, fault)
            guarded, trip = jump_guard(sensor)
            for arm, data in [('raw', sensor), ('guard', guarded)]:
                log = run(truth, imu, gnss, spec, gs, _filter_config(raw), odometry=data)
                error = log.p_est-log.p_true
                key = fault+'_'+arm
                traces[key] = np.column_stack([log.t, error])
                result['rows'].append(dict(seed=seed, fault=fault, arm=arm,
                    trip_s=trip if arm == 'guard' else None,
                    valid_epochs=int(data.valid.sum()),
                    refused_epochs=int((sensor.valid & ~data.valid).sum()),
                    segments=budget(log.t,error,gs.outages,30.,scenario_end=180.),
                    consistency=consistency_budget(log.t,error,log.P_pos,gs.outages,
                                                   30.,scenario_end=180.),
                    bins=time_bins(log.t,error,30.,180.), motion=log.extra['motion']))
                np.savez_compressed(args.out/f'traces_{seed}.npz', **traces)
                (args.out/'guard.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
                print(seed,key,trip,result['rows'][-1]['segments']['outage_120_180']['rmse_h'],flush=True)


if __name__ == '__main__':
    main()
