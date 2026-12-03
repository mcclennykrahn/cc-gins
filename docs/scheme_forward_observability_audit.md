# Forward observability: calibration memory versus continued speed aiding

Candidate `forward_observability_1796281204100715350`; parent `7246680`.
New work=true; whole scheme MID_AUDIT; no production navigation change or promotion.
DETECTION remains FAIL, confirmed_v08=false. This is a new structural added-sensor
ablation, not a scoring-only round or a repeated bias-density/NHC-sigma trial.

## State and protocol

HEAD matched origin/main; only `.dsh-prompts/` was untracked and is excluded.
Exposure/antenna work is CLOSED in bffc942/c9057f5. The later startup covariance
work is reviewed/pushed in 7246680. The handoff's older HEAD is stale.
No other repository modified. Historical negative trials remain closed.

Error budget was run first on unchanged configs/example_sim.yaml: seed900,
180s, scoring t>=30s; fresh held-outs1000011/1000012. With1Hz GNSS and10Hz posterior logs, outages are
half-open[60,90),[120,180). The valid180s GNSS recovery is a separate terminal
sample in time bins, also included in available/overall. IMU-origin estimates
are compared to truth at their exact logged epoch. GNSS-only uses antenna truth.
Historical7.173m is supplied historical evidence, not this parent measurement.

## Measured native error budget

|Seed|Segment|H RMSE m|V RMSE m|Max H m|H SSE share|
|---|---|---:|---:|---:|---:|
|900|available|0.866504|0.803878|1.714647|0.605%|
|900|outage_60_90|1.612060|0.542102|2.594549|1.045%|
|900|outage_120_180|11.057185|0.597053|27.843559|98.350%|
|900|overall|7.049255|0.678215|27.843559|100.000%|
|1000011|available|0.936796|0.280946|1.922836|10.871%|
|1000011|outage_60_90|3.160881|0.543772|7.560600|61.781%|
|1000011|outage_120_180|1.487062|0.314894|2.830509|27.348%|
|1000011|overall|1.797843|0.361025|7.560600|100.000%|
|1000012|available|0.867252|0.430580|2.209745|0.909%|
|1000012|outage_60_90|10.508447|0.595180|23.325747|66.601%|
|1000012|outage_120_180|5.189855|0.177383|9.402554|32.490%|
|1000012|overall|5.756613|0.397004|23.325747|100.000%|

Seed900 confirms long-gap dominance (98.35% H SSE), available accuracy below1m,
and max final-gap error27.843559m. Both held-outs are short-gap dominated.
The hypothesis is supported for900, not universally across scenarios.

|Seed|GNSS-only H/V m|Unaided INS30 H RMS/end m|INS60 H RMS/end m|Mean gap speeds30/60 m/s|
|---|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|1000011|1.608/2.030|30.226/68.456|93.036/163.372|9.117/13.495|
|1000012|1.610/2.006|18.694/44.447|71.902/164.994|15.334/13.474|

Unaided replay starts at exact truth position/velocity/attitude at each gap;
it retains unestimated IMU bias and noise. It is a diagnostic, not deployable
startup. Flat, zero-initial-error, unestimated one-axis accelerometer bias gives
22.0725/88.29m at30/60s; gyro-bias gravity coupling gives6.42063/51.36504m.
Combined constant20m/s H endpoint prior including noise, vibration and bias walk
is33.082/146.015m (audit_drift_prior.py:7–49). These are priors, not forecasts for
an aided filter with estimated biases. GNSS-only population H RMS including
multipath is sqrt(2*(1²+.5²))=1.581m, V sqrt(2²+.5²)=2.062m; correlated finite-run
samples need not equal these values. No GNSS-only outage result is invented.

## Error versus time, seed900 native

|Seconds|H RMSE m|V RMSE m|
|---|---:|---:|
|30–40.0|1.316197|1.373728|
|40–50.0|0.767821|1.132058|
|50–60.0|0.620955|0.556442|
|60–70.0|0.405447|0.532897|
|70–80.0|1.769030|0.552451|
|80–90.0|2.121875|0.540781|
|90–100.0|0.880121|0.362268|
|100–110.0|0.789884|0.416372|
|110–120.0|0.625097|0.315722|
|120–130.0|0.865706|0.389021|
|130–140.0|2.112952|0.435310|
|140–150.0|3.910160|0.559181|
|150–160.0|7.072573|0.711518|
|160–170.0|13.032748|0.744508|
|170–180.0|22.207902|0.651742|
|180–terminal|1.252892|0.344534|

