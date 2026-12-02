# Wheel cadence and whole-scheme measured error budget

Status: MID_AUDIT. New bounded accuracy investigation, NOT_PROMOTED. No production navigation change or new confirmed implementation bug. DETECTION FAIL; confirmed_v08=false. Initial tracked tree clean at343f615, aligned with origin; only excluded .dsh-prompts dirt. Exposure/antenna and prior negative trials are closed in the manifest, not resumed work.

Baseline first: configs/example_sim.yaml,180s,100Hz, scoring from30s. Frozen seeds900/998901/998902; latter two are new held-outs, not used for tuning. GNSS sigma_h1m per axis, sigma_v2m, multipath sigma0.5m/tau30s. Half-open gaps[60,90),[120,180); terminal180s is available and separately scored. Logged same-epoch posterior is at IMU origin; GNSS-only errors use antenna p+R*lever. Ten-second time histories, vertical errors, consistency and exposure are in before/budget.json and cadence.json; traces retain independently recomputable errors.

## Measured native budget

|Seed|Available H/V m|30s H/V m|60s H/V m|Overall H m|60s H SSE %|GNSS-only H/V m|
|---|---|---|---|---|---|---|
|900|0.866504/0.803878|1.612060/0.542102|11.057185/0.597053|7.049255|98.3498|1.427352/2.124529|
|998901|1.138008/0.614956|6.556355/0.502569|9.872115/0.915762|6.933070|81.0475|1.731541/2.355184|
|998902|1.127916/0.722568|2.390031/0.628621|0.608736/0.468226|1.341343|8.2328|1.627136/2.066013|

Seed900 confirms long-gap dominance and sub-metre GNSS-available accuracy. Held-out998902 refutes universality of that dominance. Historical7.173m is a previously reported baseline, not the current colored-GNSS default; fresh current overall is7.049255m, max long-gap27.843559m. Do not compare historical and current values as this round's improvement.

## Pure INS expectations and measured truth-initialized propagation

Bias units resolved from executable code: sim.py:208 converts30deg/h to rad/s; :209 converts5mg to0.04905m/s². ARW/VRW divide by60 at sim.py:55–56, white densities divide by sqrt(dt) at:213–214. Turn-on biases are not posterior bias uncertainty. Flat constant-speed one-axis endpoint accelerator bias alone is22.0725/88.29m at30/60s; gyro tilt bias contributes6.42063/51.3650m. These are endpoint standard deviations, not trajectory RMSE. Full analytic kernels include white vibration and bias walks (scripts/audit_drift_prior.py:26–43). Exact per-seed measured pure-INS results below start each gap from true navigation state with uncompensated measured IMU; this is a diagnostic, not the online baseline.

Seed 900 pure INS: `[{"start": 60.0, "duration": 30.0, "actual_start": 60.0, "actual_end": 90.0, "propagated_duration": 30.0, "n_steps": 3000, "rmse_h": 9.458107831782744, "rmse_v": 17.06080789456688, "end_h": 21.39007151153349, "end_v": 37.582548324749055, "mean_speed": 10.13139364065889}, {"start": 120.0, "duration": 60.0, "actual_start": 120.0, "actual_end": 180.0, "propagated_duration": 60.0, "n_steps": 6000, "rmse_h": 42.69404880262176, "rmse_v": 71.52411572721677, "end_h": 101.8888134571646, "end_v": 160.12797197815084, "mean_speed": 8.954236362475886}]`

Seed 998901 pure INS: `[{"start": 60.0, "duration": 30.0, "actual_start": 60.0, "actual_end": 90.0, "propagated_duration": 30.0, "n_steps": 3000, "rmse_h": 11.291997707403373, "rmse_v": 5.432075345622284, "end_h": 26.662757500142, "end_v": 11.556623369698656, "mean_speed": 13.484768850748402}, {"start": 120.0, "duration": 60.0, "actual_start": 120.0, "actual_end": 180.0, "propagated_duration": 60.0, "n_steps": 6000, "rmse_h": 51.9330680544877, "rmse_v": 21.357043630482046, "end_h": 129.60286907568045, "end_v": 46.01330879973933, "mean_speed": 8.113007644814171}]`

Seed 998902 pure INS: `[{"start": 60.0, "duration": 30.0, "actual_start": 60.0, "actual_end": 90.0, "propagated_duration": 30.0, "n_steps": 3000, "rmse_h": 8.753185702263366, "rmse_v": 0.39525107277582494, "end_h": 20.02149694461827, "end_v": 0.3225166807275198, "mean_speed": 13.096251418643543}, {"start": 120.0, "duration": 60.0, "actual_start": 120.0, "actual_end": 180.0, "propagated_duration": 60.0, "n_steps": 6000, "rmse_h": 47.54477174834538, "rmse_v": 8.950724354566109, "end_h": 109.26378323846345, "end_v": 20.357117275925503, "mean_speed": 2.976221999285972}]`

## Paired added-wheel accuracy experiment

Explicit added sensor: WheelSpec(scale_sigma=0,scale_rw=0), nominal white sigma0.05m/s, default acceleration-dependent slip retained. This assumes calibrated scale, not an ordinary uncalibrated wheel. Generate one10Hz stream per seed and retain every1st/10th/50th observation; all start0.1s. Shared IMU/GNSS/truth and identical wheel errors at retained epochs. No interpolation or held-speed pseudo-updates, no noise retuning, no fault flags or truth fed to filter. Cadences10/1/0.2Hz are fixed before results. Previous wheel fault evidence remains applicable: healthy sampling results do not establish slip integrity.

