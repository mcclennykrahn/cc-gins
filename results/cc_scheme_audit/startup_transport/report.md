# Whole-scheme audit: sensor startup leveling transport

Candidate `startup_window_1796227515583549592`; parent `1b9c1a8`. Whole-scheme status **MID_AUDIT**. DETECTION **FAIL**, confirmed_v08=false. A bounded default-local-frame sensor-startup correctness fix is delivered; no accuracy or availability promotion.

Direction and pending handoff read before code. HEAD matched origin; only .dsh-prompts untracked. Current manifest records exposure/antenna as closed, and subsequent negative trials as closed/reviewed/pushed. No inherited dirty work required closure. No other repository changed. Historical temporary Python was absent: recreated /tmp/ccgins-audit-venv with CPU dependencies. Initial failed commands yielded no metrics. No dependency declarations changed.

## Measured error budget FIRST

Frozen configs/example_sim.yaml: seed900,180s,100Hz, t_start30s; fresh held-outs999501/999502. Baseline budget completed before estimator edits. Errors are posterior IMU-origin ENU position errors at the same logged epoch (10Hz). Outages [60,90),[120,180) are half-open; the180s recovered fix has a separate terminal row. Available aggregate includes that one endpoint. Full disjoint available windows and10s bins are in before/budget.json. No GNSS-only outage interpolation.

|Seed|Segment|H RMSE m|V RMSE m|H max m|H SSE %|
|---|---|---:|---:|---:|---:|
|900|available|0.866504|0.803878|1.714647|0.605|
|900|outage_60_90|1.612060|0.542102|2.594549|1.045|
|900|outage_120_180|11.057185|0.597053|27.843559|98.350|
|900|overall|7.049255|0.678215|27.843559|100.000|
|999501|available|0.635200|0.404158|1.400965|1.867|
|999501|outage_60_90|6.103948|0.802067|11.625562|86.057|
|999501|outage_120_180|1.616831|0.520121|2.807629|12.076|
|999501|overall|2.941630|0.549652|11.625562|100.000|
|999502|available|1.053254|0.360598|2.414210|12.991|
|999502|outage_60_90|3.400711|0.156568|5.178401|67.601|
|999502|outage_120_180|1.288471|0.334752|2.449778|19.408|
|999502|overall|1.849115|0.318994|5.178401|100.000|

Seed900 confirms final-gap dominance (98.3498% H SSE), and <=1m available H on this draw. Both held-outs are SHORT-gap dominated (86.0570%/67.6008%);999502 available H1.053254m refutes a universal <=1m guarantee. Supplied historical overall7.173m/peak28m are historical, not newly measured baselines. Fresh overall7.049255m/long-gap peak27.843559m are measured on current HEAD/config.

|Seed|GNSS-only H/V RMS m|Truth-start INS30 H RMS/end m|Truth-start INS60 H RMS/end m|INS30/60 V RMS m|Mean gap speeds m/s|
|---|---:|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|17.061/71.524|10.131/8.954|
|999501|1.388/2.304|14.084/31.683|15.171/15.733|4.984/14.371|15.562/12.377|
|999502|1.457/2.096|10.364/25.016|23.899/46.332|2.537/8.566|18.022/11.592|

## Physical scales and achievable targets

Units resolved from code: ccgins/sim.py:55-58 converts ARW0.3deg/sqrt(h) to8.72665e-5rad/sqrt(s), VRW0.1m/s/sqrt(h) to0.00166667m/s/sqrt(s). sim.py:208 converts30deg/h to1.45444e-4rad/s; :209 converts5mg to0.04905m/s². Bias random walk scales sqrt(dt) (:210-211); base white noise divides sqrt(dt), and speed-dependent vibration adds sample standard deviations (:212-214). Vibration at20m/s materially exceeds the base white density; do not model only the four advertised parameters.

One-axis unestimated acceleration-bias endpoint std is22.0725/88.29m at30/60s (b_a*T²/2); gyro-bias tilt/gravity endpoint std6.42063/51.36504m (g*b_g*T³/6). Flat20m/s unaided horizontal endpoint RMS incl. white/vibration/bias walk is33.0824/146.0153m (scripts/audit_drift_prior.py:9-49). These are prior linearized scales, not aided forecasts or maxima. Actual truth-initialized pure INS above includes realized biases/maneuvers but resets navigation error to zero at gap entry; it is a diagnostic, not a deployable result.

