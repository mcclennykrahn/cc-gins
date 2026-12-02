# Whole-scheme audit: longitudinal excitation

Candidate longitudinal_1796206622138613045; parent55ca537. MID_AUDIT, NOT_PROMOTED. DETECTION FAIL; confirmed_v08=false.

## Reconciliation and budget first

Direction, handoff and project review.json read before coding. Exposure/antenna work closed by bffc942 and subsequent deliveries; prior negative trials CLOSED. HEAD equals origin/main, only excluded .dsh-prompts dirty at start. No unfinished production edits, other-repository changes or docs/target deletions. New baseline measured before intervention implementation with project venv (bare python unavailable). Seed900 plus frozen new held-outs998501/998502; example_sim.yaml;180s;100Hz;t_start30s. Current colored-GNSS config differs from historical supplied7.173m/28m; no historical metrics inferred.

Fresh seed900 H/V RMS available0.866504/0.803878m,30s1.612060/0.542102m,60s11.057185/0.597053m,overall7.049255/0.678215m. Final gap peak27.843559m;98.3498% H SSE. GNSS-only antenna1.427352/2.124529m. before/budget.json stores per-segment,10s bins, standalone GNSS, pure INS, priors and exposure for every seed. Native instrumented segment/heading/bin/consistency dictionaries exactly match independently run baseline (verification.json).

Bias units resolved in sim.py:207–208:30deg/h=1.45444e-4rad/s;5mg=0.04905m/s². One-axis unestimated accel bias endpoint22.0725/88.29m at30/60s; gyro-bias gravity coupling6.42063/51.36504m; base-white VRW0.158/0.447m and ARW gravity0.944/5.338m. Extra vibration and bias walks mean these are not the full prior. Measured truth-initialized pure INS900 H RMS/end9.458108/21.390072m(30s),42.694049/101.888813m(60s). These are diagnostics, not operational initialization or additive causal terms of aided error.

Standalone stationary GNSS H/V RMS1.581/2.062m includes sigma_h1m per axis,sigma_v2m,mp_sigma0.5m; finite realization starts multipath at zero. GNSS cannot score an outage without adding a motion model. Planning ranges, not guarantees: available H0.7–1.5m,30s1–5m,60s5–15m with larger tails; V0.2–2m conditional on constraints.60s at20m/s is1.2km: useful stress test, no universal sub-metre requirement. Seed900 actual final-gap mean8.952m/s,path537.138m; vmax20 is a cap.998502 short-gap SSE dominance refutes universal long-gap dominance. Shared truth/filter mechanization and warm truth-perturbed initialization limit realism.

## End-to-end source audit


References below are repo-relative current source. Existing approximations are separated from demonstrated bugs.

- ccgins/sim.py:1–17,33–60,199–215 resolves ENU navigation, FLU body,30deg/h=1.45444e-4rad/s and5mg=0.04905m/s². ARW0.3deg/sqrt(h)=8.72665e-5rad/sqrt(s);VRW0.1/60=0.00166667m/s/sqrt(s). White samples scale1/sqrt(dt), bias walk sqrt(dt). Extra gyro bias walk3deg/h/sqrt(h), accel walk0.05mg/sqrt(s), speed-dependent vibration are also present. ccgins/filters.py:61–71 matches the simulator's sum of sample standard deviations at nominal12m/s; fixed nominal vibration is an approximation.
- ccgins/sim.py:174–196 and ccgins/filters.py:38–49 invert the same discrete mechanization: old attitude specific force, second-order position, first-order velocity, right body rotation and optional left Earth rotation/Coriolis. Rotation matrices are body-to-nav; no quaternion convention here. Default gravity[0,0,-9.81], Earth disabled. Optional local Earth model neglects transport; shared simulator/filter inversion is optimistic. Closure tested independently of noisy runs.
- ccgins/sim.py:218–262 and ccgins/filters.py:243–249,411–415: antenna p+Rlever,body lever[0.5,0,1.2]m. GNSS actual rounded epoch period drives multipath. Multipath evolves through outages, zero initial simulator state versus stationary filter prior. No newly demonstrated sign/timing bug. GNSS-only scores antenna against antenna; online estimates score IMU origin at identical posterior epochs.100ms logs; terminal180s valid GNSS sample reported separately, never inserted in half-open outage metrics.
- ccgins/filters.py:185–210,355–424: first-order Phi=I+Fdt,Qd=GQcG.Tdt; exact auxiliary GM decay. Right-invariant gravity/bias Jacobians, additive body bias, SE23 injection, finite reset and Joseph covariance update are present. No new production Jacobian bug established. Existing derivatives/discretization tests are evidence with finite scope. NHC only measures lateral/vertical speed (ccgins/filters.py:273–281,417–420; ccgins/pipeline.py:503–508); forward speed has no direct observation. Maneuvers may improve indirect information but Q cannot create a measurement.
- ccgins/sim.py:169–173 intentionally adds slip/heave. Default pseudo=nhc has neither forward speed, odometer nor ZUPT; optional verified stop/wheel paths are ccgins/pipeline.py:443–476. Constant-speed assumptions would change the model; not silently introduced here.
- ccgins/pipeline.py:159–185,294–318 and ccgins/filters.py:428–444: warm truth-perturbed initialization with init_seed0, mapped covariance, conservative bias prior. This is benchmark startup, not deployment availability. Sensor-only startup/refusal improvements were delivered earlier; not newly measured here.
- ccgins/pipeline.py:615–617 skips invalid GNSS, continues IMU/NHC;730–745 logs posterior. No smoother. Optional RTS would require stored transition/cross-covariance and separate post-processing metrics; it cannot silently use an invented post-gap observation. No RTS result claimed.


