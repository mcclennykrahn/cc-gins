# Forward-axis bias dynamics and whole-scheme error budget

Candidate `forward_bias_1796251731696971540`; baseline `dd03ad8`. Status MID_AUDIT; bounded trial CLOSED_UNPROMOTED. DETECTION FAIL; confirmed_v08=false. No production navigation change or new V0.8 claim.

## Scope and preflight

Read owner direction first and pending handoff. Main equals origin/main at dd03ad8; only .dsh-prompts was untracked. Exposure/antenna closed at bffc942; resumed maneuver work closed, reviewed and pushed at dd03ad8. Prior negative trials remain closed. This round measures the native budget first, then tests a structural forward-axis bias-process hypothesis rather than retuning NHC. The supplied historical 7.173 m / 28 m is not relabeled as the current baseline.

## Measured native budget

Exact configs/example_sim.yaml; 180 s, 100 Hz, t_start=30 s. Logged posterior errors are at the IMU origin and same truth epoch. Outages are [60,90) and [120,180); the fix at 180 s is a separate terminal available sample and cannot improve preceding online estimates. GNSS-only compares antenna fixes with truth.p + truth.R*lever at matching epochs. Available aggregate includes the terminal recovery. H / V RMSE, metres:

|Seed|Available|30 s outage|60 s outage|Overall|Long-gap H SSE share|
|---|---:|---:|---:|---:|---:|
|900|0.866504 / 0.803878|1.612060 / 0.542102|11.057185 / 0.597053|7.049255 / 0.678215|98.350%|
|1002301|1.115992 / 0.555378|3.460827 / 0.902853|2.432718 / 0.524108|2.293079 / 0.629463|44.990%|
|1002302|0.957501 / 0.516643|1.399961 / 0.502166|4.198463 / 0.423693|2.793733 / 0.478575|90.278%|

Seed 900 long-gap max H is 27.843559 m. The dominant-gap hypothesis holds there; it is not universal: held-out 1002301 has a larger 30 s RMSE and its shorter gap must also be addressed.

|Seed|GNSS-only H / V|Pure INS 30 s H RMSE / endpoint|Pure INS 60 s H RMSE / endpoint|
|---|---:|---:|---:|
|900|1.427352 / 2.124529|9.458108 / 21.390072|42.694049 / 101.888813|
|1002301|1.637013 / 2.273436|5.532296 / 14.730839|43.355222 / 111.662325|
|1002302|1.407465 / 1.851910|15.487019 / 32.786472|42.550964 / 86.578734|

Pure INS restarts with exact navigation at each gap entry, retains unestimated sensor biases and receives no aiding. It is a diagnostic, not a fair deployable alternative with perfect entry. Full V results, ten-second time bins, heading decomposition, available subsegments, covariance coverage/ANEES and scenario speed/exposure are in before/budget.json.

|Seed900 time interval|H RMSE|V RMSE|
|---|---:|---:|
|[30,40)|1.316197|1.373728|
|[40,50)|0.767821|1.132058|
|[50,60)|0.620955|0.556442|
|[60,70)|0.405447|0.532897|
|[70,80)|1.769030|0.552451|
|[80,90)|2.121875|0.540781|
|[90,100)|0.880121|0.362268|
|[100,110)|0.789884|0.416372|
|[110,120)|0.625097|0.315722|
|[120,130)|0.865706|0.389021|
|[130,140)|2.112952|0.435310|
|[140,150)|3.910160|0.559181|
|[150,160)|7.072573|0.711518|
|[160,170)|13.032748|0.744508|
|[170,180)|22.207902|0.651742|
|180.0 terminal|1.252892|0.344534|

## Units, expectations and realistic targets

Code resolves gyro turn-on bias as deg/h (sim.py:208) and accel turn-on bias as mg (sim.py:209): 30 deg/h = 0.000145444 rad/s; 5 mg = 0.04905 m/s². ARW=0.3 deg/sqrt(h), VRW=0.1 m/s/sqrt(h) divide by 60, with DEG on gyro (sim.py:51–58). White rates scale by 1/sqrt(dt), bias walks by sqrt(dt); extra speed-dependent vibration is added to sample standard deviation (sim.py:210–215).

