# Scheme audit: GNSS noise model validation

Candidate `scheme_gnss_model_validation`; parent `216cc8a`; new_work=true. Structured MID_AUDIT delivery, not completion of the whole scheme audit. Initial tracked tree clean; only excluded `.dsh-prompts/` untracked. Current manifest and pending handoff read first. Existing reviewed/pushed deliveries and negative trials are closed. DETECTION remains FAIL; confirmed_v08=false.

## Measured error budget FIRST

Unmodified configs/example_sim.yaml, duration180s, scoring t_start30s, seed900 and fresh held-out120001/120002. H/V RMSE metres below; each value is identical before and after. Verification is in verification.json; signed same-epoch IMU-origin errors and 10s bins in before/ and after/. Outages are half-open [60,90),[120,180); terminal180s reacquisition is separate.

|Seed|Segment|Before H/V = After H/V|
|---|---|---|
|900|outage_60_90|1.488475/0.676636|
|900|outage_120_180|11.016203/0.640390|
|900|available|0.886598/0.902407|
|900|overall|7.019110/0.762560|
|900|available_30_60|0.989350/1.185786|
|900|available_90_120|0.767795/0.474157|
|900|terminal_available|1.386857/0.378029|
|120001|outage_60_90|1.434779/1.107828|
|120001|outage_120_180|2.976607/0.159564|
|120001|available|0.883587/0.697938|
|120001|overall|2.065372/0.671202|
|120001|available_30_60|0.909775/0.873198|
|120001|available_90_120|0.855772/0.461405|
|120001|terminal_available|1.097546/0.383126|
|120002|outage_60_90|4.732571/0.476470|
|120002|outage_120_180|3.369418/1.313769|
|120002|available|1.058887/0.467394|
|120002|overall|3.076292/0.907072|
|120002|available_30_60|1.027823/0.324658|
|120002|available_90_120|1.082305/0.571798|
|120002|terminal_available|2.350554/1.259370|

|Seed|60s gap H SSE share|GNSS-only H/V|Pure INS30s H RMS/end|Pure INS60s H RMS/end|Mean speed30/60s|
|---|---|---|---|---|---|
|900|98.462%|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|120001|83.027%|1.497/2.173|11.544/21.710|74.987/174.153|17.448/12.035|
|120002|47.954%|1.751/2.159|10.959/24.058|22.805/45.189|15.071/11.738|

Ten-second H RMS bins, starts30,40,...170s:

- Seed900: 1.342, 0.793, 0.712, 0.268, 1.581, 2.019, 0.895, 0.775, 0.606, 0.861, 2.153, 3.957, 7.093, 12.995, 22.089 m.
- Seed120001: 0.774, 0.658, 1.205, 1.082, 1.444, 1.709, 0.995, 0.562, 0.944, 1.845, 2.816, 2.893, 2.749, 3.186, 3.968 m.
- Seed120002: 0.698, 1.150, 1.166, 0.844, 3.251, 7.477, 1.267, 0.626, 1.232, 2.545, 1.905, 1.393, 1.568, 2.760, 6.782 m.

Seed900 confirms long-gap dominance. Fresh120002 has larger30s gap RMS than60s, refuting universality. Available H is of order1m, not assured <=1m. Historical7.173m overall and28m gap maximum are supplied historical evidence, not remeasured baseline values. Current seed900 overall7.019110m and gap maximum27.684m include prior closed fixes.

GNSS configuration sigma_h1m per axis, sigma_v2m, mp_sigma0.5m, mp_tau30s gives stationary marginal radial H RMS1.581m and V2.062m. Multipath starts at zero and is colored; finite-run residuals differ. Pure INS rows are diagnostic truth-initialized propagation with zero bias compensation and no aiding, not online-filter performance.

## Bias units and physical budget

Code resolves units: ccgins/sim.py:48–51 converts0.3deg/sqrt(h) to8.72665e-5rad/sqrt(s), VRW0.1m/s/sqrt(h) to0.00166667m/s/sqrt(s). sim.py:196–199 converts gyro bias30deg/h to1.45444e-4rad/s and accel bias5mg to0.04905m/s². White densities divide by sqrt(dt); bias random walk increments multiply sqrt(dt). Speed-dependent vibration is also generated (201–202), with sample standard deviations added to base noise. These extra terms prevent interpreting the four headline specs as the complete model.

One-axis small-angle pure INS endpoint scales at30/60s: constant accelerometer bias0.5*b*T²=22.07/88.29m; gyro-bias gravity coupling g*b*T³/6=6.42/51.37m; ARW gravity coupling g*q*T^2.5/sqrt(20)=0.94/5.34m; VRW q*T^1.5/sqrt(3)=0.16/0.45m. These are explanatory scales excluding vibration, maneuvers and bias estimation, not aided-filter bounds or independently additive realized errors.

## Demonstrated bug, fix and limits

