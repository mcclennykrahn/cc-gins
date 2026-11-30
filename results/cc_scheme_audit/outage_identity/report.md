# Whole-scheme audit continuation: segment identity

Candidate: scheme_outage_identity_1796018636396352352. Baseline HEAD 6ee8e43e2c7714ed669c6082b0262bac63bdd979. MID_AUDIT; DETECTION FAIL; confirmed_v08=false.

## Error budget measured before edits

Exact configs/example_sim.yaml, seed900 plus held-out165001/165002, 180s, t_start30s, init_seed0. Online posterior IMU-origin position at matching truth epochs; half-open [60,90), [120,180). Terminal180s gets a valid GNSS fix and is scored separately. No tuning or estimator changes.

|Seed|Segment|H RMSE m|V RMSE m|H SSE %|Peak H m|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|0.8988|2.518832|
|900|outage_120_180|11.016203|0.640390|98.4624|27.684186|
|900|available|0.886598|0.902407|0.6388|1.749826|
|900|overall|7.019110|0.762560|100.0000|27.684186|
|900|available_30_60|0.989350|1.185786|0.3971|1.749826|
|900|available_90_120|0.767795|0.474157|0.2391|1.185119|
|900|terminal_available|1.386857|0.378029|0.0026|1.386857|
|165001|outage_60_90|2.929216|1.042064|44.9623|5.519977|
|165001|outage_120_180|2.065465|0.283214|44.7107|5.816159|
|165001|available|0.991827|0.586899|10.3269|2.459096|
|165001|overall|1.952977|0.622106|100.0000|5.816159|
|165001|available_30_60|0.841426|0.607203|3.7100|1.470241|
|165001|available_90_120|1.114704|0.566880|6.5113|1.906668|
|165001|terminal_available|2.459096|0.006184|0.1056|2.459096|
|165002|outage_60_90|0.919463|1.274574|0.2369|1.944071|
|165002|outage_120_180|13.307392|0.290964|99.2442|26.692315|
|165002|available|0.961412|0.809344|0.5189|1.804280|
|165002|overall|8.445504|0.787915|100.0000|26.692315|
|165002|available_30_60|1.139204|0.886521|0.3637|1.804280|
|165002|available_90_120|0.737955|0.725470|0.1526|1.734747|
|165002|terminal_available|1.674274|0.099595|0.0026|1.674274|

The seed900 long outage dominates (98.4624% H SSE). Available H=.886598m supports order-one-metre operation here. Held-out165001 has nearly equal short/long outage contributions (44.9623%/44.7107%); dominance is not universal. The historical original 7.173m overall/~28m long-gap maximum is recorded in results/cc_scheme_audit/report.md and is not relabeled as the current baseline. Current overall seed900=7.019110m.

## GNSS and pure INS comparisons

|Seed|GNSS-only H/V m|Pure INS 30s H RMSE/end m|Pure INS 60s H RMSE/end m|
|---|---|---|---|
|900|1.427352/2.124529|9.458108/21.390072|42.694049/101.888813|
|165001|1.550726/1.757511|5.805097/13.521488|36.651997/84.045344|
|165002|1.597601/2.229117|4.472739/9.322657|18.447177/44.873409|

Pure INS is truth-initialized at each gap, raw IMU, zero bias compensation, no aiding, full interval endpoint before reacquisition. It is a diagnostic, not deployable performance. Full 10s time histories, consistency statistics, speed-conditioned analytic endpoint priors, and actual outage speeds are in before/budget.json; signed traces are in errors_*.csv.

For these units, one-axis endpoint scales at30/60s: turn-on accel bias22.0725/88.29m; gyro bias6.4206/51.3650m; base VRW.1581/.4472m; base ARW.9436/5.3380m. These independent linearized straight-motion scales are not additive error fractions for an aided maneuvering filter. At20m/s the added simulator vibration dominates the base VRW. GNSS stationary radial H expectation sqrt(2*(1^2+.5^2))=1.581139m; V=sqrt(2^2+.5^2)=2.061553m. MP starts at zero and finite-track realized scores differ.

## Newly confirmed reporting bugs and fixes

1. Pre-change ccgins/metrics.py:15-20 constructs labels using integer duration and six-significant-digit start. Lines39-44 silently overwrite maxima/endpoints when these collide: e.g. (1,1.2),(1,1.8) both become 1s_start_1s. Close starts and exact repeated windows also collide. Current ccgins/metrics.py:25-34,53-58 retains every collision using zero-based input window indices. Unique legacy keys, including example30s/60s, are preserved.

2. Pre-change scripts/audit_scheme.py:21-25 overwrites outage masks with rounded start/end labels. The same loss occurs for disjoint available masks at old line35. Current segment_masks applies collision handling to both classes; exact boundaries still select epochs, label precision does not affect selection. Focused tests exercise nested fractional windows, close starts, duplicates, and conservation of available interval masks. Overlapping outage rows overlap intentionally; their SSE shares are not additive. Overall uses each scored epoch once.

