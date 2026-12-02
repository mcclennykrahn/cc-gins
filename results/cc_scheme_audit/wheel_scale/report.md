# Wheel scale observability and measured positioning budget

MID_AUDIT; bounded investigation NOT_PROMOTED. No production navigation changes. DETECTION FAIL; confirmed_v08=false.

Initial HEAD cfbe04e matched origin; only excluded .dsh-prompts dirt. Manifests record exposure/antenna and earlier negative trials as closed. No incomplete tracked work resumed. New frozen seeds 900/999001/999002; last two are held-outs. Baseline completed before candidate runs. Config configs/example_sim.yaml:180s,100Hz, scoring t_start30s; GNSS sigma_h1m/axis, sigma_v2m, mp_sigma0.5m/tau30s. Same-epoch posterior at IMU origin; antenna GNSS scored at p+R*lever. Half-open gaps[60,90),[120,180); terminal180s is separately available. Ten-second bins, vertical errors, GNSS-only and pure INS in before/budget.json.

## Native measured error budget

|Seed|Available H/V|30s H/V|60s H/V|Overall H|60s H SSE %|GNSS-only H/V|
|---|---|---|---|---|---|---|
|900|0.866504/0.803878|1.612060/0.542102|11.057185/0.597053|7.049255|98.3498|1.427352/2.124529|
|999001|0.837418/0.823595|1.119750/0.713942|2.106694/0.431137|1.518377|76.9510|1.649693/2.007149|
|999002|0.861390/0.678599|1.528296/0.444070|3.947209/0.207628|2.644230|89.0743|1.437602/2.139146|

Seed900 confirms long-gap dominance; current overall is not the historical7.173m baseline. Seed900 maximum long-gap error: 27.843559112030007m. No historical-to-current improvement claimed.

## Paired structural and variance candidates

Explicit added-wheel scenario, not base sensors. Default WheelSpec:1% turn-on scale sigma,1e-5/sqrt(s) scale RW,0.05m/s white sigma, acceleration slip0.003 per m/s². All four arms retain identical RNG consumption. Uncalibrated, marginal_variance and scale_state receive exactly identical speed observations. Marginal variance uses hypot(0.05,0.01*abs(measured speed)); it approximates marginal uncertainty but ignores persistent correlation, so it is not calibrated covariance. scale_state enables existing wheel_scale_state with matching simulator prior/RW, not truth-based initialization. Calibrated_sensor_control is a DIFFERENT SENSOR assumption with scale sigma/RW zero; slip/noise remain. No true_scale field feeds filtering. No tuning after held-out outcomes.

|Seed|Arm|Available H|30s H|60s H|Overall H|60s V|60s H coverage95|
|---|---|---|---|---|---|---|---|
|900|uncalibrated|1.295301|1.716671|3.594421|2.534816|0.316966|0.075000|
|900|marginal_variance|1.166327|1.679103|3.616154|2.517005|0.325114|0.113333|
|900|calibrated_sensor_control|0.575844|0.638338|2.688780|1.761845|0.318966|1.000000|
|900|scale_state|0.698482|0.902798|2.744427|1.835481|0.319785|1.000000|
|999001|uncalibrated|4.149644|5.838053|6.218484|5.400393|0.212634|0.000000|
|999001|marginal_variance|3.707619|5.570583|5.629039|4.936821|0.242615|0.000000|
|999001|calibrated_sensor_control|0.786094|0.791767|0.406745|0.662460|0.380599|1.000000|
|999001|scale_state|0.782514|1.545139|0.478602|0.902171|0.378241|1.000000|
|999002|uncalibrated|1.597467|1.382022|3.827155|2.694154|0.120756|0.103333|
|999002|marginal_variance|1.419959|1.310264|3.773466|2.615774|0.120843|0.146667|
|999002|calibrated_sensor_control|0.639757|0.402761|2.100395|1.399924|0.117207|0.600000|
|999002|scale_state|0.670845|0.451172|2.067278|1.388954|0.117550|0.990000|

