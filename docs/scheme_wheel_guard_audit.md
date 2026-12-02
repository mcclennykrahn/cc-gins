# Whole-scheme error budget and causal wheel refusal

Candidate wheel_guard_1796207973567412558; parent 3ab3f9b. MID_AUDIT, NOT_PROMOTED. DETECTION remains FAIL; confirmed_v08=false. No production navigation change or V0.8 claim.

Direction and handoff read first. HEAD matched origin/main, only excluded .dsh-prompts dirty. Prior exposure/antenna closure bffc942 and completed trials remain closed. Fresh error-budget measurement preceded this new forward-speed sensor-health experiment; protocol.json froze seed900 and held-outs998801/998802 before execution. Nothing in the other project or shared driver state was modified.

## Measured budget first

Unmodified configs/example_sim.yaml,180s,100Hz, t_start30s, online same-epoch posterior IMU-origin position. Half-open outages[60,90),[120,180); valid180s recovery fix is separately available. No extra historical baseline metrics inferred: supplied7.173m/28m are historical. Current colored-GNSS baseline follows.

|Seed|Segment|H RMSE m|V RMSE m|H max m|H SSE fraction|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.612060|0.542102|2.594549|0.010452|
|900|outage_120_180|11.057185|0.597053|27.843559|0.983498|
|900|available|0.866504|0.803878|1.714647|0.006050|
|900|overall|7.049255|0.678215|27.843559|1.000000|
|900|available_30_60|0.950001|1.076772|1.714647|0.003630|
|900|available_90_120|0.772286|0.367099|1.183912|0.002399|
|900|terminal_available|1.252892|0.344534|1.252892|0.000021|
|998801|outage_60_90|2.103439|0.088605|4.453636|0.071988|
|998801|outage_120_180|5.287295|0.195905|8.789727|0.909700|
|998801|available|0.749529|0.160673|1.740552|0.018312|
|998801|overall|3.504852|0.165067|8.789727|1.000000|
|998801|available_30_60|0.840348|0.088771|1.626537|0.011490|
|998801|available_90_120|0.639669|0.209070|1.134626|0.006657|
|998801|terminal_available|1.740552|0.195433|1.740552|0.000164|
|998802|outage_60_90|1.276277|0.667102|2.780978|0.065523|
|998802|outage_120_180|3.303486|0.354747|8.640134|0.877973|
|998802|available|0.837351|0.637254|2.394287|0.056503|
|998802|overall|2.229036|0.549408|8.640134|1.000000|
|998802|available_30_60|0.607489|0.867353|1.646967|0.014845|
|998802|available_90_120|1.008216|0.244690|1.552532|0.040890|
|998802|terminal_available|2.394287|0.639859|2.394287|0.000769|

Seed900 final gap contributes98.3498% of H SSE, confirming its dominance for this run. All three aggregate available H RMSEs are below1m; this small cohort does not establish a universal limit.

|Seed|GNSS-only H/V RMS m|Pure INS30 H RMS/end m|Pure INS60 H RMS/end m|Mean gap speeds30/60 m/s|
|---|---|---|---|---|
|900|1.4274/2.1245|9.458/21.390|42.694/101.889|10.131/8.954|
|998801|1.5989/2.0289|6.229/13.075|30.210/69.544|6.689/17.584|
|998802|1.3109/2.1093|10.606/23.983|43.889/103.979|9.155/14.889|

Pure INS starts at true state at each gap, retaining actual unknown IMU biases; it is optimistic about entry state. Flat20m/s combined endpoint priors, vibration and bias walks are retained in before/budget.json. Bias units resolved from code: ccgins/sim.py:208 converts30deg/h to0.000145444rad/s; :209 converts5mg to0.04905m/s². ARW.3deg/sqrt(h) becomes8.72665e-5rad/sqrt(s); VRW.1m/s/sqrt(h) becomes.00166667m/s/sqrt(s) (:55–58). Per-axis constant accel-bias displacement .5*b*T² is22.0725/88.29m at30/60s, gyro tilt g*b*T³/6 is6.4206/51.365m. These are unaided component scales, not aided forecasts. Bias noise scales sqrt(dt); white sample noise1/sqrt(dt), with additional speed-dependent vibration (:210–214).

GNSS sigma_h1m per horizontal axis, sigma_v2m, mp_sigma.5m, mp_tau30s. Stationary GNSS-only H RMS sqrt(2*1.25)=1.581m,V sqrt(4.25)=2.062m. Finite-run values differ due correlated multipath initially zero. GNSS-only outage error is undefined. Same antenna point p+R*lever is used in this reference.

