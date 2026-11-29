# Positioning scheme audit — streaming sensor payloads

Candidate `scheme_stream_sensor_payload`. Parent `9ffbe07`. Whole-scheme status is mid-audit. DETECTION remains FAIL and confirmed_v08=false.

## Paired error budget

The unchanged example config runs 180 s of 100 Hz IMU and 1 Hz GNSS. The score compares the posterior IMU-origin estimate with truth at the same 10 Hz epoch from 30 s inclusive. Outages are [60,90) and [120,180). The 180 s fix is a separate available sample. The inherited protocol identifies 140001 and 140002 as held-outs; their pre-edit selection is inherited provenance rather than independently verifiable from the current files. Batch budget JSON and signed time histories match byte for byte. The paired stream replay loads the parent class from Git and compares position, velocity, attitude, biases and all covariance entries at each 10 Hz checkpoint.

| Seed | Segment | Before H / V, m | After H / V, m | H SSE share |
|---|---|---:|---:|---:|
| 900 | outage_60_90 | 1.488 / 0.677 | 1.488 / 0.677 | 0.899% |
| 900 | outage_120_180 | 11.016 / 0.640 | 11.016 / 0.640 | 98.462% |
| 900 | available | 0.887 / 0.902 | 0.887 / 0.902 | 0.639% |
| 900 | overall | 7.019 / 0.763 | 7.019 / 0.763 | 100.000% |
| 900 | available_30_60 | 0.989 / 1.186 | 0.989 / 1.186 | 0.397% |
| 900 | available_90_120 | 0.768 / 0.474 | 0.768 / 0.474 | 0.239% |
| 900 | terminal_available | 1.387 / 0.378 | 1.387 / 0.378 | 0.003% |
| 140001 | outage_60_90 | 9.648 / 0.597 | 9.648 / 0.597 | 91.422% |
| 140001 | outage_120_180 | 1.854 / 2.420 | 1.854 / 2.420 | 6.749% |
| 140001 | available | 0.964 / 0.845 | 0.964 / 0.845 | 1.829% |
| 140001 | overall | 4.511 / 1.643 | 4.511 / 1.643 | 100.000% |
| 140001 | available_30_60 | 0.409 / 0.724 | 0.409 / 0.724 | 0.164% |
| 140001 | available_90_120 | 1.296 / 0.943 | 1.296 / 0.943 | 1.651% |
| 140001 | terminal_available | 2.101 / 2.294 | 2.101 / 2.294 | 0.014% |
| 140002 | outage_60_90 | 7.047 / 1.031 | 7.047 / 1.031 | 76.258% |
| 140002 | outage_120_180 | 2.593 / 0.563 | 2.593 / 0.563 | 20.650% |
| 140002 | available | 1.003 / 0.781 | 1.003 / 0.781 | 3.092% |
| 140002 | overall | 3.608 / 0.764 | 3.608 / 0.764 | 100.000% |
| 140002 | available_30_60 | 1.139 / 0.866 | 1.139 / 0.866 | 1.991% |
| 140002 | available_90_120 | 0.844 / 0.686 | 0.844 / 0.686 | 1.094% |
| 140002 | terminal_available | 1.186 / 0.428 | 1.186 / 0.428 | 0.007% |

Seed 900 long-gap peak is 27.684 m at the native scoring cadence. Its H SSE share is 98.462%. Current overall H RMSE of 7.019 m is measured at this parent. The reported 7.173 m historical figure belongs to an earlier revision. Both new held-outs are dominated by the 30 s outage, at 91.42% and 76.26% of horizontal SSE. This makes both gaps necessary in the acceptance score.

