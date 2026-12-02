# Pitch excitation and whole-scheme error budget

Candidate `tilt_1796207012516988038`, parent `33d7c25`. MID_AUDIT; no base accuracy promotion. DETECTION remains FAIL; confirmed_v08=false.

Reproduce: `python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 998601 998602 --out <out>/before`, then `python -m scripts.audit_tilt --out <out>`. Run from repository root using the ccgins environment. Frozen seeds are in protocol.json. Review probes live under reviews/.

## State and measured budget first

Read owner direction first, then handoff and current project manifest. main equals origin/main; only .dsh-prompts was dirty. Exposure/antenna closed at bffc942; recent yaw/longitudinal negative trials are closed. No prior implementation was left incomplete. This round tests a new tilt/bias observability hypothesis, without changing production navigation.

Unmodified configs/example_sim.yaml, duration180s, dt0.01s, scoring t>=30s; seed900 plus fresh held-outs998601/998602 frozen before evaluation. Horizontal/vertical metrics are metres at the same-epoch IMU origin. Half-open outages[60,90),[120,180); the valid180s recovery fix is available, never part of the 60s outage.

|Seed|Segment|H RMSE|V RMSE|H max|H SSE fraction|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.612060|0.542102|2.594549|0.010452|
|900|outage_120_180|11.057185|0.597053|27.843559|0.983498|
|900|available|0.866504|0.803878|1.714647|0.006050|
|900|overall|7.049255|0.678215|27.843559|1.000000|
|900|available_30_60|0.950001|1.076772|1.714647|0.003630|
|900|available_90_120|0.772286|0.367099|1.183912|0.002399|
|900|terminal_available|1.252892|0.344534|1.252892|0.000021|
|998601|outage_60_90|4.525812|0.614453|7.554189|0.419877|
|998601|outage_120_180|3.614932|0.142902|7.662396|0.535747|
|998601|available|1.039516|0.547252|2.605112|0.044376|
|998601|overall|3.122522|0.451151|7.662396|1.000000|
|998601|available_30_60|1.137042|0.691125|2.605112|0.026502|
|998601|available_90_120|0.923937|0.349553|1.549221|0.017499|
|998601|terminal_available|2.340918|0.196012|2.340918|0.000374|
|998602|outage_60_90|1.719228|1.045605|2.256864|0.029845|
|998602|outage_120_180|6.864059|1.325760|11.455739|0.951475|
|998602|available|0.960966|0.544649|1.961131|0.018680|
|998602|overall|4.449053|1.019743|11.455739|1.000000|
|998602|available_30_60|0.891149|0.428163|1.387942|0.008019|
|998602|available_90_120|1.021285|0.631825|1.705493|0.010532|
|998602|terminal_available|1.961131|1.877341|1.961131|0.000129|

Historical7.173m overall and~28m outage maximum are supplied historical reports, not newly reconstructed baseline values. Current seed900 overall7.049255m and gap maximum27.843559m differ after prior promoted changes. The final gap contributes98.3498% of its H SSE; available H0.866504m supports the order-of-magnitude hypothesis. Available998601 is1.039516m: <=1m is not a universal guarantee.

## GNSS-only and pure INS

|Seed|GNSS H/V RMS|INS30 H RMS/end|INS60 H RMS/end|Gap mean speeds30/60|
|---|---:|---:|---:|---:|
|900|1.4274/2.1245|9.458/21.390|42.694/101.889|10.131/8.954|
|998601|1.6574/1.8051|14.036/31.872|27.816/58.871|8.557/8.929|
|998602|1.3979/2.2180|4.127/8.194|19.823/37.688|17.283/6.943|

