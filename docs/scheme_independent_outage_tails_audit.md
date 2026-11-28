# Independent outage-tail audit checkpoint

Candidate `scheme_independent_outage_tails`; new_work=true; parent `2579172`. MID_AUDIT. DETECTION=FAIL; confirmed_v08=false.

## Measured error budget first

Fresh unmodified example_sim.yaml, seed900 plus held-out124001/124002, duration180s, t_start30s. Online filter scoring is IMU origin at matched epochs; GNSS-only scoring subtracts the antenna lever arm at matched epochs. Outages are [60,90) and [120,180), and terminal180s reacquisition is separately reported. Historical7.173m/28m is inherited evidence only.

|Seed|Segment|H RMSE m|V RMSE m|H max m|H SSE %|
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|overall|7.019110|0.762560|27.684186|100.000|
|900|available_30_60|0.989350|1.185786|1.749826|0.397|
|900|available_90_120|0.767795|0.474157|1.185119|0.239|
|900|terminal_available|1.386857|0.378029|1.386857|0.003|
|124001|outage_60_90|6.557273|0.121850|12.453228|75.641|
|124001|outage_120_180|2.506670|0.329998|5.913612|22.107|
|124001|available|0.799366|0.450008|1.704365|2.252|
|124001|overall|3.370663|0.357186|12.453228|100.000|
|124001|available_30_60|0.966351|0.512965|1.704365|1.643|
|124001|available_90_120|0.581803|0.376862|1.147368|0.595|
|124001|terminal_available|1.527097|0.399560|1.527097|0.014|
|124002|outage_60_90|2.630758|0.842289|5.115722|6.294|
|124002|outage_120_180|7.066586|0.581859|15.423248|90.833|
|124002|available|1.255597|0.785553|2.400108|2.872|
|124002|overall|4.687840|0.724026|15.423248|100.000|
|124002|available_30_60|1.352801|0.938524|2.400108|1.664|
|124002|available_90_120|1.149709|0.591757|1.745575|1.202|
|124002|terminal_available|1.385533|1.253760|1.385533|0.006|

|Seed|GNSS-only H/V RMS m|Pure INS30s H RMS/end m|Pure INS60s H RMS/end m|
|---:|---|---|---|
|900|1.427352/2.124529|9.458108/21.390072|42.694049/101.888813|
|124001|1.546417/2.088507|16.495245/37.228778|12.317339/17.939327|
|124002|1.661774/1.934801|18.084658/40.921704|76.801462/178.290962|

Pure INS starts at exact truth R/v/p at each gap but keeps raw bias/noise; this is a diagnostic, not an online competitor. Signed traces and10s time bins are retained in before/. Available seed900 H RMS is0.886598m; its long gap contributes98.462% H SSE. This confirms the stated hypothesis for900, not for all seeds.

## Units, expectations and scenario fairness

Code resolves30deg/h as1.45444e-4rad/s and5mg as0.04905m/s² (`ccgins/sim.py:203-206`). ARW=.3*pi/180/60=8.72665e-5rad/sqrt(s), VRW=.1/60=.00166667m/s/sqrt(s) (`sim.py:55-58`). Gyro bias RW3deg/h/sqrt(h) divides by3600 and60; accel bias RW.05mg/sqrt(s) converts with.001*9.81. Sample white std divides density bysqrt(dt), then adds speed-dependent vibration sample std (`sim.py:207-211`). The sum, rather than quadrature, defines this simulator; `filters.py:56-67` matches it at nominal12m/s, not actual speed.

Straight-level exact-initial-state per-axis first-order endpoint standard deviations:

|T s|Accel bias .5*b*T² m|Gyro bias g*b*T³/6 m|Base accel white a*T^1.5/sqrt(3) m|Base gyro white g*w*T^2.5/sqrt(20) m|
|---:|---:|---:|---:|---:|
|30|22.073|6.421|0.158|0.944|
|60|88.290|51.365|0.447|5.338|

These components are analytical scales, not additive measured attribution. Horizontal independent-axis RMS multiplies each bysqrt(2). Vibration, bias RW, initial errors and maneuvers change the measured outcomes above. GNSS-only stationary marginal RMS with multipath is sqrt(2*(1²+.5²))=1.581m H andsqrt(2²+.5²)=2.062m V; finite runs differ because multipath is zero-start and correlated.

A60s loss at up to20m/s covers up to1.2km. This is a reasonable demanding online test for this industrial MEMS model; universal sub-metre60s outage accuracy is unsupported. Previously stated planning targets were available~1m H RMS,30s low single-digit metres,60s several to low tens; they are descriptive goals, never guarantees. Prior CLOSED ensembles include a30s H RMS17.142m case. This round freezes concrete1/5/15m thresholds to measure how often these goals hold, not to tune a filter.

