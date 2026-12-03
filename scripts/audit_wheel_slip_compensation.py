"""Test causal acceleration-dependent slip compensation for an optional wheel sensor."""
import argparse
from collections import deque
from dataclasses import asdict, replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.wheel import WheelSpec, simulate_wheel
from ccgins.zupt import OdometryData
from scripts.audit_scheme import budget, consistency_budget, time_bins
from scripts.audit_wheel_fault import faulted


SEEDS = (900, *range(1000021, 1000027))
PROTOCOL = 'wheel_observability_1796291282910776940'


def compensate(wheel, coefficient, period):
    """Approximate acceleration from six current/past contiguous wheel epochs.

    The measured slope is a proxy for unslipped acceleration. The input sigma
    is retained for this research comparison, including when no fit is possible.
    """
    speed = wheel.speed.copy()
    window = deque(maxlen=6)
    for i, time in enumerate(wheel.t):
        if not wheel.valid[i]:
            window.clear()
            continue
        if window and not np.isclose(time - wheel.t[window[-1]], period, atol=1e-9, rtol=0):
            window.clear()
        window.append(i)
        if len(window) == window.maxlen:
            times = wheel.t[list(window)] - time
            centered = times - times.mean()
            slope = centered @ wheel.speed[list(window)] / (centered @ centered)
            factor = 1 + coefficient * slope
            if factor > 0:
                speed[i] /= factor
    return OdometryData(wheel.t.copy(), speed, wheel.sigma, wheel.C_vb,
                        wheel.lever_b, wheel.valid.copy())


def experiment(raw, seed, wheel_spec, out):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    native = _filter_config(raw)
    wheel = simulate_wheel(truth, wheel_spec, seed)
    slip = faulted(wheel, 'slip_135_165')
    t_start = raw['metrics']['t_start']
    traces = {}
    rows = []
    for fault, source in [('base', None), ('nominal', wheel), ('slip_step', slip)]:
        for arm in (('base',) if source is None else ('raw', 'compensated')):
            sensor = source
            if arm == 'compensated':
                sensor = compensate(source, wheel_spec.slip_per_mps2, 1 / wheel_spec.rate_hz)
            cfg = replace(native, wheel_scale_state=sensor is not None)
            log = run(truth, imu, gnss, spec, gs, cfg, odometry=sensor)
            error = log.p_est - log.p_true
            end = truth.t[-1]
            rows.append(dict(seed=seed, fault=fault, arm=arm,
                segments=budget(log.t, error, gs.outages, t_start, scenario_end=end),
                consistency=consistency_budget(log.t, error, log.P_pos, gs.outages,
                                               t_start, scenario_end=end),
                bins=time_bins(log.t, error, t_start, end), motion=log.extra['motion']))
            key = f'{fault}_{arm}'
            traces[key] = np.column_stack([log.t, error])
            if sensor is not None:
                traces[f'{key}_speed'] = sensor.speed
                traces['wheel_time'] = sensor.t
    np.savez_compressed(out / f'traces_{seed}.npz', **traces)
    return rows


def screen(rows):
    """Compare seed-level final-gap summaries using the complete frozen held-outs."""
    segment = 'outage_120_180'
    lookup = {(r['seed'], r['fault'], r['arm']): r['segments'][segment]
              for r in rows if r['seed'] in SEEDS[1:] and r['arm'] != 'base'}
    if len(lookup) != 4 * len(SEEDS[1:]):
        return None
    metrics = {}
    for fault in ('nominal', 'slip_step'):
        for arm in ('raw', 'compensated'):
            selected = [lookup[seed, fault, arm] for seed in SEEDS[1:]]
            rmse = [row['rmse_h'] for row in selected]
            metrics[f'{fault}_{arm}'] = dict(
                median_rmse_h=float(np.median(rmse)), worst_rmse_h=max(rmse),
                worst_peak_h=max(row['max_h'] for row in selected))
    nominal, raw = metrics['nominal_compensated'], metrics['nominal_raw']
    fault, fault_raw = metrics['slip_step_compensated'], metrics['slip_step_raw']
    checks = dict(
        nominal_median_improved=nominal['median_rmse_h'] < raw['median_rmse_h'],
        nominal_worst_improved=nominal['worst_rmse_h'] < raw['worst_rmse_h'],
        fault_worst_rmse_preserved=fault['worst_rmse_h'] <= fault_raw['worst_rmse_h'],
        fault_peak_preserved=fault['worst_peak_h'] <= fault_raw['worst_peak_h'])
    return dict(segment=segment, metrics=metrics, checks=checks, passed=all(checks.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', default=SEEDS)
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        parser.error('distinct seeds required')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    spec = WheelSpec()
    wheel_spec = asdict(spec)
    wheel_spec['lever_arm'] = spec.lever_arm.tolist()
    result = dict(protocol=PROTOCOL, config=raw, seeds=list(args.seeds),
                  completed_seeds=[], complete=False, screening=None,
                  development_seed=SEEDS[0], frozen_held_out_seeds=list(SEEDS[1:]),
                  wheel_spec=wheel_spec, startup='warm',
                  scale_state=dict(base=False, wheel_arms=True,
                                   prior_sigma=_filter_config(raw).wheel_scale_sigma,
                                   random_walk=_filter_config(raw).wheel_scale_rw),
                  fault=dict(window_s=[135, 165], multiplier=1.05),
                  compensation=dict(samples=6, input_sigma_retained=True),
                  promoted=False, rows=[])
    path = args.out / 'compensation.json'
    for seed in args.seeds:
        result['rows'].extend(experiment(raw, seed, spec, args.out))
        result['completed_seeds'].append(seed)
        result['complete'] = len(result['completed_seeds']) == len(args.seeds)
        if result['complete']:
            result['screening'] = screen(result['rows'])
        pending = path.with_suffix('.tmp')
        pending.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
        pending.replace(path)
        print(seed, flush=True)


if __name__ == '__main__':
    main()
