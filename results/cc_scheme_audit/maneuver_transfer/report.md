# Whole-scheme positioning audit and maneuver timing

Candidate maneuver_transfer_1796245005113753212. Baseline 95784709d977855c4b06535d3266b961adbef007, matching origin/main when work began. Whole scheme MID_AUDIT. DETECTION FAIL, confirmed_v08=false.

## Prior work

Exposure and antenna-point closure is already in main at bffc942. The separate legacy antenna directory was an incomplete artifact handoff for that delivered work. Its final evidence lives in the repository under results/cc_scheme_audit/matched_antenna. The unfinished maneuver timing scripts and three-seed baseline were resumed, with three additional seeds frozen before confirmation.

## Measured reference budget

Online IMU-origin posterior against exact-epoch truth at 10 Hz, config example_sim.yaml, full duration 180 s, score from 30 s. Half-open gaps [60,90) and [120,180). The recovered 180 s fix belongs to available and has its own row in the evidence. Raw GNSS residuals compare antenna to antenna. The 30 s warm-up exclusion applies only to this benchmark and can hide unavailable sensor startup.

Seed 900 long gap contributes 98.350% of horizontal SSE. Its 10.696 m along-track and 2.802 m cross-track RMSE imply 93.58% of its H SSE is along-track. The short gap contributes 1.045% and available 0.605%. Overall H RMSE is 7.049 m and the long-gap H maximum is 27.844 m. Historical figures 7.173 m and about 28 m are reported historical values. The current replay measures 0.867 m available H RMSE on seed 900. Seed 999901 exceeds 1 m.

GNSS uses 1 m per horizontal axis, 2 m vertical, and 0.5 m stationary multipath with 30 s correlation. Stationary antenna RMS is 1.581 m H and 2.062 m V by quadrature. Seed 900 measured at 61 valid scored fix epochs is 1.427 m H and 2.125 m V. Multipath starts at zero, so the stationary expression is a reference scale.

The simulator converts 30 deg/h to 0.00014544 rad/s and 5 mg to 0.04905 m/s² (sim.py:208–209). ARW and VRW divide by 60, with gyro also converted from degrees to radians (sim.py:51–60). Per-sample rate noise scales with 1/sqrt(dt), bias walks with sqrt(dt), and sample vibration with forward speed (sim.py:210–215). A flat, one-axis constant unestimated bias gives accelerometer endpoint scales bT²/2 of 22.07/88.29 m and gyro tilt/gravity scales gbT³/6 of 6.42/51.37 m at 30/60 s. Including the simulator white/vibration/walk terms gives H endpoint RMS priors of 33.08/146.02 m at constant 20 m/s (scripts/audit_drift_prior.py:8–44). Seed 900 noisily propagated from exact position, velocity and attitude at gap entry, with unestimated biases, measures H RMS 9.46/42.69 m and endpoints 21.39/101.89 m. Corresponding V RMS is 17.06/71.52 m and endpoint magnitudes are 37.58/160.13 m. These RMS and endpoint quantities serve different comparisons.

For planning, the observed runs support available H around 0.8–1.2 m and V roughly 0.5–1 m, H in the low single digits over 30 s, and H from several metres to low tens over 60 s with constraints. V around 1 m is a reasonable target for both gaps with ground constraints. These are provisional goals conditional on adequate startup and excitation. Sustained 20 m/s would cover 1.2 km in 60 s. Seed 900 averages only 8.95 m/s horizontally in the long gap and covers 537 m. This remains a reasonable MEMS stress test. Universal sub-metre online performance or matched-speed field tails are unsupported.

## Correctness and operational limits

