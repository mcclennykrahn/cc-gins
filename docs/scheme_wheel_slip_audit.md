# Positioning scheme audit: scale/slip attribution

MID_AUDIT. Bounded new uncertainty/forward-speed investigation; no production change or promotion. DETECTION FAIL; confirmed_v08=false. Final validation records are listed below; whole-scheme acceptance remains open.

HEAD started at 07dcad0, matching origin/main. Only excluded .dsh-prompts dirt existed. The project manifest records exposure/antenna audits and subsequent bias, maneuver, wheel-health/cadence/scale trials as CLOSED. No incomplete tracked work was found; the two untracked wheel-slip source/test files and this external evidence were genuinely unfinished and have been resumed in this delivery. Direction and pending handoff read before implementation. This round continues the previous residual question: does acceleration-dependent wheel slip explain remaining scale-state uncertainty? It does not repeat a marginal-variance or NHC-sigma trial.

Protocol frozen in protocol.json before candidate runs. Native error decomposition completed first using configs/example_sim.yaml, seed900 and fresh held-outs999101/999102, 180s,100Hz IMU, scoring t_start30s. The baseline is unchanged; historical7.173m is not substituted for a newly measured baseline. All results are online posterior errors at the IMU origin. No smoother used.

## End-to-end code audit and limits

No new production bug established in this bounded inspection. File/line references below identify inspected implementations and limitations, not claims that every continuous-time equation is independently proven.

- Truth and frames: ccgins/sim.py:167–197 builds body FLU velocity, body-to-ENU rotations, and inverts the same discrete mechanization used by ccgins/filters.py:38–50: old-attitude specific force, second-order position, exponential rotation. Rotation matrices/SO(3) are used here, so no quaternion-order conversion occurs. Shared inverse synthesis makes closure a useful regression but not independent physical validation.
- Units: ccgins/sim.py:51–61 converts ARW0.3deg/sqrt(h) to0.3*pi/180/60rad/sqrt(s), VRW0.1m/s/sqrt(h) to0.1/60m/s/sqrt(s). Turn-on bias sampling at :208–209 resolves gyro30deg/h=0.000145444rad/s and accel5mg=0.04905m/s². Bias RW uses sqrt(dt) at :210–211; sample white standard deviations use density/sqrt(dt) at :213–214. Vibration adds sample standard deviations to intrinsic white noise, a declared simulator assumption rather than independent variances. Filter noise ccgins/filters.py:58–81 uses the same rule at nominal speed, not actual truth speed.
- Gravity/Earth: ccgins/sim.py:176–194 and ccgins/filters.py:38–50 use matching gravity and optional Earth rotation/Coriolis. Default fixed ENU gravity[0,0,-9.81], no Earth rate; transport/curvature omitted. This is a local simulation approximation, not an Earth-model sign bug.
- GNSS: ccgins/sim.py:218–247 uses antenna p+R*lever, white sigma_h1m/axis, sigma_v2m, Gauss-Markov multipath sigma0.5m/tau30s, real rounded grid spacing and half-open outage windows. ccgins/filters.py:243–271 predicts the same positive body lever and estimates colored receiver error. Multipath begins at zero, so stationary accuracy is a reference rather than exact finite-run law. ccgins/pipeline.py:195–264 validates grid alignment. scripts/audit_scheme.py:125–136 scores GNSS against antenna truth; filter errors use IMU-origin truth. No GNSS interpolation over outages.
- InEKF: ccgins/filters.py:358–380 implements invariant gravity/bias/Earth Jacobians; :382–405 uses SE_2(3) injection and covariance reset; :407–421 maps antenna/body-speed and physical position covariance. Biases are additive body-frame states. Propagation :185–211 uses first-order navigation Phi/Qd, exact decoupled colored-state discretization, and wheel scale RW. Higher-order integration is an approximation; existing negative discretization trials are not unfinished work.
- Observability/constraints: ccgins/filters.py:413–416 observes body velocity; ccgins/pipeline.py:504–508 constrains only lateral/vertical NHC components. It cannot directly observe forward speed; pitch/forward accelerometer bias remain weakly separated on quiet straight segments. ccgins/sim.py:170–174 permits lateral slip/heave, so NHC is approximate. Optional ZUPT and wheel updates at ccgins/pipeline.py:450–476 are absent from the native baseline. A wheel NIS gate cannot guarantee slip health.
- Startup/covariance: ccgins/pipeline.py:159–185 explicitly uses truth-perturbed warm initialization, zero initial bias mean and SI bias covariance. Sensor-only startup/refusal is separate at :303–318. Thus native accuracy is conditional on a synthetic warm start and does not measure deployable startup availability.
- Outages/logging: ccgins/pipeline.py:617 skips invalid GNSS, :729–744 logs same-epoch posterior with physical covariance. scripts/audit_scheme.py:16–95 partitions [60,90),[120,180), with the received180s endpoint separately available; bins retain the terminal sample. Ten-second CSV/JSON evidence exposes recovery transients. No RTS/backward pass exists in this study; any future smoother must be reported as offline post-processing.
- Added wheel: ccgins/wheel.py:65–69 synthesizes (1+scale)*(1+acceleration_slip)*forward+white_noise. ccgins/filters.py:142–154,:206–208 and ccgins/pipeline.py:323–326 enable the existing persistent scale state/prior/RW. ccgins/zupt.py:210–234 predicts wheel-point geometry including Earth-rate removal and estimates scale, but has no acceleration-slip state. That is an explicit model limitation, not a newly discovered unit/sign defect.

