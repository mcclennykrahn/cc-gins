# Whole-scheme audit and joint-covariance evidence validation

Candidate `scheme_consistency_validation_1796026181695575232`, parent `da708b8bdb9f3945a138d4aa5015342e7ce8d9eb`. MID_AUDIT. No online estimator change, accuracy promotion, or V0.8 claim. DETECTION remains FAIL; confirmed_v08=false.

## State and error budget FIRST

Read pending_handoff.md and project review.json/completed.md before edits. Main equals origin/main; only untracked .dsh-prompts/ is excluded. Prior delivered reviews/trials, including negative trials, remain closed. No inherited incomplete code was found. Fresh baseline measured before edits, using configs/example_sim.yaml, seed900 and frozen held-outs167001/167002, duration180s, dt.01s, t_start30s. No parameters tuned on these seeds.

The rows below are online posterior IMU-origin errors at the same logged epoch, every0.1s. Gaps are half-open [60,90), [120,180); the180s valid recovery fix is a separate terminal row in JSON. All H/V values are metres. After reruns are checked separately; the diagnostic fix cannot improve these online results.

|Seed|Segment|H RMSE|V RMSE|H max|H SSE share|
|---|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899%|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462%|
|900|available|0.886598|0.902407|1.749826|0.639%|
|900|overall|7.019110|0.762560|27.684186|100.000%|
|900|available_30_60|0.989350|1.185786|1.749826|0.397%|
|900|available_90_120|0.767795|0.474157|1.185119|0.239%|
|900|terminal_available|1.386857|0.378029|1.386857|0.003%|
|167001|outage_60_90|5.895666|0.522918|10.660665|6.538%|
|167001|outage_120_180|15.723750|0.958855|26.715635|93.011%|
|167001|available|1.094318|0.429049|1.994882|0.451%|
|167001|overall|10.308020|0.704184|26.715635|100.000%|
|167001|available_30_60|1.241515|0.496213|1.994882|0.290%|
|167001|available_90_120|0.920752|0.349992|1.710522|0.159%|
|167001|terminal_available|1.724657|0.131551|1.724657|0.002%|
|167002|outage_60_90|0.450399|0.180757|0.913420|1.250%|
|167002|outage_120_180|2.746640|0.225746|4.185331|93.000%|
|167002|available|0.682342|0.260910|1.042836|5.749%|
|167002|overall|1.800713|0.232719|4.185331|100.000%|
|167002|available_30_60|0.624897|0.265467|1.042836|2.407%|
|167002|available_90_120|0.736340|0.256484|1.012909|3.342%|
|167002|terminal_available|0.111265|0.188710|0.111265|0.000%|

Seed900 long-gap dominance is confirmed (98.462% of H SSE). Both fresh held-outs are also long-gap dominated, but this small sample does not establish population tails. Available H is not universally <=1m;167001 exceeds1m. Supplied historical7.173m overall and~28m peak remain historical reported values; current measured overall7.019110m and long-gap max27.684186m are not substituted historical baseline metrics.

## Versus time

Seed900, half-open10s windows; terminal recovery separately. Full signed ENU histories and all seeds' bins are in before/ and after/.

|Start|H RMSE|V RMSE|
|---:|---:|---:|
|30|1.342055|1.468296|
|40|0.793051|1.258551|
|50|0.711617|0.691679|
|60|0.267851|0.674000|
|70|1.581007|0.686247|
|80|2.018749|0.669551|
|90|0.894882|0.503982|
|100|0.774890|0.519091|
|110|0.606019|0.388615|
|120|0.861396|0.440412|
|130|2.152606|0.483711|
|140|3.957423|0.604437|
|150|7.092903|0.753937|
|160|12.994987|0.786166|
|170|22.089013|0.693422|
|180|1.386857|0.378029|

## GNSS and raw INS references

GNSS sigma_h1m is per horizontal axis, sigma_v2m; mp_sigma.5m, mp_tau30s. Stationary nominal radial H=sqrt(2*(1+.25))=1.581m, V=sqrt(4+.25)=2.062m. MP begins at zero and is correlated; finite drive RMS need not equal stationary scales. GNSS-only rows score valid antenna observations against p+R*lever, with no gap interpolation.

|Seed|GNSS H/V|Raw INS30 H RMS/end|Raw INS60 H RMS/end|Raw INS30/60 V RMS|Mean speed30/60|
|---|---:|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|17.061/71.524|10.131/8.954|
|167001|1.649/2.081|22.739/50.336|91.143/202.682|1.563/2.508|12.366/15.739|
|167002|1.462/2.120|4.540/8.920|10.878/24.938|7.713/33.239|13.161/11.931|

