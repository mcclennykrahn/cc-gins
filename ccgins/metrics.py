"""Evaluation metrics: RMSE, outage errors, NEES and 95% coverage."""
from __future__ import annotations

from collections import Counter

import numpy as np

from .timing import at_or_after, in_window, outage_end

CHI2_2_95 = 5.991464547107979


def horizontal_errors(log):
    return log.p_est[:, :2] - log.p_true[:, :2]


def outage_suffix(start, duration, outages):
    """Preserve duration keys and distinguish repeated durations by start epoch."""
    suffix = f"{int(duration)}s"
    if sum(int(d) == int(duration) for _, d in outages) > 1:
        suffix += f"_start_{start:g}s"
    return suffix


def unique_outage_labels(labels):
    """Keep legacy labels when unique; retain every colliding window by index.

    Integer durations and compact float formatting are lossy. In particular,
    equal starts do not distinguish nested fractional-duration outages.
    The window index is zero-based in the supplied outage list.
    """
    counts = Counter(labels)
    return [f"{label}_window_{i}" if counts[label] > 1 else label
            for i, label in enumerate(labels)]


def summarize(log, outages, t_start: float = 60.0) -> dict:
    if not np.isfinite(t_start) or t_start < 0:
        raise ValueError("scoring start must be finite and non-negative")
    t, estimated, truth, covariance = map(
        lambda x: np.asarray(x, dtype=float),
        (log.t, log.p_est, log.p_true, log.P_pos))
    if (t.ndim != 1 or estimated.shape != (len(t), 3)
            or truth.shape != (len(t), 3) or covariance.shape != (len(t), 3, 3)
            or not all(np.isfinite(x).all() for x in (t, estimated, truth, covariance))
            or np.any(t < 0) or np.any(np.diff(t) <= 0)):
        raise ValueError("finite aligned scoring histories and ordered nonnegative epochs required")
    m = at_or_after(t, t_start)
    if not m.any():
        raise ValueError("no epochs in scoring window")
    # Invalid covariance can yield negative NEES or turn NaNs into apparent
    # coverage failures. Do not publish either as a valid consistency result.
    if not np.allclose(covariance, covariance.swapaxes(1, 2), rtol=1e-10, atol=1e-12):
        raise ValueError("symmetric position covariance required for scoring")
    # Cholesky reads only one triangle. Validate and score the same symmetric
    # matrix, including when the asymmetry above is only floating-point noise.
    covariance = 0.5 * covariance + 0.5 * covariance.swapaxes(1, 2)
    try:
        np.linalg.cholesky(covariance)
    except np.linalg.LinAlgError as exc:
        raise ValueError("positive definite position covariance required for scoring") from exc
    # Label construction and window scoring both traverse this collection.
    outages = list(outages)
    # Match simulator/audit semantics before labels can truncate durations or
    # invalid windows can silently disappear from the outage union.
    ends = [outage_end(start, duration) for start, duration in outages]
    e = estimated - truth
    eh = np.linalg.norm(e[:, :2], axis=1)
    out = {
        "rmse_h": float(np.sqrt(np.mean(eh[m] ** 2))),
        "rmse_3d": float(np.sqrt(np.mean(np.sum(e[m] ** 2, axis=1)))),
        "runtime_us": log.runtime_per_step_us,
    }
    # consistency (position, nav frame)
    Ph = covariance[:, :2, :2]
    nees_h = np.einsum("ni,nij,nj->n", e[:, :2], np.linalg.inv(Ph), e[:, :2])
    nees_3 = np.einsum("ni,nij,nj->n", e, np.linalg.inv(covariance), e)
    out["anees_pos"] = float(np.mean(nees_3[m]) / 3.0)
    out["coverage95_h"] = float(np.mean(nees_h[m] <= CHI2_2_95))
    in_out = np.zeros_like(m)
    suffixes = unique_outage_labels([outage_suffix(s, d, outages) for s, d in outages])
    for (s, d), end, suffix in zip(outages, ends, suffixes):
        w = m & in_window(t, s, end)
        in_out |= w
        out[f"max_err_outage_{suffix}"] = float(eh[w].max()) if w.any() else None
        out[f"end_err_outage_{suffix}"] = float(eh[w][-1]) if w.any() else None
    if in_out.any():
        out["coverage95_h_outage"] = float(np.mean(nees_h[in_out] <= CHI2_2_95))
        out["anees_pos_outage"] = float(np.mean(nees_3[in_out]) / 3.0)
    return out
