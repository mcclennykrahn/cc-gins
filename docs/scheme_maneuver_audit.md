# Whole-scheme audit: pre-gap yaw excitation

Candidate maneuver_1796206051395144438; parent 3f2d479. MID_AUDIT, NOT_PROMOTED. DETECTION FAIL, confirmed_v08=false. No production navigation change or V0.8 claim.

## State reconciliation

Read direction and pending_handoff first. Project manifest review.json and Git show parent reviewed/pushed. Exposure and antenna dirty work from the old direction note was closed by bffc942/c9057f5 and later deliveries. Negative trials remain CLOSED. This round resumes the genuinely unfinished untracked audit_maneuver.py/test pair, writes all changes locally, and closes it with independent review. .dsh-prompts remains excluded; prior Stage3 evidence preserved; no docs/target deletions or other-repository changes.

## Measured error budget first

Fresh before/budget.json was produced before running the intervention: configs/example_sim.yaml, seed900 plus frozen held-outs998401/998402,180s,100Hz,t_start30s. GNSS sigma_h1m per axis,sigma_v2m,mp_sigma0.5m; outages[60,90),[120,180). Current colored-GNSS config is distinguished from historical supplied7.173m/28m; no additional historical metrics inferred. Native instrumented results exactly match fresh baseline segment, heading, consistency and10s-bin dictionaries for all3 seeds.

Seed900 overall H/V7.049255/0.678215m; available0.866504/0.803878m;30s1.612060/0.542102m;60s11.057185/0.597053m, peak27.843559m. Final gap contributes98.3498% of H SSE and93.577% of its horizontal error is along-track. This confirms dominance on900, not a universal rule. GNSS-only antenna H/V1.427352/2.124529m. GNSS asymptotic H/V RMS1.581/2.062m includes white+stationary multipath; finite records start multipath at zero. Available filter accuracy near1m is consistent with working GNSS fusion; held-out recovery excursions remain visible.

Truth-initialized pure INS90030s H RMS/end9.458108/21.390072m;60s42.694049/101.888813m. These diagnostics retain unestimated sensor bias and cannot be used operationally. Flat one-axis turn-on accel contribution bT²/2 is22.0725/88.29m; gyro-bias gravity coupling gbT³/6 is6.42063/51.36504m. Base-white VRW endpoints0.158/0.447m and ARW gravity endpoints0.944/5.338m omit added vibration and random walks. Full discrete priors in budget.json give900 H endpoint RMS32.7047/145.0728m at mean segment speeds. These ensemble linearized scales are not additive causal decomposition of the single aided run.

Planning ranges, not guarantees: converged available H0.7–1.5m,30s NHC-only1–5m,60s5–15m with larger tails; V0.2–2m conditional on motion constraints. GNSS-only has no outage solution. At20m/s,60s spans1.2km: reasonable stress test for this IMU grade, unreasonable universal sub-metre specification. Seed900 actually travels303.850m/30s and537.138m/60s, long-gap mean8.952m/s; vmax20 is a cap. Broader matched-speed field evidence is outstanding.

## End-to-end correctness re-examination

References below are repo-relative current source. Existing approximations are separated from demonstrated bugs.

