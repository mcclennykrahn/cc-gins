# Heavy-tailed outage-end uncertainty on real data (i2Nav, cross-fitted)

Script: `scripts/heavy_tail_outage_uncertainty.py`. Input: the per-outage rows of
`real_imu_noise_calibration/calibration.json`, with no new filter runs. Full results are in
`heavy_tail.json`.

**Models.** Each model gives a distribution of the 2D end NEES d2. It is fitted per IMU, per m
and per time fold, on the TRAIN half only (pooling 30 s and 60 s outages), and scored on the
TEST half.
- `gauss`: the filter as is.
- `gauss_c`: one inflation c (MLE).
- `student_t`: a bivariate t with scale c·P and ν degrees of freedom (MLE, ν in [1, 1000]).

**Scores (TEST half).**
- Coverage of the 68 / 95 / 99 % regions.
- The 95 % radius relative to the filter's own ellipse.
- Mean log predictive density (logp; a proper score, higher is better).

Disclosure: the first run had a numerical failure (unbounded ν made scipy return non-finite
densities). I bounded ν to [1, 1000] and reran. The model set and scores did not change.

## ICM20602 (the heavy-tailed sensor)

| m | outage | model | cov68 | cov95 | cov99 | r95 × | logp |
|---|---|---|---|---|---|---|---|
| 1 | 60 s | gauss | 0.74 | 0.91 | 0.93 | 1.00 | -2.05 |
| 1 | 60 s | gauss_c | 0.76 | 0.89 | 0.93 | 1.01 | -2.05 |
| 1 | 60 s | student_t (ν 4.0 / 8.2) | 0.61 | 0.91 | 0.96 | 1.08 | **-1.90** |
| 2 | 60 s | gauss | 0.80 | 0.93 | 0.96 | 1.00 | -1.89 |
| 2 | 60 s | student_t (ν 4.6 / 4.5) | 0.63 | 0.93 | 0.96 | 0.94 | **-1.57** |
| 2 | 30 s | gauss | 0.89 | 0.98 | 1.00 | 1.00 | -1.25 |
| 2 | 30 s | student_t | 0.74 | 0.97 | 1.00 | 0.94 | **-1.11** |

**Reading.**
- **Tail shape.** The train halves of ICM20602 clearly prefer a heavy tail: ν ≈ 4-8 in both
  folds, while the other IMUs hit the Gaussian bound (ν = 1000) or fit ν 9-30. On the
  unseen half, the t model has the best log score in every ICM20602 cell (60 s: -1.89 →
  -1.57 at m=2). It also gives a sharper body (cov68 closer to 0.68) with the same or
  better 99 % coverage.
- **What it does not fix.** It does not make 60 s cov95 nominal (0.91-0.93 for every model).
  The misses are a few outages whose end error is 100-200 m: (start s, speed m/s, error m)
  = (650, 5.1, 142-169), (470, 5.5, 151-200) and (620, 10.6, 108). Their d2 is 3-5x the t
  95 % threshold. These are divergence events, where the filter's own P grows but not
  enough. A distribution fitted to roughly 54 train outages cannot predict them.
- **The real fix is detection, not a wider ellipse.** Detecting or refusing those
  divergences (e.g. a gyro saturation or dynamics check, or NHC-residual monitoring) is a
  separate task.
- **The other IMUs.** ADIS16460 at m=1 wants c ≈ 1.8 (the same finding as the Q-scale
  calibration). At m=4 it wants c ≈ 0.6 (conservative). i300 and ADIS16465 are Gaussian
  (ν at the bound).

**Delivered:** an analysis script and tests (`tests/test_heavy_tail_outage_uncertainty.py`:
the t fit recovers a synthetic c and ν, the Gaussian limit holds, coverage is exact on
synthetic data). No filter or default change.

**Limits:**
- One drive.
- Outages are dependent.
- 40-62 test outages per cell, so the coverage resolution is about ±0.03-0.07.
