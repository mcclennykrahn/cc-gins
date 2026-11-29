# Joint invariant-state covariance audit

MID_AUDIT. Candidate `scheme_joint_consistency`; new diagnostic work, no filter accuracy change. Parent be02484 is reviewed and pushed. Prior negative trials remain closed. DETECTION FAIL; confirmed_v08=false.

## Error budget first

Unchanged configs/example_sim.yaml, 180 s, scoring t>=30 s, native init_seed=0. Before uses ordinary logging; after enables full covariance/rotation logging. All budget fields and signed error CSVs are byte-identical on seed900 and fresh held-out133001/133002 (validation.json has hashes). IMU-origin same-epoch errors, half-open [60,90) and [120,180), separate terminal 180 s posterior. No offline smoother.

|Seed|Segment|Before=after H RMSE m|V RMSE m|H max m|H SSE %|
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|overall|7.019110|0.762560|27.684186|100.000|
|900|available_30_60|0.989350|1.185786|1.749826|0.397|
|900|available_90_120|0.767795|0.474157|1.185119|0.239|
|900|terminal_available|1.386857|0.378029|1.386857|0.003|
|133001|outage_60_90|0.834825|0.322729|1.497010|0.530|
|133001|outage_120_180|8.053714|0.206346|17.730225|98.587|
|133001|available|0.761923|0.543249|1.659807|0.884|
|133001|overall|5.128292|0.394972|17.730225|100.000|
|133001|available_30_60|0.860240|0.735384|1.659807|0.562|
|133001|available_90_120|0.649529|0.223716|1.149271|0.321|
|133001|terminal_available|0.571216|0.339811|0.571216|0.001|
|133002|outage_60_90|3.406981|0.174429|11.113186|24.507|
|133002|outage_120_180|4.087640|0.177587|7.419280|70.556|
|133002|available|1.080311|0.372066|2.524027|4.936|
|133002|overall|3.076739|0.272243|11.113186|100.000|
|133002|available_30_60|0.967536|0.476932|2.182053|1.976|
|133002|available_90_120|1.177111|0.223209|2.524027|2.925|
|133002|terminal_available|2.212602|0.110859|2.212602|0.034|

GNSS-only antenna residual includes multipath; pure INS starts from exact truth with unknown biases, not an online mode or independent additive error fraction.

|Seed|GNSS H/V RMSE m|Pure INS 30 s H RMS/end, V end m|Pure INS 60 s H RMS/end, V end m|
|---:|---|---|---|
|900|1.427/2.125|9.458/21.390, 37.583|42.694/101.889, 160.128|
|133001|1.320/1.937|10.986/24.595, 3.880|34.053/72.248, 3.853|
|133002|1.519/2.155|16.138/35.520, 14.074|39.945/85.615, 33.010|

Seed900 confirms 98.462% long-gap H SSE dominance. Fresh held-out133002 available H exceeds 1 m: <=1 m is plausible, not universal. Historical cfad161 H7.173489m and outage peak28.257610m are previously recorded, not new measurements. Versus-time 10 s bins and complete signed traces are in before/ and after/.

Bias units resolve at ccgins/sim.py:208-215: 30 deg/h -> 1.45444e-4 rad/s; 5 mg -> .04905 m/s². Densities at sim.py:36-58 give ARW8.72665e-5 rad/√s, VRW.00166667 m/s/√s. One-axis 30/60 s endpoint scales: acceleration bias22.073/88.290m, gyro bias gravity coupling6.421/51.365m, acceleration white noise.158/.447m, gyro white noise.944/5.338m. They omit vibration, maneuvers and aiding. GNSS1m per horizontal axis,2m vertical, multipath.5m per axis implies stationary H1.581m/V2.062m. Multipath starts at zero; finite-run values differ.

A60s outage at20m/s spans1.2km: a fair stress test, not a submeter guarantee for this grade. Provisional warm-start H RMSE planning thresholds remain ~1m available,5m/30s,15m/60s; these are not calibrated field/tail gates. NHC-aided vertical results do not transfer to unconstrained motion.

## Full-state diagnostic and evidence

New scripts/audit_joint_consistency.py:24-34 computes Log(X_true X_est^-1) with the SO(3) left Jacobian and additive body bias residuals, exactly inverting InEKF._inject (ccgins/filters.py:257-265). Using raw position residuals against the invariant position-coordinate covariance would be wrong. This diagnostic retains the full covariance for joint NEES and full marginal 3x3 blocks. The velocity/position coordinate statistics below are not physical ENU residual coverage. Bias truth at epoch k corresponds to the latent random-walk bias[k]; IMU[k] drives the next interval (sim.py:210-215).