- ccgins/sim.py:1–17,33–60,199–215 resolves ENU navigation, FLU body,30deg/h=1.45444e-4rad/s and5mg=0.04905m/s². ARW0.3deg/sqrt(h)=8.72665e-5rad/sqrt(s);VRW0.1/60=0.00166667m/s/sqrt(s). White samples scale1/sqrt(dt), bias walk sqrt(dt). Extra gyro bias walk3deg/h/sqrt(h), accel walk0.05mg/sqrt(s), speed-dependent vibration are also present. ccgins/filters.py:61–71 matches the simulator's sum of sample standard deviations at nominal12m/s; fixed nominal vibration is an approximation.
- ccgins/sim.py:174–196 and ccgins/filters.py:38–49 invert the same discrete mechanization: old attitude specific force, second-order position, first-order velocity, right body rotation and optional left Earth rotation/Coriolis. Rotation matrices are body-to-nav; no quaternion convention here. Default gravity[0,0,-9.81], Earth disabled. Optional local Earth model neglects transport; shared simulator/filter inversion is optimistic. Closure tested independently of noisy runs.
- ccgins/sim.py:218–262 and ccgins/filters.py:243–249,411–415: antenna p+Rlever,body lever[0.5,0,1.2]m. GNSS actual rounded epoch period drives multipath. Multipath evolves through outages, zero initial simulator state versus stationary filter prior. No newly demonstrated sign/timing bug. GNSS-only scores antenna against antenna; online estimates score IMU origin at identical posterior epochs.100ms logs; terminal180s valid GNSS sample reported separately, never inserted in half-open outage metrics.
- ccgins/filters.py:185–210,355–424: first-order Phi=I+Fdt,Qd=GQcG.Tdt; exact auxiliary GM decay. Right-invariant gravity/bias Jacobians, additive body bias, SE23 injection, finite reset and Joseph covariance update are present. No new production Jacobian bug established. Existing derivatives/discretization tests are evidence with finite scope. NHC only measures lateral/vertical speed (ccgins/filters.py:273–281,417–420; ccgins/pipeline.py:503–508); forward speed has no direct observation. Maneuvers may improve indirect information but Q cannot create a measurement.
- ccgins/sim.py:169–173 intentionally adds slip/heave. Default pseudo=nhc has neither forward speed, odometer nor ZUPT; optional verified stop/wheel paths are ccgins/pipeline.py:443–476. Constant-speed assumptions would change the model; not silently introduced here.
- ccgins/pipeline.py:159–185,294–318 and ccgins/filters.py:428–444: warm truth-perturbed initialization with init_seed0, mapped covariance, conservative bias prior. This is benchmark startup, not deployment availability. Sensor-only startup/refusal improvements were delivered earlier; not newly measured here.
- ccgins/pipeline.py:615–617 skips invalid GNSS, continues IMU/NHC;730–745 logs posterior. No smoother. Optional RTS would require stored transition/cross-covariance and separate post-processing metrics; it cannot silently use an invented post-gap observation. No RTS result claimed.

## New experiment and fixed audit bug

scripts/audit_maneuver.py:25–48 adds windowed yaw0.25*sin(pi*x)^4*sin(6*pi*x),x=(t-90)/30,only90–120s. It preserves body speed/slip/heave and sensor bias/noise realizations, regenerates trajectory/IMU/GNSS, and keeps outage attitudes/velocities identical. The route and absolute positions change. This is a controlled sensitivity experiment, not an original-scenario accuracy fix. The same filter and initialization are used throughout. No NHC sigma or Q tuning.

Independent review found a real bug in the unfinished audit diagnostic: initial specific_force_error_body expression (original audit_maneuver.py:68) used the opposite attitude compensation with the bias sign. Corrected scripts/audit_maneuver.py:17–22,86–87 computes Rtrue.T Rhat(f_true-(ba_hat-ba_true))-f_true, the noiseless corrected acceleration error projected into true body axes. tests/test_audit_maneuver.py:40 onward checks exact tilt/bias cancellation; original closure/noise test remains. This fixes evidence interpretation, not production navigation. A transient consistency helper import error during development was corrected before final regression.

Preserved native slip/heave is intentional isolation, not a tire dynamics model for changed yaw. Changed998401 peak acceleration3.523679m/s² and lateral peak3.521796 slightly exceed native3.5 lateral cap; this route cannot be relabeled the same constrained scenario. Native→yaw peak accelerations9002.793855→2.758024,9984013.026063→3.523679,9984021.509263→2.119329m/s². Full exposure and yaw-rate diagnostics are stored. Posterior attitude/bias correlations are local pairwise covariance, not an observability rank proof or independent confidence samples.

## Paired measured segment results

H/V RMS in metres; both runs use identical config/sensor parameters/seeds, with an explicit changed truth route for yaw. Native production before/after is unchanged.