Full held-out time bins, heading decomposition, consistency, speed/exposure and
pure-INS component priors are preserved in baseline/budget.json.

## Structural experiment and honest before/after

The optional existing WheelSpec sensor is a SEPARATE sensor configuration:
10Hz, white sigma.05m/s, unknown1% scale, scale random walk1e-5/sqrt(s),
acceleration-dependent slip.003 per m/s², rear lever[-1.2,0,-.4]m. All added-wheel
arms estimate scale with the existing filter state, share exactly the same
wheel draws and preserve invalid samples. Base has no wheel input or scale state.
No true scale/bias/velocity enters filter updates. The fixed120s schedule is an
offline ablation, not an outage detector or deployment policy.

Before_gap uses t<120s (including the first outage); during_gap uses t>=120s,
INCLUDING the valid180s recovery sample. Continuous uses all valid epochs.
Thus this tests prior sensor history versus continuing speed observations, not
an isolated pre-gap GNSS calibration window. Outage metrics exclude180s.

|Seed|Arm|Available H/V|30s gap H/V|60s gap H/V|Overall H/V|
|---|---|---:|---:|---:|---:|
|900|base|0.866504/0.803878|1.612060/0.542102|11.057185/0.597053|7.049255/0.678215|
|900|before_gap|0.698632/0.698909|0.902798/0.467735|14.300837/0.633889|9.061424/0.632400|
|900|during_gap|0.866245/0.803805|1.612060/0.542102|2.658707/0.337054|1.909308/0.602368|
|900|continuous|0.698482/0.698888|0.902798/0.467735|2.744427/0.319785|1.835481/0.529317|
|1000011|base|0.936796/0.280946|3.160881/0.543772|1.487062/0.314894|1.797843/0.361025|
|1000011|before_gap|1.064178/0.291601|1.000626/0.234895|1.493698/0.300264|1.243149/0.284805|
|1000011|during_gap|0.935843/0.281039|3.160881/0.543772|0.361306/0.338141|1.549114/0.369362|
|1000011|continuous|1.063168/0.291713|1.000626/0.234895|0.505500/0.286829|0.868817/0.279261|
|1000012|base|0.867252/0.430580|10.508447/0.595180|5.189855/0.177383|5.756613/0.397004|
|1000012|before_gap|0.541417/0.457645|5.796388/0.440685|5.544626/0.178474|4.372811/0.367977|
|1000012|during_gap|0.865145/0.430507|10.508447/0.595180|1.170147/0.185400|4.787254/0.398434|
|1000012|continuous|0.538645/0.457587|5.796388/0.440685|0.940933/0.191781|2.680527/0.370615|

The before_gap arm worsens long-gap H RMSE on all three seeds; it is explicitly
UNPROMOTED. During_gap and continuous improve long-gap H RMSE on all three, but
this is added-sensor accuracy, not an improvement to the unchanged base YAML.
No strong population conclusion follows from3 seeds; scale/slip correlation and
field transfer remain open. More pre-gap observations alone do not establish a
lasting forward-bias solution. Ongoing independent speed aiding is the supported
candidate for larger validation. Existing production options suffice; no new
filter equation or tuning is justified by this experiment.

At119.9s (last logged epoch before wheel activation), pre-gap wheel reduces
seed900 forward velocity error magnitude .017556 to .003335m/s, but forward
accelerometer bias error magnitude increases .005039 to .005327m/s². Corrected
forward specific-force error changes -.006441 to -.005979m/s². A slightly better
instantaneous velocity/force does not guarantee lower integrated60s drift.
All seed entry diagnostics, covariance consistency and accepted/rejected sensor
counts remain in wheel/memory.json. Trace controls establish exact equality of
base versus during_gap errors before120s, and before_gap versus continuous there.
Each base segment dictionary exactly matches the independent fresh baseline.

## End-to-end correctness reassessment and fairness

Source references below are current at parent7246680 (production files unchanged).
No new production bug was established in this round; no speculative fix is claimed.

