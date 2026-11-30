# Whole-scheme audit: actual epochs in paired service evidence

Candidate `scheme_pair_epochs_1796027382360361064`; parent `fca5f8645e699cf0d111528f4399afa2eea834c1`. MID_AUDIT. DETECTION FAIL; confirmed_v08=false. No estimator/config change or accuracy promotion.

Read pending_handoff.md, project review.json and completed.md before coding. HEAD matched origin/main; only .dsh-prompts/ untracked. Reviewed/pushed deliveries and negative/unpromoted trials (including 1b8d013, cd9cbc3, ff0579d) are CLOSED. No inherited tracked unfinished work. Only this repository and its external stage artifacts changed.

## Measured error budget FIRST

Fresh baseline was complete before edits: configs/example_sim.yaml, seed900 and frozen fresh held-outs170001/170002, duration180s, dt.01s, t_start30s. IMU-origin same-epoch posterior scoring at10Hz; half-open outages[60,90),[120,180). Terminal180s recovered observation is a separate available epoch; it does not erase the pre-recovery outage maximum. Before/budget.json includes vertical, disjoint available intervals,10s bins, GNSS reference and exact-truth-entry pure INS. CSVs preserve signed errors versus time.

|Seed|Segment|H RMSE m|V RMSE m|H maximum m|H SSE %|
|---|---|---:|---:|---:|---:|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|overall|7.019110|0.762560|27.684186|100.000|
|170001|available|1.147338|0.443517|2.254077|23.624|
|170001|outage_60_90|1.292094|0.546794|2.068231|14.955|
|170001|outage_120_180|1.851557|0.082263|3.196378|61.421|
|170001|overall|1.493704|0.375797|3.196378|100.000|
|170002|available|0.691865|0.189917|2.084263|7.156|
|170002|outage_60_90|1.544784|0.261259|2.152111|17.808|
|170002|outage_120_180|2.242248|0.188188|5.287933|75.036|
|170002|overall|1.636565|0.205525|5.287933|100.000|

Seed900 long-gap dominance is confirmed (98.462% H SSE). These are current measurements; supplied historical overall7.173m and outage maximum28m remain historical, not fresh measurements. Held-outs have different drift and available errors: <=1m is a scale expectation, not a guarantee.

## IMU units, pure INS and GNSS-only reference

sim.py:208–209 resolves30deg/h to0.000145444rad/s and5mg to.04905m/s². sim.py:51–60 divides ARW.3deg/sqrt(h) and VRW.1m/s/sqrt(h) by60; :210–214 scales sampled white noise by1/sqrt(dt), bias walks bysqrt(dt), adds speed vibration standard deviations. Unit comments alone were not assumed. Default gyro/accel bias walks and vibration remain included in replay.

One-axis unestimated constant-bias endpoint scales at30/60s are22.0725/88.29m from accel and6.42063/51.36504m from gyro tilt/gravity. Combined six-term horizontal prior at20m/s is33.0824/146.0153m (scripts/audit_drift_prior.py:8–44). These are approximate unaided priors with zero entry navigation error; they are not posterior aided-filter targets. Pure INS below starts from exact truth, without subtracting true IMU biases.

|Seed|GNSS-only H/V RMSE m|INS30 H RMSE/endpoint m|INS60 H RMSE/endpoint m|Outage mean speeds30/60 m/s|
|---|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|170001|1.863/2.009|10.441/22.655|27.256/45.993|4.908/8.968|
|170002|1.658/1.994|17.498/37.834|11.108/26.241|10.101/12.991|

GNSS sigma_h1m is per horizontal axis, sigma_v2m; correlated multipath sigma.5m,tau30s. Stationary H/V RMS scales including MP are1.581/2.062m. Finite correlated draws need not equal stationary scales. Reference is the antenna point, with no invented GNSS-only positions inside outages. Segmented GNSS and vertical INS values remain in budget.json.

## End-to-end reassessment

No new production navigation defect established. The following source locations distinguish verified conventions from acknowledged model limitations.