|Seed|Segment|Native H/V|Pre-gap yaw H/V|
|---:|---|---|---|
|900|outage_60_90|1.612060/0.542102|1.612060/0.542102|
|900|outage_120_180|11.057185/0.597053|10.663271/0.587409|
|900|available|0.866504/0.803878|0.870094/0.804281|
|900|overall|7.049255/0.678215|6.802526/0.675033|
|900|available_30_60|0.950001/1.076772|0.950001/1.076772|
|900|available_90_120|0.772286/0.367099|0.780227/0.368854|
|900|terminal_available|1.252892/0.344534|1.272185/0.347224|
|998401|outage_60_90|2.748997/0.339765|2.748997/0.339765|
|998401|outage_120_180|3.910853/0.193260|3.961437/0.195067|
|998401|available|0.859079/0.192909|0.844452/0.205831|
|998401|overall|2.814201/0.230006|2.840585/0.235045|
|998401|available_30_60|1.008513/0.154083|1.008513/0.154083|
|998401|available_90_120|0.673559/0.224051|0.635272/0.246085|
|998401|terminal_available|1.521446/0.428147|1.540347/0.414995|
|998402|outage_60_90|0.766972/0.734663|0.766972/0.734663|
|998402|outage_120_180|2.226095/0.495036|2.021488/0.518500|
|998402|available|1.152758/0.736798|1.147306/0.738805|
|998402|overall|1.621888/0.650537|1.509337/0.658704|
|998402|available_30_60|1.224766/0.769273|1.224766/0.769273|
|998402|available_90_120|1.072144/0.702550|1.060333/0.706701|
|998402|terminal_available|1.943402/0.811175|1.948385/0.826441|

|Seed|Variant|120s body-x bias error/sigma (m/s²)|Forward velocity error (m/s)|Pitch/body-x bias correlation|
|---:|---|---|---:|---:|
|900|native|-0.005130/0.004290|-0.006415|-0.150255|
|900|pregap_yaw|-0.004951/0.004295|-0.010202|-0.150466|
|998401|native|0.002692/0.008807|-0.047285|0.555130|
|998401|pregap_yaw|0.003284/0.008789|-0.074935|0.554621|
|998402|native|-0.002491/0.004860|0.114357|0.266678|
|998402|pregap_yaw|-0.002509/0.004855|0.104086|0.265770|

|Seed900 bin start(s)|Native H/V|Yaw H/V|
|---:|---|---|
|30|1.316197/1.373728|1.316197/1.373728|
|40|0.767821/1.132058|0.767821/1.132058|
|50|0.620955/0.556442|0.620955/0.556442|
|60|0.405447/0.532897|0.405447/0.532897|
|70|1.769030/0.552451|1.769030/0.552451|
|80|2.121875/0.540781|2.121875/0.540781|
|90|0.880121/0.362268|0.880975/0.362726|
|100|0.789884/0.416372|0.809416/0.418230|
|110|0.625097/0.315722|0.628482/0.318863|
|120|0.865706/0.389021|0.880831/0.389591|
|130|2.112952/0.435310|2.087640/0.431983|
|140|3.910160/0.559181|3.798202/0.550230|
|150|7.072573/0.711518|6.807425/0.697262|
|160|13.032748/0.744508|12.539554/0.730165|
|170|22.207902/0.651742|21.426389/0.640184|
|180|1.252892/0.344534|1.272185/0.347224|

All10s H/V bins are retained in before/budget.json and maneuver.json; native bins exactly match.

## Decision and remaining work

NOT_PROMOTED: seed90060s improves11.057185→10.663271m,998401 regresses3.910853→3.961437m,998402 improves2.226095→2.021488m. Body-x bias uncertainty and pitch/bias correlation barely move. Added yaw does not robustly demonstrate better bias convergence and cannot justify modifying the native route or production filter. This is a new accuracy/observability investigation, not scoring-hygiene-only work. No new production correctness bug established; no speculative fix promoted.

The whole scheme remains MID_AUDIT. Next: quantify finite-horizon information using normalized finite-difference sensitivities for tilt/body-x bias under native and separately frozen longitudinal/turn regimes, before any new vehicle assumption. Yaw-only and3 seeds do not close observability. Sensor-only startup service, joint covariance coverage/NEES/NIS calibration, matched-speed independent field tails, wheel slip/dropouts, HPL and DETECTION remain open. No concrete external blocker; evidence scope limits completion. RTS is optional and remains unimplemented.

Reproduce with /workspace/venvs/ccgins/bin/python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 998401 998402 --out <before>, then -m scripts.audit_maneuver --out <trial> --seeds 900 998401 998402. Run -m pytest -q. Review verdict and regression are in delivery.json; no acceptance inferred from this report.
