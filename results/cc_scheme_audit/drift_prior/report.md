# Unaided drift prior and fresh whole-scheme budget (mid-audit)

Candidate scheme_drift_prior; parent 25ba05c296a19c9bcc80d02cd91175155e2f9716. New analytical diagnostic only; no production filter change and no accuracy gain claimed. DETECTION FAIL; confirmed_v08=false. Whole audit remains incomplete.

## Measured budget FIRST

Fresh before/after configs/example_sim.yaml, duration180s, t_start30s, seed900 and new held-outs138001/138002, init_seed0. Existing budget fields equal exactly, signed error CSVs byte-identical (validation.json). Metrics at IMU origin and same logged epoch. Half-open outages60–90 and120–180; 180s is one separately identified GNSS-corrected available epoch. No smoother used.

|Seed|Segment|Before H m|After H m|Before V m|After V m|H peak m|H SSE %|
|---|---|---:|---:|---:|---:|---:|---:|
|900|available_30_60|0.989350|0.989350|1.185786|1.185786|1.749826|0.3971|
|900|outage_60_90|1.488475|1.488475|0.676636|0.676636|2.518832|0.8988|
|900|available_90_120|0.767795|0.767795|0.474157|0.474157|1.185119|0.2391|
|900|outage_120_180|11.016203|11.016203|0.640390|0.640390|27.684186|98.4624|
|900|terminal_available|1.386857|1.386857|0.378029|0.378029|1.386857|0.0026|
|900|available|0.886598|0.886598|0.902407|0.902407|1.749826|0.6388|
|900|overall|7.019110|7.019110|0.762560|0.762560|27.684186|100.0000|
|138001|available_30_60|0.576822|0.576822|0.499471|0.499471|1.042792|0.1855|
|138001|outage_60_90|0.951506|0.951506|0.412404|0.412404|1.947835|0.5047|
|138001|available_90_120|0.855211|0.855211|0.348122|0.348122|1.273637|0.4077|
|138001|outage_120_180|9.418528|9.418528|0.526588|0.526588|20.068468|98.8953|
|138001|terminal_available|1.929890|1.929890|0.482470|0.482470|1.929890|0.0069|
|138001|available|0.733053|0.733053|0.430592|0.430592|1.929890|0.6001|
|138001|overall|5.987983|5.987983|0.468054|0.468054|20.068468|100.0000|
|138002|available_30_60|0.785235|0.785235|0.441865|0.441865|1.335028|0.0601|
|138002|outage_60_90|2.375351|2.375351|0.463384|0.463384|4.781471|0.5500|
|138002|available_90_120|1.665824|1.665824|0.101092|0.101092|2.867366|0.2705|
|138002|outage_120_180|22.548448|22.548448|0.847386|0.847386|53.660101|99.1188|
|138002|terminal_available|1.345973|1.345973|0.305721|0.305721|1.345973|0.0006|
|138002|available|1.302296|1.302296|0.320495|0.320495|2.867366|0.3312|
|138002|overall|14.319367|14.319367|0.609162|0.609162|53.660101|100.0000|

Seed900 long gap dominates (98.462% H SSE), confirming the stated hypothesis for this seed. Current overall7.019110m and peak27.684186m are distinct from the historical7.173m/~28m baseline. Available H is below1m for900/138001 but1.302m for138002: <=1m is plausible, not a universal requirement. Ten-second bins and full signed histories are in before/after evidence.

## GNSS and pure INS measured controls

|Seed|GNSS H/V RMS|Gap|Mean speed|Pure INS H RMS|Pure INS H endpoint|Pure INS V endpoint|
|---|---|---|---:|---:|---:|---:|
|900|1.4274/2.1245|30s|10.131|9.458|21.390|37.583|
|900|1.4274/2.1245|60s|8.954|42.694|101.889|160.128|
|138001|1.4677/1.7066|30s|6.701|25.045|49.508|5.255|
|138001|1.4677/1.7066|60s|11.104|107.614|240.897|29.137|
|138002|1.6839/1.8180|30s|10.883|4.677|10.365|32.385|
|138002|1.6839/1.8180|60s|14.150|22.983|56.616|116.032|

GNSS residuals use the true antenna p+Rlever including multipath; pure INS restarts from exact truth at each outage with raw biases/no aiding and uses complete100Hz intervals through90/180s. It is not an online initialization or the NHC filter. GNSS nominal1m is per axis; stationary radial H sqrt(2*(1+.25))=1.581m, V sqrt(4+.25)=2.062m. MP begins at zero, so finite-track results differ.

## Reproducible analytical endpoint prior

New scripts/audit_drift_prior.py:7–40 and audit_scheme.py integration include all six independent IMU terms, including gyro bias random walk missing from the original hand-calculated table. No demonstrated new production defect. This closes a reproducibility/detail gap, not covariance calibration. Kernels are integrated independently in tests/test_drift_prior_audit.py. Numbers are continuous flat constant-attitude, one horizontal axis, zero initial navigation error, unestimated turn-on biases and zero bias-RW state at entry. Maneuvers, finite-step effects, initial navigation errors, accumulated pre-entry RW, and yaw/speed coupling are excluded. Mean-speed evaluation is a constant-speed approximation, not integration over actual varying speed. Horizontal aggregate assumes two equal independent axes; neither component fractions nor aggregate predict aided-filter drift.

