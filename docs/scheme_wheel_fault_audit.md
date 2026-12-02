# Wheel forward-speed aid under dropout and slip

Candidate `wheel_fault_1796207568171894812`; parent `f9ac451`. Whole scheme MID_AUDIT. No production promotion, no V0.8 claim; DETECTION FAIL and confirmed_v08=false.

## State and error budget first

Direction, handoff and manifest read before coding. HEAD matched origin/main; only excluded .dsh-prompts was dirty. Exposure/antenna closed at bffc942. Prior yaw/longitudinal/tilt and negative trials are closed, not incomplete work. Fresh independent baseline runs precede the new sensor intervention. Seeds 900/998701/998702 frozen in protocol.json before execution.

Unmodified configs/example_sim.yaml: duration180s, dt0.01s, scoring t>=30s. Errors are same-epoch online posterior at IMU origin. GNSS-only compares antenna observations with p+R*lever. Outages [60,90), [120,180); the180s recovery fix is separately available. No interpolation across absent GNSS. Historical7.173m/28m figures are historical supplied reports, not reconstructed metrics.

|Seed|Segment|H RMSE m|V RMSE m|H max m|H SSE fraction|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.612060|0.542102|2.594549|0.010452|
|900|outage_120_180|11.057185|0.597053|27.843559|0.983498|
|900|available|0.866504|0.803878|1.714647|0.006050|
|900|overall|7.049255|0.678215|27.843559|1.000000|
|900|available_30_60|0.950001|1.076772|1.714647|0.003630|
|900|available_90_120|0.772286|0.367099|1.183912|0.002399|
|900|terminal_available|1.252892|0.344534|1.252892|0.000021|
|998701|outage_60_90|0.986463|0.183747|1.792409|0.095010|
|998701|outage_120_180|2.032937|0.240516|4.460683|0.807019|
|998701|available|0.707733|0.385884|1.951208|0.097971|
|998701|overall|1.430761|0.299155|4.460683|1.000000|
|998701|available_30_60|0.832871|0.454308|1.516475|0.067727|
|998701|available_90_120|0.545047|0.301709|1.044749|0.029005|
|998701|terminal_available|1.951208|0.515198|1.951208|0.001239|
|998702|outage_60_90|1.836641|0.625881|3.225518|0.061982|
|998702|outage_120_180|4.972139|0.114303|13.394080|0.908516|
|998702|available|0.895250|0.197636|1.855760|0.029502|
|998702|overall|3.298088|0.314890|13.394080|1.000000|
|998702|available_30_60|0.912758|0.176400|1.811503|0.015308|
|998702|available_90_120|0.878718|0.214652|1.855760|0.014188|
|998702|terminal_available|0.322106|0.563345|0.322106|0.000006|

The seed900 final gap accounts for98.3498% of horizontal SSE; the dominant-outage hypothesis is confirmed for this run. All three available H RMSEs are below1m, a small-cohort result rather than a guarantee. The new held-outs also have their largest SSE contribution in the final gap.

## GNSS-only and pure INS expectations

|Seed|GNSS H/V RMS m|INS30 H RMS/end m|INS60 H RMS/end m|Gap mean speeds30/60 m/s|
|---|---|---|---|---|
|900|1.4274/2.1245|9.458/21.390|42.694/101.889|10.131/8.954|
|998701|1.4351/1.9532|3.200/7.510|10.386/21.922|14.868/11.748|
|998702|1.5506/1.7699|4.220/8.893|18.222/41.240|8.177/11.227|

Code resolves30deg/h to0.000145444rad/s (ccgins/sim.py:208) and5mg to0.04905m/s² (:209). ARW converts by DEG/60 and VRW by /60 (:51–60); bias walk scales sqrt(dt), white sample noise scales1/sqrt(dt), plus speed-dependent vibration (:210–214). Unestimated per-axis accelerometer bias displacement scale0.5*b*T²=22.0725/88.29m at30/60s; gyro-tilt displacement g*b*T³/6=6.42063/51.36504m. These are initial-bias scale diagnostics, not aided-filter forecasts. Flat20m/s combined unaided endpoint priors are retained in before/budget.json, including vibration/walk. Pure INS starts from exact truth state at each gap but retains actual unknown sensor biases; it is deliberately optimistic about entry state.

