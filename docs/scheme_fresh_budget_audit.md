# Whole-scheme audit: fresh held-out error budget

Candidate `scheme_fresh_budget_1796017535784398427`; parent `efbfc25e3a0c70e1425b3dd9d1b76aac1829c58b`. MID_AUDIT, no production change or accuracy promotion. DETECTION remains FAIL; confirmed_v08=false.

## State and scope

Read pending_handoff.md and project review.json/completed.md first. HEAD equals origin/main; only .dsh-prompts/ was untracked. No genuinely incomplete local implementation was found. Prior negative trials and completed startup diagnostics remain closed. This delivery adds fresh held-out evidence and a bounded end-to-end reassessment; it does not claim to complete field validation or initial covariance calibration.

## Measured budget first

Unmodified configs/example_sim.yaml: seed900 plus fresh seeds163001–163004, duration180s, dt.01s, scoring t>=30s. Outages are half-open [60,90), [120,180); valid terminal180s is separately scored. Navigation is scored at IMU origin, GNSS residuals at antenna p+R*lever. Both horizontal and vertical are metres. Current seed900 overall H is7.019110m; historical7.173m and ~28m are supplied historical reports, not newly measured historical metrics.

|Seed|Segment|H RMSE|V RMSE|H maximum|H SSE share|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899%|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462%|
|900|available|0.886598|0.902407|1.749826|0.639%|
|900|overall|7.019110|0.762560|27.684186|100.000%|
|900|available_30_60|0.989350|1.185786|1.749826|0.397%|
|900|available_90_120|0.767795|0.474157|1.185119|0.239%|
|900|terminal_available|1.386857|0.378029|1.386857|0.003%|
|163001|outage_60_90|1.006548|0.278025|1.296413|4.465%|
|163001|outage_120_180|3.223981|0.584099|7.994000|91.620%|
|163001|available|0.665877|0.288542|1.723015|3.915%|
|163001|overall|2.129526|0.430306|7.994000|100.000%|
|163001|available_30_60|0.815310|0.380393|1.723015|2.930%|
|163001|available_90_120|0.469382|0.138635|0.778800|0.971%|
|163001|terminal_available|0.981827|0.928248|0.981827|0.014%|
|163002|outage_60_90|1.944528|0.099647|4.013728|6.765%|
|163002|outage_120_180|4.973598|0.251798|7.153184|88.509%|
|163002|available|1.148378|0.295193|3.197870|4.726%|
|163002|overall|3.342431|0.249437|7.153184|100.000%|
|163002|available_30_60|1.103112|0.285554|1.830651|2.177%|
|163002|available_90_120|1.179405|0.305003|1.786990|2.489%|
|163002|terminal_available|3.197870|0.011712|3.197870|0.061%|
|163003|outage_60_90|0.985848|0.483199|1.545100|6.053%|
|163003|outage_120_180|2.622157|0.085291|3.340977|85.645%|
|163003|available|0.815702|0.346634|1.293323|8.302%|
|163003|overall|1.791400|0.312543|3.340977|100.000%|
|163003|available_30_60|0.773255|0.436497|1.293323|3.724%|
|163003|available_90_120|0.856039|0.223715|1.276736|4.564%|
|163003|terminal_available|0.818373|0.199777|0.818373|0.014%|
|163004|outage_60_90|1.811276|0.534056|2.146894|3.435%|
|163004|outage_120_180|6.719930|0.666494|12.916797|94.552%|
|163004|available|0.979714|0.368138|1.885690|2.013%|
|163004|overall|4.369322|0.537435|12.916797|100.000%|
|163004|available_30_60|1.078524|0.466218|1.885690|1.218%|
|163004|available_90_120|0.868070|0.232230|1.677013|0.789%|
|163004|terminal_available|1.354828|0.252594|1.354828|0.006%|