|Source (one-axis endpoint std m), constant20m/s|30s|60s|
|---|---:|---:|
|accel_turn_on|22.072500|88.290000|
|gyro_turn_on|6.420630|51.365040|
|accel_white|3.952847|11.180340|
|gyro_white|1.698545|9.608421|
|accel_bias_walk|0.540664|3.058455|
|gyro_bias_walk|0.022153|0.250636|
|Horizontal aggregate RMS (two axes)|33.082400|146.015274|

Vibration is part of the same Gaussian draw as base white noise in sim.py:212–214: sample standard deviations add, not variances. At20m/s/dt.01 effective acceleration density=.0416667m/s/sqrt(s), versus base.0016667 (25x); gyro density=.000157080rad/sqrt(s), versus base.0000872665 (1.8x). The report uses spec.densities, not guessed units. Raw turn-on priors should never be substituted for post-GNSS residual biases.

## End-to-end correctness and remaining limitations (current lines)

- Truth and IMU: sim.py:113–199 generate ENU/FLU body-to-nav rotation matrices, invert old-attitude acceleration and second-order position mechanization filters.py:33–45. No quaternion ordering in this path. sim.py:208–214 converts gyro bias30deg/h to30*pi/180/3600rad/s and accel bias5mg to.04905m/s². ARW/VRW at sim.py:55–63 divide by60; gyro RW3deg/h/sqrt(h) and accel RW.05mg/sqrt(s) are active defaults. No new conversion bug found.

- Gravity/Earth: sim.py:18 and180–193 match filters.py:21–45; default constant-9.81 ENU gravity/no Earth rotation. Optional fixed-tangent Earth/Coriolis consistent in truth and filter, lacks transport and full geodetic model. Matching discrete synthesis makes no-noise closure an internal check, not external physical validation.

- GNSS: sim.py:218–254 uses +Rlever in FLU, same sign as filters.py:122–125. Actual grid period drives MP; outages mask half-open windows. MP temporal correlation is absent from native white measurement R. Existing experimental multipath diagnostic was not promoted because held-out accuracy worsened. This is an unresolved model approximation, not a newly discovered sign bug.

- InEKF: filters.py:233–299 includes gravity, bias, right-invariant velocity/position cross terms and invariant GNSS/body-velocity Jacobians. Propagation filters.py:93–102 remains first-order Phi/Q; finite-correction covariance reset now exists at115–117/267–281 (original report predates this fix). Prior discretization and multipath diagnostics remain closed negative evidence; no repeated tuning here. No direct NHC attitude column is consistent with invariant cancellation.

- NHC/ZUPT: pipeline.py:380–459 uses lateral/vertical body velocity; default10Hz/.1m/s; synthetic slip at sim.py:170–174 makes NHC approximate. ZUPT default disabled (pipeline.py:85); causal stop gating338–349. No forward-speed measurement in this YAML. No odometer or NHC sigma change justified by this round.

- Initialization: pipeline.py:132–160/237 truth-perturbed synthetic warm start, covariance includes bias states but means start zero. It is not operational causal alignment. Maneuvers affect bias observability; prior diagnostics do not prove uniformly observable heading/forward drift. This remains a structural limitation.

- Timing/outages: pipeline.py:315–326 propagates IMU[k] to truth[k+1],484 skips invalid GNSS,598–603 logs same-epoch estimate/truth after updates. Epoch validation187–214 prevents silently misaligned inputs. Metrics t_start30 and identical origin scoring verified by audit_scheme. Last outage sample179.9s precedes corrected180s. No RTS smoothing; terminal gap has only one future endpoint fix, so offline gains require a separate metric.

No new production bug proven in this bounded round; no unjustified structural change promoted. Historical fixed bugs and line citations are preserved in results/cc_scheme_audit/report.md and later focused reports; their old line numbers are historical, not current.

## Fairness and realistic targets

At20m/s,60s covers1.2km: valid stress test, unrealistic universal sub-metre online target with these biases, vibration and NHC alone. Actual speeds are reported above. GNSS-only expectation H~1.6m/V~2.1m; available-filter H~.7–1.7m is a provisional operating range (sub-metre often possible), not a gate. Fresh measured30s H RMS.95–2.38m suggests1–5m is a useful development target, not a tail guarantee. Fresh60s H RMS9.42–22.55m and peaks20.07–53.66m invalidate treating the previous5–15m/10–40m ranges as bounds. A pragmatic initial60s development target is H RMS<=25m and peak<=60m on these three seeds only; robust held-out acceptance requires a larger predeclared ensemble. Vertical NHC-aided measured RMS.10–1.19m by scored interval supports provisional.2–2m targets, conditional on vehicle constraints, not pure INS.

## Residual plan / honest stop

1. Build and validate causal alignment without truth warm starts; compare independent initialization seeds and maneuver classes.

2. Jointly calibrate causal speed noise and colored GNSS using predeclared independent drives and coverage/accuracy criteria. Do not tune one NHC sigma or promote improved nominal NEES with worse held-out drift.

3. Expand tail estimates before setting gates; investigate seed138002 long-gap shape with signed histories and bias/attitude logs before attributing a new bug. Optional manifold RTS requires transition/cross-covariance logging and separately labelled offline scores.

4. DETECTION remains independently open; confirmed_v08=false. This round does not close the whole scheme audit. Independent review/regression and commit status are recorded alongside this report.

Validation: full regression **460 passed in100.73s**; focused drift-prior/scoring tests51 passed. Existing navigation/error-budget parity is exact on all three seeds. Independent code review PASS; evidence review and final commit recorded in delivery.json.