* Units: sim.py:51–60,208–214 resolve30deg/h to1.454441e-4rad/s and5mg to
  .04905m/s²; ARW.3deg/sqrt(h) to8.726646e-5rad/sqrt(s), VRW.1m/s/sqrt(h)
  to.001666667m/s/sqrt(s). Bias walks scale sqrt(dt); white samples1/sqrt(dt).
  Speed vibration adds sample standard deviations. filters.py:61–71 matches
  this sum at nominal12m/s. Actual speed dependence remains approximate.
* Truth: sim.py:3–5,168–197 and filters.py:38–50 use local ENU/body FLU,
  R body-to-nav, old-attitude force, second-order position and right attitude
  increments. Matrices avoid quaternion ordering ambiguity. Truth inverts the
  same integrator; exact closure is not independent physics validation. Default
  gravity is[0,0,-9.81], no Earth rate. Optional Earth model adds rotation and
  Coriolis, not curved-Earth transport. These are synthetic model limitations.
* GNSS: sim.py:218–247 samples grid-aligned fixes and actual-elapsed-time
  multipath, correct antenna p+R*lever, half-open invalidity. filters.py:243–247,
  407–411 implement the same sign/frame and invariant Jacobian. sigma_h=1m
  per horizontal axis, sigma_v=2m, mp_sigma=.5m per axis. No new sign/time bug.
* InEKF: filters.py:358–380 includes additive body-bias couplings;382–405
  injects/resets SE_2(3) errors;279–283 extracts physical position covariance;
  428–444 maps the initial physical covariance into invariant coordinates.
  Process discretization185–210 remains first-order Phi and Qd with exact
  independent colored-GNSS decay. Prior discretization trials are closed;
  this approximation is not newly proven to dominate drift.
* Constraints: pipeline.py:384,509–513 selects lateral/vertical NHC only;
  sim.py:170–174 includes small slip, so zero transverse velocity is approximate.
  Forward speed has no direct base observation in outages. Optional ZUPT/ZARU
  and wheel constraints at453–481 are separate options, disabled in base YAML.
  Wheel model zupt.py:210–232 includes mounting, lever/gyro bias and scale.
* Startup: pipeline.py:159–185,305–320 distinguishes truth-perturbed warm
  startup (native default) from sensor-only startup/refusal. Recent joint
  covariance transport fixes are closed evidence, not new work. Shared source
  covariance and deployable service availability remain open; this experiment
  does not resolve them or claim sensor-only availability gains.
* Outages/scoring: pipeline.py:622–674 skips invalid GNSS while propagating and
  applying constraints. Posterior logs at734–752 align IMU-origin truth.
  audit_scheme.py:16–76 partitions t>=30 and half-open outages;134–144 scores
  sparse GNSS against antenna truth. Terminal recovery is visible, not hidden.
  No smoothing is applied. An optional future manifold RTS needs transition/
  cross-covariance storage and separate offline scores; a terminal outage has
  little future GNSS information until its endpoint.

A60s outage at20m/s spans1.2km. This is a reasonable stress test, not a
sub-metre online guarantee for these IMUs. Actual speed is below vmax and varies
by seed (table above). Same-integrator synthetic truth, warm start and simulated
wheel/slip limit field conclusions. Development targets, not lowered gates:
base available H around1–2m;30s gap a few metres (5m screening);60s order10m
(15m screening); aided V a few metres. Current held-outs show30s screening can
fail. Added-wheel60s H around1–3m is worth testing on larger frozen ensembles,
not yet a calibrated promise. DETECTION acceptance is untouched.

## Validation and residual plan

Independent code/evidence review PASS is archived under reviews/forward_observability_1796281204100715350.md.
Full regression:804 passed in125.06s; focused independent schedule test:1 passed.
Reproduce from repo root with /workspace/venvs/ccgins/bin/python:

```sh
python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 1000011 1000012 --out <baseline-dir>
python -m scripts.audit_wheel_memory --seeds 900 1000011 1000012 --out <wheel-dir>
python -m pytest -q
```
Whole scheme remains MID_AUDIT. Next: freeze a larger same-seed wheel-schedule
ensemble with run-level uncertainty/tails and sensor-only startup, including
slip/scale faults; retain base controls. Then investigate joint tilt/bias source
estimation and refusal/service; calibrate joint NEES/NIS/HPL; obtain matched-speed
field data. Optional RTS is offline only. DETECTION remains FAIL.
