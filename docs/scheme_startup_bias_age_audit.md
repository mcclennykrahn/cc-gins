# Whole-scheme audit: bias diffusion before sensor startup

Candidate startup_bias_age_1796264603692833110. Baseline 4e61d1bde5c27ec0215c942df793754f4e2add5f. MID_AUDIT; DETECTION FAIL; confirmed_v08=false. No accuracy promotion or V0.8 claim.

## State and scope

Read direction first, then pending handoff and current project manifest. HEAD matched origin/main; only excluded .dsh-prompts/ was dirty. Exposure/antenna audits were already closed by bffc942 (completed.md), despite stale direction text. Recorded negative trials remain closed. This round freshly measures the complete error budget before changes and fixes a demonstrated uncertainty propagation bug. Native and sensor-only initialization are separate scenarios. Full joint startup covariance, field transfer and DETECTION remain incomplete.

## Units and realistic expectations

configs/example_sim.yaml fixes seed900, duration180s, dt.01s, scoring t>=30s; GNSS sigma_h1m per horizontal axis, sigma_v2m, mp_sigma.5m, mp_tau30s, half-open outages[60,90) and[120,180). sim.py:34-60 resolves gyro bias30deg/h to1.454441e-4rad/s, accel bias5mg to.04905m/s², gyro ARW.3deg/sqrt(h) to8.726646e-5rad/sqrt(s), VRW.1m/s/sqrt(h) to.001666667m/s/sqrt(s). Bias walks default3deg/h/sqrt(h) and.05mg/sqrt(s). sim.py:208-215 draws turn-on biases once, walk increments with sqrt(dt), white samples with1/sqrt(dt), adding speed-dependent vibration to sample standard deviation.

For an unestimated constant bias, one-axis endpoint displacement b_a*T²/2 is22.0725/88.29m at30/60s; gyro tilt g*b_g*T³/6 is6.42063/51.36504m. ARW gravity coupling is about.943/5.338m, VRW.158/.447m before vibration. Flat horizontal RMS endpoint priors including vibration and bias walks at20m/s are33.082/146.015m (before/budget.json, scripts/audit_drift_prior.py:8-44); these are small-angle unaided expectations, not bounds on the aided filter.

GNSS-only stationary H RMS expectation sqrt(2*(1+.25))=1.581m and V sqrt(4+.25)=2.062m. Multipath starts at zero (sim.py:241-249), so a finite realization need not match stationary RMS. Available-filter H around.7-1.5m, V around.3-1.2m,30s-gap H around1-7m and60s-gap H around3-15m are plausible engineering objectives for this constrained synthetic vehicle, not measured population guarantees. Vertical gap accuracy relies on the vehicle constraint. A60s outage at20m/s is1200m travel: useful stress testing, but unconditional sub-metre online accuracy is unjustified for this grade without measured forward speed or much stronger bias observability. Actual seed900 gap means are10.131/8.954m/s; vmax20 is a ceiling.

## End-to-end inspection

* Simulator and integration: sim.py:109-198 builds body-to-ENU rotation matrices, FLU body velocity and start-tagged IMU by inverting the discrete mechanization. filters.py:38-51 updates p with v*dt+.5*a*dt², v with a*dt, and R by right body rotation followed by optional left Earth compensation. gravity defaults[0,0,-9.81]; sim.py:173-191 shares the explicit gravity/Earth model with mechanization. geometry.py:11-60 uses SO(3) exponential/log and ZYX Euler matrices; no quaternion convention enters this path. Local ENU with optional Coriolis is not full geodetic transport. This matched discrete simulator is easier than independent real IMU validation. No new frame/integration defect demonstrated.
* GNSS: sim.py:218-254 snaps cadence to the IMU grid, uses actual elapsed time for multipath, and adds body lever as p+R*lever. filters.py:243-249 uses the same lever sign/frame and optional additive colored state. pipeline.py:195-231 validates epoch alignment and437-441 propagates k to k+1 before updates. Error scoring uses logged IMU-origin position at identical epochs; GNSS-only reference subtracts the true antenna lever for diagnostics (scripts/audit_scheme.py gnss_reference_budget). Mounting calibration remains a physical assumption, not proved by sign consistency.
* InEKF: filters.py:354-425 implements right-invariant SE_2(3) errors with additive body biases, gravity cross-product, R/v/p gyro-bias couplings and body-velocity Jacobian. filters.py:428-447 transforms physical nav covariance into invariant coordinates. filters.py:185-211 uses first-order core Phi and Q discretization and exact independent Gauss-Markov GNSS decay;214-239 uses Joseph update and injection reset. First-order integration is a limitation, not a newly proved dominant bug. Closed negative discretization trials remain evidence; no fresh Jacobian failure was observed.
* Observability: pipeline.py:384 chooses lateral/vertical NHC channels; filters.py:273-277,417-420 predict R^T*v. Along-track forward speed is unobserved during outages. Pre-gap maneuvers only indirectly separate tilt and accelerometer bias. Seed900 long-gap heading split is10.696m along and2.802m across RMS, consistent with weak forward drift. Optional wheel/Doppler experiments need independent calibration and their own scenarios; introducing an unmeasured constant-speed constraint here would be unjustified.
* Stop constraints: zupt.py:121-186 and pipeline.py:444-480 use causal dwell and independent GNSS/wheel evidence. Quiet IMU alone cannot certify rest. The base config uses NHC; no forward speed or newly added stop sensor is active.
* Initialization: pipeline.py:159-185,303-320 distinguishes truth-perturbed warm start from sensor-only startup/refusal. Native example metrics are therefore not deployable startup availability. startup.py:130 onward freezes the first accepted causal prefix. This round corrects marginal bias diffusion only; attitude/velocity/bias correlations and slip/refusal calibration remain open.
* Outages/smoothing: pipeline.py:620-625 updates only valid GNSS fixes. Reacquisition at90/180s is available, with terminal180s reported separately. t_start30s is honored, not moved for favorable scores. No RTS smoother is implemented or reported. An optional smoother requires saved forward transitions and checked manifold covariance conventions; it cannot be substituted for online metrics, and a terminal outage has no later observation inside this record.

