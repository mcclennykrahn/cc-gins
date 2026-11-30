# Whole-scheme audit checkpoint and completion of inherited metadata fix

Candidate `scheme_scoring_metadata_1796042427958068345`, parent `6241595f555c2aafd6f603f460984ed2db0d7d8d`. MID_AUDIT; DETECTION FAIL, confirmed_v08=false. No estimator/configuration change or accuracy improvement claimed.

Read pending_handoff and project manifest before work. HEAD equals origin/main. Two inherited modified files implement unfinished scoring-metadata validation; completed deliveries and negative trials remain closed. This round completes that work, measures a fresh whole-scheme error budget and re-examines model limitations. The inherited prior run under scoring_metadata_1796030157277166767 is preserved; this candidate uses fresh runs with different held-outs. No other repository or shared driver state modified.

## Error budget first

configs/example_sim.yaml, seed900 plus newly designated held-outs173001/173002, duration180s, scoring t_start30s, production online InEKF/NHC. Before runs load audit script from HEAD; after runs use working-tree script. Full budget JSON and signed error CSVs are byte-identical on all three seeds. All table entries below apply to both before and after; the fix validates metadata and does not change valid metrics.

|Seed|Segment|H RMSE m before=after|V RMSE m before=after|H max m|H SSE share %|
|---|---|---:|---:|---:|---:|
|900|available|0.886598|0.902407|1.749826|0.6388|
|900|outage_60_90|1.488475|0.676636|2.518832|0.8988|
|900|outage_120_180|11.016203|0.640390|27.684186|98.4624|
|900|overall|7.019110|0.762560|27.684186|100.0000|
|173001|available|1.037755|0.545052|2.096087|0.4034|
|173001|outage_60_90|1.118863|0.221454|1.692473|0.2340|
|173001|outage_120_180|16.301338|0.308858|33.052916|99.3626|
|173001|overall|10.339441|0.408516|33.052916|100.0000|
|173002|available|0.939953|0.750471|1.950927|0.2906|
|173002|outage_60_90|5.360750|0.516207|11.850708|4.7176|
|173002|outage_120_180|17.009477|1.036137|33.202936|94.9918|
|173002|overall|11.034006|0.841375|33.202936|100.0000|

Seed900 confirms the proposed dominant long-gap mechanism:98.4624% of horizontal SSE comes from[120,180), while GNSS-available H RMSE=.886598m. Current overall7.019110m and long-gap maximum27.684186m are measured; supplied historical7.173m/~28m are not reconstructed old-revision metrics. Held-outs have long-gap shares99.3626%/94.9918%, but fail the earlier descriptive15m long-gap screen;173002 also fails5m short-gap screen. Available173001=1.037755m refutes a universal <=1m ceiling. Three trajectories establish no tail guarantee.

Disjoint available[30,60),[90,120) and terminal180s are separate in JSON. Seed900 H RMSE=.989350/.767795/1.386857m respectively. Outages are half-open: the180s GNSS fix is available and terminal posterior scoring must not be mistaken for the60s outage endpoint. Signed traces score the IMU origin against same-epoch truth; sparse GNSS reference scores its antenna p+R*lever, not the IMU origin. Full vertical and10s time-bin metrics are in each budget.json. The seed900 H time course is:

|Interval s|H RMSE m|V RMSE m|
|---|---:|---:|
|30–40|1.342055|1.468296|
|40–50|0.793051|1.258551|
|50–60|0.711617|0.691679|
|60–70|0.267851|0.674000|
|70–80|1.581007|0.686247|
|80–90|2.018749|0.669551|
|90–100|0.894882|0.503982|
|100–110|0.774890|0.519091|
|110–120|0.606019|0.388615|
|120–130|0.861396|0.440412|
|130–140|2.152606|0.483711|
|140–150|3.957423|0.604437|
|150–160|7.092903|0.753937|
|160–170|12.994987|0.786166|
|170–180|22.089013|0.693422|
|180|1.386857|0.378029|

## GNSS and pure INS comparison

|Seed|Valid GNSS H/V RMSE m|Pure INS30s H RMSE/end m|Pure INS60s H RMSE/end m|Mean speed30/60 m/s|
|---|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|173001|1.401/2.191|7.628/15.533|29.088/64.916|14.510/10.535|
|173002|1.443/2.264|14.882/33.842|66.748/151.271|11.712/9.206|

GNSS sigma_h=1m per horizontal axis,sigma_v=2m,mp_sigma=.5m,tau30s (config lines18–21); stationary theoretical H/V RMS including multipath=sqrt(2*(1+.25))=1.581m / sqrt(4+.25)=2.062m. Multipath begins at zero, so stationarity is only a reference. No GNSS-only outage errors are fabricated/interpolated.

Bias units resolved from sampling code: ccgins/sim.py:208–209 uses30*pi/180/3600=.000145444rad/s and5*.001*9.81=.04905m/s². ARW.3deg/sqrt(h) ->8.72665e-5rad/sqrt(s); VRW.1m/s/sqrt(h)->.00166667m/s/sqrt(s), divided by60 at sim.py:55–56. Samples scale densities by1/sqrt(dt), random walks bysqrt(dt) (:210–214). Speed-dependent vibration adds sample standard deviations, rather than variances; filter matches that convention at nominal12m/s (filters.py:56–66). This is a documented simulation convention and approximate Q at other speeds.

