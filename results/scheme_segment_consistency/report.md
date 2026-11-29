# Segment uncertainty audit — bounded mid-audit delivery

Candidate `scheme_segment_consistency`; parent `14c563b`. Current intake: HEAD matched origin/main at 14c563b. Read pending_handoff.md and project review.json. Found and finished inherited uncommitted segment-consistency code, tests and draft report; .dsh-prompts remains excluded. Earlier negative trials remain closed. Fresh parent/candidate reruns independently confirm the retained measurements. DETECTION remains FAIL; confirmed_v08=false.

## Error budget first

Fresh unchanged configs/example_sim.yaml, duration 180 s, dt .01, scoring t>=30 s. All metrics use simultaneous logged IMU-origin position errors. Half-open outages [60,90), [120,180); t=180 is a valid terminal GNSS update, separately exposed as terminal_available. Output is logged every .1 s; samples are not independent. Initialization seed remains the example default, while held-out scenario/sensor seeds are fresh. These are not independent alignment draws.

Before and after H/V RMSE in metres (each pair is unchanged):

|Seed|GNSS available|30 s outage|60 s outage|Overall|60 s H SSE share|
|---|---:|---:|---:|---:|---:|
|900|0.887 / 0.902|1.488 / 0.677|11.016 / 0.640|7.019 / 0.763|98.46%|
|152001|0.900 / 0.419|3.266 / 0.309|3.194 / 1.476|2.556 / 0.980|62.42%|
|152002|1.082 / 0.992|1.065 / 1.278|5.381 / 0.057|3.503 / 0.849|94.33%|

Seed 900's fresh overall H RMSE is 7.019 m and maximum long-outage error is 27.684 m. The historical 7.173 m / 28 m baseline is context, not a paired measurement at this revision. The long outage dominates all three current runs. Available horizontal accuracy is around 1 m; seed152002 is 1.082 m, so <=1 m is not a universal guarantee.

## New uncertainty evidence

The standard budget command previously reported accuracy alone at scripts/audit_scheme.py:45–59. Earlier scripts/audit_joint_consistency.py already examined full invariant-state calibration across independent runs at five checkpoints; that closed diagnostic is preserved. This extension adds within-segment physical position coverage to the standard command, rather than replacing the stronger independent-run checkpoint analysis. It now additionally scores posterior position covariance (new helper at :62) with the same segment masks. Cholesky whitening retains horizontal cross covariance; ANEES is divided by dimension, so the nominal expectation is one. Predicted H RMS is sqrt(mean(trace(P_h))), not a 95% radius. Vertical coverage uses the marginal Gaussian squared 1.96 threshold. Invalid covariance fails explicitly. This closes a diagnostic gap; no new production equation bug is established or fixed by this round. Independent review found that empty epoch arrays reached segment_masks and raised IndexError (scripts/audit_scheme.py:18), rather than the explicit diagnostic ValueError. The guard at scripts/audit_scheme.py:72 now rejects zero epochs; a regression at tests/test_segment_consistency.py:42 covers this case. This affects diagnostic API refusal only, not online estimates.

|Seed/segment|H RMSE / predicted RMS m|H 95% coverage|H normalized ANEES|V 95% coverage|
|---|---:|---:|---:|---:|
|900 available|0.887 / 0.640|57.2%|2.544|62.2%|
|900 outage_60_90|1.488 / 2.227|100.0%|0.321|99.3%|
|900 outage_120_180|11.016 / 9.345|100.0%|2.420|100.0%|
|152001 available|0.900 / 0.709|84.0%|1.962|100.0%|
|152001 outage_60_90|3.266 / 5.814|100.0%|0.828|100.0%|
|152001 outage_120_180|3.194 / 5.101|100.0%|0.501|70.5%|
|152002 available|1.082 / 0.708|67.2%|3.236|61.7%|
|152002 outage_60_90|1.065 / 2.126|100.0%|0.382|62.0%|
|152002 outage_120_180|5.381 / 10.331|97.0%|0.491|100.0%|

Available-region undercoverage warrants joint multipath/process/NHC calibration. Long-gap H coverage can reach 100% while normalized ANEES exceeds one: the 2D 95% threshold is 5.991, while ANEES divides by two. Neither statistic alone establishes calibration. Epoch fractions from three correlated trajectories cannot estimate operational tail probabilities or identify which noise source causes the mismatch. No gain or sigma tuning is justified by this observation alone.

Seed 900 10 s H/V RMSE bins (start time → metres):

30 → 1.34/1.47; 40 → 0.79/1.26; 50 → 0.71/0.69; 60 → 0.27/0.67; 70 → 1.58/0.69; 80 → 2.02/0.67; 90 → 0.89/0.50; 100 → 0.77/0.52; 110 → 0.61/0.39; 120 → 0.86/0.44; 130 → 2.15/0.48; 140 → 3.96/0.60; 150 → 7.09/0.75; 160 → 12.99/0.79; 170 → 22.09/0.69.

## GNSS and unaided controls

|Seed|GNSS-only H/V RMSE m|Truth-initialized INS endpoint H 30/60 s m|INS trajectory H RMSE 30/60 s m|
|---|---:|---:|---:|
|900|1.427/2.125|21.39/101.89|9.46/42.69|
|152001|1.413/2.082|56.01/194.85|25.08/90.34|
|152002|1.513/2.204|26.65/138.84|12.07/56.87|

GNSS sigmas are per axis: white H=1 m, V=2 m, plus 0.5 m correlated multipath (tau30 s). Stationary marginal radial H RMS sqrt(2*(1+.25))=1.581 m, V RMS sqrt(4+.25)=2.062 m. Multipath starts at zero and is not immediately stationary. GNSS-only scores compare antenna measurements with truth.p+truth.R@lever and only valid epochs, including multipath. They are not GNSS interpolation through denial.

