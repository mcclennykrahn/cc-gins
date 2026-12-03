"""Paired service audit of optional wheel speed with sensor-only startup."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path

import numpy as np

from ccgins.cli import _build_inputs, _filter_config, load_config
from ccgins.pipeline import run
from ccgins.wheel import WheelSpec, simulate_wheel
from scripts.audit_scheme import budget, consistency_budget, time_bins
from scripts.audit_wheel_fault import faulted
from scripts.audit_wheel_memory import scheduled_sensor


SEEDS = (900, *range(1000021, 1000033))
ARMS = ("base", "before_gap", "continuous", "unflagged_slip", "scale_step")


def wheel_for_arm(wheel, arm):
    if arm == "base":
        return None
    if arm == "unflagged_slip":
        return faulted(wheel, "slip_135_165")
    if arm == "scale_step":
        sensor = scheduled_sensor(wheel, "continuous")
        sensor.speed[sensor.t >= 120.] *= 1.02
        return sensor
    return scheduled_sensor(wheel, arm)


def experiment(raw, seed, wheel_spec):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    t_start = raw["metrics"]["t_start"]
    wheel = simulate_wheel(truth, wheel_spec, seed)
    for arm in ARMS:
        sensor = wheel_for_arm(wheel, arm)
        cfg = replace(_filter_config(raw), startup="sensor", wheel_scale_state=sensor is not None)
        log = run(truth, imu, gnss, spec, gs, cfg, odometry=sensor)
        startup = log.extra["startup"]
        timely = startup["status"] == "ok" and startup["t"] <= t_start
        row = dict(seed=seed, arm=arm, startup_status=startup["status"],
                   startup_reason=startup["reason"], startup_time=startup["t"], timely=timely)
        if timely:
            expected = truth.t[::10]
            np.testing.assert_array_equal(log.t[log.t > t_start], expected[expected > t_start])
            error = log.p_est - log.p_true
            row["first_scored_epoch"] = float(log.t[log.t >= t_start][0])
            row["segments"] = budget(
                log.t, error, gs.outages, t_start, scenario_end=truth.t[-1])
            row["consistency"] = consistency_budget(
                log.t, error, log.P_pos, gs.outages, t_start, scenario_end=truth.t[-1])
            row["bins"] = time_bins(log.t, error, t_start, truth.t[-1])
        yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    raw = load_config("configs/example_sim.yaml")
    spec = WheelSpec()
    wheel_spec = asdict(spec)
    wheel_spec["lever_arm"] = spec.lever_arm.tolist()
    result = dict(config=raw, seeds=SEEDS, wheel_spec=wheel_spec, startup="sensor",
                  slip_window=[135., 165.], slip_multiplier=1.05,
                  scale_step_start=120., scale_step_multiplier=1.02, rows=[])
    for seed in SEEDS:
        for row in experiment(raw, seed, spec):
            result["rows"].append(row)
            path = args.out / "wheel_service.json"
            pending = path.with_suffix(".tmp")
            pending.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
            pending.replace(path)
        print(seed, result["rows"][-1]["startup_status"], flush=True)


if __name__ == "__main__":
    main()
