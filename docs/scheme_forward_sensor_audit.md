# Whole-scheme audit: forward-speed sensor deployment

Candidate `forward_sensor_1796189507898996065`, parent `748a867`. **MID_AUDIT**: bounded implementation complete; independent review PASS; final frozen-tree regression recorded in delivery.json; whole-scheme acceptance incomplete. DETECTION remains FAIL; confirmed_v08=false.

Read owner direction first, then pending handoff and current review.json. Clean tracked tree and HEAD=origin/main at start; only .dsh-prompts untracked. In-flight exposure/antenna work was already closed by bffc942/c9057f5 and subsequent deliveries. Closed negative trials were not reopened. No prior Stage3 evidence was removed.

## Error budget first

Fresh runs before code edits: configs/example_sim.yaml, seed900 and frozen new held-outs998101/998102, duration180s,dt0.01,t_start30. Warm truth-perturbed initialization, init_seed0. Same-epoch posterior IMU-origin errors at 0.1s log cadence. Outages half-open [60,90),[120,180); terminal180s GNSS reacquisition is available, separately reported. The historical supplied7.173m/28m remains historical; current measured seed900 overall7.049255m and peak27.843559m.

All following base values are **before=after**, verified against signed traces and every budget field in verification.json. No base navigation promotion.

|Seed|Segment|H RMSE m|V RMSE m|H max m|H SSE %|
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.612060|0.542102|2.594549|1.045|
|900|outage_120_180|11.057185|0.597053|27.843559|98.350|
|900|available|0.866504|0.803878|1.714647|0.605|
|900|overall|7.049255|0.678215|27.843559|100.000|
|900|available_30_60|0.950001|1.076772|1.714647|0.363|
|900|available_90_120|0.772286|0.367099|1.183912|0.240|
|900|terminal_available|1.252892|0.344534|1.252892|0.002|
|998101|outage_60_90|3.449475|1.147482|5.622776|40.005|
|998101|outage_120_180|2.784953|0.168717|9.455490|52.152|
|998101|available|1.079116|0.327456|2.639806|7.843|
|998101|overall|2.438190|0.563453|9.455490|100.000|
|998101|available_30_60|1.228721|0.081630|2.185792|5.076|
|998101|available_90_120|0.897525|0.456170|2.639806|2.708|
|998101|terminal_available|2.295043|0.130798|2.295043|0.059|
|998102|outage_60_90|2.764227|3.505845|5.775237|23.712|
|998102|outage_120_180|3.285537|0.929837|9.143689|66.999|
|998102|available|1.222282|0.911481|2.865435|9.288|
|998102|overall|2.537791|1.770540|9.143689|100.000|
|998102|available_30_60|1.126687|0.866988|2.076505|3.939|
|998102|available_90_120|1.312266|0.954275|2.865435|5.344|
|998102|terminal_available|0.662549|0.785262|0.662549|0.005|

Seed900 confirms long-gap dominance (98.35% H SSE). Available segments are metre scale, but <=1m is not a universal gate: both new held-outs exceed1m. The30s gap contributes40.0% in998101, so long-gap dominance is scenario specific.

|Seed|GNSS-only H/V RMSE m|Pure INS30s H RMS/end m|Pure INS60s H RMS/end m|Mean speed30/60s gap m/s|
|---:|---|---|---|---|
|900|1.427352/2.124529|9.458108/21.390072|42.694049/101.888813|10.131/8.954|
|998101|1.875963/2.004541|10.465392/22.547640|34.028797/79.992088|9.618/12.216|
|998102|1.698731/1.988484|8.128734/17.110982|29.865433/58.524640|9.380/10.910|

GNSS-only scores valid antenna observations against truth antenna (+Rlever), with no interpolation through missing fixes. Pure INS is freshly truth-initialized at each gap with zero estimated biases; it is an uncalibrated control, not the aided filter residual or an operational prediction.

|Seed900 bin start s|H RMSE m|V RMSE m|
|---:|---:|---:|
|30|1.316197|1.373728|
|40|0.767821|1.132058|
|50|0.620955|0.556442|
|60|0.405447|0.532897|
|70|1.769030|0.552451|
|80|2.121875|0.540781|
|90|0.880121|0.362268|
|100|0.789884|0.416372|
|110|0.625097|0.315722|
|120|0.865706|0.389021|
|130|2.112952|0.435310|
|140|3.910160|0.559181|
|150|7.072573|0.711518|
|160|13.032748|0.744508|
|170|22.207902|0.651742|
|180|1.252892|0.344534|

All seeds’10s bins, coverage diagnostics and heading projections are in before/budget.json. Unaided endpoint priors there retain separate component scales and variance contributions; do not add norms or claim they decompose online error.

## Units, expectations and achievable segment targets

Code resolves bias units, rather than guessing: sim.py:33–60 and199–215 convert30deg/h to1.45444e-4rad/s and5mg to0.04905m/s²;0.3deg/sqrt(h) becomes8.72665e-5rad/sqrt(s), and0.1m/s/sqrt(h) becomes0.00166667m/s/sqrt(s). White sample noise divides density by sqrt(dt), bias random walks multiply sqrt(dt). Road vibration is an additional speed-dependent sample sigma, added to base sigma, not in quadrature. Bias-RW defaults3deg/h/sqrt(h) and0.05mg/sqrt(s) matter beyond the four advertised specs.