| Seed 900 time (s) | H RMSE (m) | V RMSE (m) | H SSE share |
|---|---:|---:|---:|
| 30–40 | 1.342 | 1.468 | 0.244% |
| 40–50 | 0.793 | 1.259 | 0.085% |
| 50–60 | 0.712 | 0.692 | 0.068% |
| 60–70 | 0.268 | 0.674 | 0.010% |
| 70–80 | 1.581 | 0.686 | 0.338% |
| 80–90 | 2.019 | 0.670 | 0.551% |
| 90–100 | 0.895 | 0.504 | 0.108% |
| 100–110 | 0.775 | 0.519 | 0.081% |
| 110–120 | 0.606 | 0.389 | 0.050% |
| 120–130 | 0.861 | 0.440 | 0.100% |
| 130–140 | 2.153 | 0.484 | 0.627% |
| 140–150 | 3.957 | 0.604 | 2.118% |
| 150–160 | 7.093 | 0.754 | 6.803% |
| 160–170 | 12.995 | 0.786 | 22.835% |
| 170–180 | 22.089 | 0.693 | 65.979% |

| Seed | GNSS-only H / V RMSE (m) | Truth-initialized raw INS 30 / 60 s H RMSE (m) | Raw INS H endpoint 30 / 60 s (m) |
|---|---:|---:|---:|
| 900 | 1.427 / 2.125 | 9.458 / 42.694 | 21.390 / 101.889 |
| 140001 | 1.550 / 2.554 | 27.896 / 122.015 | 63.389 / 271.353 |
| 140002 | 1.718 / 2.193 | 3.081 / 7.886 | 7.170 / 19.805 |

GNSS-only uses valid measured antenna epochs. The spec sets 1 m horizontal per axis, 2 m vertical, and 0.5 m correlated multipath with 30 s time constant. The stationary marginal predicts 1.581 m radial H and 2.062 m V RMS. Multipath initializes at zero.

Code resolves 30 deg/h gyro bias and 5 mg accelerometer bias into 0.00014544 rad/s and 0.04905 m/s². It converts 0.3 deg/√h ARW with π/180/60 and 0.1 m/s/√h VRW with 1/60. These are continuous white-noise densities, scaled per sample by 1/√dt. In a flat unaided endpoint budget, acceleration bias alone is 22.073/88.290 m per horizontal axis at 30/60 s. Gravity projected through the integrated tilt from gyro bias adds 6.421/51.365 m per axis. The six-term flat constant-speed control at 20 m/s gives approximately 33.082/146.015 m radial H endpoint RMS. These raw turn-on scales complement the measured truth-initialized INS and aided trajectory scores.

## Correctness findings and fixes

- `9ffbe07:ccgins/stream.py:141–142,152,159,180` retained caller-owned IMU arrays and accepted nonfinite samples. The next propagation could use values overwritten by a sensor driver or nonfinite acceleration/rate. The candidate snapshots samples and validates them before advancing the clock or touching queues.
- `9ffbe07:ccgins/stream.py:242–255,286–288` accepted nonfinite positions and invalid covariance and queued aliases of GNSS positions. In `ccgins/filters.py:105–118`, a NaN NIS can pass the greater-than gate and reach correction. Covariance inputs now have their own validation and the stream owns the queued observation. The shared parser at `ccgins/stream.py:317–337` supports positive-semidefinite covariance in the base stream and preserves the learned stream’s positive-definite requirement. See `ccgins/stream.py:141–144,233–254` and `ccgins/stream_learning.py:125–140`. The learned variant calls the shared GNSS input path before storing arrival bookkeeping.

## End-to-end review