Eight fresh independent trajectory/sensor/alignment draws133001–133008, init_seed=seed+200000, one sample per run at each checkpoint. This ensemble is distinct from native-init paired no-op measurements above. Checkpoints from the same drive are dependent; do not pool them as40 independent trials. Ideal chi-square intervals assume centered Gaussian errors and correct covariance; model mismatch and the small sample prevent formal tail certification. Full signed15-state errors and15x15 covariances are saved in joint.json for independent recomputation.

|Epoch s|Joint NEES/15|Attitude /3|Velocity coordinate /3|Position coordinate /3|Gyro bias /3|Accel bias /3|Joint95% coverage|
|---:|---:|---:|---:|---:|---:|---:|---:|
|30.0|1.126|0.481|0.820|1.269|0.364|0.469|1.000|
|59.9|1.404|0.973|0.464|1.263|1.005|1.357|0.750|
|89.9|1.110|0.988|0.774|1.176|0.839|1.609|0.875|
|119.9|1.799|1.796|0.861|2.565|1.898|2.188|0.500|
|179.9|1.229|2.133|0.713|2.121|1.856|1.334|0.750|

The ideal-Gaussian reference interval for the joint mean is [0.7631053491667877, 1.2684283560429295]. At119.9s joint NEES/15=1.799 and coverage4/8; by179.9s attitude/gyro bias marginal NEES are2.133/1.856 but velocity-coordinate NEES is.713. Different blocks/time windows disagree: a uniform Q inflation is not established as the right correction. These measurements provide evidence for joint calibration work, not proof that process noise rather than colored GNSS, NHC mismatch or initialization causes the excess.

## End-to-end re-examination and bug status

No new production algorithm bug established this round; do not relabel model limitations as implementation defects. This adds the missing opt-in rotation observability needed for full-state consistency diagnostics (pipeline.py:175-178,271-273,556-560,577-579). Tests invert a finite injection at a kilometre-scale origin, exercise cross-state covariance and check navigation/rotation logging consistency.

- Truth/IMU sim.py:164-215 and filters.py:33-46: ENU/FLU, body-to-nav ZYX rotation matrices; no quaternion scalar-order ambiguity on this path. Truth inverts the same old-attitude integration used online. Fixed gravity -9.81 Up; optional fixed Earth/Coriolis is consistent, default off. Transport/continuous-time realism remains limited.
- GNSS sim.py:219-250, filters.py:282-286: +R*lever matches synthesis and update. Multipath is colored; pipeline.py:203 uses nominal white-only R. Timing follows indexed end-step epochs; 1Hz is grid-aligned. Historical timing bugs are closed, not unfinished work.
- InEKF filters.py:93-120,233-291: first-order Phi/Qd, additive body biases, invariant Jacobians, Joseph updates and post-injection reset. Joint covariance is now measurable here; no new sign/unit defect found. Bias observability needs maneuvers; NHC cannot guarantee forward speed/yaw observability.
- NHC/ZUPT pipeline.py:275-318,339-345: approximate zero lateral/vertical velocity, unlike simulated slip/vertical velocity at sim.py:170-174. Example enables NHC, not ZUPT/odometry. No sigma tweak justified.
- Initialization pipeline.py:132-158 remains truth-relative warm start; no operational cold-start claim. Variably seeded ensemble broadens prior testing but does not replace a causal initializer.
- Outages pipeline.py:444-448 skip invalid fixes, continue propagation/NHC. Terminal180s correction is separate and cannot improve earlier online outputs. No RTS smoothing implemented; any future backward-pass metric must remain separately labeled.

Prior confirmed/fixed defects and file/line evidence remain in results/cc_scheme_audit/report.md and the covariance_reset, trajectory_epoch, terminal_window and substep_outage reports. In particular parent570e54a:scripts/audit_scheme.py:72-77,141-143 aborted valid substep-gap budgets; that correction is already closed at be02484 and is not claimed as new work here.

## Residual plan

Whole scheme incomplete. Next: evaluate a causal estimated-speed Q candidate against these joint block/checkpoint metrics and disjoint drives, with colored-GNSS and motion-model controls; do not tune all blocks to this eight-drive sample. Complete an operational causal initializer with refusal/uptime scoring before claiming cold-start accuracy. Independent outage-tail validation is required after any structural candidate. No online filter change is promoted. No external blocker; bounded stop at structural-promotion evidence limits.

Full regression: 441 passed in83.07s. Independent code re-review PASS after correcting a test fixture; initial FAIL is preserved. Evidence review recorded separately.

Regression and independent review are recorded in validation.json and /workspace/ccgins-v08/reviews/joint_consistency_*.json. Reproduce using /tmp/ccgins-accuracy-venv/bin/python with OPENBLAS_NUM_THREADS=1 PYTHONPATH=.; run scripts/audit_joint_consistency.py --out OUTPUT. The audit script intentionally targets the fixed example180s scenario/checkpoints.
