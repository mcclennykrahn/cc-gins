# Whole-scheme continuation: heading-resolved outage budget

Candidate `scheme_heading_budget_1796043479716543144`, parent `5a8d99416961d08f2969b5e76cb869f107e16e53`. MID_AUDIT: new offline diagnostic, no online-filter change or accuracy promotion. DETECTION FAIL; confirmed_v08=false.

Read pending_handoff.md and current project review.json/completed.md first. HEAD matched origin/main; only .dsh-prompts/ was untracked. Prior deliveries and negative trials are closed. No inherited unfinished implementation found. This extends the whole-scheme audit with fresh held-outs175001/175002 and heading-resolved drift; operational startup and independent field validation remain incomplete.

## Error budget first

Unmodified configs/example_sim.yaml, seed900 and two fresh held-outs, duration180s, dt.01s, t_start30s, fixed init seed0. Outages [60,90), [120,180). IMU-origin same-epoch posterior errors; terminal180s recovery is separate. Before/after H/V and every existing metric are exactly equal, as are signed CSV traces (verification.json). Table values therefore apply to both before and after; no invented improvement.

|Seed|Segment|H RMSE m|V RMSE m|H maximum m|H SSE %|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|overall|7.019110|0.762560|27.684186|100.000|
|900|available_30_60|0.989350|1.185786|1.749826|0.397|
|900|available_90_120|0.767795|0.474157|1.185119|0.239|
|900|terminal_available|1.386857|0.378029|1.386857|0.003|
|175001|outage_60_90|2.057835|0.303340|2.889226|1.606|
|175001|outage_120_180|11.338942|1.625530|19.710332|97.516|
|175001|available|1.075221|0.438665|1.766754|0.878|
|175001|overall|7.259729|1.073161|19.710332|100.000|
|175001|available_30_60|1.105367|0.494492|1.755536|0.463|
|175001|available_90_120|1.045389|0.372279|1.766754|0.414|
|175001|terminal_available|0.643434|0.845228|0.643434|0.001|
|175002|outage_60_90|1.529893|0.445609|1.996785|17.448|
|175002|outage_120_180|2.230664|0.215263|4.644231|74.186|
|175002|available|0.748440|0.450792|1.882255|8.366|
|175002|overall|1.637410|0.373599|4.644231|100.000|
|175002|available_30_60|0.906764|0.627713|1.549194|6.129|
|175002|available_90_120|0.536805|0.110302|1.171096|2.148|
|175002|terminal_available|1.882255|0.523511|1.882255|0.088|

The seed900 final gap dominates98.4624% of H SSE. Available H is0.886598m, supporting the <=1m order of magnitude for this draw. Held-out175001 available H1.075221m refutes a universal <=1m claim. Historical baseline7.173489m and outage maximum28.257610m are already measured in results/cc_scheme_audit/report.md at cfad161; they are not fresh measurements here. Current overall7.019110m and gap maximum27.684186m reflect prior reviewed fixes.

## New directional evidence

scripts/audit_scheme.py:96 adds heading_budget, projecting error onto normalized horizontal true body-x and its perpendicular. Truth is used after run() returns (lines273–288); no aiding or filter state receives it. Exact truth-epoch matching is required. Reflections, invalid rotations and undefined vertical headings fail explicitly. Each segment obeys along_RMSE²+across_RMSE²=H_RMSE². Six new tests verify known rotated geometry, vertical exclusion, energy conservation and invalid frames.

|Seed|Outage|Along heading RMSE m|Across heading RMSE m|Along share of H SSE %|
|---|---|---:|---:|---:|
|900|outage_60_90|1.049218|1.055794|49.688|
|900|outage_120_180|10.637633|2.863125|93.245|
|175001|outage_60_90|1.423787|1.485771|47.871|
|175001|outage_120_180|11.068011|2.463891|95.278|
|175002|outage_60_90|0.647201|1.386255|17.896|
|175002|outage_120_180|1.420848|1.719609|40.572|

Large final-gap errors in900/175001 concentrate along body heading, but175002 is across-dominated. This is a geometric decomposition, not causal attribution: attitude errors, changing heading, entry velocity/bias errors and constraints all affect position. It justifies investigating joint bias/velocity observability and independent speed aiding rather than assuming a small lateral NHC sigma change fixes every gap. No new production bug is established, so no speculative filter change was made.

## GNSS and raw INS comparison

|Seed|GNSS H/V m|INS30 H RMS/end m|INS60 H RMS/end m|Mean outage speed30/60 m/s|
|---|---|---|---|---|
|900|1.427352/2.124529|9.458/21.390|42.694/101.889|10.131/8.954|
|175001|1.598477/2.245468|21.504/48.607|105.111/245.725|10.708/7.822|
|175002|1.537228/1.887469|13.738/26.867|48.193/109.268|17.860/14.486|