Flat unaided, zero initial navigation error, unestimated one-axis accel bias gives bT²/2 = 22.0725 / 88.29 m at 30 / 60 s; gyro tilt gives gbT³/6 = 6.42063 / 51.36504 m. With white/vibration/bias-walk terms at sustained 20 m/s the approximate horizontal endpoint RMS is 33.0824 / 146.0153 m (scripts/audit_drift_prior.py:8–44). These ensemble endpoint scales differ from time RMSE and are not posterior aided-error forecasts. GNSS stationary H/V RMS including multipath is sqrt(2*(1²+.5²))=1.5811 m / sqrt(2²+.5²)=2.0616 m; multipath starts at zero, so this is a stationary reference.

Conditional planning targets: available H around 1 m (roughly 0.7–1.2 m), 30 s H low single digits, 60 s H several metres to low tens, constrained V around 1 m. These are provisional goals, not service guarantees or integrity bounds. A 60 s gap at sustained 20 m/s spans 1.2 km and is a reasonable MEMS stress test, not a credible universal sub-metre requirement. vmax=20 is not constant speed: seed900 long-gap mean forward speed is 8.954 m/s. This simulated route cannot establish matched-speed field performance.

## End-to-end correctness audit and limits

- Truth is local ENU, body FLU, body-to-navigation SO(3) matrices, no quaternion in this path (sim.py:3,168–197). The inverse synthesis uses old attitude, second-order position and discrete SO(3) increments matched by filters.py:38–50. Default gravity is [0,0,-9.81], earth rotation omitted in both; optional local earth rotation/Coriolis match. Transport and curvature are neglected. Closing inverse mechanization is not independent physical validation.
- GNSS uses positive R*lever at the antenna, 1/1/2 m axis noise, .5 m multipath, tau30s, grid-rounded timing and half-open validity (sim.py:218–247). Multipath evolves through outages. Filter antenna prediction has the same sign/frame and colored error state (filters.py:243–249); exact index/time checks are pipeline.py:218–230. Scoring uses IMU-origin posterior positions rather than comparing them to antenna observations.
- InEKF right-invariant navigation error and additive body biases use gravity coupling, body-bias F/G blocks, group injection/reset and physical-position Jacobian (filters.py:354–425). Phi=I+Fdt and Q=GQcGᵀdt are first-order approximations (filters.py:185–211); colored-GNSS dynamics use an exact decoupled GM block. Fixed nominal 12 m/s vibration noise approximates variable simulated vibration (filters.py:61–84). These are calibration limitations, not newly proven sign/unit bugs.
- NHC constrains only lateral/vertical body velocity (pipeline.py:384,509–516), so straight motion leaves forward-speed/bias/tilt weakly separable. Truth has slip/heave (sim.py:170–174). Optional ZUPT has quiet/stop checks and independent GNSS/wheel confirmation paths (pipeline.py:441–469), disabled in native config. This trial adds no speed sensor or pseudo-measurement.
- Default startup is perturbed truth with explicit covariance (pipeline.py:159–185,307–319), not deployable sensor-only startup; optional sensor startup may refuse. Bias prior units there are SI. Initial covariance is transformed to invariant coordinates (filters.py:428–444). Startup availability remains separate from conditional tracking accuracy.
- Propagation consumes IMU[k] over [k,k+1] and GNSS updates at kk=k+1 (pipeline.py:434–439,618–624); invalid fixes are skipped. Logging uses matching truth epoch (pipeline.py:733–738). No smoothing occurs. An RTS result would require manifold transitions/cross-covariance and separate offline reporting; no smoother is implemented or scored here.

