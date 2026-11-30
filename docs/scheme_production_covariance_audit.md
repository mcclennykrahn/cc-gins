# Whole-scheme audit continuation: production covariance scoring

Candidate `scheme_production_covariance_1796049040462678829`, parent `e017cee5339166fbfa32bb4fdfd3c3f2a592401a`. **MID_AUDIT**, new_work=true. DETECTION FAIL; confirmed_v08=false. No accuracy promotion. Read pending_handoff and current project manifest first; parent reviewed/pushed, only .dsh-prompts untracked. Previous closed trials remain closed. No inherited incomplete implementation.

## Measured error budget first

Unmodified configs/example_sim.yaml, duration180s, dt.01s, scoring t_start30s, seed900 and new held-outs178001/178002; synthetic truth-relative init_seed0. Before measurement started before edits. Same-epoch posterior IMU-origin errors at logged0.1s epochs; half-open gaps[60,90),[120,180), separate terminal180s reacquisition. before/ and after/ contain full JSON segment metrics,10s bins and signed traces. verification.json compares every budget and trace byte and directly compares parent/current production metrics on identical new filter logs. Values below are before=after, with no estimator change.

|Seed|Segment|Before=after H RMSE m|Before=after V RMSE m|H SSE %|
|---:|---|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|0.8988|
|900|outage_120_180|11.016203|0.640390|98.4624|
|900|available|0.886598|0.902407|0.6388|
|900|overall|7.019110|0.762560|100.0000|
|900|available_30_60|0.989350|1.185786|0.3971|
|900|available_90_120|0.767795|0.474157|0.2391|
|900|terminal_available|1.386857|0.378029|0.0026|
|178001|outage_60_90|1.801182|0.225685|6.4566|
|178001|outage_120_180|4.803345|0.188479|91.8343|
|178001|available|0.654726|0.396772|1.7091|
|178001|overall|3.169031|0.295659|100.0000|
|178001|available_30_60|0.650158|0.502393|0.8413|
|178001|available_90_120|0.659664|0.250916|0.8660|
|178001|terminal_available|0.518844|0.084354|0.0018|
|178002|outage_60_90|2.123636|1.490430|34.0830|
|178002|outage_120_180|1.901135|0.140381|54.6304|
|178002|available|0.863407|1.101051|11.2866|
|178002|overall|1.626227|0.968126|100.0000|
|178002|available_30_60|0.721275|1.550537|3.9317|
|178002|available_90_120|0.981249|0.156523|7.2767|
|178002|terminal_available|1.761479|0.043875|0.0782|

Seed900 final outage dominates98.4624% of horizontal squared error; available H0.886598m is consistent with metre-scale aiding. Historical supplied7.173m overall and about28m outage peak remain historical, not newly measured metrics. New baseline overall7.019110m, long-gap peak27.684186m. Held-out results above remain descriptive, neither training data nor a tail acceptance guarantee.

|Seed|GNSS-only H/V RMSE m|Pure INS30s H RMSE/end m|Pure INS60s H RMSE/end m|Mean gap speed30/60 m/s|
|---:|---|---|---|---|
|900|1.427352/2.124529|9.458108/21.390072|42.694049/101.888813|10.131/8.954|
|178001|1.497793/1.760874|5.234180/10.117837|34.305490/70.915805|14.932/12.234|
|178002|1.561223/2.122585|19.281317/44.316751|22.729995/47.241262|10.580/9.789|

Seed900 time evolution (each10s half-open interval; terminal point separate):

|Start s|H RMSE m|V RMSE m|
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

## Covariance evidence remains a limitation

|Seed|Available H95 coverage|30s gap H95 coverage|60s gap H95 coverage|
|---:|---:|---:|---:|
|900|0.572379|1.000000|1.000000|
|178001|0.983361|1.000000|1.000000|
|178002|0.572379|1.000000|1.000000|

These are correlated epoch fractions, not independent confidence trials. Available under-coverage on900/178002 persists despite metre-scale error, while100% outage coverage may be conservative. Rejecting invalid covariance does not calibrate valid covariance. Colored measurement errors, residual biases and constraint mismatch still require joint validation. Maximum observed parent/current production ANEES change is4.440892098500626e-16; coverage is unchanged.

## Units, fairness and achievable scales

GNSS sigma_h1m is per axis, sigma_v2m, MP sigma.5m and tau30s. Stationary radial H expectation1.581m and V2.062m include multipath; actual MP starts at zero. GNSS-only uses antenna truth p+Rlever at valid epochs and supplies no outage solution. Online scoring uses IMU origin. sim.py:208 resolves gyro bias30deg/h=1.45444e-4rad/s; :209 resolves accelerometer5mg=.04905m/s². ARW.3deg/sqrt(h)=8.72665e-5rad/sqrt(s), VRW.1m/s/sqrt(h)=.00166667m/s/sqrt(s) via :51–59. White noise scales1/sqrt(dt), walks sqrt(dt), extra speed vibration at :210–214. Single-axis unestimated-bias endpoint scales30/60s: accel22.073/88.290m; gyro via gravity6.421/51.365m; ARW via gravity.944/5.338m; VRW.158/.447m. These are individual component scales, not aided predictions or terms to sum directly. Raw INS above starts exactly at entry truth and retains unknown sensor bias.

