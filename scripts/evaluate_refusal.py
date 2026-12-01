"""Evaluate the pre-registered covariance-based refusal rule (results/cc_scheme_audit/divergence_refusal/protocol.json).

PL(t) = k * sqrt(chi2_2(0.999)) * sigma_max(t). Output is refused (latched) from the first in-outage
epoch with PL >= AL. Misleading epoch: not refused and horizontal error >= AL. k is selected per
IMU on the TRAIN rows only (smallest k in K_GRID with zero misleading epochs); the test rows are
then scored with that k and with k=1.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import chi2

K_GRID = (1.0, 1.5, 2.0, 3.0, 4.0, 6.0)
AL = 20.0
Q999 = float(np.sqrt(chi2.ppf(0.999, 2)))


def score_outage(row, k, al=AL):
    err = np.asarray(row['err'], float); sig = np.asarray(row['sig'], float)
    pl = k * Q999 * sig
    hit = np.flatnonzero(pl >= al)
    i_ref = int(hit[0]) if len(hit) else len(err)          # epochs [i_ref:] refused
    avail = err[:i_ref]
    mi = int((avail >= al).sum())
    first_bad = np.flatnonzero(err >= al)
    return dict(refused=i_ref < len(err), n=len(err), n_avail=i_ref, mi_epochs=mi,
                bad=bool(len(first_bad)),
                caught=bool(len(first_bad)) and i_ref <= int(first_bad[0]),
                lead_s=(float(row['err_t'][first_bad[0]] - row['err_t'][i_ref])
                        if len(first_bad) and i_ref <= int(first_bad[0]) else None))


def summarize(rows, k, al=AL):
    s = [score_outage(r, k, al) for r in rows]
    n = sum(x['n'] for x in s)
    leads = [x['lead_s'] for x in s if x['lead_s'] is not None]
    return dict(k=k, outages=len(s), refused=sum(x['refused'] for x in s),
                mi_outages=sum(x['mi_epochs'] > 0 for x in s), mi_epochs=sum(x['mi_epochs'] for x in s),
                bad_outages=sum(x['bad'] for x in s), bad_caught=sum(x['caught'] for x in s),
                availability=(sum(x['n_avail'] for x in s) / n) if n else float('nan'),
                median_lead_s=float(np.median(leads)) if leads else None)


def select_k(train_rows, al=AL):
    for k in K_GRID:
        if summarize(train_rows, k, al)['mi_epochs'] == 0:
            return k, True
    return K_GRID[-1], False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('rows', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    rows = json.loads(a.rows.read_text())['rows']
    res = {}
    for imu in sorted({r['imu'] for r in rows}):
        tr = [r for r in rows if r['imu'] == imu and r['half'] == 'train']
        te = [r for r in rows if r['imu'] == imu and r['half'] == 'test']
        k, ok = select_k(tr)
        res[imu] = dict(k_selected=k, train_zero_mi=ok, train=summarize(tr, k), train_k1=summarize(tr, 1.0),
                        test=summarize(te, k), test_k1=summarize(te, 1.0),
                        test_pass=summarize(te, k)['mi_outages'] == 0)
    a.out.write_text(json.dumps(dict(AL=AL, K_GRID=K_GRID, per_imu=res), indent=1) + '\n')
    for imu, r in res.items():
        print(imu, 'k', r['k_selected'], 'train_ok', r['train_zero_mi'], '| test', r['test'], '| test k=1', r['test_k1'],
              '| PASS' if r['test_pass'] else '| FAIL')


if __name__ == '__main__':
    main()
