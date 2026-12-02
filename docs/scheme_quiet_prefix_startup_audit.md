# Whole-scheme audit checkpoint: quiet-prefix startup liveness

Candidate `startup_prefix_1796188030148072270`; parent `d7296c8`; new_work=true. MID_AUDIT; DETECTION FAIL; confirmed_v08=false.

## Error budget measured first

Fresh runs use configs/example_sim.yaml exactly: seed900 and held-outs997701/997702, 180s, t_start30s. This config now enables colored GNSS states. Historical 7.173m/28m and the older white-config 7.019m result are not current measurements. Before/after are identical because the default synthetic warm start does not enter sensor_startup.

|Seed|Segment|H RMSE before/after m|V RMSE m|H max m|H SSE %|
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.612060 / 1.612060|0.542102|2.594549|1.045|
|900|outage_120_180|11.057185 / 11.057185|0.597053|27.843559|98.350|
|900|available|0.866504 / 0.866504|0.803878|1.714647|0.605|
|900|overall|7.049255 / 7.049255|0.678215|27.843559|100.000|
|900|available_30_60|0.950001 / 0.950001|1.076772|1.714647|0.363|
|900|available_90_120|0.772286 / 0.772286|0.367099|1.183912|0.240|
|900|terminal_available|1.252892 / 1.252892|0.344534|1.252892|0.002|
|997701|outage_60_90|5.484411 / 5.484411|0.515570|9.072154|55.706|
|997701|outage_120_180|3.367750 / 3.367750|0.290190|4.872990|42.010|
|997701|available|0.784612 / 0.784612|0.371042|1.792773|2.284|
|997701|overall|3.285104 / 3.285104|0.376713|9.072154|100.000|
|997701|available_30_60|0.784736 / 0.784736|0.461251|1.543450|1.140|
|997701|available_90_120|0.778947 / 0.778947|0.250858|1.656565|1.124|
|997701|terminal_available|1.792773 / 1.792773|0.190876|1.792773|0.020|
|997702|outage_60_90|1.988205 / 1.988205|0.140682|2.958180|3.601|
|997702|outage_120_180|7.092144 / 7.092144|0.374554|19.041244|91.652|
|997702|available|1.612593 / 1.612593|0.514108|2.910387|4.746|
|997702|overall|4.683726 / 4.683726|0.407263|19.041244|100.000|
|997702|available_30_60|1.861577 / 1.861577|0.631673|2.327630|3.157|
|997702|available_90_120|1.318987 / 1.318987|0.361202|2.910387|1.585|
|997702|terminal_available|1.146970 / 1.146970|0.069603|1.146970|0.004|

Seed900 final gap supplies 98.350% of horizontal SSE. Along-track accounts for 93.577% of that gap's H SSE. GNSS-available H RMS is 0.866504m. Thus the stated dominance hypothesis holds for900, but997701 is short-gap dominated. Held-out997702 available RMS1.613m refutes a universal <=1m ceiling.

Seed900 GNSS-only antenna H/V RMS is 1.427352/2.124529m. Its truth-initialized raw INS (diagnostic only, not deployable) has 30s H RMS/end9.458108/21.390072m and60s42.694049/101.888813m. Both full H/V and10s time bins are in baseline/budget.json.

## Units and realistic targets

ccgins/sim.py:55-58 converts ARW0.3deg/sqrt(h) to8.72665e-5rad/sqrt(s), VRW0.1m/s/sqrt(h) to0.00166667m/s/sqrt(s). Turn-on biases at sim.py:208-209 are30deg/h=1.45444e-4rad/s and5mg=0.04905m/s², not degrees/second or m/s². Bias RW uses3deg/h/sqrt(h) and0.05mg/sqrt(s); vibration sample standard deviations add to white sample standard deviations at sim.py:213-214. NoiseParams.from_spec matches this definition at nominal12m/s (filters.py:61-71), not the realized speed.

|Unaided endpoint scale, per axis|30s m|60s m|
|---|---:|---:|
|Accel turn-on bias: b*T²/2|22.073|88.290|
|Gyro turn-on bias gravity coupling: g*b*T³/6|6.421|51.365|
|Base accel white: a*T^1.5/sqrt(3)|0.158|0.447|
|Base gyro white: g*w*T^2.5/sqrt(20)|0.944|5.338|

These are analytical first-order scales, not additive measured causes. They omit bias RW, vibration and initial errors. GNSS sigma_h1m per horizontal axis, sigma_v2m, multipath0.5m per axis implies stationary marginal H/V RMS1.581/2.062m; finite correlated zero-start multipath explains sample variation. A practical planning goal is ~1m available H RMS, low single digits for30s, several to low tens for60s; these are conditional engineering goals, not guaranteed gates. Seed900 mean gap speeds10.13/8.95m/s show vmax20 is not sustained20. A60s loss at20m/s spans1.2km, a demanding reasonable test of this IMU grade; sub-metre universal online performance is unsupported.

## End-to-end re-examination at this checkout

