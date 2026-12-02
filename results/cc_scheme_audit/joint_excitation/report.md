# Joint pre-gap excitation and whole-scheme error budget

Candidate `bias_observability_1796224982062997907`; parent `7e4e057`. Status MID_AUDIT, trial NOT_PROMOTED. DETECTION FAIL; confirmed_v08=false. No production navigation change or new proven production bug. This round tests a structural observability hypothesis, not an NHC gain tweak.

Full evidence: `/workspace/ccgins-v08/results/cc_scheme_audit/bias_observability_1796224982062997907/` (signed errors, time bins, priors, all factorial rows, independent review). Reproduce with the project environment:

```bash
/workspace/venvs/ccgins/bin/python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 999201 999202 --out /tmp/joint-budget
/workspace/venvs/ccgins/bin/python -m scripts.audit_joint_excitation --seeds 900 999201 999202 --out /tmp/joint-trial
```

## Measured budget first

Fresh `configs/example_sim.yaml`, seed900 and frozen held-outs999201/999202; duration180s, dt0.01s, scoring from30s. Same logged IMU-origin posterior and truth epoch; half-open outages[60,90),[120,180). Terminal180s fix is a separate available sample, never part of the long-gap score. Native replays in every factorial arm match the fresh baseline segment dictionaries exactly. Historical7.173m is a different revision, not the current baseline.

| Seed | Available H/V m | 30s H/V m | 60s H/V m | Overall H/V m | Long-gap H SSE % |
|---|---|---|---|---|---|
| 900 | 0.866504 / 0.803878 | 1.612060 / 0.542102 | 11.057185 / 0.597053 | 7.049255 / 0.678215 | 98.3498 |
| 999201 | 0.905038 / 0.379435 | 1.278986 / 0.210715 | 2.643991 / 1.000546 | 1.857234 / 0.683147 | 81.0134 |
| 999202 | 0.947250 / 0.306056 | 4.227923 / 0.420313 | 1.727239 / 0.543966 | 2.263737 / 0.437144 | 23.2715 |

Seed900 long-gap peak27.843559m; H along/across RMS10.696218/2.802190m. The final gap dominates seed900; held-out999202 is instead short-gap dominated (69.72% H SSE). Seed900 ten-second H RMSE bins (start seconds):

30: 1.316m, 40: 0.768m, 50: 0.621m, 60: 0.405m, 70: 1.769m, 80: 2.122m, 90: 0.880m, 100: 0.790m, 110: 0.625m, 120: 0.866m, 130: 2.113m, 140: 3.910m, 150: 7.073m, 160: 13.033m, 170: 22.208m, 180: 1.253m

GNSS-only valid antenna fixes H/V RMSE: 900: 1.427352/2.124529m, 999201: 1.604706/2.033707m, 999202: 1.588812/2.172310m. No GNSS-only outage estimate is fabricated. Stationary white+GM expectation is sqrt(2*(1²+0.5²))=1.581m H and sqrt(2²+0.5²)=2.062m V; GM starts at zero, so finite-run draws differ.

## Units, pure INS and scenario fairness

`ccgins/sim.py:34` specifies30deg/h and5mg; actual sampling conversions at208–214 are30*pi/180/3600rad/s and5e-3*9.81=0.04905m/s². Densities at51–60 convert ARW0.3deg/sqrt(h) and VRW0.1m/s/sqrt(h) by60, gyro bias walk by3600*60; sampled white noise divides bysqrt(dt), bias walks multiply bysqrt(dt). Speed-dependent road vibration is also present (defaults at42–43); ARW/VRW alone understate this scenario.

Truth-initialized, uncorrected seed900 pure INS H RMS9.458108/42.694049m over30/60s, endpoints21.390072/101.888813m; V endpoints37.582548/160.127972m. These reset navigation state exactly at each gap and retain raw unknown biases, so are not forecasts for the aided posterior. Flat zero-initial-error per-axis endpoint scales at30/60s: accel turn-on22.0725/88.29m, gyro tilt6.420630/51.365040m; at20m/s accel white3.952847/11.180340m, gyro white1.698545/9.608421m, accel walk0.540664/3.058455m, gyro walk0.022153/0.250636m. Quadrature H endpoint prior33.082400/146.015274m, not time RMSE or a bound.

