# Whole-scheme audit refresh and actual outage exposure

Candidate: scheme_exposure_1796060706074512150. MID_AUDIT; new_work=true. No production estimator change or accuracy promotion. DETECTION=FAIL, confirmed_v08=false. Prior reviewed/pushed work is closed. At entry HEAD/origin were 427bb1f with unfinished exposure code, tests and evidence from an interrupted delivery. This round completes that inherited work, reproduces its three seeds, fixes an independently detected diagnostic defect, and obtains independent re-review. No closed negative trial was reopened.

## Measured error budget FIRST

Exact configs/example_sim.yaml: seed900,180s,100Hz; t_start=30s. Held-out scenario seeds180001/180002 use the unchanged configured initialization seed (paired fairness, not independent operational alignment). Online scores use posterior IMU-origin states at10Hz. GNSS-only uses valid1Hz antenna observations minus true antenna position. Outages are half-open60–90/120–180s; terminal180s is corrected GNSS-available and is listed separately. Before and after all pre-existing JSON fields and signed error CSV bytes match exactly.

| Seed | Segment | H RMSE m | V RMSE m | Max H m | H SSE share % |
|---|---|---:|---:|---:|---:|
| 900 | outage_60_90 | 1.488475 | 0.676636 | 2.518832 | 0.8988 |
| 900 | outage_120_180 | 11.016203 | 0.640390 | 27.684186 | 98.4624 |
| 900 | available | 0.886598 | 0.902407 | 1.749826 | 0.6388 |
| 900 | overall | 7.019110 | 0.762560 | 27.684186 | 100.0000 |
| 900 | available_30_60 | 0.989350 | 1.185786 | 1.749826 | 0.3971 |
| 900 | available_90_120 | 0.767795 | 0.474157 | 1.185119 | 0.2391 |
| 900 | terminal_available | 1.386857 | 0.378029 | 1.386857 | 0.0026 |
| 180001 | outage_60_90 | 3.256119 | 0.301037 | 6.231869 | 12.1590 |
| 180001 | outage_120_180 | 6.074769 | 0.223288 | 9.989875 | 84.6421 |
| 180001 | available | 1.179992 | 0.152769 | 1.864881 | 3.1990 |
| 180001 | overall | 4.174668 | 0.217686 | 9.989875 | 100.0000 |
| 180001 | available_30_60 | 0.908968 | 0.134824 | 1.857203 | 0.9475 |
| 180001 | available_90_120 | 1.398950 | 0.167556 | 1.864881 | 2.2444 |
| 180001 | terminal_available | 1.354953 | 0.388106 | 1.354953 | 0.0070 |
| 180002 | outage_60_90 | 8.407865 | 1.544509 | 17.245390 | 62.9683 |
| 180002 | outage_120_180 | 4.475241 | 0.666030 | 10.880896 | 35.6791 |
| 180002 | available | 0.870641 | 0.348100 | 1.756818 | 1.3526 |
| 180002 | overall | 4.736909 | 0.838226 | 17.245390 | 100.0000 |
| 180002 | available_30_60 | 0.868753 | 0.323862 | 1.338465 | 0.6723 |
| 180002 | available_90_120 | 0.872564 | 0.370919 | 1.756818 | 0.6782 |
| 180002 | terminal_available | 0.858532 | 0.291816 | 0.858532 | 0.0022 |

Rows overlap (overall/available plus subdivisions); add only disjoint rows. Ten-second H/V time bins, consistency, directional errors and raw time histories are in before/after/budget.json and errors_*.csv. The historical7.173m overall /28m max60s are prior reported baselines, not remeasured metrics here. Current seed900 overall7.019110m differs after earlier reviewed fixes.

