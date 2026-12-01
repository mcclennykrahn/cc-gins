"""Reproducible segment error budget; no tuning or truth-fed filter updates."""
import argparse
import json
from pathlib import Path
import numpy as np
from ccgins.cli import load_config, _build_inputs, _filter_config
from ccgins.pipeline import run
from ccgins.filters import mechanize
from ccgins.sim import G_NAV
from ccgins.metrics import CHI2_2_95, unique_outage_labels
from ccgins.timing import at_or_after, in_window, outage_end
from scripts.audit_drift_prior import endpoint_prior
from scripts.audit_exposure import exposure_budget


def _scenario_end(t, t_start, scenario_end):
    """Sparse observations may stop early, but cannot outlive the scenario."""
    t = np.asarray(t, dtype=float)
    if (t.ndim != 1 or not len(t) or not np.isfinite(t).all()
            or t[0] < 0 or np.any(np.diff(t) <= 0)
            or not np.isfinite(t_start) or t_start < 0):
        raise ValueError('finite nonnegative ordered epochs and scoring start required')
    end = float(t[-1]) if scenario_end is None else float(scenario_end)
    if (not np.isfinite(end) or end < t_start
            or not at_or_after(end, t[-1])):
        raise ValueError('scenario end must be finite and cover scoring start and logged epochs')
    return t, end


def segment_masks(t, outages, t_start=30., *, scenario_end=None):
    """Half-open outages, with a separate row for a logged scenario endpoint."""
    t, end = _scenario_end(t, t_start, scenario_end)
    outages = list(outages)
    for start, duration in outages:
        outage_end(start, duration)
    selected = at_or_after(t, t_start)
    outage = np.zeros(len(t), dtype=bool)
    masks = {}
    labels = unique_outage_labels([f'outage_{s:g}_{s+d:g}' for s, d in outages])
    for (start, duration), label in zip(outages, labels):
        mask = in_window(t, start, start + duration)
        outage |= mask
        masks[label] = mask & selected
    masks['available'] = selected & ~outage
    masks['overall'] = selected
    # Disjoint available intervals expose recovery transients.
    boundaries = sorted({t_start, end} | {
        float(x) for start, duration in outages for x in (start, start + duration)
        if t_start <= x <= end
    })
    available = []
    for a, b in zip(boundaries[:-1], boundaries[1:]):
        mask = selected & ~outage & in_window(t, a, b)
        if mask.any():
            available.append((f'available_{a:g}_{b:g}', mask))
    labels = unique_outage_labels([label for label, _ in available])
    for label, (_, mask) in zip(labels, available):
        masks[label] = mask
    terminal = masks['available'] & at_or_after(t, end)
    if terminal.any():
        masks['terminal_available'] = terminal
    return masks


def _scoring_inputs(t, error, t_start):
    """Reject corrupt histories rather than serializing undefined RMS evidence."""
    t, error = np.asarray(t, dtype=float), np.asarray(error, dtype=float)
    if (t.ndim != 1 or error.shape != (len(t), 3)
            or not np.isfinite(t).all() or not np.isfinite(error).all()
            or not np.isfinite(t_start) or t_start < 0
            or np.any(np.diff(t) <= 0)):
        raise ValueError('finite aligned Nx3 errors and strictly increasing times required')
    if not len(t) or not at_or_after(t, t_start).any():
        raise ValueError('no epochs in scoring window')
    return t, error


def budget(t, error, outages, t_start=30., *, scenario_end=None):
    t, error = _scoring_inputs(t, error, t_start)
    masks = segment_masks(t, outages, t_start, scenario_end=scenario_end)
    total = np.sum(error[masks['overall'], :2]**2)
    rows = {}
    for name, mask in masks.items():
        if mask.any():
            rows[name] = _error_summary(error[mask], total)
    return rows


def _error_summary(e, total):
    h2 = np.sum(e[:, :2]**2, axis=1)
    return dict(n=len(e), rmse_h=float(np.sqrt(h2.mean())),
                rmse_v=float(np.sqrt(np.mean(e[:, 2]**2))),
                max_h=float(np.sqrt(h2.max())), end_h=float(np.sqrt(h2[-1])),
                horizontal_sse_fraction=float(h2.sum()/total) if total else None)


def heading_budget(t, error, rotations, outages, t_start=30., *, scenario_end=None):
    """Diagnostic only: project horizontal position error onto true body heading.

    Truth is used only after filtering. Heading is the horizontal projection of
    body x; this is neither a velocity direction nor an added observation.
    """
    t, error = _scoring_inputs(t, error, t_start)
    rotations = np.asarray(rotations, dtype=float)
    if (rotations.shape != (len(t), 3, 3) or not np.isfinite(rotations).all()
            or not np.allclose(rotations.swapaxes(1, 2) @ rotations, np.eye(3),
                               atol=1e-8, rtol=0)
            or not np.allclose(np.linalg.det(rotations), 1., atol=1e-8, rtol=0)):
        raise ValueError('aligned body-to-navigation rotation matrices required')
    forward = rotations[:, :2, 0]
    norm = np.linalg.norm(forward, axis=1)
    if np.any(norm < 1e-8):
        raise ValueError('horizontal body heading is undefined')
    forward = forward / norm[:, None]
    left = np.column_stack([-forward[:, 1], forward[:, 0]])
    along = np.sum(error[:, :2] * forward, axis=1)
    across = np.sum(error[:, :2] * left, axis=1)
    masks = segment_masks(t, outages, t_start, scenario_end=scenario_end)
    return {name: dict(n=int(mask.sum()),
                      rmse_along=float(np.sqrt(np.mean(along[mask]**2))),
                      rmse_across=float(np.sqrt(np.mean(across[mask]**2))))
            for name, mask in masks.items() if mask.any()}


