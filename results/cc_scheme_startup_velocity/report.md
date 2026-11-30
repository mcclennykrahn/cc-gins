# Whole-scheme audit: causal startup velocity decomposition

Candidate `scheme_startup_velocity_1796012531250962079`, parent `75d759d8a074a4307cb6e0f15db354a953aebe4a`. Bounded MID_AUDIT. DETECTION=FAIL; confirmed_v08=false. No production accuracy promotion.

## Measured error budget first

Fresh unmodified configs/example_sim.yaml runs: seed900 and held-outs162001/162002; duration180s, dt.01s, t_start30s. All metrics below are measured in metres. Before/after production segment JSON and signed error CSVs match exactly (paired_verification.json). Half-open outages exclude the valid terminal180s recovery fix; each scored trajectory has1501 epochs. Filter errors refer to the IMU origin at the same logged epoch.

|Seed|Segment|Before H|After H|Before V|After V|H SSE share|
|---|---|---:|---:|---:|---:|---:|
|900|available_30_60|0.989350|0.989350|1.185786|1.185786|0.397%|
|900|outage_60_90|1.488475|1.488475|0.676636|0.676636|0.899%|
|900|available_90_120|0.767795|0.767795|0.474157|0.474157|0.239%|
|900|outage_120_180|11.016203|11.016203|0.640390|0.640390|98.462%|
|900|terminal_available|1.386857|1.386857|0.378029|0.378029|0.003%|
|900|available|0.886598|0.886598|0.902407|0.902407|0.639%|
|900|overall|7.019110|7.019110|0.762560|0.762560|100.000%|
|162001|available_30_60|0.891380|0.891380|0.952436|0.952436|1.392%|
|162001|outage_60_90|6.970370|6.970370|0.530983|0.530983|85.126%|
|162001|available_90_120|1.824662|1.824662|0.300004|0.300004|5.833%|
|162001|outage_120_180|1.476927|1.476927|0.223369|0.223369|7.644%|
|162001|terminal_available|0.869117|0.869117|0.353591|0.353591|0.004%|
|162001|available|1.435201|1.435201|0.705653|0.705653|7.230%|
|162001|overall|3.377488|3.377488|0.525046|0.525046|100.000%|
|162002|available_30_60|0.846393|0.846393|1.539181|1.539181|0.145%|
|162002|outage_60_90|2.450739|2.450739|1.947558|1.947558|1.212%|
|162002|available_90_120|2.207983|2.207983|1.234728|1.234728|0.984%|
|162002|outage_120_180|15.552930|15.552930|0.859532|0.859532|97.659%|
|162002|terminal_available|0.349561|0.349561|0.606284|0.606284|0.000%|
|162002|available|1.670729|1.670729|1.394342|1.394342|1.129%|
|162002|overall|9.950431|9.950431|1.353464|1.353464|100.000%|

Seed900 long gap supplies98.462% of horizontal SSE; H RMSE available/short/long=.886598/1.488475/11.016203m; overall7.019110m, long-gap maximum27.684186m. This confirms the supplied domination hypothesis for seed900. Historical7.173m and ~28m remain historical reports, not reconstructed historical measurements. Held-out162001 is instead short-gap dominated (85.126% SSE); available H1.435/1.671m in these held-outs refutes a universal <=1m expectation. The recovery interval90–120s is worse than30–60s.

### GNSS-only and unaided INS

Config sigma_h1m per axis, sigma_v2m and mp_sigma.5m give stationary antenna-only RMS H=sqrt(2*(1+.25))=1.581m, V=sqrt(4+.25)=2.062m. Multipath starts at zero and remains correlated (tau30s). Measured antenna residuals use truth p+R*lever, not IMU-origin position.

|Seed|GNSS H|GNSS V|INS30s H RMS/end|INS60s H RMS/end|
|---|---:|---:|---:|---:|
|900|1.427352|2.124529|9.458/21.390|42.694/101.889|
|162001|1.659088|1.802341|14.507/32.890|23.740/42.399|
|162002|1.929293|2.157630|1.159/4.198|36.996/100.455|

Bias units are resolved from code: ccgins/sim.py:208 converts30deg/h to1.45444e-4rad/s; :209 converts5mg to.04905m/s². ImuSpec.densities at :51 converts ARW by pi/180/60 and VRW by1/60; samples :210–214 scale white noise by1/sqrt(dt), random walks by sqrt(dt), and add speed-dependent vibration amplitudes. Bias units are not assumed SI.

