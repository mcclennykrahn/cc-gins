# Whole-scheme checkpoint: transported startup attitude

Candidate `scheme_transported_startup`; parent `12a9e93`. New bounded work, MID_AUDIT. No online equations changed. DETECTION FAIL; confirmed_v08=false. The inherited bias-prior contract fix at 12a9e93 has independent code/evidence PASS reviews and 422-test regression; origin/main now contains it. Prior negative/unpromoted trials remain closed. No other tracked dirt or incomplete source edits were inherited. The project manifest is /workspace/ccgins-v08/review.json; driver handoff was read before coding.

## Error budget first

Unmodified configs/example_sim.yaml: 180 s, seed900 plus fresh held-out128001/128002, scoring t>=30 s. All values below are measured online IMU-origin posterior errors at matching epochs. Before and after should be identical because only diagnostic code is added; verification.json records the completed comparison. Available includes the single terminal180s fix; it is also broken out separately. Outages are half-open [60,90), [120,180). Ten-second bins and full signed errors are in before/ and after/.

|Seed|Segment|Before H RMS m|After H RMS m|Before V RMS m|After V RMS m|H SSE %|
|---:|---|---:|---:|---:|---:|---:|
|900|outage_60_90|1.488475|1.488475|0.676636|0.676636|0.899|
|900|outage_120_180|11.016203|11.016203|0.640390|0.640390|98.462|
|900|available|0.886598|0.886598|0.902407|0.902407|0.639|
|900|overall|7.019110|7.019110|0.762560|0.762560|100.000|
|900|available_30_60|0.989350|0.989350|1.185786|1.185786|0.397|
|900|available_90_120|0.767795|0.767795|0.474157|0.474157|0.239|
|900|terminal_available|1.386857|1.386857|0.378029|0.378029|0.003|
|128001|outage_60_90|3.651015|3.651015|0.189782|0.189782|11.725|
|128001|outage_120_180|7.039992|7.039992|0.826799|0.826799|87.189|
|128001|available|0.785141|0.785141|0.538371|0.538371|1.086|
|128001|overall|4.766804|4.766804|0.629689|0.629689|100.000|
|128001|available_30_60|0.610084|0.610084|0.571316|0.571316|0.327|
|128001|available_90_120|0.926589|0.926589|0.500845|0.500845|0.755|
|128001|terminal_available|1.119547|1.119547|1.010762|1.010762|0.004|
|128002|outage_60_90|1.400638|1.400638|0.535856|0.535856|7.546|
|128002|outage_120_180|3.251086|3.251086|0.154725|0.154725|81.315|
|128002|available|1.202289|1.202289|0.257709|0.257709|11.139|
|128002|overall|2.279447|2.279447|0.305862|0.305862|100.000|
|128002|available_30_60|0.592453|0.592453|0.321071|0.321071|1.350|
|128002|available_90_120|1.593914|1.593914|0.170994|0.170994|9.773|
|128002|terminal_available|1.129716|1.129716|0.466042|0.466042|0.016|

The long gap dominates all three runs. Seed900 long-gap max is27.684186m. Historical cfad161 overall7.173489m / gap max28.257610m remain historical evidence, not newly measured baseline values. Current overall7.019110m differs because prior reviewed corrections already landed. Available H<=1m is plausible, not universal:128002 has1.202289m available and1.593914m in90–120s recovery.

## GNSS-only and unaided drift

GNSS sigma_h=1m per axis, sigma_v=2m; correlated multipath sigma=.5m, tau30s. Antenna residuals include multipath and use p+R*lever, whereas online position metrics use the IMU origin. Stationary marginal GNSS radial H RMS=sqrt(2*(1+.25))=1.581139m; V=sqrt(4+.25)=2.061553m. The simulated multipath starts at zero, so finite-run values vary.

|Seed|GNSS H/V RMS m|Pure INS30s H RMS/end m|Pure INS60s H RMS/end m|Gap mean speed30/60 m/s|
|---:|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|128001|1.381/1.934|13.719/31.207|63.686/148.376|2.775/1.708|
|128002|1.647/1.793|8.309/17.135|43.624/100.782|11.515/13.435|

