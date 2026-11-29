# Correlated GNSS state: whole-scheme mid-audit

Candidate `scheme_multipath_state`; parent `7013e69`. Finish inherited uncommitted work, then evaluate the structural colored-GNSS model against the full segment budget. Experimental only; production selection/config unchanged. DETECTION remains FAIL; confirmed_v08=false. Whole audit is incomplete.

## Budget first and metric fairness

Exact configs/example_sim.yaml, duration180s, t_start30s; seed900 and held-out137001/137002. The historical baseline 7.173m overall and approximately28m long-gap maximum remains historical evidence, not a fresh measurement. Current baseline is measured below. 10Hz logged same-epoch IMU-origin errors; half-open outages60–90 and120–180; the180s fix contributes to aggregate available and is also listed separately as the terminal available sample. GNSS-only residuals subtract the true antenna p+Rlever, including multipath. No future measurements enter estimates; no smoother implemented. Native before/after means only the generic covariance dimension extension, not colored-state promotion.

All evidence is under `/workspace/ccgins-v08/results/cc_scheme_audit/`: `multipath_before/` replays the HEAD update method, `multipath_budget/` the edited native filter, and `multipath_state/` the three-mode diagnostic with signed NPZ histories. Budget JSON includes vertical, maxima, terminal epochs, ten-second bins, and full-window SSE contributions. The candidate knows mp_sigma=.5m, tau30s and zero multipath at the first GNSS epoch; no truth samples or bias estimates feed updates. Initialization seed remains the same configured default across runs. Three drives are diagnostic evidence, not confidence bounds.

## Fresh native budget (metres)

|Seed|Segment|H RMSE|V RMSE|H SSE fraction|
|---:|---|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|0.008988|
|900|outage_120_180|11.016203|0.640390|0.984624|
|900|available|0.886598|0.902407|0.006388|
|900|overall|7.019110|0.762560|1.000000|
|900|available_30_60|0.989350|1.185786|0.003971|
|900|available_90_120|0.767795|0.474157|0.002391|
|900|terminal_available|1.386857|0.378029|0.000026|
|137001|outage_60_90|2.280923|0.190520|0.402954|
|137001|outage_120_180|1.754763|0.425275|0.476981|
|137001|available|0.879659|0.306843|0.120065|
|137001|overall|1.606398|0.342416|1.000000|
|137001|available_30_60|0.775674|0.395862|0.046601|
|137001|available_90_120|0.973650|0.177438|0.073424|
|137001|terminal_available|0.392412|0.358461|0.000040|
|137002|outage_60_90|3.069870|0.239905|0.223151|
|137002|outage_120_180|3.805677|0.260902|0.685886|
|137002|available|1.384774|0.205390|0.090964|
|137002|overall|2.905302|0.235805|1.000000|
|137002|available_30_60|1.491765|0.266192|0.052694|
|137002|available_90_120|1.270610|0.116822|0.038228|
|137002|terminal_available|0.730022|0.040800|0.000042|

Seed900 long gap supplies98.462% of horizontal SSE: the hypothesis is confirmed for this seed. Available horizontal .887m is consistent with order1m, but held-out137002 is1.385m: <=1m is not a universal bound. Ten-second bins quantify late drift and are included for all diagnostic modes.

|Seed|GNSS-only H|GNSS-only V|INS30 H RMS / endpoint|INS60 H RMS / endpoint|
|---:|---:|---:|---:|---:|
|900|1.427352|2.124529|9.458108 / 21.390072|42.694049 / 101.888813|
|137001|1.508370|2.189330|7.012170 / 13.878741|19.311934 / 31.166709|
|137002|1.670796|1.929246|5.280099 / 13.591831|26.611636 / 64.815202|

Pure INS rows reset to exact truth at each gap entry, integrate uncorrected raw IMU, and are explicitly not online-filter results. For30/60s, one horizontal-axis endpoint scales from constant accel bias .04905m/s² are22.073/88.290m; gyro-bias gravity coupling g*b*T³/6 gives6.421/51.365m; base ARW gravity coupling .944/5.338m; base VRW .158/.447m. These are separate linearized straight-motion scales, excluding vibration, initial errors, bias RW and maneuver cancellation; do not add them as measured error components. GNSS stationary radial H expectation sqrt(2*(1²+.5²))=1.581m and vertical sqrt(2²+.5²)=2.062m include multipath; finite nonstationary draws vary.

Provisional planning scales: available H around .7–1.5m, NHC-aided30s gaps roughly1–5m,60s gaps roughly2–15m; vertical roughly .2–2m here. These are engineering scales, not acceptance limits or guarantees; broader prior ensembles include worse tails. A60s gap at20m/s covers1.2km and is a useful industrial-MEMS stress case, but universal sub-metre online accuracy is unsupported. Seed900 long-gap mean speed is8.954m/s, not20m/s.

## Structural experiment, not a sigma sweep

Append3 additive ENU multipath states with OU decay and exact OU covariance. Propagate cross-covariance using the native first-order15-state Phi, decay the colored state through outages, and include identity multipath columns in the antenna measurement. Retain native invariant15-state reset and additive MP reset. Zero initial MP variance and delayed process onset match simulator's zero MP at1s. Inflated-white control uses hypot(nominal sigma,.5), which lacks temporal correlation and uses stationary marginal variance even at startup.