def gnss_reference_budget(truth, gnss, gs, t_start):
    """Score valid antenna observations, preserving the scenario's boundaries.

    Sparse GNSS epochs must not redefine the scenario end or available intervals.
    Missing fixes provide no GNSS-only outage estimate; never interpolate them.
    """
    mask = gnss.valid & at_or_after(gnss.t, t_start)
    if not mask.any():
        return None
    antenna = truth.p[gnss.idx] + np.einsum('nij,j->ni', truth.R[gnss.idx], gs.lever_arm)
    return budget(gnss.t[mask], (gnss.pos-antenna)[mask], gs.outages, t_start,
                  scenario_end=truth.t[-1])


def time_bins(t, error, t_start, scenario_end):
    """Partition scored epochs into half-open intervals and a terminal sample."""
    t, error = _scoring_inputs(t, error, t_start)
    t, scenario_end = _scenario_end(t, t_start, scenario_end)
    selected = at_or_after(t, t_start)
    total = np.sum(error[selected, :2]**2)
    boundaries = np.r_[np.arange(t_start, scenario_end, 10.), scenario_end]
    rows = []
    for start, end in zip(boundaries[:-1], boundaries[1:]):
        mask = in_window(t, start, end)
        if mask.any():
            rows.append(dict(start=float(start), end=float(end), **_error_summary(error[mask], total)))
    terminal = selected & at_or_after(t, scenario_end)
    if terminal.any():
        rows.append(dict(start=float(scenario_end), terminal=True,
                         **_error_summary(error[terminal], total)))
    return rows


def consistency_budget(t, error, covariance, outages, t_start=30., *, scenario_end=None):
    """Position posterior consistency at the scored IMU origin and logged epoch.

    Epoch fractions are descriptive for one correlated trajectory, not independent
    Bernoulli trials or confidence bounds on future outages. Fail on invalid
    covariance rather than silently dropping the least credible epochs.
    """
    t, error, covariance = map(np.asarray, (t, error, covariance))
    if (t.ndim != 1 or t.size == 0 or error.shape != (len(t), 3)
            or covariance.shape != (len(t), 3, 3)
            or not all(np.isfinite(x).all() for x in (t, error, covariance))):
        raise ValueError('finite aligned times, position errors and 3x3 covariances required')
    if not np.allclose(covariance, covariance.swapaxes(1, 2), rtol=1e-10, atol=1e-12):
        raise ValueError('symmetric position covariance required')
    # Cholesky also verifies positive definiteness of the complete 3D covariance.
    try:
        white3 = np.linalg.solve(np.linalg.cholesky(covariance), error[..., None])[..., 0]
        whiteh = np.linalg.solve(np.linalg.cholesky(covariance[:, :2, :2]),
                                 error[:, :2, None])[..., 0]
    except np.linalg.LinAlgError as exc:
        raise ValueError('positive definite position covariance required') from exc
    nh = np.sum(whiteh**2, axis=1)
    n3 = np.sum(white3**2, axis=1)
    nv = error[:, 2]**2 / covariance[:, 2, 2]
    masks = segment_masks(t, outages, t_start, scenario_end=scenario_end)
    if not masks['overall'].any():
        raise ValueError('no epochs in scoring window')
    return {name: dict(n=int(mask.sum()),
                      anees_h=float(nh[mask].mean()/2),
                      anees_pos=float(n3[mask].mean()/3),
                      coverage95_h=float((nh[mask] <= CHI2_2_95).mean()),
                      coverage95_v=float((nv[mask] <= 3.841458820694124).mean()),
                      rms_predicted_h=float(np.sqrt(np.trace(
                          covariance[mask, :2, :2], axis1=1, axis2=2).mean())),
                      rms_predicted_v=float(np.sqrt(covariance[mask, 2, 2].mean())))
            for name, mask in masks.items() if mask.any()}


def contained_steps(truth, start, duration, *, truncate_end=False, allow_empty=False):
    """Indices bounding complete IMU steps contained in a requested interval."""
    end = start + duration
    if duration <= 0 or not np.isfinite([start, end]).all():
        raise ValueError("pure INS outage must have finite bounds and positive duration")
    truncated = not at_or_after(truth.t[-1], end)
    if not at_or_after(start, truth.t[0]) or (truncated and not truncate_end):
        raise ValueError("pure INS outage must lie within the truth trajectory")
    if truncated:
        end = truth.t[-1]
        if at_or_after(start, end):
            return None
    first = int(np.flatnonzero(at_or_after(truth.t, start))[0])
    last = int(np.flatnonzero(at_or_after(truth.t, end))[0])
    if not at_or_after(end, truth.t[last]):
        last -= 1
    if last <= first:
        if truncated or allow_empty:
            return None
        raise ValueError("pure INS outage contains no complete IMU step")
    return first, last


