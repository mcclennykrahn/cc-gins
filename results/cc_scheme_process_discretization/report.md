# Process discretization: whole-scheme audit continuation

Candidate `scheme_process_discretization`; new_work=true; MID_AUDIT, NOT_PROMOTED.
Base 998e7cdf54b43901c67ea0529de455561b80d305 was pushed. Only pre-existing .dsh-prompts dirt; no pending source edits. Inherited paired_uncertainty analysis now independently reviewed PASS (reviews/paired_uncertainty_independent.json); no old negative trials reopened. This round adds a structural covariance diagnostic and tests, with no production/config change. DETECTION FAIL; confirmed_v08=false.

## Error budget measured first

Unchanged configs/example_sim.yaml: seed900,180s,dt0.01,score t>=30s; fresh held-out136001/136002; default init_seed0. Same-epoch IMU-origin errors; GNSS residual at true antenna. Outages half-open [60,90),[120,180); terminal180s posterior GNSS available, reported separately. Before and after budgets and signed CSVs byte-identical; native diagnostic reproduces them exactly (validation.json). Historical cfad161 7.173489m overall /28.257610m long-gap peak belongs to prior code, not an additional newly invented metric.

|Seed|Segment|Before=after H RMSE m|V RMSE m|H max m|H SSE %|
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|overall|7.019110|0.762560|27.684186|100.000|
|900|available_30_60|0.989350|1.185786|1.749826|0.397|
|900|available_90_120|0.767795|0.474157|1.185119|0.239|
|900|terminal_available|1.386857|0.378029|1.386857|0.003|
|136001|outage_60_90|1.111245|0.406275|1.797706|10.039|
|136001|outage_120_180|2.146190|0.383066|3.372681|74.894|
|136001|available|0.961804|0.535943|2.135637|15.066|
|136001|overall|1.567938|0.454594|3.372681|100.000|
|136001|available_30_60|1.071557|0.723808|2.135637|9.335|
|136001|available_90_120|0.837014|0.226503|1.610533|5.696|
|136001|terminal_available|1.147857|0.260809|1.147857|0.036|
|136002|outage_60_90|0.693969|0.204887|1.259724|2.360|
|136002|outage_120_180|3.060633|0.433704|5.521552|91.824|
|136002|available|0.769640|0.562553|1.673112|5.816|
|136002|overall|2.019387|0.458576|5.521552|100.000|
|136002|available_30_60|0.797757|0.772644|1.649345|3.119|
|136002|available_90_120|0.736466|0.189854|1.673112|2.658|
|136002|terminal_available|1.536218|0.537501|1.536218|0.039|

Ten-second H/V RMSE bins versus time and their fractions of the full scored horizontal SSE are retained in before/budget.json and after/budget.json (`rows[].bins`); signed same-epoch errors are in errors_SEED.csv. Experimental signed traces are trace_SEED_MODE.npz. No per-bin denominator is substituted for the full scored denominator.

Seed900 final outage supplies98.462% of scored horizontal SSE, confirming the stated dominance hypothesis for this drive. Available H=.886598m supports approximately1m performance here. Other drives differ; earlier135001/135002 short-gap errors7.83–11.20m refute a universal small-error outage target. Current fresh long gaps account for74.89%/91.82% of SSE, rather than proving all-drive dominance.

|Seed|GNSS-only H/V RMSE m incl MP|30s raw INS H RMS/end, V end m|60s raw INS H RMS/end, V end m|
|---:|---|---|---|
|900|1.427/2.125|9.458/21.390, 37.583|42.694/101.889, 160.128|
|136001|1.535/2.223|11.476/25.039, 20.971|25.794/52.784, 69.530|
|136002|1.601/2.152|7.346/10.785, 24.026|36.942/52.404, 83.631|

Pure INS is exact truth initialized at each outage, raw biased IMU without aiding; not a prediction for a bias-estimating NHC filter. Seed900 mean forward speed30/60s=10.131/8.954m/s. Max20m/s is a ceiling;60s at that ceiling spans1.2km, a stress test rather than submeter guarantee.

Code-resolved units: sim.py:208 gyro30deg/h=1.45444e-4rad/s; sim.py:209 accel5mg=.04905m/s². Densities sim.py:55-58: ARW.3deg/√h=8.72665e-5rad/√s; VRW.1m/s/√h=.00166667m/s/√s. White samples divide by√dt, bias random walks multiply by√dt (sim.py:210-214). Default vibration and bias walks remain active although omitted in YAML.

