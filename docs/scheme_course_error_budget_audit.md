# First-course error decomposition and scheme audit checkpoint

Candidate `scheme_course_error_budget`; parent `06aaeed`; new_work=true. Structured MID_AUDIT, not a completed cold-start implementation. DETECTION FAIL; confirmed_v08=false.

## Measured error budget first

Fresh configs/example_sim.yaml, seed 900 and held-out 126001/126002, duration 180 s, scoring from 30 s. H/V RMSE metres below. Before/after production traces and budgets are compared in verification.json. No online algorithm changed.

| Seed | Segment | H RMSE | V RMSE | H SSE % |
|---:|---|---:|---:|---:|
| 900 | outage_60_90 | 1.488475 | 0.676636 | 0.899 |
| 900 | outage_120_180 | 11.016203 | 0.640390 | 98.462 |
| 900 | available | 0.886598 | 0.902407 | 0.639 |
| 900 | overall | 7.019110 | 0.762560 | 100.000 |
| 900 | available_30_60 | 0.989350 | 1.185786 | 0.397 |
| 900 | available_90_120 | 0.767795 | 0.474157 | 0.239 |
| 900 | terminal_available | 1.386857 | 0.378029 | 0.003 |
| 126001 | outage_60_90 | 4.445979 | 0.302969 | 42.994 |
| 126001 | outage_120_180 | 3.527424 | 0.433276 | 54.128 |
| 126001 | available | 0.812736 | 0.824128 | 2.878 |
| 126001 | overall | 3.031330 | 0.604428 | 100.000 |
| 126001 | available_30_60 | 0.900944 | 0.366746 | 1.766 |
| 126001 | available_90_120 | 0.712811 | 1.107254 | 1.105 |
| 126001 | terminal_available | 1.021992 | 0.192614 | 0.008 |
| 126002 | outage_60_90 | 7.235807 | 0.446608 | 78.002 |
| 126002 | outage_120_180 | 2.436741 | 0.452704 | 17.692 |
| 126002 | available | 1.201046 | 0.768983 | 4.305 |
| 126002 | overall | 3.662715 | 0.598796 | 100.000 |
| 126002 | available_30_60 | 1.596980 | 0.920465 | 3.800 |
| 126002 | available_90_120 | 0.576928 | 0.580802 | 0.496 |
| 126002 | terminal_available | 1.411312 | 0.126572 | 0.010 |

Seed 900 overall is 7.019110 m; historical 7.173 m/28 m describes an earlier baseline, not a newly measured comparator. Its final gap contributes 98.462% of horizontal SSE and peaks at 27.684 m. Both new held-out seeds have larger short-gap RMSE. However, duration-weighted SSE is long-gap dominated on 126001 (54.128% versus 42.994% short) and short-gap dominated on 126002; RMSE and SSE dominance are different comparisons. Seed 900 10 s horizontal bins in the short gap are 0.27/1.58/2.02 m, and in the long gap 0.86/2.15/3.96/7.09/12.99/22.09 m; all seeds' bins and signed histories are in before/ and after/.

GNSS-only is antenna-referenced; online scoring is IMU-origin-referenced at the identical epoch. The terminal 180 s fix is outside the half-open final outage and scored separately. GNSS sigma_h=1 m/axis, sigma_v=2 m, mp_sigma=0.5 m/axis, mp_tau=30 s. Seed 900 measured GNSS H/V RMS=1.427352/2.124529 m. Stationary marginal scales including multipath are 1.581/2.062 m; correlation and zero-start multipath explain finite-run variation.

The code resolves gyro bias 30 deg/h and accel bias 5 mg at ccgins/sim.py:204-205, giving 1.45444e-4 rad/s and 0.04905 m/s². ARW/VRW are 8.72665e-5 rad/sqrt(s) and 0.00166667 m/s/sqrt(s) (sim.py:55-58). First-order per-axis endpoint scales at 30/60 s are accel bias 22.073/88.290 m, gyro bias gravity coupling 6.421/51.365 m, base accel white 0.158/0.447 m and base gyro white 0.944/5.338 m. These are scales, not additive measured attribution. Truth-initialized raw pure INS seed 900 H RMS/end is 9.458/21.390 m at 30 s and 42.694/101.889 m at 60 s. Its actual gap mean speeds are 10.13/8.95 m/s, despite vmax=20 m/s. A 60 s loss at this grade is a demanding reasonable synthetic test; universal sub-metre outage performance is unsupported.

Planning targets remain available about 1 m, short gap low single digits, long gap several to low tens, conditional on alignment, excitation and noise. Prior independent 32-run warm-start medians were 0.97/2.55/3.37 m for available/short/long, empirical p90 1.35/8.38/7.18 m. These are measured sample descriptors, not deployment guarantees. New held-out 126002 available RMS 1.201 m and short gap 7.236 m illustrate the limitations.

## New alignment decomposition

