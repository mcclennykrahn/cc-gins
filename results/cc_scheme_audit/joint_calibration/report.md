# Joint uncertainty calibration on the colored-GNSS default

`scripts/calibrate_joint.py` checks the full 15-state invariant error Log(X_true X_est^-1),
plus the additive bias residuals, against the logged core 15x15 covariance. Checkpoints are
every 10 s from 30 s. It reports NEES/dim and 95% coverage per block and per phase
(available / outage) over independent drives. Each drive is an independent trajectory, sensor
draw and warm start (init_seed = seed + 200000). Checkpoints within one drive are dependent.

## Baseline: colored default, dev 133001-040

The calibration is close to nominal:

| | available | outage |
|---|---|---|
| joint NEES/15 | 0.90 | 0.94 |
| joint 95% coverage | 0.92 | 0.91 |

Old white model, for comparison:

| | available | outage |
|---|---|---|
| joint NEES/15 | 1.40 | 1.29 |
| joint 95% coverage | 0.76 | 0.79 |

Per-component z RMS ranges from 0.70 to 1.15:
- The largest is the forward accel bias, at 1.15.
- Vertical velocity is the most conservative, at 0.70.
- The rate of |z| > 3 is 0-1.3% per component, against 0.27% for a Gaussian. The tails are
  mildly heavy.

## Candidate: speed-scheduled process noise (`Config.speed_scheduled_q`)

The physics: the IMU spec, and road vibration in general, add white noise proportional to
speed (sim.py:213-214). The filter folded that in at a fixed 12 m/s. The candidate evaluates
it at the filter's own |v| on every step. This is causal and uses no truth.

**Dev (design)**

| 133001-040 | colored | + speed-scheduled Q |
|---|---|---|
| joint coverage, available | 0.92 | 0.95 |
| joint coverage, outage | 0.91 | 0.95 |
| pooled overall RMSE | 4.035 m | 3.923 m |

On the 16 accuracy dev seeds, overall went 4.020 -> 4.213 m (worse). Seed 900 went
7.049 -> 7.821 m, and its 60 s gap 11.057 -> 12.273 m.

**Fresh held-out 999001-040**

The design was frozen and the decision rule stated in `protocol.json` before this run, and it
was run once.

| | colored | + speed-scheduled Q |
|---|---|---|
| joint NEES/15, available / outage | 0.84 / 0.88 | 0.86 / 0.88 |
| joint coverage, available / outage | 0.95 / 0.96 | 0.99 / 0.98 |
| overall RMSE, native init, pooled | 3.601 m | 3.387 m (better on 26/40) |
| 30 s gap | 4.496 m | 4.281 m |
| 60 s gap | 4.632 m | 4.321 m |
| overall RMSE, varied init | 3.560 m | 3.319 m |
| position NEES/3, cov95 | 0.900, 0.977 | 0.894, 0.987 |

## Decision (pre-stated rule)

Rule (b), accuracy not worse by more than 2%, is met: overall improved by 5.9%.

Rule (a) is not met. On this fresh set the baseline joint coverage was already at nominal
(0.95 / 0.96), and the candidate moves it to the conservative side (0.99 / 0.98).

**So `speed_scheduled_q` stays opt-in, and the default is unchanged.** It is physically
correct and helps accuracy on the fresh set. However, the joint-coverage differences across
sets (dev 0.91-0.92 vs fresh 0.95-0.96 for the same baseline) are as large as the effect, so
40-drive calibration cannot separate the two. The seed-900 regression is also real.

**Conclusion:** the colored default is already jointly calibrated to within sampling noise
(NEES/15 0.84-0.94). No uniform Q inflation or deflation is justified. No V0.8 claim;
DETECTION is FAIL.
