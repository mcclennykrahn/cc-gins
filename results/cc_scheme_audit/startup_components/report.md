# Startup error attribution and whole-scheme checkpoint

Candidate scheme_startup_components. Base 4798d5064e9d872ed0a679385f39b96b4e445683. New offline evidence only; no production fix or online gain claimed. Whole audit remains incomplete. DETECTION FAIL; confirmed_v08=false. Existing reviewed/pushed deliveries and negative trials are closed; no inherited dirty code. Untracked .dsh-prompts excluded.

## Measured error budget FIRST

configs/example_sim.yaml unchanged: seed900 plus newly opened held-out129001/129002;180s,100Hz,t_start30s. Online warm-start InEKF/NHC. Same-epoch IMU-origin position; GNSS-only compares antenna residual p+R*lever including multipath. Half-open gaps [60,90),[120,180); terminal180s accepted GNSS is a separate row. Full10s time bins in before/budget.json and after/budget.json under the external evidence folder; repository copies are before_budget.json and after_budget.json.

|Seed|Segment|Before H RMS m|After H RMS m|Before V RMS m|After V RMS m|H SSE %|
|---:|---|---:|---:|---:|---:|---:|
|900|outage_60_90|1.488475|1.488475|0.676636|0.676636|0.899|
|900|outage_120_180|11.016203|11.016203|0.640390|0.640390|98.462|
|900|available|0.886598|0.886598|0.902407|0.902407|0.639|
|900|overall|7.019110|7.019110|0.762560|0.762560|100.000|
|900|available_30_60|0.989350|0.989350|1.185786|1.185786|0.397|
|900|available_90_120|0.767795|0.767795|0.474157|0.474157|0.239|
|900|terminal_available|1.386857|1.386857|0.378029|0.378029|0.003|
|129001|outage_60_90|6.954505|6.954505|1.800390|1.800390|49.439|
|129001|outage_120_180|4.791739|4.791739|0.521709|0.521709|46.941|
|129001|available|1.329598|1.329598|0.601474|0.601474|3.620|
|129001|overall|4.421833|4.421833|0.949474|0.949474|100.000|
|129001|available_30_60|1.665632|1.665632|0.598829|0.598829|2.836|
|129001|available_90_120|0.864959|0.864959|0.604201|0.604201|0.765|
|129001|terminal_available|2.391783|2.391783|0.572749|0.572749|0.019|
|129002|outage_60_90|2.098978|2.098978|0.085573|0.085573|3.091|
|129002|outage_120_180|8.273552|8.273552|0.215862|0.215862|96.064|
|129002|available|0.774891|0.774891|0.392317|0.392317|0.844|
|129002|overall|5.336984|5.336984|0.285861|0.285861|100.000|
|129002|available_30_60|0.476526|0.476526|0.184068|0.184068|0.159|
|129002|available_90_120|0.987790|0.987790|0.523877|0.523877|0.685|
|129002|terminal_available|0.178846|0.178846|0.055328|0.055328|0.000|

Seed900 long gap dominates (98.462% H SSE); current overall H7.019110m and long-gap maximum27.684186m. The historical7.173m/~28m belongs to cfad161 and is not a fresh baseline. Held-out129001 short gap is worse than its long gap in RMS; sub-metre availability is not universal (1.329598m).

|Seed|GNSS-only H/V RMS m|Pure INS30s H RMS/endpoint m|Pure INS60s H RMS/endpoint m|Gap mean speed30/60 m/s|
|---:|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|129001|1.819/2.135|7.853/16.881|8.980/23.964|17.445/14.753|
|129002|1.357/2.434|3.412/6.560|4.180/11.951|14.758/9.157|

Pure INS uses exact truth at gap entry, raw biased IMU, no aiding; not an online baseline. One-axis straight-motion endpoint scales30/60s: accel bias22.073/88.290m; gyro bias gravity coupling6.421/51.365m; base VRW.158/.447m; base ARW.944/5.338m. These are nonadditive component scales, not aided-filter predictions. Bias estimation and NHC reduce error. At20m/s a60s gap spans1.2km, a fair stress test but no evidence for universal sub-metre online drift. Actual gap speeds above are lower. GNSS sigma_h1m is per axis; sigma_v2m and mp_sigma.5m imply stationary H1.581m/V2.062m marginal RMS; finite runs and MP starting at zero vary.

Provisional planning targets, not acceptance gates: available H~.7–1.5m and V~.2–2m, with observed exceptions;30s low single-digit metres with larger tails;60s several to low tens of metres. Existing independent_outage_tails evidence prevents interpreting these as tail guarantees.

## New frozen-epoch startup counterfactuals