Raw INS initializes R/v/p exactly at gap entry but applies noisy IMU without bias correction or aids. It is a diagnostic, not the online filter. Code resolves units: ccgins/sim.py:208 converts30deg/h to1.45444e-4rad/s; :209 converts5mg to.04905m/s². sim.py:51–60 converts ARW.3deg/sqrt(h) and VRW.1m/s/sqrt(h) by /60, giving8.72665e-5rad/sqrt(s) and.00166667m/s/sqrt(s). Noise synthesis :210–214 uses sqrt(dt) bias walks and density/sqrt(dt) white samples, adding speed-dependent vibration sample standard deviations.

Flat unestimated single-axis acceleration-bias endpoint scales at30/60s are22.0725/88.29m; gyro-bias gravity coupling6.42063/51.36504m. scripts/audit_drift_prior.py:8–44 includes vibration and entry-zero walks: horizontal endpoint prior RMS at20m/s is33.0824/146.0153m. These independent-prior scales are not additive contributions to aided RMSE; maneuvers, bias learning, pre-gap errors and NHC change the budget.

A60s gap at20m/s spans1.2km: reasonable stress testing, unsupported as a universal sub-metre online requirement with this IMU. Config vmax20 is a ceiling; measured gap speeds above are lower. Provisional development objectives: available H1–2m,30s outage a few metres (5m screening objective),60s outage order10m (15m screening objective), aided V a few metres. Seed167001 misses both outage screens. These are planning targets, not validated confidence limits, acceptance gates, or changes to DETECTION.

## End-to-end correctness ledger

Re-inspected current source; no new production equation defect demonstrated. Historical fixed bugs and failed alternatives remain preserved in prior docs/scheme_* reports; they are not counted as new fixes.

- Truth/IMU: sim.py:3–5,168–197 and filters.py:33–45 agree on ENU navigation, FLU body, body-to-nav SO(3) matrices; no quaternion ordering is involved. Old-R acceleration, second-order position, then attitude increment are consistent. Truth inverts the same integrator, so closure is not independent numerical realism evidence. Default gravity is[0,0,-9.81], Earth rotation omitted consistently. Optional Earth transport/Coriolis is paired but omits changing local tangent transport/curvature (filters.py:21–24); this is scenario scope, not a newly found unit/sign bug.
- GNSS: sim.py:218–247 rounds epochs to IMU grid, uses actual period for MP, evolves MP during gaps and uses +R*lever. filters.py:122–124 matches sign/frame; lever is body[.5,0,1.2]. pipeline.py:522–523 consumes same-index valid fixes after propagation. Colored MP is not fully represented by white nominal R. This is a known calibration limitation; no new sign/timing defect established.
- InEKF: filters.py:233–255 has right-invariant gravity/bias couplings and state-dependent noise mapping; additive body biases at:264–265. GNSS/body-velocity H at:282–291 matches the convention; body-velocity attitude cancellation is intentional. First-order Phi/Qd at:97–101 remains an approximation, already studied, not proven dominant by this round. Joseph covariance and finite injection reset at:114–118,267–280 are present. Physical position covariance uses J*P*J^T (:154–157,293–297), rather than invariant position coordinates directly.
- Alignment/observability: pipeline.py:132–158 is an optimistic truth-relative random warm start with zero initial bias means; make_filter transforms its covariance (filters.py:303–319). Maneuvers can identify bias combinations; a straight/stopped drive does not establish full observability. Prior causal-start experiments are unpromoted. New independent joint draws below still use synthetic warm starts; they cannot validate operational alignment.
- Constraints: pipeline.py:315,416–425 uses lateral/vertical NHC; sim.py:170–174 includes nonzero slip and vertical body motion, so the zero target is approximate. ZUPT is off in this config; optional ZUPT and odometry exist (:377–398), neither newly introduced. No tiny NHC noise adjustment is justified by this evidence.
- Outages/scoring: pipeline.py:523 skips invalid GNSS while propagation/NHC continue; :634–647 logs same-epoch posterior at the IMU origin. scripts/audit_scheme.py:16–63 applies t_start and half-open gaps, :68–80 scores GNSS at antenna origin. Recovery at180s must not enter the60s gap maximum. No RTS smoother exists; any manifold RTS needs transition/cross covariances and separate offline metrics, especially with little future information after the terminal gap.

