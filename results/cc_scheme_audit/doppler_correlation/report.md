# Doppler time-correlation sensitivity and whole-scheme error budget

Candidate doppler_correlation_1796226884791926992; parent beb8fcd. MID_AUDIT.
DETECTION FAIL; confirmed_v08=false. No production navigation change.

Direction and pending handoff read first. Manifest HEAD/origin agree, no tracked dirty work. Exposure/antenna and previous trials are CLOSED, not pending. Only .dsh-prompts/ was untracked and is excluded.

## Frozen protocol and error budget FIRST

Fresh baseline ran before trial on configs/example_sim.yaml, duration180s, seed900, new held-outs999401/999402, t_start30s. Paired IMU, GNSS position, warm start, same-epoch IMU-origin scoring. Outages [60,90),[120,180); endpoint180s reacquisition separately scored. Historical7.173m is not the baseline of this revision.

| Seed | Available H/V m | 30s H/V m | 60s H/V m | Overall H/V m | 60s H SSE % |
|---|---|---|---|---|---|
| 900 | 0.866504/0.803878 | 1.612060/0.542102 | 11.057185/0.597053 | 7.049255/0.678215 | 98.3498 |
| 999401 | 1.058591/0.442818 | 1.022873/0.436003 | 2.709376/0.296194 | 1.895294/0.389329 | 81.6876 |
| 999402 | 0.833994/0.924010 | 1.913025/0.384394 | 3.913631/0.223119 | 2.670667/0.625532 | 85.8402 |

GNSS-only valid antenna H/V RMSE: 900: 1.427352/2.124529m; 999401: 1.718580/2.199466m; 999402: 1.477988/2.056334m.

Configured GNSS per-axis H1m/V2m and mp0.5m imply stationary raw H1.581m/V2.062m. Multipath starts at zero. No raw GNSS outage estimates exist. Full time bins, segment exposure and raw-INS drift are in before/budget.json; signed traces in before/errors_*.csv. Seed900 maximum long-gap H27.843559m; long-gap dominance confirmed for900.

## Units, pure INS expectations and realistic targets

sim.py:208–214 resolves gyro30deg/h =0.000145444rad/s, accel5mg=0.04905m/s². ARW/VRW divide by60 at sim.py:51–60, sample white scales1/sqrt(dt), bias walk sqrt(dt). Speed vibration is additional (sim.py:212–214). At20m/s analytic per-axis endpoint scales30/60s: accel bias22.0725/88.29m, gyro tilt6.42063/51.36504m, accel white including vibration3.95285/11.18034m, gyro white1.69854/9.60842m. These prior scales are not posterior bounds or time RMSE. Fresh seed900 exact-truth-start raw INS H RMSE30/60s=9.458108/42.694049m, H endpoints21.390072/101.888813m; V RMSE17.060808/71.524116m, V endpoints37.582548/160.127972m. Reset at each entry with unknown biases retained; these are not aided-posterior predictions.

A60s gap at20m/s is1.2km: reasonable stress test, unrealistic sub-metre guarantee for this IMU without forward-speed aiding. Seed900 actual long-gap distance537.138m/mean8.9523m/s (fresh exposure). Planning ranges, not acceptance bounds: available H0.7–1.5/V0.2–1.5m;30s H1–5/V0.2–2m;60s H3–15/V0.2–2m, with seed-dependent tails. No reliability guarantee from3 runs.

## Whole-scheme correctness re-examination

No new proven production bug found in this bounded round; no speculative fix. The following are equation/limitation anchors, not bug claims. Prior fixes remain preserved in prior reports.

- Truth/IMU sim.py:174–197 inverts filters.py:38–50 mechanization. ENU/FLU, body-to-nav R, SO(3) matrices (geometry.py:51–59), not quaternion integration. Position uses current acceleration before attitude advance. Constant gravity and flat nonrotating local model are intentional; optional Earth rotation/Coriolis mirror between synthesis/propagation, without geodetic transport.
- GNSS sim.py:231–247 uses grid-rounded cadence, elapsed-time GM, +R*lever body offset. filters.py:243–249,407–411 match sign/frame. Scores compare IMU origins; raw fixes compare antennas. Half-open valid masks prevent aiding within gaps.
- InEKF filters.py:354–422 uses right-invariant SE_2(3) with additive body biases. Core first-order Phi/Q and auxiliary exact GM at185–211 remain finite-step approximations. Joseph updates and injection/reset at214–237,382–405; physical-position covariance mapped. Existing Jacobian/reset/discretization regression retained; this is not a full symbolic proof.
- NHC filters.py:273–277,413–416 and pipeline.py:503–508 observes lateral/vertical speed, not forward speed. Slip/heave makes it approximate. Optional ZUPT/ZARU disabled here; pipeline.py:441–466 safeguards apply when enabled.
- Initialization pipeline.py:159–185,305–320 is truth-perturbed synthetic warm start. Sensor-only startup/refusal remains separately unresolved; this trial does not claim deployability.
- Outage/time alignment pipeline.py:424–438,614–617,735–747 propagates k to k+1, only valid updates, same-epoch posteriors. t_start30 omits convergence, retains reacquisition. Future180s fix cannot influence earlier online estimates.
- No smoother. Any future RTS must report post-processing separately and handle invariant/reset coordinates.

## New accuracy experiment, frozen before outcomes