## Proven bug, correction and limits

At parent4e61d1b, startup.py:179,222,331-332 assigned turn-on/floor bias variances or white-noise static-mean variance directly at accepted startup. No term used gyro_bias_rw or accel_bias_rw. This contradicts sim.py:210-211, which diffuses biases at every sample before startup. An old static mean also estimates a historical average, not the current random-walk bias. Changing diffusion densities while holding observations fixed exposed both omissions (red.txt:3 failures, including helper absent).

Fix: startup.py:341-353 carries unobserved bias variance by q²*(k+1)*dt, consistent with the simulator's increment at sample zero. For n static samples and current index k, gyro-z walk error variance is q²*dt*((n-1)*(2n-1)/(6n)+k-n+1), derived from increment weights1/n,...,(n-1)/n inside the mean and unit weights afterward; the common first increment cancels. startup.py:80-87 implements that expression. Existing white-mean variance and conservative turn-on floors remain. No sensor state estimate or startup decision is changed by covariance construction itself; subsequent filter weighting may change navigation.

This is an exact marginal diffusion correction under the specified discrete bias model. It is not a full joint alignment covariance or a nominal95% coverage guarantee. Heading/tilt propagation still omits some walk effects and cross-correlations; vehicle rocking means static-z can also have model error. Independent tests compare against a separate dense Brownian covariance derivation and a60000-path Monte Carlo, both static-observed and Earth-configured-unobserved branches, plus the zero-diffusion legacy limit.

## Measurements and regression

Fresh paired tables follow. verification.json records exact native equality, sensor trace changes and service counts.

### Native online filter, same config and seeds

All saved native errors and budget JSON are exactly equal before/after on all three seeds; the warm-start path does not use this fix. H/V values below therefore apply to both arms.

|Seed|Segment|H RMSE m|V RMSE m|H max m|H SSE share %|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.612060|0.542102|2.594549|1.0452|
|900|outage_120_180|11.057185|0.597053|27.843559|98.3498|
|900|available|0.866504|0.803878|1.714647|0.6050|
|900|overall|7.049255|0.678215|27.843559|100.0000|
|900|available_30_60|0.950001|1.076772|1.714647|0.3630|
|900|available_90_120|0.772286|0.367099|1.183912|0.2399|
|900|terminal_available|1.252892|0.344534|1.252892|0.0021|
|999981|outage_60_90|3.579580|0.155187|5.681456|14.0363|
|999981|outage_120_180|6.175302|0.832181|8.645927|83.5477|
|999981|available|1.049244|0.862867|1.715009|2.4160|
|999981|overall|4.271459|0.761415|8.645927|100.0000|
|999981|available_30_60|0.935130|0.354089|1.715009|0.9579|
|999981|available_90_120|1.151758|1.168769|1.667268|1.4532|
|999981|terminal_available|1.159385|0.219849|1.159385|0.0049|
|999982|outage_60_90|0.679349|0.614228|1.678638|1.5347|
|999982|outage_120_180|3.716655|0.522544|8.773306|91.8713|
|999982|available|0.994890|0.349242|2.146032|6.5940|
|999982|overall|2.451589|0.483104|8.773306|100.0000|
|999982|available_30_60|1.046754|0.277600|2.146032|3.6436|
|999982|available_90_120|0.937452|0.408981|1.622315|2.9224|
|999982|terminal_available|1.587726|0.075319|1.587726|0.0279|

Historical supplied overall7.173m and max60s about28m are not newly reproduced historical metrics. Current native seed900 overall7.049255m and final-gap SSE share98.3498% confirm dominance. Available H is.866504m for900 but1.049244m for999981, so <=1m is a useful order-of-magnitude expectation, not a universal guarantee.

