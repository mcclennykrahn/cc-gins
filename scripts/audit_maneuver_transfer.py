"""Frozen maneuver timing study: scenario changes, never a filter promotion.

Early versus late excitation tests whether improved pre-gap information lasts
through a previous outage/recovery. No truth-derived observation is supplied.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import load_config
from scripts.audit_joint_excitation import joint
from scripts.audit_maneuver import experiment


SCHEDULES = {'early': (30.,), 'late': (90.,), 'both': (30., 90.)}


def maneuver(truth, starts):
    """Translate the frozen 90–120 s joint pulse; retain original epoch grid.

    joint() re-inverts flat-ENU IMU synthesis and integrates the changed route.
    Its support is open at both ends, so velocity/attitude match at gap entry.
    Body slip/heave are retained; added speed changes vibration amplitude.
    """
    starts = tuple(starts)
    if (not starts or any(s not in (30., 90.) for s in starts)
            or len(set(starts)) != len(starts)):
        raise ValueError('distinct frozen starts 30 or 90 required')
    changed = truth
    for start in sorted(starts):
        shifted = replace(changed, t=truth.t + (90. - start))
        changed = replace(joint(shifted), t=truth.t)
    return changed


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 999901, 999902])
    args = ap.parse_args()
    if len(set(args.seeds)) != len(args.seeds):
        ap.error('duplicate seeds')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config('configs/example_sim.yaml')
    result = dict(config=raw, production_navigation_changed=False,
        protocol='Frozen joint yaw/speed pulse in 30–60, 90–120, or both. '
                 'Native paired by seed. Hypothesis: both beats native H60 RMSE '
                 'on all seeds and early alone retains benefit on both held-outs. '
                 'Changed scenario; no causal decomposition or original-route gain.',
        schedules=SCHEDULES, rows=[])
    for seed in args.seeds:
        baseline = None
        for name, starts in SCHEDULES.items():
            native, changed = experiment(raw, seed,
                lambda t: maneuver(t, starts), name)
            if baseline is None:
                baseline = native
                result['rows'].append(native)
            elif native != baseline:
                raise AssertionError('native replay differs')
            result['rows'].append(changed)
            (args.out/'transfer.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
            print(seed, name, changed['segments']['outage_120_180']['rmse_h'], flush=True)


if __name__ == '__main__':
    main()
