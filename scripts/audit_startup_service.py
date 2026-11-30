"""Run-weighted startup availability and paired navigation screens.

Frozen descriptive engineering screens from the earlier whole-scheme audit;
these are not acceptance gates or confidence bounds. A refused startup has no
navigation error and never counts as a successful service outcome.
"""
import numpy as np


SCREENS_H_M = {'available': 2., 'outage_60_90': 5., 'outage_120_180': 15.}


def summarize(rows):
    """Keep all attempts in service denominators and pair only identical epochs."""
    if not rows or len({r['seed'] for r in rows}) != len(rows):
        raise ValueError('nonempty distinct scenario seeds required')
    usable = []
    for row in rows:
        status = row['causal']['status']
        if status not in ('diagnostic', 'unavailable_before_scoring'):
            raise ValueError('unknown startup outcome')
        for segment in SCREENS_H_M:
            arms = ['baseline', 'causal'] if status == 'diagnostic' else ['baseline']
            for arm in arms:
                record = row[arm]['segments'][segment]
                epochs = np.asarray(row[arm]['segment_epochs'][segment], dtype=float)
                if (epochs.ndim != 1 or len(epochs) != record['n']
                        or not np.isfinite(epochs).all() or np.any(np.diff(epochs) <= 0)):
                    raise ValueError('finite strictly increasing segment epochs matching counts required')
                values = [record[k] for k in ('rmse_h', 'rmse_v', 'max_h')]
                if not np.isfinite(values).all() or min(values) < 0 or record['n'] <= 0:
                    raise ValueError('finite nonnegative segment errors and positive counts required')
            if status == 'diagnostic' and not np.array_equal(
                    row['baseline']['segment_epochs'][segment],
                    row['causal']['segment_epochs'][segment]):
                raise ValueError('paired segment epochs must match exactly')
        if status == 'diagnostic':
            usable.append(row)
    result = dict(attempted=len(rows), available=len(usable),
                  unavailable=len(rows)-len(usable), segments={})
    for segment, threshold in SCREENS_H_M.items():
        passed = [r for r in usable if r['causal']['segments'][segment]['rmse_h'] <= threshold]
        baseline_pass = sum(r['baseline']['segments'][segment]['rmse_h'] <= threshold for r in rows)
        delta = [r['causal']['segments'][segment]['rmse_h']
                 - r['baseline']['segments'][segment]['rmse_h'] for r in usable]
        result['segments'][segment] = dict(
            screen_h_rmse_m=threshold, baseline_passes_all_attempts=int(baseline_pass),
            causal_passes=len(passed), conditional_denominator=len(usable),
            service_denominator=len(rows),
            causal_conditional_pass_fraction=len(passed)/len(usable) if usable else None,
            causal_service_pass_fraction=len(passed)/len(rows),
            paired_h_rmse_delta_m=(dict(min=float(min(delta)), median=float(np.median(delta)),
                                       max=float(max(delta))) if delta else None))
    result['all_screens_service_passes'] = sum(all(
        r['causal']['segments'][s]['rmse_h'] <= v for s, v in SCREENS_H_M.items()) for r in usable)
    return result