Units resolved in code: ccgins/sim.py:208 converts30deg/h to0.000145444rad/s; :209 converts5mg to0.04905m/s². :51–60 converts ARW0.3deg/sqrt(h) to rad/sqrt(s) by DEG/60 and VRW0.1 by /60. :210–215 applies bias-walk sqrt(dt), white1/sqrt(dt), and additive speed-dependent sample vibration sigmas. Nominal per-axis unestimated accelerometer-bias endpoint scale0.5*b*T² is22.0725/88.29m at30/60s; gyro tilt g*b*T³/6 is6.42063/51.36504m. Combined flat20m/s white/vibration/walk horizontal endpoint prior33.0824/146.0153m is a diagnostic, not an aided forecast (scripts/audit_drift_prior.py:8–44). Exact-truth-entry INS in the table retains actual biases and noise, without oracle subtraction.

GNSS sigma_h1m is per axis, sigma_v2m, mp_sigma0.5m and tau30s. Stationary antenna H RMS sqrt(2*(1+.25))=1.581m, V sqrt(4+.25)=2.062m. Multipath starts at zero and remains temporally correlated; finite-drive empirical RMS differs. GNSS-only has no outage position estimate and is never interpolated over gaps.

## Error versus time, seed900 native

|Window start|H RMSE|V RMSE|H SSE fraction|
|---:|---:|---:|---:|
|30|1.316197|1.373728|0.002323|
|40|0.767821|1.132058|0.000790|
|50|0.620955|0.556442|0.000517|
|60|0.405447|0.532897|0.000220|
|70|1.769030|0.552451|0.004196|
|80|2.121875|0.540781|0.006036|
|90|0.880121|0.362268|0.001039|
|100|0.789884|0.416372|0.000836|
|110|0.625097|0.315722|0.000524|
|120|0.865706|0.389021|0.001005|
|130|2.112952|0.435310|0.005986|
|140|3.910160|0.559181|0.020498|
|150|7.072573|0.711518|0.067064|
|160|13.032748|0.744508|0.227722|
|170|22.207902|0.651742|0.661223|
|180|1.252892|0.344534|0.000021|

## Frozen pitch experiment, paired before/after

Added two smooth body-y pitch cycles during90–120s:0.08*sin(pi*x)^4*sin(4*pi*x), x=(t-90)/30. Native body velocity, slip/heave, noise/bias draws and sensor specifications are preserved. Navigation velocity, height, route and ideal IMU are reconstructed. Outside the window attitude and velocity match; integrated position/height offsets persist. This is changed terrain, not an added flat-road observation. No config, production filter, or sensor input is promoted.

|Seed|Variant|Segment|H RMSE|V RMSE|H maximum|
|---|---|---|---:|---:|---:|
|900|native|outage_60_90|1.612060|0.542102|2.594549|
|900|native|outage_120_180|11.057185|0.597053|27.843559|
|900|native|available|0.866504|0.803878|1.714647|
|900|native|overall|7.049255|0.678215|27.843559|
|900|native|available_30_60|0.950001|1.076772|1.714647|
|900|native|available_90_120|0.772286|0.367099|1.183912|
|900|native|terminal_available|1.252892|0.344534|1.252892|
|900|pregap_pitch|outage_60_90|1.612060|0.542102|2.594549|
|900|pregap_pitch|outage_120_180|11.213958|0.600325|28.208785|
|900|pregap_pitch|available|0.866500|0.803004|1.714647|
|900|pregap_pitch|overall|7.147563|0.678955|28.208785|
|900|pregap_pitch|available_30_60|0.950001|1.076772|1.714647|
|900|pregap_pitch|available_90_120|0.772299|0.363251|1.183628|
|900|pregap_pitch|terminal_available|1.248824|0.342867|1.248824|
|998601|native|outage_60_90|4.525812|0.614453|7.554189|
|998601|native|outage_120_180|3.614932|0.142902|7.662396|
|998601|native|available|1.039516|0.547252|2.605112|
|998601|native|overall|3.122522|0.451151|7.662396|
|998601|native|available_30_60|1.137042|0.691125|2.605112|
|998601|native|available_90_120|0.923937|0.349553|1.549221|
|998601|native|terminal_available|2.340918|0.196012|2.340918|
|998601|pregap_pitch|outage_60_90|4.525812|0.614453|7.554189|
|998601|pregap_pitch|outage_120_180|3.703214|0.137862|7.830066|
|998601|pregap_pitch|available|1.037609|0.546678|2.605112|
|998601|pregap_pitch|overall|3.163354|0.450244|7.830066|
|998601|pregap_pitch|available_30_60|1.137042|0.691125|2.605112|
|998601|pregap_pitch|available_90_120|0.919597|0.347749|1.549068|
|998601|pregap_pitch|terminal_available|2.345072|0.195029|2.345072|
|998602|native|outage_60_90|1.719228|1.045605|2.256864|
|998602|native|outage_120_180|6.864059|1.325760|11.455739|
|998602|native|available|0.960966|0.544649|1.961131|
|998602|native|overall|4.449053|1.019743|11.455739|
|998602|native|available_30_60|0.891149|0.428163|1.387942|
|998602|native|available_90_120|1.021285|0.631825|1.705493|
|998602|native|terminal_available|1.961131|1.877341|1.961131|
|998602|pregap_pitch|outage_60_90|1.719228|1.045605|2.256864|
|998602|pregap_pitch|outage_120_180|6.592076|1.318104|11.234348|
|998602|pregap_pitch|available|0.964474|0.541232|1.961750|
|998602|pregap_pitch|overall|4.281801|1.015036|11.234348|
|998602|pregap_pitch|available_30_60|0.891149|0.428163|1.387942|
|998602|pregap_pitch|available_90_120|1.027884|0.626062|1.704041|
|998602|pregap_pitch|terminal_available|1.961750|1.862477|1.961750|