At20m/s,60s spans1.2km: a reasonable stress test, an unrealistic sub-metre online guarantee without forward-speed information. Seed900 actual gap mean horizontal speed8.9523m/s and distance537.138m (vmax20 is only a ceiling). Engineering planning targets, not acceptance probabilities: available H0.7–1.5m/V0.2–1.5m;30s H1–5m/V0.2–2m;60s H3–15m/V0.2–2m, with possible tails. Fresh held-outs already show that these ranges are not bounds. See before/budget.json for all terms/time bins/exposure.

## End-to-end inspection (current code)

No newly proven production bug in this bounded round; no speculative production fix. Prior bugs/trials remain closed. Findings and limitations:

- Simulator and integration: `ccgins/sim.py:174–197` inverts the discrete integrator; `ccgins/filters.py:38–50` uses current R and force, then p/v, then attitude. ENU navigation/FLU body, R body-to-navigation (`sim.py:3,24`); `geometry.py:51–59` ZYX matrices, SO(3) exp/log, no quaternion state in this path. Flat constant gravity is intentional; optional Earth rate and Coriolis are mirrored in synthesis/mechanization. This is local navigation, not a geodetic transport-rate model.
- GNSS: `sim.py:231–247` rounds cadence to IMU grid, uses elapsed-time GM, +R*lever at antenna, valid flag for outages. `filters.py:243–249,407–411` uses the same sign/frame and colored-error state. Sigma_h is per axis; mp_sigma0.5m/mp_tau30s. No additional interpolation or timing offset. Previously closed matched-antenna evidence is `results/cc_scheme_audit/matched_antenna/report.md` (historical white-model wording there is not a statement about current colored default).
- InEKF: `filters.py:354–422` right-invariant SE_2(3), additive body biases, gravity/rotation and gyro-bias cross terms, matching GNSS/body-velocity Jacobians and mapped physical-position covariance. `filters.py:185–211` uses first-order Phi/Q for the core and exact GM auxiliary decay; finite-step approximation is a known limitation, not newly proven as dominant. `214–237,382–405` Joseph update, covariance reset and injection. Existing discretization/reset regression tests run in the full suite; no new complete symbolic proof is claimed.
- Constraints: `pipeline.py:503–508` selects zero lateral/vertical NHC observations; `filters.py:273–277,413–416` maps body velocity. No forward speed measurement is created. Simulated slip/heave make NHC approximate. ZUPT/ZARU are optional and disabled in this example; GNSS/external stop guards at `pipeline.py:441–466` protect enabled constraints. No odometer added in this trial.
- Alignment: `pipeline.py:159–185,305–320` example uses truth-perturbed warm start, explicitly synthetic. Sensor-only causal refusal path in `startup.py:120–153` is separate; accuracy here establishes no deployable availability. Defaults P0 include attitude/bias uncertainty; no truth-biased initialization adjustment introduced.
- Timing/outages/logging: `pipeline.py:424–438,614–617,735–747` propagates sample k to k+1, assimilates only valid fixes, and logs same-epoch posterior against IMU-origin truth. Start30s excludes convergence but does not erase later reacquisition transients. Final180s fix cannot contaminate earlier online estimates.
- Smoothing: pipeline returns causal forward posteriors, no RTS pass in this path. A future smoother must be labeled post-processing and handle invariant/reset coordinates; terminal reacquisition would supply future information for the final gap. None was implemented or scored here.

## Frozen structural trial: 2x2 pre-gap excitation

Compose existing yaw and forward-speed interventions in90–120s: yaw0.25*sin(pi*x)^4*sin(6*pi*x)rad, speed increment2*sin(pi*x)^4*sin(4*pi*x)m/s, x=(t-90)/30. Four arms native/yaw/speed/joint on identical seeds/config/filter. Re-invert IMU dynamics after composition; outage attitude/body speed stay native, while route position changes. Paired IMU biases and standardized noise draws remain matched; changed speed changes vibration amplitude. This is a scenario intervention, not a hardware-free observation. No truth is fed into filter updates beyond the common synthetic warm-start protocol.

Frozen hypothesis: joint H60 RMS beats native and both singles on every held-out. Result: FAIL. No selection or retuning after seeing results.

All cells are H/V RMSE metres. Before= native, after=joint; singles isolate interaction.

