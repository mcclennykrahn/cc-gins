# Joint noise controls: whole-scheme audit continuation

Status: MID_AUDIT; candidate scheme_joint_noise_controls; new_work=true. Baseline affd196 is reviewed/pushed. Only pre-existing .dsh-prompts is untracked. No unreviewed production work inherited. DETECTION remains FAIL; confirmed_v08=false.

Error budget was measured before coding, using unchanged configs/example_sim.yaml, 180 s, seed900 and fresh held-out135001/135002, t_start30s. Seed900 H available/30s/60s=0.886598/1.488475/11.016203m; overall7.019110m, long outage98.462% horizontal SSE. Historical7.173m/28m claims are prior evidence, not freshly measured baseline values.

Fresh held-outs expose a scenario limitation: seed135001 short-gap H RMSE11.204389m, seed1350027.828490m. A universal 1–5m short-gap target is unsupported. No NHC-sigma tweak or production filter change is justified by these results alone.

Frozen experiment: eight independent drives135001–135008 with init_seed=seed+200000, four paired arms: native multipath or zero multipath; fixed12m/s nominal Q or pre-propagation estimated body-forward-speed Q. White GNSS draws, outage timing, IMU, trajectory, alignment draw, measurement R and NHC remain matched. Removing multipath is a changed-scenario diagnostic, never a deployable receiver correction. Prior-state Q ignores speed uncertainty. Joint and block NEES use full invariant-state coordinates and checkpoints30/59.9/89.9/119.9/179.9s. Do not pool repeated checkpoints as independent samples. All arms are online forward passes, no smoothing. The experiment is complete; independent reviews are recorded below.

## Default before/after: same inputs, no navigation change

Before and after budgets and signed CSVs match byte for byte; SHA256 in validation.json. These runs use native init_seed=0, distinct from the independently seeded calibration experiment below. Errors use IMU origin at identical logged epochs; outages half-open, terminal180s posterior separate.

|Seed|Segment|Before=after H RMSE m|V RMSE m|H max m|H SSE %|
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|overall|7.019110|0.762560|27.684186|100.000|
|900|available_30_60|0.989350|1.185786|1.749826|0.397|
|900|available_90_120|0.767795|0.474157|1.185119|0.239|
|900|terminal_available|1.386857|0.378029|1.386857|0.003|
|135001|outage_60_90|11.204389|0.604694|22.930637|97.183|
|135001|outage_120_180|1.112017|0.399580|2.390632|1.915|
|135001|available|0.762689|0.461484|1.956936|0.902|
|135001|overall|5.081156|0.471357|22.930637|100.000|
|135001|available_30_60|0.705835|0.344110|1.956936|0.386|
|135001|available_90_120|0.816331|0.554839|1.460647|0.516|
|135001|terminal_available|0.467245|0.340446|0.467245|0.001|
|135002|outage_60_90|7.828490|0.687442|16.174475|87.101|
|135002|outage_120_180|1.996160|0.212370|3.508990|11.326|
|135002|available|0.743305|1.343109|1.760782|1.573|
|135002|overall|3.750054|0.913662|16.174475|100.000|
|135002|available_30_60|0.625610|1.866660|1.280306|0.556|
|135002|available_90_120|0.845458|0.359611|1.760782|1.016|
|135002|terminal_available|0.444914|0.216075|0.444914|0.001|

## GNSS and pure INS references

GNSS-only is measured antenna error including multipath. Pure INS starts from exact truth at each outage and propagates raw biased IMU without aiding; it is neither an operational mode nor an additive allocation of filter error.

|Seed|GNSS H/V RMS m|30s INS H RMS/end, V end m|60s INS H RMS/end, V end m|
|---:|---|---|---|
|900|1.427/2.125|9.458 / 21.390 / 37.583|42.694 / 101.889 / 160.128|
|135001|1.687/1.951|10.931 / 25.679 / 0.251|11.882 / 24.771 / 4.401|
|135002|1.475/2.178|1.480 / 3.734 / 13.153|18.257 / 50.329 / 28.376|

Analytical one-axis endpoint scales (30/60s), not aided-filter predictions: accel turn-on bias22.073/88.290m; gyro turn-on gravity coupling6.421/51.365m; VRW0.158/0.447m; ARW0.944/5.338m. Code resolves gyro bias30deg/h =1.45444e-4rad/s (ccgins/sim.py:208), accel bias5mg =0.04905m/s² (sim.py:209), ARW0.3deg/√h =8.72665e-5rad/√s and VRW0.1m/s/√h =0.00166667m/s/√s (sim.py:46-57). Additional bias walks and speed vibration are defaults at sim.py:36-39,210-214. GNSS sigma_h1m is per axis; sigma_v2m; mp_sigma0.5m. Stationary GNSS radial H scale1.581m, V2.062m; MP starts at zero so finite-track values differ.