The long gap dominates all five of these runs (85.65–98.46% of H SSE). This confirms the seed900 hypothesis, not a population guarantee: prior closed evidence includes short-gap-dominated seeds. One fresh held-out available H RMSE exceeds1m. The universal <=1m assertion is therefore unsupported. Correlated time samples and five synthetic drives cannot establish outage-tail percentiles.

## GNSS-only and unaided INS

|Seed|GNSS H|GNSS V|INS30 H RMS/end|INS60 H RMS/end|Mean speed30/60 m/s|
|---|---:|---:|---:|---:|---:|
|900|1.427352|2.124529|9.458/21.390|42.694/101.889|10.131/8.954|
|163001|1.515300|2.115922|8.662/20.646|59.038/147.917|8.497/9.882|
|163002|1.575507|1.856662|23.360/51.518|91.730/203.747|5.131/14.942|
|163003|1.349295|2.231380|5.998/10.432|38.509/85.109|14.541/9.757|
|163004|1.602956|1.633193|24.063/50.063|102.701/247.324|17.465/10.016|

IMU units follow code, not comments alone: sim.py:208 converts30deg/h to0.000145444rad/s; :209 converts5mg to0.04905m/s². sim.py:51–60 divides ARW0.3deg/sqrt(h) by60 and converts degrees to radians; VRW0.1m/s/sqrt(h) divides by60. :210–214 scales bias walks with sqrt(dt), base white samples with1/sqrt(dt), and adds speed-dependent sample vibration amplitudes. Filter density conversion is consistent with that sum at nominal12m/s (filters.py:56–66), but actual speed varies.

For flat unestimated biases, one-axis endpoint scales b_a*T²/2=22.0725/88.29m and g*b_g*T³/6=6.42063/51.36504m at30/60s. Including white/vibration/walk terms at20m/s yields horizontal endpoint prior33.0824/146.0153m (scripts/audit_drift_prior.py:8–44). These are unaided zero-entry-error prior scales, not aided-filter forecasts. Exact-entry-truth INS replay keeps actual noisy biases, no oracle bias subtraction. Seed900 replay endpoints H21.390/101.889m and V37.583/160.128m.

GNSS sigma_h1m is per horizontal axis, sigma_v2m, mp_sigma.5m. Stationary nominal antenna RMS H=sqrt(2*(1+.25))=1.581m, V=sqrt(4+.25)=2.062m. Actual multipath starts at zero, evolves with tau30s, and samples correlate; finite-run observed RMS need not equal these scales.

## Error versus time (seed900)

|Window start|H RMSE|V RMSE|H SSE share|
|---:|---:|---:|---:|
|30|1.342055|1.468296|0.244%|
|40|0.793051|1.258551|0.085%|
|50|0.711617|0.691679|0.068%|
|60|0.267851|0.674000|0.010%|
|70|1.581007|0.686247|0.338%|
|80|2.018749|0.669551|0.551%|
|90|0.894882|0.503982|0.108%|
|100|0.774890|0.519091|0.081%|
|110|0.606019|0.388615|0.050%|
|120|0.861396|0.440412|0.100%|
|130|2.152606|0.483711|0.627%|
|140|3.957423|0.604437|2.118%|
|150|7.092903|0.753937|6.803%|
|160|12.994987|0.786166|22.835%|
|170|22.089013|0.693422|65.979%|
|180|1.386857|0.378029|0.003%|

All seeds' time bins and signed ENU traces are retained in before/ and after/. No terminal recovery sample is included in the60s outage maximum.

## Correctness reassessment and scenario fairness

