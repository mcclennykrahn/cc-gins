# Whole-scheme audit: outage scoring contract and fresh held-out budgets

Candidate `scheme_outage_contract_1796050386149304177`; parent `d616ec38e515b1fd43c99acf852c1ca2f21472b9`. New work, **MID_AUDIT**. DETECTION FAIL, confirmed_v08=false. No estimator tuning, accuracy promotion or V0.8 claim.

Handoff and project review.json/completed.md checked first. Parent is reviewed/pushed and matches origin/main. Only .dsh-prompts was untracked; no genuinely incomplete implementation inherited. Closed negative trials remain closed. Prior Stage3 and audit evidence preserved.

## Error budget measured before edits

Unmodified configs/example_sim.yaml: seed900 plus fresh held-outs179001/179002, duration180s, dt.01s, scoring t_start30s. Native synthetic truth-relative init_seed0, online InEKF/NHC, no smoothing. Same-epoch posterior IMU-origin position errors logged at0.1s. Half-open gaps[60,90),[120,180); epoch180 is a separate reacquired fix. Before measurement completed before editing production code. The after run repeats the same config/seeds.

|Seed|Segment|Before H RMSE m|After H RMSE m|Before=after V RMSE m|H SSE %|
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|1.488475|0.676636|0.8988|
|900|outage_120_180|11.016203|11.016203|0.640390|98.4624|
|900|available|0.886598|0.886598|0.902407|0.6388|
|900|overall|7.019110|7.019110|0.762560|100.0000|
|900|available_30_60|0.989350|0.989350|1.185786|0.3971|
|900|available_90_120|0.767795|0.767795|0.474157|0.2391|
|900|terminal_available|1.386857|1.386857|0.378029|0.0026|
|179001|outage_60_90|2.977369|2.977369|0.326670|60.5715|
|179001|outage_120_180|1.375599|1.375599|0.410893|25.8593|
|179001|available|0.995633|0.995633|0.706426|13.5692|
|179001|overall|1.710286|1.710286|0.537244|100.0000|
|179001|available_30_60|1.147578|1.147578|0.939655|8.9984|
|179001|available_90_120|0.817121|0.817121|0.339227|4.5622|
|179001|terminal_available|0.613531|0.613531|0.716535|0.0086|
|179002|outage_60_90|0.971335|0.971335|2.006081|3.9391|
|179002|outage_120_180|3.282491|3.282491|1.325906|89.9689|
|179002|available|0.853446|0.853446|0.721674|6.0920|
|179002|overall|2.187976|2.187976|1.309813|100.0000|
|179002|available_30_60|0.602974|0.602974|0.625836|1.5179|
|179002|available_90_120|1.042293|1.042293|0.805553|4.5356|
|179002|terminal_available|1.662735|1.662735|0.912488|0.0385|

Seed900 confirms the final-gap hypothesis:98.4624% of horizontal squared error. Available H0.886598m is metre-scale; overall7.019110m and final-gap peak27.684186m are newly measured. Supplied historical7.173m overall/~28m peak are historical only. Heldout179001 instead has60.5715% of H SSE in the short gap and25.8593% in the long gap, so final-gap dominance is scenario dependent. These three trajectories do not establish independent tail guarantees.

|Seed|GNSS-only H/V RMSE m|Truth-start pure INS30s H RMSE/end m|Pure INS60s H RMSE/end m|Gap mean speed30/60 m/s|
|---:|---|---|---|---|
|900|1.427352/2.124529|9.458108/21.390072|42.694049/101.888813|10.131/8.954|
|179001|1.579696/2.061263|23.692792/50.950813|82.857619/173.525048|14.580/8.761|
|179002|1.627781/2.021645|18.278749/40.165536|60.968808/137.729818|14.571/14.863|

GNSS-only uses antenna truth p+Rlever on valid epochs; there is no GNSS-only solution during a gap. Pure INS starts exactly at each gap's truth state and retains unknown measured sensor biases, without NHC/GNSS; it is an optimistic initialization control, not the online filter.

