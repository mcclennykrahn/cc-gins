# Whole-scheme audit: scoring history integrity

Candidate scheme_scoring_input_1796026586893374333. MID_AUDIT; new_work=true. Parent d545e24. DETECTION remains FAIL; confirmed_v08=false. No estimator change or accuracy promotion.

Read pending_handoff and current project manifest before edits. HEAD equals origin/main; only .dsh-prompts is untracked. Prior reviewed deliveries and negative trials are CLOSED; no inherited unfinished tracked work found.

## Error budget FIRST

Fresh runs before edits: configs/example_sim.yaml, duration180s, seed900 plus frozen fresh held-outs168001/168002, t_start30s. Same-epoch posterior IMU-origin errors, logged every0.1s; half-open outages [60,90), [120,180). Terminal180s recovery is separate. All values below metres. Before/after JSON contains every available subsegment,10s time bins, vertical errors, GNSS reference and raw INS diagnostics.

|Seed|Segment|H RMSE|V RMSE|H max|H SSE %|
|---|---|---:|---:|---:|---:|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|overall|7.019110|0.762560|27.684186|100.000|
|168001|available|0.914991|0.320856|2.186213|0.484|
|168001|outage_60_90|1.291747|0.061753|2.686592|0.482|
|168001|outage_120_180|13.095389|0.865090|30.885277|99.034|
|168001|overall|8.319778|0.584068|30.885277|100.000|
|168002|available|0.966524|0.301504|2.691694|7.215|
|168002|outage_60_90|4.582128|0.135799|6.996025|80.941|
|168002|outage_120_180|1.239452|0.151201|4.176629|11.845|
|168002|overall|2.276952|0.221862|6.996025|100.000|

Seed900 confirms long-gap dominance (98.462% horizontal SSE); seed168002 is instead short-gap dominated (80.941%), refuting universal long-gap dominance. Historical supplied overall7.173m and peak28m remain historical; current7.019110m/27.684186m do not redefine that historical baseline. Available <=1m is a useful scale, not a guarantee across independent scenarios.

|Seed|GNSS H/V RMS|Raw INS30 H RMS/end|Raw INS60 H RMS/end|Raw INS30/60 V RMS|Mean speed30/60 m/s|
|---|---:|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|17.061/71.524|10.131/8.954|
|168001|1.534/1.706|21.016/47.308|92.527/208.915|0.140/1.603|9.535/15.511|
|168002|1.401/1.903|9.088/18.503|18.484/21.938|17.811/66.064|8.377/12.125|

GNSS sigma_h1m is per axis; sigma_v2m; mp_sigma0.5m with30s correlation time. Nominal stationary radial H sqrt(2*1.25)=1.581m and V sqrt(4.25)=2.062m; zero-start MP and finite-drive variation matter. Raw INS starts at exact truth at entry without bias correction; it is not an online achievable target. Per-axis constant unestimated5mg acceleration-bias endpoints are22.073/88.290m at30/60s;30deg/h gyro bias through gravity gives6.421/51.365m. Full white-noise/vibration/bias-walk endpoint priors are in JSON, and are unaided approximations, not aided forecasts.

Realistic planning scales remain available about1m H,30s low-single-digit metres,60s several to low tens of metres; the prior32-drive evidence in docs/scheme_independent_outage_tails_audit.md shows these are not guaranteed ceilings. Do not select new thresholds from this opened split. A60s outage at20m/s can cover1.2km: useful demanding stress test, unsupported as a universal sub-metre online requirement. This generator uses variable speed; measured gap means above are materially below20m/s. Matched-speed/maneuver field validation remains necessary.

## End-to-end re-examination

