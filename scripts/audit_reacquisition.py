"""Measure sustained horizontal recovery on retained independent online traces."""
import argparse
import json
from pathlib import Path

import numpy as np

from ccgins.timing import in_window
from scripts.audit_outage_tails import SEEDS, success_interval


def recovery(t, error):
    """First fully observed one-second window at or below 1 m, on the 10 Hz log."""
    mask = in_window(t, 90., 120.)
    epochs = t[mask]
    expected = 90. + np.arange(300) / 10.
    if epochs.shape != expected.shape or not np.allclose(epochs, expected, rtol=0, atol=1e-8):
        raise ValueError('expected complete 10 Hz recovery interval')
    h = np.linalg.norm(error[mask, :2], axis=1)
    if not np.isfinite(h).all():
        raise ValueError('nonfinite horizontal error')
    good = np.lib.stride_tricks.sliding_window_view(h, 10).max(axis=1) <= 1.
    first = np.flatnonzero(good)
    return dict(first_window_start_delay_s=float(first[0] / 10.) if first.size else None,
                first_fix_h_m=float(h[0]), last_logged_h_m=float(h[-1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('traces', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    rows = []
    for seed in SEEDS:
        with np.load(args.traces / f'trace_{seed}.npz') as trace:
            rows.append(dict(seed=seed, **recovery(trace['t'], trace['error'])))
    counts = {}
    for deadline in (0, 1, 5, 10, 29):
        n = sum(r['first_window_start_delay_s'] is not None and
                r['first_window_start_delay_s'] <= deadline for r in rows)
        counts[deadline] = dict(count=n, marginal_95_interval=success_interval(n, len(rows)))
    args.output.write_text(json.dumps(dict(rows=rows, by_start_delay_s=counts), indent=2) + '\n')


if __name__ == '__main__':
    main()