60s at20m/s covers1.2km: reasonable MEMS stress test, unsupported as a universal sub-metre requirement. vmax20 is a ceiling; measured gap speeds above are lower. Prior measured planning scales: available H.7–1.5m/V.2–1.5m, constrained30s H1–5m,60s H5–15m/V.2–2m. Existing held-outs exceed these scales, so no guaranteed targets or percentile claims are justified. Matched-speed/maneuver field trials and operational startup are still needed.

## End-to-end findings and new fix

The detailed whole-scheme inspection and closed historical findings are preserved in docs/scheme_production_scoring_audit.md and results/cc_scheme_audit/report.md. Relevant code re-examined this round:

- sim.py:169–194 inverts filters.py:33–45 old-attitude specific-force integration, second-order position, velocity then right rotation. ENU/FLU body-to-nav matrices, constant -9.81 gravity and default omission of Earth rate agree; no quaternion ordering applies. Optional fixed-tangent Earth/Coriolis is internally consistent, not a geodetic transport validation. Shared inverse mechanics is optimistic scenario construction.
- sim.py:218–247 evolves colored multipath on actual GNSS grid including invalid gaps; +Rlever agrees with filters.py:122–124. pipeline.py:164–236 validates time/index inputs. No new lever/frame/timing bug demonstrated. Nominal white R omits MP correlation, an unresolved model limitation.
- filters.py:93–101 uses first-order Phi and Qd. Invariant Jacobians at :233–255 retain additive body bias states; Joseph update and finite-injection reset at :114–118. Existing process/noise/observability studies do not justify another sigma trial. Bias observability depends on maneuvers; NHC has no independent forward-speed observation.
- pipeline.py:132–159 still uses truth-relative warm start and matching initial covariance transformation. This is a benchmark assumption, not operational alignment. NHC at :315/:507 enforces lateral/vertical velocity despite synthetic slip sim.py:171–173; guarded ZUPT :377–388 and optional odometry :389 are inactive in the required config.
- pipeline.py:523 skips invalid GNSS while propagation and NHC continue; :634–642 logs same-epoch truth/posterior covariance at IMU origin. t_start30 and half-open outages preserve terminal reacquisition separation. No backward/RTS smoother exists. Future RTS must be separate offline evidence with stored transition/cross covariance; terminal-gap future aiding is minimal.

Confirmed bug in parent ccgins/metrics.py:45–57: production summarize accepts broadcast/malformed histories and directly inverts unchecked covariance. Negative diagonal covariance yields ANEES=-3 and100% H coverage for3m error; NaN covariance publishes NaN ANEES and0% coverage. reproduction.json intentionally preserves invalid parent output, not measurement evidence. Current metrics.py:40–61 rejects nonfinite/misaligned/negative-or-unordered epochs and nonsymmetric/non-positive-definite covariance across the entire input history, including pre-score epochs. Valid covariance calculations retain existing inverse expressions. Roundoff asymmetry averaging changes consistency metrics slightly; production navigation metrics remain exactly equal, while NEES/coverage comparisons use rtol1e-10/atol1e-12, with actual deltas recorded in verification.json.

Independent initial review FAIL caught an additional implementation issue: tolerance-level asymmetry plus lower-triangle-only Cholesky can accept an indefinite symmetric part. Current metrics.py:55–58 averages tolerated asymmetry before both validation and scoring. Regression covers that counterexample, valid roundoff asymmetry, zero/negative/NaN/inf/nonsymmetric covariance, malformed shapes/times and an analytical correlated-covariance NEES. The first evidence re-review also rejected a stale exact-equality verifier after covariance averaging. The verifier now distinguishes exact navigation equality from tolerance-level consistency equality; final re-review is recorded separately. This is an evidence-integrity correction, not a navigation improvement. Extreme finite-value overflow and invalid outage-spec validation remain outside this bounded change.

## Reproduction and residual plan

Use OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --seeds 900 178001 178002 --out OUT; then -m results.cc_scheme_audit.production_covariance.verify --evidence EVIDENCE_ROOT. Full pytest and independent code/evidence re-review are recorded in validation.json/reviews.

Residual work: freeze sensor-only startup/refusal behavior under low excitation; jointly calibrate colored-GNSS/slip/residual-bias uncertainty using frozen splits; independently vary alignment/sensors/trajectory and acquire matched-speed field outage tails. No new structural estimator change is justified by the reporting bug. DETECTION remains independently FAIL, confirmed_v08=false. No concrete external execution blocker; this is an honest evidence-limited mid-audit delivery.

Final validation:639 passed in570.99s (9m30s), focused98 passed. Final independent code/evidence review PASS after both FAIL findings were corrected; raw-trace recomputation covered all21 segment summaries. Prior review failures are retained.
