"""Post-processing scenario exposure from piecewise-linear truth positions.

Distance uses truth chords, not the commanded vmax or an estimator observation.
Fractional interval boundaries apportion each chord by its elapsed overlap.
"""
import numpy as np

from ccgins.metrics import unique_outage_labels
from ccgins.timing import outage_end


def exposure_budget(t, p, outages, t_start=30.):
    t, p = np.asarray(t, float), np.asarray(p, float)
    if (t.ndim != 1 or len(t) < 2 or p.shape != (len(t), 3)
            or not np.isfinite(t).all() or not np.isfinite(p).all()
            or t[0] < 0 or np.any(np.diff(t) <= 0)
            or not np.isfinite(t_start) or not t[0] <= t_start <= t[-1]):
        raise ValueError('finite ordered truth and an in-range scoring start required')
    outages = list(outages)
    windows = [(s, outage_end(s, d)) for s, d in outages]
    if t_start == t[-1]:
        return {}
    boundaries = sorted({float(t_start), float(t[-1])} | {
        float(x) for s, e in windows for x in (s, e) if t_start < x < t[-1]})
    available = [(a, b) for a, b in zip(boundaries[:-1], boundaries[1:])
                 if not any(s <= a < e for s, e in windows)]
    labels = unique_outage_labels([f'outage_{s:g}_{e:g}' for s, e in windows])
    intervals = {'overall': [(t_start, t[-1])], 'available': available}
    intervals.update({label: [(max(s, t_start), min(e, t[-1]))]
                      for label, (s, e) in zip(labels, windows)})
    available_labels = unique_outage_labels([f'available_{a:g}_{b:g}' for a, b in available])
    intervals.update({label: [(a, b)] for label, (a, b) in zip(available_labels, available)})
    step = np.diff(t)
    with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
        delta = np.diff(p[:, :2], axis=0)
        speed = np.hypot(delta[:, 0], delta[:, 1]) / step
    if not np.isfinite(speed).all():
        raise ValueError('finite derived horizontal speeds required')
    rows = {}
    for name, spans in intervals.items():
        weights = np.zeros(len(step))
        for a, b in spans:
            weights += np.maximum(0., np.minimum(t[1:], b) - np.maximum(t[:-1], a))
        duration = weights.sum()
        if duration > 0:
            # Normalize before summation/squaring to avoid intermediate overflow.
            active = weights > 0
            segment_speed = speed[active]
            scale = segment_speed.max()
            scaled = segment_speed / scale if scale else segment_speed
            normalized_weights = weights[active] / duration
            mean = normalized_weights @ scaled
            rms = np.sqrt(normalized_weights @ scaled**2)
            with np.errstate(over='ignore', invalid='ignore'):
                distance = mean * scale * duration
            if not np.isfinite(distance):
                raise ValueError('finite derived horizontal distance required')
            rows[name] = dict(duration_s=float(duration),
                horizontal_distance_m=float(distance),
                mean_horizontal_speed_mps=float(mean * scale),
                rms_horizontal_speed_mps=float(rms * scale),
                max_horizontal_chord_speed_mps=float(speed[weights > 0].max()),
                slow_time_s=float(weights[speed <= .5].sum()))
    return rows
