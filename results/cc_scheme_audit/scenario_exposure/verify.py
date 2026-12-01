"""Verify paired audit evidence without rerunning or changing the estimator."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs
from scripts.audit_exposure import exposure_budget


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    args = parser.parse_args()
    root = args.evidence
    before = json.loads((root / 'before/budget.json').read_text())
    after = json.loads((root / 'after/budget.json').read_text())
    stripped = copy.deepcopy(after)
    for row in stripped['rows']:
        del row['scenario_exposure']
    assert stripped == before, 'legacy error budget changed'
    checks = []
    for row in after['rows']:
        seed = row['seed']
        filename = f'errors_{seed}.csv'
        trace = (root / 'after' / filename).read_bytes()
        assert trace == (root / 'before' / filename).read_bytes(), filename
        truth, _, _, _, gs = _build_inputs(after['config'], seed_override=seed)
        exposure = exposure_budget(truth.t, truth.p, gs.outages,
                                   after['config']['metrics']['t_start'])
        assert exposure == row['scenario_exposure'], 'stale exposure diagnostic'
        # Independent integral: clip truth to scored boundaries and sum chords.
        for name, start, end in [('overall', 30., 180.),
                                 ('outage_60_90', 60., 90.),
                                 ('outage_120_180', 120., 180.)]:
            mask = (truth.t >= start) & (truth.t <= end)
            distance = np.linalg.norm(np.diff(truth.p[mask, :2], axis=0), axis=1).sum()
            np.testing.assert_allclose(exposure[name]['horizontal_distance_m'],
                                       distance, rtol=1e-13, atol=1e-10)
        checks.append(dict(seed=seed, signed_trace_sha256=hashlib.sha256(trace).hexdigest(),
                           exposure_reproduced=True, independent_chord_integral=True))
    result = dict(candidate_id='scheme_exposure_1796060706074512150', new_work=True,
                  legacy_budget_exact_equal=True, signed_trace_bytes_equal=True,
                  checks=checks, production_changed=False, audit_complete=False,
                  detection='FAIL', confirmed_v08=False)
    (root / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
