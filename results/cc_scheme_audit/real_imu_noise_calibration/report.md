# Real-data IMU noise-model calibration (i2Nav, cross-fitted by time fold)

Script: `scripts/calibrate_real_imu_noise.py`. All rows and per-m tables are in `calibration.json`.

**Why.** In `field_outage_tails`, the datasheet noise table made ADIS16460 overconfident at
60 s outage end (cov95 0.76 in the 5-10 m/s bin).

**Method.** The filter, the truth-free mount/NHC calibration and the outage layout are the
same as `field_outage_tails`: InEKF + NHC, real 1 Hz RTK, 30 s and 60 s outages, and 4
staggered offsets.
- One scalar m multiplies every IMU noise variance: ARW, VRW, bias instability and bias
  random walk.
- The rule was fixed in the script docstring before the run: on the TRAIN half of each time
  fold, pick the smallest m in {1, 2, 4, 8, 16} whose pooled 30 s + 60 s end cov95 is
  >= 0.95.
- The TEST half (the other half of the drive) is evaluated with that m. It does not enter
  the selection.

**Selected m (train halves):** ADIS16460 4 / 4 (fold A / B); ICM20602 2 / 2; ADIS16465 2 / 1;
i300 1 / 1.

## Test halves (all speeds; median / p90 end horizontal error in m; cov95; mean 2D NEES/2)

| IMU | outage | datasheet (m=1) | calibrated (selected m) |
|---|---|---|---|
| ADIS16460 | 30 s (n=62) | 1.97 / 3.57, cov95 0.79, NEES/2 1.99 | 1.40 / 3.34, cov95 1.00, NEES/2 0.64 |
| ADIS16460 | 60 s (n=46) | 4.40 / 11.10, cov95 0.80, NEES/2 1.62 | 3.83 / 9.07, cov95 1.00, NEES/2 0.64 |
| ICM20602 | 60 s | 6.84 / 41.93, cov95 0.91, NEES/2 1.35 | 5.69 / 43.90, cov95 0.93, NEES/2 1.20 |
| ADIS16465 | 60 s | 2.34 / 6.18, cov95 0.93, NEES/2 1.14 | 2.47 / 5.98, cov95 0.98, NEES/2 0.99 |
| i300 | 60 s | 2.69 / 7.42, cov95 1.00, NEES/2 0.95 | unchanged (m=1) |

## Reading

* **ADIS16460's overconfidence is a noise-model problem, and scaling fixes it.** Its
  datasheet variances are about 2-4x too small for this installation. With m=4, 60 s cov95
  goes 0.80 -> 1.00 on the unseen half. Accuracy also improves: median 4.40 -> 3.83 m and
  p90 11.10 -> 9.07 m, because the filter weights RTK vs IMU more correctly.
* **m=4 overshoots** (NEES/2 0.64, so it is now conservative). A sensitivity row that was
  not used for selection shows m=2 at 60 s: NEES/2 0.98, cov95 0.91. The truth is between 2
  and 4, and the coarse pre-declared grid with a ">= 0.95" rule picks the conservative side.
  This is reported, not re-selected.
* **ICM20602 is not fixed by scaling.** Its 60 s cov95 stays 0.93 for every m from 2 to 16,
  and p90 stays at 34-51 m. It has a heavy, non-Gaussian tail (a few outages are far off)
  that a single variance multiplier cannot model.
* **i300 and ADIS16465 were already consistent** (cov95 0.93-1.00).

**Delivered:** opt-in `i2nav_scenarios.filter_spec(name, q_scale=...)` and `XFIT_Q_SCALE`,
holding only the m values where both folds agreed (ICM20602 2, ADIS16460 4, i300 1). The
default `filter_spec(name)` is unchanged, so existing real-data results are untouched.

**Limits:**
- One vehicle, one drive and one city.
- Outages in a run are dependent.
- Only two folds: each "test" is the other half of the same drive.
- Cov95 is estimated from 46-62 outages per cell.
- No Allan-variance static data is available (the drive starts moving), so this is a
  consistency calibration, not a sensor characterisation.
