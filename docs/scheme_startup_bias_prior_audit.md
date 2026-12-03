# Whole-scheme audit: configured startup bias uncertainty

Candidate `startup_bias_prior_1796264108200682626`; baseline `b134ef43a68f561d7a6bbc1d6e9afaafdcbabdea`. MID_AUDIT. New proven startup uncertainty bug fixed; no accuracy promotion. DETECTION FAIL; confirmed_v08=false.

## State and ordering

Read owner direction first, pending handoff, current review.json and completed.md before coding. HEAD matched origin/main; only .dsh-prompts/ was untracked. Exposure/antenna already closed by bffc942, as recorded in the current project manifest; stale direction text did not represent unfinished work. Prior negative trials remain closed. Fresh native error-budget runs preceded production edits. Poorer-grade and default sensor-startup runs also completed before edits. protocol.json records the bounded hypothesis; red.txt records two failing tests before the fix.

## Measured error budget first

Unmodified configs/example_sim.yaml, seed900 plus fresh held-outs999971/999972; duration180s, IMU100Hz, scoring t>=30s. Half-open outages [60,90), [120,180); the valid fix at180s is separately visible. Native logs are decimated to10Hz (n=1501 scored), rather than pretending these are independent samples. Scores use the IMU origin and matching logged truth epochs. GNSS-only scores use the antenna p+R*lever and only valid fixes.

Before and after native H/V RMSE (metres) are identical; signed CSV histories are exactly equal. Default sensor-startup position/covariance histories are also exactly equal (verification.json). Tiny diagnostic numerical differences may exist in budget JSON due to BLAS threading; no claim of whole-JSON byte equality.

|Seed|Segment|H before=after|V before=after|H maximum|H SSE %|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.612060|0.542102|2.594549|1.045|
|900|outage_120_180|11.057185|0.597053|27.843559|98.350|
|900|available|0.866504|0.803878|1.714647|0.605|
|900|overall|7.049255|0.678215|27.843559|100.000|
|900|available_30_60|0.950001|1.076772|1.714647|0.363|
|900|available_90_120|0.772286|0.367099|1.183912|0.240|
|900|terminal_available|1.252892|0.344534|1.252892|0.002|
|999971|outage_60_90|0.843222|0.096731|1.587452|5.627|
|999971|outage_120_180|2.290503|0.153040|4.100936|83.033|
|999971|available|0.845795|0.303236|1.466219|11.341|
|999971|overall|1.589247|0.219203|4.100936|100.000|
|999971|available_30_60|0.986769|0.417712|1.395022|7.705|
|999971|available_90_120|0.675119|0.096265|1.466219|3.607|
|999971|terminal_available|1.042867|0.371690|1.042867|0.029|
|999972|outage_60_90|6.207313|0.334185|9.167100|66.301|
|999972|outage_120_180|2.866618|0.523234|4.066290|28.280|
|999972|available|1.253729|0.436275|2.259710|5.418|
|999972|overall|3.408106|0.456035|9.167100|100.000|
|999972|available_30_60|1.636877|0.504482|2.259710|4.610|
|999972|available_90_120|0.678113|0.354938|1.708452|0.791|
|999972|terminal_available|1.706830|0.496821|1.706830|0.017|

Seed900 confirms long-gap dominance;999972 refutes universal long-gap dominance and universal <=1m available accuracy. Historical7.173m overall and about28m maximum are supplied historical numbers, not newly reproduced historical metrics. Current seed900 overall comes from the table above; this correction cannot explain its difference from the historical baseline.

|Seed|GNSS-only H/V|Unaided INS30 H RMS/end|Unaided INS60 H RMS/end|Mean forward speed30/60 m/s|
|---|---|---|---|---|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|999971|1.352/1.982|20.315/39.259|111.944/241.416|4.928/4.371|
|999972|1.672/1.916|14.917/33.189|55.005/121.443|2.063/5.112|

Pure INS is truth-initialized at each gap entry with raw noisy IMU, no estimated-bias correction or constraints. It is a diagnostic of unaided drift, not a forecast of the aided filter. Full vertical diagnostics, heading split, coverage, exposure, and ten-second time bins are in before/budget.json and after/budget.json.

Seed900 ten-second H RMS bins (start30s through170s): 1.316, 0.768, 0.621, 0.405, 1.769, 2.122, 0.880, 0.790, 0.625, 0.866, 2.113, 3.910, 7.073, 13.033, 22.208 m. The terminal180s available sample is not a60s-gap endpoint error.

## Units, expectations and realistic targets

Code resolves units: sim.py:34–60 and207–215 convert gyro bias30deg/h to1.454441e-4rad/s; accel bias5mg to0.04905m/s²; ARW0.3deg/sqrt(h) to8.726646e-5rad/sqrt(s), VRW0.1m/s/sqrt(h) to0.001666667m/s/sqrt(s). White samples divide by sqrt(dt); bias random walks multiply by sqrt(dt). Gyro bias walk is deg/h/sqrt(h), whereas accel bias walk is mg/sqrt(s). Vibration sample standard deviations add to base white standard deviation before sampling; filters.py:54–83 matches that model at nominal12m/s, with optional causal speed scheduling.