Prior independent white synthetic Doppler gain motivates an adverse receiver-error sensitivity test. Same1Hz antenna velocity model and validity mask from scripts/audit_doppler.py:20–30,54–68. Three added-sensor arms: white sigma0.1m/s; same white plus independent stationary GM sigma0.1m/s,tau30s with naive R=.01I; identical colored observations with marginal R=.02I. GM evolves at every receiver epoch including invalid fixes; starts stationary, separate seed+8000000 RNG. Inflation does not account for temporal correlations and is intentionally tested as an approximation. Gyro lever correction noise remains neglected. No position/velocity cross-error correlation or real receiver validation is claimed.

Frozen criterion: colored arms must improve H60 on both held-outs versus native to merit further study. No scenario or parameter tuning after outcomes. No default promotion from this synthetic trial even if criterion passes. All twelve arms completed. Both colored arms FAIL the frozen criterion on seed999401; CLOSED_UNPROMOTED. No default change.

Seed900 ten-second H RMSE by start s: 30:1.316m, 40:0.768m, 50:0.621m, 60:0.405m, 70:1.769m, 80:2.122m, 90:0.880m, 100:0.790m, 110:0.625m, 120:0.866m, 130:2.113m, 140:3.910m, 150:7.073m, 160:13.033m, 170:22.208m, 180:1.253m. Full V bins and held-out bins remain in JSON.

## Measured paired results

| Seed | Arm | Available H/V m | 30s H/V m | 60s H/V m | Overall H/V m |
|---|---|---|---|---|---|
| 900 | native | 0.866504/0.803878 | 1.612060/0.542102 | 11.057185/0.597053 | 7.049255/0.678215 |
| 900 | white | 0.527233/0.577310 | 1.132396/0.627291 | 9.584407/0.603665 | 6.089947/0.598132 |
| 900 | colored_naive | 1.173919/0.742039 | 2.037522/0.656706 | 7.478400/1.017880 | 4.872085/0.849011 |
| 900 | colored_marginal | 1.005078/0.675583 | 1.795051/0.595709 | 9.510852/0.829224 | 6.099746/0.727004 |
| 999401 | native | 1.058591/0.442818 | 1.022873/0.436003 | 2.709376/0.296194 | 1.895294/0.389329 |
| 999401 | white | 0.861240/0.433550 | 0.977873/0.446289 | 6.595425/0.230063 | 4.228046/0.369090 |
| 999401 | colored_naive | 0.779794/0.376243 | 1.083138/0.382225 | 9.572547/0.375708 | 6.091551/0.377233 |
| 999401 | colored_marginal | 0.760614/0.379871 | 0.805249/0.400340 | 8.666243/0.313090 | 5.512054/0.359159 |
| 999402 | native | 0.833994/0.924010 | 1.913025/0.384394 | 3.913631/0.223119 | 2.670667/0.625532 |
| 999402 | white | 0.678757/0.561787 | 1.794454/0.358274 | 2.740577/0.111710 | 1.957130/0.396246 |
| 999402 | colored_naive | 1.703227/0.535943 | 1.776440/0.474805 | 3.090939/1.004951 | 2.368817/0.750845 |
| 999402 | colored_marginal | 1.321590/0.497231 | 1.785125/0.431095 | 1.830657/0.469130 | 1.635811/0.473405 |

White aiding already regresses seed999401 vs native, so its colored regression is not attributable solely to temporal correlation. Within-seed colored-vs-white H60 changes are mixed: naive improves900, regresses both new held-outs; marginal is close to white on900, worse on999401, better on999402. R inflation is not a uniformly beneficial remedy. Rejection avoids extrapolating the previous two-held-out gain into a general receiver-performance claim. No production bug proved, no structural production fix justified from these results.

## Joint uncertainty evidence

Per-epoch position coverage is descriptive for correlated traces, not independent reliability trials. ANEES/dim and full3D diagnostics retained in trial/correlation.json.

| Seed | Arm | Available H95 | 30s H95 | 60s H95 | 60s H ANEES/dim |
|---|---|---|---|---|---|
| 900 | native | 1.0000 | 1.0000 | 1.0000 | 1.3697 |
| 900 | white | 1.0000 | 1.0000 | 1.0000 | 2.0710 |
| 900 | colored_naive | 0.7787 | 1.0000 | 1.0000 | 1.1829 |
| 900 | colored_marginal | 0.8303 | 1.0000 | 1.0000 | 1.2994 |
| 999401 | native | 0.9484 | 1.0000 | 1.0000 | 1.7842 |
| 999401 | white | 0.9834 | 1.0000 | 1.0000 | 0.8067 |
| 999401 | colored_naive | 0.9667 | 1.0000 | 0.4283 | 3.4830 |
| 999401 | colored_marginal | 0.9767 | 1.0000 | 1.0000 | 1.1057 |
| 999402 | native | 0.9667 | 1.0000 | 0.2267 | 3.7729 |
| 999402 | white | 1.0000 | 0.9500 | 0.6183 | 2.8546 |
| 999402 | colored_naive | 0.5008 | 0.6733 | 0.3400 | 6.1791 |
| 999402 | colored_marginal | 0.5474 | 0.7200 | 1.0000 | 1.3835 |

## Review, validation and residual work

Focused7 tests PASS. Independent review PASS after all12 arms: signed traces, per-segment arithmetic, native parity, covariance diagnostics and outage masks verified. Full regression PASS: 761 passed in393.36s (0:06:33). Whole scheme remains MID_AUDIT. No smoothing or V0.8 claim. Further work: validate real receiver error correlations/availability and gyro-lever shared noise, more independent sensor-noise draws, causal forward-speed/bias observability, startup service, joint uncertainty/HPL, matched-speed independent field tails, DETECTION. No execution blocker; bounded evidence stop.