| Seed | Segment | Elapsed s | Horizontal path m | Mean horizontal speed m/s |
|---|---|---:|---:|---:|
| 900 | overall | 150.000 | 1555.110 | 10.367402 |
| 900 | available | 60.000 | 714.122 | 11.902037 |
| 900 | outage_60_90 | 30.000 | 303.850 | 10.128334 |
| 900 | outage_120_180 | 60.000 | 537.138 | 8.952301 |
| 900 | available_30_60 | 30.000 | 507.704 | 16.923465 |
| 900 | available_90_120 | 30.000 | 206.418 | 6.880610 |
| 180001 | overall | 150.000 | 1648.770 | 10.991801 |
| 180001 | available | 60.000 | 371.174 | 6.186239 |
| 180001 | outage_60_90 | 30.000 | 323.943 | 10.798104 |
| 180001 | outage_120_180 | 60.000 | 953.653 | 15.894211 |
| 180001 | available_30_60 | 30.000 | 371.174 | 12.372478 |
| 180001 | available_90_120 | 30.000 | 0.000 | 0.000000 |
| 180002 | overall | 150.000 | 1720.354 | 11.469029 |
| 180002 | available | 60.000 | 757.987 | 12.633123 |
| 180002 | outage_60_90 | 30.000 | 282.478 | 9.415950 |
| 180002 | outage_120_180 | 60.000 | 679.888 | 11.331475 |
| 180002 | available_30_60 | 30.000 | 489.470 | 16.315678 |
| 180002 | available_90_120 | 30.000 | 268.517 | 8.950569 |

Exposure uses horizontal truth chords with exact elapsed overlap of fractional interval boundaries. It is diagnostic truth only, never an input to filtering. Terminal fixes have zero duration and therefore no exposure row. Position scoring remains equal weight per logged epoch; exposure is time weighted and is not substituted into RMSE. Chord speed can differ slightly from body-forward speed (pitch/slip and integration).

## GNSS-only and pure INS expectations

Config sigma_h=1m per horizontal axis, sigma_v=2m, mp_sigma=.5m per axis, tau30s. Stationary MP theoretical H RMS=sqrt(2*(1+.25))=1.581m; V=sqrt(4+.25)=2.062m. MP starts at zero, so early variance is lower; measurements are correlated. No GNSS-only outage estimate is invented.

| Seed | Valid GNSS H/V RMS m | Truth-entry INS30s H RMS / endpoint m | INS60s H RMS / endpoint m |
|---|---:|---:|---:|
| 900 | 1.427352 / 2.124529 | 9.458108 / 21.390072 | 42.694049 / 101.888813 |
| 180001 | 1.622674 / 1.915595 | 12.593308 / 27.825394 | 55.838274 / 136.128012 |
| 180002 | 1.469956 / 2.477824 | 22.020055 / 50.069712 | 78.293200 / 172.906889 |

Simulator units resolved from ccgins/sim.py:208–214: turn-on gyro30deg/h =0.000145444rad/s; accel5mg=.04905m/s². ARW=.3*pi/180/60=8.72665e-5rad/sqrt(s); VRW=.1/60=.00166667m/s/sqrt(s). Bias walks have separate units, gyro3deg/h/sqrt(h) and accel.05mg/sqrt(s) (sim.py:40–43,55–60). White sample densities divide by sqrt(dt). Vibration is added to sample standard deviations, not in quadrature (sim.py:213–214); quoted ARW/VRW alone underdescribe this scenario.

Flat zero-entry-error, unestimated one-axis turn-on endpoint terms: accel .5*b*T²=22.0725m/88.29m (30/60s); gyro tilt g*b*T³/6=6.42063m/51.36504m. These are one-sigma component scales, not aided RMSE predictions or deterministic bounds. Complete independent white/bias-walk/vibration kernels and RSS horizontal endpoint priors at actual mean body-forward speed and20m/s are retained in each budget row (scripts/audit_drift_prior.py:9–45). Actual pure INS above is initialized at exact true outage-entry R/v/p with zero estimated biases; it is a diagnostic lower-initialization-error counterfactual, not the online filter.

## Current end-to-end correctness audit

