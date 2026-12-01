# Self-review + re-review: heading_sensor

## Self-review
- **Opt-in:** `run(heading=None)` is bit-identical to before. When heading is absent, no
  new motion keys are added (tested).
- **Alignment:** heading epochs must align with the IMU grid; otherwise a ValueError is
  raised.
- **Validity:** updates happen only when `heading.valid`, which is a copy of the GNSS
  validity, so there is no heading in outages.
- **Jacobian:** central differences of yaw(Exp(φ)R) match a first-order perturbation to
  1e-8 (tested). The residual is wrapped to (-π, π].
- **Guard filter B** receives heading like the odometry path. The monitor is off in this
  config.
- **CLI:** the `heading:` keys are validated (unknown keys are rejected). `extra_sensors`
  names the simulated heading.
- **Tests (3), full suite:** 714 passed.
- **Protocol:** written before the 40-seed held-out run. Only seed 993038 was smoke-run
  before it (it is named in the protocol). The fresh seeds 996101-996140 were never used
  before.

## Re-review findings and resolutions
1. **Overconfidence on the held-out set.** Reported prominently, with the two worst seeds.
   No re-tuning on the held-out seeds. The bias-draw inspection is labelled post-hoc and
   partial.
2. **The earlier report quoted 993038 at 11.85 → 10.51 m.** That came from a different
   evaluation (the startup/held-out harness). The numbers here are from
   `experiment_heading.py` under the wheel_stop config and are not compared across
   harnesses.

Outcome: PASS as a labelled separate configuration (self-review and re-review). No
independent reviewer.