## Error versus time, seed900 baseline

|Window start s|H RMSE m|V RMSE m|
|---|---:|---:|
|30.0|1.316197|1.373728|
|40.0|0.767821|1.132058|
|50.0|0.620955|0.556442|
|60.0|0.405447|0.532897|
|70.0|1.769030|0.552451|
|80.0|2.121875|0.540781|
|90.0|0.880121|0.362268|
|100.0|0.789884|0.416372|
|110.0|0.625097|0.315722|
|120.0|0.865706|0.389021|
|130.0|2.112952|0.435310|
|140.0|3.910160|0.559181|
|150.0|7.072573|0.711518|
|160.0|13.032748|0.744508|
|170.0|22.207902|0.651742|
|180.0|1.252892|0.344534|

## Causal added-wheel experiment

Prior wheel study demonstrated healthy calibrated-wheel gains and severe sustained-slip error despite scalar innovation gating. This motivates testing sensor refusal, not retuning NHC. Existing optional wheel sensor10Hz, sigma.05m/s, lever[-1.2,0,-.4]m, scale_sigma=scale_rw=0 (optimistic independent calibration); nominal acceleration-dependent slip remains. Every pair shares identical truth/IMU/GNSS/wheel draws. This is an extra sensor configuration, not a GNSS/IMU improvement.

A speed change exceeding3m/s²*elapsed_time+4*hypot(previous_sigma,current_sigma) permanently refuses the wheel stream. Only valid measured wheel samples enter the causal check. No truth, injected fault times, future data or contaminated filter estimate enter it. No rearming is claimed. This is an assumed bounded-acceleration vehicle screen, not an integrity probability or general slip detector. Legitimate high acceleration can trigger refusal; long intersample gaps weaken detection. Four sigma is a descriptive threshold, not a validated false-alarm gate.

Faults: step is5% added speed during[135,165); ramp is triangular0→5%→0 during[135,150,165]. Healthy retains nominal sensor errors. Fault times are used only by injection, never by the screen. All bins, V errors, consistency and motion counters are in guard.json; traces_*.npz store same-epoch errors.

|Seed|Fault|Arm|Trip s|Refused epochs|Available H|30s H|60s H|Overall H|60s V|
|---|---|---|---|---:|---:|---:|---:|---:|---:|
|900|healthy|raw|None|0|0.575844|0.638338|2.688780|1.761845|0.318966|
|900|healthy|guard|None|0|0.575844|0.638338|2.688780|1.761845|0.318966|
|900|step|raw|None|0|0.737890|0.638338|6.871774|4.378970|0.416723|
|900|step|guard|None|0|0.737890|0.638338|6.871774|4.378970|0.416723|
|900|ramp|raw|None|0|0.668871|0.638338|5.616814|3.587702|0.439870|
|900|ramp|guard|None|0|0.668871|0.638338|5.616814|3.587702|0.439870|
|998801|healthy|raw|None|0|0.715282|0.292602|2.058113|1.383897|0.274139|
|998801|healthy|guard|None|0|0.715282|0.292602|2.058113|1.383897|0.274139|
|998801|step|raw|None|0|0.717459|0.292602|2.327543|1.545560|0.337955|
|998801|step|guard|135.0|451|0.715545|0.292602|2.217900|1.479337|0.353817|
|998801|ramp|raw|None|0|0.933800|0.292602|9.839163|6.250128|0.730544|
|998801|ramp|guard|None|0|0.933800|0.292602|9.839163|6.250128|0.730544|
|998802|healthy|raw|None|0|0.530129|0.898423|0.829963|0.741083|0.236887|
|998802|healthy|guard|None|0|0.530129|0.898423|0.829963|0.741083|0.236887|
|998802|step|raw|None|0|1.084321|0.898423|7.792499|4.990504|0.384659|
|998802|step|guard|135.0|451|0.536428|0.898423|1.935081|1.331676|0.294856|
|998802|ramp|raw|None|0|0.656501|0.898423|6.273861|4.008483|0.288266|
|998802|ramp|guard|None|0|0.656501|0.898423|6.273861|4.008483|0.288266|

