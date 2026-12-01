# Wheel-odometer configuration (SEPARATE CONFIGURATION — not the base sensor set)

Status: new optional sensor configuration `configs/example_sim_wheel.yaml`; base config and
all base results unchanged. DETECTION=FAIL, confirmed_v08=false. No V0.8 claim.

## Why
`../along_track_budget/` shows the base 60 s gap error is along-track (seed 900: 10.6 of
11.0 m) and that even a perfect entry state leaves a ~3.3 m in-outage floor for IMU+GNSS+NHC,
because NHC constrains only lateral/vertical body velocity. A forward-speed sensor is the only
way through that floor, so it is added as an explicit, separately labelled sensor.

## What was added
- `ccgins/wheel.py`: `WheelSpec` + `simulate_wheel` — 10 Hz rear-axle wheel speed with unknown
  1% scale factor (+ slow random walk), acceleration-proportional slip that the filter does
  NOT model, 0.05 m/s noise, lever arm (ω×l included). Truth scale is attached for diagnostics
  only and never read by the filter.
- Filter: optional 1-state wheel scale-factor (`enable_wheel_scale`, random walk), on top of the
  generic auxiliary-state support from the colored-GNSS stage; `mounted_odometry_update` uses
  `z = (1+s)·h`, `∂z/∂s = h`. `Config.wheel_scale_state/_sigma/_rw` (batch only; streaming
  rejects it explicitly). CLI reads an optional `wheel:` section and labels the run with
  `extra_sensors` in metrics.json.

## Results (H RMSE m, same truth/IMU/GNSS/init per seed)

Seed 900, base → wheel+scale+colored (`example_sim_wheel.yaml`, also reproduced via the CLI:
overall 1.835 m): available 0.887→0.698, 30 s gap 1.488→0.903, **60 s gap 11.016→2.744**,
overall 7.019→1.835.

Held-out 40 drives (993001–993040, run once after freezing):

| Variant | available | 30 s gap | 60 s gap | overall | NEES/3 | 95% cov |
|---|---:|---:|---:|---:|---:|---:|
| base | 1.053 | 5.320 | 7.773 | 5.500 | 1.728 | 0.800 |
| wheel, no scale state | 3.825 | 4.375 | 8.118 | 6.002 | 167.7 | 0.121 |
| wheel + scale state | 0.956 | 2.156 | 2.032 | 1.716 | 3.348 | 0.527 |
| wheel + scale + colored GNSS | 0.913 | 2.517 | 2.037 | 1.805 | 1.029 | 0.950 |

(pooled RMS over drives of per-drive segment RMSE; NEES/coverage are per-drive means over all
scored epochs, descriptive only.) Wheel+scale+colored improves the 60 s gap and overall on
40/40 held-out drives; medians 4.491→1.264 m (60 s) and 3.565→1.302 m (overall).

Held-out 60 s gap along/cross-track pooled RMS: base 7.465/2.166 m → wheel+scale+colored
0.896/1.830 m. **Along-track drift is essentially removed; the residual is now cross-track
(heading).** Worst held-out 30 s gap with the wheel: seed 993038, 11.85 m, almost all
cross-track (11.79 m) — a heading/gyro-z problem the wheel cannot fix (base was 12.20 m).

Development set (16 drives) agrees: 60 s gap pooled 5.630→2.004 m, overall 4.158→1.454 m,
wheel+scale+colored NEES/3 0.832, coverage 0.983.

## Findings
1. With a forward-speed sensor the long-gap error drops ~74% on held-out (7.77→2.04 m pooled).
2. Online scale-factor estimation is mandatory: an uncalibrated 1% scale makes things worse
   than no wheel (held-out overall 5.50→6.00 m, NEES/3 168).
3. Scale state alone is overconfident (NEES/3 3.35, coverage 0.53); adding the colored-GNSS
   states restores consistency (1.03 / 0.95) at a small accuracy cost on 30 s gaps.

## Limits (read before quoting numbers)
- The wheel is simulated with an assumed error model; real wheels add speed-dependent tyre
  radius, wet-road/braking slip spikes, quantization at low speed, and timing offsets. These
  numbers are a simulation of an added sensor, not field evidence, and must never be reported
  as the base IMU+GNSS result.
- The filter's scale prior equals the simulated spread (1%), like the GNSS spec is used.
- Next bottleneck with a wheel: heading / gyro-z bias during gaps (cross-track).