- Truth and IMU use ENU navigation and FLU body. The active body-to-nav rotation is a matrix. The example path never converts a quaternion. Truth-to-IMU inverts the left-endpoint nominal update, using old attitude for acceleration and composing rotation afterwards. Optional Earth rate and Coriolis are fixed tangent-frame terms. Example gravity is 9.81 m/s² downward and Earth rate is disabled. See `ccgins/sim.py:109–215` and `ccgins/filters.py:33–45`.
- GNSS synthesizes and predicts the antenna as p + R times the FLU lever. The batch update uses matched epoch/index and drops invalid GNSS. The simulated correlated multipath continues through gaps, while the nominal R models white position noise. See `ccgins/sim.py:218–254`, `ccgins/filters.py:122–125`, and `ccgins/pipeline.py:187–214,482–489`.
- InEKF propagates bias states and the invariant state cross terms, uses a finite reset after correction and first-order Phi and Qd. Heading/forward motion and biased inertials remain weakly separated without excitation or independent forward speed. Prior paired process discretization and correlated-GNSS experiments did not justify production changes. See `ccgins/filters.py:93–117,233–319`.
- Fixed NHC constrains transverse/vertical body velocity and can remain active through GNSS outages. Simulated slip makes this approximate. Causal ZUPT and wheel aid are optional and inactive here. Initialization uses truth perturbations plus a bias covariance prior. Online sensor-only alignment and minimum-excitation refusal need separate validation. See `ccgins/pipeline.py:132–160,237–269,315–326,338–459` and `ccgins/sim.py:170–174`.
- The online replay takes no future fixes during the outages. RTS is absent. A separate offline evaluation would need saved predicted/filtered covariances and transition cross-covariance. It should explicitly distinguish results with and without the terminal 180 s fix.

## Fairness and residual work

The configured 20 m/s is a speed cap. Seed 900 averages about 10.1 and 9.0 m/s in the gaps. A true 20 m/s, 60 s gap spans 1.2 km and is an appropriate stress scenario with separately reported aided and unaided regimes. Provisional engineering targets are around 1 m H while GNSS is present, a few metres H over 30 s with higher tails, and metres to tens of metres H over 60 s. The observed vertical ranges are 0.78–0.90 m with GNSS, 0.60–1.03 m in the short gap, and 0.56–2.42 m in the long gap. For this simulated mounted-NHC setup a planning range of around 1 m V while aided and sub-metre to a few metres V in outages is consistent with these replays. Short-gap and long-gap tail limits need a larger frozen split and physical replay. The observed values and raw drift priors give planning scales, with no calibrated coverage claim.

The residual work is causal sensor-only alignment and excitation/latency characterization, joint process/multipath/NHC calibration with held-out coverage, and independent physical replay with separately scored optional smoothing. Continue to preserve the existing integrity gate.

## Delivery scope and reproducibility

This round finishes the inherited sensor-payload fix and repeats the complete example segment budget on exact parent `9ffbe07` and candidate sources using `scripts/audit_scheme.py --seeds 900 140001 140002`. Full budgets, signed per-epoch errors, runtime output and regression output are kept under `/workspace/ccgins-v08/results/cc_scheme_audit/stream_sensor_payload/`, outside Git. The source/report and compact parity summary are the intended repository changes. Independent review is recorded under `/workspace/ccgins-v08/reviews/stream_sensor_payload_final.md`. Earlier negative tuning trials remain closed.

The bounded fix does not address the remaining structural research items listed above; the overall stage is explicitly MID_AUDIT. Sensor input ownership and validation improve correctness without changing valid-data accuracy. No production noise, constraint, or alignment parameter is tuned by this candidate.

Fresh validation: exact parent/candidate budget JSON and signed-error CSV parity on 900, 140001 and 140002; streaming state and covariance parity on the same seeds. Full regression: **478 passed in 295.56 s**. `git diff --check` passes. An interrupted duplicate streaming run is retained externally as `parity_run.txt`; the completed reproduction is `stream_run.txt` with `stream_validation.json`. The inherited initial review FAIL concerned PSD compatibility and learned-parser ordering; both are resolved in this candidate. Independent final review is recorded separately. No accuracy gain, completed whole-scheme audit, or V0.8 readiness is claimed.

Independent re-review: **PASS** for this bounded fix and paired evidence (`independent_review.md`); the inherited initial FAIL is resolved. Whole-scheme status remains MID_AUDIT.
