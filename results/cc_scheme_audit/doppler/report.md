# Whole-scheme budget and optional GNSS antenna velocity audit

Candidate `doppler_1796225655953019356`; parent af18811. MID_AUDIT. Added-sensor experiment only; no production default change. DETECTION FAIL; confirmed_v08=false.

Full external evidence: `/workspace/ccgins-v08/results/cc_scheme_audit/doppler_1796225655953019356/`, including signed traces, time bins, independent verification and final delivery.json. Repository review summary: `results/cc_scheme_audit/doppler/review.md`.

Reproduce using `/workspace/venvs/ccgins/bin/python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 999301 999302 --out /tmp/doppler-before` and `/workspace/venvs/ccgins/bin/python -m scripts.audit_doppler --seeds 900 999301 999302 --out /tmp/doppler-trial`.

## Closure and protocol

Exposure/antenna and earlier negative trials are CLOSED in existing review.json and committed evidence. HEAD matched origin/main; only .dsh-prompts was untracked. No prior work was overwritten. Direction and pending handoff were read first. This round addresses forward-speed observability with an independent velocity sensor rather than revisiting scalar Q or NHC sigma.

Fresh baseline FIRST: configs/example_sim.yaml, seed900 and frozen held-outs999301/999302, duration180s, dt0.01s, scoring t_start30s. Original IMU, GNSS positions, outages, and initialization retained in every pair. IMU-origin estimates and truth are logged at the same epoch. Outages are half-open [60,90),[120,180); the180s reacquisition is a separate available epoch. Historical7.173m is not claimed as this revision's baseline.

## Measured baseline error budget

| Seed | Available H/V m | 30s H/V m | 60s H/V m | Overall H/V m | 60s H SSE % |
|---|---|---|---|---|---|
| 900 | 0.866504 / 0.803878 | 1.612060 / 0.542102 | 11.057185 / 0.597053 | 7.049255 / 0.678215 | 98.3498 |
| 999301 | 1.241279 / 0.358284 | 12.037328 / 0.754715 | 7.984484 / 0.150782 | 7.420302 / 0.417528 | 46.2830 |
| 999302 | 0.955384 / 0.430830 | 0.747421 / 0.595977 | 1.368991 / 0.398505 | 1.107374 / 0.456936 | 61.0919 |

Seed900 long-gap max H=27.843559m. This confirms long-gap dominance for900, not a universal seed-independent result.

Ten-second baseline H RMSE (start s): 30: 1.316m, 40: 0.768m, 50: 0.621m, 60: 0.405m, 70: 1.769m, 80: 2.122m, 90: 0.880m, 100: 0.790m, 110: 0.625m, 120: 0.866m, 130: 2.113m, 140: 3.910m, 150: 7.073m, 160: 13.033m, 170: 22.208m, 180: 1.253m.

GNSS-only H/V valid antenna fixes: 900: 1.427352/2.124529m; 999301: 1.605934/2.208963m; 999302: 1.569589/2.111478m. No GNSS-only outage estimates are invented. Per-axis sigma_h1m, sigma_v2m and correlated mp_sigma0.5m imply stationary H sqrt(2*(1+.25))=1.581m, V sqrt(4+.25)=2.062m; finite GM starts at zero.

## Pure INS and achievable targets

Bias units are resolved by ccgins/sim.py:208–214: gyro30deg/h converted by pi/180/3600, accel5mg by1e-3*9.81 (0.04905m/s²). sim.py:51–60 converts ARW0.3deg/sqrt(h) and VRW0.1m/s/sqrt(h) by60; sampled white divides by sqrt(dt), bias walks multiply by sqrt(dt). Speed-dependent vibration is additionally present; quoting ARW/VRW alone understates this test.

Fresh seed900 exact-truth-initialized raw INS H RMSE30/60s=9.458108/42.694049m, endpoints=21.390072/101.888813m. Vertical endpoints=37.582548/160.127972m. These reset at each entry and retain unknown biases; they are not aided-posterior predictions.