The screen misses seed900 step and every ramp. It catches step at135s on both held-outs, reducing long-gap H2.327543→2.217900m and7.792499→1.935081m, at cost of451 refused wheel epochs each. Healthy traces remain exactly unchanged, with no trips in this small cohort. Slow slip remains harmful:5.616814/9.839163/6.273861m. No threshold retuning after these results; NOT_PROMOTED. This is new causal sensor-health evidence with a bounded accuracy benefit and explicit failure cases, not scoring-only work. No new production algebra/unit bug was confirmed; no unsupported bug fix is claimed.

## End-to-end code audit and physical limits

- Simulator/IMU: ccgins/sim.py:170–197 and ccgins/filters.py:38–50 use ENU/FLU and body-to-nav SO(3) matrices. No quaternion convention occurs in this path. Old-attitude acceleration, second-order position and exponential attitude agree with inverse synthesized truth. Closure is internal consistency, not independent physical validation. Default gravity[0,0,-9.81] and no Earth rotation; optional Earth rotation/Coriolis are paired. Curvature/transport remains outside this local tangent model.
- GNSS: ccgins/sim.py:218–247 uses positive body lever p+R*lever and actual rounded-grid spacing for multipath. ccgins/filters.py:243–271 models antenna plus colored states. ccgins/pipeline.py:195–264 validates sensor epochs. No new sign/frame/timing defect demonstrated.
- InEKF: ccgins/filters.py:358–380 carries gravity/body-bias coupling and optional Earth terms; :382–405 uses SE_2(3) injection/reset; :407–421 maps observations and physical position covariance. :185–211 uses first-order navigation Phi/Qd, exact decoupled colored-GNSS transitions. Approximation remains a limitation; previous discretization trials closed. No new Jacobian/discretization defect proven. Forward velocity/accel-bias and tilt ambiguity need excitation or independent speed; NHC does not observe forward speed directly.
- Constraints: ccgins/pipeline.py:506–512 applies lateral/vertical NHC; sim.py:170–174 retains slip/heave, making white independent residual assumptions imperfect. Optional zero velocity/wheel constraints are absent from base YAML. Mounted-wheel model and innovation gate ccgins/zupt.py:210–234 do not supply a physical slip-health guarantee; pipeline.py:467–476 respects explicit validity. Sustained slip is an unmodelled sensor fault, not a demonstrated sign bug.
- Alignment: ccgins/pipeline.py:159–185 uses truth-perturbed warm start, zero bias means and SI bias covariance. :303–318 separates sensor-only startup and refusal. This base result cannot demonstrate deployable sensor-only availability. Prior4/8 service outcome remains an open issue, not a fresh cohort claim.
- Outages/scoring: pipeline.py:617 skips invalid GNSS while NHC/propagation continue; :729–744 logs same-epoch IMU-origin posterior. scripts/audit_scheme.py:16–95 partitions scoring; :125–136 scores GNSS at antenna. Valid180s recovery is not included in60s outage. No RTS implemented or used; any future manifold RTS must be separately reported offline.

No new implementation bug was established in this round. Identified issues are scenario/model limitations, startup deployability and sensor-health gaps; inventing bug fixes or treating perfect fault flags as deployable is unjustified.

## Fairness, realistic targets and residual plan

20m/s is a cap, not constant trajectory speed; measured gap speeds are above. A60s outage at20m/s covers1.2km. It is a useful stress test at this IMU grade, not a universal sub-metre online requirement. Descriptive engineering objectives: available H1–2m/V a few metres;30s outage H a few metres (5m screen);60s H order10m (15m screen),V a few metres. These are provisional targets, not relaxed acceptance gates. A few-metre60s target with calibrated healthy wheel remains conditional on extra sensor health and mounting/calibration. Joint coverage near nominal95% is unproven; stored marginal coverage is correlated-epoch descriptive evidence only.

Residual order: independent forward-speed/slip-health evidence including slow slip and scale error; bias/tilt entry observability; sensor-only startup availability/refusal; joint uncertainty and NEES/NIS calibration; matched-speed independent field tails; HPL and DETECTION. Optional manifold RTS is separate post-processing. Whole-scheme audit remains incomplete: this bounded experiment does not close deployment or reliability.

Reproduce with /workspace/venvs/ccgins/bin/python and OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1: python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 998801 998802 --out <dir>/before; python -m scripts.audit_wheel_guard --out <dir>. Tests and independent review are recorded in delivery.json and reviews/independent.md.

Validation: full regression750 passed in122.68s (0:02:02); independent bounded review PASS, all18 trace variants and3 native baseline metric sets independently reproduced. Three focused tests pass. No production promotion; whole scheme MID_AUDIT.
