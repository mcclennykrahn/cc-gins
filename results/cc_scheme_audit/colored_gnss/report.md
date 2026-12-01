# Colored (Gauss-Markov) GNSS error states — production opt-in

Status: implemented as opt-in `filter.gnss_colored` (batch + streaming). **Default unchanged
(false).** Accuracy: neutral on held-out. Covariance consistency: strongly improved.
DETECTION=FAIL, confirmed_v08=false. No V0.8 claim.

## Why
The scenario GNSS error is white (σ_h 1 m, σ_v 2 m) plus a 0.5 m, τ=30 s Gauss-Markov term
(multipath-like). Production treats all of it as white, so a slowly varying position error is
absorbed into velocity/attitude/bias estimates and the position covariance is optimistic
(earlier zero-multipath controls: seed-900 long gap 11.016 → 8.027 m with *no* multipath,
`multipath_calibration/`). The along-track budget (`../along_track_budget/`) shows long-gap drift
is driven by entry bias errors, so a better GNSS error model is the first physically justified
lever inside the existing sensor set.

## What changed (`ccgins/filters.py`, `ccgins/pipeline.py`, `ccgins/stream.py`)
- `NavFilter.enable_colored_gnss(sigma, tau)`: appends 3 additive ENU GNSS-error states
  (15→18). Prior zero mean, **stationary** variance σ² (deployable; the earlier script-only
  experiment used the simulator's privileged zero initial multipath). Exact discrete GM block
  `a=exp(-dt/τ)`, `Q=σ²(1-a²)`, decoupled from the 15-state first-order Phi.
- GNSS model `h = p + R·l + m`, `H[:,15:18]=I`; every other Jacobian is zero-padded; additive
  identity reset for the new block; Joseph update unchanged.
- `Config.gnss_colored` (default False) enables it from `GnssSpec.mp_sigma/mp_tau`;
  `StreamingNavigator` supports it via `from_truth` (explicit `colored_gnss=(σ,τ)` otherwise)
  and is batch-identical (test). Existing script subclass `MultipathInEKF` still works.
- With the flag off every result is bit-identical to 427bb1f (full suite + seed 900 white
  column = 0.887 / 1.488 / 11.016 / 7.019 m).

## Results (H RMSE m, white → colored; same truth/IMU/GNSS/init per seed)

Seed 900: available 0.887→0.867, 30 s gap 1.488→1.612, 60 s gap 11.016→11.057,
overall 7.019→7.049 (slightly worse on the reference seed).

| Set | Segment | Pooled RMS | Median | Improved |
|---|---|---:|---:|---:|
| dev (16) | available | 1.022 → 0.997 | 1.061 → 0.996 | 13/16 |
| dev (16) | 30 s gap | 4.584 → 4.547 | 3.009 → 3.099 | 8/16 |
| dev (16) | 60 s gap | 5.630 → 5.393 | 4.104 → 3.965 | 11/16 |
| dev (16) | overall | 4.158 → 4.020 | 3.544 → 3.526 | 9/16 |
| **held-out (40)** | available | 1.053 → 1.038 | 0.985 → 0.977 | 28/40 |
| **held-out (40)** | 30 s gap | 5.320 → 5.424 | 3.050 → 2.851 | 21/40 |
| **held-out (40)** | 60 s gap | 7.773 → 7.757 | 4.491 → 4.153 | 19/40 |
| **held-out (40)** | overall | 5.500 → 5.510 | 3.565 → 3.449 | 22/40 |

Held-out along/cross-track pooled RMS in the 60 s gap: 7.465/2.166 → 7.425/2.246 m
(along-track dominates on held-out too).

Consistency (mean over drives, full 3D position NEES/3 and fraction inside the χ²₃ 95% bound,
all scored epochs; epochs are correlated so these are descriptive, not calibrated CIs):

| Set | NEES/3 white → colored | 95% coverage white → colored |
|---|---:|---:|
| dev | 1.629 → 0.822 | 0.832 → 0.978 |
| held-out | 1.728 → 0.891 | 0.800 → 0.969 |

## Decision
Promotion rule (protocol.json) required held-out pooled long-gap and overall H improvement:
long gap −0.2%, overall +0.2% → **not promoted as an accuracy improvement; default stays off.**
It is the first change that brings position coverage near nominal on 40 fresh drives, so it is
kept as a supported opt-in for the joint-uncertainty-calibration work (direction priority 4).
Coverage is now slightly conservative (NEES/3 ≈ 0.9), not yet a calibrated 0.95 claim.
It does not attack the dominant along-track drift: bias information before the gap is
essentially unchanged.
