# Scheme audit: substep outages and measured process-noise mismatch

MID_AUDIT: bounded correction complete; whole-scheme audit incomplete. No online accuracy gain or V0.8 claim. DETECTION remains FAIL, confirmed_v08=false.

## Protocol and error budget first

`configs/example_sim.yaml`, duration 180 s, seed 900 and held-out 132001/132002; scoring t>=30 s at matched logged IMU-origin epochs. Half-open outages [60,90), [120,180); 180 s posterior is a separate terminal available epoch. GNSS errors use antenna truth p+R*lever, including multipath. Before is 570e54a; after changes audit handling only. Budget JSON and signed error CSVs are byte-identical for all three seeds. The supplied historical 7.173 m / approximately 28 m baseline is historical evidence, not a fresh result.

| Seed | Segment | H RMSE before=after m | V RMSE m | H max m | H SSE % |
|---:|---|---:|---:|---:|---:|
| 900 | outage_60_90 | 1.488475 | 0.676636 | 2.518832 | 0.899 |
| 900 | outage_120_180 | 11.016203 | 0.640390 | 27.684186 | 98.462 |
| 900 | available | 0.886598 | 0.902407 | 1.749826 | 0.639 |
| 900 | overall | 7.019110 | 0.762560 | 27.684186 | 100.000 |
| 900 | available_30_60 | 0.989350 | 1.185786 | 1.749826 | 0.397 |
| 900 | available_90_120 | 0.767795 | 0.474157 | 1.185119 | 0.239 |
| 900 | terminal_available | 1.386857 | 0.378029 | 1.386857 | 0.003 |
| 132001 | outage_60_90 | 1.880435 | 0.337638 | 3.022258 | 30.990 |
| 132001 | outage_120_180 | 1.759790 | 0.580362 | 5.029615 | 54.281 |
| 132001 | available | 0.915929 | 0.328460 | 2.002320 | 14.729 |
| 132001 | overall | 1.510153 | 0.447907 | 5.029615 | 100.000 |
| 132001 | available_30_60 | 0.996768 | 0.364203 | 1.620858 | 8.707 |
| 132001 | available_90_120 | 0.824017 | 0.286951 | 2.002320 | 5.951 |
| 132001 | terminal_available | 1.558805 | 0.586470 | 1.558805 | 0.071 |
| 132002 | outage_60_90 | 3.695762 | 0.287336 | 7.580714 | 29.332 |
| 132002 | outage_120_180 | 3.961271 | 0.741374 | 6.444338 | 67.396 |
| 132002 | available | 0.872063 | 0.414337 | 1.721671 | 3.272 |
| 132002 | overall | 3.050721 | 0.552220 | 7.580714 | 100.000 |
| 132002 | available_30_60 | 0.854384 | 0.301414 | 1.704912 | 1.568 |
| 132002 | available_90_120 | 0.885251 | 0.502039 | 1.406185 | 1.683 |
| 132002 | terminal_available | 1.721671 | 0.555347 | 1.721671 | 0.021 |

| Seed | GNSS H/V RMSE m | Pure INS 30s H RMS/end, V end m | Pure INS 60s H RMS/end, V end m |
|---:|---:|---:|---:|
| 900 | 1.427/2.125 | 9.458/21.390, 37.583 | 42.694/101.889, 160.128 |
| 132001 | 1.395/2.010 | 12.816/27.122, 9.097 | 24.811/49.416, 65.491 |
| 132002 | 1.437/2.140 | 2.020/3.409, 20.967 | 7.767/15.957, 77.016 |

Seed 900 confirms long-gap dominance (98.462% horizontal SSE). Available H RMSE is below 1 m on this split, but previous independent drives exceeded 1 m. Do not generalize a universal <=1 m guarantee. Pure INS is initialized from exact truth at each gap and is diagnostic, not an online mode or an additive decomposition of correlated filter errors.

Units resolved in code: `ccgins/sim.py:36-58,208-215` converts gyro bias from deg/h to rad/s using pi/180/3600 and accel bias from mg using .001*9.81. Thus sigmas are 1.45444e-4 rad/s and .04905 m/s². ARW/VRW densities are 8.72665e-5 rad/√s and .00166667 m/s/√s. GNSS sigma_h=1 m per horizontal axis, sigma_v=2 m, mp_sigma=.5 m per axis, mp_tau=30 s. Its stationary combined H RMS is sqrt(2*(1+.25))=1.581 m and V RMS sqrt(4+.25)=2.062 m; finite-run correlated multipath starts at zero, so empirical values vary.