Parent216cc8a ccgins/sim.py:206–222 accepted zero/negative/nonfinite mp_tau and negative/nonfinite sigma_h/sigma_v/mp_sigma. Zero tau raised an incidental ZeroDivisionError; negative tau made a>1 and sqrt(1-a²) nonfinite, silently producing NaN multipath after the first epoch; nonfinite sigma produced nonfinite observations; negative sigma was silently accepted despite being an invalid noise standard deviation. Nine regression cases fail on parent (parent_tests.txt). Infinity tau represented a degenerate frozen zero multipath rather than the documented finite correlation model.

Fix ccgins/sim.py:207–210 rejects these inputs with a descriptive ValueError before generating observations. Zero noise sigmas remain supported, with exact antenna closure tested in tests/test_sim.py. This is input/model correctness, not a demonstrated cause of default drift. Valid default budgets and signed traces are exactly identical on all three seeds. No accuracy gain claimed. Lever-arm validation, malformed outage inputs and broader config schema validation remain outside this bounded fix.

## End-to-end correctness re-examination

Truth/IMU sim.py:157–183 and filters.py:33–45 use body-to-nav rotation matrices, ENU nav and FLU body. No quaternion convention enters the synthetic path. Old-attitude acceleration, second-order position, then attitude update are matched by inverse synthesis. Previous Earth-model correction is retained: synthesis includes configured Earth rotation and Coriolis; default both omit Earth rotation and use gravity9.81. Explicit Earth is fixed-local, without geodetic transport/gravity gradients. Prior noiseless closure evidence remains in docs/scheme_earth_model_audit.md; no new geodetic correctness claim.

GNSS sim.py:215–238 rounds cadence to IMU indices and evolves multipath using actual elapsed grid time, even through gaps. Antenna model p+R*lever matches filters.py:122–124 with positive body-frame lever. scripts/audit_scheme.py:125–133 removes that same true antenna offset for GNSS-only scoring. Pipeline uses same-index observations after propagation (pipeline.py:238,265–270) and checks gnss.valid at428. Outage propagation and NHC continue without truth resets. The terminal fix is excluded from gap statistics and cannot establish gap performance.

InEKF filters.py:233–254 uses right-invariant navigation errors and additive body bias states, with bias coupling, gravity and configured Earth terms. Injection257–265, GNSS and velocity Jacobians282–291 and initial covariance conversion303–319 use that convention. Process noise93–102 uses first-order Phi=I+Fdt, Qd=GQcGᵀdt at100Hz; Joseph covariance and reset105–118 retained. NoiseParams56–66 maps base-plus-vibration sample deviations to nominal-speed densities. Existing finite-difference/discretization reviews remain closed; this review finds no new default equation bug. Nominal-speed Q is an approximation; maneuver-dependent bias observability and joint calibration remain unresolved, so no extra bias-state or Q change is promoted.

NHC pipeline.py:324 onward observes lateral/vertical velocity with no forward-speed measurement. Synthetic slip/vertical motion sim.py:160–162 is small but nonzero, making NHC approximate. Optional ZUPT uses confirmed stops (pipeline.py:272–294), disabled in the example. Optional odometry exists but is absent here. Another sigma tweak is not justified by this budget.

Initial alignment pipeline.py:131–144 perturbs true attitude/velocity/position, uses broad covariance and zero bias means. This is optimistic warm-start evaluation, not causal acquisition. Existing causal alignment probes identify heading ambiguity without enough motion. Tilt/accelerometer bias and heading/bias observability need informative maneuvers; lower initial covariance is not a substitute.

No RTS smoother is implemented or measured. A future manifold-consistent smoother must preserve transitions/cross-covariance and report offline future-data performance separately. A terminal gap has only the180s recovery observation to constrain it.

## Fair targets, residual plan and honest stop

A60s outage at20m/s spans1.2km: reasonable stress testing for these MEMS specs, unsupported as a sub-metre online requirement. Actual gap speeds are measured above and are below vmax. Descriptive planning scales: available H roughly0.7–1.5m, V0.2–1.5m; NHC-aided30/60s gaps metres to tens of metres, including prior independently measured >15m RMS short-gap cases. These are not acceptance percentiles or guaranteed limits. Independent tail validation across frozen trajectories, sensor and alignment draws is needed before setting targets.

Remaining work: causal initialization with explicit heading refusal/acquisition latency; joint calibration of colored GNSS, nominal-speed IMU Q, NHC slip and bias/entry covariance on frozen splits; independent outage-tail validation and physical replay. No external blocker. This bounded fix does not complete those structural tasks, and no whole-audit completion or V0.8 claim is made. DETECTION remains FAIL; confirmed_v08=false.

Reproduce: OPENBLAS_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --out <dir> --seeds 900 120001 120002. Full regression in pytest.txt; independent review under /workspace/ccgins-v08/reviews/gnss_model_validation_review.*. Delivery JSON records final validation and commit.
