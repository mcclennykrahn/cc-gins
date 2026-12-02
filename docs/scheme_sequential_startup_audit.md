# Whole-scheme checkpoint: sequential sensor startup

Candidate sequential_startup_1796188967541101850; parent be91691. MID_AUDIT. DETECTION FAIL; confirmed_v08=false.

## Error budget first

Measured current configs/example_sim.yaml before editing, seed900 plus held-outs997801/997802;180s,t_start30s. GNSS colored states are now enabled in this config. Historical7.173m/28m is prior evidence, not a new baseline measurement. Before/after budgets and signed warm navigation errors are exactly equal (validation.json). H/V results below apply to both arms of the code comparison.

|Seed|Segment|H RMSE m|V RMSE m|H max m|H SSE %|
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.612060|0.542102|2.594549|1.045|
|900|outage_120_180|11.057185|0.597053|27.843559|98.350|
|900|available|0.866504|0.803878|1.714647|0.605|
|900|overall|7.049255|0.678215|27.843559|100.000|
|900|available_30_60|0.950001|1.076772|1.714647|0.363|
|900|available_90_120|0.772286|0.367099|1.183912|0.240|
|900|terminal_available|1.252892|0.344534|1.252892|0.002|
|997801|outage_60_90|1.169063|0.197150|2.344539|11.909|
|997801|outage_120_180|2.067056|0.553186|3.290509|74.465|
|997801|available|0.883475|0.350298|1.801893|13.626|
|997801|overall|1.514474|0.423350|3.290509|100.000|
|997801|available_30_60|0.905693|0.189692|1.645242|7.148|
|997801|available_90_120|0.855895|0.457819|1.490237|6.383|
|997801|terminal_available|1.801893|0.271340|1.801893|0.094|
|997802|outage_60_90|2.208048|0.686849|3.365471|28.514|
|997802|outage_120_180|2.288146|0.480944|3.400577|61.241|
|997802|available|0.935072|0.253221|2.038697|10.244|
|997802|overall|1.848618|0.460895|3.400577|100.000|
|997802|available_30_60|1.134003|0.208562|2.038697|7.521|
|997802|available_90_120|0.677553|0.288338|1.712604|2.685|
|997802|terminal_available|1.406367|0.738558|1.406367|0.039|

Seed900 final60s gap supplies98.350% of H SSE; along-track RMS10.696218m vs cross-track2.802190m (93.577% along SSE). Thus the dominance hypothesis holds for900. GNSS-available H RMS0.866504m supports the order-of1m expectation, not a universal bound. GNSS-only antenna H/V RMS1.427352/2.124529m. Full10s time bins, disjoint available/recovery intervals, heading projection and consistency diagnostics are in before/budget.json.

Seed900 raw truth-initialized INS (zero initial navigation error; no bias estimation or constraints) H RMS/end:30s9.458108/21.390072m;60s42.694049/101.888813m. V RMS/end17.060808/37.582548m and71.524116/160.127972m. These are diagnostic unaided propagation, not deployable filter performance.

## Units, physics, targets, fairness

sim.py:55-58 converts0.3deg/sqrt(h) to8.72665e-5rad/sqrt(s),0.1m/s/sqrt(h) to0.00166667m/s/sqrt(s). sim.py:208-211 resolves turn-on bias units:30deg/h=1.45444e-4rad/s;5mg=0.04905m/s². They are not degrees/second or5m/s². Bias walks are3deg/h/sqrt(h) and0.05mg/sqrt(s). sim.py:213-214 adds vibration and white sample standard deviations; filters.py:61-71 models that sum at nominal12m/s. Realized speed noise remains an approximation.

Flat one-axis unaided endpoint scales at30/60s: accel turn-on bias22.073/88.290m; gyro turn-on gravity coupling6.421/51.365m; base accel white0.158/0.447m; base gyro white0.944/5.338m. These are independent first-order prior scales, not additive measured causal shares; vibration and bias walk are included separately in flat_unaided_endpoint_priors; that flat approximation omits maneuvers. GNSS stationary marginal H/V RMS with sigma_h1,sigma_v2,mp_sigma.5 is1.581/2.062m. Correlation and zero-initialized multipath alter the finite realization.

Planning targets conditional on sufficient alignment/maneuver excitation: available H~1m,V~1–2m;30s gap H low single digits,V~1m with ground constraints;60s gap H several to low tens of metres,V~1–2m with constraints. These are engineering goals, not established percentile gates. Raw INS cannot support universal sub-metre60s claims. vmax20m/s is a cap; seed900 mean outage speeds10.131/8.954m/s. Sustained20m/s over60s covers1.2km: a demanding but reasonable stress test for this grade, not a guaranteed accuracy requirement. Current half-open last gap[120,180) ends with a180s available fix; its recovery is separately scored and cannot smooth earlier errors.

## End-to-end code examination

