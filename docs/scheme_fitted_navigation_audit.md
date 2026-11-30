# Frozen startup covariance navigation and whole-scheme audit

Candidate `scheme_fitted_navigation_1796028193278225279`; parent `0cc9e3084528e1d20a92974aa8fc0039c615ab89`. New bounded experiment complete, whole audit MID_AUDIT. DETECTION remains FAIL; confirmed_v08=false. No production filter/config change or promotion.

Read pending_handoff and project review.json/completed.md first. HEAD matched origin/main; only .dsh-prompts/ untracked. No inherited incomplete implementation; previous reviewed deliveries and negative trials are closed. Baseline below was measured before edits using configs/example_sim.yaml,180s, t_start30s. Same-epoch IMU-origin scoring, GNSS at antenna p+R*lever. Half-open gaps [60,90),[120,180), terminal180s scored separately available. before/after retain signed traces, disjoint available intervals, vertical metrics and10s bins.

## Measured production error budget first

Before and after are byte-identical for all three seeds, including signed error CSVs and full budget JSON. This repeatability check is not an improvement claim.

|Seed|Segment|H RMSE m|V RMSE m|H maximum m|H SSE share %|
|---|---|---:|---:|---:|---:|
|900|available|0.886598|0.902407|1.749826|0.6388|
|900|outage_60_90|1.488475|0.676636|2.518832|0.8988|
|900|outage_120_180|11.016203|0.640390|27.684186|98.4624|
|900|overall|7.019110|0.762560|27.684186|100.0000|
|172001|available|0.947434|0.360349|1.594575|5.2055|
|172001|outage_60_90|1.127450|0.491539|3.148965|3.6796|
|172001|outage_120_180|3.967108|0.225686|10.737474|91.1149|
|172001|overall|2.627633|0.347336|10.737474|100.0000|
|172002|available|0.887220|0.967076|2.090443|0.8562|
|172002|outage_60_90|1.418039|0.747604|2.220964|1.0918|
|172002|outage_120_180|9.502234|0.315573|20.467513|98.0519|
|172002|overall|6.067124|0.725248|20.467513|100.0000|

The60s outage dominates seed900 (98.4624% horizontal SSE); available H=.886598m supports the order1m hypothesis for this draw, not a universal guarantee. Current overall7.019110m and long-gap max27.684186m are measured here; historical7.173m/~28m remain supplied historical reports, not reconstructed old-revision metrics. The two fresh held-outs also have long-gap dominated budgets; prior closed evidence includes short-gap dominated draws.

## GNSS and unaided comparison

|Seed|GNSS-only H/V RMS m|Pure INS30s H RMS/end m|Pure INS60s H RMS/end m|Actual mean outage speeds30/60 m/s|
|---|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|172001|1.518/2.210|17.494/37.812|57.446/135.840|8.240/18.170|
|172002|1.519/2.193|10.028/19.085|52.421/113.726|8.214/9.331|

GNSS sigma_h1m per axis, sigma_v2m, mp_sigma.5m and tau30s give stationary H/V RMS1.581/2.062m including multipath. Sparse valid fixes cannot estimate outage GNSS-only errors; no interpolation is used. Segment-specific GNSS reference metrics are retained. Pure INS starts exactly at truth at each outage and leaves simulated biases uncompensated; it is an optimistic-entry unaided diagnostic, not the online filter.

Bias units are explicit in ccgins/sim.py:208–209:30deg/h=.000145444rad/s,5mg=.04905m/s². ARW.3deg/sqrt(h) and VRW.1m/s/sqrt(h) divide by60 at sim.py:51–60. Flat one-axis constant accelerometer bias position endpoint scales22.0725/88.29m at30/60s; gyro tilt/gravity scales6.42063/51.36504m. These are prior scales, not aided prediction bounds. White noise/sample densities and bias random walk use1/sqrt(dt) and sqrt(dt), respectively (sim.py:210–214). Per-seed six-term prior, actual speed and20m/s comparison remain in budget JSON.

## End-to-end correctness and fairness

No new production defect confirmed; this delivery does not relabel closed bugs as new. Audit observations and limits:

- Truth/IMU: sim.py:3–5,168–197 uses ENU navigation, FLU body, body-to-nav rotation matrices; no quaternion convention is involved on this path. Truth inverses discrete mechanization. filters.py:33–45 applies old-attitude force, second-order position, then rotation. Exact closure is a shared-model test, not independent physics validation. Gravity defaults[0,0,-9.81]; Earth rate defaults off. Optional Earth terms couple attitude/Coriolis (sim.py:177–194,filters.py:35–44); local curvature/transport remain approximations.
- GNSS: sim.py:218–247 validates sigmas, samples on IMU epochs, models +R*lever, evolves multipath using actual rounded spacing and applies half-open outages. filters.py:122–124 has the same antenna sign/frame. White GNSS R does not model temporal multipath correlation.
- InEKF: filters.py:233–255 gives invariant Jacobians and additive bias coupling; :257–279 injects SE_2(3) state and resets covariance; :282–297 maps antenna/body velocity/physical position. :303–318 converts physical initial covariance, including cross terms, to invariant coordinates. Process Phi=I+Fdt,Qd=GQcG.Tdt (:93–102) remains a first-order approximation, not an exact discrete covariance. No new sign, frame, bias-state or Jacobian defect established.
- Observability/motion: NHC lateral and vertical channels pipeline.py:416–421 do not measure forward speed; truth has small slip/vertical motion at sim.py:170–174. Bias/tilt separation needs maneuvers and GNSS excitation; covariance fitting alone cannot create information. YAML enables NHC but no ZUPT/odometer, so none is credited here. Assured-stop initialization below is an experimental assumption, not a new production aid.
- Initialization: pipeline.py:132–158 remains truth-perturbed synthetic warm start. The experiment uses scripts/audit_causal_navigation.py:22–48 sensor-only state selection under an assured stationary prefix and forward-travel assumption. Trailing velocity and shared fix errors remain approximations. No sensor-only startup is claimed operationally validated.
- Outages/metrics: invalid GNSS skipped at pipeline.py:520–523; propagation/NHC continue. Same-epoch logging at :634–647, segment masks in scripts/audit_scheme.py:16–76, antenna reference :79 onward. No online smoother or RTS result is present. Optional manifold RTS would require transition/cross covariance support and a separately labelled offline score.

At20m/s a60s gap spans1.2km: reasonable stress test for this MEMS grade, unsuitable for a universal sub-metre online target. vmax20 is a limit, not constant speed, as measured means show. Provisional per-segment development objectives remain available H1–2m,30s gap a few metres (5m RMSE screen),60s gap order10m (15m screen), aided V a few metres. These are descriptive screens, not statistical tail guarantees or changes to DETECTION.

## New structural experiment: fitted prior in navigation

Prior delivery fitted offline covariance but did not replay navigation. New scripts/audit_fitted_navigation.py:23–34 freezes the same50% shrinkage uncentered standardized second moment from training only, rejects shared scenario seeds and mismatched config/coordinate contracts. Lines37–50 map it back via L M L.T in physical nav attitude/velocity/position and body bias coordinates. Filter's existing invariant transform is then applied once. The mean, bias means, sensor-selected epoch, process noise, NHC and update schedule are identical between arms (:74–94). Initial/trailing fixes are not assimilated twice. Truth is only used to score trajectories after sensor selection. No test errors fit any parameter; no search or tuning.

Training is the prior frozen171101–171132 split (31 available/32 attempts), whose exact file hash and seeds are in protocol.json/navigation.json. The earlier held-out calibration split is not loaded. New navigation test seeds172101–172108 are disjoint from both prior splits. Eight seeds were specified in the invocation before replay; the script records the model/split before accessing any replay labels. Assumptions remain the earlier prescribed stop/forward travel protocol. Refusals have no fabricated errors and stay in the all-attempt service denominator.

H RMSE below compares original sensor P0 to fitted sensor P0; neither arm is the production warm-start baseline above.

|Seed|Available original/fitted m|30s original/fitted m|60s original/fitted m|
|---|---:|---:|---:|
|172101|0.901119/0.898628|6.195801/6.389920|6.788477/6.744437|
|172102|1.394383/1.394675|2.129657/2.293088|6.205051/6.251430|
|172103|1.151547/1.141297|2.239088/1.764608|5.930827/5.877364|
|172104|1.179976/1.178481|2.014539/2.137077|3.516747/3.527155|
|172105|0.983685/0.984114|3.172829/3.255808|1.374073/1.366793|
|172106|0.509355/0.510636|1.671386/1.650268|2.012516/1.970511|
|172107|0.741720/0.743515|4.349387/4.463543|3.917979/3.830090|
|172108|1.457162/1.451553|4.249133/4.055957|2.537874/2.477074|

Startup availability 8/8; refusals 0. All three descriptive screens service passes: original 7/8, fitted 7/8.

Changes are mixed; a fitted startup covariance is not a demonstrated navigation improvement. Do not promote it. Exact paired time arrays and re-scoring from signed NPZ traces are independently checked in validation.json; full vertical/10s-bin/position-consistency data remain in fitted/navigation.json. No universal conclusion follows from eight synthetic drives. This closes only the previously missing fitted-prior replay diagnostic, not the operational startup or field-tail audit.

## Validation and residual work

Six new tests cover training-only fixed model, seed/config/frame separation, correlated physical mapping and invalid model rejection. Full regression and independent evidence review are recorded alongside this report. Production before/after budgets and traces match exactly for900/172001/172002; this is preservation, not accuracy gain.

Residual plan: define deployable startup assurance and explicit refusal behavior; evaluate instantaneous/lever-corrected initial velocity and bias means under frozen maneuver protocols before any prior promotion. Use independent drive-level calibration and navigation test sets with availability, NEES and per-gap tails together. Validate matched20m/s trajectories and field recordings rather than infer field guarantees from shared-model simulation. RTS remains optional separate postprocessing work. DETECTION remains an independently open blocker to V0.8. No execution blocker; whole audit remains incomplete due to the stated evidence scope.

Validation result: independent code review PASS; independent evidence review PASS (2,622 scalar metrics rechecked from all16 replay arms and three production traces); full regression583 passed in82.76s. No review FAIL.