At20m/s, flat per-axis endpoint scales30/60s: accel bias22.0725/88.29m; gyro tilt6.42063/51.36504m; accel white including vibration3.95285/11.18034m; gyro white1.69854/9.60842m. Quadrature H endpoint prior33.0824/146.0153m. These are neither time RMSE nor bounds (all terms in before/budget.json).

At20m/s a60s gap covers1.2km, a useful stress test but an unrealistic sub-metre guarantee for this IMU and absent forward speed. Seed900 actually covers537.138m at mean8.9523m/s. Planning targets, not acceptance bounds: available H0.7–1.5m/V0.2–1.5m;30s H1–5m/V0.2–2m;60s H3–15m/V0.2–2m with tails. Do not promote these three runs to reliability guarantees.

## End-to-end correctness inspection and limits

No new proven production bug found; no speculative production fix. File/line anchors below identify audited equations and limitations, not invented bugs. Prior corrected bugs remain recorded in previous reports.

- Simulator truth/IMU: sim.py:174–197 inverts mechanization (filters.py:38–50). ENU navigation/FLU body, body-to-navigation R; geometry.py:51–59 uses ZYX matrices and SO(3), no quaternion state. p/v use current force and R before attitude advance. Constant gravity is intentional; optional Earth rotation/Coriolis are mirrored. Local flat model omits geodetic transport, a scope limitation.
- GNSS: sim.py:231–247 rounds cadence to IMU grid, elapsed-time GM multipath, +R*lever antenna offset, valid flags for outages. filters.py:243–249,407–411 use matching sign/frame. sigma_h is per horizontal axis. Scores use IMU origin; raw fixes score the antenna.
- InEKF: filters.py:354–422 uses right-invariant SE_2(3), additive body biases and cross terms. filters.py:185–211 uses first-order core Phi/Q and exact auxiliary GM decay; finite-step approximation remains. Joseph update, injection/reset at214–237,382–405; position covariance mapped through physical-position Jacobian. Existing Jacobian/discretization/reset tests are retained; no complete symbolic proof asserted.
- Constraints: pipeline.py:503–508 and filters.py:273–277,413–416 implement lateral/vertical NHC only. No forward-speed measurement from NHC. Simulated slip/heave make it approximate. Optional ZUPT/ZARU are disabled here; stop safeguards at pipeline.py:441–466 apply when enabled.
- Alignment: pipeline.py:159–185,305–320 uses truth-perturbed synthetic warm start in this example; sensor-only startup/refusal in startup.py is separate and availability remains unresolved. This trial cannot establish deployable startup availability.
- Outages/timing: pipeline.py:424–438,614–617,735–747 propagates k→k+1, updates only valid fixes, logs same-epoch posteriors. t_start30 excludes initial convergence but retains reacquisition effects. Future180s fix cannot affect earlier online estimates.
- Smoothing: none added. Any future RTS metric must be separately labeled post-processing and handle invariant/reset coordinates. Terminal reacquisition would add future information.

## Structural added-sensor trial

Independent synthetic GNSS antenna velocity,1Hz at native valid fix epochs, per-axis white sigma0.1m/s, independent RNG(seed+7000000). No aiding inside either outage. Receiver model z_v=v+R*(omega_body cross lever)+noise; filter uses measured gyro-bg at that epoch. Invariant Jacobian [-skew(h), I, 0, R*skew(lever), 0] plus zero auxiliary columns. See scripts/audit_doppler.py:20–30. It retains antenna rotation rather than silently treating the antenna as the IMU origin. Measurements are generated from truth as all synthetic sensors are, but truth is not supplied to navigation updates.

Approximation: gyro sample noise in rotational lever correction is neglected in Doppler R; the discrete truth gyro is an interval rotation rate treated as the epoch rate. Independent white Doppler assumes no multipath, velocity bias or loss beyond the position-validity mask. These are explicit sensor-scenario limitations and prohibit production/default promotion or receiver performance claims.

Frozen criterion: both held-out H60 RMSE values must improve vs native. This is a reason to investigate a velocity-capable receiver, not evidence for changing the original sensor-only filter. No hyperparameter selection or retuning after outcomes.