## Scenario fairness and physical expectations

A60s gap at20m/s covers1.2km; this is a reasonable industrial-MEMS stress test, not a credible universal sub-metre online requirement. vmax20 is a cap: actual per-gap mean speeds and measured distances are in baseline/budget.json (scenario_exposure and pure_ins_truth_initialized). Seed900 actually travels303.850m in the30s gap (mean10.128m/s) and537.138m in the60s gap (mean8.952m/s); this run is therefore not a measured20m/s outage demonstration. No matched-speed field validation is claimed.

The flat one-axis uncompensated accel-bias endpoint standard deviation is22.0725m at30s and88.29m at60s; gyro-tilt bias contributes6.42063m/51.3650m. These are turn-on priors, not aided posterior RMSE. Full white/vibration/walk endpoint expectations and measured truth-initialized pure INS H/V are retained in baseline/budget.json. Pure INS starts from exact true navigation at each gap, retains actual uncorrected sensor bias/noise, and is a diagnostic, not another deployable estimator.

GNSS-only stationary radial RMS is sqrt(2*(1²+0.5²))=1.581m, vertical sqrt(2²+0.5²)=2.062m. Temporal correlation/startup and finite sampling cause measured deviations. GNSS alone offers no outage estimate. Provisional engineering objectives (not acceptance gates or guarantees): available H1–2m,V a few metres;30s H a few metres (~5m screen),V a few metres;60s H order10m (~15m screen),V a few metres. The held-out spread and seed900 final error show why maximum outage error must be reported separately.

## Paired sensor controls

All four arms enable exactly the same existing wheel scale state with1% prior and1e-5/sqrt(s) RW;0.05m/s white measurement sigma. nominal retains default scale and acceleration slip0.003 per m/s². no_slip removes only that slip coefficient; no_scale sets scale sigma/RW to zero; no_scale_no_slip removes both. Estimator priors remain identical even in zero-scale controls, so this is a sensor-factor experiment, not a joint sensor/filter retuning.

Every arm receives the same IMU/GNSS/initialization and the wheel generator consumes identical random draws. tests/test_audit_wheel_slip.py checks identical white noise and the multiplicative scale×slip interaction. No true_scale diagnostics enter filtering. Removing a simulator error is a changed-sensor counterfactual, not an available online correction. The frozen criterion supports dominant-slip attribution only if removal improves BOTH long-gap H RMSE and H normalized NEES on BOTH held-outs. Three seeds do not validate nominal95% coverage; within-drive coverage/NEES are correlated diagnostics.

## Fresh native measured error budget

|Seed|Available H/V m|30s H/V m|60s H/V m|Overall H m|60s H SSE %|GNSS-only H/V m|
|---|---|---|---|---|---|---|
|900|0.866504/0.803878|1.612060/0.542102|11.057185/0.597053|7.049255|98.3498|1.427352/2.124529|
|999101|0.982338/0.366887|4.616343/0.196561|7.705161/0.350437|5.327067|83.6291|1.720128/1.819198|
|999102|1.165265/0.742041|3.386172/0.372224|4.011991/0.441620|3.044589|69.4118|1.376496/2.104248|

