# Scheme audit: batch/stream Earth validation

Candidate `scheme_stream_earth_validation`, parent `d955345`. New work=true. This is a structured MID_AUDIT delivery. Prior reviewed/pushed deliveries and negative trials are CLOSED. Tracked tree was clean; only excluded `.dsh-prompts/` was untracked. DETECTION remains FAIL; confirmed_v08=false.

## Fresh measured error budget FIRST

Unmodified configs/example_sim.yaml; seed900 and fresh held-out119001/119002; duration180s; t_start30s. H/V RMSE metres. Each row applies before and after the validation-only fix; exact trace comparison is recorded in verification.json. Available includes the separately reported180s recovery epoch, never counted inside the60s gap.

|Seed|Available30–60|Gap60–90|Available90–120|Gap120–180|Terminal180|All available|Overall|
|---|---|---|---|---|---|---|---|
|900|0.989/1.186|1.488/0.677|0.768/0.474|11.016/0.640|1.387/0.378|0.887/0.902|7.019/0.763|
|119001|1.030/0.217|16.127/3.010|1.253/1.220|18.389/2.529|2.285/0.003|1.149/0.875|13.700/2.162|
|119002|0.769/0.222|2.224/0.284|1.382/0.663|10.986/0.804|0.967/0.357|1.118/0.494|7.052/0.610|

|Seed|60s gap H SSE share|GNSS-only H/V RMS|Pure INS30s H RMS/end|Pure INS60s H RMS/end|Mean speed30/60s|
|---|---|---|---|---|---|
|900|98.46%|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|119001|72.02%|1.877/1.647|18.828/45.498|102.682/243.212|16.249/11.999|
|119002|97.01%|1.492/2.383|25.655/52.071|126.847/277.514|10.195/10.925|

Ten-second H RMSE bins, start times30,40,...170s (full vertical/time evidence and signed traces in before/ and after/):

- Seed900: 1.342, 0.793, 0.712, 0.268, 1.581, 2.019, 0.895, 0.775, 0.606, 0.861, 2.153, 3.957, 7.093, 12.995, 22.089 m.
- Seed119001: 0.674, 1.093, 1.238, 1.266, 9.127, 26.370, 0.924, 0.957, 1.715, 4.460, 10.949, 23.661, 35.881, 4.667, 4.490 m.
- Seed119002: 0.449, 0.540, 1.132, 0.450, 1.758, 3.398, 0.663, 1.008, 2.068, 4.753, 7.285, 9.119, 11.250, 14.728, 14.897 m.

Seed900 confirms long-gap dominance,98.46% H SSE. Fresh held-out119001 has16.127m short-gap RMS and46.222m long-gap peak; an assured few-metre outage target is unsupported. Available H is0.887–1.149m across these runs; <=1m is a useful scale, not a universal bound. Historical7.173m overall and28m long-gap maximum were supplied prior evidence, not newly measured baseline values. Current seed900 overall7.019m and long-gap maximum27.684m reflect prior closed fixes.

Configuration GNSS sigma_h1m per axis, sigma_v2m, mp_sigma0.5m, mp_tau30s gives stationary GNSS H RMS sqrt(2*(1+.25))=1.581m and V RMS sqrt(4+.25)=2.062m. Multipath starts at zero and is colored, so finite-run RMS differs. Pure INS table is truth-initialized with zero bias compensation, no aiding; never presented as online filter output.

## Units and expected drift

sim.py:48–51 converts ARW0.3deg/sqrt(h) to8.72665e-5rad/sqrt(s), VRW0.1m/s/sqrt(h) to0.00166667m/s/sqrt(s). sim.py:196–199 proves turn-on gyro bias is30deg/h=1.45444e-4rad/s and accelerometer bias5mg=0.04905m/s², not ambiguous inferred units. Noise densities divide by sqrt(dt); bias increments multiply sqrt(dt) (sim.py:198–202). Speed-dependent white vibration is additionally present, with base and vibration sample standard deviations added, not variances; the headline four specs alone do not describe this simulator.

One-axis small-angle, constant-bias endpoint scales at30/60s: accelerometer0.5*b*T²=22.07/88.29m; gyro gravity coupling g*b*T³/6=6.42/51.37m. White ARW gravity coupling g*q*T^2.5/sqrt(20)=0.94/5.34m; VRW q*T^1.5/sqrt(3)=0.16/0.45m. These exclude maneuvers, vibration and random walk and are explanatory scales, not aided-filter bounds.

## New demonstrated bug and fix

At parent d955345, ccgins/stream.py:128–130 hand-built the Earth dictionary, bypassing Config.earth_model validation at ccgins/pipeline.py:93–103. Zero/negative/nonfinite gravity and nonfinite or malformed Earth-rate vectors constructed a navigator successfully, while batch/simulation rejected them. Consequences include nonphysical gravity, NaN propagation or a delayed shape failure. Seven new tests reproduce DID NOT RAISE on the parent (parent_tests.txt). This is a public factory configuration consistency bug, not the cause of default outage drift.

