# Whole-scheme audit: sensor-initialized online navigation

Candidate `scheme_causal_start_navigation_1796007150069049572`; parent `8910c9a`. MID_AUDIT. DETECTION remains FAIL; confirmed_v08=false. No accuracy promotion or V0.8 claim.

## Measured error budget first

Unmodified configs/example_sim.yaml: seed900 plus new held-out161001/161002,180s,100Hz, scoring t>=30s. Per-segment H/V are metres. The production before/after budgets and signed traces are identical on all three seeds (paired_verification.json). Terminal180s is a GNSS recovery epoch, separately reported; outage masks are half-open.

|Seed|Segment|Before H|After H|Before V|After V|H SSE share|
|---|---|---:|---:|---:|---:|---:|
|900|available_30_60|0.989350|0.989350|1.185786|1.185786|0.397%|
|900|outage_60_90|1.488475|1.488475|0.676636|0.676636|0.899%|
|900|available_90_120|0.767795|0.767795|0.474157|0.474157|0.239%|
|900|outage_120_180|11.016203|11.016203|0.640390|0.640390|98.462%|
|900|terminal_available|1.386857|1.386857|0.378029|0.378029|0.003%|
|900|overall|7.019110|7.019110|0.762560|0.762560|100.000%|
|161001|available_30_60|0.884469|0.884469|1.393630|1.393630|4.002%|
|161001|outage_60_90|1.272353|1.272353|2.606209|2.606209|8.281%|
|161001|available_90_120|0.980811|0.980811|1.319236|1.319236|4.921%|
|161001|outage_120_180|2.844797|2.844797|0.217101|0.217101|82.793%|
|161001|terminal_available|0.449204|0.449204|0.349402|0.349402|0.003%|
|161001|overall|1.976692|1.976692|1.453447|1.453447|100.000%|
|161002|available_30_60|0.783268|0.783268|1.556671|1.556671|0.255%|
|161002|outage_60_90|1.134833|1.134833|0.610608|0.610608|0.535%|
|161002|available_90_120|0.789224|0.789224|0.754389|0.754389|0.259%|
|161002|outage_120_180|10.915954|10.915954|0.399938|0.399938|98.948%|
|161002|terminal_available|1.792219|1.792219|1.205436|1.205436|0.004%|
|161002|overall|6.938163|6.938163|0.858773|0.858773|100.000%|

Seed900 combined available H=.886598m, short gap1.488475m, long gap11.016203m; long gap contributes98.462% of H SSE and peaks at27.684186m. Overall H=7.019110m. The hypothesis of long-gap domination is supported. Historical7.173m overall/~28m peak remain prior baseline reports; they are not new measurements of historical code. Available H across the three seeds=.887/.933/.789m; these draws support an order-one-metre expectation, not a universal <=1m guarantee.

GNSS sigma_h=1m per horizontal axis, sigma_v=2m, mp_sigma=.5m. Stationary antenna-only RMS expectation is H=sqrt(2*(1+.25))=1.581m and V=sqrt(4+.25)=2.062m. MP begins at zero and is temporally correlated. Measured GNSS-only H/V:900=1.427352/2.124529m;161001=1.607622/2.216366m;161002=1.516142/2.297384m. This scores antenna residuals; filter scoring is the IMU origin at identical epochs.

### Pure INS comparison and realistic objectives

Code resolves gyro_bias_sigma30 as deg/h (1.45444e-4rad/s) and accel_bias_sigma5 as mg (.04905m/s²), not SI inputs: ccgins/sim.py:208-209. ARW .3deg/sqrt(h) converts by pi/180/60; VRW .1m/s/sqrt(h) by1/60 (sim.py:55-58); samples divide by sqrt(dt), bias walks multiply sqrt(dt) (sim.py:210-214). Default extra gyro/accel bias walks and speed-dependent vibration also contribute (sim.py:40-43).

One-axis flat-motion unestimated acceleration-bias endpoint scale bT²/2=22.073/88.290m at30/60s; gyro tilt gbT³/6=6.421/51.365m. Independent-axis prior including all six error terms and20m/s vibration gives horizontal endpoint RMS33.082/146.015m. This is a raw prior with exact initial pose/velocity, not the aided posterior forecast. Fresh seed900 exact-truth-initialized unaided INS H RMSE9.458/42.694m and endpoint21.390/101.889m at30/60s; V endpoints37.583/160.128m. Actual mean gap speeds10.131/8.954m/s. JSON includes all seeds, terms and actual durations. No aiding or oracle bias removal in this INS diagnostic.

