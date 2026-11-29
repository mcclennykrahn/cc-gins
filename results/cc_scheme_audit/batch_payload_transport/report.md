# Positioning scheme audit and paired outage budget

Candidate `scheme_batch_payload_transport`, parent `cea06b8`. The project manifest and handoff were read before edits. The upstream head matched the local base. The outstanding batch payload patch had an independent FAIL on complex sigma values. Closed negative trials were used as prior evidence. DETECTION remains FAIL and `confirmed_v08=false`.

## Measured error budget

The baseline was run from a clean archive of the parent before edits. Both runs use `configs/example_sim.yaml`, a 180 s duration, 100 Hz IMU, 1 Hz GNSS, and scoring from 30 s. Seeds 153101 and 153102 are held-out trajectory and sensor draws with the default initialization seed. H/V values are horizontal radial and vertical RMSE in metres. The table applies to both before and after. The full budget JSON and all signed error traces compare byte for byte.

| Seed | GNSS available | 60–90 s denial | 120–180 s denial | Overall | Long-gap H SSE share |
|---|---:|---:|---:|---:|---:|
| 900 | 0.887 / 0.902 | 1.488 / 0.677 | 11.016 / 0.640 | 7.019 / 0.763 | 98.46% |
| 153101 | 0.643 / 0.608 | 2.347 / 0.282 | 2.132 / 0.482 | 1.756 / 0.507 | 58.93% |
| 153102 | 0.879 / 0.580 | 3.774 / 0.359 | 5.386 / 0.313 | 3.841 / 0.447 | 78.61% |

Seed 900 peaks at 27.684 m in the long outage. The historical 7.173 m overall and 28 m peak are lineage context. At this revision the long gap dominates the error budget on seed 900, with lower shares on the held-out draws. GNSS-available H RMSE is under 1 m on these three complete available segments, while the 30–60 s subsegment reaches 1.070 m on seed 153102.

| Seed 900 bin start (s) | H RMSE (m) | V RMSE (m) |
|---:|---:|---:|
| 30 | 1.34 | 1.47 |
| 40 | 0.79 | 1.26 |
| 50 | 0.71 | 0.69 |
| 60 | 0.27 | 0.67 |
| 70 | 1.58 | 0.69 |
| 80 | 2.02 | 0.67 |
| 90 | 0.89 | 0.50 |
| 100 | 0.77 | 0.52 |
| 110 | 0.61 | 0.39 |
| 120 | 0.86 | 0.44 |
| 130 | 2.15 | 0.48 |
| 140 | 3.96 | 0.60 |
| 150 | 7.09 | 0.75 |
| 160 | 12.99 | 0.79 |
| 170 | 22.09 | 0.69 |

| Seed | GNSS-only H/V RMSE (m) | Pure INS H RMSE 30/60 s (m) | Pure INS H endpoint 30/60 s (m) |
|---|---:|---:|---:|
| 900 | 1.427 / 2.125 | 9.458 / 42.694 | 21.390 / 101.889 |
| 153101 | 1.401 / 1.766 | 15.003 / 54.152 | 32.440 / 117.161 |
| 153102 | 1.372 / 2.433 | 8.776 / 46.123 | 21.426 / 109.621 |

GNSS-only residuals use the true antenna at each valid epoch, including multipath. The configured 1 m per horizontal axis and 2 m vertical white noise, with 0.5 m stationary multipath per axis, imply approximately 1.58 m horizontal radial and 2.06 m vertical RMS at stationarity. Multipath starts from zero. Pure INS restarts from exact IMU-origin truth at each gap start and propagates raw IMU through the gap endpoint with zero estimated bias. The flat one-axis model at 20 m/s gives accelerometer turn-on endpoint terms of 22.07/88.29 m and gyro turn-on terms of 6.42/51.37 m for 30/60 s. Adding white noise and bias walks in quadrature yields 33.08/146.02 m horizontal radial endpoint RMS. The model assumes constant attitude and speed, independent errors, and zero accumulated bias walk at entry. It gives the scale of unaided drift. The three online runs have GNSS-informed bias estimates and in-gap NHC. Seed 900 averages 10.13 and 8.95 m/s in the gaps, so 20 m/s is a scenario cap and a reference speed for the theoretical calculation.

## Correctness audit and fixes

