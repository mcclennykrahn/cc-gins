# Whole-scheme audit: measured straight-road speed controls

Candidate `scheme_cruise_1796042788479564376`; parent `2054739`. New work, structured MID_AUDIT. No production change or accuracy promotion. DETECTION=FAIL; confirmed_v08=false.

Read handoff and project manifest first. HEAD=origin/main; only .dsh-prompts untracked. Previous deliveries and negative trials are CLOSED; no inherited unfinished implementation found. This round addresses a residual scenario-fairness question with a new bounded experiment. No other repo or shared driver state changed.

## Measured error budget FIRST

Fresh baseline uses unmodified configs/example_sim.yaml, seed900 and new held-outs174001/174002; duration180s, dt.01s, t_start30s. Outages [60,90), [120,180); terminal180s is separately available. Online errors are at IMU origin and matched logged epochs. GNSS-only errors are at the antenna p+R*lever. Numbers are metres; no interpolation through missing GNSS.

|Seed|Segment|H RMSE|V RMSE|H maximum|H SSE share %|
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|overall|7.019110|0.762560|27.684186|100.000|
|900|available_30_60|0.989350|1.185786|1.749826|0.397|
|900|available_90_120|0.767795|0.474157|1.185119|0.239|
|900|terminal_available|1.386857|0.378029|1.386857|0.003|
|174001|outage_60_90|2.600949|0.385771|5.429222|12.740|
|174001|outage_120_180|4.761924|0.095120|12.903244|85.406|
|174001|available|0.701061|0.246421|2.236003|1.854|
|174001|overall|3.257791|0.240155|12.903244|100.000|
|174001|available_30_60|0.451092|0.321759|0.889562|0.383|
|174001|available_90_120|0.874335|0.134609|1.659076|1.440|
|174001|terminal_available|2.236003|0.014641|2.236003|0.031|
|174002|outage_60_90|1.123354|0.626508|3.176005|1.534|
|174002|outage_120_180|6.281127|0.750458|12.668335|95.926|
|174002|available|1.021237|0.539830|3.219387|2.540|
|174002|overall|4.054665|0.648273|12.668335|100.000|
|174002|available_30_60|1.031527|0.329180|1.775358|1.294|
|174002|available_90_120|1.011440|0.688026|3.219387|1.244|
|174002|terminal_available|0.825017|0.787193|0.825017|0.003|

Seed900 long-gap dominance is confirmed (98.462% H SSE), with available H=.886598m. A universal <=1m available ceiling is refuted by174002. Current parent overall7.019110m is the before/after comparison; supplied historical7.173m and ~28m are historical reports only, not newly reconstructed baseline metrics. Ten-second error budgets are in baseline/budget.json and controls/metrics.json; signed traces are retained.

|Seed|GNSS-only H/V|Raw INS30 H RMS/end|Raw INS60 H RMS/end|Outage mean speeds30/60 m/s|
|---:|---|---|---|---|
|900|1.427352/2.124529|9.458108/21.390072|42.694049/101.888813|10.131/8.954|
|174001|1.296923/2.112576|6.000578/12.534085|24.091019/46.495976|13.133/3.322|
|174002|1.469175/1.782344|7.869284/17.212375|34.823733/86.382900|9.255/10.011|

INS diagnostic starts each gap at exact truth R/v/p, retains raw biases/noise, and has no aiding; it is not an online alternative. Units are resolved in sim.py:203–213:30deg/h=.000145444rad/s,5mg=.04905m/s². ARW .3deg/sqrt(h)=8.72665e-5rad/sqrt(s); VRW .1m/s/sqrt(h)=.00166667m/s/sqrt(s), converted at sim.py:55–59; white sample std divides density by sqrt(dt). Bias walks use deg/h/sqrt(h) and mg/sqrt(s). Speed-dependent vibration sample std is added to base std (sim.py:213–214), not to variance.

Flat straight first-order per-axis endpoint scales at30/60s: accelerometer turn-on bias22.073/88.290m; gyro bias gravity coupling6.421/51.365m; base accel white .158/.447m; base gyro white .944/5.338m. These are analytical independent-component scales, not measured additive attribution; horizontal isotropic RMS multiplies by sqrt(2). Actual vibration, maneuvers, bias walks and startup errors modify them. GNSS marginal stationary H RMS=sqrt(2*(1²+.5²))=1.581m, V=sqrt(2²+.5²)=2.062m. Multipath is correlated and zero-start, so finite-run RMS differs.