## End-to-end audit and bug status

No new production bug was established in this continuation. Previous fixes are closed evidence, not re-promoted changes: noise-density/dt conversion and outage t_start fixes are documented with original and corrected source lines in results/cc_scheme_audit/report.md; post-injection covariance reset in covariance_reset/report.md; epoch-contract fixes in imu_timestamp_contract/report.md. The new code adds a controlled structural experiment, not a filter correction.

* Simulator truth and IMU: ccgins/sim.py:164-197 inverts ccgins/filters.py:33-46, using old-attitude force, velocity/second-order position, then attitude propagation. ENU navigation, FLU body, body-to-nav matrices; no quaternion on this simulation path. Gravity -9.81 Up. Optional fixed Earth rotation and Coriolis are paired in synthesis/mechanization; transport neglected. Inverting the same integrator verifies internal consistency, not continuous-time physical fidelity.
* GNSS: sim.py:218-254 and filters.py:282-286 agree on +R*lever from IMU to antenna. Grid timestamps index truth, multipath follows actual rounded sample spacing, invalid outage fixes skipped at pipeline.py:482-484. Reported R is white-only (pipeline.py:241), so colored MP remains a known approximation. No sign/frame defect found.
* InEKF: filters.py:93-120,233-297 uses right-invariant error, additive body biases, first-order Phi and Qd, Joseph update and finite injection covariance reset. make_filter at303-319 maps initial physical covariance into invariant coordinates. The new experiment uses Log(X_true X_est^-1), not raw ENU position residual against invariant covariance. Finite-step truncation and speed/MP/model mismatch remain calibration candidates, not proven new equation defects.
* Constraints: pipeline.py:378 onward applies NHC at configured cadence; sim.py:171-173 includes nonzero slip/vertical body motion. NHC is approximate and cannot replace forward-speed aiding. ZUPT/odometry are off in example config. Causal ZUPT uses only completed IMU samples and stop assurance at pipeline.py:328-349; wheel geometry/lever handling at ccgins/zupt.py:207-227. No new motion sensor introduced.
* Initialization/observability: pipeline.py:132-158 truth-relative warm start is a scenario limitation; no operational cold-start claim. Heading and bias observability depend on maneuvers and speed; NHC alone does not guarantee them. Fresh independently drawn initial errors in control experiment do not remove truth-relative initialization.
* Outages/logging/smoothing: pipeline.py:321-325 propagates interval[k] to epoch[k+1], then GNSS updates. Logs593-606 score the IMU origin after same-epoch updates. [60,90) and [120,180) are disjoint; terminal180s is GNSS available and cannot improve past outputs. No RTS smoother or backward metric exists in this delivery.

## Scenario fairness and revised targets

A60s outage at20m/s spans1.2km: appropriate stress testing, not a submeter online guarantee for this grade. Example vmax20 is a ceiling, not a constant speed. Per-outage actual mean speed is recorded with pure INS references in budget.json. Available H roughly1m is plausible and reproduced here, not guaranteed. GNSS-only planning H~1.6m/V~2.1m including MP. Existing few-drive 30s target1–5m is refuted by these fresh native-init runs (7.83–11.20m); use roughly1–12m for observed short-gap RMS planning and allow observed peaks~23m, without treating this as an acceptance bound. Seed90060s H RMS11.02m/peak27.68m is consistent with provisional5–15m RMS and10–40m peak planning, but no all-drive tail guarantee exists. Warm-start NHC-aided vertical submeter-to~2m performance is scenario-specific. Tighter goals need evidence for forward-speed aiding, improved IMU/bias calibration or stronger excitation; offline smoothing would be reported separately.

## New controlled joint calibration evidence

Eight drives, fresh trajectory/IMU/GNSS seeds135001–135008; initial alignment draw seed+200000. Full signed invariant errors and15x15 covariances in controls/controls.json; physical error time histories and scheduled speeds in trace_*.npz. Ideal-Gaussian interval for joint mean NEES/dim with8 independent15-state samples: [0.7631,1.2684]. This reference is descriptive under model mismatch. Blocks are marginal NEES; cross-block correlations are retained in joint NEES.