GNSS sigma_h1m is per horizontal axis, sigma_v2m; multipath sigma0.5m/tau30s. Stationary GNSS H/V RMS including multipath is sqrt(2*(1²+0.5²))=1.581m / sqrt(2²+0.5²)=2.062m. Simulated multipath starts at zero, so finite-drive RMS differs. A60s gap at20m/s spans1.2km: demanding but reasonable for exposing observability, not a universal sub-metre requirement. Actual seed900 gap means are10.131/8.954m/s, not20m/s.

Provisional development scales: available H1-2m/V1-3m;30s aided H a few metres (5m descriptive screen), V1-3m;60s aided H order10m (15m descriptive screen), V1-3m. These are realistic planning objectives conditional on convergence, vehicle assumptions and maneuvers, not validated quantiles or acceptance gates;999501 already exceeds5m in its short gap. Raw INS cannot support those targets without bias convergence/motion aiding.

## Correctness reassessment across the scheme

- Truth/IMU: sim.py:170-197 uses body FLU, navigation ENU, R body->nav, old-attitude specific force, trapezoid-equivalent position update. filters.py:37-49 matches second-order position, old-attitude acceleration, right body rotation and optional left Earth rotation/Coriolis. This path uses rotation matrices, so no quaternion ordering applies. Local g=[0,0,-9.81], absent Earth rotation are matched assumptions. Truth inverts the estimator mechanization: exact closure does not independently validate physics. Curvature/transport-rate effects are outside the local frame.
- GNSS: sim.py:231-247 rounds receiver cadence to the IMU grid, uses actual elapsed time for multipath, adds +R*lever in body FLU, and marks half-open outages. filters.py:245-253 predicts the same antenna point; InEKF antenna Jacobian filters.py:407-411 matches the invariant error. Scoring subtracts truth at the IMU origin; GNSS-reference scoring separately uses the antenna. pipeline.py:195-241 validates aligned interval starts and GNSS lookup. No new timing or lever bug established.
- InEKF: filters.py:358-378 has gravity coupling, additive body biases with -R blocks and invariant gyro-bias couplings through v/p. Injection :380-390 uses left SE_2(3) action; covariance reset :392-405 uses the group Jacobian; make_filter :428-444 transforms physical initial covariance. Process covariance :194-216 uses first-order Phi=I+Fdt and Q=GQcG.Tdt, exact decoupled GM augmentation; higher-order discretization remains an approximation, not proven dominant here. Existing regression/closed trials cover finite-difference models and discretization. No new filter equation bug claimed.
- Observability/constraints: pipeline.py:503-508 fixed NHC observes lateral/up body speed; filters.py:413-417 has no direct forward-speed observation. Maneuvers provide indirect attitude/bias information; straight driving leaves forward bias/speed weakly constrained. This explains the long-gap along-track weakness without inventing an extra sensor. ZUPT exists at zupt.py:94-96, but is not enabled in example config; causal stop guards must remain distinct from NHC. No NHC sigma tuning performed.
- Initialization: warm state remains truth-perturbed (pipeline.py:160-185); sensor mode :309-320 has explicit refusal, uses no truth state and skips the initializing fix. Physical diagonal startup covariance ignores shared course/velocity/fix correlations; no joint-calibration claim. The new confirmed frame-averaging bug is below.
- Outages: pipeline.py:615-617 only assimilates valid fixes; propagation/NHC continue in gaps. Last-third terminal outage limits post-gap recovery evidence to one fix. No smoother is present in this measured path. No RTS numbers or online/postprocessing mixture is reported.
- Uncertainty: before/budget.json includes full per-segment position ANEES and coverage. Seed900 horizontal coverage1.0 is a correlated single-drive descriptive result; it does not replace the manifest historical ~0.69 joint-calibration gap or establish nominal0.95 reliability. HPL, calibrated startup prior, matched-speed independent real-field tails and DETECTION remain open.

## Confirmed bug and fix