sigma_h=1m per axis, sigma_v=2m, mp_sigma=.5m, mp_tau=30s. Stationary GNSS-only H RMS sqrt(2*(1+.25))=1.581m, V sqrt(4+.25)=2.062m; finite-run values differ because multipath starts zero and is correlated. No GNSS-only outage accuracy is defined.

## Error against time, seed900 baseline

|Window start s|H RMSE m|V RMSE m|H SSE fraction|
|---|---:|---:|---:|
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

## New structural sensor experiment: paired results

Forward speed is unobserved by lateral/vertical NHC. This tests the existing optional wheel observation, without changing truth, IMU, GNSS, production code or base configuration. Wheel10Hz, sigma.05m/s, rear lever[-1.2,0,-.4]m, acceleration-dependent nominal slip. External perfect scale calibration is an optimistic extra-sensor assumption: scale_sigma=scale_rw=0, no learned scale state. This study does not rehabilitate the previously refused unknown-scale model. The same wheel draws feed every variant. Healthy means no additional fault; nominal acceleration-dependent slip remains.

Dropout invalidates wheel epochs [120,180). Slip multiplies measured speed by1.05 during[135,165), leaving sigma unchanged as a deliberate unmodelled fault. Flagged-slip supplies the same faulty speeds with externally known invalid flags during that interval. This is a sensitivity bound, not an implemented slip detector and not an oracle-aided deployable claim. The180s wheel sample remains valid. The filter sees no true scale, bias or velocity diagnostic.

