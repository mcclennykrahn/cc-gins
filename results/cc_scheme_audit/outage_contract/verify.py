"""Verify valid-outage production metrics and fresh segment budgets against parent."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import types
import numpy as np
from ccgins.cli import load_config, _build_inputs, _filter_config
from ccgins.pipeline import run
from ccgins.metrics import summarize


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--evidence', type=Path, required=True)
    args = ap.parse_args()
    root = args.evidence
    parent = 'd616ec38e515b1fd43c99acf852c1ca2f21472b9'
    old = types.ModuleType('ccgins._parent_metrics')
    old.__package__ = 'ccgins'
    exec(subprocess.check_output(['git', 'show', f'{parent}:ccgins/metrics.py'], text=True), old.__dict__)
    raw = load_config('configs/example_sim.yaml')
    config = _filter_config(raw)
    rows = []
    for seed in (900, 179001, 179002):
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        log = run(truth, imu, gnss, spec, gs, config)
        before = old.summarize(log, gs.outages, t_start=30.)
        after = summarize(log, gs.outages, t_start=30.)
        assert before == after
        differences = {}
        for key in before:
            if key.startswith(('anees_', 'coverage95_')):
                np.testing.assert_allclose(before[key], after[key], rtol=1e-10, atol=1e-12)
                differences[key] = abs(before[key] - after[key])
            else:
                assert before[key] == after[key], key
        assert before['rmse_h'] == json.loads((root/'before/budget.json').read_text())['rows'][len(rows)]['segments']['overall']['rmse_h']
        rows.append(dict(seed=seed, production_before=before, production_after=after,
                         consistency_absolute_differences=differences,
                         minimum_covariance_eigenvalue=float(np.linalg.eigvalsh(log.P_pos).min()),
                         maximum_covariance_asymmetry=float(np.max(np.abs(log.P_pos-log.P_pos.swapaxes(1, 2))))))
    assert (root/'before/budget.json').read_bytes() == (root/'after/budget.json').read_bytes()
    hashes = {}
    for seed in (900, 179001, 179002):
        a, b = [root/f'{phase}/errors_{seed}.csv' for phase in ('before', 'after')]
        assert a.read_bytes() == b.read_bytes()
        hashes[str(seed)] = hashlib.sha256(a.read_bytes()).hexdigest()
    (root/'verification.json').write_text(json.dumps(dict(
        parent=parent, identical_budgets=True, identical_error_histories=True,
        history_sha256=hashes, identical_navigation_metrics=True, identical_production_metrics_except_runtime=True,
        consistency_matches_within_tolerance=True,
        consistency_tolerance=dict(rtol=1e-10, atol=1e-12), rows=rows), indent=2)+'\n')


if __name__ == '__main__':
    main()
