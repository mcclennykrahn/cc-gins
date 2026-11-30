# Whole-scheme audit: segmented GNSS reference and vertical INS budget

Candidate: scheme_budget_1796024587882101354. Parent c381461263c26f3703afc86e4810556249f9e172. MID_AUDIT. DETECTION FAIL; confirmed_v08=false. No estimator change or accuracy promotion.

## Error budget first

Fresh pre-edit measurement uses configs/example_sim.yaml unchanged: seed900, held-out166001/166002; duration180s; t_start30s; init_seed0. Online posterior at the IMU origin and matching truth epochs, logged at10Hz from100Hz propagation. Outages are half-open [60,90) and [120,180); the180s GNSS reacquisition is a separate terminal row. All following online values are identical before/after; signed trajectory bytes and all legacy budget fields match (paired_verification.json). Historical supplied overall7.173m and ~28m long-gap maximum are not relabeled as current measurements.

|Seed|Segment|H RMSE before=after m|V RMSE before=after m|H SSE %|Peak H m|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|0.8988|2.518832|
|900|outage_120_180|11.016203|0.640390|98.4624|27.684186|
|900|available|0.886598|0.902407|0.6388|1.749826|
|900|overall|7.019110|0.762560|100.0000|27.684186|
|900|available_30_60|0.989350|1.185786|0.3971|1.749826|
|900|available_90_120|0.767795|0.474157|0.2391|1.185119|
|900|terminal_available|1.386857|0.378029|0.0026|1.386857|
|166001|outage_60_90|1.209512|1.796149|1.9105|3.859848|
|166001|outage_120_180|6.069446|0.514589|96.2197|14.646171|
|166001|available|0.845364|0.506176|1.8697|1.854914|
|166001|overall|3.912031|0.923709|100.0000|14.646171|
|166001|available_30_60|0.968357|0.422294|1.2246|1.854914|
|166001|available_90_120|0.696821|0.577447|0.6341|1.355332|
|166001|terminal_available|1.586403|0.672010|0.0110|1.586403|
|166002|outage_60_90|2.621055|0.330740|4.1552|3.085189|
|166002|outage_120_180|8.855803|0.467644|94.8697|19.230546|
|166002|available|0.897083|0.251922|0.9751|1.627600|
|166002|overall|5.748434|0.367005|100.0000|19.230546|
|166002|available_30_60|0.771299|0.241443|0.3598|1.619086|
|166002|available_90_120|1.006627|0.262304|0.6129|1.627600|
|166002|terminal_available|1.095153|0.114125|0.0024|1.095153|

Seed900 long gap accounts for98.4624% of horizontal SSE; available H=.886598m supports order-one-metre performance for this run. Long-gap dominance also holds on these two heldouts, but earlier closed ensembles contain counterexamples. Three seeds with shared initialization do not establish a population guarantee. Every10s bin plus terminal epoch, position consistency and signed error histories are in before/ and after/.

## GNSS-only reference and unaided drift

GNSS H sigma1m is per horizontal axis, V sigma2m; correlated MP sigma.5m, tau30s. Stationary radial H RMS expectation sqrt(2*(1+.25))=1.581139m and V sqrt(4+.25)=2.061553m. MP starts at zero, so finite-track realizations differ. GNSS-only scores use valid1Hz antenna observations minus p_true+R_true*lever; online scores use10Hz posterior IMU positions. These are reference accuracy scales, not matched-sampling paired estimators. No GNSS-only outage interpolation is reported.

|Seed|GNSS segment|n fixes|H RMSE m|V RMSE m|
|---|---|---:|---:|---:|
|900|available_30_60|30|1.384636|2.207777|
|900|available_90_120|30|1.484285|2.071678|
|900|terminal_available|1|0.817204|0.589139|
|166001|available_30_60|30|1.750321|1.836117|
|166001|available_90_120|30|1.463111|1.865134|
|166001|terminal_available|1|1.856064|0.593127|
|166002|available_30_60|30|1.323290|2.019365|
|166002|available_90_120|30|1.745287|1.909602|
|166002|terminal_available|1|1.168655|3.427280|

|Seed|Gap s|Mean speed m/s|Pure INS H RMSE m|Pure INS V RMSE m|H endpoint m|V endpoint m|
|---|---:|---:|---:|---:|---:|---:|
|900|30|10.131|9.458108|17.060808|21.390072|37.582548|
|900|60|8.954|42.694049|71.524116|101.888813|160.127972|
|166001|30|19.423|25.142444|3.892036|54.854257|7.739510|
|166001|60|10.770|84.604608|17.734837|163.401975|40.270272|
|166002|30|10.072|13.327790|15.104323|22.129398|33.085734|
|166002|60|15.846|98.172984|58.114933|219.356052|128.700769|

Pure INS resets exactly to truth at each entry, uses raw noisy biased IMU without bias correction or constraints, and integrates complete30/60s intervals including the pre-reacquisition endpoint. This isolates unaided drift potential; it is not online-filter performance. One-axis straight-motion unestimated turn-on acceleration-bias endpoint scales are22.0725/88.29m at30/60s; gyro-bias gravity coupling6.4206/51.3650m. Base VRW .1581/.4472m and ARW .9436/5.3380m exclude vibration, bias walks and initial error. Analytic constant20m/s and actual-mean-speed scales are recorded separately in flat_unaided_endpoint_priors. Their variances are not an additive attribution of aided-filter errors.

## Reporting gap addressed; no new production defect established

