# Whole-scheme audit continuation: production scoring safeguards

Candidate `scheme_scoring_1796048186889680250`, parent `5595975`. MID_AUDIT, new_work=true. DETECTION FAIL; confirmed_v08=false. Read pending handoff and project review.json before coding. Parent reviewed/pushed; only .dsh-prompts untracked. Prior trials are CLOSED. Stage3 evidence preserved.

## Error budget first

Fresh configs/example_sim.yaml, seed900 plus new held-outs177001/177002, duration180s, dt.01, default init_seed0, t_start30s. Same-epoch posterior IMU-origin errors, 0.1s logs. Half-open outages60–90 and120–180; terminal180s correction separate. Complete available subsegments, ten-second bins, H/V, covariance diagnostics and pure-INS priors are in before/budget.json and after/budget.json. No estimator changes; paired equality verification is in validation.json.

|Seed|Segment|Before H m|After H m|Before V m|After V m|H SSE %|
|---:|---|---:|---:|---:|---:|---:|
|900|available|0.886598|0.886598|0.902407|0.902407|0.6388|
|900|available_30_60|0.989350|0.989350|1.185786|1.185786|0.3971|
|900|available_90_120|0.767795|0.767795|0.474157|0.474157|0.2391|
|900|outage_60_90|1.488475|1.488475|0.676636|0.676636|0.8988|
|900|outage_120_180|11.016203|11.016203|0.640390|0.640390|98.4624|
|900|terminal_available|1.386857|1.386857|0.378029|0.378029|0.0026|
|900|overall|7.019110|7.019110|0.762560|0.762560|100.0000|
|177001|available|0.669175|0.669175|0.420110|0.420110|5.8456|
|177001|available_30_60|0.643705|0.643705|0.193458|0.193458|2.7000|
|177001|available_90_120|0.688530|0.688530|0.562257|0.562257|3.0892|
|177001|outage_60_90|1.726415|1.726415|0.253074|0.253074|19.4217|
|177001|outage_120_180|2.394648|2.394648|0.210494|0.210494|74.7327|
|177001|terminal_available|1.611185|1.611185|0.066757|0.066757|0.0564|
|177001|overall|1.751345|1.751345|0.318087|0.318087|100.0000|
|177002|available|1.071786|1.071786|0.555196|0.555196|0.2239|
|177002|available_30_60|0.563768|0.563768|0.739974|0.739974|0.0309|
|177002|available_90_120|1.404025|1.404025|0.264169|0.264169|0.1918|
|177002|outage_60_90|2.047086|2.047086|0.431430|0.431430|0.4078|
|177002|outage_120_180|22.596073|22.596073|0.397294|0.397294|99.3683|
|177002|terminal_available|1.909835|1.909835|0.223378|0.223378|0.0012|
|177002|overall|14.331589|14.331589|0.472987|0.472987|100.0000|

Seed900 long-gap dominance is confirmed; available error is about1m. Historical supplied7.173m overall/28m long-gap peak remain historical, not invented fresh measurements. Current seed900 overall7.019110m and long-gap peak27.684186m reflect the already-reviewed parent. Held-out177002 long-gap H RMSE22.596073m exceeds the15m planning scale below. New held-outs are descriptive, default warm-start draws; they do not establish independent operational alignment tails.

|Seed|GNSS H/V RMS m|Pure INS30s H RMS/end m|Pure INS60s H RMS/end m|Mean speed30/60 m/s|
|---:|---|---|---|---|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|177001|1.422/2.017|6.245/14.738|19.294/46.392|6.918/8.452|
|177002|1.509/1.994|4.066/10.939|43.111/122.766|7.588/2.822|

## Units, physical expectations and fair targets

GNSS sigma_h1m is per horizontal axis, sigma_v2m, mp_sigma.5m and tau30s. Stationary GNSS-only H expectation sqrt(2*(1+.25))=1.581m and V sqrt(4+.25)=2.062m; actual multipath starts at zero and is colored. GNSS residuals above score antenna truth p+Rlever, whereas online errors score IMU origin. No GNSS-only fixes exist within gaps; interpolation would invent aiding.

Code resolves gyro_bias_sigma30 as deg/h (sim.py:208, 1.45444e-4rad/s) and accel_bias_sigma5 as mg (sim.py:209, .04905m/s²). ARW.3deg/sqrt(h) becomes8.72665e-5rad/sqrt(s); VRW.1m/s/sqrt(h) becomes.00166667m/s/sqrt(s) at sim.py:51–59. Bias walks use sqrt(dt), white samples density/sqrt(dt), with extra speed-dependent vibration at sim.py:210–214. One-axis unestimated-bias endpoint scales30/60s: accel22.073/88.290m; gyro through gravity6.421/51.365m; ARW through gravity.944/5.338m; VRW.158/.447m. Components are neither observed online errors nor quantities to add directly. Raw INS above starts at exact entry truth, integrates raw unknown biases, and includes endpoint propagation before reacquisition.