- Truth and mechanization: sim.py:3–5, :168–197 and filters.py:33–45 agree on ENU navigation, FLU body, body-to-nav rotation matrices, old-attitude specific force and second-order position. This path uses SO(3) matrices, no quaternion ordering. Truth inverses the same mechanization, so zero-noise closure is not independent integration validation. Default gravity is[0,0,-9.81], Earth rotation omitted deliberately. Optional Earth mode pairs attitude transport and Coriolis; local tangent transport/curvature remains omitted.
- GNSS: sim.py:218–247 uses +R*lever in body frame, same as filters.py:122–124. Epochs round to IMU grid; multipath uses actual spacing. White filter R does not model colored multipath fully. This is a covariance limitation, not evidence of a newly discovered lever/timing bug.
- InEKF: filters.py:233–255 has invariant navigation errors, additive body bias coupling and process-noise mapping; :257–279 injects SE_2(3) and resets covariance; :282–297 maps antenna and physical position covariance. Body-velocity attitude cancellation at :288–291 is consistent with invariant coordinates. :303–318 maps initial physical covariance. First-order Phi/Qd at :93–102 is approximate; prior discretization trials remain closed, not promoted. No new equation-sign defect established.
- Bias observability: GNSS positions, turns and acceleration constrain bias indirectly; NHC removes lateral/vertical velocity, not forward speed. A straight or weakly excited interval cannot be expected to identify every bias/attitude combination. No wheel data is supplied by this YAML. This audit does not invent an odometer or treat oracle bias as an estimator.
- NHC and zero velocity: pipeline.py:416–421 sets two zero body-velocity channels; sim.py:170–174 retains small slip/vertical truth, so model mismatch exists. Optional stop/wheel guards at pipeline.py:371–399 are not enabled here. There is no evidence that another small NHC-sigma adjustment resolves the dominant long gap.
- Alignment: pipeline.py:132–158 is a synthetic truth-perturbed warm start, with zero initial bias means and explicit SI covariance. Sensor-only initialization and its joint bias/tilt/velocity covariance are still experimental. This limits operational claims and cannot be fixed by calling the warm start deployable.
- Outages and metrics: pipeline.py:520–523 gates invalid GNSS while continuing propagation/NHC; :634–647 logs posterior against same-epoch IMU-origin truth. scripts/audit_scheme.py:16–76 applies t_start and half-open windows. The valid180s fix has its own row. Smoothing is absent; no offline accuracy is mixed into online results. Any future RTS pass needs manifold-consistent transition/cross covariance and separate scoring.

A60s outage at20m/s spans1.2km: reasonable as a stress test for this IMU grade, unreasonable as a universal sub-metre online requirement. The config uses vmax20, not constant20; seed900 mean speeds are10.131/8.954m/s in its gaps. Fresh held-outs are not a controlled matched-speed experiment.

Provisional engineering objectives, unchanged from earlier audit evidence: GNSS-available H about1–2m (recovery separately), short-gap H a few metres with5m screening objective, long-gap H order10m with15m screening objective, and aided V a few metres. Report maxima as well as RMSE. These are realistic development objectives, not validated percentile guarantees, acceptance gates, or a reduction of DETECTION requirements. All fresh runs meet these H screening objectives; prior closed runs have misses, so this fresh sample does not establish reliability.

## Bugs, fixes, before/after, and residual plan

No new production bug was confirmed by this bounded reassessment. No implementation fix or structural estimator change is justified by these fresh budgets alone. Production code and config remain unchanged. Before/after reruns use the same seeds/config; paired_verification.json records exact segment and signed-trace equality. This is repeatability evidence, not an accuracy gain. Independent review and full regression are recorded separately.

Remaining work, in priority order:
1. Freeze a deployable sensor-only startup protocol, calibrate initial biases and joint covariance using separate validation drives including correlated GNSS/course/tilt/velocity errors; retain the warm-start result as its own benchmark.
2. Evaluate matched entry maneuvers and speed distributions, then larger frozen held-out and real-recording outage-tail tests. Fresh five-run evidence cannot replace operational validation.
3. Only promote structural aids on paired segment/vertical/tail evidence. If RTS is pursued, report offline smoothing separately; terminal recovery has limited future information.
4. DETECTION remains independently open. No V0.8 claim.

Execution initially found missing dependencies in system/lab/ctrlnet Python. Existing /tmp/ccgins-accuracy-venv provided the project environment; no dependency or other-repo changes were made. No concrete execution blocker remains; the audit stops honestly with operational initialization and field validation incomplete.