Seed900 versus time (all seeds' bins and signed histories supplied in before/after):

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

## Physical scale and fair targets

configs/example_sim.yaml fixes GNSS sigma_h1m per axis, sigma_v2m, mp_sigma.5m, mp_tau30s. Stationary white+MP radial H RMS sqrt(2*(1+.25))=1.581m; V sqrt(4+.25)=2.062m. Actual MP starts at zero. Averaging can improve online position, but colored MP limits independent-fix averaging.

Code resolves the requested bias units: sim.py:208 uses gyro_bias_sigma*DEG/3600 (30deg/h=1.45444e-4rad/s); :209 uses accel_bias_sigma*1e-3*9.81 (5mg=.04905m/s²). sim.py:51–60 converts ARW.3deg/sqrt(h) to8.72665e-5rad/sqrt(s), VRW.1m/s/sqrt(h) to.00166667m/s/sqrt(s), and the bias walks. White samples scale1/sqrt(dt), walks sqrt(dt), while speed vibration is added in sample-standard-deviation units at :210–214. The filter mirrors that sum using a nominal speed (filters.py:56–66); actual speed variation remains a mismatch, not a newly proved unit bug.

Single-axis, unestimated-bias endpoint scales for30/60s: acceleration bias .5*b_a*t² =22.073/88.290m; gyro bias gravity coupling g*b_g*t³/6 =6.421/51.365m; gyro ARW gravity scale g*N_g*t^2.5/sqrt(20)=.944/5.338m; acceleration VRW N_a*t^1.5/sqrt(3)=.158/.447m. These separate flat-model scales exclude vibration and walks and must not be summed as independent measured components. Maneuvers and NHC reduce drift substantially compared with unaided INS, without making forward speed independently observed.

Practical planning scales from existing synthetic evidence: available H roughly.7–1.5m, V.2–1.5m; constrained30s H1–5m;60s H5–15m; gap V.2–2m. These are descriptive engineering targets, not pass gates: heldout179002 short-gap V2.006m already slightly exceeds the V band, and previous closed held-outs exceed the H bands. A60s/20m/s gap spans1.2km, a reasonable MEMS stress test but unsupported as a universal sub-metre online target. Required config vmax20 is a ceiling, not actual cruise; measured speeds above are often lower. Independent matched-speed field evidence is still missing.

## End-to-end correctness re-examination

- Simulator/frame/integration: sim.py:168–194 builds body-to-ENU rotation matrices and FLU velocities, synthesizing specific force and gyro by inverting filters.py:33–45. Old-attitude acceleration, second-order position, velocity, then right attitude rotation agree. There is no quaternion state/order. Constant -9.81 gravity and omitted Earth rotation agree in the default. Optional Earth rotation/Coriolis inverse at sim.py:177–192 matches mechanize, but fixed tangent geometry is not a full geodetic transport model. Shared inverse truth/filter dynamics is optimistic; no new frame/sign/integration defect demonstrated.
- GNSS: sim.py:218–247 validates payloads/windows, starts fixes after the first IMU interval, evolves correlated multipath at actual rounded GNSS epochs including outages and adds +Rlever. filters.py:122–124 predicts the same antenna point and lever sign. pipeline.py:166–236 validates epoch/index alignment; scoring uses IMU origin at :639–644. White nominal R omits MP temporal correlation, a remaining uncertainty limitation rather than a newly proved lever/timing bug.
- InEKF: filters.py:93–102 subtracts estimated body biases, uses first-order Phi and Qd=GQcG.T*dt; :233–255 contains invariant Jacobians and bias/noise maps. :257–265 injects the SE_2(3) correction and additive biases; :105–118 uses Joseph covariance and finite-injection reset. Existing closed process/noise/observability ablations remain evidence. No dominant discretization bug or justified new sigma trial found in this bounded review. Heading/bias observability depends on maneuvers; NHC supplies no independent forward-speed reference.
- Constraints: pipeline.py:315 selects lateral/vertical body velocity and :507 applies pseudo updates. This approximates nonzero synthetic slip/vertical speed (sim.py:171–173); treating correlated repeated constraints as independent limits calibration. Guarded ZUPT at pipeline.py:370–388 and odometry at :389–395 exist but are inactive in required config. No sensor is silently added.
- Initial alignment: pipeline.py:132–158 uses perturbed truth pose/velocity and conservative diagonal physical priors (then invariant transformation in run). That is a benchmark warm start, not deployable sensor-only alignment. Existing course/startup diagnostics do not validate operational joint attitude/velocity/bias uncertainty.
- Outage/logging/smoothing: invalid GNSS is skipped at pipeline.py:523 while propagation/NHC continue; posterior and truth share epochs at :634–644. t_start30 excludes startup scoring but does not erase its residual errors. The terminal180s update is outside the half-open final outage. No RTS smoother is present. A future smoother must store transitions/cross covariance and report offline results separately; none is implemented or claimed here.

Available horizontal95% coverage remains under nominal despite metre-scale RMSE:

|Seed|Available H95 coverage|Available ANEES position/dof|
|---:|---:|---:|
|900|0.572379|2.805080|
|179001|0.745424|1.642662|
|179002|0.878536|1.526064|

Epochs are correlated, so coverage fractions are not independent confidence trials. Valid covariance still needs calibration for colored GNSS, residual bias, initialization and slip. The new reporting fix does not address this model limitation.

## Confirmed new bug and fix

Parent d616ec3 ccgins/metrics.py:62–63 materialized outage windows without validation; :78–80 formatted duration labels and selected start+duration directly. Negative start(-1,2) was accepted as a real outage, while zero(1,0) and reversed(2,-1) windows silently produced empty segments. Simulator sim.py:222 and audit scripts/audit_scheme.py:34–35 reject these through timing.outage_end. reproduction.json preserves those parent outputs. Infinite duration was already rejected incidentally by integer-label conversion; it was not silently accepted.

Current metrics.py:64–66 validates every supplied window with the shared timing.outage_end (timing.py:5–10), before label construction; :82–83 uses its checked exclusive end. Rejects nonfinite/negative starts, zero/negative durations, overflowed or nonrepresentable ends, including pre-score/future windows. Valid fractional, overlapping, repeated and extending-beyond-log windows keep existing semantics. One-shot iterables are still materialized once. Outages are not required to be disjoint or inside the log because legitimate sparse/scenario windows may extend beyond observations.

Tests tests/test_scheme_audit.py cover invalid boundaries and an analytically checked half-open overlapping union. New code does not change navigation or valid-window metrics; exact parent/current navigation and consistency comparisons and raw-budget/trace hashes are in verification.json. No new structural estimator change is justified by a reporting contract bug.

## Reproduction and residual work

OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --seeds 900 179001 179002 --out OUT (pass seeds as separate arguments after --seeds). Production verifier: python -m results.cc_scheme_audit.outage_contract.verify --evidence EVIDENCE_ROOT. Full pytest and independent review records accompany the delivery.

Honest stop: this bounded scoring fix and fresh error budget are complete; the whole-scheme audit is not. Residual plan: freeze causal sensor-only startup/refusal under low excitation; validate joint residual-bias/slip/colored-GNSS covariance on frozen independent splits; independently vary sensor, alignment and trajectory draws and obtain matched20m/s field outage tails. Structural process/multipath/startup changes require evidence of held-out navigation benefit and calibrated uncertainty. DETECTION remains independently FAIL. No external execution blocker; missing operational/field evidence limits completion. Prior evidence is preserved rather than recast as an unfinished trial.

Final validation:650 passed in95.12s; focused109 passed. Independent code and evidence reviews PASS. Reviewer independently recomputed21 segment rows and48 time bins from raw signed CSV without audit helpers. Valid production metrics exactly equal on all three seeds (runtime is not a comparative performance measurement). No navigation accuracy improvement claimed. Delivery commit is recorded in the external delivery.json and project review.json.