- **Truth, integration and frames.** `ccgins/sim.py:1–18,109–197` generates local ENU truth with body FLU, body-to-nav rotation matrices and ZYX Euler construction in `ccgins/geometry.py:48–56`. This path uses matrices throughout. The truth integrates velocity with constant per-step nav acceleration and inverts the discrete attitude and force inputs at the step start. `ccgins/filters.py:33–45` integrates position and velocity using the start attitude, then updates rotation. Default gravity is [0,0,-9.81] m/s² with Earth rotation disabled; the optional Earth path adds fixed tangent ENU attitude rotation and Coriolis consistently. Fixed tangent dynamics omit global curvature and transport rate. The noiseless 180 s closure is recorded separately and tests discrete consistency with the generated truth.
- **IMU units and covariance.** `ccgins/sim.py:45–62,200–215` converts ARW by radians per degree and division by 60 and VRW by division by 60. White sample standard deviations scale with inverse square root of dt and add speed-dependent vibration before drawing samples. Turn-on biases convert 30 deg/h to 1.4544e-4 rad/s and 5 mg to 0.04905 m/s², with bias walk increments proportional to square root of dt. `ccgins/filters.py:56–66,93–103` uses the matching units with vibration at a fixed nominal speed and first-order `Phi=I+Fdt`, `Qd=GQcGᵀdt`. That approximation omits within-step correlations. Earlier paired discretization controls found millimetre-scale accuracy changes and were closed without promotion.
- **GNSS.** `ccgins/sim.py:218–254` and `ccgins/filters.py:122–146` use IMU-to-antenna FLU, positive `R@lever`. Multipath follows a Gauss–Markov process across scheduled epochs including denial, with the actual grid period and a 30 s time constant. The online example uses diagonal white R, which omits this temporal correlation. Prior joint-noise trials showed mixed held-out results, so this round retains the native model. Batch GNSS times must identify unique matching grid indices.
- **InEKF, bias observability and alignment.** `ccgins/filters.py:105–120,229–319` gives the right-invariant left-injected rotation/velocity/position error, additive body biases, Joseph covariance update, finite correction reset, and transformations between invariant and physical position covariance. The GNSS Jacobian uses the full antenna point; body velocity is invariant to a common left rotation at fixed invariant velocity error. `ccgins/pipeline.py:132–158,270–287` uses perturbed truth at startup and an SI bias prior with initial bias means at zero. Turns and acceleration before denial improve the information available to separate attitude, speed and bias. Straight driving and lateral/up NHC leave weak forward-speed drift observability. The warm start is optimistic compared with causal operational initialization.
- **Motion aiding.** `ccgins/pipeline.py:354–519` propagates, applies optional ZUPT and wheel speed, then NHC before the GNSS update. Example NHC constrains lateral and up velocity, with real residuals from simulated slip and vertical motion at `ccgins/sim.py:170–174`. ZUPT and wheel aiding are absent from this example. `ccgins/zupt.py:119–181,208–238` documents causal stationarity, wheel lever-arm kinematics, and independent stop evidence.
- **Outage and scoring.** `ccgins/pipeline.py:520–646` excludes denied fixes, continues propagation and pseudo-updates, and logs posterior and matching truth at the IMU origin. `scripts/audit_scheme.py:17–50,156–205` scores simultaneous errors on the 0.1 s log grid at t≥30 s. Denials are half-open, so the last long-gap point is 179.9 s. The t=180 s fix is valid and explicitly reported separately as well as in available and overall scores. A single terminal fix has very limited value for evaluating reacquisition time. The online path has no smoother.
- **Fixed batch input validation.** Parent `ccgins/pipeline.py:171–198,224–244,480–495` checked timestamps/shapes but let nonfinite propagated IMU and used GNSS payloads reach the filter. The inherited patch also cast sigmas to float before validating them and silently discarded imaginary parts. Current `ccgins/pipeline.py:168–237,267–268,520–525` validates the real payloads before use, preserves zero nominal sigma and the epoch floor, and checks only consumed data rows. Epoch zero and outage placeholder values remain unused.
- **Fixed queued wheel geometry alias.** Parent `ccgins/stream.py:194–205,226–229` queues an `OdometryData` whose constructor retained references to float mounting and lever arrays at parent `ccgins/zupt.py:194`. Mutating the caller's rotation after enqueue could silently turn a calibrated speed measurement into a zero Jacobian. Current `ccgins/zupt.py:194–195` takes owned copies before validation. The stream regression compares both velocity and covariance with a control stream that retains the original geometry. This is a data-lifetime correction for optional wheel aiding and leaves the canonical example budget unchanged.

## Targets and residual plan

At this IMU grade, a 60 s denial is a reasonable online stress case. A vehicle at the 20 m/s cap travels 1.2 km over that period, and unaided turn-on bias grows quadratically or cubically in the simple model. Use order 1 m horizontal and vertical RMSE for GNSS-available operation, roughly 1–5 m horizontal and order 1 m vertical for 30 s of denial, and several to tens of metres horizontal with order-metres vertical for 60 s of denial under this simulated ground-vehicle constraint. These are planning ranges. Three shared-initialization draws cannot establish operational tails or a guaranteed sub-metre target.

Next, measure independent alignment draws against sensor-only causal startup and compare matched entry maneuvers. Validate uncertainty and reacquisition on real recordings with calibrated mounting, slips and genuine forward-speed data. For optional RTS, log tangent-space transitions and predicted/posterior cross covariance and score the offline pass separately, explicitly reporting its access to the terminal fix. Preserve the detection gate and prior Stage3 evidence. This is a bounded mid-audit delivery.

## Reproduction

Run `python -m scripts.audit_scheme --out OUT --seeds 900 153101 153102` from the parent and candidate with the same environment. The external evidence directory contains paired JSON, signed traces and the wheel mutation/noiseless closure probes. See the delivery manifest for review, regression and git status.