scripts/audit_startup_components.py selects course once using sensors, then holds epoch/course fixed across oracle substitutions. Presumed initial stop[0,4.9), upright FLU vehicle and forward travel remain assumptions. Injected bias removal and ideal IMU are offline oracles, not proposed measurements. Counterfactual errors interact; do not sum or subtract their RMS as independent error variances. No pipeline initialization changes.

|Held-out129001–129016 variant|Tilt median deg|Tilt maximum deg|
|---|---:|---:|
|measured|0.305105|0.621772|
|ideal|0.000000|0.000000|
|ideal_gyro|0.332730|0.537376|
|ideal_accel|0.073125|0.216355|
|remove_accel_bias|0.078604|0.222784|
|remove_gyro_bias|0.328723|0.527858|
|remove_both_biases|0.023135|0.048693|

15/16 held-out candidates available by30s. Absolute course error median/max=2.469907/6.075425deg. Availability and all candidate times are in components.json. This is newly opened diagnostic evidence, not an untouched final test set.

Removing accel bias reduces median tilt from.305 to.079deg; removing both biases leaves.023deg median, but course errors remain degrees. Ideal gyro alone worsens median tilt (.333deg), demonstrating cancellation and nonadditivity. Seed900 measured tilt.083deg worsens to.136deg when gyro bias is removed; no universal oracle monotonicity claimed. Even ideal IMU leaves seed9004.236deg course error. A bias-only initializer improvement would therefore leave heading uncertainty unresolved. A5mg horizontal accel bias corresponds to about.286deg tilt (atan(.04905/9.81)), illustrating the gravity/bias ambiguity; this is a scale, not a complete observability proof under rotating motion.

## End-to-end audit disposition

No new production bug established in this checkpoint; no NHC tuning, noise retuning, smoother or truth-fed production change justified. Inherited bug fixes remain documented in ../transported_startup/report.md and earlier reports. Current source evidence:

- Units/frames/truth: ccgins/sim.py:3 defines ENU/FLU, :24 body-to-nav matrices (no quaternion); :173–190 inverts the same discrete mechanization as ccgins/filters.py:33. Gravity is fixed -9.81z; Earth rotation is absent consistently by default, explicit fixed-Earth inversion at sim.py:175–189. No curved-Earth transport/varying gravity. Same-integrator closure is optimistic validation, a scenario limitation. sim.py:204 converts30deg/h to rad/s; :205 converts5mg to.04905m/s²; :55–58 ARW/VRW sqrt-hour conversion divides60; :206–210 add bias random walk and sample noise/speed-dependent vibration. These units are resolved from code.
- GNSS: sim.py:229 sampled epochs; :235 actual grid interval for correlated multipath; :239 adds body lever rotated into nav; :243 half-open outages. filters.py:122 uses p+R*lever. No demonstrated sign/frame/timing bug. Nominal independent GNSS R does not represent colored MP.
- InEKF: filters.py:233–255 invariant Jacobians include additive body biases; :257 injection; :267–280 covariance reset; :288 body-velocity Jacobian. filters.py:93–102 uses first-order Phi/Qd; :105–118 Joseph update/reset. Existing discretization and independent-tail evidence leaves joint covariance calibration open, not a newly isolated dominant Q bug.
- Constraints and logging: pipeline.py:282 propagates sample k to k+1, :339 applies NHC, :445 skips invalid GNSS; :554–561 same-epoch logging. NHC is approximate because sim.py:167 permits slip; forward speed is not measured by NHC. ZUPT at pipeline.py:305 is optional and off here; no odometer enabled.
- Initial state: pipeline.py:132–158 explicitly perturbs truth and uses zero bias means. This is a synthetic warm start, not causal alignment. Startup diagnostic cannot replace it without joint heading/tilt/bias covariance, stop assurance and delayed initialization accounting.
- No RTS smoothing; a future smoother must be separately reported offline. A final60s gap has only the terminal fix as future information within this scenario.

## Residual plan and honest stopping boundary

1. Specify a causal initialization/refusal contract with externally assured stop or independently validated stop detection; keep scoring from30s and count unavailable intervals.
2. Fit joint heading/tilt/bias covariance on a separate training split; course errors here show why bias correction alone is insufficient. Validate consistency on new drives before online integration.
3. Jointly assess colored GNSS, speed-dependent IMU noise and correlated NHC residuals; retain online/offline separation.
4. After an evidenced structural change, repeat paired budgets and untouched outage-tail validation. No concrete external blocker; this checkpoint does not complete the whole audit.

Validation: independent code review PASS; synthetic oracle closure/frozen-selection tests pass. Separate before/after executions produce identical complete budget JSON and signed histories; no navigation accuracy gain claimed. Full regression and independent evidence review are recorded in validation.json.
