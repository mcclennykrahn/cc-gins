# Whole-scheme continuation: heading and independent initialization draws

Candidate `scheme_heading_crossed_1796047067192518125`, parent `4ee87b58b35303972f494721bd602ad96ab83b32`. **MID_AUDIT**, new offline evidence; no online change or accuracy promotion. DETECTION FAIL; confirmed_v08=false.

Read pending_handoff.md and project review.json/completed.md before coding. HEAD matched origin/main; only .dsh-prompts/ untracked. Previous reviewed deliveries and negative trials are closed. No genuinely incomplete implementation was inherited.

## Error budget first

Unmodified configs/example_sim.yaml, duration180s, dt.01s, t_start30s, seed900 plus fresh held-outs176001/176002. Synthetic warm-start init_seed0. IMU-origin posterior at the same logged epoch; half-open gaps[60,90),[120,180). Terminal180s reacquisition is separately identifiable. Baseline measurement started before edits. Before/after all JSON budgets and signed CSV traces are exactly equal (verification.json); values below apply to both, not a claimed improvement.

|Seed|Segment|Before=after H RMSE m|Before=after V RMSE m|H SSE %|
|---|---|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|0.899|
|900|outage_120_180|11.016203|0.640390|98.462|
|900|available|0.886598|0.902407|0.639|
|900|overall|7.019110|0.762560|100.000|
|900|available_30_60|0.989350|1.185786|0.397|
|900|available_90_120|0.767795|0.474157|0.239|
|900|terminal_available|1.386857|0.378029|0.003|
|176001|outage_60_90|8.297824|0.980737|68.852|
|176001|outage_120_180|3.748864|0.403393|28.107|
|176001|available|1.232110|0.381306|3.041|
|176001|overall|4.470715|0.561697|100.000|
|176001|available_30_60|1.266871|0.462141|1.605|
|176001|available_90_120|1.197972|0.278579|1.435|
|176001|terminal_available|0.588070|0.166796|0.001|
|176002|outage_60_90|2.723505|0.953857|25.230|
|176002|outage_120_180|3.244789|0.338323|71.624|
|176002|available|0.679493|0.785464|3.146|
|176002|overall|2.424053|0.688934|100.000|
|176002|available_30_60|0.561621|0.978425|1.073|
|176002|available_90_120|0.780226|0.527754|2.071|
|176002|terminal_available|0.486900|0.194242|0.003|

Seed900: final gap accounts for98.4624% of H SSE, confirming the hypothesis for that seed. Available H0.886598m is consistent with metre-scale aiding. Held-out176001 instead has68.8517% of H SSE in the **30s gap**, whose H RMSE8.297824m exceeds its60s-gap3.748864m. Available1.232110m also rejects a universal <=1m promise. Historical7.173489m overall and28.257610m long-gap maximum were measured at cfad161 in results/cc_scheme_audit/report.md; they are historical, not new baseline observations.

## Directional initialization experiment

Prior heading budget was conditional on init_seed0. This extension crosses the same sensor/trajectory draws with init seeds0/176101/176102, fixed before results. Each scenario shares identical sensors across its three starts; cells are correlated and cannot be pooled as nine independent outage-tail samples. Seeds176001/176002 are new held-outs, not tuning data. Initialization remains perturbed truth, not operational sensor-only alignment.