60s at20m/s covers1.2km, reasonable as a demanding MEMS test; a universal sub-metre online target is unsupported. vmax20 is a ceiling, measured means above differ. Practical planning scales from accumulated evidence: available H about.7–1.5m, V.2–1.5m; 30s constrained H1–5m, 60s H5–15m, V.2–2m. Prior held-outs exceed these scales, so these are expectations, not acceptance ceilings or validated guarantees. Independent matched-speed/maneuver field data are needed for achievable tail targets.

## End-to-end correctness audit

- Truth/IMU: sim.py:169–194 uses ENU navigation, FLU body, body-to-nav matrices, inverse discrete mechanization. filters.py:33–45 applies old-attitude acceleration, second-order position, velocity then right rotation increment. Matrix states mean no quaternion ordering applies. Constant gravity sim.py:17 matches filter; default Earth rotation omitted in both. Optional fixed-tangent Earth/Coriolis inversion sim.py:177–194 matches mechanization, but geodetic transport is absent. Shared inverse integration is optimistic truth generation, a scenario limitation rather than a new unit/frame bug.
- GNSS: sim.py:218–243 validates rate, rounds epochs to IMU grid and evolves colored multipath with actual spacing, including gaps. +Rlever sign/frame matches filters.py:122 and invariant Jacobian:282–286. Pipeline input alignment validation:164–236 and propagation:360 use IMU[k] to reach k+1 before same-epoch updates at:523. White nominal measurement variances at pipeline.py:218–222 despite colored MP remains model mismatch. No new lever/timing bug established.
- InEKF: filters.py:93–104 subtracts biases, first-order Phi/Qd; :105–117 Joseph covariance plus finite-injection reset. Invariant F/G:233–255, additive body biases:257–265, group reset:267–280, body-velocity attitude cancellation:288–291 and physical position projection:293–297 retain tested conventions. Process noise uses nominal12m/s vibration at:56–66, an approximation. Maneuvers control bias/heading observability; NHC gives no independent forward-speed measurement. Existing discretization/model trials do not justify a production tuning change here.
- Alignment: pipeline.py:132–159 samples truth-relative warm start and zero bias mean with a larger covariance. This is a benchmark assumption, not deployable sensor-only alignment. Fresh seeds here vary sensors/trajectory, not init_seed.
- Constraints: pipeline.py:315 chooses lateral/vertical NHC; :507 applies update. sim.py:171–173 slip/vertical motion makes exact zero approximate. Guarded ZUPT:377–388 and odometry:389 exist but are inactive for example_sim. No evidence that another NHC-sigma tweak dominates.
- Outage/metrics: invalid GNSS skipped at pipeline.py:523 while propagation/NHC continue. Same-epoch truth and position covariance logged:634–642. t_start30 applied in all budgets. Terminal180s recovery is outside half-open gap. No online backward/RTS smoother exists; any future manifold RTS must retain transition/cross covariances and report separate offline metrics. Final-gap future aiding is minimal.

## Confirmed new reporting bugs and fixes

1. Parent ccgins/metrics.py:37–50 computes empty-window means when t_start exceeds the log, is NaN/+inf, or the log is empty; result includes NaN RMSE/NEES/coverage and warnings. Negative/-inf starts also silently bypass intended scoring semantics. reproduction.json records parent output (NaN tokens deliberately preserve the faulty result; it is not valid measurement evidence). Current metrics.py:38–42 rejects invalid starts and empty scoring masks with ValueError. Terminal-only valid scoring remains allowed. This extends prior audit-script guards to the production summarizer; it does not claim old recorded traces were invalid.
2. Parent metrics.py:53 builds suffixes by traversing outages (and outage_suffix traverses it again), then :54 traverses again to score. A one-shot iterator is exhausted and all outage metrics disappear. Current metrics.py:44 materializes once. Repeated durations retain independent labels. Existing list-config behavior is unchanged.

Seven new regression cases cover invalid starts, empty logs, terminal scoring and iterator/list equivalence with repeated durations and truncated scoring. Before/after navigation and budgets must remain identical; this repairs evidence integrity, not accuracy. General malformed-history/covariance/overflow validation of production summarize remains out of scope.

## Review, regression and remaining work

Independent code review PASS; full regression621 passed in 85.10s (0:01:25). Evidence review is recorded under reviews/. No accuracy promotion. No RTS or odometer was added without evidence. This is a bounded reporting fix and whole-scheme evidence refresh, not completion of the overall audit.

Residual plan: freeze deployable sensor-only startup/refusal behavior; validate joint15D initialization and colored-GNSS/process/NHC covariance on a frozen training split; then independent matched-speed field outage tails with unconditional failures reported. Do not tune on opened held-outs. DETECTION remains a separate unresolved gate. No external execution blocker; stopping at an evidence boundary with substantive operational work remaining.