## End-to-end correctness re-examination

- Truth and IMU: `sim.py:130-193` uses ENU nav, FLU body, body-to-nav R; `geometry.py:51-59` is ZYX Euler. No quaternion state is present. Truth inverses the old-R acceleration, second-order position, velocity then attitude increment used at `filters.py:33-48`. Default gravity is constant-9.81z with Earth rotation omitted; explicit Earth inversion at `sim.py:173-191` matches fixed tangent-frame Earth/Coriolis. Transport/geodetic variation is absent, a scenario limitation. Same-integrator truth is optimistic validation, not real-data accuracy evidence.
- GNSS: `sim.py:215-251` validates inputs, rounds epochs to grid, evolves multipath at actual epoch spacing, and adds +R*body lever. Prediction at `filters.py:122-124` matches sign/frame; Jacobian at282-286 matches invariant error. Multipath remains unmodeled in nominal white R (`pipeline.py:189`); prior colored-GNSS ablations established a calibration mismatch, not a new lever sign bug.
- InEKF: `filters.py:93-102` subtracts body biases, uses first-order Phi and Qd; `filters.py:105-120` uses Joseph covariance and reset. Invariant Jacobian/noise maps at233-255, additive bias injection at257-265 and position projection at293-297 remain consistent with this convention. First-order discretization and nominal-speed Q are approximations; prior closed studies did not justify universal promotion of tested changes. Maneuver excitation governs bias/heading/forward-speed observability.
- Constraints: NHC is lateral/vertical body velocity at `pipeline.py:325-330`, consistent with body velocity Jacobian `filters.py:288-291`; truth has small nonzero slip/vertical velocity (`sim.py:164-168`). Correlated constraint mismatch remains. Optional causal ZUPT gating is at `pipeline.py:276-290`; zero-velocity Jacobian is `zupt.py:79-94`. ZUPT and odometer are off in the example. No new motion sensor is introduced.
- Alignment: `pipeline.py:132-146` samples perturbations around truth and sets fixed prior covariance, with zero estimated biases. This is an optimistic benchmark prior; fresh independent init seeds do not turn it into causal sensor-only alignment. Existing gravity/course feasibility studies remain relevant and closed.
- Timing/outages: `pipeline.py:269-273` propagates sample k to epoch k+1; `pipeline.py:429-432` skips unavailable fixes while propagation/NHC continue. `pipeline.py:541-553` logs estimate and truth at the same epoch after updates, every0.1s. Terminal180s fix cannot retroactively improve the preceding gap. Freshness startup fix is preserved.
- No RTS or other backward smoother is implemented here. Any future smoother must be reported as offline post-processing, separately from all online metrics; the final long outage has minimal later aiding.

No new production bug was established in this checkpoint; no accuracy change or filter fix is claimed. Previously fixed bugs and negative/unpromoted trials remain CLOSED in their original reports; their file/line evidence is preserved. This round advances the previously open independent-tail evidence with a larger frozen split and explicit sampling uncertainty.

## Frozen independent-run protocol

The inherited protocol.json records that it was frozen before ensemble execution. Independent review verified agreement with the protocol, but could not independently establish the original freeze chronology; this is a provenance limitation. Seeds124101–124132 each vary trajectory, IMU and GNSS, and use independent truth-relative alignment draw init_seed=seed+1000000. Each run contributes one target-success observation per segment and one covariance-coverage observation per checkpoint. Time samples and repeated checkpoints are dependent and are never pooled as independent trials. Exact two-sided95% Clopper-Pearson intervals are marginal, with no simultaneous or multiple-comparison claim. Empirical p90 values are descriptive order statistics. No tuning, winner selection, model promotion or rare-tail certification follows.

## Independent held-out results

|Segment|Target H RMSE m|Success runs|Exact95% success probability interval|H RMS min/median/max m|Empirical p90 m|
|---|---:|---:|---|---|---:|
|available|1|18/32|[0.377, 0.736]|0.652/0.970/1.696|1.345|
|outage_60_90|5|25/32|[0.600, 0.907]|0.900/2.547/10.246|8.382|
|outage_120_180|15|32/32|[0.891, 1.000]|0.816/3.374/14.496|7.181|