- Truth/IMU: sim.py:1–5 and168–196 use ENU/FLU, R body-to-nav; local g=[0,0,-9.81]. Rotation matrices and SO(3) exponential/logarithm are used here, not a hidden quaternion ordering. Position uses old velocity plus half acceleration; IMU inversion matches mechanize at filters.py:33–45. Matching inversion proves internal consistency, not external physical realism. Optional fixed local Earth rate has matching attitude/Coriolis terms; default YAML omits Earth rotation and transport, an idealized local test rather than a global NED strapdown validation.
- GNSS: sim.py:218–254 adds +R*lever to IMU position, same sign/frame as filters.py:122–124. MP evolves during outages; validity only hides fixes. Rounded requested rate is on the IMU grid; this YAML is exactly1Hz. pipeline.py:360–364 propagates sample[k] to epoch[k+1], then520–524 uses the matched indexed fix. pipeline.py:634–644 logs posterior truth/estimate at that same epoch. Scores compare IMU origin, GNSS reference compares antenna. No new timing/lever sign defect established.
- Filter: filters.py:93–104 uses first-order Phi/Qd, an approximation with neglected within-step coupling; no new sign/discretization defect demonstrated in this round. Right-invariant Jacobians233–255, injection257–265, GNSS282–286 and body-velocity288–291 agree in inspected convention. Additive body bias states are estimated indirectly. Absence of a direct attitude column in invariant body velocity is cancellation, not missing yaw information. Prior covariance conversion303–318 is explicit. Contrary to the old initial report, covariance reset now exists at114–117 and267–280; do not reopen its already fixed absence as a new bug.
- Alignment/observability: pipeline.py:132–146,276 uses truth-relative warm start and a covariance prior, not sensor-only deployable alignment. Maneuvers can couple biases to position, whereas straight constant-speed heading and forward-speed errors remain weakly constrained. Existing joint-consistency/maneuver evidence remains diagnostic; this round proves neither full bias observability nor calibrated field tails.
- Constraints: pipeline.py:41–42,106–112,416–421,507 apply lateral/vertical NHC with.1m/s sigma on configured cadence; sim.py:170–173 includes real slip/vertical speed so NHC is approximate. ZUPT is off (85); optional stop assurance and wheel aiding are not enabled in this YAML. NHC cannot supply independent forward speed. No NHC tuning or fabricated odometer is introduced.
- Outages/recovery: in_window uses half-open semantics, invalid fixes are skipped at pipeline.py:523 while propagation/NHC continue. Gate/forced recovery at563–575 is a heuristic, not an integrity guarantee. At180s GNSS returns; last logged outage state179.9s is not the corrected terminal sample. run returns online history at649–660; no forward-backward RTS smoother is applied. RTS would need manifold transitions/cross covariance and future observations, must be reported separately, and cannot be assumed to cure a terminal60s gap with one returning fix.

Diagnostic bug fixed: pre-fix scripts/audit_exposure.py:46–48 normalized and squared all scenario speeds, including speeds with zero segment weight. A finite 1e200m/s speed outside a 1m/s (or stationary) segment produced 0*inf and NaN RMS. The calculation now restricts to positive overlap before scaling/squaring (scripts/audit_exposure.py:46–53); tests cover moving, tiny-speed and stationary segments. Independent initial review FAIL was corrected and re-reviewed. This is a diagnostic bug, not a demonstrated production estimator bug; no production fix claimed. New code only measures previously unreported physical exposure. Existing historical report line numbers and missing-reset wording are stale and superseded here. This is a bounded source re-examination plus measurement, not a proof of every model assumption.

## Fairness, achievable targets and residual plan

A60s outage at constant20m/s spans1.2km and is a reasonable stress case for this MEMS grade, but submeter unaided online positioning across it is not realistic. This reference seed actually travels537m at8.95m/s. Fresh held-out exposure differs substantially; speed, geometry, entry errors and excitation confound comparisons. Seed900 supports long-gap domination; seed180002 refutes making it universal. Seed180001 refutes a universal <=1m available-segment requirement.

Planning ranges only: GNSS-aided H~.7–1.5m after convergence (fresh runs .871–1.180m); GNSS-only H~1.6m/V~2.1m per fix including MP. NHC-aided30s H RMS~1–10m and60s~4–15m are plausible for these three runs, not Monte Carlo acceptance bounds. Vertical NHC-aided RMS~.2–2m is a scenario-specific planning scale; seed180001 overall .218m does not guarantee it in rough motion. Peaks/tails can exceed those ranges in prior independent seeds. Per-segment numbers above take precedence over rounded planning ranges. Stronger independently calibrated speed aiding, improved bias calibration or grade/excitation can help; no structural promotion is justified by a three-seed descriptive study.

Remaining work: (1) implement and validate operational sensor-only initialization without truth and freeze startup acceptance criteria; (2) expand independent scenario/alignment Monte Carlo for joint state covariance and maneuver-conditioned bias observability; (3) collect independent matched-speed field outage tails, including constant20m/s gaps and road slip/roughness; (4) address the existing DETECTION failure without lowering its gate. Optional offline RTS remains separate research work. No external blocker prevents research, but this bounded round does not close these substantial evidence requirements.

Validation: validation.json records exact paired legacy budget and signed trace equality for all three seeds. Current regression and independent code/evidence review are delivered beside this report; the interrupted run's prior test output is not used as current validation. No V0.8 claim.