## Frozen new accuracy investigation

Test the previous round's open longitudinal-excitation hypothesis. Add2*sin(pi*x)^4*sin(4*pi*x)m/s in body x, x=(t-90)/30, only90<t<120. Keep rotations and body lateral/vertical velocities. Reintegrate position and invert specific force; gyro unchanged. Original and intervention use identical config, seeds, filter and initial state. Bias realizations and standardized white draws paired; vibration amplitude changes with forward speed. This is explicitly a changed route/speed scenario, not equal physical IMU samples or accuracy promotion on the original route. Filter code unchanged; no NHC/Q tuning, odometer, truth-fed update or smoother. Full exposure and peak acceleration retained. Independent full-rate probes measure changed peak speeds16.9305/18.9304/16.4899m/s and peak total accelerations3.51584/3.84085/3.86266m/s² on900/998501/998502. These interventions can exceed native acceleration assumptions and are not a universally feasible tire-model scenario. Covariance correlations are local marginals, not an information-rank proof.

All three long-gap results improve slightly, but changed route and only two held-outs cannot justify production changes. No new demonstrated production bug found, so no speculative fix. This closes a bounded hypothesis with evidence, leaving finite-horizon normalized information and tilt/bias identifiability unresolved. New test checks deterministic integration closure and standardized-noise pairing, including speed-dependent vibration. Existing yaw experiment default preserved.

## Paired segment H/V RMS (metres)

|Seed|Segment|Native|Longitudinal|
|---:|---|---|---|
|900|outage_60_90|1.612060/0.542102|1.612060/0.542102|
|900|outage_120_180|11.057185/0.597053|11.032492/0.596284|
|900|available|0.866504/0.803878|0.866385/0.804107|
|900|overall|7.049255/0.678215|7.033766/0.678054|
|900|available_30_60|0.950001/1.076772|0.950001/1.076772|
|900|available_90_120|0.772286/0.367099|0.772005/0.368102|
|900|terminal_available|1.252892/0.344534|1.255589/0.344207|
|998501|outage_60_90|1.385566/0.744579|1.385566/0.744579|
|998501|outage_120_180|1.787428/0.360001|1.737416/0.356231|
|998501|available|0.876647/0.624993|0.872078/0.624901|
|998501|overall|1.403040/0.564813|1.376538/0.563816|
|998501|available_30_60|0.774753/0.729424|0.774753/0.729424|
|998501|available_90_120|0.956568/0.500457|0.948391/0.500226|
|998501|terminal_available|2.700843/0.075766|2.677029/0.073617|
|998502|outage_60_90|2.652229/1.089510|2.652229/1.089510|
|998502|outage_120_180|1.545974/0.787861|1.488121/0.783996|
|998502|available|0.938713/0.993450|0.933986/0.993403|
|998502|overall|1.647461/0.938373|1.624936/0.937058|
|998502|available_30_60|0.691367/1.255421|0.691367/1.255421|
|998502|available_90_120|1.133963/0.630681|1.126145/0.630561|
|998502|terminal_available|0.657737/1.000021|0.642551/0.994851|

## 120s entry diagnostics

|Seed|Variant|Body-x bias error/sigma(m/s²)|Forward speed error(m/s)|Pitch/bias correlation|Peak pre-gap acceleration(m/s²)|
|---:|---|---|---:|---:|---:|
|900|native|-0.005130/0.004290|-0.006415|-0.150255|2.793855|
|900|pregap_longitudinal|-0.005136/0.004290|-0.006917|-0.150414|2.670650|
|998501|native|-0.004122/0.004725|-0.018402|0.075446|2.519837|
|998501|pregap_longitudinal|-0.004175/0.004725|-0.019480|0.075214|2.551891|
|998502|native|-0.003948/0.004661|0.063708|0.082993|3.725669|
|998502|pregap_longitudinal|-0.004061/0.004662|0.064495|0.082773|3.862655|

## Residual plan and reproduction

Whole scheme incomplete: normalized finite-horizon tilt/bias information with physically frozen longitudinal/turn regimes; startup service/refusal; joint covariance calibration; independent matched-speed field tails; wheel slip/dropout validation; HPL; DETECTION. No external blocker. Optional RTS remains unimplemented and would be offline only. No95% calibration or V0.8 claim. Next round should quantify sensitivity/information rather than another small motion-amplitude or sigma trial.

Reproduce with /workspace/venvs/ccgins/bin/python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 998501 998502 --out <before>, then -m scripts.audit_longitudinal --out <trial>; -m pytest -q. Review/regression and commit are recorded in delivery.json. Raw CSV stays outside Git.
