# Whole-scheme audit: startup service availability

Candidate `scheme_startup_service_1796026902035906509`; parent `d0c9834`. MID_AUDIT. DETECTION FAIL; confirmed_v08=false. No production estimator or configuration change.

Read pending handoff and project manifest before coding. HEAD matched origin/main; only .dsh-prompts/ untracked. Prior reviewed/pushed work and negative trials are CLOSED. No inherited unfinished tracked work.

## Error budget FIRST

Fresh measurement preceded edits: configs/example_sim.yaml, duration180s, t_start30s; seed900 and frozen fresh held-outs169001/169002. Same-epoch IMU-origin posterior errors at10Hz. Outages are half-open [60,90),[120,180); terminal180s fix is scored separately. Complete vertical, segment, GNSS-reference, pure-INS, analytical-prior and10s-bin evidence is in before/budget.json.

|Seed|Segment|H RMSE m|V RMSE m|H max m|H SSE %|
|---|---|---:|---:|---:|---:|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|overall|7.019110|0.762560|27.684186|100.000|
|169001|available|1.028583|0.600474|2.651713|2.110|
|169001|outage_60_90|3.446993|0.588898|5.266300|11.831|
|169001|outage_120_180|6.573706|0.198036|21.909165|86.058|
|169001|overall|4.480214|0.478918|21.909165|100.000|
|169002|available|1.359257|0.407313|3.364600|14.716|
|169002|outage_60_90|0.998004|0.300773|2.007990|3.960|
|169002|outage_120_180|3.197960|0.963589|5.743292|81.324|
|169002|overall|2.242074|0.675028|5.743292|100.000|

Seed900 long-gap dominance is confirmed at98.462% horizontal SSE. Supplied historical7.173m/28m remains historical; current seed900 overall7.019110m/peak27.684186m does not redefine it. Available <=1m is a useful hypothesis, not a guarantee: seed169002 available H1.359257m.

|Seed|GNSS H/V RMS m|Raw INS30 H RMS/end m|Raw INS60 H RMS/end m|Raw INS30/60 V RMS m|Mean gap speeds m/s|
|---|---:|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|17.061/71.524|10.131/8.954|
|169001|1.483/1.822|4.269/8.314|14.774/36.511|3.428/7.354|14.467/16.688|
|169002|1.928/1.925|5.367/11.376|21.424/49.251|1.298/3.251|17.245/6.811|

## Physical scales and scenario fairness

Code resolves units: ccgins/sim.py:208 converts30deg/h to1.45444e-4rad/s; :209 converts5mg to0.04905m/s². ARW0.3deg/sqrt(h) and VRW0.1m/s/sqrt(h) divide by60 in sim.py:51–60. Bias walk scales sqrt(dt), white densities divide sqrt(dt), and speed-dependent vibration adds sample standard deviations (:210–214). One-axis unestimated acceleration-bias endpoints are22.0725/88.29m at30/60s; gyro-tilt/gravity endpoints6.42063/51.36504m. These are unaided approximations; actual pure INS above starts at exact truth at each gap, retains noisy biases, and is not an online achievable target.

GNSS sigma_h1m is per axis, sigma_v2m, mp_sigma0.5m with30s time constant. Stationary nominal H/V RMS including MP is1.581/2.062m. Finite-drive MP starts at zero and is correlated. GNSS-only has no fixes inside outages: no interpolated outage accuracy is fabricated.

A60s gap at20m/s covers1.2km. This is a useful demanding online test for this IMU grade, but a universal sub-metre requirement is unsupported. vmax20 is not constant20: measured gap speeds above are lower. Provisional planning scales remain available H1–2m,30s a few metres (5m descriptive screen),60s order10m (15m descriptive screen), aided V a few metres. These are development objectives, not calibrated tail guarantees or acceptance gates. Available <=1m is evaluated separately from the2m service screen.

## End-to-end correctness reassessment

No new production defect established. Previously corrected defects and negative ablations remain closed; this round adds evidence about the operational startup limitation.

