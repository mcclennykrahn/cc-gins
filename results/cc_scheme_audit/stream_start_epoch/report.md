# Positioning scheme audit — streaming startup epoch

Candidate `scheme_stream_start_epoch`. Whole audit status is mid-audit. DETECTION remains FAIL and confirmed_v08=false.

## Measured error budget before edits

Example configuration at 100 Hz IMU and 1 Hz GNSS, 180 s, scored from 30 s inclusive. Seeds 139001 and 139002 were chosen before edits as fresh held-outs. The batch position is scored at the IMU origin against truth at the same posterior epoch, at 10 Hz. Outages are half-open intervals [60,90) and [120,180). The terminal 180 s reacquisition is separated from the 179.9 s last in-gap sample. Before/after budget JSON and signed histories compare byte for byte. The same valid streaming input also yields identical before/after states at every 10 Hz checkpoint on each seed, using the exact parent stream implementation. The startup fix claims no accuracy gain on valid inputs.

| Seed | Segment | Before H / V, m | After H / V, m | Horizontal SSE share |
|---|---|---:|---:|---:|
| 900 | available_30_60 | 0.989 / 1.186 | 0.989 / 1.186 | 0.397% |
| 900 | outage_60_90 | 1.488 / 0.677 | 1.488 / 0.677 | 0.899% |
| 900 | available_90_120 | 0.768 / 0.474 | 0.768 / 0.474 | 0.239% |
| 900 | outage_120_180 | 11.016 / 0.640 | 11.016 / 0.640 | 98.462% |
| 900 | terminal_available | 1.387 / 0.378 | 1.387 / 0.378 | 0.003% |
| 900 | available | 0.887 / 0.902 | 0.887 / 0.902 | 0.639% |
| 900 | overall | 7.019 / 0.763 | 7.019 / 0.763 | 100.000% |
| 139001 | available_30_60 | 0.744 / 0.715 | 0.744 / 0.715 | 0.443% |
| 139001 | outage_60_90 | 7.235 / 1.590 | 7.235 / 1.590 | 41.876% |
| 139001 | available_90_120 | 0.818 / 0.503 | 0.818 / 0.503 | 0.535% |
| 139001 | outage_120_180 | 5.976 / 0.436 | 5.976 / 0.436 | 57.140% |
| 139001 | terminal_available | 1.603 / 0.251 | 1.603 / 0.251 | 0.007% |
| 139001 | available | 0.784 / 0.618 | 0.784 / 0.618 | 0.984% |
| 139001 | overall | 4.998 / 0.857 | 4.998 / 0.857 | 100.000% |
| 139002 | available_30_60 | 0.839 / 0.202 | 0.839 / 0.202 | 3.420% |
| 139002 | outage_60_90 | 3.376 / 0.264 | 3.376 / 0.264 | 55.364% |
| 139002 | available_90_120 | 0.988 / 0.399 | 0.988 / 0.399 | 4.741% |
| 139002 | outage_120_180 | 1.938 / 0.137 | 1.938 / 0.137 | 36.469% |
| 139002 | terminal_available | 0.625 / 0.169 | 0.625 / 0.169 | 0.006% |
| 139002 | available | 0.916 / 0.316 | 0.916 / 0.316 | 8.167% |
| 139002 | overall | 2.029 / 0.248 | 2.029 / 0.248 | 100.000% |

Seed 900's long gap supplies 98.462% of scored horizontal SSE, with 65.979% of total SSE in 170–180 s. Its long-gap peak is 27.684 m. These results support long-gap dominance for the reference seed. Seed 139002's short gap supplies 55.364%. Current 7.019 m overall is distinct from the previously reported 7.173 m historical baseline. Ten-second H/V bins and signed histories are in the paired artifacts.

Measured GNSS-only radial H / V RMS with multipath is 1.427 / 2.125 m for seed 900, 1.582 / 1.782 m for 139001, and 1.647 / 2.093 m for 139002. GNSS-only scoring uses truth antenna position. Independent axis white noise at 1 m H and 2 m V plus stationary 0.5 m multipath yields 1.581 m radial H and 2.062 m V. Multipath starts at zero, so finite tracks need not match those stationary values.

Raw unaided INS restarted at true state with unestimated biases has 30/60 s H trajectory RMSE of 9.458/42.694 m (900), 19.454/51.643 m (139001) and 37.022/95.025 m (139002). Seed 900 endpoints reach 21.390/101.889 m H and 37.583/160.128 m V. The six-term flat constant-speed analytical control at 20 m/s gives 33.082/146.015 m radial H endpoint RMS at 30/60 s. The one-axis constant acceleration bias term is 22.073/88.290 m and the tilt from gyro bias term is 6.421/51.365 m. These are endpoint ensemble scales for raw IMU turn-on priors. The aided filter enters with estimated biases and NHC, and trajectory RMSE uses all samples. Actual seed 900 mean speed is 10.131/8.954 m/s in the gaps.

## Confirmed defects and implementations