These are evidence-loss defects, not the source of long-gap navigation drift. No NHC sigma, process model or accuracy gate was changed. Initial independent review found the available-row variant; it was corrected before final re-review.

## End-to-end source reassessment

- Truth/IMU: sim.py:3-5,21-30 specifies ENU nav, FLU body, body-to-nav R. sim.py:176-197 inverts old-attitude acceleration, second-order position then rotation, matching filters.py:35-47. No quaternion scalar ordering occurs in this simulation path. sim.py:34-60 and208-215 resolve gyro bias30deg/h =30*pi/180/3600rad/s; accel bias5mg=.04905m/s^2; ARW=.3*pi/180/60 and VRW=.1/60 SI densities. Additional bias random walks and speed-dependent vibration are active defaults. No new unit or frame bug found.

- Gravity/Earth: sim.py:17 uses fixed9.81; default neglects Earth rotation consistently. Optional sim.py:177-192 and filters.py:35-47 include fixed tangent ENU Earth/Coriolis. Transport/geodetic curvature remain omitted; synthetic consistency is not field realism.

- GNSS: sim.py:218-254 uses p+Rlever, FLU [.5,0,1.2], white sigma_h1 per axis/sigma_v2 and correlated MP sigma.5. Rounded GNSS grid uses actual elapsed time for MP. pipeline.py:191-236 validates indices/timestamps and used payloads. Filtering residual and scoring point are consistent. MP correlation is not fully represented by nominal white measurement R.

- InEKF: filters.py:233-255 right-invariant process Jacobians include body bias coupling and noise mapping;257-265 injection;267-280 finite injection covariance reset;282-297 GNSS/NHC/position Jacobians. NHC attitude-column cancellation follows invariant coordinates. filters.py:95-106 uses first-order Phi/Qd; prior process-discretization investigations are closed evidence, no newly justified replacement here. Joseph/reset updates at109-125. No new equation sign defect identified.

- Initialization: pipeline.py:132-158 explicitly uses synthetic truth plus sampled warm-start errors and mapped P0 (filters.py:303-319); init_seed0 common across pairs. It remains a scenario limitation. Existing sensor startup diagnostic and startup prior work are unpromoted, not unfinished code. Independent operational initialization/covariance validation remains open.

- Constraints/observability: pipeline.py:41-43 uses NHC.1m/s at10Hz;417 onward applies lateral/vertical observations after1s. sim.py:170-174 has slip/vertical motion, so exact-zero NHC is an approximation. Forward speed is not directly observed; yaw/forward biases depend on excitation. ZUPT off by default (pipeline.py:85). zupt.py contains causal confirmation and explicit wheel geometry; this config supplies no odometry. No invented speed aid added.

- Outage/order/smoothing: pipeline.py:353-365 propagates k to k+1,523 onward consumes matching valid GNSS,634-649 logs posterior at the same epoch. Invalid outage fixes do not stop IMU/NHC propagation. Timing uses two-ULP tolerance in timing.py. There is no online smoothing; optional RTS would require explicit manifold cross-covariance logging and separate offline scores. One terminal fix gives weak future support for the last60s.

## Fairness, targets and residual plan

A60s gap at20m/s covers1.2km; it is a valid stress test for this grade, not a reasonable unconditional sub-metre online requirement. For this synthetic warm-start/NHC setup, provisional targets are available H order1m (roughly.7-1.7m, not a gate), GNSS-only H~1.6/V~2.1m,30s H RMSE order1-5m and60s order5-15m with tens-of-metres excursions. Seed165001 long-gap2.07m is possible; seed dependence precludes a guarantee. Vertical near.3-1.3m here benefits from ground-vehicle NHC and does not generalize to unconstrained motion.

Residual work: freeze deployable startup/unavailable behavior; independently calibrate and validate joint startup covariance; matched entry-speed/maneuver ensembles and real-recording operational outage-tail evidence; separately score any optional RTS. DETECTION remains FAIL; never lower its gate. This bounded round fixes reporting loss and refreshes the whole budget, but does not close the whole scheme audit.

## Validation

Exact before/after equality for every budget field and signed trace on900/165001/165002 is recorded in paired_verification.json. Independent code review initially FAIL on available-row identity, corrected and re-reviewed PASS (68 focused tests). Final full regression: 531 passed in 101.03s (0:01:41). Independent evidence review checked every measured table value and analytic scales; corrected one analytic rounding typo. No estimator accuracy promotion. Full evidence lives alongside this report; compact measured summaries are versioned under results/cc_scheme_audit/outage_identity/.
