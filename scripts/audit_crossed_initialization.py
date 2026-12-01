"""Cross initialization draws with fixed sensor/trajectory draws; descriptive only."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from scripts.audit_scheme import budget, heading_budget, time_bins


def summarize_heading_crossed(rows):
    """Within-scenario directional ranges, without treating cells as tail samples."""
    summarize_crossed(rows)  # Require a complete, unique crossed design.
    result = {}
    for row in rows:
        if set(row['heading_error']) != set(row['segments']):
            raise ValueError('directional and horizontal segments must match')
        for name, segment in row['segments'].items():
            direction = row['heading_error'][name]
            a, c = direction['rmse_along'], direction['rmse_across']
            if (not np.isfinite([a, c]).all() or min(a, c) < 0
                    or direction['n'] != segment['n']
                    or not np.isclose(a*a+c*c, segment['rmse_h']**2,
                                      rtol=1e-10, atol=1e-12)):
                raise ValueError('directional energy must equal horizontal energy')
            cell = result.setdefault(str(row['seed']), {}).setdefault(name, [])
            cell.append(dict(init_seed=row['init_seed'], rmse_along=a, rmse_across=c,
                             along_energy_fraction=a*a/(a*a+c*c) if a*a+c*c else None))
    return result


def summarize_crossed(rows):
    """Conditional ranges within scenario; crossed cells are not independent runs."""
    keys = [(r['seed'], r['init_seed']) for r in rows]
    if not keys or len(set(keys)) != len(keys):
        raise ValueError('require nonempty unique scenario/initialization cells')
    seeds = sorted({s for s, _ in keys})
    inits = sorted({i for _, i in keys})
    if set(keys) != {(s, i) for s in seeds for i in inits}:
        raise ValueError('require a complete crossed grid')
    result = {}
    for seed in seeds:
        cells = [r for r in rows if r['seed'] == seed]
        names = set(cells[0]['segments'])
        if any(set(r['segments']) != names for r in cells):
            raise ValueError('inconsistent segment names')
        result[str(seed)] = {}
        for name in sorted(names):
            values = np.asarray([r['segments'][name]['rmse_h'] for r in cells])
            if not np.isfinite(values).all() or (values < 0).any():
                raise ValueError('invalid horizontal RMSE')
            result[str(seed)][name] = dict(min=float(values.min()),
                max=float(values.max()), span=float(np.ptp(values)))
    return dict(n_scenarios=len(seeds), n_initializations=len(inits),
                n_cells=len(rows), conditional_horizontal_rmse=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--config', default='configs/example_sim_white.yaml')
    parser.add_argument('--seeds', type=int, nargs='+', default=[900, 112001, 112002])
    parser.add_argument('--init-seeds', type=int, nargs='+', default=[0, 112101, 112102])
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds) or len(set(args.init_seeds)) != len(args.init_seeds):
        parser.error('duplicate seeds')
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config(args.config)
    result = dict(candidate_id='scheme_crossed_initialization', config=raw, rows=[],
        scope='Truth-relative initialization sensitivity, not sensor-only alignment. Cells share sensor draws within scenario and initialization draws across scenarios; no independent tail sample or additive attribution.')
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        for init in args.init_seeds:
            cfg = replace(_filter_config(raw), init_seed=init)
            log = run(truth, imu, gnss, spec, gs, cfg)
            error = log.p_est - log.p_true
            segments = budget(log.t, error, gs.outages, raw['metrics']['t_start'],
                              scenario_end=truth.t[-1])
            idx = np.searchsorted(truth.t, log.t)
            if (np.any(idx >= len(truth.t)) or not np.array_equal(truth.t[idx], log.t)):
                raise ValueError('heading diagnostic requires exact logged truth epochs')
            result['rows'].append(dict(seed=seed, init_seed=init, segments=segments,
                heading_error=heading_budget(log.t, error, truth.R[idx], gs.outages,
                    raw['metrics']['t_start'], scenario_end=truth.t[-1]),
                bins=time_bins(log.t, error, raw['metrics']['t_start'], truth.t[-1])))
            np.savez_compressed(args.out/f'trace_{seed}_{init}.npz', t=log.t, error=error)
            (args.out/'crossed.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
            print(seed, init, segments['overall']['rmse_h'], flush=True)
    result['summary'] = summarize_crossed(result['rows'])
    result['heading_summary'] = summarize_heading_crossed(result['rows'])
    (args.out/'crossed.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