- Parent `0f474f0:ccgins/stream.py:144–149` called the due-fix drain on startup, applying a buffered older GNSS observation at the first IMU epoch. Fixed in `ccgins/stream.py:148–153` by rejecting incompatible startup before setting the clock or consuming events. Supplying the compatible first epoch afterwards preserves the valid fix.
- Parent `0f474f0:ccgins/stream.py:137,234–248` let nonfinite clocks enter either sensor path. A NaN GNSS epoch can obstruct ordered queue draining. Checks at `ccgins/stream.py:138–140,239–241` reject these inputs before mutation.
- Independent initial review found a delayed-stream startup path in `0f474f0:ccgins/stream_learning.py:116–118,129–155`. A GNSS fix older than the pending first IMU could enter after that IMU arrived. Flush would dequeue the sample and mutate startup metadata before the new base guard raised. The original implementation could apply the invalid fix. `ccgins/stream_learning.py:138–139` rejects the stale input before insertion, leaving the first IMU available for normal flush. The final review is linked in delivery.

- The learned factory duplicated Earth configuration resolution and accepted invalid settings at `0f474f0:ccgins/stream_learning.py:88–95`. It now calls the same validated `Config.earth_model()` as the batch and baseline streaming entry points at `ccgins/stream_learning.py:92`. Two focused regressions distinguish rejection of zero gravity and a nonfinite Earth-rate component.

## End-to-end disposition

- Truth/IMU (`sim.py:109–215`, `filters.py:33–45`). ENU navigation and FLU body use body-to-nav rotation matrices throughout this scenario. No quaternion conversion is involved. Synthesis inverts acceleration at old attitude and the nominal integrator updates position and velocity with old attitude before composing the rotation. Shared constant 9.81 m/s² downward gravity and default absent Earth rotation agree. Optional fixed-tangent Earth rotation and Coriolis omit geodetic transport. Noise-free closure validates the discrete inverse pair. External sensor validity needs physical replay.
- IMU units (`sim.py:51–63,204–215`). Gyro ARW 0.3 deg/√h divides by 60 and converts degrees to radians. Accelerometer VRW 0.1 m/s/√h divides by 60. Gyro turn-on 30 deg/h converts by π/180/3600, approximately 0.00014544 rad/s. Accelerometer turn-on 5 mg converts by 0.001×9.81 to 0.04905 m/s². Bias random walks are active. Speed-dependent vibration adds to white sample standard deviation before the Gaussian draw. The native filter uses nominal speed for covariance (`filters.py:55–66`).
- GNSS (`sim.py:218–254`, `filters.py:122–125`, `pipeline.py:199–214,482–489`). Positive `p + R @ lever` matches synthesis and filter prediction. Multipath evolves through missing epochs with 30 s correlation timescale. Valid epochs are matched on the reference grid before updates. GNSS updates use white R and omit that temporal correlation. Prior colored-state trials stayed experimental given held-out drift.
- InEKF (`filters.py:93–117,233–299,303–319`). Bias states, right-invariant cross terms and measurement Jacobians are present. The filter applies a finite correction covariance reset. First-order Phi/Q and nominal-speed vibration remain approximations. The previously paired discretization study established no useful online gain. Low-excitation trajectories weakly separate heading, forward motion and biases. Neither filter covariance nor stationary tilt implies independent heading observability.
- Motion and initialization (`pipeline.py:85–90,132–160,237,338–349,380–459`, `sim.py:170–174`). NHC observes lateral and vertical body velocity while simulated slip makes both constraints approximate. No forward speed aid is active. Optional zero-velocity updates use causal stop confirmation and are disabled here. The initial estimate uses a deliberately truth-perturbed state with zero mean biases and nonzero bias prior variances. Operational sensor-only alignment is open.
- Outage and smoothing (`pipeline.py:315–326,482–489,598–603`). IMU continues during outages and NHC can continue. Invalid GNSS rows do not update. Scoring uses the logged posterior without future inputs. There is no RTS estimate in this report. A separately scored offline smoother would require transition and cross-covariance logging and an explicit accounting of the 180 s fix.

## Realistic targets and remaining work

A 60 s gap at 20 m/s spans 1.2 km and is a reasonable online stress test. With this IMU grade, vehicle excitation and NHC, it is unsuitable as a blanket sub-metre requirement. Provisional development ranges are roughly 0.7–1.7 m H available and 0.2–2 m V with valid NHC, a few metres H over 30 s with occasional materially higher drift, and metres to tens of metres H over 60 s. Held-out seed 139001 reaches 7.235 m short-gap H RMS and 138002 from the inherited diagnostic reaches 22.548 m long-gap H RMS. These development ranges are separate from calibrated acceptance limits.

1. Implement and validate a causal initialization protocol with tilt/heading uncertainty, required excitation and explicit refusal. Benchmark latency and independent initial states.
2. Calibrate correlated GNSS, IMU vibration, residual bias and NHC slip jointly on a predeclared split, validating both accuracy and coverage. Keep previously unpromoted branches closed unless new evidence warrants revisiting them.
3. Expand independent segment-tail evaluation and capture physical replay. Optional offline smoothing, if pursued, requires separately reported scores.
4. DETECTION remains open and the gate is preserved. No V0.8 claim.

The inherited reviewed six-term diagnostic is committed at `0f474f0`. Final regression, independent review and pushed commit are recorded in the adjacent delivery artifacts.