- Truth and mechanization agree on local ENU navigation, forward-left-up body axes, body-to-navigation SO(3) matrices, old-attitude force and second-order position (sim.py:3–5,168–197 and filters.py:38–50). There is no quaternion in this path. Default gravity is [0,0,-9.81] m/s², and earth rotation is optional with matching rotation and Coriolis corrections. Fixed tangent axes neglect transport and curvature. Simulation closes the very mechanization it inverts, which limits independent integration validation.
- GNSS uses a positive body lever of [0.5,0,1.2] m, rounded IMU-grid epochs and correlated multipath evolved through invalid fixes (sim.py:218–247). Filter uses the same antenna model and augments the prediction with a colored state (filters.py:243–249). Pipeline validates indices and times at pipeline.py:218–230, then propagates to the measurement epoch and skips invalid rows at pipeline.py:434–439,615–617. The terminal recovery cannot affect past estimates.
- The InEKF has right-invariant navigation error and additive body bias error (filters.py:354–380), with group injection/reset at 382–405 and matching antenna, NHC and physical position Jacobians at 407–422. Filter covariance uses first-order Phi/Qd and exact decoupled Gauss–Markov dynamics at 185–205. Nominal fixed IMU noise at 12 m/s approximates speed-varying vibration (filters.py:61–84, pipeline.py:294,434). These approximations remain relevant to calibration. This pass found no new Jacobian sign or Q discretization defect.
- NHC constrains body lateral and vertical velocity (pipeline.py:384,503–508) with slip and heave present in truth (sim.py:170–174). It has no direct forward-speed channel. Excitation can separate some tilt/accelerometer-bias effects before a gap, with regressor strength dependent on the route. Optional ZUPT has quiet and stationarity checks, GNSS confirmation and optional wheel stop confirmation (pipeline.py:441–466). It is disabled in the reference. No wheel, independent Doppler or new pseudo-observation is entered in the timing trial.
- Warm alignment uses perturbed truth and a physical prior (pipeline.py:159–185), mapped into invariant coordinates (filters.py:428–444). Sensor startup can refuse and initializes only when it has causal information (pipeline.py:307–319). The audit reproduced a live TCN failure at the pre-fix pipeline.py:491–495 and learning.py:64–75,156–160. Its absolute-epoch gate ran with one estimated attitude and 100 raw IMU samples after a delayed start. It now waits for a complete post-start attitude window at pipeline.py:422–432,494–503. The regression applies a genuine TCN to delayed batch sensor startup and independently checks the A and guard windows against exact raw slices at every eligible cadence. Warm and legacy live inference retain their prior timing. The default NHC budget remains byte-identical across the three before/after traces. The fix restores local execution, and does not establish TCN accuracy or increase the causal alignment acceptance rate.
- Online metrics use same-epoch IMU-origin posterior positions (pipeline.py:733–738 and scripts/audit_scheme.py:30–86). Smoothing is absent. An optional RTS experiment would need stored manifold transition and cross-covariance with an independent offline score. The final gap's only future GNSS fix is at the endpoint in this scenario, an explicit limitation for such a trial.

## Structural accuracy experiment

Apply the same smooth yaw and forward-speed pulse in 30–60 s, 90–120 s, or both. Preserve body lateral and vertical velocities and keep gap rotations/velocities fixed. Changed route positions and speed-dependent vibration are legitimate intervention effects. Standardized random draws and bias realizations remain paired. Pulse injection is a scenario change with native monitoring and filter settings. A road-feasible trajectory generator and independent sensor data are required for external interpretation.

The inherited three seeds all show gains for early and both pulses. On the frozen confirmation, seed 1001201 regresses from 5.570 m to 5.617 m (early) or 5.621 m (both). Both inherited criteria therefore fail confirmation. On that seed, both pulses slightly improve absolute entry forward-speed error (0.02166 to 0.02141 m/s) but increase absolute corrected forward specific-force error (0.00444 to 0.00502 m/s²). On 1001203 the same pulses improve H60 despite worsening both of those absolute entry errors. Those snapshot values cannot identify a sole causal contributor. This experiment is closed unpromoted. It supplies no default route accuracy gain.

## Numerical evidence

### Reference before → after, metres H / V

| Seed | Available | 30 s outage | 60 s outage | Overall |
|---|---:|---:|---:|---:|
| 900 | 0.867 / 0.804 → 0.867 / 0.804 | 1.612 / 0.542 → 1.612 / 0.542 | 11.057 / 0.597 → 11.057 / 0.597 | 7.049 / 0.678 → 7.049 / 0.678 |
| 999901 | 1.102 / 0.595 → 1.102 / 0.595 | 2.675 / 0.908 → 2.675 / 0.908 | 8.571 / 0.384 → 8.571 / 0.384 | 5.593 / 0.604 → 5.593 / 0.604 |
| 999902 | 0.762 / 0.470 → 0.762 / 0.470 | 1.739 / 0.349 → 1.739 / 0.349 | 3.178 / 0.458 → 3.178 / 0.458 | 2.207 / 0.443 → 2.207 / 0.443 |

### Seed 900 versus time, metres