Pure INS resets to exact truth at each gap entry and keeps noisy unknown biases; it is a diagnostic, not a deployable initialization. GNSS sigma_h1m per axis, sigma_v2m and mp_sigma.5m imply stationary RMS H1.581139m/V2.061553m; realized residuals differ because multipath is correlated and starts at zero.

Bias units resolved from ccgins/sim.py:208–214:30deg/h=.000145444rad/s;5mg=.04905m/s². ARW.3deg/sqrt(h) and VRW.1m/s/sqrt(h) divide by60 (sim.py:51–58). One-axis unaided endpoint scales from accel bias are22.0725/88.29m at30/60s; gyro tilt coupling gives6.42063/51.36504m. These prior scales ignore aiding and must not be assigned to residual estimated biases. White vibration and bias walks also exist; full endpoint priors are retained in budget.json.

## Error versus time

Seed90010s windows are below; all seeds' bins and signed ENU traces are in before/after.

|Window start s|H RMSE m|V RMSE m|
|---|---:|---:|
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

## End-to-end reassessment

- Simulator truth/IMU: ccgins/sim.py:168–197 and filters.py:33–45 share ENU navigation, FLU body, body-to-nav rotations, old-attitude force and second-order position. No quaternion ordering on this path. Default fixed gravity[0,0,-9.81] and omitted Earth rotation are internally paired, not geodetic realism; optional Earth/Coriolis omits tangent-frame transport. Truth is the inverse of the mechanization, so closure is not independent integration validation.
- GNSS: sim.py:218–247 and filters.py:122–124 use antenna p+R*lever. Rounded grid timing and actual multipath spacing agree. Navigation scoring uses IMU origin, GNSS reference scoring uses antenna; no interpolation through outages. White R approximates colored multipath.
- InEKF: filters.py:233–255 maps invariant navigation errors with additive body bias states; :257–279 injects SE_2(3) and resets covariance; :282–297 supplies measurement and physical-position Jacobians; :303–318 maps initial covariance. Propagation :93–103 uses first-order Phi and Qd, a known approximation. Noise density at :55–66 freezes vibration at12m/s although truth speed varies. No fresh sign/unit bug established.
- NHC/zero velocity: pipeline.py:416–421 supplies zero lateral/vertical body velocities; truth includes small slip/vertical motion. NHC provides no direct forward-speed observation. Optional zero-velocity/wheel constraints are not enabled by this YAML. Do not invent an odometer observation.
- Initial alignment: pipeline.py:132–158 perturbs truth pose/velocity, initializes zero bias means and declared SI prior. It is a synthetic warm start; earlier startup diagnostics do not establish deployable alignment or calibrated joint covariance.
- Outages and smoothing: pipeline.py:523 gates invalid fixes while propagation/NHC continue. :634–647 logs same-epoch posterior.180s is a valid recovery fix, excluded from final-gap maximum. No RTS is implemented or reported. A future RTS metric needs manifold transitions/cross covariance and separate offline scoring; terminal outage offers almost no subsequent support.

Historical bugs and fixes remain in results/cc_scheme_audit/report.md (old noise conversion, multipath timing and scoring) and later covariance-reset continuations. They are closed evidence, not newly found bugs. Current file/line citations above describe inspected code and limitations, not a claim of a new defect.

## Targets, limits and residual plan

60s at20m/s covers1.2km and is a reasonable MEMS stress test; a universal sub-metre online requirement is unsupported. This YAML sets vmax20, not constant20m/s; actual speeds are tabulated. Prior matched20m/s controls include45.142680m final-gap H RMSE (closed cruise delivery); neither the old5–15m tentative band nor these three new trajectories defines a tail bound.

Provisional engineering aims: available H roughly.7–1.5m, V.2–1.5m;30s H1–5m;60s H5–15m as a typical synthetic aim with materially worse cases explicitly allowed, not an acceptance guarantee. GNSS-only H~1.6m/V~2.1m. Vertical constrained RMS~.2–2m is plausible only for these road-motion assumptions. Field targets require independent matched-speed/grade observations and a defined tail/exposure requirement.

Next: use the heading diagnostic with independent alignment seeds to separate entry uncertainty from along/cross growth; validate sensor-only startup and full joint covariance; acquire independent matched-speed field outages before a percentile gate; compare causal speed aiding/noise models only if evidence supports them. No accuracy trial, tiny NHC tweak, smoother or prior was promoted. Whole audit remains incomplete; no concrete execution blocker, but operational/field evidence remains absent. DETECTION remains FAIL and confirmed_v08=false.

Reproduce: OPENBLAS_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --out OUTPUT --seeds 900 175001 175002. Review and regression are recorded in validation.json and the independent review artifact.