|Seed|Arm Hz|Available H|30s H|60s H|Overall H|60s V|60s coverage95 H|
|---|---|---|---|---|---|---|---|
|900|10|0.575844|0.638338|2.688780|1.761845|0.318966|1.000000|
|900|1|0.713385|0.818997|2.883797|1.913669|0.347585|1.000000|
|900|0.2|0.735384|0.857012|2.612250|1.758138|0.346405|1.000000|
|998901|10|0.668952|0.766715|1.504145|1.095923|1.023575|0.365000|
|998901|1|0.733429|0.827711|1.308989|1.018448|1.016501|1.000000|
|998901|0.2|0.769452|0.998245|1.674703|1.247930|1.021658|0.936667|
|998902|10|0.815773|1.147031|0.639332|0.832352|0.501257|1.000000|
|998902|1|0.850208|1.094579|0.543964|0.804470|0.500328|1.000000|
|998902|0.2|0.830456|0.876363|0.435338|0.710912|0.481395|1.000000|

Relative to10Hz, lower cadence has mixed seed-dependent effects. Compared with native sensors, calibrated wheels greatly reduce seed900 long-gap error but10Hz slightly regresses the already-small long-gap error of998902. No accuracy promotion or universal benefit. A sparse speed input can constrain drift without high-rate perfect measurements; field cadence, calibration and slow-slip reliability remain unverified.

## End-to-end audit findings and limitations

- Truth/IMU: sim.py:170–197 and filters.py:38–50 consistently use ENU/FLU, body-to-navigation SO(3), old-attitude acceleration, second-order position, exponential rotation; no quaternion path. Inverse synthesis shares mechanization assumptions, so exact closure is not independent physical validation. Gravity fixed[0,0,-9.81]; Earth rate/Coriolis optional and paired, default absent; local tangent approximation omits transport/curvature.
- Noise: sim.py:208–214 resolves units and samples bias walks with sqrt(dt). Vibration adds sample standard deviations to intrinsic noise rather than independent variance; this is the declared simulation model, not newly proven corruption. filters.py:185–211 uses first-order navigation Phi/Q and exact independent colored GNSS block. High-order discretization remains a documented approximation, not an evidenced new bug.
- GNSS: sim.py:218–247 models positive body lever arm, colored multipath at actual grid spacing and half-open validity. filters.py:243–271 includes antenna prediction/colored states. pipeline.py:195–264 validates epoch alignment. No new frame/sign/timing defect established.
- InEKF: filters.py:358–380 includes gravity, bias and optional Earth Jacobians; :382–405 uses group injection/reset; :407–421 maps antenna/body-speed observations and physical position covariance. Forward speed remains directly unconstrained by lateral/vertical NHC; tilt/forward bias separation requires informative maneuvers or another sensor. Prior negative maneuver trials remain evidence.
- Constraints: pipeline.py:504–508 applies NHC, while sim.py:170–174 permits slip/heave. Correlated/modelled vehicle residuals limit white pseudo-measurement assumptions. Optional zero velocity and mounted wheel (pipeline.py:467–476; zupt.py:210–234) are absent from baseline. A wheel innovation gate is not a slip-health guarantee.
- Startup: pipeline.py:159–185 uses truth-perturbed warm start and SI covariance. Sensor-only startup/refusal is separate (:303–318); this experiment cannot claim deployment availability. Initial bias means zero, bias priors broader than simulator turn-on; no unit mismatch proven.
- Outages/scoring: pipeline.py:617 skips invalid GNSS and :729–744 records same-epoch posterior. audit_scheme.py:16–95 partitions windows; :125–136 scores GNSS antenna. No missing GNSS interpolation. No smoother implemented or used. A future manifold RTS result must be labelled offline and cannot improve an online service claim.

No new production bug was confirmed; no speculative fix was made. These code checks are bounded inspection plus existing regression evidence, not independent validation of every continuous-time equation.

## Fair targets and remaining work

A60s outage at20m/s is1.2km, a useful stress test for industrial MEMS, not a credible universal sub-metre online requirement. vmax20m/s is a cap, not measured constant speed (per-gap exposure/speed in budget.json). Descriptive engineering objectives: available H1–2m and V a few metres,30s H a few metres (5m screen),60s H order10m (15m screen),V a few metres. These are provisional goals, not changed DETECTION gates or guarantees. GNSS-only horizontal radial expectation with stationary multipath is sqrt(2*(1²+0.5²))=1.581m; V sqrt(2²+0.5²)=2.062m; finite correlated samples vary. Pure GNSS supplies no outage estimate.

Residual order: forward-speed observability with independent slow-slip/scale health evidence; deployable sensor-only startup/refusal and service availability; joint uncertainty/NEES/NIS calibration and HPL; matched-speed independent field tails; DETECTION. Optional manifold RTS separately offline. Whole-scheme acceptance remains incomplete. No execution blocker; bounded round ends with explicit residual work.

Reproduce using /workspace/venvs/ccgins/bin/python with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1: python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 998901 998902 --out <dir>/before; python -m scripts.audit_wheel_cadence --out <dir>. Validation and independent review are recorded in delivery.json.
