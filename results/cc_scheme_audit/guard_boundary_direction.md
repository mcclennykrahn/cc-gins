# Online outage audit and reference-reset timing

Parent 26599b42. Candidate scheme_guard_boundary_direction. Seed 900 and held-outs 151001 and 151002. The HEAD and origin ref agree at intake. The two inherited modified files concern unavailable reset boundaries. Earlier recorded negative trials remain closed. DETECTION remains FAIL and confirmed_v08=false.

## Paired RMSE at the IMU origin

The 180 s example scores 10 Hz posterior epochs from 30 s inclusive. GNSS returns at 90 s and 180 s. The 180 s posterior belongs to available time. The parent and candidate have identical budget JSON and signed ENU error histories. Each numeric pair below is horizontal / vertical RMSE in metres, before and after.

| Seed | 30–60 available | 60–90 gap | 90–120 available | 120–180 gap | Terminal fix | All available | Overall | Long-gap H SSE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 900 | 0.989 / 1.186 | 1.488 / 0.677 | 0.768 / 0.474 | 11.016 / 0.640 | 1.387 / 0.378 | 0.887 / 0.902 | 7.019 / 0.763 | 98.46% |
| 151001 | 0.734 / 0.483 | 2.959 / 0.267 | 0.952 / 0.333 | 4.072 / 0.726 | 1.101 / 0.626 | 0.851 / 0.415 | 2.944 / 0.542 | 76.46% |
| 151002 | 0.772 / 0.581 | 5.105 / 0.610 | 0.747 / 0.265 | 16.333 / 1.142 | 1.954 / 0.139 | 0.763 / 0.451 | 10.586 / 0.823 | 95.14% |

Seed 900 reaches 27.684 m peak horizontal error in the 60 s gap. Its current 7.019 m overall RMSE supersedes the historical 7.173 m for this checkout. Ten-second H/V RMSE pairs in chronological order from 30 s follow. Each pair excludes its right endpoint.

1.34/1.47, 0.79/1.26, 0.71/0.69, 0.27/0.67, 1.58/0.69, 2.02/0.67, 0.89/0.50, 0.77/0.52, 0.61/0.39, 0.86/0.44, 2.15/0.48, 3.96/0.60, 7.09/0.75, 12.99/0.79, 22.09/0.69

## Direction and unaided controls

The offline diagnostic projects simultaneous horizontal position error onto the instantaneous horizontal truth velocity and its perpendicular. It excludes speeds ≤0.1 m/s and checks conservation of squared error on retained epochs. For this projection, truth velocity only enters scoring. These components describe direction and cannot identify the causal bias.

| Seed | Short gap along / across (m) | Long gap along / across (m) | Long gap along SSE | GNSS only H/V (m) | Raw INS endpoint H, short / long (m) |
|---|---:|---:|---:|---:|---:|
| 900 | 1.05 / 1.06 | 10.64 / 2.86 | 93.2% | 1.43 / 2.12 | 21.39 / 101.89 |
| 151001 | 1.27 / 2.67 | 2.98 / 2.78 | 53.5% | 1.60 / 1.66 | 16.85 / 21.72 |
| 151002 | 5.42 / 1.72 | 16.28 / 1.29 | 99.4% | 1.46 / 2.48 | 29.30 / 77.41 |

Directional samples retained in the short / long gaps were 900: 300/300 and 600/600, 151001: 300/300 and 600/600, 151002: 239/300 and 600/600. The directional RMS values use these moving epochs. The main RMSE table includes every epoch.

Seed 900 raw INS initialized at true pose and velocity gives horizontal trajectory RMSE of 9.46 and 42.69 m. At constant 20 m/s the six-term flat-Earth raw-sensor model predicts radial endpoint RMS around 33 and 146 m over 30 and 60 s. The example speed cap is 20 m/s. Seed 900 averages 10.13 and 8.95 m/s in the gaps. A 60 s denial is a meaningful online stress test. An across-run requirement needs a calibrated tail distribution and representative physical motion. Provisional online planning targets are about 1 m H/V while available, several metres H at 30 s, and metres to tens of metres H at 60 s, with vertical errors on the order of metres.

## Correctness and residual work

- At parent ccgins/pipeline.py:570 the dual monitor could assess a reset on an invalid placeholder using missing or stale fix evidence. Evaluate on valid arrivals, matching ccgins/stream_learning.py:343–363. At parent ccgins/stream_learning.py:62 and :147 the streaming health interval opened both at construction and at the first IMU epoch. Defer its first opening until the IMU supplies the epoch. Four regression cases compare complete health summaries and final position/covariance through missing fixes and reacquisition.
- ccgins/sim.py:55–56,109–215 resolves bias sigmas into 30 deg/h × π/180/3600 and 5 mg × 9.81e-3. ARW and VRW divide by 60 with a further degrees-to-radians conversion for gyro. Per-sample white noise scales by inverse square root of dt. ENU navigation, FLU body, active rotation matrices and old-attitude acceleration match ccgins/filters.py:33–45. The example uses constant downward gravity and disables Earth rotation. The optional Earth model uses a fixed local tangent frame. No quaternion conversion is on this path.
- ccgins/sim.py:218–254 and ccgins/filters.py:122–126 use the same positive rotated antenna offset. GNSS-only scores at valid antenna epochs include white noise (1 m per H axis, 2 m V) and 0.5 m correlated multipath, giving marginal stationary H/V scales 1.58/2.06 m. The filter uses white observation covariance. The simulator evolves multipath during denial.
- ccgins/filters.py:229–319 propagates invariant attitude, velocity, position and bias errors with first-order transition/noise discretization. Prior process-discretization and colored-GNSS experiments did not justify promotion. NHC observes body lateral/vertical velocity through ccgins/pipeline.py:338–459. Forward speed and inertial bias separation need excitation. Slip violates an exact lateral constraint. ZUPT is inactive in this example. Directional scores alone do not justify changing gains or adding a wheel sensor.
- ccgins/pipeline.py:132–160,237–269 seeds navigation from perturbed truth, including a bias covariance prior. This optimistic initialization and the limited excitation constrain transfer to field data. Continue with causal initialization, matched manoeuvre/straight controls and field-replay coverage before setting quantitative tail gates. No RTS smoother is in the online path. An offline smoother would require separate metrics with and without the final fix.

## Reproduction

Run python -m scripts.audit_scheme --out OUT --seeds 900 151001 151002 on each revision. The external stage directory guard_boundary_1795970986 contains before/after budgets and traces, direction.py (run with PYTHONPATH=.), direction.json and pytest output.
