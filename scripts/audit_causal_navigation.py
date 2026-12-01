"""End-to-end sensor-initialized online diagnostic, with explicit stop assurance.

Not a production alignment mode: forward travel, a stationary [0,4.9) prefix,
fixed local ENU/no Earth, and an uncalibrated diagonal prior are
assumed. No oracle initial state, bias or covariance is used by this arm.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.filters import NoiseParams
from ccgins.geometry import so3_log
from ccgins.pipeline import run
from ccgins.stream import StreamingNavigator
from scripts.audit_causal_course import causal_course
from scripts.audit_first_course import first_course
from scripts.audit_startup_attitude import transported_up, attitude_from_up_course
from scripts.audit_scheme import budget, time_bins, consistency_budget, segment_masks
from scripts.audit_startup_service import SCREENS_H_M, summarize


def sensor_start(imu, gnss, lever_arm):
    """Select once from sensors; return SI state/prior at the selected fix.

    The selected fix and trailing fixes already enter the initial mean. They
    must not be assimilated again as independent updates. Diagonal P0 ignores
    shared course/velocity/position errors: its calibration is NOT claimed.
    """
    selected = first_course(imu, gnss)
    if selected is None:
        return None
    j, course, rotation = selected
    now = float(gnss.t[j])
    if now < 4.9:
        return None  # prescribed stop prefix has not finished
    estimate = attitude_from_up_course(transported_up(imu, now), course)
    course_row = causal_course(gnss.t, gnss.pos, gnss.valid, now)
    # Trailing antenna velocity: not instantaneous, and no rotational lever
    # velocity correction. This startup approximation is evaluated as a whole.
    velocity = np.asarray(course_row['velocity_enu'])
    position = gnss.pos[j] - estimate @ np.asarray(lever_arm)
    # Fixed before evaluating seeds; physical attitude/velocity/position coords.
    std = np.r_[np.deg2rad([3., 3., 10.]), [2., 2., 2.], [3., 3., 5.],
                np.full(3, 40.*np.pi/180/3600), np.full(3, .008*9.81)]
    return dict(index=int(j), time=now, R=estimate, v=velocity, p=position,
                P0=np.diag(std**2), rotation_deg=float(rotation))


def replay(nav, imu, gnss, first_index=0):
    """Feed sensors in time order, omit fixes used for initialization.

    The baseline omits t=0 just as batch does. A delayed start omits all fixes
    up through its initialization epoch. Log on the original 10 Hz grid.
    """
    by_index = {int(k): j for j, k in enumerate(gnss.idx) if gnss.valid[j]}
    states, indices = [], []
    for k in range(first_index, len(imu.t)):
        j = by_index.get(k)
        if j is not None and k > first_index:
            nav.push_gnss(gnss.t[j], gnss.pos[j], gnss.sigma**2)
        nav.push_imu(imu.t[k], imu.accel[k], imu.gyro[k])
        if k > first_index and k % 10 == 0:
            states.append(nav.get_state())
            indices.append(k)
    return np.asarray(indices, dtype=int), states


def score(indices, states, truth, outages, start):
    t = truth.t[indices]
    error = np.asarray([s.position for s in states]) - truth.p[indices]
    cov = np.asarray([s.position_covariance for s in states])
    masks = segment_masks(t, outages, start, scenario_end=truth.t[-1])
    return dict(segment_epochs={name: t[masks[name]].tolist() for name in SCREENS_H_M},
                segments=budget(t, error, outages, start, scenario_end=truth.t[-1]),
                bins=time_bins(t, error, start, truth.t[-1]),
                consistency=consistency_budget(t, error, cov, outages, start,
                                                scenario_end=truth.t[-1])), error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--seeds', type=int, nargs='+', default=[900, 161001, 161002])
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        parser.error('duplicate seeds')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim_white.yaml')
    cfg, start = _filter_config(raw), float(raw['metrics']['t_start'])
    result = dict(candidate_id='scheme_causal_start_navigation', config=raw,
                  assumptions=__doc__, production_changed=False, rows=[])
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        baseline = run(truth, imu, gnss, spec, gs, cfg)
        indices, states = replay(StreamingNavigator.from_truth(truth, spec, gs, cfg), imu, gnss)
        # Isolate wrapper/order differences before interpreting startup results.
        delta = float(np.max(np.abs(np.asarray([s.position for s in states]) - baseline.p_est)))
        if delta > 1e-10:
            raise RuntimeError(f'batch/stream reference mismatch: {delta}')
        row = dict(seed=seed, baseline_stream_position_max_delta_m=delta,
                   baseline=score(indices, states, truth, gs.outages, start)[0])
        initial = sensor_start(imu, gnss, gs.lever_arm)
        if initial is None or initial['time'] >= start:
            row['causal'] = dict(status='unavailable_before_scoring')
        else:
            # Diagnostic truth is accessed only AFTER the sensor state is frozen.
            k = int(gnss.idx[initial['index']])
            row['startup_errors'] = dict(
                position_enu=(initial['p'] - truth.p[k]).tolist(),
                velocity_enu=(initial['v'] - truth.v[k]).tolist(),
                attitude_deg=float(np.rad2deg(np.linalg.norm(
                    so3_log(initial['R'] @ truth.R[k].T)))))
            nav = StreamingNavigator(initial['R'], initial['v'], initial['p'], initial['P0'],
                NoiseParams.from_spec(spec, dt=imu.dt), kind=cfg.filter,
                lever_arm=gs.lever_arm, motion_cfg=cfg, imu_spec=spec, dt=imu.dt,
                gate=cfg.gnss_gate, max_consecutive_rejects=cfg.max_consecutive_rejects,
                earth=cfg.earth_model())
            ii, ss = replay(nav, imu, gnss, int(gnss.idx[initial['index']]))
            row['causal'], error = score(ii, ss, truth, gs.outages, start)
            row['causal'].update(status='diagnostic', startup_time_s=initial['time'],
                                 gyro_rotation_gate_deg=initial['rotation_deg'])
            np.savez_compressed(args.out/f'causal_{seed}.npz', t=truth.t[ii], error=error)
        result['rows'].append(row)
        result['startup_service_summary'] = summarize(result['rows'])
        (args.out/'navigation.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, row['causal']['status'], flush=True)


if __name__ == '__main__':
    main()