At parent1b9c1a8, ccgins/startup.py:194 and :212 average accelerometer vectors in changing body frames, then :222-225 assign the direction to the midpoint body. A stopped vehicle can rock (as acknowledged at parent :197-199), and a steady-moving interval permits small rotations; mean attitude need not equal midpoint attitude. This is a frame/integration error, independent of tuning.

Fix: ccgins/startup.py:110-119 transports each interval-start specific-force vector through the measured bias-corrected gyro chain, averages in one common body frame, then transports back to exactly k_anchor. :226-237 uses that direction for leveling. Tests/test_startup_transport.py verifies nonlinear rocking with nonzero interval offset, nonzero known gyro bias, exact anchor recovery, exclusion of future samples, and retention of sensor offsets. The former mean misses the ideal anchor force by >0.05m/s² in that deterministic example. Independent review also uses an independent rotation implementation.

Transport does not remove accelerometer bias or vehicle acceleration and does not certify rest, travel direction or mounting. Existing startup Earth handling (startup.py:98-106 and :276-284 chain) neglects Earth rotation while mechanization can include it: this pre-existing approximation remains unresolved and the exact-closure claim is restricted to default local/no-Earth startup. No Earth-aware improvement is claimed. A full Earth-aware heading/leveling iteration requires separate evidence.

## Same-scenario before/after (sensor mode)

All five attempted seeds retained.900/999501/999502 initialize at10s before t_start;169003 initializes late at38s and is NOT available before30s;169004 refuses entirely. Before/after decision times/status are unchanged:3/5 available before scoring, one late, one refused.169003 metrics below cover only its emitted epochs after38s; no missing output receives zero error. Old169003/169004 are reopened diagnostic cases, not fresh hold-outs. Fresh999501/999502 were frozen before changes.

|Seed|Segment|Before H/V RMSE m|After H/V RMSE m|
|---|---|---:|---:|
|900|available|0.787256/0.846288|0.787819/0.849219|
|900|outage_60_90|1.134479/0.704425|1.132127/0.704456|
|900|outage_120_180|10.398532/0.728333|10.390704/0.728163|
|999501|available|0.559866/0.431922|0.559972/0.431724|
|999501|outage_60_90|6.392666/0.959813|6.377807/0.958807|
|999501|outage_120_180|1.318458/0.548548|1.318610/0.548322|
|999502|available|1.138818/0.385714|1.139227/0.385985|
|999502|outage_60_90|3.510048/0.215191|3.520171/0.218583|
|999502|outage_120_180|1.213373/0.393685|1.213221/0.393884|
|169003|available|0.946657/0.673460|0.959151/0.666817|
|169003|outage_60_90|2.023029/0.165834|2.045948/0.171893|
|169003|outage_120_180|3.365858/0.728913|3.382844/0.729298|
|169004|all|refused|refused|

The changes are small and mixed: seed900 long-gap H improves0.0078m,999501 long-gap H worsens0.00015m,999502 short-gap H worsens0.0101m, late169003 worsens across H segments. This supports fixing an exact frame error, not claiming statistically meaningful accuracy or improved service. No gates, priors, IMU specs, noise or scenario parameters were relaxed. Warm production budget JSON and signed CSV traces are EXACTLY unchanged on900/999501/999502 (asserted in build_report.py); the deployed opt-in sensor initializer changes.

## Reproduction and residual plan

Use OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-audit-venv/bin/python. Run -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 999501 999502 --out PATH and -m scripts.audit_startup_transport --seeds 900 999501 999502 169003 169004 --out PATH. Parent sensor measurements were generated before startup.py edits; warm replay followed edits. Run -m pytest -q for regression. Raw traces/logs remain external, compact report/summary and code/tests are intended commit paths.

Whole-scheme audit remains incomplete. Next: (1) measure pre-gap forward bias/speed observability with an independently validated receiver/sensor model rather than more scalar NHC sweeps; (2) address late/refused sensor starts without weakening physics gates; (3) estimate and validate full joint startup/colored-GNSS/motion covariance on separate seeds with run-level NEES/NIS; (4) validate Earth-aware startup transport and independent matched-speed field outage tails; (5) implement HPL and fix DETECTION separately. Optional manifold RTS is postprocessing only and cannot repair the no-future-fix terminal gap causally.

Evidence is incremental under this directory. Final regression, independent verdict, commit and push status are recorded in delivery.json and the project manifest. No V0.8 claim.