| Seed | Arm | Available | 30s outage | 60s outage | Overall |
|---|---|---|---|---|---|
| 900 | native | 0.866504 / 0.803878 | 1.612060 / 0.542102 | 11.057185 / 0.597053 | 7.049255 / 0.678215 |
| 900 | yaw | 0.870094 / 0.804281 | 1.612060 / 0.542102 | 10.663271 / 0.587409 | 6.802526 / 0.675033 |
| 900 | speed | 0.866385 / 0.804107 | 1.612060 / 0.542102 | 11.032492 / 0.596284 | 7.033766 / 0.678054 |
| 900 | joint | 0.869611 / 0.804424 | 1.612060 / 0.542102 | 10.692358 / 0.587944 | 6.820729 / 0.675287 |
| 999201 | native | 0.905038 / 0.379435 | 1.278986 / 0.210715 | 2.643991 / 1.000546 | 1.857234 / 0.683147 |
| 999201 | yaw | 0.869144 / 0.391221 | 1.278986 / 0.210715 | 2.639892 / 1.012308 | 1.848016 / 0.692669 |
| 999201 | speed | 0.901571 / 0.379400 | 1.278986 / 0.210715 | 2.670918 / 1.006199 | 1.871903 / 0.686450 |
| 999201 | joint | 0.866497 / 0.391069 | 1.278986 / 0.210715 | 2.678219 / 1.020207 | 1.869439 / 0.697253 |
| 999202 | native | 0.947250 / 0.306056 | 4.227923 / 0.420313 | 1.727239 / 0.543966 | 2.263737 / 0.437144 |
| 999202 | yaw | 0.921211 / 0.306282 | 4.227923 / 0.420313 | 1.619227 / 0.533275 | 2.227226 / 0.431911 |
| 999202 | speed | 0.947833 / 0.305430 | 4.227923 / 0.420313 | 1.760441 / 0.544353 | 2.274035 / 0.437162 |
| 999202 | joint | 0.924925 / 0.304093 | 4.227923 / 0.420313 | 1.657022 / 0.527042 | 2.238924 / 0.428217 |

Entry120s diagnostic (truth used only after navigation):

| Seed | Arm | Forward velocity error m/s | Corrected forward force error m/s² | Pitch/forward-bias correlation | Peak pre-gap acceleration m/s² |
|---|---|---|---|---|---|
| 900 | native | -0.006415 | -0.006392 | -0.150255 | 2.793855 |
| 900 | yaw | -0.010202 | -0.007448 | -0.150466 | 2.758024 |
| 900 | speed | -0.006917 | -0.006417 | -0.150414 | 2.670650 |
| 900 | joint | -0.010558 | -0.007484 | -0.150619 | 2.704814 |
| 999201 | native | -0.100955 | -0.011818 | 0.290611 | 2.022339 |
| 999201 | yaw | -0.094835 | -0.011449 | 0.287564 | 2.664791 |
| 999201 | speed | -0.103134 | -0.011872 | 0.290564 | 2.002290 |
| 999201 | joint | -0.097290 | -0.011564 | 0.287548 | 2.864682 |
| 999202 | native | -0.007703 | 0.004161 | 0.496457 | 1.504032 |
| 999202 | yaw | -0.003632 | 0.004021 | 0.494034 | 1.504275 |
| 999202 | speed | -0.009214 | 0.004086 | 0.496519 | 1.522269 |
| 999202 | joint | -0.005323 | 0.003853 | 0.494069 | 1.714868 |

The new test checks the interaction of heading excitation and forward-speed variation. Improvement on one seed is insufficient; route and sensor vibration changed, so even consistent gains would justify further trajectory planning/observability study, not a production navigation claim. Entry120 covariance correlations and long-gap consistency are in summary.json; both outage entries and per-segment consistency are in trial/factorial.json; within-run coverage is correlated and is not independent-run calibration.

## Review, regression and residual plan

Independent review PASS after artifact-scope correction and re-review: composition, frozen metrics, three baseline CSV budgets, all twelve arms, paired standardized noise and exact seed900 native/joint replay verified. See review.md and external reviews/independent.md. Full regression: 754 passed in 416.45s (0:06:56); focused independent regression: 4 passed in 3.36s. Full output is in external pytest.txt. New dynamics closure regression validates combined scenario integration and unchanged outside-window motion.

Whole-scheme audit remains incomplete. Next: quantify forward-bias/tilt information from actual pre-gap innovations with colored GNSS nuisance states before choosing a stronger maneuver or bias estimator; improve sensor-only startup service availability on frozen attempts; calibrate joint state/innovation uncertainty on independent runs; obtain matched-speed field outage tails and sensor health characterization. DETECTION reliability and HPL remain open. No V0.8 claim; gate unchanged. No concrete execution blocker; bounded evidence stop, no invented completeness.