| Window start (s) | H RMSE | V RMSE |
|---:|---:|---:|
| 30 | 1.316 | 1.374 |
| 40 | 0.768 | 1.132 |
| 50 | 0.621 | 0.556 |
| 60 | 0.405 | 0.533 |
| 70 | 1.769 | 0.552 |
| 80 | 2.122 | 0.541 |
| 90 | 0.880 | 0.362 |
| 100 | 0.790 | 0.416 |
| 110 | 0.625 | 0.316 |
| 120 | 0.866 | 0.389 |
| 130 | 2.113 | 0.435 |
| 140 | 3.910 | 0.559 |
| 150 | 7.073 | 0.712 |
| 160 | 13.033 | 0.745 |
| 170 | 22.208 | 0.652 |
| 180 | 1.253 | 0.345 |

### Maneuver variants, metres H / V

| Seed | Variant | Available | 30 s outage | 60 s outage | Overall |
|---|---|---:|---:|---:|---:|
| 900 | native | 0.867 / 0.804 | 1.612 / 0.542 | 11.057 / 0.597 | 7.049 / 0.678 |
| 900 | early | 0.853 / 0.790 | 1.598 / 0.544 | 10.892 / 0.586 | 6.944 / 0.668 |
| 900 | late | 0.870 / 0.804 | 1.612 / 0.542 | 10.692 / 0.588 | 6.821 / 0.675 |
| 900 | both | 0.856 / 0.791 | 1.598 / 0.544 | 10.532 / 0.577 | 6.719 / 0.665 |
| 999901 | native | 1.102 / 0.595 | 2.675 / 0.908 | 8.571 / 0.384 | 5.593 / 0.604 |
| 999901 | early | 1.128 / 0.566 | 2.953 / 1.072 | 8.414 / 0.370 | 5.528 / 0.642 |
| 999901 | late | 1.110 / 0.570 | 2.675 / 0.908 | 8.287 / 0.389 | 5.420 / 0.596 |
| 999901 | both | 1.135 / 0.540 | 2.953 / 1.072 | 8.138 / 0.375 | 5.360 / 0.635 |
| 999902 | native | 0.762 / 0.470 | 1.739 / 0.349 | 3.178 / 0.458 | 2.207 / 0.443 |
| 999902 | early | 0.751 / 0.459 | 1.868 / 0.339 | 3.148 / 0.460 | 2.210 / 0.438 |
| 999902 | late | 0.811 / 0.468 | 1.739 / 0.349 | 3.013 / 0.456 | 2.120 / 0.442 |
| 999902 | both | 0.801 / 0.457 | 1.868 / 0.339 | 2.985 / 0.458 | 2.125 / 0.437 |
| 1001201 | native | 1.438 / 0.252 | 3.427 / 0.263 | 5.570 / 0.687 | 3.947 / 0.477 |
| 1001201 | early | 1.424 / 0.254 | 3.459 / 0.256 | 5.617 / 0.698 | 3.977 / 0.483 |
| 1001201 | late | 1.500 / 0.249 | 3.427 / 0.263 | 5.575 / 0.673 | 3.959 / 0.469 |
| 1001201 | both | 1.486 / 0.251 | 3.459 / 0.256 | 5.621 / 0.683 | 3.988 / 0.474 |
| 1001202 | native | 0.976 / 0.678 | 3.604 / 1.136 | 10.816 / 1.724 | 7.053 / 1.276 |
| 1001202 | early | 0.954 / 0.664 | 3.845 / 1.123 | 10.738 / 1.711 | 7.029 / 1.264 |
| 1001202 | late | 0.942 / 0.695 | 3.604 / 1.136 | 10.188 / 1.847 | 6.667 / 1.347 |
| 1001202 | both | 0.918 / 0.682 | 3.845 / 1.123 | 10.111 / 1.833 | 6.645 / 1.335 |
| 1001203 | native | 0.999 / 0.276 | 4.406 / 0.727 | 2.957 / 0.215 | 2.788 / 0.393 |
| 1001203 | early | 0.996 / 0.285 | 4.595 / 0.839 | 2.907 / 0.222 | 2.828 / 0.439 |
| 1001203 | late | 0.996 / 0.273 | 4.406 / 0.727 | 2.881 / 0.217 | 2.756 / 0.393 |
| 1001203 | both | 0.993 / 0.283 | 4.595 / 0.839 | 2.833 / 0.223 | 2.797 / 0.439 |

## Delivery status

Fresh full regression: 772 passed in 144.40s (0:02:24). Separately staffed independent code review PASS, with 17 focused tests and independent signed-error/bin reconstruction. The maneuver hypothesis is CLOSED_UNPROMOTED. The intended runtime fix and audit evidence are ready for a bounded commit; this does not close the whole scheme. DETECTION FAIL and confirmed_v08=false. Final commit/push identity is recorded in delivery.json.