|Seed|GNSS-only H/V m|Pure INS30 H RMS/end m|Pure INS60 H RMS/end m|
|---|---|---|---|
|900|1.427/2.125|9.458/21.390|42.694/101.889|
|999981|1.551/1.931|2.818/6.294|22.212/50.720|
|999982|1.539/1.956|15.194/29.506|57.579/106.736|

Pure INS starts from true state at each gap entry, with raw noisy IMU and no estimated bias correction or constraints. It is a diagnostic of unaided drift, not predicted aided-filter error. Full vertical, heading, coverage and time-bin diagnostics are in budget.json. Seed900 ten-second H RMS bins starting30s through170s: 1.316, 0.768, 0.621, 0.405, 1.769, 2.122, 0.880, 0.790, 0.625, 0.866, 2.113, 3.910, 7.073, 13.033, 22.208, 1.253m. Terminal180s is reacquired GNSS, not the outage endpoint.

### Sensor-only online filter, same observations and seeds

Service before30s is 2/3 before and 2/3 after; startup epochs900/999981/999982 are10/39/10s in both arms. Late seed999981 is retained, not counted as timely availability. Its conditional RMSE uses logged epochs after startup; it cannot certify service over[30,39]. All startup decisions/info are exactly equal.

|Seed|Segment|H before m|H after m|V before m|V after m|H coverage95 before/after|
|---|---|---:|---:|---:|---:|---|
|900|outage_60_90|1.132286|1.132272|0.704483|0.704480|1.0000/1.0000|
|900|outage_120_180|10.390755|10.390790|0.728171|0.728171|1.0000/1.0000|
|900|available|0.787820|0.787823|0.849220|0.849224|1.0000/1.0000|
|900|overall|6.607806|6.607827|0.774534|0.774535|1.0000/1.0000|
|900|available_30_60|0.843854|0.843859|1.073555|1.073562|1.0000/1.0000|
|900|available_90_120|0.728165|0.728165|0.540043|0.540043|1.0000/1.0000|
|900|terminal_available|0.568282|0.568380|0.418928|0.418928|1.0000/1.0000|
|999981|outage_60_90|2.457455|2.457459|0.411032|0.410988|1.0000/1.0000|
|999981|outage_120_180|5.515324|5.515385|1.054369|1.054359|0.9583/0.9583|
|999981|available|1.260946|1.260925|1.062232|1.062244|0.7647/0.7647|
|999981|overall|3.847620|3.847656|0.957669|0.957665|0.8972/0.8972|
|999981|available_30_60|1.109245|1.109262|0.624184|0.624205|1.0000/1.0000|
|999981|available_90_120|1.356914|1.356871|1.282954|1.282964|0.6000/0.6000|
|999981|terminal_available|1.169923|1.169918|0.482697|0.482691|1.0000/1.0000|
|999982|outage_60_90|1.221424|1.221412|0.963374|0.963407|1.0000/1.0000|
|999982|outage_120_180|2.728097|2.728144|0.574524|0.574520|1.0000/1.0000|
|999982|available|0.953828|0.953831|0.579567|0.579558|1.0000/1.0000|
|999982|overall|1.907217|1.907243|0.672258|0.672263|1.0000/1.0000|
|999982|available_30_60|0.965159|0.965166|0.680263|0.680245|1.0000/1.0000|
|999982|available_90_120|0.939690|0.939688|0.458429|0.458434|1.0000/1.0000|
|999982|terminal_available|1.554939|1.554946|0.001938|0.001928|1.0000/1.0000|

Differences are small and mixed. No accuracy or nominal95% calibration promotion is justified. Complete per-segment coverage/ANEES diagnostics remain in the paired summaries. bias_variance.json records the added variance and analytic legacy reconstruction separately from measured navigation.

### Reproduction

Use /workspace/venvs/ccgins/bin/python:

```
python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 999981 999982 --out <arm>
python -m scripts.audit_startup_grade --seeds 900 999981 999982 --out <sensor_arm>
python -m pytest -q
```

Before is parent4e61d1b; after is this diff. Focused tests are test_startup_bias_age.py, test_startup_bias_prior.py and test_startup.py. Full-suite and independent review results are recorded alongside this report.

### Residual work

This bounded fix is complete only after independent review and regression; the whole scheme remains MID_AUDIT. Prioritize independently calibrated forward information and pre-gap excitation, complete joint startup covariance including walk-induced transport correlations, adversarial startup service/refusal validation, held-out uncertainty/HPL, matched-speed field transfer and DETECTION. residual_plan.json preserves acceptance criteria. No external blocker to the bounded fix is claimed.

### Completed bounded validation

Full regression:794 passed in335.57s (5m35s). Focused regression22 passed; independent reviewer separately ran22 passing tests and checked all native/sensor table cells and trace comparisons. Independent review PASS: /workspace/ccgins-v08/reviews/startup_bias_age_1796264603692833110.md. git diff --check passed. The bounded correction is complete; whole-scheme status remains MID_AUDIT with the residual plan above.