One-axis unestimated turn-on accel bias endpoint scale bT²/2 is22.073/88.290m for30/60s; gyro-bias gravity coupling gbT³/6 is6.421/51.365m. Base white ARW contribution gqT^2.5/sqrt20 is0.944/5.338m; VRW qT^1.5/sqrt3 is0.158/0.447m. These flat small-error scales exclude maneuver, vibration, yaw/speed coupling, initial errors and posterior bias estimation. Full vibration/RW priors at measured speed and20m/s are saved per run.

GNSS sigma_h1m is per-axis; sigma_v2m and multipath stationary sigma0.5m yield asymptotic GNSS-only radial H RMS sqrt(2*(1²+0.5²))=1.581m and V RMS sqrt(2²+0.5²)=2.062m. Multipath starts at zero, so finite-drive expectation is lower and realization dependent.

Planning ranges, not acceptance guarantees: GNSS-aided H0.7–1.5m with recovery excursions; NHC-aided30s gaps H1–5m and60s gaps H5–15m for nominal drives, with larger tails. Vertical0.2–2m is often achievable but99810230s V3.506m disproves a universal2m claim. The calibrated wheel scenario makes roughly0.5–3m60s horizontal RMS plausible on favorable drives; three seeds do not establish a tail bound. At20m/s a60s gap spans1.2km: a reasonable stress test for this MEMS grade, not a reasonable requirement for uninterrupted sub-metre online navigation with IMU+GNSS alone. vmax20 is a cap, not the realized gap speed; scenario_exposure includes actual truth-chord path and moving duration.

## Correctness re-examination and evidenced fix

- Simulator frames/integration: sim.py:1–17,174–196 and filters.py:33–46 use local ENU/FLU, body-to-nav rotation matrices. No quaternion representation is used in this path. Specific force uses old R, then second-order position/first-order velocity and right attitude increment. Optional Earth left increment/Coriolis inversion agrees; default g=[0,0,-9.81], no Earth rotation or geodetic transport. Shared inverse mechanics makes the simulation optimistic; it is not independent real-world validation.
- GNSS: sim.py:218–254 uses +Rlever for antenna position; filters.py:243–249 predicts the same sign/frame and colored-error state. Actual rounded epoch period drives GM evolution, including outages; mp starts0. GNSS timing/index validation pipeline.py:218–230, input IMU convention195–215. No new GNSS lever/timing bug demonstrated. Scoring uses IMU origin, not antenna; no lever-offset error added to the reference budget.
- InEKF: filters.py:185–210 uses first-order Phi=I+Fdt and Qd=GQcG.Tdt; exact GM auxiliary decay. This is a discretization approximation, not newly proved dominant error. Invariant F/G at358–387 couple gravity and additive body biases; injection389–397 and covariance reset399–405 retain finite SE23 correction. Joseph covariance/reset and additive auxiliary injection214–239. No new sign/reset bug demonstrated. Bias convergence is maneuver dependent, and NHC supplies no independent forward-speed measurement; the existing observability/entry studies remain evidence, not unfinished trials.
- Constraints: pipeline.py:443–476 only allows verified/explicit independent stops and mounted odometry. NHC504 onward constrains lateral/vertical channels, with synthetic nonzero slip in sim.py:169–173. Constraints are model assumptions, not extra truth sensors. Default required config has no ZUPT or wheel.
- Alignment/covariance: pipeline.py:159–185 uses a truth-perturbed benchmark warm start and conservative prior, transformed to native errors by filters.py:428–444. Sensor-only startup is separate (startup.py:110–140 freezes first causal accepted decision with refusals); this round does not improve its service availability. Warm-start results must not be presented as deployable startup performance.
- Outage handling/logging: pipeline.py:617 skips invalid fixes while IMU/NHC continue;745 onward returns same-epoch posterior log. Half-open intervals exclude the terminal fix from final outage. No online or offline RTS smoothing is used; no smoothing metric is claimed. Future RTS must retain transition/cross-covariance and report future information separately.
- **Confirmed new simulator bug:** parent wheel.py:53 uses truth.gyro[idx] in omega x lever. With Earth enabled, sim.py:190–193 puts Earth rotation into that inertial gyro, but physical wheel lever velocity requires rotation relative to navigation. The estimator correctly subtracts R.T Earth rate (zupt.py:209–221), so simulator and measurement model disagree. New wheel.py:54–63 derives relative angular rate from adjacent truth.R, safely holding the preceding interval at the terminal sample. Independent same-physical-motion Earth-on/off counterexample and analytic turning/terminal tests verify the fix. This is a small physical-model correction, not the source of the sensor accuracy gains below.
- Residual wheel timing approximation: synthetic wheel rate uses a forward discrete truth interval; online lever correction uses the preceding propagated gyro (pipeline.py:473). Changing angular rate therefore leaves a sample-hold residual. This is documented discretization error; no false exact physical-instantaneous claim and no use of future IMU in navigation.