|Scenario|Init seed|Gap start s|H RMSE m|Along RMSE m|Across RMSE m|Along H energy %|
|---|---|---:|---:|---:|---:|---:|
|900|0|60|1.488475|1.049218|1.055794|49.688|
|900|0|120|11.016203|10.637633|2.863125|93.245|
|900|176101|60|1.556650|1.096362|1.105056|49.605|
|900|176101|120|11.060845|10.683051|2.866130|93.285|
|900|176102|60|1.596361|1.128394|1.129202|49.964|
|900|176102|120|11.103990|10.742344|2.810810|93.592|
|176001|0|60|8.297824|8.278573|0.564901|99.537|
|176001|0|120|3.748864|3.731761|0.357693|99.090|
|176001|176101|60|8.371820|8.356500|0.506241|99.634|
|176001|176101|120|3.642382|3.625940|0.345701|99.099|
|176001|176102|60|7.962104|7.950106|0.436938|99.699|
|176001|176102|120|3.742776|3.727934|0.332993|99.208|
|176002|0|60|2.723505|2.668660|0.543809|96.013|
|176002|0|120|3.244789|3.175346|0.667706|95.766|
|176002|176101|60|3.349800|3.303420|0.555493|97.250|
|176002|176101|120|3.294707|3.227466|0.662232|95.960|
|176002|176102|60|2.972960|2.919975|0.558785|96.467|
|176002|176102|120|3.262010|3.193803|0.663574|95.862|

For these starts, seed900 long-gap along share stays93.245–93.592%; long-gap H spans11.016203–11.103990m. This finding survives the tested initialization changes. Held-outs are also along-dominated, including176001's bad30s gap. This does not supersede prior seed175002's across-dominated result and does not identify bias as the cause. Heading projection is geometric; changing attitude, entry velocity, residual biases and constraints all influence it. Initialization sensitivity is conditional on this small optimistic prior, not a calibrated operational bound. There is no evidence to promote a tiny lateral NHC tweak.

The code reuses heading_budget only after run returns, checks exact truth epoch alignment, and preserves existing segment results. New summary checks energy conservation and epoch counts. Heading is true body-x projected horizontally in ENU, not velocity course. Signed ENU traces and10s H/V bins are persisted for all nine cells; per-segment along/across RMS obeys along²+across²=H².

## GNSS-only and pure INS reference

|Seed|GNSS H/V RMSE m|Pure INS30 H RMS/end m|Pure INS60 H RMS/end m|Mean gap speed30/60 m/s|
|---|---|---|---|---|
|900|1.427352/2.124529|9.458/21.390|42.694/101.889|10.131/8.954|
|176001|1.799839/2.254784|18.810/42.210|67.592/154.736|15.141/8.821|
|176002|1.509761/1.616645|16.036/36.337|24.819/37.736|5.248/11.264|

Pure INS is reset to exact truth at gap entry with unknown raw biases, no aiding; it is a diagnostic, not deployable initialization. GNSS sigma_h1m per axis, sigma_v2m and mp_sigma.5m give stationary radial H1.581139m and V2.061553m; realized values vary with correlated multipath starting at zero. GNSS reference uses antenna p+Rlever; filter uses IMU origin.

Units resolved in ccgins/sim.py:55–58,208–214:30deg/h=0.000145444rad/s;5mg=.04905m/s²; ARW.3deg/sqrt(h)=8.72665e-5rad/sqrt(s), VRW.1m/s/sqrt(h)=.00166667m/s/sqrt(s). One-axis flat unaided endpoint scales at30/60s: accel turn-on bias22.0725/88.29m; gyro-bias gravity coupling6.42063/51.36504m; gyro ARW.944/5.338m; accel VRW.158/.447m. These are prior scales, not additive online RMSE contributions or residual estimated biases. Budget retains full vibration/bias-walk priors.

## Error versus time (seed900 default init)

|Bin start s|H RMSE m|V RMSE m|
|---:|---:|---:|
|30|1.342055|1.468296|
|40|0.793051|1.258551|
|50|0.711617|0.691679|
|60|0.267851|0.674000|
|70|1.581007|0.686247|
|80|2.018749|0.669551|
|90|0.894882|0.503982|
|100|0.774890|0.519091|
|110|0.606019|0.388615|
|120|0.861396|0.440412|
|130|2.152606|0.483711|
|140|3.957423|0.604437|
|150|7.092903|0.753937|
|160|12.994987|0.786166|
|170|22.089013|0.693422|
|180|1.386857|0.378029|

## Current correctness ledger and fairness

No new production bug established; no speculative filter fix is claimed. Historical fixed bugs are documented with original lines in results/cc_scheme_audit/report.md and later reports; they are closed evidence. Current inspected locations:

- Truth/IMU ccgins/sim.py:168–197 and mechanization ccgins/filters.py:33–45 agree on ENU nav, FLU body, body-to-nav rotation matrices, old-attitude force, second-order position. No quaternion path. Default fixed g=[0,0,-9.81], Earth rate omitted consistently; optional Earth/Coriolis is fixed tangent-frame approximation without transport. Inverse-generated IMU closure is not independent continuous-physics validation.
- IMU units/noise sim.py:51–60,208–214 resolve all conversions. Speed-dependent vibration is added to sample standard deviations; filters.py:55–66 approximates at nominal12m/s. This is a calibration limitation across speeds, not newly proved dominant drift bug.
- GNSS sim.py:218–247 validates noise, lever and grid; uses plus Rlever, actual rounded time spacing for multipath, half-open invalidity. filters.py:122–124 predicts the same antenna point. Nominal white measurement R does not represent colored multipath.
- InEKF filters.py:233–255 uses right-invariant navigation and additive body bias states;257–279 manifold injection and reset;282–297 GNSS/body-velocity/physical-position Jacobians;303–318 initial covariance mapping. First-order Phi/Qd at93–103 is a known discretization approximation. No new sign/unit defect proved. Observability requires maneuvers and calibrated joint uncertainty; along drift alone does not prove a bias cause.
- NHC pipeline.py:416–421 adds zero lateral/vertical body-velocity constraints despite small modeled slip sim.py:170–173. It supplies no forward-speed observation. ZUPT and odometry are disabled for this YAML; no invented odometer observations.
- Initial alignment pipeline.py:132–158 perturbs truth R/v/p, sets zero bias mean and declared SI prior. This is a synthetic warm start, not operational alignment. Independent warm-start draws here test only that limited assumption.
- Outage handling pipeline.py:523 gates invalid fixes; IMU/NHC continue. Logging at634–647 is same-epoch posterior,180s terminal fix excluded from final-gap maximum. No smoother exists or is reported. Any RTS would require manifold transitions/cross covariance, separate offline reporting and explicit disclosure of terminal future fix.

At20m/s a60s gap spans1.2km: reasonable online MEMS stress test, unsupported universal sub-metre requirement. YAML vmax20 is a ceiling; actual mean speeds above are lower and variable. Previous matched-speed controls and independent held-out counterexamples remain relevant. Geometry and initial prior sensitivity do not establish field percentile performance.

Provisional engineering aims: available H roughly.7–1.5m/V.2–1.5m;30s H a few metres, with observed8.3m here and larger closed counterexamples;60s H metres to tens of metres. A5–15m typical synthetic aim is not a tail gate. Road-constrained vertical roughly.2–2m is plausible only for these motion assumptions. GNSS-only H~1.6m/V~2.1m. No validated per-segment guarantee.

## Residual plan and status

Whole audit incomplete. Operational sensor-only startup and joint covariance calibration remain open. Next causal work should measure entry forward-speed/accel-bias/heading errors jointly on frozen independent starts and maneuver controls, then justify speed aiding or uncertainty changes using that evidence. Independent matched-speed/grade field outage tails are absent; acquire them before setting a percentile acceptance gate. Do not interpret this nine-cell descriptive grid as field validation. DETECTION remains FAIL and confirmed_v08=false.

Reproduce using OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --seeds 900 176001 176002 --out OUT; and -m scripts.audit_crossed_initialization --seeds 900 176001 176002 --init-seeds 0 176101 176102 --out OUT. Regression/review status is recorded in validation.json and reviews/. No concrete execution blocker; evidence limits prevent claiming audit completion.

Validation:614 passed in98.14s (0:01:38); independent focused86 passed. Independent code and evidence review PASS, including raw-trace recomputation of all9 cells,7 segments and16 bins per cell. See results/cc_scheme_audit/heading_crossed/validation.json and code_review.md/evidence_review.md.