def pure_ins_budget(truth, imu, outages, *, earth=None, truncate_end=False,
                    allow_empty=False):
    """Propagate complete steps inside requested outages; report actual grid bounds.

    Narrow off-grid bounds rather than inventing fractional IMU samples.
    With truncate_end, mark outages extending beyond the final truth epoch.
    With allow_empty, record zero steps when no complete interval is available.
    This is an exact-truth-initialized diagnostic, never an online result.
    """
    if earth is None:
        earth = {'w_ie': None, 'g': G_NAV}
    rows = []
    for start, duration in outages:
        bounds = contained_steps(truth, start, duration, truncate_end=truncate_end,
                                 allow_empty=allow_empty)
        row = dict(start=start, duration=duration)
        if not at_or_after(truth.t[-1], start + duration):
            row['right_censored'] = True
        if bounds is None:
            rows.append(dict(row, n_steps=0))
            continue
        first, last = bounds
        R, v, p = truth.R[first].copy(), truth.v[first].copy(), truth.p[first].copy()
        errors = []
        for k in range(first, last):
            R, v, p = mechanize(R, v, p, imu.gyro[k], imu.accel[k], truth.dt,
                                earth=earth)
            errors.append(p - truth.p[k + 1])
        e = np.asarray(errors)
        rows.append(dict(row,
            actual_start=float(truth.t[first]), actual_end=float(truth.t[last]),
            propagated_duration=float(truth.t[last] - truth.t[first]), n_steps=last-first,
            rmse_h=float(np.sqrt(np.mean(np.sum(e[:, :2]**2, axis=1)))),
            rmse_v=float(np.sqrt(np.mean(e[:, 2]**2))),
            end_h=float(np.linalg.norm(e[-1, :2])), end_v=float(abs(e[-1, 2])),
            mean_speed=float(np.mean(truth.v_body[first:last, 0]))))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--config', default='configs/example_sim_white.yaml')
    ap.add_argument('--seeds', type=int, nargs='+', default=[900, 49501, 49502])
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    raw = load_config(args.config)
    t_start = float(raw.get('metrics', {}).get('t_start', 60.))
    if not np.isfinite(t_start) or t_start < 0:
        raise ValueError('metrics.t_start must be finite and non-negative')
    result = dict(config=raw, scoring=f'IMU origin, same logged epoch; t>={t_start:g}; half-open outages', rows=[])
    cfg = _filter_config(raw)
    for seed in args.seeds:
        truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
        log = run(truth, imu, gnss, spec, gs, cfg)
        error = log.p_est-log.p_true
        truth_idx = np.searchsorted(truth.t, log.t)
        if (np.any(truth_idx >= len(truth.t))
                or not np.array_equal(truth.t[truth_idx], log.t)):
            raise ValueError('heading diagnostic requires exact logged truth epochs')
        reference = gnss_reference_budget(truth, gnss, gs, t_start)
        row = dict(seed=seed, segments=budget(log.t, error, gs.outages, t_start,
                                             scenario_end=truth.t[-1]),
                   gnss_only=(reference['overall'] if reference else None),
                   gnss_only_segments=reference)
        row['position_consistency'] = consistency_budget(
            log.t, error, log.P_pos, gs.outages, t_start, scenario_end=truth.t[-1])
        row['heading_error'] = heading_budget(
            log.t, error, truth.R[truth_idx], gs.outages, t_start,
            scenario_end=truth.t[-1])
        row['pure_ins_truth_initialized'] = pure_ins_budget(truth, imu, gs.outages,
                                                           earth=cfg.earth_model(),
                                                           truncate_end=True,
                                                           allow_empty=True)
        row['flat_unaided_endpoint_priors'] = [
            dict(start=ins['start'], at_mean_speed=endpoint_prior(
                spec, ins['propagated_duration'], truth.dt, ins['mean_speed']),
                at_20mps=endpoint_prior(spec, ins['propagated_duration'], truth.dt, 20.))
            for ins in row['pure_ins_truth_initialized'] if ins['n_steps'] > 0]
        row['bins'] = time_bins(log.t, error, t_start, truth.t[-1])
        row['scenario_exposure'] = exposure_budget(truth.t, truth.p, gs.outages, t_start)
        result['rows'].append(row)
        np.savetxt(out/f'errors_{seed}.csv', np.column_stack([log.t,error]),
                   delimiter=',', header='t,error_e,error_n,error_u', comments='')
        (out/'budget.json').write_text(json.dumps(result, indent=2)+'\n')
        print(seed, row['segments'], flush=True)

if __name__ == '__main__':
    main()
