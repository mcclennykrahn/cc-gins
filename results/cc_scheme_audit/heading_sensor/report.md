# Simulated dual-antenna heading sensor: SEPARATE CONFIGURATION (long-stop / short-drive case)

Config: `configs/example_sim_wheel_stop_heading.yaml`, which is `example_sim_wheel_stop.yaml`
plus a `heading:` section. Code: `ccgins/heading.py`, an opt-in `run(..., heading=...)`, and a
`heading:` section in the CLI. Protocol: `protocol.json`, written before the held-out run.
Script: `scripts/experiment_heading.py`.

**Sensor model (assumptions, not fitted to a receiver).**
- A yaw measurement at every *valid* GNSS epoch, so it dies in GNSS outages like the
  position fix.
- 0.3° white noise plus an unmodelled constant mounting bias ~ N(0, 0.1°).
- The filter uses hypot(0.3, 0.1)° as a white sigma.
- The update is h = yaw(R) with a numerical right-invariant Jacobian, gated at chi2_1(0.999).
- This is not part of the base IMU+GNSS system.

## Named dev cases (wheel_stop → + heading)

| seed | overall RMSE_h | 30 s outage end | 60 s outage end | ANEES_pos |
|---|---|---|---|---|
| 993038 (stopped until 54 s, 5.6 s of driving before the outage) | 4.768 → **1.034 m** | 16.415 → **1.050 m** | 1.192 → 1.417 m | 0.80 → 0.93 |
| 900 | 0.909 → 0.844 m | 1.581 → 1.002 m | 1.443 → 1.525 m | 0.98 → 1.05 |

The 993038 case that the wheel config could not fix ("needs a heading sensor") is fixed. The
heading is observed while the vehicle is still stopped, so the first outage starts with a
converged yaw.

## Fresh held-out 996101-996140 (40 seeds, run once, paired)

| metric | wheel_stop mean / median | + heading mean / median | heading lower |
|---|---|---|---|
| overall RMSE_h | 1.040 / 0.965 m | **0.919 / 0.877 m** | 26/40 |
| 30 s outage end | 1.471 / 1.291 m | **1.129 / 0.957 m** | 28/40 |
| 60 s outage end | 1.365 / 1.214 m | 1.231 / 0.995 m | 21/40 |
| ANEES_pos | 1.037 / 0.856 | 1.278 / 1.024 | (worse) |
| coverage95_h | 0.944 / 1.000 | **0.893** / 0.979 | (worse) |

**Reading.**
- **Accuracy improves on average:** overall -12 % mean and -9 % median. The 30 s outage end
  improves most (-23 % mean).
- **Consistency gets worse.** ANEES rises 1.04 → 1.28 and mean coverage drops 0.94 → 0.89.
  Two seeds become badly overconfident: 996135 (cov95 1.00 → 0.16, RMSE 0.85 → 1.77 m) and
  996140 (0.62 → 0.00, 1.99 → 2.45 m).
- **Likely cause (diagnostic, after the run, not used to tune anything).** The constant
  mounting bias is treated as white noise. About 90 heading updates per run shrink the
  filter's yaw sigma well below the bias. 996135 has the largest bias draw among the seeds
  inspected (-0.25°). But 996140 (-0.16°) failed while 996112 (-0.15°) was the best seed,
  so the bias does not explain everything.
- **The honest fix is a modelled heading-bias state**, or a correlated-error floor on the
  heading information. That is not done here.

**Status.** This is a separate labelled configuration, not a default. It fixes the long-stop
case and improves average accuracy. As configured it is overconfident, so it should not be
used for integrity or coverage claims until the bias is modelled.