- Truth/IMU: sim.py:168–197 uses body-to-ENU rotation matrices, FLU body velocity, old-attitude acceleration and second-order position. filters.py:33–45 agrees on integration order, gravity and optional Earth rotation/Coriolis. No quaternion ordering exists on this path. Default local gravity[0,0,-9.81] and absent Earth rotation are matched assumptions; curvature/transport and independent truth integration are absent. Inverting the filter mechanization is closure evidence, not independent physical validation.
- GNSS: sim.py:218–247 validates noise/rate/lever and rounds epochs to the IMU grid, using actual-spacing correlated MP; :243 adds +R*body_lever. filters.py:122 predicts the same antenna point and :282 uses its invariant Jacobian. audit_scheme.py:88 separately scores antenna GNSS residuals; online errors use the IMU origin. No fresh lever sign/frame/timing bug found.
- InEKF: filters.py:93–102 subtracts estimated body biases, applies first-order Phi and Qd; :105 uses Joseph covariance update. :233–255 implements invariant process and bias coupling, :257–279 group injection/reset, :293 physical position covariance, :303 initial covariance transform. Nominal-speed white process noise (:56) and white GNSS covariance leave model/correlation approximations; prior ablations do not justify changing them from this evidence.
- Constraints/observability: pipeline.py:416–421 uses lateral/vertical zero body velocity; simulated slip/vertical motion remains at sim.py:170–174. Forward velocity is not directly constrained by NHC, and bias/tilt/heading separation needs maneuvers and GNSS excitation. Optional ZUPT/odometer branches at pipeline.py:371–399 are off in this config. No additional wheel measurement is supplied. No NHC sigma trial performed.
- Initialization: pipeline.py:132–158 and :276 use truth-relative warm start with fixed covariance and zero bias means, limiting operational conclusions. Experimental sensor_start at scripts/audit_causal_navigation.py:25–48 assumes an assured stop[0,4.9), forward travel, local ENU/no Earth and uncalibrated diagonal joint prior. Trailing GNSS velocity omits rotational lever velocity; no operational claim is made. Shared mean/position/course correlations are not calibrated.
- Outages/scoring: pipeline.py:523 excludes invalid GNSS while propagation/NHC continue; :634 logs posterior against same-epoch truth. Initial30s is excluded and final180s recovery is separate. No RTS smoother exists; any future manifold RTS must retain transition/cross covariance and report offline metrics separately. It cannot be mixed into this online result.

## New bounded work: startup service measurement

Earlier navigation diagnostic scripts/audit_causal_navigation.py parent:100–124 saved each startup/refusal, but no aggregate service denominator. This was a reporting limitation, not a confirmed navigation bug. Added scripts/audit_startup_service.py and integrated incremental summaries. Every attempted drive remains in the service denominator; refusals have no invented trajectory/error. Conditional accuracy and paired RMSE differences use only available startups. Refused drives never count as service passes. Screens2/5/15m are frozen from prior audit objectives and are not fitted to this split. Counts are run-weighted, not pooled epochs. The helper checks matching segment epoch counts; exact timestamp identity is guaranteed by the caller's original10Hz grid, start before30s, and shared scoring bounds, not inferred from counts alone.

Fresh frozen split169001–169008 is summarized separately from the seed900 anchor. Warm baseline retains default init_seed0, so these are independent scenario/sensor draws, not independent warm-start perturbations. No prior fitted or estimator promoted. Eight held-out scenarios can reveal failures; they cannot establish tail reliability or a deployable startup contract.

## Measured startup service outcomes

