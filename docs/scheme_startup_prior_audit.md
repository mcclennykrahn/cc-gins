# Startup joint prior: bounded whole-scheme audit

Candidate `scheme_startup_prior_1796017896037521476`; parent `ce176ce7dea9f3a7fc1ba648079361727cc90e96`. MID_AUDIT. DETECTION remains FAIL; confirmed_v08=false. No production estimator/config change or accuracy promotion.

## State and budget first

Read pending_handoff and current project manifest/completed evidence. HEAD matched origin/main, only .dsh-prompts/ untracked; prior deliveries and negative trials are closed. No inherited incomplete implementation found. Fresh error budgets were generated before code edits, using unchanged configs/example_sim.yaml, 180s, seed900 and held-outs164001/164002, t_start30s. IMU-origin same-epoch scoring; GNSS residual at p+R*lever. Half-open outages [60,90), [120,180), terminal180s separately available.

|Seed|Segment|H RMSE m|V RMSE m|H maximum m|H SSE share|
|---|---|---:|---:|---:|---:|
|900|available|0.886598|0.902407|1.749826|0.639%|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899%|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462%|
|900|overall|7.019110|0.762560|27.684186|100.000%|
|164001|available|0.579006|0.333072|1.134702|3.897%|
|164001|outage_60_90|0.822472|0.702182|2.203602|3.925%|
|164001|outage_120_180|2.818504|0.694221|6.607396|92.179%|
|164001|overall|1.856045|0.579322|6.607396|100.000%|
|164002|available|0.979096|0.550386|1.976741|2.009%|
|164002|outage_60_90|8.662821|0.390842|14.120517|78.519%|
|164002|outage_120_180|3.050448|0.193864|5.829334|19.472%|
|164002|overall|4.370623|0.408467|14.120517|100.000%|

The long outage dominates seed900 (98.462% H SSE); held-out164002 is instead short-gap dominated (78.519%). Available H<=1m holds in these three runs, but prior closed samples disprove a universal guarantee. Historical7.173m and ~28m are supplied historical reports; only current metrics above were measured here. Ten-second error-vs-time bins and signed traces for all runs are retained in before/budget.json and errors CSVs.

## GNSS-only and INS drift comparison

|Seed|GNSS H/V RMSE m|Pure INS30 H RMS/endpoint m|Pure INS60 H RMS/endpoint m|Mean outage speeds30/60 m/s|
|---|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|164001|1.582/2.044|2.821/5.480|13.145/29.887|11.307/15.235|
|164002|1.644/2.055|10.803/22.660|40.732/74.649|13.995/9.271|

Bias units resolved in ccgins/sim.py:208–209: gyro30deg/h=0.000145444rad/s, accel5mg=.04905m/s². ARW0.3deg/sqrt(h) and VRW.1m/s/sqrt(h) divide by60 (sim.py:51–60); sample noise divides densities by sqrt(dt), bias walks multiply sqrt(dt), and vibration is added in amplitude at :210–214. Flat unestimated one-axis bias endpoint scales at30/60s are22.0725/88.29m accelerometer and6.42063/51.36504m gyro tilt/gravity. Combined horizontal six-term prior at20m/s is33.0824/146.0153m (scripts/audit_drift_prior.py:8–44); these are unaided exact-entry prior scales, not aided forecasts. Pure INS replay above starts from exact truth without subtracting true biases.

GNSS sigma_h1m per horizontal axis, sigma_v2m, mp_sigma.5m, tau30s. Stationary antenna H/V RMS scales1.581/2.062m include multipath. Finite-run correlated errors need not equal stationary scales.

## End-to-end correctness reassessment

No new production defect confirmed. Previously fixed bugs remain closed; this report does not label known model approximations as fresh bugs.