Level one-axis endpoint approximations at 30/60 s: accel bias σa*T²/2 gives 22.073/88.290 m; gyro bias gravity coupling g*σg*T³/6 gives 6.421/51.365 m; accel white noise VRW*T^1.5/√3 gives .158/.447 m; gyro white noise g*ARW*T^2.5/√20 gives .944/5.338 m. These omit vibration, bias RW, turning and calibration and are not independent horizontal vector guarantees. A 60 s gap at 20 m/s spans 1.2 km and is a reasonable stress test, not a submeter acceptance promise. Realized mean gap speeds are in budget.json. Indicative warm-start targets remain ~1 m available, 5 m for 30 s, 15 m for 60 s H RMSE; earlier independent 32-drive evidence met these in 18/32, 25/32, 32/32 drives respectively. These are planning thresholds, not validated field or cold-start bounds.

## Versus time

10 s half-open bins; terminal epoch excluded here and reported separately above.

| Seed | Bin start s | H RMSE m | V RMSE m |
|---:|---:|---:|---:|
| 900 | 30 | 1.342 | 1.468 |
| 900 | 40 | 0.793 | 1.259 |
| 900 | 50 | 0.712 | 0.692 |
| 900 | 60 | 0.268 | 0.674 |
| 900 | 70 | 1.581 | 0.686 |
| 900 | 80 | 2.019 | 0.670 |
| 900 | 90 | 0.895 | 0.504 |
| 900 | 100 | 0.775 | 0.519 |
| 900 | 110 | 0.606 | 0.389 |
| 900 | 120 | 0.861 | 0.440 |
| 900 | 130 | 2.153 | 0.484 |
| 900 | 140 | 3.957 | 0.604 |
| 900 | 150 | 7.093 | 0.754 |
| 900 | 160 | 12.995 | 0.786 |
| 900 | 170 | 22.089 | 0.693 |
| 132001 | 30 | 0.984 | 0.477 |
| 132001 | 40 | 0.939 | 0.244 |
| 132001 | 50 | 1.063 | 0.333 |
| 132001 | 60 | 1.135 | 0.441 |
| 132001 | 70 | 2.589 | 0.382 |
| 132001 | 80 | 1.617 | 0.035 |
| 132001 | 90 | 1.128 | 0.102 |
| 132001 | 100 | 0.695 | 0.253 |
| 132001 | 110 | 0.531 | 0.415 |
| 132001 | 120 | 0.121 | 0.511 |
| 132001 | 130 | 0.454 | 0.502 |
| 132001 | 140 | 0.828 | 0.509 |
| 132001 | 150 | 2.687 | 0.607 |
| 132001 | 160 | 3.226 | 0.666 |
| 132001 | 170 | 0.213 | 0.662 |
| 132002 | 30 | 0.690 | 0.334 |
| 132002 | 40 | 0.594 | 0.346 |
| 132002 | 50 | 1.167 | 0.204 |
| 132002 | 60 | 1.788 | 0.325 |
| 132002 | 70 | 3.786 | 0.228 |
| 132002 | 80 | 4.842 | 0.300 |
| 132002 | 90 | 0.612 | 0.215 |
| 132002 | 100 | 0.934 | 0.552 |
| 132002 | 110 | 1.051 | 0.637 |
| 132002 | 120 | 0.883 | 0.525 |
| 132002 | 130 | 2.709 | 0.594 |
| 132002 | 140 | 5.336 | 0.725 |
| 132002 | 150 | 5.639 | 0.896 |
| 132002 | 160 | 3.260 | 0.970 |
| 132002 | 170 | 3.890 | 0.632 |

## Confirmed bug and correction

At parent `570e54a:scripts/audit_scheme.py:72-77,141-143`, a valid configured GNSS gap with no complete IMU step aborts the whole audit. With dt=.1 s, outage [1.99,2.01) suppresses the 2 s GNSS epoch, yet no whole IMU interval fits. The parent CLI exits with ValueError; after it reports the scored missing epoch and n_steps=0 without inventing pure-INS drift. Current `scripts/audit_scheme.py:58-105,144-147` adds opt-in allow_empty for the CLI while preserving strict callers. `tests/test_scheme_audit.py:308` exercises the whole CLI and checks three available GNSS observations, one outage score, and no drift estimate. Online simulation/filter behavior is unchanged.

## End-to-end correctness re-examination