| Seed | Arm | Available H/V m | 30s H/V m | 60s H/V m | Overall H/V m |
|---|---|---|---|---|---|
| 900 | native | 0.866504 / 0.803878 | 1.612060 / 0.542102 | 11.057185 / 0.597053 | 7.049255 / 0.678215 |
| 900 | doppler | 0.527233 / 0.577310 | 1.132396 / 0.627291 | 9.584407 / 0.603665 | 6.089947 / 0.598132 |
| 999301 | native | 1.241279 / 0.358284 | 12.037328 / 0.754715 | 7.984484 / 0.150782 | 7.420302 / 0.417528 |
| 999301 | doppler | 1.043135 / 0.197560 | 3.458029 / 0.291466 | 3.786109 / 0.112721 | 2.925016 / 0.194128 |
| 999302 | native | 0.955384 / 0.430830 | 0.747421 / 0.595977 | 1.368991 / 0.398505 | 1.107374 / 0.456936 |
| 999302 | doppler | 0.802018 / 0.336487 | 0.625573 / 0.492022 | 1.073529 / 0.398630 | 0.892438 / 0.396534 |

Entry120s forward-axis accel-bias posterior sigma/error (m/s²), and ENU velocity error norm (m/s):

| Seed | Arm | Forward bias sigma | Forward bias error | Velocity error norm |
|---|---|---|---|---|
| 900 | native | 0.004290 | -0.005130 | 0.020663 |
| 900 | doppler | 0.004179 | -0.004009 | 0.041781 |
| 999301 | native | 0.005625 | 0.000963 | 0.145370 |
| 999301 | doppler | 0.005511 | 0.000225 | 0.054714 |
| 999302 | native | 0.004363 | -0.009478 | 0.088081 |
| 999302 | doppler | 0.004085 | -0.008379 | 0.033273 |

Per-segment position consistency (correlated epoch coverage, not independent trials):

| Seed | Arm | Available H95 | 30s H95 | 60s H95 | 60s H ANEES/dim |
|---|---|---|---|---|---|
| 900 | native | 1.0000 | 1.0000 | 1.0000 | 1.3697 |
| 900 | doppler | 1.0000 | 1.0000 | 1.0000 | 2.0710 |
| 999301 | native | 0.7604 | 0.4033 | 1.0000 | 0.5541 |
| 999301 | doppler | 0.8968 | 1.0000 | 1.0000 | 0.1534 |
| 999302 | native | 1.0000 | 1.0000 | 1.0000 | 0.1023 |
| 999302 | doppler | 0.9834 | 1.0000 | 1.0000 | 0.2766 |

## Interpretation

Frozen H60 criterion passes on both held-outs. Added velocity helps this synthetic scenario, but the forward-axis bias sigma only falls modestly: the result does not establish full tilt/bias observability. Seed900 entry velocity error norm can increase even while integrated outage error falls; do not attribute the entire gain to a single state. Seed999301 native30s H RMSE exceeds the planning range above, demonstrating those targets are not bounds. Per-segment covariance coverage still needs calibration. Trial status NOT_PROMOTED: further added-sensor study justified, production/default unchanged.

## Review, regression and residual plan

Independent review PASS on the final six arms, final focused regression2 passed in2.63s, independent focused regression11 passed in22.56s. Full regression: 756 passed in 647.14s (0:10:47). Status is recorded in external reviews/independent.md and delivery.json; repository review.md preserves the bounded reviewer verdict. Native paired segment dictionaries must exactly match the fresh baseline. Saved signed error traces permit independent arithmetic and epoch-validity checks. Full test output stays external, never committed as a raw log.

The full scheme remains MID_AUDIT. Next: validate actual GNSS Doppler error, correlations and outage availability before adding a production sensor API; run more independent sensor-noise seeds and adverse receiver velocity biases; quantify information gains versus changed sensor scenario, then revisit maneuver-aware forward-bias/tilt estimation. Sensor-only startup service availability, joint uncertainty calibration, matched-speed field tails, HPL and DETECTION remain open. No RTS or V0.8 claim. No concrete execution blocker; bounded evidence stop.