The previous first-course study measured availability only. The new script scripts/audit_course_error_budget.py:23-50 selects the first eligible candidate using GNSS and measured gyro, then evaluates observed antenna course, noiseless antenna course and noiseless IMU-origin course at exactly those fixes. Instantaneous body yaw is used only for scoring. Angular increments telescope modulo 360 degrees; their variances must not be summed as independent components. Noise includes both white GNSS error and multipath; this study does not separate those contributions.

At seed 900's first candidate (10 s), observed yaw error is +4.236237 degrees, ideal antenna error +0.012788, origin course error +0.006245, noise increment +4.223449 and lever increment +0.006543. Across 32 fresh seeds 126001–126032, all eventually qualify; 29 qualify by 30 s. Seeds 126010/126019/126032 first qualify at 96/38/93 s. All 32 are retained, including those missing scoring start and the first outage.

| Component, degrees | RMS | Median absolute | Max absolute |
|---|---:|---:|---:|
| Observed course minus yaw | 2.673021 | 1.918346 | 6.512358 |
| Noiseless antenna course minus yaw | 0.083401 | 0.008249 | 0.415316 |
| Noiseless origin course minus yaw | 0.088761 | 0.004815 | 0.445795 |
| Observed minus noiseless antenna | 2.670552 | 1.908397 | 6.523392 |
| Noiseless antenna minus origin | 0.008447 | 0.006467 | 0.030480 |

GNSS course noise dominates at this selected startup epoch in this synthetic forward-drive sample. Small lever contribution here does not justify omitting the lever model in general. Course may fail under reverse motion, slip or turns. Selection conditions on noisy fitted speed and measured rotation; these statistics do not establish unbiased heading covariance. No candidate is injected into the filter and no accuracy gain is claimed.

## End-to-end correctness and limitations

The retained [end-to-end audit](scheme_independent_outage_tails_audit.md) covers all equations and previous fixes. Its artifact copy is prior_end_to_end_audit.md. Current review also inspected simulator unit conversions and lever application (sim.py:200-243), truth-relative startup (pipeline.py:132-145), and candidate selection/evaluation separation. No new production bug is established in this round, so there is no justified production fix or NHC tuning.

- Truth/IMU: ENU navigation, FLU body, body-to-nav matrices; no quaternion state. Truth synthesis and old-R acceleration/position/velocity/attitude integration agree (sim.py:130-193; filters.py:33-48). Constant gravity and default omitted Earth rotation are shared; explicit Earth inversion is matched. Fixed tangent plane and shared truth/filter integration are optimistic scenario limitations.
- GNSS: +R lever application (sim.py:239) matches prediction and invariant Jacobian (filters.py:122-124,282-286). Actual fix epochs drive correlated multipath. Nominal white R does not model multipath temporal correlation (pipeline.py:189); this remains a calibration limitation with prior closed ablations, not a newly found sign or timing defect.
- InEKF: body bias subtraction, first-order Phi/Qd and invariant noise maps (filters.py:93-102,233-255), Joseph/reset covariance (105-120) and additive bias injection (257-265) remain as audited. Nominal-speed process noise and correlated NHC mismatch limit calibration. Bias/heading observability depends on excitation; candidate course alone supplies no joint tilt/bias covariance.
- Constraints: NHC lateral/vertical body velocities (pipeline.py:325-330; filters.py:288-291) approximate small nonzero simulated slip/vertical velocity. Optional ZUPT is causal but off; odometer is off. No added sensor is assumed.
- Alignment: pipeline.py:132-145 is perturbed-truth warm start with 3 degree yaw sampling and 5 degree yaw prior sigma; this is explicitly not sensor-only initialization. New course statistics are compatible with degree-scale yaw errors but do not validate that prior or its joint covariance.
- Outages/logging: propagation and constraints continue while invalid GNSS is skipped. Updates are logged at the same truth epoch. t_start=30 and the terminal update follow the established contract. No smoothing is present; any future RTS result must be offline and separately scored.

## Residual plan and honest stop

This is additional diagnostic evidence, not completion of the whole scheme. Next implement a separately selected causal cold-start benchmark with explicit unavailable intervals, sensor-derived position/velocity and joint attitude/lever uncertainty; test reverse/low-motion starts and report both time without solution and post-init error. Then validate pre-gap covariance jointly with correlated measurement/process mismatch on independent drives. Existing negative Q/NHC trials remain closed. No external blocker; evidence scope is the limitation. DETECTION stays FAIL; confirmed_v08=false.

Reproduce with /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_course_error_budget --out course.json --seeds 900 $(seq 126001 126032), and -m scripts.audit_scheme --out before --seeds 900 126001 126002. Regression and independent review are recorded in the delivery artifacts.

Validation: 414 passed in 167.33s (0:02:47). Independent initial report review FAIL (SSE versus RMSE wording), corrected and re-reviewed PASS; reviews/course_error_budget_review_initial.md and reviews/course_error_budget_review.md preserve both verdicts. Before/after budget and three signed traces are byte-identical.