Measured conclusion: the existing persistent scale state reduces long-gap H RMSE versus the identical uncalibrated stream on all three seeds (3.594421→2.744427m,6.218484→0.478602m,3.827155→2.067278m). Marginal variance changes those errors only to3.616154/5.629039/3.773466m and leaves long-gap coverage0.1133/0/0.1467. Treating correlated scale uncertainty as white noise is inadequate in this bounded test; enable and validate the existing scale state in a future explicit wheel deployment rather than claiming variance inflation calibrates it. No default change is made.

Persistent scale-state estimation is compared directly with the same uncalibrated stream, rather than pretending a white-noise increase estimates scale. Three seeds are diagnostic only, not a promotion or integrity trial. Slow-slip, calibration excitation, innovation serial dependence, sensor-only startup and field behavior remain unverified.

## End-to-end correctness and physical budget


- Truth/IMU: sim.py:170–197 and filters.py:38–50 consistently use ENU/FLU, body-to-navigation SO(3), old-attitude acceleration, second-order position, exponential rotation; no quaternion path. Inverse synthesis shares mechanization assumptions, so exact closure is not independent physical validation. Gravity fixed[0,0,-9.81]; Earth rate/Coriolis optional and paired, default absent; local tangent approximation omits transport/curvature.
- Noise: sim.py:208–214 resolves units and samples bias walks with sqrt(dt). Vibration adds sample standard deviations to intrinsic noise rather than independent variance; this is the declared simulation model, not newly proven corruption. filters.py:185–211 uses first-order navigation Phi/Q and exact independent colored GNSS block. High-order discretization remains a documented approximation, not an evidenced new bug.
- GNSS: sim.py:218–247 models positive body lever arm, colored multipath at actual grid spacing and half-open validity. filters.py:243–271 includes antenna prediction/colored states. pipeline.py:195–264 validates epoch alignment. No new frame/sign/timing defect established.
- InEKF: filters.py:358–380 includes gravity, bias and optional Earth Jacobians; :382–405 uses group injection/reset; :407–421 maps antenna/body-speed observations and physical position covariance. Forward speed remains directly unconstrained by lateral/vertical NHC; tilt/forward bias separation requires informative maneuvers or another sensor. Prior negative maneuver trials remain evidence.
- Constraints: pipeline.py:504–508 applies NHC, while sim.py:170–174 permits slip/heave. Correlated/modelled vehicle residuals limit white pseudo-measurement assumptions. Optional zero velocity and mounted wheel (pipeline.py:467–476; zupt.py:210–234) are absent from baseline. A wheel innovation gate is not a slip-health guarantee.
- Startup: pipeline.py:159–185 uses truth-perturbed warm start and SI covariance. Sensor-only startup/refusal is separate (:303–318); this experiment cannot claim deployment availability. Initial bias means zero, bias priors broader than simulator turn-on; no unit mismatch proven.
- Outages/scoring: pipeline.py:617 skips invalid GNSS and :729–744 records same-epoch posterior. audit_scheme.py:16–95 partitions windows; :125–136 scores GNSS antenna. No missing GNSS interpolation. No smoother implemented or used. A future manifold RTS result must be labelled offline and cannot improve an online service claim.

No new production bug was confirmed; no speculative fix was made. These code checks are bounded inspection plus existing regression evidence, not independent validation of every continuous-time equation.


Additional scale path inspection: wheel.py:65–68 generates persistent multiplicative scale; filters.py:142–154 initializes its independent state/prior and :206–208 propagates RW; pipeline.py:323–326 enables only when odometry exists. zupt.py:223–232 predicts (1+s)*wheel-point speed and includes derivative h for the scale state. No sign/unit bug established. This round fixes no speculative production bug.