## Structural forward-speed capability, separately configured

The base cannot observe independent forward speed during the gap from NHC alone. The existing separate configs/example_sim_wheel.yaml supplies10Hz wheel speed with0.05m/s white noise, unknown1% turn-on scale,1e-5/sqrt(s) scale walk, acceleration-dependent slip0.003 per m/s² and rear-axle lever[-1.2,0,-0.4]m. These sensor assumptions are simulated, not fitted to field wheels. The pre-existing batch scale state estimates calibration before and during the gap. This round exposes that same calibrated optional input through baseline StreamingNavigator; it does not invent a speed consistency measurement for the base system.

Before: stream.py:80–81 refused wheel_scale_state. After: stream.py enables scale augmentation after colored GNSS, with native16-state or19-state covariance and existing process/model/update. Without wheel events no speed measurement is created and scale remains unobserved. LearnedStreamingNavigator still explicitly refuses scale estimation pending its separate guard audit. No learned model or integrity change.

|Seed|Segment|Base H/V RMS m|Wheel batch H/V RMS m (before=after)|Wheel stream after H/V RMS m|
|---:|---|---|---|---|
|900|outage_60_90|1.612060/0.542102|0.902798/0.467735|0.902798/0.467735|
|900|outage_120_180|11.057185/0.597053|2.744427/0.319785|2.744427/0.319785|
|900|available|0.866504/0.803878|0.698482/0.698888|0.698482/0.698888|
|900|overall|7.049255/0.678215|1.835481/0.529317|1.835481/0.529317|
|900|available_30_60|0.950001/1.076772|0.702643/0.917480|0.702643/0.917480|
|900|available_90_120|0.772286/0.367099|0.691746/0.369596|0.691746/0.369596|
|900|terminal_available|1.252892/0.344534|1.244075/0.209435|1.244075/0.209435|
|998101|outage_60_90|3.449475/1.147482|2.392372/1.186389|2.392372/1.186389|
|998101|outage_120_180|2.784953/0.168717|1.668632/0.143378|1.668632/0.143378|
|998101|available|1.079116/0.327456|0.769034/0.237145|0.769034/0.237145|
|998101|overall|2.438190/0.563453|1.579151/0.558615|1.579151/0.558615|
|998101|available_30_60|1.228721/0.081630|0.702206/0.078806|0.702206/0.078806|
|998101|available_90_120|0.897525/0.456170|0.820501/0.326091|0.820501/0.326091|
|998101|terminal_available|2.295043/0.130798|2.354782/0.187813|2.354782/0.187813|
|998102|outage_60_90|2.764227/3.505845|0.710747/3.496624|0.710747/3.496624|
|998102|outage_120_180|3.285537/0.929837|0.402857/0.790863|0.402857/0.790863|
|998102|available|1.222282/0.911481|1.085236/0.880323|1.085236/0.880323|
|998102|overall|2.537791/1.770540|0.798377/1.733194|0.798377/1.733194|
|998102|available_30_60|1.126687/0.866988|1.045389/0.887765|1.045389/0.887765|
|998102|available_90_120|1.312266/0.954275|1.124683/0.873199|1.124683/0.873199|
|998102|terminal_available|0.662549/0.785262|0.703466/0.758528|0.703466/0.758528|

Wheel stream before refused on all three seeds, so there is no invented pre-change streaming RMSE. Separate wheel batch before/after signed errors and covariance are exactly equal (no-Earth scenario); new stream positions, velocities and full19-state covariance exactly match batch at all logged epochs. This is deployment of existing extra-sensor accuracy through a causal API, not a new estimator gain over wheel batch or a base-configuration gain. Held-out998102 vertical remains large despite excellent horizontal speed aiding.

## Validation and residual plan

protocol.json freezes scope/seeds/promotion rule. before/after are full base budgets and signed CSV errors; wheel_before/wheel_after retain separate sensor metrics, signed NPZ errors/full covariance. scripts/audit_forward_sensor.py delivers events immediately before their epoch, not future batches. verify.py checks exact equality and writes verification.json/evidence_hashes.json. Independent review and regression results are supplied in delivery.json and reviews/forward_sensor_1796189507898996065.md.

Whole-scheme work remains open: (1) base long-gap forward velocity/accel-bias observability under independently varied pre-gap maneuvers, without unjustified constant-speed assumptions; (2) sensor-only startup availability and refusal calibration; (3) joint trajectory/sensor/alignment covariance calibration on frozen larger splits; (4) matched-speed real-field tails and explicit wheel-slip/dropout stress; (5) learned-stream scale/guard audit before extending its support; (6) optional RTS only as offline metrics. Three seeds cannot validate95% coverage, and no HPL or V0.8 claim is made. DETECTION remains FAIL and its gate is unchanged. No concrete external blocker; this is an honest bounded mid-audit delivery.

Final validation: **736 passed in205.16s (0:03:25)** on the frozen tree; focused20 passed13.01s; independent7 physical/state probes PASS. Independent code and evidence review PASS. No review FAIL remained. Only intended source, tests, reproducible harness and this report are committed; raw traces/logs stay in the external stage artifacts.