|Seed|Startup s/status|Segment|Warm H/V RMSE m|Sensor H/V RMSE m|Sensor H max m|
|---|---|---|---:|---:|---:|
|900|10|available|0.887/0.902|0.838/1.004|1.589|
|900|10|outage_60_90|1.488/0.677|1.258/0.904|2.644|
|900|10|outage_120_180|11.016/0.640|11.398/0.734|28.247|
|169001|10|available|1.029/0.600|1.059/0.848|2.678|
|169001|10|outage_60_90|3.447/0.589|3.574/0.691|5.669|
|169001|10|outage_120_180|6.574/0.198|7.543/0.255|24.381|
|169002|10|available|1.359/0.407|1.458/0.563|3.561|
|169002|10|outage_60_90|0.998/0.301|1.799/0.443|3.808|
|169002|10|outage_120_180|3.198/0.964|3.498/1.042|6.177|
|169003|unavailable before30s|all|see navigation.json|unavailable|unavailable|
|169004|unavailable before30s|all|see navigation.json|unavailable|unavailable|
|169005|10|available|0.761/0.309|0.738/0.435|1.556|
|169005|10|outage_60_90|3.094/0.245|3.782/0.356|10.889|
|169005|10|outage_120_180|0.788/0.250|0.855/0.235|1.661|
|169006|10|available|1.345/0.312|1.352/0.462|2.528|
|169006|10|outage_60_90|0.993/0.389|1.048/0.476|2.232|
|169006|10|outage_120_180|3.125/0.606|2.639/0.726|2.933|
|169007|unavailable before30s|all|see navigation.json|unavailable|unavailable|
|169008|unavailable before30s|all|see navigation.json|unavailable|unavailable|

Held-out startup available 4/8; unavailable 4/8. All-three-screen service passes 4/8. No missing drive was dropped or assigned zero error.

|Segment|Screen H RMSE m|Warm passes/all8|Sensor passes/available|Sensor passes/all8|Paired H RMSE delta min/median/max m|
|---|---:|---:|---:|---:|---:|
|available|2|8/8|4/4|4/8|-0.023/0.019/0.099|
|outage_60_90|5|8/8|4/4|4/8|0.055/0.408/0.801|
|outage_120_180|15|8/8|4/4|4/8|-0.486/0.184/0.969|

Positive paired deltas mean sensor startup is worse than warm start. The comparison changes initialization, not the production estimator; it is not a before/after production accuracy gain. This small held-out split cannot calibrate the unvalidated startup prior or establish refusal/tail probabilities. Complete per-drive available subsegments,10s bins, vertical metrics and consistency are in navigation/navigation.json; sensor signed traces are in its causal_*.npz files.

## Paired production verification and residual plan

Production before/after budget JSONs and signed traces are exactly equal on900/169001/169002; validation.json contains SHA256s. No production bug was confirmed or fixed in this round. The justified change is audit instrumentation exposing service availability alongside conditional accuracy; no structural estimator improvement was promoted.

Residual work: freeze an operational sensor-only startup/refusal protocol with independently assured stop and direction/mount metadata; calibrate its full joint15D prior on a separate split, then evaluate unconditional service and conditional segment errors on a new frozen split. Current eight opened draws are now evidence, not future calibration hold-outs. Validate matched-speed/maneuver outage tails and uncertainty on independent real recordings. Consider joint colored-GNSS/process/constraint changes only with paired evidence. Optional manifold RTS remains separate offline work. DETECTION remains independently FAIL; confirmed_v08=false. Whole audit remains MID_AUDIT, without an execution blocker.

Execution: system python alias unavailable; used existing /tmp/ccgins-accuracy-venv. Restarted navigation/after-budget/regression with BLAS threads limited to1 after oversubscription; complete final outputs supersede partial runs. No other repository modified.

Evidence root: `/workspace/ccgins-v08/results/cc_scheme_audit/startup_service_1796026902035906509/`. Paths to budget/navigation evidence in this report are relative to that external root. Compact summary/validation are tracked under results/cc_scheme_audit/startup_service/.

Reproduction (existing project environment; no dependencies changed):

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --out /tmp/scheme-budget --seeds 900 169001 169002
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_causal_navigation --out /tmp/startup-service --seeds 900 169001 169002 169003 169004 169005 169006 169007 169008
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m pytest -q
```

The navigation command emits an incremental pooled startup_service_summary. To reproduce the separate held-out summary, apply scripts.audit_startup_service.summarize to navigation.json rows with seed!=900; apply it to seed==900 for the anchor. These disjoint summaries are retained in summary.json.

Full regression:562 passed in81.78s. Independent code review PASS; final evidence verdict is retained under /workspace/ccgins-v08/reviews/startup_service_1796026902035906509_evidence.md.