Flat one-axis unestimated acceleration bias endpoint bT²/2=22.073/88.290m at30/60s; gyro tilt gbT³/6=6.421/51.365m. Including independent white noise, bias walks and20m/s vibration yields horizontal endpoint prior33.082/146.015m (scripts/audit_drift_prior.py:9). These are raw unestimated-bias priors, not aided posterior forecasts. Seed900 exact-entry-truth unaided INS H endpoint21.390/101.889m, V endpoint37.583/160.128m; actual mean gap speeds10.131/8.954m/s. No oracle bias subtraction or aiding is used in this control.

A60s gap at20m/s covers1.2km. It is a reasonable stress test for this MEMS grade, not a sub-metre online specification. Provisional engineering objectives: available H about1–2m (recovery reported separately);30s H a few metres with5m screening objective;60s H order10m with15m screening objective, always reporting maxima and misses. Both held-outs violate at least one outage objective here. Vertical expectations are about2.1m GNSS-only and potentially a few metres online; NHC can help but cannot guarantee1m. These are objectives, not validated percentile gates or changed acceptance thresholds.

## New structural diagnostic: current velocity instead of trailing velocity

The previous diagnostic explicitly used trailing antenna regression as current IMU velocity (scripts/audit_causal_navigation.py:39–42). That is a documented approximation, not a newly discovered production bug. The new script transports the frozen sensor attitude backward with completed gyro intervals, subtracts R_i*lever at each trailing fix, and removes integrated specific-force/gravity displacement before fitting initial velocity; accumulated delta-v then transports velocity to the current epoch. This is justified by the measured startup error, not an NHC-sigma sweep.

For p_i=p_first+v_first*tau_i+dp_i, least squares on p_ant_i-R_i*lever-dp_i returns v_first; output is v_first+dv_now. Uses local ENU/no-Earth, zero estimated biases, the existing presumed stop[0,4.9), forward-course attitude, same selected10s epoch and same uncalibrated diagonal P0. Does not re-estimate yaw or covariance. No truth enters candidate construction; oracle inputs are built only after freezing the candidate.

|Seed|Trailing startup H error m/s|Lever-only H|Transported H|Transported V error|Oracle transport 3D norm|
|---|---:|---:|---:|---:|---:|
|900|3.433539|3.430296|0.723806|-0.014709|3.89e-15|
|162001|3.816936|3.819128|0.192773|-0.363066|5.14e-14|
|162002|3.798874|3.797407|0.029529|-0.933842|3.2e-15|

Oracle transport is a labelled kinematic closure control, not an online result. Lever correction alone changes millimetres/s in this low-rotation startup; acceleration lag dominates horizontal velocity error. Remaining measured tilt, acceleration bias, GNSS noise and shared correlations prevent oracle accuracy. Vertical error remains .934m/s on162002.

### Online diagnostic comparison (separate from production before/after)

|Seed|Segment|Trailing H|Transported H|Trailing V|Transported V|
|---|---|---:|---:|---:|---:|
|900|available|0.837902|0.849295|1.003756|0.957161|
|900|outage_60_90|1.257963|1.271778|0.903592|0.861200|
|900|outage_120_180|11.397953|11.430216|0.734191|0.751695|
|900|overall|7.247628|7.268920|0.884348|0.860774|
|162001|available|1.413113|1.424740|0.645564|0.687491|
|162001|outage_60_90|5.617050|5.244625|0.516881|0.576439|
|162001|outage_120_180|1.642421|1.629456|0.244330|0.248675|
|162001|overall|2.860752|2.715080|0.494094|0.529507|
|162002|available|1.565271|1.563490|1.299210|1.315913|
|162002|outage_60_90|1.628117|1.650374|1.818959|1.900432|
|162002|outage_120_180|18.095066|17.903332|0.862143|0.866121|
|162002|overall|11.506351|11.386372|1.278379|1.309602|

Overall H changes+.021292/-.145671/-.119979m on900/162001/162002, respectively. Improving the initial horizontal velocity by metres/s does not eliminate long-gap drift: posterior attitude/bias observability and covariance remain relevant. Same P0 isolates mean-velocity replacement but is not a calibrated prior for either estimator. Mixed H outcomes, worse held-out vertical scores and only three synthetic drives do not justify promotion. Production filter behavior is unchanged.

## End-to-end correctness reassessment

