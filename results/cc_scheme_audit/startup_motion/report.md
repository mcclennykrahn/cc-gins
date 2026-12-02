# Startup information and whole-scheme error budget

Candidate `startup_motion_1796242506328172563`, parent `b9292b7`. **MID_AUDIT; quadratic trial CLOSED_UNPROMOTED. DETECTION FAIL; confirmed_v08=false.** Resumed the genuinely incomplete course_acceleration delivery before continuing with fresh held-outs999801/999802. Prior exposure/antenna and reviewed negative trials remain closed. No new proven production bug or accuracy/availability promotion. A private linear-fit extraction and optional experiment are the only startup code changes.

## Measured error budget FIRST

configs/example_sim.yaml,180s,seed900,100Hz,t_start30s. Online posterior IMU-origin ENU position, same logged truth epoch, half-open outages[60,90),[120,180). At180s GNSS returns; the terminal available sample is separate in budget.json. Historical7.173m/28m is contextual, not a new baseline measurement. Ten-second bins, signed CSV errors, heading projections, coverage/NEES, exposure and available subintervals are retained in before/budget.json.

|Seed|Segment|H RMS m|V RMS m|H max m|H SSE %|
|---|---|---:|---:|---:|---:|
|900|available|0.866504|0.803878|1.714647|0.605|
|900|outage_60_90|1.612060|0.542102|2.594549|1.045|
|900|outage_120_180|11.057185|0.597053|27.843559|98.350|
|900|overall|7.049255|0.678215|27.843559|100.000|
|999801|available|1.186179|0.371031|2.696983|19.443|
|999801|outage_60_90|1.534189|0.355100|3.499329|16.235|
|999801|outage_120_180|2.159300|0.129369|3.570744|64.322|
|999801|overall|1.702232|0.294980|3.570744|100.000|
|999802|available|1.489179|0.395326|2.310400|8.918|
|999802|outage_60_90|3.262486|0.463065|5.668227|21.366|
|999802|outage_120_180|4.167111|0.441781|8.685302|69.716|
|999802|overall|3.155407|0.428309|8.685302|100.000|

Seed900 final gap dominates98.35% of horizontal SSE. Fresh held-outs also have final-gap pluralities, but this is not a universal claim: prior999701/999702 were short-gap dominated. Available<=1m is supported for seed900 only, not these held-outs. No additional baseline metrics are invented.

|Seed|GNSS-only H/V RMS m|Truth-start INS30 H RMS/end m|Truth-start INS60 H RMS/end m|
|---|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|
|999801|1.751/2.117|14.577/32.732|58.330/118.488|
|999802|1.984/2.244|16.997/39.131|70.182/154.007|

Pure INS resets at exact truth independently for each gap, without bias correction or NHC; it is a diagnostic, not deployable service. GNSS-only scores actual valid antenna fixes including multipath and never fills outages. Full vertical INS numbers and flat endpoint priors are retained in JSON.

## Units, realism and end-to-end reassessment

- **Units and IMU synthesis:** sim.py:55-58 converts ARW0.3deg/sqrt(h) to8.72665e-5rad/sqrt(s), VRW0.1 to0.00166667m/s/sqrt(s). sim.py:208-214 resolves turn-on bias30 as deg/h (1.45444e-4rad/s),5 as mg (0.04905m/s²), walk scales sqrt(dt), sample noise divides sqrt(dt). Speed-dependent vibration is additional and must not be silently omitted from a drift estimate. One-axis unaided acceleration-bias endpoint scales22.07/88.29m and gyro-tilt scales6.42/51.36m at30/60s are prior scales, not posterior forecasts.
- **Truth/frames/integration:** sim.py:170-197 and filters.py:38-49 consistently use local ENU, body FLU, body-to-nav rotation matrices, start-tagged specific force and second-order position. Right body rotation and optional left Earth rotation match. No quaternion is used in this path. Default gravity[0,0,-9.81] and absent Earth rotation match; optional Earth Coriolis is supported, transport-rate/local curvature omitted. Inverse-generated truth makes closure a consistency test, not independent physical validation.
- **GNSS/lever/timing:** sim.py:231-247 rounds cadence to IMU grid, uses elapsed-time multipath decay and +R*body_lever. filters.py:245-253 and407-411 use the same antenna prediction/Jacobian. pipeline.py:195-241 checks epoch alignment. Filter scoring is at IMU origin; GNSS-only at antenna. sigma_h1m/axis, sigma_v2m, mp_sigma0.5m,tau30s; steady GNSS marginal expected horizontal RMS sqrt(2*(1²+.5²))=1.581m and vertical2.062m, not guarantees for a short correlated realization. No new lever sign or epoch bug found.
- **InEKF/noise/bias:** filters.py:358-379 includes gravity, bias and invariant gyro-bias v/p couplings; injection382-390, reset392-405, physical covariance transform428-444. Core first-order Phi/Qd185-192 is an approximation, scalar GNSS GM199-205 exact. Navigation has no direct forward-speed observation; maneuvers indirectly constrain biases before gaps. Prior discretization/observability studies remain evidence, not unfinished work or new fixes.
- **Constraints:** pipeline.py:506-508 applies NHC lateral/vertical body velocity; filters.py:413-416 has matching Jacobian. Forward speed remains unconstrained by NHC. Simulated slip sim.py:171-173 makes it a soft model. ZUPT zupt.py:94-96 is available but disabled here; quiet IMU cannot establish zero translation. No tiny NHC-sigma trial is justified by this budget.
- **Initialization/availability/covariance:** pipeline.py:159-185 warm initialization is truth-perturbed, not deployable. Sensor branch309-320 explicitly refuses and skips the initializing fix. startup.py:110-119 transports leveling vectors into a common body frame (prior reviewed fix). Earth-rate-neglected startup chain99-119, shared-fix/course correlations and selection covariance307-326 remain limitations requiring separate calibrated work. No new confirmed defect is asserted.
- **Outages/smoothing/integrity:** pipeline.py:617 consumes valid fixes; propagation/NHC continue through gaps. No RTS smoother was run. Any future RTS metric must be separately labeled postprocessing; a terminal gap has no future fix within the gap until180s. Historical coverage~0.69 versus nominal0.95, HPL absence, substitute field data and DETECTION remain unresolved. Correlated epoch fractions from three runs do not establish reliability.