|Seed|Variant|Segment|H RMSE m|V RMSE m|H max m|
|---|---|---|---:|---:|---:|
|900|base|outage_60_90|1.612060|0.542102|2.594549|
|900|base|outage_120_180|11.057185|0.597053|27.843559|
|900|base|available|0.866504|0.803878|1.714647|
|900|base|overall|7.049255|0.678215|27.843559|
|900|base|available_30_60|0.950001|1.076772|1.714647|
|900|base|available_90_120|0.772286|0.367099|1.183912|
|900|base|terminal_available|1.252892|0.344534|1.252892|
|900|healthy|outage_60_90|0.638338|0.453531|0.762835|
|900|healthy|outage_120_180|2.688780|0.318966|4.223535|
|900|healthy|available|0.575844|0.638125|1.266566|
|900|healthy|overall|1.761845|0.494796|4.223535|
|900|healthy|available_30_60|0.472890|0.826090|0.845798|
|900|healthy|available_90_120|0.659791|0.364958|0.968912|
|900|healthy|terminal_available|1.266566|0.209341|1.266566|
|900|dropout_120_180|outage_60_90|0.638338|0.453531|0.762835|
|900|dropout_120_180|outage_120_180|14.239723|0.623553|33.706766|
|900|dropout_120_180|available|0.575514|0.638097|1.173221|
|900|dropout_120_180|overall|9.014871|0.599637|33.706766|
|900|dropout_120_180|available_30_60|0.472890|0.826090|0.845798|
|900|dropout_120_180|available_90_120|0.659791|0.364958|0.968912|
|900|dropout_120_180|terminal_available|1.173221|0.149141|1.173221|
|900|slip_135_165|outage_60_90|0.638338|0.453531|0.762835|
|900|slip_135_165|outage_120_180|6.871774|0.416723|11.839784|
|900|slip_135_165|available|0.737890|0.638072|11.381925|
|900|slip_135_165|overall|4.378970|0.523015|11.839784|
|900|slip_135_165|available_30_60|0.472890|0.826090|0.845798|
|900|slip_135_165|available_90_120|0.659791|0.364958|0.968912|
|900|slip_135_165|terminal_available|11.381925|0.054956|11.381925|
|900|flagged_slip_135_165|outage_60_90|0.638338|0.453531|0.762835|
|900|flagged_slip_135_165|outage_120_180|3.037770|0.310615|4.940737|
|900|flagged_slip_135_165|available|0.577019|0.638123|1.555254|
|900|flagged_slip_135_165|overall|1.975731|0.492667|4.940737|
|900|flagged_slip_135_165|available_30_60|0.472890|0.826090|0.845798|
|900|flagged_slip_135_165|available_90_120|0.659791|0.364958|0.968912|
|900|flagged_slip_135_165|terminal_available|1.555254|0.206261|1.555254|
|998701|base|outage_60_90|0.986463|0.183747|1.792409|
|998701|base|outage_120_180|2.032937|0.240516|4.460683|
|998701|base|available|0.707733|0.385884|1.951208|
|998701|base|overall|1.430761|0.299155|4.460683|
|998701|base|available_30_60|0.832871|0.454308|1.516475|
|998701|base|available_90_120|0.545047|0.301709|1.044749|
|998701|base|terminal_available|1.951208|0.515198|1.951208|
|998701|healthy|outage_60_90|0.869307|0.133612|1.031131|
|998701|healthy|outage_120_180|1.370458|0.241300|2.689685|
|998701|healthy|available|0.765529|0.393141|1.725285|
|998701|healthy|overall|1.066043|0.297873|2.689685|
|998701|healthy|available_30_60|0.803416|0.475217|1.189300|
|998701|healthy|available_90_120|0.720155|0.288109|0.935380|
|998701|healthy|terminal_available|1.725285|0.488821|1.725285|
|998701|dropout_120_180|outage_60_90|0.869307|0.133612|1.031131|
|998701|dropout_120_180|outage_120_180|1.472424|0.234347|3.301750|
|998701|dropout_120_180|available|0.765544|0.393002|1.729298|
|998701|dropout_120_180|overall|1.119076|0.295572|3.301750|
|998701|dropout_120_180|available_30_60|0.803416|0.475217|1.189300|
|998701|dropout_120_180|available_90_120|0.720155|0.288109|0.935380|
|998701|dropout_120_180|terminal_available|1.729298|0.416217|1.729298|
|998701|slip_135_165|outage_60_90|0.869307|0.133612|1.031131|
|998701|slip_135_165|outage_120_180|12.040307|0.348321|24.238354|
|998701|slip_135_165|available|1.249446|0.392701|24.269321|
|998701|slip_135_165|overall|7.663229|0.337363|24.269321|
|998701|slip_135_165|available_30_60|0.803416|0.475217|1.189300|
|998701|slip_135_165|available_90_120|0.720155|0.288109|0.935380|
|998701|slip_135_165|terminal_available|24.269321|0.177102|24.269321|
|998701|flagged_slip_135_165|outage_60_90|0.869307|0.133612|1.031131|
|998701|flagged_slip_135_165|outage_120_180|1.601741|0.246531|2.978617|
|998701|flagged_slip_135_165|available|0.765509|0.393149|1.720086|
|998701|flagged_slip_135_165|overall|1.187948|0.299585|2.978617|
|998701|flagged_slip_135_165|available_30_60|0.803416|0.475217|1.189300|
|998701|flagged_slip_135_165|available_90_120|0.720155|0.288109|0.935380|
|998701|flagged_slip_135_165|terminal_available|1.720086|0.493008|1.720086|
|998702|base|outage_60_90|1.836641|0.625881|3.225518|
|998702|base|outage_120_180|4.972139|0.114303|13.394080|
|998702|base|available|0.895250|0.197636|1.855760|
|998702|base|overall|3.298088|0.314890|13.394080|
|998702|base|available_30_60|0.912758|0.176400|1.811503|
|998702|base|available_90_120|0.878718|0.214652|1.855760|
|998702|base|terminal_available|0.322106|0.563345|0.322106|
|998702|healthy|outage_60_90|1.341221|0.665726|1.978772|
|998702|healthy|outage_120_180|2.719988|0.189954|5.340178|
|998702|healthy|available|0.769743|0.245269|1.106604|
|998702|healthy|overall|1.885242|0.356496|5.340178|
|998702|healthy|available_30_60|0.678820|0.267426|1.106604|
|998702|healthy|available_90_120|0.852048|0.221313|1.042949|
|998702|healthy|terminal_available|0.244603|0.074456|0.244603|
|998702|dropout_120_180|outage_60_90|1.341221|0.665726|1.978772|
|998702|dropout_120_180|outage_120_180|3.762831|0.063156|9.490839|
|998702|dropout_120_180|available|0.769759|0.245250|1.106604|
|998702|dropout_120_180|overall|2.501314|0.338019|9.490839|
|998702|dropout_120_180|available_30_60|0.678820|0.267426|1.106604|
|998702|dropout_120_180|available_90_120|0.852048|0.221313|1.042949|
|998702|dropout_120_180|terminal_available|0.273526|0.005018|0.273526|
|998702|slip_135_165|outage_60_90|1.341221|0.665726|1.978772|
|998702|slip_135_165|outage_120_180|12.747381|0.707196|33.209870|
|998702|slip_135_165|available|1.562903|0.253128|33.346768|
|998702|slip_135_165|overall|8.142024|0.560492|33.346768|
|998702|slip_135_165|available_30_60|0.678820|0.267426|1.106604|
|998702|slip_135_165|available_90_120|0.852048|0.221313|1.042949|
|998702|slip_135_165|terminal_available|33.346768|1.536089|33.346768|
|998702|flagged_slip_135_165|outage_60_90|1.341221|0.665726|1.978772|
|998702|flagged_slip_135_165|outage_120_180|2.800780|0.139340|5.325171|
|998702|flagged_slip_135_165|available|0.769734|0.245277|1.106604|
|998702|flagged_slip_135_165|overall|1.931949|0.347028|5.325171|
|998702|flagged_slip_135_165|available_30_60|0.678820|0.267426|1.106604|
|998702|flagged_slip_135_165|available_90_120|0.852048|0.221313|1.042949|
|998702|flagged_slip_135_165|terminal_available|0.227132|0.089455|0.227132|