One-axis straight-line raw-INS endpoint scales30/60s: accel bias22.073/88.290m; gyro bias gravity coupling6.421/51.365m; VRW.158/.447m; ARW.944/5.338m. These are independent idealized scales, not additive contributions to aided-filter SSE. GNSS sigma_h1m per axis,sigma_v2m,mp_sigma.5m gives stationary radial H√2.5=1.581m,V√4.25=2.062m; finite-track MP starts at zero. This explains GNSS-only errors greater than1m without a lever/frame defect.

Realistic planning: GNSS-only about1.6m H/2.1m V; aided available about1m H with warm start in these runs. Prior observed30s RMS roughly1–12m and60s seed90011m RMS/28m peak suggest metre-to-tens-of-metres outage expectations, not certified upper bounds. Vertical submeter-to~2m aided planning is scenario-specific; raw INS vertical drift is much larger. Tighter targets require calibrated bias/forward-speed aiding or a better IMU, tested over independent tails.

## End-to-end audit and bug accounting

No new production bug established; no speculative fix or NHC-sigma tweak made. Previously fixed noise conversion, t_start/repeated-duration scoring, and GNSS MP elapsed-time defects are recorded with old/corrected lines in results/cc_scheme_audit/report.md (external stage folder). Finite-injection covariance reset and sensor epoch validation were subsequently fixed; their evidence remains preserved in covariance_reset and imu_timestamp_contract folders. These are closed work, not fixes claimed for this round.

Current inspected locations (relative to repo):

* Truth/IMU sim.py:3-5,168-197 inverts filters.py:33-47: body-to-nav matrices,ENU/FLU,ZYX Euler,old-attitude specific force,velocity and second-order position before attitude update. No quaternion on this path. Gravity[0,0,-9.81]; optional matched Earth-rate attitude/Coriolis in both sides; fixed tangent frame omits transport. Shared inverse integrator establishes discrete consistency, not continuous physical realism.
* GNSS sim.py:218-254 and filters.py:127-129,282-286 use +R*lever from IMU to antenna with FLU lever[.5,0,1.2]. Multipath uses actual grid spacing. pipeline.py:482-487 only consumes valid same-epoch fixes; reported white R omits colored MP covariance, a known model limitation. Antenna-only reference and IMU-origin filter metrics remain distinct.
* InEKF filters.py:93-102,233-297: first-order covariance propagation, right-invariant SE_2(3), additive body biases,Joseph update and finite-injection covariance reset. Initial physical covariance mapped by303-319. Body velocity H has invariant cancellation of attitude, not a missing yaw column. Maneuvers and GNSS position history constrain biases indirectly; constant-speed straight motion plus lateral/vertical NHC cannot assure forward drift/heading observability.
* Constraints pipeline.py:378-382: NHC approximate (truth has slip/vertical motion sim.py:170-173),10Hz cadence; no forward speed sensor in YAML. ZUPT and odometry off. Optional causal stop evidence pipeline.py:328-349 cannot infer rest from quiet IMU alone. No unrequested motion sensor added.
* Initialization pipeline.py:132-158 is truth-relative warm start with covariance assumptions; it is not operational alignment. Shared init_seed0 allows paired comparisons but underexplores alignment variability.
* Outages/timing pipeline.py:321-325 propagates IMU[k] to state[k+1];593-606 logs posterior at same truth epoch. Invalid GNSS skipped while NHC/INS continue. Terminal180s correction cannot change prior outputs. No smoothing exists on this path. No RTS result claimed; any future smoother must report offline results separately, especially with no post-gap support beyond the final fix.

## New structural diagnostic

The unresolved approximation at filters.py:97-101 motivated testing whether first-order covariance truncation materially drives drift/calibration. Freeze each pre-step F,G; replace Phi by I+Fdt+F²dt²/2 and integrate Phi(s)L Phi(s)^T analytically, L=GQcG^T, retaining all polynomial product terms through dt^5 to preserve PSD. Only scoped experimental instrumentation changes; nominal mechanization, R,Q spectral density at nominal12m/s, constraints, sensor/initial draws stay matched. This jointly changes transition and Q: it does not isolate them individually. Frozen continuous F is not the exact linearization of discrete mechanize. No exact-discrete or calibrated-model claim.