- Truth/IMU: sim.py:168-194 uses ENU navigation, FLU body, body-to-nav matrices. geometry.py supplies SO(3) matrices, no quaternion state. Truth inverts the same old-attitude acceleration and second-order position update in filters.py:38-50. Default constant9.81 gravity and omitted Earth rotation match. Optional Earth/Coriolis terms match the fixed local-frame model. No transport rate or ellipsoidal trajectory: scenario limitation. Matched integrators are optimistic, not an established unit bug.
- GNSS: sim.py:218-254 rounds epochs to the IMU grid, uses actual elapsed interval for multipath decay, adds+R*lever and half-open outage masks. filters.py:243-249,407-411 match lever sign/frame and invariant Jacobian. Config enables colored GNSS states through pipeline.py:321-322; exact decoupled Gauss-Markov decay/Q is filters.py:199-205. No new GNSS model bug established.
- InEKF: filters.py:185-211 subtracts body biases and propagates first-order Phi/Q;358-390 implements invariant F/G and left group injection with additive bias states. Joseph covariance/reset at214-240 and392-405 is consistent with selected convention. First-order continuous linearization discretization is an approximation, not newly proved dominant error. Bias observability is maneuver-dependent. No unsupported one-parameter Q/NHC promotion.
- Constraints: filters.py:413-416 body-velocity Jacobian constrains selected lateral/vertical channels; forward speed is not observed by NHC. pipeline.py:503-508 selects NHC at configured cadence. sim.py:170-174 includes small nonzero slip/vertical motion. Motion/ZUPT requires independent stop confirmation at pipeline.py:441-476; wheel/heading aids remain explicitly optional and absent from reference config. Prior separate-wheel results are not relabeled as base IMU+GNSS accuracy.
- Alignment: pipeline.py:159-185,305-318 separates truth-perturbed synthetic warm start from sensor-only startup/refusal. Warm baseline remains conditional on artificial initialization; sensor joint diagonal covariance and forward/small-slip assumptions remain limitations. New causal and quiet-block bugs below were established and corrected.
- Timing/outages/scoring: pipeline.py:434-438 propagates sample k to k+1;734-737 logs estimate/truth at same epoch and IMU origin. GNSS-only comparison uses antenna truth in audit_scheme.py. Scoring>=30s and half-open outages were checked. GNSS-valid masking controls updates; no future correction is applied to past states. No RTS smoother implemented; any future RTS result must be labeled offline post-processing.

## Bugs and corrections

1. Parent startup.py:124 scanned the full quiet recording;128-161 chose leveling using future branch evidence. Exact20s10m/s translation accepts12s, but identical data through12s with future motion after15s accepts16s and changes leveling. reproduction_before.json establishes this. New startup.py:110-137 replays only prefixes through successive valid fixes and freezes first acceptance; both recordings now accept12s with identical state/covariance/info. No threshold relaxed.
2. Initial candidate (rejected by independent review) treated the trailing partial quiet block as a confirmed end. At2Hz/phase-shifted1Hz, constant1m/s² acceleration accepted as static with5.820deg false tilt. Current startup.py:168-192 quiet_prefix_open check requires an actually observed nonquiet complete block before static classification. Parameterized regression covers1Hz,2Hz,offset1Hz; all refuse sustained acceleration.
3. Second candidate (rejected by independent review) could use a newly completed block at16s to backdate alignment to15.5s. Current startup.py:234-238 heading attempt is restricted to the latest fix in the current prefix and recomputes its state. No timestamp relabeling.
4. Preexisting static ambiguity: sustained acceleration ending between blocks could be classified as static after motion onset. Current startup.py:173-192 GNSS quadratic acceleration conflict detector vetoes that assumption when lower1sigma acceleration exceeds the existing0.3m/s² bound. An exact physically matched acceleration-ending15.25s fixture now refuses within20s, avoiding5.820deg false tilt. This is a rejection heuristic, not proof of rest: sparse short intervals, multipath correlation and antenna rotational acceleration remain limits. Steady-moving fallback keeps its existing upper1sigma accel/turn gates. No truth updates, added sensor or gate relaxation.

Full independent FAILs and re-review are preserved in reviews/sequential_startup_1796188967541101850_code.md. Test names identify reproducible fixtures in tests/test_startup.py. Repeated-prefix replay is a bounded batch causal implementation, not a new incremental streaming API; runtime can grow with GNSS rate/deadline and needs optimization before high-rate deployment.

## Paired sensor-only service and navigation

Service means accepted by30s so both navigation arms score the same window. Refused or late starts are not silently assigned RMSE. Per-segment sensor results are in startup_before.json/startup_after.json; exact score comparisons are in validation.json.

|Seed|Accept before s|Accept after s|Service before|Service after|
|---:|---:|---:|---|---|
|900|10.0|10.0|True|True|
|997801|10.0|10.0|True|True|
|997802|10.0|10.0|True|True|
|997803|10.0|10.0|True|True|
|997804|10.0|10.0|True|True|
|997805|52.0|52.0|False|False|
|997806|10.0|10.0|True|True|
|997807|46.0|46.0|False|False|
|997808|10.0|10.0|True|True|

Service 7/9 before and 7/9 after. No random-scenario availability gain is claimed. The future-motion fixture improves16s→12s and obeys suffix invariance. This is startup correctness work with navigation behavior changed in the established causal counterexample; no base accuracy promotion.

## Closed work, residual plan, honest stop

Initial checkout be91691 equals origin/main; only excluded.dsh-prompts dirt. Exposure/antenna already closed at bffc942/c9057f5. Recorded negative trials remain CLOSED. Prior Stage3/v08 artifacts retained. Do not touch docs/target deletions or other project.

MID_AUDIT: proceed next with maneuver-aware pre-gap forward-accel-bias/speed observability on fresh held-outs; use existing optional wheel configuration only as a separately identified sensor scenario. Expand sequential startup service denominators and test reverse motion, slips, correlated-noise static confirmation and full joint initialization covariance. Validate joint uncertainty and independent matched-speed real-field tails beyond existing experiment substitutes. No new DETECTION run or gate change; latest recorded one-shot DETECTION FAIL remains. No external blocker; whole-scheme acceptance is unsupported by this bounded evidence.

Final regression/review and commit are recorded in delivery.json after completion. Reproduce with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. /workspace/venvs/ccgins/bin/python; modules scripts.audit_scheme and scripts.experiment_startup use protocol.json config/seeds, and pytest tests/test_startup.py -q exercises physical/causal regressions.

Final regression:726 passed in120.50s (pytest_final.txt). Independent code review PASS after two corrected FAILs; independent16 physical probes pass.