- Truth/IMU: ccgins/sim.py:1–5 and :174–196 use ENU nav, FLU body, body-to-nav matrices. filters.py:33–45 uses old-attitude specific force, second-order position and SO(3) right attitude increment. No quaternion ordering is involved in this path (geometry.py:52 uses ZYX Euler construction). Zero-noise closure inverts the same mechanization and is not independent real-world validation. Gravity is fixed[0,0,-9.81] by default; configured Earth rotation/Coriolis is internally paired, tangent transport/curvature omitted.
- GNSS: sim.py:218–247 validates rate/noise/lever/windows, adds +R*lever, evolves multipath at rounded epoch spacing; filters.py:122–124 models the same sign/frame. Default R approximates measurement noise as white; colored MP remains a covariance limitation. First MP state zero is deliberate. No newly demonstrated lever sign or epoch bug.
- InEKF: filters.py:233–255 implements right-invariant navigation errors and additive body biases; :257–286 injects SE_2(3), resets covariance, and models antenna Jacobian. :293–318 converts invariant position covariance and initial physical covariance. Body velocity attitude cancellation at :288–291 is intentional. No new Jacobian sign defect confirmed; turn-dependent bias observability remains a structural limitation.
- Noise: filters.py:93–102 has first-order Phi and Qd; :56–66 converts additive sample vibration to nominal12m/s density. This approximates unknown actual speed/noise. Prior polynomial/colored-noise diagnostic studies remain closed evidence; this round does not repeat or promote them.
- Constraints: pipeline.py:371–399 guards optional ZUPT/wheel observations; neither is enabled/provided by this YAML. :419–421 NHC constrains lateral/vertical only; sim.py:169–173 includes nonzero slip/vertical motion. No forward-speed aid exists, and no wheel observations were invented.
- Initial state: pipeline.py:132–158 is truth-perturbed warm start. Sensor-only starts here assume assured initial stop and forward travel; they lack initial bias calibration and joint covariance for shared GNSS/course/attitude/velocity errors. This limits deployment claims.
- Outages/scoring: pipeline.py GNSS-valid gating preserves propagation/NHC. scripts/audit_scheme.py:16–76 uses t>=30s, half-open gaps and separate terminal sample. replay in audit_causal_navigation.py:51–67 omits fixes through startup, preserves original10Hz score grid and uses completed interval samples. Signed saved traces and per10s bins are supplied.
- Smoothing: no RTS pass is in this online path. No offline accuracy claim; any future manifold smoother must log transitions/cross covariance and be reported separately, especially because the last gap has only the terminal recovery fix.

No new production defect was confirmed. The new reversible audit code and independent kinematic/causality tests are the intended changes; a production fix without demonstrated evidence would be speculative. Earlier bug/fix reports and Stage3 evidence are preserved.

## Error versus time (seed900 H RMSE, metres)

|Window|Production|Sensor trailing|Sensor transported|
|---|---:|---:|---:|
|30–40|1.342055|1.238135|1.282220|
|40–50|0.793051|0.672903|0.682710|
|50–60|0.711617|0.617593|0.613139|
|60–70|0.267851|0.604399|0.640405|
|70–80|1.581007|1.721552|1.776720|
|80–90|2.018749|1.190955|1.133756|
|90–100|0.894882|0.921075|0.915618|
|100–110|0.774890|0.785065|0.788022|
|110–120|0.606019|0.608302|0.610057|
|120–130|0.861396|0.859792|0.857189|
|130–140|2.152606|2.269447|2.262349|
|140–150|3.957423|4.231556|4.225449|
|150–160|7.092903|7.533761|7.535965|
|160–170|12.994987|13.566747|13.593635|
|170–180|22.089013|22.690750|22.773097|
|terminal180|1.386857|1.325191|1.319162|

## Verification and residual plan

Full regression:521 passed in99.42s; focused independent variable-acceleration/rotation/lever/causality/invalid-payload tests:7 passed. Independent code, evidence and final report review PASS: /workspace/ccgins-v08/reviews/startup_velocity_1796012531250962079.md. Reviewer independently ran10 focused tests, checked an analytic rotating-lever trajectory, recomputed saved trace metrics and verified all reported table values. Production budget JSON and signed traces match before/after on all three seeds. No tuning after inspecting held-out results.

Reproduce with OPENBLAS_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --out <before-or-after> --seeds 900 162001 162002; python -m scripts.audit_startup_velocity --out <experiment> --seeds 900 162001 162002; python -m pytest -q. The system Python and lab venv lack dependencies; the existing accuracy venv is used.

Residual work: independently estimate/calibrate initial biases and joint initial covariance (including temporally correlated GNSS and tilt/velocity correlations) on validation drives, freeze protocols, then test larger held-out sensor-only-start ensembles. Evaluate matched outage-entry maneuvers, recovery tails and real recordings before operational targets. Optional RTS stays a separate offline metric. Concrete evidence limitation: three synthetic traces with assumed stop and shared warm-start prior cannot establish field outage tails. No execution blocker. This round closes the velocity-lag decomposition, not the whole operational scheme audit. DETECTION gate unchanged, FAIL; confirmed_v08=false.