Information uses a15-state discrete ESKF tangent (a physical coordinate sensitivity, independent of production invariant coordinates), scales1degree attitude,1m/s velocity,1m position and simulator1sigma bias SI units. GNSS temporal covariance includes stationary multipath; NHC is whitened by nominal channel sigmas. All other coordinates are profiled out for the pitch/forward-bias pair; for six-bias singular values all nine navigation coordinates are profiled. These are local constant-bias no-prior/no-process-noise sensitivities, not online posterior uncertainty or proof of operational observability. Nominal independent NHC and stationary receiver noise approximations must be retained in interpretation.

|Seed|Variant|Weakest six-bias singular value|Pitch/ba_x singular values|Height range m|
|---|---|---:|---|---:|
|900|native|0.158119|[11.917350778036777, 3.1109872774275615]|19.752|
|900|pregap_pitch|0.164653|[12.396885510022594, 3.210716119950373]|19.752|
|998601|native|0.264675|[7.917594575771919, 2.4272759498625787]|16.939|
|998601|pregap_pitch|0.267546|[8.0928630070055, 2.3559282615062727]|18.381|
|998602|native|0.347833|[7.671416552148211, 2.1022341259796]|20.636|
|998602|pregap_pitch|0.350522|[7.631220855979005, 2.087570331042977]|21.790|

Interpretation: the weakest six-bias singular value increases only4.13%,1.08%,0.77% on900/998601/998602. The weaker profiled pitch/ba_x singular value changes+3.21%,-2.94%,-0.70%; there is no consistent improvement in the targeted ambiguity. Actual long-gap H worsens on900 and998601, improves on998602 (6.864059→6.592076m). Local ideal information and realized nonlinear filtering error are distinct. These results refute a simple claim that this pitch intervention resolves long-gap forward drift; no calibration or maneuver requirement is justified from this trial. Trial NOT_PROMOTED.

Full entry tilt/bias errors and correlations, corrected specific-force error, along/across-track RMSE, per-segment consistency, exposure and10s bins are retained in tilt.json. Native reruns are compared with separately executed baseline below. No smoothing is applied.

## End-to-end correctness reassessment