Fix ccgins/stream.py:128 calls cfg.earth_model(), sharing finite-positive-gravity and finite3-vector validation. Valid default and explicit-Earth behavior is preserved. tests/test_stream_parity.py:87 onward exercises rejection before propagation; existing all-covariance batch/stream parity tests cover both ESKF/InEKF, explicit Earth, NHC, ZUPT and wheel modes. No Q tuning, smoother or claimed accuracy gain.

## End-to-end scheme re-examination

Truth and IMU: sim.py:157–183 uses body-to-navigation rotation matrices, ENU navigation and FLU body. No quaternion-order conversion occurs on this synthetic path. Old-attitude acceleration, second-order position and subsequent rotation match filters.py:33–46. Earth rotation and Coriolis are explicitly inverted by synthesis; the previous reviewed Earth mismatch fix is preserved. Default gravity is9.81 and Earth rate omitted consistently. Explicit Earth remains a fixed-local model without geographic transport or gravity gradients: a real-replay limitation, not a newly demonstrated default simulation bug.

GNSS: sim.py:211–227 rounds to the IMU grid, evolves multipath over actual elapsed epochs including gaps and uses antenna p+R*lever. filters.py:122–124 uses the same positive body-frame lever. Pipeline propagates before epoch updates (pipeline.py:265–270; epoch lookup at238), and skips invalid GNSS (pipeline.py:428). audit_scheme.py scores simultaneous IMU origins and subtracts the true antenna lever for GNSS-only residuals. Half-open gaps[60,90),[120,180), t_start30, and terminal180s recovery are explicit. A terminal recovery sample cannot establish terminal-gap accuracy.

InEKF: filters.py:233–254 implements right-invariant navigation errors with additive body bias states, gravity and configured Earth terms; injection at257–265 and GNSS/body-velocity Jacobians282–291 use that convention. Bias coupling is present; observability still depends on maneuvers. Straight-line gravity sensing cannot independently identify tilt/accelerometer bias or absolute heading. P0 conversion at303–319 accounts for invariant coordinates. Covariance uses Phi=I+Fdt and Qd=GQcGᵀdt (93–102), a100Hz first-order approximation; Joseph covariance/reset at105–118 is retained. Existing finite-difference, covariance and discretization evidence remains relevant; this round demonstrates no new equation bug or reason to promote a prior rejected Q trial.

Alignment: pipeline.py:131–144 uses truth-relative perturbed attitude/velocity/position and broad covariance, zero initial bias means. This is optimistic warm-start evaluation, not deployable sensor-only acquisition. Earlier causal gravity/course probes remain closed diagnostic evidence; a heading-refusing causal initializer still requires design and validation.

Motion constraints: pipeline.py:324 onward applies lateral/vertical NHC despite small nonzero synthetic slip (sim.py:160–162); forward speed remains unmeasured. NHC is a model approximation with maneuver-dependent errors. Optional ZUPT uses trusted stop confirmation and is disabled here; optional odometry is already supported but absent from this config. A lower NHC sigma is not justified by this budget. Outages continue IMU propagation and configured NHC without truth reset.

Smoothing: these are online forward-filter metrics. There is no RTS implementation or result in this delivery. Any future RTS must retain manifold-consistent transitions/cross-covariance and report future-data post-processing separately; the final60s gap has only the180s endpoint fix.

## Fair targets and residual plan

At20m/s a60s outage spans1.2km; this is a reasonable stress case for these industrial MEMS specs, not a defensible sub-metre online requirement. Actual mean speeds are measured above. Provisional planning scales: available H roughly0.7–1.5m and V roughly0.2–1.5m;30s and60s NHC-aided gaps metres to tens of metres, including adverse >15m RMS short gaps in fresh evidence. These are descriptive engineering expectations, not validated percentile gates. Need frozen scenario splits and explicit per-gap percentile requirements before setting acceptance limits.

Whole audit remains incomplete: (1) causal initialization with heading refusal and measured acquisition latency; (2) joint calibration of colored GNSS, speed-dependent IMU uncertainty, NHC slip and entry/bias covariance on frozen training/validation splits; (3) independent outage-tail validation and physical replay. The new held-out adverse short gap warrants attribution before any structural promotion. No external blocker; bounded evidence stop. DETECTION remains FAIL, confirmed_v08=false, no V0.8 claim or lowered gate.

Reproduce: OPENBLAS_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --out <directory> --seeds 900 119001 119002. Full regression and independent review paths are recorded in delivery.json.

## Validation outcome

Full regression:357 passed in82.27s. Independent targeted regression:43 passed in7.74s. Exact default before/after budget equality and byte-identical signed traces on all three seeds are recorded in verification.json. Seven new invalid-Earth cases fail on the parent. Independent final review is recorded under reviews/stream_earth_validation_review.*.