The long outage accounts for over50% of H SSE in21/32 runs. It is the usual dominant segment in this split, not universally dominant. Available aggregate H RMS spans0.652–1.696m. Thus~1m is a typical scale, not a per-scenario ceiling. Thirty-second gap H RMS spans0.900–10.246m, with empirical p90=8.382m; low-single-digit accuracy fails in7/32 runs against the5m goal. Sixty-second gap H RMS spans0.816–14.496m. Seeing32/32 under15m still permits success probability as low as0.891 at the stated two-sided95% interval; it does not establish a99% or99.9% reliability requirement.

|Epoch s|H RMS m|V RMS m|H NEES/dim|V NEES|H ellipse coverage count|95% H coverage probability interval|V coverage count|
|---:|---:|---:|---:|---:|---:|---|---:|
|30.0|0.962|0.612|2.125|1.232|23/32|[0.533, 0.863]|28/32|
|59.9|1.080|0.530|2.625|1.476|23/32|[0.533, 0.863]|29/32|
|89.9|7.603|0.609|1.196|0.639|29/32|[0.750, 0.980]|32/32|
|119.9|0.949|0.441|3.048|1.574|22/32|[0.500, 0.839]|29/32|
|179.9|6.719|0.583|1.090|0.893|31/32|[0.838, 0.999]|31/32|

Before gaps, nominal95% H ellipses cover23/32 at30s,23/32 at59.9s, and22/32 at119.9s. All three marginal exact95% intervals exclude0.95; no simultaneous inference is claimed. Mean H NEES/dim2.125/2.625/3.048 also exceeds the ideal Gaussian reference upper1.375 for32 independent draws. This supplies fresh evidence of pre-gap overconfidence. In-gap checkpoint H NEES/dim1.196/1.090 is closer to nominal despite larger absolute errors; errors and uncertainty are different. These results do not identify a unique cause: correlated multipath, approximate NHC/slip, nominal-speed process Q and optimistic initialization can interact. Prior paired model ablations, rather than this nominal-only study, supply evidence about those mechanisms.

At179.9s the H endpoint RMS across runs is6.719m; at89.9s it is7.603m. These are checkpoint ensemble RMS, not the median segment RMS above. They must not be conflated with terminal180s posterior accuracy or with a rule that every60s gap is worse than every30s gap. Full per-run H/V, GNSS-only, pure-INS,10s bins and covariance traces are retained in ensemble/.

## Before/after, review and residual work

No production filter changes were made. Fresh before/after budgets exactly match and signed CSV histories are byte-identical on900/124001/124002 (validation.json). The new implementation is an offline audit harness plus statistical regression tests; it does not improve online accuracy. All32 evaluation runs use the same production model as the baseline; independent alignment draws are explicitly different from the default init_seed0 reference.

The bounded deliverable advances independent tail and covariance evidence. Whole audit remains incomplete: implement separately specified causal sensor-only initialization; use the established colored-GNSS evidence to propose a jointly observable model and compare on a new split; validate constraints/process covariance jointly; establish much larger independent ensembles if a rare-tail bound is required. A universal sub-metre60s goal is still unsupported. Do not tune on this now-opened split. No external blocker; stop is an evidence-scope limit. DETECTION FAIL, confirmed_v08=false.

Reproduce with PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python scripts/audit_outage_tails.py --out <directory>. Run scripts/audit_scheme.py --seeds 900 124001 124002 --out <directory> for the reference budgets. Regression and independent review are recorded in delivery.json and /workspace/ccgins-v08/reviews/independent_outage_tails_review.md.

Full regression:409 passed in86.72s (0:01:26), pytest.txt. Six new statistical audit tests pass; all existing production tests pass. Independent review verdict is recorded separately before commit.

## Completion checkpoint

The inherited unfinished harness/report delivery was completed in this stage. A fresh reference rerun on seed900 and held-out124001/124002 exactly reproduces both the saved budget dictionaries and all signed CSV bytes (`fresh_recheck.json`). The historical7.173m overall baseline is not the current parent result; current parent7.019110m is the comparison baseline for this delivery. No new production bug was established or accuracy fix claimed.

Residual plan: (1) specify causal sensor-only initialization with explicit heading unobservability and evaluate separately from the warm-start benchmark; (2) investigate the independently observed pre-gap overconfidence using paired, jointly specified multipath/constraint/process models and a fresh split; (3) freeze acceptance targets before larger independent validation if tail guarantees are required. Do not tune on124101–124132. No RTS implementation or offline smoothing metric is included. These are evidence/design limits, not an external blocker; this is a structured MID_AUDIT delivery.

Fresh completion regression:409 passed in85.06s (0:01:25), `fresh_pytest.txt`. Independent review PASS is in `/workspace/ccgins-v08/reviews/independent_outage_tails_review.json`.
