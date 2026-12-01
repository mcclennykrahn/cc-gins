"""Compare the same antenna and IMU epochs without modifying the online filter."""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from scripts.audit_scheme import budget, segment_masks


def rms(error):
    return {
        'n': len(error),
        'rmse_h': float(np.sqrt(np.mean(np.sum(error[:, :2]**2, axis=1)))),
        'rmse_v': float(np.sqrt(np.mean(error[:, 2]**2))),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('seeds', nargs='+', type=int)
    args = parser.parse_args()
    raw = load_config('configs/example_sim_white.yaml')
    t_start = raw['metrics']['t_start']
    result = {'config': raw, 'rows': []}
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        log = run(truth, imu, gnss, spec, gs, _filter_config(raw), log_covariance=True)
        selected = gnss.valid & (gnss.t >= t_start)
        epochs = gnss.t[selected]
        gi = gnss.idx[selected]
        li = np.searchsorted(log.t, epochs)
        np.testing.assert_array_equal(log.t[li], epochs)
        np.testing.assert_array_equal(truth.t[gi], epochs)
        np.testing.assert_array_equal(log.p_true[li], truth.p[gi])
        antenna_truth = truth.p[gi] + truth.R[gi] @ gs.lever_arm
        antenna_filter = log.p_est[li] + log.extra['rotation_est'][li] @ gs.lever_arm
        antenna_error = antenna_filter - antenna_truth
        gnss_error = gnss.pos[selected] - antenna_truth
        origin_error = log.p_est - log.p_true
        masks = segment_masks(epochs, gs.outages, t_start, scenario_end=truth.t[-1])
        masks.pop('overall')
        result['rows'].append({
            'seed': seed,
            'origin_all_logged': budget(log.t, origin_error, gs.outages, t_start,
                                        scenario_end=truth.t[-1]),
            'same_fix_epochs': {
                name: {'online_antenna': rms(antenna_error[mask]),
                       'online_imu_origin': rms(origin_error[li][mask]),
                       'raw_gnss_antenna': rms(gnss_error[mask])}
                for name, mask in masks.items() if mask.any()
            },
        })
        args.output.write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