Pure INS is truth-initialized at gap entry, raw IMU, no estimated bias correction, propagated before endpoint GNSS; it is a diagnostic, not deployable accuracy. Bias units are resolved in code: ccgins/sim.py:204 converts30deg/h with pi/180/3600; :205 converts5mg to.04905m/s². ARW/VRW conversion at :55–58 divides hours by sqrt(3600)=60; sampled white noise divides by sqrt(dt) at :209–210. Nonzero bias random walk and speed-dependent vibration are also present (:40–43,206–210).

One-axis straight-motion endpoint component scales at30/60s: accel bias bT²/2=22.073/88.290m; gyro bias gravity coupling gbT³/6=6.421/51.365m; base VRW qT^1.5/sqrt(3)=.158/.447m; base ARW gqT^2.5/sqrt(20)=.944/5.338m. These are component scales, not additive bounds or aided forecasts. Maneuvers, bias estimation and NHC account for much better aided errors.

## End-to-end correctness disposition and fixes

- Simulator/integration: ccgins/sim.py:147–190 defines ENU navigation, FLU body, body-to-nav rotation matrices, no quaternion. IMU synthesis inverts old-attitude acceleration and second-order position before attitude increment, matching ccgins/filters.py:33–48. Gravity=-9.81z and no Earth rotation agree by default. Explicit fixed-Earth inversion is at sim.py:173–189; no geodetic transport or varying gravity exists. Same-integrator truth is optimistic validation, a scenario limitation, not a new sign bug.
- GNSS timing/lever: sim.py:229–243 uses matching sampled epochs, actual rounded spacing for multipath, p+R*lever and half-open outage validity. filters.py:122–124 and282–286 use matching measurement/sign/frame. pipeline.py:282–286 propagates sample k to k+1; :443–446 consumes same-epoch valid GNSS; :554–561 logs same-epoch IMU-origin truth. No timing/lever mismatch established. White nominal R does not model temporal multipath correlation.
- InEKF: filters.py:233–255 carries invariant attitude/velocity/position errors with additive body biases; :257–265 injects them. First-order Phi/Qd at :93–102 remains an approximation. Joseph/reset at :105–118,267–280 and initial covariance transform at :303–319 are present. Body-velocity attitude columns cancel in invariant coordinates (:288–291). No newly demonstrated dominant Q bug justified a noise change. Existing independent-tail report documents pre-gap covariance overconfidence; it remains an open joint-model issue.
- Constraints/outages: pipeline.py:339–343 applies NHC after warmup; truth permits slip at sim.py:155–158, so constraint residuals are approximate/correlated. ZUPT is optional with causal stop confirmation (:289–305); example ZUPT/odometry are off. Invalid GNSS skips fixes while IMU/NHC continue. No RTS smoother is used. A future RTS metric must be separately labelled offline, with limited future information after the final gap.
- Initialization/observability: pipeline.py:132–158 perturbs truth, zero bias means, default40deg/h and8mg bias prior. This is warm start, not causal alignment. Initial bias prior mismatch is conservative, not a unit bug. Maneuvers separate heading/tilt/bias; NHC supplies no forward speed.
- Confirmed inherited bug (fixed): at parent b970b16 ccgins/cli.py:159–160, nested iteration of documented flat p0_bias floats raises TypeError; base pipeline.py:143–144 lacked pair validation. Commit12a9e93 removes conversion and validates finite nonnegative SI pair at current pipeline.py:142–152. Default errors remain unchanged; see ../bias_prior_contract/report.md and its independent reviews. No additional production bug was established in this checkpoint.

## New causal attitude composition experiment

Prior coarse alignment measured moving-attitude averaging lag; simply averaging gyro as bias during this stop absorbs actual pitch/roll motion. The new scripts/audit_startup_attitude.py transports each initial gravity sample with C_end.T*C_k before averaging, with gyro integration R_next=R*Exp(wdt). Prefix [0,4.9) is frozen and avoids acceleration onset near4.99s. It transports to the first course selected by the existing sensor-only GNSS/turn protocol, then composes ZYX roll/pitch/course. All truth is used only after construction for evaluation. This removes deterministic averaging lag under the explicit stationary-prefix assumption, without inventing heading observability.

