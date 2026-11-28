# Bias prior contract and whole-scheme audit checkpoint

Candidate `scheme_bias_prior_contract`; base b970b1620e2c5485440c0b5cc581307612aa59cb. New work, inherited unfinished fix completed. Prior reviewed/pushed work and negative trials remain closed. Online filter only; no smoothing. Whole audit remains MID_AUDIT, DETECTION FAIL, confirmed_v08=false.

## Measured error budget first

Unchanged configs/example_sim.yaml: seed 900 and frozen fresh held-out 127001/127002, 180 s, 100 Hz IMU, scoring t>=30 s, init_seed=0. GNSS per-axis sigma_h=1 m, sigma_v=2 m, correlated multipath sigma=.5 m. Outages [60,90), [120,180). Budget equality and every signed time-series CSV byte checked. The table values are identical before/after; no default accuracy improvement is claimed.

|Seed|Segment|Before H RMS m|After H RMS m|Before V RMS m|After V RMS m|H SSE share %|
|---|---|---:|---:|---:|---:|---:|
|900|outage_60_90|1.488475|1.488475|0.676636|0.676636|0.8988|
|900|outage_120_180|11.016203|11.016203|0.640390|0.640390|98.4624|
|900|available|0.886598|0.886598|0.902407|0.902407|0.6388|
|900|overall|7.019110|7.019110|0.762560|0.762560|100.0000|
|900|available_30_60|0.989350|0.989350|1.185786|1.185786|0.3971|
|900|available_90_120|0.767795|0.767795|0.474157|0.474157|0.2391|
|900|terminal_available|1.386857|1.386857|0.378029|0.378029|0.0026|
|127001|outage_60_90|3.153466|3.153466|1.370009|1.370009|7.2596|
|127001|outage_120_180|7.936833|7.936833|0.475237|0.475237|91.9725|
|127001|available|0.724638|0.724638|0.989760|0.989760|0.7679|
|127001|overall|5.232431|5.232431|0.926097|0.926097|100.0000|
|127001|available_30_60|0.543411|0.543411|1.036398|1.036398|0.2156|
|127001|available_90_120|0.863809|0.863809|0.941483|0.941483|0.5447|
|127001|terminal_available|1.774067|1.774067|0.775586|0.775586|0.0077|
|127002|outage_60_90|1.486646|1.486646|0.273728|0.273728|9.0218|
|127002|outage_120_180|3.263621|3.263621|0.774687|0.774687|86.9579|
|127002|available|0.701145|0.701145|0.348743|0.348743|4.0202|
|127002|overall|2.212740|2.212740|0.550971|0.550971|100.0000|
|127002|available_30_60|0.826858|0.826858|0.406761|0.406761|2.7909|
|127002|available_90_120|0.546957|0.546957|0.277237|0.277237|1.2212|
|127002|terminal_available|0.773148|0.773148|0.632566|0.632566|0.0081|

10 s bins are in after/budget.json; complete same-epoch ENU errors in after/errors_*.csv. Individual available intervals expose recovery. Terminal t=180 is GNSS available and reported separately, excluded from the half-open long gap.

Historical cfad161 evidence (results/cc_scheme_audit/report.md and before_budget.json) measured overall H RMS 7.173489 m and long-gap max 28.257610 m. Those are historical, not this checkout baseline. Current seed900 long-gap SSE share is 98.4624%; hypothesis confirmed for this trajectory, not a universal statement across all possible drives.

## GNSS-only and pure INS comparison

GNSS-only residuals are at the antenna, including multipath; online filter position error is at the IMU origin. GNSS theoretical stationary radial H RMS sqrt(2*(1²+.5²))=1.581139 m, V RMS sqrt(2²+.5²)=2.061553 m. sigma_h is per axis. Multipath begins at zero; finite realizations vary.

|Seed|GNSS H RMS m|GNSS V RMS m|
|---|---:|---:|
|900|1.427352|2.124529|
|127001|1.448370|2.126318|
|127002|1.409334|2.222618|

Pure INS uses exact truth at gap entry and raw IMU, no bias correction or aiding; this is a diagnostic, never a deployable filter metric. Endpoints at 90/180 are propagated before reacquisition.

|Seed|Gap s|Mean speed m/s|H RMS m|H endpoint m|V endpoint m|
|---|---|---:|---:|---:|---:|
|900|60+30|10.131|9.458|21.390|37.583|
|900|120+60|8.954|42.694|101.889|160.128|
|127001|60+30|16.882|30.262|65.420|30.019|
|127001|120+60|14.546|134.768|313.980|153.985|
|127002|60+30|6.680|4.472|10.380|21.057|
|127002|120+60|12.545|23.624|58.556|90.656|

Code resolves IMU units: sim.py:55-58 converts .3 deg/sqrt(h) to .3*pi/180/60 rad/sqrt(s), .1 m/s/sqrt(h) to .1/60 m/s/sqrt(s); sim.py:204-207 converts 30 deg/h to 30*pi/180/3600 rad/s and 5 mg to .04905 m/s². Additional bias RW and speed-dependent vibration are active (sim.py:40-43,206-210). These are not ideal white-noise-only IMUs.