|Seed|Segment|Native H/V RMSE m|Second-order H/V RMSE m|
|---:|---|---|---|
|900|outage_60_90|1.488475/0.676636|1.489200/0.676859|
|900|outage_120_180|11.016203/0.640390|11.018915/0.642547|
|900|available|0.886598/0.902407|0.887015/0.902570|
|900|overall|7.019110/0.762560|7.020863/0.763402|
|900|available_30_60|0.989350/1.185786|0.989694/1.185754|
|900|available_90_120|0.767795/0.474157|0.768323/0.474854|
|900|terminal_available|1.386857/0.378029|1.385748/0.380742|
|136001|outage_60_90|1.111245/0.406275|1.109338/0.406842|
|136001|outage_120_180|2.146190/0.383066|2.144830/0.383430|
|136001|available|0.961804/0.535943|0.961744/0.535973|
|136001|overall|1.567938/0.454594|1.566909/0.454832|
|136001|available_30_60|1.071557/0.723808|1.071392/0.723807|
|136001|available_90_120|0.837014/0.226503|0.837090/0.226645|
|136001|terminal_available|1.147857/0.260809|1.147047/0.261035|
|136002|outage_60_90|0.693969/0.204887|0.693534/0.205907|
|136002|outage_120_180|3.060633/0.433704|3.061647/0.432006|
|136002|available|0.769640/0.562553|0.769649/0.562537|
|136002|overall|2.019387/0.458576|2.019973/0.458019|
|136002|available_30_60|0.797757/0.772644|0.797592/0.772673|
|136002|available_90_120|0.736466/0.189854|0.736658/0.189657|
|136002|terminal_available|1.536218/0.537501|1.537114/0.535514|

Overall H change is+1.753mm,-1.029mm,+.586mm respectively. Tiny mixed responses do not support promoting this approximation as the dominant drift remedy at100Hz on these three drives. They do not prove all discretization error negligible at other dt/trajectories. All checkpoint scalar joint NEES values remain in experiment/comparison.json; three samples/default alignment do not establish covariance calibration or tails. Colored MP and operational initialization remain higher-priority unresolved structural work, consistent with prior paired MP controls.

|Seed|Epoch s|Native joint NEES/15|Diagnostic joint NEES/15|
|---:|---:|---:|---:|
|900|30.0|0.764326|0.764598|
|900|59.9|1.930087|1.930286|
|900|89.9|1.507945|1.509716|
|900|119.9|1.989727|1.990761|
|900|179.9|0.878014|0.878082|
|136001|30.0|2.107390|2.108814|
|136001|59.9|1.338757|1.339280|
|136001|89.9|1.333635|1.334111|
|136001|119.9|2.066971|2.066931|
|136001|179.9|1.195760|1.195864|
|136002|30.0|0.737387|0.737654|
|136002|59.9|0.559626|0.559634|
|136002|89.9|0.720699|0.720960|
|136002|119.9|0.729696|0.730288|
|136002|179.9|0.614849|0.614584|

## Regression, review and residual plan

Full regression451 passed in90.02s. New meaningful checks compare an integrated white-acceleration closed form, independent van Loan reference/convergence and PSD, plus exception-safe patch restoration. Independent code/evidence review PASS: reviews/process_discretization_independent.json. Independent native baseline metrics and signed traces matched exactly. Final report review recorded separately. Commit hash lives in external review.json/completed.md, avoiding a self-referential committed report.

Reproduce from repo root using /tmp/ccgins-accuracy-venv/bin/python and OPENBLAS_NUM_THREADS=1:
`-m scripts.audit_scheme --out OUTPUT/before --seeds 900 136001 136002`
`-m scripts.audit_process_discretization --out OUTPUT/experiment --seeds 900 136001 136002`
`-m scripts.audit_scheme --out OUTPUT/after --seeds 900 136001 136002`
`-m pytest -q`

This bounded diagnostic is complete; whole-scheme correction is not. No external blocker; remaining work needs new implementation/evidence: (1) causal colored-GNSS nuisance state with correctly initialized cross covariance and outage/reacquisition propagation, compared on disjoint seeds; (2) operational sensor-only alignment with explicit rest/forward-motion assumptions, refusal and covariance calibration; (3) independent tails/real-data applicability and DETECTION assessment after any justified structural change. Optional RTS remains separate offline work. No accuracy gain, complete-audit or V0.8 claim.