Bias units resolved at sim.py:208–209:30deg/h =0.000145444rad/s;5mg =0.04905m/s². Densities sim.py:55–56 divide ARW/VRW by60; samples :213–214 divide by sqrt(dt). One-axis flat pure-INS endpoint accelerator-bias standard deviations22.0725/88.29m at30/60s; gyro-tilt bias6.42063/51.3650m. These are prior endpoint contributions, not online RMSE or independent of turns. Full measured truth-initialized uncompensated INS:

Seed900: `[{"start": 60.0, "duration": 30.0, "actual_start": 60.0, "actual_end": 90.0, "propagated_duration": 30.0, "n_steps": 3000, "rmse_h": 9.458107831782744, "rmse_v": 17.06080789456688, "end_h": 21.39007151153349, "end_v": 37.582548324749055, "mean_speed": 10.13139364065889}, {"start": 120.0, "duration": 60.0, "actual_start": 120.0, "actual_end": 180.0, "propagated_duration": 60.0, "n_steps": 6000, "rmse_h": 42.69404880262176, "rmse_v": 71.52411572721677, "end_h": 101.8888134571646, "end_v": 160.12797197815084, "mean_speed": 8.954236362475886}]`
Seed999001: `[{"start": 60.0, "duration": 30.0, "actual_start": 60.0, "actual_end": 90.0, "propagated_duration": 30.0, "n_steps": 3000, "rmse_h": 9.159135971258275, "rmse_v": 5.5317127097048475, "end_h": 22.460649626139745, "end_v": 13.289222419782435, "mean_speed": 15.92113747168697}, {"start": 120.0, "duration": 60.0, "actual_start": 120.0, "actual_end": 180.0, "propagated_duration": 60.0, "n_steps": 6000, "rmse_h": 50.76372693554307, "rmse_v": 31.122825826692985, "end_h": 130.33668619434806, "end_v": 70.00137633170664, "mean_speed": 5.376186473912617}]`
Seed999002: `[{"start": 60.0, "duration": 30.0, "actual_start": 60.0, "actual_end": 90.0, "propagated_duration": 30.0, "n_steps": 3000, "rmse_h": 15.817065830763468, "rmse_v": 19.63748809345912, "end_h": 36.166265022690936, "end_v": 44.58280096906879, "mean_speed": 15.612552540922978}, {"start": 120.0, "duration": 60.0, "actual_start": 120.0, "actual_end": 180.0, "propagated_duration": 60.0, "n_steps": 6000, "rmse_h": 50.2373223381083, "rmse_v": 76.40718436682023, "end_h": 106.90585780512399, "end_v": 170.19199500954488, "mean_speed": 13.522861492915311}]`

GNSS-only radial stationary expectation sqrt(2*(1²+0.5²))=1.581m; vertical sqrt(2²+0.5²)=2.062m. Finite correlated samples vary and GNSS alone provides no outage solution. A60s gap at20m/s spans1.2km: reasonable industrial-MEMS stress test, not universal sub-metre online service. vmax is a cap; measured speed/exposure is in budget.json. Provisional engineering objectives (not altered gates): available H1–2m,V a few metres;30s H a few metres (~5m screen);60s H order10m (~15m screen),V a few metres. They are not guarantees across seeds.

## Residual plan

1. Persistent scale vs acceleration slip remains confounded: independent wheel calibration/slow-slip integrity and maneuver observability evidence before any sensor promotion.
2. Raise deployable sensor-only startup availability without truth-perturbed warm start; report refusals in service denominator.
3. Joint NEES/NIS and serial consistency across frozen held-outs, HPL implementation, matched-speed independent field tails.
4. DETECTION remains FAIL. Optional manifold RTS may be studied separately offline; none used here.

No execution blocker. Whole-scheme acceptance remains incomplete; this bounded study ends with explicit residual work. Reproduce with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /workspace/venvs/ccgins/bin/python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 999001 999002 --out <out>/before, then python -m scripts.audit_wheel_scale --out <out>. Independent review and full regression required before commit.
