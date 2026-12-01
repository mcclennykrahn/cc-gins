# Wheel configuration: cross-track / heading (worst seed 993038) and stop handling

## Diagnosis
* Cross-track error in outages tracks the heading error at outage entry. The yaw-only
  prediction, sin(dyaw) x distance travelled, is compared with the observed cross-track RMS
  per outage (`heldout_993_cross_yaw_scan.json`). The correlation is 0.95 on dev and 0.86 on
  993001-040.
* Entry yaw errors are consistent with the filter's own sigma (yaw z RMS 0.75 on dev, 0.99
  on held-out), so the filter is not overconfident about heading.
* **993038** is information-limited, not a filter defect:
  - The vehicle stands still from 0 to about 54 s, and heading is unobservable at rest.
  - It moves for only 5.6 s before the 60 s outage, which brings yaw from 4.1 deg down to
    2.04 deg (sigma 2.29).
  - It then drives the outage at 9 to 19 m/s. The yaw-only prediction is 9.92 m of the
    11.79 m cross-track RMS.
  - Neither NHC nor the wheel observes heading during the outage. Only more moving time with
    GNSS before the outage, or a heading sensor (dual antenna or magnetometer), would remove
    it.
* What remains in the 60 s gap beyond entry yaw is gyro-z bias drift. Example: seed 900,
  gap 120-180: bg_z error 14.2 deg/h, cross-track 2.74 m against 1.81 m predicted from entry
  yaw alone.

## Fix (physically justified, opt-in config `configs/example_sim_wheel_stop.yaml`)
1. **Windowed wheel-zero confirmation (`zupt_odometry_window_s`).** The existing guard
   requires |v| + 3 sigma < 0.1 m/s per sample. With a 0.05 m/s encoder that can never pass,
   so ZUPT never fired: 786 vetoes on 993038. The windowed test requires
   |mean| + 3 sigma / sqrt(n) < 0.1 m/s over 1 s of contiguous accepted samples.
2. **Yaw-axis ZARU (`zaru`).** A stopped ground vehicle cannot yaw, so on every accepted ZUPT
   the mean body-z gyro over the last 10 samples updates bg_z, with R = ARW^2 / T. Roll and
   pitch are excluded because they move at rest. Every stop update in the test landed at a
   true stop (|u| < 0.5 m/s).

ZUPT alone barely changes anything (993001-040 overall 1.805 -> 1.795 m). The gain comes
from ZARU making gyro-z bias observable at stops, including stops inside outages.

## Results (paired; scored t >= 30 s; horizontal RMSE m; base -> wheel_stop)

| set | available | gap 60-90 | gap 120-180 | overall (improved) | NEES/3 | cov95 |
|---|---|---|---|---|---|---|
| dev (16) | 0.824 -> 0.769 | 1.088 -> 1.143 | 2.004 -> 1.494 | 1.454 -> 1.179 (8/16) | 0.832 -> 0.879 | 0.983 -> 0.983 |
| 993001-040 (re-used) | 0.913 -> 0.871 | 2.517 -> 2.328 | 2.037 -> 1.744 | 1.805 -> 1.613 (31/40) | 1.029 -> 1.063 | 0.950 -> 0.954 |
| 997001-040 (fresh) | 0.874 -> 0.846 | 1.694 -> 1.409 | 1.784 -> 1.139 | 1.467 -> 1.096 (29/40) | 1.159 -> 1.180 | 0.917 -> 0.907 |

Cross-track pooled in the 60 s gap:

| set | base | wheel_stop |
|---|---|---|
| dev | 1.903 | 1.314 |
| 993 | 1.830 | 1.519 |
| 997 | 1.483 | 0.786 |

Seed 900:

| | base | wheel_stop |
|---|---|---|
| available | 0.698 | 0.622 |
| gap 60-90 | 0.903 | 1.330 |
| gap 120-180 | 2.744 | 0.891 |
| overall | 1.835 | 0.909 |

On seed 900, the 30 s gap is worse. Its only stop is 3.5 s long, and its gyro mean happened
to sit 2 sigma (-18.5 deg/h) from the true bias, so bg_z at 60 s was -21.3 +- 8.8 deg/h.
That is statistically plausible, not a model error.

Seed 993038: 30 s gap 11.850 -> 10.507 m, overall 5.389 -> 4.768 m. The remaining error is
the entry-heading limit described above.

## Not claimed
* This is simulation with a simulated wheel. It is not field data, and it is separate from
  the base IMU+GNSS sensor set.
* The base config and the default `Config` are unchanged.
* DETECTION is still FAIL, and there is no V0.8 claim.