- Units and synthesis: ccgins/sim.py:51 converts ARW/VRW by /60; :208 converts30deg/h to1.45444e-4rad/s; :209 converts5mg to0.04905m/s²; :210 applies sqrt(dt) bias walks; :213 applies density/sqrt(dt) plus speed vibration sample standard deviations. No bias-unit bug established.
- Frames/integration: sim.py:169 builds body-to-nav rotation and FLU body velocity; :179 inverts discrete mechanization. filters.py:33 uses ENU gravity, old-R acceleration, second-order position then velocity and exponential rotation. Rotation matrices are used, not quaternion states. Optional Earth rotation/Coriolis inversion at sim.py:181 matches filters.py:38. Default fixed local gravity and omitted Earth rotation are matched scenario assumptions. Geodetic transport and independent truth integrators remain absent.
- GNSS: sim.py:218 validates rate/lever/noise; :239 evolves correlated multipath using actual grid spacing; :243 adds +R*lever. filters.py:122 predicts the same antenna point; :282 has the invariant Jacobian. scripts/audit_scheme.py:88 scores antenna GNSS separately from IMU-origin online error. Pipeline timing lookup at pipeline.py:191 enforces aligned epochs. No new sign or timing bug established.
- InEKF: filters.py:93 subtracts body biases and uses first-order Phi and Qd; :105 Joseph update; :233 invariant Jacobian/noise map; :257 rotation/velocity/position group injection and additive body biases; :267 reset; :293 maps invariant covariance to physical position. Nominal-speed Q (filters.py:56), white GNSS R (pipeline.py:206), and correlated MP/constraint mismatch limit calibration. Existing ablations do not justify another unvalidated process change.
- Alignment/observability: pipeline.py:132 truth-relative warm start with fixed prior is a benchmark limitation, not deployable alignment. Maneuvers are needed for heading/bias/forward-speed observability. Existing causal-start candidates remain unpromoted; this round does not pretend their covariance is calibrated.
- Constraints: pipeline.py:315 chooses lateral/vertical channels; :419 updates NHC. Simulated slip and vertical body motion (sim.py:171) make zero constraints approximate. ZUPT/odometry branches exist at pipeline.py:377 but are off here. No tiny NHC sigma tuning is justified.
- Outages: pipeline.py:523 skips invalid fixes while propagation/NHC continue; :634 records same-epoch posterior. Metrics skip initial30s. Terminal recovery cannot retrospectively reduce preceding gap error. No RTS smoother implemented; any manifold RTS needs transition/cross covariance storage and separate offline metrics, with minimal future aiding after the final gap.

## Confirmed new evidence bug and fix

Parent scripts/audit_scheme.py:47 budget and :83 time_bins accepted nonfinite errors and nonmonotone histories. A three-epoch history with one NaN produced NaN RMSE/max/SSE and CLI json.dumps at parent:236 serialized undefined evidence (invalid_before.json). No claim that prior saved production traces contained NaNs. Duplicate/reversed times also permit invalid temporal weighting.

Added shared _scoring_inputs validation: finite aligned Nx3 errors, strictly increasing finite timestamps, valid scoring start and nonempty scored window. Both segment and time-bin scorers now fail explicitly instead of emitting undefined evidence. Regression tests cover NaN error, infinite time, duplicate/reversed epochs, malformed error shape, invalid start, and analytic valid RMS. No navigation/config/DETECTION code changes. This validation does not bound extreme finite magnitudes against arithmetic overflow or validate outage/scenario-end metadata; those are separate residual contracts.

## Residual plan and honest scope

This bounded round fixes an audit-evidence bug; it does not complete operational validation. No additional production-navigation bug established. Before/after paired measurements and signed traces must match exactly; review and regression results are recorded in validation.json.

Next work: freeze a deployable sensor-only startup contract (sensor metadata, stationary/motion selection, heading observability, refusal conditions); calibrate its joint15D prior on separate independent drives with cross covariances retained; freeze a new hold-out split and report startup refusal rates plus conditional and unconditional segment failures. Then evaluate covariance/tails at matched speeds/maneuvers on real recordings. Do not reuse opened synthetic seeds as calibration hold-outs. Joint MP/constraint/process model changes need their own paired ablations and independent review. No real-recording evidence was established here; synthetic warm-start results cannot fill that gap. Stop reason is bounded evidence scope, no external execution blocker.

Full regression:556 passed in83.62s. Exact paired budgets and byte-identical signed traces on900/168001/168002; hashes in external validation.json. Independent final review recorded under /workspace/ccgins-v08/reviews/scope_1796026586893374333.md.