Flat, unestimated one-axis constant-bias endpoint scales at30/60s: accel bT²/2=22.0725/88.29m; gyro tilt gbT³/6=6.42063/51.36504m. ARW gravity coupling ~0.943/5.338m and VRW ~0.158/0.447m before vibration. scripts/audit_drift_prior.py:8–44 includes bias walks and speed-dependent vibration; its20m/s horizontal endpoint prior is33.082/146.015m. These zero-entry-error, small-angle priors are not aided-navigation bounds.

GNSS sigma_h=1m per horizontal axis, sigma_v=2m, mp_sigma=.5m and mp_tau30s are confirmed in config and sim.py:218–254. Stationary expected GNSS-only H RMS=sqrt(2*(1+.25))=1.581m; V=sqrt(4+.25)=2.062m. Multipath initializes at zero, so short-record measurements differ.

Practical engineering objectives, not measured guarantees: available H roughly0.7–1.5m and V roughly0.3–1.2m after convergence;30s gap H roughly1–7m;60s gap H roughly3–15m for this aided synthetic vehicle scenario. The fresh ensemble spans below and above portions of those ranges. Submetre60s performance is not a justified acceptance requirement without a measured forward-speed sensor or much stronger pre-gap bias information. Population percentiles require more drives and field transfer. Vertical sub-metre outage behavior here depends strongly on the ground-vehicle constraint and should not be generalized to aircraft or rough terrain.

## End-to-end correctness reassessment

* Truth and integration: sim.py:109–198 generates body-to-ENU rotation matrices and FLU body velocity, synthesizing IMU by inversion of the same discrete mechanization. filters.py:38–51 uses start-tagged force and R, constant-step acceleration position integration, and right body rotation. geometry.py:11–60 uses SO(3) exponential/logarithm and ZYX Euler construction; there is no quaternion convention to reconcile on this path. Fixed gravity is [0,0,-9.81]; explicit Earth rotation/gravity are shared via Config.earth_model and CLI input generation. This is a local ENU model with optional Coriolis, not full geodetic transport. Prior Earth closure fixes are retained; no new simulator/frame bug demonstrated.

* GNSS: sim.py:230–254 rounds fix cadence to IMU epochs and uses actual elapsed time for Gauss-Markov multipath. Antenna position is p+R*lever. filters.py:242–249 uses the same sign/frame and additive colored state. pipeline.py:235 onward validates aligned inputs;437–441 propagates interval k to epoch k+1 before updates. No new timing/lever bug demonstrated. A correct sign does not validate real antenna mounting.

* InEKF: filters.py:354–425 implements right-invariant SE_2(3) error with additive body-frame bias states. Gravity cross-product, gyro-bias coupling via R,v,p, position and body-velocity Jacobians match that convention on inspection. make_filter:428–447 converts physical nav-error covariance into invariant coordinates. propagate:185–211 uses first-order Phi=I+Fdt and GQcG^Tdt for core states, exact decoupled Gauss-Markov propagation for GNSS states. update:214–239 uses Joseph covariance and injection reset. First-order discretization is an approximation, not newly proven to dominate the error; existing negative discretization trials remain closed. No new Jacobian claim without a failing finite-difference test.

* Observability and constraints: pipeline.py:384 selects lateral/vertical NHC channels; filters.py:273–277 and417–420 predict R^T v. Forward speed remains unmeasured during an outage. Maneuvers before the gap give indirect bias information but do not remove the weak along-track mode. GNSS and NHC can jointly estimate biases only under sufficient excitation. Optional wheel/heading sensors require their own calibrated scenarios. zupt.py:121 onward and pipeline.py:444–480 use causal IMU dwell plus independent GNSS/wheel confirmation, avoiding IMU-quiet-as-rest logic. Base example has NHC, no newly added speed/stop observation.

* Initialization: pipeline.py:159–185 and307–318 distinguish truth-perturbed warm start (native benchmark) from sensor-only startup. Native results therefore do not establish deployable availability. startup.py uses causal prefixes, leveling qualification, transported GNSS course, explicit refusal and a separate covariance. The new proven issue below concerns only configured turn-on priors. Joint attitude/velocity/bias correlations, elapsed bias walk, static-z bias uncertainty and slip/refusal calibration remain incompletely validated.

* Outages and smoothing: pipeline.py:620–625 only accepts valid GNSS fixes; half-open boundaries include reacquisition at90/180s. No forward-backward RTS smoother is implemented in this online path. No smoothed metric is reported as online accuracy. An optional smoother needs retained forward transitions and an independently checked manifold error convention.

## Proven bug and fix