- Simulator and integration: ccgins/sim.py:3–5,168–197 and ccgins/filters.py:33–45 use ENU, FLU, body-to-navigation matrices and old-attitude force with second-order position. No quaternion ordering on this path. Synthetic truth inverses the same discrete mechanization: closure is not independent physical validation. Default gravity[0,0,-9.81], no Earth rotation; optional Earth model couples attitude and Coriolis, local curvature/transport omitted.
- GNSS: sim.py:218–247 and filters.py:122–124 agree on +R*body_lever antenna location, IMU-grid epochs and actual-spacing multipath. Filter white R leaves colored multipath correlations unmodeled.
- InEKF: filters.py:233–255 invariant process/bias coupling, :257–279 injection/reset, :282–297 antenna and physical-position mappings, :303–318 physical-to-invariant P0 transform. First-order process discretization :93–102 is an approximation; no new Jacobian/sign defect established. Prior discretization experiments remain closed.
- Constraints and observability: pipeline.py:416–421 imposes two lateral/vertical body-velocity channels while sim.py:170–174 has small slip/vertical motion. NHC does not observe forward speed directly. Bias/attitude separation needs excitation; turns/GNSS help without guaranteeing full practical observability. Stop/wheel aids at pipeline.py:371–399 are not enabled by this YAML; no odometer is invented here.
- Initialization: pipeline.py:132–158 remains synthetic truth-perturbed warm start. Experimental scripts/audit_causal_navigation.py:22–48 assumes an assured stop/forward travel and uncalibrated diagonal physical P0. This is a declared diagnostic limitation, not a newly found production bug. New diagnostic below measures it rather than silently tightening covariance.
- Outages/scoring: pipeline.py:520–523 skips invalid GNSS and retains propagation/NHC; :634–647 logs same-epoch truth. scripts/audit_scheme.py:16–76 implements t_start and half-open segments. No smoothing in this online result. Future manifold RTS must be scored separately, with transition/cross-covariance support; no smoother claim here.

A60s gap at20m/s covers1.2km: useful stress testing, unsuitable for a universal sub-metre guarantee with this IMU. vmax20 is not constant speed (measured means above). Provisional development objectives remain available H1–2m, short-gap H a few metres (5m screening RMSE), long-gap H order10m (15m screening RMSE), aided V a few metres. They are not validated tail guarantees or DETECTION gate changes. Short-gap164002 misses the5m screen. Operational startup remains a separate benchmark from the warm start.

## New joint-prior diagnostic

scripts/audit_startup_prior.py freezes sensor_start before accessing truth labels. It uses truth-minus-estimate physical nav attitude log(R_true R_est.T), velocity, position, and true body gyro/accelerometer biases against zero estimated means. P0 is in physical nav/body coordinates before invariant conversion. Exact Cholesky whitening includes full covariance; marginal blocks use their own marginal covariance. Uncentered second moments retain systematic error; centered correlations are separately reported. Nothing is fitted or fed to a filter.

Frozen fresh seeds164101–164132: 32 attempted; 28 selected before30s, four unavailable (164105/164106/164107/164116). Selected starts range10–28s. Conditional results must not conceal the12.5% startup unavailability. All32 full-duration sensor simulations use the example config. One vector per drive, not thousands of correlated epochs.

|Block|Mean NEES / dimension|Fraction inside nominal95% ellipsoid|
|---|---:|---:|
|attitude|0.057363|1.000|
|velocity|1.044545|1.000|
|position|0.132318|1.000|
|gyro_bias|0.606858|1.000|
|accel_bias|0.454756|1.000|
|joint15D|0.459168|1.000|

Selected-sample velocity component RMS E/N/U=2.550786/2.389811/.562883m/s, compared with2m/s declared per-axis prior. Vertical position/velocity centered correlation=.731595; vertical accel-bias/velocity=.505607. Overall prior is conservative in this convenience sample (all28 inside nominal95% ellipsoid), yet the velocity block is much less conservative than attitude or position. A scalar prior shrink would obscure this imbalance. These empirical correlations, selected sample size and small-angle coordinates cannot establish a population covariance or justify promotion. The existing trailing velocity lag remains uncorrected in this diagnostic to assess the declared current experimental protocol; transported startup stays a separate closed experiment.

## Validation and residual plan

Regression, independent review and paired verification are recorded in stage artifacts. Production before/after is a repeatability check, not an improvement: same config and seeds900/164001/164002. No new production fix justified. New tests check correlated joint versus marginal whitening, inclusion of systematic offsets, and rejection of invalid priors.

Next work: define a deployable startup protocol including unavailable-start behavior; freeze independent validation/calibration and held-out groups before fitting joint bias/tilt/velocity/position covariance, evaluate transported velocity separately; evaluate startup success and navigation errors jointly rather than conditioning away failures. Then matched-speed/entry-maneuver and real-recording outage tails. The32-seed diagnostic is descriptive only and cannot substitute for field validation. Optional offline RTS remains separate. DETECTION is independently unresolved. No execution blocker; honest MID_AUDIT stop with operational calibration and field reliability incomplete.