- Truth/IMU: sim.py:111-194 builds ENU navigation/FLU body, body-to-nav rotations; geometry.py uses rotation matrices, no quaternion state. Inverting old-R acceleration and second-order position matches filters.py:37-48 mechanization. Default constant9.81 gravity and omitted Earth rotation are matched; optional Earth rate/Coriolis inverse is present. Fixed tangent plane, no transport rate, and identical truth/filter integrator are optimistic scenario limitations, not established conversion bugs.
- GNSS: sim.py:216-252 adds +R*lever at actual GNSS epochs, evolves multipath with rounded-grid elapsed time, and masks half-open outages. filters.py:243-249,407-411 agree in sign/frame/Jacobian. pipeline.py:321 enables colored states in the current config; filters.py:199-207 has exact Gauss-Markov decay/Q. Temporal GNSS correlation is therefore now represented, unlike the stale handoff description.
- InEKF: filters.py:186-217 subtracts estimated body biases, uses first-order Phi and Qd, then mechanizes. Invariant F/G at358-380, injection382-390 and Joseph/reset update214-240 match the selected convention. First-order noise integration and nominal-speed vibration are approximations. NHC body-velocity Jacobian413-416 constrains lateral/vertical only; forward speed/accel-bias/tilt observability remains maneuver-dependent. Existing negative parameter/discretization studies remain CLOSED; no additional Q tweak promoted.
- Constraints: pipeline.py:504-510 applies NHC at its cadence; simulated slip/vertical velocity are small but nonzero (sim.py:170-174). Motion/ZUPT and wheel updates are optional at pipeline.py:445-479. No wheel, heading sensor, ZUPT or learned sensor is silently added to the reference scenario. Prior separately configured wheel experiment already addresses along-track observability, and its results cannot be relabeled as base accuracy.
- Initial alignment: pipeline.py:159-185 remains a truth-perturbed synthetic warm start. sensor_startup is separate and selected explicitly; its diagonal joint prior and forward-motion/small-slip assumptions remain limitations. A newly established quiet-prefix liveness bug is detailed below.
- Timing/scoring/outages: pipeline.py:429-443 propagates sample k to k+1; GNSS validity controls updates. Logging734-742 uses truth and estimate at the same epoch and IMU origin. GNSS-only scoring subtracts +R*lever at the antenna. Outages[60,90),[120,180), scoring>=30s; terminal180s fix is separate and cannot retroactively repair the final gap. No backward smoother is included. RTS, if added, must be reported separately as offline.

## Established bug, rejected fix, and corrected fix

Pre-fix ccgins/startup.py:124 reads the longest quiet prefix from the complete recording; the static branch starts at old line128 and heading loop at old line170 requires gi>k_level1. Uniform forward translation with quiet IMU can consume every GNSS epoch, so the steady-moving leveling path is never tried despite valid independent GNSS evidence. The exact20s10m/s fixture is refused before; corrected code accepts at12s with0.107958m/s² GNSS acceleration bound, exact forward velocity and zero tilt. Evidence: reproduction_before.json / reproduction_after.json and tests/test_startup.py:test_quiet_translation_starts_without_waiting_for_future_motion.

The first candidate clipped leveling to2s. Independent review FAIL found it accepted sustained1m/s² acceleration with5.820deg false tilt and only0.349deg sigma. That candidate is REJECTED; its experiment output is preserved in rejected/, and initial review is retained. Corrected startup.py:128-161 only routes to the existing GNSS acceleration/turn-bounded steady fallback when valid pre-deadline fixes are entirely consumed by the quiet prefix. Constant acceleration now refuses; no-fix still reports a course refusal. No threshold was relaxed and no truth enters startup. Full-record prefix scanning and future-dependent branch selection still exist; this is a bounded liveness repair, not a proof of universal causal startup.

## Paired validation and scope

Same sensor draws/seeds900,997701–997708 were run before and after with both warm and sensor startup. All9 sensor attempts were scorable by30s before and after (8/8 held-outs); paired result JSON is exactly identical. Thus no random-scenario service-rate gain is claimed, and the handoff4/8 is a different earlier split. The new gain is only the separately constructed quiet-translation liveness case. baseline/after contain identical per-segment H/V budgets and byte-identical signed histories on900/997701/997702. startup_before.json/startup_after.json contain all9 paired per-segment results; refused cases are never assigned an RMSE.

Exposure/antenna dirty work was already closed by bffc942 (and c9057f5); initial checkout d7296c8 equals origin/main with only excluded .dsh-prompts dirt. Current external review manifest still points to427bb1f; this delivery appends current evidence without rewriting prior results or upgrading DETECTION. No unrelated paths or docs/target deletions are included.

## Residual plan / honest stop

MID_AUDIT: no base accuracy improvement and no new along-track estimator is claimed. Next prioritize maneuver-aware pre-gap forward-speed/accel-bias observability using fresh paired held-outs; evaluate the existing explicit wheel configuration only as a separate sensor scenario. Rewrite startup candidate selection sequentially with independent leveling confirmation, reverse-motion/acceleration tests and joint covariance; expand service denominators beyond this descriptive9-run sample. Uncertainty calibration and independent matched-speed field tails require further evidence. Current DETECTION v3 one-shot report0027d7a still FAIL; no gate changes or V0.8 claim. No external blocker; bounded evidence scope is the stop reason.

Final regression: 723 passed in 145.95s; focused startup: 9 passed. Independent code review PASS after physical and refusal-diagnostic corrections. The earlier full-suite run (722 passed, 1 failed) imported the pre-correction refusal diagnostic; pytest.txt preserves it, and pytest_final.txt records the corrected full-suite PASS. Evidence review is recorded separately in reviews/. Reproduce from the repository root:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. /workspace/venvs/ccgins/bin/python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 997701 997702 --out /tmp/quiet-budget
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. /workspace/venvs/ccgins/bin/python -m scripts.experiment_startup --config configs/example_sim.yaml --jobs 3 --out /tmp/quiet-startup.json 900 997701 997702 997703 997704 997705 997706 997707 997708
```
