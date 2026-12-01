"""Frozen training-only startup covariance replay, separate from production.

Compare identical sensor-selected means/epochs, changing only physical P0 to
L M L.T, where M is the fixed 50% shrinkage uncentered second moment from
independent training scenarios. No test truth is used in initialization.
Assured stop/forward travel assumptions of sensor_start still apply.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.filters import NoiseParams
from ccgins.stream import StreamingNavigator
from scripts.audit_causal_navigation import sensor_start, replay, score
from scripts.audit_startup_calibration import _rows
from scripts.audit_startup_service import summarize


def freeze_model(training, seeds, config):
    """Fit training only; reject reused scenario seeds before replay begins."""
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError('nonempty distinct replay seeds required')
    if set(seeds) & {r['seed'] for r in training['rows']}:
        raise ValueError('training and replay seeds must be disjoint')
    expected = 'truth minus estimate: log(R_true R_est.T), v,p,bg,ba; SI'
    if training['config'] != config or training['coordinates'] != expected:
        raise ValueError('training config and physical error coordinates must match')
    errors, factors = _rows(training)
    z = np.linalg.solve(factors, errors[..., None])[..., 0]
    return .5*np.eye(15) + .5*(z.T @ z / len(z))


def calibrated_prior(prior, model):
    """Map standardized second moment into the physical SI startup frame."""
    prior, model = np.asarray(prior, float), np.asarray(model, float)
    for matrix in (prior, model):
        if (matrix.shape != (15, 15) or not np.isfinite(matrix).all()
                or not np.allclose(matrix, matrix.T, rtol=1e-10, atol=1e-15)):
            raise ValueError('finite symmetric 15D matrices required')
        try:
            np.linalg.cholesky(matrix)
        except np.linalg.LinAlgError as exc:
            raise ValueError('positive definite matrices required') from exc
    L = np.linalg.cholesky(prior)
    result = L @ model @ L.T
    return (result+result.T)/2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--train', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seeds', type=int, nargs='+', required=True)
    args = parser.parse_args()
    raw = load_config('configs/example_sim_white.yaml')
    training_bytes = args.train.read_bytes()
    training = json.loads(training_bytes)
    model = freeze_model(training, args.seeds, raw)
    cfg, start = _filter_config(raw), float(raw['metrics']['t_start'])
    result = dict(scope=__doc__, production_changed=False, promoted=False,
                  config=raw, train_sha256=hashlib.sha256(training_bytes).hexdigest(),
                  train_seeds=[r['seed'] for r in training['rows']],
                  replay_seeds=args.seeds, standardized_model=model.tolist(), rows=[],
                  arm_names=dict(baseline='original sensor startup P0',
                                 causal='training-fitted sensor startup P0'))
    args.out.mkdir(parents=True, exist_ok=True)
    def save():
        (args.out/'navigation.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    save()  # Record the frozen model and split before any replay labels exist.
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        initial = sensor_start(imu, gnss, gs.lever_arm)
        row = dict(seed=seed)
        if initial is None or initial['time'] >= start:
            # Both arms share this refusal. Keep in unconditional denominators.
            row.update(status='unavailable_before_scoring')
        else:
            row.update(status='diagnostic', startup_time_s=initial['time'])
            for arm, P0 in [('baseline', initial['P0']),
                            ('causal', calibrated_prior(initial['P0'], model))]:
                nav = StreamingNavigator(initial['R'], initial['v'], initial['p'], P0,
                    NoiseParams.from_spec(spec, dt=imu.dt), kind=cfg.filter,
                    lever_arm=gs.lever_arm, motion_cfg=cfg, imu_spec=spec, dt=imu.dt,
                    gate=cfg.gnss_gate, max_consecutive_rejects=cfg.max_consecutive_rejects,
                    earth=cfg.earth_model())
                indices, states = replay(nav, imu, gnss, int(gnss.idx[initial['index']]))
                row[arm], error = score(indices, states, truth, gs.outages, start)
                row[arm]['status'] = 'diagnostic'
                np.savez_compressed(args.out/f'{arm}_{seed}.npz', t=truth.t[indices], error=error)
        result['rows'].append(row)
        # Existing paired service validator requires a baseline for every row.
        # Refusals have no fabricated errors: score only available pairs and
        # report unconditional successes separately over all attempted seeds.
        available = [r for r in result['rows'] if r['status'] == 'diagnostic']
        result['attempted'] = len(result['rows'])
        result['available'] = len(available)
        result['unavailable'] = len(result['rows'])-len(available)
        if available:
            result['conditional_paired_summary'] = summarize(available)
            for arm in ('baseline', 'causal'):
                from scripts.audit_startup_service import SCREENS_H_M
                passes = sum(all(r[arm]['segments'][s]['rmse_h'] <= threshold
                                 for s, threshold in SCREENS_H_M.items()) for r in available)
                result[f'{arm}_all_screens_service_passes'] = passes
                result[f'{arm}_all_screens_service_fraction'] = passes/len(result['rows'])
        save()
        print(seed, row['status'], flush=True)


if __name__ == '__main__':
    main()