- Truth/IMU and frames: ccgins/sim.py:168–197 uses FLU body and body-to-ENU matrices; no quaternion order on this path. It inverses the same old-attitude acceleration and second-order position mechanization as ccgins/filters.py:33–45. Default gravity[0,0,-9.81], no Earth rotation. Optional Earth rotation/Coriolis is paired in both paths; curvature/transport are omitted. Shared discretization provides closure, not independent physical truth validation.
- GNSS: sim.py:218–247 validates lever/noise, rounds rate to the IMU grid, correlates MP at actual elapsed spacing, adds +R*body_lever and invalidates outages. filters.py:122 predicts the same antenna point; :282–286 gives its invariant Jacobian. scripts/audit_scheme.py:88–94 scores antenna GNSS residuals, whereas navigation errors score IMU origin. No new sign/frame/clock bug confirmed.
- InEKF: filters.py:93–102 subtracts body biases, uses Phi=I+Fdt and Qd=GQcGᵀdt; :105 onward uses Joseph update. :233–255 includes gravity/velocity/position and additive bias couplings, :257–279 group injection/reset, :293–297 physical position covariance, :303 onward initial covariance conversion. First-order discretization, nominal-speed vibration (:56–66) and white GNSS covariance despite colored MP remain approximations. Closed ablations do not justify a new structural change here.
- Motion/observability: pipeline.py:416–421 imposes zero lateral/vertical body velocity; sim.py:170–174 contains small slip/vertical motion. NHC does not directly observe forward speed; bias/tilt/yaw separation needs GNSS/maneuver excitation. Optional ZUPT/odometer logic at pipeline.py:371–399 is off for this config. No wheel observations supplied. No sigma trial performed.
- Startup: pipeline.py:132–158,:276 uses truth-relative warm start, fixed prior and zero bias means; init_seed0 is unchanged across scenario seeds, so these are new scenario/sensor draws, not independent warm-prior perturbations. scripts/audit_causal_navigation.py:25–48 assumes assured stationary prefix, forward travel, local ENU and uncalibrated joint diagonal prior. Trailing antenna velocity omits lever rotational velocity. This experimental arm does not establish deployable alignment or calibrated covariance.
- Outages/time/scoring: pipeline.py:520–523 skips invalid fixes while propagation/NHC continue; :634 onward logs same-epoch posterior. Initial30s excluded. No RTS exists; a future manifold smoother must retain transitions/cross covariance and report offline metrics separately, never merged with online scores.

## Fairness and realistic targets

60s at20m/s covers1.2km and is a demanding stress test for this IMU grade. It is reasonable as a diagnostic, not a sub-metre online acceptance requirement. vmax20 is a cap; measured outage speeds above are materially lower and maneuver histories differ. The seed900 long-gap horizontal maximum27.684m with NHC is compatible with strongly reduced unaided drift, rather than evidence alone of a frame/unit bug.

Available H roughly1–2m and V roughly1–2m are plausible engineering scales under these GNSS specs, with filtering sometimes better; neither is guaranteed. Provisional H RMSE screens2m available/5m30s/15m60s are unchanged descriptive objectives, not calibrated probabilistic bounds. The measured seed90030s1.488m and60s11.016m are achievable for that synthetic run, not universal outage targets. Sub-metre60s navigation is unsupported without additional independent motion/heading/velocity information. Operational reliability still requires refusal-aware service metrics and held-out field tails.

## Evidence-contract defect and fix

Parent scripts/audit_startup_service.py:29–31 accepted paired differences if epoch counts matched. Equal counts can conceal a shifted window or changed interior sample with the same endpoints; such evidence is not necessarily paired. The existing navigation caller's fixed shared grid made prior emitted comparisons aligned; no historical metric falsity is asserted.

Fix: scripts/audit_causal_navigation.py:71–80 emits actual scored segment epochs from the same masks as error metrics. scripts/audit_startup_service.py:25–36 validates finite strictly increasing epochs against counts and requires exact timestamp equality before paired differences. Legacy JSON without epochs must be regenerated and cannot silently enter this strengthened evidence contract. No inference from counts or endpoint equality remains. Refused attempts remain in service denominators without invented errors. New regression cases cover shifted, interior-changed, nonfinite, duplicate and reversed timestamps, including equal-count cases.

## Validation and residual plan

Production before/after budget JSON and all signed error CSVs are exactly equal on900/170001/170002; validation.json contains SHA256s. This is repeatability evidence, not accuracy improvement. Independent code review PASS is in reviews/pair_epochs_1796027382360361064_code.md under the external project folder. Full regression and fresh startup-service evidence follow below. Independent final evidence review PASS: reviews/pair_epochs_1796027382360361064_evidence.md under the external project folder.