|Seed|Mode|Available H / V|30s H / V|60s H / V|Overall H / V|
|---:|---|---:|---:|---:|---:|
|900|native|0.886598 / 0.902407|1.488475 / 0.676636|11.016203 / 0.640390|7.019110 / 0.762560|
|900|inflated_white|0.887360 / 0.901177|1.570569 / 0.674265|10.946532 / 0.640870|6.979039 / 0.761719|
|900|colored|0.883715 / 0.708948|1.615557 / 0.333694|10.870850 / 0.479222|6.933470 / 0.561516|
|137001|native|0.879659 / 0.306843|2.280923 / 0.190520|1.754763 / 0.425275|1.606398 / 0.342416|
|137001|inflated_white|0.876502 / 0.302675|2.234260 / 0.188942|1.779972 / 0.415378|1.603685 / 0.335837|
|137001|colored|0.787306 / 0.287413|2.301532 / 0.199885|1.538136 / 0.343976|1.500869 / 0.297250|
|137002|native|1.384774 / 0.205390|3.069870 / 0.239905|3.805677 / 0.260902|2.905302 / 0.235805|
|137002|inflated_white|1.404053 / 0.202496|3.074312 / 0.236983|3.805942 / 0.260893|2.910081 / 0.234203|
|137002|colored|1.449389 / 0.167877|3.300507 / 0.182479|3.769161 / 0.312297|2.949100 / 0.238591|

Overall H changes with the colored model: seed900 improves about.086m,137001 improves .106m,137002 worsens .044m. Mixed held-out behavior rejects default promotion. Exact-known MP statistics and privileged warm start further limit generalization. This does not establish joint calibration or solve bias/heading observability.

## Current code audit and changes

- Units and synthesis: `ccgins/sim.py:34-60,200-215` confirms30deg/h=1.45444e-4rad/s,5mg=.04905m/s², ARW divides by60 after radians conversion, VRW divides by60, bias RW uses sqrt(dt), white densities divide by sqrt(dt). Speed vibration adds to sample std before drawing; nominal process noise approximates speed (`filters.py:55-66`), an already documented model limitation.
- Truth/frame/integration: `sim.py:3-5,168-197` and `filters.py:33-45` use body-to-nav rotation matrices (ENU/FLU), old attitude force, second-order position, then right attitude increment. No quaternion in this path. Default gravity is [0,0,-9.81], Earth rotation omitted consistently. Optional fixed-tangent Earth rotation/Coriolis matches synthesis; full geodetic transport is absent, a scenario limitation.
- GNSS: `sim.py:218-254` validates lever, adds positive body-to-nav Rlever, rounds epochs, evolves MP through gaps, starts MP at zero at first fix. Native R excludes correlation. Timing/update `pipeline.py:315-327,481-487` propagates to kk before using valid same-index fixes. No new sign or timing bug found.
- InEKF: `filters.py:93-118,233-295` uses first-order Phi and GQcG^T dt, additive biases, invariant injection/reset, Joseph covariance. Prior exact-discretization sensitivity is closed evidence; no new equation defect demonstrated. Maneuvers and pre-gap heading/bias estimation remain material; NHC observes lateral/vertical body velocity, not forward speed.
- Constraints/alignment/outages: `pipeline.py:132-158,250-256,377-382,481-487` truth-perturbed synthetic initialization, zero bias means, NHC approximate under simulated slip, optional ZUPT disabled by this config, invalid fixes skipped. Odometer is optional and not used. No RTS forward/backward pass; a terminal gap cannot use future fixes within this run except the separate180s endpoint.
- Inherited extension defect resolved at `filters.py:113`: hardcoded15 identity rejected18-state Joseph updates by broadcasting; use covariance dimension. This is a generic extension limitation, not a cause of native15-state baseline drift. The new experimental subclass lives only in `scripts/audit_multipath_state.py`, never registered by default.
- Regression caught fixture contamination at `tests/test_multipath_state_audit.py:25-29`: relying on mutable global EARTH invalidated a scalar OU oracle after earlier tests. Both fixtures now supply explicit flat Earth. First suite1 failed/452 passed; final rerun and independent re-review recorded separately. Tests verify zero-MP equivalence through GNSS/NHC and exact scalar OU posterior plus60s decay/variance recovery.

Historical production bugs and original source anchors remain in `results/cc_scheme_audit/report.md` under the v08 folder; no evidence deleted or prior negative trial reopened.

## Residual work and reproducibility

Run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_multipath_state --out <dir> --seeds 900 137001 137002`; native/pure-INS budget uses `-m scripts.audit_scheme` with the same seed flags. The before replay substitutes only NavFilter.update from git HEAD; validation.json compares entire signed histories and budgets exactly.

Next: operational causal initializer, independent trajectory/sensor/alignment factorial, joint15/18-state NEES/innovation consistency and MP/IMU-bias observability, then frozen held-out evaluation before any production augmentation. Optional manifold RTS must remain a separately labeled offline metric. No external blocker; the remaining evidence exceeds this round. This is a structured mid-audit delivery, not whole-scheme completion or V0.8 acceptance. Review and regression results live in the delivery manifest and reviews/.