## New controlled-speed evidence

New offline scripts/audit_cruise.py constructs flat ENU/FLU truth, fixed identity attitude, zero lateral/vertical velocity, acceleration1.5m/s² from rest then constant10 or20m/s. All scored segments are at target speed. Identical IMU/GNSS random seeds and default warm-start draw are paired; IMU specifications, filter, outages and GNSS specs are unchanged. The two speeds reach cruise at different times, so pre-gap calibration differs. The contrast measures total speed-profile effects including vibration and learning; it does not isolate vibration, heading or bias error individually. Straight controls also remove the original turns/tilt/slip; comparison to original truth is a scenario contrast, not an estimator gain. No control data were used to tune anything.

|Seed|Speed|Segment|H RMSE|V RMSE|H maximum|
|---:|---:|---|---:|---:|---:|
|900|10|outage_60_90|1.805947|2.246461|3.385776|
|900|10|outage_120_180|5.571940|0.264587|11.987591|
|900|10|available|0.854494|1.412595|1.527173|
|900|10|overall|3.654387|1.354842|11.987591|
|900|10|available_30_60|0.902488|1.783916|1.447657|
|900|10|available_90_120|0.804585|0.902707|1.527173|
|900|10|terminal_available|0.523142|0.283222|0.523142|
|900|20|outage_60_90|3.498183|1.902783|7.363665|
|900|20|outage_120_180|10.273138|0.981088|22.819545|
|900|20|available|0.876630|1.431751|1.576032|
|900|20|overall|6.703756|1.388948|22.819545|
|900|20|available_30_60|0.893984|1.885641|1.552913|
|900|20|available_90_120|0.859795|0.742038|1.576032|
|900|20|terminal_available|0.566383|0.344181|0.566383|
|174001|10|outage_60_90|1.238327|1.183344|2.245032|
|174001|10|outage_120_180|30.592454|1.949256|67.078927|
|174001|10|available|0.711054|0.833786|2.326010|
|174001|10|overall|19.355072|1.441200|67.078927|
|174001|10|available_30_60|0.672036|1.025859|1.611777|
|174001|10|available_90_120|0.737031|0.583357|1.491739|
|174001|10|terminal_available|2.326010|0.087000|2.326010|
|174001|20|outage_60_90|2.326587|1.123739|4.860796|
|174001|20|outage_120_180|45.142680|4.205844|98.349146|
|174001|20|available|4.086659|0.903782|98.678820|
|174001|20|overall|28.677001|2.765932|98.678820|
|174001|20|available_30_60|0.719897|1.070905|1.714026|
|174001|20|available_90_120|0.693264|0.554179|1.407098|
|174001|20|terminal_available|98.678820|7.397612|98.678820|
|174002|10|outage_60_90|0.887530|1.352975|1.488234|
|174002|10|outage_120_180|4.179524|0.564823|9.240290|
|174002|10|available|0.899496|0.769738|2.966024|
|174002|10|overall|2.732052|0.854766|9.240290|
|174002|10|available_30_60|0.846107|0.574809|1.813333|
|174002|10|available_90_120|0.941605|0.923525|2.966024|
|174002|10|terminal_available|2.347390|1.048297|2.347390|
|174002|20|outage_60_90|2.896419|1.277545|4.186369|
|174002|20|outage_120_180|7.252188|0.296525|15.628795|
|174002|20|available|0.926011|0.708716|3.058817|
|174002|20|overall|4.800391|0.749978|15.628795|
|174002|20|available_30_60|0.871401|0.633566|2.033482|
|174002|20|available_90_120|0.969166|0.775115|3.058817|
|174002|20|terminal_available|2.401846|1.098486|2.401846|

At20m/s,60s covers1.2km. On174001, the60s H RMS is45.143m versus30.592m at10m/s and4.762m on the original maneuvering scenario. This is evidence that nominal vmax20 is insufficient to characterize actual outage difficulty, and a60s highway outage is demanding for this sensor/constraint model. It does not prove speed alone causes the discrepancy: original maneuvers change observability. GNSS cannot guarantee correction on its first reacquisition epoch:174001/20m/s terminal H error98.679m, while available_30_60 and available_90_120 are separately recorded. Aggregate available4.087m is distorted by that terminal point and must not be presented as steady-state GNSS performance. No universal dominance or success probabilities are inferred from three dependent paired scenarios.