One-axis, zero-initial-error, straight-motion endpoint scales at 30/60 s: accel turn-on bias bT²/2=22.073/88.290 m; gyro bias gbT³/6=6.421/51.365 m; VRW qT^1.5/sqrt(3)=.158/.447 m; ARW gqT^2.5/sqrt(20)=.944/5.338 m. Bias RW and vibration add further error. These are component scales, not additive bounds; GNSS-aided bias estimation and NHC reduce drift.

## Correctness audit and evidenced fix

1. Confirmed bug at base b970b16 ccgins/cli.py:159-160: nested conversion iterates floats in documented flat p0_bias=[gyro_std,accel_std], raising TypeError. Previously malformed nested values could pass CLI then fail/broadcast in covariance construction at base pipeline.py:143-144. Removed wrong conversion; shared initial_state validation now enforces finite nonnegative pair, safe squaring, SI units. Fixed pipeline.py:132-158; CLI call proceeds at cli.py:159. This enables covariance configuration, not truth-dependent calibration. Defaults unchanged. Parent tests: 8 failed, 1 passed; focused reviewer tests: 51 passed. No new default-equation bug was demonstrated by this re-examination.

2. Truth and integration: sim.py:1-5,24-29,181-190; filters.py:33-45 use local ENU, body FLU, body-to-nav matrices, old R acceleration, second-order position, then attitude. No quaternion convention in this path. Synthetic IMU inverts this discrete step. Gravity fixed -9.81; default omits Earth rate consistently. Optional Earth path uses Coriolis and left Earth-rate attitude compensation; fixed tangent model omits transport/geodetic variation. These are scenario limitations, not a newly demonstrated sign bug. Regression tests test_filters.py:21,32,59 cover reconstruction and finite-difference Jacobians.

3. GNSS: sim.py:229-243 uses matching grid epochs, actual rounded multipath period, antenna p+Rlever, and half-open outages. filters.py:122-124 uses same lever sign/frame. pipeline.py:282-286,443-446,554-561 propagates sample k to k+1, applies same-epoch fix, logs matching IMU-origin truth. No time/lever mismatch found. Nominal filter covariance does not by itself represent temporal colored-noise correlation; calibration remains limited.

4. InEKF: filters.py:229-265 implements right-invariant SE_2(3) errors with additive body biases; F/G include velocity/position cross products. filters.py:282-291 provides GNSS and body-velocity Jacobians; invariant body velocity has no direct attitude column by cancellation. Covariance maps from navigation errors in make_filter (filters.py:303 onward). Joseph update and post-injection reset now exist at filters.py:105-118,267-280; earlier report of absent reset is historical and superseded. Phi=I+Fdt and Qd=GQcGᵀdt remain first order (93-102). No newly evidenced reason to change Q or introduce RTS in this checkpoint.

5. Constraints/outages: pipeline.py:339-343 applies NHC at configured cadence after window warmup; vehicle lateral/vertical slip makes it approximate. No longitudinal speed observation in example config. ZUPT is opt-in and uses causal stop confirmation (289-305). Invalid GNSS epochs skip fixes while propagation/constraints continue. No forward-backward smoother is invoked; terminal gap has little future support, so offline gains cannot be assumed.

6. Initialization and observability: pipeline.py:132-158 perturbs truth and initializes zero bias mean with a prior. Default prior 40 deg/h and 8 mg differs from simulator turn-on 30 deg/h and 5 mg; conservative prior difference is not a unit bug. Warm-start success does not validate cold-start alignment. Position aiding through maneuvers constrains bias/attitude; straight motion and NHC alone weakly constrain heading and longitudinal drift. Existing maneuver/cold-start studies remain evidence, not completed causal navigation.

## Fair targets, limits and remaining work

At 20 m/s a 60 s outage spans 1.2 km. This is a reasonable stress case for this grade; persistent sub-metre online performance is not supported by the measured budget or raw INS scales. Actual speeds are measured above rather than assumed to equal vmax. GNSS-available H near <=1 m is plausible here, not guaranteed. Engineering planning ranges from the existing small-ensemble audit are H ~.7–1.5 m when aided, ~1–5 m for 30 s outages, ~5–15 m for 60 s outages; vertical ~.2–2 m with valid vehicle constraints. They are provisional nominal targets, not calibrated tails or gates. GNSS-only expected H~1.6/V~2.1 m. Larger ensemble evidence in independent_outage_tails must govern any tail claim; fresh three-seed results alone cannot.

No NHC sigma tuning, new odometer, or RTS added. Next required work: sensor-only initialization with unavailable/failed initialization explicitly scored; joint colored GNSS/process/NHC covariance calibration and coverage on fresh trajectories; independent outage-tail validation after any structural change. The optional prior fix permits such work but does not complete it. DETECTION remains a separate failing gate. Honest stop is a reviewed bounded checkpoint, not whole-scheme completion.

Independent review: /workspace/ccgins-v08/reviews/bias_prior_contract_review.json. Paired verification: verification.json. Full regression: pytest.txt. Commit/push and delivery status are in /workspace/ccgins-v08/review.json.

Full regression: 422 passed in 176.60s (0:02:56). Independent code review PASS and evidence review PASS. Parent regression: 8 failed, 1 passed, 9 deselected.