|Seed|Variant|60s H coverage95|60s normalized H NEES|Wheel attempts/accepted (whole drive)|
|---|---|---:|---:|---|
|900|base|1.000000|1.369708|0/0|
|900|healthy|1.000000|1.808456|1800/1799|
|900|dropout_120_180|1.000000|2.030498|1200/1200|
|900|slip_135_165|0.513333|43.582575|1800/1592|
|900|flagged_slip_135_165|0.931667|1.974935|1500/1500|
|998701|base|1.000000|0.338929|0/0|
|998701|healthy|1.000000|1.382533|1800/1797|
|998701|dropout_120_180|1.000000|0.512834|1200/1198|
|998701|slip_135_165|0.328333|272.850677|1800/1605|
|998701|flagged_slip_135_165|1.000000|0.834814|1500/1498|
|998702|base|1.000000|0.426258|0/0|
|998702|healthy|1.000000|0.711332|1800/1799|
|998702|dropout_120_180|1.000000|0.662719|1200/1200|
|998702|slip_135_165|0.695000|42.721194|1800/1382|
|998702|flagged_slip_135_165|1.000000|0.722197|1500/1499|

Healthy calibrated-wheel long-gap H improves on all three runs. Dropout seed900 regresses11.057→14.240m despite healthy pre-gap aiding; a better observed entry does not guarantee a smaller realized subsequent error. Unflagged slip produces6.872/12.040/12.747m versus healthy2.689/1.370/2.720m; held-out long-gap accuracy can become worse than the base filter. H coverage collapses to0.513/0.328/0.695. A scalar innovation gate is not a reliability guarantee under sustained slip. Externally flagged slip limits this damage but assumes an independent fault flag we have not implemented. Whole-drive accepted counts do not identify which individual fault epochs were accepted. Normalized horizontal NEES is mean(e_hᵀP_h⁻¹e_h)/2, with nominal reference1 (scripts/audit_scheme.py:186); correlated epoch coverage is descriptive, not a reliability confidence interval.

These are new structural added-sensor accuracy and calibration results, not scoring-only changes. No production gain is promoted. This three-run stress intervention establishes a failure case under its assumptions; it does not estimate real wheel-fault probabilities. All per-segment heading errors, consistency and10s bins are in wheel_fault.json. before/errors_*.csv and traces_*.npz support independent recalculation.

## End-to-end correctness audit and limits