A60s gap at20m/s spans1.2km: a reasonable MEMS stress test but not evidence that sub-metre online positioning is feasible. vmax is a cap, not the actual speed. Provisional objectives: GNSS-aided H roughly1–1.5m;30s NHC-aided gap H a few metres (5m screening objective);60s H order10m (15m screening objective), with maxima and failures reported. GNSS-only H~1.6m/V~2.1m. Vertical constrained errors can still reach several metres (held-out short-gap V2.606m here); no universal1m vertical target. These are engineering objectives, not validated percentile gates. Three seeds cannot certify tails.

## New work: causal startup through the online filter

Previous startup diagnostics stopped at attitude feasibility. New scripts/audit_causal_navigation.py:25-48 constructs a complete sensor-only initial mean at the first accepted course epoch: transported gravity from presumed stationary[0,4.9), measured gyro, trailing GNSS regression course/velocity, current antenna fix minus R*lever. Zero initial biases. Fixed untuned diagonal physical prior (tilt3deg, yaw10deg, velocity2m/s, position3/3/5m; gyro40deg/h and accel8mg) is transformed by make_filter to invariant coordinates (filters.py:303-318). Stop assurance and forward travel are assumptions; the mean uses no truth, future samples or injected biases.

Initial velocity is a trailing antenna regression, neither instantaneous endpoint velocity nor rotational-lever-corrected IMU velocity (script:39-42). Shared fix/course/velocity correlations are absent from the diagonal initial covariance. Its calibration is unproven. replay omits every fix through initialization to avoid counting these measurements twice (script:51-67). No history is replayed as independent observations. Warm-start reference replay matches batch positions exactly on every seed. Full state startup, delay, covariance and NHC burn-in change together: the following is a policy comparison, not attitude-only causal attribution.

|Seed|Segment|Warm start H|Sensor start H|Warm start V|Sensor start V|
|---|---|---:|---:|---:|---:|
|900|available|0.886598|0.837902|0.902407|1.003756|
|900|outage_60_90|1.488475|1.257963|0.676636|0.903592|
|900|outage_120_180|11.016203|11.397953|0.640390|0.734191|
|900|overall|7.019110|7.247628|0.762560|0.884348|
|161001|available|0.933286|0.948161|1.355888|1.488514|
|161001|outage_60_90|1.272353|1.564589|2.606209|2.815114|
|161001|outage_120_180|2.844797|2.942163|0.217101|0.191504|
|161001|overall|1.976692|2.075921|1.453447|1.576621|
|161002|available|0.788992|0.716407|1.223148|0.978889|
|161002|outage_60_90|1.134833|1.426486|0.610608|0.507451|
|161002|outage_120_180|10.915954|14.087688|0.399938|0.660168|
|161002|overall|6.938163|8.941169|0.858773|0.780610|

All three starts are available at10s. Overall H regresses on all three seeds; held-out161002 long-gap H grows10.916→14.088m with31.226m peak. No production promotion is justified. Startup_errors are truth-scored only after freezing the sensor state; they never feed navigation. The JSON also records per-segment covariance consistency and10s bins, with explicit terminal recovery. Epoch coverage is descriptive for correlated trajectories, not independent confidence trials.

## End-to-end correctness audit and boundaries