|MP/Q arm|Epoch s|Joint /15|Att /3|Vel coord /3|Pos coord /3|Gyro bias /3|Accel bias /3|Joint95% coverage|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|native_mp/fixed12|30.0|1.196|0.493|0.136|1.686|0.624|0.657|0.875|
|native_mp/fixed12|59.9|1.066|0.613|0.786|1.508|1.073|0.546|0.875|
|native_mp/fixed12|89.9|0.775|0.879|0.570|1.218|1.090|0.550|1.000|
|native_mp/fixed12|119.9|1.233|1.185|0.374|1.756|1.185|0.963|0.750|
|native_mp/fixed12|179.9|1.169|1.062|0.972|1.499|1.119|1.364|0.875|
|native_mp/prior_state|30.0|1.260|0.519|0.156|1.714|0.780|0.528|0.750|
|native_mp/prior_state|59.9|1.084|0.651|0.861|1.385|1.127|0.571|0.875|
|native_mp/prior_state|89.9|0.858|0.936|0.503|1.105|1.101|0.584|1.000|
|native_mp/prior_state|119.9|1.437|1.362|0.573|1.672|1.166|1.368|0.750|
|native_mp/prior_state|179.9|1.246|1.156|0.829|1.441|1.006|1.584|0.875|
|zero_mp/fixed12|30.0|0.803|0.410|0.164|0.937|0.596|0.527|0.875|
|zero_mp/fixed12|59.9|0.770|0.721|0.716|0.973|1.011|0.511|1.000|
|zero_mp/fixed12|89.9|0.670|0.991|0.481|0.967|1.006|0.561|1.000|
|zero_mp/fixed12|119.9|0.715|0.910|0.286|0.897|0.856|0.770|1.000|
|zero_mp/fixed12|179.9|0.958|0.826|0.943|0.958|0.855|1.388|1.000|
|zero_mp/prior_state|30.0|0.840|0.440|0.194|0.966|0.754|0.416|1.000|
|zero_mp/prior_state|59.9|0.792|0.783|0.741|0.918|1.043|0.522|1.000|
|zero_mp/prior_state|89.9|0.769|1.043|0.434|0.908|1.018|0.629|1.000|
|zero_mp/prior_state|119.9|0.916|1.053|0.454|0.941|0.829|1.175|0.875|
|zero_mp/prior_state|179.9|1.033|0.918|0.813|0.952|0.747|1.617|1.000|

Interpretation: at119.9s, native MP/fixed joint1.233 rises to1.437 with prior-state Q (coverage6/8 in both); zero-MP/fixed is0.715 with8/8 coverage. Position-coordinate marginal1.756 becomes0.897 with MP removed. Colored MP materially affects joint calibration in this paired sample; it does not prove it is the only cause or justify blindly inflating R. Speed-Q does not consistently correct joint confidence. Different drives/checkpoints and state blocks disagree. Existing8-drive sample133001–133008 at119.9s had1.799 (joint_consistency/report.md); these new data are not a remeasurement of that same ensemble.

## Paired structural experiment per-segment accuracy

Every row shows H/V RMSE m, independent alignment draws. Compare fixed12 to prior_state WITHIN an MP arm for a Q experiment; comparing MP arms changes the scenario. Neither is the default before/after above. Entire per-segment summaries, peaks and SSE fractions retained in controls.json.

|Seed|MP arm|Q|Available H/V|30s H/V|60s H/V|Overall H/V|
|---:|---|---|---|---|---|---|
|135001|native_mp|fixed12|0.763/0.442|11.855/0.594|1.116/0.393|5.368/0.459|
|135001|native_mp|prior_state|0.786/0.470|7.531/0.649|1.135/0.404|3.478/0.488|
|135001|zero_mp|fixed12|0.607/0.280|10.171/0.203|1.074/0.110|4.613/0.211|
|135001|zero_mp|prior_state|0.619/0.314|5.550/0.255|1.053/0.127|2.599/0.243|
|135002|native_mp|fixed12|0.737/1.298|7.740/0.643|1.983/0.209|3.710/0.880|
|135002|native_mp|prior_state|0.736/1.262|8.867/0.529|2.822/0.234|4.372/0.846|
|135002|zero_mp|fixed12|0.621/0.710|8.015/1.446|1.462/0.158|3.721/0.794|
|135002|zero_mp|prior_state|0.620/0.704|9.485/1.639|2.600/0.173|4.565/0.864|
|135003|native_mp|fixed12|1.179/0.371|3.083/0.666|3.075/0.325|2.497/0.431|
|135003|native_mp|prior_state|1.154/0.370|3.077/0.669|2.807/0.316|2.361/0.429|
|135003|zero_mp|fixed12|0.767/0.312|2.697/0.502|2.521/0.231|2.057/0.333|
|135003|zero_mp|prior_state|0.759/0.311|2.742/0.515|2.223/0.233|1.926/0.337|
|135004|native_mp|fixed12|0.733/0.420|1.194/0.528|3.054/0.249|2.057/0.388|
|135004|native_mp|prior_state|0.773/0.488|0.324/0.622|2.693/0.188|1.777/0.432|
|135004|zero_mp|fixed12|0.711/0.652|1.129/0.793|1.804/0.530|1.326/0.639|
|135004|zero_mp|prior_state|0.716/0.686|1.317/0.844|1.320/0.448|1.117/0.641|
|135005|native_mp|fixed12|0.775/0.730|1.239/0.368|0.841/0.254|0.911/0.516|
|135005|native_mp|prior_state|0.756/0.721|1.399/0.337|0.891/0.275|0.968/0.511|
|135005|zero_mp|fixed12|0.634/0.299|1.231/0.081|0.624/0.162|0.787/0.218|
|135005|zero_mp|prior_state|0.637/0.289|1.454/0.051|0.903/0.176|0.954/0.215|
|135006|native_mp|fixed12|0.787/0.325|4.254/0.154|3.620/0.965|3.017/0.648|
|135006|native_mp|prior_state|0.759/0.223|4.919/0.149|3.482/0.701|3.149/0.470|
|135006|zero_mp|fixed12|0.588/0.319|4.049/0.109|3.119/0.898|2.703/0.605|
|135006|zero_mp|prior_state|0.560/0.207|6.160/0.120|3.011/0.642|3.367/0.430|
|135007|native_mp|fixed12|0.798/0.598|3.102/0.246|2.737/0.130|2.274/0.402|
|135007|native_mp|prior_state|0.792/0.566|2.755/0.240|2.279/0.110|1.961/0.380|
|135007|zero_mp|fixed12|0.688/0.476|2.230/0.169|2.413/0.128|1.874/0.321|
|135007|zero_mp|prior_state|0.687/0.455|2.098/0.175|1.759/0.098|1.518/0.305|
|135008|native_mp|fixed12|0.868/0.555|6.003/0.330|4.035/0.910|3.743/0.690|
|135008|native_mp|prior_state|0.834/0.527|3.689/0.298|3.916/0.747|3.021/0.593|
|135008|zero_mp|fixed12|0.661/0.308|2.434/0.173|3.366/0.422|2.427/0.339|
|135008|zero_mp|prior_state|0.650/0.300|0.971/0.156|3.213/0.381|2.118/0.315|