The six-term flat constant-20 m/s unaided prior predicts radial endpoint RMS 33.082 m (30 s), 146.015 m (60 s). This includes unestimated turn-on bias, white/vibration noise and bias random walk, starts with exact navigation state and zero accumulated bias walk, and is not an aided-filter target. Seed900 mean outage speeds are 10.13/8.95 m/s. Constant-speed gyro tilt and acceleration drift scale approximately T^3 and T^2; aiding can greatly reduce these priors by estimating biases before denial and constraining motion.

## End-to-end code examination and limitations

- Simulator units: ccgins/sim.py:38–60,200–215 converts gyro bias30 deg/h to 1.45444e-4 rad/s and accel bias5 mg to .04905 m/s². ARW .3 deg/sqrt(h) -> 8.72665e-5 rad/sqrt(s); VRW .1/60 -> .00166667 m/s/sqrt(s). Per-sample white noise divides by sqrt(dt); vibration adds sample standard deviations. NoiseParams.from_spec at ccgins/filters.py:57–69 matches that convention at nominal12 m/s, not instantaneous speed. This is a model approximation, not a unit bug.
- Truth and IMU synthesis: ccgins/sim.py:109–206 inverts the same old-attitude acceleration and position/velocity step as ccgins/filters.py:33–45. Navigation is ENU, body FLU, active body-to-nav R. No quaternion conversion is used here; no NED gravity is injected. Default downward9.81 gravity and no Earth rotation are internally matched. Optional fixed tangent Earth rotation/Coriolis excludes moving local-level transport and global curvature, limiting long/global drives.
- GNSS lever arm: ccgins/sim.py:218–254 and ccgins/filters.py:122–126 use positive R@lever. Generated epochs lie on the IMU grid; rounded rates use actual elapsed time for multipath. Multipath evolves during outages. White observation covariance omits temporal multipath correlation; this known mismatch motivates calibration, not a claim that InEKF alone removes it.
- InEKF: ccgins/filters.py:95–106,229–319 uses right-invariant SE_2(3) navigation error plus additive bias states, Euler Phi and Qd. GNSS attitude/position Jacobian, invariant body velocity Jacobian and nav position covariance transform must be interpreted together. Existing first-order discretization is an approximation; this round supplies no evidence to promote a different integrator. Joseph update plus reset map at :109–120 preserves the declared tangent convention. Regression tests cover these paths; full nonlinear consistency is still open.
- Motion constraints: ccgins/pipeline.py:377–459 applies NHC lateral/up zero body velocity, not forward speed. Simulator slip at ccgins/sim.py:170–174 violates exact zero slightly. Bias/attitude/forward-speed separation depends on excitation; straight driving cannot independently identify every bias. ZUPT is optional, guarded at ccgins/pipeline.py:330–349, and disabled here. Wheel updates exist but no wheel measurements are present in this scenario; fabricating one would change the information budget.
- Alignment: ccgins/pipeline.py:132–158,237–269 starts from perturbed truth, including truth velocity/attitude and broad SI bias covariance. This is an optimistic synthetic warm start, not sensor-only causal initialization. It limits field transfer and any target claim.
- Outages: updates use valid arrivals; no synthesized GNSS during denial. Posterior logs use matching state/truth epoch and nav covariance at ccgins/pipeline.py:592–615. End=180 s is reacquired; the denial's last scored point is179.9 s. Pure INS integrates through180 s with no terminal correction and is a separately labeled diagnostic.
- No RTS smoother is in this online path. Future smoothing must be reported separately, including whether the final180 s fix is used. It cannot substantiate an online outage accuracy claim.

## Targets and residual plan

A 60 s outage at a speed cap20 m/s is a reasonable stress test for this grade, with about1.2 km travel at the cap. A universal sub-metre denial requirement is unsupported. Provisional synthetic planning targets: GNSS-available order1 m H/V; 30 s denial roughly1–5 m H and order1 m V; 60 s denial several to tens of metres H and order metres V. These are engineering ranges, not acceptance limits or proven tails. Fresh measured ranges are above; physical replay and excitation matter.

Next: use independent alignment draws and matched straight/manoeuvre controls to separate entry-state uncertainty from in-gap bias drift; validate causal initialization with uncertainty and refusal; evaluate joint multipath/process/NHC calibration with held-out runs and segment coverage; require physical replay before operational tail gates. Current three seeds are inadequate for closure. No production change or accuracy improvement claimed.

## Validation and reproduction

Independent review: /workspace/ccgins-v08/reviews/segment_consistency_final.md (PASS after the empty-input correction). Full regression collected before that correction: 488 passed in87.65s; final targeted regression covering the correction: 51 passed in4.22s. The independent reviewer additionally reran those51 tests successfully. Seven analytic/invalid-covariance cases test cross covariance, boundary/warmup masks, and rejection. Paired legacy JSON fields and signed CSV errors are exactly identical across900/152001/152002 (validation.json).

Reproduce: `/tmp/ccgins-accuracy-venv/bin/python -m scripts.audit_scheme --out OUT --seeds 900 152001 152002`. Baseline budgets were measured before edits; after adds position_consistency only. Fresh rerun evidence is under /workspace/ccgins-v08/results/cc_scheme_audit/segment_consistency_current/{before,after}; external directories retain raw evidence; repository contains this report and compact validation only. Whole-scheme audit remains incomplete. DETECTION remains FAIL; confirmed_v08=false.