At30/60s, unestimated one-axis constant accelerometer bias endpoint scale=.5*.04905*T²=22.0725/88.29m; gyro tilt/gravity=g*.000145444*T³/6=6.42063/51.36504m. Including white noise/vibration and bias walks, flat constant20m/s horizontal endpoint RMS prior=33.0824/146.0153m (scripts/audit_drift_prior.py:6–41). These are unaided prior scales, not aided filter bounds. Exact-truth-initialized pure INS retains uncompensated simulated biases and is an optimistic-entry diagnostic; actual measured drift above is not the same quantity as ensemble prior RMS. Vertical pure-INS metrics are also retained.

## Bugs and fixes with locations

1. Parent scripts/audit_scheme.py:16–38 consumed unvalidated outages: a negative-duration outage silently disappeared into available scoring. Shared masks now materialize the iterable once and call existing timing.outage_end (scripts/audit_scheme.py:29–34; validator ccgins/timing.py:5–10). All budget/consistency consumers reject nonfinite/negative/zero windows. Fresh parent acceptance and after rejection are recorded in invalid_metadata.json. This is an evidence-path bug, not proof of corrupted historical valid-config metrics.
2. Parent scripts/audit_scheme.py:17 and:93–107 accepted a scenario end before logged history; time_bins could label multiple later samples as terminal. New shared validation scripts/audit_scheme.py:15–26,31,113 checks ordered nonnegative epochs and finite end covering scoring start and history, preserving two-ULP boundary tolerance. Sparse GNSS may stop before scenario end; outages may extend beyond it. Tests tests/test_scheme_audit.py:449–482 exercise rejection and valid sparse cases.

## End-to-end correctness re-examination

- Simulator truth/frames/integration: sim.py:3–5 defines ENU nav, FLU body; R maps body to nav. No quaternion conversion on this path. sim.py:168–197 inverts filters.py:33–45: old-attitude specific force, second-order position, velocity then rotation. Shared-model exact closure is not independent physical validation. Gravity[0,0,-9.81], optional Earth-rate attitude and Coriolis terms are consistent (:177–194;filters.py:35–44); default Earth rotation off, local curvature/transport omitted. These are scenario simplifications, no new frame/sign bug established.
- GNSS lever/time/multipath: sim.py:218–247 validates noise/lever, aligns fixes to IMU grid, uses actual grid spacing for Gauss-Markov evolution and +R*lever. filters.py:122–124 uses the same sign; pipeline.py:191–203 checks timestamp/index agreement. Correlated multipath is not explicitly a colored state in production white-R updates. This is a model limitation; closed augmented-state experiments are not promoted here.
- InEKF: filters.py:233–255 invariant Jacobians include gravity, bias couplings and optional Earth terms;:257–279 applies SE_2(3) correction and covariance reset;:282–297 expresses antenna/body-velocity/physical-position Jacobians;:303–318 transforms physical startup covariance into invariant coordinates including cross terms. Biases remain additive. Phi=I+Fdt,Qd=GQcG.Tdt (:93–102) is first-order continuous-discrete approximation. No new equation/sign bug confirmed by this checkpoint; existing discretization/reset/Jacobian regressions remain relevant, not a proof for all dynamics.
- Constraints and observability: pipeline.py:416–421 provides lateral/vertical NHC; sim.py:170–174 includes small slip/vertical motion. Forward speed remains unmeasured by NHC; maneuvers/GNSS are necessary to separate tilt and bias. Motion timing is causal (:355–364). ZUPT requires stop verification (:366–390); this config enables neither ZUPT nor odometer. No zero-velocity information credited. Uniform sigma tweaks are not justified as the dominant issue by this budget.
- Alignment/covariance: pipeline.py:132–158 is a truth-perturbed synthetic warm start, an operational evidence limitation. Prior sensor-only startup/fitted-covariance experiments remain unpromoted. Covariance calibration cannot create heading/bias information during unobservable motion. Full position-consistency metrics are retained separately from accuracy; no covariance credibility guarantee follows from low RMSE.
- Outage handling/scoring/smoothing: pipeline.py:520–523 skips invalid fixes while propagation and NHC continue;:634–647 logs posterior and same-epoch truth. t_start30s is explicit in config. New metadata validation closes two audit input gaps above. No smoother is implemented or scored. RTS would require stored transition/cross-covariance and manifold-consistent backward steps, and must have a separate offline metric.

## Fair targets, evidence limits and remaining work

A60s gap at20m/s spans1.2km: reasonable stress test for this IMU grade; universal sub-metre online outage accuracy is unsupported. vmax20 is a cap, not matched constant20m/s; measured speeds above are lower. Provisional development objectives: available H order1–2m,V a few metres;30s H a few metres (5m descriptive screen);60s H order10–20m (prior15m screen fails both new held-outs), V a few metres with NHC on this ground-motion model. These are realistic scales and explicit observed failures, not acceptance guarantees or a relaxed DETECTION gate. Prior independent-tail evidence also shows short-gap failures; universal long-gap dominance is unsupported.

No production structural change is justified by a malformed metadata defect. Do not promote covariance fits or tune NHC on these held-outs. residual_plan.json specifies deployable startup/maneuver assurance, joint noise/constraint validation and independent matched-speed field-tail work. Whole audit remains MID_AUDIT due to evidence scope; no external execution blocker is claimed. DETECTION remains FAIL and independently blocks V0.8.

Regression and independent code/evidence review are recorded alongside this report before any safe commit/push. Raw long logs and .dsh-prompts are excluded from commits.

Full regression:593 passed in105.76s; pytest.txt. Independent bounded code review PASS (73 focused tests). Independent evidence review PASS: all segment and time-bin metrics recomputed directly from CSV with numpy; hashes and before/after identity verified. Whole audit remains MID_AUDIT.