Residual work: freeze a deployable sensor-only startup/refusal protocol with assured stop and direction/mount metadata; calibrate its full joint15D prior on a separate split, then test unconditional service and conditional accuracy on untouched seeds. Current opened seeds cannot become future untouched validation. Validate matched-speed/entry-maneuver uncertainty and outage tails on independent recordings; current simulator shares mechanization with the estimator. Consider colored GNSS/process/constraints only after paired evidence. Optional RTS is offline and separate. DETECTION remains independently FAIL. Honest MID_AUDIT; no execution blocker, no completeness or V0.8 claim.

Reproduce with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 and /tmp/ccgins-accuracy-venv/bin/python: -m scripts.audit_scheme --out OUTPUT --seeds 900 170001 170002; -m scripts.audit_causal_navigation --out OUTPUT --seeds 900 170001 170002 170003 170004 170005 170006 170007 170008; -m pytest -q. No dependencies changed. Raw long logs remain external.

## Fresh held-out service outcomes and final regression

Held-outs170001–170008 are disjoint from anchor900. All8/8 started before30s on this new split; this does not contradict the earlier closed4/8 split or establish a reliability probability. No prior fitted, gate relaxed or estimator changed. Warm-start and sensor-start comparison is an initialization experiment, not a production before/after improvement.

|Seed|Startup s|Segment|Warm H/V RMSE m|Sensor H/V RMSE m|Sensor H maximum m|
|---|---:|---|---:|---:|---:|
|900|10|available|0.887/0.902|0.838/1.004|1.589|
|900|10|outage_60_90|1.488/0.677|1.258/0.904|2.644|
|900|10|outage_120_180|11.016/0.640|11.398/0.734|28.247|
|170001|10|available|1.147/0.444|1.177/0.377|2.194|
|170001|10|outage_60_90|1.292/0.547|1.337/0.404|3.014|
|170001|10|outage_120_180|1.852/0.082|2.090/0.042|3.471|
|170002|10|available|0.692/0.190|0.698/0.251|2.153|
|170002|10|outage_60_90|1.545/0.261|1.948/0.318|3.203|
|170002|10|outage_120_180|2.242/0.188|2.670/0.153|6.053|
|170003|10|available|0.696/0.550|0.762/0.651|1.529|
|170003|10|outage_60_90|3.285/0.505|3.632/0.689|7.447|
|170003|10|outage_120_180|1.813/0.161|2.056/0.151|3.401|
|170004|10|available|0.791/0.317|0.798/0.358|1.609|
|170004|10|outage_60_90|1.535/0.265|1.484/0.296|2.563|
|170004|10|outage_120_180|5.267/0.609|5.220/0.637|11.889|
|170005|10|available|1.401/0.353|1.489/0.305|3.246|
|170005|10|outage_60_90|4.581/0.935|3.556/0.963|6.037|
|170005|10|outage_120_180|2.855/0.313|3.365/0.300|7.086|
|170006|10|available|0.990/0.960|0.968/0.844|1.778|
|170006|10|outage_60_90|7.224/2.227|7.213/1.897|13.787|
|170006|10|outage_120_180|2.599/0.192|2.443/0.140|7.554|
|170007|10|available|1.192/0.354|1.166/0.451|2.263|
|170007|10|outage_60_90|2.727/0.826|2.824/0.605|3.593|
|170007|10|outage_120_180|2.447/0.119|2.594/0.214|3.505|
|170008|10|available|0.613/0.986|0.638/0.746|1.645|
|170008|10|outage_60_90|3.074/1.129|4.530/0.275|8.748|
|170008|10|outage_120_180|3.635/1.055|3.274/1.451|9.617|

Held-out all-screen service passes: 7/8. Conditional and service denominators both8 for this split. Full per-segment counts/pass fractions and paired deltas are in summary.json. New summary values equal the parent summarizer exactly on these newly generated records; added timestamp evidence validates27 paired segment grids including anchor. Production metrics/traces are identical before/after. Full regression: **567 passed in83.35s**; focused independent regression14 passed. No estimator accuracy gain claimed.