- Simulator/IMU: ccgins/sim.py:109–197 and ccgins/filters.py:38–50 use ENU navigation, FLU body, body-to-navigation SO(3) matrices. No quaternion ordering occurs in this path. Position uses old-attitude acceleration and second-order integration; truth inverses that same discrete method. Closure tests verify consistency, not independent physical fidelity. Default gravity[0,0,-9.81], Earth rotation omitted. Optional Earth attitude/Coriolis handling is internally paired; tangent-frame curvature/transport is outside the model.
- GNSS: ccgins/sim.py:218–247 constructs antenna p+R*lever, with lever in body frame; ccgins/filters.py:243–271 uses the same sign/frame and additive colored GNSS states. Samples round to IMU-grid cadence; multipath uses actual elapsed spacing. Timing validation in ccgins/pipeline.py:195–264 rejects misaligned inputs. No new lever or epoch defect established.
- InEKF: ccgins/filters.py:358–380 includes gravity, body-bias and optional Earth couplings. :382–405 injects SE_2(3) and resets covariance. :407–421 maps GNSS/body velocity and physical position covariance. :185–211 uses first-order Phi/Qd for navigation and exact decoupled Gauss-Markov transitions. First-order approximation is a known limitation; prior discretization trials are closed. No new sign/unit/discretization bug demonstrated.
- Constraints: ccgins/pipeline.py:384,506–512 uses lateral/vertical NHC only. Forward speed is not directly observed. The simulator retains slip/heave at ccgins/sim.py:170–174; treating these residuals as independent zero-mean measurements can miscalibrate covariance. Optional zero-velocity/wheel aids are absent from this YAML. Another tiny NHC-sigma adjustment is not justified by this evidence.
- Alignment/covariance: ccgins/pipeline.py:159–185 is a truth-perturbed synthetic warm start, not deployable alignment; bias means start zero, covariance is SI. :307–318 separates warm and sensor-only startup. Sensor-only service/refusal and joint entry covariance still require deployment evidence. Current consistency numbers in before/budget.json and wheel_fault.json remain descriptive correlated-epoch coverage, not a95% guarantee.
- Outage/scoring: ccgins/pipeline.py:617 gates invalid GNSS while propagation/NHC continue. :729–744 logs same-epoch posterior at the IMU origin. scripts/audit_scheme.py:16–95 applies t_start/half-open outage masks; GNSS scores antenna truth separately at :125–136. A valid180s recovery fix does not reduce the reported outage maximum. No RTS exists here; future manifold-consistent RTS must be a separately labelled offline metric.

No new production bug was confirmed; no unsupported code fix is claimed. Prior closed bug fixes remain preserved. The new code is a wheel-fault audit instrument, not a production gain.


Wheel-specific: ccgins/wheel.py:55–72 synthesizes relative-body lever velocity and explicitly noisy signed speed; ccgins/zupt.py:186–211 defines supplied validity rather than slip inference; :214–234 models mounting/lever and uses a scalar innovation gate. ccgins/pipeline.py:467–476 skips invalid wheel epochs. The observed fault vulnerability is a sensor-model limitation, not a demonstrated algebra/sign bug. No new implementation bug was confirmed; inventing a fix or promoting a truth-based fault flag would be unjustified.

## Fairness, achievable objectives and remaining work

vmax20m/s is a cap; actual gap mean speeds are above. A60s gap at20m/s covers1.2km. This IMU grade reasonably supports a long-gap stress test, not a universal sub-metre online promise. Provisional development objectives: available H1–2m/V a few metres;30s gap H a few metres (5m screening objective);60s gap H order10m (15m screening objective), V a few metres. These are engineering objectives, not validated tails or relaxed gates. The optimistic calibrated-wheel healthy results support investigating a few-metre long-gap target only when an independent wheel is present and healthy.

Next work: (1) causal wheel-slip/refusal strategy with explicit health input or redundant sensor, held-out slow slip and dropout; do not silently fall back to an assumed constant forward speed; (2) realistic bias/tilt entry calibration and sensor-only startup service/refusal; (3) joint uncertainty, full NEES/NIS calibration and failure tails; (4) matched-speed independent field evidence; (5) HPL and DETECTION. A proper manifold RTS remains optional separately labelled offline work; no smoother used here. Whole-scheme completeness is not claimed.

## Reproduction and validation

Use /workspace/venvs/ccgins/bin/python with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1. Run scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 998701 998702 --out <stage-dir>/before, then scripts.audit_wheel_fault --out <stage-dir>. Frozen protocol.json records assumptions. Full regression and independent review results are recorded in delivery.json and reviews/independent.md after completion.

Final regression:747 passed in121.98s (2m01s). Independent code, report and stored-evidence review PASS (reviews/independent.md); all15 stored variants independently recomputed and all3 base traces exactly match separate baseline CSVs. Two focused fault-boundary/source-isolation tests pass. No new production defect or production accuracy promotion. Commit/push recorded in delivery.json.
