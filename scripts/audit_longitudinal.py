"""Frozen longitudinal pre-gap scenario sensitivity; never a production gain."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import load_config
from ccgins.sim import G_NAV
from scripts.audit_maneuver import experiment


def excite(truth):
    """Add two smooth forward-speed cycles in 90–120 s, retaining attitude.

    The changed speed also changes simulated vibration amplitude. Bias and
    standardized noise draws remain paired, not identical additive IMU errors.
    Requires the flat ENU mechanization enforced by experiment().
    """
    x = np.clip((truth.t - 90.) / 30., 0., 1.)
    delta = 2. * np.sin(np.pi*x)**4 * np.sin(4*np.pi*x)
    delta[(truth.t <= 90.) | (truth.t >= 120.)] = 0.
    body = truth.v_body.copy()
    body[:, 0] += delta
    v = np.einsum('nij,nj->ni', truth.R, body)
    p = np.zeros_like(truth.p)
    p[0] = truth.p[0]
    p[1:] = p[0] + np.cumsum((v[:-1]+v[1:]) * (.5*truth.dt), axis=0)
    accel = np.empty_like(truth.accel)
    accel[:-1] = np.einsum('nji,nj->ni', truth.R[:-1],
                           np.diff(v, axis=0)/truth.dt-G_NAV)
    accel[-1] = accel[-2]
    return replace(truth, v_body=body, v=v, p=p, accel=accel)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    result = dict(production_changed=False, rows=[])
    raw = load_config('configs/example_sim.yaml')
    for seed in [900, 998501, 998502]:
        result['rows'].extend(experiment(raw, seed, excite, 'pregap_longitudinal'))
        (args.out/'longitudinal.json').write_text(json.dumps(result, indent=2)+'\n')
        print(seed, [(r['variant'], r['segments']['outage_120_180']['rmse_h'])
                     for r in result['rows'] if r['seed'] == seed], flush=True)


if __name__ == '__main__':
    main()