- Simulator/IMU: ccgins/sim.py:109–197 and ccgins/filters.py:38–50 use ENU navigation, FLU body, body-to-navigation SO(3) matrices. No quaternion ordering occurs in this path. Position uses old-attitude acceleration and second-order integration; truth inverses that same discrete method. Closure tests verify consistency, not independent physical fidelity. Default gravity[0,0,-9.81], Earth rotation omitted. Optional Earth attitude/Coriolis handling is internally paired; tangent-frame curvature/transport is outside the model.
- GNSS: ccgins/sim.py:218–247 constructs antenna p+R*lever, with lever in body frame; ccgins/filters.py:243–271 uses the same sign/frame and additive colored GNSS states. Samples round to IMU-grid cadence; multipath uses actual elapsed spacing. Timing validation in ccgins/pipeline.py:195–264 rejects misaligned inputs. No new lever or epoch defect established.
- InEKF: ccgins/filters.py:358–380 includes gravity, body-bias and optional Earth couplings. :382–405 injects SE_2(3) and resets covariance. :407–421 maps GNSS/body velocity and physical position covariance. :185–211 uses first-order Phi/Qd for navigation and exact decoupled Gauss-Markov transitions. First-order approximation is a known limitation; prior discretization trials are closed. No new sign/unit/discretization bug demonstrated.
- Constraints: ccgins/pipeline.py:384,506–512 uses lateral/vertical NHC only. Forward speed is not directly observed. The simulator retains slip/heave at ccgins/sim.py:170–174; treating these residuals as independent zero-mean measurements can miscalibrate covariance. Optional zero-velocity/wheel aids are absent from this YAML. Another tiny NHC-sigma adjustment is not justified by this evidence.
- Alignment/covariance: ccgins/pipeline.py:159–185 is a truth-perturbed synthetic warm start, not deployable alignment; bias means start zero, covariance is SI. :307–318 separates warm and sensor-only startup. Sensor-only service/refusal and joint entry covariance still require deployment evidence. Current consistency numbers in before/budget.json and tilt.json remain descriptive correlated-epoch coverage, not a95% guarantee.
- Outage/scoring: ccgins/pipeline.py:617 gates invalid GNSS while propagation/NHC continue. :729–744 logs same-epoch posterior at the IMU origin. scripts/audit_scheme.py:16–95 applies t_start/half-open outage masks; GNSS scores antenna truth separately at :125–136. A valid180s recovery fix does not reduce the reported outage maximum. No RTS exists here; future manifold-consistent RTS must be a separately labelled offline metric.

No new production bug was confirmed; no unsupported code fix is claimed. Prior closed bug fixes remain preserved. The new code is an audit instrument and changed-scenario experiment, not a production gain.

## Fairness, realistic objectives, residual plan

vmax20m/s is a cap, not a constant cruise. A60s gap at20m/s covers1.2km; this is a useful stress test for0.3deg/sqrt(h),30deg/h,5mg IMU, not a reasonable universal sub-metre online requirement. Exact native gap speeds are tabulated above. Synthetic paired trajectories cannot replace matched-speed field outage tails.

Provisional engineering objectives: available H about1–2m, V a few metres with recovery scored separately;30s gap H a few metres (5m screening objective);60s gap H order10m (15m screening objective), V a few metres. These are development objectives, not validated tail percentiles or lower acceptance gates. This small cohort cannot establish reliability.

Remaining in order: (1) use finite-horizon results to design a realistic tilt/bias calibration/entry protocol with motion and process-noise realism, keeping unpromoted changed routes closed; (2) sensor-only startup availability/refusal and joint initial bias/tilt/velocity covariance; (3) held-out joint NEES/NIS/coverage calibration; (4) calibrated wheel slip/dropout and matched-speed independent field tails; (5) HPL and DETECTION. Optional RTS remains separate. Whole scheme remains incomplete.

## Review and regression

Independent review PASS (reviews/independent.md). Six focused tests and independent nonlinear tangent/observation finite differences pass; maximum absolute errors2.25e-8/7.41e-8. Stored-row verification passes. Full regression:745 passed in284.36s (4m44s). Antenna-scoring citation corrected as requested; no blocking review findings. Commit and push are recorded in delivery.json.