- Truth/IMU (`ccgins/sim.py:164-215`, `ccgins/filters.py:33-46`): ENU navigation, FLU body, body-to-nav matrices derived from ZYX angles, not quaternion propagation in this path. Position uses old velocity and old-attitude specific force; attitude follows the step. Truth inverts this same integrator. Optional fixed Earth rotation and Coriolis invert consistently; default Earth rate is off, gravity is -9.81 Up. No geodetic transport or independent continuous-time integration-error validation is claimed.
- GNSS (`ccgins/sim.py:219-250`, `ccgins/filters.py:122-124,282-286`): +R*body lever matches synthesis and observation. Actual indexed IMU epochs drive fixes; half-open outage flags govern use. GNSS rate is rounded to the IMU grid; 1 Hz example aligns exactly. Correlated multipath is present but white-only filter R (`ccgins/pipeline.py:202`) is a likelihood limitation, not a newly discovered sign/frame bug.
- InEKF (`ccgins/filters.py:93-120,233-291`): first-order Phi/Qd, body bias random walk, invariant attitude/velocity/position couplings, Joseph update and post-injection reset. Bias means can update through cross-covariance but excitation is required; yaw and along-track drift cannot be guaranteed observable from lateral/vertical NHC alone. No new algebra defect established. Joint covariance calibration remains open.
- Motion/outages (`ccgins/pipeline.py:275-318,339-345,444-448`): IMU propagates before updates; invalid GNSS is skipped and motion constraints continue. NHC models zero lateral/vertical speed while simulator has nonzero slip/vertical motion (`ccgins/sim.py:170-174`). ZUPT and odometry are not enabled by this example. This report offers no evidence to change NHC sigma.
- Initialization (`ccgins/pipeline.py:132-158`): truth-relative synthetic warm start, zero bias means and SI bias covariance. Scoring at 30 s is tracking under that prior, not an operational cold-start demonstration. A validated causal initializer with refusal/uptime scoring is still absent.
- Smoothing: no RTS backward pass in online pipeline. An optional smoother would need a separately reported offline metric; the 180 s fix must not improve earlier online states. Prior terminal-fix isolation already verifies that invariant.

## New measured Q limitation

`noise_budget.py` reproduces the exact white-noise density used in `simulate_imu` by segment and compares its average variance to `NoiseParams.from_spec` at nominal 12 m/s (`ccgins/filters.py:59-66`). This is model-input variance, not empirical navigation covariance coverage. It excludes bias RW and cross-state geometry. Truth speed is used only diagnostically.

| Seed | Interval s | Mean speed m/s | Gyro actual/nominal variance | Accel actual/nominal variance |
|---:|---|---:|---:|---:|
| 900 | 30-60 | 16.930 | 1.284 | 1.916 |
| 900 | 60-90 | 10.131 | 0.909 | 0.792 |
| 900 | 90-120 | 6.883 | 0.747 | 0.396 |
| 900 | 120-180 | 8.954 | 0.844 | 0.601 |
| 132001 | 30-60 | 8.175 | 0.806 | 0.513 |
| 132001 | 60-90 | 10.002 | 0.895 | 0.713 |
| 132001 | 90-120 | 5.840 | 0.697 | 0.286 |
| 132001 | 120-180 | 10.336 | 0.932 | 0.926 |
| 132002 | 30-60 | 7.441 | 0.776 | 0.472 |
| 132002 | 60-90 | 12.602 | 1.033 | 1.100 |
| 132002 | 90-120 | 10.404 | 0.919 | 0.791 |
| 132002 | 120-180 | 13.930 | 1.119 | 1.424 |

On seed 900 acceleration variance is 1.916 times nominal before the first gap but .601 times nominal inside the final gap. Across this split it ranges .286-1.916 times nominal. This quantifies a speed-dependent mismatch; it does not establish that modifying Q improves calibration or outage accuracy. A causal estimated-speed Q candidate requires joint heading/tilt/bias coverage testing; substituting truth speed into production would be invalid. No structural change is promoted.

## Validation and residual plan

Full regression: 439 passed in 225.87s. Independent code review PASS with 43 targeted tests and 669 interval cases. All paired budgets and signed traces match. Prior completed trials remain closed.

Whole-scheme completion is not claimed. Remaining work: operational causal initialization and refusal/uptime metrics; independent joint heading/tilt/bias calibration; causal speed-dependent Q and correlated-GNSS model evaluation against maneuver/constraint mismatch; fresh disjoint outage-tail and coverage validation after any structural candidate. Current evidence is insufficient to promote such a candidate. No external blocker; bounded stop at structural-promotion evidence limit. DETECTION FAIL and confirmed_v08=false remain unchanged.
