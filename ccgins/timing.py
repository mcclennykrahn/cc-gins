"""Time-window comparisons for sampled scenario epochs."""
import numpy as np


def outage_end(start: float, duration: float) -> float:
    """Validate an outage and return its representable exclusive end."""
    end = start + duration
    if not (np.isfinite(start) and np.isfinite(end) and 0 <= start < end):
        raise ValueError("outage requires finite boundaries with 0 <= start < end")
    return end


def _lower_boundary(boundary):
    # Grid multiplication and adding outage start to duration can round in
    # opposite directions. Allow two representable values without grid snapping.
    if np.isfinite(boundary):
        return np.nextafter(np.nextafter(boundary, -np.inf), -np.inf)
    return boundary


def at_or_after(t, boundary):
    """Select epochs at or after a boundary, allowing for roundoff."""
    return t >= _lower_boundary(boundary)


def in_window(t, start, end):
    """Select a half-open time window [start, end) with roundoff tolerance."""
    return at_or_after(t, start) & (t < _lower_boundary(end))


def aci_outage_time(reference_age, elapsed):
    """Use elapsed run time for inflation while awaiting the first accepted fix."""
    age = reference_age if np.isfinite(reference_age) else elapsed
    return 0.0 if age < 1.5 else age
