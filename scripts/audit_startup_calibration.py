"""Split-only offline calibration of the experimental startup joint prior.

Fixed 50% shrinkage toward the existing standardized identity; no mean correction,
parameter search, filter change or promotion. Refusals stay in service counts.
Truth-labelled errors may fit the training model only. Test labels score it only.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import chi2


def _rows(payload):
    rows = payload['rows']
    if not rows or len({r['seed'] for r in rows}) != len(rows):
        raise ValueError('nonempty distinct scenario seeds required')
    errors, priors = [], []
    for row in rows:
        if row['status'] == 'unavailable_before_scoring':
            continue
        if row['status'] != 'scored':
            raise ValueError('unknown startup outcome')
        e, p = np.asarray(row['error'], float), np.asarray(row['prior'], float)
        if (e.shape != (15,) or p.shape != (15, 15)
                or not np.isfinite(e).all() or not np.isfinite(p).all()
                or not np.allclose(p, p.T, rtol=1e-10, atol=1e-15)):
            raise ValueError('finite 15D errors and symmetric priors required')
        try:
            np.linalg.cholesky(p)
        except np.linalg.LinAlgError as exc:
            raise ValueError('positive definite priors required') from exc
        errors.append(e)
        priors.append(p)
    if len(errors) < 2:
        raise ValueError('at least two scored startup errors required per split')
    return np.asarray(errors), np.linalg.cholesky(np.asarray(priors))


def evaluate(train, test):
    """Freeze the model using training rows before accessing test errors.

    Coordinates are physical nav attitude/v/p and additive body bg/ba, as in
    audit_startup_prior; this is not a covariance in invariant filter coordinates.
    Score uncentered errors so persistent mean errors remain penalized.
    """
    if set(r['seed'] for r in train['rows']) & set(r['seed'] for r in test['rows']):
        raise ValueError('training and test scenario seeds must be disjoint')
    if train['config'] != test['config'] or train['coordinates'] != test['coordinates']:
        raise ValueError('split configurations and error coordinates must match')
    e, L = _rows(train)
    z = np.linalg.solve(L, e[..., None])[..., 0]
    n_train = len(z)
    model = .5*np.eye(15) + .5*(z.T @ z / len(z))
    factor = np.linalg.cholesky(model)
    logdet = float(2*np.log(np.diag(factor)).sum())
    # Test data cannot alter model, shrinkage, or any centering parameter.
    e, L = _rows(test)
    z = np.linalg.solve(L, e[..., None])[..., 0]
    w = np.linalg.solve(factor, z.T).T
    base, fitted = np.sum(z*z, axis=1), np.sum(w*w, axis=1)
    def summary(q):
        return dict(n=len(q), mean_nees_per_dof=float(q.mean()/15),
                    fraction_inside_nominal95=float(np.mean(q <= chi2.ppf(.95, 15))))
    # Lower Gaussian negative log score is better; constants and original P
    # determinants cancel in this same-row comparison. No accuracy claim.
    delta = .5*(fitted-base+logdet)
    return dict(scope=__doc__, production_changed=False, promoted=False,
                train_attempts=len(train['rows']), train_available=n_train,
                test_attempts=len(test['rows']), test_available=len(e),
                train_seeds=[r['seed'] for r in train['rows']],
                test_seeds=[r['seed'] for r in test['rows']],
                standardized_second_moment_model=model.tolist(),
                baseline=summary(base), calibrated=summary(fitted),
                test_negative_log_score_delta_per_run=delta.tolist(),
                mean_test_negative_log_score_delta=float(delta.mean()),
                warning='Conditional on startup availability; finite synthetic split, not operational or tail validation.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train', type=Path, required=True)
    p.add_argument('--test', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = evaluate(json.loads(args.train.read_text()), json.loads(args.test.read_text()))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