Realistic development objectives remain available H about1–2m after recovery,30s a few metres (5m descriptive screen),60s order10m (15m descriptive screen), aided V a few metres. These are goals, not demonstrated bounds: straight-road174001 fails the long-gap screen at both speeds. A universal sub-metre outage target is not supported. Bias/heading/forward-speed weak observability during straight travel is a candidate explanation; this experiment does not uniquely identify it or justify promoting a structural model.

## End-to-end correctness reassessment

- Truth/IMU: sim.py:110–193 uses ENU, body FLU and body-to-nav rotation matrices, not quaternions (Euler ZYX at geometry.py:51–59). Truth inverts old-R acceleration, second-order position, velocity then attitude integration; filters.py:33–45 matches. Default fixed gravity is -9.81z with Earth rotation omitted. Optional fixed tangent Earth/Coriolis inversion at sim.py:173–191 matches mechanization; no geodetic transport. Shared integrator and ideal straight controls are optimistic simulation limitations, not new implementation bugs.
- GNSS: sim.py:218–254 rounds epochs to the IMU grid, advances colored multipath using actual spacing, and adds +R*body lever. filters.py:122–124,282–286 predict the same sign/frame and invariant Jacobian. Nominal GNSS covariance omits explicit colored multipath state; this is the previously established model approximation, not a newly found lever bug.
- InEKF: filters.py:93–102 subtracts body biases, uses first-order Phi and Qd;233–255 defines right-invariant Jacobian/noise maps;257–279 injects group errors, additive bias increments and covariance reset;105–119 uses Joseph update. Position covariance projection293–297 matches scored point. Nominal-speed12m/s Q at56–66 approximates the actual speed-dependent simulator;20m/s controls stress that approximation. No newly evidenced equation/sign/unit bug was found. Existing discretization and process-model trials remain closed; no retuning here.
- Constraints: pipeline.py:417–421 uses zero lateral/vertical body velocity at10Hz, filters.py:288–291 supplies the matching Jacobian. Original truth has nonzero slip/vertical components (sim.py:164–168), while new controls satisfy NHC exactly. Zero-velocity/odometry are optional and off in example config; causal stop permission is checked at pipeline.py:377–388. Constraint correlation remains a modeling limitation. No new motion sensor was introduced.
- Alignment/covariance: pipeline.py:132–146 uses truth-relative synthetic warm start, fixed perturbation/prior scales, zero initial bias mean. Both controls start at rest with identical initialization distribution. This is not deployable sensor-only alignment; operational startup and joint covariance calibration remain open despite prior offline diagnostics.
- Outages/timing: pipeline.py:354–364 propagates sample k to epoch k+1;523 skips invalid fixes while INS/NHC continue;634–642 logs posterior estimate and truth at the same epoch. Half-open outages and terminal180 fix are separately scored; terminal recovery cannot improve the prior gap. No RTS/backward smoother was used. Future smoothing must be labeled offline separately, and has limited future aiding after the final gap.

## Bugs/fixes, before/after and honest stop

No new production correctness bug was confirmed. No structural filter change is claimed. Independent review caught a new harness entry-path defect: initial scripts/audit_cruise.py:50 assumed cfg.earth_model() was a dict, but pipeline.py:96–97 returns None for the default config. Fixed by explicit flat-Earth normalization and a config-entry regression test. Initial FAIL is preserved in independent review; code and evidence re-review PASS are recorded. This defect aborted the new controls; it did not alter historical/baseline metrics.

Production before/after budgets match exactly on900/174001/174002 and signed CSV bytes match (validation.json). The controls change the scenario and are never described as before/after estimator improvement. Tests verify inverse mechanization and analytical cruise distance, including invalid-grid controls. No RTS or noise-sigma experiment was promoted.

Residual plan: (1) freeze operational sensor-only startup with explicit unavailable states and separately validate joint startup covariance; (2) quantify bias/heading error and accepted/rejected fixes on the straight controls before choosing an observability or process model change; (3) freeze a larger independent matched-speed/maneuver split and real-recording outage-tail protocol before reliability claims; (4) resolve DETECTION independently. These are evidence-scope limits, not an external execution blocker. Whole audit remains incomplete. No V0.8 claim.

Reproduce: PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python scripts/audit_cruise.py --out <directory>. Baseline: scripts/audit_scheme.py --seeds 900 174001 174002 and --out <directory>. Regression/re-review results are recorded in delivery.json and reviews/.

Final full regression:601 passed in99.37s. Independent code/evidence review PASS after corrections; production budgets/traces unchanged.