Provisional engineering targets: available H1–2m/V1–3m; aided30s H a few metres and aided60s H order10m. These are descriptive planning scales, not validated bounds: prior held-outs exceed5m in short gaps. A60s outage at20m/s spans1.2km and is a reasonable stress test, but a sub-metre unaided online guarantee is unrealistic for these biases. Actual speed/distance differs by seed; use scenario_exposure in JSON. No code defect was established in this reassessment, so no speculative production correction is promoted.

## Structural startup trial and slow-route diagnosis

The resumed candidate fits quadratic GNSS position with velocity at the mean epoch and design-matrix velocity uncertainty. All numeric speed/turn/residual/leveling/deadline gates remain unchanged. It is scoped experimental patching only; extra fit freedom changes residual degrees of freedom and false-acceptance probability despite unchanged thresholds. White-noise design variance does not solve correlated multipath/shared fixes. On regular symmetric epochs linear and quadratic mean-epoch velocities are mathematically identical; changing residual flexibility cannot fix a speed rejection.

|Seed|Linear status/time|Quadratic status/time|Before30s linear/candidate|
|---|---|---|---|
|900|ok/10.0|ok/10.0|True/True|
|999801|ok/10.0|ok/10.0|True/True|
|999802|ok/10.0|ok/10.0|True/True|
|169003|ok/38.0|ok/38.0|False/False|
|169004|refused/None|refused/None|False/False|

Service remains3/5 before30s; one late, one refused. Complete per-segment before/after, covariance and attempts are in trial/startup.json. Refused runs have no error score, and late-run metrics start at38s; do not compare that as full-window service.

|Seed|Segment|Linear H/V RMS m|Quadratic H/V RMS m|
|---|---|---:|---:|
|900|available|0.787819/0.849219|0.787819/0.849219|
|900|outage_60_90|1.132127/0.704456|1.132127/0.704456|
|900|outage_120_180|10.390704/0.728163|10.390704/0.728163|
|999801|available|1.241506/0.658554|1.241506/0.658554|
|999801|outage_60_90|1.194922/0.500035|1.194922/0.500035|
|999801|outage_120_180|2.343448/0.097897|2.343448/0.097897|
|999802|available|1.431721/0.271325|1.431721/0.271325|
|999802|outage_60_90|4.094617/0.270973|4.094617/0.270973|
|999802|outage_120_180|4.010727/0.417591|4.010727/0.417591|
|169003|available|0.959151/0.666817|0.959151/0.666817|
|169003|outage_60_90|2.045948/0.171893|2.045948/0.171893|
|169003|outage_120_180|3.382844/0.729298|3.382844/0.729298|

Maximum signed-error difference over paired emitted traces: 7.39e-13m; maximum covariance difference 5.12e-13. No material navigation change or availability promotion.

The new motion diagnostic freezes native sensor-only acceptance before reading truth, then compares identically timed observed/noiseless antenna regressions through60s, including windows after acceptance. It does not infer full startup acceptance from speed alone, and raw antenna course is not lever-corrected body yaw. Heading diagnostics use nearest mean-fix IMU epoch. No diagnostic is injected into the filter.

|Seed|Max fit speed before30s observed/ideal m/s|First speed-pass observed/ideal s|Before30s speed gate disagreements|
|---|---:|---|---:|
|900|13.999799/14.002618|10.0/10.0|0|
|999801|10.516900/9.760187|10.0/10.0|0|
|999802|19.064934/18.914588|10.0/10.0|0|
|169003|0.660953/0.002025|38.0/38.0|0|
|169004|0.971665/0.001967|None/None|0|

The late route169003 has essentially no translational course information before30s (ideal fitted antenna speed max0.00203m/s), and169004 has no ideal speed pass throughout60s (maximum0.00325m/s). Those speeds include small lever rotation. Thus the retained service challenges here are genuine pre-motion heading unobservability, not noisy rejection of a moving vehicle; a flexible course fit cannot recover a heading from absent translation. This is a bounded five-route finding, not a universal startup diagnosis. Refusal is appropriate under the current heading protocol. To offer stationary-before-motion service, explicitly define heading-unknown operation or add a heading-capable sensor; do not silently reduce the3m/s gate or invent wheel/gyrocompass observability.

## Remaining work / honest stop

Bounded startup investigation complete; whole-scheme acceptance incomplete. No external blocker. Close the quadratic model unpromoted. Next: distinguish service requirements for stationary heading-unknown versus navigation-ready startup, test genuinely moving-from-start routes separately, and pursue pre-gap forward-bias observability with independent speed aiding only as an explicit additional-sensor scenario. Joint covariance/coverage, Earth-aware startup, HPL, matched-speed independent field tails and DETECTION remain open. No V0.8 claim. Independent review and full regression are delivery prerequisites recorded separately.

Reproduce with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-audit-venv/bin/python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 999801 999802 --out PATH; then scripts.audit_startup_acceleration and scripts.audit_startup_motion with --seeds 900 999801 999802 169003 169004 --out PATH.