No new production correctness bug was established in this bounded pass. The previously fixed delayed-start TCN bug and before/after evidence remain in ../maneuver_transfer_1796245005113753212/report.md; it is not claimed as new work. The present trial directly changes forward-bias process dynamics to test the dominant accuracy mechanism.

## Structural experiment: forward bias dynamics

Frozen protocol in protocol.md. Change only body-x accel-bias driving-noise density by factor 0 or 10 versus native1, preserving F, nominal mechanization, all sensor draws, NHC, monitoring and colored-GNSS states. G[:,9] feeds additive ba_x (filters.py:378–380); multiplying G changes this Q contribution by factor². Factor0 means zero forward bias *random walk*, not zero turn-on bias or fixed bias estimate; measurements may still estimate ba_x. Both variants run on seed900 and fresh held-outs1002301/1002302. No tuning follows their outcome.

|Seed|Density factor|Available H / V|30 s H / V|60 s H / V|Overall H / V|
|---|---:|---:|---:|---:|---:|
|900|1.0|0.866504 / 0.803878|1.612060 / 0.542102|11.057185 / 0.597053|7.049255 / 0.678215|
|900|0.0|0.866691 / 0.804100|1.622226 / 0.543984|10.888304 / 0.597674|6.943861 / 0.678840|
|900|10.0|0.859085 / 0.798876|1.298973 / 0.434509|13.631162 / 0.640794|8.654864 / 0.676320|
|1002301|1.0|1.115992 / 0.555378|3.460827 / 0.902853|2.432718 / 0.524108|2.293079 / 0.629463|
|1002301|0.0|1.115223 / 0.552682|3.429345 / 0.898604|2.454986 / 0.512139|2.292963 / 0.623330|
|1002301|10.0|1.141134 / 0.605023|4.802895 / 1.090793|2.604260 / 0.584463|2.800526 / 0.721750|
|1002302|1.0|0.957501 / 0.516643|1.399961 / 0.502166|4.198463 / 0.423693|2.793733 / 0.478575|
|1002302|0.0|0.957660 / 0.517872|1.397783 / 0.505433|4.231272 / 0.427496|2.813255 / 0.481139|
|1002302|10.0|0.960859 / 0.453191|1.963376 / 0.317236|3.923933 / 0.356193|2.700911 / 0.391235|

Neither variant passes: factor0 worsens long-gap H on both held-outs; factor10 worsens long-gap and overall H on seed900 and held-out1002301. Mixed short-gap behavior also rules out a general gain. CLOSED_UNPROMOTED; no production settings changed. Entry forward speed, bias error and posterior sigmas plus per-segment calibration are retained in trial/bias_dynamics.json. They are diagnostics, not causal identification from a single snapshot. The full-trajectory Q intervention cannot isolate pre-gap convergence from bias dynamics inside the gap.

## Verification and residual plan

The new test checks the complete augmented propagation covariance delta equals only (10²−1) q_ba² dt at ba_x, with identical nominal/colored states and descriptor restoration after exception. Invalid factors reject. Independent review and full pytest results are recorded separately. after/budget.json is a fresh native replay; numerical equality with before and trial factor1 is required.

Whole-scheme acceptance remains incomplete. Next accuracy work requires independent forward-speed information or better measured pre-gap observability; do not sweep more scalar noise factors on these seeds. Use explicit optional Doppler/wheel sensors only with measured correlations and matched scenario/field evidence. Continue causal startup service, joint NEES/NIS with innovation serial dependence and held-out motion strata, then field tails/DETECTION/HPL. Optional RTS must remain offline. No concrete external blocker to further audit; this bounded negative experiment does not claim completion.

Final regression: **776 passed in 118.88s**. Independent bounded code/evidence review PASS. Fresh before/after JSON budgets and signed-error arrays exactly equal; all native-factor trial segment summaries exactly equal baseline. Full evidence root: `/workspace/ccgins-v08/results/cc_scheme_audit/forward_bias_1796251731696971540/`. Commit identity is recorded in external delivery.json.
