"""Paired pre-gap yaw/speed factorial: changed scenario, unchanged online filter.

Tests whether combined excitation breaks tilt/forward-bias ambiguity better than
its individual components. Not an accuracy claim for the original scenario.
"""
import argparse
import json
from pathlib import Path

from ccgins.cli import load_config
from scripts.audit_maneuver import excite as yaw, experiment
from scripts.audit_longitudinal import excite as speed


def joint(truth):
    """Compose yaw then body-forward speed, re-inverting the same mechanization."""
    return speed(yaw(truth))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 999201, 999202])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    result = dict(config=load_config('configs/example_sim.yaml'),
                  production_navigation_changed=False, trial_status='NOT_PROMOTED',
                  protocol='Frozen 2x2 yaw/speed excitation in 90–120s; same seed and filter; '
                           'speed-dependent vibration changes amplitude, not standardized draws. '
                           'Hypothesis: joint H60 RMSE beats native and both single arms on every held-out. '
                           'Scenario intervention only; no external speed observations.', rows=[])
    for seed in args.seeds:
        baseline = None
        for name, intervention in [('yaw', yaw), ('speed', speed), ('joint', joint)]:
            native, changed = experiment(result['config'], seed, intervention, name)
            if baseline is None:
                baseline = native
                result['rows'].append(native)
            elif native != baseline:
                raise ValueError('factorial native replay changed')
            result['rows'].append(changed)
            (args.out/'factorial.json').write_text(json.dumps(result, indent=2)+'\n')
            print(seed, name, changed['segments']['outage_120_180']['rmse_h'], flush=True)


if __name__ == '__main__':
    main()