|Seed|Candidate s|Stale mean tilt deg|Transported tilt deg|Noiseless tilt deg|Full attitude deg|
|---:|---:|---:|---:|---:|---:|
|900|10|1.135709|0.083117|1.32e-14|4.237159|
|128001|10|0.647143|0.304762|3.59e-15|5.673897|
|128002|10|0.715291|0.296812|9.00e-15|1.897513|
|128003|48|2.213325|0.181636|7.97e-15|0.484548|
|128004|10|0.043757|0.161626|1.37e-14|0.165868|
|128005|10|0.574944|0.553690|1.41e-14|2.393175|
|128006|10|0.502731|0.474366|7.01e-16|1.290152|
|128007|10|0.762234|0.210345|1.88e-15|4.323558|
|128008|10|0.699562|0.372101|3.80e-15|0.761801|
|128009|10|0.890897|0.443903|7.77e-15|6.180084|
|128010|10|0.288567|0.139694|1.08e-14|1.529863|
|128011|10|1.451565|0.605239|3.83e-15|4.543700|
|128012|10|1.418466|0.369124|4.79e-15|6.432064|
|128013|10|0.643489|0.219789|3.69e-15|7.239208|
|128014|10|1.119414|0.479217|2.47e-14|3.294843|
|128015|39|2.792540|0.607291|3.80e-14|7.804416|
|128016|10|0.937167|0.369287|1.89e-14|1.419872|

Held-out only: 14/16 candidates available by30s. Seeds128003/128015 first qualify at48/39s, so using them as initialized at scoring start would leak future data. Transported tilt median/max=0.369/0.607deg; full attitude median/max=2.844/7.804deg. Noiseless transport closes below3.80e-14deg. This isolates an integration/averaging effect, not bias observability or GNSS-course noise. Some noisy cases worsen relative to an accidentally cancelling stale mean; no universal gain is claimed.

Stop assurance is a scenario prerequisite, not a demonstrated sensor-only detector. Forward motion, no Earth rate and an upright vehicle are assumptions. No bias is estimated. A course is a trailing antenna-velocity estimate, not instantaneous body heading; acceleration, lever rotation, sideslip and GNSS noise remain. The full-attitude result cannot justify the existing warm-start covariance or initialize every run at30s. No production integration or cold-start navigation accuracy claim is made.

## Fair targets and residual plan

At20m/s,60s covers1.2km: a reasonable stress test for this IMU grade, with universal sub-metre online drift unsupported. Available H about.7–1.5m and V about.2–2m are reasonable nominal planning goals;30s H low single-digit metres and60s H several to low tens are provisional expectations, not tails/gates. Existing independent_outage_tails evidence includes larger short-gap errors and pre-gap overconfidence; it overrides narrow nominal ranges. GNSS-only H~1.6m/V~2.1m is the marginal reference. Actual gap speeds are tabulated rather than assumed20m/s.

Residual plan: (1) specify full causal initialization with stop assurance or explicit refusal, first-course uncertainty, joint bias/tilt covariance and unavailable intervals counted from t_start; (2) integrate only after a frozen protocol passes independent startup drives, then compare online per-segment budgets and coverage; (3) jointly model GNSS color, IMU speed dependence and NHC slip using fresh splits, never tune on these opened seeds; (4) repeat independent tail validation after structural changes. Optional manifold RTS remains offline and separate. No external blocker. This is an honest mid-audit evidence boundary, not whole-scheme completion or a V0.8 claim.

Validation and independent review are in validation.json and /workspace/ccgins-v08/reviews/transported_startup_review.json. Raw long logs and signed traces stay outside git. Compact budgets, protocol, startup results, summary and this report are preserved in the repository.

Full regression: 430 passed in 91.72s (0:01:31). Independent code review PASS. Before/after budget dictionaries match exactly and signed error histories are byte-identical on900/128001/128002 (verification.json). No online accuracy gain is claimed.