Seed900 final-gap maximum H error27.843559m; current overall7.049255m is distinct from the historical7.173m baseline. Native navigation is unchanged. Long-gap dominance is confirmed on all three, but not universal ≤1m GNSS-available accuracy:999102 reaches1.165265m.

|Seed|Pure INS30s H/V RMSE m; endpoint H m|Pure INS60s H/V RMSE m; endpoint H m|
|---|---|---|
|900|9.458108/17.060808; 21.390072|42.694049/71.524116; 101.888813|
|999101|16.598395/5.420714; 34.300851|44.857650/9.694804; 100.421687|
|999102|10.728398/4.206200; 24.570731|51.477706/7.221151; 118.670396|

## Paired before/after per segment (added wheel only)

|Seed|Arm|Available H m|30s H m|60s H/V m|Overall H m|60s H NEES/2|60s H coverage95|
|---|---|---|---|---|---|---|---|
|900|nominal|0.698482|0.902798|2.744427/0.319785|1.835481|1.537545|1.000000|
|900|no_slip|0.670752|0.376226|2.606411/0.308871|1.709963|1.126839|1.000000|
|900|no_scale|0.726649|0.934095|2.758644/0.319726|1.851439|1.600555|1.000000|
|900|no_scale_no_slip|0.694829|0.407497|2.616172/0.308821|1.721167|1.153059|1.000000|
|999101|nominal|0.685318|0.345410|0.370422/0.233848|0.516475|0.221175|1.000000|
|999101|no_slip|0.879380|0.755503|0.940583/0.241994|0.881678|0.802013|1.000000|
|999101|no_scale|0.681325|0.352523|0.402172/0.232576|0.524747|0.264887|1.000000|
|999101|no_scale_no_slip|0.877938|0.778122|0.933804/0.240673|0.882154|0.772153|1.000000|
|999102|nominal|0.969970|1.724699|1.408720/0.402247|1.328345|3.891173|0.168333|
|999102|no_slip|0.961967|1.001216|1.099366/0.403503|1.026643|2.159077|1.000000|
|999102|no_scale|0.969716|1.666529|1.413908/0.402218|1.315573|3.840787|0.168333|
|999102|no_scale_no_slip|0.966367|0.946745|1.106977/0.403536|1.021224|2.122311|1.000000|

Frozen dominant-slip hypothesis REJECTED; no estimator or sensor promotion. With the persistent scale state, removing acceleration slip changes long-gap H RMSE9002.744427→2.606411m,9991010.370422→0.940583m,9991021.408720→1.099366m. The held-out999101 regression alone fails the frozen joint criterion. Its NEES rises from below1 toward1, which is an improvement in calibration distance, not an overconfidence regression. Removing slip is neither a reliable accuracy improvement nor proof that slip dominates remaining covariance error. The no-scale controls expose scale/slip interaction and route/seed dependence; they do not establish an online correction. All exact numbers come from slip.json and traces, with vertical, ten-second, along/cross-track and consistency budgets retained.

The correct next step is not another white-sigma adjustment or speculative extra slip state based on these three runs. Residual work: independent-run joint innovation/state consistency with enough frozen runs to bound tails, evaluate sensor-only startup/refusal availability, and wheel slip-health evidence from independently characterized real sensors before deployment. Forward bias/tilt observability and matched-speed field tails remain unresolved. HPL is unimplemented; DETECTION remains FAIL and confirmed_v08=false.

## Validation and delivery status

Focused factorial RNG/interaction test passes. Fresh native and all twelve factorial-arm replays exactly match the original JSON evidence. Independent review PASS is recorded in reviews/independent.md, including84 independent arm/segment metric checks and an exact fresh held-out error/covariance replay. Full regression PASS:753 passed in445.65s (0:07:25), command /workspace/venvs/ccgins/bin/python -m pytest -q. The final commit and delivery state are recorded in delivery.json. This round is a bounded new uncertainty/forward-speed investigation, not scoring-only hardening. No production bug was proven and no navigation patch was justified. Whole-scheme acceptance remains MID_AUDIT, with no execution blocker; residual_plan.json names the remaining work.

Reproduce using OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /workspace/venvs/ccgins/bin/python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 999101 999102 --out <out>/baseline, then the same Python -m scripts.audit_wheel_slip --out <out>. Full regression: python -m pytest -q. Independent raw-trace verification is in reviews/.