Parent scripts/audit_scheme.py:201-209 emits only an aggregate gnss_only row, preventing interval-level reference comparison. Current lines67-78 and216-220 preserve physical scenario boundaries and report each available interval plus terminal separately; absent scored fixes yield null. Invalid payloads are excluded before metrics. This is a missing diagnostic, not a demonstrated GNSS/filter defect. Parent lines175-180 lacks pure-INS vertical RMSE; current191-194 adds it without changing propagation. Tests exercise a rotated lever arm, poisoned unavailable payloads, missing terminal fix, scoring-start inclusion and an independently integrable vertical acceleration.

## End-to-end correctness reassessment

- Units, truth, frames, order: ccgins/sim.py:3-5,21-30 uses ENU/FLU and body-to-nav rotation matrices; no quaternion-order convention enters this path. sim.py:34-60,198-215 converts30deg/h to30*pi/180/3600rad/s and5mg to.04905m/s²; ARW=.3*pi/180/60rad/sqrt(s), VRW=.1/60m/s/sqrt(s). Bias walks and speed vibration remain active defaults. sim.py:176-197 inverts the same old-attitude acceleration, second-order position, velocity, then rotation step as filters.py:33-45. Error-free closure is synthetic consistency, not external sensor validation.
- Gravity/Earth: sim.py:17 fixed9.81 and filters.py:35-44 omit Earth rotation by default consistently. Optional tangent-frame Earth/Coriolis is handled by sim.py:177-192 and filters.py:38-44; curvature/transport remain scenario limitations.
- GNSS: sim.py:218-254 validates lever, rate/noise/outages and uses +Rlever for antenna; MP evolves using actual rounded grid spacing. filters.py:122-124 uses the same sign/frame. pipeline.py:191-236 validates timestamp/index and used payloads; pipeline.py:523 onward processes matching fixes. Nominal white measurement covariance omits MP temporal correlation; earlier unpromoted MP trials remain closed evidence, not proof of calibrated innovations.
- InEKF: filters.py:233-255 has invariant gravity/bias coupling and noise mapping,257-279 injection and covariance reset,282-297 GNSS/body-velocity/position Jacobians. NHC attitude cancellation follows invariant coordinates. filters.py:93-102 uses first-order Phi/Q discretization;109-118 Joseph update and covariance reset. Prior closed discretization trials do not justify replacing it here. No new sign/unit bug established.
- Constraints and observability: pipeline.py:41-43,91,417 onward applies lateral/vertical NHC at10Hz with.1m/s sigma; sim.py:170-174 includes small slip, so exact-zero constraints approximate vehicle motion. NHC does not directly observe forward velocity. Bias/yaw observability depends on maneuvers and GNSS entry information. ZUPT defaults off (pipeline.py:85); no odometer exists in this config. No extra speed information was invented.
- Initialization: pipeline.py:132-158 truth-relative warm start and assumed P0 are optimistic simulation choices; filters.py:303-319 transforms covariance into invariant coordinates. Common init_seed0 is preserved in before/after; heldout scenario seeds are not independent operational alignment validation. Sensor startup/prior diagnostics remain unpromoted.
- Outages/time/scoring/smoothing: pipeline.py:353-365 propagates k to k+1;523 onward consumes available fixes;634-649 logs the posterior at that same epoch. timing.py defines boundary comparisons; audit_scheme.py:16-55,81-94 scores half-open segments/bins with terminal separately. Invalid GNSS does not stop IMU/NHC propagation. No RTS smoothing is present or claimed; a manifold RTS would need transition/cross-covariance records and separate offline scores. A last-third60s gap leaves only a terminal future fix.

## Fairness, achievable targets and residual plan

A60s outage at20m/s spans1.2km: reasonable as a stress case for this IMU, unreasonable as an unconditional sub-metre online requirement. Actual mean speeds are measured above; vmax20 does not imply every gap runs at20. For this warm-start ground-vehicle simulation, provisional scales are available H around1m (roughly.7-1.7m from prior and current evidence); GNSS-only H~1.6m/V~2.1m;30s online H RMSE order1-5m;60s order5-15m with tens-of-metres peaks. These are investigation targets, not acceptance guarantees or new gates. NHC-assisted V is much smaller than pure-INS V; it does not generalize to free vertical motion. Do not infer calibrated confidence bounds from correlated epochs.

No evidence here supports a new tiny NHC tweak or estimator promotion. Whole audit stays incomplete: (1) freeze deployable sensor-only startup and explicit unavailable-start behavior; (2) calibrate joint attitude/bias/velocity/position covariance on independent calibration data and validate on held-out operational starts; (3) matched entry-speed/maneuver ensembles plus real-recording outage-tail validation; (4) consider RTS only as separate post-processing; (5) resolve DETECTION without lowering its gate. No concrete tooling blocker; these are missing evidence/work, not fabricated completion.

## Validation

Independent code review PASS;54 focused tests passed. Full regression535 passed in135.55s. Independent evidence/report review PASS verified all36 table rows, legacy metrics, signed traces/hashes and source references; verdict is stored under reviews/scheme_budget_1796024587882101354.md. Exact production before/after equality for all3 seeds is in paired_verification.json. No V0.8 claim. Commit is recorded in delivery.json and project manifest after review.

Reproduce with `/tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --out <output> --seeds 900 166001 166002` and `/tmp/ccgins-accuracy-venv/bin/python -m pytest -q`. Pre-edit output was captured before changing the script. System python3 lacks PyYAML; the existing project test environment was used for all successful runs.