- Truth/IMU synthesis: sim.py:1-5,174-196 and filters.py:33-46 use local ENU/FLU, body-to-nav rotation matrices, old-attitude acceleration, second-order position then SO(3) attitude propagation. No quaternion ordering in this path. Simulator inverts filter mechanization, so zero-noise closure is self-consistency rather than independent physical validation. Default fixed gravity[0,0,-9.81] and absent Earth rotation are internally consistent; configured Earth includes nav rotation/Coriolis. Fixed tangent approximation omits transport/curvature.
- GNSS: sim.py:218-247 validates units, rate, lever and half-open outages; +R*lever matches filters.py:122-124. Multipath evolves at actual rounded grid period. First multipath state is zero. Filter nominal R omits colored MP and uses a white-noise approximation. Rate quantization and missing cross-time covariance are model limitations, not newly demonstrated sign/timing bugs.
- InEKF/bias observability: filters.py:233-255 has right-invariant SE_2(3) errors, body additive biases and gravity/Earth coupling; :257-286 injects manifold correction, resets covariance and models antenna Jacobian. Bias observability depends on motion through cross covariance; straight constant-speed heading/forward bias combinations remain weakly observed. No new Jacobian sign defect established. Do not infer observability of every bias from low RMSE.
- Process covariance: filters.py:93-102 uses first-order Phi=I+Fdt, Qd=GQcGᵀdt. This remains a100Hz approximation. Nominal12m/s noise (filters.py:56-66) mirrors additive simulator vibration amplitudes at that speed, not actual unknown road vibration. Prior higher-order/reset/colored-noise investigations remain closed evidence; no new evidence justifies a structural change here.
- Constraints: pipeline.py:371-399 supports guarded ZUPT and optional independent wheel data, absent in this YAML. :417-421 fixed NHC observes lateral/vertical body velocity; filters.py:288-291 invariant attitude cancellation is intentional. Truth sim.py:169-173 has small slip/vertical motion, so NHC is approximate. No forward-speed observation is available. No tiny sigma trial or invented odometer was introduced.
- Alignment: pipeline.py:132-159 uses truth-relative sampled initial errors, not deployable alignment. The new diagnostic closes only end-to-end feasibility under externally assured stop and forward travel. It does not prove an autonomous stop detector, heading certainty or joint initial covariance.
- Outages/timing/scoring: pipeline.py:523 gates GNSS while propagation and NHC continue; logging:634-646 is same-epoch IMU-origin scoring. scripts/audit_scheme.py:16-76 masks t_start, half-open gaps and terminal recovery, with global SSE normalization. At180s a valid GNSS update occurs; it is excluded from the60s outage. New replay preserves original10Hz score epochs. Whole scoring window has1501 epochs for both arms.
- Smoothing: no RTS is implemented in this online path; no offline score is claimed. Any future manifold RTS must log transitions/cross covariance and report separately. The terminal gap has only a terminal recovery fix, little future information.

No new production implementation bug was confirmed in this bounded audit; therefore no speculative filter fix is presented. Existing defects and corrections remain in preserved earlier reports with parent file/line evidence. New work is diagnostic code, causality/lever/measurement-reuse tests and fresh measured evidence.

## Validation and residual plan

Independent review: /workspace/ccgins-v08/reviews/causal_start_navigation_1796007150069049572.md, PASS including incremental re-review. Reviewer independently verified future poisoning with the actual selector, segment partitions, saved-trace RMSE and three-seed reference equality;45 focused tests passed. Full regression outcome is in regression.json/pytest.log. Before/after byte identity is recorded in paired_verification.json. Only intended script, tests and report are committed; raw logs and prompt/demo files excluded.

Reproduce with /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --out <before-or-after> --seeds 900 161001 161002, then python -m scripts.audit_causal_navigation --out <navigation>. Config defaults are frozen in the script; no held-out tuning.

Residual plan: establish a synchronized instantaneous velocity/lever model and correlated initial covariance on validation seeds, freeze before larger independent held-out startup/drive ensembles; compare matched entry maneuvers to separate excitation and duration effects; calibrate joint covariance under colored GNSS/speed vibration; validate outage tails on independently calibrated real recordings. Optional RTS is a separate offline study. No data/approval blocker; the concrete limit is uncalibrated startup assumptions and insufficient independent field/tail evidence. This round is a bounded MID_AUDIT delivery, not completion of operational validation. DETECTION remains FAIL and its gate is unchanged.

## Seed900 error versus time (online, metres)

|Epoch interval|Warm H RMS|Sensor-start H RMS|
|---|---:|---:|
|30.0–40.0|1.342|1.238|
|40.0–50.0|0.793|0.673|
|50.0–60.0|0.712|0.618|
|60.0–70.0|0.268|0.604|
|70.0–80.0|1.581|1.722|
|80.0–90.0|2.019|1.191|
|90.0–100.0|0.895|0.921|
|100.0–110.0|0.775|0.785|
|110.0–120.0|0.606|0.608|
|120.0–130.0|0.861|0.860|
|130.0–140.0|2.153|2.269|
|140.0–150.0|3.957|4.232|
|150.0–160.0|7.093|7.534|
|160.0–170.0|12.995|13.567|
|170.0–180.0|22.089|22.691|
|180.0 recovery|1.387|1.325|

Final regression: 514 passed in 256.45s (0:04:16). Production before/after budget JSON and signed traces are identical on all three seeds.