Arithmetic mean of drive-specific H RMSE (not pooled epoch RMSE):

|MP arm|Segment|Fixed12 m|Prior-state m|Drives worsened /8|Worst RMSE ratio|
|---|---|---:|---:|---:|---:|
|native_mp|available|0.830040|0.823823|2|1.054|
|native_mp|outage_60_90|4.808660|4.070099|3|1.156|
|native_mp|outage_120_180|2.557660|2.503245|3|1.423|
|native_mp|overall|2.947219|2.636002|3|1.179|
|zero_mp|available|0.659771|0.656185|3|1.020|
|zero_mp|outage_60_90|3.994331|3.722198|5|1.521|
|zero_mp|outage_120_180|2.048024|2.010224|2|1.778|
|zero_mp|overall|2.438428|2.270466|3|1.246|

Decision: NOT_PROMOTED. Native MP prior-state Q improves average overall H RMS2.947→2.636m but worsens3/8 overall drives and3/8 long gaps (worst ratio1.423). Joint calibration at119.9s worsens. No production filter/config changed; no accuracy gain claimed for default. Zero-MP is diagnostic only. No new implementation bug established, so no speculative equation fix made.

## Validation, review and residual plan

Full regression448 passed in113.15s; focused independent review6 passed in1.88s. Independent code review PASS in reviews/joint_noise_controls_code.json. Independent evidence review PASS in reviews/joint_noise_controls_evidence.json; all saved tables and joint NEES recomputed. Baseline affd196; delivery commit recorded in review.json and completed.md (avoids self-referential hash in committed report). Only intended scripts/test/short report are committed; raw trace arrays remain external stage artifacts.

MID_AUDIT: the new bounded control experiment is complete; whole scheme remains incomplete. No external blocker; stopping at evidence limits for structural promotion. Next work: (1) causal colored-GNSS nuisance-state model with validated initialization/correlation treatment, evaluated on separate drives and multiple block/checkpoint metrics; compare against unchanged fixed-Q and retain nominal white R; (2) operational sensor-only alignment with explicit stop/forward-motion assumptions, refusal/uptime and covariance validation; (3) disjoint outage-tail and DETECTION regression after a justified structural change. Do not tune to these8 drives or certify the revised planning ranges as tail gates. No RTS, no V0.8 claim. DETECTION FAIL; confirmed_v08=false.

Reproduce from repo root (with project dependencies installed):

```sh
OPENBLAS_NUM_THREADS=1 PYTHONPATH=. /tmp/ccgins-accuracy-venv/bin/python scripts/audit_scheme.py --out OUTPUT/default --seeds 900 135001 135002
OPENBLAS_NUM_THREADS=1 PYTHONPATH=. /tmp/ccgins-accuracy-venv/bin/python scripts/audit_joint_noise_controls.py --out OUTPUT/controls --seeds 135001 135002 135003 135004 135005 135006 135007 135008
OPENBLAS_NUM_THREADS=1 PYTHONPATH=. /tmp/ccgins-accuracy-venv/bin/python -m pytest -q
```
