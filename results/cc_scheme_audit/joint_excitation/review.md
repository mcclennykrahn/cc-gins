# Independent review — PASS (bounded diagnostic, after correction)

Candidate: bias_observability_1796224982062997907. Reviewer: separate independent_review agent. Scope: new joint excitation script and dynamics regression, supporting yaw/speed composition, fresh three-seed baseline and four-arm metrics, external report and summary. No production navigation change, production accuracy promotion, whole-scheme acceptance or DETECTION acceptance is approved.

## Findings and correction/re-review

The initial report incorrectly described summary.json as containing per-gap consistency; it retains the final-gap consistency and entry120 only. Requested correction: identify trial/factorial.json as containing both outage entries and per-segment consistency. The author corrected external report.md, build_report.py and repo report copy. Re-read corrected report.md: scope now accurately describes the artifacts. This documentation finding is resolved; no remaining blocking finding.

The composition speed(yaw(truth)) preserves the body-to-navigation convention and recomputes navigation velocity, trapezoidal position and specific force. Yaw intervention recomputes angular-rate inversion; subsequent speed intervention retains that rate. The no-Earth/default-gravity restriction is enforced by the existing experiment harness. Dynamics closure checks directly compare independently propagated states against changed truth. Outside90–120s the outage attitude/body speed are unchanged, while accumulated route offsets are correctly disclosed.

The four-arm experiment changes the scenario, not filter logic. A common seed pairs IMU turn-on biases, bias walks and standardized white draws; forward-speed changes vibration amplitudes. I independently checked standardized gyro/accel draws on seed900. Fresh per-arm native segments match independent baseline segment dictionaries on all three seeds exactly. Early30s-outage metrics agree across interventions within numerical reintegration roundoff (~1e-13); no pre-intervention accuracy improvement is attributed.

Frozen hypothesis is rejected: joint H60 RMSE does not beat both singles on either held-out. Report/summary correctly retain NOT_PROMOTED and MID_AUDIT, confirmed_v08=false and DETECTION FAIL. No tuning, new sensor or truth-fed filter correction is introduced. Entry-state errors/correlations are post-run diagnostics and do not establish an observability proof.

## Independent verification

- Focused regression:4 passed in3.36s. Command: `/workspace/venvs/ccgins/bin/python -m pytest -q tests/test_audit_joint_excitation.py tests/test_audit_maneuver.py tests/test_audit_longitudinal.py`.
- `reviews/verify_independent.py`: independent recomputation from all three error CSVs of H/V RMS and counts for available/30s/60s/overall, exact native-vs-baseline segment checks for every seed,12-arm completeness, unchanged early-outage metrics, standardized IMU noise pairing seed900, exact fresh seed900 native/joint replay. PASS; details in verification.json and replay.txt. Run from repo with `PYTHONPATH=.`.
- Report units, endpoint prior decomposition, seed900 raw INS, exposure and heading decomposition were checked against before/budget.json and cited sim/filter/pipeline/geometry lines. No new proven production bug was found in this review scope.

## Limits and release condition

This is a negative, bounded maneuver interaction investigation. Three seeds are not a population guarantee; planned target ranges are explicitly nonbinding and held-out999202 is short-gap dominated. A local-error observability information analysis with colored GNSS nuisance states is still needed. Startup availability, joint uncertainty calibration, real-field tails, HPL and DETECTION remain open. Existing scheme code is inspected with regression support, not exhaustively proved. Full-suite regression is managed by the parent and must pass before any commit/push. PASS here approves only this diagnostic's code/evidence and corrected claims.
