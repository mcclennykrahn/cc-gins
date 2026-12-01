"""Paired joint-state calibration controls; no production filter promotion.

Multipath-off changes the scenario, not the receiver's reported white-noise R.
The prior-state Q schedule is causal but ignores speed uncertainty. Both factors
are frozen before measurement; checkpoints within a drive are not independent.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.sim import simulate_gnss
from scripts.audit_joint_consistency import CHECKPOINTS, consistency, invariant_error
from scripts.audit_noise_schedule import noise_schedule
from scripts.audit_scheme import budget


def paired_gnss(truth, spec, seed):
    """Use identical white draws, geometry and availability in both MP arms."""
    return {name: simulate_gnss(truth, replace(spec, mp_sigma=sigma), seed)
            for name, sigma in (('native_mp', spec.mp_sigma), ('zero_mp', 0.))}


def experiment(raw, seed, out):
    truth, imu, _, spec, gs = _build_inputs(raw, seed_override=seed)
    cfg = replace(_filter_config(raw), init_seed=seed + 200000)
    if cfg.filter != 'inekf' or cfg.monitor != 'none':
        raise ValueError('requires single InEKF without monitor')
    rows = []
    for mp, gnss in paired_gnss(truth, gs, seed).items():
        for schedule in ('fixed12', 'prior_state'):
            # No truth-speed argument is available to either instrumented arm.
            with noise_schedule(spec, truth.dt, schedule, None) as speeds:
                log = run(truth, imu, gnss, spec, gs, cfg, log_covariance=True)
            if len(speeds) != len(truth.t) - 1:
                raise AssertionError('schedule must cover each propagated interval')
            checkpoints = []
            for epoch in CHECKPOINTS:
                i = np.flatnonzero(np.isclose(log.t, epoch, rtol=0, atol=1e-8))
                k = np.flatnonzero(np.isclose(truth.t, epoch, rtol=0, atol=1e-8))
                if len(i) != 1 or len(k) != 1:
                    raise ValueError('requires example scenario checkpoint coverage')
                i, k = int(i[0]), int(k[0])
                error = invariant_error(log.extra['rotation_est'][i], log.v_est[i],
                    log.p_est[i], log.extra['bias_est'][i], truth.R[k], truth.v[k],
                    truth.p[k], np.r_[imu.gyro_bias[k], imu.accel_bias[k]])
                checkpoints.append(dict(t=epoch, error=error.tolist(),
                    covariance=log.extra['covariance'][i].tolist()))
            rows.append(dict(seed=seed, init_seed=cfg.init_seed, mp=mp,
                schedule=schedule, checkpoints=checkpoints,
                segments=budget(log.t, log.p_est-log.p_true, gs.outages,
                    raw['metrics']['t_start'], scenario_end=truth.t[-1])))
            np.savez_compressed(out / f'trace_{seed}_{mp}_{schedule}.npz',
                t=log.t, error=log.p_est-log.p_true, scheduled_speed=speeds)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', default=list(range(135001, 135009)))
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        parser.error('duplicate seeds are not independent runs')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim_white.yaml')
    result = dict(candidate_id='scheme_joint_noise_controls', config=raw,
        production_changed=False, scope=__doc__, rows=[])
    for seed in args.seeds:
        result['rows'].extend(experiment(raw, seed, args.out))
        (args.out / 'controls.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(seed, flush=True)
    result['ensemble'] = {}
    for mp in ('native_mp', 'zero_mp'):
        for schedule in ('fixed12', 'prior_state'):
            arm = [r for r in result['rows'] if r['mp'] == mp and r['schedule'] == schedule]
            result['ensemble'][f'{mp}/{schedule}'] = {
                str(t): consistency([next(c for c in r['checkpoints'] if c['t'] == t)
                                     for r in arm]) for t in CHECKPOINTS}
    (args.out / 'controls.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