At parent b134ef4, startup.py:176 always assigned40deg/h uncertainty to unobserved gyro biases and startup.py:329 always assigned8mg to all unobserved accel biases. Supplied ImuSpec turn-on sigmas can exceed both. This contradicts the actual simulator distributions (sim.py:208–209), underweighting prior variances by100x for400deg/h and39.0625x for50mg. The accelerometer turn-on sigma already affected tilt and velocity uncertainty, but not the accel-bias state itself.

Correction at startup.py:176–179,331–332: use max(legacy floor, configured turn-on sigma), converting deg/h andmg consistently. An observed static gyro-z mean still supersedes that axis. These conservative floors are retained to avoid an unsupported default uncertainty reduction. It is a lower-bound correction, not a calibrated posterior. Random-walk accumulation and the static mean error model require a separate complete covariance derivation.

Regression tests at tests/test_startup_bias_prior.py:11–45 reproduce the defect with static-z observed and Earth-configured/unobserved-z branches, check that state estimates do not change just from the covariance construction, and retain default floors. Before:2 failures/1 pass. After: see focused.txt and independent review.

## Same-seed sensor-only comparison

Default sensor-startup service is3/3 before and after, all initialized at10s, before scoring. Its saved t/error/P_pos arrays are exactly equal on900/999971/999972. This small easy-start ensemble cannot supersede the broader frozen startup refusal evidence. Native default and sensor default are separate initialization modes.

Poorer-grade scenario explicitly changes gyro_bias_sigma to400deg/h and accel_bias_sigma to50mg; all other config values remain the same. Sensor records are identical between before and after per seed. Service3/3 in each arm, all at10s. Gyro x/y sigma changes .0001939255 to .0019392547rad/s; accel sigma .07848 to .4905m/s²; observed static gyro-z remains .0000436332rad/s. scripts/audit_startup_bias_prior.py reproduces the screen; truth is used only for post-navigation error/coverage diagnostics.

|Seed|Segment|H before|H after|V before|V after|H coverage95 before/after|
|---|---|---:|---:|---:|---:|---|
|900|available|0.748333|0.844238|1.178397|0.911936|1.0000/0.9850|
|900|outage_60_90|2.020436|1.772532|1.095804|0.756583|1.0000/1.0000|
|900|outage_120_180|9.543813|10.592572|0.656866|0.753734|1.0000/1.0000|
|900|overall|6.119607|6.764944|0.984111|0.821270|1.0000/0.9940|
|999971|available|1.800416|1.095545|6.147764|0.424947|0.8070/0.9750|
|999971|outage_60_90|7.300971|0.901098|1.849163|0.123816|0.0000/1.0000|
|999971|outage_120_180|2.521854|1.900943|0.084404|0.139512|1.0000/1.0000|
|999971|overall|3.807077|1.444758|3.977359|0.288355|0.7229/0.9900|
|999972|available|1.309666|1.284687|1.102921|0.541947|0.7005/0.6007|
|999972|outage_60_90|2.470846|4.973845|0.820335|0.292841|0.8633/0.4867|
|999972|outage_120_180|4.133456|3.147017|0.525498|0.505606|1.0000/1.0000|
|999972|overall|2.955776|3.092605|0.855539|0.486751|0.8528/0.7375|

Accuracy and H coverage are mixed; seed999972 short-gap error and coverage worsen materially. No accuracy or nominal95% calibration claim is justified. Correct prior scaling does not fix all startup covariance correlations or filter linearization errors. Per-segment ANEES and vertical coverage are preserved in the summaries, not replaced by a favorable aggregate.

## Fairness and residual plan

A60s GNSS outage at20m/s implies1200m travel: reasonable as a stress test for this IMU grade, unreasonable as an unconditional sub-metre online acceptance demand. The actual trajectory is not a constant20m/s run (see measured gap mean speeds above); vmax is a ceiling. Final60s occupies40% of the150s scored interval, and its late squared drift heavily weights RMSE. Preserve that test while adding matched-speed field tails rather than interpreting one overall RMSE as the entire scheme.

1. Forward drift: explicit independent velocity/wheel scenarios and pre-gap excitation evidence remain needed. Do not promote another bias-Q/NHC tweak from a favorable seed.
2. Startup: derive elapsed-walk and full joint covariance; test refusal/service on independent curved, graded and accelerating starts, including Earth-rate sensitivity.
3. Uncertainty: freeze separate calibration/validation ensembles with run-level coverage, joint NEES/NIS and HPL; current point coverage is descriptive only.
4. Field/integrity: matched-speed real-field tails and DETECTION reliability remain open; retain all existing gates. Optional RTS must be labelled post-processing.

Independent review and full regression results are recorded in delivery.json, reviews/ and tests/reports/ when complete. This bounded correction is reviewable; whole-scheme acceptance remains open.

Full regression:791 passed in129.04s (0:02:09). Focused author regression:30 passed in34.18s. Independent reviewer regression:32 passed in7.26s. git diff --check passed.