## New bug and fix

Parent scripts/audit_joint_consistency.py:41–49 accepted arbitrary covariance arrays and used a general solve without finite/shape/symmetry/positive-definiteness validation. Reproducer: identity15 covariance with P[0,0]=-1, error[0]=1 produced joint NEES/dof=-.066667 and coverage95=1. This impossible negative squared distance could make corrupted evidence appear reassuring. before evidence is invalid_covariance_before.json. No claim that prior production runs supplied such invalid covariance.

Fix: validate aligned finite15D errors and15x15 symmetric SPD covariances, including the complete joint before marginal scores; use Cholesky whitening for nonnegative squared norms. Cross-state covariance is retained. Reject invalid evidence instead of silently dropping or repairing it. Regression covers negative/singular/cross-block-indefinite/asymmetric/nonfinite/misaligned evidence, including a bad sample after a valid one, plus analytic correlated valid covariance. No navigation, config, sensor model or gate changed.

## Uncertainty findings

Per-epoch fractions within a drive are descriptive correlated samples, not independent coverage trials. Seed900 available H NEES/dof2.54385, nominal95% coverage57.238%; long-gap H NEES/dof2.41981 with100% coverage. Seed167002 long-gap coverage53% despite2.747m H RMSE. Accuracy and uncertainty validity need separate reporting; a large RMS predicted radius also does not establish good directional covariance.

Independent-draw joint checkpoints and valid-old/new agreement will be recorded in joint/ and validation.json. The eight fresh scenario seeds167101–167108 use init_seed=seed+200000 and one sample per drive per checkpoint. Checkpoints across time remain dependent. Ideal Gaussian intervals are reference diagnostics, not empirical tail guarantees. They do not use repeated epochs as independent trials.

## Residual work and bounded stop

Whole-scheme operational validation remains incomplete. No structural filter modification is justified by this bounded covariance validation fix. Prior measured MP/slip/process/initialization limitations should inform a separately frozen validation design, not another one-sigma accuracy trial.

1. Specify a deployable sensor-only startup protocol, refusal conditions and jointly calibrated prior using independent drives; existing truth-relative warm starts and unpromoted experiments do not establish it.
2. Validate covariance and outage tails on matched entry maneuvers/speeds and independent real recordings, including calibration versus hold-out splits. Eight synthetic drives cannot set reliable percentile requirements.
3. Promote structural aids only with paired per-segment H/V/tail evidence and independent review. Any RTS result must stay separate from online metrics.
4. DETECTION remains independently FAIL; confirmed_v08=false. No gate lowered.

No external execution blocker. This is a bounded mid-audit delivery, not a claim that the entire positioning scheme is validated. Review, regression, exact paired online metrics and commit provenance are recorded in final validation artifacts.

Reproduction: PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python scripts/audit_scheme.py --seeds 900 167001 167002 --out <before-or-after>; same interpreter scripts/audit_joint_consistency.py --seeds167101 through167108 (separate integer arguments) --out <joint>; python -m pytest -q.

## Final verification and independent checkpoints

Full regression:543 passed in81.28s. Focused suite17 passed. Paired before/after budget JSON is exactly equal and all three signed histories are byte-identical (validation.json contains SHA256). The production filter and all reported online segments remain unchanged.

|Epoch|Joint NEES/dof|Joint nominal95% coverage|Ideal Gaussian mean reference interval|
|---:|---:|---:|---:|
|30.0|1.530197|0.750|0.763105–1.268428|
|59.9|1.467028|0.625|0.763105–1.268428|
|89.9|1.100918|0.750|0.763105–1.268428|
|119.9|1.377849|0.625|0.763105–1.268428|
|179.9|1.145174|0.750|0.763105–1.268428|

All40 complete joint covariances are valid SPD. Maximum absolute old-solve versus fixed-whitening difference across all checkpoint/block mean NEES and coverage values is2.22e-15. Corrupted covariance now raises ValueError. The observed coverage fractions are only5/8 or6/8; this is evidence to retain the calibration question, not to certify or fit a new prior from eight drives. Blocks are invariant coordinates, not physical position/velocity residuals.

Independent code review PASS: /workspace/ccgins-v08/reviews/consistency_1796026181695575232_code.md. Final evidence review recorded separately. Scope remains MID_AUDIT with operational startup, joint uncertainty calibration and field outage-tail evidence open; no external blocker.
